"""
Tests of the S3 benchmark of the hardware target: ``hardware.py -xht s3`` (#1069).

Covers the sweep and its checks, that only this tool gets a bucket, and the way of the results from the
log of ``run_s3.sh`` into the summary.

Authors: Patrick K. Erdelt
Copyright (C) 2026 Patrick K. Erdelt
SPDX-License-Identifier: AGPL-3.0-or-later
See LICENSE for details.
"""
import os
import re
import tempfile
import types
import unittest
from unittest import mock

import pandas as pd

from bexhoma.benchmarks.hardware import cli
from bexhoma.benchmarks.hardware.evaluator import _KEYS_TYPE_PARAMETERS, _KEYS_TYPE_RESULTS, HardwareEvaluator

_REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_SCRIPT = os.path.join(_REPO, 'images', 'hardware', 'benchmarker', 'run_s3.sh')


def log_of_pod(child: int, **results) -> str:
    """The lines of a benchmarker pod that the evaluator reads."""
    values = {'BEXHOMA_CONNECTION': 'Hardware-1-1-1-1', 'BEXHOMA_CONFIGURATION': 'Hardware-1',
              'BEXHOMA_EXPERIMENT': '1', 'BEXHOMA_EXPERIMENT_RUN': '1', 'BEXHOMA_CLIENT': '1',
              'BEXHOMA_BENCHMARK_RUN': '1', 'BEXHOMA_CHILD': child, 'BEXHOMA_NUM_PODS': 2,
              'HARDWARE_TYPE': 's3', 'HARDWARE_THREADS': 4, 'HARDWARE_S3_SIZE': '1M',
              'HARDWARE_S3_PARTSIZE': '16M', 'HARDWARE_S3_OBJECTS': 8}
    values.update({key: 10 * child for key in _KEYS_TYPE_RESULTS['s3']}, **results)
    return ''.join(f'{key}:{value}\n' for key, value in values.items())


class SweepTest(unittest.TestCase):

    def axes(self, *argv):
        parser = cli._make_parser()
        args = parser.parse_args(['-xht', 's3', *argv, 'run'])
        with mock.patch('sys.stderr'):
            return cli._s3_axes(parser, args)

    def test_every_combination_is_a_round(self):
        rounds = cli._s3_rounds(self.axes('-xs3s', '4K,64M', '-xs3p', '8M,16M', '-xs3n', '8'))
        self.assertEqual([(r['HARDWARE_S3_SIZE'], r['HARDWARE_S3_PARTSIZE'], r['HARDWARE_S3_OBJECTS']) for r in rounds],
                         [('4K', '8M', '8'), ('4K', '16M', '8'), ('64M', '8M', '8'), ('64M', '16M', '8')])

    def test_invalid_values_are_refused(self):
        for argv in (['-xs3s', '16'], ['-xs3s', '1m'], ['-xs3p', '0M'], ['-xs3n', '0'], ['-xs3n', 'x'],
                     ['-xs3s', '64M', '-xs3p', '1M']):
            with self.subTest(argv=argv), self.assertRaises(SystemExit):
                self.axes(*argv)

    def test_small_parts_are_fine_for_smaller_objects(self):
        self.assertEqual(self.axes('-xs3s', '4K', '-xs3p', '1M')['s3_partsize'], ['1M'])

    def test_other_tools_have_no_s3_parameters(self):
        parser = cli._make_parser()
        self.assertEqual(cli._s3_rounds(cli._s3_axes(parser, parser.parse_args(['-xht', 'fio', 'run']))), [{}])

    def test_only_s3_gets_a_bucket(self):
        for tool, declared in (('fio', None), ('s3', {'jobs': True})):
            shared = {'ssh': {'secret': True}}
            experiment = types.SimpleNamespace(args=types.SimpleNamespace(hardware_type=tool))
            with self.subTest(tool=tool), mock.patch.object(
                    cli.configurations, 'default', return_value=types.SimpleNamespace(dockertemplate=shared)):
                self.assertEqual(cli._new_configuration(experiment).dockertemplate.get('object_storage'), declared)
                self.assertEqual(shared, {'ssh': {'secret': True}})


class ResultTest(unittest.TestCase):

    def evaluate(self, *logs):
        evaluator = HardwareEvaluator(code='1', path='/nonexistent', include_loading=False,
                                      include_benchmarking=True, benchmark_run=1, name='hardware')
        rows = []
        with tempfile.TemporaryDirectory() as folder:
            for number, text in enumerate(logs):
                path = os.path.join(folder, f'bexhoma-benchmarker-x-{number}.log')
                with open(path, 'w', encoding='utf-8') as file:
                    file.write(text)
                rows.append(evaluator.log_to_df(path))
        df = pd.concat(rows).rename(columns=evaluator.column_names)
        with mock.patch.object(evaluator, 'get_df_benchmarking', return_value=df):
            return evaluator, evaluator.get_summary_benchmark_per_phase()

    def record(self, evaluator, df):
        records = {}
        experiment = types.SimpleNamespace(
            args=types.SimpleNamespace(hardware_type='s3'), benchmarking_is_active=lambda: True,
            _record_workflow_test=lambda *_: None,
            _record_test=lambda passed, label: records.update({label: passed}))
        evaluator.record_tests(experiment, pd.DataFrame(), df, {}, {})
        return records

    def test_pods_are_aggregated(self):
        evaluator, df = self.evaluate(log_of_pod(1), log_of_pod(2))
        row, = df.to_dict('records')
        self.assertEqual(list(df.index), ['hardware-1-1-1'])
        self.assertEqual((row['hardware_s3_size'], row['hardware_s3_objects'], row['threads'], row['pod_count']),
                         ('1M', 8, 8, 2))
        self.assertEqual(row['hardware_s3_put_throughput_mibps'], 30)
        self.assertEqual(row['hardware_s3_list_objects_per_sec'], 30)
        self.assertEqual(row['hardware_s3_get_lat_p99_ms'], 20)
        self.assertEqual(row['hardware_s3_get_lat_avg_ms'], 15)
        self.assertEqual(self.record(evaluator, df),
                         {'Execution Phase: every round has non-zero rates of all S3 operations': True})

    def test_average_is_weighted_by_objects(self):
        _, df = self.evaluate(log_of_pod(1), log_of_pod(2, HARDWARE_S3_OBJECTS=24))
        self.assertEqual(df['hardware_s3_put_lat_avg_ms'].iloc[0], 17.5)

    def test_a_failed_pod_has_no_influence_on_the_average(self):
        failed = dict.fromkeys(_KEYS_TYPE_RESULTS['s3'], 0)
        _, df = self.evaluate(log_of_pod(1), log_of_pod(2, **failed))
        self.assertEqual(df['hardware_s3_put_lat_avg_ms'].iloc[0], 10)

    def test_a_failed_operation_fails_the_test(self):
        evaluator, df = self.evaluate(log_of_pod(1, HARDWARE_S3_LIST_OBJECTS_PER_SEC=0))
        self.assertEqual(list(self.record(evaluator, df).values()), [False])


class ScriptTest(unittest.TestCase):

    def setUp(self):
        with open(_SCRIPT, encoding='utf-8') as file:
            self.text = file.read()

    def test_keys_are_not_shown(self):
        for line in self.text.splitlines():
            if re.search(r'ACCESS_KEY|SECRET_KEY', line):
                self.assertNotRegex(line, r'\becho\b|--s3key|--s3secret')

    def test_every_parameter_is_echoed(self):
        for key in _KEYS_TYPE_PARAMETERS['s3']:
            self.assertIn(f'echo "{key}:', self.text)

    def test_every_operation_is_reported(self):
        operations = re.search(r'for operation in ([A-Z ]+);', self.text).group(1).split()
        self.assertEqual({key.split('_')[2] for key in _KEYS_TYPE_RESULTS['s3']}, set(operations))


if __name__ == '__main__':
    unittest.main()
