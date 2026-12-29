"""
CLI entry point for ClickBench experiments in a Kubernetes cluster.

Downloads the ``hits`` data set of ClickBench once to a distributed filesystem
(Ceph), loads it into one or more DBMS and runs the 43 ClickBench queries, each
three times in one stream as upstream. Supports monitoring, a row subset for
tests (-xrows), optional index and statistics creation, and fixed node assignment.

Authors: Patrick K. Erdelt
Copyright (C) 2026 Patrick K. Erdelt
SPDX-License-Identifier: AGPL-3.0-or-later
See LICENSE for details.
"""
import sys
import logging
import argparse

import urllib3

from bexhoma.experiments.call import remember_call
from bexhoma import clusters
from bexhoma.cli_args import QUERY_CLIENT_SPLIT_UNUSED, make_base_parser
from bexhoma.benchmarks.clickbench.benchmark import (QUERY_VARIANTS, DATASET_ROWS, NUM_RUNS, resolve_data_sources,
                                                     storage_label)
from bexhoma.benchmarks.clickbench.experiment import ClickBenchExperiment
from bexhoma.experiments.system_builder import (build_configuration, entry_of, entry_parameters, limit_loading_pods,
                                                loading_layouts, selected_dockers)
from bexhoma.system_descriptors import DATA_SOURCES, dbms_choices, unsupported_data_source


urllib3.disable_warnings()
logging.basicConfig(level=logging.ERROR)

#: Shared options ClickBench does not read.
UNUSED = {
    **QUERY_CLIENT_SPLIT_UNUSED,
    '-sf': 'ClickBench has one data set (hits, about 100 million rows); use -xrows for a subset',
}


def main() -> None:
    """Run the entry script with the command line in ``sys.argv``."""
    remember_call('clickbench')
    description = """Run the ClickBench queries against a DBMS in Kubernetes.
    The hits data set is downloaded once to a shared distributed filesystem and loaded.
    The 43 queries run in one stream, each three times (run 1 and the hot run of upstream ClickBench).
    """
    parser = argparse.ArgumentParser(description=description, parents=[make_base_parser(unused=UNUSED)])
    parser.add_argument('mode', help='experiment phase: run queries, start SUT only, load data, empty tables, or summarize results', choices=['run', 'start', 'load', 'empty', 'summary'])
    parser.add_argument('-dbms', '--dbms', help='one or more DBMS engines to test (default: the DBMS marked default for ClickBench in cluster.config)', choices=dbms_choices('clickbench'), default=[], nargs='*')
    parser.add_argument('-xqv',   '--xquery-variant', help='fixed: the 43 queries with the constants of upstream ClickBench', choices=QUERY_VARIANTS, default='fixed', dest='query_variant')
    parser.add_argument('-xrows', '--xrows', help=f'load only the first N rows of hits, e.g. for tests (0 = all {DATASET_ROWS:,} rows); a subset gets a database volume of its own', default=0, type=int, dest='rows')
    parser.add_argument('-xsrc', '--xdata-source', help=f'comma-separated list of where the queries read their data from ({", ".join(DATA_SOURCES)}): a table the data is loaded into, a Parquet file on the volume of the SUT, or a Parquet file in its S3 bucket; one configuration per DBMS and source, each with a volume of its own; only for DBMS that declare the source', default='table', dest='data_sources')
    parser.add_argument('-xbatch', '--xbatch', help='rows per load command of a loading pod, each committed on its own, the same for all DBMS (0 = one load command for all rows, as upstream)', default=0, type=int, dest='batch')
    parser.add_argument('-xdt',   '--xdata-transfer', help='also measure data transfer volume per query', action='store_true', default=False, dest='datatransfer')
    parser.add_argument('-xqr',   '--xnum-query-runs', help=f'number of times to run each query (upstream: {NUM_RUNS}; run 1 and the hot run need 3)', default=NUM_RUNS, dest='num_run')
    parser.add_argument('-xii',   '--xinit-indexes', help='create indexes after loading (DBMS that have an index script)', action='store_true', default=False, dest='init_indexes')
    parser.add_argument('-xis',   '--xinit-statistics', help='collect statistics after loading (e.g. ANALYZE)', action='store_true', default=False, dest='init_statistics')
    parser.add_argument('-xrd',   '--xrecreate-data', help='download the data set again although it exists on the shared data volume; the new files replace the old ones atomically', action='store_true', default=False, dest='recreate_data')
    parser.add_argument('-xaq',   '--xactive-queries', help='comma-separated 1-based query numbers to run, e.g. 1,4,7 (all other queries are set inactive; unset = run all 43 queries)', default='', dest='active_queries')
    parser.add_argument('-xve',   '--xverbose-explain', help='run and print configured EXPLAIN statements after each benchmark query (requires an \'explain\' key in the DBMS connection\'s JDBC config)', action='store_true', default=False, dest='verbose_explain')
    parser.add_argument('-xse',   '--xstore-explain', help='run configured EXPLAIN statements after the first run of each benchmark query and store the result in the protocol (requires an \'explain\' key in the DBMS connection\'s JDBC config)', action='store_true', default=False, dest='store_explain')
    parser.add_argument('-xrw',   '--xreconnect-wait', help='seconds the benchmarker waits for the DBMS after a broken connection before it connects again (0: no reconnect)', type=int, default=300, dest='reconnect_wait')
    args = parser.parse_args()
    if args.debug:
        logging.basicConfig(level=logging.DEBUG)
        logging.getLogger('bexhoma').setLevel(logging.DEBUG)
        logging.getLogger('load_data_asynch').setLevel(logging.DEBUG)
    debugging = int(args.debug)
    if int(args.multi_tenant_num) > 0:
        parser.error('ClickBench does not support multi-tenancy (-mtn) yet')
    if args.rows < 0:
        parser.error('-xrows must be 0 (all rows) or positive')
    if args.batch < 0:
        parser.error('-xbatch must be 0 (one load command) or positive')
    try:
        data_sources = resolve_data_sources(args.data_sources)
    except ValueError as error:
        parser.error(f'-xsrc: {error}')
    command_args = vars(args)
    code = args.experiment
    timeout = int(args.timeout)
    num_experiment_to_apply = int(args.num_config)
    list_clients = [int(x) for x in args.num_query_executors.split(",") if len(x) > 0]
    active_queries = [int(x) for x in args.active_queries.split(",") if len(x) > 0] or None
    ##############
    ### set cluster
    ##############
    if args.aws:
        cluster = clusters.AWS(context=args.context)
    else:
        cluster = clusters.Kubernetes(context=args.context)
    if args.max_sut is not None:
        cluster.max_sut = int(args.max_sut)
    unsupported = unsupported_data_source(
        cluster.dockers, 'clickbench', selected_dockers(cluster.dockers, 'clickbench', args.dbms), data_sources)
    if unsupported:
        parser.error(f'-xsrc: {unsupported}')
    ##############
    ### prepare and configure experiment
    ##############
    experiment = ClickBenchExperiment(cluster=cluster, SF='1', timeout=timeout, code=code, num_experiment_to_apply=num_experiment_to_apply)
    if args.max_sut_experiment is not None:
        experiment.max_sut = int(args.max_sut_experiment)
    experiment.prometheus_interval = "30s"
    experiment.prometheus_timeout = "30s"
    experiment.set_active_queries(active_queries)
    experiment.prepare_testbed(command_args)
    num_loading_pods = experiment.get_parameter_as_list('num_loading_pods')
    num_loading_threads = experiment.get_parameter_as_list('num_loading_threads')
    if args.aws:
        experiment.set_nodes(
            sut='sut',
            loading='auxiliary',
            monitoring='auxiliary',
            benchmarking='auxiliary',
        )
    experiment.set_additional_labels(
        usecase="clickbench",
        experiment_design="parallel-loading"
    )
    experiment.set_default_loading_parameters(
        SF='1',
        STORE_RAW_DATA=1,
        STORE_RAW_DATA_RECREATE=int(args.recreate_data),
        BEXHOMA_SYNCH_LOAD=1,
        BEXHOMA_SYNCH_GENERATE=1,
        CLICKBENCH_ROWS=str(args.rows),
        CLICKBENCH_BATCH=str(args.batch),
    )
    experiment.set_default_benchmarking_parameters(
        SF='1',
        DBMSBENCHMARKER_RECREATE_PARAMETER=False,
        DBMSBENCHMARKER_SHUFFLE_QUERIES=False,
        DBMSBENCHMARKER_DEV=debugging,
        DBMSBENCHMARKER_VERBOSE_EXPLAIN=args.verbose_explain,
        DBMSBENCHMARKER_STORE_EXPLAIN=args.store_explain,
        DBMSBENCHMARKER_RECONNECT_WAIT=str(args.reconnect_wait),
    )
    ##############
    ### add configs of dbms to be tested
    ##############
    # every DBMS that can run ClickBench (or the ones named by -dbms), as declared in
    # cluster.config, once per way to load it (-nlp, -nlt) and data source (-xsrc); no loading split (-nls)
    for docker, _, layout_total, layout_parallel, loading_parameters in loading_layouts(
            cluster.dockers, 'clickbench', args, [1], num_loading_pods, num_loading_threads):
        for source in data_sources:
            context = {'data_source': source}
            # a source may tolerate fewer loading pods than the DBMS's table
            pods_total, pods_parallel = limit_loading_pods(
                entry_of(cluster.dockers, docker, 'clickbench', args, context), docker, layout_total, layout_parallel)
            config = build_configuration(
                experiment, docker, 'clickbench', args, context=context,
                loading_parameters={**loading_parameters,
                                    'PODS_TOTAL': str(pods_total), 'PODS_PARALLEL': str(pods_parallel)})
            config.set_benchmarking_parameters(
                **entry_parameters(cluster.dockers, docker, 'clickbench', 'benchmarking_parameters', args, context))
            config.set_loading(parallel=pods_parallel, num_pods=pods_total)
            if data_sources != ['table']:
                # tells the configurations of a DBMS apart in the results
                config.set_eval_parameters(DATA_SOURCE=source)
            # data of another source must not be reused
            config.storage_label = storage_label(args.rows, source)
    ##############
    ### branch for workflows
    ##############
    experiment.add_benchmark_list(list_clients)
    sys.exit(experiment.process())


if __name__ == '__main__':
    main()
