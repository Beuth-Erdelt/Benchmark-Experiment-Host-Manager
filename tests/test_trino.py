"""
Tests for Trino (issue #832).

Trino has no storage of its own: Iceberg tables in a bucket, the catalog in a PostgreSQL next to the
coordinator, optional workers whose volumes are only a cache, and data from Trino's built-in generators.

Authors: Patrick K. Erdelt
Copyright (C) 2026 Patrick K. Erdelt
SPDX-License-Identifier: AGPL-3.0-or-later
See LICENSE for details.
"""
import os
import re
import subprocess
import tempfile
import unittest

import yaml

from bexhoma import ddl_parameters
from bexhoma.configurations.lifecycle import components_with_claims
from bexhoma.object_storage import ObjectStorageUse, object_storage_use
from tests.bash import BASH

from .test_clickhouse_keeper import _config, _dbms, _manifests, _of_kind

_REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_TEMPLATE = os.path.join(_REPO, 'k8s', 'deploymenttemplate-Trino.yml')
_BENCHMARKS = ('tpch', 'tpcds')
_ENVIRONMENT = {
    'BEXHOMA_S3_ENDPOINT': 'http://store:3900', 'BEXHOMA_S3_REGION': 'region-1', 'BEXHOMA_S3_BUCKET': 'b1',
    'BEXHOMA_S3_PREFIX': 'data', 'BEXHOMA_S3_PATH_STYLE': 'true', 'BEXHOMA_S3_TLS_VERIFY': 'true',
    'BEXHOMA_S3_ACCESS_KEY': 'the-access-key', 'BEXHOMA_S3_SECRET_KEY': 'the-secret-key',
    'BEXHOMA_S3_CACHE_SIZE': '0', 'BEXHOMA_SUT_NAME': 'the-sut', 'BEXHOMA_WORKER_LIST': '',
}


def _read(*path) -> str:
    with open(os.path.join(_REPO, *path), encoding='utf-8') as file:
        return file.read()


def _snapshot(case: str) -> list:
    return list(yaml.safe_load_all(_read('tests', 'snapshots', 'sut_manifests', f'Trino-{case}.yml')))


def _tables(benchmark: str, dbms: str) -> dict:
    """Table name to its column names, sorted."""
    script = _read('experiments', benchmark, dbms, f'initschema-{benchmark}.sql')
    return {name: sorted(re.findall(r'^    (\w+) ', body, re.M))
            for name, body in re.findall(r'CREATE TABLE (\w+) \(\n(.*?)\n\)', script, re.S)}


class StartScriptTest(unittest.TestCase):
    """The start scripts write the property files from the variables of the bucket."""

    @classmethod
    def setUpClass(cls):
        cls.bash = BASH
        if not cls.bash:
            raise unittest.SkipTest('no working bash')

    def _run(self, kind='Deployment', expected_exit=0, cached_file=False, **environment):
        """Run the script up to the start of the server.

        :param cached_file: The volume has a cache of an earlier start.
        :return: ``config.properties`` and ``iceberg.properties`` as dicts, or the errors.
        """
        script = _dbms(_manifests('Trino'), kind)['command'][-1]
        with tempfile.TemporaryDirectory() as tmp:
            root = tmp.replace(os.sep, '/')
            os.makedirs(os.path.join(tmp, 'catalog'))
            with open(os.path.join(tmp, 'catalog', 'memory.properties'), 'w', encoding='utf-8') as file:
                file.write('connector.name=memory\n')
            # as in the image
            with open(os.path.join(tmp, 'config.properties'), 'w', encoding='utf-8') as file:
                file.write('#single node install config\ncoordinator=true\nnode-scheduler.include-coordinator=true\n'
                           'discovery.uri=http://localhost:8080\ncatalog.management=${ENV:CATALOG_MANAGEMENT}\n')
            cache = os.path.join(tmp, 'bexhoma-cache')
            if cached_file:
                os.makedirs(os.path.join(cache, 'LOCAL', 'page'))
            # /tmp/ first: on Linux the directory of the test is in /tmp, too
            script = script.replace('/tmp/', root + '/').replace('/etc/trino', root)
            script = script.replace('exec /usr/lib/trino/bin/launcher', 'true')
            result = subprocess.run([self.bash, '-c', script], env={**os.environ, **_ENVIRONMENT, **environment},
                                    capture_output=True, text=True, timeout=60)
            self.assertEqual(result.returncode, expected_exit, result.stderr)
            if expected_exit:
                return result.stderr
            self.assertEqual(sorted(os.listdir(os.path.join(tmp, 'catalog'))),
                             ['iceberg.properties', 'tpcds.properties', 'tpch.properties'])
            if cached_file:
                # the folder itself is a mount
                self.assertEqual(os.listdir(cache), [])
            manager = os.path.join(tmp, 'cache-manager-alluxio.properties')
            self.assertEqual(os.path.exists(manager), environment.get('BEXHOMA_S3_CACHE_SIZE', '0') != '0')
            if os.path.exists(manager):
                with open(manager, encoding='utf-8') as file:
                    self.cache_manager = file.read()
            texts = []
            for path in ('config.properties', 'catalog/iceberg.properties'):
                with open(os.path.join(tmp, path), encoding='utf-8') as file:
                    texts.append(file.read())
        for text in (*texts, result.stdout, result.stderr):
            for key in ('the-access-key', 'the-secret-key'):
                self.assertNotIn(key, text)
        properties = []
        for text in texts:
            lines = [line.split('=', 1) for line in text.splitlines() if line[0] != '#']
            # Trino refuses a file with a key given twice
            self.assertEqual(len(lines), len({key for key, _ in lines}), text)
            properties.append(dict(lines))
        return properties

    def test_single_node_executes_queries_itself(self):
        config, _ = self._run()
        self.assertEqual(config['coordinator'], 'true')
        self.assertEqual(config['node-scheduler.include-coordinator'], 'true')
        self.assertNotIn('query-manager.required-workers', config)

    def test_coordinator_waits_for_all_workers(self):
        config, _ = self._run(BEXHOMA_WORKER_LIST='w-0.w,w-1.w,w-2.w')
        self.assertEqual(config['node-scheduler.include-coordinator'], 'false')
        self.assertEqual(config['query-manager.required-workers'], '3')

    def test_worker_finds_the_coordinator_through_the_service(self):
        config, _ = self._run('StatefulSet', BEXHOMA_WORKER_LIST='w-0.w')
        self.assertEqual(config['coordinator'], 'false')
        self.assertNotIn('node-scheduler.include-coordinator', config)
        port = _of_kind(_manifests('Trino'), 'Service')['spec']['ports'][0]
        self.assertEqual(config['discovery.uri'], f"http://the-sut:{port['port']}")

    def test_bucket_and_keys(self):
        for prefix, location in (('data', 's3://b1/data/trino'), ('bexhoma/x', 's3://b1/bexhoma/x/trino')):
            for kind in ('Deployment', 'StatefulSet'):
                with self.subTest(prefix=prefix, kind=kind):
                    _, iceberg = self._run(kind, BEXHOMA_S3_PREFIX=prefix)
                    self.assertEqual(iceberg['iceberg.jdbc-catalog.default-warehouse-dir'], location)
                    # Trino prints the access key of a property to its log
                    self.assertFalse([key for key in iceberg if key.startswith('s3.aws-')])
                    self.assertNotIn('fs.cache.enabled', iceberg)

    def test_cache(self):
        config, iceberg = self._run(BEXHOMA_S3_CACHE_SIZE='10Gi')
        self.assertEqual(iceberg['fs.cache.enabled'], 'true')
        self.assertIn('fs.cache.max-sizes=10GB\n', self.cache_manager)
        # next to the one of the image
        self.assertRegex(config['cache-manager.config-files'], r'^\S+-alluxio.properties,\S+-memory.properties$')

    def test_cache_is_emptied_at_every_start(self):
        for kind in ('Deployment', 'StatefulSet'):
            for size in ('0', '10Gi'):
                with self.subTest(kind=kind, size=size):
                    self._run(kind, cached_file=True, BEXHOMA_S3_CACHE_SIZE=size)

    def test_options_replace_what_the_script_writes(self):
        config, iceberg = self._run(**{'TRINO_CONFIG_query.max-memory': '50GB',
                                       'TRINO_CONFIG_node-scheduler.include-coordinator': 'false',
                                       'TRINO_ICEBERG_iceberg.compression-codec': 'SNAPPY'})
        self.assertEqual(config['query.max-memory'], '50GB')
        self.assertEqual(config['node-scheduler.include-coordinator'], 'false')
        self.assertEqual(iceberg['iceberg.compression-codec'], 'SNAPPY')

    def test_any_certificate_is_refused(self):
        self.assertIn('not supported by Trino', self._run(expected_exit=1, BEXHOMA_S3_TLS_VERIFY='false'))


class TemplateTest(unittest.TestCase):
    def test_script_uses_only_what_the_image_has(self):
        for kind in ('Deployment', 'StatefulSet'):
            script = re.sub('#.*', '', _dbms(_manifests('Trino'), kind)['command'][-1])
            self.assertIsNone(re.search(r'\b(sed|grep|awk|jq|hostname)\b', script))

    def test_coordinator_and_workers_agree(self):
        coordinator, worker = (_dbms(_manifests('Trino'), kind) for kind in ('Deployment', 'StatefulSet'))
        for key in ('image', 'env', 'resources', 'readinessProbe', 'ports'):
            self.assertEqual(coordinator[key], worker[key], key)
        # everything from the catalogs on is the same
        start = '# iceberg is the only catalog'
        self.assertEqual(*(c['command'][-1][c['command'][-1].index(start):] for c in (coordinator, worker)))

    def test_versions(self):
        template = _config()['dockers']['Trino']['template']
        self.assertEqual(_dbms(_manifests('Trino'), 'Deployment')['image'], f"trinodb/trino:{template['version']}")
        self.assertEqual(template['JDBC']['jar'], f"trino-jdbc-{template['version']}.jar")
        self.assertIn(template['JDBC']['jar'], _read('images', 'benchmarker_dbmsbenchmarker', 'Dockerfile_template'))

    def test_volumes_of_the_workers_are_only_a_cache(self):
        self.assertEqual(components_with_claims(_TEMPLATE), {'worker'})
        self.assertEqual(object_storage_use(_config()['dockers']['Trino']),
                         ObjectStorageUse(cache=('worker',)))
        starrocks = os.path.join(_REPO, 'k8s', 'deploymenttemplate-StarRocksCluster.yml')
        self.assertEqual(components_with_claims(starrocks), {'fe', 'worker'})

    def test_cache_is_where_the_script_writes_it(self):
        """On a volume with storage, else on the disk of the node; never in the folder of the catalog."""
        for kind in ('Deployment', 'StatefulSet'):
            container = _dbms(_snapshot('cluster'), kind)
            mount, = container['volumeMounts']
            self.assertEqual(mount['subPath'], 'trino-cache')
            self.assertIn(f"fs.cache.directories={mount['mountPath']}'", container['command'][-1])
        default = _of_kind(_snapshot('default'), 'Deployment')['spec']['template']['spec']
        self.assertNotIn('initContainers', default)
        self.assertFalse(next(c for c in default['containers'] if c['name'] == 'dbms').get('volumeMounts'))

    def test_user_of_the_image_can_write_the_cache(self):
        coordinator = _of_kind(_snapshot('cluster'), 'Deployment')['spec']['template']['spec']
        init, = coordinator['initContainers']
        self.assertIn('chown 1000:1000 /volume/trino-cache', init['command'][-1])
        # PostgreSQL refuses a data folder that its group can write
        self.assertNotIn('fsGroup', coordinator.get('securityContext') or {})
        worker = _of_kind(_snapshot('cluster'), 'StatefulSet')['spec']['template']['spec']
        self.assertEqual(worker['securityContext']['fsGroup'], 1000)

    def test_catalog_volume_with_and_without_storage(self):
        for case, mounted in (('default', False), ('cluster', True)):
            with self.subTest(case):
                pod = _of_kind(_snapshot(case), 'Deployment')['spec']['template']['spec']
                catalog = next(c for c in pod['containers'] if c['name'] == 'catalog')
                volumes = {v['name'] for v in pod.get('volumes') or []}
                self.assertEqual([m['name'] for m in catalog['volumeMounts']],
                                 ['benchmark-storage-volume'] if mounted else [])
                self.assertEqual('benchmark-storage-volume' in volumes, mounted)


class ScriptsTest(unittest.TestCase):
    def test_schema_has_all_tables_and_columns(self):
        for benchmark in _BENCHMARKS:
            self.assertEqual(_tables(benchmark, 'Trino'), _tables(benchmark, 'StarRocks'))

    def test_ddl_parameters_fill_the_schema(self):
        for benchmark in _BENCHMARKS:
            with self.subTest(benchmark):
                declarations = ddl_parameters.load_declarations(os.path.join(_REPO, 'experiments', benchmark), 'Trino')
                script = _read('experiments', benchmark, 'Trino', f'initschema-{benchmark}.sql')
                self.assertEqual(set(re.findall(r'\{(\w+)\}', script)), set(declarations))

    def test_loader_is_one_pod_and_has_no_generator(self):
        for benchmark in _BENCHMARKS:
            with self.subTest(benchmark):
                entry = _config()['dockers']['Trino']['benchmarks'][benchmark]
                self.assertEqual(entry['max_loading_pods'], 1)
                job = yaml.safe_load(_read('k8s', entry['loading_template']))
                pod = job['spec']['template']['spec']
                self.assertNotIn('initContainers', pod)
                environment = {e['name']: e['value'] for e in pod['containers'][0]['env']}
                self.assertEqual(environment['TRINO_SOURCE_CATALOG'], benchmark)
                self.assertEqual(pod['containers'][0]['image'],
                                 f'bexhoma/loader_{benchmark}_trino:BEXHOMA_PACKAGE_VERSION')
                self.assertIn(f'TRINO_SOURCE_CATALOG={benchmark} ',
                              _read('images', benchmark, 'loader_trino', 'Dockerfile'))
                # a retry would insert the rows twice
                self.assertEqual(job['spec']['backoffLimit'], 0)

    def test_both_benchmarks_have_the_same_loader_script(self):
        # each image has its own build context, so the script is a copy
        self.assertEqual(_read('images', 'tpch', 'loader_trino', 'loader.sh'),
                         _read('images', 'tpcds', 'loader_trino', 'loader.sh'))

    def test_loaders_never_repeat_a_statement(self):
        for path in (('images', 'tpch', 'loader_trino'), ('images', 'tpcds', 'loader_trino'),
                     ('images', 'tpch_refresh', 'loader_trino')):
            script = _read(*path, 'loader.sh')
            post = next(line for line in script.splitlines() if '-X POST' in line)
            self.assertNotIn('--retry', post)
            self.assertIn('exit 1', script)


if __name__ == '__main__':
    unittest.main()
