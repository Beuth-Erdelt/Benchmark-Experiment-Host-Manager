"""Tests for :mod:`agent.harness.observations`: report values checked cell by cell (#1109).

Authors: Patrick K. Erdelt
Copyright (C) 2026 Patrick K. Erdelt
SPDX-License-Identifier: AGPL-3.0-or-later
See LICENSE for details.
"""
from __future__ import annotations

import unittest

from agent.harness import observations

#: A benchmarking page as the report writes it: Phase Factors first, then the
#: per-phase table that names each phase in a phase column.
_PAGE = """\
### Benchmarking

#### Phase Factors

| phase | configuration | experiment_run | client | pods | host_limits_cpu |
|:--|:--|--:|--:|--:|--:|
| citus-1-1-1 | citus-1 | 1 | 1 | 1 | 2 |
| citus-1-1-2 | citus-1 | 1 | 2 | 2 | 4 |
| citus-1-2-1 | citus-1 | 2 | 1 | 1 | 2 |

#### Per Phase

| DBMS | phase | experiment_run | client | pod_count | Throughput (requests/second) | errors |
|:--|:--|--:|--:|--:|--:|--:|
| citus-1-1-1 | [citus-1-1-1](connections.md#citus-1-1-1) | 1 | 1 | 1 | 1458.35 | 0 |
| citus-1-1-2 | citus-1-1-2 | 1 | 2 | 2 | 1372.72 | 1 |
| citus-1-2-1 | citus-1-2-1 | 2 | 1 | 1 | 1460.10 | n/a |

### Latency

| phase | Geo Times [s] |
|---|---|
| citus-1-1-1 | 0.25 |
"""


class SourceAndUnitTest(unittest.TestCase):

    def test_a_source_is_a_page_and_a_heading(self) -> None:
        self.assertEqual(observations.split_source("report/benchmarking.md#Per Phase"),
                         ("report/benchmarking.md", "Per Phase"))
        # The heading may be written with its Markdown level.
        self.assertEqual(observations.split_source("report/benchmarking.md#### Per Phase"),
                         ("report/benchmarking.md", "Per Phase"))
        for source in ("report/benchmarking.md", "#Per Phase", "report/benchmarking.md#"):
            with self.subTest(source):
                self.assertIsNone(observations.split_source(source))

    def test_the_unit_is_read_off_the_column_name(self) -> None:
        cases = {
            "Throughput (requests/second)": "requests/second",
            "Geo Times [s]": "s",
            "[OVERALL].Throughput(ops/sec)": "ops/sec",
            "Power@Size [~Q/h]": "~Q/h",
            "Throughput@Size": None,
            "errors": None,
        }
        for metric, unit in cases.items():
            with self.subTest(metric):
                self.assertEqual(observations.unit_of(metric), unit)


class VerifyTest(unittest.TestCase):

    def verify(self, condition, value, metric="Throughput (requests/second)",
               heading="Per Phase"):
        """Return only the refusal; the matched row is tested on its own."""
        return observations.verify(_PAGE, heading, metric, condition, value)[0]

    def row(self, condition, value, metric="Throughput (requests/second)",
            heading="Per Phase"):
        refusal, match = observations.verify(_PAGE, heading, metric, condition, value)
        self.assertIsNone(refusal)
        return match["row"]

    def test_a_row_is_picked_by_its_phase_even_behind_a_link(self) -> None:
        self.assertIsNone(self.verify({"phase": "citus-1-1-1"}, 1458.35))

    def test_a_row_is_picked_by_the_factor_the_experiment_varied(self) -> None:
        """Phase Factors columns join the per-phase table on its phase column."""
        self.assertIsNone(self.verify({"host_limits_cpu": 4}, 1372.72))
        self.assertIsNone(self.verify({"host_limits_cpu": "2", "experiment_run": 2}, 1460.1))

    def test_a_quote_may_round_what_the_report_shows(self) -> None:
        for value in (1458.35, 1458.4, 1458, 1458.3):
            with self.subTest(value):
                self.assertIsNone(self.verify({"phase": "citus-1-1-1"}, value))

    def test_a_value_the_report_does_not_show_is_refused(self) -> None:
        for value in (1458.5, 1500, 145.835):
            with self.subTest(value):
                refusal = self.verify({"phase": "citus-1-1-1"}, value)
                self.assertEqual(refusal["kind"], "value_mismatch")
                self.assertEqual(refusal["shown"], "1458.35")

    def test_a_cell_without_a_number_matches_no_value(self) -> None:
        refusal = self.verify({"phase": "citus-1-2-1"}, 0, metric="errors")
        self.assertEqual(refusal["kind"], "value_mismatch")

    def test_a_condition_must_pick_exactly_one_row(self) -> None:
        several = self.verify({"host_limits_cpu": 2}, 1458.35)
        self.assertEqual(several["kind"], "several_rows")
        self.assertEqual(several["phases"], ["citus-1-1-1", "citus-1-2-1"])
        self.assertEqual(self.verify({"host_limits_cpu": 8}, 1458.35)["kind"], "no_row")
        self.assertEqual(self.verify({}, 1458.35)["kind"], "several_rows")

    def test_unknown_columns_and_tables_are_named(self) -> None:
        unknown_metric = self.verify({"phase": "citus-1-1-1"}, 1, metric="Throughput")
        self.assertEqual(unknown_metric["kind"], "unknown_metric")
        self.assertIn("host_limits_cpu", unknown_metric["columns"])
        self.assertEqual(self.verify({"cores": 4}, 1)["kind"], "unknown_condition")
        self.assertEqual(self.verify({}, 1, heading="Per Query")["kind"], "no_table")

    def test_a_missing_table_names_the_tables_the_page_has(self) -> None:
        """GLM cited a heading that holds no table of its own (#1112); the
        refusal names the page's tables, those containing the cited text first."""
        page = _PAGE.replace("### Latency\n", "### Per Phase Totals\n\nNo rows.\n\n### Latency\n")
        near = observations.verify(page, "Phase", "x", {}, 1)[0]["error"]
        self.assertIn("headings that hold a table and contain it: 'Phase Factors', 'Per Phase'",
                      near)
        elsewhere = self.verify({}, 1, heading="Per Query")["error"]
        self.assertIn("headings that hold a table on this page:", elsewhere)
        self.assertIn("'Latency'", elsewhere)

    def test_every_table_with_a_phase_column_offers_the_factors(self) -> None:
        self.assertIsNone(self.verify({"host_limits_cpu": 2}, 0.25,
                                      metric="Geo Times [s]", heading="Latency"))
        # The Phase Factors table itself can be quoted, too.
        self.assertIsNone(self.verify({"phase": "citus-1-1-2"}, 4,
                                      metric="host_limits_cpu", heading="Phase Factors"))

    def test_a_table_without_a_phase_column_keeps_its_own_columns(self) -> None:
        page = "#### Loading\n\n| configuration | time_load [s] |\n|---|---|\n| citus-1 | 120.5 |\n"
        self.assertEqual(observations.verify(
            page, "Loading", "time_load [s]", {"configuration": "citus-1"}, 120.5),
            (None, {"row": {"configuration": "citus-1"}, "phase": None,
                    "metric": "time_load [s]", "unit": "s"}))

    def test_the_same_row_has_one_name_however_it_was_picked(self) -> None:
        """The comparison key does not depend on the columns a model chose."""
        by_factor = self.row({"host_limits_cpu": 4}, 1372.72)
        by_name = self.row({"DBMS": "citus-1-1-2"}, 1372.72)
        by_place = self.row({"experiment_run": 1, "client": 2}, 1372.72)
        self.assertEqual(by_factor, {"phase": "citus-1-1-2"})
        self.assertEqual(by_factor, by_name)
        self.assertEqual(by_factor, by_place)

    def test_a_row_is_named_by_the_first_column_that_tells_rows_apart(self) -> None:
        page = ("#### Queries\n\n| DBMS | query | latency [ms] |\n|---|---|---|\n"
                "| a | Q1 | 3 |\n| a | Q2 | 4 |\n| b | Q1 | 5 |\n")
        # Neither DBMS nor query alone tells the rows apart: all own columns but
        # the metric name the row.
        self.assertEqual(
            observations.verify(page, "Queries", "latency [ms]", {"DBMS": "b"}, 5)[1]["row"],
            {"DBMS": "b", "query": "Q1"})
        page = ("#### Queries\n\n| DBMS | query | latency [ms] |\n|---|---|---|\n"
                "| a | Q1 | 3 |\n| a | Q2 | 4 |\n")
        self.assertEqual(
            observations.verify(page, "Queries", "latency [ms]", {"query": "Q2"}, 4)[1]["row"],
            {"query": "Q2"})

    def test_a_cell_names_its_phase_metric_and_unit(self) -> None:
        refusal, match = observations.verify(
            _PAGE, "Per Phase", "Throughput (requests/second)", {"host_limits_cpu": 4}, 1372.72)
        self.assertIsNone(refusal)
        self.assertEqual(match, {
            "row": {"phase": "citus-1-1-2"}, "phase": "citus-1-1-2",
            "metric": "Throughput (requests/second)", "unit": "requests/second"})

    def test_a_table_with_a_column_per_connection_holds_one_metric(self) -> None:
        """The latency table: one row per query, one column per connection."""
        page = _PAGE + (
            "\n### Latency of Timer Execution [ms]\n\n"
            "| Queries | citus-1-1-1-1-1 | citus-1-1-2-1-1 | citus-1-1-2-1-2 |\n"
            "|---|---|---|---|\n"
            "| Pricing Summary Report (TPC-H Q1) | 11068.40 | 18382.62 | 17648.61 |\n")
        refusal, match = observations.verify(
            page, "Latency of Timer Execution [ms]", "citus-1-1-2-1-2",
            {"Queries": "Pricing Summary Report (TPC-H Q1)"}, 17648.61)
        self.assertIsNone(refusal)
        self.assertEqual(match, {
            "row": {"Queries": "Pricing Summary Report (TPC-H Q1)",
                    "connection": "citus-1-1-2-1-2"},
            "phase": "citus-1-1-2", "metric": "Latency of Timer Execution [ms]",
            "unit": "ms"})
        # Quoted the way it is filed: the heading as metric, the column as connection.
        heading = "Latency of Timer Execution [ms]"
        refusal, filed = observations.verify(
            page, heading, heading, {"Queries": "Pricing Summary Report (TPC-H Q1)",
                                     "connection": "citus-1-1-2-1-2"}, 17648.61)
        self.assertIsNone(refusal)
        self.assertEqual(filed, match)
        refusal, _ = observations.verify(
            page, heading, heading, {"Queries": "Pricing Summary Report (TPC-H Q1)"},
            17648.61)
        self.assertEqual(refusal["kind"], "unknown_metric")
        self.assertIn("condition.connection", refusal["error"])

    def test_each_phase_has_its_concurrency(self) -> None:
        self.assertEqual(observations.phase_concurrency(_PAGE),
                         {"citus-1-1-1": 1, "citus-1-2-1": 1, "citus-1-1-2": 2})
        threads = ("#### Per Phase\n\n| phase | pod_count | threads |\n|---|---|---|\n"
                   "| a-1-1-1 | 2 | 64 |\n")
        self.assertEqual(observations.phase_concurrency(threads), {"a-1-1-1": 64})
        self.assertEqual(observations.phase_concurrency("no table"), {})


#: Each phase's factor levels, as the gate decodes them for the page above.
_SETUP = {
    "citus-1-1-1": {"system": "Citus", "cpu": 2.0, "memory": 64.0, "concurrency": 1.0},
    "citus-1-1-2": {"system": "Citus", "cpu": 4.0, "memory": 64.0, "concurrency": 2.0},
    "citus-1-2-1": {"system": "Citus", "cpu": 2.0, "memory": 64.0, "concurrency": 1.0},
}


class FactorConditionTest(unittest.TestCase):
    """A row may be picked by the factor names the claims use (#1109)."""

    def verify(self, condition, value=1372.72, setup=_SETUP.get):
        return observations.verify(_PAGE, "Per Phase", "Throughput (requests/second)",
                                   condition, value, setup)

    def test_a_row_is_picked_by_factor_levels(self) -> None:
        refusal, match = self.verify({"system": "citus", "cpu": 4, "concurrency": 2})
        self.assertIsNone(refusal)
        self.assertEqual(match["row"], {"phase": "citus-1-1-2"})

    def test_levels_compare_as_quantities_and_names(self) -> None:
        for condition in ({"cpu": "4000m"}, {"cpu": "4", "memory": "64Gi"},
                          {"memory": "64Gi", "concurrency": 2.0}):
            with self.subTest(condition):
                self.assertIsNone(self.verify(condition)[0])

    def test_factors_mix_with_columns(self) -> None:
        refusal, match = self.verify({"cpu": 2, "experiment_run": 2}, 1460.10)
        self.assertIsNone(refusal)
        self.assertEqual(match["row"], {"phase": "citus-1-2-1"})

    def test_a_repeated_phase_needs_its_run(self) -> None:
        refusal, _ = self.verify({"cpu": 2}, 1458.35)
        self.assertEqual(refusal["kind"], "several_rows")
        self.assertIn("experiment_run", refusal["error"])

    def test_the_mean_over_the_repetitions_of_a_phase_is_an_observation(self) -> None:
        # citus-1-1-1 and citus-1-2-1 are the two runs of one phase: 1458.35, 1460.10.
        for condition, value in (({"cpu": 2}, 1459.23), ({"cpu": 2}, 1459.2),
                                 ({"phase": "citus-1-*-1"}, 1459.23)):
            with self.subTest(condition=condition, value=value):
                refusal, match = self.verify(condition, value)
                self.assertIsNone(refusal)
                self.assertEqual(match["row"], {"phase": "citus-1-*-1"})
                self.assertEqual((match["aggregate"], match["repetitions"]), ("mean", 2))
                # Its factor levels are those of one of the runs.
                self.assertEqual(match["phase"], "citus-1-1-1")

    def test_only_the_mean_of_all_repetitions_of_one_phase_counts(self) -> None:
        # Not the mean: still several rows, with the mean to quote.
        refusal, _ = self.verify({"cpu": 2}, 1459.9)
        self.assertEqual(refusal["kind"], "several_rows")
        self.assertIn("repetitions of citus-1-*-1: quote their mean", refusal["error"])
        # Rows of different phases are no repetitions, whatever their mean.
        refusal, _ = self.verify({}, round((1458.35 + 1372.72 + 1460.10) / 3, 2))
        self.assertEqual(refusal["kind"], "several_rows")
        self.assertNotIn("repetitions", refusal["error"])

    def test_a_mismatch_says_which_repetition_or_mean_the_value_is(self) -> None:
        refusal, _ = self.verify({"phase": "citus-1-1-1"}, 1459.23)
        self.assertEqual(refusal["kind"], "value_mismatch")
        self.assertIn("1459.23 is the mean of the 2 repetitions of citus-1-*-1", refusal["error"])
        refusal, _ = self.verify({"phase": "citus-1-1-1"}, 1460.10)
        self.assertIn("1460.1 is in citus-1-2-1, experiment_run 2", refusal["error"])
        # A phase that ran once has no repetitions to point to.
        refusal, _ = self.verify({"phase": "citus-1-1-2"}, 1.0)
        self.assertEqual(refusal["error"], "the report shows 1372.72 there, not 1.0")

    def test_an_unknown_name_lists_columns_and_factors(self) -> None:
        refusal, _ = self.verify({"storage_class": "ssd"})
        self.assertEqual(refusal["kind"], "unknown_condition")
        self.assertEqual(refusal["factors"], ["concurrency", "cpu", "memory", "system"])
        self.assertIn("besides its columns", refusal["error"])

    def test_without_setup_factor_names_stay_unknown(self) -> None:
        refusal, _ = self.verify({"cpu": 4}, setup=None)
        self.assertEqual(refusal["kind"], "unknown_condition")
        self.assertNotIn("factors", refusal)

    def test_every_table_with_a_phase_column_takes_factors(self) -> None:
        refusal, match = observations.verify(_PAGE, "Latency", "Geo Times [s]",
                                             {"cpu": 2}, 0.25, _SETUP.get)
        self.assertIsNone(refusal)
        self.assertEqual(match["row"], {"phase": "citus-1-1-1"})
        page = "#### Plain\n\n| DBMS | value |\n|---|---|\n| citus | 3 |\n"
        refusal, _ = observations.verify(page, "Plain", "value", {"cpu": 2}, 3, _SETUP.get)
        self.assertEqual(refusal["kind"], "unknown_condition")


if __name__ == "__main__":
    unittest.main()
