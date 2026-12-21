"""The exception hierarchy of the BMA bindings.

All exceptions derive from :class:`BmaError`.
"""

from __future__ import annotations

import biodivine_sys.io_bma as _sys

__all__ = [
    "BmaEditError",
    "BmaError",
    "BmaFormatError",
    "EvaluationError",
    "InvalidExpressionError",
]

#: The base class of every error the BMA bindings raise.
BmaError = _sys.BmaError

#: A BMA document could not be read or written. The exception carries ``kind``: ``"json"`` or
#: ``"xml"``, the file format that failed.
BmaFormatError = _sys.BmaFormatError

#: The evaluation of an update function failed. The exception carries ``kind``: a stable
#: kebab-case code (``"missing-input"``, ``"division-by-zero"``, ``"empty-aggregation"``,
#: ``"unknown-variable"``, ``"invalid-formula"``, ``"missing-update-function"``,
#: ``"negative-constant"``, ``"constant-mismatch"``, ``"evaluation"``), and the data of the
#: failure: ``var_id``, ``function``, ``expression``, ``value`` and ``level``, each ``None`` when
#: the kind does not carry it.
EvaluationError = _sys.EvaluationError

#: An update function formula could not be parsed. The exception carries ``expression`` (the text
#: the parser refused), ``position`` (where in it the parser stopped) and ``message`` (what it
#: expected there).
InvalidExpressionError = _sys.InvalidExpressionError

#: An editing or validation operation failed: a name was rejected, a variable or relationship id
#: was not found, or a model was edited into an invalid state. The message is the Rust error's
#: own.
BmaEditError = _sys.BmaEditError