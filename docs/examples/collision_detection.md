# Collision Detection Examples

These examples compute collisions first and then show the result; the viewer
does not take part in the detection. The [collision detection](../background/collision_detection.md)
background page describes the methods.

## Overlapping meshes

![Two overlapping boxes.](../assets/images/examples/mesh_overlap.png)

Two overlapping boxes collide in both the fast check, which compares bounding
boxes, and the precise check, which compares the mesh surfaces.

<!-- fmt:off -->
??? example "Source: `examples/collision_detection/mesh_overlap.py`"

    ```python
    --8<-- "examples/collision_detection/mesh_overlap.py"
    ```
<!-- fmt:on -->

## Broad and precise collisions in a model

![Elements colliding broadly, precisely, or not at all.](../assets/images/examples/model_broad_vs_precise.png)

A comparison in a model. The amber boxes collide only in the conservative fast
check: one is inside the other, so their bounding boxes overlap but their
surfaces don't meet. The green boxes overlap or touch, so they also collide in
the precise check. The grey box collides with nothing.

<!-- fmt:off -->
??? example "Source: `examples/collision_detection/model_broad_vs_precise.py`"

    ```python
    --8<-- "examples/collision_detection/model_broad_vs_precise.py"
    ```
<!-- fmt:on -->

## BRep boundary cases

![Penetrating, touching, and separated BReps.](../assets/images/examples/brep_boundary_cases.png)

Native BReps that penetrate, touch at a face, or are separated. BReps that
touch collide by default, but not when `include_touching=False`, which detects
only penetration.

<!-- fmt:off -->
??? example "Source: `examples/collision_detection/brep_boundary_cases.py`"

    ```python
    --8<-- "examples/collision_detection/brep_boundary_cases.py"
    ```
<!-- fmt:on -->

Precise mesh checks require Coal, and the BRep checks require COMPAS OCC.
