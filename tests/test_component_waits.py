"""
The waits for the components in the cluster end, and say why (#1164).

Authors: Patrick K. Erdelt
Copyright (C) 2026 Patrick K. Erdelt
SPDX-License-Identifier: AGPL-3.0-or-later
See LICENSE for details.
"""
from __future__ import annotations

import contextlib
import io
import types
import unittest
from unittest import mock

from bexhoma import clusters
from bexhoma.cluster import components as components_module
from bexhoma.cluster.components import COMPONENT_REJECTED_SECONDS, COMPONENT_TIMEOUT_SECONDS, ClusterComponents
from bexhoma.clusters import AWS

__all__ = []


class Clock:
    """A clock that only the waits move."""

    def __init__(self) -> None:
        self.now = 0

    def monotonic(self) -> int:
        return self.now

    def wait(self, seconds, silent=False) -> None:
        self.now += seconds


class ComponentWaitsTest(unittest.TestCase):

    def setUp(self) -> None:
        self.clock = Clock()
        self.pods, self.status, self.reasons, self.unschedulable, self.created = [], 'Pending', [], None, True
        api = types.SimpleNamespace(
            get_pods=lambda **kwargs: list(self.pods), get_pod_status=lambda pod: self.status,
            get_pod_waiting_reasons=lambda pod: list(self.reasons),
            get_pod_unschedulable=lambda pod: self.unschedulable, get_pvc=lambda **kwargs: [])
        cluster = types.SimpleNamespace(
            api=api, appname='bexhoma', yamlfolder='k8s/', logger=mock.Mock(), wait=self.clock.wait,
            create_object_from_file=self.create)
        self.components = ClusterComponents(cluster)
        self.pods_after_create = ['dash-1']

    def create(self, filename) -> bool:
        self.pods = self.pods_after_create
        return self.created

    def fails(self, call, words: str) -> str:
        """Run a call that must raise; return what it printed."""
        out = io.StringIO()
        with (mock.patch.object(components_module, 'time', self.clock), contextlib.redirect_stdout(out),
              self.assertRaisesRegex(RuntimeError, words)):
            call()
        return out.getvalue()

    def test_image_that_cannot_be_pulled(self) -> None:
        self.reasons = ['ImagePullBackOff']
        printed = self.fails(self.components.start_dashboard, r'Dashboard did not start within .*ImagePullBackOff')
        self.assertEqual(self.clock.now, COMPONENT_TIMEOUT_SECONDS)
        self.assertEqual(printed.count('ImagePullBackOff'), 1)

    def test_pod_without_a_node(self) -> None:
        self.unschedulable = (None, '0/3 nodes are available')
        self.fails(self.components.start_messagequeue, 'not schedulable: 0/3 nodes are available')

    def test_refused_manifest_ends_early(self) -> None:
        self.created, self.pods_after_create = False, []
        self.fails(self.components.start_dashboard, 'refused its manifest')
        self.assertEqual(self.clock.now, COMPONENT_REJECTED_SECONDS)

    def test_refused_volume_claim(self) -> None:
        self.created = False
        self.fails(self.components.start_datadir, 'Data Directory did not start: the cluster refused')
        self.fails(self.components.start_resultdir, 'Result Directory did not start: the cluster refused')

    def test_part_of_the_manifest_existed(self) -> None:
        """kubectl create fails for a left-over Service, but the pod starts."""
        self.created = False
        self.fails(self.components.start_dashboard, 'within')

    def test_component_that_does_not_stop(self) -> None:
        self.pods, self.status = ['dash-1'], 'Running'
        self.components._cluster.api.get_deployments = lambda **kwargs: []
        self.components._cluster.api.get_services = lambda **kwargs: []
        self.fails(self.components.stop_dashboard, 'Dashboard did not stop within')
        self.fails(self.components.stop_messagequeue, 'Message Queue did not stop within')

    def test_nodegroup(self) -> None:
        cluster = AWS.__new__(AWS)
        cluster.check_nodegroup = lambda **kwargs: False
        cluster.wait = self.clock.wait
        with (mock.patch.object(clusters, 'time', self.clock),
              self.assertRaisesRegex(RuntimeError, 'Nodegroup sut,big did not reach 2 nodes')):
            cluster.wait_for_nodegroup('sut', 'big', 2)
        self.assertEqual(self.clock.now, clusters.NODEGROUP_TIMEOUT_SECONDS)


if __name__ == '__main__':
    unittest.main()
