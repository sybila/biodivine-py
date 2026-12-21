"""The BooleanNet format: reading, writing and conversion.

The BooleanNet format is the text form of the R package BooleanNet: one rule per line
(``A = B & !C``), optional ranks (``A* = ...``), initial values (``A = True``) and comments
(``#``). Names may contain ``+`` and ``-``.
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional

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

__all__ = ["BooleannetModel", "from_logical", "parse", "read", "to_logical"]


class BooleannetModel(ModelBase):
    """A BooleanNet model: rules, ranks, initial values and comments."""

    __slots__ = ()

    @classmethod
    def parse(cls, text: str) -> "BooleannetModel":
        """Parses a model from its text.

        Raises:
            ParseError: if the text does not parse; the exception carries every diagnostic with
                its ``code``, ``message``, ``line`` and ``column``.
        """
        value, warnings = split_parsed(_sys.BooleannetModel.parse(text))
        return cls(value, warnings)

    @classmethod
    def read(cls, path: Any) -> "BooleannetModel":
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

    @property
    def initial_values(self) -> Dict[str, str]:
        """The initial values, as ``{variable: "True" | "False" | "Random"}``."""
        return {name: str(value) for name, value in self._native.initial_values}

    def to_logical(self) -> Conversion:
        """The model as the common intermediate model. The initial values convert to the initial
        levels of the common model.

        Raises:
            ConversionError: if the conversion fails; the exception carries every entry.
        """
        return wrap_conversion(
            _sys.booleannet_to_logical(self._native), LogicalModel._wrap
        )

    @classmethod
    def from_logical(
        cls, model: Any, options: Optional[ConversionOptions] = None
    ) -> Conversion:
        """The common model as a BooleanNet model.

        Raises:
            ConversionError: if the conversion fails; the exception carries every entry.
        """
        native = _sys.booleannet_from_logical(
            native_logical(model), native_options(options)
        )
        return wrap_conversion(native, cls)


def parse(text: str) -> BooleannetModel:
    """Parses a BooleanNet model from its text. See :meth:`BooleannetModel.parse`."""
    return BooleannetModel.parse(text)


def read(path: Any) -> BooleannetModel:
    """Reads a BooleanNet model from a file. See :meth:`BooleannetModel.read`."""
    return BooleannetModel.read(path)


def to_logical(model: Any) -> Conversion:
    """The model as the common intermediate model. Accepts a :class:`BooleannetModel` or the
    native model of ``biodivine_sys.io_logical``."""
    native = model._native if isinstance(model, BooleannetModel) else model
    return wrap_conversion(_sys.booleannet_to_logical(native), LogicalModel._wrap)


def from_logical(
    model: Any, options: Optional[ConversionOptions] = None
) -> Conversion:
    """The common model as a BooleanNet model. See :meth:`BooleannetModel.from_logical`."""
    return BooleannetModel.from_logical(model, options)