"""
Tests for ClickHouse with its tables in object storage (issue #1072).

ClickHouseS3 is an opt-in variant of ClickHouse: a template and a dockers entry of its own, the
scripts of ClickHouse (base_system), tables on an S3 disk with a cache on local storage.

Authors: Patrick K. Erdelt
Copyright (C) 2026 Patrick K. Erdelt
SPDX-License-Identifier: AGPL-3.0-or-later
See LICENSE for details.
"""
import os
import shutil
import subprocess
import tempfile
import unittest
import xml.etree.ElementTree as ET

from .test_clickhouse_keeper import _config, _dbms, _manifests, _of_kind

_DOCKER = 'ClickHouseS3'
_BASE = 'ClickHouse'
_LOGS = ('query_log', 'part_log', 'opentelemetry_span_log')
_ENVIRONMENT = {
    'BEXHOMA_S3_ENDPOINT': 'http://store:3900', 'BEXHOMA_S3_REGION': 'region-1', 'BEXHOMA_S3_BUCKET': 'b1',
    'BEXHOMA_S3_PREFIX': 'data', 'BEXHOMA_S3_PATH_STYLE': 'true', 'BEXHOMA_S3_TLS_VERIFY': 'true',
    'BEXHOMA_S3_ACCESS_KEY': 'the-access-key', 'BEXHOMA_S3_SECRET_KEY': 'the-secret-key',
    'BEXHOMA_S3_CACHE_SIZE': '10Gi',
}


class StartScriptTest(unittest.TestCase):
    """The start script writes the disks and the policy from the variables of the bucket."""

    def setUp(self):
        self.bash = shutil.which('bash')
        if not self.bash:
            self.skipTest('bash not available')

    def _run(self, ca=False, **environment):
        """Run the script up to the server start.

        :return: The configuration as XML, its text, and what the script left behind.
        """
        script = _dbms(_manifests(_DOCKER), 'Deployment')['command'][-1]
        with tempfile.TemporaryDirectory() as tmp:
            root = tmp.replace(os.sep, '/')
            for sub in ('config.d', 'users.d', 'caches/bexhoma-s3', 'ca'):
                os.makedirs(os.path.join(tmp, sub))
            with open(os.path.join(tmp, 'caches', 'bexhoma-s3', 'old'), 'w', encoding='utf-8') as f:
                f.write('segment of the previous repetition')
            with open(os.path.join(tmp, 'config.xml'), 'w', encoding='utf-8', newline='\n') as f:
                f.write(''.join(f'    <{log}>\n    </{log}>\n' for log in _LOGS))
            if ca:
                with open(os.path.join(tmp, 'ca', 'ca.crt'), 'w', encoding='utf-8') as f:
                    f.write('certificate')
            script = script.replace('/etc/clickhouse-server/', root + '/').replace('/etc/bexhoma-s3-ca/', root + '/ca/')
            script = script.replace('/var/lib/clickhouse/', root + '/')
            script = script.replace('exec /entrypoint.sh', 'echo "$AWS_ACCESS_KEY_ID $AWS_SECRET_ACCESS_KEY"')
            result = subprocess.run([self.bash, '-c', script], env={**os.environ, **_ENVIRONMENT, **environment},
                                    capture_output=True, text=True, timeout=60)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(result.stdout.split(), ['the-access-key', 'the-secret-key'])
            self.assertFalse(os.path.exists(os.path.join(tmp, 'caches', 'bexhoma-s3')), 'cache is not emptied')
            with open(os.path.join(tmp, 'config.d', 'bexhoma-s3.xml'), encoding='utf-8') as f:
                text = f.read()
        return ET.fromstring(text), text

    def test_disk_with_cache(self):
        root, text = self._run()
        disks = root.find('storage_configuration').find('disks')
        self.assertEqual(disks.find('s3').findtext('endpoint'), 'http://store:3900/b1/data/clickhouse/')
        self.assertEqual(disks.find('s3').findtext('region'), 'region-1')
        self.assertEqual(disks.find('s3_cache').findtext('disk'), 's3')
        self.assertEqual(disks.find('s3_cache').findtext('max_size'), '10Gi')
        self.assertEqual(root.findtext('storage_configuration/policies/s3/volumes/main/disk'), 's3_cache')
        self.assertEqual(root.findtext('merge_tree/storage_policy'), 's3')
        self.assertIsNone(root.find('openSSL'))
        # ClickHouse writes its merged configuration to the volume
        for key in ('the-access-key', 'the-secret-key'):
            self.assertNotIn(key, text)

    def test_without_cache(self):
        root, _ = self._run(BEXHOMA_S3_CACHE_SIZE='0')
        self.assertIsNone(root.find('storage_configuration/disks/s3_cache'))
        self.assertEqual(root.findtext('storage_configuration/policies/s3/volumes/main/disk'), 's3')

    def test_endpoint(self):
        for environment, endpoint in (
                ({'BEXHOMA_S3_PREFIX': 'bexhoma/x'}, 'http://store:3900/b1/bexhoma/x/clickhouse/'),
                ({'BEXHOMA_S3_PATH_STYLE': 'false', 'BEXHOMA_S3_ENDPOINT': 'https://s3.example.org'},
                 'https://b1.s3.example.org/data/clickhouse/')):
            with self.subTest(endpoint):
                root, _ = self._run(**environment)
                self.assertEqual(root.findtext('storage_configuration/disks/s3/endpoint'), endpoint)

    def test_certificates(self):
        root, _ = self._run(ca=True)
        self.assertTrue(root.findtext('openSSL/client/caConfig').endswith('/ca.crt'))
        root, _ = self._run(BEXHOMA_S3_TLS_VERIFY='false')
        self.assertEqual(root.findtext('openSSL/client/verificationMode'), 'none')

    def test_system_tables_stay_on_local_storage(self):
        root, _ = self._run()
        for log in ('query_log', 'part_log'):
            self.assertEqual(root.findtext(f'{log}/storage_policy'), 'default')
        self.assertEqual(root.find('opentelemetry_span_log').attrib, {'remove': '1'})


class TemplateTest(unittest.TestCase):
    def test_differs_from_the_base_template_in_the_storage_only(self):
        s3, base = _manifests(_DOCKER), _manifests(_BASE)
        self.assertEqual([d for d in s3 if d['kind'] != 'Deployment'], [d for d in base if d['kind'] != 'Deployment'])
        mine, other = _dbms(s3, 'Deployment'), _dbms(base, 'Deployment')
        for key in other:
            if key not in ('command', 'env'):
                self.assertEqual(mine[key], other[key], key)
        end = 'exec /entrypoint.sh'
        self.assertTrue(mine['command'][-1].startswith(other['command'][-1].split(end)[0]))
        self.assertEqual([e for e in mine['env'] if e['name'] != 'BEXHOMA_S3_CACHE_SIZE'], other['env'])
        names = [_of_kind(manifests, 'Deployment')['metadata']['name'] for manifests in (s3, base)]
        self.assertNotEqual(*names)


class ConfigurationTest(unittest.TestCase):
    def setUp(self):
        self.dockers = _config()['dockers']
        self.entry = self.dockers[_DOCKER]

    def test_scripts_and_benchmarks_of_the_base(self):
        self.assertEqual(self.entry['base_system'], _BASE)
        self.assertIs(self.entry['object_storage'], True)
        self.assertEqual(sorted(self.entry['benchmarks']), sorted(self.dockers[_BASE]['benchmarks']))
        for name, benchmark in self.entry['benchmarks'].items():
            self.assertFalse(benchmark.get('default'), 'opt-in')
            for key in ('loading_template', 'refresh_template', 'reset_scripts'):
                self.assertEqual(benchmark.get(key), self.dockers[_BASE]['benchmarks'][name].get(key))

    def test_names_are_its_own(self):
        for key in ('storage_prefix', 'abbreviation'):
            self.assertEqual([d.get(key) for d in self.dockers.values()].count(self.entry[key]), 1, key)
        for key in ('alias', 'docker_alias'):
            values = [d['template'].get(key) for d in self.dockers.values() if 'template' in d]
            self.assertEqual(values.count(self.entry['template'][key]), 1, key)

    def test_monitoring_selects_its_own_pods(self):
        self.assertIn(f'regex: bexhoma;sut;{_DOCKER}\n', self.entry['monitor']['sut']['discovery_config'])


if __name__ == '__main__':
    unittest.main()
