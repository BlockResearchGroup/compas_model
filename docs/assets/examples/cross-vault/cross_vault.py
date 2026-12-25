"""Inspect the contact neighbourhood of a masonry block in a cross vault."""

import sys
from pathlib import Path

from compas.files import read_obj_meshes
from compas_model.elements import MeshElement
from compas_model.models import Model

# =============================================================================
# Input
# =============================================================================

mesh_file = Path(__file__).with_name("cross_vault.obj")

# =============================================================================
# Model
# =============================================================================

model = Model(name="Masonry cross vault", unit="MM")

for index, mesh in enumerate(read_obj_meshes(mesh_file), start=1):
    model.add_element(MeshElement(mesh, name=f"Block {index:03d}"))

# =============================================================================
# Contacts
# =============================================================================

model.compute_contacts(tolerance=0.01, minimum_area=0.01)
records = list(model.contact_records())
print(f"{len(records)} contacting block pairs")

# =============================================================================
# Contact neighbourhood
# =============================================================================

records_by_block = {}
for record in records:
    records_by_block.setdefault(record.element_a, []).append(record)
    records_by_block.setdefault(record.element_b, []).append(record)

block_guid = max(records_by_block, key=lambda guid: len(records_by_block[guid]))
block = model.element_by_guid(block_guid)
block_records = records_by_block[block_guid]
neighbors = {guid for record in block_records for guid in (record.element_a, record.element_b)} - {block_guid}
area = sum(contact.region.area for record in block_records for contact in record.contacts)
print(f"{block.name} meets {len(neighbors)} neighbours across {area:.1f} mm² of contact area")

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
    visible_contacts = {str(record.guid) for record in block_records}
    for occurrence in document.scene.objects:
        if isinstance(occurrence, ElementObject):
            occurrence.color = "#C4A889"
            occurrence.edgecolor = "#615248"
            if occurrence.element_guid == block_guid or occurrence.element_guid in neighbors:
                occurrence.show_faces = False
                occurrence.edgecolor = "#C98724" if occurrence.element_guid == block_guid else "#435663"
                occurrence.edgewidth = 2.0
        elif isinstance(occurrence, ContactObject):
            occurrence.show = occurrence.record_guid in visible_contacts

    contacts = document.scene.find_by_name("Contacts")
    if contacts is not None:
        contacts.show = True

    viewer = Viewer(
        document,
        config=ViewerConfig(
            window=WindowConfig(width=1280, height=760),
            viewport=ViewportConfig(background=(0.955, 0.969, 0.985), show_grid=False),
            appearance="light",
        ),
    )
    viewer.show()
