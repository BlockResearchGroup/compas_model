"""Form-find a tensile shade canopy and resolve the forces in its supports."""

import sys
from math import hypot

from compas.datastructures import Mesh
from compas.geometry import Box
from compas.geometry import Cylinder
from compas.geometry import Frame
from compas.geometry import Line
from compas.geometry import Point
from compas.geometry import Vector
from compas_model.elements import MeshElement
from compas_model.elements import PrimitiveElement
from compas_model.models import Model

try:
    from compas_fd.solvers import fd_numpy
except ImportError as error:
    raise ImportError("The canopy example requires a COMPAS 3-compatible version of COMPAS FD. Install the solver with `python -m pip install compas_fd`.") from error

# =============================================================================
# Input
# =============================================================================

# Dimensions are in metres, force densities are in kN/m.
half_width = 3.2
half_depth = 2.5
middle_height = 3.2
saddle_rise = 0.8
divisions = 16
interior_density = 1.0
perimeter_density = 24.0
corner_tie_length = 0.87
guy_run = 2.0
anchor_height = 0.24

# =============================================================================
# Form finding
# =============================================================================

surface = Mesh.from_meshgrid(dx=2 * half_width, dy=2 * half_depth, nx=divisions)
vertices = [[x - half_width, y - half_depth, middle_height] for x, y, _ in surface.vertices_attributes("xyz")]
corner_keys = list(surface.vertices_where(vertex_degree=2))
for key in corner_keys:
    x, y, _ = vertices[key]
    vertices[key][2] = middle_height + (saddle_rise if x * y > 0 else -saddle_rise)

# Fix only the corners so both the membrane interior and perimeter can move.
edges = list(surface.edges())
densities = [perimeter_density if surface.is_edge_on_boundary(edge) else interior_density for edge in edges]
equilibrium = fd_numpy(vertices=vertices, fixed=corner_keys, edges=edges, forcedensities=densities)
residuals = equilibrium.residuals
if residuals is None:
    raise RuntimeError("The force density solver did not return residual forces.")

max_residual = max(hypot(*residual) for key, residual in enumerate(residuals) if key not in corner_keys)
print(f"Maximum free-node residual: {max_residual:.2e} kN")
for key, xyz in zip(surface.vertices(), equilibrium.vertices, strict=True):
    surface.vertex_attributes(key, "xyz", list(xyz))

# Triangulate the solved surface for display and area measurement after the solve.
surface.triangulate()

# =============================================================================
# Model and connections
# =============================================================================

model = Model(name="Tensile shade canopy", unit="M")
membrane = model.add_element(MeshElement(surface, name="Membrane"))
poles = model.add_group("Poles")
ties = model.add_group("Ties")
anchors = model.add_group("Ground anchors")

print(f"Membrane area: {surface.area:.2f} m²")
for index, key in enumerate(corner_keys, start=1):
    corner = surface.vertex_point(key)
    # The corner tie supplies the reaction that balances the membrane forces.
    rx, ry, rz = residuals[key]
    reaction = Vector(-rx, -ry, -rz)
    head = corner + reaction.unitized() * corner_tie_length
    horizontal_reaction = Vector(reaction.x, reaction.y, 0)
    foot = Point(head.x, head.y, 0)
    anchor_point = foot + horizontal_reaction.unitized() * guy_run + Vector(0, 0, anchor_height)

    pole_axis = Line(foot, head)
    corner_tie_axis = Line(corner, head)
    guy_axis = Line(head, anchor_point)
    # The guy balances the horizontal pull at the head. The pole balances the remaining vertical force.
    guy_tension = horizontal_reaction.length * guy_axis.length / guy_run
    pole_compression = reaction.z - guy_tension * guy_axis.direction.z

    pole = model.add_element(PrimitiveElement(Cylinder.from_line_and_radius(pole_axis, 0.10), name=f"Pole {index}"), parent=poles)
    tie = model.add_element(PrimitiveElement(Cylinder.from_line_and_radius(corner_tie_axis, 0.026), name=f"Corner tie {index}"), parent=ties)
    guy = model.add_element(PrimitiveElement(Cylinder.from_line_and_radius(guy_axis, 0.026), name=f"Guy tie {index}"), parent=ties)
    block = Box(0.55, 0.55, anchor_point.z, frame=Frame([anchor_point.x, anchor_point.y, anchor_point.z / 2]))
    anchor = model.add_element(PrimitiveElement(block, name=f"Anchor {index}"), parent=anchors)

    # Record the connection chain from fabric to outside ground anchor.
    model.add_interaction(membrane, tie)
    model.add_interaction(tie, pole)
    model.add_interaction(pole, guy)
    model.add_interaction(guy, anchor)
    print(
        f"Corner {index}: corner tie {corner_tie_axis.length:.2f} m / {reaction.length:.2f} kN tension, "
        f"guy {guy_axis.length:.2f} m / {guy_tension:.2f} kN tension, pole {pole_compression:.2f} kN compression"
    )

# =============================================================================
# Visualisation
# =============================================================================

if "--no-viewer" not in sys.argv:
    from compas.geometry import Polyline
    from compas_desktop import Viewer
    from compas_desktop import ViewerConfig
    from compas_desktop import ViewportConfig
    from compas_desktop import WindowConfig
    from compas_model.desktop import model_document
    from compas_model.elements import Element
    from compas_model.scene import ElementObject

    document = model_document(model)
    colors: dict[Element | None, str] = {poles: "#435A70", ties: "#BA6743", anchors: "#8C9198"}
    for occurrence in document.scene.objects:
        if isinstance(occurrence, ElementObject):
            element = occurrence.element
            occurrence.facecolor = "#5EADAB" if element is membrane else colors.get(element.parent, "#8C9198")
            occurrence.show_edges = False

    boundary = [surface.vertex_point(key) for key in surface.vertices_on_boundary()]
    document.scene.add(Polyline(boundary), name="Membrane outline", color="#3E7273", linewidth=1.5)

    viewer = Viewer(
        document,
        config=ViewerConfig(
            window=WindowConfig(width=1280, height=675),
            viewport=ViewportConfig(background=(0.955, 0.969, 0.985), show_grid=False),
            appearance="light",
        ),
    )
    viewer.set_camera_position((4.5, -17, 8.6), (0, 0, 1.3))
    viewer.show()
