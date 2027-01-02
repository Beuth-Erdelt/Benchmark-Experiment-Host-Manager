"""
Golden-master tests for the jobs a configuration submits and the scripts its loader threads run.

Safety net for the parameter objects of #1015 (``LoadTask`` for
:func:`~bexhoma.configurations.loading.load_data_asynch`, ``JobSpec`` for
``BenchmarkRunner.run_pod()`` and ``ManifestBuilder.create_manifest_job()``):
the change is a refactoring, so for every case

- ``LoadingCoordinator.start_pod()`` must write the same loading job manifests
  and make the same cluster calls (pod counters, queues),
- ``BenchmarkRunner.run_pod()`` must write the same benchmarker job manifest and
  connection file and make the same cluster calls,
- ``LoadingCoordinator.load_data()`` must make its loader threads issue the same
  kubectl commands (scripts run in the SUT pod, labels of pod and volume).

Each case is compared with ``tests/snapshots/jobs/<case>.yml``. A deliberate
change is accepted by regenerating the snapshots::

    BEXHOMA_UPDATE_SNAPSHOTS=1 python -m pytest tests/test_job_manifest_golden.py

and reviewing the diff of ``tests/snapshots/jobs/``.

Authors: Patrick K. Erdelt
Copyright (C) 2026 Patrick K. Erdelt
SPDX-License-Identifier: AGPL-3.0-or-later
See LICENSE for details.
"""
import calendar
import contextlib
import copy
import difflib
import json
import os
import re
import types
from datetime import datetime
from unittest import mock

import yaml

from bexhoma.__version__ import __version__
from bexhoma.cluster.process import KubectlResult
from bexhoma.configurations import benchmarking, loading, manifest
from bexhoma.configurations.manifest import JobSpec
from bexhoma.literal_files import write_config_file
from bexhoma.system_descriptors import load_dockers

from . import test_naming_conformance as naming
from .stubs import _MAIN_CONFIG

SNAPSHOT_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'snapshots', 'jobs')
UPDATE = os.environ.get('BEXHOMA_UPDATE_SNAPSHOTS') == '1'

#: The clock of all cases.
NOW = (2026, 12, 1, 12, 0, 0, 1)


class FixedDatetime(datetime):
    """``datetime`` that always reads 2026-12-01 12:00:00 and converts naive values as UTC."""

    @classmethod
    def now(cls, tz=None):
        moment = cls(*NOW)
        return moment.replace(tzinfo=tz) if tz is not None else moment

    def timestamp(self):
        return calendar.timegm(self.timetuple())


def _tenants(per):
    def option(cfg):
        cfg.num_tenants, cfg.tenant_per = 2, per
    return option


def _workers(cfg):
    cfg.num_worker = 3


def _nodes_and_patches(cfg):
    cfg.nodes = {'loading': 'loader-node', 'benchmarking': 'benchmarker-node'}
    patch = "spec:\n  template:\n    spec:\n      priorityClassName: high\n"
    cfg.loading_patch = patch
    cfg.benchmarking_patch = patch


def _two_loaders(cfg):
    cfg.experiment_dict['loader'] = [
        {'parallelism': 2, 'num_pods': 4, 'parameters': {'SF': '3', 'BEXHOMA_ROWS': '10'},
         'pod_parameters': [{'BEXHOMA_CHUNK': '1'}, {'BEXHOMA_CHUNK': '2'}]},
        {'parallelism': 1, 'parameters': {'SF': '1'}, 'template': 'jobtemplate-loading-tpch-PostgreSQL.yml'},
    ]


def _two_benchmarks(cfg):
    cfg.experiment_dict['benchmarker'] = [[
        {'parallelism': 1, 'parameters': {'A': '1'}},
        {'parallelism': 2, 'parameters': {'SF': '7', 'B': '2'}, 'pod_parameters': [{'P': '1'}, {'P': '2'}],
         'template': 'jobtemplate-benchmarking-dbmsbenchmarker.yml'},
    ]]


def _parameters(cfg):
    cfg.loading_parameters = {'SF': '1', 'L': 'loading'}
    cfg.benchmarking_parameters = {'SF': '2', 'B': 'benchmarking'}


def _storage(cfg):
    cfg.storage = {'storageClassName': 'nvme', 'storageSize': '50Gi', 'keep': True}


#: Loading jobs: start_pod() with the configuration changed by the option.
LOADING_CASES = {
    'loading-default': lambda cfg: None,
    'loading-two-loaders': _two_loaders,
    'loading-parameters': _parameters,
    'loading-tenants-container': _tenants('container'),
    'loading-workers': _workers,
    'loading-nodes-and-patches': _nodes_and_patches,
}

#: Benchmarker jobs: run_pod() calls (keyword arguments) after the option.
BENCHMARKING_CASES = {
    'benchmarking-default': (lambda cfg: None, [dict(client='1', parallelism=1)]),
    'benchmarking-two-entries': (_two_benchmarks, [
        dict(client='1', parallelism=1, benchmark_run='1'),
        dict(client='1', parallelism=2, benchmark_run='2',
             template_override='jobtemplate-benchmarking-dbmsbenchmarker.yml',
             reset_seconds=3.5, reset_failed=['reset.sql']),
    ]),
    'benchmarking-second-client': (_parameters, [dict(client='2', parallelism=4, alias='DBMS A', dialect='PostgreSQL')]),
    'benchmarking-only-prepare': (lambda cfg: None, [dict(client='1', parallelism=1, only_prepare=True)]),
    'benchmarking-tenants-schema': (_tenants('schema'), [dict(client='1', parallelism=1)]),
    'benchmarking-tenants-database': (_tenants('database'), [dict(client='1', parallelism=1)]),
    'benchmarking-tenants-container': (_tenants('container'), [dict(client='1', parallelism=2)]),
    'benchmarking-workers': (_workers, [dict(client='1', parallelism=1)]),
    'benchmarking-nodes-and-patches': (_nodes_and_patches, [dict(client='1', parallelism=1)]),
}

#: Loader threads: load_data(scripts, ...) after the option. missing.sql is not
#: in the folder; the .sh script runs with sh -e.
SCRIPTS = ['initschema-tpch.sql', 'restoredurability-unsafe.sh', 'missing.sql']
LOADER_CASES = {
    'scripts-default': (lambda cfg: None, dict()),
    'scripts-storage-index': (_storage, dict(time_offset=151, time_start_int=1796000000, script_type='index')),
    'scripts-tenants-schema': (_tenants('schema'), dict()),
    'scripts-tenants-database': (_tenants('database'), dict()),
    'scripts-tenants-database-index': (_tenants('database'), dict(script_type='index')),
    'scripts-tenants-container': (_tenants('container'), dict()),
}


class SynchronousThread:
    """``threading.Thread`` that runs its target on start(), so the order of the commands is fixed."""

    def __init__(self, target, kwargs=None, args=()):
        self.target, self.args, self.kwargs = target, args, kwargs or {}

    def start(self):
        self.target(*self.args, **self.kwargs)


class JobGoldenTest(naming.SutManifestPerRunTest):
    """The jobs and loader commands of every case equal their snapshot."""

    def setUp(self) -> None:
        super().setUp()
        self.calls = []
        self.printed = []
        cluster = self.cfg.experiment.cluster

        def record(name, answer=None):
            def call(*args, **kwargs):
                self.calls.append(f"{name} {list(args)!r} {dict(sorted(kwargs.items()))!r}")
                return answer(*args, **kwargs) if answer else None
            return call

        def get_pods(*args, component='', **kwargs):
            return ['sut-pod'] if component == 'sut' else []

        cluster.api.get_pods = get_pods
        cluster.queue = types.SimpleNamespace(
            set_pod_counter=record('queue.set_pod_counter'),
            fill_messagequeue=record('queue.fill_messagequeue'),
            set_messagequeue_values=record('queue.set_messagequeue_values'))
        cluster.create_object_from_file = record('create_object_from_file', self.created_objects.append)
        # the whole entry of the DBMS (the stub cluster keeps only its descriptors)
        self.cfg.dockertemplate = copy.deepcopy(load_dockers(_MAIN_CONFIG)['PostgreSQL'])
        cluster.context = 'ctx'
        cluster.config = {'benchmarker': {'resultfolder': self.tmp_dir.name}}

        def record_print(*args, **kwargs):
            line = ' '.join(str(x) for x in args)
            # without the padding of the name: its length differs between processes
            line = re.sub(r'^(\S+)\s+: ', r'\1: ', line)
            # the duration of the submission and the call statistics vary
            line = re.sub(r'submitted benchmarker job in .*$', 'submitted benchmarker job', line)
            self.printed.append(line)

        for patcher in (mock.patch('builtins.print', record_print),
                        mock.patch.object(manifest, 'datetime', FixedDatetime),
                        mock.patch.object(benchmarking, 'datetime', FixedDatetime),
                        mock.patch.object(loading, 'datetime', FixedDatetime)):
            patcher.start()
            self.addCleanup(patcher.stop)

    def normalize(self, text: str) -> str:
        """Replace the values of this process (result folder, code, configuration, version) by placeholders."""
        folder = self.tmp_dir.name
        for spelling in (folder.replace('\\', '/'), folder.replace('\\', '\\\\'), folder):
            text = text.replace(spelling, '<result>')
        # driver files keep their names: the configuration may be postgresql-42 of postgresql-42.5.0.jar
        jars = re.findall(r'[\w.-]+\.jar', text)
        for index, jar in enumerate(jars):
            text = text.replace(jar, f'<jar-{index}>', 1)
        # not followed by a digit: postgresql-4 is also the start of postgresql-4x
        for value, placeholder in ((str(self.cfg.code), '<code>'),
                                   (self.cfg.configuration, '<configuration>')):
            text = re.sub(rf'(?:{re.escape(value)}|{re.escape(value.lower())})(?!\d)', placeholder, text)
        for index, jar in enumerate(jars):
            text = text.replace(f'<jar-{index}>', jar, 1)
        # os.path.join's separator after the result folder
        text = text.replace('<result>\\\\', '<result>/').replace('<result>\\', '<result>/')
        return text.replace(__version__, '<version>')

    def manifests(self) -> dict:
        """The job manifests in the result folder, by file name, without line wrapping."""
        found = {}
        for name in sorted(os.listdir(self.tmp_dir.name)):
            if re.match(r'bexhoma-(loading|benchmarker)-.*\.yml$', name):
                with open(os.path.join(self.tmp_dir.name, name), encoding='utf-8') as f:
                    found[name] = list(yaml.safe_load_all(f))
        return found

    def check(self, case: str, record: dict) -> None:
        text = self.normalize(yaml.safe_dump(record, width=float('inf'), sort_keys=False, default_flow_style=False))
        path = os.path.join(SNAPSHOT_DIR, f'{case}.yml')
        if UPDATE:
            os.makedirs(SNAPSHOT_DIR, exist_ok=True)
            with open(path, 'w', encoding='utf-8', newline='\n') as f:
                f.write(text)
            return
        self.assertTrue(os.path.isfile(path), f'no snapshot {path}; create it with BEXHOMA_UPDATE_SNAPSHOTS=1')
        with open(path, encoding='utf-8') as f:
            expected = f.read()
        if text != expected:
            diff = ''.join(difflib.unified_diff(expected.splitlines(True), text.splitlines(True), 'snapshot', 'now'))
            self.fail(f'{case} differs from its snapshot:\n{diff}')

    def test_loading_jobs(self) -> None:
        for case, option in LOADING_CASES.items():
            with self.subTest(case=case):
                self.setUp()
                option(self.cfg)
                self.cfg.loader.wait_for_schema = lambda **kwargs: True
                self.cfg.loader.start_pod(parallelism=3, num_pods=5)
                self.check(case, {'calls': self.calls, 'printed': self.printed, 'manifests': self.manifests()})

    def run_benchmarks(self, runs: list) -> dict:
        """run_pod() for each set of arguments; return what was written and called."""
        cfg = self.cfg
        folder = os.path.join(self.tmp_dir.name, str(cfg.code))
        os.makedirs(folder, exist_ok=True)
        connections = {}

        def make_benchmarker(result_path, **kwargs):
            self.calls.append(f"Benchmarker {dict(sorted(kwargs.items()))!r}")
            workload = {}

            def prepare():
                write_config_file(os.path.join(folder, 'connections.config'), list(connections.values()))
                write_config_file(os.path.join(folder, 'queries.config'), {'queries': [{}, {}], **workload})
            return types.SimpleNamespace(
                code=cfg.code, path=folder, connections=connections, queries={1: {}, 2: {}}, workload=workload,
                load_config=lambda **kw: None, add_connection=lambda c: connections.update({c['name']: c}),
                prepare=prepare)

        def connection_config(connection, alias, dialect, **kwargs):
            return {'name': connection, 'alias': alias, 'dialect': dialect, 'hostsystem': {},
                    'info': kwargs}
        cfg.metrics = types.SimpleNamespace(get_connection_config=connection_config)
        cfg.host = mock.Mock()
        cfg.experiment.results.result_files_lock = contextlib.nullcontext
        with mock.patch.object(benchmarking, 'Benchmarker', make_benchmarker):
            for index, kwargs in enumerate(runs, start=1):
                connection = f"{cfg.configuration}-1-{kwargs['client']}-{kwargs.get('benchmark_run', index)}".lower()
                job = {key: kwargs.pop(key) for key in ('client', 'parallelism', 'benchmark_run', 'template_override')
                       if key in kwargs}
                cfg.runner.run_pod(JobSpec(connection=connection, configuration=cfg.configuration, **job), **kwargs)
        files = {}
        for name in sorted(os.listdir(folder)):
            with open(os.path.join(folder, name), encoding='utf-8') as f:
                files[name] = f.read()
        return {'calls': self.calls, 'printed': self.printed, 'manifests': self.manifests(), 'files': files,
                'client': cfg.client, 'current_benchmark_connection': cfg.current_benchmark_connection,
                'connection_parameter': json.loads(json.dumps(cfg.connection_parameter, default=str))}

    def test_benchmarking_jobs(self) -> None:
        for case, (option, runs) in BENCHMARKING_CASES.items():
            with self.subTest(case=case):
                self.setUp()
                option(self.cfg)
                self.check(case, self.run_benchmarks(runs))

    def run_scripts(self, kwargs: dict) -> dict:
        """load_data() with synchronous threads and a simulated SUT pod; return the kubectl commands."""
        cfg = self.cfg
        commands = []
        pod_labels = {}

        def run_kubectl(command, context):
            commands.append(f"kubectl {command}")
            if command.startswith('label pods'):
                pod_labels.update(part.split('=', 1) for part in command.split()[4:])
            if command.startswith('get pod'):
                return KubectlResult(True, json.dumps(pod_labels), '', 0)
            return KubectlResult(True, '', '', 0)

        def popen(command, **_):
            commands.append(command)
            proc = mock.Mock()
            proc.communicate.return_value = (b'', b'')
            proc.returncode = 0
            return proc

        cfg.loader.prepare_init_dbms = lambda scripts: self.calls.append(f"prepare_init_dbms {scripts!r}")
        cfg.experiment.cluster.namespace = 'bexhoma'
        with mock.patch.object(loading, 'run_kubectl', run_kubectl), \
                mock.patch.object(loading.subprocess, 'Popen', side_effect=popen), \
                mock.patch.object(loading.threading, 'Thread', SynchronousThread), \
                mock.patch.object(loading.time, 'sleep'), \
                mock.patch.object(loading, 'default_timer', lambda: 100.0):
            cfg.loader.load_data(list(SCRIPTS), **kwargs)
        return {'calls': self.calls, 'printed': self.printed, 'commands': commands,
                'thread_failures': cfg.loader.thread_failures,
                'loading': {key: getattr(cfg, key, '<unset>') for key in (
                    'loading_started', 'loading_skipped', 'loading_expected', 'pod_sut')}}

    def test_loader_threads(self) -> None:
        for case, (option, kwargs) in LOADER_CASES.items():
            with self.subTest(case=case):
                self.setUp()
                option(self.cfg)
                self.check(case, self.run_scripts(kwargs))


def _monitor(kind):
    """Application monitoring of the DBMS by ``kind``: discovery, blackbox, headless or the plain exporter."""
    entries = {
        'discovery': {'discovery': True, 'discovery_config': "\n  - job_name: 'monitor-app-{master}'\n"
                                                               "    scrape_interval: {prometheus_interval}\n"
                                                               "    namespace: {namespace}"},
        'discovery-pods': {'discovery': True, 'discovery_config': "\n  - job_name: 'own-pods'\n"
                                                                    "    kubernetes_sd_configs:\n      - role: pod\n"
                                                                    "    relabel_configs:\n"
                                                                    "      - source_labels: [__meta_kubernetes_pod_label_app]\n"
                                                                    "        regex: bexhoma\n"
                                                                    "        action: keep"
                                                                    "\n  - job_name: 'helm-pods'\n"
                                                                    "    kubernetes_sd_configs:\n      - role: pod\n"
                                                                    "    relabel_configs:\n"
                                                                    "      - source_labels: [__meta_kubernetes_pod_label_app]\n"
                                                                    "        regex: helm-chart\n"
                                                                    "        action: keep"},
        'blackbox': {'blackbox': True, 'blackbox_target': 'postgres@localhost:5432/{database}?sslmode=disable',
                     'blackbox_database': 'postgres'},
        'headless': {'headless': True},
        'plain': {},
    }

    def option(cfg):
        cfg.monitor_app_active = True
        cfg.dockertemplate['monitor'] = {'sut': entries[kind]}
        if kind == 'headless':
            cfg.get_worker_endpoints = lambda: ['worker-0.svc', 'worker-1.svc']
    return option


def _monitor_component(cfg):
    _monitor('plain')(cfg)
    cfg.dockertemplate['monitor']['component'] = 'pool'


def _cluster_prometheus(cfg):
    cfg.experiment.cluster.components.monitor_cluster_exists = True
    _monitor('plain')(cfg)


def _monitoring_node(cfg):
    cfg.nodes = {'monitoring': 'aux'}
    cfg.experiment.cluster.monitor_cluster_active = True


#: Monitoring deployments: start_monitoring() after the option (#1047).
MONITORING_CASES = {
    'monitoring-cadvisor-only': lambda cfg: None,
    'monitoring-app-discovery': _monitor('discovery'),
    'monitoring-app-discovery-pods': _monitor('discovery-pods'),
    'monitoring-app-blackbox': _monitor('blackbox'),
    'monitoring-app-headless': _monitor('headless'),
    'monitoring-app-plain': _monitor('plain'),
    'monitoring-app-component': _monitor_component,
    'monitoring-cluster-prometheus': _cluster_prometheus,
    'monitoring-node': _monitoring_node,
}


class MonitoringGoldenTest(JobGoldenTest):
    """The Prometheus deployment of every monitoring case equals its snapshot."""

    test_loading_jobs = test_benchmarking_jobs = test_loader_threads = None

    def test_monitoring_deployments(self) -> None:
        for case, option in MONITORING_CASES.items():
            with self.subTest(case=case):
                self.setUp()
                cfg = self.cfg
                cfg.experiment.monitoring_active = True
                cfg.monitor_app_active = False
                cfg.experiment.cluster.api.get_service_endpoints = (
                    lambda service_name: ['10.0.0.1', '10.0.0.2'])
                option(cfg)
                cfg.lifecycle.start_monitoring()
                deployments = {}
                for name in sorted(os.listdir(self.tmp_dir.name)):
                    if re.match(r'bexhoma-monitoring-.*\.yml$', name):
                        with open(os.path.join(self.tmp_dir.name, name), encoding='utf-8') as f:
                            deployments[name] = list(yaml.safe_load_all(f))
                self.check(case, {'calls': self.calls, 'printed': self.printed, 'deployments': deployments})


def _k8s_credentials() -> dict:
    """The ``credentials.k8s`` section of the repository's cluster config (monitoring queries)."""
    import ast
    with open(_MAIN_CONFIG, encoding='utf-8') as f:
        return ast.literal_eval(f.read())['credentials']['k8s']


def _distributed(cfg):
    cfg.deployment_infos = {
        'deployment': {'sut': {'containers': ['dbms']}, 'pool': {'containers': ['pgbouncer']}},
        'statefulset': {'worker': {'containers': ['dbms'], 'args': ['-c', 'x=1']}},
    }
    cfg.sut_startup_args = ['-c', 'shared_buffers=1GB']
    cfg.sut_pods = ['sut-pod-0', 'sut-pod-1']


def _with_monitoring(option=None, app=False):
    def apply(cfg):
        cfg.experiment.monitoring_active = True
        cfg.monitor_app_active = app
        if option:
            option(cfg)
    return apply


def _resources(cfg):
    cfg.resources = {'requests': {'cpu': '2', 'memory': '4Gi'}, 'limits': {'cpu': '4', 'memory': '8Gi'}}


def _tenant_monitoring(per):
    def apply(cfg):
        _tenants(per)(cfg)
        cfg.eval_parameters = {'TENANT': '1'}
        _with_monitoring()(cfg)
    return apply


#: Connection configs: get_connection_config() after the option (#1047), with
#: (alias, dialect, job_pods).
CONNECTION_CASES = {
    'connection-default': (lambda cfg: None, ('', '', None)),
    'connection-alias-dialect': (_resources, ('DBMS A', 'PostgreSQL', None)),
    'connection-distributed': (_distributed, ('', '', None)),
    'connection-monitoring': (_with_monitoring(), ('', '', {'metrics_benchmarker': 'bexhoma-benchmarker-.*'})),
    'connection-monitoring-app': (_with_monitoring(app=True), ('', '', None)),
    'connection-monitoring-distributed': (_with_monitoring(_distributed, app=True), ('', '', None)),
    'connection-tenants-schema': (_tenant_monitoring('schema'), ('', '', None)),
    'connection-tenants-database': (_tenant_monitoring('database'), ('', '', None)),
}


class ConnectionConfigGoldenTest(JobGoldenTest):
    """The DBMS-Benchmarker connection of every case equals its snapshot."""

    test_loading_jobs = test_benchmarking_jobs = test_loader_threads = None

    def test_connection_configs(self) -> None:
        for case, (option, (alias, dialect, job_pods)) in CONNECTION_CASES.items():
            with self.subTest(case=case):
                self.setUp()
                cfg = self.cfg
                cluster = cfg.experiment.cluster
                cluster.config = {'credentials': {'k8s': _k8s_credentials()}}
                cfg.experiment.monitoring_active = False
                cfg.monitor_app_active = False
                cfg.deployment_infos = {'deployment': {'sut': {'containers': ['dbms']}}, 'statefulset': {}}
                cfg.sut_pods = ['sut-pod']
                cfg.time_loading, cfg.time_generating, cfg.time_ingesting = 10, 2, 8
                cfg.time_schema, cfg.time_index, cfg.times_scripts = 1, 3, {'initschema': 1}
                option(cfg)
                cluster.api.get_pods = lambda *a, component='', **kw: list(cfg.sut_pods) if component == 'sut' else []
                cfg.get_worker_pods = lambda component='worker', **kw: [f"{component}-pod-0", f"{component}-pod-1"]

                def get_host_all(component='sut', kind='deployment'):
                    return {'node': f"node-of-{cfg.pod_sut}", 'GPUIDs': [], 'component': component, 'kind': kind}
                cfg.host = types.SimpleNamespace(get_host_all=get_host_all)
                cfg.resolve_storage_monitoring = lambda: {'placeholders': {}, 'reason': 'stub'}
                c = cfg.metrics.get_connection_config(
                    'connection-1', alias, dialect, serverip='sut-service', monitoring_host='monitoring-service',
                    job_pods=job_pods)
                record = json.loads(json.dumps({'calls': self.calls, 'printed': self.printed, 'connection': c,
                                                'pod_sut': cfg.pod_sut}, default=str))
                self.check(case, record)
