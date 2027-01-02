"""
Golden-master tests for the SUT manifest that ``LifecycleManager.start_sut()`` writes.

Safety net for splitting ``start_sut()`` (#1014): the split is a refactoring, so
for every shipped SUT template and every option that takes its own branch
(storage, resources, workers, node placement, ramdisk, tenants, TLS, a repeated
run), the archived manifest must keep the same content. Each case is
rendered with the stub cluster of
:class:`tests.test_naming_conformance.SutManifestPerRunTest` and compared with
``tests/snapshots/sut_manifests/<case>.yml``. What ``start_sut()`` does besides
the manifest must stay the same, too: the cluster calls (volumes found, removed
and waited for, the TLS secret, the deployment), what it prints, its return
value and what it sets on the configuration (``deployment_infos``, the reset
``resources``, startup args, image, the flags of a reused volume). That is
compared with ``tests/snapshots/sut_start/<case>.yml``.

A deliberate change is accepted by regenerating the snapshots::

    BEXHOMA_UPDATE_SNAPSHOTS=1 python -m pytest tests/test_sut_manifest_golden.py

and reviewing the diff of ``tests/snapshots/sut_manifests/`` and ``tests/snapshots/sut_start/``.

Authors: Patrick K. Erdelt
Copyright (C) 2026 Patrick K. Erdelt
SPDX-License-Identifier: AGPL-3.0-or-later
See LICENSE for details.
"""
import os
import re
from unittest import mock

import yaml

from bexhoma.__version__ import __version__
from bexhoma.experiments.base import parse_set_arg

from . import test_naming_conformance as naming
from .object_storage_fakes import add_object_storage

SNAPSHOT_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'snapshots', 'sut_manifests')
STATE_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'snapshots', 'sut_start')
K8S_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'k8s')
UPDATE = os.environ.get('BEXHOMA_UPDATE_SNAPSHOTS') == '1'

#: Templates that are not a SUT: cluster-wide components and Helm values.
NOT_A_SUT = re.compile(r'deploymenttemplate-(bexhoma-.*|.*-values)\.yml$')

TEMPLATES = sorted(
    name for name in os.listdir(K8S_DIR)
    if name.startswith('deploymenttemplate-') and name.endswith('.yml') and not NOT_A_SUT.match(name))


def _storage(cfg):
    cfg.storage = {'storageClassName': 'nvme', 'storageSize': '50Gi', 'keep': True}
    cfg.experiment.cluster.storage_classes = ['nvme']


def _resources(cfg):
    cfg.resources['requests'] = {'cpu': '8', 'memory': '16Gi', 'gpu': 0}
    cfg.resources['limits'] = {'cpu': '8', 'memory': '16Gi'}


def _cluster(cfg):
    """Storage, resources and three workers: the branches of the StatefulSets."""
    _storage(cfg)
    _resources(cfg)
    cfg.num_worker = 3


#: Options applied to every template.
TEMPLATE_CASES = {
    'default': lambda cfg: None,
    'cluster': _cluster,
}


def _placement(cfg):
    _cluster(cfg)
    cfg.set_resources(nodeSelector={'cpu': 'cpu-node', 'gpu': '', 'kubernetes.io/hostname': 'n1'},
                      nodes_worker=['a', 'b', 'c'])


def _ramdisk(cfg):
    cfg.storage = {'storageClassName': 'ramdisk', 'storageSize': '10Gi'}
    _resources(cfg)


def _tenants_container(cfg):
    _storage(cfg)
    cfg.num_tenants, cfg.tenant_per = 3, 'container'
    cfg.volume_per_tenant = True


def _tenants_schema(cfg):
    _storage(cfg)
    cfg.num_tenants, cfg.tenant_per = 3, 'schema'


def _tls(cfg):
    cfg.dockertemplate = dict(cfg.dockertemplate, tls={'secret': True})


def _args(cfg):
    """--set of a server setting and of an emptyDir volume."""
    cfg.experiment.dbms_args = [
        parse_set_arg('deployment[bexhoma-deployment-postgres].container[dbms].max_connections=500'),
        parse_set_arg('deployment[bexhoma-deployment-postgres].volume[dshm].sizeLimit=4Gi'),
    ]


#: Labels of a volume loaded by an earlier experiment.
LOADED_LABELS = {'loaded': 'True', 'schema': 'done', 'data': 'done', 'index': 'done', 'time_loading': '120',
                 'time_loading_start': '1700000000', 'time_loading_end': '1700000120', 'time_data': '100',
                 'volume_size': '50G', 'not_copied': 'x'}


def _existing_volume(cfg):
    """The volume exists and holds a finished load: reused, not loaded again."""
    _storage(cfg)
    cfg.experiment.cluster.answers = {'get_pvc': ['found'], 'get_pvc_labels': [LOADED_LABELS]}


def _remove_volume(cfg):
    """-rsr: the existing volume is removed and waited for."""
    _storage(cfg)
    cfg.experiment.args_dict = {'request_storage_remove': True}
    cfg.experiment.cluster.answers = {'get_pvc': ['found'], 'removed_after': 2}


def _remove_worker_volumes(cfg):
    """-rsr with workers: their volumes are removed and waited for."""
    _cluster(cfg)
    cfg.experiment.args_dict = {'request_storage_remove': True}
    cfg.experiment.cluster.answers = {'pvc_exists': True, 'removed_after': 1}


def _existing_worker_volumes(cfg):
    _cluster(cfg)
    cfg.experiment.cluster.answers = {'pvc_exists': True}


def _volume_per_tenant(cfg):
    """A volume per container tenant (start_sut() takes this from the experiment)."""
    _tenants_container(cfg)
    cfg.experiment.multi_tenant_volume = True


def _tenants_container_remove(cfg):
    _volume_per_tenant(cfg)
    cfg.experiment.args_dict = {'request_storage_remove': True}
    cfg.experiment.cluster.answers = {'get_pvc': ['found'], 'removed_after': 1}


def _other_storage_class(cfg):
    """The existing volume is on another storage class than requested: refused."""
    _existing_volume(cfg)
    cfg.experiment.cluster.answers['storage_class'] = 'ceph'


def _default_storage_class(cfg):
    """Storage on the cluster's default class (no class name)."""
    cfg.storage = {'storageClassName': '', 'storageSize': '50Gi', 'keep': True}


def _default_storage_class_workers(cfg):
    _default_storage_class(cfg)
    _resources(cfg)
    cfg.num_worker = 3


def _zero_resources(cfg):
    """Requests and limits of "0" are left out of the manifest."""
    _storage(cfg)
    cfg.resources['requests'] = {'cpu': '0', 'memory': '0', 'gpu': 0}
    cfg.resources['limits'] = {'cpu': '0', 'memory': '0'}
    cfg.num_worker = 3


def _no_node_selector(cfg):
    _resources(cfg)
    cfg.resources.pop('nodeSelector', None)


def _ephemeral(cfg):
    cfg.storage = {'storageClassName': None, 'storageSize': '20Gi'}
    _resources(cfg)


def _ephemeral_workers(cfg):
    _ephemeral(cfg)
    cfg.num_worker = 3


def _ramdisk_workers(cfg):
    _ramdisk(cfg)
    cfg.num_worker = 3


def _gpu_and_nodes(cfg):
    _resources(cfg)
    cfg.set_resources(nodeSelector={'cpu': '', 'gpu': 'a100', 'disk': 'ssd'})
    cfg.resources['requests']['gpu'] = 1
    cfg.nodes = {'sut': 'database'}


def _gpu_on_node(cfg):
    """-rgt with -rg 2 and -rnn."""
    _resources(cfg)
    cfg.set_resources(nodeSelector={'cpu': '', 'gpu': 'a100', 'kubernetes.io/hostname': 'n1'})
    cfg.resources['requests']['gpu'] = 2


def _gpu_without_label(cfg):
    """GPUs without the label of their node are not requested."""
    _resources(cfg)
    cfg.resources['requests']['gpu'] = 1


def _gpu_placeholder(cfg):
    """A placeholder SUT is placed, but gets no GPU."""
    _gpu_on_node(cfg)
    cfg.sut_role = 'placeholder'


def _placeholder(cfg):
    _resources(cfg)
    cfg.sut_role = 'placeholder'


def _datasource(cfg):
    cfg.use_distributed_datasource = True


def _pool(cfg):
    _storage(cfg)
    cfg.set_resources(replicas_pooling=2, nodeSelector_pool={'pool': 'yes'}, replicas_sut=2)


def _monitoring(cfg):
    cfg.monitoring_active = True
    cfg.monitor_app_active = True


def _monitoring_workers(cfg):
    _monitoring(cfg)
    _cluster(cfg)


def _initial_cluster(cfg):
    _cluster(cfg)
    cfg.dockertemplate = dict(cfg.dockertemplate, worker_port=2379, store_args=False,
                              initial_cluster={'component': 'pd', 'port': 2380, 'scheme': 'http',
                                               'env': 'BEXHOMA_INITIAL_CLUSTER'})


def _tiflash(cfg):
    """An optional component (replicas: 0 in the template) that is requested."""
    _initial_cluster(cfg)
    cfg.set_resources(replicas_pd=3, replicas_tiflash=2)


def _overrides(cfg):
    """Per-component resources, replicas and volume sizes, and data components."""
    _cluster(cfg)
    cfg.set_resources(requests_worker={'cpu': '2'}, limits_worker={'memory': '4Gi'}, storage_worker='7Gi',
                      replicas_worker=2)
    cfg.data_components = ['coordinator']


def _object_storage(cfg):
    """A DBMS that asks for a bucket: variables, references to its Secret, and the pair id on pods and volumes."""
    _cluster(cfg)
    cfg.dockertemplate = dict(cfg.dockertemplate, object_storage=True)
    cfg.experiment.args_dict = {}
    add_object_storage(cfg.experiment.cluster)


#: Options that take a branch of their own, on the PostgreSQL template (Citus for
#: the workers, MySQL for TLS: the only template with a TLS volume).
OPTION_CASES = {
    'PostgreSQL-existing-volume': ('deploymenttemplate-PostgreSQL.yml', _existing_volume),
    'PostgreSQL-remove-volume': ('deploymenttemplate-PostgreSQL.yml', _remove_volume),
    'Citus-remove-worker-volumes': ('deploymenttemplate-Citus.yml', _remove_worker_volumes),
    'Citus-existing-worker-volumes': ('deploymenttemplate-Citus.yml', _existing_worker_volumes),
    'PostgreSQL-volume-per-tenant': ('deploymenttemplate-PostgreSQL.yml', _volume_per_tenant),
    'PostgreSQL-tenants-container-remove': ('deploymenttemplate-PostgreSQL.yml', _tenants_container_remove),
    'PostgreSQL-other-storage-class': ('deploymenttemplate-PostgreSQL.yml', _other_storage_class),
    'PostgreSQL-default-storage-class': ('deploymenttemplate-PostgreSQL.yml', _default_storage_class),
    'Citus-default-storage-class': ('deploymenttemplate-Citus.yml', _default_storage_class_workers),
    'Citus-zero-resources': ('deploymenttemplate-Citus.yml', _zero_resources),
    'PostgreSQL-no-node-selector': ('deploymenttemplate-PostgreSQL.yml', _no_node_selector),
    'PostgreSQL-ephemeral': ('deploymenttemplate-PostgreSQL.yml', _ephemeral),
    'Citus-ephemeral': ('deploymenttemplate-Citus.yml', _ephemeral_workers),
    'Citus-ramdisk': ('deploymenttemplate-Citus.yml', _ramdisk_workers),
    'PostgreSQL-gpu-and-nodes': ('deploymenttemplate-PostgreSQL.yml', _gpu_and_nodes),
    'PostgreSQL-gpu-on-node': ('deploymenttemplate-PostgreSQL.yml', _gpu_on_node),
    'PostgreSQL-gpu-without-label': ('deploymenttemplate-PostgreSQL.yml', _gpu_without_label),
    'PostgreSQL-gpu-placeholder': ('deploymenttemplate-PostgreSQL.yml', _gpu_placeholder),
    'PostgreSQL-placeholder': ('deploymenttemplate-PostgreSQL.yml', _placeholder),
    'Cassandra-datasource': ('deploymenttemplate-Cassandra.yml', _datasource),
    'PGBouncer-pool': ('deploymenttemplate-PGBouncer.yml', _pool),
    'PostgreSQL-monitoring': ('deploymenttemplate-PostgreSQL.yml', _monitoring),
    'Citus-monitoring': ('deploymenttemplate-Citus.yml', _monitoring_workers),
    'TiDB-initial-cluster': ('deploymenttemplate-TiDB.yml', _initial_cluster),
    'TiDB-tiflash': ('deploymenttemplate-TiDB.yml', _tiflash),
    'Citus-overrides': ('deploymenttemplate-Citus.yml', _overrides),
    'PostgreSQL-placement': ('deploymenttemplate-PostgreSQL.yml', _placement),
    'Citus-placement': ('deploymenttemplate-Citus.yml', _placement),
    'PostgreSQL-ramdisk': ('deploymenttemplate-PostgreSQL.yml', _ramdisk),
    'PostgreSQL-tenants-container': ('deploymenttemplate-PostgreSQL.yml', _tenants_container),
    'PostgreSQL-tenants-schema': ('deploymenttemplate-PostgreSQL.yml', _tenants_schema),
    'MySQL-tls': ('deploymenttemplate-MySQL.yml', _tls),
    'PostgreSQL-args': ('deploymenttemplate-PostgreSQL.yml', _args),
    'Hardware-object-storage': ('deploymenttemplate-Hardware.yml', _object_storage),
    'Citus-object-storage': ('deploymenttemplate-Citus.yml', _object_storage),
}


class SutManifestGoldenTest(naming.SutManifestPerRunTest):
    """The manifest of every case equals its snapshot."""

    def setUp(self) -> None:
        super().setUp()
        cluster = self.cfg.experiment.cluster
        cluster.answers = {}
        self.calls = []
        #: volume -> times it is still listed after its removal
        removed = {}

        def record(name, answer):
            def call(*args, **kwargs):
                self.calls.append(f"{name} {list(args)!r} {kwargs!r}")
                return answer(*args, **kwargs)
            return call

        def gone(pvc):
            if pvc not in removed:
                return False
            removed[pvc] -= 1
            return removed[pvc] < 0

        def delete_pvc(pvc):
            removed[pvc] = cluster.answers.get('removed_after', 0)

        def get_pvc(*args, pvc='', **kwargs):
            found = cluster.answers.get('get_pvc', [])
            if not found:
                return []
            if pvc:
                return [] if gone(pvc) else [pvc]
            return [] if removed else list(found)

        def pvc_exists(pvc):
            return bool(cluster.answers.get('pvc_exists')) and not gone(pvc)

        def get_pvc_labels(*args, **kwargs):
            return [dict(labels) for labels in cluster.answers.get('get_pvc_labels', [])]

        cluster.api.get_pvc_storage_class = record('get_pvc_storage_class',
                                               lambda *a, **kw: cluster.answers.get('storage_class'))
        def apply_secret(body):
            # the certificate is new every time: name, labels and keys only
            self.calls.append(f"apply_secret {body['metadata']!r} {sorted(body.get('data') or {})!r}")
            return True

        cluster.apply_secret = apply_secret
        cluster.delete_secret = record('delete_secret', lambda name: True)
        cluster.api.get_pvc = record('get_pvc', get_pvc)
        cluster.api.get_pvc_labels = record('get_pvc_labels', get_pvc_labels)
        cluster.api.pvc_exists = record('pvc_exists', pvc_exists)
        cluster.delete_pvc = record('delete_pvc', delete_pvc)
        cluster.api.get_deployments = record('get_deployments', lambda *a, **kw: self.already_running_deployments)
        cluster.create_object_from_file = record('create_object_from_file', self.created_objects.append)
        self.cfg.wait = record('wait', lambda *a, **kw: None)
        # the id of a pair of bucket and volume is random
        pair = mock.patch('bexhoma.configurations.object_storage.new_pair_id', return_value='0123456789abcdef')
        pair.start()
        self.addCleanup(pair.stop)

    def normalize(self, text: str) -> str:
        """Replace the values of this process (result folder, code, configuration, version) by placeholders."""
        folder = self.tmp_dir.name
        for spelling in (folder.replace('\\', '/'), folder.replace('\\', '\\\\'), folder):
            text = text.replace(spelling, '<result>')
        # the code comes from the clock, the number in the configuration name from
        # the experiments built before in this process
        for value, placeholder in ((str(self.cfg.code), '<code>'),
                                   (self.cfg.configuration, '<configuration>')):
            text = text.replace(value, placeholder).replace(value.lower(), placeholder)
        return text.replace(__version__, '<version>')

    def render(self, template: str, option, run: int = 1) -> tuple:
        """Run start_sut() for one case; return the archived manifest and what else it did, normalized."""
        self.cfg.sut_template = template
        option(self.cfg)
        printed = []
        returned = []
        def record_print(*args, **kwargs):
            # without the padding of the name: its length differs between processes
            printed.append(re.sub(r'^(\S+)\s+: ', r'\1: ', ' '.join(str(x) for x in args)))
        with mock.patch('builtins.print', record_print):
            for number in range(run):
                self.cfg.num_experiment_to_apply_done = number
                if number > 0:
                    self.already_running_deployments = ['running']
                try:
                    returned.append(self.cfg.lifecycle.start_sut())
                except Exception as exc:
                    # refused (or failing) cases are part of the record, too
                    returned.append(f"raised {type(exc).__name__}: {exc}")
                    break
        names = [p for p in sorted(os.listdir(self.tmp_dir.name)) if re.match(rf'bexhoma-sut-.*-{run}\.yml$', p)]
        docs = []
        if names:
            with open(os.path.join(self.tmp_dir.name, names[0]), encoding='utf-8') as f:
                docs = list(yaml.safe_load_all(f))
        # dumped again without line wrapping: where a long string is folded
        # depends on the length of the configuration name
        text = yaml.safe_dump_all(docs, width=float('inf'), sort_keys=False, default_flow_style=False)
        cfg = self.cfg
        state = {
            'returned': returned,
            'calls': self.calls,
            'printed': printed,
            'configuration': {key: getattr(cfg, key, '<unset>') for key in (
                'deployment_infos', 'resources', 'sut_startup_args', 'worker_startup_args', 'dockerimage',
                'tls_secret', 'service', 'volume_per_tenant', 'loading_active', 'monitor_loading',
                'storage_reused', 'loading_inherited', 'volume_labels')},
            'resources_total': cfg.connection_parameter.get('resources_total'),
            'sut_parameters': {key: str(value) for key, value in cfg.sut_parameters.items()},
        }
        state_text = yaml.safe_dump(state, width=float('inf'), sort_keys=True, default_flow_style=False)
        return self.normalize(text), self.normalize(state_text)

    def check(self, case: str, rendered: tuple) -> None:
        for folder, text, what in ((SNAPSHOT_DIR, rendered[0], 'manifest'), (STATE_DIR, rendered[1], 'start')):
            path = os.path.join(folder, f'{case}.yml')
            if UPDATE:
                os.makedirs(folder, exist_ok=True)
                with open(path, 'w', encoding='utf-8', newline='\n') as f:
                    f.write(text)
                continue
            self.assertTrue(os.path.isfile(path), f'no snapshot {path}; create it with BEXHOMA_UPDATE_SNAPSHOTS=1')
            with open(path, encoding='utf-8') as f:
                self.assertEqual(f.read(), text, f'{what} of {case} changed')

    def test_components_are_the_deployed_statefulsets(self) -> None:
        """Without workers no StatefulSet is deployed, and none may be left to monitor (#832)."""
        if UPDATE:
            self.skipTest('compares the written snapshots')
        for template in TEMPLATES:
            name = re.sub(r'^deploymenttemplate-|\.yml$', '', template)
            for case in TEMPLATE_CASES:
                with self.subTest(template=name, case=case):
                    with open(os.path.join(SNAPSHOT_DIR, f'{name}-{case}.yml'), encoding='utf-8') as f:
                        deployed = {dep['metadata']['labels']['component'] for dep in yaml.safe_load_all(f)
                                    if dep['kind'] == 'StatefulSet'}
                    with open(os.path.join(STATE_DIR, f'{name}-{case}.yml'), encoding='utf-8') as f:
                        infos = yaml.safe_load(f)['configuration']['deployment_infos']
                    self.assertEqual(set(infos['statefulset']), deployed)

    def test_every_template(self) -> None:
        self.assertGreater(len(TEMPLATES), 30)
        for template in TEMPLATES:
            for case, option in TEMPLATE_CASES.items():
                # also templates without a volume (Dummy, PostgreSQLService) with storage requested:
                # they run without storage (#1027)
                with self.subTest(template=template, case=case):
                    self.setUp()
                    name = template[len('deploymenttemplate-'):-len('.yml')]
                    self.check(f'{name}-{case}', self.render(template, option))

    def test_options(self) -> None:
        for case, (template, option) in OPTION_CASES.items():
            with self.subTest(case=case):
                self.setUp()
                self.check(case, self.render(template, option))

    def test_repeated_run(self) -> None:
        """The SUT keeps running; the second run archives its own manifest."""
        self.check('PostgreSQL-run-2', self.render('deploymenttemplate-PostgreSQL.yml', _cluster, run=2))

    # the tests of the base class are not repeated here
    test_manifest_written_and_deployed_on_first_run = None
    test_second_run_archives_a_new_manifest_without_redeploying = None
    test_deployment_name_is_stable_across_runs = None
