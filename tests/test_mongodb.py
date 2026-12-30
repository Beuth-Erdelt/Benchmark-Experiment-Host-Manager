"""
Tests for MongoDB Community Server as a single node (issue #1187).

The template and the entry in k8s-cluster.config must agree, and the options
of mongod must be reachable by --set.

Authors: Abdelrahman Abdelhamid
Copyright (C) 2026 Abdelrahman Abdelhamid
SPDX-License-Identifier: AGPL-3.0-or-later
See LICENSE for details.
"""
import ast
import os
import unittest

import yaml

from bexhoma.configurations.manifest import patch_container

_REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


class MongoDBTest(unittest.TestCase):

    def setUp(self):
        with open(os.path.join(_REPO, 'k8s-cluster.config'), encoding='utf-8') as f:
            self.docker = ast.literal_eval(f.read())['dockers']['MongoDB']
        with open(os.path.join(_REPO, 'k8s', 'deploymenttemplate-MongoDB.yml'), encoding='utf-8') as f:
            documents = {d['kind']: d for d in yaml.safe_load_all(f)}
        self.service, self.deployment = documents['Service'], documents['Deployment']
        self.container = self.deployment['spec']['template']['spec']['containers'][0]

    def test_image_is_pinned_to_the_configured_version(self):
        version = self.docker['template']['version']
        self.assertRegex(version, r'^\d+\.\d+\.\d+$')
        self.assertEqual(self.container['image'], f'mongodb/mongodb-community-server:{version}-ubuntu2204')

    def test_data_is_on_the_volume(self):
        mounts = {m['name']: m['mountPath'] for m in self.container['volumeMounts']}
        self.assertEqual(mounts['benchmark-storage-volume'], self.docker['datadir'])

    def test_service_leads_to_mongod(self):
        port = self.service['spec']['ports'][0]
        self.assertEqual((port['name'], port['port'], port['targetPort']), ('port-dbms', 9091, 27017))
        self.assertEqual(self.container['ports'][0]['containerPort'], port['targetPort'])

    def test_set_changes_an_option_of_mongod(self):
        """The first --set adds the option, the second one replaces it."""
        for value in ('8', '1'):
            self.assertTrue(patch_container(self.deployment, 'dbms', 'wiredTigerCacheSizeGB', value))
        self.assertEqual(self.container['args'], ['--bind_ip_all', '--wiredTigerCacheSizeGB=1'])

    def test_scripts_run_in_mongosh(self):
        """The .sql scripts are JavaScript; mongosh reaches the server through the port of the Service."""
        command = self.docker['loadData'].format(scriptname='/tmp/initschema-ycsb.sql', service_name='sut')
        port = self.service['spec']['ports'][0]['port']
        self.assertEqual(
            command, f'HOME=/tmp mongosh --quiet mongodb://sut:{port}/ycsb --file /tmp/initschema-ycsb.sql')

    def test_loading_and_benchmarking_use_the_same_client_settings(self):
        ycsb = self.docker['benchmarks']['ycsb']
        for name in ('MONGODB_WRITE_CONCERN', 'MONGODB_READ_PREFERENCE'):
            with self.subTest(name):
                self.assertTrue(ycsb['loading_parameters'][name])
                self.assertEqual(ycsb['loading_parameters'][name], ycsb['benchmarking_parameters'][name])


if __name__ == '__main__':
    unittest.main()
