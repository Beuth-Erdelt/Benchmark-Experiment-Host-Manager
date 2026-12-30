"""Tests of the status lines and retry bounds for failed cluster calls."""
from __future__ import annotations

import ast
import contextlib
import inspect
import io
import subprocess
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

from kubernetes.client.rest import ApiException

from bexhoma import clusters
from bexhoma.cluster import exec as exec_module
from bexhoma.cluster import process as process_module
from bexhoma.cluster.api import ClusterApi
from bexhoma.cluster.exec import ClusterExec
from bexhoma.cluster.jobs import ClusterJobs
from bexhoma.clusters import ClusterUnreachable, Kubernetes
from bexhoma.configurations.metrics import MetricsCollector

__all__ = []


def _bare_cluster() -> Kubernetes:
    """Build a cluster object without reading a config or contacting a cluster."""
    cluster = Kubernetes.__new__(Kubernetes)
    cluster.exec = ClusterExec(cluster)
    cluster.api = ClusterApi(cluster)
    cluster.context = 'test'
    cluster.namespace = 'benchmarks'
    cluster.appname = 'bexhoma'
    cluster.logger = mock.Mock()
    cluster.cluster_access = mock.Mock()
    cluster.wait = mock.Mock()
    cluster.jobs = ClusterJobs(cluster)
    return cluster


def _printed(function, *args, **kwargs) -> tuple:
    """Call ``function`` and return its result and what it printed."""
    output = io.StringIO()
    with contextlib.redirect_stdout(output):
        result = function(*args, **kwargs)
    return result, output.getvalue()


class StatusLineTest(unittest.TestCase):
    """A failed call prints one line in the usual 30-column format."""

    def test_api_error_is_one_line(self) -> None:
        """Status and reason are shown, headers and body only in the debug log."""
        cluster = _bare_cluster()
        error = ApiException(status=401, reason='Unauthorized')
        error.body = '{"kind":"Status","message":"Unauthorized"}'
        _, printed = _printed(
            cluster._report_api_error, 'list_namespaced_persistent_volume_claim', error)
        self.assertEqual(
            printed,
            '{:30s}: failure in connecting (401 Unauthorized) when calling '
            'list_namespaced_persistent_volume_claim, new access token\n'.format('Experiment'))
        self.assertIn('Unauthorized', str(cluster.logger.debug.call_args))

    def test_kubectl_error_shows_kubectl_message(self) -> None:
        """The first error line is shown, client warnings are skipped."""
        cluster = _bare_cluster()
        output = (b'Warning: Use tokens from the TokenRequest API\n'
                  b'Error from server (NotFound): pods "x" not found\n')
        failure = subprocess.CompletedProcess('kubectl', 1, b'', output)
        with mock.patch.object(exec_module, 'run_process', return_value=failure):
            result, printed = _printed(cluster.exec.kubectl, 'delete pod x')
        self.assertIsNone(result)
        self.assertEqual(
            printed,
            '{:30s}: kubectl failed (exit code 1: Error from server (NotFound): '
            'pods "x" not found) when calling delete pod x\n'.format('Experiment'))


class BoundedRetryTest(unittest.TestCase):
    """Handlers wait out an unreachable cluster, but no other error forever."""

    def test_persistent_error_is_raised_once_the_budget_is_spent(self) -> None:
        """A 401 that never goes away ends the call instead of hanging."""
        cluster = _bare_cluster()
        cluster.v1core = mock.Mock()
        cluster.v1core.list_namespaced_persistent_volume_claim.side_effect = (
            ApiException(status=401, reason='Unauthorized'))
        with mock.patch.object(clusters, 'CLUSTER_OUTAGE_BUDGET_SECONDS', 0):
            with self.assertRaises(ApiException) as raised:
                _printed(cluster.api.get_pvc)
        self.assertEqual(raised.exception.status, 401)
        self.assertEqual(clusters._api_retry_deadlines(), {})

    def test_unreachable_cluster_is_waited_out(self) -> None:
        """Status 0 keeps the handler asking, whatever the budget."""
        cluster = _bare_cluster()
        cluster.v1core = mock.Mock()
        reply = mock.Mock(items=[])
        cluster.v1core.list_namespaced_persistent_volume_claim.side_effect = (
            [ClusterUnreachable('timeout')] * 5 + [reply])
        with mock.patch.object(clusters, 'CLUSTER_OUTAGE_BUDGET_SECONDS', 0):
            result, _ = _printed(cluster.api.get_pvc)
        self.assertEqual(result, [])
        self.assertEqual(cluster.cluster_access.call_count, 5)
        self.assertEqual(clusters._api_retry_deadlines(), {})

    def test_deleting_what_is_gone_is_a_success(self) -> None:
        """A 404 on deleting a StatefulSet or Service is not retried."""
        gone = ApiException(status=404, reason='Not Found')
        for method, client, call in (
                ('delete_stateful_set', 'v1apps', 'delete_namespaced_stateful_set'),
                ('delete_service', 'v1core', 'delete_namespaced_service')):
            with self.subTest(method):
                cluster = _bare_cluster()
                setattr(cluster, client, mock.Mock())
                request = getattr(getattr(cluster, client), call)
                request.side_effect = gone
                _, printed = _printed(getattr(cluster, method), 'x')
                self.assertEqual(printed, '')
                request.assert_called_once()
                cluster.cluster_access.assert_not_called()

    def test_get_pvc_keeps_the_name_on_a_retry(self) -> None:
        """The filter by name survives a failed request."""
        cluster = _bare_cluster()
        cluster.v1core = mock.Mock()
        items = [mock.Mock(), mock.Mock()]
        items[0].metadata.name, items[1].metadata.name = 'a', 'b'
        cluster.v1core.list_namespaced_persistent_volume_claim.side_effect = [
            ApiException(status=500, reason='Internal'), mock.Mock(items=items)]
        result, _ = _printed(cluster.api.get_pvc, pvc='a')
        self.assertEqual(result, ['a'])

    def test_missing_manifest_raises(self) -> None:
        """A missing template is an error, not a clean end of the program."""
        with self.assertRaisesRegex(FileNotFoundError, 'no-such.yml'):
            _bare_cluster().create_object_from_file('k8s/no-such.yml')

    def test_not_found_is_an_answer(self) -> None:
        """A 404 is returned without a new access token or a message."""
        cluster = _bare_cluster()
        cluster.v1batches = mock.Mock()
        cluster.v1batches.read_namespaced_job_status.side_effect = (
            ApiException(status=404, reason='Not Found'))
        result, printed = _printed(cluster.jobs.get_job_failed, 'job')
        self.assertFalse(result)
        self.assertEqual(printed, '')
        cluster.cluster_access.assert_not_called()

    def test_every_retrying_handler_is_bounded(self) -> None:
        """A handler calling itself again after an error must be decorated."""
        unbounded = []
        sources = [Path(clusters.__file__)] + sorted(Path(clusters.__file__).with_name('cluster').glob('*.py'))
        classes = [node for source in sources for node in ast.parse(source.read_text(encoding='utf-8')).body
                   if isinstance(node, ast.ClassDef)]
        for cls in classes:
            for function in (node for node in cls.body if isinstance(node, ast.FunctionDef)):
                retries = any(
                    isinstance(call, ast.Call) and isinstance(call.func, ast.Attribute)
                    and call.func.attr == function.name
                    for handler in ast.walk(function) if isinstance(handler, ast.ExceptHandler)
                    for call in ast.walk(handler))
                decorated = any(
                    isinstance(decorator, ast.Name) and decorator.id == 'bounded_api_retry'
                    for decorator in function.decorator_list)
                if retries and not decorated:
                    unbounded.append(f'{cls.name}.{function.name}')
        self.assertEqual(unbounded, [])


class _FlakyClient:
    """A Kubernetes API client whose first call fails with a 500, later calls answer."""

    def __init__(self) -> None:
        self.calls = []

    def __getattr__(self, name):
        def call(*args, **kwargs):
            self.calls.append(name)
            if len(self.calls) == 1:
                raise ApiException(status=500, reason='Internal Server Error')
            reply = mock.MagicMock(items=[])
            reply.status.succeeded = reply.status.failed = None
            return reply
        return call


#: Where the handlers are: ``Kubernetes`` itself and its components (attribute of the cluster object).
_HANDLER_OWNERS = {'': Kubernetes, 'api': ClusterApi, 'jobs': ClusterJobs}


def _bounded_handlers() -> list:
    """``(component, name)`` of the methods decorated with :func:`clusters.bounded_api_retry`."""
    wrapper_code = clusters.bounded_api_retry(lambda self: None).__code__
    return sorted(
        (owner, name) for owner, cls in _HANDLER_OWNERS.items() for name, member in vars(cls).items()
        if getattr(member, '__code__', None) is wrapper_code)


class HandlerRetryTest(unittest.TestCase):
    """Every bounded handler retries once after an error with a new access token."""

    def test_each_handler_retries_after_an_error(self) -> None:
        """One 500 leads to a new access token and a second call that is answered."""
        handlers = _bounded_handlers()
        self.assertGreater(len(handlers), 20)
        for owner, name in handlers:
            with self.subTest(handler=f'{owner}.{name}' if owner else name):
                cluster = _bare_cluster()
                client = _FlakyClient()
                for attribute in ('v1core', 'v1apps', 'v1batches', 'v1beta', 'v1storage'):
                    setattr(cluster, attribute, client)
                cluster.exec.kubectl = mock.Mock(return_value='')
                method = getattr(getattr(cluster, owner) if owner else cluster, name)
                parameters = inspect.signature(method).parameters.values()
                # required parameters, and names without which a handler returns early
                kwargs = {parameter.name: 'x' for parameter in parameters
                          if parameter.default is inspect.Parameter.empty
                          or parameter.name in ('jobname', 'stateful_set')}
                _, printed = _printed(method, **kwargs)
                self.assertGreaterEqual(len(client.calls), 2)
                cluster.cluster_access.assert_called_once()
                self.assertIn('500 Internal Server Error', printed)
                self.assertIn('new access token', printed)
                self.assertEqual(clusters._api_retry_deadlines(), {})


class FailedWriteTest(unittest.TestCase):
    """Writes that fail report one line and return ``False``."""

    def _cluster(self) -> Kubernetes:
        cluster = _bare_cluster()
        cluster.v1core = mock.Mock()
        return cluster

    def test_delete_pvc(self) -> None:
        cluster = self._cluster()
        cluster.v1core.delete_namespaced_persistent_volume_claim.side_effect = ApiException(status=500)
        result, printed = _printed(cluster.delete_pvc, 'pvc')
        self.assertFalse(result)
        self.assertIn('delete_namespaced_persistent_volume_claim', printed)

    def test_apply_secret_create_fails(self) -> None:
        cluster = self._cluster()
        cluster.v1core.create_namespaced_secret.side_effect = ApiException(status=403)
        with self.assertRaisesRegex(RuntimeError, 'Secret s could not be written .create_namespaced_secret: 403'):
            _printed(cluster.apply_secret, {'metadata': {'name': 's'}})
        self.assertEqual(cluster.v1core.create_namespaced_secret.call_count, clusters.SECRET_ATTEMPTS)
        cluster.v1core.replace_namespaced_secret.assert_not_called()

    def test_apply_secret_replace_fails(self) -> None:
        cluster = self._cluster()
        cluster.v1core.create_namespaced_secret.side_effect = ApiException(status=409)
        cluster.v1core.replace_namespaced_secret.side_effect = ApiException(status=500)
        with self.assertRaisesRegex(RuntimeError, 'replace_namespaced_secret: 500'):
            _printed(cluster.apply_secret, {'metadata': {'name': 's'}})

    def test_apply_secret_is_sent_again_with_a_new_token(self) -> None:
        cluster = self._cluster()
        cluster.v1core.create_namespaced_secret.side_effect = [ApiException(status=401), None]
        _printed(cluster.apply_secret, {'metadata': {'name': 's'}})
        self.assertEqual(cluster.v1core.create_namespaced_secret.call_count, 2)
        cluster.cluster_access.assert_called_once()

    def test_delete_secret(self) -> None:
        cluster = self._cluster()
        cluster.v1core.delete_namespaced_secret.side_effect = ApiException(status=500)
        result, printed = _printed(cluster.delete_secret, 's')
        self.assertFalse(result)
        self.assertIn('delete_namespaced_secret', printed)


class KubectlFailureTest(unittest.TestCase):
    """Failed kubectl calls print one status line."""

    def test_timeout_gives_up_when_the_budget_is_spent(self) -> None:
        cluster = _bare_cluster()
        timeout = subprocess.TimeoutExpired('kubectl', 1)
        with mock.patch.object(exec_module, 'run_process', side_effect=timeout), \
                mock.patch.object(process_module, 'wait_for_cluster', return_value=False):
            result, printed = _printed(cluster.exec.kubectl, 'get pods')
        self.assertIsNone(result)
        self.assertIn('kubectl failed (timed out after', printed)

    def test_unauthorized_is_retried_with_a_new_token(self) -> None:
        cluster = _bare_cluster()
        failure = subprocess.CompletedProcess(
            'kubectl', 1, b'', b'error: You must be logged in (Unauthorized)\n')
        answer = subprocess.CompletedProcess('kubectl', 0, b'pod-1\n', b'')
        with mock.patch.object(exec_module, 'run_process', side_effect=[failure, answer]):
            result, printed = _printed(cluster.exec.kubectl, 'get pods')
        self.assertEqual(result, 'pod-1\n')
        cluster.cluster_access.assert_called_once()
        self.assertIn('failure in connecting (Unauthorized) when calling kubectl', printed)

    def test_unexpected_error(self) -> None:
        cluster = _bare_cluster()
        with mock.patch.object(exec_module, 'run_process', side_effect=OSError('broken')):
            result, printed = _printed(cluster.exec.kubectl, 'get pods')
        self.assertIsNone(result)
        self.assertIn('kubectl failed (OSError: broken)', printed)

    def test_exec_output_not_utf8(self) -> None:
        cluster = _bare_cluster()
        process = mock.Mock()
        process.communicate.return_value = (b'Gr\xf6sse', b'')
        with mock.patch.object(clusters.subprocess, 'Popen', return_value=process):
            result, _ = _printed(cluster.exec.execute_command_in_pod, 'ls', pod='p')
        self.assertEqual(result, ('', 'Gr\ufffdsse', ''))

    def test_endpoints_without_api_and_kubectl(self) -> None:
        cluster = _bare_cluster()
        cluster.v1core = mock.Mock()
        cluster.v1core.read_namespaced_endpoints.side_effect = ClusterUnreachable('timeout')
        cluster.exec.kubectl = mock.Mock(return_value=None)
        result, printed = _printed(cluster.api.get_service_endpoints, 'svc')
        self.assertEqual(result, [])
        self.assertIn('failure in reading endpoints of svc', printed)

class ApplicationMetricsTest(unittest.TestCase):
    """Application metrics of a type the cluster config does not know."""

    def test_unknown_type_is_printed(self) -> None:
        """The message names the type and loading of the others goes on."""
        config = SimpleNamespace(
            configuration='PG-1', dockertemplate={'monitor': {'sut': {'metrics': 'unknown'}}})
        metrics = MetricsCollector.__new__(MetricsCollector)
        metrics._config = config
        target = {'host': '', 'gpuid': '', 'schema': '', 'database': ''}
        _, printed = _printed(metrics._add_application_metrics, {}, {}, target, {}, {})
        self.assertIn('application metrics of type unknown not found!', printed)


class ConnectTest(unittest.TestCase):
    """The first connection."""

    def test_reason_is_printed(self) -> None:
        cluster = _bare_cluster()
        del cluster.cluster_access
        with mock.patch.object(clusters.kubernetes_config, 'load_kube_config', side_effect=OSError('no kubeconfig')):
            _, printed = _printed(cluster.cluster_access)
        self.assertEqual(printed, 'WARN: Could not connect to Kubernetes (context test): OSError: no kubeconfig\n')


if __name__ == '__main__':
    unittest.main()
