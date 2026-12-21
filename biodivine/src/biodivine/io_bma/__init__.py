"""The BMA model: reading, writing, inspection and evaluation.

This module is the Python interface of the Rust crate ``biodivine-lib-io-bma``, the library of
the BMA model format (the JSON and XML forms of a Boolean or multi-valued model with its network,
layout and metadata). It is the idiomatic layer on top of the native ``biodivine_sys.io_bma``
module, which mirrors the Rust API one to one — including the editing API — and never returns a
native object of its own.

Quick start::

    from biodivine import io_bma

    model = io_bma.BmaModel.from_json(JSON_TEXT)
    assert "a" in model and len(model) == 1

    level = model.evaluate("a", {"b": 1})     # by name, or by variable id

    assert io_bma.BmaModel.from_json(model.to_json()) == model

The conversions to and from the common model live in :mod:`biodivine.io_logical.bma`; a model of
this module converts through it in both directions.
"""

from biodivine_sys.io_bma import __version__ as __version__

from .errors import (
    BmaEditError,
    BmaError,
    BmaFormatError,
    EvaluationError,
    InvalidExpressionError,
)
from .model import BmaModel, BmaNetwork, BmaRelationship, BmaVariable

__all__ = [
    "BmaEditError",
    "BmaError",
    "BmaFormatError",
    "BmaModel",
    "BmaNetwork",
    "BmaRelationship",
    "BmaVariable",
    "EvaluationError",
    "InvalidExpressionError",
    "__version__",
]