"""
Tests for Apache Doris (issue #823).

The template runs the all-in-one image (one frontend and one backend) without
the image's settings for small test machines; the loaders send Stream Load per
file. The sort key of a table is its key columns, which must be its first
columns, so some tables list their columns in another order than the files.

Authors: Patrick K. Erdelt
Copyright (C) 2026 Patrick K. Erdelt
SPDX-License-Identifier: AGPL-3.0-or-later
See LICENSE for details.
"""
import ast
import os
import re
import unittest

import yaml

from bexhoma import ddl_parameters

_REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_SCHEMAS = (('tpch', 'initschema-tpch.sql'), ('tpcds', 'initschema-tpcds.sql'),
            ('ssb', 'initschema-ssb.sql'), ('ssb', 'initschema-ssb-flat.sql'))


def _read(*path):
    with open(os.path.join(_REPO, *path), encoding='utf-8') as f:
        return f.read()


def _config():
    return ast.literal_eval(_read('k8s-cluster.config'))


def _script(benchmark, name):
    return _read('experiments', benchmark, 'Doris', name)


def _loader(folder):
    return _read('images', folder, 'loader_doris', 'loader.sh')


def _tables(sql):
    """Column names per table, in order (no key clauses)."""
    sql = re.sub(r'--.*', '', sql)
    return {name: [line.split()[0] for line in body.splitlines()
                   if line.strip() and not line.strip().upper().startswith('PRIMARY KEY')]
            for name, body in re.findall(r'CREATE TABLE (?:\w+\.)?(\w+)\s*\((.*?)\n\)', sql, re.S)}


def _tables_of(benchmark, dbms, script):
    return _tables(_read('experiments', benchmark, dbms, script))


def _queries(benchmark):
    return ast.literal_eval(_read('experiments', benchmark, f'queries-{benchmark}.config'))['queries']


class DorisTemplateTest(unittest.TestCase):
    def setUp(self):
        self.docker = _config()['dockers']['Doris']
        self.documents = list(yaml.safe_load_all(_read('k8s', 'deploymenttemplate-Doris.yml')))
        deployment = [d for d in self.documents if d['kind'] == 'Deployment'][0]
        self.dbms = [c for c in deployment['spec']['template']['spec']['containers'] if c['name'] == 'dbms'][0]
        self.script = self.dbms['command'][2]

    def test_image_of_the_configured_version(self):
        self.assertEqual(self.dbms['image'], 'apache/doris:all-in-one-' + self.docker['template']['version'])

    def test_tablets_and_catalog_share_the_volume(self):
        # the first mount is where bexhoma measures the size of the data
        self.assertEqual([(m['mountPath'], m['name'], m['subPath']) for m in self.dbms['volumeMounts'] if 'subPath' in m],
                         [('/opt/apache-doris/be/storage', 'benchmark-storage-volume', 'be-storage'),
                          ('/opt/apache-doris/fe/doris-meta', 'benchmark-storage-volume', 'fe-meta')])
        self.assertEqual(self.docker['datadir'], '/opt/apache-doris/be/storage/')

    def test_no_settings_for_small_machines(self):
        """The image limits memory, compaction and heaps for CI machines; the start command takes this back."""
        for key in ('mem_limit', 'base_compaction_num_threads_per_disk', 'cumulative_compaction_num_threads_per_disk'):
            self.assertRegex(self.script, r"sed -i -E '/\^\([\w|]*\b" + key + r"\b[\w|]*\) \*=/d' /opt/apache-doris/be/conf/be.conf")
        env = {e['name']: e['value'] for e in self.dbms['env']}
        self.assertEqual(env, {'DORIS_BE_mem_limit': '80%', 'FE_HEAP': '8192m', 'BE_HEAP': '2048m'})

    def test_env_reaches_the_config_files(self):
        self.assertIn('''DORIS_FE_*) FE_CONFIG_EXTRA+="${var#DORIS_FE_} = ${!var}"$'\\n' ;;''', self.script)
        self.assertIn('''DORIS_BE_*) BE_CONFIG_EXTRA+="${var#DORIS_BE_} = ${!var}"$'\\n' ;;''', self.script)
        self.assertIn('export FE_CONFIG_EXTRA BE_CONFIG_EXTRA', self.script)
        # the image's entrypoint starts FE, BE and the registration of the BE
        self.assertTrue(self.script.rstrip().endswith('exec /usr/bin/tini -- /opt/doris-ci/entrypoint.sh'))

    def test_no_privileges(self):
        """The cluster policy refuses privileged containers; vm.max_map_count is a setting of the node."""
        text = re.sub(r'#.*', '', _read('k8s', 'deploymenttemplate-Doris.yml'))
        self.assertNotIn('privileged', text)
        self.assertNotIn('sysctl', text)

    def test_service_ports(self):
        service = [d for d in self.documents if d['kind'] == 'Service'][0]
        ports = {p['name']: (p['port'], p['targetPort']) for p in service['spec']['ports']}
        # port-sut-* are kept without monitoring: the loaders need them
        self.assertEqual(ports, {'port-dbms': (9091, 9030), 'port-sut-be-http': (8040, 8040),
                                 'port-sut-fe-http': (8030, 8030)})
        self.assertEqual(set(self.docker['benchmarks']), {'tpch', 'tpcds', 'ssb'})
        for benchmark in self.docker['benchmarks'].values():
            self.assertEqual(benchmark['loading_parameters'], {'DORIS_HTTP_PORT': '8040'})


class DorisScriptsTest(unittest.TestCase):
    def test_scripts_of_every_list_exist(self):
        volumes = _config()['volumes']
        for benchmark, schemas in (('tpch', ['Schema']), ('tpcds', ['Schema']), ('ssb', ['Schema', 'Schema_flat'])):
            scripts = volumes[benchmark]['initscripts']
            wanted = {s for name in ['Checks', 'Index_and_Constraints_and_Statistics'] + schemas for s in scripts[name]}
            for script in (wanted | {'reset-flush.sh'}) - {'durability.sql', 'restoredurability.sql'}:
                with self.subTest(benchmark=benchmark, script=script):
                    self.assertTrue(os.path.isfile(os.path.join(_REPO, 'experiments', benchmark, 'Doris', script)))

    def test_every_value_of_the_ddl_parameters_is_filled(self):
        """Every value of every key (the others at their default) gives complete statements in Doris' clause order."""
        clauses = re.compile(r'\n\)( ?\n?(DUPLICATE|UNIQUE) KEY\([\w, ]+\))?'
                             r"(\nAUTO PARTITION BY RANGE \(date_trunc\(\w+, '(year|month)'\)\) \(\))?"
                             r'\nDISTRIBUTED BY (HASH\(\w+\)|RANDOM) BUCKETS (\d+|AUTO)'
                             r'\nPROPERTIES \("\w+" = "[^"]*"(, "\w+" = "[^"]*")*\)$')
        for benchmark, script in _SCHEMAS:
            declarations = ddl_parameters.load_declarations(os.path.join(_REPO, 'experiments', benchmark), 'Doris')
            text = re.sub(r'--.*', '', _script(benchmark, script))
            self.assertNotRegex(text, r'(?i)\b(USE|CREATE DATABASE|ORDER BY|PRIMARY KEY)\b')
            keys = [k for k in declarations if '{' + k + '}' in text]
            self.assertTrue(keys)
            for given in [{key: value} for key in keys for value in declarations[key]['values']]:
                try:
                    ddl_parameters.check_requirements(declarations, given, script)
                except ValueError:
                    continue
                filled = ddl_parameters.fill(text, ddl_parameters.fill_values(
                    declarations, ddl_parameters.resolve(declarations, given)))
                for statement in [s.strip() for s in filled.split(';') if s.strip()]:
                    with self.subTest(script=script, given=given, statement=statement[:40]):
                        self.assertRegex(statement, clauses)

    def test_key_columns_are_the_first_columns(self):
        """Doris refuses a table whose key columns are not its first columns, in this order."""
        for benchmark, script in _SCHEMAS:
            text = _script(benchmark, script)
            tables = _tables(text)
            keys = dict(re.findall(r'CREATE TABLE (\w+) \([^;]*?\n\)[ \n](?:DUPLICATE|\{table_type\}) KEY\(([\w, ]+)\)', text))
            self.assertEqual(set(tables) - set(keys), {'dbgen_version'} if benchmark == 'tpcds' else set())
            for table, key in keys.items():
                with self.subTest(table=table):
                    columns = key.split(', ')
                    self.assertEqual(tables[table][:len(columns)], columns)

    def test_partitions_only_on_duplicate_key_tables(self):
        """A Unique Key table would need the partition column in its key."""
        declarations = ddl_parameters.load_declarations(os.path.join(_REPO, 'experiments', 'tpch'), 'Doris')
        for key in ('partition_orders', 'partition_lineitem'):
            with self.assertRaises(ValueError):
                ddl_parameters.check_requirements(declarations, {key: 'year', 'table_type': 'unique'}, 'tpch')

    def test_reordered_tables_name_their_file_order(self):
        tpch = _tables_of('tpch', 'MySQL', 'initschema-tpch.sql')
        doris = _tables(_script('tpch', 'initschema-tpch.sql'))
        self.assertEqual(set(doris), set(tpch))
        for folder in ('tpch', 'tpch_refresh'):
            order = re.search(r'COLUMNS_lineitem="([^"]+)"', _loader(folder)).group(1).split(',')
            self.assertEqual(order, tpch['lineitem'])
        self.assertEqual(sorted(doris.pop('lineitem')), sorted(tpch.pop('lineitem')))
        self.assertEqual(doris, tpch)

        loader = _loader('ssb')
        self.assertIn('HEADER_COLUMNS=(-H "columns:${!columns_var}")', loader)
        fact = re.search(r'COLUMNS_lineorder="([^"]+)"', loader).group(1)
        flat = re.search(r'COLUMNS_lineorder_flat="([^"]+)"', loader).group(1).replace('$COLUMNS_lineorder', fact)
        for script, table, order in (('initschema-ssb.sql', 'lineorder', fact),
                                     ('initschema-ssb-flat.sql', 'lineorder_flat', flat)):
            files = _tables_of('ssb', 'PostgreSQL', script)
            doris = _tables(_script('ssb', script))
            self.assertEqual(order.split(','), files[table])
            self.assertEqual(sorted(doris.pop(table)), sorted(files.pop(table)))
            self.assertEqual(doris, files)

    def test_tpcds_tables_are_in_file_order(self):
        """The TPC-DS loader takes the columns from the frontend, in the order of the table."""
        self.assertEqual(_tables(_script('tpcds', 'initschema-tpcds.sql')),
                         _tables_of('tpcds', 'MySQL', 'initschema-tpcds.sql'))

    def test_loaders_check_the_answer(self):
        for benchmark in ('tpch', 'tpcds', 'ssb'):
            loader = _loader(benchmark)
            with self.subTest(benchmark=benchmark):
                self.assertIn('--location-trusted', loader)
                self.assertIn('jq -r \'.NumberLoadedRows // empty\'', loader)
                self.assertIn('[ "$LOADED" = "$lines" ]', loader)
                self.assertIn(':$LOADED:failed"', loader)
                self.assertIn('exit 1', loader)

    def test_deletes_stay_below_the_limit_of_an_in_list(self):
        """max_allowed_in_element_num_of_delete is 1024 in Doris (10000 in StarRocks)."""
        self.assertIn('\nKEYS_PER_DELETE=1024\n', _loader('tpch_refresh'))


class DorisQueriesTest(unittest.TestCase):
    def test_no_other_variant_key_is_a_prefix_of_doris(self):
        """DBMS-Benchmarker picks every variant whose key starts the connection name."""
        for benchmark in ('tpch', 'tpcds', 'ssb'):
            keys = {k for q in _queries(benchmark) for k in q.get('DBMS', {})}
            self.assertLessEqual({k for k in keys if 'doris-1'.startswith(k.lower())}, {'Doris'})

    def test_variants_avoid_what_doris_refuses(self):
        """No DOUBLE PRECISION (TPC-H), no grouping() in ORDER BY (TPC-DS)."""
        for benchmark, numbers in (('tpch', {8, 10}), ('tpcds', {36, 70, 86}), ('ssb', set())):
            queries = _queries(benchmark)
            variants = {n: q['DBMS']['Doris'].lower() for n, q in enumerate(queries, start=1) if 'Doris' in q.get('DBMS', {})}
            self.assertEqual(set(variants), numbers)
            for number, text in variants.items():
                with self.subTest(benchmark=benchmark, query=number):
                    self.assertNotIn('double precision', text)
                    self.assertNotIn('grouping(', text[text.rindex('order by'):])

    def test_metrics_count_every_query_once(self):
        """The frontend reports its query metrics in total and again per user."""
        with open(os.path.join(_REPO, 'k8s-cluster.config'), encoding='utf-8') as f:
            queries = re.findall(r"'query': '([^\n]*doris_fe_query[^\n]*)',", f.read())
        self.assertEqual(len(queries), 3)
        for query in queries:
            self.assertIn('user=""', query)


class DorisSchemaApiTest(unittest.TestCase):
    def test_tpcds_loader_reads_the_columns_below_data(self):
        """Doris wraps the answer of the schema API in "data" (StarRocks does not)."""
        self.assertIn("'.data | select(.status == 200) | .properties as $p", _loader('tpcds'))
        self.assertIn('"=nullif(tmp_" + .name + "," + $empty + ")"', _loader('tpcds'))


if __name__ == '__main__':
    unittest.main()
