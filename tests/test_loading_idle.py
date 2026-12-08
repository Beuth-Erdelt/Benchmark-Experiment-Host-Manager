"""
Tests for the idle check of a running load (#1003, step 3 of dev/plan-quality-audit.md section 3).

A load that makes no progress (lock wait, deadlock, hung connection) changes no
label and no pod state, so before it hung the experiment until someone stopped
it. Now the CPU of its SUT and loading pods is sampled; when they stay idle for
``-lit`` minutes, the load is aborted with a reason.

Authors: Patrick K. Erdelt
Copyright (C) 2026 Patrick K. Erdelt
SPDX-License-Identifier: AGPL-3.0-or-later
See LICENSE for details.
"""
import contextlib
import io
import types
import unittest
from datetime import datetime, timedelta
from unittest import mock

from bexhoma import environment
from bexhoma.cli_args import make_base_parser
from bexhoma.experiments import base, main_loop
from bexhoma.experiments.base import ExperimentBase
from bexhoma.loading_idle import (LOADING_IDLE_CPU_CORES, LOADING_IDLE_MINUTES, IdleWatch, cpu_cores_from_result,
                                  loading_cpu_query)
from bexhoma.experiments.main_loop import MainLoop
from bexhoma.experiments.results import ResultStore

T0 = datetime(2026, 11, 30, 12, 0, 0)


def minutes(n: float) -> datetime:
    return T0 + timedelta(minutes=n)


class IdleWatchTest(unittest.TestCase):

    def test_idle_for_the_whole_time_ends_the_load(self):
        watch = IdleWatch(minutes=15)
        self.assertFalse(watch.update(minutes(0), 0.01))
        self.assertFalse(watch.update(minutes(14), 0.0))
        self.assertTrue(watch.update(minutes(15), 0.02))

    def test_activity_starts_the_count_again(self):
        """A long COPY with a short pause in between is not idle."""
        watch = IdleWatch(minutes=15)
        watch.update(minutes(0), 0.0)
        watch.update(minutes(10), 3.5)
        self.assertFalse(watch.update(minutes(20), 0.0))
        self.assertTrue(watch.update(minutes(35), 0.0))

    def test_unknown_is_no_evidence(self):
        """No value (no samples yet, Prometheus unreachable) neither ends nor resets the count."""
        watch = IdleWatch(minutes=15)
        watch.update(minutes(0), 0.0)
        self.assertFalse(watch.update(minutes(10), None))
        self.assertEqual(watch.unknown, 1)
        self.assertTrue(watch.update(minutes(16), 0.0))
        self.assertEqual(watch.unknown, 0)

    def test_sampled_once_a_minute(self):
        watch = IdleWatch()
        self.assertTrue(watch.due(minutes(0)))
        watch.update(minutes(0), 1.0)
        self.assertFalse(watch.due(minutes(0.5)))
        self.assertTrue(watch.due(minutes(1)))


class QueryTest(unittest.TestCase):

    def test_query_names_all_pods_escaped_for_promql(self):
        query = loading_cpu_query(['bexhoma-sut-pg-1-42', 'bexhoma-loading-pg-1-42-1-abc'], 'ns')
        self.assertIn(r'bexhoma\\-sut\\-pg\\-1\\-42|bexhoma\\-loading', query)
        self.assertIn('namespace="ns"', query)
        self.assertTrue(query.startswith('sum(irate(container_cpu_usage_seconds_total{'))

    def test_result(self):
        self.assertIsNone(cpu_cores_from_result([]))
        self.assertIsNone(cpu_cores_from_result([{'value': [0, 'NaN']}]))
        self.assertIsNone(cpu_cores_from_result([{'metric': {}}]))
        self.assertEqual(cpu_cores_from_result([{'value': [0, '0.25']}]), 0.25)


class ExperimentIdleCheckTest(unittest.TestCase):
    """MainLoop._loading_abort_reason() with the idle check."""

    def experiment(self, monitoring=True, idle_minutes=LOADING_IDLE_MINUTES):
        e = ExperimentBase.__new__(ExperimentBase)
        e.results = ResultStore(e)
        e.main_loop = MainLoop(e)
        e.monitoring_active = monitoring
        e.max_loading_idle_minutes = idle_minutes
        e.max_loading_minutes = None
        e.cluster = types.SimpleNamespace(
            namespace='ns',
            jobs=types.SimpleNamespace(get_jobs=lambda **kw: [], get_job_failed=lambda job: False),
            api=types.SimpleNamespace(
                get_pods=lambda **kw: {'sut': ['sut-pod'], 'loading': ['loader-pod']}.get(kw['component'], [])
                if kw.get('status') is None else []))
        config = types.SimpleNamespace(
            configuration='PostgreSQL-1', appname='bexhoma', code='42', loading_failed_fatal='',
            loading_started=True, loading_finished=False, loading_started_at=None)
        return e, config

    def run_passes(self, e, config, cpu_values, step_minutes=1.0):
        reasons = []
        with mock.patch.object(environment, 'query_prometheus',
                               side_effect=[[{'value': [0, str(v)]}] if v is not None else [] for v in cpu_values]):
            for i in range(len(cpu_values)):
                reasons.append(e.main_loop._loading_abort_reason(config, minutes(i * step_minutes)))
        return reasons

    def test_idle_load_is_aborted(self):
        e, config = self.experiment()
        reasons = self.run_passes(e, config, [0.0] * 16)
        self.assertIsNone(reasons[14])
        self.assertIn('made no progress', reasons[15])
        self.assertIn(f'less than {LOADING_IDLE_CPU_CORES} CPUs for {LOADING_IDLE_MINUTES} minutes', reasons[15])

    def test_busy_load_goes_on(self):
        e, config = self.experiment()
        self.assertEqual(self.run_passes(e, config, [2.0] * 30), [None] * 30)

    def test_query_names_the_sut_and_loading_pods(self):
        e, config = self.experiment()
        with mock.patch.object(environment, 'query_prometheus', return_value=[]) as query:
            e.main_loop._loading_abort_reason(config, T0)
        self.assertIn('sut\\\\-pod|loader\\\\-pod', query.call_args.args[1])

    def test_without_monitoring_nothing_is_queried(self):
        e, config = self.experiment(monitoring=False)
        with mock.patch.object(environment, 'query_prometheus') as query:
            self.assertIsNone(e.main_loop._loading_abort_reason(config, T0))
        query.assert_not_called()

    def test_switched_off(self):
        e, config = self.experiment(idle_minutes=0)
        with mock.patch.object(environment, 'query_prometheus') as query:
            self.assertIsNone(e.main_loop._loading_abort_reason(config, T0))
        query.assert_not_called()

    def test_unreadable_cpu_is_reported_once_and_never_aborts(self):
        e, config = self.experiment()
        out = io.StringIO()
        with mock.patch.object(environment, 'query_prometheus', side_effect=EnvironmentError('no dashboard pod')), \
                contextlib.redirect_stdout(out):
            reasons = [e.main_loop._loading_abort_reason(config, minutes(i)) for i in range(30)]
        self.assertEqual(reasons, [None] * 30)
        self.assertEqual(out.getvalue().count('could not read the CPU'), 1)
        self.assertIn('no dashboard pod', out.getvalue())

    def test_finished_load_forgets_its_watch(self):
        e, config = self.experiment()
        self.run_passes(e, config, [0.0] * 10)
        config.loading_finished = True
        e.main_loop._loading_abort_reason(config, minutes(10))
        self.assertIsNone(config.loading_idle_watch)


class CliTest(unittest.TestCase):

    def test_flag(self):
        args = make_base_parser().parse_args(['-lit', '30'])
        self.assertEqual(args.loading_idle_timeout, 30)
        self.assertIsNone(make_base_parser().parse_args([]).loading_idle_timeout)
        self.assertEqual(main_loop.LOADING_IDLE_UNKNOWN_WARN, 5)


if __name__ == '__main__':
    unittest.main()
