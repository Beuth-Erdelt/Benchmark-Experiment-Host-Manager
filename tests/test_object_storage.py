"""
Tests of object storage (S3, #1067 and #1007): store configuration, names, environment, the pair of
bucket and volume, and the bucket's life with a SUT on an in-memory cluster.

Authors: Patrick K. Erdelt
Copyright (C) 2026 Patrick K. Erdelt
SPDX-License-Identifier: AGPL-3.0-or-later
See LICENSE for details.
"""
from __future__ import annotations

import copy
import json
import os
import types
import unittest
from unittest import mock

import yaml

from bexhoma import object_storage as s3
from bexhoma import publish
from bexhoma.cluster.object_storage import PROGRAM_LOADER, ClusterObjectStorage
from bexhoma.collectors.base import get_phase_factors
from bexhoma.configurations.manifest import JobSpec
from bexhoma.experiments.base import ExperimentBase
from bexhoma.scripts import experimentsmanager

from . import test_naming_conformance as naming
from .object_storage_fakes import ACCESS_KEY, SECRET_KEY, STORES, add_object_storage, pod
from .stubs import bare_cluster


class StoreTest(unittest.TestCase):
    """parse_store() and select_store()."""

    def refused(self, entry, *words, name='x'):
        with self.assertRaises(s3.ObjectStorageError) as caught:
            s3.parse_store(name, entry)
        for word in words:
            self.assertIn(word, str(caught.exception))
        return str(caught.exception)

    def test_defaults(self):
        store = s3.parse_store('ceph', STORES['ceph'])
        self.assertEqual((store.region, store.path_style, store.tls_verify, store.ca_secret),
                         ('us-east-1', True, True, ''))
        self.assertEqual(store.secret_keys, ('AWS_ACCESS_KEY_ID', 'AWS_SECRET_ACCESS_KEY'))

    def test_static(self):
        store = s3.parse_store('aws', {**STORES['aws'], 'endpoint': 'http://minio:9000/', 'prefix': '/a/b/',
                                       'secret_keys': ['user', 'pass']})
        self.assertEqual((store.endpoint, store.prefix, store.secret_keys),
                         ('http://minio:9000', 'a/b', ('user', 'pass')))

    def test_refused(self):
        self.refused({'source': 'minio'}, 'source')
        self.refused({'source': 'claim'}, 'missing', 'storage_class')
        self.refused({**STORES['ceph'], 'bucket': 'x'}, 'unknown', 'bucket')
        self.refused({**STORES['aws'], 'storage_class': 'x'}, 'unknown', 'storage_class')
        self.refused({**STORES['aws'], 'secret': ''}, 'missing', 'secret')
        self.refused({**STORES['aws'], 'prefix': '/'}, 'prefix')
        self.refused({**STORES['aws'], 'endpoint': 's3.example.org'}, 'endpoint')
        self.refused({**STORES['aws'], 'endpoint': 'https://user:pw@s3.example.org'}, 'endpoint')
        self.refused({**STORES['aws'], 'path_style': 'yes'}, 'path_style')
        self.refused({**STORES['ceph'], 'delete_timeout': 0}, 'delete_timeout')
        self.refused({**STORES['aws'], 'secret_keys': ['one']}, 'secret_keys')
        self.refused(STORES['ceph'], 'name', name='My Store')
        with self.assertRaises(s3.ObjectStorageError):
            s3.parse_stores(['ceph'])

    def test_garage(self):
        store = s3.parse_store('garage', STORES['garage'])
        self.assertEqual((store.storage_size, store.endpoint), ('20Gi', ''))
        used = s3.garage_store(store, 'bexhoma', '42', '{service}.ns.svc')
        self.assertEqual((used.endpoint, used.bucket, used.secret, used.prefix),
                         ('http://bexhoma-garage-42.ns.svc:3900', 'bexhoma', 'bexhoma-garage-42', 'bexhoma'))
        self.refused({'source': 'garage'}, 'missing', 'storage_class')
        self.refused({**STORES['garage'], 'tls_verify': False}, 'unknown', 'tls_verify')

    def test_keys_in_the_config_are_refused_and_not_repeated(self):
        for key in ('access_key', 'secret_key', 'AWS_SECRET_ACCESS_KEY', 'accessKey', 'password'):
            message = self.refused({**STORES['aws'], key: SECRET_KEY}, key, 'Kubernetes Secret')
            self.assertNotIn(SECRET_KEY, message)

    def test_selection(self):
        both = s3.parse_stores(STORES)
        one = {'ceph': both['ceph']}
        self.assertEqual(s3.parse_stores(None), {})
        self.assertIsNone(s3.select_store(both, None, []))
        self.assertEqual(s3.select_store(one, None, ['CH-1']).name, 'ceph')
        self.assertEqual(s3.select_store(both, 'aws', ['CH-1']).name, 'aws')
        for stores, requested, users in ((both, None, ['CH-1']), ({}, None, ['CH-1']), (both, 'gcs', ['CH-1']),
                                         (both, 'aws', []), (both, 'gcs', [])):
            with self.subTest(requested=requested, users=users), self.assertRaises(s3.ObjectStorageError):
                s3.select_store(stores, requested, users)

    def test_use_of_a_dbms(self):
        self.assertIsNone(s3.object_storage_use({}))
        self.assertIsNone(s3.object_storage_use(None))
        self.assertEqual(s3.object_storage_use({'object_storage': True}), s3.ObjectStorageUse())
        self.assertEqual(
            s3.object_storage_use({'object_storage': {'jobs': True, 'volume': 'labels', 'cache': ['worker']}}),
            s3.ObjectStorageUse(jobs=True, label_volume=True, cache=('worker',)))
        for wrong in ({'job': True}, {'volume': 'none'}, 'ceph'):
            with self.assertRaises(s3.ObjectStorageError):
                s3.object_storage_use({'object_storage': wrong})


class DocumentTest(unittest.TestCase):
    """The claim, the environment, and the decision table."""

    def test_claim(self):
        claim = s3.claim_document('n', s3.parse_store('ceph', STORES['ceph']), {'app': 'bexhoma'}, 'p1')
        self.assertEqual(claim['metadata']['labels'], {'app': 'bexhoma', 's3_pair': 'p1', 's3_prefix': 'data'})
        self.assertEqual(claim['spec']['storageClassName'], 'rook-ceph-bucket')
        # the cluster appends 37 characters, a bucket name may have 63
        self.assertLessEqual(len(claim['spec']['generateBucketName']), 26)

    def test_prefix_of_claims_is_kept_in_published_results(self):
        self.assertEqual(publish._object_storage_terms({'prefix': s3.CLAIM_PREFIX}), set())

    def test_endpoint(self):
        self.assertEqual(s3.claim_endpoint({'BUCKET_HOST': 'h', 'BUCKET_PORT': '443'}), 'https://h:443')
        self.assertEqual(s3.claim_endpoint({'BUCKET_HOST': 'h', 'BUCKET_PORT': '80'}), 'http://h:80')
        self.assertEqual(s3.claim_endpoint({'BUCKET_HOST': 'h'}), 'http://h:80')

    def bucket(self, **settings):
        store = s3.parse_store('aws', {**STORES['aws'], **settings})
        return s3.Bucket(store=store, name='n', endpoint=store.endpoint, bucket='b', prefix='bexhoma/n',
                         secret='my-s3', pair='p1')

    def test_environment(self):
        spec = {'containers': [{'name': 'dbms', 'env': [{'name': 'A', 'value': '1'},
                                                        {'name': 'BEXHOMA_S3_ACCESS_KEY', 'value': 'template'}]},
                               {'name': 'other', 'env': None}],
                'initContainers': [{'name': 'init'}]}
        s3.apply_object_storage(spec, self.bucket())
        for container in spec['containers'] + spec['initContainers']:
            env = {entry['name']: entry for entry in container['env']}
            self.assertEqual(len(env), len(container['env']))
            self.assertEqual(env['BEXHOMA_S3_PATH_STYLE']['value'], 'false')
            self.assertEqual(env['BEXHOMA_S3_PREFIX']['value'], 'bexhoma/n')
            for variable, key in (('BEXHOMA_S3_ACCESS_KEY', 'AWS_ACCESS_KEY_ID'),
                                  ('BEXHOMA_S3_SECRET_KEY', 'AWS_SECRET_ACCESS_KEY')):
                self.assertEqual(env[variable], {
                    'name': variable, 'valueFrom': {'secretKeyRef': {'name': 'my-s3', 'key': key}}})
        self.assertEqual(spec['containers'][0]['env'][0], {'name': 'A', 'value': '1'})
        self.assertNotIn('volumes', spec)
        self.assertNotIn('&id', yaml.dump(spec))

    def test_ca(self):
        spec = {'containers': [{'name': 'dbms'}]}
        for _ in range(2):
            s3.apply_object_storage(spec, self.bucket(ca_secret='ca'))
        self.assertEqual(spec['volumes'], [{'name': 'bexhoma-s3-ca', 'secret': {'secretName': 'ca'}}])
        self.assertEqual([m['mountPath'] for m in spec['containers'][0]['volumeMounts']], ['/etc/bexhoma-s3-ca'])

    def test_pair_table(self):
        both = ('v1', 'v2')
        for pairs, bucket, expected in (
                ((None, None), None, 'create'),
                (('p', 'p'), 'p', 'reuse'),
                (('p', 'p'), 'q', 'refuse'),
                (('p', 'q'), 'p', 'refuse'),
                (('', ''), 'p', 'refuse'),
                (('', ''), '', 'refuse'),
                (('p', 'p'), None, 'refuse'),
                ((None, None), 'p', 'refuse'),
                (('p', None), 'p', 'refuse'),
                (('p', None), None, 'refuse')):
            with self.subTest(pairs=pairs, bucket=bucket):
                action, message = s3.decide_pair('b', dict(zip(both, pairs)), bucket, remove=False)
                self.assertEqual(action, expected)
                if action == 'refuse':
                    self.assertIn('-rsr', message)
                    self.assertIn('bucket b', message)
                    self.assertIn('v1', message)
                action, _ = s3.decide_pair('b', dict(zip(both, pairs)), bucket, remove=True)
                self.assertEqual(action, 'create' if expected == 'create' else 'recreate')


class SutBucketTest(naming.SutManifestPerRunTest):
    """start_sut() and stop_sut() of a DBMS with object storage."""

    TEMPLATE = 'deploymenttemplate-PostgreSQL.yml'

    def setUp(self) -> None:
        super().setUp()
        cfg = self.cfg
        self.volumes = {}       # name -> labels
        self.use('ceph')
        cfg.sut_template = self.TEMPLATE
        cfg.wait = lambda *args, **kwargs: None
        cfg.experiment.args_dict = {}
        cfg.experiment.cluster.delete_pvc = self.delete_pvc
        cfg.experiment.cluster.api.get_pvc = lambda *a, pvc='', **kw: [
            v for v in self.volumes if (v == pvc if pvc else 'storage' in v)]
        cfg.experiment.cluster.api.pvc_exists = lambda name: name in self.volumes
        cfg.experiment.cluster.api.get_pvc_labels = lambda *a, pvc='', **kw: (
            [self.volumes[pvc]] if pvc in self.volumes else [])
        cfg.experiment.cluster.api.get_pvc_storage_class = lambda name: 'nvme'
        for name in ('get_stateful_sets', 'get_services'):
            setattr(cfg.experiment.cluster.api, name, lambda *a, **kw: [])
        for name in ('delete_deployment', 'delete_pod_disruption_budgets'):
            setattr(cfg.experiment.cluster, name, lambda *a, **kw: self.fake.log.append('delete SUT'))
        cfg.experiment.cluster.jobs = types.SimpleNamespace(get_jobs=lambda *a, **kw: [])
        cfg.experiment.loading_active = False
        cfg.experiment.monitoring_active = False
        self.failures = []
        cfg.experiment.results.record_runtime_failure = self.failures.append
        silence = mock.patch('builtins.print')
        self.printed = silence.start()
        self.addCleanup(silence.stop)

    # the tests of the base class are not repeated here
    test_manifest_written_and_deployed_on_first_run = None
    test_second_run_archives_a_new_manifest_without_redeploying = None
    test_deployment_name_is_stable_across_runs = None

    def use(self, *stores, declared=True):
        self.fake = add_object_storage(self.cfg.experiment.cluster, stores)
        self.cfg.dockertemplate = dict(self.cfg.dockertemplate, object_storage=declared)
        self.cfg.experiment.__dict__.pop('object_stores_checked', None)

    def persistent(self, cfg=None):
        (cfg or self.cfg).storage = {'storageClassName': 'nvme', 'storageSize': '50Gi', 'keep': True}
        self.cfg.experiment.cluster.storage_classes = ['nvme']

    def delete_pvc(self, name):
        self.volumes.pop(name, None)
        self.fake.log.append(f'delete volume {name}')
        return True

    def start(self):
        """Start the SUT; its new volumes exist afterwards."""
        self.already_running_deployments = []
        self.cfg.deployment_infos = {}
        self.cfg.lifecycle.start_sut()
        name = sorted(p for p in os.listdir(self.tmp_dir.name) if p.startswith('bexhoma-sut-') and p.endswith('.yml'))[-1]
        with open(os.path.join(self.tmp_dir.name, name), encoding='utf-8') as f:
            self.manifest_text = f.read()
        docs = list(yaml.safe_load_all(self.manifest_text))
        for doc in docs:
            if doc['kind'] == 'PersistentVolumeClaim':
                self.volumes[doc['metadata']['name']] = {**doc['metadata']['labels'], 'loaded': 'True'}
            for claim in doc.get('spec', {}).get('volumeClaimTemplates', []):
                for worker in range(doc['spec']['replicas']):
                    self.volumes[f"bxw-{doc['metadata']['name']}-{worker}"] = dict(claim['metadata']['labels'])
        return docs

    def refused(self, *words):
        with self.assertRaises(s3.ObjectStorageError) as caught:
            self.start()
        for word in words:
            self.assertIn(word, str(caught.exception))
        self.assertEqual(self.created_objects, self.created_before)

    created_before: list = []

    @property
    def claims(self):
        return self.fake.claims.claims

    def test_without_the_declaration_nothing_happens(self):
        self.use('ceph', declared=False)
        self.start()
        self.assertEqual(self.fake.log, [])
        self.assertNotIn('BEXHOMA_S3', self.manifest_text)
        self.assertNotIn('BEXHOMA_S3_BUCKET', self.cfg.sut_parameters)

    def test_ephemeral_bucket_goes_with_the_sut(self):
        self.cfg.storage = {}
        docs = self.start()
        name, = self.claims
        self.assertEqual(name, f'bexhoma-bucket-{self.cfg.configuration}-{self.cfg.code}'.lower())
        labels = self.claims[name]['metadata']['labels']
        self.assertEqual((labels['component'], labels['experiment'], labels['store']), ('bucket', self.cfg.code, 'ceph'))
        deployment, = [d for d in docs if d['kind'] == 'Deployment']
        env = {e['name']: e for e in deployment['spec']['template']['spec']['containers'][0]['env']}
        self.assertEqual(env['BEXHOMA_S3_ENDPOINT']['value'], 'http://rgw.store.svc:80')
        self.assertEqual(env['BEXHOMA_S3_PREFIX']['value'], 'data')
        self.assertEqual(self.cfg.object_storage.record['prefix'], 'data')
        self.assertEqual(env['BEXHOMA_S3_SECRET_KEY']['valueFrom']['secretKeyRef']['name'], name)
        self.assertEqual(deployment['spec']['template']['metadata']['labels']['s3_pair'], labels['s3_pair'])
        self.assertNotIn('s3_pair', deployment['spec']['selector']['matchLabels'])
        self.fake.pods = [pod('sut-0', app='bexhoma', component='sut', experiment=self.cfg.code,
                              configuration=self.cfg.configuration)]

        def gone(*args, **kwargs):
            self.fake.log.append('pods gone')
            self.fake.pods = []
        self.cfg.experiment.cluster.wait = gone
        self.cfg.lifecycle.stop_sut()
        self.assertEqual(self.claims, {})
        self.assertLess(self.fake.log.index('delete SUT'), self.fake.log.index('pods gone'))
        self.assertLess(self.fake.log.index('pods gone'), self.fake.log.index(f'delete claim {name}'))
        self.assertEqual(self.failures, [])

    def test_leftover_of_the_same_run_is_replaced(self):
        self.cfg.storage = {}
        self.start()
        first = next(iter(self.claims.values()))['metadata']['labels']['s3_pair']
        self.start()
        self.assertNotEqual(next(iter(self.claims.values()))['metadata']['labels']['s3_pair'], first)

    def test_pair_is_kept_and_reused(self):
        self.persistent()
        self.start()
        name, = self.claims
        self.assertIn('nvme-ceph', name)
        volume, = self.volumes
        pair = self.volumes[volume]['s3_pair']
        self.assertEqual(self.claims[name]['metadata']['labels']['s3_pair'], pair)
        self.assertEqual(self.claims[name]['metadata']['labels']['experiment'], self.cfg.storage_label)
        self.cfg.lifecycle.stop_sut()
        self.assertIn(name, self.claims)
        self.cfg.reset_sut()
        self.start()
        self.assertTrue(self.cfg.object_storage.record['reused'])
        self.assertEqual(self.cfg.object_storage.bucket.pair, pair)
        self.assertEqual(self.fake.log.count('s3 check data'), 1, 'one check per store and experiment')

    def test_kept_bucket_without_a_prefix_is_refused(self):
        """Older versions wrote to the root of the bucket: that data must not be taken for an empty bucket."""
        self.persistent()
        self.start()
        name, = self.claims
        self.cfg.lifecycle.stop_sut()
        self.cfg.reset_sut()
        del self.claims[name]['metadata']['labels']['s3_prefix']
        self.created_before = list(self.created_objects)
        self.refused(name, 'older version', '-rsr')
        self.assertIn(name, self.claims, 'nothing is removed without -rsr')
        self.assertEqual(len(self.volumes), 1)
        self.cfg.experiment.args_dict = {'request_storage_remove': True}
        self.start()
        self.assertEqual(self.claims[name]['metadata']['labels']['s3_prefix'], 'data')
        self.assertFalse(self.cfg.object_storage.record['reused'])

    def test_removal_does_not_need_the_prefix(self):
        self.cfg.storage = {}
        self.start()
        claim, = self.claims.values()
        del claim['metadata']['labels']['s3_prefix']
        self.assertEqual(self.cfg.experiment.cluster.object_storage.remove_of_experiment(str(self.cfg.code)), [])
        self.assertEqual(self.claims, {})

    def test_half_pairs_are_refused_and_rsr_repairs_them(self):
        self.persistent()
        self.start()
        self.cfg.reset_sut()
        self.created_before = list(self.created_objects)
        claims, volumes = copy.deepcopy(self.claims), copy.deepcopy(self.volumes)
        volume, = volumes
        name, = claims

        def restore():
            self.claims.clear()
            self.claims.update(copy.deepcopy(claims))
            self.volumes.clear()
            self.volumes.update(copy.deepcopy(volumes))

        def no_bucket():
            self.claims.clear()

        def no_volume():
            self.volumes.clear()

        def other_pair():
            self.volumes[volume]['s3_pair'] = 'other'
        for damage in (no_bucket, no_volume, other_pair):
            with self.subTest(damage.__name__):
                restore()
                damage()
                self.cfg.experiment.args_dict = {}
                self.refused(name, volume, '-rsr')
                self.cfg.experiment.args_dict = {'request_storage_remove': True}
                self.start()
                self.created_before = list(self.created_objects)
                self.assertNotEqual(self.claims[name]['metadata']['labels']['s3_pair'],
                                    claims[name]['metadata']['labels']['s3_pair'])
                self.assertEqual(self.claims[name]['metadata']['labels']['s3_pair'], self.volumes[volume]['s3_pair'])

    def test_removal_order(self):
        """The volumes go first: metadata must not outlive its objects."""
        self.persistent()
        self.start()
        self.cfg.experiment.args_dict = {'request_storage_remove': True}
        self.fake.log.clear()
        self.start()
        self.assertEqual([entry.split(' bexhoma')[0] for entry in self.fake.log],
                         ['delete volume', 'delete claim', 'create claim'])

    def test_pair_in_use_is_refused(self):
        self.persistent()
        self.start()
        self.cfg.reset_sut()
        self.created_before = list(self.created_objects)
        pair = self.cfg.object_storage.bucket.pair
        self.fake.pods = [pod('other-sut', app='bexhoma', component='sut', experiment='42', s3_pair=pair)]
        self.refused('in use', 'other-sut')
        self.cfg.experiment.args_dict = {'request_storage_remove': True}
        self.refused('in use', 'other-sut')
        self.assertEqual(len(self.claims), 1)

    def test_workers(self):
        """Volumes of the workers belong to the pair, a cache does not."""
        for cache in ((), ('worker',)):
            with self.subTest(cache=cache):
                self.volumes.clear()
                self.use('ceph', declared={'cache': cache})
                self.cfg.sut_template = 'deploymenttemplate-Citus.yml'
                self.cfg.reset_sut()
                self.persistent()
                self.cfg.num_worker = 2
                docs = self.start()
                workers = [v for v in self.volumes if v.startswith('bxw-')]
                self.assertEqual(len(workers), 2)
                self.assertEqual(['s3_pair' in self.volumes[w] for w in workers], [not cache] * 2)
                stateful, = [d for d in docs if d['kind'] == 'StatefulSet']
                self.assertIn('BEXHOMA_S3_SECRET_KEY',
                              [e['name'] for e in stateful['spec']['template']['spec']['containers'][0]['env']])
                del self.volumes[workers[1]]
                self.created_before = list(self.created_objects)
                self.cfg.reset_sut()
                if cache:
                    self.start()
                else:
                    self.refused('only some volumes')

    def test_garage_ephemeral(self):
        """Started once with the first SUT, used like a static store, removed at the end."""
        self.use('garage')
        self.cfg.storage = {}
        deployment, = [d for d in self.start() if d['kind'] == 'Deployment']
        name = f'bexhoma-garage-{self.cfg.code}'
        host = f'{name}.bexhoma.svc.cluster.local'
        env = {e['name']: e for e in deployment['spec']['template']['spec']['containers'][0]['env']}
        self.assertEqual(env['BEXHOMA_S3_ENDPOINT']['value'], f'http://{host}:3900')
        self.assertEqual(env['BEXHOMA_S3_SECRET_KEY']['valueFrom']['secretKeyRef'],
                         {'name': name, 'key': 'AWS_SECRET_ACCESS_KEY'})
        self.assertEqual(self.cfg.object_storage.record['source'], 'garage')
        self.assertIn(f'root_domain = ".{host}"', self.fake.garage.documents['Secret']['stringData']['garage.toml'])
        self.cfg.lifecycle.stop_sut()
        self.assertEqual(self.fake.s3.objects, {})
        self.start()
        self.assertEqual(self.fake.garage.started, 1)
        self.cfg.lifecycle.stop_sut()
        self.experiment_ends()
        self.assertEqual(self.fake.garage.deployments, {})
        self.assertEqual(self.fake.log[-1], 'delete garage')

    def experiment_ends(self):
        """What the experiment does after its main loop."""
        experiment = self.cfg.experiment
        experiment.configurations = [self.cfg]
        experiment.code = self.cfg.code
        ExperimentBase.stop_object_store(experiment)

    def test_garage_owns_the_volumes(self):
        """A repetition reuses volume and bucket; both end with the Garage."""
        for template, workers in (('', 0), ('deploymenttemplate-Citus.yml', 2)):
            with self.subTest(template=template):
                self.volumes.clear()
                self.use('garage')
                self.persistent()
                self.cfg.sut_template = template or self.cfg.sut_template
                self.cfg.num_worker = workers
                docs = self.start()
                owner = {'apiVersion': 'apps/v1', 'kind': 'Deployment', 'uid': 'uid-1',
                         'name': f'bexhoma-garage-{self.cfg.code}'}
                claims = [d for d in docs if d['kind'] == 'PersistentVolumeClaim'] + [
                    claim for d in docs for claim in d['spec'].get('volumeClaimTemplates', [])]
                self.assertEqual(len(claims), 2 if workers else 1)
                for claim in claims:
                    self.assertEqual(claim['metadata']['ownerReferences'], [owner])
                self.experiment_ends()
                self.assertEqual(len(self.fake.garage.deployments), 1, 'kept with the SUT')
                self.cfg.lifecycle.stop_sut()
                self.cfg.reset_sut()
                self.start()
                self.assertTrue(self.cfg.object_storage.record['reused'])
                self.cfg.lifecycle.stop_sut()
                self.experiment_ends()
                self.assertEqual(self.fake.garage.deployments, {})
                # a volume that outlived its Garage is refused, not taken for loaded data
                self.cfg.reset_sut()
                self.created_before = list(self.created_objects)
                self.refused('does not')

    def test_garage_that_fails_is_not_left_behind(self):
        for error, words in (('put_object', 'does not work'), (None, 'dashboard')):
            with self.subTest(error=error), mock.patch('bexhoma.cluster.garage.START_TIMEOUT_SECONDS', -1):
                self.use('garage')
                if error:
                    self.fake.s3.fail = {error: 'NoSuchBucket'}
                else:
                    self.cfg.experiment.cluster.components.get_dashboard_pod_name = lambda *a, **kw: ''
                self.refused(words)
                self.assertEqual(self.fake.garage.deployments, {})

    def test_garage_keys(self):
        self.use('garage')
        cluster = self.cfg.experiment.cluster
        apply, answers = cluster.apply_secret, [False, True]    # an expired token fails the first request
        cluster.apply_secret = lambda document: answers.pop(0) and apply(document)
        self.start()
        secret = self.fake.garage.documents['Secret']['stringData']
        self.assertRegex(secret['AWS_ACCESS_KEY_ID'], '^GK[0-9a-f]{24}$')
        self.assertRegex(secret['AWS_SECRET_ACCESS_KEY'], '^[0-9a-f]{64}$')
        files = [os.path.join(self.tmp_dir.name, name) for name in os.listdir(self.tmp_dir.name)]
        text = ''.join(open(name, encoding='utf-8').read() for name in files if os.path.isfile(name))
        text += secret['garage.toml'] + str(self.printed.call_args_list) + str(self.cfg.object_storage.record)
        for key in ('AWS_ACCESS_KEY_ID', 'AWS_SECRET_ACCESS_KEY', 'rpc-secret'):
            self.assertNotIn(secret[key], text)

    def test_labels_only_volume_has_a_fixed_size(self):
        self.use('ceph', declared={'volume': 'labels'})
        self.persistent()
        docs = self.start()
        volume, = [d for d in docs if d['kind'] == 'PersistentVolumeClaim']
        self.assertEqual(volume['spec']['resources']['requests']['storage'], '1Gi')

    def test_template_without_volume_is_refused(self):
        self.persistent()
        self.cfg.sut_template = 'deploymenttemplate-Dummy.yml'
        self.refused('has no volume')

    def test_unanswered_reads_are_no_missing_bucket(self):
        self.persistent()
        self.fake.claims.error = 500
        self.refused('did not answer')

    def test_failed_check_leaves_nothing(self):
        self.persistent()
        self.fake.s3.fail = {'put_object': 'InvalidAccessKeyId'}
        self.refused('credentials')
        self.assertEqual(self.claims, {})

    def test_claim_that_is_never_bound(self):
        self.fake.claims.phase = 'Pending'
        with mock.patch('bexhoma.cluster.object_storage.BIND_TIMEOUT_SECONDS', -1):
            self.refused('not bound', 'rook-ceph-bucket')
        self.assertEqual(self.claims, {})

    def test_failed_removal_is_a_failed_test(self):
        self.cfg.storage = {}
        self.start()
        self.fake.claims.error = 500
        self.cfg.lifecycle.stop_sut()
        self.assertEqual(len(self.failures), 1)
        self.assertIn('Object storage removed', self.failures[0])
        self.assertIn('bucket bexhoma-bucket-', self.failures[0])

    def test_static_store(self):
        self.use('aws')
        self.cfg.storage = {}
        foreign = {('my-bucket', 'bexhoma/other/x'): b'1', ('my-bucket', 'data'): b'2'}
        self.fake.s3.objects.update(foreign)
        self.start()
        prefix = self.cfg.object_storage.bucket.prefix
        self.assertEqual(prefix, f'bexhoma/bexhoma-bucket-{self.cfg.configuration}-{self.cfg.code}'.lower())
        marker = json.loads(self.fake.s3.objects[('my-bucket', prefix + '/.bexhoma.json')])
        self.assertEqual((marker['pair'], marker['experiment']), (self.cfg.object_storage.bucket.pair, self.cfg.code))
        for number in range(5):
            self.fake.s3.objects[('my-bucket', f'{prefix}/part-{number}')] = b'12345'
        record = self.cfg.object_storage.measure()
        self.assertEqual((record['objects'], record['bytes'], record['endpoint']), (5, 25, 's3.example.org'))
        self.cfg.lifecycle.stop_sut()
        self.assertEqual(self.fake.s3.objects, foreign)
        self.assertEqual(self.failures, [])

    def test_static_pair(self):
        self.use('aws')
        self.persistent()
        self.start()
        self.cfg.lifecycle.stop_sut()
        self.cfg.reset_sut()
        self.start()
        self.assertTrue(self.cfg.object_storage.record['reused'])
        self.cfg.reset_sut()
        self.created_before = list(self.created_objects)
        prefix = self.cfg.object_storage.bucket.prefix
        del self.fake.s3.objects[('my-bucket', prefix + '/.bexhoma.json')]
        self.refused('does not', '-rsr')
        self.fake.s3.objects[('my-bucket', prefix + '/x')] = b'x'
        self.refused('no marker')

    def test_missing_secret(self):
        self.use('aws')
        del self.cfg.experiment.cluster.v1core.secrets['my-s3']
        self.refused('Secret my-s3 does not exist')
        self.cfg.experiment.cluster.v1core.secrets['my-s3'] = {'AWS_ACCESS_KEY_ID': 'x'}
        self.refused('has no AWS_SECRET_ACCESS_KEY')

    def test_keys_stay_out_of_records_and_manifests(self):
        for store in ('ceph', 'aws'):
            self.use(store)
            self.cfg.storage = {}
            self.start()
            texts = [self.manifest_text, repr(self.cfg.sut_parameters), repr(self.cfg.object_storage.measure()),
                     repr(self.cfg.object_storage.bucket), repr(self.printed.call_args_list)]
            for text in texts:
                self.assertNotIn(ACCESS_KEY, text)
                self.assertNotIn(SECRET_KEY, text)
            for variable in s3.KEY_VARIABLES:
                self.assertNotIn(variable, self.cfg.sut_parameters)

    def test_jobs_get_the_bucket_on_request_only(self):
        for jobs in (False, True):
            with self.subTest(jobs=jobs):
                self.use('ceph', declared={'jobs': jobs})
                self.cfg.dockertemplate['template'] = {'auth': ['user', 'pw']}
                self.cfg.storage = {}
                self.start()
                path = self.cfg.manifest.create_manifest_job(
                    JobSpec(component='loading', connection='c', configuration=self.cfg.configuration,
                            experiment=self.cfg.code, client='1', parallelism=1, num_pods=1),
                    template='jobtemplate-loading-tpch-PostgreSQL.yml', env={})
                with open(path, encoding='utf-8') as f:
                    self.assertEqual('BEXHOMA_S3_SECRET_KEY' in f.read(), jobs)

    def test_check_before_the_experiment_starts(self):
        experiment = self.cfg.experiment
        experiment.args = types.SimpleNamespace(mode='run')
        experiment.multi_tenant_volume = False
        experiment.check_object_storage()
        self.assertIn('Object store is ceph', experiment.workload['info'])
        experiment.multi_tenant_volume = True
        with self.assertRaises(s3.ObjectStorageError):
            experiment.check_object_storage()
        self.cfg.dockertemplate = dict(self.cfg.dockertemplate, object_storage=False)
        experiment.check_object_storage()
        experiment.args_dict = {'request_object_store': 'ceph'}
        with self.assertRaises(s3.ObjectStorageError):
            experiment.check_object_storage()

    def test_stop_of_an_experiment(self):
        """bexhoma stop -e: buckets of the experiment go, those of persistent storage stay."""
        self.use('ceph', 'aws')
        cluster = self.cfg.experiment.cluster
        cluster.appname = 'bexhoma'
        self.cfg.experiment.args_dict = {'request_object_store': 'ceph'}
        self.persistent()
        self.start()
        kept, = self.claims
        self.cfg.storage = {}
        self.cfg.reset_sut()
        self.start()
        self.cfg.experiment.args_dict = {'request_object_store': 'aws'}
        self.start()
        self.fake.s3.objects[('my-bucket', 'bexhoma/foreign/x')] = b'1'
        self.assertEqual(cluster.object_storage.remove_of_experiment('4711'), [])
        self.assertEqual(len(self.claims), 2)
        self.assertEqual(cluster.object_storage.remove_of_experiment(str(self.cfg.code)), [])
        self.assertEqual(list(self.claims), [kept])
        self.assertEqual(list(self.fake.s3.objects), [('my-bucket', 'bexhoma/foreign/x')])

    def test_status_table(self):
        self.cfg.storage = {}
        self.start()
        buckets = experimentsmanager._buckets(self.cfg.experiment.cluster)
        row, = buckets.values()
        self.assertEqual((row['store'], row['status'], row['experiment']), ('ceph', 'Bound', self.cfg.code))

    def test_status_table_of_prefixes(self):
        self.use('ceph', 'aws')
        cluster = self.cfg.experiment.cluster
        self.cfg.experiment.args_dict = {'request_object_store': 'aws'}
        self.persistent()
        self.start()
        kept = self.cfg.object_storage.bucket
        self.cfg.storage = {}
        self.cfg.reset_sut()
        self.start()
        used = self.cfg.object_storage.bucket
        # a marker of an older version, and objects that are not bexhoma's
        old = {'name': 'old', 'pair': 'p-old', 'experiment': '1', 'created': 'then'}
        self.fake.s3.objects[('my-bucket', 'bexhoma/old/.bexhoma.json')] = json.dumps(old).encode()
        self.fake.s3.objects[('my-bucket', 'bexhoma/foreign/.bexhoma.json')] = b'{"x": 1}'
        self.fake.s3.objects[('my-bucket', 'bexhoma/other/x')] = b'1'
        volumes = [pod(name, **labels) for name, labels in self.volumes.items()]
        pods = [pod('sut-0', component='sut', s3_pair=used.pair), pod('loader', component='loading', s3_pair='p-old')]
        rows = experimentsmanager._prefixes(cluster, volumes, pods)
        self.assertEqual({name: row['status'] for name, row in rows.items()}, {
            f'aws: {kept.prefix}': 'Kept', f'aws: {used.prefix}': 'In use', 'aws: bexhoma/old': 'No volume'})
        row = rows[f'aws: {kept.prefix}']
        self.assertEqual((row['bucket'], row['experiment'], row['pair']), ('my-bucket', self.cfg.storage_label, kept.pair))
        self.assertTrue(row['configuration'])
        self.assertEqual(rows['aws: bexhoma/old']['dbms'], '')
        experimentsmanager._print_volume_table(rows, 'Prefixes')
        # a store that cannot be read does not end the status
        self.printed.reset_mock()
        self.fake.s3.fail = {'list_objects_v2': 'AccessDenied'}
        self.assertEqual(experimentsmanager._prefixes(cluster, volumes, pods), {})
        self.assertIn('object store aws are unknown', str(self.printed.call_args_list))

    def test_status_reads_static_stores_only(self):
        self.use('ceph', 'garage')
        self.assertEqual(experimentsmanager._prefixes(self.cfg.experiment.cluster, [], []), {})
        self.assertEqual(self.fake.log, [])

    def test_summary_section(self):
        self.cfg.storage = {}
        self.start()
        connection = {'name': 'x', 'configuration': 'CH-1', 'parameter': {'numExperiment': '1'},
                      'object_storage': self.cfg.object_storage.measure()}
        section, = ExperimentBase._object_storage_sections([connection, dict(connection, name='y')])
        text = repr(section)
        self.assertEqual(text.count('CH-1-1'), 1)
        self.assertIn('0 objects', text)
        self.assertEqual(ExperimentBase._object_storage_sections([{'name': 'x'}]), [])


class ExecTest(unittest.TestCase):
    """The input of the program appears in no log, whatever fails."""

    def setUp(self):
        self.cluster = bare_cluster()
        self.logged = lambda: repr(self.cluster.logger.mock_calls)

    def run_command(self):
        with mock.patch('builtins.print') as printed:
            answer = self.cluster.exec.execute_with_input_in_pod(['python', 'x.py'], SECRET_KEY + '\n', pod='p',
                                                                 container='dashboard')
        self.assertNotIn(SECRET_KEY, self.logged() + repr(printed.mock_calls))
        return answer

    def test_api(self):
        client = mock.Mock()
        client.is_open.return_value = False
        client.read_stdout.return_value = '{"ok": true}\n'
        client.read_stderr.return_value = ''
        self.cluster.v1exec = mock.Mock()
        with mock.patch('bexhoma.cluster.exec.kubernetes_stream', return_value=client) as stream:
            self.assertEqual(self.run_command(), ('{"ok": true}\n', ''))
        client.write_stdin.assert_called_once_with(SECRET_KEY + '\n')
        self.assertNotIn(SECRET_KEY, repr(stream.call_args))

    def test_kubectl_after_a_failure(self):
        self.cluster.v1exec = mock.Mock()
        done = types.SimpleNamespace(stdout=b'out', stderr=b'', returncode=0)
        with mock.patch('bexhoma.cluster.exec.kubernetes_stream', side_effect=RuntimeError(SECRET_KEY)), \
                mock.patch('bexhoma.cluster.exec.subprocess.run', return_value=done) as run:
            self.assertEqual(self.run_command(), ('out', ''))
        self.assertEqual(run.call_args.kwargs['input'], (SECRET_KEY + '\n').encode())
        self.assertNotIn(SECRET_KEY, repr(run.call_args.args))

    def test_failed_kubectl(self):
        self.cluster.v1exec = None
        with mock.patch('bexhoma.cluster.exec.subprocess.run', side_effect=OSError('no kubectl')):
            self.assertEqual(self.run_command()[0], '')


class AnswerTest(unittest.TestCase):
    """What the dashboard pod answers."""

    def setUp(self):
        cluster = types.SimpleNamespace(
            api=types.SimpleNamespace(), exec=types.SimpleNamespace(), components=types.SimpleNamespace(),
            namespace='n', appname='bexhoma')
        add_object_storage(cluster, ('aws',))
        self.cluster = cluster
        self.store = cluster.object_stores['aws']

    def run_check(self, stdout, stderr=''):
        calls = []

        def execute(command, data, **kwargs):
            calls.append(command)
            return stdout, stderr
        self.cluster.exec.execute_with_input_in_pod = execute
        try:
            return ClusterObjectStorage(self.cluster).run(
                self.store, 'check', endpoint='https://e', bucket='b', secret='my-s3'), calls
        except s3.ObjectStorageError as error:
            return str(error), calls

    def test_old_image(self):
        message, _ = self.run_check('{"ok": false, "step": "boto3", "error": "boto3 is not installed"}')
        self.assertIn('restart the dashboard', message)

    def test_noise_before_the_answer(self):
        self.assertEqual(self.run_check('warning\n{"ok": true}\n')[0], {'ok': True})

    def test_no_answer(self):
        message, _ = self.run_check('', f'Traceback {SECRET_KEY}')
        self.assertIn('no answer', message)
        self.assertNotIn(SECRET_KEY, message)

    def test_no_key_in_the_command(self):
        _, calls = self.run_check('{"ok": true}')
        self.assertEqual(calls, [['python', '-c', PROGRAM_LOADER]])

    def test_no_dashboard(self):
        self.cluster.components.get_dashboard_pod_name = lambda: ''
        self.assertIn('dashboard', self.run_check('')[0])


class FactorTest(unittest.TestCase):
    """Generated bucket names are no factor of an experiment."""

    def test_bucket_name_is_no_factor(self):
        import pandas as pd
        table = get_phase_factors(pd.DataFrame({
            'phase': ['a-1-1', 'a-2-1'], 'configuration': ['a', 'a'], 'code': ['4711', '4711'],
            'sut_parameters_BEXHOMA_S3_BUCKET': ['bexhoma-1', 'bexhoma-2'], 'sut_parameters_X': ['1', '2']}))
        self.assertEqual(list(table.columns), ['configuration', 'sut_parameters_X'])


if __name__ == '__main__':
    unittest.main()
