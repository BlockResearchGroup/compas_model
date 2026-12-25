# Contact detection audit

This page records the behavior and limitations of the contact-interface code as
of October 2026. Resolved audit items are documented alongside the remaining
limitations so the implementation can be checked independently.

## Scope

Contact detection currently finds **planar face-to-face interface regions**. It
is distinct from collision detection:

- collision detection answers whether two representations overlap, touch, or
  lie within a distance tolerance;
- contact detection attempts to construct one or more oriented planar regions
  suitable for downstream equilibrium calculations;
- solid penetration, containment, edge contact, and vertex contact do not by
  themselves define a planar contact interface.

Mesh and BRep inputs follow separate paths and are never mixed.

## Current mesh methodology

`mesh_mesh_contacts` compares every face of the first mesh with every face of
the second mesh. Faces whose normals are not opposite are discarded. Each
remaining pair is fitted to a shared plane, projected to that plane, and
intersected as `PlanarRegion` geometry using Shapely. Every connected result
becomes a separate `Contact`, holes are preserved, and regions smaller than
`minimum_area` are discarded.

This is an exhaustive quadratic face-pair search. It does not yet use Coal's
triangle hierarchy or the model BVH. It is intended for polygonal planar
interfaces, not arbitrary curved or penetrating mesh surfaces.

Mesh faces are used as stored and are not triangulated by contact detection.
If a polygon's vertices deviate from its best-fit plane by more than the
absolute tolerance, that face pair produces no contact rather than aborting
the complete search. This is particularly relevant to rounded or
low-precision OBJ data: preserving nonplanar quads can produce fewer contacts
than triangulating those quads into independently planar faces.

## Current BRep methodology

`brep_brep_contacts` first calls the public `Brep.overlap` method. COMPAS OCCT
meshes both shapes and uses
`BRepExtrema_ShapeProximity` to obtain candidate faces. Candidate face sets are
then cross-compared, filtered by opposite polygon normals, converted to
`PlanarRegion` geometry with their face holes, and intersected with Shapely.

`Contact.brep` uses `Brep.from_polygon(..., holes=...)` to construct a planar
face with interior loops through the registered COMPAS geometry backend.

Therefore, “precise BRep contact interface” currently means a planar polygon
intersection computed from selected BRep face boundaries. Candidate selection
is tessellation-based and controlled by `deflection`; it is not an exact OCC
face-face Boolean operation.

## Verified baseline

Automated tests verify mesh and OCC BRep box interfaces in all axis directions,
partial face overlaps, corner-offset overlaps, and rejection of edge-only
contact. The BRep tests had previously been disabled and are now active.

## Audit findings

### Geometry-result model

The previous single-polygon assumption has been removed. `Polygon`,
`MultiPolygon`, and polygonal `GeometryCollection` intersections now produce a
list of connected Core planar regions. `Contact` stores its oriented frame
separately. Its size is the net area, and the derived mesh and BRep both
preserve holes.

### Candidate generation

`Model.find_contacts` uses `ElementBVH.nearby_elements`. For each element,
the query expands its axis-aligned bounding box by the requested absolute
`tolerance` in all six directions and traverses the cached model BVH. This is a
conservative broad phase: it may return false positives, especially when BVH
leaves contain multiple elements, but it cannot reject two geometries whose
Euclidean separation is at most the tolerance. Every unordered pair is
evaluated once, in model insertion order, which makes contact orientation
deterministic. Mixed Mesh/BRep pairs are skipped rather than dispatched to an
unsupported algorithm.

The spatial search and face comparisons use the same geometry stage.
`geometry_stage="model"` uses placed, feature-evaluated geometry before
interaction modifiers. `geometry_stage="final"` includes those modifiers
and is the default. Both stages use model coordinates.

The expansion is absolute and independent of element size. In particular,
small elements separated by a valid tolerance are no longer missed by the old
relative 20% search box. A negative tolerance is rejected before the BVH is
queried.

The mesh function performs all face-pair comparisons. The BRep function uses
backend proximity candidates, but loses face-pair correspondence and
cross-compares the two returned face sets.

### Tolerances and validation

One `tolerance` currently controls broad-phase proximity, face coplanarity, and
projection deviation. These are different numerical decisions and may become
explicit parameters in a future tolerance policy. Angular opposition uses a
fixed relative dot-product tolerance. Negative tolerances and minimum areas are
rejected; backend failures are not normalized into a common exception type.

### Model and interaction-graph updates

`find_contacts()` returns contact snapshots without adding or removing
interaction records. This lets callers compare stages or tolerances in the
same model. `compute_contacts()` stores the results of the same search.

Model recomputation is transactional with respect to geometry computation. All
candidate contacts are calculated before the interaction graph is changed. If
one calculation raises, no graph contacts or edges are changed. Successful
recomputation replaces the previous computed contacts with records tagged
with the selected geometry stage. Records supplied through `set_contacts()`
and older saved records without a stage are kept as supplied data.

A change to an element's placement or source geometry invalidates its computed
contacts at both stages. A modifier change invalidates only its affected
`"final"` contacts, including those on dependent modifier targets. Unaffected
pairs keep their contact records.

The model owns contact records and graph edges store only their stable GUID
references. Explicit relationships and modifiers are independent records, so
removing a stale contact removes the graph edge only when no other record still
connects that element pair. Contact-region GUIDs provide stable identity to the
viewer; list position is display order only.

## Recommended implementation order

1. Extend coverage for curved, invalid, and duplicate interfaces and verify
   deterministic orientation.
2. Investigate retaining BRep face-pair correspondence from the OCC proximity
   query instead of cross-comparing candidate face sets.
3. Separate broad-phase, coplanarity, and projection tolerances if real-world
   model scales demonstrate that one tolerance is insufficient.

This order intentionally overlaps with the planned section infrastructure:
sections and contact interfaces both need robust oriented planar regions with
multiple components and holes.

## Geometry foundation

Regions use `compas.geometry.PlanarRegion`. Model projects both operands to
the contact plane within the requested distance tolerance and delegates the
XY Boolean to `compas.geometry.boolean_intersection_polygon_polygon`. It
keeps positive-area components that meet the area threshold, orders them
deterministically, and orients their exterior and hole loops. Contact frames
use the source face's reference axes and the net-area centroid of each
overlap. Desktop uses the same Core regions to draw the fill and boundaries.

## Verification

The model-level migration is covered by tests for absolute tolerance on small
elements, unique BVH candidates, replacement of changed interfaces, removal of
stale generated edges, preservation of explicit edges, and invalid options.
Run the focused checks with:

```bash
pytest tests/test_algorithms_bvh.py tests/test_model.py tests/test_algorithms_contacts.py
```
