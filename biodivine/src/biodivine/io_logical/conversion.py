"""The result of a conversion: the converted value, its report and the conversion options."""

from __future__ import annotations

from typing import Any, Generic, List, Optional, TypeVar

import biodivine_sys.io_logical as _sys

__all__ = [
    "Conversion",
    "ConversionOptions",
    "ConversionReport",
    "ReportEntry",
]

T = TypeVar("T")

_RENAMING = {"refuse": _sys.Renaming.Refuse, "allow": _sys.Renaming.Allow}
_DYNAMICS = {"forbid": _sys.Dynamics.Forbid, "allow": _sys.Dynamics.Allow}
_INPUT_HANDLING = {"identity": _sys.InputHandling.Identity, "omit": _sys.InputHandling.Omit}


class ReportEntry:
    """One entry of a conversion report: something the conversion dropped or rewrote.

    Every entry has a stable kebab-case ``code`` (such as ``layout-dropped`` or ``renamed``), the
    affected ``variable`` (or ``None`` when the entry is about the model as a whole) and a
    ``message`` that says what happened.
    """

    __slots__ = ("_native",)

    def __init__(self, native: Any) -> None:
        self._native = native

    @property
    def code(self) -> str:
        """The stable kebab-case code of the entry."""
        return self._native.code

    @property
    def variable(self) -> Optional[str]:
        """The affected variable, or ``None``."""
        return self._native.variable

    @property
    def message(self) -> str:
        """What the conversion dropped or rewrote, and why."""
        return self._native.message

    def __repr__(self) -> str:
        return "<ReportEntry: {}{}>".format(
            self._native.code,
            "" if self._native.variable is None else " on {}".format(self._native.variable),
        )


class ConversionReport:
    """Everything a conversion dropped or rewrote.

    Supports ``len`` and iteration over the :class:`ReportEntry` objects, in the order the
    conversion produced them.
    """

    __slots__ = ("_native",)

    def __init__(self, native: Any) -> None:
        self._native = native

    @property
    def entries(self) -> List[ReportEntry]:
        """The entries, in the order the conversion produced them."""
        return [ReportEntry(entry) for entry in self._native.entries]

    @property
    def is_empty(self) -> bool:
        """Whether the conversion dropped or rewrote nothing."""
        return bool(self._native.is_empty)

    def __len__(self) -> int:
        return len(self._native)

    def __iter__(self):
        return iter(self.entries)

    def __repr__(self) -> str:
        return "<ConversionReport: {} entries>".format(len(self))


class Conversion(Generic[T]):
    """The result of a conversion: the converted ``value`` and its ``report``.

    A conversion never loses information silently: everything the target format cannot express,
    or expresses differently, is an entry of ``report``. A conversion that *would* change the
    dynamics fails instead, with :class:`~biodivine.io_logical.errors.ConversionError` carrying
    every entry that made it fail.
    """

    __slots__ = ("value", "report", "_native")

    def __init__(self, native: Any, value: T, report: Any) -> None:
        self._native = native
        #: The converted model, in the class of the target format.
        self.value: T = value
        #: Everything the conversion dropped or rewrote.
        self.report: ConversionReport = (
            report if isinstance(report, ConversionReport) else ConversionReport(report)
        )

    def __repr__(self) -> str:
        return "<Conversion: {} report entries>".format(len(self.report))


class ConversionOptions:
    """What a conversion does with what the target format cannot express as it is.

    The default is the strictest behaviour: a name the target cannot express is an error, and a
    conversion that would change the dynamics is an error. The ``with_*`` methods return a new
    options object; they never modify this one.
    """

    __slots__ = ("_native",)

    def __init__(self, native: Optional[Any] = None) -> None:
        self._native = native if native is not None else _sys.ConversionOptions()

    @property
    def renaming(self) -> str:
        """``"refuse"`` or ``"allow"``: what happens to a name the target cannot express."""
        if self._native.renaming == _sys.Renaming.Allow:
            return "allow"
        return "refuse"

    @property
    def dynamics(self) -> str:
        """``"forbid"`` or ``"allow"``: what happens when the dynamics would change."""
        if self._native.dynamics == _sys.Dynamics.Allow:
            return "allow"
        return "forbid"

    @property
    def input_handling(self) -> str:
        """``"identity"`` or ``"omit"``: how inputs are written."""
        if self._native.input_handling == _sys.InputHandling.Omit:
            return "omit"
        return "identity"

    def with_renaming(self, renaming: str) -> "ConversionOptions":
        """``"refuse"`` (the default) or ``"allow"``: rewrite unexpressible names injectively,
        and record the mapping in the report."""
        return ConversionOptions(self._native.with_renaming(_RENAMING[renaming]))

    def with_dynamics(self, dynamics: str) -> "ConversionOptions":
        """``"forbid"`` (the default) or ``"allow"``: convert even when the dynamics change;
        the report records every change."""
        return ConversionOptions(self._native.with_dynamics(_DYNAMICS[dynamics]))

    def with_input_handling(self, input_handling: str) -> "ConversionOptions":
        """``"identity"`` (the default) or ``"omit"``: write inputs with their identity function,
        or leave the function out where the target format allows it."""
        return ConversionOptions(
            self._native.with_input_handling(_INPUT_HANDLING[input_handling])
        )

    def __repr__(self) -> str:
        return "<ConversionOptions: renaming={}, dynamics={}, inputs={}>".format(
            self.renaming, self.dynamics, self.input_handling
        )