"""
The streams scripts/docs-stream-1..3 (.sh / .ps1) run all test-docs-* scripts in three
parallel windows. This checks that every test-docs-* script is in exactly one stream, that
both variants of a stream list the same scripts, the order constraints between scripts, and
that no run waits for the DBMS of the other streams.

Authors: Patrick K. Erdelt
Copyright (C) 2026 Patrick K. Erdelt
SPDX-License-Identifier: AGPL-3.0-or-later
See LICENSE for details.
"""
import glob
import os
import re
import unittest

_SCRIPTS = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'scripts')
_STREAMS = (1, 2, 3)
#: One script name per line of the list: "    test-docs-x" (.sh) or "    'test-docs-x'" (.ps1).
_ENTRY = re.compile(r"^\s+'?(test-docs-[a-z0-9-]+)'?\s*$")


def _stream(number, kind):
    """The test-docs-* scripts of a stream, in their order."""
    with open(os.path.join(_SCRIPTS, f'docs-stream-{number}.{kind}'), encoding='utf-8') as f:
        return [m.group(1) for line in f if (m := _ENTRY.match(line))]


class DocsStreamsTest(unittest.TestCase):

    def test_variants_agree(self):
        for number in _STREAMS:
            with self.subTest(stream=number):
                self.assertEqual(_stream(number, 'sh'), _stream(number, 'ps1'))

    def test_every_script_in_exactly_one_stream(self):
        for kind in ('sh', 'ps1'):
            scripts = sorted(os.path.splitext(os.path.basename(p))[0]
                             for p in glob.glob(os.path.join(_SCRIPTS, f'test-docs-*.{kind}')))
            listed = [s for number in _STREAMS for s in _stream(number, kind)]
            with self.subTest(kind=kind):
                self.assertEqual(sorted(listed), scripts,
                                 'add a new test-docs-* script to one of scripts/docs-stream-*')

    def test_order_constraints(self):
        streams = {number: _stream(number, 'sh') for number in _STREAMS}
        where = {s: number for number, scripts in streams.items() for s in scripts}
        # test-docs-clients waits until the cluster is idle, test-docs-modes deletes all
        # objects of a benchmark: both must come after everything else of their stream
        self.assertEqual(streams[where['test-docs-clients']][-2:], ['test-docs-clients', 'test-docs-modes'])
        # both install and delete the helm release bexhoma (YugabyteDB)
        self.assertEqual(where['test-docs-reset'], where['test-docs-yugabytedb'])

    def test_no_run_waits_for_other_streams(self):
        # -ms counts the DBMS of the whole cluster: with -ms 1 a run only starts when no other
        # stream has a DBMS. One DBMS at a time within a run is -mse 1.
        for path in sorted(glob.glob(os.path.join(_SCRIPTS, 'test-docs-*.sh'))
                           + glob.glob(os.path.join(_SCRIPTS, 'test-docs-*.ps1'))):
            name = os.path.basename(path)
            if os.path.splitext(name)[0] == 'test-docs-clients':
                continue  # must be alone in the cluster
            with self.subTest(script=name), open(path, encoding='utf-8') as f:
                self.assertEqual(re.findall(r'^\s+-ms 1\s.*$', f.read(), re.MULTILINE), [],
                                 'use -ms $BEXHOMA_MS and -mse 1')


if __name__ == '__main__':
    unittest.main()
