from __future__ import annotations

from pathlib import Path
from typing import Any

from dishloadout.solver import solve
from dishloadout.validation import load_scenario, parse_scenario
from tests.support import minimal_scenario


def test_solver_uses_loaded_count_after_priority_tie() -> None:
    result = solve(parse_scenario(_choice_scenario(high_priority=10)))

    assert result.optimal
    assert result.status == "partial"
    assert result.loaded_priority == 10
    assert result.loaded_count == 2
    assert [assignment.item_id for assignment in result.assignments] == [
        "cups-01",
        "cups-02",
    ]


def test_solver_uses_priority_before_loaded_count() -> None:
    result = solve(parse_scenario(_choice_scenario(high_priority=11)))

    assert result.loaded_priority == 11
    assert result.loaded_count == 1
    assert [assignment.item_id for assignment in result.assignments] == [
        "serving-tray-01"
    ]


def test_solver_uses_preference_then_stable_position_id() -> None:
    raw = minimal_scenario()
    raw["racks"][0]["positions"] = [
        _position("a-expensive", 100, ["plate"], preference=5),
        _position("z-cheap", 300, ["plate"], preference=0),
    ]

    result = solve(parse_scenario(raw))
    assert result.assignments[0].position_id == "z-cheap"

    raw["racks"][0]["positions"][0]["preference"] = 0
    tied_result = solve(parse_scenario(raw))
    assert tied_result.assignments[0].position_id == "a-expensive"


def test_solver_reports_stable_reason_for_an_unsafe_item() -> None:
    raw = minimal_scenario()
    raw["items"][0]["dishwasher_safe"] = False

    result = solve(parse_scenario(raw))

    assert result.status == "partial"
    assert result.optimal
    assert [(item.item_id, item.reason) for item in result.unassigned] == [
        ("dinner-plate-01", "NOT_DISHWASHER_SAFE")
    ]


def test_solver_marks_capacity_conflicts_without_claiming_input_invalid() -> None:
    raw = minimal_scenario()
    raw["items"][0]["quantity"] = 2

    result = solve(parse_scenario(raw))

    assert result.loaded_count == 1
    assert result.unassigned[0].item_id == "dinner-plate-02"
    assert result.unassigned[0].reason == "NO_CONFLICT_FREE_POSITION"


def test_solver_stops_at_the_explicit_node_budget() -> None:
    raw = minimal_scenario()
    raw["search"]["max_nodes"] = 1

    result = solve(parse_scenario(raw))

    assert result.status == "search-limit"
    assert not result.optimal
    assert result.nodes_visited == 1
    assert result.loaded_count == 0
    assert result.unassigned[0].reason == "SEARCH_NOT_COMPLETED"


def test_solver_completes_the_bundled_family_dinner() -> None:
    scenario_path = Path(__file__).parents[1] / "examples" / "family-dinner.json"

    result = solve(load_scenario(scenario_path))

    assert result.status == "full"
    assert result.optimal
    assert result.loaded_priority == 115
    assert result.loaded_count == 15
    assert result.nodes_visited < 10_000


def test_solver_explains_each_zero_candidate_constraint_class() -> None:
    no_kind = minimal_scenario()
    no_kind["items"][0]["kind"] = "mug"
    bad_tags = minimal_scenario()
    bad_tags["items"][0]["required_tags"] = ["missing-tag"]
    too_tall = minimal_scenario()
    too_tall["items"][0]["loaded_height_mm"] = 290
    no_fit = minimal_scenario()
    no_fit["items"][0]["footprint_width_mm"] = 500

    cases = [
        (no_kind, "NO_ACCEPTING_POSITION"),
        (bad_tags, "TAG_CONSTRAINT"),
        (too_tall, "HEIGHT_EXCEEDED"),
        (no_fit, "NO_GEOMETRIC_FIT"),
    ]
    for raw, expected_reason in cases:
        result = solve(parse_scenario(raw))
        assert result.unassigned[0].reason == expected_reason


def _choice_scenario(*, high_priority: int) -> dict[str, Any]:
    return {
        "schema_version": 1,
        "name": "Objective ordering",
        "search": {"max_nodes": 100_000},
        "racks": [
            {
                "id": "lower",
                "width_mm": 300,
                "depth_mm": 300,
                "max_height_mm": 300,
                "keepouts": [],
                "positions": [
                    _position("tray", 150, ["tray"]),
                    _position("cup-left", 80, ["cup"]),
                    _position("cup-right", 220, ["cup"]),
                ],
            }
        ],
        "items": [
            _item("serving-tray", 1, "tray", 220, 100, high_priority),
            _item("cups", 2, "cup", 100, 80, 5),
        ],
    }


def _position(
    position_id: str,
    x_mm: int,
    accepts: list[str],
    *,
    preference: int = 0,
) -> dict[str, object]:
    return {
        "id": position_id,
        "x_mm": x_mm,
        "y_mm": 150,
        "orientations_deg": [0],
        "accepts": accepts,
        "tags": ["lower-rack", "faces-spray"],
        "max_height_mm": 280,
        "preference": preference,
    }


def _item(
    item_id: str,
    quantity: int,
    kind: str,
    width_mm: int,
    depth_mm: int,
    priority: int,
) -> dict[str, object]:
    return {
        "id": item_id,
        "quantity": quantity,
        "kind": kind,
        "footprint_width_mm": width_mm,
        "footprint_depth_mm": depth_mm,
        "loaded_height_mm": 100,
        "priority": priority,
        "dishwasher_safe": True,
        "required_tags": [],
        "forbidden_tags": [],
    }
