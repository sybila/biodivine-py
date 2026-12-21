"""Asserts that the extension's dependency graph holds exactly one source per Biodivine package.

A `#[pyclass]` type is registered with the interpreter by the extension it is compiled into, and
every `_sys` crate is linked into the one extension of this repository. If two requirements on the
same Biodivine package resolved to two different sources — a git tag for one crate and a local
checkout for another — the extension would link two copies of the wrapper classes, and the
cross-crate downcasts (an SBML document handed to the model I/O converter, a BMA model handed to
the bridge) would fail at runtime only, with no compile-time warning. The root `Cargo.toml`
patches every source to the local checkout; this script checks that the patches do their work.

Three assertions, all on `cargo tree -p biodivine-py-sys` and `Cargo.lock`:

* every Biodivine package resolves to exactly one source;
* `Cargo.lock` holds no git source for any Biodivine package (and no git source at all);
* `biodivine-lib-param-bn` is absent from the graph: the extension mirrors the BMA library
  without its `param-bn` feature, by design.

Usage: `python3 scripts/check_sources.py` from anywhere; it finds the repository from its own
location.
"""

from __future__ import annotations

import re
import subprocess
import sys
from pathlib import Path

REPOSITORY = Path(__file__).resolve().parents[1]

# A `cargo tree` line for a dependency: the name, the version and the source in parentheses. The
# source is a path for a path requirement, `proc-macro` for the proc-macro marker, or a URL for a
# git or registry requirement.
TREE_LINE = re.compile(r"(biodivine-[a-z0-9-]+) v[0-9][^ ]* \(([^)]+)\)")


def cargo_tree(*args: str) -> str:
    result = subprocess.run(
        ["cargo", "tree", "-p", "biodivine-py-sys", *args],
        cwd=REPOSITORY,
        check=True,
        capture_output=True,
        text=True,
    )
    return result.stdout


def one_source_per_package(tree: str) -> None:
    sources: dict[str, set[str]] = {}
    for name, source in TREE_LINE.findall(tree):
        sources.setdefault(name, set()).add(source)
    duplicates = {
        name: sorted(found) for name, found in sources.items() if len(found) > 1
    }
    assert not duplicates, (
        "these Biodivine packages resolve to more than one source — the extension would link "
        f"two copies of their classes:\n{duplicates}"
    )
    assert sources, "the tree holds no Biodivine package at all"


def no_git_sources(lock: str) -> None:
    git_lines = [
        line.strip()
        for line in lock.splitlines()
        if line.strip().startswith('source = "git+')
    ]
    assert not git_lines, (
        "Cargo.lock holds git sources; every Biodivine package must resolve to the local "
        f"checkout:\n{chr(10).join(git_lines)}"
    )


def param_bn_absent(tree: str) -> None:
    assert "biodivine-lib-param-bn" not in tree, (
        "biodivine-lib-param-bn is in the extension's graph; the BMA wrapper mirrors the "
        "library without its param-bn feature"
    )


def main() -> int:
    tree = cargo_tree()
    one_source_per_package(tree)
    # The feature-level tree is the sharper assertion: it shows the features every package was
    # built with, so a feature that pulls param-bn in would show here even where the package
    # itself does not appear in the normal tree.
    param_bn_absent(cargo_tree("-e", "features"))
    param_bn_absent(tree)
    no_git_sources((REPOSITORY / "Cargo.lock").read_text(encoding="utf-8"))
    print("check_sources: one source per Biodivine package, no git sources, no param-bn")
    return 0


if __name__ == "__main__":
    sys.exit(main())