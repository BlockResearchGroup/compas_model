# Concepts

A COMPAS Model describes a design as **elements** organized in two
complementary structures: a **spatial hierarchy** that says where elements are
and what they belong to, and an **interaction graph** that says how elements
relate to each other. **Collections** add classifications that cut across both.
This page introduces each concept with a short example. The examples build on
each other, so they can be run in order.

![A three-storey frame in the model viewer, with its storeys in the hierarchy tree.](assets/images/examples/building_window.png)

## Model

`Model` owns the elements and keeps the hierarchy, the interaction graph, the
collections, and the materials consistent with each other. It also has a length
unit, metres (`"M"`) or millimetres (`"MM"`), that tells applications and
viewers how to interpret its coordinates.

```python
from compas_model.models import Model

model = Model(name="Frame", unit="M")
```

## Elements

An element is a geometric object with an identity, a name, an optional
material, and a placement. COMPAS Model provides context-free element types
that differ only in how their geometry is represented:

| Element | Geometry | Use it for |
| --- | --- | --- |
| `MeshElement` | a COMPAS `Mesh` | polygonal geometry, such as blocks or scanned parts |
| `BrepElement` | a COMPAS `Brep` | exact solids, booleans, and sections; requires a BRep backend such as COMPAS OCC |
| `PrimitiveElement` | a COMPAS shape, such as a `Box` or `Cylinder` | parametric parts; evaluated to a mesh |
| `Group` | none | organizing other elements in the hierarchy |

Domain-specific elements, such as beams, plates, or masonry blocks, belong in
downstream packages such as COMPAS Timber and COMPAS DEM. They subclass
`Element` and implement `compute_base_geometry`.

```python
from compas.geometry import Box
from compas.geometry import Translation
from compas_model.elements import Group
from compas_model.elements import PrimitiveElement

storey = model.add_element(Group(name="Storey 0"))
column = PrimitiveElement(
    Box(0.3, 0.3, 3.0),
    transformation=Translation.from_vector([0, 0, 1.5]),
    name="Column",
)
slab = PrimitiveElement(
    Box(6.3, 6.3, 0.25),
    transformation=Translation.from_vector([3.0, 3.0, 3.125]),
    name="Slab",
)
model.add_element(column, parent=storey)
model.add_element(slab, parent=storey)
```

## Hierarchy and placement

Every element appears exactly once in the model's hierarchy, a COMPAS `Tree`
available as `model.tree`. An element's geometry is defined in its own local
coordinates. Its `transformation` places it relative to its parent, so the
position of an element in the model is the product of its own transformation,
those of its ancestors, and the model's transformation. Moving a group moves
everything in it.

```python
storey.transformation = Translation.from_vector([0, 0, 3.25])

print(slab.local_geometry.aabb.frame.point)  # Point(x=0.000, y=0.000, z=0.000)
print(slab.model_geometry.aabb.frame.point)  # Point(x=3.000, y=3.000, z=6.375)
```

Use `Model.reparent_element` to move an element to another parent, and
`Model.remove_element` to remove a leaf of the hierarchy.

## Geometry stages

The geometry of an element is evaluated in four stages. Each one is cached, and
a change invalidates only the stages that depend on it: moving an element
recomputes neither its base nor its local geometry.

| Stage | Property | Contents |
| --- | --- | --- |
| Base | `base_geometry` | the geometry generated from the element definition, in local coordinates |
| Local | `local_geometry` | the base geometry with the element's features applied |
| Model | `model_geometry` | the local geometry placed in model coordinates |
| Final | `final_geometry` | the model geometry after the modifiers that target the element |

Collision queries and visualization use the final geometry by default. Use
`Element.geometry_at` to select a stage by name.

## Interactions

The interaction graph, a COMPAS `Graph` available as `model.graph`, records
relationships between pairs of elements. The model owns each relationship as a
record with a stable identity:

- An `InteractionRecord`, from `Model.add_interaction`, records that two
  elements are related.
- A `ContactRecord` holds the planar contact regions between two elements.
  `Model.compute_contacts` finds them geometrically.
- A `ModifierRecord` holds a directed operation from a source element to a
  target element, such as cutting an opening. `Model.add_modifier` adds it.

```python
model.add_interaction(column, slab)

print(model.has_interaction(column, slab))  # True
```

Modifiers change only the final geometry of their target. The
[wall openings example](examples/basics.md#modifiers) cuts windows into a wall
with `BrepDifferenceModifier`.

## Collections

Collections are named, overlapping sets of elements. Unlike the hierarchy, an
element can belong to any number of collections, which makes them suitable for
classifications such as construction phases, review sets, or element types.

```python
structure = model.add_collection("Structure")
structure.add_elements([column, slab])

print([element.name for element in structure.elements()])  # ['Column', 'Slab']
print([collection.name for collection in model.collections_for_element(slab)])  # ['Structure']
```

## Materials

Materials are added to the model once and then assigned to elements. `Concrete`,
`Steel`, and `Timber` provide common properties.

```python
from compas_model.materials import Concrete

concrete = Concrete.from_strength_class("C30")
model.add_material(concrete)
model.assign_material(concrete, elements=[column, slab])

print(slab.material)  # Concrete(name="Concrete")
```

## Collisions and contacts

`Model.collisions` finds colliding pairs of elements. Its `"fast"` precision
compares bounding boxes, and its `"precise"` precision compares the actual
geometry, which needs Coal for meshes or COMPAS OCC for BReps.
`Model.compute_contacts` finds the planar regions where elements touch and
stores them in the interaction graph.

```python
print([(a.name, b.name) for a, b in model.collisions(precision="fast")])  # [('Column', 'Slab')]
```

The [collision](background/collision_detection.md) and
[contact](background/contact_detection.md) background pages describe the
methods and their tolerances.

## Serialization

A model is COMPAS data, so it can be written to and read from JSON with the
COMPAS data API. The hierarchy, interactions, collections, materials, and units
are preserved.

```python
from compas.data import json_dumps
from compas.data import json_loads

restored = json_loads(json_dumps(model))

print(len(list(restored.elements())))  # 3
```

Models with BRep elements need to declare the units of the BReps when writing
them, and the backend that rebuilds them when reading. COMPAS OCC writes
millimetres:

```python
from compas.geometry import brep_json_context

with brep_json_context(units="mm"):
    data = json_dumps(model)

with brep_json_context(backend="occ"):
    restored = json_loads(data)
```

### Protocol Buffers

compas_model owns the [Protocol Buffers](https://protobuf.dev) schema of its
types, in `compas_model/proto/model.proto`. It defines messages for models,
collections, elements, features, materials, interaction records, contacts,
planar regions, and modifiers, on top of the core messages of
[compas_pb](https://compas.dev/compas_pb). Each message mirrors the COMPAS data
of its class.

compas_pb is not a dependency of compas_model. When compas_pb is installed, it
discovers the compas_model serializers through the `compas_pb.plugins` entry
point, and models travel as binary messages:

```python
from compas_pb import pb_dump_bts
from compas_pb import pb_load_bts

restored = pb_load_bts(pb_dump_bts(model))
```

A subclass with no message of its own is written with the message of its
nearest registered base class, and is read back as that base class.
Downstream packages that subclass elements or materials register their own
messages to keep their types.

The Python bindings in `compas_model/proto` are generated with
`invoke generate-proto-classes`, using the `protoc` that compas_pb provides.
Regenerate them after changing the schema; CI fails when they are out of date.
Each release also publishes the schema, `compas_model-proto.zip`, and its
bindings for C++, C#, Java, Objective-C, PHP, Ruby and TypeScript as
assets of the GitHub release.