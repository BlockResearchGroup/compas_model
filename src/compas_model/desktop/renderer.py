"""Drawing operations for Model scene objects in COMPAS Desktop."""

from dataclasses import replace
from itertools import pairwise
from typing import cast
from weakref import WeakKeyDictionary

import numpy as np
from numpy.typing import NDArray

from compas.colors import ColorDict
from compas.datastructures import Mesh
from compas.geometry import Line
from compas.geometry import Polygon
from compas.geometry import Shape
from compas.geometry import triangulate_polygon
from compas.linalg import transform_points
from compas.scene import PlanarRegionObject
from compas.scene import Scene
from compas.scene import SceneObject
from compas.scene import register_scene_operation
from compas_desktop.plugins import DESKTOP_CONTEXT
from compas_desktop.rendering import ComponentDrawing
from compas_desktop.rendering import ObjectDrawing
from compas_desktop.rendering import Primitive
from compas_desktop.rendering.polygon_renderer import draw_polygon
from compas_model.elements import Element
from compas_model.elements import Group
from compas_model.geometry import is_geometry_empty
from compas_model.geometry.element import ElementGeometry
from compas_model.scene import ContactObject
from compas_model.scene import ElementObject
from compas_model.scene import ModelObject

type Positions = NDArray[np.float64]
type Channels = tuple[Positions, Positions, Positions]

_CHANNELS: WeakKeyDictionary[Element, tuple[int, bool, Channels]] = WeakKeyDictionary()


def register_desktop_operations() -> None:
    """Register Model, Element, and Contact handlers through Core Scene."""
    for object_type in (ModelObject, ElementObject):
        register_scene_operation(DESKTOP_CONTEXT, object_type, "draw", _draw)
        register_scene_operation(DESKTOP_CONTEXT, object_type, "clear", _clear)
    register_scene_operation(DESKTOP_CONTEXT, ContactObject, "draw", _draw_contact)
    register_scene_operation(DESKTOP_CONTEXT, ContactObject, "clear", _clear)


def _draw_contact(scene: Scene | None, target: SceneObject, runtime: object | None) -> list[ObjectDrawing]:
    """Draw the contact region using the stock planar fill and perimeter."""
    if not isinstance(target, ContactObject):
        raise TypeError("Desktop contact drawing requires a ContactObject.")
    region_object = PlanarRegionObject(
        item=target.contact.region,
        color=target.color,
        transformation=target.worldtransformation,
        show_fill=target.show_fill,
        show_boundary=target.show_boundary,
        boundarycolor=target.boundarycolor,
        boundarywidth=target.boundarywidth,
    )
    drawing = draw_polygon(region_object)

    def outline() -> ComponentDrawing | None:
        batch = drawing.face_outline() if drawing.face_outline is not None else None
        return replace(batch, guid=target.guid) if batch is not None else None

    components = tuple(replace(batch, guid=target.guid) for batch in drawing.components)
    return [replace(drawing, components=components, face_outline=outline if drawing.face_outline is not None else None)]


def _draw(scene: Scene | None, target: SceneObject, runtime: object | None) -> list[ObjectDrawing]:
    """Draw model members with their occurrence GUIDs as picking owners."""
    if isinstance(target, ModelObject):
        return [ObjectDrawing(np.empty((0, 6), dtype=np.float32), ())]
    if not isinstance(target, ElementObject):
        raise TypeError("Desktop model drawing requires a ModelObject or ElementObject.")
    element = target.element
    if isinstance(element, Group):
        return [ObjectDrawing(np.empty((0, 6), dtype=np.float32), ())]

    faces, edges, points = _element_positions(element, target.show_faces)
    transform = target.worldtransformation
    faces = transform_points(faces, transform, use_numpy=True)
    edges = transform_points(edges, transform, use_numpy=True)
    points = transform_points(points, transform, use_numpy=True)

    components: list[ComponentDrawing] = []
    edge_batch = None
    if len(edges) and target.edgewidth > 0:
        edge_batch = ComponentDrawing(target.guid, Primitive.LINES, _rows(edges, cast(ColorDict, target.edgecolor)), target.edgewidth)
        if target.show_edges:
            components.append(edge_batch)
    if len(points) and target.show_vertices and target.vertexsize > 0:
        components.append(ComponentDrawing(target.guid, Primitive.POINTS, _rows(points, cast(ColorDict, target.vertexcolor)), target.vertexsize))
    snap_points = (points.astype(np.float32),) if len(points) and (len(faces) or components) else ()
    outline = (lambda: edge_batch) if edge_batch is not None and target.show_faces and not target.show_edges else None
    return [ObjectDrawing(_rows(faces, cast(ColorDict, target.facecolor)), tuple(components), face_outline=outline, snap_points=snap_points)]


def _clear(scene: Scene, target: SceneObject, runtime: object | None, resources: tuple[object, ...]) -> None:
    """Release cached coordinates for an element occurrence."""
    if isinstance(target, ElementObject):
        _CHANNELS.pop(target.element, None)


def _rows(points: NDArray[np.floating], colors: ColorDict) -> NDArray[np.float32]:
    """Pack positions and the channel color into Desktop drawing rows."""
    return np.column_stack((points, np.broadcast_to(colors.default.rgb, points.shape))).astype(np.float32)


def _element_positions(element: Element, show_faces: bool) -> Channels:
    """Reuse tessellation until the element geometry or requested faces change."""
    version = element.geometry_revision
    entry = _CHANNELS.get(element)
    if entry is not None and entry[:2] == (version, show_faces):
        return entry[2]
    geometry = element.final_geometry if getattr(element, "model", None) is not None else element.local_geometry
    channels = _positions(geometry, show_faces)
    _CHANNELS[element] = (version, show_faces, channels)
    return channels


def _positions(geometry: ElementGeometry, show_faces: bool) -> Channels:
    """Extract separate triangle, source edge, and point channels."""
    if is_geometry_empty(geometry):
        empty = _xyz([])
        return empty, empty, empty
    if isinstance(geometry, Line):
        points = _xyz([list(geometry.start), list(geometry.end)])
        return _xyz([]), points, points
    if isinstance(geometry, Shape):
        geometry = geometry.to_polygonal_surface().to_mesh()
    elif isinstance(geometry, Polygon):
        geometry = geometry.compute_mesh()
    if isinstance(geometry, Mesh):
        coordinates = {key: geometry.vertex_attributes(key, "xyz") for key in geometry.vertices()}
        faces = []
        if show_faces:
            for key in geometry.faces():
                polygon = [coordinates[vertex] for vertex in geometry.face_vertices(key)]
                faces.extend(polygon[index] for triangle in triangulate_polygon(polygon) for index in triangle)
        edges = [coordinates[vertex] for edge in geometry.edges() for vertex in edge]
        points = list(coordinates.values())
        return _xyz(faces), _xyz(edges), _xyz(points)

    tessellation = geometry.to_tessellation()
    vertices = _xyz(tessellation.vertices)
    indices = np.asarray(tessellation.triangles, dtype=np.intp).ravel() if show_faces else []
    edges = [point for path in tessellation.polylines for segment in pairwise(path) for point in segment]
    return vertices[indices], _xyz(edges), _xyz([list(point) for point in geometry.points or []])


def _xyz(points: object) -> Positions:
    """Normalize coordinate rows, including empty channels."""
    return np.asarray(points, dtype=np.float64).reshape(-1, 3)
