from collections.abc import Mapping
from math import degrees
from typing import Optional

from compas.datastructures import Mesh
from compas.geometry import Box
from compas.geometry import Brep
from compas.geometry import Line
from compas.geometry import Point
from compas.geometry import Polygon
from compas.geometry import Shape
from compas.geometry import Transformation
from compas.tolerance import TOL
from compas_model.attributes import AttributeValue
from compas_model.geometry import is_geometry_empty
from compas_model.geometry.element import element_geometry_bounds
from compas_model.materials import Material

from .element import Element
from .element import Feature


def _inflated(box: Box, factor: float) -> Box:
    if factor <= 0:
        raise ValueError("The inflation factor should be greater than zero.")
    if factor != 1.0:
        box.xsize *= factor
        box.ysize *= factor
        box.zsize *= factor
    return box


class _GeometryElement(Element):
    """Provide spatial queries for elements with evaluated geometry."""

    @property
    def is_empty(self) -> bool:
        """Whether the evaluated geometry has no vertices or topology."""
        return is_geometry_empty(self.final_geometry)

    def compute_aabb(self, inflate: float = 1.0) -> Box:
        geometry = self.final_geometry
        if self.is_empty:
            kind = "mesh" if isinstance(geometry, Mesh) else "polygon" if isinstance(geometry, Polygon) else "BRep"
            raise ValueError(f"An empty {kind} element has no axis-aligned bounding box.")
        return _inflated(element_geometry_bounds(geometry), inflate)

    def compute_obb(self, inflate: float = 1.0) -> Box:
        geometry = self.final_geometry
        if self.is_empty:
            kind = "mesh" if isinstance(geometry, Mesh) else "polygon" if isinstance(geometry, Polygon) else "BRep"
            raise ValueError(f"An empty {kind} element has no oriented bounding box.")
        return _inflated(element_geometry_bounds(geometry, oriented=True), inflate)

    def compute_collision_mesh(self, inflate: float = 1.0) -> Mesh:
        if inflate != 1.0:
            raise NotImplementedError("Inflated collision meshes are not supported; inflate the broad-phase bounds instead.")
        geometry = self.final_geometry
        return geometry.copy() if isinstance(geometry, Mesh) else self.compute_surface_mesh()

    def compute_point(self) -> Point:
        geometry = self.final_geometry
        if isinstance(geometry, Mesh):
            x, y, z = geometry.centroid
            return Point(x, y, z)
        if isinstance(geometry, Shape):
            return geometry.frame.point.copy()
        if isinstance(geometry, Line):
            return geometry.midpoint
        return geometry.centroid.copy()

    def compute_surface_mesh(self, meshsize_min: Optional[float] = None, meshsize_max: Optional[float] = None) -> Mesh:
        geometry = self.final_geometry
        if isinstance(geometry, Mesh):
            return geometry.copy()
        if isinstance(geometry, Shape):
            return geometry.to_polygonal_surface().to_mesh()
        if isinstance(geometry, Polygon):
            return geometry.compute_mesh()
        if isinstance(geometry, Line):
            raise TypeError("A line has no surface mesh.")
        return geometry.to_tessellation(
            linear_deflection=TOL.lineardeflection,
            angular_deflection=degrees(TOL.angulardeflection),
        ).to_mesh()


class MeshElement(_GeometryElement):
    """A context-free element represented by a COMPAS mesh.

    Parameters
    ----------
    geometry
        The mesh in element-local coordinates.
    transformation
        The transformation from element-local to parent coordinates.
    features
        Features applied in order before model transformations and modifiers.
    material
        The element material.
    name
        The element name.
    attributes
        Authored JSON values stored with the element.

    """

    @property
    def __data__(self) -> dict:
        data = super().__data__
        data["geometry"] = self.geometry
        return data

    def __init__(
        self,
        geometry: Mesh,
        transformation: Optional[Transformation] = None,
        features: Optional[list[Feature]] = None,
        material: Optional[Material] = None,
        name: Optional[str] = None,
        *,
        attributes: Mapping[str, AttributeValue] | None = None,
    ) -> None:
        if not isinstance(geometry, Mesh):
            raise TypeError("MeshElement geometry should be a Mesh.")
        super().__init__(geometry=geometry, transformation=transformation, features=features, material=material, name=name, attributes=attributes)

    def compute_base_geometry(self) -> Mesh:
        geometry = self.geometry
        if not isinstance(geometry, Mesh):
            raise TypeError("MeshElement geometry should be a Mesh.")
        return geometry.copy()


class BrepElement(_GeometryElement):
    """A context-free element represented by a native COMPAS BRep.

    The class keeps the BRep representation intact. Surface meshes are created
    only when `surface_mesh` or `collision_mesh` is requested.

    Parameters
    ----------
    geometry
        The BRep in element-local coordinates.
    transformation
        The transformation from element-local to parent coordinates.
    features
        Features applied in order before model transformations and modifiers.
    material
        The element material.
    name
        The element name.
    attributes
        Authored JSON values stored with the element.

    """

    @property
    def __data__(self) -> dict:
        data = super().__data__
        data["geometry"] = self.geometry
        return data

    def __init__(
        self,
        geometry: Brep,
        transformation: Optional[Transformation] = None,
        features: Optional[list[Feature]] = None,
        material: Optional[Material] = None,
        name: Optional[str] = None,
        *,
        attributes: Mapping[str, AttributeValue] | None = None,
    ) -> None:
        if not isinstance(geometry, Brep):
            raise TypeError("BrepElement geometry should be a Brep.")
        super().__init__(geometry=geometry, transformation=transformation, features=features, material=material, name=name, attributes=attributes)

    def compute_base_geometry(self) -> Brep:
        geometry = self.geometry
        if not isinstance(geometry, Brep):
            raise TypeError("BrepElement geometry should be a Brep.")
        return geometry.copy()


class PrimitiveElement(MeshElement):
    """A context-free element represented parametrically by a COMPAS shape.

    Primitive elements evaluate to a mesh. This makes collision, contact, and
    visualization dispatch deterministic without requiring a BRep backend.

    Parameters
    ----------
    primitive
        A COMPAS shape supporting conversion to a mesh.
    transformation
        The transformation from element-local to parent coordinates.
    features
        Mesh features applied in order before model transformations and
        modifiers.
    material
        The element material.
    name
        The element name.
    attributes
        Authored JSON values stored with the element.

    """

    @property
    def __data__(self) -> dict:
        data = super().__data__
        data.pop("geometry")
        data["primitive"] = self.primitive
        return data

    def __init__(
        self,
        primitive: Shape,
        transformation: Optional[Transformation] = None,
        features: Optional[list[Feature]] = None,
        material: Optional[Material] = None,
        name: Optional[str] = None,
        *,
        attributes: Mapping[str, AttributeValue] | None = None,
    ) -> None:
        if not isinstance(primitive, Shape):
            raise TypeError("PrimitiveElement primitive should be a Shape.")
        self.primitive = primitive
        super().__init__(
            geometry=primitive.to_polygonal_surface().to_mesh(),
            transformation=transformation,
            features=features,
            material=material,
            name=name,
            attributes=attributes,
        )

    def compute_base_geometry(self) -> Mesh:
        self._geometry = self.primitive.to_polygonal_surface().to_mesh()
        return super().compute_base_geometry()
