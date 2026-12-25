from importlib.util import find_spec

import pytest

from compas.geometry import Box
from compas.geometry import Brep
from compas.plugins import PluginNotInstalledError


@pytest.fixture(scope="session")
def require_coal() -> None:
    if find_spec("coal") is None:
        pytest.skip("This test requires the optional Coal runtime.")


@pytest.fixture(scope="session")
def brep_available() -> bool:
    """Probe BRep construction through COMPAS geometry."""
    try:
        Brep.from_box(Box(1))
    except PluginNotInstalledError:
        return False
    return True


@pytest.fixture(scope="session")
def require_brep(brep_available: bool) -> None:
    if not brep_available:
        pytest.skip("This test requires a COMPAS BRep geometry backend.")


@pytest.fixture(scope="session")
def require_brep_distance(require_brep: None) -> None:
    brep = Brep.from_box(Box(1))
    assert brep.distance_to_brep(brep) == 0.0
