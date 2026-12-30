"""
Steps that the entry scripts of all benchmarks share.

Each ``bexhoma/benchmarks/<name>/cli.py`` builds its own parser and its own
configurations. What they do in the same way (debug logging, the numbers of clients
and queries, the cluster, the settings of the experiment) is here.

Authors: Patrick K. Erdelt
Copyright (C) 2020 Patrick K. Erdelt
SPDX-License-Identifier: AGPL-3.0-or-later
See LICENSE for details.
"""
import argparse
import logging

from bexhoma import clusters

#: Loggers that ``-db`` sets to debug: bexhoma and its loader threads.
DEBUG_LOGGERS = ('bexhoma', 'load_data_asynch')


def enable_debug_logging(args: argparse.Namespace) -> None:
    """Log everything of bexhoma and of the loader threads, if ``-db`` is set."""
    if not args.debug:
        return
    logging.basicConfig(level=logging.DEBUG)
    for name in DEBUG_LOGGERS:
        logging.getLogger(name).setLevel(logging.DEBUG)


def split_numbers(value: str) -> list[int]:
    """The integers of a comma-separated list; empty entries are skipped.

    :param value: Like ``1,2,8``.
    :return: The integers, empty for an empty value.
    :raises ValueError: When an entry is not an integer.
    """
    return [int(entry) for entry in value.split(',') if entry]


def client_counts(args: argparse.Namespace) -> list[int]:
    """Numbers of clients per configuration (``-ne``)."""
    return split_numbers(args.num_query_executors)


def active_queries(args: argparse.Namespace) -> list[int] | None:
    """1-based numbers of the queries to run (``-xaq``), ``None`` for all."""
    return split_numbers(args.active_queries) or None


def connect_cluster(args: argparse.Namespace) -> clusters.Kubernetes:
    """The cluster of ``cluster.config`` in the context of ``-cx``, limited to ``-ms`` SUT.

    :param args: Parsed command line.
    :return: :class:`~bexhoma.clusters.AWS` with ``-aws``, :class:`~bexhoma.clusters.Kubernetes` otherwise.
    """
    cluster: clusters.Kubernetes
    if args.aws:
        cluster = clusters.AWS(context=args.context)
    else:
        cluster = clusters.Kubernetes(context=args.context)
    if args.max_sut is not None:
        cluster.max_sut = int(args.max_sut)
    return cluster


def apply_experiment_settings(experiment, args: argparse.Namespace, prometheus_interval: str) -> None:
    """Set the limit of parallel SUT (``-mse``) and the interval of Prometheus, before ``prepare_testbed()``.

    :param experiment: The experiment.
    :param args: Parsed command line.
    :param prometheus_interval: Scrape interval, also used as scrape timeout, like ``30s``.
    """
    if args.max_sut_experiment is not None:
        experiment.max_sut = int(args.max_sut_experiment)
    experiment.prometheus_interval = prometheus_interval
    experiment.prometheus_timeout = prometheus_interval


def set_aws_nodes(experiment, args: argparse.Namespace, loading: str, benchmarking: str) -> None:
    """Assign the components to the node groups, on AWS only (``-aws``).

    :param experiment: The experiment.
    :param args: Parsed command line.
    :param loading: Node group of the loaders, ``sut`` or ``auxiliary``.
    :param benchmarking: Node group of the benchmarkers, ``sut`` or ``auxiliary``.
    """
    if args.aws:
        experiment.set_nodes(sut='sut', loading=loading, monitoring='auxiliary', benchmarking=benchmarking)


def dbmsbenchmarker_parameters(args: argparse.Namespace) -> dict:
    """Parameters of the benchmarker of the query benchmarks (DBMS-Benchmarker).

    A benchmark without random parameters or shuffled queries has no such option; both are off then.
    """
    return dict(
        DBMSBENCHMARKER_RECREATE_PARAMETER=getattr(args, 'recreate_parameter', False),
        DBMSBENCHMARKER_SHUFFLE_QUERIES=getattr(args, 'shuffle_queries', False),
        DBMSBENCHMARKER_DEV=int(args.debug),
        DBMSBENCHMARKER_VERBOSE_EXPLAIN=args.verbose_explain,
        DBMSBENCHMARKER_STORE_EXPLAIN=args.store_explain,
        DBMSBENCHMARKER_RECONNECT_WAIT=str(args.reconnect_wait),
    )
