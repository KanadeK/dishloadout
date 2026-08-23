from __future__ import annotations

from dishloadout.candidates import build_candidate_groups
from dishloadout.model import Rectangle
from dishloadout.validation import parse_scenario
from tests.support import minimal_scenario


def test_candidate_generation_expands_stable_instance_ids() -> None:
    raw = minimal_scenario()
    raw["items"][0]["quantity"] = 2

    groups = build_candidate_groups(parse_scenario(raw))

    assert [group.item.id for group in groups] == [
        "dinner-plate-01",
        "dinner-plate-02",
    ]
    assert groups[0].placements[0].item_id == "dinner-plate-01"
    assert groups[1].placements[0].item_id == "dinner-plate-02"


def test_candidate_generation_enforces_every_declared_constraint() -> None:
    raw = minimal_scenario()
    rack = raw["racks"][0]
    item = raw["items"][0]
    item.update(
        {
            "footprint_width_mm": 40,
            "footprint_depth_mm": 80,
            "loaded_height_mm": 100,
            "required_tags": ["required"],
            "forbidden_tags": ["forbidden"],
        }
    )
    rack["keepouts"] = [
        {
            "id": "spray-tower",
            "x_mm": 280,
            "y_mm": 260,
            "width_mm": 80,
            "depth_mm": 80,
        }
    ]
    rack["positions"] = [
        _position("valid", 100, 100, ["plate"], ["required"], 150),
        _position("wrong-kind", 200, 100, ["mug"], ["required"], 150),
        _position("missing-tag", 300, 100, ["plate"], [], 150),
        _position(
            "forbidden-tag",
            400,
            100,
            ["plate"],
            ["required", "forbidden"],
            150,
        ),
        _position("too-short", 100, 300, ["plate"], ["required"], 90),
        _position("out-of-bounds", 5, 400, ["plate"], ["required"], 150),
        _position("keepout-hit", 320, 300, ["plate"], ["required"], 150),
    ]

    (group,) = build_candidate_groups(parse_scenario(raw))

    assert [
        (value.position_id, value.orientation_deg) for value in group.placements
    ] == [
        ("valid", 0),
        ("valid", 90),
    ]
    assert group.placements[0].bounds == Rectangle(80, 60, 40, 80)


def test_candidate_generation_rejects_items_not_declared_dishwasher_safe() -> None:
    raw = minimal_scenario()
    raw["items"][0]["dishwasher_safe"] = False

    (group,) = build_candidate_groups(parse_scenario(raw))

    assert group.placements == ()


def _position(
    position_id: str,
    x_mm: int,
    y_mm: int,
    accepts: list[str],
    tags: list[str],
    max_height_mm: int,
) -> dict[str, object]:
    return {
        "id": position_id,
        "x_mm": x_mm,
        "y_mm": y_mm,
        "orientations_deg": [0, 90],
        "accepts": accepts,
        "tags": tags,
        "max_height_mm": max_height_mm,
        "preference": 0,
    }
