"""
Pooling of latency statistics over parallel pods.

Authors: Patrick K. Erdelt
Copyright (C) 2026 Patrick K. Erdelt
SPDX-License-Identifier: AGPL-3.0-or-later
See LICENSE for details.
"""
from __future__ import annotations

import pandas as pd

__all__ = ["min_of_active", "weighted_mean"]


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
