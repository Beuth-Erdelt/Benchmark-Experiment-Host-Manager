"""
Fake cluster object for testing :mod:`bexhoma.benchmarks.tpch.builder` without a
live Kubernetes cluster.

Deliberately does not subclass :class:`bexhoma.clusters.Kubernetes` — that
class requires an on-disk ``cluster.config`` and, unless ``connect=False``,
live kubeconfig access. ``StubCluster`` instead implements only the minimal
attribute/method surface the code paths under test actually touch (traced by
hand through ``ExperimentBase.__init__``, ``TpchExperiment.__init__``,
``SutConfiguration.__init__``, and ``ExperimentBase.prepare_testbed``).

Authors: Patrick K. Erdelt
Copyright (C) 2026 Patrick K. Erdelt
SPDX-License-Identifier: AGPL-3.0-or-later
See LICENSE for details.
"""
from __future__ import annotations

import copy
import os
import types
from unittest import mock

from bexhoma.cluster.api import ClusterApi
from bexhoma.cluster.archive import ClusterArchive
from bexhoma.cluster.exec import ClusterExec
from bexhoma.system_descriptors import load_dockers

__all__ = ["StubCluster", "bare_cluster"]

_MAIN_CONFIG = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'k8s-cluster.config')


class StubComponents:
    """Minimal fake standing in for ``cluster.components`` (:class:`bexhoma.cluster.components.ClusterComponents`)."""

    def __init__(self) -> None:
        self.monitor_cluster_exists = False

    def start_datadir(self) -> None:
        """No-op: real implementation provisions a Kubernetes PVC."""

    def start_resultdir(self) -> None:
        """No-op: real implementation provisions a Kubernetes PVC."""

    def start_dashboard(self) -> None:
        """No-op: real implementation deploys the dashboard pod."""

    def start_messagequeue(self) -> None:
        """No-op: real implementation deploys the message-queue pod."""

    def start_monitoring_cluster(self) -> None:
        """No-op: real implementation finds a cluster Prometheus or deploys the cAdvisor daemonset."""


class StubCluster:
    """Minimal fake standing in for :class:`bexhoma.clusters.Kubernetes` in tests."""

    def __init__(self, resultfolder: str) -> None:
        """
        :param resultfolder: Directory used as the experiment result folder;
            the caller (a test) owns creating/cleaning it up (e.g. ``tempfile.TemporaryDirectory``).
        """
        self.resultfolder = resultfolder
        self.archive = ClusterArchive(self)
        self.components = StubComponents()
        self.exec = types.SimpleNamespace()   # kubectl and commands in pods: the tests set what they need
        self.api = types.SimpleNamespace()    # reads of the cluster: the tests set what they need
        self.appname = 'bexhoma'
        self.namespace = 'bexhoma'
        self.context = 'stub-context'
        self.max_sut = None
        self.storage_classes: list = []
        # Minimal 'tpch' volume/init-script catalog: covers every script key
        # TPCH.configure_workload() can select (Schema, and every
        # init_indexes/init_constraints/init_statistics combination via
        # bexhoma.spec.resolve_indexing_key's initscripts key mapping).
        self.volumes = {
            'tpch': {
                'id': 'tpch',
                'initscripts': {
                    '': [],
                    'Checks': [],
                    'Schema': [],
                    'Index': [],
                    'Constraints': [],
                    'Statistics': [],
                    'Index_and_Constraints': [],
                    'Index_and_Statistics': [],
                    'Constraints_and_Statistics': [],
                    'Index_and_Constraints_and_Statistics': [],
                    'Schema_tenant': [],
                    'Index_and_Constraints_and_Statistics_tenant': [],
                },
            },
        }
        # the real per-benchmark descriptors, nothing else of the DBMS entries
        self.dockers = {name: {key: copy.deepcopy(value) for key, value in docker.items()
                               if key in ('benchmarks', 'base_system', 'storage_prefix', 'workers',
                                         'sut_attributes')}
                        for name, docker in load_dockers(_MAIN_CONFIG).items()}
        for name, docker in load_dockers(_MAIN_CONFIG).items():
            template = {key: docker['template'][key] for key in ('alias', 'dialect') if (docker.get('template') or {}).get(key)}
            if template:
                self.dockers[name]['template'] = template

    def get_available_storage_types(self) -> list:
        """Mirror ``Kubernetes.get_available_storage_types`` without cluster-context storage classes."""
        return [None, '', 'ramdisk'] + list(self.storage_classes)


def bare_cluster():
    """A :class:`~bexhoma.clusters.Kubernetes` without config or connection, with real ``exec`` and ``api`` parts."""
    from bexhoma.clusters import Kubernetes
    cluster = Kubernetes.__new__(Kubernetes)
    cluster.exec = ClusterExec(cluster)
    cluster.api = ClusterApi(cluster)
    cluster.context = 'test'
    cluster.namespace = 'benchmarks'
    cluster.appname = 'bexhoma'
    cluster.logger = mock.Mock()
    cluster.wait = mock.Mock()
    return cluster
