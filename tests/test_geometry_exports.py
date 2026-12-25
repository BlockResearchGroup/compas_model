import compas_model.geometry as geometry


def test_geometry_public_exports_are_complete_and_resolvable():
    expected = {
        "ClipElementResult",
        "ClipResult",
        "NonCoplanarRegionsError",
        "SectionClassification",
        "SectionElementResult",
        "SectionRepresentation",
        "SectionResult",
        "clip_brep",
        "clip_mesh",
        "clip_mesh_halfspace",
        "intersection_brep_plane",
        "intersection_mesh_plane",
        "intersection_planar_region_planar_region",
        "is_collision_poly_poly_xy",
        "is_geometry_empty",
        "minkowski_difference_xy",
        "minkowski_sum_xy",
        "reconstruct_planar_regions",
        "section_brep",
        "section_mesh",
    }

    assert set(geometry.__all__) == expected
    assert len(geometry.__all__) == len(expected)
    assert all(hasattr(geometry, name) for name in geometry.__all__)
