"""
TiFlash, the columnar replica of TiDB, as an optional component (#1195), and TPC-H and CH-benCHmark on it (#1196).

* ``-xntf`` sets the number of TiFlash pods; without it no TiFlash is deployed or monitored, also with
  a ``cluster.config`` that does not know the component (a StatefulSet with ``replicas: 0`` is optional).
* With TiFlash nodes the tables get one replica, unless ``-xddl tiflash_replica`` says otherwise.
* A volume loaded with TiFlash is not reused without it, and vice versa.
* The summary names the engine per TPC-H query, and splits CH-benCHmark in transactions and queries.

Authors: Patrick K. Erdelt
Copyright (C) 2026 Patrick K. Erdelt
SPDX-License-Identifier: AGPL-3.0-or-later
See LICENSE for details.
"""
import ast
import json
import os
import re
import tempfile
import types
import unittest

import pandas as pd
import yaml

from bexhoma import ddl_parameters
from bexhoma import system_descriptors as sd
from bexhoma.benchmarks.benchbase.evaluator import BenchbaseEvaluator
from bexhoma.benchmarks.tpch.benchmark import TPCH
from bexhoma.configurations.base import SutConfiguration
from bexhoma.configurations.lifecycle import switched_off_components
from bexhoma.evaluators.pooling import HISTOGRAM_COLUMN

_REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
#: Benchmark key and script folder.
_FOLDERS = (('ycsb', ('ycsb', 'TiDB')), ('benchbase', ('benchbase', 'tpcc', 'TiDB')),
            ('benchbase', ('benchbase', 'chbenchmark', 'TiDB')), ('tpch', ('tpch', 'TiDB')))


def _read(*path) -> str:
    with open(os.path.join(_REPO, *path), encoding='utf-8') as file:
        return file.read()


def _template() -> list:
    return list(yaml.safe_load_all(_read('k8s', 'deploymenttemplate-TiDB.yml')))


class OptionalComponentTest(unittest.TestCase):

    def test_off_unless_requested(self) -> None:
        self.assertEqual(switched_off_components(_template(), {}), {'tiflash'})
        self.assertEqual(switched_off_components(_template(), {'replicas_tiflash': 0}), {'tiflash'})
        self.assertEqual(switched_off_components(_template(), {'replicas_tiflash': 2}), set())

    def test_other_components_are_not_optional(self) -> None:
        """Only an explicit 0 switches off a component whose template has replicas."""
        self.assertEqual(switched_off_components(_template(), {'replicas_tiflash': 1, 'replicas_pd': 3}), set())
        self.assertEqual(switched_off_components(_template(), {'replicas_tiflash': 1, 'replicas_pd': 0}), {'pd'})


class DescriptorTest(unittest.TestCase):

    @classmethod
    def setUpClass(cls) -> None:
        cls.config = ast.literal_eval(_read('k8s-cluster.config'))
        cls.tidb = cls.config['dockers']['TiDB']

    def test_default_replica_with_nodes(self) -> None:
        for benchmark in ('ycsb', 'benchbase', 'tpch'):
            with self.subTest(benchmark=benchmark):
                entry = sd.benchmark_entry(self.config['dockers'], 'TiDB', benchmark)
                off = sd.effective_entry(entry, {'num_tiflash_nodes': 0})
                self.assertNotIn('ddl_parameters', off)
                self.assertNotIn('BEXHOMA_TIFLASH_NODES', off['eval_parameters'])
                on = sd.effective_entry(entry, {'num_tiflash_nodes': 2})
                self.assertEqual(on['ddl_parameters'], {'tiflash_replica': 1})
                self.assertIn('BEXHOMA_TIFLASH_NODES', on['eval_parameters'])
                self.assertIn('BEXHOMA_WORKERS', on['eval_parameters'])

    def test_monitoring_uses_the_metrics_port(self) -> None:
        monitor = self.tidb['monitor']['tiflash']
        self.assertIn(monitor['metrics'], self.config['credentials']['k8s']['monitor'])
        job = yaml.safe_load(monitor['discovery_config'].format(namespace='n', prometheus_interval='10s'))[0]
        ports = [rule['replacement'] for rule in job['relabel_configs'] if 'replacement' in rule]
        self.assertEqual(ports, ['$1:8234'])
        container = next(doc for doc in _template() if doc['kind'] == 'StatefulSet'
                         and doc['metadata']['name'] == 'bexhoma-tiflash')['spec']['template']['spec']['containers'][0]
        self.assertIn('metrics_port = 8234', container['args'][0])

    def test_images_have_one_version(self) -> None:
        images = {container['image'] for doc in _template() if doc['kind'] in ('Deployment', 'StatefulSet')
                  for container in doc['spec']['template']['spec']['containers']}
        self.assertEqual(len({image.split(':')[1] for image in images}), 1, images)


class ScriptTest(unittest.TestCase):

    def test_wait_script_is_listed_and_filled(self) -> None:
        config = ast.literal_eval(_read('k8s-cluster.config'))
        for benchmark, path in _FOLDERS:
            with self.subTest(path=path):
                script = f'waitreplicas-{benchmark}.sh'
                checks = config['volumes'][benchmark]['initscripts']['Checks']
                self.assertLess(checks.index(script), checks.index(f'checkschema-{benchmark}.sql'))
                declarations = ddl_parameters.load_declarations(
                    os.path.join(_REPO, 'experiments', *path[:-1]), path[-1])
                self.assertEqual(declarations['tiflash_replica']['default'], '0')
                values = ddl_parameters.fill_values(
                    declarations, ddl_parameters.resolve(declarations, {'tiflash_replica': 2}))
                text = ddl_parameters.fill(_read('experiments', *path, script), values)
                self.assertIn('\nREPLICAS=2\n', text)
                self.assertNotIn('{tiflash_replica}', text)


class TpchTest(unittest.TestCase):

    @staticmethod
    def _script(dbms: str, name: str) -> str:
        return _read('experiments', 'tpch', dbms, name)

    def test_same_columns_and_keys_as_mysql(self) -> None:
        def columns(text):
            return {table: [' '.join(line.split()).rstrip(',') for line in body.splitlines()
                            if line.strip() and 'PRIMARY KEY' not in line]
                    for table, body in re.findall(r'CREATE TABLE tpch\.(\w+) \((.*?)\n\)', text, re.DOTALL)}
        mysql, tidb = self._script('MySQL', 'initschema-tpch.sql'), self._script('TiDB', 'initschema-tpch.sql')
        self.assertEqual(columns(tidb), columns(mysql))
        self.assertEqual(len(columns(tidb)), 8)
        self.assertEqual(sorted(re.findall(r'PRIMARY KEY \((.*?)\)', tidb)),
                         sorted(re.findall(r'PRIMARY KEY \((.*?)\)', mysql)))
        self.assertEqual(len(re.findall(r'SET TIFLASH REPLICA \{tiflash_replica\}', tidb)), 8)

    def test_every_post_load_list_waits_for_the_replicas(self) -> None:
        scripts = ast.literal_eval(_read('k8s-cluster.config'))['volumes']['tpch']['initscripts']
        lists = [name for name, files in scripts.items() if 'checkschema-tpch.sql' in files]
        self.assertGreaterEqual(len(lists), 8)
        for name in lists:
            with self.subTest(list=name):
                self.assertIn('waitreplicas-tpch.sh', scripts[name])

    def test_loader_sends_files_in_parts(self) -> None:
        """TiDB keeps the rows of a LOAD DATA in memory, and answers ROW_COUNT() with 0."""
        entry = ast.literal_eval(_read('k8s-cluster.config'))['dockers']['TiDB']['benchmarks']['tpch']
        self.assertGreater(int(entry['loading_parameters']['MYSQL_LOADING_LINES']), 0)
        loader = _read('images', 'tpch', 'loader_mysql', 'loader.sh')
        self.assertIn('MYSQL_LOADING_LINES:-0', loader)
        self.assertNotIn('SELECT ROW_COUNT();', loader)


class PlanEnginesTest(unittest.TestCase):

    def _section(self, connections: list, plans: dict):
        benchmark = TPCH()
        with tempfile.TemporaryDirectory() as folder:
            with open(os.path.join(folder, 'connections.config'), 'w', encoding='utf-8') as file:
                json.dump(connections, file)
            benchmark.evaluator = types.SimpleNamespace(path=folder)
            return benchmark._build_plan_engines_section(plans)

    def test_engine_per_query(self) -> None:
        engines = ast.literal_eval(_read('k8s-cluster.config'))['dockers']['TiDB']['template']['plan_engines']
        connections = [{'name': 'tidb-1', 'plan_engines': engines}, {'name': 'mysql-1'}]
        plans = {'Q1': {'tidb-1': '"taskType": "mpp[tiflash]"', 'mysql-1': 'x'},
                 'Q2': {'tidb-1': '"taskType": "cop[tikv]" "taskType": "cop[tiflash]"'},
                 'Q3': {'tidb-1': '"taskType": "root"'}}
        section = self._section(connections, plans)
        self.assertEqual(section.dataframe['tidb-1'].to_dict(), {'Q1': 'TiFlash', 'Q2': 'TiFlash, TiKV', 'Q3': '-'})
        self.assertEqual(list(section.dataframe.columns), ['tidb-1'])

    def test_no_section_without_engines_or_plans(self) -> None:
        self.assertIsNone(self._section([{'name': 'mysql-1'}], {'Q1': {'mysql-1': 'x'}}))
        self.assertIsNone(self._section([{'name': 'tidb-1', 'plan_engines': {'A': 'a'}}], {}))


class MixedWorkloadTest(unittest.TestCase):

    @staticmethod
    def _tables(bench: str, *pods):
        def histogram(buckets):
            return {'tool': 'benchbase', 'unit': 'us', 'buckets': buckets}
        df = pd.DataFrame([{'phase': 'tidb-1-1-1', 'bench': bench, 'time': '10', 'scalefactor': 1,
                            HISTOGRAM_COLUMN: json.dumps({name: histogram(b) for name, b in pod.items()}) if pod else ''}
                           for pod in pods])
        evaluator = types.SimpleNamespace(get_df_benchmarking=lambda: df, rows_with_results=lambda df: df)
        return BenchbaseEvaluator.get_mixed_workload_per_phase(evaluator)

    def test_classes_and_queries(self) -> None:
        pod = {'NewOrder': {'1000': 30}, 'Payment': {'2000': 10}, 'Q2': {'500000': 1}, 'Q10': {'900000': 1}}
        classes, medians = self._tables('chbenchmark', pod, pod)
        rows = classes.set_index('class')
        self.assertEqual(rows['requests'].to_dict(), {'transactions': 80, 'queries': 4})
        self.assertEqual(rows['requests/second'].to_dict(), {'transactions': 8.0, 'queries': 0.4})
        self.assertEqual(rows.loc['transactions', 'p50 [ms]'], 1.0)
        self.assertEqual(rows.loc['queries', 'p99 [ms]'], 900.0)
        self.assertEqual(medians['tidb-1-1-1'].to_dict(), {'Q2': 500.0, 'Q10': 900.0})
        self.assertEqual(list(medians.index), ['Q2', 'Q10'])

    def test_empty_for_other_workloads_and_missing_histograms(self) -> None:
        for tables in (self._tables('tpcc', {'NewOrder': {'1000': 1}}), self._tables('chbenchmark', {'Q1': {'1': 1}}, None)):
            self.assertTrue(tables[0].empty and tables[1].empty)


class VolumeShapeTest(unittest.TestCase):

    @staticmethod
    def _config(**resources):
        config = types.SimpleNamespace(configuration='c', num_worker=3, resources=resources, ddl_parameters={},
                                       load_parameters=lambda: {})
        return config

    def test_labels_and_refusal(self) -> None:
        config = self._config(replicas_sut=2, replicas_pooling=1, replicas_pd=3, replicas_tiflash=1, requests={})
        labels = SutConfiguration.volume_parameter_labels(config)
        self.assertEqual({key: value for key, value in labels.items() if key.startswith('shape_replicas_')},
                         {'shape_replicas_pd': '3', 'shape_replicas_tiflash': '1'})
        SutConfiguration.check_volume_shape(config, 'v', labels)
        with self.assertRaisesRegex(ValueError, 'loaded with 1 tiflash pods, but 0 are requested'):
            SutConfiguration.check_volume_shape(self._config(replicas_pd=3, replicas_tiflash=0), 'v', labels)

    def test_volume_without_the_label_is_accepted(self) -> None:
        SutConfiguration.check_volume_shape(self._config(replicas_pd=3), 'v', {'shape_num_worker': '3'})


if __name__ == '__main__':
    unittest.main()
