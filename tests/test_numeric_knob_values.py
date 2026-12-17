"""
Tests for numeric knob values in ``resolve_system``.

A ``type: int`` or ``type: float`` knob value is applied as written; only a
profile's ``derive:`` formulas are evaluated. These tests check that:

* numbers, and strings that read as the number, are accepted;
* formulas and templates (``"cpu_limit - 1"``, ``"{{cpu_limit}}"``) and
  booleans are rejected as a ``SpecError`` instead of reaching the DBMS;
* derived int knobs still resolve.

Authors: Patrick K. Erdelt
Copyright (C) 2026 Patrick K. Erdelt
SPDX-License-Identifier: AGPL-3.0-or-later
See LICENSE for details.
"""
import unittest

from bexhoma import spec as catalog_spec
from bexhoma.benchmarks.tpch.catalog import format_postgres_memory
from tests.test_ycsb_catalog import _CATALOG_FILE

_RESOURCES = {'memory_limit': '64Gi', 'cpu_limit': 16, 'storage_class': None}


class CheckNumericKnobTest(unittest.TestCase):
    """``check_numeric_knob`` accepts numbers only."""

    def test_int_values_accepted(self):
        for value in (8, 0, -1, '16', ' 16 ', '-1'):
            with self.subTest(value=value):
                catalog_spec.check_numeric_knob('max_parallel_workers', value, 'int')

    def test_int_values_rejected(self):
        for value in ('cpu_limit', 'cpu_limit - 1', '{{cpu_limit - 1}}', '8.5', 8.5, True, None, ''):
            with self.subTest(value=value), self.assertRaises(catalog_spec.SpecError):
                catalog_spec.check_numeric_knob('max_parallel_workers', value, 'int')

    def test_float_values_accepted(self):
        for value in (1.1, 4, '1.1', '4'):
            with self.subTest(value=value):
                catalog_spec.check_numeric_knob('random_page_cost', value, 'float')

    def test_float_values_rejected(self):
        for value in ('seq_page_cost / 4', True, None, [1.1]):
            with self.subTest(value=value), self.assertRaises(catalog_spec.SpecError):
                catalog_spec.check_numeric_knob('random_page_cost', value, 'float')


class ResolveSystemNumericKnobTest(unittest.TestCase):
    """``resolve_system`` checks overrides of int knobs, PgDuckDB's included."""

    def setUp(self):
        self.catalog = catalog_spec.load_catalog(_CATALOG_FILE)

    def _resolve(self, system_spec):
        return catalog_spec.resolve_system(
            self.catalog, system_spec, _RESOURCES, memory_formatter=format_postgres_memory)

    def test_formula_override_rejected(self):
        for system in ('PostgreSQL', 'PgDuckDB'):
            for value in ('cpu_limit - 1', '{{cpu_limit - 1}}'):
                spec = {'name': system, 'override': {'max_parallel_workers_per_gather': value}}
                with self.subTest(system=system, value=value), \
                        self.assertRaisesRegex(catalog_spec.SpecError, 'derive'):
                    self._resolve(spec)

    def test_number_override_kept(self):
        spec = {'name': 'PostgreSQL', 'override': {'max_parallel_workers_per_gather': 7}}
        self.assertEqual(self._resolve(spec).knobs['max_parallel_workers_per_gather'].value, 7)

    def test_derived_profile_resolves(self):
        resolved = self._resolve({'name': 'PgDuckDB', 'profile': 'analytical-ssd'})
        self.assertIn('max_parallel_workers', resolved.knobs)


if __name__ == '__main__':
    unittest.main()
