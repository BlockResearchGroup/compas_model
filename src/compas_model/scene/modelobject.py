from collections.abc import Iterator
from typing import cast

from compas.datastructures import TreeNode
from compas.geometry import Transformation
from compas.scene import Group
from compas.scene import SceneObject
from compas.scene import get_sceneobject_cls
from compas.typing import RealNumber
from compas_model.elements import Group as ElementGroup
from compas_model.models import Model
from compas_model.models.elementtree import ElementNode

from .contactobject import ContactObject
from .elementobject import ElementGroupObject
from .elementobject import ElementObject


class ModelObject(SceneObject):
    """Represent a model as a stable container in a scene.

    Adding a model places its element hierarchy, grids used for placements,
    and computed contacts in separate child groups.

    """

    @property
    def model(self) -> Model:
        """Model: The represented model."""
        return cast(Model, self.item)

    def create_child_objects(self) -> Iterator[tuple[SceneObject, SceneObject]]:
        """Yield element, grid, and contact occurrences in insertion order."""
        model = self.model
        root = model.tree.root
        if root is None:
            return
        elements = Group("Elements")
        yield elements, self
        parents: dict[TreeNode, SceneObject] = {root: elements}
        grid_transformations: dict[tuple[str, tuple[RealNumber, ...]], Transformation] = {}
        for node in root.traverse():
            if isinstance(node, ElementNode):
                if node.parent is None:
                    raise ValueError("A model element is missing its parent.")
                element = node.element
                object_type = ElementGroupObject if isinstance(element, ElementGroup) else ElementObject
                occurrence = object_type(item=model, element_guid=str(element.guid), name=element.name)
                parent = parents[node.parent]
                parents[node] = occurrence
                yield occurrence, parent

                placement = model.placement_of(element)
                if placement is not None:
                    # The grid is evaluated in the element parent's coordinates.
                    element_parent = element.parent
                    transformation = element_parent.modeltransformation if element_parent is not None else model.transformation or Transformation()
                    grid_transformations.setdefault((placement.grid_guid, tuple(transformation.list)), transformation)

        if grid_transformations:
            grids = Group("Grids")
            yield grids, self
            for (guid, _), transformation in grid_transformations.items():
                grid = model.grid_by_guid(guid)
                grid_object_type = get_sceneobject_cls(grid)
                yield grid_object_type(item=grid, transformation=transformation.copy()), grids

        records = [record for record in model.contact_records() if record.contacts]
        if records:
            contacts = Group("Contacts", show=False)
            yield contacts, self
            for record in records:
                a = model.element_by_guid(record.element_a).name
                b = model.element_by_guid(record.element_b).name
                for index, contact in enumerate(record.contacts, start=1):
                    contact_object = ContactObject(
                        item=model,
                        record_guid=str(record.guid),
                        contact_guid=str(contact.guid),
                        name=f"{a} / {b} ({index})",
                        color="#D95144",
                    )
                    yield contact_object, contacts
