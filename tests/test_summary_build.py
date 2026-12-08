"""
The summary of an experiment is built once, then tested, then printed (#1041, E2).

:meth:`~bexhoma.benchmarks.base.Benchmark.build_summary` builds a
:class:`~bexhoma.export.summary.Summary` without printing,
:meth:`~bexhoma.benchmarks.base.Benchmark.record_summary_tests` records the tests
from it, and an experiment with several benchmarks gets one summary: the primary
benchmark builds it, the others add their sections.

Uses the null benchmark and its synthetic result folder of
:mod:`tests.test_null_benchmark`.

Authors: Patrick K. Erdelt
Copyright (C) 2026 Patrick K. Erdelt
SPDX-License-Identifier: AGPL-3.0-or-later
See LICENSE for details.
"""
import contextlib
import io
import tempfile
import unittest

from bexhoma.benchmarks.base import Benchmark, Section
from bexhoma.experiments.mixed import MixedExperiment
from bexhoma.export.summary import Summary
from tests.test_null_benchmark import _CODE, NullBenchmark, _Experiment, _write_result_folder

__all__ = []


class _SecondBenchmark(Benchmark):
    """A benchmark beside the primary one: only its own section."""

    def create_evaluator(self, code: str, path: str, benchmark_run: int):
        return None

    def configure_workload(self, experiment, parameter: dict) -> None:
        pass

    def show_summary(self, experiment, write_report: bool = False) -> None:
        raise AssertionError("a benchmark beside the primary one has no summary of its own")

    def show_summary_section(self, experiment) -> Section:
        return Section(heading=self.name, level=3, lines=["* own results"])


class SummaryBuildTest(unittest.TestCase):

    def setUp(self) -> None:
        self.root = tempfile.TemporaryDirectory()
        self.addCleanup(self.root.cleanup)
        _write_result_folder(self.root.name)
        self.primary = NullBenchmark(name='null')
        self.primary.benchmark_index = 1
        self.primary.evaluator = self.primary.create_evaluator(code=_CODE, path=self.root.name, benchmark_run=1)
        self.second = _SecondBenchmark(name='second')
        self.second.benchmark_index = 2
        self.experiment = _Experiment()
        self.experiment.benchmarks = [self.primary, self.second]

    def test_build_prints_nothing(self) -> None:
        output = io.StringIO()
        with contextlib.redirect_stdout(output):
            summary = self.primary.build_summary(self.experiment)
        self.assertEqual(output.getvalue(), '')
        self.assertIsInstance(summary, Summary)
        self.assertIs(summary.benchmark, self.primary)
        self.assertEqual([s.heading for s in summary.document], ['Workflow', 'Loading', 'Benchmarking', 'second'])

    def test_tests_are_recorded_from_the_summary(self) -> None:
        summary = self.primary.build_summary(self.experiment)
        self.assertEqual(summary.tests, [])
        self.primary.record_summary_tests(self.experiment, summary)
        self.assertTrue(summary.tests)
        self.assertEqual(summary.tests, self.experiment._test_results)

    def test_one_summary_per_experiment(self) -> None:
        """Every benchmark in one summary: one header, one list of tests."""
        output = io.StringIO()
        with contextlib.redirect_stdout(output):
            MixedExperiment.show_summary(self.experiment)
        text = output.getvalue()
        self.assertEqual(text.count('### Tests'), 1)
        self.assertIn('\n### second\n', text)
        self.assertLess(text.index('### Benchmarking'), text.index('### second'))
        self.assertLess(text.index('### second'), text.index('### Tests'))


if __name__ == '__main__':
    unittest.main()
