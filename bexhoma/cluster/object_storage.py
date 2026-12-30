"""
Object storage of a cluster object: bucket claims, and bexhoma's own S3 operations.

:class:`ClusterObjectStorage` (``cluster.object_storage``) creates, reads and deletes
``ObjectBucketClaims``, and runs :mod:`bexhoma.object_storage_client` in the dashboard pod, because
the endpoint of a store may be reachable from pods only. The keys are read from the Secret of the
bucket, sent as standard input of that program, and never logged, printed or written to a file.

A read that failed is an error and never taken as "does not exist": the answer decides whether a
bucket is created, reused or refused.

Authors: Patrick K. Erdelt
Copyright (C) 2026 Patrick K. Erdelt
SPDX-License-Identifier: AGPL-3.0-or-later
See LICENSE for details.
"""
from __future__ import annotations

import base64
import contextlib
import json
import logging
import time
from pathlib import Path
from typing import TYPE_CHECKING, Optional

from bexhoma import console
from .. import object_storage_client
from ..object_storage import (BUCKET_COMPONENT, PAIR_LABEL, PREFIX_LABEL, Bucket, DashboardError,
                              ObjectStorageError, ObjectStore, claim_endpoint, static_prefix)
from .api import API_NOT_CALLED
from .garage import ClusterGarage
from .process import _shorten

if TYPE_CHECKING:
    from ..clusters import Kubernetes

__all__ = ['ClusterObjectStorage']

#: The custom resource of a bucket claim.
CLAIM_RESOURCE = {'group': 'objectbucket.io', 'version': 'v1alpha1', 'plural': 'objectbucketclaims'}
#: Command in the dashboard pod: runs the program in the first line of its input, which reads the second.
PROGRAM_LOADER = 'import json, sys; exec(json.loads(sys.stdin.readline()))'
#: Seconds to wait until a new claim is bound.
BIND_TIMEOUT_SECONDS = 120
#: Seconds one S3 operation may take (a purge is split, see PURGE_SECONDS).
OPERATION_TIMEOUT_SECONDS = 300
#: Seconds after which one purge call stops and is called again.
PURGE_SECONDS = 60
#: Seconds to wait until the pods of an experiment are gone, before its buckets are removed.
PODS_GONE_TIMEOUT_SECONDS = 600


@contextlib.contextmanager
def _quiet_rest_log():
    """Keep the Kubernetes client from logging bodies: some versions log answers at DEBUG, Secrets included."""
    logger = logging.getLogger('kubernetes.client.rest')
    level = logger.level
    logger.setLevel(logging.WARNING)
    try:
        yield
    finally:
        logger.setLevel(level)


class ClusterObjectStorage:
    """Bucket claims and S3 operations of the cluster (``cluster.object_storage``).

    :param cluster: The cluster object.
    """

    def __init__(self, cluster: Kubernetes) -> None:
        self._cluster = cluster
        #: The Garage of an experiment (source ``garage``).
        self.garage = ClusterGarage(cluster)

    # ------------------------------------------------------------------
    # Claims
    # ------------------------------------------------------------------

    def _claims(self, name: str, call, definitive=(404,)):
        """Send a request about claims.

        :param name: Method of ``CustomObjectsApi``, for messages.
        :param call: Function of the client that sends the request.
        :param definitive: HTTP statuses that are an answer (``None``), see ``ClusterApi._call_api``.
        :raises ObjectStorageError: The API did not answer.
        """
        reply = self._cluster.api._call_api(
            f'CustomObjectsApi->{name}', lambda: call(self._cluster.v1custom), client='v1custom',
            definitive=definitive)
        if reply is API_NOT_CALLED:
            raise ObjectStorageError(f'bucket claims: the cluster did not answer ({name})')
        return reply

    def get_claim(self, name: str) -> Optional[dict]:
        """Read a claim.

        :param name: Name of the claim.
        :return: The claim, or ``None`` if it does not exist.
        :raises ObjectStorageError: The cluster did not answer.
        """
        return self._claims('get_namespaced_custom_object', lambda api: api.get_namespaced_custom_object(
            namespace=self._cluster.namespace, name=name, **CLAIM_RESOURCE))

    def list_claims(self, label_selector: str) -> list:
        """List claims by labels; empty if the cluster does not know bucket claims.

        :param label_selector: Label selector, e.g. ``app=bexhoma,component=bucket``.
        :rtype: list[dict]
        """
        reply = self._claims('list_namespaced_custom_object', lambda api: api.list_namespaced_custom_object(
            namespace=self._cluster.namespace, label_selector=label_selector, **CLAIM_RESOURCE))
        return (reply or {}).get('items', [])

    def create_claim(self, document: dict) -> dict:
        """Create a claim and wait until it is bound.

        :param document: The claim (:func:`bexhoma.object_storage.claim_document`).
        :return: The bound claim.
        :raises ObjectStorageError: It was refused, belongs to someone else, or is not bound in time.
        """
        name = document['metadata']['name']
        pair = document['metadata']['labels'][PAIR_LABEL]
        self._claims(
            'create_namespaced_custom_object',
            lambda api: api.create_namespaced_custom_object(
                namespace=self._cluster.namespace, body=document, **CLAIM_RESOURCE),
            definitive=(400, 404, 409, 422))
        # read it in any case: a request may have been applied before its answer was lost (409)
        claim = self.get_claim(name)
        if claim is None:
            raise ObjectStorageError(
                f'bucket claim {name} was refused: does the cluster know ObjectBucketClaim, and is the claim valid?')
        if claim['metadata'].get('labels', {}).get(PAIR_LABEL) != pair:
            raise ObjectStorageError(f'bucket claim {name} exists already and was not created by this run')
        end = time.monotonic() + BIND_TIMEOUT_SECONDS
        while (claim.get('status') or {}).get('phase') != 'Bound':
            if time.monotonic() > end:
                raise ObjectStorageError(
                    f'bucket claim {name} is not bound after {BIND_TIMEOUT_SECONDS}s; does the storage class '
                    f"{document['spec']['storageClassName']} exist?")
            self._cluster.wait(2, silent=True)
            claim = self.get_claim(name)
            if claim is None:
                raise ObjectStorageError(f'bucket claim {name} vanished before it was bound')
        return claim

    def delete_claim(self, name: str, timeout: int) -> None:
        """Delete a claim, and with it its bucket, and wait until it is gone.

        :param name: Name of the claim.
        :param timeout: Seconds to wait.
        :raises ObjectStorageError: It is still there.
        """
        self._claims('delete_namespaced_custom_object', lambda api: api.delete_namespaced_custom_object(
            namespace=self._cluster.namespace, name=name, **CLAIM_RESOURCE))
        end = time.monotonic() + timeout
        self._cluster.wait(2, silent=True)
        while self.get_claim(name) is not None:
            if time.monotonic() > end:
                raise ObjectStorageError(f'bucket claim {name} still exists after {timeout}s')
            console.info(f"{'Object storage':30s}: bucket {name} still exists")
            self._cluster.wait(10)

    def bucket_of_claim(self, store: ObjectStore, claim: dict) -> Bucket:
        """The bucket of a bound claim, from the ConfigMap the cluster created for it.

        :param store: The store.
        :param claim: The claim.
        :raises ObjectStorageError: The ConfigMap is missing or incomplete, or the bucket was filled
            by an older bexhoma, which wrote to its root.
        """
        name = claim['metadata']['name']
        labels = claim['metadata'].get('labels') or {}
        if not labels.get(PREFIX_LABEL):
            raise ObjectStorageError(
                f'bucket {name} was created by an older version of bexhoma, with its data at the root of the bucket '
                f'(no label {PREFIX_LABEL}): this version would not find the data; load again (-rsr), or use the '
                'older version')
        config_map = self._cluster.api._call_api(
            'CoreV1Api->read_namespaced_config_map',
            lambda: self._cluster.v1core.read_namespaced_config_map(name=name, namespace=self._cluster.namespace))
        data = getattr(config_map, 'data', None) or {}
        if not data.get('BUCKET_NAME') or not data.get('BUCKET_HOST'):
            raise ObjectStorageError(f'bucket claim {name}: its ConfigMap with endpoint and bucket could not be read')
        return Bucket(store=store, name=name, endpoint=claim_endpoint(data), bucket=data['BUCKET_NAME'],
                      prefix=labels[PREFIX_LABEL], secret=name, pair=labels.get(PAIR_LABEL, ''))

    # ------------------------------------------------------------------
    # S3 operations in the dashboard pod
    # ------------------------------------------------------------------

    def _read_secret(self, name: str, keys: tuple) -> list:
        """Read values of a Secret. Never log or print them.

        :param name: Name of the Secret.
        :param keys: Keys to read.
        :return: The values, in the order of ``keys``.
        :raises ObjectStorageError: The Secret, or a key, is missing or cannot be read.
        """
        with _quiet_rest_log():
            secret = self._cluster.api._call_api(
                'CoreV1Api->read_namespaced_secret',
                lambda: self._cluster.v1core.read_namespaced_secret(name=name, namespace=self._cluster.namespace))
        if secret is None:
            raise ObjectStorageError(f'Secret {name} does not exist in namespace {self._cluster.namespace}')
        if secret is API_NOT_CALLED:
            raise ObjectStorageError(f'Secret {name} could not be read')
        data = secret.data or {}
        missing = [key for key in keys if not data.get(key)]
        if missing:
            raise ObjectStorageError(f"Secret {name} has no {', '.join(missing)}")
        return [base64.b64decode(data[key]).decode('utf-8').strip() for key in keys]

    def apply_secret(self, document: dict) -> None:
        """Create a Secret (:meth:`bexhoma.clusters.Kubernetes.apply_secret`); its content is not logged.

        :param document: The Secret.
        :raises ObjectStorageError: It could not be created.
        """
        with _quiet_rest_log():
            try:
                self._cluster.apply_secret(document)
            except RuntimeError as error:
                raise ObjectStorageError(str(error)) from error

    def run(self, store: ObjectStore, operation: str, *, endpoint: str, bucket: str, secret: str, prefix: str = '',
            **fields) -> dict:
        """Run one S3 operation in the dashboard pod.

        :param store: The store.
        :param operation: ``check``, ``read``, ``create``, ``size``, ``purge`` or ``markers``.
        :param endpoint: URL of the store.
        :param bucket: Name of the bucket.
        :param secret: Name of the Secret with the keys.
        :param prefix: Prefix in the bucket.
        :param fields: Further fields of the operation, see :mod:`bexhoma.object_storage_client`.
        :return: The answer.
        :raises ObjectStorageError: The operation failed; the message names the step, never a key.
        """
        access_key, secret_key = self._read_secret(secret, store.secret_keys)
        request = {
            'op': operation, 'endpoint': endpoint, 'region': store.region, 'path_style': store.path_style,
            'tls_verify': store.tls_verify, 'access_key': access_key, 'secret_key': secret_key,
            'bucket': bucket, 'prefix': prefix, **fields}
        if store.ca_secret:
            request['ca'] = self._read_secret(store.ca_secret, ('ca.crt',))[0]
        pod = self._pod()
        if not pod:
            raise DashboardError('S3 operations need the dashboard pod, which does not run')
        where = f'object store {store.name}, {operation} at {endpoint}, bucket {bucket}'
        # the program goes along with every request: no upload, which experiments with a common
        # dashboard would do at the same time, and it always fits this version of bexhoma
        program = Path(object_storage_client.__file__).read_text(encoding='utf-8')
        stdout, stderr = self._cluster.exec.execute_with_input_in_pod(
            ['python', '-c', PROGRAM_LOADER], json.dumps(program) + '\n' + json.dumps(request) + '\n',
            pod=pod, container='dashboard', timeout=OPERATION_TIMEOUT_SECONDS)
        answer = self._parse(stdout)
        if answer is None:
            for key in (access_key, secret_key):
                stderr = stderr.replace(key, '***')
            raise ObjectStorageError(f"{where}: no answer ({_shorten(' '.join(stderr.split()), 300) or 'no output'})")
        if not answer.get('ok'):
            if answer.get('step') == 'boto3':
                raise DashboardError(
                    'the image of the running dashboard pod has no boto3, which S3 operations need: restart the '
                    'dashboard with a current image of bexhoma/evaluator_dbmsbenchmarker')
            raise ObjectStorageError(f"{where} failed at step {answer.get('step')}: "
                                     f"{_shorten(answer.get('error', ''), 500)}")
        return answer

    def _pod(self) -> str:
        """Name of the pod the operations run in: the dashboard; ``''`` if there is none."""
        return self._cluster.components.get_dashboard_pod_name()

    @staticmethod
    def _parse(stdout: str) -> Optional[dict]:
        """The answer of the program: the last line of its output that is a JSON object, else ``None``."""
        for line in reversed((stdout or '').splitlines()):
            try:
                answer = json.loads(line)
            except ValueError:
                continue
            if isinstance(answer, dict):
                return answer
        return None

    def run_in(self, bucket: Bucket, operation: str, **fields) -> dict:
        """Run an operation in the bucket (and below the prefix) of a SUT, see :meth:`run`."""
        return self.run(bucket.store, operation, endpoint=bucket.endpoint, bucket=bucket.bucket,
                        secret=bucket.secret, prefix=bucket.prefix, **fields)

    def purge(self, bucket: Bucket) -> None:
        """Delete the objects below the prefix of a bucket of a ``static`` or ``garage`` store, and its marker.

        :param bucket: The bucket; its marker must carry the same name and pair id.
        :raises ObjectStorageError: Refused, failed, or not done in time.
        """
        end = time.monotonic() + bucket.store.delete_timeout
        while True:
            answer = self.run_in(bucket, 'purge', name=bucket.name, pair=bucket.pair, seconds=PURGE_SECONDS)
            if answer.get('done'):
                return
            if time.monotonic() > end:
                raise ObjectStorageError(
                    f'prefix {bucket.prefix} still has objects after {bucket.store.delete_timeout}s')
            console.info(f"{'Object storage':30s}: prefix {bucket.prefix} still has objects")

    def markers(self, store: ObjectStore) -> list:
        """The markers of all prefixes in a ``static`` store, whoever created them.

        :param store: The store.
        :return: The markers, see :func:`bexhoma.object_storage.marker_content`; older ones have
            fewer fields.
        :raises ObjectStorageError: They could not be read.
        :rtype: list[dict]
        """
        found = self.run(store, 'markers', endpoint=store.endpoint, bucket=store.bucket, secret=store.secret,
                         prefix=store.prefix)['markers']
        return [marker for marker in found if marker.get('name') and marker.get('pair')]

    # ------------------------------------------------------------------
    # Removal by experiment (bexhoma stop -e)
    # ------------------------------------------------------------------

    def wait_for_pods_gone(self, experiment: str, components: Optional[set] = None, configuration: str = '') -> None:
        """Wait until the pods of an experiment are gone: they may write to a bucket until their end.

        :param experiment: Code of the experiment.
        :param components: ``component`` labels to wait for; ``None`` for all.
        :param configuration: Only the pods of this configuration.
        :raises ObjectStorageError: They are still there after :data:`PODS_GONE_TIMEOUT_SECONDS`.
        """
        end = time.monotonic() + PODS_GONE_TIMEOUT_SECONDS
        while True:
            pods = [pod.metadata.name for pod in self._cluster.api.list_pods_full(
                        experiment=experiment, configuration=configuration)
                    if components is None or (pod.metadata.labels or {}).get('component') in components]
            if not pods:
                return
            if time.monotonic() > end:
                raise ObjectStorageError(f"pods still running after {PODS_GONE_TIMEOUT_SECONDS}s: {', '.join(pods)}")
            console.info(f"{'Object storage':30s}: waits for {len(pods)} pods to be gone before the bucket is removed")
            self._cluster.wait(5)

    def remove_of_experiment(self, experiment: str) -> list:
        """Remove all buckets and prefixes that belong to an experiment alone.

        Those of persistent storage carry the label of the storage instead of the experiment's
        code, so they are not found and stay.

        :param experiment: Code of the experiment.
        :return: What could not be removed, as messages.
        :rtype: list[str]
        """
        stores = getattr(self._cluster, 'object_stores', None) or {}
        if not experiment or not stores:
            return []
        failures = []
        waited = False
        if any(store.source == 'claim' for store in stores.values()):
            try:
                claims = self.list_claims(
                    f'app={self._cluster.appname},component={BUCKET_COMPONENT},experiment={experiment}')
                if claims:
                    self.wait_for_pods_gone(experiment)
                    waited = True
            except ObjectStorageError as error:
                claims = []
                failures.append(str(error))
            for claim in claims:
                name = claim['metadata']['name']
                store = stores.get(claim['metadata']['labels'].get('store'))
                try:
                    self.delete_claim(name, store.delete_timeout if store else ObjectStore.delete_timeout)
                    console.info(f"{'Object storage':30s}: bucket {name} is removed")
                except ObjectStorageError as error:
                    failures.append(str(error))
        for store in stores.values():
            if store.source != 'static':
                continue
            try:
                for marker in self.markers(store):
                    if marker.get('experiment') != experiment:
                        continue
                    if not waited:
                        self.wait_for_pods_gone(experiment)
                        waited = True
                    bucket = Bucket(store=store, name=marker['name'], endpoint=store.endpoint, bucket=store.bucket,
                                    prefix=static_prefix(store, marker['name']), secret=store.secret,
                                    pair=marker['pair'])
                    self.purge(bucket)
                    console.info(f"{'Object storage':30s}: prefix {bucket.prefix} in store {store.name} is removed")
            except ObjectStorageError as error:
                failures.append(str(error))
        return failures
