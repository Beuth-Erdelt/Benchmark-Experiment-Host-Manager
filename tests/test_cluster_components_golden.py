"""
Golden-master test for the components of the cluster object.

Safety net for moving the handling of the cluster components out of
:class:`bexhoma.clusters.Kubernetes` into a component of its own (#1015):
dashboard, message queue, cluster monitoring, data and result directories,
port forwards and stopping the parts of an experiment. For a fixed sequence of
calls and answers of the cluster object (pods, their status, PVCs, deployments,
services, jobs), the calls made, the manifests created, the waits, the return
values and the prints must stay the same. Compared with
``tests/snapshots/cluster_components.yml``.

The test reaches the components as ``cluster.components`` when there is such a
component, and as the cluster object otherwise, so it runs unchanged before and
after the move. The methods of the cluster object that the components use are
replaced by recorders on the instance.

A deliberate change is accepted by regenerating the snapshot::

    BEXHOMA_UPDATE_SNAPSHOTS=1 python -m pytest tests/test_cluster_components_golden.py

Authors: Patrick K. Erdelt
Copyright (C) 2026 Patrick K. Erdelt
SPDX-License-Identifier: AGPL-3.0-or-later
See LICENSE for details.
"""
import contextlib
import datetime
import io
import os
import types
import unittest
from unittest import mock

import yaml

from bexhoma.clusters import Kubernetes

SNAPSHOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'snapshots', 'cluster_components.yml')
UPDATE = os.environ.get('BEXHOMA_UPDATE_SNAPSHOTS') == '1'

#: Methods of the cluster object the components call, with their default answer.
CLUSTER_CALLS = {
    'delete_deployment': None, 'delete_service': None, 'delete_stateful_set': None, 'delete_pod': None,
    'create_object_from_file': None, 'wait': None, 'delete_pod_disruption_budgets': None,
}
#: Reads of the cluster (``cluster.api``) the components call, with their default answer.
API_CALLS = {
    'get_pods': [], 'get_pod_status': '', 'get_pvc': [], 'get_deployments': [], 'get_services': [],
    'get_stateful_sets': [], 'get_service_endpoints': [],
    'list_deployments_full': [], 'list_stateful_sets_full': [], 'list_services_full': [], 'list_jobs_full': [],
}
#: Methods of the cluster's kubectl (``cluster.exec``) the components call, with their default answer.
EXEC_CALLS = {'execute_command_in_pod': ('', '', ''), '_port_forward': True}
JOBS_CALLS = {'get_jobs': [], 'get_job_status': False, 'delete_job': None, 'get_job_pods': []}
#: Replaced on the component itself: binding a local port depends on the host.
#: Why a pod waits is read in test_component_waits.py.
COMPONENT_CALLS = {'find_free_local_port': 9091, '_pod_waiting_reason': ''}

MONITORING = {'credentials': {'k8s': {'monitor': {
    'service_monitoring': 'http://bexhoma-service-{service}-{namespace}.{namespace}.svc.cluster.local:9090/api/v1/'}}}}


class FixedDatetime(datetime.datetime):
    """``datetime`` with a fixed ``now()``."""

    @classmethod
    def now(cls, tz=None):
        return cls(2026, 12, 2, 10, 0, 0, tzinfo=tz)

    def __add__(self, other):
        result = super().__add__(other)
        return FixedDatetime.combine(result.date(), result.time(), result.tzinfo)

    def __sub__(self, other):
        result = super().__sub__(other)
        if isinstance(result, datetime.timedelta):
            return result
        return FixedDatetime.combine(result.date(), result.time(), result.tzinfo)

    def replace(self, *args, **kwargs):
        result = super().replace(*args, **kwargs)
        return FixedDatetime.combine(result.date(), result.time(), result.tzinfo)

    def timestamp(self):
        """A naive time counts as UTC, so the snapshot does not depend on the time zone of the host."""
        moment = self if self.tzinfo else super().replace(tzinfo=datetime.timezone.utc)
        return datetime.datetime.timestamp(moment)


class Recorder:
    """Records the calls and answers from a script per method name (an exception is raised)."""

    def __init__(self) -> None:
        self.log = []
        self.answers = {}

    def method(self, prefix, name, default):
        def call(*args, **kwargs):
            self.log.append([prefix + name, list(args), kwargs])
            queue = self.answers.get(name)
            answer = queue.pop(0) if queue else default
            if isinstance(answer, Exception):
                raise answer
            return answer
        return call


class ClusterComponentsGoldenTest(unittest.TestCase):

    def setUp(self) -> None:
        self.recorder = recorder = Recorder()
        cluster = Kubernetes.__new__(Kubernetes)
        cluster.logger = mock.Mock()
        cluster.appname = 'bexhoma'
        cluster.namespace = 'perdelt'
        cluster.yamlfolder = 'k8s/'
        cluster.context = 'ctx'
        cluster.port = 9091
        cluster.config = MONITORING
        cluster.monitor_cluster_exists = False
        for name, default in CLUSTER_CALLS.items():
            setattr(cluster, name, recorder.method('', name, default))
        cluster.jobs = types.SimpleNamespace(**{
            name: recorder.method('jobs.', name, default) for name, default in JOBS_CALLS.items()})
        cluster.exec = types.SimpleNamespace(**{
            name: recorder.method('exec.', name, default) for name, default in EXEC_CALLS.items()})
        cluster.api = types.SimpleNamespace(**{
            name: recorder.method('api.', name, default) for name, default in API_CALLS.items()})
        if hasattr(Kubernetes, 'start_dashboard'):
            component = cluster
        else:
            from bexhoma.cluster.components import ClusterComponents
            cluster.components = ClusterComponents(cluster)
            component = cluster.components
        for name, default in COMPONENT_CALLS.items():
            setattr(component, name, recorder.method('', name, default))
        self.cluster = cluster
        self.components = component

    def step(self, name, call, answers=None, monitor=False):
        self.recorder.answers = {key: list(value) for key, value in (answers or {}).items()}
        self.recorder.log.clear()
        printed = io.StringIO()
        globals_ = type(self.components).is_monitoring_healthy.__globals__
        with contextlib.redirect_stdout(printed), mock.patch.dict(globals_, {'datetime': FixedDatetime}):
            try:
                result = call()
            except Exception as exc:
                result = f"raised {type(exc).__name__}: {exc}"
        recorded = {'step': name, 'result': result, 'printed': printed.getvalue().splitlines(),
                    'calls': list(self.recorder.log)}
        if monitor:
            recorded['monitor_cluster_exists'] = self.components.monitor_cluster_exists
        return recorded

    def test_sequence(self) -> None:
        c = self.components
        no_config = {'credentials': {'k8s': {'monitor': {}}}}
        steps = [
            # dashboard
            self.step('get_dashboard_name', lambda: c.get_dashboard_name()),
            self.step('get_dashboard_name given', lambda: c.get_dashboard_name('app', 'board')),
            self.step('get_dashboard_pod_name', lambda: c.get_dashboard_pod_name(), {'get_pods': [['dash-1', 'dash-2']]}),
            self.step('get_dashboard_pod_name none', lambda: c.get_dashboard_pod_name(component='other')),
            self.step('is_dashboard_running', lambda: c.is_dashboard_running(),
                      {'get_pods': [['dash-1']], 'get_pod_status': ['Running']}),
            self.step('is_dashboard_running pending', lambda: c.is_dashboard_running(),
                      {'get_pods': [['dash-1']], 'get_pod_status': ['Pending']}),
            self.step('is_dashboard_running none', lambda: c.is_dashboard_running()),
            self.step('start_dashboard running', lambda: c.start_dashboard(), {'get_pods': [['dash-1']]}),
            self.step('start_dashboard starting', lambda: c.start_dashboard(),
                      {'get_pods': [[], [], ['dash-1'], ['dash-1']], 'get_pod_status': ['Pending', 'Running']}),
            self.step('restart_dashboard', lambda: c.restart_dashboard(), {'get_pods': [['dash-1']]}),
            self.step('restart_dashboard none', lambda: c.restart_dashboard(app='app', component='board')),
            self.step('stop_dashboard not running', lambda: c.stop_dashboard()),
            self.step('stop_dashboard', lambda: c.stop_dashboard(app='bexhoma'),
                      {'get_pods': [['dash-1'], ['dash-1'], []], 'get_pod_status': ['Running'],
                       'get_deployments': [['bexhoma-dashboard']], 'get_services': [['bexhoma-service-dashboard', 'x']]}),
            self.step('forward_dashboard_ports', lambda: c.forward_dashboard_ports(), {'get_pods': [['dash-1']]}),
            self.step('forward_dashboard_ports none', lambda: c.forward_dashboard_ports()),
            # message queue
            self.step('get_messagequeue_name', lambda: c.get_messagequeue_name()),
            self.step('get_messagequeue_name given', lambda: c.get_messagequeue_name('app', 'queue')),
            self.step('is_messagequeue_running', lambda: c.is_messagequeue_running(),
                      {'get_pods': [['mq-1']], 'get_pod_status': ['Running']}),
            self.step('is_messagequeue_running pending', lambda: c.is_messagequeue_running(component='queue'),
                      {'get_pods': [['mq-1']], 'get_pod_status': ['ContainerCreating']}),
            self.step('is_messagequeue_running none', lambda: c.is_messagequeue_running()),
            self.step('start_messagequeue running', lambda: c.start_messagequeue(), {'get_pods': [['mq-1']]}),
            self.step('start_messagequeue starting', lambda: c.start_messagequeue(app='app'),
                      {'get_pods': [[], [], ['mq-1']], 'get_pod_status': ['Running']}),
            self.step('stop_messagequeue not running', lambda: c.stop_messagequeue()),
            self.step('stop_messagequeue', lambda: c.stop_messagequeue(app='bexhoma'),
                      {'get_pods': [['mq-1'], ['mq-1'], []], 'get_pod_status': ['Running', 'Running'],
                       'get_deployments': [['bexhoma-messagequeue']], 'get_services': [['bexhoma-service-messagequeue']]}),
            # data and result directories
            self.step('start_datadir exists', lambda: c.start_datadir(), {'get_pvc': [['bexhoma-data']]}),
            self.step('start_datadir starting', lambda: c.start_datadir(), {'get_pvc': [[], [], ['bexhoma-data']]}),
            self.step('start_resultdir exists', lambda: c.start_resultdir(), {'get_pvc': [['bexhoma-results']]}),
            self.step('start_resultdir starting', lambda: c.start_resultdir(), {'get_pvc': [[], ['bexhoma-results']]}),
            # cluster monitoring
            self.step('is_monitoring_healthy', lambda: c.is_monitoring_healthy(),
                      {'get_pods': [['dash-1']], 'execute_command_in_pod': [('', '200', '')]}),
            self.step('is_monitoring_healthy unhealthy', lambda: c.is_monitoring_healthy(),
                      {'get_pods': [['dash-1']], 'execute_command_in_pod': [('', '503', '')]}),
            self.step('is_monitoring_healthy no answer', lambda: c.is_monitoring_healthy(), {'get_pods': [['dash-1']]}),
            self.step('is_monitoring_healthy error', lambda: c.is_monitoring_healthy(),
                      {'get_pods': [['dash-1']], 'execute_command_in_pod': [RuntimeError('exec failed')]}),
            self.step('is_monitoring_healthy not configured',
                      lambda: (setattr(self.cluster, 'config', no_config), c.is_monitoring_healthy(),
                               setattr(self.cluster, 'config', MONITORING))[1]),
            self.step('start_monitoring_cluster healthy', lambda: c.start_monitoring_cluster(),
                      {'get_pods': [['dash-1']], 'execute_command_in_pod': [('', '200', '')]}, monitor=True),
            self.step('start_monitoring_cluster healthy later', lambda: c.start_monitoring_cluster(),
                      {'get_pods': [['dash-1']] * 3,
                       'execute_command_in_pod': [('', '503', ''), ('', '', ''), ('', '200', '')]}, monitor=True),
            self.step('start_monitoring_cluster daemonset exists', lambda: c.start_monitoring_cluster(),
                      {'get_service_endpoints': [['10.0.0.1', '10.0.0.2']]}, monitor=True),
            self.step('start_monitoring_cluster deploy', lambda: c.start_monitoring_cluster(),
                      {'get_service_endpoints': [[], [], ['10.0.0.1']]}, monitor=True),
            self.step('stop_monitoring', lambda: c.stop_monitoring(experiment='42', configuration='pg-1'),
                      {'get_deployments': [['bexhoma-monitoring-pg-1']], 'get_services': [['svc-a', 'svc-b']]}),
            self.step('stop_monitoring nothing', lambda: c.stop_monitoring(app='bexhoma')),
            # stopping the parts of an experiment
            self.step('stop_sut', lambda: c.stop_sut(app='bexhoma', experiment='42', configuration='pg-1'),
                      {'get_deployments': [['sut-a'], ['worker-a']], 'get_services': [['svc-sut'], [], ['svc-pool']],
                       'get_stateful_sets': [['ss-sut'], ['ss-worker-1', 'ss-worker-2']]}),
            self.step('stop_sut worker', lambda: c.stop_sut(component='worker', configuration='pg-1'),
                      {'get_stateful_sets': [['ss-worker-1']]}),
            self.step('stop_loading', lambda: c.stop_loading(experiment='42', configuration='pg-1'),
                      {'get_jobs': [['job-1', 'job-2']], 'get_job_status': [True, False],
                       'get_job_pods': [['pod-1']], 'get_pod_status': ['Succeeded']}),
            self.step('stop_loading nothing', lambda: c.stop_loading()),
            self.step('stop_benchmarker', lambda: c.stop_benchmarker(configuration='pg-1'),
                      {'get_jobs': [['job-b']], 'get_job_status': [False],
                       'get_job_pods': [['pod-b1', 'pod-b2']], 'get_pod_status': ['Running', 'Failed']}),
            # port forward to the SUT
            self.step('forward_sut_port', lambda: c.forward_sut_port(experiment='42', configuration='pg-1'),
                      {'get_services': [['bexhoma-sut-pg-1-42', 'other']], 'find_free_local_port': [9093]}),
            self.step('forward_sut_port no arguments', lambda: c.forward_sut_port(experiment=None, configuration=None),
                      {'get_services': [['bexhoma-sut-pg-1-42']]}),
            self.step('forward_sut_port no free port', lambda: c.forward_sut_port(),
                      {'get_services': [['bexhoma-sut-pg-1-42']], 'find_free_local_port': [None]}),
            self.step('forward_sut_port no service', lambda: c.forward_sut_port(configuration='pg-1')),
        ]
        text = yaml.safe_dump(steps, width=float('inf'), sort_keys=False, default_flow_style=False)
        if UPDATE:
            with open(SNAPSHOT, 'w', encoding='utf-8', newline='\n') as f:
                f.write(text)
            return
        with open(SNAPSHOT, encoding='utf-8') as f:
            self.assertEqual(text, f.read())


if __name__ == '__main__':
    unittest.main()
