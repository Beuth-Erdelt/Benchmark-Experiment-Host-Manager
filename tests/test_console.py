"""
Progress messages are log records, and look like the output of print() (#1170).

Authors: Patrick K. Erdelt
Copyright (C) 2026 Patrick K. Erdelt
SPDX-License-Identifier: AGPL-3.0-or-later
See LICENSE for details.
"""
from __future__ import annotations

import ast
import contextlib
import io
import logging
import unittest
from pathlib import Path

from bexhoma import console

__all__ = []

PACKAGE = Path(__file__).resolve().parent.parent / 'bexhoma'

#: Modules whose output is what the user asked for, or is read by another program: they print.
PRINTS = {
    'console.py',                    # the handler
    'object_storage_client.py',      # answers in JSON, runs alone in the dashboard pod
    'export/sections.py',            # the summary
    'experiments/base.py',           # heading, tests and outcome of the summary
}


class ConsoleTest(unittest.TestCase):
    """What the messages look like, and how they are filtered."""

    def setUp(self) -> None:
        self.logger = logging.getLogger(console.LOGGER_NAME)
        console._logger()
        self.addCleanup(self.logger.setLevel, self.logger.level)

    def output(self, function, *values, **kwargs) -> str:
        """Stdout of one call."""
        with contextlib.redirect_stdout(io.StringIO()) as stdout:
            function(*values, **kwargs)
        return stdout.getvalue()

    def test_same_text_as_print(self) -> None:
        for values in (('text',), ('a', 1, None), (), ('100 % of %s and %d',), ({'a': 1},)):
            for function in (console.info, console.warning, console.error):
                with self.subTest(values=values, function=function.__name__):
                    self.assertEqual(self.output(function, *values), self.output(print, *values))

    def test_end(self) -> None:
        with contextlib.redirect_stdout(io.StringIO()) as stdout:
            console.info('waiting: ', end='')
            console.info('done')
        self.assertEqual(stdout.getvalue(), 'waiting: done\n')

    def test_levels_can_be_filtered(self) -> None:
        self.logger.setLevel(logging.WARNING)
        self.assertEqual(self.output(console.info, 'progress'), '')
        self.assertEqual(self.output(console.warning, 'careful'), 'careful\n')

    def test_messages_can_be_collected(self) -> None:
        with self.assertLogs(console.LOGGER_NAME, logging.INFO) as logs:
            console.info('progress')
            console.error('failure')
        self.assertEqual([(r.levelname, r.getMessage()) for r in logs.records],
                         [('INFO', 'progress'), ('ERROR', 'failure')])
        # the place in the code that sent the message, not console.py
        self.assertEqual(logs.records[0].filename, Path(__file__).name)

    def test_shown_once_with_debug_logging(self) -> None:
        records = []
        handler = logging.Handler()
        handler.emit = records.append
        logging.getLogger().addHandler(handler)
        self.addCleanup(logging.getLogger().removeHandler, handler)
        self.output(console.info, 'progress')
        self.assertEqual(records, [])


class NoPrintTest(unittest.TestCase):
    """Modules of the package send messages instead of printing them."""

    def test_only_listed_modules_print(self) -> None:
        for path in sorted(PACKAGE.rglob('*.py')):
            name = path.relative_to(PACKAGE).as_posix()
            if name in PRINTS or name.startswith('scripts/'):
                continue
            calls = [node.lineno for node in ast.walk(ast.parse(path.read_text(encoding='utf-8')))
                     if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id == 'print']
            with self.subTest(name):
                self.assertEqual(calls, [], 'use bexhoma.console')


if __name__ == '__main__':
    unittest.main()
