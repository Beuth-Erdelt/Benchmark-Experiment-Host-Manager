"""
Logger evaluator: reads benchmark log files into DataFrames.

Provides :class:`LogEvaluator`, which extends :class:`EvaluatorBase` by parsing
bexhoma benchmarker log files produced by Kubernetes pods and
transforming them into structured pandas DataFrames. All
benchmark-specific evaluators inherit from :class:`LogEvaluator`.

Authors: Patrick K. Erdelt
Copyright (C) 2020 Patrick K. Erdelt
SPDX-License-Identifier: AGPL-3.0-or-later
See LICENSE for details.
"""
import pandas as pd
import os
from dbmsbenchmarker import read_metrics, write_metrics
from bexhoma import console
from ..literal_files import read_literal_file
from ..monitoring_math import is_sparse
from .base import EvaluatorBase, natural_sort, resolve_within_result_folder
from .pooling import HISTOGRAM_COLUMN, histograms_to_json, read_histograms
pd.set_option("display.max_rows", None)
pd.set_option('display.max_colwidth', None)

__all__ = ["LogEvaluator"]


def _read_metrics_if_exists(filename: str) -> pd.DataFrame | None:
    """The metrics of a CSV file, or ``None`` if there is no such file."""
    return read_metrics(filename) if os.path.isfile(filename) else None


class LogEvaluator(EvaluatorBase):
    """
    Evaluator base that reads benchmark log files into DataFrames.

    Extends :class:`base` by implementing :meth:`end_benchmarking` and
    :meth:`end_loading` to parse pod log files, store the resulting DataFrames
    as Parquet, and collect them into a single combined Parquet file per phase.
    The files are caches: :meth:`get_df_benchmarking` and :meth:`get_df_loading`
    build them again from the logs when they are missing.
    All benchmark-specific evaluators inherit from this class.
    """
    #: The tool's names for what bexhoma calls by a common name, as ``{tool's column: common column}``.
    #: :meth:`log_to_df` keeps the names of the tool (they are what its logs say and what the cached
    #: DataFrames of a result folder hold); everything that reads these DataFrames
    #: (:meth:`get_df_benchmarking`, :meth:`get_df_loading`) gets the common names. Common names are
    #: ``threads`` (client threads of a pod), ``errors`` and ``SF``.
    column_names: dict = {}

    #: The columns that identify a row of ``#### Per Connection``, in the order every benchmark shows them.
    IDENTITY_PER_CONNECTION = ('phase', 'job', 'experiment_run', 'client', 'benchmark_run', 'child')
    #: The columns that identify a row of ``#### Per Phase``, in the order every benchmark shows them.
    IDENTITY_PER_PHASE = ('phase', 'experiment_run', 'client', 'benchmark_run', 'pod_count')
    #: Suffix of the file a DataFrame of one pod log is stored in, next to the log.
    FRAME_SUFFIX = ".df.parquet"

    @staticmethod
    def write_frame(df: pd.DataFrame, filename: str) -> None:
        """
        Store a DataFrame as Parquet; a reader never sees a half-written file.

        :param df: The DataFrame.
        :param filename: The file.
        """
        filename_tmp = filename + ".tmp"
        df.to_parquet(filename_tmp)
        os.replace(filename_tmp, filename)

    @staticmethod
    def identity_first(df: pd.DataFrame, identity: tuple, source: pd.DataFrame = None) -> pd.DataFrame:
        """
        Put the identity columns of a summary table first, in their common order.

        Every benchmark calls this at the end of its
        :meth:`get_summary_benchmark_per_connection` (with
        :attr:`IDENTITY_PER_CONNECTION`) and :meth:`get_summary_benchmark_per_phase`
        (with :attr:`IDENTITY_PER_PHASE`), so that the tables of all benchmarks
        start alike and the benchmark's own columns follow.

        :param df: The table.
        :param identity: The identity columns, in order.
        :param source: DataFrame with the same index that the table was selected
            from; an identity column the table lacks is taken from it.
        :return: The table with the identity columns first; the other columns keep their order.
        :rtype: pandas.DataFrame
        """
        if df.empty:
            return df
        if source is not None:
            for column in identity:
                if column not in df.columns and column in source.columns:
                    df[column] = source[column]
        first = [column for column in identity if column in df.columns]
        return df[first + [column for column in df.columns if column not in first]]

    @staticmethod
    def add_histograms(df: pd.DataFrame, filename: str) -> pd.DataFrame:
        """
        Add the latency histograms of a pod log to the DataFrame of the pod.

        :param df: DataFrame of the pod.
        :param filename: The pod log.
        :return: The DataFrame with the column :data:`~bexhoma.evaluators.pooling.HISTOGRAM_COLUMN`,
            or unchanged when the log holds no (complete) histograms.
        :rtype: pandas.DataFrame
        """
        with open(filename, errors='replace') as f:
            histograms = read_histograms(f.read())
        return df if histograms is None else df.assign(**{HISTOGRAM_COLUMN: histograms_to_json(histograms)})

    def unify_columns(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Rename the tool's columns to the common names of :attr:`column_names`.

        :param df: Per-pod DataFrame as :meth:`log_to_df` built it.
        :return: The DataFrame with common column names; a column whose common name is taken stays.
        :rtype: pandas.DataFrame
        """
        renames = {old: new for old, new in self.column_names.items() if old in df.columns and new not in df.columns}
        return df.rename(columns=renames) if renames else df

    def end_benchmarking(self, jobname):
        """
        Parses all benchmarker log files for a job and caches results as Parquet files.

        Scans the result folder for files matching
        ``bexhoma-benchmarker-<jobname>*.dbmsbenchmarker.log``, calls
        :meth:`log_to_df` on each, and writes non-empty results to a
        ``<filename>.df.parquet`` side-car file.

        :param jobname: Job name used to filter matching log files.
        :type jobname: str
        """
        directory = os.fsencode(self.path)
        for file in os.listdir(directory):
            filename = os.fsdecode(file)
            if filename.startswith("bexhoma-benchmarker-" + jobname) and filename.endswith(".dbmsbenchmarker.log"):
                df = self.log_to_df(self.path + "/" + filename)
                if df.empty:
                    self.num_missing_benchmarking_dfs += 1
                else:
                    df = self.add_histograms(df, self.path + "/" + filename)
                    self.write_frame(df, self.path + "/" + filename + self.FRAME_SUFFIX)
    def pods_without_results(self, jobname: str) -> list[str]:
        """Benchmarker pods of a job whose log holds no result.

        :meth:`end_benchmarking` writes a ``<log>.df.parquet`` side-car for
        each log with a result; a log without one has none (cut, or the
        benchmark failed in the pod). Only for benchmarks with
        :attr:`RESULTS_PER_POD`.

        :param jobname: Job name used to filter matching log files.
        :return: The pod part of each log name without a result, sorted.
        :rtype: list[str]
        """
        if not self.RESULTS_PER_POD or not os.path.isdir(self.path):
            return []
        prefix, suffix = "bexhoma-benchmarker-" + jobname, ".dbmsbenchmarker.log"
        files = set(os.listdir(self.path))
        return sorted(filename[len("bexhoma-benchmarker-"):-len(suffix)] for filename in files
                      if filename.startswith(prefix) and filename.endswith(suffix)
                      and filename + self.FRAME_SUFFIX not in files)

    def live_checks(self, jobname: str) -> list[str]:
        """Checks of a benchmarker job that just ended, for ``-ff``: each pod left a result.

        The label is the one of :meth:`record_results_complete_test`, with the pods.

        :param jobname: Name of the job.
        :return: Labels of the failed checks.
        :rtype: list[str]
        """
        missing = self.pods_without_results(jobname)
        if missing:
            return [f"Results of all benchmarker pods - missing: {', '.join(missing)}"]
        return []

    def end_loading(self, jobname):
        """
        Parses all loader sensor log files for a job and caches results as Parquet files.

        Scans the result folder for files matching
        ``bexhoma-loading-<jobname>*.sensor.log``, calls :meth:`log_to_df` on
        each, prints a message when errors are detected, and writes non-empty
        results to a ``<filename>.df.parquet`` side-car file.

        :param jobname: Job name used to filter matching log files.
        :type jobname: str
        """
        directory = os.fsencode(self.path)
        for file in os.listdir(directory):
            filename = os.fsdecode(file)
            if filename.startswith("bexhoma-loading-" + jobname) and filename.endswith(".sensor.log"):
                full_path = self.path + "/" + filename
                df = self.log_to_df_loading(full_path)
                if df.empty:
                    self.num_missing_loading_dfs += 1
                    if full_path in self.workflow_errors:
                        console.error("Error in " + filename)
                        console.error(self.workflow_errors)
                else:
                    df = self.add_histograms(df, full_path)
                    self.write_frame(df, self.path + "/" + filename + self.FRAME_SUFFIX)
    def _collect_dfs(self, filename_result='', filename_source_start='', filename_source_end='', num_missing=0):
        """
        Collects all per-pod DataFrames for one phase and writes a combined Parquet file.

        Scans the result folder for files matching
        ``<filename_source_start>*<filename_source_end>``, concatenates their
        DataFrames, sets ``connection`` as the index, adds a ``missing_dfs`` column
        with the count of absent pod DataFrames, and writes the result to
        ``<filename_result>``.

        :param filename_result: Name of the combined output Parquet file.
        :type filename_result: str
        :param filename_source_start: Filename prefix used to match source Parquet files.
        :type filename_source_start: str
        :param filename_source_end: Filename suffix used to match source Parquet files.
        :type filename_source_end: str
        :param num_missing: Number of per-pod DataFrames that failed to parse and are absent from the union.
        :type num_missing: int
        """
        df_collected = None
        directory = os.fsencode(self.path)
        for file in os.listdir(directory):
            filename = os.fsdecode(file)
            if filename.startswith(filename_source_start) and filename.endswith(filename_source_end):
                try:
                    df = pd.read_parquet(self.path + "/" + filename)
                except Exception:
                    num_missing += 1
                    continue
                if not df.empty:
                    df_collected = df.copy() if df_collected is None else pd.concat([df_collected, df])
                else:
                    num_missing += 1
        if df_collected is not None and not df_collected.empty:
            if HISTOGRAM_COLUMN in df_collected.columns:
                # evaluators call fillna(0), which fails on a text column
                df_collected[HISTOGRAM_COLUMN] = df_collected[HISTOGRAM_COLUMN].fillna('')
            df_collected['missing_dfs'] = num_missing
            df_collected.set_index('connection', inplace=True, drop=False)
            self.write_frame(df_collected, self.path + "/" + filename_result)
    def _frame_name_benchmarking(self) -> str:
        """
        Return the combined benchmarking Parquet filename for this evaluator.

        Always returns ``bexhoma-benchmarker.{N}.all.df.parquet``, where ``N``
        is ``benchmark_run`` when set, or ``1`` when unset.

        :return: Parquet filename (basename only, not full path).
        :rtype: str
        """
        run = self.benchmark_run if self.benchmark_run > 0 else 1
        return f"bexhoma-benchmarker.{run}.all{self.FRAME_SUFFIX}"

    def _frame_name_loading(self) -> str:
        """
        Return the combined loading Parquet filename for this evaluator.

        Loading is performed once per experiment, shared across all benchmark
        runs, so the name is always ``bexhoma-loading.all.df.parquet``.

        :return: Parquet filename (basename only, not full path).
        :rtype: str
        """
        return f"bexhoma-loading.all{self.FRAME_SUFFIX}"

    def evaluate_results(self, pod_dashboard=''):
        """
        Parses all pod log files and persists the results as DataFrames in Parquet files.

        Calls :meth:`transform_all_logs_benchmarking` and :meth:`_collect_dfs` for the
        benchmarking phase when ``include_benchmarking`` is set, and analogously
        for the loading phase.  When ``benchmark_run > 0``, the benchmarking phase
        writes a per-benchmark file ``bexhoma-benchmarker.{N}.all.df.parquet``.
        """
        if self.include_benchmarking:
            self._evaluate_benchmarking()
        if self.include_loading:
            self._evaluate_loading()

    def _evaluate_benchmarking(self) -> None:
        """Parse the benchmarker logs and write the combined benchmarking DataFrame."""
        self.num_missing_benchmarking_dfs = 0
        self.transform_all_logs_benchmarking()
        self._collect_dfs(
            filename_result=self._frame_name_benchmarking(),
            filename_source_start="bexhoma-benchmarker",
            filename_source_end=".log" + self.FRAME_SUFFIX,
            num_missing=self.num_missing_benchmarking_dfs)

    def _evaluate_loading(self) -> None:
        """Parse the loader logs and write the combined loading DataFrame."""
        self.num_missing_loading_dfs = 0
        self.transform_all_logs_loading()
        self._collect_dfs(
            filename_result=self._frame_name_loading(),
            filename_source_start="bexhoma-loading",
            filename_source_end=".log" + self.FRAME_SUFFIX,
            num_missing=self.num_missing_loading_dfs)

    def get_df_benchmarking(self):
        """
        Returns the DataFrame containing all benchmarking-phase results.

        Reads from the combined Parquet file, triggering :meth:`evaluate_results`
        to generate it on first access if it does not yet exist (also in a
        result folder of an older version, which held pickle files instead).

        Ensures a ``pods`` column is present: when the file was written before
        this column was added (older runs), it is derived from ``pod_count``.

        :return: DataFrame of benchmarking results, or empty DataFrame when unavailable.
        :rtype: pandas.DataFrame
        """
        frame_path = self.path + "/" + self._frame_name_benchmarking()
        if not os.path.isfile(frame_path):
            self.evaluate_results()
        if os.path.isfile(frame_path):
            df = pd.read_parquet(frame_path)
            if 'pods' not in df.columns and 'pod_count' in df.columns:
                df['pods'] = df['pod_count']
            return self.unify_columns(df)
        return pd.DataFrame()

    def get_df_loading(self):
        """
        Returns the DataFrame containing all loading-phase results.

        Reads from the combined Parquet file. When it does not exist yet (also
        in a result folder of an older version, which held pickle files
        instead), it is built from the loader logs first.

        :return: DataFrame of loading results, or empty DataFrame when unavailable.
        :rtype: pandas.DataFrame
        """
        frame_path = self.path + "/" + self._frame_name_loading()
        if not os.path.isfile(frame_path) and self.include_loading:
            self._evaluate_loading()
        if os.path.isfile(frame_path):
            return self.unify_columns(pd.read_parquet(frame_path))
        return pd.DataFrame()
    def plot(self, df, column, x, y, plot_by=None, kind='line', dict_colors=None, figsize=(12,8)):
        """
        Plots one or more line (or other) charts from a DataFrame.

        When ``plot_by`` is ``None``, a single chart is produced with one line
        per value in ``column``.  When ``plot_by`` is given, a grid of sub-plots
        is created — one per group defined by ``plot_by`` — with lines split by
        ``column`` within each sub-plot.

        :param df: DataFrame containing the data to plot.
        :type df: pandas.DataFrame
        :param column: Column whose unique values define individual lines.
        :type column: str
        :param x: Column to use as the x-axis.
        :type x: str
        :param y: Column to use as the y-axis.
        :type y: str
        :param plot_by: Optional column whose values define separate sub-plots.
        :type plot_by: str or None
        :param kind: Plot kind passed to ``DataFrame.plot`` (e.g. ``'line'``, ``'bar'``).
        :type kind: str
        :param dict_colors: Optional colour mapping for the ``kind`` keyword.
        :type dict_colors: dict or None
        :param figsize: Figure size as ``(width, height)`` in inches.
        :type figsize: tuple
        :return: Matplotlib axes object (single axes when ``plot_by`` is ``None``).
        """
        # matplotlib is not a dependency of bexhoma: only this plot needs it
        import matplotlib.pyplot as plt
        if plot_by is None:
            fig, ax = plt.subplots()
            for key, grp in df.groupby(column):
                labels = f"{key} {column}"
                ax = grp.plot(ax=ax, kind=kind, x=x, y=y, title=y, label=labels, figsize=figsize)
                ax.set_ylim(0,df[y].max())
            plt.legend(loc='best')
            return ax
        else:
            row_idx = 0
            col_idx = 0
            groups = df.groupby(plot_by)
            num_rows = (len(groups) + 1) // 2
            fig, axes = plt.subplots(nrows=num_rows, ncols=2, sharex=True, squeeze=False,
                                     figsize=(figsize[0], figsize[1] * num_rows))
            for key1, grp in groups:
                for key2, grp2 in grp.groupby(column):
                    labels = f"{key1} {plot_by}, {key2} {column}"
                    if dict_colors is not None and len(dict_colors):
                        ax = grp2.plot(ax=axes[row_idx, col_idx], kind=kind, x=x, y=y, label=labels, title=y,
                                       figsize=figsize, layout=(num_rows, 2), color=dict_colors)
                    else:
                        ax = grp2.plot(ax=axes[row_idx, col_idx], kind=kind, x=x, y=y, label=labels, title=y,
                                       figsize=figsize, layout=(num_rows, 2))
                    ax.set_ylim(0, df[y].max())
                col_idx += 1
                if col_idx > 1:
                    row_idx += 1
                    col_idx = 0
            plt.legend(loc='best')
            plt.tight_layout()
            plt.show()
    # ------------------------------------------------------------------
    # What the evaluator of a benchmark implements.
    #
    # Required: the two summary tables. Everything else has a default that
    # suits a benchmark without that feature.
    # ------------------------------------------------------------------
    def get_summary_benchmark_per_connection(self) -> pd.DataFrame:
        """
        The table of ``#### Per Connection``: one row per benchmarking pod.

        Required. Starts with the identity of the pod (:attr:`IDENTITY_PER_CONNECTION`,
        put first by :meth:`identity_first`), followed by what the benchmark measures.

        :return: DataFrame indexed by connection, the index named ``"connection"``.
        :rtype: pandas.DataFrame
        """
        raise NotImplementedError(f"{type(self).__name__} must implement get_summary_benchmark_per_connection()")

    def get_summary_benchmark_per_phase(self) -> pd.DataFrame:
        """
        The table of ``#### Per Phase``: the pods of a phase aggregated to one row.

        Required. Starts with the identity of the phase (:attr:`IDENTITY_PER_PHASE`,
        put first by :meth:`identity_first`). The result is also what
        :meth:`record_tests` gets as ``df_reduced``.

        :return: DataFrame indexed by phase, the index named ``"DBMS"``.
        :rtype: pandas.DataFrame
        """
        raise NotImplementedError(f"{type(self).__name__} must implement get_summary_benchmark_per_phase()")

    def get_summary_benchmark_per_phase_multitenant(self) -> pd.DataFrame:
        """
        The ``#### Per Phase`` table of a multi-tenant experiment.

        Default: the same table as without tenants. Override to aggregate per tenant.

        :return: DataFrame indexed by phase.
        :rtype: pandas.DataFrame
        """
        return self.get_summary_benchmark_per_phase()

    def get_summary_loading_per_run(self) -> pd.DataFrame:
        """
        The table of ``### Loading / #### Per Run``.

        Default: :meth:`get_loading_per_run`, which reduces the per-connection
        loading DataFrame to one row per ``(code, configuration, experiment_run)``
        and adds a ``'Throughput [SF/h]'`` column, without the columns that are
        the same for the whole experiment. Override for a benchmark whose loader
        reports metrics of its own.

        :return: DataFrame with one row per configuration and experiment run, indexed as ``"DBMS"``.
        :rtype: pandas.DataFrame
        """
        df = self.get_loading_per_run()
        df.drop('code', axis=1, inplace=True, errors='ignore')
        df.drop('configuration', axis=1, inplace=True, errors='ignore')
        return df.rename_axis(index="DBMS")

    def benchmarking_set_datatypes(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Cast the columns of the per-pod benchmarking DataFrame (:meth:`get_df_benchmarking`) to their types.

        Default: unchanged. Override when :meth:`log_to_df` yields strings that
        are to be aggregated as numbers.

        :param df: Per-pod DataFrame.
        :return: The DataFrame with typed columns.
        :rtype: pandas.DataFrame
        """
        return df

    def benchmarking_aggregate_by_parallel_pods(self, df: pd.DataFrame, columns: list | None = None) -> pd.DataFrame:
        """
        Aggregate the typed per-pod DataFrame to one row per group of parallel pods.

        Default: unchanged. Override to say how each metric of the benchmark
        combines across pods (sum of throughputs, maximum of latencies, ...).

        :param df: Typed per-pod DataFrame.
        :param columns: Columns that identify a group.
        :return: Aggregated DataFrame.
        :rtype: pandas.DataFrame
        """
        if columns is None:
            columns = ["phase"]
        return df

    # Optional: time series parsed from the benchmarker logs, for the collectors.
    def parse_log_file(self, file_path: str) -> pd.DataFrame:
        """
        Parse the time series of one benchmarker pod log.

        Optional. Implement together with :meth:`benchmark_logs_to_timeseries_df`
        for a tool that logs its progress while it runs.

        :param file_path: Path of the log file.
        :return: DataFrame with one row per logged interval.
        :rtype: pandas.DataFrame
        """
        raise NotImplementedError(f"{type(self).__name__} has no time series of its logs")

    def benchmark_logs_to_timeseries_df(self, list_logs: list, metric: str | None = None,
                                        aggregate: bool = True) -> pd.DataFrame:
        """
        Combine the time series of several benchmarker pod logs for one metric.

        Optional, see :meth:`parse_log_file`.

        :param list_logs: Paths of the log files.
        :param metric: Name of the metric; each tool has its own names and default.
        :param aggregate: Whether to aggregate the pods into one series.
        :rtype: pandas.DataFrame
        """
        raise NotImplementedError(f"{type(self).__name__} has no time series of its logs")

    def get_benchmark_logs_timeseries_df_aggregated(self, metric: str | None = None, configuration: str = "",
                                                    client: str = '1', experiment_run: str = '1') -> pd.DataFrame:
        """
        The time series of a phase, aggregated over its pods.

        Optional, see :meth:`parse_log_file`.

        :rtype: pandas.DataFrame
        """
        raise NotImplementedError(f"{type(self).__name__} has no time series of its logs")

    def get_benchmark_logs_timeseries_df_single(self, metric: str | None = None, configuration: str = "",
                                                client: str = '1', experiment_run: str = '1') -> pd.DataFrame:
        """
        The time series of a phase, one column per pod.

        Optional, see :meth:`parse_log_file`.

        :rtype: pandas.DataFrame
        """
        raise NotImplementedError(f"{type(self).__name__} has no time series of its logs")

    def transform_monitoring_results(self, component="loading"):
        """
        Combines per-connection monitoring CSV files into a single wide-format CSV,
        one column per SUT.

        For example, per-connection files like::

            query_datagenerator_metric_total_cpu_util_MonetDB-NIL-1-1.csv
            query_datagenerator_metric_total_cpu_util_MonetDB-NIL-1-2.csv

        are merged into::

            query_datagenerator_metric_total_cpu_util.csv

        A connection's identity is its ``orig_name`` when it has one, its own
        ``name`` otherwise. What matters here: once an identity has been
        merged in, any other connection resolving to the same identity is
        skipped, instead of being merged in again. Without that guard,
        several connections sharing one ``orig_name`` (how DBMSBenchmarker
        represents parallel loaders/clients against a single physical SUT)
        each load and merge the *same* file under the *same* column name,
        and pandas' merge silently renames the second one to ``_x``/``_y``
        instead of erroring, corrupting the combined metric. If the job-level
        file named after the identity doesn't exist (some components, e.g.
        ``loading``, only ever write that one, before ``benchmark.py read``
        has expanded ``connections.config`` into per-pod entries; others only
        write per-pod files), a connection's own per-pod file is tried as a
        fallback and stands in for the whole identity.

        Every per-connection file read along the way is deleted afterward,
        since the combined file is the only one downstream code
        (:meth:`get_monitoring_metric`) reads. Each filename is resolved via
        :func:`resolve_within_result_folder` before deletion, since connection
        names originate from ``connections.config`` rather than a hardcoded
        value.

        Idempotent across repeated calls: an existing combined file is loaded
        first and used as the starting point, so an identity resolved (and
        thus deleted) by an earlier call is not lost from the combined file
        just because its per-connection source is already gone.

        :param component: Component label used in the metric filename prefix
                          (e.g. ``'loading'``, ``'benchmarking'``).
        :type component: str
        """
        connections_sorted = self.get_connection_config()
        metric_keys = self.get_monitoring_metrics()
        for metric_key in metric_keys:
            out_filename = f"query_{component}_metric_{metric_key}.csv"
            df_all = _read_metrics_if_exists(self.path + "/" + out_filename)
            connection_filenames = []
            processed_names = set()
            for connection in connections_sorted:
                connectionname = connection.get('orig_name', connection['name'])
                filename = f"query_{component}_metric_{metric_key}_{connectionname}.csv"
                connection_filenames.append(filename)
                own_filename = filename
                if connection['name'] != connectionname:
                    own_filename = "query_{component}_metric_{metric}_{connection}.csv".format(
                        component=component, metric=metric_key, connection=connection['name']
                    )
                    connection_filenames.append(own_filename)
                if connectionname in processed_names:
                    continue
                df = _read_metrics_if_exists(self.path + "/" + filename)
                if df is None and own_filename != filename:
                    # job-level file doesn't exist; fall back to this connection's own per-pod file
                    filename = own_filename
                    df = _read_metrics_if_exists(self.path + "/" + filename)
                if df is None:
                    continue
                processed_names.add(connectionname)
                df.columns = [connectionname]
                if df_all is None:
                    df_all = df
                else:
                    if connectionname in df_all.columns:
                        df_all = df_all.drop(columns=[connectionname])
                    df_all = df_all.merge(df, how='outer', left_index=True, right_index=True)
            if df_all is not None:
                write_metrics(self.path + "/" + out_filename, df_all)
            for filename in connection_filenames:
                resolved = resolve_within_result_folder(self.path, filename)
                if resolved is not None and os.path.isfile(resolved):
                    os.remove(resolved)
    def get_monitoring_metric(self, metric, component="loading"):
        """
        Returns a wide-format DataFrame of a single monitoring metric for a component.

        Reads the pre-combined CSV produced by :meth:`transform_monitoring_results`
        (or by DBMSBenchmarker's ``metrics.evaluation.py`` in the dashboard pod)
        and returns it transposed so that rows are timestamps and columns are connections.

        A metric that ``cluster.config`` marks sparse for the component
        (:func:`bexhoma.monitoring_math.is_sparse`) has a series only while its
        value is not 0, so in its columns a step without data (NaN since
        DBMSBenchmarker 0.18.0) is 0. Other gaps stay NaN.

        :param metric: Metric key (e.g. ``'cpu_throttled_seconds_total'``).
        :type metric: str
        :param component: Component label used in the metric filename prefix.
        :type component: str
        :return: Wide-format DataFrame, or empty DataFrame if the file does not exist.
        :rtype: pandas.DataFrame
        """
        filename = f'/query_{component}_metric_{metric}.csv'
        if os.path.isfile(self.path+"/"+filename):
            df = pd.read_csv(self.path+"/"+filename).T
            df = df.reindex(index=natural_sort(df.index))
            df = df.T
            sparse = self._sparse_columns(df.columns, metric, component)
            if sparse:
                # the series exists only while the value is not 0: a step without data is 0
                df[sparse] = df[sparse].fillna(0.0)
            return df
        else:
            return pd.DataFrame()
    def _sparse_columns(self, columns, metric, component):
        """The columns whose connection marks the metric sparse for the component.

        A column is named after the connection's ``orig_name`` or ``name``, as
        :meth:`transform_monitoring_results` writes it.
        """
        try:
            connections = self.get_connection_config()
        except (OSError, SyntaxError, ValueError):
            return []
        sparse: set = set()
        for connection in connections:
            if is_sparse(connection, metric, component):
                sparse.update((connection.get('orig_name'), connection.get('name')))
        return [column for column in columns if column in sparse]
    def get_monitoring_metrics(self):
        """
        Returns the metric keys of the monitoring blocks of all connections, as DBMS may have different metrics.

        :return: List of metric key strings, or empty list when no metrics are configured.
        :rtype: list[str]
        """
        names = {}
        for conn in self.get_connection_config():
            names.update(dict.fromkeys((conn.get('monitoring') or {}).get('metrics') or {}))
        return list(names)

    def get_connection_config(self):
        """
        Returns the parsed ``connections.config`` as a list of connection dicts,
        sorted by connection name.

        :return: List of connection configuration dicts.
        :rtype: list[dict]
        """
        connections = read_literal_file(self.path + "/connections.config")
        return sorted(connections, key=lambda conn: conn['name'])

    #: Each benchmarker pod writes one result of its own (``log_to_df``), named
    #: ``<job>-<child>``; then :meth:`record_results_complete_test` applies.
    RESULTS_PER_POD = False

    def rows_with_results(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Rows of :meth:`get_df_benchmarking` that carry a benchmark result.

        Default: every row, as ``log_to_df`` returns an empty frame for a log
        without a result. Override where a log without a result still gives a row.

        :param df: Raw per-pod benchmarking rows.
        :return: The rows with a result.
        :rtype: pandas.DataFrame
        """
        return df

    def record_results_complete_test(self, experiment, df_connections: pd.DataFrame) -> None:
        """
        Record whether every planned benchmarker pod left exactly one result.

        The planned pods are the rows of :meth:`get_connections_of_experiment`
        of this benchmark (one per pod, named ``<job>-<child>``). A pod whose
        log was not fetched, was cut, or holds no result is missing; two pods
        with the same child number (a pod retried by Kubernetes) are a
        duplicate. Either changes the summed throughput without any other test
        noticing it.

        :param experiment: The owning experiment object.
        :param df_connections: Output of :meth:`get_connections_of_experiment`.
        """
        if not self.RESULTS_PER_POD:
            return
        if df_connections is None or df_connections.empty or 'connection' not in df_connections.columns:
            return
        planned = df_connections
        if self.benchmark_run > 0 and 'benchmark_run' in planned.columns:
            planned = planned[planned['benchmark_run'].astype(int) == self.benchmark_run]
        planned_names = {str(name).lower() for name in planned['connection']}
        if not planned_names:
            return
        df = self.rows_with_results(self.get_df_benchmarking())
        pods_per_connection: dict = {}
        if not df.empty and 'connection' in df.columns:
            pod_column = df['pod'] if 'pod' in df.columns else pd.Series(range(len(df)), index=df.index)
            for connection, pod in zip(df['connection'], pod_column):
                pods_per_connection.setdefault(str(connection).lower(), set()).add(pod)
        missing = sorted(planned_names - set(pods_per_connection))
        duplicate = sorted(c for c, pods in pods_per_connection.items() if c in planned_names and len(pods) > 1)
        label = "Results of all benchmarker pods"
        if missing:
            console.warning(f"benchmarker pods without results: {', '.join(missing)}")
            label += f" - missing: {', '.join(missing)}"
        if duplicate:
            console.warning(f"more than one benchmarker pod with the same child: {', '.join(duplicate)}")
            label += f" - same child twice: {', '.join(duplicate)}"
        experiment._record_test(not missing and not duplicate, label)

    def record_tests(self, experiment, df_loading: pd.DataFrame, df_reduced: pd.DataFrame,
                     workflow_actual: dict, workflow_planned: dict, **extra) -> None:
        """
        Record pass/fail test results for this benchmark.

        Default: tests only that the workflow matches the plan. Override in
        benchmark-specific evaluator subclasses to test metric columns.

        :param experiment: The owning experiment object.
        :param df_loading: Per-run loading DataFrame.
        :param df_reduced: Per-phase execution DataFrame.
        :param workflow_actual: Reconstructed actual workflow dict.
        :param workflow_planned: Planned workflow dict from workload config.
        """
        if experiment.benchmarking_is_active():
            experiment._record_workflow_test(workflow_actual, workflow_planned)


