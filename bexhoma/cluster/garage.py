"""
Garage as the S3 store of one experiment: a store of ``object_stores`` with source ``garage``.

For checks of compatibility, not of performance: a second implementation of S3 shows where bexhoma
or a DBMS relies on the behaviour of another one.

:class:`ClusterGarage` (``cluster.object_storage.garage``) starts one pod per experiment. Its
Deployment is the Kubernetes owner of everything that is worthless without it: its volume, its
Secret, and the volumes of the SUTs whose tables lie in it. Whoever deletes the Deployment - the end
of the experiment, ``bexhoma stop -e``, ``kubectl`` - removes them all.

Garage ignores the conditions of conditional writes (``If-None-Match``, ``If-Match``) and answers
as if they were met. A system that relies on them must not be used with it.

Authors: Patrick K. Erdelt
Copyright (C) 2026 Patrick K. Erdelt
SPDX-License-Identifier: AGPL-3.0-or-later
See LICENSE for details.
"""
from __future__ import annotations

import secrets
import time
from pathlib import Path
from typing import TYPE_CHECKING, Optional
from urllib.parse import urlsplit

import yaml

from ..object_storage import SECRET_KEYS, DashboardError, ObjectStorageError, ObjectStore, garage_name
from .api import API_NOT_CALLED

if TYPE_CHECKING:
    from ..clusters import Kubernetes

__all__ = ['ClusterGarage', 'GARAGE_TEMPLATE', 'garage_config', 'garage_keys', 'garage_documents']

#: Manifest template: Service, Deployment and volume.
GARAGE_TEMPLATE = 'deploymenttemplate-bexhoma-garage.yml'
#: ``component`` label of all its objects.
GARAGE_COMPONENT = 'objectstore'
#: Seconds to wait until a new Garage answers (volume, image, start).
START_TIMEOUT_SECONDS = 600
#: Seconds to wait until its volumes are gone.
STOP_TIMEOUT_SECONDS = 600


def garage_config(host: str, region: str) -> str:
    """The configuration file of Garage, without any secret (those come from its environment).

    :param host: Host name of the S3 endpoint; the bucket is also reachable as ``<bucket>.<host>``.
    :param region: Region of the store.
    :rtype: str
    """
    # IPv4: on a node without IPv6, Garage ends at once when it binds to [::]
    return f'''metadata_dir = "/var/lib/garage/meta"
data_dir = "/var/lib/garage/data"
db_engine = "sqlite"
replication_factor = 1
rpc_bind_addr = "127.0.0.1:3901"
rpc_public_addr = "127.0.0.1:3901"

[s3_api]
s3_region = "{region}"
api_bind_addr = "0.0.0.0:3900"
root_domain = ".{host}"
'''


def garage_keys() -> dict:
    """New random keys in the form Garage demands: keys of the Secret to values. Never log or print them."""
    access_key, secret_key = SECRET_KEYS
    return {access_key: 'GK' + secrets.token_hex(12), secret_key: secrets.token_hex(32),
            'rpc-secret': secrets.token_hex(32)}


def garage_documents(template: str, store: ObjectStore, experiment: str) -> dict:
    """The manifest of the Garage of an experiment.

    :param template: Text of the template.
    :param store: The store, as :func:`bexhoma.object_storage.garage_store` returns it.
    :param experiment: Code of the experiment.
    :return: ``kind`` of the document to the document.
    :rtype: dict[str, dict]
    """
    documents = {document['kind']: document for document in yaml.safe_load_all(template)}
    name = store.secret
    for document in documents.values():
        document['metadata']['name'] = name
        document['metadata']['labels']['experiment'] = experiment
    documents['Service']['spec']['selector']['experiment'] = experiment
    deployment = documents['Deployment']['spec']
    deployment['selector']['matchLabels']['experiment'] = experiment
    deployment['template']['metadata']['labels']['experiment'] = experiment
    pod = deployment['template']['spec']
    pod['hostname'], pod['subdomain'] = store.bucket, name
    for volume in pod['volumes']:
        if 'persistentVolumeClaim' in volume:
            volume['persistentVolumeClaim']['claimName'] = name
        if 'secret' in volume:
            volume['secret']['secretName'] = name
    for entry in pod['containers'][0]['env']:
        if entry['name'] == 'GARAGE_DEFAULT_BUCKET':
            entry['value'] = store.bucket
        if 'valueFrom' in entry:
            entry['valueFrom']['secretKeyRef']['name'] = name
    volume = documents['PersistentVolumeClaim']['spec']
    volume['storageClassName'] = store.storage_class
    volume['resources']['requests']['storage'] = store.storage_size
    return documents


class ClusterGarage:
    """Starts and stops the Garage of an experiment (``cluster.object_storage.garage``).

    :param cluster: The cluster object.
    """

    def __init__(self, cluster: Kubernetes) -> None:
        self._cluster = cluster

    def _call(self, name: str, call, client: str):
        """Send a request; ``None`` if the object does not exist.

        :raises ObjectStorageError: The API did not answer.
        """
        reply = self._cluster.api._call_api(name, call, client=client)
        if reply is API_NOT_CALLED:
            raise ObjectStorageError(f'Garage: the cluster did not answer ({name})')
        return reply

    def owner(self, experiment: str) -> Optional[dict]:
        """Reference to the Deployment, for ``ownerReferences`` of what must not outlive it.

        :param experiment: Code of the experiment.
        :return: The reference, or ``None`` if this experiment has no Garage.
        :raises ObjectStorageError: The cluster did not answer.
        """
        name = garage_name(self._cluster.appname, experiment)
        deployment = self._call(
            'AppsV1Api->read_namespaced_deployment',
            lambda: self._cluster.v1apps.read_namespaced_deployment(name=name, namespace=self._cluster.namespace),
            'v1apps')
        if deployment is None or deployment.metadata.deletion_timestamp:
            return None
        return {'apiVersion': 'apps/v1', 'kind': 'Deployment', 'name': name, 'uid': deployment.metadata.uid}

    def start(self, store: ObjectStore, experiment: str, folder: str) -> dict:
        """Start the Garage of an experiment, unless it runs, and wait until it works.

        :param store: The store, as :func:`bexhoma.object_storage.garage_store` returns it.
        :param experiment: Code of the experiment.
        :param folder: Result folder of the experiment, for the manifests (without keys).
        :return: Reference to its Deployment, see :meth:`owner`.
        :raises ObjectStorageError: It could not be created, or does not answer in time.
        """
        owner = self.owner(experiment)
        if owner is not None:
            return owner
        name = store.secret
        print(f"{'Object storage':30s}: Garage {name} is starting")
        template = Path(self._cluster.yamlfolder + GARAGE_TEMPLATE).read_text(encoding='utf-8')
        documents = garage_documents(template, store, experiment)
        try:
            return self._start(store, experiment, folder, documents)
        except ObjectStorageError:
            # no SUT ever used it
            self._cluster.delete_deployment(name)
            self._cluster.delete_service(name)
            raise

    def _start(self, store: ObjectStore, experiment: str, folder: str, documents: dict) -> dict:
        """The steps of :meth:`start`: the Deployment first, because everything else belongs to it."""
        name = store.secret
        self._create(folder, name, [documents['Service'], documents['Deployment']])
        owner = self.owner(experiment)
        if owner is None:
            raise ObjectStorageError(f'Garage: Deployment {name} was not created')
        volume = documents['PersistentVolumeClaim']
        volume['metadata']['ownerReferences'] = [owner]
        self._create(folder, f'{name}-volume', [volume])
        host = urlsplit(store.endpoint).hostname or ''
        secret = {'apiVersion': 'v1', 'kind': 'Secret', 'type': 'Opaque',
                  'metadata': {**volume['metadata']},
                  'stringData': {**garage_keys(), 'garage.toml': garage_config(host, store.region)}}
        if not self._cluster.object_storage.apply_secret(secret):
            raise ObjectStorageError(f'Garage: Secret {name} was not created')
        self._wait_until_it_works(store)
        return owner

    def _create(self, folder: str, name: str, documents: list) -> None:
        """Write a manifest to the result folder and create its objects."""
        path = Path(folder) / f'{name}.yml'
        path.write_text(yaml.dump_all(documents), encoding='utf-8')
        if not self._cluster.create_object_from_file(str(path)):
            raise ObjectStorageError(f'Garage: {name} could not be created')

    def _wait_until_it_works(self, store: ObjectStore) -> None:
        """Put, get, list and delete an object until that works."""
        end = time.monotonic() + START_TIMEOUT_SECONDS
        while True:
            self._cluster.wait(5, silent=True)
            try:
                self._cluster.object_storage.run(
                    store, 'check', endpoint=store.endpoint, bucket=store.bucket, secret=store.secret,
                    prefix=store.prefix)
                print(f"{'Object storage':30s}: Garage {store.secret} is running")
                return
            except DashboardError:
                raise
            except ObjectStorageError as error:
                if time.monotonic() > end:
                    raise ObjectStorageError(
                        f'Garage does not work after {START_TIMEOUT_SECONDS}s: {error}') from error

    def stop(self, experiment: str) -> None:
        """Remove the Garage of an experiment with all it owns, and wait until the volumes are gone.

        :param experiment: Code of the experiment.
        :raises ObjectStorageError: Volumes are left behind.
        """
        owner = self.owner(experiment)
        if owner is None:
            return
        print(f"{'Object storage':30s}: Garage {owner['name']} is removed, with the volumes that need it")
        self._cluster.delete_deployment(owner['name'])
        self._cluster.delete_service(owner['name'])
        end = time.monotonic() + STOP_TIMEOUT_SECONDS
        while True:
            volumes = self._volumes_of(owner)
            if not volumes:
                return
            if time.monotonic() > end:
                raise ObjectStorageError(
                    f"volumes of Garage still exist after {STOP_TIMEOUT_SECONDS}s: {', '.join(volumes)}")
            self._cluster.wait(5, silent=True)

    def _volumes_of(self, owner: dict) -> list:
        """Names of the volumes that belong to a Garage."""
        reply = self._call(
            'CoreV1Api->list_namespaced_persistent_volume_claim',
            lambda: self._cluster.v1core.list_namespaced_persistent_volume_claim(
                namespace=self._cluster.namespace, label_selector=f'app={self._cluster.appname}'), 'v1core')
        return [volume.metadata.name for volume in (reply.items if reply is not None else [])
                if any(reference.uid == owner['uid'] for reference in volume.metadata.owner_references or [])]
