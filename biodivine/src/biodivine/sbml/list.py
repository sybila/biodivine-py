"""Typed lists of SBML child elements.

An SBML model keeps its species, reactions and so on in ``listOf…`` elements, and the library
exposes each of them as a typed list. In Python a list is a *sequence*: this class provides the
sequence protocol (``len``, indexing, iteration), the usual mutation methods, and it converts every
item to its Python class on the way out and checks the type of every item on the way in, so a
``Species`` list can only hold species.

:doc:`/sbml/index` is the guide to this module: its object-model section shows a list accessor, an
append, and the ``create_<name>()`` method that creates the ``listOf…`` element.
"""

from __future__ import annotations

from typing import Any, Iterator

from ._convert import register, unwrap, wrap, wrapper_for


class SbmlList:
    """A list of SBML child elements, as a Python sequence.

    The list is a *view* of the document, not a copy: reading an item reads the element, and
    appending or removing an item edits the document. Items are always objects of this package (a
    :class:`~biodivine.sbml.SbmlObject` subclass), and a value of the wrong class is rejected with
    ``TypeError``.
    """

    __slots__ = ("_native",)

    def __init__(self, native: Any) -> None:
        object.__setattr__(self, "_native", native)

    @classmethod
    def _wrap(cls, native: Any) -> "SbmlList":
        """Wraps a native list (the conversion registry's entry point)."""
        return cls(native)

    # -- sequence protocol ---------------------------------------------------------------------

    def __len__(self) -> int:
        return len(self._native)

    def __getitem__(self, index: Any) -> Any:
        if isinstance(index, slice):
            return [wrap(item) for item in list(self._native)[index]]
        return wrap(self._native[index])

    def __setitem__(self, index: int, value: Any) -> None:
        self._native[index] = unwrap(value)

    def __delitem__(self, index: int) -> None:
        del self._native[index]

    def __iter__(self) -> Iterator[Any]:
        return iter([wrap(item) for item in list(self._native)])

    def __contains__(self, value: Any) -> bool:
        return any(item == value for item in self)

    # -- the mutation methods ------------------------------------------------------------------

    def append(self, value: Any) -> None:
        """Appends an object of this list's class."""
        self._native.append(unwrap(value))

    def insert(self, index: int, value: Any) -> None:
        """Inserts an object before ``index``."""
        self._native.insert(index, unwrap(value))

    def pop(self, index: int = -1) -> Any:
        """Removes and returns the object at ``index`` (the last one by default)."""
        return wrap(self._native.pop(index))

    def clear(self) -> None:
        """Removes every item of the list."""
        self._native.clear()

    def remove(self, value: Any) -> None:
        """Removes the first item equal to ``value``.

        Raises:
            ValueError: if the value is not in the list.
        """
        for index, item in enumerate(self):
            if item == value:
                del self._native[index]
                return
        raise ValueError("the value is not in the list")

    @property
    def element(self) -> Any:
        """The ``listOf…`` element that holds the items (an :class:`biodivine.xml_dom.Element`)."""
        return wrap(self._native.element)

    @property
    def item_type(self) -> type:
        """The class of the items of this list."""
        return wrapper_for(self._native[0]) if len(self._native) else self._native.item_type

    def __repr__(self) -> str:
        return f"SbmlList[{self.item_type.__name__}]({len(self)})"

    def __eq__(self, other: object) -> bool:
        if isinstance(other, SbmlList):
            return list(self) == list(other)
        if isinstance(other, list):
            return list(self) == other
        return NotImplemented

    def __bool__(self) -> bool:
        return len(self) > 0


def _register() -> None:
    """Registers the native list class, so a native list is wrapped automatically."""
    import biodivine_sys.sbml as _native

    register(_native.SbmlList, SbmlList)


_register()

__all__ = ["SbmlList"]
