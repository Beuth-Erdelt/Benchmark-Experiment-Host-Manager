"""Tests for scripts/run-missing-docs.py: which runs may overlap, and what is run. No cluster needed.

Authors: Patrick K. Erdelt
Copyright (C) 2026 Patrick K. Erdelt
SPDX-License-Identifier: AGPL-3.0-or-later
See LICENSE for details.
"""
from __future__ import annotations

import contextlib
import importlib.util
import io
from pathlib import Path
import sys
import tempfile
import unittest

__all__ = []

ROOT = Path(__file__).resolve().parent.parent
_spec = importlib.util.spec_from_file_location('run_missing_docs', ROOT / 'scripts' / 'run-missing-docs.py')
runner = importlib.util.module_from_spec(_spec)
sys.modules['run_missing_docs'] = runner  # dataclasses look the module up
_spec.loader.exec_module(runner)


def _run(log, *resources):
    return runner.Run(log, [], frozenset(resources))


class CommandTest(unittest.TestCase):
    def test_commands_of_the_scripts(self):
        runs = {run.log: run for run in runner.collect_runs()}
        self.assertEqual(len(runs), sum(map(len, runner.RUNS.values())))
        for run in runs.values():
            with self.subTest(log=run.log):
                self.assertNotIn('-ms', run.args)
                self.assertEqual(runner.values_of(run.args, '-mse'), ['1'])
                self.assertEqual(runner.values_of(run.args, '-ks'), ['no'])
                self.assertEqual(run.args[-1], 'run')
                self.assertNotIn('$', ' '.join(run.args))
        cache = runs['docs_tpch_trino_cache'].args
        self.assertIn('deployment[bexhoma-deployment-trino].container[dbms].env.BEXHOMA_S3_CACHE_SIZE=20Gi', cache)

    def test_resources(self):
        runs = {run.log: run.resources for run in runner.collect_runs()}
        self.assertEqual(runs['docs_tpch_trino'], frozenset())
        self.assertTrue(runs['docs_tpch_trino_storage'] & runs['docs_tpch_trino_cluster'])
        self.assertTrue(runs['docs_tpch_starrocks_s3'] & runs['docs_tpch_starrocks_s3_nocache'])
        self.assertFalse(runs['docs_tpch_starrocks_s3'] & runs['docs_ssb_starrocks_s3'])
        self.assertEqual(runs['docs_benchbase_postgresql_ycsb_a'], frozenset())


class OrderTest(unittest.TestCase):
    def test_same_volume_does_not_overlap(self):
        runs = [_run('a', 'v'), _run('b', 'v'), _run('c')]
        runs[0].status = 'running'
        self.assertEqual(runner.next_run(runs).log, 'c')
        runs[0].status = 'passed'
        self.assertEqual(runner.next_run(runs).log, 'b')

    def test_waiting_run_keeps_its_place(self):
        runs = [_run('a', 'v'), _run('b', 'v', 'w'), _run('c', 'w')]
        runs[0].status = 'running'
        self.assertIsNone(runner.next_run(runs))

    def test_run_that_needs_data(self):
        needing, needed = next(iter(runner.NEEDS.items()))
        runs = [_run(needed, 'v'), _run(needing, 'v')]
        runs[0].status = 'failed'
        with contextlib.redirect_stdout(io.StringIO()):
            runner.skip_dependent(runs)
        self.assertEqual(runs[1].status, 'skipped')


class ExecuteTest(unittest.TestCase):
    def test_limit_and_status(self):
        """Python instead of bexhoma: six short runs, two at a time, one fails."""
        with tempfile.TemporaryDirectory() as folder:
            runs = [_run(f'r{i}') for i in range(4)] + [_run('x', 'v'), _run('y', 'v')]
            code = 'import sys, time; print("has code 12"); time.sleep(0.5); sys.exit({})'
            for run in runs:
                run.args = ['-c', code.format(int(run.log == 'r1'))]
            most = 0
            original, poll = runner.next_run, runner.POLL_SECONDS

            def counted(candidates):
                nonlocal most
                most = max(most, sum(run.status == 'running' for run in candidates) + 1)
                return original(candidates)

            runner.next_run, runner.POLL_SECONDS = counted, 0.02
            try:
                with contextlib.redirect_stdout(io.StringIO()) as out:
                    runner.execute(runs, 2, 0, Path(folder), sys.executable)
            finally:
                runner.next_run, runner.POLL_SECONDS = original, poll
            self.assertEqual([run.status for run in runs], ['passed', 'failed'] + ['passed'] * 4)
            self.assertEqual(most, 2)
            self.assertIn('code 12', out.getvalue())

    def test_passed_log_of_this_version(self):
        with tempfile.TemporaryDirectory() as folder:
            log = Path(folder) / 'a.log'
            self.assertFalse(runner.has_passed(log, '0.15.0'))
            text = 'Experiment uses bexhoma version 0.15.0.\n* TEST passed: x\n'
            log.write_text(text, encoding='utf-8')
            self.assertTrue(runner.has_passed(log, '0.15.0'))
            self.assertFalse(runner.has_passed(log, '0.15.1'))
            log.write_text(text + '* TEST failed: y\n', encoding='utf-8')
            self.assertFalse(runner.has_passed(log, '0.15.0'))


if __name__ == '__main__':
    unittest.main()
