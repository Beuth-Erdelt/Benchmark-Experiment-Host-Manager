"""
The start-up code of the scripts in images/ is the same everywhere (#1164, #1170), and it works.

Every image has its own build context, so the scripts cannot share a file. These
tests compare the copies instead, and run the wait for the other pods with a stub
of redis-cli.

Authors: Patrick K. Erdelt
Copyright (C) 2026 Patrick K. Erdelt
SPDX-License-Identifier: AGPL-3.0-or-later
See LICENSE for details.
"""
from __future__ import annotations

import os
import re
import subprocess
import tempfile
import unittest
from pathlib import Path

from tests.bash import BASH

__all__ = []

IMAGES = Path(__file__).resolve().parent.parent / 'images'
WAIT = re.compile(r'^bexhoma_wait_for_pods\(\) \{\n.*?^\}\n', re.S | re.M)
POD_CONFIG = re.compile(r'^BEXHOMA_POD_CONFIG_JSON=.*?^fi\n', re.S | re.M)

#: Answers from the files decr and get, one line per call; the last line is repeated.
REDIS_STUB = r'''
redis-cli() {
    local file="$3"
    echo "$3 $4" >> calls
    local line; line="$(head -n 1 "$file")"
    if test "$(wc -l < "$file")" -gt 1; then sed -i 1d "$file"; fi
    if [[ "$line" == ERROR* ]]; then echo "Could not connect to Redis at bexhoma-messagequeue:6379" >&2; return 1; fi
    echo "$line"
}
sleep() { SECONDS=$((SECONDS + 1)); }
'''


def _scripts() -> dict:
    """Text of every shell script in images/."""
    return {path.relative_to(IMAGES).as_posix(): path.read_text(encoding='utf-8', errors='replace')
            for path in sorted(IMAGES.rglob('*.sh'))}


class SameCodeTest(unittest.TestCase):
    """The copies of a block are equal."""

    def test_wait_for_pods(self) -> None:
        copies = {name: WAIT.findall(text) for name, text in _scripts().items() if 'bexhoma_wait_for_pods' in text}
        self.assertGreater(len(copies), 40)
        reference = copies['ycsb/benchmarker/benchmarker.sh']
        for name, found in copies.items():
            with self.subTest(name):
                self.assertEqual(found, reference)

    def test_counters_are_only_used_by_the_function(self) -> None:
        for name, text in _scripts().items():
            with self.subTest(name):
                self.assertNotRegex(WAIT.sub('', text), r'(?m)^[^#\n]*redis-cli.* decr ')

    def test_pod_configuration(self) -> None:
        # some scripts indent with tabs
        copies = {name: [block.expandtabs(4) for block in POD_CONFIG.findall(text)] for name, text in _scripts().items()
                  if 'BEXHOMA_POD_CONFIG_JSON=' in text}
        self.assertGreater(len(copies), 10)
        reference = copies['ycsb/benchmarker/benchmarker.sh']
        for name, found in copies.items():
            with self.subTest(name):
                self.assertEqual(found, reference)


class RefreshLoadersTest(unittest.TestCase):
    """Every refresh loader reports each statement, for the test 'Loader pods without errors'."""

    def test_ingest_lines(self) -> None:
        loaders = {name: text for name, text in _scripts().items() if re.match(r'tpch_refresh/loader_\w+/loader.sh', name)}
        self.assertGreater(len(loaders), 10)
        for name, text in loaders.items():
            with self.subTest(name):
                self.assertRegex(text, r'BEXHOMA_INGEST:.*(:ok|\$RF2_RESULT)"')
                self.assertRegex(text, r'BEXHOMA_INGEST:.*:failed"')


@unittest.skipIf(BASH is None, 'needs a working bash')
class SyntaxTest(unittest.TestCase):
    """bash can read every script."""

    def test_scripts_parse(self) -> None:
        names = [name for name, text in _scripts().items() if text.startswith('#!/bin/bash')]
        self.assertGreater(len(names), 40)
        # one bash for all: starting one per script takes long on Windows
        result = subprocess.run([BASH, '-c', 'for f in "$@"; do bash -n "$f" || echo "failed $f"; done', 'parse', *names],
                                cwd=IMAGES, capture_output=True, text=True, timeout=100)
        self.assertEqual((result.stdout, result.stderr), ('', ''))


@unittest.skipIf(BASH is None, 'needs a working bash')
class WaitForPodsTest(unittest.TestCase):
    """bexhoma_wait_for_pods with a stub of redis-cli."""

    def run_wait(self, decr: str, get: str, limit: int = 600) -> tuple:
        """Exit code, output and calls of one wait; the answers are separated by commas."""
        function = WAIT.search(_scripts()['ycsb/benchmarker/benchmarker.sh']).group(0)
        with tempfile.TemporaryDirectory() as folder:
            for name, answers in (('decr', decr), ('get', get)):
                Path(folder, name).write_text(answers.replace(',', '\n') + '\n', encoding='utf-8', newline='\n')
            Path(folder, 'run.sh').write_text(
                REDIS_STUB + function + '\nbexhoma_wait_for_pods "key" "job"\necho started\n',
                encoding='utf-8', newline='\n')
            result = subprocess.run([BASH, 'run.sh'], cwd=folder, capture_output=True, text=True, timeout=60,
                                    env={**os.environ, 'BEXHOMA_COUNTER_TIMEOUT': str(limit)})
            return result.returncode, result.stdout, Path(folder, 'calls').read_text(encoding='utf-8').split('\n')[:-1]

    def test_waits_until_all_pods_are_there(self) -> None:
        code, output, calls = self.run_wait('1', '1,1,0')
        self.assertEqual(code, 0)
        self.assertIn('OK, all pods in job are ready.\nstarted', output)
        self.assertEqual(calls, ['decr key'] + ['get key'] * 3)

    def test_slow_pods_have_no_limit(self) -> None:
        code, _, calls = self.run_wait('1', ','.join(['1'] * 12 + ['-1']), limit=5)
        self.assertEqual(code, 0)
        self.assertEqual(len(calls), 14)

    def test_decrement_is_repeated_without_a_connection(self) -> None:
        code, _, calls = self.run_wait('ERROR,ERROR,0', '0')
        self.assertEqual(code, 0)
        self.assertEqual(calls, ['decr key'] * 3 + ['get key'])

    def test_missing_counter_ends_the_pod(self) -> None:
        code, output, _ = self.run_wait('-1', ',', limit=5)
        self.assertEqual(code, 1)
        self.assertIn('FATAL: counter key not readable for 5 seconds', output)
        self.assertNotIn('started', output)

    def test_unreachable_redis_ends_the_pod(self) -> None:
        code, output, calls = self.run_wait('ERROR', '0', limit=5)
        self.assertEqual(code, 1)
        self.assertIn('FATAL: counter key not reachable for 5 seconds', output)
        self.assertNotIn('get key', calls)


if __name__ == '__main__':
    unittest.main()
