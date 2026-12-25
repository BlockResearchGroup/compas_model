import pytest

from compas.data import json_dumps
from compas.data import json_loads
from compas.datastructures import Mesh
from compas.geometry import Box
from compas.geometry import Brep
from compas.geometry import Frame
from compas.geometry import Line
from compas.geometry import Polygon
from compas.geometry import Scale
from compas.geometry import Translation
from compas.plugins import PluginNotInstalledError
from compas_model.definitions import BeamDefinition
from compas_model.definitions import PlateDefinition
from compas_model.elements import ElementInstance
from compas_model.elements import Feature
from compas_model.elements import Group
from compas_model.materials import Material
from compas_model.models import Model
from compas_model.modifiers import BrepDifferenceModifier


class Lift(Feature):
    """Translate the local geometry of one instance."""

    def apply(self, shape):
        return shape.transformed(Translation.from_vector([0, 0, 1]))


def test_instances_share_source_definition_and_update_independently(monkeypatch):
    calls = []
    compute_geometry = BeamDefinition.compute_geometry

    def record_compute(definition):
        calls.append(definition)
        return compute_geometry(definition)

    monkeypatch.setattr(BeamDefinition, "compute_geometry", record_compute)
    model = Model()
    beam = model.add_definition(BeamDefinition(length=4, width=1, height=2, name="B1"))
    assembly = model.add_element(Group(name="Frame", transformation=Translation.from_vector([10, 0, 0])))
    left = model.add_instance(beam, parent=assembly, name="Left", features=[Lift()])
    right = model.add_instance(beam.guid, parent=assembly, name="Right", transformation=Translation.from_vector([0, 3, 0]))

    assert left.guid != right.guid
    assert left.definition is right.definition is beam
    assert left.base_geometry is not right.base_geometry
    assert list(model.instances_of(beam.guid)) == [left, right]
    assert list(left.point) == pytest.approx([12, 0, 1])
    assert list(right.point) == pytest.approx([12, 3, 0])
    assert calls == [beam]

    old_bvh = model.bvh
    updated = model.update_definition(beam.guid, length=6)
    assert updated.guid == beam.guid
    assert left.definition is right.definition is updated
    assert beam.length == 4
    assert left.aabb.xsize == right.aabb.xsize == pytest.approx(6)
    assert list(left.point) == pytest.approx([13, 0, 1])
    assert list(right.point) == pytest.approx([13, 3, 0])
    assert model.bvh is not old_bvh
    assert calls == [beam, updated]


def test_definitions_and_instances_round_trip_and_copy():
    model = Model()
    definition = model.add_definition(PlateDefinition(length=3, width=2, thickness=0.25, name="P1"))
    material = Material(name="Steel")
    model.add_material(material)
    first = model.add_instance(definition, name="First", material=material)
    second = model.add_instance(definition, name="Second", transformation=Translation.from_vector([0, 0, 1]))
    assert first.point.z == pytest.approx(0.125)
    assert second.point.z == pytest.approx(1.125)
    assert list(model.__data__["definitions"]) == [str(definition.guid)]
    assert first.__data__["definition_guid"] == str(definition.guid)
    assert "geometry" not in first.__data__

    for restored in (json_loads(json_dumps(model)), model.copy()):
        copy_definition = restored.definition_by_guid(definition.guid)
        assert copy_definition is not definition
        copy_first, copy_second = restored.elements()
        assert (copy_first.guid, copy_second.guid) == (first.guid, second.guid)
        assert copy_first.definition is copy_second.definition is copy_definition
        assert copy_first.material.guid == material.guid
        assert copy_second.material is None
        assert copy_first.aabb.zsize == pytest.approx(0.25)
        assert copy_second.point.z == pytest.approx(1.125)
        restored.update_definition(definition.guid, thickness=0.5)
        assert copy_first.aabb.zsize == pytest.approx(0.5)
        assert first.aabb.zsize == pytest.approx(0.25)


def test_definition_mutations_keep_references_and_geometry_consistent():
    model = Model()
    beam = BeamDefinition(4, 1, 1)
    instance = ElementInstance(beam.guid)
    with pytest.raises(KeyError):
        model.add_element(instance)
    assert not list(model.elements())

    model.add_definition(beam)
    with pytest.raises(ValueError, match="already belongs"):
        model.add_definition(beam)
    model.add_element(instance)
    geometry = instance.final_geometry
    with pytest.raises(ValueError, match="before removing"):
        model.remove_definition(beam.guid)
    with pytest.raises(TypeError, match="Unknown definition parameters"):
        model.update_definition(beam.guid, span=5)
    with pytest.raises(ValueError, match="finite and positive"):
        model.update_definition(beam.guid, length=0)
    assert instance.definition is beam
    assert instance.final_geometry is geometry

    model.remove_element(instance)
    model.remove_definition(beam.guid)
    with pytest.raises(ValueError, match="Add the instance"):
        _ = instance.base_geometry
    other = Model()
    other.add_definition(beam)
    other.update_definition(beam.guid, length=6)
    other.add_element(instance)
    assert instance.aabb.xsize == pytest.approx(6)


def test_brep_definition_update_invalidates_instance_specific_opening(require_brep):
    model = Model()
    beam = model.add_definition(BeamDefinition(4, 1, 1, representation="brep"))
    plate = model.add_definition(PlateDefinition(0.5, 0.4, 2, representation="brep"))
    cut_beam = model.add_instance(beam, name="Beam with opening")
    plain_beam = model.add_instance(beam, name="Plain beam", transformation=Translation.from_vector([0, 2, 0]))
    cutter = model.add_instance(plate, name="Tool", transformation=Translation.from_vector([1.5, 0, -1]))
    model.add_modifier(cutter, cut_beam, BrepDifferenceModifier())

    assert cut_beam.final_geometry.volume == pytest.approx(3.8)
    assert plain_beam.final_geometry.volume == pytest.approx(4.0)
    uncut_geometry = plain_beam.final_geometry
    model.update_definition(plate.guid, width=0.6)
    assert cut_beam.final_geometry.volume == pytest.approx(3.7)
    assert plain_beam.final_geometry is uncut_geometry


def test_brep_definitions_load_without_evaluating_the_backend(monkeypatch):
    def unavailable(box):
        raise PluginNotInstalledError

    monkeypatch.setattr(Brep, "from_box", unavailable)
    model = Model()
    beam = model.add_definition(BeamDefinition(4, 1, 1, representation="brep"))
    model.add_instance(beam)
    restored = json_loads(json_dumps(model))
    instance = next(restored.elements())
    with pytest.raises(ImportError, match="Install compas_occt"):
        _ = instance.base_geometry


@pytest.mark.parametrize(
    ("definition", "geometry_type", "local_center", "bounds"),
    [
        (BeamDefinition(4, 1, 2, representation="shape"), Box, [2, 0, 0], [4, 1, 2]),
        (BeamDefinition(4, 1, 2, representation="primitive"), Line, [2, 0, 0], [4, 0, 0]),
        (PlateDefinition(4, 2, 1, representation="shape"), Box, [0, 0, 0.5], [4, 2, 1]),
        (PlateDefinition(4, 2, 1, representation="primitive"), Polygon, [0, 0, 0.5], [4, 2, 0]),
    ],
)
def test_analytic_representations_survive_placement_and_serialization(definition, geometry_type, local_center, bounds):
    model = Model()
    model.add_definition(definition)
    instance = model.add_instance(definition, transformation=Translation.from_vector([10, 0, 0]))

    restored = json_loads(json_dumps(model))
    instance = restored.element_by_guid(str(instance.guid))
    assert instance.definition.representation == definition.representation
    for stage in ("base", "local", "model", "final"):
        assert isinstance(instance.geometry_at(stage), geometry_type)
    assert instance.final_geometry is not instance.base_geometry
    assert list(instance.point) == pytest.approx([local_center[0] + 10, *local_center[1:]])
    assert instance.aabb.dimensions == pytest.approx(bounds)
    assert sorted(instance.obb.dimensions) == pytest.approx(sorted(bounds))

    restored.update_definition(definition.guid, representation="mesh")
    assert instance.aabb.xsize == pytest.approx(4)
    assert isinstance(instance.final_geometry, Mesh)


def test_analytic_collision_candidates_and_operation_limits():
    model = Model()
    beam = model.add_definition(BeamDefinition(4, 1, 2, representation="primitive"))
    plate = model.add_definition(PlateDefinition(4, 2, 2, representation="shape"))
    axis = model.add_instance(beam)
    slab = model.add_instance(plate, transformation=Translation.from_vector([1, 0, -1]))

    (pair,) = model.collisions(geometry_stage="model")
    assert set(pair) == {axis, slab}
    assert not list(model.collisions(include_touching=False))
    with pytest.raises(TypeError, match="Precise collision"):
        list(model.collisions(precision="precise"))
    with pytest.raises(TypeError, match="Sectioning and clipping"):
        model.section(Frame.worldXY(), elements=[slab])
    slab.transform(Scale.from_factors([2, 1, 1]))
    with pytest.raises(ValueError, match="rigid transformation"):
        _ = slab.final_geometry
