"""
The hardware entry script refuses invalid sweep values with a parser error.

Safety net for splitting ``bexhoma.benchmarks.hardware.cli.main()`` (#1014):
argparse ``choices`` cannot check comma-separated lists, so ``main()`` checks
them itself. The experiments it builds from valid values are compared in
``tests/test_dbms_snapshots.py`` (variants ``hw-*``).

Authors: Patrick K. Erdelt
Copyright (C) 2026 Patrick K. Erdelt
SPDX-License-Identifier: AGPL-3.0-or-later
See LICENSE for details.
"""
import contextlib
import io
import unittest

from .test_dbms_snapshots import build_snapshot

#: Invalid argv -> part of the error message.
INVALID = {
    ('-xfrw', 'randread,sideways'): "-xfrw: invalid choice(s) ['sideways']",
    ('-xfe', 'posixaio'): "-xfe: invalid choice(s) ['posixaio']",
    ('-xfow', '2'): "-xfow: invalid choice(s) ['2']",
    ('-xht', 'sockperf', '-xspm', 'pp,xx'): "-xspm: invalid choice(s) ['xx']",
    ('-xht', 'sockperf', '-xspp', 'sctp'): "-xspp: invalid choice(s) ['sctp']",
    ('-xht', 'sockperf', '-xspr', 'max,-1'): "-xspr: invalid choice(s) ['-1']",
    ('-xht', 'netperf', '-xnpp', 'icmp'): "-xnpp: invalid choice(s) ['icmp']",
    ('-nbp', '3', '-nbt', '4'): '-nbt',
}


class HardwareCliErrorTest(unittest.TestCase):

    def test_invalid_values_are_parser_errors(self) -> None:
        for argv, message in INVALID.items():
            with self.subTest(argv=argv):
                stderr = io.StringIO()
                # the script exits before process(): build_snapshot() says so
                with contextlib.redirect_stderr(stderr), self.assertRaisesRegex(AssertionError, 'did not reach'):
                    build_snapshot('hardware.py', list(argv))
                self.assertIn('error: ' + message, stderr.getvalue())

    def test_threads_per_pod_are_not_checked_for_sockperf(self) -> None:
        """sockperf runs one client per pod and ignores -nbt."""
        snapshot = build_snapshot('hardware.py', ['-xht', 'sockperf', '-nbp', '3', '-nbt', '4'])
        self.assertTrue(snapshot['configurations'])


if __name__ == '__main__':
    unittest.main()
