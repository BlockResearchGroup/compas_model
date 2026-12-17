# Model Basics

These examples show the core structure of a model: elements placed through a
spatial hierarchy, collections that classify them, and modifiers that change
the geometry of one element based on another. The [concepts](../concepts.md)
page explains the ideas behind them.

## Spatial hierarchy

![A three-storey frame with columns and slabs.](../assets/images/examples/building.png)

Each storey of this frame is a `Group`. Its columns and slab are
`PrimitiveElement` boxes placed relative to the storey, so placing a storey
places everything on it. Two collections, *Columns* and *Slabs*, classify the
same elements independently of the hierarchy. The script checks that moving a
storey moves its elements, and prints the hierarchy:

```text
<Tree with 19 nodes>
└── <TreeNode: root>
    ├── Group(name=Storey 0)
    │   ├── PrimitiveElement(name=Column 0.0)
    │   ├── ...
    │   └── PrimitiveElement(name=Slab 0)
    ├── Group(name=Storey 1)
    │   └── ...
    └── Group(name=Storey 2)
        └── ...
```

```bash
python examples/basics/building.py
```

<!-- fmt:off -->
??? example "Source: `examples/basics/building.py`"

    ```python
    --8<-- "examples/basics/building.py"
    ```
<!-- fmt:on -->

## Modifiers

![A wall with three window openings.](../assets/images/examples/wall_openings.png)

The wall and its three openings are separate `BrepElement`s. Each opening is
the source of a `BrepDifferenceModifier` that targets the wall. The wall keeps
its original definition: its model geometry is still the full wall, and only
its final geometry has the openings. Moving or removing an opening updates the
wall.

```bash
python examples/basics/wall_openings.py
```

This example requires COMPAS OCC.

<!-- fmt:off -->
??? example "Source: `examples/basics/wall_openings.py`"

    ```python
    --8<-- "examples/basics/wall_openings.py"
    ```
<!-- fmt:on -->
