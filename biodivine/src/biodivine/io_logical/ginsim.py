"""The GINsim format: reading, writing and conversion.

A GINsim model is a `.zginml` archive: the model document, the graph (nodes and edges), the
layout, the annotations and the initial states. The archive is a binary container, so ``str`` is
not the file format here: :meth:`GinsimModel.write_bytes` returns the archive and
:meth:`GinsimModel.write` writes it to a file.
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional

import biodivine_sys.io_logical as _sys

from ._base import ModelBase, native_logical, native_options, split_parsed, wrap_conversion
from .conversion import Conversion, ConversionOptions
from .logical import LogicalModel

__all__ = ["GinsimModel", "from_logical", "read", "to_logical"]


class GinsimModel(ModelBase):
    """A GINsim model: its graph, its rules, its layout, its annotations and its initial states.

    A level in an expression refers to an **edge** of the graph, not to a threshold:
    ``A:1`` names the first edge from ``A`` and holds only between that edge's minimum and
    maximum value.
    """

    __slots__ = ()

    @classmethod
    def read(cls, path: Any) -> "GinsimModel":
        """Reads a model from the `.zginml` archive at `path`."""
        value, warnings = split_parsed(_sys.GinsimModel.read_path(path))
        return cls(value, warnings)

    @classmethod
    def from_bytes(cls, data: bytes) -> "GinsimModel":
        """Reads a model from the bytes of a `.zginml` archive."""
        value, warnings = split_parsed(_sys.GinsimModel.read_bytes(data))
        return cls(value, warnings)

    @classmethod
    def from_parts(cls, parts: Dict[str, bytes]) -> "GinsimModel":
        """Reads a model from ``(entry name, entry bytes)`` pairs, the content of an archive."""
        value, warnings = split_parsed(
            _sys.GinsimModel.read_parts(list(parts.items()))
        )
        return cls(value, warnings)

    def write(self, path: Any) -> None:
        """Writes the model to the `.zginml` file at `path`. Touches the file system."""
        self._native.write_path(path)

    def write_bytes(self) -> bytes:
        """The model as the bytes of a `.zginml` archive."""
        return bytes(self._native.write_bytes())

    def write_parts(self) -> Dict[str, bytes]:
        """The model as ``(entry name, entry bytes)`` pairs, the content of an archive."""
        return {name: bytes(data) for name, data in self._native.write_parts()}

    @property
    def variables(self) -> List[str]:
        """The identifiers of the graph's nodes, in the order the graph holds them."""
        return [variable.id for variable in self._native.graph.variables]

    def __repr__(self) -> str:
        return "<GinsimModel: {} nodes>".format(len(self))

    def to_logical(self) -> Conversion:
        """The model as the common intermediate model: the function tables come from the
        expressions, from the parameters, or from both (see the crate documentation for which
        one applies when a node has both).

        Raises:
            ConversionError: if the conversion fails; the exception carries every entry.
        """
        return wrap_conversion(_sys.ginsim_to_logical(self._native), LogicalModel._wrap)

    @classmethod
    def from_logical(
        cls, model: Any, options: Optional[ConversionOptions] = None
    ) -> Conversion:
        """The common model as a GINsim model.

        Raises:
            ConversionError: if the conversion fails; the exception carries every entry.
        """
        native = _sys.ginsim_from_logical(native_logical(model), native_options(options))
        return wrap_conversion(native, cls)


def read(path: Any) -> GinsimModel:
    """Reads a model from a `.zginml` archive. See :meth:`GinsimModel.read`."""
    return GinsimModel.read(path)


def to_logical(model: Any) -> Conversion:
    """The model as the common intermediate model. Accepts a :class:`GinsimModel` or the native
    model of ``biodivine_sys.io_logical``."""
    native = model._native if isinstance(model, GinsimModel) else model
    return wrap_conversion(_sys.ginsim_to_logical(native), LogicalModel._wrap)


def from_logical(
    model: Any, options: Optional[ConversionOptions] = None
) -> Conversion:
    """The common model as a GINsim model. See :meth:`GinsimModel.from_logical`."""
    return GinsimModel.from_logical(model, options)