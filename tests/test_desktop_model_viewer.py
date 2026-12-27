"""Verify the Model integration through the stock Desktop Viewer."""

import os
from unittest.mock import patch

import pytest

from compas.data import json_dump
from compas.geometry import Box
from compas.geometry import PlanarRegion
from compas.geometry import Translation
from compas.geometry import area_polygon
from compas.scene import Scene
from compas_model.definitions import BeamDefinition
from compas_model.definitions import PlateDefinition
from compas_model.desktop import model_document
from compas_model.elements import BrepElement
from compas_model.elements import Group
from compas_model.elements import MeshElement
from compas_model.interactions import Contact
from compas_model.models import Model
from compas_model.modifiers import BrepDifferenceModifier
from compas_model.scene import ContactObject
from compas_model.scene import ElementGroupObject
from compas_model.scene import ElementObject
from compas_model.scene import ModelObject


def test_model_document_reports_missing_desktop():
    with patch.dict("sys.modules", {"compas_desktop": None}):
        with pytest.raises(ImportError, match="Install the .viz. extra"):
            model_document(Model())


@pytest.fixture
def desktop():
    pytest.importorskip("compas_desktop")
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    from PySide6.QtWidgets import QApplication

    return QApplication.instance() or QApplication([])


def _model(*, with_brep=False):
    model = Model(name="Workshop", unit="MM" if with_brep else "M")
    model.transformation = Translation.from_vector([10, 0, 0])
    frame = model.add_element(Group(name="Frame", transformation=Translation.from_vector([3, 0, 0])))
    box = Box(2, 2, 2).to_polygonal_surface().to_mesh()
    model.add_element(MeshElement(box, name="Column", transformation=Translation.from_vector([2, 0, 0])), parent=frame)
    if with_brep:
        brep = Box().to_brep()
        brep.units = "mm"
        model.add_element(BrepElement(brep, name="Beam", transformation=Translation.from_vector([7, 0, 0])), parent=frame)
    return model


@pytest.mark.parametrize("with_brep", [False, True])
def test_stock_viewer_import_place_undo_and_reopen(desktop, tmp_path, request, monkeypatch, with_brep):
    from PySide6.QtWidgets import QMessageBox

    from compas_desktop import SceneDocument
    from compas_desktop import Viewer

    def fail_on_dialog(parent, title, message):
        pytest.fail(f"{title} — {message}")

    monkeypatch.setattr(QMessageBox, "critical", fail_on_dialog)

    if with_brep:
        request.getfixturevalue("require_brep")
    model = _model(with_brep=with_brep)
    source = tmp_path / "workshop.json"
    json_dump(model, source)

    viewer = Viewer(SceneDocument(Scene()))
    try:
        assert viewer.import_data(source)
        assert not viewer.scene.objects
        viewer.select_items((model.guid,))
        viewer.run_action("viewer.add_selected_data_to_scene")
        (root,) = viewer.scene.root.children
        (elements,) = root.children
        (frame,) = elements.children
        assert type(root) is ModelObject
        assert elements.name == "Elements"
        assert [obj.name for obj in frame.children] == (["Column", "Beam"] if with_brep else ["Column"])
        assert type(frame) is ElementGroupObject
        assert all(type(obj) is ElementObject for obj in frame.children)
        assert set(viewer.editor.document.item_store) == {model.guid}
        assert frame.children[0].element is root.model.element_by_guid(frame.children[0].element_guid)
        original_guids = tuple(obj.guid for obj in root.traverse())
        original_positions = viewer._presenter.drawing.positions().copy()
        column = frame.children[0]
        column_positions = viewer._presenter.drawing.positions(frozenset({column.guid}))
        assert column_positions.min(axis=0).tolist() == [14.0, -1.0, -1.0]
        assert column_positions.max(axis=0).tolist() == [16.0, 1.0, 1.0]

        assert viewer.editor.undo()
        assert not viewer.scene.objects
        assert set(viewer.editor.document.item_store) == {model.guid}
        assert viewer.editor.redo()
        assert tuple(obj.guid for obj in root.traverse()) == original_guids

        path = tmp_path / "workshop.compasscene"
        viewer.save_document(path)
        viewer.open_document(path)
        (reopened_root,) = viewer.scene.root.children
        assert tuple(obj.guid for obj in reopened_root.traverse()) == original_guids
        assert set(viewer.editor.document.item_store) == {model.guid}
        for occurrence in reopened_root.traverse():
            if isinstance(occurrence, ElementObject):
                assert occurrence.element is reopened_root.model.element_by_guid(occurrence.element_guid)
        assert (viewer._presenter.drawing.positions() == original_positions).all()
    finally:
        viewer.window.close()


def test_stock_viewer_insertion_rolls_back_on_invalid_model_geometry(desktop):
    from compas_desktop import SceneDocument
    from compas_desktop import Viewer

    class BrokenElement(MeshElement):
        @property
        def finalgeometry(self):
            raise ValueError("Invalid element geometry")

    model = _model()
    model.add_element(BrokenElement(Box().to_polygonal_surface().to_mesh()))
    viewer = Viewer(SceneDocument(Scene()))
    try:
        with pytest.raises(ValueError, match="Invalid element geometry"):
            viewer.add_items([model])
        assert not viewer.scene.objects
        assert not viewer.editor.document.item_store
        assert not viewer.editor.undo()
    finally:
        viewer.window.close()


def test_stock_viewer_draws_definition_shapes_and_primitives(desktop):
    from compas_desktop import Viewer

    model = Model()
    model.add_instance(model.add_definition(BeamDefinition(4, 1, 2, representation="shape")), name="Box")
    model.add_instance(
        model.add_definition(BeamDefinition(4, 1, 2, representation="primitive")),
        name="Axis",
        transformation=Translation.from_vector([0, 3, 0]),
    )
    model.add_instance(
        model.add_definition(PlateDefinition(4, 2, 1, representation="primitive")),
        name="Midsurface",
        transformation=Translation.from_vector([0, 6, 0]),
    )
    viewer = Viewer(model_document(model))
    try:
        (root,) = viewer.scene.root.children
        (elements,) = root.children
        drawing = viewer._presenter.drawing
        expected = {
            "Box": ([0, -0.5, -1], [4, 0.5, 1]),
            "Axis": ([0, 3, 0], [4, 3, 0]),
            "Midsurface": ([-2, 5, 0.5], [2, 7, 0.5]),
        }
        assert drawing.object_guids == {obj.guid for obj in elements.children}
        for obj in elements.children:
            low, high = expected[obj.name]
            positions = drawing.positions(frozenset({obj.guid}))
            assert positions.min(axis=0).tolist() == pytest.approx(low)
            assert positions.max(axis=0).tolist() == pytest.approx(high)
    finally:
        viewer.window.close()


def test_selecting_model_group_highlights_visible_descendants_in_stock_viewer(desktop):
    from PySide6.QtCore import Qt
    from PySide6.QtWidgets import QTreeWidget

    from compas_desktop import Viewer

    model = _model()
    frame = model.find_element_with_name("Frame")
    nested = model.add_element(Group(name="Nested group"), parent=frame)
    box = Box().to_polygonal_surface().to_mesh()
    model.add_element(MeshElement(box, name="Nested part"), parent=nested)
    model.add_element(MeshElement(box, name="Hidden part"), parent=frame)
    model.add_element(MeshElement(box, name="Outside"))
    viewer = Viewer(model_document(model))
    try:
        group = viewer.scene.find_by_name("Frame")
        viewer.scene.find_by_name("Hidden part").show = False
        viewer.refresh_scene()
        tree = viewer.window.findChild(QTreeWidget, "viewerSceneTree")
        (row,) = tree.findItems("Frame", Qt.MatchFlag.MatchExactly | Qt.MatchFlag.MatchRecursive)
        tree.setCurrentItem(row)

        assert viewer.selected_object_guids == (group.guid,)
        expected = {viewer.scene.find_by_name(name).guid for name in ("Column", "Nested part")}
        assert set(viewer._presenter.highlighted_objects(viewer.selected_object_guids)) == expected

        viewer.isolate_selected()
        assert viewer._presenter.drawing.object_guids == expected
    finally:
        viewer.window.close()


def test_model_element_colors_are_editable_in_stock_object_settings(desktop, monkeypatch):
    from PySide6.QtGui import QColor
    from PySide6.QtWidgets import QCheckBox
    from PySide6.QtWidgets import QColorDialog
    from PySide6.QtWidgets import QToolButton

    from compas_desktop import Viewer
    from compas_desktop.standard.object_settings import ObjectSettings

    viewer = Viewer(model_document(_model()))
    try:
        column = viewer.scene.find_by_name("Column")
        viewer.select_object(column.guid)
        settings = ObjectSettings(viewer)

        def choose_color(field, hex_color):
            monkeypatch.setattr(QColorDialog, "getColor", lambda *args: QColor(hex_color))
            control = settings.findChild(QToolButton, f"object.{field}")
            assert control is not None
            control.click()

        def drawn_face_color():
            return viewer._presenter.drawing.vertices[0, 3:].tolist()

        choose_color("color", "#008000")
        assert drawn_face_color() == pytest.approx((0, 128 / 255, 0))
        choose_color("facecolor", "#FF0000")
        choose_color("color", "#0000FF")
        assert drawn_face_color() == pytest.approx((1, 0, 0))

        automatic = settings.findChild(QToolButton, "object.facecolor.auto")
        assert automatic is not None and not automatic.isHidden()
        automatic.click()
        assert drawn_face_color() == pytest.approx((0, 0, 1))
        assert viewer.editor.undo()
        assert drawn_face_color() == pytest.approx((1, 0, 0))

        show_faces = settings.findChild(QCheckBox, "object.show_faces")
        assert show_faces is not None and show_faces.isChecked()
        show_faces.click()
        choose_color("edgecolor", "#FFFF00")
        assert not len(viewer._presenter.drawing.vertices)
        (edges,) = viewer._presenter.drawing.components
        assert edges.rows[0, 3:].tolist() == pytest.approx((1, 1, 0))
    finally:
        viewer.window.close()


def test_definition_instances_open_in_stock_desktop_with_contacts(desktop, require_brep, tmp_path):
    from compas_desktop import Viewer

    model = Model(name="Workshop")
    assembly = model.add_element(Group(name="Frame"))
    beam = model.add_definition(BeamDefinition(4, 1, 1, representation="brep", name="Beam"))
    plate = model.add_definition(PlateDefinition(0.5, 0.4, 2, representation="brep", name="Plate"))
    left = model.add_instance(beam, name="Left", parent=assembly)
    right = model.add_instance(beam, name="Right", parent=assembly, transformation=Translation.from_vector([0, 2, 0]))
    tool = model.add_instance(plate, name="Tool", parent=assembly, transformation=Translation.from_vector([1.5, 0, -1]))
    support = model.add_instance(plate, name="Support", parent=assembly, transformation=Translation.from_vector([2.5, 2, -2.5]))
    model.add_modifier(tool, left, BrepDifferenceModifier())
    assembly.transformation = Translation.from_vector([10, 0, 0])
    model.compute_contacts()
    (record,) = model.contact_records_between(right, support)
    assert record.contacts[0].size == pytest.approx(0.2)

    viewer = Viewer(model_document(model))
    try:
        left_occurrence = viewer.scene.find_by_name("Left")
        right_occurrence = viewer.scene.find_by_name("Right")
        assert left_occurrence.element is left
        assert right_occurrence.element is right
        viewer.select_object(left_occurrence.guid)
        assert viewer.selected_object_guids == (left_occurrence.guid,)
        expected_positions = viewer._presenter.drawing.positions().copy()

        path = tmp_path / "shared-parts.compasscene"
        viewer.save_document(path)
        viewer.open_document(path)
        reopened = viewer.editor.document.item_store[model.guid]
        reopened_left = viewer.scene.object(left_occurrence.guid).element
        reopened_right = viewer.scene.object(right_occurrence.guid).element
        assert reopened_left.definition is reopened_right.definition is reopened.definition_by_guid(beam.guid)
        assert reopened_left.finalgeometry.volume == pytest.approx(3.8)
        assert reopened_right.finalgeometry.volume == pytest.approx(4.0)
        assert viewer._presenter.drawing.positions() == pytest.approx(expected_positions)
        contacts = viewer.scene.find_by_name("Contacts")
        (interface,) = [obj for obj in contacts.children if obj.record_guid == str(record.guid)]
        assert interface.contact_record is reopened.contact_record_by_guid(str(record.guid))
        assert {interface.contact_record.element_a, interface.contact_record.element_b} == {str(right.guid), str(support.guid)}
    finally:
        viewer.window.close()


def test_model_document_uses_stock_viewer_and_applies_scene_placement(desktop):
    from compas_desktop import Viewer

    document = model_document(_model())
    (root,) = document.scene.root.children
    root.transformation = Translation.from_vector([20, 0, 0])
    viewer = Viewer(document)
    try:
        positions = viewer._presenter.drawing.positions()
        assert positions.min(axis=0).tolist() == [34.0, -1.0, -1.0]
        assert positions.max(axis=0).tolist() == [36.0, 1.0, 1.0]
        column = document.scene.find_by_name("Column")
        assert column.guid in viewer._presenter.drawing.object_guids
        column.element.transformation = Translation.from_vector([5, 0, 0])
        viewer.refresh_scene()
        assert viewer._presenter.drawing.positions().min(axis=0).tolist() == [37.0, -1.0, -1.0]
        viewer.run_action("viewer.add_section_plane")
        assert len(viewer.cutting_planes) == 1
        viewer.run_action("viewer.add_clip_plane")
        assert len(viewer.cutting_planes) == 2
    finally:
        viewer.window.close()


def test_stock_viewer_draws_used_grids_once_per_placement_frame(desktop, tmp_path):
    grid_types = pytest.importorskip("compas_grid.linear")
    grid_scene = pytest.importorskip("compas_grid.scene")
    from compas_desktop import Viewer

    model = Model()
    model.transformation = Translation.from_vector([10, 0, 0])
    grid = model.add_grid(grid_types.UVGrid({"A": 0, "B": 4}, {"1": 0}, name="Layout"))
    model.add_grid(grid_types.UVGrid({"A": 0}, {"1": 0}, name="Unused"))
    local = model.add_element(Group(name="Local"))
    offset = model.add_element(Group(name="Offset", transformation=Translation.from_vector([0, 5, 0])))
    for parent in (None, local, offset):
        element = MeshElement(Box().to_polygonal_surface().to_mesh())
        model.add_element(element, parent=parent, placement=grid.node("B", "1"))

    document = model_document(model)
    (root,) = document.scene.root.children
    root.transformation = Translation.from_vector([20, 0, 0])
    viewer = Viewer(document)
    try:

        def verify_grid_drawing():
            (root,) = viewer.scene.root.children
            elements, grids = root.children
            assert (elements.name, grids.name) == ("Elements", "Grids")
            ground_grid, offset_grid = grids.children
            for occurrence, y in ((ground_grid, 0), (offset_grid, 5)):
                assert isinstance(occurrence, grid_scene.GridObject)
                assert occurrence.grid.guid == grid.guid
                positions = viewer._presenter.drawing.positions(frozenset({occurrence.guid}))
                assert positions.min(axis=0).tolist() == [30, y, 0]
                assert positions.max(axis=0).tolist() == [34, y, 0]

        verify_grid_drawing()
        path = tmp_path / "layout.compasscene"
        viewer.save_document(path)
        viewer.open_document(path)
        verify_grid_drawing()
    finally:
        viewer.window.close()


def test_native_picking_selects_an_element_in_the_stock_scene_tree(desktop):
    from PySide6.QtCore import Qt
    from PySide6.QtOpenGLWidgets import QOpenGLWidget
    from PySide6.QtTest import QTest
    from PySide6.QtWidgets import QTreeWidget
    from compas_desktop import Viewer

    if desktop.platformName() not in {"cocoa", "xcb", "windows"}:
        pytest.skip("This check needs a native Qt desktop and OpenGL.")

    viewer = Viewer(model_document(_model()))
    try:
        viewer.window.show()
        assert QTest.qWaitForWindowExposed(viewer.window)
        viewport = viewer.window.findChild(QOpenGLWidget)
        assert viewport is not None
        viewer.run_action("viewer.front")
        viewer.run_action("viewer.fit")
        QTest.qWait(100)
        QTest.mouseClick(viewport, Qt.MouseButton.LeftButton, pos=viewport.rect().center())
        (selected,) = viewer.selected_object_guids
        assert viewer.scene.object(selected).name == "Column"
        tree = viewer.window.findChild(QTreeWidget, "viewerSceneTree")
        assert tree.selectedItems()[0].text(0) == "Column"
    finally:
        viewer.window.close()


def _contact() -> Contact:
    outer = [[0, 0, 0], [4, 0, 0], [4, 4, 0], [0, 4, 0]]
    hole = [[2.75, 2.75, 0], [2.75, 3.75, 0], [3.75, 3.75, 0], [3.75, 2.75, 0]]
    return Contact(PlanarRegion(outer, holes=[hole]), name="Interface")


def test_standalone_contact_draws_fill_and_hole_outlines(desktop):
    from compas_desktop.rendering import SceneRenderer

    scene = Scene()
    contact = _contact()
    occurrence = scene.add(contact, show_boundary=False)
    assert isinstance(occurrence, ContactObject)
    assert occurrence.contact is contact
    assert occurrence.contact_record is None

    renderer = SceneRenderer()
    drawing = renderer.draw_object(occurrence)
    triangles = drawing.faces[:, :3].reshape((-1, 3, 3))
    assert sum(area_polygon(triangle.tolist()) for triangle in triangles) == pytest.approx(15.0)
    assert not drawing.components
    (outline,) = drawing.wireframe()
    assert outline.guid == occurrence.guid
    assert len(outline.rows) == 16

    occurrence.show_fill = False
    occurrence.show_boundary = True
    drawing = renderer.draw_object(occurrence)
    assert not len(drawing.faces)
    assert drawing.components[0].guid == occurrence.guid
    assert contact._mesh is None


def test_model_contact_remains_bound_to_its_record_in_a_stock_archive(desktop, tmp_path):
    from compas_desktop import Viewer

    model = Model(name="Assembly")
    mesh = Box().to_polygonal_surface().to_mesh()
    a = model.add_element(MeshElement(mesh.copy(), name="A"))
    b = model.add_element(MeshElement(mesh.copy(), name="B"))
    contact = _contact()
    record = model.set_contacts(a, b, [contact])
    assert record is not None
    document = model_document(model)
    (root,) = document.scene.root.children
    elements, group = root.children
    assert (elements.name, group.name) == ("Elements", "Contacts")
    assert elements.show
    assert [obj.name for obj in elements.children] == ["A", "B"]
    assert not group.show
    (occurrence,) = group.children
    assert isinstance(occurrence, ContactObject)
    assert occurrence.contact is contact
    assert occurrence.contact_record is record

    group.show = True
    occurrence.show_fill = False
    viewer = Viewer(document)
    try:
        assert occurrence.guid in viewer._presenter.drawing.object_guids
        elements.show = False
        viewer.refresh_scene()
        assert viewer._presenter.drawing.object_guids == {occurrence.guid}
        path = tmp_path / "contacts.compasscene"
        viewer.save_document(path)
        viewer.open_document(path)
        restored = viewer.scene.object(occurrence.guid)
        restored_model = viewer.editor.document.item_store[model.guid]
        assert isinstance(restored, ContactObject)
        assert isinstance(restored_model, Model)
        assert set(viewer.editor.document.item_store) == {model.guid}
        assert restored.contact_record is restored_model.contact_record_by_guid(str(record.guid))
        assert restored.contact is restored.contact_record.contacts[0]
        assert restored.contact.guid == contact.guid
        assert restored.contact_record.element_a == str(a.guid)
        assert restored.contact_record.element_b == str(b.guid)
        assert not restored.show_fill
        assert restored.guid in viewer._presenter.drawing.object_guids
    finally:
        viewer.window.close()


def test_native_picking_selects_the_contact_occurrence(desktop):
    from PySide6.QtCore import Qt
    from PySide6.QtOpenGLWidgets import QOpenGLWidget
    from PySide6.QtTest import QTest
    from compas_desktop import SceneDocument
    from compas_desktop import Viewer

    if desktop.platformName() not in {"cocoa", "xcb", "windows"}:
        pytest.skip("This check needs a native Qt desktop and OpenGL.")

    scene = Scene()
    occurrence = scene.add(_contact())
    viewer = Viewer(SceneDocument(scene))
    try:
        viewer.window.show()
        assert QTest.qWaitForWindowExposed(viewer.window)
        viewport = viewer.window.findChild(QOpenGLWidget)
        assert viewport is not None
        viewer.run_action("viewer.top")
        viewer.fit_scene()
        QTest.qWait(100)
        QTest.mouseClick(viewport, Qt.MouseButton.LeftButton, pos=viewport.rect().center())
        assert viewer.selected_object_guids == (occurrence.guid,)
    finally:
        viewer.window.close()
