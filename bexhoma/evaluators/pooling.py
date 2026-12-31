"""
Pooling of latency statistics over parallel pods.

Percentiles of pods cannot be combined, but histograms can be added. A pod writes its histograms to its
log, one JSON line per operation type between two :data:`HISTOGRAM_MARKER` lines::

    ####BEXHOMA-HISTOGRAM####
    {"tool": "name of the tool", "operation": "READ", "unit": "us", "count": 3, "buckets": {"250": 2, "1003": 1}}
    ####BEXHOMA-HISTOGRAM####

``buckets`` maps a latency to the number of operations, ``count`` is their sum.

Authors: Patrick K. Erdelt
Copyright (C) 2026 Patrick K. Erdelt
SPDX-License-Identifier: AGPL-3.0-or-later
See LICENSE for details.
"""
from __future__ import annotations

import json

import pandas as pd

from bexhoma import console

__all__ = ["HISTOGRAM_COLUMN", "HISTOGRAM_MARKER", "PERCENTILES", "histogram_percentile", "histograms_to_json",
           "merge_histograms", "min_of_active", "missing_histograms_note",
           "operation_counts", "pooled_percentiles", "read_histograms",
           "weighted_mean"]

#: Line before and after the histograms in a pod log.
HISTOGRAM_MARKER = "####BEXHOMA-HISTOGRAM####"
#: Column of the per-pod DataFrame with the histograms of the pod as JSON: empty text for a pod without
#: histograms, absent when no pod has one.
HISTOGRAM_COLUMN = "latency_histograms"
#: The pooled percentiles, in per mille.
PERCENTILES = {"p50": 500, "p95": 950, "p99": 990, "p99.9": 999}


def weighted_mean(values: pd.Series, weights: pd.Series) -> float:
    """
    Mean over all operations of several pods, from the mean and the operation count per pod.

    A pod without operations has no influence, whatever its value is.

    :param values: Mean per pod.
    :param weights: Number of operations per pod.
    :return: The pooled mean; NaN when the count of a pod or the value of a pod with
             operations is missing; the plain mean when no pod has operations.
    """
    values = pd.to_numeric(values).astype(float)
    weights = pd.to_numeric(weights).astype(float)
    if weights.isna().any():
        return float('nan')
    active = weights > 0
    if not active.any():
        return float(values.mean())
    return float((values[active] * weights[active]).sum(skipna=False) / weights[active].sum())


def min_of_active(values: pd.Series, weights: pd.Series) -> float:
    """
    Minimum over the pods that ran operations.

    A pod without operations reports 0 (or a missing value filled with 0), which is no latency.

    :param values: Minimum per pod.
    :param weights: Number of operations per pod.
    :return: The minimum; the plain minimum when no pod has operations.
    """
    active = pd.to_numeric(weights) > 0
    return float(values[active].min() if active.any() else values.min())


def read_histograms(log: str) -> dict | None:
    """
    Histograms of a pod log, one per operation type.

    :param log: Text of the pod log.
    :return: ``{operation: {'tool': ..., 'unit': ..., 'buckets': {value: count}}}``; empty when the pod
             ran no operation; None when the log has no block, or a block that is cut or damaged.
    """
    parts = log.split(HISTOGRAM_MARKER)
    if len(parts) < 3 or len(parts) % 2 == 0:
        return None
    pods = []
    try:
        for block in parts[1::2]:
            for line in block.splitlines():
                # stderr is merged into the log, so other lines can land inside the block
                if line.startswith('{'):
                    entry = json.loads(line)
                    buckets = {float(value): int(count) for value, count in entry['buckets'].items()}
                    if sum(buckets.values()) != entry['count']:
                        return None
                    pods.append({entry['operation']: {
                        'tool': entry['tool'], 'unit': entry['unit'], 'buckets': buckets}})
        return merge_histograms(pods)
    except (ValueError, KeyError, TypeError, AttributeError):
        return None


def merge_histograms(pods: list[dict]) -> dict:
    """
    Add the histograms of several pods. A pod without an operation type ran no such operation.

    :param pods: Histograms per pod, as :func:`read_histograms` returns them.
    :return: Histograms over all pods, in the same form.
    :raises ValueError: If tool or unit of an operation type differ, so that the buckets are not comparable.
    """
    merged: dict = {}
    for pod in pods:
        for operation, histogram in pod.items():
            total = merged.setdefault(operation, {**histogram, 'buckets': {}})
            if (total['tool'], total['unit']) != (histogram['tool'], histogram['unit']):
                raise ValueError(f"histograms of {operation} differ in tool or unit")
            for value, count in histogram['buckets'].items():
                total['buckets'][value] = total['buckets'].get(value, 0) + count
    return merged


def histogram_percentile(buckets: dict, per_mille: int, round_up: bool = False) -> float:
    """
    Percentile of a histogram: the first bucket value that covers the rank.

    The rank is rounded to the nearest operation, as in HdrHistogram 2.1.4, so the histogram of a
    single pod gives the percentiles of a tool that uses that library. Other tools round it up.

    :param buckets: Number of operations per bucket value.
    :param per_mille: The percentile in per mille (999 for p99.9), an integer to keep the rank exact.
    :param round_up: Round the rank up instead of to the nearest operation.
    :return: The value, NaN for a histogram without operations.
    """
    total = sum(buckets.values())
    rank = max((total * per_mille + (999 if round_up else 500)) // 1000, 1)
    for value in sorted(buckets):
        rank -= buckets[value]
        if rank <= 0:
            return value
    return float('nan')


def histograms_to_json(histograms: dict) -> str:
    """Histograms of a pod as text, for the column :data:`HISTOGRAM_COLUMN` of its DataFrame."""
    return json.dumps(histograms)


def _has_histograms(value) -> bool:
    return isinstance(value, str) and value != ''


def operation_counts(column: pd.Series) -> dict | None:
    """
    Number of operations per type over a group of pods.

    :param column: Column :data:`HISTOGRAM_COLUMN` of the pods.
    :return: ``{operation: count}``; None when a pod has no histogram.
    """
    if column.empty or not all(_has_histograms(value) for value in column):
        return None
    counts: dict = {}
    for value in column:
        for operation, histogram in json.loads(value).items():
            counts[operation] = counts.get(operation, 0) + sum(histogram['buckets'].values())
    return counts


def pooled_percentiles(column: pd.Series, total: str | None = None, round_up: bool = False,
                       only: list | None = None) -> dict | None:
    """
    Percentiles over all operations of a group of pods.

    :param column: Column :data:`HISTOGRAM_COLUMN` of the pods.
    :param total: Name of an additional entry over all operation types together, for a tool that
                  reports them so; no such entry when no pod ran an operation.
    :param round_up: How the tool rounds the rank, see :func:`histogram_percentile`.
    :param only: Take only these operation types.
    :return: ``{operation: {'p50': ..., 'p95': ..., 'p99': ..., 'p99.9': ...}}`` in the unit of the tool;
             None when a pod has no histogram (the rest would look complete and is not) or when the
             histograms cannot be added.
    """
    if column.empty or not all(_has_histograms(value) for value in column):
        return None
    pods = [{operation: histogram for operation, histogram in json.loads(value).items()
             if only is None or operation in only} for value in column]
    for pod in pods:
        for histogram in pod.values():
            histogram['buckets'] = {float(value): count for value, count in histogram['buckets'].items()}
    try:
        merged = merge_histograms(pods)
        if total is not None:
            merged.update(merge_histograms([{total: histogram} for histogram in merged.values()]))
    except ValueError as exc:
        console.warning(f"no pooled percentiles: {exc}")
        return None
    return {operation: {label: histogram_percentile(histogram['buckets'], per_mille, round_up)
                        for label, per_mille in PERCENTILES.items()}
            for operation, histogram in merged.items()}


def missing_histograms_note(df: pd.DataFrame) -> list[str]:
    """
    Explain empty pooled percentiles: the pods without a histogram, when other pods have one.

    :param df: Per-pod DataFrame of an evaluator.
    :return: Markdown lines; empty when no pod is missing, or when no pod has a histogram.
    """
    if HISTOGRAM_COLUMN not in df.columns:
        return []
    missing = df.loc[[not _has_histograms(value) for value in df[HISTOGRAM_COLUMN]], 'connection']
    if missing.empty:
        return []
    return ["Pooled percentiles are empty where the log of a pod has no complete latency histogram: "
            + ", ".join(sorted(f"`{name}`" for name in missing)) + "."]
