"""Follow-up waits, stored job pods, joint uploads and parallel steps of the main loop (:class:`bexhoma.experiments.base.ExperimentBase`, :mod:`bexhoma.parallel_steps`).

Moved from test_fewer_calls.py (#1059).

Authors: Patrick K. Erdelt
Copyright (C) 2026 Patrick K. Erdelt
SPDX-License-Identifier: AGPL-3.0-or-later
See LICENSE for details.
"""
from __future__ import annotations

import os
import tempfile
import threading
import time
import unittest
from types import SimpleNamespace
from unittest import mock


from bexhoma.cluster_calls import (
    CallStats, stored_pods,
)
from bexhoma.experiments.base import ExperimentBase
from bexhoma.experiments.main_loop import MAX_FOLLOW_UP_WAITS_IN_A_ROW, MainLoop
from bexhoma.parallel_steps import OrderedUpload, run_steps
from bexhoma.experiments.results import ResultStore

__all__ = []


def _experiment() -> ExperimentBase:
    experiment = ExperimentBase.__new__(ExperimentBase)
    experiment.results = ResultStore(experiment)
    experiment.main_loop = MainLoop(experiment)
    experiment.cluster = mock.Mock()
    experiment.cluster.__dict__['_stored_pods'] = set()
    return experiment



class LoopTest(unittest.TestCase):
    """M10/M11/M13: fewer inspections, short waits only after own steps, one upload."""

    def test_finished_pod_is_remembered_only_when_all_files_exist(self) -> None:
        experiment = _experiment()
        cluster = experiment.cluster
        cluster.api.get_pod_containers.return_value = ['dbmsbenchmarker', '']
        cluster.archive.pod_log_exists.return_value = False
        cluster.archive.pod_description_exists.return_value = False
        experiment.main_loop._store_finished_job_pod('job', 'pod-1')
        self.assertNotIn('pod-1', stored_pods(cluster))
        cluster.archive.pod_log_exists.return_value = True
        cluster.archive.pod_description_exists.return_value = True
        experiment.main_loop._store_finished_job_pod('job', 'pod-1')
        self.assertIn('pod-1', stored_pods(cluster))
        cluster.api.get_pod_containers.reset_mock()
        experiment.main_loop._store_finished_job_pod('job', 'pod-1')
        cluster.api.get_pod_containers.assert_not_called()
        cluster.archive.store_pod_log.assert_called_with('pod-1', 'dbmsbenchmarker')

    def test_follow_up_waits_are_capped(self) -> None:
        experiment = _experiment()
        self.assertEqual(experiment.main_loop._follow_up_wait(30, 'job ended'), 0)
        experiment.main_loop._follow_up_waits_in_a_row = MAX_FOLLOW_UP_WAITS_IN_A_ROW
        self.assertEqual(experiment.main_loop._follow_up_wait(30, 'job ended'), 30)

    def test_ended_jobs_are_remembered(self) -> None:
        experiment = _experiment()
        experiment.main_loop._ended_jobs().add('job-1')
        self.assertIn('job-1', experiment.main_loop._ended_jobs())

    def test_files_of_ended_jobs_in_one_upload(self) -> None:
        experiment = _experiment()
        experiment.results.upload_experiment_files = mock.Mock()
        experiment.results.upload_experiment_file = mock.Mock()
        experiment.main_loop._upload_ended_job_files(['a.config', 'connections.config', 'b.config', 'connections.config'])
        experiment.results.upload_experiment_files.assert_called_once_with(['a.config', 'connections.config', 'b.config'])
        experiment.results.upload_experiment_file.assert_not_called()

    def test_failed_joint_upload_goes_file_by_file(self) -> None:
        experiment = _experiment()
        experiment.results.upload_experiment_files = mock.Mock(side_effect=RuntimeError('cp failed'))
        experiment.results.upload_experiment_file = mock.Mock(side_effect=[RuntimeError('a'), ''])
        with mock.patch('builtins.print'):
            experiment.main_loop._upload_ended_job_files(['a.config', 'connections.config'])
        self.assertEqual(experiment.results.upload_experiment_file.call_count, 2)
        experiment.results.upload_experiment_file = mock.Mock(side_effect=RuntimeError('connections'))
        with mock.patch('builtins.print'), self.assertRaises(RuntimeError):
            experiment.main_loop._upload_ended_job_files(['connections.config'])

    def test_end_benchmarking_collects_its_uploads(self) -> None:
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        job = 'bexhoma-benchmarker-postgresql-1-42-1-1'
        with open(os.path.join(tmp.name, f'{job}-qp9nt.dbmsbenchmarker.log'), 'w') as f:
            f.write('BEXHOMA_START:100\nBEXHOMA_END:200\n')
        with open(os.path.join(tmp.name, 'conn.config'), 'w') as f:
            f.write(str([{'name': 'conn', 'hostsystem': {}}]))
        experiment = _experiment()
        experiment.path = tmp.name
        experiment.code = '42'
        experiment.monitoring_active = False
        experiment.benchmarks = []
        experiment.evaluator = mock.Mock()
        experiment.results.upload_experiment_file = mock.Mock()
        experiment.cluster.jobs.get_jobs_labels.return_value = {job: {'start_time': '90', 'connection': 'conn'}}
        experiment.cluster.api.get_pods.return_value = ['dashboard-pod']
        config = SimpleNamespace(benchmarking_timespans=None, benchmark=None)
        pending = []
        with mock.patch('builtins.print'):
            experiment.end_benchmarking(job, config, pending_uploads=pending)
        self.assertEqual(pending, ['conn.config'])
        experiment.results.upload_experiment_file.assert_not_called()
        self.assertEqual(config.benchmarking_timespans, {'benchmarker': [(100, 200)]})

    def test_end_benchmarking_without_timing_is_a_failed_test(self) -> None:
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        job = 'bexhoma-benchmarker-postgresql-1-42-1-1'
        # a log of job ...-1-10, not of job ...-1-1
        with open(os.path.join(tmp.name, f'{job}0-qp9nt.dbmsbenchmarker.log'), 'w') as f:
            f.write('BEXHOMA_START:100\nBEXHOMA_END:200\n')
        experiment = _experiment()
        experiment.path = tmp.name
        experiment.code = '42'
        experiment.monitoring_active = False
        experiment.benchmarks = []
        experiment.evaluator = mock.Mock()
        experiment.results.upload_experiment_file = mock.Mock()
        experiment.results.record_runtime_failure = mock.Mock()
        experiment.cluster.jobs.get_jobs_labels.return_value = {job: {'start_time': '90', 'connection': 'conn'}}
        config = SimpleNamespace(benchmarking_timespans=None, benchmark=None)
        with mock.patch('builtins.print'):
            experiment.end_benchmarking(job, config, pending_uploads=[])
        experiment.results.record_runtime_failure.assert_called_once_with(f'Start and end times of job {job}')
        self.assertIsNone(config.benchmarking_timespans)



class ParallelStepsTest(unittest.TestCase):
    """M6: steps of several configurations side by side, shared files safe."""

    def test_one_worker_runs_in_order_in_this_thread(self) -> None:
        seen = []
        steps = [lambda i=i: seen.append((i, threading.get_ident())) or i for i in range(3)]
        self.assertEqual(run_steps(steps, max_workers=1), [0, 1, 2])
        self.assertEqual(seen, [(i, threading.get_ident()) for i in range(3)])

    def test_steps_run_at_the_same_time(self) -> None:
        barrier = threading.Barrier(3, timeout=5)
        self.assertEqual(run_steps([lambda i=i: barrier.wait() * 0 + i for i in range(3)], max_workers=3), [0, 1, 2])

    def test_every_step_ends_before_the_first_error_is_raised(self) -> None:
        done = []

        def fails() -> None:
            raise RuntimeError('first')

        def slow() -> None:
            time.sleep(0.2)
            done.append('slow')
        with self.assertRaisesRegex(RuntimeError, 'first'):
            run_steps([fails, slow], max_workers=2)
        self.assertEqual(done, ['slow'])

    def test_ordered_upload_ends_with_the_newest_content(self) -> None:
        local = {'connections.config': 0}
        pod = {}
        uploads = []
        lock = threading.Lock()

        def upload_files(names: list) -> None:
            copy = dict(local)              # read when the upload starts
            time.sleep(0.05)
            pod.update(copy)
            uploads.append(names)
        uploader = OrderedUpload(upload_files)

        def step(i: int) -> None:
            with lock:                      # the result files lock; each write is a newer version
                local['connections.config'] += 1
                mine = local['connections.config']
            uploader.upload(['connections.config', f'c{i}.config'])
            # back from upload(): the pod has this step's version or a newer one
            self.assertGreaterEqual(pod['connections.config'], mine)
        run_steps([lambda i=i: step(i) for i in range(1, 9)], max_workers=8)
        self.assertEqual(pod['connections.config'], local['connections.config'])
        self.assertLess(len(uploads), 8)
        self.assertEqual({name for names in uploads for name in names},
                         {'connections.config'} | {f'c{i}.config' for i in range(1, 9)})

    def test_ordered_upload_error_reaches_the_requests_of_its_upload_only(self) -> None:
        calls = []

        def upload_files(names: list) -> None:
            calls.append(names)
            if len(calls) == 1:
                raise RuntimeError('cp failed')
        uploader = OrderedUpload(upload_files)
        with self.assertRaisesRegex(RuntimeError, 'cp failed'):
            uploader.upload(['a'])
        uploader.upload(['b'])
        self.assertEqual(calls, [['a'], ['b']])

    def test_call_stats_of_the_own_thread(self) -> None:
        stats = CallStats()
        before = stats.snapshot(own_thread=True)
        stats.record_kubectl(1.0)
        other = threading.Thread(target=stats.record_kubectl, args=(5.0,))
        other.start()
        other.join()
        self.assertEqual(stats.since(before, own_thread=True), "1 kubectl calls 1.0s, 0 API requests 0.0s")
        self.assertEqual(stats.snapshot()[0], 2)

    def test_end_finished_jobs_of_one_configuration(self) -> None:
        experiment = _experiment()
        experiment.code = '42'
        experiment.end_benchmarking = mock.Mock()
        cluster = experiment.cluster
        cluster.jobs.get_jobs.return_value = ['job-done', 'job-running', 'job-gone']
        cluster.jobs.get_job_pods.return_value = []
        cluster.jobs.get_job_status.side_effect = lambda job: job == 'job-done'
        cluster.jobs.get_job_failed.return_value = False
        experiment.main_loop._ended_jobs().add('job-gone')
        config = SimpleNamespace(configuration='PostgreSQL-1', host=mock.Mock())
        uploads = []
        running, incomplete, ended = experiment.main_loop._end_finished_jobs(config, 'batch', uploads)
        self.assertEqual((running, incomplete, ended), (True, True, ['job-done']))
        experiment.end_benchmarking.assert_called_once_with('job-done', config, fetch_batch='batch', pending_uploads=uploads)
        cluster.jobs.delete_job.assert_called_once_with('job-done')
        self.assertIn('job-done', experiment.main_loop._ended_jobs())

    def test_a_failed_job_is_ended_and_recorded_instead_of_waited_for(self) -> None:
        experiment = _experiment()
        experiment.code = '42'
        experiment.end_benchmarking = mock.Mock()
        experiment._runtime_test_results = []
        cluster = experiment.cluster
        cluster.jobs.get_jobs.return_value = ['job-failed', 'job-running']
        cluster.jobs.get_job_pods.return_value = []
        cluster.jobs.get_job_status.return_value = False
        cluster.jobs.get_job_failed.side_effect = lambda job: job == 'job-failed'
        config = SimpleNamespace(configuration='PostgreSQL-1', host=mock.Mock())
        with mock.patch('builtins.print'):
            running, incomplete, ended = experiment.main_loop._end_finished_jobs(config, 'batch', [])
        self.assertEqual((running, incomplete, ended), (True, True, ['job-failed']))
        cluster.jobs.delete_job.assert_called_once_with('job-failed')
        self.assertEqual(len(experiment._runtime_test_results), 1)
        self.assertFalse(experiment._runtime_test_results[0][0])
        self.assertIn('job-failed', experiment._runtime_test_results[0][1])

    def test_submit_round_runs_every_entry_and_starts_the_timer(self) -> None:
        experiment = _experiment()
        experiment.resetscript_active = False
        experiment.main_loop._benchmark_rounds_starting = {}
        config = SimpleNamespace(configuration='PostgreSQL-1', runner=mock.Mock(), benchmarking_parameters={})
        entries = [{'parallelism': 2, 'parameters': {'SF': '1'}}, {'parallelism': 1, 'template': 't.yml'}]
        with mock.patch('builtins.print'):
            experiment.main_loop._submit_round(config, entries, '1', '3', 'key', 'batch')
        calls = config.runner.run_pod.call_args_list
        self.assertEqual([call.args[0].connection for call in calls], ['postgresql-1-1-3-1', 'postgresql-1-1-3-2'])
        self.assertEqual(calls[1].args[0].template_override, 't.yml')
        self.assertEqual(calls[0].kwargs['fetch_batch'], 'batch')
        self.assertEqual(experiment.main_loop._benchmark_rounds_starting['PostgreSQL-1'][0], 'key')

    def test_parallel_steps_summary_only_for_several(self) -> None:
        experiment = _experiment()
        experiment.max_parallel_steps = 4
        with mock.patch('builtins.print') as printed:
            self.assertEqual(experiment.main_loop._run_parallel_steps([lambda: 1], "submitted {} rounds"), [1])
            printed.assert_not_called()
            experiment.main_loop._run_parallel_steps([lambda: 1, lambda: 2], "submitted {} rounds")
        self.assertIn('submitted 2 rounds', printed.call_args.args[0])

    def test_result_files_are_uploaded_in_order(self) -> None:
        experiment = _experiment()
        experiment.results.upload_experiment_files = mock.Mock()
        experiment.results.upload_result_files(['connections.config', 'a.config'])
        experiment.results.upload_experiment_files.assert_called_once_with(['connections.config', 'a.config'])


if __name__ == '__main__':
    unittest.main()
