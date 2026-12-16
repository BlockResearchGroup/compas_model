# Contact Detection Examples

The contact examples show the source geometry transparently and the computed
planar contact regions in opaque red. The [contact detection](../background/contact_detection.md)
background page describes the method.

These examples compute planar interfaces. Contact along an edge or at a
vertex, penetration, and curved intersections do not necessarily produce a
contact region.

## Boundary and tolerance cases

![Exact face contact, a gap within tolerance, and a gap outside it.](../assets/images/examples/model_boundary_cases.png)

Exact face contact, a gap accepted by the tolerance, and a gap outside it, each
in its own model.

<!-- fmt:off -->
??? example "Source: `examples/contact_detection/model_boundary_cases.py`"

    ```python
    --8<-- "examples/contact_detection/model_boundary_cases.py"
    ```
<!-- fmt:on -->

## Disconnected regions

![Two contact regions between one pair of meshes.](../assets/images/examples/disconnected_regions.png)

A U-shaped mesh crossed by a bar touches it in two separate regions. Each region
becomes its own contact.

<!-- fmt:off -->
??? example "Source: `examples/contact_detection/disconnected_regions.py`"

    ```python
    --8<-- "examples/contact_detection/disconnected_regions.py"
    ```
<!-- fmt:on -->

## BRep interface with a hole

![A BRep contact interface with a hole.](../assets/images/examples/brep_hole.png)

The contact between two native BReps keeps the hole in their interface. This
example requires COMPAS OCC.

<!-- fmt:off -->
??? example "Source: `examples/contact_detection/brep_hole.py`"

    ```python
    --8<-- "examples/contact_detection/brep_hole.py"
    ```
<!-- fmt:on -->

## Cross vault

![The contacts between the 184 blocks of a cross vault.](../assets/images/examples/cross_vault.png)

All contacts between the 184 blocks of a cross vault. The blocks keep their
polygonal faces: faces that are not planar are skipped rather than
triangulated.

<!-- fmt:off -->
??? example "Source: `examples/contact_detection/cross_vault.py`"

    ```python
    --8<-- "examples/contact_detection/cross_vault.py"
    ```
<!-- fmt:on -->
