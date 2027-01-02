"""
Unit tests for DBMSBenchmarker query completion: the per-phase completion
matrix, the complete-phases table, the notes that explain the pooled
totals, and the per-phase failure events.

Authors: Patrick K. Erdelt
Copyright (C) 2026 Patrick K. Erdelt
SPDX-License-Identifier: AGPL-3.0-or-later
See LICENSE for details.
"""
from __future__ import annotations

import unittest
from unittest import mock

import pandas as pd

from bexhoma.export import report
from bexhoma.benchmarks.tpch.benchmark import TPCH
from bexhoma.benchmarks.dbmsbenchmarker.evaluator import DbmsBenchmarkerEvaluator

_PHASES = {"c-1-1-1-1": "c-1-1", "c-1-2-1-1": "c-1-2", "c-1-2-1-2": "c-1-2"}
#: Numbers of the queries each connection completed: Q1 and Q18 are active; one
#: pod of phase c-1-2 failed Q18.
_SUCCESSFUL = {"c-1-1-1-1": [1, 18], "c-1-2-1-1": [1, 18], "c-1-2-1-2": [1]}


def _completion() -> pd.DataFrame:
    return pd.DataFrame(
        {"phase": ["c-1-1", "c-1-2", "c-1-2"], "Q1": [True, True, True], "Q18": [True, True, False]},
        index=list(_PHASES),
    )


def _evaluator() -> DbmsBenchmarkerEvaluator:
    evaluator = DbmsBenchmarkerEvaluator.__new__(DbmsBenchmarkerEvaluator)
    evaluator.evaluation = mock.Mock(connections=dict.fromkeys(_PHASES, {}))
    evaluator.evaluation.successful_queries.side_effect = (
        lambda connections=None: _SUCCESSFUL[connections[0]] if connections else []
    )
    evaluator.get_connection_phases = mock.Mock(return_value=dict(_PHASES))
    evaluator.get_total_errors = mock.Mock(return_value=pd.DataFrame(columns=["Q1", "Q18"]))
    return evaluator


class EvaluatorCompletionTest(unittest.TestCase):
    """Completion is judged per connection, then counted per phase."""

    def test_completion_per_connection(self) -> None:
        completion = _evaluator().get_query_completion()
        pd.testing.assert_frame_equal(completion, _completion())

    def test_failed_run_after_successful_run_is_not_complete(self) -> None:
        # DBMSBenchmarker counts Q1 of c-1-1-1-1 as successful (one run succeeded),
        # but another run of it failed: the Errors table lists it, so it is not complete.
        evaluator = _evaluator()
        evaluator.get_total_errors.return_value = pd.DataFrame(
            {"Q1": [True, False, False], "Q18": [False, False, True]}, index=list(_PHASES))
        completion = evaluator.get_query_completion()
        pd.testing.assert_frame_equal(completion, _completion().assign(Q1=[False, True, True]))

    def test_completion_per_phase_counts_pods(self) -> None:
        counts = DbmsBenchmarkerEvaluator.get_query_completion_per_phase(_evaluator(), _completion())
        self.assertEqual(counts.loc["c-1-2"].to_dict(), {"pods": 2, "Q1": 2, "Q18": 1})

    def test_complete_phases_pool_only_their_connections(self) -> None:
        evaluator = _evaluator()
        evaluator.get_df_benchmarking = mock.Mock(return_value=pd.DataFrame())
        evaluator.get_summary_benchmark_per_phase_complete(_completion())
        evaluator.get_df_benchmarking.assert_called_once_with(dbms_filter=["c-1-1-1-1"])

    def test_no_complete_phase_gives_empty_table(self) -> None:
        evaluator = _evaluator()
        evaluator.get_df_benchmarking = mock.Mock()
        completion = _completion().assign(Q18=False)
        self.assertTrue(evaluator.get_summary_benchmark_per_phase_complete(completion).empty)
        evaluator.get_df_benchmarking.assert_not_called()

    def test_connection_without_results_completed_nothing(self) -> None:
        # e.g. an inactive connection: DBMSBenchmarker raises for a name it does not evaluate
        evaluator = _evaluator()
        del evaluator.evaluation.connections["c-1-2-1-2"]
        completion = evaluator.get_query_completion()
        pd.testing.assert_frame_equal(completion, _completion().assign(Q1=[True, True, False]))

    def test_messages_become_a_table_of_queries_and_connections(self) -> None:
        evaluator = DbmsBenchmarkerEvaluator.__new__(DbmsBenchmarkerEvaluator)
        evaluator.evaluation = mock.Mock(connections={"b": {}, "a": {}}, queries={1: {"title": "First"}, 18: {}})
        evaluator.evaluation.errors.return_value = pd.DataFrame(
            [(18, "a", "canceled")], columns=["query", "connection", "message"])
        evaluator.evaluation.warnings.return_value = pd.DataFrame(columns=["query", "connection", "message"])
        pd.testing.assert_frame_equal(
            evaluator.get_total_errors(), pd.DataFrame({"Q1": [False, False], "Q18": [True, False]}, index=["a", "b"]))
        self.assertEqual(list(evaluator.get_total_errors(query_titles=True).columns), ["First", "Q18"])
        self.assertFalse(evaluator.get_total_warnings().any(axis=None))

    def test_pooled_queries_are_labels(self) -> None:
        evaluator = _evaluator()
        self.assertEqual(evaluator.get_pooled_queries(), [])
        evaluator.evaluation.successful_queries.side_effect = None
        evaluator.evaluation.successful_queries.return_value = [1]
        self.assertEqual(evaluator.get_pooled_queries(), ["Q1"])


def _benchmark(pooled: list[str]) -> TPCH:
    benchmark = TPCH(SF="1")
    evaluator = mock.Mock()
    evaluator.get_query_completion.return_value = _completion()
    evaluator.get_query_completion_per_phase.side_effect = (
        lambda completion: DbmsBenchmarkerEvaluator.get_query_completion_per_phase(None, completion)
    )
    evaluator.get_pooled_queries.return_value = pooled
    evaluator.get_total_errors.side_effect = lambda query_titles=False: pd.DataFrame(
        columns=["Title 1", "Title 18"] if query_titles else ["Q1", "Q18"])
    evaluator.get_summary_benchmark_per_phase_complete.return_value = pd.DataFrame(
        {"phase": ["c-1-1"], "Geo Times [s]": [1.0]}, index=["c-1-1"])
    evaluator.get_reconnects.return_value = pd.DataFrame(
        columns=["connection", "phase", "query", "waited [s]", "error"])
    benchmark.evaluator = evaluator
    return benchmark


class ResultsNotesTest(unittest.TestCase):
    """The pooled tables say what they leave out instead of staying silent."""

    def test_empty_table_names_the_failed_queries(self) -> None:
        note = _benchmark(pooled=[])._results_notes(is_empty=True)[0]
        self.assertTrue(note.startswith("No rows:"))
        self.assertIn("Q18 failed in 1 of 3 connections", note)
        self.assertIn("Per Phase (Complete Phases Only)", note)

    def test_partial_pool_is_stated(self) -> None:
        note = _benchmark(pooled=["Q1"])._results_notes(is_empty=False)[0]
        self.assertIn("cover 1 of 2 active queries", note)

    def test_full_pool_needs_no_note(self) -> None:
        benchmark = _benchmark(pooled=["Q1", "Q18"])
        benchmark.evaluator.get_query_completion.return_value = _completion().assign(Q18=True)
        self.assertEqual(benchmark._results_notes(is_empty=False), [])

    def test_pooled_query_with_failed_runs_is_named(self) -> None:
        # Q18 stays pooled (no connection failed every run), yet one pod failed a run.
        note = _benchmark(pooled=["Q1", "Q18"])._results_notes(is_empty=False)[0]
        self.assertNotIn("These totals cover", note)
        self.assertIn("Included although some of their runs failed (Q18 failed in 1 of 3 connections)", note)
        self.assertIn("See Query Completion per Phase", note)

    def test_left_out_and_partial_share_one_note(self) -> None:
        benchmark = _benchmark(pooled=["Q18"])
        benchmark.evaluator.get_query_completion.return_value = _completion().assign(Q1=[True, False, True])
        note = benchmark._results_notes(is_empty=False)[0]
        self.assertIn("cover 1 of 2 active queries", note)
        self.assertIn("(Q1 failed in 1 of 3 connections)", note)
        self.assertIn("Included although some of their runs failed (Q18 failed in 1 of 3 connections)", note)
        self.assertEqual(note.count("See Query Completion per Phase"), 1)

    def test_note_follows_a_table_after_a_blank_line(self) -> None:
        benchmark = _benchmark(pooled=["Q1"])
        per_connection, per_phase = benchmark._results_sections(pd.DataFrame(), pd.DataFrame({"a": [1]}))
        # Some queries are pooled, so an empty table is empty for another reason: no claim.
        self.assertIsNone(per_connection.lines)
        self.assertEqual(per_phase.lines[0], "")
        self.assertIn("cover 1 of 2", per_phase.lines[1])


class CompletionSectionsTest(unittest.TestCase):
    """Matrix always, complete-phases table only when some phase is incomplete."""

    def test_matrix_and_complete_phases(self) -> None:
        matrix, complete = _benchmark(pooled=["Q1"])._build_completion_sections(is_multitenant=False)
        self.assertEqual(matrix.heading, "Query Completion per Phase")
        self.assertEqual(matrix.dataframe.loc["c-1-2"].to_dict(),
                         {"pods": 2, "Title 1": "2/2", "Title 18": "1/2", "complete": "no"})
        self.assertEqual(complete.heading, "Per Phase (Complete Phases Only)")
        self.assertIn("Left out: c-1-2", complete.lines[-1])

    def test_all_complete_shows_matrix_only(self) -> None:
        benchmark = _benchmark(pooled=["Q1", "Q18"])
        benchmark.evaluator.get_query_completion.return_value = _completion().assign(Q18=True)
        sections = benchmark._build_completion_sections(is_multitenant=False)
        self.assertEqual([s.heading for s in sections], ["Query Completion per Phase"])

    def test_failure_events_per_incomplete_phase(self) -> None:
        events = _benchmark(pooled=["Q1"])._failure_events()
        self.assertEqual([(e.phase, e.text) for e in events], [("c-1-2", "queries failed: Q18 in 1 of 2 pods")])


class CompleteLatencySectionTest(unittest.TestCase):
    """Per-query latencies over the complete phases, only when some phase failed."""

    def test_section_uses_only_complete_connections(self) -> None:
        benchmark = _benchmark(pooled=["Q1"])
        benchmark.evaluator.get_complete_connections.side_effect = DbmsBenchmarkerEvaluator.get_complete_connections
        benchmark.evaluator.get_query_latencies.return_value = pd.DataFrame(
            {"Title 1": [10.0], "Title 18": [20.0]}, index=["c-1-1-1-1"])
        section = benchmark._build_complete_latency_section()
        benchmark.evaluator.get_query_latencies.assert_called_once_with(
            query_titles=True, dbms_filter=["c-1-1-1-1"])
        self.assertEqual(section.heading, "Latency of Timer Execution [ms] (Complete Phases Only)")
        self.assertEqual(list(section.dataframe.columns), ["c-1-1-1-1"])
        self.assertIn("Left out: c-1-2", section.lines[-1])

    def test_no_section_when_every_phase_is_complete(self) -> None:
        benchmark = _benchmark(pooled=["Q1", "Q18"])
        benchmark.evaluator.get_query_completion.return_value = _completion().assign(Q18=True)
        benchmark.evaluator.get_complete_connections.side_effect = DbmsBenchmarkerEvaluator.get_complete_connections
        self.assertIsNone(benchmark._build_complete_latency_section())
        benchmark.evaluator.get_query_latencies.assert_not_called()


class ThroughputTest(unittest.TestCase):
    """Throughput@Size counts every successful run, not each query once."""

    @staticmethod
    def _pods(**extra) -> pd.DataFrame:
        return pd.DataFrame({
            "configuration": ["c", "c"], "phase": ["c-1-1", "c-1-1"], "job": ["c-1-1-1", "c-1-1-1"],
            "connection": ["c-1-1-1-1", "c-1-1-1-2"], "experiment_run": [1, 1], "client": [1, 1],
            "benchmark_run": [1, 1], "code": [1, 1], "pod_count": [1, 1], "SF": [10.0, 10.0],
            "num_of_queries": [3, 3], "time [s]": [100.0, 200.0], "Geo Times [s]": [1.0, 1.0],
            "Power@Size [~Q/h]": [1.0, 1.0], "Throughput@Size": [0.0, 0.0], "tenant_id": [-1, -1], **extra,
        }, index=["c-1-1-1-1", "c-1-1-1-2"])

    @staticmethod
    def _aggregate(df: pd.DataFrame) -> pd.Series:
        evaluator = DbmsBenchmarkerEvaluator.__new__(DbmsBenchmarkerEvaluator)
        evaluator.evaluation = mock.Mock()
        return evaluator.benchmarking_aggregate_by_parallel_pods(df).iloc[0]

    def test_runs_are_counted(self) -> None:
        # 3 queries x 2 runs per pod, one run of the second pod failed: 6 + 5 executions.
        row = self._aggregate(self._pods(num_of_executions=[6, 5]))
        self.assertEqual(row["num_of_executions"], 11)
        self.assertAlmostEqual(row["Throughput@Size"], 11 * 3600. / 200. * 10, places=2)

    def test_frames_without_executions_fall_back_to_queries(self) -> None:
        row = self._aggregate(self._pods())
        self.assertAlmostEqual(row["Throughput@Size"], 6 * 3600. / 200. * 10, places=2)


class HealthSummaryCompletionTest(unittest.TestCase):
    """index.md points to the complete phases when some phase failed."""

    def test_incomplete_phases_are_pointed_to(self) -> None:
        lines = report._build_health_summary_lines(
            0, {"num_errors": 1, "num_warnings": 0, "phases_complete": 9, "phases_total": 12})
        line = next(line for line in lines if line.startswith("- Phases"))
        self.assertIn("9 of 12", line)
        self.assertIn("Per Phase (Complete Phases Only)", line)


if __name__ == "__main__":
    unittest.main()
