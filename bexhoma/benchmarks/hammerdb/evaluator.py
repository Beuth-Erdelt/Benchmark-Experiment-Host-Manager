"""
Evaluator for HammerDB TPC-C experiments.

Provides :class:`HammerdbEvaluator`, which extends :class:`LogEvaluator` to parse and aggregate
transactions-per-minute (TPM) and throughput results produced by HammerDB.

Authors: Patrick K. Erdelt
Copyright (C) 2020 Patrick K. Erdelt
SPDX-License-Identifier: AGPL-3.0-or-later
See LICENSE for details.
"""
import pandas as pd
from typing import Any
import os
import re
import traceback
from datetime import datetime
import glob
from bexhoma import console
from bexhoma.evaluators.base import natural_sort_rows
from bexhoma.evaluators.logger import LogEvaluator
from bexhoma.evaluators.pooling import weighted_mean
pd.set_option("display.max_rows", None)
pd.set_option('display.max_colwidth', None)

__all__ = ["HammerdbEvaluator"]

#: Columns parsed from HammerDB's time profile (besides every ``* [ms]`` one).
#: A pod without a profile has none of them; they stay NaN instead of being
#: zero-filled, since a latency of 0 ms would read like a real measurement.
_PROFILE_COLUMNS = {'CALLS', 'SD', 'RATIO'}


#: Refresh rate of HammerDB's transaction counter in seconds (``tcset refreshrate``
#: in images/hammerdb/benchmarker/benchmarker.sh).
_TCOUNT_REFRESH = 10


def _is_profile_column(column) -> bool:
    return column in _PROFILE_COLUMNS or str(column).endswith(' [ms]')


def _fill_missing_counts(df):
    """
    Zero-fill missing values in place, except in time-profile columns.

    :param df: Raw TPC-C benchmarking DataFrame.
    :type df: pandas.DataFrame
    """
    columns = [column for column in df.columns if not _is_profile_column(column)]
    df[columns] = df[columns].fillna(0)


def _max_all(series):
    # NaN when any pod has no profile: the phase's worst latency is unknown.
    return series.max(skipna=False)


def _min_all(series):
    return series.min(skipna=False)


def _sum_all(series):
    return series.sum(skipna=False)


class HammerdbEvaluator(LogEvaluator):
    """
    Evaluator for a HammerDB TPC-C experiment.

    Parses per-pod log files to extract NOPM, TPM, and optional latency statistics
    (CALLS, MIN, AVG, MAX, TOTAL, P99, P95, P50, SD, RATIO) and assembles them into
    DataFrames.  Aggregation over parallel pods follows the same pattern as the other
    logger-based evaluators.

    :param code: Experiment identifier — also the name of the result sub-folder.
    :param path: Root path that contains the result folders.
    :param include_loading: Whether loading-phase results are expected.
    :param include_benchmarking: Whether benchmarking-phase results are expected.
    """
    #: HammerDB's names (virtual users) for the common columns.
    column_names = {'vusers': 'threads', 'vusers_loading': 'threads_loading', 'sf': 'SF'}

    RESULTS_PER_POD = True
    def get_threads(self, loading_parameters):
        """
        Returns the number of HammerDB virtual users from ``HAMMERDB_VUSERS``.

        :param loading_parameters: The connection's ``loading_parameters`` dict.
        :type loading_parameters: dict
        :return: Virtual user count, or ``0`` when not set.
        :rtype: int
        """
        return loading_parameters.get('HAMMERDB_VUSERS', 0)

    def log_to_df(self, filename):
        """
        Parses a HammerDB TPC-C pod log file into a DataFrame.

        Extracts NOPM, TPM, vuser counts, and — when HammerDB time-profile output
        is present — latency statistics (CALLS, MIN, AVG, MAX, TOTAL, P99, P95,
        P50, SD, RATIO) for the ``NEWORD`` procedure.

        :param filename: Absolute path to the HammerDB log file.
        :type filename: str
        :return: DataFrame with one row per TPC-C result iteration,
                 or empty on parse failure.
        :rtype: pandas.DataFrame
        """
        # test for known errors
        LogEvaluator.log_to_df(self, filename)
        # extract status and result fields
        try:
            with open(filename) as f:
                lines = f.readlines()
            stdout = "".join(lines)
            pod_name = filename[filename.rindex("-")+1:-len(".log")]
            connection_name = re.findall('BEXHOMA_CONNECTION:(.+?)\n', stdout)[0]
            configuration_name = re.findall('BEXHOMA_CONFIGURATION:(.+?)\n', stdout)[0]
            code = re.findall('BEXHOMA_EXPERIMENT:(.+?)\n', stdout)[0]
            experiment_run = re.findall('BEXHOMA_EXPERIMENT_RUN:(.+?)\n', stdout)[0]
            iterations = re.findall('HAMMERDB_ITERATIONS:(.+?)\n', stdout)[0]
            duration = re.findall('HAMMERDB_DURATION:(.+?)\n', stdout)[0]
            rampup = re.findall('HAMMERDB_RAMPUP:(.+?)\n', stdout)[0]
            sf = re.findall('SF:(.+?)\n', stdout)[0]
            vusers_loading = re.findall('HAMMERDB_NUM_VU:(.+?)\n', stdout)[0]
            client = re.findall('BEXHOMA_CLIENT:(.+?)\n', stdout)[0]
            benchmark_run: Any = re.findall('BEXHOMA_BENCHMARK_RUN:(.+?)\n', stdout)
            benchmark_run = benchmark_run[0] if benchmark_run else '1'
            # not used, but required: a log without these lines is not parsed (IndexError below)
            _ = re.findall('HAMMERDB_TIMEPROFILE:(.+?)\n', stdout)[0]
            _ = re.findall('HAMMERDB_ALLWAREHOUSES:(.+?)\n', stdout)[0]
            keyandthink = re.findall('HAMMERDB_KEYANDTHINK:(.+?)\n', stdout)[0]
            child = re.findall('BEXHOMA_CHILD:(.+?)\n', stdout)[0]
            error_timesynch = re.findall('start time has already passed', stdout)
            if len(error_timesynch) > 0:
                # log is incomplete
                console.warning(filename, "log is incomplete")
                return pd.DataFrame()
            pod_count = re.findall('BEXHOMA_NUM_PODS:(.+?)\n', stdout)[0]
            errors = re.findall('Error ', stdout)
            if len(errors) > 0:
                # something went wrong
                console.error(filename, "something went wrong")
            num_errors = len(errors)
            results = re.findall("Vuser 1:TEST RESULT : System achieved (.+?) NOPM from (.+?) (.+?) TPM", stdout)
            vusers = re.findall("Vuser 1:(.+?) Active", stdout)
            result_tuples = list(zip(results, vusers))
            extracted_data = {}
            summary_match = re.search(r'SUMMARY OF (\d+) ACTIVE VIRTUAL USERS', stdout)
            if summary_match:
                relevant_text = stdout[summary_match.start():]
                neword_match = re.search('>>>>> PROC: NEWORD', relevant_text)
                if neword_match:
                    relevant_text = relevant_text[neword_match.start():]
                    separator = '+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+'
                    end_index = relevant_text.find(separator)
                    if end_index != -1:
                        relevant_text = relevant_text[:end_index]
                    # match label-number pairs, e.g. "CALLS: 5426322", "MIN: 2.990ms"
                    for label, value in re.findall(r'(\w+):\s*([\d\.]+)', relevant_text):
                        if label in extracted_data or label + " [ms]" in extracted_data:
                            continue
                        if 'ms' in value or label in ['MIN', 'AVG', 'MAX', 'TOTAL', 'P99', 'P95', 'P50']:
                            extracted_data[label + " [ms]"] = float(value.replace('ms', '').strip())
                        else:
                            extracted_data[label] = float(value.strip())
            sf_int = int(sf)
            vusers_first = int(float(result_tuples[0][1]))
            # efficiency is only meaningful when key-and-think time is enabled and vusers == 10 × SF
            if keyandthink == "true" and vusers_first == 10 * sf_int:
                efficiency = round(100. * float(result_tuples[0][0][0]) / sf_int / 12.86, 2)
            else:
                efficiency = 0
            phase = (configuration_name + '-' + experiment_run + '-' + client).lower()
            job = connection_name
            connection = connection_name + '-' + child
            latency_values = list(extracted_data.values())
            rows = [
                (connection, phase, job, configuration_name, experiment_run, client, benchmark_run, child, pod_name, pod_count,
                 code, iterations, duration, rampup, sf, run_idx, num_errors, vusers_loading,
                 vuser, efficiency, result[0], result[1], result[2], keyandthink) + tuple(latency_values)
                for run_idx, (result, vuser) in enumerate(result_tuples)
            ]
            df = pd.DataFrame(rows)
            col_names = ['connection', 'phase', 'job', 'configuration', 'experiment_run', 'client', 'benchmark_run', 'child', 'pod',
                         'pod_count', 'code', 'iterations', 'duration', 'rampup', 'sf', 'run',
                         'errors', 'vusers_loading', 'vusers', 'efficiency', 'NOPM', 'TPM', 'dbms', 'keyandthink']
            col_names.extend(list(extracted_data.keys()))
            df.columns = col_names
            df.index.name = connection_name
            return df
        except Exception as e:
            console.error(e)
            console.error(traceback.format_exc())
            return pd.DataFrame()
    def benchmarking_set_datatypes(self, df):
        """
        Casts all TPC-C benchmarking result columns to their appropriate data types.

        Handles two variants: with latency statistics (``CALLS`` present) and without.

        :param df: DataFrame of raw TPC-C benchmarking results.
        :type df: pandas.DataFrame
        :return: DataFrame with columns cast to correct types.
        :rtype: pandas.DataFrame
        """
        if 'CALLS' in df:
            df_typed = df.astype({
                'connection':'str',
                'phase':'str',
                'job':'str',
                'configuration':'str',
                'experiment_run':'int',
                'code':'int',
                'client':'int',
                'benchmark_run':'int',
                'pod':'str',
                'pod_count':'int',
                'iterations':'int',
                'duration':'int',
                'rampup':'int',
                'SF':'int',
                'run':'int',
                'errors':'int',
                'threads_loading':'int',
                'threads':'int',
                'NOPM':'int',
                'TPM':'int',
                'efficiency':'float',
                'dbms':'str',
                'CALLS':'float',
                'MIN [ms]':'float',
                'AVG [ms]':'float',
                'MAX [ms]':'float',
                'TOTAL [ms]':'float',
                'P99 [ms]':'float',
                'P95 [ms]':'float',
                'P50 [ms]':'float',
            })
        else:
            df_typed = df.astype({
                'connection':'str',
                'phase':'str',
                'job':'str',
                'configuration':'str',
                'experiment_run':'int',
                'code':'int',
                'client':'int',
                'benchmark_run':'int',
                'pod':'str',
                'pod_count':'int',
                'iterations':'int',
                'duration':'int',
                'rampup':'int',
                'SF':'int',
                'run':'int',
                'errors':'int',
                'threads_loading':'int',
                'threads':'int',
                'NOPM':'int',
                'TPM':'int',
                'efficiency':'float',
                'dbms':'str',
            })
        if 'tenant_id' not in df_typed.columns:
            df_typed = df_typed.assign(tenant_id=-1)
        return df_typed
    def benchmarking_aggregate_by_parallel_pods(self, df, columns=None):
        """
        Aggregates parallel-pod TPC-C result rows into one row per group.

        Groups by ``columns`` and applies per-metric aggregation (NOPM/TPM averaged
        across pods, max for latency percentiles, average latency weighted by CALLS,
        etc.). Also recomputes efficiency for runs where vusers equal 10× the scale factor.

        The ``phase`` column holds the phase identifier
        (``configuration-experiment_run-client``) and the ``job`` column holds the
        job identifier (``configuration-experiment_run-client-benchmark_run``).

        The default ``columns=['phase']`` groups by phase, producing one row per phase.
        To keep one row per job, pass ``columns=['job']``.

        :param df: Typed TPC-C benchmarking DataFrame.
        :type df: pandas.DataFrame
        :param columns: Grouping columns (default ``['phase']``).
        :type columns: list[str]
        :return: Aggregated DataFrame with one row per group.
        :rtype: pandas.DataFrame
        """
        if columns is None:
            columns = ["phase"]
        df_aggregated = pd.DataFrame()
        for key, grp in df.groupby([df[col] for col in columns]):
            if 'CALLS' in grp:
                aggregate = {
                    'connection':'max',
                    'job':'max',
                    'client':'max',
                    'benchmark_run':'max',
                    'code':'max',
                    'pod':'sum',
                    'pod_count':'count',
                    'iterations':'max',
                    'duration':'max',
                    'SF':'max',
                    'run':'max',
                    'errors':'sum',
                    'threads_loading':'max',
                    'threads':'sum',
                    'NOPM':'mean',
                    'TPM':'mean',
                    'efficiency':'min',
                    'dbms':'max',
                    'CALLS':_sum_all,
                    'MIN [ms]':_min_all,
                    'MAX [ms]':_max_all,
                    'TOTAL [ms]':_sum_all,
                    'P99 [ms]':_max_all,
                    'P95 [ms]':_max_all,
                    'P50 [ms]':_max_all,
                    'tenant_id': 'min',
                }
            else:
                # without time profile (no latencies): the same identity columns
                aggregate = {
                    'connection':'max',
                    'code':'max',
                    'job':'max',
                    'client':'max',
                    'benchmark_run':'max',
                    'pod':'sum',
                    'pod_count':'count',
                    'iterations':'max',
                    'duration':'max',
                    'SF':'max',
                    'run':'max',
                    'errors':'sum',
                    'threads_loading':'max',
                    'threads':'sum',
                    'NOPM':'mean',
                    'TPM':'mean',
                    'efficiency':'min',
                    'dbms':'max',
                    'tenant_id': 'min',
                }
            if 'keyandthink' in grp:
                # missing in results parsed before it was kept
                aggregate['keyandthink'] = 'max'
            dict_grp = dict()
            dict_grp['configuration'] = grp['configuration'].iloc[0]
            dict_grp['experiment_run'] = grp['experiment_run'].iloc[0]
            dict_grp['phase'] = grp['phase'].iloc[0]
            dict_grp['job'] = grp['job'].iloc[0]
            dict_grp = {**dict_grp, **grp.agg(aggregate)}
            if 'CALLS' in grp:
                dict_grp['AVG [ms]'] = weighted_mean(grp['AVG [ms]'], grp['CALLS'])
            df_grp = pd.DataFrame(dict_grp, index=["-".join(map(str, key))])
            df_aggregated = pd.concat([df_aggregated, df_grp])
        # efficiency is only valid with key-and-think time and vusers == 10 × SF (standard TPC-C convention)
        df_aggregated['efficiency'] = 0.
        tpcc_mask = df_aggregated['SF'] * 10 == df_aggregated['threads']
        if 'keyandthink' in df_aggregated:
            tpcc_mask &= df_aggregated['keyandthink'] == "true"
        df_aggregated.loc[tpcc_mask, 'efficiency'] = (
            100. * df_aggregated['NOPM'] / 12.86 / df_aggregated['SF']
        )
        return df_aggregated
    def parse_log_file(self, file_path):
        """
        Parses the HammerDB transaction counter lines of a pod log file.

        The benchmarker prints each transaction counter log (one per VU test) after
        the run.  Every counter line ``<n> <DBMS> tpm @ <date>`` becomes a dict with
        keys ``second`` (elapsed since the first counter line of the pod) and ``tpm``.
        ``second`` is rounded to the refresh rate: the counter sleeps 10 s and then
        queries, so its timestamps drift (180, 191, 201, ...) and pods would not line up.
        The first line after each ``Hammerdb Transaction Counter Log`` header is
        skipped: the counter always starts with 0, as it has no previous sample.

        :param file_path: Absolute path to the HammerDB pod log file.
        :type file_path: str
        :return: List of ``{'second': int, 'tpm': int}`` dicts.
        :rtype: list[dict]
        """
        pattern = re.compile(r'^(\d+) \S+ tpm @ \w+ (\w+)\s+(\d+) (\d{2}:\d{2}:\d{2}) \S+ (\d{4})$')
        datetime_first_measure = None
        skip_next = False
        results = []
        with open(file_path, 'r') as file:
            for line in file:
                line = line.strip()
                if line.startswith('Hammerdb Transaction Counter Log'):
                    skip_next = True
                    continue
                match = pattern.match(line)
                if not match:
                    continue
                if skip_next:
                    skip_next = False
                    continue
                tpm, month, day, time, year = match.groups()
                dt = datetime.strptime(f'{year} {month} {day} {time}', '%Y %b %d %H:%M:%S')
                if datetime_first_measure is None:
                    datetime_first_measure = dt
                elapsed = (dt - datetime_first_measure).total_seconds()
                results.append({
                    "second": int(round(elapsed / _TCOUNT_REFRESH)) * _TCOUNT_REFRESH,
                    "tpm": int(tpm),
                })
        return results
    def benchmark_logs_to_timeseries_df(self, list_logs, metric="tpm", aggregate=True):
        """
        Parses HammerDB log files for the given pod IDs and assembles a time-series DataFrame.

        Each pod ID in ``list_logs`` is resolved to matching log files via a glob pattern.
        The transaction counter measures the whole database, so parallel pods report the
        same quantity: when ``aggregate`` is ``True`` the values are averaged per second
        (like NOPM and TPM in :meth:`benchmarking_aggregate_by_parallel_pods`).
        When ``aggregate`` is ``False`` a list of per-pod DataFrames is returned instead.

        :param list_logs: Pod IDs (short suffixes) used to locate matching log files.
        :type list_logs: list[str]
        :param metric: Metric column to extract (default ``'tpm'``).
        :type metric: str
        :param aggregate: Whether to aggregate all pod DataFrames into one.
        :type aggregate: bool
        :return: Aggregated DataFrame indexed by ``'second'`` (with an ``'avg'`` column
                 appended) when ``aggregate`` is ``True``, or a list of per-pod DataFrames.
        :rtype: pandas.DataFrame or list[pandas.DataFrame]
        """
        def find_matching_files(directory, pattern):
            return glob.glob(os.path.abspath(os.path.normpath(os.path.join(directory, pattern))))
        list_df = []
        for file_logs in list_logs:
            pattern = f'bexhoma-benchmarker-*-{file_logs}.log'
            for file in find_matching_files(self.path, pattern):
                parsed_results = self.parse_log_file(file)
                if not parsed_results:
                    continue
                df = pd.DataFrame(parsed_results).set_index('second')
                df = df.groupby(df.index).mean()  # collapse samples rounded to the same second
                list_df.append(df[[metric]])
        if not aggregate:
            return list_df
        if not list_df:
            return pd.DataFrame()
        df_total = pd.concat(list_df).groupby(level=0).mean()
        df_total['avg'] = int(df_total[metric].mean())
        return df_total
    def get_benchmark_logs_timeseries_df_aggregated(self, metric="tpm", configuration="", client='1', experiment_run='1'):
        """
        Returns a DataFrame of time series of a metric for the benchmarking phase,
        aggregated over all pods per second.

        Retrieves pod IDs from :meth:`get_df_benchmarking` filtered by the given
        ``configuration``, ``client``, and ``experiment_run``, then delegates to
        :meth:`benchmark_logs_to_timeseries_df` with ``aggregate=True``.

        :param metric: Metric column to extract (default ``'tpm'``).
        :type metric: str
        :param configuration: Configuration name (e.g. ``'PostgreSQL-1'``).
        :type configuration: str
        :param client: Client number (default ``'1'``).
        :type client: str or int
        :param experiment_run: Experiment run number (default ``'1'``).
        :type experiment_run: str or int
        :return: DataFrame indexed by ``'second'`` with the metric and an ``'avg'`` column.
        :rtype: pandas.DataFrame
        """
        df = self.get_df_benchmarking()
        list_logs = df[(df['client'] == str(client)) & (df['configuration'] == configuration) & (df['experiment_run'] == str(experiment_run))]['pod'].unique().tolist()
        return self.benchmark_logs_to_timeseries_df(list_logs, metric=metric, aggregate=True)
    def get_benchmark_logs_timeseries_df_single(self, metric="tpm", configuration="", client='1', experiment_run='1'):
        """
        Returns a list of DataFrames of time series of a metric for the benchmarking
        phase, one per pod.

        Retrieves pod IDs from :meth:`get_df_benchmarking` filtered by the given
        ``configuration``, ``client``, and ``experiment_run``, then delegates to
        :meth:`benchmark_logs_to_timeseries_df` with ``aggregate=False``.

        :param metric: Metric column to extract (default ``'tpm'``).
        :type metric: str
        :param configuration: Configuration name (e.g. ``'PostgreSQL-1'``).
        :type configuration: str
        :param client: Client number (default ``'1'``).
        :type client: str or int
        :param experiment_run: Experiment run number (default ``'1'``).
        :type experiment_run: str or int
        :return: List of DataFrames, one per pod, each indexed by ``'second'``.
        :rtype: list[pandas.DataFrame]
        """
        df = self.get_df_benchmarking()
        list_logs = df[(df['client'] == str(client)) & (df['configuration'] == configuration) & (df['experiment_run'] == str(experiment_run))]['pod'].unique().tolist()
        return self.benchmark_logs_to_timeseries_df(list_logs, metric=metric, aggregate=False)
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
        df = self.get_df_benchmarking()
        if df.empty:
            return pd.DataFrame()
        if "P95 [ms]" in df:
            # we have latencies
            columns = ['phase', 'job', 'experiment_run',"threads","client","benchmark_run", "child", "NOPM", "TPM", "efficiency", "duration", "errors","P95 [ms]","P99 [ms]"]
        else:
            columns = ['phase', 'job', 'experiment_run',"threads","client","benchmark_run", "child", "NOPM", "TPM", "efficiency", "duration", "errors"]
        _fill_missing_counts(df)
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
        used for the per-phase summary table (experiment run, terminals, target,
        pod count, time, errors, throughput, goodput, efficiency, and latency
        percentiles), sorted by ``(experiment_run, target, pod_count)``.

        :return: DataFrame indexed as ``"DBMS"`` with one row per phase, or an
                 empty DataFrame if there are no benchmarking results.
        :rtype: pandas.DataFrame
        """
        df = self.get_df_benchmarking()
        df_aggregated_reduced = pd.DataFrame()
        if not df.empty:
            _fill_missing_counts(df)
            df_plot = self.benchmarking_set_datatypes(df)
            df_aggregated = self.benchmarking_aggregate_by_parallel_pods(df_plot)
            df_aggregated = df_aggregated.sort_values(['experiment_run','pod_count']).round(2)
            if "P95 [ms]" in df_aggregated:
                # we have latencies
                aggregated_list = ['phase', 'experiment_run',"threads","client","benchmark_run","pod_count","P95 [ms]","P99 [ms]", "efficiency"]
                columns = ["NOPM", "TPM", "efficiency", "duration", "errors","P95 [ms]","P99 [ms]"]
            else:
                aggregated_list = ['phase', 'experiment_run',"threads","client","benchmark_run","pod_count", "efficiency"]
                columns = ["NOPM", "TPM", "efficiency", "duration", "errors"]
            df_aggregated_reduced = df_aggregated[aggregated_list].copy()
            for col in columns:
                if col in df_aggregated.columns:
                    df_aggregated_reduced[col] = df_aggregated.loc[:,col]
            df_aggregated_reduced = self.identity_first(df_aggregated_reduced, self.IDENTITY_PER_PHASE, source=df_aggregated)
            df_aggregated_reduced = df_aggregated_reduced.rename_axis(index="DBMS")
        return df_aggregated_reduced
    def get_summary_benchmark_per_phase_multitenant(self):
        """
        Returns TPC-C benchmarking results aggregated per phase and tenant, one row per ``(phase, tenant_id)``.

        Like :meth:`get_summary_benchmark_per_phase` but groups by
        ``['phase', 'tenant_id']`` so each tenant appears as a separate row.

        :return: DataFrame indexed as ``"DBMS"`` with one row per (phase, tenant), or an
                 empty DataFrame if there are no benchmarking results.
        :rtype: pandas.DataFrame
        """
        df = self.get_df_benchmarking()
        df_aggregated_reduced = pd.DataFrame()
        if not df.empty:
            _fill_missing_counts(df)
            df_plot = self.benchmarking_set_datatypes(df)
            df_aggregated = self.benchmarking_aggregate_by_parallel_pods(df_plot, columns=['phase', 'tenant_id'])
            df_aggregated = df_aggregated.sort_values(['experiment_run', 'tenant_id', 'pod_count']).round(2)
            if "P95 [ms]" in df_aggregated:
                aggregated_list = ['phase', 'experiment_run', "threads", "client", "benchmark_run", "pod_count", "tenant_id", "P95 [ms]", "P99 [ms]", "efficiency"]
                columns = ["NOPM", "TPM", "efficiency", "duration", "errors", "P95 [ms]", "P99 [ms]"]
            else:
                aggregated_list = ['phase', 'experiment_run', "threads", "client", "benchmark_run", "pod_count", "tenant_id", "efficiency"]
                columns = ["NOPM", "TPM", "efficiency", "duration", "errors"]
            df_aggregated_reduced = df_aggregated[[c for c in aggregated_list if c in df_aggregated.columns]].copy()
            for col in columns:
                if col in df_aggregated.columns:
                    df_aggregated_reduced[col] = df_aggregated.loc[:, col]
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
        :param computed: Whether the settings of HammerDB let efficiency be computed at all.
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
        Record TPC-C pass/fail tests: NOPM throughput and workflow completeness.

        :param experiment: The owning experiment object.
        :param df_loading: Per-run loading DataFrame (unused here).
        :param df_reduced: Per-phase execution DataFrame.
        :param workflow_actual: Reconstructed actual workflow dict.
        :param workflow_planned: Planned workflow dict from workload config.
        """
        if experiment.benchmarking_is_active():
            experiment._test_column(df_reduced, "NOPM")
            # log_to_df computes efficiency only with key-and-think time
            keyandthink = str(experiment.default_benchmarking_parameters.get('HAMMERDB_KEYANDTHINK', 'false')) == "true"
            HammerdbEvaluator.test_efficiency(
                experiment, df_reduced,
                computed=keyandthink,
                reason="needs key-and-think time (-xkey)")
            experiment._record_workflow_test(workflow_actual, workflow_planned)
            self._test_runs_complete(experiment)

    #: Share of rampup + duration (per VU test) a pod must have run.
    DURATION_TOLERANCE = 0.99

    @staticmethod
    def run_markers(text: str) -> dict:
        """
        Read how far a benchmarker pod's HammerDB run got from its log.

        ``benchmarker.sh`` prints ``End N seconds`` and ``Duration N seconds``
        around the call of ``hammerdbcli``; HammerDB prints ``<n> VU TEST`` when a
        test starts, ``Test complete, Taking end Transaction Count.`` after its
        timed period and ``Vuser <n>:FINISHED FAILED`` when a virtual user ended
        with an error (e.g. it could not connect), as opposed to transaction
        errors, which are counted and reported only.

        :param text: Content of the pod log.
        :return: ``seconds`` (``None`` if not logged), ``started`` and ``completed``
            VU tests, ``failed`` virtual user numbers, ``rampup`` and ``duration``
            in minutes (``None`` if not logged).
        :rtype: dict
        """
        def minutes(name):
            found = re.findall(rf'^{name}:(\d+(?:\.\d+)?)\s*$', text, re.M)
            return float(found[0]) if found else None
        seconds = re.search(r'^End \d+ seconds\r?\nDuration (\d+) seconds', text, re.M)
        return {
            'seconds': int(seconds.group(1)) if seconds else None,
            'started': len(re.findall(r'^\d+ VU TEST\s*$', text, re.M)),
            'completed': text.count('Test complete, Taking end Transaction Count'),
            'failed': re.findall(r'Vuser (\d+):FINISHED FAILED', text),
            'rampup': minutes('HAMMERDB_RAMPUP'),
            'duration': minutes('HAMMERDB_DURATION'),
        }

    def _test_runs_complete(self, experiment) -> None:
        """
        Record whether every benchmarker pod ran its HammerDB tests to the end.

        Two tests per benchmark, from the logs of the pods with results:

        * ``No virtual user FINISHED FAILED``: a virtual user that ended with
          an error is a malfunction of the run, not a transaction error.
        * ``Every pod ran for the configured time``: every VU test that started
          completed its timed period, and ``hammerdbcli`` ran at least
          :attr:`DURATION_TOLERANCE` of (rampup + duration) per VU test.

        Logs that do not print these lines (older images) are left out.

        :param experiment: The owning experiment object.
        """
        df = self.rows_with_results(self.get_df_benchmarking())
        if df.empty or 'pod' not in df.columns:
            return
        failed, short = [], []
        checked = 0
        # the index is named after the connection as well
        pods = sorted(set(zip(df['connection'].astype(str), df['pod'].astype(str))))
        for connection, pod in pods:
            files = glob.glob(os.path.join(self.path, f"*-{pod}.log"))
            if not files:
                continue
            with open(files[0], encoding='utf-8', errors='replace') as handle:
                markers = self.run_markers(handle.read())
            if markers['seconds'] is None or markers['rampup'] is None or markers['duration'] is None:
                continue
            checked += 1
            if markers['failed']:
                failed.append(f"{connection} (Vuser {', '.join(markers['failed'])})")
            tests = max(markers['started'], 1)
            planned = (markers['rampup'] + markers['duration']) * 60 * tests
            if markers['completed'] < markers['started']:
                short.append(f"{connection} ({markers['completed']} of {markers['started']} VU tests completed)")
            elif markers['seconds'] < self.DURATION_TOLERANCE * planned:
                short.append(f"{connection} ({markers['seconds']}s of {planned:.0f}s)")
        if not checked:
            return
        if failed:
            console.error("virtual users FINISHED FAILED: " + ", ".join(failed))
        experiment._record_test(
            not failed,
            "No virtual user FINISHED FAILED" if not failed else
            "Virtual users FINISHED FAILED: " + ", ".join(failed))
        if short:
            console.warning("benchmarker pods that ran shorter than configured: " + ", ".join(short))
        experiment._record_test(
            not short,
            "Every pod ran for the configured time" if not short else
            "Pods ran shorter than configured: " + ", ".join(short))


