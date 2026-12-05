"""
Tests for StarRocks (issue #822).

The template runs the all-in-one image (one frontend and one backend); the
loaders send Stream Load per file. The tables need a key model, a sort key and
a distribution at creation; the queries are the PostgreSQL variants plus a few
StarRocks variants. StarRocksCluster runs the frontend and the backends
(workers) as StatefulSets of their own, with the scripts of StarRocks.

Authors: Patrick K. Erdelt
Copyright (C) 2026 Patrick K. Erdelt
SPDX-License-Identifier: AGPL-3.0-or-later
See LICENSE for details.
"""
import ast
import itertools
import os
import re
import shutil
import subprocess
import unittest

import yaml

from bexhoma import ddl_parameters

_REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_SCHEMAS = (('tpch', 'initschema-tpch.sql'), ('tpcds', 'initschema-tpcds.sql'),
            ('ssb', 'initschema-ssb.sql'), ('ssb', 'initschema-ssb-flat.sql'),
            ('clickbench', 'initschema-clickbench.sql'))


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
        """The image is installed in /data/deploy: bexhoma-data is mounted at /bexhoma-data, the FE's log copied there."""
        mounts = {m['mountPath']: m['name'] for m in self.dbms['volumeMounts']}
        self.assertNotIn('/data', mounts)
        self.assertEqual(mounts['/bexhoma-data'], 'benchmark-data-volume')
        self.assertEqual(self.docker['logfile'], '/data/deploy/starrocks/fe/log/fe.log')

    def test_tablets_and_catalog_share_the_volume(self):
        mounts = self.dbms['volumeMounts']
        # the first mount is where bexhoma measures the size of the data
        self.assertEqual([(m['mountPath'], m['name'], m['subPath']) for m in mounts if 'subPath' in m],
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
        for benchmark in ('tpch', 'tpcds', 'ssb', 'clickbench'):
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

    def test_every_value_of_the_ddl_parameters_is_filled(self):
        """Every value of every key (the others at their default), and all keys away from their default.

        The placeholders are independent, so this covers the filling without the full product of values.
        """
        for benchmark, script in _SCHEMAS:
            folder = os.path.join(_REPO, 'experiments', benchmark)
            declarations = ddl_parameters.load_declarations(folder, 'StarRocks')
            text = _script(benchmark, script)
            keys = [k for k in declarations if '{' + k + '}' in text]
            self.assertTrue(keys)
            cases = [{key: value} for key in keys for value in declarations[key].get('values', [])]
            cases.append({key: declarations[key]['values'][-1] for key in keys if 'values' in declarations[key]
                          and not declarations[key].get('requires')})
            for given in cases:
                with self.subTest(script=script, given=given):
                    try:
                        ddl_parameters.check_requirements(declarations, given, script)
                    except ValueError:
                        continue
                    filled = ddl_parameters.fill(text, ddl_parameters.fill_values(
                        declarations, ddl_parameters.resolve(declarations, given)))
                    self.assertNotRegex(re.sub(r'--.*', '', filled), r'\{\w+\}')
                    # PROPERTIES stays a comma-separated list of "key" = "value"
                    for properties in re.findall(r'PROPERTIES \((.*?)\);', filled):
                        self.assertRegex(properties, r'^"\w+" = "[^"]*"(, "\w+" = "[^"]*")*$')

    def test_colocation_groups_and_bloom_filters(self):
        """A colocation group needs the same bucketing column type in all its tables."""
        groups = {('tpch', 'initschema-tpch.sql'): {'tpch_orders': {'orders': 'o_orderkey', 'lineitem': 'l_orderkey'},
                                                    'tpch_part': {'part': 'p_partkey', 'partsupp': 'ps_partkey'}},
                  ('tpcds', 'initschema-tpcds.sql'): {'tpcds_item': {
                      f'{channel}_{kind}': f'{prefix}_item_sk' for channel, prefixes in
                      (('store', ('ss', 'sr')), ('catalog', ('cs', 'cr')), ('web', ('ws', 'wr')))
                      for kind, prefix in zip(('sales', 'returns'), prefixes)}}}
        for (benchmark, script), expected in groups.items():
            folder = os.path.join(_REPO, 'experiments', benchmark)
            declarations = ddl_parameters.load_declarations(folder, 'StarRocks')
            on = {key: 'on' for key in declarations if key.startswith('colocate')}
            filled = ddl_parameters.fill(_script(benchmark, script), ddl_parameters.fill_values(
                declarations, ddl_parameters.resolve(declarations, on)))
            statements = [s for s in re.sub(r'--.*', '', filled).split(';') if 'CREATE TABLE' in s]
            for group, tables in expected.items():
                with self.subTest(group=group):
                    found = {re.search(r'CREATE TABLE (\w+)', s).group(1): re.search(r'DISTRIBUTED BY HASH\((\w+)\)', s).group(1)
                             for s in statements if f'"colocate_with" = "{group}"' in s}
                    self.assertEqual(found, tables)
                    types = {re.search(rf'\n\s+{column}\s+(\w+)', filled).group(1) for column in tables.values()}
                    self.assertEqual(len(types), 1, types)
        tpch = ddl_parameters.load_declarations(os.path.join(_REPO, 'experiments', 'tpch'), 'StarRocks')
        tpcds = ddl_parameters.load_declarations(os.path.join(_REPO, 'experiments', 'tpcds'), 'StarRocks')
        # the tables of a group need the same number of buckets, which automatic bucketing does not give
        for declarations, key in ((tpch, 'colocate_orders'), (tpch, 'colocate_part'), (tpcds, 'colocate')):
            with self.subTest(key=key):
                with self.assertRaises(ValueError):
                    ddl_parameters.check_requirements(declarations, {key: 'on'}, key)
                ddl_parameters.check_requirements(declarations, {key: 'on', 'buckets': '12'}, key)
        self.assertEqual(tpch['bloom_lineitem']['sql']['on'], ', "bloom_filter_columns" = "l_partkey,l_suppkey"')
        ssb = _script('ssb', 'initschema-ssb-flat.sql')
        self.assertNotIn('{bloom_lineorder}', ssb)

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

    def test_clickbench_columns_and_file_order(self):
        """hits has the columns of PostgreSQL's (file order), the key columns first; the loader names the file order."""
        starrocks = _tables(_script('clickbench', 'initschema-clickbench.sql'))['hits']
        file_order = _tables_of('clickbench', 'PostgreSQL', 'initschema-clickbench.sql')['hits']
        self.assertEqual(sorted(starrocks), sorted(file_order))
        self.assertEqual(starrocks[:5], ['CounterID', 'EventDate', 'UserID', 'EventTime', 'WatchID'])
        with open(os.path.join(_REPO, 'images', 'clickbench', 'loader_starrocks', 'loader.sh'), encoding='utf-8') as f:
            columns = re.search(r'STARROCKS_COLUMNS="([\w,]+)"', f.read()).group(1)
        self.assertEqual(columns.split(','), file_order)
        # the number of copies is the default of the frontend unless -xddl replication_num=N, as in the
        # other StarRocks benchmarks; ClickBench declares no other DDL parameter
        declarations = ddl_parameters.load_declarations(os.path.join(_REPO, 'experiments', 'clickbench'), 'StarRocks')
        self.assertEqual(list(declarations), ['replication_num'])
        self.assertEqual(declarations['replication_num']['default'], 'default')
        sql = re.sub(r'--.*', '', _script('clickbench', 'initschema-clickbench.sql'))
        self.assertEqual(re.findall(r'\{(\w+)\}', sql), ['replication_num'])
        filled = ddl_parameters.fill(sql, ddl_parameters.fill_values(declarations, ddl_parameters.resolve(declarations, {})))
        self.assertTrue(filled.rstrip().endswith('DISTRIBUTED BY HASH(UserID) BUCKETS 192;'))

    def test_clickbench_loader_checks_every_batch(self):
        with open(os.path.join(_REPO, 'images', 'clickbench', 'loader_starrocks', 'loader.sh'), encoding='utf-8') as f:
            loader = f.read()
        self.assertIn('--location-trusted', loader)
        self.assertIn('-T - ', loader)
        self.assertIn("jq -r '.NumberLoadedRows // empty'", loader)
        self.assertIn('[ "$loaded" = "$BATCH_LINES" ]', loader)
        self.assertIn(':$loaded:ok"', loader)
        self.assertIn(':$loaded:failed"', loader)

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
        for benchmark in ('tpch', 'tpcds', 'ssb', 'clickbench'):
            keys = {k for q in _queries(benchmark) for k in q.get('DBMS', {})}
            self.assertEqual({k for k in keys if 'starrockscluster-1'.startswith(k.lower())}, {'StarRocks'} & keys)

    def test_not_part_of_the_default_runs(self):
        from bexhoma.system_descriptors import compatible_dockers, default_dockers, load_dockers
        dockers = load_dockers(os.path.join(_REPO, 'k8s-cluster.config'))
        for docker, benchmark in itertools.product(('StarRocks', 'StarRocksCluster'), ('tpch', 'tpcds', 'ssb', 'clickbench')):
            with self.subTest(docker=docker, benchmark=benchmark):
                self.assertIn(docker, compatible_dockers(dockers, benchmark))
                self.assertNotIn(docker, default_dockers(dockers, benchmark))


def _cluster_template():
    with open(os.path.join(_REPO, 'k8s', 'deploymenttemplate-StarRocksCluster.yml'), encoding='utf-8') as f:
        return list(yaml.safe_load_all(f))


def _dbms_container(document):
    return [c for c in document['spec']['template']['spec']['containers'] if c['name'] == 'dbms'][0]


class StarRocksClusterTest(unittest.TestCase):
    """FE StatefulSet, BE StatefulSet (the workers) and a placeholder SUT that registers the BEs."""

    def setUp(self):
        self.docker = _config()['dockers']['StarRocksCluster']
        self.single = _config()['dockers']['StarRocks']
        self.documents = _cluster_template()
        self.statefulsets = {d['metadata']['labels']['component']: d for d in self.documents if d['kind'] == 'StatefulSet'}
        self.services = {d['metadata']['labels']['component']: d for d in self.documents if d['kind'] == 'Service'}
        self.placeholder = [d for d in self.documents if d['kind'] == 'Deployment'][0]

    def test_components(self):
        self.assertEqual(set(self.statefulsets), {'fe', 'worker'})
        self.assertEqual(set(self.services), {'sut', 'fe', 'worker'})
        version = self.docker['template']['version']
        self.assertEqual(version, self.single['template']['version'])
        self.assertEqual(_dbms_container(self.statefulsets['fe'])['image'], 'starrocks/fe-ubuntu:' + version)
        self.assertEqual(_dbms_container(self.statefulsets['worker'])['image'], 'starrocks/be-ubuntu:' + version)
        # the placeholder needs mysql, which the FE image brings
        self.assertEqual(_dbms_container(self.placeholder)['image'], 'starrocks/fe-ubuntu:' + version)
        # the SUT has no volume of its own: the FE's catalog and the BEs' tablets are on their own volumes
        self.assertFalse([d for d in self.documents if d['kind'] == 'PersistentVolumeClaim'])
        for component, path in (('fe', '/opt/starrocks/fe/meta'), ('worker', '/opt/starrocks/be/storage')):
            statefulset = self.statefulsets[component]
            with self.subTest(component=component):
                self.assertEqual(statefulset['spec']['volumeClaimTemplates'][0]['metadata']['name'], 'bxw')
                self.assertEqual([(m['name'], m['mountPath']) for m in _dbms_container(statefulset)['volumeMounts']],
                                 [('bxw', path)])
                # headless, published before ready: the names resolve while the cluster forms
                service = self.services[component]
                self.assertEqual(service['spec']['clusterIP'], 'None')
                self.assertTrue(service['spec']['publishNotReadyAddresses'])
        self.assertEqual(self.docker['datadir'], '/opt/starrocks/be/storage/')

    def test_fqdn_mode_and_env_to_config(self):
        fe = _dbms_container(self.statefulsets['fe'])['command'][2]
        be = _dbms_container(self.statefulsets['worker'])['command'][2]
        self.assertTrue(fe.rstrip().endswith('exec /opt/starrocks/fe/bin/start_fe.sh --host_type FQDN --logconsole'))
        # the BEs resolve the FE by DNS; /etc/hosts would have the FE's own name at once
        self.assertIn('getent -s dns hosts "$self"', fe)
        self.assertTrue(be.rstrip().endswith('exec /opt/starrocks/be/bin/start_be.sh --logconsole'))
        self.assertIn('SR_FE_*) echo "${var#SR_FE_} = ${!var}" >> /opt/starrocks/fe/conf/fe.conf', fe)
        self.assertIn('SR_BE_*) echo "${var#SR_BE_} = ${!var}" >> /opt/starrocks/be/conf/be.conf', be)

    def test_sut_service_routes_to_the_fe(self):
        service = self.services['sut']
        self.assertEqual(service['spec']['selector']['component'], 'fe')
        ports = {p['name']: (p['port'], p['targetPort']) for p in service['spec']['ports']}
        # the loaders of StarRocks send Stream Load to port 8040 of the service: here the FE,
        # which redirects to a BE; 8030 is the FE's schema API (TPC-DS loader)
        self.assertEqual(ports, {'port-dbms': (9091, 9030), 'port-sut-fe-http': (8030, 8030),
                                 'port-sut-stream-load': (8040, 8030)})
        for benchmark in ('tpch', 'tpcds', 'ssb'):
            entry, single = self.docker['benchmarks'][benchmark], self.single['benchmarks'][benchmark]
            with self.subTest(benchmark=benchmark):
                self.assertEqual(entry['loading_template'], single['loading_template'])
                self.assertEqual(entry['loading_parameters'], {'STARROCKS_HTTP_PORT': '8040'})
                self.assertEqual(entry['reset_scripts'], single['reset_scripts'])
        self.assertEqual(self.docker['benchmarks']['tpch']['refresh_template'],
                         self.single['benchmarks']['tpch']['refresh_template'])

    def test_registration_script(self):
        """attachWorker runs the script the placeholder writes; it skips a BE the catalog already has."""
        command = _dbms_container(self.placeholder)['command'][2]
        script = re.search(r"cat > /tmp/bexhoma-attach-be.sh <<'EOF'\n(.*?)\nEOF\n", command, re.S).group(1)
        self.assertEqual(self.docker['attachWorker'], 'bash /tmp/bexhoma-attach-be.sh {worker}.{service_sut}')
        self.assertIn("ALTER SYSTEM ADD BACKEND '$host:9050'", script)
        self.assertIn('grep -qxF "$host"', script)
        # column 2 of SHOW BACKENDS is the host, column 9 Alive (tab separated: LastStartTime has a blank)
        self.assertIn("awk -F'\\t' '{print $2}'", script)
        self.assertIn("awk -F'\\t' -v h=\"$host\" '$2 == h {print $9}'", script)
        self.assertIn('$BEXHOMA_SUT_NAME -P 9091', script)
        self.assertTrue(command.rstrip().endswith('while true; do sleep 10; done'))
        bash = shutil.which('bash')
        if bash and 'system32' not in bash.lower():
            result = subprocess.run([bash, '-n'], input=script, text=True, capture_output=True)
            self.assertEqual(result.returncode, 0, result.stderr)

    def test_entry(self):
        self.assertTrue(self.docker['workers'])
        self.assertEqual(self.docker['base_system'], 'StarRocks')
        self.assertEqual(self.docker['sut_attributes'],
                         {'sut_role': 'placeholder', 'monitoring_sut': False, 'script_target': 'workers',
                          'data_components': ['worker'], 'resources': {'replicas_fe': 1}})
        # no $ in commands bexhoma runs through a shell (a local shell might expand it)
        for key in ('loadData', 'attachWorker'):
            self.assertNotIn('$', self.docker[key])
        self.assertIn('-h {service_name} -P9091', self.docker['loadData'])
        self.assertEqual(self.docker['template']['JDBC'], self.single['template']['JDBC'])
        self.assertEqual(self.docker['template']['init_SQL'], self.single['template']['init_SQL'])
        self.assertEqual(self.docker['template']['dialect'], 'PostgreSQL')
        discovery = self.docker['monitor']['worker']['discovery_config']
        self.assertIn('regex: bexhoma;fe;StarRocksCluster', discovery)
        self.assertIn('regex: bexhoma;worker;StarRocksCluster', discovery)
        self.assertEqual(self.docker['monitor']['worker']['metrics'], 'starrocks')


if __name__ == '__main__':
    unittest.main()
