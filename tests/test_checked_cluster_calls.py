"""
Tests for kubectl and eksctl calls that must work (#1003, step 4 of dev/plan-quality-audit.md section 3).

``Kubernetes.kubectl()`` returns ``None`` for every failure, and some callers
did not look: a ``create -f`` that kubectl rejected was logged as "run", a
cleanup ``delete`` that failed left objects in the cluster unnoticed, and
unreadable restart counts read as "no restarts". Now such calls go through
``kubectl_checked()``: a failure is printed and becomes a failed test of the
summary.

Authors: Patrick K. Erdelt
Copyright (C) 2026 Patrick K. Erdelt
SPDX-License-Identifier: AGPL-3.0-or-later
See LICENSE for details.
"""
import contextlib
import io
import os
import subprocess
import tempfile
import unittest
from unittest import mock

from bexhoma import clusters
from bexhoma.cluster.api import ClusterApi
from bexhoma.cluster.archive import ClusterArchive
from bexhoma.cluster import exec as exec_module
from bexhoma.cluster.exec import ClusterExec
from bexhoma.cluster.process import KubectlResult
from bexhoma.clusters import AWS, Kubernetes

from .test_cluster_outage import _bare_cluster


def _rejected(stderr: str, returncode: int = 1) -> subprocess.CompletedProcess:
    return subprocess.CompletedProcess('kubectl', returncode, b'', stderr.encode())


class KubectlResultTest(unittest.TestCase):

    def run_with(self, *outcomes):
        cluster = _bare_cluster()
        with mock.patch.object(exec_module, 'run_process', side_effect=list(outcomes)), \
                mock.patch.object(clusters.time, 'sleep'), contextlib.redirect_stdout(io.StringIO()):
            return cluster, cluster.exec.kubectl_result('get pods')

    def test_success(self):
        _, result = self.run_with(mock.Mock(stdout=b'pod-1', stderr=b'', returncode=0))
        self.assertEqual(result, KubectlResult(True, 'pod-1', '', 0))

    def test_failure_keeps_stderr(self):
        _, result = self.run_with(_rejected('error: unknown flag: --bad', 1))
        self.assertFalse(result.ok)
        self.assertEqual(result.returncode, 1)
        self.assertIn('unknown flag', result.stderr)

    def test_kubectl_keeps_returning_none(self):
        cluster = _bare_cluster()
        with mock.patch.object(exec_module, 'run_process', return_value=_rejected('error: bad', 1)), \
                contextlib.redirect_stdout(io.StringIO()):
            self.assertIsNone(cluster.exec.kubectl('get pods'))


class KubectlCheckedTest(unittest.TestCase):

    def check(self, result, missing_ok=False):
        cluster = _bare_cluster()
        cluster.calls_failed = []
        cluster.exec.kubectl_result = mock.Mock(return_value=result)
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            ok = cluster.exec.kubectl_checked('delete all -l experiment=42', missing_ok=missing_ok)
        return cluster, ok, out.getvalue()

    def test_success(self):
        cluster, ok, out = self.check(KubectlResult(True, 'deleted', '', 0))
        self.assertTrue(ok)
        self.assertEqual(cluster.calls_failed, [])

    def test_failure_is_recorded(self):
        cluster, ok, out = self.check(KubectlResult(False, '', 'Error from server (Forbidden): nope', 1))
        self.assertFalse(ok)
        self.assertEqual(cluster.calls_failed,
                         ['kubectl delete all -l experiment=42: Error from server (Forbidden): nope'])
        self.assertIn('ERROR - kubectl delete all -l experiment=42 failed', out)

    def test_already_gone_is_fine_for_a_delete(self):
        gone = KubectlResult(False, '', 'Error from server (NotFound): deployments.apps "x" not found', 1)
        cluster, ok, _ = self.check(gone, missing_ok=True)
        self.assertTrue(ok)
        self.assertEqual(cluster.calls_failed, [])
        cluster, ok, _ = self.check(gone, missing_ok=False)
        self.assertFalse(ok)

    def test_stand_in_without_init(self):
        cluster = Kubernetes.__new__(Kubernetes)
        cluster.exec = ClusterExec(cluster)
        cluster.api = ClusterApi(cluster)
        cluster.exec.kubectl_result = mock.Mock(return_value=KubectlResult(False, '', 'x', 1))
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertFalse(cluster.exec.kubectl_checked('delete pod p'))
        self.assertEqual(cluster.calls_failed, ['kubectl delete pod p: x'])


class CreateObjectTest(unittest.TestCase):

    def test_rejected_manifest_is_not_reported_as_run(self):
        cluster = _bare_cluster()
        cluster.calls_failed = []
        cluster.archive = ClusterArchive(cluster)
        cluster.archive.set_code('42')
        cluster.exec.kubectl_result = mock.Mock(return_value=KubectlResult(False, '', 'error: error validating', 1))
        with tempfile.TemporaryDirectory() as folder:
            cluster.config = {'benchmarker': {'resultfolder': folder}}
            source = os.path.join(folder, 'job.yml')
            with open(source, 'w') as f:
                f.write('kind: Job\n')
            with contextlib.redirect_stdout(io.StringIO()):
                self.assertFalse(cluster.create_object_from_file(source))
            self.assertEqual(len(cluster.calls_failed), 1)
            cluster.exec.kubectl_result.return_value = KubectlResult(True, 'job.batch/x created', '', 0)
            self.assertTrue(cluster.create_object_from_file(source))


class EksctlTest(unittest.TestCase):

    def aws(self):
        aws = AWS.__new__(AWS)
        aws.exec = ClusterExec(aws)
        aws.api = ClusterApi(aws)
        aws.logger = mock.Mock()
        aws.calls_failed = []
        return aws

    def test_failure_is_recorded(self):
        aws = self.aws()
        failed = mock.Mock(returncode=1, stdout=b'', stderr=b'Error: nodegroup not found')
        with mock.patch.object(clusters, 'run_process', return_value=failed) as run, \
                contextlib.redirect_stdout(io.StringIO()):
            self.assertIsNone(aws.eksctl('scale nodegroup --name=x'))
        self.assertEqual(run.call_args.kwargs['timeout'], clusters.EKSCTL_TIMEOUT_SECONDS)
        self.assertEqual(aws.calls_failed, ['eksctl scale nodegroup --name=x: Error: nodegroup not found'])

    def test_timeout_is_recorded(self):
        aws = self.aws()
        with mock.patch.object(clusters, 'run_process', side_effect=subprocess.TimeoutExpired('eksctl', 1)), \
                contextlib.redirect_stdout(io.StringIO()):
            self.assertIsNone(aws.eksctl('get nodegroup'))
        self.assertIn('timed out', aws.calls_failed[0])

    def test_success(self):
        aws = self.aws()
        with mock.patch.object(clusters, 'run_process', return_value=mock.Mock(returncode=0, stdout=b'ok')):
            self.assertEqual(aws.eksctl('get nodegroup'), 'ok')


class PortForwardTest(unittest.TestCase):

    def test_no_timeout_and_errors_are_shown(self):
        """A port forward runs until it is stopped; the kubectl timeout would end it after 10 minutes."""
        cluster = _bare_cluster()
        failed = mock.Mock(returncode=1, stderr=b'error: unable to listen on any of the requested ports')
        out = io.StringIO()
        with mock.patch.object(clusters.subprocess, 'run', return_value=failed) as run, \
                contextlib.redirect_stdout(out):
            self.assertFalse(cluster.exec._port_forward('port-forward svc/x 9091:port-dbms'))
        self.assertNotIn('timeout', run.call_args.kwargs)
        self.assertIn('unable to listen', out.getvalue())


if __name__ == '__main__':
    unittest.main()
