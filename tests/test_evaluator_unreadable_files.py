"""
Files the evaluator cannot read are errors in the summary, not silence (#1167).

Authors: Patrick K. Erdelt
Copyright (C) 2026 Patrick K. Erdelt
SPDX-License-Identifier: AGPL-3.0-or-later
See LICENSE for details.
"""
from __future__ import annotations

import contextlib
import io
import json
import tempfile
import unittest
from pathlib import Path

from bexhoma.benchmarks.dbmsbenchmarker.evaluator import map_index_to_queryname
from bexhoma.evaluators.base import EvaluatorBase

__all__ = []


class UnreadableFilesTest(unittest.TestCase):

    def setUp(self) -> None:
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.path = Path(folder.name)
        self.evaluator = EvaluatorBase.__new__(EvaluatorBase)
        self.evaluator.path = folder.name
        self.evaluator.workflow_errors = {}

    def test_log_that_cannot_be_read(self) -> None:
        name = str(self.path / 'gone.log')
        self.assertTrue(self.evaluator.log_to_df(name).empty)
        self.assertEqual(list(self.evaluator.workflow_errors[name]), ['log could not be read'])

    def test_log_that_is_not_utf8(self) -> None:
        """The known error is found in spite of a Latin-1 character."""
        log = self.path / 'a.log'
        log.write_bytes('gr\xfc\xdfe\nhost: Temporary failure in name resolution\n'.encode('latin-1'))
        self.evaluator.log_to_df(str(log))
        self.assertEqual(self.evaluator.workflow_errors[str(log)], {'Temporary failure in name resolution': ['host: ']})

    def test_fine_log(self) -> None:
        log = self.path / 'a.log'
        log.write_text('all fine\n', encoding='utf-8')
        self.evaluator.log_to_df(str(log))
        self.assertEqual(self.evaluator.workflow_errors, {})

    def test_broken_connection_file(self) -> None:
        (self.path / 'connections.config').write_text(json.dumps([]), encoding='utf-8')
        (self.path / 'pg-1-1-1.config').write_text('[{"name": ', encoding='utf-8')
        with contextlib.redirect_stdout(io.StringIO()) as out:
            self.assertTrue(self.evaluator.get_connections_of_experiment().empty)
        self.assertIn('connection pg-1-1-1 is left out', out.getvalue())
        errors, = self.evaluator.workflow_errors.values()
        self.assertEqual(list(errors), ['connection could not be read'])


class QueryTitleTest(unittest.TestCase):

    def test_title_comes_from_the_given_properties(self) -> None:
        properties = {'1': {'config': {'title': 'Pricing Summary'}}, '2': {'config': {}}}
        self.assertEqual([map_index_to_queryname(query, properties) for query in ('Q1', 'Q2', 'Q3')],
                         ['Pricing Summary', 'Q2', 'Q3'])


if __name__ == '__main__':
    unittest.main()
