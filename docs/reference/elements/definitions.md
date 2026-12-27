# Element definitions and instances

A Model stores each definition under its GUID. Every instance is an Element
with its own GUID, hierarchy parent, transformation, features, and material.
The stored instance references its definition by GUID. Contacts, collections,
and modifiers refer to the placed elements.

Use the Model's `add_definition`, `add_instance`, and `update_definition`
methods. Updating a definition keeps its GUID and refreshes the geometry of
its instances and their modifier dependants. Use the returned definition or
`model.definition_by_guid(guid)` to read the updated parameters.
Compute contacts again after editing geometry that contributed to them.

Use `definition.attribute_schema` to declare the attributes expected on each
instance. The definition serializes its schema alongside its geometry
parameters. For a custom definition, implement `parameters` to return the
keyword arguments used to reconstruct its geometry.

## Geometry representations

Choose a representation when constructing a beam or plate definition.

| Representation | Beam | Plate |
|---|---|---|
| `"mesh"` (default) | Solid's boundary as a Mesh | Solid's boundary as a Mesh |
| `"brep"` | Solid BRep | Solid BRep |
| `"shape"` | Analytic COMPAS `Box` | Analytic COMPAS `Box` |
| `"primitive"` | `Line` along the beam axis | Rectangular `Polygon` at mid-thickness |

```python
from compas_model.definitions import BeamDefinition, PlateDefinition
from compas_model.models import Model

model = Model()
axis = model.add_instance(model.add_definition(BeamDefinition(4, 0.2, 0.4, representation="primitive")))
slab = model.add_instance(model.add_definition(PlateDefinition(4, 3, 0.2, representation="shape")))
print(axis.final_geometry.length, slab.final_geometry.volume)
```

The instance's `final_geometry` retains the chosen COMPAS type. Desktop draws
the placed geometry. Shape placements support rotation and translation.
Fast collision checks involving a primitive or shape use its bounds.
Choose a Mesh or BRep representation for precise
collision, contact detection, sectioning, clipping, and geometry features or
modifiers.

::: compas_model.definitions.ElementDefinition

::: compas_model.definitions.BeamDefinition

::: compas_model.definitions.PlateDefinition

::: compas_model.elements.ElementInstance
