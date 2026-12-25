"""Regenerate the example screenshot with the stock COMPAS Desktop viewport."""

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
        if image.isNull() or not image.save(str(ASSETS / "cross-vault.png")):
            raise RuntimeError("Could not save the COMPAS Desktop viewport.")
    finally:
        viewer.window.close()


with patch.object(Viewer, "show", save_screenshot):
    run_path(str(ASSETS / "cross_vault.py"), run_name="__main__")
