"""
Golden test: the header, monitoring and application metrics of the summary (#1041, E1).

These parts of ``show_summary()`` were printed directly; they are now built as
:class:`~bexhoma.benchmarks.base.Section` trees and rendered by
:func:`~bexhoma.benchmarks.base.render_stdout`. The snapshot was recorded with
the printing code before that change, so the text and the tests recorded on the
way must stay the same byte for byte.

The result folder is made up and reaches every branch of the header: workflow
errors, stopped SUTs, host information with SUT and worker pods, resources,
reused storage with volume values, failed loading, SUT restarts, replaced pods;
of the monitoring: a phase too short to measure, missing metrics; and the
application metrics.

A deliberate change is accepted by regenerating the snapshot::

    BEXHOMA_UPDATE_SNAPSHOTS=1 python -m pytest tests/test_summary_golden.py

Authors: Patrick K. Erdelt
Copyright (C) 2026 Patrick K. Erdelt
SPDX-License-Identifier: AGPL-3.0-or-later
See LICENSE for details.
"""
from __future__ import annotations

import contextlib
import io
import json
import os
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace

import pandas as pd

from bexhoma import missing_metrics
from bexhoma.benchmarks.base import build_application_metrics_section, render_stdout
from bexhoma.evaluators.base import EvaluatorBase
from bexhoma.experiments.base import ExperimentBase
from bexhoma.experiments.main_loop import MainLoop
from bexhoma.experiments.results import ResultStore

__all__ = []

SNAPSHOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'snapshots', 'summary_header_monitoring.txt')
UPDATE = os.environ.get('BEXHOMA_UPDATE_SNAPSHOTS') == '1'

CODE = '1234567890'
CONNECTIONS = ('PostgreSQL-1-1-1024-1', 'PostgreSQL-1-1-1024-2')

WORKLOAD = {
    'name': 'Golden Workload',
    'type': 'golden',
    'duration': 321,
    'intro': 'A made-up experiment.',
    'info': 'Two connections.\nLoading is measured.',
    'workflow_errors': {'missing round': ['PostgreSQL-1 has 1 of 2 rounds', 'see the logs']},
    'sut_stopped': {'PostgreSQL-1': 'stopped after benchmarking'},
    'monitoring_components': {
        'loading': 'Loading phase: SUT deployment',
        'benchmarking': 'Benchmarking phase: SUT deployment',
        'benchmarker': 'Benchmarking phase: component benchmarker',
    },
    'optional_monitoring_components': [],
}

APPLICATION_METRICS = {
    'pg_commits': {'type': 'application', 'active': True, 'metric': 'counter', 'title': 'Commits'},
    'pg_connections': {'type': 'application', 'active': True, 'metric': 'gauge', 'title': 'Connections'},
    'pg_inactive': {'type': 'application', 'active': False, 'metric': 'gauge', 'title': 'Inactive'},
    'total_cpu_util_s': {'type': 'cluster', 'active': True, 'metric': 'counter', 'title': 'CPU'},
}


def _connection(name: str, run: int, uid: str, **extra) -> dict:
    return {
        'name': name,
        'configuration': 'PostgreSQL-1',
        'parameter': {
            'dockerimage': 'postgres:16.1',
            'numExperiment': str(run),
            'connection_parameter': {
                'resources_total': {'cpu': 4, 'memory_gib': 8, 'pods': 2,
                                    'components': {'sut': {'replicas': 1, 'cpu': 2, 'memory_gib': 4}}},
                'load_durability': 'full',
                'eval_parameters': {'code': CODE, 'numExperiment': run, 'empty': ''},
            },
        },
        'hostsystem': {'RAM': 1024, 'CPU': 'Xeon', 'Cores': 8, 'node': 'node-a', 'disk': None,
                       'volume_size': '50G', 'pod_uid': uid, 'loading_timespans': {}},
        'sut': [{'RAM': 1024, 'node': 'node-a', 'pod_uid': uid}],
        'worker': {'worker': [{'RAM': 512, 'node': 'node-b', 'datadisk': 0}]},
        'monitoring': {'metrics': APPLICATION_METRICS},
        **extra,
    }


def _connections() -> list[dict]:
    reused = {'storage_reused': True,
              'volume_check': {'ddl': {'from_volume': {'engine': 'heap'}, 'differences': {},
                                       'assumed': ['fillfactor'], 'unknown': ['tablespace']},
                               'load': {'differences': {'indexing': ['Index', 'Checks']}}}}
    return [
        _connection(CONNECTIONS[0], 1, 'uid-1', loading_failed=['SUT restarted 1 time during loading'], **reused),
        # a new UID in the same repetition: the SUT pod was replaced
        _connection(CONNECTIONS[1], 1, 'uid-2', loading_failed=[]),
    ]


class _Evaluator:
    """Monitoring series per (metric, component), from the made-up result folder."""

    test_results_column = EvaluatorBase.test_results_column

    def __init__(self, path: str) -> None:
        self.path = path

    def get_monitoring_metric(self, metric: str, component: str) -> pd.DataFrame:
        if component == 'loading' and metric != 'pg_connections':
            return pd.DataFrame()
        if metric == 'total_cpu_util_s':
            # benchmarker of the first connection: no CPU, but its phase was too short to measure
            growth = {CONNECTIONS[0]: 0.0 if component == 'benchmarker' else 12.5, CONNECTIONS[1]: 30.25}
            return pd.DataFrame({c: [100.0, 100.0 + g] for c, g in growth.items()})
        if metric == 'pg_commits':
            return pd.DataFrame({c: [10.0, 10.0 + 7 * i] for i, c in enumerate(CONNECTIONS, 1)})
        return pd.DataFrame({c: [1.0 * i, 2.5 * i] for i, c in enumerate(CONNECTIONS, 1)})


def _result_folder(root: str) -> str:
    """Write the made-up result folder; return its path."""
    folder = Path(root) / CODE
    folder.mkdir()
    (folder / 'queries.config').write_text(repr(WORKLOAD))
    connections = _connections()
    (folder / 'connections.config').write_text(repr(connections))
    (folder / f'bexhoma-sut-postgresql-1-{CODE}-1-restarts.json').write_text(json.dumps({
        'bexhoma-sut-postgresql-1-abc': {'counts': '1 0', 'containers': {'dbms': 1, 'exporter': 0},
                                         'uid': 'uid-3'}}))
    windows = {('loading', CONNECTIONS[0]): 600, ('benchmarking', CONNECTIONS[0]): 600,
               ('benchmarker', CONNECTIONS[0]): 20, ('benchmarker', CONNECTIONS[1]): 600}
    for (component, connection), window in windows.items():
        (folder / missing_metrics.fetch_log_name(connection, component)).write_text(
            f"### python metrics.py\nInterval length {window}s\n")
    # a metric Prometheus returned nothing for, on the SUT during benchmarking
    (folder / missing_metrics.fetch_log_name(CONNECTIONS[0], 'benchmarking')).write_text(
        f"### python metrics.py\nInterval length 600s\nMetrics missing for Disk Reads for connection {CONNECTIONS[0]}\n")
    return str(folder)


def _experiment(root: str) -> ExperimentBase:
    experiment = ExperimentBase.__new__(ExperimentBase)
    experiment.results = ResultStore(experiment)
    experiment.main_loop = MainLoop(experiment)
    experiment.code = CODE
    experiment.path = _result_folder(root)
    experiment.appname = 'bexhoma'
    experiment.monitoring_active = True
    experiment.cluster = SimpleNamespace(
        monitor_cluster_active=False,
        config={'benchmarker': {'resultfolder': root},
                'credentials': {'k8s': {'monitor': {'scrape_interval': 30}}}})
    experiment.workload = {}
    experiment.evaluator = _Evaluator(experiment.path)
    experiment._test_results = []
    return experiment


def summarize() -> str:
    """The header, monitoring and application metrics as printed, then the tests recorded."""
    with tempfile.TemporaryDirectory() as root:
        experiment = _experiment(root)
        output = io.StringIO()
        with contextlib.redirect_stdout(output):
            header_sections, _, monitoring_applications = experiment.build_summary_header()
            render_stdout(header_sections)
            sections = experiment.build_summary_monitoring()
            application_metrics = build_application_metrics_section(monitoring_applications)
            render_stdout(sections + ([application_metrics] if application_metrics is not None else []))
        tests = "".join(f"{passed}: {label}\n" for passed, label in experiment._test_results)
        return output.getvalue() + "\n<<tests>>\n" + tests


class SummaryGoldenTest(unittest.TestCase):

    def test_header_monitoring_and_application_metrics_unchanged(self) -> None:
        text = summarize()
        if UPDATE:
            Path(SNAPSHOT).write_text(text, encoding='utf-8')
        self.assertEqual(text, Path(SNAPSHOT).read_text(encoding='utf-8'))

    def test_every_branch_is_reached(self) -> None:
        """The made-up folder still reaches what it was made for."""
        text = summarize()
        for part in ('### Workload', '* Error: missing round', '### Services', '  * sut 0', '  * worker 0',
                     '  * resources_total:', '  * load_durability: full', '  * eval_parameters',
                     '### Reused Storage', '### Data Parameters of Reused Volumes', '### Failed Loading',
                     '### SUT Container Restarts', '### SUT Pods Replaced', '### Monitoring', 'n/a',
                     '### Missing Monitoring Metrics', '### Application Metrics', '#### Benchmarking phase'):
            self.assertIn(part, text)


if __name__ == '__main__':
    unittest.main()
