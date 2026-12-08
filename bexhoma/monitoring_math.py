"""
Reduction of monitoring time series to one value per connection.

A ``counter`` metric (e.g. ``total_cpu_util_s``, the summed
``container_cpu_usage_seconds_total`` of a component's pods) is fetched as one
summed series per connection. Its total over a phase is not ``max - min``:
the sum can drop, and then ``max - min`` measures the wrong thing.

* A pod of the previous repetition or round stays in the sum for about five
  minutes after it stopped, flat at its final value, and then vanishes. With
  ``max - min``, a phase starting in that time reports that pod's lifetime
  total (e.g. 4205 CPU-s for a 52 s load that used 147).
* A container restart sets its counter back to 0.
* Results fetched with DBMSBenchmarker before 0.18.0 pad a series that
  Prometheus returned short with zeros; since 0.18.0 a missing step is NaN.

:func:`counter_increase` counts only the growth, like PromQL ``increase()``.
That needs the series' first value to be the counter at the start of the
phase, which holds for the SUT (its pod lives across the phase) but not for
job pods (loader, data generator, benchmarker): they start inside the phase,
and DBMSBenchmarker re-indexes a series to start at its first sample and pads
missing samples at the end, so a job whose first scrape already shows most of
its CPU would count almost nothing. :func:`counter_total` therefore keeps
``max - min`` for those, which is still wrong while a job of the previous
round lingers in the sum (see ``dev/plan-metrics-pod-scope.md``).

A cluster template with ``pod=~"{pods}"`` gives every connection its own job
query sets (:data:`JOB_QUERY_SETS`), which select only that job's pods. Such
a series starts at 0 before the job's first scrape, so its first value is
growth too: :func:`counter_total` counts first value + growth for the
connections :func:`scoped_job_connections` finds. Results fetched with an old
template (job query sets equal to ``metrics``) keep ``max - min``.

Authors: Patrick K. Erdelt
Copyright (C) 2026 Patrick K. Erdelt
SPDX-License-Identifier: AGPL-3.0-or-later
See LICENSE for details.
"""
from __future__ import annotations

from pathlib import Path
from typing import Iterable, Optional

import pandas as pd

from .literal_files import read_literal_file

__all__ = [
    "JOB_COMPONENTS", "JOB_QUERY_SETS", "JOB_TIMESPANS", "DEFAULT_SCRAPE_INTERVAL_SECONDS", "SCRAPE_JITTER",
    "counter_increase", "counter_total", "min_measurable_window", "job_lifetime",
    "read_connections", "scoped_job_connections", "is_sparse",
]

#: Monitoring components whose pods are jobs started inside the phase.
JOB_COMPONENTS = frozenset({'loader', 'datagenerator', 'benchmarker'})

#: Query set of a connection's ``monitoring`` that selects a job component's
#: own pods (filled from ``{pods}``, see ``configurations/metrics.py``).
JOB_QUERY_SETS = {
    'benchmarker': 'metrics_benchmarker',
    'loader': 'metrics_loading',
    'datagenerator': 'metrics_loading',
}

#: Where a connection's ``hostsystem`` keeps the (start, end) pairs of a job
#: component's containers (see ``configurations/loading.py``, ``benchmarking.py``).
JOB_TIMESPANS = {
    'loader': ('loading_timespans', 'sensor'),
    'datagenerator': ('loading_timespans', 'datagenerator'),
    'benchmarker': ('benchmarking_timespans', 'benchmarker'),
}

#: Scrape interval of the cluster Prometheus when ``cluster.config`` names none
#: (``monitor.scrape_interval``).
DEFAULT_SCRAPE_INTERVAL_SECONDS = 30

#: Factor on the scrape interval for "at least one scrape inside the window",
#: since scrapes come with some jitter (28-32 s on the cluster at 30 s).
SCRAPE_JITTER = 1.2


def min_measurable_window(component: str, scrape_interval: float, jobs_scoped: bool = False,
                          rate: bool = False) -> float:
    """Shortest phase window, in seconds, whose CPU total can be measured.

    The fetch repeats the latest scrape in every 1 s row, so the first row of a
    pod that already runs (SUT, workers) is the scrape before the window: one
    scrape inside the window is enough. A job pod starts inside the window and
    has no scrape before it, so ``max - min`` needs two scrapes inside; once its
    query covers only its own pods and its first value counts as growth
    (``jobs_scoped``), one is enough. See ``dev/plan-metrics-pod-scope.md`` (M1b).
    A ``rate()``/``irate()`` query of a job needs two samples of its pods in any
    case; a running pod has its earlier samples in the range.

    :param component: The monitoring component, e.g. ``loading`` or ``benchmarker``.
    :param scrape_interval: Seconds between two scrapes of the Prometheus the metrics come from.
    :param jobs_scoped: Whether job counters count their first value (their
        query covers only their own pods).
    :param rate: Whether the query takes ``rate()`` or ``irate()`` of a counter.
    :return: ``2 x scrape_interval`` for a job counted by ``max - min`` or
        by a rate, else ``SCRAPE_JITTER x scrape_interval``.
    :rtype: float
    """
    if component in JOB_COMPONENTS and (rate or not jobs_scoped):  # scoped: see scoped_job_connections()
        return 2 * scrape_interval
    return SCRAPE_JITTER * scrape_interval


def job_lifetime(connections: list, connection: str, component: str) -> Optional[int]:
    """Seconds from the first start to the last end of a job component's containers.

    A job's pods may live only part of the phase window its metrics are
    fetched for (the loading window also holds schema, index and waiting for
    the pods), so this, not the window, bounds the scrapes that can hit them.
    A DBMSBenchmarker pod names its connection with the client appended, so
    the name without its last part is tried too.

    :param connections: Connection dicts (:func:`read_connections`).
    :param connection: Connection name.
    :param component: The monitoring component; only :data:`JOB_TIMESPANS` have pods to time.
    :return: Seconds, or ``None`` when the component is no job or its times
        are not stored (e.g. older results, inherited loading).
    :rtype: int or None
    """
    keys = JOB_TIMESPANS.get(component)
    if keys is None:
        return None
    by_name = {c.get('name'): c for c in connections}
    found = by_name.get(connection) or by_name.get(connection.rsplit('-', 1)[0])
    if found is None:
        return None
    try:
        spans = found['hostsystem'][keys[0]][keys[1]]
        return int(max(end for _, end in spans) - min(start for start, _ in spans))
    except (KeyError, TypeError, ValueError):
        return None


def counter_increase(df: pd.DataFrame) -> pd.Series:
    """Return the growth of each counter column: the sum of its positive steps.

    A drop (a vanishing series, a counter reset, zero padding) is not
    counted; growth before and after it is. Gaps (NaN) are bridged, so growth
    across a gap is counted when the series resumes. In the one step where a
    series vanishes, the growth of the others in that step is lost, at most
    one scrape interval.

    :param df: One column per connection, one row per sample, in time order.
    :return: One value per column, sorted by column; NaN for a column without
        any value, 0 for a column with a single value (as ``max - min``).
    :rtype: pandas.Series
    """
    steps = df.ffill().diff().clip(lower=0)
    increase = steps.sum(min_count=1)
    has_values = df.notna().any()
    increase[has_values & increase.isna()] = 0.0
    return increase.sort_index()


def counter_total(df: pd.DataFrame, component: str, scoped: Iterable[str] = ()) -> pd.Series:
    """Return each counter column's total for one monitoring component's phase.

    For a scoped job column the first value counts as growth from 0, then
    :func:`counter_increase` adds the positive steps. A drop (a finished pod
    of the job leaving the sum, zero padding) is not counted; a later rise
    counts only its step, so a pod reappearing after missed scrapes is not
    counted twice.

    :param df: One column per connection, one row per sample, in time order.
    :param component: The monitoring component (``workload['monitoring_components']``
        key), e.g. ``loading``, ``benchmarking``, ``loader``, ``benchmarker``.
    :param scoped: Columns whose series cover only the job's own pods
        (:func:`scoped_job_connections`); only used for :data:`JOB_COMPONENTS`.
    :return: :func:`counter_increase` for the SUT side; for
        :data:`JOB_COMPONENTS` first value + growth in scoped columns,
        ``max - min`` in the others; one value per column, sorted by column.
    :rtype: pandas.Series
    """
    if component not in JOB_COMPONENTS:
        return counter_increase(df)
    total = df.max().sort_index() - df.min().sort_index()
    scoped = set(scoped)
    columns = [column for column in df.columns if column in scoped]
    if columns and len(df) > 0:
        first = df[columns].bfill().iloc[0]
        total.loc[columns] = (first + counter_increase(df[columns])).loc[columns].values
    return total


def _connection_dicts(path: Path) -> list:
    """The connection dicts in one ``*.config`` file; empty for other files."""
    try:
        content = read_literal_file(path)
    except (OSError, SyntaxError, ValueError, TypeError, MemoryError, RecursionError):
        return []
    if not isinstance(content, list):
        return []
    return [c for c in content if isinstance(c, dict) and 'name' in c and 'monitoring' in c]


_CONNECTIONS_CACHE: dict = {}


def read_connections(result_dir) -> list:
    """Read the connections of a result folder.

    ``connections.config`` plus every per-connection ``<connection>.config``
    that bexhoma writes. DBMSBenchmarker may rewrite ``connections.config``
    with only some connections, renamed with the client appended
    (``…-1-1-1-1-1``); the per-connection files keep the names of the
    monitoring columns. A per-connection file wins over an entry of the same
    name. Cached per folder until a ``*.config`` file changes.

    :param result_dir: The experiment's result folder.
    :return: The connection dicts; empty when there are none.
    :rtype: list
    """
    folder = Path(result_dir)
    try:
        files = sorted(p for p in folder.glob('*.config') if p.is_file())
        key = (str(folder), tuple((p.name, p.stat().st_mtime_ns) for p in files))
    except OSError:
        return []
    if key in _CONNECTIONS_CACHE:
        return _CONNECTIONS_CACHE[key]
    by_name: dict = {}
    for path in files:
        if path.name == 'connections.config':
            for connection in _connection_dicts(path):
                by_name.setdefault(connection['name'], connection)
    for path in files:
        if path.name not in ('connections.config', 'queries.config'):
            for connection in _connection_dicts(path):
                by_name[connection['name']] = connection
    connections = list(by_name.values())
    _CONNECTIONS_CACHE.clear()
    _CONNECTIONS_CACHE[key] = connections
    return connections


def scoped_job_connections(connections: list, component: str, metric: Optional[str] = None) -> set:
    """Connections whose job query set of ``component`` selects only the job's own pods.

    That is the case when the connection's query in :data:`JOB_QUERY_SETS`
    differs from the one in ``metrics``: the cluster template had ``{pods}``.
    A silent check on the stored queries, so re-evaluating old results keeps
    their rule.

    :param connections: Connection dicts (:func:`read_connections`).
    :param component: The monitoring component; only :data:`JOB_COMPONENTS` can be scoped.
    :param metric: Metric key to compare; None means any metric of the set.
    :return: Names of the scoped connections.
    :rtype: set
    """
    query_set = JOB_QUERY_SETS.get(component)
    if query_set is None:
        return set()
    scoped = set()
    for connection in connections:
        monitoring = connection.get('monitoring') or {}
        job_metrics = monitoring.get(query_set) or {}
        default_metrics = monitoring.get('metrics') or {}
        keys = job_metrics if metric is None else [metric]
        if any(key in job_metrics
               and job_metrics[key].get('query') != (default_metrics.get(key) or {}).get('query')
               for key in keys):
            scoped.add(connection.get('name'))
    return scoped


def is_sparse(connection: dict, metric: str, component: str) -> bool:
    """Whether ``cluster.config`` marks a metric sparse for a component: no data means 0.

    ``sparse`` marks it for every component, ``sparse_components`` only for the
    listed ones. The definition is looked up in every query set of the
    connection's ``monitoring`` (``metrics`` and the job query sets).

    :param connection: One connection dict (:func:`read_connections`).
    :param metric: Metric key, e.g. ``total_cpu_throttled``.
    :param component: The monitoring component, e.g. ``loading`` or ``loader``.
    :rtype: bool
    """
    for key, metrics in (connection.get('monitoring') or {}).items():
        if not (key.startswith('metrics') and isinstance(metrics, dict)):
            continue
        definition = metrics.get(metric)
        if isinstance(definition, dict) and (
                definition.get('sparse') or component in (definition.get('sparse_components') or ())):
            return True
    return False
