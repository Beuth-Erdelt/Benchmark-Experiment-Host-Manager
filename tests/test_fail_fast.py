"""Tests of the fail-fast mode (``-ff``, #1091): the checks while running and the stop of the experiment.

The checks themselves are tested in test_live_checks; here they run at their
checkpoints of the main loop, against a fake cluster.

Authors: Patrick K. Erdelt
Copyright (C) 2026 Patrick K. Erdelt
SPDX-License-Identifier: AGPL-3.0-or-later
See LICENSE for details.
"""
from __future__ import annotations

import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

from bexhoma.cli_args import make_base_parser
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
        loading_expected=[], deployment_infos={'job': {'init': job_info}}, _job_info=job_info)


def _experiment(fail_fast: bool = True, path: str = '') -> ExperimentBase:
    experiment = ExperimentBase.__new__(ExperimentBase)
    experiment.results = ResultStore(experiment)
    experiment.main_loop = MainLoop(experiment)
    experiment.fail_fast = fail_fast
    experiment.path = path
    experiment.code = '1234'
    experiment._runtime_test_results = []
    experiment.cluster = SimpleNamespace(appname='bexhoma', api=_Api())
    experiment.remove_experiment = mock.Mock()
    config = _config()
    experiment.configurations = [config]
    # SUT pod, a worker and the pod of an init job (not checked: it ends)
    experiment.main_loop._sut_pods_with_containers = lambda c: [
        ('sut-pod', {'name': 'sut'}), ('worker-0', {'name': 'worker'}), ('init-pod', c._job_info)]
    return experiment


class OptionTest(unittest.TestCase):
    def test_off_by_default(self):
        self.assertFalse(make_base_parser().parse_args([]).fail_fast)
        self.assertTrue(make_base_parser().parse_args(['-ff']).fail_fast)
        self.assertTrue(make_base_parser().parse_args(['--fail-fast']).fail_fast)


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
        self.assertEqual(self.fail_fast.stopped, "Stopped early after repetition 1 of PostgreSQL-1 (-ff): "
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
        config.lifecycle = SimpleNamespace(stop_sut=mock.Mock())
        experiment.args = SimpleNamespace(mode='run')
        main_loop = experiment.main_loop
        main_loop._store_sut_logs = mock.Mock()
        self.assertFalse(main_loop.fail_fast.after_loading(config))
        experiment.cluster.api.restarts['sut-pod'] = {'dbms': 1}
        main_loop._stop_repetition(config)
        main_loop._store_sut_logs.assert_called_once_with(config)
        config.lifecycle.stop_sut.assert_not_called()
        self.assertEqual(config.num_experiment_to_apply_done, 0)
        experiment.remove_experiment.assert_called_once()


if __name__ == '__main__':
    unittest.main()
