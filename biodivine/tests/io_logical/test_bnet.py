"""The `.bnet` submodule: the protocols, the diagnostics and the conversions."""

from __future__ import annotations

import re

import pytest

from biodivine.io_logical import BnetModel, ConversionError, ParseError

BNET = "targets, factors\na, 1\nb, a\n"

KEBAB = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*$")


def test_str_is_the_file_format() -> None:
    assert str(BnetModel.parse(BNET)) == BNET


def test_repr_is_a_short_summary() -> None:
    assert repr(BnetModel.parse(BNET)) == "<BnetModel: 2 variables>"


def test_equality_and_protocols() -> None:
    assert BnetModel.parse(BNET) == BnetModel.parse(BNET)
    model = BnetModel.parse(BNET)
    assert len(model) == 2
    assert "b" in model
    assert list(model) == ["a", "b"]


def test_the_header_is_recognized_regardless_of_spaces_and_case() -> None:
    # Defect D1: `targets , factors` was read as a variable regulated by `factors`.
    model = BnetModel.parse("Targets, Factors\na, 1\nb, a\n")
    assert model.variables == ["a", "b"]


def test_a_failed_parse_raises_with_diagnostics() -> None:
    with pytest.raises(ParseError) as caught:
        BnetModel.parse("targets, factors\na , b\nx\n")
    diagnostics = caught.value.diagnostics
    assert diagnostics
    for diagnostic in diagnostics:
        assert diagnostic.code
        assert diagnostic.message
        assert isinstance(diagnostic.line, int) and diagnostic.line >= 1
        assert isinstance(diagnostic.column, int) and diagnostic.column >= 1


def test_round_trip_through_the_common_model() -> None:
    model = BnetModel.parse(BNET)
    logical = model.to_logical().value
    assert list(logical) == ["a", "b"]
    back = BnetModel.from_logical(logical).value
    assert back.to_logical().value == logical


def test_conversion_report_codes_are_kebab_case() -> None:
    conversion = BnetModel.parse(BNET).to_logical()
    for entry in conversion.report:
        assert KEBAB.match(entry.code)


def test_a_probabilistic_model_parses_but_does_not_convert() -> None:
    # Defect D5: probabilities and repeated targets parse; the conversion gives a clear error.
    model = BnetModel.parse("targets, factors\na, 1\na, b\n")
    assert "a" in model
    with pytest.raises(ConversionError) as caught:
        model.to_logical()
    entries = caught.value.entries
    assert entries
    for entry in entries:
        assert KEBAB.match(entry.code)
        assert entry.message