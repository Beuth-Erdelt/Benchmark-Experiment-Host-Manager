"""
Tests of bexhoma.publish: the cleaned copy of a result folder (``bexhoma publish``, #1131).

A synthetic result folder holds what real ones hold: node names in the connections, the environment and the
logs, the namespace in service names and manifests, pod and node addresses, passwords in manifests and
connections, local paths, pod describes and caches.

Authors: Patrick K. Erdelt
Copyright (C) 2026 Patrick K. Erdelt
SPDX-License-Identifier: AGPL-3.0-or-later
See LICENSE for details.
"""
import hashlib
import json
import os
import shutil
import tempfile
import unittest
import zipfile

from bexhoma import publish
from bexhoma.export import rocrate

CODE = '1234567890'

CONNECTIONS = [
    {'name': 'PostgreSQL-1-1-1024', 'docker': 'PostgreSQL',
     'hostsystem': {'node': 'cl-worker11', 'CPU': 'AMD EPYC 7542 32-Core Processor', 'Cores': '128'},
     'JDBC': {'url': 'jdbc:postgresql://bexhoma-sut-postgresql.myspace.svc.cluster.local:9091/postgres',
              'auth': ['postgres', 'secret123']}},
    {'name': 'MySQL-1-1-1024', 'docker': 'MySQL',
     'hostsystem': {'node': 'cl-worker2'},
     'JDBC': {'url': 'jdbc:mysql://bexhoma-sut-mysql.myspace.svc.cluster.local:9091/db?password=topsecret',
              'auth': ['root', 'root']}},
]

ENVIRONMENT = """cluster:
  context: lab-cluster
  namespace: myspace
nodes:
- name: cl-worker11
  cpu: AMD EPYC 7542
- name: cl-worker2
excluded_nodes:
- name: cl-worker9
"""

MANIFEST = """apiVersion: v1
kind: Pod
metadata:
  namespace: myspace
spec:
  nodeName: cl-worker11
  containers:
  - env:
    - name: POSTGRES_PASSWORD
      value: "hunter2"
    - name: BEXHOMA_HOST
      value: bexhoma-sut-postgresql.myspace.svc.cluster.local
"""

LOG = """Node: cl-worker2/10.1.2.3
IP:           10.244.5.17
Result folder: {resultfolder}/{code}
Config: {home}/bexhoma/cluster.config
API server lab.example.org answered
cl-master1 is the control plane
Version 5.3.3.2 of the handbook
query=sum%28rate%28node_cpu_seconds_total%7Binstance%3D~%22cl-worker7%22%2C+ip%3D%2210.9.8.7%22%7D
"""


def _write(path, text):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, 'w', encoding='utf-8') as f:
        f.write(text)


class PublishTestCase(unittest.TestCase):

    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.resultfolder = os.path.join(self.tmp, 'results')
        self.home = os.path.join(self.tmp, 'home', 'someone')
        self.folder = os.path.join(self.resultfolder, CODE)
        self.output = os.path.join(self.tmp, 'out')
        _write(os.path.join(self.folder, 'connections.config'), json.dumps(CONNECTIONS, indent=2))
        _write(os.path.join(self.folder, 'environment.yml'), ENVIRONMENT)
        _write(os.path.join(self.folder, 'sut-PostgreSQL-cl-worker11.yml'), MANIFEST)
        _write(os.path.join(self.folder, 'bexhoma.log'),
               LOG.format(resultfolder=self.resultfolder, code=CODE, home=self.home))
        _write(os.path.join(self.folder, 'pod-sut.describe.log'), 'Node: cl-worker11/10.1.2.4\n')
        _write(os.path.join(self.folder, 'PostgreSQL-1-1-1024', 'query_1_resultset.pickle'), 'cache')
        with open(os.path.join(self.folder, 'plot.png'), 'wb') as f:
            f.write(b'\x89PNG\0\0binary')
        self.kubeconfig = os.path.join(self.tmp, 'kubeconfig')
        _write(self.kubeconfig, """clusters:
- name: lab
  cluster:
    server: https://lab.example.org:6443
contexts:
- name: lab-cluster
users:
- name: lab-admin
""")

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def identifiers(self, **kwargs):
        return publish.collect_identifiers(self.folder, namespaces=['myspace', 'default'], contexts=['lab-cluster'],
                                           kubeconfig=self.kubeconfig, home=self.home,
                                           resultfolder=self.resultfolder, **kwargs)

    def publish(self, dockers=None, ids=None, **kwargs):
        return publish.publish_result_folder(self.folder, self.output, dockers or {}, ids or self.identifiers(),
                                             version='0.0.0', **kwargs)

    def read_copy(self, relpath):
        with open(os.path.join(self.output, CODE, relpath), encoding='utf-8') as f:
            return f.read()

    def all_copy_text(self):
        texts = []
        for root, _dirs, files in os.walk(os.path.join(self.output, CODE)):
            for name in files:
                with open(os.path.join(root, name), 'rb') as f:
                    texts.append(name + '\n' + f.read().decode('latin-1'))
        return '\n'.join(texts)


class TestCollectIdentifiers(PublishTestCase):

    def test_nodes_namespaces_addresses(self):
        ids = self.identifiers()
        self.assertEqual(ids.nodes, {'cl-worker11', 'cl-worker2', 'cl-worker7', 'cl-worker9', 'cl-master1'})
        self.assertEqual(ids.namespaces, {'myspace'})
        self.assertEqual(ids.addresses, {'10.1.2.3', '10.1.2.4', '10.9.8.7', '10.244.5.17'})

    def test_terms_from_kubeconfig_and_redact(self):
        ids = self.identifiers(extra_terms=['projectx'])
        self.assertIn('lab.example.org', ids.terms)
        self.assertIn('lab-cluster', ids.terms)
        self.assertIn('lab-admin', ids.terms)
        self.assertIn('projectx', ids.terms)

    def test_namespace_not_a_term(self):
        ids = publish.collect_identifiers(self.folder, namespaces=['myspace'], contexts=['myspace'],
                                          kubeconfig=self.kubeconfig, home=self.home, resultfolder=self.resultfolder)
        self.assertNotIn('myspace', ids.terms)
        self.assertIn('myspace', ids.namespaces)

    def test_mapping_is_numbered_naturally(self):
        mapping = self.identifiers().mapping()
        real = {v: k for k, v in mapping.items()}
        self.assertEqual(real['cl-master1'], 'node-1')
        self.assertEqual(real['cl-worker2'], 'node-2')
        self.assertEqual(real['cl-worker7'], 'node-3')
        self.assertEqual(real['cl-worker9'], 'node-4')
        self.assertEqual(real['cl-worker11'], 'node-5')
        self.assertEqual(real['myspace'], 'namespace')


class TestPublish(PublishTestCase):

    def test_original_unchanged(self):
        before = {}
        for root, _dirs, files in os.walk(self.folder):
            for name in files:
                with open(os.path.join(root, name), 'rb') as f:
                    before[os.path.join(root, name)] = f.read()
        self.publish()
        for path, content in before.items():
            with open(path, 'rb') as f:
                self.assertEqual(f.read(), content, path)

    def test_no_identifier_left(self):
        self.publish()
        text = self.all_copy_text()
        for secret in ('cl-worker', 'cl-master', 'myspace', '10.1.2.', '10.244.', 'lab.example.org', 'lab-cluster',
                       'secret123', 'topsecret', 'hunter2', self.resultfolder, self.home,
                       self.home.replace('\\', '/')):
            self.assertNotIn(secret, text)

    def test_pseudonyms(self):
        self.publish()
        connections = json.loads(self.read_copy('connections.config'))
        self.assertEqual(connections[0]['hostsystem']['node'], 'node-5')
        self.assertEqual(connections[1]['hostsystem']['node'], 'node-2')
        self.assertIn('.namespace.svc.cluster.local', connections[0]['JDBC']['url'])
        self.assertEqual(connections[0]['JDBC']['auth'], ['postgres', '<password>'])
        self.assertIn('password=<password>', connections[1]['JDBC']['url'])
        log = self.read_copy('bexhoma.log')
        self.assertIn('Node: node-2/ip-1', log)
        self.assertIn(f'<resultfolder>/{CODE}', log)
        self.assertIn('<home>/bexhoma/cluster.config', log)
        self.assertIn('API server <redacted> answered', log)
        self.assertIn('5.3.3.2', log)
        self.assertIn('instance%3D~%22node-3%22%2C+ip%3D%22ip-3%22', log)

    def test_hardware_kept(self):
        self.publish()
        connections = json.loads(self.read_copy('connections.config'))
        self.assertEqual(connections[0]['hostsystem']['CPU'], 'AMD EPYC 7542 32-Core Processor')
        self.assertEqual(connections[0]['hostsystem']['Cores'], '128')

    def test_file_names_cleaned(self):
        self.publish()
        manifest = self.read_copy('sut-PostgreSQL-node-5.yml')
        self.assertIn('namespace: namespace', manifest)
        self.assertIn('nodeName: node-5', manifest)
        self.assertIn('value: "<password>"', manifest)

    def test_dropped_files(self):
        result = self.publish()
        self.assertEqual(result.dropped, {'.describe.log': 1, '.pickle': 1})
        self.assertFalse(os.path.exists(os.path.join(self.output, CODE, 'pod-sut.describe.log')))
        self.assertFalse(os.path.exists(os.path.join(self.output, CODE, 'PostgreSQL-1-1-1024')))

    def test_binary_copied(self):
        self.publish()
        with open(os.path.join(self.output, CODE, 'plot.png'), 'rb') as f:
            self.assertEqual(f.read(), b'\x89PNG\0\0binary')

    def test_publishing_md(self):
        self.publish()
        text = self.read_copy(publish.PUBLISHING_FILE)
        self.assertIn(f'# Result folder {CODE}', text)
        self.assertIn('| `*.describe.log` | 1 |', text)
        self.assertIn('Bexhoma 0.0.0', text)

    def test_mapping_outside_copy(self):
        result = self.publish()
        self.assertEqual(os.path.dirname(result.mapping_file), self.output)
        with open(result.mapping_file, encoding='utf-8') as f:
            mapping = json.load(f)
        self.assertIn('keep private', mapping['note'])
        self.assertEqual(mapping['mapping']['node-5'], 'cl-worker11')
        self.assertFalse(any(name.endswith('.mapping.json')
                             for name in os.listdir(os.path.join(self.output, CODE))))

    def test_zip(self):
        result = self.publish()
        with zipfile.ZipFile(result.zip_file) as archive:
            names = archive.namelist()
        self.assertIn(f'{CODE}/connections.config', names)
        self.assertIn(f'{CODE}/{publish.PUBLISHING_FILE}', names)
        self.assertFalse(any('mapping' in name for name in names))

    def test_no_zip(self):
        result = self.publish(make_zip=False)
        self.assertIsNone(result.zip_file)
        self.assertFalse(os.path.exists(os.path.join(self.output, f'{CODE}.zip')))

    def test_existing_copy(self):
        self.publish()
        with self.assertRaises(publish.PublishError):
            self.publish()
        self.publish(overwrite=True)

    def test_refused(self):
        dockers = {'MySQL': {'publish_results': False}, 'PostgreSQL': {}}
        self.assertEqual(publish.unpublishable_dockers(self.folder, dockers), ['MySQL'])
        with self.assertRaises(publish.PublishRefused):
            self.publish(dockers=dockers)
        self.assertFalse(os.path.exists(self.output))

    def test_verification_fails_without_writing(self):
        # a node the collection missed (no context, no naming scheme) cannot be replaced; the term catches it
        _write(os.path.join(self.folder, 'notes.txt'), 'ran on gpu-box\n')
        ids = self.identifiers()
        ids.terms.add('gpu-box')
        ids_missing = self.identifiers()
        # the verification gets a term the replacement did not know: simulates a missed identifier
        original = publish._replacements
        publish._replacements = lambda _ids: original(ids_missing)
        try:
            with self.assertRaises(publish.PublishError) as raised:
                self.publish(ids=ids)
        finally:
            publish._replacements = original
        self.assertIn('gpu-box', str(raised.exception))
        self.assertFalse(os.path.exists(os.path.join(self.output, CODE)))
        self.assertEqual([n for n in os.listdir(self.output) if n.startswith('.')], [])

    def test_private_key_fails(self):
        _write(os.path.join(self.folder, 'key.txt'), '-----BEGIN OPENSSH PRIVATE KEY-----\nabc\n')
        with self.assertRaises(publish.PublishError) as raised:
            self.publish()
        self.assertIn('private key', str(raised.exception))

    def test_object_storage(self):
        connections = json.loads(json.dumps(CONNECTIONS))
        connections[0]['object_storage'] = {'store': 'ceph', 'source': 'static', 'endpoint': 's3.lab.example.net:8080',
                                            'bucket': 'team-bucket', 'prefix': 'bexhoma/bucket-pg-tpch-1'}
        connections[1]['object_storage'] = {'store': 'ceph', 'endpoint': 's3.lab.example.net', 'bucket': 'data'}
        _write(os.path.join(self.folder, 'connections.config'), json.dumps(connections))
        _write(os.path.join(self.folder, 's3.log'),
               'http://s3.lab.example.net:8080/team-bucket/bexhoma/bucket-pg-tpch-1/x, data loaded\n')
        ids = self.identifiers()
        self.assertLessEqual({'s3.lab.example.net', 'team-bucket', 'bexhoma/bucket-pg-tpch-1'}, ids.terms)
        self.assertNotIn('data', ids.terms)
        self.publish(ids=ids)
        text = self.all_copy_text()
        for term in ('s3.lab.example.net', 'team-bucket', 'bucket-pg-tpch-1'):
            self.assertNotIn(term, text)
        self.assertIn('data loaded', self.read_copy('s3.log'))

    def test_public_address_warning(self):
        _write(os.path.join(self.folder, 'extra.log'), 'peer 141.1.2.3 connected\n')
        result = self.publish()
        self.assertIn('extra.log: 141.1.2.3', result.warnings)
        self.assertIn('bexhoma.log: 5.3.3.2', result.warnings)
        self.assertIn('141.1.2.3', self.read_copy(publish.PUBLISHING_FILE))


class TestCrate(PublishTestCase):
    """The copy carries its own RO-Crate (D4 of dev/plan-summary-export.md); a crate of -ex rocrate is not copied."""

    def setUp(self):
        super().setUp()
        _write(os.path.join(self.folder, 'queries.config'),
               json.dumps({'name': 'TPC-H', 'intro': 'Runs on cl-worker11.', 'info': '', 'duration': 60}))
        # the crate of -ex rocrate: names a node and lists files of the uncleaned folder
        _write(os.path.join(self.folder, rocrate.METADATA_FILE),
               json.dumps({'@graph': [{'@id': 'sut-PostgreSQL-cl-worker11.yml', 'sha256': '0' * 64}]}))

    def crate(self):
        return {entity['@id']: entity for entity in json.loads(self.read_copy(rocrate.METADATA_FILE))['@graph']}

    def test_crate_describes_the_copy(self):
        self.publish()
        graph = self.crate()
        copy = os.path.join(self.output, CODE)
        on_disk = sorted(os.path.relpath(os.path.join(root, name), copy).replace(os.sep, '/')
                         for root, _dirs, files in os.walk(copy) for name in files
                         if name != rocrate.METADATA_FILE)
        parts = graph['./']['hasPart']
        self.assertEqual(sorted(p['@id'] for p in (parts if isinstance(parts, list) else [parts])), on_disk)
        self.assertIn(publish.PUBLISHING_FILE, on_disk)
        self.assertIn('sut-PostgreSQL-node-5.yml', on_disk)
        for relpath in on_disk:
            with open(os.path.join(copy, relpath), 'rb') as f:
                data = f.read()
            self.assertEqual(graph[relpath]['sha256'], hashlib.sha256(data).hexdigest(), relpath)
            self.assertEqual(graph[relpath]['contentSize'], str(len(data)), relpath)

    def test_crate_is_published_under_cc_by(self):
        self.publish()
        graph = self.crate()
        self.assertEqual(graph['./']['license'], {'@id': 'https://creativecommons.org/licenses/by/4.0/'})
        self.assertIn('bexhoma publish', graph['./']['description'])
        action = graph['./']['mentions']['@id']
        # no summary, so no status of the run
        self.assertNotIn('actionStatus', graph[action])
        self.assertIn('TPC-H', graph[action]['name'])
        self.assertIn('node-5', graph[action]['description'])

    def test_old_crate_not_copied_and_no_identifier(self):
        self.publish()
        text = self.read_copy(rocrate.METADATA_FILE)
        self.assertNotIn('cl-worker', text)
        self.assertNotIn('0' * 64, text)
        self.assertIn(rocrate.METADATA_FILE, self.read_copy(publish.PUBLISHING_FILE))

    def test_crate_in_zip(self):
        result = self.publish()
        with zipfile.ZipFile(result.zip_file) as archive:
            self.assertIn(f'{CODE}/{rocrate.METADATA_FILE}', archive.namelist())


class TestCleanText(unittest.TestCase):

    def test_passwords(self):
        counts = {}
        text = publish.clean_text('MYSQL_ROOT_PASSWORD=abc\nPGPASSWORD: "xyz"\n', [], counts)
        self.assertEqual(text, 'MYSQL_ROOT_PASSWORD=<password>\nPGPASSWORD: "<password>"\n')
        self.assertEqual(counts, {'passwords': 2})

    def test_keys_of_object_storage(self):
        text = publish.clean_text('BEXHOMA_S3_SECRET_KEY=abc\nAWS_ACCESS_KEY_ID: xyz\n', [], {})
        self.assertEqual(text, 'BEXHOMA_S3_SECRET_KEY=<password>\nAWS_ACCESS_KEY_ID: <password>\n')

    def test_reference_to_secret_is_kept(self):
        line = "BEXHOMA_S3_ACCESS_KEY:  <set to the key 'AWS_ACCESS_KEY_ID' in secret 'claim-1'>  Optional: false\n"
        self.assertEqual(publish.clean_text(line, [], {}), line)

    def test_common_namespace_only_in_context(self):
        ids = publish.Identifiers(namespaces={'test'})
        text = publish.clean_text('namespace: test\nthe test passed\n', publish._replacements(ids), {})
        self.assertEqual(text, 'namespace: namespace\nthe test passed\n')

    def test_node_not_inside_longer_name(self):
        ids = publish.Identifiers(nodes={'cl-worker1', 'cl-worker11'})
        text = publish.clean_text('cl-worker1 cl-worker11 cl-worker12', publish._replacements(ids), {})
        self.assertEqual(text, 'node-1 node-2 cl-worker12')

    def test_monitoring_namespace_only_in_context(self):
        ids = publish.Identifiers(namespaces={'monitor'})
        text = publish.clean_text('http://prometheus.monitor.svc:9090 monitor the run', publish._replacements(ids), {})
        self.assertEqual(text, 'http://prometheus.namespace.svc:9090 monitor the run')

    def test_verification_finds_name_inside_word(self):
        tmp = tempfile.mkdtemp()
        try:
            _write(os.path.join(tmp, 'a.log'), 'host xcl-worker3x\n')
            problems, _warnings = publish.verify_folder(tmp, publish.Identifiers(nodes={'cl-worker3'}))
            self.assertEqual(problems, ["a.log: node 'cl-worker3'"])
        finally:
            shutil.rmtree(tmp)


if __name__ == '__main__':
    unittest.main()
