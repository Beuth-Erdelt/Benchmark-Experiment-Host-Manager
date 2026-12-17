"""
Tests of bexhoma.live_checks: the failure logic shared by the summary tests and --fail-fast (#1091).

The summary's use of these checks is covered by the summary tests
(test_loading_checks, test_silent_malfunctions, test_summary_golden); here
each check is called on its own, as --fail-fast will call it while the
experiment runs.
"""
import json
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace

from bexhoma import live_checks


class FailedPodsTest(unittest.TestCase):
    def test_only_configurations_with_failures(self):
        checks = {'A': SimpleNamespace(failures=['pod-1 exit 1', 'pod-2 OOMKilled']),
                  'B': SimpleNamespace(failures=[])}
        failed = live_checks.failed_pods(checks)
        self.assertEqual(failed, {'A': ['pod-1 exit 1', 'pod-2 OOMKilled']})
        self.assertEqual(live_checks.failed_pods_label(live_checks.LOADER_PODS, failed),
                         "Loader pods without errors (failed: A: 2)")

    def test_label_without_failures_is_the_title(self):
        self.assertEqual(live_checks.failed_pods_label(live_checks.BENCHMARKER_PODS, {}),
                         "Benchmarker pods without errors")


class LoadingFailuresTest(unittest.TestCase):
    def test_not_recorded_does_not_apply(self):
        self.assertIsNone(live_checks.loading_failures([{'name': 'A'}]))

    def test_reasons_once_per_configuration(self):
        connections = [{'name': 'A-1', 'configuration': 'A', 'loading_failed': ['SUT restarted 1 time during loading']},
                       {'name': 'A-2', 'configuration': 'A', 'loading_failed': ['SUT restarted 1 time during loading']},
                       {'name': 'B', 'loading_failed': []}]
        failed = live_checks.loading_failures(connections)
        self.assertEqual(failed, {'A': ['SUT restarted 1 time during loading']})
        self.assertEqual(live_checks.loading_failures_label(failed),
                         "Loading completed without failures (failed: A: SUT restarted 1 time during loading)")
        self.assertEqual(live_checks.loading_failures_label({}), "Loading completed without failures")


class InitScriptsTest(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.addCleanup(self.folder.cleanup)

    def write(self, name: str, text: str = '') -> None:
        Path(self.folder.name, name).write_text(text, encoding='utf-8')

    def test_failed_script_from_its_log(self):
        self.write('bexhoma-loading-postgresql-1-initschema-tpch.sql-postgres.stderr.log', 'ERROR: syntax error')
        self.write('bexhoma-loading-postgresql-1-initschema-tpch.sql-postgres.stdout.log', '')
        errors = live_checks.init_script_errors(self.folder.name, 'bexhoma', ['PostgreSQL-1'])
        self.assertEqual(list(errors), ['PostgreSQL-1'])

    def test_not_run_matches_worker_phase_logs(self):
        # a schema script run on a worker pod leaves a log of phase "schema"
        self.write('bexhoma-schema-postgresql-1-initschema-tpch-pod-0.sql.stdout.log', 'ok')
        connections = [{'name': 'PostgreSQL-1', 'loading_expected': ['initschema-tpch.sql', 'initindexes-tpch.sql']}]
        not_run = live_checks.init_scripts_not_run(self.folder.name, 'bexhoma', connections)
        self.assertEqual(not_run, {'PostgreSQL-1': ['initindexes-tpch.sql']})

    def test_label(self):
        self.assertEqual(live_checks.init_scripts_label({}, {}, {}), "Init scripts without errors")
        self.assertEqual(
            live_checks.init_scripts_label({'A': ['s.sql']}, {'B': ['t.sql']}, {'C': {'schema': 2}}),
            "Init scripts without errors (failed: A: s.sql; B: not run t.sql; C: volume schema 2)")


class SutRestartsTotalTest(unittest.TestCase):
    def test_no_snapshot_does_not_apply(self):
        with tempfile.TemporaryDirectory() as folder:
            self.assertIsNone(live_checks.sut_restarts_total(Path(folder)))

    def test_max_per_pod_summed_over_pods(self):
        with tempfile.TemporaryDirectory() as folder:
            snapshot = {'pod-a': {'counts': '1 0', 'containers': {'dbms': 1, 'exporter': 0}}}
            Path(folder, 'bexhoma-sut-a-1-1-restarts.json').write_text(json.dumps(snapshot), encoding='utf-8')
            snapshot = {'pod-a': {'counts': '2 0', 'containers': {'dbms': 2, 'exporter': 0}},
                        'pod-b': {'counts': '1', 'containers': {'dbms': 1}}}
            Path(folder, 'bexhoma-sut-a-1-2-restarts.json').write_text(json.dumps(snapshot), encoding='utf-8')
            self.assertEqual(live_checks.sut_restarts_total(Path(folder)), 3)


class ReplacedSutPodsTest(unittest.TestCase):
    def test_no_uids_does_not_apply(self):
        self.assertIsNone(live_checks.replaced_sut_pods([{'name': 'A'}]))

    def test_uid_changed_between_readings(self):
        connections = [{'name': 'A', 'parameter': {'numExperiment': 1}, 'sut_pod_uid_loading': 'u1',
                        'hostsystem': {'pod_uid': 'u2'}}]
        replaced = live_checks.replaced_sut_pods(connections)
        self.assertEqual(replaced, ['A repetition 1 sut'])
        self.assertEqual(live_checks.replaced_sut_pods_label(replaced),
                         "SUT pods replaced during a repetition: A repetition 1 sut")

    def test_unseen_uid_in_snapshot(self):
        connections = [{'name': 'A', 'parameter': {'numExperiment': 1}, 'hostsystem': {'pod_uid': 'u1'}}]
        replaced = live_checks.replaced_sut_pods(connections, {('a', '1'): {'pod-a': 'u9'}})
        self.assertEqual(replaced, ['a repetition 1 pod-a (after the last round started)'])

    def test_not_replaced(self):
        connections = [{'name': 'A', 'parameter': {'numExperiment': 1}, 'hostsystem': {'pod_uid': 'u1'}}]
        replaced = live_checks.replaced_sut_pods(connections, {('a', '1'): {'pod-a': 'u1'}})
        self.assertEqual(replaced, [])
        self.assertEqual(live_checks.replaced_sut_pods_label(replaced), "SUT pods not replaced")


if __name__ == '__main__':
    unittest.main()
