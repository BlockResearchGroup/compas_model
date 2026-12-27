# Tutorial

Build a model of two blocks that share a face. Query their geometry in Python,
then view the model and its contact in COMPAS Desktop. Start with the
[standard installation](installation.md#standard-installation) and run the
examples in order.

## Create a model

```python
from compas.geometry import Box
from compas.geometry import Translation
from compas_model.elements import Group
from compas_model.elements import PrimitiveElement
from compas_model.models import Model

model = Model(name="Two blocks", unit="M")
assembly = model.add_element(Group(name="Assembly"))
left = PrimitiveElement(Box(1, 1, 1), name="Left")
right = PrimitiveElement(
    Box(1, 1, 1),
    transformation=Translation.from_vector([1, 0, 0]),
    name="Right",
)

model.add_element(left, parent=assembly)
model.add_element(right)
```

`PrimitiveElement` stores a COMPAS shape and evaluates it to a mesh. The
element's placement, its ancestors' placements, and the model transformation
determine its position in model coordinates. Here each block is a one-metre cube
and shifting the right block by one metre brings the two faces together.

![Two unit blocks in COMPAS Desktop, with the left block in blue and the right block in teal](assets/images/tutorial/two-blocks.png)

## Add structure and classifications

The hierarchy expresses spatial ownership. Collections are independent,
overlapping classifications.

```python
review = model.add_collection("Review set")
review.add_elements([left, right])
```

Record an authored relationship between the blocks.

```python
model.add_interaction(left, right)
```

This creates an `InteractionRecord`. Its graph edge can also reference
computed contacts or directed modifiers between the same elements.

## Assign a material

Register a material once and assign it to the elements that use it.

```python
from compas_model.materials import Concrete

concrete = Concrete.from_strength_class("C30")
model.add_material(concrete)
model.assign_material(concrete, elements=[left, right])
```

## Inspect the model

Look up an element by name or GUID, inspect its placed bounds, and query the
model's bounding volume hierarchy for nearby elements.

```python
print([element.name for element in model.elements()])  # ['Assembly', 'Left', 'Right']
print([element.name for element in review.elements()])  # ['Left', 'Right']
print(model.find_element_with_name("Right") is right)  # True
print(model.element_by_guid(str(left.guid)).name)  # Left
print(left.aabb.xsize)  # 1.0 m
print([element.name for element in model.bvh.nearby_elements(left, tolerance=0.01)])  # ['Right']
```

The proximity query expands the left block's bounds by 0.01 m in every
direction. It returns candidates based on their bounds. Use a geometry-level
query when you need to verify the candidate pair.

## Place multiple instances of one definition

In a separate workshop model, store a definition once when several elements
use the same dimensions. Instances have their own names, GUIDs, and placements.

```python
from compas.geometry import Translation
from compas_model.definitions import BeamDefinition, PlateDefinition
from compas_model.models import Model

workshop = Model(name="Workshop", unit="M")
beam = workshop.add_definition(BeamDefinition(length=4, width=0.2, height=0.4, name="B1"))
workshop.add_instance(beam, name="Left beam")
workshop.add_instance(beam, name="Right beam", transformation=Translation.from_vector([0, 2, 0]))

plate = workshop.add_definition(PlateDefinition(length=2, width=1, thickness=0.1))
workshop.add_instance(plate, name="Deck", transformation=Translation.from_vector([2, 1, 0.2]))

workshop.update_definition(beam.guid, length=5)
```

Both beams now use the new length. Add a feature or modifier to a specific
instance to change its evaluated geometry. Definitions use the model's length
unit and generate meshes by default. Choose `representation="brep"` for
native BRep geometry through the COMPAS geometry backend. See
[element definitions and instances](reference/elements/definitions.md).

## Add and validate element attributes

Store part marks, fabrication status, and other authored JSON values on
individual elements. Give a definition a JSON Schema when all of its
instances should follow the same rules.

```python
fabrication = Model()
schema = {
    "type": "object",
    "properties": {
        "part_mark": {"type": "string"},
        "status": {"enum": ["planned", "cut"]},
    },
    "required": ["part_mark"],
}
panel_type = fabrication.add_definition(PlateDefinition(2, 1, 0.10, attribute_schema=schema))
panel = fabrication.add_instance(panel_type, attributes={"part_mark": "P-01", "status": "planned"})
panel.update_attributes({"status": "cut"})
print(fabrication.validate_attributes())  # []
```

`element.attributes` returns a copy. Assign a mapping to replace the attributes,
or call `update_attributes` to update individual fields. Assign a new schema to
`panel_type.attribute_schema` or set it to `None` to remove it. The schema
follows the definition when you save or copy it.
Attribute and schema edits preserve evaluated geometry and computed contacts.
Validation is explicit, so you can inspect an imported model before fixing
its data. Each issue reports the element GUID and the path within its
attributes.

## Place elements on a grid

Use COMPAS Grid to place elements in a labelled layout. A `UVWGrid` has three
independently spaced coordinate directions. Use a `UVGrid` for a layout with
two directions. A node uses the local grid orientation. By default, a span
starts at its first node and points toward its second, and a face is centered
between its two ordered sides.

```python
from compas_grid import UVWGrid

building = Model()
grid = building.add_grid(
    UVWGrid.from_spacing(
        ("A", "B"),
        ("1", "2"),
        ("Ground", "Upper"),
        u_spacing=4.5,
        v_spacing=3.0,
        w_spacing=3.2,
    )
)
column_type = building.add_definition(BeamDefinition(3.2, 0.3, 0.3))
column = building.add_instance(
    column_type,
    placement=grid.span(("B", "1", "Ground"), ("B", "1", "Upper")),
)

building.move_grid_mark(grid.guid, "u", "B", 5.0)
print(column.frame.point.x)  # 5.0
```

The grid frame is relative to the element's parent. An optional
`transformation` on a grid-placed element acts in the resolved placement
frame. The model stores the grid and the reference by GUID, so moving a mark
preserves element identities and authored interactions. Computed contacts are
invalidated for elements whose placement changes. A placement is rigid.
Update a shared definition separately if a grid edit should resize its
elements. See [grid placements](reference/models/grid_placements.md) and the
[small building example](examples/small_building.md).

## Check collisions

Return to the two-block model. `model.collisions()` checks axis-aligned bounds
by default. A reported pair is a collision candidate because the geometry
inside overlapping bounds can still be disjoint. Touching bounds count by default.

```python
for a, b in model.collisions():
    print(*sorted((a.name, b.name)))  # Left Right

print(left.is_collision(right, include_touching=False))  # False
```

With the [optional Coal backend](installation.md#precise-mesh-collision)
installed, run a precise mesh-surface check. The two surfaces share a face,
so the precise check also returns `True`.

```python
print(left.is_collision(right, precision="precise"))  # True
```

For pairs of BReps, precise checks use the native geometry backend. See the
[collision guide](background/collision_detection.md) for tolerances,
touching rules, and the geometry stages available to the queries.

## Compute planar contacts

Contact detection finds shared areas between opposing planar faces. An edge
or point can count as a collision while contributing no contact area.

```python
model.compute_contacts(tolerance=1e-6, minimum_area=0.01)

for record in model.contact_records_between(left, right):
    for contact in record.contacts:
        print(record.geometry_stage, f"{contact.region.area:.1f} m²")  # final 1.0 m²
```

The model stores the results as contact records. Each contact exposes a COMPAS
`PlanarRegion`, including its boundary and any holes. For this model,
`tolerance` is in metres and `minimum_area` is in square metres. See the
[contact guide](background/contact_detection.md).

## Compare geometry stages

Elements expose four geometry properties. Evaluation starts with
`basegeometry`, applies features to produce `localgeometry`, and places the
result in model coordinates as `modelgeometry`. Applying interaction modifiers
produces `finalgeometry`.

Collision and contact queries accept two stages in model coordinates.

| `geometry_stage` | Geometry used for the query |
|---|---|
| `"model"` | Local features and placement, before interaction modifiers. |
| `"final"` (default) | Fully evaluated geometry, including all interaction modifiers. |

Use `find_contacts()` to keep independent results for both stages. Each
result carries its stage tag. The original model keeps its stored contacts
throughout these queries.

```python
(before_modifiers,) = model.find_contacts(geometry_stage="model")
(after_modifiers,) = model.find_contacts(geometry_stage="final")
print(before_modifiers.geometry_stage, after_modifiers.geometry_stage)  # model final
```

The blocks share the same face at both stages. Pass `geometry_stage` to
`model.collisions()` to check collisions at either stage, or to
`model.compute_contacts()` to replace the stored computed contacts with
results from that stage.

## See when contacts expire

Round-trip the two-block model through COMPAS JSON to see that saved computed
contacts keep their stage. Then move the right block away from the contact
face in the restored model.

```python
from compas.data import json_dumps, json_loads

edited = json_loads(json_dumps(model))
a = edited.element_by_guid(str(left.guid))
b = edited.element_by_guid(str(right.guid))

(saved_contact,) = edited.contact_records_between(a, b)
print(saved_contact.geometry_stage)  # final

b.transform(Translation.from_vector([2, 0, 0]))
print(edited.contact_records_between(a, b))  # []
print(edited.has_interaction(a, b))  # True
```

A placement or source geometry edit clears affected computed contacts at
either stage. The authored link still connects the blocks in the interaction
graph. An edge disappears once its last record is removed. Run
`compute_contacts()` again to find contacts in the edited geometry.

A modifier edit only clears affected `"final"` contacts. To see the difference,
add a modifier that shifts the right block's final geometry away from the
joint. Use a fresh copy for each stage.

```python
from compas_model.modifiers import Modifier


class OffsetTarget(Modifier):
    def apply(self, source, target_geometry):
        return target_geometry.transformed(Translation.from_vector([2, 0, 0]))


for stage in ("model", "final"):
    edited = model.copy()
    a = edited.element_by_guid(str(left.guid))
    b = edited.element_by_guid(str(right.guid))
    edited.compute_contacts(geometry_stage=stage)
    edited.add_modifier(a, b, OffsetTarget())

    remaining = edited.contact_records_between(a, b)
    print(stage, len(remaining))
```

The loop prints `model 1` and `final 0`. The joint still exists before the
modifier is applied, so the pre-modifier record is still valid. Contacts
between unaffected pairs keep their records.

Use `set_contacts(a, b, contacts)` to replace the pair's stored contacts with
supplied geometry. Supplied records have `geometry_stage=None`. Older records
without a stage load with the same value. These records are kept when geometry
changes or computed contacts are refreshed. To remove the pair's stored
contacts explicitly, pass an empty list to `set_contacts()`. See
[interaction records](reference/interactions/record.md).

## Section and clip without a viewer

Cut the elements in the review collection at `z = 0`. Use the source GUID on
each section result to look up its element. Both blocks have a square section
of one square metre.

```python
from compas.geometry import Frame

cutting_frame = Frame.worldXY()
section = model.section(cutting_frame, elements=review.elements())

for result in section.elements:
    source = model.element_by_guid(result.source_guid)
    area = sum(region.area for region in result.regions)
    print(source.name, result.classification, f"{area:.1f} m²")
```

Use the same frame to keep the parts of the blocks behind the plane. The frame's
Z axis points toward the discarded side, so the clip keeps the lower halves.
The cut faces are capped by default because the source meshes are closed.

```python
clip = model.clip(cutting_frame, elements=review.elements())
print([geometry.aabb.zsize for geometry in clip.geometry])  # [0.5, 0.5] m
```

Both operations return independent results. A clip also provides its section
through `clip.section`. See the [sectioning guide](background/sectioning.md)
for details on working with individual geometries.

<div class="grid" markdown>

<figure markdown="span">
![Two square section regions at mid-height inside the original block outlines](assets/images/tutorial/section.png)
<figcaption>Section at z = 0.</figcaption>
</figure>

<figure markdown="span">
![The capped lower halves of the blocks inside the original block outlines](assets/images/tutorial/clip.png)
<figcaption>Geometry retained below z = 0.</figcaption>
</figure>

</div>

## Save and reload a model

Write the model to COMPAS JSON to carry its authored data and stored
interaction records between sessions.

```python
from compas.data import json_dump, json_load

json_dump(model, "two-blocks.json")
reloaded = json_load("two-blocks.json")
print(reloaded.element_by_guid(str(left.guid)).name)  # Left
```

## Visualise in COMPAS Desktop

Install the [Desktop extra](installation.md#desktop-viewer) and open the
two-block model in the standard Viewer.

```python
from compas_desktop import Viewer
from compas_model.desktop import model_document

viewer = Viewer(model_document(model))
viewer.show()
```

Expand **Two blocks** in the **Scene** tree. Turn on **Contacts** and hide
**Elements** to inspect the shared face. Select the face in the viewport or in
the tree. Save the document as `.compasscene` to keep the model and scene
together. See [models in Desktop](background/viewer.md) for
opening an existing Model JSON file.

![The red planar contact between the wireframe outlines of the two blocks](assets/images/tutorial/contact.png)

The outlines in this view show where the contact lies between the blocks.
Use the [image-generation script](assets/images/tutorial/generate_images.py)
to regenerate the figures in COMPAS Desktop.
