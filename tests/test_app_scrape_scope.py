"""
Application monitoring scrapes only the pods of its own configuration (#1139).

The relabel rules of the generated Prometheus configuration are applied here to
the labels of pods, the way Prometheus does it, for every DBMS of the
repository's cluster config.

Authors: Patrick K. Erdelt
Copyright (C) 2026 Patrick K. Erdelt
SPDX-License-Identifier: AGPL-3.0-or-later
See LICENSE for details.
"""
import ast
import os
import re
import unittest

import yaml

from bexhoma.configurations.lifecycle import scope_discovery_jobs, selects_bexhoma_pods

_CONFIG = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'k8s-cluster.config')
_PREFIX = '__meta_kubernetes_pod_label_'


def is_scraped(job: dict, labels: dict) -> bool:
    """Whether the ``keep`` rules of a scrape job let a running pod with these labels through."""
    meta = {_PREFIX + key: value for key, value in labels.items()}
    meta['__meta_kubernetes_pod_phase'] = 'Running'
    return all(
        re.fullmatch(str(rule['regex']), ';'.join(meta.get(label, '') for label in rule['source_labels']))
        for rule in job['relabel_configs'] if rule.get('action') == 'keep')


def app_rule(job: dict) -> dict:
    """The rule of a scrape job that looks at the app label."""
    return next(rule for rule in job['relabel_configs'] if _PREFIX + 'app' in rule['source_labels'])


class ScrapeScopeTest(unittest.TestCase):
    """scope_discovery_jobs() on the discovery configs of the repository."""

    @classmethod
    def setUpClass(cls) -> None:
        with open(_CONFIG, encoding='utf-8') as f:
            dockers = ast.literal_eval(f.read())['dockers']
        cls.discovery = {
            (docker, component): monitoring['discovery_config'].format(
                namespace='n', master='m', prometheus_interval='10s', prometheus_timeout='10s')
            for docker, entry in dockers.items()
            for component, monitoring in (entry.get('monitor') or {}).items()
            if isinstance(monitoring, dict) and monitoring.get('discovery_config')}

    def test_only_own_pods(self) -> None:
        self.assertGreater(len(self.discovery), 10)
        for (docker, component), text in self.discovery.items():
            before = yaml.safe_load(text)
            scoped, foreign = scope_discovery_jobs(text, 'bexhoma', '1793362663', 'my-dbms-1.5')
            after = yaml.safe_load('scrape_configs:' + scoped)['scrape_configs']
            self.assertEqual([job['job_name'] for job in before], [job['job_name'] for job in after])
            for old, new in zip(before, after):
                with self.subTest(docker=docker, component=component, job=new['job_name']):
                    if new['job_name'] in foreign:
                        self.assertEqual(old, new)
                        self.assertNotIn('bexhoma', app_rule(new)['regex'])
                        continue
                    # nothing but the added rule changes
                    self.assertEqual(old, {**new, 'relabel_configs': new['relabel_configs'][1:]})
                    _, role, dbms = app_rule(new)['regex'].split(';')
                    role = role.strip('()').split('|')[0]
                    own = {'app': 'bexhoma', 'component': role, 'dbms': dbms,
                           'experiment': '1793362663', 'configuration': 'my-dbms-1.5'}
                    self.assertTrue(is_scraped(new, own))
                    for key, value in (('experiment', '1793362664'), ('configuration', 'my-dbms-2'),
                                       ('configuration', 'my-dbms-1.5-2'), ('configuration', 'my-dbms-1x5')):
                        other = {**own, key: value}
                        self.assertTrue(is_scraped(old, other))
                        self.assertFalse(is_scraped(new, other), other)

    def test_pods_of_a_helm_chart_stay_selected(self) -> None:
        found = {}
        for (docker, _), text in self.discovery.items():
            scoped, foreign = scope_discovery_jobs(text, 'bexhoma', '1', 'c')
            if foreign:
                self.assertEqual(scoped, text)
                found.setdefault(docker, []).extend(foreign)
                for job in yaml.safe_load(scoped):
                    self.assertTrue(is_scraped(job, {'app': app_rule(job)['regex']}))
        self.assertEqual(found, {'YugabyteDB': ['yb-master-pods', 'yb-tserver-pods', 'yb-tserver-ysql-pods']})

    def test_jobs_are_decided_one_by_one(self) -> None:
        jobs = [{'job_name': name, 'kubernetes_sd_configs': [{'role': 'pod'}], 'relabel_configs': [
            {'source_labels': [_PREFIX + 'app'], 'regex': app, 'action': 'keep'}]}
            for name, app in (('own', 'bexhoma'), ('helm', 'other'))]
        jobs.append({'job_name': 'static', 'static_configs': [{'targets': ['m:1']}]})
        scoped, foreign = scope_discovery_jobs(yaml.safe_dump(jobs), 'bexhoma', '1', 'c')
        self.assertEqual(foreign, ['helm'])
        own, *others = yaml.safe_load(scoped)
        self.assertEqual(len(own['relabel_configs']), 2)
        self.assertEqual(others, jobs[1:])

    def test_selects_bexhoma_pods(self) -> None:
        def job(**rule):
            return {'relabel_configs': [
                {'source_labels': [_PREFIX + 'app', _PREFIX + 'dbms'], 'action': 'keep', **rule}]}
        self.assertTrue(selects_bexhoma_pods(job(regex='bexhoma;X'), 'bexhoma'))
        self.assertTrue(selects_bexhoma_pods(job(regex='(a|bexhoma)/X', separator='/'), 'bexhoma'))
        self.assertFalse(selects_bexhoma_pods(job(regex='yb;bexhoma'), 'bexhoma'))
        self.assertFalse(selects_bexhoma_pods(job(regex='bexhoma;X', action='drop'), 'bexhoma'))
        self.assertFalse(selects_bexhoma_pods(job(regex='(a;b);X'), 'bexhoma'))
        self.assertFalse(selects_bexhoma_pods({}, 'bexhoma'))


if __name__ == '__main__':
    unittest.main()
