"""The `.aeon` format: reading, writing and conversion.

The `.aeon` format holds the regulations of a model, its update functions (which may call
uninterpreted functions and take parameters), its comments and its ``#!`` annotations.
"""

from __future__ import annotations

from typing import Any, List, Optional

import biodivine_sys.io_logical as _sys

from ._base import (
    ModelBase,
    native_logical,
    native_options,
    read_text,
    split_parsed,
    wrap_conversion,
)
from .conversion import Conversion, ConversionOptions
from .logical import LogicalModel

__all__ = ["AeonModel", "from_logical", "parse", "read", "to_logical"]


class AeonModel(ModelBase):
    """An `.aeon` model: regulations, update functions, comments and ``#!`` annotations."""

    __slots__ = ()

    @classmethod
    def parse(cls, text: str) -> "AeonModel":
        """Parses a model from its text.

        Raises:
            ParseError: if the text does not parse; the exception carries every diagnostic with
                its ``code``, ``message``, ``line`` and ``column``.
        """
        value, warnings = split_parsed(_sys.AeonModel.parse(text))
        return cls(value, warnings)

    @classmethod
    def read(cls, path: Any) -> "AeonModel":
        """Reads a model from the file at `path` (`str`, ``pathlib.Path`` or any
        ``os.PathLike``)."""
        return cls.parse(read_text(path))

    @property
    def variables(self) -> List[str]:
        """The variable names, in the order the file holds them."""
        return list(self._native.variables)

    @property
    def comments(self) -> List[str]:
        """The comment lines, in the order the file holds them."""
        return list(self._native.comments)

    def to_logical(self) -> Conversion:
        """The model as the common intermediate model.

        Raises:
            ConversionError: if the conversion fails; the exception carries every entry.
        """
        return wrap_conversion(_sys.aeon_to_logical(self._native), LogicalModel._wrap)

    @classmethod
    def from_logical(
        cls, model: Any, options: Optional[ConversionOptions] = None
    ) -> Conversion:
        """The common model as an `.aeon` model.

        Raises:
            ConversionError: if the conversion fails; the exception carries every entry.
        """
        native = _sys.aeon_from_logical(native_logical(model), native_options(options))
        return wrap_conversion(native, cls)


def parse(text: str) -> AeonModel:
    """Parses an `.aeon` model from its text. See :meth:`AeonModel.parse`."""
    return AeonModel.parse(text)


def read(path: Any) -> AeonModel:
    """Reads an `.aeon` model from a file. See :meth:`AeonModel.read`."""
    return AeonModel.read(path)


def to_logical(model: Any) -> Conversion:
    """The model as the common intermediate model. Accepts an :class:`AeonModel` or the native
    model of ``biodivine_sys.io_logical``."""
    native = model._native if isinstance(model, AeonModel) else model
    return wrap_conversion(_sys.aeon_to_logical(native), LogicalModel._wrap)


def from_logical(
    model: Any, options: Optional[ConversionOptions] = None
) -> Conversion:
    """The common model as an `.aeon` model. See :meth:`AeonModel.from_logical`."""
    native = _sys.aeon_from_logical(native_logical(model), native_options(options))
    return wrap_conversion(native, AeonModel)