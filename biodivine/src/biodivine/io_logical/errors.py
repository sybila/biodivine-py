"""The exception hierarchy of the model I/O bindings."""

from __future__ import annotations

import biodivine_sys.io_logical as _sys

__all__ = [
    "ConversionError",
    "FormatError",
    "IoLogicalError",
    "ParseError",
]

#: The base class of every error the model I/O bindings raise.
IoLogicalError = _sys.IoLogicalError

#: A file could not be parsed. The exception carries ``diagnostics``: one object per problem,
#: each with ``code`` (a stable kebab-case code), ``message``, ``line`` and ``column`` (1-based),
#: and ``severity`` (``"error"`` or ``"warning"``). A parser reports *every* problem it finds,
#: with its position, and recovers at the next line or element.
ParseError = _sys.ParseError

#: A conversion failed: the dynamics would change, or the target format cannot express the model
#: and the options do not ask for a rewrite. The exception carries ``entries``: one object per
#: problem, each with a kebab-case ``code``, the affected ``variable`` (or ``None``) and a
#: ``message``.
ConversionError = _sys.ConversionError

#: An editing, reading or writing operation failed: a name was rejected, a file could not be read
#: or written, or a model was edited into an invalid state. The message is the Rust error's own.
FormatError = _sys.FormatError