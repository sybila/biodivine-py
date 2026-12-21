"""The MaBoSS format: reading, writing and conversion.

A MaBoSS model is a `.bnd` file (the network: its nodes and their attributes) and an optional
list of `.cfg` files (the run configuration: the parameter values and the initial states).
**The rates define the dynamics, not the attribute ``logic``**: with the parameter values from
the configuration, the Boolean function of a node ``x`` is
``(!x & rate_up > 0) | (x & !(rate_down > 0))``. Converting reports the loss of the rates, and
reports a ``logic`` attribute that disagrees. A node whose rates are not decidable from zero
tests — a parameter without a value, or a rate that no valuation decides — is an error that names
it. Population models are recognized and rejected.
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional

import biodivine_sys.io_logical as _sys

from ._base import ModelBase, native_logical, native_options, split_parsed, wrap_conversion
from .conversion import Conversion, ConversionOptions
from .logical import LogicalModel

__all__ = ["MaBoSSModel", "from_logical", "read", "to_logical"]


class MaBoSSModel(ModelBase):
    """A MaBoSS model: a `.bnd` network and its `.cfg` configurations.

    ``str`` is the `.bnd` text of the network; the configurations are reachable through
    :meth:`write_parts` and the native module.
    """

    __slots__ = ()

    @classmethod
    def read(cls, parts: Dict[str, str]) -> "MaBoSSModel":
        """Reads a model from ``(file name, text)`` pairs: one ``.bnd`` file and any number of
        ``.cfg`` files.

        Raises:
            ParseError: if a part does not parse, or if the model is a population model.
        """
        value, warnings = split_parsed(_sys.MaBoSSModel.read_parts(list(parts.items())))
        return cls(value, warnings)

    def write_parts(self) -> Dict[str, str]:
        """The model as ``(file name, text)`` pairs: the ``.bnd`` file and the ``.cfg`` files."""
        return dict(self._native.write_parts())

    @property
    def network_name(self) -> str:
        """The network name, as the `.bnd` file declares it."""
        return self._native.network_name

    @property
    def variables(self) -> List[str]:
        """The node names of the network, in the order the file holds them."""
        return [node.name for node in self._native.network.nodes]

    def __str__(self) -> str:
        """The `.bnd` text of the network."""
        return str(self._native.network)

    def __repr__(self) -> str:
        return "<MaBoSSModel: {} nodes>".format(len(self))

    def to_logical(self) -> Conversion:
        """The model as the common intermediate model, from its rates (not from its ``logic``
        attributes).

        Raises:
            ConversionError: if a rate is not decidable from zero tests, or the model is a
                population model; the exception names the node and the parameter.
        """
        return wrap_conversion(_sys.maboss_to_logical(self._native), LogicalModel._wrap)

    @classmethod
    def from_logical(
        cls, model: Any, options: Optional[ConversionOptions] = None
    ) -> Conversion:
        """The common model as a MaBoSS model: the rates are written from the Boolean functions
        (``rate_up = @logic ? $u_x : 0`` and ``rate_down = @logic ? 0 : $d_x``) and every
        parameter is set to 1 in the configuration.

        Raises:
            ConversionError: if the conversion fails; the exception carries every entry.
        """
        native = _sys.maboss_from_logical(native_logical(model), native_options(options))
        return wrap_conversion(native, cls)


def read(parts: Dict[str, str]) -> MaBoSSModel:
    """Reads a model from ``(file name, text)`` pairs. See :meth:`MaBoSSModel.read`."""
    return MaBoSSModel.read(parts)


def to_logical(model: Any) -> Conversion:
    """The model as the common intermediate model. Accepts a :class:`MaBoSSModel` or the native
    model of ``biodivine_sys.io_logical``."""
    native = model._native if isinstance(model, MaBoSSModel) else model
    return wrap_conversion(_sys.maboss_to_logical(native), LogicalModel._wrap)


def from_logical(
    model: Any, options: Optional[ConversionOptions] = None
) -> Conversion:
    """The common model as a MaBoSS model. See :meth:`MaBoSSModel.from_logical`."""
    return MaBoSSModel.from_logical(model, options)