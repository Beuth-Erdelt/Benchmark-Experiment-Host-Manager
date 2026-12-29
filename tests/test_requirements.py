"""
Every package that bexhoma imports is declared in requirements.txt.

Authors: Patrick K. Erdelt
Copyright (C) 2026 Patrick K. Erdelt
SPDX-License-Identifier: AGPL-3.0-or-later
See LICENSE for details.
"""
from __future__ import annotations

import ast
import re
import sys
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent

#: Packages whose import name differs from their name in requirements.txt.
DISTRIBUTIONS = {'yaml': 'pyyaml', 'IPython': 'ipython', 'hiyapyco': 'hiyapyco'}

#: Imports that need no requirement, with the reason.
NOT_REQUIRED = {
    'boto3': 'only in the dashboard pod (bexhoma/object_storage_client.py)',
    'botocore': 'comes with boto3',
}


def _imported() -> dict:
    """Imported top-level module to one file importing it, for all of bexhoma."""
    found = {}
    for path in sorted((REPO / 'bexhoma').rglob('*.py')):
        for node in ast.walk(ast.parse(path.read_text(encoding='utf-8'))):
            if isinstance(node, ast.Import):
                names = [alias.name for alias in node.names]
            elif isinstance(node, ast.ImportFrom) and node.level == 0:
                names = [node.module]
            else:
                continue
            for name in names:
                found.setdefault(name.split('.')[0], str(path.relative_to(REPO)))
    return found


def _declared() -> set:
    """Names in requirements.txt, lower case."""
    lines = (REPO / 'requirements.txt').read_text(encoding='utf-8').splitlines()
    names = (re.match(r'[A-Za-z0-9_.-]+', line.strip()) for line in lines)
    return {name.group(0).lower() for name in names if name}


class RequirementsTest(unittest.TestCase):
    """requirements.txt is complete."""

    def test_every_import_is_declared(self) -> None:
        """No package is only installed because another one needs it."""
        declared = _declared()
        missing = {name: file for name, file in _imported().items()
                   if name not in sys.stdlib_module_names and name != 'bexhoma' and name not in NOT_REQUIRED
                   and DISTRIBUTIONS.get(name, name).lower() not in declared}
        self.assertEqual(missing, {})


if __name__ == '__main__':
    unittest.main()
