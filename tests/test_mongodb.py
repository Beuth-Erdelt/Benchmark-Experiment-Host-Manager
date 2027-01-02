"""
Tests for MongoDB Community Server as a single node and as a replica set (issue #1187).

The templates and the entries in k8s-cluster.config must agree, and the options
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

from bexhoma.configurations.manifest import find_workloads, patch_container
from bexhoma.experiments.base import parse_set_arg

from .test_reset_scripts import _run_script

_REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _dockers():
    with open(os.path.join(_REPO, 'k8s-cluster.config'), encoding='utf-8') as f:
        return ast.literal_eval(f.read())['dockers']


def _manifests(name):
    with open(os.path.join(_REPO, 'k8s', name), encoding='utf-8') as f:
        return list(yaml.safe_load_all(f))


class MongoDBTest(unittest.TestCase):

    def setUp(self):
        self.docker = _dockers()['MongoDB']
        documents = {d['kind']: d for d in _manifests('deploymenttemplate-MongoDB.yml')}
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

    def test_client_settings_are_the_same_in_all_three_places(self):
        """Loading, benchmarking and the parameters stored with the results."""
        ycsb = self.docker['benchmarks']['ycsb']
        for name in ('MONGODB_WRITE_CONCERN', 'MONGODB_READ_PREFERENCE'):
            with self.subTest(name):
                self.assertTrue(ycsb['loading_parameters'][name])
                self.assertEqual(ycsb['loading_parameters'][name], ycsb['benchmarking_parameters'][name])
                self.assertEqual(ycsb['loading_parameters'][name], ycsb['eval_parameters'][name])


class MongoDBClusterTest(unittest.TestCase):

    def setUp(self):
        self.dockers = _dockers()
        self.documents = _manifests('deploymenttemplate-MongoDBCluster.yml')
        self.workloads = {d['kind']: d for d in self.documents if d['kind'] != 'Service'}
        self.statefulset = self.workloads['StatefulSet']
        self.container = self._container('StatefulSet')

    def _container(self, kind):
        return self.workloads[kind]['spec']['template']['spec']['containers'][0]

    def _configuration(self, *argv):
        _, configurations = _run_script('ycsb.py', '-dbms', 'MongoDB', *argv)
        self.assertEqual(len(configurations), 1)
        return configurations[0]

    def test_same_image_and_version_as_the_single_node(self):
        single = {d['kind']: d for d in _manifests('deploymenttemplate-MongoDB.yml')}['Deployment']
        image = single['spec']['template']['spec']['containers'][0]['image']
        for kind in ('Deployment', 'StatefulSet', 'Job'):
            with self.subTest(kind):
                self.assertEqual(self._container(kind)['image'], image)
        self.assertEqual(self.dockers['MongoDBCluster']['template']['version'],
                         self.dockers['MongoDB']['template']['version'])

    def test_members_can_form_the_set_before_they_are_ready(self):
        """A member is ready only in a working set, so neither the start nor DNS may wait for ready pods."""
        self.assertEqual(self.statefulset['spec']['podManagementPolicy'], 'Parallel')
        headless = next(d for d in self.documents if d['metadata']['name'] == self.statefulset['spec']['serviceName'])
        self.assertIs(headless['spec']['publishNotReadyAddresses'], True)

    def test_name_of_the_set_is_the_same_everywhere(self):
        self.assertIn('--replSet=rs0', self.container['args'])
        self.assertIn('_id: "rs0"', self._container('Job')['command'][-1])
        self.assertIn('?replicaSet=rs0"', self.dockers['MongoDBCluster']['loadData'])
        config = self._configuration('-nw', '3')
        self.assertEqual((config.docker, config.num_worker), ('MongoDBCluster', 3))
        self.assertEqual(len(config.benchmarking_parameters_list), 1)
        for parameters in (config.loading_parameters, *config.benchmarking_parameters_list):
            self.assertEqual(parameters['MONGODB_REPLICASET'], 'rs0')

    def test_single_node_has_no_name_of_a_set(self):
        config = self._configuration()
        self.assertEqual(config.docker, 'MongoDB')
        self.assertEqual(len(config.benchmarking_parameters_list), 1)
        for parameters in (config.loading_parameters, *config.benchmarking_parameters_list):
            self.assertNotIn('MONGODB_REPLICASET', parameters)

    def test_set_reaches_the_statefulset(self):
        selector, value = parse_set_arg('statefulset[bexhoma-worker].container[dbms].wiredTigerCacheSizeGB=8')
        self.assertTrue(find_workloads(self.statefulset, selector['kind'], selector['workload']))
        self.assertTrue(patch_container(self.statefulset, selector['container'], selector['param'], value))
        self.assertEqual(self.container['args'], ['--bind_ip_all', '--replSet=rs0', '--wiredTigerCacheSizeGB=8'])


if __name__ == '__main__':
    unittest.main()
