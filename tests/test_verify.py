from __future__ import annotations

import json
from copy import deepcopy
from pathlib import Path
from typing import Any, cast

import pytest

from dishloadout.model import Scenario
from dishloadout.render import create_plan_document, plan_json
from dishloadout.solver import solve
from dishloadout.validation import load_scenario, parse_scenario
from dishloadout.verify import (
    MAX_PLAN_BYTES,
    PlanValidationError,
    load_plan,
    parse_plan,
    verify_plan,
)
from tests.support import minimal_scenario


def test_verifier_accepts_a_fresh_exact_plan() -> None:
    scenario = parse_scenario(minimal_scenario())
    document = parse_plan(
        json.loads(plan_json(create_plan_document(scenario, solve(scenario))))
    )

    assert verify_plan(scenario, document) == ()


def test_verifier_rejects_duplicate_position_and_collision() -> None:
    scenario = load_scenario(_example_path())
    data = _plan_data(scenario)
    first = data["assignments"][0]
    second = data["assignments"][1]
    second["rack_id"] = first["rack_id"]
    second["position_id"] = first["position_id"]
    second["orientation_deg"] = first["orientation_deg"]
    second["bounds_mm"] = deepcopy(first["bounds_mm"])

    codes = {issue.code for issue in verify_plan(scenario, parse_plan(data))}

    assert "DUPLICATE_POSITION" in codes
    assert "COLLISION" in codes


def test_verifier_rejects_tampered_bounds_and_unknown_item() -> None:
    scenario = parse_scenario(minimal_scenario())
    data = _plan_data(scenario)
    data["assignments"][0]["bounds_mm"]["x_mm"] += 1
    data["assignments"][0]["item_id"] = "invented-item-01"

    codes = {issue.code for issue in verify_plan(scenario, parse_plan(data))}

    assert "UNKNOWN_ITEM" in codes
    assert "ITEM_COVERAGE_MISMATCH" in codes


def test_verifier_rejects_a_plan_after_height_or_tag_constraints_change() -> None:
    original_raw = minimal_scenario()
    original = parse_scenario(original_raw)
    document = parse_plan(
        json.loads(plan_json(create_plan_document(original, solve(original))))
    )

    height_raw = deepcopy(original_raw)
    height_raw["racks"][0]["positions"][0]["max_height_mm"] = 100
    height_codes = {
        issue.code for issue in verify_plan(parse_scenario(height_raw), document)
    }

    tag_raw = deepcopy(original_raw)
    tag_raw["racks"][0]["positions"][0]["tags"] = ["lower-rack"]
    tag_codes = {issue.code for issue in verify_plan(parse_scenario(tag_raw), document)}

    assert "CONSTRAINT_VIOLATION" in height_codes
    assert "CONSTRAINT_VIOLATION" in tag_codes


def test_verifier_rejects_scenario_and_objective_mismatches() -> None:
    scenario = parse_scenario(minimal_scenario())
    data = _plan_data(scenario)
    data["scenario_name"] = "Another dishwasher"
    data["objective"]["loaded_priority"] = 999

    codes = {issue.code for issue in verify_plan(scenario, parse_plan(data))}

    assert "SCENARIO_MISMATCH" in codes
    assert "OBJECTIVE_MISMATCH" in codes


def test_load_plan_rejects_large_non_utf8_and_malformed_files(tmp_path: Path) -> None:
    large = tmp_path / "large.json"
    large.write_bytes(b" " * (MAX_PLAN_BYTES + 1))
    non_utf8 = tmp_path / "non-utf8.json"
    non_utf8.write_bytes(b"\xff")
    malformed = tmp_path / "malformed.json"
    malformed.write_text("{", encoding="utf-8")

    with pytest.raises(PlanValidationError, match="PLAN_TOO_LARGE"):
        load_plan(large)
    with pytest.raises(PlanValidationError, match="INVALID_ENCODING"):
        load_plan(non_utf8)
    with pytest.raises(PlanValidationError, match="INVALID_JSON"):
        load_plan(malformed)


def test_parse_plan_rejects_malformed_boundary_values() -> None:
    scenario = parse_scenario(minimal_scenario())
    valid = _plan_data(scenario)

    with pytest.raises(PlanValidationError, match="INVALID_OBJECT"):
        parse_plan([])

    missing = deepcopy(valid)
    del missing["status"]
    with pytest.raises(PlanValidationError, match="MISSING_FIELD"):
        parse_plan(missing)

    unknown = deepcopy(valid)
    unknown["mystery"] = True
    with pytest.raises(PlanValidationError, match="UNKNOWN_FIELD"):
        parse_plan(unknown)

    invalid_status = deepcopy(valid)
    invalid_status["status"] = "maybe"
    with pytest.raises(PlanValidationError, match="INVALID_STATUS"):
        parse_plan(invalid_status)

    invalid_boolean = deepcopy(valid)
    invalid_boolean["optimal"] = 1
    with pytest.raises(PlanValidationError, match="INVALID_BOOLEAN"):
        parse_plan(invalid_boolean)

    invalid_orientation = deepcopy(valid)
    invalid_orientation["assignments"][0]["orientation_deg"] = 45
    with pytest.raises(PlanValidationError, match="INVALID_ORIENTATION"):
        parse_plan(invalid_orientation)


def test_verifier_reports_duplicate_and_corrupt_unassigned_records() -> None:
    scenario = load_scenario(_ROOT_EXAMPLES / "overloaded-party.json")
    data = _plan_data(scenario)
    duplicate = deepcopy(data["unassigned"][0])
    duplicate["item_spec_id"] = "wrong-spec"
    duplicate["reason"] = "MADE_UP_REASON"
    data["unassigned"].append(duplicate)

    codes = {issue.code for issue in verify_plan(scenario, parse_plan(data))}

    assert "DUPLICATE_UNASSIGNED_ITEM" in codes
    assert "ITEM_SPEC_MISMATCH" in codes
    assert "UNKNOWN_REASON" in codes


def test_verifier_reports_metadata_stats_status_and_duplicate_item_tampering() -> None:
    scenario = parse_scenario(minimal_scenario())
    data = _plan_data(scenario)
    data["artifacts"]["json"] = "other.json"
    data["search"]["max_nodes"] -= 1
    data["search"]["nodes_visited"] = data["search"]["max_nodes"] + 1
    data["status"] = "partial"
    data["assignments"].append(deepcopy(data["assignments"][0]))

    codes = {issue.code for issue in verify_plan(scenario, parse_plan(data))}

    assert "ARTIFACT_NAME_MISMATCH" in codes
    assert "SEARCH_CONFIG_MISMATCH" in codes
    assert "INVALID_SEARCH_STATS" in codes
    assert "STATUS_MISMATCH" in codes
    assert "DUPLICATE_ITEM_ASSIGNMENT" in codes


def _plan_data(scenario: Scenario) -> dict[str, Any]:
    return cast(
        dict[str, Any],
        json.loads(plan_json(create_plan_document(scenario, solve(scenario)))),
    )


def _example_path() -> Path:
    return Path(__file__).parents[1] / "examples" / "family-dinner.json"


_ROOT_EXAMPLES = Path(__file__).parents[1] / "examples"
