"""The SBML-qual submodule: conversion through the SBML wrapper's documents.

The SBML converter takes and returns the documents of :mod:`biodivine.sbml` — one Python class
per SBML type across the whole package. These tests also prove the source unification of the
extension: a document built by the SBML wrapper converts through here, which only works when
both wrappers resolve to one copy of the SBML classes.
"""

from __future__ import annotations

import re

import pytest

from biodivine import io_logical, sbml
from biodivine.io_logical import ConversionError, LogicalModel

DOCUMENT = """<?xml version="1.0" encoding="UTF-8"?>
<sbml xmlns="http://www.sbml.org/sbml/level3/version1/core" level="3" version="1"
      xmlns:qual="http://www.sbml.org/sbml/level3/version1/qual/version1" qual:required="true">
  <model>
    <listOfCompartments><compartment id="cell" constant="true"/></listOfCompartments>
    <qual:listOfQualitativeSpecies>
      <qual:qualitativeSpecies qual:id="target" qual:compartment="cell" qual:maxLevel="2"
                               qual:constant="false"/>
      <qual:qualitativeSpecies qual:id="signal" qual:compartment="cell" qual:maxLevel="1"
                               qual:constant="false"/>
    </qual:listOfQualitativeSpecies>
    <qual:listOfTransitions>
      <qual:transition>
        <qual:listOfInputs>
          <qual:input qual:qualitativeSpecies="signal" qual:transitionEffect="none"/>
        </qual:listOfInputs>
        <qual:listOfOutputs>
          <qual:output qual:qualitativeSpecies="target"
                       qual:transitionEffect="assignmentLevel"/>
        </qual:listOfOutputs>
        <qual:listOfFunctionTerms>
          <qual:defaultTerm qual:resultLevel="0"/>
          <qual:functionTerm qual:resultLevel="1">
            <math xmlns="http://www.w3.org/1998/Math/MathML">
              <apply><eq/><ci>signal</ci><cn type="integer">1</cn></apply>
            </math>
          </qual:functionTerm>
        </qual:listOfFunctionTerms>
      </qual:transition>
    </qual:listOfTransitions>
  </model>
</sbml>
"""

KEBAB = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*$")


def test_a_document_of_the_sbml_wrapper_converts() -> None:
    document = sbml.reads(DOCUMENT)
    conversion = io_logical.sbml.to_logical(document)
    logical = conversion.value
    assert isinstance(logical, LogicalModel)
    assert "signal" in logical and "target" in logical
    for entry in conversion.report:
        assert KEBAB.match(entry.code)


def test_the_native_document_also_converts() -> None:
    import biodivine_sys.sbml as native_sbml

    document = native_sbml.Sbml.read_str(DOCUMENT)
    logical = io_logical.sbml.to_logical(document).value
    assert "target" in logical


def test_a_wrong_type_raises_a_type_error() -> None:
    with pytest.raises(TypeError):
        io_logical.sbml.to_logical("not a document")


def test_the_common_model_converts_back_to_a_document() -> None:
    logical = io_logical.sbml.to_logical(sbml.reads(DOCUMENT)).value
    conversion = io_logical.sbml.from_logical(logical)
    document = conversion.value
    assert isinstance(document, sbml.Document)
    text = document.to_string()
    assert "<sbml" in text
    # The written document is valid SBML and reads back to the same function table.
    again = io_logical.sbml.to_logical(sbml.reads(text)).value
    assert again == logical
    for entry in conversion.report:
        assert KEBAB.match(entry.code)


def test_a_refused_conversion_carries_every_entry() -> None:
    # `consumption` and `production` effects are refused by the converter.
    broken = DOCUMENT.replace(
        'qual:transitionEffect="assignmentLevel"', 'qual:transitionEffect="consumption"'
    )
    with pytest.raises(ConversionError) as caught:
        io_logical.sbml.to_logical(sbml.reads(broken))
    entries = caught.value.entries
    assert entries
    for entry in entries:
        assert KEBAB.match(entry.code)
        assert entry.message