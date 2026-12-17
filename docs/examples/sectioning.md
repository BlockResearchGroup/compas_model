# Section and Clip Examples

The sectioning examples compare three operations: a section, which returns only
the cut faces; a clip, which keeps the geometry on one side of a plane and caps
it; and a clip whose cut face contains a hole.

The Z axis of the cutting plane's frame points to the side that is discarded.
Clips keep the side with negative signed distances. The [sectioning and
clipping](../background/sectioning.md) background page describes the methods.

## Meshes

![Mesh sections and clips.](../assets/images/examples/mesh_sections_and_clips.png)

The mesh example checks the reconstructed section polygons, the capped clips,
and that holes are preserved.

<!-- fmt:off -->
??? example "Source: `examples/sectioning/mesh_sections_and_clips.py`"

    ```python
    --8<-- "examples/sectioning/mesh_sections_and_clips.py"
    ```
<!-- fmt:on -->

## BReps

![BRep sections and clips.](../assets/images/examples/brep_sections_and_clips.png)

The BRep example shows polygonal sections, while the clips keep the exact
native geometry. It requires COMPAS OCC.

<!-- fmt:off -->
??? example "Source: `examples/sectioning/brep_sections_and_clips.py`"

    ```python
    --8<-- "examples/sectioning/brep_sections_and_clips.py"
    ```
<!-- fmt:on -->
