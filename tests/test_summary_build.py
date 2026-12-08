"""
The summary of an experiment is built once, then tested, then printed (#1041, E2).

:meth:`~bexhoma.benchmarks.base.Benchmark.build_summary` builds a
:class:`~bexhoma.export.summary.Summary` without printing,
:meth:`~bexhoma.benchmarks.base.Benchmark.record_summary_tests` records the tests
from it, and an experiment with several benchmarks gets one summary: the primary
benchmark builds it, the others add a part each, with their section and their
own tests.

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

import pandas as pd

from bexhoma.benchmarks.base import Benchmark, Section
from bexhoma.benchmarks.refresh import RefreshStreamBenchmark
from bexhoma.experiments.mixed import MixedExperiment
from bexhoma.export.summary import BenchmarkPart, Summary
from tests.test_null_benchmark import _CODE, NullBenchmark, _Experiment, _write_result_folder

__all__ = []


class _SecondEvaluator:
    """Evaluator of the second benchmark: no data, records the given tests."""

    def __init__(self, results: list) -> None:
        self.results = results

    def get_connections_of_experiment(self) -> pd.DataFrame:
        return pd.DataFrame()

    def reconstruct_workflow(self, df: pd.DataFrame) -> dict:
        return {}

    def get_summary_loading_per_run(self) -> pd.DataFrame:
        return pd.DataFrame()

    def get_summary_benchmark_per_phase(self) -> pd.DataFrame:
        return pd.DataFrame()

    def record_tests(self, experiment, df_loading, df_reduced, workflow_actual, workflow_planned, **extra) -> None:
        for passed, label in self.results:
            experiment._record_test(passed, label)


class _SecondBenchmark(Benchmark):
    """A benchmark beside the primary one: its own section and tests."""

    def __init__(self, results: list) -> None:
        super().__init__(name='second')
        self.benchmark_index = 2
        self.evaluator = _SecondEvaluator(results)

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
        self.experiment = _Experiment()
        self.with_second([(True, 'Throughput contains no 0 or NaN')])

    def with_second(self, results: list) -> None:
        self.second = _SecondBenchmark(results)
        self.experiment.benchmarks = [self.primary, self.second]

    def summarize(self) -> str:
        output = io.StringIO()
        with contextlib.redirect_stdout(output):
            MixedExperiment.show_summary(self.experiment)
        return output.getvalue()

    def test_build_prints_nothing(self) -> None:
        output = io.StringIO()
        with contextlib.redirect_stdout(output):
            summary = self.primary.build_summary(self.experiment)
        self.assertEqual(output.getvalue(), '')
        self.assertIsInstance(summary, Summary)
        self.assertIs(summary.benchmark, self.primary)
        self.assertEqual([s.heading for s in summary.document], ['Workflow', 'Loading', 'Benchmarking', 'second'])
        self.assertEqual([part.benchmark for part in summary.parts], [self.second])

    def test_tests_are_recorded_from_the_summary(self) -> None:
        summary = self.primary.build_summary(self.experiment)
        self.assertEqual(summary.tests, [])
        self.primary.record_summary_tests(self.experiment, summary)
        self.assertTrue(summary.tests)
        self.assertEqual(summary.tests, self.experiment._test_results)

    def test_one_summary_per_experiment(self) -> None:
        """Every benchmark in one summary: one header, one list of tests."""
        text = self.summarize()
        self.assertEqual(text.count('### Tests'), 1)
        self.assertIn('\n### second\n', text)
        self.assertLess(text.index('### Benchmarking'), text.index('### second'))
        self.assertLess(text.index('### second'), text.index('### Tests'))

    def test_tests_of_the_second_benchmark_are_named_after_it(self) -> None:
        text = self.summarize()
        self.assertIn('* TEST passed: second: Throughput contains no 0 or NaN', text)

    def test_a_failure_of_the_second_benchmark_fails_the_summary(self) -> None:
        self.with_second([(False, 'Throughput contains 0 or NaN')])
        text = self.summarize()
        self.assertIn('* TEST failed: second: Throughput contains 0 or NaN', text)
        self.assertEqual(self.experiment._tests_failed, 1)

    def test_a_test_the_experiment_already_has_is_not_repeated(self) -> None:
        """The workflow covers all benchmarks; the same result is not listed twice."""
        self.with_second([(True, 'Workflow as planned'), (False, 'Workflow as planned extra')])
        text = self.summarize()
        self.assertEqual(text.count('Workflow as planned\n'), 1)
        self.assertNotIn('second: Workflow as planned\n', text)
        self.assertIn('* TEST failed: second: Workflow as planned extra', text)


class _RefreshEvaluator:
    """Evaluator of a refresh stream in benchmark_run 2."""

    def is_own_benchmark(self, configuration: str, client: int, benchmark_run: int) -> bool:
        return benchmark_run == 2


class RefreshStreamTestsTest(unittest.TestCase):
    """The refresh stream's own test: every job has a duration."""

    def results(self, rows: list) -> list:
        benchmark = RefreshStreamBenchmark(name='refresh')
        benchmark.evaluator = _RefreshEvaluator()
        experiment = _Experiment()
        df = pd.DataFrame(rows, columns=['configuration', 'client', 'benchmark_run', 'job', 'benchmark_duration'])
        benchmark.record_part_tests(experiment, BenchmarkPart(benchmark=benchmark, df_connections=df))
        return experiment._test_results

    def test_every_job_with_a_duration_passes(self) -> None:
        self.assertEqual(self.results([['PG-1', 1, 1, 'pg-1-1-1-1', 10.0], ['PG-1', 1, 2, 'pg-1-1-1-2', 0.0]]),
                         [(True, 'Every job has a duration')])

    def test_a_job_without_a_duration_fails(self) -> None:
        self.assertEqual(self.results([['PG-1', 1, 2, 'pg-1-1-1-2', None], ['PG-1', 2, 2, 'pg-1-1-2-2', 3.0]]),
                         [(False, 'Jobs without a duration: pg-1-1-1-2')])

    def test_no_refresh_stream_records_nothing(self) -> None:
        """A summary afterwards adds the refresh stream to experiments that had none."""
        self.assertEqual(self.results([['PG-1', 1, 1, 'pg-1-1-1-1', 10.0]]), [])
        self.assertEqual(self.results([]), [])


if __name__ == '__main__':
    unittest.main()
