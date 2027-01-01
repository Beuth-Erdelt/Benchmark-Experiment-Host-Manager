"""
Unit tests for the time limit of all runs of a query together (``-xmt``, #1239):
the option, the setting for DBMSBenchmarker (``maxTime`` of a query), the
workload description, and the queries that reached the limit in the summary.

Authors: Patrick K. Erdelt
Copyright (C) 2027 Patrick K. Erdelt
SPDX-License-Identifier: AGPL-3.0-or-later
See LICENSE for details.
"""
from __future__ import annotations

import contextlib
import importlib
import io
import types
import unittest
from unittest import mock

import numpy as np
import pandas as pd

from bexhoma.benchmarks.clickbench.benchmark import first_and_hot_runs
from bexhoma.benchmarks.dbmsbenchmarker.evaluator import DbmsBenchmarkerEvaluator
from bexhoma.benchmarks.tpch.benchmark import TPCH
from bexhoma.experiments.base import ExperimentBase


class OptionTest(unittest.TestCase):
    """The experiments that run DBMSBenchmarker with ``-xqr`` have the option."""

    BENCHMARKS = ("tpch", "tpcds", "ssb", "clickbench")

    @staticmethod
    def _parser(name: str):
        return importlib.import_module(f"bexhoma.benchmarks.{name}.cli").build_parser()

    def test_default_is_no_limit(self) -> None:
        for name in self.BENCHMARKS:
            with self.subTest(name):
                self.assertEqual(self._parser(name).parse_args(["run"]).max_time, 0)

    def test_limit(self) -> None:
        for name in self.BENCHMARKS:
            with self.subTest(name):
                self.assertEqual(self._parser(name).parse_args(["run", "-xmt", "900"]).max_time, 900)

    def test_invalid_limit_is_refused(self) -> None:
        for value in ("-5", "1.5", "abc"):
            with self.subTest(value), contextlib.redirect_stderr(io.StringIO()) as stderr:
                with self.assertRaises(SystemExit):
                    self._parser("tpch").parse_args(["run", f"--xmax-time={value}"])
                self.assertIn("is no time limit", stderr.getvalue())


def _experiment() -> ExperimentBase:
    experiment = ExperimentBase.__new__(ExperimentBase)
    experiment.query_management = {}
    experiment.workload = {"info": ""}
    experiment.monitoring_metric_overrides = {}
    experiment.cluster = mock.Mock()
    return experiment


class SettingTest(unittest.TestCase):
    """The limit is a setting of every query, with and without monitoring."""

    def _settings(self, monitoring: bool, **kwargs) -> dict:
        experiment = _experiment()
        args = types.SimpleNamespace(monitoring=monitoring, monitoring_cluster=False, monitoring_app=False)
        experiment._set_monitoring(args, 3, False, **kwargs)
        self.assertEqual(experiment.query_management["numRun"], 3)
        return experiment.query_management

    def test_limit(self) -> None:
        for monitoring in (False, True):
            with self.subTest(monitoring=monitoring):
                self.assertEqual(self._settings(monitoring, max_time=900)["maxTime"], 900)

    def test_no_limit_leaves_the_queries_as_they_are(self) -> None:
        for monitoring in (False, True):
            with self.subTest(monitoring=monitoring):
                self.assertNotIn("maxTime", self._settings(monitoring))
                self.assertNotIn("maxTime", self._settings(monitoring, max_time=0))


class DescriptionTest(unittest.TestCase):
    """The workload description names the limit, if there is one."""

    def _info(self, **kwargs) -> str:
        experiment = _experiment()
        experiment.resource_cells = []
        for step in ("_describe_storage", "_describe_jobs", "_describe_limits", "_describe_sut"):
            setattr(experiment, step, mock.Mock())
        experiment._describe_testbed(types.SimpleNamespace(skip_loading=False), "run", 3, **kwargs)
        return experiment.workload["info"]

    def test_limit(self) -> None:
        self.assertEqual(self._info(max_time=900),
                         "\nEach query is repeated 3 times."
                         "\nAll runs of a query together are limited to 900 s per connection (-xmt).")

    def test_no_limit(self) -> None:
        self.assertEqual(self._info(), "\nEach query is repeated 3 times.")


#: protocol['query'] as the evaluation holds it (merged over the pods), runs counted from 1
_QUERIES = {
    "1": {"maxTime": {}},
    "10": {"maxTime": {"c-1-1-1-1": {"maxTime": 5.0, "stopped": [1], "skipped": [2, 3], "error": "canceled"}}},
    "2": {"maxTime": {"c-1-1-1-1": {"maxTime": 5.0, "stopped": [3], "skipped": [], "error": "canceled"},
                      "c-1-1-1-2": {"maxTime": 5.0, "stopped": [], "skipped": [3], "error": ""},
                      # another benchmark of the same experiment code
                      "other-1-1-1-1": {"maxTime": 5.0, "stopped": [1], "skipped": [], "error": ""}}},
    # results of DBMSBenchmarker without the limit
    "3": {},
}


def _evaluator() -> DbmsBenchmarkerEvaluator:
    evaluator = DbmsBenchmarkerEvaluator.__new__(DbmsBenchmarkerEvaluator)
    evaluator.evaluation = mock.Mock()
    evaluator.evaluation.benchmarks.protocol = {"query": _QUERIES}
    evaluator.get_connection_phases = mock.Mock(return_value={"c-1-1-1-1": "c-1-1", "c-1-1-1-2": "c-1-1"})
    return evaluator


class SummaryTest(unittest.TestCase):
    """The summary lists the queries that reached the limit."""

    def test_rows(self) -> None:
        df = _evaluator().get_max_time_reached()
        self.assertEqual(list(df.columns), ["connection", "phase", "query", "limit [s]", "runs stopped", "runs skipped"])
        self.assertEqual(df.values.tolist(), [
            ["c-1-1-1-1", "c-1-1", "Q2", 5.0, 1, 0],
            ["c-1-1-1-1", "c-1-1", "Q10", 5.0, 1, 2],
            ["c-1-1-1-2", "c-1-1", "Q2", 5.0, 0, 1],
        ])

    def test_section(self) -> None:
        section = TPCH._build_max_time_section(_evaluator().get_max_time_reached())
        self.assertEqual(section.heading, "Time Limit of Queries Reached")
        self.assertEqual(list(section.dataframe.index), ["c-1-1-1-1", "c-1-1-1-1", "c-1-1-1-2"])

    def test_no_section_if_no_query_reached_the_limit(self) -> None:
        evaluator = _evaluator()
        evaluator.get_connection_phases.return_value = {}
        self.assertIsNone(TPCH._build_max_time_section(evaluator.get_max_time_reached()))


class ClickBenchRunsTest(unittest.TestCase):
    """A stopped or skipped run has no time; the hot run needs runs 2 and 3."""

    def test_missing_runs(self) -> None:
        times = pd.DataFrame([[3000.0, 2000.0, 1000.0], [3000.0, 2000.0, None], [3000.0, None, None]],
                             index=["all", "two", "one"])
        first, hot = first_and_hot_runs(times)
        self.assertEqual(first.tolist(), [3.0, 3.0, 3.0])
        self.assertEqual(hot["all"], 1.0)
        self.assertTrue(np.isnan(hot["two"]))
        self.assertTrue(np.isnan(hot["one"]))


if __name__ == "__main__":
    unittest.main()
