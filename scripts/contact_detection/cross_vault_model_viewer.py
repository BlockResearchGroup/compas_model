"""Inspect cross-vault elements and contact regions in the stock Desktop Viewer.

Run with ``--no-viewer`` to validate model construction and contact metadata
without opening a window.
"""

import sys
from collections import defaultdict
from typing import Any
from typing import cast

from _cross_vault import build_cross_vault
from _viewer import AMBER
from _viewer import BLUE
from _viewer import DARK

model, blocks, contact_edges, contacts = build_cross_vault()
model.unit = "MM"

collections = {name: model.add_collection(name) for name in ("North West", "North East", "South West", "South East")}
neighbors = defaultdict(set)
region_counts = defaultdict(int)

for edge in contact_edges:
    u, v = cast(tuple[str, str], edge)
    a = model.element_by_guid(u)
    b = model.element_by_guid(v)
    regions = [contact for record in model.contact_records_between(a, b) for contact in record.contacts]
    neighbors[str(a.guid)].add(str(b.guid))
    neighbors[str(b.guid)].add(str(a.guid))
    region_counts[str(a.guid)] += len(regions)
    region_counts[str(b.guid)] += len(regions)

for block in blocks:
    geometry = cast(Any, block.final_geometry)
    x, y, _ = geometry.centroid
    quadrant = ("North" if y >= 0 else "South") + (" East" if x >= 0 else " West")
    collections[quadrant].add_element(block)
    block.treenode.attributes.update(
        {
            "quadrant": quadrant,
            "contacting_neighbors": len(neighbors[str(block.guid)]),
            "contact_regions": region_counts[str(block.guid)],
        }
    )

focus = max(blocks, key=lambda block: (region_counts[str(block.guid)], len(neighbors[str(block.guid)])))

print(f"blocks: {len(blocks)}")
print(f"collections: {len(collections)}")
print(f"contact regions: {len(contacts)}")
print(f"selected block: {focus.name}")
print(f"selected block contacts: {focus.treenode.attributes['contact_regions']}")

if "--no-viewer" not in sys.argv:
    from compas_desktop import Viewer
    from compas_model.desktop import model_document
    from compas_model.scene import ElementObject

    document = model_document(model)
    selected = None
    for occurrence in document.scene.objects:
        if isinstance(occurrence, ElementObject):
            occurrence.facecolor = AMBER if occurrence.element is focus else BLUE
            occurrence.edgecolor = DARK
            occurrence.opacity = 0.32
            if occurrence.element is focus:
                selected = occurrence.guid

    contact_group = document.scene.find_by_name("Contacts")
    assert contact_group is not None
    contact_group.show = True

    viewer = Viewer(document)
    viewer.window.setWindowTitle("Cross vault: elements and contacts")
    viewer.select_object(selected)
    viewer.show()
