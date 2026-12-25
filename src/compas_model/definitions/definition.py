"""Shared, serializable element definitions."""

from functools import cached_property

from compas.data import Data
from compas_model.geometry.element import ElementGeometry


class ElementDefinition(Data):
    """Define the reusable, unplaced geometry of an element.

    Definitions store their parameters as COMPAS data. A model updates them
    through `Model.update_definition` so all referencing instances are
    invalidated together.

    """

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
