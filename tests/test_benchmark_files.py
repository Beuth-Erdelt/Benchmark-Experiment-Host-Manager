"""
The files of a result folder that a benchmarker job needs, written with DBMS-Benchmarker's ``Benchmarker``:
``connections.config``, ``<connection>.config``, ``queries.config`` and ``protocol.json`` with the query parameters.

Authors: Patrick K. Erdelt
Copyright (C) 2027 Patrick K. Erdelt
SPDX-License-Identifier: AGPL-3.0-or-later
See LICENSE for details.
"""
from __future__ import annotations

import contextlib
import io
import json
import tempfile
import types
import unittest
from pathlib import Path
from unittest import mock

from bexhoma.configurations.benchmarking import BenchmarkRunner
from bexhoma.literal_files import write_config_file

__all__ = []

CODE = '1234'
_QUERIES = {
    'name': 'Queries', 'defaultParameters': {'SF': '1', 'OTHER': 'x'},
    'queries': [{'title': 'Count', 'query': 'SELECT COUNT(*) FROM t WHERE a < {A}',
                 'parameter': {'A': {'type': 'integer', 'range': [1, 1000000]}}},
                {'title': 'One', 'query': 'SELECT 1'}]}


def _connection(name: str, url: str = 'jdbc:x') -> dict:
    return {'name': name, 'JDBC': {'driver': 'd', 'url': url, 'auth': ['u', 'p'], 'jar': 'x.jar'}, 'hostsystem': {}}


class BenchmarkFilesTest(unittest.TestCase):

    def setUp(self) -> None:
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.folder = Path(folder.name) / CODE
        self.folder.mkdir()
        (Path(folder.name) / 'config').mkdir()
        write_config_file(Path(folder.name) / 'config' / 'queries.config', _QUERIES)
        write_config_file(Path(folder.name) / 'config' / 'connections.config', [])
        self.experiment = types.SimpleNamespace(
            cluster=types.SimpleNamespace(config={'benchmarker': {'resultfolder': folder.name}}),
            experiments_configfolder=f'{folder.name}/config', queryfile='queries.config',
            query_management={'numRun': 2}, default_parameters={'SF': '10'},
            workload={'name': 'Workload', 'type': 'tpch', 'monitoring_components': {}},
            results=types.SimpleNamespace(result_files_lock=contextlib.nullcontext))

    def write(self, connection: dict) -> types.SimpleNamespace:
        """Write the files for a connection; return the configuration."""
        config = types.SimpleNamespace(experiment=self.experiment, logger=mock.Mock(), code=CODE)
        with contextlib.redirect_stdout(io.StringIO()):
            BenchmarkRunner(config)._write_benchmark_files(connection, connection['name'], 'pg', None, CODE)
        return config

    def read(self, name: str):
        return json.loads((self.folder / name).read_text(encoding='utf-8'))

    def test_new_folder(self) -> None:
        config = self.write(_connection('pg-1-1'))
        self.assertEqual(config.code, CODE)
        for name in ('connections.config', 'pg-1-1.config'):
            written, = self.read(name)
            self.assertEqual(written, {**written, **_connection('pg-1-1')})
        workload = self.read('queries.config')
        self.assertEqual((workload['name'], workload['type']), ('Workload', 'tpch'))
        # the scale factor of the experiment wins over that of the query file
        self.assertEqual(workload['defaultParameters'], {'SF': '10', 'OTHER': 'x'})
        self.assertEqual([query['numRun'] for query in workload['queries']], [2, 2])
        self.assertEqual(len(self.read('protocol.json')['query']['1']['parameter']), 2)

    def test_second_connection_keeps_the_parameters(self) -> None:
        self.write(_connection('pg-1-1'))
        parameters = self.read('protocol.json')['query']['1']['parameter']
        config = self.write(_connection('pg-1-2'))
        self.assertEqual([c['name'] for c in self.read('connections.config')], ['pg-1-1', 'pg-1-2'])
        # metrics of both jobs are fetched with the connections of this object
        self.assertEqual(list(config.benchmark.connections), ['pg-1-1', 'pg-1-2'])
        self.assertEqual(self.read('protocol.json')['query']['1']['parameter'], parameters)

    def test_rerun_replaces_the_connection(self) -> None:
        self.write(_connection('pg-1-1'))
        self.write(_connection('pg-1-1', url='jdbc:y'))
        for name in ('connections.config', 'pg-1-1.config'):
            self.assertEqual([c['JDBC']['url'] for c in self.read(name)], ['jdbc:y'])

    def test_active_queries(self) -> None:
        self.experiment.active_queries = [2]
        self.write(_connection('pg-1-1'))
        self.assertEqual([query['active'] for query in self.read('queries.config')['queries']], [False, True])


if __name__ == '__main__':
    unittest.main()
