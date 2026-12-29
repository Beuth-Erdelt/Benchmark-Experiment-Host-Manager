"""
Golden-master tests for ``LoadingCoordinator.check()``.

Safety net for splitting ``check()`` (#1014): for a table of label, job and pod
states, the cluster calls it makes (in order, with arguments), what it prints
and the loading attributes it leaves must stay the same. Each scenario runs
against a recording stub cluster and is compared with
``tests/snapshots/loading_check/<scenario>.json``.

A deliberate change is accepted by regenerating the snapshots::

    BEXHOMA_UPDATE_SNAPSHOTS=1 python -m pytest tests/test_loading_check_golden.py

and reviewing the diff of ``tests/snapshots/loading_check/``.

Authors: Patrick K. Erdelt
Copyright (C) 2026 Patrick K. Erdelt
SPDX-License-Identifier: AGPL-3.0-or-later
See LICENSE for details.
"""
import contextlib
import copy
import io
import json
import logging
import os
import types
import unittest
from datetime import datetime, timezone
from unittest import mock

from bexhoma.configurations import loading
from bexhoma.configurations.loading import LoadingCoordinator

SNAPSHOT_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'snapshots', 'loading_check')
UPDATE = os.environ.get('BEXHOMA_UPDATE_SNAPSHOTS') == '1'

POD = 'bexhoma-sut-pod'
JOB = 'bexhoma-loading-postgresql-1-42-1'


class FixedDatetime(datetime):
    """The clock of check(), fixed, and the same in every time zone.

    check() turns naive local times into timestamps (``datetime.timestamp()``),
    which depends on the time zone of the machine; here they count as UTC, so
    the snapshots are the same on a developer machine and in CI.
    """

    @classmethod
    def now(cls, tz=None):
        return cls(2026, 11, 30, 12, 0, 0, 1)

    def timestamp(self):
        return datetime.timestamp(self.replace(tzinfo=timezone.utc))


#: What check() computes from the fixed clock, replaced by NOW_PLACEHOLDER in the
#: snapshots (a number, valid inside and outside strings).
NOW = str(int(FixedDatetime.now().timestamp()))
NOW_PLACEHOLDER = '1999999999'


class RecordingArchive:
    """The log archive of the stub cluster (``cluster.archive``), recording into the cluster's calls."""

    def __init__(self, cluster) -> None:
        self._cluster = cluster
        self.state = cluster.state

    def _record(self, name, *args, **kwargs):
        self._cluster._record(f'archive.{name}', *args, **kwargs)

    def pod_log_exists(self, **kwargs):
        self._record('pod_log_exists', **kwargs)
        return kwargs.get('pod_name') in self.state.get('logs_stored', [])

    def store_pod_log(self, **kwargs):
        self._record('store_pod_log', **kwargs)
        self.state.setdefault('logs_stored', []).append(kwargs.get('pod_name'))

    def pod_description_exists(self, **kwargs):
        self._record('pod_description_exists', **kwargs)
        return kwargs.get('pod_name') in self.state.get('descriptions_stored', [])

    def store_pod_description(self, **kwargs):
        self._record('store_pod_description', **kwargs)
        self.state.setdefault('descriptions_stored', []).append(kwargs.get('pod_name'))

    def job_description_exists(self, **kwargs):
        self._record('job_description_exists', **kwargs)
        return False

    def store_job_description(self, **kwargs):
        self._record('store_job_description', **kwargs)


class RecordingJobs:
    """The jobs of the stub cluster (``cluster.jobs``), recording into the cluster's calls."""

    def __init__(self, cluster) -> None:
        self._cluster = cluster
        self.state = cluster.state

    def _record(self, name, *args, **kwargs):
        self._cluster._record(f'jobs.{name}', *args, **kwargs)

    def get_job_status(self, jobname='', **kwargs):
        self._record('get_job_status', jobname, **kwargs)
        return self.state.get('job_success', {}).get(jobname, False)

    def get_jobs(self, *args, **kwargs):
        self._record('get_jobs', *args, **kwargs)
        return list(self.state.get('jobs', []))

    def get_job_pods(self, jobname='', **kwargs):
        self._record('get_job_pods', jobname=jobname, **kwargs)
        return list(self.state.get('job_pods', {}).get(jobname, []))

    def delete_job(self, job):
        self._record('delete_job', job)


class RecordingApi:
    """The reads of the stub cluster (``cluster.api``), recording into the cluster's calls."""

    def __init__(self, cluster) -> None:
        self._cluster = cluster
        self.state = cluster.state

    def _record(self, name, *args, **kwargs):
        self._cluster._record(f'api.{name}', *args, **kwargs)

    def get_pod_status(self, pod):
        self._record('get_pod_status', pod)
        return self.state.get('pod_status', {}).get(pod, 'Running')

    def get_pod_containers(self, pod):
        self._record('get_pod_containers', pod)
        return ['datagenerator', 'sensor']

    def get_pods(self, *args, **kwargs):
        self._record('get_pods', *args, **kwargs)
        return list(self.state.get('pod_labels', {}))

    def get_pods_labels(self, **kwargs):
        self._record('get_pods_labels', **kwargs)
        return copy.deepcopy(self.state.get('pod_labels', {}))


class RecordingCluster:
    """A stub cluster that answers from a state and records every call."""

    def __init__(self, state: dict) -> None:
        self.state = state
        self.calls: list = []
        self.logger = logging.getLogger('stub-cluster')
        self.appname = 'bexhoma'
        self.archive = RecordingArchive(self)
        self.jobs = RecordingJobs(self)
        self.api = RecordingApi(self)

    def _record(self, name, *args, **kwargs):
        self.calls.append([name, list(args), kwargs])

    def delete_pod(self, pod):
        self._record('delete_pod', pod)

    def label_pod(self, pod, labels):
        self._record('label_pod', pod, labels)
        if self.state.get('labels_rejected'):
            return None
        self.state['pod_labels'][pod].update({key: str(value) for key, value in labels.items()})
        return True

    def label_pvc(self, volume, labels):
        self._record('label_pvc', volume, labels)
        return None if self.state.get('labels_rejected') else True


def _config(cluster: RecordingCluster, **overrides) -> types.SimpleNamespace:
    experiment = types.SimpleNamespace(cluster=cluster, code='42', results=types.SimpleNamespace())
    experiment.end_loading = lambda job: cluster._record('experiment.end_loading', job)
    experiment.get_job_timing_loading = lambda job: cluster.state.get('timing', ([], [], []))
    experiment.results.record_runtime_failure = lambda reason: cluster._record('experiment.results.record_runtime_failure', reason)
    cfg = types.SimpleNamespace(
        experiment=experiment, appname='bexhoma', code='42', configuration='PostgreSQL-1',
        loading_deactivated=False, loading_active=False, loading_started=False, loading_finished=False,
        loading_failed=[], loading_failed_fatal='', loading_inherited=False, monitor_loading=True,
        experiment_dict={'loader': []}, indexscript=[], tenant_per='',
        time_loading=0, time_loading_start=0, time_loading_end=0, times_scripts={},
        storage=False, sut_restarts_at_loading_start=None)
    cfg.use_storage = lambda: cfg.storage
    cfg.use_ramdisk = lambda: False
    cfg.volume_parameter_labels = lambda: {'shape_sf': '1'}
    for key, value in overrides.items():
        setattr(cfg, key, value)
    return cfg


def _labels(**labels) -> dict:
    return {POD: {key: str(value) for key, value in labels.items()}}


TIMING = ([(100, 160), (102, 170)], [(160, 220), (171, 230)], [(100, 220), (102, 230)])

#: name: (state of the cluster, attributes of the configuration)
SCENARIOS = {
    'deactivated': ({}, {'loading_deactivated': True}),
    'no-phase-labels': ({'pod_labels': _labels()}, {}),
    'schema-running': ({'pod_labels': _labels(schema=False, time_loading_start=1000)}, {}),
    'schema-done': ({'pod_labels': _labels(schema=True, time_schema=6, time_loading=6)}, {}),
    'schema-done-storage': ({'pod_labels': _labels(schema=True, time_loading=6)}, {'storage': True}),
    'schema-done-inherited-volume': ({'pod_labels': _labels(schema=True)},
                                     {'storage': True, 'loading_inherited': True}),
    'schema-done-failed-scripts': ({'pod_labels': _labels(schema=True, errors_schema=2)}, {'storage': True}),
    'schema-done-earlier-failure': ({'pod_labels': _labels(schema=True)},
                                    {'storage': True, 'loading_failed': ['SUT restarted 1 time during loading']}),
    'already-loaded': ({'pod_labels': _labels(schema=True, loaded=True)}, {}),
    'data-done-index-expected': ({'pod_labels': _labels(schema=True, data=True)}, {'indexscript': ['index.sql']}),
    'data-done': ({'pod_labels': _labels(schema=True, data=True, time_ingested=60, time_generated=70)}, {}),
    'index-running': ({'pod_labels': _labels(schema=True, data=True, index=False)}, {}),
    'index-done': ({'pod_labels': _labels(schema=True, data=True, index=True, time_index=30)}, {}),
    'job-running': ({'pod_labels': _labels(schema=True), 'jobs': [JOB],
                     'job_pods': {JOB: ['loader-a', 'loader-b']},
                     'pod_status': {'loader-a': 'Running', 'loader-b': 'Succeeded'}},
                    {'loading_active': True}),
    'job-pod-failed': ({'pod_labels': _labels(schema=True), 'jobs': [JOB],
                        'job_pods': {JOB: ['loader-a']}, 'pod_status': {'loader-a': 'Failed'}},
                       {'loading_active': True}),
    'job-succeeded': ({'pod_labels': _labels(schema=True, time_loading_start=1000, time_loading=6), 'jobs': [JOB],
                       'job_success': {JOB: True}, 'job_pods': {JOB: ['loader-a']},
                       'pod_status': {'loader-a': 'Succeeded'}, 'timing': TIMING},
                      {'loading_active': True, 'storage': True, 'time_loading': 6, 'time_loading_start': 1000}),
    'job-succeeded-labels-rejected': (
        {'pod_labels': _labels(schema=True), 'jobs': [JOB], 'job_success': {JOB: True}, 'job_pods': {JOB: ['loader-a']},
         'pod_status': {'loader-a': 'Succeeded'}, 'timing': TIMING, 'labels_rejected': True},
        {'loading_active': True, 'storage': True, 'indexscript': ['index.sql']}),
    'job-succeeded-no-timing': ({'pod_labels': _labels(schema=True, time_loading_start=1000), 'jobs': [JOB],
                                 'job_success': {JOB: True}, 'job_pods': {JOB: []}},
                                {'loading_active': True, 'time_loading_start': 1000}),
    'job-succeeded-index': ({'pod_labels': _labels(schema=True), 'jobs': [JOB], 'job_success': {JOB: True},
                             'job_pods': {JOB: []}, 'timing': TIMING},
                            {'loading_active': True, 'indexscript': ['index.sql']}),
    'job-succeeded-index-upload-fails': ({'pod_labels': _labels(schema=True), 'jobs': [JOB],
                                          'job_success': {JOB: True}, 'job_pods': {JOB: []}, 'timing': TIMING},
                                         {'loading_active': True, 'indexscript': ['index.sql'],
                                          'index_upload_fails': True}),
    'job-succeeded-index-container-tenancy': ({'pod_labels': _labels(schema=True), 'jobs': [JOB],
                                               'job_success': {JOB: True}, 'job_pods': {JOB: []},
                                               'timing': TIMING},
                                              {'loading_active': True, 'indexscript': ['index.sql'],
                                               'tenant_per': 'container'}),
    'parallel-first-of-two': ({'pod_labels': _labels(schema=True), 'jobs': [JOB[:-1] + '1'],
                               'job_success': {JOB[:-1] + '1': True}, 'job_pods': {}, 'timing': TIMING},
                              {'loading_active': True,
                               'experiment_dict': {'loader': [{'name': 'tpch'}, {'name': 'ycsb'}]}}),
    'parallel-last-of-two': ({'pod_labels': _labels(schema=True, num_data_jobs=2, num_data_jobs_ready=1,
                                                    data_job_1_done=True),
                              'jobs': [JOB[:-1] + '2'], 'job_success': {JOB[:-1] + '2': True},
                              'job_pods': {}, 'timing': TIMING},
                             {'loading_active': True,
                              'experiment_dict': {'loader': [{'name': 'tpch'}, {'name': 'ycsb'}]}}),
}

#: Attributes of the configuration that check() sets.
RESULT_ATTRIBUTES = (
    'loading_started', 'loading_finished', 'loading_active', 'monitor_loading', 'loading_failed',
    'loading_failed_fatal', 'tenant_ready_to_index', 'time_loading', 'time_loading_start', 'time_loading_end',
    'time_schema', 'time_generating', 'time_ingesting', 'time_index', 'times_scripts', 'loading_timespans')


class LoadingCheckGoldenTest(unittest.TestCase):
    """check() makes the same calls and leaves the same state for every scenario."""

    def run_scenario(self, state: dict, attributes: dict) -> dict:
        cluster = RecordingCluster(copy.deepcopy(state))
        attributes = dict(attributes)
        upload_fails = attributes.pop('index_upload_fails', False)
        cfg = _config(cluster, **attributes)
        coordinator = LoadingCoordinator(cfg)
        coordinator.get_volume_to_label = lambda: 'bexhoma-storage-postgresql-tpch-1'

        def load_data(**kwargs):
            cluster._record('load_data', **kwargs)
            if upload_fails:
                raise RuntimeError('kubectl cp failed')
        coordinator.load_data = load_data
        out = io.StringIO()
        with mock.patch.object(loading, 'datetime', FixedDatetime), \
                mock.patch.object(loading, 'LABEL_WRITE_RETRY_SECONDS', 0), contextlib.redirect_stdout(out):
            coordinator.check()
        result = {
            'calls': cluster.calls,
            'stdout': out.getvalue().splitlines(),
            'config': {name: getattr(cfg, name) for name in RESULT_ATTRIBUTES if hasattr(cfg, name)},
        }
        return json.loads(json.dumps(result, default=repr).replace(NOW, NOW_PLACEHOLDER))

    def test_scenarios(self) -> None:
        for name, (state, attributes) in SCENARIOS.items():
            with self.subTest(scenario=name):
                result = self.run_scenario(state, attributes)
                path = os.path.join(SNAPSHOT_DIR, f'{name}.json')
                if UPDATE:
                    os.makedirs(SNAPSHOT_DIR, exist_ok=True)
                    with open(path, 'w', encoding='utf-8', newline='\n') as f:
                        json.dump(result, f, indent=1, sort_keys=True)
                        f.write('\n')
                    continue
                self.assertTrue(os.path.isfile(path), f'no snapshot {path}; create it with BEXHOMA_UPDATE_SNAPSHOTS=1')
                with open(path, encoding='utf-8') as f:
                    self.assertEqual(json.load(f), result, f'check() behaves differently in {name}')


if __name__ == '__main__':
    unittest.main()
