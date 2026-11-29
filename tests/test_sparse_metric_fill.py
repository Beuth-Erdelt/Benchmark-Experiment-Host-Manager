"""
Metrics marked sparse in cluster.config: no data means 0.

DBMSBenchmarker stores a step without data as NaN. LogEvaluator.get_monitoring_metric()
reads those steps as 0 for sparse metrics and keeps them NaN for all others, whether
transform_monitoring_results() (-rp) or DBMSBenchmarker's metrics.evaluation.py in the
dashboard pod combined the files of the connections.

Run from the repository root: python -m unittest tests.test_sparse_metric_fill
"""
from __future__ import annotations

import math
import tempfile
import unittest
from pathlib import Path

import pandas as pd
from dbmsbenchmarker import monitor

from bexhoma.evaluators.logger import LogEvaluator
from bexhoma.monitoring_math import is_sparse

_METRICS = {
    'total_cpu_util': {'query': 'q', 'title': 'CPU'},
    'total_cpu_throttled': {'query': 'q', 'title': 'Throttling', 'sparse': True},
    'total_fs_read': {'query': 'q', 'title': 'FS read', 'sparse_components': ['loader']},
}


def _connection(name: str) -> dict:
    return {'name': name, 'monitoring': {'metrics': _METRICS, 'metrics_loader': _METRICS}}


class IsSparseTest(unittest.TestCase):

    def test_sparse_for_every_component(self) -> None:
        self.assertTrue(is_sparse(_connection('a'), 'total_cpu_throttled', 'loading'))

    def test_sparse_only_for_listed_components(self) -> None:
        self.assertTrue(is_sparse(_connection('a'), 'total_fs_read', 'loader'))
        self.assertFalse(is_sparse(_connection('a'), 'total_fs_read', 'loading'))

    def test_not_sparse(self) -> None:
        self.assertFalse(is_sparse(_connection('a'), 'total_cpu_util', 'loading'))
        self.assertFalse(is_sparse(_connection('a'), 'unknown', 'loading'))
        self.assertFalse(is_sparse({'name': 'a'}, 'total_cpu_throttled', 'loading'))

    def test_definition_only_in_a_job_query_set(self) -> None:
        connection = {'name': 'a', 'monitoring': {'metrics': {}, 'metrics_loader': _METRICS}}
        self.assertTrue(is_sparse(connection, 'total_cpu_throttled', 'loader'))


class ReadFillTest(unittest.TestCase):

    def _combined(self, metric: str, component: str) -> pd.DataFrame:
        with tempfile.TemporaryDirectory() as folder:
            (Path(folder) / 'connections.config').write_text(
                repr([_connection('a'), _connection('b')]), encoding='utf-8')
            for name, values in (('a', [1.0, math.nan, 3.0]), ('b', [math.nan, math.nan, math.nan])):
                monitor.metrics.saveMetricsDataframe(
                    f"{folder}/query_{component}_metric_{metric}_{name}.csv",
                    pd.DataFrame({metric: values}))
            evaluator = LogEvaluator.__new__(LogEvaluator)
            evaluator.path = folder
            evaluator.transform_monitoring_results(component=component)
            self.assertEqual(sorted(p.name for p in Path(folder).glob('query_*.csv')),
                             [f"query_{component}_metric_{metric}.csv"])
            return evaluator.get_monitoring_metric(metric=metric, component=component)

    def test_sparse_gaps_are_zero(self) -> None:
        df = self._combined('total_cpu_throttled', 'loading')
        self.assertEqual(df['a'].tolist(), [1.0, 0.0, 3.0])
        self.assertEqual(df['b'].tolist(), [0.0, 0.0, 0.0])

    def test_other_gaps_stay_missing(self) -> None:
        df = self._combined('total_cpu_util', 'loading')
        self.assertEqual(df['a'].tolist()[::2], [1.0, 3.0])
        self.assertTrue(math.isnan(df['a'].iloc[1]))
        self.assertTrue(df['b'].isna().all())

    def test_combined_file_of_the_dashboard_pod(self) -> None:
        # metrics.evaluation.py writes the combined file and keeps the per-connection files
        with tempfile.TemporaryDirectory() as folder:
            (Path(folder) / 'connections.config').write_text(
                repr([_connection('a'), _connection('b')]), encoding='utf-8')
            monitor.metrics.saveMetricsDataframe(
                f"{folder}/query_benchmarking_metric_total_cpu_throttled.csv",
                pd.DataFrame({'a': [1.0, math.nan], 'b': [math.nan, math.nan]}))
            evaluator = LogEvaluator.__new__(LogEvaluator)
            evaluator.path = folder
            df = evaluator.get_monitoring_metric(metric='total_cpu_throttled', component='benchmarking')
        self.assertEqual(df['a'].tolist(), [1.0, 0.0])
        self.assertEqual(df['b'].tolist(), [0.0, 0.0])

    def test_sparse_only_for_the_listed_component(self) -> None:
        self.assertEqual(self._combined('total_fs_read', 'loader')['a'].tolist(), [1.0, 0.0, 3.0])
        self.assertTrue(math.isnan(self._combined('total_fs_read', 'loading')['a'].iloc[1]))


if __name__ == '__main__':
    unittest.main()
