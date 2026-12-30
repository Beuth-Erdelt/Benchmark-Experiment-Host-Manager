"""
Tests for the shared-data cluster of StarRocks (issue #1142).

StarRocksClusterS3 is an opt-in variant of StarRocksCluster: a template and a dockers entry of its
own, the scripts of StarRocks (base_system), tables in object storage, one frontend and several
compute nodes that keep a cache only. The number of compute nodes may differ from that of the load.

With ``BEXHOMA_TEST_STARROCKS_CLUSTER_S3=1`` the containers of the template run on Docker, with
Garage as the store (CI job ``starrocks-cluster-s3`` of ``.github/workflows/tests-s3.yml``).

Authors: Patrick K. Erdelt
Copyright (C) 2026 Patrick K. Erdelt
SPDX-License-Identifier: AGPL-3.0-or-later
See LICENSE for details.
"""
import os
import re
import subprocess
import tempfile
import time
import types
import unittest

from bexhoma.configurations.base import SutConfiguration
from bexhoma.object_storage import object_storage_use
from tests.bash import BASH

from . import test_parquet_s3 as servers
from .test_clickhouse_keeper import _config, _manifests
from .test_starrocks_s3 import _ENVIRONMENT

_DOCKER = 'StarRocksClusterS3'
_BASE = 'StarRocksCluster'
_KEYS = ('the-access-key', 'the-secret-key')
_ATTACH = '/tmp/bexhoma-attach-cn.sh'

# mysql for the attach script: the compute nodes are lines "<host> <polls until alive> <tablets>" of a file;
# the tablets are spread with the third look after the last change
_MYSQL = r'''#!/bin/bash
statement="${@: -1}"
echo "$statement" >> "$STATE/log"
case "$statement" in
  "SHOW COMPUTE NODES")
    looks=$(( $(cat "$STATE/looks" 2>/dev/null || echo 0) + 1 )); echo $looks > "$STATE/looks"
    if [ $looks -ge 3 ]; then t=8; else t=""; fi
    awk -v t="$t" -v never="$NEVER_ALIVE" -v OFS='\t' '{print 1, $1, 9050, 9060, 8040, 8060, "2026-01-01 00:00:00", "2026-01-01 00:00:01",
      ($1 == never ? "false" : "true"), "false", (t == "" ? $2 : t)}' "$STATE/nodes" ;;
  *"DROP COMPUTE NODE"*) host=${statement#*\'}; grep -v "^${host%:9050\'} " "$STATE/nodes" > "$STATE/n"; mv "$STATE/n" "$STATE/nodes" ;;
  *"ADD COMPUTE NODE"*) host=${statement#*\'}; echo "${host%:9050\'} 0" >> "$STATE/nodes"; echo 0 > "$STATE/looks" ;;
  *be_configs*) echo "$UNCACHED" ;;
  *partitions_meta*) echo "${EXPECTED:-0}" ;;
esac
'''


def _pods():
    """Component to its pod spec: the frontend, the compute nodes, the placeholder."""
    return {d['metadata']['labels']['component']: d['spec']['template']['spec']
            for d in _manifests(_DOCKER) if d['kind'] in ('StatefulSet', 'Deployment')}


def _container(component):
    return next(c for c in _pods()[component]['containers'] if c['name'] == 'dbms')


class StartScriptTest(unittest.TestCase):
    def setUp(self):
        self.bash = BASH
        if not self.bash:
            self.skipTest('bash not available')

    def _run(self, component, folder, conf, expected_exit=0, **environment):
        """Run the script of a component up to the server start.

        :return: The configuration file, the SQL file of the frontend, the output.
        """
        script = _container(component)['command'][-1]
        end = script.index('rm -f /tmp/bexhoma-s3.done') if component == 'fe' else script.index('exec /opt')
        script = script[:end] + 'echo "$AWS_ACCESS_KEY_ID $AWS_SECRET_ACCESS_KEY $AWS_REGION" >&2'
        with tempfile.TemporaryDirectory() as tmp:
            root = tmp.replace(os.sep, '/')
            for sub in ('conf', 'storage/datacache', 'storage/meta', 'tmp'):
                os.makedirs(os.path.join(tmp, sub))
            for path in (f'conf/{conf}', 'storage/datacache/block', 'storage/cluster_id'):
                with open(os.path.join(tmp, path), 'w', encoding='utf-8') as f:
                    f.write('last_line = without newline')
            # /tmp first: on Linux the folder of the test is below it
            script = script.replace('/tmp/', root + '/tmp/').replace(f'/opt/starrocks/{folder}', root)
            # no DNS in the test
            result = subprocess.run([self.bash, '-ec', 'getent() { return 0; }\n' + script.replace('hostname -f', 'hostname')],
                                    env={**os.environ, **_ENVIRONMENT, **environment}, capture_output=True, text=True, timeout=60)
            self.assertEqual(result.returncode, expected_exit, result.stderr)
            if expected_exit:
                return result.stderr
            self.assertIn('the-access-key the-secret-key region-1', result.stderr)
            with open(os.path.join(tmp, 'conf', conf), encoding='utf-8') as f:
                text = f.read()
            sql = ''
            if component == 'fe':
                with open(os.path.join(tmp, 'tmp', 'bexhoma-s3.sql'), encoding='utf-8') as f:
                    sql = f.read()
            else:
                self.assertEqual(os.listdir(os.path.join(tmp, 'storage')), [], 'volume is not emptied')
        for key in _KEYS:
            self.assertNotIn(key, text + sql + result.stdout)
        return text, sql, result.stdout

    def test_frontend(self):
        conf, sql, stdout = self._run('fe', 'fe', 'fe.conf', BEXHOMA_S3_PREFIX='bexhoma/x', SR_FE_max_x='7')
        self.assertTrue({'run_mode = shared_data', 'enable_load_volume_from_conf = false', 'max_x = 7'} <= set(conf.splitlines()))
        self.assertIn('SR_FE_max_x=7', stdout)
        self.assertIn('LOCATIONS = ("s3://b1/bexhoma/x/starrocks")', sql)
        self.assertIn('"aws.s3.use_aws_sdk_default_behavior" = "true"', sql)

    def test_compute_node(self):
        for size, expected in (('10Gi', '10G'), ('0', '0')):
            with self.subTest(size):
                conf, _, _ = self._run('worker', 'be', 'cn.conf', BEXHOMA_S3_CACHE_SIZE=size, SR_BE_max_y='8')
                self.assertTrue({f'datacache_disk_size = {expected}', 'enable_datacache_disk_auto_adjust = false', 'max_y = 8'}
                                <= set(conf.splitlines()))

    def test_any_certificate_is_refused(self):
        for arguments in (('fe', 'fe', 'fe.conf'), ('worker', 'be', 'cn.conf')):
            self.assertIn('not supported by StarRocks', self._run(*arguments, expected_exit=1, BEXHOMA_S3_TLS_VERIFY='false'))


class AttachScriptTest(unittest.TestCase):
    """Registers the compute nodes of this run and drops those of an earlier one."""

    def setUp(self):
        self.bash = BASH
        if not self.bash:
            self.skipTest('bash not available')
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.state = folder.name
        script = re.search(rf"cat > {_ATTACH} <<'EOF'\n(.*?)\nEOF\n", _container('sut')['command'][2], re.S).group(1)
        for name, text in (('mysql', _MYSQL), ('attach.sh', script.replace('sleep 2', 'true'))):
            with open(os.path.join(self.state, name), 'w', encoding='utf-8', newline='\n') as f:
                f.write(text)
            os.chmod(os.path.join(self.state, name), 0o755)

    def _attach(self, nodes, workers, host, expected_exit=0, **environment):
        """:return: The output, the statements, the hosts of the catalog afterwards."""
        for name, text in (('nodes', ''.join(f'{node} 0\n' for node in nodes)), ('log', ''), ('looks', '9')):
            with open(os.path.join(self.state, name), 'w', encoding='utf-8', newline='\n') as f:
                f.write(text)
        env = {**os.environ, 'STATE': self.state.replace(os.sep, '/'), 'BEXHOMA_SUT_NAME': 'sut', 'UNCACHED': '0',
               'BEXHOMA_WORKER_LIST_SPACE': ' '.join(workers), **environment}
        result = subprocess.run([self.bash, '-c', 'PATH="$(cd "$STATE" && pwd):$PATH"; exec bash "$STATE/attach.sh" "$1"', 'x', host],
                                env=env, capture_output=True, text=True, timeout=120)
        self.assertEqual(result.returncode, expected_exit, result.stdout + result.stderr)
        with open(os.path.join(self.state, 'log'), encoding='utf-8') as f:
            log = f.read()
        with open(os.path.join(self.state, 'nodes'), encoding='utf-8') as f:
            return result.stdout, log, [line.split()[0] for line in f]

    def test_new_node_among_others_to_come(self):
        output, log, nodes = self._attach([], ['w-0.w', 'w-1.w'], 'w-0.w')
        self.assertEqual(nodes, ['w-0.w'])
        self.assertIn('compute node w-0.w is alive', output)
        self.assertNotIn('skip_local_disk_cache', log)

    def test_registered_node(self):
        output, log, _ = self._attach(['w-0.w'], ['w-0.w'], 'w-0.w')
        self.assertIn('is registered already', output)
        self.assertNotIn('ALTER SYSTEM', log)

    def test_fewer_nodes_than_before(self):
        # w-1.w must not be mistaken for w-10.w
        output, _, nodes = self._attach(['w-0.w', 'w-1.w', 'w-10.w'], ['w-0.w', 'w-10.w'], 'w-0.w')
        self.assertEqual(nodes, ['w-0.w', 'w-10.w'])
        self.assertIn('compute node w-1.w of an earlier run dropped', output)

    def test_waits_for_the_tablets(self):
        """A new node has no tablets at first: queries would run on the old nodes only."""
        with open(os.path.join(self.state, 'mysql'), encoding='utf-8') as f:
            uneven = f.read().replace('(t == "" ? $2 : t)', '(t == "" ? 24 * (NR == 1) : t)').replace('-ge 3', '-ge 6')
        with open(os.path.join(self.state, 'mysql'), 'w', encoding='utf-8', newline='\n') as f:
            f.write(uneven)
        output, log, _ = self._attach(['w-0.w', 'w-1.w'], ['w-0.w', 'w-1.w', 'w-2.w'], 'w-2.w')
        self.assertIn('tablets per compute node: 8 8 8', output)
        self.assertGreaterEqual(log.split('ADD COMPUTE NODE')[1].count('SHOW COMPUTE NODES'), 6)

    def test_waits_for_the_counts(self):
        """StarRocks reports 0 tablets on every node for some seconds after a start: that is not an even spread."""
        with open(os.path.join(self.state, 'mysql'), encoding='utf-8') as f:
            late = f.read().replace('-ge 3', '-ge 6')
        for expected, tablets in (('16', '8 8'), ('0', '0 0')):  # 0: nothing is loaded yet
            with self.subTest(expected):
                with open(os.path.join(self.state, 'mysql'), 'w', encoding='utf-8', newline='\n') as f:
                    f.write(late)
                output, _, _ = self._attach(['w-0.w'], ['w-0.w', 'w-1.w'], 'w-1.w', EXPECTED=expected)
                self.assertIn(f'tablets per compute node: {tablets}\n', output)

    def test_warning_names_the_reason(self):
        attach = os.path.join(self.state, 'attach.sh')
        with open(attach, encoding='utf-8') as f:
            script = f.read().replace('seq 1 60', 'seq 1 5')
        with open(attach, 'w', encoding='utf-8', newline='\n') as f:
            f.write(script)
        with open(os.path.join(self.state, 'mysql'), encoding='utf-8') as f:
            text = f.read()
        uneven = text.replace('(t == "" ? $2 : t)', '24 * (NR == 1)')
        for reason, mysql, expected in (('fewer tablets than the tables have: 8 8 (expected: 17 in total)', text, '17'),
                                        ('not spread evenly over the compute nodes: 24 0\n', uneven, '16')):
            with self.subTest(reason):
                with open(os.path.join(self.state, 'mysql'), 'w', encoding='utf-8', newline='\n') as f:
                    f.write(mysql)
                output, log, _ = self._attach(['w-0.w'], ['w-0.w', 'w-1.w'], 'w-1.w', EXPECTED=expected)
                self.assertEqual(output.count('WARNING'), 1)
                self.assertIn(reason, output)
                # StarRocks creates tables of its own at any time
                self.assertIn("DB_NAME <> '_statistics_'", log)

    def test_queries_bypass_a_cache_of_size_0(self):
        for uncached, skip in (('0', 'false'), ('2', 'true')):
            with self.subTest(uncached):
                _, log, _ = self._attach(['w-0.w'], ['w-0.w', 'w-1.w'], 'w-1.w', UNCACHED=uncached)
                self.assertIn(f'SET GLOBAL skip_local_disk_cache = {skip}', log)

    def test_node_that_never_answers(self):
        output, _, _ = self._attach([], ['w-0.w'], 'w-0.w', expected_exit=1, NEVER_ALIVE='w-0.w')
        self.assertIn('is not alive', output)


class TemplateTest(unittest.TestCase):
    def test_differs_from_the_shared_nothing_cluster_in_the_storage_only(self):
        def by_component(docker):
            return {(d['kind'], d['metadata']['labels']['component']): d for d in _manifests(docker)}
        mine, base = by_component(_DOCKER), by_component(_BASE)
        self.assertEqual(set(mine) - set(base), {('PersistentVolumeClaim', 'sut')})
        for key in (('Service', 'sut'), ('Service', 'fe')):
            self.assertEqual(mine[key], base[key])
        for component in ('fe', 'worker'):
            key = ('StatefulSet', component)
            self.assertEqual(mine[key]['spec']['volumeClaimTemplates'], base[key]['spec']['volumeClaimTemplates'])
            container, other = (d[key]['spec']['template']['spec']['containers'][0] for d in (mine, base))
            for field in ('image', 'resources', 'volumeMounts'):
                self.assertEqual(container[field], other[field], f'{component} {field}')

    def test_frontend_is_ready_after_the_storage_volume(self):
        self.assertIn('/tmp/bexhoma-s3.done', _container('fe')['readinessProbe']['exec']['command'][-1])

    def test_volume_for_the_labels(self):
        volumes = {v['name']: v['persistentVolumeClaim']['claimName'] for v in _pods()['sut']['volumes']}
        self.assertEqual([volumes[m['name']] for m in _container('sut')['volumeMounts']], ['bexhoma-storage'])


class ConfigurationTest(unittest.TestCase):
    def setUp(self):
        self.dockers = _config()['dockers']
        self.entry, self.base = self.dockers[_DOCKER], self.dockers[_BASE]

    def test_differs_from_the_shared_nothing_cluster_in_the_storage_only(self):
        for key in ('base_system', 'workers', 'sut_attributes', 'benchmarks', 'loadData', 'logfile', 'datadir'):
            self.assertEqual(self.entry[key], self.base[key], key)
        self.assertEqual(self.entry['template']['JDBC'], self.base['template']['JDBC'])
        self.assertEqual(self.entry['attachWorker'], f'bash {_ATTACH} {{worker}}.{{service_sut}}')
        use = object_storage_use(self.entry)
        self.assertEqual((use.label_volume, use.cache), (True, ('worker',)))

    def test_names_are_its_own(self):
        for key in ('storage_prefix', 'abbreviation'):
            self.assertEqual([d.get(key) for d in self.dockers.values()].count(self.entry[key]), 1, key)
        for key in ('alias', 'docker_alias'):
            values = [d['template'].get(key) for d in self.dockers.values() if 'template' in d]
            self.assertEqual(values.count(self.entry['template'][key]), 1, key)

    def test_monitoring(self):
        monitor = self.entry['monitor']['worker']
        self.assertEqual(monitor['metrics'], self.dockers['StarRocksS3']['monitor']['sut']['metrics'])
        for component in ('fe', 'worker'):
            self.assertIn(f'regex: bexhoma;{component};{_DOCKER}\n', monitor['discovery_config'])
        jobs = re.findall(r"job_name: '(.*?)'", monitor['discovery_config'])
        self.assertFalse(set(jobs) & set(re.findall(r"job_name: '(.*?)'", self.base['monitor']['worker']['discovery_config'])))

    def test_reuse_with_another_number_of_compute_nodes(self):
        labels = {'shape_num_worker': '2', 'shape_state': 'stable'}
        for entry, refused in ((self.entry, False), (self.base, True)):
            config = types.SimpleNamespace(configuration='S-1', num_worker=4, object_storage_use=lambda e=entry: object_storage_use(e))
            if refused:
                with self.assertRaisesRegex(ValueError, 'loaded with 2 workers, but 4'):
                    SutConfiguration.check_volume_shape(config, 'v', labels)
            else:
                SutConfiguration.check_volume_shape(config, 'v', labels)
                with self.assertRaisesRegex(ValueError, 'shape_state=changing'):
                    SutConfiguration.check_volume_shape(config, 'v', {**labels, 'shape_state': 'changing'})


@unittest.skipUnless(os.environ.get('BEXHOMA_TEST_STARROCKS_CLUSTER_S3') == '1',
                     'needs Docker: set BEXHOMA_TEST_STARROCKS_CLUSTER_S3=1')
class ServerTest(unittest.TestCase):
    """The containers of the template with Garage: load, then use the bucket with other numbers of nodes."""

    QUERY = 'SELECT count(*), sum(v) FROM t.a'

    @classmethod
    def setUpClass(cls):
        # network, Garage and keys: cls.id, cls.network, cls.request, cls.keys
        servers.ParquetS3Test.setUpClass.__func__(cls)
        cls.volumes = [f'bexhoma-test-{name}-{cls.id}' for name in ('fe', 'w0', 'w1', 'w2')]
        cls.addClassCleanup(servers.docker, 'volume', 'rm', '-f', *cls.volumes)
        cls.logs = ''

    def _start(self, component, host, volume='', **extra):
        container = _container(component)
        environment = {e['name']: str(e['value']) for e in container.get('env', [])}
        environment.update({
            'BEXHOMA_S3_ENDPOINT': f'http://{servers.HOST}:3900', 'BEXHOMA_S3_REGION': self.request['region'],
            'BEXHOMA_S3_BUCKET': 'bexhoma', 'BEXHOMA_S3_PREFIX': servers.PREFIX, 'BEXHOMA_S3_PATH_STYLE': 'true',
            'BEXHOMA_S3_TLS_VERIFY': 'true', 'BEXHOMA_S3_ACCESS_KEY': self.request['access_key'],
            'BEXHOMA_S3_SECRET_KEY': self.request['secret_key'], **extra})
        # the ports of the service: Docker does not map 9091 to 9030
        command = [part.replace('-P 9091', '-P 9030') for part in container['command']]
        name = f'bexhoma-test-{host.split(".")[0]}-{self.id}'
        servers.docker('run', '-d', '--name', name, '--hostname', host, '--network', self.network, '--network-alias', host,
                       *(['-v', f'{volume}:{container["volumeMounts"][0]["mountPath"]}'] if volume else []),
                       '--ulimit', 'nofile=655350:655350', *[part for key in environment for part in ('-e', key)],
                       '--entrypoint', command[0], container['image'], *command[1:], env={**os.environ, **environment})
        self.running.append(name)
        self.addCleanup(servers.docker, 'rm', '-f', '-v', name, check=False)
        return name

    def _cluster(self, workers, cache='1Gi'):
        """Start frontend, compute nodes and placeholder, and register the nodes.

        :return: Output of the last registration.
        """
        self.running = []
        frontend = self._start('fe', 'fe-0.fe.test', self.volumes[0])
        hosts = [f'w-{i}.w' for i in range(workers)]
        for host, volume in zip(hosts, self.volumes[1:]):
            self._start('worker', host, volume, BEXHOMA_S3_CACHE_SIZE=cache, SR_BE_mem_limit='2G')
        self.client = self._start('sut', 'client', BEXHOMA_SUT_NAME='fe-0.fe.test', BEXHOMA_WORKER_LIST_SPACE=' '.join(hosts))
        probe, end = _container('fe')['readinessProbe']['exec']['command'], time.monotonic() + 180
        while subprocess.run(['docker', 'exec', frontend, *probe], capture_output=True).returncode:
            if time.monotonic() > end:
                raise AssertionError(servers.docker('logs', '--tail', '40', frontend))
            time.sleep(1)
        for host in hosts:
            output = servers.docker('exec', self.client, 'bash', _ATTACH, host)
        return output

    def _stop(self):
        for name in self.running:
            log = subprocess.run(['docker', 'logs', name], capture_output=True, text=True, encoding='utf-8')
            type(self).logs += log.stdout + log.stderr
            servers.docker('stop', '-t', '10', name)
            servers.docker('rm', name)

    def _sql(self, statement):
        return servers.docker('exec', self.client, 'mysql', '-hfe-0.fe.test', '-P9030', '-uroot', '-N', '-e', statement)

    def _read(self, workers):
        """Bytes each compute node has read from the bucket."""
        values = []
        for i in range(workers):
            text = servers.docker('exec', f'bexhoma-test-w-{i}-{self.id}', 'curl', '-s', 'http://127.0.0.1:8040/metrics')
            found = re.search(r'(?m)^fslib_read_io_size_sum\{fstype="s3"\} (\S+)$', text)
            values.append(float(found.group(1)) if found else 0)
        return values

    def test_one_bucket_with_other_numbers_of_nodes(self):
        self._cluster(1)
        self._sql('CREATE DATABASE t; CREATE TABLE t.a (k BIGINT, v BIGINT, s STRING) DUPLICATE KEY(k) '
                  'DISTRIBUTED BY HASH(k) BUCKETS 12; INSERT INTO t.a SELECT generate_series, generate_series % 7, '
                  'md5(generate_series) FROM TABLE(generate_series(1, 500000))')
        expected = self._sql(self.QUERY)
        self.assertTrue(expected.startswith('500000\t'))
        self.assertIn('"storage_volume" = "bexhoma"', self._sql('SHOW CREATE TABLE t.a'))
        self._stop()
        # the volume of a node was used by another cluster
        servers.docker('run', '--rm', '-v', f'{self.volumes[3]}:/v', '--entrypoint', 'sh', _container('fe')['image'],
                       '-c', 'echo 12345 > /v/cluster_id')
        output = self._cluster(3)
        spread = re.search(r'tablets per compute node: (\d+) (\d+) (\d+)', output)
        self.assertIsNotNone(spread, output)
        # the counts of StarRocks lag behind: the same difference as in the attach script
        tablets = [int(count) for count in spread.groups()]
        self.assertGreaterEqual(sum(tablets), 12, output)
        self.assertLessEqual(max(tablets) - min(tablets), max(2, 0.2 * sum(tablets) / 3), output)
        self.assertEqual(self._sql(self.QUERY), expected)
        # cold, and every node works
        self.assertTrue(all(value > 100000 for value in self._read(3)), self._read(3))
        self._stop()
        self.assertIn('skip_local_disk_cache = true', self._cluster(2, cache='0'))
        self.assertEqual(self._sql(self.QUERY), expected)
        self.assertEqual(len(self._sql('SHOW COMPUTE NODES').splitlines()), 2)
        self._stop()
        self.assertIn('settings of bexhoma', self.logs)
        for name, value in self.keys.items():
            # without the log and the key in the message
            self.assertFalse(value in self.logs, f'{name} is in a log')


if __name__ == '__main__':
    unittest.main()