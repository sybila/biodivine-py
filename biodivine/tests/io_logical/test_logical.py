"""The common model: the protocols, the Boolean encoding and the validation report shape."""

from __future__ import annotations

from biodivine import io_bma, io_logical
from biodivine.io_logical import LogicalModel

MULTIVALUED = io_bma.BmaModel.from_json(
    '{"Model":{"Name":"m","Variables":[{"Name":"x","Id":1,"RangeFrom":0,'
    '"RangeTo":2,"Formula":"1"}],"Relationships":[]},"Layout":{}}'
)


def test_logical_model_protocols() -> None:
    logical = io_logical.bma.to_logical(MULTIVALUED).value
    assert isinstance(logical, LogicalModel)
    assert len(logical) == 1
    assert "x" in logical
    assert list(logical) == ["x"]
    assert logical == io_logical.bma.to_logical(MULTIVALUED).value
    assert logical != "not a model"


def test_boolean_encoding() -> None:
    logical = io_logical.bma.to_logical(MULTIVALUED).value
    encoded = logical.boolean_encoding()
    # Variable `x` with maximum 2 becomes `x_b1` and `x_b2` (the encoding of the BMA library:
    # the value of a state is its highest active bit).
    assert sorted(encoded.variables) == ["x_b1", "x_b2"]
    # A Boolean model is unchanged by the encoding.
    boolean = io_logical.bma.to_logical(
        io_bma.BmaModel.from_json(
            '{"Model":{"Name":"b","Variables":[{"Name":"a","Id":1,"RangeFrom":0,'
            '"RangeTo":1,"Formula":"1"}],"Relationships":[]},"Layout":{}}'
        )
    ).value
    assert boolean.boolean_encoding() == boolean


def test_variable_access() -> None:
    logical = io_logical.bma.to_logical(MULTIVALUED).value
    variable = logical.find_variable("x")
    assert variable is not None
    assert variable.max_level == 2
    assert logical.find_variable("nope") is None