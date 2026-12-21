"""The GIL is released around the BMA reads: a package-level read of a large document does not
block a probe thread.

The document is sized so that a debug build needs seconds to read it (measured: about
75–95 ms per megabyte, a 100,000-variable document is ~38 MB and reads in ~2.8 s); if the read
held the GIL, the probe thread could not run its small piece of Python within the two-second
window. In a release build the read is faster than the window and the test passes without
discriminating, as in the `_sys` crates; the discriminating run is the debug one.
"""

from __future__ import annotations

import json
import threading
import time

from biodivine import io_bma


def test_reading_releases_the_gil() -> None:
    count = 100_000
    refs = 40
    # Every formula references the same variables, so the string is built once and shared.
    formula = "+".join(f"var({(r % count) + 1})" for r in range(refs))
    document = {
        "Model": {
            "Name": "big",
            "Variables": [
                {"Name": f"v{i}", "Id": i, "RangeFrom": 0, "RangeTo": 4, "Formula": formula}
                for i in range(1, count + 1)
            ],
            "Relationships": [],
        },
        "Layout": {},
    }
    text = json.dumps(document)

    started = threading.Event()
    read = threading.Event()

    def read_model() -> None:
        started.set()
        io_bma.BmaModel.from_json(text)
        read.set()

    parser = threading.Thread(target=read_model)
    parser.start()
    assert started.wait(30)
    time.sleep(0.15)

    probe_ran = []

    def probe() -> None:
        sum(range(100))
        probe_ran.append(True)

    probe_thread = threading.Thread(target=probe)
    probe_thread.start()
    probe_thread.join(timeout=2)
    assert probe_ran, (
        "the probe thread did not get the interpreter within 2 s: the read holds the GIL"
    )

    parser.join()
    assert read.is_set()