"""
TiFlash, the columnar replica of TiDB, as an optional component (#1195).

* ``-xntf`` sets the number of TiFlash pods; without it no TiFlash is deployed or monitored, also with
  a ``cluster.config`` that does not know the component (a StatefulSet with ``replicas: 0`` is optional).
* With TiFlash nodes the tables get one replica, unless ``-xddl tiflash_replica`` says otherwise.
* A volume loaded with TiFlash is not reused without it, and vice versa.

Authors: Patrick K. Erdelt
Copyright (C) 2026 Patrick K. Erdelt
SPDX-License-Identifier: AGPL-3.0-or-later
See LICENSE for details.
"""
import ast
import os
import types
import unittest

import yaml

from bexhoma import ddl_parameters
from bexhoma import system_descriptors as sd
from bexhoma.configurations.base import SutConfiguration
from bexhoma.configurations.lifecycle import switched_off_components

_REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_FOLDERS = {'ycsb': ('ycsb', 'TiDB'), 'benchbase': ('benchbase', 'tpcc', 'TiDB')}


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
        for benchmark in _FOLDERS:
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
        for benchmark, path in _FOLDERS.items():
            with self.subTest(benchmark=benchmark):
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
