"""Exact bounded branch-and-bound search for a validated scenario."""

from __future__ import annotations

from collections import defaultdict

from dishloadout.candidates import build_candidate_groups
from dishloadout.geometry import rectangles_overlap
from dishloadout.model import (
    CandidateGroup,
    PlacementCandidate,
    Scenario,
    SolveResult,
    UnassignedItem,
)

CandidateKey = tuple[str, str, int]
Score = tuple[int, int, int]
Signature = tuple[tuple[str, str, str, str], ...]


def solve(scenario: Scenario) -> SolveResult:
    """Return the exact lexicographic optimum or a marked search-limit result."""

    original_groups = build_candidate_groups(scenario)
    ordered_groups = _search_order(original_groups)
    item_ids = tuple(sorted(group.item.id for group in original_groups))
    suffix_priority, suffix_count = _potential_suffixes(ordered_groups)

    nodes_visited = 0
    branches_pruned = 0
    exhausted = False
    current_assignments: list[PlacementCandidate] = []
    occupied_positions: set[tuple[str, str]] = set()
    last_key_by_spec: dict[str, CandidateKey] = {}
    closed_specs: set[str] = set()
    best_assignments: tuple[PlacementCandidate, ...] = ()
    best_score: Score = (0, 0, 0)
    best_signature = _signature(item_ids, best_assignments)

    def visit(
        index: int,
        loaded_priority: int,
        loaded_count: int,
        preference_cost: int,
    ) -> None:
        nonlocal nodes_visited
        nonlocal branches_pruned
        nonlocal exhausted
        nonlocal best_assignments
        nonlocal best_score
        nonlocal best_signature

        if exhausted:
            return
        if nodes_visited >= scenario.search.max_nodes:
            exhausted = True
            return
        nodes_visited += 1

        assignments = tuple(
            sorted(current_assignments, key=lambda value: value.item_id)
        )
        score = (loaded_priority, loaded_count, -preference_cost)
        signature = _signature(item_ids, assignments)
        if score > best_score or (score == best_score and signature < best_signature):
            best_assignments = assignments
            best_score = score
            best_signature = signature

        if index == len(ordered_groups):
            return
        if _cannot_improve(
            best_score,
            loaded_priority + suffix_priority[index],
            loaded_count + suffix_count[index],
            preference_cost,
        ):
            branches_pruned += 1
            return

        group = ordered_groups[index]
        spec_id = group.item.spec_id
        if spec_id not in closed_specs:
            floor = last_key_by_spec.get(spec_id)
            for candidate in group.placements:
                candidate_key = _candidate_key(candidate)
                if floor is not None and candidate_key <= floor:
                    continue
                position_key = (candidate.rack_id, candidate.position_id)
                if position_key in occupied_positions:
                    continue
                if any(
                    placed.rack_id == candidate.rack_id
                    and rectangles_overlap(placed.bounds, candidate.bounds)
                    for placed in current_assignments
                ):
                    continue

                previous_key = last_key_by_spec.get(spec_id)
                current_assignments.append(candidate)
                occupied_positions.add(position_key)
                last_key_by_spec[spec_id] = candidate_key
                visit(
                    index + 1,
                    loaded_priority + candidate.priority,
                    loaded_count + 1,
                    preference_cost + candidate.preference,
                )
                current_assignments.pop()
                occupied_positions.remove(position_key)
                if previous_key is None:
                    del last_key_by_spec[spec_id]
                else:
                    last_key_by_spec[spec_id] = previous_key
                if exhausted:
                    return

            closed_specs.add(spec_id)
            visit(index + 1, loaded_priority, loaded_count, preference_cost)
            closed_specs.remove(spec_id)
        else:
            visit(index + 1, loaded_priority, loaded_count, preference_cost)

    visit(0, 0, 0, 0)

    assigned_ids = {assignment.item_id for assignment in best_assignments}
    unassigned = tuple(
        UnassignedItem(
            group.item.id,
            group.item.spec_id,
            _unassigned_reason(scenario, group, exhausted),
        )
        for group in original_groups
        if group.item.id not in assigned_ids
    )
    if exhausted:
        status = "search-limit"
    elif unassigned:
        status = "partial"
    else:
        status = "full"
    return SolveResult(
        status,
        not exhausted,
        best_score[0],
        best_score[1],
        -best_score[2],
        nodes_visited,
        branches_pruned,
        best_assignments,
        unassigned,
    )


def _search_order(groups: tuple[CandidateGroup, ...]) -> tuple[CandidateGroup, ...]:
    by_spec: dict[str, list[CandidateGroup]] = defaultdict(list)
    for group in groups:
        by_spec[group.item.spec_id].append(group)
    spec_ids = sorted(
        by_spec,
        key=lambda spec_id: (
            len(by_spec[spec_id][0].placements),
            -by_spec[spec_id][0].item.priority,
            spec_id,
        ),
    )
    return tuple(group for spec_id in spec_ids for group in by_spec[spec_id])


def _potential_suffixes(
    groups: tuple[CandidateGroup, ...],
) -> tuple[tuple[int, ...], tuple[int, ...]]:
    priorities = [0] * (len(groups) + 1)
    counts = [0] * (len(groups) + 1)
    for index in range(len(groups) - 1, -1, -1):
        can_place = bool(groups[index].placements)
        priorities[index] = priorities[index + 1] + (
            groups[index].item.priority if can_place else 0
        )
        counts[index] = counts[index + 1] + int(can_place)
    return tuple(priorities), tuple(counts)


def _cannot_improve(
    best_score: Score,
    maximum_priority: int,
    maximum_count: int,
    current_preference: int,
) -> bool:
    if maximum_priority != best_score[0]:
        return maximum_priority < best_score[0]
    if maximum_count != best_score[1]:
        return maximum_count < best_score[1]
    return current_preference > -best_score[2]


def _candidate_key(candidate: PlacementCandidate) -> CandidateKey:
    return candidate.rack_id, candidate.position_id, candidate.orientation_deg


def _signature(
    item_ids: tuple[str, ...], assignments: tuple[PlacementCandidate, ...]
) -> Signature:
    by_item = {assignment.item_id: assignment for assignment in assignments}
    return tuple(
        (
            "0",
            by_item[item_id].rack_id,
            by_item[item_id].position_id,
            f"{by_item[item_id].orientation_deg:03d}",
        )
        if item_id in by_item
        else ("1", "", "", "")
        for item_id in item_ids
    )


def _unassigned_reason(
    scenario: Scenario, group: CandidateGroup, exhausted: bool
) -> str:
    item = group.item
    if not item.dishwasher_safe:
        return "NOT_DISHWASHER_SAFE"
    if group.placements:
        return "SEARCH_NOT_COMPLETED" if exhausted else "NO_CONFLICT_FREE_POSITION"

    positions = [position for rack in scenario.racks for position in rack.positions]
    accepted = [position for position in positions if item.kind in position.accepts]
    if not accepted:
        return "NO_ACCEPTING_POSITION"
    tagged = [
        position
        for position in accepted
        if item.required_tags <= position.tags
        and not item.forbidden_tags & position.tags
    ]
    if not tagged:
        return "TAG_CONSTRAINT"
    if not any(item.loaded_height_mm <= position.max_height_mm for position in tagged):
        return "HEIGHT_EXCEEDED"
    return "NO_GEOMETRIC_FIT"
