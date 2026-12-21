"""The common intermediate model: one model every format converts through.

A :class:`LogicalModel` holds the variables of a model in the order their source file holds them,
each with its levels, its optional initial level and its update function — an ordered list of
``(level, condition)`` terms and a default level, where the first term that holds wins, or an
*unknown* function (an input if it has no regulators, otherwise partially specified). The
conditions are Boolean expressions over comparisons ``variable op level``, constants and calls of
uninterpreted functions.
"""

from __future__ import annotations

from typing import Any, Iterator, List, Optional

__all__ = ["LogicalModel"]


class LogicalModel:
    """A Boolean or multi-valued model in the common form every format converts through.

    Supports ``len``, ``in`` and iteration over the variable identifiers (in source order),
    equality, and the Boolean encoding of a multi-valued model (``boolean_encoding``).
    """

    __slots__ = ("_native",)

    def __init__(self, native: Any) -> None:
        self._native = native

    @classmethod
    def _wrap(cls, native: Any) -> "LogicalModel":
        """Wraps a native model (the conversion registry's entry point)."""
        return cls(native)

    @property
    def variables(self) -> List[str]:
        """The variable identifiers, in the order the source model holds them."""
        return [variable.identifier for variable in self._native.variables]

    @property
    def annotations(self) -> Any:
        """The annotations of the model (qualifier/resource pairs and notes)."""
        return self._native.annotations

    def find_variable(self, name: str) -> Optional[Any]:
        """The native variable object named `name`, or ``None``."""
        return self._native.find_variable(name)

    def regulations_of(self, name: str) -> List[Any]:
        """The regulations whose target is `name`, in source order."""
        return list(self._native.regulations_of(name))

    def has_regulators(self, name: str) -> bool:
        """Whether anything regulates `name`."""
        return bool(self._native.has_regulators(name))

    def is_input(self, name: str) -> bool:
        """Whether `name` is an input: no regulators and no update function."""
        return bool(self._native.is_input(name))

    def boolean_encoding(self) -> "LogicalModel":
        """The Boolean encoding of the model (one Boolean variable per level).

        Variable `x` with maximum `m` becomes `x_b1` to `x_bm`, and the value of a state is its
        highest active bit; the encoding moves a variable one level at a time. A Boolean model is
        unchanged.
        """
        return LogicalModel(self._native.boolean_encoding())

    def turn_inputs_into_identities(self) -> None:
        """Give every input the identity update function (the encoding of the Boolean formats,
        which write inputs as ``x* = x``)."""
        self._native.turn_inputs_into_identities()

    def turn_identities_into_inputs(self) -> None:
        """Turn the identity functions of the inputs back into unknown functions (what `.aeon`
        writes for an input)."""
        self._native.turn_identities_into_inputs()

    # -- the protocols --------------------------------------------------------------------------

    def __len__(self) -> int:
        return len(self._native)

    def __contains__(self, name: object) -> bool:
        return name in self.variables

    def __iter__(self) -> Iterator[str]:
        return iter(self.variables)

    def __eq__(self, other: object) -> bool:
        if not isinstance(other, LogicalModel):
            return NotImplemented
        return self._native == other._native

    # Models are mutable (the native API edits them in place), so they are not hashable.
    __hash__ = None  # type: ignore[assignment]

    def __repr__(self) -> str:
        return "<LogicalModel: {} variables>".format(len(self))
