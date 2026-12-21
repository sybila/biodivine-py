"""The SBML-qual format: conversion between SBML documents and the common model.

SBML documents are not a class of this package: they are the :class:`~biodivine.sbml.Document`
objects of the SBML wrapper, and one Python class exists per SBML type across the whole package.
The converter of this module takes such a document and returns one, so a document built or read
by :mod:`biodivine.sbml` converts unchanged, and a converted document is one the SBML wrapper
reads, validates and writes.

Terms keep document order, and conflicting terms give a ``conflicting-terms`` warning. On export,
overlapping terms are made disjoint by conjoining each condition with the negation of the earlier
ones; terms that are already disjoint are written unchanged. ``consumption`` and ``production``
effects are refused. A ``<ci>`` that names an input id resolves to its ``thresholdLevel``.
"""

from __future__ import annotations

from typing import Any, Optional

import biodivine_sys.io_logical as _sys

from ._base import native_logical, native_options, wrap_conversion
from .conversion import Conversion, ConversionOptions
from .logical import LogicalModel

__all__ = ["from_logical", "to_logical"]


def _native_document(document: Any) -> Any:
    """The native SBML object for a :class:`~biodivine.sbml.Document`, or for a native one."""
    from biodivine.sbml import Document as SbmlDocument

    if isinstance(document, SbmlDocument):
        # The SBML document keeps its native object in `_native`; the converter needs it, and
        # the two modules belong to the one distribution.
        return getattr(document, "_native")
    return document


def _wrap_document(native: Any) -> Any:
    from biodivine.sbml import Document as SbmlDocument

    return SbmlDocument(native)


def to_logical(document: Any) -> Conversion:
    """An SBML-qual document as the common intermediate model.

    Accepts a :class:`~biodivine.sbml.Document` or the native ``Sbml`` object of
    ``biodivine_sys.sbml``; anything else raises a ``TypeError`` naming the class.

    Raises:
        ConversionError: if the conversion fails; the exception carries every entry.
    """
    return wrap_conversion(
        _sys.sbml_to_logical(_native_document(document)), LogicalModel._wrap
    )


def from_logical(
    model: Any, options: Optional[ConversionOptions] = None
) -> Conversion:
    """The common model as an SBML-qual document: a :class:`~biodivine.sbml.Document` the SBML
    wrapper reads, validates and writes.

    Raises:
        ConversionError: if the conversion fails; the exception carries every entry.
    """
    return wrap_conversion(
        _sys.sbml_from_logical(native_logical(model), native_options(options)),
        _wrap_document,
    )