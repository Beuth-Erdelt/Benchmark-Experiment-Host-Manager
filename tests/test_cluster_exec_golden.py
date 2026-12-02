"""
Golden-master test for kubectl and the commands in pods of the cluster object.

Safety net for moving kubectl, the commands run in pods, uploads and downloads
out of :class:`bexhoma.clusters.Kubernetes` into a component of its own
(#1015): ``kubectl()``, ``kubectl_result()``, ``kubectl_checked()``,
``execute_command_in_pod()``, ``execute_command_in_pod_api()``, uploading and
downloading files and folders, describing pods and jobs, and port forwards.
For a fixed sequence of calls and answers of kubectl (local processes) and of
the exec stream of the API, the processes started, the requests, the retries,
the prints, the return values and the failed calls recorded must stay the same.
Compared with ``tests/snapshots/cluster_exec.yml``.

The test reaches these methods as ``cluster.exec`` when there is such a
component, and as the cluster object otherwise, so it runs unchanged before
and after the move. Local files are given relative to the test's own working
directory (a temporary folder; one made by ``upload_files()`` is written as
``<tmp>/<dir>``), and the host is taken to be Linux, so the snapshot is the
same on every host.

A deliberate change is accepted by regenerating the snapshot::

    BEXHOMA_UPDATE_SNAPSHOTS=1 python -m pytest tests/test_cluster_exec_golden.py

Authors: Patrick K. Erdelt
Copyright (C) 2026 Patrick K. Erdelt
SPDX-License-Identifier: AGPL-3.0-or-later
See LICENSE for details.
"""
import contextlib
import dataclasses
import io
import itertools
import os
import re
import subprocess
import tarfile
import tempfile
import time
import types
import unittest
import uuid
from unittest import mock

import yaml
from kubernetes import client as kubernetes_client
from kubernetes.client.rest import ApiException

from bexhoma.clusters import Kubernetes

SNAPSHOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'snapshots', 'cluster_exec.yml')
UPDATE = os.environ.get('BEXHOMA_UPDATE_SNAPSHOTS') == '1'

#: An answer of kubectl that writes the archive ``download_folder()`` asks for.
ARCHIVE = 'archive'


def ok(stdout=b'', stderr=b''):
    return ('done', stdout, stderr, 0)


def failed(returncode, stderr=b'', stdout=b''):
    return ('done', stdout, stderr, returncode)


class Processes:
    """``subprocess.run``/``Popen`` of kubectl: records each process and answers from a list."""

    def __init__(self, log, normalize):
        self.log = log
        self.normalize = normalize
        self.answers = []

    def _answer(self, kind, command, kwargs):
        shown = {key: kwargs[key] for key in ('timeout', 'check') if key in kwargs}
        self.log.append([kind, self.normalize(command), shown])
        answer = self.answers.pop(0) if self.answers else ok()
        if isinstance(answer, BaseException):
            raise answer
        if answer == ARCHIVE:
            local = re.search(r'"([^"]+)"', command).group(1)
            with tarfile.open(local, 'w:gz') as archive:
                data = b'result'
                info = tarfile.TarInfo('query-1.csv')
                info.size = len(data)
                archive.addfile(info, io.BytesIO(data))
            answer = ok(b'')
        return answer

    def run(self, command, **kwargs):
        _, stdout, stderr, returncode = self._answer('run', command, kwargs)
        if kwargs.get('check') and returncode != 0:
            raise subprocess.CalledProcessError(returncode, command, output=stdout, stderr=stderr)
        return types.SimpleNamespace(returncode=returncode, stdout=stdout, stderr=stderr)

    def popen(self, command, **kwargs):
        _, stdout, stderr, returncode = self._answer('Popen', command, kwargs)
        return types.SimpleNamespace(returncode=returncode, communicate=lambda timeout=None: (stdout, stderr))


class Stream:
    """``kubernetes.stream.stream`` of the exec API: records each request and answers from a list."""

    def __init__(self, log):
        self.log = log
        self.answers = []

    def __call__(self, method, pod, namespace, **kwargs):
        self.log.append(['stream', getattr(method, '__name__', str(method)), pod, namespace, kwargs])
        answer = self.answers.pop(0) if self.answers else {}
        if isinstance(answer, BaseException):
            raise answer
        log = self.log
        return types.SimpleNamespace(
            run_forever=lambda timeout: log.append(['stream.run_forever', timeout]),
            is_open=lambda: answer.get('open', False),
            read_stdout=lambda: answer.get('stdout', ''),
            read_stderr=lambda: answer.get('stderr', ''),
            close=lambda: log.append(['stream.close']))


class ExecClient:
    """A ``CoreV1Api`` for exec; its number tells the clients apart."""

    numbers = itertools.count(1)

    def __init__(self, api_client=None):
        self.number = next(self.numbers)

    def connect_get_namespaced_pod_exec(self):
        """Stands in for the exec request."""

    def __repr__(self):
        return f'ExecClient({self.number})'


class ClusterExecGoldenTest(unittest.TestCase):

    def setUp(self) -> None:
        ExecClient.numbers = itertools.count(1)
        self.log = []
        self.folder = tempfile.mkdtemp()
        self.addCleanup(lambda: __import__('shutil').rmtree(self.folder, ignore_errors=True))
        # local files relative to the working directory: commands (and their status lines, cut at
        # 100 characters) are the same on every host, whatever the length of its temporary directory
        working_directory = os.getcwd()
        os.chdir(self.folder)
        self.addCleanup(os.chdir, working_directory)
        cluster = Kubernetes.__new__(Kubernetes)
        cluster.logger = mock.Mock()
        cluster.appname = 'bexhoma'
        cluster.namespace = 'perdelt'
        cluster.context = 'ctx'
        cluster.calls_failed = []
        cluster.v1exec = None
        cluster.cluster_access = lambda: self.log.append(['cluster_access'])
        cluster.wait = lambda sec, silent=False: self.log.append(['wait', sec])
        cluster._new_api_client = lambda: self.log.append(['new_api_client'])
        self.cluster = cluster
        if hasattr(Kubernetes, 'kubectl'):
            self.target = cluster
        else:
            from bexhoma.cluster.exec import ClusterExec
            cluster.exec = ClusterExec(cluster)
            self.target = cluster.exec
        self.processes = Processes(self.log, self.normalize)
        self.stream = Stream(self.log)
        globals_ = type(self.target).execute_command_in_pod_api.__globals__
        clock = itertools.count(1000)
        for patcher in (
                mock.patch.object(subprocess, 'run', self.processes.run),
                mock.patch.object(subprocess, 'Popen', self.processes.popen),
                mock.patch.object(time, 'sleep', lambda sec: self.log.append(['sleep', sec])),
                mock.patch.object(time, 'monotonic', lambda: next(clock)),
                mock.patch.object(uuid, 'uuid4', lambda: types.SimpleNamespace(hex='0123abcd')),
                mock.patch('platform.system', return_value='Linux'),
                mock.patch.object(kubernetes_client, 'CoreV1Api', ExecClient),
                mock.patch.dict(globals_, {'kubernetes_stream': self.stream})):
            patcher.start()
            self.addCleanup(patcher.stop)

    def normalize(self, value):
        """Local temporary folders as ``<tmp>/<dir>/...``, whatever the host.

        Only a temporary folder (``tmp...`` in the temporary directory, also
        with the backslashes of a ``repr()`` doubled) is replaced; a path in a
        pod such as ``/tmp/bexhoma-download-...`` stays. A backslash between
        two parts of a path is a separator of Windows (``to_unc()`` gives a
        ``WindowsPath`` there) and becomes ``/``; ``\\"`` in a command stays.
        """
        if not isinstance(value, str):
            return value
        for folder in {os.path.realpath(tempfile.gettempdir()), tempfile.gettempdir()}:
            for form in (folder.replace('\\', '\\\\'), folder):
                value = re.sub(re.escape(form) + r'(?:\\\\|\\|/)tmp[a-z0-9_]{6,}', '<tmp>/<dir>', value)
        value = re.sub(r'<tmp>/<dir>[^\s"\']*', lambda m: re.sub(r'\\+', '/', m.group(0)), value)
        return re.sub(r'(?<=[\w.])\\(?=[\w.])', '/', value)

    def local(self, name, content=b'data'):
        path = name
        with open(path, 'wb') as f:
            f.write(content)
        return path

    def step(self, name, call, processes=(), stream=()):
        self.processes.answers[:] = list(processes)
        self.stream.answers[:] = list(stream)
        self.log.clear()
        self.cluster.calls_failed = []
        printed = io.StringIO()
        with contextlib.redirect_stdout(printed):
            try:
                result = call()
            except Exception as exc:
                result = f"raised {type(exc).__name__}: {exc}"
        if dataclasses.is_dataclass(result):
            result = dataclasses.asdict(result)
        if isinstance(result, tuple):
            result = list(result)
        if isinstance(result, list):
            result = [item.decode('latin1') if isinstance(item, bytes) else item for item in result]
        recorded = {'step': name, 'result': self.normalize(result) if isinstance(result, str) else result,
                    'printed': [self.normalize(line) for line in printed.getvalue().splitlines()],
                    'calls': [[self.normalize(part) for part in call] for call in self.log]}
        if self.cluster.calls_failed:
            recorded['calls_failed'] = list(self.cluster.calls_failed)
        return recorded

    def test_sequence(self) -> None:
        x = self.target
        unauthorized = failed(1, b'error: You must be logged in to the server (Unauthorized)')
        unreachable = failed(1, b'Unable to connect to the server: dial tcp: i/o timeout')
        interrupted = failed(1, b'error: unexpected EOF')
        not_found = failed(1, b'Error from server (NotFound): pods "p" not found')
        warning = b'Warning: Use tokens from the TokenRequest API or manually created secret-based tokens\n'
        timeout = subprocess.TimeoutExpired('kubectl', 600)
        upload = self.local('queries.config')
        second = self.local('connections.config')
        folder_local = 'downloaded'
        steps = [
            # kubectl
            self.step('kubectl', lambda: x.kubectl('get pods'), [ok(b'pod-1 pod-2', warning)]),
            self.step('kubectl warning in stdout', lambda: x.kubectl('get pods'), [ok(warning + b'pod-1')]),
            self.step('kubectl failed', lambda: x.kubectl('get pods'), [failed(1, b'error: the server has no pods')]),
            self.step('kubectl unauthorized', lambda: x.kubectl('get pods'), [unauthorized, ok(b'pod-1')]),
            self.step('kubectl unreachable', lambda: x.kubectl('get pods'), [unreachable, ok(b'pod-1')]),
            self.step('kubectl timeout', lambda: x.kubectl('logs pod-1'), [timeout, ok(b'log')]),
            self.step('kubectl latin1', lambda: x.kubectl('logs pod-1'), [ok('Größe'.encode('latin1'))]),
            self.step('kubectl error', lambda: x.kubectl('get pods'), [OSError('no kubectl')]),
            self.step('kubectl_result', lambda: x.kubectl_result('get pods'), [failed(2, b'error: bad', b'out')]),
            self.step('kubectl_result already exists after retry', lambda: x.kubectl_result('create -f a.yml'),
                      [unreachable, failed(1, b'Error from server (AlreadyExists): a exists')]),
            self.step('kubectl_result already exists at once', lambda: x.kubectl_result('create -f a.yml'),
                      [failed(1, b'Error from server (AlreadyExists): a exists')]),
            self.step('kubectl_checked', lambda: x.kubectl_checked('delete pod p'), [ok()]),
            self.step('kubectl_checked failed', lambda: x.kubectl_checked('delete pod p'), [not_found]),
            self.step('kubectl_checked missing ok', lambda: x.kubectl_checked('delete pod p', missing_ok=True),
                      [not_found]),
            self.step('kubectl_checked failed without message', lambda: x.kubectl_checked('delete pod p'),
                      [failed(3)]),
            # commands in pods
            self.step('execute_command_in_pod no pod', lambda: x.execute_command_in_pod('ls')),
            self.step('execute_command_in_pod', lambda: x.execute_command_in_pod(
                'echo "a b"', pod='pod-1', container='dbms'), [ok(b'a b\n', b'')]),
            self.step('execute_command_in_pod no container', lambda: x.execute_command_in_pod(
                'ls', pod='pod-1'), [ok(b'x')]),
            self.step('execute_command_in_pod report_exit', lambda: x.execute_command_in_pod(
                'psql -f s.sql', pod='pod-1', container='dbms', report_exit=True), [failed(1, b'ERROR', b'out')]),
            self.step('execute_command_in_pod report_exit ended', lambda: x.execute_command_in_pod(
                'psql -f s.sql', pod='pod-1', report_exit=True), [ok(b'BEXHOMA_SCRIPT_END:ok\n')]),
            self.step('execute_command_in_pod unreachable', lambda: x.execute_command_in_pod(
                'ls', pod='pod-1'), [unreachable, ok(b'x')]),
            self.step('execute_command_in_pod interrupted', lambda: x.execute_command_in_pod(
                'ls', pod='pod-1'), [interrupted, ok(b'x')]),
            self.step('execute_command_in_pod interrupted not repeated', lambda: x.execute_command_in_pod(
                'psql -f s.sql', pod='pod-1', retry_interrupted=False), [interrupted]),
            self.step('execute_command_in_pod not utf8', lambda: x.execute_command_in_pod(
                'cat f', pod='pod-1'), [ok('Größe'.encode('latin1'))]),
            self.step('execute_command_in_pod_api no pod', lambda: x.execute_command_in_pod_api('ls')),
            self.step('execute_command_in_pod_api no client', lambda: x.execute_command_in_pod_api(
                'ls', pod='pod-1', container='dbms'), [ok(b'x')]),
        ]
        self.cluster.v1exec = ExecClient()
        steps += [
            self.step('execute_command_in_pod_api', lambda: x.execute_command_in_pod_api(
                'echo $HOME', pod='pod-1', container='dbms'), stream=[{'stdout': '/root\n'}]),
            self.step('execute_command_in_pod_api no container', lambda: x.execute_command_in_pod_api(
                'ls', pod='pod-1', timeout=5), stream=[{'stdout': 'x', 'stderr': 'warn'}]),
            self.step('execute_command_in_pod_api unauthorized', lambda: x.execute_command_in_pod_api(
                'ls', pod='pod-1'), stream=[ApiException(status=0, reason='Handshake status 401 Unauthorized'),
                                            {'stdout': 'x'}]),
            self.step('execute_command_in_pod_api unauthorized twice', lambda: x.execute_command_in_pod_api(
                'ls', pod='pod-1'), [ok(b'y')],
                stream=[ApiException(status=0, reason='Handshake status 401 Unauthorized'),
                        ApiException(status=0, reason='Handshake status 401 Unauthorized')]),
            self.step('execute_command_in_pod_api rejected', lambda: x.execute_command_in_pod_api(
                'ls', pod='pod-1'), [ok(b'y')], stream=[ApiException(status=500, reason='Internal')]),
            self.step('execute_command_in_pod_api broken', lambda: x.execute_command_in_pod_api(
                'ls', pod='pod-1'), [ok(b'y')], stream=[ConnectionError('closed')]),
            self.step('execute_command_in_pod_api timeout', lambda: x.execute_command_in_pod_api(
                'sleep 100', pod='pod-1', timeout=1), [ok(b'')], stream=[{'open': True}]),
            self.step('exec clients in parallel', lambda: [repr(x._take_exec_client()), repr(x._take_exec_client())]),
        ]
        self.cluster.v1exec = ExecClient()
        steps += [
            self.step('exec clients after cluster_access', lambda: [repr(x._take_exec_client())]),
            # uploads
            self.step('upload_file', lambda: x.upload_file('/results/42/queries.config', upload, 'dash-1'),
                      [ok(), ok(b'tar: done'), ok(b'UPLOAD_OK\n')]),
            self.step('upload_file directory known', lambda: x.upload_file(
                '/results/42/other.config', upload, 'dash-1'), [ok(b'cp'), ok(b'UPLOAD_OK\n')]),
            self.step('upload_file not verified', lambda: x.upload_file(
                '/results/43/queries.config', upload, 'dash-1', container='dbms', max_retries=2),
                [ok(), ok(b'copied'), ok(b''), ok(), ok(b'copied'), ok(b'UPLOAD_OK')]),
            self.step('upload_file failed', lambda: x.upload_file(
                '/results/44/queries.config', upload, 'dash-1', max_retries=2),
                [ok(), failed(1, b'error: unexpected EOF\n'), timeout, ok(), failed(1, b'error: no space')]),
            self.step('upload_file folder', lambda: x.upload_file(
                '/results/42/', './.', 'dash-1'), [ok(b'cp'), ok(b'UPLOAD_OK')]),
            self.step('upload_files', lambda: x.upload_files([upload, second], '/results/42/', 'dash-1'),
                      [ok(b'cp'), ok(b'UPLOAD_OK')]),
            self.step('upload_files not verified', lambda: x.upload_files(
                [upload], '/results/45', 'dash-1', max_retries=2),
                [ok(), ok(b'cp'), ok(b'mv: failed'), ok(), ok(), ok(b'cp'), ok(b'UPLOAD_OK')]),
            self.step('upload_files same names', lambda: x.upload_files([upload, upload], '/results/42', 'dash-1')),
            self.step('upload_files missing file', lambda: x.upload_files(
                ['missing.config'], '/results/42', 'dash-1')),
            # downloads
            self.step('download_file', lambda: x.download_file(
                '/results/42/queries.config', 'q.config', 'dash-1'), [ok(b'tar')]),
            self.step('download_file failed', lambda: x.download_file(
                '/results/42/queries.config', 'q.config', 'dash-1', container='dbms',
                max_retries=2), [failed(1, b'error: no file'), failed(1, b'error: no file')]),
            self.step('download_folder missing', lambda: x.download_folder('/results/42/', folder_local, 'dash-1'),
                      [ok(b'BEXHOMA_FOLDER_MISSING\n')]),
            self.step('download_folder', lambda: (x.download_folder('/results/42/.', folder_local, 'dash-1'),
                                                  sorted(os.listdir(folder_local)))[1],
                      [ok(), ok(b'BEXHOMA_ARCHIVE_OK\n'), ARCHIVE, ok()]),
            self.step('download_folder packing failed', lambda: x.download_folder(
                '/results/42', folder_local, 'dash-1', archive_timeout=60),
                [ok(), ok(b'', b'tar: no space left'), ok(), ok(b'copied')]),
            self.step('download_folder packing hangs', lambda: x.download_folder(
                '/results/42', folder_local, 'dash-1', archive_timeout=1), [ok(), ok(b''), ok()]),
            # descriptions and port forwards
            self.step('pod_description', lambda: x.pod_description('pod-1', container='dbms'), [ok(b'Name: pod-1')]),
            self.step('job_description', lambda: x.job_description('job-1'), [ok(b'Name: job-1')]),
            self.step('_port_forward', lambda: x._port_forward('port-forward svc/s 9091:port-dbms'), [ok()]),
            self.step('_port_forward failed', lambda: x._port_forward('port-forward svc/s 9091:port-dbms'),
                      [failed(1, b'error: unable to listen\n  on port 9091')]),
        ]
        text = yaml.safe_dump(steps, width=float('inf'), sort_keys=False, default_flow_style=False,
                              allow_unicode=True)
        if UPDATE:
            with open(SNAPSHOT, 'w', encoding='utf-8', newline='\n') as f:
                f.write(text)
            return
        with open(SNAPSHOT, encoding='utf-8') as f:
            self.assertEqual(text, f.read())


if __name__ == '__main__':
    unittest.main()
