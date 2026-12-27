import pytest

from compas.data import json_dumps
from compas.data import json_loads
from compas.datastructures import Mesh
from compas.geometry import Box
from compas.geometry import Brep
from compas.geometry import Translation
from compas_model.elements import BrepElement
from compas_model.elements import Element
from compas_model.elements import Feature
from compas_model.elements import MeshElement
from compas_model.elements import PrimitiveElement
from compas_model.materials import Material
from compas_model.models import Model


class SizedElement(Element):
    def __init__(self, length, *, width):
        super().__init__()
        self.length = length
        self.width = width


class ParametricBox(Element):
    def __init__(self, size, **kwargs):
        super().__init__(geometry=Box(size), **kwargs)
        self.size = size

    @property
    def __data__(self):
        data = super().__data__
        del data["geometry"]
        return data


def test_element_serializes_current_values_accepted_by_its_constructor():
    element = SizedElement(2, width=3)
    element.width = 4
    element.attributes = {"part_mark": "A1"}
    assert element.__data__ == {"length": 2, "width": 4, "attributes": {"part_mark": "A1"}}

    restored = json_loads(json_dumps(element))
    assert restored.length == 2
    assert restored.width == 4
    assert restored.attributes == element.attributes


def test_element_can_override_compiled_data_and_keep_forwarded_parameters():
    material = Material(name="Test material")
    element = ParametricBox(2, material=material, transformation=Translation.from_vector([1, 0, 0]))
    element.transformation = Translation.from_vector([3, 0, 0])
    assert "geometry" not in element.__data__
    assert element.__data__["material"] == str(material.guid)

    restored = element.copy()
    assert restored.geometry.xsize == 2
    assert restored.transformation.translation_vector == [3, 0, 0]
    assert restored.__data__["material"] == str(material.guid)


def test_mesh_element_geometry_bounds_and_serialization():
    element = MeshElement(Box(2, 4, 6).to_polygonal_surface().to_mesh(), transformation=Translation.from_vector([1, 2, 3]), name="mesh")
    model = Model()
    model.add_element(element)

    assert isinstance(element.localgeometry, Mesh)
    assert element.basegeometry is not element.geometry
    assert element.aabb.xsize == pytest.approx(2)
    assert element.aabb.ysize == pytest.approx(4)
    assert element.aabb.zsize == pytest.approx(6)
    assert element.point == [1, 2, 3]

    restored = json_loads(json_dumps(element))
    assert isinstance(restored, MeshElement)
    assert restored.name == "mesh"
    assert isinstance(restored.geometry, Mesh)


def test_mesh_element_rejects_non_mesh_geometry():
    with pytest.raises(TypeError, match="should be a Mesh"):
        MeshElement(Box())  # type: ignore[arg-type]


def test_empty_mesh_element_has_no_bounds_or_spatial_results():
    model = Model()
    empty = model.add_element(MeshElement(Mesh()))
    solid = model.add_element(MeshElement(Box().to_polygonal_surface().to_mesh()))

    assert empty.is_empty
    assert not solid.is_empty
    with pytest.raises(ValueError, match="no axis-aligned bounding box"):
        _ = empty.aabb
    with pytest.raises(ValueError, match="no oriented bounding box"):
        _ = empty.obb
    assert empty.is_collision(solid) is False
    assert empty.compute_contacts(solid) == []
    assert [obj.payload for leaf in model.bvh.leaves for obj in leaf.objects] == [solid]
    assert list(model.collisions()) == []


def test_primitive_element_evaluates_to_mesh_and_serializes_primitive():
    element = PrimitiveElement(Box(2, 3, 4), name="box")
    model = Model()
    model.add_element(element)

    assert isinstance(element.localgeometry, Mesh)
    assert element.aabb.xsize == pytest.approx(2)
    assert "geometry" not in element.__data__
    restored = json_loads(json_dumps(element))
    assert isinstance(restored, PrimitiveElement)
    assert restored.primitive.xsize == pytest.approx(2)


# def test_is_dirty_setter():
#     model = Model()
#     a = MyElement(name="a")
#     b = MyElement(name="b")
#     c = MyElement(name="c")
#     d = MyElement(name="d")
#     model.add_element(a)
#     model.add_element(b)
#     model.add_element(c)
#     model.add_element(d)
#     model.add_interaction(a, c, interaction=Interaction(name="i_a_c"))  # a affects c
#     model.add_interaction(a, b, interaction=Interaction(name="i_b_c"))  # a affects b
#     a.is_dirty = False
#     b.is_dirty = False
#     c.is_dirty = False
#     d.is_dirty = False


def test_primitive_element_rejects_non_shape_geometry():
    with pytest.raises(TypeError, match="should be a Shape"):
        PrimitiveElement(Box().to_polygonal_surface().to_mesh())  # type: ignore[arg-type]


def test_brep_element_geometry_bounds_and_surface_mesh(require_brep):
    element = BrepElement(Box(2, 4, 6).to_brep(), name="brep")
    model = Model()
    model.add_element(element)

    assert isinstance(element.localgeometry, Brep)
    assert isinstance(element.surface_mesh, Mesh)
    assert element.aabb.xsize == pytest.approx(2, abs=1e-6)
    assert element.point == [0, 0, 0]


def test_brep_element_rejects_non_brep_geometry():
    with pytest.raises(TypeError, match="should be a Brep"):
        BrepElement(Box().to_polygonal_surface().to_mesh())  # type: ignore[arg-type]


def test_feature_mutation_apis_and_explicit_invalidation_update_revision():
    element = MeshElement(Box().to_polygonal_surface().to_mesh())
    feature = Feature(name="feature")

    element.add_feature(feature)
    assert element.features == (feature,)
    assert element.geometry_revision == 1

    element.remove_feature(feature)
    assert element.features == ()
    assert element.geometry_revision == 2

    assert isinstance(element.geometry, Mesh)
    element.geometry.vertex_attribute(0, "x", 2.0)
    assert element.geometry_revision == 2
    element.invalidate_geometry()
    assert element.geometry_revision == 3
