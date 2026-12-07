"""Token refresh throttling and call counting of the cluster client (:mod:`bexhoma.cluster_calls`).

Moved from test_fewer_calls.py (#1059).

Authors: Patrick K. Erdelt
Copyright (C) 2026 Patrick K. Erdelt
SPDX-License-Identifier: AGPL-3.0-or-later
See LICENSE for details.
"""
from __future__ import annotations

import base64
import json
import unittest
from types import SimpleNamespace
from unittest import mock


from bexhoma import clusters
from bexhoma.cluster_calls import (
    CallStats, ThrottledTokenRefresh, TOKEN_EXPIRY_MARGIN_SECONDS, TOKEN_REFRESH_SECONDS,
    token_expiry,
)
from tests.stubs import bare_cluster

__all__ = []


def _jwt(exp: float) -> str:
    """An unsigned JWT with an ``exp`` claim."""
    def part(data: dict) -> str:
        return base64.urlsafe_b64encode(json.dumps(data).encode()).decode().rstrip('=')
    return 'Bearer ' + '.'.join([part({'alg': 'none'}), part({'exp': exp}), 'signature'])



class TokenRefreshTest(unittest.TestCase):
    """M14: the client's refresh hook runs about once a minute, not per request."""

    def setUp(self) -> None:
        self.now = [1000.0]
        self.hook = mock.Mock()
        self.refresh = ThrottledTokenRefresh(self.hook, clock=lambda: self.now[0])
        self.configuration = SimpleNamespace(api_key={'authorization': _jwt(1000.0 + 300)})

    def test_passes_the_hook_on_once_for_many_requests(self) -> None:
        for _ in range(5):
            self.refresh(self.configuration)
        self.assertEqual(self.hook.call_count, 1)

    def test_passes_it_on_again_after_the_refresh_interval(self) -> None:
        self.refresh(self.configuration)
        self.now[0] += TOKEN_REFRESH_SECONDS - 1
        self.refresh(self.configuration)
        self.assertEqual(self.hook.call_count, 1)
        self.now[0] += 1
        self.refresh(self.configuration)
        self.assertEqual(self.hook.call_count, 2)

    def test_passes_it_on_when_the_token_is_about_to_expire(self) -> None:
        self.refresh(self.configuration)
        self.configuration.api_key['authorization'] = _jwt(self.now[0] + TOKEN_EXPIRY_MARGIN_SECONDS - 1)
        self.refresh(self.configuration)
        self.assertEqual(self.hook.call_count, 2)

    def test_stays_in_front_when_the_client_registers_its_hook_again(self) -> None:
        configuration = SimpleNamespace(api_key={'authorization': _jwt(1000.0 + 300)})
        calls = []

        def client_hook(conf):
            # as kube_config._set_config(): reload and register a new hook
            calls.append(1)
            conf.refresh_api_key_hook = client_hook

        refresh = ThrottledTokenRefresh(client_hook, clock=lambda: self.now[0])
        configuration.refresh_api_key_hook = refresh
        for _ in range(3):
            configuration.refresh_api_key_hook(configuration)
        self.assertIs(configuration.refresh_api_key_hook, refresh)
        self.assertEqual(len(calls), 1)

    def test_reads_the_expiry_of_a_jwt_only(self) -> None:
        self.assertEqual(token_expiry(_jwt(1234.0)), 1234.0)
        self.assertIsNone(token_expiry('Bearer opaque-token'))
        self.assertIsNone(token_expiry(None))
        self.assertIsNone(token_expiry('Bearer a.!!!.c'))

    def test_api_clients_get_the_throttled_hook(self) -> None:
        def load(context=None, client_configuration=None):
            client_configuration.host = 'http://127.0.0.1:1'
            client_configuration.refresh_api_key_hook = mock.Mock()

        cluster = bare_cluster()
        with mock.patch.object(clusters.kubernetes_config, 'load_kube_config', side_effect=load):
            api_client = cluster._new_api_client()
        self.assertIsInstance(api_client.configuration.refresh_api_key_hook, ThrottledTokenRefresh)



class CallStatsTest(unittest.TestCase):
    """M0: calls are counted and described."""

    def test_describes_the_calls_since_a_snapshot(self) -> None:
        stats = CallStats()
        stats.record_kubectl(1.0)
        before = stats.snapshot()
        stats.record_kubectl(1.5)
        stats.record_kubectl(1.5)
        stats.record_api(0.25)
        self.assertEqual(stats.since(before), "2 kubectl calls 3.0s, 1 API requests 0.2s")


if __name__ == '__main__':
    unittest.main()
