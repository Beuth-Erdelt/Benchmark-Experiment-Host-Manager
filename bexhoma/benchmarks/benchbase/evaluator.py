"""
Evaluator for Benchbase experiments.

Provides :class:`BenchbaseEvaluator`, which extends :class:`LogEvaluator` to parse and
aggregate throughput and latency results produced by the Benchbase
benchmarking tool.

Authors: Patrick K. Erdelt
Copyright (C) 2020 Patrick K. Erdelt
SPDX-License-Identifier: AGPL-3.0-or-later
See LICENSE for details.
"""
import pandas as pd
from typing import Any
import os
import re
import json
import traceback
from datetime import datetime
import glob
from bexhoma import console
from bexhoma.evaluators.base import natural_sort, natural_sort_rows
from bexhoma.evaluators.logger import LogEvaluator
from bexhoma.evaluators.pooling import (HISTOGRAM_COLUMN, PERCENTILES, operation_counts, pooled_percentiles,
                                        weighted_mean)
pd.set_option("display.max_rows", None)
pd.set_option('display.max_colwidth', None)

__all__ = ["BenchbaseEvaluator"]


def summary_json_from_block(block):
    """
    Returns the JSON object of a ``####BEXHOMA####`` result block.

    The pod log merges stdout and stderr, so lines written to stderr (such
    as the ``real``/``user``/``sys`` lines of ``time``) can land inside the
    block. Only the text from the first ``{`` to the last ``}`` is parsed.

    :param block: Text between the two ``####BEXHOMA####`` markers.
    :type block: str
    :return: The parsed summary.
    :rtype: dict
    """
    start = block.find('{')
    end = block.rfind('}')
    if start < 0 or end < start:
        raise ValueError("no JSON object between the ####BEXHOMA#### markers")
    return json.loads(block[start:end+1])


def _pooled_latencies(grp: pd.DataFrame) -> dict:
    """
    Latency percentiles over all transactions of the pods of a group.

    They need the histograms in the logs: the columns are absent when no pod of the experiment has
    one, and NaN when a pod of the group has none.

    :param grp: Rows of the pods of one group.
    :return: ``Latency Distribution.pooled 99th Percentile Latency (microseconds)`` etc. over all
             transactions, and ``Latency Distribution.<type>.pooled ...`` per transaction type.
    """
    if HISTOGRAM_COLUMN not in grp.columns:
        return {}
    percentiles = {'': {}, **(pooled_percentiles(grp[HISTOGRAM_COLUMN], total='') or {})}
    return {f"Latency Distribution.{name + '.' if name else ''}pooled {label[1:]}th Percentile Latency (microseconds)":
            values.get(label, float('nan'))
            for name, values in percentiles.items() for label in PERCENTILES}


def ran_with_warmup(df: pd.DataFrame) -> pd.Series:
    """
    Whether the pod of each row ran with a warmup (``-xwu``).

    The goodput of Benchbase is then too high: it divides all successful transactions, including those
    of the warmup, by the measured time. The logs do not hold the number without the warmup.

    :param df: Per-pod benchmarking rows; without the column ``warmup`` (older results) there was none.
    :return: One boolean per row.
    """
    if 'warmup' not in df.columns:
        return pd.Series(False, index=df.index)
    return pd.to_numeric(df['warmup'], errors='coerce') > 0


class BenchbaseEvaluator(LogEvaluator):
    """
    Evaluator for a Benchbase experiment.

    Parses per-pod log files to extract throughput, goodput, and latency
    distribution results produced by the Benchbase benchmarking tool.
    Also provides time-series access to per-second throughput metrics via
    :meth:`get_benchmark_logs_timeseries_df_aggregated` and
    :meth:`get_benchmark_logs_timeseries_df_single`.

    :param code: Experiment identifier — also the name of the result sub-folder.
    :param path: Root path that contains the result folders.
    :param include_loading: Whether loading-phase results are expected.
    :param include_benchmarking: Whether benchmarking-phase results are expected.
    """
    #: Benchbase's names for the common columns.
    column_names = {'terminals': 'threads', 'num_errors': 'errors', 'sf': 'SF'}

    RESULTS_PER_POD = True
    def get_threads(self, loading_parameters):
        """
        Returns the number of Benchbase loader threads from ``BENCHBASE_LOADER_THREADS``.

        ``0`` means one thread per processor of the loader pod. Results written before
        ``-nlt`` reached the loader carry ``BENCHBASE_TERMINALS`` instead.

        :param loading_parameters: The connection's ``loading_parameters`` dict.
        :type loading_parameters: dict
        :return: Loader thread count, or ``0`` when not set.
        :rtype: int
        """
        if 'BENCHBASE_LOADER_THREADS' in loading_parameters:
            return loading_parameters['BENCHBASE_LOADER_THREADS']
        return loading_parameters.get('BENCHBASE_TERMINALS', 0)

    def log_to_df(self, filename):
        """
        Parses a Benchbase pod log file into a single-row DataFrame.

        Extracts connection metadata (including ``tenant_id`` from the
        ``BEXHOMA_TENANT_ID`` stdout line), benchmark parameters, and the JSON result
        block embedded between ``####BEXHOMA####`` markers. Returns an empty DataFrame
        when the log is incomplete (e.g. the start time has already passed).

        :param filename: Absolute path to the log file.
        :type filename: str
        :return: Single-row DataFrame of benchmarking results, or empty on failure.
        :rtype: pandas.DataFrame
        """
        # test for known errors
        LogEvaluator.log_to_df(self, filename)
        df_header = pd.DataFrame()
        # extract status and result fields
        try:
            with open(filename) as f:
                lines = f.readlines()
            stdout = "".join(lines)
            pod_name = filename[filename.rindex("-")+1:-len(".log")]
            connection_name = re.findall('BEXHOMA_CONNECTION:(.+?)\n', stdout)[0]
            duration = re.findall('BEXHOMA_DURATION:(.+?)\n', stdout)[0]
            configuration_name = re.findall('BEXHOMA_CONFIGURATION:(.+?)\n', stdout)[0]
            experiment_run = re.findall('BEXHOMA_EXPERIMENT_RUN:(.+?)\n', stdout)[0]
            client = re.findall('BEXHOMA_CLIENT:(.+?)\n', stdout)[0]
            benchmark_run: Any = re.findall('BEXHOMA_BENCHMARK_RUN:(.+?)\n', stdout)
            benchmark_run = benchmark_run[0] if benchmark_run else '1'
            code = re.findall('BEXHOMA_EXPERIMENT:(.+?)\n', stdout)[0]
            error_timesynch = re.findall('start time has already passed', stdout)
            if len(error_timesynch) > 0:
                # log is incomplete
                return pd.DataFrame()
            pod_count = re.findall('BEXHOMA_NUM_PODS:(.+?)\n', stdout)[0]
            bench = re.findall('BENCHBASE_BENCH:(.+?)\n', stdout)[0]
            profile = re.findall('BENCHBASE_PROFILE:(.+?)\n', stdout)[0]
            target = re.findall('BENCHBASE_TARGET:(.+?)\n', stdout)[0]
            if target == "unlimited":
                target = 0
            time = re.findall('BENCHBASE_TIME:(.+?)\n', stdout)[0]
            warmup: Any = re.findall('BENCHBASE_WARMUP:(.+?)\n', stdout)
            warmup = warmup[0] if warmup else '0'   # missing in logs of older images
            batchsize = re.findall('BENCHBASE_BATCHSIZE:(.+?)\n', stdout)[0]
            keyandthink = re.findall('BENCHBASE_KEY_AND_THINK:(.+?)\n', stdout)[0]
            child = re.findall('BEXHOMA_CHILD:(.+?)\n', stdout)[0]
            sf = re.findall('SF:(.+?)\n', stdout)[0]
            tenant_id_match = re.findall(r'BEXHOMA_TENANT_ID:(\d+)', stdout)
            tenant_id = int(tenant_id_match[0]) if tenant_id_match else -1
            errors = re.findall('error code', stdout)
            num_errors = len(errors)
            phase = (configuration_name + '-' + experiment_run + '-' + client).lower()
            job = connection_name
            connection = (configuration_name + '-' + experiment_run + '-' + client + '-' + benchmark_run + '-' + child).lower()
            header = {
                'connection': connection,
                'phase': phase,
                'job': job,
                'configuration': configuration_name,
                'experiment_run': experiment_run,
                'code': code,
                'client': client,
                'benchmark_run': benchmark_run,
                'pod': pod_name,
                'pod_count': pod_count,
                'bench': bench,
                'profile': profile,
                'target': target,
                'time': time,
                'warmup': warmup,
                'batchsize': batchsize,
                'sf': int(sf),
                'num_errors': num_errors,
                'duration': duration,
                'efficiency': 0.0,
                'child': child,
                'tenant_id': tenant_id,
            }
            df_header = pd.DataFrame(header, index=[0])
            if True: # num_errors == 0:
                log = re.findall('####BEXHOMA####(.+?)####BEXHOMA####', stdout, re.DOTALL)
                if len(log) > 0:
                    result = summary_json_from_block(log[0])
                    df = pd.json_normalize(result)
                    df = pd.concat([df_header, df], axis=1)
                    df.index.name = connection #connection_name
                    if keyandthink == "true" and bench == "tpcc":
                        df["efficiency"] = 0.45 * 60. * 100. * df['Goodput (requests/second)'] / 12.86 / df['sf']
                    return df
                else:
                    console.warning(f"no results found in log file {filename}")
                    return df_header
            else:
                return df_header
        except Exception as e:
            console.error(e)
            console.error(traceback.format_exc())
            return df_header
    def drop_rows_without_results(self, df):
        """
        Removes rows of pods that left no benchbase result.

        :meth:`log_to_df` returns only the header columns when a pod's log
        holds no result JSON (e.g. the DBMS refused the connection). Those
        rows cannot be typed by :meth:`benchmarking_set_datatypes`, so the
        summary leaves them out and names them instead.

        :param df: DataFrame of raw benchmarking results.
        :type df: pandas.DataFrame
        :return: DataFrame with only the rows that carry results.
        :rtype: pandas.DataFrame
        """
        has_result = self._has_result(df)
        for pod in df.loc[~has_result, 'pod'] if 'pod' in df.columns else []:
            console.warning(f"no benchbase results for pod {pod}, left out of the summary")
        return df[has_result]
    @staticmethod
    def _has_result(df):
        """Whether each row of :meth:`log_to_df` holds a result (its JSON gave the scale factor)."""
        if 'scalefactor' in df.columns:
            return df['scalefactor'].notna()
        return pd.Series(False, index=df.index)
    def rows_with_results(self, df):
        """
        Rows that carry a benchbase result (see :meth:`drop_rows_without_results`), without printing.

        :param df: Raw per-pod benchmarking rows.
        :rtype: pandas.DataFrame
        """
        return df[self._has_result(df)]
    def benchmarking_set_datatypes(self, df):
        """
        Casts all benchmarking result columns to their appropriate data types.

        Adds a ``tenant_id`` column (value ``-1``) and a ``warmup`` column (value ``0``)
        when absent so that DataFrames of older result folders remain compatible.

        Goodput and efficiency of pods with a warmup become NaN, see :func:`ran_with_warmup`.

        :param df: DataFrame of raw benchmarking results.
        :type df: pandas.DataFrame
        :return: DataFrame with columns cast to correct types.
        :rtype: pandas.DataFrame
        """
        if 'tenant_id' not in df.columns:
            df = df.assign(tenant_id=-1)
        if 'warmup' not in df.columns:
            df = df.assign(warmup=0)
        df_typed = df.astype({
            'connection':'str',
            'phase':'str',
            'job':'str',
            'configuration':'str',
            'experiment_run':'int',
            'duration':'int',
            'client':'int',
            'benchmark_run':'int',
            'code': 'int',
            'pod':'str',
            'pod_count':'int',
            'bench':'str',
            'profile':'str',
            'target':'int',
            'time':'float',
            'warmup':'float',
            'batchsize':'int',
            'SF':'int',
            'errors':'int',
            'scalefactor':'int',
            'Current Timestamp (milliseconds)':'str',
            'Benchmark Type':'str',
            'isolation':'str',
            'DBMS Version':'str',
            'Goodput (requests/second)':'float',
            'threads':'int',
            'DBMS Type':'str',
            'Throughput (requests/second)':'float',
            'Latency Distribution.95th Percentile Latency (microseconds)':'float',
            'Latency Distribution.Maximum Latency (microseconds)':'float',
            'Latency Distribution.Median Latency (microseconds)':'float',
            'Latency Distribution.Minimum Latency (microseconds)':'float',
            'Latency Distribution.25th Percentile Latency (microseconds)':'float',
            'Latency Distribution.90th Percentile Latency (microseconds)':'float',
            'Latency Distribution.99th Percentile Latency (microseconds)':'float',
            'Latency Distribution.75th Percentile Latency (microseconds)':'float',
            'Latency Distribution.Average Latency (microseconds)':'float',
            'efficiency': 'float',
            'child': 'int',
            'tenant_id': 'int',
        })
        df_typed.loc[ran_with_warmup(df_typed), ['Goodput (requests/second)', 'efficiency']] = float('nan')
        return df_typed
    def benchmarking_aggregate_by_parallel_pods(self, df, columns=None):
        """
        Aggregates parallel-pod result rows into one row per group.

        Groups the typed benchmarking DataFrame by ``columns`` and applies
        per-metric aggregation functions (sum for throughput, max for latency
        percentiles, average latency weighted by the requests of each pod, etc.).

        The ``phase`` column holds the phase identifier
        (``configuration-experiment_run-client``) and the ``job`` column holds the
        job identifier (``configuration-experiment_run-client-benchmark_run``).

        The default ``columns=['phase']`` groups by phase, producing one row per phase
        (all jobs within a phase merged).  To keep one row per job, pass
        ``columns=['job']``.

        :param df: Typed benchmarking DataFrame (output of :meth:`benchmarking_set_datatypes`).
        :type df: pandas.DataFrame
        :param columns: Grouping columns (default ``['phase']``).
        :type columns: list[str]
        :return: Aggregated DataFrame with one row per group.
        :rtype: pandas.DataFrame
        """
        if columns is None:
            columns = ["phase"]
        df_aggregated = pd.DataFrame()
        for key, grp in df.groupby(columns):
            aggregate = {
                'connection':'max',
                'job':'max',
                'client':'max',
                'benchmark_run':'max',
                'code':'max',
                'pod':'sum',
                'pod_count':'count',
                'duration':'max',
                'bench':'max',
                'profile':'max',
                'target':'sum',
                'time':'max',
                'warmup':'max',
                'batchsize':'mean',
                'SF':'max',
                'errors':'sum',
                'scalefactor':'max',
                'Current Timestamp (milliseconds)':'max',
                'Benchmark Type':'max',
                'isolation':'max',
                'DBMS Version':'max',
                'Goodput (requests/second)':'sum',
                'threads':'sum',
                'DBMS Type':'max',
                'Throughput (requests/second)':'sum',
                'Latency Distribution.95th Percentile Latency (microseconds)':'max',
                'Latency Distribution.Maximum Latency (microseconds)':'max',
                'Latency Distribution.Median Latency (microseconds)':'max',
                'Latency Distribution.Minimum Latency (microseconds)':'min',
                'Latency Distribution.25th Percentile Latency (microseconds)':'max',
                'Latency Distribution.90th Percentile Latency (microseconds)':'max',
                'Latency Distribution.99th Percentile Latency (microseconds)':'max',
                'Latency Distribution.75th Percentile Latency (microseconds)':'max',
                'efficiency': 'sum',
                'child': 'count',
                'tenant_id': 'min',
            }
            dict_grp = dict()
            dict_grp['phase'] = grp['phase'].iloc[0]
            dict_grp['job'] = grp['job'].iloc[0]
            dict_grp['configuration'] = grp['configuration'].iloc[0]
            dict_grp['experiment_run'] = grp['experiment_run'].iloc[0]
            dict_grp = {**dict_grp, **grp.agg(aggregate)}
            # sum of pandas takes NaN as 0: without the goodput of a pod there is none for the group
            dict_grp['Goodput (requests/second)'] = grp['Goodput (requests/second)'].sum(skipna=False)
            # all pods run equally long, so the throughput stands in for a missing request count
            weight = 'Measured Requests' if 'Measured Requests' in grp.columns else 'Throughput (requests/second)'
            average = 'Latency Distribution.Average Latency (microseconds)'
            dict_grp[average] = weighted_mean(grp[average], grp[weight])
            dict_grp.update(_pooled_latencies(grp))
            key_index = "-".join(map(str, key))
            df_grp = pd.DataFrame(dict_grp, index=[key_index])
            df_aggregated = pd.concat([df_aggregated, df_grp])
        # efficiency is only valid for TPC-C runs where vusers == 10 × SF
        tpcc_mask = (df_aggregated['SF'] * 10 == df_aggregated['threads']) & (df_aggregated['efficiency'] != 0.) & (df_aggregated['bench'] == "tpcc")
        df_aggregated['efficiency'] = 0.
        df_aggregated.loc[tpcc_mask, 'efficiency'] = (
            0.45 * 60. * 100. * df_aggregated['Goodput (requests/second)'] / 12.86 / df_aggregated['SF']
        )
        df_aggregated.loc[df_aggregated['Goodput (requests/second)'].isna(), 'efficiency'] = float('nan')
        return df_aggregated
    def parse_log_file(self, file_path):
        """
        Parses a Benchbase log file into a list of per-second throughput records.

        Each ``[INFO]`` log line that contains a ``Throughput:`` entry is converted
        into a dict with keys ``second`` (elapsed time) and ``throughput``.

        :param file_path: Absolute path to the Benchbase log file.
        :type file_path: str
        :return: List of ``{'second': int, 'throughput': float}`` dicts.
        :rtype: list[dict]
        """
        datetime_first_measure: datetime | None = None
        def parse_string(log):
            nonlocal datetime_first_measure
            try:
                # Extract the date and time
                pattern = r'\[INFO\s*\]\s*(\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2},\d+)\s*\[([\w-]+)\].*?Throughput:\s*([\d\.]+) txn/sec'
                match = re.match(pattern, log)
                if match is None:
                    return None
                date_time, thread_id, throughput = match.groups()
                fmt = '%Y-%m-%d %H:%M:%S,%f'
                dt = datetime.strptime(date_time, fmt)
                if datetime_first_measure is None:
                    datetime_first_measure = dt
                second = int((dt - datetime_first_measure).total_seconds())
                return {
                    "second": second,
                    "throughput": float(throughput),
                }
            except Exception:
                return None
        results = []
        with open(file_path, 'r') as file:
            for line in file:
                parsed_data = parse_string(line.strip())
                if parsed_data:
                    results.append(parsed_data)
        return results
    def benchmark_logs_to_timeseries_df(self, list_logs, metric="throughput", aggregate=True):
        """
        Parses Benchbase log files for the given pod IDs and assembles a time-series DataFrame.

        Each pod ID in ``list_logs`` is resolved to matching log files via a glob pattern.
        When ``aggregate`` is ``True`` the per-second metric values from all pods are
        combined into a single DataFrame: percentile/max metrics use the element-wise
        maximum, minimum metrics use the element-wise minimum, and all others are summed.
        When ``aggregate`` is ``False`` a list of per-pod DataFrames is returned instead.

        :param list_logs: Pod IDs (short suffixes) used to locate matching log files.
        :type list_logs: list[str]
        :param metric: Metric column to extract (default ``'throughput'``).
        :type metric: str
        :param aggregate: Whether to aggregate all pod DataFrames into one.
        :type aggregate: bool
        :return: Aggregated DataFrame indexed by ``'second'`` (with an ``'avg'`` column
                 appended) when ``aggregate`` is ``True``, or a list of per-pod DataFrames.
        :rtype: pandas.DataFrame or list[pandas.DataFrame]
        """
        column = metric
        remove_first = 0
        remove_last = 0
        def find_matching_files(directory, pattern):
            return glob.glob(os.path.abspath(os.path.normpath(os.path.join(directory, pattern))))
        if not aggregate:
            df_total: Any = []
        else:
            df_total = pd.DataFrame()
        num_logs = 0
        for file_logs in list_logs:
            pattern = f'bexhoma-benchmarker-*-{file_logs}.log'
            matching_files = find_matching_files(self.path, pattern)
            for file in matching_files:
                num_logs = num_logs + 1
                parsed_results = self.parse_log_file(file)
                if not parsed_results:
                    # no status lines: Benchbase ran without --interval-monitor (-xli 0)
                    continue
                df = pd.DataFrame(parsed_results)
                df = df.set_index('second')
                df = df.groupby(df.index).last()  # collapse duplicate timestamps
                if remove_first > 0:
                    df = df.iloc[remove_first:]
                if remove_last > 0:
                    df = df.iloc[:-remove_last]
                if not aggregate:
                    df_total.append(df.copy())
                else:
                    if df_total.empty:
                        df_total = df.copy()
                    else:
                        if "9" in metric or "Max" in metric:
                            df_total[column] = df_total[column].combine(df[column], lambda x, y: x if (x > y and pd.notna(x) and pd.notna(y)) or (pd.notna(x) and not pd.notna(y)) else y)
                        elif "Min" in metric:
                            df_total[column] = df_total[column].combine(df[column], lambda x, y: x if (x < y and pd.notna(x) and pd.notna(y)) or (pd.notna(x) and not pd.notna(y)) else y)
                        else:
                            df_total = df_total.add(df, fill_value=0)
        if aggregate and not df_total.empty:
            df_total['avg'] = int(df_total[column].mean())
        return df_total
    def get_benchmark_logs_timeseries_df_aggregated(self, metric="throughput", configuration="", client='1', experiment_run='1'):
        """
        Returns a DataFrame of time series of a metric for the benchmarking phase,
        aggregated over all pods per second.

        Retrieves pod IDs from :meth:`get_df_benchmarking` filtered by the given
        ``configuration``, ``client``, and ``experiment_run``, then delegates to
        :meth:`benchmark_logs_to_timeseries_df` with ``aggregate=True``.

        :param metric: Metric column to extract (default ``'throughput'``).
        :type metric: str
        :param configuration: Configuration name (e.g. ``'PostgreSQL-64-8-65536'``).
        :type configuration: str
        :param client: Client number (default ``'1'``).
        :type client: str or int
        :param experiment_run: Experiment run number (default ``'1'``).
        :type experiment_run: str or int
        :return: DataFrame indexed by ``'second'`` with the metric and an ``'avg'`` column.
        :rtype: pandas.DataFrame
        """
        client = str(client)
        df = self.get_df_benchmarking()
        list_logs = df[(df['client'] == str(client)) & (df['configuration'] == configuration) & (df['experiment_run'] == str(experiment_run))]['pod'].tolist()
        df_total = self.benchmark_logs_to_timeseries_df(list_logs, metric=metric, aggregate=True)
        return df_total
    def get_benchmark_logs_timeseries_df_single(self, metric="throughput", configuration="", client='1', experiment_run='1'):
        """
        Returns a list of DataFrames of time series of a metric for the benchmarking
        phase, one per pod.

        Retrieves pod IDs from :meth:`get_df_benchmarking` filtered by the given
        ``configuration``, ``client``, and ``experiment_run``, then delegates to
        :meth:`benchmark_logs_to_timeseries_df` with ``aggregate=False``.

        :param metric: Metric column to extract (default ``'throughput'``).
        :type metric: str
        :param configuration: Configuration name (e.g. ``'PostgreSQL-64-8-65536'``).
        :type configuration: str
        :param client: Client number (default ``'1'``).
        :type client: str or int
        :param experiment_run: Experiment run number (default ``'1'``).
        :type experiment_run: str or int
        :return: List of DataFrames, one per pod, each indexed by ``'second'``.
        :rtype: list[pandas.DataFrame]
        """
        client = str(client)
        df = self.get_df_benchmarking()
        list_logs = df[(df['client'] == str(client)) & (df['configuration'] == configuration) & (df['experiment_run'] == str(experiment_run))]['pod'].tolist()
        df_total = self.benchmark_logs_to_timeseries_df(list_logs, metric=metric, aggregate=False)
        return df_total
    def get_summary_benchmark_per_connection(self):
        """
        Returns benchmarking results with one row per pod, filtered to the key
        display columns.

        Applies :meth:`benchmarking_set_datatypes` and selects the columns used
        for the per-connection summary table (experiment run, terminals, target,
        client, child, time, errors, throughput, goodput, efficiency, and
        latency percentiles), then naturally sorts by the connection name.

        :return: DataFrame indexed as ``"connection"`` with one row per pod, or an
                 empty DataFrame if there are no benchmarking results.
        :rtype: pandas.DataFrame
        """
        df = self.drop_rows_without_results(self.get_df_benchmarking())
        if df.empty:
            return pd.DataFrame()
        columns = ["phase", "job", "experiment_run","threads","target","client","benchmark_run", "child", "tenant_id", "time", "errors", "Throughput (requests/second)","Goodput (requests/second)","efficiency", "Latency Distribution.95th Percentile Latency (microseconds)","Latency Distribution.Average Latency (microseconds)"]
        df = df.fillna(0)
        df_plot = self.benchmarking_set_datatypes(df)
        df_plot_filtered = pd.DataFrame()
        for col in columns:
            if col in df_plot.columns:
                df_plot_filtered[col] = df_plot.loc[:,col]
        df_plot_filtered = self.identity_first(df_plot_filtered, self.IDENTITY_PER_CONNECTION, source=df_plot)
        df_plot_filtered = df_plot_filtered.rename_axis(index="connection")
        df_plot_filtered = natural_sort_rows(df_plot_filtered)
        return df_plot_filtered
    def get_summary_benchmark_per_phase(self):
        """
        Returns benchmarking results aggregated over parallel pods, one row per phase.

        Applies :meth:`benchmarking_set_datatypes`, aggregates via
        :meth:`benchmarking_aggregate_by_parallel_pods`, and selects the columns
        used for the per-phase summary table (phase, experiment run, terminals, target,
        pod count, time, errors, throughput, goodput, efficiency, and latency
        percentiles), sorted by ``(experiment_run, target, pod_count)``.

        :return: DataFrame indexed as ``"DBMS"`` with one row per phase, or an
                 empty DataFrame if there are no benchmarking results.
        :rtype: pandas.DataFrame
        """
        df = self.drop_rows_without_results(self.get_df_benchmarking())
        df_aggregated_reduced = pd.DataFrame()
        if not df.empty:
            df = df.fillna(0)
            df_plot = self.benchmarking_set_datatypes(df)
            df_aggregated = self.benchmarking_aggregate_by_parallel_pods(df_plot)
            df_aggregated = df_aggregated.sort_values(['experiment_run','target','pod_count']).round(2)
            df_aggregated_reduced = df_aggregated[['phase', 'experiment_run',"threads","target","benchmark_run","pod_count","tenant_id"]].copy()
            columns = ["time", "errors", "Throughput (requests/second)","Goodput (requests/second)","efficiency", "Latency Distribution.95th Percentile Latency (microseconds)", "Latency Distribution.pooled 95th Percentile Latency (microseconds)", "Latency Distribution.Average Latency (microseconds)"]
            for col in columns:
                if col in df_aggregated.columns:
                    df_aggregated_reduced[col] = df_aggregated.loc[:,col]
            df_aggregated_reduced = df_aggregated_reduced.reindex(index=natural_sort(df_aggregated_reduced.index))
            df_aggregated_reduced = self.identity_first(df_aggregated_reduced, self.IDENTITY_PER_PHASE, source=df_aggregated)
            df_aggregated_reduced = df_aggregated_reduced.rename_axis(index="DBMS")
        return df_aggregated_reduced
    def get_mixed_workload_per_phase(self) -> tuple[pd.DataFrame, pd.DataFrame]:
        """
        Transactions and analytical queries of a mixed workload (``-xbt chbenchmark``) apart from each other.

        Benchbase reports one throughput and one latency distribution over both. The latency histograms
        of the pod logs hold each type of its own; the queries are the types ``Q1`` to ``Q22``.

        :return: One row per phase and class with the number of requests, requests per second and pooled
                 latencies in milliseconds; and the median latency per query (rows) and phase (columns).
                 Both empty for any other workload, and without phases whose pods all wrote histograms.
        :rtype: tuple[pandas.DataFrame, pandas.DataFrame]
        """
        df = self.rows_with_results(self.get_df_benchmarking())
        if df.empty or HISTOGRAM_COLUMN not in df.columns:
            return pd.DataFrame(), pd.DataFrame()
        classes = []
        medians = {}
        for phase, grp in df[df['bench'] == 'chbenchmark'].groupby('phase'):
            counts = operation_counts(grp[HISTOGRAM_COLUMN])
            if not counts:
                continue
            queries = [name for name in counts if re.fullmatch(r'Q\d+', name)]
            seconds = float(pd.to_numeric(grp['time']).max())
            for name, types in (('transactions', [name for name in counts if name not in queries]), ('queries', queries)):
                percentiles = (pooled_percentiles(grp[HISTOGRAM_COLUMN], total=name, only=types) or {}).get(name, {})
                total = sum(counts[operation] for operation in types)
                classes.append({'phase': phase, 'class': name, 'requests': total, 'requests/second': total / seconds,
                                **{f'{label} [ms]': percentiles.get(label, float('nan')) / 1000. for label in ('p50', 'p95', 'p99')}})
            percentiles = pooled_percentiles(grp[HISTOGRAM_COLUMN], only=queries) or {}
            medians[phase] = {name: percentiles[name]['p50'] / 1000. for name in natural_sort(queries)}
        if not classes:
            return pd.DataFrame(), pd.DataFrame()
        df_classes = pd.DataFrame(classes).set_index('phase').round(2)
        df_medians = pd.DataFrame(medians)
        df_medians = df_medians.loc[natural_sort(df_medians.index), natural_sort(df_medians.columns)].round(2)
        return natural_sort_rows(df_classes), df_medians.rename_axis(index='Queries')
    def get_summary_benchmark_per_phase_multitenant(self):
        """
        Returns benchmarking results aggregated per phase and tenant, one row per ``(phase, tenant_id)``.

        Like :meth:`get_summary_benchmark_per_phase` but groups by
        ``['phase', 'tenant_id']`` so each tenant appears as a separate row.

        :return: DataFrame indexed as ``"DBMS"`` with one row per (phase, tenant), or an
                 empty DataFrame if there are no benchmarking results.
        :rtype: pandas.DataFrame
        """
        df = self.drop_rows_without_results(self.get_df_benchmarking())
        df_aggregated_reduced = pd.DataFrame()
        if not df.empty:
            df = df.fillna(0)
            df_plot = self.benchmarking_set_datatypes(df)
            df_aggregated = self.benchmarking_aggregate_by_parallel_pods(df_plot, columns=['phase', 'tenant_id'])
            df_aggregated = df_aggregated.sort_values(['experiment_run', 'tenant_id', 'target', 'pod_count']).round(2)
            df_aggregated_reduced = df_aggregated[['phase', 'experiment_run', "threads", "target", "benchmark_run", "pod_count", "tenant_id"]].copy()
            columns = ["time", "errors", "Throughput (requests/second)", "Goodput (requests/second)", "efficiency", "Latency Distribution.95th Percentile Latency (microseconds)", "Latency Distribution.pooled 95th Percentile Latency (microseconds)", "Latency Distribution.Average Latency (microseconds)"]
            for col in columns:
                if col in df_aggregated.columns:
                    df_aggregated_reduced[col] = df_aggregated.loc[:, col]
            df_aggregated_reduced = df_aggregated_reduced.reindex(index=natural_sort(df_aggregated_reduced.index))
            df_aggregated_reduced = self.identity_first(df_aggregated_reduced, self.IDENTITY_PER_PHASE, source=df_aggregated)
            df_aggregated_reduced = df_aggregated_reduced.rename_axis(index="DBMS")
        return df_aggregated_reduced
    @staticmethod
    def test_efficiency(experiment, df, computed: bool, reason: str) -> None:
        """
        Test the TPC-C efficiency of the phases where it is computed.

        Efficiency is only computed with key-and-think time and
        ``threads == 10 x SF`` (TPC-C convention); everywhere else it is 0
        by design, so the test is skipped instead of failed.

        :param experiment: The owning experiment object; the result is recorded there.
        :param df: Per-phase execution DataFrame with ``efficiency`` and ``threads``.
        :param computed: Whether the settings of Benchbase let efficiency be computed at all.
        :param reason: Why it is not computed, for the skipped label, when ``computed`` is False.
        """
        if not computed:
            experiment._record_skipped_test(f"efficiency (not computed: {reason})")
            return
        if df.empty or 'efficiency' not in df.columns or 'threads' not in df.columns:
            experiment._record_skipped_test("efficiency (no benchmarking results)")
            return
        sf = int(experiment.SF)
        df_eligible = df[df['threads'] == 10 * sf]
        if df_eligible.empty:
            experiment._record_skipped_test(
                f"efficiency (not computed: no phase with threads = 10 x SF = {10 * sf})")
            return
        experiment._test_column(df_eligible, "efficiency")

    def record_tests(self, experiment, df_loading: pd.DataFrame, df_reduced: pd.DataFrame,
                     workflow_actual: dict, workflow_planned: dict, **extra) -> None:
        """
        Record Benchbase pass/fail tests: throughput and workflow completeness.

        When the experiment ran in start-only or load-only mode
        (``experiment.benchmarking_is_active()`` is ``False``), the throughput
        test is skipped rather than failed, because no benchmarking phase ran.

        :param experiment: The owning experiment object.
        :param df_loading: Per-run loading DataFrame (unused here).
        :param df_reduced: Per-phase execution DataFrame.
        :param workflow_actual: Reconstructed actual workflow dict.
        :param workflow_planned: Planned workflow dict from workload config.
        """
        if experiment.benchmarking_is_active():
            experiment._test_column(df_reduced, "Throughput (requests/second)")
            # log_to_df and benchmarking_aggregate_by_parallel_pods compute efficiency only for these settings
            keyandthink = str(experiment.default_benchmarking_parameters.get('BENCHBASE_KEY_AND_THINK', 'false')) == "true"
            bench = getattr(experiment, 'benchmark_type', '')
            computed = keyandthink and bench == "tpcc"
            warmup = ran_with_warmup(self.get_df_benchmarking()).any()
            BenchbaseEvaluator.test_efficiency(
                experiment, df_reduced,
                computed=computed and not warmup,
                reason="goodput includes the warmup (-xwu)" if computed
                else "needs key-and-think time (-xkey) and the tpcc benchmark")
            experiment._record_workflow_test(workflow_actual, workflow_planned)
            self._test_duration_complete(experiment)
        else:
            experiment._record_skipped_test(
                "Throughput (requests/second) (benchmarking phase not active)"
            )

    #: Share of the configured time (``BENCHBASE_TIME``) a pod must have measured.
    DURATION_TOLERANCE = 0.99

    def _test_duration_complete(self, experiment) -> None:
        """
        Record whether every benchmarker pod measured for the configured time.

        Compares ``Elapsed Time (nanoseconds)`` of each pod's result with its
        ``BENCHBASE_TIME``. Benchbase also writes a result when the run ends
        early, and the throughput of a shorter run passes every other test.

        :param experiment: The owning experiment object.
        """
        df = self.rows_with_results(self.get_df_benchmarking())
        column = 'Elapsed Time (nanoseconds)'
        if df.empty or column not in df.columns or 'time' not in df.columns:
            return
        short = []
        for _, row in df.iterrows():
            planned = pd.to_numeric(row['time'], errors='coerce')
            elapsed = pd.to_numeric(row[column], errors='coerce')
            if pd.isna(planned) or pd.isna(elapsed) or planned <= 0:
                continue
            if elapsed / 1e9 < self.DURATION_TOLERANCE * planned:
                short.append(f"{row.get('connection', '')} ({elapsed / 1e9:.0f}s of {planned:.0f}s)")
        if short:
            console.warning("benchmarker pods that ran shorter than configured: " + ", ".join(short))
        experiment._record_test(
            not short,
            "Every pod ran for the configured time" if not short else
            "Pods ran shorter than configured: " + ", ".join(short))
