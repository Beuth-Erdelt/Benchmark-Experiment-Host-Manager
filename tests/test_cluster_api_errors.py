"""Tests of the status lines and retry bounds for failed cluster calls."""
from __future__ import annotations

import ast
import contextlib
import io
import subprocess
import unittest
from pathlib import Path
from unittest import mock

from kubernetes.client.rest import ApiException

from bexhoma import clusters
from bexhoma.clusters import ClusterUnreachable, Kubernetes

__all__ = []


def _bare_cluster() -> Kubernetes:
    """Build a cluster object without reading a config or contacting a cluster."""
    cluster = Kubernetes.__new__(Kubernetes)
    cluster.context = 'test'
    cluster.namespace = 'benchmarks'
    cluster.appname = 'bexhoma'
    cluster.logger = mock.Mock()
    cluster.cluster_access = mock.Mock()
    cluster.wait = mock.Mock()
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
        failure = subprocess.CalledProcessError(1, 'kubectl', output=b'', stderr=output)
        with mock.patch.object(clusters.subprocess, 'run', side_effect=failure):
            result, printed = _printed(cluster.kubectl, 'delete pod x')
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
                _printed(cluster.get_pvc)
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
            result, _ = _printed(cluster.get_pvc)
        self.assertEqual(result, [])
        self.assertEqual(cluster.cluster_access.call_count, 5)
        self.assertEqual(clusters._api_retry_deadlines(), {})

    def test_not_found_is_an_answer(self) -> None:
        """A 404 is returned without a new access token or a message."""
        cluster = _bare_cluster()
        cluster.v1batches = mock.Mock()
        cluster.v1batches.read_namespaced_job_status.side_effect = (
            ApiException(status=404, reason='Not Found'))
        result, printed = _printed(cluster.get_job_failed, 'job')
        self.assertFalse(result)
        self.assertEqual(printed, '')
        cluster.cluster_access.assert_not_called()

    def test_every_retrying_handler_is_bounded(self) -> None:
        """A handler calling itself again after an error must be decorated."""
        tree = ast.parse(Path(clusters.__file__).read_text(encoding='utf-8'))
        unbounded = []
        for cls in (node for node in tree.body if isinstance(node, ast.ClassDef)):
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


if __name__ == '__main__':
    unittest.main()
