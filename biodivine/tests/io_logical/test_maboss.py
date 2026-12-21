"""The MaBoSS submodule: the parts, the rates semantics and the conversions."""

from __future__ import annotations

import re

import pytest

from biodivine.io_logical import MaBoSSModel, ParseError

BND = "node x { logic = 0; rate_up = 1; rate_down = 0; }\n"
PARTS = {"model.bnd": BND, "model.cfg": ""}

KEBAB = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*$")


def test_str_is_the_bnd_text() -> None:
    text = str(MaBoSSModel.read(PARTS))
    assert "node x" in text
    # The text is a valid .bnd file: it reads back to a model with the same nodes.
    again = MaBoSSModel.read({"model.bnd": text})
    assert list(again) == list(MaBoSSModel.read(PARTS))


def test_repr_is_a_short_summary() -> None:
    assert repr(MaBoSSModel.read(PARTS)) == "<MaBoSSModel: 1 nodes>"


def test_equality_and_protocols() -> None:
    assert MaBoSSModel.read(PARTS) == MaBoSSModel.read(PARTS)
    assert len(MaBoSSModel.read(PARTS)) == 1
    assert "x" in MaBoSSModel.read(PARTS)
    assert list(MaBoSSModel.read(PARTS)) == ["x"]


def test_a_failed_parse_raises_with_diagnostics() -> None:
    with pytest.raises(ParseError) as caught:
        MaBoSSModel.read({"model.bnd": "node x { rate_up = ; }\n"})
    diagnostics = caught.value.diagnostics
    assert diagnostics
    for diagnostic in diagnostics:
        assert diagnostic.code
        assert diagnostic.message
        assert isinstance(diagnostic.line, int) and diagnostic.line >= 1
        assert isinstance(diagnostic.column, int) and diagnostic.column >= 1


def test_the_conversion_derives_the_function_from_the_rates() -> None:
    # The rates define the dynamics, not the attribute `logic`: the derived function of `x` is
    # the constant true, and the report names both the loss of the rates and the disagreement.
    conversion = MaBoSSModel.read(PARTS).to_logical()
    codes = [entry.code for entry in conversion.report]
    assert "rates-dropped" in codes
    assert "logic-disagrees" in codes
    for code in codes:
        assert KEBAB.match(code)


def test_the_parts_write_back_and_the_functions_survive() -> None:
    original = MaBoSSModel.read(PARTS)
    parts = original.write_parts()
    again = MaBoSSModel.read(parts)
    first = original.to_logical().value
    second = again.to_logical().value
    assert list(first) == list(second) == ["x"]


def test_conversion_report_codes_are_kebab_case() -> None:
    for entry in MaBoSSModel.read(PARTS).to_logical().report:
        assert KEBAB.match(entry.code)