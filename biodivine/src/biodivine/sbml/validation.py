"""The validation report: issues, rule tables and the result of a validation pass.

Validation in this library is *explicit*: every check is one function with a specification rule id
(or, for a diagnostic of the library itself, a name of its own), a severity and a message. This
module exposes the report of a pass, the rule table it comes from, and the enumerations that classify
a finding:

* :class:`ValidationResult` - what :meth:`~biodivine.sbml.Document.validate` returns: an iterable of
  :class:`Issue` objects that also answers "is the document valid?" and groups the issues by
  severity.
* :class:`Issue` - one finding: the rule id, the kind of rule, the severity, the message and the
  element it was found on.
* :class:`RuleSet` / :class:`RuleDescriptor` - the rule table as data, so a caller (or an SBML
  extension) can look up what a rule id means.
* :class:`RuleKind` / :class:`Severity` - the two enumerations an issue carries.

:doc:`/sbml/index` is the guide to the module this one belongs to, and it describes a report and the
library lints from a reader's point of view.
"""

from __future__ import annotations

import enum
from typing import Any, Iterator, List, Optional

from biodivine_sys import sbml as _sys

from ._convert import register, unwrap, wrap

class Severity(enum.Enum):
    """How serious an issue is."""

    ERROR = "error"
    WARNING = "warning"
    INFO = "info"


class RuleKind(enum.Enum):
    """Where a rule comes from: the SBML specification, or the library's own diagnostics."""

    SPEC_RULE = "spec_rule"
    LIBRARY_LINT = "library_lint"


#: The native enumerations are compared by their spelling: they are value objects, not dictionary
#: keys (the native classes are not hashable).
_SEVERITIES = {
    "ERROR": Severity.ERROR,
    "WARNING": Severity.WARNING,
    "INFO": Severity.INFO,
}

_RULE_KINDS = {
    "SPEC_RULE": RuleKind.SPEC_RULE,
    "LIBRARY_LINT": RuleKind.LIBRARY_LINT,
}

_SEVERITY_VALUES = {
    "error": _sys.SbmlIssueSeverity.ERROR,
    "warning": _sys.SbmlIssueSeverity.WARNING,
    "info": _sys.SbmlIssueSeverity.INFO,
}

_RULE_KIND_VALUES = {
    "spec_rule": _sys.RuleKind.SPEC_RULE,
    "library_lint": _sys.RuleKind.LIBRARY_LINT,
}


def _severity(native: Any) -> Severity:
    """Maps a native severity onto the enumeration of this package."""
    return _SEVERITIES[native.name]


def _rule_kind(native: Any) -> RuleKind:
    """Maps a native rule kind onto the enumeration of this package."""
    return _RULE_KINDS[native.name]


def _unwrap_severity(value: Severity) -> Any:
    """Maps the enumeration of this package back onto the native one."""
    return _SEVERITY_VALUES[Severity(value).value]


def _unwrap_kind(value: RuleKind) -> Any:
    """Maps the rule kind of this package back onto the native one."""
    return _RULE_KIND_VALUES[RuleKind(value).value]


class RuleDescriptor:
    """One rule of a rule set: its id, where it comes from and what it checks.

    A descriptor is metadata, not a check: it names the rule (``id`` - a specification rule number,
    or a name of the library's own), says whether the rule is a specification rule or a diagnostic
    (``kind``), how serious a violation is (``severity``) and what the rule is about (``summary``).
    """

    __slots__ = ("_native",)

    def __init__(self, native: Any) -> None:
        object.__setattr__(self, "_native", native)

    @classmethod
    def _wrap(cls, native: Any) -> "RuleDescriptor":
        """Wraps a native descriptor (the conversion registry's entry point)."""
        return cls(native)

    @staticmethod
    def new(
        identifier: str, kind: RuleKind, severity: Severity, summary: str
    ) -> "RuleDescriptor":
        """Describes a rule: an id, where it comes from, its severity and a summary."""
        return RuleDescriptor(
            _sys.RuleDescriptor.new(
                identifier, _unwrap_kind(kind), _unwrap_severity(severity), summary
            )
        )

    @property
    def id(self) -> str:
        """The identifier of the rule."""
        return self._native.id

    @property
    def kind(self) -> RuleKind:
        """Whether this is a specification rule or a diagnostic of the library."""
        return _rule_kind(self._native.kind)

    @property
    def severity(self) -> Severity:
        """How serious a violation of this rule is."""
        return _severity(self._native.severity)

    @property
    def package(self) -> Optional[str]:
        """The SBML package prefix, or `None` for a rule without a package."""
        return self._native.package

    @property
    def summary(self) -> str:
        """A one-line description of what the rule checks."""
        return self._native.summary

    def __repr__(self) -> str:
        return f"RuleDescriptor({self.id!r}, {self.kind.name}, {self.severity.name})"


class RuleSet:
    """A set of rule descriptors, looked up by rule id.

    The library publishes its own set as :attr:`RuleSet.CORE`; an SBML extension publishes its own
    from the rules it implements. The set is *data*: running a rule set other than the core one is
    what :meth:`~biodivine.sbml.Document.validate` does with the core set, and a package that
    implements its own rules registers them on the Rust side (see the extension chapter of the
    Biodivine Book), so this class exposes the descriptors and their lookup.
    """

    __slots__ = ("_native",)

    def __init__(self, native: Any) -> None:
        object.__setattr__(self, "_native", native)

    @classmethod
    def _wrap(cls, native: Any) -> "RuleSet":
        """Wraps a native rule set (the conversion registry's entry point)."""
        return cls(native)

    @staticmethod
    def new(rules: List[RuleDescriptor]) -> "RuleSet":
        """A rule set from a list of descriptors."""
        return RuleSet(_sys.RuleSet([unwrap(rule) for rule in rules]))

    @property
    def rules(self) -> List[RuleDescriptor]:
        """The descriptors of the rules in this set."""
        return [RuleDescriptor._wrap(rule) for rule in self._native.rules()]

    def get(self, identifier: str) -> Optional[RuleDescriptor]:
        """The descriptor of one rule, or ``None`` when this set has no such rule."""
        found = self._native.get(identifier)
        return None if found is None else RuleDescriptor._wrap(found)

    def is_empty(self) -> bool:
        """Whether the set has no rules."""
        return self._native.is_empty()

    def is_spec_rule(self, identifier: str) -> bool:
        """Whether the set has a *specification* rule with this identifier."""
        return self._native.is_spec_rule(identifier)

    def __len__(self) -> int:
        return len(self._native)

    def __iter__(self) -> Iterator[RuleDescriptor]:
        return iter(self.rules)

    def __repr__(self) -> str:
        return f"RuleSet({len(self)} rules)"


#: The rule set of the library: the specification rules it implements, plus its own diagnostics.
RuleSet.CORE = RuleSet(_sys.RuleSet.CORE)

register(_sys.RuleSet, RuleSet)
register(_sys.RuleDescriptor, RuleDescriptor)


class Issue:
    """One finding of a validation pass.

    An issue of a *specification rule* has the rule id the specification gives it (``10301``,
    ``fbc-21207``, …). An issue of a *library lint* has a name of its own. :attr:`kind` distinguishes the two.
    ``SANITY_CHECK`` has error severity. The other lints describe limitations or unused declarations.
    """

    __slots__ = ("_native",)

    def __init__(self, native: "_sys.SbmlIssue") -> None:
        object.__setattr__(self, "_native", native)

    @classmethod
    def _wrap(cls, native: "_sys.SbmlIssue") -> "Issue":
        return cls(native)

    @property
    def rule(self) -> str:
        """The id of the rule that found the issue."""
        return self._native.rule

    @property
    def kind(self) -> RuleKind:
        """Whether the rule is a specification rule or a library lint."""
        return _rule_kind(self._native.kind)

    @property
    def severity(self) -> Severity:
        """The severity the rule assigns to the issue."""
        return _severity(self._native.severity)

    @property
    def message(self) -> str:
        """A human-readable description of the problem."""
        return self._native.message

    @property
    def location(self) -> str:
        """A readable path to the affected element, with identifiers or sibling positions."""
        return self._native.location

    @property
    def element(self) -> Optional[object]:
        """The XML element the problem was found on (an :class:`biodivine.xml_dom.Element`)."""
        return wrap(self._native.element)

    @property
    def is_spec_rule(self) -> bool:
        """Whether the issue is a violation of a rule of the SBML specification."""
        return self.kind is RuleKind.SPEC_RULE

    @property
    def is_not_validated(self) -> bool:
        """Whether the issue says that part of the document was **not** validated.

        The walk skips a subtree whose type check failed (its typed accessors would be unsafe), and
        reports this issue on its root. Other lints describe coverage limits for a level or package.
        """
        return self._native.is_not_validated()

    def __str__(self) -> str:
        return str(self._native)

    def __repr__(self) -> str:
        return f"Issue({self.rule!r}, {self.severity.name}, {self.message!r})"

    def __eq__(self, other: object) -> bool:
        if not isinstance(other, Issue):
            return NotImplemented
        return (
            self.rule == other.rule
            and self.severity == other.severity
            and self.message == other.message
        )

    def __hash__(self) -> int:
        return hash((self.rule, str(self.severity), self.message))


class ValidationResult:
    """The report of one validation pass: an iterable of :class:`Issue` objects.

    The object is iterable and has a length, so ``for issue in document.validate():`` walks the
    findings and ``if document.validate():`` asks "are there any findings?" (the Python convention
    for a container: a non-empty report is true). Whether the document is *valid* is
    :attr:`is_valid`, which counts only the issues of severity ``ERROR``.
    """

    __slots__ = ("_issues",)

    def __init__(self, issues: List["_sys.SbmlIssue"]) -> None:
        object.__setattr__(self, "_issues", [Issue._wrap(issue) for issue in issues])

    @property
    def issues(self) -> List[Issue]:
        """Every issue, in the order the validation pass found them."""
        return list(self._issues)

    @property
    def errors(self) -> List[Issue]:
        """The issues whose severity is ``ERROR``: the document is not valid SBML."""
        return [issue for issue in self._issues if issue.severity == Severity.ERROR]

    @property
    def warnings(self) -> List[Issue]:
        """The issues whose severity is ``WARNING``."""
        return [issue for issue in self._issues if issue.severity == Severity.WARNING]

    @property
    def lints(self) -> List[Issue]:
        """The diagnostics of this library (the issues whose kind is a library lint)."""
        return [issue for issue in self._issues if not issue.is_spec_rule]

    @property
    def is_valid(self) -> bool:
        """Whether the document has no issue of severity ``ERROR``."""
        return not self.errors

    def __iter__(self) -> Iterator[Issue]:
        return iter(self._issues)

    def __len__(self) -> int:
        return len(self._issues)

    def __getitem__(self, index: int) -> Issue:
        return self._issues[index]

    def __bool__(self) -> bool:
        """``True`` when the report is not empty (the Python convention for a container).

        Use :attr:`is_valid` to ask whether the document passes validation: a report can contain a
        warning or a library lint without the document being invalid.
        """
        return len(self._issues) > 0

    def __repr__(self) -> str:
        return (
            f"ValidationResult({len(self._issues)} issues: "
            f"{len(self.errors)} errors, {len(self.warnings)} warnings)"
        )

    def __str__(self) -> str:
        if not self._issues:
            return "valid"
        return "\n".join(str(issue) for issue in self._issues)


__all__ = [
    "Issue",
    "RuleDescriptor",
    "RuleKind",
    "RuleSet",
    "Severity",
    "ValidationResult",
]
