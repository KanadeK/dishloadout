"""Immutable domain records for DishLoadout scenario version 1."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class SearchConfig:
    """Limits for one exact search."""

    max_nodes: int


@dataclass(frozen=True, slots=True)
class Rectangle:
    """Axis-aligned rectangle using a top-left origin in millimetres."""

    x_mm: float
    y_mm: float
    width_mm: float
    depth_mm: float

    @property
    def x_max_mm(self) -> float:
        return self.x_mm + self.width_mm

    @property
    def y_max_mm(self) -> float:
        return self.y_mm + self.depth_mm


@dataclass(frozen=True, slots=True)
class Keepout:
    """Named rack region that cannot contain a loaded footprint."""

    id: str
    bounds: Rectangle


@dataclass(frozen=True, slots=True)
class Position:
    """A rack anchor where one item may be centred."""

    id: str
    x_mm: float
    y_mm: float
    orientations_deg: tuple[int, ...]
    accepts: frozenset[str]
    tags: frozenset[str]
    max_height_mm: float
    preference: int


@dataclass(frozen=True, slots=True)
class Rack:
    """One independent dishwasher rack plane."""

    id: str
    width_mm: float
    depth_mm: float
    max_height_mm: float
    keepouts: tuple[Keepout, ...]
    positions: tuple[Position, ...]


@dataclass(frozen=True, slots=True)
class ItemSpec:
    """One repeated item declaration before quantity expansion."""

    id: str
    quantity: int
    kind: str
    footprint_width_mm: float
    footprint_depth_mm: float
    loaded_height_mm: float
    priority: int
    dishwasher_safe: bool
    required_tags: frozenset[str]
    forbidden_tags: frozenset[str]


@dataclass(frozen=True, slots=True)
class ItemInstance:
    """One stable item produced by expanding an item declaration."""

    id: str
    spec_id: str
    kind: str
    footprint_width_mm: float
    footprint_depth_mm: float
    loaded_height_mm: float
    priority: int
    dishwasher_safe: bool
    required_tags: frozenset[str]
    forbidden_tags: frozenset[str]


@dataclass(frozen=True, slots=True)
class PlacementCandidate:
    """One geometrically valid item-to-anchor assignment."""

    item_id: str
    rack_id: str
    position_id: str
    orientation_deg: int
    bounds: Rectangle
    priority: int
    preference: int


@dataclass(frozen=True, slots=True)
class CandidateGroup:
    """A stable item instance and all of its valid placements."""

    item: ItemInstance
    placements: tuple[PlacementCandidate, ...]


@dataclass(frozen=True, slots=True)
class UnassignedItem:
    """One expanded item omitted from a plan with a stable reason code."""

    item_id: str
    item_spec_id: str
    reason: str


@dataclass(frozen=True, slots=True)
class SolveResult:
    """An exact optimum or an explicitly incomplete search result."""

    status: str
    optimal: bool
    loaded_priority: int
    loaded_count: int
    preference_cost: int
    nodes_visited: int
    branches_pruned: int
    assignments: tuple[PlacementCandidate, ...]
    unassigned: tuple[UnassignedItem, ...]


@dataclass(frozen=True, slots=True)
class PlanAssignment:
    """One serialized placement without solver-only scoring fields."""

    item_id: str
    rack_id: str
    position_id: str
    orientation_deg: int
    bounds: Rectangle


@dataclass(frozen=True, slots=True)
class PlanDocument:
    """Typed Plan v1 content shared by rendering and verification."""

    schema_version: int
    scenario_name: str
    status: str
    optimal: bool
    loaded_priority: int
    loaded_count: int
    preference_cost: int
    max_nodes: int
    nodes_visited: int
    branches_pruned: int
    assignments: tuple[PlanAssignment, ...]
    unassigned: tuple[UnassignedItem, ...]
    artifact_json: str
    artifact_svg: str
    artifact_html: str


@dataclass(frozen=True, slots=True)
class Scenario:
    """Validated scenario accepted by candidate generation and search."""

    schema_version: int
    name: str
    search: SearchConfig
    racks: tuple[Rack, ...]
    items: tuple[ItemSpec, ...]

    @property
    def expanded_item_count(self) -> int:
        return sum(item.quantity for item in self.items)
