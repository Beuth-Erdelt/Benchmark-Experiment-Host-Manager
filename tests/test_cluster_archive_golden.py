"""
Golden-master test for the log archive of the cluster object.

Safety net for moving the archive out of :class:`bexhoma.clusters.Kubernetes`
into a component of its own (#1015): pod and job descriptions, pod logs
(current and previous instances), the checks whether they exist, the copy of
a manifest before it is created, and the logs that could not be stored. For a
fixed sequence of calls, the files written into the result folder (names and
content), the return values and what is printed must stay the same. Compared
with ``tests/snapshots/cluster_archive.yml``.

The test reaches the archive as ``getattr(cluster, 'archive', cluster)``, so it
runs unchanged before and after the move.

A deliberate change is accepted by regenerating the snapshot::

    BEXHOMA_UPDATE_SNAPSHOTS=1 python -m pytest tests/test_cluster_archive_golden.py

Authors: Patrick K. Erdelt
Copyright (C) 2026 Patrick K. Erdelt
SPDX-License-Identifier: AGPL-3.0-or-later
See LICENSE for details.
"""
import contextlib
import io
import os
import tempfile
import unittest
from unittest import mock

import yaml

from bexhoma.__version__ import __version__
from bexhoma.cluster.api import ClusterApi
from bexhoma.cluster.exec import ClusterExec
from bexhoma.cluster.process import KubectlResult
from bexhoma.clusters import Kubernetes

SNAPSHOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'snapshots', 'cluster_archive.yml')
UPDATE = os.environ.get('BEXHOMA_UPDATE_SNAPSHOTS') == '1'

CODE = '1796000000'
SUT_POD = f'bexhoma-sut-postgresql-1-{CODE}-7bd45c7b95-pwzkz'
LOADER_POD = f'bexhoma-loading-postgresql-1-{CODE}-1-1-1-abcde'
JOB = f'bexhoma-benchmarker-postgresql-1-{CODE}-1-1-1'


def _pod_log(pod_name, container='', previous=False):
    """Logs of the simulated pods: None where kubectl cannot read them."""
    if container == 'unreadable':
        return None
    if container == 'silent':
        return ''
    return f'log of {pod_name} {container or "-"}{" previous" if previous else ""}\n'


class ClusterArchiveGoldenTest(unittest.TestCase):

    def setUp(self) -> None:
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.folder = folder.name
        cluster = Kubernetes.__new__(Kubernetes)
        cluster.logger = mock.Mock()
        cluster.calls_failed = []
        cluster.config = {'benchmarker': {'resultfolder': self.folder}}
        cluster.exec = ClusterExec(cluster)   # kubectl and commands in pods (cluster.exec)
        cluster.api = ClusterApi(cluster)   # reads (cluster.api)
        cluster.api.pod_log = mock.Mock(side_effect=_pod_log)
        cluster.exec.pod_description = mock.Mock(side_effect=lambda pod, container='': f'describe pod {pod}\n')
        cluster.exec.job_description = mock.Mock(side_effect=lambda job: f'describe job {job}\n')
        cluster.api.get_pod_restart_counts = mock.Mock(return_value={'dbms': 2, 'exporter': 0, 'init': 1})
        cluster.api.get_terminated_containers = mock.Mock(return_value={'init'})
        cluster.exec.kubectl_result = mock.Mock(return_value=KubectlResult(True, 'created', '', 0))
        if hasattr(Kubernetes, 'set_code'):
            # before the archive was a component of its own: built by __init__
            cluster.code = None
        else:
            from bexhoma.cluster.archive import ClusterArchive
            cluster.archive = ClusterArchive(cluster)
        self.cluster = cluster
        self.archive = getattr(cluster, 'archive', cluster)

    def files(self) -> dict:
        found = {}
        for root, _, names in os.walk(self.folder):
            for name in sorted(names):
                path = os.path.join(root, name)
                with open(path, encoding='utf-8') as f:
                    found[os.path.relpath(path, self.folder).replace(os.sep, '/')] = f.read()
        return dict(sorted(found.items()))

    def test_sequence(self) -> None:
        archive, cluster = self.archive, self.cluster
        steps = []
        source = os.path.join(self.folder, 'deploymenttemplate-bexhoma-dashboard.yml')
        with open(source, 'w', encoding='utf-8') as f:
            f.write('image: bexhoma/dashboard:BEXHOMA_PACKAGE_VERSION\n')
        printed = io.StringIO()
        with contextlib.redirect_stdout(printed):
            # a cluster-wide component before any experiment: manifest in the result folder's root
            steps.append(('create without code', cluster.create_object_from_file(source)))
            archive.set_code(CODE)
            os.makedirs(os.path.join(self.folder, CODE))
            steps.append(('code', archive.code))
            steps.append(('create with code', cluster.create_object_from_file(source)))
            for pod, container in ((SUT_POD, ''), (SUT_POD, 'dbms'), (LOADER_POD, 'datagenerator')):
                steps.append((f'log exists before {pod} {container}', archive.pod_log_exists(pod, container)))
            archive.store_pod_log(SUT_POD, 'dbms')
            archive.store_pod_log(SUT_POD, 'dbms', number=3)
            archive.store_pod_log(LOADER_POD, 'datagenerator', number=2)
            archive.store_pod_log(LOADER_POD)
            archive.store_pod_log('pod-without-code', 'dbms', number=4)
            # an existing file is not written again
            archive.store_pod_log(SUT_POD, 'dbms')
            archive.store_pod_log(SUT_POD, 'silent')
            archive.store_pod_log(SUT_POD, 'unreadable')
            archive.store_pod_log(LOADER_POD, 'unreadable', number=1)
            archive.store_previous_pod_logs(SUT_POD, number=3)
            archive.store_previous_pod_logs(SUT_POD, counts={'dbms': 0})
            cluster.api.get_pod_restart_counts.return_value = None
            archive.store_previous_pod_logs(LOADER_POD, number=1)
            for pod, container in ((SUT_POD, ''), (SUT_POD, 'dbms'), (LOADER_POD, ''), (LOADER_POD, 'silent')):
                steps.append((f'log exists after {pod} {container}', archive.pod_log_exists(pod, container)))
            steps.append(('description exists before', archive.pod_description_exists(SUT_POD)))
            archive.store_pod_description(SUT_POD)
            archive.store_pod_description(SUT_POD, number=3)
            archive.store_pod_description(LOADER_POD, container='datagenerator')
            steps.append(('description exists after', archive.pod_description_exists(SUT_POD)))
            steps.append(('job description exists before', archive.job_description_exists(JOB)))
            archive.store_job_description(JOB)
            steps.append(('job description exists after', archive.job_description_exists(JOB)))
        record = {
            'steps': [[name, value] for name, value in steps],
            'printed': printed.getvalue().splitlines(),
            'logs_not_stored': archive.logs_not_stored,
            'pod_log calls': [list(call.args) + [dict(call.kwargs)] for call in cluster.api.pod_log.call_args_list],
            'restart count reads': cluster.api.get_pod_restart_counts.call_count,
            'kubectl': [call.args[0] for call in cluster.exec.kubectl_result.call_args_list],
            'files': self.files(),
        }
        text = yaml.safe_dump(record, width=float('inf'), sort_keys=False, default_flow_style=False)
        # the archive writes to the result folder without the drive letter
        for spelling in (self.folder.replace('\\', '/'), self.folder.replace('\\', '/').replace('C:', '')):
            text = text.replace(spelling, '<result>')
        text = text.replace(__version__, '<version>')
        if UPDATE:
            with open(SNAPSHOT, 'w', encoding='utf-8', newline='\n') as f:
                f.write(text)
            return
        with open(SNAPSHOT, encoding='utf-8') as f:
            self.assertEqual(text, f.read())


if __name__ == '__main__':
    unittest.main()
