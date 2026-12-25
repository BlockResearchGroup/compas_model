"""Model a two-storey building and cut an upper-storey plan."""

import sys
from itertools import pairwise
from itertools import product

from compas.geometry import Box
from compas.geometry import Frame
from compas.geometry import Translation
from compas_model.definitions import BeamDefinition
from compas_model.definitions import PlateDefinition
from compas_model.elements import PrimitiveElement
from compas_model.grids import Grid
from compas_model.models import Model

# =============================================================================
# Input
# =============================================================================

length = 6.0
width = 4.0
storey_height = 3.0
column_width = 0.4
beam_depth = 0.45
floor_thickness = 0.20
wall_thickness = 0.20
clear_length = length - 2 * column_width
clear_width = width - 2 * column_width

# =============================================================================
# Model and element definitions
# =============================================================================

model = Model(name="Two-storey concrete frame", unit="M")
levels = ("Ground", "Upper", "Roof")
grid = model.add_grid(
    Grid(
        u={"A": column_width / 2, "B": length - column_width / 2},
        v={"1": column_width / 2, "2": width - column_width / 2},
        w={name: index * storey_height for index, name in enumerate(levels)},
        name="Building grid",
    )
)
column_type = model.add_definition(BeamDefinition(storey_height - floor_thickness, column_width, column_width, name="Column"))
long_beam_type = model.add_definition(BeamDefinition(clear_length, 0.30, beam_depth, name="Long beam"))
short_beam_type = model.add_definition(BeamDefinition(clear_width, 0.30, beam_depth, name="Short beam"))
floor_type = model.add_definition(PlateDefinition(length, width, floor_thickness, name="Floor slab"))

# =============================================================================
# Storeys and roof
# =============================================================================

slabs = []
walls = []
storeys = []
for level, upper_level in pairwise(levels):
    storey = model.add_group(f"{level} storey")
    storeys.append(storey)
    floor_placement = grid.face(("A", "1", level), ("B", "1", level), ("A", "2", level))
    slabs.append(model.add_instance(floor_type, parent=storey, placement=floor_placement))

    for column_index, (u, v) in enumerate(product(("A", "B"), ("1", "2")), start=1):
        placement = grid.span((u, v, level), (u, v, upper_level))
        offset = Translation.from_vector([floor_thickness, 0, 0])
        model.add_instance(column_type, parent=storey, placement=placement, transformation=offset, name=f"Column {column_index}")

    beam_z = storey_height - beam_depth / 2
    offset = Translation.from_vector([column_width / 2, 0, beam_z])
    for v in ("1", "2"):
        placement = grid.span(("A", v, level), ("B", v, level))
        model.add_instance(long_beam_type, parent=storey, placement=placement, transformation=offset)
    for u in ("A", "B"):
        placement = grid.span((u, "1", level), (u, "2", level))
        model.add_instance(short_beam_type, parent=storey, placement=placement, transformation=offset)

    wall_height = storey_height - beam_depth - floor_thickness
    wall_z = floor_thickness + wall_height / 2
    rear_wall = Box(clear_length, wall_thickness, wall_height, frame=Frame([(length - column_width) / 2, 0, wall_z]))
    side_wall = Box(clear_width, wall_thickness, wall_height, frame=Frame([(width - column_width) / 2, 0, wall_z]))
    rear_placement = grid.span(("A", "2", level), ("B", "2", level))
    side_placement = grid.span(("A", "1", level), ("A", "2", level))
    walls.append(model.add_element(PrimitiveElement(rear_wall, name="Rear infill"), parent=storey, placement=rear_placement))
    walls.append(model.add_element(PrimitiveElement(side_wall, name="Side infill"), parent=storey, placement=side_placement))

roof_placement = grid.face(("A", "1", "Roof"), ("B", "1", "Roof"), ("A", "2", "Roof"))
roof = model.add_instance(floor_type, name="Roof slab", placement=roof_placement)
slabs.append(roof)

# =============================================================================
# Upper-storey section
# =============================================================================

upper_storey = storeys[1]
cutting_frame = Frame([0, 0, storey_height + 1.2])
section = model.section(cutting_frame, elements=upper_storey.children)
plan_regions = [(model.element_by_guid(result.source_guid), region) for result in section.intersecting for region in result.regions]
for element, region in plan_regions:
    print(f"{element.name}: {region.area:.2f} m²")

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
            occurrence.facecolor = "#899DB1"
            occurrence.edgecolor = "#47596A"
            if occurrence.element in walls:
                occurrence.facecolor = "#CCAF88"
            elif occurrence.element in slabs:
                occurrence.facecolor = "#B7C7D5"
            if occurrence.element is roof:
                occurrence.show_faces = False

    viewer = Viewer(
        document,
        config=ViewerConfig(
            window=WindowConfig(width=1280, height=760),
            viewport=ViewportConfig(background=(0.955, 0.969, 0.985), show_grid=False),
            appearance="light",
        ),
    )
    building_scene_guid = viewer.scene.guid
    plan_scene = viewer.add_scene("Upper-storey plan")
    for element, region in plan_regions:
        plan_scene.add(region, name=element.name, color="#CCAF88" if element in walls else "#899DB1")
    viewer.refresh_scene()
    viewer.activate_scene(building_scene_guid)
    viewer.set_camera_position((12, -13, 10), (length / 2, width / 2, storey_height))
    viewer.show()
