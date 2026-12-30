"""
The S3 code of bexhoma against a real store: Garage in a container (#1068).

Runs only with ``BEXHOMA_TEST_GARAGE=1``; needs Docker and boto3. The CI job ``s3-garage`` of
``.github/workflows/tests-s3.yml`` runs it. The container has the image, command and configuration of
the store that bexhoma starts for ``'source': 'garage'``.

Authors: Patrick K. Erdelt
Copyright (C) 2026 Patrick K. Erdelt
SPDX-License-Identifier: AGPL-3.0-or-later
See LICENSE for details.
"""
from __future__ import annotations

import json
import os
import socket
import subprocess
import tempfile
import time
import types
import unittest
import uuid
from pathlib import Path
from unittest import mock

from bexhoma import object_storage, object_storage_client
from bexhoma.cluster.garage import GARAGE_TEMPLATE, garage_config, garage_documents, garage_keys
from bexhoma.cluster.object_storage import ClusterObjectStorage

TEMPLATE = Path(__file__).resolve().parent.parent / 'k8s' / GARAGE_TEMPLATE
HOST = 'garage.test'


def docker(*arguments, **kwargs) -> str:
    """Output of a docker command."""
    return subprocess.run(['docker', *arguments], check=True, capture_output=True, text=True, **kwargs).stdout.strip()


@unittest.skipUnless(os.environ.get('BEXHOMA_TEST_GARAGE') == '1', 'needs Docker: set BEXHOMA_TEST_GARAGE=1')
class GarageTest(unittest.TestCase):
    """Every S3 operation of bexhoma, with both ways to address a bucket."""

    @classmethod
    def setUpClass(cls):
        declared = object_storage.parse_store('garage', {'source': 'garage', 'storage_class': 'x'})
        store = object_storage.garage_store(declared, 'bexhoma', '1', HOST)
        container = garage_documents(TEMPLATE.read_text(encoding='utf-8'), store, '1')[
            'Deployment']['spec']['template']['spec']['containers'][0]
        cls.keys = garage_keys()
        environment = {
            entry['name']: entry['value'] if 'value' in entry else cls.keys[entry['valueFrom']['secretKeyRef']['key']]
            for entry in container['env']}
        cls.name = f'bexhoma-test-garage-{uuid.uuid4().hex[:8]}'
        entrypoint, *command = container['command']
        docker('create', '--name', cls.name, '-p', '127.0.0.1::3900', *[part for name in environment for part in ('-e', name)],
               '--entrypoint', entrypoint, container['image'], *command, env={**os.environ, **environment})
        cls.addClassCleanup(docker, 'rm', '-f', '-v', cls.name)
        with tempfile.TemporaryDirectory() as folder:
            config = Path(folder) / 'garage.toml'
            config.write_text(garage_config(HOST, store.region), encoding='utf-8')
            docker('cp', str(config), f'{cls.name}:/etc/garage.toml')
        docker('start', cls.name)
        port = docker('port', cls.name, '3900/tcp').rsplit(':', 1)[1]
        cls.endpoint = f'http://{HOST}:{port}'
        # garage.test and bexhoma.garage.test are this computer
        resolve = socket.getaddrinfo

        def getaddrinfo(host, *args, **kwargs):
            if isinstance(host, bytes):
                host = host.decode()
            return resolve('127.0.0.1' if str(host).endswith(HOST) else host, *args, **kwargs)
        patch = mock.patch('socket.getaddrinfo', getaddrinfo)
        patch.start()
        cls.addClassCleanup(patch.stop)
        end = time.monotonic() + 60
        while True:
            answer = object_storage_client.run(cls.request('check', prefix='start'))
            if answer['ok']:
                return
            if time.monotonic() > end:
                raise AssertionError(f'Garage does not work: {answer}')
            time.sleep(1)

    @classmethod
    def request(cls, operation, path_style=True, **fields):
        return {'op': operation, 'endpoint': cls.endpoint, 'region': 'us-east-1', 'path_style': path_style,
                'access_key': cls.keys['AWS_ACCESS_KEY_ID'], 'secret_key': cls.keys['AWS_SECRET_ACCESS_KEY'],
                'bucket': 'bexhoma', **fields}

    def ok(self, operation, **fields):
        answer = object_storage_client.run(self.request(operation, **fields))
        self.assertTrue(answer['ok'], answer)
        return answer

    def client(self):
        return object_storage_client.make_client(self.request('check'), None)

    def test_life_of_a_prefix(self):
        """Marker, size, more objects than one page and one delete request hold, an unfinished upload."""
        from concurrent.futures import ThreadPoolExecutor
        for path_style in (True, False):
            with self.subTest(path_style=path_style):
                prefix, other = f'bexhoma/a-{path_style}', f'bexhoma/a-{path_style}-b'
                fields = {'prefix': prefix, 'path_style': path_style}
                self.assertEqual(self.ok('read', **fields)['marker'], None)
                marker = object_storage.marker_content('a', 'pair1', {'experiment': '42'}, 'now')
                self.ok('create', marker=marker, **fields)
                self.ok('create', marker=marker, **fields)
                client = self.client()
                with ThreadPoolExecutor(16) as pool:
                    list(pool.map(lambda i: client.put_object(Bucket='bexhoma', Key=f'{prefix}/{i}', Body=b'12345'),
                                  range(1050)))
                client.put_object(Bucket='bexhoma', Key=f'{other}/x', Body=b'1')
                client.create_multipart_upload(Bucket='bexhoma', Key=f'{prefix}/unfinished')
                size = self.ok('size', **fields)
                self.assertEqual((size['objects'], size['bytes']), (1050, 5250))
                self.assertEqual(self.ok('markers', prefix='bexhoma', path_style=path_style)['markers'], [marker])
                refused = object_storage_client.run(self.request('purge', name='a', pair='pair2', **fields))
                self.assertIn('another pair', refused['error'])
                self.assertEqual(self.ok('purge', name='a', pair='pair1', seconds=60, **fields)['deleted'], 1050)
                self.assertEqual(self.ok('read', **fields), {'ok': True, 'marker': None, 'objects': False})
                self.assertFalse(client.list_multipart_uploads(Bucket='bexhoma', Prefix=prefix + '/').get('Uploads'))
                self.assertEqual(self.ok('size', prefix=other)['objects'], 1)

    def test_errors_name_the_step(self):
        wrong = {**self.request('check'), 'secret_key': 'f' * 64}
        answer = object_storage_client.run(wrong)
        self.assertEqual((answer['ok'], answer['step']), (False, 'credentials' if 'Signature' in answer['error']
                                                          else 'permission'))
        self.assertNotIn('f' * 64, answer['error'])
        answer = object_storage_client.run({**self.request('check'), 'bucket': 'missing'})
        self.assertFalse(answer['ok'])
        self.assertIn(answer['step'], ('bucket', 'permission'))

    def test_the_way_through_the_dashboard(self):
        """ClusterObjectStorage: Secret, request on one line, answer; only the exec into the pod is replaced."""
        cluster = types.SimpleNamespace(
            namespace='x', appname='bexhoma', components=types.SimpleNamespace(get_dashboard_pod_name=lambda: 'pod'))
        store = object_storage.garage_store(
            object_storage.parse_store('garage', {'source': 'garage', 'storage_class': 'x'}), 'bexhoma', '1', HOST)
        storage = ClusterObjectStorage(cluster)
        storage._read_secret = lambda name, keys: [self.keys[key] for key in keys]

        def execute(command, data, **kwargs):
            return json.dumps(object_storage_client.run(json.loads(data.splitlines()[1]))), ''
        cluster.exec = types.SimpleNamespace(execute_with_input_in_pod=execute)
        bucket = object_storage.Bucket(store=store, name='b', endpoint=self.endpoint, bucket='bexhoma',
                                       prefix='bexhoma/b', secret='s', pair='p')
        storage.run_in(bucket, 'check')
        storage.run_in(bucket, 'create', marker=object_storage.marker_content('b', 'p', {'experiment': '1'}, 'now'))
        storage.purge(bucket)
        self.assertIsNone(storage.run_in(bucket, 'read')['marker'])

    def test_conditional_writes_are_not_enforced(self):
        """Documented in docs/Config.md; if this fails, Garage has learned them and the warning can go."""
        client = self.client()
        client.put_object(Bucket='bexhoma', Key='conditional', Body=b'1')
        client.put_object(Bucket='bexhoma', Key='conditional', Body=b'2', IfNoneMatch='*')
        self.assertEqual(client.get_object(Bucket='bexhoma', Key='conditional')['Body'].read(), b'2')

    def test_the_log_has_no_key(self):
        self.ok('check', prefix='log')
        log = subprocess.run(['docker', 'logs', self.name], capture_output=True, text=True)
        for name, key in self.keys.items():
            # without the log and the key in the message
            self.assertFalse(key in log.stdout + log.stderr, f'{name} is in the log of Garage')


if __name__ == '__main__':
    unittest.main()
