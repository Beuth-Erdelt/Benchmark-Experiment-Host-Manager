"""
The ratchet of #1058: ruff checks the line length (E501) everywhere except in the modules
listed in ``[tool.ruff.lint.per-file-ignores]`` of ``pyproject.toml``, which still have long
lines. An entry must go once its module is clean, so the list only shrinks.

Authors: Patrick K. Erdelt
Copyright (C) 2026 Patrick K. Erdelt
SPDX-License-Identifier: AGPL-3.0-or-later
See LICENSE for details.
"""
import os
import unittest

try:
    import tomllib
except ImportError:  # Python 3.10
    tomllib = None

_REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _pyproject() -> dict:
    with open(os.path.join(_REPO, 'pyproject.toml'), 'rb') as file:
        return tomllib.load(file)


@unittest.skipIf(tomllib is None, 'tomllib from Python 3.11 on')
class LongLinesTest(unittest.TestCase):

    def test_e501_is_selected(self):
        self.assertIn('E501', _pyproject()['tool']['ruff']['lint']['select'])

    def test_every_exempt_module_still_has_a_long_line(self):
        config = _pyproject()['tool']
        limit = config['ruff']['line-length']
        exempt = [path for path, rules in config['ruff']['lint'].get('per-file-ignores', {}).items()
                  if 'E501' in rules]
        for path in exempt:
            with self.subTest(module=path):
                filename = os.path.join(_REPO, path)
                self.assertTrue(os.path.isfile(filename), f'{path} does not exist: remove its entry')
                with open(filename, encoding='utf-8') as file:
                    longest = max((len(line.rstrip('\n')) for line in file), default=0)
                self.assertGreater(longest, limit, f'{path} has no long line any more: remove its entry')


if __name__ == '__main__':
    unittest.main()
