"""Shared COMPAS Model viewer utilities for executable visual examples.

Examples open a viewer window by default. Pass ``--image PATH`` to render the
scene to an image file instead, without opening a window.
"""

import sys

from compas.colors import Color
from compas.datastructures import Mesh
from compas.geometry import Brep
from compas_model.elements import BrepElement
from compas_model.elements import Group
from compas_model.elements import MeshElement
from compas_model.models import Model

BLUE = Color(0.20, 0.45, 0.85)
GREEN = Color(0.20, 0.70, 0.35)
AMBER = Color(0.95, 0.60, 0.10)
RED = Color(0.85, 0.20, 0.20)
GREY = Color(0.55, 0.58, 0.62)
DARK = Color(0.12, 0.14, 0.18)


def validate_viewer_backend():
    """Validate the viewer dependency without opening a window."""

    from compas_viewer.config import Config

    Config()


def present(controller, width=1200, height=800, direction=(1.0, -1.4, 0.9), distance=1.6):
    """Open the viewer, or save the scene to the image given with ``--image``.

    The image is taken from `direction`, at `distance` times the diagonal of
    the bounding box of all elements.
    """
    if "--image" not in sys.argv:
        controller.show_viewer()
        return

    path = sys.argv[sys.argv.index("--image") + 1]
    points = []
    for element in controller.model.elements():
        if isinstance(element, Group):
            continue
        geometry = element.final_geometry
        # Mesh vertices also bound flat meshes, such as contact interfaces.
        points.extend(geometry.vertices_attributes("xyz") if isinstance(geometry, Mesh) else element.aabb.points)
    low = [min(point[i] for point in points) for i in range(3)]
    high = [max(point[i] for point in points) for i in range(3)]
    center = [(a + b) / 2 for a, b in zip(low, high)]
    extent = max(sum((b - a) ** 2 for a, b in zip(low, high)) ** 0.5, 1e-6)
    length = sum(d**2 for d in direction) ** 0.5

    camera = controller.viewer.renderer.camera
    camera.scale = extent / 10
    camera.target = center
    camera.position = [c + d / length * distance * extent for c, d in zip(center, direction)]
    controller.viewer.save_image(path, width, height)
    print(f"saved {path}")


def show_scene(title, objects, labels):
    """Display example geometry through the COMPAS Model viewer."""
    from compas.scene import TextAnnotation
    from compas_model.viewer import ModelViewer
    from compas_viewer import Viewer
    from compas_viewer.config import Config

    model = Model()
    elements = []

    for geometry, name, color, opacity in objects:
        if isinstance(geometry, Mesh):
            element = MeshElement(geometry=geometry, name=name)
        elif isinstance(geometry, Brep):
            element = BrepElement(geometry=geometry, name=name)
        else:
            raise TypeError(f"Unsupported example geometry: {type(geometry).__name__}.")
        model.add_element(element)
        elements.append((element, color, opacity))

    config = Config()
    config.window.title = title
    controller = ModelViewer(model, viewer=Viewer(config=config))

    for element, color, opacity in elements:
        scene_object = controller.object_for_element(element)
        scene_object.facecolor = color
        scene_object.edgecolor = DARK
        scene_object.opacity = opacity

    for text, position, color in labels:
        controller.viewer.scene.add_annotation(TextAnnotation(text, position, height=18), label_background=color)

    present(controller)
