"""
Golden-master tests for the command line of ``bexhoma.scripts.experimentsmanager.manage()``.

Safety net for splitting ``manage()`` (#1014): for every mode (stop, summary,
dashboard, messagequeue, localdashboard, localresults, data, jupyter, master,
status) and the options that take a branch of their own, what it calls on the
cluster and on the experiment, what it prints and its exit code must stay the
same. The cluster is a recording stub; ``status`` answers from a fixed set of
Kubernetes objects. Each case is compared with
``tests/snapshots/experimentsmanager/<case>.txt``.

A deliberate change is accepted by regenerating the snapshots::

    BEXHOMA_UPDATE_SNAPSHOTS=1 python -m pytest tests/test_experimentsmanager_golden.py

and reviewing the diff of ``tests/snapshots/experimentsmanager/``.

Authors: Patrick K. Erdelt
Copyright (C) 2026 Patrick K. Erdelt
SPDX-License-Identifier: AGPL-3.0-or-later
See LICENSE for details.
"""
import json
import os
import sys
import tempfile
import types
import unittest
from datetime import datetime, timezone
from unittest import mock

import pandas as pd

from bexhoma.scripts import experimentsmanager

class UtcDatetime(datetime):
    """``datetime`` whose ``fromtimestamp()`` gives UTC: the snapshots are the same in every time zone."""

    @classmethod
    def fromtimestamp(cls, t, tz=None):
        return datetime.fromtimestamp(t, tz or timezone.utc).replace(tzinfo=None)


SNAPSHOT_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'snapshots', 'experimentsmanager')
UPDATE = os.environ.get('BEXHOMA_UPDATE_SNAPSHOTS') == '1'


def _obj(name, labels, phase='', **spec):
    """A Kubernetes object as the bulk list calls return it."""
    status = types.SimpleNamespace(phase=phase, succeeded=spec.pop('succeeded', None),
                                   conditions=spec.pop('conditions', None))
    resources = types.SimpleNamespace(requests={'storage': spec.pop('storage', '10Gi')})
    return types.SimpleNamespace(
        metadata=types.SimpleNamespace(name=name, labels=labels), status=status,
        spec=types.SimpleNamespace(storage_class_name=spec.pop('storage_class', 'nvme'), resources=resources,
                                   completions=spec.pop('completions', None)))


def _labels(component, configuration='', **more):
    labels = {'app': 'bexhoma', 'component': component}
    if configuration:
        labels.update(experiment='42', configuration=configuration)
    labels.update(more)
    return labels


#: Pods of one experiment with two configurations: one loaded and benchmarking, one loading.
PODS = [
    _obj('dashboard', _labels('dashboard'), 'Running'),
    _obj('messagequeue', _labels('messagequeue'), 'Running'),
    _obj('model', _labels('agent', role='model-server'), 'Pending'),
    _obj('sut-pg-1', _labels('sut', 'PG-1', loaded='True', time_loading='123', experiment_run='1',
                             num_experiment_runs_planned='2', num_rounds_planned='3', usecase='tpch'), 'Running'),
    _obj('sut-pg-2', _labels('sut', 'PG-2', loaded='False', data='started', time_loading_start='0'), 'Running'),
    _obj('worker-pg-1-0', _labels('worker', 'PG-1'), 'Running'),
    _obj('worker-pg-1-1', _labels('worker', 'PG-1'), 'Pending'),
    _obj('pool-pg-1', _labels('pool', 'PG-1'), 'Running'),
    _obj('loading-pg-2', _labels('loading', 'PG-2'), 'Running'),
    _obj('monitoring-pg-1', _labels('monitoring', 'PG-1'), 'Running'),
    _obj('bench-pg-1-a', _labels('benchmarker', 'PG-1', client='2'), 'Running'),
    _obj('bench-pg-1-b', _labels('benchmarker', 'PG-1', client='2'), 'Running'),
    _obj('bench-pg-1-c', _labels('benchmarker', 'PG-1'), 'Succeeded'),
]
PVCS = [
    _obj('data', _labels('data-source'), 'Bound'),
    _obj('results', _labels('results'), 'Bound'),
    _obj('bexhoma-storage-pg', _labels('storage', 'pg-nvme', loaded='True', time_loading='120', dbms='PostgreSQL',
                                       volume_size='10G', volume_used='4G'), 'Bound'),
    _obj('bxw-bx-w-pg-0', _labels('worker', 'pg-nvme', dbms='Citus'), 'Bound', storage='5Gi'),
]
JOBS = [
    _obj('job-pg-1-1', _labels('benchmarker', 'PG-1'), succeeded=1, completions=1),
    _obj('job-pg-1-2', _labels('benchmarker', 'PG-1')),
]
OTHERS = {
    'list_deployments_full': [_obj('dep-pg-1', _labels('sut', 'PG-1'))],
    'list_stateful_sets_full': [_obj('sts-pg-1', _labels('worker', 'PG-1')), _obj('sts-pool', _labels('pool', 'PG-1'))],
    'list_services_full': [_obj('svc-pg-1', _labels('sut', 'PG-1')), _obj('svc-w', _labels('worker', 'PG-1')),
                           _obj('svc-l', _labels('loading', 'PG-2')), _obj('svc-m', _labels('monitoring', 'PG-1'))],
}


class RecordingCalls:
    """An object whose every call is recorded under its prefix; answers come from ``answers``."""

    def __init__(self, record, answers, prefix) -> None:
        self._record = record
        self._answers = answers
        self._prefix = prefix

    def __getattr__(self, name):
        if name.startswith('_'):
            raise AttributeError(name)

        def call(*args, **kwargs):
            self._record(f"{self._prefix}{name}{args!r}{kwargs!r}")
            return self._answers.get(name)
        return call


class RecordingCluster(RecordingCalls):
    """A cluster whose every call is recorded, including those of its components (``cluster.components``, ``cluster.exec``, ``cluster.api``)."""

    def __init__(self, record, resultfolder, answers) -> None:
        super().__init__(record, answers, 'cluster.')
        self.components = RecordingCalls(record, answers, 'cluster.components.')
        self.exec = RecordingCalls(record, answers, 'cluster.exec.')
        self.api = RecordingCalls(record, answers, 'cluster.api.')
        self.object_storage = RecordingCalls(record, answers, 'cluster.object_storage.')
        self.object_stores: dict = {}
        self.config = {'benchmarker': {'resultfolder': resultfolder}}
        self.resultfolder = resultfolder
        self.appname = 'bexhoma'


class RecordingExperiment:
    """An experiment class whose instances record their calls."""

    def __init__(self, record, outcome=0) -> None:
        self._record = record
        self._outcome = outcome

    def __call__(self, cluster=None, code=None, **kwargs):
        self._record(f"experiment({code!r}, {kwargs!r})")
        record, outcome = self._record, self._outcome

        class Instance:
            workload = {'monitoring_components': {}}

            def __getattr__(self, name):
                def call(*args, **kw):
                    record(f"experiment.{name}{args!r}{kw!r}")
                    return outcome if name == 'tests_outcome' else None
                return call

            def __setattr__(self, name, value):
                record(f"experiment.{name} = {value!r}")
                object.__setattr__(self, name, value)
        return Instance()


#: name -> (argv after the program name, answers of the cluster, options)
CASES = {
    'stop-all': (['stop', '-y'], {}, {}),
    # no terminal to ask at: nothing is stopped
    'stop-all-unconfirmed': (['stop'], {'list_pods_full': PODS}, {}),
    'stop-all-confirmed': (['stop'], {'list_pods_full': PODS}, {'answer': 'y'}),
    'stop-all-declined': (['stop'], {'list_pods_full': PODS}, {'answer': ''}),
    'stop-connection': (['stop', '-c', 'PG-1'], {}, {}),
    'stop-experiment': (['stop', '-e', '42'], {'remove_of_experiment': []}, {}),
    'summary': (['summary', '-e', '42'], {}, {}),
    'summary-registered-type': (['summary', '-e', '42', '-rp'], {}, {'type': 'tpch', 'sf': '10'}),
    'summary-force-evaluate-failed': (['summary', '-e', '42', '-fe', '-db'], {}, {'outcome': 1}),
    'summary-without-experiment': (['summary'], {}, {}),
    'summary-export': (['summary', '-e', '42', '-ex', 'report,report'], {}, {}),
    'summary-export-unknown': (['summary', '-e', '42', '-ex', 'report,pdf'], {}, {}),
    'dashboard': (['dashboard'], {}, {}),
    'dashboard-start': (['dashboard', 'start'], {}, {}),
    'dashboard-shutdown': (['dashboard', 'shutdown'], {}, {}),
    'messagequeue': (['messagequeue'], {}, {}),
    'messagequeue-shutdown': (['messagequeue', 'shutdown'], {}, {}),
    'localdashboard': (['localdashboard'], {}, {}),
    'localresults': (['localresults'], {}, {}),
    'data': (['data'], {'get_dashboard_pod_name': 'dashboard-0',
                        'execute_command_in_pod': ('', '4.0G\t/bexhoma-data/\n', '')}, {}),
    'data-without-dashboard': (['data'], {'get_dashboard_pod_name': ''}, {}),
    'jupyter': (['jupyter'], {}, {}),
    'master': (['master', '-e', '42', '-c', 'PG-1', '-cx', 'other'], {}, {}),
    'status': (['status'], {'list_pods_full': PODS, 'list_pvcs_full': PVCS, 'is_monitoring_healthy': True}, {}),
    # one configuration only: -v prints per configuration in the order of a set, which differs between processes
    'status-verbose': (['status', '-v'], {'list_pods_full': [pod for pod in PODS if pod.metadata.labels.get(
                                              'configuration') != 'PG-2'],
                                          'list_pvcs_full': PVCS, 'list_jobs_full': JOBS,
                                          'is_monitoring_healthy': False, **OTHERS}, {}),
    'status-empty': (['status'], {'list_pods_full': [], 'list_pvcs_full': []}, {}),
}


def run_case(name: str) -> str:
    """Run manage() for one case and return what it did."""
    argv, answers, options = CASES[name]
    lines = []
    record = lines.append
    with tempfile.TemporaryDirectory() as folder:
        os.makedirs(os.path.join(folder, '42'))
        workload = {'type': options.get('type', 'unknown'), 'num_tenants': 2, 'tenant_per': 'schema',
                    'connectionmanagement': {'singleConnection': True}, 'stream_ordering': {1: [1]}}
        if 'sf' in options:
            workload['defaultParameters'] = {'SF': options['sf']}
        # as DBMS-Benchmarker stores it in the result folder: JSON (true, str keys), not a Python literal
        with open(os.path.join(folder, '42', 'queries.config'), 'w') as file:
            file.write(json.dumps(workload))

        def make_cluster(*args, **kwargs):
            record(f"Kubernetes{args!r}{kwargs!r}")
            return RecordingCluster(record, folder, answers)

        experiment_class = RecordingExperiment(record, options.get('outcome', 0))
        descriptor = types.SimpleNamespace(experiment=experiment_class) if 'type' in options else None
        inspector = mock.Mock()
        inspector.return_value.get_experiments_preview.return_value = pd.DataFrame(
            {'time': [2, 1], 'info': ['B. second', 'A. first']}, index=['b', 'a'])
        dashboardcli = types.SimpleNamespace(startup=lambda: record(f"dashboardcli.startup {sys.argv[1:]!r}"))

        def printed(*args, **kwargs):
            record('print: ' + ' '.join(str(a) for a in args))
        terminal = types.SimpleNamespace(isatty=lambda: 'answer' in options)
        exit_code = None
        with mock.patch.object(experimentsmanager.clusters, 'Kubernetes', make_cluster), \
                mock.patch.object(experimentsmanager, 'datetime', UtcDatetime), \
                mock.patch.object(experimentsmanager.experiments, 'ExperimentBase', experiment_class), \
                mock.patch.object(experimentsmanager.registry, 'descriptor_for_type',
                                  lambda type_: record(f"descriptor_for_type({type_!r})") or descriptor), \
                mock.patch.object(experimentsmanager.inspector, 'inspector', inspector), \
                mock.patch.dict(sys.modules, {'dbmsbenchmarker.scripts.dashboardcli': dashboardcli}), \
                mock.patch('subprocess.Popen', lambda cmd: record(f"Popen {cmd!r}")), \
                mock.patch('logging.basicConfig', lambda **kw: record(f"logging.basicConfig {kw!r}")), \
                mock.patch.object(sys, 'argv', ['bexperiments', *argv]), \
                mock.patch.object(sys, 'stdin', terminal), \
                mock.patch('builtins.input', lambda prompt: record('input: ' + prompt) or options['answer']), \
                mock.patch('builtins.print', printed):
            try:
                experimentsmanager.manage()
            except SystemExit as exc:
                exit_code = exc.code
        lines.append(f"--- exit {exit_code!r}")
        text = '\n'.join(str(line) for line in lines) + '\n'
    return text.replace(folder.replace('\\', '\\\\'), '<result>').replace(folder, '<result>')


class ExperimentsManagerGoldenTest(unittest.TestCase):
    """What every mode of manage() does stays the same."""

    def test_cases(self) -> None:
        for name in CASES:
            with self.subTest(case=name):
                text = run_case(name)
                path = os.path.join(SNAPSHOT_DIR, f"{name}.txt")
                if UPDATE:
                    os.makedirs(SNAPSHOT_DIR, exist_ok=True)
                    with open(path, 'w', encoding='utf-8', newline='\n') as file:
                        file.write(text)
                    continue
                self.assertTrue(os.path.isfile(path), f'no snapshot {path}; create it with BEXHOMA_UPDATE_SNAPSHOTS=1')
                with open(path, encoding='utf-8') as file:
                    self.assertEqual(file.read(), text)


if __name__ == '__main__':
    unittest.main()
