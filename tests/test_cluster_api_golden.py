"""
Golden-master test for the reads of the cluster object.

Safety net for moving the reads through the Kubernetes API out of
:class:`bexhoma.clusters.Kubernetes` into a component of its own (#1015): names
and labels of pods, deployments, StatefulSets, services and PVCs, full objects
(``list_*_full()``), pod states, logs, restart counts and containers, storage
classes and Ceph metrics, service endpoints, and the generic request with its
kubectl fallback (``_call_api()``). For a fixed sequence of calls and answers
of the API and of kubectl, the requests (with their label selectors), the
fallbacks, the retries after an API error, the prints and the return values
must stay the same. Compared with ``tests/snapshots/cluster_api.yml``.

The test reaches the reads as ``cluster.api`` when there is such a component,
and as the cluster object otherwise, so it runs unchanged before and after the
move.

A deliberate change is accepted by regenerating the snapshot::

    BEXHOMA_UPDATE_SNAPSHOTS=1 python -m pytest tests/test_cluster_api_golden.py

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
from kubernetes import client as kubernetes_client
from kubernetes.client.rest import ApiException

from bexhoma import environment
from bexhoma.cluster.exec import ClusterExec
from bexhoma.cluster.process import KubectlResult
from bexhoma.cluster_calls import _api_retry_deadlines
from bexhoma.clusters import ClusterUnreachable, Kubernetes

SNAPSHOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'snapshots', 'cluster_api.yml')
UPDATE = os.environ.get('BEXHOMA_UPDATE_SNAPSHOTS') == '1'


def ns(**kwargs):
    return types.SimpleNamespace(**kwargs)


def items(*objects):
    return ns(items=list(objects))


def meta(name, labels=None, uid=None):
    return ns(name=name, labels=labels, uid=uid)


def pod(name, labels=None, phase='Running', **status):
    return ns(metadata=meta(name, labels, uid=f'uid-{name}'), status=ns(phase=phase, **status),
              spec=ns(containers=[ns(name='dbms'), ns(name='exporter')], init_containers=[ns(name='init')]))


def container_status(name, restart_count=0, state=None):
    return ns(name=name, restart_count=restart_count, state=state)


def server_error():
    return ApiException(status=500, reason='Internal Server Error')


def plain(value):
    """Answers as data for the snapshot."""
    if isinstance(value, types.SimpleNamespace):
        return {key: plain(item) for key, item in vars(value).items()}
    if isinstance(value, dict):
        return {str(key): plain(item) for key, item in value.items()}
    if isinstance(value, (list, tuple, set)):
        values = [plain(item) for item in value]
        return sorted(values) if isinstance(value, set) else values
    if isinstance(value, datetime.datetime):
        return value.isoformat()
    if isinstance(value, bytes):
        return value.decode('latin1')
    return value


class RecordingApi:
    """An API client that records each request and answers from a list (an exception is raised)."""

    def __init__(self, name, log, answers):
        self._name, self._log, self._answers = name, log, answers

    def __getattr__(self, method):
        if method.startswith('_'):
            raise AttributeError(method)

        def call(*args, **kwargs):
            kwargs = {key: (type(value).__name__ if key == 'body' else value) for key, value in kwargs.items()}
            self._log.append([f'{self._name}.{method}', list(args), kwargs])
            answer = self._answers.pop(0) if self._answers else items()
            if isinstance(answer, BaseException):
                raise answer
            return answer
        return call


class ClusterApiGoldenTest(unittest.TestCase):

    def setUp(self) -> None:
        self.log = []
        self.answers = []
        self.kubectl_answers = []
        cluster = Kubernetes.__new__(Kubernetes)
        cluster.logger = mock.Mock()
        cluster.appname = 'bexhoma'
        cluster.namespace = 'perdelt'
        cluster.context = 'ctx'
        cluster.config = {}
        for client in ('v1core', 'v1apps', 'v1batches', 'v1storage'):
            setattr(cluster, client, RecordingApi(client, self.log, self.answers))
        cluster.cluster_access = lambda: self.log.append(['cluster_access'])
        cluster.wait = lambda sec, silent=False: self.log.append(['wait', sec])
        cluster._new_api_client = lambda: self.log.append(['new_api_client'])
        cluster.exec = ClusterExec(cluster)
        cluster.exec.kubectl = self.kubectl('kubectl')
        cluster.exec.kubectl_result = self.kubectl('kubectl_result')
        cluster.components = ns(get_dashboard_pod_name=lambda: self.log.append(['dashboard_pod']) or 'dash-1')
        if hasattr(Kubernetes, 'get_pods'):
            cluster._storage_class_info = {}
            cluster._ceph_metrics_support = {}
            self.api = cluster
        else:
            from bexhoma.cluster.api import ClusterApi
            cluster.api = ClusterApi(cluster)
            self.api = cluster.api
        self.cluster = cluster
        for patcher in (
                mock.patch.object(environment, '_prometheus_url', self.prometheus_url),
                mock.patch.object(environment, '_query_prometheus', self.query_prometheus),
                mock.patch.object(kubernetes_client, 'StorageV1Api', lambda api_client=None: RecordingApi(
                    'v1storage_new', self.log, self.answers))):
            patcher.start()
            self.addCleanup(patcher.stop)
        self.prometheus = 'http://prometheus/api/v1/'

    def kubectl(self, name):
        def call(command):
            self.log.append([f'exec.{name}', command])
            answer = self.kubectl_answers.pop(0) if self.kubectl_answers else None
            if name == 'kubectl_result' and not isinstance(answer, KubectlResult):
                answer = KubectlResult(answer is not None, answer or '', '' if answer is not None else 'error', 0)
            return answer
        return call

    def prometheus_url(self, cluster):
        self.log.append(['environment._prometheus_url', type(cluster).__name__])
        return self.prometheus

    def query_prometheus(self, cluster, pod_name, url, promql):
        self.log.append(['environment._query_prometheus', type(cluster).__name__, pod_name, url, promql])
        answer = self.answers.pop(0) if self.answers else []
        if isinstance(answer, BaseException):
            raise answer
        return answer

    def step(self, name, call, answers=(), kubectl=(), no_client=False):
        self.answers[:] = list(answers)
        self.kubectl_answers[:] = list(kubectl)
        self.log.clear()
        client = self.cluster.v1core
        if no_client:
            self.cluster.v1core = None
        printed = io.StringIO()
        with contextlib.redirect_stdout(printed):
            try:
                result = call()
            except Exception as exc:
                result = f"raised {type(exc).__name__}: {exc}"
        self.cluster.v1core = client
        if result is not None and type(result).__name__ == 'object':
            result = '<API_NOT_CALLED>'
        return {'step': name, 'result': plain(result), 'printed': printed.getvalue().splitlines(),
                'calls': plain(list(self.log)), 'answers left': len(self.answers) + len(self.kubectl_answers)}

    def test_sequence(self) -> None:
        a = self.api
        labels = {'app': 'bexhoma', 'component': 'sut'}
        two_pods = items(pod('pod-a', labels), pod('pod-b', {'app': 'bexhoma'}, phase='Pending'))
        pvcs = items(ns(metadata=meta('pvc-a', {'app': 'bexhoma', 'volume': 'tpch'}), spec=ns(size='1Gi'),
                        status=ns(phase='Bound')),
                     ns(metadata=meta('pvc-b', {'app': 'bexhoma'}), spec=ns(size='2Gi'), status=ns(phase='Pending')))
        services = items(ns(metadata=meta('svc-a'), spec=ns(ports=[ns(port=9091), ns(port=9300)])),
                         ns(metadata=meta('svc-b'), spec=ns(ports=[ns(port=1)])))
        running = pod('pod-a', labels, container_statuses=[
            container_status('dbms', 2, ns(terminated=None, waiting=ns(reason='CrashLoopBackOff'))),
            container_status('exporter', 0, ns(terminated=ns(exit_code=0), waiting=None)),
            container_status('broken', None, None)],
            init_container_statuses=[container_status('init', 0, ns(terminated=None, waiting=ns(reason='PodInitializing')))],
            conditions=[ns(type='Ready', status='True')])
        unschedulable = pod('pod-u', labels, phase='Pending', conditions=[
            ns(type='PodScheduled', status='False', reason='Unschedulable',
               last_transition_time=datetime.datetime(2026, 12, 2, 10, 0, tzinfo=datetime.timezone.utc),
               message='0/5 nodes are available: Too many pods.')])
        stateful_set = ns(spec=ns(selector=ns(match_labels={'component': 'worker', 'app': 'bexhoma'})))
        workers = items(pod('worker-10'), pod('worker-2'), pod('other-1'), pod('worker-x'))
        rbd_class = ns(provisioner='rook-ceph.rbd.csi.ceph.com', parameters={'pool': 'nvme', 'clusterID': 'c'})
        endpoints = ns(subsets=[ns(addresses=[ns(ip='10.0.0.1'), ns(ip='10.0.0.2')]), ns(addresses=None)])
        steps = [
            # names and labels
            self.step('get_deployments', lambda: a.get_deployments(
                app='bexhoma', component='sut', experiment='42', configuration='pg-1'), [items(ns(metadata=meta('dep-a')))]),
            self.step('get_deployments default app', lambda: a.get_deployments(component='dashboard')),
            self.step('get_deployments after an error', lambda: a.get_deployments(experiment='42'),
                      [server_error(), items(ns(metadata=meta('dep-a')))]),
            self.step('get_pods', lambda: a.get_pods(
                component='sut', experiment='42', configuration='pg-1', dbms='PostgreSQL', status='Running'), [two_pods]),
            self.step('get_pods none', lambda: a.get_pods(app='other')),
            self.step('get_pods after an error', lambda: a.get_pods(component='loading'),
                      [ApiException(status=0, reason='unreachable'), two_pods]),
            self.step('get_stateful_sets', lambda: a.get_stateful_sets(component='worker', configuration='pg-1'),
                      [items(ns(metadata=meta('ss-a')))]),
            self.step('get_stateful_sets after an error', lambda: a.get_stateful_sets(), [server_error(), items()]),
            self.step('get_pods_labels', lambda: a.get_pods_labels(component='sut', experiment='42'), [two_pods]),
            self.step('get_pods_labels after an error', lambda: a.get_pods_labels(), [server_error(), items()]),
            self.step('get_services', lambda: a.get_services(component='sut', configuration='pg-1'), [services]),
            self.step('get_services after an error', lambda: a.get_services(), [server_error(), services]),
            self.step('get_ports_of_service', lambda: a.get_ports_of_service(component='sut'), [services]),
            self.step('get_ports_of_service none', lambda: a.get_ports_of_service(component='sut')),
            self.step('get_pvc', lambda: a.get_pvc(component='storage', experiment='42'), [pvcs]),
            self.step('get_pvc by name', lambda: a.get_pvc(pvc='pvc-b'), [pvcs]),
            self.step('get_pvc after an error', lambda: a.get_pvc(pvc='pvc-b'), [server_error(), pvcs]),
            self.step('pvc_exists', lambda: a.pvc_exists('pvc-a'), [ns()]),
            self.step('pvc_exists not found', lambda: a.pvc_exists('pvc-a'), [ApiException(status=404)]),
            self.step('pvc_exists after an error', lambda: a.pvc_exists('pvc-a'), [server_error(), ns()]),
            self.step('get_pvc_by_selector', lambda: a.get_pvc_by_selector('app=yb-tserver'), [pvcs]),
            self.step('get_pvc_by_selector error', lambda: a.get_pvc_by_selector('app=x'), [ApiException(status=403)]),
            self.step('get_pvc_labels', lambda: a.get_pvc_labels(component='storage'), [pvcs]),
            self.step('get_pvc_labels by name', lambda: a.get_pvc_labels(pvc='pvc-a'), [pvcs]),
            self.step('get_pvc_labels none', lambda: a.get_pvc_labels()),
            self.step('get_pvc_labels after an error', lambda: a.get_pvc_labels(pvc='pvc-a'), [server_error(), pvcs]),
            self.step('get_pvc_specs', lambda: a.get_pvc_specs(), [pvcs]),
            self.step('get_pvc_specs by name', lambda: a.get_pvc_specs(pvc='pvc-b'), [pvcs]),
            self.step('get_pvc_specs after an error', lambda: a.get_pvc_specs(pvc='pvc-b'), [server_error(), pvcs]),
            self.step('get_pvc_status', lambda: a.get_pvc_status(), [pvcs]),
            self.step('get_pvc_status by name', lambda: a.get_pvc_status(pvc='pvc-a'), [pvcs]),
            self.step('get_pvc_status none', lambda: a.get_pvc_status(pvc='pvc-a')),
            # full objects
            self.step('list_pods_full', lambda: a.list_pods_full(component='sut', experiment='42'), [two_pods]),
            self.step('list_pods_full after an error', lambda: a.list_pods_full(), [server_error(), two_pods]),
            self.step('list_pvcs_full', lambda: a.list_pvcs_full(configuration='pg-1'), [pvcs]),
            self.step('list_deployments_full', lambda: a.list_deployments_full(app='app'), [items(ns(metadata=meta('d')))]),
            self.step('list_stateful_sets_full', lambda: a.list_stateful_sets_full(component='worker'),
                      [items(ns(metadata=meta('s')))]),
            self.step('list_services_full', lambda: a.list_services_full(experiment='42'), [services]),
            self.step('list_jobs_full', lambda: a.list_jobs_full(component='loading'), [items(ns(metadata=meta('j')))]),
            self.step('list_jobs_full after an error', lambda: a.list_jobs_full(), [server_error(), items()]),
            self.step('get_stateful_set_pods', lambda: a.get_stateful_set_pods('worker'), [stateful_set, workers]),
            self.step('get_stateful_set_pods not found', lambda: a.get_stateful_set_pods('worker'),
                      [ApiException(status=404)]),
            self.step('get_stateful_set_pods after an error', lambda: a.get_stateful_set_pods('worker'),
                      [server_error(), stateful_set, workers]),
            self.step('get_stateful_set_pods no name', lambda: a.get_stateful_set_pods()),
            # one request with the kubectl fallback
            self.step('_call_api', lambda: a._call_api('X->read', lambda: 'answer')),
            self.step('_call_api definitive', lambda: a._call_api(
                'X->read', lambda: self.cluster.v1core.read_namespaced_pod(name='p'), definitive=(404, 422)),
                [ApiException(status=422)]),
            self.step('_call_api unreachable', lambda: a._call_api(
                'X->read', lambda: self.cluster.v1core.read_namespaced_pod(name='p')), [ClusterUnreachable('refused')]),
            self.step('_call_api retried and given up', lambda: a._call_api(
                'X->read', lambda: self.cluster.v1core.read_namespaced_pod(name='p'), attempts=2),
                [server_error(), ApiException(status=401, reason='Unauthorized')]),
            self.step('_call_api retried', lambda: a._call_api(
                'X->read', lambda: self.cluster.v1core.read_namespaced_pod(name='p')), [server_error(), 'answer']),
            self.step('_call_api connection error', lambda: a._call_api(
                'X->read', lambda: self.cluster.v1core.read_namespaced_pod(name='p')), [ConnectionError('reset')]),
            self.step('_call_api other client', lambda: a._call_api(
                'X->read', lambda: self.cluster.v1apps.read_namespaced_deployment(name='d'), client='v1apps'), ['d']),
            self.step('_call_api no client', lambda: a._call_api('X->read', lambda: 'answer', client='v1none')),
            # pods
            self.step('get_pod_uid', lambda: a.get_pod_uid('pod-a'), [running]),
            self.step('get_pod_uid gone', lambda: a.get_pod_uid('pod-a'), [ApiException(status=404)]),
            self.step('get_pod_uid by kubectl', lambda: a.get_pod_uid('pod-a'), kubectl=['"uid-k"\n'], no_client=True),
            self.step('get_pod_uid no name', lambda: a.get_pod_uid(''), kubectl=[None]),
            self.step('get_pod_status', lambda: a.get_pod_status('pod-a'), [running]),
            self.step('get_pod_status other app', lambda: a.get_pod_status('pod-a', app='other'), [running]),
            self.step('get_pod_status gone', lambda: a.get_pod_status('pod-a'), [ApiException(status=404)]),
            self.step('get_pod_status by list', lambda: a.get_pod_status('pod-b'),
                      [server_error(), server_error(), server_error(), two_pods]),
            self.step('get_pod_status not in list', lambda: a.get_pod_status('pod-x'),
                      [server_error(), server_error(), server_error(), two_pods]),
            self.step('is_pod_ready', lambda: a.is_pod_ready('pod-a'), [running]),
            self.step('is_pod_ready not ready', lambda: a.is_pod_ready('pod-a'),
                      [pod('pod-a', conditions=[ns(type='Initialized', status='True'), ns(type='Ready', status='False')])]),
            self.step('is_pod_ready no condition', lambda: a.is_pod_ready('pod-a'), [pod('pod-a', conditions=[])]),
            self.step('is_pod_ready after an error', lambda: a.is_pod_ready('pod-a'), [server_error(), running]),
            self.step('pod_log', lambda: a.pod_log('pod-a', container='dbms'), [ns(data='Größe\n'.encode('latin1'))]),
            self.step('pod_log previous', lambda: a.pod_log('pod-a', previous=True), [ns(data=b'log\n')]),
            self.step('pod_log none', lambda: a.pod_log('pod-a', previous=True), [ApiException(status=400)]),
            self.step('pod_log by kubectl', lambda: a.pod_log('pod-a', container='dbms', previous=True),
                      kubectl=['log'], no_client=True),
            self.step('pod_log of a pod by kubectl', lambda: a.pod_log('pod-a'), kubectl=['log'], no_client=True),
            self.step('get_pod_restart_counts', lambda: a.get_pod_restart_counts('pod-a'), [running]),
            self.step('get_pod_restart_counts gone', lambda: a.get_pod_restart_counts('pod-a'), [ApiException(status=404)]),
            self.step('get_pod_restart_counts by kubectl', lambda: a.get_pod_restart_counts('pod-a'),
                      kubectl=['dbms exporter', '3 0'], no_client=True),
            self.step('get_pod_restart_counts by kubectl gone', lambda: a.get_pod_restart_counts('pod-a'),
                      kubectl=[KubectlResult(False, '', 'Error from server (NotFound): pods "pod-a" not found', 1),
                               KubectlResult(True, '', '', 0)], no_client=True),
            self.step('get_pod_restart_counts by kubectl failed', lambda: a.get_pod_restart_counts('pod-a'),
                      kubectl=[None, '1'], no_client=True),
            self.step('get_pod_restart_counts by kubectl not matching', lambda: a.get_pod_restart_counts('pod-a'),
                      kubectl=['dbms exporter', '1'], no_client=True),
            self.step('get_terminated_containers', lambda: a.get_terminated_containers('pod-a'), [running]),
            self.step('get_terminated_containers gone', lambda: a.get_terminated_containers('pod-a'),
                      [ApiException(status=404)]),
            self.step('get_terminated_containers by kubectl', lambda: a.get_terminated_containers('pod-a'),
                      kubectl=['exporter init'], no_client=True),
            self.step('get_pod_waiting_reasons', lambda: a.get_pod_waiting_reasons('pod-a'), [running]),
            self.step('get_pod_waiting_reasons gone', lambda: a.get_pod_waiting_reasons('pod-a'),
                      [ApiException(status=404)]),
            self.step('get_pod_waiting_reasons by kubectl', lambda: a.get_pod_waiting_reasons('pod-a'),
                      kubectl=['PodInitializing', 'ImagePullBackOff ErrImagePull'], no_client=True),
            self.step('get_pod_unschedulable', lambda: a.get_pod_unschedulable('pod-u'), [unschedulable]),
            self.step('get_pod_unschedulable scheduled', lambda: a.get_pod_unschedulable('pod-a'), [running]),
            self.step('get_pod_unschedulable no client', lambda: a.get_pod_unschedulable('pod-a'), no_client=True),
            self.step('get_pod_containers', lambda: a.get_pod_containers('pod-a'), [running]),
            self.step('get_pod_containers gone', lambda: a.get_pod_containers('pod-a'), [ApiException(status=404)]),
            self.step('get_pod_containers by kubectl', lambda: a.get_pod_containers('pod-a'),
                      kubectl=['dbms exporter', None], no_client=True),
            # storage
            self.step('get_pvc_storage_class', lambda: a.get_pvc_storage_class('pvc-a'),
                      [ns(spec=ns(storage_class_name='nvme'))]),
            self.step('get_pvc_storage_class not found', lambda: a.get_pvc_storage_class('pvc-a'),
                      [ApiException(status=404)]),
            self.step('get_pvc_storage_class after an error', lambda: a.get_pvc_storage_class('pvc-a'),
                      [server_error(), ns(spec=ns(storage_class_name=None))]),
            self.step('get_storage_class_info', lambda: a.get_storage_class_info('nvme'), [rbd_class]),
            self.step('get_storage_class_info cached', lambda: a.get_storage_class_info('nvme')),
            self.step('get_storage_class_info no name', lambda: a.get_storage_class_info('')),
            self.step('get_storage_class_info error', lambda: a.get_storage_class_info('local'), [ApiException(status=403)]),
            self.step('get_storage_class_info new client', lambda: (
                setattr(self.cluster, 'v1storage', None), a.get_storage_class_info('shared'))[1],
                [ns(provisioner='rook-ceph.cephfs.csi.ceph.com', parameters={'fsName': 'home', 'pool': 'home-data0'})]),
            self.step('get_pvc_rbd_image', lambda: a.get_pvc_rbd_image('pvc-a'), [
                ns(spec=ns(volume_name='pv-1')),
                ns(spec=ns(csi=ns(volume_attributes={'imageName': 'csi-vol-0123abcd-0000-1111-2222-333344445555'})))]),
            self.step('get_pvc_rbd_image unbound', lambda: a.get_pvc_rbd_image('pvc-a'), [ns(spec=ns(volume_name=None))]),
            self.step('get_pvc_rbd_image not csi', lambda: a.get_pvc_rbd_image('pvc-a'),
                      [ns(spec=ns(volume_name='pv-1')), ns(spec=ns(csi=None))]),
            self.step('get_pvc_rbd_image unsafe name', lambda: a.get_pvc_rbd_image('pvc-a'),
                      [ns(spec=ns(volume_name='pv-1')), ns(spec=ns(csi=ns(volume_attributes={'imageName': 'a"|b'})))]),
            self.step('get_pvc_rbd_image error', lambda: a.get_pvc_rbd_image('pvc-a'), [ApiException(status=404)]),
            self.step('get_ceph_metrics_support', lambda: a.get_ceph_metrics_support('nvme'),
                      [[{'metric': {'name': 'nvme'}}], [{'metric': {'pool': 'other'}}]]),
            self.step('get_ceph_metrics_support cached', lambda: a.get_ceph_metrics_support('nvme')),
            self.step('get_ceph_metrics_support error', lambda: a.get_ceph_metrics_support('other'),
                      [RuntimeError('no answer')]),
            self.step('get_ceph_metrics_support no Prometheus', lambda: (
                setattr(self, 'prometheus', ''), a.get_ceph_metrics_support('home'))[1]),
            # endpoints
            self.step('get_service_endpoints', lambda: a.get_service_endpoints('svc-monitoring'), [endpoints]),
            self.step('get_service_endpoints none', lambda: a.get_service_endpoints(), [ns(subsets=None)]),
            self.step('get_service_endpoints not found', lambda: a.get_service_endpoints(), [ApiException(status=404)]),
            self.step('get_service_endpoints by kubectl', lambda: a.get_service_endpoints('svc-b'),
                      kubectl=['svc-a,10.0.0.9\nsvc-b,10.0.0.1 10.0.0.2\n'], no_client=True),
            self.step('get_service_endpoints by kubectl unknown', lambda: a.get_service_endpoints('svc-c'),
                      kubectl=['svc-a,10.0.0.9\n'], no_client=True),
            self.step('get_service_endpoints by kubectl failed', lambda: a.get_service_endpoints('svc-c'),
                      kubectl=[None], no_client=True),
        ]
        self.assertEqual(_api_retry_deadlines(), {})
        text = yaml.safe_dump(steps, width=float('inf'), sort_keys=False, default_flow_style=False, allow_unicode=True)
        if UPDATE:
            with open(SNAPSHOT, 'w', encoding='utf-8', newline='\n') as f:
                f.write(text)
            return
        with open(SNAPSHOT, encoding='utf-8') as f:
            self.assertEqual(text, f.read())


if __name__ == '__main__':
    unittest.main()
