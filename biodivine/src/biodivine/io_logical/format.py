"""The detection of the model format from a path and from content."""

from __future__ import annotations

from typing import Any, Optional

import biodivine_sys.io_logical as _sys

__all__ = ["ModelFormat"]


class ModelFormat:
    """A model format, detected from a file path and from the content it holds.

    The detection inspects the content first and only falls back to the path's extension when the
    content says nothing, so a file whose extension lies (or has none) is still recognized by what
    it contains.
    """

    __slots__ = ("_native",)

    def __init__(self, native: Any) -> None:
        self._native = native

    @staticmethod
    def from_path(path: Any) -> Optional["ModelFormat"]:
        """The format the path names, or ``None`` when the extension is not a model format."""
        found = _sys.ModelFormat.from_path(path)
        return None if found is None else ModelFormat(found)

    @staticmethod
    def from_content(text: str) -> Optional["ModelFormat"]:
        """The format the text is written in, or ``None`` when it is none they recognize."""
        found = _sys.ModelFormat.from_content(text)
        return None if found is None else ModelFormat(found)

    @staticmethod
    def from_bytes(data: bytes) -> Optional["ModelFormat"]:
        """The format the bytes are written in, or ``None``.

        The zip containers (a GINsim ``.zginml`` archive, an XLSX workbook) are recognized by
        their signature and their entry names; every text format by its content read as UTF-8.
        Bytes that are neither are ``None``.
        """
        found = _sys.ModelFormat.from_bytes(data)
        return None if found is None else ModelFormat(found)

    @staticmethod
    def detect(path: Optional[Any], text: str) -> Optional["ModelFormat"]:
        """The format of the file at `path` holding `text`, or ``None``.

        The path decides when it names a format the content agrees with; the content decides
        otherwise.
        """
        found = _sys.ModelFormat.detect(path, text)
        return None if found is None else ModelFormat(found)

    @staticmethod
    def detect_bytes(path: Optional[Any], data: bytes) -> Optional["ModelFormat"]:
        """The format of the file at `path` holding these bytes, or ``None``.

        The content decides when it speaks — including for the binary containers, which
        :meth:`detect` cannot take as text — and the extension is the fallback.
        """
        found = _sys.ModelFormat.detect_bytes(path, data)
        return None if found is None else ModelFormat(found)

    @property
    def kind(self) -> str:
        """The kebab-case name of the format (``"aeon"``, ``"bnet"``, ``"booleannet"``,
        ``"tabular-qual"``, ``"ginsim"``, ``"maboss"``, ``"sbml"`` or ``"bma"``)."""
        return self._native.kind

    def __eq__(self, other: object) -> bool:
        if not isinstance(other, ModelFormat):
            return NotImplemented
        return self.kind == other.kind

    def __hash__(self) -> int:
        return hash(self.kind)

    def __repr__(self) -> str:
        return "<ModelFormat: {}>".format(self.kind)