# Position a robot for timber handling

Lay out a fabrication cell where a robot transfers a timber blank from a
pickup table to a second workstation. Check the gripper position for two
prescribed sets of joint angles.

![An orange robot arm with a vacuum gripper on a timber blank at the pickup table, beside an empty placement table in COMPAS Desktop](../assets/examples/timber-handling-robot/timber-handling-robot.png)

Download the [script](../assets/examples/timber-handling-robot/timber_handling_robot.py),
install the [Desktop extra](../installation.md#desktop-viewer), and run
`python timber_handling_robot.py`. Add `--place` to view the placement pose
or `--no-viewer` to check both target positions headlessly.

## Script

<!-- fmt:off -->
```python
--8<-- "docs/assets/examples/timber-handling-robot/timber_handling_robot.py"
```
<!-- fmt:on -->

Each joint is a group with a transformation relative to its parent. Changing
the shoulder angle therefore moves the elbow, wrist, gripper, and timber
blank together. The wrist compensates for the shoulder and elbow angles to
keep the blank horizontal. The script compares the tool centre point with
each station target using a tolerance of 1 mm.
