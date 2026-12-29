"""
Pooled latency percentiles of the hardware tools: from the pod logs to the summary tables.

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

from bexhoma.benchmarks.hardware.benchmark import Hardware
from bexhoma.benchmarks.hardware.evaluator import HardwareEvaluator
from bexhoma.evaluators.pooling import HISTOGRAM_MARKER, histogram_percentile

#: Nanoseconds. The slow pod runs few I/Os: the maximum of the pods' p99 is far from the pooled one.
_FAST = {1_000_000: 990, 2_000_000: 10}
_SLOW = {1_000_000: 5, 90_000_000: 5}
_MAX = 'hardware_fio_{}_lat_p99_ms'
_POOLED = 'hardware_fio_{}_lat_pooled_{}_ms'


def _log(child: int, directions: dict, histograms: bool = True, client: int = 1, tool: str = 'fio',
         tenant: int | str = '') -> str:
    """Log of a pod, reduced to what the evaluator reads."""
    lines = [f'BEXHOMA_CONNECTION:hw-1-1-{client}-1', 'BEXHOMA_CONFIGURATION:hw-1', 'BEXHOMA_EXPERIMENT:1',
             'BEXHOMA_EXPERIMENT_RUN:1', f'BEXHOMA_CLIENT:{client}', 'BEXHOMA_BENCHMARK_RUN:1',
             f'BEXHOMA_CHILD:{child}', 'BEXHOMA_NUM_PODS:2', f'BEXHOMA_TENANT_ID:{tenant}', f'HARDWARE_TYPE:{tool}']
    if tool == 'netperf':
        lines.append('HARDWARE_NETPERF_TRANSACTION_RATE:100')
    for direction, buckets in directions.items():
        lines += [f'HARDWARE_FIO_{direction.upper()}_IOPS:{sum(buckets.values())}',
                  f'HARDWARE_FIO_{direction.upper()}_LAT_P99_MS:{histogram_percentile(buckets, 990) / 1e6}']
    if histograms:
        lines += [HISTOGRAM_MARKER, *(json.dumps({
            'tool': 'fio', 'operation': direction, 'unit': 'ns', 'count': sum(buckets.values()), 'buckets': buckets})
            for direction, buckets in directions.items()), HISTOGRAM_MARKER]
    return '\n'.join(lines) + '\n'


def _log_of(tool: str, child: int, values: dict, histograms: list[tuple]) -> str:
    """Log of a pod of another tool: its result lines, and (tool, operation, unit, buckets) per histogram."""
    lines = [*(f'HARDWARE_{key}:{value}' for key, value in values.items()), HISTOGRAM_MARKER]
    for name, operation, unit, buckets in histograms:
        lines.append(json.dumps({'tool': name, 'operation': operation, 'unit': unit,
                                 'count': sum(buckets.values()), 'buckets': buckets}))
    return _log(child, {}, histograms=False, tool=tool) + '\n'.join([*lines, HISTOGRAM_MARKER]) + '\n'


class SummaryTest(unittest.TestCase):

    def _evaluate(self, *logs: str) -> HardwareEvaluator:
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        for number, log in enumerate(logs):
            with open(os.path.join(folder.name, f'bexhoma-benchmarker-hw-1-1-1-1-pod{number}.dbmsbenchmarker.log'),
                      'w', encoding='utf-8') as f:
                f.write(log)
        evaluator = HardwareEvaluator.__new__(HardwareEvaluator)
        evaluator.path, evaluator.workflow_errors, evaluator.benchmark_run = folder.name, {}, 1
        evaluator.end_benchmarking('hw-1-1-1-1')
        evaluator._collect_dfs(evaluator._frame_name_benchmarking(), 'bexhoma-benchmarker',
                               '.log' + evaluator.FRAME_SUFFIX)
        return evaluator

    def _notes(self, evaluator: HardwareEvaluator) -> list[str]:
        benchmark = Hardware()
        benchmark.evaluator = evaluator
        return benchmark._results_notes(is_empty=False)

    def test_read_and_write(self) -> None:
        evaluator = self._evaluate(_log(1, {'read': _FAST, 'write': _SLOW}), _log(2, {'read': _SLOW, 'write': _SLOW}))
        df = evaluator.get_summary_benchmark_per_phase()
        self.assertEqual([df[_MAX.format(direction)].iloc[0] for direction in ('read', 'write')], [90., 90.])
        self.assertEqual([df[_POOLED.format(direction, 'p99')].iloc[0] for direction in ('read', 'write')], [2., 90.])

    def test_all_percentiles(self) -> None:
        evaluator = self._evaluate(_log(1, {'read': _FAST}), _log(2, {'read': _SLOW}))
        df = evaluator.benchmarking_aggregate_by_parallel_pods(
            evaluator.benchmarking_set_datatypes(evaluator.get_df_benchmarking()))
        self.assertEqual([df[_POOLED.format('read', label)].iloc[0] for label in ('p50', 'p95', 'p99', 'p999')],
                         [1., 1., 2., 90.])
        self.assertTrue(df[_POOLED.format('write', 'p99')].isna().all())

    def test_tenants(self) -> None:
        evaluator = self._evaluate(_log(1, {'read': _FAST}, tenant=0), _log(1, {'read': _SLOW}, tenant=1))
        df = evaluator.get_summary_benchmark_per_phase_multitenant().set_index('tenant_id')
        self.assertEqual(df[_POOLED.format('read', 'p99')].to_dict(), {0: 1., 1: 90.})

    def test_pod_without_histogram(self) -> None:
        # phase 1 lacks a histogram, phase 2 is complete
        evaluator = self._evaluate(_log(1, {'read': _FAST}), _log(2, {'read': _SLOW}, histograms=False),
                                   _log(1, {'read': _FAST}, client=2))
        df = evaluator.get_summary_benchmark_per_phase()
        self.assertEqual(df[_POOLED.format('read', 'p99')].isna().tolist(), [True, False])
        self.assertEqual(df[_MAX.format('read')].iloc[0], 90.)
        note = self._notes(evaluator)
        self.assertIn('`hw-1-1-1-1-2`', note[0])
        self.assertNotIn('`hw-1-1-1-1-1`', note[0])

    def test_other_tools_need_no_histogram(self) -> None:
        # an experiment can mix tools
        evaluator = self._evaluate(_log(1, {'read': _FAST}), _log(1, {}, histograms=False, client=2, tool='netperf'))
        self.assertEqual(self._notes(evaluator), [])
        df = evaluator.get_summary_benchmark_per_phase()
        self.assertEqual(df[_POOLED.format('read', 'p99')].iloc[0], 1.)

    def test_rank_is_rounded_up_as_in_fio(self) -> None:
        # 160 I/Os: the rank of p99 is 158.4
        df = self._evaluate(_log(1, {'read': {1_000_000: 158, 5_000_000: 2}})).get_summary_benchmark_per_phase()
        self.assertEqual(df[_POOLED.format('read', 'p99')].iloc[0], 5.)

    def test_sysbench(self) -> None:
        # milliseconds; 31 events: the rank of p95 is 29.45, which sysbench rounds down
        df = self._evaluate(
            _log_of('sysbench', 1, {'SYSBENCH_CPU_LAT_P95_MS': 1.0}, [('sysbench', 'cpu', 'ms', {'0.997': 28})]),
            _log_of('sysbench', 2, {'SYSBENCH_CPU_LAT_P95_MS': 7.0},
                    [('sysbench', 'cpu', 'ms', {'2.507': 1, '7.0': 2})])).get_summary_benchmark_per_phase()
        self.assertEqual(df['hardware_sysbench_cpu_lat_p95_ms'].iloc[0], 7.)
        self.assertEqual(df['hardware_sysbench_cpu_lat_pooled_p95_ms'].iloc[0], 2.51)
        self.assertFalse([column for column in df.columns if 'fio' in column])

    def test_s3(self) -> None:
        # microseconds; 160 requests: the rank of p99 is 158.4, which elbencho rounds up
        def pod(child: int, put: dict) -> str:
            return _log_of('s3', child, {'S3_PUT_LAT_P99_MS': histogram_percentile(put, 990) / 1e3},
                           [('elbencho', 'PUT', 'us', put), ('elbencho', 'LIST', 'us', {2368: 1})])
        df = self._evaluate(pod(1, {1000: 150}), pod(2, {1000: 8, 5000: 1, 90000: 1})).get_summary_benchmark_per_phase()
        self.assertEqual(df['hardware_s3_put_lat_p99_ms'].iloc[0], 90.)
        self.assertEqual(df['hardware_s3_put_lat_pooled_p99_ms'].iloc[0], 5.)
        self.assertEqual(df['hardware_s3_list_lat_pooled_p99_ms'].iloc[0], 2.37)
        columns = list(df.columns)
        self.assertEqual(columns.index('hardware_s3_put_lat_pooled_p99_ms'),
                         columns.index('hardware_s3_put_lat_p99_ms') + 1)

    def test_sockperf(self) -> None:
        # nanoseconds; 160 messages: the rank of p99 is 158.4, which sockperf rounds to the nearest
        def pod(child: int, average: float, rate: float, buckets: dict) -> str:
            return _log_of('sockperf', child, {
                'SOCKPERF_LATENCY_AVG_MS': average, 'SOCKPERF_MSG_RATE_PER_SEC': rate,
                'SOCKPERF_LATENCY_P99_MS': histogram_percentile(buckets, 990) / 1e6},
                [('sockperf', 'message', 'ns', buckets)])
        df = self._evaluate(pod(1, 1., 300, {1_000_000: 150}), pod(2, 5., 100, {1_000_000: 8, 9_000_000: 2}),
                            ).get_summary_benchmark_per_phase()
        self.assertEqual(df['hardware_sockperf_latency_p99_ms'].iloc[0], 9.)
        self.assertEqual(df['hardware_sockperf_latency_pooled_p99_ms'].iloc[0], 1.)
        self.assertEqual(df['hardware_sockperf_latency_pooled_p999_ms'].iloc[0], 9.)
        self.assertEqual(df['hardware_sockperf_latency_avg_ms'].iloc[0], 2.)

    def test_average_of_netperf(self) -> None:
        # the third pod failed: its 0 is no latency
        df = self._evaluate(*(
            _log(child, {}, histograms=False).replace('HARDWARE_TYPE:fio', 'HARDWARE_TYPE:netperf')
            + f'HARDWARE_NETPERF_TRANSACTION_RATE:{rate}\nHARDWARE_NETPERF_LATENCY_AVG_MS:{average}\n'
            for child, rate, average in ((1, 300, 1.), (2, 100, 5.), (3, 0, 0.)))).get_summary_benchmark_per_phase()
        self.assertEqual(df['hardware_netperf_latency_avg_ms'].iloc[0], 2.)
        self.assertFalse([column for column in df.columns if 'pooled' in column])

    def test_logs_of_old_images(self) -> None:
        evaluator = self._evaluate(*(_log(child, {'read': _FAST}, histograms=False) for child in (1, 2)))
        columns = evaluator.get_summary_benchmark_per_phase().columns
        self.assertFalse([column for column in columns if 'pooled' in column])
        self.assertEqual(self._notes(evaluator), [])


if __name__ == '__main__':
    unittest.main()
