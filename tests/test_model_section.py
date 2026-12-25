import pytest

from compas.datastructures import Mesh
from compas.geometry import Box
from compas.geometry import Brep
from compas.geometry import Frame
from compas.geometry import Translation
from compas_model.elements import BrepElement
from compas_model.elements import Group
from compas_model.elements import MeshElement
from compas_model.models import Model
from compas_model.modifiers import Modifier


class EraseMesh(Modifier):
    def apply(self, source, target_geometry):
        return Mesh()


def mesh_box(x=0, z=0):
    return MeshElement(Box().to_polygonal_surface().to_mesh(), transformation=Translation.from_vector([x, 0, z]))


def test_model_section_uses_hierarchy_placement_and_selected_element_order():
    model = Model()
    model.transformation = Translation.from_vector([0, 0, 2])
    group = model.add_element(Group(transformation=Translation.from_vector([0, 0, 3])))
    first = model.add_element(mesh_box(x=1), parent=group)
    second = model.add_element(mesh_box(x=2), parent=group)
    frame = Frame([0, 0, 5])

    section = model.section(frame, elements=(second, group, first, second))

    assert [element.source_guid for element in section.elements] == [str(second.guid), str(first.guid)]
    assert [region.centroid.x for region in section.regions] == pytest.approx([2, 1])
    assert [region.centroid.z for region in section.regions] == pytest.approx([5, 5])
    assert [element.source_guid for element in model.section(frame).elements] == [str(first.guid), str(second.guid)]


@pytest.mark.parametrize("operation", ["section", "clip"])
def test_model_cut_checks_emptiness_at_requested_geometry_stage(operation):
    model = Model()
    target, tool = model.add_elements([mesh_box(), mesh_box(x=3)])
    model.add_modifier(tool, target, EraseMesh())
    cut = getattr(model, operation)

    assert cut(Frame.worldXY(), elements=[target]).elements == []
    before_modifier = cut(Frame.worldXY(), elements=[target], geometry_stage="model")
    sections = before_modifier if operation == "section" else before_modifier.section
    assert sections.elements[0].source_guid == str(target.guid)
    assert sections.regions[0].area == pytest.approx(1.0)


def test_model_clip_retains_independent_geometry_and_reports_discarded_elements():
    model = Model()
    crossing, front, behind = model.add_elements([mesh_box(), mesh_box(z=2), mesh_box(z=-2)])

    clip = model.clip(Frame.worldXY())

    assert [element.source_guid for element in clip.section.elements] == [str(element.guid) for element in (crossing, front, behind)]
    assert [element.classification for element in clip.elements] == ["intersecting", "front", "behind"]
    assert len(clip.geometry) == 2
    clipped, unchanged = clip.geometry
    assert isinstance(clipped, Mesh) and clipped.is_closed()
    assert clipped.aabb.zsize == pytest.approx(0.5)
    assert crossing.final_geometry.aabb.zsize == pytest.approx(1.0)
    assert unchanged is not behind.final_geometry
    assert unchanged.aabb.frame.point.z == pytest.approx(-2.0)


@pytest.mark.parametrize("operation", ["section", "clip"])
def test_model_cut_validates_empty_selection_and_foreign_elements(operation):
    model = Model()
    cut = getattr(model, operation)
    frame = Frame.worldXY()

    assert cut(frame, elements=[]).elements == []
    with pytest.raises(ValueError, match="belong to the model"):
        cut(frame, elements=[mesh_box()])
    with pytest.raises(ValueError, match="tolerance"):
        cut(frame, tolerance=float("nan"))
    with pytest.raises(ValueError, match="minimum area"):
        cut(frame, minimum_area=-1)
    with pytest.raises(ValueError, match="geometry stage"):
        cut(frame, geometry_stage="local")
    with pytest.raises(ValueError, match="curve samples"):
        cut(frame, curve_samples=1)


def test_model_cut_dispatches_mesh_and_brep_without_converting_retained_geometry(require_brep):
    model = Model()
    mesh, brep = model.add_elements([mesh_box(), BrepElement(Brep.from_box(Box(2)))])

    section = model.section(Frame.worldXY())
    clip = model.clip(Frame.worldXY())

    assert [element.source_guid for element in section.elements] == [str(mesh.guid), str(brep.guid)]
    assert [element.representation for element in section.elements] == ["mesh", "brep"]
    assert [region.area for region in section.regions] == pytest.approx([1.0, 4.0])
    assert isinstance(clip.geometry[0], Mesh)
    assert isinstance(clip.geometry[1], Brep)
    assert clip.geometry[1].volume == pytest.approx(4.0)
    moved = clip.transformed(Translation.from_vector([0, 0, 3]))
    assert moved.geometry[1].aabb.frame.point.z == pytest.approx(2.5)
    assert clip.geometry[1].aabb.frame.point.z == pytest.approx(-0.5)
