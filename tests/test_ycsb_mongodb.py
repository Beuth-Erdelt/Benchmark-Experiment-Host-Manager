"""
Tests for the mongodb binding in the YCSB images (issue #1188).

The shell scripts of both images select the binding by BEXHOMA_DBMS_TYPE and
write the connection URL. The branch that writes it is run by bash here; the
template and the dockers entries of MongoDB are not part of this (#1187).

Authors: Patrick K. Erdelt
Copyright (C) 2026 Patrick K. Erdelt
SPDX-License-Identifier: AGPL-3.0-or-later
See LICENSE for details.
"""
import os
import re
import shutil
import subprocess
import tempfile
import unittest

_REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_IMAGES = (('generator', 'load'), ('benchmarker', 'run'))
_BRANCH = 'elif [[ "$BEXHOMA_DBMS_TYPE" == "mongodb" ]]; then\n'


def _read(*path):
    with open(os.path.join(_REPO, *path), encoding='utf-8') as f:
        return f.read()


def _script(image):
    return _read('images', 'ycsb', image, f'{image}.sh')


def _properties_branch(image):
    """The commands that write db.properties for MongoDB."""
    text = _script(image)
    start = text.index(_BRANCH) + len(_BRANCH)
    return text[start:text.index('\nelse\n    echo "db.driver=', start)]


def _bash():
    """A bash that runs here; on Windows, bash.exe of System32 is only the launcher of WSL."""
    bash = shutil.which('bash')
    if bash and 'system32' in bash.lower():
        return None
    return bash


class MongoDBImageTest(unittest.TestCase):

    def test_binding_stays_in_both_images(self):
        for image, _ in _IMAGES:
            with self.subTest(image):
                self.assertIn('|mongodb-binding) ;;', _read('images', 'ycsb', image, 'Dockerfile'))
                self.assertIn('jdbc, mongodb and redis only', _read('images', 'ycsb', image, 'NOTICE'))

    def test_both_scripts_write_the_same_properties(self):
        self.assertEqual(_properties_branch('generator'), _properties_branch('benchmarker'))

    def test_binding_is_run_in_both_phases(self):
        for image, phase in _IMAGES:
            with self.subTest(image):
                command = f'bin/ycsb {phase} mongodb -P $FILENAME -P db.properties $YCSB_MAXEXECTIME_FLAG'
                self.assertEqual(_script(image).count(command), 2)   # with and without -s

    def test_load_is_checked(self):
        """The load writes to /tmp/ycsb_load.txt, which the #848 check reads."""
        text = _script('generator')
        block = text[text.index(_BRANCH + '    if test'):]
        block = block[:block.index('\nelse\n')]
        self.assertEqual(block.count('tee -a /tmp/ycsb_load.txt'), 2)
        self.assertEqual(block.count('YCSB_RC=${PIPESTATUS[0]}'), 2)


@unittest.skipUnless(_bash(), 'needs bash')
class MongoDBUrlTest(unittest.TestCase):

    def _url(self, **env):
        values = {'BEXHOMA_HOST': 'sut', 'BEXHOMA_PORT': '9091', 'YCSB_THREADCOUNT': '64', **env}
        with tempfile.TemporaryDirectory() as folder:
            subprocess.run([_bash(), '-c', _properties_branch('generator')], cwd=folder, check=True,
                           env={'PATH': os.environ['PATH'], **values}, capture_output=True)
            with open(os.path.join(folder, 'db.properties'), encoding='utf-8') as f:
                return re.search(r'^mongodb\.url=(.*)$', f.read(), re.MULTILINE).group(1)

    def test_single_node(self):
        self.assertEqual(self._url(BEXHOMA_WORKER_LIST=''),
                         'mongodb://sut:9091/ycsb?w=majority&readPreference=primary&maxPoolSize=64')

    def test_replica_set(self):
        self.assertEqual(
            self._url(BEXHOMA_WORKER_LIST='w-0.w,w-1.w,w-2.w', MONGODB_REPLICASET='rs0'),
            'mongodb://w-0.w:27017,w-1.w:27017,w-2.w:27017/ycsb'
            '?replicaSet=rs0&w=majority&readPreference=primary&maxPoolSize=64')

    def test_parameters(self):
        self.assertEqual(
            self._url(MONGODB_WRITE_CONCERN='1', MONGODB_READ_PREFERENCE='secondaryPreferred', MONGODB_DATABASE='db1'),
            'mongodb://sut:9091/db1?w=1&readPreference=secondaryPreferred&maxPoolSize=64')


class MongoDBScriptsTest(unittest.TestCase):

    def test_scripts_use_the_collection_of_ycsb(self):
        for script in ('initschema-ycsb.sql', 'checkschema-ycsb.sql'):
            with self.subTest(script):
                self.assertIn('usertable', re.sub(r'//.*', '', _read('experiments', 'ycsb', 'MongoDB', script)))

    def test_check_scans_nothing(self):
        text = re.sub(r'//.*', '', _read('experiments', 'ycsb', 'MongoDB', 'checkschema-ycsb.sql'))
        self.assertNotIn('countDocuments', text)


if __name__ == '__main__':
    unittest.main()
