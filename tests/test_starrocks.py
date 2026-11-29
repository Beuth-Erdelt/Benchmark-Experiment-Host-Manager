"""
Tests for StarRocks (issue #822).

The template runs the all-in-one image (one frontend and one backend); the
loaders send Stream Load per file. The tables need a key model, a sort key and
a distribution at creation; the queries are the PostgreSQL variants plus a few
StarRocks variants.

Authors: Patrick K. Erdelt
Copyright (C) 2026 Patrick K. Erdelt
SPDX-License-Identifier: AGPL-3.0-or-later
See LICENSE for details.
"""
import ast
import itertools
import os
import re
import unittest

import yaml

from bexhoma import ddl_parameters

_REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_SCHEMAS = (('tpch', 'initschema-tpch.sql'), ('tpcds', 'initschema-tpcds.sql'),
            ('ssb', 'initschema-ssb.sql'), ('ssb', 'initschema-ssb-flat.sql'))


def _config():
    with open(os.path.join(_REPO, 'k8s-cluster.config'), encoding='utf-8') as f:
        return ast.literal_eval(f.read())


def _template():
    with open(os.path.join(_REPO, 'k8s', 'deploymenttemplate-StarRocks.yml'), encoding='utf-8') as f:
        return list(yaml.safe_load_all(f))


def _script(benchmark, name):
    with open(os.path.join(_REPO, 'experiments', benchmark, 'StarRocks', name), encoding='utf-8') as f:
        return f.read()


def _tables(sql):
    """Column names per table, in order (no key clauses)."""
    sql = re.sub(r'--.*', '', sql)
    return {name: [line.split()[0] for line in body.splitlines()
                   if line.strip() and not line.strip().upper().startswith('PRIMARY KEY')]
            for name, body in re.findall(r'CREATE TABLE (?:\w+\.)?(\w+)\s*\((.*?)\n\)', sql, re.S)}


def _tables_of(benchmark, dbms, script):
    with open(os.path.join(_REPO, 'experiments', benchmark, dbms, script), encoding='utf-8') as f:
        return _tables(f.read())


def _queries(benchmark):
    with open(os.path.join(_REPO, 'experiments', benchmark, f'queries-{benchmark}.config'), encoding='utf-8') as f:
        return ast.literal_eval(f.read())['queries']


class StarRocksTemplateTest(unittest.TestCase):
    def setUp(self):
        self.docker = _config()['dockers']['StarRocks']
        deployment = [d for d in _template() if d['kind'] == 'Deployment'][0]
        self.dbms = [c for c in deployment['spec']['template']['spec']['containers'] if c['name'] == 'dbms'][0]
        self.script = self.dbms['command'][2]

    def test_image_of_the_configured_version(self):
        self.assertEqual(self.dbms['image'], 'starrocks/allin1-ubuntu:' + self.docker['template']['version'])

    def test_nothing_hides_the_installation(self):
        """The image is installed in /data/deploy: no mount at /data (bexhoma-data), no log copy there."""
        mounts = [m['mountPath'] for m in self.dbms['volumeMounts']]
        self.assertNotIn('/data', mounts)
        self.assertEqual(self.docker['logfile'], '')

    def test_tablets_and_catalog_share_the_volume(self):
        mounts = self.dbms['volumeMounts']
        # the first mount is where bexhoma measures the size of the data
        self.assertEqual([(m['mountPath'], m['name'], m['subPath']) for m in mounts],
                         [('/data/deploy/starrocks/be/storage', 'benchmark-storage-volume', 'be-storage'),
                          ('/data/deploy/starrocks/fe/meta', 'benchmark-storage-volume', 'fe-meta')])
        self.assertEqual(self.docker['datadir'], '/data/deploy/starrocks/be/storage/')

    def test_env_reaches_the_config_files(self):
        self.assertIn('SR_FE_*) echo "${var#SR_FE_} = ${!var}" >> "$SR_HOME/fe/conf/fe.conf"', self.script)
        self.assertIn('SR_BE_*) echo "${var#SR_BE_} = ${!var}" >> "$SR_HOME/be/conf/be.conf"', self.script)
        # the image's entrypoint starts FE, BE and the registration of the BE
        self.assertTrue(self.script.rstrip().endswith('exec /usr/bin/tini-static -- ./entrypoint.sh'))
        env = {e['name']: e['value'] for e in self.dbms['env']}
        self.assertEqual(env['SR_BE_mem_limit'], '80%')

    def test_service_ports(self):
        service = [d for d in _template() if d['kind'] == 'Service'][0]
        ports = {p['name']: (p['port'], p['targetPort']) for p in service['spec']['ports']}
        self.assertEqual(ports['port-dbms'], (9091, 9030))
        # kept without monitoring: the loaders need them
        self.assertEqual(ports['port-sut-be-http'], (8040, 8040))
        self.assertEqual(ports['port-sut-fe-http'], (8030, 8030))
        for benchmark in ('tpch', 'tpcds', 'ssb'):
            self.assertEqual(self.docker['benchmarks'][benchmark]['loading_parameters'], {'STARROCKS_HTTP_PORT': '8040'})


class StarRocksScriptsTest(unittest.TestCase):
    def test_scripts_of_every_list_exist(self):
        volumes = _config()['volumes']
        for benchmark, schemas in (('tpch', ['Schema']), ('tpcds', ['Schema']), ('ssb', ['Schema', 'Schema_flat'])):
            scripts = volumes[benchmark]['initscripts']
            for name in ['Checks', 'Index_and_Constraints_and_Statistics'] + schemas:
                for script in scripts[name]:
                    if script not in ('durability.sql', 'restoredurability.sql'):
                        with self.subTest(benchmark=benchmark, script=script):
                            self.assertTrue(os.path.isfile(os.path.join(_REPO, 'experiments', benchmark, 'StarRocks', script)))
        for benchmark in ('tpch', 'tpcds', 'ssb'):
            self.assertTrue(os.path.isfile(os.path.join(_REPO, 'experiments', benchmark, 'StarRocks', 'reset-flush.sh')))

    def test_every_table_is_distributed(self):
        for benchmark, script in _SCHEMAS:
            with self.subTest(script=script):
                sql = re.sub(r'--.*', '', _script(benchmark, script))
                self.assertEqual(len(re.findall(r'CREATE TABLE', sql)), len(re.findall(r'\nDISTRIBUTED BY ', sql)))
                # loadData creates the database and runs the script in it (also tenant_<n>)
                self.assertNotRegex(sql, r'(?i)\b(USE|CREATE DATABASE)\b')

    def test_every_combination_of_ddl_parameters_is_filled(self):
        for benchmark, script in _SCHEMAS:
            folder = os.path.join(_REPO, 'experiments', benchmark)
            declarations = ddl_parameters.load_declarations(folder, 'StarRocks')
            text = _script(benchmark, script)
            keys = [k for k in declarations if '{' + k + '}' in text]
            self.assertTrue(keys)
            for values in itertools.product(*(declarations[k].get('values', [declarations[k]['default']]) for k in keys)):
                given = dict(zip(keys, values))
                try:
                    ddl_parameters.check_requirements(declarations, given, script)
                except ValueError:
                    continue
                filled = ddl_parameters.fill(text, ddl_parameters.fill_values(
                    declarations, ddl_parameters.resolve(declarations, given)))
                self.assertNotRegex(re.sub(r'--.*', '', filled), r'\{\w+\}')

    def test_partitions_only_on_duplicate_key_tables(self):
        """A Primary Key table would need the partition column in its key."""
        declarations = ddl_parameters.load_declarations(os.path.join(_REPO, 'experiments', 'tpch'), 'StarRocks')
        for key in ('partition_orders', 'partition_lineitem'):
            self.assertEqual(declarations[key]['requires'], {'table_type': ['duplicate']})
            with self.assertRaises(ValueError):
                ddl_parameters.check_requirements(declarations, {key: 'year', 'table_type': 'primary'}, 'tpch')

    def test_tpch_lineitem_names_its_file_order(self):
        """Key columns first: l_linenumber is second in the table, fourth in lineitem.tbl."""
        mysql = _tables_of('tpch', 'MySQL', 'initschema-tpch.sql')
        starrocks = _tables(_script('tpch', 'initschema-tpch.sql'))
        self.assertEqual(set(starrocks), set(mysql))
        with open(os.path.join(_REPO, 'images', 'tpch', 'loader_starrocks', 'loader.sh'), encoding='utf-8') as f:
            loader = f.read()
        file_order = re.search(r'COLUMNS_lineitem="([^"]+)"', loader).group(1).split(',')
        self.assertEqual(file_order, mysql['lineitem'])
        self.assertEqual(sorted(file_order), sorted(starrocks['lineitem']))
        self.assertEqual(starrocks['lineitem'][:2], ['l_orderkey', 'l_linenumber'])
        for table in set(mysql) - {'lineitem'}:
            self.assertEqual(starrocks[table], mysql[table])

    def test_tpcds_tables_are_those_of_mysql(self):
        mysql = _tables_of('tpcds', 'MySQL', 'initschema-tpcds.sql')
        self.assertEqual(len(mysql), 25)
        self.assertEqual(_tables(_script('tpcds', 'initschema-tpcds.sql')), mysql)

    def test_ssb_tables_are_those_of_postgresql(self):
        for script in ('initschema-ssb.sql', 'initschema-ssb-flat.sql'):
            self.assertEqual(_tables(_script('ssb', script)), _tables_of('ssb', 'PostgreSQL', script))

    def test_tpcds_loader_makes_empty_strings_null(self):
        with open(os.path.join(_REPO, 'images', 'tpcds', 'loader_starrocks', 'loader.sh'), encoding='utf-8') as f:
            loader = f.read()
        self.assertIn('/api/$BEXHOMA_DATABASE/$basename/_schema', loader)
        self.assertIn('"=nullif(tmp_" + .name + "," + $empty + ")"', loader)
        self.assertIn('--arg empty "\'\'"', loader)

    def test_loaders_check_the_answer(self):
        for benchmark in ('tpch', 'tpcds', 'ssb'):
            with open(os.path.join(_REPO, 'images', benchmark, 'loader_starrocks', 'loader.sh'), encoding='utf-8') as f:
                loader = f.read()
            with self.subTest(benchmark=benchmark):
                self.assertIn('--location-trusted', loader)
                self.assertIn('jq -r \'.NumberLoadedRows // empty\'', loader)
                self.assertIn(':$LOADED:ok"', loader)
                self.assertIn(':$LOADED:failed"', loader)
                self.assertIn('exit 1', loader)


class StarRocksQueriesTest(unittest.TestCase):
    def test_postgresql_dialect_with_pipes_as_concat(self):
        from bexhoma.system_descriptors import dialect, load_dockers
        self.assertEqual(dialect(load_dockers(os.path.join(_REPO, 'k8s-cluster.config')), 'StarRocks'), 'PostgreSQL')
        self.assertIn('PIPES_AS_CONCAT', _config()['dockers']['StarRocks']['template']['init_SQL'])

    def test_variants(self):
        for benchmark, numbers in (('tpch', {8, 10, 22}), ('tpcds', {36, 70, 86})):
            queries = _queries(benchmark)
            with self.subTest(benchmark=benchmark):
                self.assertEqual({n for n, q in enumerate(queries, start=1) if 'StarRocks' in q.get('DBMS', {})}, numbers)

    def test_tpch_variants_avoid_what_starrocks_refuses(self):
        queries = _queries('tpch')
        for n in (8, 10):
            self.assertEqual(queries[n - 1]['DBMS']['StarRocks'], queries[n - 1]['query'])
            self.assertIn('double precision', queries[n - 1]['DBMS']['PostgreSQL'])
        self.assertNotIn(' from 1 for 2', queries[21]['DBMS']['StarRocks'])

    def test_tpcds_variants_sort_by_columns(self):
        queries = _queries('tpcds')
        for n in (36, 70, 86):
            text = queries[n - 1]['DBMS']['StarRocks'].lower()
            order_by = text[text.rindex('order by'):]
            with self.subTest(query=n):
                self.assertNotIn('grouping(', order_by)
                self.assertIn('group by rollup(', text)

    def test_no_variant_key_is_a_prefix_of_starrocks(self):
        """DBMS-Benchmarker picks every variant whose key starts the connection name."""
        for benchmark in ('tpch', 'tpcds', 'ssb'):
            keys = {k for q in _queries(benchmark) for k in q.get('DBMS', {})}
            self.assertEqual({k for k in keys if 'starrockscluster-1'.startswith(k.lower())}, {'StarRocks'} & keys)

    def test_not_part_of_the_default_runs(self):
        from bexhoma.system_descriptors import compatible_dockers, default_dockers, load_dockers
        dockers = load_dockers(os.path.join(_REPO, 'k8s-cluster.config'))
        for benchmark in ('tpch', 'tpcds', 'ssb'):
            with self.subTest(benchmark=benchmark):
                self.assertIn('StarRocks', compatible_dockers(dockers, benchmark))
                self.assertNotIn('StarRocks', default_dockers(dockers, benchmark))


if __name__ == '__main__':
    unittest.main()
