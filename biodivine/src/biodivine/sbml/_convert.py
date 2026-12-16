"""Wrapping and unwrapping between the native SBML module and this package.

The pure-Python layer never exposes a ``biodivine_sys`` object: every method that returns an SBML
object, an issue, a rule or a formula wraps it in the class of this package first, so ``isinstance``
works as expected and the native module stays an implementation detail.

The registry is keyed on the native class, and the wrapper classes register themselves here at import
time (which keeps this module free of imports of its siblings and therefore keeps the package's
import graph acyclic). The wrapper of an object class is looked up by the *name* of its native class
as well, because the native classes of two libraries never share a name and a name lookup is what a
``type(value).__name__``-keyed conversion needs.
"""

from __future__ import annotations

from typing import Any, Dict, Optional

#: ``native class -> Python wrapper class``.
_WRAPPERS: Dict[type, type] = {}

#: ``native class name -> Python wrapper class``, for the lookup by name.
_BY_NAME: Dict[str, type] = {}


def register(native_class: type, wrapper_class: type) -> None:
    """Registers the Python wrapper of a native class."""
    _WRAPPERS[native_class] = wrapper_class
    _BY_NAME[native_class.__name__] = wrapper_class


def wrapper_for(value: Any) -> Optional[type]:
    """The Python wrapper class of a value, or ``None`` when the value is not a native object."""
    if isinstance(value, type):
        return _WRAPPERS.get(value)
    wrapper = _WRAPPERS.get(type(value))
    if wrapper is not None:
        return wrapper
    return _BY_NAME.get(type(value).__name__)


def wrap(value: Any) -> Any:
    """Wraps a native value in its Python class.

    An SBML object becomes the class of this package; an XML DOM node, element, name or document
    becomes the class of :mod:`biodivine.xml_dom` (the two libraries share the native XML classes, so
    the element of an SBML object is an XML DOM element and nothing else); a plain value (``str``,
    ``int``, ``bool``, ``float``, ``None``) is returned unchanged.
    """
    if value is None:
        return None
    wrapper = wrapper_for(value)
    if wrapper is not None:
        return wrapper._wrap(value)  # type: ignore[attr-defined]
    # The XML DOM layer knows its own classes; asking it keeps one element class across the package.
    # It rejects plain values, which are returned as they are.
    from biodivine.xml_dom import _convert as _xml_convert

    try:
        return _xml_convert.wrap(value)
    except TypeError:
        return value


def wrap_list(value: Any) -> Any:
    """Wraps every item of a native list (a ``SbmlList`` or a plain sequence)."""
    if value is None:
        return None
    return [wrap(item) for item in value]


def unwrap(value: Any) -> Any:
    """Returns the native object behind a wrapper of this package.

    A :class:`~biodivine.sbml.Document` is unwrapped to the *XML* document it holds, because that is
    what the constructors of the object classes take: an object is created in a document, and the
    XML document is the handle that says which one.

    Raises:
        TypeError: if the value is not a wrapper of this package.
    """
    native = getattr(value, "_native", None)
    if native is None:
        # A value of the XML DOM layer (an element, a node, a name, a document) is unwrapped by that
        # layer: the two libraries share the native XML types, so an element of one is an element of
        # the other.
        from biodivine.xml_dom import _convert as _xml_convert

        for unwrap_value in (
            _xml_convert.unwrap_element,
            _xml_convert.unwrap_document,
            _xml_convert.unwrap_node,
            _xml_convert.unwrap_name,
        ):
            try:
                return unwrap_value(value)
            except TypeError:
                continue
        raise TypeError(
            f"expected an object of this package (for example a Model, a Species or a Document) "
            f"or an XML DOM value, got {type(value).__name__}"
        )
    # A document wrapper is unwrapped to its XML document, which is what a constructor takes.
    from .document import Document

    if isinstance(value, Document):
        return native.element.document()
    return native


def unwrap_optional(value: Any) -> Any:
    """Like :func:`unwrap`, but passes ``None`` through."""
    return None if value is None else unwrap(value)


def is_wrapped(value: Any) -> bool:
    """Whether a value is an object of this package rather than a native one."""
    return type(value).__module__.startswith("biodivine.")
