"""Use COMPAS models in the standard Desktop Viewer."""

from typing import TYPE_CHECKING

from compas.scene import Scene
from compas_model.models import Model

if TYPE_CHECKING:
    from compas_desktop import SceneDocument

__all__ = ["model_document"]


def model_document(model: Model) -> "SceneDocument":
    """Create a Desktop document containing a model and its element hierarchy.

    Parameters
    ----------
    model
        The source model retained by the scene document.

    Returns
    -------
    SceneDocument
        A document suitable for the standard Desktop Viewer.

    """
    try:
        from compas_desktop import SceneDocument
        from compas_desktop.plugins import DESKTOP_CONTEXT
    except ModuleNotFoundError as error:
        if error.name not in {"compas_desktop", "PySide6"}:
            raise
        raise ImportError("Model documents require COMPAS Desktop. Install the `viz` extra.") from error

    scene = Scene(name=model.name, context=DESKTOP_CONTEXT)
    scene.add(model, name=model.name)
    return SceneDocument(scene)
