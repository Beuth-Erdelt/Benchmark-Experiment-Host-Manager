"""
Latency statistics of parallel pods in one row per phase.

Authors: Patrick K. Erdelt
Copyright (C) 2026 Patrick K. Erdelt
SPDX-License-Identifier: AGPL-3.0-or-later
See LICENSE for details.
"""
from __future__ import annotations

import math
import unittest

import pandas as pd

from bexhoma.benchmarks.benchbase.evaluator import BenchbaseEvaluator
from bexhoma.benchmarks.hammerdb.evaluator import HammerdbEvaluator
from bexhoma.benchmarks.ycsb.evaluator import YcsbEvaluator
from bexhoma.evaluators.pooling import min_of_active, weighted_mean

_IDENTITY = {
    'code': 1, 'phase': 'c-1-1', 'job': 'c-1-1-1', 'connection': 'c-1-1-1-1', 'configuration': 'c',
    'experiment_run': 1, 'client': 1, 'benchmark_run': 1, 'pod': 'aaaaa', 'pod_count': 2, 'threads': 2,
    'target': 0, 'SF': 1, 'workload': 'a', 'operations': 10, 'errors': 0, 'tenant_id': -1,
}


def _ycsb(operation: str, operations: int, avg: float, low: float, high: float) -> dict:
    row = {
        f'[{operation}].Operations': operations, f'[{operation}].AverageLatency(us)': avg,
        f'[{operation}].MinLatency(us)': low, f'[{operation}].MaxLatency(us)': high,
        f'[{operation}].95thPercentileLatency(us)': high, f'[{operation}].99thPercentileLatency(us)': high,
    }
    if not operation.endswith('FAILED') and operation != 'CLEANUP':
        row[f'[{operation}].Return=OK'] = operations
    return row


_OVERALL = {'[OVERALL].RunTime(ms)': 5.0, '[OVERALL].Throughput(ops/sec)': 2.0}


class HelperTest(unittest.TestCase):

    def test_weighted_mean(self) -> None:
        self.assertEqual(weighted_mean(pd.Series([10., 20.]), pd.Series([300, 100])), 12.5)

    def test_missing(self) -> None:
        self.assertTrue(math.isnan(weighted_mean(pd.Series([10., None]), pd.Series([1, 1]))))
        self.assertTrue(math.isnan(weighted_mean(pd.Series([10., 20.]), pd.Series([1, None]))))
        self.assertEqual(weighted_mean(pd.Series([10., None]), pd.Series([1, 0])), 10.)

    def test_no_operations(self) -> None:
        self.assertEqual(weighted_mean(pd.Series([0., 0.]), pd.Series([0, 0])), 0.)
        self.assertEqual(min_of_active(pd.Series([0., 0.]), pd.Series([0, 0])), 0.)


class YcsbTest(unittest.TestCase):

    def test_benchmarking(self) -> None:
        # only the first pod has failed reads: the other one's missing values are filled with 0
        df = pd.DataFrame([
            {**_IDENTITY, **_OVERALL, **_ycsb('READ', 300, 10., 2., 50.), **_ycsb('READ-FAILED', 4, 8., 6., 9.)},
            {**_IDENTITY, **_OVERALL, **_ycsb('READ', 100, 20., 3., 90.), **_ycsb('READ-FAILED', 0, 0., 0., 0.)},
        ])
        row = YcsbEvaluator.__new__(YcsbEvaluator).benchmarking_aggregate_by_parallel_pods(df).iloc[0]
        self.assertEqual(row['[READ].AverageLatency(us)'], 12.5)
        self.assertEqual(row['[READ].MinLatency(us)'], 2.)
        self.assertEqual(row['[READ].99thPercentileLatency(us)'], 90.)
        self.assertEqual(row['[READ-FAILED].AverageLatency(us)'], 8.)
        self.assertEqual(row['[READ-FAILED].MinLatency(us)'], 6.)

    def test_loading(self) -> None:
        df = pd.DataFrame([
            {**_IDENTITY, **_OVERALL, **_ycsb('CLEANUP', 1, 1., 1., 1.), **_ycsb('INSERT', 300, 10., 2., 50.)},
            {**_IDENTITY, **_OVERALL, **_ycsb('CLEANUP', 1, 3., 3., 3.), **_ycsb('INSERT', 100, 20., 3., 90.)},
        ])
        row = YcsbEvaluator.__new__(YcsbEvaluator).loading_aggregate_by_parallel_pods(df).iloc[0]
        self.assertEqual(row['[INSERT].AverageLatency(us)'], 12.5)
        self.assertEqual(row['[INSERT].95thPercentileLatency(us)'], 90.)
        self.assertEqual(row['[INSERT].99thPercentileLatency(us)'], 90.)
        self.assertEqual(row['[CLEANUP].99thPercentileLatency(us)'], 3.)


class HammerdbTest(unittest.TestCase):

    def _aggregate(self, *profiles: dict) -> pd.Series:
        common = {**_IDENTITY, 'iterations': 1, 'duration': 5, 'run': 0, 'threads_loading': 1,
                  'NOPM': 10, 'TPM': 20, 'efficiency': 0., 'dbms': 'PostgreSQL'}
        df = pd.DataFrame([{**common, **profile} for profile in profiles])
        return HammerdbEvaluator.__new__(HammerdbEvaluator).benchmarking_aggregate_by_parallel_pods(df).iloc[0]

    @staticmethod
    def _profile(calls: float, avg: float, low: float, high: float) -> dict:
        return {'CALLS': calls, 'MIN [ms]': low, 'AVG [ms]': avg, 'MAX [ms]': high, 'TOTAL [ms]': calls * avg,
                'P99 [ms]': high, 'P95 [ms]': high, 'P50 [ms]': avg}

    def test_time_profile(self) -> None:
        row = self._aggregate(self._profile(300., 10., 2., 50.), self._profile(100., 20., 3., 90.))
        self.assertEqual(row['MIN [ms]'], 2.)
        self.assertEqual(row['AVG [ms]'], 12.5)
        self.assertEqual(row['MAX [ms]'], 90.)
        self.assertEqual(row['CALLS'], 400.)
        self.assertEqual(row['TOTAL [ms]'], 5000.)

    def test_pod_without_profile(self) -> None:
        missing = dict.fromkeys(self._profile(1., 1., 1., 1.), float('nan'))
        row = self._aggregate(self._profile(300., 10., 2., 50.), missing)
        for column in missing:
            self.assertTrue(math.isnan(row[column]), column)


class BenchbaseTest(unittest.TestCase):
    AVERAGE = 'Latency Distribution.Average Latency (microseconds)'

    def _average(self, *pods: dict) -> float:
        prefix = 'Latency Distribution.'
        names = ['95th Percentile', 'Maximum', 'Median', 'Minimum', '25th Percentile', '90th Percentile',
                 '99th Percentile', '75th Percentile']
        common = {**_IDENTITY, 'duration': 5, 'bench': 'tpcc', 'profile': 'postgres', 'time': 5., 'warmup': 0.,
                  'batchsize': 1, 'scalefactor': 1, 'Current Timestamp (milliseconds)': '1',
                  'Benchmark Type': 'tpcc', 'isolation': 'x', 'DBMS Version': 'x', 'DBMS Type': 'x',
                  'Goodput (requests/second)': 1., 'efficiency': 0., 'child': 1,
                  **{f'{prefix}{name} Latency (microseconds)': 1. for name in names}}
        df = pd.DataFrame([{**common, **pod} for pod in pods])
        evaluator = BenchbaseEvaluator.__new__(BenchbaseEvaluator)
        return evaluator.benchmarking_aggregate_by_parallel_pods(df)[self.AVERAGE].iloc[0]

    def test_weighted_by_requests(self) -> None:
        self.assertEqual(self._average(
            {self.AVERAGE: 10., 'Throughput (requests/second)': 1., 'Measured Requests': 300},
            {self.AVERAGE: 20., 'Throughput (requests/second)': 1., 'Measured Requests': 100}), 12.5)

    def test_weighted_by_throughput_without_request_count(self) -> None:
        self.assertEqual(self._average(
            {self.AVERAGE: 10., 'Throughput (requests/second)': 3.},
            {self.AVERAGE: 20., 'Throughput (requests/second)': 1.}), 12.5)


if __name__ == '__main__':
    unittest.main()
