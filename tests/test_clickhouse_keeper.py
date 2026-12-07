"""
Tests for the Keeper ensemble of ClickHouseCluster (issue #813).

ClickHouseClusterKeeper is an opt-in variant of ClickHouseCluster: the first 3
workers run an embedded ClickHouse Keeper each, as one Raft ensemble, instead of
a single-node Keeper in the coordinator. It has a template and a dockers entry
of its own and the scripts of ClickHouseCluster (base_system).

Authors: Patrick K. Erdelt
Copyright (C) 2026 Patrick K. Erdelt
SPDX-License-Identifier: AGPL-3.0-or-later
See LICENSE for details.
"""
import ast
import os
import shutil
import subprocess
import tempfile
import unittest
import xml.etree.ElementTree as ET

import yaml

_REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_DOCKER = 'ClickHouseClusterKeeper'
_BASE = 'ClickHouseCluster'


def _config():
    with open(os.path.join(_REPO, 'k8s-cluster.config'), encoding='utf-8') as f:
        return ast.literal_eval(f.read())


def _manifests(docker):
    with open(os.path.join(_REPO, 'k8s', f'deploymenttemplate-{docker}.yml'), encoding='utf-8') as f:
        return list(yaml.safe_load_all(f))


def _of_kind(manifests, kind):
    return [d for d in manifests if d['kind'] == kind][0]


def _dbms(manifests, kind):
    pod = _of_kind(manifests, kind)['spec']['template']['spec']
    return [c for c in pod['containers'] if c['name'] == 'dbms'][0]


def _hosts(n):
    return ' '.join(f'bx-w-1-{i}.bx-w-1' for i in range(n))


class KeeperStartScriptTest(unittest.TestCase):
    """The start scripts write the Keeper and ZooKeeper sections of config.d from the worker list."""

    def setUp(self):
        self.manifests = _manifests(_DOCKER)
        self.bash = shutil.which('bash')
        if not self.bash:
            self.skipTest('bash not available')

    def _config_xml(self, kind, workers, hostname='bx-w-1-0'):
        """Run the start script of a container up to the server start, return its config.d file."""
        script = _dbms(self.manifests, kind)['command'][-1]
        with tempfile.TemporaryDirectory() as tmp:
            for sub in ('config.d', 'users.d'):
                os.makedirs(os.path.join(tmp, sub))
            script = script.replace('/etc/clickhouse-server/', tmp.replace(os.sep, '/') + '/')
            script = script.replace('exec /entrypoint.sh', 'true')
            # no DNS in the test: the wait for the own record returns at once
            script = f'getent() {{ return 0; }}\nHOSTNAME={hostname}\n' + script
            env = dict(os.environ, BEXHOMA_WORKER_LIST_SPACE=_hosts(workers), BEXHOMA_SUT_NAME='bexhoma-sut',
                       BEXHOMA_WORKER_SERVICE='bx-w-1')
            result = subprocess.run([self.bash, '-c', script], env=env, capture_output=True, text=True, timeout=60)
            self.assertEqual(result.returncode, 0, result.stderr)
            with open(os.path.join(tmp, 'config.d', 'bexhoma-cluster.xml'), encoding='utf-8') as f:
                return ET.fromstring(f.read())

    @staticmethod
    def _zookeeper(root):
        return [node.findtext('host') for node in root.find('zookeeper').findall('node')]

    def test_coordinator_uses_the_ensemble(self):
        root = self._config_xml('Deployment', 3)
        self.assertIsNone(root.find('keeper_server'))
        self.assertEqual(self._zookeeper(root), _hosts(3).split())

    def test_ensemble_is_the_first_three_workers(self):
        root = self._config_xml('Deployment', 5)
        self.assertEqual(self._zookeeper(root), _hosts(5).split()[:3])
        self.assertEqual(len(root.find('remote_servers').find('bexhoma').findall('shard')), 5)

    def test_first_three_workers_are_keepers(self):
        for ordinal in range(3):
            with self.subTest(ordinal=ordinal):
                root = self._config_xml('StatefulSet', 4, hostname=f'bx-w-1-{ordinal}')
                keeper = root.find('keeper_server')
                self.assertEqual(keeper.findtext('server_id'), str(ordinal + 1))
                servers = keeper.find('raft_configuration').findall('server')
                self.assertEqual([s.findtext('id') for s in servers], ['1', '2', '3'])
                self.assertEqual([s.findtext('hostname') for s in servers], _hosts(3).split())
                self.assertEqual({s.findtext('port') for s in servers}, {'9234'})
                self.assertEqual(keeper.findtext('tcp_port'), '9181')
                self.assertEqual(self._zookeeper(root), _hosts(3).split())

    def test_keeper_state_is_on_the_worker_volume(self):
        root = self._config_xml('StatefulSet', 3)
        keeper = root.find('keeper_server')
        mount = [m['mountPath'] for m in _dbms(self.manifests, 'StatefulSet')['volumeMounts'] if m['name'] == 'bxw'][0]
        for path in ('log_storage_path', 'snapshot_storage_path'):
            self.assertTrue(keeper.findtext(path).startswith(mount.rstrip('/') + '/coordination/'))

    def test_other_workers_are_clients_only(self):
        root = self._config_xml('StatefulSet', 4, hostname='bx-w-1-3')
        self.assertIsNone(root.find('keeper_server'))
        self.assertEqual(self._zookeeper(root), _hosts(3).split())

    def test_fewer_than_three_workers_fall_back_to_the_coordinator(self):
        for workers in (1, 2):
            with self.subTest(workers=workers):
                coordinator = self._config_xml('Deployment', workers)
                self.assertEqual(coordinator.find('keeper_server').findtext('server_id'), '1')
                self.assertEqual(self._zookeeper(coordinator), ['localhost'])
                worker = self._config_xml('StatefulSet', workers)
                self.assertIsNone(worker.find('keeper_server'))
                self.assertEqual(self._zookeeper(worker), ['bexhoma-sut'])


class KeeperTemplateTest(unittest.TestCase):
    def setUp(self):
        self.keeper = _manifests(_DOCKER)
        self.base = _manifests(_BASE)

    def test_workers_start_in_parallel(self):
        """A Keeper answers only with a quorum: OrderedReady would wait for the second worker forever."""
        self.assertEqual(_of_kind(self.keeper, 'StatefulSet')['spec']['podManagementPolicy'], 'Parallel')
        probe = _dbms(self.keeper, 'StatefulSet')['readinessProbe']['exec']['command']
        self.assertIn('system.zookeeper', probe[-1])

    def test_peers_resolve_before_they_are_ready(self):
        service = [d for d in self.keeper if d['kind'] == 'Service' and d['metadata']['name'] == 'bexhoma-worker'][0]
        self.assertTrue(service['spec']['publishNotReadyAddresses'])
        ports = {p['name']: p['port'] for p in service['spec']['ports']}
        self.assertEqual((ports['port-sut-keeper'], ports['port-sut-raft']), (9181, 9234))
        container_ports = {p['containerPort'] for p in _dbms(self.keeper, 'StatefulSet')['ports']}
        self.assertTrue({9181, 9234} <= container_ports)

    def test_same_image_resources_and_volumes_as_the_base_template(self):
        for kind in ('Deployment', 'StatefulSet'):
            with self.subTest(kind=kind):
                keeper, base = _dbms(self.keeper, kind), _dbms(self.base, kind)
                self.assertEqual(keeper['image'], base['image'])
                self.assertEqual(keeper['resources'], base['resources'])
                self.assertEqual(keeper['volumeMounts'], base['volumeMounts'])
        self.assertEqual(_of_kind(self.keeper, 'StatefulSet')['spec']['volumeClaimTemplates'],
                         _of_kind(self.base, 'StatefulSet')['spec']['volumeClaimTemplates'])

    def test_users_config_is_the_one_of_the_base_template(self):
        """Only the Keeper part differs: the SQL settings of the profile are the same."""
        for kind in ('Deployment', 'StatefulSet'):
            keeper, base = _dbms(self.keeper, kind)['command'][-1], _dbms(self.base, kind)['command'][-1]
            start = 'cat > /etc/clickhouse-server/users.d/bexhoma.xml'
            self.assertEqual(keeper[keeper.index(start):], base[base.index(start):])


class KeeperConfigurationTest(unittest.TestCase):
    def setUp(self):
        self.dockers = _config()['dockers']
        self.entry = self.dockers[_DOCKER]

    def test_uses_the_scripts_of_the_cluster(self):
        self.assertEqual(self.entry['base_system'], _BASE)
        self.assertEqual(sorted(self.entry['benchmarks']), sorted(self.dockers[_BASE]['benchmarks']))

    def test_is_opt_in(self):
        for benchmark in self.entry['benchmarks'].values():
            self.assertFalse(benchmark.get('default'))

    def test_names_are_its_own(self):
        for key in ('storage_prefix', 'abbreviation'):
            values = [d.get(key) for d in self.dockers.values()]
            self.assertEqual(values.count(self.entry[key]), 1, key)
        for key in ('alias', 'docker_alias'):
            values = [d['template'].get(key) for d in self.dockers.values() if 'template' in d]
            self.assertEqual(values.count(self.entry['template'][key]), 1, key)

    def test_monitoring_selects_its_own_pods(self):
        discovery = self.entry['monitor']['worker']['discovery_config']
        self.assertIn(f'regex: bexhoma;(sut|worker);{_DOCKER}\n', discovery)
        self.assertNotIn(f'regex: bexhoma;(sut|worker);{_BASE}\n', discovery)


class KeeperScriptFolderTest(unittest.TestCase):
    """-xdim distributed takes the subfolder of the base system's folder."""

    def _folder(self, script, *argv):
        from .test_reset_scripts import _run_script
        _, configurations = _run_script(script, '-dbms', _DOCKER, '-nw', '3', *argv)
        self.assertEqual(len(configurations), 1)
        self.assertEqual(configurations[0].docker, _DOCKER)
        return configurations[0]

    def test_tpch(self):
        self.assertEqual(self._folder('tpch.py').path_experiment_docker, _BASE)
        config = self._folder('tpch.py', '-xdim', 'distributed')
        self.assertEqual(config.path_experiment_docker, f'{_BASE}/distributed')
        self.assertTrue(config.storage_label.startswith('tpch-distributed-'))

    def test_ssb(self):
        self.assertEqual(self._folder('ssb.py').path_experiment_docker, _BASE)
        self.assertEqual(self._folder('ssb.py', '-xdim', 'distributed').path_experiment_docker, f'{_BASE}/distributed')

    def test_tpcds(self):
        self.assertEqual(self._folder('tpcds.py').path_experiment_docker, _BASE)

    def test_folders_exist(self):
        for benchmark in ('tpch', 'tpcds', 'ssb'):
            self.assertTrue(os.path.isdir(os.path.join(_REPO, 'experiments', benchmark, _BASE)))
        self.assertFalse(os.path.exists(os.path.join(_REPO, 'experiments', 'tpch', _DOCKER)))


if __name__ == '__main__':
    unittest.main()
