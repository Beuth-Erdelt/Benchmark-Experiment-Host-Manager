"""
Golden-master test for the Redis message queue of the cluster object.

Safety net for moving the queue out of :class:`bexhoma.clusters.Kubernetes`
into a component of its own (#1015): the chunk queues (refill, fill with its
retries), several values in one ``MSET`` (and the fallback key by key), and the
pod counters. For a fixed sequence of calls and Redis replies, the commands
sent to the Redis pod (and through which exec path), the return values, what
is printed, the waits and what is raised must stay the same. Compared with
``tests/snapshots/cluster_queue.yml``.

The test reaches the queue as ``getattr(cluster, 'queue', cluster)``, so it
runs unchanged before and after the move.

A deliberate change is accepted by regenerating the snapshot::

    BEXHOMA_UPDATE_SNAPSHOTS=1 python -m pytest tests/test_cluster_queue_golden.py

Authors: Patrick K. Erdelt
Copyright (C) 2026 Patrick K. Erdelt
SPDX-License-Identifier: AGPL-3.0-or-later
See LICENSE for details.
"""
import contextlib
import io
import os
import types
import unittest
from unittest import mock

import yaml

from bexhoma.clusters import Kubernetes

SNAPSHOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'snapshots', 'cluster_queue.yml')
UPDATE = os.environ.get('BEXHOMA_UPDATE_SNAPSHOTS') == '1'


class ClusterQueueGoldenTest(unittest.TestCase):

    def setUp(self) -> None:
        self.log = []
        #: replies of the Redis pod, taken in turn; empty: 'OK'
        self.replies = []
        #: Redis pods found
        self.pods = ['bexhoma-messagequeue-7d9f8-abcde']
        cluster = Kubernetes.__new__(Kubernetes)
        cluster.logger = mock.Mock()

        def get_pods(*args, **kwargs):
            self.log.append(['get_pods', list(args), kwargs])
            return list(self.pods)

        def exec_command(path):
            def call(command, pod, **kwargs):
                self.log.append([path, command, pod, kwargs])
                reply = self.replies.pop(0) if self.replies else 'OK\n'
                return '', reply, ''
            return call

        cluster.api = types.SimpleNamespace(get_pods=get_pods)   # reads (cluster.api)
        cluster.exec = types.SimpleNamespace()   # kubectl and commands in pods (cluster.exec)
        cluster.exec.execute_command_in_pod = exec_command('exec')
        cluster.exec.execute_command_in_pod_api = exec_command('exec_api')
        cluster.wait = lambda sec, silent=False: self.log.append(['wait', sec])
        if not hasattr(Kubernetes, 'fill_messagequeue'):
            from bexhoma.cluster.queue import ClusterQueue
            cluster.queue = ClusterQueue(cluster)
        self.cluster = cluster
        self.queue = getattr(cluster, 'queue', cluster)

    def step(self, name, call, replies=()):
        """Run one call with the given Redis replies; record its result and what it did."""
        self.replies = list(replies)
        self.log = []
        printed = io.StringIO()
        with contextlib.redirect_stdout(printed):
            try:
                result = call()
            except Exception as exc:
                result = f"raised {type(exc).__name__}: {exc}"
        return {'step': name, 'result': result, 'printed': printed.getvalue().splitlines(), 'calls': self.log}

    def test_sequence(self) -> None:
        queue = self.queue
        steps = [
            self.step('refill', lambda: queue.refill_messagequeue('q-1', 3), ['3\n']),
            self.step('refill, several lines', lambda: queue.refill_messagequeue('q-1', 2), ['\n2\n']),
            self.step('refill, no reply', lambda: queue.refill_messagequeue('q-1', 2), ['']),
            self.step('refill, garbage', lambda: queue.refill_messagequeue('q-1', 2), ['error dialing backend']),
            self.step('fill at once', lambda: queue.fill_messagequeue('q-2', 2), ['2\n']),
            self.step('fill after a short queue', lambda: queue.fill_messagequeue('q-2', 2), ['1\n', '', '2\n']),
            self.step('fill never complete', lambda: queue.fill_messagequeue('q-2', 2), ['1\n', '1\n', '1\n']),
            self.step('values', lambda: queue.set_messagequeue_values(
                {'q-config-1': {'SF': "1'0", 'NAME': 'a "b"'}, 'q-podcount': 2, 'q-name': "it's"})),
            self.step('values not confirmed', lambda: queue.set_messagequeue_values(
                {'q-config-1': {'SF': '3'}, 'q-podcount': 4}), ['(error) ERR', 'OK\n', 'OK\n']),
            self.step('no values', lambda: queue.set_messagequeue_values({})),
            self.step('set counter', lambda: queue.set_pod_counter('q-counter', 5)),
            self.step('set counter default', lambda: queue.set_pod_counter('q-counter')),
        ]
        for reply in ('3\n', '0\n', '-1\n', '(nil)\n', '', None):
            steps.append(self.step(f'get counter {reply!r}', lambda: queue.get_pod_counter('q-counter'), [reply]))
        self.pods = []
        steps.append(self.step('no Redis pod found', lambda: queue.set_pod_counter('q-counter', 1)))
        text = yaml.safe_dump(steps, width=float('inf'), sort_keys=False, default_flow_style=False)
        if UPDATE:
            with open(SNAPSHOT, 'w', encoding='utf-8', newline='\n') as f:
                f.write(text)
            return
        with open(SNAPSHOT, encoding='utf-8') as f:
            self.assertEqual(text, f.read())


if __name__ == '__main__':
    unittest.main()
