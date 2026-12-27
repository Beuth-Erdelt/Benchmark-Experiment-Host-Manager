"""
CLI entry point for Hardware (fio/sysbench/sockperf) benchmarks in a Kubernetes cluster.

Runs raw disk I/O (fio), CPU/memory (sysbench), or network latency/throughput
(sockperf) benchmarks against a dedicated SUT container. Unlike every other
entry script, there is no data loading phase and no ``-dbms`` engine choice
beyond the single ``Hardware`` target.

The fio workload flags (``-xfrw``, ``-xfbs``, ``-xfid``, ``-xfe``, ``-xfsy``,
``-xffd``, ``-xfmx``, ``-xfow``), the sockperf workload flags (``-xspm``, ``-xspr``,
``-xsps``, ``-xspp``), and the netperf workload flag (``-xnpp``) each accept
a comma-separated list. Every combination across the lists is run as one more
sequential round against the same SUT, so a parameter sweep (e.g. queue
depth, message rate, or protocol) is expressed as a single invocation
instead of one process per value.

``-xht s3`` measures an object store of the cluster (``-ros``): elbencho runs in the
benchmarker pods against the bucket bexhoma creates for the SUT, which itself is idle.

netperf concurrency (number of parallel TCP_RR/UDP_RR client instances per
pod) is controlled by ``-nbt`` via ``HARDWARE_THREADS``, the same flag that
sets fio's ``numjobs`` and sysbench's ``--threads`` — see
``images/hardware/benchmarker/run_netperf.sh``.

Authors: Patrick K. Erdelt
Copyright (C) 2020 Patrick K. Erdelt
SPDX-License-Identifier: AGPL-3.0-or-later
See LICENSE for details.
"""
import sys
from bexhoma.experiments.call import remember_call
from bexhoma import clusters, configurations
from bexhoma.cli_args import make_base_parser, threads_per_pod_error
import itertools
import logging
import re
import urllib3
import argparse
from bexhoma.benchmarks.hardware.experiment import HardwareExperiment


urllib3.disable_warnings()
logging.basicConfig(level=logging.ERROR)

FIO_RW_CHOICES = {'write', 'read', 'randwrite', 'randread', 'randrw'}
FIO_ENGINE_CHOICES = {'sync', 'libaio', 'io_uring'}
FIO_OVERWRITE_CHOICES = {'0', '1'}
SOCKPERF_MODE_CHOICES = {'pp', 'ul'}
SOCKPERF_PROTOCOL_CHOICES = {'tcp', 'udp'}
NETPERF_PROTOCOL_CHOICES = {'tcp', 'udp'}
S3_SIZE_PATTERN = re.compile(r'[1-9]\d*[KMG]')
#: S3 refuses smaller parts of a multipart upload.
S3_MIN_PARTSIZE = 5 * 1024 ** 2

def _make_parser() -> argparse.ArgumentParser:
    """The command line of the hardware entry script."""
    description = """Run Hardware (fio/sysbench/sockperf/netperf/s3) benchmarks against a SUT in Kubernetes.
    Controls fio workload shape (read/write pattern, block size, queue depth, engine),
    selects sysbench for CPU/memory benchmarking, sockperf for single-connection network
    latency/throughput benchmarking under a controlled send rate, or netperf for
    many-concurrent-connection request/response (TCP_RR/UDP_RR) network benchmarking,
    or s3 for an object store (PUT, GET, HEAD, LIST and DELETE with elbencho).
    """
    parser = argparse.ArgumentParser(description=description, parents=[make_base_parser()])
    parser.add_argument('mode', help='experiment phase: start SUT only, run the benchmark, or summarize results', choices=['run', 'start', 'summary'])
    parser.add_argument('-dbms', '--dbms', help='hardware target(s) to test', choices=['Hardware'], default=[], nargs='*')
    parser.add_argument('-xht',  '--xhardware-type', help='benchmark tool: fio (disk I/O), sysbench (CPU/memory), sockperf (single-connection network latency/throughput), netperf (many-concurrent-connection request/response), or s3 (object storage, with elbencho)', choices=['fio', 'sysbench', 'sockperf', 'netperf', 's3'], default='fio', dest='hardware_type')
    parser.add_argument('-xts',  '--xtest-size', help='fio test file size (e.g. 1G, 64G)', default='1G', dest='hardware_size')
    parser.add_argument('-xtd',  '--xtest-duration', help='fio/sysbench/sockperf run duration in seconds; not for s3, whose rounds end when all objects are done', default=60, type=int, dest='hardware_duration')
    parser.add_argument('-xfrw', '--xfio-rw', help='comma-separated fio I/O patterns to sweep, each in {write, read, randwrite, randread, randrw}', default='randrw', dest='fio_rw')
    parser.add_argument('-xfbs', '--xfio-blocksize', help='comma-separated fio block sizes to sweep (e.g. 4k,64k,1M)', default='8k', dest='fio_bs')
    parser.add_argument('-xfid', '--xfio-iodepth', help='comma-separated fio queue depths to sweep', default='1', dest='fio_iodepth')
    parser.add_argument('-xfe',  '--xfio-engine', help='comma-separated fio ioengines to sweep, each in {sync, libaio, io_uring}', default='sync', dest='fio_engine')
    parser.add_argument('-xfsy', '--xfio-fsync', help='comma-separated fsync intervals to sweep (0 disables fsync); use fsync xor fdatasync, not both', default='0', dest='fio_fsync')
    parser.add_argument('-xffd', '--xfio-fdatasync', help='comma-separated fdatasync intervals to sweep (0 disables fdatasync); use fsync xor fdatasync, not both', default='0', dest='fio_fdatasync')
    parser.add_argument('-xfmx', '--xfio-rwmixread', help='comma-separated read percentages to sweep when -xfrw=randrw', default='50', dest='fio_rwmixread')
    parser.add_argument('-xfow', '--xfio-overwrite', help='comma-separated overwrite modes to sweep, each in {0, 1}: 1 lays out (fully writes) the test file before the timed run, so writes go into allocated blocks like PostgreSQL WAL or existing relation files; 0 writes into a fresh file like table growth during a bulk load', default='0', dest='fio_overwrite')
    parser.add_argument('-xspm', '--xsockperf-mode', help='comma-separated sockperf modes to sweep, each in {pp, ul}', default='ul', dest='sockperf_mode')
    parser.add_argument('-xspr', '--xsockperf-mps', help='comma-separated message rates to sweep (messages/sec); each value is a positive integer or the literal "max"', default='max', dest='sockperf_mps')
    parser.add_argument('-xsps', '--xsockperf-msgsize', help='comma-separated message payload sizes in bytes to sweep', default='64', dest='sockperf_msgsize')
    parser.add_argument('-xspp', '--xsockperf-protocol', help='comma-separated sockperf protocols to sweep, each in {tcp, udp}', default='udp', dest='sockperf_protocol')
    parser.add_argument('-xnpp', '--xnetperf-protocol', help='comma-separated netperf protocols to sweep, each in {tcp, udp} (selects TCP_RR/UDP_RR)', default='tcp', dest='netperf_protocol')
    parser.add_argument('-xs3s', '--xs3-size', help='comma-separated S3 object sizes to sweep (e.g. 4K,1M,64M)', default='1M', dest='s3_size')
    parser.add_argument('-xs3p', '--xs3-partsize', help='comma-separated part sizes to sweep: larger objects are uploaded in parts and read in ranges of this size', default='16M', dest='s3_partsize')
    parser.add_argument('-xs3n', '--xs3-objects', help='comma-separated numbers of S3 objects per thread to sweep', default='16', dest='s3_objects')
    return parser


def _split_choices(parser: argparse.ArgumentParser, value: str, flag: str, choices: set) -> list:
    """Split a comma-separated list of strings; a value not in ``choices`` is a parser error.

    argparse ``choices`` cannot check a comma-separated list.
    """
    values = value.split(",")
    invalid = [v for v in values if v not in choices]
    if invalid:
        parser.error(f"{flag}: invalid choice(s) {invalid}, must be one of {sorted(choices)}")
    return values


def _sweep_axes(parser: argparse.ArgumentParser, args: argparse.Namespace, experiment) -> dict:
    """The values of every sweep axis, checked.

    iodepth/fsync/fdatasync/rwmixread/msgsize are numeric (get_parameter_as_list
    casts to int); rw/blocksize/engine/overwrite, the sockperf mode/protocol and
    the netperf protocol are strings, and mps mixes numbers with the literal "max".

    :return: Axis name -> list of values, in the order of the nested sweep.
    :rtype: dict
    """
    axes = {
        'num_benchmarking_pods': experiment.get_parameter_as_list('num_benchmarking_pods'),
        'num_benchmarking_threads': experiment.get_parameter_as_list('num_benchmarking_threads'),
        'fio_iodepth': experiment.get_parameter_as_list('fio_iodepth'),
        'fio_fsync': experiment.get_parameter_as_list('fio_fsync'),
        'fio_fdatasync': experiment.get_parameter_as_list('fio_fdatasync'),
        'fio_rwmixread': experiment.get_parameter_as_list('fio_rwmixread'),
        'fio_bs': args.fio_bs.split(","),
    }
    axes['fio_rw'] = _split_choices(parser, args.fio_rw, '-xfrw', FIO_RW_CHOICES)
    axes['fio_engine'] = _split_choices(parser, args.fio_engine, '-xfe', FIO_ENGINE_CHOICES)
    # overwrite is a 0/1 flag, split as strings so that an invalid value is a
    # parser error instead of get_parameter_as_list's int() ValueError
    axes['fio_overwrite'] = _split_choices(parser, args.fio_overwrite, '-xfow', FIO_OVERWRITE_CHOICES)
    axes['sockperf_msgsize'] = experiment.get_parameter_as_list('sockperf_msgsize')
    axes['sockperf_mode'] = _split_choices(parser, args.sockperf_mode, '-xspm', SOCKPERF_MODE_CHOICES)
    axes['sockperf_protocol'] = _split_choices(parser, args.sockperf_protocol, '-xspp', SOCKPERF_PROTOCOL_CHOICES)
    axes['sockperf_mps'] = args.sockperf_mps.split(",")
    invalid_sockperf_mps = [value for value in axes['sockperf_mps'] if value != 'max' and not value.isdigit()]
    if invalid_sockperf_mps:
        parser.error(f"-xspr: invalid choice(s) {invalid_sockperf_mps}, must be a positive integer or 'max'")
    axes['netperf_protocol'] = _split_choices(parser, args.netperf_protocol, '-xnpp', NETPERF_PROTOCOL_CHOICES)
    axes.update(_s3_axes(parser, args))
    return axes


def _s3_axes(parser: argparse.ArgumentParser, args: argparse.Namespace) -> dict:
    """The values of the S3 sweep axes, checked; empty for the other tools."""
    if args.hardware_type != 's3':
        return {}
    axes = {'s3_size': args.s3_size.split(','), 's3_partsize': args.s3_partsize.split(','),
            's3_objects': args.s3_objects.split(',')}
    for flag, key in (('-xs3s', 's3_size'), ('-xs3p', 's3_partsize')):
        invalid = [value for value in axes[key] if not S3_SIZE_PATTERN.fullmatch(value)]
        if invalid:
            parser.error(f"{flag}: invalid size(s) {invalid}, must be like 4K, 16M or 1G")
    invalid = [value for value in axes['s3_objects'] if not value.isdigit() or int(value) == 0]
    if invalid:
        parser.error(f"-xs3n: invalid number(s) {invalid}, must be a positive integer")
    for size, partsize in itertools.product(axes['s3_size'], axes['s3_partsize']):
        if _s3_bytes(size) > _s3_bytes(partsize) and _s3_bytes(partsize) < S3_MIN_PARTSIZE:
            parser.error(f"-xs3p: objects of {size} need parts of at least 5M, not {partsize}")
    return axes


def _s3_bytes(size: str) -> int:
    """Bytes of a size like ``16M``."""
    return int(size[:-1]) * 1024 ** (' KMG'.index(size[-1]))


def _s3_rounds(axes: dict) -> list:
    """The S3 parameters of every combination of the S3 axes; one empty set for the other tools."""
    if 's3_size' not in axes:
        return [{}]
    return [dict(HARDWARE_S3_SIZE=size, HARDWARE_S3_PARTSIZE=partsize, HARDWARE_S3_OBJECTS=objects)
            for size, partsize, objects in itertools.product(axes['s3_size'], axes['s3_partsize'], axes['s3_objects'])]


def _new_configuration(experiment):
    """A configuration of the hardware target; it gets a bucket for the S3 benchmark only."""
    config = configurations.default(experiment=experiment, docker='Hardware', alias='Hardware')
    if experiment.args.hardware_type == 's3':
        config.dockertemplate = dict(config.dockertemplate, object_storage={'jobs': True})
    return config


def benchmark_rounds(axes: dict, list_clients: list):
    """Every combination of the sweep axes, as one benchmark round each.

    The combinations come in the order of nested loops over rw, blocksize,
    iodepth, engine, fsync, fdatasync, overwrite, rwmixread, the sockperf
    mode, protocol, message size and rate, the netperf protocol, the S3 object
    size, part size and number of objects, the threads,
    the pods and the executors (the last one changes fastest). rwmixread only
    affects randrw: other patterns run with its first value only.

    -nbt (threads per benchmarking pod) maps to fio's own per-pod numjobs
    concurrency, the same role -nbt plays for YCSB_THREADCOUNT /
    BENCHBASE_TERMINALS / HAMMERDB_VUSERS in the other entry scripts, and
    (via HARDWARE_THREADS) to the number of concurrent netperf TCP_RR/UDP_RR
    client instances run_netperf.sh launches per pod.

    :param axes: Axis name -> values, see :func:`_sweep_axes`.
    :param list_clients: Numbers of benchmarker executors (``-ne``).
    :return: ``(benchmarker pods, parameters)`` per round.
    :rtype: iterator of tuple
    """
    combinations = itertools.product(
        axes['fio_rw'], axes['fio_bs'], axes['fio_iodepth'], axes['fio_engine'], axes['fio_fsync'],
        axes['fio_fdatasync'], axes['fio_overwrite'], axes['fio_rwmixread'],
        axes['sockperf_mode'], axes['sockperf_protocol'], axes['sockperf_msgsize'], axes['sockperf_mps'],
        axes['netperf_protocol'], _s3_rounds(axes),
        axes['num_benchmarking_threads'], axes['num_benchmarking_pods'], list_clients)
    for (fio_rw, fio_bs, fio_iodepth, fio_engine, fio_fsync, fio_fdatasync, fio_overwrite, fio_rwmixread,
         sockperf_mode, sockperf_protocol, sockperf_msgsize, sockperf_mps, netperf_protocol,
         s3_parameters, benchmarking_threads, benchmarking_pods, num_executor) in combinations:
        if fio_rw != 'randrw' and fio_rwmixread != axes['fio_rwmixread'][0]:
            continue
        benchmarking_threads_per_pod = int(benchmarking_threads / benchmarking_pods)
        yield num_executor * benchmarking_pods, dict(
            HARDWARE_FIO_RW=fio_rw,
            HARDWARE_FIO_BS=fio_bs,
            HARDWARE_FIO_IODEPTH=str(fio_iodepth),
            HARDWARE_FIO_ENGINE=fio_engine,
            HARDWARE_FIO_FSYNC=str(fio_fsync),
            HARDWARE_FIO_FDATASYNC=str(fio_fdatasync),
            HARDWARE_FIO_OVERWRITE=fio_overwrite,
            HARDWARE_FIO_RWMIXREAD=str(fio_rwmixread),
            HARDWARE_FIO_NUMJOBS=str(benchmarking_threads_per_pod),
            # HARDWARE_THREADS is sysbench's own thread count (--threads) and
            # netperf's concurrent-instance count; not read by run_fio.sh
            HARDWARE_THREADS=str(benchmarking_threads_per_pod),
            # HARDWARE_SOCKPERF_*/HARDWARE_NETPERF_* are only read by
            # run_sockperf.sh/run_netperf.sh; harmless for fio/sysbench rounds,
            # same convention as HARDWARE_FIO_*/HARDWARE_THREADS
            HARDWARE_SOCKPERF_MODE=sockperf_mode,
            HARDWARE_SOCKPERF_PROTOCOL=sockperf_protocol,
            HARDWARE_SOCKPERF_MSGSIZE=str(sockperf_msgsize),
            HARDWARE_SOCKPERF_MPS=str(sockperf_mps),
            HARDWARE_NETPERF_PROTOCOL=netperf_protocol,
            **s3_parameters,
        )


def _add_rounds(config, axes: dict, list_clients: list, tenant_parameters: dict) -> None:
    """Add every round of the sweep to a configuration.

    :param tenant_parameters: Parameters of a container tenant, added to every round.
    """
    executor_list = []
    for executors, parameters in benchmark_rounds(axes, list_clients):
        executor_list.append(executors)
        config.add_benchmarking_parameters(**parameters, **tenant_parameters)
    config.add_benchmark_list(executor_list)


def _add_configurations(experiment, axes: dict, list_clients: list) -> None:
    """Add the hardware target: one configuration, or one per container tenant."""
    if experiment.tenant_per == 'container':
        # One SutConfiguration (one SUT pod) per tenant, all sharing the
        # same -rc/-lc/-rnn snapshot (set on experiment.resources before
        # this loop runs), so -mtn N pins N independent, identically
        # CPU-limited SUT pods onto the same node for co-located
        # noisy-neighbor testing. BEXHOMA_TENANT_BY=container makes every
        # tenant's benchmarker pod wait on the shared
        # bexhoma-benchmarker-podcount-exp-<code> counter (see
        # experiments/base.py work_benchmark_list()), so all tenants'
        # sysbench/fio runs start at the same synchronized instant instead
        # of drifting apart with each pod's own scheduling/startup jitter.
        for tenant in range(experiment.num_tenants):
            config = _new_configuration(experiment)
            # PVC name mirrors the tenant naming used by benchbase.py/ycsb.py
            # ('{docker}-{tenant}-{num_tenants}'), so each tenant's SUT gets
            # its own volume instead of colliding on the shared 'hardware' one.
            config.set_storage(storageConfiguration=f'hardware-{tenant}-{config.num_tenants}')
            _add_rounds(config, axes, list_clients, dict(
                BEXHOMA_TENANT_BY=config.tenant_per,
                BEXHOMA_TENANT_NUM=config.num_tenants,
                BEXHOMA_TENANT_ID=tenant,
            ))
        return
    config = _new_configuration(experiment)
    # storageClassName follows -rst as usual (defaults to None — no PVC,
    # /database lives in the SUT container's own ephemeral storage; see
    # images/hardware/sut/Dockerfile, which bakes the directory in so it
    # exists either way). Pass -rst explicitly to benchmark real PVC-backed
    # storage instead.
    config.set_storage(storageConfiguration='hardware')
    _add_rounds(config, axes, list_clients, {})


def main() -> None:
    """Run the entry script with the command line in ``sys.argv``."""
    remember_call('hardware')
    parser = _make_parser()
    args = parser.parse_args()
    # sockperf runs one client per pod and ignores the thread count
    if args.hardware_type != 'sockperf':
        reason = threads_per_pod_error(args.num_benchmarking_threads, args.num_benchmarking_pods, '-nbt', '-nbp')
        if reason:
            parser.error(reason)
    if args.debug:
        logging.basicConfig(level=logging.DEBUG)
        logger_bexhoma = logging.getLogger('bexhoma')
        logger_bexhoma.setLevel(logging.DEBUG)
    command_args = vars(args)
    timeout = int(args.timeout)
    num_experiment_to_apply = int(args.num_config)
    # configure number of parallel benchmarker pods per config
    list_clients = [int(x) for x in args.num_query_executors.split(",") if len(x) > 0]
    if args.aws:
        cluster = clusters.AWS(context=args.context)
    else:
        cluster = clusters.Kubernetes(context=args.context)
    if args.max_sut is not None:
        cluster.max_sut = int(args.max_sut)
    # start with old experiment?
    code = args.experiment
    experiment = HardwareExperiment(cluster=cluster, timeout=timeout, code=code,
                                    num_experiment_to_apply=num_experiment_to_apply)
    if args.max_sut_experiment is not None:
        experiment.max_sut = int(args.max_sut_experiment)
    experiment.prometheus_interval = "10s"
    experiment.prometheus_timeout = "10s"
    experiment.prepare_testbed(command_args)
    axes = _sweep_axes(parser, args, experiment)
    hardware_type = args.hardware_type
    # add labels about the use case
    experiment.set_additional_labels(
        usecase="hardware",
        hardware_type=hardware_type,
    )
    experiment.set_default_benchmarking_parameters(
        HARDWARE_TYPE=hardware_type,
        HARDWARE_TEST_DIR='/database/fio-test',
        HARDWARE_SIZE=str(args.hardware_size),
        HARDWARE_DURATION=str(args.hardware_duration),
    )
    if "Hardware" in args.dbms or len(args.dbms) == 0:
        _add_configurations(experiment, axes, list_clients)
    sys.exit(experiment.process())


if __name__ == '__main__':
    main()
