"""Tests for goodput and efficiency of Benchbase runs with a warmup (-xwu).

Benchbase counts the transactions of the warmup in its goodput, so bexhoma shows neither
goodput nor the efficiency derived from it.

Authors: Patrick K. Erdelt
Copyright (C) 2026 Patrick K. Erdelt
SPDX-License-Identifier: AGPL-3.0-or-later
See LICENSE for details.
"""
from __future__ import annotations

from types import SimpleNamespace
import unittest

import pandas as pd

from bexhoma.benchmarks.benchbase.benchmark import Benchbase
from bexhoma.benchmarks.benchbase.evaluator import BenchbaseEvaluator
from tests.test_efficiency_test import _experiment, _labels

__all__ = []

GOODPUT = 'Goodput (requests/second)'
THROUGHPUT = 'Throughput (requests/second)'
PERCENTILES = ('Minimum', '25th Percentile', 'Median', 'Average', '75th Percentile',
               '90th Percentile', '95th Percentile', '99th Percentile', 'Maximum')


def _pods(warmups, tenants=None):
    """Raw per-pod rows of one phase, one pod per entry of ``warmups`` (None: column missing, as in old results)."""
    rows = []
    for child, warmup in enumerate(warmups, start=1):
        row = {'connection': f'postgresql-1-1-1-{child}', 'connection_pod': f'postgresql-1-1-1-1-{child}',
               'phase': 'postgresql-1-1-1', 'job': 'postgresql-1-1-1-1', 'configuration': 'PostgreSQL-1',
               'experiment_run': 1, 'client': 1, 'benchmark_run': 1, 'pod': str(child), 'pod_count': len(warmups),
               'bench': 'tpcc', 'profile': 'postgres', 'target': 0, 'time': 120, 'duration': 2, 'batchsize': 128,
               'sf': 4, 'SF': 4, 'num_errors': 0, 'errors': 0, 'scalefactor': 4, 'code': '1',
               'threads': 40 // len(warmups), 'child': child, 'Benchmark Type': 'tpcc', 'DBMS Type': 'POSTGRES',
               'DBMS Version': '18', 'isolation': 'TRANSACTION_READ_COMMITTED', 'Current Timestamp (milliseconds)': '0',
               'Final State': 'EXIT', 'Measured Requests': 1000,
               THROUGHPUT: 10., GOODPUT: 20., 'efficiency': 50.}
        row.update({f'Latency Distribution.{name} Latency (microseconds)': 1000. for name in PERCENTILES})
        if warmup is not None:
            row['warmup'] = warmup
        if tenants:
            row['tenant_id'] = tenants[child - 1]
        rows.append(row)
    return pd.DataFrame(rows)


def _typed(*args, **kwargs):
    return BenchbaseEvaluator.benchmarking_set_datatypes(None, _pods(*args, **kwargs))


def _aggregated(df, columns=None):
    return BenchbaseEvaluator.benchmarking_aggregate_by_parallel_pods(None, df, columns)


class GoodputWarmupTest(unittest.TestCase):
    """Goodput and efficiency are NaN with a warmup and unchanged without."""

    def test_pod_with_warmup(self):
        df = _typed(['60'])
        self.assertTrue(df[[GOODPUT, 'efficiency']].isna().all(axis=None))
        self.assertEqual(df[THROUGHPUT].iloc[0], 10.)

    def test_pods_without_warmup_keep_values(self):
        for warmup in ('0', None):
            with self.subTest(warmup=warmup):
                df = _typed([warmup, warmup])
                self.assertEqual(df[GOODPUT].tolist(), [20., 20.])
                phase = _aggregated(df).iloc[0]
                self.assertEqual(phase[GOODPUT], 40.)
                self.assertAlmostEqual(phase['efficiency'], 0.45 * 60 * 100 * 40 / 12.86 / 4)

    def test_phase_with_warmup(self):
        phase = _aggregated(_typed(['60', '60'])).iloc[0]
        self.assertTrue(pd.isna(phase[GOODPUT]))
        self.assertTrue(pd.isna(phase['efficiency']))
        self.assertEqual(phase[THROUGHPUT], 20.)

    def test_one_pod_with_warmup_empties_the_group(self):
        phase = _aggregated(_typed(['0', '60'])).iloc[0]
        self.assertTrue(pd.isna(phase[GOODPUT]))
        self.assertTrue(pd.isna(phase['efficiency']))

    def test_groups_are_independent(self):
        df = _aggregated(_typed(['0', '60'], tenants=[0, 1]), ['phase', 'tenant_id']).sort_values('tenant_id')
        self.assertEqual(df[GOODPUT].isna().tolist(), [False, True])


class GoodputWarmupReportTest(unittest.TestCase):
    """The report says why the values are missing and does not fail the efficiency test."""

    def _efficiency_labels(self, warmup, efficiency, keying="true"):
        exp = _experiment(BENCHBASE_KEY_AND_THINK=keying)
        evaluator = BenchbaseEvaluator.__new__(BenchbaseEvaluator)
        evaluator.get_df_benchmarking = lambda: _pods([warmup])
        df = pd.DataFrame({'threads': [40], THROUGHPUT: [10.], 'efficiency': [efficiency]})
        evaluator.record_tests(exp, pd.DataFrame(), df, {}, {})
        return _labels(exp)

    def test_efficiency_test_is_skipped(self):
        self.assertEqual(self._efficiency_labels('60', float('nan')),
                         [(None, "efficiency (not computed: goodput includes the warmup (-xwu))")])

    def test_efficiency_test_runs_without_warmup(self):
        self.assertEqual(self._efficiency_labels('0', 50.), [(True, "efficiency contains no 0 or NaN")])

    def test_missing_keying_is_named_first(self):
        self.assertIn("-xkey", self._efficiency_labels('60', float('nan'), keying="false")[0][1])

    def _notes(self, warmup):
        evaluator = SimpleNamespace(get_df_benchmarking=lambda: _pods([warmup]), rows_with_results=lambda df: df)
        return Benchbase._results_notes(SimpleNamespace(evaluator=evaluator), False)

    def test_note(self):
        self.assertTrue(any('-xwu' in line for line in self._notes('60')))
        self.assertFalse(any('-xwu' in line for line in self._notes('0')))
        self.assertFalse(any('-xwu' in line for line in self._notes(None)))


if __name__ == '__main__':
    unittest.main()
