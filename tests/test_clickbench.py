"""
Tests for ClickBench (#838, #904-#906, #908-#913).

- The query files are what ``experiments/clickbench/make_queries.py`` writes, parse,
  hold 43 queries with three runs each, and the dialect variants exist for the
  dialects of the DBMS that run ClickBench.
- The script lists in ``k8s-cluster.config`` (``volumes.clickbench``) cover every key
  ``ClickBench.configure_workload`` can select, and every script they name exists in
  the folder of each DBMS that declares ``clickbench``.
- ``clickbench.py`` selects post-load list, query file, volume label and loader ENV,
  and refuses ``-sf`` and multi-tenancy.
- Run 1 and the hot run follow upstream: hot = the smaller of runs 2 and 3, missing
  unless both succeeded.

Authors: Patrick K. Erdelt
Copyright (C) 2026 Patrick K. Erdelt
SPDX-License-Identifier: AGPL-3.0-or-later
See LICENSE for details.
"""
import ast
import contextlib
import copy
import io
import math
import os
import re
import runpy
import subprocess
import sys
import tempfile
import unittest
import xml.etree.ElementTree as ET
from unittest import mock

import pandas as pd
import yaml

from bexhoma import ddl_parameters
from bexhoma.benchmarks import registry
from bexhoma.benchmarks.base import Section
from bexhoma.benchmarks.clickbench.benchmark import (NUM_QUERIES, NUM_RUNS, ClickBench, first_and_hot_runs,
                                                     resolve_data_sources, resolve_indexing_key, resolve_queryfile,
                                                     runs_totals, storage_label)
from bexhoma.benchmarks.clickbench.experiment import ClickBenchExperiment
from bexhoma.benchmarks.dbmsbenchmarker.benchmark import DBMSBenchmarkerBenchmark
from bexhoma.configurations.base import SutConfiguration
from bexhoma.experiments.base import ExperimentBase
from bexhoma.system_descriptors import base_system, compatible_dockers, dialect, load_dockers
from tests.bash import BASH

from .test_resource_sweep import _AnyDockers, _SweepStubCluster

_REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_EXP = os.path.join(_REPO, 'experiments', 'clickbench')
_IMAGES = os.path.join(_REPO, 'images', 'clickbench')
_DOCKERS = load_dockers(os.path.join(_REPO, 'k8s-cluster.config'))
#: Placeholders the loading code replaces by the durability scripts the folder has.
_PLACEHOLDERS = {'durability.sql', 'restoredurability.sql'}


def _load_config(name: str) -> dict:
    with open(os.path.join(_EXP, name), encoding='utf-8') as f:
        return ast.literal_eval(f.read())


def _volume() -> dict:
    with open(os.path.join(_REPO, 'k8s-cluster.config'), encoding='utf-8') as f:
        return ast.literal_eval(f.read())['volumes']['clickbench']


def _folder(docker: str) -> str:
    return base_system(_DOCKERS, docker) or docker


def _entries() -> list:
    """``(docker, entry)`` of every DBMS and of each variant of it (``-xsrc``), as declared in the repository."""
    result = []
    for docker in compatible_dockers(_DOCKERS, 'clickbench'):
        entry = _DOCKERS[docker]['benchmarks']['clickbench']
        result += [(docker, entry)] + [(docker, {**entry, **variant}) for variant in entry.get('variants', [])]
    return result


def _manifest(name: str, kind: str) -> dict:
    with open(os.path.join(_REPO, 'k8s', name), encoding='utf-8') as f:
        return next(d for d in yaml.safe_load_all(f) if d and d['kind'] == kind)


class QueryFilesTest(unittest.TestCase):
    """The query files of ``experiments/clickbench``."""

    def test_files_are_generated(self):
        """The committed query files are what make_queries.py writes."""
        with tempfile.TemporaryDirectory() as tmp_dir:
            with mock.patch.object(sys, 'argv', ['make_queries.py', tmp_dir]):
                runpy.run_path(os.path.join(_EXP, 'make_queries.py'), run_name='__main__')
            for name in sorted(os.listdir(tmp_dir)):
                with self.subTest(name=name):
                    with open(os.path.join(tmp_dir, name), encoding='utf-8') as generated, \
                            open(os.path.join(_EXP, name), encoding='utf-8') as committed:
                        self.assertEqual(committed.read(), generated.read())

    def test_queries(self):
        config = _load_config('queries-clickbench.config')
        self.assertEqual(len(config['queries']), NUM_QUERIES)
        for number, query in enumerate(config['queries'], start=1):
            with self.subTest(query=number):
                self.assertTrue(query['title'].startswith(f"Q{number} (ClickBench Q{number - 1})"))
                self.assertEqual(query['numRun'], NUM_RUNS)
                self.assertEqual(query['numWarmup'], 0)
                self.assertNotIn(';', query['query'][-1:])
                # fixed constants: nothing for DBMSBenchmarker to fill in
                self.assertNotRegex(query['query'], r'[{}]')

    def test_regex_escapes_survive(self):
        """Q29 keeps its backslashes (the file is a Python literal)."""
        query = _load_config('queries-clickbench.config')['queries'][28]['query']
        self.assertIn(r"'^https?://(?:www\.)?([^/]+)/.*$', '\1'", query)

    def test_variants_are_known_dialects(self):
        # a key is the dialect of a DBMS or, as StarRocks, the start of its connection name
        dockers = compatible_dockers(_DOCKERS, 'clickbench')
        dialects = {dialect(_DOCKERS, docker) for docker in dockers}
        for query in _load_config('queries-clickbench.config')['queries']:
            for key in query.get('DBMS', {}):
                self.assertTrue(key in dialects or any(d.lower().startswith(key.lower()) for d in dockers),
                                query['title'])

    def test_starrocks_variant(self):
        """Q29 as upstream starrocks/queries.sql: StarRocks reads backslash escapes in literals."""
        query = _load_config('queries-clickbench.config')['queries'][28]
        self.assertIn(r"'^https?://(?:www\.)?([^/]+)/.*$', '\\1'", query['DBMS']['StarRocks'])
        # Doris: the same text in upstream doris/queries.sql
        self.assertEqual(query['DBMS']['Doris'], query['DBMS']['StarRocks'])
        for dbms in ('StarRocks', 'Doris'):
            others = [q['title'] for q in _load_config('queries-clickbench.config')['queries']
                      if dbms in q.get('DBMS', {})]
            self.assertEqual(others, [query['title']])

    def test_empty_file(self):
        config = _load_config('queries-clickbench-empty.config')
        self.assertEqual([q['query'] for q in config['queries']], ['select 1'])


class ScriptListsTest(unittest.TestCase):
    """``volumes.clickbench.initscripts`` and the DBMS folders."""

    def test_every_selectable_key_exists(self):
        volume = _volume()
        self.assertIn('Schema', volume['initscripts'])
        for indexes in (False, True):
            for statistics in (False, True):
                self.assertIn(resolve_indexing_key(indexes, statistics), volume['initscripts'])

    def test_post_load_lists_end_with_check(self):
        for key, scripts in _volume()['initscripts'].items():
            if key != 'Schema':
                self.assertEqual(scripts[-1], 'checkschema-clickbench.sql', key)

    def test_scripts_exist(self):
        scripts = {s for lst in _volume()['initscripts'].values() for s in lst} - _PLACEHOLDERS
        for docker, entry in _entries():
            folder = entry.get('script_folder') or _folder(docker)
            # copies a Parquet file to the volume of the SUT, or defines the view on it: only in these folders
            copies = {'initdata-clickbench.sh'} if folder not in ('PgDuckDB/parquet', 'StarRocks/parquet') else set()
            for name in sorted((scripts - copies) | set(entry.get('reset_scripts', []))):
                with self.subTest(folder=folder, script=name):
                    self.assertTrue(os.path.isfile(os.path.join(_EXP, folder, name)))

    def test_no_braces_in_scripts(self):
        """Braces only as placeholders of the DDL parameters the folder declares."""
        for path, _, names in os.walk(_EXP):
            folder = os.path.relpath(path, _EXP)
            if folder == '.' or '__pycache__' in folder:
                continue
            declared = set(ddl_parameters.load_declarations(_EXP, folder))
            for name in names:
                if name == ddl_parameters.FILENAME:
                    continue
                with self.subTest(folder=folder, name=name):
                    with open(os.path.join(_EXP, folder, name), encoding='utf-8') as f:
                        text = re.sub(r'--.*', '', f.read())
                    self.assertLessEqual(set(re.findall(r'\{(\w+)\}', text)), declared)
                    self.assertNotRegex(re.sub(r'\{\w+\}', '', text), r'[{}]')


class ImagesTest(unittest.TestCase):
    """Loading templates name images that are built from ``images/clickbench``."""

    def test_templates_and_images(self):
        for _, entry in _entries():
            template = entry['loading_template']
            with self.subTest(template=template):
                with open(os.path.join(_REPO, 'k8s', template), encoding='utf-8') as f:
                    images = re.findall(r'image: bexhoma/(\w+):BEXHOMA_PACKAGE_VERSION', f.read())
                self.assertEqual(images[0], 'generator_clickbench')
                if template == 'jobtemplate-loading-clickbench-Parquet.yml':
                    # provides the file only, the SUT copies it
                    self.assertEqual(images, ['generator_clickbench'] * 2)
                    continue
                self.assertTrue(images[1].startswith('loader_clickbench_'))
                loader = images[1][len('loader_clickbench_'):]
                self.assertTrue(os.path.isfile(os.path.join(_IMAGES, f'loader_{loader}', 'Dockerfile')))
                self.assertTrue(os.path.isfile(os.path.join(_IMAGES, f'loader_{loader}', 'loader.sh')))

    def test_build_scripts_name_every_image(self):
        images = ['generator_clickbench'] + [f'loader_clickbench_{d[len("loader_"):]}' for d in os.listdir(_IMAGES)
                                              if d.startswith('loader_')]
        with open(os.path.join(_REPO, 'scripts', 'build.ps1'), encoding='utf-8') as f:
            ps1 = f.read()
        with open(os.path.join(_REPO, 'scripts', 'build.sh'), encoding='utf-8') as f:
            sh = f.read()
        loop = re.search(r'for loader in ([a-z0-9 ]+); do', sh)
        self.assertIsNotNone(loop)
        self.assertIn('bexhoma/generator_clickbench:', sh)
        for image in images:
            with self.subTest(image=image):
                self.assertIn(f'bexhoma/{image}:', ps1)
                if image.startswith('loader_'):
                    self.assertIn(image[len('loader_clickbench_'):], loop.group(1).split())

    def test_pinned_url(self):
        """The generator pins the URL that the README of the query folder names."""
        with open(os.path.join(_IMAGES, 'generator', 'Dockerfile'), encoding='utf-8') as f:
            text = f.read()
        with open(os.path.join(_EXP, 'README.md'), encoding='utf-8') as f:
            readme = f.read()
        for variable in ('CLICKBENCH_URL', 'CLICKBENCH_PARQUET_URL'):
            with self.subTest(variable=variable):
                self.assertIn('<' + re.search(rf'^ENV {variable}=(\S+)$', text, re.M).group(1) + '>', readme)

    def test_verification_record(self):
        """A reused download skips hashing only by default and only on an unchanged record."""
        with open(os.path.join(_IMAGES, 'generator', 'Dockerfile'), encoding='utf-8') as f:
            self.assertRegex(f.read(), r'(?m)^ENV CLICKBENCH_VERIFY=marker$')
        with open(os.path.join(_IMAGES, 'generator', 'generator.sh'), encoding='utf-8') as f:
            script = f.read()
        self.assertIn("stat -c '%s %Y'", script)
        self.assertIn('"${CLICKBENCH_VERIFY:-marker}" != "full"', script)
        # a new download drops the old record with the old file, a failed check drops it too
        self.assertIn('rm -f $base_raw/.complete $base_raw/$download_file.verified', script)
        self.assertIn('rm -f $base_raw/$download_file.verified', script)

    def test_formats(self):
        """The TSV stays the default; both formats go through the same download and check."""
        with open(os.path.join(_IMAGES, 'generator', 'Dockerfile'), encoding='utf-8') as f:
            dockerfile = f.read()
        self.assertRegex(dockerfile, r'(?m)^ENV CLICKBENCH_FORMAT=tsv$')
        # DuckDB is pinned by version and checksum
        self.assertRegex(dockerfile, r'(?m)^ARG DUCKDB_VERSION=\d+\.\d+\.\d+$')
        self.assertRegex(dockerfile, r'(?m)^ARG DUCKDB_SHA256_amd64=[0-9a-f]{64}$')
        self.assertIn('sha256sum -c -', dockerfile)
        with open(os.path.join(_IMAGES, 'generator', 'generator.sh'), encoding='utf-8') as f:
            script = f.read()
        self.assertIn('download_file=hits.tsv.gz\n\t\tdata_file=hits.tsv\n', script)
        self.assertIn('download_file=hits.parquet\n\t\tdata_file=hits.parquet\n', script)
        self.assertIn('base_raw=/bexhoma-data/clickbench/$CLICKBENCH_FORMAT', script)
        # the first N rows of the TSV and of the Parquet file are the same only in the order of the source
        self.assertIn('SET preserve_insertion_order=true;', script)


class RunsTest(unittest.TestCase):
    """Run 1 and hot run as upstream."""

    def test_first_and_hot(self):
        times = pd.DataFrame({0: [1000.0, 2000.0, 500.0], 1: [400.0, 0.0, 300.0], 2: [600.0, 800.0, float('nan')]},
                             index=['a', 'b', 'c'])
        first, hot = first_and_hot_runs(times)
        self.assertEqual(list(first), [1.0, 2.0, 0.5])
        self.assertEqual(hot['a'], 0.4)
        # a failed run 2 or 3 leaves no hot run
        self.assertTrue(math.isnan(hot['b']))
        self.assertTrue(math.isnan(hot['c']))

    def test_fewer_runs(self):
        first, hot = first_and_hot_runs(pd.DataFrame({0: [1000.0]}, index=['a']))
        self.assertEqual(first['a'], 1.0)
        self.assertTrue(math.isnan(hot['a']))

    def test_totals(self):
        first = pd.DataFrame({'a': [1.0, 4.0]}, index=['Q1', 'Q2'])
        hot = pd.DataFrame({'a': [1.0, float('nan')]}, index=['Q1', 'Q2'])
        totals = runs_totals(first, hot).loc['a']
        self.assertEqual(totals['queries run 1'], 2)
        self.assertEqual(totals['run 1 sum [s]'], 5.0)
        self.assertAlmostEqual(totals['run 1 geo [s]'], 2.0)
        self.assertEqual(totals['queries hot'], 1)
        self.assertEqual(totals['hot sum [s]'], 1.0)

    def test_totals_without_hot_run(self):
        # -xqr below 3: run 1 only, no hot-run columns
        first = pd.DataFrame({'a': [1.0, 4.0]}, index=['Q1', 'Q2'])
        totals = runs_totals(first, None)
        self.assertEqual(list(totals.columns), ['queries run 1', 'run 1 sum [s]', 'run 1 geo [s]'])
        self.assertEqual(totals.loc['a', 'run 1 sum [s]'], 5.0)


class _FakeEvaluation:
    """Per-run execution times in ms per query number, one row per connection."""

    def __init__(self, timers: dict):
        self.timers = timers

    def get_timer(self, number: int, timer: str):
        assert timer == 'execution'
        result = self.timers[number]
        if isinstance(result, Exception):
            raise result
        return result


class _FakeEvaluator:
    """Query labels Q1..Qn with titles, and an evaluation with timers."""

    def __init__(self, timers: dict | None, labels: list[str]):
        self.evaluation = None if timers is None else _FakeEvaluation(timers)
        self.labels = labels

    def get_total_errors(self, query_titles: bool):
        columns = [f"{label} title" for label in self.labels] if query_titles else self.labels
        return pd.DataFrame(columns=columns)


def _times(*rows: list[float]) -> pd.DataFrame:
    """Per-run times in ms, connections ``c1``, ``c2``, ... as rows."""
    return pd.DataFrame(list(rows), index=[f"c{i + 1}" for i in range(len(rows))])


class _FakeExperiment:
    def __init__(self, active: bool = True):
        self.active = active

    def benchmarking_is_active(self) -> bool:
        return self.active


class RunsTableTest(unittest.TestCase):
    """ClickBench.runs_table() and the summary sections built from it."""

    def _bench(self, timers: dict | None, labels: list[str]) -> ClickBench:
        bench = ClickBench()
        bench.evaluator = _FakeEvaluator(timers, labels)
        return bench

    def test_no_evaluation(self):
        self.assertIsNone(self._bench(None, ['Q1']).runs_table())

    def test_hot_run(self):
        bench = self._bench({1: _times([1000, 400, 600], [2000, 0, 800]), 2: _times([500, 300, 200], [100, 50, 70])},
                            ['Q1', 'Q2'])
        df_first, df_hot = bench.runs_table()
        self.assertEqual(df_first.index.name, 'Queries')
        self.assertEqual(list(df_first.index), ['Q1 title', 'Q2 title'])
        self.assertEqual(list(df_first.columns), ['c1', 'c2'])
        self.assertEqual(df_first.loc['Q1 title', 'c2'], 2.0)
        self.assertEqual(df_hot.loc['Q1 title', 'c1'], 0.4)
        # a failed run 2 leaves no hot run
        self.assertTrue(math.isnan(df_hot.loc['Q1 title', 'c2']))
        self.assertEqual(df_hot.loc['Q2 title', 'c2'], 0.05)

    def test_fewer_than_three_runs(self):
        df_first, df_hot = self._bench({1: _times([1000, 400])}, ['Q1']).runs_table()
        self.assertEqual(df_first.loc['Q1 title', 'c1'], 1.0)
        self.assertIsNone(df_hot)

    def test_skips_queries_without_times(self):
        # a timer that raises, one that is None and one that is empty are left out
        bench = self._bench({1: KeyError('no timer'), 2: None, 3: pd.DataFrame(), 4: _times([1000, 400, 600])},
                            ['Q1', 'Q2', 'Q3', 'Q4'])
        df_first, df_hot = bench.runs_table()
        self.assertEqual(list(df_first.index), ['Q4 title'])
        self.assertEqual(list(df_hot.index), ['Q4 title'])

    def test_no_query_with_times(self):
        self.assertIsNone(self._bench({1: None}, ['Q1']).runs_table())

    def _sections(self, bench: ClickBench, experiment: _FakeExperiment):
        inherited = ([Section(heading="Errors", level=3)], {'num_errors': 0}, None)
        with mock.patch.object(DBMSBenchmarkerBenchmark, '_show_extra_sections', return_value=inherited):
            return bench._show_extra_sections(experiment, pd.DataFrame())

    def test_sections_with_hot_run(self):
        bench = self._bench({1: _times([1000, 400, 600]), 2: _times([2000, 300, 500])}, ['Q1', 'Q2'])
        sections, context, explain = self._sections(bench, _FakeExperiment())
        self.assertEqual([s.heading for s in sections],
                         ["ClickBench Runs [s]", "ClickBench Runs per Query [s]", "Errors"])
        self.assertEqual(context, {'num_errors': 0})
        self.assertIsNone(explain)
        totals, per_query = sections[0], sections[1]
        self.assertEqual(len(totals.floatfmt), 7)
        self.assertIn('hot = smaller of runs 2 and 3', totals.lines[1])
        self.assertEqual(totals.dataframe.loc['c1', 'run 1 sum [s]'], 3.0)
        self.assertEqual(totals.dataframe.loc['c1', 'hot sum [s]'], 0.7)
        self.assertEqual(list(per_query.dataframe.columns), ['c1 run 1', 'c1 hot'])
        self.assertEqual(per_query.dataframe.loc['Q2 title', 'c1 hot'], 0.3)

    def test_sections_without_hot_run(self):
        bench = self._bench({1: _times([1000], [500])}, ['Q1'])
        sections, _, _ = self._sections(bench, _FakeExperiment())
        totals, per_query = sections[0], sections[1]
        self.assertEqual(len(totals.floatfmt), 4)
        self.assertIn('no hot run', totals.lines[1])
        self.assertNotIn('hot sum [s]', totals.dataframe.columns)
        self.assertEqual(list(per_query.dataframe.columns), ['c1 run 1', 'c2 run 1'])

    def test_sections_unchanged_without_runs(self):
        # benchmarking inactive, or no times: only the inherited sections
        bench = self._bench({1: _times([1000, 400, 600])}, ['Q1'])
        sections, _, _ = self._sections(bench, _FakeExperiment(active=False))
        self.assertEqual([s.heading for s in sections], ["Errors"])
        bench = self._bench(None, ['Q1'])
        sections, _, _ = self._sections(bench, _FakeExperiment())
        self.assertEqual([s.heading for s in sections], ["Errors"])


class _EntryScriptTestBase(unittest.TestCase):
    """``clickbench.py`` up to ``process()`` against a stub cluster with the real ``volumes.clickbench``."""

    def run_script(self, *argv: str):
        tmp_dir = tempfile.TemporaryDirectory()
        self.addCleanup(tmp_dir.cleanup)
        cluster = _SweepStubCluster(resultfolder=tmp_dir.name)
        cluster.volumes['clickbench'] = _volume()
        cluster.dockers = _AnyDockers(cluster.dockers)
        captured = []
        with (
            mock.patch('bexhoma.clusters.Kubernetes', return_value=cluster),
            mock.patch.object(ExperimentBase, 'process', lambda self: captured.append(self)),
            mock.patch.object(sys, 'argv', ['clickbench.py', *argv]),
            contextlib.redirect_stdout(io.StringIO()),
            contextlib.redirect_stderr(io.StringIO()),
        ):
            try:
                runpy.run_path(os.path.join(_REPO, 'clickbench.py'), run_name='__main__')
            except SystemExit as exit_:
                if exit_.code not in (None, 0):
                    return exit_.code
        self.assertEqual(len(captured), 1)
        return captured[0]


class EntryScriptTest(_EntryScriptTestBase):
    """What the options of ``clickbench.py`` select."""

    def test_defaults(self):
        experiment = self.run_script('run')
        self.assertEqual(experiment.script, 'Schema')
        self.assertEqual(experiment.indexing, 'Checks')
        self.assertEqual(experiment.queryfile, resolve_queryfile('fixed'))
        self.assertEqual({c.docker for c in experiment.configurations}, {'ClickHouse', 'MonetDB'})
        self.assertEqual(experiment.workload['num_run'], NUM_RUNS)
        for config in experiment.configurations:
            self.assertEqual(config.storage_label, 'clickbench-all')
            self.assertEqual(config.loading_parameters['CLICKBENCH_ROWS'], '0')
            self.assertEqual(config.jobtemplate_loading, f'jobtemplate-loading-clickbench-{config.docker}.yml')

    def test_subset_and_post_load(self):
        experiment = self.run_script('load', '-dbms', 'PostgreSQL', '-xrows', '1000000', '-xii', '-xis')
        self.assertEqual(experiment.indexing, 'Index_and_Statistics')
        config = experiment.configurations[0]
        self.assertEqual(config.storage_label, storage_label(1000000))
        self.assertEqual(config.loading_parameters['CLICKBENCH_ROWS'], '1000000')
        self.assertIn('first 1,000,000 rows', experiment.workload['info'])

    def test_pgduckdb_reuses_postgresql(self):
        experiment = self.run_script('run', '-dbms', 'PgDuckDB')
        config = experiment.configurations[0]
        self.assertEqual(config.path_experiment_docker, 'PostgreSQL')
        self.assertEqual(config.jobtemplate_loading, 'jobtemplate-loading-clickbench-PostgreSQL.yml')
        # DuckDB execution is a server setting (--set), not an option of the entry script
        self.assertEqual(self.run_script('run', '-dbms', 'PgDuckDB', '-xdfe'), 2)

    def test_mariadbcs_one_loading_pod(self):
        experiment = self.run_script('run', '-dbms', 'MariaDBCS', '-nlp', '4')
        config = experiment.configurations[0]
        self.assertEqual(config.sut_parameters['MARIADB_DATABASE'], 'clickbench')
        self.assertEqual(config.loading_parameters['PODS_TOTAL'], '1')

    def test_starrocks(self):
        for docker in ('StarRocks', 'StarRocksCluster'):
            with self.subTest(docker=docker):
                config = self.run_script('run', '-dbms', docker, '-xbatch', '10000000').configurations[0]
                self.assertEqual(config.path_experiment_docker, 'StarRocks')
                self.assertEqual(config.jobtemplate_loading, 'jobtemplate-loading-clickbench-StarRocks.yml')
                self.assertEqual(config.loading_parameters['STARROCKS_HTTP_PORT'], '8040')
                self.assertEqual(config.loading_parameters['CLICKBENCH_BATCH'], '10000000')

    def test_doris(self):
        for docker in ('Doris', 'DorisCluster'):
            with self.subTest(docker=docker):
                config = self.run_script('run', '-dbms', docker, '-xbatch', '10000000').configurations[0]
                self.assertEqual(config.path_experiment_docker, 'Doris')
                self.assertEqual(config.jobtemplate_loading, 'jobtemplate-loading-clickbench-Doris.yml')
                self.assertEqual(config.loading_parameters['DORIS_HTTP_PORT'], '8040')
                self.assertEqual(config.loading_parameters['CLICKBENCH_BATCH'], '10000000')

    def test_starrocks_ddl_parameters(self):
        # the default of the frontend; fewer than 3 backends: fewer copies, as in the other StarRocks benchmarks
        for argv, value in (((), 'default'), (('-xddl', 'replication_num=1'), '1')):
            with self.subTest(argv=argv):
                experiment = self.run_script('run', '-dbms', 'StarRocksCluster', *argv)
                experiment.resolve_ddl_parameters()   # first step of process()
                self.assertEqual(experiment.configurations[0].ddl_parameters, {'replication_num': value})

    def test_cedardb_without_freeze(self):
        config = self.run_script('run', '-dbms', 'CedarDB').configurations[0]
        self.assertEqual(config.loading_parameters['CLICKBENCH_COPY_FREEZE'], '0')

    def test_batch_same_for_all_dbms(self):
        dbms = ['PostgreSQL', 'PgDuckDB', 'CedarDB', 'ClickHouse', 'MonetDB', 'MariaDBCS', 'StarRocks', 'Doris']
        experiment = self.run_script('run', '-dbms', *dbms, '-xbatch', '10000000')
        self.assertEqual(len(experiment.configurations), len(dbms))
        for config in experiment.configurations:
            self.assertEqual(config.loading_parameters['CLICKBENCH_BATCH'], '10000000')
        self.assertIn('load commands of 10,000,000 rows', experiment.workload['info'])
        for config in self.run_script('run', '-dbms', *dbms).configurations:
            self.assertEqual(config.loading_parameters['CLICKBENCH_BATCH'], '0')

    def test_loaders_share_batching(self):
        # every loader sends its rows through the shared clickbench_load, so -xbatch means the same everywhere
        with open(os.path.join(_IMAGES, 'loader-common.sh'), encoding='utf-8') as f:
            self.assertIn('clickbench_load()', f.read())
        # loader_s3 uploads a file, it sends no rows
        loaders = [d for d in os.listdir(_IMAGES) if d.startswith('loader_') and d != 'loader_s3']
        self.assertEqual(len(loaders), 6)
        for loader in loaders:
            with self.subTest(loader=loader):
                with open(os.path.join(_IMAGES, loader, 'loader.sh'), encoding='utf-8') as f:
                    self.assertIn('time clickbench_load clickbench_load_part', f.read())
                with open(os.path.join(_IMAGES, loader, 'Dockerfile'), encoding='utf-8') as f:
                    self.assertRegex(f.read(), r'\sCLICKBENCH_BATCH=0\n')

    def test_refused(self):
        self.assertEqual(self.run_script('run', '-sf', '10'), 2)
        self.assertEqual(self.run_script('run', '-mtn', '2', '-mtb', 'schema'), 2)
        self.assertEqual(self.run_script('run', '-xrows', '-1'), 2)
        self.assertEqual(self.run_script('run', '-xbatch', '-1'), 2)


class ParquetS3Test(_EntryScriptTestBase):
    """``-xsrc parquet-s3``, as the repository declares it."""

    TEMPLATE = 'deploymenttemplate-PgDuckDBParquetS3.yml'
    SCHEMA = os.path.join(_EXP, 'PgDuckDB', 'parquet', 'initschema-clickbench.sql')

    def test_configuration(self):
        experiment = self.run_script('run', '-dbms', 'PgDuckDB', '-xsrc', 'table,parquet-s3', '-nlp', '4')
        for config in experiment.configurations:
            s3 = config.eval_parameters['DATA_SOURCE'] == 'parquet-s3'
            with self.subTest(configuration=config.configuration):
                self.assertEqual(config.uses_object_storage(), s3)
                self.assertEqual(config.loading_parameters['PODS_TOTAL'], '1' if s3 else '4')
                self.assertEqual(config.path_experiment_docker, 'PgDuckDB/parquet' if s3 else 'PostgreSQL')
                if s3:
                    self.assertEqual(config.sut_template, self.TEMPLATE)
                    self.assertEqual(config.jobtemplate_loading, 'jobtemplate-loading-clickbench-ParquetS3.yml')
                    self.assertTrue(config.object_storage_use().jobs)

    def test_template_differs_in_the_command_only(self):
        """The same server for every source, and the same names, so that ``--set`` reaches all of them."""
        mine, other = (_manifest(name, 'Deployment') for name in (self.TEMPLATE, 'deploymenttemplate-PgDuckDB.yml'))
        command = mine['spec']['template']['spec']['containers'][0].pop('command')
        other['spec']['template']['spec']['containers'][0].pop('command')
        self.assertEqual(mine, other)
        # the keys are taken from the environment of the pod
        for name in ('ACCESS_KEY_ID="$BEXHOMA_S3_ACCESS_KEY"', 'SECRET_ACCESS_KEY="$BEXHOMA_S3_SECRET_KEY"'):
            self.assertIn(f' AWS_{name}', command[2])
        for kind in ('Service', 'PersistentVolumeClaim'):
            self.assertEqual(_manifest(self.TEMPLATE, kind), _manifest('deploymenttemplate-PgDuckDB.yml', kind))

    def test_format_of_generator_and_loader(self):
        spec = _manifest('jobtemplate-loading-clickbench-ParquetS3.yml', 'Job')['spec']['template']['spec']
        for container in spec['initContainers'] + spec['containers']:
            self.assertIn({'name': 'CLICKBENCH_FORMAT', 'value': 'parquet'}, container['env'])

    def test_no_key_in_scripts(self):
        """The SQL scripts never see the keys; the loader does not print them."""
        folder = os.path.dirname(self.SCHEMA)
        for name in os.listdir(folder):
            with open(os.path.join(folder, name), encoding='utf-8') as f:
                self.assertNotRegex(f.read(), r'ACCESS_KEY|SECRET')
        with open(os.path.join(_IMAGES, 'loader_s3', 'loader.sh'), encoding='utf-8') as f:
            for line in f:
                if re.search(r'S3_(ACCESS|SECRET)_KEY|AWS_', line):
                    self.assertNotIn('echo', line)
                    self.assertNotIn('set -x', line)

    def test_view_has_the_columns_of_the_table(self):
        with open(self.SCHEMA, encoding='utf-8') as f:
            view = re.findall(r'\bAS (\w+)(?:,|\nfrom read_parquet)', f.read().split('CREATE VIEW')[1])
        with open(os.path.join(_EXP, 'PostgreSQL', 'initschema-clickbench.sql'), encoding='utf-8') as f:
            table = re.findall(r'(?m)^    (\w+) .*(?:NOT NULL)', f.read())
        self.assertEqual(len(table), 105)
        self.assertEqual(view, table)


class ClickHouseParquetS3Test(_EntryScriptTestBase):
    """``-xsrc parquet-s3`` of ClickHouse, as the repository declares it."""

    TEMPLATE = 'deploymenttemplate-ClickHouseParquetS3.yml'
    FOLDER = os.path.join(_EXP, 'ClickHouse', 'parquet')

    def test_configuration(self):
        experiment = self.run_script('run', '-dbms', 'ClickHouse', '-xsrc', 'table,parquet-s3', '-nlp', '4')
        table, s3 = experiment.configurations
        self.assertEqual([c.uses_object_storage() for c in (table, s3)], [False, True])
        self.assertTrue(s3.object_storage_use().jobs)
        self.assertEqual([c.path_experiment_docker for c in (table, s3)], ['ClickHouse', 'ClickHouse/parquet'])
        self.assertEqual([c.loading_parameters['PODS_TOTAL'] for c in (table, s3)], ['4', '1'])
        self.assertEqual(s3.sut_template, self.TEMPLATE)
        self.assertEqual(s3.jobtemplate_loading, 'jobtemplate-loading-clickbench-ParquetS3.yml')
        # the volume source is PgDuckDB's only
        self.assertEqual(self.run_script('run', '-dbms', 'ClickHouse', '-xsrc', 'parquet'), 2)

    def test_template_differs_in_the_command_only(self):
        """The same server for every source, and the same names, so that ``--set`` reaches all of them."""
        mine, other = (_manifest(name, 'Deployment') for name in (self.TEMPLATE, 'deploymenttemplate-ClickHouse.yml'))
        command, plain = (m['spec']['template']['spec']['containers'][0].pop('command')[2] for m in (mine, other))
        self.assertEqual(mine, other)
        for kind in ('Service', 'PersistentVolumeClaim'):
            self.assertEqual(_manifest(self.TEMPLATE, kind), _manifest('deploymenttemplate-ClickHouse.yml', kind))
        # every line of the plain server is kept
        lines = [line.strip() for line in command.splitlines()]
        self.assertEqual([line.strip() for line in plain.splitlines()
                          if line.strip() not in lines and not line.strip().startswith('#')], [])
        # the keys only go to the environment, never to a file
        keys = [line for line in lines if re.search(r'BEXHOMA_S3_(ACCESS|SECRET)_KEY', line)]
        self.assertEqual(keys, ['export AWS_ACCESS_KEY_ID="$BEXHOMA_S3_ACCESS_KEY" '
                                'AWS_SECRET_ACCESS_KEY="$BEXHOMA_S3_SECRET_KEY"'])

    def test_same_columns_as_the_table(self):
        columns = {}
        for folder in (self.FOLDER, os.path.join(_EXP, 'ClickHouse')):
            with open(os.path.join(folder, 'initschema-clickbench.sql'), encoding='utf-8') as f:
                text = f.read()
            columns[folder] = re.findall(r'(?m)^    (\w+ .*? NOT NULL)', text)
        mine, table = columns.values()
        self.assertEqual(len(mine), 105)
        self.assertEqual(mine, table)

    def test_collection_of_the_server(self):
        with open(os.path.join(self.FOLDER, 'initschema-clickbench.sql'), encoding='utf-8') as f:
            name = re.search(r'ENGINE = S3\((\w+)\);', f.read()).group(1)
        command = _manifest(self.TEMPLATE, 'Deployment')['spec']['template']['spec']['containers'][0]['command'][2]
        self.assertIn(f'<{name}>', command)
        self.assertIn('<url>${url}hits.parquet</url>', command)

    def _start(self, **environment):
        """Run the start script up to the server start.

        :return: The configuration of the bucket as XML and as text.
        """
        bash = BASH
        if not bash:
            self.skipTest('bash not available')
        script = _manifest(self.TEMPLATE, 'Deployment')['spec']['template']['spec']['containers'][0]['command'][2]
        variables = {'ENDPOINT': 'http://store:3900', 'REGION': 'region-1', 'BUCKET': 'b1', 'PREFIX': 'data',
                     'PATH_STYLE': 'true', 'TLS_VERIFY': 'true', 'ACCESS_KEY': 'the-access-key',
                     'SECRET_KEY': 'the-secret-key', **environment}
        with tempfile.TemporaryDirectory() as tmp:
            root = tmp.replace(os.sep, '/')
            for sub in ('config.d', 'users.d'):
                os.makedirs(os.path.join(tmp, sub))
            with open(os.path.join(tmp, 'ca.crt'), 'w', encoding='utf-8') as f:
                f.write('certificate')
            script = script.replace('/etc/clickhouse-server/', root + '/').replace('/etc/bexhoma-s3-ca/', root + '/')
            script = script.replace('exec /entrypoint.sh', 'echo "$AWS_ACCESS_KEY_ID $AWS_SECRET_ACCESS_KEY"')
            result = subprocess.run([bash, '-c', script], capture_output=True, text=True, timeout=60,
                                    env={**os.environ, **{f'BEXHOMA_S3_{k}': v for k, v in variables.items()}})
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(result.stdout.split(), ['the-access-key', 'the-secret-key'])
            with open(os.path.join(tmp, 'config.d', 'bexhoma-s3.xml'), encoding='utf-8') as f:
                text = f.read()
        return ET.fromstring(text), text

    def test_start_script(self):
        url = 'named_collections/bexhoma_s3/url'
        root, text = self._start()
        self.assertEqual(root.findtext(url), 'http://store:3900/b1/data/hits.parquet')
        self.assertEqual(root.findtext('s3/bexhoma/endpoint'), 'http://store:3900/b1/data/')
        self.assertEqual(root.findtext('s3/bexhoma/region'), 'region-1')
        self.assertTrue(root.findtext('openSSL/client/caConfig').endswith('/ca.crt'))
        # ClickHouse writes its merged configuration to the volume
        self.assertNotRegex(text, 'the-access-key|the-secret-key')
        root, _ = self._start(PREFIX='bexhoma/x', TLS_VERIFY='false')
        self.assertEqual(root.findtext(url), 'http://store:3900/b1/bexhoma/x/hits.parquet')
        self.assertEqual(root.findtext('openSSL/client/verificationMode'), 'none')
        root, _ = self._start(PATH_STYLE='false', ENDPOINT='https://s3.example.org')
        self.assertEqual(root.findtext(url), 'https://b1.s3.example.org/data/hits.parquet')

    def test_no_key_in_scripts(self):
        for name in os.listdir(self.FOLDER):
            with open(os.path.join(self.FOLDER, name), encoding='utf-8') as f:
                self.assertNotRegex(f.read(), r'ACCESS_KEY|SECRET')


class StarRocksParquetS3Test(_EntryScriptTestBase):
    """``-xsrc parquet-s3`` of StarRocks, as the repository declares it."""

    TEMPLATE = 'deploymenttemplate-StarRocksParquetS3.yml'
    FOLDER = os.path.join(_EXP, 'StarRocks', 'parquet')
    ENVIRONMENT = {
        'BEXHOMA_S3_ENDPOINT': 'http://store:3900', 'BEXHOMA_S3_REGION': 'region-1', 'BEXHOMA_S3_BUCKET': 'b1',
        'BEXHOMA_S3_PREFIX': 'data', 'BEXHOMA_S3_PATH_STYLE': 'true', 'BEXHOMA_S3_TLS_VERIFY': 'true',
        'BEXHOMA_S3_ACCESS_KEY': 'the-access-key', 'BEXHOMA_S3_SECRET_KEY': 'the-secret-key'}

    def setUp(self):
        super().setUp()
        self.bash = BASH

    def _run(self, script, **environment):
        if not self.bash:
            self.skipTest('bash not available')
        return subprocess.run([self.bash, '-ec', script], env={**os.environ, **self.ENVIRONMENT, **environment},
                              capture_output=True, text=True, timeout=60)

    def _script(self):
        with open(os.path.join(self.FOLDER, 'initdata-clickbench.sh'), encoding='utf-8') as f:
            return f.read()

    def test_configuration(self):
        experiment = self.run_script('run', '-dbms', 'StarRocks', '-xsrc', 'table,parquet-s3', '-nlp', '4')
        table, s3 = experiment.configurations
        self.assertEqual([c.uses_object_storage() for c in (table, s3)], [False, True])
        self.assertTrue(s3.object_storage_use().jobs)
        self.assertEqual([c.path_experiment_docker for c in (table, s3)], ['StarRocks', 'StarRocks/parquet'])
        self.assertEqual([c.loading_parameters['PODS_TOTAL'] for c in (table, s3)], ['4', '1'])
        self.assertEqual(s3.sut_template, self.TEMPLATE)
        self.assertEqual(s3.jobtemplate_loading, 'jobtemplate-loading-clickbench-ParquetS3.yml')
        # the volume source is PgDuckDB's only
        self.assertEqual(self.run_script('run', '-dbms', 'StarRocks', '-xsrc', 'parquet'), 2)

    def test_template_differs_in_the_command_only(self):
        """The same server for every source, and the same names, so that ``--set`` reaches all of them."""
        mine, other = (_manifest(name, 'Deployment') for name in (self.TEMPLATE, 'deploymenttemplate-StarRocks.yml'))
        command, plain = (m['spec']['template']['spec']['containers'][0].pop('command')[2] for m in (mine, other))
        self.assertEqual(mine, other)
        for kind in ('Service', 'PersistentVolumeClaim'):
            self.assertEqual(_manifest(self.TEMPLATE, kind), _manifest('deploymenttemplate-StarRocks.yml', kind))
        end = 'cd /data/deploy\n'
        self.assertTrue(command.startswith(plain.split(end)[0]))
        self.assertTrue(command.endswith(end + plain.split(end)[1]))

    def test_start_script(self):
        command = _manifest(self.TEMPLATE, 'Deployment')['spec']['template']['spec']['containers'][0]['command'][2]
        command = command[:command.index('cd /data/deploy\n')] + 'echo "$AWS_ACCESS_KEY_ID $AWS_REGION" >&2'
        with tempfile.TemporaryDirectory() as tmp:
            root = tmp.replace(os.sep, '/')
            for sub in ('fe/conf', 'be/conf', 'be/storage/datacache'):
                os.makedirs(os.path.join(tmp, sub))
            result = self._run(command, SR_HOME=root)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertIn('the-access-key region-1', result.stderr)
            self.assertNotRegex(result.stdout, 'the-access-key|the-secret-key')
            self.assertEqual(os.listdir(os.path.join(tmp, 'be', 'storage')), [], 'cache is not emptied')
            result = self._run(command, SR_HOME=root, BEXHOMA_S3_TLS_VERIFY='false')
            self.assertEqual(result.returncode, 1)
            self.assertIn('not supported by StarRocks', result.stderr)

    def test_definition(self):
        """The script hands mysql the address of the bucket, and no key."""
        mysql = 'mysql() { cat; }\n'
        for prefix, path in (('data', 's3://b1/data/hits.parquet'), ('bexhoma/x', 's3://b1/bexhoma/x/hits.parquet')):
            with self.subTest(prefix):
                result = self._run(mysql + self._script(), BEXHOMA_S3_PREFIX=prefix)
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertIn(f'"path" = "{path}"', result.stdout)
                self.assertIn('"aws.s3.endpoint" = "http://store:3900"', result.stdout)
                self.assertIn('"aws.s3.use_aws_sdk_default_behavior" = "true"', result.stdout)
                self.assertNotRegex(result.stdout, 'the-access-key|the-secret-key')
        # a failure of the client ends the script
        self.assertNotEqual(self._run('mysql() { cat > /dev/null; return 1; }\n' + self._script()).returncode, 0)

    def test_same_columns_as_the_table(self):
        with open(os.path.join(_EXP, 'StarRocks', 'initschema-clickbench.sql'), encoding='utf-8') as f:
            table = re.findall(r'(?m)^    (\w+) (.+?) NOT NULL', f.read())
        self.assertEqual(len(table), 105)
        external, view = self._script().split('CREATE EXTERNAL TABLE', 1)[1].split('CREATE VIEW', 1)
        # the file has times as seconds, dates as days
        types = {'DateTime': 'BIGINT', 'Date': 'INT', 'CHAR': 'STRING'}
        self.assertEqual(re.findall(r'(?m)^    (\w+) ([A-Z]\S*?),?$', external),
                         [(name, types.get(kind, kind)) for name, kind in table])
        self.assertEqual(re.findall(r'(?m)^    (?:.* AS )?(\w+),?$', view), [name for name, _ in table])
        self.assertEqual(re.findall(r'(?m) AS (\w+),?$', view),
                         [name for name, kind in table if kind in ('DateTime', 'Date')])


class ParquetVolumeTest(_EntryScriptTestBase):
    """``-xsrc parquet``, as the repository declares it: the SUT copies the file to its volume."""

    FOLDER = os.path.join(_EXP, 'PgDuckDB', 'parquet')

    def _script(self, name: str) -> str:
        with open(os.path.join(self.FOLDER, name), encoding='utf-8') as f:
            return f.read()

    def test_configuration(self):
        for rows in ('0', '1000000'):
            experiment = self.run_script('run', '-dbms', 'PgDuckDB', '-xsrc', 'table,parquet,parquet-s3',
                                         '-xrows', rows, '-nlp', '4')
            table, parquet, s3 = experiment.configurations
            with self.subTest(rows=rows):
                self.assertFalse(parquet.uses_object_storage())
                self.assertEqual(str(parquet.sut_parameters['CLICKBENCH_ROWS']), rows)
                self.assertEqual(parquet.loading_parameters['PODS_TOTAL'], '1')
                self.assertEqual(parquet.path_experiment_docker, 'PgDuckDB/parquet')
                self.assertEqual(parquet.jobtemplate_loading, 'jobtemplate-loading-clickbench-Parquet.yml')
                # the server is set up as for the table
                self.assertEqual(parquet.sut_template, table.sut_template)
                # without it, bexhoma removes the shared data volume from the pod of the SUT
                self.assertEqual([c.use_distributed_datasource for c in (table, parquet, s3)], [False, True, False])
                # the scripts take it as the sign of a file on the volume
                for config in (table, s3):
                    self.assertNotIn('CLICKBENCH_ROWS', config.sut_parameters)

    def test_file_is_copied_before_every_other_post_load_script(self):
        for key, scripts in _volume()['initscripts'].items():
            if key != 'Schema':
                self.assertEqual(scripts[0], 'initdata-clickbench.sh', key)

    def test_same_file_in_schema_and_copy(self):
        copy_script = self._script('initdata-clickbench.sh')
        folder = re.search(r'(?m)^target_folder=(\S+)$', copy_script).group(1)
        self.assertIn('target_file=$target_folder/hits.parquet', copy_script)
        self.assertIn(f'\\set url {folder}/hits.parquet\n', self._script('initschema-clickbench.sql'))
        # on the volume of the SUT, but not among the files of PostgreSQL
        pod = _manifest('deploymenttemplate-PgDuckDB.yml', 'Deployment')['spec']['template']['spec']
        dbms = pod['containers'][0]
        mount = next(m['mountPath'] for m in dbms['volumeMounts'] if m['name'] == 'benchmark-storage-volume')
        pgdata = next(e['value'] for e in dbms['env'] if e['name'] == 'PGDATA')
        self.assertTrue(folder.startswith(mount + '/'))
        self.assertFalse((folder + '/').startswith(pgdata + '/'))
        self.assertIn('/bexhoma-data', [m['mountPath'] for m in dbms['volumeMounts']])

    def test_job_provides_the_file(self):
        spec = _manifest('jobtemplate-loading-clickbench-Parquet.yml', 'Job')['spec']['template']['spec']
        generator, sensor = spec['initContainers'][0], spec['containers'][0]
        self.assertIn({'name': 'CLICKBENCH_FORMAT', 'value': 'parquet'}, generator['env'])
        # bexhoma reads the times of the container with this name
        self.assertEqual(sensor['name'], 'sensor')
        for name in ('BEXHOMA_START', 'BEXHOMA_END'):
            self.assertIn(name, sensor['command'][2])


#: PgDuckDB's Parquet sources with template names of the test.
_PARQUET = {
    'data_sources': ['table', 'parquet', 'parquet-s3'],
    'variants': [
        {'when': "data_source == 'parquet'", 'script_folder': 'PgDuckDB/parquet', 'max_loading_pods': 1,
         'loading_template': 'job-parquet.yml'},
        {'when': "data_source == 'parquet-s3'", 'script_folder': 'PgDuckDB/parquet', 'max_loading_pods': 1,
         'loading_template': 'job-parquet-s3.yml', 'sut_template': 'sut-parquet-s3.yml',
         'object_storage': {'jobs': True}},
    ],
}


class DataSourceTest(_EntryScriptTestBase):
    """``-xsrc``: one configuration per DBMS and data source."""

    def setUp(self) -> None:
        # the numbers of the names count per process
        patch = mock.patch.dict(SutConfiguration.configurations, clear=True)
        patch.start()
        self.addCleanup(patch.stop)

    def run_script(self, *argv: str):
        """As the parent, with PgDuckDB's entry extended by :data:`_PARQUET`."""
        original = _SweepStubCluster.__init__

        def init(cluster, resultfolder):
            original(cluster, resultfolder)
            cluster.dockers = copy.deepcopy(dict(cluster.dockers))
            cluster.dockers['PgDuckDB']['benchmarks']['clickbench'].update(copy.deepcopy(_PARQUET))
        with mock.patch.object(_SweepStubCluster, '__init__', init):
            return super().run_script(*argv)

    def test_without_the_option_nothing_changes(self):
        for argv in ((), ('-xsrc', 'table')):
            with self.subTest(argv=argv):
                SutConfiguration.configurations.clear()
                experiment = self.run_script('run', '-dbms', 'PgDuckDB', '-nlp', '4', *argv)
                config = experiment.configurations[0]
                self.assertEqual(len(experiment.configurations), 1)
                self.assertEqual(config.configuration, 'PgDuckDB-1')
                self.assertEqual(config.storage_label, 'clickbench-all')
                self.assertEqual(config.path_experiment_docker, 'PostgreSQL')
                self.assertEqual(config.jobtemplate_loading, 'jobtemplate-loading-clickbench-PostgreSQL.yml')
                self.assertEqual(config.loading_parameters['PODS_TOTAL'], '4')
                self.assertFalse(config.uses_object_storage())
                self.assertNotIn('-xsrc', experiment.workload['info'])
                self.assertNotIn('DATA_SOURCE', config.eval_parameters)

    def test_all_sources(self):
        experiment = self.run_script('run', '-dbms', 'PgDuckDB', '-xsrc', 'table,parquet,parquet-s3',
                                     '-xrows', '10000000', '-nlp', '4', '-rst', 'shared')
        table, parquet, s3 = experiment.configurations
        self.assertEqual([c.configuration for c in (table, parquet, s3)],
                         ['PgDuckDB-1', 'PgDuckDB-2', 'PgDuckDB-3'])
        self.assertEqual([c.eval_parameters['DATA_SOURCE'] for c in (table, parquet, s3)],
                         ['table', 'parquet', 'parquet-s3'])
        self.assertEqual([c.storage_label for c in (table, parquet, s3)],
                         ['clickbench-10000000', 'clickbench-parquet-10000000', 'clickbench-parquet-s3-10000000'])
        self.assertEqual([c.path_experiment_docker for c in (table, parquet, s3)],
                         ['PostgreSQL', 'PgDuckDB/parquet', 'PgDuckDB/parquet'])
        self.assertEqual([c.jobtemplate_loading for c in (table, parquet, s3)],
                         ['jobtemplate-loading-clickbench-PostgreSQL.yml', 'job-parquet.yml', 'job-parquet-s3.yml'])
        self.assertEqual([c.loading_parameters['PODS_TOTAL'] for c in (table, parquet, s3)], ['4', '1', '1'])
        self.assertEqual(s3.sut_template, 'sut-parquet-s3.yml')
        # one DBMS: same docker entry and alias, but only one configuration gets a bucket
        self.assertEqual({c.docker for c in (table, parquet, s3)}, {'PgDuckDB'})
        self.assertEqual([c.uses_object_storage() for c in (table, parquet, s3)], [False, False, True])
        self.assertTrue(s3.object_storage_use().jobs)
        self.assertNotIn('object_storage', experiment.cluster.dockers['PgDuckDB'])
        # the volumes are named by storage configuration and label: all different, short enough for a label
        names = {f'bexhoma-storage-{c.get_storage_configuration()}-{c.storage_label}' for c in (table, parquet, s3)}
        self.assertEqual(len(names), 3)
        self.assertIn('table, parquet, parquet-s3 (-xsrc)', experiment.workload['info'])

    def test_every_source_passes_the_check_of_a_run(self):
        """``process()`` starts with the check of the job names."""
        experiment = self.run_script('run', '-dbms', 'PgDuckDB', '-xsrc', 'table,parquet,parquet-s3', '-nc', '2')
        for config in experiment.configurations:
            config.check_job_name_lengths()

    def test_layouts_and_sources(self):
        experiment = self.run_script('run', '-dbms', 'PgDuckDB', '-xsrc', 'parquet-s3', '-rr', '16Gi')
        self.assertEqual([c.configuration for c in experiment.configurations], ['PgDuckDB-1'])

    def test_refused_sources(self):
        for argv in (('-xsrc', 'csv'), ('-xsrc', ''), ('-dbms', 'PostgreSQL', '-xsrc', 'parquet'),
                     ('-dbms', 'PgDuckDB', 'PostgreSQL', '-xsrc', 'table,parquet-s3')):
            with self.subTest(argv=argv):
                self.assertEqual(self.run_script('run', *argv), 2)

    def test_resolve_data_sources(self):
        self.assertEqual(resolve_data_sources('parquet-s3, table,parquet-s3'), ['parquet-s3', 'table'])
        with self.assertRaisesRegex(ValueError, "'csv'"):
            resolve_data_sources('table,csv')

    def test_storage_label(self):
        self.assertEqual(storage_label(0), 'clickbench-all')
        self.assertEqual(storage_label(0, 'parquet'), 'clickbench-parquet-all')


class RegistryTest(unittest.TestCase):

    def test_registered(self):
        descriptor = registry.descriptor_for_type('clickbench')
        self.assertIs(descriptor.experiment, ClickBenchExperiment)
        self.assertEqual(descriptor.entry_script, 'clickbench.py')
        self.assertTrue(os.path.isfile(os.path.join(_REPO, descriptor.entry_script)))


if __name__ == '__main__':
    unittest.main()
