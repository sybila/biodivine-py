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

from typing import Any

import biodivine_sys.io_logical as _sys

from ._base import native_logical, wrap_conversion
from .conversion import Conversion
from .logical import LogicalModel

__all__ = ["from_logical", "to_logical"]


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


def to_logical(model: Any) -> Conversion:
    """A BMA model as the common intermediate model.

    Accepts a :class:`biodivine.io_bma.BmaModel` or the native ``BmaModel`` of
    ``biodivine_sys.io_bma``.

    Raises:
        ConversionError: if the conversion fails; the exception carries every entry.
    """
    return wrap_conversion(
        _sys.io_bma_to_logical(_native_bma_model(model)), LogicalModel._wrap
    )


def from_logical(model: Any) -> Conversion:
    """The common model as a BMA model: a :class:`biodivine.io_bma.BmaModel`.

    The BMA conversion takes no options: every name of the common model is expressible in the
    format, and the format's own limitations (the layout, the metadata, the model name, the
    one-level-per-step dynamics) are report entries, not choices.

    Raises:
        ConversionError: if the conversion fails; the exception carries every entry.
    """
    return wrap_conversion(
        _sys.io_logical_to_bma_model(native_logical(model)), _wrap_bma_model
    )