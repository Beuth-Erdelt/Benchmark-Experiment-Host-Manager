"""
Tests for the limit of a pending SUT (``-spt``).

A SUT pod that is never scheduled, or whose image or volume never gets ready,
would leave the main loop waiting forever. After ``-spt`` minutes the experiment
is aborted with the reason the cluster gives.

Author: Patrick K. Erdelt
Copyright (C) 2027 Patrick K. Erdelt
SPDX-License-Identifier: AGPL-3.0-or-later
See LICENSE for details.
"""
import types
import unittest
from datetime import datetime, timedelta
from unittest import mock

from bexhoma.cli_args import make_base_parser
from bexhoma.experiments import main_loop
from bexhoma.experiments.main_loop import SUT_PENDING_TIMEOUT_MINUTES, LoopPass, MainLoop

T0 = datetime(2027, 1, 1, 12, 0, 0)


class SutPendingTest(unittest.TestCase):

    def setUp(self):
        self.minute = 0.0
        self.sut = 'pending'
        self.unschedulable = None
        self.waiting = []
        self.failures = []
        self.removed = 0
        self.started = 0
        api = types.SimpleNamespace(
            get_pods=lambda **kw: ['sut-pod'],
            get_pod_unschedulable=lambda pod: self.unschedulable,
            get_pod_waiting_reasons=lambda pod: self.waiting)
        self.experiment = types.SimpleNamespace(
            cluster=types.SimpleNamespace(api=api, max_sut=None), max_sut=None,
            max_sut_pending_minutes=SUT_PENDING_TIMEOUT_MINUTES,
            results=types.SimpleNamespace(record_runtime_failure=self.failures.append),
            remove_experiment=self._remove)
        self.loop = MainLoop(self.experiment)
        self.loop._abort_loading_if_needed = lambda config, now: False
        self.loop._start_sut_or_abort = self._start
        self.config = types.SimpleNamespace(
            configuration='PostgreSQL-1', appname='bexhoma', code='42', docker='PostgreSQL',
            experiment_done=False, max_sut_dbms=None,
            status=types.SimpleNamespace(sut_pending=lambda: self.sut == 'pending',
                                         sut_running=lambda: self.sut == 'running'))
        clock = mock.patch.object(main_loop, 'datetime', types.SimpleNamespace(
            now=lambda tz=None: T0 + timedelta(minutes=self.minute)))
        clock.start()
        self.addCleanup(clock.stop)

    def _remove(self):
        self.removed += 1

    def _start(self, config):
        self.started += 1
        self.sut = 'pending'
        return True

    def work(self, minute):
        """One pass at a minute; False if the experiment was aborted."""
        self.minute = minute
        pods = dict.fromkeys(('experiment_running', 'experiment_pending', 'cluster_running', 'cluster_pending'), 0)
        return self.loop._work_on_sut_not_running(self.config, LoopPass(30, pods))

    def test_aborts_at_the_limit_with_the_reason_of_the_scheduler(self):
        self.unschedulable = (T0, '0/29 nodes are available: 29 Insufficient memory.')
        self.assertTrue(self.work(0))
        self.assertTrue(self.work(59.5))
        self.assertEqual((self.failures, self.removed), ([], 0))
        self.assertFalse(self.work(60))
        self.assertEqual(self.removed, 1)
        self.assertEqual(self.failures, [
            'SUT of PostgreSQL-1 was pending for 60 minutes (-spt): '
            '0/29 nodes are available: 29 Insufficient memory.'])

    def test_reason_of_a_waiting_container(self):
        self.waiting = ['ContainerCreating', 'ContainerCreating']
        self.work(0)
        self.assertFalse(self.work(61))
        self.assertTrue(self.failures[0].endswith('(-spt): ContainerCreating'))

    def test_without_a_reason(self):
        self.work(0)
        self.assertFalse(self.work(61))
        self.assertIn('no reason reported', self.failures[0])

    def test_switched_off(self):
        self.experiment.max_sut_pending_minutes = 0
        self.assertTrue(self.work(0))
        self.assertTrue(self.work(6000))
        self.assertEqual(self.removed, 0)

    def test_every_start_counts_anew(self):
        self.work(0)
        self.sut = 'gone'
        self.assertTrue(self.work(50))
        self.assertEqual(self.started, 1)
        self.assertTrue(self.work(51))
        self.assertTrue(self.work(110))
        self.assertFalse(self.work(111))

    def test_waiting_for_a_slot_does_not_count(self):
        self.sut = 'none'
        self.experiment.max_sut = 0
        self.assertTrue(self.work(0))
        self.assertTrue(self.work(600))
        self.assertEqual((self.started, self.removed), (0, 0))

    def test_running_sut_forgets_the_time(self):
        self.work(0)
        self.sut = 'running'
        self.config.loader = types.SimpleNamespace(check=lambda: None)
        self.loop._abort_loading_if_needed = lambda config, now: True   # ends the step after the check
        self.loop._work_on_configuration(self.config, None, False, False)
        self.assertEqual(self.loop._sut_pending_since, {})


class CliTest(unittest.TestCase):

    def test_flag(self):
        self.assertEqual(make_base_parser().parse_args(['-spt', '90']).sut_pending_timeout, 90)
        self.assertIsNone(make_base_parser().parse_args([]).sut_pending_timeout)
        self.assertEqual(SUT_PENDING_TIMEOUT_MINUTES, 60)


if __name__ == '__main__':
    unittest.main()
