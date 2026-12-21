"""The BMA wrapper: reading, writing, inspection, evaluation and the protocols."""

from __future__ import annotations


import pytest

from biodivine import io_bma
from biodivine.io_bma import BmaFormatError, BmaModel, EvaluationError

MODEL_JSON = (
    '{"Model":{"Name":"demo","Variables":['
    '{"Name":"a","Id":1,"RangeFrom":0,"RangeTo":1,"Formula":"1"},'
    '{"Name":"b","Id":2,"RangeFrom":0,"RangeTo":1,"Formula":"var(1)"}],'
    '"Relationships":[{"Id":1,"FromVariable":1,"ToVariable":2,"Type":"Activator"}]},'
    '"Layout":{}}'
)


def model() -> BmaModel:
    return BmaModel.from_json(MODEL_JSON)


def test_str_is_the_json_text_and_reads_back() -> None:
    assert BmaModel.from_json(str(model())) == model()


def test_repr_is_a_short_summary() -> None:
    assert repr(model()) == "<BmaModel: 2 variables>"


def test_equality_and_protocols() -> None:
    assert model() == BmaModel.from_json(MODEL_JSON)
    assert len(model()) == 2
    assert "a" in model()
    assert 2 in model()
    assert "nope" not in model()
    assert list(model()) == ["a", "b"]


def test_network_inspection() -> None:
    network = model().network
    assert [variable.name for variable in network.variables] == ["a", "b"]
    assert network.relationships[0].source == 1
    assert network.relationships[0].target == 2
    assert network.relationships[0].relationship_type == "Activator"
    assert network.find_variable(1).name == "a"
    assert network.regulators(2) == [1]


def test_variable_and_metadata() -> None:
    variable = model().variable("b")
    assert variable is not None
    assert variable.range == (0, 1)
    assert variable.is_boolean
    assert model().variable(1).name == "a"
    # The JSON form of the format holds no metadata; the property reads it in its deterministic
    # order whatever form the model came from.
    assert model().metadata == {}
    assert model().is_boolean
    assert model().max_variable_level == 1


def test_evaluation() -> None:
    assert model().evaluate("a", {}) == 1
    assert model().evaluate("b", {"a": 1}) == 1
    assert model().evaluate(2, {"a": 0}) == 0
    # The valuation accepts ids as well as names.
    assert model().evaluate("b", {1: 1}) == 1
    with pytest.raises(KeyError):
        model().evaluate("nope", {})


def test_evaluation_failure_carries_its_kind() -> None:
    partial = BmaModel.from_json(
        '{"Model":{"Name":"m","Variables":[{"Name":"a","Id":1,"RangeFrom":0,'
        '"RangeTo":1,"Formula":"b"}],"Relationships":[]},"Layout":{}}'
    )
    with pytest.raises(EvaluationError) as caught:
        partial.evaluate("a", {})
    error = caught.value
    assert error.kind
    assert error.var_id is None or isinstance(error.var_id, int)


def test_a_broken_document_raises_with_its_kind() -> None:
    with pytest.raises(BmaFormatError) as caught:
        BmaModel.from_json("{not json")
    assert caught.value.kind == "json"


def test_xml_round_trip_keeps_the_network() -> None:
    original = model()
    xml_text = original.to_xml()
    again = BmaModel.from_xml(xml_text)
    # The XML format does not carry everything the JSON does; the network is what survives.
    assert [v.name for v in again.network.variables] == [
        v.name for v in original.network.variables
    ]


def test_json_file_round_trip(tmp_path) -> None:
    path = tmp_path / "model.bma.json"
    path.write_text(MODEL_JSON, encoding="utf-8")
    assert BmaModel.from_json_file(path) == model()
    out = tmp_path / "out.json"
    model().to_json(pretty=True)
    out.write_text(model().to_json(pretty=True), encoding="utf-8")
    assert BmaModel.from_json_file(out) == model()


def test_the_version_is_reported() -> None:
    assert io_bma.__version__