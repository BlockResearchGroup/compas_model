"""Shared stock Desktop viewer helpers for development checks."""

from compas.colors import Color
from compas.datastructures import Mesh
from compas.geometry import Brep
from compas_model.elements import BrepElement
from compas_model.elements import MeshElement
from compas_model.interactions import Contact
from compas_model.models import Model

BLUE = Color(0.20, 0.45, 0.85)
GREEN = Color(0.20, 0.70, 0.35)
AMBER = Color(0.95, 0.60, 0.10)
RED = Color(0.85, 0.20, 0.20)
GREY = Color(0.55, 0.58, 0.62)
DARK = Color(0.12, 0.14, 0.18)


def validate_viewer_backend():
    """Validate the viewer dependency without opening a window."""

    from compas_desktop import Viewer

    return Viewer


def show_scene(title, objects, labels):
    """Display test geometry with the standard Desktop Viewer."""
    from compas.scene import TextAnnotation
    from compas_desktop import Viewer
    from compas_model.desktop import model_document
    from compas_model.scene import ElementObject

    model = Model(name=title)
    styles = {}
    contacts = []

    for geometry, name, color, opacity in objects:
        if isinstance(geometry, Contact):
            contacts.append((geometry, name, color, opacity))
            continue
        if isinstance(geometry, Mesh):
            element = MeshElement(geometry=geometry, name=name)
        elif isinstance(geometry, Brep):
            element = BrepElement(geometry=geometry, name=name)
        else:
            raise TypeError(f"Unsupported example geometry: {type(geometry).__name__}.")
        model.add_element(element)
        styles[element.guid] = (color, opacity)

    document = model_document(model)
    for occurrence in document.scene.objects:
        if isinstance(occurrence, ElementObject):
            occurrence.facecolor, occurrence.opacity = styles[occurrence.element.guid]
            occurrence.edgecolor = DARK

    for contact, name, color, opacity in contacts:
        document.scene.add(contact, name=name, color=color, opacity=opacity)

    for text, position, color in labels:
        document.scene.add_annotation(TextAnnotation(text, position, height=18), label_background=color)

    viewer = Viewer(document)
    viewer.window.setWindowTitle(title)
    viewer.show()
