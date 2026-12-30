"""
Cleaning up the result folder: :func:`clean_result_folder`.

Combines the monitoring metrics of every connection into one file per metric
and component, and removes the per-connection subfolders. Cannot be undone:
afterwards the text summary cannot be built from the folder in the same way.
So the tests run before it, and only the exporters that describe the cleaned
folder (the report) run after it.

Authors: Patrick K. Erdelt
Copyright (C) 2026 Patrick K. Erdelt
SPDX-License-Identifier: AGPL-3.0-or-later
See LICENSE for details.
"""
from __future__ import annotations

from bexhoma import console

__all__ = ["clean_result_folder"]

#: Monitoring components every experiment may have, besides those of its workload.
_COMPONENTS = ('loading', 'benchmarking', 'loader', 'benchmarker')


def clean_result_folder(experiment, evaluator) -> None:
    """
    Clean up the result folder of the experiment.

    :param experiment: The experiment; its workload names the monitoring components.
    :param evaluator: The evaluator of the primary benchmark, on the result folder.
    """
    console.info("{:30s}: cleaning up per-connection artefacts".format("Experiment"))
    for component in list(_COMPONENTS) + list(experiment.workload['monitoring_components']):
        evaluator.transform_monitoring_results(component=component)
    evaluator.cleanup_connection_subfolders()
    console.info("{:30s}: cleaning up per-connection artefacts completed".format("Experiment"))
