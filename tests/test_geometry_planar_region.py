import pytest

from compas.geometry import PlanarRegion
from compas.geometry import Rotation
from compas.geometry import Translation
from compas.tolerance import TOL
from compas_model.geometry import NonCoplanarRegionsError
from compas_model.geometry import intersection_planar_region_planar_region


def region_xy(points, z=0.0):
    return PlanarRegion([(x, y, z) for x, y in points])


def test_planar_intersection_preserves_holes_and_uses_core_geometry():
    outer = [(0, 0, 0), (4, 0, 0), (4, 4, 0), (0, 4, 0)]
    hole = [(1, 1, 0), (1, 3, 0), (3, 3, 0), (3, 1, 0)]
    region = PlanarRegion(outer, holes=[hole])

    (overlap,) = intersection_planar_region_planar_region(region, PlanarRegion(outer))

    assert type(overlap) is PlanarRegion
    assert len(overlap.holes) == 1
    assert TOL.is_close(overlap.area, 12.0)
    assert TOL.is_close(overlap.to_mesh().area, 12.0)


def test_planar_intersection_returns_multiple_components():
    u_shape = region_xy([(0, 0), (3, 0), (3, 3), (2, 3), (2, 1), (1, 1), (1, 3), (0, 3)])
    bar = region_xy([(-1, 2), (4, 2), (4, 2.5), (-1, 2.5)])

    results = intersection_planar_region_planar_region(u_shape, bar)

    assert len(results) == 2
    assert all(TOL.is_close(region.area, 0.5) for region in results)
    assert sorted(region.outer.centroid.x for region in results) == pytest.approx([0.5, 2.5])


def test_planar_intersection_preserves_first_region_orientation_in_3d():
    a = region_xy([(0, 0), (2, 0), (2, 2), (0, 2)])
    b = region_xy([(1, 1), (1, 3), (3, 3), (3, 1)])
    transformation = Translation.from_vector([2, 3, 4]) * Rotation.from_axis_and_angle([1, 1, 0], 0.7)
    a.transform(transformation)
    b.transform(transformation)

    (overlap,) = intersection_planar_region_planar_region(a, b)

    assert overlap.area == pytest.approx(1.0)
    assert overlap.plane.normal.dot(a.plane.normal) > 1 - TOL.relative
    assert all(abs(a.plane.distance_to_point(vertex)) <= TOL.absolute for vertex in overlap.vertices)


def test_planar_intersection_filters_boundary_and_small_area():
    a = region_xy([(0, 0), (1, 0), (1, 1), (0, 1)])
    touching = region_xy([(1, 0), (2, 0), (2, 1), (1, 1)])
    overlap = region_xy([(0.9, 0), (2, 0), (2, 1), (0.9, 1)])

    assert intersection_planar_region_planar_region(a, touching) == []
    assert intersection_planar_region_planar_region(a, overlap, minimum_area=0.2) == []


def test_planar_intersection_enforces_tolerance_and_valid_boundaries():
    a = region_xy([(0, 0), (1, 0), (1, 1), (0, 1)])
    raised = region_xy([(0, 0), (1, 0), (1, 1), (0, 1)], z=0.01)
    outside_hole = [(2, 2, 0), (3, 2, 0), (3, 3, 0), (2, 3, 0)]

    with pytest.raises(NonCoplanarRegionsError, match="coplanar"):
        intersection_planar_region_planar_region(a, raised, tolerance=1e-3)
    (overlap,) = intersection_planar_region_planar_region(a, raised, tolerance=0.02)
    assert overlap.area == pytest.approx(1)
    assert overlap.plane.point.z == pytest.approx(0)

    with pytest.raises(ValueError, match="valid positive-area"):
        intersection_planar_region_planar_region(a, PlanarRegion(a.outer, holes=[outside_hole]))
    with pytest.raises(ValueError, match="tolerance"):
        intersection_planar_region_planar_region(a, a, tolerance=-1)
    with pytest.raises(ValueError, match="minimum area"):
        intersection_planar_region_planar_region(a, a, minimum_area=-1)
