"""COMPAS plugin implementations provided by :mod:`compas_model`."""

from compas.plugins import plugin


@plugin(category="factories")
def register_scene_objects() -> None:
    """Register stable scene-object types for models, elements, and contacts."""
    from compas.scene import register_sceneobject_type
    from compas_model.elements import Element
    from compas_model.elements import Group
    from compas_model.interactions import Contact
    from compas_model.models import Model
    from compas_model.scene import ContactObject
    from compas_model.scene import ElementGroupObject
    from compas_model.scene import ElementObject
    from compas_model.scene import ModelObject

    register_sceneobject_type(Contact, ContactObject)
    register_sceneobject_type(Element, ElementObject)
    register_sceneobject_type(Group, ElementGroupObject)
    register_sceneobject_type(Model, ModelObject)


@plugin(category="factories", requires=["compas_desktop"])
def register_scene_operations() -> None:
    """Register Desktop drawing for the package's scene objects."""
    from compas_model.desktop.renderer import register_desktop_operations

    register_desktop_operations()


__all__ = ["register_scene_objects", "register_scene_operations"]
