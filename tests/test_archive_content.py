"""
What the repository, and so every release archive on GitHub and Zenodo, may contain.

* The zips of the collector validations (``tests/validations/``) hold no pod describes: they name every node
  with its address, and no validation reads them.
* Material of others under Apache-2.0 has the licence text next to it, and the licence is listed in
  ``codemeta.json`` (from where the Zenodo licence workflow takes it, see ``tests/test_zenodo.py``).

Authors: Patrick K. Erdelt
Copyright (C) 2026 Patrick K. Erdelt
SPDX-License-Identifier: AGPL-3.0-or-later
See LICENSE for details.
"""
import glob
import json
import os
import unittest
import zipfile

_REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

#: Folders of material of others under Apache-2.0 (see THIRD_PARTY.md).
APACHE_FOLDERS = ['images/ycsb/benchmarker/workloads', 'images/ycsb/generator/workloads', 'images/benchbase/config']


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


if __name__ == '__main__':
    unittest.main()
