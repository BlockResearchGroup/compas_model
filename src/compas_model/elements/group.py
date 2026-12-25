from .element import Element


class Group(Element):
    """Class representing a group of elements.

    A group gives its children a common place in the model hierarchy and has
    no geometry of its own.

    """

    @property
    def is_empty(self) -> bool:
        """bool: Groups are geometry-free containers."""
        return True
