# Conversion between formats (`biodivine.convert`)

One function converts a model from any supported format to any other: it picks both formats from
the files — the content of the source decides its format, and the file extension is only a
fallback — reads the model, converts it through the common intermediate model, writes it to the
target, and returns the report of everything the conversion dropped or rewrote. The same
conversion runs from the command line:

```sh
python -m biodivine convert model.aeon model.bnet
```

```python
from pathlib import Path
import tempfile

import biodivine

with tempfile.TemporaryDirectory() as directory:
    source = Path(directory) / "model.aeon"
    target = Path(directory) / "model.bnet"
    source.write_text("$a: 1\na -> b\n$b: !a\n", encoding="utf-8")

    result = biodivine.convert(source, target)

    # The converted model, in the target format's class, and its report ...
    assert len(result.value) == 2
    for entry in result.report:
        print(entry.code, entry.variable, entry.message)
```

The options of every converter are the options of the function: the renaming policy, the dynamics
policy and the input handling come from a
{doc}`biodivine.io_logical <io_logical/index>`
:class:`~biodivine.io_logical.ConversionOptions`, and the function-table limit of a BMA import
from its :class:`~biodivine.io_logical.bma.BmaImportOptions`. The conversion itself happens in
Rust; this function only maps the files, the formats and the options.

A file whose extension lies (or has none) is still converted wherever its content is recognized;
a file in no supported format raises
:class:`biodivine.ConvertError` with a diagnostic, a file that does not parse raises
:class:`~biodivine.io_logical.ParseError` with every diagnostic, and a conversion that fails
raises :class:`~biodivine.io_logical.ConversionError` with every entry that made it fail.

## API reference

```{eval-rst}
.. autofunction:: biodivine.convert
```

```{eval-rst}
.. autoclass:: biodivine.ConvertError
   :members:
```