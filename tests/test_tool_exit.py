"""
A benchmark tool that fails is reported, although its pod ends with exit code 0 (#1169).

Authors: Patrick K. Erdelt
Copyright (C) 2026 Patrick K. Erdelt
SPDX-License-Identifier: AGPL-3.0-or-later
See LICENSE for details.
"""
from __future__ import annotations

import re
import subprocess
import tempfile
import unittest
from pathlib import Path

from bexhoma.loading_checks import check_benchmarker_pods, parse_tool_exits
from tests.bash import BASH

__all__ = []

IMAGES = Path(__file__).resolve().parent.parent / 'images'
SCRIPTS = ['benchbase/benchmarker.sh', 'benchmarker_dbmsbenchmarker/benchmarker.sh',
           'hammerdb/benchmarker/benchmarker.sh', 'hardware/benchmarker/benchmarker.sh',
           'ycsb/benchmarker/benchmarker.sh']


class ParseTest(unittest.TestCase):
    """The marker line and the test it feeds."""

    def test_marker(self) -> None:
        self.assertEqual(parse_tool_exits('x\nBEXHOMA_TOOL_EXIT:ycsb:0\nBEXHOMA_TOOL_EXIT:fio:255\r\n'),
                         [('ycsb', 0), ('fio', 255)])
        self.assertEqual(parse_tool_exits(None), [])
        # the script itself, e.g. shown with set -x, is no marker
        self.assertEqual(parse_tool_exits('echo "BEXHOMA_TOOL_EXIT:ycsb:$TOOL_EXIT"'), [])

    def test_failed_tool_fails_the_pod(self) -> None:
        with tempfile.TemporaryDirectory() as folder:
            pod = 'bexhoma-benchmarker-postgresql-1-123-1-1-1-abcde'
            for suffix, code in (('', 0), ('x', 3)):
                Path(folder, f'{pod}{suffix}.ycsb.log').write_text(f'BEXHOMA_TOOL_EXIT:ycsb:{code}\n', encoding='utf-8')
            checks = check_benchmarker_pods(folder, 'bexhoma', '123', ['PostgreSQL-1'])
        self.assertEqual(checks['PostgreSQL-1'].failures, [f'pod {pod}x: ycsb ended with exit code 3'])


class ScriptTest(unittest.TestCase):
    """Every benchmarker script keeps the exit code of its tool and prints it at the end."""

    def test_marker_is_printed(self) -> None:
        for name in SCRIPTS:
            text = (IMAGES / name).read_text(encoding='utf-8').replace('\r\n', '\n')
            with self.subTest(name):
                self.assertRegex(text, r'(?m)^ *TOOL_EXIT=\$(\?|\{PIPESTATUS\[0\]\})$')
                self.assertRegex(text, r'\necho "BEXHOMA_TOOL_EXIT:[\w$]+:\$TOOL_EXIT"\nexit 0\n?$')

    @unittest.skipIf(BASH is None, 'needs a working bash')
    def test_exit_code_of_the_tool_is_kept(self) -> None:
        """Runs the "Execute workload" part of the scripts with a tool that returns 7."""
        for name, output in self._run_parts(7, 'out').items():
            with self.subTest(name):
                self.assertIn('exit:7', output)

    @unittest.skipIf(BASH is None, 'needs a working bash')
    def test_tools_that_fail_with_exit_code_0(self) -> None:
        """YCSB and HammerDB end with 0 without a DBMS; the lines are those of the real tools."""
        for name, line, code in (
                ('ycsb/benchmarker/benchmarker.sh', 'site.ycsb.DBException: The connection attempt failed.', 1),
                ('ycsb/benchmarker/benchmarker.sh', '[READ], Return=ERROR, 3', 0),
                ('hammerdb/benchmarker/benchmarker.sh', 'Vuser 2:FINISHED FAILED', 1),
                ('hammerdb/benchmarker/benchmarker.sh', 'Vuser 2:FINISHED SUCCESS', 0)):
            with self.subTest(line):
                self.assertIn(f'exit:{code}', self._run_parts(0, line)[name])

    def _run_parts(self, code: int, line: str) -> dict[str, str]:
        """Run the part of every script that starts its tool; the tool prints a line and returns a code."""
        tool = f"() {{ echo '{line}'; return {code}; }}\n"
        stubs = (''.join(name + tool for name in ('bin/ycsb', 'sh', 'python', './hammerdbcli', 'run_fio.sh'))
                 + 'HARDWARE_TYPE=fio\nYCSB_STATUS=0\nDBMSBENCHMARKER_VERBOSE=0\n')
        parts = {
            'ycsb/benchmarker/benchmarker.sh': r'\{\n# to force "new".*?\n    TOOL_EXIT=1\nfi\n',
            'benchbase/benchmarker.sh': r'if echo "\$BENCHBASE_STATUS_INTERVAL".*?TOOL_EXIT=\$\?\n',
            'hammerdb/benchmarker/benchmarker.sh': r'\./hammerdbcli auto benchmark\.tcl.*?\n    TOOL_EXIT=1\nfi\n',
            'hardware/benchmarker/benchmarker.sh': r'if \[ "\$HARDWARE_TYPE" = "sysbench" \].*?TOOL_EXIT=\$\?\n',
            'benchmarker_dbmsbenchmarker/benchmarker.sh': r'if test \$DBMSBENCHMARKER_VERBOSE -gt 0.*?\nfi\n',
        }
        outputs = {}
        for name, pattern in parts.items():
            text = (IMAGES / name).read_text(encoding='utf-8').replace('\r\n', '\n')
            part = re.search(pattern, text, re.S)
            self.assertIsNotNone(part, name)
            script = stubs + part.group(0) + '\necho "exit:$TOOL_EXIT"\n'
            result = subprocess.run([BASH, '-c', script], capture_output=True, text=True, timeout=60, check=False)
            outputs[name] = result.stdout + result.stderr
        return outputs


class ImageUserTest(unittest.TestCase):
    """Loaders do not run as root (#1170)."""

    #: They install their client when the container starts, because its licence does not allow to ship it.
    ROOT = re.compile(r'loader_(db2|sqlserver)$')

    def test_loaders_set_a_user(self) -> None:
        folders = [path.parent for path in sorted(IMAGES.rglob('Dockerfile')) if 'loader' in path.parent.name]
        self.assertGreater(len(folders), 30)
        for folder in folders:
            users = re.findall(r'(?m)^USER\s+(\S+)', (folder / 'Dockerfile').read_text(encoding='utf-8'))
            with self.subTest(folder.relative_to(IMAGES).as_posix()):
                if self.ROOT.search(folder.name):
                    self.assertEqual(users, [])
                else:
                    self.assertEqual(users[-1:], ['1000:1000'])


if __name__ == '__main__':
    unittest.main()
