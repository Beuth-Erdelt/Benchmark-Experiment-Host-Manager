"""
The state of an experiment belongs to the experiment, not to the cluster object (#1015).

The folder of the configuration files (scripts and configs per DBMS) and the code
are the experiment's; the cluster only learns the code, for the result folder of
its log archive.

Authors: Patrick K. Erdelt
Copyright (C) 2026 Patrick K. Erdelt
SPDX-License-Identifier: AGPL-3.0-or-later
See LICENSE for details.
"""
import tempfile
import unittest

from bexhoma.experiments.base import ExampleExperiment, ExperimentBase

from .stubs import StubCluster


class ExperimentStateTest(unittest.TestCase):

    def setUp(self) -> None:
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.cluster = StubCluster(resultfolder=folder.name)
        self.cluster.volumes['example'] = {'id': 'example', 'initscripts': {'empty': []}}

    def test_default_folder(self) -> None:
        """Without a benchmark package, the folder is the one the cluster object used to default to."""
        experiment = ExperimentBase(cluster=self.cluster, code='41')
        self.assertEqual(experiment.experiments_configfolder, 'experiments/')

    def test_example_sets_its_folder(self) -> None:
        experiment = ExampleExperiment(cluster=self.cluster, code='42')
        self.assertEqual(experiment.experiments_configfolder, 'experiments/example')
        self.assertFalse(hasattr(self.cluster, 'experiments_configfolder'))

    def test_cluster_learns_the_code(self) -> None:
        experiment = ExperimentBase(cluster=self.cluster, code='43')
        self.assertEqual(experiment.code, '43')
        self.assertEqual(self.cluster.archive.code, '43')


if __name__ == '__main__':
    unittest.main()
