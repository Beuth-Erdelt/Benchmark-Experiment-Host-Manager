"""
Tests of the program for S3 operations in the dashboard pod (:mod:`bexhoma.object_storage_client`).

Authors: Patrick K. Erdelt
Copyright (C) 2026 Patrick K. Erdelt
SPDX-License-Identifier: AGPL-3.0-or-later
See LICENSE for details.
"""
from __future__ import annotations

import ast
import json
import subprocess
import sys
import unittest
from unittest import mock

from bexhoma import object_storage, object_storage_client as program
from bexhoma.cluster.object_storage import PROGRAM_LOADER

from .object_storage_fakes import ACCESS_KEY, SECRET_KEY, FakeS3

MARKER = {'name': 'n', 'pair': 'p', 'experiment': '1', 'created': 'now'}


class ProgramTest(unittest.TestCase):

    def setUp(self):
        self.s3 = FakeS3()

    def run_op(self, op, prefix='bexhoma/n', **fields):
        return program.run({'op': op, 'bucket': 'b', 'prefix': prefix, 'access_key': ACCESS_KEY,
                            'secret_key': SECRET_KEY, **fields}, client=self.s3)

    def fill(self, number=5, prefix='bexhoma/n'):
        for i in range(number):
            self.s3.objects[('b', f'{prefix}/{i}')] = b'abc'

    def test_same_marker_name(self):
        self.assertEqual(program.MARKER, object_storage.MARKER)

    def test_imports_only_boto3_and_the_standard_library(self):
        with open(program.__file__, encoding='utf-8') as f:
            tree = ast.parse(f.read())
        modules = {alias.name.split('.')[0] for node in ast.walk(tree) if isinstance(node, ast.Import)
                   for alias in node.names} | {
            node.module.split('.')[0] for node in ast.walk(tree) if isinstance(node, ast.ImportFrom)}
        self.assertEqual({m for m in modules if m not in sys.stdlib_module_names}, {'boto3', 'botocore'})

    def test_check(self):
        self.assertEqual(self.run_op('check'), {'ok': True})
        self.assertEqual(self.s3.objects, {})
        for method, code, step in (('put_object', 'AccessDenied', 'permission'),
                                   ('put_object', 'SignatureDoesNotMatch', 'credentials'),
                                   ('put_object', 'NoSuchBucket', 'bucket'),
                                   ('list_objects_v2', 'Odd', 'list'), ('delete_object', 'Odd', 'delete')):
            self.s3.fail = {method: code}
            self.assertEqual(self.run_op('check')['step'], step)

    def test_create_and_read(self):
        self.assertEqual(self.run_op('read'), {'ok': True, 'marker': None, 'objects': False})
        self.assertTrue(self.run_op('create', marker=MARKER)['ok'])
        self.assertTrue(self.run_op('create', marker=MARKER)['ok'], 'can be repeated')
        self.assertEqual(self.run_op('read'), {'ok': True, 'marker': MARKER, 'objects': False})
        self.fill()
        self.assertTrue(self.run_op('read')['objects'])
        self.assertFalse(self.run_op('create', marker={**MARKER, 'pair': 'q'})['ok'])

    def test_create_refuses_foreign_objects(self):
        self.fill()
        self.assertFalse(self.run_op('create', marker=MARKER)['ok'])

    def test_size_pages_and_ignores_the_marker_and_neighbours(self):
        self.run_op('create', marker=MARKER)
        self.fill(7)
        self.fill(3, prefix='bexhoma/n2')
        self.assertEqual(self.run_op('size'), {'ok': True, 'objects': 7, 'bytes': 21})
        self.assertEqual(self.run_op('size', prefix='')['objects'], 11)

    def test_purge(self):
        self.run_op('create', marker=MARKER)
        self.fill(5)
        self.fill(2, prefix='bexhoma/n2')
        self.s3.uploads = ['bexhoma/n/big', 'bexhoma/n2/big']
        self.assertEqual(self.run_op('purge', name='n', pair='p'), {'ok': True, 'done': True, 'deleted': 5})
        self.assertEqual(sorted(key for _, key in self.s3.objects), ['bexhoma/n2/0', 'bexhoma/n2/1'])
        self.assertEqual(self.s3.deleted[-1], 'bexhoma/n/.bexhoma.json', 'the marker goes last')
        self.assertEqual(self.s3.uploads, ['bexhoma/n2/big'])
        self.assertTrue(self.run_op('purge', name='n', pair='p')['done'], 'can be repeated')

    def test_purge_goes_on_where_it_stopped(self):
        self.run_op('create', marker=MARKER)
        self.fill(5)
        with mock.patch.object(program, 'DELETE_BATCH', 2):
            answers = []
            while not answers or not answers[-1]['done']:
                answers.append(self.run_op('purge', name='n', pair='p', seconds=-1))
        self.assertGreater(len(answers), 1)
        self.assertEqual(self.s3.objects, {})

    def test_purge_refuses(self):
        self.fill()
        before = dict(self.s3.objects)
        self.assertIn('no marker', self.run_op('purge', name='n', pair='p')['error'])
        self.s3.objects[('b', 'bexhoma/n/.bexhoma.json')] = json.dumps(MARKER).encode()
        before = dict(self.s3.objects)
        for fields in ({'name': 'n', 'pair': 'q'}, {'name': 'm', 'pair': 'p'}, {'name': 'n', 'pair': ''}, {},
                       {'name': 'n', 'pair': 'p', 'prefix': ''}, {'name': 'n', 'pair': 'p', 'prefix': '/'}):
            with self.subTest(fields=fields):
                self.assertFalse(self.run_op('purge', **fields)['ok'])
        self.s3.objects[('b', 'bexhoma/n/.bexhoma.json')] = b'not json'
        self.assertFalse(self.run_op('purge', name='n', pair='p')['ok'])
        self.s3.objects[('b', 'bexhoma/n/.bexhoma.json')] = json.dumps(MARKER).encode()
        self.assertEqual(self.s3.objects, before)

    def test_markers(self):
        self.run_op('create', marker=MARKER)
        self.fill(2, prefix='bexhoma/foreign')
        self.assertEqual(self.run_op('markers', prefix='bexhoma')['markers'], [MARKER])

    def test_errors_hold_no_key(self):
        def fail(**kwargs):
            raise RuntimeError(f'bad {ACCESS_KEY} {SECRET_KEY}')
        self.s3.list_objects_v2 = fail
        answer = self.run_op('size')
        self.assertFalse(answer['ok'])
        self.assertNotIn(ACCESS_KEY, json.dumps(answer))
        self.assertNotIn(SECRET_KEY, json.dumps(answer))

    def test_program_from_standard_input_does_not_wait_for_the_end_of_input(self):
        process = subprocess.Popen([sys.executable, '-c', PROGRAM_LOADER], stdin=subprocess.PIPE,
                                   stdout=subprocess.PIPE, text=True)
        self.addCleanup(process.stdout.close)
        self.addCleanup(process.stdin.close)
        with open(program.__file__, encoding='utf-8') as file:
            process.stdin.write(json.dumps(file.read()) + '\n')
        process.stdin.write(json.dumps({'op': 'unknown'}) + '\n')
        process.stdin.flush()
        # standard input stays open, as with an exec through the Kubernetes API
        self.assertEqual(json.loads(process.stdout.readline())['step'], 'request')
        self.assertEqual(process.wait(timeout=30), 0)


if __name__ == '__main__':
    unittest.main()
