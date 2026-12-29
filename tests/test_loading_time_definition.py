"""
Tests for the definition of the loading times (#1159, #1160).

``time_load`` is the sum of its parts, without waiting, for every tenancy type.
With schema and database tenancy, each tenant has the ingest time of its own
loader pods, of its own configuration and repetition.

Authors: Patrick K. Erdelt
Copyright (C) 2026 Patrick K. Erdelt
SPDX-License-Identifier: AGPL-3.0-or-later
See LICENSE for details.
"""
import os
import shutil
import subprocess
import tempfile
import types
import unittest
from unittest import mock

from bexhoma.configurations import loading
from bexhoma.configurations.loading import LoadingCoordinator
from bexhoma.evaluators.base import EvaluatorBase

_CODE = '1234567890'
_GENERATOR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                          'images', 'clickbench', 'generator', 'generator.sh')


def _connection(configuration='PostgreSQL-1', run=1, tenant_by='schema', tenants=2, times=(10, 0, 100, 5),
                time_loading=999, **extra) -> dict:
    """A connection of a multi-tenant run; ``times``: preload, generate, ingest, postload."""
    name = f'{configuration}-{run}-1-1'
    parameter = {'code': _CODE, 'numExperiment': run, 'numBenchmark': 1, 'client': 1, 'dockerimage': 'dbms:1',
                 'parallelism': 1, 'num_worker': 0, 'connection_parameter': {}}
    if tenant_by:
        parameter.update(TENANT_BY=tenant_by, TENANT_NUM=tenants, TENANT_VOL='False')
    return {
        'name': name, 'orig_name': name, 'configuration': configuration, 'time_loading': time_loading,
        'time_schema': times[0], 'time_generated': times[1], 'time_ingested': times[2], 'time_index': times[3],
        'hostsystem': {'datadisk': 100, 'node': 'node-1'}, 'parameter': parameter, **extra}


class ResultFolderTest(unittest.TestCase):
    """Base: a result folder with connections and loader logs."""

    def setUp(self) -> None:
        self.root = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.root, ignore_errors=True)
        self.folder = os.path.join(self.root, _CODE)
        os.makedirs(self.folder)

    def evaluator(self, connections: list) -> EvaluatorBase:
        with open(os.path.join(self.folder, 'connections.config'), 'w', encoding='utf-8') as file:
            file.write(repr(connections))
        with open(os.path.join(self.folder, 'queries.config'), 'w', encoding='utf-8') as file:
            file.write(repr({'name': 'Test', 'defaultParameters': {'SF': 1}, 'queries': []}))
        return EvaluatorBase(code=_CODE, path=self.root)

    def loader_log(self, configuration: str, run: int, tenant: int, start: int, end: int, pod='abcde',
                   waited=1000) -> None:
        name = f'bexhoma-loading-{configuration}-{_CODE}-{run}-1-1-{pod}.sensor.log'.lower()
        with open(os.path.join(self.folder, name), 'w', encoding='utf-8') as file:
            file.write(f'BEXHOMA_TENANT_ID:{tenant}\nBEXHOMA_DURATION:{end - start + waited}\n'
                       f'BEXHOMA_START:{start}\nBEXHOMA_END:{end}\n')


class TimeLoadTest(ResultFolderTest):
    """time_load is the sum of the parts, whatever was recorded."""

    def test_sum_of_the_parts(self) -> None:
        df = self.evaluator([_connection(tenant_by='', times=(10, 20, 30, 40))]).get_loading_per_run()
        self.assertEqual(df['time_load'].tolist(), [100])
        self.assertEqual(df['Throughput [SF/h]'].tolist(), [36.0])

    def test_recorded_value_without_parts(self) -> None:
        df = self.evaluator([_connection(tenant_by='', times=(0, 0, 0, 0))]).get_loading_per_run()
        self.assertEqual(df['time_load'].tolist(), [999])


class TenantLoadingTest(ResultFolderTest):
    """Loading times per tenant with schema and database tenancy."""

    def table(self, connections: list) -> dict:
        """(configuration, repetition, tenant) -> (time_ingest, time_load)"""
        df = self.evaluator(connections).get_loading_per_run_multitenant()
        self.assertTrue(df.index.is_unique)
        return {(row['configuration'], row['experiment_run'], row['tenant_id']): (row['time_ingest'], row['time_load'])
                for _, row in df.iterrows()}

    def test_configurations_and_repetitions_are_not_mixed(self) -> None:
        connections = []
        expected = {}
        for configuration, base in (('PostgreSQL-1', 100), ('PostgreSQL-1-1', 300), ('MySQL-1', 500)):
            for run in (1, 2):
                connections.append(_connection(configuration, run))
                for tenant in (0, 1):
                    ingest = base + 10 * run + tenant
                    self.loader_log(configuration, run, tenant, 1000, 1000 + ingest, pod=f'abcd{tenant}')
                    expected[(configuration, run, str(tenant))] = (ingest, ingest + 15)
        self.assertEqual(self.table(connections), expected)

    def test_reused_volume_takes_the_times_of_its_load(self) -> None:
        connections = [_connection(run=1, loading_inherited=False)] + [
            _connection(run=run, loading_inherited=True) for run in (2, 3)]
        self.loader_log('PostgreSQL-1', 1, 0, 1000, 1100, pod='abcd0')
        self.loader_log('PostgreSQL-1', 1, 1, 1000, 1120, pod='abcd1')
        table = self.table(connections)
        self.assertEqual(len(table), 6)
        for run in (1, 2, 3):
            self.assertEqual(table[('PostgreSQL-1', run, '0')], (100, 115))
            self.assertEqual(table[('PostgreSQL-1', run, '1')], (120, 135))

    def test_own_load_without_logs_takes_no_other_times(self) -> None:
        connections = [_connection(run=run, loading_inherited=False) for run in (1, 2)]
        self.loader_log('PostgreSQL-1', 1, 0, 1000, 1200)
        table = self.table(connections)
        self.assertEqual(table[('PostgreSQL-1', 1, '0')], (200, 215))
        self.assertEqual(table[('PostgreSQL-1', 2, '')], (100, 115))

    def test_volume_of_another_experiment_has_no_tenant_times(self) -> None:
        self.assertEqual(self.table([_connection(run=1, loading_inherited=True)]),
                         {('PostgreSQL-1', 1, ''): (100, 115)})

    def test_several_pods_per_tenant(self) -> None:
        """First start to last end over the pods of a tenant; a log without times is left out."""
        self.loader_log('PostgreSQL-1', 1, 0, 1000, 1050, pod='aaaaa')
        self.loader_log('PostgreSQL-1', 1, 0, 1010, 1080, pod='bbbbb')
        name = f'bexhoma-loading-postgresql-1-{_CODE}-1-1-1-ccccc.sensor.log'
        with open(os.path.join(self.folder, name), 'w', encoding='utf-8') as file:
            file.write('BEXHOMA_TENANT_ID:0\nBEXHOMA_DURATION:5000\n')
        self.assertEqual(self.table([_connection()]), {('PostgreSQL-1', 1, '0'): (80, 95)})

    def test_same_definition_for_all_tenancy_types(self) -> None:
        for tenant_by in ('schema', 'database', 'container'):
            with self.subTest(tenant_by=tenant_by):
                connection = _connection(tenant_by=tenant_by)
                connection['parameter']['TENANT'] = '0'
                self.loader_log('PostgreSQL-1', 1, 0, 1000, 1100)
                self.assertEqual(self.table([connection]), {('PostgreSQL-1', 1, '0'): (100, 115)})


class LabelLoadingTimesTest(unittest.TestCase):
    """The times written while an experiment runs."""

    def finish(self, job: str, labels: dict, logs: dict, loaders: int, last: bool, time_loading: float) -> dict:
        written: dict = {}
        cluster = types.SimpleNamespace(logger=mock.Mock(), label_pod=lambda pod, values: written.update(values) or True)
        experiment = types.SimpleNamespace(
            cluster=cluster, results=mock.Mock(),
            get_job_timing_loading=lambda name: logs.get(name, ([], [], [])))
        cfg = types.SimpleNamespace(
            experiment=experiment, configuration='PostgreSQL-1', experiment_dict={'loader': [{}] * loaders},
            time_loading=time_loading, time_loading_start=50, use_storage=lambda: False, loading_failed_fatal='')
        with mock.patch('builtins.print'):
            LoadingCoordinator(cfg)._label_loading_times(job, 'sut', '', last, labels)
        return written

    def test_gap_between_generator_and_loader_does_not_count(self) -> None:
        logs = {'job-1': ([(100, 160)], [(400, 450)], [])}
        written = self.finish('job-1', {'time_schema': '6'}, logs, 1, True, 6)
        self.assertEqual((written['time_schema'], written['time_generated'], written['time_ingested']), (6, 60, 50))
        self.assertEqual(written['time_loading'], 116)

    def test_parallel_jobs_count_once(self) -> None:
        """The second job adds its pods to those of the first one, not its time on top."""
        logs = {'job-1': ([(100, 160)], [(200, 250)], [])}
        first = self.finish('job-1', {'time_schema': '6'}, logs, 2, False, 6)
        self.assertEqual(first['time_loading'], 116)
        self.assertNotIn('data', first)
        logs['job-2'] = ([(110, 170)], [(210, 290)], [])
        second = self.finish('job-2', {'time_schema': '6'}, logs, 2, True, first['time_loading'])
        self.assertEqual((second['time_schema'], second['time_generated'], second['time_ingested']), (6, 70, 90))
        self.assertEqual(second['time_loading'], 166)
        self.assertTrue(second['data'])

    def test_scripts_on_workers_are_part_of_their_phase(self) -> None:
        labels: dict = {}
        with mock.patch.object(loading, 'write_loading_labels',
                               side_effect=lambda kind, name, values, context: labels.update(values)):
            loading.load_data_asynch(loading.LoadTask(
                app='bexhoma', configuration='Redis-1', pod_sut='sut', scriptfolder='/tmp/', scripts=(),
                load_command='', path='/tmp', volume='', context='ctx', service_name='svc',
                script_type='index', time_offset=100, time_workers=7000))
        self.assertIn(labels['time_index'], (7000, 7001))
        self.assertEqual(labels['time_loading'], labels['time_index'] + 100)


def _bash() -> str | None:
    """A bash that runs; on Windows the one on PATH may be the WSL stub without a distribution."""
    bash = shutil.which('bash')
    if bash is None:
        return None
    try:
        return bash if subprocess.run([bash, '-c', 'true'], capture_output=True, timeout=30).returncode == 0 else None
    except (OSError, subprocess.TimeoutExpired):
        return None


@unittest.skipIf(_bash() is None, 'needs a working bash')
class ClickBenchGeneratorClockTest(unittest.TestCase):
    """generator.sh of ClickBench: waiting for other pods is not generating."""

    def test_waiting_moves_the_start(self) -> None:
        """The clock lines of the script, with sleep instead of the wait for pod 1."""
        with open(_GENERATOR, encoding='utf-8') as file:
            script = file.read()
        self.assertLess(script.index('OK, all pods in job are ready.'), script.index('bexhoma_start_epoch=$(date'))
        helpers = script[script.index('bexhoma_start_epoch=$(date'):script.index('LOCK_TTL=')]
        wait = script[script.index('\twaited=0\n\twaiting_since='):script.index('######################## Provenance')]
        wait = wait[:wait.rindex('\nfi')]
        with tempfile.TemporaryDirectory() as folder:
            text = (f'SECONDS_START_SCRIPT=$SECONDS\nrows_folder=.\n{helpers}\n'
                    f'( sleep 3; touch .complete ) &\n{wait}\nfinish 0\n')
            with open(os.path.join(folder, 'wait.sh'), 'w', encoding='utf-8', newline='\n') as file:
                file.write(text)
            result = subprocess.run([_bash(), 'wait.sh'], cwd=folder, capture_output=True, text=True, timeout=60)
        self.assertEqual(result.returncode, 0, result.stderr)
        values = dict(line.split(':', 1) for line in result.stdout.splitlines() if line.startswith('BEXHOMA_'))
        self.assertGreaterEqual(int(values['BEXHOMA_DURATION']), 2)
        self.assertLessEqual(abs(int(values['BEXHOMA_END']) - int(values['BEXHOMA_START'])), 1)


if __name__ == '__main__':
    unittest.main()
