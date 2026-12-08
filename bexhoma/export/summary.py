"""
The summary of an experiment, built once and read by every output format.

The summary runs in four steps (:func:`summarize`): build
(:meth:`~bexhoma.benchmarks.base.Benchmark.build_summary`), test
(:meth:`~bexhoma.benchmarks.base.Benchmark.record_summary_tests`), clean
(:func:`~bexhoma.export.cleanup.clean_result_folder`, only when an exporter
needs it) and export (:class:`~bexhoma.export.base.Exporter`), which only
reads the :class:`Summary`.

Names no benchmark and no DBMS: the content comes from the benchmarks' hooks.

Authors: Patrick K. Erdelt
Copyright (C) 2026 Patrick K. Erdelt
SPDX-License-Identifier: AGPL-3.0-or-later
See LICENSE for details.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

import pandas as pd

from bexhoma.export.sections import Section

__all__ = ["BenchmarkPart", "Summary", "exporters", "summarize"]


@dataclass
class BenchmarkPart:
    """
    What a benchmark beside the primary one adds to the summary: its section,
    and the data its own tests are recorded from.

    :param benchmark: The benchmark.
    :param section: Its section in the summary, or ``None`` when it has none.
    :param df_connections: One row per connection and pod of the benchmarking
        phase, of the whole experiment; empty when benchmarking was not active.
    :param df_loading: Its loading per run; empty when loading was not active
        or it cannot be tested.
    :param df_aggregated_reduced: Its benchmarking per phase; empty when
        benchmarking was not active or it cannot be tested.
    :param workflow_actual: Workflow as it ran.
    :param workflow_planned: Workflow as planned.
    :param extra_context: Data its tests need besides the frames.
    """
    benchmark: Any
    section: Section | None = None
    df_connections: pd.DataFrame = field(default_factory=pd.DataFrame)
    df_loading: pd.DataFrame = field(default_factory=pd.DataFrame)
    df_aggregated_reduced: pd.DataFrame = field(default_factory=pd.DataFrame)
    workflow_actual: dict = field(default_factory=dict)
    workflow_planned: dict = field(default_factory=dict)
    extra_context: dict = field(default_factory=dict)


@dataclass
class Summary:
    """
    Everything the summary of one experiment shows, as :class:`Section` trees,
    and the data its tests are recorded from.

    One per experiment: the primary benchmark builds it, the other benchmarks
    of the experiment add a :class:`BenchmarkPart` each (:attr:`parts`), whose
    sections come first in :attr:`extra`.

    :param benchmark: The primary benchmark, which built the summary.
    :param header: ``## Show Summary``: workload, connections, checks of loading and SUT pods.
    :param workflow: ``### Workflow``, or ``None`` when benchmarking was not active.
    :param loading: ``### Loading``, or ``None`` when loading was not active.
    :param benchmarking: ``### Benchmarking``, or ``None`` when benchmarking was not active.
    :param extra: Sections of the other benchmarks, then the primary benchmark's
        own extra sections (latency, errors, warnings, ...).
    :param monitoring: CPU/RAM tables (key ``monitoring:<component>``) and missing metrics.
    :param application_metrics: ``### Application Metrics`` (key ``application-metrics``), or ``None``.
    :param key_metrics: Headline metrics of the benchmark; shown only in the report.
    :param explain: ``EXPLAIN`` of every query; shown only in the report.
    :param parts: The other benchmarks of the experiment, in registration order.
    :param checks: Sections added while the tests were recorded (e.g. failed benchmarker pods).
    :param tests: ``(passed, label)`` of every test, once recorded; ``passed`` is
        ``True``, ``False``, ``None`` (skipped) or a warning, see :mod:`bexhoma.test_status`.
    :param connections_sorted: Connection dicts of ``connections.config``, ordered by name.
    :param df_connections: One row per connection and pod of the benchmarking
        phase; empty when benchmarking was not active.
    :param df_loading: Loading per run; empty when loading was not active.
    :param df_aggregated_reduced: Benchmarking per phase; empty when benchmarking was not active.
    :param workflow_actual: Workflow as it ran.
    :param workflow_planned: Workflow as planned.
    :param extra_context: Data the primary benchmark's tests need besides the frames
        (e.g. numbers of errors and warnings).
    """
    benchmark: Any
    header: list[Section] = field(default_factory=list)
    workflow: Section | None = None
    loading: Section | None = None
    benchmarking: Section | None = None
    extra: list[Section] = field(default_factory=list)
    monitoring: list[Section] = field(default_factory=list)
    application_metrics: Section | None = None
    key_metrics: Section | None = None
    explain: Section | None = None
    parts: list[BenchmarkPart] = field(default_factory=list)
    checks: list[Section] = field(default_factory=list)
    tests: list[tuple] = field(default_factory=list)
    connections_sorted: list[dict] = field(default_factory=list)
    df_connections: pd.DataFrame = field(default_factory=pd.DataFrame)
    df_loading: pd.DataFrame = field(default_factory=pd.DataFrame)
    df_aggregated_reduced: pd.DataFrame = field(default_factory=pd.DataFrame)
    workflow_actual: dict = field(default_factory=dict)
    workflow_planned: dict = field(default_factory=dict)
    extra_context: dict = field(default_factory=dict)

    @property
    def document(self) -> list[Section]:
        """
        The results: workflow, loading, benchmarking and the extra sections, in display order.

        :rtype: list[Section]
        """
        return [section for section in (self.workflow, self.loading, self.benchmarking)
                if section is not None] + self.extra

    @property
    def monitoring_all(self) -> list[Section]:
        """
        The monitoring sections followed by the application metrics.

        :rtype: list[Section]
        """
        return self.monitoring + ([self.application_metrics] if self.application_metrics is not None else [])

    @property
    def text(self) -> list[Section]:
        """
        Every section the summary prints, in the order it prints them (the
        ``### Tests`` list follows them).

        :rtype: list[Section]
        """
        return self.header + self.document + self.monitoring_all + self.checks


def exporters(names) -> list:
    """
    The exporters of the given names, in the order of :data:`~bexhoma.export.base.EXPORTER_NAMES`.

    :param names: Exporter names, e.g. from ``-ex``; repeats are ignored.
    :return: One exporter per name.
    :rtype: list[Exporter]
    :raises ValueError: For an unknown name.
    """
    from bexhoma.export.base import EXPORTER_NAMES, parse_export_names
    from bexhoma.export.report import ReportExporter
    from bexhoma.export.rocrate import RoCrateExporter
    known = {exporter.name: exporter for exporter in (ReportExporter, RoCrateExporter)}
    chosen = set(parse_export_names(",".join(names)))
    return [known[name]() for name in EXPORTER_NAMES if name in chosen]


def summarize(experiment, benchmark, chosen: list) -> Summary:
    """
    Summarize the experiment: build, test, clean, export.

    The text on stdout is always written, before anything is deleted. When a
    chosen exporter describes the cleaned-up folder, the folder is cleaned
    once, then every chosen exporter writes. Ends with the ``### Tests`` list.

    :param experiment: The experiment.
    :param benchmark: Its primary benchmark, which builds the summary.
    :param chosen: The exporters besides the text, from :func:`exporters`.
    :return: The summary.
    :rtype: Summary
    """
    from bexhoma.export.cleanup import clean_result_folder
    from bexhoma.export.text import TextExporter
    summary = benchmark.build_summary(experiment)
    benchmark.record_summary_tests(experiment, summary)
    TextExporter().export(summary, experiment)
    if any(exporter.needs_clean_folder for exporter in chosen):
        clean_result_folder(experiment, benchmark.evaluator)
    for exporter in chosen:
        exporter.export(summary, experiment)
    experiment._print_test_summary()
    return summary
