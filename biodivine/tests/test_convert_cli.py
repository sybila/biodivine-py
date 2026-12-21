"""The command line: ``python -m biodivine convert``, tested as a subprocess.

The command only dispatches: it parses its arguments, calls :func:`biodivine.convert` and prints
the report. The tests run the installed package the way a user does, and check the exit codes,
the report on the standard output and the diagnostics on the standard error.
"""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

import pytest

AEON = "$a: 1\na -> b\n$b: !a\n"
BNET = "targets, factors\nb, a\n"
MULTI_SBML = """<?xml version="1.0" encoding="UTF-8"?>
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


def run(*args: str, cwd: Path) -> subprocess.CompletedProcess:
    """Runs the command the way a user does, with the interpreter of the test suite."""
    return subprocess.run(
        [sys.executable, "-m", "biodivine", *args],
        cwd=cwd,
        capture_output=True,
        text=True,
        timeout=120,
    )


@pytest.fixture
def aeon_source(tmp_path: Path) -> Path:
    source = tmp_path / "model.aeon"
    source.write_text(AEON, encoding="utf-8")
    return source


def test_convert_prints_the_report(aeon_source: Path, tmp_path: Path) -> None:
    target = tmp_path / "model.bnet"
    done = run("convert", str(aeon_source), str(target), cwd=tmp_path)
    assert done.returncode == 0, done.stderr
    assert "converted {} to {}".format(aeon_source, target) in done.stdout
    # `.bnet` has no syntax for regulations: the report names what the conversion dropped.
    assert "regulation-not-expressible" in done.stdout
    # One line per entry: the code, the variable when there is one, and the message.
    entry_lines = [
        line for line in done.stdout.splitlines() if line.startswith("  ") and ":" in line
    ]
    assert entry_lines
    for line in entry_lines:
        assert "[" not in line or "]" in line
    assert target.exists()


def test_a_clean_conversion_says_so(aeon_source: Path, tmp_path: Path) -> None:
    # The same format in and out keeps everything: an empty report.
    target = tmp_path / "copy.aeon"
    done = run("convert", str(aeon_source), str(target), cwd=tmp_path)
    assert done.returncode == 0, done.stderr
    assert "dropped and rewrote nothing" in done.stdout


def test_a_parse_failure_exits_one_with_diagnostics(aeon_source: Path, tmp_path: Path) -> None:
    broken = tmp_path / "broken.aeon"
    broken.write_text("$a: \n", encoding="utf-8")
    done = run("convert", str(broken), str(tmp_path / "out.aeon"), cwd=tmp_path)
    assert done.returncode == 1
    assert "does not parse" in done.stderr
    # Every diagnostic carries its code, its message and its position.
    assert "invalid-function at 1:" in done.stderr


def test_a_conversion_failure_exits_one_with_entries(tmp_path: Path) -> None:
    source = tmp_path / "multi.xml"
    source.write_text(MULTI_SBML, encoding="utf-8")
    done = run("convert", str(source), str(tmp_path / "out.aeon"), cwd=tmp_path)
    assert done.returncode == 1
    assert "conversion failed" in done.stderr
    assert "multi-level-variable" in done.stderr
    # The dynamics option is the way through, and it is an option of the command.
    done = run(
        "convert", str(source), str(tmp_path / "out.aeon"), "--dynamics", "allow", cwd=tmp_path
    )
    assert done.returncode == 0, done.stderr
    assert "boolean-encoding" in done.stdout


def test_the_options_reach_the_conversion(tmp_path: Path) -> None:
    # A BooleanNet name with a `+`: refused by default, rewritten with the option, and the
    # mapping is in the report.
    source = tmp_path / "model.booleannet.txt"
    source.write_text("a+b* = c\nc* = not a+b\n", encoding="utf-8")
    done = run("convert", str(source), str(tmp_path / "out.aeon"), cwd=tmp_path)
    assert done.returncode == 1
    assert "invalid-name" in done.stderr
    done = run(
        "convert", str(source), str(tmp_path / "out.aeon"), "--renaming", "allow", cwd=tmp_path
    )
    assert done.returncode == 0, done.stderr
    assert "renamed" in done.stdout


def test_an_unrecognizable_file_exits_one(tmp_path: Path) -> None:
    source = tmp_path / "mystery.xyz"
    source.write_text("hello, world\n", encoding="utf-8")
    done = run("convert", str(source), str(tmp_path / "out.aeon"), cwd=tmp_path)
    assert done.returncode == 1
    assert "not a model file" in done.stderr


def test_the_options_of_the_command_are_offered(tmp_path: Path) -> None:
    done = run("convert", "--help", cwd=tmp_path)
    assert done.returncode == 0
    for option in ("--renaming", "--dynamics", "--inputs", "--bma-table-size-limit"):
        assert option in done.stdout


def test_the_command_needs_a_source_and_a_target(tmp_path: Path) -> None:
    done = run("convert", cwd=tmp_path)
    assert done.returncode == 2
    done = run(cwd=tmp_path)
    assert done.returncode == 2


def test_a_bma_source_honours_the_table_size_option(tmp_path: Path) -> None:
    source = tmp_path / "model.bma.json"
    source.write_text(
        '{"Model": {"Name": "", "Variables": ['
        '{"Id": 0, "Name": "x", "RangeFrom": 0, "RangeTo": 1, "Formula": "0"},'
        '{"Id": 1, "Name": "a", "RangeFrom": 0, "RangeTo": 1, "Formula": "0"},'
        '{"Id": 2, "Name": "b", "RangeFrom": 0, "RangeTo": 1, "Formula": "0"},'
        '{"Id": 3, "Name": "c", "RangeFrom": 0, "RangeTo": 1, "Formula": "0"},'
        '{"Id": 4, "Name": "y", "RangeFrom": 0, "RangeTo": 1, "Formula": "var(1) + var(2) + var(3)"}'
        '], "Relationships": []}, "Layout": {}}',
        encoding="utf-8",
    )
    done = run(
        "convert",
        str(source),
        str(tmp_path / "out.aeon"),
        "--bma-table-size-limit",
        "4",
        cwd=tmp_path,
    )
    assert done.returncode == 1
    assert "function-table-too-large" in done.stderr