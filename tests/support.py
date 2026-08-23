from __future__ import annotations

from typing import Any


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
