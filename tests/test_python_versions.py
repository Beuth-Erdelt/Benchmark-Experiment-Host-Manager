"""
The Python versions CI tests are the ones the package declares (#975).

The matrix of the pytest job in ``.github/workflows/tests.yml`` and the
``Programming Language :: Python :: 3.x`` classifiers in ``pyproject.toml`` list the
same versions, and the oldest of them is the one ``requires-python`` allows.

Authors: Patrick K. Erdelt
Copyright (C) 2026 Patrick K. Erdelt
SPDX-License-Identifier: AGPL-3.0-or-later
See LICENSE for details.
"""
import os
import re
import unittest

import yaml

try:
    import tomllib
except ModuleNotFoundError:  # Python 3.10
    tomllib = None

_REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _pyproject_text() -> str:
    with open(os.path.join(_REPO, 'pyproject.toml'), encoding='utf-8') as file:
        return file.read()


def _classifier_versions() -> list:
    return re.findall(r'"Programming Language :: Python :: (3\.\d+)"', _pyproject_text())


def _matrix_versions() -> list:
    with open(os.path.join(_REPO, '.github', 'workflows', 'tests.yml'), encoding='utf-8') as file:
        workflow = yaml.safe_load(file)
    return [str(version) for version in workflow['jobs']['pytest']['strategy']['matrix']['python']]


class PythonVersionsTest(unittest.TestCase):

    def test_classifiers_are_the_ci_matrix(self):
        self.assertEqual(_classifier_versions(), _matrix_versions())

    def test_the_oldest_is_the_one_requires_python_allows(self):
        minimum = re.search(r'requires-python\s*=\s*">=(3\.\d+)', _pyproject_text()).group(1)
        self.assertEqual(_matrix_versions()[0], minimum)

    @unittest.skipIf(tomllib is None, 'tomllib from Python 3.11 on')
    def test_pyproject_parses(self):
        with open(os.path.join(_REPO, 'pyproject.toml'), 'rb') as file:
            self.assertIn('classifiers', tomllib.load(file)['project'])


if __name__ == '__main__':
    unittest.main()
