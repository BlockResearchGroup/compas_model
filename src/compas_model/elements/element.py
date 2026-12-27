from collections.abc import Mapping
from collections.abc import Sequence
from copy import deepcopy
from functools import cache
from functools import reduce
from functools import wraps
from inspect import Parameter
from inspect import signature
from operator import mul
from typing import TYPE_CHECKING
from typing import Any
from typing import Callable
from typing import Literal
from typing import Optional
from typing import Self
from typing import TypeVar
from typing import Union

from compas.data import Data
from compas.datastructures import Mesh
from compas.datastructures import VolMesh
from compas.geometry import Box
from compas.geometry import Brep
from compas.geometry import Frame
from compas.geometry import Point
from compas.geometry import Shape
from compas.geometry import Transformation
from compas.geometry import is_intersection_aabb_aabb
from compas_model.algorithms import brep_brep_contacts
from compas_model.algorithms import is_brep_brep_collision
from compas_model.algorithms import is_brep_brep_collision_fast
from compas_model.algorithms import is_mesh_mesh_collision_fast
from compas_model.algorithms import mesh_mesh_contacts
from compas_model.algorithms._coal import PreparedMeshCollision
from compas_model.algorithms._coal import is_prepared_mesh_mesh_collision
from compas_model.algorithms._coal import prepare_mesh_collision
from compas_model.attributes import Attributes
from compas_model.attributes import AttributeValue
from compas_model.attributes import _copy_attributes
from compas_model.geometry import is_geometry_empty
from compas_model.geometry.element import CollisionGeometryStage
from compas_model.geometry.element import ElementGeometry
from compas_model.geometry.element import element_geometry_bounds
from compas_model.interactions import Contact
from compas_model.materials import Material

if TYPE_CHECKING:
    from compas_model.models import ElementNode
    from compas_model.models import Model


ElementMethod = TypeVar("ElementMethod", bound=Callable[..., Any])
GeometryStage = Literal["base", "local", "model", "final"]


def reset_computed(f: ElementMethod) -> ElementMethod:
    @wraps(f)
    def wrapper(*args: Any, **kwargs: Any) -> Any:
        self: Element = args[0]
        result = f(*args, **kwargs)
        self.invalidate_geometry()
        return result

    return wrapper  # type: ignore[return-value]


class Feature(Data):
    """Base class for all element features.

    Parameters
    ----------
    name
        The name of the feature.

    """

    @property
    def __data__(self) -> dict:
        return {}

    def __init__(self, name: Optional[str] = None) -> None:
        super().__init__(name=name)

    def apply(self, shape: Union[Mesh, Brep]) -> Union[Mesh, Brep]:
        """Apply the feature to the preceding local geometry stage."""
        raise NotImplementedError


FeatureType = TypeVar("FeatureType", bound=Feature)


@cache
def _constructor_parameters(element_type: "type[Element]") -> Mapping[str, Parameter]:
    """Collect named constructor parameters, including those forwarded to base classes."""
    parameters: dict[str, Parameter] = {}
    for base in element_type.__mro__:
        initializer = base.__dict__.get("__init__")
        if initializer is None:
            continue

        # A constructor with **kwargs can forward its base class arguments.
        accepts_kwargs = False
        for parameter in tuple(signature(initializer).parameters.values())[1:]:
            if parameter.kind == Parameter.VAR_KEYWORD:
                accepts_kwargs = True
            elif parameter.kind in (Parameter.POSITIONAL_OR_KEYWORD, Parameter.KEYWORD_ONLY):
                parameters.setdefault(parameter.name, parameter)

        if base is Element or not accepts_kwargs:
            break
    return parameters


class Element(Data):
    """Base class for all elements in the model.

    Parameters
    ----------
    geometry
        The complete geometry of the element.
    transformation
        The transformation of the element defining its location in the model.
        This transformation is relative to the combined transformation of the ancestors of the element up to the model root.
        For an element with a grid placement, this transformation is applied in the resolved placement frame.
        If no transformation is provided (default), the geometry of the element is taken as-is.
    features
        A list of features that define the detailed geometry of the element.
        Features are defined in the local coordinate system of the element.
    material
        The element material or its GUID in the model.
    name
        The name of the element.
    attributes
        Authored JSON values stored with the element.

    """

    model: "Model"
    treenode: "ElementNode"
    graphnode: str

    @property
    def __data__(self) -> dict[str, Any]:
        """Compile constructor data from the element's current attributes."""
        parameters = _constructor_parameters(type(self))
        data = {name: self._material if name == "material" else getattr(self, name) for name in parameters if name != "attributes"}
        attributes = parameters.get("attributes")
        if self._attributes or (attributes is not None and attributes.default is not None):
            data["attributes"] = self.attributes
        return data

    @classmethod
    def __from_data__(cls, data: dict[str, Any]) -> Self:
        if "attributes" not in data or "attributes" in _constructor_parameters(cls):
            return super().__from_data__(data)
        data = dict(data)
        attributes = data.pop("attributes")
        element = super().__from_data__(data)
        element.attributes = attributes
        return element

    def __init__(
        self,
        geometry: ElementGeometry | None = None,
        transformation: Optional[Transformation] = None,
        features: Optional[Sequence[Union[Feature, FeatureType]]] = None,
        material: Material | str | None = None,
        name: Optional[str] = None,
        *,
        attributes: Mapping[str, AttributeValue] | None = None,
        **kwargs: Any,
    ) -> None:
        super().__init__(name=name)

        self.model = None  # type: ignore
        self.treenode = None  # type: ignore
        self.graphnode = None  # type: ignore

        self._transformation = transformation
        self._geometry = geometry
        self._features = list(features or [])
        self._attributes = {} if attributes is None else _copy_attributes(attributes)
        self._material = None
        if material is not None:
            self.material = material

        self._basegeometry = None
        self._localgeometry = None
        self._modelgeometry = None
        self._finalgeometry = None
        self._modeltransformation = None

        self._point = None
        self._aabb = None
        self._obb = None
        self._collision_mesh = None
        self._prepared_collisions: dict[CollisionGeometryStage, PreparedMeshCollision] = {}
        self._surface_mesh = None
        self._volumetric_mesh = None

        self._is_dirty = True
        self._geometry_revision = 0

    def _clear_geometry_cache(
        self,
        *,
        base: bool = False,
        local: bool = False,
        model: bool = False,
        transformation: bool = False,
    ) -> None:
        """Clear stale geometry caches and increment this element's revision.

        Parameters
        ----------
        base
            Clear geometry generated directly from the element definition.
        local
            Clear feature-evaluated geometry in element coordinates and all
            following stages.
        model
            Clear transformed, unmodified geometry and final geometry.
        transformation
            Clear the transformation from element to model coordinates.

        Notes
        -----
        Final geometry and all spatial derivatives are always cleared. Earlier
        stages are cleared only when requested so the four representations can
        be switched without unnecessary recomputation.

        """
        self._geometry_revision += 1
        self._aabb = None
        self._obb = None
        self._collision_mesh = None
        if base or local or model:
            self._prepared_collisions.clear()
        else:
            self._prepared_collisions.pop("final", None)
        if base:
            self._basegeometry = None
            local = True
        if local:
            self._localgeometry = None
            model = True
        if model:
            self._modelgeometry = None
        self._finalgeometry = None
        if transformation:
            self._modeltransformation = None
        self._point = None
        self._surface_mesh = None
        self._volumetric_mesh = None

    @property
    def geometry_revision(self) -> int:
        """int: Runtime revision of geometry derived from this element.

        The revision increases whenever element or model changes invalidate
        computed geometry. It is runtime-only and is not serialized.

        """
        return self._geometry_revision

    # this is not entirely correct
    def __repr__(self) -> str:
        return f"Element(frame={self.frame!r}, name={self.name})"

    def __str__(self) -> str:
        return f"<Element {self.name}>"

    @property
    def geometry(self) -> ElementGeometry | None:
        return self._geometry

    @geometry.setter
    def geometry(self, geometry: ElementGeometry) -> None:
        self._geometry = geometry
        self.invalidate_geometry()

    @property
    def transformation(self) -> Union[Transformation, None]:
        return self._transformation

    @transformation.setter
    def transformation(self, transformation: Transformation) -> None:
        self._transformation = transformation
        model = getattr(self, "model", None)
        if model is None:
            self._clear_geometry_cache(model=True, transformation=True)
        else:
            model._propagate_geometry_invalidation(
                [self],
                include_descendants=True,
                include_base=False,
                include_local=False,
                include_model=True,
                include_transformation=True,
            )

    @property
    def frame(self) -> Frame:
        return Frame.from_transformation(self.modeltransformation)

    @property
    def attributes(self) -> Attributes:
        """Return a detached copy of the attributes. Assign a mapping to replace them."""
        return deepcopy(self._attributes)

    @attributes.setter
    def attributes(self, values: Mapping[str, AttributeValue] | None) -> None:
        self._attributes = {} if values is None else _copy_attributes(values)

    def update_attributes(self, values: Mapping[str, AttributeValue]) -> None:
        """Merge top-level fields into the element's attributes."""
        self._attributes.update(_copy_attributes(values))

    @property
    def material(self) -> Union[Material, None]:
        if self._material:
            return self.model._materials[self._material]

    @material.setter
    def material(self, material: Union[Material, str]) -> None:
        if isinstance(material, Material):
            self._material = str(material.guid)
        elif isinstance(material, str):
            self._material = material
        else:
            raise TypeError("material must be a Material or a str")

    @property
    def parentnode(self) -> "ElementNode":
        return self.treenode.parent  # type: ignore

    @property
    def parent(self) -> Union["Element", None]:
        if not self.parentnode.is_root:
            return self.parentnode.element  # type: ignore

    @property
    def childnodes(self) -> list["ElementNode"]:
        return list(self.treenode.children)

    @property
    def children(self) -> list["Element"]:
        return [child.element for child in self.childnodes]  # type: ignore

    @property
    def features(self) -> tuple[Feature, ...]:
        """tuple[Feature, ...]: Ordered element features.

        Use `add_feature`, `remove_feature`, and `clear_features` so derived
        geometry is invalidated correctly.

        """
        return tuple(self._features)

    # ==========================================================================
    # Computed attributes
    # ==========================================================================

    @property
    def basegeometry(self) -> ElementGeometry:
        """Geometry generated from the element definition."""
        if self._basegeometry is None:
            self._basegeometry = self.compute_basegeometry()
        return self._basegeometry

    @property
    def localgeometry(self) -> ElementGeometry:
        """Feature-evaluated geometry in element coordinates."""
        if self._localgeometry is None:
            self._localgeometry = self.compute_localgeometry()
        return self._localgeometry

    @property
    def modeltransformation(self) -> Transformation:
        if self._modeltransformation is None:
            self._modeltransformation = self.compute_modeltransformation()
        return self._modeltransformation

    @property
    def modelgeometry(self) -> ElementGeometry:
        """Local geometry transformed into model coordinates."""
        if self._modelgeometry is None:
            self._modelgeometry = self.compute_modelgeometry()
        return self._modelgeometry

    @property
    def finalgeometry(self) -> ElementGeometry:
        """Model geometry after applying ordered modifiers."""
        if self._finalgeometry is None:
            self._finalgeometry = self.compute_finalgeometry()
        return self._finalgeometry

    def geometry_at(self, stage: GeometryStage) -> ElementGeometry:
        """Return a cached geometry evaluation stage.

        Parameters
        ----------
        stage
            One of ``"base"``, ``"local"``, ``"model"``, or ``"final"``.

        Returns
        -------
        ElementGeometry
            Geometry at the requested evaluation stage.

        """
        if stage == "base":
            return self.basegeometry
        if stage == "local":
            return self.localgeometry
        if stage == "model":
            return self.modelgeometry
        if stage == "final":
            return self.finalgeometry
        raise ValueError(f"Unsupported geometry stage: {stage!r}.")

    @property
    def is_empty(self) -> bool:
        """bool: Whether the evaluated model geometry is empty.

        Generic elements are assumed to have spatial content. Element types
        with a concrete geometry representation should override this property.

        """
        return False

    @property
    def aabb(self) -> Box:
        if not self._aabb:
            self._aabb = self.compute_aabb()
        return self._aabb

    @property
    def obb(self) -> Box:
        if not self._obb:
            self._obb = self.compute_obb()
        return self._obb

    @property
    def dimensions(self) -> tuple[float, float, float]:
        return self.obb.width, self.obb.height, self.obb.depth

    @property
    def collision_mesh(self) -> Mesh:
        if not self._collision_mesh:
            self._collision_mesh = self.compute_collision_mesh()
        return self._collision_mesh

    @property
    def point(self) -> Point:
        if not self._point:
            self._point = self.compute_point()
        return self._point

    @property
    def surface_mesh(self) -> Mesh:
        if not self._surface_mesh:
            self._surface_mesh = self.compute_surface_mesh()
        return self._surface_mesh

    @property
    def volumetric_mesh(self) -> VolMesh:
        if not self._volumetric_mesh:
            self._volumetric_mesh = self.compute_volumetric_mesh()
        return self._volumetric_mesh

    # ==========================================================================
    # Abstract methods
    # ==========================================================================

    def compute_basegeometry(self) -> ElementGeometry:
        """Compute geometry directly from the element definition.

        Returns
        -------
        ElementGeometry
            Geometry in element-local coordinates, without features.

        """
        raise NotImplementedError

    def compute_localgeometry(self) -> ElementGeometry:
        """Compute feature-evaluated geometry in element coordinates.

        Returns
        -------
        ElementGeometry
            A copy of the base geometry with ordered features applied.

        Raises
        ------
        TypeError
            If a feature changes the geometry representation or is applied
            to a primitive or shape.

        """
        geometry = self.basegeometry.copy()
        for feature in self.features:
            if not isinstance(geometry, (Mesh, Brep)):
                raise TypeError("Element features require a Mesh or BRep representation.")
            modified = feature.apply(geometry)
            if isinstance(geometry, Mesh) and not isinstance(modified, Mesh):
                raise TypeError("A feature applied to Mesh geometry should return a Mesh.")
            if isinstance(geometry, Brep) and not isinstance(modified, Brep):
                raise TypeError("A feature applied to BRep geometry should return a BRep.")
            geometry = modified
        return geometry

    def compute_modeltransformation(self) -> Transformation:
        """Compute the transformation to model coordinates of this element
        based on its position in the spatial hierarchy of the model.

        Returns
        -------
        Transformation
            The transformation to model coordinates.

        """
        stack = []

        element: Element | None = self
        while element is not None:
            if element.transformation is not None:
                stack.append(element.transformation)
            grid_transformation = self.model._grid_transformation(element)
            if grid_transformation is not None:
                stack.append(grid_transformation)
            element = element.parent

        if self.model.transformation:
            stack.append(self.model.transformation)

        if stack:
            return reduce(mul, stack[::-1])
        return Transformation()

    def compute_modelgeometry(self) -> ElementGeometry:
        """Compute unmodified geometry in model coordinates.

        Returns
        -------
        ElementGeometry
            Feature-evaluated geometry transformed into model coordinates.

        Raises
        ------
        ValueError
            If the placement of an analytic shape includes a non-rigid transformation.

        """
        geometry = self.localgeometry
        transformation = self.modeltransformation
        if isinstance(geometry, Shape) and Transformation.from_frame(Frame.from_transformation(transformation)) != transformation:
            raise ValueError("Shape placement requires a rigid transformation.")
        return geometry.transformed(transformation)

    def compute_finalgeometry(self) -> ElementGeometry:
        """Compute final model geometry after applying ordered modifiers.

        Returns
        -------
        ElementGeometry
            Model geometry after applying ordered modifiers.

        Raises
        ------
        TypeError
            If a modifier changes the target representation or is applied to
            a primitive or shape.

        Notes
        -----
        The cached model geometry is copied before modification so all four
        evaluation stages remain independently available.

        """
        finalgeometry = self.modelgeometry.copy()

        for record in self.model.modifier_records_for(self):
            if is_geometry_empty(finalgeometry):
                break
            if not isinstance(finalgeometry, (Mesh, Brep)):
                raise TypeError("Element modifiers require a Mesh or BRep target representation.")
            source = self.model.element_by_guid(record.source)
            modified = record.modifier.apply(source, finalgeometry)
            if isinstance(finalgeometry, Mesh) and not isinstance(modified, Mesh):
                raise TypeError("A modifier applied to Mesh geometry should return a Mesh.")
            if isinstance(finalgeometry, Brep) and not isinstance(modified, Brep):
                raise TypeError("A modifier applied to BRep geometry should return a BRep.")
            finalgeometry = modified
        return finalgeometry

    def compute_aabb(self, inflate: float = 1.0) -> Box:
        """Computes the Axis Aligned Bounding Box (AABB) of the geometry of the element.

        Parameters
        ----------
        inflate
            Inflate the bounding box by this scaling factor.

        Returns
        -------
        Box
            The AABB of the element.

        """
        raise NotImplementedError

    def compute_obb(self, inflate: float = 1.0) -> Box:
        """Computes the Oriented Bounding Box (OBB) of the geometry of the element.

        Parameters
        ----------
        inflate
            Inflate the bounding box by this scaling factor.

        Returns
        -------
        Box
            The OBB of the element.

        """
        raise NotImplementedError

    def compute_collision_mesh(self, inflate: float = 1.0) -> Mesh:
        """Computes the collision geometry of the geometry of the element.

        Parameters
        ----------
        inflate
            Inflate the bounding box by this scaling factor.

        Returns
        -------
        Mesh
            The collision geometry of the element.

        """
        raise NotImplementedError

    def compute_point(self) -> Point:
        """Computes a reference point for the element geometry (e.g. the centroid).

        Returns
        -------
        Point
            The reference point.

        """
        raise NotImplementedError

    def compute_surface_mesh(self, meshsize_min: Optional[float] = None, meshsize_max: Optional[float] = None) -> Mesh:
        """Computes the triangulated surface mesh of the element's model geometry.

        Parameters
        ----------
        meshsize_min
            Minimum size of the mesh elements.
        meshsize_max
            Maximum size of the mesh elements.

        Returns
        -------
        Mesh
            The triangular mesh.

        """
        raise NotImplementedError

    def compute_volumetric_mesh(self, meshsize_min: Optional[float] = None, meshsize_max: Optional[float] = None) -> VolMesh:
        """Computes the tetrahedral volumetric mesh of the element's model geometry.

        Parameters
        ----------
        meshsize_min
            Minimum size of the mesh elements.
        meshsize_max
            Maximum size of the mesh elements.

        Returns
        -------
        VolMesh
            The polyhedral mesh.

        """
        raise NotImplementedError

    def compute_contacts(
        self,
        other: "Element",
        tolerance: float = 1e-6,
        minimum_area: float = 1e-2,
        contacttype: type[Contact] = Contact,
        *,
        geometry_stage: CollisionGeometryStage = "final",
    ) -> list[Contact]:
        """Compute the contacts between this element and another element.

        Parameters
        ----------
        other
            The other element.
        tolerance
            A distance tolerance.
        minimum_area
            The minimum area of the contact polygon.
        contacttype
            The contact class to use for the generated contacts.
        geometry_stage
            ``"model"`` for placed geometry before modifiers or
            ``"final"`` for fully evaluated geometry.

        Returns
        -------
        list[Contact]
            The contacts between the elements.

        Raises
        ------
        ValueError
            If the geometry stage is unsupported.

        """
        if geometry_stage not in {"model", "final"}:
            raise ValueError(f"Unsupported contact geometry stage: {geometry_stage!r}.")
        geometry_a = self.geometry_at(geometry_stage)
        geometry_b = other.geometry_at(geometry_stage)
        if is_geometry_empty(geometry_a) or is_geometry_empty(geometry_b):
            return []
        if isinstance(geometry_a, Mesh) and isinstance(geometry_b, Mesh):
            return mesh_mesh_contacts(
                geometry_a,
                geometry_b,
                tolerance=tolerance,
                minimum_area=minimum_area,
                contacttype=contacttype,
            )
        elif isinstance(geometry_a, Brep) and isinstance(geometry_b, Brep):
            return brep_brep_contacts(
                geometry_a,
                geometry_b,
                tolerance=tolerance,
                minimum_area=minimum_area,
                contacttype=contacttype,
            )
        raise NotImplementedError

    def is_collision(
        self,
        other: "Element",
        precision: str = "fast",
        tolerance: float = 0.0,
        include_touching: bool = True,
        geometry_stage: CollisionGeometryStage = "final",
    ) -> bool:
        """Determine whether this element collides with another element.

        Parameters
        ----------
        other
            The other element.
        precision
            ``"fast"`` for conservative bounds or ``"precise"`` for
            representation-specific geometric collision.
        tolerance
            The maximum separation considered a collision.
        include_touching
            If ``True``, boundary contact is considered a collision.
        geometry_stage
            ``"model"`` for transformed geometry before modifiers or
            ``"final"`` for fully evaluated geometry.

        Returns
        -------
        bool
            Fast checks report whether the bounds meet the requested overlap
            criteria. Precise mesh checks classify intersection of the
            triangulated surfaces. Precise BRep checks classify native Open
            CASCADE shapes.

        Raises
        ------
        ValueError
            If the requested precision or geometry stage is unsupported.
        TypeError
            If the elements use different or unsupported geometry types.
        ImportError
            If a precise collision backend is unavailable.
        NotImplementedError
            If the requested touching or tolerance semantics are unavailable
            for the selected representation.

        Notes
        -----
        Fast checks involving a primitive or shape compare axis-aligned bounds.
        With touching included, disjoint bounds beyond the tolerance rule out
        collision, while overlapping bounds can include disjoint geometry.
        With touching excluded, bounds must overlap by more than the tolerance
        along every axis. A zero-thickness bound cannot meet that criterion.
        Precise checks require a pair of meshes or a pair of BReps.

        """
        if precision not in {"fast", "precise"}:
            raise ValueError(f"Unsupported collision precision: {precision!r}.")
        if geometry_stage not in {"model", "final"}:
            raise ValueError(f"Unsupported collision geometry stage: {geometry_stage!r}.")
        if tolerance < 0:
            raise ValueError("The tolerance should be greater than or equal to zero.")

        geometry_a = self.geometry_at(geometry_stage)
        geometry_b = other.geometry_at(geometry_stage)
        if is_geometry_empty(geometry_a) or is_geometry_empty(geometry_b):
            return False
        if isinstance(geometry_a, Mesh) and isinstance(geometry_b, Mesh):
            if precision == "fast":
                return is_mesh_mesh_collision_fast(
                    geometry_a,
                    geometry_b,
                    tolerance=tolerance,
                    include_touching=include_touching,
                )
            if not include_touching:
                raise NotImplementedError("Precise mesh collision cannot currently exclude boundary-only contact.")
            if geometry_stage not in self._prepared_collisions:
                self._prepared_collisions[geometry_stage] = prepare_mesh_collision(geometry_a)
            if geometry_stage not in other._prepared_collisions:
                other._prepared_collisions[geometry_stage] = prepare_mesh_collision(geometry_b)
            return is_prepared_mesh_mesh_collision(
                self._prepared_collisions[geometry_stage],
                other._prepared_collisions[geometry_stage],
                tolerance=tolerance,
            )
        if isinstance(geometry_a, Brep) and isinstance(geometry_b, Brep):
            function = is_brep_brep_collision_fast if precision == "fast" else is_brep_brep_collision
            return function(
                geometry_a,
                geometry_b,
                tolerance=tolerance,
                include_touching=include_touching,
            )
        if not isinstance(geometry_a, (Mesh, Brep)) or not isinstance(geometry_b, (Mesh, Brep)):
            if precision == "fast":
                return is_intersection_aabb_aabb(
                    element_geometry_bounds(geometry_a),
                    element_geometry_bounds(geometry_b),
                    tolerance=tolerance,
                    include_touching=include_touching,
                )
            raise TypeError("Precise collision involving primitives or shapes requires a Mesh or BRep representation.")
        raise TypeError("Collision checks require two meshes or two BReps; mixed representations are not supported.")

    def apply_features(self) -> Union[Mesh, Brep]:
        """Apply the features to the (base) geometry.

        Returns
        -------
        Mesh or Brep
            The geometry with features applied.

        """
        raise NotImplementedError

    # ==========================================================================
    # Transformations
    # ==========================================================================

    def transform(self, transformation: Transformation) -> None:
        """Transforms the element.

        Parameters
        ----------
        transformation
            The transformation to be applied.

        """
        if self.transformation:
            self.transformation = transformation * self.transformation
        else:
            self.transformation = transformation

    def transformed(self, transformation: Transformation) -> "Element":
        """Creates a transformed copy of the element.

        Parameters
        ----------
        transformation
            The transformation to be applied to the copy of the element.

        Returns
        -------
        Element
            The transformed copy.

        """
        element: Element = self.copy()
        element.transform(transformation)
        return element

    # ==========================================================================
    # Methods
    # ==========================================================================

    def add_feature(self, feature: Feature) -> None:
        """Add a feature to the list of features of the element.

        Parameters
        ----------
        feature
            A feature

        """
        self._features.append(feature)
        self._invalidate_localgeometry()

    def remove_feature(self, feature: Feature) -> None:
        """Remove a feature and invalidate derived geometry.

        Parameters
        ----------
        feature
            Feature to remove.

        """
        self._features.remove(feature)
        self._invalidate_localgeometry()

    def clear_features(self) -> None:
        """Remove all features and invalidate derived geometry."""
        if self._features:
            self._features.clear()
            self._invalidate_localgeometry()

    def _invalidate_localgeometry(self) -> None:
        """Invalidate feature-evaluated geometry and following stages."""
        model = getattr(self, "model", None)
        if model is None:
            self._clear_geometry_cache(local=True)
        else:
            model._propagate_geometry_invalidation(
                [self],
                include_base=False,
                include_local=True,
            )

    def invalidate_geometry(self, *, include_descendants: bool = False) -> None:
        """Explicitly invalidate cached geometry.

        Use this after mutating the stored geometry or a feature in place,
        because such mutations cannot be detected automatically.

        Parameters
        ----------
        include_descendants
            If ``True``, also invalidate hierarchy descendants. This is needed
            when an in-place change affects their model transformations.

        """
        model = getattr(self, "model", None)
        if model is None:
            self._clear_geometry_cache(base=True)
        else:
            model._propagate_geometry_invalidation(
                [self],
                include_descendants=include_descendants,
                include_base=True,
            )
