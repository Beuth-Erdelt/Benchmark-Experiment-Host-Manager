"""
Base evaluator class for bexhoma experiments.

Provides :func:`natural_sort` and :class:`EvaluatorBase`, which loads an experiment
result folder, parses workflow state and connection configuration, and
exposes monitoring data. All other evaluators inherit from :class:`EvaluatorBase`
via :class:`LogEvaluator`.

Authors: Patrick K. Erdelt
Copyright (C) 2020 Patrick K. Erdelt
SPDX-License-Identifier: AGPL-3.0-or-later
See LICENSE for details.
"""
import pandas as pd
import os
import re
import json
from datetime import datetime

from bexhoma import console
from ..literal_files import read_config_file, read_literal_file
pd.set_option("display.max_rows", None)
pd.set_option('display.max_colwidth', None)

__all__ = ["EvaluatorBase", "natural_sort", "natural_sort_rows", "resolve_within_result_folder"]


def natural_sort(items):
    """
    Sorts a list in natural (human) order so that embedded digit runs are
    compared numerically rather than lexicographically.  Works for lists of
    strings, integers, or any mix whose elements have a meaningful ``str()``
    representation.

    :param items: List to sort.
    :type items: list
    :return: Sorted list.
    :rtype: list
    """
    return sorted(items, key=_natural_key)


def _natural_key(key) -> list:
    """Sort key of :func:`natural_sort`: digit runs as numbers, the rest lower case."""
    return [int(part) if part.isdigit() else part.lower() for part in re.split('([0-9]+)', str(key))]


def natural_sort_rows(df):
    """
    Rows of a DataFrame in natural order of its index, like
    ``df.reindex(index=natural_sort(df.index))``, but keeping rows with the same
    index label (e.g. two pods of one connection after a retried pod), where
    ``reindex`` raises.

    :param df: DataFrame to sort.
    :type df: pandas.DataFrame
    :return: The same rows, sorted.
    :rtype: pandas.DataFrame
    """
    order = sorted(range(len(df.index)), key=lambda position: _natural_key(df.index[position]))
    return df.iloc[order]


def resolve_within_result_folder(root: str, name: str) -> str | None:
    """
    Resolve ``name`` as a path inside ``root``, refusing anything that escapes it.

    Call this before deleting a file or folder whose name is sourced from
    experiment metadata (e.g. a connection name read from ``connections.config``)
    rather than hardcoded, so a crafted or unexpected value (``..`` segments, an
    absolute path) can never resolve to a location outside the experiment result
    folder.

    :param root: Directory the resolved path must stay inside (normally
        ``self.path``, the experiment result folder).
    :type root: str
    :param name: Untrusted relative file or folder name to resolve under ``root``.
    :type name: str
    :return: The resolved absolute path, or ``None`` if it would escape ``root``
        or equal ``root`` itself.
    :rtype: str | None
    """
    root_real = os.path.realpath(root)
    candidate_real = os.path.realpath(os.path.join(root, name))
    try:
        inside = os.path.commonpath([root_real, candidate_real]) == root_real
    except ValueError:
        # commonpath raises when the paths don't share a drive/root at all
        inside = False
    if not inside or candidate_real == root_real:
        return None
    return candidate_real


def _chosen_data_layout(parameter: dict) -> dict:
    """
    DDL parameters (``-xddl``) and data source (``-xsrc``) the experiment chose for a connection.

    :param parameter: The ``parameter`` section of a connection entry.
    :type parameter: dict
    :return: ``ddl_*`` and ``data_source`` columns, only those that were chosen.
    :rtype: dict
    """
    # recorded as ddl_<key> (a reused volume's value wins)
    chosen = {key: value for key, value in parameter.items()
              if str(key).startswith('ddl_') and not isinstance(value, (list, dict))}
    # absent when the experiment did not choose a source: the DBMS's own tables
    if 'DATA_SOURCE' in parameter:
        chosen['data_source'] = parameter['DATA_SOURCE']
    return chosen


class EvaluatorBase:
    """
    Base evaluator for a single bexhoma experiment.

    Loads the experiment result folder identified by ``code`` inside ``path``,
    provides helpers for scanning log files and reconstructing the workflow,
    and exposes connection/loading metadata.  All benchmark-specific evaluators
    inherit from this class (via :class:`logger`).

    :param code: Experiment identifier — also the name of the result sub-folder.
    :param path: Root path that contains the result folders.
    :param include_loading: Whether loading-phase results are expected.
    :param include_benchmarking: Whether benchmarking-phase results are expected.
    :param benchmark_run: 1-based position in the benchmark sequence; 0 means unset.
    :param name: Short identifier matching the ``"name"`` field of this
        benchmark's experiment dict entries; empty means unset.
    """
    def __init__(self, code, path, include_loading=False, include_benchmarking=True, benchmark_run: int = 0,
                 name: str = ''):
        """
        :param code: Experiment identifier — also the name of the result sub-folder.
        :param path: Root path that contains the result folders.
        :param include_loading: Whether loading-phase results are expected.
        :param include_benchmarking: Whether benchmarking-phase results are expected.
        :param benchmark_run: 1-based position of this evaluator in the benchmark sequence; 0 means unset.
        :type benchmark_run: int
        :param name: Short identifier matching the ``"name"`` field of this
            benchmark's experiment dict entries; empty means unset.
        :type name: str
        """
        self.path = path + "/" + code
        self.code = code
        self.include_loading = include_loading
        self.include_benchmarking = include_benchmarking
        self.benchmark_run: int = benchmark_run
        self.name: str = name
        self._experiment_dict_cache: dict = {}
        self.experiment = None
        self.workflow_errors: dict = dict()
        self.num_missing_benchmarking_dfs = 0
        self.num_missing_loading_dfs = 0

    def _load_experiment_dict(self, configuration: str) -> dict:
        """
        Load and cache the persisted experiment dict for one configuration.

        Reads ``bexhoma-experiment-dict-{configuration}-{code}.json`` (or the
        ``bexhoma-experiment-dict-{configuration}.json`` of result folders
        written before ``{code}`` joined the name), written once per
        configuration at the start of every run (see
        ``experiments/base.py::work_benchmark_list()``), so the exact round/entry
        layout that was actually submitted can be consulted after the fact.

        :param configuration: SUT configuration name.
        :type configuration: str
        :return: Parsed experiment dict, or an empty dict if the file is absent
                 or unreadable.
        :rtype: dict
        """
        if configuration not in self._experiment_dict_cache:
            # Matched case-insensitively: configuration names reconstructed from a
            # Kubernetes job/pod name (see transform_all_logs_benchmarking() and
            # transform_all_logs_loading()) are lower-cased by
            # SutConfiguration.generate_component_name(). The writer
            # (experiments/base.py::work_benchmark_list()) now lowercases this
            # filename too, but result folders from before that fix still have it
            # written with the configuration's original casing (e.g. "PostgreSQL-A2"),
            # so this stays case-insensitive rather than assuming every existing
            # file was written post-fix.
            result = {}
            code = os.path.basename(os.path.normpath(self.path))
            targets = {
                f"bexhoma-experiment-dict-{configuration}-{code}.json".lower(),
                f"bexhoma-experiment-dict-{configuration}.json".lower(),
            }
            try:
                for entry in sorted(os.listdir(self.path), key=len, reverse=True):
                    if entry.lower() in targets:
                        with open(f"{self.path}/{entry}", 'r') as f:
                            result = json.load(f)
                        break
            except (OSError, ValueError):
                result = {}
            self._experiment_dict_cache[configuration] = result
        return self._experiment_dict_cache[configuration]

    def is_own_benchmark(self, configuration: str, client: int, benchmark_run: int) -> bool:
        """
        Decide whether a connection identified by ``(configuration, client, benchmark_run)``
        belongs to this evaluator's own benchmark.

        Looks up ``experiment_dict['benchmarker'][client - 1][benchmark_run - 1]['name']``
        from the persisted per-configuration experiment dict (see
        :meth:`_load_experiment_dict`) and compares it to :attr:`name`. This is robust to
        ``benchmark_run`` denoting a different benchmark type in different rounds (e.g. a
        benchmark that runs alone in one round and alongside another benchmark in a
        different round) — unlike a raw ``benchmark_run == self.benchmark_run`` comparison,
        which assumes every round has the same entries in the same order.

        Falls back to ``benchmark_run == self.benchmark_run`` when :attr:`name` is unset
        or the experiment dict lookup fails (e.g. offline results predating this
        mechanism), preserving the prior behaviour.

        :param configuration: SUT configuration name.
        :type configuration: str
        :param client: 1-based client round number.
        :type client: int
        :param benchmark_run: 1-based position within that round.
        :type benchmark_run: int
        :return: Whether this connection belongs to this evaluator's benchmark.
        :rtype: bool
        """
        if self.name:
            resolved_name = self.get_benchmark_name_at(configuration, client, benchmark_run)
            if resolved_name is not None:
                return resolved_name == self.name
        if self.benchmark_run > 0:
            return benchmark_run == self.benchmark_run
        return True

    def get_benchmark_name_at(self, configuration: str, client: int, benchmark_run: int):
        """
        Resolve the ``name`` field of the experiment dict entry at ``(configuration,
        client, benchmark_run)``.

        :param configuration: SUT configuration name.
        :type configuration: str
        :param client: 1-based client round number.
        :type client: int
        :param benchmark_run: 1-based position within that round.
        :type benchmark_run: int
        :return: The entry's ``name``, or ``None`` if the experiment dict is
                 unavailable or the indices are out of range.
        :rtype: str or None
        """
        experiment_dict = self._load_experiment_dict(configuration)
        try:
            entry = experiment_dict['benchmarker'][client - 1][benchmark_run - 1]
            return entry.get('name')
        except (KeyError, IndexError, TypeError):
            return None

    def is_own_loading(self, configuration: str, data_job: int) -> bool:
        """
        Decide whether a loader connection identified by ``(configuration, data_job)``
        belongs to this evaluator's own benchmark.

        Looks up ``experiment_dict['loader'][data_job - 1]`` from the persisted
        per-configuration experiment dict (see :meth:`_load_experiment_dict`) and
        matches it against :attr:`name`. Unlike benchmarker entries (whose ``name``
        directly matches the owning benchmark's own name), loader
        entries name themselves after the experiment type with a conventional
        ``'-loader'`` suffix (``'<name>-loader'``), which need not equal
        the benchmark's name. So a match is accepted either
        via the entry's ``name`` with that suffix stripped, or via its
        ``benchmarker`` field (the tool identifier).

        Falls back to ``data_job == self.benchmark_run`` when :attr:`name` is unset
        or the experiment dict lookup fails, preserving the prior behaviour.

        :param configuration: SUT configuration name.
        :type configuration: str
        :param data_job: 1-based position of the loader entry (``BEXHOMA_DATA_JOB``).
        :type data_job: int
        :return: Whether this connection belongs to this evaluator's benchmark.
        :rtype: bool
        """
        if self.name:
            entry = self._get_loader_entry(configuration, data_job)
            if entry is not None:
                entry_name = entry.get('name', '')
                if entry_name.endswith('-loader'):
                    entry_name = entry_name[:-len('-loader')]
                return self.name in (entry_name, entry.get('benchmarker'))
        if self.benchmark_run > 0:
            return data_job == self.benchmark_run
        return True

    def _get_loader_entry(self, configuration: str, data_job: int):
        """
        Resolve the experiment dict loader entry at ``(configuration, data_job)``.

        :param configuration: SUT configuration name.
        :type configuration: str
        :param data_job: 1-based position of the loader entry.
        :type data_job: int
        :return: The entry dict, or ``None`` if the experiment dict is
                 unavailable or the index is out of range.
        :rtype: dict or None
        """
        experiment_dict = self._load_experiment_dict(configuration)
        try:
            return experiment_dict['loader'][data_job - 1]
        except (KeyError, IndexError, TypeError):
            return None

    def log_to_df(self, filename):
        """
        Scans a pod log file for known errors and records them in ``self.workflow_errors``.

        Returns an empty DataFrame; subclasses override this method to also parse
        benchmark results out of the log. A log that cannot be read is an error too.

        :param filename: Absolute path to the log file.
        :type filename: str
        :return: Empty DataFrame (subclasses return populated DataFrames).
        :rtype: pandas.DataFrame
        """
        self.workflow_errors[filename] = dict()
        try:
            with open(filename, encoding='utf-8', errors='replace') as f:
                lines = f.readlines()
            stdout = "".join(lines)
            def test_for_known_errors(text, error_message):
                # only in lines with the message: the search is quadratic in the length of a line,
                # and a line with a latency histogram has 100 KB
                matches = [match for line in text.split('\n') if error_message in line
                           for match in re.findall('(.+?)' + error_message, line)]
                if matches:
                    self.workflow_errors[filename][error_message] = matches
            test_for_known_errors(stdout, 'Temporary failure in name resolution')
        except OSError as error:
            self.workflow_errors[filename]['log could not be read'] = [str(error)]
        if not self.workflow_errors[filename]:
            del self.workflow_errors[filename]
        return pd.DataFrame()

    def log_to_df_loading(self, filename: str) -> pd.DataFrame:
        """
        Parse a loading pod log file and return the result as a DataFrame.

        Default implementation delegates to :meth:`log_to_df`, which is
        correct for benchmarks whose loading and benchmarking log formats are
        identical.  Subclasses where the formats differ must
        override this method.

        :param filename: Absolute path to the loading log file.
        :type filename: str
        :return: DataFrame of loading results, or empty DataFrame on failure.
        :rtype: pandas.DataFrame
        """
        return self.log_to_df(filename)

    def transform_all_logs_benchmarking(self):
        """
        Iterates over all benchmarker log files and calls :meth:`end_benchmarking` for each.

        Only processes log files that :meth:`is_own_benchmark` identifies as belonging to
        this evaluator's own benchmark (resolved via the persisted experiment dict, or by
        raw ``benchmark_run`` position when that lookup is unavailable), so that each
        evaluator in a multi-benchmark experiment only ingests its own logs.
        """
        directory = os.fsencode(self.path)
        for file in os.listdir(directory):
            filename = os.fsdecode(file)
            if filename.startswith("bexhoma-benchmarker") and filename.endswith(".dbmsbenchmarker.log"):
                inner = filename[len("bexhoma-benchmarker-"):-len(".dbmsbenchmarker.log")]
                jobname = inner[:inner.rindex("-")]
                # jobname (lower-cased by SutConfiguration.generate_component_name()) is
                # "{configuration}-{experiment}-{experiment_run}-{client}-{benchmark_run}" —
                # drop all 4 trailing segments to recover configuration, which may itself
                # contain dashes.
                parts = jobname.split("-")
                try:
                    file_benchmark_run = int(parts[-1])
                    file_client = int(parts[-2])
                    file_configuration = "-".join(parts[:-4])
                except (ValueError, IndexError):
                    file_benchmark_run = 1
                    file_client = 0
                    file_configuration = ''
                if not self.is_own_benchmark(file_configuration, file_client, file_benchmark_run):
                    continue
                self.end_benchmarking(jobname)

    def transform_all_logs_loading(self):
        """
        Iterates over all loader sensor log files and calls :meth:`end_loading` for each.

        Only processes log files that :meth:`is_own_loading` identifies as belonging to
        this evaluator's own benchmark (resolved via the persisted experiment dict, or by
        raw ``benchmark_run`` position when that lookup is unavailable), so that each
        evaluator only ingests its own loading logs.
        """
        directory = os.fsencode(self.path)
        for file in os.listdir(directory):
            filename = os.fsdecode(file)
            if filename.startswith("bexhoma-loading") and filename.endswith(".sensor.log"):
                inner = filename[len("bexhoma-loading-"):-len(".sensor.log")]
                jobname = inner[:inner.rindex("-")]
                # jobname is "{configuration}-{experiment}-{experiment_run}-1-{data_job}" —
                # same 4 trailing segments as the benchmarker job name (client is always
                # '1' for loading jobs; see LoadingCoordinator.start_pod()).
                parts = jobname.split("-")
                try:
                    file_data_job = int(parts[-1])
                    file_configuration = "-".join(parts[:-4])
                except (ValueError, IndexError):
                    file_data_job = 1
                    file_configuration = ''
                if not self.is_own_loading(file_configuration, file_data_job):
                    continue
                self.end_loading(jobname)
    def end_benchmarking(self, jobname):
        """
        Processes all benchmarker log files for a given job name.

        Scans the result folder for files matching
        ``bexhoma-benchmarker-<jobname>*.dbmsbenchmarker.log`` and calls
        :meth:`log_to_df` on each one.

        :param jobname: Job name used to filter matching log files.
        :type jobname: str
        """
        directory = os.fsencode(self.path)
        for file in os.listdir(directory):
            filename = os.fsdecode(file)
            if filename.startswith("bexhoma-benchmarker-" + jobname) and filename.endswith(".dbmsbenchmarker.log"):
                self.log_to_df(self.path + "/" + filename)

    def live_checks(self, jobname: str) -> list[str]:
        """Checks of a benchmarker job that just ended, for ``-ff`` (#1091).

        Called after :meth:`end_benchmarking` of the job. A benchmark whose
        results can be judged while the experiment runs overrides this; the
        labels are those of its summary tests.

        :param jobname: Name of the job.
        :return: Labels of the failed checks; empty if nothing failed or nothing can be judged yet.
        :rtype: list[str]
        """
        return []

    def end_loading(self, jobname):
        """
        Processes all loader sensor log files for a given job name.

        Scans the result folder for files matching
        ``bexhoma-loading-<jobname>*.sensor.log`` and calls
        :meth:`log_to_df` on each one.

        :param jobname: Job name used to filter matching log files.
        :type jobname: str
        """
        directory = os.fsencode(self.path)
        for file in os.listdir(directory):
            filename = os.fsdecode(file)
            if filename.startswith("bexhoma-loading-" + jobname) and filename.endswith(".sensor.log"):
                self.log_to_df(self.path + "/" + filename)
    def _collect_dfs(self, filename_result='', filename_source_start='', filename_source_end='', num_missing=0):
        """
        No-op base implementation; overridden by :class:`logger` to collect the DataFrames of the pods.

        :param filename_result: Name of the combined Parquet file to write.
        :type filename_result: str
        :param filename_source_start: Filename prefix used to match source Parquet files.
        :type filename_source_start: str
        :param filename_source_end: Filename suffix used to match source Parquet files.
        :type filename_source_end: str
        :param num_missing: Number of per-pod DataFrames that failed to parse and are absent from the union.
        :type num_missing: int
        """
        pass
    def cleanup_connection_subfolders(self) -> None:
        """
        No-op base implementation; overridden by :class:`DbmsBenchmarkerEvaluator`
        to delete each connection's private DBMSBenchmarker working-directory
        subfolder (only that evaluator's benchmarker tool creates one).
        """
        pass
    def evaluate_results(self, pod_dashboard=''):
        """
        Scans all log files and grabs some information.
        In this class basically it scans for errors.
        """
        if self.include_benchmarking:
            self.transform_all_logs_benchmarking()
            # only sensible for logger classes:
            self._collect_dfs(filename_result="bexhoma-benchmarker.all.df.parquet",
                              filename_source_start="bexhoma-benchmarker", filename_source_end=".log.df.parquet")
        if self.include_loading:
            self.transform_all_logs_loading()
            # only sensible for logger classes:
            self._collect_dfs(filename_result="bexhoma-loading.all.df.parquet",
                              filename_source_start="bexhoma-loading", filename_source_end=".log.df.parquet")
    def get_df_benchmarking(self):
        """
        Returns the DataFrame containing all benchmarking-phase results.

        :return: Empty DataFrame; overridden by subclasses.
        :rtype: pandas.DataFrame
        """
        return pd.DataFrame()

    def get_df_loading(self):
        """
        Returns the DataFrame containing all loading-phase results.

        :return: Empty DataFrame; overridden by subclasses.
        :rtype: pandas.DataFrame
        """
        return pd.DataFrame()
    def reconstruct_workflow(self, df: pd.DataFrame) -> dict:
        """
        Reconstructs the actual experiment workflow from connection metadata.

        Resolves each ``(configuration, client, benchmark_run)`` to its benchmarker
        type via :meth:`get_benchmark_name_at` (falling back to ``benchmark_sequence``
        from ``queries.config`` when the persisted experiment dict is unavailable),
        then groups the DataFrame by ``(configuration, experiment_run, client,
        benchmark_run)`` to produce a structure that mirrors the planned workflow
        format::

            {
                'MySQL-24-4-1024': [
                    [  # experiment run 1
                        [  # client round 1
                            {'type': 'dbmsbenchmarker', 'pods': 4},
                            {'type': 'second_benchmark', 'pods': 1},
                        ],
                        [  # client round 2
                            {'type': 'dbmsbenchmarker', 'pods': 8},
                            {'type': 'second_benchmark', 'pods': 1},
                        ],
                    ],
                ],
            }

        :param df: Connection metadata DataFrame returned by
                   :meth:`get_connections_of_experiment`, with at least the
                   columns ``configuration``, ``experiment_run``, ``client``,
                   ``benchmark_run``, and ``pods``.
        :type df: pandas.DataFrame
        :return: Workflow dict mapping configuration name to the nested structure.
        :rtype: dict
        """
        workload = self.get_workload()
        bm_sequence = {
            entry['index']: entry['type']
            for entry in workload.get('benchmark_sequence', [])
        }
        configs: dict = {}
        for _, row in df.iterrows():
            config_name = row['configuration']
            experiment_run = row['experiment_run']
            client = int(row['client'])
            benchmark_run = int(row['benchmark_run'])
            pods = int(row['pods'])
            if config_name not in configs:
                configs[config_name] = {}
            if experiment_run not in configs[config_name]:
                configs[config_name][experiment_run] = {}
            if client not in configs[config_name][experiment_run]:
                configs[config_name][experiment_run][client] = {}
            if benchmark_run not in configs[config_name][experiment_run][client]:
                resolved_name = self.get_benchmark_name_at(config_name, client, benchmark_run)
                if resolved_name is None:
                    resolved_name = bm_sequence.get(benchmark_run, str(benchmark_run))
                configs[config_name][experiment_run][client][benchmark_run] = {
                    'type': resolved_name,
                    'pods': pods,
                }
        workflow: dict = {}
        for config_name, run_dict in configs.items():
            workflow[config_name] = [
                [
                    [
                        run_dict[exp_run][client][bm_run]
                        for bm_run in sorted(run_dict[exp_run][client])
                    ]
                    for client in sorted(run_dict[exp_run])
                ]
                for exp_run in sorted(run_dict)
            ]
        return workflow
    def test_results_column(self, df, test_column: str) -> bool:
        """
        Check whether a column in a DataFrame contains any zero or NaN values.

        :param df: DataFrame to check.
        :type df: pandas.DataFrame
        :param test_column: Column name to inspect.
        :type test_column: str
        :return: ``True`` if the column is fully populated with non-zero values,
                 ``False`` otherwise.
        :rtype: bool
        """
        if df is not None and not df.empty:
            contains_zero_or_nan = df[test_column].isin([0]) | df[test_column].isna()
            return not contains_zero_or_nan.any()
        return False
    def get_workload(self):
        """
        Returns the workload configuration of an experiment.

        Reads the ``queries.config`` file from the experiment result folder and
        returns its contents as a Python dictionary.

        :return: Workload properties dictionary.
        :rtype: dict
        """
        return read_config_file(self.path + "/queries.config")
    def get_threads(self, loading_parameters):
        """
        Returns the number of client threads a benchmarking
        tool ran with, read from its own loading-parameter env var.

        The base implementation knows no tool-specific env var and always
        returns ``0``; subclasses for tools that report a thread count
        override this.

        :param loading_parameters: The connection's ``loading_parameters`` dict.
        :type loading_parameters: dict
        :return: Terminal/VU count, or ``0`` when the tool does not report one.
        :rtype: int
        """
        return 0

    def add_connection_to_result(self, c, connection_id, result):
        """
        Appends a flattened connection entry to ``result`` keyed by ``connection_id``.

        Extracts scalar fields from the connection config dict ``c`` — including
        host-system, loading-parameter, benchmarking-parameter, SUT-parameter, and
        ``args`` sections — and stores them with prefixed keys
        (``host_*``, ``loading_parameters_*``, ``benchmarking_parameters_*``,
        ``sut_parameters_*``, ``arg_*``).  Non-scalar values (lists and dicts) are
        skipped.  DDL parameters given by ``-xddl`` become ``ddl_*``; defaults
        are not included.  ``data_source`` is where the queries read their data
        from, only present when the experiment chose it (``-xsrc``).

        ``time_load`` is ``time_preload + time_generate + time_ingest + time_postload``.

        :param c: Single connection entry from ``connections.config``.
        :type c: dict
        :param connection_id: Key to use when inserting into ``result``.
        :type connection_id: str
        :param result: Accumulator dict that maps connection IDs to metadata rows.
        :type result: dict
        """
        # Waiting for pods is not loading: the load time is the sum of its parts (#1160),
        # also for results whose time_loading was recorded with the gaps between them.
        # Without any part, only the recorded value is left.
        parts = [float(c[key]) for key in ('time_schema', 'time_generated', 'time_ingested', 'time_index')]
        num_loading_pods = 0
        if 'loading_timespans' in c['hostsystem'] and 'sensor' in c['hostsystem']['loading_timespans']:
            num_loading_pods = len(c['hostsystem']['loading_timespans']['sensor'])
        # absent entirely for benchmark types with no loading phase at all (e.g.
        # Hardware) — run_pod() only sets connection_parameter['loading_parameters']
        # when cfg.loading_parameters is non-empty
        loading_parameters = c['parameter']['connection_parameter'].get('loading_parameters', {})
        result[connection_id] = {
            'code': c['parameter']['code'],
            'connection': c['name'],
            'configuration': c['configuration'] if 'configuration' in c else '',
            'phase': c['phase'],
            'job': c['job'],
            'experiment_run': c['parameter']['numExperiment'],
            'benchmark_run': int(c['parameter'].get('numBenchmark', 0) or 0),
            'client': int(c['parameter']['client']),
            'dockerimage': c['parameter']['dockerimage'],
            'time_load': sum(parts) or float(c['time_loading']),
            'time_preload': float(c['time_schema']),
            'time_generate': float(c['time_generated']),
            'time_ingest': float(c['time_ingested']),
            'time_postload': float(c['time_index']),
            'time_reset': float(c.get('time_reset', 0) or 0),
            # None: no reset ran; '': it ran without errors; else the failed scripts
            'reset_failed': c.get('reset_failed'),
            'threads': self.get_threads(loading_parameters),
            'pods': c['parameter']['parallelism'],
            'loading_pods': num_loading_pods,
            'tenant_id': c['parameter']['TENANT'] if 'TENANT' in c['parameter'] else '',
            'num_worker': int(c['parameter']['num_worker']),
            'type_tenants': c['parameter']['TENANT_BY'] if 'TENANT_BY' in c['parameter'] else 'None',
            'num_tenants': int(c['parameter']['TENANT_NUM']) if 'TENANT_NUM' in c['parameter'] else 0,
            'vol_tenants': c['parameter']['TENANT_VOL'] if 'TENANT_VOL' in c['parameter'] else 'False',
            'datadisk': c['hostsystem']['datadisk'],
        }
        for key, hostdata in c['hostsystem'].items():
            if not isinstance(hostdata, list) and not isinstance(hostdata, dict):
                result[connection_id][f'host_{key}'] = hostdata
        if 'loading_parameters' in c['parameter']['connection_parameter']:
            for key, hostdata in c['parameter']['connection_parameter']['loading_parameters'].items():
                if not isinstance(hostdata, list) and not isinstance(hostdata, dict):
                    result[connection_id][f'loading_parameters_{key}'] = hostdata
        if 'benchmarking_parameters' in c['parameter']['connection_parameter']:
            for key, hostdata in c['parameter']['connection_parameter']['benchmarking_parameters'].items():
                if not isinstance(hostdata, list) and not isinstance(hostdata, dict):
                    result[connection_id][f'benchmarking_parameters_{key}'] = hostdata
        if 'sut_parameters' in c['parameter']['connection_parameter']:
            for key, hostdata in c['parameter']['connection_parameter']['sut_parameters'].items():
                if not isinstance(hostdata, list) and not isinstance(hostdata, dict):
                    result[connection_id][f'sut_parameters_{key}'] = hostdata
        result[connection_id].update(_chosen_data_layout(c['parameter']))
        if 'storage' in c:
            for key, storagedata in c['storage'].items():
                if not isinstance(storagedata, list) and not isinstance(storagedata, dict):
                    result[connection_id][f'sut_storage_{key}'] = storagedata
        # absent in results written before it was recorded: unknown, not False
        if 'storage_reused' in c:
            result[connection_id]['storage_reused'] = bool(c['storage_reused'])
        if 'loading_inherited' in c:
            result[connection_id]['loading_inherited'] = bool(c['loading_inherited'])
        # present only when cluster.config has metrics with storage placeholders
        if 'storage_monitoring' in c:
            for key, value in c['storage_monitoring'].items():
                if not isinstance(value, (list, dict)):
                    result[connection_id][f'storage_monitoring_{key}'] = value
        if 'args' in c['hostsystem']:
            for arg in c['hostsystem']['args']:
                if "=" in arg:
                    arg_key, arg_value = arg.split("=", 1)
                    result[connection_id][f'arg_{arg_key}'] = arg_value
        pairs = c['hostsystem'].get('benchmarking_timespans', {}).get('benchmarker', [])
        if pairs:
            begin_ts = min(p[0] for p in pairs)
            end_ts = max(p[1] for p in pairs)
            result[connection_id]['benchmark_begin'] = datetime.fromtimestamp(begin_ts).strftime('%Y-%m-%d %H:%M:%S')
            result[connection_id]['benchmark_end'] = datetime.fromtimestamp(end_ts).strftime('%Y-%m-%d %H:%M:%S')
            result[connection_id]['benchmark_duration'] = end_ts - begin_ts
    def get_connections_of_experiment(self):
        """
        Returns connection metadata for a single experiment.

        Reads ``connections.config`` and builds a row per pod/client with the
        following key columns: ``phase`` (code-prefixed phase identifier,
        ``<code>-<configuration>-<experiment_run>-<client>``), ``job``
        (code-prefixed job identifier,
        ``<code>-<configuration>-<experiment_run>-<client>-<benchmark_run>``),
        ``code``, ``connection``, ``configuration``, ``experiment_run``, ``client``,
        ``type_tenants``, ``num_tenants``, ``vol_tenants``, plus flattened
        host-system, loading-parameter, benchmarking-parameter, and SUT-parameter
        fields.

        When a connection entry carries ``orig_name``, the entry represents an
        individual pod; otherwise a synthetic row is generated for each parallel
        client.

        :return: DataFrame of connection metadata, one row per pod/client.
        :rtype: pandas.DataFrame
        """
        connections = read_literal_file(self.path + "/connections.config")
        # Collect names already covered (both current name and orig_name for per-pod entries)
        covered_names = set()
        for conn in connections:
            covered_names.add(conn['name'])
            if 'orig_name' in conn:
                covered_names.add(conn['orig_name'])
        # Supplement with individual {connection}.config files for connections absent from the
        # combined file (e.g. a co-running benchmark after dbmsbenchmarker expands connections.config).
        for entry in sorted(os.listdir(self.path)):
            if not entry.endswith('.config') or entry in ('connections.config', 'queries.config'):
                continue
            conn_name = entry[:-len('.config')]
            if conn_name in covered_names:
                continue
            try:
                indiv_conns = read_config_file(self.path + "/" + entry)
                for indiv_conn in indiv_conns:
                    if indiv_conn.get('name') == conn_name:
                        connections.append(indiv_conn)
                        covered_names.add(conn_name)
                        break
            except (OSError, ValueError, SyntaxError, TypeError, AttributeError) as error:
                # the connection is missing in all tables: say so in the summary
                console.warning(f"WARN: connection {conn_name} is left out, {entry} could not be read: {error}")
                self.workflow_errors[self.path + "/" + entry] = {'connection could not be read': [str(error)]}
        connections_sorted = sorted(connections, key=lambda conn: conn['name'])
        result: dict = dict()
        for conn in connections_sorted:
            code = conn['parameter']['code']
            benchmark_run_num = str(int(conn['parameter'].get('numBenchmark', 0) or 0))
            if 'orig_name' in conn:
                # entry represents an individual pod — use the pod name as connection id
                name = conn['name']
                job_id = conn['orig_name']
                if benchmark_run_num and job_id.endswith('-' + benchmark_run_num):
                    phase_id = job_id[:-len('-' + benchmark_run_num)]
                else:
                    phase_id = job_id
                conn['phase'] = phase_id
                conn['job'] = job_id
                connection_id = f"{code}-{name}"
                self.add_connection_to_result(conn, connection_id, result)
            else:
                # no per-pod entries — synthesise one row per parallel client
                num_clients = int(conn['parameter']['parallelism'])
                job_id = conn['name']
                if benchmark_run_num and job_id.endswith('-' + benchmark_run_num):
                    phase_id = job_id[:-len('-' + benchmark_run_num)]
                else:
                    phase_id = job_id
                for client_idx in range(1, num_clients + 1):
                    conn['name'] = f"{code}-{job_id}-{client_idx}"
                    conn['phase'] = phase_id
                    conn['job'] = job_id
                    connection_id = f"{code}-{job_id}-{client_idx}"
                    self.add_connection_to_result(conn, connection_id, result)
                    # add_connection_to_result copies the mutated conn['name'] which
                    # carries the code prefix.  Use the pod-level name without the
                    # code prefix so callers see "postgresql-1-1-1-2-1" not
                    # "1781731967-postgresql-1-1-1-2-1".
                    result[connection_id]['connection'] = f"{job_id}-{client_idx}"
        return pd.DataFrame(result).T
    def get_loading_per_connection(self):
        """
        Returns loading metrics for each individual connection (pod/client), enriched
        with the scale factor and a ``'Throughput [SF/h]'`` derived column.

        The scale factor is read per connection from that connection's own
        ``loading_parameters_SF`` (set via ``set_default_loading_parameters(SF=...)``
        when its loader job was submitted), falling back to the experiment-wide
        ``queries.config`` ``defaultParameters.SF`` only for connections that carry
        no ``loading_parameters_SF`` of their own (e.g. benchmark types with no
        loading phase). This keeps ``Throughput [SF/h]`` correct even in a mixed
        experiment where two co-running benchmarks (both
        registered via ``add_benchmark()``) use different scale factors -- the
        single experiment-wide default can only ever reflect one of them.

        :return: DataFrame with one row per connection.
        :rtype: pandas.DataFrame
        """
        workload_properties = self.get_workload()
        default_sf = float(workload_properties['defaultParameters']['SF'])
        df = self.get_connections_of_experiment()
        if 'loading_parameters_SF' in df.columns:
            df['SF'] = pd.to_numeric(df['loading_parameters_SF'], errors='coerce').fillna(default_sf)
        else:
            df['SF'] = default_sf
        # a run that skipped loading (-sl) has no load time: no throughput, not a division by zero
        df_load = pd.to_numeric(df['time_load'], errors='coerce').astype(float)
        df_load = df_load.where(df_load > 0)
        df_tpx = (df['SF'] * 3600.0)/df_load.sort_index()
        df['Throughput [SF/h]'] = df_tpx
        selected_cols = [
            'code', 'SF', 'configuration', 'connection', 'phase',
            'experiment_run', 'client', 'time_load', 'time_preload',
            'time_generate', 'time_ingest', 'time_postload', 'pods', 'loading_pods', 'threads',
            'tenant_id', 'type_tenants', 'num_tenants', 'vol_tenants', 'Throughput [SF/h]',
        ]
        # True: this repetition did not load, its times are copied from the
        # volume. Absent in results written before it was recorded.
        if 'loading_inherited' in df.columns:
            selected_cols.append('loading_inherited')
        return df[selected_cols].copy()
    def get_loading_per_run(self):
        """
        Returns loading metrics aggregated per ``(code, configuration, experiment_run)``.

        Takes the per-connection DataFrame from :meth:`get_loading_per_connection` and
        reduces it to one row per experiment run by taking the max across connections,
        then recomputes ``'Throughput [SF/h]'`` from the aggregated load time.

        :return: DataFrame with one row per experiment run.
        :rtype: pandas.DataFrame
        """
        df = self.get_loading_per_connection()
        df = df.groupby(['code', 'configuration', 'experiment_run']).max()
        df = df.reset_index()
        df.index = df['configuration'].astype(str) + "-" + df['experiment_run'].astype(str)
        df_load = pd.to_numeric(df['time_load'], errors='coerce').astype(float)
        df_load = df_load.where(df_load > 0)
        df_tpx = (df['SF'] * 3600.0) / df_load.sort_index()
        df['Throughput [SF/h]'] = df_tpx
        df.drop('connection', axis=1, inplace=True, errors='ignore')
        df.drop('phase', axis=1, inplace=True, errors='ignore')
        df.drop('client', axis=1, inplace=True, errors='ignore')
        df.drop('pods', axis=1, inplace=True, errors='ignore')
        return df
    def _tenant_ingest_times(self, configuration: str, experiment_run: str) -> dict:
        """
        Ingest time per tenant of one repetition, from the logs of its loader pods.

        Reads ``BEXHOMA_TENANT_ID``, ``BEXHOMA_START`` and ``BEXHOMA_END`` of the
        logs ``bexhoma-loading-<configuration>-<code>-<experiment_run>-*.sensor.log``.
        The loader scripts take start and end after they have waited for the other
        pods, unlike ``BEXHOMA_DURATION``, so waiting does not count (#1159).
        With several pods per tenant, it is the first start to the last end.

        :param configuration: Name of the SUT configuration.
        :type configuration: str
        :param experiment_run: Number of the repetition.
        :type experiment_run: str
        :return: Dict mapping tenant_id (int) to its ingest time in seconds (int);
            empty if the repetition has no such logs.
        :rtype: dict
        """
        # <job>-<5 characters> as in ExperimentBase.extract_job_timing()
        prefix = f"bexhoma-loading-{configuration}-{self.code}-{experiment_run}-".lower()
        pattern = re.compile(re.escape(prefix) + r"\d+(-\d+)?-[a-z0-9]{5}\.sensor\.log")
        spans: dict = {}
        for filename in sorted(os.listdir(self.path)):
            if not pattern.fullmatch(filename):
                continue
            with open(os.path.join(self.path, filename), encoding='utf-8', errors='replace') as f:
                content = f.read()
            found = [re.search(rf'BEXHOMA_{key}:(\d+)', content) for key in ('TENANT_ID', 'START', 'END')]
            if not all(found):
                continue
            tenant_id, start, end = (int(match.group(1)) for match in found if match)
            first, last = spans.get(tenant_id, (start, end))
            spans[tenant_id] = (min(first, start), max(last, end))
        return {tenant_id: last - first for tenant_id, (first, last) in sorted(spans.items())}

    def _tenant_ingest_times_of_connection(self, row: pd.Series) -> dict:
        """
        Ingest time per tenant for the load a connection ran on.

        A repetition that found a loaded volume (``loading_inherited``) has no
        loader logs. It takes the times of the closest earlier repetition with
        logs, which is the one that filled the volume.

        :param row: Row of :meth:`get_loading_per_connection`.
        :type row: pandas.Series
        :return: As :meth:`_tenant_ingest_times`; empty if the volume was filled
            by another experiment.
        :rtype: dict
        """
        run = int(row['experiment_run'])
        times = self._tenant_ingest_times(row['configuration'], str(run))
        # not recorded in old results: an earlier load may be the one of this repetition
        inherited = row.get('loading_inherited', True)
        while not times and inherited and run > 1:
            run -= 1
            times = self._tenant_ingest_times(row['configuration'], str(run))
        return times

    def _expand_loading_per_tenant(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        One row per tenant for the connections with schema or database tenancy.

        All tenants share the SUT, so a connection has one set of loading times.
        Each tenant gets its own ``time_ingest``; the other parts are shared, and
        ``time_load`` is the sum of the parts, as for container tenancy (#1160).
        Connections without loader logs per tenant stay one row.

        :param df: DataFrame of :meth:`get_loading_per_connection`.
        :type df: pandas.DataFrame
        :return: The expanded DataFrame.
        :rtype: pandas.DataFrame
        """
        expanded = []
        cache: dict = {}
        for _, row in df.iterrows():
            times: dict = {}
            if row['type_tenants'] in ('schema', 'database'):
                key = (row['configuration'], row['experiment_run'])
                if key not in cache:
                    cache[key] = self._tenant_ingest_times_of_connection(row)
                times = cache[key]
            if not times:
                expanded.append(row)
            for tenant_id, time_ingest in times.items():
                new_row = row.copy()
                new_row['tenant_id'] = str(tenant_id)
                new_row['time_ingest'] = float(time_ingest)
                new_row['time_load'] = sum(
                    float(new_row[part]) for part in ('time_preload', 'time_generate', 'time_ingest', 'time_postload'))
                expanded.append(new_row)
        return pd.DataFrame(expanded)

    def get_loading_per_run_multitenant(self):
        """
        Returns loading metrics aggregated per
        ``(code, configuration, experiment_run, type_tenants, vol_tenants, num_tenants, tenant_id)``
        for multi-tenant experiments.

        For container tenancy the ``tenant_id`` key distinguishes individual tenant
        loading times.

        For schema/database tenancy, the single shared connection row is expanded
        into one row per tenant with the tenant's own ``time_ingest``, read from
        the logs of its loader pods (:meth:`_expand_loading_per_tenant`).  If the
        sensor logs are absent the result collapses to one row with
        ``tenant_id = ''``.

        ``time_load`` is the sum of the parts for every tenancy type, and
        ``'Throughput [SF/h]'`` follows from it.

        :return: DataFrame with one row per tenant per experiment run.
        :rtype: pandas.DataFrame
        """
        df = self.get_loading_per_connection()
        if (df['type_tenants'].isin(['schema', 'database'])).any():
            df = self._expand_loading_per_tenant(df)
        df = df.groupby(["code", "configuration", "experiment_run", "type_tenants", 'vol_tenants',
                         "num_tenants", "tenant_id"]).max()
        df = df.reset_index()
        df.index = (df['code'].astype(str) + "-" +
                    df['configuration'].astype(str) + "-" +
                    df['experiment_run'].astype(str) + "-" +
                    df['tenant_id'].astype(str))
        df_load = pd.to_numeric(df['time_load'], errors='coerce').astype(float)
        df_load = df_load.where(df_load > 0)
        df_tpx = (df['SF'] * 3600.0)/df_load.sort_index()
        df['Throughput [SF/h]'] = df_tpx
        df.drop('connection', axis=1, inplace=True, errors='ignore')
        df.drop('phase', axis=1, inplace=True, errors='ignore')
        df.drop('client', axis=1, inplace=True, errors='ignore')
        df.drop('pods', axis=1, inplace=True, errors='ignore')
        return df
    def get_summary_loading_per_run_multitenant(self):
        """
        Returns loading metrics per tenant per experiment run, with housekeeping columns removed.

        Wraps :meth:`get_loading_per_run_multitenant` and drops ``code`` and
        ``configuration`` so the result is ready to display in :meth:`show_summary`.

        :return: DataFrame with one row per ``(tenant_id, experiment_run)`` combination.
        :rtype: pandas.DataFrame
        """
        df = self.get_loading_per_run_multitenant()
        df.drop('code', axis=1, inplace=True, errors='ignore')
        df.drop('configuration', axis=1, inplace=True, errors='ignore')
        return df
