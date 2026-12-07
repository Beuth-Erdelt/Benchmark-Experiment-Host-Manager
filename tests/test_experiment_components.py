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
from bexhoma.experiments.results import ResultStore
from tests.stubs import StubCluster

#: attribute -> (class of the component, its methods and constants that must not be on ExperimentBase)
COMPONENTS = {
    'results': (ResultStore, (
        'result_filename_local', 'result_filename_remote', 'result_filename', 'has_result_files',
        'upload_experiment_file', 'upload_experiment_files', 'result_files_lock', 'upload_result_files',
        'ensure_copy_metrics_script', 'download_experiment_file', 'zip', 'record_runtime_failure',
        'runtime_test_results', 'record_runtime_gaps', 'RUNTIME_FAILURES_FILE', 'COPY_METRICS_SCRIPT')),
}

#: Names the methods had on ExperimentBase before they moved.
OLD_NAMES = ('_has_result_files', '_record_runtime_failure', '_record_runtime_gaps', '_runtime_failures_filename',
             '_read_runtime_failures', 'pod_dashboard', '_copy_metrics_script')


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
        self.assertFalse(hasattr(experiment, 'pod_dashboard'))
        self.assertEqual(os.path.normpath(experiment.results.result_filename_local('a.config')),
                         os.path.normpath(experiment.path + '/a.config'))


if __name__ == '__main__':
    unittest.main()
