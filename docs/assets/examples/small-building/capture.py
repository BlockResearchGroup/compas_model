"""Regenerate the small building screenshot in COMPAS Desktop."""

from pathlib import Path
from runpy import run_path
from unittest.mock import patch

from PySide6.QtOpenGLWidgets import QOpenGLWidget
from PySide6.QtWidgets import QApplication

from compas_desktop import Viewer

ASSETS = Path(__file__).resolve().parent


def save_screenshot(viewer: Viewer) -> None:
    """Run the example's view and capture the resulting framebuffer."""
    try:
        viewer.window.show()
        QApplication.processEvents()
        viewer.fit_scene()
        QApplication.processEvents()
        viewport = viewer.window.centralWidget()
        if not isinstance(viewport, QOpenGLWidget):
            raise RuntimeError("The COMPAS Desktop OpenGL viewport could not be initialized.")
        image = viewport.grabFramebuffer()
        if image.isNull() or not image.save(str(ASSETS / "small-building.png")):
            raise RuntimeError("Could not save the COMPAS Desktop viewport.")
    finally:
        viewer.window.close()


with patch.object(Viewer, "show", save_screenshot):
    run_path(str(ASSETS / "small_building.py"), run_name="__main__")
