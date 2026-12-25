"""Geometry types and bounds used by model elements."""

from typing import Literal

from compas.datastructures import Mesh
from compas.geometry import Box
from compas.geometry import Brep
from compas.geometry import Frame
from compas.geometry import Line
from compas.geometry import Polygon
from compas.geometry import Shape
from compas.geometry import aabb_from_points

type ElementGeometry = Mesh | Brep | Shape | Line | Polygon
CollisionGeometryStage = Literal["model", "final"]


def element_geometry_bounds(geometry: ElementGeometry, *, oriented: bool = False) -> Box:
    """Return independent bounds for an element's evaluated geometry."""
    if isinstance(geometry, Line):
        if oriented and geometry.length > 0:
            frame = Frame.from_plane((geometry.midpoint, geometry.direction))
            return Box(0, 0, geometry.length, frame=frame)
        return aabb_from_points((geometry.start, geometry.end))
    return (geometry.obb if oriented else geometry.aabb).copy()
