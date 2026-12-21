# BMA (`biodivine.io_bma`)

`biodivine.io_bma` reads, writes and inspects models of the BMA format — the JSON and XML forms
of a Boolean or multi-valued model with its network, layout and metadata. The implementation is
the Rust crate `biodivine-lib-io-bma`; this module is the Pythonic layer on top of it. The
conversions between BMA models and the common model of :mod:`biodivine.io_logical` live in
:mod:`biodivine.io_logical.bma` and work in both directions.

## A first program

```python
from biodivine import io_bma

model = io_bma.BmaModel.from_json(
    '{"Model":{"Name":"demo","Variables":[{"Name":"a","Id":1,"RangeFrom":0,'
    '"RangeTo":1,"Formula":"1"}],"Relationships":[]},"Layout":{}}'
)
print([variable.name for variable in model.network.variables])
```

The model supports the protocols that fit it: `str(model)` is the JSON text, `repr` a short
summary, `==` compares models, and `len`, `in` and iteration run over the variable names. `in`
also accepts a variable id.

## Evaluation

The update function of a variable evaluates under a valuation of levels; the library normalises
every input level from the range of the variable it comes from to the range of the evaluated
variable, and truncates the output into the range:

```python
print(model.evaluate("a", {}))
```

## Reading, writing and inspecting

`from_json` and `from_xml` read text (and `from_json_file` / `from_xml_file` read a file);
`to_json` and `to_xml` write text. The network gives the variables and the relationships; a
variable gives its id, name, level range and formula; the relationships give their endpoints and
their type (`Activator` or `Inhibitor`).

A failed read raises `BmaFormatError`, carrying `kind` (`"json"` or `"xml"`); a failed evaluation
raises `EvaluationError`, carrying a kebab-case `kind` and the data of the failure. The full
editing API is in the native module `biodivine_sys.io_bma`.
```{toctree}
:hidden:
api
```
