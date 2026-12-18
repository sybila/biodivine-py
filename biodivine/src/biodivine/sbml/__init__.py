"""Reading, editing and validating SBML documents.

This module is the Python interface of the Rust crate ``biodivine-lib-sbml``. It reads SBML (Level 3
Version 2 and the older levels the library models), exposes the model as a tree of typed objects,
edits it in place, and validates it against the rules of the specification. It is the idiomatic layer
on top of the native ``biodivine_sys.sbml`` module: the native module mirrors the Rust API one to
one, while this module converts arguments, exposes accessors as properties, returns objects of this
package only, and reports failures as exceptions.

Quick start::

    from biodivine import sbml

    document = sbml.read("model.sbml")            # or sbml.reads(source_text)
    print(document.level, document.version)       # 3 2

    result = document.validate()                  # the report; never raises for rule violations
    for issue in result:
        print(issue.rule, issue.severity, issue.message)

    model = document.model
    if model is not None:
        compartments = model.compartments       # a SbmlList, or None when listOfCompartments is absent
        if compartments is not None:
            for compartment in compartments:
                print(compartment.id, compartment.size)

    species = model.create_species()              # creates listOfSpecies if it does not exist
    item = sbml.Species.new_empty(document.root.document)
    item.id = "s1"
    item.compartment = "c1"
    species.append(item)

    document.write("edited.sbml")

The object model
----------------

Every SBML object type is a class of this module, and the objects are *views* of the elements of one
document, not copies: reading an object reads the document, and editing an object edits the document
in place. Three shapes cover the whole model:

* an **attribute** is a property (``species.id``, ``species.compartment``): reading returns the value
  or ``None`` when it is absent, and assigning writes it (``species.id = None`` removes the attribute
  from the document);
* a **child** is a property that returns the child object or ``None`` (``reaction.kinetic_law``), and
  ``reaction.create_kinetic_law()`` creates it when it is absent;
* a **list** is a property that returns an :class:`~biodivine.sbml.SbmlList` of objects or ``None``
  when the ``listOf…`` element is absent (``model.species``), and ``model.create_species()`` creates
  the list.

Validation
----------

Validation is explicit: every check is one function with the rule id of the specification (or, for a
diagnostic of the library itself, a name of its own), a severity and a message. A document that
violates a rule is *not* an error: :meth:`Document.validate` returns the report, and
:meth:`Document.validate_strict` raises :class:`SbmlValidationError` (whose ``issues`` attribute is
the report) when the document has an issue of severity ``ERROR``.

Two distinctions matter when reading a report:

* a **specification rule** (``issue.is_spec_rule``) is a rule of the SBML standard, and its id is
  the id the specification gives it;
* a **library lint** is a diagnostic of this library, such as ``SANITY_CHECK`` (the one of severity ``ERROR``, which means the library cannot interpret an
  element at all), ``not-validated``, ``unused-namespace``, ``unmodelled-level`` and
  ``unmodelled-package``, and ``partially-checked-level`` for Level 2.

Which documents resolve a model is worth knowing before reading a report:

* the root element's own namespace has to be a published SBML namespace, otherwise no model resolves
  and rule ``20101`` reports it;
* the declared ``level`` and ``version`` select the tables of the validation layer, and the namespace
  is the fallback when one of the attributes is missing;
* the pair has to be one this library models. A published pair it does not model resolves no model
  and is named by the ``unmodelled-level`` lint, so "no issues" is never reported for a document
  nothing checked. Level 3 (Versions 1 and 2), Level 2 (Versions 1 to 5) and Level 1 documents all
  parse; of those, Level 3 and Level 2 resolve a model, and Level 1 does not (it reports the
  ``unmodelled-level`` lint).

MathML
------

The formulas of a model are trees of typed MathML nodes: :class:`~biodivine.sbml.MathNode` is one
node (``.kind``, ``.children``, the construction helpers), and :class:`~biodivine.sbml.Math` is the
``<math>`` element that holds one (``kinetic_law.math``).

Extending the library
---------------------

The package data an extension needs is part of this module: the namespace constants (``NS_FBC``,
``NS_LAYOUT``, ``NS_QUAL``, …), the predicates (``is_package_namespace_of``), and
:meth:`Document.activate_package`. The rule table is exposed as data
(:class:`~biodivine.sbml.RuleSet`, :class:`~biodivine.sbml.RuleDescriptor`), so a package can look up
its own rules and report its own issues through :class:`~biodivine.sbml.Issue`; *injecting* a
validator into a document's walk is a Rust-side mechanism of the library
(``ExtensionValidation``), so an extension that adds checks is written in Rust.

Where to read next
------------------

:doc:`/sbml/index` is the guide to this module: the same material with runnable examples, the list of
the packages the library types, and the library lints with their severities. It is the page to read
before this reference.

Threads and interruption
------------------------

A document is a cheap, thread-safe handle: passing it to another thread does not copy the tree.
Reading, writing and validating release the GIL while they work, and on the main thread a Python
signal handler (Ctrl+C, for example) stops them: the handler's exception is raised once the operation
has stopped. An operation that a cancellation trigger stopped instead reports
:class:`~biodivine.sbml.SbmlCancelledError`.
"""

from biodivine_sys.sbml import __version__ as __version__

from .document import Document, read, reads
from .errors import (
    SbmlCancelledError,
    SbmlDocumentError,
    SbmlError,
    SbmlIoError,
    SbmlNestingDepthError,
    SbmlUnsupportedLevelError,
    SbmlValidationError,
    SbmlXmlError,
)
from .list import SbmlList
from .math import (
    OPAQUE_MARKER,
    InfixDiagnostic,
    InfixError,
    PrintedFormula,
    parse_infix,
    print_infix,
    Math,
    MathArity,
    MathConstant,
    MathNode,
    MathNodeKind,
    MathOperator,
    MathSymbol,
    SbmlUnits,
)
from .objects import CLASSES as _CLASSES
from .objects import SbmlObject
from .references import (
    REFERENCE_TABLE,
    ReferenceBasis,
    ReferenceEntry,
    ReferenceKind,
    ReferenceSite,
    ReferenceSiteKind,
    RenameError,
    RenameSite,
    RenameSiteKind,
    find_entry,
    references_to,
    references_to_metaid,
    rename_metaid,
    rename_sid,
)
from .validation import Issue, RuleDescriptor, RuleKind, RuleSet, Severity, ValidationResult

from biodivine_sys import sbml as _sys

from biodivine.xml_dom import Element as _Element
from biodivine.xml_dom._convert import unwrap_element as _unwrap_element

#: Maximum supported element nesting depth during validation.
MAX_DOCUMENT_DEPTH = _sys.MAX_DOCUMENT_DEPTH

# The namespace data an SBML extension needs, as `(prefix, url)` pairs and URL sets.
NS_SBML_CORE = tuple(_sys.NS_SBML_CORE)
NS_MATHML = tuple(_sys.NS_MATHML)
NS_XSI = tuple(_sys.NS_XSI)
NS_HTML = tuple(_sys.NS_HTML)
NS_EMPTY = tuple(_sys.NS_EMPTY)
NS_FBC = tuple(_sys.NS_FBC)
NS_LAYOUT = tuple(_sys.NS_LAYOUT)
NS_QUAL = tuple(_sys.NS_QUAL)
NS_COMP = tuple(_sys.NS_COMP)
NS_GROUPS = tuple(_sys.NS_GROUPS)
NS_REQ = tuple(_sys.NS_REQ)
NS_MULTI = tuple(_sys.NS_MULTI)
NS_DISTRIB = tuple(_sys.NS_DISTRIB)
NS_DYN = tuple(_sys.NS_DYN)
NS_ARRAYS = tuple(_sys.NS_ARRAYS)
URL_SBML_CORE = NS_SBML_CORE[1]
URL_MATHML = NS_MATHML[1]
URL_XSI = NS_XSI[1]
URL_HTML = NS_HTML[1]
URL_EMPTY = NS_EMPTY[1]
URL_PACKAGE_FBC = NS_FBC[1]
URL_PACKAGE_LAYOUT = NS_LAYOUT[1]
URL_PACKAGE_QUAL = NS_QUAL[1]
URL_PACKAGE_COMP = NS_COMP[1]
URL_PACKAGE_GROUPS = NS_GROUPS[1]
URL_PACKAGE_REQ = NS_REQ[1]
URL_PACKAGE_MULTI = NS_MULTI[1]
URL_PACKAGE_DISTRIB = NS_DISTRIB[1]
URL_PACKAGE_DYN = NS_DYN[1]
URL_PACKAGE_ARRAYS = NS_ARRAYS[1]
SBML_ROOT_NAMESPACES = tuple(_sys.SBML_ROOT_NAMESPACES)
FBC_NAMESPACE_URLS = tuple(_sys.FBC_NAMESPACE_URLS)
LAYOUT_NAMESPACE_URLS = tuple(_sys.LAYOUT_NAMESPACE_URLS)
QUAL_NAMESPACE_URLS = tuple(_sys.QUAL_NAMESPACE_URLS)
COMP_NAMESPACE_URLS = tuple(_sys.COMP_NAMESPACE_URLS)
GROUPS_NAMESPACE_URLS = tuple(_sys.GROUPS_NAMESPACE_URLS)
REQ_NAMESPACE_URLS = tuple(_sys.REQ_NAMESPACE_URLS)
MULTI_NAMESPACE_URLS = tuple(_sys.MULTI_NAMESPACE_URLS)
DISTRIB_NAMESPACE_URLS = tuple(_sys.DISTRIB_NAMESPACE_URLS)
DYN_NAMESPACE_URLS = tuple(_sys.DYN_NAMESPACE_URLS)
ARRAYS_NAMESPACE_URLS = tuple(_sys.ARRAYS_NAMESPACE_URLS)

is_package_namespace_of = _sys.is_package_namespace_of
package_of_namespace_url = _sys.package_of_namespace_url
package_urls_of = _sys.package_urls_of
written_url_of = _sys.written_url_of


def set_xsi_type(element: _Element, value: str) -> None:
    """Writes the ``xsi:type`` attribute of an XML element."""
    _sys.set_xsi_type(_unwrap_element(element), value)


# Every object class of the library, exported by name.
_OBJECT_NAMES = sorted(_CLASSES)
globals().update({name: _CLASSES[name] for name in _OBJECT_NAMES})

__all__ = [
    # the version of the library this module wraps
    "__version__",
    # documents
    "Document",
    "MAX_DOCUMENT_DEPTH",
    "read",
    "reads",
    # the object model: the base classes of this module
    "SbmlList",
    "SbmlObject",
    # the object model: every class of the library, re-exported from `objects`
    "AbstractRule",
    "AbstractSpeciesFeature",
    "AbstractTerm",
    "AlgebraicRule",
    "And",
    "Annotation",
    "AnnotationXml",
    "Apply",
    "AssignmentRule",
    "Association",
    "BVar",
    "BindingSiteSpeciesType",
    "BoundingBox",
    "ChangedMath",
    "Ci",
    "Cn",
    "Compartment",
    "CompartmentGlyph",
    "CompartmentReference",
    "Constraint",
    "Csymbol",
    "CubicBezier",
    "Curve",
    "DefaultTerm",
    "Degree",
    "Delay",
    "Deletion",
    "Dimension",
    "Dimensions",
    "DistribInput",
    "DrawFromDistribution",
    "DynElement",
    "Event",
    "EventAssignment",
    "ExternalModelDefinition",
    "FbcReaction",
    "FbcSpecies",
    "FluxObjective",
    "FunctionDefinition",
    "FunctionTerm",
    "GeneProduct",
    "GeneProductAssociation",
    "GeneProductRef",
    "GeneralGlyph",
    "GraphicalObject",
    "Group",
    "InSpeciesTypeBond",
    "Index",
    "InitialAssignment",
    "IntraSpeciesReaction",
    "KineticLaw",
    "Lambda",
    "Layout",
    "LineSegment",
    "LocalParameter",
    "Logbase",
    "Member",
    "Model",
    "ModelDefinition",
    "ModifierSpeciesReference",
    "MultiSpeciesType",
    "Objective",
    "Or",
    "Otherwise",
    "OutwardBindingSite",
    "Parameter",
    "Piece",
    "Piecewise",
    "Point",
    "Port",
    "PossibleSpeciesFeatureValue",
    "Priority",
    "QualInput",
    "QualOutput",
    "QualitativeSpecies",
    "RateRule",
    "Reaction",
    "ReactionGlyph",
    "ReferenceGlyph",
    "ReplacedBy",
    "ReplacedElement",
    "SBaseRef",
    "Semantics",
    "Sep",
    "SpatialComponent",
    "Species",
    "SpeciesFeature",
    "SpeciesFeatureType",
    "SpeciesFeatureValue",
    "SpeciesGlyph",
    "SpeciesReference",
    "SpeciesReferenceGlyph",
    "SpeciesType",
    "SpeciesTypeComponentIndex",
    "SpeciesTypeComponentMapInProduct",
    "SpeciesTypeInstance",
    "SubListOfSpeciesFeatures",
    "Submodel",
    "TextGlyph",
    "Transition",
    "Trigger",
    "UncertParameter",
    "UncertSpan",
    "UncertStatistic",
    "Uncertainty",
    "Unit",
    "UnitDefinition",
    # validation
    "Issue",
    "RuleDescriptor",
    "RuleKind",
    "RuleSet",
    "Severity",
    "ValidationResult",
    # math
    "InfixDiagnostic",
    "InfixError",
    "Math",
    "MathArity",
    "MathConstant",
    "MathNode",
    "MathNodeKind",
    "MathOperator",
    "MathSymbol",
    "OPAQUE_MARKER",
    "PrintedFormula",
    "SbmlUnits",
    "parse_infix",
    "print_infix",
    # references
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
    # extensions: the namespace constants
    "ARRAYS_NAMESPACE_URLS",
    "COMP_NAMESPACE_URLS",
    "DISTRIB_NAMESPACE_URLS",
    "DYN_NAMESPACE_URLS",
    "FBC_NAMESPACE_URLS",
    "GROUPS_NAMESPACE_URLS",
    "LAYOUT_NAMESPACE_URLS",
    "MULTI_NAMESPACE_URLS",
    "NS_ARRAYS",
    "NS_COMP",
    "NS_DISTRIB",
    "NS_DYN",
    "NS_EMPTY",
    "NS_FBC",
    "NS_GROUPS",
    "NS_HTML",
    "NS_LAYOUT",
    "NS_MATHML",
    "NS_MULTI",
    "NS_QUAL",
    "NS_REQ",
    "NS_SBML_CORE",
    "NS_XSI",
    "QUAL_NAMESPACE_URLS",
    "REQ_NAMESPACE_URLS",
    "SBML_ROOT_NAMESPACES",
    "URL_EMPTY",
    "URL_HTML",
    "URL_MATHML",
    "URL_PACKAGE_ARRAYS",
    "URL_PACKAGE_COMP",
    "URL_PACKAGE_DISTRIB",
    "URL_PACKAGE_DYN",
    "URL_PACKAGE_FBC",
    "URL_PACKAGE_GROUPS",
    "URL_PACKAGE_LAYOUT",
    "URL_PACKAGE_MULTI",
    "URL_PACKAGE_QUAL",
    "URL_PACKAGE_REQ",
    "URL_SBML_CORE",
    "URL_XSI",
    # extensions: the predicates over a namespace
    "is_package_namespace_of",
    "package_of_namespace_url",
    "package_urls_of",
    "set_xsi_type",
    "written_url_of",
    # errors
    "SbmlCancelledError",
    "SbmlDocumentError",
    "SbmlError",
    "SbmlIoError",
    "SbmlNestingDepthError",
    "SbmlUnsupportedLevelError",
    "SbmlValidationError",
    "SbmlXmlError",
]
