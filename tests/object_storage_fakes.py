"""
A cluster with bucket claims and an S3 store in memory, for the tests of object storage.

:func:`add_object_storage` gives a stub cluster the real
:class:`~bexhoma.cluster.object_storage.ClusterObjectStorage`; only what is outside of bexhoma is
replaced: the API clients of Kubernetes, the exec into the dashboard pod (which runs the real
:mod:`bexhoma.object_storage_client`) and boto3.

Authors: Patrick K. Erdelt
Copyright (C) 2026 Patrick K. Erdelt
SPDX-License-Identifier: AGPL-3.0-or-later
See LICENSE for details.
"""
from __future__ import annotations

import base64
import datetime
import io
import json
import types

import yaml
from kubernetes.client.rest import ApiException

from bexhoma import object_storage_client
from bexhoma.cluster.api import ClusterApi
from bexhoma.cluster.object_storage import ClusterObjectStorage
from bexhoma.object_storage import parse_stores

ACCESS_KEY = 'AKIA-TEST-ACCESS'
SECRET_KEY = 'very/secret+value'

STORES = {
    'ceph': {'source': 'claim', 'storage_class': 'rook-ceph-bucket'},
    'aws': {'source': 'static', 'endpoint': 'https://s3.example.org', 'region': 'eu-central-1', 'path_style': False,
            'bucket': 'my-bucket', 'prefix': 'bexhoma', 'secret': 'my-s3'},
    'garage': {'source': 'garage', 'storage_class': 'nvme', 'storage_size': '20Gi'},
}


class S3Error(Exception):
    """Like botocore's ClientError."""

    def __init__(self, code):
        super().__init__(f'An error occurred ({code})')
        self.response = {'Error': {'Code': code}}


class FakeS3:
    """The calls of a boto3 S3 client that bexhoma uses; two objects per page.

    :param objects: ``(bucket, key)`` to content, changed in place.
    """

    def __init__(self, objects=None):
        self.objects = {} if objects is None else objects
        self.fail = {}          # method -> error code
        self.deleted = []       # keys in the order of their deletion
        self.uploads = []       # keys of unfinished multipart uploads

    def _call(self, name):
        if name in self.fail:
            raise S3Error(self.fail[name])

    def put_object(self, Bucket, Key, Body):
        self._call('put_object')
        self.objects[(Bucket, Key)] = Body

    def get_object(self, Bucket, Key):
        self._call('get_object')
        if (Bucket, Key) not in self.objects:
            raise S3Error('NoSuchKey')
        return {'Body': io.BytesIO(self.objects[(Bucket, Key)])}

    def delete_object(self, Bucket, Key):
        self._call('delete_object')
        self.objects.pop((Bucket, Key), None)
        self.deleted.append(Key)

    def delete_objects(self, Bucket, Delete):
        self._call('delete_objects')
        for entry in Delete['Objects']:
            self.objects.pop((Bucket, entry['Key']), None)
            self.deleted.append(entry['Key'])
        return {}

    def list_objects_v2(self, Bucket, Prefix='', Delimiter='', ContinuationToken=None):
        self._call('list_objects_v2')
        keys = sorted(key for bucket, key in self.objects if bucket == Bucket and key.startswith(Prefix))
        if Delimiter:
            prefixes = sorted({Prefix + key[len(Prefix):].split(Delimiter)[0] + Delimiter
                               for key in keys if Delimiter in key[len(Prefix):]})
            return {'CommonPrefixes': [{'Prefix': prefix} for prefix in prefixes], 'IsTruncated': False}
        rest = [key for key in keys if ContinuationToken is None or key > ContinuationToken]
        page = rest[:2]
        answer = {'Contents': [{'Key': key, 'Size': len(self.objects[(Bucket, key)])} for key in page],
                  'IsTruncated': len(rest) > 2}
        if answer['IsTruncated']:
            answer['NextContinuationToken'] = page[-1]
        return answer

    def list_multipart_uploads(self, Bucket, Prefix=''):
        return {'Uploads': [{'Key': key, 'UploadId': '1'} for key in self.uploads if key.startswith(Prefix)]}

    def abort_multipart_upload(self, Bucket, Key, UploadId):
        self.uploads.remove(Key)


class FakeClaims:
    """``CustomObjectsApi`` with claims in memory: bound at once, with ConfigMap and Secret."""

    def __init__(self, log):
        self.claims = {}
        self.log = log
        self.phase = 'Bound'
        self.error = None

    def _check(self, name):
        if self.error is not None:
            raise ApiException(status=self.error)
        if name is not None and name not in self.claims:
            raise ApiException(status=404)

    def get_namespaced_custom_object(self, group, version, namespace, plural, name):
        self._check(name)
        return self.claims[name]

    def list_namespaced_custom_object(self, group, version, namespace, plural, label_selector=''):
        self._check(None)
        wanted = dict(part.split('=') for part in label_selector.split(','))
        return {'items': [claim for claim in self.claims.values()
                          if wanted.items() <= claim['metadata']['labels'].items()]}

    def create_namespaced_custom_object(self, group, version, namespace, plural, body):
        self._check(None)
        name = body['metadata']['name']
        if name in self.claims:
            raise ApiException(status=409)
        self.claims[name] = {**body, 'status': {'phase': self.phase}}
        self.log.append(f'create claim {name}')

    def delete_namespaced_custom_object(self, group, version, namespace, plural, name):
        self._check(name)
        del self.claims[name]
        self.log.append(f'delete claim {name}')


class FakeCore:
    """``CoreV1Api``: ConfigMap and Secret of the claims, and the Secrets of ``static`` stores."""

    def __init__(self, claims):
        self.claims = claims
        self.secrets = {'my-s3': {'AWS_ACCESS_KEY_ID': ACCESS_KEY, 'AWS_SECRET_ACCESS_KEY': SECRET_KEY}}

    def read_namespaced_config_map(self, name, namespace):
        if name not in self.claims.claims:
            raise ApiException(status=404)
        return types.SimpleNamespace(data={
            'BUCKET_HOST': 'rgw.store.svc', 'BUCKET_PORT': '80', 'BUCKET_NAME': f'bexhoma-of-{name}',
            'BUCKET_REGION': ''})

    def list_namespaced_persistent_volume_claim(self, namespace, label_selector=''):
        return types.SimpleNamespace(items=[])

    def read_namespaced_secret(self, name, namespace):
        data = self.secrets.get(name)
        if name in self.claims.claims:
            data = {'AWS_ACCESS_KEY_ID': ACCESS_KEY, 'AWS_SECRET_ACCESS_KEY': SECRET_KEY}
        if data is None:
            raise ApiException(status=404)
        return types.SimpleNamespace(data={
            key: base64.b64encode(value.encode()).decode() for key, value in data.items()})


class FakeGarage:
    """``AppsV1Api`` for the Deployment of a Garage: created from its manifest, with a new uid each time.

    :param cluster: The stub cluster; its functions that create and delete are replaced or wrapped.
    :param fake: Log and Secrets of the fake store.
    """

    def __init__(self, cluster, fake):
        self.deployments = {}
        self.documents = {}
        self.log = fake.log
        self.started = 0
        create = getattr(cluster, 'create_object_from_file', None)
        delete = getattr(cluster, 'delete_deployment', lambda name: None)

        def create_object(filename):
            with open(filename, encoding='utf-8') as file:
                documents = list(yaml.safe_load_all(file))
            if documents[0]['metadata']['labels'].get('component') != 'objectstore':
                return create(filename)
            for document in documents:
                self.documents[document['kind']] = document
                if document['kind'] == 'Deployment':
                    self.started += 1
                    self.deployments[document['metadata']['name']] = types.SimpleNamespace(metadata=types.SimpleNamespace(
                        uid=f'uid-{self.started}', deletion_timestamp=None))
                    self.log.append('start garage')
            return True

        def delete_deployment(name):
            if self.deployments.pop(name, None) is None:
                return delete(name)
            self.log.append('delete garage')
            fake.s3.objects.clear()

        def apply_secret(document):
            self.documents['Secret'] = document
            cluster.v1core.secrets[document['metadata']['name']] = document['stringData']
            return True

        cluster.create_object_from_file = create_object
        cluster.delete_deployment = delete_deployment
        cluster.delete_service = lambda name: None
        cluster.apply_secret = apply_secret

    def read_namespaced_deployment(self, name, namespace):
        if name not in self.deployments:
            raise ApiException(status=404)
        return self.deployments[name]

    def being_deleted(self, name):
        self.deployments[name].metadata.deletion_timestamp = datetime.datetime(2026, 1, 1)


def add_object_storage(cluster, stores=('ceph',)):
    """Give a stub cluster object stores in memory.

    :param cluster: A :class:`tests.stubs.StubCluster`; its ``api`` keeps the functions it has.
    :param stores: Names of the stores of :data:`STORES` it declares.
    :return: ``log`` (what happened, in order), ``claims`` (:class:`FakeClaims`), ``s3`` (:class:`FakeS3`).
    """
    fake = types.SimpleNamespace(log=[])
    fake.claims = FakeClaims(fake.log)
    fake.s3 = FakeS3()
    fake.pods = []
    cluster.v1custom = fake.claims
    cluster.v1core = FakeCore(fake.claims)
    if 'garage' in stores:
        fake.garage = cluster.v1apps = FakeGarage(cluster, fake)
        cluster.contextdata = {'service_sut': '{service}.{namespace}.svc.cluster.local'}
    cluster.cluster_access = lambda: None
    cluster.wait = lambda *args, **kwargs: None
    cluster._report_api_error = lambda *args, **kwargs: None
    cluster.api._call_api = ClusterApi(cluster)._call_api
    cluster.api.list_pods_full = lambda **labels: [
        pod for pod in fake.pods
        if all(pod.metadata.labels.get(key) == value for key, value in labels.items() if value)]

    def execute(command, data, pod, container='', timeout=0):
        program, request = map(json.loads, data.splitlines())
        assert 'def main():' in program
        fake.log.append(f"s3 {request['op']} {request['prefix']}".strip())
        assert not any(key in ' '.join(command) for key in (ACCESS_KEY, SECRET_KEY))
        return json.dumps(object_storage_client.run(request, client=fake.s3)) + '\n', ''

    cluster.exec.execute_with_input_in_pod = execute
    cluster.components.get_dashboard_pod_name = lambda *args, **kwargs: 'dashboard'
    cluster.object_stores = parse_stores({name: STORES[name] for name in stores})
    cluster.object_storage = ClusterObjectStorage(cluster)
    return fake


def pod(name, **labels):
    """A pod with labels, for ``fake.pods``."""
    return types.SimpleNamespace(metadata=types.SimpleNamespace(name=name, labels=labels))
