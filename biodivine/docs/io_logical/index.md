# Model I/O (`biodivine.io_logical`)

`biodivine.io_logical` reads, writes and converts Boolean and multi-valued models in every format
the Biodivine libraries support: `.aeon`, `.bnet`, BooleanNet, TabularQual (CSV and XLSX), GINsim,
MaBoSS, SBML-qual and BMA. The implementation is the Rust crate `biodivine-lib-io-logical` and the
format crates it converts through; this module is the Pythonic layer on top of it.

Every format is a submodule of this package, and every format converts through one common model,
`LogicalModel`: *n* formats need *n* converters, not *n²*. Conversions never lose information
silently: every conversion returns a `Conversion` — the converted `value` and a `report` of
everything the conversion dropped or rewrote, one entry per fact, each with a stable kebab-case
`code`. A conversion that would change the *dynamics* fails instead, raising `ConversionError`
with every entry that made it fail.

## A first program

```python
from biodivine import io_logical

model = io_logical.aeon.parse("$a: 1\na -> b\n$b: !a\n")
print(model.variables, len(model), "b" in model)
print(str(model))          # the file format: str(model) is what the model writes
```

Every model supports the Python protocols that fit its format: `str` is the file format, `repr`
a short summary, `==` compares models, and `len`, `in` and iteration run over the variable names
in source order.

## Conversions

```python
from biodivine import io_logical

logical = model.to_logical().value          # the common model
print(list(logical))

result = io_logical.booleannet.from_logical(logical)
print(str(result.value))                    # the BooleanNet text
for entry in result.report:
    print(entry.code, entry.variable, entry.message)
```

The options of a conversion live in `ConversionOptions`; they change what a conversion does with
what the target format cannot express (a name it cannot write, a model that is not Boolean). A
multi-valued model needs the Boolean encoding to reach a Boolean format, and the report then
records that the encoding moves a variable one level at a time:

```python
from biodivine import io_bma, io_logical
from biodivine.io_logical import ConversionOptions

multi = io_bma.BmaModel.from_json(
    '{"Model":{"Name":"m","Variables":[{"Name":"x","Id":1,"RangeFrom":0,'
    '"RangeTo":2,"Formula":"1"}],"Relationships":[]},"Layout":{}}'
)
logical = io_logical.bma.to_logical(multi).value
encoded = io_logical.booleannet.from_logical(
    logical, ConversionOptions().with_dynamics("allow")
)
print(sorted(encoded.value.variables))
for entry in encoded.report:
    print(entry.code, entry.message)
```

## The formats

| submodule | format | reading | writing |
| --- | --- | --- | --- |
| `io_logical.aeon` | `.aeon`: regulations, update functions, comments, `#!` annotations | `parse(text)`, `read(path)` | `str(model)` |
| `io_logical.bnet` | `.bnet`: the truth-table form of BoolNet | `parse(text)`, `read(path)` | `str(model)` |
| `io_logical.booleannet` | BooleanNet: rules, ranks, initial values, comments | `parse(text)`, `read(path)` | `str(model)` |
| `io_logical.tabular_qual` | TabularQual: CSV sheets and XLSX workbooks | `from_parts`, `read`, `read_workbook` | `write`, `to_workbook` |
| `io_logical.ginsim` | GINsim `.zginml` archives | `read`, `from_bytes` | `write`, `write_bytes` |
| `io_logical.maboss` | MaBoSS `.bnd` + `.cfg` | `read(parts)` | `write_parts` |
| `io_logical.sbml` | SBML-qual documents of `biodivine.sbml` | `to_logical(document)` | `from_logical(model)` |
| `io_logical.bma` | BMA models of `biodivine.io_bma` | `to_logical(model)` | `from_logical(model)` |

The SBML and BMA formats do not define their own model classes: SBML documents are the documents
of :mod:`biodivine.sbml`, and BMA models the models of :mod:`biodivine.io_bma`. One Python class
exists per type of those libraries across the whole package, and the converters take and return
those classes.

## Errors and diagnostics

A failed parse raises `ParseError`, carrying every diagnostic the parser found — each with its
`code`, `message`, `line` and `column` — because the parser reports every problem and recovers at
the next line or element:

```python
from biodivine import io_logical

try:
    io_logical.aeon.parse("a -> b\nx = 1 +\n")
except io_logical.ParseError as error:
    for diagnostic in error.diagnostics:
        print(diagnostic.code, diagnostic.line, diagnostic.column, diagnostic.message)
```

## What stays in the native module

The classes of this package cover the reading, the protocols and the conversions. The structured
parts of a model — the rules and regulations of a format, the sheets of TabularQual, the graph of
a GINsim archive, the editing API — are reachable through the native module
`biodivine_sys.io_logical` (and `biodivine_sys.io_bma` for BMA), which mirrors the Rust API one
to one. It is an implementation detail: importable, but its API may change in any release.
```{toctree}
:hidden:
api
```
