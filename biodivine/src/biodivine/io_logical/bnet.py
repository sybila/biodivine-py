"""The `.bnet` format: reading, writing and conversion.

The `.bnet` format is the truth-table form of the R package BoolNet: a header line
(``targets``, ``factors`` or ``functions``) followed by one Boolean expression per line.
Probabilistic models (lines with probabilities, repeated targets) parse, but do not convert.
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

__all__ = ["BnetModel", "from_logical", "parse", "read", "to_logical"]


class BnetModel(ModelBase):
    """A `.bnet` model: a target per line, with an optional probability."""

    __slots__ = ()

    @classmethod
    def parse(cls, text: str) -> "BnetModel":
        """Parses a model from its text.

        Raises:
            ParseError: if the text does not parse; the exception carries every diagnostic with
                its ``code``, ``message``, ``line`` and ``column``.
        """
        value, warnings = split_parsed(_sys.BnetModel.parse(text))
        return cls(value, warnings)

    @classmethod
    def read(cls, path: Any) -> "BnetModel":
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
            ConversionError: if the conversion fails — a probabilistic model never converts; the
                exception carries every entry that made it fail.
        """
        return wrap_conversion(_sys.bnet_to_logical(self._native), LogicalModel._wrap)

    @classmethod
    def from_logical(
        cls, model: Any, options: Optional[ConversionOptions] = None
    ) -> Conversion:
        """The common model as a `.bnet` model.

        Raises:
            ConversionError: if the conversion fails; the exception carries every entry.
        """
        native = _sys.bnet_from_logical(native_logical(model), native_options(options))
        return wrap_conversion(native, cls)


def parse(text: str) -> BnetModel:
    """Parses a `.bnet` model from its text. See :meth:`BnetModel.parse`."""
    return BnetModel.parse(text)


def read(path: Any) -> BnetModel:
    """Reads a `.bnet` model from a file. See :meth:`BnetModel.read`."""
    return BnetModel.read(path)


def to_logical(model: Any) -> Conversion:
    """The model as the common intermediate model. Accepts a :class:`BnetModel` or the native
    model of ``biodivine_sys.io_logical``."""
    native = model._native if isinstance(model, BnetModel) else model
    return wrap_conversion(_sys.bnet_to_logical(native), LogicalModel._wrap)


def from_logical(
    model: Any, options: Optional[ConversionOptions] = None
) -> Conversion:
    """The common model as a `.bnet` model. See :meth:`BnetModel.from_logical`."""
    return BnetModel.from_logical(model, options)