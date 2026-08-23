"""Strict Plan v1 parsing and scenario-backed semantic verification."""

from __future__ import annotations

import json
import math
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import cast

from dishloadout.candidates import build_candidate_groups
from dishloadout.geometry import rectangles_overlap
from dishloadout.model import (
    PlacementCandidate,
    PlanAssignment,
    PlanDocument,
    Rectangle,
    Scenario,
    SolveResult,
    UnassignedItem,
)
from dishloadout.render import INDEX_HTML_NAME, PLAN_JSON_NAME, PLAN_SVG_NAME
from dishloadout.solver import solve

MAX_PLAN_BYTES = 1_048_576
MAX_PLAN_ITEMS = 64

_STATUSES = {"full", "partial", "search-limit"}
_REASONS = {
    "NOT_DISHWASHER_SAFE",
    "NO_ACCEPTING_POSITION",
    "TAG_CONSTRAINT",
    "HEIGHT_EXCEEDED",
    "NO_GEOMETRIC_FIT",
    "NO_CONFLICT_FREE_POSITION",
    "SEARCH_NOT_COMPLETED",
}


class PlanValidationError(ValueError):
    """A malformed Plan v1 input with a stable reason code and JSON path."""

    def __init__(self, code: str, path: str, message: str) -> None:
        self.code = code
        self.path = path
        super().__init__(f"{code} at {path}: {message}")


@dataclass(frozen=True, slots=True)
class VerificationIssue:
    """One semantic mismatch between a parsed plan and its scenario."""

    code: str
    path: str
    message: str


def load_plan(path: Path) -> PlanDocument:
    """Read a bounded UTF-8 JSON plan and parse its strict v1 schema."""

    if path.stat().st_size > MAX_PLAN_BYTES:
        raise PlanValidationError(
            "PLAN_TOO_LARGE", "$", f"plan exceeds {MAX_PLAN_BYTES} bytes"
        )
    raw_bytes = path.read_bytes()
    try:
        raw_text = raw_bytes.decode("utf-8")
    except UnicodeDecodeError as error:
        raise PlanValidationError(
            "INVALID_ENCODING", "$", "plan must be UTF-8"
        ) from error
    try:
        raw = json.loads(raw_text)
    except json.JSONDecodeError as error:
        raise PlanValidationError(
            "INVALID_JSON",
            "$",
            f"line {error.lineno}, column {error.colno}: {error.msg}",
        ) from error
    return parse_plan(raw)


def parse_plan(raw: object) -> PlanDocument:
    """Parse a decoded JSON value as a strict Plan v1 document."""

    root = _object(raw, "$")
    _fields(
        root,
        {
            "schema_version",
            "scenario_name",
            "status",
            "optimal",
            "objective",
            "search",
            "assignments",
            "unassigned",
            "artifacts",
        },
        "$",
    )
    objective = _object(root["objective"], "$.objective")
    _fields(
        objective,
        {"loaded_priority", "loaded_count", "preference_cost"},
        "$.objective",
    )
    search = _object(root["search"], "$.search")
    _fields(
        search,
        {"max_nodes", "nodes_visited", "branches_pruned"},
        "$.search",
    )
    artifacts = _object(root["artifacts"], "$.artifacts")
    _fields(artifacts, {"json", "svg", "html"}, "$.artifacts")
    status = _string(root["status"], "$.status", 1, 32)
    if status not in _STATUSES:
        raise PlanValidationError(
            "INVALID_STATUS",
            "$.status",
            f"expected one of {', '.join(sorted(_STATUSES))}",
        )

    return PlanDocument(
        _integer(root["schema_version"], "$.schema_version", 1, 1),
        _string(root["scenario_name"], "$.scenario_name", 1, 100),
        status,
        _boolean(root["optimal"], "$.optimal"),
        _integer(
            objective["loaded_priority"], "$.objective.loaded_priority", 0, 64_000
        ),
        _integer(
            objective["loaded_count"], "$.objective.loaded_count", 0, MAX_PLAN_ITEMS
        ),
        _integer(
            objective["preference_cost"], "$.objective.preference_cost", 0, 640_000
        ),
        _integer(search["max_nodes"], "$.search.max_nodes", 1, 5_000_000),
        _integer(search["nodes_visited"], "$.search.nodes_visited", 0, 5_000_000),
        _integer(search["branches_pruned"], "$.search.branches_pruned", 0, 5_000_000),
        _parse_assignments(root["assignments"]),
        _parse_unassigned(root["unassigned"]),
        _string(artifacts["json"], "$.artifacts.json", 1, 64),
        _string(artifacts["svg"], "$.artifacts.svg", 1, 64),
        _string(artifacts["html"], "$.artifacts.html", 1, 64),
    )


def verify_plan(
    scenario: Scenario, document: PlanDocument
) -> tuple[VerificationIssue, ...]:
    """Recompute feasibility and the canonical search result for a Plan v1 document."""

    issues: list[VerificationIssue] = []
    if document.scenario_name != scenario.name:
        issues.append(
            VerificationIssue(
                "SCENARIO_MISMATCH",
                "$.scenario_name",
                "plan scenario name does not match the supplied scenario",
            )
        )
    if (
        document.artifact_json,
        document.artifact_svg,
        document.artifact_html,
    ) != (PLAN_JSON_NAME, PLAN_SVG_NAME, INDEX_HTML_NAME):
        issues.append(
            VerificationIssue(
                "ARTIFACT_NAME_MISMATCH",
                "$.artifacts",
                "Plan v1 artifact names must be plan.json, plan.svg, and index.html",
            )
        )
    if document.max_nodes != scenario.search.max_nodes:
        issues.append(
            VerificationIssue(
                "SEARCH_CONFIG_MISMATCH",
                "$.search.max_nodes",
                "plan node budget does not match the supplied scenario",
            )
        )
    if document.nodes_visited > document.max_nodes:
        issues.append(
            VerificationIssue(
                "INVALID_SEARCH_STATS",
                "$.search.nodes_visited",
                "visited nodes exceed the declared node budget",
            )
        )

    groups = build_candidate_groups(scenario)
    groups_by_item = {group.item.id: group for group in groups}
    placements_by_item = {
        group.item.id: {
            (value.rack_id, value.position_id, value.orientation_deg): value
            for value in group.placements
        }
        for group in groups
    }
    seen_items: set[str] = set()
    seen_positions: set[tuple[str, str]] = set()
    verified: list[tuple[int, PlacementCandidate]] = []

    for index, assignment in enumerate(document.assignments):
        path = f"$.assignments[{index}]"
        if assignment.item_id in seen_items:
            issues.append(
                VerificationIssue(
                    "DUPLICATE_ITEM_ASSIGNMENT",
                    f"{path}.item_id",
                    f"item {assignment.item_id!r} is assigned more than once",
                )
            )
        seen_items.add(assignment.item_id)
        position_key = (assignment.rack_id, assignment.position_id)
        if position_key in seen_positions:
            issues.append(
                VerificationIssue(
                    "DUPLICATE_POSITION",
                    path,
                    "more than one item uses the same rack position",
                )
            )
        seen_positions.add(position_key)

        if assignment.item_id not in groups_by_item:
            issues.append(
                VerificationIssue(
                    "UNKNOWN_ITEM",
                    f"{path}.item_id",
                    f"item {assignment.item_id!r} is not declared by the scenario",
                )
            )
            continue
        candidate = placements_by_item[assignment.item_id].get(
            (
                assignment.rack_id,
                assignment.position_id,
                assignment.orientation_deg,
            )
        )
        if candidate is None:
            issues.append(
                VerificationIssue(
                    "CONSTRAINT_VIOLATION",
                    path,
                    (
                        "assignment violates kind, tag, height, bounds, "
                        "keepout, or orientation constraints"
                    ),
                )
            )
            continue
        if assignment.bounds != candidate.bounds:
            issues.append(
                VerificationIssue(
                    "BOUNDS_MISMATCH",
                    f"{path}.bounds_mm",
                    "serialized bounds do not match the declared anchor and footprint",
                )
            )
        verified.append((index, candidate))

    for left_index, (left_plan_index, left) in enumerate(verified):
        for right_plan_index, right in verified[left_index + 1 :]:
            if left.rack_id == right.rack_id and rectangles_overlap(
                left.bounds, right.bounds
            ):
                issues.append(
                    VerificationIssue(
                        "COLLISION",
                        f"$.assignments[{right_plan_index}]",
                        f"placement overlaps assignments[{left_plan_index}]",
                    )
                )

    unassigned_ids: set[str] = set()
    for index, value in enumerate(document.unassigned):
        path = f"$.unassigned[{index}]"
        if value.item_id in unassigned_ids:
            issues.append(
                VerificationIssue(
                    "DUPLICATE_UNASSIGNED_ITEM",
                    f"{path}.item_id",
                    f"item {value.item_id!r} is repeated",
                )
            )
        unassigned_ids.add(value.item_id)
        group = groups_by_item.get(value.item_id)
        if group is None:
            issues.append(
                VerificationIssue(
                    "UNKNOWN_ITEM",
                    f"{path}.item_id",
                    f"item {value.item_id!r} is not declared by the scenario",
                )
            )
        elif value.item_spec_id != group.item.spec_id:
            issues.append(
                VerificationIssue(
                    "ITEM_SPEC_MISMATCH",
                    f"{path}.item_spec_id",
                    "expanded item does not belong to the claimed item declaration",
                )
            )
        if value.reason not in _REASONS:
            issues.append(
                VerificationIssue(
                    "UNKNOWN_REASON",
                    f"{path}.reason",
                    f"unknown unassigned reason {value.reason!r}",
                )
            )

    expected_ids = set(groups_by_item)
    covered_ids = seen_items | unassigned_ids
    if covered_ids != expected_ids or seen_items & unassigned_ids:
        issues.append(
            VerificationIssue(
                "ITEM_COVERAGE_MISMATCH",
                "$",
                (
                    "assigned and unassigned records must cover each scenario "
                    "item exactly once"
                ),
            )
        )

    unique_verified = {candidate.item_id: candidate for _, candidate in verified}
    computed_objective = (
        sum(value.priority for value in unique_verified.values()),
        len(unique_verified),
        sum(value.preference for value in unique_verified.values()),
    )
    declared_objective = (
        document.loaded_priority,
        document.loaded_count,
        document.preference_cost,
    )
    if computed_objective != declared_objective:
        issues.append(
            VerificationIssue(
                "OBJECTIVE_MISMATCH",
                "$.objective",
                "declared objective does not match valid unique assignments",
            )
        )

    expected_status = (
        "search-limit"
        if not document.optimal
        else "full"
        if document.loaded_count == len(expected_ids)
        else "partial"
    )
    if document.status != expected_status:
        issues.append(
            VerificationIssue(
                "STATUS_MISMATCH",
                "$.status",
                f"status should be {expected_status!r} for this plan",
            )
        )

    canonical = solve(scenario)
    if not _matches_canonical(document, canonical):
        issues.append(
            VerificationIssue(
                "CANONICAL_PLAN_MISMATCH",
                "$",
                (
                    "plan does not match a fresh deterministic search of the "
                    "supplied scenario"
                ),
            )
        )
    return tuple(issues)


def _parse_assignments(raw: object) -> tuple[PlanAssignment, ...]:
    values = _array(raw, "$.assignments", 0, MAX_PLAN_ITEMS)
    assignments: list[PlanAssignment] = []
    for index, entry in enumerate(values):
        path = f"$.assignments[{index}]"
        value = _object(entry, path)
        _fields(
            value,
            {"item_id", "rack_id", "position_id", "orientation_deg", "bounds_mm"},
            path,
        )
        bounds_path = f"{path}.bounds_mm"
        bounds = _object(value["bounds_mm"], bounds_path)
        _fields(bounds, {"x_mm", "y_mm", "width_mm", "depth_mm"}, bounds_path)
        orientation = _integer(
            value["orientation_deg"], f"{path}.orientation_deg", 0, 90
        )
        if orientation not in {0, 90}:
            raise PlanValidationError(
                "INVALID_ORIENTATION",
                f"{path}.orientation_deg",
                "only 0 and 90 are supported",
            )
        assignments.append(
            PlanAssignment(
                _string(value["item_id"], f"{path}.item_id", 1, 96),
                _string(value["rack_id"], f"{path}.rack_id", 1, 64),
                _string(value["position_id"], f"{path}.position_id", 1, 64),
                orientation,
                Rectangle(
                    _number(bounds["x_mm"], f"{bounds_path}.x_mm", -2_000, 2_000),
                    _number(bounds["y_mm"], f"{bounds_path}.y_mm", -2_000, 2_000),
                    _number(bounds["width_mm"], f"{bounds_path}.width_mm", 1, 2_000),
                    _number(bounds["depth_mm"], f"{bounds_path}.depth_mm", 1, 2_000),
                ),
            )
        )
    return tuple(assignments)


def _parse_unassigned(raw: object) -> tuple[UnassignedItem, ...]:
    values = _array(raw, "$.unassigned", 0, MAX_PLAN_ITEMS)
    unassigned: list[UnassignedItem] = []
    for index, entry in enumerate(values):
        path = f"$.unassigned[{index}]"
        value = _object(entry, path)
        _fields(value, {"item_id", "item_spec_id", "reason"}, path)
        unassigned.append(
            UnassignedItem(
                _string(value["item_id"], f"{path}.item_id", 1, 96),
                _string(value["item_spec_id"], f"{path}.item_spec_id", 1, 64),
                _string(value["reason"], f"{path}.reason", 1, 64),
            )
        )
    return tuple(unassigned)


def _matches_canonical(document: PlanDocument, result: SolveResult) -> bool:
    assignments = tuple(
        (
            value.item_id,
            value.rack_id,
            value.position_id,
            value.orientation_deg,
            value.bounds,
        )
        for value in document.assignments
    )
    expected_assignments = tuple(
        (
            value.item_id,
            value.rack_id,
            value.position_id,
            value.orientation_deg,
            value.bounds,
        )
        for value in result.assignments
    )
    return (
        document.status == result.status
        and document.optimal == result.optimal
        and document.loaded_priority == result.loaded_priority
        and document.loaded_count == result.loaded_count
        and document.preference_cost == result.preference_cost
        and document.nodes_visited == result.nodes_visited
        and document.branches_pruned == result.branches_pruned
        and assignments == expected_assignments
        and document.unassigned == result.unassigned
    )


def _object(raw: object, path: str) -> dict[str, object]:
    if not isinstance(raw, Mapping) or not all(isinstance(key, str) for key in raw):
        raise PlanValidationError("INVALID_OBJECT", path, "expected a JSON object")
    return cast(dict[str, object], dict(raw))


def _array(raw: object, path: str, minimum: int, maximum: int) -> list[object]:
    if not isinstance(raw, list):
        raise PlanValidationError("INVALID_ARRAY", path, "expected a JSON array")
    if not minimum <= len(raw) <= maximum:
        raise PlanValidationError(
            "INVALID_ARRAY_LENGTH", path, f"expected {minimum}..{maximum} entries"
        )
    return cast(list[object], raw)


def _fields(value: dict[str, object], required: set[str], path: str) -> None:
    missing = required - value.keys()
    if missing:
        raise PlanValidationError(
            "MISSING_FIELD", path, f"missing {', '.join(sorted(missing))}"
        )
    unknown = value.keys() - required
    if unknown:
        raise PlanValidationError(
            "UNKNOWN_FIELD", path, f"unknown {', '.join(sorted(unknown))}"
        )


def _string(raw: object, path: str, minimum: int, maximum: int) -> str:
    if not isinstance(raw, str) or not minimum <= len(raw) <= maximum:
        raise PlanValidationError(
            "INVALID_STRING", path, f"expected {minimum}..{maximum} characters"
        )
    return raw


def _integer(raw: object, path: str, minimum: int, maximum: int) -> int:
    if isinstance(raw, bool) or not isinstance(raw, int):
        raise PlanValidationError("INVALID_INTEGER", path, "expected an integer")
    if not minimum <= raw <= maximum:
        raise PlanValidationError(
            "INVALID_INTEGER", path, f"expected {minimum}..{maximum}"
        )
    return raw


def _number(raw: object, path: str, minimum: float, maximum: float) -> float:
    if isinstance(raw, bool) or not isinstance(raw, (int, float)):
        raise PlanValidationError("INVALID_NUMBER", path, "expected a number")
    value = float(raw)
    if not math.isfinite(value) or not minimum <= value <= maximum:
        raise PlanValidationError(
            "INVALID_NUMBER", path, f"expected a finite number in {minimum}..{maximum}"
        )
    return value


def _boolean(raw: object, path: str) -> bool:
    if not isinstance(raw, bool):
        raise PlanValidationError("INVALID_BOOLEAN", path, "expected true or false")
    return raw
