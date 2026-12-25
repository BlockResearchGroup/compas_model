"""Verify packaging and plugin discovery from an installed Model wheel."""

import sys
from email.parser import Parser
from importlib.metadata import distribution
from importlib.util import find_spec

from compas.geometry import Box
from compas.geometry import Frame
from compas.plugins import ExtensionPoint
from compas.plugins import PluginManager
from compas.scene import Scene
from compas_model.elements import MeshElement
from compas_model.models import Model
from compas_model.scene import ElementObject
from compas_model.scene import ModelObject


model_distribution = distribution("compas_model")
wheel = Parser().parsestr(model_distribution.read_text("WHEEL") or "")
assert wheel["Root-Is-Purelib"] == "true"
assert wheel.get_all("Tag") == ["py3-none-any"]
assert model_distribution.locate_file("compas_model/py.typed").is_file()
assert {"viz", "collision"} <= set(model_distribution.metadata.get_all("Provides-Extra", []))

entry_points = [entry_point for entry_point in model_distribution.entry_points if entry_point.group == "compas.plugins"]
assert [(entry_point.name, entry_point.value) for entry_point in entry_points] == [("compas_model", "compas_model.plugins")]

manager = PluginManager(entry_points_provider=lambda *, group: entry_points)
assert manager.load_plugins() == 2

type_factory = ExtensionPoint(
    domain="https://plugins.compas.dev/",
    category="factories",
    name="register_scene_objects",
)
operation_factory = ExtensionPoint(
    domain="https://plugins.compas.dev/",
    category="factories",
    name="register_scene_operations",
)
assert [(implementation.id, implementation.spec.requires) for implementation in manager.registry[type_factory]] == [
    ("compas_model.plugins.register_scene_objects", ()),
]
assert [(implementation.id, implementation.spec.requires) for implementation in manager.registry[operation_factory]] == [
    ("compas_model.plugins.register_scene_operations", ("compas_desktop",)),
]

with_desktop = "--desktop" in sys.argv[1:]
with_collision = "--collision" in sys.argv[1:]
assert (find_spec("compas_desktop") is not None) == with_desktop
assert (find_spec("coal") is not None) == with_collision
assert manager.select(type_factory) is not None
assert bool(manager.collect(operation_factory)) == with_desktop
assert not [
    name
    for name in sys.modules
    if name == "compas_desktop"
    or name.startswith("compas_desktop.")
    or name == "PySide6"
    or name.startswith("PySide6.")
    or name == "OpenGL"
    or name.startswith("OpenGL.")
    or name == "compas_model.desktop"
    or name.startswith("compas_model.desktop.")
]

model = Model()
element = model.add_element(MeshElement(Box().to_polygonal_surface().to_mesh()))
other = model.add_element(MeshElement(Box(frame=Frame([0.25, 0, 0])).to_polygonal_surface().to_mesh()))
assert list(model.collisions()) == [(element, other)]
assert "coal" not in sys.modules
if with_collision:
    assert list(model.collisions(precision="precise")) == [(element, other)]
    assert "coal" in sys.modules
else:
    try:
        list(model.collisions(precision="precise"))
    except ImportError as error:
        assert "compas_model[collision]" in str(error)
    else:
        raise AssertionError("Precise mesh collision should require Coal.")
model.remove_element(other)
scene = Scene()
root = scene.add(model)
(elements,) = root.children
(child,) = elements.children
assert child.element is element
assert set(scene.item_store) == {model.guid}
assert type(root) is ModelObject
assert type(child) is ElementObject
assert elements.name == "Elements"
if not with_desktop:
    assert not any(name.split(".")[0] in {"PySide6", "OpenGL"} for name in sys.modules)
    assert "compas_model.desktop" not in sys.modules

if with_desktop:
    from compas_desktop.rendering import SceneRenderer

    drawing = SceneRenderer().draw(scene)
    assert child.guid in drawing.object_guids
    assert len(drawing.vertices) == 36
