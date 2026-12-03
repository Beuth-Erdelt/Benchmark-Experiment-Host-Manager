"""Tests for reading the Benchbase summary between the ####BEXHOMA#### markers.

The pod log merges stdout and stderr, so the real/user/sys lines of time can
land inside the result block. The summary must still be read.

Authors: Patrick K. Erdelt
Copyright (C) 2026 Patrick K. Erdelt
SPDX-License-Identifier: AGPL-3.0-or-later
See LICENSE for details.
"""
from __future__ import annotations

import os
import tempfile
import unittest

from bexhoma.benchmarks.benchbase.evaluator import BenchbaseEvaluator, summary_json_from_block

__all__ = []

SUMMARY = ('{\n "Start timestamp (milliseconds)": 1796244971636,\n'
           ' "Throughput (requests/second)": 2028.0,\n'
           ' "Goodput (requests/second)": 467.7\n}\n')

TIME_LINES = 'real\t10m4.650s\nuser\t5m51.954s\nsys\t256m12.158s\n'

FOOTER = ('Benchmarking done\nBEXHOMA_DURATION:605\nBEXHOMA_CONNECTION:postgresql-1-1-1-1\n'
          'BEXHOMA_EXPERIMENT:1796244662\nBEXHOMA_EXPERIMENT_RUN:1\nBEXHOMA_CONFIGURATION:PostgreSQL-1\n'
          'BEXHOMA_CLIENT:1\nBEXHOMA_BENCHMARK_RUN:1\nSF:16\nBEXHOMA_CHILD:1\nBEXHOMA_NUM_PODS:1\n'
          'BENCHBASE_BENCH:tpcc\nBENCHBASE_PROFILE:postgres\nBENCHBASE_TARGET:16384\nBENCHBASE_TIME:600\n'
          'BENCHBASE_TERMINALS:32\nBENCHBASE_BATCHSIZE:128\nBENCHBASE_KEY_AND_THINK:false\n'
          'BEXHOMA_TENANT_ID:0\n')


class TestSummaryJsonFromBlock(unittest.TestCase):

    def test_plain_block(self):
        self.assertEqual(summary_json_from_block('\n' + SUMMARY)['Throughput (requests/second)'], 2028.0)

    def test_time_lines_before_json(self):
        self.assertEqual(summary_json_from_block('\n' + TIME_LINES + SUMMARY)['Goodput (requests/second)'], 467.7)

    def test_time_lines_after_json(self):
        self.assertEqual(summary_json_from_block('\n' + SUMMARY + TIME_LINES)['Goodput (requests/second)'], 467.7)

    def test_no_json(self):
        with self.assertRaises(ValueError):
            summary_json_from_block('\n' + TIME_LINES)


class TestLogToDf(unittest.TestCase):

    def test_result_read_with_time_lines_inside_block(self):
        log = '####BEXHOMA####\n' + TIME_LINES + SUMMARY + '####BEXHOMA####\n' + FOOTER
        with tempfile.TemporaryDirectory() as folder:
            filename = os.path.join(folder, 'bexhoma-benchmarker-postgresql-1-1796244662-1-1-1-rz5m6.dbmsbenchmarker.log')
            with open(filename, 'w') as f:
                f.write(log)
            evaluator = BenchbaseEvaluator.__new__(BenchbaseEvaluator)
            evaluator.workflow_errors = {}
            df = evaluator.log_to_df(filename)
        self.assertEqual(df['Throughput (requests/second)'].iloc[0], 2028.0)
        self.assertEqual(df['connection'].iloc[0], 'postgresql-1-1-1-1-1')


if __name__ == '__main__':
    unittest.main()
