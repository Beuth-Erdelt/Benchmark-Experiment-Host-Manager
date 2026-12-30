"""
Agent-consumable tiered Markdown summary report writer: :class:`ReportExporter`.

Writes ``{resultfolder}/{code}/report/`` alongside the plain-text summary that
:meth:`~bexhoma.benchmarks.base.Benchmark.show_summary` already prints to
stdout. The report is organised in three tiers so an agent (or a human) can
navigate from a headline answer to raw evidence without guessing a path:

Output contract
----------------

1. **Entry point, stop-early rule.** Always start at ``index.md``. Its Tests
   table, Health Summary, and section links usually answer "did this pass"
   and "what ran" on their own — stop there if that is the question. Only
   open a tier-2 file when an actual metric value is needed, and only open a
   raw file listed in ``files.md`` when that evidence still does not resolve
   the question.
2. **Tiered file groups, with read-when conditions.**

   - Tier 1 — Answers: ``index.md``. Read always, first.
   - Tier 2 — Evidence: ``workflow.md``, ``loading.md``, ``benchmarking.md``,
     ``monitoring.md``, ``connections.md`` (each only written when the
     underlying phase/data is actually active). Read when a metric value is
     needed, or a Tests-table failure needs tracing to its connection/phase.
   - Tier 3 — Diagnosis: the literal, pre-existing result-folder files
     (``connections.config``, per-pod logs, rendered Kubernetes manifests,
     loading DDL/bash scripts and their stdout/stderr, SUT container logs and
     ``kubectl describe pod`` output, Prometheus metric CSVs). ``files.md``
     links each of them exactly once, grouped by kind (see
     :data:`_FILE_KINDS`); every tier-2 file's ``### Provenance`` footer
     names the groups behind that page instead of repeating the links. Read
     only when tier 2's aggregated view does not resolve the question.
3. **Naming legend**, framed as a decoding algorithm — see
   :data:`_NAMING_CONVENTIONS_MD`, embedded verbatim in ``index.md``.
4. **Validity-first rule**: a failed Tests-table row scopes interpretation of
   every metric below it — see :data:`_VALIDITY_RULES_MD`, embedded verbatim
   in ``index.md``.
5. **Interpretation rules** (compare only within one experiment code, report
   variance across repetitions, cite file paths) — see
   :data:`_INTERPRETATION_RULES_MD`, embedded verbatim in ``index.md``.

Consistency guarantee
----------------------

Every cross-reference is computed at generation time from the real
filesystem/data, never hand-maintained as a separate list that could drift:
``index.md``'s ``sections`` frontmatter is built from the files this module
actually wrote; every ``files.md`` link is derived from a listing of the
real result folder; every relative path is ``os.path.relpath()``-computed
rather than a hand-typed ``../``; connection-name links in metric tables and
``connections.md``'s anchors both come from the same
``get_connections_of_experiment()`` call, so a link can never dangle.

See ``bexhoma/experiments/README.md`` §9 and ``docs/AgentReport.md`` for the
full design rationale.

Authors: Patrick K. Erdelt
Copyright (C) 2020 Patrick K. Erdelt
SPDX-License-Identifier: AGPL-3.0-or-later
See LICENSE for details.
"""
from __future__ import annotations

import fnmatch
from typing import Any
import os
import re
from collections.abc import Iterable
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd
import yaml

from bexhoma import evaluators
from bexhoma import expected_metrics
from bexhoma import failure_timeline
from bexhoma import missing_metrics
from bexhoma import sut_restarts
from bexhoma import test_status
from bexhoma.monitoring_math import counter_total, read_connections, scoped_job_connections
from bexhoma.__version__ import __version__ as _BEXHOMA_VERSION
from bexhoma.export.base import Exporter
from bexhoma.export.sections import APPLICATION_METRICS_KEY, MONITORING_KEY_PREFIX, Section

__all__ = ["ReportExporter", "write_markdown_report"]

#: Bump whenever the frontmatter fields, tiers, or file layout change --
#: also tracks contracts/contract_result.yml, which documents this same
#: output shape as data an agent can read without this module's source.
SCHEMA_VERSION = "1.20.0"

#: Top-level .yml/.yaml files that are *inputs* the run was built from (the
#: experiment.yml/.yaml actually run, plus provenance copies of the catalog
#: contract and any pointer files), not rendered Kubernetes manifests -- see
#: experiment.py::_copy_catalog_provenance and
#: the ``_copy_provenance_files`` of a benchmark's experiment builder, and the
#: call of the run (``bexhoma-call.json``, :mod:`bexhoma.experiments.call`). Their group in
#: :data:`_FILE_KINDS` precedes the manifest group, so the manifests' broad
#: ``*.yml`` pattern never mislabels them.
_INPUT_PROVENANCE_FILENAMES = frozenset({
    "experiment.yml", "experiment.yaml",
    "contract_catalog.yml", "contract_result.yml",
    "catalog.yaml", "environment.yml",
    "bexhoma-call.json",
})

#: Result-folder files ``files.md`` never links. ``agent_summary.yml`` is the
#: agent harness's own interpretation of this result, written after a report
#: was read; linking it from a regenerated report would hand that earlier
#: verdict to the next interpretation as if it were evidence.
#: ``ro-crate-metadata.json`` (``-ex rocrate``) describes the folder, the report
#: included, and is written after it; not linking it keeps the report the same
#: whether a crate was written before or not.
_UNLINKED_FILENAMES = frozenset({"agent_summary.yml", "ro-crate-metadata.json"})

#: The groups of ``files.md``, as ``(anchor, heading, patterns, description)``.
#: Each top-level result-folder file is listed once, under the first group
#: with a matching pattern (case-sensitive, so the listing does not depend on
#: the filesystem), which is why the specific groups precede the broad ones.
_FILE_KINDS: tuple[tuple[str, str, tuple[str, ...], str], ...] = (
    ("inputs", "Experiment Inputs", tuple(sorted(_INPUT_PROVENANCE_FILENAMES)),
     "The call of the entry script (bexhoma-call.json: arguments as given, parsed "
     "options, Bexhoma version; `bexhoma run -e <code>` runs it again), the "
     "experiment.yml/.yaml this run was actually built from, plus provenance "
     "copies of the contract(s)/catalog/environment file(s) that governed it - "
     "not a Kubernetes manifest; see docs/AgentResultContract.md and "
     "dev/Design-Catalog-Contract.md for what each one means."),
    ("configs", "Connection and Workload Configs", ("*.config",),
     "`connections.config` is the list of every connection dict (identity, "
     "parameters, timings); each `<job>.config` is a durable single-connection "
     "backup; `queries.config` is the workload definition, including the literal "
     "SQL text of every query for DBMSBenchmarker-family benchmarks (TPC-H/TPC-DS)."),
    ("job-describe", "Job Descriptions", ("*.describe.job.log",),
     "`kubectl describe job` output for every loading/generator Job - unlike a "
     "single pod's describe, this covers the Job's full pod-creation history, so "
     "a failed pod replaced under `backoffLimit` still shows up here."),
    ("sut-describe", "SUT Pod Descriptions", ("bexhoma-sut-*.describe.log",),
     "`kubectl describe pod` output for every SUT pod, one capture per "
     "experiment_run - event history (scheduling, image pulls, restarts, "
     "OOMKills), each container's Last State (why its latest restart "
     "happened), and the volumes it mounts (whether its data survived)."),
    ("pod-describe", "Other Pod Descriptions", ("*.describe.log",),
     "`kubectl describe pod` output for every loading and benchmarker pod - "
     "event history (scheduling, image pulls, restarts, OOMKills) for that "
     "specific pod object, not just static spec."),
    ("plans", "Submitted Experiment Plans", ("bexhoma-experiment-dict-*.json",),
     "The loader/benchmarker plan of each configuration - the exact round and "
     "entry layout submitted, written once at experiment start."),
    ("manifests", "Kubernetes Manifests", ("*.yml", "*.yaml"),
     "Rendered Kubernetes Job/Deployment/Service manifests actually submitted - "
     "check for the exact resource requests/limits, image tag, env vars, and "
     "replica/parallelism counts."),
    ("loading-scripts", "Loading Scripts", ("*-loading-*.sql.log", "*-loading-*.sh.log"),
     "The exact rendered SQL/bash script that ran for each configuration's "
     "loading phase - despite the `.log` suffix, this is the script source "
     "itself, not output. Check here to see exactly what schema/DDL was applied."),
    ("loading-output", "Loading Script Output", ("*-loading-*.stdout.log", "*-loading-*.stderr.log"),
     "stdout and stderr of running each loading script - check stderr first if "
     "a loading phase failed silently."),
    ("reset-output", "Reset Script Output", ("*-reset_*.stdout.log", "*-reset_*.stderr.log"),
     "stdout and stderr of each reset script (`-ar`) before a benchmarking round, "
     "named `<app>-reset_<run>_<client>_<entry>-<configuration>-<script>...`; no "
     "file means the script printed nothing. Check stderr for the scripts the "
     "Reset table lists as `reset_failed`."),
    ("loading-pods", "Loading Pod Logs", ("*-loading-*.sensor.log", "*-loading-*.datagenerator.log"),
     "`.sensor.log`: the per-table client command each loading pod issued and "
     "what it returned (a row count on success, a client error otherwise); "
     "`.datagenerator.log`: stdout of that pod's data-generation init container."),
    ("benchmarker", "Benchmarker Logs", ("bexhoma-benchmarker-*.log", "bexhoma-benchmarker.*.all.df.parquet"),
     "Raw per-pod benchmarker/driver logs and the cached aggregated DataFrame "
     "they were parsed into - read the logs for the literal output behind a "
     "surprising number."),
    ("sut-logs", "SUT Container Logs", ("bexhoma-sut-*.log",),
     "stdout of each SUT container, one capture per experiment_run "
     "(`.dbms.log` is the DBMS process itself) - read for the literal error "
     "text behind a failed or slow query. A restarted container's log starts "
     "after the restart; `.<container>.previous.log` is the log of the "
     "instance that died, the one that says why it crashed. "
     "`.dbms.logfile.<name>` is a log file the DBMS writes inside its "
     "container (`logfile` in cluster.config), e.g. its error log."),
    ("sut-restarts", "SUT Restart Counts", ("bexhoma-sut-*-restarts.json",),
     "Per-pod SUT container restart counts, one snapshot per experiment_run; "
     "restartCount is cumulative across runs, so aggregate by max per pod."),
    ("monitoring", "Monitoring Metrics", ("query_*_metric_*.csv",),
     "Wide-format monitoring CSVs (one column per connection, one row per "
     "Prometheus scrape), one per metric and component - find each "
     "connection's own column by name."),
    ("metrics-fetch", "Metric Fetch Logs", ("bexhoma-metrics-*.log",),
     "Output of each Prometheus fetch bexhoma ran in the dashboard pod, one file "
     "per connection and component - a `Metrics missing for` line marks a "
     "metric that returned no data and was filled with zeros."),
    ("metrics-expected", "Expected Metrics", ("bexhoma-metrics-expected.csv",),
     "Every metric file a fetch was going to write (connection, component, metric, "
     "window, fetched or copied); `report/metrics-check.csv` gives the status of "
     "each row in this folder."),
    ("other", "Other Result Files", ("*",),
     "Further raw outputs of the benchmark driver and evaluator that no tier-2 "
     "page aggregates directly."),
)

_NAMING_CONVENTIONS_MD = """### Naming Conventions

Every identifier in this report is a positional concatenation. Decode any of
them by counting dash-separated segments from the right:

- `connection` = `<configuration>-<experiment_run>-<client>-<benchmark_run>-<pod>`
- `job` = `<configuration>-<experiment_run>-<client>-<benchmark_run>` (drops the trailing pod segment)
- `phase` = `<configuration>-<experiment_run>-<client>` (drops benchmark_run and pod too)

| Term | Description | Example |
|---|---|---|
| configuration | Name of the SUT instance (original case when shown standalone, e.g. `PostgreSQL-1`) | `PostgreSQL-1` |
| experiment_run | Repeat counter for the whole experiment | `2` |
| client | 1-based index of the benchmark phase within a run | `3` |
| phase | Benchmark phase identifier, lowercased | `postgresql-1-2-3` |
| benchmark_run | 1-based index of a parallel benchmark job within a phase | `4` |
| job | Benchmark job identifier, lowercased | `postgresql-1-2-3-4` |
| pod | 1-based index of a driver pod within a job | `5` |
| connection | Driver-pod identifier, lowercased | `postgresql-1-2-3-4-5` |

A name says where a phase sits, not what it was: its CPU and memory, its number
of benchmarker pods and its DBMS settings are on its row of
[benchmarking.md](benchmarking.md)'s Phase Factors table, which lists only what
differs between phases.

**Experiment code convention**: `code` (this experiment's result-folder name)
is a Unix epoch timestamp in seconds, generated at experiment start. It is
unique and monotonically increasing across experiments, but is **not**
evidence that two different codes ran under comparable conditions - see
Interpretation Rules below.

**Result-folder filenames** (manifests, logs, `.describe.log` - all linked
from [files.md](files.md)) follow a related but distinct
convention: `<app>-<component>-<configuration>-<code>[-<experiment_run>[-<client>[-<benchmark_run>]]]`,
optionally followed by Kubernetes' own pod-hash/random suffix on files tied to
a specific pod (e.g. `bexhoma-benchmarker-postgresql-1-1784910886-1-1-1-qp9nt.dbmsbenchmarker.log`).
SUT files follow it too, one per experiment_run
(`bexhoma-sut-postgresql-1-1784910886-3-7bd45c7b95-pwzkz.dbms.log`), although
the SUT pod itself is restarted in place across `-nc` repeats rather than
recreated. A `<configuration>-<experiment_run>-<client>-<benchmark_run>.config`
file holds the connection dict of one job.
"""

_VALIDITY_RULES_MD = """### Validity-First Rules

If any row in the Tests table below is **failed**, treat it as a scope
restriction on every metric elsewhere in this report - check it *before*
quoting any number, not after:

| Failed test | Scopes / invalidates | Check |
|---|---|---|
| `No SUT container restarts` | Every metric of the restarted configuration from the restart's `Finished` time onward - the Health Summary names the termination reason (e.g. `OOMKilled`) | `connections.md`'s SUT Container Restarts |
| `SUT data survived container restarts` | Every query of that configuration after the restart ran against a freshly initialized, empty database; its SQL errors (`relation ... does not exist`, connection/I/O errors) are consequences of the restart, not findings about the queries | `connections.md`'s SUT Container Restarts |
| `SQL errors` | Per-query metrics for the specific queries that errored | `benchmarking.md`'s Errors subsection |
| `Reconnects of the benchmarker after broken connections` | A benchmarker pod's connection broke (e.g. the SUT restarted, or the DBMS reset its connections without a container restart); the queries after the reconnect ran against a restarted DBMS (e.g. empty caches), and the wait is in the time span of the stream, not in query times | `benchmarking.md`'s Reconnects |
| `SQL warnings (result mismatch)` | Correctness of results for the affected queries (timing may still be valid) | `benchmarking.md`'s Warnings subsection |
| `Some active queries missing from the totals` | Geo Times/Power@Size/Throughput@Size were computed over fewer queries than configured - dbmsbenchmarker pools the successful-query set across every connection sharing this experiment code, so one connection's failed query narrows every connection's totals, not just the one that failed; the test line names the dropped queries | `benchmarking.md`'s Errors subsection and Query Completion per Phase for the named queries |
| `Workflow as planned` | Whether pod counts matched the intended sweep - cross-configuration/cross-phase comparisons may not be apples-to-apples | `workflow.md`'s Actual vs. Planned |
| `Reset scripts ran without errors` | The rounds of the listed jobs did not start from the reset state (`-ar`: statistics, persist, counters) - background flushes or stale statistics may fall into them, and application counters may not start at 0; compare them to other rounds with care | `benchmarking.md`'s Reset table (`reset_failed` column) and the `bexhoma-reset_<run>_<client>_<entry>-*.stderr.log` files |
| `Data parameters as requested` | A reused volume was loaded with other DDL or loading values than requested (e.g. another storage engine, shard count, script variant or post-load variant): the listed configurations ran on the volume's values, so their results describe those, not the requested ones - compare configurations only by the values they ran with | `connections.md`'s `volume_check` and the summary's Data Parameters of Reused Volumes |
| `Loader pods without errors` | A loader pod of the listed configurations failed (exit code != 0, e.g. a refused connection or an OOM kill), a loading job counted failed pods, or a loader reported a unit (table, chunk) whose ingest failed or whose reported row count differs from the expected one: their data may be incomplete, so every metric of these configurations is in doubt | the summary's Loader Pods with Errors, and the `bexhoma-loading-<configuration>-<code>-*.describe.log` and `*.sensor.log` files |
| `Loading completed without failures` | The load of the listed configurations failed for the named reason (e.g. the SUT restarted during loading, scripts could not be uploaded): the data may be incomplete; the volume is not marked as loaded and will not be reused | the summary's Failed Loading and `connections.md`'s `loading_failed` |
| `Init scripts without errors` | A loading script of the listed configurations failed or did not run (schema, constraints, indexes, statistics, the final checks that restore load relaxations), or a reused volume was loaded with failed scripts: tables, keys or indexes may be missing, statistics stale or relaxations still active - their results may not describe the intended setup | the `bexhoma-loading-<configuration>-<script>-*.stderr.log` files and the summary's Init Scripts with Errors |
| `Geo Times [s]` / `Power@Size [~Q/h]` / `Throughput@Size` contains 0 or NaN | That metric column is incomplete for at least one row - for DBMSBenchmarker usually because a query failed somewhere, which removes it from every row; the note under the Per Phase table says which | `benchmarking.md`'s Per Phase table, Query Completion per Phase, and Per Phase (Complete Phases Only) for the phases that still measured every query |
| `{component} contains 0 or NaN in CPU [CPUs]` | Monitoring data for that component/phase | `monitoring.md` |
| `Monitoring metrics missing` | The listed metrics returned no data from Prometheus and were filled with zeros - their values in `monitoring.md` are not measurements. Skipped (not failed) when every gap has an `expected` reason; a warning when the remaining gaps have a `warning` reason (a metric whose series needs activity, e.g. disk I/O, is missing for pods that were scraped) | `monitoring.md`'s Missing Metrics |

A **skipped** test (e.g. monitoring skipped because data was pre-existing, or
a phase shorter than the Prometheus scrape interval) does not invalidate
anything - only a **failed** row does. A **warning** does not invalidate
anything either, but needs judgement: the label says what was not seen (e.g. no
disk I/O of a DBMS component) - plausible for an in-memory DBMS, a reason to
check the setup for one that stores its data on disk.

One skipped test still says something about the numbers:
`Loading measured in this experiment (storage reused, ...)` lists the
configurations whose volume an earlier experiment had already loaded. Reusing
it is deliberate (the experiment did not remove its volumes), so loading was
skipped: their loading times are inherited from that experiment, not measured
here, and enter no loading comparison. Benchmarking metrics stay valid. The
same holds for a repetition whose `loading_inherited` is `True` (it found the
volume of an earlier repetition loaded): its loading times are copies and
enter no loading statistic across repetitions. Check `connections.md`'s
`storage_reused`, `loading_inherited` and `sut_storage_*`.
`Loading measured in this experiment (loading skipped by -sl, ...)` names
configurations whose loading was switched off: the DBMS is not managed by
bexhoma, nothing was loaded and there are no loading times at all; what the
database holds is not known to bexhoma (`loading_deactivated` in
`connections.md`). `Loading measured in this experiment (no loading phase in
this experiment)` is a benchmark that loads no data at all (hardware
benchmarks); there are no loading times to compare.
`Data parameters as requested (unknown, assumed: ...)` names reused volumes
loaded before bexhoma stored DDL and loading values on them: what they hold is
assumed to be what was requested, not verified.
"""

_INTERPRETATION_RULES_MD = """### Interpretation Rules

- **Compare only within this experiment code.** Every table in this report
  describes one controlled run. Do not treat numbers from a different
  `report/` folder (a different experiment code) as directly comparable
  without independently verifying equivalent conditions - cross-code
  comparison is what the `collectors` module is built for, not this report.
- **Start from the first failure, not the sum of failures.** The Failure
  Timeline above lists failures in the order they began and the phase each
  happened in; begin with its first entry. Later failures may be its
  consequences - e.g. after a restart without a data volume, every query
  fails on missing relations - but the timeline only orders them; check the
  evidence before calling one failure the cause of another. For a restart,
  state its reason and what was running when it happened: the round, the
  number of concurrent streams, and the query.
- **Partial results are results.** When some phases failed, the phases that
  completed still measure the system: use them, say which phases they are,
  and report the failed ones as a finding of their own instead of discarding
  the run.
- **Report variance, not just point estimates.** Metric tables are already
  aggregated across parallel pods, but a sweep normally has multiple
  experiment-run/client repetitions. Summarize the range across those
  repetitions rather than citing one row as the only data point.
- **Cite file paths.** Any number stated in an agent's own output must be
  attributed to the specific report file (and ideally row/column) it came
  from - never asserted from memory of an earlier read.
"""

_ENTRY_POINT_MD = (
    "Start here. If the Tests and Health Summary below already answer the "
    "question, no other file needs opening. Only open a tier-2 file when an "
    "actual metric value is needed, and only open a raw file listed in "
    "files.md when that evidence still does not resolve the question."
)

_TIER_TABLE_MD = """### Report Structure

| Tier | Files | Read when |
|---|---|---|
| 1 - Answers | `index.md` (this file) | Always, first |
| 2 - Evidence | linked below, one file per active phase/topic | An actual metric value is needed, or a Tests-table failure needs tracing to its connection/phase |
| 3 - Diagnosis | raw result-folder files, each linked once from [files.md](files.md) and grouped by kind; each tier-2 file's Provenance footer names the groups behind it | Tier 2's aggregated tables do not resolve the question |
"""


def _slugify(name: str) -> str:
    """
    Build a Markdown-heading-anchor-safe slug from a connection name.

    :param name: Connection name, e.g. ``"PostgreSQL-1-1-1-2-1"``.
    :return: Lowercased slug with any non ``[a-z0-9-]`` character collapsed
             to a single hyphen.
    :rtype: str
    """
    return re.sub(r'[^a-z0-9\-]+', '-', name.lower()).strip('-')


def _relmd(target: Path, start: Path) -> str:
    """
    Build a forward-slash relative path suitable for a Markdown link.

    :param target: Absolute path being linked to.
    :param start: Directory the link is written from (``report/``).
    :return: ``os.path.relpath(target, start)``, normalised to ``/`` separators
             so links are correct on Windows too.
    :rtype: str
    """
    return Path(os.path.relpath(target, start=start)).as_posix()


def _group_result_files(result_dir: Path) -> dict[str, list[Path]]:
    """
    Sort every top-level file of the result folder into its
    :data:`_FILE_KINDS` group.

    :param result_dir: The experiment's result folder (one level above ``report/``).
    :return: Map of group anchor to its files, sorted by name, holding only
             the groups that have at least one file, in :data:`_FILE_KINDS`
             order.
    :rtype: dict[str, list[Path]]
    """
    groups: dict[str, list[Path]] = {}
    files = sorted(
        path for path in result_dir.iterdir()
        if path.is_file() and path.name not in _UNLINKED_FILENAMES
    )
    for path in files:
        for anchor, _heading, patterns, _description in _FILE_KINDS:
            if any(fnmatch.fnmatchcase(path.name, pattern) for pattern in patterns):
                groups.setdefault(anchor, []).append(path)
                break
    return {anchor: groups[anchor] for anchor, *_ in _FILE_KINDS if anchor in groups}


def _build_files_md_lines(groups: dict[str, list[Path]], report_dir: Path) -> list[str]:
    """
    Build ``files.md``'s body: one section per file group, with a line saying
    what that kind of file holds, then one link per file.

    This is the only page that links the raw result-folder files, so each
    file is linked exactly once. An agent should never have to open a file
    just to find out what kind it is; the description answers that up front.

    :param groups: Output of :func:`_group_result_files`.
    :param report_dir: The ``report/`` directory the links are written from.
    :return: Markdown lines for the whole file body (excluding frontmatter).
    :rtype: list[str]
    """
    lines = [
        "Every raw file of this result folder, linked once and grouped by kind. "
        "Each tier-2 page's Provenance footer names the groups behind it.",
        "",
    ]
    for anchor, heading, patterns, description in _FILE_KINDS:
        if anchor not in groups:
            continue
        lines.extend([f"<a id=\"{anchor}\"></a>", f"### {heading}", "", f"*{description}*", ""])
        if anchor != "other":
            lines.extend(["Pattern: " + ", ".join(f"`{pattern}`" for pattern in patterns), ""])
        lines.extend(f"- [{path.name}]({_relmd(path, report_dir)})" for path in groups[anchor])
        lines.append("")
    return lines


def _provenance_lines(groups: dict[str, list[Path]], anchors: tuple[str, ...]) -> list[str]:
    """
    Build a tier-2 page's ``### Provenance`` footer: one link per
    ``files.md`` group behind that page, with its file count.

    :param groups: Output of :func:`_group_result_files`.
    :param anchors: The page's group anchors, in display order.
    :return: Markdown lines for the footer, or an empty list when none of the
             groups has a file.
    :rtype: list[str]
    """
    headings = {anchor: heading for anchor, heading, *_ in _FILE_KINDS}
    present = [anchor for anchor in anchors if anchor in groups]
    if not present:
        return []
    lines = ["### Provenance", "", "Raw result-folder files behind this page, listed in files.md:", ""]
    for anchor in present:
        count = len(groups[anchor])
        lines.append(f"- [{headings[anchor]}](files.md#{anchor}): {count} file{'s' if count != 1 else ''}")
    return lines


def _linkify_index(df: pd.DataFrame, connections_index: dict[str, str]) -> pd.DataFrame:
    """
    Rewrite a DataFrame's index into links to ``connections.md`` anchors.

    Returns a copy — the original DataFrame (and the stdout renderer, which
    never sees this function) is unaffected.

    :param df: DataFrame whose index holds connection names.
    :param connections_index: Map of connection name to its ``connections.md`` anchor slug.
    :return: Copy of ``df`` with index values replaced by Markdown links,
             for names present in ``connections_index``; other index values
             are left unchanged.
    :rtype: pandas.DataFrame
    """
    if df is None or df.empty:
        return df
    df = df.copy()
    df.index = [
        f"[{name}](connections.md#{connections_index[str(name)]})" if str(name) in connections_index else name
        for name in df.index
    ]
    return df


def _render_sections(sections: list[Section], connections_index: dict[str, str]) -> list[str]:
    """
    Render a list of top-level :class:`~bexhoma.benchmarks.base.Section`
    objects into Markdown lines.

    :param sections: Top-level sections to render, in display order.
    :param connections_index: Map of connection name to ``connections.md`` anchor slug.
    :return: Markdown lines, one section (and its children) after another.
    :rtype: list[str]
    """
    lines: list[str] = []
    for section in sections:
        _render_section(section, connections_index, lines)
    return lines


def _render_section(section: Section, connections_index: dict[str, str], lines: list[str]) -> None:
    """
    Recursively append one :class:`~bexhoma.benchmarks.base.Section` (and its
    children) to ``lines``.

    :param section: Section to render.
    :param connections_index: Map of connection name to ``connections.md`` anchor slug.
    :param lines: Accumulator list, appended to in place.
    """
    lines.append("")
    lines.append("#" * section.level + " " + section.heading)
    if section.blank_after_heading:
        lines.append("")
    if section.dataframe is not None and not (section.skip_if_empty and section.dataframe.empty):
        df = section.dataframe
        if section.link_connections and connections_index:
            df = _linkify_index(df, connections_index)
        kwargs: dict[str, Any] = {"index": section.index}
        if section.floatfmt is not None:
            kwargs["floatfmt"] = section.floatfmt
        lines.append(df.to_markdown(**kwargs))
    if section.lines:
        lines.extend(section.lines)
    for child in section.children:
        _render_section(child, connections_index, lines)


def _frontmatter(fields: dict) -> str:
    """
    Build a YAML frontmatter block.

    :param fields: Frontmatter key/value pairs.
    :return: ``---\\n<yaml>\\n---\\n`` block.
    :rtype: str
    """
    return "---\n" + yaml.safe_dump(fields, sort_keys=False) + "---\n"


def _count_sut_restarts(result_dir: Path) -> tuple[int, dict[str, str]]:
    """
    Parse ``bexhoma-sut-*-restarts.json`` files into a total count and a
    per-pod breakdown.

    One file exists per (configuration, experiment_run), but the SUT pod
    itself is restarted in place rather than recreated across repeat runs, so
    its k8s ``restartCount`` is cumulative across every run's snapshot, not a
    per-run delta. Taking the max per pod name (rather than summing every
    file) avoids multiplying the same underlying restarts by the number of
    runs; pods from different configurations never share a name, so this
    still aggregates correctly across configurations.

    Same source files ``build_summary_header()`` already reads (and tests via
    ``_record_test(total_restarts == 0, "No SUT container restarts")``); this
    is an independent, read-only re-parse for report purposes, not a second
    source of truth.

    :param result_dir: The experiment's result folder.
    :return: Tuple of the total restart count across all pods, and a dict
             mapping pod name to its restart summary as the run log prints
             it (see :func:`sut_restarts.format_restart_summary`).
    :rtype: tuple[int, dict[str, str]]
    """
    per_pod_total, _ = sut_restarts.read_restart_counts(result_dir)
    return sum(per_pod_total.values()), sut_restarts.read_restart_summaries(result_dir)


def _get_metric_definitions(connections_sorted: list[dict]) -> dict[str, dict]:
    """
    Read metric metadata (title/active/type/aggregation-kind) from the
    connections' ``monitoring.metrics`` blocks.

    Title, type and kind come from the first connection that defines a
    metric. ``active`` is true when any connection has the metric active: it
    can be off for one configuration only (e.g. a Ceph volume metric for a
    ``ramdisk`` configuration in a storage-class sweep), and must still be
    reported for the others.

    Mirrors :meth:`bexhoma.collectors.base.get_metrics`'s field selection, but
    scoped to a single experiment's already-in-memory ``connections_sorted``
    (no second read of ``connections.config``).

    :param connections_sorted: Connection dicts as read by
        ``experiment.build_summary_header()``.
    :return: Map of metric key to its ``title``/``active``/``type``/``metric`` fields.
    :rtype: dict[str, dict]
    """
    definitions: dict[str, dict] = {}
    for conn in connections_sorted:
        for key, metric in (conn.get('monitoring', {}).get('metrics') or {}).items():
            if key in definitions:
                if _metric_is_active(metric) and not _metric_is_active(definitions[key]):
                    definitions[key]['active'] = metric.get('active', True)
                continue
            definitions[key] = {
                'title': metric.get('title', key),
                'active': metric.get('active', True),
                'type': metric.get('type', 'cluster'),
                'metric': metric.get('metric', ''),
            }
    return definitions


def _metric_is_active(metric: dict) -> bool:
    """
    Whether a metric definition is active (``active`` may be a bool or ``'True'``/``'False'``).

    :param metric: A metric definition.
    :rtype: bool
    """
    return str(metric.get('active', True)).strip().lower() != 'false'


def _build_monitoring_sections(
    experiment, evaluator, connections_sorted: list[dict], summary_monitoring_sections: list[Section],
    missing: list[missing_metrics.MissingMetric] | None = None,
) -> list[Section]:
    """
    Build ``monitoring.md``'s content: the curated CPU/RAM tables and the
    curated Application Metrics tables (the sections the summary printed), and
    a Full Metric Catalog appendix covering every configured metric — not just
    the four hardcoded hardware ones or the first five application metrics
    ``show_summary()`` caps at. See the module docstring's "Scope extension"
    rationale.

    The Full Metric Catalog's ``component`` values are internal routing keys
    (e.g. ``benchmarking`` for "Benchmarking phase: SUT deployment", ``loader`` for
    "Loading phase: component loader") that are not self-explanatory on their
    own — so every catalog row and every per-metric subsection heading also
    carries the matching human-readable ``component_title`` from
    ``monitoring_components``, making a metric (e.g. CPU Throttle for the SUT)
    findable by title alone, without needing to know the internal key.

    :param experiment: The owning experiment object.
    :param evaluator: The primary benchmark's evaluator.
    :param connections_sorted: Connection dicts as read by ``build_summary_header()``.
    :param summary_monitoring_sections: The monitoring sections of the summary:
        the CPU/RAM table of a component has the key ``monitoring:<component>``,
        the application metrics the key ``application-metrics``.
    :param missing: Output of :func:`missing_metrics.collect_missing_metrics`;
        listed first, since their missing values (zeros in results before
        DBMSBenchmarker 0.18.0) appear in the tables below.
    :return: The sections to render into ``monitoring.md``.
    :rtype: list[Section]
    """
    if not (experiment.monitoring_active or experiment.cluster.monitor_cluster_active):
        return []
    sections: list[Section] = []
    if missing:
        sections.append(Section(
            heading="Missing Metrics", level=3, index=False,
            dataframe=pd.DataFrame([vars(entry) for entry in missing]),
            lines=["Prometheus returned no data for these queries (in results before DBMSBenchmarker "
                   "0.18.0 they were filled with zeros). Where `expected` is empty, the values are "
                   "missing. Where "
                   f"it names a reason, no data is correct: `{missing_metrics.EXPECTED_DATA_PREEXISTING}` "
                   "means an optional component (the data generator) had nothing to do and exited "
                   f"before the first scrape; `{missing_metrics.EXPECTED_SPARSE}` means the metric "
                   "only has a series while its value is non-zero; "
                   f"`{missing_metrics.EXPECTED_SHORT_PHASE}` means the phase was too short for the "
                   "scrapes it needs, so its CPU is shown as n/a; "
                   f"`{missing_metrics.EXPECTED_SHORT_JOB}` means the same for the pods of a job "
                   "(loader, data generator, benchmarker), which ran only part of the phase. "
                   f"Where `warning` says `{missing_metrics.WARNING_NO_ACTIVITY}`, the metric only has a "
                   "series once the component did something (e.g. disk I/O) and the same pods have CPU "
                   "data: no data is probably correct, which needs judgement (an in-memory DBMS does "
                   "no disk I/O, one that stores its data on disk should). "
                   "`source` is the log that reported "
                   "it (see files.md)."],
        ))
    monitoring_components = experiment.workload.get('monitoring_components', {})
    sections += [section for section in summary_monitoring_sections
                 if section.key and section.key.startswith(MONITORING_KEY_PREFIX)]
    for section in summary_monitoring_sections:
        if section.key == APPLICATION_METRICS_KEY:
            sections += [Section(heading=f"Application Metrics: {table.heading}", level=3,
                                 dataframe=table.dataframe, link_connections=True)
                         for table in section.children]

    metric_defs = _get_metric_definitions(connections_sorted)
    ceph_section = _build_ceph_storage_section(
        evaluator, connections_sorted, metric_defs, monitoring_components)
    if ceph_section is not None:
        sections.append(ceph_section)
    gateway_section = _build_ceph_storage_section(
        evaluator, connections_sorted, metric_defs, monitoring_components,
        metrics=_CEPH_GATEWAY_METRICS, heading="Ceph Object Gateways", description=_CEPH_GATEWAY_DESCRIPTION)
    if gateway_section is not None:
        sections.append(gateway_section)
    catalog_rows = []
    catalog_value_sections = []
    # named like the monitoring columns, unlike a connections.config rewritten by DBMSBenchmarker
    connections_scope = read_connections(evaluator.path) or connections_sorted
    for component, component_title in monitoring_components.items():
        for metric_key, meta in metric_defs.items():
            df = evaluator.get_monitoring_metric(metric=metric_key, component=component)
            if df.empty:
                continue
            aggregated = _aggregate_metric(
                df, meta['metric'], component, scoped_job_connections(connections_scope, component, metric_key))
            df_cleaned = pd.DataFrame(aggregated)
            df_cleaned.columns = [meta['title']]
            df_cleaned = _add_not_applicable(
                df_cleaned, _inactive_connections(connections_sorted, metric_key))
            df_cleaned = df_cleaned.reindex(index=evaluators.natural_sort(df_cleaned.index))
            df_cleaned.index.names = ["DBMS"]
            catalog_rows.append({
                'metric_key': metric_key, 'title': meta['title'], 'type': meta['type'],
                'metric': meta['metric'], 'component': component, 'component_title': component_title,
            })
            catalog_value_sections.append(Section(
                heading=f"{meta['title']} (`{metric_key}`, {component} - {component_title})", level=4,
                dataframe=df_cleaned, link_connections=True,
            ))
    if catalog_rows:
        sections.append(Section(
            heading="Full Metric Catalog", level=3, index=False,
            dataframe=pd.DataFrame(catalog_rows),
            children=catalog_value_sections,
        ))
    return sections


def _aggregate_metric(df: pd.DataFrame, kind: str, component: str, scoped: Iterable[str] = ()) -> pd.Series:
    """
    Reduce one metric's per-scrape values to one value per connection.

    Counters by :func:`bexhoma.monitoring_math.counter_total` (their growth on
    the SUT side, where ``max - min`` would count a dead pod still in the sum),
    ratios by ``max``, everything else by ``mean`` (NaN samples, e.g. a latency
    while the volume is idle, are skipped).

    :param df: One column per connection, one row per Prometheus scrape.
    :param kind: The metric's ``metric`` field (``counter``, ``ratio``, ``gauge``).
    :param component: The monitoring component the values belong to.
    :param scoped: Connections whose job queries select only the job's own pods
        (:func:`bexhoma.monitoring_math.scoped_job_connections`).
    :return: One value per connection, sorted by connection.
    :rtype: pandas.Series
    """
    if kind == 'counter':
        return counter_total(df, component, scoped)
    if kind == 'ratio':
        return df.max().sort_index()
    return df.mean().sort_index()


def _inactive_connections(connections_sorted: list[dict], metric_key: str) -> dict[str, str]:
    """
    Connections that have a metric switched off, with the reason.

    A metric can be off for one configuration only, e.g. a Ceph storage
    metric for a ``ramdisk`` configuration in a storage-class sweep. Such a
    configuration has no values, and the report says so instead of dropping it.

    :param connections_sorted: Connection dicts as read by ``build_summary_header()``.
    :param metric_key: Key of the metric in ``monitoring.metrics``.
    :return: Map of connection name to the reason (the ``storage_monitoring``
        reason unless the metric ``needs`` object storage, else the metric's
        ``inactive_reason``, else ``switched off``).
    :rtype: dict[str, str]
    """
    reasons = {}
    for conn in connections_sorted:
        metric = (conn.get('monitoring', {}).get('metrics') or {}).get(metric_key)
        if metric is None or _metric_is_active(metric):
            continue
        # a metric with a need of its own (object storage) is not off because of the volume
        reason_storage = '' if metric.get('needs') else (conn.get('storage_monitoring') or {}).get('reason')
        reasons[conn['name']] = reason_storage or metric.get('inactive_reason') or 'switched off'
    return reasons


def _add_not_applicable(df: pd.DataFrame, inactive: dict[str, str]) -> pd.DataFrame:
    """
    Add an ``n/a (reason)`` row for each connection that has the metric switched off.

    :param df: One row per connection, the metric's columns.
    :param inactive: Output of :func:`_inactive_connections`.
    :return: ``df`` with the extra rows (object dtype where any were added).
    :rtype: pandas.DataFrame
    """
    missing = {name: reason for name, reason in inactive.items() if name not in df.index}
    if not missing:
        return df
    rows = pd.DataFrame(
        {column: [f"n/a ({reason})" for reason in missing.values()] for column in df.columns},
        index=list(missing))
    return pd.concat([df.astype(object), rows])


#: Metrics shown in ``monitoring.md``'s Ceph Storage tables, in this order:
#: the SUT's own volume, the other volumes in its pool, the whole pool.
_CEPH_STORAGE_METRICS = (
    'ceph_volume_write', 'ceph_volume_write_ops', 'ceph_volume_write_latency',
    'ceph_volume_read', 'ceph_volume_read_ops', 'ceph_volume_read_latency',
    'ceph_others_write_rate', 'ceph_others_write_ops_rate', 'ceph_others_read_ops_rate',
    'ceph_pool_write', 'ceph_pool_write_ops', 'ceph_pool_read', 'ceph_pool_read_ops',
)

_CEPH_STORAGE_DESCRIPTION = (
    "Per phase and configuration: the SUT's own Ceph volume (\"This SUT\"), every other "
    "volume in the same pool (\"Other Volumes\", mean rate over the phase), and the pool as a "
    "whole (\"All Clients\"). The pool is shared and normally busy, so load from other volumes "
    "is the usual operating condition, not a fault; it matters for a comparison when it "
    "differs between the configurations or phases being compared. Other pools on the same "
    "disks are not counted. The Ceph exporter's counters lag the I/O by about 1-2 minutes. "
    "`n/a` means the configuration's storage has no such metric (see `storage_monitoring_reason` "
    "in connections.md).")

#: Metrics shown in ``monitoring.md``'s Ceph Object Gateways tables, in this order.
_CEPH_GATEWAY_METRICS = (
    'ceph_rgw_put', 'ceph_rgw_put_ops', 'ceph_rgw_put_latency',
    'ceph_rgw_get', 'ceph_rgw_get_ops', 'ceph_rgw_get_latency',
)
_CEPH_GATEWAY_DESCRIPTION = (
    "Per phase and configuration with a bucket on Ceph: the load of all object gateways (S3) by all "
    "their clients. Ceph does not count per bucket or user, so this is not the traffic of the SUT "
    "(see Object Storage I/O for that) but the load it shares the gateways with. "
    "`n/a` means the configuration has no bucket on Ceph.")


def _build_ceph_storage_section(
    evaluator, connections_sorted: list[dict], metric_defs: dict[str, dict],
    monitoring_components: dict[str, str], metrics: tuple = _CEPH_STORAGE_METRICS,
    heading: str = "Ceph Storage", description: str = _CEPH_STORAGE_DESCRIPTION,
) -> Section | None:
    """
    Build ``monitoring.md``'s Ceph Storage section (or, with other metrics, the
    one of the Ceph object gateways): per SUT component (loading
    and benchmarking phase), one row per configuration with its own volume, the
    other volumes in its pool, and the pool as a whole. Descriptive only -- no
    check reads it.

    :param evaluator: The primary benchmark's evaluator.
    :param connections_sorted: Connection dicts as read by ``build_summary_header()``.
    :param metric_defs: Output of :func:`_get_metric_definitions`.
    :param monitoring_components: Component key to title.
    :param metrics: Metric keys, in the order of the columns.
    :param heading: Heading of the section.
    :param description: Text below the heading.
    :return: The section, or ``None`` when no Ceph storage metric was collected.
    :rtype: Section | None
    """
    keys = [key for key in metrics
            if key in metric_defs and _metric_is_active(metric_defs[key])]
    if not keys:
        return None
    children = []
    for component, component_title in monitoring_components.items():
        if not component.endswith(('loading', 'benchmarking')):
            # the Ceph metrics describe the SUT's volume; a client component would repeat the SUT's numbers
            continue
        columns = []
        for key in keys:
            df = evaluator.get_monitoring_metric(metric=key, component=component)
            if df.empty:
                continue
            column = pd.DataFrame(_aggregate_metric(df, metric_defs[key]['metric'], component))
            column.columns = [metric_defs[key]['title']]
            columns.append(_add_not_applicable(column, _inactive_connections(connections_sorted, key)))
        if not columns:
            continue
        df_storage = pd.concat(columns, axis=1)
        df_storage = df_storage.apply(
            lambda column: column.map(lambda value: round(value, 2) if isinstance(value, float) else value))
        df_storage = df_storage.reindex(index=evaluators.natural_sort(df_storage.index))
        df_storage.index.names = ["DBMS"]
        children.append(Section(heading=component_title, level=4, dataframe=df_storage, link_connections=True))
    if not children:
        return None
    return Section(
        heading=heading, level=3, children=children, lines=[description],
    )


def _build_monitoring_summary_lines(monitoring_sections: list[Section]) -> list[str]:
    """
    Build a brief ``### Monitoring`` block for ``index.md``: one bullet per
    curated CPU/RAM component table in ``monitoring.md``, showing its peak
    CPU/RAM across all phases.

    Not a re-fetch: aggregates the same top-level ``Section`` dataframes
    :func:`_build_monitoring_sections` already built for ``monitoring.md``.
    A section counts as a curated hardware table (as opposed to an
    Application Metrics table or the Full Metric Catalog appendix) when its
    key starts with ``monitoring:`` and its dataframe carries both a
    ``Max CPU`` and a ``Max RAM [Gb]`` column.

    :param monitoring_sections: The sections built by
        :func:`_build_monitoring_sections`.
    :return: Markdown lines for the ``### Monitoring`` block, or an empty
             list when no curated hardware section is present (monitoring
             not active, or no data collected).
    :rtype: list[str]
    """
    peaks = [
        (section.heading, section.dataframe['Max CPU'].max(), section.dataframe['Max RAM [Gb]'].max())
        for section in monitoring_sections
        if section.key and section.key.startswith(MONITORING_KEY_PREFIX)
        and section.dataframe is not None and not section.dataframe.empty
        and 'Max CPU' in section.dataframe.columns and 'Max RAM [Gb]' in section.dataframe.columns
    ]
    if not peaks:
        return []
    lines = [
        "### Monitoring", "",
        "Peak CPU/RAM per monitored component, across all phases - see "
        "[monitoring.md](monitoring.md) for per-phase detail and the full metric catalog.",
        "",
    ]
    lines.extend(
        f"- {heading}: {max_cpu:.2f} CPUs, {max_ram:.2f} Gb RAM (peak)"
        for heading, max_cpu, max_ram in peaks
    )
    return lines


def _build_workload_identity_lines(workload: dict, code: str) -> list[str]:
    """
    Build the ``### Workload`` block for ``index.md`` from the same data
    ``build_summary_header()`` already reads (minus its per-connection loop,
    which ``connections.md`` covers instead).

    :param workload: The experiment's workload dict (``queries.config``).
    :param code: Experiment code.
    :return: Markdown lines for the Workload identity block.
    :rtype: list[str]
    """
    lines = ["### Workload", "", workload.get('name', ''), "", f"* Type: {workload.get('type', '')}"]
    if 'duration' in workload:
        lines.append(f"* Duration: {workload['duration']}s")
    lines.append(f"* Code: {code}")
    if workload.get('intro'):
        lines.append(f"* {workload['intro']}")
    if workload.get('info'):
        lines.append(f"* {workload['info'].replace(chr(10), chr(10) + '  * ')}")
    if workload.get('workflow_errors'):
        for error, messages in workload['workflow_errors'].items():
            lines.append(f"* Error: {error}")
            for message in messages:
                lines.append(f"  * {message}")
    return lines


def _build_tests_lines(test_results: list[tuple]) -> list[str]:
    """
    Render ``experiment._test_results`` as a Markdown table.

    :param test_results: List of ``(passed, label)`` tuples; ``passed`` is
        ``True``/``False``/``None``/:data:`bexhoma.test_status.WARNING` (see :mod:`bexhoma.test_status`).
    :return: Markdown lines for the ``### Tests`` table.
    :rtype: list[str]
    """
    lines = ["### Tests", "", "| status | label |", "|---|---|"]
    for passed, label in test_results:
        lines.append(f"| {test_status.status_of(passed)} | {label} |")
    return lines


def _build_health_summary_lines(
    total_restarts: int, extra_context: dict, restart_details: list[sut_restarts.RestartDetail] | None = None,
    missing: list[missing_metrics.MissingMetric] | None = None,
) -> list[str]:
    """
    Build the terse ``### Health Summary`` block: one status line per
    concern, "none" in the clean case, a link to the tier-2 file with the
    full detail only when non-zero. Never embeds the full detail itself.

    :param total_restarts: Total SUT container restart count across all pods.
    :param extra_context: The ``extra_context`` dict returned by
        ``_show_extra_sections()``; carries ``num_errors``/``num_warnings``
        only for DBMSBenchmarker-family benchmarks.
    :param restart_details: Output of
        :func:`sut_restarts.collect_restart_details`; adds the termination
        reasons and the lost-data count to the restart line.
    :param missing: Output of :func:`missing_metrics.collect_missing_metrics`,
        or ``None`` when monitoring was not active (no line then).
    :return: Markdown lines for the Health Summary block.
    :rtype: list[str]
    """
    lines = ["### Health Summary", ""]
    if total_restarts == 0:
        lines.append("- SUT container restarts: none")
    else:
        line = f"- SUT container restarts: {total_restarts}"
        if restart_details:
            reasons = sut_restarts.summarize_reasons(restart_details)
            line += " (" + ", ".join(f"{reason}: {count}" for reason, count in reasons.items()) + ")"
            lost = sum(1 for d in restart_details if d.data_volume is False)
            if lost:
                line += (f"; {lost} without a data volume - the database restarted empty, so every "
                         "later query of that configuration is invalid")
        lines.append(line + " - see [connections.md](connections.md) for per-pod detail")
    if 'num_errors' in extra_context:
        num_errors = extra_context['num_errors']
        num_warnings = extra_context.get('num_warnings', 0)
        if num_errors == 0:
            lines.append("- SQL errors: none")
        else:
            lines.append(f"- SQL errors: {num_errors} - see [benchmarking.md](benchmarking.md)'s Errors subsection for the affected queries")
        if num_warnings == 0:
            lines.append("- SQL warnings: none")
        else:
            lines.append(f"- SQL warnings: {num_warnings} - see [benchmarking.md](benchmarking.md)'s Warnings subsection for the affected queries")
    if 'phases_total' in extra_context:
        complete, total = extra_context['phases_complete'], extra_context['phases_total']
        line = f"- Phases in which every pod completed every query: {complete} of {total}"
        if complete < total:
            line += (" - see [benchmarking.md](benchmarking.md)'s Query Completion per Phase, and its "
                     "Per Phase (Complete Phases Only) for their metrics")
        lines.append(line)
    if missing is not None:
        unexpected = [entry for entry in missing if not entry.expected and not entry.warning]
        expected = [entry for entry in missing if entry.expected]
        warned = [entry for entry in missing if entry.warning]
        if not unexpected:
            lines.append("- Missing monitoring metrics: none")
        else:
            titles = sorted({entry.title for entry in unexpected})
            lines.append(f"- Missing monitoring metrics: {len(unexpected)} ({', '.join(titles)}) - no data, "
                         "see [monitoring.md](monitoring.md)'s Missing Metrics")
        if expected:
            gap_reasons = "; ".join(sorted({entry.expected for entry in expected}))
            lines.append(f"- Expected monitoring gaps: {len(expected)} ({gap_reasons}) - no data is correct, "
                         "see [monitoring.md](monitoring.md)'s Missing Metrics")
        if warned:
            titles = sorted({f"{entry.title} of {entry.component}" for entry in warned})
            lines.append(f"- Monitoring gaps that need judgement: {len(warned)} ({', '.join(titles)}) - "
                         f"{missing_metrics.WARNING_NO_ACTIVITY}, see [monitoring.md](monitoring.md)'s Missing Metrics")
    return lines


def _connections_index(df_connections: pd.DataFrame) -> dict[str, str]:
    """
    Build the connection-name-to-anchor-slug map shared by the linkification
    pass and ``connections.md``'s own anchors, from a single data pull.

    :param df_connections: Output of ``evaluator.get_connections_of_experiment()``.
    :return: Map of connection name (the ``connection`` column's value, not
             the code-prefixed DataFrame index) to its ``connections.md``
             anchor slug.
    :rtype: dict[str, str]
    """
    if df_connections.empty or 'connection' not in df_connections.columns:
        return {}
    return {str(name): _slugify(str(name)) for name in df_connections['connection']}


def _build_connections_md_lines(
    df_connections: pd.DataFrame, result_dir: Path, report_dir: Path, restarts_per_pod: dict[str, str],
    restart_details: list[sut_restarts.RestartDetail] | None = None,
) -> list[str]:
    """
    Build ``connections.md``'s body: the SUT container restarts, then one
    subsection per row of ``df_connections`` with its own parameter columns.

    A sweep repeats most parameters on every connection, so a parameter with
    the same value on every connection is listed once under ``### Shared by
    All Connections``, one shared by every connection of a configuration once
    under that configuration's ``###`` heading, and each connection's
    ``####`` subsection lists only the rest and links both.

    Raw files are not linked per connection: ``files.md`` lists each one
    once, and the caller appends a Provenance footer naming its groups. Only
    a restart line links its describe log, as the evidence for its reason.

    :param df_connections: Output of ``evaluator.get_connections_of_experiment()``.
    :param result_dir: The experiment's result folder.
    :param report_dir: The ``report/`` directory.
    :param restarts_per_pod: Pod name to restart summary (``0``, or the total
        with a per-container breakdown), from
        :func:`_count_sut_restarts`.
    :param restart_details: Output of
        :func:`sut_restarts.collect_restart_details`; one nested line per
        restarted container with its reason, finish time and data volume.
    :return: Markdown lines for the whole file body (excluding frontmatter).
    :rtype: list[str]
    """
    lines: list[str] = []
    if restarts_per_pod:
        lines.append("### SUT Container Restarts")
        lines.append("")
        for pod, counts in sorted(restarts_per_pod.items()):
            lines.append(f"* {pod}: {counts}")
            for detail in restart_details or []:
                if detail.pod != pod:
                    continue
                line = f"  * {sut_restarts.format_detail(detail)}"
                if detail.describe_file:
                    line += f" ([{detail.describe_file}]({_relmd(result_dir / detail.describe_file, report_dir)}))"
                if detail.previous_log:
                    line += (f"; log of the crashed instance: [{detail.previous_log}]"
                             f"({_relmd(result_dir / detail.previous_log, report_dir)})")
                lines.append(line)
        lines.append("")
    by_configuration: dict[str, list[tuple[str, dict[str, str]]]] = {}
    for _connection_id, row in df_connections.iterrows():
        name = str(row.get('connection', _connection_id))
        parameters: dict[str, str] = {}
        for column, value in row.items():
            if column == 'connection' or value is None:
                continue
            if isinstance(value, float) and pd.isna(value):
                continue
            if str(value) == '':
                continue
            parameters[str(column)] = str(value)
        by_configuration.setdefault(str(row.get('configuration', '')), []).append((name, parameters))
    shared = _shared_parameters([p for members in by_configuration.values() for _, p in members])
    if shared:
        lines.extend(["<a id=\"shared\"></a>", "### Shared by All Connections", "",
                      "*Identical for every connection below, so listed once here.*", ""])
        lines.extend(f"* {column}: {value}" for column, value in shared.items())
        lines.append("")
    for configuration, members in by_configuration.items():
        configuration_shared = {
            column: value for column, value in _shared_parameters([p for _, p in members]).items()
            if column not in shared
        }
        configuration_slug = "shared-" + _slugify(configuration)
        if configuration:
            lines.extend([f"<a id=\"{configuration_slug}\"></a>", f"### {configuration}", ""])
        if configuration_shared:
            lines.extend([f"*Identical for every {configuration} connection below.*", ""])
            lines.extend(f"* {column}: {value}" for column, value in configuration_shared.items())
            lines.append("")
        also = []
        if configuration_shared:
            also.append(f"[{configuration}](#{configuration_slug})")
        if shared:
            also.append("[Shared by All Connections](#shared)")
        for name, parameters in members:
            lines.append(f"#### {name}")
            lines.append("")
            lines.append(f"<a id=\"{_slugify(name)}\"></a>")
            if also:
                lines.append(f"*Plus the parameters under {' and '.join(also)}.*")
            lines.extend(
                f"* {column}: {value}" for column, value in parameters.items()
                if column not in shared and column not in configuration_shared
            )
            lines.append("")
    return lines


def _shared_parameters(parameter_sets: list[dict[str, str]]) -> dict[str, str]:
    """
    Return the parameters that every one of several connections carries with
    the same value.

    :param parameter_sets: One parameter dict per connection.
    :return: The common parameters, in the first connection's order; empty
             for fewer than two connections, where nothing is repeated.
    :rtype: dict[str, str]
    """
    if len(parameter_sets) < 2:
        return {}
    first, *rest = parameter_sets
    return {
        column: value for column, value in first.items()
        if all(other.get(column) == value for other in rest)
    }


def write_markdown_report(
    experiment,
    benchmark,
    workflow_section: Section | None,
    loading_section: Section | None,
    benchmarking_section: Section | None,
    extra_sections: list[Section],
    explain_section: Section | None,
    key_metrics_section: Section | None,
    connections_sorted: list[dict],
    monitoring_sections: list[Section],
    extra_context: dict,
    df_connections: pd.DataFrame,
) -> None:
    """
    Write the tiered Markdown report (``report/index.md`` + detail files) to
    the experiment's result folder.

    Called from :meth:`~bexhoma.benchmarks.base.Benchmark.show_summary` when
    ``write_report=True``, using the exact same :class:`~bexhoma.benchmarks.base.Section`
    trees and data that were just rendered to stdout — nothing here re-fetches
    evaluator data that the caller already has, except the Full Metric
    Catalog appendix (see :func:`_build_monitoring_sections`), which is
    genuinely new data ``show_summary()`` never computes at all. The
    summary's sections were built before the result folder was cleaned up.

    :param experiment: The owning experiment object.
    :param benchmark: The primary benchmark (``self`` from ``show_summary()``);
        used for ``benchmark.evaluator.path``, the same result-folder path
        every evaluator method already resolves from.
    :param workflow_section: The ``Workflow`` section, or ``None`` when
        benchmarking was not active.
    :param loading_section: The ``Loading`` section, or ``None`` when loading
        was not active or produced no data.
    :param benchmarking_section: The ``Benchmarking`` section, or ``None`` when
        benchmarking was not active.
    :param extra_sections: Secondary-benchmark and Latency/Errors/Warnings
        sections (``Summary.extra``).
    :param explain_section: The full per-query/per-connection ``EXPLAIN`` dump
        from ``_show_extra_sections()``, or ``None`` when nothing was captured
        (``-se``/``--store-explain`` not used). Report-only, like
        ``key_metrics_section`` below: rendered into ``benchmarking.md``,
        never printed to stdout — ``show_summary()`` only shows a pass/fail/
        skipped Tests-table row for it.
    :param key_metrics_section: The benchmark-type-specific ``Key Metrics``
        section from ``benchmark._build_key_metrics_section()`` (the headline
        numbers of that benchmark) — the same columns that benchmark's evaluator already
        tests via ``record_tests()``. Report-only: rendered into ``index.md``,
        never printed to stdout. ``None`` when this benchmark type defines no
        headline metric, or benchmarking was not active.
    :param connections_sorted: Connection dicts as read by ``build_summary_header()``.
    :param monitoring_sections: The monitoring sections of the summary, from
        ``build_summary_monitoring()`` and the ``Application Metrics`` section.
    :param extra_context: Extra context dict from ``_show_extra_sections()``
        (carries ``num_errors``/``num_warnings`` for DBMSBenchmarker-family
        benchmarks).
    :param df_connections: Output of ``evaluator.get_connections_of_experiment()``,
        or an empty DataFrame when benchmarking was not active.
    """
    result_dir = Path(benchmark.evaluator.path)
    report_dir = result_dir / "report"
    report_dir.mkdir(parents=True, exist_ok=True)
    # status of every expected metric, as the summary's test saw it (before the -rp cleanup)
    expected_result = getattr(experiment, '_expected_metrics_result', None)
    if expected_result is not None and expected_result.rows:
        expected_metrics.write_check(report_dir / "metrics-check.csv", expected_result)

    connections_index = _connections_index(df_connections)
    written_sections: list[dict] = []

    groups = _group_result_files(result_dir)

    if workflow_section is not None:
        _write_tier2_file(
            report_dir, "workflow.md", "workflow", "Actual vs. planned experiment workflow.",
            [workflow_section], connections_index,
            _provenance_lines(groups, ("inputs", "plans", "manifests", "sut-describe", "pod-describe", "job-describe")),
        )
        written_sections.append({"title": "Workflow", "file": "workflow.md", "description": "Actual vs. planned workflow (per configuration/run/client)."})

    if loading_section is not None:
        _write_tier2_file(
            report_dir, "loading.md", "loading", "Data-loading phase results.",
            [loading_section], connections_index,
            _provenance_lines(groups, ("loading-scripts", "loading-output", "loading-pods")),
        )
        written_sections.append({"title": "Loading", "file": "loading.md", "description": "Per-connection and per-run loading throughput/timing."})

    if benchmarking_section is not None or extra_sections or explain_section is not None:
        benchmarking_all = ([benchmarking_section] if benchmarking_section is not None else []) + extra_sections
        if explain_section is not None:
            benchmarking_all = benchmarking_all + [explain_section]
        _write_tier2_file(
            report_dir, "benchmarking.md", "benchmarking",
            "Benchmarking phase results, including any secondary (co-running) benchmarks.",
            benchmarking_all, connections_index,
            _provenance_lines(groups, ("benchmarker", "configs", "reset-output")),
        )
        written_sections.append({"title": "Benchmarking", "file": "benchmarking.md", "description": "Per-connection/per-phase benchmarking results, query completion per phase and metrics of the complete phases (DBMSBenchmarker), secondary-benchmark sections, latency, errors, warnings, EXPLAIN (when captured via -se/--store-explain)."})

    missing = None
    if experiment.monitoring_active or experiment.cluster.monitor_cluster_active:
        missing = missing_metrics.collect_missing_metrics(
            result_dir, experiment.workload.get('optional_monitoring_components', []),
            scrape_interval=experiment.scrape_interval())
    report_monitoring_sections = _build_monitoring_sections(
        experiment, benchmark.evaluator, connections_sorted, monitoring_sections, missing,
    )
    monitoring_summary_lines = _build_monitoring_summary_lines(report_monitoring_sections)
    if report_monitoring_sections:
        _write_tier2_file(
            report_dir, "monitoring.md", "monitoring",
            "SUT CPU/RAM/application monitoring, and the full catalog of every collected metric.",
            report_monitoring_sections, connections_index,
            _provenance_lines(groups, ("monitoring", "metrics-fetch", "metrics-expected")),
        )
        written_sections.append({"title": "Monitoring", "file": "monitoring.md", "description": "CPU/RAM/application metrics, Ceph storage when the SUT's volume is on Ceph, plus the full metric catalog (all configured Prometheus metrics, not just the curated few)."})

    total_restarts, restarts_per_pod = _count_sut_restarts(result_dir)
    restart_details = sut_restarts.collect_restart_details(result_dir)
    if not df_connections.empty:
        connections_lines = _build_connections_md_lines(
            df_connections, result_dir, report_dir, restarts_per_pod, restart_details,
        )
        connections_lines += _provenance_lines(
            groups, ("configs", "benchmarker", "sut-logs", "sut-describe", "sut-restarts", "monitoring"),
        )
        _write_file(report_dir / "connections.md", _frontmatter({
            "schema_version": SCHEMA_VERSION, "section": "connections", "parent": "index.md",
        }) + "\n".join(connections_lines).strip("\n") + "\n")
        written_sections.append({"title": "Connections", "file": "connections.md", "description": "One subsection per connection/pod: its own parameters, plus SUT container restart detail."})

    _write_file(report_dir / "files.md", _frontmatter({
        "schema_version": SCHEMA_VERSION, "section": "files", "parent": "index.md",
    }) + "\n".join(_build_files_md_lines(groups, report_dir)).strip("\n") + "\n")

    key_metrics_lines: list[str] = []
    if key_metrics_section is not None:
        key_metrics_lines = _render_sections([key_metrics_section], connections_index)

    timeline_lines = failure_timeline.build_timeline_lines(
        failure_timeline.restart_events(restart_details) + list(extra_context.get('failure_events', [])),
        df_connections, extra_context.get('phase_windows'),
    )

    _write_index_md(
        report_dir, experiment, total_restarts, extra_context, written_sections,
        key_metrics_lines, monitoring_summary_lines, restart_details, missing, timeline_lines,
    )


def _write_tier2_file(
    report_dir: Path, filename: str, section_tag: str, description: str,
    sections: list[Section], connections_index: dict[str, str], provenance_lines: list[str],
) -> None:
    """
    Render a list of top-level sections into one tier-2 Markdown file, with
    frontmatter and a ``### Provenance`` footer.

    :param report_dir: The ``report/`` directory.
    :param filename: Output filename, e.g. ``"workflow.md"``.
    :param section_tag: Frontmatter ``section`` value.
    :param description: One-line description, unused in the file body itself
        (surfaced from ``index.md``'s section links instead) — kept as a
        parameter for callers to pass consistently.
    :param sections: Top-level sections to render.
    :param connections_index: Map of connection name to ``connections.md`` anchor slug.
    :param provenance_lines: The ``### Provenance`` footer from
        :func:`_provenance_lines`, or an empty list for none.
    """
    del description  # documented for callers; not rendered into the file body itself
    body_lines = _render_sections(sections, connections_index)
    text = _frontmatter({
        "schema_version": SCHEMA_VERSION, "section": section_tag, "parent": "index.md",
    })
    text += "\n".join(body_lines).strip("\n") + "\n"
    if provenance_lines:
        text += "\n" + "\n".join(provenance_lines).strip("\n") + "\n"
    _write_file(report_dir / filename, text)


def _write_file(path: Path, text: str) -> None:
    """
    Write ``text`` to ``path``, overwriting any previous report from an
    earlier ``-rp`` run of the same experiment.

    :param path: Destination file path.
    :param text: File content.
    """
    with open(path, "w", encoding="utf-8") as handle:
        handle.write(text)


def _write_index_md(
    report_dir: Path, experiment, total_restarts: int, extra_context: dict, written_sections: list[dict],
    key_metrics_lines: list[str], monitoring_summary_lines: list[str],
    restart_details: list[sut_restarts.RestartDetail] | None = None,
    missing: list[missing_metrics.MissingMetric] | None = None,
    timeline_lines: list[str] | None = None,
) -> None:
    """
    Write ``index.md`` — the tier-1 entry point.

    Content, in order: frontmatter; Workload identity; entry-point
    instruction; Report Structure (tier table); Naming Conventions;
    Validity-First Rules; ``### Tests``; Key Metrics; Monitoring (brief);
    Health Summary; Failure Timeline; Interpretation Rules; links to
    whichever tier-2 files were actually written.

    The frontmatter's ``bexhoma_version`` is the installed
    ``bexhoma.__version__`` at *report-generation* time, not necessarily the
    version that executed the run -- ``-rp``/``--report`` can be applied later
    via ``bexhoma summary -e <code> -rp`` against an older result folder,
    after an upgrade. For the version that actually submitted the workflow's
    manifests, see ``provenance.workflow``'s rendered ``*.yml`` image tags
    (``BEXHOMA_PACKAGE_VERSION`` substituted in, per contract_result.yml's
    ``versions`` block) -- that one is fixed at submission time and can't
    drift on a later report regeneration.

    :param report_dir: The ``report/`` directory.
    :param experiment: The owning experiment object.
    :param total_restarts: Total SUT container restart count, from
        :func:`_count_sut_restarts`.
    :param extra_context: Extra context dict from ``_show_extra_sections()``.
    :param written_sections: List of ``{"title", "file", "description"}``
        dicts, one per tier-2 file actually written by
        :func:`write_markdown_report` — this, not a hand-written constant,
        is what the frontmatter's ``sections`` field and the body's link list
        are both built from.
    :param key_metrics_lines: Pre-rendered Markdown lines for the benchmark's
        headline performance metric(s) (see
        ``benchmark._build_key_metrics_section()``), or empty when this
        benchmark type defines none.
    :param monitoring_summary_lines: Pre-rendered Markdown lines for the
        brief ``### Monitoring`` block (see
        :func:`_build_monitoring_summary_lines`), or empty when monitoring
        was not active or collected no data.
    :param restart_details: Output of
        :func:`sut_restarts.collect_restart_details`, forwarded to the
        Health Summary.
    :param missing: Missing monitoring metrics, forwarded to the Health
        Summary; ``None`` when monitoring was not active.
    :param timeline_lines: Pre-rendered ``### Failure Timeline`` block (see
        :func:`failure_timeline.build_timeline_lines`), or ``None`` for none.
    """
    counts = test_status.count_statuses(experiment._test_results)
    frontmatter = _frontmatter({
        "schema_version": SCHEMA_VERSION,
        "bexhoma_version": _BEXHOMA_VERSION,
        "experiment_code": experiment.code,
        "workload_type": experiment.workload.get('type', ''),
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "benchmarking_active": experiment.benchmarking_is_active(),
        "loading_active": experiment.loading_is_active(),
        "overall_status": counts,
        "sections": [{"title": s["title"], "file": s["file"]} for s in written_sections],
    })
    lines: list[str] = []
    lines.extend(_build_workload_identity_lines(experiment.workload, experiment.code))
    lines.append("")
    lines.append(_ENTRY_POINT_MD)
    lines.append("")
    lines.append(_TIER_TABLE_MD)
    lines.append(_NAMING_CONVENTIONS_MD)
    lines.append(_VALIDITY_RULES_MD)
    lines.extend(_build_tests_lines(experiment._test_results))
    if key_metrics_lines:
        lines.append("")
        lines.extend(key_metrics_lines)
    if monitoring_summary_lines:
        lines.append("")
        lines.extend(monitoring_summary_lines)
    lines.append("")
    lines.extend(_build_health_summary_lines(total_restarts, extra_context, restart_details, missing))
    lines.append("")
    if timeline_lines:
        lines.extend(timeline_lines)
        lines.append("")
    lines.append(_INTERPRETATION_RULES_MD)
    if written_sections:
        lines.append("### Sections")
        lines.append("")
        for section in written_sections:
            lines.append(f"* [{section['title']}]({section['file']}) - {section['description']}")
    text = frontmatter + "\n".join(lines).strip("\n") + "\n"
    _write_file(report_dir / "index.md", text)


class ReportExporter(Exporter):
    """
    The tiered Markdown report (``report/index.md`` + detail files), ``-ex report`` or ``-rp``.

    Describes the cleaned-up result folder: ``files.md`` lists the files that remain.
    """
    name = "report"
    needs_clean_folder = True

    def export(self, summary, experiment) -> None:
        """
        Write the report from the sections of the summary.

        :param summary: The summary, built and tested; the result folder is cleaned up.
        :param experiment: The experiment the summary belongs to.
        """
        write_markdown_report(
            experiment=experiment,
            benchmark=summary.benchmark,
            workflow_section=summary.workflow,
            loading_section=summary.loading,
            benchmarking_section=summary.benchmarking,
            extra_sections=summary.extra,
            explain_section=summary.explain,
            key_metrics_section=summary.key_metrics,
            connections_sorted=summary.connections_sorted,
            monitoring_sections=summary.monitoring_all,
            extra_context=summary.extra_context,
            df_connections=summary.df_connections,
        )
