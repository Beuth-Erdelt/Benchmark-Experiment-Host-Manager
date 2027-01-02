"""
Steps of an experiment, without cluster: the run modes, the evaluation, the
removal of benchmarkers, the attachment of workers and the clean-up of results.

Authors: Patrick K. Erdelt
Copyright (C) 2026 Patrick K. Erdelt
SPDX-License-Identifier: AGPL-3.0-or-later
See LICENSE for details.
"""
from __future__ import annotations

import tempfile
import unittest
from pathlib import Path
from unittest.mock import MagicMock, call

from bexhoma import console
from bexhoma.benchmarks.dbmsbenchmarker.experiment import DbmsBenchmarkerExperiment
from bexhoma.configurations.base import SutConfiguration
from bexhoma.experiments.base import ExperimentBase
from bexhoma.export.cleanup import clean_result_folder

__all__ = []

CODE = '1234567890'


def _experiment(mode: str = 'run') -> MagicMock:
    """An experiment whose steps only record that they were called."""
    experiment = MagicMock()
    experiment.code = CODE
    experiment.args.mode = mode
    experiment.workload = {'info': 'a workload', 'monitoring_components': ['sut']}
    experiment.keep_sut = False
    experiment.monitoring_active = False
    experiment.tests_outcome.return_value = 0
    experiment.get_dashboard_pod.return_value = 'dashboard-pod'
    experiment.cluster.exec.execute_command_in_pod.return_value = ('', '', '')
    return experiment


def _commands(experiment: MagicMock) -> list[str]:
    """Commands that were executed in a pod."""
    return [c.kwargs['command'] for c in experiment.cluster.exec.execute_command_in_pod.call_args_list]


class ProcessTest(unittest.TestCase):
    """What each mode of an experiment runs."""

    #: Steps of a mode that runs something, in order.
    STEPS = ['store_workflow_results', '_work', 'evaluate_results',
             'store_workflow_results', '_show_summary_or_abort_note', 'tests_outcome']

    def process(self, mode: str) -> tuple[MagicMock, list[str], str]:
        """Run a mode: the experiment, its steps in order, and its messages."""
        experiment = _experiment(mode)
        with self.assertLogs(console.LOGGER_NAME) as logs:
            self.assertEqual(ExperimentBase.process(experiment), 0)
        steps = [c[0] for c in experiment.method_calls if c[0] in self.STEPS]
        return experiment, steps, '\n'.join(r.getMessage() for r in logs.records)

    def test_modes(self) -> None:
        for mode, stops in {
            'start': {'stop_after_benchmarking': True, 'stop_after_loading': True, 'stop_after_starting': True},
            'load': {'stop_after_benchmarking': False, 'stop_after_loading': True},
            'run': {'stop_after_benchmarking': False},
        }.items():
            with self.subTest(mode):
                experiment, steps, messages = self.process(mode)
                self.assertEqual(steps, self.STEPS)
                experiment._work.assert_called_once_with(**stops)
                self.assertIn('duration', experiment.workload)
                self.assertIn(f'has code {CODE}', messages)
                self.assertIn('a workload', messages)
                self.assertRegex(messages, r'ends at .* - \d+\.\d\ds total')

    def test_only_run_adds_clients(self) -> None:
        for mode in ('start', 'load'):
            with self.subTest(mode):
                experiment, _, _ = self.process(mode)
                experiment.add_benchmark_list.assert_called_once_with([])
                self.assertFalse(experiment.benchmarking_active)
        experiment, _, _ = self.process('run')
        experiment.add_benchmark_list.assert_not_called()

    def test_summary_runs_nothing(self) -> None:
        experiment = _experiment('summary')
        experiment.tests_outcome.return_value = 1
        self.assertEqual(ExperimentBase.process(experiment), 1)
        experiment._work.assert_not_called()
        experiment.evaluate_results.assert_not_called()
        experiment._show_summary_or_abort_note.assert_called_once_with()


class EvaluateResultsTest(unittest.TestCase):
    """The evaluation in the dashboard pod."""

    def test_without_results_only_uploads(self) -> None:
        experiment = _experiment()
        experiment.results.has_result_files.return_value = False
        with self.assertLogs(console.LOGGER_NAME, 'WARNING') as logs:
            ExperimentBase.evaluate_results(experiment)
        self.assertIn('no results to evaluate', logs.records[0].getMessage())
        experiment.evaluator.evaluate_results.assert_not_called()
        experiment.results.download_experiment_file.assert_not_called()
        experiment.results.upload_experiment_file.assert_called_once_with(filename='')

    def test_metrics_of_every_component(self) -> None:
        experiment = _experiment()
        experiment.monitoring_active = True
        ExperimentBase.evaluate_results(experiment)
        self.assertEqual(_commands(experiment), [
            f'python metrics.evaluation.py -r /results/ -db -ct {component} -e {CODE}'
            for component in ('loading', 'benchmarking', 'loader', 'benchmarker', 'sut')])
        self.assertEqual(experiment.results.method_calls[-2:], [
            call.download_experiment_file(filename=''), call.upload_experiment_file(filename='')])

    def test_logs_are_parsed_after_the_download(self) -> None:
        """The pod has the DataFrames of the previous evaluation, they must not replace the new ones."""
        experiment = _experiment()
        experiment.evaluator.workflow_errors = {'a.log': {'error': ['line']}}
        ExperimentBase.evaluate_results(experiment)
        steps = [c[0] for c in experiment.method_calls if c[0].startswith(('results.', 'evaluator.'))]
        self.assertEqual(steps, [
            'results.has_result_files', 'results.download_experiment_file', 'evaluator.evaluate_results',
            'results.upload_experiment_file'])
        self.assertEqual(experiment.workload['workflow_errors'], {'a.log': {'error': ['line']}})

    def test_cube_is_built_from_the_joined_results(self) -> None:
        for active, commands in ((True, [f'python merge.py -r /results/ -c {CODE}']), (False, [])):
            with self.subTest(benchmarking=active):
                experiment = _experiment()
                experiment.benchmarking_is_active.return_value = active
                DbmsBenchmarkerExperiment.evaluate_results(experiment)
                self.assertEqual(_commands(experiment), commands)
                experiment.build_evaluation_cube.assert_called_once_with('dashboard-pod')
                self.assertEqual(experiment.results.method_calls, [
                    call.download_experiment_file(filename=''), call.upload_experiment_file(filename='')])


class StopBenchmarkerTest(unittest.TestCase):
    """Benchmarker jobs are removed with their pods."""

    def test_jobs_and_pods_are_deleted(self) -> None:
        experiment = _experiment()
        experiment.cluster.jobs.get_jobs.return_value = ['job-1', 'job-2']
        experiment.cluster.jobs.get_job_pods.return_value = ['pod-1']
        ExperimentBase.stop_benchmarker(experiment, 'PostgreSQL-1')
        experiment.cluster.jobs.get_jobs.assert_called_once_with(
            experiment.appname, 'benchmarker', CODE, 'PostgreSQL-1')
        self.assertEqual(experiment.cluster.jobs.delete_job.call_args_list, [call('job-1'), call('job-2')])
        experiment.cluster.delete_pod.assert_called_once_with('pod-1')


class AttachWorkerTest(unittest.TestCase):
    """Workers are attached to the master once all of them are running."""

    def configuration(self, folder: str) -> MagicMock:
        """A configuration with two workers, the second of them slow to start."""
        configuration = MagicMock()
        configuration.configuration = 'Citus-1'
        configuration.code = CODE
        configuration.num_worker = 2
        configuration.num_experiment_to_apply_done = 0
        configuration.dockertemplate = {'attachWorker': 'attach {worker}.{service_sut}'}
        configuration.get_worker_name.return_value = 'workers'
        configuration.get_worker_pods.return_value = ['worker-0', 'worker-1']
        configuration.execute_command_in_pod_sut.return_value = ('', 'attached', '')
        cluster = configuration.experiment.cluster
        cluster.config = {'benchmarker': {'resultfolder': folder}}
        cluster.api.get_pods.return_value = ['master']
        cluster.api.get_pod_status.side_effect = ['Running', 'Pending', 'Running', 'Running']
        return configuration

    def test_waits_for_all_workers(self) -> None:
        with tempfile.TemporaryDirectory() as folder:
            (Path(folder) / CODE).mkdir()
            configuration = self.configuration(folder)
            SutConfiguration.attach_worker(configuration)
            self.assertEqual(configuration.wait.call_count, 2)
            self.assertEqual(configuration.execute_command_in_pod_sut.call_args_list, [
                call('attach worker-0.workers', 'master'), call('attach worker-1.workers', 'master')])
            for worker in ('worker-0', 'worker-1'):
                log = Path(folder) / CODE / f'{worker}.attach.1.log'
                self.assertEqual(log.read_text(encoding='utf-8'), 'attached')

    def test_nothing_without_workers(self) -> None:
        configuration = self.configuration('')
        configuration.num_worker = 0
        SutConfiguration.attach_worker(configuration)
        configuration.execute_command_in_pod_sut.assert_not_called()


class CleanResultFolderTest(unittest.TestCase):
    """Metrics are combined before the folders of the connections are removed."""

    def test_order(self) -> None:
        evaluator = MagicMock()
        clean_result_folder(_experiment(), evaluator)
        self.assertEqual(evaluator.method_calls, [
            *(call.transform_monitoring_results(component=component)
              for component in ('loading', 'benchmarking', 'loader', 'benchmarker', 'sut')),
            call.cleanup_connection_subfolders()])


if __name__ == '__main__':
    unittest.main()
