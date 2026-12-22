"""
Tests for the SUT SSH key Secret (bexhoma/ssh.py).

The hardware benchmarker runs fio and sysbench on the SUT over SSH. No key is built into the images:
bexhoma creates an ed25519 key pair per SUT, the SUT authorizes the public key and the benchmarking jobs
get the private key. Covers the Secret document, the template patch with the Secret on and off, the
option in cluster.config, and that no key is committed under images/.

Authors: Patrick K. Erdelt
Copyright (C) 2026 Patrick K. Erdelt
SPDX-License-Identifier: AGPL-3.0-or-later
See LICENSE for details.
"""
import ast
import os
import subprocess
import unittest

import yaml
from cryptography.hazmat.primitives import serialization

from bexhoma.ssh import SSH_KEYS, SSH_VOLUME, apply_ssh_volume, build_ssh_secret

_REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _load(template):
    with open(os.path.join(_REPO, 'k8s', template)) as f:
        return [d for d in yaml.safe_load_all(f) if isinstance(d, dict)]


def _pod_spec(docs, kind):
    return next(d for d in docs if d.get('kind') == kind)['spec']['template']['spec']


class SshSecretTest(unittest.TestCase):
    """The generated Secret: name, labels, keys, and a private key that matches the authorized public key."""

    @classmethod
    def setUpClass(cls):
        cls.labels = {'app': 'bexhoma', 'component': 'ssh', 'configuration': 'Hardware-1', 'experiment': '123'}
        cls.secret = build_ssh_secret('bexhoma-ssh-hardware-1-123', 'bexhoma-sut-hardware-1-123', cls.labels)

    def test_document(self):
        self.assertEqual(self.secret['kind'], 'Secret')
        self.assertEqual(self.secret['metadata']['name'], 'bexhoma-ssh-hardware-1-123')
        self.assertEqual(self.secret['metadata']['labels'], self.labels)
        self.assertEqual(set(self.secret['stringData']), set(SSH_KEYS))

    def test_key_pair_matches(self):
        private = serialization.load_ssh_private_key(self.secret['stringData']['id_ed25519'].encode(), None)
        authorized = self.secret['stringData']['authorized_keys']
        kind, blob, comment = authorized.split()
        self.assertEqual(kind, 'ssh-ed25519')
        self.assertEqual(comment, 'bexhoma-sut-hardware-1-123')
        self.assertTrue(authorized.endswith('\n'))
        public = private.public_key().public_bytes(
            serialization.Encoding.OpenSSH, serialization.PublicFormat.OpenSSH).decode()
        self.assertEqual(f'{kind} {blob}', public)
        self.assertTrue(self.secret['stringData']['id_ed25519'].startswith('-----BEGIN OPENSSH PRIVATE KEY-----'))

    def test_fresh_key_per_call(self):
        other = build_ssh_secret('x')
        self.assertNotEqual(other['stringData']['id_ed25519'], self.secret['stringData']['id_ed25519'])
        self.assertEqual(other['metadata']['labels'], {})


class ApplySshVolumeTest(unittest.TestCase):
    """Templates: Secret name filled in when the SUT uses SSH; volume and mounts removed otherwise."""

    def _check(self, template, kind, container):
        spec = _pod_spec(_load(template), kind)
        self.assertTrue(apply_ssh_volume(spec, 'bexhoma-ssh-hardware-1-123'), template)
        vol = next(v for v in spec['volumes'] if v['name'] == SSH_VOLUME)
        self.assertEqual(vol['secret']['secretName'], 'bexhoma-ssh-hardware-1-123')
        cont = next(c for c in spec['containers'] if c['name'] == container)
        mount = next(m for m in cont['volumeMounts'] if m['name'] == SSH_VOLUME)
        self.assertEqual(mount['mountPath'], '/etc/bexhoma-ssh')
        self.assertTrue(mount['readOnly'])
        spec = _pod_spec(_load(template), kind)
        self.assertFalse(apply_ssh_volume(spec, ''), template)
        self.assertNotIn(SSH_VOLUME, [v['name'] for v in spec['volumes'] or []])
        for c in spec['containers']:
            self.assertNotIn(SSH_VOLUME, [m['name'] for m in c.get('volumeMounts') or []])

    def test_hardware_sut(self):
        self._check('deploymenttemplate-Hardware.yml', 'Deployment', 'dbms')

    def test_hardware_benchmarker(self):
        self._check('jobtemplate-benchmarking-hardware.yml', 'Job', 'dbmsbenchmarker')

    def test_template_without_ssh_volume(self):
        spec = _pod_spec(_load('deploymenttemplate-PostgreSQL.yml'), 'Deployment')
        before = yaml.safe_dump(spec)
        self.assertFalse(apply_ssh_volume(spec, 'sec'))
        self.assertFalse(apply_ssh_volume(spec, ''))
        self.assertEqual(yaml.safe_dump(spec), before)


class SshConfigurationTest(unittest.TestCase):

    def test_hardware_asks_for_a_key(self):
        with open(os.path.join(_REPO, 'k8s-cluster.config'), encoding='utf-8') as f:
            dockers = ast.literal_eval(f.read())['dockers']
        self.assertEqual(dockers['Hardware'].get('ssh'), {'secret': True})

    def test_no_private_key_committed(self):
        files = subprocess.run(['git', 'ls-files', '-z'], cwd=_REPO, capture_output=True,
                               check=True).stdout.decode('utf-8').split('\0')
        committed = []
        for rel in files:
            if not rel.startswith(('images/', 'k8s/', 'bexhoma/', 'experiments/')):
                continue
            path = os.path.join(_REPO, rel)
            if not os.path.isfile(path):
                continue
            with open(path, 'rb') as f:
                if b'PRIVATE KEY-----' in f.read():
                    committed.append(rel)
        self.assertEqual(committed, [])


if __name__ == '__main__':
    unittest.main()
