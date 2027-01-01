"""
CLI entry point for Star Schema Benchmark (SSB) experiments in a Kubernetes cluster.

Generates SSB data on a distributed filesystem (Ceph), loads it into one or more
DBMS with parallel, synchronised loaders, and runs the 13 SSB queries.
Supports the star schema and the denormalized flat table (-xsv), the
constants of the specification and random parameters (-xqv), monitoring,
optional index, constraint and statistics creation, and fixed node assignment.

Authors: Patrick K. Erdelt
Copyright (C) 2026 Patrick K. Erdelt
SPDX-License-Identifier: AGPL-3.0-or-later
See LICENSE for details.
"""
import sys
from bexhoma.experiments.call import remember_call
from bexhoma.cli_args import QUERY_CLIENT_SPLIT_UNUSED, make_base_parser, resolve_scaling_factor, seconds_limit
from bexhoma.benchmarks.ssb.benchmark import SCHEMA_VARIANTS, QUERY_VARIANTS, DIMENSION_VARIANTS, resolve_dimension_folder
from bexhoma.experiments.cli_setup import (active_queries, apply_experiment_settings, client_counts, connect_cluster,
                                           dbmsbenchmarker_parameters, enable_debug_logging, set_aws_nodes)
from bexhoma.experiments.system_builder import build_configuration, entry_parameters, loading_layouts
from bexhoma.system_descriptors import base_system, dbms_choices, dimension_dockers
import logging
import urllib3
import argparse
from bexhoma.benchmarks.ssb.experiment import SsbExperiment


urllib3.disable_warnings()
logging.basicConfig(level=logging.ERROR)


def build_parser() -> argparse.ArgumentParser:
    """Build the argument parser of the entry script."""
    description = """Run the Star Schema Benchmark (SSB) queries against a DBMS in Kubernetes.
    Data is generated on a shared distributed filesystem and loaded in parallel.
    Star schema or flat table, queries with the constants of the specification or random parameters.
    Supports optional index, constraint, and statistics creation; multi-stream query ordering.
    """
    parser = argparse.ArgumentParser(description=description,
                                     parents=[make_base_parser(unused=QUERY_CLIENT_SPLIT_UNUSED)])
    parser.add_argument('mode', help='experiment phase: profile import, run queries, start SUT only, load data, empty tables, or summarize results', choices=['profiling', 'run', 'start', 'load', 'empty', 'summary'])
    parser.add_argument('-dbms', '--dbms', help='one or more DBMS engines to test (default: PostgreSQL, MonetDB, ClickHouse)', choices=dbms_choices('ssb'), default=[], nargs='*')
    parser.add_argument('-xsv',   '--xschema-variant', help='normal: star schema (4 dimensions + lineorder); flat: one denormalized table lineorder_flat, generated as flat files', choices=SCHEMA_VARIANTS, default='normal', dest='schema_variant')
    parser.add_argument('-xdim',  '--xdimensions', help='star schema on a multi-node DBMS (ClickHouseCluster, Citus): replicated = a full copy of each dimension on every node (Citus: reference tables), joins run locally per shard; distributed = dimensions spread over the nodes like lineorder, joined across nodes per query (ignored by single-node DBMS and with -xsv flat)', choices=DIMENSION_VARIANTS, default='replicated', dest='dimensions')
    parser.add_argument('-xqv',   '--xquery-variant', help='spec: the 13 queries with the constants of the SSB specification; random: random parameters that keep the filter factor of each query', choices=QUERY_VARIANTS, default='spec', dest='query_variant')
    parser.add_argument('-xlit',  '--xlimit-import-table', help='import only this table (customer, supplier, part, dates, lineorder or lineorder_flat)', default='', dest='limit_import_table')
    parser.add_argument('-xdt',   '--xdata-transfer', help='also measure data transfer volume per query', action='store_true', default=False, dest='datatransfer')
    parser.add_argument('-xqr',   '--xnum-query-runs', help='number of times to repeat each query', default=1, dest='num_run')
    parser.add_argument('-xmt',   '--xmax-time', help='limit in seconds for all runs of a query together, per connection: the run in progress is stopped and the remaining runs are skipped (-t limits a single run; default 0: no limit)', type=seconds_limit, default=0, dest='max_time')
    parser.add_argument('-xnls',  '--xnum-loading-split', help='number of parallel loader batches (total loaders ÷ this = batch size)', default="1", dest='num_loading_split')
    parser.add_argument('-xii',   '--xinit-indexes', help='create indexes after loading', action='store_true', default=False, dest='init_indexes')
    parser.add_argument('-xic',   '--xinit-constraints', help='add primary-key and foreign-key constraints after loading (star schema only)', action='store_true', default=False, dest='init_constraints')
    parser.add_argument('-xis',   '--xinit-statistics', help='run ANALYZE after loading', action='store_true', default=False, dest='init_statistics')
    parser.add_argument('-xrcp',  '--xrecreate-parameter', help='with -xqv random: draw new random query parameters for each stream', action='store_true', default=False, dest='recreate_parameter')
    parser.add_argument('-xrd',   '--xrecreate-data', help='generate the raw data again although it exists on the shared data volume, e.g. to measure the data generator (-mc); the new files replace the old ones atomically, so a loader of a parallel configuration keeps reading complete files', action='store_true', default=False, dest='recreate_data')
    parser.add_argument('-xshq',  '--xshuffle-queries', help='shuffle query execution order independently per stream', action='store_true', default=False, dest='shuffle_queries')
    parser.add_argument('-xaq',   '--xactive-queries', help='comma-separated 1-based query numbers to run, e.g. 1,4,7 for Q1.1, Q2.1, Q3.1 (all other queries are set inactive in the query config uploaded to the cluster; unset = run all 13 queries)', default='', dest='active_queries')
    parser.add_argument('-xdfe',  '--xduckdb-force-execution', help='run queries on PostgreSQL tables in pg_duckdb\'s DuckDB engine (PgDuckDB only); off by default, so they run in PostgreSQL\'s own executor', action='store_true', default=False, dest='duckdb_force_execution')
    parser.add_argument('-xve',   '--xverbose-explain', help='run and print configured EXPLAIN statements after each benchmark query (requires an \'explain\' key in the DBMS connection\'s JDBC config)', action='store_true', default=False, dest='verbose_explain')
    parser.add_argument('-xse',   '--xstore-explain', help='run configured EXPLAIN statements after the first run of each benchmark query and store the result in the protocol (requires an \'explain\' key in the DBMS connection\'s JDBC config)', action='store_true', default=False, dest='store_explain')
    parser.add_argument('-xrw',   '--xreconnect-wait', help='seconds the benchmarker waits for the DBMS after a broken connection before it connects again (0: no reconnect)', type=int, default=300, dest='reconnect_wait')
    return parser


def _add_configurations(experiment, args: argparse.Namespace, SF: str) -> None:
    """Add the configurations: per way to load and DBMS.

    :param experiment: The experiment.
    :param args: Parsed command line.
    :param SF: Scaling factor of the experiment.
    """
    dockers = experiment.cluster.dockers
    # the reset script of the flat schema variant has a name of its own
    schema_suffix = '' if args.schema_variant == 'normal' else '-flat'
    # the DBMS -xdim applies to
    dimension_dbms = dimension_dockers(dockers, 'ssb')
    # every DBMS that can run SSB (or the ones named by -dbms), as declared in cluster.config,
    # once per way to load it (-nls, -nlp, -nlt)
    for docker, _, pods_total, pods_parallel, loading_parameters in loading_layouts(
            dockers, 'ssb', args, experiment.get_parameter_as_list('num_loading_split'),
            experiment.get_parameter_as_list('num_loading_pods'),
            experiment.get_parameter_as_list('num_loading_threads')):
        config = build_configuration(experiment, docker, 'ssb', args, loading_parameters=loading_parameters,
                                     context={'schema_suffix': schema_suffix})
        config.set_benchmarking_parameters(
            **entry_parameters(dockers, docker, 'ssb', 'benchmarking_parameters', args))
        config.set_loading(parallel=pods_parallel, num_pods=pods_total)
        # -xdim distributed: scripts in <DBMS>/distributed (<DBMS> = its base_system), and a volume of its own
        if docker in dimension_dbms:
            folder = base_system(dockers, docker)
            config.path_experiment_docker = resolve_dimension_folder(
                docker, args.schema_variant, args.dimensions, dimension_dbms, folder)
            if config.path_experiment_docker != folder:
                config.storage_label = f'ssb-distributed-{SF}'


def main() -> None:
    """Run the entry script with the command line in ``sys.argv``."""
    remember_call('ssb')
    parser = build_parser()
    args = parser.parse_args()
    enable_debug_logging(args)
    if int(args.multi_tenant_num) > 0:
        parser.error('SSB does not support multi-tenancy (-mtn) yet')
    list_clients = client_counts(args)
    queries = active_queries(args)
    cluster = connect_cluster(args)
    # summary mode resumes an existing experiment: use its own persisted SF
    # instead of the -sf CLI default (see resolve_scaling_factor docstring)
    SF = resolve_scaling_factor(cluster, args.experiment, str(args.mode), args.scaling_factor)
    experiment = SsbExperiment(cluster=cluster, SF=SF, timeout=int(args.timeout), code=args.experiment,
                               num_experiment_to_apply=int(args.num_config))
    apply_experiment_settings(experiment, args, "30s")
    experiment.set_active_queries(queries)
    experiment.prepare_testbed(vars(args))
    set_aws_nodes(experiment, args, loading='auxiliary', benchmarking='auxiliary')
    # add labels about the use case
    experiment.set_additional_labels(
        usecase="ssb",
        experiment_design="parallel-loading"
    )
    experiment.set_default_loading_parameters(
        SF = SF,
        STORE_RAW_DATA = 1,
        STORE_RAW_DATA_RECREATE = int(args.recreate_data),
        BEXHOMA_SYNCH_LOAD = 1,
        BEXHOMA_SYNCH_GENERATE = 1,
        SSB_SCHEMA_VARIANT = args.schema_variant,
        SSB_TABLE = args.limit_import_table,
    )
    experiment.set_default_benchmarking_parameters(SF=SF, **dbmsbenchmarker_parameters(args))
    _add_configurations(experiment, args, SF)
    experiment.add_benchmark_list(list_clients)
    sys.exit(experiment.process())


if __name__ == '__main__':
    main()
