"""
The TPC-H query file against the specification and the query templates of the TPC-H kit 3.0.1.

Authors: Patrick K. Erdelt
Copyright (C) 2020 Patrick K. Erdelt
SPDX-License-Identifier: AGPL-3.0-or-later
See LICENSE for details.
"""
import ast
import copy
import os
import re
import unittest

from dbmsbenchmarker import parameter

_REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _texts(query):
    """All texts of a query: the main one and the variants of single DBMS."""
    variants = {'main': query['query'], **query.get('DBMS', {})}
    return {name: text if isinstance(text, str) else '\n;\n'.join(text) for name, text in variants.items()}


class TestTpchQueryParameters(unittest.TestCase):
    """Conditions and value ranges that were different from the specification once (#1243)."""

    @classmethod
    def setUpClass(cls):
        with open(os.path.join(_REPO, 'experiments', 'tpch', 'queries-tpch.config'), encoding='utf-8') as f:
            queries = ast.literal_eval(f.read())['queries']
        cls.queries = dict(enumerate(queries, start=1))

    def _drawn(self, number, name, runs=3000):
        values = parameter.generateParameters(copy.deepcopy(self.queries[number]['parameter']), runs)
        return {v[name] for v in values}

    def test_every_placeholder_has_a_value_in_all_variants(self):
        self.assertEqual(len(self.queries), 22)
        for number, query in self.queries.items():
            names = set(parameter.generateParameters(copy.deepcopy(query['parameter']), 1)[0]) | {'numRun'}
            for dbms, text in _texts(query).items():
                with self.subTest(query=number, dbms=dbms):
                    self.assertEqual(set(re.findall(r'\{(\w+)\}', text)) - names, set())

    def test_q6_compares_decimals_in_clickhouse(self):
        """0.06 + 0.01 is a float below 0.07 there."""
        text = self.queries[6]['DBMS']['Clickhouse']
        self.assertEqual(text.count('cast({DISCOUNT} as Decimal(15,2))'), 2)
        self.assertEqual(text.count('cast(0.01 as Decimal(15,2))'), 2)

    def test_q13_keeps_customers_without_orders(self):
        """A condition on orders in WHERE turns the outer join into an inner join."""
        for dbms, text in _texts(self.queries[13]).items():
            with self.subTest(dbms=dbms):
                self.assertRegex(text, r'c_custkey = o_custkey\s+and o_comment not like')

    def test_q15_returns_its_result(self):
        """A variant that ends with DROP VIEW has no result; the *_view variants belong to no DBMS."""
        self.assertTrue(self.queries[15]['timer']['datatransfer']['active'])
        for dbms, text in self.queries[15]['DBMS'].items():
            if not dbms.endswith('_view'):
                with self.subTest(dbms=dbms):
                    self.assertIsInstance(text, str)
                    self.assertTrue(text.startswith('with revenue'))

    def test_q16_excludes_types_by_two_syllables(self):
        for dbms, text in _texts(self.queries[16]).items():
            with self.subTest(dbms=dbms):
                self.assertIn("p_type not like '{TYPE1}{TYPE2}%'", text)

    def test_q17_is_divided_with_decimals_by_db2(self):
        self.assertIn('(sum(l_extendedprice)+0.0e0) / 7.0', self.queries[17]['DBMS']['DB2'])

    def test_ranges_of_the_specification(self):
        self.assertEqual(self.queries[1]['parameter']['DELTA']['range'], [60, 120])
        self.assertEqual(self._drawn(6, 'DISCOUNT'), {0.02, 0.03, 0.04, 0.05, 0.06, 0.07, 0.08, 0.09})
        days = self._drawn(3, 'DATE')
        self.assertEqual((min(days), max(days), len(days)), ('1995-03-01', '1995-03-31', 31))
        months = self._drawn(14, 'DATE')
        self.assertEqual((min(months), max(months), len(months)), ('1993-01-01', '1997-12-01', 60))
        self.assertEqual(self._drawn(17, 'CONTAINER2'), {'CASE', 'BOX', 'BAG', 'JAR', 'PKG', 'PACK', 'CAN', 'DRUM'})


if __name__ == '__main__':
    unittest.main()