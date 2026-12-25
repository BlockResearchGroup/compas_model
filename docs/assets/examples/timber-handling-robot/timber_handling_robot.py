"""Model a robot moving a timber blank between two workstations."""

import sys
from itertools import product
from math import radians

from compas.geometry import Box
from compas.geometry import Cylinder
from compas.geometry import Frame
from compas.geometry import Point
from compas.geometry import Rotation
from compas.geometry import Translation
from compas_model.elements import Group
from compas_model.elements import PrimitiveElement
from compas_model.models import Model

# =============================================================================
# Input
# =============================================================================

shoulder_height = 0.50
upper_length = 0.92
forearm_length = 0.88
tool_offset = 0.18
blank_thickness = 0.08

# =============================================================================
# Robot assembly
# =============================================================================

model = Model(name="Robotic timber handling cell", unit="M")
robot = model.add_group("Robot")
turntable = model.add_element(Group(name="Base rotation"), parent=robot)
shoulder = model.add_element(Group(name="Shoulder"), parent=turntable)
elbow = model.add_element(Group(name="Elbow"), parent=shoulder)
wrist = model.add_element(Group(name="Wrist"), parent=elbow)
tool = model.add_element(Group(name="Tool centre point", transformation=Translation.from_vector([0, 0, -tool_offset])), parent=wrist)

model.add_element(PrimitiveElement(Box(0.52, 0.52, 0.14, frame=Frame([0, 0, 0.07])), name="Base plate"), parent=robot)
arm_shells = []
for parent, name, geometry in (
    (turntable, "Shoulder pedestal", Cylinder(0.21, 0.28, frame=Frame([0, 0, 0.28]))),
    (shoulder, "Upper arm", Box(upper_length, 0.26, 0.22, frame=Frame([upper_length / 2, 0, 0]))),
    (elbow, "Forearm", Box(forearm_length, 0.18, 0.15, frame=Frame([forearm_length / 2, 0, 0]))),
):
    arm_shells.append(model.add_element(PrimitiveElement(geometry, name=name), parent=parent))

# The housings share the local Y axis of the pitch joints.
joint_frame = Frame([0, 0, 0], [1, 0, 0], [0, 0, -1])
for joint, radius, width in ((shoulder, 0.175, 0.34), (elbow, 0.133, 0.30), (wrist, 0.091, 0.22)):
    housing = Cylinder(radius, width, frame=joint_frame)
    model.add_element(PrimitiveElement(housing, name=f"{joint.name} housing"), parent=joint)

model.add_element(PrimitiveElement(Box(0.32, 0.23, 0.05, frame=Frame([0, 0, -0.105])), name="Vacuum head"), parent=wrist)
# Leave 1 mm between the modelled cup faces and the nominal blank surface.
for index, (x, y) in enumerate(product((-0.108, 0.108), (-0.068, 0.068)), start=1):
    cup = Cylinder(0.04, 0.05, frame=Frame([x, y, 0.026]))
    model.add_element(PrimitiveElement(cup, name=f"Suction cup {index}"), parent=tool)
blank_shape = Box(0.53, 0.34, blank_thickness, frame=Frame([0, 0, -blank_thickness / 2]))
blank = model.add_element(PrimitiveElement(blank_shape, name="Timber blank"), parent=tool)

# =============================================================================
# Workstations and targets
# =============================================================================

# Station targets are recorded in cell coordinates to the nearest millimetre.
poses = {
    "Pick": ((-45, 60, -90), Point(0.864, -0.864, 0.677)),
    "Place": ((45, 75, -105), Point(0.707, 0.707, 0.769)),
}
for name, ((yaw, _, _), target) in poses.items():
    top = target.z - blank_thickness
    placement = Translation.from_vector([target.x, target.y, 0]) * Rotation.from_axis_and_angle([0, 0, 1], radians(yaw))
    station = model.add_element(Group(name=f"{name} station", transformation=placement))
    deck = Box(0.64, 0.50, 0.05, frame=Frame([0, 0, top - 0.025]))
    model.add_element(PrimitiveElement(deck, name="Table top"), parent=station)
    leg_height = top - 0.05
    for index, (x, y) in enumerate(product((-0.27, 0.27), (-0.20, 0.20)), start=1):
        leg = Box(0.05, 0.05, leg_height, frame=Frame([x, y, leg_height / 2]))
        model.add_element(PrimitiveElement(leg, name=f"Table leg {index}"), parent=station)


# =============================================================================
# Pose checks
# =============================================================================


def set_pose(yaw: float, lift: float, bend: float) -> None:
    """Set joint angles in degrees, keeping the vacuum head horizontal."""
    turntable.transformation = Rotation.from_axis_and_angle([0, 0, 1], radians(yaw))
    # Translate to the joint in parent coordinates, then pitch about local -Y.
    pitch_axis = [0, -1, 0]
    shoulder.transformation = Translation.from_vector([0, 0, shoulder_height]) * Rotation.from_axis_and_angle(pitch_axis, radians(lift))
    elbow.transformation = Translation.from_vector([upper_length, 0, 0]) * Rotation.from_axis_and_angle(pitch_axis, radians(bend))
    wrist.transformation = Translation.from_vector([forearm_length, 0, 0]) * Rotation.from_axis_and_angle(pitch_axis, radians(-lift - bend))


for name, (joint_angles, target) in poses.items():
    set_pose(*joint_angles)
    error = tool.frame.point.distance_to_point(target)
    print(f"{name} target error: {error * 1000:.2f} mm")
    if error > 0.001:
        raise ValueError(f"{name} pose misses the target by more than 1 mm.")

display_pose = "Place" if "--place" in sys.argv else "Pick"
set_pose(*poses[display_pose][0])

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
            element = occurrence.element
            occurrence.facecolor = "#566C80"
            if element in arm_shells:
                occurrence.facecolor = "#D88336"
            elif element is blank:
                occurrence.facecolor = "#D1AB7E"
            occurrence.show_edges = False

    viewer = Viewer(
        document,
        config=ViewerConfig(
            window=WindowConfig(width=1280, height=700),
            viewport=ViewportConfig(background=(0.955, 0.969, 0.985), show_grid=False),
            appearance="light",
        ),
    )
    camera_position = (3.4, 1.05, 2.15) if display_pose == "Pick" else (3.45, -2.35, 2.45)
    viewer.set_camera_position(camera_position, (0.36, -0.05, 0.60))
    viewer.show()
