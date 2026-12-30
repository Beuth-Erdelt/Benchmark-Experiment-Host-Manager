"""
Tests of the steps the entry scripts share (``bexhoma/experiments/cli_setup.py``) and of the YCSB
configurations that depend on them.
"""
import argparse
import logging
import unittest
from unittest import mock

from bexhoma.benchmarks.ycsb import cli as ycsb
from bexhoma.benchmarks.ycsb.experiment import YcsbExperiment
from bexhoma.experiments import cli_setup

from . import test_resource_sweep


def _args(**values) -> argparse.Namespace:
    defaults = dict(debug=False, num_query_executors='1', active_queries='', aws=False, context=None, max_sut=None,
                    max_sut_experiment=None, verbose_explain=False, store_explain=False, reconnect_wait=300)
    return argparse.Namespace(**{**defaults, **values})


class CliSetupTest(unittest.TestCase):
    """Every step does what the entry scripts did on their own before."""

    def test_numbers(self) -> None:
        self.assertEqual(cli_setup.client_counts(_args(num_query_executors='1,2,8')), [1, 2, 8])
        self.assertEqual(cli_setup.client_counts(_args(num_query_executors='1,,2,')), [1, 2])
        self.assertEqual(cli_setup.client_counts(_args(num_query_executors='')), [])
        self.assertEqual(cli_setup.active_queries(_args(active_queries='3,5')), [3, 5])
        self.assertIsNone(cli_setup.active_queries(_args()))
        with self.assertRaises(ValueError):
            cli_setup.client_counts(_args(num_query_executors='a'))

    def test_debug_logging(self) -> None:
        loggers = [logging.getLogger(name) for name in cli_setup.DEBUG_LOGGERS]
        levels = [logger.level for logger in loggers]
        self.addCleanup(lambda: [logger.setLevel(level) for logger, level in zip(loggers, levels)])
        with mock.patch('logging.basicConfig') as basic_config:
            cli_setup.enable_debug_logging(_args())
            basic_config.assert_not_called()
            self.assertEqual([logger.level for logger in loggers], levels)
            cli_setup.enable_debug_logging(_args(debug=True))
            basic_config.assert_called_once_with(level=logging.DEBUG)
        self.assertEqual([logger.level for logger in loggers], [logging.DEBUG] * 2)

    def test_cluster(self) -> None:
        for aws, name in ((False, 'Kubernetes'), (True, 'AWS')):
            with self.subTest(name=name), mock.patch(f'bexhoma.clusters.{name}') as cluster_class:
                cluster_class.return_value.max_sut = None
                cluster = cli_setup.connect_cluster(_args(aws=aws, context='other'))
                cluster_class.assert_called_once_with(context='other')
                self.assertIsNone(cluster.max_sut)
                self.assertEqual(cli_setup.connect_cluster(_args(aws=aws, max_sut='3')).max_sut, 3)

    def test_experiment_settings(self) -> None:
        experiment = mock.Mock(max_sut=None)
        cli_setup.apply_experiment_settings(experiment, _args(), '30s')
        self.assertEqual((experiment.max_sut, experiment.prometheus_interval, experiment.prometheus_timeout),
                         (None, '30s', '30s'))
        cli_setup.apply_experiment_settings(experiment, _args(max_sut_experiment='2'), '10s')
        self.assertEqual((experiment.max_sut, experiment.prometheus_interval), (2, '10s'))

    def test_nodes_are_set_on_aws_only(self) -> None:
        experiment = mock.Mock()
        cli_setup.set_aws_nodes(experiment, _args(), loading='sut', benchmarking='auxiliary')
        experiment.set_nodes.assert_not_called()
        cli_setup.set_aws_nodes(experiment, _args(aws=True), loading='sut', benchmarking='auxiliary')
        experiment.set_nodes.assert_called_once_with(
            sut='sut', loading='sut', monitoring='auxiliary', benchmarking='auxiliary')

    def test_benchmarker_parameters(self) -> None:
        parameters = cli_setup.dbmsbenchmarker_parameters(_args())
        self.assertIs(parameters['DBMSBENCHMARKER_RECREATE_PARAMETER'], False)
        self.assertEqual(parameters['DBMSBENCHMARKER_RECONNECT_WAIT'], '300')
        parameters = cli_setup.dbmsbenchmarker_parameters(
            _args(recreate_parameter=True, shuffle_queries=True, debug=True))
        self.assertEqual([parameters[f'DBMSBENCHMARKER_{name}']
                          for name in ('RECREATE_PARAMETER', 'SHUFFLE_QUERIES', 'DEV')], [True, True, 1])


class YcsbOperationsTest(test_resource_sweep._SweepTestBase):
    """Every configuration loads with its own number of operations per pod."""

    experiment_class = YcsbExperiment
    module = ycsb

    def test_the_benchmark_rounds_do_not_change_the_next_dbms(self) -> None:
        # one benchmarking pod runs all operations; that number was passed to the loaders of the second DBMS
        experiment = self._build('-dbms', 'PostgreSQL', 'MySQL', 'MariaDB', '-xwl', 'a', '-sf', '1',
                                 '-nlp', '8', '-nlt', '8', '-nbp', '1', '-nbt', '8')
        self.assertEqual([config.loading_parameters['YCSB_OPERATIONS'] for config in experiment.configurations],
                         [125000] * 3)
        self.assertEqual([config.benchmarking_parameters_list[0]['YCSB_OPERATIONS']
                          for config in experiment.configurations], [1000000] * 3)


if __name__ == '__main__':
    unittest.main()
