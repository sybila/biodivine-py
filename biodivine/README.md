# biodivine

The Python interface of the Biodivine libraries. Every library is a submodule of the `biodivine`
package, and every submodule is an idiomatic Python layer over a Rust implementation:

| submodule | what it does | Rust crate |
| --- | --- | --- |
| `biodivine.xml_dom` | build, parse, edit, validate and serialize XML documents, with full namespace support and thread-safe documents | [`biodivine-lib-xml-dom`](https://github.com/sybila/biodivine-lib-xml-dom) |
| `biodivine.sbml` | read, edit and validate SBML documents, including MathML formulas and Level 3 packages such as FBC, Layout and qual | [`biodivine-lib-sbml`](https://github.com/sybila/biodivine-lib-sbml) |
| `biodivine.io_logical` | read, write and convert Boolean and multi-valued models in every format — `.aeon`, `.bnet`, BooleanNet, TabularQual, GINsim, MaBoSS, SBML-qual and BMA — through one common model | [`biodivine-lib-io-logical`](https://github.com/sybila/biodivine-lib-io-logical) |
| `biodivine.io_bma` | read, write and inspect BMA models: their networks, their update functions and their evaluation | [`biodivine-lib-io-bma`](https://github.com/sybila/biodivine-lib-io-bma) |

```sh
pip install biodivine
# or
conda install -c conda-forge -c daemontus biodivine
```

## XML DOM

The following builds a small namespaced document, checks that it is valid, and serializes it:

```python
import biodivine.xml_dom as xml

document = xml.Document()
ex = xml.Namespace("http://example.com", "ex")

root = document.create_element(("root", ex))
root.declare_namespace(ex)
document.set_root(root)

child = document.create_element(("child", ex))
child.append_child(document.create_text("Hello, World!"))
root.append_child(child)

assert document.is_valid()
assert document.write() == (
    '<ex:root xmlns:ex="http://example.com"><ex:child>Hello, World!</ex:child></ex:root>'
)
```

## SBML

Available from `biodivine` 0.2.0. This example reads a model, adds a species to its compartment,
and validates the edited document.

```python
from biodivine import sbml

source = """<sbml xmlns="http://www.sbml.org/sbml/level3/version2/core" level="3" version="2">
  <model>
    <listOfCompartments><compartment id="c1" constant="true"/></listOfCompartments>
  </model>
</sbml>"""

document = sbml.reads(source)                    # or sbml.read("model.sbml")
print(document.level, document.version)          # 3 2

species = document.model.create_species()
item = sbml.Species.new_empty(document)
item.id = "s1"
item.compartment = "c1"
item.has_only_substance_units = False
item.boundary_condition = False
item.constant = False
species.append(item)

report = document.validate()
for issue in report:
    print(issue)
assert report.is_valid
```

## Conversion between formats

`biodivine.convert` converts a model file from any supported format to any other, picking both
formats from the files. It returns the converted model and the report of everything the conversion
dropped or rewrote; the same conversion runs as `python -m biodivine convert model.aeon model.bnet`.

```python
from pathlib import Path
import tempfile

import biodivine

with tempfile.TemporaryDirectory() as directory:
    source = Path(directory) / "model.aeon"
    target = Path(directory) / "model.bnet"
    source.write_text("$a: 1\na -> b\n$b: !a\n", encoding="utf-8")

    result = biodivine.convert(source, target)

    assert len(result.value) == 2
    for entry in result.report:
        print(entry.code, entry.variable, entry.message)
```

## How it fits together

The Rust code of all libraries is compiled into one native extension, distributed as the
[`biodivine-sys`](https://pypi.org/project/biodivine-sys/) package and installed automatically as
a dependency. Because every library shares that extension, the objects of one library (say, an XML
document) can be handed to another library directly. You never need to import `biodivine_sys`
yourself: the classes of `biodivine` accept Python values in several convenient forms, follow
Python protocols (`len`, iteration, indexing, equality, hashing) and never return a native object.

## Documentation

* The [API reference](https://biodivine.fi.muni.cz/docs/biodivine-py/latest/) documents every
  submodule, class and function, with examples. It describes the latest release; the reference of
  an earlier version `X.Y.Z` is at `https://biodivine.fi.muni.cz/docs/biodivine-py/vX.Y.Z/`.
* The [Biodivine book](https://biodivine.fi.muni.cz/book/latest/) teaches the libraries with
  runnable examples in Python and Rust.
* The source code, the issue tracker and the development workflow are in the
  [`biodivine-py`](https://github.com/sybila/biodivine-py) repository.
