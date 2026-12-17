from .element import Element


class Group(Element):
    """Class representing a group of elements.

    Note that this class does not implement any specific attributes or methods for grouping.
    It only serves as a syntactically cleaner way to represent a collection of elements.

    """

    @property
    def is_empty(self) -> bool:
        """bool: Always `True`, since a group has no geometry of its own.

        Spatial queries such as collisions and contacts therefore skip groups
        and consider only the elements in them.

        """
        return True
