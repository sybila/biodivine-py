"""The TabularQual submodule: the sheets, the text form, the workbook and the conversions."""

from __future__ import annotations

import re

import pytest

from biodivine.io_logical import ParseError, TabularQualModel

SPECIES = (
    "Species_ID,Name,Type,Constant,InitialLevel,MaxLevel\n"
    "A,Signal,Internal,False,0,1\n"
    "B,Target,Internal,False,0,1\n"
)
TRANSITIONS = (
    "Transitions_ID,Name,Target,Level,Rule\n"
    "tr_A,A activation,A,1,A\n"
    "tr_B,B activation,B,1,A\n"
)
PARTS = {"Test_Species.csv": SPECIES, "Test_Transitions.csv": TRANSITIONS}

KEBAB = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*$")


def test_str_is_the_text_form_and_parses_back() -> None:
    model = TabularQualModel.from_parts(PARTS)
    text = str(model)
    assert TabularQualModel.parse(text) == model


def test_repr_is_a_short_summary() -> None:
    model = TabularQualModel.from_parts(PARTS)
    assert repr(model) == "<TabularQualModel: {} sheets>".format(len(model._native.sheets))


def test_constants() -> None:
    model = TabularQualModel.from_parts(PARTS)
    assert model.constants == []


def test_a_failed_parse_raises_with_diagnostics() -> None:
    with pytest.raises(ParseError) as caught:
        TabularQualModel.from_parts(
            {"Test_Species.csv": "Species_ID,Name\nA,\n", "Test_Transitions.csv": "x\n"}
        )
    diagnostics = caught.value.diagnostics
    assert diagnostics
    for diagnostic in diagnostics:
        assert diagnostic.code
        assert diagnostic.message
        assert isinstance(diagnostic.line, int) and diagnostic.line >= 1
        assert isinstance(diagnostic.column, int) and diagnostic.column >= 1


def test_the_parts_write_back() -> None:
    model = TabularQualModel.from_parts(PARTS)
    assert TabularQualModel.from_parts(model.to_parts()) == model


def test_read_and_write_a_directory(tmp_path) -> None:
    model = TabularQualModel.from_parts(PARTS)
    model.write(tmp_path / "model")
    assert TabularQualModel.read(tmp_path / "model") == model


def test_the_workbook_round_trips() -> None:
    model = TabularQualModel.from_parts(PARTS)
    workbook = model.to_workbook()
    assert workbook[:2] == b"PK"
    assert TabularQualModel.from_workbook_bytes(workbook) == model


def test_round_trip_through_the_common_model() -> None:
    model = TabularQualModel.from_parts(PARTS)
    logical = model.to_logical().value
    assert list(logical) == ["A", "B"]
    back = TabularQualModel.from_logical(logical).value
    assert back.to_logical().value == logical


def test_conversion_report_codes_are_kebab_case() -> None:
    conversion = TabularQualModel.from_parts(PARTS).to_logical()
    for entry in conversion.report:
        assert KEBAB.match(entry.code)


def test_the_variables_protocol_does_not_apply() -> None:
    model = TabularQualModel.from_parts(PARTS)
    with pytest.raises(NotImplementedError):
        len(model)