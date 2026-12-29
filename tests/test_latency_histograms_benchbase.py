"""
Pooled latency percentiles of Benchbase: from the pod logs to the summary tables.

Authors: Patrick K. Erdelt
Copyright (C) 2026 Patrick K. Erdelt
SPDX-License-Identifier: AGPL-3.0-or-later
See LICENSE for details.
"""
from __future__ import annotations

import json
import os
import tempfile
import unittest
from collections import Counter

from bexhoma.benchmarks.benchbase.benchmark import Benchbase
from bexhoma.benchmarks.benchbase.evaluator import BenchbaseEvaluator
from bexhoma.evaluators.pooling import HISTOGRAM_MARKER, histogram_percentile

_SCRIPT = os.path.join(os.path.dirname(__file__), '..', 'images', 'benchbase', 'benchmarker.sh')
_MAX = 'Latency Distribution.95th Percentile Latency (microseconds)'
_POOLED = 'Latency Distribution.pooled 95th Percentile Latency (microseconds)'
#: The slow pod runs few transactions: the maximum of the pods' p95 is far from the pooled one.
_FAST = {'NewOrder': {100: 600}, 'Payment': {200: 400}}
_SLOW = {'NewOrder': {100: 5, 9000: 5}}


def _log(child: int, transactions: dict, histograms: bool = True, client: int = 1, result: bool = True,
         tenant: int | str = '') -> str:
    """Log of a pod, reduced to what the evaluator reads."""
    lines = [f'BEXHOMA_CONNECTION:pg-1-{client}', 'BEXHOMA_CONFIGURATION:pg', 'SF:1', 'BEXHOMA_EXPERIMENT:1',
             'BEXHOMA_EXPERIMENT_RUN:1', f'BEXHOMA_CLIENT:{client}', 'BEXHOMA_BENCHMARK_RUN:1', 'BEXHOMA_DURATION:10',
             'BENCHBASE_BENCH:tpcc', 'BENCHBASE_PROFILE:postgres', 'BENCHBASE_TARGET:unlimited', 'BENCHBASE_TIME:10',
             'BENCHBASE_BATCHSIZE:128', 'BENCHBASE_KEY_AND_THINK:false', f'BEXHOMA_CHILD:{child}',
             'BEXHOMA_NUM_PODS:2', f'BEXHOMA_TENANT_ID:{tenant}']
    if result:
        merged = sum((Counter(buckets) for buckets in transactions.values()), Counter())
        requests = sum(merged.values())
        latency = {f'{name} Latency (microseconds)': histogram_percentile(merged, per_mille) for name, per_mille in (
            ('25th Percentile', 250), ('Median', 500), ('75th Percentile', 750), ('90th Percentile', 900),
            ('95th Percentile', 950), ('99th Percentile', 990))}
        latency |= {'Minimum Latency (microseconds)': min(merged), 'Maximum Latency (microseconds)': max(merged),
                    'Average Latency (microseconds)': sum(value * n for value, n in merged.items()) / requests}
        lines += ['####BEXHOMA####', json.dumps({
            'Current Timestamp (milliseconds)': 1, 'Elapsed Time (nanoseconds)': 10_000_000_000,
            'DBMS Type': 'POSTGRES', 'DBMS Version': '18', 'Benchmark Type': 'tpcc', 'Measured Requests': requests,
            'isolation': 'x', 'scalefactor': '1', 'terminals': '1', 'Latency Distribution': latency,
            'Throughput (requests/second)': requests / 10, 'Goodput (requests/second)': requests / 10}),
            '####BEXHOMA####']
    if histograms:
        lines += [HISTOGRAM_MARKER, *(json.dumps({
            'tool': 'benchbase', 'operation': name, 'unit': 'us', 'count': sum(buckets.values()), 'buckets': buckets})
            for name, buckets in transactions.items()), HISTOGRAM_MARKER]
    return '\n'.join(lines) + '\n'


class SummaryTest(unittest.TestCase):

    def _evaluate(self, *logs: str) -> BenchbaseEvaluator:
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        for number, log in enumerate(logs):
            with open(os.path.join(folder.name, f'bexhoma-benchmarker-pg-1-1-1-1-pod{number}.dbmsbenchmarker.log'),
                      'w', encoding='utf-8') as f:
                f.write(log)
        evaluator = BenchbaseEvaluator.__new__(BenchbaseEvaluator)
        evaluator.path, evaluator.workflow_errors, evaluator.benchmark_run = folder.name, {}, 1
        evaluator.end_benchmarking('pg-1-1-1-1')
        evaluator._collect_dfs(evaluator._frame_name_benchmarking(), 'bexhoma-benchmarker',
                               '.log' + evaluator.FRAME_SUFFIX)
        return evaluator

    def _notes(self, evaluator: BenchbaseEvaluator) -> list[str]:
        benchmark = Benchbase()
        benchmark.evaluator = evaluator
        return benchmark._results_notes(is_empty=False)

    def test_p95_next_to_the_maximum(self) -> None:
        df = self._evaluate(_log(1, _FAST), _log(2, _SLOW)).get_summary_benchmark_per_phase()
        self.assertEqual((df[_MAX].iloc[0], df[_POOLED].iloc[0]), (9000., 200.))
        columns = list(df.columns)
        self.assertEqual(columns.index(_POOLED), columns.index(_MAX) + 1)

    def test_tenants(self) -> None:
        evaluator = self._evaluate(_log(1, _FAST, tenant=0), _log(2, _SLOW, tenant=1))
        df = evaluator.get_summary_benchmark_per_phase_multitenant().set_index('tenant_id')
        self.assertEqual(df[_POOLED].to_dict(), {0: 200., 1: 9000.})
        self.assertEqual(evaluator.get_summary_benchmark_per_phase()[_POOLED].tolist(), [200.])

    def test_all_percentiles(self) -> None:
        evaluator = self._evaluate(_log(1, _FAST), _log(2, _SLOW))
        df = evaluator.benchmarking_aggregate_by_parallel_pods(
            evaluator.benchmarking_set_datatypes(evaluator.get_df_benchmarking().fillna(0)))
        for name, expected in (('', [100., 200., 200., 9000.]), ('NewOrder.', [100., 100., 100., 9000.]),
                               ('Payment.', [200., 200., 200., 200.])):
            with self.subTest(name):
                self.assertEqual(
                    [df[f'Latency Distribution.{name}pooled {p}th Percentile Latency (microseconds)'].iloc[0]
                     for p in ('50', '95', '99', '99.9')], expected)

    def test_pod_without_histogram(self) -> None:
        # phase 1 lacks a histogram, phase 2 is complete
        evaluator = self._evaluate(_log(1, _FAST), _log(2, _SLOW, histograms=False), _log(1, _FAST, client=2))
        df = evaluator.get_summary_benchmark_per_phase()
        self.assertEqual(df[_POOLED].isna().tolist(), [True, False])
        self.assertEqual(df[_MAX].iloc[0], 9000.)
        note = self._notes(evaluator)
        self.assertIn('`pg-1-1-1-2`', note[0])
        self.assertNotIn('`pg-1-1-1-1`', note[0])

    def test_pod_without_result(self) -> None:
        # such a pod is left out of the whole table, so it does not empty the pooled percentiles
        evaluator = self._evaluate(_log(1, _FAST), _log(2, {}, histograms=False, result=False))
        self.assertEqual(evaluator.get_summary_benchmark_per_phase()[_POOLED].tolist(), [200.])
        self.assertEqual(self._notes(evaluator), [])

    def test_logs_of_old_images(self) -> None:
        evaluator = self._evaluate(*(_log(child, _FAST, histograms=False) for child in (1, 2)))
        columns = evaluator.get_summary_benchmark_per_phase().columns
        self.assertFalse([column for column in columns if 'pooled' in column])
        self.assertEqual(self._notes(evaluator), [])


class ScriptTest(unittest.TestCase):

    def test_histograms_after_the_measured_time(self) -> None:
        with open(_SCRIPT, encoding='utf-8') as f:
            script = f.read()
        self.assertGreater(script.index('\nprint_benchbase_histograms\n'), script.index('echo "BEXHOMA_END:'))


if __name__ == '__main__':
    unittest.main()
