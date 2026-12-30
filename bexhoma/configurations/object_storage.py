"""
The bucket of a configuration's SUT: created or found at the start, removed with the SUT.

A bucket belongs to the SUT like its volume. On persistent storage (``-rst``) bucket and volumes
are a pair, marked by the label ``s3_pair``: both are reused, or both are removed (``-rsr``), and a
half of a pair is refused. Without persistent storage the bucket goes with the SUT.

Authors: Patrick K. Erdelt
Copyright (C) 2026 Patrick K. Erdelt
SPDX-License-Identifier: AGPL-3.0-or-later
See LICENSE for details.
"""
from __future__ import annotations

from datetime import datetime, timezone
from typing import TYPE_CHECKING, Optional, cast
from urllib.parse import urlsplit

from bexhoma import console
from ..object_storage import (BUCKET_COMPONENT, PAIR_LABEL, Bucket, ObjectStorageError, ObjectStorageUse,
                              ObjectStore, claim_document, decide_pair, marker_content, new_pair_id,
                              plain_environment, static_prefix)

if TYPE_CHECKING:
    from .base import SutConfiguration
    from .lifecycle import SutStart

__all__ = ['ObjectStorageManager']


class ObjectStorageManager:
    """Creates, reuses, measures and removes the bucket of a SUT (``cfg.object_storage``).

    :param config: The parent configuration this manager belongs to.
    """

    def __init__(self, config: SutConfiguration) -> None:
        self._config = config
        #: The bucket of the running SUT, else ``None``.
        self.bucket: Optional[Bucket] = None
        #: What the result folder records about the bucket of this repetition; never a key.
        self.record: dict = {}
        #: Kubernetes owner of the SUT's volumes: the Garage of the experiment, which holds their
        #: objects and is removed at its end. ``None`` for a store that stays.
        self.volume_owner: Optional[dict] = None
        # the bucket is one half of a pair with persistent volumes
        self._persistent = False

    @property
    def _cluster(self):
        """The bucket claims and S3 operations of the cluster."""
        return self._config.experiment.cluster.object_storage

    # ------------------------------------------------------------------
    # Start
    # ------------------------------------------------------------------

    def ensure(self, start: SutStart, already_deployed: bool) -> None:
        """Create the bucket of the SUT, or find the one that belongs to its volumes.

        Sets :attr:`bucket` and :attr:`record`, and the variables that are no secret in
        ``cfg.sut_parameters``. Does nothing for a DBMS without ``object_storage``.

        :param start: The values of this start.
        :param already_deployed: The SUT runs already: only find its bucket.
        :raises ObjectStorageError: Refused, or the store does not work.
        """
        cfg = self._config
        if not cfg.uses_object_storage():
            return
        try:
            self._ensure(start, already_deployed)
        except ObjectStorageError as error:
            raise ObjectStorageError(f'{start.configuration}: {error}') from error
        cfg.sut_parameters.update(plain_environment(cast(Bucket, self.bucket)))

    def _ensure(self, start: SutStart, already_deployed: bool) -> None:
        """The steps of :meth:`ensure`."""
        cfg = self._config
        # never None here: ensure() returns before for a DBMS without object storage
        store = cast(ObjectStore, cfg.get_object_store())
        self._persistent = start.use_storage and not start.use_ramdisk
        if self._persistent:
            experiment, configuration = cfg.storage_label, start.storage_configuration
        else:
            experiment, configuration = cfg.get_experiment_name(), start.configuration
        name = cfg.generate_component_name(
            app=start.app, component=BUCKET_COMPONENT, experiment=experiment, configuration=configuration)
        if already_deployed:
            if self.bucket is None:
                self._found(self._bucket_in_use(store, name), reused=True)
            return
        self.bucket = None
        self.record = {}
        if store.source == 'garage':
            self.volume_owner = self._cluster.garage.start(store, cfg.code, cfg.experiment.path)
        volumes = self._volume_pairs(start)
        existing = self._pair_of_bucket(store, name)
        if self._persistent:
            action, reason = decide_pair(name, volumes, existing, cfg.removes_storage_now())
            if action == 'refuse':
                raise ObjectStorageError(reason)
            self._refuse_if_in_use({pair for pair in [*volumes.values(), existing] if pair})
        else:
            # a bucket of this experiment's code is a leftover of a removal that failed
            action = 'create' if existing is None else 'recreate'
        if action == 'reuse':
            bucket = self._bucket_in_use(store, name)
            self._check(bucket)
            self._found(bucket, reused=True)
            return
        if action == 'recreate':
            # the volumes first: without them the objects are of no use, but not the other way round
            for volume, pair in volumes.items():
                if pair is not None:
                    self._config.lifecycle._remove_pvc(start.configuration, volume)
            if existing is not None:
                self._remove(store, name, existing)
        labels = {'app': start.app, 'component': BUCKET_COMPONENT, 'configuration': configuration,
                  'experiment': experiment, 'dbms': cfg.docker, 'volume': cfg.volume, 'store': store.name}
        self._found(self._create(store, name, labels), reused=False)

    def _found(self, bucket: Bucket, reused: bool) -> None:
        """Note the bucket the SUT uses, and what the results record about it."""
        store = bucket.store
        self.bucket = bucket
        self.record = {
            'store': store.name, 'source': store.source, 'endpoint': urlsplit(bucket.endpoint).netloc,
            'region': store.region, 'path_style': store.path_style, 'name': bucket.name, 'bucket': bucket.bucket,
            'prefix': bucket.prefix, 'pair': bucket.pair, 'reused': reused,
            'jobs': cast(ObjectStorageUse, self._config.object_storage_use()).jobs}
        console.info(f"{self._config.configuration:30s}: object storage {bucket.name} "
                     f"({'reused' if reused else 'new'}, store {store.name}, bucket {bucket.bucket}/{bucket.prefix})")

    def _volume_pairs(self, start: SutStart) -> dict:
        """The volumes that belong to the bucket, and the pair id of each.

        :param start: The values of this start.
        :return: Name of the volume to its pair id, ``''`` without one, ``None`` if it does not
            exist; empty without persistent storage.
        :raises ObjectStorageError: The SUT template has no volume for the labels.
        """
        if not self._persistent:
            return {}
        cfg = self._config
        infos = cfg.deployment_infos
        volumes = [pvc for info in infos['deployment'].values() for pvc in info.get('pvc', [])]
        if start.name_pvc not in volumes:
            raise ObjectStorageError(
                f'{cfg.sut_template} has no volume, but a DBMS with object storage needs one with -rst: '
                'its labels say what is loaded')
        cache = cast(ObjectStorageUse, cfg.object_storage_use()).cache
        for component, info in infos['statefulset'].items():
            if component not in cache:
                volumes += info.get('pvc', [])
        pairs = {}
        for volume in dict.fromkeys(volumes):
            labels = cfg.experiment.cluster.api.get_pvc_labels(pvc=volume)
            pairs[volume] = (labels[0] or {}).get(PAIR_LABEL, '') if labels else None
        return pairs

    def _refuse_if_in_use(self, pairs: set) -> None:
        """Refuse a pair that a running SUT uses: nothing else keeps two SUTs off the same bucket.

        :param pairs: Ids of the pairs found.
        """
        if not pairs:
            return
        for pod in self._config.experiment.cluster.api.list_pods_full(component='sut'):
            if (pod.metadata.labels or {}).get(PAIR_LABEL) in pairs:
                raise ObjectStorageError(
                    f'its volume and bucket are in use by the running SUT {pod.metadata.name}')

    def _pair_of_bucket(self, store: ObjectStore, name: str) -> Optional[str]:
        """The pair id of a bucket: ``''`` without one, ``None`` if the bucket does not exist."""
        if store.source == 'claim':
            claim = self._cluster.get_claim(name)
            return None if claim is None else (claim['metadata'].get('labels') or {}).get(PAIR_LABEL, '')
        found = self._cluster.run_in(self._static_bucket(store, name), 'read')
        if found['marker'] is None:
            if found['objects']:
                raise ObjectStorageError(
                    f'prefix {static_prefix(store, name)} in bucket {store.bucket} has objects that are not '
                    "bexhoma's (no marker): remove them, or choose another 'prefix' for the store")
            return None
        return str(found['marker'].get('pair', ''))

    @staticmethod
    def _static_bucket(store: ObjectStore, name: str, pair: str = '') -> Bucket:
        """The prefix of a ``static`` or ``garage`` store as a bucket."""
        return Bucket(store=store, name=name, endpoint=store.endpoint, bucket=store.bucket,
                      prefix=static_prefix(store, name), secret=store.secret, pair=pair)

    def _bucket_in_use(self, store: ObjectStore, name: str) -> Bucket:
        """An existing bucket, ready to be used.

        :raises ObjectStorageError: It does not exist, or is not ready.
        """
        if store.source != 'claim':
            pair = self._pair_of_bucket(store, name)
            if pair is None:
                raise ObjectStorageError(f'prefix {static_prefix(store, name)} does not exist')
            return self._static_bucket(store, name, pair)
        claim = self._cluster.get_claim(name)
        if claim is None:
            raise ObjectStorageError(f'bucket {name} does not exist')
        if claim['metadata'].get('deletionTimestamp'):
            raise ObjectStorageError(f'bucket {name} is being removed')
        if (claim.get('status') or {}).get('phase') != 'Bound':
            raise ObjectStorageError(f'bucket {name} is not bound')
        return self._cluster.bucket_of_claim(store, claim)

    def _create(self, store: ObjectStore, name: str, labels: dict) -> Bucket:
        """Create a bucket (or the marker of a prefix) with a new pair id, and check that it works."""
        pair = new_pair_id()
        if store.source != 'claim':
            bucket = self._static_bucket(store, name, pair)
            self._check(bucket)
            created = datetime.now(timezone.utc).isoformat(timespec='seconds')
            self._cluster.run_in(bucket, 'create', marker=marker_content(name, pair, labels, created))
            return bucket
        try:
            bucket = self._cluster.bucket_of_claim(
                store, self._cluster.create_claim(claim_document(name, store, labels, pair)))
            self._check(bucket)
            return bucket
        except ObjectStorageError:
            # no SUT ever used it: left behind, it would make the next run refuse
            self._discard(store, name, pair)
            raise

    def _discard(self, store: ObjectStore, name: str, pair: str) -> None:
        """Remove a claim whose creation failed, if it is the one of this run; only report a failure."""
        try:
            if self._pair_of_bucket(store, name) == pair:
                self._cluster.delete_claim(name, store.delete_timeout)
        except ObjectStorageError as error:
            console.warning(f"{self._config.configuration:30s}: bucket {name} is left behind: {error}")

    def _check(self, bucket: Bucket) -> None:
        """Test the store with one object, once per store and experiment."""
        checked = self._config.experiment.__dict__.setdefault('object_stores_checked', set())
        if bucket.store.name in checked:
            return
        self._cluster.run_in(bucket, 'check')
        checked.add(bucket.store.name)
        console.info(f"{self._config.configuration:30s}: object store {bucket.store.name} works")

    # ------------------------------------------------------------------
    # After loading
    # ------------------------------------------------------------------

    def measure(self) -> dict:
        """Add number and bytes of the objects to the record, once per repetition (after loading).

        :return: The record; empty for a DBMS without object storage. A failure is only printed.
        :rtype: dict
        """
        if self.bucket is not None and 'objects' not in self.record:
            try:
                size = self._cluster.run_in(self.bucket, 'size')
                self.record.update(objects=size['objects'], bytes=size['bytes'])
            except ObjectStorageError as error:
                console.info(f"{self._config.configuration:30s}: size of the bucket is unknown: {error}")
                self.record.update(objects=None, bytes=None)
        return dict(self.record)

    # ------------------------------------------------------------------
    # Removal
    # ------------------------------------------------------------------

    def _remove(self, store: ObjectStore, name: str, pair: str) -> None:
        """Remove a bucket (or the objects of a prefix) and wait until it is gone."""
        console.info(f"{self._config.configuration:30s}: bucket {name} should be removed")
        if store.source == 'claim':
            self._cluster.delete_claim(name, store.delete_timeout)
        else:
            self._cluster.purge(self._static_bucket(store, name, pair))
        console.info(f"{self._config.configuration:30s}: bucket {name} is gone")

    def remove_after_stop(self) -> None:
        """Remove the bucket of a SUT that was stopped, unless its volumes are kept.

        Waits for the SUT's pods first: unlike a volume, a bucket in use is not protected, and a
        DBMS may write until its end. A failure becomes a failed test of the experiment.
        """
        bucket = self.bucket
        if bucket is None:
            return
        cfg = self._config
        self.bucket = None
        if self._persistent and cfg.storage.get('keep'):
            return
        components = {'sut'} | set(cfg.deployment_infos.get('deployment', {})) | set(
            cfg.deployment_infos.get('statefulset', {})) | set(cfg.deployment_infos.get('job', {}))
        try:
            self._cluster.wait_for_pods_gone(cfg.code, components, cfg.configuration)
            self._remove(bucket.store, bucket.name, bucket.pair)
        except ObjectStorageError as error:
            left = (f'bucket {bucket.name}' if bucket.store.source == 'claim'
                    else f'prefix {bucket.prefix} in bucket {bucket.bucket}')
            reason = f'Object storage removed ({cfg.configuration}: {left} is left behind: {error})'
            console.warning(f"{cfg.configuration:30s}: {left} is left behind: {error}")
            cfg.experiment.results.record_runtime_failure(reason)
