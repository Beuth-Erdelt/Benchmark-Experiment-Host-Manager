"""Tests for the scale factor and the database URL in the Benchbase configs.

Authors: Patrick K. Erdelt
Copyright (C) 2026 Patrick K. Erdelt
SPDX-License-Identifier: AGPL-3.0-or-later
See LICENSE for details.
"""
from __future__ import annotations

from pathlib import Path
import re
import subprocess
import unittest

from tests.bash import BASH

__all__ = []

IMAGE = Path(__file__).resolve().parents[1] / 'images' / 'benchbase'
SCRIPTS = ('generator.sh', 'benchmarker.sh')
# profiles bexhoma uses; the others are the samples of Benchbase
PROFILES = ('postgres', 'mysql', 'mariadb', 'cockroachdb', 'db2', 'oracle', 'sqlserver')
# tpch and tpcds are no choices of -xbt
NOT_USED = ('sample_tpch_config.xml', 'sample_tpcds_config.xml')


class ConfigTest(unittest.TestCase):
    def test_no_fixed_scale_factor(self):
        """A fixed value would ignore -sf without a message."""
        checked = 0
        for profile in PROFILES:
            for path in sorted((IMAGE / 'config' / profile).glob('sample_*_config.xml')):
                if path.name in NOT_USED:
                    continue
                with self.subTest(config=f'{profile}/{path.name}'):
                    values = re.findall(r'<scalefactor>(.*?)</scalefactor>', path.read_text(encoding='utf-8'))
                    self.assertEqual(values, ['BEXHOMA_SF'])
                    checked += 1
        self.assertGreater(checked, 40)

    def test_url_ends_with_the_database(self):
        for profile in ('postgres', 'mysql', 'mariadb', 'cockroachdb'):
            for path in sorted((IMAGE / 'config' / profile).glob('sample_*_config.xml')):
                if path.name in NOT_USED:
                    continue
                with self.subTest(config=f'{profile}/{path.name}'):
                    self.assertRegex(path.read_text(encoding='utf-8'),
                                     r'<url>jdbc:\w+://BEXHOMA_HOST:BEXHOMA_PORT/BEXHOMA_DATABASE\?')


@unittest.skipUnless(BASH, 'needs bash')
class ScriptTest(unittest.TestCase):
    def _scale_factor(self, script, bench, sf):
        """Runs the lines of the script that set the scale factor and put it into the config."""
        text = (IMAGE / script).read_text(encoding='utf-8')
        block = re.search(r'^BENCHBASE_SCALEFACTOR=.*?^fi$', text, re.M | re.S).group(0)
        sed = re.search(r'^sed -i ("s/BEXHOMA_SF/.*?") \$FILENAME$', text, re.M).group(1)
        code = f'SF={sf}\nBENCHBASE_BENCH={bench}\n{block}\necho BEXHOMA_SF | sed {sed}\n'
        return subprocess.run([BASH, '-c', code], capture_output=True, text=True, check=True).stdout.strip()

    def test_ycsb_counts_in_millions(self):
        for script in SCRIPTS:
            with self.subTest(script=script):
                self.assertEqual(self._scale_factor(script, 'ycsb', 1), '1000')
                self.assertEqual(self._scale_factor(script, 'ycsb', 16), '16000')

    def test_other_benchmarks_unchanged(self):
        for script in SCRIPTS:
            for bench in ('tpcc', 'twitter', 'tpcc,chbenchmark'):
                with self.subTest(script=script, bench=bench):
                    self.assertEqual(self._scale_factor(script, bench, 16), '16')


if __name__ == '__main__':
    unittest.main()
