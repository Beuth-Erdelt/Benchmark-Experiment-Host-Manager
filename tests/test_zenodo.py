"""
.zenodo.json and scripts/zenodo-licences.py.

Zenodo's GitHub integration reads .zenodo.json instead of CITATION.cff, so both must describe the software alike,
and the licence must be a single string, else the release is not archived. The script adds the other licences to
the record afterwards; it is tested against a fake client, without network.

Authors: Patrick K. Erdelt
Copyright (C) 2026 Patrick K. Erdelt
SPDX-License-Identifier: AGPL-3.0-or-later
See LICENSE for details.
"""
import importlib.util
import io
import json
import os
import re
import unittest
import urllib.error
from unittest import mock

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SCRIPT = os.path.join(REPO, 'scripts', 'zenodo-licences.py')
spec = importlib.util.spec_from_file_location('zenodo_licences', SCRIPT)
zenodo_licences = importlib.util.module_from_spec(spec)
spec.loader.exec_module(zenodo_licences)


def read(name):
    with open(os.path.join(REPO, name), encoding='utf-8') as f:
        return f.read()


class ZenodoJsonTest(unittest.TestCase):

    def setUp(self):
        self.zenodo = json.loads(read('.zenodo.json'))
        self.codemeta = json.loads(read('codemeta.json'))
        self.citation = read('CITATION.cff')

    def test_single_licence(self):
        # a list fails the metadata load of the GitHub integration, and the release is not archived
        self.assertEqual(self.zenodo['license'], 'AGPL-3.0-or-later')
        self.assertRegex(self.citation, r'(?m)^license: AGPL-3.0-or-later\s*$')

    def test_licences_of_the_script_match_codemeta(self):
        spdx = [url.rsplit('/', 1)[1].lower() for url in self.codemeta['license']]
        self.assertEqual(spdx, zenodo_licences.LICENCES)

    def test_title_and_keywords(self):
        self.assertEqual(self.zenodo['title'], self.codemeta['name'])
        self.assertIn(f'title: "{self.zenodo["title"]}"', self.citation)
        self.assertEqual(self.zenodo['keywords'], self.codemeta['keywords'])

    def test_description_contains_the_abstract(self):
        self.assertIn(self.codemeta['description'], self.zenodo['description'])

    def test_creators_and_contributors(self):
        authors = [f'{a["familyName"]}, {a["givenName"]}' for a in self.codemeta['author']]
        self.assertEqual([c['name'] for c in self.zenodo['creators']], authors)
        self.assertEqual(self.zenodo['creators'][0]['orcid'], self.codemeta['author'][0]['@id'].rsplit('/', 1)[1])
        contributors = [f'{c["familyName"]}, {c["givenName"]}' for c in self.codemeta['contributor']]
        self.assertEqual([c['name'] for c in self.zenodo['contributors']], contributors)

    def test_publications_by_doi(self):
        dois = {r['identifier'] for r in self.zenodo['related_identifiers'] if r['relation'] == 'isDescribedBy'}
        self.assertEqual(dois, set(re.findall(r'https://doi.org/(\S+?)"', json.dumps(self.codemeta['referencePublication']))))

    def test_no_version(self):
        # the GitHub integration takes the version from the tag; a fixed one would be wrong after the next bump
        self.assertNotIn('version', self.zenodo)


class FakeZenodo:
    """Records the calls of the script; a published record and its edit draft hold the same rights."""

    def __init__(self, rights, versions=('v0.14.1', 'v0.14.2'), fail_update=False, errors=None):
        self.rights = rights
        self.versions = list(versions)
        self.fail_update = fail_update
        self.errors = errors
        self.calls = []

    def latest_version(self, record):
        self.calls.append('latest')
        version = self.versions.pop(0) if len(self.versions) > 1 else self.versions[0]
        return {'id': '200', 'metadata': {'version': version}}

    def record(self, record):
        self.calls.append('record')
        return {'id': record, 'metadata': {'version': 'v0.14.2', 'rights': list(self.rights)}}

    def edit(self, record):
        self.calls.append('edit')
        return {'id': record, 'links': {}, 'pids': {'doi': {}}, 'files': {'enabled': True},
                'metadata': {'title': 'Bexhoma', 'rights': list(self.rights)}}

    def update(self, record, body):
        self.calls.append('update')
        if self.fail_update:
            raise urllib.error.HTTPError('url', 400, 'bad', {}, io.BytesIO(b'{"message": "bad"}'))
        self.body = body
        return {'errors': self.errors} if self.errors else {}

    def publish(self, record):
        self.calls.append('publish')

    def discard(self, record):
        self.calls.append('discard')


class LicenceScriptTest(unittest.TestCase):

    def test_version_matches(self):
        self.assertTrue(zenodo_licences.version_matches('v0.14.2', 'v0.14.2'))
        self.assertTrue(zenodo_licences.version_matches('0.14.2', 'v0.14.2'))
        self.assertFalse(zenodo_licences.version_matches('v0.14.1', 'v0.14.2'))
        self.assertFalse(zenodo_licences.version_matches(None, 'v0.14.2'))

    def test_merged_rights(self):
        merged = zenodo_licences.merged_rights([{'id': 'agpl-3.0-or-later', 'title': {'en': 'AGPL'}}])
        self.assertEqual([r['id'] for r in merged], zenodo_licences.LICENCES)
        # Zenodo rejects an entry with both id and title
        self.assertEqual(merged[0], {'id': 'agpl-3.0-or-later'})
        # a free-text licence has no id and is kept as it is
        self.assertEqual(zenodo_licences.merged_rights([{'title': {'en': 'own'}}])[0], {'title': {'en': 'own'}})
        self.assertIsNone(zenodo_licences.merged_rights([{'id': i} for i in zenodo_licences.LICENCES]))
        # a licence added by hand is kept
        merged = zenodo_licences.merged_rights([{'id': 'mit'}])
        self.assertEqual([r['id'] for r in merged], ['mit'] + zenodo_licences.LICENCES)
        self.assertEqual(len(zenodo_licences.merged_rights(None)), len(zenodo_licences.LICENCES))

    def test_draft_body_drops_read_only_parts(self):
        body = zenodo_licences.draft_body({'id': '1', 'links': {}, 'metadata': {}, 'pids': {}, 'files': {}})
        self.assertEqual(set(body), {'metadata', 'pids', 'files'})

    def test_adds_missing_licences(self):
        fake = FakeZenodo([{'id': 'agpl-3.0-or-later'}])
        self.assertTrue(zenodo_licences.add_licences(fake, '200'))
        self.assertEqual(fake.calls, ['record', 'edit', 'update', 'publish'])
        self.assertEqual([r['id'] for r in fake.body['metadata']['rights']], zenodo_licences.LICENCES)
        self.assertNotIn('links', fake.body)

    def test_nothing_to_do(self):
        fake = FakeZenodo([{'id': i} for i in zenodo_licences.LICENCES])
        self.assertFalse(zenodo_licences.add_licences(fake, '200'))
        self.assertEqual(fake.calls, ['record'])

    def test_dry_run_changes_nothing(self):
        fake = FakeZenodo([{'id': 'agpl-3.0-or-later'}])
        self.assertFalse(zenodo_licences.add_licences(fake, '200', dry_run=True))
        self.assertEqual(fake.calls, ['record'])

    def test_failed_update_discards_the_draft(self):
        fake = FakeZenodo([{'id': 'agpl-3.0-or-later'}], fail_update=True)
        with self.assertRaises(urllib.error.HTTPError):
            zenodo_licences.add_licences(fake, '200')
        self.assertEqual(fake.calls, ['record', 'edit', 'update', 'discard'])

    def test_invalid_draft_is_not_published(self):
        fake = FakeZenodo([{'id': 'agpl-3.0-or-later'}], errors=[{'field': 'metadata.rights', 'messages': ['bad']}])
        with self.assertRaises(ValueError):
            zenodo_licences.add_licences(fake, '200')
        self.assertEqual(fake.calls, ['record', 'edit', 'update', 'discard'])

    def test_requests_the_format_with_rights(self):
        # application/json is Zenodo's legacy format: metadata.license instead of metadata.rights
        with mock.patch.object(zenodo_licences.urllib.request, 'urlopen') as urlopen:
            urlopen.return_value.__enter__.return_value.read.return_value = b'{}'
            zenodo_licences.Zenodo('https://zenodo.org', '').record('1')
        self.assertEqual(urlopen.call_args.args[0].get_header('Accept'), 'application/vnd.inveniordm.v1+json')

    def test_waits_for_the_release(self):
        fake = FakeZenodo([], versions=('v0.14.1', 'v0.14.1', 'v0.14.2'))
        latest = zenodo_licences.wait_for_release(fake, '100', 'v0.14.2', wait=10, interval=0)
        self.assertEqual(latest['metadata']['version'], 'v0.14.2')
        self.assertEqual(fake.calls, ['latest'] * 3)

    def test_gives_up_after_wait(self):
        fake = FakeZenodo([], versions=('v0.14.1',))
        self.assertIsNone(zenodo_licences.wait_for_release(fake, '100', 'v0.14.2', wait=0, interval=1))

    def test_no_token(self):
        with mock.patch.dict(os.environ, {'ZENODO_TOKEN': ''}):
            self.assertEqual(zenodo_licences.main(['--tag', 'v0.14.2', '--record', '1']), 1)


if __name__ == '__main__':
    unittest.main()
