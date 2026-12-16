"""Build a small frame with a spatial hierarchy, placement, and collections.

Each storey is a group. Columns and slabs are placed relative to their storey,
so moving a storey moves everything on it.

Run with ``--no-viewer`` to execute the assertions without opening a window.
"""

import sys

from _viewer import AMBER
from _viewer import BLUE
from _viewer import DARK
from _viewer import GREY
from _viewer import present

from compas.geometry import Box
from compas.geometry import Translation
from compas_model.elements import Group
from compas_model.elements import PrimitiveElement
from compas_model.models import Model

SPAN = 6.0  # distance between column axes
HEIGHT = 3.0  # column height
COLUMN = 0.3  # column width
SLAB = 0.25  # slab thickness
STOREYS = 3

model = Model(name="frame")
columns = model.add_collection("Columns")
slabs = model.add_collection("Slabs")

for index in range(STOREYS):
    # The storey is placed once; its elements are positioned relative to it.
    storey = model.add_element(Group(name=f"Storey {index}"))
    storey.transformation = Translation.from_vector([0, 0, index * (HEIGHT + SLAB)])

    for number, (x, y) in enumerate([(0, 0), (SPAN, 0), (SPAN, SPAN), (0, SPAN)]):
        column = PrimitiveElement(
            Box(COLUMN, COLUMN, HEIGHT),
            transformation=Translation.from_vector([x, y, HEIGHT / 2]),
            name=f"Column {index}.{number}",
        )
        model.add_element(column, parent=storey)
        columns.add_element(column)

    slab = PrimitiveElement(
        Box(SPAN + COLUMN, SPAN + COLUMN, SLAB),
        transformation=Translation.from_vector([SPAN / 2, SPAN / 2, HEIGHT + SLAB / 2]),
        name=f"Slab {index}",
    )
    model.add_element(slab, parent=storey)
    slabs.add_element(slab)

# Every storey has four columns and a slab below a group node.
assert len(list(model.elements())) == STOREYS * 6
assert len(list(columns.elements())) == 4 * STOREYS
assert len(list(slabs.elements())) == STOREYS

# Element geometry is local; the hierarchy places it in the model.
top = list(slabs.elements())[-1]
assert top.local_geometry.aabb.frame.point.z == 0
assert abs(top.model_geometry.aabb.frame.point.z - (STOREYS * (HEIGHT + SLAB) - SLAB / 2)) < 1e-9

# Moving the second storey up moves its columns and its slab, and the storey above stays put.
second = model.find_element_with_name_or_fail("Storey 1")
second.transformation = Translation.from_vector([0, 0, HEIGHT + SLAB + 1.0])
assert abs(second.children[-1].model_geometry.aabb.frame.point.z - (2 * (HEIGHT + SLAB) + 1.0 - SLAB / 2)) < 1e-9
second.transformation = Translation.from_vector([0, 0, HEIGHT + SLAB])

print(model.tree)
print(f"columns: {len(list(columns.elements()))}, slabs: {len(list(slabs.elements()))}")

if "--no-viewer" not in sys.argv:
    from compas_model.viewer import ModelViewer

    controller = ModelViewer(model)
    controller.viewer.config.window.title = "Frame: storeys, columns and slabs"
    for element in columns.elements():
        scene_object = controller.object_for_element(element)
        scene_object.facecolor = BLUE
        scene_object.edgecolor = DARK
    for element in slabs.elements():
        scene_object = controller.object_for_element(element)
        scene_object.facecolor = AMBER if element is top else GREY
        scene_object.edgecolor = DARK
    present(controller)
