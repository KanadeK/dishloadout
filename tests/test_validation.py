from __future__ import annotations

from copy import deepcopy
from pathlib import Path

import pytest

from dishloadout.validation import (
    MAX_INPUT_BYTES,
    ValidationError,
    load_scenario,
    parse_scenario,
)
from tests.support import minimal_scenario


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


def test_load_scenario_rejects_large_non_utf8_and_malformed_files(
    tmp_path: Path,
) -> None:
    large = tmp_path / "large.json"
    large.write_bytes(b" " * (MAX_INPUT_BYTES + 1))
    non_utf8 = tmp_path / "non-utf8.json"
    non_utf8.write_bytes(b"\xff")
    malformed = tmp_path / "malformed.json"
    malformed.write_text("{", encoding="utf-8")

    with pytest.raises(ValidationError, match="INPUT_TOO_LARGE"):
        load_scenario(large)
    with pytest.raises(ValidationError, match="INVALID_ENCODING"):
        load_scenario(non_utf8)
    with pytest.raises(ValidationError, match="INVALID_JSON"):
        load_scenario(malformed)


def test_parse_scenario_rejects_malformed_boundary_shapes() -> None:
    with pytest.raises(ValidationError, match="INVALID_OBJECT"):
        parse_scenario([])

    missing = minimal_scenario()
    del missing["name"]
    with pytest.raises(ValidationError, match="MISSING_FIELD"):
        parse_scenario(missing)

    bad_array = minimal_scenario()
    bad_array["racks"] = {}
    with pytest.raises(ValidationError, match="INVALID_ARRAY"):
        parse_scenario(bad_array)

    bad_length = minimal_scenario()
    bad_length["racks"] = []
    with pytest.raises(ValidationError, match="INVALID_ARRAY_LENGTH"):
        parse_scenario(bad_length)


def test_parse_scenario_rejects_invalid_scalar_and_constraint_values() -> None:
    non_finite = minimal_scenario()
    non_finite["racks"][0]["width_mm"] = float("nan")
    with pytest.raises(ValidationError, match="INVALID_NUMBER"):
        parse_scenario(non_finite)

    invalid_integer = minimal_scenario()
    invalid_integer["search"]["max_nodes"] = True
    with pytest.raises(ValidationError, match="INVALID_INTEGER"):
        parse_scenario(invalid_integer)

    invalid_boolean = minimal_scenario()
    invalid_boolean["items"][0]["dishwasher_safe"] = 1
    with pytest.raises(ValidationError, match="INVALID_BOOLEAN"):
        parse_scenario(invalid_boolean)

    invalid_orientation = minimal_scenario()
    invalid_orientation["racks"][0]["positions"][0]["orientations_deg"] = [45]
    with pytest.raises(ValidationError, match="INVALID_ORIENTATION"):
        parse_scenario(invalid_orientation)

    duplicate_orientation = minimal_scenario()
    duplicate_orientation["racks"][0]["positions"][0]["orientations_deg"] = [0, 0]
    with pytest.raises(ValidationError, match="DUPLICATE_VALUE"):
        parse_scenario(duplicate_orientation)


def test_parse_scenario_rejects_out_of_bounds_and_contradictory_constraints() -> None:
    keepout = minimal_scenario()
    keepout["racks"][0]["keepouts"] = [
        {
            "id": "outside",
            "x_mm": 490,
            "y_mm": 0,
            "width_mm": 20,
            "depth_mm": 20,
        }
    ]
    with pytest.raises(ValidationError, match="OUT_OF_BOUNDS"):
        parse_scenario(keepout)

    tags = minimal_scenario()
    tags["items"][0]["forbidden_tags"] = ["lower-rack"]
    with pytest.raises(ValidationError, match="CONTRADICTORY_TAGS"):
        parse_scenario(tags)
