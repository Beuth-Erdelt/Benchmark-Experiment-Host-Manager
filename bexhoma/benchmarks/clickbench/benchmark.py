"""
Benchmark class for ClickBench experiments.

ClickBench (see experiments/clickbench/README.md) runs 43 queries on one
table ``hits`` (anonymized web analytics data, 99,997,497 rows). Only the data is
taken from the source as a download; the queries are in
``experiments/clickbench/`` and run through DBMSBenchmarker.

Upstream runs every query three times in one client stream. Its metrics are the
first run per query and the "hot run", the smaller of the second and third run
(null if one of them failed). :meth:`ClickBench.runs_table` computes both from
the per-run times of DBMSBenchmarker.

Authors: Patrick K. Erdelt
Copyright (C) 2026 Patrick K. Erdelt
SPDX-License-Identifier: AGPL-3.0-or-later
See LICENSE for details.
"""
from types import SimpleNamespace

import numpy as np
import pandas as pd

from bexhoma.benchmarks.base import Section
from bexhoma.system_descriptors import DATA_SOURCES, notes
from bexhoma.benchmarks.dbmsbenchmarker.benchmark import DBMSBenchmarkerBenchmark

__all__ = ["ClickBench", "QUERY_VARIANTS", "DATASET_ROWS", "NUM_QUERIES", "NUM_RUNS",
           "resolve_queryfile", "resolve_indexing_key", "resolve_data_sources", "storage_label",
           "first_and_hot_runs", "runs_totals"]

#: ``-xqv``: the constants of upstream ClickBench, or random parameters (not available yet).
QUERY_VARIANTS = ('fixed',)

#: Rows of ``hits``.
DATASET_ROWS = 99997497

#: Number of queries of ClickBench.
NUM_QUERIES = 43

#: Runs per query as upstream: run 1, then two runs for the hot run.
NUM_RUNS = 3

#: Post-load selection -> ``volumes.clickbench.initscripts`` key; every list ends with
#: ``checkschema-clickbench.sql``.
_INDEXING_KEYS: dict[tuple[bool, bool], str] = {
    (False, False): "Checks",
    (True, False): "Index",
    (False, True): "Statistics",
    (True, True): "Index_and_Statistics",
}


def resolve_indexing_key(indexes: bool, statistics: bool) -> str:
    """Map a post-load selection to its ``initscripts`` key.

    :param indexes: Create indexes after loading.
    :param statistics: Collect statistics after loading.
    :return: The matching ``initscripts`` key.
    :rtype: str
    """
    return _INDEXING_KEYS[(bool(indexes), bool(statistics))]


def resolve_queryfile(query_variant: str) -> str:
    """Query file of a query variant.

    :param query_variant: One of :data:`QUERY_VARIANTS`.
    :return: File name in ``experiments/clickbench``.
    :rtype: str
    """
    if query_variant == 'random':
        return 'queries-clickbench-random.config'
    return 'queries-clickbench.config'


def resolve_data_sources(value: str) -> list[str]:
    """The data sources of ``-xsrc``, each once, in the order given.

    :param value: Comma-separated sources, see :data:`~bexhoma.system_descriptors.DATA_SOURCES`.
    :rtype: list[str]
    :raises ValueError: For an unknown source, or none at all.
    """
    sources = list(dict.fromkeys(source.strip() for source in value.split(',') if source.strip()))
    unknown = [source for source in sources if source not in DATA_SOURCES]
    if unknown or not sources:
        raise ValueError(f"{', '.join(map(repr, unknown)) or 'no source given'} (allowed: {', '.join(DATA_SOURCES)})")
    return sources


def storage_label(rows: int, source: str = 'table') -> str:
    """Label of the database volume: a subset (``-xrows``) and a data source (``-xsrc``) get one of their own.

    :param rows: Rows to load, 0 = all.
    :param source: The data source.
    :return: e.g. ``clickbench-all``, ``clickbench-1000000`` or ``clickbench-parquet-s3-1000000``.
    :rtype: str
    """
    prefix = 'clickbench-' if source == 'table' else f'clickbench-{source}-'
    return prefix + (str(int(rows)) if int(rows) > 0 else 'all')


def first_and_hot_runs(times_ms: pd.DataFrame) -> tuple[pd.Series, pd.Series]:
    """Upstream's run metrics of one query, from its per-run execution times.

    :param times_ms: One row per connection, one column per run, in ms; a failed run is
        missing, 0 or negative.
    :return: Run 1 and hot run (smaller of runs 2 and 3, missing unless both succeeded) per
        connection, in seconds.
    :rtype: tuple[pandas.Series, pandas.Series]
    """
    times = times_ms.astype(float).where(times_ms.astype(float) > 0) / 1000.0
    first = times.iloc[:, 0] if times.shape[1] > 0 else pd.Series(np.nan, index=times.index)
    if times.shape[1] >= 3:
        hot = times.iloc[:, 1:3].min(axis=1, skipna=False)
    else:
        hot = pd.Series(np.nan, index=times.index)
    return first, hot


def runs_totals(first: pd.DataFrame, hot: pd.DataFrame | None) -> pd.DataFrame:
    """Totals per connection over the queries.

    :param first: Run 1 in seconds, queries x connections.
    :param hot: Hot run in seconds, queries x connections, or ``None`` if the queries ran
        fewer than three times (``-xqr``): then there are no hot-run columns.
    :return: One row per connection: queries with a value, sum and geometric mean of run 1
        and of the hot run.
    :rtype: pandas.DataFrame
    """
    def gmean(series: pd.Series) -> float:
        values = series.dropna()
        values = values[values > 0]
        return float(np.exp(np.log(values).mean())) if len(values) else np.nan
    rows = {}
    for connection in first.columns:
        rows[connection] = {
            'queries run 1': int(first[connection].notna().sum()),
            'run 1 sum [s]': first[connection].sum(min_count=1),
            'run 1 geo [s]': gmean(first[connection]),
        }
        if hot is not None:
            rows[connection].update({
                'queries hot': int(hot[connection].notna().sum()),
                'hot sum [s]': hot[connection].sum(min_count=1),
                'hot geo [s]': gmean(hot[connection]),
            })
    df = pd.DataFrame.from_dict(rows, orient='index')
    df = df.astype({column: int for column in ('queries run 1', 'queries hot') if column in df.columns})
    df.index.name = 'connection'
    return df


class ClickBench(DBMSBenchmarkerBenchmark):
    """
    Benchmark class for ClickBench experiments using the DBMSBenchmarker tool.

    :param SF: Kept for the common interface; ClickBench has one data set.
    """

    def __init__(self, SF: str = '1') -> None:
        """
        :param SF: Scaling factor (unused, always ``1``).
        """
        super().__init__(name='clickbench', SF=SF)

    def configure_workload(self, experiment, parameter: dict) -> None:
        """
        Parse CLI args and set ClickBench workload metadata on the experiment.

        :param experiment: The owning experiment object.
        :param parameter: Dict of CLI arguments as produced by argparse.
        """
        args = SimpleNamespace(**parameter)
        experiment.args = args
        experiment.args_dict = parameter
        mode = str(parameter['mode'])
        if mode == 'load' or mode == 'start':
            experiment.benchmarking_active = False
        if mode == 'start':
            experiment.loading_deactivated = True
        rows = int(args.rows)
        query_variant = args.query_variant
        timeout = int(args.timeout)
        experiment.storage_label = storage_label(rows)
        data = f'{rows:,} rows of hits' if rows > 0 else 'hits (all rows)'
        parameters = {'SF': str(self.SF)}
        if mode == 'run':
            experiment.set_queryfile(resolve_queryfile(query_variant))
            experiment.set_workload(
                name=f'ClickBench Queries ({data})',
                info='This experiment compares run time and resource consumption of the ClickBench queries in different DBMS.',
                type='clickbench',
                defaultParameters=parameters,
            )
        elif mode == 'load':
            experiment.set_workload(
                name=f'ClickBench Data Loading ({data})',
                info='This imports the ClickBench data set.',
                intro='Load data and do not run a benchmark.',
                type='clickbench',
                defaultParameters=parameters,
            )
        elif mode == 'start':
            experiment.set_workload(
                name='ClickBench Start DBMS',
                info='This just starts a SUT.',
                intro='Start DBMS and do not load data.',
                type='clickbench',
                defaultParameters=parameters,
            )
        else:
            experiment.set_queryfile('queries-clickbench-empty.config')
            experiment.set_workload(
                name=f'ClickBench Data Dummy ({data})',
                info='This experiment is for testing loading. It just runs a SELECT 1 query.',
                type='clickbench',
                defaultParameters=parameters,
            )
        experiment.loading_active = True
        experiment.use_distributed_datasource = True
        experiment.workload['info'] += "\nData is the hits table of ClickBench, downloaded by the generator (URL and SHA-256 in its log)."
        if rows > 0:
            experiment.workload['info'] += f"\nImport is limited to the first {rows:,} rows (-xrows)."
        sources = resolve_data_sources(getattr(args, 'data_sources', None) or 'table')
        if sources != ['table']:
            experiment.workload['info'] += f"\nQueries read their data from: {', '.join(sources)} (-xsrc)."
        batch = int(getattr(args, 'batch', 0) or 0)
        if batch > 0:
            experiment.workload['info'] += f"\nEach loading pod sends its rows in load commands of {batch:,} rows, each committed on its own (-xbatch)."
        if experiment.loading_is_active():
            if experiment.benchmarking_is_active():
                experiment.workload['info'] += "\nClickBench data is loaded and benchmark is executed."
            else:
                experiment.workload['info'] += "\nClickBench data is loaded."
        if experiment.benchmarking_is_active():
            if mode == 'run':
                experiment.workload['info'] += "\nQueries use the constants of upstream ClickBench (-xqv fixed)."
                if int(args.num_run) >= 3:
                    experiment.workload['info'] += (
                        f"\nEach query runs {int(args.num_run)} times in one stream (upstream: 3). "
                        "Run 1 is the first run of a query; the hot run is the smaller of runs 2 and 3. "
                        "No caches are dropped before run 1.")
                else:
                    experiment.workload['info'] += (
                        f"\nEach query runs {int(args.num_run)} time(s) in one stream (upstream: 3), "
                        "so only run 1 is reported, no hot run. No caches are dropped before run 1.")
            if experiment.active_queries is not None:
                query_list = ", ".join(f"Q{n}" for n in sorted(experiment.active_queries))
                experiment.workload['info'] += f"\nQuery selection is limited to {query_list}."
            experiment.workload['info'] += f"\nTimeout per query is {timeout}."
            if getattr(args, 'activate_reset', False):
                experiment.workload['info'] += " A reset script (e.g. CHECKPOINT/VACUUM) runs before each benchmarking round."
            experiment.workload['info'] += notes(experiment.cluster.dockers, 'clickbench', args)
            if args.datatransfer:
                experiment.workload['info'] += "\nData transfer volume per query is also measured."
            if args.verbose_explain:
                experiment.workload['info'] += "\nEXPLAIN statements are run and printed after each query."
            if args.store_explain:
                experiment.workload['info'] += "\nEXPLAIN statements are run and stored in the protocol after the first run of each query."
            experiment.workload['info'] += self._reconnect_wait_note(args)
        experiment.set_experiment(script='Schema')
        if experiment.loading_is_active():
            # always a post-load list: its last script reports row counts and sizes
            experiment.set_experiment(indexing=resolve_indexing_key(args.init_indexes, args.init_statistics))
            requested_steps = [name for flag, name in (
                (args.init_indexes, "indexes"),
                (args.init_statistics, "statistics recomputation"),
            ) if flag]
            if requested_steps:
                experiment.workload['info'] += "\nImport sets " + ", ".join(requested_steps) + " after loading."

    def runs_table(self) -> tuple[pd.DataFrame, pd.DataFrame | None] | None:
        """Run 1 and hot run of every active query and connection.

        :return: Run 1 and hot run in seconds, each queries x connections (query titles as
            index), or ``None`` without results. The hot run is ``None`` if no query ran three
            times (``-xqr`` below 3).
        :rtype: tuple[pandas.DataFrame, pandas.DataFrame | None] | None
        """
        evaluation = getattr(self.evaluator, 'evaluation', None)
        if evaluation is None:
            return None
        titles = self._query_titles()
        first_columns, hot_columns = {}, {}
        max_runs = 0
        for label, title in titles.items():
            try:
                times = evaluation.get_timer(int(str(label).lstrip('Q')), 'execution')
            except Exception:
                continue
            if times is None or times.empty:
                continue
            first, hot = first_and_hot_runs(times)
            first_columns[title] = first
            hot_columns[title] = hot
            max_runs = max(max_runs, times.shape[1])
        if not first_columns:
            return None
        df_first = pd.DataFrame(first_columns).T
        df_first.index.name = 'Queries'
        if max_runs < 3:
            return df_first, None
        df_hot = pd.DataFrame(hot_columns).T
        df_hot.index.name = 'Queries'
        return df_first, df_hot

    def _show_extra_sections(self, experiment, df_aggregated_reduced: pd.DataFrame) -> tuple[list[Section], dict, Section | None]:
        """
        As DBMSBenchmarker, with the ClickBench run metrics first.

        :param experiment: The owning experiment object.
        :param df_aggregated_reduced: The per-phase execution DataFrame.
        :return: See :meth:`DBMSBenchmarkerBenchmark._show_extra_sections`.
        :rtype: tuple[list[Section], dict, Section | None]
        """
        sections, context, explain = super()._show_extra_sections(experiment, df_aggregated_reduced)
        if not experiment.benchmarking_is_active():
            return sections, context, explain
        runs = self.runs_table()
        if runs is None:
            return sections, context, explain
        df_first, df_hot = runs
        if df_hot is None:
            # tabulate formats row-wise, so the query counts need a format of their own
            floatfmt: tuple[str, ...] = ("", "g", ".3f", ".3f")
            note = ("Run 1 = first run of each query; the queries ran fewer than three times (-xqr), so "
                    "there is no hot run. No caches are dropped before run 1. Sum and geometric mean "
                    "over the queries with a value; `queries` counts them.")
        else:
            floatfmt = ("", "g", ".3f", ".3f", "g", ".3f", ".3f")
            note = ("Run 1 = first run of each query, hot = smaller of runs 2 and 3 (missing unless both "
                    "succeeded), as upstream ClickBench. No caches are dropped before run 1. Sum and "
                    "geometric mean over the queries with a value; `queries` counts them.")
        totals = Section(
            heading="ClickBench Runs [s]", level=3, dataframe=runs_totals(df_first, df_hot),
            floatfmt=floatfmt, lines=["", note], link_connections=True)
        per_query = pd.DataFrame(index=df_first.index)
        for connection in df_first.columns:
            per_query[f"{connection} run 1"] = df_first[connection]
            if df_hot is not None:
                per_query[f"{connection} hot"] = df_hot[connection]
        per_query_section = Section(heading="ClickBench Runs per Query [s]", level=3, dataframe=per_query,
                                    floatfmt=".3f", skip_if_empty=True)
        return [totals, per_query_section] + sections, context, explain
