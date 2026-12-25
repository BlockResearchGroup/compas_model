"""Use directed BRep modifiers to cut three openings into a wall."""

import sys
from typing import cast

from compas.geometry import Box
from compas.geometry import Brep
from compas.geometry import Frame
from compas_model.elements import BrepElement
from compas_model.models import Model
from compas_model.modifiers import BrepDifferenceModifier

# =============================================================================
# Input
# =============================================================================

length = 8.0
thickness = 0.30
height = 3.0
window_width = 1.2
window_height = 1.4
window_center_z = 1.6

# =============================================================================
# Model and openings
# =============================================================================

model = Model(name="Wall with window openings", unit="M")
wall_box = Box(length, thickness, height, frame=Frame([0, 0, height / 2]))
wall = model.add_element(BrepElement(wall_box.to_brep(), name="Wall"))
cutters = model.add_group("Window cutters")

for index, x in enumerate((-2.5, 0.0, 2.5), start=1):
    # Extend past both wall faces so each subtraction forms a through opening.
    cutter_box = Box(window_width, 2 * thickness, window_height, frame=Frame([x, 0, window_center_z]))
    cutter = model.add_element(BrepElement(cutter_box.to_brep(), name=f"Window {index}"), parent=cutters)
    model.add_modifier(cutter, wall, BrepDifferenceModifier())

# =============================================================================
# Geometry stages
# =============================================================================

before = cast(Brep, wall.model_geometry)
after = cast(Brep, wall.final_geometry)
print(f"Wall volume before cutting: {before.volume:.3f} m³")
print(f"Wall volume after cutting: {after.volume:.3f} m³")

# =============================================================================
# Visualisation
# =============================================================================

if "--no-viewer" not in sys.argv:
    from compas_desktop import Viewer
    from compas_desktop import ViewerConfig
    from compas_desktop import ViewportConfig
    from compas_desktop import WindowConfig
    from compas_model.desktop import model_document
    from compas_model.scene import ElementObject

    document = model_document(model)
    for occurrence in document.scene.objects:
        if isinstance(occurrence, ElementObject):
            if occurrence.element is wall:
                occurrence.color = "#A4AEBA"
            elif occurrence.element is cutters:
                occurrence.show = False
            elif occurrence.element.parent is cutters:
                occurrence.color = "#B96D34"
                occurrence.show_faces = False
                occurrence.edgewidth = 2.0

    viewer = Viewer(
        document,
        config=ViewerConfig(
            window=WindowConfig(width=1280, height=700),
            viewport=ViewportConfig(background=(0.955, 0.969, 0.985), show_grid=False),
            appearance="light",
        ),
    )
    viewer.set_camera_position((3.2, -10.0, 4.8), (0, 0, 1.5))
    viewer.show()
