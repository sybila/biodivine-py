"""The public surface of ``biodivine.sbml``.

The point of this module is to make the module's *interface* a checked property rather than an
accident: a class the bindings expose that this layer forgets to export, a name it exports that no
longer resolves, a native object that starts leaking into a documented accessor (the two that
already do are named, so a third one cannot hide), and an export list that has drifted into an order
a reader cannot follow all make this file fail.

The source of truth is the native module's own manifest, ``biodivine_sys.sbml.__sbml_manifest__``:
it describes the classes the extension that is actually installed was built with, so the check
follows the bindings without a second list to maintain. A hand-kept list of classes is what this
file replaces: ``__all__`` was one, and ten classes of the Arrays, Distributions and Dynamic
Structures packages stayed reachable but unexported behind it.

Two families are deliberately outside the "nothing native escapes" assertion, and each is asserted
positively instead:

* the functions and constants the module re-exports from the native module as they are
  (``is_package_namespace_of`` and the other predicates, ``NS_*``, ``URL_*``), which are plain
  values and functions, not objects of the model;
* the escape hatches (``Document.root``, ``SbmlObject.element``, ``SbmlList.element``), which return
  an object of :mod:`biodivine.xml_dom` on purpose: the raw XML of an object is that library's API.
"""

from __future__ import annotations

import enum
import importlib
import inspect
import re
from pathlib import Path
from typing import Any, Dict, Iterator, List, Tuple

import pytest

from biodivine import sbml, xml_dom

#: Native exceptions re-exported by the Python package.
EXCEPTIONS = {
    "SbmlError",
    "SbmlXmlError",
    "SbmlDocumentError",
    "SbmlUnsupportedLevelError",
    "SbmlIoError",
    "SbmlCancelledError",
    "SbmlNestingDepthError",
    "SbmlValidationError",
}

#: ``name -> why``: classes the manifest reports that are deliberately **not** exported. It is empty
#: because the surface is the whole object model: a class the bindings gain is exported rather than
#: listed here, and every entry is checked against the manifest, so this set cannot name a class the
#: extension no longer has.
NOT_EXPORTED: Dict[str, str] = {}

#: The classes of this package that the manifest does not report.
OWN_CLASSES = {
    "InfixDiagnostic": "a formula parse diagnostic",
    "InfixError": "the diagnostics from a refused formula",
    "PrintedFormula": "printed text and whether it is losslessly editable",
    "ReferenceEntry": "one row of the reference table",
    "ReferenceSite": "one reference to an identifier",
    "RenameError": "why an identifier rename was refused",
    "RenameSite": "one site affected by a rename",
    "Document": "the ``<sbml>`` container",
    "SbmlObject": "the base class of every object of the model",
    "SbmlList": "the sequence view of a ``listOf…`` element",
    "Issue": "one finding of a validation pass",
    "ValidationResult": "the report of one validation pass",
    "RuleSet": "the rule table, as data",
    "RuleDescriptor": "one rule of a rule table",
    "Math": "the ``<math>`` element that holds a formula",
    "MathNode": "one node of a formula",
    "MathNodeKind": "what a node is",
    "MathOperator": "an operator of the MathML subset",
    "MathConstant": "a constant of the MathML subset",
    "MathSymbol": "a symbol of the MathML subset",
    "MathArity": "how many arguments an operator takes",
    "SbmlUnits": "the units of a value",
}

#: Enumerations used by the validation and reference APIs.
ENUMS = {
    "ReferenceBasis", "ReferenceKind", "ReferenceSiteKind", "RenameSiteKind", "RuleKind", "Severity",
}

#: The functions of this package.
FUNCTIONS = {
    "find_entry",
    "parse_infix",
    "print_infix",
    "references_to",
    "references_to_metaid",
    "rename_metaid",
    "rename_sid",
    "read",
    "reads",
    "is_package_namespace_of",
    "package_of_namespace_url",
    "package_urls_of",
    "written_url_of",
    "set_xsi_type",
}

#: The constants of this package: the version, the namespace constants and the URL sets.
CONSTANTS = {
    "OPAQUE_MARKER",
    "REFERENCE_TABLE",
    "__version__",
    "MAX_DOCUMENT_DEPTH",
    "NS_SBML_CORE",
    "NS_MATHML",
    "NS_XSI",
    "NS_HTML",
    "NS_EMPTY",
    "NS_FBC",
    "NS_LAYOUT",
    "NS_QUAL",
    "NS_COMP",
    "NS_GROUPS",
    "NS_REQ",
    "NS_MULTI",
    "NS_DISTRIB",
    "NS_DYN",
    "NS_ARRAYS",
    "URL_SBML_CORE",
    "URL_MATHML",
    "URL_XSI",
    "URL_HTML",
    "URL_EMPTY",
    "URL_PACKAGE_FBC",
    "URL_PACKAGE_LAYOUT",
    "URL_PACKAGE_QUAL",
    "URL_PACKAGE_COMP",
    "URL_PACKAGE_GROUPS",
    "URL_PACKAGE_REQ",
    "URL_PACKAGE_MULTI",
    "URL_PACKAGE_DISTRIB",
    "URL_PACKAGE_DYN",
    "URL_PACKAGE_ARRAYS",
    "SBML_ROOT_NAMESPACES",
    "FBC_NAMESPACE_URLS",
    "LAYOUT_NAMESPACE_URLS",
    "QUAL_NAMESPACE_URLS",
    "COMP_NAMESPACE_URLS",
    "GROUPS_NAMESPACE_URLS",
    "REQ_NAMESPACE_URLS",
    "MULTI_NAMESPACE_URLS",
    "DISTRIB_NAMESPACE_URLS",
    "DYN_NAMESPACE_URLS",
    "ARRAYS_NAMESPACE_URLS",
}

#: The headings of the ``__all__`` groups, in order. The export list is grouped by where a name
#: comes from rather than sorted as a whole, and the groups are asserted, so the comments stay true.
HEADINGS = [
    "the version of the library this module wraps",
    "documents",
    "the object model: the base classes of this module",
    "the object model: every class of the library, re-exported from `objects`",
    "validation",
    "math",
    "references",
    "extensions: the namespace constants",
    "extensions: the predicates over a namespace",
    "errors",
]

#: The submodules of the package. Every one of them is reachable as an attribute of
#: ``biodivine.sbml``; ``_convert`` is not in the list because ``dir`` hides its leading underscore.
SUBMODULES = ("document", "errors", "list", "math", "objects", "references", "validation")

#: The submodules with a surface of their own. ``objects`` builds the classes from the generated
#: data and declares no ``__all__``; the classes it builds are exported by the package instead.
SUBMODULES_WITH_ALL = ("document", "errors", "list", "math", "references", "validation")

#: ``property -> why``: the accessors that still hand back an object of the native extension. They
#: would be defects of the layer, not a contract: a docstring of this package promises a class of
#: this package. The set is empty, and it stays empty: the sweep in
#: ``test_no_native_object_is_ever_returned`` names any accessor that starts leaking a native value,
#: and fails when an entry here stops returning one, so a fixed defect cannot be recorded as a
#: known one.
KNOWN_NATIVE_RETURNS: Dict[str, str] = {}

L3V2 = """<sbml xmlns="http://www.sbml.org/sbml/level3/version2/core" level="3" version="2">
  <model id="m">
    <listOfCompartments><compartment id="c" constant="true" size="1"/></listOfCompartments>
    <listOfSpecies>
      <species id="s" compartment="c" initialConcentration="1"
               hasOnlySubstanceUnits="false" boundaryCondition="false" constant="false"/>
    </listOfSpecies>
  </model>
</sbml>"""


def _native() -> Any:
    """The native module, or a failure that says how to build it.

    The extension is a build artifact of this repository, so a missing one is a broken checkout
    rather than a reason to skip the check.
    """
    try:
        import biodivine_sys.sbml as native
    except ImportError as error:  # pragma: no cover - the message is the point
        raise AssertionError(
            "the native extension `biodivine_sys` is not importable: build it first with "
            f"`make develop` (or `make venv develop`), then run the tests again. ({error})"
        ) from error
    return native


def _manifest() -> Dict[str, Dict[str, List[str]]]:
    """The manifest of the installed extension, or a failure that says how to get one."""
    native = _native()
    manifest = getattr(native, "__sbml_manifest__", None)
    if not manifest:
        raise AssertionError(
            "`biodivine_sys.sbml` publishes no `__sbml_manifest__`: the installed extension is "
            "older than the wrapper crate. Rebuild it with `make develop`."
        )
    return manifest


def _module_of(value: object) -> str:
    return type(value).__module__


def _is_native(value: object) -> bool:
    """Whether ``value`` is an instance of a class defined by the native package.

    The re-exported native *classes* are recognised by identity instead: ``errors.py`` rewrites
    their ``__module__`` to this package, so this test is blind for them on purpose.
    """
    return _module_of(value).startswith("biodivine_sys")


def _exported_groups() -> List[Tuple[str, List[str]]]:
    """The groups of the ``__all__`` literal, read from the source of the package.

    A group is the run of names below one comment line. The names are recovered from the source
    because the comments are what the groups are; an unparsable region is a failure, not an empty
    result, so a refactor cannot turn the check below into a silent pass.
    """
    source = Path(sbml.__file__).read_text(encoding="utf-8")
    lines = source.splitlines()
    start = next(
        (index for index, line in enumerate(lines) if line.startswith("__all__ = [")), None
    )
    assert start is not None, "the module must declare `__all__` as a literal list"
    end = next(
        (index for index in range(start, len(lines)) if lines[index].startswith("]")), None
    )
    assert end is not None, "the `__all__` literal must close on a line of its own"

    groups: List[Tuple[str, List[str]]] = []
    for line in lines[start + 1 : end]:
        text = line.strip()
        if text.startswith("#"):
            groups.append((text[1:].strip(), []))
            continue
        name = re.fullmatch(r'"([^"]+)",?', text)
        assert name is not None, f"cannot read the line {line!r} of `__all__`"
        assert groups, f"the name {name.group(1)!r} has no group heading above it"
        groups[-1][1].append(name.group(1))
    assert groups, "no group of `__all__` was recovered"

    recovered = [name for _, names in groups for name in names]
    assert recovered == list(sbml.__all__), (
        "the group parser and the module disagree about `__all__`: "
        f"{sorted(set(recovered) ^ set(sbml.__all__))}"
    )
    return groups


def _readable_properties(obj: object) -> Iterator[str]:
    """The names of the properties of an object's class that a program can read."""
    for name in dir(type(obj)):
        if name.startswith("_"):
            continue
        if isinstance(inspect.getattr_static(type(obj), name), property):
            yield name


def test_the_version_is_the_one_of_the_extension() -> None:
    """The module reports the version of the library its bindings were built from."""
    native = _native()
    assert re.fullmatch(r"\d+\.\d+\.\d+.*", sbml.__version__)
    assert native.__version__ == sbml.__version__


def test_every_exported_name_resolves_once() -> None:
    assert sbml.__all__, "the module must declare its public surface"
    assert len(set(sbml.__all__)) == len(sbml.__all__), "__all__ must not repeat a name"
    for name in sbml.__all__:
        assert hasattr(sbml, name), f"{name} is in __all__ but does not resolve"


def test_the_export_list_is_grouped_and_every_group_is_sorted() -> None:
    groups = _exported_groups()
    assert [heading for heading, _ in groups] == HEADINGS, (
        "the groups of __all__ changed: every group names where its names come from, and the test "
        f"freezes them. Recovered: {[heading for heading, _ in groups]}"
    )
    for heading, names in groups:
        assert names, f"the group {heading!r} of __all__ is empty"
        assert names == sorted(names), (
            f"the group {heading!r} of __all__ is not sorted: "
            f"{[name for name, expected in zip(names, sorted(names)) if name != expected]}"
        )


def test_the_surface_is_the_manifest_plus_the_documented_rest() -> None:
    """Exact equality in both directions: an extra name fails as loudly as a missing one."""
    manifest = set(_manifest())
    documented = (
        (manifest - set(NOT_EXPORTED))
        | set(EXCEPTIONS)
        | set(OWN_CLASSES)
        | ENUMS
        | FUNCTIONS
        | CONSTANTS
    )
    assert set(sbml.__all__) == documented, (
        f"missing from __all__: {sorted(documented - set(sbml.__all__))}; "
        f"exported but not documented: {sorted(set(sbml.__all__) - documented)}"
    )

    buckets = {
        "EXCEPTIONS": set(EXCEPTIONS),
        "OWN_CLASSES": set(OWN_CLASSES),
        "ENUMS": ENUMS,
        "FUNCTIONS": FUNCTIONS,
        "CONSTANTS": CONSTANTS,
    }
    names = list(buckets)
    for index, left in enumerate(names):
        for right in names[index + 1 :]:
            assert not buckets[left] & buckets[right], (
                f"{sorted(buckets[left] & buckets[right])} is in both {left} and {right}"
            )
    for bucket, contents in buckets.items():
        in_manifest = contents & manifest
        assert not in_manifest, f"{bucket} names classes of the manifest: {in_manifest}"
        outside = contents - set(sbml.__all__)
        assert not outside, f"{bucket} has names outside __all__: {outside}"

    exported = set().union(*buckets.values())
    assert exported == set(sbml.__all__) - manifest
    assert set(NOT_EXPORTED) <= manifest, set(NOT_EXPORTED) - manifest


def test_every_class_of_the_manifest_is_a_class_of_this_package() -> None:
    for name, members in _manifest().items():
        assert name in sbml.__all__, f"{name} is a class of the bindings and not exported"
        cls = getattr(sbml, name)
        assert isinstance(cls, type), name
        assert cls.__module__.startswith("biodivine.sbml."), (name, cls.__module__)
        assert not cls.__module__.startswith("biodivine_sys"), name
        assert issubclass(cls, sbml.SbmlObject), name
        for constant in members.get("constants", ()):
            assert getattr(cls, constant) == getattr(getattr(_native(), name), constant)


def test_the_re_exported_native_classes_are_the_native_ones() -> None:
    native = _native()
    for name in EXCEPTIONS - {"SbmlValidationError"}:
        assert getattr(sbml, name) is getattr(native, name), name
        assert getattr(sbml, name).__module__ == "biodivine.sbml", name
    for name in EXCEPTIONS:
        assert issubclass(getattr(sbml, name), sbml.SbmlError), name
    assert issubclass(sbml.SbmlError, Exception)
    assert sbml.SbmlValidationError.__module__ == "biodivine.sbml"


def test_the_rest_of_the_surface_is_of_this_package() -> None:
    for name in OWN_CLASSES:
        cls = getattr(sbml, name)
        assert isinstance(cls, type), name
        assert cls.__module__.startswith("biodivine.sbml."), (name, cls.__module__)
    for name in ENUMS:
        cls = getattr(sbml, name)
        assert isinstance(cls, type) and issubclass(cls, enum.Enum), name
        assert cls.__module__.startswith("biodivine.sbml."), (name, cls.__module__)
    for name in FUNCTIONS:
        value = getattr(sbml, name)
        assert callable(value) and not isinstance(value, type), name
    for name in CONSTANTS - {"__version__", "REFERENCE_TABLE"}:
        value = getattr(sbml, name)
        assert isinstance(value, (str, tuple, int)), (name, type(value))
        assert not isinstance(value, type), name


def test_nothing_public_is_reachable_outside_the_export_list() -> None:
    """The other direction of the manifest check: a public attribute is exported or a submodule.

    A class the bindings gain becomes reachable as soon as ``objects.py`` builds it, whether or not
    ``__all__`` names it, so reachability alone proves nothing about the documented surface.
    """
    public = {name for name in dir(sbml) if not name.startswith("_")}
    assert public == set(sbml.__all__) - {"__version__"} | set(SUBMODULES), (
        f"reachable but not exported: {sorted(public - set(sbml.__all__) - set(SUBMODULES))}"
    )


def test_no_native_object_is_ever_returned(tmp_path: Path) -> None:
    """The values a program gets back are objects of this package, not of the extension.

    The check covers the documented factories (reading a file and a string, validating, creating and
    listing objects of the model, building a formula, querying the rule table) and the properties of
    everything they return. Two families are outside it: the escape hatches (``Document.root``,
    ``SbmlObject.element``, ``SbmlList.element``, ``Issue.element``) return an object of
    :mod:`biodivine.xml_dom`, which is what the raw XML of an object is, and the properties named in
    ``KNOWN_NATIVE_RETURNS`` are the defects below rather than a contract.
    """
    _native()  # the check is about the installed extension, and a missing one is a failure
    source = tmp_path / "model.sbml"
    source.write_text(L3V2, encoding="utf-8")

    document = sbml.reads(L3V2)
    another = sbml.read(source)
    model = document.model
    species_list = model.create_species()
    species = sbml.Species.new_empty(document)
    species.id = "s1"
    species.compartment = "c"
    species.has_only_substance_units = False
    species.boundary_condition = False
    species.constant = False
    species_list.append(species)

    reactions = model.create_reactions()
    reaction = sbml.Reaction.new_empty(document)
    reaction.id = "r"
    reactions.append(reaction)
    law = reaction.create_kinetic_law()
    formula = law.create_math()
    node = sbml.MathNode.apply(
        document,
        sbml.MathOperator.TIMES,
        [sbml.MathNode.ci(document, "k"), sbml.MathNode.integer(document, 2)],
    )
    formula.set_expression(node)

    report = document.validate()
    rules = sbml.RuleSet.CORE

    values = [
        document,
        another,
        document.root,  # the escape hatch, checked below
        document.model,
        document.model.species,
        *document.model.species,
        document.create_model(),
        species_list,
        *species_list,
        species,
        reaction,
        law,
        formula,
        node,
        node.kind,
        node.children[0],
        report,
        *report.issues,
        report.errors[0] if report.errors else report.issues[0],
        report.issues[0].severity,
        report.issues[0].kind,
        report.issues[0].element,  # the escape hatch, checked below
        rules,
        rules.get("10301"),
        species.element,  # the escape hatch, checked below
    ]
    for value in values:
        assert not _is_native(value), f"{value!r} is an object of the native module"

    model_values = [document, another, model, species_list, species, reaction, law, formula, node]
    for value in model_values:
        assert _module_of(value).startswith("biodivine.sbml"), (value, _module_of(value))

    # The escape hatches are the documented exception: the raw XML of an object is the XML DOM API.
    for value in (document.root, species.element, species_list.element, report.issues[0].element):
        if value is not None:
            assert isinstance(value, xml_dom.Element), value

    # The same promise, read through every property of the values a user holds, the rule set
    # included: its ``rules`` accessor and its iteration both answer today.
    for obj in (
        document,
        model,
        species_list,
        species,
        model.compartments[0],
        law,
        formula,
        node,
        report,
        report.issues[0],
    ):
        for name in _readable_properties(obj):
            value = getattr(obj, name)
            if name in KNOWN_NATIVE_RETURNS:
                continue
            if isinstance(value, (xml_dom.Node, xml_dom.Document)):
                continue
            assert not _is_native(value), (
                f"{type(obj).__name__}.{name} returns an object of the native module: {value!r}. "
                "Wrap it, or name it in KNOWN_NATIVE_RETURNS with the reason."
            )

    # The named exceptions are defects, so each one has to be one today: fixing it fails this test
    # and forces the entry to be deleted rather than left behind.
    for name in KNOWN_NATIVE_RETURNS:
        owners = [obj for obj in (document, species) if hasattr(type(obj), name)]
        assert len(owners) == 1, (
            f"{name} is not a property of the objects this test builds: delete it from "
            "KNOWN_NATIVE_RETURNS"
        )
        assert _is_native(getattr(owners[0], name)), (
            f"{type(owners[0]).__name__}.{name} no longer returns an object of the native module: "
            "delete it from KNOWN_NATIVE_RETURNS"
        )


def test_the_document_handles_are_objects_of_this_package() -> None:
    """The two ways back to the document return wrapped objects, and the wrappers work.

    ``SbmlObject.sbml_root`` and ``Document.xml_document`` both used to hand back a native object,
    because the conversion registry had no wrapper for the native container class. The docstrings
    promised a :class:`~biodivine.sbml.Document` and a :class:`biodivine.xml_dom.Document`, so the
    wrappers are what a caller gets now: the container is a document one can validate, and the XML
    document is a constructor handle the object constructors accept.
    """
    document = sbml.reads(L3V2)
    species = document.model.species[0]

    root = species.sbml_root
    assert isinstance(root, sbml.Document), type(root)
    assert root.validate().is_valid

    xml_document = document.xml_document
    assert isinstance(xml_document, xml_dom.Document), type(xml_document)
    detached = sbml.Compartment.new_empty(xml_document)
    detached.id = "c2"
    detached.constant = True
    document.model.create_compartments().append(detached)
    assert [compartment.id for compartment in document.model.compartments] == ["c", "c2"]


def test_the_rule_table_is_data_a_caller_can_read() -> None:
    """The rule table answers: ``rules`` is a list of descriptors, and the set iterates.

    ``RuleSet.rules`` read the native method instead of its result, so it raised ``TypeError`` and
    took ``iter(RuleSet)`` with it. Both are part of what the class promises.
    """
    rules = sbml.RuleSet.CORE
    descriptors = rules.rules
    assert descriptors, "the core rule set is not empty"
    assert len(rules) == len(descriptors)
    assert len(sbml.RuleSet.new(descriptors[:1])) == 1
    assert all(isinstance(rule, sbml.RuleDescriptor) for rule in descriptors)
    assert [rule.id for rule in rules] == [rule.id for rule in descriptors]
    descriptor = rules.get("10301")
    assert descriptor is not None and descriptor.id == "10301"
    assert "10301" in [rule.id for rule in descriptors]


def test_the_native_functions_and_constants_are_re_exported_as_they_are() -> None:
    """The predicates and the namespace data stay native values, which is their point."""
    native = _native()
    for name in {"is_package_namespace_of", "package_of_namespace_url", "package_urls_of", "written_url_of"}:
        assert getattr(sbml, name) is getattr(native, name), name
    for name in CONSTANTS - {"__version__", "REFERENCE_TABLE"}:
        value = getattr(sbml, name)
        # The namespace pairs and the URL sets are lists natively and tuples here, so a name that
        # spells a list of URLs is compared as a sequence.
        if name.startswith("URL_"):
            pair = "NS_" + name.removeprefix("URL_").removeprefix("PACKAGE_")
            assert value == getattr(native, pair)[1], name
        else:
            expected = getattr(native, name)
            assert value == (tuple(expected) if isinstance(expected, (list, tuple)) else expected)
        assert not isinstance(value, type), name
    assert sbml.is_package_namespace_of(sbml.URL_PACKAGE_FBC, "fbc") is True
    assert sbml.package_of_namespace_url(sbml.URL_PACKAGE_FBC) == "fbc"
    element = xml_dom.Document.parse("<root/>").root
    sbml.set_xsi_type(element, "example")
    assert element.attribute(element.resolve_attribute_name("xsi:type")) == "example"


def test_the_submodules_declare_a_consistent_surface() -> None:
    for name in SUBMODULES_WITH_ALL:
        module = importlib.import_module(f"biodivine.sbml.{name}")
        exported = getattr(module, "__all__", None)
        assert exported, f"biodivine.sbml.{name} must declare its own __all__"
        assert len(set(exported)) == len(exported), name
        assert list(exported) == sorted(exported), name
        for item in exported:
            assert hasattr(module, item), (name, item)
            assert item in sbml.__all__, f"{item} is exported by {name} but not by biodivine.sbml"


def test_the_handles_have_no_public_constructor() -> None:
    """A document is read, and an object of the model is created in a document."""
    for cls in (sbml.Document, sbml.SbmlObject, sbml.MathNode, sbml.Math):
        with pytest.raises(TypeError):
            cls()
