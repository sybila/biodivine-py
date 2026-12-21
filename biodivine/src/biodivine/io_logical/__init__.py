"""Reading, writing and converting Boolean and multi-valued models.

This module is the Python interface of the Rust crate ``biodivine-lib-io-logical`` and of the
format crates it converts through. Every model format is a submodule of this package:

* :mod:`biodivine.io_logical.aeon` - the ``.aeon`` format: regulations, update functions with
  parameters, comments and ``#!`` annotations;
* :mod:`biodivine.io_logical.bnet` - the ``.bnet`` truth-table format of the R package BoolNet;
* :mod:`biodivine.io_logical.booleannet` - the BooleanNet format of the R package BooleanNet:
  rules, ranks, initial values and comments;
* :mod:`biodivine.io_logical.tabular_qual` - the TabularQual format: CSV directories and XLSX
  workbooks;
* :mod:`biodivine.io_logical.ginsim` - the GINsim ``.zginml`` archives: graphs, rules, layout,
  annotations and initial states;
* :mod:`biodivine.io_logical.maboss` - the MaBoSS ``.bnd``/``.cfg`` models, whose dynamics the
  rates define;
* :mod:`biodivine.io_logical.sbml` - SBML-qual documents, as the documents of
  :mod:`biodivine.sbml`;
* :mod:`biodivine.io_logical.bma` - the conversions between the models of
  :mod:`biodivine.io_bma` and the common model.

Quick start::

    from biodivine import io_logical

    model = io_logical.aeon.parse("$a: 1\na -> b\n$b: !a\n")
    assert "b" in model and len(model) == 2

    # Every format converts through one common model ...
    logical = model.to_logical().value
    assert "b" in logical

    # ... and the common model converts back to any format, with a report of everything the
    # target format cannot express.
    result = io_logical.booleannet.from_logical(logical)
    assert "b = !a" in str(result.value)
    for entry in result.report:
        print(entry.code, entry.variable, entry.message)

The conversions never lose information silently: a conversion returns a
:class:`~biodivine.io_logical.conversion.Conversion` — the converted ``value`` and its
``report``, one entry per thing the conversion dropped or rewrote, each with a stable kebab-case
``code``. A conversion that would change the *dynamics* fails instead, raising
:class:`~biodivine.io_logical.errors.ConversionError` with every entry that made it fail.

A failed parse raises :class:`~biodivine.io_logical.errors.ParseError` carrying every diagnostic
the parser found — each with its ``code``, ``message``, ``line`` and ``column`` — and recovers at
the next line or element, so one call reports every problem in the input.

The classes of this package are idiomatic wrappers of the native ``biodivine_sys.io_logical``
module, which mirrors the Rust API one to one — including the full editing API of every format.
Parsing, writing and converting release the GIL, so a long operation in one thread does not
freeze the others.
"""

from biodivine_sys.io_logical import __version__ as __version__

from . import aeon as aeon
from . import bma as bma
from . import bnet as bnet
from . import booleannet as booleannet
from . import ginsim as ginsim
from . import maboss as maboss
from . import sbml as sbml
from . import tabular_qual as tabular_qual
from .aeon import AeonModel
from .bnet import BnetModel
from .booleannet import BooleannetModel
from .bma import BmaImportOptions
from .conversion import (
    Conversion,
    ConversionOptions,
    ConversionReport,
    ReportEntry,
)
from .errors import ConversionError, FormatError, IoLogicalError, ParseError
from .format import ModelFormat
from .ginsim import GinsimModel
from .logical import LogicalModel
from .maboss import MaBoSSModel
from .tabular_qual import TabularQualModel

__all__ = [
    "AeonModel",
    "BmaImportOptions",
    "BnetModel",
    "BooleannetModel",
    "Conversion",
    "ConversionError",
    "ConversionOptions",
    "ConversionReport",
    "FormatError",
    "GinsimModel",
    "IoLogicalError",
    "LogicalModel",
    "MaBoSSModel",
    "ModelFormat",
    "ParseError",
    "ReportEntry",
    "TabularQualModel",
    "__version__",
    "aeon",
    "bma",
    "bnet",
    "booleannet",
    "ginsim",
    "maboss",
    "sbml",
    "tabular_qual",
]