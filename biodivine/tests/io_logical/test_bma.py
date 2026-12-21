"""The BMA submodule: the conversions in both directions, end to end."""

from __future__ import annotations

import re


from biodivine import io_bma, io_logical
from biodivine.io_logical import LogicalModel

MODEL = io_bma.BmaModel.from_json(
    '{"Model":{"Name":"demo","Variables":[{"Name":"a","Id":1,"RangeFrom":0,'
    '"RangeTo":1,"Formula":"1"}],"Relationships":[]},"Layout":{}}'
)

KEBAB = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*$")


def test_a_bma_model_converts_to_the_common_model() -> None:
    conversion = io_logical.bma.to_logical(MODEL)
    logical = conversion.value
    assert isinstance(logical, LogicalModel)
    assert list(logical) == ["a"]
    for entry in conversion.report:
        assert KEBAB.match(entry.code)
    # The model name has no place in the common model: it is reported, not dropped silently.
    assert "model-name-dropped" in [entry.code for entry in conversion.report]


def test_the_native_bma_model_also_converts() -> None:
    import biodivine_sys.io_bma as native_bma

    logical = io_logical.bma.to_logical(native_bma.BmaModel.from_json_string(
        '{"Model":{"Name":"demo","Variables":[{"Name":"a","Id":1,"RangeFrom":0,'
        '"RangeTo":1,"Formula":"1"}],"Relationships":[]},"Layout":{}}'
    )).value
    assert list(logical) == ["a"]


def test_the_common_model_converts_back_to_a_bma_model() -> None:
    logical = io_logical.bma.to_logical(MODEL).value
    conversion = io_logical.bma.from_logical(logical)
    back = conversion.value
    assert isinstance(back, io_bma.BmaModel)
    assert list(back) == ["a"]
    # The converted model is usable from the BMA side: it reads, writes and evaluates.
    assert back.evaluate("a", {}) == 1
    assert io_bma.BmaModel.from_json(back.to_json()) == back
    for entry in conversion.report:
        assert KEBAB.match(entry.code)


def test_a_round_trip_keeps_the_function() -> None:
    logical = io_logical.bma.to_logical(MODEL).value
    back = io_logical.bma.from_logical(logical).value
    again = io_logical.bma.to_logical(back).value
    assert again == logical