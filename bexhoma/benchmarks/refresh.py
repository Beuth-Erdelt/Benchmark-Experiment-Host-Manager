"""
Benchmark class for co-running stream benchmarkers (the refresh stream of a benchmark).

Provides :class:`RefreshStreamBenchmark`, a lightweight :class:`Benchmark`
subclass for secondary benchmarker jobs that run in parallel with a primary
benchmark inside the same client round.  These jobs produce no query metrics;
their contribution is recorded as wall-clock timing only.

Authors: Patrick K. Erdelt
Copyright (C) 2020 Patrick K. Erdelt
SPDX-License-Identifier: AGPL-3.0-or-later
See LICENSE for details.
"""
from bexhoma import evaluators
from bexhoma.export.summary import BenchmarkPart
from .base import Benchmark, Section, render_stdout

__all__ = ["RefreshStreamBenchmark"]


class RefreshStreamBenchmark(Benchmark):
    """
    Benchmark class for a co-running refresh / maintenance stream.

    Registered alongside the primary benchmark via
    :meth:`~bexhoma.experiments.mixed.mixed.add_benchmark`.  The job runs
    as ``benchmark_run = self.benchmark_index`` (typically 2) in parallel
    with the query stream.

    No query metrics are collected.  :meth:`show_summary_section` prints
    the wall-clock timing (begin, end, duration) for each client round,
    reading from the timing stored in each connection's ``.config`` file
    by :meth:`~bexhoma.experiments.base.base.end_benchmarking`.

    The k8s job template must name the main container ``dbmsbenchmarker``
    so that the log file ends with ``.dbmsbenchmarker.log`` and the standard
    timing infrastructure picks it up automatically.

    :param name: Short identifier; must match the ``"benchmarker"`` field in
        the experiment dict entry (``'<benchmark>_refresh'``).
    :param SF: Scaling factor (forwarded for context; not used by this class).
    """

    def __init__(self, name: str, SF: str = '1') -> None:
        """
        :param name: Name that matches the ``"benchmarker"`` key in the experiment dict.
        :param SF: Scaling factor.
        """
        super().__init__(name=name, SF=SF)

    def create_evaluator(self, code: str, path: str, benchmark_run: int):
        """
        Return a base evaluator for reading connection metadata.

        The base evaluator is sufficient because the refresh stream stores
        only timing data (no separate DataFrame/cube files).

        :param code: Experiment identifier.
        :param path: Root result path.
        :param benchmark_run: 1-based benchmark position.
        :return: :class:`evaluators.EvaluatorBase` instance.
        """
        return evaluators.EvaluatorBase(
            code=code,
            path=path,
            include_loading=False,
            include_benchmarking=True,
            benchmark_run=benchmark_run,
            name=self.name,
        )

    def configure_workload(self, experiment, parameter: dict) -> None:
        """
        No-op: the refresh stream has no workload metadata of its own.

        :param experiment: The owning experiment object.
        :param parameter: Dict of CLI arguments as produced by argparse.
        """

    def show_summary(self, experiment, write_report: bool = False, exports=()) -> None:
        """
        Print the refresh-stream section when it is the primary benchmark.

        Delegates to :meth:`show_summary_section` so the same output is
        produced whether this is the primary benchmark or one of the others
        in another benchmark's summary. Not part of the normal
        dispatch (the primary benchmark's :meth:`~bexhoma.benchmarks.base.Benchmark.build_summary`
        already calls :meth:`show_summary_section` for every other
        benchmark) — kept for the case where this
        benchmark is registered as the sole/primary one in a plain ``mixed``
        experiment.

        :param experiment: The owning experiment object.
        :param write_report: Accepted for signature parity with
            :meth:`~bexhoma.benchmarks.base.Benchmark.show_summary`; this
            standalone path has no report-writing counterpart, so it is ignored.
        :param exports: Ignored as ``write_report``.
        """
        section = self.show_summary_section(experiment)
        if section is not None:
            render_stdout([section])

    def _own_rows(self, df_conn):
        """
        The rows of ``df_conn`` that belong to this refresh stream.

        :param df_conn: Output of ``evaluator.get_connections_of_experiment()``.
        :return: Its rows, empty when the experiment ran no refresh stream.
        :rtype: pandas.DataFrame
        """
        if df_conn.empty or 'benchmark_run' not in df_conn.columns:
            return df_conn.iloc[0:0]
        return df_conn[df_conn.apply(
            lambda row: self.evaluator.is_own_benchmark(
                row['configuration'], int(row['client']), int(row['benchmark_run'])),
            axis=1,
        )]

    def record_part_tests(self, experiment, part: BenchmarkPart) -> None:
        """
        Record whether every job of the refresh stream has a duration.

        The duration comes from the timing of the job's pods
        (``benchmarking_timespans``); a job without one ran no refresh that can
        be shown. Records nothing when the experiment ran no refresh stream (a
        summary afterwards adds this benchmark to every experiment that could
        have one).

        :param experiment: The owning experiment object.
        :param part: This benchmark's part, with the connections of the experiment.
        """
        df_run = self._own_rows(part.df_connections)
        if df_run.empty:
            return
        if 'benchmark_duration' in df_run.columns:
            missing = sorted(set(df_run[df_run['benchmark_duration'].isna()]['job']))
        else:
            missing = sorted(set(df_run['job']))
        experiment._record_test(
            not missing,
            "Every job has a duration" if not missing else
            "Jobs without a duration: " + ", ".join(missing))

    def show_summary_section(self, experiment) -> Section | None:
        """
        Build a timing table for this refresh stream's client rounds.

        Reads :meth:`~bexhoma.evaluators.base.base.get_connections_of_experiment`
        from the base evaluator, filters to rows that
        :meth:`~bexhoma.evaluators.base.EvaluatorBase.is_own_benchmark` identifies
        as belonging to this benchmark, and shows ``phase``, ``job``,
        ``experiment_run``, ``client``, ``benchmark_run``, ``pod_count``
        (from the ``pods`` column), ``benchmark_begin``, ``benchmark_end``,
        and ``benchmark_duration``.

        Timing is available only when the k8s job template names the main
        container ``dbmsbenchmarker``, so that
        :meth:`~bexhoma.experiments.base.base.end_benchmarking` writes the
        ``benchmarking_timespans`` field to the connection's ``.config`` file.

        Also includes the ``#### Reset`` subsection (via
        :meth:`~bexhoma.benchmarks.base.Benchmark._build_reset_section`) for this
        stream's own connections, since this class overrides :meth:`show_summary`
        instead of just the shared hooks and would otherwise skip it.

        Returns ``None`` when no timing data is available.

        :param experiment: The owning experiment object.
        :return: The refresh stream's own section, or ``None`` when no timing
                 data is available.
        :rtype: Section | None
        """
        df_conn = self.evaluator.get_connections_of_experiment()
        if 'benchmark_run' not in df_conn.columns or 'benchmark_duration' not in df_conn.columns:
            return None
        display_cols = [
            col for col in (
                'connection', 'phase', 'job',
                'experiment_run', 'client', 'benchmark_run', 'pods',
                'benchmark_begin', 'benchmark_end', 'benchmark_duration',
            )
            if col in df_conn.columns
        ]
        df_run = self._own_rows(df_conn)
        df_section = df_run[df_run['benchmark_duration'].notna()][display_cols]
        if df_section.empty:
            return None
        if 'connection' in df_section.columns:
            df_section = df_section.set_index('connection')
        df_section = df_section.rename(columns={'pods': 'pod_count'})
        children = []
        reset_section = self._build_reset_section(df_run)
        if reset_section is not None:
            children.append(reset_section)
        return Section(
            heading=self.name, level=3, blank_after_heading=True,
            dataframe=df_section, floatfmt=None, link_connections=True,
            children=children,
        )
