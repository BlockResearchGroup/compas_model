# Examples

The examples are executable scripts in the [`examples`](https://github.com/blockresearchgroup/compas_model/tree/main/examples)
folder of the repository. Each one checks its own results before it shows them,
so they double as tests.

<div class="grid cards" markdown>

-   [![A three-storey frame](../assets/images/examples/building.png)](basics.md#spatial-hierarchy)

    **[Spatial hierarchy](basics.md#spatial-hierarchy)**: storeys, columns, and slabs placed through a hierarchy, with collections.

-   [![A wall with three openings](../assets/images/examples/wall_openings.png)](basics.md#modifiers)

    **[Modifiers](basics.md#modifiers)**: window openings cut into a wall by directed BRep modifiers.

-   [![Broad and precise collisions](../assets/images/examples/model_broad_vs_precise.png)](collision_detection.md)

    **[Collision detection](collision_detection.md)**: conservative and precise collisions between meshes and BReps.

-   [![Contacts in a cross vault](../assets/images/examples/cross_vault.png)](contact_detection.md)

    **[Contact detection](contact_detection.md)**: planar contact regions, from simple cases to a 184-block cross vault.

-   [![Mesh sections and clips](../assets/images/examples/mesh_sections_and_clips.png)](sectioning.md)

    **[Sections and clips](sectioning.md)**: sections through elements and clips that keep one side.

-   [![The model viewer](../assets/images/examples/model_viewer_window.png)](model_viewer.md)

    **[Model viewer](model_viewer.md)**: hierarchy, collections, types, and contacts in COMPAS Viewer.

</div>

## Running the examples

Run the scripts from the repository root, so that their shared helpers and data
files are found:

```bash
python examples/basics/building.py
```

Every example accepts two options:

- `--no-viewer` runs the checks without opening a window, for example in CI.
- `--image PATH` renders the scene to an image file instead of opening a
  window. The images on these pages are made this way.

Opening the scenes requires the viewer extra, `compas_model[viz]`. Precise mesh
collisions require Coal, and BRep examples require COMPAS OCC, as described in
the [installation guide](../installation.md).
