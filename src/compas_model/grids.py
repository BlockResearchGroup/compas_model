"""Labelled three-dimensional grids and persistent placement references."""

from collections.abc import Mapping
from collections.abc import Sequence
from math import isfinite
from typing import Literal
from uuid import UUID

from compas.data import Data
from compas.geometry import Frame

type GridAxis = Literal["u", "v", "w"]
type GridNode = tuple[str, str, str]

_AXES: tuple[GridAxis, GridAxis, GridAxis] = ("u", "v", "w")


class GridPlacement(Data):
    """Reference a node, a span, or a face of a registered grid.

    Parameters
    ----------
    grid_guid
        GUID of the grid that supplies the placement frame.
    nodes
        One node for a node placement, two ordered endpoints for a span, or
        three nodes for a face. Face nodes are the origin corner, then the
        endpoints of the local X and Y sides.

    Notes
    -----
    Create references with `Grid.node`, `Grid.span`, or `Grid.face`.
    Each node is a triple of U, V, and W mark labels.

    """

    def __init__(self, grid_guid: UUID | str, nodes: Sequence[Sequence[str]]) -> None:
        super().__init__()
        keys: list[GridNode] = []
        for node in nodes:
            if isinstance(node, str) or len(node) != 3 or any(not isinstance(label, str) or not label for label in node):
                raise ValueError("A grid node needs three nonempty mark labels in U, V, W order.")
            u, v, w = node
            keys.append((u, v, w))
        if not 1 <= len(keys) <= 3:
            raise ValueError("A grid placement needs one, two, or three nodes.")
        self._grid_guid = str(UUID(str(grid_guid)))
        self._nodes = tuple(keys)

    @property
    def __data__(self) -> dict:
        return {"grid_guid": self.grid_guid, "nodes": self.nodes}

    @property
    def grid_guid(self) -> str:
        """GUID of the referenced grid."""
        return self._grid_guid

    @property
    def nodes(self) -> tuple[GridNode, ...]:
        """Ordered references to grid nodes."""
        return self._nodes


class Grid(Data):
    """Define independently spaced marks along the three axes of a frame.

    Parameters
    ----------
    u, v, w
        Mappings from unique labels to finite distances along the frame's X,
        Y, and Z axes. Each axis needs at least one mark.
    frame
        Grid origin and orientation. Defaults to world XY. When used for a
        model element, the frame is relative to that element's parent.
    name
        Name of the grid.

    Notes
    -----
    Marks are ordered by distance. They may be unevenly spaced, and a single
    mark on an axis is sufficient for a planar or linear layout. To move a
    registered mark and refresh dependent geometry, use `Model.move_grid_mark`.
    All placement frames are rigid and element dimensions belong to their
    geometry or definitions.

    """

    def __init__(
        self,
        u: Mapping[str, float],
        v: Mapping[str, float],
        w: Mapping[str, float],
        *,
        frame: Frame | None = None,
        name: str | None = None,
    ) -> None:
        super().__init__(name=name)
        self._marks: dict[GridAxis, dict[str, float]] = {}
        for axis, marks in zip(_AXES, (u, v, w), strict=True):
            if not marks or any(not isinstance(label, str) or not label for label in marks):
                raise ValueError(f"Grid axis {axis!r} needs nonempty mark labels.")
            if any(isinstance(distance, bool) or not isfinite(distance) for distance in marks.values()):
                raise ValueError(f"Grid axis {axis!r} needs finite distances.")
            if len(set(marks.values())) != len(marks):
                raise ValueError(f"Grid axis {axis!r} needs distinct distances.")
            self._marks[axis] = dict(sorted(marks.items(), key=lambda item: item[1]))
        self._frame = Frame.worldXY() if frame is None else frame.copy()

    @property
    def __data__(self) -> dict:
        return {**{axis: dict(marks) for axis, marks in self._marks.items()}, "frame": self.frame}

    @property
    def frame(self) -> Frame:
        """Copy of the grid frame."""
        return self._frame.copy()

    def marks(self, axis: GridAxis) -> dict[str, float]:
        """Return the marks along an axis in distance order."""
        return dict(self._marks[axis])

    def node(self, u: str, v: str, w: str) -> GridPlacement:
        """Reference a node with its origin and the grid's orientation."""
        return GridPlacement(self.guid, ((u, v, w),))

    def span(self, start: GridNode, end: GridNode) -> GridPlacement:
        """Reference an axis-aligned span from its start toward its end."""
        return GridPlacement(self.guid, (start, end))

    def face(self, corner: GridNode, x_end: GridNode, y_end: GridNode) -> GridPlacement:
        """Reference a rectangular face by a corner and two side endpoints."""
        return GridPlacement(self.guid, (corner, x_end, y_end))

    @staticmethod
    def _span(start: tuple[float, ...], end: tuple[float, ...]) -> tuple[int, float]:
        steps = [(index, b - a) for index, (a, b) in enumerate(zip(start, end, strict=True)) if a != b]
        if len(steps) != 1:
            raise ValueError("Span endpoints must differ along exactly one grid axis.")
        return steps[0]

    def resolve(self, placement: GridPlacement) -> Frame:
        """Resolve a placement into a parent-relative frame.

        Parameters
        ----------
        placement
            Reference to this grid. Spans start at the first node with local X
            pointing toward the second. U and V spans use grid W as their
            up direction. W spans use grid U for local Y. Faces are
            centered and oriented along the two ordered sides.

        Returns
        -------
        Frame
            The rigid placement frame.

        """
        if placement.grid_guid != str(self.guid):
            raise ValueError("The placement references a different grid.")
        coordinates = [tuple(self._marks[axis][label] for axis, label in zip(_AXES, node, strict=True)) for node in placement.nodes]
        start = coordinates[0]
        origin = self._frame.to_world_coordinates(start)
        axes = (self._frame.xaxis, self._frame.yaxis, self._frame.zaxis)
        if len(coordinates) == 1:
            return Frame(origin, axes[0], axes[1])

        i, dx = self._span(start, coordinates[1])
        xaxis = axes[i] if dx > 0 else -axes[i]
        if len(coordinates) == 2:
            yaxis = axes[0] if i == 2 else axes[2].cross(xaxis)
            return Frame(origin, xaxis, yaxis)

        j, dy = self._span(start, coordinates[2])
        if i == j:
            raise ValueError("The sides of a grid face must use different axes.")
        center = origin + axes[i] * (dx / 2) + axes[j] * (dy / 2)
        return Frame(center, xaxis, axes[j] if dy > 0 else -axes[j])

    def _with_moved_mark(self, axis: GridAxis, label: str, distance: float) -> "Grid":
        marks = self._marks[axis]
        if label not in marks:
            raise KeyError(f"Unknown grid mark {label!r} on axis {axis!r}.")
        data = self.__data__
        data[axis][label] = distance
        updated = type(self).__jsonload__(data, guid=str(self.guid), name=self.name)
        if tuple(updated._marks[axis]) != tuple(marks):
            raise ValueError("A grid mark cannot cross another mark on the same axis.")
        return updated
