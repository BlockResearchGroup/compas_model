"""Shared, serializable element definitions."""

from collections.abc import Mapping
from copy import deepcopy
from functools import cached_property
from typing import Any
from typing import Self

from compas.data import Data
from compas_model.attributes import Attributes
from compas_model.attributes import AttributeValue
from compas_model.attributes import _checked_schema
from compas_model.geometry.element import ElementGeometry


class ElementDefinition(Data):
    """Define the reusable, unplaced geometry of an element.

    Definitions store their geometry parameters and an optional schema for
    instance attributes as COMPAS data.

    Parameters
    ----------
    name
        Human-readable definition name.
    attribute_schema
        Optional JSON Schema Draft 2020-12 for the attributes of instances.

    Notes
    -----
    Subclasses provide their geometry constructor arguments through
    `parameters`. Use `Model.update_definition` to replace those parameters
    and invalidate all referencing instances.

    """

    def __init__(self, name: str | None = None, *, attribute_schema: Mapping[str, AttributeValue] | None = None) -> None:
        super().__init__(name=name)
        self.attribute_schema = attribute_schema

    @property
    def __data__(self) -> dict[str, object]:
        data = dict(self.parameters)
        if self._attribute_schema is not None:
            data["attribute_schema"] = self.attribute_schema
        return data

    @classmethod
    def __from_data__(cls, data: dict[str, Any]) -> Self:
        parameters = dict(data)
        schema = parameters.pop("attribute_schema", None)
        definition = super().__from_data__(parameters)
        definition.attribute_schema = schema
        return definition

    @property
    def parameters(self) -> Mapping[str, object]:
        """Return the constructor parameters that define the geometry."""
        raise NotImplementedError

    @property
    def attribute_schema(self) -> Attributes | None:
        """Return a detached copy of the schema for instance attributes.

        Assign a schema to validate and replace it. Assign `None` to remove it.

        """
        return deepcopy(self._attribute_schema)

    @attribute_schema.setter
    def attribute_schema(self, schema: Mapping[str, AttributeValue] | None) -> None:
        self._attribute_schema = _checked_schema(schema) if schema is not None else None

    def create_geometry(self) -> ElementGeometry:
        """Return independently editable geometry in definition coordinates.

        Returns
        -------
        ElementGeometry
            A copy of the definition's computed source geometry.

        """
        return self._base_geometry.copy()

    @cached_property
    def _base_geometry(self) -> ElementGeometry:
        """Cache the source geometry shared by instances."""
        return self.compute_geometry()

    def compute_geometry(self) -> ElementGeometry:
        """Compute the source geometry from the definition parameters.

        Returns
        -------
        ElementGeometry
            Geometry in definition coordinates.

        """
        raise NotImplementedError
