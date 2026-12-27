"""Assemble a masonry arch from reusable block definitions."""

import sys
from itertools import pairwise
from math import cos
from math import isfinite
from math import pi
from math import radians
from math import sin

from compas.datastructures import Mesh
from compas.geometry import Frame
from compas.geometry import Transformation
from compas.geometry import Translation
from compas_model.definitions import ElementDefinition
from compas_model.definitions import PlateDefinition
from compas_model.models import Model

# =============================================================================
# Input
# =============================================================================

inner_radius = 2.0
thickness = 0.42
depth = 0.60
springing_height = 0.65
blocks_per_side = 5
standard_angle = radians(16)
keystone_angle = pi - 2 * blocks_per_side * standard_angle


# =============================================================================
# Block definitions
# =============================================================================


class VoussoirDefinition(ElementDefinition):
    """Define a faceted arch block in coordinates local to its inner edge.

    Parameters
    ----------
    inner_radius, thickness, depth
        Intrados radius, radial thickness, and depth along the arch axis.
    angle
        Angle between the radial joint faces, in radians.
    name
        Name of the block type.

    """

    def __init__(self, inner_radius: float, thickness: float, depth: float, angle: float, name: str | None = None) -> None:
        if any(not isfinite(value) or value <= 0 for value in (inner_radius, thickness, depth)):
            raise ValueError("Block dimensions must be finite and positive.")
        if not 0 < angle < pi:
            raise ValueError("A block angle must lie between zero and pi radians.")
        super().__init__(name=name)
        self._inner_radius = inner_radius
        self._thickness = thickness
        self._depth = depth
        self._angle = angle

    @property
    def parameters(self) -> dict[str, float]:
        """Return the dimensions and angle of the block."""
        return {
            "inner_radius": self._inner_radius,
            "thickness": self._thickness,
            "depth": self._depth,
            "angle": self._angle,
        }

    def compute_geometry(self) -> Mesh:
        """Return the block mesh with local X radial and local Z along the arch axis."""
        inner = self._inner_radius
        outer = inner + self._thickness
        half_angle = self._angle / 2
        corners = ((inner, -1), (outer, -1), (outer, 1), (inner, 1))
        profile = [(radius * cos(half_angle) - inner, side * radius * sin(half_angle)) for radius, side in corners]
        vertices = [(x, y, z) for z in (-self._depth / 2, self._depth / 2) for x, y in profile]
        faces = [[3, 2, 1, 0], [4, 5, 6, 7]]
        for index in range(4):
            neighbor = (index + 1) % 4
            faces.append([index, neighbor, neighbor + 4, index + 4])
        return Mesh.from_vertices_and_faces(vertices, faces)


model = Model(name="Masonry arch", unit="M")
standard = model.add_definition(VoussoirDefinition(inner_radius, thickness, depth, standard_angle, name="Standard voussoir"))
keystone_type = model.add_definition(VoussoirDefinition(inner_radius, thickness, depth, keystone_angle, name="Keystone"))
pier_type = model.add_definition(PlateDefinition(thickness + 0.16, depth + 0.12, springing_height, name="Springing pier"))

# =============================================================================
# Radial assembly
# =============================================================================

supports = model.add_group("Piers")
arch = model.add_group("Arch ring")
piers = []
for name, side in (("Right pier", 1), ("Left pier", -1)):
    placement = Translation.from_vector([side * (inner_radius + thickness / 2), 0, 0])
    piers.append(model.add_instance(pier_type, name=name, transformation=placement, parent=supports))

block_schedule = [(standard, standard_angle)] * blocks_per_side + [(keystone_type, keystone_angle)] + [(standard, standard_angle)] * blocks_per_side
blocks = []
start_angle = 0.0
for index, (definition, angle) in enumerate(block_schedule, start=1):
    center_angle = start_angle + angle / 2
    c, s = cos(center_angle), sin(center_angle)
    frame = Frame([inner_radius * c, 0, springing_height + inner_radius * s], [c, 0, s], [-s, 0, c])
    name = "Keystone" if definition is keystone_type else f"Voussoir {index:02d}"
    blocks.append(model.add_instance(definition, name=name, transformation=Transformation.from_frame(frame), parent=arch))
    start_angle += angle

# =============================================================================
# Joints
# =============================================================================

ring = [piers[0], *blocks, piers[1]]
for first, second in pairwise(ring):
    model.add_interaction(first, second)

model.compute_contacts(tolerance=1e-6, minimum_area=1e-4)
keystone = blocks[blocks_per_side]
neighbors = (blocks[blocks_per_side - 1], blocks[blocks_per_side + 1])
crown_joints = [(block, model.contact_records_between(block, keystone)) for block in neighbors]
print(f"Standard voussoirs: {len(list(model.instances_of(standard.guid)))} instances of one definition")
print(f"Contact joints: {len(list(model.contact_records()))}")
for neighbor, records in crown_joints:
    area = sum(contact.region.area for record in records for contact in record.contacts)
    print(f"{neighbor.name} with keystone: {area:.3f} m²")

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
    crown_guids = {str(record.guid) for _, records in crown_joints for record in records}
    for occurrence in document.scene.objects:
        if isinstance(occurrence, ElementObject):
            occurrence.color = "#CFB391"
            if occurrence.element is keystone:
                occurrence.color = "#BA7A3E"
            elif occurrence.element in piers:
                occurrence.color = "#999593"
        elif isinstance(occurrence, ContactObject):
            occurrence.show = occurrence.record_guid in crown_guids

    viewer = Viewer(
        document,
        config=ViewerConfig(
            window=WindowConfig(width=1280, height=700),
            viewport=ViewportConfig(background=(0.955, 0.969, 0.985), show_grid=False),
            appearance="light",
        ),
    )
    viewer.set_camera_position((2.35, -6.5, 3.85), (0, 0, 1.50))
    viewer.show()
