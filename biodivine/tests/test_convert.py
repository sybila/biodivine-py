"""The conversion entry point: ``biodivine.convert`` and the command line.

Every format works as a source and as a target, the format is picked from the files, the options
reach the Rust converters, and the report carries every entry. The fixtures are hand-written; the
conversion itself is the Rust implementation, reached through the format submodules — the tests
check the dispatch, the detection, the options and the report, not the conversion logic.
"""

from __future__ import annotations

import io
import re
import zipfile
from pathlib import Path

import pytest

import biodivine
from biodivine import ConvertError, io_bma, io_logical
from biodivine.io_logical import (
    AeonModel,
    BmaImportOptions,
    BnetModel,
    BooleannetModel,
    Conversion,
    ConversionError,
    ConversionOptions,
    GinsimModel,
    MaBoSSModel,
    ParseError,
    TabularQualModel,
)

AEON = "$a: 1\na -> b\n$b: !a\n"
BNET = "targets, factors\nb, a\n"
BOOLEANNET = "a* = b\nb* = not a\n"
MABOSS_BND = """node a {
  logic = !b;
  rate_up = @logic ? $u : 0;
  rate_down = @logic ? 0 : $u;
}
node b {
  logic = !a;
  rate_up = @logic ? $u : 0;
  rate_down = @logic ? 0 : $u;
}
"""
MABOSS_CFG = "$u=1;\n"
SBML = """<?xml version="1.0" encoding="UTF-8"?>
<sbml xmlns="http://www.sbml.org/sbml/level3/version1/core" level="3" version="1"
      xmlns:qual="http://www.sbml.org/sbml/level3/version1/qual/version1" qual:required="true">
  <model>
    <listOfCompartments><compartment id="cell" constant="true"/></listOfCompartments>
    <qual:listOfQualitativeSpecies>
      <qual:qualitativeSpecies qual:id="target" qual:compartment="cell" qual:maxLevel="1"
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
BMA_JSON = (
    '{"Model": {"Name": "", "Variables": ['
    '{"Id": 0, "Name": "a", "RangeFrom": 0, "RangeTo": 1, "Formula": "1"},'
    '{"Id": 1, "Name": "b", "RangeFrom": 0, "RangeTo": 1, "Formula": "1-var(0)"}'
    '], "Relationships": []}, "Layout": {}}'
)
#: A formula outside the node-by-node fragment (`+` is arithmetic), so the import enumerates its
#: function table: 2^3 = 8 rows over the three Boolean regulators.
BMA_ARITH_JSON = (
    '{"Model": {"Name": "", "Variables": ['
    '{"Id": 0, "Name": "x", "RangeFrom": 0, "RangeTo": 1, "Formula": "0"},'
    '{"Id": 1, "Name": "a", "RangeFrom": 0, "RangeTo": 1, "Formula": "0"},'
    '{"Id": 2, "Name": "b", "RangeFrom": 0, "RangeTo": 1, "Formula": "0"},'
    '{"Id": 3, "Name": "c", "RangeFrom": 0, "RangeTo": 1, "Formula": "0"},'
    '{"Id": 4, "Name": "y", "RangeFrom": 0, "RangeTo": 1, "Formula": "var(1) + var(2) + var(3)"}'
    '], "Relationships": []}, "Layout": {}}'
)
TQ_SPECIES = (
    "Species_ID,Name,Type,Constant,InitialLevel,MaxLevel\n"
    "A,Signal,Internal,False,0,1\n"
    "B,Target,Internal,False,0,1\n"
)
TQ_TRANSITIONS = (
    "Transitions_ID,Name,Target,Level,Rule\n"
    "tr_A,A activation,A,1,A\n"
    "tr_B,B activation,B,1,A\n"
)
GINML = """<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE gxl SYSTEM "http://ginsim.org/GINML_2_2.dtd">
<gxl xmlns:xlink="http://www.w3.org/1999/xlink">
  <graph id="m" class="regulatory" nodeorder="A B">
    <node id="A" maxvalue="1">
      <value val="1"><exp str="B"/></value>
      <nodevisualsetting x="0" y="0" style=""/>
    </node>
    <node id="B" maxvalue="1">
      <nodevisualsetting x="10" y="20" style=""/>
    </node>
    <edge id="B:A" from="B" to="A" minvalue="1" sign="positive">
      <edgevisualsetting points="0,0" style=""/>
    </edge>
  </graph>
</gxl>
"""

KEBAB = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*$")
#: The variables of the shared fixture model, whatever the format calls them.
EXPECTED_VARIABLES = {"a", "b", "A", "B", "target", "signal"}


def write(path: Path, content: str) -> Path:
    path.write_text(content, encoding="utf-8")
    return path


def ginsim_archive() -> bytes:
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w") as archive:
        archive.writestr("GINsim-data/regulatoryGraph.ginml", GINML)
    return buffer.getvalue()


def tabular_qual_directory(directory: Path) -> Path:
    bundle = directory / "bundle"
    bundle.mkdir()
    write(bundle / "Test_Species.csv", TQ_SPECIES)
    write(bundle / "Test_Transitions.csv", TQ_TRANSITIONS)
    return bundle


def maboss_files(directory: Path) -> Path:
    write(directory / "model.bnd", MABOSS_BND)
    write(directory / "model.cfg", MABOSS_CFG)
    return directory / "model.bnd"


def make_source(directory: Path, fmt: str) -> Path:
    """The source file of one format, in `directory`."""
    if fmt == "aeon":
        return write(directory / "model.aeon", AEON)
    if fmt == "bnet":
        return write(directory / "model.bnet", BNET)
    if fmt == "booleannet":
        return write(directory / "model.booleannet.txt", BOOLEANNET)
    if fmt == "tabular-qual":
        return tabular_qual_directory(directory)
    if fmt == "ginsim":
        path = directory / "model.zginml"
        path.write_bytes(ginsim_archive())
        return path
    if fmt == "maboss":
        return maboss_files(directory)
    if fmt == "sbml":
        return write(directory / "model.xml", SBML)
    if fmt == "bma":
        return write(directory / "model.bma.json", BMA_JSON)
    raise AssertionError(fmt)


ALL_FORMATS = [
    "aeon",
    "bnet",
    "booleannet",
    "tabular-qual",
    "ginsim",
    "maboss",
    "sbml",
    "bma",
]


# -- one test per format, as a source ----------------------------------------------------------------


@pytest.mark.parametrize("fmt", ALL_FORMATS)
def test_every_format_converts_as_a_source(tmp_path: Path, fmt: str) -> None:
    source = make_source(tmp_path, fmt)
    result = biodivine.convert(source, tmp_path / "out.aeon")
    assert isinstance(result, Conversion)
    assert isinstance(result.value, AeonModel)
    assert set(result.value) & EXPECTED_VARIABLES
    for entry in result.report:
        assert KEBAB.match(entry.code)


@pytest.mark.parametrize("fmt", ALL_FORMATS)
def test_every_format_converts_as_a_target(tmp_path: Path, fmt: str) -> None:
    source = make_source(tmp_path, "aeon")
    if fmt == "tabular-qual":
        target = tmp_path / "out_dir"
        target.mkdir()
    elif fmt == "maboss":
        target = tmp_path / "out.bnd"
    elif fmt == "bma":
        target = tmp_path / "out.bma.json"
    elif fmt == "ginsim":
        target = tmp_path / "out.zginml"
    elif fmt == "sbml":
        target = tmp_path / "out.xml"
    else:
        target = tmp_path / "out.{}".format(fmt)
    result = biodivine.convert(source, target)
    assert isinstance(result, Conversion)
    assert target.exists(), fmt
    for entry in result.report:
        assert KEBAB.match(entry.code)


def test_aeon_to_bnet_writes_the_file_and_reports(tmp_path: Path) -> None:
    source = write(tmp_path / "model.aeon", AEON)
    target = tmp_path / "model.bnet"
    result = biodivine.convert(source, target)
    assert isinstance(result.value, BnetModel)
    assert result.value == BnetModel.parse(target.read_text(encoding="utf-8"))
    codes = {entry.code for entry in result.report}
    # `.bnet` has no syntax for regulations: the conversion reports what it dropped.
    assert "regulation-not-expressible" in codes


def test_bnet_to_booleannet(tmp_path: Path) -> None:
    source = write(tmp_path / "model.bnet", BNET)
    target = tmp_path / "out.booleannet.txt"
    result = biodivine.convert(source, target)
    assert isinstance(result.value, BooleannetModel)
    assert "b" in result.value


def test_booleannet_to_aeon_round_trip(tmp_path: Path) -> None:
    source = write(tmp_path / "model.booleannet.txt", BOOLEANNET)
    target = tmp_path / "out.aeon"
    result = biodivine.convert(source, target)
    assert isinstance(result.value, AeonModel)
    # The functions survive the round trip through the common model.
    back = biodivine.convert(target, tmp_path / "back.booleannet.txt")
    assert back.value.to_logical().value == result.value.to_logical().value


def test_tabular_qual_csv_directory_as_source_and_target(tmp_path: Path) -> None:
    bundle = tabular_qual_directory(tmp_path)
    result = biodivine.convert(bundle, tmp_path / "out.aeon")
    assert set(result.value) & EXPECTED_VARIABLES
    target = tmp_path / "sheets"
    target.mkdir()
    biodivine.convert(tmp_path / "out.aeon", target)
    written = sorted(path.name for path in target.iterdir())
    # The CSV form writes the sheets under their own names.
    assert "Species.csv" in written
    assert TabularQualModel.read(target) is not None


def test_tabular_qual_workbook_as_source_and_target(tmp_path: Path) -> None:
    model = TabularQualModel.from_parts(
        {"Test_Species.csv": TQ_SPECIES, "Test_Transitions.csv": TQ_TRANSITIONS}
    )
    workbook = tmp_path / "model.xlsx"
    workbook.write_bytes(model.to_workbook())
    result = biodivine.convert(workbook, tmp_path / "out.aeon")
    assert isinstance(result.value, AeonModel)
    biodivine.convert(tmp_path / "out.aeon", tmp_path / "out.xlsx")
    assert (tmp_path / "out.xlsx").read_bytes()[:2] == b"PK"


def test_ginsim_as_source_and_target(tmp_path: Path) -> None:
    source = tmp_path / "model.zginml"
    source.write_bytes(ginsim_archive())
    result = biodivine.convert(source, tmp_path / "out.aeon")
    assert "A" in result.value or "a" in result.value
    target = tmp_path / "out.zginml"
    converted = biodivine.convert(tmp_path / "out.aeon", target)
    assert isinstance(converted.value, GinsimModel)
    assert GinsimModel.read(target) == converted.value


def test_maboss_reads_its_configuration_and_writes_both_files(tmp_path: Path) -> None:
    source = maboss_files(tmp_path)
    result = biodivine.convert(source, tmp_path / "out.aeon")
    assert set(result.value) & {"a", "b"}
    target = tmp_path / "converted.bnd"
    converted = biodivine.convert(tmp_path / "out.aeon", target)
    assert isinstance(converted.value, MaBoSSModel)
    assert target.exists()
    # The configuration is written beside the network, under its own name.
    assert (tmp_path / "converted.cfg").exists()
    parts = MaBoSSModel.read(
        {
            "converted.bnd": target.read_text(encoding="utf-8"),
            "converted.cfg": (tmp_path / "converted.cfg").read_text(encoding="utf-8"),
        }
    )
    assert parts.to_logical().value == converted.value.to_logical().value


def test_sbml_as_source_and_target(tmp_path: Path) -> None:
    source = write(tmp_path / "model.xml", SBML)
    result = biodivine.convert(source, tmp_path / "out.aeon")
    assert set(result.value) & {"target", "signal"}
    target = tmp_path / "out.sbml"
    biodivine.convert(tmp_path / "out.aeon", target)
    assert target.exists()
    back = biodivine.convert(target, tmp_path / "back.aeon")
    assert back.value.to_logical().value == result.value.to_logical().value


def test_bma_as_source_and_target(tmp_path: Path) -> None:
    source = write(tmp_path / "model.bma.json", BMA_JSON)
    result = biodivine.convert(source, tmp_path / "out.aeon")
    assert set(result.value) & {"a", "b"}
    target = tmp_path / "out.bma.json"
    converted = biodivine.convert(tmp_path / "out.aeon", target)
    assert isinstance(converted.value, io_bma.BmaModel)
    assert io_bma.BmaModel.from_json_file(target) == converted.value


# -- the detection ----------------------------------------------------------------------------------


def test_a_wrong_extension_does_not_matter(tmp_path: Path) -> None:
    source = write(tmp_path / "model.txt", AEON)
    result = biodivine.convert(source, tmp_path / "out.bnet")
    assert isinstance(result.value, BnetModel)


def test_a_missing_extension_does_not_matter(tmp_path: Path) -> None:
    source = write(tmp_path / "model", AEON)
    result = biodivine.convert(source, tmp_path / "out.bnet")
    assert isinstance(result.value, BnetModel)
    archive = tmp_path / "archive"
    archive.write_bytes(ginsim_archive())
    assert isinstance(biodivine.convert(archive, tmp_path / "out2.aeon").value, AeonModel)


def test_an_unrecognizable_file_raises_with_diagnostics(tmp_path: Path) -> None:
    source = write(tmp_path / "mystery.xyz", "hello, world\nthis is not a model\n")
    with pytest.raises(ConvertError) as caught:
        biodivine.convert(source, tmp_path / "out.aeon")
    assert caught.value.diagnostics
    for diagnostic in caught.value.diagnostics:
        assert diagnostic.code == "format-unrecognized"
        assert diagnostic.message
        assert diagnostic.line >= 1
        assert diagnostic.column >= 1


def test_a_file_that_does_not_parse_raises_with_diagnostics(tmp_path: Path) -> None:
    source = write(tmp_path / "model.aeon", "$a: \n")
    with pytest.raises(ParseError) as caught:
        biodivine.convert(source, tmp_path / "out.aeon")
    assert caught.value.diagnostics
    for diagnostic in caught.value.diagnostics:
        assert diagnostic.code
        assert diagnostic.line >= 1
        assert diagnostic.column >= 1


# -- the options reach the Rust side ------------------------------------------------------------------


def test_renaming_produces_the_mapping_in_the_report(tmp_path: Path) -> None:
    # `a+b` is a perfectly good BooleanNet name and no `.aeon` name.
    source = write(tmp_path / "model.booleannet.txt", "a+b* = c\nc* = not a+b\n")
    with pytest.raises(ConversionError) as refused:
        biodivine.convert(source, tmp_path / "refused.aeon")
    assert any(entry.code == "invalid-name" for entry in refused.value.entries)
    options = ConversionOptions().with_renaming("allow")
    result = biodivine.convert(source, tmp_path / "renamed.aeon", options)
    renamed = [entry for entry in result.report if entry.code == "renamed"]
    assert renamed, "the mapping is in the report"
    for entry in renamed:
        assert entry.variable is not None
        assert entry.message


def test_the_dynamics_policy_gates_the_boolean_encoding(tmp_path: Path) -> None:
    # The same SBML document with a two-level species: a Boolean format cannot hold it.
    multi = SBML.replace(
        'qual:id="target" qual:compartment="cell" qual:maxLevel="1"',
        'qual:id="target" qual:compartment="cell" qual:maxLevel="2"',
    )
    assert 'qual:id="target" qual:compartment="cell" qual:maxLevel="2"' in multi
    source = write(tmp_path / "multi.xml", multi)
    with pytest.raises(ConversionError) as refused:
        biodivine.convert(source, tmp_path / "refused.aeon")
    assert any(entry.code == "multi-level-variable" for entry in refused.value.entries)
    options = ConversionOptions().with_dynamics("allow")
    result = biodivine.convert(source, tmp_path / "encoded.aeon", options)
    codes = {entry.code for entry in result.report}
    assert "boolean-encoding" in codes


def test_the_input_handling_option_reaches_the_rust_side(tmp_path: Path) -> None:
    # `a` is an input: it has a regulation and no function. MaBoSS writes an input as a node
    # with no attributes under `omit`, and with its identity function under `identity`.
    source = write(tmp_path / "model.aeon", "a -> b\n$b: !a\n")
    omitted = biodivine.convert(
        source, tmp_path / "omit.bnd", ConversionOptions().with_input_handling("omit")
    )
    identity = biodivine.convert(
        source, tmp_path / "identity.bnd", ConversionOptions().with_input_handling("identity")
    )
    assert "node a {}" in str(omitted.value)
    assert str(omitted.value) != str(identity.value)
    assert "logic = a;" in str(identity.value)


def test_the_bma_import_options_reach_the_rust_side(tmp_path: Path) -> None:
    source = write(tmp_path / "model.bma.json", BMA_ARITH_JSON)
    # The default options read the model ...
    assert biodivine.convert(source, tmp_path / "default.aeon").value is not None
    # ... and a limit below the eight rows of the table is an error that names the size.
    options = BmaImportOptions().with_table_size_limit(4)
    with pytest.raises(ConversionError) as caught:
        biodivine.convert(source, tmp_path / "limited.aeon", None, options)
    assert any(entry.code == "function-table-too-large" for entry in caught.value.entries)
    # A limit above them reads the same model.
    options = BmaImportOptions().with_table_size_limit(8)
    assert biodivine.convert(source, tmp_path / "raised.aeon", None, options).value is not None


# -- the dispatch only ------------------------------------------------------------------------------


def test_the_dispatch_table_covers_every_format() -> None:
    assert set(biodivine._convert.FORMATS) == set(ALL_FORMATS)
    for operations in biodivine._convert.FORMATS.values():
        assert callable(operations.read)
        assert callable(operations.to_logical)
        assert callable(operations.from_logical)
        assert callable(operations.write)


def test_convert_is_the_two_conversions_of_the_format_submodules(tmp_path: Path) -> None:
    """The entry point is the chain the submodules already offer, nothing else."""
    source = write(tmp_path / "model.aeon", AEON)
    target = tmp_path / "out.bnet"
    result = biodivine.convert(source, target)
    incoming = io_logical.aeon.to_logical(io_logical.aeon.read(source))
    outgoing = io_logical.bnet.from_logical(incoming.value)
    expected = [
        (entry.code, entry.variable, entry.message)
        for entry in list(incoming.report) + list(outgoing.report)
    ]
    assert expected == [
        (entry.code, entry.variable, entry.message) for entry in result.report
    ]
    assert target.read_text(encoding="utf-8") == str(outgoing.value)