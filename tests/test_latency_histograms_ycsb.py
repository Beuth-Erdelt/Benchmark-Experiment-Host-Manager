"""
Pooled latency percentiles of YCSB: from the pod logs to the summary tables.

Authors: Patrick K. Erdelt
Copyright (C) 2026 Patrick K. Erdelt
SPDX-License-Identifier: AGPL-3.0-or-later
See LICENSE for details.
"""
from __future__ import annotations

import json
import os
import re
import tempfile
import unittest
from types import SimpleNamespace

from bexhoma.benchmarks.ycsb.benchmark import YCSB
from bexhoma.benchmarks.ycsb.evaluator import YcsbEvaluator
from bexhoma.evaluators.pooling import HISTOGRAM_MARKER, histogram_percentile

_IMAGES = os.path.join(os.path.dirname(__file__), '..', 'images', 'ycsb')
#: The slow pod runs few operations: the maximum of the pods' p99 is far from the pooled one.
_FAST = {100: 990, 200: 10}
_SLOW = {100: 5, 9000: 5}


def _log(child: int, operations: dict, histograms: bool = True, client: int = 1) -> str:
    """Log of a pod, reduced to what the evaluator reads."""
    lines = [f'BEXHOMA_CONNECTION:pg-1-{client}', 'BEXHOMA_CONFIGURATION:pg', 'SF:1', 'BEXHOMA_EXPERIMENT:1',
             'BEXHOMA_EXPERIMENT_RUN:1', f'BEXHOMA_CLIENT:{client}', 'BEXHOMA_BENCHMARK_RUN:1', 'YCSB_TARGET:0',
             'YCSB_THREADCOUNT:1', 'YCSB_WORKLOAD:a', 'YCSB_OPERATIONS:1000', f'BEXHOMA_CHILD:{child}',
             'BEXHOMA_NUM_PODS:2', '[OVERALL], RunTime(ms), 1000', '[OVERALL], Throughput(ops/sec), 10.0']
    block = []
    for operation, buckets in operations.items():
        count = sum(buckets.values())
        average = sum(value * n for value, n in buckets.items()) / count
        lines += [f'[{operation}], Operations, {count}', f'[{operation}], AverageLatency(us), {average}',
                  f'[{operation}], MinLatency(us), {min(buckets)}', f'[{operation}], MaxLatency(us), {max(buckets)}',
                  f'[{operation}], 95thPercentileLatency(us), {histogram_percentile(buckets, 950)}',
                  f'[{operation}], 99thPercentileLatency(us), {histogram_percentile(buckets, 990)}',
                  f'[{operation}], Return=OK, {count}']
        block.append(json.dumps({'tool': 'ycsb', 'operation': operation, 'unit': 'us', 'count': count,
                                 'buckets': buckets}))
    if histograms:
        lines += [HISTOGRAM_MARKER, *block, HISTOGRAM_MARKER]
    return '\n'.join(lines) + '\n'


class SummaryTest(unittest.TestCase):

    def _evaluate(self, *logs: str) -> YcsbEvaluator:
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        for number, log in enumerate(logs):
            for name in (f'bexhoma-benchmarker-pg-1-1-1-1-pod{number}.dbmsbenchmarker.log',
                         f'bexhoma-loading-pg-1-1-1-1-pod{number}.sensor.log'):
                with open(os.path.join(folder.name, name), 'w', encoding='utf-8') as f:
                    f.write(log)
        evaluator = YcsbEvaluator.__new__(YcsbEvaluator)
        evaluator.path, evaluator.workflow_errors, evaluator.benchmark_run = folder.name, {}, 1
        for phase, end, name in (('benchmarker', evaluator.end_benchmarking, evaluator._frame_name_benchmarking()),
                                 ('loading', evaluator.end_loading, evaluator._frame_name_loading())):
            end('pg-1-1-1-1')
            evaluator._collect_dfs(name, f'bexhoma-{phase}', '.log' + evaluator.FRAME_SUFFIX)
        return evaluator

    def test_p99_next_to_the_maximum(self) -> None:
        operations = {'READ': _FAST, 'INSERT': _FAST}, {'READ': _SLOW, 'INSERT': _SLOW}
        evaluator = self._evaluate(_log(1, operations[0]), _log(2, operations[1]))
        for name, column in (('get_summary_benchmark_per_phase', 'READ'),
                             ('get_summary_benchmark_per_phase_multitenant', 'READ'),
                             ('get_summary_loading_per_run', 'INSERT')):
            with self.subTest(name):
                df = getattr(evaluator, name)()
                self.assertEqual(len(df), 1)
                self.assertEqual(df[f'[{column}].99thPercentileLatency(us)'].iloc[0], 9000.)
                self.assertEqual(df[f'[{column}].pooled99thPercentileLatency(us)'].iloc[0], 200.)
                columns = list(df.columns)
                self.assertEqual(columns.index(f'[{column}].pooled99thPercentileLatency(us)'),
                                 columns.index(f'[{column}].99thPercentileLatency(us)') + 1)

    def test_all_percentiles(self) -> None:
        evaluator = self._evaluate(_log(1, {'READ': _FAST}), _log(2, {'READ': _SLOW}))
        df = evaluator.benchmarking_aggregate_by_parallel_pods(
            evaluator.benchmarking_set_datatypes(evaluator.get_df_benchmarking()))
        self.assertEqual([df[f'[READ].pooled{p}thPercentileLatency(us)'].iloc[0] for p in ('50', '95', '99', '99.9')],
                         [100., 100., 200., 9000.])

    def test_pod_without_histogram(self) -> None:
        # phase 1 lacks a histogram, phase 2 is complete
        evaluator = self._evaluate(
            _log(1, {'READ': _FAST, 'INSERT': _FAST}), _log(2, {'READ': _SLOW, 'INSERT': _SLOW}, histograms=False),
            _log(1, {'READ': _FAST, 'INSERT': _FAST}, client=2))
        for name in ('get_summary_benchmark_per_phase', 'get_summary_benchmark_per_phase_multitenant'):
            with self.subTest(name):
                df = getattr(evaluator, name)()
                self.assertEqual(df['[READ].pooled99thPercentileLatency(us)'].isna().tolist(), [True, False])
                self.assertEqual(df['[READ].99thPercentileLatency(us)'].iloc[0], 9000.)
        self.assertTrue(evaluator.get_summary_loading_per_run()['[INSERT].pooled99thPercentileLatency(us)'].isna().all())

        benchmark = YCSB()
        benchmark.evaluator = evaluator
        note = benchmark._results_notes(is_empty=False)
        self.assertIn('`pg-1-1-1-2`', note[0])
        self.assertNotIn('`pg-1-1-1-1`', note[0])
        section, _ = benchmark._show_loading_sections(SimpleNamespace(loading_is_active=lambda: True), False)
        self.assertEqual(section.children[1].lines, ['', *note])

    def test_logs_of_old_images(self) -> None:
        operations = {'READ': _FAST, 'INSERT': _FAST}
        evaluator = self._evaluate(*(_log(child, operations, histograms=False) for child in (1, 2)))
        for name in ('get_summary_benchmark_per_phase', 'get_summary_loading_per_run'):
            self.assertFalse([column for column in getattr(evaluator, name)().columns if 'pooled' in column])
        benchmark = YCSB()
        benchmark.evaluator = evaluator
        self.assertEqual(benchmark._results_notes(is_empty=False), [])


class ScriptTest(unittest.TestCase):

    def setUp(self) -> None:
        self.scripts = {}
        for name in ('benchmarker', 'generator'):
            with open(os.path.join(_IMAGES, name, f'{name}.sh'), encoding='utf-8') as f:
                self.scripts[name] = f.read()

    def test_every_ycsb_call_exports(self) -> None:
        for name, script in self.scripts.items():
            calls = re.findall(r'^ *time bin/ycsb .*$', script, re.MULTILINE)
            self.assertEqual(len(calls), 12, name)
            for call in calls:
                self.assertIn(' $YCSB_EXPORT_FLAGS', call, name)

    def test_both_images_print_the_same(self) -> None:
        blocks = [script[script.index('YCSB_EXPORT_FILE='):script.index('######################## Execute workload')]
                  for script in self.scripts.values()]
        self.assertEqual(blocks[0], blocks[1])

    def test_load_check_sees_the_results(self) -> None:
        script = self.scripts['generator']
        self.assertLess(script.index('print_ycsb_export | tee -a /tmp/ycsb_load.txt'), script.index('INSERTED='))


if __name__ == '__main__':
    unittest.main()
