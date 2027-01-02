"""
Tests for resource sweeps across every DBMS of a workload.

``-rc/-lc/-rr/-lr/-rst`` may each carry a comma list. The entry scripts build
each DBMS once, and :meth:`~bexhoma.experiments.base.ExperimentBase.expand_resource_cells`
(called by ``process()``) clones every configuration once per resource cell.
These tests build real experiments through ``tpch.run`` and ``ycsb.run``
against :class:`~tests.stubs.StubCluster`, with ``process()`` patched out, and
then expand the cells as ``process()`` would.

Authors: Patrick K. Erdelt
Copyright (C) 2026 Patrick K. Erdelt
SPDX-License-Identifier: AGPL-3.0-or-later
See LICENSE for details.
"""
import ast
import os
import collections
import contextlib
import io
import runpy
import sys
import tempfile
import unittest
from unittest import mock

from bexhoma.benchmarks.tpch import cli as tpch
from bexhoma.benchmarks.ycsb import cli as ycsb
from bexhoma.benchmarks.tpch.experiment import TpchExperiment
from bexhoma.benchmarks.ycsb.experiment import YcsbExperiment
from bexhoma.cli_args import gpu_request
from bexhoma.experiments.base import ExperimentBase
from bexhoma.object_storage import parse_stores

from .stubs import StubCluster


class _SweepStubCluster(StubCluster):
    """``StubCluster`` with the storage classes, ``ycsb`` volume and dockers these tests use."""

    def __init__(self, resultfolder: str) -> None:
        super().__init__(resultfolder)
        self.contextdata = {'clustername': 'stub'}
        self.storage_classes = ['cephcsi', 'shared']
        self.object_stores = parse_stores({'stub': {'source': 'claim', 'storage_class': 'bucket'}})
        self.volumes['ycsb'] = {'id': 'ycsb', 'initscripts': {'Schema': [], 'SchemaTenant': [], 'Checks': []}}
        for dbms in ('DatabaseService', 'PGBouncer', 'Dragonfly', 'Redis'):
            self.dockers.setdefault(dbms, {})


class _SweepTestBase(unittest.TestCase):
    experiment_class = TpchExperiment
    module = tpch

    def setUp(self) -> None:
        tmp_dir = tempfile.TemporaryDirectory()
        self.addCleanup(tmp_dir.cleanup)
        self.cluster = _SweepStubCluster(resultfolder=tmp_dir.name)
        self.captured = None

        def capture(experiment_self):
            self.captured = experiment_self

        for patch in (
            mock.patch('bexhoma.clusters.Kubernetes', return_value=self.cluster),
            mock.patch.object(self.experiment_class, 'process', capture),
        ):
            patch.start()
            self.addCleanup(patch.stop)

    def _build(self, *argv):
        args = self.module.build_parser().parse_args(['run', *argv])
        self.module.run(args)
        return self.captured

    def _expanded(self, *argv):
        experiment = self._build(*argv)
        experiment.expand_resource_cells()
        return {config.configuration: config for config in experiment.configurations}


class TpchSweepTest(_SweepTestBase):
    """Every TPC-H DBMS is swept, not only PostgreSQL and PgDuckDB."""

    def test_every_dbms_gets_one_configuration_per_cell(self):
        configs = self._expanded('-dbms', 'PostgreSQL', 'MonetDB', 'MySQL', 'MariaDB',
                                 '-rr', '32Gi,64Gi', '-lr', '32Gi,64Gi', '-rc', '8')
        self.assertEqual(sorted(configs), [
            'MariaDB-1', 'MariaDB-2', 'MonetDB-1', 'MonetDB-2',
            'MySQL-1', 'MySQL-2', 'PostgreSQL-1', 'PostgreSQL-2'])
        for name, memory in (('MonetDB-1', '32Gi'), ('MonetDB-2', '64Gi')):
            self.assertEqual(configs[name].resources['requests'], {'cpu': '8', 'memory': memory, 'gpu': 0})
            self.assertEqual(configs[name].resources['limits'], {'cpu': '0', 'memory': memory})
        self.assertEqual(configs['MonetDB-2'].alias, 'MonetDB@2')
        self.assertEqual(configs['MonetDB-2'].storage['storageConfiguration'], 'monetdb-2')

    def test_names_match_the_catalog_scopes_of_before(self):
        """``build_tpch_argv`` scopes ``--set`` to ``PostgreSQL-{cell}`` and ``PgDuckDB-{cell}``."""
        configs = self._expanded('-dbms', 'PostgreSQL', 'PgDuckDB', '-rc', '8,16', '-lc', '8,16')
        self.assertEqual(sorted(configs), ['PgDuckDB-1', 'PgDuckDB-2', 'PostgreSQL-1', 'PostgreSQL-2'])
        self.assertEqual(configs['PostgreSQL-2'].storage['storageConfiguration'], 'postgresql-2')
        self.assertEqual(configs['PgDuckDB-1'].storage['storageConfiguration'], 'PgDuckDB-1')
        self.assertEqual(configs['PostgreSQL-1'].alias, 'PostgreSQL@1')

    def test_storage_sweep_sets_the_class_per_cell(self):
        configs = self._expanded('-dbms', 'MonetDB', '-rst', 'cephcsi,shared,', '-rss', '50Gi')
        self.assertEqual(
            [(name, config.storage['storageClassName'], config.get_storage_configuration())
             for name, config in sorted(configs.items())],
            [('MonetDB-1', 'cephcsi', 'monetdb-1-cephcsi'),
             ('MonetDB-2', 'shared', 'monetdb-2-shared'),
             ('MonetDB-3', None, 'monetdb-3')])
        self.assertEqual({config.storage['storageSize'] for config in configs.values()}, {'50Gi'})

    def test_clones_do_not_share_state(self):
        configs = self._expanded('-dbms', 'MonetDB', '-rr', '32Gi,64Gi')
        first, second = configs['MonetDB-1'], configs['MonetDB-2']
        self.assertIsNot(first.loading_parameters, second.loading_parameters)
        self.assertIsNot(first.experiment_dict, second.experiment_dict)
        self.assertIs(first.experiment, second.experiment)
        self.assertIs(second.lifecycle._config, second)
        self.assertEqual(first.loading_parameters, second.loading_parameters)
        self.assertEqual(first.experiment_dict['benchmarker'], second.experiment_dict['benchmarker'])

    def test_several_configurations_of_one_dbms_keep_their_names(self):
        """A loading-pods sweep gives MonetDB twice; each is swept on its own.

        Both already share the volume ``monetdb``; per cell they still share
        one (``monetdb-1``, ``monetdb-2``), but never across cells."""
        experiment = self._build('-dbms', 'MonetDB', '-nlp', '1,2', '-rr', '32Gi,64Gi')
        originals = [config.configuration for config in experiment.configurations]
        experiment.expand_resource_cells()
        names = [config.configuration for config in experiment.configurations]
        self.assertEqual(names, [f'{original}-{cell}' for original in originals for cell in (1, 2)])
        self.assertEqual(
            [(config.storage['storageConfiguration'], config.resources['requests']['memory'])
             for config in experiment.configurations],
            [('monetdb-1', '32Gi'), ('monetdb-2', '64Gi')] * 2)

    def test_database_service_is_kept_once(self):
        configs = self._expanded('-dbms', 'MonetDB', 'DatabaseService', '-rr', '32Gi,64Gi')
        services = [config for config in configs.values() if config.docker == 'DatabaseService']
        self.assertEqual(len(services), 1)
        self.assertEqual(services[0].resources['requests']['memory'], '32Gi')

    def test_without_sweep_nothing_changes(self):
        experiment = self._build('-dbms', 'PostgreSQL', 'MonetDB', '-rr', '32Gi')
        before = [(config.configuration, config.alias) for config in experiment.configurations]
        experiment.expand_resource_cells()
        self.assertEqual([(config.configuration, config.alias) for config in experiment.configurations], before)
        self.assertEqual(experiment.configurations[0].storage['storageConfiguration'], 'postgresql')
        self.assertEqual(experiment.configurations[0].resources['requests']['memory'], '32Gi')

    def test_experiment_default_is_the_first_cell(self):
        experiment = self._build('-dbms', 'MonetDB', '-rr', '32Gi,64Gi', '-rst', 'cephcsi,shared')
        self.assertEqual(experiment.resources['requests']['memory'], '32Gi')
        self.assertEqual(experiment.storage['storageClassName'], 'cephcsi')

    def test_no_gpu_without_the_node_label(self):
        config, = self._expanded('-dbms', 'PostgreSQL').values()
        self.assertEqual(config.resources['requests']['gpu'], 0)
        self.assertEqual(config.resources['nodeSelector']['gpu'], '')
        self.assertNotIn('GPU', self.captured.workload['info'])

    def test_gpus_reach_every_configuration_of_a_sweep(self):
        configs = self._expanded('-dbms', 'PostgreSQL', '-rgt', 'a100', '-rg', '2', '-rr', '32Gi,64Gi', '-rnn', 'n1')
        self.assertEqual(sorted(configs), ['PostgreSQL-1', 'PostgreSQL-2'])
        for name, config in configs.items():
            with self.subTest(name):
                self.assertEqual(config.resources['requests']['gpu'], 2)
                self.assertEqual(config.resources['nodeSelector'],
                                 {'cpu': '', 'gpu': 'a100', 'kubernetes.io/hostname': 'n1'})
        self.assertIn('SUT requests 2 GPU(s) on a node labeled gpu=a100.', self.captured.workload['info'])

    def test_gpus_without_the_node_label_are_refused(self):
        with self.assertRaisesRegex(ValueError, 'needs the node label'):
            self._build('-dbms', 'PostgreSQL', '-rg', '2')

    def test_expanding_twice_does_nothing(self):
        experiment = self._build('-dbms', 'MonetDB', '-rr', '32Gi,64Gi')
        experiment.expand_resource_cells()
        experiment.expand_resource_cells()
        self.assertEqual(len(experiment.configurations), 2)

    def test_length_mismatch_is_refused(self):
        with self.assertRaisesRegex(ValueError, 'must share one length'):
            self._build('-dbms', 'MonetDB', '-rr', '32Gi,64Gi', '-rst', 'cephcsi,shared,')


class YcsbSweepTest(_SweepTestBase):
    """YCSB sweeps its DBMS the same way."""

    experiment_class = YcsbExperiment
    module = ycsb

    def test_every_dbms_gets_one_configuration_per_cell(self):
        configs = self._expanded('-dbms', 'PostgreSQL', 'MySQL', '-rc', '4,8', '-lc', '4,8',
                                 '-rst', 'cephcsi', '-rss', '10Gi')
        self.assertEqual(sorted(configs), ['MySQL-1', 'MySQL-2', 'PostgreSQL-1', 'PostgreSQL-2'])
        self.assertEqual(configs['PostgreSQL-2'].resources['requests']['cpu'], '8')
        self.assertEqual(configs['MySQL-1'].resources['limits']['cpu'], '4')
        self.assertEqual(configs['MySQL-2'].storage['storageConfiguration'], 'mysql-2')
        self.assertEqual(configs['MySQL-2'].storage['storageClassName'], 'cephcsi')
        self.assertEqual(configs['MySQL-2'].get_storage_configuration(), 'mysql-2-cephcsi')

    def test_catalog_resources_keep_the_gpus(self):
        args = ycsb.build_parser().parse_args(['run', '-dbms', 'PostgreSQL', '-rgt', 'a100', '-rc', '8'])
        args.apply_sut_resources = True
        ycsb.run(args)
        self.assertEqual(self.captured.configurations[0].resources['requests'],
                         {'cpu': '8', 'memory': '16Gi', 'gpu': 1})

    def test_catalog_scopes_name_the_expanded_configurations(self):
        """The ``--set`` scopes ``build_ycsb_argv`` emits land on real cells."""
        import copy
        import re
        from bexhoma import spec as catalog_spec
        from tests.test_ycsb_catalog import _BASE_SPEC
        spec = copy.deepcopy(_BASE_SPEC)
        del spec['observe']  # the stub cluster has no monitoring config
        spec['systems'] = [{'name': 'PostgreSQL', 'profile': 'analytical-ssd'}]
        spec['resources']['memory'] = [{'request': '16Gi', 'limit': '16Gi'}, {'request': '32Gi', 'limit': '32Gi'}]
        spec['resources']['storage_class'] = None
        argv = catalog_spec.build_argv(catalog_spec.load_catalog('contracts/contract_catalog.yml'), spec)
        scopes = {match.group(1) for token in argv for match in [re.search(r'@([A-Za-z0-9-]+)\.container', token)] if match}
        self.module.run(self.module.build_parser().parse_args(argv))
        self.captured.expand_resource_cells()
        names = {config.configuration for config in self.captured.configurations}
        self.assertEqual(scopes, {'PostgreSQL-1', 'PostgreSQL-2'})
        self.assertEqual(names, scopes)


class GpuRequestTest(unittest.TestCase):
    """``-rg`` and ``-rgt`` together decide what the SUT requests."""

    def test_values(self):
        for given, expected in (((None, ''), (0, '')), ((None, 'a100'), (1, 'a100')), (('0', ''), (0, '')),
                                (('0', 'a100'), (0, 'a100')), (('2', 'a100'), (2, 'a100'))):
            with self.subTest(given):
                self.assertEqual(gpu_request(*given), expected)

    def test_refused(self):
        for given in (('1', ''), ('-1', 'a100'), ('x', 'a100')):
            with self.subTest(given), self.assertRaises(ValueError):
                gpu_request(*given)


class SupportTest(unittest.TestCase):
    """Only experiments that opt in accept a sweep."""

    def test_the_workloads_opt_in(self):
        from bexhoma.benchmarks.tpcds.experiment import TpcdsExperiment
        from bexhoma.benchmarks.hammerdb.experiment import HammerdbExperiment
        from bexhoma.benchmarks.benchbase.experiment import BenchbaseExperiment
        from bexhoma.benchmarks.hardware.experiment import HardwareExperiment
        self.assertFalse(ExperimentBase.supports_storage_sweep)
        for experiment_class in (TpchExperiment, TpcdsExperiment, YcsbExperiment, HammerdbExperiment,
                                 BenchbaseExperiment, HardwareExperiment):
            with self.subTest(experiment_class.__name__):
                self.assertTrue(experiment_class.supports_storage_sweep)


class _AnyVolumes(dict):
    """``cluster.volumes`` that knows every volume, each with every init script (empty)."""

    def __missing__(self, key):
        self[key] = {'id': key, 'initscripts': collections.defaultdict(list)}
        return self[key]


class _AnyDockers(dict):
    """``cluster.dockers`` that knows every DBMS."""

    def __missing__(self, key):
        self[key] = {}
        return self[key]


def _dbms_choices(script: str) -> list:
    """Return the ``choices`` of the entry script's ``-dbms`` argument.

    The root script is a shim; its command line is the ``cli`` module of the benchmark whose
    ``entry_script`` it is.
    """
    from bexhoma.benchmarks import registry
    name = next(d.name for d in registry.descriptors() if d.entry_script == os.path.basename(script))
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    with open(os.path.join(root, 'bexhoma', 'benchmarks', name, 'cli.py'), encoding='utf-8') as file:
        tree = ast.parse(file.read())
    for node in ast.walk(tree):
        if (isinstance(node, ast.Call) and getattr(node.func, 'attr', '') == 'add_argument'
                and any(isinstance(arg, ast.Constant) and arg.value == '-dbms' for arg in node.args)):
            value = next(kw.value for kw in node.keywords if kw.arg == 'choices')
            if isinstance(value, ast.Call) and getattr(value.func, 'id', '') == 'dbms_choices':
                # derived from the descriptors of the cluster configuration
                from bexhoma.system_descriptors import dbms_choices
                return dbms_choices(ast.literal_eval(value.args[0]), 'k8s-cluster.config')
            return ast.literal_eval(value)
    raise AssertionError(f'{script} has no -dbms choices')


class EntryScriptSweepTest(unittest.TestCase):
    """Every entry script sweeps every DBMS it deploys across ``-rst``.

    Runs the real scripts (most have no ``run()`` to call) with all their
    ``-dbms`` choices against a stub cluster, ``process()`` patched to expand
    the cells as it would.
    """

    #: DBMS whose SUT bexhoma does not deploy: kept once, not swept.
    UNMANAGED = {'DatabaseService', 'YugabyteDB'}

    def run_script(self, script: str, *argv: str) -> list:
        tmp_dir = tempfile.TemporaryDirectory()
        self.addCleanup(tmp_dir.cleanup)
        cluster = _SweepStubCluster(resultfolder=tmp_dir.name)
        cluster.storage_classes = ['cephcsi', 'nvme']
        cluster.volumes = _AnyVolumes(cluster.volumes)
        cluster.dockers = _AnyDockers(cluster.dockers)
        captured = []

        def capture(experiment_self):
            experiment_self.expand_resource_cells()
            captured.append(experiment_self)

        command = [script, 'run', '-dbms', *_dbms_choices(script),
                   '-rst', 'cephcsi,nvme', '-rss', '10Gi', *argv]
        with (
            mock.patch('bexhoma.clusters.Kubernetes', return_value=cluster),
            mock.patch.object(ExperimentBase, 'process', capture),
            mock.patch.object(sys, 'argv', command),
            contextlib.redirect_stdout(io.StringIO()),
        ):
            try:
                runpy.run_path(script, run_name='__main__')
            except SystemExit as exit_:
                self.assertIn(exit_.code, (None, 0))
        self.assertEqual(len(captured), 1, f'{script} did not reach process()')
        return captured[0].configurations

    def assert_swept(self, configurations: list) -> None:
        swept = [config for config in configurations if config.docker not in self.UNMANAGED]
        self.assertTrue(swept)
        for config in swept:
            self.assertTrue(config.resource_sweep, config.configuration)
        cells = collections.defaultdict(list)
        for config in swept:
            original, _, cell = config.configuration.rpartition('-')
            cells[original].append((cell, config.storage['storageClassName']))
        for original, found in cells.items():
            with self.subTest(original):
                self.assertEqual(sorted(found), [('1', 'cephcsi'), ('2', 'nvme')])
        volumes = [config.get_storage_configuration() for config in swept
                   if config.docker != 'PGBouncer']  # the pool shares its PostgreSQL's volume
        self.assertEqual(len(volumes), len(set(volumes)), volumes)
        for config in configurations:
            if config.docker in self.UNMANAGED:
                self.assertFalse(sweeps_resources(config), config.configuration)

    def test_every_dbms_of_every_benchmark_is_swept(self):
        for script in ('tpch.py', 'tpcds.py', 'ssb.py', 'ycsb.py', 'benchbase.py', 'hammerdb.py', 'hardware.py'):
            with self.subTest(script):
                self.assert_swept(self.run_script(script))

    def test_hardware_tenants_are_swept_each(self):
        configurations = self.run_script('hardware.py', '-mtn', '2', '-mtb', 'container')
        self.assertEqual(len(configurations), 4)
        self.assert_swept(configurations)


def sweeps_resources(config) -> bool:
    """Mirror ``expand_resource_cells``' test of whether bexhoma manages a configuration's SUT."""
    return config.resource_sweep and not config.sut_service_name


if __name__ == '__main__':
    unittest.main()
