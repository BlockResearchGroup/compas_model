# Tutorial

This tutorial builds a small model step by step: a slab on four columns. It
covers adding and placing elements, organizing them, finding the contacts
between them, saving the model, and viewing it. It needs only the core package;
the last step also needs the viewer extra.

```bash
python -m pip install "compas_model[viz]"
```

## Create a model

A model starts empty. Its unit tells applications how to read its coordinates.

```python
from compas_model.models import Model

model = Model(name="Table", unit="M")
```

## Add elements

`PrimitiveElement` stores a COMPAS shape, such as a box, and evaluates it to a
mesh. The geometry of an element is defined in its own local coordinates, here
centred on the origin, and its `transformation` places it.

```python
from compas.geometry import Box
from compas.geometry import Translation
from compas_model.elements import Group
from compas_model.elements import PrimitiveElement

SPAN, HEIGHT, COLUMN, SLAB = 4.0, 3.0, 0.3, 0.25

table = model.add_element(Group(name="Table"))

columns = []
for x, y in [(0, 0), (SPAN, 0), (SPAN, SPAN), (0, SPAN)]:
    column = PrimitiveElement(
        Box(COLUMN, COLUMN, HEIGHT),
        transformation=Translation.from_vector([x, y, HEIGHT / 2]),
        name=f"Column {len(columns)}",
    )
    columns.append(model.add_element(column, parent=table))

slab = PrimitiveElement(
    Box(SPAN + COLUMN, SPAN + COLUMN, SLAB),
    transformation=Translation.from_vector([SPAN / 2, SPAN / 2, HEIGHT + SLAB / 2]),
    name="Slab",
)
model.add_element(slab, parent=table)
```

The columns and the slab are children of the group *Table* in the model's
hierarchy:

```python
print(model.tree)
```

```text
<Tree with 7 nodes>
└── <TreeNode: root>
    └── Group(name=Table)
        ├── PrimitiveElement(name=Column 0)
        ├── PrimitiveElement(name=Column 1)
        ├── PrimitiveElement(name=Column 2)
        ├── PrimitiveElement(name=Column 3)
        └── PrimitiveElement(name=Slab)
```

## Place a group

A group's transformation places everything in it. Moving the table moves the
columns and the slab, while their own transformations stay the same:

```python
table.transformation = Translation.from_vector([10, 0, 0])

print(slab.model_geometry.aabb.frame.point)  # Point(x=12.000, y=2.000, z=3.125)

table.transformation = Translation()
```

## Classify elements

Collections classify elements independently of the hierarchy. An element can be
in any number of collections.

```python
supports = model.add_collection("Supports")
supports.add_elements(columns)

print([element.name for element in supports.elements()])
# ['Column 0', 'Column 1', 'Column 2', 'Column 3']
```

## Find contacts

The columns end exactly at the underside of the slab. `compute_contacts` finds
the planar regions where elements touch, and stores them in the interaction
graph as contact records:

```python
model.compute_contacts()

for record in model.contact_records():
    a = model.element_by_guid(record.element_a)
    b = model.element_by_guid(record.element_b)
    print(a.name, b.name, [round(contact.size, 3) for contact in record.contacts])
```

```text
Column 0 Slab [0.09]
Column 1 Slab [0.09]
Column 2 Slab [0.09]
Column 3 Slab [0.09]
```

Each contact is the 0.3 by 0.3 top face of a column. Elements that touch also
collide, unless touching is excluded:

```python
print(len(list(model.collisions(precision="fast"))))  # 4
```

## Save and load

A model is COMPAS data. Saving it keeps the hierarchy, collections, and
contacts:

```python
from compas.data import json_dump
from compas.data import json_load

json_dump(model, "table.json")
restored = json_load("table.json")

print(len(list(restored.contact_records())))  # 4
```

## View the model

`ModelViewer` opens the model in COMPAS Viewer, with panels for its hierarchy,
collections, element types, and interactions:

```python
from compas_model.viewer import ModelViewer

ModelViewer(model).show_viewer()
```

![The frame example in the model viewer.](assets/images/examples/building_window.png)

The [concepts](concepts.md) page explains each part of a model in more detail,
and the [examples](examples/index.md) show more of what it can do.
