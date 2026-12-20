"""Reading an investigation's trajectory and its numbered phases.

An investigation records every event of every phase in one
``trajectory.jsonl``, one JSON object a line. Each design and interpretation
phase opens with a ``meta`` event and gets a numbered folder
``phases/NN-<phase>/``, counted in the order the ``meta`` events were written.
This module is the one place that numbering is read: the harness picks the
next folder with :func:`next_phase_number`, and tools that read a phase's
events back (``bexhoma agent compare design``) find them with
:func:`phase_events`. A baseline also opens with a ``meta`` event but gets no
number.

Nothing here reaches the model.

Authors: Patrick K. Erdelt
Copyright (C) 2026 Patrick K. Erdelt
SPDX-License-Identifier: AGPL-3.0-or-later
See LICENSE for details.
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

__all__ = ["FILE_NAME", "NUMBERED_PHASES", "PHASES_DIRECTORY", "next_phase_number",
           "phase_directories", "phase_events", "read_events"]

#: The trajectory of an investigation, in its directory.
FILE_NAME = "trajectory.jsonl"
#: The folder holding one ``NN-<phase>`` folder per numbered phase.
PHASES_DIRECTORY = "phases"
#: The phases that get a number and a folder.
NUMBERED_PHASES = frozenset({"design", "interpret"})


def read_events(investigation: Path) -> list[dict[str, Any]]:
    """Return the events of an investigation's trajectory, in the order written.

    Lines that are not a JSON object are skipped; a missing trajectory has no
    events.

    :param investigation: The investigation directory.
    :return: The events.
    :rtype: list[dict[str, Any]]
    """
    path = investigation / FILE_NAME
    if not path.is_file():
        return []
    events = []
    for line in path.read_text(encoding="utf-8", errors="replace").splitlines():
        try:
            event = json.loads(line)
        except json.JSONDecodeError:
            continue
        if isinstance(event, dict):
            events.append(event)
    return events


def _opens(event: dict[str, Any]) -> str | None:
    """Return the phase a ``meta`` event opens, or ``None`` for any other event."""
    if event.get("type") != "meta":
        return None
    return str(event.get("phase") or "")


def next_phase_number(investigation: Path) -> int:
    """Return the one-based number the next phase of an investigation gets.

    :param investigation: The investigation directory.
    :return: One more than the numbered phases its trajectory has opened.
    :rtype: int
    """
    return 1 + sum(_opens(event) in NUMBERED_PHASES for event in read_events(investigation))


def phase_events(investigation: Path, number: int) -> list[dict[str, Any]]:
    """Return the events of the ``number``-th numbered phase, its ``meta`` event first.

    A phase runs until the next ``meta`` event, of whatever phase; the events
    the lifecycle adds after a phase (its submission, its outcome) belong to it.

    :param investigation: The investigation directory.
    :param number: The phase number, as in ``phases/NN-<phase>``.
    :return: The events; empty when the trajectory has no such phase.
    :rtype: list[dict[str, Any]]
    """
    count = 0
    current: int | None = None
    found = []
    for event in read_events(investigation):
        phase = _opens(event)
        if phase is not None:
            if phase in NUMBERED_PHASES:
                count += 1
                current = count
            else:
                current = None
        if current == number:
            found.append(event)
    return found


def phase_directories(investigation: Path) -> list[Path]:
    """Return the folders of an investigation's numbered phases, in order.

    :param investigation: The investigation directory.
    :return: The ``phases/NN-<phase>`` folders that exist.
    :rtype: list[Path]
    """
    phases = investigation / PHASES_DIRECTORY
    if not phases.is_dir():
        return []
    return sorted(path for path in phases.iterdir()
                  if path.is_dir() and path.name[:2].isdigit())
