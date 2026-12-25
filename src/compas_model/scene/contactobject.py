"""Backend-neutral scene representation of a computed contact."""

from typing import Any

from compas.colors import Color
from compas.scene import SceneObject
from compas.scene import SceneStateField
from compas.scene.descriptors.color import ColorAttribute
from compas_model.interactions import Contact
from compas_model.interactions import ContactRecord
from compas_model.models import Model


class ContactObject(SceneObject):
    """Display a contact directly or resolve it inside its owning model.

    Parameters
    ----------
    item
        A standalone Contact or the Model owning its contact record.
    record_guid
        The record GUID for a model-owned contact.
    contact_guid
        The GUID of one contact within the record.
    show_fill
        Whether to fill the contact area.
    show_boundary
        Whether to draw the exterior and hole boundaries.
    boundarycolor
        Boundary color. By default, use the contrast color.
    boundarywidth
        Boundary stroke width in logical pixels.
    **kwargs
        Base scene-object settings.

    """

    boundarycolor = ColorAttribute(inherit="contrastcolor")
    __scene_state_namespace__ = "compas_model.scene.ContactObject"
    __scene_state_fields__ = (
        SceneStateField("record_guid", (str, type(None)), default=None, required=False, omit_default=True),
        SceneStateField("contact_guid", (str, type(None)), default=None, required=False, omit_default=True),
        SceneStateField("show_fill", bool, default=True, required=False, editable=True),
        SceneStateField("show_boundary", bool, default=True, required=False, editable=True),
        SceneStateField("boundarycolor", (Color, type(None)), default=None, required=False, editable=True),
        SceneStateField("boundarywidth", (int, float), default=1.0, required=False, editable=True),
    )

    def __init__(
        self,
        item: Contact | Model | None = None,
        *,
        record_guid: str | None = None,
        contact_guid: str | None = None,
        show_fill: bool = True,
        show_boundary: bool = True,
        boundarycolor: Color | None = None,
        boundarywidth: float = 1.0,
        **kwargs: Any,
    ) -> None:
        if (record_guid is None) != (contact_guid is None):
            raise ValueError("A model-owned contact requires both record and contact GUIDs.")
        if item is not None and isinstance(item, Model) != (record_guid is not None):
            raise ValueError("Record and contact GUIDs are required for Model bindings.")
        super().__init__(item=item, **kwargs)
        self.record_guid = record_guid
        self.contact_guid = contact_guid
        self.show_fill = show_fill
        self.show_boundary = show_boundary
        self.boundarycolor = boundarycolor
        self.boundarywidth = boundarywidth

    @property
    def contact_record(self) -> ContactRecord | None:
        """The owning record when the scene item is a Model."""
        item = self.item
        if isinstance(item, Model) and self.record_guid is not None:
            return item.contact_record_by_guid(self.record_guid)
        if isinstance(item, Contact) and self.record_guid is None:
            return None
        raise TypeError("A contact occurrence requires a Contact or a Model with a contact record GUID.")

    @property
    def contact(self) -> Contact:
        """The contact whose region and frame are displayed."""
        record = self.contact_record
        if record is None and isinstance(item := self.item, Contact):
            return item
        if record is not None:
            for contact in record.contacts:
                if str(contact.guid) == self.contact_guid:
                    return contact
        raise KeyError(self.contact_guid)
