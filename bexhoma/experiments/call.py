"""
The call of a run, recorded in its result folder: :data:`CALL_FILE`.

An entry script names itself with :func:`remember_call` before it parses its
arguments; :meth:`~bexhoma.experiments.base.ExperimentBase.prepare_testbed`
writes the call into the result folder with :func:`record_call`, once the
folder exists. The file holds every call that ran into the folder: the first
creates the experiment, a call with ``-e <code>`` continues it.

What the file is for:

* ``bexhoma summary`` restores options the result folder does not record
  otherwise (:func:`restore_options`, e.g. whether ``-m`` was given);
* ``bexhoma run -e <code>`` runs the experiment again from it
  (:mod:`bexhoma.scripts.rerun`).

Authors: Patrick K. Erdelt
Copyright (C) 2026 Patrick K. Erdelt
SPDX-License-Identifier: AGPL-3.0-or-later
See LICENSE for details.
"""
from __future__ import annotations

import json
import os
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Optional

from bexhoma.__version__ import __version__

__all__ = [
    "CALL_FILE",
    "CALL_FORMAT_VERSION",
    "RERUN_ENV",
    "remember_call",
    "record_call",
    "read_calls",
    "restore_options",
    "reserve_code",
]

#: Name of the file in the result folder.
CALL_FILE = "bexhoma-call.json"

#: Version of the layout of :data:`CALL_FILE`.
CALL_FORMAT_VERSION = 1

#: Environment variable that names the experiment a rerun repeats; set by ``bexhoma run -e``.
RERUN_ENV = "BEXHOMA_RERUN_OF"

#: Modes of an entry script that only read a result folder; they record no call.
_READ_ONLY_MODES = frozenset({"summary"})

#: The call this process was started with, until :func:`record_call` writes it.
_pending: Optional[dict] = None


def remember_call(entry: str, argv: Optional[list[str]] = None) -> None:
    """
    Note the call of this process, for :func:`record_call`.

    :param entry: Name of the entry script without ``.py`` (a benchmark, or ``experiment``).
    :param argv: Arguments as given; default ``sys.argv[1:]``.
    """
    global _pending
    _pending = {
        "entry": entry,
        "argv": list(sys.argv[1:] if argv is None else argv),
    }
    rerun_of = os.environ.get(RERUN_ENV)
    if rerun_of:
        _pending["rerun_of"] = rerun_of


def _json_safe(options: dict) -> dict:
    """The options as JSON values: what JSON cannot hold becomes its ``str()``."""
    return json.loads(json.dumps(options, default=str))


def record_call(result_path: str, options: dict) -> None:
    """
    Append the call noted by :func:`remember_call` to :data:`CALL_FILE` in ``result_path``.

    Nothing is written when no call was noted (an experiment built in-process,
    e.g. by a test) or when the mode only reads the result folder.

    :param result_path: The result folder of the experiment.
    :param options: The parsed options of the call, as given to ``prepare_testbed()``.
    """
    global _pending
    if _pending is None or str(options.get("mode")) in _READ_ONLY_MODES:
        return
    call = dict(_pending)
    call.update({
        "mode": str(options.get("mode")),
        "bexhoma_version": __version__,
        "started": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "options": _json_safe(options),
    })
    calls = read_calls(result_path) + [call]
    content = {"version": CALL_FORMAT_VERSION, "calls": calls}
    with open(Path(result_path) / CALL_FILE, "w", encoding="utf-8") as file:
        json.dump(content, file, indent=2)
        file.write("\n")
    _pending = None


def read_calls(result_path: str) -> list[dict]:
    """
    The calls recorded in ``result_path``, oldest first.

    :param result_path: The result folder of an experiment.
    :return: The calls; empty if the folder records none (e.g. a run before the file existed).
    :rtype: list[dict]
    """
    filename = Path(result_path) / CALL_FILE
    if not filename.is_file():
        return []
    with open(filename, encoding="utf-8") as file:
        return list(json.load(file).get("calls", []))


def restore_options(experiment: Any, calls: list[dict]) -> None:
    """
    Restore the options of the run that the result folder records nowhere else.

    An experiment rebuilt from ``queries.config`` starts with monitoring
    active; a run without ``-m``/``-mc`` had it off. The options of the last
    call decide. Without a recorded call nothing changes.

    :param experiment: The experiment rebuilt from the result folder.
    :param calls: The calls of :func:`read_calls`.
    """
    if not calls:
        return
    options = calls[-1].get("options", {})
    monitoring_cluster = bool(options.get("monitoring_cluster"))
    experiment.monitoring_active = bool(options.get("monitoring")) or monitoring_cluster
    experiment.cluster.monitor_cluster_active = monitoring_cluster
    experiment.monitor_app_active = bool(options.get("monitoring_app"))


def reserve_code(resultfolder: str) -> str:
    """
    Reserve a fresh experiment code by creating its result folder.

    ``makedirs`` without ``exist_ok`` is atomic, so two experiments started in
    the same second never share a code (and with it SUT deployments, job
    names and the result folder).

    :param resultfolder: The folder of all results.
    :return: The code, the current time in seconds or the next free one after it.
    :rtype: str
    """
    candidate = round(time.time())
    while True:
        try:
            os.makedirs(os.path.join(resultfolder, str(candidate)))
            return str(candidate)
        except FileExistsError:
            candidate += 1
