"""
The TPC-DS query file against the query templates of TPC-DS 4.0.0.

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


class TestTpcdsQueryParameters(unittest.TestCase):
    """Conditions and value ranges that were different from the official templates once."""

    @classmethod
    def setUpClass(cls):
        with open(os.path.join(_REPO, 'experiments', 'tpcds', 'queries-tpcds.config'), encoding='utf-8') as f:
            queries = ast.literal_eval(f.read())['queries']
        cls.queries = {int(re.search(r'Q(\d+)', q['title']).group(1)): q for q in queries}

    def _range(self, number, name):
        return self.queries[number]['parameter'][name]['range']

    def test_every_placeholder_has_a_value_in_all_variants(self):
        self.assertEqual(sorted(self.queries), list(range(1, 100)))
        for number, query in self.queries.items():
            names = set(parameter.generateParameters(copy.deepcopy(query['parameter']), 1)[0])
            for dbms, text in _texts(query).items():
                with self.subTest(query=number, dbms=dbms):
                    self.assertEqual(set(re.findall(r'\{(\w+)\}', text)) - names, set())

    def test_q5_covers_14_days(self):
        for dbms, text in _texts(self.queries[5]).items():
            with self.subTest(dbms=dbms):
                self.assertEqual(len(re.findall(r"interval '14' day|\+\s*14 days", text)), 3)

    def test_q13_has_a_fixed_year(self):
        self.assertNotIn('YEAR', self.queries[13]['parameter'])
        for text in _texts(self.queries[13]).values():
            self.assertIn('d_year = 2001', text)

    def test_q49_covers_one_month_in_all_three_channels(self):
        self.assertEqual(self._range(49, 'MONTH'), [11, 12])
        for dbms, text in _texts(self.queries[49]).items():
            with self.subTest(dbms=dbms):
                self.assertEqual(text.count('d_moy = {MONTH}'), 3)

    def test_q24_has_another_color_in_each_statement(self):
        for text in _texts(self.queries[24]).values():
            self.assertEqual(re.findall(r'\{COLOR\d\}', text), ['{COLOR1}', '{COLOR2}'])

    def test_q34_and_q73_divide_with_decimals(self):
        """PostgreSQL and MonetDB divide integers without decimals, the answer sets of the kit need them."""
        for number in (34, 73):
            for dbms, text in _texts(self.queries[number]).items():
                with self.subTest(query=number, dbms=dbms):
                    self.assertIn('(household_demographics.hd_dep_count + 0.0e0)/', text)

    def test_q12_and_q20_vary_the_start_date(self):
        for number in (12, 20):
            for dbms, text in _texts(self.queries[number]).items():
                with self.subTest(query=number, dbms=dbms):
                    self.assertEqual(text.count("'{YEAR}-{MONTH}-{DAY}'"), 2)

    def test_ranges_of_the_templates(self):
        for number, name, expected in ((10, 'YEAR', [1999, 2002]), (21, 'MONTH', [2, 6]), (30, 'YEAR', [1999, 2002]),
                                       (34, 'YEAR', [1998, 2000]), (46, 'YEAR', [1998, 2000]),
                                       (47, 'YEAR', [1999, 2001]), (62, 'DMS', [1176, 1224]), (98, 'MONTH', [1, 6])):
            with self.subTest(query=number, parameter=name):
                self.assertEqual(self._range(number, name), expected)
        self.assertEqual(self.queries[10]['parameter']['COUNTY']['size'], 5)
        for number in (13, 16, 18, 30, 48, 69, 81, 85, 94, 95):
            with self.subTest(query=number, parameter='STATE'):
                self.assertEqual(len(set(self._range(number, 'STATE'))), 51)
        for number in (24, 41, 56, 64):
            with self.subTest(query=number, parameter='COLOR'):
                self.assertEqual(len(set(self._range(number, 'COLOR'))), 92)

    def test_places_of_stores_and_call_centers_exist_in_the_data(self):
        """The generator uses the first places of its lists, at SF 1 only these."""
        places = {'STATE': {'TN'}, 'COUNTY': {'Williamson County'}, 'GMT': {'-5.00'}, 'CITY': {'Midway', 'Fairview'}}
        for name, numbers in (('STATE', (1, 27, 36)), ('COUNTY', (16, 34, 73)), ('GMT', (33, 43)), ('CITY', (46, 68))):
            for number in numbers:
                with self.subTest(query=number, parameter=name):
                    self.assertEqual(set(self._range(number, name)), places[name])


if __name__ == '__main__':
    unittest.main()
