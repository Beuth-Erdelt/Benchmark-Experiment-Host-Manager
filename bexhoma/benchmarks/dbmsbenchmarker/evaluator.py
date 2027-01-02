"""
Evaluator for DBMSBenchmarker experiments.

Provides :class:`DbmsBenchmarkerEvaluator`, which extends :class:`LogEvaluator` to parse
and aggregate per-query performance results, warnings, errors, and latency
statistics produced by the DBMSBenchmarker tool.

Authors: Patrick K. Erdelt
Copyright (C) 2020 Patrick K. Erdelt
SPDX-License-Identifier: AGPL-3.0-or-later
See LICENSE for details.
"""
import pandas as pd
import os
import shutil
from typing import Any
from dbmsbenchmarker import parameter, inspector
from datetime import datetime
import numpy as np
from bexhoma import console
from bexhoma.evaluators.base import natural_sort, resolve_within_result_folder
from bexhoma.evaluators.logger import LogEvaluator
pd.set_option("display.max_rows", None)
pd.set_option('display.max_colwidth', None)

__all__ = ["DbmsBenchmarkerEvaluator", "map_index_to_queryname"]


def map_index_to_queryname(numQuery, query_properties):
    """
    Maps a query index string (e.g., ``'q1'``) to a human-readable title from
    the properties of the queries.

    If the title cannot be resolved, the original input string is returned unchanged.

    :param numQuery: A query index string, typically a letter followed by a number (e.g., ``'q1'``).
    :type numQuery: str
    :param query_properties: Properties per query number, from the inspector's
        ``get_experiment_query_properties()``.
    :type query_properties: dict
    :return: The query title from ``query_properties``, or ``numQuery`` if not found.
    :rtype: str
    """
    if (
        numQuery[1:] in query_properties
        and 'config' in query_properties[numQuery[1:]]
        and 'title' in query_properties[numQuery[1:]]['config']
    ):
        return query_properties[numQuery[1:]]['config']['title']
    return numQuery


class DbmsBenchmarkerEvaluator(LogEvaluator):
    """
    Evaluator for a DBMSBenchmarker experiment.

    Wraps a :class:`dbmsbenchmarker.inspector.inspector` instance and exposes
    loading times, per-query latency statistics, throughput metrics, warning and
    error counts, and aggregation over parallel pods.

    :param code: Experiment identifier — also the name of the result sub-folder.
    :param path: Root path that contains the result folders.
    :param include_loading: Unused; loading is always enabled for this evaluator.
    :param include_benchmarking: Unused; benchmarking is always enabled.
    """
    def __init__(self, code, path, include_loading=False, include_benchmarking=True, benchmark_run: int = 0, name: str = ''):
        """
        Initialises the inspector before delegating to the parent constructor.

        :param code: Experiment identifier.
        :param path: Root path that contains the result folders.
        :param include_loading: Ignored; always ``True``.
        :param include_benchmarking: Ignored; always ``True``.
        :param benchmark_run: 1-based position in the benchmark sequence; 0 means unset.
        :type benchmark_run: int
        :param name: Short identifier matching the ``"name"`` field of this
            benchmark's experiment dict entries; empty means unset.
        :type name: str
        """
        self.evaluation: Any = None
        self.path_base = path
        super().__init__(code, path, True, True, benchmark_run=benchmark_run, name=name)
        self.load_inspector()
    def load_inspector(self):
        """
        Loads the DBMSBenchmarker inspector for this experiment.

        Creates an :class:`inspector.inspector` rooted at ``self.path_base``,
        loads the experiment identified by ``self.code``, and stores the result
        in ``self.evaluation``.  Sets ``self.evaluation`` to ``None`` if loading
        fails so callers can detect the uninitialized state.

        Skips the load attempt entirely while ``queries.config`` does not exist
        yet (e.g. right after this evaluator is constructed at experiment setup,
        before any benchmarker job has run). ``inspector.load_experiment()`` reads
        ``result_path + "/" + code`` internally without being told which part of
        that joined path is already the code folder; called this early it would
        re-append ``code`` a second time and create an empty ``<code>/<code>``
        directory before failing on the missing config and being caught below.
        """
        if not os.path.isfile(self.path + "/queries.config"):
            self.evaluation = None
            return
        try:
            self.evaluation = inspector.inspector(self.path_base)
            self.evaluation.load_experiment(code=self.code, silent=True)
            self.evaluation.code = self.code
        except Exception:
            self.evaluation = None
    def cleanup_connection_subfolders(self) -> None:
        """
        Deletes each connection's private DBMSBenchmarker working-directory subfolder.

        Each benchmarker pod runs the DBMSBenchmarker library against a single
        connection in its own subfolder (``self.path/{connection}``), where it
        keeps its own ``queries.config``, execution CSVs, result-set files,
        and a handful of per-connection monitoring CSVs while the benchmark
        runs. Once the pod finishes, its results are folded into the
        experiment's top-level ``protocol.json``/``connections.config``/
        ``queries.config`` — the only files :meth:`load_inspector` reads back —
        so the subfolders are pure leftovers once the experiment is done.

        Connection names come from ``connections.config`` rather than a
        hardcoded value, so each subfolder path is resolved via
        :func:`resolve_within_result_folder` before deletion to guarantee it
        cannot land outside the experiment result folder.

        Each pod names its own working directory after its own connection
        identity, i.e. ``name`` (the per-pod name once ``benchmark.py read``
        has expanded ``connections.config``) — not the pre-expansion job-level
        ``orig_name`` that same entry also carries.
        """
        connections_sorted = self.get_connection_config()
        for connection in connections_sorted:
            subfolder = resolve_within_result_folder(self.path, connection['name'])
            if subfolder is not None and os.path.isdir(subfolder):
                shutil.rmtree(subfolder)
    def get_df_loading(self):
        """
        Returns the DataFrame containing all loading-phase timing results.

        Reads loading time fields (``time_generated``, ``time_ingested``, ``time_schema``,
        ``time_index``, ``time_loading``) from the inspector's connection data.

        :return: DataFrame with one row per DBMS connection indexed as ``"DBMS"``.
        :rtype: pandas.DataFrame
        """
        if self.evaluation is None:
            self.load_inspector()
        if self.evaluation is None:
            return pd.DataFrame()
        loading_times: dict = {}
        for conn_name, connection in self.evaluation.benchmarks.dbms.items():
            loading_times[conn_name] = {}
            for time_key in ('time_generated', 'time_ingested', 'time_schema', 'time_index', 'time_loading'):
                if time_key in connection.connectiondata:
                    loading_times[conn_name][time_key] = connection.connectiondata[time_key]
        df = pd.DataFrame(loading_times)
        df = df.reindex(sorted(df.columns), axis=1)
        df = df.round(2).T
        df = df.rename_axis(index="DBMS")
        return df
    def record_results_complete_test(self, experiment, df_connections: pd.DataFrame) -> None:
        """
        Record whether every planned DBMSBenchmarker pod left its connection.

        Each pod writes its own entry to ``connections.config`` (``orig_name`` is
        the job), named after its child number. A pod that never ran leaves no
        entry; two pods with the same child number (a pod retried by Kubernetes)
        leave one entry for two. Either way the job has fewer entries than its
        ``parallelism`` (the ``pods`` column). The label names the missing child
        numbers (``connection`` is ``<job>-<child>``). Since benchmarker pods exit
        when the child queue is empty, a retried pod no longer runs as a
        duplicate child.

        :param experiment: The owning experiment object.
        :param df_connections: Output of :meth:`get_connections_of_experiment`.
        """
        if df_connections is None or df_connections.empty or 'job' not in df_connections.columns:
            return
        planned = df_connections
        if self.benchmark_run > 0 and 'benchmark_run' in planned.columns:
            planned = planned[planned['benchmark_run'].astype(int) == self.benchmark_run]
        if planned.empty:
            return
        incomplete = []
        for job, rows in planned.groupby('job'):
            expected = int(rows['pods'].iloc[0])
            if len(rows) != expected:
                children = set()
                for connection in rows.get('connection', pd.Series(dtype=str)).astype(str):
                    child = connection[len(job) + 1:] if connection.startswith(f"{job}-") else ''
                    if child.isdigit():
                        children.add(int(child))
                missing = [str(child) for child in range(1, expected + 1) if child not in children]
                detail = f", missing child {', '.join(missing)}" if missing else ""
                incomplete.append(f"{job} ({len(rows)} of {expected}{detail})")
        label = "Results of all benchmarker pods"
        if incomplete:
            console.warning(f"benchmarker jobs without a result of every pod: {', '.join(incomplete)}")
            label += " - incomplete: " + ", ".join(incomplete)
        experiment._record_test(not incomplete, label)
    @staticmethod
    def _phase_of_connection(connection_data):
        """
        Returns the phase identifier of one connection.

        :param connection_data: The inspector's ``connectiondata`` dict.
        :return: ``<configuration>-<experiment_run>-<client>``: the job name
                 (``orig_name``) without its trailing benchmark_run segment.
        :rtype: str
        """
        orig_name = connection_data['orig_name']
        benchmark_run_num = str(int(connection_data['parameter'].get('numBenchmark', 0) or 0))
        if benchmark_run_num and orig_name.endswith('-' + benchmark_run_num):
            return orig_name[:-len('-' + benchmark_run_num)]
        return orig_name
    def get_connection_phases(self):
        """
        Returns the phase of every connection that belongs to this benchmark.

        :return: Connection name to phase identifier, in the inspector's order.
        :rtype: dict[str, str]
        """
        if self.evaluation is None:
            self.load_inspector()
        if self.evaluation is None:
            return {}
        phases = {}
        for connection in self.evaluation.benchmarks.dbms.values():
            connection_data = connection.connectiondata
            configuration = connection_data.get('configuration', '-')
            client_num = int(connection_data['parameter']['client'])
            benchmark_run = int(connection_data['parameter'].get('numBenchmark', 0) or 0)
            if self.is_own_benchmark(configuration, client_num, benchmark_run):
                phases[connection_data['name']] = self._phase_of_connection(connection_data)
        return phases
    def get_phase_windows(self):
        """
        Returns when each phase of this benchmark ran, from DBMSBenchmarker's
        own per-connection start and end times.

        :return: Phase identifier to ``(begin, end)`` as naive local
                 datetimes; phases without timing data are left out.
        :rtype: dict[str, tuple[datetime, datetime]]
        """
        windows: dict = {}
        for connection, phase in self.get_connection_phases().items():
            times = self.evaluation.get_experiment_connection_properties(connection).get('times', {})
            total = times.get('total', {}).get(connection, {})
            if 'time_start' not in total or 'time_end' not in total:
                continue
            begin = datetime.fromtimestamp(total['time_start'])
            end = datetime.fromtimestamp(total['time_end'])
            if phase in windows:
                begin, end = min(begin, windows[phase][0]), max(end, windows[phase][1])
            windows[phase] = (begin, end)
        return windows
    def get_reconnects(self):
        """
        Returns the reconnects of the connections of this benchmark.

        After a run found its connection broken (e.g. the SUT restarted),
        DBMSBenchmarker connected again before the next query and waited for
        the DBMS, at most ``-rw`` seconds. The wait is in no query time, only in
        the time span of the stream. The queries after a reconnect ran against
        a restarted DBMS. The time of a reconnect is the pod's local time, so it
        is not given here; the phase places it.

        :return: One row per reconnect: connection, phase, query (``Q19``),
                 seconds waited, and the error if the DBMS did not come back in
                 time (empty otherwise); no rows without reconnects.
        :rtype: pandas.DataFrame
        """
        columns = ['connection', 'phase', 'query', 'waited [s]', 'error']
        rows = []
        for connection, phase in self.get_connection_phases().items():
            times = self.evaluation.get_experiment_connection_properties(connection).get('times', {})
            for record in times.get('total', {}).get(connection, {}).get('reconnects', []):
                rows.append([connection, phase, f"Q{record['query']}", record['waited_s'], record.get('error', '')])
        return pd.DataFrame(rows, columns=columns)
    def get_max_time_reached(self):
        """
        Returns where a query reached its limit for all runs together (``-xmt``).

        DBMSBenchmarker then stopped the run in progress and skipped the
        remaining runs. The finished runs are kept, and the timings cover only
        these. If no run finished, the query is an error, too.

        :return: One row per connection of this benchmark and query
                 (``Q19``): connection, phase, query, the limit in seconds and
                 the number of stopped and skipped runs; no rows if no query
                 reached a limit.
        :rtype: pandas.DataFrame
        """
        columns = ['connection', 'phase', 'query', 'limit [s]', 'runs stopped', 'runs skipped']
        rows = []
        phases = self.get_connection_phases()
        queries = self.evaluation.benchmarks.protocol['query'] if phases else {}
        for connection, phase in phases.items():
            for number in sorted(queries, key=int):
                # results of DBMSBenchmarker without the limit have no such entry
                reached = queries[number].get('maxTime', {}).get(connection)
                if reached:
                    rows.append([connection, phase, f"Q{number}", reached['maxTime'],
                                 len(reached['stopped']), len(reached['skipped'])])
        return pd.DataFrame(rows, columns=columns)
    def get_pooled_queries(self):
        """
        Returns the queries the experiment-wide totals are computed over.

        DBMSBenchmarker folds a query into Geo Times, Power@Size,
        Throughput@Size and the latency table only if every active connection
        of the experiment completed it, so one failure anywhere removes the
        query from every connection's totals.

        :return: Query labels (``'Q1'``, ...) in that pool.
        :rtype: list[str]
        """
        if self.evaluation is None:
            return []
        return [f'Q{i + 1}' for i in self.evaluation.get_survey_successful(timername='run')]
    def get_query_completion(self):
        """
        Returns which active query each connection of this benchmark completed.

        A connection completed a query only if DBMSBenchmarker counts it as
        successful (see :meth:`get_pooled_queries`) and no run of it failed.
        DBMSBenchmarker alone drops a query only when every run failed, so a
        pod whose first run succeeded and second run failed would count as
        complete while the Errors table lists it.

        :return: Boolean DataFrame, one row per connection, one column per
                 active query (``'Q1'``, ...); a ``phase`` column first.
        :rtype: pandas.DataFrame
        """
        phases = self.get_connection_phases()
        if not phases:
            return pd.DataFrame()
        df_errors = self.get_total_errors()
        active_queries = list(df_errors.columns)
        rows = {}
        for connection, phase in phases.items():
            successful = {
                f'Q{i + 1}'
                for i in self.evaluation.get_survey_successful(timername='run', dbms_filter=[connection])
            }
            failed = (set(df_errors.columns[df_errors.loc[connection].astype(bool)])
                      if connection in df_errors.index else set())
            rows[connection] = {'phase': phase,
                                **{query: query in successful and query not in failed for query in active_queries}}
        df = pd.DataFrame.from_dict(rows, orient='index')
        return df.reindex(index=natural_sort(df.index))
    def get_query_completion_per_phase(self, df_completion=None):
        """
        Returns, per phase and query, how many pods completed the query.

        :param df_completion: Output of :meth:`get_query_completion`, to avoid
            computing it twice; computed when ``None``.
        :return: DataFrame indexed by phase with a ``pods`` column followed by
                 one completed-pod count per active query (``'Q1'``, ...).
        :rtype: pandas.DataFrame
        """
        if df_completion is None:
            df_completion = self.get_query_completion()
        if df_completion.empty:
            return pd.DataFrame()
        grouped = df_completion.groupby('phase')
        df = grouped.sum().astype(int)
        df.insert(0, 'pods', grouped.size())
        return df.reindex(index=natural_sort(df.index))
    def get_summary_benchmark_per_phase_complete(self, df_completion=None, columns=None):
        """
        Returns per-phase results for the phases in which every pod completed
        every active query.

        The pooled per-phase table loses every query that failed anywhere in
        the experiment, and is empty once each query failed somewhere. This
        table keeps the pooled definition but restricts the pool to the
        complete phases: they share the full set of active queries, so their
        rows stay comparable with each other.

        :param df_completion: Output of :meth:`get_query_completion`, to avoid
            computing it twice; computed when ``None``.
        :param columns: Grouping columns, as for
            :meth:`benchmarking_aggregate_by_parallel_pods`.
        :return: DataFrame shaped like :meth:`get_summary_benchmark_per_phase`,
                 or an empty DataFrame when no phase is complete.
        :rtype: pandas.DataFrame
        """
        if columns is None:
            columns = ['phase']
        if df_completion is None:
            df_completion = self.get_query_completion()
        connections = self.get_complete_connections(df_completion)
        if not connections:
            return pd.DataFrame()
        return self._reduce_per_phase(self.get_df_benchmarking(dbms_filter=connections), columns)
    @staticmethod
    def get_complete_connections(df_completion):
        """
        Returns the connections of the phases in which every pod completed every
        active query.

        :param df_completion: Output of :meth:`get_query_completion`.
        :return: Connection names, in the order of ``df_completion``.
        :rtype: list[str]
        """
        if df_completion is None or df_completion.empty:
            return []
        queries = [column for column in df_completion.columns if column != 'phase']
        complete_pods = df_completion[queries].all(axis=1)
        phase_complete = complete_pods.groupby(df_completion['phase']).all()
        complete_phases = set(phase_complete[phase_complete].index)
        return [c for c, phase in df_completion['phase'].items() if phase in complete_phases]
    def _reduce_per_phase(self, df, columns=None):
        """
        Aggregates per-pod rows over parallel pods and keeps the per-phase columns.

        :param df: Output of :meth:`get_df_benchmarking`.
        :param columns: Grouping columns for :meth:`benchmarking_aggregate_by_parallel_pods`.
        :return: The reduced per-phase DataFrame, or an empty one for empty input.
        :rtype: pandas.DataFrame
        """
        if columns is None:
            columns = ['phase']
        df_aggregated_reduced = pd.DataFrame()
        if not df.empty:
            df.fillna(0, inplace=True)
            df_plot = self.benchmarking_set_datatypes(df)
            df_aggregated = self.benchmarking_aggregate_by_parallel_pods(df_plot, columns=columns).round(2)
            df_aggregated = df_aggregated.reindex(index=natural_sort(df_aggregated.index))
            df_aggregated_reduced = df_aggregated.copy()
            df_aggregated_reduced.drop('code', axis=1, inplace=True, errors='ignore')
            df_aggregated_reduced.drop('connection', axis=1, inplace=True, errors='ignore')
            df_aggregated_reduced.drop('configuration', axis=1, inplace=True, errors='ignore')
            df_aggregated_reduced.drop('job', axis=1, inplace=True, errors='ignore')
            df_aggregated_reduced.drop('pod', axis=1, inplace=True, errors='ignore')
            df_aggregated_reduced = self.identity_first(df_aggregated_reduced, self.IDENTITY_PER_PHASE, source=df_aggregated)
            df_aggregated_reduced = df_aggregated_reduced.rename_axis(index="DBMS")
        return df_aggregated_reduced
    def get_df_benchmarking(self, dbms_filter=None):
        """
        Returns the DataFrame containing all benchmarking-phase results.

        Combines per-query latency statistics, geo-mean execution times, and per-connection
        timing data from the DBMSBenchmarker inspector into a single DataFrame.
        Includes ``tenant_id`` read from the ``BEXHOMA_TENANT_ID`` loading parameter
        (``-1`` when absent).

        :param dbms_filter: Connection names to restrict the result to. The
            inspector then pools the successful-query set over these
            connections only, instead of over every connection of the
            experiment. ``None`` keeps the experiment-wide pool.
        :return: DataFrame with one row per connection/pod, or empty DataFrame on failure.
        :rtype: pandas.DataFrame
        """
        if self.evaluation is None:
            self.load_inspector()
        if self.evaluation is None:
            return pd.DataFrame()
        dbms_filter = list(dbms_filter or [])
        query_properties = self.evaluation.get_experiment_query_properties()
        num_of_queries = 0
        df_stats = self.evaluation.get_aggregated_query_statistics(type='latency', name='execution', dbms_filter=dbms_filter, query_aggregate='Mean')
        if df_stats is not None:
            df_stats = df_stats.sort_index().T.round(2)
            df_stats.index = df_stats.index.map(lambda query: map_index_to_queryname(query, query_properties))
            num_of_queries = len(df_stats.index)
        # Successful runs per connection, over the pooled queries: the inspector
        # stores a failed run as 0 and its 'n' counts only the non-zero ones.
        executions = pd.Series(dtype=float)
        df_runs = self.evaluation.get_aggregated_query_statistics(type='timer', name='run', dbms_filter=dbms_filter, query_aggregate='n')
        if df_runs is not None and not df_runs.empty:
            executions = df_runs.sum(axis=1)
        df = self.evaluation.get_aggregated_experiment_statistics(type='timer', name='execution', dbms_filter=dbms_filter, query_aggregate='Median', total_aggregate='Geo')
        df = (df / 1000.0).sort_index().astype('float')
        if df.empty:
            return pd.DataFrame()
        df['Power@Size [~Q/h]'] = float(parameter.defaultParameters['SF']) * 3600. / df
        df_power = df.copy()
        df = self.evaluation.get_aggregated_experiment_statistics(type='timer', name='run', dbms_filter=dbms_filter, query_aggregate='Median', total_aggregate='Geo')
        df = (df / 1000.0).sort_index()
        df.columns = ['Geo Times [s]']
        df_geo_mean_runtime = df.copy()
        df = pd.concat([df_power, df_geo_mean_runtime], axis=1)
        df_timing_rows = pd.DataFrame()
        for pod_idx, (_conn_nr, connection) in enumerate(self.evaluation.benchmarks.dbms.items(), start=1):
            connection_data = connection.connectiondata
            conn_name = connection_data['name']
            orig_name = connection_data['orig_name']
            configuration = connection_data.get('configuration', '-')
            benchmark_run_num = str(int(connection_data['parameter'].get('numBenchmark', 0) or 0))
            client_num = int(connection_data['parameter']['client'])
            if dbms_filter and conn_name not in dbms_filter:
                continue
            if not self.is_own_benchmark(configuration, client_num, int(benchmark_run_num or 0)):
                # connections.config is shared across every benchmarker entry of this
                # configuration's round, so it also carries connections belonging to a
                # co-running benchmark of a different type (e.g. YCSB registered
                # alongside this DBMSBenchmarker-based benchmark via add_benchmark()).
                # The DBMSBenchmarker inspector cube has no real query/timing data for
                # those foreign connections, so skip them rather than asking the
                # library about a connection it doesn't understand (mirrors the
                # is_own_benchmark() filtering LogEvaluator already does for its own logs).
                continue
            phase_id = self._phase_of_connection(connection_data)
            connection_props = self.evaluation.get_experiment_connection_properties(conn_name)
            df_row = pd.DataFrame(index=[conn_name])
            df_row['phase'] = phase_id
            df_row['job'] = orig_name
            df_row['connection'] = conn_name
            df_row['configuration'] = configuration
            loading_params = connection_data['parameter']['connection_parameter'].get('loading_parameters', {})
            df_row['SF'] = float(loading_params['SF'])
            df_row['pods'] = int(loading_params['PODS_PARALLEL'])
            df_row['experiment_run'] = int(connection_data['parameter']['numExperiment'])
            df_row['benchmark_run'] = int(connection_data['parameter'].get('numBenchmark', 0) or 0)
            df_row['client'] = client_num
            tenant_by = loading_params.get('BEXHOMA_TENANT_BY', '')
            tenant_num = int(loading_params.get('BEXHOMA_TENANT_NUM', 0))
            if tenant_by in ('schema', 'database') and tenant_num > 0:
                # BEXHOMA_TENANT_ID in loading_params is always 0 for schema/database
                # tenancy; the actual per-pod tenant is assigned at runtime by pod
                # sequence within the job (pod 1 → tenant 0, pod 2 → tenant 1, …).
                bm_parallelism = int(connection_data['parameter'].get('parallelism', tenant_num))
                pods_per_tenant = max(1, bm_parallelism // tenant_num)
                last_segment = conn_name.rsplit('-', 1)[-1]
                pod_seq = int(last_segment) if last_segment.isdigit() else 1
                df_row['tenant_id'] = (pod_seq - 1) // pods_per_tenant
            else:
                df_row['tenant_id'] = int(loading_params.get('BEXHOMA_TENANT_ID', -1))
            df_row['code'] = int(connection_data['parameter']['code'])
            df_row['pod'] = pod_idx
            df_row['benchmark_start'] = connection_props['times']['total'][conn_name]['time_start']
            if 'time_end' not in connection_props['times']['total'][conn_name]:
                return pd.DataFrame()
            df_row['benchmark_end'] = connection_props['times']['total'][conn_name]['time_end']
            df_row['num_of_executions'] = int(executions.get(conn_name, 0))
            df_timing_rows = pd.concat([df_timing_rows, df_row])
        df_timing = df_timing_rows.sort_index()
        group_keys = ['configuration', 'connection', 'phase', 'job', 'SF', 'experiment_run', 'client', 'benchmark_run']
        benchmark_start = df_timing.groupby(group_keys)['benchmark_start'].min()
        benchmark_end = df_timing.groupby(group_keys)['benchmark_end'].max()
        df_benchmark = (benchmark_end - benchmark_start).to_frame(name='time [s]').round(2)
        df_benchmark['pod_count'] = df_timing.groupby(group_keys)['benchmark_end'].count()
        df_benchmark['tenant_id'] = df_timing.groupby(group_keys)['tenant_id'].first()
        df_benchmark['SF2'] = df_benchmark.index.get_level_values('SF')
        df_benchmark['num_of_queries'] = num_of_queries
        # Every successful run counts, so the metric does not shrink when each
        # query runs more than once per stream, and failed runs are not credited.
        df_benchmark['num_of_executions'] = df_timing.groupby(group_keys)['num_of_executions'].sum()
        df_benchmark['Throughput@Size'] = (
            df_benchmark['num_of_executions'] * 3600. / df_benchmark['time [s]'] * df_benchmark['SF2']
        ).round(2)
        df_benchmark = df_benchmark.reset_index(level=group_keys)
        df_benchmark = df_benchmark.set_index("connection", drop=False)
        df_benchmark['pod'] = df_benchmark['connection']
        df = pd.concat([df, df_benchmark], axis=1)
        df.drop('SF2', axis=1, inplace=True)
        df['Power@Size [~Q/h]'] = df['SF'] * 3600. / df['total_timer_execution']
        df.drop('total_timer_execution', axis=1, inplace=True)
        df['code'] = self.evaluation.code
        df = df.sort_values(['experiment_run', 'client'])
        _columns = ['code', 'configuration', 'phase', 'job', 'connection', 'experiment_run', 'client',
                    'benchmark_run', 'pod_count', 'SF', 'num_of_queries', 'num_of_executions', 'time [s]',
                    'Geo Times [s]', 'Power@Size [~Q/h]', 'Throughput@Size', 'tenant_id', 'pod']
        df = df[[c for c in _columns if c in df.columns]]
        return df
    def benchmarking_set_datatypes(self, df):
        """
        Returns the DataFrame, adding a ``tenant_id`` column (value ``-1``) when
        the column is absent so that DataFrames of older result folders remain
        compatible with aggregation code that expects the column.

        DBMSBenchmarker results are otherwise already typed by the inspector;
        no other conversion is needed.

        :param df: DataFrame of results.
        :type df: pandas.DataFrame
        :return: DataFrame with ``tenant_id`` guaranteed to be present.
        :rtype: pandas.DataFrame
        """
        if 'tenant_id' not in df.columns:
            return df.assign(tenant_id=-1)
        return df
    def benchmarking_aggregate_by_parallel_pods(self, df, columns=None):
        """
        Aggregates parallel-pod DBMSBenchmarker result rows into one row per group.

        Groups by ``columns`` and applies geo-mean for timing/power metrics and
        max/sum for count metrics. Recomputes ``Throughput@Size`` from the aggregated
        values.

        The ``phase`` column holds the phase identifier
        (``configuration-experiment_run-client``) and the ``job`` column holds the
        job identifier (``configuration-experiment_run-client-benchmark_run``).

        The default ``columns=['phase']`` groups by phase, producing one row per phase.
        To keep one row per job, pass ``columns=['job']``.

        :param df: Benchmarking DataFrame (output of :meth:`get_df_benchmarking`).
        :type df: pandas.DataFrame
        :param columns: Grouping columns (default ``['phase']``).
        :type columns: list[str]
        :return: Aggregated DataFrame with one row per group.
        :rtype: pandas.DataFrame
        """
        if columns is None:
            columns = ["phase"]
        def safe_gmean(x):
            """Return the geometric mean of ``x``, or NaN for empty input; 0 if a value is 0, NaN if one is negative."""
            if len(x) == 0:
                return np.nan
            with np.errstate(divide='ignore', invalid='ignore'):
                return float(np.exp(np.mean(np.log(np.asarray(x, dtype=float)))))
        if self.evaluation is None:
            self.load_inspector()
        if self.evaluation is None:
            return pd.DataFrame()
        query_properties = self.evaluation.get_experiment_query_properties()
        df_stats = self.evaluation.get_aggregated_query_statistics(type='latency', name='execution', query_aggregate='Mean')
        if df_stats is not None:
            df_stats = df_stats.sort_index().T.round(2)
            df_stats.index = df_stats.index.map(lambda query: map_index_to_queryname(query, query_properties))
        df_aggregated = pd.DataFrame()
        has_tenant_id = 'tenant_id' in df.columns
        # Frames written before num_of_executions existed count each query once.
        has_executions = 'num_of_executions' in df.columns
        for group_key, grp in df.groupby([df[col] for col in columns]):
            aggregate = {
                'connection': 'max',
                'job': 'max',
                'Geo Times [s]': safe_gmean,
                'Power@Size [~Q/h]': safe_gmean,
                'code': 'max',
                'benchmark_run': 'max',
                'pod_count': 'count',
                'SF': 'max',
                'experiment_run': 'max',
                'time [s]': 'max',
                'client': 'max',
                'Throughput@Size': 'max',
                'num_of_queries': 'sum',
            }
            if has_tenant_id:
                aggregate['tenant_id'] = 'min'
            if has_executions:
                aggregate['num_of_executions'] = 'sum'
            dict_grp = {
                'configuration': grp['configuration'].iloc[0],
                'experiment_run': grp['experiment_run'].iloc[0],
                'phase': grp['phase'].iloc[0],
                'job': grp['job'].iloc[0],
            }
            dict_grp = {**dict_grp, **grp.agg(aggregate)}
            group_key_str = "_".join(map(str, group_key))
            df_grp = pd.DataFrame(dict_grp, index=[group_key_str])
            df_aggregated = pd.concat([df_aggregated, df_grp])
        count = 'num_of_executions' if has_executions else 'num_of_queries'
        df_aggregated['Throughput@Size'] = (df_aggregated[count]*3600./df_aggregated['time [s]']*df_aggregated['SF']).round(2)
        df_aggregated['pod'] = "-"
        _columns = ['code', 'configuration', 'phase', 'job', 'connection', 'experiment_run', 'client',
                    'benchmark_run', 'pod_count', 'SF', 'num_of_queries', 'num_of_executions', 'time [s]',
                    'Geo Times [s]', 'Power@Size [~Q/h]', 'Throughput@Size', 'tenant_id', 'pod']
        df_aggregated = df_aggregated[[c for c in _columns if c in df_aggregated.columns]]
        return df_aggregated
    def get_total_warnings(self, query_titles=False):
        """
        Returns the per-query warning counts for this experiment.

        :param query_titles: When ``True``, replaces query index labels with
                             human-readable titles from ``queries.config``.
        :type query_titles: bool
        :return: DataFrame of warning counts with queries as columns and DBMS as rows.
        :rtype: pandas.DataFrame
        """
        df = self.evaluation.get_total_warnings().T
        if query_titles:
            query_properties = self.evaluation.get_experiment_query_properties()
            df.index = df.index.map(lambda query: map_index_to_queryname(query, query_properties))
        return df.T
    def get_total_errors(self, query_titles=False):
        """
        Returns the per-query error counts for this experiment.

        :param query_titles: When ``True``, replaces query index labels with
                             human-readable titles from ``queries.config``.
        :type query_titles: bool
        :return: DataFrame of error counts with queries as columns and DBMS as rows.
        :rtype: pandas.DataFrame
        """
        df = self.evaluation.get_total_errors().T
        if query_titles:
            query_properties = self.evaluation.get_experiment_query_properties()
            df.index = df.index.map(lambda query: map_index_to_queryname(query, query_properties))
        return df.T
    def get_query_latencies(self, query_titles=False, dbms_filter=None):
        """
        Returns the mean execution latency per query and DBMS.

        :param query_titles: When ``True``, replaces query index labels with
                             human-readable titles from ``queries.config``.
        :type query_titles: bool
        :param dbms_filter: Connection names to restrict to; the inspector then
            keeps the queries every one of these connections completed, instead
            of those every connection of the experiment completed.
        :return: DataFrame of mean latencies (ms) with queries as columns and DBMS as rows.
        :rtype: pandas.DataFrame
        """
        raw = self.evaluation.get_aggregated_query_statistics(
            type='latency', name='execution', dbms_filter=list(dbms_filter or []), query_aggregate='Mean')
        if raw is None:
            return None
        df = raw.T
        if query_titles:
            query_properties = self.evaluation.get_experiment_query_properties()
            df = df.round(2)
            df.index = df.index.map(lambda query: map_index_to_queryname(query, query_properties))
        return df.T
    def get_summary_benchmark_per_phase(self):
        """
        Returns benchmarking results aggregated over parallel pods, one row per phase.

        Applies :meth:`benchmarking_set_datatypes`, aggregates via
        :meth:`benchmarking_aggregate_by_parallel_pods`, and selects the columns
        used for the per-phase summary table (experiment run, terminals, target,
        pod count, time, errors, throughput, goodput, efficiency, and latency
        percentiles), naturally sorted by the phase name (row index).

        :return: DataFrame indexed as ``"DBMS"`` with one row per phase, or an
                 empty DataFrame if there are no benchmarking results.
        :rtype: pandas.DataFrame
        """
        return self._reduce_per_phase(self.get_df_benchmarking())
    def get_summary_benchmark_per_phase_multitenant(self):
        """
        Returns benchmarking results aggregated per phase and tenant, one row per ``(phase, tenant_id)``.

        Like :meth:`get_summary_benchmark_per_phase` but groups by
        ``['phase', 'tenant_id']`` so each tenant appears as a separate row,
        naturally sorted by the resulting row index.

        :return: DataFrame indexed as ``"DBMS"`` with one row per (phase, tenant), or an
                 empty DataFrame if there are no benchmarking results.
        :rtype: pandas.DataFrame
        """
        return self._reduce_per_phase(self.get_df_benchmarking(), columns=['phase', 'tenant_id'])
    def get_summary_benchmark_per_connection(self):
        """
        Returns benchmarking results with one row per pod.

        Keeps the identity of the pod and what it measured, then naturally sorts by
        the connection name.

        :return: DataFrame indexed as ``"connection"`` with one row per pod, or an
                 empty DataFrame if there are no benchmarking results.
        :rtype: pandas.DataFrame
        """
        df = self.get_df_benchmarking()
        if not df.empty:
            # the number of the pod within its job: the last part of the connection name
            df['child'] = [int(name.rsplit('-', 1)[-1]) if str(name).rsplit('-', 1)[-1].isdigit() else 1
                           for name in df.index]
        # the label of the row is the connection; configuration and pod count belong to the phase
        for column in ('code', 'connection', 'configuration', 'pod_count', 'pod'):
            df.drop(column, axis=1, inplace=True, errors='ignore')
        df = self.identity_first(df, self.IDENTITY_PER_CONNECTION)
        df = df.rename_axis(index="connection")
        df = df.reindex(index=natural_sort(df.index))
        return df
    def get_summary_loading_per_run(self):
        """
        Returns loading metrics aggregated per experiment run.

        Delegates to :meth:`get_loading_per_run` (defined in :class:`base`),
        which reduces the per-connection loading DataFrame to one row per
        ``(code, configuration, experiment_run)`` and adds a
        ``'Throughput [SF/h]'`` column.

        :return: DataFrame with one row per experiment run.
        :rtype: pandas.DataFrame
        """
        df = self.get_loading_per_run()
        df.drop('code', axis=1, inplace=True, errors='ignore')
        df.drop('connection', axis=1, inplace=True, errors='ignore')
        df.drop('configuration', axis=1, inplace=True, errors='ignore')
        df.drop('phase', axis=1, inplace=True, errors='ignore')
        df.drop('pod', axis=1, inplace=True, errors='ignore')
        return df.rename_axis(index="DBMS")

    def record_tests(self, experiment, df_loading: pd.DataFrame, df_reduced: pd.DataFrame,
                     workflow_actual: dict, workflow_planned: dict, **extra) -> None:
        """
        Record DBMSBenchmarker pass/fail tests.

        Tests query metric columns (Geo Times, Power@Size, Throughput@Size),
        SQL error and warning counts supplied by ``_show_extra_sections``,
        that the successful-query pool behind those totals is complete, and
        workflow completeness.

        :param experiment: The owning experiment object.
        :param df_loading: Per-run loading DataFrame (unused here).
        :param df_reduced: Per-phase execution DataFrame.
        :param workflow_actual: Reconstructed actual workflow dict.
        :param workflow_planned: Planned workflow dict from workload config.
        :param extra: Must contain ``num_errors`` and ``num_warnings``, and
                      ``num_reconnects``/``num_active_queries``/``missing_queries``/``num_queries_with_explain`` from
                      :meth:`~bexhoma.benchmarks.dbmsbenchmarker.benchmark.DBMSBenchmarkerBenchmark._show_extra_sections`.
        """
        if experiment.benchmarking_is_active():
            experiment._test_column(df_reduced, "Geo Times [s]")
            experiment._test_column(df_reduced, "Power@Size [~Q/h]")
            experiment._test_column(df_reduced, "Throughput@Size")
            num_errors = extra.get("num_errors", 0)
            num_warnings = extra.get("num_warnings", 0)
            passed_errors = num_errors == 0
            experiment._record_test(
                passed_errors,
                "No SQL errors" if passed_errors else "SQL errors"
            )
            passed_warnings = num_warnings == 0
            experiment._record_test(
                passed_warnings,
                "No SQL warnings" if passed_warnings else "SQL warnings (result mismatch)"
            )
            # A broken connection (e.g. the SUT restarted, or the DBMS reset its
            # backends without a container restart): the queries after a
            # reconnect ran against a restarted DBMS.
            num_reconnects = extra.get("num_reconnects", 0)
            experiment._record_test(
                num_reconnects == 0,
                "No reconnects of the benchmarker" if num_reconnects == 0 else
                f"Reconnects of the benchmarker after broken connections: {num_reconnects}"
            )
            # dbmsbenchmarker only folds a query into Geo Times/Power@Size/Throughput@Size
            # for a connection if every active connection sharing this experiment code
            # completed it; one connection's failure silently drops the query from every
            # other connection's totals too, without tripping the 0-or-NaN column checks
            # above unless every query ends up dropped this way.
            # Compared as sets, not via the Per Phase num_of_queries column, which
            # sums the pooled count over the pods of a phase.
            num_active_queries = extra.get("num_active_queries", 0)
            missing_queries = extra.get("missing_queries")
            if num_active_queries > 0 and missing_queries is not None:
                passed_query_pool = len(missing_queries) == 0
                experiment._record_test(
                    passed_query_pool,
                    "All active queries counted in the totals" if passed_query_pool else
                    "Some active queries missing from the totals: " + ", ".join(map(str, missing_queries))
                )
            # EXPLAIN is opt-in (-se/--store-explain); skip rather than fail when
            # nothing was captured at all, since that is the common case of the
            # flag simply not being used, not a real defect.
            num_queries_with_explain = extra.get("num_queries_with_explain", 0)
            if num_queries_with_explain == 0:
                experiment._record_skipped_test("EXPLAIN captured for every active query (-se/--store-explain not used)")
            else:
                passed_explain = num_queries_with_explain == num_active_queries
                experiment._record_test(
                    passed_explain,
                    "EXPLAIN captured for every active query" if passed_explain else "EXPLAIN missing for some active queries"
                )
            experiment._record_workflow_test(workflow_actual, workflow_planned)
