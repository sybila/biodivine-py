"""The shared machinery of the model I/O bindings: the model base class and argument helpers.

A format module is built from this one: it defines the model class over the native model of its
format, the reading entry points and the two conversions. The conversion result, the options, the
common model and the format detection live in the sibling modules ``conversion``, ``logical`` and
``format``; the errors live in ``errors``.
"""

from __future__ import annotations

import os
from typing import Any, Callable, Iterator, List, Optional, Tuple, TypeVar

import biodivine_sys.io_logical as _sys

from .conversion import Conversion

__all__: List[str] = []

T = TypeVar("T")


def read_text(path: Any) -> str:
    """The text of the file at `path` (`str`, ``pathlib.Path`` or any ``os.PathLike``).

    Raises:
        OSError: if the file cannot be read.
    """
    with open(os.fspath(path), encoding="utf-8") as source:
        return source.read()


def split_parsed(parsed: Any) -> Tuple[Any, List[Any]]:
    """Splits a native ``Parsed`` into its value and its warning diagnostics."""
    return parsed.value, list(parsed.warnings)


def wrap_conversion(native: Any, wrap: Callable[[Any], Any]) -> Conversion:
    """Wraps a native conversion result, converting its value with `wrap`."""
    return Conversion(native, wrap(native.value), native.report)


def native_options(options: Any) -> Any:
    """The native options for a Python options object or ``None`` (the default options)."""
    if options is None:
        return _sys.ConversionOptions()
    return options._native


def native_logical(model: Any) -> Any:
    """The native common model for a Python ``LogicalModel`` or a native one."""
    from .logical import LogicalModel

    if isinstance(model, LogicalModel):
        return model._native
    return model


class ModelBase:
    """The protocols every format model supports, over one native model object.

    A format model is a *view* of the native model it wraps: ``str`` is the file format the model
    writes, ``repr`` a short summary, and ``len``, ``in`` and iteration run over the variable
    names in the order the source file holds them. Two models are equal when their native models
    are equal, which for these formats is equality of everything the file formats record.

    The structured parts of a model (its rules, regulations, sheets, graphs, ...) are reachable
    through the native module ``biodivine_sys.io_logical``, which mirrors the Rust API one to one;
    this class covers the reading, the protocols and the conversions.
    """

    __slots__ = ("_native", "warnings")

    def __init__(self, native: Any, warnings: Optional[List[Any]] = None) -> None:
        self._native = native
        #: The diagnostics of severity warning that parsing produced, in the order they were
        #: found. Empty for a model that was not parsed or was parsed without warnings. Each has
        #: ``code`` (a stable kebab-case code), ``message``, ``line``, ``column``, ``severity``,
        #: ``span_start`` and ``span_end``.
        self.warnings: List[Any] = list(warnings) if warnings else []

    # -- the protocols --------------------------------------------------------------------------

    def __str__(self) -> str:
        """The file format: the text the model writes."""
        return str(self._native)

    def __repr__(self) -> str:
        return "<{}: {} variables>".format(type(self).__name__, len(self))

    def __eq__(self, other: object) -> bool:
        if not isinstance(other, ModelBase):
            return NotImplemented
        return self._native == other._native

    # Models are mutable (the native API edits them in place), so they are not hashable.
    __hash__ = None  # type: ignore[assignment]

    def __len__(self) -> int:
        return len(self.variables)

    def __contains__(self, name: object) -> bool:
        return name in self.variables

    def __iter__(self) -> Iterator[str]:
        return iter(self.variables)

    # -- the common accessors -------------------------------------------------------------------

    @property
    def variables(self) -> List[str]:
        """The variable names, in the order the source file holds them."""
        raise NotImplementedError

    def to_logical(self) -> Conversion:
        """The model as the common intermediate model.

        Raises:
            ConversionError: if the conversion fails; the exception carries every entry that
                made it fail, each with a kebab-case ``code``, the affected ``variable`` and a
                ``message``.
        """
        raise NotImplementedError