"""Scan and rename SBML identifiers and inspect the library's reference table."""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from typing import Any, List, Optional, Tuple, Union

from biodivine.xml_dom import Element
from biodivine_sys import sbml as _sys

from ._convert import unwrap, wrap
from .errors import SbmlError
from .objects import CLASSES

Model = CLASSES["Model"]
ModelDefinition = CLASSES["ModelDefinition"]


class ReferenceKind(Enum):
    """The identifier space an attribute references."""

    SID = "sid"
    METAID = "metaid"
    UNIT_SID = "unit_sid"


class ReferenceSiteKind(Enum):
    """Whether a reference is written as an attribute or a MathML identifier."""

    ATTRIBUTE = "attribute"
    MATH_IDENTIFIER = "math_identifier"


class RenameSiteKind(Enum):
    """Whether a rename site is the declaration, an attribute, or a MathML identifier."""

    DECLARATION = "declaration"
    ATTRIBUTE = "attribute"
    MATH_IDENTIFIER = "math_identifier"


class ReferenceBasis(Enum):
    """How the SBML specification or the validator establishes a reference."""

    CHECKED = "checked"
    SPEC_RULE = "spec_rule"
    SPEC_REQUIREMENT = "spec_requirement"


@dataclass(frozen=True)
class ReferenceSite:
    """One reference, with its element, identifier value, and attribute information.

    A MathML text reference has no attribute, namespace, or attribute reference kind.
    """

    element: Element
    attribute: Optional[str]
    namespace: Optional[str]
    kind: ReferenceSiteKind
    reference_kind: Optional[ReferenceKind]
    value: str


@dataclass(frozen=True)
class RenameSite:
    """One declaration or reference found during a rename.

    The `rewritten` flag records whether the site changed. References into a composition
    submodel can be listed with their original identifier.
    """

    element: Element
    attribute: Optional[str]
    kind: RenameSiteKind
    old: str
    new: str
    rewritten: bool


@dataclass(frozen=True)
class ReferenceEntry:
    """One reference attribute and the objects it can name.

    The `evidence` tuple holds rule IDs for `CHECKED` and `SPEC_RULE`, or a description for
    `SPEC_REQUIREMENT`. A `None` target list means any object in the identifier space.
    """

    class_name: str
    class_package: str
    attribute: str
    attribute_package: str
    targets: Optional[Tuple[str, ...]]
    target_package: str
    kind: ReferenceKind
    rewritten: bool
    basis: ReferenceBasis
    evidence: Tuple[str, ...]


class RenameError(SbmlError):
    """A refused identifier rename, with a reason and the identifier that was refused.

    The reason is `invalid_new_id`, `already_taken`, or `unknown`.
    """

    def __init__(self, reason: str, identifier: str, message: str) -> None:
        super().__init__(message)
        self.reason = reason
        self.identifier = identifier


def _entry(raw: Any) -> ReferenceEntry:
    tag, package, attribute, attribute_package, targets, target_package, kind, rewritten, basis, evidence = raw
    return ReferenceEntry(
        tag, package, attribute, attribute_package, None if targets is None else tuple(targets),
        target_package, ReferenceKind(kind), rewritten, ReferenceBasis(basis), tuple(evidence),
    )


#: The typed reference attributes recognized by the SBML library, in library order.
REFERENCE_TABLE = tuple(map(_entry, _sys.REFERENCE_TABLE))


def find_entry(class_name: str, attribute: str) -> Optional[ReferenceEntry]:
    """Look up a reference attribute by its element and attribute local names."""
    raw = _sys.find_entry(class_name, attribute)
    return None if raw is None else _entry(raw)


def _site(raw: Any) -> ReferenceSite:
    element, attribute, namespace, kind, value = raw
    if kind is None:
        site_kind, reference_kind = ReferenceSiteKind.MATH_IDENTIFIER, None
    else:
        site_kind, reference_kind = ReferenceSiteKind.ATTRIBUTE, ReferenceKind(kind)
    return ReferenceSite(wrap(element), attribute, namespace, site_kind, reference_kind, value)


def references_to(model: Union[Model, ModelDefinition], sid: str) -> List[ReferenceSite]:
    """Find references to an identifier in a model or model definition, in document order.

    MathML references shadowed by a local parameter or lambda argument are excluded.
    """
    return [_site(raw) for raw in _sys.references_to(unwrap(model.element), sid)]


def references_to_metaid(model: Union[Model, ModelDefinition], metaid: str) -> List[ReferenceSite]:
    """Find references to a meta identifier in the whole document, in document order."""
    return [_site(raw) for raw in _sys.references_to_metaid(unwrap(model.element), metaid)]


def _renamed(result: Any) -> List[RenameSite]:
    sites, error = result
    if error is not None:
        raise RenameError(*error)
    return [
        RenameSite(wrap(element), attribute, RenameSiteKind(kind), old, new, rewritten)
        for element, attribute, kind, old, new, rewritten in sites
    ]


def rename_sid(model: Union[Model, ModelDefinition], old: str, new: str) -> List[RenameSite]:
    """Rename an identifier in its model scope and report its declaration and references.

    Raises :class:`RenameError` without changing the model if the rename is refused.
    """
    return _renamed(_sys.rename_sid(unwrap(model.element), old, new))


def rename_metaid(model: Union[Model, ModelDefinition], old: str, new: str) -> List[RenameSite]:
    """Rename a meta identifier across the document and report its declaration and references.

    Raises :class:`RenameError` without changing the document if the rename is refused.
    """
    return _renamed(_sys.rename_metaid(unwrap(model.element), old, new))


__all__ = [
    "REFERENCE_TABLE",
    "ReferenceBasis",
    "ReferenceEntry",
    "ReferenceKind",
    "ReferenceSite",
    "ReferenceSiteKind",
    "RenameError",
    "RenameSite",
    "RenameSiteKind",
    "find_entry",
    "references_to",
    "references_to_metaid",
    "rename_metaid",
    "rename_sid",
]
