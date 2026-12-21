"""
Evaluators on results that lack an optional part of a run (#1080).

The collector notebooks broke on such results, which are valid runs:

* Benchbase without status lines (``-xli 0``, the default): no per-second time series;
* HammerDB without time profile: no latency columns;
* YCSB without loading phase (the data was already there): no loading logs.

Authors: Patrick K. Erdelt
Copyright (C) 2026 Patrick K. Erdelt
SPDX-License-Identifier: AGPL-3.0-or-later
See LICENSE for details.
"""
from __future__ import annotations

import os
import tempfile
import unittest
from unittest import mock

import pandas as pd

from bexhoma.benchmarks.benchbase.evaluator import BenchbaseEvaluator
from bexhoma.benchmarks.hammerdb.evaluator import HammerdbEvaluator
from bexhoma.benchmarks.ycsb.evaluator import YcsbEvaluator

# a Benchbase status line, as written with --interval-monitor
_STATUS = ("[INFO ] 2026-12-04 23:22:33,353 [Thread-160]  com.oltpbenchmark.api.collectors."
           "monitoring.DatabaseMonitor run - Throughput: 13468.8 txn/sec\n")


def _evaluator(cls, path: str = ""):
    evaluator = object.__new__(cls)
    evaluator.path = path
    return evaluator


class BenchbaseWithoutStatusLinesTest(unittest.TestCase):
    """A log without status lines adds nothing to the time series, and raises nothing."""

    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)

    def _write(self, pod: str, text: str) -> None:
        filename = os.path.join(self.tmp.name, f"bexhoma-benchmarker-postgresql-1-123-1-1-1-{pod}.log")
        with open(filename, "w") as f:
            f.write(text)

    def test_no_status_lines(self) -> None:
        self._write("aaaaa", "no status line\n")
        evaluator = _evaluator(BenchbaseEvaluator, self.tmp.name)
        self.assertTrue(evaluator.benchmark_logs_to_timeseries_df(["aaaaa"]).empty)
        self.assertEqual(evaluator.benchmark_logs_to_timeseries_df(["aaaaa"], aggregate=False), [])

    def test_pod_without_status_lines_is_skipped(self) -> None:
        self._write("aaaaa", _STATUS)
        self._write("bbbbb", "no status line\n")
        df = _evaluator(BenchbaseEvaluator, self.tmp.name).benchmark_logs_to_timeseries_df(["aaaaa", "bbbbb"])
        self.assertEqual(df["throughput"].tolist(), [13468.8])


class HammerdbWithoutTimeProfileTest(unittest.TestCase):
    """Without latency columns, the aggregation keeps the same identity columns."""

    def test_connection_kept(self) -> None:
        row = {
            'configuration': 'PostgreSQL-1', 'experiment_run': 1, 'phase': 'PostgreSQL-1-1-1',
            'job': 'PostgreSQL-1-1-1-1', 'connection': 'PostgreSQL-1-1-1-1-1', 'code': '123',
            'client': 1, 'benchmark_run': 1, 'pod': 'aaaaa', 'pod_count': 1, 'iterations': 1,
            'duration': 5, 'SF': 16, 'run': 1, 'errors': 0, 'threads_loading': 16, 'threads': 16,
            'NOPM': 1000.0, 'TPM': 2000.0, 'efficiency': 0, 'dbms': 'PostgreSQL', 'tenant_id': 0,
        }
        df = _evaluator(HammerdbEvaluator).benchmarking_aggregate_by_parallel_pods(pd.DataFrame([row]))
        self.assertIn('connection', df.columns)
        self.assertEqual(df['connection'].iloc[0], 'PostgreSQL-1-1-1-1-1')


class YcsbWithoutLoadingTest(unittest.TestCase):
    """Without loading logs, the loading tables are empty."""

    def test_empty(self) -> None:
        evaluator = _evaluator(YcsbEvaluator)
        with mock.patch.object(YcsbEvaluator, 'get_df_loading', return_value=pd.DataFrame()):
            self.assertTrue(evaluator.get_loading_per_connection().empty)
            self.assertTrue(evaluator.get_loading_per_run().empty)


if __name__ == "__main__":
    unittest.main()
