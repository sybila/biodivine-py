"""The exception hierarchy raised by this library.

SBML-specific exceptions derive from :class:`SbmlError`.

* :class:`SbmlXmlError` - the input is not a well-formed XML document (or declares an encoding other
  than UTF-8).
* :class:`SbmlDocumentError` - the parsed XML document has no root element. Reserved: the XML parser
  rejects such a document first, so this class exists for the shape of the hierarchy rather than
  because a call raises it today.
* :class:`SbmlUnsupportedLevelError` - the document declares a level/version this library does not
  model. Reserved for the same reason, and a document of a published level that is not modelled is
  *not* this error either: it parses, and :meth:`~biodivine.sbml.Document.validate` reports the
  ``unmodelled-level`` lint for it, so a caller can repair it.
* :class:`SbmlNestingDepthError` - validation refused a document deeper than
  :data:`~biodivine.sbml.MAX_DOCUMENT_DEPTH`.
* :class:`SbmlIoError` - an underlying I/O operation failed.
* :class:`SbmlCancelledError` - a cancellation trigger fired while the operation was running.
* :class:`SbmlValidationError` - raised by :meth:`~biodivine.sbml.Document.validate_strict` when the
  document has an issue of severity ``ERROR``; its ``issues`` attribute is the
  :class:`~biodivine.sbml.ValidationResult`.
* :class:`~biodivine.sbml.InfixError` - infix formula parsing failed. The exception also derives
  from ``ValueError``. Its ``diagnostics`` attribute holds the messages and source ranges.
* :class:`~biodivine.sbml.references.RenameError` - the library refused an identifier rename.

A document that *violates a rule* of the specification is not an error: :meth:`Document.validate`
returns the issues, and only the strict form raises.

:doc:`/sbml/index` is the guide to this module, and its validation section says which failures are
reports rather than exceptions.
"""

from __future__ import annotations

from biodivine_sys import sbml as _sys

SbmlError = _sys.SbmlError
SbmlXmlError = _sys.SbmlXmlError
SbmlDocumentError = _sys.SbmlDocumentError
SbmlUnsupportedLevelError = _sys.SbmlUnsupportedLevelError
SbmlIoError = _sys.SbmlIoError
SbmlCancelledError = _sys.SbmlCancelledError
SbmlNestingDepthError = _sys.SbmlNestingDepthError


class SbmlValidationError(SbmlError):
    """Strict validation found errors. The ``issues`` attribute holds the validation report."""


# The classes are defined by the native module; present them where users import them from.
for _exception in (
    SbmlError,
    SbmlXmlError,
    SbmlDocumentError,
    SbmlUnsupportedLevelError,
    SbmlIoError,
    SbmlCancelledError,
    SbmlNestingDepthError,
):
    _exception.__module__ = "biodivine.sbml"
SbmlValidationError.__module__ = "biodivine.sbml"

__all__ = [
    "SbmlCancelledError",
    "SbmlDocumentError",
    "SbmlError",
    "SbmlIoError",
    "SbmlNestingDepthError",
    "SbmlUnsupportedLevelError",
    "SbmlValidationError",
    "SbmlXmlError",
]
