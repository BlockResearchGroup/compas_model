# Collision detection methodology

Collision detection is split into a **broad phase** and a **precise phase**.
Precise collision uses a mesh-surface or BRep pipeline according to the
element representation. Each precise query requires two meshes or two BReps.

## Current capability

The public queries are:

- `is_mesh_mesh_collision_fast`
- `is_brep_brep_collision_fast`
- `is_mesh_mesh_collision`
- `is_brep_brep_collision`
- `Element.is_collision(..., precision="fast")`
- `Element.is_collision(..., precision="precise")`
- `Model.collision_candidates()` and `Model.collisions(...)`

Element and model queries accept `geometry_stage="model"` or
`geometry_stage="final"`. The default is `"final"`:

- `"model"` compares feature-evaluated geometry after hierarchy and model
  transformations but before interaction modifiers. This is useful for
  discovering collisions that should create modifier relationships.
- `"final"` compares fully evaluated geometry after modifiers. This is useful
  for validating the resulting model state.

Base and local geometry are deliberately unsupported because elements do not
necessarily share a coordinate system at those stages. Both elements in a pair
always use the same requested stage.

Fast queries compare axis-aligned bounds, including when a pair contains a
primitive or an analytic shape. With touching included, disjoint bounds beyond
the tolerance rule out collision. Overlapping bounds can still enclose disjoint
geometry. With touching excluded, bounds must overlap on each axis by more
than the tolerance. A bound with zero thickness along an axis fails that test.

Precise mesh collision is implemented by Coal. Precise BRep collision is
implemented through the public COMPAS BRep operations. Each query requires
support for its operation from the registered geometry backend.

The exported `is_polyhedron_polyhedron_collision` function remains an
unimplemented legacy placeholder. Polyhedron collision semantics are outside
the mesh/BRep milestone documented here.

## Precise mesh-surface collision

`is_mesh_mesh_collision` converts each COMPAS mesh to a Coal `BVHModelOBBRSS`:

1. Faces are triangulated by `Mesh.triangulated()` without
   mutating the source mesh.
2. Empty meshes, non-finite coordinates, and zero-area triangles are rejected.
3. Vertices and triangle indices are copied into Coal's native containers.
4. Coal builds an OBB/RSS triangle hierarchy and performs the narrow-phase
   query.

The function classifies intersections between **mesh surfaces**. A closed mesh
entirely contained in another closed mesh returns `False` if their surfaces do
not meet. General COMPAS meshes may be open and do not intrinsically define a
solid interior, so solid-volume overlap is intentionally not inferred.

Touching counts as collision. Coal contact depths for triangle meshes do not
reliably distinguish every coplanar face or edge contact from surface
penetration. For that reason, precise calls with `include_touching=False` raise
`NotImplementedError` instead of returning an ambiguous classification.

Positive tolerance is passed to Coal as its collision security margin. This
causes separated surfaces within the requested distance to count as colliding.
Negative tolerances are rejected.

Enable Coal using the [precise mesh collision setup](../installation.md#precise-mesh-collision).

Standalone `is_mesh_mesh_collision` calls prepare both Coal triangle hierarchies
for that query. Elements cache prepared hierarchies separately for model and
final geometry, so
`Model.collisions(precision="precise")` prepares each participating element at
most once and reuses it across candidate pairs and subsequent calls.

## Precise BRep collision

`is_brep_brep_collision` calls public `compas.geometry.Brep` operations. The
registered geometry backend evaluates them on its BRep representation.

When touching is included, `Brep.distance_to_brep` computes the minimum
distance between the two shapes. The backend must report zero for intersecting
boundaries and solid containment. Model compares the distance to the larger of
`tolerance` and `1e-7` in geometry units. This retains the numerical floor of
the original Open CASCADE query for tangent surfaces.

When touching is excluded, both BReps must be solids. The implementation
computes their Boolean common and requires a positive-volume solid result.
This rejects face, edge, and vertex contact while accepting penetration and
containment. Positive tolerance cannot currently be combined with excluded
touching: a non-negative distance cannot express penetration depth for
arbitrary BReps, so this combination raises `NotImplementedError` rather than
guessing.

The development lock includes the Core API from
[COMPAS PR #1570](https://github.com/compas-dev/compas/pull/1570).
Touching-inclusive queries raise `ImportError` if the registered geometry
backend lacks a `Brep.distance_to_brep` implementation.

## Bounding boxes and tolerances

Mesh bounds are computed from every mesh vertex. Mesh faces and topology do not
affect the fast result. BRep bounds come from `Brep.aabb`, allowing the active
geometry backend to account for extrema of curved faces instead of using only
BRep vertices.

Two axis-aligned bounds intersect when their closed intervals overlap on all
three coordinate axes. By default, boundary contact counts as intersection.
With `include_touching=False`, every axis must overlap by more than `tolerance`.
With `include_touching=True`, gaps no larger than `tolerance` are accepted.
Negative tolerances are rejected.

Backend-computed BRep bounds may include a small numerical padding. For example,
Open CASCADE expands bounds to preserve robustness. Therefore,
`include_touching=False` describes contact between the *computed AABBs*, not an
exact classification of contact between ideal BRep surfaces. This can create a
false positive, which is valid for a conservative broad phase.

## Model BVH

The model spatial index is a purpose-built binary bounding volume hierarchy
(BVH), independent of the COMPAS `Tree` data structure. Construction proceeds
as follows:

1. Wrap each element in a record containing its key, centroid, payload, and
   bounding points.
2. Compute the node bound around all records.
3. Select the node-box axis with the largest dimension.
4. Sort record centroids along that axis and split at the median.
5. Repeat until `leafsize` or `max_depth` stops subdivision.

This median split gives deterministic, reasonably balanced trees. It is not a
surface-area heuristic and does not claim to produce an optimal hierarchy.
Oriented nodes use a principal-component box, which is likewise not guaranteed
to be the minimum-volume oriented box.

Candidate generation traverses two trees together. Non-overlapping node pairs
are discarded. When both nodes are leaves, their object pairs are emitted;
otherwise the node with the larger bounding-box volume is descended first.
Self-comparison removes identity pairs and duplicate unordered pairs.

`Model.collisions()` normally uses BVH pruning built from the same geometry
stage that is passed to the representation-specific query. This prevents final
bounds from incorrectly pruning pre-modifier model geometry, or vice versa.
A positive tolerance can make separated
element bounds count as colliding; because the current BVH traversal has no
inflated-bound mode, the model method exhaustively checks element pairs in that
case. This preserves correctness at the cost of broad-phase performance.
Elements with empty geometry at the requested stage are excluded from its BVH
and never collide. This includes valid empty final results produced by
modifiers.

## Cache behavior

The model independently caches model-geometry and final-geometry BVHs, and mesh
elements independently cache their corresponding prepared Coal collision
models. OCC BReps already retain their native kernel shapes, so no second BRep
collision cache is created. Adding or removing elements invalidates both BVHs.
Base, feature, or placement changes invalidate both stages. Modifier-only
changes invalidate only final-geometry spatial and prepared collision caches;
the pre-modifier model-geometry caches remain valid. Hierarchy invalidation
includes descendants whose placement changes, and modifier invalidation follows
directed dependencies transitively.

Direct mutation inside a mesh or direct mutation of the exposed feature list
cannot be observed automatically. Callers should replace the element geometry,
use the provided mutation methods, or explicitly trigger a model-level change
after such mutation.

## Verification

The automated tests cover overlapping, separated, touching, nearly tangent,
tolerance-expanded, contained, curved, small-volume, large-coordinate,
degenerate, empty, and invalid inputs. They also verify polygon triangulation,
unique self-collision pairs, dual-tree traversal, mixed AABB/OBB traversal,
prepared-model reuse and invalidation, and explicit failures for unsupported
precise semantics. Linux and macOS CI run the Coal collision tests. The
standard matrix verifies native BRep distance through the public COMPAS API.

Run the checks in the development environment with:

```bash
uv run pytest
uv run pyright --project .github/pyright-core.json
uv run ruff check .
uv run ruff format --check .
uv run --group docs --extra viz mkdocs build --strict
```

The locked development environment exercises the OCCT-backed BRep tests. The
Desktop extra is used for the complete source-and-example Pyright gate. See
[Development installation](../installation.md#development).

See [References](references.md) for the underlying algorithms and backends.
