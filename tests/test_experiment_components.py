"""
The experiment object is split by composition (#1052): the parts are components of
their own, reached as attributes of :class:`bexhoma.experiments.base.ExperimentBase`,
and ``ExperimentBase`` has no delegates for them. A method moved to a component must
not come back to ``ExperimentBase`` or a benchmark's experiment class.

Authors: Patrick K. Erdelt
Copyright (C) 2026 Patrick K. Erdelt
SPDX-License-Identifier: AGPL-3.0-or-later
See LICENSE for details.
"""
import os
import tempfile
import unittest

from bexhoma.benchmarks import registry
from bexhoma.experiments.base import ExperimentBase
from bexhoma.experiments.main_loop import MainLoop
from bexhoma.experiments.results import ResultStore
from tests.stubs import StubCluster

#: attribute -> (class of the component, its methods and constants that must not be on ExperimentBase)
COMPONENTS = {
    'results': (ResultStore, (
        'result_filename_local', 'result_filename_remote', 'result_filename', 'has_result_files',
        'upload_experiment_file', 'upload_experiment_files', 'result_files_lock', 'upload_result_files',
        'ensure_copy_metrics_script', 'download_experiment_file', 'zip', 'record_runtime_failure',
        'runtime_test_results', 'record_runtime_gaps', 'RUNTIME_FAILURES_FILE', 'COPY_METRICS_SCRIPT')),
    'main_loop': (MainLoop, (
        '_loading_abort_reason', '_loading_idle_reason', '_loading_cpu_cores', '_unschedulable_loading_pod',
        '_start_sut_or_abort', '_abort_loading_if_needed', '_note_image_pull_waits',
        '_benchmark_start_abort_reason', '_skip_benchmark_round_if_not_started', '_waits_for_slot',
        '_prepare_next_repetition', '_sut_still_removing', '_ended_jobs', '_store_finished_job_pod',
        '_upload_ended_job_files', '_run_parallel_steps', '_next_round_position', '_release_tenant_rounds',
        '_queue_round', '_submit_round', '_end_finished_jobs', '_follow_up_wait', '_leaves_sut_running',
        'work_benchmark_list', '_note_cluster_monitoring', '_store_experiment_dicts', '_experiment_timed_out',
        '_sut_pod_counts', '_has_rounds_left', '_work_on_configuration', '_work_on_sut_not_running',
        '_sut_slot_free', '_waits_for_monitoring', '_waits_for_health', '_delay_prepare',
        '_start_loading_when_ready', '_start_loader', '_store_init_job_pods', '_start_tenant_phase',
        '_start_tenants_loading', '_start_tenants_indexing', '_print_loading_progress',
        '_waits_before_benchmarking', '_work_on_loaded', '_has_active_jobs', '_sut_pods_with_containers',
        '_store_sut_logs', '_stop_repetition', '_keep_sut', '_end_jobs_of_pass', '_loop_goes_on')),
}

#: Names the methods had on ExperimentBase before they moved.
OLD_NAMES = ('_has_result_files', '_record_runtime_failure', '_record_runtime_gaps', '_runtime_failures_filename',
             '_read_runtime_failures', 'pod_dashboard', '_copy_metrics_script', '_benchmark_rounds_starting',
             '_image_pull_waits_seen', '_follow_up_waits_in_a_row', '_jobs_ended')


def _experiment_classes():
    """ExperimentBase and all its subclasses, those of every registered benchmark included."""
    registry.descriptors()      # imports the benchmark packages
    classes, todo = set(), [ExperimentBase]
    while todo:
        cls = todo.pop()
        if cls not in classes:
            classes.add(cls)
            todo.extend(cls.__subclasses__())
    return classes


class ExperimentComponentsTest(unittest.TestCase):

    def test_methods_live_on_their_component(self):
        for attribute, (component, names) in COMPONENTS.items():
            for name in names:
                with self.subTest(component=attribute, name=name):
                    self.assertTrue(hasattr(component, name))
                    for cls in _experiment_classes():
                        self.assertFalse(hasattr(cls, name), f'{cls.__name__}.{name}')

    def test_old_names_are_gone(self):
        for name in OLD_NAMES:
            with self.subTest(name=name):
                for cls in _experiment_classes():
                    self.assertFalse(hasattr(cls, name), f'{cls.__name__}.{name}')

    def test_an_experiment_has_its_components(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        experiment = ExperimentBase(StubCluster(folder.name), code='1234567890')
        self.assertIsInstance(experiment.results, ResultStore)
        self.assertIsInstance(experiment.main_loop, MainLoop)
        self.assertFalse(hasattr(experiment, '_benchmark_rounds_starting'))
        self.assertFalse(hasattr(experiment, 'pod_dashboard'))
        self.assertEqual(os.path.normpath(experiment.results.result_filename_local('a.config')),
                         os.path.normpath(experiment.path + '/a.config'))


if __name__ == '__main__':
    unittest.main()
