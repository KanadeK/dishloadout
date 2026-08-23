"""Strict parsing at the JSON trust boundary."""

from __future__ import annotations

import json
import math
import re
from collections.abc import Mapping
from pathlib import Path
from typing import cast

from dishloadout.model import (
    ItemSpec,
    Keepout,
    Position,
    Rack,
    Rectangle,
    Scenario,
    SearchConfig,
)

MAX_INPUT_BYTES = 1_048_576
MAX_RACKS = 4
MAX_POSITIONS = 128
MAX_EXPANDED_ITEMS = 64
MAX_KEEPOUTS_PER_RACK = 32
MAX_SEARCH_NODES = 5_000_000

_SLUG = re.compile(r"[a-z0-9](?:[a-z0-9-]{0,62}[a-z0-9])?\Z")


class ValidationError(ValueError):
    """A stable validation failure with a machine-readable reason code."""

    def __init__(self, code: str, path: str, message: str) -> None:
        self.code = code
        self.path = path
        super().__init__(f"{code} at {path}: {message}")


def load_scenario(path: Path) -> Scenario:
    """Read and validate a UTF-8 JSON scenario from ``path``."""

    if path.stat().st_size > MAX_INPUT_BYTES:
        raise ValidationError(
            "INPUT_TOO_LARGE",
            "$",
            f"scenario exceeds {MAX_INPUT_BYTES} bytes",
        )
    raw_bytes = path.read_bytes()
    try:
        raw_text = raw_bytes.decode("utf-8")
    except UnicodeDecodeError as error:
        raise ValidationError(
            "INVALID_ENCODING", "$", "scenario must be UTF-8"
        ) from error
    try:
        raw = json.loads(raw_text)
    except json.JSONDecodeError as error:
        raise ValidationError(
            "INVALID_JSON",
            "$",
            f"line {error.lineno}, column {error.colno}: {error.msg}",
        ) from error
    return parse_scenario(raw)


def parse_scenario(raw: object) -> Scenario:
    """Validate a decoded JSON value as scenario schema version 1."""

    root = _object(raw, "$")
    _fields(
        root,
        required={"schema_version", "name", "search", "racks", "items"},
        path="$",
    )
    schema_version = _integer(root["schema_version"], "$.schema_version", 1, 1)
    name = _text(root["name"], "$.name", 1, 100)
    search = _parse_search(root["search"])
    racks = _parse_racks(root["racks"])
    items = _parse_items(root["items"])
    return Scenario(schema_version, name, search, racks, items)


def _parse_search(raw: object) -> SearchConfig:
    value = _object(raw, "$.search")
    _fields(value, required={"max_nodes"}, path="$.search")
    return SearchConfig(
        max_nodes=_integer(
            value["max_nodes"], "$.search.max_nodes", 1, MAX_SEARCH_NODES
        )
    )


def _parse_racks(raw: object) -> tuple[Rack, ...]:
    values = _array(raw, "$.racks", 1, MAX_RACKS)
    racks: list[Rack] = []
    rack_ids: set[str] = set()
    position_ids: set[str] = set()
    position_count = 0

    for index, entry in enumerate(values):
        path = f"$.racks[{index}]"
        value = _object(entry, path)
        _fields(
            value,
            required={
                "id",
                "width_mm",
                "depth_mm",
                "max_height_mm",
                "keepouts",
                "positions",
            },
            path=path,
        )
        rack_id = _slug(value["id"], f"{path}.id")
        _unique(rack_id, rack_ids, "DUPLICATE_RACK_ID", f"{path}.id")
        width_mm = _number(value["width_mm"], f"{path}.width_mm", 1, 2_000)
        depth_mm = _number(value["depth_mm"], f"{path}.depth_mm", 1, 2_000)
        max_height_mm = _number(
            value["max_height_mm"], f"{path}.max_height_mm", 1, 1_000
        )
        keepouts = _parse_keepouts(value["keepouts"], path, width_mm, depth_mm)
        positions = _parse_positions(
            value["positions"],
            path,
            width_mm,
            depth_mm,
            max_height_mm,
            position_ids,
        )
        position_count += len(positions)
        if position_count > MAX_POSITIONS:
            raise ValidationError(
                "TOO_MANY_POSITIONS",
                "$.racks",
                f"at most {MAX_POSITIONS} positions are allowed",
            )
        racks.append(
            Rack(
                rack_id,
                width_mm,
                depth_mm,
                max_height_mm,
                keepouts,
                positions,
            )
        )
    return tuple(racks)


def _parse_keepouts(
    raw: object,
    rack_path: str,
    rack_width_mm: float,
    rack_depth_mm: float,
) -> tuple[Keepout, ...]:
    path = f"{rack_path}.keepouts"
    values = _array(raw, path, 0, MAX_KEEPOUTS_PER_RACK)
    keepouts: list[Keepout] = []
    ids: set[str] = set()
    for index, entry in enumerate(values):
        item_path = f"{path}[{index}]"
        value = _object(entry, item_path)
        _fields(
            value,
            required={"id", "x_mm", "y_mm", "width_mm", "depth_mm"},
            path=item_path,
        )
        keepout_id = _slug(value["id"], f"{item_path}.id")
        _unique(keepout_id, ids, "DUPLICATE_KEEPOUT_ID", f"{item_path}.id")
        x_mm = _number(value["x_mm"], f"{item_path}.x_mm", 0, rack_width_mm)
        y_mm = _number(value["y_mm"], f"{item_path}.y_mm", 0, rack_depth_mm)
        width_mm = _number(value["width_mm"], f"{item_path}.width_mm", 1, rack_width_mm)
        depth_mm = _number(value["depth_mm"], f"{item_path}.depth_mm", 1, rack_depth_mm)
        if x_mm + width_mm > rack_width_mm or y_mm + depth_mm > rack_depth_mm:
            raise ValidationError(
                "OUT_OF_BOUNDS",
                item_path,
                "keepout extends beyond rack bounds",
            )
        keepouts.append(Keepout(keepout_id, Rectangle(x_mm, y_mm, width_mm, depth_mm)))
    return tuple(keepouts)


def _parse_positions(
    raw: object,
    rack_path: str,
    rack_width_mm: float,
    rack_depth_mm: float,
    rack_height_mm: float,
    position_ids: set[str],
) -> tuple[Position, ...]:
    path = f"{rack_path}.positions"
    values = _array(raw, path, 1, MAX_POSITIONS)
    positions: list[Position] = []
    for index, entry in enumerate(values):
        item_path = f"{path}[{index}]"
        value = _object(entry, item_path)
        _fields(
            value,
            required={
                "id",
                "x_mm",
                "y_mm",
                "orientations_deg",
                "accepts",
                "tags",
                "max_height_mm",
                "preference",
            },
            path=item_path,
        )
        position_id = _slug(value["id"], f"{item_path}.id")
        _unique(
            position_id,
            position_ids,
            "DUPLICATE_POSITION_ID",
            f"{item_path}.id",
        )
        x_mm = _number(value["x_mm"], f"{item_path}.x_mm", 0, rack_width_mm)
        y_mm = _number(value["y_mm"], f"{item_path}.y_mm", 0, rack_depth_mm)
        orientations = _orientations(
            value["orientations_deg"], f"{item_path}.orientations_deg"
        )
        accepts = _slug_set(value["accepts"], f"{item_path}.accepts", allow_empty=False)
        tags = _slug_set(value["tags"], f"{item_path}.tags", allow_empty=True)
        max_height_mm = _number(
            value["max_height_mm"],
            f"{item_path}.max_height_mm",
            1,
            rack_height_mm,
        )
        preference = _integer(value["preference"], f"{item_path}.preference", 0, 10_000)
        positions.append(
            Position(
                position_id,
                x_mm,
                y_mm,
                orientations,
                accepts,
                tags,
                max_height_mm,
                preference,
            )
        )
    return tuple(positions)


def _parse_items(raw: object) -> tuple[ItemSpec, ...]:
    values = _array(raw, "$.items", 1, MAX_EXPANDED_ITEMS)
    items: list[ItemSpec] = []
    ids: set[str] = set()
    expanded_count = 0
    for index, entry in enumerate(values):
        path = f"$.items[{index}]"
        value = _object(entry, path)
        _fields(
            value,
            required={
                "id",
                "quantity",
                "kind",
                "footprint_width_mm",
                "footprint_depth_mm",
                "loaded_height_mm",
                "priority",
                "dishwasher_safe",
                "required_tags",
                "forbidden_tags",
            },
            path=path,
        )
        item_id = _slug(value["id"], f"{path}.id")
        _unique(item_id, ids, "DUPLICATE_ITEM_ID", f"{path}.id")
        quantity = _integer(
            value["quantity"], f"{path}.quantity", 1, MAX_EXPANDED_ITEMS
        )
        expanded_count += quantity
        if expanded_count > MAX_EXPANDED_ITEMS:
            raise ValidationError(
                "TOO_MANY_ITEMS",
                "$.items",
                f"expanded quantity exceeds {MAX_EXPANDED_ITEMS}",
            )
        required_tags = _slug_set(
            value["required_tags"], f"{path}.required_tags", allow_empty=True
        )
        forbidden_tags = _slug_set(
            value["forbidden_tags"], f"{path}.forbidden_tags", allow_empty=True
        )
        overlap = required_tags & forbidden_tags
        if overlap:
            raise ValidationError(
                "CONTRADICTORY_TAGS",
                path,
                f"tags are both required and forbidden: {', '.join(sorted(overlap))}",
            )
        items.append(
            ItemSpec(
                item_id,
                quantity,
                _slug(value["kind"], f"{path}.kind"),
                _number(
                    value["footprint_width_mm"],
                    f"{path}.footprint_width_mm",
                    1,
                    1_000,
                ),
                _number(
                    value["footprint_depth_mm"],
                    f"{path}.footprint_depth_mm",
                    1,
                    1_000,
                ),
                _number(
                    value["loaded_height_mm"],
                    f"{path}.loaded_height_mm",
                    1,
                    1_000,
                ),
                _integer(value["priority"], f"{path}.priority", 1, 1_000),
                _boolean(value["dishwasher_safe"], f"{path}.dishwasher_safe"),
                required_tags,
                forbidden_tags,
            )
        )
    return tuple(items)


def _object(raw: object, path: str) -> dict[str, object]:
    if not isinstance(raw, Mapping) or not all(isinstance(key, str) for key in raw):
        raise ValidationError("INVALID_OBJECT", path, "expected a JSON object")
    return cast(dict[str, object], dict(raw))


def _array(raw: object, path: str, minimum: int, maximum: int) -> list[object]:
    if not isinstance(raw, list):
        raise ValidationError("INVALID_ARRAY", path, "expected a JSON array")
    if not minimum <= len(raw) <= maximum:
        raise ValidationError(
            "INVALID_ARRAY_LENGTH",
            path,
            f"expected {minimum}..{maximum} entries",
        )
    return cast(list[object], raw)


def _fields(value: dict[str, object], *, required: set[str], path: str) -> None:
    missing = required - value.keys()
    if missing:
        raise ValidationError(
            "MISSING_FIELD", path, f"missing {', '.join(sorted(missing))}"
        )
    unknown = value.keys() - required
    if unknown:
        raise ValidationError(
            "UNKNOWN_FIELD", path, f"unknown {', '.join(sorted(unknown))}"
        )


def _text(raw: object, path: str, minimum: int, maximum: int) -> str:
    if not isinstance(raw, str) or not minimum <= len(raw) <= maximum:
        raise ValidationError(
            "INVALID_STRING", path, f"expected {minimum}..{maximum} characters"
        )
    return raw


def _slug(raw: object, path: str) -> str:
    value = _text(raw, path, 1, 64)
    if not _SLUG.fullmatch(value):
        raise ValidationError(
            "INVALID_SLUG", path, "use lowercase ASCII letters, digits, and hyphens"
        )
    return value


def _number(raw: object, path: str, minimum: float, maximum: float) -> float:
    if isinstance(raw, bool) or not isinstance(raw, (int, float)):
        raise ValidationError("INVALID_NUMBER", path, "expected a number")
    value = float(raw)
    if not math.isfinite(value) or not minimum <= value <= maximum:
        raise ValidationError(
            "INVALID_NUMBER",
            path,
            f"expected a finite number in {minimum}..{maximum}",
        )
    return value


def _integer(raw: object, path: str, minimum: int, maximum: int) -> int:
    if isinstance(raw, bool) or not isinstance(raw, int):
        raise ValidationError("INVALID_INTEGER", path, "expected an integer")
    if not minimum <= raw <= maximum:
        raise ValidationError("INVALID_INTEGER", path, f"expected {minimum}..{maximum}")
    return raw


def _boolean(raw: object, path: str) -> bool:
    if not isinstance(raw, bool):
        raise ValidationError("INVALID_BOOLEAN", path, "expected true or false")
    return raw


def _slug_set(raw: object, path: str, *, allow_empty: bool) -> frozenset[str]:
    values = _array(raw, path, 0 if allow_empty else 1, 64)
    parsed = [_slug(value, f"{path}[{index}]") for index, value in enumerate(values)]
    if len(parsed) != len(set(parsed)):
        raise ValidationError("DUPLICATE_VALUE", path, "values must be unique")
    return frozenset(parsed)


def _orientations(raw: object, path: str) -> tuple[int, ...]:
    values = _array(raw, path, 1, 2)
    parsed = tuple(
        _integer(value, f"{path}[{index}]", 0, 90) for index, value in enumerate(values)
    )
    if any(value not in {0, 90} for value in parsed):
        raise ValidationError(
            "INVALID_ORIENTATION", path, "only 0 and 90 are supported"
        )
    if len(parsed) != len(set(parsed)):
        raise ValidationError("DUPLICATE_VALUE", path, "orientations must be unique")
    return tuple(sorted(parsed))


def _unique(value: str, seen: set[str], code: str, path: str) -> None:
    if value in seen:
        raise ValidationError(code, path, f"duplicate id {value!r}")
    seen.add(value)
