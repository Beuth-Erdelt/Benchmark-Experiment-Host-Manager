"""
Add Bexhoma's other licences to the Zenodo record of a release.

Zenodo's GitHub integration archives every published release, but it reads only one licence from
`.zenodo.json` (AGPL-3.0-or-later). This script waits until the record of the release exists, then adds
CC-BY-4.0, CC-BY-NC-SA-4.0 and Apache-2.0 to it: it opens an edit draft of the published record, extends
`metadata.rights` and publishes the draft again. No new version is created, and the DOI stays.

Usage:
    ZENODO_TOKEN=... python scripts/zenodo-licences.py --tag v0.14.2 --concept 12345678
    ZENODO_TOKEN=... python scripts/zenodo-licences.py --tag v0.14.2 --record 12345679

The token is a personal access token of the record's owner with the scopes deposit:write and deposit:actions.
Running it again on a record that already holds all licences changes nothing.

Authors: Patrick K. Erdelt
Copyright (C) 2026 Patrick K. Erdelt
SPDX-License-Identifier: AGPL-3.0-or-later
See LICENSE for details.
"""
import argparse
import json
import os
import sys
import time
import urllib.error
import urllib.request

# ids of Zenodo's licence vocabulary (lowercase SPDX), in the order they appear on the record
LICENCES = ['agpl-3.0-or-later', 'cc-by-4.0', 'cc-by-nc-sa-4.0', 'apache-2.0']
# the parts of a draft that are sent back when it is updated; the rest (links, ids, dates) is read-only
DRAFT_KEYS = ('access', 'files', 'metadata', 'custom_fields', 'pids')
USER_AGENT = 'bexhoma-release-workflow'
# InvenioRDM's own format. For application/json Zenodo answers in its legacy format, which has one
# `metadata.license` instead of `metadata.rights` and cannot be sent back as a draft.
RECORD_FORMAT = 'application/vnd.inveniordm.v1+json'


def version_matches(version, tag):
    """True if the version Zenodo took from the release equals the tag, with or without a leading v."""
    if not version:
        return False
    return version.lstrip('v') == tag.lstrip('v')


def merged_rights(rights, licences=LICENCES):
    """
    The rights of a record extended by the licences it lacks, or None if it holds all of them.

    Entries that are not in the list (a licence added by hand) are kept in front. An entry with an id is
    reduced to it: Zenodo returns it with title and link, but accepts only the id or the free text, not both.
    """
    present = {entry.get('id') for entry in rights or []}
    missing = [licence for licence in licences if licence not in present]
    if not missing:
        return None
    kept = [{'id': entry['id']} if entry.get('id') else entry for entry in rights or []]
    return kept + [{'id': licence} for licence in missing]


def draft_body(draft):
    """The writable parts of a draft, to be sent back with PUT."""
    return {key: draft[key] for key in DRAFT_KEYS if key in draft}


class Zenodo:
    """Minimal client of Zenodo's records API (InvenioRDM)."""

    def __init__(self, url, token):
        self.url = url.rstrip('/')
        self.token = token

    def request(self, method, path, body=None):
        data = None if body is None else json.dumps(body).encode('utf-8')
        request = urllib.request.Request(self.url + path, data=data, method=method)
        request.add_header('Accept', RECORD_FORMAT)
        request.add_header('User-Agent', USER_AGENT)
        if self.token:
            request.add_header('Authorization', 'Bearer ' + self.token)
        if data is not None:
            request.add_header('Content-Type', 'application/json')
        with urllib.request.urlopen(request, timeout=60) as response:
            content = response.read()
        return json.loads(content) if content else {}

    def latest_version(self, record):
        return self.request('GET', f'/api/records/{record}/versions/latest')

    def record(self, record):
        return self.request('GET', f'/api/records/{record}')

    def edit(self, record):
        """Open an edit draft of a published record and return it."""
        self.request('POST', f'/api/records/{record}/draft')
        return self.request('GET', f'/api/records/{record}/draft')

    def update(self, record, body):
        return self.request('PUT', f'/api/records/{record}/draft', body)

    def publish(self, record):
        return self.request('POST', f'/api/records/{record}/draft/actions/publish')

    def discard(self, record):
        return self.request('DELETE', f'/api/records/{record}/draft')


def wait_for_release(zenodo, concept, tag, wait, interval):
    """The record of the release, once Zenodo has archived it; None after `wait` seconds."""
    deadline = time.monotonic() + wait
    while True:
        try:
            latest = zenodo.latest_version(concept)
            version = latest.get('metadata', {}).get('version')
            if version_matches(version, tag):
                return latest
            print(f'latest archived version is {version}, waiting for {tag}')
        except urllib.error.HTTPError as error:
            print(f'record {concept} not readable yet: HTTP {error.code}')
        if time.monotonic() + interval > deadline:
            return None
        time.sleep(interval)


def add_licences(zenodo, record_id, dry_run=False):
    """Add the missing licences to a published record. Returns True if the record was changed."""
    record = zenodo.record(record_id)
    rights = merged_rights(record.get('metadata', {}).get('rights'))
    if rights is None:
        print(f'record {record_id} already holds {", ".join(LICENCES)}')
        return False
    print(f'record {record_id}: rights become {", ".join(entry.get("id", "?") for entry in rights)}')
    if dry_run:
        return False
    draft = zenodo.edit(record_id)
    draft['metadata']['rights'] = merged_rights(draft['metadata'].get('rights')) or draft['metadata']['rights']
    try:
        # an invalid field does not fail the update: it is dropped and named in `errors`
        errors = (zenodo.update(record_id, draft_body(draft)) or {}).get('errors')
        if errors:
            zenodo.discard(record_id)
            raise ValueError(f'draft of record {record_id} is not valid: {errors}')
        zenodo.publish(record_id)
    except urllib.error.HTTPError as error:
        print(f'::error::update of record {record_id} failed: HTTP {error.code} {error.read()[:2000]!r}')
        zenodo.discard(record_id)
        raise
    print(f'record {record_id} published with {len(rights)} licences')
    return True


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.split('\n\n')[0])
    parser.add_argument('--tag', required=True, help='release tag, e.g. v0.14.2')
    which = parser.add_mutually_exclusive_group(required=True)
    which.add_argument('--concept', help='concept record id: wait until its latest version is the tag')
    which.add_argument('--record', help='record id of the release itself: no waiting')
    parser.add_argument('--wait', type=int, default=3600, help='seconds to wait for the archive (default 3600)')
    parser.add_argument('--interval', type=int, default=60, help='seconds between checks (default 60)')
    parser.add_argument('--url', default=os.environ.get('ZENODO_URL', 'https://zenodo.org'))
    parser.add_argument('--dry-run', action='store_true', help='only show what would change')
    args = parser.parse_args(argv)
    token = os.environ.get('ZENODO_TOKEN', '')
    if not token and not args.dry_run:
        print('::error::ZENODO_TOKEN is not set')
        return 1
    zenodo = Zenodo(args.url, token)
    if args.record:
        record_id = args.record
        version = zenodo.record(record_id).get('metadata', {}).get('version')
        if not version_matches(version, args.tag):
            print(f'::error::record {record_id} has version {version}, not {args.tag}')
            return 1
    else:
        latest = wait_for_release(zenodo, args.concept, args.tag, args.wait, args.interval)
        if latest is None:
            print(f'::error::Zenodo has not archived {args.tag} within {args.wait} s')
            return 1
        record_id = latest['id']
    add_licences(zenodo, record_id, dry_run=args.dry_run)
    return 0


if __name__ == '__main__':
    sys.exit(main())
