"""Which harness drove a run: a version people compare, digests that pin it down.

The prompts, the tool descriptions and the refusal messages are what the model
reads, so a change to any of them can change what the agent does. Two runs are
only comparable when the harness that drove them is, and that has to be
answerable without a git checkout: bexhoma also runs from an installed package
or a container image.

Three values answer it:

* ``HARNESS_VERSION`` is the label to compare runs by. Bump it as follows:

  - **major**: a tool or a phase changes, or the harness starts or stops
    reading a contract;
  - **minor**: text the model reads from the harness changes -- a system
    prompt, a tool description, a refusal or error text, a ``kind`` of
    refusal;
  - **patch**: nothing the model sees changes.

  A change inside a contract does not bump it: each contract has its own
  version, and every phase records the digests of the contracts it used
  (``catalog_sha256``, ``result_contract_sha256``, ``method_sha256``). Runs
  are compared by the harness version together with those.

* :func:`text_fingerprint` digests every string literal in the harness, which
  is where all of its model-visible text lives. Comments, docstrings and code
  that only moves text around leave it unchanged. ``TEXT_FINGERPRINT`` holds the
  value for the current version, and a test fails when the two drift apart --
  the reminder to bump ``HARNESS_VERSION``. The literals include some text the
  model never sees (command-line help, progress lines); a change to those still
  trips the test and takes a patch bump.

* :func:`sources_sha256` digests the source files themselves, including the
  bexhoma modules the harness validates and submits through. It pins the exact
  code of a run, uncommitted edits included, which a version cannot.

Authors: Leonhard Liu
Copyright (C) 2026 Patrick K. Erdelt
SPDX-License-Identifier: AGPL-3.0-or-later
See LICENSE for details.
"""
from __future__ import annotations

import ast
import hashlib
from pathlib import Path
from typing import Any

import bexhoma

__all__ = [
    "HARNESS_VERSION", "TEXT_FINGERPRINT",
    "harness_revision", "sources_sha256", "text_fingerprint",
]

#: The harness version recorded with every run; see the module docstring for
#: when to bump which part.
HARNESS_VERSION = "1.1.0"

#: :func:`text_fingerprint` of ``HARNESS_VERSION``. Update it only together
#: with ``HARNESS_VERSION``.
TEXT_FINGERPRINT = "92c06b63d479367ddb3510551ea7ca102ffaf41ebd3c8570fac82bbad6659d29"

_PACKAGE = Path(__file__).resolve().parent

#: Bexhoma modules whose checks and messages reach the model through validate
#: and submit, relative to the bexhoma package.
_BEXHOMA_SOURCES = ("spec.py", "spec_argv.py", "environment.py")


def _harness_sources() -> list[Path]:
    """Return the harness's own modules, without this one.

    This module holds ``TEXT_FINGERPRINT``, so digesting its literals would
    make the fingerprint depend on itself.
    """
    return sorted(path for path in _PACKAGE.glob("*.py") if path.name != Path(__file__).name)


def _normalised(path: Path) -> bytes:
    """Read a source file with CRLF line endings turned into LF.

    A Windows checkout and a Linux image of the same code must digest alike.
    """
    return path.read_bytes().replace(b"\r\n", b"\n")


def _text_literals(source: str) -> list[str]:
    """Return the string literals of one module, without bare string statements.

    A bare string statement is a docstring or an inert note; it never reaches
    the model. The literal parts of f-strings are included, their
    placeholders are not.
    """
    tree = ast.parse(source)
    inert = {
        id(node.value) for node in ast.walk(tree)
        if isinstance(node, ast.Expr)
        and isinstance(node.value, ast.Constant) and isinstance(node.value.value, str)
    }
    return [
        node.value for node in ast.walk(tree)
        if isinstance(node, ast.Constant) and isinstance(node.value, str)
        and id(node) not in inert
    ]


def text_fingerprint() -> str:
    """Digest the text the harness can show the model.

    The literals are sorted before hashing, so moving text between functions
    or modules does not change the digest; changing, adding or removing it does.

    :return: Hex SHA-256 over the sorted literals.
    :rtype: str
    """
    literals: list[str] = []
    for path in _harness_sources():
        literals.extend(_text_literals(_normalised(path).decode("utf-8")))
    digest = hashlib.sha256()
    for literal in sorted(literals):
        digest.update(literal.encode("utf-8"))
        digest.update(b"\0")
    return digest.hexdigest()


def sources_sha256() -> str:
    """Digest the harness modules and the bexhoma modules it validates through.

    Each file is keyed by its package-relative name, so the digest is the same
    in a checkout, an installed package and an image.

    :return: Hex SHA-256 over ``name:digest`` lines in name order.
    :rtype: str
    """
    bexhoma_package = Path(bexhoma.__file__).resolve().parent
    files = {f"agent/harness/{path.name}": path for path in _PACKAGE.glob("*.py")}
    for name in _BEXHOMA_SOURCES:
        path = bexhoma_package / name
        if path.is_file():
            files[f"bexhoma/{name}"] = path
    digest = hashlib.sha256()
    for name in sorted(files):
        file_digest = hashlib.sha256(_normalised(files[name])).hexdigest()
        digest.update(f"{name}:{file_digest}\n".encode("utf-8"))
    return digest.hexdigest()


def harness_revision() -> dict[str, Any]:
    """Identify the harness that drove a phase, for the trajectory.

    :return: ``{"version", "text_sha256", "sources_sha256", "bexhoma_version"}``.
    :rtype: dict[str, Any]
    """
    return {
        "version": HARNESS_VERSION,
        "text_sha256": text_fingerprint(),
        "sources_sha256": sources_sha256(),
        "bexhoma_version": bexhoma.__version__,
    }
