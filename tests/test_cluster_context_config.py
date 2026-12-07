"""Tests that the context's settings in ``cluster.config`` are read with and without an explicit context (#947)."""
from __future__ import annotations

import ast
import contextlib
import io
import os
import socket
import tempfile
import unittest
from unittest import mock

from bexhoma import clusters
from bexhoma.cluster.api import ClusterApi
from bexhoma.cluster.components import ClusterComponents
from bexhoma.cluster.exec import ClusterExec
from bexhoma.clusters import Kubernetes
from bexhoma.experiments.main_loop import MainLoop
from bexhoma.experiments.results import ResultStore

__all__ = []

_REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

CONTEXTS = {
    'current': {'namespace': 'ns-current', 'port': 9091, 'service_sut': '{service}.{namespace}.svc.cluster.local'},
    'other': {'namespace': 'ns-other', 'port': 9092, 'service_sut': '{service}.{namespace}.svc.cluster.local',
              'storage_classes': ['nvme']},
    'incomplete': {'service_sut': '{service}.{namespace}.svc.cluster.local'},
}


class ContextConfigTest(unittest.TestCase):
    """``Kubernetes(clusterconfig, context=...)`` takes the settings of that context."""

    def setUp(self) -> None:
        with open(os.path.join(_REPO, 'k8s-cluster.config'), encoding='utf-8') as f:
            config = ast.literal_eval(f.read())
        config['credentials']['k8s']['appname'] = 'app-test'
        config['credentials']['k8s']['context'] = CONTEXTS
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.clusterconfig = os.path.join(folder.name, 'cluster.config')
        with open(self.clusterconfig, 'w', encoding='utf-8') as f:
            f.write(repr(config))
        current = mock.patch.object(clusters.kubernetes_config, 'list_kube_config_contexts',
                                    return_value=([], {'name': 'current'}))
        current.start()
        self.addCleanup(current.stop)

    def cluster(self, context=None) -> tuple[Kubernetes, str]:
        """Build the cluster without connecting; return it and what it printed."""
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            cluster = Kubernetes(self.clusterconfig, context=context, connect=False)
        return cluster, out.getvalue()

    def test_explicit_context(self) -> None:
        cluster, out = self.cluster('other')
        self.assertEqual(cluster.context, 'other')
        self.assertEqual(cluster.namespace, 'ns-other')
        self.assertEqual(cluster.port, 9092)
        self.assertEqual(cluster.appname, 'app-test')
        self.assertEqual(cluster.storage_classes, ['nvme'])
        self.assertEqual(cluster.contextdata, CONTEXTS['other'])
        self.assertNotIn('WARN', out)

    def test_current_context(self) -> None:
        cluster, out = self.cluster()
        self.assertEqual(cluster.context, 'current')
        self.assertEqual(cluster.namespace, 'ns-current')
        self.assertEqual(cluster.port, 9091)
        self.assertEqual(cluster.appname, 'app-test')
        self.assertEqual(cluster.storage_classes, [])
        self.assertNotIn('WARN', out)

    def test_context_missing_in_config(self) -> None:
        cluster, out = self.cluster('unknown')
        self.assertEqual(cluster.context, 'unknown')
        self.assertEqual(cluster.contextdata, {})
        self.assertEqual(cluster.port, 9091)
        self.assertEqual(cluster.namespace, 'bexhoma')
        self.assertIn('context unknown not found', out)

    def test_context_without_port_and_namespace(self) -> None:
        cluster, out = self.cluster('incomplete')
        self.assertEqual(cluster.port, 9091)
        self.assertEqual(cluster.namespace, 'bexhoma')
        self.assertIn("has no 'port'", out)
        self.assertIn("has no 'namespace'", out)

    def test_no_kubeconfig(self) -> None:
        error = clusters.kubernetes_config.ConfigException('Invalid kube-config file. No configuration found.')
        with mock.patch.object(clusters.kubernetes_config, 'list_kube_config_contexts', side_effect=error):
            cluster, out = self.cluster()
        self.assertIsNone(cluster.context)
        self.assertEqual(cluster.contextdata, {})
        self.assertIn('No current Kubernetes context found in kubeconfig', out)

    def test_no_experiment_state(self) -> None:
        """The experiment owns its state; the cluster keeps only the code its log archive writes under (#1015)."""
        cluster, _ = self.cluster('other')
        for name in ('set_queryfile', 'set_experiments_configfolder', 'set_workload', 'set_query_management',
                     'set_connection_management', 'set_resources', 'set_ddl_parameters', 'set_experiment',
                     'set_experiments', 'log_experiment', 'add_experiment'):
            with self.subTest(method=name):
                self.assertFalse(hasattr(Kubernetes, name))
        for name in ('queryfile', 'experiments_configfolder', 'workload', 'query_management',
                     'connection_management', 'resources', 'ddl_parameters', 'experiments', 'benchmark',
                     'instance', 'volume', 'docker', 'initscript'):
            with self.subTest(attribute=name):
                self.assertFalse(hasattr(cluster, name))
        self.assertFalse(hasattr(cluster, 'code'))
        self.assertIsNone(cluster.archive.code)
        cluster.archive.set_code('42')
        self.assertEqual(cluster.archive.code, '42')
        # the catalog of the cluster configuration stays
        self.assertIn('PostgreSQL', cluster.dockers)
        self.assertIn('tpch', cluster.volumes)


class PortForwardTest(unittest.TestCase):
    """The context's ``port`` is the local base port, the remote port is ``port-dbms`` (#946)."""

    def test_first_free_port(self) -> None:
        # bind is mocked: a real busy port's neighbour may be taken by another process on the runner
        busy = 9091
        tried = []

        def bind(sock, address):
            tried.append(address[1])
            if address[1] == busy:
                raise OSError('in use')
        with mock.patch.object(socket.socket, 'bind', bind):
            self.assertEqual(ClusterComponents.find_free_local_port(busy), busy + 1)
        self.assertEqual(tried, [busy, busy + 1])

    def test_no_free_port(self) -> None:
        with mock.patch.object(socket.socket, 'bind', side_effect=OSError):
            self.assertIsNone(ClusterComponents.find_free_local_port(9091, tries=3))

    def test_forward_sut_port(self) -> None:
        cluster = Kubernetes.__new__(Kubernetes)
        cluster.exec = ClusterExec(cluster)
        cluster.api = ClusterApi(cluster)
        cluster.port = 9191
        cluster.api.get_services = mock.Mock(return_value=['bexhoma-sut-pg-1'])
        cluster.exec._port_forward = mock.Mock(return_value=True)
        cluster.components = ClusterComponents(cluster)
        with mock.patch.object(ClusterComponents, 'find_free_local_port', return_value=9192) as free, \
                contextlib.redirect_stdout(io.StringIO()) as out:
            cluster.components.forward_sut_port(experiment='1', configuration='pg')
        free.assert_called_once_with(9191)
        cluster.exec._port_forward.assert_called_once_with('port-forward svc/bexhoma-sut-pg-1 9192:port-dbms --address 0.0.0.0')
        self.assertIn('localhost:9192', out.getvalue())

    def test_summary_command(self) -> None:
        from bexhoma.experiments.base import ExperimentBase
        experiment = ExperimentBase.__new__(ExperimentBase)
        experiment.results = ResultStore(experiment)
        experiment.main_loop = MainLoop(experiment)
        experiment.cluster = mock.Mock(context='other', port=9092)
        self.assertEqual(experiment.generate_port_forward('bexhoma-sut-pg-1'),
                         'kubectl --context other port-forward service/bexhoma-sut-pg-1 9092:port-dbms')


if __name__ == '__main__':
    unittest.main()
