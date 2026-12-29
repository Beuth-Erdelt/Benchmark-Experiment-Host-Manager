"""
The first SUT pod of a configuration, for steps that cannot do without it.

Authors: Patrick K. Erdelt
Copyright (C) 2026 Patrick K. Erdelt
SPDX-License-Identifier: AGPL-3.0-or-later
See LICENSE for details.
"""
from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from .base import SutConfiguration

__all__ = ['SutPodMissing', 'first_sut_pod']


class SutPodMissing(RuntimeError):
    """The SUT pod of a configuration is gone, e.g. evicted or on a lost node."""


def first_sut_pod(config: SutConfiguration) -> str:
    """Return the name of the first SUT pod of a configuration.

    :param config: The configuration.
    :return: Name of the pod.
    :raises SutPodMissing: There is none. Loading and the benchmark rounds record this as a
        failure of the configuration, so the others go on.
    """
    pods = config.experiment.cluster.api.get_pods(
        component='sut', configuration=config.configuration, experiment=config.code)
    if not pods:
        raise SutPodMissing(f"no SUT pod of {config.configuration} found")
    return pods[0]
