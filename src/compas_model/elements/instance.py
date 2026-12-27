"""Placed instances of reusable element definitions."""

from collections.abc import Mapping
from collections.abc import Sequence
from uuid import UUID

from compas.geometry import Transformation
from compas_model.attributes import AttributeValue
from compas_model.definitions import ElementDefinition
from compas_model.geometry.element import ElementGeometry
from compas_model.materials import Material

from .element import Feature
from .generic import _GeometryElement


class ElementInstance(_GeometryElement):
    """Place a shared definition in a model with its own element identity.

    Parameters
    ----------
    definition_guid
        GUID of a definition stored in the owning Model.
    transformation
        Placement relative to the parent element.
    features
        Features applied locally to this instance.
    material
        Material or stored material GUID for this instance.
    name
        Instance name.
    attributes
        Authored JSON values stored with the instance.

    """

    @property
    def __data__(self) -> dict:
        """Store the definition reference and the instance-specific data."""
        return {**super().__data__, "definition_guid": self.definition_guid}

    def __init__(
        self,
        definition_guid: UUID | str,
        *,
        transformation: Transformation | None = None,
        features: Sequence[Feature] | None = None,
        material: Material | str | None = None,
        name: str | None = None,
        attributes: Mapping[str, AttributeValue] | None = None,
    ) -> None:
        super().__init__(transformation=transformation, features=features, name=name, attributes=attributes)
        self._definition_guid = str(UUID(str(definition_guid)))
        if material is not None:
            self.material = material

    @property
    def definition_guid(self) -> str:
        """GUID of the shared definition, independent of this element's GUID."""
        return self._definition_guid

    @property
    def definition(self) -> ElementDefinition:
        """Resolve the current definition through the owning Model."""
        model = self.model
        if model is None:
            raise ValueError("Add the instance to a model before resolving its definition.")
        return model.definition_by_guid(self.definition_guid)

    @property
    def geometry(self) -> ElementGeometry:
        """Source geometry in instance coordinates, before local features."""
        return self.base_geometry

    @geometry.setter
    def geometry(self, geometry: ElementGeometry) -> None:
        raise AttributeError("Use Model.update_definition to edit shared geometry or add a feature to edit this instance.")

    def compute_base_geometry(self) -> ElementGeometry:
        """Generate the instance's source geometry from its definition."""
        return self.definition.create_geometry()
