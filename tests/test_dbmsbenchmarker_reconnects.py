"""
Unit tests for the reconnects of DBMSBenchmarker (0.20.0, ``-rw``): a run
found its connection broken, and the benchmarker connected again before the
next query. They are read from the protocol, listed in the report, placed in
the failure timeline and fail a test.

Authors: Patrick K. Erdelt
Copyright (C) 2026 Patrick K. Erdelt
SPDX-License-Identifier: AGPL-3.0-or-later
See LICENSE for details.
"""
from __future__ import annotations

import types
import unittest
from unittest import mock

import pandas as pd

from bexhoma.benchmarks.dbmsbenchmarker.evaluator import DbmsBenchmarkerEvaluator
from bexhoma.benchmarks.tpch.benchmark import TPCH

#: protocol['total'] as the evaluation holds it per connection (merged over the pods)
_TOTAL = {
    "c-1-1-1-1": {"time_start": 1, "time_end": 2},
    "c-1-2-1-1": {"time_start": 3, "time_end": 4,
                  "reconnects": [{"query": 19, "time": "2026-12-01 17:00:00.5", "waited_s": 182.0, "error": ""}]},
    "c-1-2-1-2": {"time_start": 3, "time_end": 4,
                  "reconnects": [{"query": 4, "time": "2026-12-01 17:01:00.5", "waited_s": 300.0,
                                  "error": "c-1-2-1-2: no connection after 300 s: Connection refused"}]},
    # another benchmark of the same experiment code
    "other-1-1-1-1": {"reconnects": [{"query": 1, "time": "2026-12-01 17:02:00", "waited_s": 1.0, "error": ""}]},
}
_PHASES = {"c-1-1-1-1": "c-1-1", "c-1-2-1-1": "c-1-2", "c-1-2-1-2": "c-1-2"}


def _evaluator() -> DbmsBenchmarkerEvaluator:
    evaluator = DbmsBenchmarkerEvaluator.__new__(DbmsBenchmarkerEvaluator)
    evaluator.evaluation = mock.Mock()
    evaluator.evaluation.get_experiment_connection_properties.side_effect = (
        lambda connection: {"times": {"total": _TOTAL}})
    evaluator.get_connection_phases = mock.Mock(return_value=dict(_PHASES))
    return evaluator


class GetReconnectsTest(unittest.TestCase):
    """One row per reconnect of a connection of this benchmark."""

    def test_rows(self) -> None:
        df = _evaluator().get_reconnects()
        self.assertEqual(df.values.tolist(), [
            ["c-1-2-1-1", "c-1-2", "Q19", 182.0, ""],
            ["c-1-2-1-2", "c-1-2", "Q4", 300.0, "c-1-2-1-2: no connection after 300 s: Connection refused"],
        ])

    def test_no_reconnects(self) -> None:
        # also results of DBMSBenchmarker before 0.20.0, which has no reconnects
        evaluator = _evaluator()
        evaluator.get_connection_phases.return_value = {"c-1-1-1-1": "c-1-1"}
        df = evaluator.get_reconnects()
        self.assertTrue(df.empty)
        self.assertEqual(list(df.columns), ["connection", "phase", "query", "waited [s]", "error"])


def _benchmark() -> TPCH:
    benchmark = TPCH(SF="1")
    benchmark.evaluator = mock.Mock()
    benchmark.evaluator.get_reconnects.return_value = _evaluator().get_reconnects()
    return benchmark


class ReportTest(unittest.TestCase):
    """The report lists the reconnects and places them in the failure timeline."""

    def test_section(self) -> None:
        section = TPCH._build_reconnects_section(_evaluator().get_reconnects())
        self.assertEqual(section.heading, "Reconnects (broken connections)")
        self.assertEqual(list(section.dataframe.index), ["c-1-2-1-1", "c-1-2-1-2"])
        self.assertIn("ran against a restarted DBMS", section.lines[1])

    def test_reconnect_wait_note_only_for_a_changed_wait(self) -> None:
        note = TPCH._reconnect_wait_note
        self.assertEqual(note(types.SimpleNamespace()), '')
        self.assertEqual(note(types.SimpleNamespace(reconnect_wait=300)), '')
        self.assertEqual(note(types.SimpleNamespace(reconnect_wait=0)),
                         "\nAfter a broken connection the benchmarker waits at most 0 s for the DBMS.")

    def test_no_section_without_reconnects(self) -> None:
        evaluator = _evaluator()
        evaluator.get_connection_phases.return_value = {}
        self.assertIsNone(TPCH._build_reconnects_section(evaluator.get_reconnects()))

    def test_failure_events(self) -> None:
        events = _benchmark()._reconnect_events()
        self.assertEqual([(e.phase, e.text) for e in events], [
            ("c-1-2", "connection c-1-2-1-1 broken, reconnected before Q19 after 182.0 s"),
            ("c-1-2", "connection c-1-2-1-2 broken, no reconnect before Q4 within 300.0 s"),
        ])
        # placed by phase: the time in the protocol is the pod's local time
        self.assertTrue(all(e.begin is None for e in events))


class RecordTestsTest(unittest.TestCase):
    """A reconnect fails the test, as the queries after it ran on a restarted DBMS."""

    def recorded(self, **extra) -> list[tuple[bool, str]]:
        experiment = mock.Mock()
        experiment.benchmarking_is_active.return_value = True
        DbmsBenchmarkerEvaluator.record_tests(None, experiment, pd.DataFrame(), pd.DataFrame(), {}, {}, **extra)
        return [c.args for c in experiment._record_test.call_args_list]

    def test_no_reconnects(self) -> None:
        self.assertIn((True, "No reconnects of the benchmarker"), self.recorded())

    def test_reconnects(self) -> None:
        self.assertIn((False, "Reconnects of the benchmarker after broken connections: 2"),
                      self.recorded(num_reconnects=2))


if __name__ == "__main__":
    unittest.main()
