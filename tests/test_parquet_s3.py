"""
ClickBench on a Parquet file in a bucket (``-xsrc parquet-s3``) with real servers (#1073).

Runs only with ``BEXHOMA_TEST_PARQUET_S3`` set to the DBMS to test, e.g. ``PgDuckDB`` or
``PgDuckDB,ClickHouse,StarRocks``; needs Docker, boto3 and internet access (images, extensions of
DuckDB). The CI job ``parquet-s3`` of ``.github/workflows/tests-s3.yml`` runs it. The store is Garage
with the configuration of bexhoma. Each DBMS runs with the image, command and environment of its
template and the scripts of its folder, in the order bexhoma uses: schema, upload of the file,
post-load scripts.

Authors: Patrick K. Erdelt
Copyright (C) 2026 Patrick K. Erdelt
SPDX-License-Identifier: AGPL-3.0-or-later
See LICENSE for details.
"""
from __future__ import annotations

import ast
import datetime
import os
import re
import subprocess
import tempfile
import time
import unittest
import uuid
from pathlib import Path

import yaml

from bexhoma import object_storage, object_storage_client
from bexhoma.cluster.garage import GARAGE_TEMPLATE, garage_config, garage_documents, garage_keys

REPO = Path(__file__).resolve().parent.parent
SCRIPTS = REPO / 'experiments' / 'clickbench'
HOST = 'garage.test'
PREFIX = 'bexhoma/test'
SELECTED = [name for name in os.environ.get('BEXHOMA_TEST_PARQUET_S3', '').split(',') if name]
ROWS = 1000
# the client of each DBMS in its container, for one query with plain output
CLIENTS = {
    'PgDuckDB': ['psql', '-U', 'postgres', '-d', 'postgres', '-At', '-F', '\t', '-c'],
    'ClickHouse': ['clickhouse-client', '-q'],
    'StarRocks': ['mysql', '-h127.0.0.1', '-P9030', '-uroot', '-N', 'clickbench', '-e'],
}


def docker(*arguments, check=True, **kwargs) -> str:
    """Output of a docker command."""
    result = subprocess.run(['docker', *arguments], capture_output=True, text=True, encoding='utf-8', **kwargs)
    if check and result.returncode:
        raise AssertionError(f'docker {arguments[0]}: {result.stderr[-2000:]}{result.stdout[-2000:]}')
    return result.stdout.strip()


def columns() -> list:
    """Name and type of the 105 columns, from the table of ClickHouse (order of the file)."""
    text = (SCRIPTS / 'ClickHouse' / 'initschema-clickbench.sql').read_text(encoding='utf-8')
    return re.findall(r'(?m)^    (\w+) (\w+)(?:\(\d+\))? NOT NULL', text)


def write_parquet(path: Path) -> dict:
    """A file with the types of upstream's hits.parquet: times in seconds, dates in days, text as plain bytes.

    :return: What a query on the view must return.
    """
    import pyarrow as pa
    import pyarrow.parquet as pq
    start = int(datetime.datetime(2013, 7, 15, tzinfo=datetime.timezone.utc).timestamp())
    arrays = {}
    for name, kind in columns():
        kind = kind.upper()
        if kind in ('TIMESTAMP', 'DATETIME'):
            arrays[name] = pa.array([start + i for i in range(ROWS)], pa.int64())
        elif kind == 'DATE':
            arrays[name] = pa.array([start // 86400] * ROWS, pa.uint16())
        elif kind in ('BIGINT', 'INTEGER', 'INT', 'SMALLINT'):
            arrays[name] = pa.array([i % 100 for i in range(ROWS)],
                                    {'BIGINT': pa.int64(), 'SMALLINT': pa.int16()}.get(kind, pa.int32()))
        else:
            arrays[name] = pa.array([f'ä{i % 10}'.encode() if name != 'HitColor' else b'g' for i in range(ROWS)],
                                    pa.binary())
    pq.write_table(pa.table(arrays), path)
    return {'rows': ROWS, 'users': sum(i % 100 for i in range(ROWS)), 'last': '2013-07-15 00:16:39',
            'day': '2013-07-15', 'title': 'ä9'}


@unittest.skipUnless(SELECTED, 'needs Docker: set BEXHOMA_TEST_PARQUET_S3 to the DBMS')
class ParquetS3Test(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.id = uuid.uuid4().hex[:8]
        cls.config = ast.literal_eval((REPO / 'k8s-cluster.config').read_text(encoding='utf-8'))
        cls.network = f'bexhoma-test-{cls.id}'
        docker('network', 'create', cls.network)
        cls.addClassCleanup(docker, 'network', 'rm', cls.network)
        declared = object_storage.parse_store('garage', {'source': 'garage', 'storage_class': 'x'})
        store = object_storage.garage_store(declared, 'bexhoma', '1', HOST)
        container = garage_documents((REPO / 'k8s' / GARAGE_TEMPLATE).read_text(encoding='utf-8'), store, '1')[
            'Deployment']['spec']['template']['spec']['containers'][0]
        cls.keys = garage_keys()
        environment = {
            entry['name']: entry['value'] if 'value' in entry else cls.keys[entry['valueFrom']['secretKeyRef']['key']]
            for entry in container['env']}
        name = f'bexhoma-test-garage-{cls.id}'
        entrypoint, *command = container['command']
        docker('create', '--name', name, '--network', cls.network, '--network-alias', HOST, '-p', '127.0.0.1::3900',
               *[part for key in environment for part in ('-e', key)], '--entrypoint', entrypoint,
               container['image'], *command, env={**os.environ, **environment})
        cls.addClassCleanup(docker, 'rm', '-f', '-v', name)
        with tempfile.TemporaryDirectory() as folder:
            config = Path(folder) / 'garage.toml'
            config.write_text(garage_config(HOST, store.region), encoding='utf-8')
            docker('cp', str(config), f'{name}:/etc/garage.toml')
        docker('start', name)
        port = docker('port', name, '3900/tcp').rsplit(':', 1)[1]
        cls.request = {'endpoint': f'http://127.0.0.1:{port}', 'region': store.region, 'path_style': True,
                       'access_key': cls.keys['AWS_ACCESS_KEY_ID'], 'secret_key': cls.keys['AWS_SECRET_ACCESS_KEY'],
                       'bucket': 'bexhoma'}
        end = time.monotonic() + 60
        while not (answer := object_storage_client.run({'op': 'check', 'prefix': 'start', **cls.request}))['ok']:
            if time.monotonic() > end:
                raise AssertionError(f'Garage does not work: {answer}')
            time.sleep(1)

    def _start(self, dbms: str, variant: dict) -> str:
        """Start the server with image, command and environment of the template."""
        documents = yaml.safe_load_all((REPO / 'k8s' / variant['sut_template']).read_text(encoding='utf-8'))
        container = next(c for d in documents if d and d['kind'] == 'Deployment'
                         for c in d['spec']['template']['spec']['containers'] if c['name'] == 'dbms')
        environment = {e['name']: str(e['value']) for e in container.get('env', []) if 'value' in e}
        environment.update({
            'BEXHOMA_S3_ENDPOINT': f'http://{HOST}:3900', 'BEXHOMA_S3_REGION': self.request['region'],
            'BEXHOMA_S3_BUCKET': 'bexhoma', 'BEXHOMA_S3_PREFIX': f'{PREFIX}/{dbms}', 'BEXHOMA_S3_PATH_STYLE': 'true',
            'BEXHOMA_S3_TLS_VERIFY': 'true', 'BEXHOMA_S3_ACCESS_KEY': self.request['access_key'],
            'BEXHOMA_S3_SECRET_KEY': self.request['secret_key']})
        command = [*container.get('command', []), *container.get('args', [])]
        name = f'bexhoma-test-{dbms.lower()}-{self.id}'
        # PostgreSQL uses io_uring, which the default profile of Docker forbids
        docker('run', '-d', '--name', name, '--network', self.network, '--security-opt', 'seccomp=unconfined',
               '--shm-size', '1g', *[part for key in environment for part in ('-e', key)],
               *(['--entrypoint', command[0]] if container.get('command') else []), container['image'],
               *(command[1:] if container.get('command') else command), env={**os.environ, **environment})
        self.addCleanup(docker, 'rm', '-f', '-v', name)
        docker('cp', str(SCRIPTS / variant['script_folder']), f'{name}:/tmp/scripts')
        hook = container.get('lifecycle', {}).get('postStart', {}).get('exec', {}).get('command')
        if hook:
            docker('exec', name, *hook)
        return name

    def _wait(self, name: str, query: list):
        """Until the server answers three times in a row: the images restart it once after their setup."""
        end, good = time.monotonic() + 240, 0
        while good < 3:
            result = subprocess.run(['docker', 'exec', name, *query], capture_output=True)
            good = good + 1 if result.returncode == 0 else 0
            if time.monotonic() > end:
                raise AssertionError(docker('logs', '--tail', '40', name))
            time.sleep(1)

    def _scripts(self, name: str, load_command: str, key: str) -> str:
        """Run the scripts of a step as bexhoma does; a missing script is skipped, a failure fails the test."""
        output = ''
        for script in self.config['volumes']['clickbench']['initscripts'][key]:
            path = f'/tmp/scripts/{script}'
            if subprocess.run(['docker', 'exec', name, 'test', '-f', path], capture_output=True).returncode:
                continue
            command = (f'sh -e {path}' if script.endswith('.sh') else
                       load_command.format(scriptname=path, database=self.database, service_name='', namespace=''))
            output += docker('exec', name, 'sh', '-c', command)
        return output

    def _backend_counters(self, name: str) -> dict:
        """The series the S3 metrics of StarRocks read, from its own endpoint: metric key to value."""
        monitor = self.config['credentials']['k8s']['monitor']
        text = docker('exec', name, 'curl', '-s', 'http://127.0.0.1:8040/metrics')
        values = {}
        for metric_set in self.config['dockers']['StarRocks']['monitor']['sut']['metrics']:
            for key, metric in monitor[metric_set]['metrics'].items():
                if metric.get('needs') == 'object_storage':
                    series = re.search(r'sum\((.*?)\)', metric['query'].format()).group(1)
                    found = re.search(rf'(?m)^{re.escape(series)} (\S+)$', text)
                    self.assertIsNotNone(found, f'{key}: the server has no {series}')
                    values[key] = float(found.group(1))
        return values

    def test_queries(self):
        for dbms in SELECTED:
            with self.subTest(dbms):
                entry = self.config['dockers'][dbms]
                variant = next(v for v in entry['benchmarks']['clickbench']['variants'] if 'parquet-s3' in v['when'])
                self.database = {'PgDuckDB': 'postgres', 'ClickHouse': 'default', 'StarRocks': 'clickbench'}[dbms]
                name = self._start(dbms, variant)
                ready = {'StarRocks': ['bash', '-c', 'cd /data/deploy && ./health_check.sh']}
                self._wait(name, ready.get(dbms, [*CLIENTS[dbms], 'SELECT 1']))
                # before anything is read: the metrics of the loading phase need the series, too
                before = self._backend_counters(name) if dbms == 'StarRocks' else {}
                self._scripts(name, entry['loadData'], 'Schema')
                with tempfile.TemporaryDirectory() as folder:
                    path = Path(folder) / 'hits.parquet'
                    expected = write_parquet(path)
                    client = object_storage_client.make_client(self.request, None)
                    client.put_object(Bucket='bexhoma', Key=f'{PREFIX}/{dbms}/hits.parquet', Body=path.read_bytes())
                output = self._scripts(name, entry['loadData'], 'Index_and_Statistics')
                self.assertIn(str(ROWS), output)
                row = docker('exec', name, *CLIENTS[dbms],
                             'SELECT count(*), sum(UserID), max(EventTime), max(EventDate), max(Title) FROM hits')
                self.assertEqual(row.split('\t'), [str(value) for value in expected.values()])
                # a condition on a column that is converted
                row = docker('exec', name, *CLIENTS[dbms],
                             "SELECT count(*) FROM hits "
                             "WHERE EventDate >= '2013-07-01' AND EventTime < '2013-07-15 00:01:00'")
                self.assertEqual(row, '60')
                if before:
                    key = 'starrocks_s3_files_read'
                    self.assertGreater(self._backend_counters(name)[key], before[key])
                log = subprocess.run(['docker', 'logs', name], capture_output=True, text=True, encoding='utf-8')
                for key, value in self.keys.items():
                    # without the output and the key in the message
                    self.assertFalse(value in output + log.stdout + log.stderr, f'{key} is in the output of {dbms}')


if __name__ == '__main__':
    unittest.main()
