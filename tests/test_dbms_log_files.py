"""
Tests that the log files a DBMS writes in its container ('logfile' in cluster.config)
are stored in the result folder, next to the container's stdout log.

Authors: Patrick K. Erdelt
Copyright (C) 2026 Patrick K. Erdelt
SPDX-License-Identifier: AGPL-3.0-or-later
See LICENSE for details.
"""
import ast
import contextlib
import io
import logging
import os
import tempfile
import types
import unittest

from bexhoma.cluster.archive import ClusterArchive, log_file_paths

_REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_POD = 'bexhoma-sut-starrocks-1-1796423222-bc54f7fd9-sf64r'


def _archive(folder, files):
    """An archive whose pod has ``files`` (path -> text); other paths do not exist."""
    commands = []

    def execute_command_in_pod(command, pod='', container=''):
        commands.append((command, pod, container))
        path = command[len("cat '"):-1]
        if path in files:
            return '', files[path], ''
        return '', '', f'cat: {path}: No such file or directory'

    cluster = types.SimpleNamespace(
        config={'benchmarker': {'resultfolder': folder}},
        exec=types.SimpleNamespace(execute_command_in_pod=execute_command_in_pod),
        logger=logging.getLogger('test'))
    archive = ClusterArchive(cluster)
    archive.set_code('1796423222')
    return archive, commands


class LogFilePathsTest(unittest.TestCase):
    def test_string_list_and_empty(self):
        self.assertEqual(log_file_paths(''), [])
        self.assertEqual(log_file_paths(None), [])
        self.assertEqual(log_file_paths('/var/log/a.log'), ['/var/log/a.log'])
        self.assertEqual(log_file_paths(['/a/fe.log', '', '/b/be.INFO']), ['/a/fe.log', '/b/be.INFO'])

    def test_names_end_in_log_and_are_unique(self):
        self.assertEqual(ClusterArchive.log_file_names(['/a/fe.log', '/b/be.INFO', '/c/fe.log', '/d/errorlog']),
                         ['fe.log', 'be.INFO.log', '2-fe.log', 'errorlog.log'])


class StorePodLogFilesTest(unittest.TestCase):
    def test_stored_next_to_the_container_log(self):
        with tempfile.TemporaryDirectory() as folder:
            os.makedirs(os.path.join(folder, '1796423222'))
            archive, commands = _archive(folder, {'/fe/fe.log': 'started\n', '/be/be.INFO': '\ufffd binary'})
            archive.store_pod_log_files(_POD, 'dbms', ['/fe/fe.log', '/be/be.INFO'], number=1)
            stored = sorted(os.listdir(os.path.join(folder, '1796423222')))
            label = 'bexhoma-sut-starrocks-1-1796423222-1-bc54f7fd9-sf64r.dbms.logfile'
            self.assertEqual(stored, [f'{label}.be.INFO.log', f'{label}.fe.log'])
            with open(os.path.join(folder, '1796423222', f'{label}.be.INFO.log'), 'rb') as f:
                self.assertEqual(f.read().decode('utf-8'), '\ufffd binary')
            self.assertEqual(commands, [("cat '/fe/fe.log'", _POD, 'dbms'), ("cat '/be/be.INFO'", _POD, 'dbms')])
            # once per experiment run: a second call reads nothing again
            archive.store_pod_log_files(_POD, 'dbms', ['/fe/fe.log', '/be/be.INFO'], number=1)
            self.assertEqual(len(commands), 2)

    def test_missing_file_is_reported_and_skipped(self):
        with tempfile.TemporaryDirectory() as folder:
            os.makedirs(os.path.join(folder, '1796423222'))
            archive, _ = _archive(folder, {})
            out = io.StringIO()
            with contextlib.redirect_stdout(out):
                archive.store_pod_log_files(_POD, 'dbms', ['/var/log/missing.log'], number=1)
            self.assertEqual(os.listdir(os.path.join(folder, '1796423222')), [])
            self.assertIn('no log file /var/log/missing.log', out.getvalue())
            self.assertEqual(archive.logs_not_stored, [])


class ClusterConfigTest(unittest.TestCase):
    def test_logfile_is_a_path_or_a_list_of_paths(self):
        with open(os.path.join(_REPO, 'k8s-cluster.config'), encoding='utf-8') as f:
            dockers = ast.literal_eval(f.read())['dockers']
        for name, docker in dockers.items():
            logfile = docker.get('logfile', '')
            self.assertTrue(isinstance(logfile, str) or
                            (isinstance(logfile, list) and all(isinstance(p, str) and p for p in logfile)), name)
        self.assertEqual(log_file_paths(dockers['StarRocks']['logfile']),
                         ['/data/deploy/starrocks/fe/log/fe.log', '/data/deploy/starrocks/be/log/be.INFO'])


if __name__ == '__main__':
    unittest.main()
