"""The one conversion entry point of the package: :func:`convert`.

A conversion reads a model file in one of the supported formats and writes it in another,
through the common intermediate model of :mod:`biodivine.io_logical`. This module holds no
conversion logic of its own: every step is a call into the format submodules of
:mod:`biodivine.io_logical` (and :mod:`biodivine.io_bma` for the BMA models), and the whole
dispatch is the table :data:`FORMATS` below — one entry per format, holding its four operations:
reading a file into its model class, converting the model to the common model, converting the
common model back into the target format, and writing the result to a file.
"""

from __future__ import annotations

import os
from pathlib import Path
from typing import Any, Callable, Dict, List, NamedTuple, Optional, Union

from . import io_bma, io_logical, sbml
from .io_logical import Conversion, ConversionOptions, ConversionReport, ReportEntry
from .io_logical.bma import BmaImportOptions

__all__ = ["ConvertError", "FORMATS", "convert"]

#: A file name, a path, or the bytes of a file whose content decides its format.
Source = Union[str, "os.PathLike[str]", bytes, bytearray]
#: A file name or a path.
Target = Union[str, "os.PathLike[str]"]


class ConvertError(ValueError):
    """A conversion could not start: the format of the source is not recognized, or the source
    does not hold what its format needs (a MaBoSS model is more than one file, and a TabularQual
    CSV model is a bundle of files).

    A file that *is* recognized but does not parse raises
    :class:`~biodivine.io_logical.ParseError` instead, and a conversion that fails raises
    :class:`~biodivine.io_logical.ConversionError`; both carry their diagnostics. This exception
    carries ``diagnostics`` too — one object per problem found before the conversion could
    start, each with a ``code``, a ``message``, a ``line`` and a ``column`` — in the shape the
    parser errors use.
    """

    def __init__(self, message: str, diagnostics: Optional[List[Any]] = None) -> None:
        super().__init__(message)
        #: The problems found before the conversion could start, in the order they were found.
        self.diagnostics: List[Any] = list(diagnostics) if diagnostics else []


class _DetectionDiagnostic(NamedTuple):
    """One problem found before the conversion could start, in the shape of a parser diagnostic."""

    code: str
    message: str
    line: int = 1
    column: int = 1
    severity: str = "error"


class _FormatOperations(NamedTuple):
    """The four operations the entry point dispatches, one set per format.

    Every operation is a function of the format submodules; nothing here implements any of
    them. ``read`` takes the source (a path, or the bytes of one), ``to_logical`` takes a model
    and the BMA import options (which only the BMA source uses), ``from_logical`` takes the
    common model and the conversion options, and ``write`` takes the converted model and the
    target path.
    """

    read: Callable[[Source], Any]
    to_logical: Callable[[Any, Optional[BmaImportOptions]], Conversion]
    from_logical: Callable[[Any, ConversionOptions], Conversion]
    write: Callable[[Any, Target], None]


def _source_text(source: Source) -> str:
    """The text of the source: the bytes decoded, or the file read as UTF-8."""
    if isinstance(source, (bytes, bytearray)):
        return bytes(source).decode("utf-8")
    path = Path(os.fspath(source))
    return path.read_text(encoding="utf-8")


def _source_bytes(source: Source) -> bytes:
    """The bytes of the source."""
    if isinstance(source, (bytes, bytearray)):
        return bytes(source)
    return Path(os.fspath(source)).read_bytes()


def _text_reader(parse: Callable[[str], Any]) -> Callable[[Source], Any]:
    """The read operation of a format whose model is one text file."""

    def read(source: Source) -> Any:
        return parse(_source_text(source))

    return read


def _read_maboss(source: Source) -> Any:
    """A MaBoSS model is its ``.bnd`` file, with the ``.cfg`` file of the same name when there
    is one: the configuration gives the parameter values the rates are read with."""
    if isinstance(source, (bytes, bytearray)):
        raise ConvertError(
            "a MaBoSS model is read from its .bnd file and its .cfg files, which are several"
            " files; pass the path of the .bnd file",
            [_DetectionDiagnostic("format-needs-files", "a MaBoSS model is more than one file")],
        )
    path = Path(os.fspath(source))
    parts = {path.name: path.read_text(encoding="utf-8")}
    config = path.with_suffix(".cfg")
    if config.is_file():
        parts[config.name] = config.read_text(encoding="utf-8")
    return io_logical.maboss.read(parts)


def _read_sbml(source: Source) -> Any:
    if isinstance(source, (bytes, bytearray)):
        return sbml.reads(bytes(source).decode("utf-8"))
    return sbml.read(os.fspath(source))


def _read_bma(source: Source) -> Any:
    text = _source_text(source)
    if text.lstrip().startswith("{"):
        return io_bma.BmaModel.from_json(text)
    return io_bma.BmaModel.from_xml(text)


def _read_ginsim(source: Source) -> Any:
    return io_logical.ginsim.GinsimModel.from_bytes(_source_bytes(source))


def _read_tabular_qual(source: Source) -> Any:
    if isinstance(source, (bytes, bytearray)):
        return io_logical.tabular_qual.TabularQualModel.from_workbook_bytes(
            bytes(source)
        )
    path = Path(os.fspath(source))
    if path.suffix == ".xlsx":
        return io_logical.tabular_qual.TabularQualModel.read_workbook(path)
    return io_logical.tabular_qual.TabularQualModel.read(path)


def _to_logical_plain(module: Any) -> Callable[[Any, Optional[BmaImportOptions]], Conversion]:
    """The ``to_logical`` operation of a format whose import takes no options of its own."""

    def to_logical(model: Any, _options: Optional[BmaImportOptions]) -> Conversion:
        return module.to_logical(model)

    return to_logical


def _to_logical_bma(
    model: Any, options: Optional[BmaImportOptions]
) -> Conversion:
    return io_logical.bma.to_logical(model, options)


def _from_logical(module: Any) -> Callable[[Any, ConversionOptions], Conversion]:
    def from_logical(model: Any, options: ConversionOptions) -> Conversion:
        return module.from_logical(model, options)

    return from_logical


def _write_text(model: Any, target: Target) -> None:
    Path(os.fspath(target)).write_text(str(model), encoding="utf-8")


def _write_maboss(model: Any, target: Target) -> None:
    """The ``.bnd`` part goes to the target path; every other part (the ``.cfg`` files) goes to
    the directory of the target, named after the target: a converted model holds one
    configuration, and it takes its name from the network file it configures."""
    target_path = Path(os.fspath(target))
    for name, text in model.write_parts().items():
        if name.endswith(".bnd"):
            path = target_path
        else:
            path = target_path.with_suffix(Path(name).suffix)
        path.write_text(text, encoding="utf-8")


def _write_ginsim(model: Any, target: Target) -> None:
    model.write(target)


def _write_tabular_qual(model: Any, target: Target) -> None:
    target_path = Path(os.fspath(target))
    if target_path.suffix == ".xlsx":
        model.write_workbook(target_path)
    else:
        model.write(target_path)


def _write_sbml(model: Any, target: Target) -> None:
    model.write(target)


def _write_bma(model: Any, target: Target) -> None:
    Path(os.fspath(target)).write_text(model.to_json(), encoding="utf-8")


#: The dispatch table: the name of every format (the ``kind`` of
#: :class:`~biodivine.io_logical.ModelFormat`), and the four operations of the format. The
#: operations are the functions of the format submodules of :mod:`biodivine.io_logical` and of
#: :mod:`biodivine.io_bma`; this module adds no conversion logic to any of them.
FORMATS: Dict[str, _FormatOperations] = {
    "aeon": _FormatOperations(
        _text_reader(io_logical.aeon.parse),
        _to_logical_plain(io_logical.aeon),
        _from_logical(io_logical.aeon),
        _write_text,
    ),
    "bnet": _FormatOperations(
        _text_reader(io_logical.bnet.parse),
        _to_logical_plain(io_logical.bnet),
        _from_logical(io_logical.bnet),
        _write_text,
    ),
    "booleannet": _FormatOperations(
        _text_reader(io_logical.booleannet.parse),
        _to_logical_plain(io_logical.booleannet),
        _from_logical(io_logical.booleannet),
        _write_text,
    ),
    "tabular-qual": _FormatOperations(
        _read_tabular_qual,
        _to_logical_plain(io_logical.tabular_qual),
        _from_logical(io_logical.tabular_qual),
        _write_tabular_qual,
    ),
    "ginsim": _FormatOperations(
        _read_ginsim,
        _to_logical_plain(io_logical.ginsim),
        _from_logical(io_logical.ginsim),
        _write_ginsim,
    ),
    "maboss": _FormatOperations(
        _read_maboss,
        _to_logical_plain(io_logical.maboss),
        _from_logical(io_logical.maboss),
        _write_maboss,
    ),
    "sbml": _FormatOperations(
        _read_sbml,
        _to_logical_plain(io_logical.sbml),
        _from_logical(io_logical.sbml),
        _write_sbml,
    ),
    "bma": _FormatOperations(
        _read_bma,
        _to_logical_bma,
        _from_logical(io_logical.bma),
        _write_bma,
    ),
}


class _StepReport(ConversionReport):
    """The report of a conversion through the common model: the entries of both steps, the
    source's first and the target's second, in the order each step produced them."""

    __slots__ = ("_steps",)

    def __init__(self, *steps: ConversionReport) -> None:
        self._steps: List[ConversionReport] = list(steps)

    @property
    def entries(self) -> List[ReportEntry]:
        """The entries of every step, in order."""
        return [entry for step in self._steps for entry in step.entries]

    @property
    def is_empty(self) -> bool:
        """Whether neither step dropped or rewrote anything."""
        return all(step.is_empty for step in self._steps)

    def __len__(self) -> int:
        return sum(len(step) for step in self._steps)

    def __iter__(self):
        return iter(self.entries)

    def __repr__(self) -> str:
        return "<ConversionReport: {} entries>".format(len(self))


def _detect_format(source: Source) -> str:
    """The name of the source format, decided by the content and then by the file name.

    A directory is a TabularQual CSV bundle: the sheets are files under it, and no other format
    of the workspace is a directory. The detection itself is the Rust content detection, reached
    through ``biodivine_sys``; nothing here recognizes a format by its own eyes.
    """
    if isinstance(source, (bytes, bytearray)):
        found = io_logical.ModelFormat.from_bytes(bytes(source))
    else:
        path = Path(os.fspath(source))
        if path.is_dir():
            return "tabular-qual"
        found = io_logical.ModelFormat.detect_bytes(path, path.read_bytes())
    if found is None:
        raise ConvertError(
            _unrecognized_message(source),
            [
                _DetectionDiagnostic(
                    "format-unrecognized",
                    _unrecognized_message(source),
                )
            ],
        )
    return found.kind


def _unrecognized_message(source: Source) -> str:
    """The message of the unrecognized-format diagnostic: what was looked at, and what it held."""
    if isinstance(source, (bytes, bytearray)):
        data = bytes(source)
        head = data[:64]
        return (
            "the content of the source is not a model file in any supported format"
            " (it starts with {!r})".format(head)
        )
    path = Path(os.fspath(source))
    try:
        head = path.read_bytes()[:64]
    except OSError:
        head = b""
    return (
        "the file {!s} is not a model file in any supported format: its content does not match"
        " any format, and its extension names none (it starts with {!r})".format(path, head)
    )


def _detect_target_format(target: Target) -> str:
    """The name of the target format, from the target's file name.

    The target does not exist yet, so its content cannot speak: the conventional extension
    decides (and ``.xlsx`` is a TabularQual workbook). An existing directory is a TabularQual
    CSV bundle. Anything else is an error that names what was looked at.
    """
    path = Path(os.fspath(target))
    if path.suffix == ".xlsx":
        return "tabular-qual"
    found = io_logical.ModelFormat.from_path(path)
    if found is not None:
        return found.kind
    if path.is_dir():
        return "tabular-qual"
    raise ConvertError(
        "the target file {!s} does not name a format: its extension is not one of the known"
        " ones (.aeon, .bnet, .booleannet, .zginml, .xlsx, .bnd, .sbml, .xml, .bma.json), and"
        " it is not an existing directory of TabularQual sheets".format(path),
        [
            _DetectionDiagnostic(
                "target-format-unrecognized",
                "the target name does not name a format",
            )
        ],
    )


def convert(
    source: Source,
    target: Target,
    options: Optional[ConversionOptions] = None,
    bma_import_options: Optional[BmaImportOptions] = None,
) -> Conversion:
    """Convert a model from one format to another, through the common intermediate model.

    The formats are picked from the files: the content of the source decides its format (the
    file extension is only a fallback, and a missing or wrong extension still works wherever
    the content is recognized), and the target's format is the one the target file's name
    says — the conventional extension of every format, ``.xlsx`` for a TabularQual workbook,
    and an existing directory for a TabularQual CSV bundle.

    Args:
        source: the model to convert: a path (a file, or a directory of TabularQual CSV
            sheets), or the bytes of a file.
        target: where to write the converted model: a path.
        options: the conversion options — the renaming policy, the dynamics policy and the
            input handling (see :class:`~biodivine.io_logical.ConversionOptions`). The
            default is the strictest: unexpressible names and changed dynamics are errors.
        bma_import_options: the options of a BMA import — the function-table limit (see
            :class:`~biodivine.io_logical.bma.BmaImportOptions`). Only a BMA source uses
            them.

    Returns:
        A :class:`~biodivine.io_logical.Conversion`: the converted model (an instance of the
        target format's class) and the ``report``, whose entries carry every kebab-case
        ``code``, the affected ``variable`` and a ``message`` — everything the conversion
        dropped or rewrote, from both steps of the way through the common model.

    Raises:
        ConvertError: if the format of the source is not recognized, or the source does not
            hold what its format needs.
        ParseError: if the source does not parse; the exception carries every diagnostic with
            its ``code``, ``message``, ``line`` and ``column``.
        ConversionError: if the conversion fails — a name the target cannot express, a change
            of dynamics the options do not allow; the exception carries every entry that made
            it fail.
        OSError: if a file cannot be read or written.
    """
    options = ConversionOptions() if options is None else options
    source_kind = _detect_format(source)
    target_kind = _detect_target_format(target)
    source_operations = FORMATS[source_kind]
    target_operations = FORMATS[target_kind]
    model = source_operations.read(source)
    incoming = source_operations.to_logical(model, bma_import_options)
    outgoing = target_operations.from_logical(incoming.value, options)
    target_operations.write(outgoing.value, target)
    return Conversion(
        None, outgoing.value, _StepReport(incoming.report, outgoing.report)
    )