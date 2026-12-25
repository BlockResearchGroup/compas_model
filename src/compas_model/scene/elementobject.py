from collections.abc import Mapping
from typing import Any

from compas.colors import Color
from compas.colors import ColorDict
from compas.colors.color import ColorInput
from compas.scene import Group as SceneGroup
from compas.scene import SceneObject
from compas.scene import SceneStateField
from compas.scene.descriptors.colordict import ColorDictAttribute
from compas_model.elements import Element
from compas_model.models import Model

type _ColorSpec = Mapping[Any, ColorInput] | Color | ColorDict | None


class ElementObject(SceneObject):
    """Represent an element and its presentation in a scene.

    Parameters
    ----------
    element_guid
        Member GUID when the bound scene item is the owning Model.
    vertexcolor
        Vertex colors.
    edgecolor
        Edge colors.
    facecolor
        Face colors.
    vertexsize
        The size of the vertices.
    edgewidth
        The width of the edges.
    show_vertices
        Flag for showing or hiding the vertices.
    show_edges
        Flag for showing or hiding the edges.
    show_faces
        Flag for showing or hiding the faces.
    **kwargs
        Additional keyword arguments for the base scene object.

    """

    vertexcolor = ColorDictAttribute(inherit="vertexcontrastcolor")
    edgecolor = ColorDictAttribute(inherit="contrastcolor")
    facecolor = ColorDictAttribute(inherit="color")
    __scene_state_namespace__ = "compas_model.scene.ElementObject"
    __scene_state_fields__ = (
        SceneStateField("element_guid", (str, type(None)), default=None, required=False, omit_default=True),
        SceneStateField("vertexcolor", ColorDict, required=False, editable=True),
        SceneStateField("edgecolor", ColorDict, required=False, editable=True),
        SceneStateField("facecolor", ColorDict, required=False, editable=True),
        SceneStateField("vertexsize", (int, float), default=1.0, required=False, editable=True),
        SceneStateField("edgewidth", (int, float), default=1.0, required=False, editable=True),
        SceneStateField("show_vertices", bool, default=False, required=False, editable=True),
        SceneStateField("show_edges", bool, default=True, required=False, editable=True),
        SceneStateField("show_faces", bool, default=True, required=False, editable=True),
    )

    def __init__(
        self,
        vertexcolor: _ColorSpec = None,
        edgecolor: _ColorSpec = None,
        facecolor: _ColorSpec = None,
        vertexsize: float = 1.0,
        edgewidth: float = 1.0,
        show_vertices: bool = False,
        show_edges: bool = True,
        show_faces: bool = True,
        element_guid: str | None = None,
        **kwargs: Any,
    ) -> None:
        super().__init__(**kwargs)

        self.element_guid = element_guid
        self.vertexcolor = vertexcolor
        self.edgecolor = edgecolor
        self.facecolor = facecolor
        self.vertexsize = vertexsize
        self.edgewidth = edgewidth
        self.show_vertices = show_vertices
        self.show_edges = show_edges
        self.show_faces = show_faces

    @property
    def element(self) -> Element:
        """Element: The represented element."""
        item = self.item
        if isinstance(item, Model) and self.element_guid is not None:
            return item.element_by_guid(self.element_guid)
        if isinstance(item, Element) and self.element_guid is None:
            return item
        raise TypeError("An element occurrence requires an Element or a Model with an element GUID.")


class ElementGroupObject(ElementObject, SceneGroup):
    """Keep a model group bound to its element and use standard scene-group behavior."""
