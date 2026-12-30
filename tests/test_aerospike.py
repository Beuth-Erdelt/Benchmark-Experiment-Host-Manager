"""
Tests for Aerospike Community Edition (issue #1002).

Aerospike has no JDBC driver: YCSB uses its aerospike binding, selected by
BEXHOMA_DBMS_TYPE in the shell scripts of both images, and rebuilt in both
images against a current Java client. The server takes no schema; the start
command of the template writes aerospike.conf from the arguments of the dbms
container. Single node and cluster are two docker keys, since application
metrics are fetched per component.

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

_REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _config():
    with open(os.path.join(_REPO, 'k8s-cluster.config'), encoding='utf-8') as f:
        return ast.literal_eval(f.read())


def _manifests(template):
    with open(os.path.join(_REPO, 'k8s', template), encoding='utf-8') as f:
        return list(yaml.safe_load_all(f))


def _pod(manifests, kind):
    return [d for d in manifests if d['kind'] == kind][0]['spec']['template']['spec']


def _container(manifests, kind, name='dbms'):
    return [c for c in _pod(manifests, kind)['containers'] if c['name'] == name][0]


def _read(*path):
    with open(os.path.join(_REPO, *path), encoding='utf-8') as f:
        return f.read()


class AerospikeTemplateTest(unittest.TestCase):
    def setUp(self):
        self.dockers = _config()['dockers']
        self.single = _manifests('deploymenttemplate-Aerospike.yml')
        self.cluster = _manifests('deploymenttemplate-AerospikeCluster.yml')
        self.nodes = (_container(self.single, 'Deployment'), _container(self.cluster, 'StatefulSet'))

    def test_image_is_pinned_to_the_configured_version(self):
        version = self.dockers['Aerospike']['template']['version']
        self.assertEqual(self.dockers['AerospikeCluster']['template']['version'], version)
        self.assertRegex(version, r'^\d+\.\d+\.\d+\.\d+$')
        image = 'aerospike/aerospike-server:' + version
        for container in self.nodes + (_container(self.cluster, 'Deployment'),):
            self.assertEqual(container['image'], image)

    def test_data_is_on_the_volume(self):
        mounts = {m['name']: m['mountPath'] for m in self.nodes[0]['volumeMounts']}
        self.assertEqual(mounts['benchmark-storage-volume'], self.dockers['Aerospike']['datadir'])
        mounts = {m['name']: m['mountPath'] for m in self.nodes[1]['volumeMounts']}
        self.assertEqual(mounts['bxw'], self.dockers['AerospikeCluster']['datadir'])
        for container in self.nodes:
            self.assertIn('FILE=$DATA/ycsb.dat', container['command'][2])
            self.assertIn('DATA=' + self.dockers['Aerospike']['datadir'] + '\n', container['command'][2])

    def test_nodes_run_the_same_start_command(self):
        self.assertEqual(self.nodes[0]['command'], self.nodes[1]['command'])
        self.assertEqual(self.nodes[0]['args'], self.nodes[1]['args'])
        self.assertEqual(self.nodes[0]['env'], self.nodes[1]['env'])

    def test_settings_are_flag_arguments(self):
        """--set container[dbms].storage-engine=device works, and the summary shows the arguments."""
        for container in self.nodes:
            self.assertEqual(container['command'][:2], ['/bin/bash', '-c'])
            self.assertEqual(container['command'][3], 'aerospike')  # $0 of bash -c
            args = dict(a[2:].split('=', 1) for a in container['args'])
            self.assertEqual(args, {'storage-engine': 'memory', 'filesize': '', 'replication-factor': '',
                                    'service-threads': ''})
            for name in args:
                self.assertIn(f'--{name}=*)', container['command'][2])

    def test_documented_set_selectors_patch_the_arguments(self):
        """The selectors of the docs and the test scripts parse and replace --storage-engine."""
        from bexhoma.experiments.base import parse_set_arg
        from bexhoma.configurations.manifest import patch_container
        texts = [_read('docs', 'Example-Aerospike.md'), _read('scripts', 'test-docs-aerospike.sh'),
                 _read('scripts', 'test-docs-aerospike.ps1')]
        selectors = set()
        for text in texts:
            selectors.update(re.findall(r'(?:deployment|statefulset)\[bexhoma-[a-z]+(?:-aerospike)?\]'
                                        r'\.container\[dbms\]\.[A-Za-z0-9_.-]+=\w+', text))
        self.assertTrue(selectors)
        for s in selectors:
            selector, value = parse_set_arg(s)
            kind = 'Deployment' if selector['kind'] == 'deployment' else 'StatefulSet'
            doc = [d for d in (self.single if kind == 'Deployment' else self.cluster)
                   if d['kind'] == kind and d['metadata']['name'] == selector['workload']][0]
            self.assertTrue(patch_container(doc, 'dbms', selector['param'], value), s)
            args = [c for c in doc['spec']['template']['spec']['containers'] if c['name'] == 'dbms'][0]['args']
            self.assertIn('--storage-engine=device', args, s)
            self.assertEqual(len(args), 4, s)

    def test_readiness_probes_allow_for_asinfo(self):
        """asinfo takes about 0.7 s per call; the default probe timeout of 1 s is too short."""
        for container in self.nodes:
            self.assertGreaterEqual(container['readinessProbe'].get('timeoutSeconds', 1), 5)

    def test_config_is_not_the_one_of_the_entrypoint(self):
        """The entrypoint of the image writes /etc/aerospike/aerospike.conf from its own template."""
        for container in self.nodes:
            command = container['command'][2]
            self.assertIn('CONF=/etc/aerospike/bexhoma.conf', command)
            self.assertIn('exec /entrypoint.sh asd --config-file $CONF', command)

    def test_sizes_follow_the_limits_of_the_container(self):
        for container in self.nodes:
            env = {e['name']: e['valueFrom']['resourceFieldRef'] for e in container['env']}
            self.assertEqual(env['MEMORY_LIMIT_MIB']['resource'], 'limits.memory')
            self.assertEqual(env['CPU_LIMIT']['resource'], 'limits.cpu')
            command = container['command'][2]
            self.assertIn('MEMORY_LIMIT_MIB / 2', command)
            self.assertIn('THREADS="${THREADS:-$CPU_LIMIT}"', command)
            # a reused volume keeps the size of its file
            self.assertIn('stat -c %s "$FILE"', command)

    def test_replication_factor_comes_from_the_replicas(self):
        for container in self.nodes:
            self.assertIn('RF="${RF:-$(( 1 + ${BEXHOMA_REPLICAS:-0} ))}"', container['command'][2])
        self.assertEqual(self.dockers['Aerospike']['benchmarks']['ycsb']['sut_parameters'],
                         {'BEXHOMA_REPLICAS': '{num_worker_replicas}'})

    def test_community_edition_allows_eight_nodes(self):
        for container in self.nodes:
            self.assertIn('if [ "$NODES" -gt 8 ]; then', container['command'][2])

    def test_every_worker_is_a_seed(self):
        command = self.nodes[1]['command'][2]
        self.assertIn('for w in $BEXHOMA_WORKER_LIST_SPACE; do', command)
        self.assertIn('mesh-seed-address-port $w 3002', command)
        statefulset = [d for d in self.cluster if d['kind'] == 'StatefulSet'][0]
        self.assertEqual(statefulset['spec']['podManagementPolicy'], 'Parallel')
        headless = [d for d in self.cluster if d['kind'] == 'Service' and d['metadata']['name'] == 'bexhoma-worker'][0]
        self.assertTrue(headless['spec']['publishNotReadyAddresses'])
        self.assertEqual({p['port'] for p in headless['spec']['ports']}, {3000, 3001, 3002})

    def test_worker_is_ready_when_it_sees_the_whole_cluster(self):
        probe = self.nodes[1]['readinessProbe']['exec']['command'][2]
        self.assertIn('cluster_size', probe)
        self.assertIn('$(echo $BEXHOMA_WORKER_LIST_SPACE | wc -w)', probe)

    def test_cluster_has_no_data_in_the_placeholder(self):
        placeholder = _container(self.cluster, 'Deployment')
        self.assertNotIn('volumeMounts', placeholder)
        self.assertEqual(placeholder['command'], ['/bin/sh'])
        self.assertNotIn('PersistentVolumeClaim', [d['kind'] for d in self.cluster])

    def test_service_port_is_the_client_port(self):
        for manifests, selector in ((self.single, 'sut'), (self.cluster, 'worker')):
            service = [d for d in manifests if d['kind'] == 'Service' and d['metadata']['name'] == 'bexhoma-service'][0]
            ports = {p['name']: p for p in service['spec']['ports']}
            self.assertEqual((ports['port-dbms']['port'], ports['port-dbms']['targetPort']), (9091, 3000))
            self.assertEqual(service['spec']['selector']['component'], selector)

    def test_exporter_runs_where_the_data_is(self):
        for manifests, kind in ((self.single, 'Deployment'), (self.cluster, 'StatefulSet')):
            exporter = _container(manifests, kind, 'monitor-application')
            self.assertRegex(exporter['image'], r'^aerospike/aerospike-prometheus-exporter:\d+\.\d+\.\d+$')
            self.assertEqual(exporter['ports'][0]['containerPort'], 9145)
            self.assertIn('limits', exporter['resources'])


class AerospikeMonitoringTest(unittest.TestCase):
    def setUp(self):
        self.config = _config()
        self.dockers = self.config['dockers']

    def test_metrics_are_tagged_with_the_component_that_fetches_them(self):
        self.assertEqual(list(self.dockers['Aerospike']['monitor']), ['sut'])
        self.assertEqual(list(self.dockers['AerospikeCluster']['monitor']), ['worker'])

    def test_discovery_selects_the_pods_that_have_the_exporter(self):
        single = self.dockers['Aerospike']['monitor']['sut']['discovery_config']
        cluster = self.dockers['AerospikeCluster']['monitor']['worker']['discovery_config']
        self.assertIn('regex: bexhoma;sut;Aerospike\n', single)
        self.assertIn('regex: bexhoma;worker;AerospikeCluster\n', cluster)
        for discovery_config in (single, cluster):
            self.assertIn("replacement: '$1:9145'", discovery_config)
            text = discovery_config.format(namespace='n', master='m', prometheus_interval='30s', prometheus_timeout='30s')
            self.assertIn('names: ["n"]', text)

    def test_metric_queries_survive_format(self):
        metrics = self.config['credentials']['k8s']['monitor']['aerospike']['metrics']
        self.assertTrue(metrics)
        for name, metric in metrics.items():
            with self.subTest(metric=name):
                self.assertRegex(metric['query'].format(), r'aerospike_(namespace|node_stats)_')

    def test_request_rates_come_from_the_counters(self):
        metrics = self.config['credentials']['k8s']['monitor']['aerospike']['metrics']
        for name in ('aerospike_read_rate', 'aerospike_write_rate'):
            self.assertIn('irate(', metrics[name]['query'])


class AerospikeScriptsTest(unittest.TestCase):
    def test_snapshot_script_follows_the_reset_contract(self):
        text = _read('experiments', 'ycsb', 'Aerospike', 'save-snapshot.sh')
        self.assertIn('asinfo -v namespace/ycsb', text)
        self.assertIn('*write_q=*)', text)
        self.assertIn('*defrag_q=*)', text)
        self.assertIn('storage-engine.flush-max-ms=*)', text)
        self.assertIn('step 1 (statistics): n/a', text)
        self.assertIn('step 3 (counters): n/a', text)
        # the reset keeps the loaded data
        self.assertNotIn('truncate', re.sub(r'#.*', '', text))

    def test_reset_runs_on_every_worker(self):
        ycsb = _config()['dockers']['Aerospike']['benchmarks']['ycsb']
        self.assertEqual(ycsb['reset_scripts'], ['save-snapshot.sh'])
        variant = ycsb['variants'][0]
        self.assertEqual(variant['docker'], 'AerospikeCluster')
        self.assertEqual(variant['sut_attributes']['script_target'], 'workers')


class AerospikeImageTest(unittest.TestCase):
    """Both YCSB images build the same binding and select it by BEXHOMA_DBMS_TYPE."""

    def test_binding_is_the_same_in_both_images(self):
        self.assertEqual(_read('images', 'ycsb', 'generator', 'aerospike', 'AerospikeClient.java'),
                         _read('images', 'ycsb', 'benchmarker', 'aerospike', 'AerospikeClient.java'))

    def test_binding_keeps_the_fields_of_an_updated_record(self):
        source = _read('images', 'ycsb', 'generator', 'aerospike', 'AerospikeClient.java')
        self.assertIn('updatePolicy.recordExistsAction = RecordExistsAction.UPDATE_ONLY;', source)
        self.assertNotIn('REPLACE_ONLY;', source)
        self.assertIn('policy.totalTimeout = timeout;', source)
        self.assertNotIn('Policy.timeout = timeout;', source)

    def test_build_stage_is_the_same_and_checks_the_jars(self):
        stages = []
        for image in ('generator', 'benchmarker'):
            text = _read('images', 'ycsb', image, 'Dockerfile')
            start = text.index('FROM alpine:3.22 AS aerospike-binding')
            stage = text[start:text.index('\nFROM ', start)]
            stages.append(stage)
            # the download stage replaces the jars of the binding of YCSB 0.17.0
            self.assertIn('COPY --from=aerospike-binding /build/lib/ /tmp/aerospike-lib/', text)
            self.assertIn('rm -f ycsb/aerospike-binding/lib/*.jar', text)
            self.assertRegex(text, r'\|aerospike-binding[|)].* ;;')
            for line in stage.splitlines():
                if line.strip().startswith('fetch ') and '.jar' in line:
                    self.assertRegex(line, r'\.jar (lib|core) [0-9a-f]{40}( && \\)?$')
        self.assertEqual(stages[0], stages[1])
        self.assertIn('aerospike-client-jdk8-10.5.0.jar', stages[0])

    def test_type_is_set_in_loading_and_benchmarking(self):
        for image, phase in (('generator', 'load'), ('benchmarker', 'run')):
            text = _read('images', 'ycsb', image, f'{image}.sh')
            self.assertIn('elif [[ "$BEXHOMA_DBMS_TYPE" == "aerospike" ]]; then', text)
            self.assertIn('as.namespace=${AEROSPIKE_NAMESPACE:-ycsb}', text)
            self.assertIn(f'bin/ycsb {phase} aerospike -P $FILENAME -P db.properties', text)
        ycsb = _config()['dockers']['Aerospike']['benchmarks']['ycsb']
        self.assertEqual(ycsb['loading_parameters']['BEXHOMA_DBMS_TYPE'], 'aerospike')
        self.assertEqual(ycsb['benchmarking_parameters']['BEXHOMA_DBMS_TYPE'], 'aerospike')

    def test_load_is_checked(self):
        """The aerospike load writes to /tmp/ycsb_load.txt, which the #848 check reads."""
        text = _read('images', 'ycsb', 'generator', 'generator.sh')
        block = text[text.index('elif [[ "$BEXHOMA_DBMS_TYPE" == "aerospike" ]]; then\n    if test'):]
        block = block[:re.search(r'\n(elif |else\n)', block).start()]
        self.assertEqual(block.count('tee -a /tmp/ycsb_load.txt'), 2)
        self.assertEqual(block.count('YCSB_RC=${PIPESTATUS[0]}'), 2)


if __name__ == '__main__':
    unittest.main()
