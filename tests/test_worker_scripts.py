"""
Scripts on worker pods: a script that fails or never runs is recorded (#1163).

Authors: Patrick K. Erdelt
Copyright (C) 2026 Patrick K. Erdelt
SPDX-License-Identifier: AGPL-3.0-or-later
See LICENSE for details.
"""
from __future__ import annotations

import contextlib
import io
import tempfile
import types
import unittest
from pathlib import Path
from unittest import mock

from bexhoma.configurations.loading import LoadingCoordinator

__all__ = []

SCRIPT = 'reset-flush.sh'


class WorkerScriptsTest(unittest.TestCase):
    """run_scripts_on_workers() and its two callers."""

    def setUp(self) -> None:
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.path = Path(folder.name)
        (self.path / 'Redis').mkdir()
        (self.path / 'Redis' / SCRIPT).write_text('redis-cli save\n', encoding='utf-8')
        self.pods = ['worker-0', 'worker-1']
        self.upload_fails_on = ''
        self.stderr = ''
        cluster = types.SimpleNamespace(
            exec=types.SimpleNamespace(upload_file=self.upload, execute_command_in_pod=self.execute),
            api=types.SimpleNamespace(get_pods=lambda **kwargs: ['sut-0']),
            label_pod=lambda pod, labels: True)
        experiment = types.SimpleNamespace(cluster=cluster, path=folder.name, experiments_configfolder=folder.name)
        self.cfg = types.SimpleNamespace(
            configuration='Redis-1', path_experiment_docker='Redis', appname='bexhoma', code='1',
            script_target='workers', dockertemplate={'loadData': 'x'}, experiment=experiment, loading_failed=[],
            logger=mock.Mock(), get_worker_pods=lambda only_stateful: self.pods)
        self.loader = LoadingCoordinator(self.cfg)

    def upload(self, pod, **kwargs) -> None:
        if pod == self.upload_fails_on:
            raise RuntimeError('kubectl cp failed')

    def execute(self, command, pod, **kwargs) -> tuple:
        return ('', 'OK', self.stderr) if command.startswith('sh ') else ('', '', '')

    def reset(self) -> str:
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            self.loader.exec_reset_script('reset_1_1_1', [SCRIPT])
        return out.getvalue()

    def test_all_fine(self) -> None:
        self.assertNotIn('FAILED', self.reset())
        self.assertEqual(self.loader.last_reset_failed, [])
        logs = sorted(path.name for path in self.path.glob('*.log'))
        self.assertEqual(logs, [f'bexhoma-reset_1_1_1-redis-1-reset-flush-worker-{i}.sh.stdout.log' for i in (0, 1)])

    def test_failed_upload_on_one_worker(self) -> None:
        self.upload_fails_on = 'worker-1'
        self.assertIn('kubectl cp failed', self.reset())
        self.assertEqual(self.loader.last_reset_failed, [f'{SCRIPT} (worker-1)'])

    def test_failed_script(self) -> None:
        self.stderr = 'command terminated with exit code 1\n'
        self.reset()
        self.assertEqual(self.loader.last_reset_failed, [f'{SCRIPT} (worker-0)', f'{SCRIPT} (worker-1)'])

    def test_no_worker_pods(self) -> None:
        self.pods = []
        self.assertIn('FAILED', self.reset())
        self.assertEqual(self.loader.last_reset_failed, [f'{SCRIPT} (no worker pods)'])

    def test_a_failure_during_loading_fails_the_load(self) -> None:
        class Stop(Exception):
            """Ends load_data() after the worker scripts."""
        self.upload_fails_on = 'worker-0'
        with (mock.patch.object(LoadingCoordinator, 'prepare_init_dbms', side_effect=Stop),
              contextlib.redirect_stdout(io.StringIO()), self.assertRaises(Stop)):
            self.loader.load_data([SCRIPT], script_type='index')
        self.assertEqual(self.cfg.loading_failed, [f'index script {SCRIPT} (worker-0)'])


if __name__ == '__main__':
    unittest.main()
