"""Pod reads through the API, with kubectl as fallback (:mod:`bexhoma.cluster.api`).

Moved from test_fewer_calls.py (#1059).

Authors: Patrick K. Erdelt
Copyright (C) 2026 Patrick K. Erdelt
SPDX-License-Identifier: AGPL-3.0-or-later
See LICENSE for details.
"""
from __future__ import annotations

import unittest
from types import SimpleNamespace
from unittest import mock

from kubernetes import client as k8s
from kubernetes.client.rest import ApiException

from bexhoma.cluster.api import POD_NOT_READ
from tests.stubs import bare_cluster

__all__ = []


def _pod(name='sut-0', app='bexhoma', phase='Running', uid='uid-1', node='cl-worker1',
         containers=('dbms', 'monitor'), init_containers=(), restarts=(0, 2), waiting=(None, None),
         init_waiting=()):
    """A V1Pod as the API returns it."""
    statuses = [
        k8s.V1ContainerStatus(
            name=container, image='i', image_id='i', ready=True, restart_count=count,
            state=k8s.V1ContainerState(waiting=k8s.V1ContainerStateWaiting(reason=reason) if reason else None))
        for container, count, reason in zip(containers, restarts, waiting)]
    init_statuses = [
        k8s.V1ContainerStatus(
            name=container, image='i', image_id='i', ready=False, restart_count=0,
            state=k8s.V1ContainerState(waiting=k8s.V1ContainerStateWaiting(reason=reason) if reason else None))
        for container, reason in zip(init_containers, init_waiting)]
    return k8s.V1Pod(
        metadata=k8s.V1ObjectMeta(name=name, uid=uid, labels={'app': app}),
        spec=k8s.V1PodSpec(
            node_name=node,
            containers=[k8s.V1Container(name=container) for container in containers],
            init_containers=[k8s.V1Container(name=container) for container in init_containers] or None),
        status=k8s.V1PodStatus(phase=phase, container_statuses=statuses,
                               init_container_statuses=init_statuses or None))



class ReadPodTest(unittest.TestCase):
    """M9: one pod read instead of kubectl jsonpath calls or listing all pods."""

    def setUp(self) -> None:
        self.cluster = bare_cluster()
        self.cluster.v1core = mock.Mock()
        self.cluster.exec.kubectl = mock.Mock(side_effect=AssertionError('no kubectl expected'))

    def test_status_of_a_pod(self) -> None:
        self.cluster.v1core.read_namespaced_pod.return_value = _pod(phase='Succeeded')
        self.assertEqual(self.cluster.api.get_pod_status('sut-0'), 'Succeeded')
        self.cluster.v1core.list_namespaced_pod.assert_not_called()

    def test_pod_of_another_app_or_gone_counts_as_not_found(self) -> None:
        self.cluster.v1core.read_namespaced_pod.return_value = _pod(app='other')
        self.assertEqual(self.cluster.api.get_pod_status('sut-0'), '')
        self.cluster.v1core.read_namespaced_pod.side_effect = ApiException(status=404)
        self.assertEqual(self.cluster.api.get_pod_status('sut-0'), '')
        self.assertEqual(self.cluster.api.get_pod_containers('sut-0'), [])
        self.assertEqual(self.cluster.api.get_pod_restart_counts('sut-0'), {})
        self.assertEqual(self.cluster.api.get_pod_waiting_reasons('sut-0'), [])

    def test_containers_restarts_and_waiting_reasons(self) -> None:
        self.cluster.v1core.read_namespaced_pod.return_value = _pod(
            init_containers=('init',), init_waiting=('PodInitializing',),
            waiting=(None, 'ImagePullBackOff'))
        self.assertEqual(self.cluster.api.get_pod_containers('sut-0'), ['dbms', 'monitor', 'init'])
        self.assertEqual(self.cluster.api.get_pod_restart_counts('sut-0'), {'dbms': 0, 'monitor': 2})
        self.assertEqual(self.cluster.api.get_pod_waiting_reasons('sut-0'), ['PodInitializing', 'ImagePullBackOff'])

    def test_falls_back_to_kubectl_when_the_api_keeps_failing(self) -> None:
        self.cluster.v1core.read_namespaced_pod.side_effect = ApiException(status=500)
        self.cluster.cluster_access = mock.Mock()
        self.cluster.exec.kubectl = mock.Mock(side_effect=['dbms', ''])
        with mock.patch('builtins.print'):
            self.assertEqual(self.cluster.api.get_pod_containers('sut-0'), ['dbms'])
        self.assertEqual(self.cluster.v1core.read_namespaced_pod.call_count, 3)

    def test_without_api_client_nothing_is_read(self) -> None:
        cluster = bare_cluster()
        self.assertIs(cluster.api._read_pod('sut-0'), POD_NOT_READ)



class StatefulSetPodsTest(unittest.TestCase):
    """get_stateful_set_pods() finds the pods of a StatefulSet bexhoma did not create."""

    def setUp(self) -> None:
        self.cluster = bare_cluster()
        self.cluster.v1apps = mock.Mock()
        self.cluster.v1core = mock.Mock()
        self.cluster.v1apps.read_namespaced_stateful_set.return_value = k8s.V1StatefulSet(
            spec=k8s.V1StatefulSetSpec(
                selector=k8s.V1LabelSelector(match_labels={'app': 'yb-tserver', 'release': 'yb'}),
                service_name='yb-tservers', template=k8s.V1PodTemplateSpec()))
        self.cluster.v1core.list_namespaced_pod.return_value = k8s.V1PodList(items=[
            _pod(name=name) for name in ('yb-tserver-10', 'yb-tserver-2', 'yb-tserver-0', 'yb-tserver-x')])

    def test_pods_by_the_stateful_sets_selector_in_ordinal_order(self) -> None:
        self.assertEqual(self.cluster.api.get_stateful_set_pods('yb-tserver'),
                         ['yb-tserver-0', 'yb-tserver-2', 'yb-tserver-10'])
        self.assertEqual(self.cluster.v1core.list_namespaced_pod.call_args.kwargs['label_selector'],
                         'app=yb-tserver,release=yb')

    def test_missing_stateful_set_gives_no_pods(self) -> None:
        self.cluster.v1apps.read_namespaced_stateful_set.side_effect = ApiException(status=404)
        self.assertEqual(self.cluster.api.get_stateful_set_pods('yb-tserver'), [])
        self.assertEqual(self.cluster.api.get_stateful_set_pods(''), [])

    def test_worker_pods_use_the_components_own_stateful_set(self) -> None:
        from bexhoma.configurations.base import SutConfiguration
        cluster = mock.Mock()
        cluster.api.get_stateful_set_pods.side_effect = lambda name: [f'{name}-0']
        config = SimpleNamespace(
            statefulset_name='yb-tserver', experiment=SimpleNamespace(cluster=cluster),
            deployment_infos={'statefulset': {'yb-tserver': {'name': 'yb-tserver'},
                                              'yb-master': {'name': 'yb-master'}}})
        self.assertEqual(SutConfiguration.get_worker_pods(config, component='yb-master'), ['yb-master-0'])
        self.assertEqual(SutConfiguration.get_worker_pods(config, component='yb-tserver'), ['yb-tserver-0'])
        self.assertEqual(SutConfiguration.get_worker_pods(config), ['yb-tserver-0'])


if __name__ == '__main__':
    unittest.main()
