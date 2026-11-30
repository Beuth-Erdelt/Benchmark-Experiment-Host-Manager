"""
Idle check of a running load (#1003, step 3 of dev/plan-quality-audit.md section 3).

A load can stop making progress without any state changing: a loader or DBMS
that waits on a lock, a deadlock between loader pods, a hung connection. Labels
and pod states only change at phase boundaries, and a healthy step (COPY of a
large table, an index) can run for hours, so a "no state change" watchdog cannot
tell the two apart. CPU can: a healthy load keeps the SUT or the loaders busy.
When the SUT and loading pods of a configuration together use less than
:data:`LOADING_IDLE_CPU_CORES` for :data:`LOADING_IDLE_MINUTES`, the load is
aborted.

The CPU is read from the cluster-wide Prometheus, which exists with ``-m`` or
``-mc``; without either, the check does not run.

Authors: Patrick K. Erdelt
Copyright (C) 2026 Patrick K. Erdelt
SPDX-License-Identifier: AGPL-3.0-or-later
See LICENSE for details.
"""
from __future__ import annotations

import math
from dataclasses import dataclass
from datetime import datetime
from typing import Any, Optional

from .ceph_storage import promql_regex_literal

__all__ = ['LOADING_IDLE_MINUTES', 'LOADING_IDLE_CPU_CORES', 'LOADING_IDLE_SAMPLE_SECONDS',
           'IdleWatch', 'loading_cpu_query', 'cpu_cores_from_result']

#: Default of ``-lit/--loading-idle-timeout``: minutes a load may stay idle before it is aborted.
LOADING_IDLE_MINUTES = 15

#: CPUs that the SUT and loading pods of a configuration use together at most while idle.
LOADING_IDLE_CPU_CORES = 0.05

#: Seconds between two samples of the CPU of one configuration.
LOADING_IDLE_SAMPLE_SECONDS = 60


def loading_cpu_query(pods: list[str], namespace: str) -> str:
    """PromQL for the CPUs the given pods use together, over all their containers.

    :param pods: Names of the SUT and loading pods.
    :param namespace: Namespace of the pods.
    :return: An instant-query expression.
    :rtype: str
    """
    return (f'sum(irate(container_cpu_usage_seconds_total{{pod=~"{promql_regex_literal(pods)}", '
            f'namespace="{namespace}", container!="", container!="POD"}}[5m]))')


def cpu_cores_from_result(result: list[dict[str, Any]]) -> Optional[float]:
    """CPUs from the answer to :func:`loading_cpu_query`.

    No series means Prometheus has no samples of these pods yet (a scrape is
    still due, or the pods just started), not that they are idle.

    :param result: ``data.result`` of the instant query.
    :return: The CPUs, or ``None`` when unknown.
    :rtype: float | None
    """
    if not result:
        return None
    try:
        value = float(result[0]['value'][1])
    except (KeyError, IndexError, TypeError, ValueError):
        return None
    return None if math.isnan(value) else value


@dataclass
class IdleWatch:
    """How long the load of one configuration has been idle.

    :param minutes: Minutes of idleness that end the load.
    :param cpu_cores: CPUs below which the load counts as idle.
    :param sample_seconds: Seconds between two samples.
    """
    minutes: float = LOADING_IDLE_MINUTES
    cpu_cores: float = LOADING_IDLE_CPU_CORES
    sample_seconds: float = LOADING_IDLE_SAMPLE_SECONDS
    idle_since: Optional[datetime] = None
    sampled_at: Optional[datetime] = None
    last_cpu: Optional[float] = None
    unknown: int = 0                                                # samples in a row without a value

    def due(self, now: datetime) -> bool:
        """Whether the next sample is due."""
        return self.sampled_at is None or (now - self.sampled_at).total_seconds() >= self.sample_seconds

    def update(self, now: datetime, cpu: Optional[float]) -> bool:
        """Take one sample.

        An unknown value is no evidence either way: the time idle so far is kept.

        :param now: Time of the sample.
        :param cpu: CPUs of the SUT and loading pods, or ``None`` when unknown.
        :return: ``True`` when the load has been idle for :attr:`minutes`.
        :rtype: bool
        """
        self.sampled_at = now
        self.last_cpu = cpu
        if cpu is None:
            self.unknown += 1
            return False
        self.unknown = 0
        if cpu >= self.cpu_cores:
            self.idle_since = None
            return False
        if self.idle_since is None:
            self.idle_since = now
        return (now - self.idle_since).total_seconds() >= self.minutes * 60
