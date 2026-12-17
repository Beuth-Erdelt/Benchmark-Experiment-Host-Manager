"""
Tests of the catalog field ``fail_fast`` (#1091): an experiment.yml turns ``-ff`` off.

Fail fast is the default of the entry scripts and of the catalog, so both
translators (TPC-H and YCSB) emit ``-nff`` only when the field is false, for a
study about SUT restarts or failures. The emitted argv parses back through the
entry scripts.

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
    """``fail_fast: false`` becomes ``-nff``; absent or true emits nothing."""

    def _argv(self, catalog_file, base, **overrides):
        spec = copy.deepcopy(base)
        spec.update(overrides)
        return catalog_spec.build_argv(catalog_spec.load_catalog(catalog_file), spec)

    def test_catalog_default_is_on(self):
        for catalog_file in _CATALOGS:
            with self.subTest(catalog=catalog_file):
                field = catalog_spec.load_catalog(catalog_file)['experiment_schema']['fields']['fail_fast']
                self.assertIs(field['default'], True)

    def test_default_is_on(self):
        for catalog_file in _CATALOGS:
            for base in (_TPCH_SPEC, _YCSB_SPEC):
                with self.subTest(catalog=catalog_file, workload=base['workload']['name']):
                    for argv in (self._argv(catalog_file, base), self._argv(catalog_file, base, fail_fast=True)):
                        self.assertNotIn('-nff', argv)
                        self.assertNotIn('-ff', argv)

    def test_false_emits_nff(self):
        for catalog_file in _CATALOGS:
            for base in (_TPCH_SPEC, _YCSB_SPEC):
                with self.subTest(catalog=catalog_file, workload=base['workload']['name']):
                    self.assertEqual(self._argv(catalog_file, base, fail_fast=False).count('-nff'), 1)

    def test_emitted_argv_parses_back(self):
        for base, parser in ((_TPCH_SPEC, tpch.build_parser), (_YCSB_SPEC, ycsb.build_parser)):
            with self.subTest(workload=base['workload']['name']):
                self.assertTrue(parser().parse_args(self._argv(_CATALOGS[0], base)).fail_fast)
                self.assertTrue(parser().parse_args(self._argv(_CATALOGS[0], base, fail_fast=True)).fail_fast)
                self.assertFalse(parser().parse_args(self._argv(_CATALOGS[0], base, fail_fast=False)).fail_fast)

    def test_non_bool_rejected(self):
        with self.assertRaises(catalog_spec.SpecError):
            self._argv(_CATALOGS[0], _TPCH_SPEC, fail_fast='yes')


if __name__ == '__main__':
    unittest.main()
