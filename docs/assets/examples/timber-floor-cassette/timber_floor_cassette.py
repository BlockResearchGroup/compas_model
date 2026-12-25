"""Model a timber floor cassette and inspect bearing at its sheathing joint."""

import sys

from compas.geometry import Frame
from compas.geometry import Transformation
from compas.geometry import Translation
from compas_model.definitions import BeamDefinition
from compas_model.definitions import PlateDefinition
from compas_model.models import Model

# =============================================================================
# Input
# =============================================================================

length = 2400
width = 2400
member_width = 45
member_depth = 220
deck_gap = 3
panel_width = (width - deck_gap) / 2

# =============================================================================
# Model and element definitions
# =============================================================================

model = Model(name="Timber floor cassette", unit="MM")
framing = model.add_group("Framing")
sheathing = model.add_group("Sheathing")

joist_type = model.add_definition(BeamDefinition(length - 2 * member_width, member_width, member_depth, name="Joist"))
rim_type = model.add_definition(BeamDefinition(width, member_width, member_depth, name="Rim beam"))
panel_type = model.add_definition(PlateDefinition(length, panel_width, 18, name="Sheathing panel"))

# =============================================================================
# Framing and sheathing
# =============================================================================

joist_positions = (member_width / 2, 600, width / 2, 1800, width - member_width / 2)
joists = []
for index, y in enumerate(joist_positions, start=1):
    placement = Translation.from_vector([member_width, y, member_depth / 2])
    joists.append(model.add_instance(joist_type, parent=framing, transformation=placement, name=f"Joist {index}"))

for index, x in enumerate((member_width / 2, length - member_width / 2), start=1):
    frame = Frame([x, 0, member_depth / 2], [0, 1, 0], [-1, 0, 0])
    model.add_instance(rim_type, parent=framing, transformation=Transformation.from_frame(frame), name=f"Rim beam {index}")

panels = []
for name, y in (("Panel A", panel_width / 2), ("Panel B", width - panel_width / 2)):
    placement = Translation.from_vector([length / 2, y, member_depth])
    panels.append(model.add_instance(panel_type, parent=sheathing, transformation=placement, name=name))

# =============================================================================
# Bearing and overlap checks
# =============================================================================

model.compute_contacts(tolerance=0.1, minimum_area=1.0)
seam_joist = joists[2]
for panel in panels:
    records = model.contact_records_between(seam_joist, panel)
    bearing_area = sum(contact.region.area for record in records for contact in record.contacts)
    print(f"{panel.name} / {seam_joist.name}: {bearing_area:,.0f} mm² of bearing area")

print(f"Panel bounds overlap: {panels[0].is_collision(panels[1])}")

# =============================================================================
# Visualisation
# =============================================================================

if "--no-viewer" not in sys.argv:
    from compas_desktop import Viewer
    from compas_desktop import ViewerConfig
    from compas_desktop import ViewportConfig
    from compas_desktop import WindowConfig
    from compas_model.desktop import model_document
    from compas_model.scene import ContactObject
    from compas_model.scene import ElementObject

    document = model_document(model)
    bearing_records = {str(record.guid) for record in model.contact_records_between(seam_joist, panels[1])}
    for occurrence in document.scene.objects:
        if isinstance(occurrence, ElementObject):
            if occurrence.element in panels:
                occurrence.facecolor = "#E6C58A"
                occurrence.edgecolor = "#8B6B42"
            else:
                occurrence.facecolor = "#BC885F"
                occurrence.edgecolor = "#624731"
            if occurrence.element in (seam_joist, panels[1]):
                occurrence.show_faces = False
                occurrence.edgecolor = "#687B86"
        elif isinstance(occurrence, ContactObject):
            occurrence.show = occurrence.record_guid in bearing_records

    contacts = document.scene.find_by_name("Contacts")
    if contacts is not None:
        contacts.show = True

    viewer = Viewer(
        document,
        config=ViewerConfig(
            window=WindowConfig(width=1280, height=700),
            viewport=ViewportConfig(background=(0.955, 0.969, 0.985), show_grid=False),
            appearance="light",
        ),
    )
    viewer.set_camera_position((4600, 5500, 4300), (length / 2, width / 2, member_depth / 2))
    viewer.show()
