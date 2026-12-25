# ruff: noqa: F401

from .emptiness import is_geometry_empty

from .minkowski2 import minkowski_sum_xy
from .minkowski2 import minkowski_difference_xy

from .gjk2 import is_collision_poly_poly_xy

from .planar_intersection import NonCoplanarRegionsError
from .planar_intersection import intersection_planar_region_planar_region

from .section import SectionClassification
from .section import ClipElementResult
from .section import ClipResult
from .section import SectionElementResult
from .section import SectionRepresentation
from .section import SectionResult

from .mesh_section import clip_mesh_halfspace
from .mesh_section import clip_mesh
from .mesh_section import intersection_mesh_plane
from .mesh_section import reconstruct_planar_regions
from .mesh_section import section_mesh

from .brep_section import intersection_brep_plane
from .brep_section import clip_brep
from .brep_section import section_brep

__all__ = [
    "ClipElementResult",
    "ClipResult",
    "NonCoplanarRegionsError",
    "SectionClassification",
    "SectionElementResult",
    "SectionRepresentation",
    "SectionResult",
    "clip_brep",
    "clip_mesh",
    "clip_mesh_halfspace",
    "intersection_brep_plane",
    "intersection_mesh_plane",
    "intersection_planar_region_planar_region",
    "is_collision_poly_poly_xy",
    "is_geometry_empty",
    "minkowski_difference_xy",
    "minkowski_sum_xy",
    "reconstruct_planar_regions",
    "section_brep",
    "section_mesh",
]


def __getattr__(name: str) -> object:
    """Resolve the old serialized PlanarRegion dtype for decoding."""
    if name == "PlanarRegion":
        from ._legacy import _PlanarRegionReader

        return _PlanarRegionReader
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
