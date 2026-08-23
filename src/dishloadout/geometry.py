"""Rectangle operations for discrete rack placement."""

from __future__ import annotations

from dishloadout.model import Rectangle


def centered_bounds(
    *,
    center_x_mm: float,
    center_y_mm: float,
    width_mm: float,
    depth_mm: float,
    orientation_deg: int,
) -> Rectangle:
    """Return a loaded footprint centred on an anchor at 0 or 90 degrees."""

    if orientation_deg == 90:
        width_mm, depth_mm = depth_mm, width_mm
    elif orientation_deg != 0:
        raise ValueError(f"unsupported orientation {orientation_deg}")
    return Rectangle(
        center_x_mm - width_mm / 2,
        center_y_mm - depth_mm / 2,
        width_mm,
        depth_mm,
    )


def rectangles_overlap(left: Rectangle, right: Rectangle) -> bool:
    """Return whether two rectangle interiors overlap; touching is allowed."""

    return (
        left.x_mm < right.x_max_mm
        and right.x_mm < left.x_max_mm
        and left.y_mm < right.y_max_mm
        and right.y_mm < left.y_max_mm
    )


def rectangle_within(rectangle: Rectangle, *, width_mm: float, depth_mm: float) -> bool:
    """Return whether a rectangle is fully inside a rack plane."""

    return (
        rectangle.x_mm >= 0
        and rectangle.y_mm >= 0
        and rectangle.x_max_mm <= width_mm
        and rectangle.y_max_mm <= depth_mm
    )
