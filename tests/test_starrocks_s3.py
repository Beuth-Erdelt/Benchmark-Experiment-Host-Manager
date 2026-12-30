"""
Tests for StarRocks in shared-data mode (issue #1071).

StarRocksS3 is an opt-in variant of StarRocks: a template and a dockers entry of its own, the
scripts of StarRocks (base_system), tables in object storage with a cache on local storage.

Authors: Patrick K. Erdelt
Copyright (C) 2026 Patrick K. Erdelt
SPDX-License-Identifier: AGPL-3.0-or-later
See LICENSE for details.
"""
import os
import subprocess
import tempfile
import unittest

from .test_clickhouse_keeper import _config, _dbms, _manifests, _of_kind
from tests.bash import BASH

_DOCKER = 'StarRocksS3'
_BASE = 'StarRocks'
_ENVIRONMENT = {
    'BEXHOMA_S3_ENDPOINT': 'http://store:3900', 'BEXHOMA_S3_REGION': 'region-1', 'BEXHOMA_S3_BUCKET': 'b1',
    'BEXHOMA_S3_PREFIX': 'data', 'BEXHOMA_S3_PATH_STYLE': 'true', 'BEXHOMA_S3_TLS_VERIFY': 'true',
    'BEXHOMA_S3_ACCESS_KEY': 'the-access-key', 'BEXHOMA_S3_SECRET_KEY': 'the-secret-key',
    'BEXHOMA_S3_CACHE_SIZE': '10Gi', 'SR_BE_mem_limit': '80%',
}


class StartScriptTest(unittest.TestCase):
    """The start script writes the mode, the cache and the storage volume from the variables of the bucket."""

    def setUp(self):
        self.bash = BASH
        if not self.bash:
            self.skipTest('bash not available')

    def _run(self, expected_exit=0, **environment):
        """Run the script up to the server start.

        :return: ``fe.conf``, ``be.conf``, the SQL of the storage volume, the output.
        """
        script = _dbms(_manifests(_DOCKER), 'Deployment')['command'][-1]
        with tempfile.TemporaryDirectory() as tmp:
            root = tmp.replace(os.sep, '/')
            for sub in ('fe/conf', 'be/conf', 'be/storage/datacache', 'be/storage/starlet_cache', 'tmp'):
                os.makedirs(os.path.join(tmp, sub))
            for name in ('fe', 'be'):
                with open(os.path.join(tmp, name, 'conf', f'{name}.conf'), 'w', encoding='utf-8') as f:
                    f.write('last_line = without newline')
            # the part in the background waits for the server
            start = script.index('rm -f /tmp/bexhoma-s3.done')
            script = script[:start] + 'echo "$AWS_ACCESS_KEY_ID $AWS_SECRET_ACCESS_KEY $AWS_REGION" >&2'
            script = script.replace('/tmp/', root + '/tmp/')
            result = subprocess.run([self.bash, '-c', script],
                                    env={**os.environ, **_ENVIRONMENT, 'SR_HOME': root, **environment},
                                    capture_output=True, text=True, timeout=60)
            self.assertEqual(result.returncode, expected_exit, result.stderr)
            if expected_exit:
                return result.stderr
            self.assertIn('the-access-key the-secret-key region-1', result.stderr)
            self.assertEqual(os.listdir(os.path.join(tmp, 'be', 'storage')), [], 'cache is not emptied')
            texts = []
            for path in ('fe/conf/fe.conf', 'be/conf/be.conf', 'tmp/bexhoma-s3.sql'):
                with open(os.path.join(tmp, path), encoding='utf-8') as f:
                    texts.append(f.read())
        for text in (*texts, result.stdout):
            for key in ('the-access-key', 'the-secret-key'):
                self.assertNotIn(key, text)
        return (*texts, result.stdout)

    def test_mode_is_written_at_every_start(self):
        fe, be, _, stdout = self._run()
        self.assertIn('run_mode = shared_data', fe.splitlines())
        self.assertIn('enable_load_volume_from_conf = false', fe.splitlines())
        self.assertIn('mem_limit = 80%', be.splitlines())
        self.assertIn('SR_BE_mem_limit=80%', stdout)

    def test_storage_volume(self):
        for environment, location in (({}, 's3://b1/data/starrocks'), ({'BEXHOMA_S3_PREFIX': 'bexhoma/x'}, 's3://b1/bexhoma/x/starrocks')):
            with self.subTest(location):
                _, _, sql, _ = self._run(**environment)
                self.assertIn(f'LOCATIONS = ("{location}")', sql)
                self.assertIn('"aws.s3.endpoint" = "http://store:3900"', sql)
                self.assertIn('"aws.s3.enable_path_style_access" = "true"', sql)
                self.assertIn('"aws.s3.use_aws_sdk_default_behavior" = "true"', sql)

    def test_cache_size(self):
        _, be, sql, _ = self._run()
        self.assertIn('datacache_disk_size = 10G', be.splitlines())
        self.assertIn('enable_datacache_disk_auto_adjust = false', be.splitlines())
        self.assertIn('skip_local_disk_cache = false;', sql)

    def test_without_cache(self):
        _, be, sql, _ = self._run(BEXHOMA_S3_CACHE_SIZE='0')
        self.assertNotIn('datacache_disk_size', be)
        self.assertIn('skip_local_disk_cache = true;', sql)

    def test_any_certificate_is_refused(self):
        self.assertIn('not supported by StarRocks', self._run(expected_exit=1, BEXHOMA_S3_TLS_VERIFY='false'))


class TemplateTest(unittest.TestCase):
    def test_differs_from_the_base_template_in_the_storage_only(self):
        s3, base = _manifests(_DOCKER), _manifests(_BASE)
        self.assertEqual([d for d in s3 if d['kind'] != 'Deployment'], [d for d in base if d['kind'] != 'Deployment'])
        mine, other = _dbms(s3, 'Deployment'), _dbms(base, 'Deployment')
        for key in other:
            if key not in ('command', 'env', 'readinessProbe'):
                self.assertEqual(mine[key], other[key], key)
        self.assertEqual([e for e in mine['env'] if e['name'] != 'BEXHOMA_S3_CACHE_SIZE'], other['env'])
        names = [_of_kind(manifests, 'Deployment')['metadata']['name'] for manifests in (s3, base)]
        self.assertNotEqual(*names)

    def test_ready_after_the_storage_volume(self):
        container = _dbms(_manifests(_DOCKER), 'Deployment')
        self.assertIn('/tmp/bexhoma-s3.done', container['readinessProbe']['exec']['command'][-1])


class ConfigurationTest(unittest.TestCase):
    def setUp(self):
        self.dockers = _config()['dockers']
        self.entry = self.dockers[_DOCKER]

    def test_scripts_and_benchmarks_of_the_base(self):
        self.assertEqual(self.entry['base_system'], _BASE)
        self.assertIs(self.entry['object_storage'], True)
        # Parquet in a bucket (ClickBench -xsrc) is an option of the base only
        base = {name: {key: value for key, value in benchmark.items() if key not in ('data_sources', 'variants')}
                for name, benchmark in self.dockers[_BASE]['benchmarks'].items()}
        self.assertEqual(self.entry['benchmarks'], base)
        self.assertFalse([name for name, benchmark in self.entry['benchmarks'].items() if benchmark.get('default')])

    def test_names_are_its_own(self):
        for key in ('storage_prefix', 'abbreviation'):
            self.assertEqual([d.get(key) for d in self.dockers.values()].count(self.entry[key]), 1, key)
        for key in ('alias', 'docker_alias'):
            values = [d['template'].get(key) for d in self.dockers.values() if 'template' in d]
            self.assertEqual(values.count(self.entry['template'][key]), 1, key)

    def test_metrics_of_tables_in_the_bucket(self):
        self.assertEqual(self.entry['monitor']['sut']['metrics'], ['starrocks', 'starrocks_shared_data'])

    def test_monitoring_selects_its_own_pods(self):
        self.assertEqual(self.entry['monitor']['sut']['discovery_config'].count(f'regex: bexhoma;sut;{_DOCKER}\n'), 2)


if __name__ == '__main__':
    unittest.main()
