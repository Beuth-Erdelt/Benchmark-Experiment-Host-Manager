"""
Abstract Benchmark base class for bexhoma.

Provides :class:`Benchmark` (abstract), which builds the :class:`Summary`
of an experiment from :class:`Section` trees (:mod:`bexhoma.export.sections`,
re-exported here).

Authors: Patrick K. Erdelt
Copyright (C) 2020 Patrick K. Erdelt
SPDX-License-Identifier: AGPL-3.0-or-later
See LICENSE for details.
"""
from abc import ABC, abstractmethod
from typing import Any

import pandas as pd

from bexhoma.export.sections import (APPLICATION_METRICS_KEY, MONITORING_KEY_PREFIX, Section,
                                     render_stdout, text_section)
from bexhoma.collectors.base import get_phase_factors
from bexhoma.export.summary import BenchmarkPart, Summary

__all__ = ["APPLICATION_METRICS_KEY", "Benchmark", "MONITORING_KEY_PREFIX", "Section", "Summary", "render_stdout",
           "text_section"]


def _format_workflow_lines(workflow: dict) -> list[str]:
    """
    Format a workflow dict (actual or planned) into the bullet lines
    ``show_summary()`` used to print inline.

    :param workflow: Workflow dict as produced by
        :meth:`~bexhoma.evaluators.base.EvaluatorBase.reconstruct_workflow`
        or read from ``workload['workflow_planned']``.
    :return: One bullet line per ``(configuration, experiment_run, client)`` triple.
    :rtype: list[str]
    """
    lines = []
    for config, runs in workflow.items():
        for exp_i, run in enumerate(runs, 1):
            for client_j, client_round in enumerate(run, 1):
                jobs_str = ', '.join(
                    f"{job['type']} ({job['pods']} pods)"
                    for job in client_round
                )
                lines.append(f"* DBMS {config} - Experiment {exp_i} Client {client_j}: {jobs_str}")
    return lines


def build_workflow_section(workflow_actual: dict, workflow_planned: dict) -> Section:
    """
    Build the ``### Workflow`` section (Actual vs. Planned) shown for every
    benchmark type. Not a hook — this block was never overridable, so it is
    built directly by :meth:`Benchmark.show_summary` rather than dispatched
    through a subclassable method.

    :param workflow_actual: Reconstructed actual workflow dict.
    :param workflow_planned: Planned workflow dict from workload config.
    :return: The ``Workflow`` section, with an ``Actual``/``Planned`` child
        for each dict that is non-empty.
    :rtype: Section
    """
    children = []
    if workflow_actual:
        children.append(Section(heading="Actual", level=4, lines=_format_workflow_lines(workflow_actual)))
    if workflow_planned:
        children.append(Section(heading="Planned", level=4, lines=_format_workflow_lines(workflow_planned)))
    return Section(heading="Workflow", level=3, blank_after_heading=False, children=children)


def build_application_metrics_section(monitoring_applications: dict) -> Section | None:
    """
    Build the ``### Application Metrics`` section: one table per monitoring
    component with the curated application metrics of
    :meth:`~bexhoma.experiments.base.ExperimentBase.build_summary_header`.

    :param monitoring_applications: Component title to DataFrame, one row per connection.
    :return: The section, or ``None`` when there are no application metrics.
    :rtype: Section | None
    """
    if len(monitoring_applications) == 0:
        return None
    children = []
    for title, metrics in monitoring_applications.items():
        metrics.index.names = ["DBMS"]
        children.append(Section(heading=title, level=4, dataframe=metrics, link_connections=True))
    return Section(heading="Application Metrics", level=3, blank_after_heading=False, children=children,
                   key=APPLICATION_METRICS_KEY)


def _key_metrics_section_from_columns(df_aggregated_reduced: pd.DataFrame, columns: list[str]) -> "Section | None":
    """
    Build a ``Key Metrics`` section from whichever of ``columns`` are present
    in ``df_aggregated_reduced``.

    Shared helper for :meth:`Benchmark._build_key_metrics_section` overrides,
    so each benchmark-type subclass only needs to name its own tested
    column(s), not duplicate the section-building logic. Report-only: not
    added to the stdout ``document`` in :meth:`Benchmark.show_summary`, since
    ``index.md`` has no stdout equivalent.

    :param df_aggregated_reduced: The per-phase execution DataFrame.
    :param columns: Column names to surface, in the order they were tested by
        this benchmark's evaluator (``evaluator.record_tests()``).
    :return: The ``Key Metrics`` section, or ``None`` when none of
             ``columns`` are present (e.g. benchmarking was not active).
    :rtype: Section | None
    """
    present = [c for c in columns if c in df_aggregated_reduced.columns]
    if not present:
        return None
    return Section(heading="Key Metrics", level=3, dataframe=df_aggregated_reduced[present], link_connections=True)


class Benchmark(ABC):
    """
    Abstract base for all benchmark types.

    Governs result interpretation (evaluator selection, summary display,
    result validation).  Job submission is controlled by the experiment dict
    on each configuration object, not by this class.

    :param name: Short identifier of the benchmark.
    :param SF: Scaling factor (meaning varies per benchmark).
    """

    def __init__(self, name: str, SF: str = '1') -> None:
        """
        :param name: Short identifier matching the ``"benchmarker"`` field in experiment dict entries.
        :param SF: Scaling factor.
        """
        self.name: str = name
        self.SF: str = str(SF)
        self.benchmark_index: int = 0   # assigned by experiment.add_benchmark(); 1-based
        self.evaluator: Any = None      # set by experiment.add_benchmark()

    @abstractmethod
    def create_evaluator(self, code: str, path: str, benchmark_run: int):
        """
        Instantiate and return the evaluator for this benchmark.

        :param code: Experiment identifier (result sub-folder name).
        :param path: Root path containing experiment result folders.
        :param benchmark_run: 1-based position of this benchmark in the sequence.
        :return: Evaluator instance.
        """
        raise NotImplementedError

    @abstractmethod
    def configure_workload(self, experiment, parameter: dict) -> None:
        """
        Parse CLI arguments and update experiment workload metadata.

        Called from ``experiment.prepare_testbed()``.

        :param experiment: The owning experiment object.
        :param parameter: Dict of CLI arguments as produced by argparse.
        """
        raise NotImplementedError

    def _prepare_evaluator(self, experiment) -> None:
        """
        Prepare the evaluator before the summary is printed.

        Called at the start of :meth:`show_summary`. Default is a no-op; override
        to perform any evaluator setup that must happen before data is read.

        :param experiment: The owning experiment object.
        """

    def _show_loading_sections(self, experiment, is_multitenant: bool) -> tuple[Section | None, pd.DataFrame]:
        """
        Build the loading section and return the per-run loading DataFrame.

        Default builds ``### Loading / #### Per Run`` when loading is active.
        Override to add extra subsections (e.g. ``#### Per Connection``).

        :param experiment: The owning experiment object.
        :param is_multitenant: Whether the experiment runs in multitenant mode.
        :return: Tuple of the ``Loading`` section (``None`` when loading is not
                 active) and the per-run loading DataFrame (empty when not active).
        :rtype: tuple[Section | None, pandas.DataFrame]
        """
        if experiment.loading_is_active():
            if is_multitenant:
                df = self.evaluator.get_summary_loading_per_run_multitenant()
            else:
                df = self.evaluator.get_summary_loading_per_run()
            section = Section(
                heading="Loading", level=3, blank_after_heading=False,
                children=[Section(heading="Per Run", level=4, dataframe=df)],
            )
            return section, df
        return None, pd.DataFrame()

    def _build_reset_section(self, df_connections: pd.DataFrame) -> Section | None:
        """
        Build the ``#### Reset`` subsection: reset-script duration per connection.

        Reads the ``time_reset`` column from ``df_connections`` (populated by
        :meth:`evaluators.base.LogEvaluator.add_connection_to_result` whenever a
        ``resetscript`` ran before that connection's round was submitted). This
        column carries no benchmark-tool-specific data, so the section applies to
        any benchmark type that sets a ``resetscript`` on a benchmarker entry, not
        just one benchmark. Returns ``None`` when no connection triggered a reset.

        :param df_connections: Output of ``evaluator.get_connections_of_experiment()``.
        :return: The ``Reset`` section, or ``None`` when nothing to show.
        :rtype: Section | None
        """
        if df_connections.empty or 'time_reset' not in df_connections.columns:
            return None
        df_reset = self._reset_rows(df_connections)
        if df_reset.empty:
            return None
        return Section(heading="Reset", level=4, dataframe=df_reset, index=False)

    @staticmethod
    def _reset_rows(df_connections: pd.DataFrame) -> pd.DataFrame:
        """
        One row per job whose round ran a reset, with duration and failed scripts.

        A reset ran when ``reset_failed`` is set (``''`` = without errors, else the
        failed scripts); experiments from before that column only have
        ``time_reset > 0``.

        :param df_connections: Output of ``evaluator.get_connections_of_experiment()``.
        :return: Columns ``phase, job, experiment_run, client, benchmark_run,
            time_reset`` and ``reset_failed`` when known.
        :rtype: pd.DataFrame
        """
        columns = ['phase', 'job', 'experiment_run', 'client', 'benchmark_run', 'time_reset']
        ran = df_connections['time_reset'] > 0
        if 'reset_failed' in df_connections.columns:
            ran = ran | df_connections['reset_failed'].notna()
            columns.append('reset_failed')
        # the reset runs once per job, but df_connections has one row per pod of the job
        return df_connections[ran][columns].drop_duplicates(subset=['job'])

    def _record_reset_test(self, experiment, df_connections: pd.DataFrame) -> None:
        """
        Record whether all reset scripts ran without errors (only when a reset ran).

        :param experiment: The owning experiment object.
        :param df_connections: Output of ``evaluator.get_connections_of_experiment()``.
        """
        if df_connections.empty or 'reset_failed' not in df_connections.columns:
            return
        df_reset = self._reset_rows(df_connections)
        df_reset = df_reset[df_reset['reset_failed'].notna()]
        if df_reset.empty:
            return
        failed = df_reset[df_reset['reset_failed'] != '']
        label = "Reset scripts ran without errors"
        if not failed.empty:
            label += " (failed: " + "; ".join(
                "{}: {}".format(row['job'], row['reset_failed']) for _, row in failed.iterrows()) + ")"
        experiment._record_test(failed.empty, label)

    def _show_extra_sections(self, experiment, df_aggregated_reduced: pd.DataFrame) -> tuple[list[Section], dict, Section | None]:
        """
        Build benchmark-specific sections shown after ``### Benchmarking → Per Phase``.

        Default is a no-op returning no sections, an empty context dict, and no
        report-only section. Override to insert additional output (e.g. query
        latency, SQL errors/warnings for DBMSBenchmarker), to return any extra
        context needed by :meth:`evaluator.record_tests`, and/or a section that
        should only appear in the Markdown report, never in the stdout summary
        (e.g. the full per-query EXPLAIN dump).

        :param experiment: The owning experiment object.
        :param df_aggregated_reduced: The per-phase execution DataFrame.
        :return: Tuple of extra sections to append to the summary; an extra
                 context dict forwarded as keyword arguments to
                 ``evaluator.record_tests()``; and a report-only section (or
                 ``None``).
        :rtype: tuple[list[Section], dict, Section | None]
        """
        return [], {}, None

    def _results_notes(self, is_empty: bool) -> list[str]:
        """
        Explain what the Per Connection/Per Phase tables cover, or why they are empty.

        Default: no note. Override when the benchmark tool aggregates over a
        subset of the workload that the tables themselves do not show — an
        unexplained empty table reads as a broken report, not as a finding.

        :param is_empty: Whether the table the note is attached to has no rows.
        :return: Markdown lines rendered under the table (or the bare heading).
        :rtype: list[str]
        """
        return []

    def _build_completion_sections(self, is_multitenant: bool) -> list[Section]:
        """
        Build sections that show how much of the workload each phase completed.

        Default: none. Rendered after ``#### Per Phase``, as its siblings.

        :param is_multitenant: Whether the experiment runs in multitenant mode.
        :return: Extra ``####`` sections for the ``Benchmarking`` section.
        :rtype: list[Section]
        """
        return []

    def _results_sections(self, df_conn: pd.DataFrame, df_phase: pd.DataFrame) -> list[Section]:
        """
        Build the ``#### Per Connection`` and ``#### Per Phase`` sections,
        each with the notes from :meth:`_results_notes`.

        :param df_conn: Per-connection results.
        :param df_phase: Per-phase results.
        :return: The two sections.
        :rtype: list[Section]
        """
        def notes(df: pd.DataFrame) -> list[str] | None:
            lines = self._results_notes(df.empty)
            if not lines:
                return None
            # A text line right after a table would be read as one more table row.
            return lines if df.empty else [""] + lines
        return [
            Section(heading="Per Connection", level=4, dataframe=df_conn, skip_if_empty=True,
                    link_connections=True, lines=notes(df_conn)),
            Section(heading="Per Phase", level=4, dataframe=df_phase, skip_if_empty=True, lines=notes(df_phase)),
        ]

    @staticmethod
    def _phase_factors_section(df_connections: pd.DataFrame) -> Section:
        """
        Build ``#### Phase Factors``: one row per phase with the setup that
        differs between phases (:func:`bexhoma.collectors.base.get_phase_factors`).

        A phase is named by position; its cores, its number of benchmarker pods
        and its DBMS settings are otherwise spread over ``connections.md``.

        :param df_connections: Output of ``evaluator.get_connections_of_experiment()``.
        :return: The section; without connections, only its heading.
        :rtype: Section
        """
        df_factors = get_phase_factors(df_connections)
        lines = None
        if not df_factors.empty:
            lines = ["", "One row per phase, with only the setup that differs between phases; "
                         "everything else is the same for all phases. Columns are named as in "
                         "the connection parameters: `pods` is the number of benchmarker pods "
                         "of the phase, `host_requests_*`/`host_limits_*` are the SUT's "
                         "resources, `arg_*` its DBMS arguments, `ddl_*` its DDL parameters (`-xddl`), "
                         "`data_source` where its queries read their data from."]
        return Section(heading="Phase Factors", level=4, dataframe=df_factors, skip_if_empty=True,
                       floatfmt=None, lines=lines)

    def _build_benchmarking_section(self, df_connections: pd.DataFrame, is_multitenant: bool) -> tuple[Section, pd.DataFrame]:
        """
        Build the ``### Benchmarking`` section (Phase Factors, Per Connection, Per Phase,
        completion sections, Reset).

        Not a hook — this block was never overridable, so it is built directly
        by :meth:`show_summary` rather than dispatched through a subclassable
        method; :meth:`_results_notes` and :meth:`_build_completion_sections`
        are the hooks it calls.

        :param df_connections: Output of ``evaluator.get_connections_of_experiment()``.
        :param is_multitenant: Whether the experiment runs in multitenant mode.
        :return: Tuple of the ``Benchmarking`` section and the per-phase DataFrame
                 (needed downstream by ``evaluator.record_tests()``).
        :rtype: tuple[Section, pandas.DataFrame]
        """
        df_conn = self.evaluator.get_summary_benchmark_per_connection()
        if is_multitenant:
            df_phase = self.evaluator.get_summary_benchmark_per_phase_multitenant()
        else:
            df_phase = self.evaluator.get_summary_benchmark_per_phase()
        df_aggregated_reduced = df_phase.copy()
        children = ([self._phase_factors_section(df_connections)]
                    + self._results_sections(df_conn, df_phase)
                    + self._build_completion_sections(is_multitenant))
        reset_section = self._build_reset_section(df_connections)
        if reset_section is not None:
            children.append(reset_section)
        return Section(heading="Benchmarking", level=3, blank_after_heading=False, children=children), df_aggregated_reduced

    def _build_key_metrics_section(self, df_aggregated_reduced: pd.DataFrame) -> Section | None:
        """
        Build the headline performance metric(s) for this benchmark type, to
        surface in ``index.md``'s Key Metrics block.

        Report-only — never added to the stdout ``document`` in
        :meth:`show_summary`, since ``index.md`` has no stdout equivalent.
        Default: no key metrics. Override with the exact column name(s) this
        benchmark's evaluator already tests via ``evaluator.record_tests()``'s
        ``experiment._test_column()`` calls, so ``index.md``'s headline number
        always matches what backs the Tests table's pass/fail row for it —
        this is deliberately benchmark-specific knowledge, so it lives here,
        not in the generic :mod:`bexhoma.export.report`.

        :param df_aggregated_reduced: The per-phase execution DataFrame.
        :return: A ``Key Metrics`` section, or ``None`` when this benchmark
                 type defines no headline metric (or benchmarking was not
                 active, so the DataFrame is empty).
        :rtype: Section | None
        """
        return None

    def build_summary(self, experiment) -> Summary:
        """
        Build the summary of the experiment, as this experiment's primary benchmark.

        Template method: every part is a :class:`Section` tree. The shared
        header and monitoring sections come from
        ``experiment.build_summary_header()``/``experiment.build_summary_monitoring()``;
        workflow, loading, benchmarking and extra sections from this benchmark
        (loading via :meth:`_show_loading_sections`, extra sections via
        :meth:`_show_extra_sections`). The other benchmarks of the experiment
        add a part each (:meth:`build_summary_part`), whose sections come
        before this benchmark's extra sections.

        Starts the list of tests with the failures of the run; the header and
        the monitoring record their tests while they are built. Reads only the
        result folder; prints nothing.

        :param experiment: The owning experiment object.
        :return: The summary; its tests are recorded by :meth:`record_summary_tests`.
        :rtype: Summary
        """
        # failures of the run, also those stored in the result folder (stand-ins: memory only)
        runtime = getattr(getattr(experiment, 'results', None), 'runtime_test_results', None)
        experiment._test_results = runtime() if runtime else list(experiment._runtime_test_results)
        self._prepare_evaluator(experiment)
        summary = Summary(benchmark=self)
        summary.header, summary.connections_sorted, monitoring_applications = experiment.build_summary_header()
        if experiment.benchmarking_is_active():
            summary.df_connections = self.evaluator.get_connections_of_experiment()
            summary.workflow_actual = self.evaluator.reconstruct_workflow(summary.df_connections)
            summary.workflow_planned = experiment.workload.get('workflow_planned', {})
            summary.workflow = build_workflow_section(summary.workflow_actual, summary.workflow_planned)
        is_multitenant = experiment.num_tenants > 0
        summary.loading, summary.df_loading = self._show_loading_sections(experiment, is_multitenant)
        if experiment.benchmarking_is_active():
            summary.benchmarking, summary.df_aggregated_reduced = self._build_benchmarking_section(
                summary.df_connections, is_multitenant)
            summary.key_metrics = self._build_key_metrics_section(summary.df_aggregated_reduced)
            summary.parts = [benchmark.build_summary_part(experiment) for benchmark in self._other_benchmarks(experiment)]
            summary.extra = [part.section for part in summary.parts if part.section is not None]
        extra_sections, summary.extra_context, summary.explain = self._show_extra_sections(
            experiment, summary.df_aggregated_reduced)
        summary.extra += extra_sections
        summary.monitoring = experiment.build_summary_monitoring()
        summary.application_metrics = build_application_metrics_section(monitoring_applications)
        return summary

    def _other_benchmarks(self, experiment) -> list:
        """
        The other benchmarks of the experiment, in registration order.

        :param experiment: The owning experiment object.
        :rtype: list[Benchmark]
        """
        return [benchmark for benchmark in getattr(experiment, 'benchmarks', [])
                if benchmark is not self and benchmark.benchmark_index != self.benchmark_index]

    def build_summary_part(self, experiment) -> BenchmarkPart:
        """
        Build what this benchmark adds to the summary of another (the primary) benchmark.

        Its section (:meth:`show_summary_section`), and the data its own tests
        (:meth:`record_part_tests`) need, from its own evaluator: the
        connections of the experiment, and, when the evaluator records tests,
        loading per run, benchmarking per phase, the workflow and the extra
        context of :meth:`_show_extra_sections` (whose sections are not shown:
        the summary shows only :meth:`show_summary_section`). Called only when
        benchmarking is active.

        :param experiment: The owning experiment object.
        :return: The part.
        :rtype: BenchmarkPart
        """
        self._prepare_evaluator(experiment)
        part = BenchmarkPart(benchmark=self, section=self.show_summary_section(experiment))
        part.df_connections = self.evaluator.get_connections_of_experiment()
        if not hasattr(self.evaluator, 'record_tests'):
            return part
        is_multitenant = experiment.num_tenants > 0
        part.workflow_actual = self.evaluator.reconstruct_workflow(part.df_connections)
        part.workflow_planned = experiment.workload.get('workflow_planned', {})
        _, part.df_loading = self._show_loading_sections(experiment, is_multitenant)
        if is_multitenant:
            part.df_aggregated_reduced = self.evaluator.get_summary_benchmark_per_phase_multitenant()
        else:
            part.df_aggregated_reduced = self.evaluator.get_summary_benchmark_per_phase()
        _, part.extra_context, _ = self._show_extra_sections(experiment, part.df_aggregated_reduced)
        return part

    def record_part_tests(self, experiment, part: BenchmarkPart) -> None:
        """
        Record the tests of this benchmark beside the primary one.

        Default: the tests of its evaluator (``evaluator.record_tests()``) and
        whether the results of all its benchmarker pods are there, as for the
        primary benchmark. :meth:`record_summary_tests` names them after this
        benchmark. Override for a benchmark whose evaluator records no tests.

        :param experiment: The owning experiment object.
        :param part: This benchmark's part, from :meth:`build_summary_part`.
        """
        if hasattr(self.evaluator, 'record_tests'):
            self.evaluator.record_tests(
                experiment, part.df_loading, part.df_aggregated_reduced,
                part.workflow_actual, part.workflow_planned, **part.extra_context
            )
        if hasattr(self.evaluator, 'record_results_complete_test'):
            self.evaluator.record_results_complete_test(experiment, part.df_connections)

    def record_summary_tests(self, experiment, summary: Summary) -> None:
        """
        Record the tests of the benchmark from the summary, and keep all tests in it.

        Delegates to :meth:`evaluator.record_tests`, then checks that the
        results of all benchmarker pods are there, that no benchmarker pod
        failed (adds a section to ``summary.checks`` when one did) and that the
        reset scripts ran without errors. Then the tests of every other
        benchmark of the experiment (:meth:`record_part_tests`), each label
        starting with the benchmark's name; a test that is the same as one
        already recorded (e.g. the workflow, which covers all benchmarks) is
        not repeated. Must run before the result folder is cleaned up.

        :param experiment: The owning experiment object.
        :param summary: The summary built by :meth:`build_summary`.
        """
        self.evaluator.record_tests(
            experiment, summary.df_loading, summary.df_aggregated_reduced,
            summary.workflow_actual, summary.workflow_planned, **summary.extra_context
        )
        if experiment.benchmarking_is_active():
            if hasattr(self.evaluator, 'record_results_complete_test'):
                self.evaluator.record_results_complete_test(experiment, summary.df_connections)
            if hasattr(experiment, '_benchmarker_pod_sections') and summary.connections_sorted:
                summary.checks += experiment._benchmarker_pod_sections(summary.connections_sorted)
        self._record_reset_test(experiment, summary.df_connections)
        for part in summary.parts:
            recorded = list(experiment._test_results)
            part.benchmark.record_part_tests(experiment, part)
            added = experiment._test_results[len(recorded):]
            experiment._test_results[len(recorded):] = [
                (passed, f"{part.benchmark.name}: {label}") for passed, label in added
                if (passed, label) not in recorded]
        summary.tests = list(experiment._test_results)

    def show_summary(self, experiment, write_report: bool = False, exports=()) -> None:
        """
        Print a Markdown-formatted summary of the experiment, and write it in
        the chosen formats.

        Runs :func:`bexhoma.export.summary.summarize`: builds the summary
        (:meth:`build_summary`), records its tests (:meth:`record_summary_tests`),
        prints it, cleans up the result folder when a chosen format needs that,
        writes the chosen formats, and ends with the ``### Tests`` list.

        :param experiment: The owning experiment object.
        :param write_report: Short form of ``exports=['report']`` (``-rp``): also
            write a tiered Markdown report (``report/index.md`` + detail files).
        :param exports: Names of the formats to write besides the text (``-ex``).
        """
        from bexhoma.export.summary import exporters, summarize
        summarize(experiment, self, exporters(list(exports) + (['report'] if write_report else [])))

    def show_summary_section(self, experiment) -> Section | None:
        """
        Build this benchmark's own benchmarking results as a section inside a
        multi-benchmark summary.

        Called for every benchmark of the experiment but the primary one, by
        the primary benchmark's :meth:`build_summary`, which builds the shared
        experiment header, workflow, loading section, monitoring, and tests —
        none of that is repeated here. Mirrors the ``### Benchmarking`` part of
        :meth:`build_summary` (Per Connection, Per Phase, Reset), scoped to this
        benchmark's own results via ``self.evaluator`` (constructed with this
        benchmark's own ``benchmark_run`` in :meth:`create_evaluator`, so the
        underlying log-to-df pipeline already filters to only this benchmark's
        own connections).

        Override when a benchmark needs different or no section here — e.g.
        a co-running benchmark that has no per-query metrics of its own,
        only timing.

        :param experiment: The owning experiment object.
        :return: The benchmark's own section, or ``None`` when benchmarking is
                 not active.
        :rtype: Section | None
        """
        if not experiment.benchmarking_is_active():
            return None
        df_conn = self.evaluator.get_summary_benchmark_per_connection()
        if experiment.num_tenants > 0:
            df_phase = self.evaluator.get_summary_benchmark_per_phase_multitenant()
        else:
            df_phase = self.evaluator.get_summary_benchmark_per_phase()
        children = self._results_sections(df_conn, df_phase) + self._build_completion_sections(experiment.num_tenants > 0)
        df_connections = self.evaluator.get_connections_of_experiment()
        reset_section = self._build_reset_section(df_connections)
        if reset_section is not None:
            children.append(reset_section)
        return Section(heading=self.name, level=3, blank_after_heading=False, children=children)
