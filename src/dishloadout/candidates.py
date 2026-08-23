"""Stable placement candidate generation from a validated scenario."""

from __future__ import annotations

from dishloadout.geometry import (
    centered_bounds,
    rectangle_within,
    rectangles_overlap,
)
from dishloadout.model import (
    CandidateGroup,
    ItemInstance,
    ItemSpec,
    PlacementCandidate,
    Scenario,
)


def expand_items(scenario: Scenario) -> tuple[ItemInstance, ...]:
    """Expand item quantities into stable, two-digit-minimum instance IDs."""

    instances: list[ItemInstance] = []
    for item in scenario.items:
        digits = max(2, len(str(item.quantity)))
        for number in range(1, item.quantity + 1):
            instances.append(_instance(item, f"{item.id}-{number:0{digits}d}"))
    return tuple(instances)


def build_candidate_groups(scenario: Scenario) -> tuple[CandidateGroup, ...]:
    """Return every valid placement for each expanded item in stable order."""

    return tuple(
        CandidateGroup(item, _placements_for_item(scenario, item))
        for item in expand_items(scenario)
    )


def _instance(item: ItemSpec, instance_id: str) -> ItemInstance:
    return ItemInstance(
        instance_id,
        item.id,
        item.kind,
        item.footprint_width_mm,
        item.footprint_depth_mm,
        item.loaded_height_mm,
        item.priority,
        item.dishwasher_safe,
        item.required_tags,
        item.forbidden_tags,
    )


def _placements_for_item(
    scenario: Scenario, item: ItemInstance
) -> tuple[PlacementCandidate, ...]:
    if not item.dishwasher_safe:
        return ()

    placements: list[PlacementCandidate] = []
    for rack in scenario.racks:
        for position in rack.positions:
            if item.kind not in position.accepts:
                continue
            if not item.required_tags <= position.tags:
                continue
            if item.forbidden_tags & position.tags:
                continue
            if item.loaded_height_mm > position.max_height_mm:
                continue
            for orientation_deg in position.orientations_deg:
                bounds = centered_bounds(
                    center_x_mm=position.x_mm,
                    center_y_mm=position.y_mm,
                    width_mm=item.footprint_width_mm,
                    depth_mm=item.footprint_depth_mm,
                    orientation_deg=orientation_deg,
                )
                if not rectangle_within(
                    bounds, width_mm=rack.width_mm, depth_mm=rack.depth_mm
                ):
                    continue
                if any(
                    rectangles_overlap(bounds, keepout.bounds)
                    for keepout in rack.keepouts
                ):
                    continue
                placements.append(
                    PlacementCandidate(
                        item.id,
                        rack.id,
                        position.id,
                        orientation_deg,
                        bounds,
                        item.priority,
                        position.preference,
                    )
                )
    return tuple(placements)
