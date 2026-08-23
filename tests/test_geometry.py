from __future__ import annotations

import pytest

from dishloadout.geometry import centered_bounds, rectangles_overlap
from dishloadout.model import Rectangle


def test_rectangles_overlap_only_when_interiors_intersect() -> None:
    left = Rectangle(0, 0, 20, 20)

    assert rectangles_overlap(left, Rectangle(10, 10, 20, 20))
    assert not rectangles_overlap(left, Rectangle(20, 0, 20, 20))
    assert not rectangles_overlap(left, Rectangle(0, 20, 20, 20))


def test_centered_bounds_rotates_loaded_footprint() -> None:
    bounds = centered_bounds(
        center_x_mm=100,
        center_y_mm=80,
        width_mm=20,
        depth_mm=40,
        orientation_deg=90,
    )

    assert bounds == Rectangle(80, 70, 40, 20)


def test_centered_bounds_fails_fast_for_an_internal_invalid_orientation() -> None:
    with pytest.raises(ValueError, match="unsupported orientation"):
        centered_bounds(
            center_x_mm=0,
            center_y_mm=0,
            width_mm=20,
            depth_mm=40,
            orientation_deg=45,
        )
