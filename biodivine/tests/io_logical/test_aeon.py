"""The `.aeon` submodule: the protocols, the diagnostics and the conversions."""

from __future__ import annotations

import re
from pathlib import Path

import pytest

import biodivine_sys.io_logical as _sys
from biodivine import io_logical
from biodivine.io_logical import AeonModel, ConversionError, ParseError

AEON = "$a: 1\na -> b\n$b: !a\n"

KEBAB = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*$")


def test_str_is_the_file_format() -> None:
    assert str(AeonModel.parse(AEON)) == AEON


def test_repr_is_a_short_summary() -> None:
    assert repr(AeonModel.parse(AEON)) == "<AeonModel: 2 variables>"


def test_equality() -> None:
    assert AeonModel.parse(AEON) == AeonModel.parse(AEON)
    assert AeonModel.parse(AEON) != AeonModel.parse("$a: 0\na -> b\n$b: !a\n")
    assert AeonModel.parse(AEON) != "not a model"


def test_len_contains_and_iteration() -> None:
    model = AeonModel.parse(AEON)
    assert len(model) == 2
    assert "b" in model
    assert "z" not in model
    assert list(model) == ["a", "b"]
    assert model.variables == ["a", "b"]


def test_comments() -> None:
    model = AeonModel.parse("# a comment\n$a: 1\n")
    assert model.comments == [" a comment"]


def test_a_failed_parse_raises_with_diagnostics() -> None:
    with pytest.raises(ParseError) as caught:
        AeonModel.parse("a -> b\nx = 1 +\n")
    error = caught.value
    assert str(error)
    diagnostics = error.diagnostics
    assert diagnostics
    for diagnostic in diagnostics:
        assert diagnostic.code
        assert diagnostic.message
        assert diagnostic.severity in (
            _sys.Severity.Error,
            _sys.Severity.Warning,
        )
        assert isinstance(diagnostic.line, int) and diagnostic.line >= 1
        assert isinstance(diagnostic.column, int) and diagnostic.column >= 1
    # The problem is on the second line: the line ends after the operator.
    assert diagnostics[0].line == 2


def test_columns_count_characters_not_bytes() -> None:
    with pytest.raises(ParseError) as caught:
        AeonModel.parse("αβ -> γδ\nαβ = γδ +\n")
    diagnostic = caught.value.diagnostics[0]
    assert diagnostic.line == 2
    # Eight characters precede the `+`; a byte-counting column would be larger.
    assert diagnostic.column <= 10


def test_round_trip_through_the_common_model() -> None:
    model = AeonModel.parse(AEON)
    logical = model.to_logical().value
    assert list(logical) == ["a", "b"]
    back = AeonModel.from_logical(logical).value
    # The conversion keeps the update functions; the file itself may canonicalize (the constant
    # `1` is written as `true`, and the regulations are gathered), so the round trip is compared
    # through the common model, where it must be exact.
    assert back.to_logical().value == logical


def test_a_conversion_carries_value_and_report() -> None:
    conversion = AeonModel.parse(AEON).to_logical()
    assert list(conversion.value) == ["a", "b"]
    assert conversion.report.is_empty
    for entry in conversion.report:
        assert KEBAB.match(entry.code)
        assert entry.message


def test_a_conversion_failure_names_every_entry() -> None:
    # A multi-valued model cannot go to a Boolean format without the Boolean conversion; the
    # plain conversion fails and names the variable.
    from biodivine import io_bma

    model = io_bma.BmaModel.from_json(
        '{"Model":{"Name":"m","Variables":[{"Name":"x","Id":1,"RangeFrom":0,'
        '"RangeTo":2,"Formula":"1"}],"Relationships":[]},"Layout":{}}'
    )
    logical = io_logical.bma.to_logical(model).value
    assert "x" in logical
    with pytest.raises(ConversionError) as caught:
        io_logical.aeon.from_logical(logical)
    entries = caught.value.entries
    assert entries
    for entry in entries:
        assert KEBAB.match(entry.code)
        assert entry.message


def test_read_from_a_file(tmp_path: Path) -> None:
    path = tmp_path / "model.aeon"
    path.write_text(AEON, encoding="utf-8")
    assert AeonModel.read(path) == AeonModel.parse(AEON)
    # Any os.PathLike works, not just pathlib.
    assert AeonModel.read(str(path)) == AeonModel.parse(AEON)