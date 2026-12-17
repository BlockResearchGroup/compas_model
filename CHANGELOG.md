# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## Unreleased

### Added

* Added a Concepts page, a longer tutorial, and a landing page with an overview of the features to the documentation.
* Added the `building.py` and `wall_openings.py` examples of the spatial hierarchy and of modifiers, with screenshots and the source of every example on the example pages.
* Added an `--image PATH` option to the examples, which renders the scene to an image file instead of opening the viewer.
* Added the Protocol Buffers schema of compas_model types in `compas_model/proto/model.proto`, and its serializers for compas_pb, registered through the `compas_pb.plugins` entry point. compas_pb is a development dependency only.
* Added the `generate-proto-classes`, `create-proto-bundle` and `create-class-assets` tasks of compas_pb, configured for `model.proto`. Each release publishes the schema bundle and its bindings for C++, C#, Java, Objective-C, PHP, Ruby and TypeScript as GitHub release assets, and CI fails when the committed Python bindings are out of date.
* Added the tolerance-aware `is_intersection_aabb_aabb` query.
* Added dual-tree candidate traversal with `BVH.overlap_pairs`.
* Added the generic `BVHObject` record for typed BVH payloads.
* Added `ElementBVH.overlap_elements` and `Model.collision_candidates` for broad-phase collision searches.
* Added conservative fast collision queries for mesh and BRep geometry.
* Added optional Coal-backed precise mesh-surface collision queries.
* Added optional Open CASCADE-backed precise BRep collision queries with
  containment and touching semantics.
* Added reusable prepared Coal collision models for element and model queries.
* Added `Element.is_collision` and `Model.collisions` with strict mesh/BRep dispatch.
* Added collision methodology and technical reference documentation.
* Added viewer examples for visually verifying mesh, BRep, and model collision behavior.
* Added a contact-detection methodology audit and restored OCC BRep interface tests.
* Added serializable planar regions with holes and multi-component planar intersection as shared infrastructure for contacts and sections.
* Added `aabb_from_points` with support for degenerate point sets.
* Added separate mesh and OCC BRep section and negative-half-space clipping APIs.
* Added executable viewer examples for visually verifying mesh and BRep sections and clips.
* Added backend-neutral render geometry and robust Mapbox Earcut triangulation for polygonal faces with holes.
* Added runtime geometry revisions, a render-geometry cache, and bidirectional element-view identity mapping.
* Added serialized metre/millimetre model units and unit-aware viewer quality presets.
* Added a `ModelViewer` controller for native scene hierarchy construction, GUID lookup, selection, visibility, and geometry refresh.
* Added a model-specific, multi-selection hierarchy tree with recursive branch visibility and viewport synchronization.
* Added a read-only selected-element inspector for parameters, tree attributes, materials, geometry metadata, and multi-selection summaries.
* Added non-hierarchical, overlapping model collections and a corresponding viewer projection.
* Added an interactive cross-vault example demonstrating the model viewer, collections, inspector, and contact overlay.
* Added context-free `MeshElement`, `BrepElement`, and `PrimitiveElement` classes.
* Added a Getting Started tutorial and dedicated example pages for collision, contact, sectioning, and model viewing.
* Added model-owned interaction, contact, and directed modifier records with stable identities.
* Added `BrepDifferenceModifier` for backend-neutral, directed BRep subtraction.
* Added the PEP 561 `py.typed` marker and an installed-wheel type consumer.
* Added reproducible core, Viewer, and OCC type-checking gates that collectively
  cover all source and executable examples.

### Changed

* Fixed `Model.collisions`, `Model.compute_bvh` and `Model.compute_contacts` for models with groups. `Group.is_empty` is now `True`, so spatial queries skip groups instead of failing on their missing geometry.
* Port Model and Element scene registration to stable scene objects. Viewer
  creates transient element render helpers, and ModelViewer uses Viewer
  selection and refresh while retaining its existing hierarchy and controls.
* Modernized development environments, direct quality commands, strict
  documentation, artifact verification, and release automation around uv while
  keeping Coal, COMPAS OCC, and COMPAS Viewer in explicit integration jobs.
* Added Pyright to the development dependency set.
* Changed the minimum supported Python version to 3.12 and the tested matrix to Python 3.12–3.14.
* Changed BVH object storage from positional tuples to named `BVHObject` records.
* Changed `BVH` and `BVHNode` to purpose-built generic binary structures independent of COMPAS `Tree`.
* Improved BVH construction for empty inputs, depth limits, multi-object leaves, and planar bounding boxes.
* Changed model and element mutations to invalidate cached spatial acceleration structures.
* Changed geometry-affecting model operations to invalidate prepared collision models and derived element geometry.
* Added numerical collision stress tests and explicit CI verification of the optional Coal and COMPAS OCC backends.
* Changed mesh and BRep contact calculation to return hole-aware, multi-component planar regions with consistent net-area geometry.
* Separated geometry-only section results from clips containing retained geometry behind the cutting plane.
* Changed viewer element rendering to triangulate filled faces while displaying only original Mesh edges or BRep boundaries.
* Simplified viewer state by making `ElementObject` the sole owner of its cached render geometry.
* Changed viewer quality presets from fixed physical deflections to scale-aware, physically clamped deflections.
* Fixed model scene traversal to use the current element-tree API and ensured descendants share viewer render settings and caches.
* Simplified the documentation navigation, API page tables of contents, and optional relationship backlinks.
* Changed the interaction graph to index record GUIDs instead of owning unmanaged contact and modifier payload attributes.
* Simplified `Contact` construction to require one authoritative `PlanarRegion`; Mesh and BRep representations are now derived lazily and are not serialized.
* Kept COMPAS OCC imports local to native BRep operations and added concise Conda installation guidance to their import errors.
* Changed geometry cache invalidation to update only affected elements, hierarchy descendants, and transitive directed-modifier targets.
* Consolidated contact and modifier lookup on interaction-record queries instead of parallel payload-only model methods.
* Defined feature-before-modifier geometry evaluation, explicit modifier order, cycle rejection, representation preservation, and targeted reorder invalidation.
* Split geometry invalidation by evaluation stage so placement and modifier changes preserve independent local-geometry and transformation caches.
* Added model-managed modifier replacement so parameter updates cannot bypass targeted cache invalidation.
* Changed model serialization to store normalized GUID-based hierarchy relationships and rebuild standard COMPAS `Tree` and `Graph` runtime indexes.
* Enforced exclusive element ownership and same-model hierarchy parents, added managed subtree reparenting, and made element removal leaf-only.
* Defined empty modifier results as valid evaluated geometry and excluded empty elements from bounds-based spatial queries and rendering.
* Split element evaluation into independently cached `base_geometry`, `local_geometry`, `model_geometry`, and `final_geometry` stages.
* Added stage-aware collision queries and independent model/final BVH and prepared-mesh caches for pre-modifier discovery and final-state validation.
* Updated element geometry, collision, contact, and sectioning workflows to
  materialize shapes through `to_polygonal_surface(...)` and BReps through
  `to_tessellation(...)` before converting to half-edge meshes.
* Updated the package dependency baseline to COMPAS 3.
* Changed COMPAS Viewer scene-object registration to use the installed plugin
  entry point with an explicit `compas_viewer` runtime requirement while
  keeping viewer imports deferred until registration.
* Extended Ruff and Pyright checks to executable repository and documentation
  examples, and updated examples to current typed framework APIs.
* Declared the direct NumPy and SciPy runtime dependencies used by COMPAS Model.
* Changed the OCC integration environment so Conda provides PythonOCC while CI
  installs the COMPAS OCC 1.6.0 release.
* Changed the dependencies from COMPAS and COMPAS Viewer development commits to
  the released `compas>=3,<4` and `compas_viewer>=3,<4`, and the workflows to
  `compas-actions` v2 by major tag.
* Changed the return type of `Model.__from_data__` to `Self`, so subclasses keep their type when deserialized.
* Changed whole-object measurements such as `Polygon.normal`, `Mesh.area`,
  `Mesh.volume` and `Mesh.centroid` to property access, as in COMPAS 3.0.0.
* Strengthened distribution verification with pure-wheel tags, typing metadata,
  and a wheel rebuilt from the source distribution.

### Removed

* Removed the direct dependency on SciPy. `pca_box` uses `numpy.linalg.svd`.
* Removed the domain-specific `BeamElement`, `ColumnElement`, and `PlateElement` classes and their feature placeholders; domain semantics now belong in downstream packages.
* Removed the obsolete custom KD-tree, model nearest-neighbour endpoints, and unimplemented BVH nearest-neighbour stubs; contact detection uses the model BVH.
* Removed the custom `ElementTree` and `InteractionGraph` wrappers; `ElementNode` remains as the thin element-specific tree-node specialization.
* Removed the obsolete `__all_plugins__` discovery list.
* Removed the duplicate scene plugin implementation and the local Python 3.14
  Viewer compatibility patch now provided by COMPAS Viewer.


## [0.9.3] 2026-05-07

### Added

* Added `compas_model.algorithms.contacts.brepface_brepface_overlap_holes` to compute the precise interface between two brep faces.

### Changed

* Fixed bug in `compas_model.elements.plate.Plate.compute_obb`.
* Fixed bug in contact detection due to failing vector matching in `compas_model.algorithms.contacts`.
* Changed `compas_model.algorithms.contacts.brep_brep_contacts` to use `brepface_brepface_overlap_holes` to refine the contact geometry of brepfaes that have already been found to be in contact.
* Changed `compas_model.interactions.contact.Contact` to register holes in the contact geometry.
* Changed `compas_model.interactions.contact.Contact` to compute a precise brep geometry of the contact, including holes if they are present.
* Fixed bug in `compas_model.algorithms.contacts.brep_brep_contacts` due to changes in singleton behaviour of compas tolerance.

### Removed


## [0.9.2] 2025-11-14

### Added

### Changed

* Fixed typing error in `Element.material` assignment.
* Changed (temporarily) `polygon_polygon_overlap` to not check for exactly opposite vectors.

### Removed


## [0.9.1] 2025-09-09

### Added

* Added `compas_viewer` to `requirements-viz.txt`.
* Added `compas_notebook` to `requirements-viz.txt`.

### Changed

### Removed

* Removed `compas_viewer` from `requirements.txt`.
* Removed `compas_notebook` from `requirements-dev.txt`.


## [0.9.0] 2025-09-06

### Added

* Added `Model.has_element_with_name`.
* Added `Model.find_element_with_name`.
* Added `Model.find_element_with_name_or_fail`.
* Added `Model.find_all_elements_of_type`.
* Added `Model.remove_elements_of_type`.
* Added `Model.add_or_get_material`.
* Added lazy-computed `compas_model.elements.Element.surface_mesh` property.
* Added lazy_computed `compas_model.elements.Element.volumetric_mesh` property.
* Added `compas_model.elements.Element.compute_surface_mesh` property.
* Added `compas_model.elements.Element.compute_volumetric_mesh` property.

### Changed

* Changed `compas_model.elements.Element.transform` to apply the new transformation on top of the current one, instead of replacing it.

### Removed

* Removed lazy-computed `compas_model.elements.Element.femesh2` property.
* Removed lazy_computed `compas_model.elements.Element.femesh3` property.
* Removed `compas_model.elements.Element.compute_femesh2` property.
* Removed `compas_model.elements.Element.compute_femesh3` property.

## [0.8.0] 2025-06-04

### Added

* Added back `Group` Element.
* Added `ElementObject` and `ModelElement` for `compas_viewer`.
* Added `compas_model.algorithms.brep_brep_contacts` for calculation of simple, flat contacts between two breps.
* Added `compas_model.models.Model.contacts` iterator.
* Added `brep_brep_contacts` for calculation of contacts between elements with brep geometry.
* Added `compas_model.datastructures.BVHNode.add` to take care of `depth` value.
* Added `compas_model.elements.Element.apply_modifiers`.
* Added `compas_model.elements.Element.material` setter.
* Added lazy-computed `compas_model.elements.Element.femesh2` property.
* Added lazy_computed `compas_model.elements.Element.femesh3` property.
* Added `compas_model.elements.Element.compute_femesh2` property.
* Added `compas_model.elements.Element.compute_femesh3` property.
* Added `compas_model.modifiers`.
* Added `compas_model.modifiers.Modifier`.
* Added `compas_model.models.Model.add_modifier`.

### Changed

* Updated existing `ElementObject` and `ModelElement` for renewed `SceneObject` APIs.
* Changed `compas_model.interactions.Contact` to require only points, and lazy calculate all other attributes only when not explicitly provided.
* Changed `compas_model.models.Model.compute_contacts` to use BVH with OOB nodes for calculation of contact candidates.
* Changed default parmeter value of `inflate` in `compas_model.elements.Element.compute_aabb`.
* Changed default parmeter value of `inflate` in `compas_model.elements.Element.compute_obb`.
* Changed default parmeter value of `inflate` in `compas_model.elements.Element.compute_collision_mesh`.
* Changed default parmeter value of `inflate` in `compas_model.elements.Beam.compute_aabb`.
* Changed default parmeter value of `inflate` in `compas_model.elements.Beam.compute_obb`.
* Changed default parmeter value of `inflate` in `compas_model.elements.Column.compute_aabb`.
* Changed default parmeter value of `inflate` in `compas_model.elements.Column.compute_obb`.
* Changed default parmeter value of `inflate` in `compas_model.elements.Plate.compute_aabb`.
* Changed default parmeter value of `inflate` in `compas_model.elements.Plate.compute_obb`.
* Fixed bug in `compas_model.elements.Beam.compute_aabb`.
* Fixed bug in `compas_model.elements.Beam.compute_obb`.
* Fixed bug in `compas_model.elements.Column.compute_aabb`.
* Fixed bug in `compas_model.elements.Column.compute_obb`.
* Fixed bug in `compas_model.elements.Plate.compute_aabb`.
* Fixed bug in `compas_model.elements.Plate.compute_obb`.
* Changed `compas_model.model.Model.elements` to property.
* Changed `compas_model.model.Model.materials` to property.
* Changed `compas_model.model.Model.contacts` to property.
* Changed `compas_model.model.Element.compute_modelgeometry` to use new modifier implementation.
* Changed BVH to use AABB by default.
* Changed interaction graph to store elements by guid reference.
* Changed root node of element tree to default `TreeNode`.
* Changed `ElementNode` to require `Element`.

### Removed

* Removed modifier methods from `compas_model.elements.Beam`.
* Removed modifier methods from `compas_model.elements.Column`.
* Removed `Shape` from parameter options in `compas_model.elements.Element`.
* Removed `compas_model.interactions.modifiers`.
* Removed `compas_model.models.Model.compute_collisions`.
* Removed `compas_model.models.Model.add_elements`.


## [0.7.0] 2025-03-12

### Added

### Changed

* Changed calculation of element transformation to include transformation of model.
* Changed serialisation to include transformation of model.

### Removed


## [0.6.1] 2025-02-01

### Added

### Changed

* Fixed bug in `compas_model.models.Model.transformation`.
* BVH and KDTree search combination in `compas_model.models.Model.compute_contacts`.
* Clean-up of mesh boolean triangulation in `compas_model.interactions.modifiers.boolean_modifier`.

### Removed


## [0.6.0] 2025-01-30

### Added

### Changed

* Changed `compas_model.elements.Element.compute_modeltransformation` to use only the stack of transformations of its ancestors. Each transformation in the stack defines the change from local to world coordinates of the corresponding element.

### Removed

* Removed `compas_model.models.Model.frame`.


## [0.5.1] 2025-01-22

### Added

### Changed

* Fixed bug in `compas_model.models.Model.compute_contacts` resulting from completely skipping existing edges.
* Fixed bug in import of `boolean_difference_mesh_mesh`.

### Removed


## [0.5.0] 2025-01-21

### Added

* Added reference to model `Element.model` to `Element`.
* Added `Element.modelgeometry` as the cached geometry of an element in model coordinates, taking into account the modifying effect of interactions with other elements.
* Added `Element.modeltransformation` as the cached transformation from element to model coordinates.
* Added `Element.compute_elementgeometry()`.
* Added `Element.compute_modelgeometry()` to replace `Element.compute_geometry()`.
* Added `Element.compute_modeltransformation()` to replace `Element.compute_worldtransformation()`.
* Added `Element.is_dirty`.
* Added `compas_model.geometry.minkowski_sum_xy` to compute the Minkowski sum A + B of two convex polygons in the XY plane.
* Added `compas_model.geometry.minkowski_difference_xy` as a convenience method to compute A + -B.
* Added `compas_model.geometry.is_collision_poly_poly_xy` to check for collisions between convex polygons in the XY plane.
* Added `compas_model.geometry.intersection_ray_triangle`.
* Added `compas_model.geometry.intersections_line_aabb`.
* Added `compas_model.geometry.intersections_line_box`.
* Added `compas_model.geometry.intersections_ray_aabb`.
* Added `compas_model.geometry.intersections_ray_box`.
* Added `compas_model.geometry.is_intersection_box_box`.
* Added `compas_model.geometry.is_intersection_line_aabb`.
* Added `compas_model.geometry.is_intersection_line_box`.
* Added `compas_model.geometry.is_intersection_ray_aabb`.
* Added `compas_model.geometry.is_intersection_ray_box`.
* Added `compas_model.geometry.is_intersection_segment_aabb`.
* Added `compas_model.geometry.is_intersection_segment_box`.
* Added `compas_model.geometry.pca_box` for fast OBB calculation.
* Added `compas_model.algorithms.mesh_mesh_contacts`.
* Added `compas_model.datastructures.BVH` extending the base compas tree data structure into a bounding volume hierarchy.
* Added `compas_model.datastructures.AABBNode` representing a node of the BVH using an axis-aligned bounding box.
* Added `compas_model.datastructures.OBBNode` representing a node of the BVH using an oriented bounding box.
* Added `compas_model.datastructures.KDTree` for nearest neighbour search among elements.
* Added `compas_model.models.bvh.ElementBVH`.
* Added `compas_model.models.bvh.ElementAABBNode`.
* Added `compas_model.models.bvh.ElementOBBNode`.
* Added `compas_model.elements.BeamElement`.
* Added `compas_model.elements.ColumnElement`.
* Added `compas_model.elements.PlateElement`.
* Added `compas_model.models.Model.collisions` iterator.
* Added `compas_model.models.graph.InteractionGraph.clear_edges`.

### Changed

* Changed `Element.graph_node` to `Element.graphnode`.
* Changed `Element.tree_node` to `Element.treenode`.
* Fixed bug in deserialisation (`element.model` was not set properly).

### Removed

* Removed model reference `ElementTree.model` from `ElementTree`.
* Removed `InterfaceElement` from elements.
* Removed `BlockModel`.
* Removed `BlockElement`.
* Removed `model_interfaces`.
* Removed `model_overlaps`.


## [0.4.5] 2024-12-11

### Added

* Added `compas_model.elements.Element.parent` as alias for `compas_model.elements.Element.tree_node.parent`.
* Added missing graph node reference to elements during deserialisation process.

### Changed

* Moved method parameter to element atribute `compas_model.elements.Element.include_features`.
* Moved method parameter to element atribute `compas_model.elements.Element.inflate_aabb`.
* Moved method parameter to element atribute `compas_model.elements.Element.inflate_obb`.
* Changed `compas_model.elements.Element.compute_worldtransformation` to include frame of model.
* Changed `compas_model.models.elementnode.ElementNode` to include children (previous functionality of `GroupNode`).
* Changed root of element tree to element node instead of group node.
* Changed deserialisation process of model according to removal of group node.

### Removed

* Removed `compas_model.models.groupnode.GroupNode`.


## [0.4.4] 2024-06-13

### Added

### Changed

* Restored backwards compatibility with Python2.7 in core modules.

### Removed


## [0.4.3] 2024-05-15

### Added

* Added scale for blockmodel forces in custom blockmodel viewer.

### Changed

* Changed minimum size of area for interface detection in `blockmodel_interfaces`.

### Removed


## [0.4.2] 2024-05-14

### Added

### Changed

### Removed


## [0.4.1] 2024-05-12

### Added

### Changed

### Removed


## [0.4.0] 2024-05-12

### Added

* Added implementation for `Model.has_interaction`.
* Added property `Model.interactionlist`.
* Added `Model.add_material`.
* Added `Model.assign_material`.
* Added `Model.has_material`.
* Added `Model.elements` iterator.
* Added `Model.materials` iterator.
* Added `Model.interactions` iterator.
* Added read-only `Element.material`.
* Added `compas_model.materials.Material`.
* Added `compas_model.materials.Concrete`.
* Added `compas_model.materials.Timber` (stub imlementation).
* Added `compas_model.interactions.ContactInteraction` based on `compas_assembly.datastructures.Interface`.
* Added `compas_model.algorithms.blockmodel_interfaces` for interface detection of "block models".
* Added `compas_model.elements.block.BlockGeometry` based on `compas_assembly.datastructures.Block`.
* Added `compas_model.analysis.cra_penalty_solve` as wrapper for `compas_cra.equilibrium.cra_penalty_solve`.

### Changed

* Fixed `Model.elementdict` and `Model.elementlist` return `None` after (de)serialization.
* Changed `Model.edge_interaction` to `Model.edge_interactions`.
* Changed `Model.remove_interaction` to accept optional `interaction` parameter (currently raising `NotImplementedError`).
* Fixed bug in serialisation of interaction graph, by converting node element attributes to guid strings on a copy of the node attribute dict instead of the original.
* Changed `compas_model.model` to `compas_model.models`.

### Removed

* Removed reference to `model` in `ElementTree`.
* Removed `Model.elementslist`.
* Removed `Model.materialslist`.
* Removed `Model.elementsdict`.

## [0.3.0] 2024-03-08

### Added

### Changed

### Removed


## [0.2.0] 2024-03-08

### Added

* Added `compas_model.model.Model`.
* Added `compas_model.model.ElementNode`.
* Added `compas_model.model.GroupNode`.
* Added `compas_model.model.ElementTree`.
* Added `compas_model.model.InteractionGraph`.
* Added `compas_model.elements.Element`.
* Added `compas_model.elements.Feature`.
* Added `compas_model.elements.BlockElement`.
* Added `compas_model.elements.BlockFeature`.
* Added `compas_model.elements.InterfaceElement`.
* Added `compas_model.elements.InterfaceFeature`.
* Added `compas_model.elements.PlateElement`.
* Added `compas_model.elements.PlateFeature`.
* Added `compas_model.interactions.Interaction`.
* Added `compas_model.algorithms.collider`.
* Added `compas_model.scene.BlockObject`.
* Added `compas_model.scene.ElementObject`.
* Added `compas_model.scene.ModelObject`.
* Added `compas_model.notebook.scene.ThreeBlockObject`.
* Added `compas_model.notebook.scene.ThreeElementObject`.
* Added `compas_model.notebook.scene.ThreeModelObject`.
* Added `compas_model.elements_connected_by`.
* Added plugin for `installable_rhino_package`.
* Added `PlateElement` and `PlateFeature` to 2nd level imports.

### Changed

* Fixed cannot import `compas_model.elements` in Rhino.

### Removed
