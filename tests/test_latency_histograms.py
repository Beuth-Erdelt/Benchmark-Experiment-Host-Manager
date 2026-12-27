"""
Latency histograms of parallel pods: read from the pod log, added, percentiles over all operations.

Authors: Patrick K. Erdelt
Copyright (C) 2026 Patrick K. Erdelt
SPDX-License-Identifier: AGPL-3.0-or-later
See LICENSE for details.
"""
from __future__ import annotations

import json
import math
import os
import random
import tempfile
import time
import unittest
from collections import Counter

import pandas as pd

from bexhoma.evaluators.logger import LogEvaluator
from bexhoma.evaluators.pooling import (HISTOGRAM_COLUMN, HISTOGRAM_MARKER, PERCENTILES, histogram_percentile,
                                        histograms_to_json, pooled_percentiles, read_histograms)


def _line(buckets: dict, operation: str = 'READ', unit: str = 'us', count: int | None = None) -> str:
    return json.dumps({'tool': 'ycsb', 'operation': operation, 'unit': unit,
                       'count': sum(buckets.values()) if count is None else count, 'buckets': buckets})


def _log(*lines: str) -> str:
    return '\n'.join(['before', HISTOGRAM_MARKER, *lines, HISTOGRAM_MARKER, 'after', ''])


def _column(*logs: str) -> pd.Series:
    return pd.Series([histograms_to_json(read_histograms(log)) for log in logs])


def _rank_value(values: list, per_mille: int) -> float:
    return sorted(values)[max((len(values) * per_mille + 500) // 1000, 1) - 1]


class ReadTest(unittest.TestCase):

    def test_block(self) -> None:
        histograms = read_histograms(_log(_line({250: 2, 1003: 1}), 'real\t0m1s', _line({7: 1}, 'UPDATE')))
        self.assertEqual(histograms['READ'], {'tool': 'ycsb', 'unit': 'us', 'buckets': {250.: 2, 1003.: 1}})
        self.assertEqual(list(histograms), ['READ', 'UPDATE'])

    def test_no_operations(self) -> None:
        self.assertEqual(read_histograms(_log()), {})

    def test_unusable(self) -> None:
        line = _line({250: 2})
        for name, log in {
            'no block': 'before\nafter\n',
            'cut block': f'{HISTOGRAM_MARKER}\n{line}\n',
            'cut line': _log(line[:-5]),
            'wrong count': _log(_line({250: 2}, count=3)),
            'missing field': _log('{"operation": "READ"}'),
        }.items():
            with self.subTest(name):
                self.assertIsNone(read_histograms(log))


class PercentileTest(unittest.TestCase):

    def test_equals_percentiles_of_all_operations(self) -> None:
        rng = random.Random(1)
        # unequal pods: the maximum of the pods' percentiles is far from the pooled one
        pods = [[int(rng.lognormvariate(6, 0.5)) for _ in range(20000)],
                [int(rng.lognormvariate(8, 0.8)) for _ in range(500)]]
        pooled = pooled_percentiles(_column(*(_log(_line(Counter(pod))) for pod in pods)))['READ']
        for label, per_mille in PERCENTILES.items():
            with self.subTest(label):
                per_pod = [_rank_value(pod, per_mille) for pod in pods]
                self.assertEqual(pooled[label], _rank_value(pods[0] + pods[1], per_mille))
                self.assertTrue(min(per_pod) <= pooled[label] < max(per_pod))

    def test_rank_is_rounded_to_nearest(self) -> None:
        # as HdrHistogram 2.1.4: rank 0.95 * 9 = 8.55 -> 9, 0.95 * 11 = 10.45 -> 10
        self.assertEqual(histogram_percentile({i: 1 for i in range(1, 10)}, 950), 9)
        self.assertEqual(histogram_percentile({i: 1 for i in range(1, 12)}, 950), 10)
        self.assertEqual(histogram_percentile({5: 1}, 1), 5)
        self.assertTrue(math.isnan(histogram_percentile({}, 990)))

    def test_values_are_sorted_as_numbers(self) -> None:
        self.assertEqual(pooled_percentiles(_column(_log(_line({1000: 1, 90: 9}))))['READ']['p50'], 90.)


class PoolTest(unittest.TestCase):

    def test_operation_in_one_pod_only(self) -> None:
        pooled = pooled_percentiles(_column(_log(_line({10: 1}), _line({7: 1}, 'READ-FAILED')), _log(_line({20: 3}))))
        self.assertEqual(pooled['READ']['p50'], 20.)
        self.assertEqual(pooled['READ-FAILED']['p50'], 7.)

    def test_pod_without_histogram(self) -> None:
        column = _column(_log(_line({10: 1})))
        for missing in (None, float('nan'), 0, ''):
            with self.subTest(missing):
                self.assertIsNone(pooled_percentiles(pd.Series([column.iloc[0], missing], dtype=object)))
        self.assertIsNone(pooled_percentiles(pd.Series(dtype=object)))

    def test_different_units(self) -> None:
        self.assertIsNone(pooled_percentiles(_column(_log(_line({10: 1})), _log(_line({10: 1}, unit='ns')))))


class _Evaluator(LogEvaluator):
    def log_to_df(self, filename):
        return pd.DataFrame([{'connection': filename[-len('a.dbmsbenchmarker.log')], 'phase': 'p'}])

    log_to_df_loading = log_to_df


class KnownErrorsTest(unittest.TestCase):

    def _errors(self, log: str) -> dict:
        with tempfile.TemporaryDirectory() as folder:
            filename = os.path.join(folder, 'pod.log')
            with open(filename, 'w') as f:
                f.write(log)
            evaluator = LogEvaluator.__new__(LogEvaluator)
            evaluator.workflow_errors = {}
            evaluator.log_to_df(filename)
            return evaluator.workflow_errors.get(filename, {})

    def test_histogram_does_not_slow_down_the_search(self) -> None:
        message = 'Temporary failure in name resolution'
        log = _log(_line(dict.fromkeys(range(100000, 120000), 1)))
        start = time.perf_counter()
        self.assertEqual(self._errors(log), {})
        self.assertEqual(self._errors(f'{log}host a: {message}\nhost b: {message}\n'),
                         {message: ['host a: ', 'host b: ']})
        self.assertLess(time.perf_counter() - start, 5)


class ResultFolderTest(unittest.TestCase):
    """The histograms reach the DataFrame of all pods through the Parquet files."""

    def _frame(self, phase: str, suffix: str, *logs: str) -> pd.DataFrame:
        with tempfile.TemporaryDirectory() as folder:
            for pod, log in zip('ab', logs):
                with open(os.path.join(folder, f'bexhoma-{phase}-x-{pod}.{suffix}.log'), 'w') as f:
                    f.write(log)
            evaluator = _Evaluator.__new__(_Evaluator)
            evaluator.path, evaluator.workflow_errors = folder, {}
            getattr(evaluator, 'end_benchmarking' if phase == 'benchmarker' else 'end_loading')('x')
            evaluator._collect_dfs('all.parquet', f'bexhoma-{phase}', '.log' + evaluator.FRAME_SUFFIX)
            return pd.read_parquet(os.path.join(folder, 'all.parquet'))

    def test_benchmarking_and_loading(self) -> None:
        # _Evaluator takes the pod from a fixed position, so the suffix of loading logs gives another name
        for phase, suffix in (('benchmarker', 'dbmsbenchmarker'), ('loading', 'sensor')):
            with self.subTest(phase):
                df = self._frame(phase, suffix, _log(_line({10: 1})), _log(_line({20: 3})))
                self.assertEqual(pooled_percentiles(df[HISTOGRAM_COLUMN])['READ']['p50'], 20.)

    def test_one_pod_without_block(self) -> None:
        df = self._frame('benchmarker', 'dbmsbenchmarker', _log(_line({10: 1})), 'no block\n')
        self.assertEqual(len(df), 2)
        self.assertIsNone(pooled_percentiles(df[HISTOGRAM_COLUMN]))

    def test_logs_of_old_images(self) -> None:
        df = self._frame('benchmarker', 'dbmsbenchmarker', 'no block\n', 'no block\n')
        self.assertEqual(sorted(df.columns), ['connection', 'missing_dfs', 'phase'])


if __name__ == '__main__':
    unittest.main()
