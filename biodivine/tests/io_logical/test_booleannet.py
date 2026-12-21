"""The BooleanNet submodule: the protocols, the diagnostics and the conversions."""

from __future__ import annotations

import re

import pytest

from biodivine.io_logical import BooleannetModel, ParseError

BOOLEANNET = "# a model\na = True\nb* = not a\n"

KEBAB = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*$")


def test_str_is_the_file_format() -> None:
    assert str(BooleannetModel.parse(BOOLEANNET)) == BOOLEANNET


def test_repr_is_a_short_summary() -> None:
    assert repr(BooleannetModel.parse(BOOLEANNET)) == "<BooleannetModel: 2 variables>"


def test_equality_and_protocols() -> None:
    assert BooleannetModel.parse(BOOLEANNET) == BooleannetModel.parse(BOOLEANNET)
    model = BooleannetModel.parse(BOOLEANNET)
    assert len(model) == 2
    assert "b" in model
    assert list(model) == ["a", "b"]


def test_comments_and_initial_values() -> None:
    model = BooleannetModel.parse(BOOLEANNET)
    assert model.comments == [" a model"]
    assert model.initial_values == {"a": "True"}


def test_a_line_that_is_not_a_rule_is_a_diagnostic() -> None:
    # Defect D15: lines that are not rules were ignored.
    with pytest.raises(ParseError) as caught:
        BooleannetModel.parse("a = 1\nthis is not a rule\n")
    diagnostics = caught.value.diagnostics
    assert diagnostics
    for diagnostic in diagnostics:
        assert diagnostic.code
        assert diagnostic.message
        assert isinstance(diagnostic.line, int) and diagnostic.line >= 1
        assert isinstance(diagnostic.column, int) and diagnostic.column >= 1


def test_round_trip_through_the_common_model() -> None:
    model = BooleannetModel.parse(BOOLEANNET)
    logical = model.to_logical().value
    assert list(logical) == ["a", "b"]
    # The initial value converts to the initial level of the common model (defect D16).
    found = logical.find_variable("a")
    assert found is not None
    assert found.initial_level == 1
    back = BooleannetModel.from_logical(logical).value
    # BooleanNet writes an input as the identity function (its only difference from `.aeon`),
    # so the round trip compares after turning the identities of the inputs back into inputs.
    again = back.to_logical().value
    again.turn_identities_into_inputs()
    assert again == logical


def test_conversion_report_codes_are_kebab_case() -> None:
    conversion = BooleannetModel.parse(BOOLEANNET).to_logical()
    for entry in conversion.report:
        assert KEBAB.match(entry.code)


def test_names_with_plus_and_minus() -> None:
    # Defect D18: `+` was escaped, so `a+b` and `a__plus__b` collided.
    model = BooleannetModel.parse("a+b* = a__plus__b\na__plus__b* = a+b\n")
    assert "a+b" in model
    assert "a__plus__b" in model
    assert len(model) == 2
    # The two names stay distinct through the round trip.
    assert BooleannetModel.parse(str(model)) == model