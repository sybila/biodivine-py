"""The conversion machinery: options, format detection, report codes and the GIL."""

from __future__ import annotations

import re
import threading
import time

import pytest

from biodivine import io_bma, io_logical
from biodivine.io_logical import (
    ConversionError,
    ConversionOptions,
    ModelFormat,
)

KEBAB = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*$")


def test_the_default_options_are_the_strictest() -> None:
    options = ConversionOptions()
    assert options.renaming == "refuse"
    assert options.dynamics == "forbid"
    assert options.input_handling == "identity"
    assert repr(options)


def test_the_options_build_new_objects() -> None:
    options = ConversionOptions().with_renaming("allow").with_dynamics("allow")
    assert options.renaming == "allow"
    assert options.dynamics == "allow"
    # The original is unchanged.
    assert ConversionOptions().renaming == "refuse"


def test_a_refused_name_is_an_error_and_a_renaming_rewrites_it() -> None:
    # `β` is a valid `.aeon` name but not a `.bnet` one.
    model = io_logical.aeon.parse("$β: 1\nβ -> γ\n$γ: !β\n")
    logical = model.to_logical().value
    assert "β" in logical

    with pytest.raises(ConversionError) as refused:
        io_logical.bnet.from_logical(logical)
    codes = [entry.code for entry in refused.value.entries]
    assert "invalid-name" in codes

    conversion = io_logical.bnet.from_logical(
        logical, ConversionOptions().with_renaming("allow")
    )
    codes = [entry.code for entry in conversion.report]
    assert "renamed" in codes
    for code in codes:
        assert KEBAB.match(code)


def test_a_multi_valued_model_needs_the_encoding_option() -> None:
    logical = io_logical.bma.to_logical(
        io_bma.BmaModel.from_json(
            '{"Model":{"Name":"m","Variables":[{"Name":"x","Id":1,"RangeFrom":0,'
            '"RangeTo":2,"Formula":"1"}],"Relationships":[]},"Layout":{}}'
        )
    ).value

    with pytest.raises(ConversionError) as refused:
        io_logical.booleannet.from_logical(logical)
    assert "multi-level-variable" in [
        entry.code for entry in refused.value.entries
    ]

    conversion = io_logical.booleannet.from_logical(
        logical, ConversionOptions().with_dynamics("allow")
    )
    assert "boolean-encoding" in [entry.code for entry in conversion.report]
    # The encoding moves one level at a time, and the report says so.
    assert sorted(conversion.value.variables) == ["x_b1", "x_b2"]


def test_the_format_detection() -> None:
    assert ModelFormat.from_content("$a: 1\na -> b\n").kind == "aeon"
    assert ModelFormat.from_content("targets, factors\na , \n").kind == "bnet"
    assert ModelFormat.from_content("a = True\n").kind == "booleannet"
    assert ModelFormat.from_path("model.aeon").kind == "aeon"
    assert ModelFormat.from_path("model.bnet").kind == "bnet"
    assert ModelFormat.from_path("model.txt") is None
    detected = ModelFormat.detect("model.aeon", "$a: 1\n")
    assert detected is not None and detected.kind == "aeon"
    # The content decides when the path lies.
    detected = ModelFormat.detect("model.aeon", "a = True\n")
    assert detected is not None and detected.kind == "booleannet"


def test_parsing_releases_the_gil() -> None:
    """A package-level parse of a large input does not block a probe thread.

    The input is sized so that a debug build needs seconds to parse it (measured: about one
    second per million BooleanNet rules); if the parse held the GIL, the probe thread could not
    run its small piece of Python within the two-second window. In a release build the parse is
    faster than the window and the test passes without discriminating, as in the `_sys` crates;
    the discriminating run is the debug one.
    """
    count = 2_500_000
    text = "".join([f"A{i}* = A{(i + 1) % count}\n" for i in range(count)])

    started = threading.Event()
    parsed = threading.Event()

    def parse() -> None:
        started.set()
        io_logical.booleannet.parse(text)
        parsed.set()

    parser = threading.Thread(target=parse)
    parser.start()
    assert started.wait(10)
    # Give the parse a head start, so the probe looks for the interpreter while it runs.
    time.sleep(0.15)

    probe_ran = []

    def probe() -> None:
        sum(range(100))
        probe_ran.append(True)

    probe_thread = threading.Thread(target=probe)
    probe_thread.start()
    probe_thread.join(timeout=2)
    assert probe_ran, (
        "the probe thread did not get the interpreter within 2 s: the parse holds the GIL"
    )

    parser.join()
    assert parsed.is_set()