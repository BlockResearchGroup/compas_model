"""Regenerate the tutorial PNGs in a desktop session with the viz extra."""

from pathlib import Path

from PySide6.QtOpenGLWidgets import QOpenGLWidget
from PySide6.QtWidgets import QApplication

from compas.geometry import Box
from compas.geometry import Frame
from compas.geometry import Translation
from compas_desktop import Viewer
from compas_desktop import ViewerConfig
from compas_desktop import ViewportConfig
from compas_desktop import WindowConfig
from compas_model.desktop import model_document
from compas_model.elements import Group
from compas_model.elements import PrimitiveElement
from compas_model.models import Model
from compas_model.scene import ElementObject

OUTPUT = Path(__file__).resolve().parent
BLOCK_COLORS = {"Left": "#6794C5", "Right": "#61ABA2"}
EDGE_COLOR = "#30445C"
CONTEXT_COLOR = "#8B9AAF"


def save_image(viewer: Viewer, viewport: QOpenGLWidget, filename: str) -> None:
    """Draw the current scene and save the viewport beside this script."""
    viewer.refresh_scene()
    QApplication.processEvents()
    image = viewport.grabFramebuffer()
    path = OUTPUT / filename
    if image.isNull() or not image.save(str(path)):
        raise RuntimeError(f"Could not capture {path}. Run this script in a desktop session with OpenGL.")


model = Model(name="Two blocks", unit="M")
assembly = model.add_element(Group(name="Assembly"))
left = model.add_element(PrimitiveElement(Box(1, 1, 1), name="Left"), parent=assembly)
right = model.add_element(PrimitiveElement(Box(1, 1, 1), transformation=Translation.from_vector([1, 0, 0]), name="Right"))
review = model.add_collection("Review set")
review.add_elements([left, right])
model.add_interaction(left, right)
model.compute_contacts(tolerance=1e-6, minimum_area=0.01)

frame = Frame.worldXY()
section = model.section(frame, elements=review.elements())
clip = model.clip(frame, elements=review.elements())

document = model_document(model)
scene = document.scene
(root,) = scene.root.children
elements, contacts = root.children
blocks = [obj for obj in elements.traverse() if isinstance(obj, ElementObject) and obj.element in (left, right)]
for block in blocks:
    block.facecolor = BLOCK_COLORS[block.element.name]
    block.edgecolor = EDGE_COLOR
    block.edgewidth = 2.0

section_group = scene.add_group("Section", show=False)
for result in section.elements:
    source = model.element_by_guid(result.source_guid)
    for region in result.regions:
        scene.add(region, parent=section_group, name=source.name, color=BLOCK_COLORS[source.name], boundarycolor=EDGE_COLOR, boundarywidth=2.0)

clip_group = scene.add_group("Clip", show=False)
for result in clip.elements:
    source = model.element_by_guid(result.source_guid)
    if result.geometry is not None:
        scene.add(result.geometry, parent=clip_group, name=source.name, facecolor=BLOCK_COLORS[source.name], show_edges=False, show_vertices=False)

viewer = Viewer(
    document,
    config=ViewerConfig(
        window=WindowConfig(width=1240, height=680),
        viewport=ViewportConfig(background=(0.955, 0.969, 0.985), show_grid=False),
        appearance="light",
    ),
)
try:
    viewer.window.show()
    QApplication.processEvents()
    viewport = viewer.window.centralWidget()
    if not isinstance(viewport, QOpenGLWidget) or not viewport.isValid():
        raise RuntimeError("The COMPAS Desktop OpenGL viewport could not be initialized.")
    viewer.fit_scene()
    save_image(viewer, viewport, "two-blocks.png")

    for block in blocks:
        block.show_faces = False
        block.edgecolor = CONTEXT_COLOR

    contacts.show = True
    save_image(viewer, viewport, "contact.png")

    contacts.show = False
    section_group.show = True
    save_image(viewer, viewport, "section.png")

    section_group.show = False
    clip_group.show = True
    save_image(viewer, viewport, "clip.png")
finally:
    viewer.window.close()
