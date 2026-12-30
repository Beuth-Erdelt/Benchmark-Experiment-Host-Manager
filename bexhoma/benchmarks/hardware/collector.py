"""
Collector for Hardware (fio/sysbench/sockperf/netperf) experiments.

Provides :class:`HardwareCollector`, a subclass of :class:`CollectorBase` that wires up
:class:`HardwareEvaluator` as the evaluator and overrides the performance aggregation
methods to handle the hardware evaluator's column layout.

Authors: Patrick K. Erdelt
Copyright (C) 2020 Patrick K. Erdelt
SPDX-License-Identifier: AGPL-3.0-or-later
See LICENSE for details.
"""
import pandas as pd

from bexhoma.collectors.base import CollectorBase
from bexhoma.benchmarks.hardware.evaluator import HardwareEvaluator

__all__ = ["HardwareCollector"]

#: fio, sysbench, sockperf and netperf result columns shown in the default
#: summary view. A given phase only ever populates one type's columns (see
#: HardwareEvaluator); the rest are absent/NaN, and this list is filtered
#: down to whatever the aggregated result actually contains in get_summary().
_SUMMARY_COLS = [
    'hardware_fio_rw', 'hardware_fio_bs', 'hardware_fio_iodepth',
    'hardware_fio_engine', 'hardware_fio_numjobs',
    'hardware_fio_read_iops', 'hardware_fio_write_iops',
    'hardware_fio_read_bw_kbps', 'hardware_fio_write_bw_kbps',
    'hardware_fio_read_lat_p95_ms', 'hardware_fio_write_lat_p95_ms',
    'hardware_fio_read_lat_p99_ms', 'hardware_fio_write_lat_p99_ms',
    'hardware_fio_read_lat_pooled_p99_ms', 'hardware_fio_write_lat_pooled_p99_ms',
    'hardware_sysbench_cpu_events_per_sec', 'hardware_sysbench_cpu_total_time_s',
    'hardware_sysbench_cpu_lat_p95_ms', 'hardware_sysbench_cpu_lat_pooled_p95_ms',
    'hardware_sysbench_memory_ops_per_sec',
    'hardware_sysbench_memory_throughput_mibps', 'hardware_sysbench_memory_lat_p95_ms',
    'hardware_sockperf_mode', 'hardware_sockperf_protocol', 'hardware_sockperf_mps',
    'hardware_sockperf_latency_avg_ms', 'hardware_sockperf_latency_p99_ms',
    'hardware_sockperf_latency_pooled_p99_ms',
    'hardware_sockperf_msg_rate_per_sec', 'hardware_sockperf_dropped_per_sec',
    'hardware_netperf_protocol', 'hardware_netperf_transaction_rate',
    'hardware_netperf_latency_avg_ms', 'hardware_netperf_latency_p99_ms',
    'hardware_netperf_instances_failed',
    'hardware_s3_size', 'hardware_s3_partsize', 'hardware_s3_objects',
    'hardware_s3_put_objects_per_sec', 'hardware_s3_put_throughput_mibps', 'hardware_s3_put_lat_p99_ms',
    'hardware_s3_put_lat_pooled_p99_ms',
    'hardware_s3_get_objects_per_sec', 'hardware_s3_get_throughput_mibps', 'hardware_s3_get_lat_p99_ms',
    'hardware_s3_get_lat_pooled_p99_ms',
    'hardware_s3_head_objects_per_sec', 'hardware_s3_list_objects_per_sec', 'hardware_s3_delete_objects_per_sec',
    'errors',
]


class HardwareCollector(CollectorBase):
    """
    Collector for Hardware (fio/sysbench/sockperf/netperf) experiments.

    Overrides :meth:`get_evaluator` to return a :class:`HardwareEvaluator` instance and
    overrides the performance aggregation methods because the hardware evaluator's
    :meth:`~bexhoma.benchmarks.hardware.evaluator.HardwareEvaluator.benchmarking_aggregate_by_parallel_pods`
    does not produce a ``connection`` column (unlike the base class expectation).
    """

    def get_evaluator(self, code: str = '') -> HardwareEvaluator:
        """
        Returns a :class:`HardwareEvaluator` instance for the given experiment code.

        :param code: Experiment identifier. Defaults to the first code in ``self.codes``.
        :type code: str
        :return: Hardware evaluator for the specified experiment.
        :rtype: HardwareEvaluator
        """
        if code == '':
            code = self.codes[0]
        return HardwareEvaluator(code=code, path=self.path)

    def get_performance_aggregated_per_phase(self, type="benchmarking") -> pd.DataFrame:  # noqa: A002 - as in CollectorBase
        """
        Combines aggregated fio performance results per phase from all experiment codes.

        Groups by the ``phase`` column (``configuration-experiment_run-client``),
        aggregating all parallel benchmark pods within the same phase into a single row.
        The result index is the code-prefixed phase identifier
        (``<code>-<configuration>-<experiment_run>-<client>``).

        :return: Combined DataFrame of aggregated fio performance metrics, one row per phase.
        :rtype: pandas.DataFrame
        """
        df_performance = pd.DataFrame()
        for code in self.codes:
            evaluation = self.get_evaluator(code)
            df = self.get_performance_single(evaluation)
            if df.empty:
                continue
            df = evaluation.benchmarking_set_datatypes(df)
            df_aggregated = evaluation.benchmarking_aggregate_by_parallel_pods(
                df, columns=['phase']
            )
            if df_aggregated.empty:
                continue
            df_aggregated.index = evaluation.code + '-' + df_aggregated.index.astype(str)
            df_aggregated['phase'] = evaluation.code + '-' + df_aggregated['phase'].astype(str)
            df_aggregated['configuration'] = (
                evaluation.code + '-' + df_aggregated['configuration'].astype(str)
            )
            df_aggregated.drop('connection', axis=1, inplace=True, errors='ignore')
            df_aggregated.drop('job', axis=1, inplace=True, errors='ignore')
            df_aggregated['code'] = df_aggregated['code'].astype(str)
            df_aggregated = df_aggregated.drop(columns=['pod'])
            df_performance = pd.concat([df_performance, df_aggregated])
        return df_performance

    def get_performance_aggregated_per_job(self, type="benchmarking") -> pd.DataFrame:  # noqa: A002 - as in CollectorBase
        """
        Combines aggregated fio performance results per job from all experiment codes.

        Groups by the ``job`` column
        (``configuration-experiment_run-client-benchmark_run``), keeping parallel
        benchmark jobs within the same phase as separate rows.  The result index is the
        code-prefixed job identifier.

        :return: Combined DataFrame of aggregated fio performance metrics, one row per job.
        :rtype: pandas.DataFrame
        """
        df_performance = pd.DataFrame()
        for code in self.codes:
            evaluation = self.get_evaluator(code)
            df = self.get_performance_single(evaluation)
            if df.empty:
                continue
            df = evaluation.benchmarking_set_datatypes(df)
            df_aggregated = evaluation.benchmarking_aggregate_by_parallel_pods(
                df, columns=['job']
            )
            if df_aggregated.empty:
                continue
            df_aggregated.index = evaluation.code + '-' + df_aggregated.index.astype(str)
            df_aggregated['phase'] = evaluation.code + '-' + df_aggregated['phase'].astype(str)
            df_aggregated['job'] = evaluation.code + '-' + df_aggregated['job'].astype(str)
            df_aggregated['configuration'] = (
                evaluation.code + '-' + df_aggregated['configuration'].astype(str)
            )
            df_aggregated.drop('connection', axis=1, inplace=True, errors='ignore')
            df_aggregated['code'] = df_aggregated['code'].astype(str)
            df_aggregated = df_aggregated.drop(columns=['pod'])
            df_performance = pd.concat([df_performance, df_aggregated])
        return df_performance

    def get_summary(self) -> pd.DataFrame:
        """
        Returns a focused comparison table of key fio/sockperf metrics across all experiment codes.

        Calls :meth:`get_performance_aggregated_per_phase` and filters to the workload
        parameter and key IOPS / bandwidth / tail-latency / message-rate columns defined
        in :data:`_SUMMARY_COLS`.  Columns absent from the aggregated result are silently skipped.

        :return: DataFrame with one row per phase and the key fio/sockperf comparison columns,
                 or an empty DataFrame when no results are available.
        :rtype: pandas.DataFrame
        """
        df = self.get_performance_aggregated_per_phase()
        if df.empty:
            return df
        visible = [col for col in _SUMMARY_COLS if col in df.columns]
        return df[visible]
