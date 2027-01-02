"""
Tests for Apache Doris (issues #823, #1191, #1192).

The template runs the all-in-one image (one frontend and one backend) without
the image's settings for small test machines; the loaders send Stream Load per
file. The sort key of a table is its key columns, which must be its first
columns, so some tables list their columns in another order than the files.
DorisCluster runs the frontend and the backends (workers) as StatefulSets of
their own, with the scripts of Doris.

Authors: Patrick K. Erdelt
Copyright (C) 2026 Patrick K. Erdelt
SPDX-License-Identifier: AGPL-3.0-or-later
See LICENSE for details.
"""
import ast
import os
import re
import subprocess
import unittest

import yaml

from bexhoma import ddl_parameters
from tests.bash import BASH

_REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_SCHEMAS = (('tpch', 'initschema-tpch.sql'), ('tpcds', 'initschema-tpcds.sql'),
            ('ssb', 'initschema-ssb.sql'), ('ssb', 'initschema-ssb-flat.sql'))
#: every benchmark of Doris; ClickBench's table keeps the clauses of upstream (test_clickbench_*)
_BENCHMARKS = ('tpch', 'tpcds', 'ssb', 'clickbench')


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
        self.assertEqual(set(self.docker['benchmarks']), set(_BENCHMARKS))
        for benchmark in self.docker['benchmarks'].values():
            self.assertEqual(benchmark['loading_parameters'], {'DORIS_HTTP_PORT': '8040'})


class DorisScriptsTest(unittest.TestCase):
    def test_scripts_of_every_list_exist(self):
        volumes = _config()['volumes']
        for benchmark, schemas in (('tpch', ['Schema']), ('tpcds', ['Schema']), ('ssb', ['Schema', 'Schema_flat'])):
            scripts = volumes[benchmark]['initscripts']
            wanted = {s for name in ['Checks', 'Index_and_Constraints_and_Statistics'] + schemas for s in scripts[name]}
            for script in (wanted | {'reset-flush.sh'}) - {'durability.sql', 'restoredurability.sql', 'waitreplicas-tpch.sh'}:   # the last one: TiDB only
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

    def test_clickbench_columns_and_file_order(self):
        """hits has the columns of PostgreSQL's (file order), the key columns first; the loader names the file order."""
        doris = _tables(_script('clickbench', 'initschema-clickbench.sql'))['hits']
        file_order = _tables_of('clickbench', 'PostgreSQL', 'initschema-clickbench.sql')['hits']
        self.assertEqual(sorted(doris), sorted(file_order))
        self.assertEqual(doris[:5], ['CounterID', 'EventDate', 'UserID', 'EventTime', 'WatchID'])
        self.assertEqual(re.search(r'DORIS_COLUMNS="([\w,]+)"', _loader('clickbench')).group(1).split(','), file_order)
        # upstream but for the number of copies, which is the default of the frontend unless -xddl sets it
        declarations = ddl_parameters.load_declarations(os.path.join(_REPO, 'experiments', 'clickbench'), 'Doris')
        self.assertEqual(list(declarations), ['replication_num'])
        sql = re.sub(r'--.*', '', _script('clickbench', 'initschema-clickbench.sql'))
        for given, end in (({}, ''), ({'replication_num': '2'}, ' PROPERTIES ("replication_num" = "2")')):
            filled = ddl_parameters.fill(sql, ddl_parameters.fill_values(declarations, ddl_parameters.resolve(declarations, given)))
            self.assertTrue(filled.rstrip().endswith(f'DISTRIBUTED BY HASH(UserID) BUCKETS 192{end};'))

    def test_clickbench_loader_checks_every_batch(self):
        loader = _loader('clickbench')
        self.assertIn('--location-trusted', loader)
        self.assertIn('-T - ', loader)
        self.assertIn("jq -r '.NumberLoadedRows // empty'", loader)
        self.assertIn('[ "$loaded" = "$BATCH_LINES" ]', loader)
        self.assertIn(':$loaded:failed"', loader)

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
        for benchmark in _BENCHMARKS:
            keys = {k for q in _queries(benchmark) for k in q.get('DBMS', {})}
            self.assertLessEqual({k for k in keys if 'doriscluster-1'.startswith(k.lower())}, {'Doris'})

    def test_variants_avoid_what_doris_refuses(self):
        """No DOUBLE PRECISION (TPC-H), no grouping() in ORDER BY (TPC-DS; Q17: the deviation of one value)."""
        for benchmark, numbers in (('tpch', {8, 10}), ('tpcds', {17, 36, 70, 86}), ('ssb', set())):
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


def _dbms_container(document):
    return [c for c in document['spec']['template']['spec']['containers'] if c['name'] == 'dbms'][0]


class DorisClusterTest(unittest.TestCase):
    """FE StatefulSet, BE StatefulSet (the workers) and a placeholder SUT that registers the BEs (#1191)."""

    def setUp(self):
        self.docker = _config()['dockers']['DorisCluster']
        self.single = _config()['dockers']['Doris']
        self.documents = list(yaml.safe_load_all(_read('k8s', 'deploymenttemplate-DorisCluster.yml')))
        self.statefulsets = {d['metadata']['labels']['component']: d for d in self.documents if d['kind'] == 'StatefulSet'}
        self.services = {d['metadata']['labels']['component']: d for d in self.documents if d['kind'] == 'Service'}
        self.placeholder = [d for d in self.documents if d['kind'] == 'Deployment'][0]

    def test_components(self):
        self.assertEqual(set(self.statefulsets), {'fe', 'worker'})
        self.assertEqual(set(self.services), {'sut', 'fe', 'worker'})
        version = self.docker['template']['version']
        self.assertEqual(version, self.single['template']['version'])
        self.assertEqual(_dbms_container(self.statefulsets['fe'])['image'], 'apache/doris:fe-' + version)
        self.assertEqual(_dbms_container(self.statefulsets['worker'])['image'], 'apache/doris:be-' + version)
        # the placeholder needs mysql, which the FE image brings
        self.assertEqual(_dbms_container(self.placeholder)['image'], 'apache/doris:fe-' + version)
        # the SUT has no volume of its own: the FE's catalog and the BEs' tablets are on their own volumes
        self.assertFalse([d for d in self.documents if d['kind'] == 'PersistentVolumeClaim'])
        for component, path in (('fe', '/opt/apache-doris/fe/doris-meta'), ('worker', '/opt/apache-doris/be/storage')):
            statefulset = self.statefulsets[component]
            with self.subTest(component=component):
                self.assertEqual(statefulset['spec']['volumeClaimTemplates'][0]['metadata']['name'], 'bxw')
                self.assertEqual([(m['name'], m['mountPath']) for m in _dbms_container(statefulset)['volumeMounts']],
                                 [('bxw', path)])
                # headless, published before ready: the names resolve while the cluster forms
                service = self.services[component]
                self.assertEqual(service['spec']['clusterIP'], 'None')
                self.assertTrue(service['spec']['publishNotReadyAddresses'])
        self.assertEqual(self.docker['datadir'], '/opt/apache-doris/be/storage/')

    def test_fqdn_mode_and_env_to_config(self):
        fe = _dbms_container(self.statefulsets['fe'])['command'][2]
        backend = _dbms_container(self.statefulsets['worker'])
        be = backend['command'][2]
        self.assertIn('echo "enable_fqdn_mode = true" >> /opt/apache-doris/fe/conf/fe.conf', fe)
        self.assertTrue(fe.rstrip().endswith('exec /opt/apache-doris/fe/bin/start_fe.sh --console'))
        # the BEs resolve the FE by DNS; /etc/hosts would have the FE's own name at once
        self.assertIn('getent -s dns hosts "$self"', fe)
        self.assertTrue(be.rstrip().endswith('exec /opt/apache-doris/be/bin/start_be.sh --console'))
        self.assertIn('DORIS_FE_*) echo "${var#DORIS_FE_} = ${!var}" >> /opt/apache-doris/fe/conf/fe.conf', fe)
        self.assertIn('DORIS_BE_*) echo "${var#DORIS_BE_} = ${!var}" >> /opt/apache-doris/be/conf/be.conf', be)
        # vm.max_map_count is a setting of the node: the check is skipped, nothing is privileged
        self.assertIn({'name': 'SKIP_CHECK_ULIMIT', 'value': 'true'}, backend['env'])
        self.assertNotIn('privileged', re.sub(r'#.*', '', _read('k8s', 'deploymenttemplate-DorisCluster.yml')))

    def test_sut_service_routes_to_the_fe(self):
        service = self.services['sut']
        self.assertEqual(service['spec']['selector']['component'], 'fe')
        ports = {p['name']: (p['port'], p['targetPort']) for p in service['spec']['ports']}
        # the loaders of Doris send Stream Load to port 8040 of the service: here the FE,
        # which redirects to a BE; 8030 is the FE's schema API (TPC-DS loader)
        self.assertEqual(ports, {'port-dbms': (9091, 9030), 'port-sut-fe-http': (8030, 8030),
                                 'port-sut-stream-load': (8040, 8030)})
        self.assertEqual(set(self.docker['benchmarks']), set(self.single['benchmarks']))
        for benchmark, entry in self.docker['benchmarks'].items():
            with self.subTest(benchmark=benchmark):
                self.assertEqual(entry, {**self.single['benchmarks'][benchmark],
                                         'eval_parameters': {'BEXHOMA_WORKERS': '{num_worker}'}})

    def test_registration_script(self):
        """attachWorker runs the script the placeholder writes; it skips a BE the catalog already has."""
        command = _dbms_container(self.placeholder)['command'][2]
        script = re.search(r"cat > /tmp/bexhoma-attach-be.sh <<'EOF'\n(.*?)\nEOF\n", command, re.S).group(1)
        self.assertEqual(self.docker['attachWorker'], 'bash /tmp/bexhoma-attach-be.sh {worker}.{service_sut}')
        self.assertIn("ALTER SYSTEM ADD BACKEND '$host:9050'", script)
        self.assertIn('$BEXHOMA_SUT_NAME -P 9091', script)
        self.assertTrue(command.rstrip().endswith('while true; do sleep 10; done'))
        if BASH:
            # the columns are found by name, for exactly this host
            function = re.search(r'column\(\) \{\n.*?\n\}', script, re.S).group(0)
            table = 'BackendId\\tHost\\tLastStartTime\\tAlive\\n1\\tw-1.s\\t2026-12-30 10:00:00\\ttrue\\n2\\tw-10.s\\tNULL\\tfalse\\n'
            for host, column, expected in (('w-1.s', 'Alive', 'true'), ('w-10.s', 'Alive', 'false'),
                                           ('w-10.s', 'BackendId', '2'), ('w-2.s', 'BackendId', '')):
                with self.subTest(host=host, column=column):
                    result = subprocess.run([BASH], input=f"host='{host}'\n{function}\nprintf '{table}' | column {column}\n",
                                            text=True, capture_output=True)
                    self.assertEqual((result.returncode, result.stdout.strip()), (0, expected), result.stderr)
            result = subprocess.run([BASH, '-n'], input=script, text=True, capture_output=True)
            self.assertEqual(result.returncode, 0, result.stderr)

    def test_entry(self):
        self.assertTrue(self.docker['workers'])
        self.assertEqual(self.docker['base_system'], 'Doris')
        self.assertEqual(self.docker['sut_attributes'],
                         {'sut_role': 'placeholder', 'monitoring_sut': False, 'script_target': 'workers',
                          'data_components': ['worker'], 'resources': {'replicas_fe': 1}})
        # no $ in commands bexhoma runs through a shell (a local shell might expand it)
        for key in ('loadData', 'attachWorker'):
            self.assertNotIn('$', self.docker[key])
        self.assertIn('-h {service_name} -P9091', self.docker['loadData'])
        for key in ('JDBC', 'init_SQL', 'dialect'):
            self.assertEqual(self.docker['template'][key], self.single['template'][key])
        discovery = self.docker['monitor']['worker']['discovery_config']
        self.assertIn('regex: bexhoma;fe;DorisCluster', discovery)
        self.assertIn('regex: bexhoma;worker;DorisCluster', discovery)
        self.assertEqual(self.docker['monitor']['worker']['metrics'], 'doris')


if __name__ == '__main__':    unittest.main()
