# COMPAS Model

![The 184 blocks of a cross vault and the contacts between them.](assets/images/examples/cross_vault.png)

COMPAS Model is a general-purpose model data structure for architecture,
engineering, and construction. It organizes the elements of a design in a
spatial hierarchy, connects them through an interaction graph, and classifies
them in overlapping collections. On top of that structure it finds collisions
and contacts between elements, cuts sections, and shows models in COMPAS
Viewer.

The package provides context-free infrastructure. Domain types, such as beams,
walls, or masonry blocks, belong in downstream packages such as COMPAS Timber
and COMPAS DEM, which build on it.

## Features

<div class="grid cards" markdown>

-   **Elements and hierarchy**

    ---

    Mesh, BRep, and parametric elements, placed through a spatial hierarchy
    of groups.

    [:octicons-arrow-right-24: Concepts](concepts.md#elements)

-   **Interactions and modifiers**

    ---

    Relationships between elements, contacts, and directed modifiers that
    change one element based on another.

    [:octicons-arrow-right-24: Concepts](concepts.md#interactions)

-   **Collisions and contacts**

    ---

    Fast and precise collision queries, and planar contact regions between
    meshes and BReps.

    [:octicons-arrow-right-24: Examples](examples/contact_detection.md)

-   **Sections and clips**

    ---

    Sections through elements and clips that keep one side of a plane, for
    meshes and BReps.

    [:octicons-arrow-right-24: Examples](examples/sectioning.md)

-   **Model viewer**

    ---

    Browse a model by hierarchy, collection, type, and interaction in COMPAS
    Viewer.

    [:octicons-arrow-right-24: Examples](examples/model_viewer.md)

-   **Serialization**

    ---

    Models are COMPAS data: save and load them as JSON with their structure,
    contacts, and materials.

    [:octicons-arrow-right-24: Concepts](concepts.md#serialization)

</div>

## A first model

```python
from compas.geometry import Box
from compas.geometry import Translation
from compas_model.elements import PrimitiveElement
from compas_model.models import Model

model = Model()
base = model.add_element(PrimitiveElement(Box(1, 1, 1), name="Base"))
top = model.add_element(PrimitiveElement(Box(1, 1, 1), transformation=Translation.from_vector([0, 0, 1]), name="Top"))

model.compute_contacts()

print(len(list(model.contact_records())))  # 1
```

## Start here

1. [Install](installation.md) the package and the optional backends you need.
2. Follow the [tutorial](tutorial.md) to build, query, save, and view a model.
3. Read about the [concepts](concepts.md) behind a model.
4. Browse the [examples](examples/index.md), or look up an interface in the
   [API reference](reference/compas_model.models.md).
