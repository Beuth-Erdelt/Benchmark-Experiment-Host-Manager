"""Pod configs and counters in Redis with one MSET (:mod:`bexhoma.cluster.queue`).

Moved from test_fewer_calls.py (#1059).

Authors: Patrick K. Erdelt
Copyright (C) 2026 Patrick K. Erdelt
SPDX-License-Identifier: AGPL-3.0-or-later
See LICENSE for details.
"""
from __future__ import annotations

import json
import os
import shutil
import subprocess
import unittest
from unittest import mock


from bexhoma.cluster.queue import ClusterQueue
from tests.stubs import bare_cluster

__all__ = []


_SH_CANDIDATES = [shutil.which('sh'), r'C:\Program Files\SmartGit\git\usr\bin\sh.exe',
                  r'C:\Program Files\Git\usr\bin\sh.exe']


_SH = next((c for c in _SH_CANDIDATES if c and os.path.isfile(c)), None)



class RedisTest(unittest.TestCase):
    """M2: pod configs and counters in one MSET."""

    def setUp(self) -> None:
        self.cluster = bare_cluster()
        self.cluster.api.get_pods = mock.Mock(return_value=['redis-0'])
        self.cluster.exec.execute_command_in_pod_api = mock.Mock(return_value=('', 'OK\n', ''))
        self.cluster.exec.execute_command_in_pod = mock.Mock(return_value=('', 'OK\n', ''))
        self.cluster.queue = ClusterQueue(self.cluster)
        self.values = {'q-config-1': {'SF': "1'0", 'NAME': 'a "b"'}, 'q-podcount': 2}

    def test_one_mset_for_all_keys(self) -> None:
        self.cluster.queue.set_messagequeue_values(self.values)
        command = self.cluster.exec.execute_command_in_pod_api.call_args.kwargs['command']
        self.assertTrue(command.startswith('redis-cli mset q-config-1 '))
        self.assertTrue(command.endswith(" q-podcount '2'"))
        self.cluster.exec.execute_command_in_pod.assert_not_called()

    def test_unconfirmed_mset_sets_every_key_on_its_own(self) -> None:
        self.cluster.exec.execute_command_in_pod_api.return_value = ('', '', 'error')
        with mock.patch('builtins.print'):
            self.cluster.queue.set_messagequeue_values(self.values)
        commands = [call.kwargs['command'] for call in self.cluster.exec.execute_command_in_pod.call_args_list]
        self.assertEqual(len(commands), 2)
        self.assertTrue(commands[0].startswith('redis-cli set q-config-1 '))

    @unittest.skipUnless(_SH, 'no sh found')
    def test_json_survives_the_quoting(self) -> None:
        self.cluster.queue.set_messagequeue_values({'k': self.values['q-config-1']})
        command = self.cluster.exec.execute_command_in_pod_api.call_args.kwargs['command']
        argv = command.replace('redis-cli mset ', 'printf "%s\\n" ', 1)
        output = subprocess.run([_SH, '-c', argv], capture_output=True, text=True).stdout.splitlines()
        self.assertEqual(output[0], 'k')
        self.assertEqual(json.loads(output[1]), self.values['q-config-1'])

    def test_pod_configs_as_before(self) -> None:
        from bexhoma.configurations.base import SutConfiguration
        configs = SutConfiguration._pod_configs('q', 2, {'A': 1}, [{'B': 2}])
        self.assertEqual(configs, {'q-config-1': {'A': 1, 'B': 2}, 'q-config-2': {'A': 1}})


if __name__ == '__main__':
    unittest.main()
