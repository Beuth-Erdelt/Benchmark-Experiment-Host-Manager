"""
CLI entry point for Benchbase TPC-C benchmarks in a Kubernetes cluster.

Runs TPC-C workloads via Benchbase. Supports optional monitoring and
configurable parameters such as number of warehouses and resource requests.

Authors: Patrick K. Erdelt
Copyright (C) 2023 Patrick K. Erdelt
SPDX-License-Identifier: AGPL-3.0-or-later
See LICENSE for details.
"""
import sys
from bexhoma.experiments.call import remember_call
from bexhoma.cli_args import make_base_parser, resolve_scaling_factor, threads_per_pod_error
from bexhoma.experiments.cli_setup import (apply_experiment_settings, client_counts, connect_cluster,
                                           enable_debug_logging, set_aws_nodes)
from bexhoma.experiments.system_builder import (build_configuration, entry_parameters, pooling_variants,
                                                selected_dockers, argument_error, tenant_ids)
from bexhoma.system_descriptors import benchmark_entry, dbms_choices, expand, storage_prefix
import itertools
import logging
import urllib3
import argparse
from bexhoma.benchmarks.benchbase.experiment import BenchbaseExperiment


urllib3.disable_warnings()
logging.basicConfig(level=logging.ERROR)


def tenant_parameters(experiment, entry: dict, tenant, prefix: str) -> dict:
    """
    What the multi-tenant variants add to a DBMS's configuration in Benchbase.

    The parameter names a DBMS passes to the jobs are its ``tenant_parameters`` in ``cluster.config``;
    the rest (storage name, number of loading pods, script collections) is the same for all DBMS.

    :param experiment: The experiment (``tenant_per``, ``num_tenants``, ``multi_tenant_volume``).
    :param entry: The DBMS's entry for the benchmark.
    :param tenant: The tenant id from :func:`~bexhoma.experiments.system_builder.tenant_ids`, ``None`` without container-tenancy.
    :param prefix: The ``storage_prefix`` of the DBMS.
    :return: ``loading`` and ``benchmarking`` parameters, ``eval`` parameters, ``storage`` (name of the storage),
        ``tenants_per_job`` (loading pods per configuration) and ``experiment`` (scripts) as far as they apply;
        empty for a DBMS without ``multi_tenancy``.
    :rtype: dict
    """
    if not entry.get('multi_tenancy'):
        return {}
    by, number = experiment.tenant_per, experiment.num_tenants
    context = {'tenant_by': by, 'num_tenants': number, 'tenant_id': 0 if tenant is None else tenant}
    declared = entry.get('tenant_parameters') or {}
    result = {
        'loading': expand(declared.get('loading') or {}, context),
        'benchmarking': expand(declared.get('benchmarking') or {}, context),
        'eval': {'TENANT_BY': by, 'TENANT_NUM': number, 'TENANT_VOL': experiment.multi_tenant_volume},
    }
    if tenant is not None:
        result['storage'] = f'{prefix}-{tenant}-{number}'
        result['eval']['TENANT'] = tenant
    else:
        if by:
            result['storage'] = f'{prefix}-{by}-{number}'
        if number > 0:
            result['tenants_per_job'] = number   # every tenant is loaded by the loading pods
        if by == 'schema':
            result['experiment'] = {'script': 'Schema_tenant', 'indexing': 'Checks_tenant'}
    return result


def target_per_pod(target, pods):
    """
    Split a throughput target over the benchmarking pods.

    A target of 0 stays 0 and means unlimited (patched in benchmarker.sh).
    A positive target never rounds down to 0, so it never becomes unlimited by accident.

    :param target: Total target in requests per second.
    :param pods: Number of benchmarking pods.
    :return: Target per pod.
    """
    if target <= 0:
        return 0
    return max(1, int(target/pods))


def _check_loading_threads(parser: argparse.ArgumentParser, args: argparse.Namespace) -> None:
    """Refuse ``-nlt`` values that are not integers of at least 0, or that do not split over ``-nlp``.

    :param parser: The parser, to report the error.
    :param args: The parsed arguments.
    """
    loading_values = [value for value in str(args.num_loading_threads).split(',') if value]
    if not all(value.isdigit() for value in loading_values):
        parser.error(f"-nlt {args.num_loading_threads} must be comma-separated integers of at least 0 "
                     f"(0 = one loader thread per processor)")
    # the loading split only for thread counts of 1 or more (0 = one per processor)
    if all(int(value) > 0 for value in loading_values):
        reason = threads_per_pod_error(args.num_loading_threads, args.num_loading_pods, '-nlt', '-nlp')
        if reason:
            parser.error(reason)


def _add_rounds(config, benchmarking_parameters: dict, tenant_benchmarking: dict, target_base: int,
                target_factors: list, threads: list, pods: list, list_clients: list) -> None:
    """Add one benchmark round per target factor, thread count, pod count and client count.

    :param config: The configuration.
    :param benchmarking_parameters: Benchmarking parameters of the DBMS entry.
    :param tenant_benchmarking: Benchmarking parameters of the tenant.
    :param target_base: Base ops-per-second target (``-xtb``).
    :param target_factors: Multipliers of the target (``-xnbf``).
    :param threads: Benchmarking threads in all (``-nbt``).
    :param pods: Benchmarking pods (``-nbp``).
    :param list_clients: Client counts (``-ne``).
    """
    executor_list = []
    for factor_benchmarking in target_factors:
        benchmarking_target = target_base*factor_benchmarking
        for benchmarking_threads in threads:
            for benchmarking_pods in pods:
                for num_executor in list_clients:
                    benchmarking_pods_scaled = num_executor*benchmarking_pods
                    benchmarking_threads_per_pod = int(benchmarking_threads/benchmarking_pods)
                    benchmarking_target_per_pod = target_per_pod(benchmarking_target, benchmarking_pods)
                    executor_list.append(benchmarking_pods_scaled)
                    config.add_benchmarking_parameters(
                        **benchmarking_parameters,
                        BENCHBASE_TARGET = benchmarking_target_per_pod,
                        BENCHBASE_TERMINALS = benchmarking_threads_per_pod,
                        **tenant_benchmarking,
                        )
    config.add_benchmark_list(executor_list)


def build_parser() -> argparse.ArgumentParser:
    """Build the argument parser of the entry script."""
    description = """Run Benchbase benchmarks (TPC-C, YCSB, Twitter, CH-Benchmark) against a DBMS in Kubernetes.
    Controls loading concurrency, benchmarking throughput targets, optional connection pooling, and resource allocation.
    """
    parser = argparse.ArgumentParser(description=description, parents=[make_base_parser()])
    parser.add_argument('mode', help='experiment phase: start SUT only, load data, run the full benchmark, or summarize results', choices=['run', 'start', 'load', 'summary'])
    parser.add_argument('-dbms', '--dbms', help='one or more DBMS engines to test', choices=dbms_choices('benchbase'), default=[], nargs='*')
    parser.add_argument('-xnsr',  '--xnum-sut-replicas', help='number of SUT replicas per configuration', default=1, dest='num_sut_replicas')
    parser.add_argument('-xnpd',  '--xnum-pd-nodes', help='number of PD (Placement Driver) nodes, independent of -nw (TiDB only; keep odd)', default=3, dest='num_pd_nodes')
    parser.add_argument('-xntf',  '--xnum-tiflash-nodes', help='number of TiFlash (columnar replica) nodes, 0 = no TiFlash (TiDB only)', default=0, type=int, dest='num_tiflash_nodes')
    parser.add_argument('-xnbf',  '--xnum-benchmarking-target-factors', help='comma-separated multipliers for the benchmarking ops target (target = -xtb × factor)', default="1", dest='num_benchmarking_target_factors')
    parser.add_argument('-xnpp',  '--xnum-pooling-pods', help='comma-separated list of connection-pooler pod counts', default="1", dest='num_pooling_pods')
    parser.add_argument('-xnpi',  '--xnum-pooling-in', help='comma-separated list of max inbound connections per pooler pod', default="", dest='num_pooling_in')
    parser.add_argument('-xnpo',  '--xnum-pooling-out', help='comma-separated list of max outbound connections per pooler pod (to the DBMS)', default="", dest='num_pooling_out')
    parser.add_argument('-xwl',   '--xworkload', help='YCSB workload letter, only used when -xbt ycsb', choices=['a', 'b', 'c', 'd', 'e', 'f', 'c2'], default='a', dest='workload')
    parser.add_argument('-xsd',   '--xscaling-duration', help='benchmark duration in minutes', default=5, dest='scaling_duration')
    parser.add_argument('-xli',   '--xlogging-interval', help='status logging interval in seconds (0 = disabled)', default=0, dest='scaling_logging')
    parser.add_argument('-xkey',  '--extra-keying', help='simulate TPC-C keying and think times between transactions', action='store_true', default=False)
    parser.add_argument('-xconn', '--extra-new-connection', help='open a new database connection for every transaction', action='store_true', default=False)
    parser.add_argument('-xbatch','--extra-batchsize', help='number of rows per INSERT batch during loading', default=128)
    parser.add_argument('-xbt',   '--xbenchmark-type', help='Benchbase benchmark suite to run', default='tpcc', choices=['tpcc', 'twitter', 'chbenchmark', 'ycsb', 'auctionmark', 'epinions', 'hyadapt', 'noop', 'otmetrics', 'resourcestresser', 'seats', 'sibench', 'smallbank', 'tatp', 'voter', 'wikipedia'], dest='benchmark')
    parser.add_argument('-xtb',   '--xtarget-base', help='base ops-per-second target; multiplied by the -xnbf factors, it is the target of all pods (-nbp) together (0 = unlimited)', default="1024", dest='target_base')
    parser.add_argument('-xwu',   '--xwarmup', help='warmup in seconds before the measured benchmark duration (not part of the results; goodput and efficiency are not shown then)', default=0, dest='warmup')
    # -nlt is BenchBase's loaderThreads of the one loader pod; 0 = one thread per processor it sees
    parser.set_defaults(num_worker=1, num_loading_threads="0")
    return parser


def _job_parameters(args: argparse.Namespace) -> dict:
    """Parameters that the loader and the benchmarkers have in common."""
    return dict(
        BENCHBASE_BENCH = args.benchmark,
        BENCHBASE_TIME = int(args.scaling_duration)*60,
        BENCHBASE_WARMUP = int(args.warmup),                        # seconds, not measured
        BENCHBASE_ISOLATION = "TRANSACTION_READ_COMMITTED",
        BENCHBASE_BATCHSIZE = int(args.extra_batchsize),
        BENCHBASE_STATUS_INTERVAL = int(args.scaling_logging)*1000,
        BENCHBASE_KEY_AND_THINK = "true" if args.extra_keying else "false",
    )


def _add_configurations(experiment, args: argparse.Namespace, target_base: int, list_clients: list) -> None:
    """Add the configurations: per number of loading threads, DBMS, pooler setting and container tenant.

    :param experiment: The experiment.
    :param args: Parsed command line.
    :param target_base: Base ops-per-second target (``-xtb``).
    :param list_clients: Client counts (``-ne``).
    """
    dockers = experiment.cluster.dockers
    # what the descriptors of cluster.config need besides the command line
    context = {'newconn': "true" if args.extra_new_connection else "false"}
    # BenchBase loads with a single pod; 0 threads = one per processor
    for loading_threads in experiment.get_parameter_as_list('num_loading_threads'):
        # every DBMS that can run Benchbase (or the ones named by -dbms), as declared in cluster.config
        for docker in selected_dockers(dockers, 'benchbase', args.dbms, args):
            entry = benchmark_entry(dockers, docker, 'benchbase')
            benchmarking_parameters = entry_parameters(
                dockers, docker, 'benchbase', 'benchmarking_parameters', args, context)
            # a DBMS behind a connection pooler gets a configuration per pooler setting,
            # and one in the multi-tenant variants gets one per tenant (container-tenancy)
            for pooling, tenant in itertools.product(
                    pooling_variants(entry, experiment.get_parameter_as_list('num_pooling_pods'),
                                     experiment.get_parameter_as_list('num_pooling_in') or [1],
                                     experiment.get_parameter_as_list('num_pooling_out') or [1]),
                    tenant_ids(experiment, entry)):
                tenants = tenant_parameters(experiment, entry, tenant, storage_prefix(dockers, docker))
                config = build_configuration(
                    experiment, docker, 'benchbase', args,
                    loading_parameters={'BENCHBASE_LOADER_THREADS': int(loading_threads), **tenants.get('loading', {})},
                    storage_configuration=tenants.get('storage'),
                    context=context, pooling=pooling or None)
                pods = tenants.get('tenants_per_job', 1)
                config.set_loading(parallel=pods, num_pods=pods)
                if tenants.get('eval'):
                    config.set_eval_parameters(**tenants['eval'])
                if tenants.get('experiment'):
                    config.set_experiment(**tenants['experiment'])
                _add_rounds(config, benchmarking_parameters, tenants.get('benchmarking', {}), target_base,
                            experiment.get_parameter_as_list('num_benchmarking_target_factors'),
                            experiment.get_parameter_as_list('num_benchmarking_threads'),
                            experiment.get_parameter_as_list('num_benchmarking_pods'), list_clients)


def main() -> None:
    """Run the entry script with the command line in ``sys.argv``."""
    remember_call('benchbase')
    parser = build_parser()
    args = parser.parse_args()
    reason = argument_error('benchbase', args)
    if reason:
        parser.error(reason)
    _check_loading_threads(parser, args)
    enable_debug_logging(args)
    list_clients = client_counts(args)
    parameters = _job_parameters(args)
    target_base = int(args.target_base)
    cluster = connect_cluster(args)
    # summary mode resumes an existing experiment: use its own persisted SF
    # instead of the -sf CLI default (see resolve_scaling_factor docstring)
    SF = resolve_scaling_factor(cluster, args.experiment, str(args.mode), args.scaling_factor)
    experiment = BenchbaseExperiment(cluster=cluster, SF=SF, timeout=int(args.timeout), code=args.experiment,
                                     num_experiment_to_apply=int(args.num_config))
    experiment.set_benchmark_type(args.benchmark)
    apply_experiment_settings(experiment, args, "10s")
    experiment.prepare_testbed(vars(args))
    set_aws_nodes(experiment, args, loading='sut', benchmarking='sut')
    # add labels about the use case
    experiment.set_additional_labels(
        usecase=f"benchbase_{args.benchmark}",
        warehouses=SF,
        )
    experiment.set_default_loading_parameters(SF=SF, **parameters)
    experiment.set_default_benchmarking_parameters(SF=SF, **parameters)
    _add_configurations(experiment, args, target_base, list_clients)
    sys.exit(experiment.process())


if __name__ == '__main__':
    main()
