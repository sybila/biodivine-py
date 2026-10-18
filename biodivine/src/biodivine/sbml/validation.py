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
"""

from __future__ import annotations

from typing import Iterator, List, Optional

from biodivine_sys import sbml as _sys

from ._convert import wrap

#: Whether an issue is a rule of the SBML specification or a diagnostic of this library.
RuleKind = _sys.RuleKind
#: How serious an issue is: ``Severity.ERROR``, ``Severity.WARNING`` or ``Severity.INFO``.
Severity = _sys.SbmlIssueSeverity
#: The metadata of one rule.
RuleDescriptor = _sys.RuleDescriptor
#: A set of rule descriptors, looked up by rule id.
RuleSet = _sys.RuleSet

RuleKind.__module__ = "biodivine.sbml"
Severity.__module__ = "biodivine.sbml"


class Issue:
    """One finding of a validation pass.

    An issue of a *specification rule* has the rule id the specification gives it (``10301``,
    ``fbc-21207``, …). An issue of a *library lint* has a name of its own (``not-validated``,
    ``unused-namespace``, ``unmodelled-level``): the document is valid SBML without it, and the
    library reports it because a caller should know. :attr:`kind` tells the two apart.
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
        return self._native.kind

    @property
    def severity(self) -> Severity:
        """The severity the rule assigns to the issue."""
        return self._native.severity

    @property
    def message(self) -> str:
        """A human-readable description of the problem."""
        return self._native.message

    @property
    def element(self) -> Optional[object]:
        """The XML element the problem was found on (an :class:`biodivine.xml_dom.Element`)."""
        return wrap(self._native.element)

    @property
    def is_spec_rule(self) -> bool:
        """Whether the issue is a violation of a rule of the SBML specification."""
        return bool(self.kind.is_spec_rule)

    @property
    def is_not_validated(self) -> bool:
        """Whether the issue says that part of the document was **not** validated.

        The walk skips a subtree whose type check failed (its typed accessors would be unsafe), and
        reports one such issue for it. A report without one means that every object of the document
        was walked.
        """
        return self._native.is_not_validated()

    def __str__(self) -> str:
        return f"[{self.rule}] {self.message}"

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
