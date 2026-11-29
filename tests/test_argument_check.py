"""
One argument check for main() and the catalog path (#958, S4 of dev/plan-software-quality.md).

``argument_error()`` checks the tenancy and the thread splits a benchmark declares in its
descriptor. ``main()`` refuses with it through ``parser.error``; ``run()``, which the catalog
path calls without ``main()``, refuses with ``SystemExit`` before a cluster object exists.

Authors: Patrick K. Erdelt
Copyright (C) 2026 Patrick K. Erdelt
SPDX-License-Identifier: AGPL-3.0-or-later
See LICENSE for details.
"""
import contextlib
import copy
import io
import os
import tempfile
import unittest
from unittest import mock

import yaml

import experiment as experiment_cli
from agent.harness import submit
from bexhoma.benchmarks.registry import descriptor_of
from bexhoma.benchmarks.tpch import cli as tpch
from bexhoma.benchmarks.ycsb import cli as ycsb
from bexhoma.experiments.system_builder import argument_error

from .test_ycsb_catalog import _BASE_SPEC

_REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_CATALOG_FILE = os.path.join(_REPO, 'contracts', 'contract_catalog.yml')
_CLUSTER_CONFIG = os.path.join(_REPO, 'k8s-cluster.config')


class ArgumentErrorTest(unittest.TestCase):
    """The splits come from the descriptors, not from a list of benchmark names."""

    def test_declared_splits(self):
        self.assertEqual(descriptor_of('ycsb').thread_splits, ('loading', 'benchmarking'))
        self.assertEqual(descriptor_of('hammerdb').thread_splits, ('loading', 'benchmarking'))
        self.assertEqual(descriptor_of('benchbase').thread_splits, ('benchmarking',))
        self.assertEqual(descriptor_of('tpch').thread_splits, ())

    def test_an_uneven_split_is_named(self):
        args = ycsb.build_parser().parse_args(['run', '-dbms', 'PostgreSQL', '-nlp', '8', '-nlt', '4'])
        self.assertIn('4 threads on 8 pods', argument_error('ycsb', args, _CLUSTER_CONFIG))

    def test_an_even_split_passes(self):
        args = ycsb.build_parser().parse_args(['run', '-dbms', 'PostgreSQL', '-nlp', '8', '-nlt', '64',
                                               '-nbp', '2', '-nbt', '4'])
        self.assertEqual(argument_error('ycsb', args, _CLUSTER_CONFIG), '')

    def test_a_benchmark_without_splits_checks_only_the_tenancy(self):
        args = tpch.build_parser().parse_args(['run', '-dbms', 'PostgreSQL', '-nlp', '8', '-nlt', '4'])
        self.assertEqual(argument_error('tpch', args, _CLUSTER_CONFIG), '')
        args = tpch.build_parser().parse_args(['run', '-dbms', 'MySQL', '-mtn', '2', '-mtb', 'database', '-nlp', '2'])
        self.assertIn('MySQL does not support this tenancy in tpch', argument_error('tpch', args, _CLUSTER_CONFIG))


class RunRefusesTest(unittest.TestCase):
    """``run()`` refuses like ``main()``, before a cluster object exists."""

    def _no_cluster(self):
        reached = AssertionError('run() reached the cluster before refusing')
        return mock.patch('bexhoma.clusters.Kubernetes', side_effect=reached)

    def test_ycsb_run_refuses_an_uneven_split(self):
        args = ycsb.build_parser().parse_args(['run', '-dbms', 'PostgreSQL', '-nbp', '2', '-nbt', '1'])
        with self._no_cluster(), self.assertRaisesRegex(SystemExit, r'ycsb: .*1 threads on 2 pods'):
            ycsb.run(args)

    def test_the_catalog_path_refuses_an_uneven_split(self):
        """experiment.py builds the argv from the catalog and calls run() without main()."""
        spec = copy.deepcopy(_BASE_SPEC)
        spec['benchmarking'] = {'pods': 4, 'threads': 2}
        with tempfile.TemporaryDirectory() as folder:
            path = os.path.join(folder, 'experiment.yml')
            with open(path, 'w', encoding='utf-8') as file:
                yaml.safe_dump(spec, file)
            with self._no_cluster(), contextlib.redirect_stdout(io.StringIO()), \
                    self.assertRaisesRegex(SystemExit, r'ycsb: .*2 threads on 4 pods'):
                experiment_cli.run_experiment_yaml(path, catalog_path=_CATALOG_FILE)


class SubmitExitCodeTest(unittest.TestCase):
    """The harness adapter passes the experiment's exit code on, as experiment.py does."""

    def test_main_returns_the_exit_code_of_run(self):
        with mock.patch.object(submit, 'run', return_value=1) as run, \
                mock.patch('sys.argv', ['submit.py', 'spec.yml', '--catalog', 'c.yml', '--experiment-code', '42']):
            self.assertEqual(submit.main(), 1)
        run.assert_called_once_with('spec.yml', 'c.yml', '42')


if __name__ == '__main__':
    unittest.main()
