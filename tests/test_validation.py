from __future__ import annotations

from copy import deepcopy
from typing import Any

import pytest

from dishloadout.validation import ValidationError, parse_scenario


def minimal_scenario() -> dict[str, Any]:
    return {
        "schema_version": 1,
        "name": "Weeknight load",
        "search": {"max_nodes": 10_000},
        "racks": [
            {
                "id": "lower",
                "width_mm": 500,
                "depth_mm": 500,
                "max_height_mm": 300,
                "keepouts": [],
                "positions": [
                    {
                        "id": "plate-1",
                        "x_mm": 100,
                        "y_mm": 200,
                        "orientations_deg": [0, 90],
                        "accepts": ["plate"],
                        "tags": ["lower-rack", "faces-spray"],
                        "max_height_mm": 280,
                        "preference": 0,
                    }
                ],
            }
        ],
        "items": [
            {
                "id": "dinner-plate",
                "quantity": 1,
                "kind": "plate",
                "footprint_width_mm": 18,
                "footprint_depth_mm": 240,
                "loaded_height_mm": 270,
                "priority": 10,
                "dishwasher_safe": True,
                "required_tags": ["lower-rack", "faces-spray"],
                "forbidden_tags": [],
            }
        ],
    }


def test_parse_scenario_returns_immutable_domain_records() -> None:
    scenario = parse_scenario(minimal_scenario())

    assert scenario.name == "Weeknight load"
    assert scenario.search.max_nodes == 10_000
    assert scenario.racks[0].positions[0].orientations_deg == (0, 90)
    assert scenario.items[0].required_tags == frozenset({"lower-rack", "faces-spray"})


def test_parse_scenario_rejects_duplicate_position_ids() -> None:
    raw = minimal_scenario()
    rack = raw["racks"][0]
    rack["positions"].append(dict(rack["positions"][0]))

    with pytest.raises(ValidationError, match="DUPLICATE_POSITION_ID"):
        parse_scenario(raw)


def test_parse_scenario_rejects_boolean_where_number_is_required() -> None:
    raw = minimal_scenario()
    raw["racks"][0]["width_mm"] = True

    with pytest.raises(ValidationError, match="INVALID_NUMBER"):
        parse_scenario(raw)


def test_parse_scenario_rejects_more_than_64_expanded_items() -> None:
    raw = minimal_scenario()
    raw["items"][0]["quantity"] = 64
    extra_item = deepcopy(raw["items"][0])
    extra_item["id"] = "extra-plate"
    extra_item["quantity"] = 1
    raw["items"].append(extra_item)

    with pytest.raises(ValidationError, match="TOO_MANY_ITEMS"):
        parse_scenario(raw)


def test_parse_scenario_rejects_unknown_fields() -> None:
    raw = minimal_scenario()
    raw["mystery"] = "ignored by a loose parser"

    with pytest.raises(ValidationError, match="UNKNOWN_FIELD"):
        parse_scenario(raw)
