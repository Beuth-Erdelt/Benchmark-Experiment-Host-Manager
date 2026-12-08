"""exec through the Python client with kubectl as fallback, and uploads into pods (:mod:`bexhoma.cluster.exec`).

Moved from test_fewer_calls.py (#1059).

Authors: Patrick K. Erdelt
Copyright (C) 2026 Patrick K. Erdelt
SPDX-License-Identifier: AGPL-3.0-or-later
See LICENSE for details.
"""
from __future__ import annotations

import os
import tempfile
import threading
import unittest
from unittest import mock

from kubernetes.client.rest import ApiException

from bexhoma import clusters
from bexhoma.cluster import exec as exec_module
from bexhoma.parallel_steps import run_steps
from tests.stubs import bare_cluster

__all__ = []


class _FakeStream:
    """A finished ``WSClient`` with the given output."""

    def __init__(self, stdout='', stderr='', still_open=False):
        self.stdout, self.stderr, self.still_open = stdout, stderr, still_open
        self.closed = False

    def run_forever(self, timeout=None):
        pass

    def is_open(self):
        return self.still_open

    def read_stdout(self):
        return self.stdout

    def read_stderr(self):
        return self.stderr

    def close(self):
        self.closed = True



class ExecApiTest(unittest.TestCase):
    """M7: exec through the Python client, with kubectl as fallback."""

    def setUp(self) -> None:
        self.cluster = bare_cluster()
        self.cluster.v1exec = mock.Mock()
        self.cluster.exec.execute_command_in_pod = mock.Mock(return_value=('', 'from kubectl', ''))

    def test_runs_the_command_without_a_local_shell(self) -> None:
        stream = _FakeStream(stdout='9\t/etc\n', stderr='warning\n')
        with mock.patch.object(exec_module, 'kubernetes_stream', return_value=stream) as run:
            result = self.cluster.exec.execute_command_in_pod_api("du -Ls /etc | awk '{print $1}'", pod='p', container='dbms')
        self.assertEqual(result, ('', '9\t/etc\n', 'warning\n'))
        self.assertEqual(run.call_args.kwargs['command'], ['sh', '-c', "du -Ls /etc | awk '{print $1}'"])
        self.assertEqual(run.call_args.kwargs['container'], 'dbms')
        self.assertTrue(stream.closed)
        self.cluster.exec.execute_command_in_pod.assert_not_called()

    def test_falls_back_to_kubectl_on_any_failure(self) -> None:
        failures = [ApiException(status=0, reason='Handshake status 404 Not Found'),
                    ConnectionResetError('reset'), _FakeStream(still_open=True)]
        for failure in failures:
            side_effect = failure if isinstance(failure, Exception) else None
            with mock.patch.object(exec_module, 'kubernetes_stream', side_effect=side_effect,
                                   return_value=failure):
                self.assertEqual(self.cluster.exec.execute_command_in_pod_api('uname -r', pod='p'),
                                 ('', 'from kubectl', ''))
        self.assertEqual(self.cluster.exec.execute_command_in_pod.call_count, 3)

    def test_renews_a_rejected_token_once(self) -> None:
        self.cluster.cluster_access = mock.Mock()
        rejected = ApiException(status=0, reason='Handshake status 401 Unauthorized')
        with mock.patch.object(exec_module, 'kubernetes_stream',
                               side_effect=[rejected, _FakeStream(stdout='ok')]), \
                mock.patch('builtins.print'):
            self.assertEqual(self.cluster.exec.execute_command_in_pod_api('uname -r', pod='p'), ('', 'ok', ''))
        self.cluster.cluster_access.assert_called_once_with()

    def test_without_client_kubectl_runs_it(self) -> None:
        self.cluster.v1exec = None
        self.assertEqual(self.cluster.exec.execute_command_in_pod_api('uname -r', pod='p'), ('', 'from kubectl', ''))

    def test_execs_at_the_same_time_use_different_clients(self) -> None:
        self.cluster._new_api_client = mock.Mock()
        barrier = threading.Barrier(3, timeout=5)
        used = []

        def stream(method, *args, **kwargs):
            used.append(method)     # connect_get_namespaced_pod_exec of the client in use
            barrier.wait()          # all three execs are open at the same time
            return _FakeStream(stdout='ok')
        with mock.patch.object(exec_module, 'kubernetes_stream', side_effect=stream), \
                mock.patch.object(clusters.kubernetes_client, 'CoreV1Api', side_effect=lambda api_client: mock.Mock()):
            results = run_steps([lambda: self.cluster.exec.execute_command_in_pod_api('uname -r', pod='p')] * 3, max_workers=3)
            self.assertEqual(results, [('', 'ok', '')] * 3)
            self.assertEqual(len({id(method) for method in used}), 3)
            self.assertIn(self.cluster.v1exec.connect_get_namespaced_pod_exec, used)
            # given back and reused: no further clients for later execs
            used.clear()
            barrier.reset()
            run_steps([lambda: self.cluster.exec.execute_command_in_pod_api('uname -r', pod='p')] * 3, max_workers=3)
        self.assertEqual(self.cluster._new_api_client.call_count, 2)

    def test_renewed_access_drops_the_old_clients(self) -> None:
        old = self.cluster.exec._take_exec_client()
        self.cluster.v1exec = mock.Mock()       # what cluster_access() does
        self.cluster.exec._return_exec_client(old)
        self.assertIs(self.cluster.exec._take_exec_client(), self.cluster.v1exec)
        self.cluster._new_api_client = mock.Mock()
        with mock.patch.object(clusters.kubernetes_client, 'CoreV1Api', return_value='new client'):
            self.assertEqual(self.cluster.exec._take_exec_client(), 'new client')



class UploadTest(unittest.TestCase):
    """M1: fewer calls per upload, same atomic rename and check."""

    def setUp(self) -> None:
        self.cluster = bare_cluster()
        self.execs = []
        self.exec_stdout = 'UPLOAD_OK'

        def execute(command='', pod='', container=''):
            self.execs.append(command)
            return '', self.exec_stdout if 'UPLOAD_OK' in command else '', ''

        self.cluster.exec.execute_command_in_pod = execute
        self.cluster.exec.kubectl = mock.Mock(return_value='')
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.files = []
        for name in ('queries.config', 'c.config', 'protocol.json'):
            path = os.path.join(self.tmp.name, name)
            with open(path, 'w') as f:
                f.write(name)
            self.files.append(path)

    def test_single_file_creates_the_directory_once_and_checks_the_rename(self) -> None:
        self.cluster.exec.upload_file('/results/42/a', self.files[0], pod='dash')
        self.cluster.exec.upload_file('/results/42/b', self.files[1], pod='dash')
        self.assertEqual(self.execs, [
            "mkdir -p '/results/42'",
            "mv '/results/42/a.uploadtmp' '/results/42/a' && test -s '/results/42/a' && echo UPLOAD_OK",
            "mv '/results/42/b.uploadtmp' '/results/42/b' && test -s '/results/42/b' && echo UPLOAD_OK",
        ])

    def test_single_file_retry_creates_the_directory_again(self) -> None:
        self.exec_stdout = ''
        with mock.patch('builtins.print'), self.assertRaises(RuntimeError):
            self.cluster.exec.upload_file('/results/42/a', self.files[0], pod='dash', max_retries=2)
        self.assertEqual(sum(command.startswith('mkdir') for command in self.execs), 2)

    def test_several_files_in_one_copy_and_one_exec(self) -> None:
        self.cluster.exec.upload_files(self.files, '/results/42', pod='dash')
        self.assertEqual(self.cluster.exec.kubectl.call_count, 1)
        copy = self.cluster.exec.kubectl.call_args.args[0]
        self.assertIn(':/results/42/.upload-', copy)
        self.assertEqual(len(self.execs), 2)       # mkdir, then rename + check
        command = self.execs[1]
        staging = command.split("'")[1].rsplit('/', 1)[0]
        for name in ('queries.config', 'c.config', 'protocol.json'):
            self.assertIn(f"mv '{staging}/{name}' '/results/42/{name}'", command)
            self.assertIn(f"test -s '/results/42/{name}'", command)
        self.assertTrue(command.endswith("&& echo UPLOAD_OK"))
        self.assertIn(f"rmdir '{staging}'", command)

    def test_several_files_failed_attempt_is_cleaned_up_and_repeated(self) -> None:
        self.exec_stdout = ''
        with mock.patch('builtins.print'), self.assertRaises(RuntimeError):
            self.cluster.exec.upload_files(self.files, '/results/42', pod='dash', max_retries=2)
        self.assertEqual(self.cluster.exec.kubectl.call_count, 2)
        self.assertEqual(sum(command.startswith("rm -rf '/results/42/.upload-") for command in self.execs), 2)

    def test_missing_local_file_raises_like_upload_file(self) -> None:
        with self.assertRaises(RuntimeError):
            self.cluster.exec.upload_files([self.files[0], os.path.join(self.tmp.name, 'missing')], '/results/42', pod='dash')


if __name__ == '__main__':
    unittest.main()
