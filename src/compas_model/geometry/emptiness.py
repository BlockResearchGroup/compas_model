from compas.datastructures import Mesh
from compas.geometry import Brep
from compas.geometry import Line
from compas.geometry import Polygon
from compas.geometry import Shape

from .element import ElementGeometry


def is_geometry_empty(geometry: ElementGeometry) -> bool:
    """Determine whether model geometry contains no geometric content.

    Parameters
    ----------
    geometry
        Evaluated element geometry.

    Returns
    -------
    bool
        ``True`` if a mesh has no vertices, a BRep has no topology, or a polygon
        has no points.

    Notes
    -----
    Empty geometry is a valid evaluated result, for example when a Boolean
    difference removes an entire target. It is distinct from missing geometry.

    """
    if isinstance(geometry, Mesh):
        return geometry.number_of_vertices() == 0
    if isinstance(geometry, Brep):
        return not geometry.vertices and not geometry.edges and not geometry.faces
    if isinstance(geometry, Polygon):
        return not geometry.points
    if isinstance(geometry, (Line, Shape)):
        return False
    raise TypeError("Geometry emptiness requires a supported element representation.")
