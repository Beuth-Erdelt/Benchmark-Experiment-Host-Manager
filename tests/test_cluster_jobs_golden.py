"""
Golden-master test for the jobs of the cluster object.

Safety net for moving the job handlers out of :class:`bexhoma.clusters.Kubernetes`
into a component of its own (#1015): listing jobs and their labels and pods,
the status of a job (complete, running, not found, no job), its terminal
failure, and deleting jobs and their pods. For a fixed sequence of calls and API
answers, the requests sent to the Kubernetes API (with their label selectors),
the return values and the retries after an API error must stay the same.
Compared with ``tests/snapshots/cluster_jobs.yml``.

The test reaches the jobs as ``getattr(cluster, 'jobs', cluster)``, so it runs
unchanged before and after the move.

A deliberate change is accepted by regenerating the snapshot::

    BEXHOMA_UPDATE_SNAPSHOTS=1 python -m pytest tests/test_cluster_jobs_golden.py

Authors: Patrick K. Erdelt
Copyright (C) 2026 Patrick K. Erdelt
SPDX-License-Identifier: AGPL-3.0-or-later
See LICENSE for details.
"""
import contextlib
import io
import os
import types
import unittest
from unittest import mock

import yaml
from kubernetes.client.rest import ApiException

from bexhoma import clusters
from bexhoma.cluster.api import ClusterApi
from bexhoma.cluster.exec import ClusterExec
from bexhoma.clusters import Kubernetes

SNAPSHOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'snapshots', 'cluster_jobs.yml')
UPDATE = os.environ.get('BEXHOMA_UPDATE_SNAPSHOTS') == '1'


def _item(name, labels=None):
    return types.SimpleNamespace(metadata=types.SimpleNamespace(name=name, labels=labels or {}))


def _status(completions=1, succeeded=None, conditions=None):
    return types.SimpleNamespace(
        spec=types.SimpleNamespace(completions=completions),
        status=types.SimpleNamespace(succeeded=succeeded, conditions=conditions))


def _condition(kind, status='True'):
    return types.SimpleNamespace(type=kind, status=status)


class RecordingApi:
    """An API client that records each request and answers from a list (an exception is raised)."""

    def __init__(self, name, log, answers):
        self._name, self._log, self._answers = name, log, answers

    def __getattr__(self, method):
        def call(*args, **kwargs):
            kwargs = {key: (type(value).__name__ if key == 'body' else value) for key, value in kwargs.items()}
            self._log.append([f'{self._name}.{method}', list(args), kwargs])
            answer = self._answers.pop(0) if self._answers else types.SimpleNamespace(items=[])
            if isinstance(answer, Exception):
                raise answer
            return answer
        return call


class ClusterJobsGoldenTest(unittest.TestCase):

    def setUp(self) -> None:
        self.log = []
        self.answers = []
        cluster = Kubernetes.__new__(Kubernetes)
        cluster.exec = ClusterExec(cluster)
        cluster.api = ClusterApi(cluster)
        cluster.logger = mock.Mock()
        cluster.appname = 'bexhoma'
        cluster.namespace = 'perdelt'
        cluster.v1batches = RecordingApi('v1batches', self.log, self.answers)
        cluster.v1core = RecordingApi('v1core', self.log, self.answers)
        cluster.cluster_access = lambda: self.log.append(['cluster_access'])
        cluster.wait = lambda sec, silent=False: self.log.append(['wait', sec])
        if hasattr(Kubernetes, 'get_jobs'):
            self.jobs = cluster
        else:
            from bexhoma.cluster.jobs import ClusterJobs
            cluster.jobs = ClusterJobs(cluster)
            self.jobs = cluster.jobs

    def step(self, name, call, answers=()):
        self.answers[:] = list(answers)
        self.log.clear()
        printed = io.StringIO()
        with contextlib.redirect_stdout(printed):
            try:
                result = call()
            except Exception as exc:
                result = f"raised {type(exc).__name__}: {exc}"
        return {'step': name, 'result': result, 'printed': printed.getvalue().splitlines(), 'calls': list(self.log)}

    def test_sequence(self) -> None:
        jobs = self.jobs
        listed = types.SimpleNamespace(items=[_item('job-a', {'component': 'loading', 'client': '1'}), _item('job-b')])
        empty = types.SimpleNamespace(items=[])
        steps = [
            self.step('get_jobs all selectors', lambda: jobs.get_jobs(
                app='bexhoma', component='loading', experiment='42', configuration='pg-1', client='1'), [listed]),
            self.step('get_jobs default app', lambda: jobs.get_jobs(component='benchmarker'), [empty]),
            self.step('get_jobs not found', lambda: jobs.get_jobs(), [ApiException(status=404)]),
            self.step('get_jobs after an error', lambda: jobs.get_jobs(experiment='42'),
                      [ApiException(status=500, reason='Internal Server Error'), listed]),
            self.step('get_jobs_labels', lambda: jobs.get_jobs_labels(component='loading', experiment='42'), [listed]),
            self.step('get_jobs_labels none', lambda: jobs.get_jobs_labels(), [empty]),
            self.step('get_jobs_labels not found', lambda: jobs.get_jobs_labels(), [ApiException(status=404)]),
            self.step('get_job_status completions reached', lambda: jobs.get_job_status('job-a'),
                      [_status(completions=2, succeeded=2)]),
            self.step('get_job_status running', lambda: jobs.get_job_status('job-a'), [_status(completions=2)]),
            self.step('get_job_status complete condition', lambda: jobs.get_job_status('job-a'),
                      [_status(completions=3, succeeded=1, conditions=[_condition('Complete')])]),
            self.step('get_job_status other condition', lambda: jobs.get_job_status('job-a'),
                      [_status(completions=3, succeeded=1, conditions=[_condition('Failed')])]),
            self.step('get_job_status by selector', lambda: jobs.get_job_status(component='loading', experiment='42'),
                      [listed, _status(completions=1, succeeded=1)]),
            self.step('get_job_status no job', lambda: jobs.get_job_status(component='loading'), [empty]),
            self.step('get_job_status not found', lambda: jobs.get_job_status('job-a'), [ApiException(status=404)]),
            self.step('get_job_status after an error', lambda: jobs.get_job_status('job-a'),
                      [ApiException(status=500, reason='Internal Server Error'), _status(completions=1, succeeded=1)]),
            self.step('get_job_failed', lambda: jobs.get_job_failed('job-a'),
                      [_status(conditions=[_condition('Failed')])]),
            self.step('get_job_failed not terminal', lambda: jobs.get_job_failed('job-a'),
                      [_status(conditions=[_condition('Failed', 'False'), _condition('Complete')])]),
            self.step('get_job_failed no conditions', lambda: jobs.get_job_failed('job-a'), [_status()]),
            self.step('get_job_failed not found', lambda: jobs.get_job_failed('job-a'), [ApiException(status=404)]),
            self.step('delete_job by name', lambda: jobs.delete_job('job-a'), [None]),
            self.step('delete_job by selector', lambda: jobs.delete_job(component='loading', experiment='42'),
                      [listed, None]),
            self.step('delete_job not found', lambda: jobs.delete_job('job-a'), [ApiException(status=404)]),
            self.step('delete_job_pods by name', lambda: jobs.delete_job_pods('pod-a'), [None]),
            self.step('delete_job_pods by selector', lambda: jobs.delete_job_pods(component='loading'),
                      [listed, None, None]),
            self.step('delete_job_pods no pods', lambda: jobs.delete_job_pods(component='loading'), [empty, None]),
            self.step('get_job_pods', lambda: jobs.get_job_pods(
                component='benchmarker', experiment='42', configuration='pg-1', client='2', jobname='job-a'), [listed]),
            self.step('get_job_pods none', lambda: jobs.get_job_pods(), [empty]),
            self.step('get_job_pods after an error', lambda: jobs.get_job_pods(component='loading'),
                      [ApiException(status=0, reason='unreachable'), listed]),
        ]
        self.assertEqual(clusters._api_retry_deadlines(), {})
        text = yaml.safe_dump(steps, width=float('inf'), sort_keys=False, default_flow_style=False)
        if UPDATE:
            with open(SNAPSHOT, 'w', encoding='utf-8', newline='\n') as f:
                f.write(text)
            return
        with open(SNAPSHOT, encoding='utf-8') as f:
            self.assertEqual(text, f.read())


if __name__ == '__main__':
    unittest.main()
