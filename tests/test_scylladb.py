"""
Tests for ScyllaDB (issues #915, #916, #917).

ScyllaDB speaks CQL: YCSB uses the cassandra-cql binding (BEXHOMA_DBMS_TYPE
cassandra), scripts are CQL run by cqlsh, as for Cassandra. ScyllaDB serves
its Prometheus metrics itself, so there is no exporter sidecar. Single node and
cluster are two docker keys, since application metrics are fetched per
component.

Authors: Patrick K. Erdelt
Copyright (C) 2026 Patrick K. Erdelt
SPDX-License-Identifier: AGPL-3.0-or-later
See LICENSE for details.
"""
import ast
import os
import re
import shutil
import subprocess
import unittest

import yaml

from bexhoma import ddl_parameters

_REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _config():
    with open(os.path.join(_REPO, 'k8s-cluster.config'), encoding='utf-8') as f:
        return ast.literal_eval(f.read())


def _manifests(template):
    with open(os.path.join(_REPO, 'k8s', template), encoding='utf-8') as f:
        return list(yaml.safe_load_all(f))


def _pod(manifests, kind):
    return [d for d in manifests if d['kind'] == kind][0]['spec']['template']['spec']


def _dbms_container(manifests, kind):
    return [c for c in _pod(manifests, kind)['containers'] if c['name'] == 'dbms'][0]


def _read(*path):
    with open(os.path.join(_REPO, *path), encoding='utf-8') as f:
        return f.read()


def _start_script(container):
    return container['command'][-1]


class ScyllaDBTemplateTest(unittest.TestCase):
    def setUp(self):
        self.dockers = _config()['dockers']
        self.single = _manifests('deploymenttemplate-ScyllaDB.yml')
        self.cluster = _manifests('deploymenttemplate-ScyllaDBCluster.yml')
        self.nodes = (_dbms_container(self.single, 'Deployment'), _dbms_container(self.cluster, 'StatefulSet'))

    def test_image_is_pinned_to_the_configured_version(self):
        """#915: the current release, under the ScyllaDB Source Available License."""
        version = self.dockers['ScyllaDB']['template']['version']
        self.assertEqual(self.dockers['ScyllaDBCluster']['template']['version'], version)
        self.assertRegex(version, r'^20\d\d\.\d+\.\d+$')
        image = 'scylladb/scylla:' + version
        self.assertEqual(_dbms_container(self.single, 'Deployment')['image'], image)
        self.assertEqual(_dbms_container(self.cluster, 'Deployment')['image'], image)
        self.assertEqual(_dbms_container(self.cluster, 'StatefulSet')['image'], image)

    def test_aliases_are_unique(self):
        for key in ('alias', 'docker_alias'):
            values = [d['template'][key] for d in self.dockers.values() if key in d.get('template', {})]
            for docker in ('ScyllaDB', 'ScyllaDBCluster'):
                self.assertEqual(values.count(self.dockers[docker]['template'][key]), 1)
        abbreviations = [d['abbreviation'] for d in self.dockers.values() if 'abbreviation' in d]
        self.assertEqual(abbreviations.count(self.dockers['ScyllaDB']['abbreviation']), 1)

    def test_data_is_on_the_volume(self):
        mounts = {m['name']: m['mountPath'] for m in _dbms_container(self.single, 'Deployment')['volumeMounts']}
        self.assertEqual(mounts['benchmark-storage-volume'], self.dockers['ScyllaDB']['datadir'])
        mounts = {m['name']: m['mountPath'] for m in _dbms_container(self.cluster, 'StatefulSet')['volumeMounts']}
        self.assertEqual(mounts['bxw'], self.dockers['ScyllaDBCluster']['datadir'])

    def test_tar_for_kubectl_cp(self):
        """The image has no tar: kubectl cp of the scripts failed. A static busybox is tar, on the PATH of every pod."""
        from bexhoma.configurations.lifecycle import INIT_CONTAINERS_WITHOUT_STORAGE
        for manifests, kind in ((self.single, 'Deployment'), (self.cluster, 'Deployment'), (self.cluster, 'StatefulSet')):
            pod = _pod(manifests, kind)
            init = pod['initContainers'][0]
            # kept in a SUT without storage
            self.assertIn(init['name'], INIT_CONTAINERS_WITHOUT_STORAGE)
            # the glibc build needs a newer glibc than the image has
            self.assertTrue(init['image'].startswith('busybox:') and init['image'].endswith('-musl'), init['image'])
            self.assertIn('ln -sf busybox /cli/tar', init['command'][-1])
            self.assertIn({'name': 'cli', 'emptyDir': {}}, pod['volumes'])
            container = _dbms_container(manifests, kind)
            self.assertIn({'mountPath': '/cli', 'name': 'cli'}, container['volumeMounts'])
            path = {e['name']: e.get('value') for e in container['env']}['PATH'].split(':')
            # the PATH of the image (python of the entrypoint first), then the folder of tar
            self.assertEqual(path[0], '/opt/scylladb/python3/bin')
            self.assertEqual(path[-1], '/cli')

    def test_work_directory_belongs_to_scylla(self):
        """ScyllaDB refuses a work directory owned by another user; the root of a new volume belongs to root."""
        for manifests, kind in ((self.single, 'Deployment'), (self.cluster, 'StatefulSet')):
            self.assertIn('fsGroup', _pod(manifests, kind)['securityContext'])
            script = _start_script(_dbms_container(manifests, kind))
            self.assertIn('workdir: /var/lib/scylla/scylla', script)
            self.assertIn("grep -q '^workdir:'", script)

    def test_developer_mode_without_iotune(self):
        """#916: iotune fails on software RAID (md), and production mode refuses to start without its results."""
        for container in self.nodes:
            script = _start_script(container)
            self.assertIn('--developer-mode 1', script)
            self.assertIn('--io-setup 0', script)
            self.assertIn('exec /docker-entrypoint.py', script)

    def test_shards_and_memory_follow_the_limits(self):
        for container in self.nodes:
            script = _start_script(container)
            self.assertIn('--smp "$SMP"', script)
            self.assertIn('--memory "${MEMORY_MIB}M"', script)
            env = {e['name']: e['valueFrom']['resourceFieldRef']['resource'] for e in container['env'] if 'valueFrom' in e}
            self.assertEqual(env['CPU_LIMIT'], 'limits.cpu')
            self.assertEqual(env['MEMORY_LIMIT_MIB'], 'limits.memory')

    def _run(self, container, **env):
        """Run the sizing part of the start script with bash: everything before the exec."""
        script = _start_script(container)
        script = script[:script.index('exec /docker-entrypoint.py')]
        script = script.replace("grep -q '^workdir:' /etc/scylla/scylla.yaml || echo \"workdir: /var/lib/scylla/scylla\" >> /etc/scylla/scylla.yaml\n", '')
        script = script.replace('AIO_MAX=$(cat /proc/sys/fs/aio-max-nr)', 'AIO_MAX=$AIO_MAX_NODE')
        script = script.replace('$(cat /proc/sys/fs/aio-nr)', '$AIO_NR')
        script = re.sub(r'until getent hosts .*\n', '', script)
        bash = shutil.which('bash')
        if not bash:
            self.skipTest('bash not available')
        # the whole environment: bash of Git for Windows does not start without it
        variables = {k: v for k, v in os.environ.items()
                     if k not in ('SCYLLA_SMP', 'SCYLLA_VCPU_BUDGET', 'BEXHOMA_WORKERS')}
        variables.update({'AIO_MAX_NODE': '1048576', 'AIO_NR': '0', 'CPU_LIMIT': '16', 'MEMORY_LIMIT_MIB': '131072'})
        variables.update({k: str(v) for k, v in env.items()})
        result = subprocess.run([bash, '-c', script], env=variables, capture_output=True, text=True, timeout=30)
        values = dict(re.findall(r'(\w+)=(\S+)', result.stdout))
        return result.returncode, values, result.stderr

    def test_sizing_with_enough_of_everything(self):
        code, values, _ = self._run(self.nodes[0])
        self.assertEqual(code, 0)
        self.assertEqual(values['smp'], '16')
        self.assertEqual(values['memory'], f'{131072 * 8 // 10}M')
        self.assertEqual(values['max_networking_io_control_blocks'], '10000')

    def test_at_least_1_gib_per_shard(self):
        """Without developer mode ScyllaDB terminates below 1 GiB per shard."""
        code, values, _ = self._run(self.nodes[0], MEMORY_LIMIT_MIB=8192)
        self.assertEqual(code, 0)
        self.assertEqual(values['smp'], str(8192 * 8 // 10 // 1100))

    def test_licence_budget_is_shared_by_the_workers(self):
        """#915: at most 50 vCPUs for all nodes of the cluster together."""
        for workers, smp in ((0, 16), (1, 16), (3, 16), (4, 12), (6, 8)):
            with self.subTest(workers=workers):
                code, values, _ = self._run(self.nodes[1], BEXHOMA_WORKERS=workers)
                self.assertEqual(code, 0)
                self.assertEqual(values['smp'], str(smp))
                self.assertLessEqual(int(values['smp']) * max(workers, 1), 50)

    def test_networking_aio_follows_what_the_node_has_free(self):
        """fs.aio-max-nr is a setting of the node (never changed by bexhoma)."""
        # at most half of the node: a second ScyllaDB fits next to it
        code, values, _ = self._run(self.nodes[0], AIO_MAX_NODE=65536, AIO_NR=0)
        self.assertEqual(code, 0)
        self.assertEqual(values['max_networking_io_control_blocks'], str(32768 * 9 // 10 // 16 - 1100))
        # fewer free than half
        code, values, _ = self._run(self.nodes[0], AIO_MAX_NODE=65536, AIO_NR=40000)
        self.assertEqual(code, 0)
        self.assertEqual(values['max_networking_io_control_blocks'], str(25536 * 9 // 10 // 16 - 1100))
        code, _, stderr = self._run(self.nodes[0], AIO_MAX_NODE=65536, AIO_NR=60000)
        self.assertNotEqual(code, 0)
        self.assertIn('AIO requests free', stderr)

    def test_seed_comes_from_the_first_worker(self):
        script = _start_script(_dbms_container(self.cluster, 'StatefulSet'))
        self.assertIn('SEEDS="$BEXHOMA_WORKER_FIRST"', script)
        self.assertIn('--seeds "$SEEDS"', script)
        self.assertLess(script.index('getent hosts "$SEEDS"'), script.index('exec /docker-entrypoint.py'))

    def test_cluster_nodes_join_one_after_the_other(self):
        statefulset = [d for d in self.cluster if d['kind'] == 'StatefulSet'][0]
        self.assertEqual(statefulset['spec']['podManagementPolicy'], 'OrderedReady')
        self.assertEqual(_dbms_container(self.cluster, 'StatefulSet')['readinessProbe']['tcpSocket']['port'], 9042)

    def test_cluster_has_no_data_in_the_placeholder(self):
        # only the folder of tar
        self.assertEqual([m['name'] for m in _dbms_container(self.cluster, 'Deployment')['volumeMounts']], ['cli'])
        self.assertLessEqual(len(_dbms_container(self.cluster, 'Deployment')['resources']), 2)

    def test_default_limits_stay_within_the_licence(self):
        """Three workers with the limits of the template stay below 50 vCPUs."""
        cpu = _dbms_container(self.cluster, 'StatefulSet')['resources']['limits']['cpu']
        self.assertLessEqual(3 * int(cpu.rstrip('m')) / 1000, 50)

    def test_load_command_runs_cqlsh_on_the_service(self):
        for docker in ('ScyllaDB', 'ScyllaDBCluster'):
            load = self.dockers[docker]['loadData']
            self.assertTrue(load.startswith('cqlsh {service_name} 9091 '))
            self.assertIn('-f {scriptname}', load)

    def test_service_port_is_the_cql_port(self):
        for manifests in (self.single, self.cluster):
            service = [d for d in manifests if d['kind'] == 'Service' and d['metadata']['name'] == 'bexhoma-service'][0]
            ports = {p['name']: p for p in service['spec']['ports']}
            self.assertEqual((ports['port-dbms']['port'], ports['port-dbms']['targetPort']), (9091, 9042))

    def test_no_exporter_sidecar(self):
        """#917: ScyllaDB serves the metrics itself on port 9180."""
        for manifests, kind in ((self.single, 'Deployment'), (self.cluster, 'StatefulSet')):
            containers = _pod(manifests, kind)['containers']
            self.assertEqual([c['name'] for c in containers], ['dbms'])
            ports = {p['name']: p['containerPort'] for p in containers[0]['ports']}
            self.assertEqual(ports['metrics'], 9180)
            self.assertIn('--prometheus-address 0.0.0.0', _start_script(containers[0]))


class ScyllaDBMonitoringTest(unittest.TestCase):
    def setUp(self):
        self.config = _config()
        self.dockers = self.config['dockers']

    def test_metrics_are_tagged_with_the_component_that_fetches_them(self):
        self.assertEqual(list(self.dockers['ScyllaDB']['monitor']), ['sut'])
        self.assertEqual(list(self.dockers['ScyllaDBCluster']['monitor']), ['worker'])

    def test_discovery_selects_the_scylladb_pods(self):
        single = self.dockers['ScyllaDB']['monitor']['sut']['discovery_config']
        cluster = self.dockers['ScyllaDBCluster']['monitor']['worker']['discovery_config']
        self.assertIn('regex: bexhoma;sut;ScyllaDB\n', single)
        self.assertIn('regex: bexhoma;worker;ScyllaDBCluster\n', cluster)
        for discovery_config in (single, cluster):
            self.assertIn("replacement: '$1:9180'", discovery_config)

    def test_discovery_can_be_filled(self):
        for docker, component in (('ScyllaDB', 'sut'), ('ScyllaDBCluster', 'worker')):
            text = self.dockers[docker]['monitor'][component]['discovery_config'].format(
                namespace='n', master='m', prometheus_interval='30s', prometheus_timeout='30s')
            self.assertIn('names: ["n"]', text)

    def test_metric_queries_survive_format(self):
        metrics = self.config['credentials']['k8s']['monitor']['scylladb']['metrics']
        self.assertTrue(metrics)
        for name, metric in metrics.items():
            with self.subTest(metric=name):
                self.assertTrue(name.startswith('scylladb_'))
                query = metric['query'].format()
                self.assertIn('scylla_', query)
                self.assertNotIn('{{', query)

    def test_metrics_are_comparable_to_cassandra(self):
        """#917: the same titles where both DBMS have the value."""
        metrics = self.config['credentials']['k8s']['monitor']
        cassandra = {m['title'] for m in metrics['cassandra']['metrics'].values()}
        scylladb = {m['title'] for m in metrics['scylladb']['metrics'].values()}
        for title in ('Read Requests [ops/s]', 'Write Requests [ops/s]', 'Read and Write Timeouts [count]',
                      'Read and Write Unavailables [count]', 'Pending Compactions [count]', 'Commit Log Size [GiB]'):
            self.assertIn(title, cassandra)
            self.assertIn(title, scylladb)

    def test_request_rates_come_from_the_counters(self):
        metrics = self.config['credentials']['k8s']['monitor']['scylladb']['metrics']
        for name in ('scylladb_read_rate', 'scylladb_write_rate'):
            self.assertIn('irate(', metrics[name]['query'])
            self.assertIn('_latency_count[', metrics[name]['query'])


class ScyllaDBScriptsTest(unittest.TestCase):
    def _filled(self, **values):
        declarations = ddl_parameters.load_declarations(os.path.join(_REPO, 'experiments', 'ycsb'), 'ScyllaDB')
        values = ddl_parameters.fill_values(declarations, ddl_parameters.resolve(declarations, values))
        return ddl_parameters.fill(_read('experiments', 'ycsb', 'ScyllaDB', 'initschema-ycsb.sql'), values)

    def test_replication_factor_is_the_ddl_parameter(self):
        text = self._filled(num_worker_replicas='3')
        self.assertIn("{'class': 'NetworkTopologyStrategy', 'replication_factor': 3}", text)

    def test_tablets_are_the_default(self):
        self.assertIn("AND tablets = {'enabled': true};", self._filled())
        self.assertIn("AND tablets = {'enabled': false};", self._filled(tablets='false'))

    def test_default_replication_factor_runs_on_a_single_node(self):
        declarations = ddl_parameters.load_declarations(os.path.join(_REPO, 'experiments', 'ycsb'), 'ScyllaDB')
        self.assertEqual(declarations['num_worker_replicas']['default'], '1')

    def test_table_is_the_one_of_cassandra(self):
        """The cassandra-cql binding expects the same table."""
        def table(dbms):
            text = _read('experiments', 'ycsb', dbms, 'initschema-ycsb.sql')
            return text[text.index('CREATE TABLE'):]
        self.assertEqual(table('ScyllaDB'), table('Cassandra'))

    def test_check_script_does_not_scan_the_table(self):
        sql = re.sub(r'--.*', '', _read('experiments', 'ycsb', 'ScyllaDB', 'checkschema-ycsb.sql'))
        self.assertNotIn('usertable', sql)
        self.assertNotIn('count(', sql.lower())

    def test_snapshot_script_follows_the_reset_contract(self):
        text = _read('experiments', 'ycsb', 'ScyllaDB', 'save-snapshot.sh')
        self.assertNotIn('{', text)
        self.assertIn('nodetool flush ycsb usertable', text)
        self.assertIn('step 1 (statistics): n/a', text)
        self.assertIn('step 3 (counters): n/a', text)

    def test_type_is_set_in_loading_and_benchmarking(self):
        from .test_reset_scripts import _run_script
        for argv, docker in (((), 'ScyllaDB'), (('-nw', '3'), 'ScyllaDBCluster')):
            with self.subTest(argv=argv):
                _, configurations = _run_script('ycsb.py', '-dbms', 'ScyllaDB', *argv)
                self.assertEqual(len(configurations), 1)
                config = configurations[0]
                self.assertEqual(config.docker, docker)
                self.assertEqual(config.loading_parameters['BEXHOMA_DBMS_TYPE'], 'cassandra')
                rounds = [entry for client_round in config.experiment_dict['benchmarker'] for entry in client_round]
                self.assertTrue(rounds)
                for entry in rounds:
                    self.assertEqual(entry['parameters']['BEXHOMA_DBMS_TYPE'], 'cassandra')

    def test_workers_know_their_number(self):
        """The start script shares the vCPUs of the licence by BEXHOMA_WORKERS."""
        from .test_reset_scripts import _run_script
        _, configurations = _run_script('ycsb.py', '-dbms', 'ScyllaDB', '-nw', '3')
        self.assertEqual(str(configurations[0].sut_parameters['BEXHOMA_WORKERS']), '3')


if __name__ == '__main__':
    unittest.main()
