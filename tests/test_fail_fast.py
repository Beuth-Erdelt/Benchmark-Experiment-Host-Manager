"""Tests of the fail-fast mode (``-ff``, #1091): the checks while running and the stop of the experiment.

The checks themselves are tested in test_live_checks; here they run at their
checkpoints of the main loop, against a fake cluster.

Authors: Patrick K. Erdelt
Copyright (C) 2026 Patrick K. Erdelt
SPDX-License-Identifier: AGPL-3.0-or-later
See LICENSE for details.
"""
from __future__ import annotations

import contextlib
import io
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

from bexhoma.benchmarks.ycsb.evaluator import YcsbEvaluator
from bexhoma.cli_args import make_base_parser
from bexhoma.evaluators.base import EvaluatorBase
from bexhoma.experiments.base import ExperimentBase
from bexhoma.experiments.main_loop import MainLoop
from bexhoma.experiments.results import ResultStore

__all__ = []


class _Api:
    """Pods with UIDs and restart counts that a test changes."""

    def __init__(self):
        self.uids = {'sut-pod': 'uid-1', 'worker-0': 'uid-w'}
        self.restarts = {'sut-pod': {'dbms': 0}, 'worker-0': {'dbms': 0}}

    def get_pod_uid(self, pod):
        return self.uids.get(pod, '')

    def get_pod_restart_counts(self, pod):
        return self.restarts.get(pod, {})


def _config(name: str = 'PostgreSQL-1') -> SimpleNamespace:
    job_info = {'name': 'init-job'}
    return SimpleNamespace(
        configuration=name, num_experiment_to_apply_done=0, num_experiment_to_apply=1,
        loading_failed=[], storage_reused=False, loading_inherited=False, loading_deactivated=False,
        loading_expected=[], deployment_infos={'job': {'init': job_info}}, _job_info=job_info,
        status=SimpleNamespace(sut_running=lambda: True), loading_started=True,
        lifecycle=SimpleNamespace(stop_sut=mock.Mock(), generate_port_forward=lambda: 'kubectl port-forward x'))


def _experiment(fail_fast: bool = True, path: str = '') -> ExperimentBase:
    experiment = ExperimentBase.__new__(ExperimentBase)
    experiment.results = ResultStore(experiment)
    experiment.main_loop = MainLoop(experiment)
    experiment.fail_fast = fail_fast
    experiment.path = path
    experiment.code = '1234'
    experiment._runtime_test_results = []
    job_pods = {'loading': ['loader-pod'], 'benchmarker': ['benchmarker-pod']}
    experiment.cluster = SimpleNamespace(appname='bexhoma', api=_Api(), jobs=SimpleNamespace(
        get_job_pods=lambda app, component, code, configuration: job_pods[component]))
    experiment.remove_experiment = mock.Mock()
    experiment.stop_benchmarker = mock.Mock()
    experiment.stop_loading = mock.Mock()
    experiment.keep_sut = False
    experiment.benchmarks = []
    experiment.evaluator = SimpleNamespace(live_checks=lambda job: [])
    config = _config()
    experiment.configurations = [config]
    # SUT pod, a worker and the pod of an init job (not checked: it ends)
    experiment.main_loop._store_finished_job_pod = mock.Mock()
    experiment.main_loop._end_jobs_of_pass = mock.Mock(return_value=(False, False))
    experiment.main_loop._store_sut_logs = mock.Mock()
    experiment.main_loop._sut_pods_with_containers = lambda c: [
        ('sut-pod', {'name': 'sut'}), ('worker-0', {'name': 'worker'}), ('init-pod', c._job_info)]
    return experiment


class OptionTest(unittest.TestCase):
    def test_on_by_default(self):
        self.assertTrue(make_base_parser().parse_args([]).fail_fast)
        self.assertTrue(make_base_parser().parse_args(['-ff']).fail_fast)
        self.assertTrue(make_base_parser().parse_args(['--fail-fast']).fail_fast)
        self.assertFalse(make_base_parser().parse_args(['-nff']).fail_fast)
        self.assertFalse(make_base_parser().parse_args(['--no-fail-fast']).fail_fast)


class DisabledTest(unittest.TestCase):
    def test_nothing_is_checked_without_ff(self):
        experiment = _experiment(fail_fast=False)
        config = experiment.configurations[0]
        config.loading_failed = ['SUT restarted 1 time during loading']
        experiment.cluster.api.restarts['sut-pod'] = {'dbms': 2}
        experiment.results.record_runtime_failure('Something failed')
        fail_fast = experiment.main_loop.fail_fast
        self.assertFalse(fail_fast.after_loading(config))
        self.assertFalse(fail_fast.after_jobs(config))
        self.assertFalse(fail_fast.after_repetition(config))
        self.assertFalse(fail_fast.check_runtime_failures())
        experiment.remove_experiment.assert_not_called()


class LoadingCheckpointTest(unittest.TestCase):
    def test_loading_failure_stops(self):
        experiment = _experiment()
        config = experiment.configurations[0]
        config.loading_failed = ['SUT restarted 1 time during loading']
        self.assertTrue(experiment.main_loop.fail_fast.after_loading(config))
        experiment.remove_experiment.assert_called_once()
        reason = ("Stopped early after loading of PostgreSQL-1 (-ff): Loading completed without failures "
                  "(failed: PostgreSQL-1: SUT restarted 1 time during loading)")
        self.assertEqual(experiment.main_loop.fail_fast.stopped, reason)
        self.assertEqual(experiment._runtime_test_results, [(False, reason)])

    def test_failed_init_script_stops(self):
        with tempfile.TemporaryDirectory() as folder:
            experiment = _experiment(path=folder)
            Path(folder, 'bexhoma-loading-postgresql-1-initschema-tpch-postgres.sql.stderr.log').write_text(
                'ERROR: syntax error at or near "CREAT"', encoding='utf-8')
            Path(folder, 'bexhoma-loading-postgresql-1-initschema-tpch-postgres.sql.stdout.log').write_text(
                '', encoding='utf-8')
            self.assertTrue(experiment.main_loop.fail_fast.after_loading(experiment.configurations[0]))
            self.assertIn("Init scripts without errors (failed: PostgreSQL-1:", experiment.main_loop.fail_fast.stopped)

    def test_clean_load_goes_on_and_is_checked_once(self):
        experiment = _experiment()
        config = experiment.configurations[0]
        fail_fast = experiment.main_loop.fail_fast
        self.assertFalse(fail_fast.after_loading(config))
        config.loading_failed = ['late reason']
        # the load of this repetition was checked already
        self.assertFalse(fail_fast.after_loading(config))
        experiment.remove_experiment.assert_not_called()


class SutCheckpointTest(unittest.TestCase):
    def setUp(self):
        self.experiment = _experiment()
        self.config = self.experiment.configurations[0]
        self.fail_fast = self.experiment.main_loop.fail_fast
        self.assertFalse(self.fail_fast.after_loading(self.config))

    def test_clean_round_goes_on(self):
        self.assertFalse(self.fail_fast.after_jobs(self.config))
        self.assertFalse(self.fail_fast.after_repetition(self.config))
        self.experiment.remove_experiment.assert_not_called()

    def test_restart_after_a_round_stops(self):
        self.experiment.cluster.api.restarts['worker-0'] = {'dbms': 1, 'exporter': 0}
        self.assertTrue(self.fail_fast.after_jobs(self.config))
        self.assertEqual(self.fail_fast.stopped, "Stopped early after a benchmark round of PostgreSQL-1 (-ff): "
                                                 "No SUT container restarts (failed: worker-0: 1)")
        self.experiment.remove_experiment.assert_called_once()

    def test_replaced_pod_stops_at_end_of_repetition(self):
        self.experiment.cluster.api.uids['sut-pod'] = 'uid-2'
        self.assertTrue(self.fail_fast.after_repetition(self.config))
        self.assertEqual(self.fail_fast.stopped,
                         "Stopped early after repetition 1 of PostgreSQL-1 (-ff): "
                         "SUT pods replaced during a repetition: PostgreSQL-1 repetition 1 sut-pod")

    def test_job_pod_is_not_checked(self):
        self.experiment.cluster.api.restarts['init-pod'] = {'init': 3}
        self.experiment.cluster.api.uids['init-pod'] = 'uid-x'
        self.assertFalse(self.fail_fast.after_jobs(self.config))

    def test_stops_once(self):
        self.experiment.cluster.api.restarts['sut-pod'] = {'dbms': 1}
        self.assertTrue(self.fail_fast.after_jobs(self.config))
        self.assertFalse(self.fail_fast.after_repetition(self.config))
        self.experiment.remove_experiment.assert_called_once()


class RuntimeFailuresTest(unittest.TestCase):
    def test_new_runtime_failure_stops_once(self):
        experiment = _experiment()
        fail_fast = experiment.main_loop.fail_fast
        self.assertFalse(fail_fast.check_runtime_failures())
        experiment.results.record_runtime_failure("Benchmarking job x reached Kubernetes' terminal Failed condition")
        self.assertTrue(fail_fast.check_runtime_failures())
        self.assertEqual(fail_fast.stopped, "Stopped early (-ff): "
                                            "Benchmarking job x reached Kubernetes' terminal Failed condition")
        # the failure recorded for the stop itself does not stop again
        self.assertFalse(fail_fast.check_runtime_failures())
        experiment.remove_experiment.assert_called_once()


class MainLoopTest(unittest.TestCase):
    def test_stopped_repetition_does_not_stop_the_sut_again(self):
        experiment = _experiment()
        config = experiment.configurations[0]
        experiment.args = SimpleNamespace(mode='run')
        main_loop = experiment.main_loop
        self.assertFalse(main_loop.fail_fast.after_loading(config))
        experiment.cluster.api.restarts['sut-pod'] = {'dbms': 1}
        main_loop._stop_repetition(config)
        main_loop._store_sut_logs.assert_called_once_with(config)
        config.lifecycle.stop_sut.assert_not_called()
        self.assertEqual(config.num_experiment_to_apply_done, 0)
        experiment.remove_experiment.assert_called_once()


class EvidenceTest(unittest.TestCase):
    def setUp(self):
        self.experiment = _experiment()
        self.config = self.experiment.configurations[0]
        self.main_loop = self.experiment.main_loop

    def test_pods_and_sut_logs_are_stored_before_removal(self):
        calls = []
        self.main_loop._store_finished_job_pod.side_effect = lambda job, pod: calls.append(('pod', pod))
        self.main_loop._store_sut_logs.side_effect = lambda config: calls.append(('sut', config.configuration))
        self.main_loop._end_jobs_of_pass.side_effect = lambda loop_pass: calls.append(('end jobs',))
        self.experiment.remove_experiment.side_effect = lambda: calls.append(('remove',))
        self.assertTrue(self.main_loop.fail_fast.stop(['Something failed']))
        self.assertEqual(calls, [('end jobs',), ('pod', 'loader-pod'), ('pod', 'benchmarker-pod'),
                                 ('sut', 'PostgreSQL-1'), ('remove',)])

    def test_sut_not_running_has_no_logs_to_store(self):
        self.config.status = SimpleNamespace(sut_running=lambda: False)
        self.main_loop.fail_fast.stop(['Something failed'])
        self.main_loop._store_sut_logs.assert_not_called()

    def test_sut_still_starting_has_no_logs_to_store(self):
        # a SUT whose loading has not started has just been created: its containers have no logs yet
        self.config.loading_started = False
        self.main_loop.fail_fast.stop(['Something failed'])
        self.main_loop._store_sut_logs.assert_not_called()

    def test_sut_logs_of_the_repetition_are_not_stored_twice(self):
        self.assertFalse(self.main_loop.fail_fast.after_loading(self.config))
        self.experiment.cluster.api.restarts['sut-pod'] = {'dbms': 1}
        self.main_loop._stop_repetition = MainLoop._stop_repetition.__get__(self.main_loop)
        self.experiment.args = SimpleNamespace(mode='run')
        self.main_loop._stop_repetition(self.config)
        # once by _stop_repetition, not again by the stop
        self.main_loop._store_sut_logs.assert_called_once_with(self.config)

    def test_failed_store_does_not_prevent_removal(self):
        self.main_loop._store_finished_job_pod.side_effect = RuntimeError('pod gone')
        self.main_loop._store_sut_logs.side_effect = RuntimeError('api down')
        self.main_loop._end_jobs_of_pass.side_effect = RuntimeError('api down')
        self.assertTrue(self.main_loop.fail_fast.stop(['Something failed']))
        self.experiment.remove_experiment.assert_called_once()

    def test_keep_sut_removes_only_the_jobs(self):
        self.experiment.keep_sut = True
        self.assertTrue(self.main_loop.fail_fast.stop(['Something failed']))
        self.experiment.remove_experiment.assert_not_called()
        self.experiment.stop_benchmarker.assert_called_once()
        self.experiment.stop_loading.assert_called_once()
        self.config.lifecycle.stop_sut.assert_not_called()


class WorkflowTestSkippedTest(unittest.TestCase):
    def _record(self, experiment):
        experiment._test_results = []
        experiment.test_workflow = lambda actual, planned: False
        experiment._record_workflow_test({}, {})
        return experiment._test_results

    def test_recorded_as_usual_without_stop(self):
        self.assertEqual(self._record(_experiment()), [(False, "Workflow as planned")])

    def test_skipped_when_stopped_early(self):
        experiment = _experiment()
        experiment.main_loop.fail_fast.stop(['Something failed'])
        self.assertEqual(self._record(experiment), [(None, "Workflow as planned (stopped early, -ff)")])

    def test_skipped_in_a_later_summary(self):
        with tempfile.TemporaryDirectory() as folder:
            experiment = _experiment(path=folder)
            experiment.main_loop.fail_fast.stop(['Something failed'])
            # bexhoma summary: a new process, the stop only in the result folder
            later = _experiment(fail_fast=False, path=folder)
            self.assertEqual(later.stopped_early(), "Stopped early (-ff): Something failed")
            self.assertEqual(self._record(later), [(None, "Workflow as planned (stopped early, -ff)")])


class BenchmarkLiveChecksTest(unittest.TestCase):
    """The checks of a benchmark after its job ended (EvaluatorBase.live_checks)."""

    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.addCleanup(self.folder.cleanup)
        self.evaluator = YcsbEvaluator(code='1234', path=self.folder.name, include_loading=False,
                                       include_benchmarking=True, benchmark_run=1, name='ycsb')

    def write(self, name: str) -> None:
        # the evaluator's folder is <path>/<code>
        folder = Path(self.folder.name, '1234')
        folder.mkdir(exist_ok=True)
        (folder / name).write_text('', encoding='utf-8')

    def test_default_has_no_checks(self):
        self.assertEqual(EvaluatorBase.live_checks(None, 'job'), [])

    def test_pod_without_result_frame(self):
        job = 'ycsb-postgresql-1-1-1-1'
        self.write(f'bexhoma-benchmarker-{job}-aaaaa.dbmsbenchmarker.log')
        self.write(f'bexhoma-benchmarker-{job}-aaaaa.dbmsbenchmarker.log.df.parquet')
        self.write(f'bexhoma-benchmarker-{job}-bbbbb.dbmsbenchmarker.log')
        # a sidecar log and another job's log are not looked at
        self.write(f'bexhoma-benchmarker-{job}-ccccc.sidecar.log')
        self.write('bexhoma-benchmarker-ycsb-postgresql-1-1-2-1-ddddd.dbmsbenchmarker.log')
        self.assertEqual(self.evaluator.live_checks(job),
                         [f"Results of all benchmarker pods - missing: {job}-bbbbb"])

    def test_all_pods_with_results(self):
        job = 'ycsb-postgresql-1-1-1-1'
        self.write(f'bexhoma-benchmarker-{job}-aaaaa.dbmsbenchmarker.log')
        self.write(f'bexhoma-benchmarker-{job}-aaaaa.dbmsbenchmarker.log.df.parquet')
        self.assertEqual(self.evaluator.live_checks(job), [])

    def test_failed_benchmark_check_stops_after_jobs(self):
        experiment = _experiment()
        experiment.evaluator = SimpleNamespace(
            live_checks=lambda job: [f"Results of all benchmarker pods - missing: {job}-x"])
        fail_fast = experiment.main_loop.fail_fast
        self.assertTrue(fail_fast.after_jobs(experiment.configurations[0], ['job-1']))
        self.assertEqual(fail_fast.stopped, "Stopped early after a benchmark round of PostgreSQL-1 (-ff): "
                                            "Results of all benchmarker pods - missing: job-1-x")


class RuntimeGapsTest(unittest.TestCase):
    def test_pod_log_not_stored_stops(self):
        experiment = _experiment()
        experiment.cluster.archive = SimpleNamespace(logs_not_stored=['bexhoma-benchmarker-x.dbmsbenchmarker.log'])
        self.assertTrue(experiment.main_loop.fail_fast.check_runtime_failures())
        self.assertEqual(experiment.main_loop.fail_fast.stopped,
                         "Stopped early (-ff): Pod log stored: bexhoma-benchmarker-x.dbmsbenchmarker.log")


class OutcomeTest(unittest.TestCase):
    """After the stop, the summary has one failed test (the stop) and the exit code is 1."""

    def test_stopped_before_first_result(self):
        with tempfile.TemporaryDirectory() as folder:
            experiment = _experiment(path=folder)
            experiment.workload = {'name': 'TPC-H', 'info': ''}
            config = experiment.configurations[0]
            self.assertFalse(experiment.main_loop.fail_fast.after_loading(config))
            experiment.cluster.api.restarts['sut-pod'] = {'dbms': 1}
            self.assertTrue(experiment.main_loop.fail_fast.after_jobs(config, []))
            output = io.StringIO()
            with contextlib.redirect_stdout(output):
                experiment._show_summary_or_abort_note()
                exit_code = experiment.tests_outcome()
            self.assertEqual(exit_code, 1)
            tests = [line for line in output.getvalue().splitlines() if line.startswith('* TEST')]
            self.assertEqual(tests, ["* TEST failed: Stopped early after a benchmark round of PostgreSQL-1 (-ff): "
                                     "No SUT container restarts (failed: sut-pod: 1)"])
            self.assertIn("Tests failed: 1 of 1", output.getvalue())


if __name__ == '__main__':
    unittest.main()
