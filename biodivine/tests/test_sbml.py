"""Tests of the ``biodivine.sbml`` module.

The tests exercise the public API only: reading, inspecting, editing, validating and writing a
document, the older levels, the exception hierarchy, the MathML layer and the interruption of a long
operation. Two of them check properties of the *layer* rather than of a document: that no native
object escapes (the promise the documentation makes) and that the generated data file is current.
"""

from __future__ import annotations

import os
import signal
import subprocess
import sys
import threading

import pytest

from biodivine import sbml

L3V2 = """<?xml version="1.0" encoding="UTF-8"?>
<sbml xmlns="http://www.sbml.org/sbml/level3/version2/core" level="3" version="2">
  <model>
    <listOfCompartments>
      <compartment id="c" constant="true" size="1"/>
    </listOfCompartments>
    <listOfSpecies>
      <species id="s" compartment="c" initialConcentration="1"
               hasOnlySubstanceUnits="false" boundaryCondition="false" constant="false"/>
    </listOfSpecies>
  </model>
</sbml>
"""

L2V4 = """<?xml version="1.0" encoding="UTF-8"?>
<sbml xmlns="http://www.sbml.org/sbml/level2/version4" level="2" version="4">
  <model>
    <listOfCompartments>
      <compartment id="c" size="1"/>
    </listOfCompartments>
    <listOfSpecies>
      <species id="s" compartment="c" initialConcentration="1"/>
    </listOfSpecies>
  </model>
</sbml>
"""

L1V2 = """<?xml version="1.0" encoding="UTF-8"?>
<sbml xmlns="http://www.sbml.org/sbml/level1" level="1" version="2">
  <model/>
</sbml>
"""


def test_read_and_inspect():
    document = sbml.reads(L3V2)
    assert document.level == 3
    assert document.version == 2
    assert repr(document).startswith("Document(level=3, version=2")

    model = document.model
    assert model is not None
    compartments = model.compartments
    assert isinstance(compartments, sbml.SbmlList)
    assert len(compartments) == 1
    compartment = compartments[0]
    assert isinstance(compartment, sbml.Compartment)
    assert compartment.id == "c"
    assert compartment.size == 1.0
    assert compartment.constant is True

    species = model.species[0]
    assert species.id == "s"
    assert species.compartment == "c"
    assert species.initial_concentration == 1.0


def test_clear_attributes_in_existing_fbc_document():
    source = L3V2.replace(
        'level="3" version="2"',
        'level="3" version="2" '
        'xmlns:flux="http://www.sbml.org/sbml/level3/version1/fbc/version1" '
        'flux:required="false"',
    ).replace(
        "<model>", '<model flux:strict="false">'
    ).replace(
        "</model>",
        '<flux:listOfObjectives flux:activeObjective="growth">'
        '<flux:objective flux:id="growth" flux:type="maximize"/>'
        '</flux:listOfObjectives></model>',
    )
    document = sbml.reads(source)
    model = document.model

    assert model.active_objective == "growth"
    assert model.strict is False
    model.clear_active_objective()
    model.strict = None

    assert model.active_objective is None
    assert model.strict is None
    assert model.objectives[0].id == "growth"
    xml = document.to_string()
    assert "flux:activeObjective" not in xml
    assert "flux:strict" not in xml
    assert sbml.URL_PACKAGE_FBC not in xml


def test_required_unit_definition_id_can_be_edited_on_an_incomplete_element():
    document = sbml.reads(L3V2)
    unit = sbml.UnitDefinition.new_empty(document)
    assert unit.id is None
    unit.id = "speed"
    assert unit.id == "speed"
    unit.id = None
    assert unit.id is None


def test_read_from_a_file(tmp_path):
    path = tmp_path / "model.sbml"
    path.write_text(L3V2, encoding="utf-8")
    document = sbml.read(path)
    assert document.model is not None

    out = tmp_path / "copy.sbml"
    document.write(out)
    assert "listOfSpecies" in out.read_text(encoding="utf-8")


def test_validate_a_clean_document():
    document = sbml.reads(L3V2)
    result = document.validate()
    assert isinstance(result, sbml.ValidationResult)
    assert len(result) == 0
    assert result.is_valid
    assert not result  # the result is false when the document is valid
    assert list(result) == []
    assert document.is_valid


def test_validate_reports_rule_violations():
    # Two species with the same identifier: rule 10301 (identifiers are unique in a model).
    duplicate = (
        '<species id="s" compartment="c" hasOnlySubstanceUnits="false" '
        'boundaryCondition="false" constant="false"/>'
    )
    source = L3V2.replace("</listOfSpecies>", duplicate + "</listOfSpecies>")
    document = sbml.reads(source)
    result = document.validate()
    assert result, "the report is non-empty when the document has issues"
    assert not result.is_valid
    rules = {issue.rule for issue in result.errors}
    assert "10301" in rules
    issue = next(issue for issue in result if issue.rule == "10301")
    assert issue.is_spec_rule
    assert issue.severity == sbml.Severity.ERROR
    assert issue.message
    assert issue.location and issue.location in str(issue)
    assert repr(issue).startswith("Issue('10301'")
    assert issue.element is not None

    with pytest.raises(sbml.SbmlValidationError) as caught:
        document.validate_strict()
    assert caught.value.issues.errors


def test_an_older_level_resolves_a_model():
    # Level 2 is modelled by the library, so a Level 2 document resolves its model ...
    document = sbml.reads(L2V4)
    assert document.level == 2
    assert document.version == 4
    model = document.model
    assert model is not None
    assert model.species[0].id == "s"
    partial, = [issue for issue in document.issues.lints if issue.rule == "partially-checked-level"]
    assert partial.severity is sbml.Severity.INFO

    # ... while Level 1 is published but not modelled: the document parses, resolves no model, and
    # says so with a lint instead of reporting nothing.
    level1 = sbml.reads(L1V2)
    assert level1.level == 1
    assert level1.model is None
    rules = [issue.rule for issue in level1.validate()]
    assert rules == ["unmodelled-level"]
    assert level1.validate().lints


def test_edit_a_document():
    document = sbml.reads(L3V2)
    model = document.model
    species = model.create_species()
    assert len(species) == 1

    created = sbml.Species.new_empty(document)
    created.id = "s2"
    created.compartment = "c"
    created.has_only_substance_units = False
    created.boundary_condition = False
    created.constant = False
    species.append(created)
    assert len(species) == 2
    assert species[1].id == "s2"

    # A new compartment, with the units of the model.
    compartments = model.compartments
    compartment = sbml.Compartment.new_empty(document)
    compartment.id = "c2"
    compartment.constant = True
    compartment.size = 2.0
    compartments.append(compartment)
    assert compartments[1].size == 2.0

    # The document is valid again, and the new elements are in the serialized form.
    assert document.validate().is_valid
    text = document.to_string()
    assert 'id="s2"' in text
    assert 'id="c2"' in text


def test_attribute_removal_and_children():
    document = sbml.reads(L3V2)
    species = document.model.species[0]
    species.name = "my species"
    assert species.name == "my species"
    species.name = None
    assert species.name is None

    # A child that is absent is `None`, and the `create_` method creates it.
    reaction = sbml.Reaction.new_empty(document)
    reaction.id = "r"
    reaction.reversible = False
    assert reaction.kinetic_law is None
    law = reaction.create_kinetic_law()
    assert isinstance(law, sbml.KineticLaw)
    assert reaction.kinetic_law is not None


def test_identity_helpers_and_casts():
    document = sbml.reads(L3V2)
    species = document.model.species[0]
    assert sbml.Species.ELEMENT_NAME == "species"
    assert sbml.Species.matches_element(species.element)
    assert not sbml.Compartment.matches_element(species.element)
    assert sbml.Species.try_from_element(species.element) == species
    assert sbml.Compartment.try_from_element(species.element) is None
    assert species.is_element()

    # A supertype can be cast to a subtype, which is how a rule is read as its concrete kind.
    rule = sbml.AssignmentRule.new_empty(document)
    rule.id = "r"
    supertype = rule.upcast()
    assert isinstance(supertype, sbml.AbstractRule)
    assert sbml.AssignmentRule.try_cast_from_super(supertype) is not None
    assert sbml.RateRule.try_cast_from_super(supertype) is None


L3V1_COMP = """<?xml version="1.0" encoding="UTF-8"?>
<sbml xmlns="http://www.sbml.org/sbml/level3/version1/core"
      xmlns:comp="http://www.sbml.org/sbml/level3/version1/comp/version1"
      level="3" version="1" comp:required="true">
  <model id="outer">
    <listOfCompartments><compartment id="c" constant="true"/></listOfCompartments>
    <comp:listOfSubmodels><comp:submodel comp:id="s" comp:modelRef="inner"/></comp:listOfSubmodels>
  </model>
  <comp:listOfModelDefinitions>
    <comp:modelDefinition id="inner">
      <listOfSpecies>
        <species id="x" compartment="c" hasOnlySubstanceUnits="true"
                 boundaryCondition="false" constant="false"/>
      </listOfSpecies>
      <comp:listOfPorts><comp:port comp:id="p" comp:idRef="x"/></comp:listOfPorts>
    </comp:modelDefinition>
  </comp:listOfModelDefinitions>
  <comp:listOfExternalModelDefinitions>
    <comp:externalModelDefinition comp:id="ext" comp:source="other.xml"/>
  </comp:listOfExternalModelDefinitions>
</sbml>"""


def test_composed_model():
    """The comp package's document-level lists and the objects beside the model.

    A definition is a model under another element name, so its content is reached through
    ``upcast()``; a port is a reference with an identifier, so the attributes it points through
    are reached the same way. Both are the Rust API's shapes, not a Python-only invention.
    """
    document = sbml.reads(L3V1_COMP)

    definitions = document.model_definitions
    assert definitions is not None
    assert [item.id for item in definitions] == ["inner"]

    external = document.external_model_definitions
    assert external is not None
    assert [(item.id, item.source) for item in external] == [("ext", "other.xml")]

    inner = definitions[0].upcast()
    assert [species.id for species in inner.species] == ["x"]
    assert sbml.Model.for_child_element(inner.species[0].element) == inner
    assert [(port.id, port.upcast().id_ref) for port in inner.ports] == [("p", "x")]

    assert [(submodel.id, submodel.model_ref) for submodel in document.model.submodels] == [
        ("s", "inner")
    ]

    # The package is typed, so nothing reports its content as unchecked, and this document satisfies
    # every rule the library checks for it.
    assert [issue.rule for issue in document.validate()] == []

    # A document that does not use the package has neither list.
    plain = sbml.reads(L3V2)
    assert plain.model_definitions is None
    assert plain.external_model_definitions is None


def test_mathml():
    document = sbml.reads(L3V2)
    model = document.model
    reactions = model.create_reactions()
    reaction = sbml.Reaction.new_empty(document)
    reaction.id = "r"
    reaction.reversible = False
    reactions.append(reaction)
    law = reaction.create_kinetic_law()
    formula = law.create_math()

    times = sbml.MathOperator.TIMES
    assert times.name == "times"
    assert sbml.MathOperator.from_name("times") == times
    node = sbml.MathNode.apply(
        document,
        times,
        [sbml.MathNode.ci(document, "k"), sbml.MathNode.integer(document, 2)],
    )
    formula.set_expression(node)
    assert formula.expression is not None
    assert formula.expression.kind.element_name == "apply"
    assert len(formula.expression.children) == 3
    assert formula.expression.children[1].element_name == "ci"
    assert "<times/>" in document.to_string()

    # A formula outside the subset is not a `MathNode`, but the element is still reachable.
    assert sbml.MathConstant.PI.name == "pi"
    assert sbml.MathNodeKind.CI.is_declared_element
    assert sbml.MathNodeKind.PLUS.element_name == "plus"
    assert not sbml.MathNodeKind.PLUS.is_declared_element

def test_mathml_values_and_constructors_use_public_handles():
    document = sbml.reads(L3V2)
    assert sbml.MathOperator.DIVIDE.arity == sbml.MathArity.BINARY
    assert sbml.MathOperator.DIVIDE.arity.name == "binary"
    for cls in (sbml.MathOperator, sbml.MathConstant, sbml.MathSymbol):
        assert cls.ALL
        assert all(isinstance(item, cls) and item.name for item in cls.ALL)
    assert sbml.MathNode.sep(document).kind == sbml.MathNodeKind.SEP

    time = sbml.MathNode.csymbol(document.xml_document, sbml.MathSymbol.TIME, "time")
    assert sbml.MathNode.try_from_element(time.element) == time
    body = sbml.MathNode.apply_with(
        document, sbml.MathNode.ci(document, "f"), [sbml.MathNode.integer(document, 1)]
    )
    assert body.children[0].kind == sbml.MathNodeKind.CI


def test_extension_surface():
    document = sbml.reads(L3V2)
    assert sbml.is_package_namespace_of(sbml.URL_PACKAGE_FBC, "fbc")
    assert not sbml.is_package_namespace_of(sbml.URL_PACKAGE_FBC, "qual")
    assert sbml.package_of_namespace_url(sbml.URL_PACKAGE_FBC) == "fbc"
    assert sbml.URL_SBML_CORE in sbml.SBML_ROOT_NAMESPACES
    assert sbml.written_url_of("fbc") == sbml.URL_PACKAGE_FBC

    assert not document.declares_package(*sbml.NS_FBC)
    document.activate_package(*sbml.NS_FBC)
    assert document.declares_package(*sbml.NS_FBC)
    assert document.declares_modelled_package(*sbml.NS_FBC)
    assert document.declares_any_package_version(*sbml.NS_FBC)
    assert document.declared_package_prefix(*sbml.NS_FBC) == "fbc"

    alias = sbml.URL_PACKAGE_FBC.replace("/level3/version1/", "/level3/version2/")
    source = L3V2.replace("<sbml ", f'<sbml xmlns:flux="{alias}" flux:required="false" ')
    aliased = sbml.reads(source)
    assert aliased.declares_any_package_version(*sbml.NS_FBC)
    assert aliased.declared_package_prefix(*sbml.NS_FBC) == "flux"
    aliased.activate_package(*sbml.NS_FBC)
    assert aliased.declares_modelled_package(*sbml.NS_FBC)
    assert aliased.root.lookup_namespace("fbc").uri == alias

    v3 = next(url for url in sbml.FBC_NAMESPACE_URLS if url.endswith("/version3"))
    newer = sbml.reads(source.replace(alias, v3))
    assert newer.declares_any_package_version(*sbml.NS_FBC)
    assert not newer.declares_modelled_package(*sbml.NS_FBC)

    # The rule table is data a package can read.
    descriptor = sbml.RuleSet.CORE.get("10301")
    assert descriptor is not None
    assert descriptor.id == "10301"
    assert descriptor.kind == sbml.RuleKind.SPEC_RULE
    assert descriptor.severity == sbml.Severity.ERROR
    assert descriptor.summary
    assert sbml.RuleSet.CORE.get("not-validated").kind == sbml.RuleKind.LIBRARY_LINT


def test_errors():
    with pytest.raises(sbml.SbmlXmlError):
        sbml.reads("<sbml><unclosed></sbml>")
    assert issubclass(sbml.SbmlXmlError, sbml.SbmlError)
    assert sbml.SbmlXmlError.__module__ == "biodivine.sbml"

    with pytest.raises(sbml.SbmlIoError):
        sbml.read("/definitely/not/a/file.sbml")

    # A value that does not parse is a ValueError, not a crash.
    with pytest.raises(ValueError):
        sbml.reads(
            '<sbml xmlns="http://www.sbml.org/sbml/level3/version2/core" '
            'level="three" version="2"/>'
        ).level


def test_no_native_object_escapes():
    """The promise of the layer: every value a user sees is a class of this package."""
    document = sbml.reads(L3V2)
    model = document.model
    values = [
        document,
        document.root,
        document.model,
        model,
        model.species,
        model.species[0],
        model.species[0].element,
        model.compartments[0],
    ]
    for value in values:
        module = type(value).__module__
        assert module.startswith("biodivine."), f"{value!r} is a {module} object"

    # ... and the check is structural: walking a document graph finds no native value either.
    for issue in document.validate():
        assert type(issue).__module__.startswith("biodivine.")


def test_generated_data_is_current():
    """The Python layer is generated from the native module; this fails when it is stale."""
    # `biodivine/tests/test_sbml.py` -> the repository root -> `scripts/gen_sbml_module.py`.
    root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    script = os.path.join(root, "scripts", "gen_sbml_module.py")
    script = os.path.abspath(script)
    result = subprocess.run(
        [sys.executable, script, "--check"], capture_output=True, text=True, check=False
    )
    assert result.returncode == 0, (
        f"the generated Python data is stale: {result.stdout}{result.stderr}"
    )


def test_a_long_operation_can_be_interrupted():
    """A signal handler stops a long parse, as the module documentation promises."""
    if not hasattr(signal, "SIGALRM") or threading.current_thread() is not threading.main_thread():
        pytest.skip("signals need a POSIX platform and the main thread")

    # A document large enough that the parse takes long enough to be interrupted.
    species = "".join(
        f'<species id="s{i}" compartment="c" hasOnlySubstanceUnits="false" '
        f'boundaryCondition="false" constant="false"/>'
        for i in range(200000)
    )
    source = (
        '<sbml xmlns="http://www.sbml.org/sbml/level3/version2/core" level="3" version="2">'
        '<model><listOfCompartments><compartment id="c" constant="true"/></listOfCompartments>'
        f"<listOfSpecies>{species}</listOfSpecies></model></sbml>"
    )

    def interrupt(signum, frame):  # pragma: no cover - the handler runs inside the parse
        raise KeyboardInterrupt

    previous = signal.signal(signal.SIGALRM, interrupt)
    try:
        signal.setitimer(signal.ITIMER_REAL, 0.02)
        with pytest.raises(KeyboardInterrupt):
            sbml.reads(source)
    finally:
        signal.setitimer(signal.ITIMER_REAL, 0)
        signal.signal(signal.SIGALRM, previous)

    # The same document parses when nothing interrupts it, so the test is not measuring a failure.
    assert sbml.reads(source).model is not None


def test_reading_a_document_of_an_unknown_namespace():
    document = sbml.reads(
        '<sbml xmlns="http://example.org/not-sbml" level="3" version="2"><model/></sbml>'
    )
    assert document.model is None
    assert [issue.rule for issue in document.validate()] == ["20101"]


def test_depth_limit_is_reported_as_a_validation_error():
    nested = "<node>" * sbml.MAX_DOCUMENT_DEPTH + "</node>" * sbml.MAX_DOCUMENT_DEPTH
    document = sbml.reads(L3V2.replace("</model>", f"<annotation>{nested}</annotation></model>"))
    with pytest.raises(sbml.SbmlNestingDepthError):
        document.validate()


@pytest.mark.parametrize("version, spelling", [(1, "qual:id"), (2, "id")])
def test_qual_identity_and_filtered_lists(version, spelling):
    core = sbml.URL_SBML_CORE.replace("/version2/", f"/version{version}/")
    qualifier = sbml.URL_PACKAGE_QUAL
    document = sbml.reads(
        f'<sbml xmlns="{core}" level="3" version="{version}"'
        f' xmlns:qual="{qualifier}" qual:required="true" xmlns:extra="urn:extra">'
        '<model><qual:listOfTransitions><extra:transition/>'
        '</qual:listOfTransitions></model></sbml>'
    )
    transitions = document.model.transitions
    assert len(transitions) == 0
    assert transitions.item_type is sbml.Transition

    transition = sbml.Transition.new_empty(document.xml_document)
    transition.qual_id = "first"
    transitions.append(transition)
    assert transition.id == transitions[0].qual_id == "first"
    assert f'{spelling}="first"' in document.to_string()

    same_handle = transitions[0]
    indexed = {same_handle}
    element = transition.element
    element.set_attribute(element.resolve_attribute_name(spelling), "second")
    assert same_handle.qual_id == transition.id == "second"
    assert transition in indexed
    assert len(transitions.element.child_elements()) == 2


def test_mathml_units_can_be_cleared():
    document = sbml.reads(L3V2)
    number = sbml.MathNode.integer(document, 1)
    units = sbml.SbmlUnits.new(number.element)
    units.set("second")
    assert units.get() == units.get_checked() == "second"
    units.set(None)
    assert units.get() is None
