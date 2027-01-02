"""
Unit tests for building the evaluation cube of DBMSBenchmarker in the dashboard pod (#1145): the reduced evaluation,
and the full one if the pod has a DBMSBenchmarker that does not know the reduced one.

Authors: Patrick K. Erdelt
Copyright (C) 2026 Patrick K. Erdelt
SPDX-License-Identifier: AGPL-3.0-or-later
See LICENSE for details.
"""
from __future__ import annotations

import contextlib
import io
import os
import shutil
import tempfile
import types
import unittest
from unittest import mock

from bexhoma.benchmarks.dbmsbenchmarker.experiment import DbmsBenchmarkerExperiment
from bexhoma.cluster.process import EXEC_LONG_TIMEOUT_SECONDS

CODE = '1234'
#: what argparse of DBMSBenchmarker 0.21.3 writes
UNKNOWN_MODE = ("usage: benchmark.py\nbenchmark.py: error: argument -e/--generate-evaluation: "
                "invalid choice: 'basic' (choose from 'no', 'yes')\n")


class BuildEvaluationCubeTest(unittest.TestCase):

    def setUp(self) -> None:
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.folder = folder.name
        os.mkdir(f'{self.folder}/{CODE}')
        self.commands: list[str] = []
        self.results = mock.Mock()

    def build(self, answers: list[tuple[str, str]]) -> tuple[str, str]:
        """Builds the cube in a pod that answers with these (stdout, stderr); returns what is printed and the log."""
        def execute(command: str, pod: str, container: str, timeout: int) -> tuple[str, str, str]:
            self.assertEqual((pod, container), ('dashboard-1', 'dashboard'))
            self.assertEqual(timeout, EXEC_LONG_TIMEOUT_SECONDS)
            self.commands.append(command)
            stdout, stderr = answers[len(self.commands) - 1]
            return '', stdout, stderr
        experiment = DbmsBenchmarkerExperiment.__new__(DbmsBenchmarkerExperiment)
        experiment.code = CODE
        experiment.results = self.results
        experiment.cluster = types.SimpleNamespace(
            resultfolder=self.folder, logger=mock.Mock(), exec=types.SimpleNamespace(execute_command_in_pod=execute))
        with contextlib.redirect_stdout(io.StringIO()) as printed:
            experiment.build_evaluation_cube('dashboard-1')
        with open(f'{self.folder}/{CODE}/evaluate_results.log', encoding='utf-8') as file:
            return printed.getvalue(), file.read()

    def test_reduced_evaluation(self) -> None:
        printed, log = self.build([('evaluated\n', 'a warning\n')])
        self.assertEqual(self.commands, [f'python benchmark.py read -e basic -scm -r /results/{CODE}'])
        self.assertEqual((printed, log), ('', 'evaluated\na warning\n'))

    def test_full_evaluation_with_an_older_dashboard(self) -> None:
        printed, log = self.build([('', UNKNOWN_MODE), ('report\n', '')])
        self.assertEqual(self.commands, [f'python benchmark.py read -e {mode} -scm -r /results/{CODE}'
                                         for mode in ('basic', 'yes')])
        self.assertIn('restart the dashboard', printed)
        self.assertEqual(log, 'report\n')

    def test_another_error_is_not_repeated(self) -> None:
        printed, log = self.build([('', 'KeyError\n')])
        self.assertEqual(len(self.commands), 1)
        self.assertEqual((printed, log), ('', 'KeyError\n'))

    def test_log_survives_the_download_of_a_reevaluation(self) -> None:
        """The pod has the log of the previous evaluation, and the whole folder is downloaded afterwards (#1235)."""
        pod = f'{self.folder}/pod'
        os.mkdir(pod)
        with open(f'{pod}/evaluate_results.log', 'w', encoding='utf-8') as file:
            file.write('old\n')
        self.results.upload_experiment_file.side_effect = (
            lambda filename: shutil.copy(f'{self.folder}/{CODE}/{filename}', f'{pod}/{filename}'))
        self.build([('new\n', '')])
        shutil.copytree(pod, f'{self.folder}/{CODE}', dirs_exist_ok=True)  # download_experiment_file('')
        with open(f'{self.folder}/{CODE}/evaluate_results.log', encoding='utf-8') as file:
            self.assertEqual(file.read(), 'new\n')


if __name__ == '__main__':
    unittest.main()
