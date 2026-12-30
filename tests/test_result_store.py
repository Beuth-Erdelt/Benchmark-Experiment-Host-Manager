"""
ResultStore (#1052): result files of an experiment, local and in the dashboard pod.

Authors: Patrick K. Erdelt
Copyright (C) 2026 Patrick K. Erdelt
SPDX-License-Identifier: AGPL-3.0-or-later
See LICENSE for details.
"""
import contextlib
import io
import json
import os
import tempfile
import types
import unittest
from unittest import mock

from bexhoma.cluster.process import EXEC_LONG_TIMEOUT_SECONDS
from bexhoma.experiments.results import ResultStore


def _experiment(folder: str) -> types.SimpleNamespace:
    """An experiment with a result folder and a cluster whose dashboard pod is ``dashboard-0``."""
    cluster = mock.Mock()
    cluster.api.get_pods.return_value = ['dashboard-0']
    cluster.exec.upload_file.return_value = 'uploaded'
    cluster.exec.upload_files.return_value = 'uploaded all'
    cluster.exec.download_file.return_value = 'downloaded'
    cluster.exec.download_folder.return_value = 'downloaded all'
    return types.SimpleNamespace(path=folder, code='42', cluster=cluster, wait=mock.Mock(),
                                 _runtime_test_results=[])


class ResultStoreTest(unittest.TestCase):

    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.addCleanup(self.folder.cleanup)
        self.experiment = _experiment(self.folder.name)
        self.store = ResultStore(self.experiment)
        self.cluster = self.experiment.cluster

    def test_paths(self):
        self.assertEqual(self.store.result_filename_remote('a.config'), '/results/a.config')
        self.assertEqual(self.store.result_filename_remote('a.config', posix=False), str(os.path.join(os.sep, 'results', 'a.config')))
        self.assertTrue(self.store.result_filename('a.config').endswith('/a.config'))
        self.assertEqual(os.path.normpath(self.store.result_filename_local('a.config')),
                         os.path.normpath(os.path.join(self.folder.name, 'a.config')))

    def test_a_changed_result_folder_applies(self):
        self.experiment.path = os.path.join(self.folder.name, 'other')
        self.assertIn('other', self.store.result_filename_local('a.config'))

    def test_has_result_files(self):
        self.assertFalse(self.store.has_result_files())
        for name in ('queries.config', 'connections.config'):
            with open(os.path.join(self.folder.name, name), 'w') as file:
                file.write('[]')
        self.assertTrue(self.store.has_result_files())

    def test_upload_one_file(self):
        self.assertEqual(self.store.upload_experiment_file('a.config'), 'uploaded')
        self.cluster.exec.upload_file.assert_called_once_with(
            filename_local=self.folder.name + '/a.config', filename_remote='/results/42/a.config', pod='dashboard-0')
        self.store.upload_experiment_file('')
        self.assertEqual(self.cluster.exec.upload_file.call_args.kwargs['filename_local'], self.folder.name + '/.')
        # the dashboard pod is looked up once
        self.cluster.api.get_pods.assert_called_once_with(component='dashboard')

    def test_upload_several_files(self):
        self.assertEqual(self.store.upload_experiment_files([]), '')
        self.assertEqual(self.store.upload_experiment_files(['a', 'b', 'a']), 'uploaded all')
        self.cluster.exec.upload_files.assert_called_once_with(
            filenames_local=[self.folder.name + '/a', self.folder.name + '/b'], dir_remote='/results/42', pod='dashboard-0')
        self.assertEqual(self.store.upload_experiment_files(['a', 'a']), 'uploaded')

    def test_download(self):
        self.assertEqual(self.store.download_experiment_file('a.config'), 'downloaded')
        self.cluster.exec.download_file.assert_called_once_with(
            filename_local=self.folder.name + '/a.config', filename_remote='/results/42/a.config', pod='dashboard-0')
        self.assertEqual(self.store.download_experiment_file(''), 'downloaded all')
        self.cluster.exec.download_folder.assert_called_once_with(
            folder_remote='/results/42', folder_local=self.folder.name, pod='dashboard-0')

    def test_without_dashboard_pod_nothing_is_moved(self):
        self.cluster.api.get_pods.return_value = []
        self.assertEqual(self.store.upload_experiment_file('a'), '')
        self.assertEqual(self.store.upload_experiment_files(['a', 'b']), '')
        self.assertEqual(self.store.download_experiment_file('a'), '')
        self.cluster.exec.upload_file.assert_not_called()
        self.cluster.exec.upload_files.assert_not_called()
        self.cluster.exec.download_file.assert_not_called()

    def test_ordered_upload_and_lock(self):
        with self.store.result_files_lock(), self.store.result_files_lock():
            pass  # reentrant
        self.store.upload_result_files(['connections.config', 'a.config'])
        self.store.upload_result_files(['connections.config'])
        self.assertEqual(self.cluster.exec.upload_files.call_count, 1)
        self.assertEqual(self.cluster.exec.upload_file.call_count, 1)

    def test_copy_metrics_script_is_written_and_uploaded_once(self):
        self.assertEqual(self.store.ensure_copy_metrics_script(), 'bexhoma-copy-metrics.sh')
        self.store.ensure_copy_metrics_script()
        with open(os.path.join(self.folder.name, 'bexhoma-copy-metrics.sh'), newline='') as file:
            self.assertEqual(file.read(), ResultStore.COPY_METRICS_SCRIPT)
        self.cluster.exec.upload_file.assert_called_once()

    def test_zip_waits_for_the_dashboard(self):
        self.cluster.components.get_dashboard_pod_name.return_value = 'dashboard-0'
        self.cluster.api.get_pod_status.side_effect = ['Pending', 'Running']
        with contextlib.redirect_stdout(io.StringIO()):
            self.store.zip()
        self.experiment.wait.assert_called_once_with(10)
        self.cluster.exec.execute_command_in_pod.assert_called_once_with(
            command='cd /results;zip -r 42.zip 42', pod='dashboard-0', container='dashboard',
            timeout=EXEC_LONG_TIMEOUT_SECONDS)

    def test_zip_without_dashboard(self):
        self.cluster.components.get_dashboard_pod_name.return_value = ''
        self.store.zip()
        self.cluster.exec.execute_command_in_pod.assert_not_called()

    def test_runtime_failures_are_kept_once_in_memory_and_file(self):
        self.store.record_runtime_failure('x')
        self.store.record_runtime_failure('x')
        self.assertEqual(self.experiment._runtime_test_results, [(False, 'x')])
        with open(os.path.join(self.folder.name, ResultStore.RUNTIME_FAILURES_FILE), encoding='utf-8') as file:
            self.assertEqual(json.load(file), ['x'])
        later = ResultStore(_experiment(self.folder.name))
        self.assertEqual(later.runtime_test_results(), [(False, 'x')])

    def test_unreadable_or_unwritable_failures_file(self):
        filename = os.path.join(self.folder.name, ResultStore.RUNTIME_FAILURES_FILE)
        with open(filename, 'w', encoding='utf-8') as file:
            file.write('{not json')
        self.assertEqual(ResultStore._read_runtime_failures(filename), [])
        with open(filename, 'w', encoding='utf-8') as file:
            file.write('{"a": 1}')
        self.assertEqual(ResultStore._read_runtime_failures(filename), [])
        with mock.patch('bexhoma.experiments.results.os.replace', side_effect=OSError('read-only')), \
                contextlib.redirect_stdout(io.StringIO()) as printed:
            self.store.record_runtime_failure('y')
        self.assertIn('runtime failure not stored', printed.getvalue())
        self.assertEqual(self.experiment._runtime_test_results, [(False, 'y')])

    def test_runtime_gaps_of_the_cluster(self):
        self.cluster.archive.logs_not_stored = ['b.log', 'a.log', 'a.log']
        self.cluster.calls_failed = ['delete pvc x']
        self.store.record_runtime_gaps()
        self.assertEqual(self.experiment._runtime_test_results, [
            (False, 'Pod log stored: a.log'), (False, 'Pod log stored: b.log'), (False, 'Cluster call: delete pvc x')])


if __name__ == '__main__':
    unittest.main()
