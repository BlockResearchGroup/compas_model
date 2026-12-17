"""Cut window openings into a wall with directed BRep modifiers.

The wall and the openings are separate elements. Each opening subtracts
itself from the wall through a `BrepDifferenceModifier`, so the wall keeps its
original definition and only its final geometry has the openings.

Requires a BRep backend such as COMPAS OCC. Run with ``--no-viewer`` to execute
the assertions without opening a window.
"""

import sys

from _viewer import AMBER
from _viewer import DARK
from _viewer import GREY
from _viewer import present

from compas.geometry import Box
from compas.geometry import Frame
from compas_model.elements import BrepElement
from compas_model.models import Model
from compas_model.modifiers import BrepDifferenceModifier

LENGTH, THICKNESS, HEIGHT = 8.0, 0.3, 3.0
WINDOW_WIDTH, WINDOW_HEIGHT = 1.2, 1.4

model = Model(name="wall")
wall = model.add_element(BrepElement(Box(LENGTH, THICKNESS, HEIGHT, frame=Frame([0, 0, HEIGHT / 2])).to_brep(), name="Wall"))

openings = []
for x in (-2.5, 0.0, 2.5):
    # The opening is deeper than the wall so that it cuts all the way through.
    box = Box(WINDOW_WIDTH, THICKNESS * 2, WINDOW_HEIGHT, frame=Frame([x, 0, 1.6]))
    opening = model.add_element(BrepElement(box.to_brep(), name=f"Opening {len(openings)}"))
    model.add_modifier(opening, wall, BrepDifferenceModifier())
    openings.append(opening)

# The model geometry is the wall as defined; the final geometry has the openings.
solid = LENGTH * THICKNESS * HEIGHT
cut = len(openings) * WINDOW_WIDTH * THICKNESS * WINDOW_HEIGHT
before = wall.model_geometry.volume
after = wall.final_geometry.volume
assert before is not None and after is not None
assert abs(before - solid) < 1e-6
assert abs(after - (solid - cut)) < 1e-6
assert len(model.modifier_records_for(wall)) == len(openings)

print(f"wall volume: {before:.3f} -> {after:.3f}")

if "--no-viewer" not in sys.argv:
    from compas_model.viewer import ModelViewer

    controller = ModelViewer(model)
    controller.viewer.config.window.title = "Wall with openings cut by modifiers"
    wall_object = controller.object_for_element(wall)
    wall_object.facecolor = GREY
    wall_object.edgecolor = DARK
    for opening in openings:
        scene_object = controller.object_for_element(opening)
        scene_object.facecolor = AMBER
        scene_object.edgecolor = DARK
        scene_object.opacity = 0.35
    present(controller, direction=(0.6, -1.4, 0.5), distance=0.95)
