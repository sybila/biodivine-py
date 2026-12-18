"""Tests for the public formula, reference, and rule metadata APIs."""

import pytest

from biodivine import sbml, xml_dom

SOURCE = """<sbml xmlns="http://www.sbml.org/sbml/level3/version2/core"
 xmlns:groups="http://www.sbml.org/sbml/level3/version1/groups/version1"
 xmlns:comp="http://www.sbml.org/sbml/level3/version1/comp/version1"
 groups:required="false" comp:required="true" level="3" version="2">
 <model metaid="model_meta">
   <listOfCompartments><compartment id="c" metaid="compartment_meta" constant="true"/></listOfCompartments>
   <listOfSpecies>
     <species id="s" compartment="c" hasOnlySubstanceUnits="false" boundaryCondition="false" constant="false"/>
   </listOfSpecies>
   <groups:listOfGroups><groups:group groups:id="g" groups:kind="collection">
     <groups:listOfMembers><groups:member groups:metaIdRef="compartment_meta"/></groups:listOfMembers>
   </groups:group></groups:listOfGroups>
 </model>
 <comp:listOfModelDefinitions><comp:modelDefinition id="inner">
   <listOfCompartments><compartment id="c" constant="true"/></listOfCompartments>
   <listOfSpecies>
     <species id="inner_s" compartment="c" hasOnlySubstanceUnits="false" boundaryCondition="false" constant="false"/>
   </listOfSpecies>
 </comp:modelDefinition></comp:listOfModelDefinitions>
</sbml>"""


def test_infix_round_trip_and_diagnostics():
    document = sbml.reads(SOURCE)
    node = sbml.parse_infix(document, "piecewise(2, 3 * s > 1, 0)")
    assert isinstance(node, sbml.MathNode)
    printed = sbml.print_infix(node)
    assert printed.is_losslessly_editable
    assert printed.text == "piecewise(2, 3 * s > 1, 0)"
    assert sbml.print_infix(sbml.parse_infix(document, printed.text)) == printed

    with pytest.raises(sbml.SbmlError) as error:
        sbml.parse_infix(document, "s + @")
    assert isinstance(error.value, sbml.InfixError)
    assert isinstance(error.value, ValueError)
    diagnostic, = error.value.diagnostics
    assert (diagnostic.start, diagnostic.end) == (4, 5)
    assert diagnostic.message


def test_infix_error_has_a_message_without_diagnostics():
    error = sbml.InfixError(())
    assert str(error) == "Could not parse the infix formula."
    assert error.diagnostics == ()


def test_reference_scan_and_rename_respect_model_scope():
    document = sbml.reads(SOURCE)
    model = document.model
    definition, = document.model_definitions
    site, = sbml.references_to(model, "c")
    assert isinstance(site.element, xml_dom.Element)
    assert site.attribute == "compartment"
    assert site.kind is sbml.ReferenceSiteKind.ATTRIBUTE
    assert site.reference_kind is sbml.ReferenceKind.SID

    sites = sbml.rename_sid(definition, "c", "inside")
    assert [site.kind for site in sites] == [
        sbml.RenameSiteKind.DECLARATION,
        sbml.RenameSiteKind.ATTRIBUTE,
    ]
    assert all(site.rewritten for site in sites)
    updated, = sbml.references_to(definition, "inside")
    assert updated.value == "inside"
    assert sbml.references_to(definition, "c") == []
    assert model.species[0].compartment == "c"

    before = document.to_string()
    with pytest.raises(sbml.RenameError) as error:
        sbml.rename_sid(model, "c", "s")
    assert error.value.reason == "already_taken"
    assert error.value.identifier == "s"
    assert document.to_string() == before


def test_metaid_rename_and_reference_table():
    document = sbml.reads(SOURCE)
    model = document.model
    site, = sbml.references_to_metaid(model, "compartment_meta")
    assert site.reference_kind is sbml.ReferenceKind.METAID
    assert site.namespace == sbml.URL_PACKAGE_GROUPS
    sites = sbml.rename_metaid(model, "compartment_meta", "new_meta")
    assert len(sites) == 2
    assert sites[0].kind is sbml.RenameSiteKind.DECLARATION
    assert model.compartments[0].meta_id == "new_meta"
    assert sbml.references_to_metaid(model, "new_meta")[0].value == "new_meta"

    entry = sbml.find_entry("species", "compartment")
    assert entry in sbml.REFERENCE_TABLE
    assert entry.kind is sbml.ReferenceKind.SID
    assert entry.basis is sbml.ReferenceBasis.SPEC_REQUIREMENT
    assert entry.evidence
    assert entry.targets == ("compartment",)
    assert sbml.find_entry("species", "unknown") is None


def test_rule_packages_come_from_the_library_table():
    rules = sbml.RuleSet.CORE
    assert rules.get("10301").package == "core"
    assert rules.get("qual-20804").package == "qual"
    assert rules.get("not-validated").package is None
