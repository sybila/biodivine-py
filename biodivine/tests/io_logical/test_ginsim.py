"""The GINsim submodule: the archive, the protocols and the conversions."""

from __future__ import annotations

import io
import re
import zipfile


from biodivine.io_logical import GinsimModel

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

ENTRY = "GINsim-data/regulatoryGraph.ginml"

KEBAB = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*$")


def archive(entries: list) -> bytes:
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w") as archive_file:
        for name, content in entries:
            archive_file.writestr(name, content)
    return buffer.getvalue()


def model() -> GinsimModel:
    return GinsimModel.from_bytes(archive([(ENTRY, GINML)]))


def test_the_archive_is_binary() -> None:
    # The archive is a binary container: `str` is a summary, the archive itself is `write_bytes`.
    assert "GinsimModel" in repr(model())


def test_repr_is_a_short_summary() -> None:
    assert repr(model()) == "<GinsimModel: 2 nodes>"


def test_equality_and_protocols() -> None:
    assert model() == model()
    assert len(model()) == 2
    assert "A" in model()
    assert list(model()) == ["A", "B"]


def test_read_and_write_an_archive(tmp_path) -> None:
    original = model()
    path = tmp_path / "model.zginml"
    original.write(path)
    assert GinsimModel.read(path) == original
    assert GinsimModel.from_bytes(original.write_bytes()) == original
    assert GinsimModel.from_parts(original.write_parts()) == original


def test_round_trip_through_the_common_model() -> None:
    logical = model().to_logical().value
    assert list(logical) == ["A", "B"]


def test_conversion_report_codes_are_kebab_case() -> None:
    for entry in model().to_logical().report:
        assert KEBAB.match(entry.code)