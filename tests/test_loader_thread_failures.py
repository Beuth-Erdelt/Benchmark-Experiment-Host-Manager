"""
Tests for failures in the loader threads (#1003, step 1 of dev/plan-quality-audit.md section 3).

A loader thread (:func:`~bexhoma.configurations.loading.load_data_asynch`)
reports to the experiment loop only through the labels of the SUT pod. Before,
a label the cluster rejected was lost without a trace, and an exception ended
the thread silently; either way the loop waited for ``<phase>=True`` for good.
Now a rejected label is retried, then reported, and the load ends with a reason.

Authors: Patrick K. Erdelt
Copyright (C) 2026 Patrick K. Erdelt
SPDX-License-Identifier: AGPL-3.0-or-later
See LICENSE for details.
"""
import contextlib
import io
import subprocess
import threading
import types
import unittest
from unittest import mock

from bexhoma.cluster import process
from bexhoma.configurations import loading
from bexhoma.configurations.loading import LoaderThreadFailure, LoadingCoordinator
from bexhoma.experiments.base import ExperimentBase
from bexhoma.experiments.main_loop import MainLoop
from bexhoma.experiments.results import ResultStore


def _process(returncode=0, stdout=b'', stderr=b'', hang=False):
    """A stand-in for a kubectl process."""
    proc = mock.Mock()
    proc.returncode = returncode
    if hang:
        proc.communicate.side_effect = [subprocess.TimeoutExpired('kubectl', 1), (b'', b'')]
    else:
        proc.communicate.return_value = (stdout, stderr)
    return proc


class RunKubectlTest(unittest.TestCase):
    """process.run_kubectl(): the checked kubectl call for code without a Kubernetes object."""

    def run_with(self, *processes, cluster_back=True):
        with mock.patch.object(process.subprocess, 'Popen', side_effect=list(processes)) as popen, \
                mock.patch.object(process, 'kill_process_tree'), \
                mock.patch.object(process, 'wait_for_cluster', return_value=cluster_back) as wait:
            result = process.run_kubectl('get pods', 'ctx')
        return result, popen, wait

    def test_success(self):
        result, popen, _ = self.run_with(_process(stdout=b'pod-1\n'))
        self.assertTrue(result.ok)
        self.assertEqual(result.stdout, 'pod-1\n')
        self.assertEqual(popen.call_args.args[0], 'kubectl --context ctx get pods')

    def test_rejected_command_is_returned_at_once(self):
        """Not a connection problem: no retry, the caller decides."""
        result, popen, wait = self.run_with(
            _process(returncode=1, stderr=b'error: invalid label value: "a b"'))
        self.assertFalse(result.ok)
        self.assertEqual(result.returncode, 1)
        self.assertIn('invalid label value', result.stderr)
        self.assertEqual(popen.call_count, 1)
        wait.assert_not_called()

    def test_unreachable_cluster_is_retried(self):
        result, popen, wait = self.run_with(
            _process(returncode=1, stderr=b'Unable to connect to the server: dial tcp: i/o timeout'),
            _process(stdout=b'ok'))
        self.assertTrue(result.ok)
        self.assertEqual(popen.call_count, 2)
        wait.assert_called_once()

    def test_unreachable_cluster_after_budget(self):
        result, popen, _ = self.run_with(
            _process(returncode=1, stderr=b'Unable to connect to the server'), cluster_back=False)
        self.assertFalse(result.ok)
        self.assertIn('Unable to connect', result.stderr)

    def test_hanging_call_is_ended(self):
        """A call that hangs is killed after the timeout, not waited for forever."""
        result, popen, _ = self.run_with(_process(hang=True), cluster_back=False)
        self.assertFalse(result.ok)
        self.assertIsNone(result.returncode)
        self.assertIn('timed out', result.stderr)


class WriteLoadingLabelsTest(unittest.TestCase):
    """write_loading_labels(): bounded retries, then an exception with kubectl's reason."""

    def test_rejected_labels_raise(self):
        rejected = process.KubectlResult(False, '', 'Error from server (NotFound): pods "sut" not found', 1)
        with mock.patch.object(loading, 'run_kubectl', return_value=rejected) as run, \
                mock.patch.object(loading.time, 'sleep'):
            with self.assertRaises(LoaderThreadFailure) as caught:
                loading.write_loading_labels('pods', 'sut', {'schema': 'True'}, 'ctx')
        self.assertEqual(run.call_count, loading.LABEL_WRITE_ATTEMPTS)
        self.assertIn('labels of pods sut could not be written', str(caught.exception))
        self.assertIn('NotFound', str(caught.exception))

    def test_second_attempt_succeeds(self):
        results = [process.KubectlResult(False, '', 'etcdserver: request timed out', 1),
                   process.KubectlResult(True, '', '', 0)]
        with mock.patch.object(loading, 'run_kubectl', side_effect=results) as run, \
                mock.patch.object(loading.time, 'sleep'):
            loading.write_loading_labels('pvc', 'vol', {'data': 'True'}, 'ctx')
        self.assertEqual(run.call_count, 2)
        self.assertEqual(run.call_args.args[0], 'label pvc vol --overwrite  data=True')


def _task(**kwargs) -> loading.LoadTask:
    """A load without scripts into the pod sut-pod."""
    return loading.LoadTask(
        app='bexhoma', configuration='PostgreSQL-1', pod_sut='sut-pod', scriptfolder='/tmp/', scripts=(),
        load_command='', path='/tmp', context='ctx', service_name='svc', **kwargs)


class LoadDataAsynchFailureTest(unittest.TestCase):
    """load_data_asynch(): failures are reported, not lost with the thread."""

    def run_thread(self, kubectl, stop=None, **kwargs):
        reported = []
        with mock.patch.object(loading, 'run_kubectl', side_effect=kubectl), \
                mock.patch.object(loading.time, 'sleep'):
            loading.load_data_asynch(
                _task(**kwargs), on_failure=lambda reason, fatal: reported.append((reason, fatal)), stop=stop)
        return reported

    def test_rejected_pod_label_is_fatal(self):
        """The final schema=True of the pod is rejected: nothing would ever end the wait."""
        def kubectl(command, context):
            if command.startswith('label pods') and 'schema=True' in command:
                return process.KubectlResult(False, '', 'error: invalid label value', 1)
            return process.KubectlResult(True, '', '', 0)
        reported = self.run_thread(kubectl, volume='')
        self.assertEqual(len(reported), 1)
        reason, fatal = reported[0]
        self.assertTrue(fatal)
        self.assertIn('schema scripts: labels of pods sut-pod could not be written', reason)
        self.assertIn('invalid label value', reason)

    def test_rejected_volume_label_is_not_fatal(self):
        """The pod's labels drive the load; a lost PVC label is a loading failure, the load goes on."""
        commands = []

        def kubectl(command, context):
            commands.append(command)
            if command.startswith('label pvc'):
                return process.KubectlResult(False, '', 'Error from server (Forbidden)', 1)
            return process.KubectlResult(True, '', '', 0)
        reported = self.run_thread(kubectl, volume='vol')
        self.assertEqual([fatal for _, fatal in reported], [False, False])
        self.assertIn('labels of pvc vol could not be written', reported[0][0])
        self.assertTrue(any(c.startswith('label pods') and 'schema=True' in c for c in commands))

    def test_unreadable_tenant_labels_are_fatal(self):
        """A tenant waits for the earlier tenants: unreadable labels end the wait, not crash the thread."""
        def kubectl(command, context):
            if command.startswith('get pod'):
                return process.KubectlResult(True, '', '', 0)
            return process.KubectlResult(True, '', '', 0)
        reported = self.run_thread(kubectl, volume='', num_tenants=2, id_tenant=1)
        self.assertEqual(len(reported), 1)
        self.assertTrue(reported[0][1])
        self.assertIn('labels of pod sut-pod could not be read', reported[0][0])

    def test_unexpected_exception_is_reported(self):
        def kubectl(command, context):
            raise OSError('no kubectl')
        reported = self.run_thread(kubectl, volume='')
        self.assertEqual(len(reported), 1)
        self.assertIn('loader thread ended with OSError: no kubectl', reported[0][0])
        self.assertTrue(reported[0][1])

    def test_stop_ends_the_wait_for_other_tenants(self):
        """After the load was given up, a waiting tenant stops and writes no final labels."""
        commands = []
        stop = threading.Event()
        stop.set()

        def kubectl(command, context):
            commands.append(command)
            return process.KubectlResult(True, '{"num_tenants_ready": "0"}', '', 0)
        reported = self.run_thread(kubectl, volume='', num_tenants=2, id_tenant=1, stop=stop)
        self.assertEqual(reported, [])
        self.assertFalse(any('schema=True' in c for c in commands))

    def test_without_callback_the_failure_is_raised(self):
        rejected = process.KubectlResult(False, '', 'error: invalid label value', 1)
        with mock.patch.object(loading, 'run_kubectl', return_value=rejected), \
                mock.patch.object(loading.time, 'sleep'):
            with self.assertRaises(LoaderThreadFailure):
                loading.load_data_asynch(_task(volume=''))


class CoordinatorTest(unittest.TestCase):
    """LoadingCoordinator: a reported failure ends the load visibly."""

    def coordinator(self, pod_labels=None):
        cluster = types.SimpleNamespace(get_pods_labels=lambda **kwargs: pod_labels or {})
        cfg = types.SimpleNamespace(
            configuration='PostgreSQL-1', loading_failed=[], loading_failed_fatal='',
            loading_started=False, loading_finished=False, loading_active=True, loading_started_at=None,
            experiment=types.SimpleNamespace(cluster=cluster, max_loading_minutes=None))
        return LoadingCoordinator(cfg), cfg

    def test_fatal_failure_aborts_the_experiment(self):
        coordinator, cfg = self.coordinator()
        coordinator.report_thread_failure('schema scripts: labels of pods sut could not be written (x)')
        self.assertTrue(coordinator.stop_threads.is_set())
        with contextlib.redirect_stdout(io.StringIO()) as out:
            coordinator.take_thread_failures()
        self.assertIn('loader thread: schema scripts', out.getvalue())
        self.assertIn('could not be written', cfg.loading_failed_fatal)
        self.assertTrue(cfg.loading_finished)
        e = ExperimentBase.__new__(ExperimentBase)
        e.results = ResultStore(e)
        e.main_loop = MainLoop(e)
        self.assertIn('could not be written', e.main_loop._loading_abort_reason(cfg, None))

    def test_volume_failure_is_a_loading_failure(self):
        coordinator, cfg = self.coordinator()
        coordinator.report_thread_failure('data scripts: labels of pvc vol could not be written (x)', fatal=False)
        self.assertFalse(coordinator.stop_threads.is_set())
        with contextlib.redirect_stdout(io.StringIO()):
            coordinator.take_thread_failures()
        self.assertEqual(cfg.loading_failed_fatal, '')
        self.assertEqual(len(cfg.loading_failed), 1)
        self.assertIn('labels of pvc vol', cfg.loading_failed[0])

    def test_wait_for_schema_ends_on_a_lost_label(self):
        """Before, the wait for schema=True never ended when the Schema thread lost its label."""
        coordinator, cfg = self.coordinator(pod_labels={'sut': {'schema': 'False'}})
        coordinator.report_thread_failure('schema scripts: labels of pods sut could not be written (x)')
        with mock.patch.object(loading.time, 'sleep') as sleep, contextlib.redirect_stdout(io.StringIO()):
            self.assertFalse(coordinator.wait_for_schema(app='a', experiment='1', configuration='c'))
        sleep.assert_not_called()

    def test_fail_loading_fatally_stops_the_threads(self):
        coordinator, cfg = self.coordinator()
        coordinator.fail_loading_fatally('SUT pod replaced')
        self.assertTrue(coordinator.stop_threads.is_set())

    def test_copy_has_its_own_event(self):
        """The resource sweep deep-copies configurations: a copy has no load and no stopped threads."""
        import copy
        coordinator, cfg = self.coordinator()
        coordinator.report_thread_failure('x')
        twin = copy.deepcopy(coordinator)
        self.assertFalse(twin.stop_threads.is_set())
        self.assertEqual(twin.thread_failures, [])
        self.assertIsNot(twin.stop_threads, coordinator.stop_threads)


if __name__ == '__main__':
    unittest.main()
