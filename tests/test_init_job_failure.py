"""
Tests for a failed init job of a clustered DBMS (#1258).

The init job (``component: init``) forms the cluster. When it fails for good, the
experiment ends with the reason as a failed test, and the description of the job
and the logs of its pods are stored before they are removed.

Authors: Patrick K. Erdelt
Copyright (C) 2026 Patrick K. Erdelt
SPDX-License-Identifier: AGPL-3.0-or-later
See LICENSE for details.
"""
import glob
import os
import unittest
from datetime import datetime
from types import SimpleNamespace
from unittest import mock

import yaml

from bexhoma.configurations.lifecycle import LifecycleManager
from bexhoma.experiments.base import ExperimentBase
from bexhoma.experiments.main_loop import MainLoop
from bexhoma.experiments.results import ResultStore

NOW = datetime(2027, 1, 2, 12, 0, 0)
K8S_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'k8s')


def make_cluster(failed=False, succeeded=False, pods=None):
    """A cluster with one init job; ``pods`` maps its pods to their phase."""
    pods = pods or {}
    cluster = mock.Mock()
    cluster.appname = 'bexhoma'
    cluster.jobs.get_jobs.side_effect = lambda *args, component='loading', **kwargs: (
        ['init-job'] if component == 'init' else [])
    cluster.jobs.get_job_failed.return_value = failed
    cluster.jobs.get_job_status.return_value = succeeded or 0
    cluster.jobs.get_job_pods.side_effect = lambda *args, component='loading', **kwargs: (
        list(pods) if component == 'init' else [])
    cluster.api.get_pods.return_value = []
    cluster.api.get_pod_status.side_effect = pods.get
    return cluster


def make_config(cluster, jobs=('init',), started=False, finished=False):
    return SimpleNamespace(
        appname='bexhoma', code='42', configuration='RedisCluster-1', loading_failed_fatal='',
        loading_started=started, loading_finished=finished, loading_started_at=None,
        num_experiment_to_apply_done=0, deployment_infos={'job': {job: {'name': 'init-job'} for job in jobs}},
        experiment=SimpleNamespace(cluster=cluster))


def make_loop(cluster):
    experiment = ExperimentBase.__new__(ExperimentBase)
    experiment.code = '42'
    experiment.cluster = cluster
    experiment.results = ResultStore(experiment)
    experiment.main_loop = MainLoop(experiment)
    experiment.max_loading_minutes = None
    experiment.max_loading_idle_minutes = 0
    experiment._runtime_test_results = []
    return experiment.main_loop


class AbortTest(unittest.TestCase):
    """Only a job that failed for good ends the experiment."""

    def test_failed_in_every_phase(self):
        cluster = make_cluster(failed=True)
        for started, finished in ((False, False), (True, False), (True, True)):
            with self.subTest(started=started, finished=finished):
                reason = make_loop(cluster)._loading_abort_reason(make_config(cluster, ('init',), started, finished), NOW)
                self.assertIn('Init job init-job of RedisCluster-1', reason)

    def test_experiment_is_removed_with_a_failed_test(self):
        cluster = make_cluster(failed=True)
        loop = make_loop(cluster)
        with mock.patch.object(ExperimentBase, 'remove_experiment') as remove:
            self.assertTrue(loop._abort_loading_if_needed(make_config(cluster), NOW))
        remove.assert_called_once_with()
        (passed, text), = loop._experiment._runtime_test_results
        self.assertFalse(passed)
        self.assertIn('the cluster was not formed', text)

    def test_retrying_or_succeeded_job_goes_on(self):
        for succeeded in (False, True):
            with self.subTest(succeeded=succeeded):
                cluster = make_cluster(succeeded=succeeded)
                self.assertIsNone(make_loop(cluster)._loading_abort_reason(make_config(cluster), NOW))

    def test_dbms_without_init_job_asks_nothing(self):
        cluster = make_cluster(failed=True)
        self.assertIsNone(make_loop(cluster)._loading_abort_reason(make_config(cluster, jobs=()), NOW))
        cluster.jobs.get_jobs.assert_not_called()


class DiagnosticsTest(unittest.TestCase):
    """What explains the failure is stored before the objects are removed."""

    def stored(self, cluster, jobs=('init',)):
        LifecycleManager(make_config(cluster, jobs)).stop_loading()
        archive = cluster.archive
        return ([call.args[0] for call in archive.store_job_description.call_args_list],
                [call.kwargs['pod_name'] for call in archive.store_pod_log.call_args_list],
                [call.kwargs['pod_name'] for call in archive.store_pod_description.call_args_list])

    def test_failed_job(self):
        cluster = make_cluster(failed=True, pods={'init-a': 'Failed', 'init-b': 'Failed'})
        self.assertEqual(self.stored(cluster), (['init-job'], ['init-a', 'init-b'], ['init-a', 'init-b']))

    def test_pending_pod_has_no_log(self):
        cluster = make_cluster(pods={'init-a': 'Pending'})
        self.assertEqual(self.stored(cluster), (['init-job'], [], ['init-a']))

    def test_succeeded_job_and_no_job_store_nothing(self):
        self.assertEqual(self.stored(make_cluster(succeeded=True, pods={'init-a': 'Succeeded'})), ([], [], []))
        self.assertEqual(self.stored(make_cluster(failed=True, pods={'init-a': 'Failed'}), jobs=()), ([], [], []))

    def test_retried_attempt_is_stored_while_running(self):
        cluster = make_cluster(pods={'init-a': 'Failed', 'init-b': 'Running'})
        make_loop(cluster)._store_init_job_pods(make_config(cluster))
        cluster.archive.store_pod_log.assert_called_once_with(pod_name='init-a')


class TemplateTest(unittest.TestCase):

    def test_failed_pods_of_init_jobs_stay(self):
        """With OnFailure, Kubernetes removes the pod and its log when the job fails for good."""
        found = 0
        for path in glob.glob(os.path.join(K8S_DIR, 'deploymenttemplate-*.yml')):
            with open(path, encoding='utf-8') as file:
                text = file.read()
            if 'kind: Job' not in text:
                continue
            for doc in yaml.safe_load_all(text):
                if doc and doc.get('kind') == 'Job' and doc['metadata']['labels']['component'] == 'init':
                    found += 1
                    with self.subTest(os.path.basename(path)):
                        self.assertEqual(doc['spec']['template']['spec']['restartPolicy'], 'Never')
        self.assertGreaterEqual(found, 6)


if __name__ == '__main__':
    unittest.main()
