"""The Python classes of the SBML object model.

Every SBML object type of the library has a class here, and every class is built from
``_generated.py``: the data file says which of a native class's members are attribute accessors,
children, lists and methods, and this module turns that into properties and methods of the Python
class. Nothing is hand-written per accessor, so a class or an accessor the bindings expose cannot be
missing from this layer (``python scripts/gen_sbml_module.py --check`` fails when the data is stale,
and the test suite runs it).

The three shapes a user sees:

* an **attribute** is a property: ``species.id`` reads it and ``species.id = "s"`` writes it
  (``species.id = None`` removes the attribute from the document);
* a **child** is a property that returns the child object or ``None``, plus a ``create_<name>()``
  method that creates it when it is absent;
* a **list** is a property that returns an :class:`~biodivine.sbml.SbmlList` (or ``None`` when the
  ``listOf…`` element is absent), plus a ``create_<name>()`` method that creates the list.

:doc:`/sbml/index` is the guide to this module: it shows the three shapes on a real document.
"""

from __future__ import annotations

from typing import Any, Dict, List

import biodivine_sys.sbml as _native

from . import _generated
from ._convert import register, unwrap, wrap
from .list import SbmlList


class SbmlObject:
    """The base class of every SBML object: one element of a document, as a typed view.

    An object of this class holds a native object; the class itself is never returned to a user, only
    its typed subclasses are. Every subclass exposes the accessors of the SBML object type it stands
    for, plus the members below.
    """

    __slots__ = ("_native",)

    def __init__(self, native: Any) -> None:
        object.__setattr__(self, "_native", native)

    @classmethod
    def _wrap(cls, native: Any) -> "SbmlObject":
        """Wraps a native object of this class's type (the conversion registry's entry point)."""
        return cls(native)

    @property
    def element(self) -> Any:
        """The XML element of this object: the escape hatch to the raw document.

        The element is an :class:`biodivine.xml_dom.Element`, so the whole XML DOM API is available
        on it (attributes, children, text, namespaces).
        """
        return wrap(self._native.element)

    @property
    def sbml_root(self) -> Any:
        """The :class:`~biodivine.sbml.Document` this object belongs to.

        An object is a view of one element of one document, so this is how an object reaches the
        document it was read from (for example to validate it or to create another object in it).
        """
        return wrap(self._native.sbml_root)

    def is_element(self) -> bool:
        """Whether the underlying element is a valid element of this type."""
        return self._native.is_element()

    def __repr__(self) -> str:
        identifier = getattr(self, "id", None)
        if identifier is None:
            return f"{type(self).__name__}()"
        return f"{type(self).__name__}(id={identifier!r})"

    def __eq__(self, other: object) -> bool:
        """Two objects are equal when they are views of the same element."""
        if not isinstance(other, SbmlObject):
            return NotImplemented
        return self._native.element == other._native.element

    def __hash__(self) -> int:
        return hash(str(self._native.element))


def _docstring(native_class: Any, name: str, fallback: str) -> str:
    """The docstring of a native accessor, which the native class carries as its member's doc."""
    member = getattr(native_class, name, None)
    text = getattr(member, "__doc__", None)
    return text or fallback


def _attribute(native_class: Any, name: str) -> property:
    """A property that reads and writes one attribute of the underlying element."""

    def getter(self: SbmlObject) -> Any:
        return wrap(getattr(self._native, name))

    def setter(self: SbmlObject, value: Any) -> None:
        setattr(self._native, name, value)

    return property(
        getter,
        setter,
        doc=_docstring(native_class, name, f"The `{name}` attribute of this object."),
    )


def _child(native_class: Any, name: str) -> property:
    """A property that reads one child object of the underlying element."""

    def getter(self: SbmlObject) -> Any:
        return wrap(getattr(self._native, name))

    return property(
        getter,
        doc=_docstring(
            native_class, name, f"The `{name}` child of this object, or `None` when it is absent."
        ),
    )


def _list(native_class: Any, name: str) -> property:
    """A property that reads one list of child objects of the underlying element."""

    def getter(self: SbmlObject) -> Any:
        native = getattr(self._native, name)
        return None if native is None else SbmlList(native)

    return property(
        getter,
        doc=_docstring(
            native_class,
            name,
            f"The `{name}` child of this object as a list, or `None` when the `listOf…` element is "
            f"absent. Use `create_{name}()` to create the list.",
        ),
    )


def _creation(name: str) -> Any:
    """The ``create_<name>()`` method that creates a child (or a child list) and returns it."""

    def create(self: SbmlObject) -> Any:
        return wrap(getattr(self._native, f"create_{name}")())

    create.__doc__ = (
        f"Creates the `{name}` child of this object if it does not exist, and returns it.\n\n"
        f"The element is written with the namespace it needs, so creating the first item of a "
        f"package list declares that package in the document."
    )
    return create


def _is_wrapper(value: Any) -> bool:
    """Whether a value is a wrapper of this package or of the XML DOM layer.

    Both are unwrapped before a native call: the XML DOM values because the two libraries share the
    native XML types, the objects of this package because every native method takes native values.
    """
    if hasattr(value, "_native"):
        return True
    return type(value).__module__.startswith("biodivine.xml_dom")


def _convert_arguments(args: Any, kwargs: Any) -> Any:
    """Unwraps the arguments of a call, so a native method receives native values."""
    converted = [unwrap(value) if _is_wrapper(value) else value for value in args]
    converted_kwargs = {
        key: unwrap(value) if _is_wrapper(value) else value
        for key, value in kwargs.items()
    }
    return converted, converted_kwargs


def _wrap_result(result: Any) -> Any:
    """Wraps the result of a call (a list of objects becomes a list of Python objects)."""
    if isinstance(result, list):
        return [wrap(item) for item in result]
    return wrap(result)


def _method(name: str, native: Any) -> Any:
    """A method that calls the native method and wraps its result."""

    def call(self: SbmlObject, *args: Any, **kwargs: Any) -> Any:
        converted, converted_kwargs = _convert_arguments(args, kwargs)
        return _wrap_result(getattr(self._native, name)(*converted, **converted_kwargs))

    call.__doc__ = getattr(native, "__doc__", None) or f"The `{name}` member of this object."
    call.__name__ = name
    return call


def _static_method(name: str, member: Any) -> Any:
    """A static method that calls the native associated function and wraps its result.

    The docstring is the member's own: the sentence the wrapper generator wrote for it, which says
    what this function does. It is not the docstring of the class, which says what the type is.
    """

    def call(*args: Any, **kwargs: Any) -> Any:
        converted, converted_kwargs = _convert_arguments(args, kwargs)
        return _wrap_result(member(*converted, **converted_kwargs))

    call.__doc__ = getattr(member, "__doc__", None) or f"The `{name}` constructor of this class."
    call.__name__ = name
    return staticmethod(call)


def _make_class(name: str, members: Dict[str, List[str]]) -> type:
    """Builds the Python class of one native object class."""
    native_class = getattr(_native, name)
    namespace: Dict[str, Any] = {
        "__doc__": (native_class.__doc__ or f"The `{name}` object of the SBML object model.")
        + "\n\nThis class is a view of one element of a document; see the module documentation for"
        " the shape of its accessors.",
        "__module__": __name__,
    }
    for attribute in members.get("attributes", []):
        if attribute in {"xml_element", "sbml_root"}:
            # Both are provided by the base class (`element` and `sbml_root`).
            continue
        namespace[attribute] = _attribute(native_class, attribute)
    for child in members.get("children", []):
        namespace[child] = _child(native_class, child)
        namespace[f"create_{child}"] = _creation(child)
    for listed in members.get("lists", []):
        namespace[listed] = _list(native_class, listed)
        namespace[f"create_{listed}"] = _creation(listed)
    for method in members.get("methods", []):
        value = getattr(native_class, method, None)
        if value is None:
            continue
        if callable(value):
            namespace[method] = _method(method, value)
        else:
            # A class attribute (`ELEMENT_NAME`, `ELEMENT_NAMESPACE`, `XSI_TYPE`): copied as it is.
            namespace[method] = value
    for method in members.get("static_methods", []):
        value = getattr(native_class, method, None)
        if value is None:
            continue
        if callable(value):
            namespace[method] = _static_method(method, value)
        else:
            # A class attribute (`ELEMENT_NAME`, `ELEMENT_NAMESPACE`, `XSI_TYPE`): copied as it is.
            namespace[method] = value
    return type(name, (SbmlObject,), namespace)


def _build() -> Dict[str, type]:
    """Builds every object class and registers it in the conversion registry."""
    classes: Dict[str, type] = {}
    for name in sorted(_generated.CLASSES):
        native_class = getattr(_native, name, None)
        if native_class is None:
            raise ImportError(
                f"the native module has no class `{name}`, but the generated data lists it: "
                "rebuild the extension with `make develop` and regenerate with "
                "`python scripts/gen_sbml_module.py`"
            )
        wrapper = _make_class(name, _generated.CLASSES[name])
        classes[name] = wrapper
        register(native_class, wrapper)
    return classes


CLASSES: Dict[str, type] = _build()


globals().update(CLASSES)
