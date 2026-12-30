"""Tests that a temporarily unreachable cluster is waited out, not fatal."""
from __future__ import annotations

import http.server
import socket
import subprocess
import threading
import unittest
from unittest import mock

import kubernetes.client as kubernetes_client

from bexhoma import clusters
from bexhoma.cluster import exec as exec_module
from bexhoma.cluster import process
from bexhoma.cluster.api import ClusterApi
from bexhoma.cluster.exec import ClusterExec
from bexhoma.cluster.process import is_cluster_connection_error
from bexhoma.clusters import Kubernetes

__all__ = []

#: kubectl output captured from a real call against a closed port; the OS
#: explanation after the colon is localized.
UNREACHABLE_OUTPUT = (
    'E0925 10:50:05.806342   37340 memcache.go:265] "Unhandled Error" '
    'err="couldn\'t get current server API group list"\n'
    'Unable to connect to the server: dial tcp 127.0.0.1:1: connectex: '
    'Es konnte keine Verbindung hergestellt werden.\n'
)
INTERRUPTED_OUTPUT = 'error: context deadline exceeded\n'
EMPTY_POD_LIST = b'{"kind": "PodList", "apiVersion": "v1", "metadata": {}, "items": []}'
#: How often a test server checks for shutdown; the default of 0.5 s made every
#: test that stops one wait that long.
_POLL_SECONDS = 0.01


def _bare_cluster() -> Kubernetes:
    """Build a cluster object without reading a config or contacting a cluster."""
    cluster = Kubernetes.__new__(Kubernetes)
    cluster.exec = ClusterExec(cluster)
    cluster.api = ClusterApi(cluster)
    cluster.context = 'test'
    cluster.namespace = 'benchmarks'
    cluster.appname = 'bexhoma'
    cluster.logger = mock.Mock()
    return cluster


def _completed_exec(stdout: str, stderr: str) -> mock.Mock:
    """Build a fake ``kubectl exec`` process with the given output."""
    process = mock.Mock()
    process.communicate.return_value = (stdout.encode(), stderr.encode())
    return process


def _ended(returncode: int = 0, stdout: bytes = b'', stderr: bytes = b'') -> subprocess.CompletedProcess:
    """An ended kubectl process."""
    return subprocess.CompletedProcess('kubectl', returncode, stdout, stderr)


class _EmptyPodListHandler(http.server.BaseHTTPRequestHandler):
    """Answer every GET like an API server with no pods."""

    def do_GET(self) -> None:
        """Return an empty pod list."""
        self.send_response(200)
        self.send_header('Content-Type', 'application/json')
        self.send_header('Content-Length', str(len(EMPTY_POD_LIST)))
        self.end_headers()
        self.wfile.write(EMPTY_POD_LIST)

    def log_message(self, *_) -> None:
        """Keep test output quiet."""


class ClusterOutageTest(unittest.TestCase):
    """Verify each path to the cluster survives a temporary outage."""

    def test_connection_errors_are_told_apart_from_command_errors(self) -> None:
        """Only kubectl's own connection messages may trigger a retry."""
        self.assertTrue(is_cluster_connection_error(UNREACHABLE_OUTPUT))
        self.assertTrue(is_cluster_connection_error(INTERRUPTED_OUTPUT))
        self.assertFalse(is_cluster_connection_error(
            INTERRUPTED_OUTPUT, include_interrupted=False))
        self.assertTrue(is_cluster_connection_error(
            UNREACHABLE_OUTPUT, include_interrupted=False))
        # A database refusing connections inside the pod is not a cluster outage.
        self.assertFalse(is_cluster_connection_error(
            'psql: error: connection to server failed: Connection refused\n'))
        self.assertFalse(is_cluster_connection_error(
            'Error from server (NotFound): pods "x" not found\n'))
        # A flaky VPN makes the API server reject requests the account may make;
        # the rejection happens before the command runs, so it is always retried.
        self.assertTrue(is_cluster_connection_error(
            'Error from server (Forbidden): pods "bexhoma-benchmarker-x" is forbidden: '
            'User "keycloak:perdelt" cannot get resource "pods" in API group "" '
            'in the namespace "perdelt"\n', include_interrupted=False))
        # create -f fails validating the manifest before sending anything.
        self.assertTrue(is_cluster_connection_error(
            'error: error validating "D:/data/benchmarks/1790573665/'
            'deploymenttemplate-bexhoma-dashboard.yml": error validating data: '
            'failed to download openapi: unknown; if you choose to ignore these '
            'errors, turn validation off with --validate=false\n',
            include_interrupted=False))

    def test_api_query_waits_until_the_api_server_is_back(self) -> None:
        """A pod query during an outage must return once the server answers."""
        with socket.socket() as probe:
            probe.bind(('127.0.0.1', 0))
            port = probe.getsockname()[1]
        backoffs = []

        def pause_then_recover(seconds: float) -> None:
            """Record the backoff and bring the server up on the second pause."""
            backoffs.append(seconds)
            if len(backoffs) == 2:
                # Created only now: constructing the server already accepts
                # connections, which would hang a request nobody answers.
                server = http.server.HTTPServer(('127.0.0.1', port), _EmptyPodListHandler)
                threading.Thread(target=server.serve_forever, args=(_POLL_SECONDS,), daemon=True).start()
                self.addCleanup(server.server_close)
                self.addCleanup(server.shutdown)

        def point_at_local_server(context=None, client_configuration=None) -> None:
            """Stand in for kubeconfig loading."""
            client_configuration.host = f'http://127.0.0.1:{port}'

        cluster = _bare_cluster()
        with mock.patch.object(clusters.kubernetes_config, 'load_kube_config',
                               side_effect=point_at_local_server):
            cluster.v1core = kubernetes_client.CoreV1Api(api_client=cluster._new_api_client())
        with mock.patch('urllib3.util.retry.time.sleep', side_effect=pause_then_recover):
            self.assertEqual(cluster.api.get_pods(component='sut'), [])
        self.assertEqual(backoffs, [2, 4])

    def test_api_query_waits_out_an_outage_longer_than_the_retries(self) -> None:
        """#986: once the client's retries are spent, the query asks again instead of crashing."""
        with socket.socket() as probe:
            probe.bind(('127.0.0.1', 0))
            port = probe.getsockname()[1]
        started = []

        def recover(seconds: float) -> None:
            """The handler's pause before asking again: bring the server up."""
            if not started:
                server = http.server.HTTPServer(('127.0.0.1', port), _EmptyPodListHandler)
                threading.Thread(target=server.serve_forever, args=(_POLL_SECONDS,), daemon=True).start()
                self.addCleanup(server.server_close)
                self.addCleanup(server.shutdown)
                started.append(seconds)

        def point_at_local_server(context=None, client_configuration=None) -> None:
            """Stand in for kubeconfig loading."""
            if client_configuration is not None:
                client_configuration.host = f'http://127.0.0.1:{port}'

        cluster = _bare_cluster()
        cluster.wait = recover
        with mock.patch.object(clusters.kubernetes_config, 'load_kube_config', side_effect=point_at_local_server), \
                mock.patch.object(clusters, 'CLUSTER_API_RETRIES', 1), \
                mock.patch('urllib3.util.retry.time.sleep'), \
                mock.patch('builtins.print') as printed:
            cluster.v1core = kubernetes_client.CoreV1Api(api_client=cluster._new_api_client())
            self.assertEqual(cluster.api.get_pods(component='sut'), [])
        self.assertEqual(started, [2])
        self.assertTrue(any('retries spent' in str(call) for call in printed.call_args_list))

    def _server_cutting_first_answers(self, cut: int):
        """A local API server that cuts the body of its first ``cut`` answers, then answers in full."""
        requests = []

        class CutBodyHandler(_EmptyPodListHandler):
            """Promise the whole pod list, send part of it and close the connection."""

            def do_GET(self) -> None:
                requests.append(self.path)
                if len(requests) > cut:
                    super().do_GET()
                    return
                self.send_response(200)
                self.send_header('Content-Type', 'application/json')
                self.send_header('Content-Length', str(len(EMPTY_POD_LIST)))
                self.end_headers()
                self.wfile.write(EMPTY_POD_LIST[:10])
                self.wfile.flush()
                self.close_connection = True

            def do_POST(self) -> None:
                self.rfile.read(int(self.headers.get('Content-Length', 0)))
                self.do_GET()

        server = http.server.ThreadingHTTPServer(('127.0.0.1', 0), CutBodyHandler)
        server.daemon_threads = True
        threading.Thread(target=server.serve_forever, args=(_POLL_SECONDS,), daemon=True).start()
        self.addCleanup(server.server_close)
        self.addCleanup(server.shutdown)
        return server, requests

    def _cluster_at(self, port: int) -> Kubernetes:
        def point_at_local_server(context=None, client_configuration=None) -> None:
            if client_configuration is not None:
                client_configuration.host = f'http://127.0.0.1:{port}'

        cluster = _bare_cluster()
        cluster.wait = lambda seconds: None
        patcher = mock.patch.object(clusters.kubernetes_config, 'load_kube_config', side_effect=point_at_local_server)
        patcher.start()
        self.addCleanup(patcher.stop)
        cluster.v1core = kubernetes_client.CoreV1Api(api_client=cluster._new_api_client())
        return cluster

    def test_api_query_asks_again_when_the_answer_is_cut_off(self) -> None:
        """1795897394: a connection reset while the pod list was read must not end the experiment."""
        server, requests = self._server_cutting_first_answers(cut=1)
        cluster = self._cluster_at(server.server_port)
        with mock.patch('builtins.print') as printed:
            self.assertEqual(cluster.api.get_pods(component='sut'), [])
        self.assertEqual(len(requests), 2)
        self.assertTrue(any('broken while reading the answer of GET' in str(call) for call in printed.call_args_list))

    def test_a_cut_off_answer_of_a_post_is_not_asked_again(self) -> None:
        """A POST whose answer is cut off may have been applied: the error is raised, not retried."""
        server, _ = self._server_cutting_first_answers(cut=1)
        cluster = self._cluster_at(server.server_port)
        rest = cluster.v1core.api_client.rest_client
        with self.assertRaises(clusters.ProtocolError):
            rest.request('POST', f'http://127.0.0.1:{server.server_port}/api/v1/namespaces/x/secrets',
                         body={}, headers={'Content-Type': 'application/json'})

    def test_spent_retries_are_an_api_exception_with_status_0(self) -> None:
        """Handlers that take 404 as 'does not exist' must not read an outage as an answer."""
        error = clusters.ClusterUnreachable('connection refused')
        self.assertIsInstance(error, clusters.ApiException)
        self.assertEqual(error.status, 0)
        self.assertIn('cluster unreachable', str(error))

    def test_call_api_falls_back_to_kubectl_when_unreachable(self) -> None:
        cluster = _bare_cluster()
        cluster.v1core = mock.Mock()
        call = mock.Mock(side_effect=clusters.ClusterUnreachable('refused'))
        with mock.patch('builtins.print'):
            self.assertIs(cluster.api._call_api('x', call), clusters.API_NOT_CALLED)
        self.assertEqual(call.call_count, 1)

    def test_api_query_retries_a_request_nobody_answers(self) -> None:
        """A connection the server accepts but never answers must not block the query."""
        requests = []
        release = threading.Event()
        self.addCleanup(release.set)

        class FirstRequestHangsHandler(_EmptyPodListHandler):
            """Leave the first request unanswered, like a hung API server backend."""

            def do_GET(self) -> None:
                requests.append(self.path)
                if len(requests) == 1:
                    release.wait()
                    return
                super().do_GET()

        server = http.server.ThreadingHTTPServer(('127.0.0.1', 0), FirstRequestHangsHandler)
        server.daemon_threads = True
        threading.Thread(target=server.serve_forever, args=(_POLL_SECONDS,), daemon=True).start()
        self.addCleanup(server.server_close)
        self.addCleanup(server.shutdown)

        def point_at_local_server(context=None, client_configuration=None) -> None:
            """Stand in for kubeconfig loading."""
            client_configuration.host = f'http://127.0.0.1:{server.server_port}'

        cluster = _bare_cluster()
        with mock.patch.object(clusters.kubernetes_config, 'load_kube_config',
                               side_effect=point_at_local_server), \
                mock.patch.object(clusters, 'CLUSTER_API_TIMEOUT_SECONDS', (1, 0.2)):
            cluster.v1core = kubernetes_client.CoreV1Api(api_client=cluster._new_api_client())
            with mock.patch('urllib3.util.retry.time.sleep'):
                self.assertEqual(cluster.api.get_pods(component='sut'), [])
        self.assertEqual(len(requests), 2)

    def test_kubectl_retries_until_the_cluster_is_back(self) -> None:
        """A kubectl command must be repeated until the cluster answers."""
        cluster = _bare_cluster()
        outage = _ended(1, stderr=UNREACHABLE_OUTPUT.encode())
        success = _ended(stdout=b'labelled')
        with (
            mock.patch.object(exec_module, 'run_process',
                              side_effect=[outage, outage, success]) as run,
            mock.patch.object(clusters.time, 'sleep') as pause,
        ):
            self.assertEqual(cluster.exec.kubectl('label pod x a=b --overwrite'), 'labelled')
        self.assertEqual(run.call_count, 3)
        self.assertEqual(pause.call_count, 2)

    def test_kubectl_gives_up_once_the_budget_is_spent(self) -> None:
        """An outage longer than the budget must end in the old failure value."""
        cluster = _bare_cluster()
        outage = _ended(1, stderr=UNREACHABLE_OUTPUT.encode())
        clock = iter(range(0, 10_000, process.CLUSTER_OUTAGE_RETRY_SECONDS))
        with (
            mock.patch.object(exec_module, 'run_process', return_value=outage),
            mock.patch.object(clusters.time, 'sleep'),
            mock.patch.object(clusters.time, 'monotonic', side_effect=lambda: next(clock)),
        ):
            self.assertIsNone(cluster.exec.kubectl('get pods'))

    def test_create_whose_reply_was_lost_counts_as_created(self) -> None:
        """AlreadyExists on a retried create means the first attempt went through."""
        cluster = _bare_cluster()
        lost_reply = _ended(1, stderr=INTERRUPTED_OUTPUT.encode())
        exists = _ended(
            1, stderr=b'Error from server (AlreadyExists): jobs.batch "loader" already exists')
        with (
            mock.patch.object(exec_module, 'run_process',
                              side_effect=[lost_reply, exists]),
            mock.patch.object(clusters.time, 'sleep'),
        ):
            self.assertIsNotNone(cluster.exec.kubectl('create -f job.yml'))

    def test_pod_command_retries_until_the_cluster_is_back(self) -> None:
        """A command inside a pod must be repeated until the cluster answers."""
        cluster = _bare_cluster()
        with (
            mock.patch.object(clusters.subprocess, 'Popen', side_effect=[
                _completed_exec('', UNREACHABLE_OUTPUT),
                _completed_exec('OK\n', ''),
            ]),
            mock.patch.object(clusters.time, 'sleep') as pause,
        ):
            _, stdout, _ = cluster.exec.execute_command_in_pod('redis-cli set k 1', pod='mq')
        self.assertEqual(stdout, 'OK\n')
        pause.assert_called_once()

    def test_pod_command_retries_when_the_host_refuses_to_start_kubectl(self) -> None:
        """A [WinError 5] while starting kubectl must not end the experiment."""
        cluster = _bare_cluster()
        with (
            mock.patch.object(clusters.subprocess, 'Popen', side_effect=[
                PermissionError(13, 'Zugriff verweigert'),
                _completed_exec('OK\n', ''),
            ]) as run,
            mock.patch.object(clusters.time, 'sleep') as pause,
        ):
            _, stdout, _ = cluster.exec.execute_command_in_pod('ls /results', pod='dashboard')
        self.assertEqual(stdout, 'OK\n')
        self.assertEqual(run.call_count, 2)
        pause.assert_called_once_with(process.PROCESS_START_RETRY_SECONDS)

    def test_kubectl_retries_when_the_host_refuses_to_start_it(self) -> None:
        """The same holds for kubectl() itself."""
        cluster = _bare_cluster()
        success = _ended(stdout=b'labelled')
        with (
            mock.patch.object(exec_module, 'run_process',
                              side_effect=[PermissionError(13, 'Zugriff verweigert'), success]) as run,
            mock.patch.object(clusters.time, 'sleep'),
        ):
            self.assertEqual(cluster.exec.kubectl('label pod x a=b --overwrite'), 'labelled')
        self.assertEqual(run.call_count, 2)

    def test_process_start_gives_up_after_the_attempts(self) -> None:
        """A host that keeps refusing must still raise, after the last attempt."""
        refused = PermissionError(13, 'Zugriff verweigert')
        with (
            mock.patch.object(clusters.subprocess, 'Popen', side_effect=refused) as run,
            mock.patch.object(clusters.time, 'sleep'),
        ):
            with self.assertRaises(PermissionError):
                process.start_process(clusters.subprocess.Popen, 'kubectl version')
        self.assertEqual(run.call_count, process.PROCESS_START_ATTEMPTS)

    def test_interrupted_command_that_is_unsafe_to_repeat_is_not_rerun(self) -> None:
        """A command that may have run must not be repeated when the caller forbids it."""
        cluster = _bare_cluster()
        with (
            mock.patch.object(clusters.subprocess, 'Popen', side_effect=[
                _completed_exec('', INTERRUPTED_OUTPUT),
            ]) as run,
            mock.patch.object(clusters.time, 'sleep') as pause,
        ):
            _, _, stderr = cluster.exec.execute_command_in_pod(
                'psql -f reset.sql', pod='sut', retry_interrupted=False)
        self.assertEqual(stderr, INTERRUPTED_OUTPUT)
        self.assertEqual(run.call_count, 1)
        pause.assert_not_called()


if __name__ == "__main__":
    unittest.main()
