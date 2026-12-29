"""
Tests for the limits of kubectl calls and of commands in pods (#1162).

Authors: Patrick K. Erdelt
Copyright (C) 2026 Patrick K. Erdelt
SPDX-License-Identifier: AGPL-3.0-or-later
See LICENSE for details.
"""
import contextlib
import io
import logging
import subprocess
import sys
import time
import unittest
from unittest import mock

from bexhoma.cluster import exec as exec_module
from bexhoma.cluster import process
from bexhoma.configurations import loading
from bexhoma.configurations.loading import script_failed

from .test_cluster_outage import _bare_cluster

_UNAUTHORIZED = b'error: You must be logged in to the server (Unauthorized)\n'


def _ended(returncode: int = 0, stdout: bytes = b'', stderr: bytes = b'') -> subprocess.CompletedProcess:
    return subprocess.CompletedProcess('kubectl', returncode, stdout, stderr)


class RunProcessTest(unittest.TestCase):
    """run_process(): a real child of the shell ends with the timeout."""

    def test_timeout_ends_the_child_of_the_shell(self) -> None:
        # '&& exit 0' keeps the shell, so the sleeping process is its child on every system
        command = f'"{sys.executable}" -c "import time; time.sleep(60)" && exit 0'
        started = time.monotonic()
        with self.assertRaises(subprocess.TimeoutExpired):
            process.run_process(command, timeout=2)
        self.assertLess(time.monotonic() - started, 30)

    def test_result(self) -> None:
        result = process.run_process(f'"{sys.executable}" -c "print(42)"', timeout=60)
        self.assertEqual((result.returncode, result.stdout.strip()), (0, b'42'))

    def test_check(self) -> None:
        with self.assertRaises(subprocess.CalledProcessError) as caught:
            process.run_process(f'"{sys.executable}" -c "raise SystemExit(3)"', timeout=60, check=True)
        self.assertEqual(caught.exception.returncode, 3)


class LimitsTest(unittest.TestCase):

    def call(self, method, *args, outcomes, **kwargs):
        """The call on a cluster whose kubectl gives the outcomes in turn, the last one forever."""
        cluster = _bare_cluster()
        cluster.cluster_access = mock.Mock()
        cluster.wait = mock.Mock()
        cluster._report_api_error = mock.Mock()
        remaining = list(outcomes)

        def run(command, timeout=None, check=False):
            outcome = remaining.pop(0) if len(remaining) > 1 else remaining[0]
            if isinstance(outcome, BaseException):
                raise outcome
            return outcome
        with mock.patch.object(exec_module, 'run_process', side_effect=run) as runs, \
                mock.patch.object(process.time, 'sleep'), contextlib.redirect_stdout(io.StringIO()):
            result = getattr(cluster.exec, method)(*args, **kwargs)
        return cluster, result, runs

    def test_hanging_kubectl_is_repeated_once(self) -> None:
        """The outage budget (300 s) is over after a timeout (600 s): the retry needs a new one."""
        hang = subprocess.TimeoutExpired('kubectl', 600)
        clock = iter(range(0, 1_000_000, 200))
        with mock.patch.object(process.time, 'monotonic', side_effect=lambda: next(clock)):
            _, result, runs = self.call('kubectl_result', 'get pods', outcomes=[hang, _ended(stdout=b'pod-1')])
        self.assertEqual((result.ok, result.stdout), (True, 'pod-1'))
        _, result, runs = self.call('kubectl_result', 'get pods', outcomes=[hang])
        self.assertFalse(result.ok)
        self.assertEqual(runs.call_count, 1 + process.CALL_TIMEOUT_RETRIES)

    def test_rejected_token_is_renewed_a_fixed_number_of_times(self) -> None:
        for method, args in (('kubectl_result', ('get pods',)), ('execute_command_in_pod', ('ls', 'pod-1'))):
            with self.subTest(method=method):
                cluster, _, runs = self.call(method, *args, outcomes=[_ended(1, stderr=_UNAUTHORIZED)])
                self.assertEqual(cluster.cluster_access.call_count, process.CALL_TOKEN_RENEWALS)
                self.assertEqual(runs.call_count, 1 + process.CALL_TOKEN_RENEWALS)

    def test_command_in_pod_works_with_the_new_token(self) -> None:
        cluster, result, _ = self.call('execute_command_in_pod', 'ls', 'pod-1', retry_interrupted=False,
                                       outcomes=[_ended(1, stderr=_UNAUTHORIZED), _ended(stdout=b'file')])
        self.assertEqual(result, ('', 'file', ''))
        cluster.cluster_access.assert_called_once()

    def test_output_of_the_command_is_no_rejected_token(self) -> None:
        answer = _ended(1, stdout=b'error: Unauthorized', stderr=b'psql: Unauthorized user')
        cluster, _, runs = self.call('execute_command_in_pod', 'ls', 'pod-1', outcomes=[answer])
        cluster.cluster_access.assert_not_called()
        self.assertEqual(runs.call_count, 1)

    def test_command_in_pod_has_a_limit(self) -> None:
        hang = subprocess.TimeoutExpired('kubectl', 1)
        _, result, runs = self.call('execute_command_in_pod', 'ls', 'pod-1', outcomes=[hang])
        self.assertEqual(result[1], '')
        self.assertIn('timed out after 600s', result[2])
        self.assertEqual(runs.call_args.kwargs['timeout'], process.CLUSTER_KUBECTL_TIMEOUT_SECONDS)
        self.assertEqual(runs.call_count, 2)

    def test_hanging_script_is_a_failed_script_and_not_repeated(self) -> None:
        hang = subprocess.TimeoutExpired('kubectl', 1)
        for kwargs in ({'retry_interrupted': False}, {'timeout': process.EXEC_LONG_TIMEOUT_SECONDS}):
            with self.subTest(**kwargs):
                _, result, runs = self.call('execute_command_in_pod', 'sh -e x.sh', 'pod-1', report_exit=True,
                                            outcomes=[hang], **kwargs)
                self.assertTrue(script_failed(result[1], result[2]))
                self.assertEqual(runs.call_count, 1)

    def test_other_encodings_are_read(self) -> None:
        latin1 = 'Größe'.encode('latin1')
        _, result, _ = self.call('execute_command_in_pod', 'ls', 'pod-1', outcomes=[_ended(stdout=latin1, stderr=latin1)])
        self.assertEqual(result, ('', 'Gr\ufffd\ufffde', 'Gr\ufffd\ufffde'))

    def test_other_encodings_do_not_fail_the_load(self) -> None:
        popen = mock.Mock(returncode=0)
        popen.communicate.return_value = (b'BEXHOMA_SCRIPT_END:ok\n', 'NOTICE: Größe'.encode('latin1'))
        with mock.patch.object(loading.subprocess, 'Popen', return_value=popen):
            _, stdout, stderr = loading._execute_in_sut('sh -e x.sh', 'sut', 'ctx', logging.getLogger('test'))
        self.assertFalse(script_failed(stdout, stderr))
        self.assertIn('NOTICE', stderr)


if __name__ == '__main__':
    unittest.main()
