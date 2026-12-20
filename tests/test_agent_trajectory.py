"""Tests for :mod:`agent.harness.trajectory`: one numbering of an investigation's phases (#1113).

Authors: Patrick K. Erdelt
Copyright (C) 2026 Patrick K. Erdelt
SPDX-License-Identifier: AGPL-3.0-or-later
See LICENSE for details.
"""
from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from agent.harness import trajectory


class TrajectoryTest(unittest.TestCase):

    def setUp(self) -> None:
        self.temporary = tempfile.TemporaryDirectory()
        self.investigation = Path(self.temporary.name)

    def tearDown(self) -> None:
        self.temporary.cleanup()

    def _write(self, *events: dict, garbage: bool = False) -> None:
        lines = [json.dumps(event) for event in events]
        if garbage:
            lines[1:1] = ["not json", "[1, 2]"]
        (self.investigation / trajectory.FILE_NAME).write_text(
            "\n".join(lines) + "\n", encoding="utf-8")

    def test_an_investigation_without_a_trajectory_starts_at_phase_one(self) -> None:
        self.assertEqual(trajectory.read_events(self.investigation), [])
        self.assertEqual(trajectory.next_phase_number(self.investigation), 1)
        self.assertEqual(trajectory.phase_events(self.investigation, 1), [])
        self.assertEqual(trajectory.phase_directories(self.investigation), [])

    def test_lines_that_are_no_event_are_skipped(self) -> None:
        self._write({"type": "task"}, {"type": "meta", "phase": "design"}, garbage=True)
        self.assertEqual([event["type"] for event in trajectory.read_events(self.investigation)],
                         ["task", "meta"])

    def test_phase_number_counts_all_phases_in_one_trajectory(self) -> None:
        self._write(
            {"type": "meta", "phase": "design"},
            {"type": "outcome", "code": "41"},
            {"type": "meta", "phase": "interpret"},
            {"type": "outcome", "code": "42"},
        )
        self.assertEqual(trajectory.next_phase_number(self.investigation), 3)

    def test_a_phase_runs_until_the_next_meta_event(self) -> None:
        self._write(
            {"type": "task"},
            {"type": "meta", "phase": "design", "model": "a"},
            {"type": "assistant"},
            {"type": "tool_call", "tool": "validate"},
            {"type": "outcome", "code": "41"},
            {"type": "meta", "phase": "baseline"},
            {"type": "assistant", "baseline": True},
            {"type": "meta", "phase": "interpret", "model": "b"},
            {"type": "assistant"},
        )
        first = trajectory.phase_events(self.investigation, 1)
        self.assertEqual([event["type"] for event in first],
                         ["meta", "assistant", "tool_call", "outcome"])
        # A baseline gets no number, and its events belong to no numbered phase.
        second = trajectory.phase_events(self.investigation, 2)
        self.assertEqual([(event["type"], event.get("model")) for event in second],
                         [("meta", "b"), ("assistant", None)])
        self.assertEqual(trajectory.next_phase_number(self.investigation), 3)
        self.assertEqual(trajectory.phase_events(self.investigation, 3), [])
        self.assertEqual(trajectory.phase_events(self.investigation, 0), [])

    def test_phase_directories_are_the_numbered_folders_in_order(self) -> None:
        phases = self.investigation / trajectory.PHASES_DIRECTORY
        for name in ("02-interpret", "01-design", "notes"):
            (phases / name).mkdir(parents=True)
        (phases / "03-interpret.txt").write_text("x")
        self.assertEqual([path.name for path in trajectory.phase_directories(self.investigation)],
                         ["01-design", "02-interpret"])


if __name__ == "__main__":
    unittest.main()
