"""
Tests that every pod mounts the shared volume bexhoma-data at /bexhoma-data (#1001).

Some images keep their own files below /data (StarRocks' all-in-one image in /data/deploy;
Redis, Valkey, Garnet and Dragonfly their data), which a mount there would hide. The images of
the generators and loaders read and write raw data below the same path.

Authors: Patrick K. Erdelt
Copyright (C) 2026 Patrick K. Erdelt
SPDX-License-Identifier: AGPL-3.0-or-later
See LICENSE for details.
"""
import contextlib
import glob
import io
import os
import re
import types
import unittest

import yaml

from bexhoma.cluster.components import DATA_VOLUME_PATH
from bexhoma.configurations.loading import LoadingCoordinator

_REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

#: Mounts of bexhoma-data elsewhere for a purpose: CockroachDB's IMPORT reads nodelocal files
#: from its extern folder.
_OTHER_PURPOSES = {('deploymenttemplate-CockroachDB.yml', '/cockroach/cockroach-data/extern/data')}


def _templates():
    for path in sorted(glob.glob(os.path.join(_REPO, 'k8s', '*.yml'))):
        with open(path, encoding='utf-8') as f:
            text = f.read()
        try:
            documents = [d for d in yaml.safe_load_all(text) if isinstance(d, dict)]
        except yaml.YAMLError:
            # templates with placeholders that are no YAML before bexhoma fills them in
            continue
        yield os.path.basename(path), documents


def _pod_specs(node):
    """Every pod spec in a manifest: anything with containers and volumes."""
    if isinstance(node, dict):
        if 'containers' in node:
            yield node
        for value in node.values():
            yield from _pod_specs(value)
    elif isinstance(node, list):
        for value in node:
            yield from _pod_specs(value)


def _data_mounts():
    """(template, mount path) of every mount of the PVC bexhoma-data."""
    for name, documents in _templates():
        for document in documents:
            for spec in _pod_specs(document):
                claims = {v['name'] for v in spec.get('volumes') or []
                          if (v.get('persistentVolumeClaim') or {}).get('claimName') == 'bexhoma-data'}
                for container in (spec.get('containers') or []) + (spec.get('initContainers') or []):
                    for mount in container.get('volumeMounts') or []:
                        if mount['name'] in claims:
                            yield name, mount['mountPath']


class DataVolumeMountTest(unittest.TestCase):
    def test_path(self):
        self.assertEqual(DATA_VOLUME_PATH, '/bexhoma-data')

    def test_no_template_mounts_bexhoma_data_at_data(self):
        mounts = list(_data_mounts())
        # the SUTs, the dashboard, the generators, loaders and refresh jobs
        self.assertGreater(len(mounts), 50)
        wrong = [(name, path) for name, path in mounts
                 if path != DATA_VOLUME_PATH and (name, path) not in _OTHER_PURPOSES]
        self.assertEqual(wrong, [])

    def test_sut_dashboard_and_jobs_mount_it(self):
        names = {name for name, _ in _data_mounts()}
        for name in ('deploymenttemplate-PostgreSQL.yml', 'deploymenttemplate-StarRocks.yml',
                     'deploymenttemplate-bexhoma-dashboard.yml', 'jobtemplate-loading-tpch-PostgreSQL.yml',
                     'jobtemplate-benchmarking-tpch-refresh-PostgreSQL.yml'):
            self.assertIn(name, names)

    def test_images_use_the_path(self):
        """Generators and loaders keep raw data below /bexhoma-data, never below /data."""
        pattern = re.compile(r'(?<![\w.\-/~])/data(?=/|\b|$)')
        found = []
        for folder in ('tpch', 'tpcds', 'ssb', 'clickbench', 'tpch_refresh'):
            for path in glob.glob(os.path.join(_REPO, 'images', folder, '**', '*'), recursive=True):
                if not os.path.isfile(path) or not path.endswith(('.sh', 'Dockerfile', '.md')):
                    continue
                with open(path, encoding='utf-8', errors='replace') as f:
                    for number, line in enumerate(f, 1):
                        if pattern.search(line):
                            found.append(f"{os.path.relpath(path, _REPO)}:{number}")
        self.assertEqual(found, [])


class CopyLogTest(unittest.TestCase):
    """The DBMS log is copied into the experiment's folder on the shared volume."""

    def _copy_log(self, logfile):
        commands = []
        api = types.SimpleNamespace(get_pods=lambda **kwargs: ['pod-sut'])
        cfg = types.SimpleNamespace(
            experiment=types.SimpleNamespace(cluster=types.SimpleNamespace(api=api)),
            configuration='PostgreSQL-1', code='1234', dockertemplate={'logfile': logfile},
            execute_command_in_pod_sut=lambda command: commands.append(command))
        with contextlib.redirect_stdout(io.StringIO()):
            LoadingCoordinator(cfg).copy_log()
        self.assertEqual(cfg.pod_sut, 'pod-sut')
        return commands

    def test_copies_below_data_volume(self):
        self.assertEqual(self._copy_log('/var/log/dbms.log'), [
            'mkdir -p /bexhoma-data/1234',
            'cp /var/log/dbms.log /bexhoma-data/1234/PostgreSQL-1.log'])

    def test_no_logfile(self):
        self.assertEqual(self._copy_log(''), [])


if __name__ == '__main__':
    unittest.main()
