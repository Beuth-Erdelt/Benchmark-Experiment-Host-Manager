"""
Golden master of ``ExperimentBase.end_benchmarking()``.

Safety net for splitting the method below the complexity gate (#1047): for a
table of cases (timing missing, no dashboard, monitoring of SUT, pooler,
workers and benchmarker, parallel benchmarks), the method runs against a
mocked cluster. What it does must stay the same: what it prints, the metric
fetches it queues, the files it uploads and writes, and the evaluator it ends
the job with. Each case is compared with
``tests/snapshots/end_benchmarking/<case>.txt``.

A deliberate change is accepted by regenerating the snapshots::

    BEXHOMA_UPDATE_SNAPSHOTS=1 python -m pytest tests/test_end_benchmarking_golden.py

Authors: Patrick K. Erdelt
Copyright (C) 2026 Patrick K. Erdelt
SPDX-License-Identifier: AGPL-3.0-or-later
See LICENSE for details.
"""
from __future__ import annotations

import ast
import calendar
import contextlib
import os
import tempfile
import unittest
from datetime import datetime
from types import SimpleNamespace
from unittest import mock

from bexhoma.experiments import base
from bexhoma.experiments.base import ExperimentBase
from bexhoma.experiments.main_loop import MainLoop
from bexhoma.experiments.results import ResultStore

SNAPSHOT_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'snapshots', 'end_benchmarking')
UPDATE = os.environ.get('BEXHOMA_UPDATE_SNAPSHOTS') == '1'

JOB = 'bexhoma-benchmarker-postgresql-1-42-1-2'


class FixedDatetime(datetime):
    """``datetime`` that always reads 2026-12-01 12:00:00."""

    @classmethod
    def now(cls, tz=None):
        return cls(2026, 12, 1, 12, 0, 0, 1)

    @classmethod
    def strptime(cls, text, fmt):
        moment = datetime.strptime(text, fmt)
        return cls(*moment.timetuple()[:6], moment.microsecond)

    def timestamp(self):
        # naive values as UTC, independent of the time zone of the machine
        return float(calendar.timegm(self.timetuple()))


def _infos(deployments=('sut',), statefulsets=()):
    return {'deployment': {name: {'containers': [f"{name}-container"]} for name in deployments},
            'statefulset': {name: {'containers': ['dbms']} for name in statefulsets}}


#: name -> options of the case
CASES = {
    'no-timing': dict(timing=False),
    'no-job-labels': dict(labels=False),
    'no-dashboard': dict(dashboard=False),
    'dashboard-without-monitoring': dict(),
    'individual-config-missing': dict(individual=False),
    'no-benchmark-object': dict(benchmark=False),
    'monitoring-sut': dict(monitoring=True),
    'monitoring-without-sut': dict(monitoring=True, monitoring_sut=False),
    'monitoring-pool-and-workers': dict(monitoring=True, infos=_infos(('sut', 'pool'), ('worker',)), pool=True),
    'monitoring-cluster': dict(monitoring=True, cluster=True),
    'parallel-benchmark-evaluator': dict(benchmarks=2),
    'parallel-benchmark-out-of-range': dict(benchmarks=1),
    'direct-fetch-and-upload': dict(monitoring=True, batch=False),
}


def run_case(name: str) -> str:
    """Run one case and return its record."""
    options = CASES[name]
    record: list = []
    with tempfile.TemporaryDirectory() as folder:
        if options.get('timing', True):
            for pod, (start, end) in (('a1b2c', (100, 200)), ('d3e4f', (110, 230))):
                with open(os.path.join(folder, f'{JOB}-{pod}.dbmsbenchmarker.log'), 'w') as f:
                    f.write(f'BEXHOMA_START:{start}\nBEXHOMA_END:{end}\n')
        connections = [{'name': 'other', 'hostsystem': {}}, {'name': 'conn', 'hostsystem': {}}]
        if options.get('individual', True):
            with open(os.path.join(folder, 'conn.config'), 'w') as f:
                f.write(str([{'name': 'conn', 'hostsystem': {}}]))
        with open(os.path.join(folder, 'connections.config'), 'w') as f:
            f.write(str(connections))
        experiment = ExperimentBase.__new__(ExperimentBase)
        experiment.results = ResultStore(experiment)
        experiment.main_loop = MainLoop(experiment)
        experiment.cluster = mock.Mock()
        experiment.cluster.__dict__['_stored_pods'] = set()
        experiment.cluster.appname = 'bexhoma'
        experiment.cluster.monitor_cluster_active = options.get('cluster', False)
        experiment.path = folder
        experiment.code = '42'
        experiment.monitoring_active = options.get('monitoring', False)
        experiment.evaluator = SimpleNamespace(end_benchmarking=lambda job: record.append(f"evaluator.end_benchmarking {job}"))
        experiment.benchmarks = [
            SimpleNamespace(evaluator=SimpleNamespace(
                end_benchmarking=lambda job, i=i: record.append(f"benchmark {i} evaluator.end_benchmarking {job}")))
            for i in range(1, options.get('benchmarks', 0) + 1)]
        experiment.results.upload_experiment_file = lambda filename: record.append(f"upload {filename}") or 'uploaded'
        experiment.results.record_runtime_failure = lambda reason: record.append(f"runtime failure: {reason}")
        experiment.results.result_files_lock = contextlib.nullcontext
        labels = {JOB: {'start_time': '90', 'connection': 'conn'}} if options.get('labels', True) else {}
        experiment.cluster.jobs.get_jobs_labels.return_value = labels
        experiment.cluster.api.get_pods.return_value = ['dashboard-pod'] if options.get('dashboard', True) else []

        def read_connections(filename):
            with open(filename) as f:
                benchmark.connections = ast.literal_eval(f.read())
        benchmark = SimpleNamespace(connections=[], getConnectionsFromFile=read_connections)
        config = SimpleNamespace(
            benchmarking_timespans=None, benchmark=benchmark if options.get('benchmark', True) else None,
            deployment_infos=options.get('infos', _infos()), monitoring_sut=options.get('monitoring_sut', True),
            sut_has_pool=options.get('pool', False),
            metrics=SimpleNamespace(fetch=lambda **kwargs: record.append(f"fetch now {sorted(kwargs.items())}")))
        batch = SimpleNamespace(add_fetch=lambda cfg, **kwargs: record.append(f"queue fetch {sorted(kwargs.items())}"))
        pending: list = []

        def printed(*args, **kwargs):
            record.append('print: ' + ' '.join(str(a) for a in args).replace(folder, '<folder>'))
        with mock.patch.object(base, 'datetime', FixedDatetime), mock.patch('builtins.print', printed):
            if options.get('batch', True):
                experiment.end_benchmarking(JOB, config, fetch_batch=batch, pending_uploads=pending)
            else:
                experiment.end_benchmarking(JOB, config)
        record.append(f"pending uploads: {pending}")
        record.append(f"benchmarking_timespans: {config.benchmarking_timespans}")
        for filename in ('conn.config', 'connections.config'):
            path = os.path.join(folder, filename)
            if os.path.isfile(path):
                with open(path) as f:
                    record.append(f"--- file {filename}")
                    record.append(f.read())
    return '\n'.join(record) + '\n'


class EndBenchmarkingGoldenTest(unittest.TestCase):
    """What ``end_benchmarking()`` does stays the same."""

    def test_cases(self) -> None:
        for name in CASES:
            with self.subTest(case=name):
                record = run_case(name)
                path = os.path.join(SNAPSHOT_DIR, f"{name}.txt")
                if UPDATE:
                    os.makedirs(SNAPSHOT_DIR, exist_ok=True)
                    with open(path, 'w', newline='\n', encoding='utf-8') as file:
                        file.write(record)
                    continue
                self.assertTrue(os.path.isfile(path), f'no snapshot {path}; create it with BEXHOMA_UPDATE_SNAPSHOTS=1')
                with open(path, encoding='utf-8') as file:
                    self.assertEqual(record, file.read())


if __name__ == '__main__':
    unittest.main()
