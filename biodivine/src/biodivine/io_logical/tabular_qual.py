"""The TabularQual format: reading, writing and conversion.

A TabularQual model is a directory of CSV files (or an XLSX workbook): the four sheets of the
format (Model, Species, Transitions, Interactions) plus any ignored sheet. The text form of a
model is the sheets as sections, each introduced by a line ``=== <file>.csv``.

The model is a directory of sheets, not a list of variables, so ``len``, ``in`` and iteration do
not apply to it; convert it to the common model (:meth:`TabularQualModel.to_logical`) to work
with its variables.
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional

import biodivine_sys.io_logical as _sys

from ._base import ModelBase, native_logical, native_options, split_parsed, wrap_conversion
from .conversion import Conversion, ConversionOptions
from .logical import LogicalModel

__all__ = [
    "TabularQualModel",
    "from_logical",
    "parse",
    "read",
    "read_workbook",
    "to_logical",
]


class TabularQualModel(ModelBase):
    """A TabularQual model: its sheets, and the text and workbook forms of all of them."""

    __slots__ = ()

    @classmethod
    def parse(cls, text: str) -> "TabularQualModel":
        """Parses a model from its text form: the sheets as sections, each introduced by a line
        ``=== <file>.csv``.

        Raises:
            ParseError: if the text does not parse; the exception carries every diagnostic with
                its ``code``, ``message``, ``line`` and ``column``.
        """
        value, warnings = split_parsed(_sys.TabularQualModel.parse(text))
        return cls(value, warnings)

    @classmethod
    def read(cls, path: Any) -> "TabularQualModel":
        """Reads a model from the CSV directory (or file prefix) at `path`."""
        value, warnings = split_parsed(_sys.TabularQualModel.read_path(path))
        return cls(value, warnings)

    @classmethod
    def from_parts(cls, parts: Dict[str, str]) -> "TabularQualModel":
        """Reads a model from ``(file name, CSV text)`` pairs, without touching the file system.

        The names follow the file-system form: ``<prefix>_<Sheet>.csv`` for the four sheets of
        the format, any other ``<name>.csv`` for an ignored sheet.
        """
        value, warnings = split_parsed(
            _sys.TabularQualModel.read_parts(list(parts.items()))
        )
        return cls(value, warnings)

    @classmethod
    def read_workbook(cls, path: Any) -> "TabularQualModel":
        """Reads a model from the XLSX workbook at `path`."""
        value, warnings = split_parsed(_sys.TabularQualModel.read_workbook_path(path))
        return cls(value, warnings)

    @classmethod
    def from_workbook_bytes(cls, data: bytes) -> "TabularQualModel":
        """Reads a model from the bytes of an XLSX workbook."""
        value, warnings = split_parsed(
            _sys.TabularQualModel.read_workbook_bytes(data)
        )
        return cls(value, warnings)

    @property
    def constants(self) -> List[str]:
        """The names of the constant variables, declared on the Model sheet."""
        return list(self._native.constants)

    def to_parts(self) -> Dict[str, str]:
        """The model as ``(file name, CSV text)`` pairs."""
        return dict(self._native.write_parts())

    def write(self, path: Any) -> None:
        """Writes the model as CSV files under `path` (a directory or a file prefix)."""
        self._native.write_path(path)

    def to_workbook(self) -> bytes:
        """The model as the bytes of an XLSX workbook."""
        return bytes(self._native.write_workbook_bytes())

    def write_workbook(self, path: Any) -> None:
        """Writes the model as an XLSX workbook at `path`."""
        self._native.write_workbook_path(path)

    @property
    def variables(self) -> List[str]:
        """Not applicable: a TabularQual model is a directory of sheets, not a list of
        variables. Convert it with :meth:`to_logical` to work with its variables."""
        raise NotImplementedError(
            "a TabularQual model holds its variables in sheets; convert it to a "
            "LogicalModel (to_logical) first"
        )

    def __repr__(self) -> str:
        return "<TabularQualModel: {} sheets>".format(len(self._native.sheets))

    def to_logical(self) -> Conversion:
        """The model as the common intermediate model. The terms of each transition are ordered
        by descending level, which is what the format's documentation intends.

        Raises:
            ConversionError: if the conversion fails; the exception carries every entry.
        """
        return wrap_conversion(
            _sys.tabular_qual_to_logical(self._native), LogicalModel._wrap
        )

    @classmethod
    def from_logical(
        cls, model: Any, options: Optional[ConversionOptions] = None
    ) -> Conversion:
        """The common model as a TabularQual model.

        Raises:
            ConversionError: if the conversion fails; the exception carries every entry.
        """
        native = _sys.tabular_qual_from_logical(
            native_logical(model), native_options(options)
        )
        return wrap_conversion(native, cls)


def parse(text: str) -> TabularQualModel:
    """Parses a model from its text form. See :meth:`TabularQualModel.parse`."""
    return TabularQualModel.parse(text)


def read(path: Any) -> TabularQualModel:
    """Reads a model from a CSV directory or file prefix. See
    :meth:`TabularQualModel.read`."""
    return TabularQualModel.read(path)


def read_workbook(path: Any) -> TabularQualModel:
    """Reads a model from an XLSX workbook. See :meth:`TabularQualModel.read_workbook`."""
    return TabularQualModel.read_workbook(path)


def to_logical(model: Any) -> Conversion:
    """The model as the common intermediate model. Accepts a :class:`TabularQualModel` or the
    native model of ``biodivine_sys.io_logical``."""
    native = model._native if isinstance(model, TabularQualModel) else model
    return wrap_conversion(_sys.tabular_qual_to_logical(native), LogicalModel._wrap)


def from_logical(
    model: Any, options: Optional[ConversionOptions] = None
) -> Conversion:
    """The common model as a TabularQual model. See :meth:`TabularQualModel.from_logical`."""
    return TabularQualModel.from_logical(model, options)