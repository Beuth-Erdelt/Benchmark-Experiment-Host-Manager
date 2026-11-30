"""
Golden-master tests for the SUT manifest that ``LifecycleManager.start_sut()`` writes.

Safety net for splitting ``start_sut()`` (#1014): the split is a refactoring, so
for every shipped SUT template and every option that takes its own branch
(storage, resources, workers, node placement, ramdisk, tenants, TLS, a repeated
run), the archived manifest must keep the same content. Each case is
rendered with the stub cluster of
:class:`tests.test_naming_conformance.SutManifestPerRunTest` and compared with
``tests/snapshots/sut_manifests/<case>.yml``.

A deliberate change is accepted by regenerating the snapshots::

    BEXHOMA_UPDATE_SNAPSHOTS=1 python -m pytest tests/test_sut_manifest_golden.py

and reviewing the diff of ``tests/snapshots/sut_manifests/``.

Authors: Patrick K. Erdelt
Copyright (C) 2026 Patrick K. Erdelt
SPDX-License-Identifier: AGPL-3.0-or-later
See LICENSE for details.
"""
import os
import re

import yaml

from bexhoma.__version__ import __version__
from bexhoma.experiments.base import parse_set_arg

from . import test_naming_conformance as naming

SNAPSHOT_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'snapshots', 'sut_manifests')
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


#: Templates without a PVC. With storage requested, start_sut() fails on them
#: (IndexError in get_labels_from_loaded_pvc()); they are used without storage.
NO_PVC = {'deploymenttemplate-Dummy.yml', 'deploymenttemplate-PostgreSQLService.yml'}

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


#: Options that take a branch of their own, on the PostgreSQL template (Citus for
#: the workers, MySQL for TLS: the only template with a TLS volume).
OPTION_CASES = {
    'PostgreSQL-placement': ('deploymenttemplate-PostgreSQL.yml', _placement),
    'Citus-placement': ('deploymenttemplate-Citus.yml', _placement),
    'PostgreSQL-ramdisk': ('deploymenttemplate-PostgreSQL.yml', _ramdisk),
    'PostgreSQL-tenants-container': ('deploymenttemplate-PostgreSQL.yml', _tenants_container),
    'PostgreSQL-tenants-schema': ('deploymenttemplate-PostgreSQL.yml', _tenants_schema),
    'MySQL-tls': ('deploymenttemplate-MySQL.yml', _tls),
    'PostgreSQL-args': ('deploymenttemplate-PostgreSQL.yml', _args),
}


class SutManifestGoldenTest(naming.SutManifestPerRunTest):
    """The manifest of every case equals its snapshot."""

    def setUp(self) -> None:
        super().setUp()
        cluster = self.cfg.experiment.cluster
        cluster.get_pvc_storage_class = lambda *a, **kw: None
        cluster.apply_secret = lambda body: True
        cluster.delete_secret = lambda name: True
        self.cfg.wait = lambda *a, **kw: None

    def render(self, template: str, option, run: int = 1) -> str:
        """Run start_sut() for one case and return the archived manifest, normalized."""
        self.cfg.sut_template = template
        option(self.cfg)
        for number in range(run):
            self.cfg.num_experiment_to_apply_done = number
            if number > 0:
                self.already_running_deployments = ['running']
            self.cfg.lifecycle.start_sut()
        name = next(p for p in sorted(os.listdir(self.tmp_dir.name))
                    if re.match(rf'bexhoma-sut-.*-{run}\.yml$', p))
        with open(os.path.join(self.tmp_dir.name, name), encoding='utf-8') as f:
            docs = list(yaml.safe_load_all(f))
        # dumped again without line wrapping: where a long string is folded
        # depends on the length of the configuration name
        text = yaml.safe_dump_all(docs, width=float('inf'), sort_keys=False, default_flow_style=False)
        text = text.replace(self.tmp_dir.name.replace('\\', '/'), '<result>').replace(self.tmp_dir.name, '<result>')
        # the code comes from the clock, the number in the configuration name from
        # the experiments built before in this process
        for value, placeholder in ((str(self.cfg.code), '<code>'),
                                   (self.cfg.configuration, '<configuration>')):
            text = text.replace(value, placeholder).replace(value.lower(), placeholder)
        return text.replace(__version__, '<version>')

    def check(self, case: str, text: str) -> None:
        path = os.path.join(SNAPSHOT_DIR, f'{case}.yml')
        if UPDATE:
            os.makedirs(SNAPSHOT_DIR, exist_ok=True)
            with open(path, 'w', encoding='utf-8', newline='\n') as f:
                f.write(text)
            return
        self.assertTrue(os.path.isfile(path), f'no snapshot {path}; create it with BEXHOMA_UPDATE_SNAPSHOTS=1')
        with open(path, encoding='utf-8') as f:
            self.assertEqual(f.read(), text, f'manifest of {case} changed')

    def test_every_template(self) -> None:
        self.assertGreater(len(TEMPLATES), 30)
        for template in TEMPLATES:
            for case, option in TEMPLATE_CASES.items():
                if case == 'cluster' and template in NO_PVC:
                    continue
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
