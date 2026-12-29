"""
Metrics of all DBMS, when an experiment compares DBMS with different metrics (#1210).

The files of the connections were combined with the metrics of the first connection
only (-rp), and the table of application metrics showed those of the last one.

Authors: Patrick K. Erdelt
Copyright (C) 2026 Patrick K. Erdelt
SPDX-License-Identifier: AGPL-3.0-or-later
See LICENSE for details.
"""
from __future__ import annotations

import tempfile
import types
import unittest
from pathlib import Path

import pandas as pd
from dbmsbenchmarker import monitor

from bexhoma.evaluators.logger import LogEvaluator
from bexhoma.experiments.base import ExperimentBase


def _application(title: str, metric: str = 'gauge', active: bool = True) -> dict:
    return {'type': 'application', 'active': active, 'metric': metric, 'title': title, 'query': 'q'}


def _connection(name: str, metrics: dict) -> dict:
    return {'name': name, 'monitoring': {'metrics': metrics}}


_CPU = {'cpu': {'type': 'cluster', 'active': True, 'metric': 'gauge', 'title': 'CPU', 'query': 'q'}}


class MetricsOfAllDbmsTest(unittest.TestCase):

    def setUp(self) -> None:
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.folder = Path(folder.name)
        self.evaluator = LogEvaluator.__new__(LogEvaluator)
        self.evaluator.path = folder.name

    def _write(self, connections: list, files: dict) -> None:
        """connections.config, and per (metric, connection) the values of the component worker."""
        (self.folder / 'connections.config').write_text(repr(connections), encoding='utf-8')
        for (metric, connection), values in files.items():
            monitor.metrics.saveMetricsDataframe(
                f"{self.folder}/query_worker_metric_{metric}_{connection}.csv", pd.DataFrame({metric: values}))

    def _table(self, connections: list) -> pd.DataFrame | None:
        return ExperimentBase._application_metrics(
            types.SimpleNamespace(evaluator=self.evaluator), connections, 'worker')

    def test_all_metrics_are_combined(self) -> None:
        self._write([_connection('a', _CPU), _connection('b', {**_CPU, 's3': _application('S3')})],
                    {('cpu', 'a'): [1, 2], ('cpu', 'b'): [3, 4], ('s3', 'b'): [5, 6]})
        self.evaluator.transform_monitoring_results(component='worker')
        self.assertEqual(sorted(path.name for path in self.folder.glob('*.csv')),
                         ['query_worker_metric_cpu.csv', 'query_worker_metric_s3.csv'])
        self.assertEqual(self.evaluator.get_monitoring_metric('s3', 'worker').to_dict('list'), {'b': [5, 6]})

    def test_first_connection_without_monitoring(self) -> None:
        self._write([{'name': 'a'}, _connection('b', _CPU)], {})
        self.assertEqual(self.evaluator.get_monitoring_metrics(), ['cpu'])

    def test_application_metrics_of_each_dbms(self) -> None:
        connections = [_connection('a', {'x': _application('X'), 'both': _application('Both')}),
                       _connection('b', {'both': _application('Both'), 'y': _application('Y'),
                                         'off': _application('Off', active=False)})]
        self._write(connections, {('x', 'a'): [1, 2], ('both', 'a'): [3, 4], ('both', 'b'): [5, 6], ('y', 'b'): [7, 8]})
        self.evaluator.transform_monitoring_results(component='worker')
        table = self._table(connections)
        self.assertEqual(list(table.columns), ['X', 'Both', 'Y'])
        self.assertEqual(table['Both'].to_dict(), {'a': 4, 'b': 6})
        self.assertEqual(table['Y'].dropna().to_dict(), {'b': 8})

    def test_five_metrics_per_dbms(self) -> None:
        """Seven metrics of the first DBMS do not take the place of those of the second."""
        connections = [_connection(name, {f'{name}{i}': _application(f'{name}{i}') for i in range(7)})
                       for name in ('a', 'b')]
        self._write(connections, {(f'{name}{i}', name): [i] for name in ('a', 'b') for i in range(7)})
        self.evaluator.transform_monitoring_results(component='worker')
        self.assertEqual(list(self._table(connections).columns),
                         [f'{name}{i}' for name in ('a', 'b') for i in range(5)])

    def test_no_application_metrics(self) -> None:
        self._write([_connection('a', _CPU)], {('cpu', 'a'): [1]})
        self.evaluator.transform_monitoring_results(component='worker')
        self.assertIsNone(self._table([_connection('a', _CPU), {'name': 'b'}]))


if __name__ == '__main__':
    unittest.main()