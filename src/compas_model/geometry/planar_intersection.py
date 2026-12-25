"""Intersect Core planar regions in a common 3D plane."""

from shapely.geometry import Polygon as ShapelyPolygon

from compas.geometry import Frame
from compas.geometry import PlanarRegion
from compas.geometry import Polygon
from compas.geometry import Transformation
from compas.geometry import boolean_intersection_polygon_polygon
from compas.geometry import bounding_box
from compas.linalg import transform_points


class NonCoplanarRegionsError(ValueError):
    """Error raised when planar-region operands do not share a plane."""


def intersection_planar_region_planar_region(
    region_a: PlanarRegion,
    region_b: PlanarRegion,
    tolerance: float = 1e-6,
    minimum_area: float = 0.0,
) -> list[PlanarRegion]:
    """Intersect two Core regions in the oriented plane of the first.

    Parameters
    ----------
    region_a
        The first region, whose plane controls the output orientation.
    region_b
        The second region, including any holes.
    tolerance
        Maximum permitted distance from the shared plane.
    minimum_area
        Minimum net area of each connected result.

    Returns
    -------
    list[PlanarRegion]
        Connected positive-area overlaps in deterministic order.

    Raises
    ------
    ValueError
        If the input boundaries, tolerance, or minimum area are invalid.
    NonCoplanarRegionsError
        If a boundary deviates from the shared plane by more than the tolerance.

    """
    return _intersect_boundaries(region_a.boundaries, region_b.boundaries, Frame.from_plane(region_a.plane), tolerance, minimum_area)


def _intersect_boundaries(
    a: list[Polygon],
    b: list[Polygon],
    frame: Frame,
    tolerance: float,
    minimum_area: float,
) -> list[PlanarRegion]:
    """Project both operands, dispatch the XY Boolean, and lift the results."""
    if tolerance < 0:
        raise ValueError("The tolerance should be greater than or equal to zero.")
    if minimum_area < 0:
        raise ValueError("The minimum area should be greater than or equal to zero.")
    to_local = Transformation.from_change_of_basis(Frame.worldXY(), frame)
    lhs = _project_boundaries(a, to_local, tolerance)
    rhs = _project_boundaries(b, to_local, tolerance)
    regions = [region for region in boolean_intersection_polygon_polygon(lhs, rhs) if region.area > 0 and region.area >= minimum_area]
    regions.sort(key=lambda region: (bounding_box(region.outer.points)[0], bounding_box(region.outer.points)[2], region.area))
    to_world = to_local.inverted()
    return [_oriented_region(region.outer, region.holes, Frame.worldXY()).transformed(to_world) for region in regions]


def _project_boundaries(boundaries: list[Polygon], to_local: Transformation, tolerance: float) -> PlanarRegion:
    """Validate the spatial tolerance and return a planar Boolean operand."""
    loops = []
    for boundary in boundaries:
        points = transform_points(boundary.points, to_local)
        if any(abs(point[2]) > tolerance for point in points):
            raise NonCoplanarRegionsError("Planar region boundaries should be coplanar within the requested tolerance.")
        loops.append([(x, y, 0.0) for x, y, _ in points])
    outer, *holes = loops
    region = PlanarRegion(outer, holes=holes)
    polygon = ShapelyPolygon(outer, holes)
    if not polygon.is_valid or polygon.area <= 0:
        raise ValueError("The planar region boundaries should form a valid positive-area polygon.")
    return region


def _oriented_region(outer: Polygon, holes: list[Polygon], frame: Frame) -> PlanarRegion:
    """Align the exterior and hole windings with the reference frame."""
    exterior = outer if outer.plane.normal.dot(frame.zaxis) >= 0 else Polygon(list(reversed(outer.points)))
    interiors = [hole if hole.plane.normal.dot(frame.zaxis) < 0 else Polygon(list(reversed(hole.points))) for hole in holes]
    return PlanarRegion(exterior, holes=interiors)
