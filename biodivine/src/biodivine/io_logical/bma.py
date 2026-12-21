"""The BMA format: the conversion entry points between BMA models and the common model.

The BMA model classes live in :mod:`biodivine.io_bma`; this submodule holds the conversions
between them and the common model. The two directions meet through the native bridge of the
``biodivine_sys`` extension, which moves the Rust value behind one wrapper's model class into the
other crate's converter and back, so a model built through :mod:`biodivine.io_bma` converts
through here and a converted model comes back as a :mod:`biodivine.io_bma` model.

Importing a BMA model evaluates its function table, within a limit (the report entry
``function-table-too-large`` names the size). Ranges that do not start at 0 are shifted and
reported; so is the fact that BMA moves a variable one level per step. The conversion reports the
loss of the layout, of the metadata and of the model name, which the common model has no place
for.
"""

from __future__ import annotations

from typing import Any, Optional

import biodivine_sys.io_logical as _sys

from ._base import native_logical, wrap_conversion
from .conversion import Conversion, ConversionOptions
from .logical import LogicalModel

__all__ = ["BmaImportOptions", "from_logical", "to_logical"]


class BmaImportOptions:
    """What a BMA import is allowed to evaluate.

    Importing a BMA model evaluates its function table, and the evaluation has a limit: a model
    whose table exceeds it is the error ``function-table-too-large``, which names the size. The
    ``with_*`` methods return a new options object; they never modify this one.
    """

    __slots__ = ("_native",)

    def __init__(self, native: Optional[Any] = None) -> None:
        self._native = native if native is not None else _sys.BmaImportOptions()

    @property
    def table_size_limit(self) -> int:
        """The maximum number of rows a formula evaluation may enumerate."""
        return self._native.table_size_limit

    def with_table_size_limit(self, limit: int) -> "BmaImportOptions":
        """The options with the table size limit set."""
        return BmaImportOptions(self._native.with_table_size_limit(limit))

    def __repr__(self) -> str:
        return "<BmaImportOptions: table_size_limit={}>".format(self.table_size_limit)


def _native_bma_model(model: Any) -> Any:
    """The native BMA model for a :class:`biodivine.io_bma.BmaModel`, or for a native one."""
    from biodivine.io_bma import BmaModel as BmaModelWrapper

    if isinstance(model, BmaModelWrapper):
        # The BMA model keeps its native object in `_native`; the converter needs it, and the
        # two modules belong to the one distribution.
        return getattr(model, "_native")
    return model


def _wrap_bma_model(native: Any) -> Any:
    from biodivine.io_bma import BmaModel as BmaModelWrapper

    return BmaModelWrapper(native)


def to_logical(
    model: Any, options: Optional[BmaImportOptions] = None
) -> Conversion:
    """A BMA model as the common intermediate model.

    Accepts a :class:`biodivine.io_bma.BmaModel` or the native ``BmaModel`` of
    ``biodivine_sys.io_bma``. ``options`` are the import options (the table-size limit);
    without them the default options apply.

    Raises:
        ConversionError: if the conversion fails; the exception carries every entry.
    """
    native = options._native if options is not None else None
    return wrap_conversion(
        _sys.io_bma_to_logical(_native_bma_model(model), native), LogicalModel._wrap
    )


def from_logical(
    model: Any, options: Optional[ConversionOptions] = None
) -> Conversion:
    """The common model as a BMA model: a :class:`biodivine.io_bma.BmaModel`.

    Every name of the common model is expressible in the format, and the format's own
    limitations (the layout, the metadata, the model name, the one-level-per-step dynamics)
    are report entries, not choices; the options carry the shared conversion choices
    (renaming, dynamics, input handling).

    Raises:
        ConversionError: if the conversion fails; the exception carries every entry.
    """
    native = options._native if options is not None else None
    return wrap_conversion(
        _sys.io_logical_to_bma_model(native_logical(model), native), _wrap_bma_model
    )