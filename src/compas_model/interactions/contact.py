from typing import Self

from compas.data import Data
from compas.datastructures import Mesh
from compas.geometry import Brep
from compas.geometry import Frame
from compas.geometry import PlanarRegion
from compas.geometry import Point
from compas.geometry import Polygon
from compas.plugins import PluginNotInstalledError
from compas.tolerance import TOL


class Contact(Data):
    """Class representing a planar contact between two elements.

    Parameters
    ----------
    region
        The computed contact region, including its exterior and holes.
    name
        A human-readable name.
    frame
        The oriented contact frame on the region plane. By default, derive
        it from the Core plane.

    Warnings
    --------
    The definition of contact surfaces is under active development and may change frequently.

    """

    @property
    def __data__(self) -> dict:
        return {
            "name": self.name,
            "region": self.region,
            "frame": self.frame,
        }

    def __init__(self, region: PlanarRegion, name: str | None = None, *, frame: Frame | None = None) -> None:
        if not isinstance(region, PlanarRegion):
            raise TypeError("Contact region should be a PlanarRegion.")
        super().__init__(name=name)
        self._region = region
        if frame is None:
            frame = getattr(region, "_legacy_contact_frame", None)
        self._set_frame(Frame.from_plane(region.plane) if frame is None else frame)
        self._mesh = None
        self._brep = None

    def _set_frame(self, frame: Frame) -> None:
        """Store an oriented frame on the contact plane."""
        plane = self.region.plane
        if not TOL.is_zero(plane.distance_to_point(frame.point)) or not TOL.is_close(plane.normal.dot(frame.zaxis), 1.0):
            raise ValueError("The contact frame must match the oriented plane of its region.")
        self._frame = frame

    @classmethod
    def _from_computed_region(cls, region: PlanarRegion, frame: Frame) -> Self:
        """Preserve the region-only constructor contract of custom contacts."""
        contact = cls(region)
        contact._set_frame(frame)
        return contact

    @property
    def region(self) -> PlanarRegion:
        """PlanarRegion: The authoritative planar contact geometry."""
        return self._region

    @property
    def polygon(self) -> Polygon:
        """Polygon: The exterior boundary of the contact region."""
        return self.region.outer

    @property
    def geometry(self) -> PlanarRegion:
        """PlanarRegion: The complete contact region, including holes."""
        return self.region

    @property
    def points(self) -> list[Point]:
        return self.polygon.points

    @property
    def holes(self) -> list[Polygon]:
        """list[Polygon]: The interior boundaries of the contact region."""
        return self.region.holes

    @property
    def frame(self) -> Frame:
        """Frame: The oriented frame of the contact region."""
        return self._frame

    @property
    def mesh(self) -> Mesh:
        if self._mesh is None:
            self._mesh = self.region.to_mesh()
        return self._mesh

    @property
    def brep(self) -> Brep:
        """The contact region represented as a core COMPAS BRep.

        Raises
        ------
        ImportError
            If the installed COMPAS geometry backend cannot construct the BRep.

        """
        if self._brep is None:
            try:
                self._brep = Brep.from_polygon(self.polygon, holes=self.holes)
            except PluginNotInstalledError as error:
                raise ImportError("Contact BRep conversion requires a COMPAS geometry backend that implements Brep.from_polygon.") from error
        return self._brep

    @property
    def size(self) -> float:
        return self.region.area
