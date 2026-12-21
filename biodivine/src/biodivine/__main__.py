"""The command line of the package: ``python -m biodivine convert <source> <target>``.

The command converts a model file from one format to another and prints the report of the
conversion: one line per entry, with the stable kebab-case code, the affected variable and the
message. The conversion itself is :func:`biodivine.convert`; the command only parses its
arguments, prints the result and maps failures to exit codes:

* ``0`` — the conversion succeeded (the report went to the standard output);
* ``1`` — the source does not parse, the conversion failed, or a file could not be read or
  written (the diagnostics went to the standard error);
* ``2`` — the arguments are wrong (the usage went to the standard error).
"""

from __future__ import annotations

import argparse
import sys
from typing import List, Optional, Sequence

from ._convert import ConvertError, convert
from .io_logical import ConversionError, ConversionOptions, ParseError
from .io_logical.bma import BmaImportOptions

__all__: List[str] = []


def _print_diagnostics(diagnostics: Sequence) -> None:
    """Prints parse diagnostics, one per line, with their position."""
    for diagnostic in diagnostics:
        print(
            "  {} at {}:{}: {}".format(
                diagnostic.code, diagnostic.line, diagnostic.column, diagnostic.message
            ),
            file=sys.stderr,
        )


def _print_entries(entries: Sequence) -> None:
    """Prints conversion entries, one per line, with the affected variable."""
    for entry in entries:
        variable = "" if entry.variable is None else " [{}]".format(entry.variable)
        print("  {}{}: {}".format(entry.code, variable, entry.message), file=sys.stderr)


def _run_convert(args: argparse.Namespace) -> int:
    options = (
        ConversionOptions()
        .with_renaming(args.renaming)
        .with_dynamics(args.dynamics)
        .with_input_handling(args.inputs)
    )
    bma_options: Optional[BmaImportOptions] = None
    if args.bma_table_size_limit is not None:
        bma_options = BmaImportOptions().with_table_size_limit(args.bma_table_size_limit)
    try:
        result = convert(args.source, args.target, options, bma_options)
    except ConvertError as error:
        print("error: {}".format(error), file=sys.stderr)
        _print_diagnostics(error.diagnostics)
        return 1
    except ParseError as error:
        print("error: the source does not parse:", file=sys.stderr)
        _print_diagnostics(error.diagnostics)
        return 1
    except ConversionError as error:
        print("error: the conversion failed:", file=sys.stderr)
        _print_entries(error.entries)
        return 1
    except OSError as error:
        print("error: {}".format(error), file=sys.stderr)
        return 1
    print("converted {} to {}".format(args.source, args.target))
    entries = result.report.entries
    if entries:
        print("{} report entries:".format(len(entries)))
        for entry in entries:
            variable = "" if entry.variable is None else " [{}]".format(entry.variable)
            print("  {}{}: {}".format(entry.code, variable, entry.message))
    else:
        print("the conversion dropped and rewrote nothing")
    return 0


def main(argv: Optional[Sequence[str]] = None) -> int:
    """The command line entry point: the process exit code."""
    parser = argparse.ArgumentParser(
        prog="python -m biodivine",
        description="Reading, writing and converting Boolean and multi-valued models.",
    )
    commands = parser.add_subparsers(dest="command", required=True)

    converter = commands.add_parser(
        "convert",
        help="convert a model file from one format to another",
        description=(
            "Converts the model in SOURCE to the format of TARGET, picking both formats from"
            " the files. Prints the report of the conversion: one line per entry, with its"
            " code, the affected variable and the message."
        ),
    )
    converter.add_argument("source", help="the model file to convert (or a directory of"
    " TabularQual CSV sheets)")
    converter.add_argument("target", help="the file to write the converted model to")
    converter.add_argument(
        "--renaming",
        choices=["refuse", "allow"],
        default="refuse",
        help="what happens to a name the target format cannot express: refuse (the default)"
        " or allow (rewrite the names injectively, and report the mapping)",
    )
    converter.add_argument(
        "--dynamics",
        choices=["forbid", "allow"],
        default="forbid",
        help="what happens when the dynamics would change: forbid (the default) or allow"
        " (apply the multi-valued-to-Boolean encoding, and report it)",
    )
    converter.add_argument(
        "--inputs",
        choices=["identity", "omit"],
        default="identity",
        help="how inputs are written: identity (the default; the identity function) or omit"
        " (leave the function out where the target format allows it)",
    )
    converter.add_argument(
        "--bma-table-size-limit",
        type=int,
        default=None,
        metavar="N",
        help="the maximum number of rows a BMA formula evaluation may enumerate (only a BMA"
        " source uses it)",
    )

    args = parser.parse_args(argv)
    if args.command == "convert":
        return _run_convert(args)
    return 2


if __name__ == "__main__":
    sys.exit(main())