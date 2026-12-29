"""
Object storage (S3) of a SUT: configuration of the stores, names, environment, and the pair of bucket and volume.

A DBMS asks for a bucket with ``'object_storage': True`` in its docker entry. The stores are
declared per cluster context (``object_stores`` in ``cluster.config``) and come from one of three
sources:

* ``claim``: bexhoma creates an ``ObjectBucketClaim``; the cluster (e.g. Ceph through Rook) creates
  the bucket, a ConfigMap with the endpoint and a Secret with the keys. The data is below the fixed
  prefix :data:`CLAIM_PREFIX`, so that a SUT sees a bucket and a prefix whatever the source.
* ``static``: any S3-compatible store with an existing bucket and an existing Secret; every use gets
  its own prefix, marked by an object :data:`MARKER`.
* ``garage``: a small store that bexhoma starts for the experiment and removes with it, for checks
  of compatibility (:mod:`bexhoma.cluster.garage`); used like ``static``.

This module holds what needs no cluster: everything here is a pure function of its arguments. The
calls to the cluster are in :mod:`bexhoma.cluster.object_storage`, the steps of a configuration in
:mod:`bexhoma.configurations.object_storage`.

The two keys never appear here: pods get them as ``secretKeyRef`` (:func:`apply_object_storage`).

Authors: Patrick K. Erdelt
Copyright (C) 2026 Patrick K. Erdelt
SPDX-License-Identifier: AGPL-3.0-or-later
See LICENSE for details.
"""
from __future__ import annotations

import copy
import dataclasses
import re
import uuid
from dataclasses import dataclass
from typing import Optional

__all__ = [
    'ObjectStorageError', 'DashboardError', 'ObjectStore', 'ObjectStorageUse', 'Bucket',
    'BUCKET_COMPONENT', 'PAIR_LABEL', 'PREFIX_LABEL', 'CLAIM_PREFIX', 'MARKER', 'KEY_VARIABLES', 'LABEL_VOLUME_SIZE',
    'parse_store', 'parse_stores', 'select_store', 'garage_name', 'garage_store', 'object_storage_use',
    'claim_document', 'claim_endpoint', 'static_prefix', 'marker_content', 'new_pair_id',
    'plain_environment', 'apply_object_storage', 'decide_pair',
    'NEEDS_OBJECT_STORAGE', 'NEEDS_CEPH_GATEWAY', 'CEPH_BUCKET_PROVISIONER', 'PROMQL_GATEWAY_CHECK',
]

#: ``component`` label of a bucket claim (cleanup selects it by this label).
BUCKET_COMPONENT = 'bucket'
#: Label of a bucket claim, its volumes and its SUT pods that says which belong together.
PAIR_LABEL = 's3_pair'
#: Label of a bucket claim with the prefix of the data in its bucket. Claims of bexhoma up to 0.14.4
#: have no such label: their data is at the root of the bucket.
PREFIX_LABEL = 's3_prefix'
#: The prefix in the bucket of a claim. Shorter than ``publish.MIN_BUCKET_TERM``: it identifies
#: nobody and must not be replaced in published results.
CLAIM_PREFIX = 'data'
#: Object below the prefix of a ``static`` store that stands for "the bucket exists".
MARKER = '.bexhoma.json'
#: Start of the generated bucket name. The cluster appends 37 characters and a bucket name may
#: have 63, so it must stay short; name and labels of the claim say what is in the bucket.
CLAIM_BUCKET_NAME = 'bexhoma'
#: Size of a volume that only carries labels (``'object_storage': {'volume': 'labels'}``).
LABEL_VOLUME_SIZE = '1Gi'
#: Environment variables with the keys, in the order access key, secret key.
KEY_VARIABLES = ('BEXHOMA_S3_ACCESS_KEY', 'BEXHOMA_S3_SECRET_KEY')
#: Pod volume and mount path of the CA certificate of a store (``ca_secret``).
CA_VOLUME = 'bexhoma-s3-ca'
CA_PATH = '/etc/bexhoma-s3-ca'
#: Keys of the Secret of a claim, and the default for a ``static`` store.
SECRET_KEYS = ('AWS_ACCESS_KEY_ID', 'AWS_SECRET_ACCESS_KEY')

#: ``needs`` of a monitoring metric that only makes sense for a SUT with a bucket (e.g. the S3
#: counters of the DBMS).
NEEDS_OBJECT_STORAGE = 'object_storage'
#: ``needs`` of a monitoring metric of the Ceph object gateways behind a SUT's bucket.
NEEDS_CEPH_GATEWAY = 'ceph_rgw'
#: End of the provisioner of a StorageClass for buckets on Ceph (Rook puts its namespace in front).
CEPH_BUCKET_PROVISIONER = '.ceph.rook.io/bucket'
#: Whether Prometheus has the gateways' counters per operation (names since Ceph 19).
PROMQL_GATEWAY_CHECK = 'count(ceph_rgw_op_put_obj_bytes)'

#: Keys of a store entry, per source: all, and the required ones.
_COMMON_KEYS = {'source', 'region', 'path_style', 'tls_verify', 'ca_secret', 'delete_timeout'}
_KEYS = {
    'claim': _COMMON_KEYS | {'storage_class'},
    'static': _COMMON_KEYS | {'endpoint', 'bucket', 'secret', 'prefix', 'secret_keys'},
    'garage': (_COMMON_KEYS - {'tls_verify', 'ca_secret'}) | {'storage_class', 'storage_size'},
}
_REQUIRED = {'claim': ('storage_class',), 'static': ('endpoint', 'bucket', 'secret'), 'garage': ('storage_class',)}
#: Bucket in the Garage of an experiment.
GARAGE_BUCKET = 'bexhoma'
#: Port of its S3 API.
GARAGE_PORT = 3900
#: Names a key pair could be written under; refused with a message of their own.
_CREDENTIAL_KEY = re.compile(r'access_?key|secret_?(access_?)?key$|password|token', re.IGNORECASE)
_STORE_NAME = re.compile(r'^[a-z0-9]([a-z0-9-]*[a-z0-9])?$')


class ObjectStorageError(ValueError):
    """Object storage is misconfigured, not reachable, or refused for this run."""


class DashboardError(ObjectStorageError):
    """The dashboard pod cannot run S3 operations: no store will work."""


@dataclass(frozen=True)
class ObjectStore:
    """A declared object store (an entry of ``object_stores``)."""

    name: str
    source: str
    storage_class: str = ''
    #: Size of the volume of a ``garage`` store.
    storage_size: str = '100Gi'
    endpoint: str = ''
    bucket: str = ''
    prefix: str = 'bexhoma'
    secret: str = ''
    secret_keys: tuple = SECRET_KEYS
    region: str = 'us-east-1'
    path_style: bool = True
    tls_verify: bool = True
    ca_secret: str = ''
    #: Seconds to wait until a deleted bucket is gone.
    delete_timeout: int = 600


@dataclass(frozen=True)
class ObjectStorageUse:
    """What a DBMS declares with ``object_storage`` in its docker entry."""

    #: Loading and benchmarking jobs get the variables, too.
    jobs: bool = False
    #: The volume ``bexhoma-storage`` only carries labels: fixed size, ``-rss`` does not apply.
    label_volume: bool = False
    #: StatefulSet components whose volumes are only a cache: not part of the pair.
    cache: tuple = ()


@dataclass(frozen=True)
class Bucket:
    """The bucket and the prefix in it that a SUT uses. Holds the name of the Secret, never the keys."""

    store: ObjectStore
    name: str
    endpoint: str
    bucket: str
    #: Never empty, without a slash at either end.
    prefix: str
    secret: str
    pair: str


def parse_store(name: str, entry: dict) -> ObjectStore:
    """Check one entry of ``object_stores`` and return it as an :class:`ObjectStore`.

    :param name: Name of the store (value of ``-ros``).
    :param entry: The entry of ``cluster.config``.
    :raises ObjectStorageError: For a missing, unknown or invalid key, or a key pair in the config.
    :rtype: ObjectStore
    """
    where = f'object store {name!r}'
    if not isinstance(name, str) or not _STORE_NAME.match(name):
        raise ObjectStorageError(f'{where}: the name may contain lower-case letters, digits and "-" only')
    if not isinstance(entry, dict):
        raise ObjectStorageError(f'{where}: must be a dict')
    credentials = sorted(key for key in entry if key != 'secret_keys' and _CREDENTIAL_KEY.search(str(key)))
    if credentials:
        raise ObjectStorageError(
            f'{where}: {", ".join(credentials)}: keys do not belong in the cluster config; '
            "put them in a Kubernetes Secret and name it in 'secret'")
    source = entry.get('source')
    if source not in _KEYS:
        raise ObjectStorageError(f"{where}: 'source' must be one of {', '.join(sorted(_KEYS))} (got: {source!r})")
    unknown = sorted(set(entry) - _KEYS[source])
    if unknown:
        raise ObjectStorageError(f'{where}: unknown keys for source {source!r}: {", ".join(unknown)}')
    missing = [key for key in _REQUIRED[source] if not entry.get(key)]
    if missing:
        raise ObjectStorageError(f'{where}: missing keys for source {source!r}: {", ".join(missing)}')
    for key in ('path_style', 'tls_verify'):
        if key in entry and not isinstance(entry[key], bool):
            raise ObjectStorageError(f'{where}: {key!r} must be True or False')
    values = {key: value for key, value in entry.items() if value is not None}
    timeout = values.get('delete_timeout', 600)
    if isinstance(timeout, bool) or not isinstance(timeout, int) or timeout <= 0:
        raise ObjectStorageError(f"{where}: 'delete_timeout' must be a positive number of seconds")
    if source == 'static':
        endpoint = str(values['endpoint']).rstrip('/')
        if not re.match(r'^https?://[^/@\s]+$', endpoint):
            raise ObjectStorageError(
                f"{where}: 'endpoint' must be http(s)://host[:port], without a path or credentials")
        values['endpoint'] = endpoint
        values['prefix'] = str(values.get('prefix', ObjectStore.prefix)).strip('/')
        if not values['prefix']:
            raise ObjectStorageError(f"{where}: 'prefix' must not be empty: only objects below it are ever deleted")
        secret_keys = values.get('secret_keys', SECRET_KEYS)
        if not isinstance(secret_keys, (list, tuple)) or len(secret_keys) != 2:
            raise ObjectStorageError(
                f"{where}: 'secret_keys' must name two keys of the Secret: access key, secret key")
        values['secret_keys'] = tuple(str(key) for key in secret_keys)
    return ObjectStore(name=name, **values)


def parse_stores(entries: Optional[dict]) -> dict:
    """Check ``object_stores`` of a cluster context.

    :param entries: Name of the store to its entry; ``None`` for none.
    :return: Name of the store to :class:`ObjectStore`.
    :rtype: dict[str, ObjectStore]
    """
    if entries is None:
        return {}
    if not isinstance(entries, dict):
        raise ObjectStorageError("'object_stores' must be a dict: name of the store to its settings")
    return {name: parse_store(name, entry) for name, entry in entries.items()}


def select_store(stores: dict, requested: Optional[str], users: list) -> Optional[ObjectStore]:
    """Choose the store of an experiment from ``-ros`` and the DBMS that need one.

    :param stores: The declared stores.
    :param requested: Value of ``-ros``, if any.
    :param users: Names of the configurations whose DBMS needs a store.
    :return: The store, or ``None`` when no configuration needs one.
    :raises ObjectStorageError: For an unknown store, a missing or ambiguous choice, or ``-ros``
        without a DBMS that uses it.
    """
    declared = ', '.join(sorted(stores)) or 'none'
    if requested and requested not in stores:
        raise ObjectStorageError(f'-ros {requested}: no such object store in the cluster config (declared: {declared})')
    if not users:
        if requested:
            raise ObjectStorageError(f'-ros {requested}: no DBMS of this experiment uses object storage')
        return None
    if requested:
        return stores[requested]
    if not stores:
        raise ObjectStorageError(
            f"{', '.join(users)}: needs object storage, but the cluster config declares no 'object_stores' "
            'for this context')
    if len(stores) > 1:
        raise ObjectStorageError(
            f"{', '.join(users)}: several object stores are declared, choose one with -ros: {declared}")
    return next(iter(stores.values()))


def garage_name(app: str, experiment: str) -> str:
    """Name of the Garage of an experiment: of its Deployment, Service, Secret and volume."""
    return f'{app}-garage-{experiment}'


def garage_store(store: ObjectStore, app: str, experiment: str, host: str) -> ObjectStore:
    """A ``garage`` store with the address, bucket and Secret it has in an experiment.

    :param store: The declared store.
    :param app: Name of the application (``appname``).
    :param experiment: Code of the experiment.
    :param host: Host name of a Service, with the placeholder ``{service}``.
    :rtype: ObjectStore
    """
    name = garage_name(app, experiment)
    return dataclasses.replace(store, endpoint=f'http://{host.format(service=name)}:{GARAGE_PORT}',
                               bucket=GARAGE_BUCKET, secret=name)


def object_storage_use(dockertemplate: Optional[dict]) -> Optional[ObjectStorageUse]:
    """Read ``object_storage`` of a docker entry.

    :param dockertemplate: The docker entry of the DBMS.
    :return: The declaration, or ``None`` when the DBMS uses no object storage.
    :raises ObjectStorageError: For an unknown key or value.
    """
    declared = (dockertemplate or {}).get('object_storage')
    if not declared:
        return None
    if declared is True:
        return ObjectStorageUse()
    if not isinstance(declared, dict):
        raise ObjectStorageError("'object_storage' of a DBMS must be True or a dict")
    unknown = sorted(set(declared) - {'jobs', 'volume', 'cache'})
    if unknown:
        raise ObjectStorageError(f"'object_storage' of a DBMS: unknown keys {', '.join(unknown)}")
    if declared.get('volume', 'data') not in ('data', 'labels'):
        raise ObjectStorageError("'object_storage' of a DBMS: 'volume' must be 'data' or 'labels'")
    return ObjectStorageUse(jobs=bool(declared.get('jobs', False)),
                            label_volume=declared.get('volume') == 'labels',
                            cache=tuple(declared.get('cache', ())))


def new_pair_id() -> str:
    """A random id for a new pair of bucket and volume."""
    return uuid.uuid4().hex[:16]


def claim_document(name: str, store: ObjectStore, labels: dict, pair: str) -> dict:
    """The ``ObjectBucketClaim`` of a SUT.

    :param name: Name of the claim (and of the ConfigMap and the Secret the cluster creates).
    :param store: The store, source ``claim``.
    :param labels: Labels, like those of the SUT's volume.
    :param pair: Id of the pair.
    :rtype: dict
    """
    return {
        'apiVersion': 'objectbucket.io/v1alpha1',
        'kind': 'ObjectBucketClaim',
        'metadata': {'name': name, 'labels': {**labels, PAIR_LABEL: pair, PREFIX_LABEL: CLAIM_PREFIX}},
        'spec': {'generateBucketName': CLAIM_BUCKET_NAME, 'storageClassName': store.storage_class},
    }


def claim_endpoint(data: dict) -> str:
    """The endpoint from the ConfigMap of a bound claim, with scheme and port.

    :param data: ``data`` of the ConfigMap.
    :rtype: str
    """
    port = str(data.get('BUCKET_PORT') or '80')
    scheme = 'https' if port in ('443', '8443') else 'http'
    return f"{scheme}://{data['BUCKET_HOST']}:{port}"


def static_prefix(store: ObjectStore, name: str) -> str:
    """The prefix of one use of a ``static`` or ``garage`` store, without a slash at either end."""
    return f'{store.prefix}/{name}'


def marker_content(name: str, pair: str, labels: dict, created: str) -> dict:
    """Content of the marker object of a prefix: what the labels are for a claim.

    :param name: Name of the use, the last part of the prefix.
    :param pair: Id of the pair.
    :param labels: Labels, like those of a claim; ``experiment`` decides what ``bexhoma stop -e`` removes.
    :param created: Time of the creation.
    :rtype: dict
    """
    return {'name': name, 'pair': pair, 'experiment': labels['experiment'],
            'configuration': labels.get('configuration', ''), 'dbms': labels.get('dbms', ''), 'created': created}


def plain_environment(bucket: Bucket) -> dict:
    """The variables of a pod that are no secret; they are recorded with the results.

    :param bucket: The bucket of the SUT.
    :rtype: dict[str, str]
    """
    return {
        'BEXHOMA_S3_ENDPOINT': bucket.endpoint,
        'BEXHOMA_S3_REGION': bucket.store.region,
        'BEXHOMA_S3_BUCKET': bucket.bucket,
        'BEXHOMA_S3_PREFIX': bucket.prefix,
        'BEXHOMA_S3_PATH_STYLE': str(bucket.store.path_style).lower(),
        'BEXHOMA_S3_TLS_VERIFY': str(bucket.store.tls_verify).lower(),
    }


def apply_object_storage(pod_spec: dict, bucket: Bucket) -> None:
    """Give every container of a pod, init containers included, the bucket and its keys.

    The keys are references to the Secret, so the manifest and the pod's description show its name
    only. Call it after the environment was merged (``merge_env``), which writes values only.

    :param pod_spec: ``spec.template.spec`` of a Deployment, StatefulSet or Job; changed in place.
    :param bucket: The bucket of the SUT.
    """
    entries = [{'name': name, 'value': value} for name, value in plain_environment(bucket).items()]
    entries += [{'name': variable, 'valueFrom': {'secretKeyRef': {'name': bucket.secret, 'key': key}}}
                for variable, key in zip(KEY_VARIABLES, bucket.store.secret_keys)]
    names = {entry['name'] for entry in entries}
    containers = (pod_spec.get('containers') or []) + (pod_spec.get('initContainers') or [])
    for container in containers:
        env = [e for e in (container.get('env') or []) if e.get('name') not in names]
        container['env'] = env + copy.deepcopy(entries)
    if not bucket.store.ca_secret:
        return
    volumes = [v for v in (pod_spec.get('volumes') or []) if v.get('name') != CA_VOLUME]
    pod_spec['volumes'] = volumes + [{'name': CA_VOLUME, 'secret': {'secretName': bucket.store.ca_secret}}]
    for container in containers:
        mounts = [m for m in (container.get('volumeMounts') or []) if m.get('name') != CA_VOLUME]
        container['volumeMounts'] = mounts + [{'name': CA_VOLUME, 'mountPath': CA_PATH, 'readOnly': True}]


def decide_pair(name: str, volumes: dict, bucket: Optional[str], remove: bool) -> tuple:
    """Decide what happens to the volumes and the bucket of a SUT that starts on persistent storage.

    They are used, kept and removed together, so anything but "both" or "neither" is refused:
    metadata without its objects, or objects without their metadata, would fail later and less
    clearly, or silently read the data of another load.

    :param name: Name of the bucket, for the messages.
    :param volumes: Name of each paired volume to its pair id; ``''`` for a volume without one,
        ``None`` for a volume that does not exist.
    :param bucket: Pair id of the bucket; ``''`` without one, ``None`` if it does not exist.
    :param remove: Existing storage is removed now (``-rsr``, ``-rsrp``).
    :return: ``(action, message)``: ``create``, ``reuse``, ``recreate`` (remove both, then create)
        or ``refuse`` with the reason.
    :rtype: tuple[str, str]
    """
    existing = {volume: pair for volume, pair in volumes.items() if pair is not None}
    absent = [volume for volume, pair in volumes.items() if pair is None]
    if not existing and bucket is None:
        return 'create', ''
    if remove:
        return 'recreate', ''
    names = ', '.join(existing)
    if not existing:
        return 'refuse', (f'bucket {name} exists, but its volume {", ".join(absent) or "(none)"} does not: '
                          'the objects have no metadata; remove it (-rsr)')
    if absent:
        return 'refuse', (f'only some volumes of the pair with bucket {name} exist ({names}; '
                          f'missing: {", ".join(absent)}); remove them (-rsr)')
    if bucket is None:
        return 'refuse', (f'volume {names} exists, but its bucket {name} does not: '
                          'the metadata points to objects that are gone; remove it (-rsr)')
    if not bucket or any(pair != bucket for pair in existing.values()):
        return 'refuse', (f'volume {names} and bucket {name} do not belong together ({PAIR_LABEL} differs); '
                          'remove them (-rsr)')
    return 'reuse', ''
