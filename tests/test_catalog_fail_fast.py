"""
Tests of the catalog field ``fail_fast`` (#1091): an experiment.yml asks for ``-ff``.

Both translators (TPC-H and YCSB) emit ``-ff`` only when the field is true;
the default stays off, since SUT restarts and failures can be what a study
looks at. The emitted argv parses back through the entry scripts.

Authors: Patrick K. Erdelt
Copyright (C) 2026 Patrick K. Erdelt
SPDX-License-Identifier: AGPL-3.0-or-later
See LICENSE for details.
"""
import copy
import unittest

from bexhoma import spec as catalog_spec
from bexhoma.benchmarks.tpch import cli as tpch
from bexhoma.benchmarks.ycsb import cli as ycsb
from tests.test_tpch_catalog_max_sut import _BASE_SPEC as _TPCH_SPEC
from tests.test_ycsb_catalog import _BASE_SPEC as _YCSB_SPEC

__all__ = []

_CATALOGS = ('contracts/contract_catalog.yml', 'contracts/contract_catalog_draft.yml')


class FailFastFieldTest(unittest.TestCase):
    """``fail_fast: true`` becomes ``-ff``; absent or false emits nothing."""

    def _argv(self, catalog_file, base, **overrides):
        spec = copy.deepcopy(base)
        spec.update(overrides)
        return catalog_spec.build_argv(catalog_spec.load_catalog(catalog_file), spec)

    def test_default_is_off(self):
        for catalog_file in _CATALOGS:
            for base in (_TPCH_SPEC, _YCSB_SPEC):
                with self.subTest(catalog=catalog_file, workload=base['workload']['name']):
                    self.assertNotIn('-ff', self._argv(catalog_file, base))
                    self.assertNotIn('-ff', self._argv(catalog_file, base, fail_fast=False))

    def test_true_emits_ff(self):
        for catalog_file in _CATALOGS:
            for base in (_TPCH_SPEC, _YCSB_SPEC):
                with self.subTest(catalog=catalog_file, workload=base['workload']['name']):
                    self.assertEqual(self._argv(catalog_file, base, fail_fast=True).count('-ff'), 1)

    def test_emitted_argv_parses_back(self):
        for base, parser in ((_TPCH_SPEC, tpch.build_parser), (_YCSB_SPEC, ycsb.build_parser)):
            with self.subTest(workload=base['workload']['name']):
                argv = self._argv(_CATALOGS[0], base, fail_fast=True)
                self.assertTrue(parser().parse_args(argv).fail_fast)

    def test_non_bool_rejected(self):
        with self.assertRaises(catalog_spec.SpecError):
            self._argv(_CATALOGS[0], _TPCH_SPEC, fail_fast='yes')


if __name__ == '__main__':
    unittest.main()
