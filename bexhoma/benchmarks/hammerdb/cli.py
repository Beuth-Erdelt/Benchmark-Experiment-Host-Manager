"""
CLI entry point for HammerDB TPC-C benchmarks in a Kubernetes cluster.

Runs TPC-C workloads via HammerDB. Supports optional monitoring and
configurable parameters such as number of warehouses and resource requests.

Authors: Patrick K. Erdelt
Copyright (C) 2023 Patrick K. Erdelt
SPDX-License-Identifier: AGPL-3.0-or-later
See LICENSE for details.
"""
import sys
from bexhoma.experiments.call import remember_call
from bexhoma.cli_args import make_base_parser, resolve_scaling_factor
from bexhoma.experiments.cli_setup import (apply_experiment_settings, client_counts, connect_cluster,
                                           enable_debug_logging, set_aws_nodes)
from bexhoma.experiments.system_builder import build_configuration, entry_parameters, selected_dockers, argument_error
from bexhoma.system_descriptors import dbms_choices
import itertools
import logging
import urllib3
import argparse
from bexhoma.benchmarks.hammerdb.experiment import HammerdbExperiment


urllib3.disable_warnings()
logging.basicConfig(level=logging.ERROR)


def build_parser() -> argparse.ArgumentParser:
    """Build the argument parser of the entry script."""
    description = """Run HammerDB TPC-C benchmarks against a DBMS in Kubernetes.
    Controls loading virtual user count, benchmark duration, ramp-up time, and optional latency profiling.
    """
    parser = argparse.ArgumentParser(description=description, parents=[make_base_parser()])
    parser.add_argument('mode', help='experiment phase: start SUT only, load data, run the full benchmark, or summarize results', choices=['run', 'start', 'load', 'summary'])
    parser.add_argument('-dbms', '--dbms', help='one or more DBMS engines to test', choices=dbms_choices('hammerdb'), default=[], nargs='*')
    parser.add_argument('-xdt',   '--xdata-transfer', help='also measure data transfer volume per query (not just execution time)', action='store_true', default=False, dest='datatransfer')
    parser.add_argument('-xqr',   '--xnum-query-runs', help='number of times to repeat each query', default=1, dest='num_run')
    parser.add_argument('-xrt',   '--xrampup-time', help='ramp-up period in minutes before measurements begin', default=2, dest='num_rampup_time')
    parser.add_argument('-xsd',   '--xscaling-duration', help='benchmark duration in minutes', default=5, dest='scaling_duration')
    parser.add_argument('-xlat',  '--extra-latency', help='record per-transaction latency profile (HammerDB TIMEPROFILE)', action='store_true', default=False)
    parser.add_argument('-xkey',  '--extra-keying', help='simulate TPC-C keying and think times between transactions', action='store_true', default=False)
    return parser


def _job_parameters(args: argparse.Namespace) -> dict:
    """Parameters that the loader and the benchmarkers have in common."""
    return dict(
        HAMMERDB_DURATION = str(args.scaling_duration),
        HAMMERDB_RAMPUP = str(args.num_rampup_time),
        HAMMERDB_KEYANDTHINK = "true" if args.extra_keying else "false",
        HAMMERDB_TIMEPROFILE = "true" if args.extra_latency else "false",
    )


def _add_configurations(experiment, args: argparse.Namespace, list_clients: list) -> None:
    """Add the configurations: per number of loading threads and DBMS, each with its benchmark rounds.

    :param experiment: The experiment.
    :param args: Parsed command line.
    :param list_clients: Client counts (``-ne``).
    """
    dockers = experiment.cluster.dockers
    for loading_threads in experiment.get_parameter_as_list('num_loading_threads'):
        # every DBMS that can run TPC-C (or the ones named by -dbms), as declared in cluster.config
        for docker in selected_dockers(dockers, 'hammerdb', args.dbms, args):
            # HammerDB loads with a single pod
            config = build_configuration(
                experiment, docker, 'hammerdb', args,
                loading_parameters={'HAMMERDB_VUSERS': int(loading_threads)})
            config.set_loading(parallel=1, num_pods=1)
            benchmarking_parameters = entry_parameters(dockers, docker, 'hammerdb', 'benchmarking_parameters', args)
            executor_list = []
            for threads, pods, num_executor in itertools.product(
                    experiment.get_parameter_as_list('num_benchmarking_threads'),
                    experiment.get_parameter_as_list('num_benchmarking_pods'),
                    list_clients):
                pods_scaled = num_executor*pods
                executor_list.append(pods_scaled)
                config.add_benchmarking_parameters(
                    **benchmarking_parameters,
                    HAMMERDB_NUM_VU = str(pods_scaled),
                    HAMMERDB_VUSERS = int(threads/pods),
                    )
            config.add_benchmark_list(executor_list)


def main() -> None:
    """Run the entry script with the command line in ``sys.argv``."""
    remember_call('hammerdb')
    parser = build_parser()
    args = parser.parse_args()
    reason = argument_error('hammerdb', args)
    if reason:
        parser.error(reason)
    enable_debug_logging(args)
    list_clients = client_counts(args)
    parameters = _job_parameters(args)
    cluster = connect_cluster(args)
    # summary mode resumes an existing experiment: use its own persisted SF
    # instead of the -sf CLI default (see resolve_scaling_factor docstring)
    SF = resolve_scaling_factor(cluster, args.experiment, str(args.mode), args.scaling_factor)
    experiment = HammerdbExperiment(cluster=cluster, SF=SF, timeout=int(args.timeout), code=args.experiment,
                                    num_experiment_to_apply=int(args.num_config))
    apply_experiment_settings(experiment, args, "10s")
    experiment.prepare_testbed(vars(args))
    set_aws_nodes(experiment, args, loading='sut', benchmarking='sut')
    # add labels about the use case
    experiment.set_additional_labels(
        usecase="hammerdb_tpcc",
        experiment_design="4",
        warehouses=SF,
        )
    experiment.set_default_loading_parameters(SF=SF, **parameters, HAMMERDB_NUM_VU=1)
    experiment.set_default_benchmarking_parameters(SF=SF, BEXHOMA_SYNCH_LOAD=1, **parameters)
    # -rc/-lc/-rr/-lr/-rst may each carry a comma list: experiment.process()
    # then clones every configuration once per resource cell
    _add_configurations(experiment, args, list_clients)
    sys.exit(experiment.process())


if __name__ == '__main__':
    main()
