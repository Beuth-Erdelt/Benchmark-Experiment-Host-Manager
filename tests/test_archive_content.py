"""
What the repository, and so every release archive on GitHub and Zenodo, may contain.

* The zips of the collector validations (``tests/validations/``) hold no pod describes: they name every node
  with its address, and no validation reads them.
* Material of others under Apache-2.0 has the licence text next to it, and the licence is listed in
  ``codemeta.json`` (from where the Zenodo licence workflow takes it, see ``tests/test_zenodo.py``).
* The logs of the demo runs name no user folder of the computer they were recorded on.

Authors: Patrick K. Erdelt
Copyright (C) 2026 Patrick K. Erdelt
SPDX-License-Identifier: AGPL-3.0-or-later
See LICENSE for details.
"""
import glob
import json
import os
import re
import subprocess
import unittest
import zipfile

_REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

#: Folders of material of others under Apache-2.0 (see THIRD_PARTY.md).
APACHE_FOLDERS = ['images/ycsb/benchmarker/workloads', 'images/ycsb/generator/workloads', 'images/benchbase/config']

#: A user folder on Windows, macOS, Linux or WSL; group 1 is the user name (cut off in some PowerShell messages).
USER_FOLDER = re.compile(r'(?:\b[a-z]:[\\/]+users[\\/]+|\b[a-z]--users-|(?<![\w.-])(?:/mnt/[a-z]|/[a-z])?/(?:users|home)/)([\w<][\w.<>-]*)',
                         re.IGNORECASE)
#: Not persons: the example of the docs, and home folders inside the containers (``<user>`` is the placeholder).
NO_PERSON = {'myself', 'bench', 'monetdb', 'yugabyte', 'hammerdb-6.0'}


def _user_folders(text):
    """(line number, folder) of every user folder in the text that may name a person."""
    return [(n, m.group(0)) for n, line in enumerate(text.splitlines(), 1) for m in USER_FOLDER.finditer(line)
            if not m.group(1).startswith('<user>') and m.group(1).lower() not in NO_PERSON]


def _tracked_logs():
    """Files under ``logs_tests/`` that git tracks (all but ``local/`` when git is not available)."""
    try:
        out = subprocess.run(['git', 'ls-files', '-z', '--', 'logs_tests'], cwd=_REPO,
                             capture_output=True, check=True).stdout
        return [f for f in out.decode('utf-8').split('\0') if f]
    except (OSError, subprocess.CalledProcessError):
        files = glob.glob(os.path.join(_REPO, 'logs_tests', '**', '*'), recursive=True)
        files = [os.path.relpath(f, _REPO).replace(os.sep, '/') for f in files if os.path.isfile(f)]
        return [f for f in files if not f.startswith('logs_tests/local/')]


class ArchiveContentTest(unittest.TestCase):

    def test_validation_zips_hold_no_pod_describes(self):
        zips = sorted(glob.glob(os.path.join(_REPO, 'tests', 'validations', '*.zip')))
        self.assertTrue(zips, 'no validation zips found, the check would be void')
        for path in zips:
            with self.subTest(zip=os.path.basename(path)), zipfile.ZipFile(path) as archive:
                self.assertEqual([m for m in archive.namelist() if m.endswith('.describe.log')], [])

    def test_apache_licence_next_to_the_material(self):
        for folder in APACHE_FOLDERS:
            with self.subTest(folder=folder):
                with open(os.path.join(_REPO, folder, 'LICENSE.txt'), encoding='utf-8') as f:
                    self.assertIn('Apache License', f.read(200))

    def test_apache_licence_in_codemeta(self):
        with open(os.path.join(_REPO, 'codemeta.json'), encoding='utf-8') as f:
            self.assertIn('https://spdx.org/licenses/Apache-2.0', json.load(f)['license'])

    def test_logs_name_no_user_folder(self):
        files = _tracked_logs()
        self.assertTrue(files, 'no logs found, the check would be void')
        for rel in files:
            with open(os.path.join(_REPO, rel), encoding='utf-8', errors='replace') as f:
                found = _user_folders(f.read())
            with self.subTest(file=rel):
                self.assertEqual(found, [], f'{rel}: replace the user name by <user>')

    def test_user_folders_are_found(self):
        for text in (r'In C:\Users\Jane\x.ps1:146', r"'C:\\Users\\Jane\\x'", 'C:/Users/jane/x', r'(C:\Users\Jan...= x',
                     '/home/jane/benchmarks', '/Users/jane/x', '/mnt/c/Users/jane/x', '/c/Users/jane/x',
                     'c--Users-Jane-workspace'):
            with self.subTest(text=text):
                self.assertEqual(len(_user_folders(text)), 1)
        for text in (r'C:\Users\<user>\x.ps1', r'(C:\Users\<user>...= x', 'c--Users-<user>-workspace', '/home/myself/benchmarks',
                     'https://hub.docker.com/v2/users/login/'):
            with self.subTest(text=text):
                self.assertEqual(_user_folders(text), [])


if __name__ == '__main__':
    unittest.main()
