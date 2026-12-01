"""
Detection of monitoring metrics that Prometheus did not return.

DBMSBenchmarker's ``monitor.metrics.getMetrics()`` does not fail when a
Prometheus query comes back empty: it logs
``ERROR:dbmsbenchmarker.monitor:Metrics missing for <title> (<query>)[ for connection <c>]: <url>``
(before 0.19.0 with the prefix ``ERROR:root:``; the messages are searched in the line, so both match)
and stores NaN for every step of the window (DBMSBenchmarker before 0.18.0
stored a series of zeros, which then reads like a measured idle component).
A failed request is logged as ``Caught an error fetching`` and writes no file
(before 0.18.0: zeros). Only a metric marked ``sparse`` is 0 again, when
:meth:`bexhoma.evaluators.logger.LogEvaluator.get_monitoring_metric` reads it. The logs of the fetching processes are in the result folder:

* ``bexhoma-metrics-{connection}-{component_type}.log`` — output of
  ``metrics.py`` in the dashboard pod, written by
  :meth:`bexhoma.configurations.metrics.MetricsCollector.fetch`. This is the
  only source for current runs.
* ``bexhoma-benchmarker-*.log`` — the DBMSBenchmarker pod log. Only results
  from before ``-mps`` was dropped from ``benchmarker.sh`` contain gaps here,
  from the pod fetching per-stream metrics itself; they are still read so
  those results evaluate the same.

In such older results both processes may fetch the same metric for the same
connection, so a gap is reported once. Some gaps are expected and carry the reason in
``expected``: an optional component whose data was pre-existing (the data
generator then exits before the first scrape, so its CPU utilization is missing
too; a generator with CPU data ran, e.g. with ``-xrd``, and its gaps are judged
like those of any component), and a metric that
``cluster.config`` marks ``sparse`` because its series only exists while the
value is non-zero (e.g. backends waiting on locks, or CPU throttling of a
container without a CPU limit), so no data means 0. ``sparse_components``
marks a metric sparse only for the listed component types (e.g. the
filesystem I/O of client containers that may never touch disk). A gap in a
fetch whose window is shorter than the component needs at the cluster's
scrape interval (:func:`bexhoma.monitoring_math.min_measurable_window`) is
expected too: no scrape may have landed inside it. For a job (loader, data
generator, benchmarker) the time its pods ran counts when it is shorter than
the window (:func:`bexhoma.monitoring_math.job_lifetime`): the loading window
also holds schema, index and waiting for the loader pods.

Some gaps need judgement and carry the reason in ``warning`` instead: a metric
that ``cluster.config`` marks ``activity_dependent`` has a series only once the
component did something, e.g. the filesystem I/O of a container (cAdvisor reports a
device only after I/O on it). Its gap is a warning, not a failure, when the metric
that ``activity_dependent`` names (CPU utilization) has data for the same connection
and component: the pods were scraped, they just did no disk I/O. That is plausible
for an in-memory DBMS and suspicious for one that stores its data on disk. When the
reference metric is missing too, the pods were not scraped and the gap stays a failure.

Authors: Patrick K. Erdelt
Copyright (C) 2026 Patrick K. Erdelt
SPDX-License-Identifier: AGPL-3.0-or-later
See LICENSE for details.
"""
from __future__ import annotations

import ast
import re
from dataclasses import dataclass, replace
from pathlib import Path
from typing import Iterable

from .monitoring_math import job_lifetime, min_measurable_window, read_connections, scoped_job_connections

__all__ = [
    "MissingMetric", "parse_missing_metrics", "collect_missing_metrics", "fetch_log_name",
    "fetch_window", "EXPECTED_DATA_PREEXISTING", "EXPECTED_SPARSE", "EXPECTED_SHORT_PHASE",
    "EXPECTED_SHORT_JOB", "WARNING_NO_ACTIVITY",
]

#: Log files that can carry the message, relative to the result folder.
_LOG_PATTERNS = ("bexhoma-metrics-*.log", "bexhoma-benchmarker-*.log")

_MARKER = re.compile(r"Metrics missing for (?P<label>.+?)(?:: \S*)?$")
#: ``_getMetrics()`` catches an exception of the request (Prometheus unreachable, HTTP
#: error, no JSON) and logs this line instead; it writes no file (zeros before 0.18.0).
#: The label ends with the query's ``)`` or with ``for connection <c>``, the error follows.
_ERROR_MARKER = re.compile(r"Caught an error fetching (?P<label>.+?(?:\)| for connection \S+)): ")
_CONNECTION = re.compile(r"^(?P<label>.*) for connection (?P<connection>\S+)$")
_FETCH_LOG = re.compile(r"^bexhoma-metrics-.+-(?P<component>[^-]+)\.log$")
#: Printed by ``metrics.py`` once per fetch: the phase window without ``extend``.
_WINDOW = re.compile(r"^Interval length (?P<seconds>-?\d+)s\s*$", re.MULTILINE)

#: ``expected`` reason for a gap in an optional component (e.g. the data generator).
EXPECTED_DATA_PREEXISTING = "data pre-existing"
#: ``expected`` reason for a gap in a metric ``cluster.config`` marks ``sparse``.
EXPECTED_SPARSE = "series exists only while non-zero"
#: ``expected`` reason for a gap in a fetch whose window is too short to hold a scrape.
EXPECTED_SHORT_PHASE = "phase shorter than scrape interval"
#: ``expected`` reason for a gap of a job whose pods ran too short to be scraped.
EXPECTED_SHORT_JOB = "job pods ran shorter than scrape interval"
#: ``warning`` reason for a gap in an ``activity_dependent`` metric of pods that were scraped.
WARNING_NO_ACTIVITY = "no activity seen, the pods were scraped"


@dataclass(frozen=True)
class MissingMetric:
    """One metric query that returned no data, as logged by DBMSBenchmarker.

    ``component`` is the monitoring component type the log reports on
    (``benchmarking`` for a DBMSBenchmarker pod log). ``expected`` names why the gap is
    harmless, ``warning`` why it may be harmless (it needs judgement); both are empty
    when the missing values hide a real gap.
    """

    source: str
    title: str
    connection: str = ""
    query: str = ""
    component: str = ""
    expected: str = ""
    warning: str = ""
    #: The request failed (``Caught an error fetching``): never expected, never a warning.
    failed: bool = False


def _component_of(source: str) -> str:
    """Monitoring component type a log reports on.

    A dashboard-pod fetch log names it (``bexhoma-metrics-{connection}-{component}.log``);
    a DBMSBenchmarker pod fetches its per-stream metrics during benchmarking.
    Anything else (e.g. a parsed text without a file) has none.
    """
    if match := _FETCH_LOG.match(source):
        return match.group("component")
    if source.startswith("bexhoma-benchmarker-"):
        return "benchmarking"
    return ""


def _balanced(text: str) -> bool:
    """Whether every parenthesis in ``text`` closes one opened before it, and all are closed."""
    depth = 0
    for character in text:
        if character == "(":
            depth += 1
        elif character == ")":
            depth -= 1
            if depth < 0:
                return False
    return depth == 0


def _split_label(label: str) -> tuple[str, str, str] | None:
    """Split ``<title> (<query>)[ for connection <c>]`` into its parts.

    Titles may contain parentheses themselves (``Max Transaction Duration (WAL
    Wait)``), so the split is the first `` (`` that leaves both the title and
    the query with balanced parentheses.

    :return: ``(title, query, connection)``, or ``None`` when the label has no query.
    """
    connection = ""
    if match := _CONNECTION.match(label):
        label, connection = match.group("label"), match.group("connection")
    if not label.endswith(")"):
        return None
    start = label.find(" (")
    while start != -1:
        title, query = label[:start], label[start + 2:-1]
        if _balanced(title) and _balanced(query):
            return title, query, connection
        start = label.find(" (", start + 1)
    return None


def fetch_log_name(connection: str, component_type: str) -> str:
    """
    Name of the result-folder file that keeps the output of one
    ``metrics.py`` run in the dashboard pod.

    :param connection: dbmsbenchmarker connection name.
    :param component_type: Monitoring component type, e.g. ``benchmarking``.
    :return: Filename (basename only).
    :rtype: str
    """
    return f"bexhoma-metrics-{connection}-{component_type}.log"


def fetch_window(path) -> int | None:
    """
    Length of the phase window one ``metrics.py`` fetch queried, from its log.

    :param path: A ``bexhoma-metrics-{connection}-{component_type}.log`` file.
    :return: Seconds (``Interval length <N>s``, without ``extend``), or ``None``
        when the file does not exist or has no such line (older logs).
    :rtype: int or None
    """
    try:
        text = Path(path).read_text(encoding="utf-8", errors="replace")
    except OSError:
        return None
    match = _WINDOW.search(text)
    return int(match.group("seconds")) if match else None


def parse_missing_metrics(text: str, source: str = "") -> list[MissingMetric]:
    """
    Extract every ``Metrics missing for ...`` message from a log text.

    Messages from dbmsbenchmarker versions that do not use the
    ``<title> (<query>)`` label keep the whole label as title.

    :param text: Log text.
    :param source: Name of the file the text came from.
    :return: One entry per distinct message, in order of first appearance.
    :rtype: list[MissingMetric]
    """
    found: dict[MissingMetric, None] = {}
    for line in text.splitlines():
        match = _MARKER.search(line.strip())
        failed = False
        if not match:
            match = _ERROR_MARKER.search(line.strip())
            failed = True
        if not match:
            continue
        label = match.group("label")
        component = _component_of(source)
        parts = _split_label(label)
        if parts:
            title, query, connection = parts
            entry = MissingMetric(source, title, connection, query, component, failed=failed)
        else:
            entry = MissingMetric(source, label, component=component, failed=failed)
        found.setdefault(entry, None)
    return list(found)


def _sparse_titles(result_dir: Path) -> tuple[set[str], set[tuple[str, str]], dict[str, str]]:
    """Metrics the run's ``connections.config`` marks sparse or activity dependent.

    ``sparse`` marks a metric sparse for every component, ``sparse_components``
    only for the listed component types (e.g. client containers whose
    filesystem series only appears once they do disk I/O). ``activity_dependent``
    names the metric (its key) whose data shows that the pods were scraped.

    :param result_dir: The experiment's result folder.
    :return: Titles sparse everywhere, ``(title, component)`` pairs sparse
        only for that component, and title of an activity dependent metric ->
        title of its reference metric; all empty when the file is missing or unreadable.
    :rtype: tuple[set[str], set[tuple[str, str]], dict[str, str]]
    """
    try:
        connections = ast.literal_eval((Path(result_dir) / "connections.config").read_text(encoding="utf-8"))
    except (OSError, SyntaxError, ValueError):
        return set(), set(), {}
    titles = set()
    pairs = set()
    activity = {}
    # The map is by title, not per connection and metric set: a reference that is
    # inactive or absent in any of them would excuse a gap without evidence there.
    unreferenced = set()
    for connection in connections if isinstance(connections, list) else []:
        for key, metrics in connection.get("monitoring", {}).items():
            if key.startswith("metrics") and isinstance(metrics, dict):
                for metric in metrics.values():
                    if not isinstance(metric, dict):
                        continue
                    if metric.get("sparse"):
                        titles.add(metric.get("title"))
                    pairs.update((metric.get("title"), component)
                                 for component in metric.get("sparse_components") or ())
                    if not metric.get("activity_dependent"):
                        continue
                    reference = metrics.get(metric["activity_dependent"])
                    if isinstance(reference, dict) and reference.get("active", True):
                        activity.setdefault(metric.get("title"), reference.get("title"))
                    else:
                        unreferenced.add(metric.get("title"))
    for title in unreferenced:
        activity.pop(title, None)
    return titles, pairs, activity


def collect_missing_metrics(
    result_dir: Path, optional_components: Iterable[str] = (),
    scrape_interval: float | None = None, jobs_scoped: bool | None = None,
) -> list[MissingMetric]:
    """
    Scan a result folder's metric-fetch and benchmarker logs for metrics that
    were missing.

    A gap logged by both processes for the same metric, connection and
    component is kept once, as the dashboard pod's fetch-log entry. Each entry's ``expected`` names
    why the gap is harmless, when it is.

    :param result_dir: The experiment's result folder.
    :param optional_components: Component types whose gaps mean the data was
        pre-existing (the experiment's ``optional_monitoring_components``), as long
        as the reference metric of ``activity_dependent`` is missing for them too.
    :param scrape_interval: Scrape interval of the cluster Prometheus in
        seconds; with it, a gap in a fetch whose window is shorter than
        :func:`~bexhoma.monitoring_math.min_measurable_window` is expected,
        and so is a gap of a job whose pods ran shorter than that
        (:func:`~bexhoma.monitoring_math.job_lifetime`).
        ``None`` (default) leaves short windows unmarked.
    :param jobs_scoped: Passed on to :func:`~bexhoma.monitoring_math.min_measurable_window`;
        ``None`` (default) decides per connection from ``connections.config``
        (:func:`~bexhoma.monitoring_math.scoped_job_connections`).
    :return: Every missing metric, grouped by source file in name order.
    :rtype: list[MissingMetric]
    """
    files = sorted({path for pattern in _LOG_PATTERNS for path in Path(result_dir).glob(pattern)})
    optional = set(optional_components)
    sparse, sparse_components, activity = _sparse_titles(result_dir)
    missing: dict[tuple[str, str, str], MissingMetric] = {}
    scoped_by_component: dict[str, set] = {}
    connections = read_connections(result_dir)

    def is_scoped(entry: MissingMetric) -> bool:
        if jobs_scoped is not None:
            return jobs_scoped
        if entry.component not in scoped_by_component:
            scoped_by_component[entry.component] = scoped_job_connections(
                connections, entry.component)
        scoped = scoped_by_component[entry.component]
        # a DBMSBenchmarker pod appends its client to the connection name
        return entry.connection in scoped or entry.connection.rsplit("-", 1)[0] in scoped
    for path in files:
        try:
            text = path.read_text(encoding="utf-8", errors="replace")
        except OSError:
            continue
        window = _WINDOW.search(text) if _FETCH_LOG.match(path.name) else None
        too_short = (scrape_interval is not None and window is not None)
        for entry in parse_missing_metrics(text, path.name):
            # gaps of optional components (pre-existing data) are decided below, once all gaps are known
            if entry.failed:
                # no reason excuses a request that failed: there is no measurement
                pass
            elif entry.title in sparse or (entry.title, entry.component) in sparse_components:
                entry = replace(entry, expected=EXPECTED_SPARSE)
            elif too_short:
                seconds = int(window.group("seconds"))
                lifetime = job_lifetime(connections, entry.connection, entry.component)
                threshold = min_measurable_window(
                    entry.component, scrape_interval, is_scoped(entry), rate="rate(" in entry.query)
                if seconds < threshold:
                    entry = replace(entry, expected=EXPECTED_SHORT_PHASE)
                elif lifetime is not None and lifetime < threshold:
                    entry = replace(entry, expected=EXPECTED_SHORT_JOB)
            missing.setdefault((entry.title, entry.connection, entry.query, entry.component), entry)
    # A DBMSBenchmarker pod names its connection with the client appended
    # ("pgduckdb-1-1-1-1-1" for the fetch log's "pgduckdb-1-1-1-1"), so its
    # copy of a gap the dashboard pod also logged is only found by prefix.
    fetched = {(title, connection, query, component)
               for (title, connection, query, component), entry in missing.items()
               if _FETCH_LOG.match(entry.source)}
    found = [
        entry for entry in missing.values()
        if _FETCH_LOG.match(entry.source) or not any(
            (entry.title, entry.connection.rsplit("-", 1)[0], entry.query, entry.component) == key
            for key in fetched)
    ]
    # an activity dependent metric without data is a warning when its reference metric has data
    # for the same connection and component: the pods were scraped, they did not do that activity
    # A benchmarker copy of the reference gap may have been dropped above in favour of the
    # dashboard pod's entry under the parent connection name, so a benchmarker entry also
    # looks up its parent name.
    missing_pairs = {(entry.title, entry.connection, entry.component) for entry in found}

    def names_of(entry: MissingMetric) -> set:
        names = {entry.connection}
        if not _FETCH_LOG.match(entry.source):
            names.add(entry.connection.rsplit("-", 1)[0])
        return names

    def reference_missing(entry: MissingMetric) -> bool:
        return any((activity[entry.title], name, entry.component) in missing_pairs for name in names_of(entry))

    # A gap of an optional component (the data generator) means pre-existing data only when
    # the component left no trace: its reference metric (CPU utilization) is missing too.
    # With data for it, the pods ran (e.g. the data was generated again, -xrd), and the gap
    # is judged like any other. Without a reference metric in connections.config, every gap
    # of an optional component counts as pre-existing data.
    references = set(activity.values())

    def did_not_run(entry: MissingMetric) -> bool:
        return not references or any(
            (reference, name, entry.component) in missing_pairs
            for reference in references for name in names_of(entry))
    found = [
        replace(entry, expected=EXPECTED_DATA_PREEXISTING)
        if entry.component in optional and not entry.failed and did_not_run(entry)
        else entry
        for entry in found
    ]
    return [
        replace(entry, warning=WARNING_NO_ACTIVITY)
        if not entry.expected and not entry.failed and entry.title in activity and not reference_missing(entry)
        else entry
        for entry in found
    ]
