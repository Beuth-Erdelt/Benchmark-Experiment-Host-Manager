"""
A SUT pod that is gone fails its own configuration, not the whole experiment (#1169, L4 and L5).

Authors: Patrick K. Erdelt
Copyright (C) 2026 Patrick K. Erdelt
SPDX-License-Identifier: AGPL-3.0-or-later
See LICENSE for details.
"""
from __future__ import annotations

import contextlib
import io
import tempfile
import types
import unittest
from unittest import mock

from bexhoma.configurations.loading import LoadingCoordinator
from bexhoma.configurations.sut_pod import SutPodMissing, first_sut_pod
from bexhoma.experiments.main_loop import MainLoop

__all__ = []


def _config(pods: list, **more) -> types.SimpleNamespace:
    cluster = types.SimpleNamespace(api=types.SimpleNamespace(get_pods=lambda **kwargs: list(pods)))
    experiment = types.SimpleNamespace(cluster=cluster, experiments_configfolder=tempfile.gettempdir())
    return types.SimpleNamespace(configuration='PG-1', code='42', experiment=experiment, logger=mock.Mock(), **more)


class SutPodMissingTest(unittest.TestCase):

    def test_first_pod(self) -> None:
        self.assertEqual(first_sut_pod(_config(['a', 'b'])), 'a')
        with self.assertRaisesRegex(SutPodMissing, 'no SUT pod of PG-1 found'):
            first_sut_pod(_config([]))

    def test_round_is_recorded_as_failed(self) -> None:
        experiment = mock.Mock(resetscript_active=False)
        loop = MainLoop(experiment)
        config = types.SimpleNamespace(
            configuration='PG-1', runner=mock.Mock(run_pod=mock.Mock(side_effect=SutPodMissing('no SUT pod'))))
        with contextlib.redirect_stdout(io.StringIO()):
            loop._submit_round(config, [{'parallelism': 1}, {'parallelism': 1}], '1', '2', 'key', mock.Mock())
        config.runner.run_pod.assert_called_once()
        reason, = experiment.results.record_runtime_failure.call_args.args
        self.assertEqual(reason, 'Benchmark round 2 of PG-1 not submitted completely: no SUT pod')
        # pods of the round that were submitted before are watched
        self.assertEqual(loop._benchmark_rounds_starting['PG-1'][0], 'key')

    def test_template_without_load_command_fails_the_load(self) -> None:
        """No label would ever come."""
        config = _config(['sut-0'], path_experiment_docker='none', dockertemplate={}, script_target='sut',
                         loading_failed=[], loading_failed_fatal='', num_tenants=0, tenant_per='',
                         get_service_sut=lambda configuration: 'svc', use_storage=lambda: False,
                         use_ramdisk=lambda: False)
        loader = LoadingCoordinator(config)
        with (mock.patch.object(loader, 'prepare_init_dbms'), mock.patch.object(loader, 'script_database'),
              contextlib.redirect_stdout(io.StringIO())):
            loader.load_data([])
        self.assertEqual(config.loading_failed_fatal, 'no loadData command in the cluster configuration')


if __name__ == '__main__':
    unittest.main()
