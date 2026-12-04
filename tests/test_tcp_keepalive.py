"""
Tests for TCP keepalive in loading and benchmarking pods (#1050).

A connection whose peer is gone without a FIN or RST (half-open) must fail
after a few minutes instead of blocking a benchmarker forever. Two parts:
the pod sysctls that bexhoma sets in every job manifest, and the JDBC
driver option that turns ``SO_KEEPALIVE`` on where the driver default is off
(pgjdbc and its YugabyteDB fork: ``tcpKeepAlive=true``).

Authors: Patrick K. Erdelt
Copyright (C) 2026 Patrick K. Erdelt
SPDX-License-Identifier: AGPL-3.0-or-later
See LICENSE for details.
"""
from __future__ import annotations

import glob
import os
import re
import unittest

from bexhoma.configurations.manifest import TCP_KEEPALIVE_SYSCTLS, apply_tcp_keepalive

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


class ApplyTcpKeepaliveTest(unittest.TestCase):
    """:func:`apply_tcp_keepalive` adds the sysctls to the pod's ``securityContext``."""

    def test_adds_all_sysctls(self) -> None:
        pod_spec = {'containers': []}
        apply_tcp_keepalive(pod_spec)
        self.assertEqual(
            {s['name']: s['value'] for s in pod_spec['securityContext']['sysctls']}, TCP_KEEPALIVE_SYSCTLS)

    def test_keeps_the_rest_of_the_security_context(self) -> None:
        pod_spec = {'securityContext': {'fsGroup': 1000, 'sysctls': [{'name': 'net.core.somaxconn', 'value': '1024'}]}}
        apply_tcp_keepalive(pod_spec)
        self.assertEqual(pod_spec['securityContext']['fsGroup'], 1000)
        names = [s['name'] for s in pod_spec['securityContext']['sysctls']]
        self.assertEqual(names[0], 'net.core.somaxconn')
        self.assertEqual(set(names[1:]), set(TCP_KEEPALIVE_SYSCTLS))

    def test_a_value_of_the_template_wins(self) -> None:
        pod_spec = {'securityContext': {'sysctls': [{'name': 'net.ipv4.tcp_keepalive_time', 'value': '30'}]}}
        apply_tcp_keepalive(pod_spec)
        values = {s['name']: s['value'] for s in pod_spec['securityContext']['sysctls']}
        self.assertEqual(values['net.ipv4.tcp_keepalive_time'], '30')
        self.assertEqual(len(pod_spec['securityContext']['sysctls']), len(TCP_KEEPALIVE_SYSCTLS))

    def test_null_security_context(self) -> None:
        pod_spec = {'securityContext': None}
        apply_tcp_keepalive(pod_spec)
        self.assertEqual(len(pod_spec['securityContext']['sysctls']), len(TCP_KEEPALIVE_SYSCTLS))

    def test_host_network_is_left_alone(self) -> None:
        pod_spec = {'hostNetwork': True}
        apply_tcp_keepalive(pod_spec)
        self.assertNotIn('securityContext', pod_spec)

    def test_idempotent(self) -> None:
        pod_spec = {}
        apply_tcp_keepalive(pod_spec)
        apply_tcp_keepalive(pod_spec)
        self.assertEqual(len(pod_spec['securityContext']['sysctls']), len(TCP_KEEPALIVE_SYSCTLS))


class DriverKeepaliveTest(unittest.TestCase):
    """Every JDBC URL of a driver whose keepalive default is off turns it on."""

    #: Drivers with ``SO_KEEPALIVE`` off by default and the URL option that turns it on.
    DRIVERS = {'postgresql': 'tcpKeepAlive=true', 'yugabytedb': 'tcpKeepAlive=true'}

    def _check(self, urls: list) -> None:
        self.assertTrue(urls)
        for url in urls:
            driver = re.match(r'jdbc:([a-z0-9]+):', url).group(1)
            with self.subTest(url=url):
                self.assertIn(self.DRIVERS[driver], url)

    def test_cluster_config(self) -> None:
        with open(os.path.join(ROOT, 'k8s-cluster.config'), encoding='utf-8') as file:
            text = file.read()
        drivers = '|'.join(self.DRIVERS)
        self._check(re.findall(rf"'url': '(jdbc:(?:{drivers}):[^']*)'", text))

    def test_benchbase_profiles(self) -> None:
        urls = []
        for profile in ('postgres', 'cockroachdb'):
            for path in glob.glob(os.path.join(ROOT, 'images', 'benchbase', 'config', profile, '*.xml')):
                with open(path, encoding='utf-8') as file:
                    urls += re.findall(r'<url>(jdbc:postgresql:[^<]*)</url>', file.read())
        self._check(urls)


if __name__ == '__main__':
    unittest.main()
