"""
Base experiment class and general-purpose experiment types.

Provides :class:`DictToObject`, :class:`ExperimentBase` (the core experiment
class plugged into a cluster object to manage the full lifecycle of a bexhoma
experiment), and :class:`ExampleExperiment`. Each experiment folder must
contain a query file and per-DBMS schema subfolders.

Authors: Patrick K. Erdelt
Copyright (C) 2020 Patrick K. Erdelt
SPDX-License-Identifier: AGPL-3.0-or-later
See LICENSE for details.
"""
import logging
import urllib3
from os import makedirs, path
import time
from timeit import default_timer
import os
from datetime import datetime, timedelta, timezone
import re
import pandas as pd
import json
import ast
import copy
import functools
import threading
from collections import Counter
from types import SimpleNamespace
from importlib.metadata import version
from pathlib import Path
import math
from typing import TYPE_CHECKING, Tuple, Optional

from bexhoma import evaluators
from bexhoma import expected_metrics
from bexhoma import missing_metrics
from bexhoma import test_status
from bexhoma.monitoring_math import (counter_total, job_lifetime, min_measurable_window, read_connections,
                                     scoped_job_connections, DEFAULT_SCRAPE_INTERVAL_SECONDS)
from bexhoma.cli_args import split_storage_types, resource_cells, set_cell_storage, resolve_keep_sut, split_worker_nodes, check_tenant_loading_pods
from bexhoma import ddl_parameters
from bexhoma.load_durability import DEFAULT_LEVEL as LOAD_DURABILITY_DEFAULT
from bexhoma import sut_restarts
from bexhoma.tls import TLS_COMPONENT
from bexhoma.metric_fetching import DEFAULT_MAX_PARALLEL_FETCHES, MetricFetchBatch
from bexhoma.parallel_steps import DEFAULT_MAX_PARALLEL_STEPS, OrderedUpload, run_steps
from bexhoma.cluster_calls import CALL_STATS, stored_pods
from bexhoma.configurations.manifest import JobSpec
from bexhoma.loading_idle import (LOADING_IDLE_CPU_CORES, LOADING_IDLE_MINUTES, IdleWatch, cpu_cores_from_result,
                                  loading_cpu_query)

if TYPE_CHECKING:
    from bexhoma.configurations.base import SutConfiguration

urllib3.disable_warnings()
logging.basicConfig(level=logging.ERROR)

__all__ = [
    "DictToObject",
    "parse_set_arg",
    "ExperimentBase",
    "ExampleExperiment",
]


class DictToObject(object):
    """
    Recursively convert a nested dict into an object with attribute access.

    Nested dicts become nested :class:`DictToObject` instances; all other
    values are stored as-is.
    """
    def __init__(self, dictionary):
        def _traverse(key, element):
            if isinstance(element, dict):
                return key, DictToObject(element)
            else:
                return key, element
        objd = dict(_traverse(k, v) for k, v in dictionary.items())
        self.__dict__.update(objd)


SELECTOR_RE = re.compile(
    r'^(?P<kind>deployment|statefulset)\[(?P<workload>[^\]]+)\]'
    r'(@(?P<config>[^.\[\]]+))?'
    r'\.container\[(?P<container>[^\]]+)\]\.(?P<param>[A-Za-z0-9_]+(\.[A-Za-z0-9_]+)?)$',
    re.IGNORECASE
)

#: ``--set`` selector of an ``emptyDir`` volume of a workload (see :func:`parse_set_arg`).
VOLUME_SELECTOR_RE = re.compile(
    r'^(?P<kind>deployment|statefulset)\[(?P<workload>[^\]]+)\]'
    r'(@(?P<config>[^.\[\]]+))?'
    r'\.volume\[(?P<volume>[^\]]+)\]\.(?P<field>[A-Za-z]+)$',
    re.IGNORECASE
)

#: ``emptyDir`` fields ``--set ...volume[V].FIELD`` may change, by lower-case name.
VOLUME_FIELDS = {'sizelimit': 'sizeLimit', 'medium': 'medium'}

#: Values of ``emptyDir.medium``: ``Memory`` (tmpfs) or empty (the node's disk).
VOLUME_MEDIUMS = ('Memory', '')

#: A Kubernetes quantity, e.g. ``64Gi``, ``500M`` or a plain number of bytes.
QUANTITY_RE = re.compile(r'^[0-9]+(\.[0-9]+)?(Ki|Mi|Gi|Ti|Pi|Ei|k|M|G|T|P|E)?$')


#: Divisor to convert the ``--experiment-timeout`` CLI value (minutes) to seconds.
SECONDS_PER_MINUTE = 60

#: Minutes a benchmark round may take from submission until all of its pods
#: have passed the synchronised start (the round pod counter reaching 0).
#: Rounds normally start within seconds; a pod that cannot be scheduled
#: would otherwise leave the others waiting for it forever. The benchmark
#: itself, once started, has no limit.
BENCHMARK_START_TIMEOUT_MINUTES = 15

#: Minutes a loading pod may stay unschedulable (``PodScheduled=False``,
#: reason ``Unschedulable``, e.g. "Too many pods") before its load is aborted.
#: The loaders of a job wait for each other at a barrier, so one pod that is
#: never placed leaves the others waiting forever, also without ``-lt``.
LOADING_UNSCHEDULABLE_TIMEOUT_MINUTES = 15

#: Samples in a row without a CPU value after which the idle check of a load says so.
LOADING_IDLE_UNKNOWN_WARN = 5

#: Container waiting reasons that mean a loading pod cannot pull its image.
IMAGE_PULL_WAITING_REASONS = frozenset({'ErrImagePull', 'ImagePullBackOff'})

#: Wait before the next loop pass after a step of bexhoma itself whose next
#: step needs no change in the cluster (a job ended and deleted, a stuck round
#: skipped, a stopped SUT gone). Every other pass waits the full interval.
FOLLOW_UP_WAIT_SECONDS = 0

#: Follow-up waits in a row before the loop waits the full interval again, so
#: a state that does not resolve never turns into a tight loop.
MAX_FOLLOW_UP_WAITS_IN_A_ROW = 3

class LoopPass:
    """The state of one pass of :meth:`ExperimentBase.work_benchmark_list` over all configurations.

    :param intervals: Seconds until the next pass, as planned so far; a step may shorten it.
    :param pods: Numbers of SUT pods at the start of the pass, see :meth:`ExperimentBase._sut_pod_counts`.
    """

    def __init__(self, intervals: int, pods: dict) -> None:
        self.intervals_wait = intervals
        #: SUT pods running and pending, of this experiment and cluster-wide; counted up by SUTs started in this pass
        self.pods = pods
        #: SUTs started in this pass per DBMS, not seen by the cluster yet
        self.pending_dbms: dict[str, int] = {}
        #: metric fetches of all configurations of this pass run together, in parallel
        self.submit_batch = MetricFetchBatch()
        #: job submissions of this pass, run side by side after the loop (_submit_round())
        self.submissions: list = []
        #: container tenants ready in this pass for their next round: name -> (run, client)
        self.tenants_ready: dict[str, tuple[int, int]] = {}
        #: a benchmark round was submitted in this pass
        self.benchmark_submitted = False

    def count_started_sut(self, config) -> None:
        """Count a SUT started in this pass as pending, for the caps of the configurations after it."""
        self.pods['experiment_pending'] += 1
        self.pods['cluster_pending'] += 1
        if config.max_sut_dbms is not None:
            self.pending_dbms[config.docker] = self.pending_dbms.get(config.docker, 0) + 1

def parse_set_arg(s: str) -> Tuple[dict, str]:
    """
    Parse a single ``--set`` argument of the form ``<selector>=<value>``.

    The selector must match one of:

    * ``deployment[NAME].container[CONTAINER].PARAM``
    * ``statefulset[NAME].container[CONTAINER].PARAM``
    * ``deployment[NAME]@CONFIG.container[CONTAINER].PARAM``
    * ``statefulset[NAME]@CONFIG.container[CONTAINER].PARAM``
    * ``deployment[NAME](@CONFIG).volume[VOLUME].FIELD``
    * ``statefulset[NAME](@CONFIG).volume[VOLUME].FIELD``

    ``PARAM`` may carry one extension prefix, e.g. ``duckdb.max_memory``.

    The ``volume`` form changes an ``emptyDir`` volume of the workload:
    ``FIELD`` is ``sizeLimit`` (a Kubernetes quantity such as ``64Gi``) or
    ``medium`` (``Memory``, or empty for the node's disk).

    The optional ``@CONFIG`` scope restricts the operation to the one
    configuration whose :attr:`~bexhoma.configurations.base.SutConfiguration.configuration`
    equals ``CONFIG`` (see :meth:`~bexhoma.configurations.manifest.ManifestBuilder.patch_dbms_args`).
    Without it, an operation applies to every configuration matching
    ``NAME`` — this is what makes a resource sweep (several configurations
    built from the same docker image, each with its own derived knob
    values) expressible without changing the meaning of any existing,
    unscoped ``--set``.

    :param s: Raw ``--set`` string from the CLI.
    :return: A tuple of (selector_dict, value_str) where selector_dict
             contains keys ``target`` (``container`` or ``volume``), ``kind``,
             ``workload`` and ``config``, plus ``container`` and ``param`` for a
             container or ``volume`` and ``field`` for a volume.
             ``config`` is ``""`` when the selector carries no ``@CONFIG`` scope.
    :rtype: tuple[dict, str]
    :raises ValueError: When the string has no ``=``, the selector does not match,
        or a volume field or value is not allowed.
    """
    if "=" not in s:
        raise ValueError(f"--set expects selector=value (got: {s})")
    selector, value = s.split("=", 1)
    value = value.strip()
    m = SELECTOR_RE.match(selector.strip())
    if m:
        d = m.groupdict()
        d["target"] = "container"
    else:
        m = VOLUME_SELECTOR_RE.match(selector.strip())
        if not m:
            raise ValueError(
                "Invalid selector. Expected e.g. "
                "deployment[bexhoma-deployment-postgres].container[dbms].max_worker_processes, "
                "deployment[bexhoma-deployment-postgres]@PostgreSQL-2.container[dbms].shared_buffers "
                "or deployment[bexhoma-deployment-mysql].volume[mysqltmp].sizeLimit"
            )
        d = m.groupdict()
        d["target"] = "volume"
        field = VOLUME_FIELDS.get(d["field"].lower())
        if field is None:
            raise ValueError(
                f"--set {selector}: a volume field must be one of {', '.join(VOLUME_FIELDS.values())}")
        d["field"] = field
        if field == 'sizeLimit' and not QUANTITY_RE.match(value):
            raise ValueError(f"--set {selector}: sizeLimit must be a quantity such as 64Gi (got: {value!r})")
        if field == 'medium' and value not in VOLUME_MEDIUMS:
            raise ValueError(
                f"--set {selector}: medium must be Memory or empty for the node's disk (got: {value!r})")
    d["kind"] = d["kind"].lower()
    d["config"] = d["config"] or ""
    return d, value


class ExperimentBase():
    """
    Class for defining an experiment.
    Settings are set generally.
    This class should be overloaded to define specific experiments.
    """
    #: Whether ``-rc/-lc/-rr/-lr/-rst`` may carry a comma list for this
    #: experiment, so :meth:`expand_resource_cells` sweeps every DBMS
    #: configuration across them (see :func:`bexhoma.cli_args.resource_cells`).
    supports_storage_sweep = False
    #: Whether schema/database tenancy needs exactly one loader pod per tenant
    #: (``-nlp 1``, counted per tenant) instead of a multiple of ``-mtn`` (see
    #: :func:`bexhoma.cli_args.check_tenant_loading_pods`).
    tenant_loading_one_pod_per_tenant = False

    def __init__(self,
                 cluster,
                 code=None,
                 num_experiment_to_apply = 1,
                 timeout = 7200):
        """
        Construct a new 'experiment' object.

        :param cluster: Cluster object, typically refering to a K8s cluster
        :param code: Unique identifier for the experiment. If none is given, it is created out of current time
        :param num_experiment_to_apply: How many times should the experiment be repeated at every configuration?
        :param timeout: Maximum timeout per query
        """
        self.cluster = cluster                                          # cluster object
        if code is None:
            # Reserve a fresh code by creating its result folder: makedirs without exist_ok
            # is atomic, so two experiments started in the same second never share a code
            # (and with it SUT deployments, job names and the result folder).
            candidate = round(time.time())
            while True:
                try:
                    makedirs(self.cluster.resultfolder+"/"+str(candidate))
                    break
                except FileExistsError:
                    candidate += 1
            self.code = str(candidate)                                  # code of experiment
        else:
            self.code = str(code)                                       # code of experiment
        self.path = self.cluster.resultfolder+"/"+self.code             # path to result folder (read from cluster.config)
        if not path.isdir(self.path):
            makedirs(self.path)
        self.cluster.archive.set_code(self.code)
        self.set_connection_management(
            numProcesses = 1,
            runsPerConnection = 0,
            timeout = timeout,
            singleConnection = True)
        self.components = {                                             # maps component types to required sub-components
            "loader": {
                "datagenerator": True,
                "sensor": True
             },
            "benchmarker": {
                "dbmsbenchmarker": True
            }
        }
        self.pod_dashboard = ""                                         # name of the dashboard pod
        self.num_experiment_to_apply = num_experiment_to_apply          # how many times should the experiment run in a row?
        self.max_sut = None                                             # max number of SUT in the cluster at the same time
        self.max_parallel_fetches = DEFAULT_MAX_PARALLEL_FETCHES        # metrics.py runs at the same time after a loop pass (1 = one by one)
        self.max_parallel_steps = DEFAULT_MAX_PARALLEL_STEPS            # configurations whose job submissions / job ends of a loop pass run at the same time (1 = one by one)
        self._copy_metrics_script = ""                                  # name of the uploaded copy script, see ensure_copy_metrics_script()
        self.keep_sut = False                                          # keep each configuration's last SUT running at the end (-ks/-ss, resolved in prepare_testbed)
        self.load_durability = LOAD_DURABILITY_DEFAULT                 # durability of the DBMS during the load (-xld): durable, relaxed or unsafe
        self.max_experiment_minutes: Optional[int] = None                # abort and remove experiment from cluster after this many minutes; None = no limit
        self.max_loading_minutes: Optional[int] = None                   # abort a configuration that remains in loading after this many minutes; None = no limit
        self.max_loading_idle_minutes: int = LOADING_IDLE_MINUTES        # abort a load whose SUT and loading pods stay idle this long (-lit); 0 = no check
        self.client = 0                                                 # number of client in benchmarking list - for synching between different configs (multi-tenant container-wise)
        self.num_tenants = 0                                            # number of tenants for multi-tenant experiments
        self.tenant_per = ""                                            # granularity of tenancy: 'container', 'schema', etc.
        self.multi_tenant_volume = False                                # True if each tenant gets a dedicated persistent volume
        self.appname = self.cluster.appname                             # app name for namespacing cluster - default is bexhoma
        self.resources = {}                                             # dict of resources infos that will be attached to SUT (like requested CPUs)
        self.ddl_parameters = {}                                        # DDL schema parameter for init scripts (like index type or sharding strategy)
        self.ddl_assignments = {}                                       # DDL parameter values per key from -xddl/-nwr/-nws, a list of several sweeps the key
        self.ddl_keys_given = []                                        # keys given by -xddl: at least one configuration must declare each
        self.data_parameters = {}                                       # other values that define the loaded data (e.g. the insert order of keys), stored as load_<key> labels on volumes
        self.eval_parameters = {}                                       # parameters that will be handed over to dbmsbenchmarker
        self.storage = {}                                               # parameters for persistent storage (like type and size)
        self.nodes = {}                                                 # dict of node infos to guide components (like nodeSelector for SUT)
        self.loading_parameters = {}                                    # dict of parameters for loading component
        self.default_loading_parameters = {}                            # default ENV for all loading components, merged before per-config overrides
        self.sut_parameters = {}                                        # dict of parameters for sut and worker component
        self.loading_patch = ""                                         # YAML to patch manifest for loading component
        self.benchmarking_active = True                                 # Bool, tells if benchmarking is active (False for mode=start and mode=load)
        self.benchmarking_patch = ""                                    # YAML to patch manifest for benchmarking component
        self.benchmarking_parameters = {}                               # dict of parameters for benchmarking component
        self.default_benchmarking_parameters = {}                       # default ENV for all benchmarking components, merged before per-config overrides
        self.jobtemplate_loading = ""                                   # name of YAML manifest for loading component
        self.jobtemplate_benchmarking = ""                              # name of YAML manifest for benchmarking component
        self.query_management = {}                                      # parameters for query.config
        self.additional_labels = dict()                                 # dict of additional labels for components
        self.workload = {}                                              # dict containing workload infos - will be written to query.config
        self.workload['monitoring_components'] = {}                     # dict for infos about which components are monitored
        self.workload['optional_monitoring_components'] = []            # component types whose empty/zero CPU metrics are not a test failure
        self.monitoring_active = True                                   # Bool, tells if monitoring is active
        self.monitor_app_active = True                                  # Bool, tells if application-level metrics are monitored
        self.monitoring_metric_overrides = {}                           # dict of hardware metric key -> active, overriding cluster.config (-mm)
        self.prometheus_interval = "10s"                               # interval for Prometheus to fetch metrics
        self.prometheus_timeout = "10s"                                 # timeout for Prometheus to fetch metrics
        self.loading_active = False                                     # Bool, tells if distributed loading is active (i.e., push instead of pull)
        self.loading_deactivated = False                                # Bool, tells if loading phase should be skipped
        self.num_loading = 0                                            # number of loading pods in parallel
        self.num_loading_pods = 0                                       # number of loading pods in total
        self.resetscript_active = False                                 # Bool, tells if configured reset scripts should run
        self.script = ""                                                # name of the script collection for creating schema
        self.initscript = []                                            # list of scripts for creating schema
        self.indexing = ""                                              # name of the script collection for creating indexes
        self.indexscript = []                                           # list of scripts for creating indexes
        self.volume = ""                                                # volume key used to look up init scripts in cluster config
        self.volumeid = ""                                              # cluster-internal ID of the persistent volume
        self.queryfile = ""                                             # name of the query config file for dbmsbenchmarker
        # command line parameters
        self.args = None                                                # command line parameters as an object
        self.args_dict = dict()                                         # command line parameters as a dict
        self.dbms_args = []                                             # parsed --set selector/value pairs from CLI
        # k8s:
        self.namespace = self.cluster.namespace                         # name of the K8s namespace to use
        self.configurations = []                                        # list of configurations (i.e., dbms to test)
        self.storage_types = [None]                                     # storage class per resource cell, None = ephemeral (set from -rst)
        self.resource_cells = []                                        # one dict per swept resource cell (set from -rc/-lc/-rr/-lr/-rst)
        self.storage_label = ''                                         # label to mark persistent storage with (so that they can be matched to experiment)
        self.experiments_configfolder = 'experiments/'                  # relative path to config folder of experiment ('experiments/<benchmark>')
        self.evaluator = evaluators.LogEvaluator(                               # set evaluator for experiment - default uses base
            code=self.code, path=self.cluster.resultfolder, include_loading=True, include_benchmarking=True)
        self.benchmarks: list = []                                        # ordered Benchmark objects; index+1 = benchmark_index
        self.evaluators: dict = {}                                        # benchmark.name → evaluator instance
        self._test_results: list[tuple[bool, str]] = []                  # collected (passed, label) pairs for show_summary; passed: True/False/None/test_status.WARNING
        self._runtime_test_results: list[tuple[bool, str]] = []          # failures detected before show_summary rebuilds its test list
        self._tests_printed = 0                                          # tests printed by all summaries of this process (never reset)
        self._tests_failed = 0                                           # failed tests among them; non-zero makes process() return 1
        self.exit_code = 0                                               # what process() returned: 1 if a test failed
        self._benchmark_rounds_starting: dict[str, tuple[str, datetime]] = {}  # configuration → (round counter key, submission time) until all round pods started
        self._image_pull_waits_seen: set[str] = set()                    # loading pods already reported as waiting for their image
        self.set_eval_parameters(code = self.code)
    def process(self) -> int:
        """
        Run the experiment according to self.args.mode.

        Dispatches to the appropriate workflow branch (start, load, summary,
        or the default full benchmark run) and prints timing information.

        :return: exit code for the entry script: ``1`` if a test of the summary
            failed, ``0`` otherwise
        :rtype: int
        """
        self.resolve_ddl_parameters()
        self.expand_resource_cells()
        self.check_job_name_lengths()
        if self.args.mode == 'start':
            start = default_timer()
            start_datetime = str(datetime.now())
            print("{:30s}: has code {}".format("Experiment", self.code))
            print("{:30s}: starts at {} ({})".format("Experiment", start_datetime, start))
            print("{:30s}: {}".format("Experiment", self.workload['info']))
            # configure number of clients per config = 0
            list_clients = []
            self.add_benchmark_list(list_clients)
            self.benchmarking_active = False
            # persist workflow_planned before work_benchmark_list() so a crash mid-run
            # (e.g. during cube building on resume) still leaves it in queries.config
            self.store_workflow_results()
            start = default_timer()
            start_datetime = str(datetime.now())
            # run workflow
            self.work_benchmark_list(stop_after_benchmarking=True, stop_after_loading=True, stop_after_starting=True)
            # total time of experiment
            end = default_timer()
            end_datetime = str(datetime.now())
            duration_experiment = end - start
            print("{:30s}: ends at {} ({}) - {:.2f}s total".format("Experiment", end_datetime, end, duration_experiment))
            self.workload['duration'] = math.ceil(duration_experiment)
            self.evaluate_results()
            self.store_workflow_results()
            self._show_summary_or_abort_note()
        elif self.args.mode == 'load':
            start = default_timer()
            start_datetime = str(datetime.now())
            print("{:30s}: has code {}".format("Experiment", self.code))
            print("{:30s}: starts at {} ({})".format("Experiment", start_datetime, start))
            print("{:30s}: {}".format("Experiment", self.workload['info']))
            # configure number of clients per config = 0
            list_clients = []
            self.add_benchmark_list(list_clients)
            self.benchmarking_active = False
            # persist workflow_planned before work_benchmark_list() so a crash mid-run
            # (e.g. during cube building on resume) still leaves it in queries.config
            self.store_workflow_results()
            start = default_timer()
            start_datetime = str(datetime.now())
            # run workflow
            self.work_benchmark_list(stop_after_benchmarking=self.keep_sut, stop_after_loading=True)
            # total time of experiment
            end = default_timer()
            end_datetime = str(datetime.now())
            duration_experiment = end - start
            print("{:30s}: ends at {} ({}) - {:.2f}s total".format("Experiment", end_datetime, end, duration_experiment))
            self.workload['duration'] = math.ceil(duration_experiment)
            self.evaluate_results()
            self.store_workflow_results()
            self._show_summary_or_abort_note()
        elif self.args.mode == 'summary':
            self._show_summary_or_abort_note()
        else:
            # total time of experiment
            start = default_timer()
            start_datetime = str(datetime.now())
            print("{:30s}: has code {}".format("Experiment", self.code))
            print("{:30s}: starts at {} ({})".format("Experiment", start_datetime, start))
            print("{:30s}: {}".format("Experiment", self.workload['info']))
            self.warn_missing_reset_scripts()
            self.notice_missing_post_load_scripts()
            # persist workflow_planned before work_benchmark_list() so a crash mid-run
            # (e.g. during cube building on resume) still leaves it in queries.config
            self.store_workflow_results()
            # run workflow
            self.work_benchmark_list(stop_after_benchmarking=self.keep_sut)
            # total time of experiment
            end = default_timer()
            end_datetime = str(datetime.now())
            duration_experiment = end - start
            print("{:30s}: ends at {} ({}) - {:.2f}s total".format("Experiment", end_datetime, end, duration_experiment))
            self.workload['duration'] = math.ceil(duration_experiment)
            ##################
            self.evaluate_results()
            self.store_workflow_results()
            # zip() skipped: causes OOM (exit code 137) in large experiments
            self._show_summary_or_abort_note()
        self.exit_code = self.tests_outcome()
        return self.exit_code
    def tests_outcome(self) -> int:
        """Print the outcome of all tests printed by this process and return the exit code.

        Every summary prints its tests with :meth:`_print_test_summary`, which
        counts them; a mixed experiment prints one block per benchmark.
        Skipped tests and warnings do not fail.

        :return: ``1`` if a test failed, ``0`` otherwise
        :rtype: int
        """
        failed, printed = getattr(self, '_tests_failed', 0), getattr(self, '_tests_printed', 0)
        if failed:
            print(f"\nTests failed: {failed} of {printed}")
            return 1
        if printed:
            print("\nTest successful!")
        return 0
    def _has_result_files(self) -> bool:
        """Whether the result folder has the files a summary is built from.

        ``queries.config`` and ``connections.config`` are written with the first
        benchmarking round (or at the end of a load-only run); an experiment
        aborted before that (e.g. a load that failed before it ran) has neither.

        :rtype: bool
        """
        return all(os.path.isfile(self.result_filename_local(name))
                   for name in ('queries.config', 'connections.config'))

    #: Result file with the failed tests found while the experiment ran (one reason per entry).
    RUNTIME_FAILURES_FILE = 'bexhoma-runtime-failures.json'

    def _record_runtime_failure(self, reason: str) -> None:
        """Record a failed test found while the experiment ran, once per reason.

        The reasons are also written to :attr:`RUNTIME_FAILURES_FILE` in the result
        folder, so a later ``bexhoma summary`` shows them as well
        (:meth:`runtime_test_results`).

        :param reason: Label of the failed test.
        """
        if (False, reason) in self._runtime_test_results:
            return
        self._runtime_test_results.append((False, reason))
        filename = self._runtime_failures_filename()
        if filename is None:
            # stand-ins without a result folder; the reason is kept in memory
            return
        try:
            reasons = self._read_runtime_failures(filename)
            if reason not in reasons:
                reasons.append(reason)
                tmp_filename = filename + '.tmp'
                with open(tmp_filename, 'w', encoding='utf-8') as handle:
                    json.dump(reasons, handle, indent=2)
                os.replace(tmp_filename, filename)
        except OSError as exc:
            print(f"{'Experiment':30s}: runtime failure not stored in the result folder: {exc}")

    def _runtime_failures_filename(self):
        """Path of :attr:`RUNTIME_FAILURES_FILE`, or ``None`` without an existing result folder.

        :rtype: str | None
        """
        folder = getattr(self, 'path', '')
        if not folder or not os.path.isdir(folder):
            return None
        return self.result_filename_local(self.RUNTIME_FAILURES_FILE)

    @staticmethod
    def _read_runtime_failures(filename: str) -> list:
        """The reasons stored in a :attr:`RUNTIME_FAILURES_FILE`; empty if there is none.

        :param filename: Path of the file.
        :rtype: list[str]
        """
        if not os.path.isfile(filename):
            return []
        try:
            with open(filename, encoding='utf-8') as handle:
                reasons = json.load(handle)
        except (OSError, ValueError):
            return []
        return [str(reason) for reason in reasons] if isinstance(reasons, list) else []

    def runtime_test_results(self) -> list:
        """Failed tests found while the experiment ran: in memory and stored in the result folder.

        A summary built later (``bexhoma summary``) has nothing in memory; the
        stored reasons are its only source. Each reason appears once.

        :return: ``(False, reason)`` pairs.
        :rtype: list[tuple[bool, str]]
        """
        results = list(getattr(self, '_runtime_test_results', []))
        filename = self._runtime_failures_filename()
        for reason in (self._read_runtime_failures(filename) if filename else []):
            if (False, reason) not in results:
                results.append((False, reason))
        return results

    def _record_runtime_gaps(self) -> None:
        """Record what the cluster layer gave up on while the experiment ran as failed tests.

        So far: pod logs that could not be stored (:meth:`bexhoma.cluster.archive.ClusterArchive.store_pod_log`).
        A missing benchmarker log is also caught by ``Results of all benchmarker pods``;
        a missing loader log would otherwise go unnoticed. And kubectl commands
        that had to work and did not (:meth:`bexhoma.cluster.exec.ClusterExec.kubectl_checked`),
        e.g. a ``create`` or a cleanup ``delete``.
        """
        for filename in sorted(set(getattr(getattr(getattr(self, 'cluster', None), 'archive', None), 'logs_not_stored', []) or [])):
            self._record_runtime_failure(f"Pod log stored: {filename}")
        for call in sorted(set(getattr(getattr(self, 'cluster', None), 'calls_failed', []) or [])):
            self._record_runtime_failure(f"Cluster call: {call}")

    def _show_summary_or_abort_note(self) -> None:
        """Print the summary, or a short one when the experiment ended before its first result."""
        self._record_runtime_gaps()
        if self._has_result_files():
            self.show_summary(write_report=getattr(self.args, 'write_report', False))
        else:
            self.show_summary_aborted()

    def show_summary_aborted(self) -> None:
        """Print what is known of an experiment that ended before any result was written.

        The workload and the tests recorded while it ran (e.g. why loading
        failed); there are no connections, loading or benchmarking results.
        """
        print("\n## Show Summary")
        print("\n### Workload\n" + str(self.workload.get('name', '')))
        print("* Code: " + str(self.code))
        if self.workload.get('info'):
            print("* " + self.workload['info'].replace('\n', '\n  * '))
        print("* No results: the experiment ended before its first result was written, see the tests")
        self._test_results = self.runtime_test_results()
        # the logs of the loading scripts and loader pods are in the result folder even then
        connections = [{'name': c.configuration, 'configuration': c.configuration}
                       for c in getattr(self, 'configurations', [])]
        self._show_init_script_checks(connections)
        self._show_loader_pod_checks(connections)
        self._print_test_summary()

    def benchmarking_is_active(self) -> bool:
        """
        Returns True, when this is a benchmarking experiment.
        Returns False in case of mode=start or mode=load.
        In that case, benchmarking phase is skipped and no results are expected.

        :return: Iff there is a benchmarking phase
        """
        if 'benchmarking_active' in self.workload:
            self.benchmarking_active = self.workload['benchmarking_active']
        return self.benchmarking_active
    def loading_is_active(self) -> bool:
        """
        Returns True, when this is an experiment including loading.
        Returns False in case of mode=start.
        In that case, loading and benchmarking phases are skipped and no results are expected.

        :return: Iff there is a benchmarking phase
        """
        if 'loading_active' in self.workload:
            self.loading_deactivated = not self.workload['loading_active']
        return not self.loading_deactivated
    def result_filename_local(self, filename: str) -> str:
        """
        Returns filename including path in result folder.

        :param filename: name of a file in a result folder
        :param posix: iff posix format should be used
        :return: self.path / filename
        """
        return self.result_filename(filename, False)
    def result_filename_remote(self, filename: str, posix: bool = True) -> str:
        """
        Returns filename including path in result folder.

        :param filename: name of a file in a result folder
        :param posix: iff posix format should be used
        :return: self.path / filename
        """
        path = Path(r"/results") / filename
        if posix:
            return path.as_posix()
        else:
            return str(path)
    def result_filename(self, filename: str, posix: bool = True) -> str:
        """
        Returns filename including path in a local result folder.

        :param filename: name of a file in a result folder
        :param posix: iff posix format should be used
        :return: self.path / filename
        """
        path = Path(self.path) / filename
        if posix:
            return path.as_posix()
        else:
            return str(path)
    def upload_experiment_file(self, filename: str) -> str:
        """
        Upload a result file to the dashboard pod.

        :param filename: Name of the file relative to the experiment result folder.
        :return: Output of the upload command, or empty string when no dashboard pod is available.
        """
        if not len(self.pod_dashboard):
            pods = self.cluster.api.get_pods(component='dashboard')
            if len(pods) > 0:
                self.pod_dashboard = pods[0]
            else:
                return ""
        filename_local = self.path+'/.' if not filename else self.path+'/'+filename
        filename_remote = '/results/'+str(self.code)+'/'+filename
        return self.cluster.exec.upload_file(filename_local=filename_local, filename_remote=filename_remote, pod=self.pod_dashboard)
    def upload_experiment_files(self, filenames: list) -> str:
        """
        Upload several result files to the dashboard pod in one go (see ``cluster.exec.upload_files()``).

        :param filenames: Names of files relative to the experiment result folder.
        :return: Output of the upload command, or empty string when no dashboard pod is available.
        """
        filenames = list(dict.fromkeys(filenames))
        if not filenames:
            return ""
        if len(filenames) == 1:
            return self.upload_experiment_file(filenames[0])
        if not len(self.pod_dashboard):
            pods = self.cluster.api.get_pods(component='dashboard')
            if len(pods) > 0:
                self.pod_dashboard = pods[0]
            else:
                return ""
        return self.cluster.exec.upload_files(
            filenames_local=[self.path+'/'+filename for filename in filenames],
            dir_remote='/results/'+str(self.code), pod=self.pod_dashboard)
    def result_files_lock(self) -> threading.RLock:
        """Lock for the result files every connection reads and rewrites.

        ``connections.config``, ``protocol.json`` and ``experiments.config``
        are read, changed and written again by each job submission and job
        end; with several configurations at once (see
        :func:`~bexhoma.parallel_steps.run_steps`) only one may do so at a time.

        :return: The lock of this experiment.
        """
        return self.__dict__.setdefault('_result_files_lock', threading.RLock())
    def upload_result_files(self, filenames: list) -> None:
        """Upload result files that other configurations may rewrite meanwhile.

        Like :meth:`upload_experiment_files`, but uploads requested by several
        threads at the same time are merged and never overtake each other (see
        :class:`~bexhoma.parallel_steps.OrderedUpload`): the pod always ends
        with the newest local version.

        :param filenames: Names of files relative to the experiment result folder.
        """
        with self.result_files_lock():
            uploader = self.__dict__.get('_ordered_upload')
            if uploader is None:
                uploader = self._ordered_upload = OrderedUpload(
                    lambda names: self.upload_experiment_files(names))
        uploader.upload(filenames)
    #: Copies metric CSVs of one connection to another (``MetricsCollector.copy_fetched``).
    #: Shipped as a file, because ``$`` in an inline ``sh -c`` would be expanded by
    #: the local shell on Linux and not on Windows.
    COPY_METRICS_SCRIPT = (
        '#!/bin/sh\n'
        '# usage: bexhoma-copy-metrics.sh FOLDER SOURCE TARGET COMPONENT_TYPE...\n'
        'folder=$1; src=$2; tgt=$3; shift 3\n'
        'cd "$folder" || exit 1\n'
        'for t in "$@"; do\n'
        '  for f in query_${t}_metric_*_${src}.csv; do\n'
        '    [ -f "$f" ] || continue\n'
        '    g="${f%_${src}.csv}_${tgt}.csv"\n'
        '    { echo "$tgt"; tail -n +2 "$f"; } > "$g.tmp" && mv "$g.tmp" "$g"\n'
        '  done\n'
        'done\n'
    )
    def ensure_copy_metrics_script(self) -> str:
        """Write and upload the metrics copy script once per experiment.

        :return: Its filename in the result folder.
        """
        filename = 'bexhoma-copy-metrics.sh'
        if self._copy_metrics_script != filename:
            with open(self.result_filename_local(filename), 'w', newline='\n') as f:
                f.write(self.COPY_METRICS_SCRIPT)
            self.upload_experiment_file(filename)
            self._copy_metrics_script = filename
        return filename
    def download_experiment_file(self, filename: str) -> str:
        """
        Download a result file from the dashboard pod.

        An empty ``filename`` downloads the whole experiment result folder,
        packed into a single archive in the pod (see
        :meth:`bexhoma.cluster.exec.ClusterExec.download_folder`).

        :param filename: Name of the file relative to the experiment result folder.
        :return: Output of the download command, or empty string when no dashboard pod is available.
        """
        if not len(self.pod_dashboard):
            pods = self.cluster.api.get_pods(component='dashboard')
            if len(pods) > 0:
                self.pod_dashboard = pods[0]
            else:
                return ""
        if not filename:
            return self.cluster.exec.download_folder(folder_remote='/results/'+str(self.code), folder_local=self.path, pod=self.pod_dashboard)
        filename_local = self.path+'/'+filename
        filename_remote = '/results/'+str(self.code)+'/'+filename
        return self.cluster.exec.download_file(filename_local=filename_local, filename_remote=filename_remote, pod=self.pod_dashboard)
    def get_parameter_as_list(self,
                              parameter: str) -> list:
        """
        Transform comma separated CLI parameters to list.
        This is for example used to transform num_loading_pods.

        :param parameter: Comma separated list of values
        :return: Python list of values
        """
        if parameter in self.args_dict:
            value = self.args_dict[parameter]
        else:
            return []
        if len(value) > 0:
            values = value.split(",")
            value = [int(entry) for entry in values]
        elif value.isdigit():
            value = list(int(value))
        return value
    def get_parameter_as_list_str(self,
                                  parameter: str) -> list:
        """
        Transform a comma separated CLI parameter into a list of strings,
        without casting entries to int. This is for parameters whose values
        are not numbers, e.g. RAM quantities such as ``32Gi,64Gi``.

        :param parameter: Comma separated list of values
        :return: Python list of string values
        :rtype: list[str]
        """
        if parameter not in self.args_dict:
            return []
        value = self.args_dict[parameter]
        if len(value) == 0:
            return []
        return [entry for entry in value.split(",") if len(entry) > 0]
    def prepare_testbed(self,
                        parameter: dict) -> None:
        """
        Prepares a testbed.
        It takes the CLI arguments as a dict.
        This method for example sets workload['info'].
        It also sets monitoring, storage, components settings, SUT resources and nodes for components.
        It makes sure, dashboard, messagequeue, data dir and result dir are ready.

        The steps run in this order, because each one appends its lines to
        ``workload['info']``.

        :param parameter: Comma separated list of values
        """
        args = self._take_testbed_args(parameter)
        mode = str(parameter['mode'])
        self.set_monitoring_metric_overrides(
            getattr(args, 'monitoring_metrics', None) or {},
            monitoring_enabled=bool(args.monitoring or args.monitoring_cluster),
        )
        # only for dbmsbenchmarker
        num_run = int(args.num_run) if 'num_run' in parameter else 0
        self.workload['num_run'] = num_run
        datatransfer = args.datatransfer if 'datatransfer' in parameter else False
        self._set_resource_cells(args)
        # entry scripts with their own parser may not know -ks
        self.keep_sut = resolve_keep_sut(
            mode, getattr(args, 'keep_sut', 'auto'), getattr(args, 'skip_shutdown', False))
        self._set_load_settings(args)
        self._set_tenancy(args)
        self._start_cluster_components()
        self._set_monitoring(args, num_run, datatransfer)
        self._set_sut_resources(args)
        self._set_node_placement(args)
        self._describe_testbed(args, mode, num_run)
        self.workload['benchmarking_active'] = self.benchmarking_is_active()
        self.workload['loading_active'] = self.loading_is_active()

    def _info(self, text: str) -> None:
        """Append ``text`` to ``workload['info']`` as it is (with its own line break, if any)."""
        self.workload['info'] = self.workload['info'] + text

    def _take_testbed_args(self, parameter: dict) -> SimpleNamespace:
        """Keep the CLI arguments, parse ``--set`` and apply the mode (step of :meth:`prepare_testbed`).

        :param parameter: The CLI arguments as a dict.
        :return: The arguments as a namespace, also kept as :attr:`args`.
        """
        if ('type' not in self.workload) or (len(self.workload['type']) == 0):
            # set default workload type
            self.workload['type'] = 'dbmsbenchmarker'
        args = SimpleNamespace(**parameter)
        self.args = args
        self.args_dict = parameter
        self.dbms_args = []
        if 'sets' in parameter:
            for s in args.sets:
                sel, value = parse_set_arg(s)
                self.dbms_args.append((sel, value))
        mode = str(parameter['mode'])
        if mode == 'load' or mode == 'start':
            self.benchmarking_active = False
        if mode == 'start':
            self.loading_deactivated = True
        return args

    def _set_resource_cells(self, args: SimpleNamespace) -> None:
        """Expand -rc/-lc/-rr/-lr/-rst/-rnw into resource cells and check them (step of :meth:`prepare_testbed`).

        :param args: The CLI arguments.
        :raises ValueError: For a sweep the experiment cannot do, or a storage
            type the cluster does not have.
        """
        self.storage_types = split_storage_types(args.request_storage_type)
        # entry scripts with their own parser may not know -rnw
        worker_nodes = split_worker_nodes(
            getattr(args, 'request_node_worker', None), args.request_node_name)
        # -rc/-lc/-rr/-lr/-rst/-rnw may each carry a comma list; one cell per swept
        # setting, expanded per configuration by expand_resource_cells()
        self.resource_cells = resource_cells(
            request_cpu_list=self.get_parameter_as_list_str('request_cpu') or [str(args.request_cpu)],
            limit_cpu_list=self.get_parameter_as_list_str('limit_cpu') or [str(args.limit_cpu)],
            request_ram_list=self.get_parameter_as_list_str('request_ram') or [str(args.request_ram)],
            limit_ram_list=self.get_parameter_as_list_str('limit_ram') or [str(args.limit_ram)],
            storage_type_list=self.storage_types,
            worker_nodes_list=worker_nodes,
        )
        if len(self.resource_cells) > 1 and not self.supports_storage_sweep:
            raise ValueError(
                f"-rc/-lc/-rr/-lr/-rst/-rnw carry a list, but {type(self).__name__} "
                f"cannot sweep resources across configurations."
            )
        valid_storage_types = self.cluster.get_available_storage_types()
        for storage_type in self.storage_types:
            if storage_type not in valid_storage_types:
                raise ValueError(
                    f"Invalid --request-storage-type {storage_type!r} for cluster context "
                    f"{self.cluster.context!r}. Valid values: {valid_storage_types}."
                )

    def _set_load_settings(self, args: SimpleNamespace) -> None:
        """DDL parameters, reset, load durability and timeouts (step of :meth:`prepare_testbed`).

        :param args: The CLI arguments.
        """
        num_worker_replicas = int(args.num_worker_replicas)
        num_worker_shards = int(args.num_worker_shards)
        # DDL parameters: -nwr/-nws when set, -xddl on top; filled per configuration
        # by resolve_ddl_parameters() for the keys its script folder declares
        xddl = ddl_parameters.parse_assignments(getattr(args, 'ddl_parameters', []))
        self.ddl_keys_given = list(xddl)
        self.ddl_assignments = {
            **{key: [str(value)] for key, value in (('num_worker_replicas', num_worker_replicas),
                                                    ('num_worker_shards', num_worker_shards)) if value > 0},
            **xddl}
        if xddl:
            self._info("\nDDL parameters: {}.".format(
                ", ".join("{}={}".format(key, ",".join(values)) for key, values in xddl.items())))
        self.resetscript_active = args.activate_reset
        # entry scripts with their own parser may not know -xld
        self.load_durability = getattr(args, 'load_durability', LOAD_DURABILITY_DEFAULT)
        self.workload['load_durability'] = self.load_durability
        self._info(f"\nLoad durability is {self.load_durability} (-xld; restored after the load).")
        if args.experiment_timeout is not None:
            self.max_experiment_minutes = int(args.experiment_timeout)
        if args.loading_timeout is not None:
            self.max_loading_minutes = int(args.loading_timeout)
        if getattr(args, 'loading_idle_timeout', None) is not None:
            self.max_loading_idle_minutes = int(args.loading_idle_timeout)

    def _set_tenancy(self, args: SimpleNamespace) -> None:
        """Multi-tenancy (-mtn/-mtb/-mtv) (step of :meth:`prepare_testbed`).

        :param args: The CLI arguments.
        """
        self.num_tenants = int(args.multi_tenant_num)
        self.tenant_per = args.multi_tenant_by
        self.multi_tenant_volume = args.multi_tenant_volume
        self.workload['num_tenants'] = self.num_tenants
        self.workload['tenant_per'] = self.tenant_per
        self.workload['multi_tenant_volume'] = self.multi_tenant_volume
        check_tenant_loading_pods(self.get_parameter_as_list('num_loading_pods'), self.num_tenants, self.tenant_per,
                                  one_pod_per_tenant=self.tenant_loading_one_pod_per_tenant)

    def _start_cluster_components(self) -> None:
        """Make sure data dir, result dir, dashboard and message queue are ready (step of :meth:`prepare_testbed`)."""
        self.cluster.components.start_datadir()
        self.cluster.components.start_resultdir()
        self.cluster.components.start_dashboard()
        self.cluster.components.start_messagequeue()
        self._info(f"\nExperiment uses bexhoma version {version('bexhoma')}.")

    def _set_monitoring(self, args: SimpleNamespace, num_run: int, datatransfer) -> None:
        """System and application metrics (-m/-mc/-ma) (step of :meth:`prepare_testbed`).

        :param args: The CLI arguments.
        :param num_run: Repetitions of each query (DBMSBenchmarker).
        :param datatransfer: Whether result sets are transferred.
        """
        if args.monitoring or args.monitoring_cluster:
            # system metrics always come from a cluster-wide installation;
            # -m and -mc only differ in the components whose metrics are fetched
            self.monitoring_active = True
            self.cluster.monitor_cluster_active = bool(args.monitoring_cluster)
            if num_run > 0:
                self.set_querymanagement_monitoring(numRun=num_run, delay=10, datatransfer=datatransfer)
            self.cluster.components.start_monitoring_cluster()
            if args.monitoring_cluster:
                self._info("\nSystem metrics are monitored by a cluster-wide installation for all components.")
            else:
                self._info("\nSystem metrics are monitored by a cluster-wide installation for the SUT.")
        else:
            # we want to just run the queries
            self.set_querymanagement_quicktest(numRun=num_run, datatransfer=datatransfer)
        self.monitor_app_active = args.monitoring_app
        if args.monitoring_app:
            self._info("\nApplication metrics are monitored by sidecar containers.")
        if self.monitoring_metric_overrides:
            switched = ", ".join(
                f"{key} {'on' if active else 'off'}" for key, active in self.monitoring_metric_overrides.items())
            self._info(f"\nHardware metrics switched for this experiment: {switched}.")

    def _set_sut_resources(self, args: SimpleNamespace) -> None:
        """Resources and storage of the SUT, from the first resource cell (step of :meth:`prepare_testbed`).

        A sweep sets each configuration's resources and class itself; the
        experiment-wide default is the first cell, so it is always valid.

        :param args: The CLI arguments.
        """
        cell = self.resource_cells[0]
        self.set_resources(
            requests={'cpu': cell['cpu'], 'memory': cell['memory'], 'gpu': 0},
            limits={'cpu': cell['cpu_limit'], 'memory': cell['memory_limit']},
            nodeSelector={'cpu': str(args.request_cpu_type), 'gpu': ''},
        )
        # persistent storage
        self.set_storage(
            storageClassName=self.storage_types[0],
            storageSize=args.request_storage_size,
            keep=True
        )
        if len(args.dbms):
            # import is limited to some DBMS
            self._info(f"\nExperiment is limited to DBMS {args.dbms}.")

    def _set_node_placement(self, args: SimpleNamespace) -> None:
        """Pin loading, benchmarking, SUT, workers and pooling to nodes (step of :meth:`prepare_testbed`).

        :param args: The CLI arguments.
        """
        num_loading_pods = self.get_parameter_as_list('num_loading_pods')
        if self.loading_is_active():
            if len(num_loading_pods):
                # import uses several processes in pods
                self._info("\nImport is handled by {} processes (pods).".format(" and ".join(map(str, num_loading_pods))))
            # fix loading
            if args.request_node_loading:
                self.patch_loading(patch=f"""
                spec:
                  template:
                    spec:
                      nodeSelector:
                        kubernetes.io/hostname: {args.request_node_loading}
                """)
                self._info(f"\nLoading is fixed to {args.request_node_loading}.")
        # fix benchmarking
        if args.request_node_benchmarking:
            self.patch_benchmarking(patch=f"""
            spec:
              template:
                spec:
                  nodeSelector:
                    kubernetes.io/hostname: {args.request_node_benchmarking}
            """)
            self._info(f"\nBenchmarking is fixed to {args.request_node_benchmarking}.")
        # fix SUT
        if args.request_node_name:
            self.set_resources(
                nodeSelector={
                    'cpu': str(args.request_cpu_type),
                    'gpu': '',
                    'kubernetes.io/hostname': args.request_node_name
                })
            self._info(f"\nSUT is fixed to {args.request_node_name}.")
        # fix workers (all StatefulSets of the SUT), spread evenly over the nodes
        if self.resource_cells[0]['worker_nodes']:
            self.set_resources(nodes_worker=self.resource_cells[0]['worker_nodes'])
        worker_node_cells = [cell['worker_nodes'] for cell in self.resource_cells if cell['worker_nodes']]
        if len({tuple(nodes) for nodes in worker_node_cells}) == 1:
            self._info("\nWorkers are fixed to {}.".format(", ".join(worker_node_cells[0])))
        elif worker_node_cells:
            self._info("\nWorkers are fixed per configuration: {}.".format(
                "; ".join("{}: {}".format(number, ", ".join(cell['worker_nodes'] or ['not fixed']))
                          for number, cell in enumerate(self.resource_cells, start=1))))
        # fix pooling
        if args.request_node_pooling:
            self.set_resources(
                nodeSelector_pool={
                    'kubernetes.io/hostname': args.request_node_pooling
                })
            self._info(f"\nPooling is fixed to {args.request_node_pooling}.")

    def _describe_testbed(self, args: SimpleNamespace, mode: str, num_run: int) -> None:
        """Describe the rest of the testbed in ``workload['info']`` (step of :meth:`prepare_testbed`).

        :param args: The CLI arguments.
        :param mode: ``run``, ``load`` or ``start``.
        :param num_run: Repetitions of each query (DBMSBenchmarker).
        """
        if num_run > 1:
            self._info(f"\nEach query is repeated {num_run} times.")
        if args.skip_loading:
            self._info("\nLoading is skipped.")
        if len({(cell['cpu'], cell['cpu_limit'], cell['memory'], cell['memory_limit']) for cell in self.resource_cells}) > 1:
            self._info("\nResources are swept across {} configurations per DBMS: {}.".format(
                len(self.resource_cells), "; ".join(
                    "{}: CPU {}/{}, RAM {}/{}".format(
                        number, cell['cpu'], cell['cpu_limit'], cell['memory'], cell['memory_limit'])
                    for number, cell in enumerate(self.resource_cells, start=1))))
        self._describe_storage(args)
        self._describe_jobs(args)
        self._describe_limits(mode)
        self._describe_sut(args)

    def _describe_storage(self, args: SimpleNamespace) -> None:
        """Describe the storage of the SUT in ``workload['info']``.

        :param args: The CLI arguments.
        """
        request_storage_type = self.storage_types[0]
        request_storage_size = args.request_storage_size
        # entry scripts with their own parser may not know -rsrp
        if getattr(args, 'request_storage_remove_per_repetition', False):
            removal = " Persistent storage is removed before every repetition."
        elif args.request_storage_remove:
            removal = " Persistent storage is removed at experiment start."
        else:
            removal = ""
        if len(self.storage_types) > 1:
            self._info("\nStorage is swept across configurations: {}, size {}.".format(
                ", ".join(storage_type or "ephemeral" for storage_type in self.storage_types),
                request_storage_size or "unset") + removal)
        elif request_storage_type and request_storage_size:
            self._info(f"\nDatabase is persisted to disk of type {request_storage_type} and size {request_storage_size}."
                       + removal)
        elif request_storage_size and request_storage_type is None:
            self._info(f"\nDatabase uses ephemeral storage of size {request_storage_size}.")

    def _describe_jobs(self, args: SimpleNamespace) -> None:
        """Describe loading, benchmarking, pooling, tenants and repetitions in ``workload['info']``.

        :param args: The CLI arguments.
        """
        if self.loading_is_active():
            self._info("\nLoading is tested with {} threads, split into {} pods.".format(
                self.get_parameter_as_list('num_loading_threads'), self.get_parameter_as_list('num_loading_pods')))
        if self.benchmarking_is_active():
            self._info("\nBenchmarking is tested with {} threads, split into {} pods.".format(
                self.get_parameter_as_list('num_benchmarking_threads'),
                self.get_parameter_as_list('num_benchmarking_pods')))
        num_pooling_pods = self.get_parameter_as_list('num_pooling_pods')
        num_pooling_in = self.get_parameter_as_list('num_pooling_in')
        num_pooling_out = self.get_parameter_as_list('num_pooling_out')
        if len(num_pooling_pods) > 0 and len(num_pooling_in) > 0 and len(num_pooling_out) > 0:
            self._info(f"\nPooling is done with {num_pooling_pods} pods having {num_pooling_in} inbound and "
                       f"{num_pooling_out} outbound connections in total.")
        if self.benchmarking_is_active():
            self._info(f"\nBenchmarking is run as {self._list_clients(args)} times the number of benchmarking pods.")
        if self.num_tenants > 0:
            self._info(f"\nNumber of tenants is {self.num_tenants}, one {self.tenant_per} per tenant.")
            if self.multi_tenant_volume:
                self._info(" Each tenant has a dedicated volume.")
        num_experiment_to_apply = int(args.num_config)
        if num_experiment_to_apply > 1:
            self._info(f"\nExperiment is run {num_experiment_to_apply} times.")
        else:
            self._info("\nExperiment is run once.")

    @staticmethod
    def _list_clients(args: SimpleNamespace) -> list:
        """The client counts of ``-ne``, as integers."""
        return [int(x) for x in args.num_query_executors.split(",") if len(x) > 0]

    def _describe_limits(self, mode: str) -> None:
        """Describe the limits of the experiment and what stays running in ``workload['info']``.

        :param mode: ``run``, ``load`` or ``start``.
        """
        if self.max_sut is not None:
            self._info(f"\nMaximum DBMS per experiment is {self.max_sut}.")
        if self.cluster.max_sut is not None:
            self._info(f"\nMaximum DBMS across the whole cluster is {self.cluster.max_sut}.")
        if self.max_experiment_minutes is not None:
            self._info(f"\nExperiment is aborted and removed from the cluster after {self.max_experiment_minutes} minutes.")
        if self.max_loading_minutes is not None:
            self._info(f"\nEach configuration has a loading timeout of {self.max_loading_minutes} minutes; "
                       "diagnostics are captured before teardown.")
        if self.max_loading_idle_minutes > 0 and self.monitoring_active:
            self._info(f"\nLoading of a configuration is aborted when its SUT and loading pods stay idle "
                       f"(below {LOADING_IDLE_CPU_CORES} CPUs) for {self.max_loading_idle_minutes} minutes.")
        elif self.max_loading_idle_minutes > 0:
            self._info("\nLoading is not checked for idleness: that needs monitoring (-m or -mc).")
        if self.keep_sut:
            self._info("\nThe SUT of each configuration's last repetition is kept running after the experiment "
                       "finishes, unless another configuration waits for its slot.")
        elif mode == 'load':
            self._info("\nSUT pods are stopped after loading.")

    def _describe_sut(self, args: SimpleNamespace) -> None:
        """Describe deployment overrides, workers and the SUT's resources in ``workload['info']``.

        :param args: The CLI arguments.
        """
        if len(self.dbms_args) > 0:
            self._info(f"\nDeployment parameter overrides: {self.dbms_args}.")
        num_worker = int(args.num_worker)
        if num_worker > 0:
            self._info(f"\nDistributed DBMS uses {num_worker} worker nodes, {int(args.num_worker_replicas)} replicas "
                       f"and {int(args.num_worker_shards)} shards per node.")
        cell = self.resource_cells[0]
        self._info(f"\nSUT requests {cell['cpu']} CPU and {cell['memory']} RAM.")
        if cell['cpu_limit'] != '0':
            self._info(f" CPU limit is {cell['cpu_limit']}.")
        if cell['memory_limit'] != '0':
            self._info(f" RAM limit is {cell['memory_limit']}.")
        if str(args.request_cpu_type):
            self._info(f"\nSUT node must carry label cpu={args.request_cpu_type}.")
        if str(args.request_gpu_type):
            self._info(f"\nSUT requests {args.request_gpu} GPU(s) on a node labeled gpu={args.request_gpu_type}.")
    def generate_port_forward(self, service: str) -> str:
        """
        Generate a ``kubectl port-forward`` command string for a given service.

        :param service: Name of the Kubernetes service to forward.
        :return: Shell command string that forwards the service's ``port-dbms``
            to the context's local ``port``.
        """
        context = self.cluster.context
        port = self.cluster.port
        forward = ['kubectl', f'--context {context}', 'port-forward', 'service/'+service, f"{port}:port-dbms"]
        command = " ".join(forward)
        #print("{:30s}: {}".format(configuration, command))
        return command
    def get_dashboard_pod(self,
                          pod_dashboard: str = '') -> str:
        """
        Get name of dashboard pod.
        This also checks the status. Waits until available.
        If name of dashboard pod is known: do nothing

        :param pod_dashboard: Optional name of dashboard pod
        """
        self.cluster.logger.debug('testbed.get_dashboard_pod()')
        # download results
        if len(pod_dashboard) == 0:
            pod_dashboard = self.cluster.components.get_dashboard_pod_name(component='dashboard')
            if len(pod_dashboard) > 0:
                #pod_dashboard = pods[0]
                status = self.cluster.api.get_pod_status(pod_dashboard)
                self.cluster.logger.debug(pod_dashboard+status)
                while status != "Running":
                    self.wait(10)
                    status = self.cluster.api.get_pod_status(pod_dashboard)
                    self.cluster.logger.debug(pod_dashboard+status)
        return pod_dashboard
    def wait(self,
             sec: int,
             silent: bool = False) -> None:
        """
        Wait for a given number of seconds, optionally without printing.

        :param sec: Number of seconds to wait.
        :param silent: If True, suppress output during the wait.
        """
        #+print("Waiting "+str(sec)+"s...", end="", flush=True)
        #intervals = int(sec)
        #time.sleep(intervals)
        #print("done")
        if sec > 0:
            return self.cluster.wait(sec, silent)
    def set_queryfile(self,
                      queryfile: str) -> None:
        """
        Set the name of the query config file used by the benchmarker component.

        :param queryfile: Filename of the dbmsbenchmarker query config (e.g. ``queries.config``).
        """
        self.queryfile = queryfile
    def set_experiments_configfolder(self,
                                     experiments_configfolder: str) -> None:
        """
        Set the relative config folder for the experiment type.

        Bexhoma expects subfolders per experiment type (``experiments/<benchmark>``).
        Each subfolder must contain a ``queries.config`` and per-DBMS schema subdirectories.

        :param experiments_configfolder: Relative path to the experiment config folder.
        """
        self.experiments_configfolder = experiments_configfolder
    def set_additional_labels(self,
                              **kwargs) -> None:
        """
        Sets additional labels, that will be put to K8s objects (and ignored otherwise).
        This is for the SUT component.
        Can be overwritten by configuration.

        :param kwargs: Dict of labels, example 'SF' => 100
        """
        self.additional_labels = {**self.additional_labels, **kwargs}
    def set_workload(self,
                     **kwargs) -> None:
        """
        Sets mata data about the experiment, for example name and description.

        :param kwargs: Dict of meta data, example 'name' => 'My Benchmark'
        """
        self.workload = {**self.workload, **kwargs}
    def set_query_management(self,
                             **kwargs) -> None:
        """
        Sets query management data for the experiment.
        This is for the benchmarker component (dbmsbenchmarker).

        :param kwargs: Dict of meta data, example 'numRun' => 3
        """
        self.query_management = kwargs
    # the following can be overwritten by configuration
    def set_connection_management(self,
                                  **kwargs) -> None:
        """
        Sets connection management data for the experiment.
        This is for the benchmarker component (dbmsbenchmarker).
        Can be overwritten by configuration.

        :param kwargs: Dict of meta data, example 'timout' => 60
        """
        self.connection_management = kwargs
    def set_resources(self,
                      **kwargs) -> None:
        """
        Sets resources for the experiment.
        This is for the SUT component.
        Can be overwritten by experiment and configuration.

        :param kwargs: Dict of meta data, example 'requests' => {'cpu' => 4}
        """
        self.resources = {**self.resources, **kwargs}
    def set_ddl_parameters(self,
                           **kwargs) -> None:
        """
        Sets DDL parameters for the experiments.
        This substitutes placeholders in DDL script.
        Can be overwritten by configuration.

        :param kwargs: Dict of meta data, example 'index' => 'btree'
        """
        self.ddl_parameters = kwargs
    def set_eval_parameters(self,
                            **kwargs) -> None:
        """
        Sets some arbitrary parameters that are supposed to be handed over to the benchmarker component.
        These are for evaluation purposes only.
        Can be overwritten by configuration.

        :param kwargs: Dict of meta data, example 'type' => 'noindex'
        """
        self.eval_parameters = kwargs
    def set_storage(self,
                    **kwargs) -> None:
        """
        Sets parameters for the storage that might be attached to components.
        This is in particular for the database of dbms under test.
        Example:

        `storageClassName = 'ssd',
        storageSize = '100Gi',
        keep = False`

        Can be overwritten by configuration.

        :param kwargs: Dict of meta data, example 'storageSize' => '100Gi'
        """
        self.storage = kwargs
    def set_nodes(self,
                  **kwargs) -> None:
        """
        Sets parameters for nodes for the components of an experiment.
        Will be used for nodeSelector.
        Example:

        sut = 'sut',
        loading = 'auxiliary',
        monitoring = 'auxiliary',
        benchmarking = 'auxiliary',

        Can be overwritten by configuration.

        :param kwargs: Dict of node infos, example 'sut' => 'sut',
        """
        self.nodes = kwargs
    def set_sut_parameters(self,
                               **kwargs) -> None:
        """
        Sets ENV for sut and worker components.
        Can be overwritten by configuration.

        :param kwargs: Dict of meta data, example 'PARALLEL' => '64'
        """
        self.sut_parameters = kwargs
    def set_loading_parameters(self,
                               **kwargs) -> None:
        """
        Sets ENV for loading components.
        Can be overwritten by configuration.

        :param kwargs: Dict of meta data, example 'PARALLEL' => '64'
        """
        self.loading_parameters = kwargs
    def patch_loading(self,
                        patch: str) -> None:
        """
        Patches YAML of loading components.
        Can be overwritten by configuration.

        :param patch: String in YAML format, overwrites basic YAML file content
        """
        self.loading_patch = patch
    def patch_benchmarking(self,
                           patch: str) -> None:
        """
        Patches YAML of loading components.
        Can be set by experiment before creation of configuration.

        :param patch: String in YAML format, overwrites basic YAML file content
        """
        self.benchmarking_patch = patch
    def set_loading(self,
                    parallel: int,
                    num_pods: Optional[int] = None) -> None:
        """
        Sets job parameters for loading components: Number of parallel pods and optionally (if different) total number of pods.
        By default total number of pods is set to number of parallel pods.
        Can be overwritten by configuration.

        :param parallel: Number of parallel pods
        :param num_pods: Optionally (if different) total number of pods
        """
        self.num_loading = int(parallel)
        if num_pods is not None:
            self.num_loading_pods = int(num_pods)
        else:
            self.num_loading_pods = int(parallel)
        # total number at least number of parallel
        if self.num_loading_pods < self.num_loading:
            self.num_loading_pods = self.num_loading
    def set_benchmarking_parameters(self,
                                    **kwargs) -> None:
        """
        Sets ENV for benchmarking components.
        Can be overwritten by configuration.

        :param kwargs: Dict of meta data, example 'PARALLEL' => '64'
        """
        self.benchmarking_parameters = kwargs
    def set_default_loading_parameters(self, **kwargs) -> None:
        """
        Sets experiment-wide default ENV for loading components.

        These defaults are merged into every per-configuration loading parameter
        dict before per-configuration kwargs are applied (per-configuration values win).

        :param kwargs: Default ENV vars shared across all configurations of this experiment.
        """
        self.default_loading_parameters = kwargs
    def set_default_benchmarking_parameters(self, **kwargs) -> None:
        """
        Sets experiment-wide default ENV for benchmarking components.

        These defaults are merged into every per-configuration benchmarking parameter
        dict before per-configuration kwargs are applied (per-configuration values win).

        :param kwargs: Default ENV vars shared across all configurations of this experiment.
        """
        self.default_benchmarking_parameters = kwargs
    def add_configuration(self,
                          configuration: object) -> None:
        """
        Adds a configuration object to the list of configurations of this experiment.
        When a new configuration object is instanciated, an experiment object has to be provided.
        This method is then called automatically.

        :param configuration: Configuration object
        """
        self.configurations.append(configuration)

    def check_job_name_lengths(self) -> None:
        """Refuse configurations whose loading or benchmarker job names are too long.

        Called by :meth:`process` before anything is started, after
        :meth:`expand_resource_cells` has given the clones their names. Mode
        ``start`` and ``summary`` create no jobs, ``load`` only loading jobs.

        :raises ValueError: See :meth:`~bexhoma.configurations.base.SutConfiguration.check_job_name_lengths`.
        """
        mode = getattr(getattr(self, 'args', None), 'mode', None)
        if mode in ('start', 'summary'):
            return
        for config in self.configurations:
            config.check_job_name_lengths(benchmarking=mode != 'load')

    def resolve_ddl_parameters(self) -> None:
        """
        Set every configuration's DDL parameters from its script folder's declarations.

        A folder declares its parameters in ``ddl-parameters.config``
        (:mod:`bexhoma.ddl_parameters`). Each configuration gets the defaults,
        overwritten by the single values of ``-xddl``/``-nwr``/``-nws`` for
        the keys it declares; swept keys (comma lists) are set per clone by
        :meth:`expand_resource_cells`. Keys given by ``-xddl`` are added to
        the evaluation parameters as ``ddl_<key>``. A folder without
        declarations gets no DDL parameters, so its scripts are uploaded
        unchanged. The volume name does not depend on DDL values: a volume
        stores them as labels, and a reused volume's values win
        (:meth:`~bexhoma.configurations.base.SutConfiguration.apply_volume_parameters`).
        Called by :meth:`process` before anything is started; a second call
        does nothing.

        :raises ValueError: For a value a folder does not allow, an ``-xddl``
            key that no configuration declares, or a DDL sweep of a
            configuration with persistent storage (all values would share
            one volume).
        """
        if getattr(self, '_ddl_parameters_resolved', False):
            return
        self._ddl_parameters_resolved = True
        declared = set()
        for config in self.configurations:
            declarations = ddl_parameters.load_declarations(
                self.experiments_configfolder, config.path_experiment_docker)
            config.ddl_declarations = declarations
            given = ddl_parameters.validate(
                declarations,
                {key: values for key, values in self.ddl_assignments.items() if key in declarations},
                config.configuration)
            declared |= set(given)
            if not declarations:
                config.ddl_parameters = {}
                continue
            swept = sorted(key for key, values in given.items() if len(values) > 1)
            if swept and config.use_storage() and not config.use_ramdisk():
                raise ValueError(
                    f"{config.configuration}: -xddl sweeps {', '.join(swept)}, but the configuration has "
                    f"persistent storage (-rst): all values would share one volume. Sweep without -rst, "
                    f"or run one experiment per value")
            # swept keys are set per clone by expand_resource_cells(), with the normalised values
            config.ddl_swept = {key: values for key, values in given.items() if len(values) > 1}
            config.ddl_given = set(given)
            single = {key: values[0] for key, values in given.items() if len(values) == 1}
            config.ddl_parameters = ddl_parameters.resolve(declarations, {**config.ddl_parameters, **single})
            # every combination the configuration will run with, before anything starts
            for combo in ddl_parameters.combinations(config.ddl_swept):
                ddl_parameters.check_requirements(
                    declarations, {**config.ddl_parameters, **combo}, config.configuration)
            config.set_eval_parameters(**{f'ddl_{key}': value for key, value in single.items()
                                          if key in self.ddl_keys_given})
        unknown = [key for key in self.ddl_keys_given if key not in declared]
        if unknown:
            raise ValueError(
                f"-xddl {', '.join(unknown)}: no DBMS of this experiment declares it in "
                f"{ddl_parameters.FILENAME} of its script folder")

    def expand_resource_cells(self) -> None:
        """
        Turn every configuration into one configuration per resource cell and DDL combination.

        Entry scripts build each DBMS once; when ``-rc/-lc/-rr/-lr/-rst``
        carry comma lists (see :func:`bexhoma.cli_args.resource_cells`), this
        clones each configuration per cell, so every DBMS of every workload is
        swept the same way. ``-xddl KEY=V1,V2`` sweeps a DDL parameter: a
        configuration whose folder declares ``KEY`` is cloned per value (per
        combination for several keys), times the resource cells; only
        without persistent storage (see :meth:`resolve_ddl_parameters`).
        Each cell gets its own identity, so cells never share pods or a PVC:

        * name ``{docker}-{cell}`` (``PostgreSQL-1``, ``PostgreSQL-2``, ...)
          when the DBMS has one configuration, ``{configuration}-{cell}`` when
          it has several (e.g. a loading-pods sweep or one per tenant);
        * alias ``{docker}@{cell}`` or ``{configuration}@{cell}`` likewise;
        * storage ``{storageConfiguration}-{cell}`` on the cell's class; the
          volume name gets the class appended when the volume is named
          (``SutConfiguration.get_storage_configuration()``).

        A configuration whose SUT bexhoma does not manage (``resource_sweep``
        false, or a fixed ``sut_service_name``) is kept once with the
        experiment-wide default, the first cell. Called by :meth:`process`;
        a second call does nothing.
        """
        cells = self.resource_cells
        swept = {key: values for key, values in getattr(self, 'ddl_assignments', {}).items() if len(values) > 1}
        if (len(cells) <= 1 and not swept) or getattr(self, '_resource_cells_expanded', False):
            return
        self._resource_cells_expanded = True

        def sweeps(config):
            return config.resource_sweep and not config.sut_service_name

        originals = list(self.configurations)
        per_docker = Counter(config.docker for config in originals if sweeps(config))
        self.configurations = []
        for config in originals:
            # DDL cells: the combinations of the swept keys this folder declares
            # (normalised by resolve_ddl_parameters())
            combos = ddl_parameters.combinations(getattr(config, 'ddl_swept', {}))
            if len(cells) * len(combos) <= 1:
                self.configurations.append(config)
                continue
            if not sweeps(config):
                print(f"{config.configuration:30s}: SUT is not managed by bexhoma, not swept across resources or DDL parameters")
                self.configurations.append(config)
                continue
            base_name = config.docker if per_docker[config.docker] == 1 else config.configuration
            base_storage = config.storage.get('storageConfiguration') or config.configuration
            # clone the untouched original before the first cell changes it;
            # the experiment (and the cluster behind it) stays shared
            pairs = [(resource_number, cell, combo)
                     for resource_number, cell in enumerate(cells, start=1) for combo in combos]
            clones = [config] + [copy.deepcopy(config, memo={id(self): self}) for _ in pairs[1:]]
            for cell_number, ((resource_number, cell, combo), clone) in enumerate(zip(pairs, clones), start=1):
                clone.configuration = f'{base_name}-{cell_number}'
                clone.alias = f'{base_name}@{cell_number}'
                if len(cells) > 1:
                    clone.set_resources(
                        requests = {'cpu': cell['cpu'], 'memory': cell['memory'], 'gpu': 0},
                        limits = {'cpu': cell['cpu_limit'], 'memory': cell['memory_limit']},
                        nodes_worker = cell.get('worker_nodes'),
                        )
                    set_cell_storage(clone, f'{base_storage}-{resource_number}', cell)
                if combo:
                    # no persistent volume here (refused by resolve_ddl_parameters())
                    clone.ddl_parameters = {**clone.ddl_parameters, **combo}
                    clone.set_eval_parameters(**{f'ddl_{key}': value for key, value in combo.items()})
                    print("{:30s}: DDL parameters {}".format(
                        clone.configuration, ", ".join(f"{key}={value}" for key, value in combo.items())))
                self.configurations.append(clone)

    def add_benchmark(self, benchmark) -> None:
        """
        Register a benchmark and create its evaluator.

        Assigns a 1-based ``benchmark_index``, instantiates the evaluator, wires
        ``evaluator.experiment`` back to this experiment, and sets ``self.evaluator``
        to the first registered benchmark's evaluator for backward-compat.

        :param benchmark: :class:`~bexhoma.benchmarks.base.Benchmark` instance.
        """
        benchmark.benchmark_index = len(self.benchmarks) + 1
        self.benchmarks.append(benchmark)
        benchmark.evaluator = benchmark.create_evaluator(
            self.code, self.cluster.resultfolder, benchmark.benchmark_index)
        benchmark.evaluator.experiment = self
        self.evaluators[benchmark.name] = benchmark.evaluator
        if len(self.benchmarks) == 1:
            self.evaluator = benchmark.evaluator
    def set_querymanagement_quicktest(self,
                                      numRun: int = 1,
                                      datatransfer: bool = False) -> None:
        """
        Sets some parameters that are supposed to be suitable for a quick functional test:

        * small number of runs
        * no delay
        * optional data transfer
        * no monitoring

        :param numRun: Number of runs per query (this is for the benchmarker component)
        :param datatransfer: If data should we retrieved and compared
        """
        self.set_query_management(
            numWarmup = 0,
            numCooldown = 0,
            numRun = numRun,
            delay = 0,
            timer = {
                'connection':
                {
                    'active': True,
                    'delay': 0
                },
                'datatransfer':
                {
                    'active': datatransfer,
                    'sorted': True,
                    'compare': 'result',
                    'store': 'dataframe',
                    'precision': 0,
                }
            })
        self.monitoring_active = False
    def set_monitoring_metric_overrides(self, overrides: dict, monitoring_enabled: bool = True) -> None:
        """
        Switch single cluster-wide hardware metrics on or off for this experiment (``-mm``).

        Checked against ``cluster.config``'s ``monitor.metrics`` before anything
        is deployed, so a typo or a renamed metric stops the run instead of
        being silently ignored. :class:`~bexhoma.configurations.metrics.MetricsCollector`
        applies the overrides when it copies the metric definitions into each
        connection.

        :param overrides: Requested ``active`` flag per metric key.
        :param monitoring_enabled: Whether ``-m`` or ``-mc`` is set; overrides
            without monitoring would have no effect.
        :raises ValueError: On an unknown key, a required metric switched off,
            or overrides without monitoring.
        """
        from bexhoma.environment import REQUIRED_HARDWARE_METRICS
        if not overrides:
            self.monitoring_metric_overrides = {}
            return
        if not monitoring_enabled:
            raise ValueError("--monitoring-metrics needs --monitoring (-m) or --monitoring-cluster (-mc)")
        known = self.cluster.config['credentials']['k8s'].get('monitor', {}).get('metrics', {})
        unknown = sorted(set(overrides) - set(known))
        if unknown:
            raise ValueError(
                f"--monitoring-metrics names metrics that cluster.config does not define: {unknown}. "
                f"Defined: {sorted(known)}")
        switched_off = sorted(key for key, active in overrides.items()
                              if not active and key in REQUIRED_HARDWARE_METRICS)
        if switched_off:
            raise ValueError(
                f"--monitoring-metrics cannot switch off required metrics: {switched_off}")
        self.monitoring_metric_overrides = dict(overrides)
    def set_querymanagement_monitoring(self,
            numRun: int = 256,
            delay: int = 10,
            datatransfer: bool = False) -> None:
        """
        Sets some parameters that are supposed to be suitable for a monitoring test:

        * high number of runs
        * optional delay
        * optional data transfer
        * monitoring active

        :param numRun: Number of runs per query (this is for the benchmarker component)
        :param delay: Number of seconds to wait between queries (this is for the benchmarker component)
        :param datatransfer: If data should we retrieved and compared
        """
        self.set_query_management(
            numWarmup = 0,
            numCooldown = 0,
            numRun = numRun,
            delay = 0,
            timer = {
                'connection':
                {
                    'active': True,
                    'delay': delay
                },
                'datatransfer':
                {
                    'active': datatransfer,
                    'sorted': True,
                    'compare': 'result',
                    'store': [],
                    'precision': 0,
                }
            })
        self.monitoring_active = True
    def zip(self):
        """
        Zip the result folder in the dashboard pod.
        """
        # remote:
        pod_dashboard = self.cluster.components.get_dashboard_pod_name(component='dashboard')
        if len(pod_dashboard) > 0:
            #pod_dashboard = pods[0]
            status = self.cluster.api.get_pod_status(pod_dashboard)
            print(pod_dashboard, status)
            while status != "Running":
                self.wait(10)
                status = self.cluster.api.get_pod_status(pod_dashboard)
                print(pod_dashboard, status)
            cmd = {}
            # only zip first level
            #cmd['zip_results'] = 'cd /results;zip {code}.zip {code}/*'.format(code=self.code)
            # zip complete folder
            cmd['zip_results'] = f'cd /results;zip -r {self.code}.zip {self.code}'
            # include sub directories
            #cmd['zip_results'] = 'cd /results;zip -r {code}.zip {code}'.format(code=self.code)
            #fullcommand = 'kubectl exec '+pod_dashboard+' -- bash -c "'+cmd['zip_results'].replace('"','\\"')+'"'
            self.cluster.exec.execute_command_in_pod(command=cmd['zip_results'], pod=pod_dashboard, container="dashboard")#self.yamlfolder+deployment)
            #print(fullcommand)
            #proc = subprocess.Popen(fullcommand, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE, shell=True)
            #stdout, stderr = proc.communicate()
        # local:
        #shutil.make_archive(self.cluster.resultfolder+"/"+str(self.cluster.archive.code), 'zip', self.cluster.resultfolder, str(self.cluster.archive.code))
    def set_experiment(self,
                       instance=None,
                       volume=None,
                       docker=None,
                       script=None,
                       indexing=None):
        """
        Read experiment details from cluster config

        :param instance: 
        :param volume: 
        :param docker: 
        :param script: 
        """
        #self.bChangeInstance = True
        #if instance is not None:
        #    self.i = instance
        if volume is not None:
            self.volume = volume
            self.volumeid = self.cluster.volumes[self.volume]['id']
        #if docker is not None:
        #    self.d = docker
        #    self.docker = self.cluster.dockers[self.d]
        if script is not None:
            self.script = script
            self.initscript = self.cluster.volumes[self.volume]['initscripts'][self.script]
        if indexing is not None:
            self.indexing = indexing
            self.indexscript = self.cluster.volumes[self.volume]['initscripts'][self.indexing]
    def evaluate_results(self,
                         pod_dashboard: str = '') -> None:
        """
        Let the dashboard pod build the evaluations.

        An experiment that ended before its first result was written (see
        :meth:`_has_result_files`) has nothing to evaluate or download: only the
        local result folder (logs, descriptions) is uploaded.
        """
        self.cluster.logger.debug('base.evaluate_results()')
        if not self._has_result_files():
            print("{:30s}: no results to evaluate (the experiment ended before its first result)".format("Experiment"))
            print("{:30s}: uploading full results".format("Experiment"))
            self.upload_experiment_file(filename='')
            return
        self.evaluator.evaluate_results(pod_dashboard)
        self.workload['workflow_errors'] = self.evaluator.workflow_errors
        if len(pod_dashboard) == 0:
            pod_dashboard = self.get_dashboard_pod()
        if self.monitoring_active:
            # fixed phases plus every SUT/cluster/app component registered during the run
            component_types = ['loading', 'benchmarking', 'loader', 'benchmarker'] + list(self.workload['monitoring_components'])
            for component_type in component_types:
                print("{:30s}: transforming metrics for {}".format("Experiment", component_type))
                cmd = f'python metrics.evaluation.py -r /results/ -db -ct {component_type} -e {self.code}'
                _, stdout, _ = self.cluster.exec.execute_command_in_pod(command=cmd, pod=pod_dashboard, container="dashboard")
                self.cluster.logger.debug(stdout)
                print("{:30s}: transforming metrics for {} completed".format("Experiment", component_type))
        # download evaluation cubes
        print("{:30s}: downloading partial results".format("Experiment"))
        self.download_experiment_file(filename='')
        print("{:30s}: uploading full results".format("Experiment"))
        self.upload_experiment_file(filename='')
    def stop_loading(self):
        """
        Stop all loading jobs of this experiment.
        If a list of dbms configurations is set, use it.
        Otherwise tell the cluster to stop all loading jobs belonging to this experiment code.
        """
        if len(self.configurations) > 0:
            for config in self.configurations:
                config.lifecycle.stop_loading()
        else:
            app = self.cluster.appname
            component = 'loading'
            configuration = ''
            jobs = self.cluster.jobs.get_jobs(app=app, component=component, experiment=self.code, configuration=configuration)
            for job in jobs:
                self.cluster.jobs.delete_job(job)
            # all pods to these jobs
            #self.cluster.jobs.get_job_pods(app, component, self.code, configuration)
            pods = self.cluster.jobs.get_job_pods(app, component, self.code, configuration)
            for p in pods:
                status = self.cluster.api.get_pod_status(p)
                print(p, status)
                self.cluster.delete_pod(p)
    def stop_monitoring(self):
        """
        Stop all monitoring deployments of this experiment.
        If a list of dbms configurations is set, use it.
        Otherwise tell the cluster to stop all monitoring deployments belonging to this experiment code.
        """
        if len(self.configurations) > 0:
            for config in self.configurations:
                config.lifecycle.stop_monitoring()
        else:
            app = self.cluster.appname
            component = 'monitoring'
            configuration = ''
            deployments = self.cluster.api.get_deployments(app=app, component=component, experiment=self.code, configuration=configuration)
            for deployment in deployments:
                self.cluster.delete_deployment(deployment)
    def stop_benchmarker(self,
                         configuration: str = '') -> None:
        """
        Stop all benchmarker jobs of this experiment.
        If a dbms configurations is given, use it.
        Otherwise tell the cluster to stop all benchmarker jobs belonging to this experiment code.
        """
        # all jobs of configuration - benchmarker
        self.cluster.logger.debug(f"experiment.stop_benchmarker({configuration})")
        app = self.appname
        component = 'benchmarker'
        jobs = self.cluster.jobs.get_jobs(app, component, self.code, configuration)
        # status per job
        for job in jobs:
            success = self.cluster.jobs.get_job_status(job)
            print(job, success)
            self.cluster.jobs.delete_job(job)
        # all pods to these jobs
        #self.cluster.jobs.get_job_pods(app, component, self.code, configuration)
        pods = self.cluster.jobs.get_job_pods(app, component, self.code, configuration)
        for p in pods:
            status = self.cluster.api.get_pod_status(p)
            print(p, status)
            self.cluster.delete_pod(p)
    def remove_experiment(self) -> None:
        """
        Stop every component of this experiment and remove it from the cluster.

        Calls all per-component ``stop_*`` methods and then deletes any
        remaining Kubernetes objects labeled with this experiment's code,
        mirroring the teardown of ``bexhoma-experiments stop -e <code>``.
        """
        self.stop_benchmarker()
        self.stop_loading()
        self.stop_monitoring()
        self.stop_sut()
        self.cluster.exec.kubectl_checked('delete all -l experiment='+self.code, missing_ok=True)
        # "all" does not include Secrets (TLS material of the SUTs, see bexhoma.tls)
        self.cluster.delete_secrets('experiment='+self.code+',component='+TLS_COMPONENT)
    def start_monitoring(self):
        """
        Start monitoring for all dbms configurations of this experiment.
        """
        for config in self.configurations:
            config.lifecycle.start_monitoring()
    def start_sut(self):
        """
        Start all dbms configurations of this experiment.
        """
        for config in self.configurations:
            config.lifecycle.start_sut()
    def stop_sut(self):
        """
        Stop all SUT deployments of this experiment.
        If a list of dbms configurations is set, use it.
        Otherwise tell the cluster to stop all monitoring deployments belonging to this experiment code.
        """
        if len(self.configurations) > 0:
            for config in self.configurations:
                config.lifecycle.stop_sut()
        else:
            app = self.cluster.appname
            component = 'sut'
            configuration = ''
            deployments = self.cluster.api.get_deployments(app=app, component=component, experiment=self.code, configuration=configuration)
            for deployment in deployments:
                self.cluster.delete_deployment(deployment)
    def start_loading(self):
        """
        Tells all dbms configurations of this experiment to start loading data.
        """
        for config in self.configurations:
            config.loader.start_exec()
    def add_benchmark_list(self,
                           list_clients: list) -> None:
        """
        Add a list of (number of) benchmarker instances, that are to benchmark the current SUT.
        Example `[1,2,1]` means sequentially we will have 1, then 2 and then 1 benchmarker instances.
        This is applied to all dbms configurations of the experiment.

        :param list_clients: List of (number of) benchmarker instances
        """
        for config in self.configurations:
            config.add_benchmark_list(list_clients)
    def get_workflow_list(self):
        """
        Returns the planned benchmarking workflow extracted from ``experiment_dict``.

        The workflow is a dict keyed by configuration name.  Each value is a list of
        experiment runs (length ``num_experiment_to_apply``), where each run is a list
        of client rounds, and each client round is a list of job descriptors::

            {
                'PostgreSQL-1-1-1': [
                    [  # experiment run 1
                        [  # client round 1
                            {'type': 'first_benchmark',  'pods': 3},
                            {'type': 'second_benchmark', 'pods': 1},
                        ],
                    ],
                ],
            }

        When ``workflow_planned`` is already present in ``self.workload`` (e.g. because
        ``store_workflow_results()`` was already called), that stored value is returned
        unchanged to preserve idempotency.

        :return: Dict mapping configuration name to the nested workflow structure.
        :rtype: dict
        """
        if 'workflow_planned' in self.workload:
            return self.workload['workflow_planned']
        workflow = {}
        for configuration in self.configurations:
            rounds = [
                [
                    {
                        'type': entry['name'],
                        'pods': entry['parallelism'],
                    }
                    for entry in round_entries
                ]
                for round_entries in configuration.experiment_dict['benchmarker']
            ]
            workflow[configuration.configuration] = [
                rounds for _ in range(configuration.num_experiment_to_apply)
            ]
        self.cluster.logger.debug(f'base.get_workflow_list({workflow})')
        return workflow
    def store_workflow_results(self):
        """
        Constructs a list of runs for the planned workflow.
        Stores this information in self.workload['workflow_planned'].
        Updates query.config locally and remotely via update_workload().

        When the experiment has registered :class:`~bexhoma.benchmarks.base.Benchmark`
        objects (via :meth:`~bexhoma.experiments.mixed.mixed.add_benchmark`), the
        ordered benchmark type sequence is written to ``self.workload['benchmark_sequence']``
        so that collectors can later reconstruct the benchmark-run → tool-type mapping
        from ``queries.config``.
        """
        if hasattr(self, 'benchmarks') and self.benchmarks:
            self.workload['benchmark_sequence'] = [
                {'index': bm.benchmark_index, 'type': bm.name}
                for bm in self.benchmarks
            ]
        workflow = self.get_workflow_list()
        self.workload['workflow_planned'] = workflow
        self.update_workload()
    def test_workflow(self,
                      workflow_1: dict,
                      workflow_2: dict) -> bool:
        """
        Compares two workflow dicts for equality.

        Each workflow maps a configuration name to a list of experiment runs,
        where each run is a list of client rounds, and each round is a list of
        job descriptors ``{'type': str, 'pods': int}``.

        The comparison is order-sensitive across experiment runs and client rounds
        (their sequence matters) but order-insensitive within a single client round
        (parallel jobs may be scheduled in any order).

        :param workflow_1: First workflow dict.
        :type workflow_1: dict
        :param workflow_2: Second workflow dict.
        :type workflow_2: dict
        :return: ``True`` if the two workflows are equivalent.
        :rtype: bool
        """
        if workflow_1.keys() != workflow_2.keys():
            return False
        def sort_key(job):
            return (job['type'], job['pods'])
        for key in workflow_1:
            runs_1, runs_2 = workflow_1[key], workflow_2[key]
            if len(runs_1) != len(runs_2):
                return False
            for round_list_1, round_list_2 in zip(runs_1, runs_2):
                if len(round_list_1) != len(round_list_2):
                    return False
                for jobs_1, jobs_2 in zip(round_list_1, round_list_2):
                    if sorted(jobs_1, key=sort_key) != sorted(jobs_2, key=sort_key):
                        return False
        return True
    def _record_test(self, passed: bool, label: str) -> bool:
        """
        Append a test result to the internal collector and return the passed flag.

        Coerces ``passed`` to a native ``bool`` before storing: callers sometimes
        pass a ``numpy.bool_`` (e.g. from a pandas ``==`` comparison), and
        ``report_writer.py``'s frontmatter counters use ``is True``/``is False``
        identity checks that silently ignore anything that is not a native bool.

        :param passed: Whether the test passed.
        :type passed: bool
        :param label: Human-readable description of what was tested.
        :type label: str
        :return: The value of passed, allowing inline chaining.
        :rtype: bool
        """
        passed = bool(passed)
        self._test_results.append((passed, label))
        return passed
    def _record_skipped_test(self, label: str) -> None:
        """
        Append a skipped-test entry to the internal collector.

        Use when a test is intentionally not run (e.g. data pre-existing).

        :param label: Human-readable description of what was skipped.
        :type label: str
        """
        self._test_results.append((None, label))
    def _record_warning_test(self, label: str) -> None:
        """
        Append a test whose result needs judgement (``* TEST warning:``).

        Use when a check is neither shown to be wrong nor shown to be right, e.g.
        a metric that is missing because the component did no disk I/O. A warning
        does not count as a failure (see :mod:`bexhoma.test_status`).

        :param label: Human-readable description, with what needs judgement.
        :type label: str
        """
        self._test_results.append((test_status.WARNING, label))
    def _show_loading_provenance(self, connections_sorted: list) -> None:
        """
        Print which configurations did not load in this experiment, and record the loading test.

        A volume found already loaded at experiment start skips loading and
        inherits its loading times from whichever experiment filled it. That
        reuse is deliberate (the volume was not removed), so the test
        ``Loading measured in this experiment`` is skipped, not failed; its
        reason names the configurations whose loading times are inherited.
        Results written before ``storage_reused`` was recorded record nothing.
        A repetition that found the volume of an earlier repetition loaded
        (without ``-rsrp``) is listed too, informational only.

        Loading switched off by ``-sl`` (or ``skip_loading`` of a YAML system)
        measured nothing either: ``-sl`` is for a DBMS bexhoma does not manage,
        so there is no volume and its state is unknown. Such configurations make
        the test skipped as well. Results written before ``loading_deactivated``
        was recorded fall back to the workload note "Loading is skipped."

        An experiment without a loading phase at all (a hardware benchmark, which
        never loads data; workload ``loading_active`` False) records the test as
        skipped with that reason, not as ``-sl``: its configurations are not
        deactivated by the user but by the benchmark.

        :param connections_sorted: Connection dicts of ``connections.config``.
        """
        if (getattr(self, 'workload', None) or {}).get('loading_active') is False:
            self._record_skipped_test("Loading measured in this experiment (no loading phase in this experiment)")
            self._show_volume_checks(connections_sorted)
            return
        if any('loading_deactivated' in c for c in connections_sorted):
            deactivated = sorted({c.get('configuration', c['name'])
                                  for c in connections_sorted if c.get('loading_deactivated')})
        elif "\nLoading is skipped." in (getattr(self, 'workload', None) or {}).get('info', ''):
            deactivated = sorted({c.get('configuration', c['name']) for c in connections_sorted})
        else:
            deactivated = []
        recorded = [c for c in connections_sorted if 'storage_reused' in c]
        reused = sorted({c.get('configuration', c['name']) for c in recorded
                         if c['storage_reused'] and c.get('configuration', c['name']) not in deactivated})
        reasons = []
        if deactivated:
            print("\n### Loading Skipped")
            print("* loading skipped by -sl, DBMS not managed by bexhoma, nothing loaded or measured: {}".format(", ".join(deactivated)))
            reasons.append("loading skipped by -sl, DBMS not managed by bexhoma: {}".format(", ".join(deactivated)))
        if reused:
            print("\n### Reused Storage")
            print("* loading skipped, loading times inherited from an earlier experiment: {}".format(", ".join(reused)))
            reasons.append("storage reused, loading times inherited: {}".format(", ".join(reused)))
        if reasons:
            self._record_skipped_test("Loading measured in this experiment ({})".format("; ".join(reasons)))
        elif recorded:
            self._record_test(True, "Loading measured in this experiment")
        # its loading times are copies, so they are no further sample of loading
        inherited = sorted({
            "{}-{}".format(c.get('configuration', c['name']), c.get('parameter', {}).get('numExperiment', '?'))
            for c in connections_sorted
            if c.get('loading_inherited') and not c.get('storage_reused')})
        if inherited:
            print("\n### Inherited Loading")
            print("* loading skipped, loading times copied from an earlier repetition: {}".format(", ".join(inherited)))
        self._show_volume_checks(connections_sorted)
        self._show_init_script_checks(connections_sorted)
        self._show_loader_pod_checks(connections_sorted)
        self._show_loading_failures(connections_sorted)

    def _show_loader_pod_checks(self, connections_sorted: list) -> None:
        """
        Print failed loader pods and failed ingestion units, and record the test ``Loader pods without errors``.

        Judged from the result folder only (:func:`bexhoma.loading_checks.check_loader_pods`):
        stored pod and job descriptions of the loading jobs and the
        ``BEXHOMA_INGEST`` lines of the loader container logs. Records nothing
        when no loader pod of this experiment was stored (loading by scripts
        only, or a reused volume).

        :param connections_sorted: Connection dicts of ``connections.config``.
        """
        from bexhoma.loading_checks import check_loader_pods
        configurations = sorted({c.get('configuration', c['name']) for c in connections_sorted})
        checks = check_loader_pods(getattr(self, 'path', ''), getattr(self, 'appname', 'bexhoma'),
                                   getattr(self, 'code', ''), configurations)
        if not checks:
            return
        units = [u for check in checks.values() for u in check.units]
        if units:
            print("\n### Ingestion")
            for configuration, check in sorted(checks.items()):
                if check.units:
                    num_ok = sum(1 for u in check.units if u.ok)
                    print(f"* {configuration}: {num_ok} of {len(check.units)} units ok")
        failed = {configuration: check.failures for configuration, check in checks.items() if check.failures}
        if failed:
            print("\n### Loader Pods with Errors")
            for configuration, failures in sorted(failed.items()):
                for failure in failures:
                    print(f"* {configuration}: {failure}")
            self._record_test(False, "Loader pods without errors (failed: {})".format("; ".join(
                f"{configuration}: {len(failures)}" for configuration, failures in sorted(failed.items()))))
        else:
            self._record_test(True, "Loader pods without errors")

    def _show_benchmarker_pod_checks(self, connections_sorted: list) -> None:
        """
        Print failed benchmarker pods and record the test ``Benchmarker pods without errors``.

        Judged from the stored pod and job descriptions of the benchmarking jobs
        (:func:`bexhoma.loading_checks.check_benchmarker_pods`). A pod that
        failed and was started again by its job (e.g. evicted) counts, even
        when the job ended complete. Records nothing when no benchmarker pod
        description was stored.

        :param connections_sorted: Connection dicts of ``connections.config``.
        """
        from bexhoma.loading_checks import check_benchmarker_pods
        configurations = sorted({c.get('configuration', c['name']) for c in connections_sorted})
        checks = check_benchmarker_pods(getattr(self, 'path', ''), getattr(self, 'appname', 'bexhoma'),
                                        getattr(self, 'code', ''), configurations)
        if not checks:
            return
        failed = {configuration: check.failures for configuration, check in checks.items() if check.failures}
        if failed:
            print("\n### Benchmarker Pods with Errors")
            for configuration, failures in sorted(failed.items()):
                for failure in failures:
                    print(f"* {configuration}: {failure}")
            self._record_test(False, "Benchmarker pods without errors (failed: {})".format("; ".join(
                f"{configuration}: {len(failures)}" for configuration, failures in sorted(failed.items()))))
        else:
            self._record_test(True, "Benchmarker pods without errors")

    def _show_loading_failures(self, connections_sorted: list) -> None:
        """
        Print why a load counts as failed, and record the test ``Loading completed without failures``.

        The reasons are collected while loading (``loading_failed`` of the
        connection, e.g. a SUT restart during the load or a script upload that
        failed). A volume of a failed load is never labelled ``loaded=True``.
        Results written before ``loading_failed`` was recorded record nothing.

        :param connections_sorted: Connection dicts of ``connections.config``.
        """
        recorded = [c for c in connections_sorted if 'loading_failed' in c]
        if not recorded:
            return
        failed = {}
        for c in recorded:
            for reason in c['loading_failed'] or []:
                reasons = failed.setdefault(c.get('configuration', c['name']), [])
                if reason not in reasons:
                    reasons.append(reason)
        if failed:
            print("\n### Failed Loading")
            for configuration, reasons in sorted(failed.items()):
                for reason in reasons:
                    print(f"* {configuration}: {reason}")
            self._record_test(False, "Loading completed without failures (failed: {})".format("; ".join(
                "{}: {}".format(configuration, ", ".join(reasons)) for configuration, reasons in sorted(failed.items()))))
        else:
            self._record_test(True, "Loading completed without failures")

    def _init_script_errors(self, configurations: list) -> dict:
        """
        Loading scripts with errors, judged from their logs in the result folder.

        Covers the scripts run in the SUT pod (``<app>-loading-<configuration>-*``)
        and on worker pods (``<app>-<phase>-<configuration>-*``, phases schema,
        index, tenants); see :func:`bexhoma.configurations.loading.script_failed`.
        Scripts not in the folder are not run since loading skips them
        (``loading_skipped``); in older results their log says "No such file
        or directory" and fails.

        :param configurations: Configuration names of the experiment.
        :return: Failed log names (without app and phase prefix) per configuration.
        :rtype: dict[str, list[str]]
        """
        from bexhoma.configurations.loading import script_failed
        folder = getattr(self, 'path', '')
        pattern = re.compile(r'^{}-(loading|schema|index|tenants)-(.+)\.(stdout|stderr)\.log$'.format(
            re.escape(getattr(self, 'appname', 'bexhoma').lower())))
        # log names are lower case; longest name first: 'postgresql-1-0' before 'postgresql-1'
        original = {c.lower(): c for c in configurations}
        names = sorted(original, key=len, reverse=True)
        outputs = {}
        for filename in sorted(os.listdir(folder)) if folder and os.path.isdir(folder) else []:
            match = pattern.match(filename)
            if not match:
                continue
            configuration = next((name for name in names if match.group(2).startswith(name + '-')), None)
            if configuration is None:
                continue
            with open(os.path.join(folder, filename), encoding='utf-8', errors='replace') as file:
                outputs.setdefault((configuration, match.group(2)), {})[match.group(3)] = file.read()
        errors = {}
        for (configuration, script), output in outputs.items():
            if script_failed(output.get('stdout', ''), output.get('stderr', '')):
                errors.setdefault(original[configuration], []).append(script[len(configuration) + 1:])
        return {configuration: sorted(scripts) for configuration, scripts in errors.items()}

    def _init_scripts_not_run(self, connections_sorted: list) -> dict:
        """
        Loading scripts of the folder that should have run but left no log (#982).

        A configuration that loaded (not reused, inherited or switched off) records
        the listed scripts its folder has (``loading_expected``). Every script run
        leaves a log: its stdout carries the end marker of
        :func:`bexhoma.cluster.process.wrap_script`, a lost connection a line on stderr.
        A script without any log of its configuration (SUT pod
        ``<app>-loading-<configuration>-[<tenant>-]<script>-<database>.<ext>``, worker
        pods ``<app>-<phase>-<configuration>-<script>-<pod>.<ext>``) did not run.
        Results written before ``loading_expected`` was recorded are not checked.

        :param connections_sorted: Connection dicts of ``connections.config``.
        :return: Scripts not run per configuration.
        :rtype: dict[str, list[str]]
        """
        expected = {}
        for c in connections_sorted:
            if (c.get('storage_reused') or c.get('loading_inherited') or c.get('loading_deactivated')
                    or not c.get('loading_expected')):
                continue
            scripts = expected.setdefault(c.get('configuration', c['name']), [])
            scripts += [s for s in c['loading_expected'] if s not in scripts]
        if not expected:
            return {}
        folder = getattr(self, 'path', '')
        pattern = re.compile(r'^{}-(?:loading|schema|index|tenants)-(.+)\.(?:stdout|stderr)\.log$'.format(
            re.escape(getattr(self, 'appname', 'bexhoma').lower())))
        # log names are lower case; longest name first: 'postgresql-1-0' before 'postgresql-1'
        names = sorted({c.lower() for c in expected}, key=len, reverse=True)
        logs = {}
        for filename in sorted(os.listdir(folder)) if folder and os.path.isdir(folder) else []:
            match = pattern.match(filename)
            if not match:
                continue
            configuration = next((name for name in names if match.group(1).startswith(name + '-')), None)
            if configuration is not None:
                logs.setdefault(configuration, []).append(match.group(1)[len(configuration) + 1:])
        not_run = {}
        for configuration, scripts in expected.items():
            for script in scripts:
                stem, extension = os.path.splitext(script.lower())
                ran = re.compile(rf'^(?:\d+-)?{re.escape(stem)}-.+{re.escape(extension)}$')
                if not any(ran.match(log) for log in logs.get(configuration.lower(), [])):
                    not_run.setdefault(configuration, []).append(script)
        return not_run

    def _show_init_script_checks(self, connections_sorted: list) -> None:
        """
        Print the loading scripts that failed, and record the test ``Init scripts without errors``.

        Scripts of this experiment are judged from their logs
        (:meth:`_init_script_errors`), and a script of the folder that left no
        log did not run (:meth:`_init_scripts_not_run`); both fail the test. A
        listed script the folder does not have is not reported: the DBMS has
        nothing to do in that step. A reused volume brings its count of failed
        scripts per phase (PVC labels ``errors_<phase>``, in ``volume_check``).
        A reused volume without that count (loaded before it existed) makes
        the test skipped, unless something failed. Records nothing when no
        loading script ran or was expected and no volume was reused.

        :param connections_sorted: Connection dicts of ``connections.config``.
        """
        configurations = {c.get('configuration', c['name']) for c in connections_sorted}
        errors = self._init_script_errors(list(configurations))
        volume_errors, unknown = {}, set()
        for c in connections_sorted:
            if not c.get('storage_reused'):
                continue
            configuration = c.get('configuration', c['name'])
            loading_errors = (c.get('volume_check') or {}).get('loading_errors')
            if loading_errors is None:
                unknown.add(configuration)
            elif loading_errors:
                volume_errors.setdefault(configuration, loading_errors)
        folder = getattr(self, 'path', '')
        ran = any(re.match(r'^{}-loading-.+\.log$'.format(re.escape(getattr(self, 'appname', 'bexhoma').lower())), f)
                  for f in (os.listdir(folder) if folder and os.path.isdir(folder) else []))
        reused = any(c.get('storage_reused') for c in connections_sorted)
        not_run = self._init_scripts_not_run(connections_sorted)
        if not ran and not reused and not not_run:
            return
        if errors or volume_errors or not_run:
            print("\n### Init Scripts with Errors")
            for configuration, scripts in sorted(errors.items()):
                print("* {}: {}".format(configuration, ", ".join(scripts)))
            for configuration, scripts in sorted(not_run.items()):
                print("* {}: not run: {}".format(configuration, ", ".join(scripts)))
            for configuration, phases in sorted(volume_errors.items()):
                print("* {}: reused volume was loaded with failed scripts: {}".format(
                    configuration, ", ".join(f"{phase} {count}" for phase, count in phases.items())))
            failed = ["{}: {}".format(configuration, ", ".join(scripts)) for configuration, scripts in sorted(errors.items())]
            failed += ["{}: not run {}".format(configuration, ", ".join(scripts))
                       for configuration, scripts in sorted(not_run.items())]
            failed += ["{}: volume {}".format(configuration, ", ".join(f"{phase} {count}" for phase, count in phases.items()))
                       for configuration, phases in sorted(volume_errors.items())]
            self._record_test(False, "Init scripts without errors (failed: {})".format("; ".join(failed)))
        elif unknown:
            self._record_skipped_test("Init scripts without errors (unknown, volume loaded before error counts: {})".format(
                ", ".join(sorted(unknown))))
        else:
            self._record_test(True, "Init scripts without errors")

    def _show_volume_checks(self, connections_sorted: list) -> None:
        """
        Print the DDL and loading values reused volumes brought along, and record their test.

        A reused volume's values win over the requested ones (it holds the
        data, see ``SutConfiguration.apply_volume_parameters``). The test
        ``Data parameters as requested`` fails when a given value differs from
        the volume's, is skipped when a volume has no label for a value (loaded
        before the labels existed: assumed as requested), and passes otherwise.
        Results written before ``volume_check`` was recorded record nothing.

        :param connections_sorted: Connection dicts of ``connections.config``.
        """
        recorded = [c for c in connections_sorted if 'volume_check' in c]
        if not recorded:
            return
        checks = {}
        for c in recorded:
            if c['volume_check']:
                checks.setdefault(c.get('configuration', c['name']), c['volume_check'])
        differences, assumed, lines = [], [], []
        for configuration, check in sorted(checks.items()):
            for kind, title in (('ddl', 'DDL'), ('load', 'loading')):
                report = check.get(kind) or {}
                if report.get('from_volume'):
                    lines.append("* {}: {} values of the volume: {}".format(configuration, title, ", ".join(
                        f"{key}={value}" for key, value in report['from_volume'].items())))
                for key, (wanted, found) in (report.get('differences') or {}).items():
                    differences.append(f"{configuration} {key}: requested {wanted}, volume {found}")
                assumed += [f"{configuration} {key}" for key in report.get('assumed') or []]
                if report.get('unknown'):
                    lines.append("* {}: volume has {} labels of keys not requested: {}".format(
                        configuration, title, ", ".join(report['unknown'])))
        if lines or differences or assumed:
            print("\n### Data Parameters of Reused Volumes")
            for line in lines:
                print(line)
            for difference in differences:
                print(f"* differs, the run used the volume's value: {difference}")
            if assumed:
                print("* no label on the volume (loaded before the labels existed), assumed as requested: {}".format(
                    ", ".join(assumed)))
        if differences:
            self._record_test(False, "Data parameters as requested (volume differs: {})".format("; ".join(differences)))
        elif assumed:
            self._record_skipped_test("Data parameters as requested (unknown, assumed: {})".format(", ".join(assumed)))
        else:
            self._record_test(True, "Data parameters as requested")
    def _test_column(self, df, column: str, title: str = '') -> bool:
        """
        Call evaluator.test_results_column and record the result.

        :param df: DataFrame to check.
        :param column: Column name to inspect for zero or NaN values.
        :type column: str
        :param title: Optional prefix prepended to the column name in the label.
        :type title: str
        :return: True if the column contains no zero or NaN values.
        :rtype: bool
        """
        passed = self.evaluator.test_results_column(df, column)
        full_title = f"{title} {column}" if len(title) > 0 else column
        suffix = "contains no 0 or NaN" if passed else "contains 0 or NaN"
        return self._record_test(passed, f"{full_title} {suffix}")
    def _print_test_summary(self) -> None:
        """Print all results collected in _test_results as a single summary block."""
        print("\n### Tests")
        for passed, label in self._test_results:
            print(f"* TEST {test_status.status_of(passed)}: {label}")
        # getattr: summaries replayed on stand-ins built without __init__
        self._tests_printed = getattr(self, '_tests_printed', 0) + len(self._test_results)
        self._tests_failed = getattr(self, '_tests_failed', 0) + sum(
            1 for passed, _ in self._test_results if passed is False)
    def update_workload(self):
        """
        Updates query.config locally and remotely via dashboard pod.
        """
        if len(self.configurations) > 0:
            # there is a configuration, i.e., also a query.config file
            if len(self.workload) > 0:
                #configuration = self.configurations[0]
                # write appended query config
                filename = self.result_filename_local("queries.config")#self.path+"/queries.config"
                # queries.config is only written once run_pod() submits the first
                # benchmarker job; it may not exist yet if the experiment was aborted
                # (e.g. --experiment-timeout) during loading or before the first round.
                if os.path.isfile(filename):
                    with open(filename,'r') as inp:
                        queryconfig = ast.literal_eval(inp.read())
                        for k,v in self.workload.items():
                            queryconfig[k] = v
                    #filename = self.benchmark.path+'/queries.config'
                    # atomic write: see matching comment in
                    # configurations/benchmarking.py::BenchmarkRunner.run_pod()
                    tmp_filename = filename + '.tmp'
                    with open(tmp_filename, 'w') as outp:
                        outp.write(str(queryconfig))
                    os.replace(tmp_filename, filename)
        filename = 'queries.config'
        filename_local = self.result_filename_local(filename)
        if os.path.isfile(filename_local):
            print("{:30s}: uploading workload file".format("Experiment"))
            self.upload_experiment_file(filename=filename)

    def _loading_abort_reason(
        self,
        config: "SutConfiguration",
        now: datetime,
    ) -> Optional[str]:
        """Return why an active load must abort, or ``None`` while it may continue."""
        fatal = getattr(config, 'loading_failed_fatal', '')
        if fatal:
            return f"Loading of {config.configuration} failed: {fatal}"
        if not config.loading_started or config.loading_finished:
            config.loading_started_at = None
            config.loading_idle_watch = None
            return None

        jobs = self.cluster.jobs.get_jobs(
            app=config.appname, component='loading', experiment=config.code,
            configuration=config.configuration,
        ) or []
        for job in jobs:
            if self.cluster.jobs.get_job_failed(job):
                return (
                    f"Loading job {job} for {config.configuration} reached "
                    "Kubernetes' terminal Failed condition"
                )
        reason = self._unschedulable_loading_pod(config, now)
        if reason:
            return reason
        reason = self._loading_idle_reason(config, now)
        if reason:
            return reason

        if config.loading_started_at is None:
            config.loading_started_at = now
        if self.max_loading_minutes is None:
            return None
        elapsed_seconds = (now - config.loading_started_at).total_seconds()
        if elapsed_seconds >= self.max_loading_minutes * SECONDS_PER_MINUTE:
            return (
                f"Loading for {config.configuration} exceeded its "
                f"{self.max_loading_minutes} minute timeout"
            )
        return None

    def _loading_idle_reason(self, config: "SutConfiguration", now: datetime) -> Optional[str]:
        """Return why the load must abort because it makes no progress, or ``None``.

        A load whose SUT and loading pods together stay below
        :data:`~bexhoma.loading_idle.LOADING_IDLE_CPU_CORES` for
        :attr:`max_loading_idle_minutes` is taken as stuck (a lock wait, a
        deadlock, a hung connection): it would never end by itself. Labels and
        pod states can't tell this apart from a long, healthy step, CPU can (see
        :mod:`bexhoma.loading_idle`). The CPU is sampled once per
        :data:`~bexhoma.loading_idle.LOADING_IDLE_SAMPLE_SECONDS`; without
        monitoring (``-m``/``-mc``) or with ``-lit 0`` nothing is checked.

        :param config: Configuration whose load is checked.
        :param now: Current time (UTC, naive, as the experiment loop passes it).
        :return: The abort reason, or ``None``.
        """
        if self.max_loading_idle_minutes <= 0 or not self.monitoring_active:
            return None
        watch = getattr(config, 'loading_idle_watch', None)
        if watch is None:
            watch = IdleWatch(minutes=self.max_loading_idle_minutes)
            config.loading_idle_watch = watch
        if not watch.due(now):
            return None
        if watch.update(now, self._loading_cpu_cores(config)):
            return (
                f"Loading of {config.configuration} made no progress: its SUT and loading pods used less than "
                f"{watch.cpu_cores} CPUs for {self.max_loading_idle_minutes} minutes (-lit)"
            )
        if watch.unknown == LOADING_IDLE_UNKNOWN_WARN:
            error = getattr(config, 'loading_idle_error', '') or 'no samples of its pods in Prometheus'
            print(f"{config.configuration:30s}: WARNING - idle check of the load could not read the CPU of its pods "
                  f"{watch.unknown} times in a row ({error})")
        return None

    def _loading_cpu_cores(self, config: "SutConfiguration") -> Optional[float]:
        """CPUs the SUT and loading pods of a configuration use together, or ``None`` when unknown."""
        from bexhoma import environment
        pods = []
        for component in ('sut', 'loading'):
            pods += self.cluster.api.get_pods(
                app=config.appname, component=component, experiment=config.code,
                configuration=config.configuration) or []
        if not pods:
            return None
        try:
            result = environment.query_prometheus(self.cluster, loading_cpu_query(pods, self.cluster.namespace))
        except Exception as exc:
            config.loading_idle_error = f"{type(exc).__name__}: {exc}"
            return None
        return cpu_cores_from_result(result)

    def _unschedulable_loading_pod(self, config: "SutConfiguration", now: datetime) -> Optional[str]:
        """Return why the load must abort because a loading pod cannot be placed, or ``None``.

        A loading pod that stays ``Pending`` with ``PodScheduled=False`` (reason
        ``Unschedulable``) for :data:`LOADING_UNSCHEDULABLE_TIMEOUT_MINUTES`
        since the scheduler first refused it blocks the other pods of its job at
        the loader barrier. Only ``Pending`` pods are read, so a load whose pods
        all run costs one list call per pass.

        :param config: Configuration whose loading pods are checked.
        :param now: Current time (UTC, naive, as the experiment loop passes it).
        :return: The abort reason, with the scheduler's message; ``None`` otherwise.
        """
        pending = self.cluster.api.get_pods(
            app=config.appname, component='loading', experiment=config.code,
            configuration=config.configuration, status='Pending') or []
        for pod in pending:
            unschedulable = self.cluster.api.get_pod_unschedulable(pod)
            if not unschedulable:
                continue
            since, message = unschedulable
            if since.tzinfo is not None:
                since = since.astimezone(timezone.utc).replace(tzinfo=None)
            if (now - since).total_seconds() >= LOADING_UNSCHEDULABLE_TIMEOUT_MINUTES * SECONDS_PER_MINUTE:
                return (
                    f"Loading pod {pod} of {config.configuration} could not be scheduled for "
                    f"{LOADING_UNSCHEDULABLE_TIMEOUT_MINUTES} minutes ({message.strip() or 'Unschedulable'}); "
                    "the other loading pods wait for it"
                )
        return None

    def _start_sut_or_abort(self, config: "SutConfiguration") -> bool:
        """Start the SUT of a configuration; abort the experiment when it is refused.

        :meth:`LifecycleManager.start_sut` refuses with a :class:`ValueError` before
        anything of the configuration exists, e.g. for a volume that holds an
        unfinished or failed load or is on another storage class. The refusal is
        handled like a load that failed before it ran: a failed test with the
        reason, diagnostics, and every component of the experiment removed, instead
        of a traceback that leaves the other configurations running.

        :param config: The configuration whose SUT starts.
        :return: False if the experiment was aborted.
        :rtype: bool
        """
        try:
            config.lifecycle.start_sut()
            return True
        except ValueError as exc:
            reason = str(exc)
            prefix = config.configuration + ': '
            if reason.startswith(prefix):
                reason = reason[len(prefix):]
            print(f"{config.configuration:30s}: SUT not started: {reason}")
            config.loader.fail_loading_fatally(reason)
            self._abort_loading_if_needed(config, datetime.now(timezone.utc).replace(tzinfo=None))
            return False

    def _abort_loading_if_needed(
        self,
        config: "SutConfiguration",
        now: datetime,
    ) -> bool:
        """Capture diagnostics and remove the experiment when loading must abort."""
        reason = self._loading_abort_reason(config, now)
        if reason is None:
            return False
        print(
            f"{'Experiment':30s}: {reason}; capturing diagnostics and "
            "removing all components"
        )
        self._record_runtime_failure(reason)
        self.remove_experiment()
        return True

    def _note_image_pull_waits(self, config: "SutConfiguration") -> None:
        """Record a failed test when a loading pod of an active load waits for its image.

        The load is not aborted (the pull may still succeed). Loading times are
        taken inside the containers, so the wait itself is not measured; it only
        lengthens the loading time (first start to last end over all pods) when
        it delays this pod while other pods, or this pod's generator, already
        run. Such loading times are flagged. Each pod is reported once.

        :param config: Configuration whose loading pods are checked.
        """
        if not config.loading_started or config.loading_finished:
            return
        pods = self.cluster.jobs.get_job_pods(
            app=config.appname, component='loading', experiment=config.code,
            configuration=config.configuration) or []
        for pod in pods:
            if pod in self._image_pull_waits_seen:
                continue
            reasons = [reason for reason in self.cluster.api.get_pod_waiting_reasons(pod)
                       if reason in IMAGE_PULL_WAITING_REASONS]
            if not reasons:
                continue
            self._image_pull_waits_seen.add(pod)
            reason = (f"Loading pod {pod} of {config.configuration} waits for its image "
                      f"({', '.join(sorted(set(reasons)))}); the wait is not measured, but the "
                      f"loading time of repetition {config.num_experiment_to_apply_done + 1} "
                      f"includes it if other pods, or this pod's generator, already run")
            print(f"{config.configuration:30s}: {reason}")
            self._record_runtime_failure(reason)

    def _benchmark_start_abort_reason(
        self,
        config: "SutConfiguration",
        now: datetime,
    ) -> Optional[str]:
        """Return why a starting benchmark round must be skipped, or ``None`` while it may continue."""
        starting = self._benchmark_rounds_starting.get(config.configuration)
        if starting is None:
            return None
        round_counter_key, submitted_at = starting
        pods_missing = self.cluster.queue.get_pod_counter(round_counter_key)
        # An unreadable counter is no evidence of a stuck round, so it never
        # triggers the skip; the round is then simply waited for as before.
        if pods_missing is None:
            return None
        if pods_missing <= 0:
            del self._benchmark_rounds_starting[config.configuration]
            return None
        elapsed_seconds = (now - submitted_at).total_seconds()
        if elapsed_seconds < BENCHMARK_START_TIMEOUT_MINUTES * SECONDS_PER_MINUTE:
            return None
        return (
            f"Benchmark round of {config.configuration} did not start within "
            f"{BENCHMARK_START_TIMEOUT_MINUTES} minutes ({pods_missing} pods still missing)"
        )

    def _skip_benchmark_round_if_not_started(
        self,
        config: "SutConfiguration",
        jobs: list[str],
        now: datetime,
    ) -> bool:
        """Capture diagnostics and delete a benchmark round whose pods did not all start in time.

        The configuration then proceeds with its next round, so the other
        rounds and systems are still measured.

        :param config: Configuration whose round is checked.
        :param jobs: Benchmarker jobs of that configuration still present.
        :param now: Current time (UTC).
        :return: ``True`` if the round was skipped.
        :rtype: bool
        """
        reason = self._benchmark_start_abort_reason(config, now)
        if reason is None:
            return False
        print(f"{config.configuration:30s}: {reason}; capturing diagnostics and skipping the round")
        self._record_runtime_failure(reason)
        pods = self.cluster.jobs.get_job_pods(
            app=self.cluster.appname, component='benchmarker',
            experiment=self.code, configuration=config.configuration)
        # Descriptions of pending pods name the scheduler's reason, and the
        # job's own description lists pods it could not create.
        for job in jobs:
            self.cluster.archive.store_job_description(job)
        for pod in pods:
            self.cluster.archive.store_pod_description(pod_name=pod)
            if self.cluster.api.get_pod_status(pod) in ('Running', 'Succeeded', 'Failed'):
                for container in self.cluster.api.get_pod_containers(pod):
                    if container:
                        self.cluster.archive.store_pod_log(pod, container)
        # The job goes first so that it cannot replace the pods deleted next.
        for job in jobs:
            self.cluster.jobs.delete_job(job)
            self._ended_jobs().add(job)
        for pod in pods:
            self.cluster.jobs.delete_job_pods(jobname=pod)
        del self._benchmark_rounds_starting[config.configuration]
        return True

    def _waits_for_slot(self, config) -> Optional[str]:
        """Name a configuration of this experiment that waits for the SUT slot ``config`` holds.

        It has not started its SUT yet, is not done, and a cap counts both
        SUTs: ``-mse`` (this experiment), ``-ms`` (cluster-wide), or the
        ``max_sut_dbms`` of its own DBMS when both run the same one. Keeping
        ``config``'s SUT would then make it wait forever.

        :param config: The configuration about to keep its SUT.
        :return: The waiting configuration's name, or None.
        :rtype: str or None
        """
        experiment_cap = self.max_sut is not None or self.cluster.max_sut is not None
        for other in self.configurations:
            if other is config or other.experiment_done:
                continue
            dbms_cap = other.max_sut_dbms is not None and other.docker == config.docker
            if not (experiment_cap or dbms_cap):
                continue
            # a SUT still being removed between repetitions waits for a slot too
            if getattr(other, 'sut_removing', False) or not other.status.sut_exists():
                return other.configuration
        return None

    def _prepare_next_repetition(self, config) -> None:
        """Get a configuration ready for its next repetition, without starting its SUT.

        Resets the configuration and marks its stopped SUT as being removed
        (``config.sut_removing``). The main loop does not touch the
        configuration until the SUT is gone (see :meth:`_sut_still_removing`),
        and serves the other configurations meanwhile. The SUT is then started
        by the main loop like the first one, so ``-mse``, ``-ms`` and
        ``max_sut_dbms`` are checked again: while the old SUT is removed its
        slot is free, and another experiment may take it. Starting here
        without that check would run both SUTs side by side.

        :param config: The configuration whose repetition has ended and whose SUT was stopped.
        """
        # find next sequence of benchmarks
        if not config.experiment_dict["benchmarker"]:
            config.benchmark_list = config.benchmark_list_template.copy()
            config.benchmarking_parameters_list = config.benchmarking_parameters_list_template.copy()
        self.client = 0
        config.reset_sut()
        config.sut_removing = True

    def _sut_still_removing(self, config) -> bool:
        """Whether the stopped SUT of a configuration is still being removed.

        Checked first in every pass for a configuration whose repetition ended
        (:meth:`_prepare_next_repetition`): a terminating SUT pod still has
        phase ``Running``, so the configuration must not be looked at before
        it is gone.

        :param config: Configuration to check.
        :return: True while the SUT exists; False once it is gone (the mark is
            then cleared) or if the configuration was not being removed.
        """
        if not getattr(config, 'sut_removing', False):
            return False
        if config.status.sut_exists():
            print(f"{config.configuration:30s}: still being removed")
            return True
        print(f"{config.configuration:30s}: starts again")
        config.sut_removing = False
        return False

    def _ended_jobs(self) -> set:
        """Names of benchmarker jobs this process has ended and deleted.

        A deleted job vanishes from the job list asynchronously. Both loops of
        :meth:`work_benchmark_list` ignore these jobs, so a job still listed
        right after its deletion is neither ended twice nor blocks the next
        round. Job names contain run, client and benchmark index, so they
        never repeat within an experiment.

        :return: The (mutable) set.
        """
        return self.__dict__.setdefault('_jobs_ended', set())

    def _store_finished_job_pod(self, job: str, pod: str) -> None:
        """Store logs of all containers and the description of a finished benchmarker pod.

        Once every file exists, the pod is remembered (see
        :func:`~bexhoma.cluster_calls.stored_pods`) and not inspected again
        in later passes. If a file is missing, the next pass tries again.

        :param job: Name of the job the pod belongs to (for the log).
        :param pod: Name of the pod (phase Succeeded or Failed).
        """
        if pod in stored_pods(self.cluster):
            return
        containers = [container for container in self.cluster.api.get_pod_containers(pod) if len(container) > 0]
        for container in containers:
            self.cluster.logger.debug(f"Store logs of job {job} pod {pod} container {container}")
            self.cluster.archive.store_pod_log(pod, container)
        if not self.cluster.archive.pod_description_exists(pod_name=pod):
            self.cluster.logger.debug(f"Store description of job {job} pod {pod}")
            self.cluster.archive.store_pod_description(pod_name=pod)
        if (containers
                and all(self.cluster.archive.pod_log_exists(pod, container) is True for container in containers)
                and self.cluster.archive.pod_description_exists(pod_name=pod) is True):
            stored_pods(self.cluster).add(pod)

    def _upload_ended_job_files(self, filenames: list) -> None:
        """Upload the files written by :meth:`end_benchmarking` for the jobs of one pass.

        One upload for all; if that fails, file by file as before: a
        connection's own config only warns, ``connections.config`` raises.

        :param filenames: Names collected in ``pending_uploads``.
        """
        filenames = list(dict.fromkeys(filenames))
        if not filenames:
            return
        try:
            self.upload_experiment_files(filenames)
            return
        except RuntimeError as exc:
            print("{:30s}: WARNING - joint upload failed, uploading one by one: {}".format("Experiment", exc))
        for filename in filenames:
            if filename == 'connections.config':
                self.upload_experiment_file(filename=filename)
                continue
            try:
                self.upload_experiment_file(filename=filename)
            except Exception as exc:
                print("{:30s}: WARNING - could not upload {}: {}".format("Experiment", filename, exc))

    def _run_parallel_steps(self, steps: list, summary: str, count=len) -> list:
        """Run the steps of one loop pass side by side, one per configuration.

        Up to :attr:`max_parallel_steps` at once (1 = one by one, in order, as
        before); see :func:`~bexhoma.parallel_steps.run_steps`.

        :param steps: Callables without arguments.
        :param summary: Line printed when more than one unit was done, with ``{}`` for the number.
        :param count: Number of units done, from the list of results.
        :return: The results, in the order of ``steps``.
        """
        started = time.monotonic()
        calls_started = CALL_STATS.snapshot()
        results = run_steps(steps, self.max_parallel_steps)
        done = count(results)
        if done > 1:
            print("{:30s}: {} in {:.1f}s ({} at once; {})".format(
                "Experiment", summary.format(done), time.monotonic() - started,
                max(1, min(self.max_parallel_steps, len(steps))), CALL_STATS.since(calls_started)))
        return results

    def warn_missing_reset_scripts(self) -> list:
        """Warn once per configuration when ``-ar`` is set but no reset will run.

        A configuration gets a warning when it has no reset script at all (the
        DBMS has none for this benchmark) or when a listed script is missing in
        its experiment folder (it would be skipped before every round).

        :return: Names of the configurations that got a warning.
        :rtype: list
        """
        if not self.resetscript_active:
            return []
        warned = []
        for config in self.configurations:
            scripts = list(config.resetscript)
            for client_round in config.experiment_dict.get('benchmarker') or []:
                for entry in client_round:
                    scripts += [s for s in entry.get('resetscript') or [] if s not in scripts]
            if not scripts:
                print(f"{config.configuration:30s}: WARNING - -ar is set, but there is no reset script for this DBMS and benchmark")
                warned.append(config.configuration)
                continue
            folder = self.experiments_configfolder + '/' + config.path_experiment_docker
            missing = [s for s in scripts if not os.path.isfile(folder + '/' + s)]
            if missing:
                print(f"{config.configuration:30s}: WARNING - reset scripts {missing} not found in {folder}, they will be skipped")
                warned.append(config.configuration)
        return warned

    #: Prefix of a post-load script → the step it performs (``-xii``, ``-xic``, ``-xis``).
    POST_LOAD_STEPS = {'initindexes': 'indexes', 'initconstraints': 'constraints', 'initstatistics': 'statistics'}

    def notice_missing_post_load_scripts(self) -> dict:
        """Tell at the start which requested post-load steps a DBMS has no script for.

        A step (indexes, constraints, statistics) whose script is not in the
        configuration's experiment folder is skipped at loading time without a
        message, like any listed script the folder does not have. A step the
        command line asks for is different: this notice says so before anything
        runs, so the run is not mistaken for one with the step.

        :return: Skipped steps per configuration.
        :rtype: dict[str, list[str]]
        """
        if not self.loading_is_active():
            return {}
        skipped = {}
        for config in self.configurations:
            if getattr(config, 'loading_deactivated', False):
                continue
            folder = self.experiments_configfolder + '/' + config.path_experiment_docker
            for script in config.indexscript or []:
                step = next((name for prefix, name in self.POST_LOAD_STEPS.items() if script.startswith(prefix)), None)
                if step and not os.path.isfile(folder + '/' + script):
                    skipped.setdefault(config.configuration, []).append(step)
        for configuration, steps in skipped.items():
            print(f"{configuration:30s}: no script for {', '.join(steps)} in this DBMS, skipped")
        return skipped

    def _next_round_position(self, config) -> Optional[tuple[int, int]]:
        """Return the client round a configuration runs next, as ``(repetition, client)``.

        A configuration whose rounds of this repetition are all submitted runs
        round 1 of its next repetition, if there is one.

        :param config: The configuration.
        :return: ``(repetition, client)``, both 1-based; None when it runs no
            further round, or uses the legacy ``benchmark_list``.
        :rtype: tuple[int, int] or None
        """
        if config.experiment_done:
            return None
        rounds = config.experiment_dict.get("benchmarker") or []
        if not rounds:
            return None
        experiment_run = config.num_experiment_to_apply_done + 1
        if config.client <= len(rounds):
            return (experiment_run, config.client)
        if experiment_run < config.num_experiment_to_apply:
            return (experiment_run + 1, 1)
        return None

    def _release_tenant_rounds(self, tenants_ready: dict) -> list:
        """Return the container tenants whose next client round starts now.

        With ``tenant_per == 'container'`` every tenant is a configuration of its
        own. A tenant that could start its next round only reports it (in
        ``tenants_ready``); the round starts when every tenant that still has to
        run this round, or an earlier one, is ready for it. All tenants of the
        round then submit in the same pass, so their reset scripts run side by
        side and none runs while another tenant still benchmarks. A tenant
        that drops out (done, or no rounds left) is not waited for.

        :param tenants_ready: Configuration name -> ``(repetition, client)`` of
            the round it is ready for, collected in this pass only: a tenant
            that is not ready in a pass (e.g. unhealthy) is not counted.
        :return: The configurations to submit now, in the order of
            :attr:`configurations`.
        :rtype: list
        """
        released = []
        for position in sorted(set(tenants_ready.values())):
            pending = [config for config in self.configurations
                       if (p := self._next_round_position(config)) is not None and p <= position]
            waiting_for = [config.configuration for config in pending
                           if tenants_ready.get(config.configuration) != position]
            if waiting_for:
                for name, ready in tenants_ready.items():
                    if ready == position:
                        print("{:30s}: waits for tenants {} to be ready for round {}".format(
                            name, ", ".join(waiting_for), position[1]))
                continue
            print(f"#### Starting round {position[1]} of repetition {position[0]}")
            released += pending
        return released

    def _queue_round(self, config, app: str, submit_batch: MetricFetchBatch) -> functools.partial:
        """Set the pod counters of a configuration's next client round and return its submission.

        Experiment dict path. Advances ``config.client``; the returned step
        runs :meth:`_submit_round` side by side with the rounds of the other
        configurations of the pass.

        :param config: The configuration; ``config.client`` names the round to start.
        :param app: App name of the cluster, part of the counter keys.
        :param submit_batch: Batch for the loading-metric fetches.
        :return: The submission step.
        :rtype: functools.partial
        """
        client = str(config.client)
        experiment_run = str(config.num_experiment_to_apply_done + 1)
        client_round = config.experiment_dict["benchmarker"][config.client - 1]
        config.client += 1
        is_first_in_round = config.client > self.client
        if is_first_in_round:
            print("{:30s}: Reset experiment counter. This is first run of client number {}.".format("Experiment", config.client - 1))
            self.client = config.client
        # Round counter is per-configuration: initialize for every config so
        # each SUT's pods find their own key already set in Redis.
        round_idx = config.client - 2  # 0-based index of the round just started
        benchmarker_rounds = config.experiment_dict.get("benchmarker") or []
        if round_idx < len(benchmarker_rounds):
            total_round_pods = sum(entry["parallelism"] for entry in benchmarker_rounds[round_idx])
        else:
            total_round_pods = 0
        round_counter_key = f'{app}-benchmarker-podcount-round-{experiment_run}-{client}-{config.configuration}-{self.code}'
        self.cluster.queue.set_pod_counter(queue=round_counter_key, value=total_round_pods)
        print("{:30s}: Round pod counter {} initialized to {}.".format("Experiment", round_counter_key, total_round_pods))
        if is_first_in_round and self.tenant_per == 'container':
            # Experiment counter spans all configurations so every
            # container-tenancy pod waits for the full cross-SUT cohort.
            total_exp_pods = sum(
                sum(entry["parallelism"] for entry in c_rounds[round_idx])
                for c in self.configurations
                for c_rounds in [c.experiment_dict.get("benchmarker") or []]
                if round_idx < len(c_rounds)
            )
            exp_bm_key = f'{app}-benchmarker-podcount-exp-{self.code}'
            self.cluster.queue.set_pod_counter(queue=exp_bm_key, value=total_exp_pods)
            print("{:30s}: Benchmarker experiment counter {} initialized to {}.".format("Experiment", exp_bm_key, total_exp_pods))
        print(f"{config.configuration:30s}: benchmarks done {config.num_experiment_to_apply_done} of {config.num_experiment_to_apply}. This will be client {client}")
        # counters are set; the jobs of all configurations are submitted together after the loop
        return functools.partial(
            self._submit_round, config, client_round, experiment_run, client,
            round_counter_key, submit_batch)

    def _submit_round(self, config, client_round: list, experiment_run: str, client: str,
                      round_counter_key: str, fetch_batch: MetricFetchBatch) -> None:
        """Submit the benchmarker jobs of one client round of a configuration (experiment dict path).

        Runs side by side with the rounds of other configurations; the round
        and experiment pod counters are set before (in the loop).

        :param config: The configuration.
        :param client_round: Its entries of ``experiment_dict['benchmarker']`` for this round.
        :param experiment_run: Repetition, 1-based, as string.
        :param client: Client round, 1-based, as string.
        :param round_counter_key: Redis key of the round pod counter.
        :param fetch_batch: Batch for the loading-metric fetches.
        """
        for bm_idx, bench_entry in enumerate(client_round):
            benchmark_index = bm_idx + 1
            connection = f"{config.configuration}-{experiment_run}-{client}-{benchmark_index}".lower()
            print(f"{connection:30s}: start benchmarking (benchmark_run={benchmark_index})")
            reset_seconds = 0
            reset_failed = None                 # None: no reset ran for this entry
            if self.resetscript_active and bench_entry.get("resetscript"):
                reset_seconds = config.loader.exec_reset_script(
                    f'reset_{experiment_run}_{client}_{benchmark_index}',
                    bench_entry["resetscript"])
                reset_failed = config.loader.last_reset_failed
            if bench_entry.get("parameters"):
                # Assign directly to avoid the side effect in
                # set_benchmarking_parameters() that overwrites
                # experiment_dict["benchmarker"][0], which would
                # corrupt subsequent -nc repetitions.
                config.benchmarking_parameters = bench_entry["parameters"].copy()
            config.runner.run_pod(
                JobSpec(connection=connection, configuration=config.configuration, client=client,
                        parallelism=bench_entry["parallelism"], benchmark_run=str(benchmark_index),
                        template_override=bench_entry.get("template", "")),
                reset_seconds=reset_seconds,
                reset_failed=reset_failed,
                fetch_batch=fetch_batch,
            )
        # Timed from here, not from the counter, so that reset
        # scripts run before submission do not count.
        self._benchmark_rounds_starting[config.configuration] = (round_counter_key, datetime.now(timezone.utc).replace(tzinfo=None))

    def _submit_legacy_round(self, config, parallelism: int, benchmarking_parameters: Optional[dict],
                             experiment_run: str, client: str, round_counter_key: str,
                             fetch_batch: MetricFetchBatch) -> None:
        """Submit the benchmarker job of one round of a configuration (legacy ``benchmark_list`` path).

        :param config: The configuration.
        :param parallelism: Number of benchmarker pods.
        :param benchmarking_parameters: Parameters of this round, or None to keep the current ones.
        :param experiment_run: Repetition, 1-based, as string.
        :param client: Client round, 1-based, as string.
        :param round_counter_key: Redis key of the round pod counter.
        :param fetch_batch: Batch for the loading-metric fetches.
        """
        reset_seconds = 0
        reset_failed = None                     # None: no reset ran for this round
        if self.resetscript_active and config.resetscript:
            reset_seconds = config.loader.exec_reset_script(
                f'reset_{experiment_run}_{client}', config.resetscript)
            reset_failed = config.loader.last_reset_failed
        if benchmarking_parameters is not None:
            print(f"{config.configuration:30s}: we will change parameters of benchmark as {benchmarking_parameters}")
            config.set_benchmarking_parameters(**benchmarking_parameters)
        connection = (config.configuration+'-'+experiment_run+'-'+client).lower()
        print(f"{connection:30s}: start benchmarking")
        config.runner.run_pod(
            JobSpec(connection=connection, configuration=config.configuration, client=client, parallelism=parallelism),
            reset_seconds=reset_seconds, reset_failed=reset_failed, fetch_batch=fetch_batch)
        self._benchmark_rounds_starting[config.configuration] = (round_counter_key, datetime.now(timezone.utc).replace(tzinfo=None))

    def _end_finished_jobs(self, config, end_batch: MetricFetchBatch, end_uploads: list) -> tuple:
        """Store the pods of a configuration's benchmarker jobs and end the jobs that succeeded.

        Runs side by side with the other configurations of the pass.

        :param config: The configuration.
        :param end_batch: Batch for the benchmarking-metric fetches.
        :param end_uploads: Collects the files to upload before ``end_batch`` runs.
        :return: ``(running, incomplete, ended)``: a job is listed, a job has
            not succeeded yet, names of the jobs ended and deleted now.
        """
        running = False
        incomplete = False
        ended = []
        app = self.cluster.appname
        component = 'benchmarker'
        configuration = config.configuration
        # jobs already ended and deleted by this process may still be listed
        jobs = [job for job in (self.cluster.jobs.get_jobs(app, component, self.code, configuration) or [])
                if job not in self._ended_jobs()]
        # all pods to these jobs
        pods = self.cluster.jobs.get_job_pods(app, component, self.code, configuration) or []
        # status per job
        for job in jobs:
            running = True
            # status per pod
            for p in pods:
                if p not in stored_pods(self.cluster) and not self.cluster.archive.pod_log_exists(p):
                    status = self.cluster.api.get_pod_status(p)
                    self.cluster.logger.debug(f'job-pod {p} has status {status}')
                    if status == 'Succeeded' or status == 'Failed':
                        self._store_finished_job_pod(job, p)
            success = self.cluster.jobs.get_job_status(job)
            self.cluster.logger.debug(f'job {job} has success status {success}')
            if not success:
                # a job in Kubernetes' terminal Failed condition (e.g. backoffLimit 0) never succeeds:
                # it is ended like a finished one, so the run goes on instead of waiting for it forever
                if not self.cluster.jobs.get_job_failed(job):
                    incomplete = True
                    continue
                reason = f"Benchmarking job {job} for {configuration} reached Kubernetes' terminal Failed condition"
                print(f"{'Experiment':30s}: {reason}")
                self._record_runtime_failure(reason)
            # status per pod
            for p in pods:
                status = self.cluster.api.get_pod_status(p)
                self.cluster.logger.debug(f'job-pod {p} has status {status}')
                if status == 'Succeeded' or status == 'Failed':
                    self._store_finished_job_pod(job, p)
                    self.cluster.delete_pod(p)
            self.end_benchmarking(job, config, fetch_batch=end_batch, pending_uploads=end_uploads)
            self.cluster.jobs.delete_job(job)
            self._ended_jobs().add(job)
            config.host.check_volumes()
            ended.append(job)
        return running, incomplete, ended

    def _follow_up_wait(self, current: int, reason: str) -> int:
        """Shorten the next wait of the main loop after a step that needs no cluster change.

        :param current: The next wait as planned so far.
        :param reason: Why, for the debug log.
        :return: The next wait: :data:`FOLLOW_UP_WAIT_SECONDS`, unless
            :data:`MAX_FOLLOW_UP_WAITS_IN_A_ROW` short waits came before.
        """
        if self.__dict__.get('_follow_up_waits_in_a_row', 0) >= MAX_FOLLOW_UP_WAITS_IN_A_ROW:
            return current
        self.cluster.logger.debug(f"next loop pass without waiting: {reason}")
        return min(current, FOLLOW_UP_WAIT_SECONDS)

    def _leaves_sut_running(self, config, stop_after_starting: bool, stop_after_benchmarking: bool) -> bool:
        """Whether this repetition of a configuration ends with its SUT left running.

        Only the last repetition may (``-ks yes``, the default in modes load
        and start); earlier ones stop and restart the SUT like any run, so
        ``-nc`` is honoured. ``-m start`` stops before loading and never
        repeats. A SUT another configuration waits for is stopped instead of
        kept (see :meth:`_waits_for_slot`), so under a cap only the last
        configurations to finish keep theirs.

        :param config: The configuration whose repetition has run all its benchmarks.
        :param stop_after_starting: As in :meth:`work_benchmark_list`.
        :param stop_after_benchmarking: As in :meth:`work_benchmark_list`.
        :return: True to keep the SUT, False to stop it (and start the next repetition, if any).
        :rtype: bool
        """
        if not stop_after_benchmarking:
            return False
        if not stop_after_starting and config.num_experiment_to_apply_done + 1 < config.num_experiment_to_apply:
            return False
        waiting = self._waits_for_slot(config)
        if waiting is not None:
            print(f"{config.configuration:30s}: stopped instead of kept, {waiting} waits for its slot")
            self.workload.setdefault('sut_stopped', {})[config.configuration] = (
                f"stopped instead of kept: {waiting} waited for its slot")
            if stop_after_starting:
                # -m start never repeats: the stop below must not start it again
                config.num_experiment_to_apply_done = config.num_experiment_to_apply - 1
            return False
        return True

    def work_benchmark_list(self, intervals: int = 30, stop_after_starting: bool = False, stop_after_loading: bool = False, stop_after_benchmarking: bool = False) -> None:
        """
        Run typical workflow:

        1) start SUT
        2) start monitoring
        3) start loading (at first scripts (schema or loading via pull), then optionally parallel loading pods)
        4) run benchmarker jobs corresponding to list given via add_benchmark_list()
        5) remove everything when done

        Every pass looks at each configuration once and hands it to the step of
        its phase (:meth:`_work_on_configuration`), then submits the rounds of
        the pass and ends the finished benchmarker jobs.

        If ``self.max_experiment_minutes`` is set (via ``--experiment-timeout``),
        the elapsed wall-clock time is checked at every iteration; once it is
        reached, the experiment is aborted via :meth:`remove_experiment` and this
        method returns early, regardless of which phase is currently running.

        :param intervals: Seconds to wait before checking change of status
        :param stop_after_starting: stops after phase 2)
        :param stop_after_loading: stops after phase 3)
        :param stop_after_benchmarking: stops after phase 4) This tells if SUT should not be removed when all benchmarking has finished. Set to True if we want to have loaded SUTs for inspection.
        """
        self._note_cluster_monitoring()
        self._store_experiment_dicts()
        intervals_wait = 0
        do = True
        experiment_start_time = datetime.now(timezone.utc).replace(tzinfo=None)
        self._follow_up_waits_in_a_row = 0
        while do:
            self.wait(intervals_wait)
            if 0 < intervals and intervals_wait < intervals:
                self._follow_up_waits_in_a_row += 1
            else:
                self._follow_up_waits_in_a_row = 0
            pass_started = time.monotonic()
            pass_calls_started = CALL_STATS.snapshot()
            if self._experiment_timed_out(experiment_start_time):
                return
            # a step of this pass may shorten the next wait (see _follow_up_wait())
            loop_pass = LoopPass(intervals, self._sut_pod_counts())
            for config in self.configurations:
                if not self._work_on_configuration(config, loop_pass, stop_after_starting, stop_after_benchmarking):
                    return
            # queued after the loop, so that no tenant is looked at again in this pass
            # while the jobs of its released round are not submitted yet
            for config in self._release_tenant_rounds(loop_pass.tenants_ready):
                loop_pass.submissions.append(self._queue_round(config, self.cluster.appname, loop_pass.submit_batch))
                loop_pass.benchmark_submitted = True
            self._run_parallel_steps(loop_pass.submissions, "submitted {} benchmark rounds")
            loop_pass.submit_batch.run(self.max_parallel_fetches)
            running, incomplete = self._end_jobs_of_pass(loop_pass)
            intervals_wait = loop_pass.intervals_wait
            print("{:30s}: took {:.1f}s ({})".format(
                "Loop pass", time.monotonic() - pass_started, CALL_STATS.since(pass_calls_started)))
            do = self._loop_goes_on(running, incomplete, loop_pass.benchmark_submitted, stop_after_starting)

    def _note_cluster_monitoring(self) -> None:
        """Note whether a Prometheus server runs in the cluster (``cluster.components.monitor_cluster_exists``)."""
        if self.cluster.components.is_monitoring_healthy():
            self.cluster.components.monitor_cluster_exists = True
            print("{:30s}: is running".format("Cluster monitoring"))
        else:
            self.cluster.components.monitor_cluster_exists = False

    def _store_experiment_dicts(self) -> None:
        """Write the experiment dict of every configuration with jobs to the result folder."""
        for config in self.configurations:
            if config.experiment_dict["loader"] or config.experiment_dict["benchmarker"]:
                filename = f"bexhoma-experiment-dict-{config.configuration}-{self.code}.json".lower()
                filepath = self.result_filename_local(filename)
                with open(filepath, 'w') as _f:
                    json.dump(config.experiment_dict, _f, indent=2)

    def _experiment_timed_out(self, experiment_start_time: datetime) -> bool:
        """Abort the experiment once ``--experiment-timeout`` is reached.

        :param experiment_start_time: Start of the main loop (naive UTC).
        :return: True if the experiment was aborted and removed.
        """
        if self.max_experiment_minutes is None:
            return False
        elapsed_minutes = (datetime.now(timezone.utc).replace(tzinfo=None) - experiment_start_time).total_seconds() / SECONDS_PER_MINUTE
        if elapsed_minutes < self.max_experiment_minutes:
            return False
        print("{:30s}: exceeded maximum timeout of {} minutes ({:.1f} elapsed) - stopping and removing all components".format("Experiment", self.max_experiment_minutes, elapsed_minutes))
        self._record_runtime_failure(
            f"Experiment ended by --experiment-timeout after {self.max_experiment_minutes} minutes")
        self.remove_experiment()
        return True

    def _sut_pod_counts(self) -> dict:
        """Count the running and pending SUT pods of this experiment and of the cluster.

        :return: Counts by ``experiment_running``, ``experiment_pending``, ``cluster_running``, ``cluster_pending``.
        :rtype: dict
        """
        return {
            'experiment_running': len(self.cluster.api.get_pods(app=self.appname, component='sut', experiment=self.code, status='Running')),
            'experiment_pending': len(self.cluster.api.get_pods(app=self.appname, component='sut', experiment=self.code, status='Pending')),
            'cluster_running': len(self.cluster.api.get_pods(app=self.appname, component='sut', status='Running')),
            'cluster_pending': len(self.cluster.api.get_pods(app=self.appname, component='sut', status='Pending')),
        }

    @staticmethod
    def _has_rounds_left(config) -> bool:
        """Whether a configuration still has a benchmark round to run in this repetition.

        :param config: The configuration.
        """
        return bool(
            (config.experiment_dict["benchmarker"] and config.client <= len(config.experiment_dict["benchmarker"]))
            or len(config.benchmark_list) > 0
        )

    def _work_on_configuration(self, config, loop_pass: LoopPass, stop_after_starting: bool, stop_after_benchmarking: bool) -> bool:
        """Do the next step of one configuration in a pass of the main loop.

        By phase: a SUT being removed between repetitions, a SUT not running
        yet (:meth:`_work_on_sut_not_running`), loading not started yet
        (:meth:`_start_loading_when_ready`), loading (:meth:`_print_loading_progress`),
        loaded (:meth:`_work_on_loaded`).

        :param config: The configuration.
        :param loop_pass: State of this pass.
        :param stop_after_starting: As in :meth:`work_benchmark_list`.
        :param stop_after_benchmarking: As in :meth:`work_benchmark_list`.
        :return: False if the experiment was aborted, True otherwise.
        """
        # a SUT stopped between repetitions: wait until it is gone
        if getattr(config, 'sut_removing', False):
            if not self._sut_still_removing(config):
                # gone: start it in the next pass, with fresh pod counts for the caps
                loop_pass.intervals_wait = self._follow_up_wait(loop_pass.intervals_wait, f"{config.configuration} SUT removed")
            return True
        if not config.status.sut_running():
            return self._work_on_sut_not_running(config, loop_pass)
        # check if loading is done
        config.loader.check()
        if self._abort_loading_if_needed(config, datetime.now(timezone.utc).replace(tzinfo=None)):
            return False
        self._note_image_pull_waits(config)
        if not config.loading_started and not self._start_loading_when_ready(config):
            return True
        # a load that ended before it ran (start_exec: refused -xld, failed upload) counts
        # as finished, so abort here, before a benchmark starts against an empty database
        if config.loading_failed_fatal and self._abort_loading_if_needed(config, datetime.now(timezone.utc).replace(tzinfo=None)):
            return False
        if config.loading_finished and self._has_rounds_left(config) and self._waits_for_monitoring(config):
            return True
        self._store_init_job_pods(config)
        if self.tenant_per == 'container' and not config.loading_finished:
            self._start_tenant_phase(config)
        if config.loading_finished:
            self._work_on_loaded(config, loop_pass, stop_after_starting, stop_after_benchmarking)
        else:
            self._print_loading_progress(config)
        return True

    def _work_on_sut_not_running(self, config, loop_pass: LoopPass) -> bool:
        """Start the SUT of a configuration, if no cap holds it back.

        :param config: The configuration, whose SUT does not run.
        :param loop_pass: State of this pass; counts the started SUT.
        :return: False if the experiment was aborted, True otherwise.
        """
        if self._abort_loading_if_needed(config, datetime.now(timezone.utc).replace(tzinfo=None)):
            return False
        if config.experiment_done:
            return True
        if config.status.sut_pending():
            print(f"{config.configuration:30s}: is pending")
            return True
        if self._sut_slot_free(config, loop_pass):
            print(f"{config.configuration:30s}: will start now")
            if not self._start_sut_or_abort(config):
                return False
            loop_pass.count_started_sut(config)
        return True

    def _sut_slot_free(self, config, loop_pass: LoopPass) -> bool:
        """Whether a configuration may start its SUT now: ``-mse``, ``-ms`` and ``max_sut_dbms`` are checked.

        Every cap that holds it back is printed.

        :param config: The configuration.
        :param loop_pass: State of this pass, with the SUT pods counted at its start and started in it.
        """
        pods = loop_pass.pods
        free = True
        if self.max_sut is not None:
            if pods['experiment_running'] + pods['experiment_pending'] >= self.max_sut:
                print(f"{config.configuration:30s}: has to wait - {pods['experiment_running']} running and {pods['experiment_pending']} pending pods: max is {self.max_sut} pods per experiment")
                free = False
        if self.cluster.max_sut is not None:
            if pods['cluster_running'] + pods['cluster_pending'] >= self.cluster.max_sut:
                print(f"{config.configuration:30s}: has to wait - {pods['cluster_running']} running and {pods['cluster_pending']} pending pods: max is {self.cluster.max_sut} pods per cluster")
                free = False
        if config.max_sut_dbms is not None:
            dbms_type = config.docker
            num_running_dbms = len(self.cluster.api.get_pods(app=self.appname, component='sut', dbms=dbms_type, status='Running'))
            num_pending_dbms = len(self.cluster.api.get_pods(app=self.appname, component='sut', dbms=dbms_type, status='Pending'))
            if num_running_dbms + num_pending_dbms + loop_pass.pending_dbms.get(dbms_type, 0) >= config.max_sut_dbms:
                print(f"{config.configuration:30s}: has to wait - {num_running_dbms} running and {num_pending_dbms} pending pods of dbms {dbms_type}: max is {config.max_sut_dbms} pods per dbms")
                free = False
        return free

    def _waits_for_monitoring(self, config) -> bool:
        """Start the monitoring of a configuration that needs it and does not have it yet.

        :param config: The configuration.
        :return: True while the configuration waits for its monitoring.
        """
        if not config.monitoring_active or config.status.monitoring_running():
            return False
        print(f"{config.configuration:30s}: waits for monitoring")
        if not config.status.monitoring_pending():
            config.lifecycle.start_monitoring()
        return True

    def _waits_for_health(self, config, ready: str = '') -> bool:
        """Whether a running SUT, or one of its workers, has not passed its health check yet.

        :param config: The configuration.
        :param ready: Printed for a healthy running SUT, if given.
        :return: True while the configuration waits for a health check.
        """
        if config.status.sut_running():
            if not config.status.sut_healthy():
                print(f"{config.configuration:30s}: waits for health check to succeed")
                return True
            if not config.status.workers_healthy():
                print(f"{config.configuration:30s}: waits for health check of workers to succeed")
                return True
            if ready:
                print(f"{config.configuration:30s}: {ready}")
        return False

    @staticmethod
    def _delay_prepare(config) -> int:
        """Seconds a started SUT gets before it is loaded or benchmarked (``delay_prepare`` of the DBMS, default 60).

        :param config: The configuration.
        """
        delay = 60
        if 'delay_prepare' in config.dockertemplate:
            # config demands other delay
            delay = config.dockertemplate['delay_prepare']
        return delay

    def _start_loading_when_ready(self, config) -> bool:
        """Start loading a configuration once its monitoring, health checks and delay allow it.

        :param config: The configuration, not loading yet.
        :return: True if loading started (or the tenant is ready for it), False while it waits.
        """
        if self._has_rounds_left(config) and self._waits_for_monitoring(config):
            return False
        if self._waits_for_health(config, ready="is not loaded yet"):
            return False
        now = datetime.now(timezone.utc).replace(tzinfo=None)
        if config.loading_after_time is not None:
            if now < config.loading_after_time:
                print("{:30s}: will start loading but not before {}".format(config.configuration, config.loading_after_time.strftime('%Y-%m-%d %H:%M:%S')))
                return False
        else:
            delay = self._delay_prepare(config)
            if delay > 0:
                config.loading_after_time = now + timedelta(seconds=delay)
                print("{:30s}: will start loading but not before {} (that is in {} secs)".format(config.configuration, config.loading_after_time.strftime('%Y-%m-%d %H:%M:%S'), delay))
                return False
        if self.tenant_per == 'container':
            # this container has to wait for others
            config.tenant_ready_to_load = True
        else:
            self._start_loader(config)
        return True

    @staticmethod
    def _start_loader(config) -> None:
        """Run the loading scripts of a configuration and, if it has them, start its loader pods.

        :param config: The configuration.
        """
        if config.loading_active:
            config.loader.start_exec()
            config.loader.start_pod(parallelism=config.num_loading, num_pods=config.num_loading_pods)
        else:
            config.loader.start_exec()

    def _store_init_job_pods(self, config) -> None:
        """Store logs and description of the init job pods of a configuration that succeeded.

        :param config: The configuration.
        """
        pods = self.cluster.jobs.get_job_pods(app=self.cluster.appname, component='init', experiment=self.code, configuration=config.configuration)
        for pod in pods:
            status = self.cluster.api.get_pod_status(pod)
            self.cluster.logger.debug(f"Pod {pod} has status {status}")
            if status == "Succeeded":
                self.cluster.logger.debug(f"Store logs of starter job pod {pod}")
                self.cluster.archive.store_pod_log(pod_name=pod)
                if not self.cluster.archive.pod_description_exists(pod_name=pod):
                    self.cluster.logger.debug(f"Store description of pod {pod}")
                    self.cluster.archive.store_pod_description(pod_name=pod)

    def _start_tenant_phase(self, config) -> None:
        """Container tenancy: start loading, or indexing, of all tenants once every tenant is ready for it.

        :param config: A tenant whose loading has not finished: loading starts
            unless it has started, otherwise indexing, unless it has started.
        """
        if not config.tenant_started_to_load:
            if all(config_tmp.tenant_ready_to_load for config_tmp in self.configurations):
                self._start_tenants_loading()
        elif not config.tenant_started_to_index:
            if all(config_tmp.tenant_ready_to_index for config_tmp in self.configurations):
                self._start_tenants_indexing()

    def _start_tenants_loading(self) -> None:
        """Container tenancy: set the experiment-wide loader counters and start loading all tenants."""
        print("#### Starting to load")
        # Initialize experiment-level loader counter to total loading pods
        # across all configurations (count-down to zero). A configuration
        # with several parallel loader entries (experiment_dict['loader'])
        # contributes the sum of all its entries' pod counts, not just the
        # primary entry's num_loading_pods.
        total_loading_pods = sum(
            (sum(
                entry.get('num_pods', entry.get('parallelism', 1))
                for entry in config_tmp.experiment_dict['loader']
            ) if config_tmp.experiment_dict['loader'] else config_tmp.num_loading_pods)
            for config_tmp in self.configurations
            if config_tmp.loading_active
        )
        app_name = self.cluster.appname
        exp_loader_key = f'{app_name}-loader-podcount-exp-{self.code}'
        self.cluster.queue.set_pod_counter(queue=exp_loader_key, value=total_loading_pods)
        exp_gen_key = f'{app_name}-generator-podcount-exp-{self.code}'
        self.cluster.queue.set_pod_counter(queue=exp_gen_key, value=total_loading_pods)
        for config_tmp in self.configurations:
            config_tmp.tenant_started_to_load = True
            self._start_loader(config_tmp)

    def _start_tenants_indexing(self) -> None:
        """Container tenancy: run the index scripts of all tenants."""
        print("#### Starting to index")
        for config_tmp in self.configurations:
            config_tmp.tenant_started_to_index = True
            try:
                config_tmp.loader.load_data(scripts=config_tmp.indexscript, time_offset=config_tmp.time_loading, time_start_int=config_tmp.time_loading_start, script_type='index')
            except RuntimeError as exc:
                print(f"{config_tmp.configuration:30s}: index script upload failed: {exc}")
                config_tmp.loading_finished = True
                config_tmp.loading_active = False

    def _print_loading_progress(self, config) -> None:
        """Print that a configuration is loading, with the parallel loading jobs done if it has several.

        :param config: The configuration.
        """
        progress = ""
        if len(config.experiment_dict['loader']) > 1:
            sut_labels = self.cluster.api.get_pods_labels(
                app=self.cluster.appname, component='sut',
                experiment=self.code, configuration=config.configuration)
            if len(sut_labels) > 0:
                labels = next(iter(sut_labels.values()))
                num_data_jobs = labels.get('num_data_jobs')
                num_data_jobs_ready = labels.get('num_data_jobs_ready', '0')
                if num_data_jobs:
                    progress = f" ({num_data_jobs_ready}/{num_data_jobs} parallel loading jobs done)"
        print(f"{config.configuration:30s}: is loading{progress}")

    def _waits_before_benchmarking(self, config) -> bool:
        """Whether a loaded configuration waits before its first round: a SUT started from a PVC gets ``delay_prepare``.

        :param config: The configuration, loaded.
        :return: True while it waits.
        """
        now = datetime.now(timezone.utc).replace(tzinfo=None)
        if config.loading_after_time is None:
            # we have started from PVC
            delay = self._delay_prepare(config)
            if delay > 0:
                config.loading_after_time = now + timedelta(seconds=delay)
                print("{:30s}: will start benchmarking but not before {} (that is in {} secs)".format(config.configuration, config.loading_after_time.strftime('%Y-%m-%d %H:%M:%S'), delay))
                return True
        elif not now >= config.loading_after_time:
            # system might not be ready yet
            print("{:30s}: will start benchmarking but not before {}".format(config.configuration, config.loading_after_time.strftime('%Y-%m-%d %H:%M:%S')))
            return True
        return False

    def _work_on_loaded(self, config, loop_pass: LoopPass, stop_after_starting: bool, stop_after_benchmarking: bool) -> None:
        """Start the next benchmark round of a loaded configuration, or end its repetition after the last one.

        :param config: The configuration, loaded.
        :param loop_pass: State of this pass; collects the round submissions.
        :param stop_after_starting: As in :meth:`work_benchmark_list`.
        :param stop_after_benchmarking: As in :meth:`work_benchmark_list`.
        """
        if self._waits_for_health(config):
            return
        if self._waits_before_benchmarking(config):
            return
        if self._has_rounds_left(config) and self._waits_for_monitoring(config):
            return
        app = self.cluster.appname
        if self._has_active_jobs(config, loop_pass):
            return
        if config.experiment_dict["benchmarker"] and config.client <= len(config.experiment_dict["benchmarker"]):
            if self.tenant_per == 'container':
                # a container tenant starts a round, and its reset, only together
                # with the other tenants: released after this loop
                loop_pass.tenants_ready[config.configuration] = self._next_round_position(config)
                return
            # experiment dict path: submit all parallel entries in this client round
            loop_pass.submissions.append(self._queue_round(config, app, loop_pass.submit_batch))
            loop_pass.benchmark_submitted = True
        elif not config.experiment_dict["benchmarker"] and len(config.benchmark_list) > 0:
            loop_pass.submissions.append(self._queue_legacy_round(config, app, loop_pass.submit_batch))
            loop_pass.benchmark_submitted = True
        elif not self._leaves_sut_running(config, stop_after_starting, stop_after_benchmarking):
            self._stop_repetition(config)
        else:
            self._keep_sut(config)

    def _has_active_jobs(self, config, loop_pass: LoopPass) -> bool:
        """Whether benchmarker jobs of a configuration are still listed; a round that did not start is skipped.

        Defers benchmark submission and stop_sut() while any jobs exist,
        whether still running or succeeded-but-not-yet-cleaned-up.
        end_benchmarking() runs after the pass (:meth:`_end_jobs_of_pass`);
        stop_sut() must not fire until it has processed all completed jobs
        and deleted them.

        :param config: The configuration.
        :param loop_pass: State of this pass; a skipped round shortens its wait.
        """
        # jobs already ended and deleted by this process may still be listed
        active_jobs = [
            job for job in (self.cluster.jobs.get_jobs(self.cluster.appname, 'benchmarker', self.code, configuration=config.configuration) or [])
            if job not in self._ended_jobs()]
        if not active_jobs:
            return False
        if any(not self.cluster.jobs.get_job_status(j) for j in active_jobs):
            if self._skip_benchmark_round_if_not_started(config, active_jobs, datetime.now(timezone.utc).replace(tzinfo=None)):
                loop_pass.intervals_wait = self._follow_up_wait(loop_pass.intervals_wait, f"{config.configuration} round skipped")
                return True
            print(f"{config.configuration:30s}: has running benchmarks")
        return True

    def _queue_legacy_round(self, config, app: str, submit_batch: MetricFetchBatch) -> functools.partial:
        """Set the pod counters of a configuration's next round and return its submission (legacy ``benchmark_list`` path).

        :param config: The configuration; its ``benchmark_list`` holds the parallelism of the next round.
        :param app: App name of the cluster, part of the counter keys.
        :param submit_batch: Batch for the loading-metric fetches.
        :return: The submission step.
        :rtype: functools.partial
        """
        parallelism = config.benchmark_list.pop(0)
        client = str(config.client)
        experiment_run = str(config.num_experiment_to_apply_done + 1)
        config.client = config.client+1
        is_first_in_round = config.client > self.client
        if is_first_in_round:
            # this is the first instance of the next benchmark run
            print("{:30s}: Reset experiment counter. This is first run of client number {}.".format("Experiment", config.client-1))
            self.client = config.client
        # Initialize round counter for this config (always, per-config key).
        round_counter_key = f'{app}-benchmarker-podcount-round-{experiment_run}-{client}-{config.configuration}-{self.code}'
        self.cluster.queue.set_pod_counter(queue=round_counter_key, value=parallelism)
        if is_first_in_round and self.tenant_per == 'container':
            # Container tenancy uses experiment_dict; this legacy path
            # falls back to the current config's parallelism only.
            exp_bm_key = f'{app}-benchmarker-podcount-exp-{self.code}'
            self.cluster.queue.set_pod_counter(queue=exp_bm_key, value=parallelism)
            print("{:30s}: Benchmarker experiment counter {} initialized to {}.".format("Experiment", exp_bm_key, parallelism))
        print(f"{config.configuration:30s}: benchmarks done {config.num_experiment_to_apply_done} of {config.num_experiment_to_apply}. This will be client {client}")
        benchmarking_parameters = None
        if len(config.benchmarking_parameters_list) > 0:
            benchmarking_parameters = config.benchmarking_parameters_list.pop(0)
        return functools.partial(
            self._submit_legacy_round, config, parallelism, benchmarking_parameters,
            experiment_run, client, round_counter_key, submit_batch)

    def _sut_pods_with_containers(self, config) -> list:
        """The pods of a configuration's SUT, each with the containers of its manifest.

        The pods of the SUT's Deployments, StatefulSets and Jobs, each with
        the containers and init containers of its manifest (``deployment_infos``).

        :param config: The configuration.
        :return: ``(pod, info)`` pairs.
        :rtype: list
        """
        app = self.cluster.appname
        infos = config.deployment_infos
        pods_with_containers = []
        for deployment, info in infos.get('deployment', {}).items():
            for pod in self.cluster.api.get_pods(app, deployment, self.code, config.configuration):
                pods_with_containers.append((pod, info))
        # a Job's pods carry the component label of a StatefulSet (e.g. CockroachDB's
        # cluster-init job, component=worker): found by the Job's name, they are kept
        # out of the StatefulSet's pods
        job_pods = []
        for info in infos.get('job', {}).values():
            for pod in self.cluster.jobs.get_job_pods(app=app, experiment=self.code, configuration=config.configuration, jobname=info['name']) or []:
                job_pods.append((pod, info))
        job_pod_names = {pod for pod, _ in job_pods}
        for statefulset, info in infos.get('statefulset', {}).items():
            for pod in config.get_worker_pods(component=statefulset):
                if pod not in job_pod_names:
                    pods_with_containers.append((pod, info))
        pods_with_containers.extend(job_pods)
        return pods_with_containers

    def _store_sut_logs(self, config) -> None:
        """Store logs, previous logs, descriptions and restarts of the SUT pods at the end of a repetition.

        :param config: The configuration.
        """
        number = config.num_experiment_to_apply_done+1
        pod_restarts: dict[str, dict] = {}
        for pod, info in self._sut_pods_with_containers(config):
            for container in info.get('containers', []) + info.get('init_containers', []):
                self.cluster.archive.store_pod_log(pod, container, number=number)
            # one read of the restart counts for the previous logs, the summary and the snapshot
            # None (unknown) is kept as unknown: "" and {} in the summary and snapshot
            per_container = self.cluster.api.get_pod_restart_counts(pod) or {}
            self.cluster.archive.store_previous_pod_logs(pod, number=number, counts=per_container)
            if not self.cluster.archive.pod_description_exists(pod_name=pod):
                self.cluster.logger.debug(f"Store description of pod {pod}")
                self.cluster.archive.store_pod_description(pod_name=pod, number=number)
            restarts = config.host.get_host_restarts(pod, counts=per_container)
            pod_restarts[pod] = sut_restarts.restart_snapshot_entry(
                restarts, per_container, uid=self.cluster.api.get_pod_uid(pod))
            summary = sut_restarts.format_restart_summary(restarts, per_container)
            print(f"{config.configuration:30s}: had {summary} restarts at worker {pod}")
        restarts_filename = self.result_filename_local(
            f"bexhoma-sut-{config.configuration}-{self.code}-{number}-restarts.json".lower())
        with open(restarts_filename, 'w') as _f:
            json.dump(pod_restarts, _f, indent=2)

    def _stop_repetition(self, config) -> None:
        """End a repetition of a configuration: store the SUT's logs, stop it, and prepare the next repetition.

        :param config: The configuration, with all rounds of the repetition done.
        """
        if getattr(getattr(self, 'args', None), 'mode', None) == 'load':
            # load-only: no benchmarker job ever runs, so register the connection,
            # create /results/{code}, upload configs and fetch loading metrics here
            connection = (config.configuration+'-'+str(config.num_experiment_to_apply_done+1)+'-1').lower()
            config.runner.run_pod(JobSpec(connection=connection, configuration=config.configuration), only_prepare=True)
        print(f"{config.configuration:30s}: can be stopped")
        self._store_sut_logs(config)
        config.lifecycle.stop_sut()
        config.num_experiment_to_apply_done = config.num_experiment_to_apply_done + 1
        if config.num_experiment_to_apply_done < config.num_experiment_to_apply:
            # the loop waits for the removal and serves the others meanwhile
            self._prepare_next_repetition(config)
        else:
            config.experiment_done = True

    def _keep_sut(self, config) -> None:
        """End the last repetition of a configuration with its SUT left running, and note how to reach it.

        :param config: The configuration, with all rounds done.
        """
        print(f"{config.configuration:30s}: can be stopped, but we leave it running")
        command = config.lifecycle.generate_port_forward()
        if 'sut_service' not in self.workload:
            self.workload['sut_service'] = dict()
        self.workload['sut_service'][config.configuration] = config.get_service_sut(config.configuration)
        print(f"{config.configuration:30s}: Ready: {command}")
        if config.client == 1 and config.num_experiment_to_apply_done < config.num_experiment_to_apply:
            client = str(config.client)
            config.client = config.client+1
            if config.num_experiment_to_apply > 1:
                connection = (config.configuration+'-'+str(config.num_experiment_to_apply_done+1)+'-'+client).lower()
            else:
                connection = (config.configuration+'-'+client).lower()
            config.runner.run_pod(JobSpec(connection=connection, configuration=config.configuration, client=client),
                                  only_prepare=True)
            config.num_experiment_to_apply_done = config.num_experiment_to_apply
        config.experiment_done = True

    def _end_jobs_of_pass(self, loop_pass: LoopPass) -> tuple:
        """End the finished benchmarker jobs of all configurations, side by side (:meth:`_end_finished_jobs`).

        :param loop_pass: State of this pass; an ended job shortens its wait.
        :return: ``(running, incomplete)``: a benchmarker job is listed, a job has not succeeded yet.
        :rtype: tuple
        """
        running = False
        incomplete = False
        end_batch = MetricFetchBatch()
        # files of the jobs ended in this pass, uploaded together before end_batch runs
        end_uploads: list = []
        for job_running, job_incomplete, ended in self._run_parallel_steps(
                [functools.partial(self._end_finished_jobs, config, end_batch, end_uploads)
                 for config in self.configurations],
                "ended {} benchmarker jobs", count=lambda results: sum(len(ended) for _, _, ended in results)):
            running = running or job_running
            incomplete = incomplete or job_incomplete
            for job in ended:
                # the next round needs nothing from the cluster
                loop_pass.intervals_wait = self._follow_up_wait(loop_pass.intervals_wait, f"{job} job ended")
        self._upload_ended_job_files(end_uploads)
        end_batch.run(self.max_parallel_fetches)
        return running, incomplete

    def _loop_goes_on(self, running: bool, incomplete: bool, benchmark_submitted: bool, stop_after_starting: bool) -> bool:
        """Whether the main loop needs another pass.

        :param running: A benchmarker job is listed.
        :param incomplete: A benchmarker job has not succeeded yet.
        :param benchmark_submitted: A round was submitted in this pass.
        :param stop_after_starting: As in :meth:`work_benchmark_list`.
        """
        if not running:
            # No benchmarker jobs exist: stop the loop once every configuration
            # has finished all its experiment repetitions.
            return not all(config.experiment_done for config in self.configurations)
        # A job was submitted this iteration: the Kubernetes API may not yet
        # return it from get_jobs(), so incomplete would be False even though
        # the job is actually running. Force another pass so the new job can be
        # observed before the termination check fires.
        do = benchmark_submitted
        for config in self.configurations:
            if config.status.sut_pending():
                self.cluster.logger.debug(f"{config.configuration} pending")
                do = True
            if not config.loading_started or not config.loading_finished:
                self.cluster.logger.debug(f"{config.configuration} not loaded")
                do = True
            still_has_benchmarks = (
                (config.experiment_dict["benchmarker"] and config.client <= len(config.experiment_dict["benchmarker"]))
                or (not bool(config.experiment_dict["benchmarker"]) and len(config.benchmark_list) > 0)
            )
            if still_has_benchmarks:
                self.cluster.logger.debug(f"{config.configuration} still benchmarks to run")
                do = True
            # The stop of a repetition (stop_sut, then the next start) is deferred to
            # the next pass while active jobs exist. When the last job of a
            # repetition was just processed, still_has_benchmarks is False
            # (client counter not yet reset) but another repetition is pending.
            # Keep the loop running so the stop can fire next pass.
            if not stop_after_starting and config.num_experiment_to_apply_done < config.num_experiment_to_apply:
                self.cluster.logger.debug(f"{config.configuration} more repetitions pending: {config.num_experiment_to_apply_done}/{config.num_experiment_to_apply}")
                do = True
            if stop_after_starting:
                if config.num_experiment_to_apply_done < config.num_experiment_to_apply:
                    self.cluster.logger.debug(f"{config.configuration} still not done: {config.num_experiment_to_apply_done}/{config.num_experiment_to_apply}")
                    do = True
        if incomplete:
            self.cluster.logger.debug("there are still running benchmark jobs")
            do = True
        return do

    def get_job_timing_benchmarking(self,
                                    jobname: str) -> list:
        """
        Extracts start and end times from a benchmarking job.
        All benchmarker containers (of every benchmark of a round) must be named
        ``dbmsbenchmarker`` so the log file ends with ``.dbmsbenchmarker.log``.

        :param jobname: Name of the job
        :return: List of pairs (start,end) per pod
        """
        return self.extract_job_timing(jobname, container="dbmsbenchmarker")
    def get_job_timing_loading(self,
                               jobname: str) -> tuple:
        """
        Extracts start and end times from a loading job.
        This uses extract_job_timing() and sets container to 'datagenerator' and 'sensor'.

        :param jobname: Name of the job
        :return: List of pairs (start,end) per pod, triple of datagenerator, sensor and total (i.e., sum)
        """
        timing_datagenerator = self.extract_job_timing(jobname, container="datagenerator")
        timing_sensor = self.extract_job_timing(jobname, container="sensor")
        timing_total = timing_datagenerator + timing_sensor
        return timing_datagenerator, timing_sensor, timing_total
        #return total_time, generator_time, loader_time
    def extract_job_timing(self,
                           jobname: str,
                           container: str) -> list:
        """
        Extracts start and end times from a job.
        Looks for all container logs of the job.
        Start and end are expected to be noted as BEXHOMA_START and BEXHOMA_END in the logs.

        :param jobname: Name of the job
        :param container: Name of the container in the pods of the job
        :return: List of pairs (start,end) per pod
        """
        def get_job_timing(filename):
            """
            Transforms a log file in text format into list of pairs of timing information.
            This reads BEXHOMA_START and BEXHOMA_END

            :param filename: Name of the log file 
            :return: List of pairs (start,end) per pod
            """
            try:
                with open(filename) as f:
                    lines = f.readlines()
                stdout = "".join(lines)
                timing_start = re.findall('BEXHOMA_START:(.+?)\n', stdout)[0]
                timing_end = re.findall('BEXHOMA_END:(.+?)\n', stdout)[0]
                return (int(timing_start), int(timing_end))
            except Exception as e:
                print(e)
                return (0,0)
        directory = os.fsencode(self.path)
        #print(jobname)
        timing = []
        # Kubernetes names a job's pods <jobname>-<5 characters> (same rule as
        # SutConfiguration.job_pods_pattern()). A plain prefix match would let
        # job ...-1 also take the logs of ...-10 to ...-19.
        pattern_logfile = re.compile(
            re.escape(jobname + "-") + "[a-z0-9]{5}" + re.escape(f".{container}.log"))
        self.cluster.logger.debug(f"Looking for files {pattern_logfile.pattern}")
        for file in sorted(os.listdir(directory)):
            filename = os.fsdecode(file)
            if pattern_logfile.fullmatch(filename):
                self.cluster.logger.debug(f"Found jobcontainer file {filename}")
                filename_local = self.result_filename_local(filename)
                (timing_start, timing_end) = get_job_timing(filename_local)
                #(timing_start, timing_end) = get_job_timing(self.path+"/"+filename)
                self.cluster.logger.debug(f"Found times {(timing_start, timing_end)}")
                if (timing_start, timing_end) == (0,0):
                    print(f"Error in {filename}: no start and end times")
                    # the pod is left out of the job's timing, so the phase may look shorter
                    self._record_runtime_failure(f"Start and end time in pod log {filename}")
                else:
                    timing.append((timing_start, timing_end))
            # when log does not contain container name (when is it true?)
            """
            elif filename.startswith(jobname) and filename.endswith(".log"):
                self.cluster.logger.debug("Found job file {filename}".format(filename=filename))
                (timing_start, timing_end) = get_job_timing(self.path+"/"+filename)
                self.cluster.logger.debug("Found times {times}".format(times=(timing_start, timing_end)))
                if (timing_start, timing_end) == (0,0):
                    print("Error in "+filename)
                else:
                    timing.append((timing_start, timing_end))
            """
        #print(timing)
        return timing
    def end_benchmarking(self,  # noqa: C901 - existing, not split yet (#1014)
                         jobname: str,
                         config: Optional[object] = None,
                         fetch_batch: Optional[MetricFetchBatch] = None,
                         pending_uploads: Optional[list] = None) -> None:
        """
        Ends a benchmarker job.
        This is for storing or cleaning measures.

        :param jobname: Name of the job to clean
        :param config: Configuration object
        :param fetch_batch: Queue the metric fetches here instead of fetching
            right away, so the jobs that ended in one loop pass are processed in parallel.
        :param pending_uploads: Collect the names of the files to upload to the
            dashboard pod here instead of uploading them one by one; the
            caller uploads them (:meth:`upload_experiment_files`) before
            ``fetch_batch`` runs, whose fetches read them in the pod.
        """
        def upload(filename: str) -> str:
            if pending_uploads is None:
                return self.upload_experiment_file(filename=filename)
            pending_uploads.append(filename)
            return ""
        def fetch(**kwargs) -> None:
            if fetch_batch is None:
                config.metrics.fetch(**kwargs)
            else:
                fetch_batch.add_fetch(config, **kwargs)
        self.cluster.logger.debug(f'base.end_benchmarking({jobname})')
        # mark pod with new end time and duration
        job_labels = self.cluster.jobs.get_jobs_labels(app=self.cluster.appname, component='benchmarker', experiment=self.code)
        if len(job_labels) > 0 and len(job_labels[jobname]) > 0:
            # get pairs (start,end) of benchmarking pods
            timing_benchmarker = self.get_job_timing_benchmarking(jobname)
            #print("timing_benchmarker", timing_benchmarker)
            if not timing_benchmarker:
                print(f"{jobname:30s}: no timing data found for job {jobname}")
                self._record_runtime_failure(f"Start and end times of job {jobname}")
                return
            # Unzip the pairs into two separate lists: firsts and seconds
            firsts, seconds = zip(*timing_benchmarker)
            # Find the minimum of the first entries and the maximum of the second entries
            start_time = min(firsts)
            end_time = max(seconds)
            #print(f"Min of first entries: {start_time}")
            #print(f"Max of second entries: {end_time}")
            if config is not None:
                config.benchmarking_timespans = {}
                config.benchmarking_timespans['benchmarker'] = timing_benchmarker
            start_time_job = int(job_labels[jobname]['start_time'])
            connection = job_labels[jobname]['connection']
            # Persist timing in the per-connection config file immediately, unconditionally
            # of the dashboard pod, so it survives even if the combined connections.config
            # is later overwritten (e.g. by dbmsbenchmarker's benchmark.py expansion).
            if config is not None:
                individual_config_path = self.path + "/" + connection + ".config"
                if os.path.exists(individual_config_path):
                    try:
                        with open(individual_config_path, 'r') as f:
                            individual_conns = ast.literal_eval(f.read())
                        for ki, ci in enumerate(individual_conns):
                            if ci['name'] == connection:
                                individual_conns[ki]['hostsystem']['benchmarking_timespans'] = config.benchmarking_timespans
                                break
                        with open(individual_config_path, 'w') as f:
                            f.write(str(individual_conns))
                        print(f"{connection:30s}: wrote benchmarking_timespans to {individual_config_path}")
                        # Upload the individual config to the pod so that evaluate_results()'s
                        # download_experiment_file('') does not later overwrite it with the
                        # stale pod copy (which was written at job-submission time with {}).
                        upload(connection + '.config')
                    except Exception as exc:
                        print(f"{connection:30s}: WARNING - could not update {individual_config_path}: {exc}")
                else:
                    print(f"{connection:30s}: WARNING - individual config not found: {individual_config_path}")
            time_now = str(datetime.now())
            end_time_job = int(datetime.timestamp(datetime.strptime(time_now,'%Y-%m-%d %H:%M:%S.%f')))
            print(f"{connection:30s}: showing benchmarker times")
            print(f"{connection:30s}: benchmarker timespan job from {start_time_job} to {end_time_job}")
            print(f"{connection:30s}: benchmarker timespan pods from {start_time} to {end_time}")
            print(f"{connection:30s}: benchmarker timespan (start to end single container [s]) = {end_time-start_time}")
            print(f"{connection:30s}: benchmarker times (start/end per pod and container) = {timing_benchmarker}")
            self.cluster.logger.debug("BENCHMARKING LABELS")
            self.cluster.logger.debug("connection: "+str(connection))
            self.cluster.logger.debug("start_time: "+str(start_time))
            self.cluster.logger.debug("end_time: "+str(end_time))
            self.cluster.logger.debug("duration: "+str(end_time-start_time))
            # copy config to pod - dashboard
            pods = self.cluster.api.get_pods(component='dashboard')
            if len(pods) > 0:
                pod_dashboard = pods[0]
                # store benchmarker times in config and upload it to cluster again
                if config is not None:
                    #connectionfile = config.benchmark.path+'/connections.config'
                    filename = 'connections.config'
                    connectionfile = self.path+"/"+filename
                    #print("Add benchmarker times to", connectionfile)
                    #print("Times", config.benchmarking_timespans)
                    #print("Find connection =", config.connection)
                    if config.benchmark is not None:
                        # jobs of other configurations may end at the same time (see parallel_steps)
                        with self.result_files_lock():
                            config.benchmark.getConnectionsFromFile(filename=connectionfile)
                            #print("Connection file:")
                            #print(config.benchmark.connections)
                            for k,c in enumerate(config.benchmark.connections):
                                #print(c['name'])
                                if c['name'] == connection:
                                    config.benchmark.connections[k]['hostsystem']['benchmarking_timespans'] = config.benchmarking_timespans
                                    print("{:30s}: found and updated times {}".format(c['name'], config.benchmarking_timespans))
                                    break
                            #print(config.benchmark.connections)
                            with open(connectionfile, 'w') as f:
                                f.write(str(config.benchmark.connections))
                        # upload connections infos with benchmarking times
                        stdout = upload(filename)
                        #cmd['upload_connection_file'] = 'cp {from_file} {to} -c dashboard'.format(to=pod_dashboard+':/results/'+str(self.code)+'/'+filename, from_file=self.path+"/"+filename)
                        #stdout = self.cluster.exec.kubectl(cmd['upload_connection_file'])
                        self.cluster.logger.debug(stdout)
                # get monitoring for benchmarking
                if self.monitoring_active:
                    if 'deployment' in config.deployment_infos:
                        for name, deployment in config.deployment_infos['deployment'].items():
                            print(f"{connection:30s}: needs monitoring (common metrics) for deployment {name}")
                            if name=='sut' and config.monitoring_sut:
                                print(f"{connection:30s}: collecting execution metrics of SUT at connection {connection}")
                                fetch(
                                    title="Benchmarking phase: SUT deployment",
                                    connection=connection,
                                    connection_file=connection+'.config',
                                    container="dbms",
                                    #container="dbms",
                                    component=name,
                                    component_type="benchmarking",
                                    #component_type="benchmarking",
                                    experiment=self.code,
                                    time_start=start_time,
                                    time_end=end_time,
                                    metrics_type="metrics", # "metrics_special",
                                    pod_dashboard=pod_dashboard
                                    )
                            elif name!='sut':
                                print(f"{connection:30s}: collecting execution metrics of {name} at connection {connection}")
                                fetch(
                                    title=f"Benchmarking phase: component {name}",
                                    connection=connection,
                                    connection_file=connection+'.config',
                                    container=deployment['containers'][0], #"dbms",
                                    #container="dbms",
                                    component=name,
                                    component_type=f"{name}benchmarking",
                                    #component_type="benchmarking",
                                    experiment=self.code,
                                    time_start=start_time,
                                    time_end=end_time,
                                    metrics_type="metrics",
                                    pod_dashboard=pod_dashboard
                                    )
                    if 'statefulset' in config.deployment_infos:
                        for name, statefulset in config.deployment_infos['statefulset'].items():
                            print(f"{connection:30s}: needs monitoring (custom metrics) for stateful set {name}")
                            print(f"{connection:30s}: collecting execution metrics of {name} at connection {connection}")
                            fetch(
                                title=f"Benchmarking phase: component {name}",
                                connection=connection,
                                connection_file=connection+'.config',
                                container="dbms",
                                component=name,
                                component_type=f"{name}benchmarking",
                                #component_type="benchmarking",
                                experiment=self.code,
                                time_start=start_time,
                                time_end=end_time,
                                metrics_type=f"metrics_{name}",
                                pod_dashboard=pod_dashboard
                                )
                    if config.monitoring_sut:
                        #print("{:30s}: collecting execution metrics of SUT at connection {}".format(connection, config.current_benchmark_connection))
                        #config.metrics.fetch(
                        #    connection=config.current_benchmark_connection,
                        #    connection_file=connection+'.config',
                        #    container="dbms",
                        #    component_type="stream",
                        #    experiment=self.code,
                        #    time_start=start_time,
                        #    time_end=end_time,
                        #    metrics_type="metrics_special",
                        #    pod_dashboard=pod_dashboard
                        #    )
                        """
                        #print(config.current_benchmark_connection)
                        #print(config.benchmark.dbms.keys())
                        metric_example = config.benchmark.dbms[config.current_benchmark_connection].connectiondata['monitoring']['metrics_special']['total_cpu_memory'].copy()
                        print("{:30s}: example metric {}".format(connection, metric_example))
                        cmd['fetch_benchmarking_metrics'] = 'python metrics.py -r /results/ -db -ct stream -c {} -cf {} -f {} -e {} -ts {} -te {}'.format(connection, connection+'.config', '/results/'+self.code, self.code, start_time, end_time)
                        #cmd['fetch_loading_metrics'] = 'python metrics.py -r /results/ -db -ct loading -c {} -cf {} -f {} -e {} -ts {} -te {}'.format(connection, c['name']+'.config', '/results/'+self.code, self.code, self.timeLoadingStart, self.timeLoadingEnd)
                        _, stdout, _ = self.cluster.exec.execute_command_in_pod(command=cmd['fetch_benchmarking_metrics'], pod=pod_dashboard, container="dashboard")
                        self.cluster.logger.debug(stdout)
                        self.cluster.logger.debug(stderr)
                        # upload connections infos again, metrics has overwritten it
                        filename = 'connections.config'
                        cmd['upload_connection_file'] = 'cp {from_file} {to} -c dashboard'.format(to=pod_dashboard+':/results/'+str(self.code)+'/'+filename, from_file=self.path+"/"+filename)
                        stdout = self.cluster.exec.kubectl(cmd['upload_connection_file'])
                        self.cluster.logger.debug(stdout)
                        """
                        # Pooler
                        if config.sut_has_pool:
                            pass
                            #print("{:30s}: collecting execution metrics of pooler at connection {}".format(connection, config.current_benchmark_connection))
                            #config.metrics.fetch(
                            #    connection=config.current_benchmark_connection,
                            #    connection_file=connection+'.config',
                            #    container="pool",
                            #    component_type="pool",
                            #    experiment=self.code,
                            #    time_start=start_time,
                            #    time_end=end_time,
                            #    metrics_type="metrics",
                            #    pod_dashboard=pod_dashboard
                            #    )
                            """
                            #print(config.current_benchmark_connection)
                            #print(config.benchmark.dbms.keys())
                            metric_example = config.benchmark.dbms[config.current_benchmark_connection].connectiondata['monitoring']['metrics']['total_cpu_memory'].copy()
                            container = "pool"
                            if container is not None:
                                metric_example['query'] = metric_example['query'].replace('container_label_io_kubernetes_container_name="dbms"', 'container_label_io_kubernetes_container_name="{}"'.format(container))
                                metric_example['query'] = metric_example['query'].replace('container_label_io_kubernetes_container_name!="dbms"', 'container_label_io_kubernetes_container_name!="{}"'.format(container))
                                metric_example['query'] = metric_example['query'].replace('container="dbms"', 'container="{}"'.format(container))
                                metric_example['query'] = metric_example['query'].replace('container!="dbms"', 'container!="{}"'.format(container))
                            print("{:30s}: example metric {}".format(connection, metric_example))
                            cmd['fetch_benchmarking_metrics'] = 'python metrics.py -r /results/ -db -ct pool -cn pool -c {} -cf {} -f {} -e {} -ts {} -te {}'.format(connection, connection+'.config', '/results/'+self.code, self.code, start_time, end_time)
                            #cmd['fetch_loading_metrics'] = 'python metrics.py -r /results/ -db -ct loading -c {} -cf {} -f {} -e {} -ts {} -te {}'.format(connection, c['name']+'.config', '/results/'+self.code, self.code, self.timeLoadingStart, self.timeLoadingEnd)
                            _, stdout, _ = self.cluster.exec.execute_command_in_pod(command=cmd['fetch_benchmarking_metrics'], pod=pod_dashboard, container="dashboard")
                            self.cluster.logger.debug(stdout)
                            self.cluster.logger.debug(stderr)
                            # upload connections infos again, metrics has overwritten it
                            filename = 'connections.config'
                            cmd['upload_connection_file'] = 'cp {from_file} {to} -c dashboard'.format(to=pod_dashboard+':/results/'+str(self.code)+'/'+filename, from_file=self.path+"/"+filename)
                            stdout = self.cluster.exec.kubectl(cmd['upload_connection_file'])
                            self.cluster.logger.debug(stdout)
                            """
                    # get metrics of benchmarker components
                    # they are not part of the SUT: only -mc fetches them
                    if self.cluster.monitor_cluster_active:
                        print(f"{connection:30s}: collecting metrics of benchmarker at connection {connection}")
                        fetch(
                            title="Benchmarking phase: component benchmarker",
                            connection=connection,
                            connection_file=connection+'.config',
                            container="dbmsbenchmarker",
                            component="benchmarker",
                            component_type="benchmarker",
                            experiment=self.code,
                            time_start=start_time,
                            time_end=end_time,
                            metrics_type="metrics",
                            pod_dashboard=pod_dashboard
                            )
                        """
                        metric_example = config.benchmark.dbms[config.current_benchmark_connection].connectiondata['monitoring']['metrics']['total_cpu_memory'].copy()
                        container = "dbmsbenchmarker"
                        if container is not None:
                            metric_example['query'] = metric_example['query'].replace('container_label_io_kubernetes_container_name="dbms"', 'container_label_io_kubernetes_container_name="{}"'.format(container))
                            metric_example['query'] = metric_example['query'].replace('container_label_io_kubernetes_container_name!="dbms"', 'container_label_io_kubernetes_container_name!="{}"'.format(container))
                            metric_example['query'] = metric_example['query'].replace('container="dbms"', 'container="{}"'.format(container))
                            metric_example['query'] = metric_example['query'].replace('container!="dbms"', 'container!="{}"'.format(container))
                        print("{:30s}: example metric {}".format(connection, metric_example))
                        cmd['fetch_benchmarker_metrics'] = 'python metrics.py -r /results/ -db -ct benchmarker -cn dbmsbenchmarker -c {} -cf {} -f {} -e {} -ts {} -te {}'.format(connection, connection+'.config', '/results/'+self.code, self.code, start_time, end_time)
                        #cmd['fetch_loading_metrics'] = 'python metrics.py -r /results/ -db -ct loading -c {} -cf {} -f {} -e {} -ts {} -te {}'.format(connection, c['name']+'.config', '/results/'+self.code, self.code, self.timeLoadingStart, self.timeLoadingEnd)
                        _, stdout, _ = self.cluster.exec.execute_command_in_pod(command=cmd['fetch_benchmarker_metrics'], pod=pod_dashboard, container="dashboard")
                        self.cluster.logger.debug(stdout)
                        self.cluster.logger.debug(stderr)
                        # upload connections infos again, metrics has overwritten it
                        filename = 'connections.config'
                        cmd['upload_connection_file'] = 'cp {from_file} {to} -c dashboard'.format(to=pod_dashboard+':/results/'+str(self.code)+'/'+filename, from_file=self.path+"/"+filename)
                        stdout = self.cluster.exec.kubectl(cmd['upload_connection_file'])
                        self.cluster.logger.debug(stdout)
                        """
        if self.benchmarks:
            try:
                benchmark_run = int(jobname.split("-")[-1])
                evaluator = self.benchmarks[benchmark_run - 1].evaluator
            except (IndexError, ValueError):
                evaluator = self.evaluator
        else:
            evaluator = self.evaluator
        # the evaluator keeps counters; parsing is CPU-bound and gains nothing from threads
        with self.result_files_lock():
            evaluator.end_benchmarking(jobname)

    def end_loading(self,
                    jobname: str) -> None:
        """
        Ends a loading job.
        This is for storing or cleaning measures.

        :param jobname: Name of the job to clean
        """
        self.cluster.logger.debug(f'base.end_loading({jobname})')
        if self.benchmarks:
            try:
                benchmark_run = int(jobname.split("-")[-1])
                evaluator = self.benchmarks[benchmark_run - 1].evaluator
            except (IndexError, ValueError):
                evaluator = self.evaluator
        else:
            evaluator = self.evaluator
        evaluator.end_loading(jobname)
    def show_summary_header(self) -> tuple:  # noqa: C901 - existing, not split yet (#1014)
        """
        Print workload metadata and per-connection details, then return sorted connection list and monitoring data.

        :return: Tuple of (connections_sorted, monitoring_applications) where connections_sorted
                 is a list of connection dicts ordered by name and monitoring_applications maps
                 component title to a DataFrame of application metrics.
        """
        print("\n## Show Summary")
        pd.set_option("display.max_rows", None)
        pd.set_option('display.max_colwidth', None)
        pd.set_option('display.max_rows', 500)
        pd.set_option('display.max_columns', 500)
        pd.set_option('display.width', 1000)
        resultfolder = self.cluster.config['benchmarker']['resultfolder']
        code = self.code
        with open(resultfolder+"/"+code+"/queries.config",'r') as inp:
            self.workload = ast.literal_eval(inp.read())
        print("\n### Workload\n"+self.workload['name'])
        print("* Type: "+self.workload['type'])
        if 'duration' in self.workload:
            print("* Duration: {}s ".format(self.workload['duration']))
        else:
            print("* Duration: {}s ".format('missing'))
        print("* Code: "+code)
        print("* "+self.workload['intro'])
        print("* "+self.workload['info'].replace('\n', '\n  * '))
        if 'workflow_errors' in self.workload and len(self.workload['workflow_errors']) > 0:
            for error, messages in self.workload['workflow_errors'].items():
                print("* Error: "+error)
                for message in messages:
                    print("  * "+message)
        if 'sut_service' in self.workload or 'sut_stopped' in self.workload:
            print("\n### Services")
            for c in sorted(self.workload.get('sut_service', {})):
                print(c)
                print("* {}".format(self.generate_port_forward(self.workload['sut_service'][c])))
            for c in sorted(self.workload.get('sut_stopped', {})):
                print(c)
                print("* {}".format(self.workload['sut_stopped'][c]))
        print("\n### Connections")
        with open(resultfolder+"/"+code+"/connections.config",'r') as inf:
            connections = ast.literal_eval(inf.read())
        #print("num_run", num_run)
        #print(pretty_connections)
        connections_sorted = sorted(connections, key=lambda c: c['name'])
        list_monitoring_app = list()
        #df_monitoring_app = pd.DataFrame()
        monitoring_applications = dict()
        for c in connections_sorted:
            print("* {} uses docker image {}".format(c['name'], c['parameter']['dockerimage']))
            if 'monitoring' in c and 'metrics' in c['monitoring']: # and len(list_monitoring_app) == 0:
                for component, title in self.workload['monitoring_components'].items():
                    #print(component, title)
                    list_monitoring_app = list()
                    df_monitoring_app = pd.DataFrame()
                    num_metrics_included = 0
                    for metricname, metric in c['monitoring']['metrics'].items():
                        #print(metric['type'])
                        if num_metrics_included >= 5:
                            continue
                        if metric['type'] == 'application' and metric['active'] == True:  # noqa: E712 - the value may be a numpy.bool_, which is not True
                            df = self.evaluator.get_monitoring_metric(metric=metricname, component=component) # 'benchmarking')#
                            if not df.empty:
                                if metric['metric'] == 'counter':
                                    df = counter_total(df, component)
                                else:
                                    df = df.max().sort_index()
                                df_cleaned = pd.DataFrame(df)
                                df_cleaned.columns = [metric['title']]
                                if not df_cleaned.empty:
                                    list_monitoring_app.append(df_cleaned.copy())
                                    num_metrics_included = num_metrics_included + 1
                    if len(list_monitoring_app) > 0:
                        df_monitoring_app = pd.concat(list_monitoring_app, axis=1).round(2)
                        df_monitoring_app = df_monitoring_app.reindex(index=evaluators.natural_sort(df_monitoring_app.index))
                        df_monitoring_app = df_monitoring_app.rename_axis(index="DBMS")
                        monitoring_applications[title] = df_monitoring_app
                    #print(df_monitoring_app)
                    #print(monitoring_applications)
                    # currently: only first component, only benchmarking
                    # TODO: make dynamical
                    #break
            infos = [f"  * {key}:{info}" for key, info in c['hostsystem'].items() if 'timespan' not in key and key != 'pod_uid' and info is not None and not info=="" and not str(info)=="0" and not info==[]]
            for info in infos:
                print(info)
            if 'sut' in c and len(c['sut']) > 0:
                for i, sut in enumerate(c['sut']):
                    print(f"  * sut {i}")
                    infos = [f"    * {key}:{info}" for key, info in sut.items() if 'timespan' not in key and key != 'pod_uid' and info is not None and not info=="" and not str(info)=="0" and not info==[]]
                    for info in infos:
                        print(info)
            if 'worker' in c and len(c['worker']) > 0:
                for worker_type in c['worker'].keys():
                    for i, worker in enumerate(c['worker'][worker_type]):
                        print(f"  * {worker_type} {i}")
                        infos = [f"    * {key}:{info}" for key, info in worker.items() if 'timespan' not in key and key != 'pod_uid' and not info=="" and not str(info)=="0" and not info==[]]
                        for info in infos:
                            print(info)
            if 'connection_parameter' in c['parameter'] and len(c['parameter']['connection_parameter']) > 0:
                for i, parameters in c['parameter']['connection_parameter'].items():
                    if i == "resources_total" and isinstance(parameters, dict):
                        # requested by the SUT pod plus all StatefulSets (dbms containers)
                        print("  * resources_total: {} CPU, {} GiB RAM requested in {} pods".format(
                            parameters.get('cpu'), parameters.get('memory_gib'), parameters.get('pods')))
                        for component, entry in parameters.get('components', {}).items():
                            print("    * {}: {} x, {} CPU, {} GiB RAM".format(
                                component, entry.get('replicas'), entry.get('cpu'), entry.get('memory_gib')))
                    if i == "load_durability":
                        print(f"  * load_durability: {parameters}")
                    if i == "eval_parameters":
                        print("  * "+i)
                        infos = [f"    * {key}:{info}" for key, info in parameters.items() if 'timespan' not in key and not info=="" and not str(info)=="0" and not info==[]]
                        for info in infos:
                            print(info)
        self._show_loading_provenance(connections_sorted)
        result_dir = Path(resultfolder) / code
        restarts_files = sorted(result_dir.glob("bexhoma-sut-*-restarts.json"))
        if restarts_files:
            print("\n### SUT Container Restarts")
            # Aggregated by max per pod, not summed across files -- see
            # sut_restarts.read_restart_counts().
            per_pod_total, _ = sut_restarts.read_restart_counts(result_dir)
            per_pod_summary = sut_restarts.read_restart_summaries(result_dir)
            restart_details = sut_restarts.collect_restart_details(result_dir)
            for pod, summary in per_pod_summary.items():
                print(f"* {pod}: {summary}")
                for detail in restart_details:
                    if detail.pod == pod:
                        print(f"  * {sut_restarts.format_detail(detail)}")
            total_restarts = sum(per_pod_total.values())
            self._record_test(total_restarts == 0, "No SUT container restarts")
            # A restarted container without a data volume re-initializes an
            # empty database, so every later query fails because of the
            # restart, not on its own merits.
            known = [d.data_volume for d in restart_details if d.data_volume is not None]
            if known:
                self._record_test(all(known), "SUT data survived container restarts")
            elif restart_details:
                self._record_skipped_test("SUT data survived container restarts (no describe log)")
            else:
                self._record_skipped_test("SUT data survived container restarts (no restarts)")
        self._test_sut_pods_not_replaced(connections_sorted, sut_restarts.read_snapshot_uids(result_dir, code))
        self._test_host_info_complete(connections_sorted)
        return connections_sorted, monitoring_applications
    #: Host information every SUT pod must report; a failed probe leaves '' or 0.
    HOST_INFO_REQUIRED = ('RAM', 'CPU', 'Cores', 'node')
    #: Host information that may be empty or 0 (no volume, no hugepages), but whose
    #: probe must not fail (``None``, see :class:`bexhoma.configurations.host.HostProbe`).
    HOST_INFO_PROBED = ('host', 'disk', 'datadisk', 'volume_size', 'volume_used',
                        'hugepages_total', 'hugepages_free', 'cpu_list')
    def _test_host_info_complete(self, connections_sorted: list) -> None:
        """
        Record whether the SUT host information of every connection is complete.

        The probes (:class:`bexhoma.configurations.host.HostProbe`) return
        ``None`` when a command in the pod fails, e.g. a missing tool in the
        image; the summary then prints nothing for that value. The values of
        :attr:`HOST_INFO_REQUIRED` must not be empty either, those of
        :attr:`HOST_INFO_PROBED` may be (no volume, no hugepages). A failed
        probe is named as such. A warning, as the results themselves are not
        affected. Results written before probes returned ``None`` had ``''``
        or ``0`` for a failed probe; for them only the required values count.

        :param connections_sorted: Connection dicts of ``connections.config``.
        """
        incomplete = set()
        for c in connections_sorted:
            host = c.get('hostsystem') or {}
            if not host:
                continue
            missing = [f"{key} (probe failed)" if key in host and host[key] is None else key
                       for key in self.HOST_INFO_REQUIRED if str(host.get(key, '')).strip() in ('', '0', 'None')]
            missing += [f"{key} (probe failed)" for key in self.HOST_INFO_PROBED if key in host and host[key] is None]
            if missing:
                incomplete.add(f"{c.get('configuration', c['name'])}: {', '.join(missing)}")
        if not any(c.get('hostsystem') for c in connections_sorted):
            return
        if incomplete:
            self._record_warning_test("Host information incomplete (" + "; ".join(sorted(incomplete)) + ")")
        else:
            self._record_test(True, "Host information complete")
    def _test_sut_pods_not_replaced(self, connections_sorted: list, snapshot_uids: Optional[dict] = None) -> None:
        """
        Record the test ``SUT pods not replaced``: the SUT pod and every worker pod
        kept their UID through each repetition.

        Kubernetes replaces an evicted or rescheduled pod by a new one; its
        containers start with no restarts, so the restart test does not see it.
        The UIDs come from three readings: the SUT pod's when loading started
        (``sut_pod_uid_loading``), every pod's when a benchmarking round started
        (``pod_uid`` of the host information in ``connections.config``) and every
        pod's at the end of the repetition (``snapshot_uids``, from the restart
        snapshots). A UID at the end that no earlier reading saw is a pod replaced
        during the last round. Records nothing for results without UIDs.

        A benchmark that replaces pods on purpose (e.g. to measure the time to
        recover) has to declare it; this test does not know about that yet.

        :param connections_sorted: Connection dicts of ``connections.config``.
        :param snapshot_uids: ``(configuration lower case, experiment_run)`` to pod
            name to UID, see :func:`bexhoma.sut_restarts.read_snapshot_uids`.
        """
        uids: dict = {}
        known: dict = {}
        def add(key, uid):
            if uid:
                uids.setdefault(key, set()).add(uid)
                known.setdefault((key[0].lower(), key[1]), set()).add(uid)
        for c in connections_sorted:
            run = (c.get('configuration', c['name']), str(c.get('parameter', {}).get('numExperiment', '')))
            add(run + ('sut',), c.get('sut_pod_uid_loading', ''))
            add(run + ('sut',), c.get('hostsystem', {}).get('pod_uid', ''))
            for index, sut in enumerate(c.get('sut') or []):
                if isinstance(sut, dict):
                    add(run + (f'sut {index}',), sut.get('pod_uid', ''))
            for component, workers in (c.get('worker') or {}).items():
                for index, worker in enumerate(workers or []):
                    if isinstance(worker, dict):
                        add(run + (f'{component} {index}',), worker.get('pod_uid', ''))
        if not uids:
            return
        replaced = sorted(f"{configuration} repetition {run} {pod}"
                          for (configuration, run, pod), found in uids.items() if len(found) > 1)
        for (configuration, run), pods in sorted((snapshot_uids or {}).items()):
            seen = known.get((configuration, run))
            if not seen:
                continue
            replaced += [f"{configuration} repetition {run} {pod} (after the last round started)"
                         for pod, uid in sorted(pods.items()) if uid not in seen]
        if replaced:
            print("\n### SUT Pods Replaced")
            for entry in replaced:
                print(f"* {entry}")
            self._record_test(False, "SUT pods replaced during a repetition: " + ", ".join(replaced))
        else:
            self._record_test(True, "SUT pods not replaced")
    def show_summary(self, write_report: bool = False):
        """
        Tell that this experiment has no summary.

        A summary is built by the benchmarks of an experiment (see
        :meth:`~bexhoma.experiments.mixed.MixedExperiment.show_summary`). An experiment of
        this base class has none: ``bexhoma summary`` arrives here for a result folder
        whose workload ``type`` no registered benchmark claims.

        Recorded as a failed test, so ``bexhoma summary`` exits 1 instead of
        ending without any test.

        :param write_report: Accepted for signature parity; no report is written.
        """
        workload_type = self.workload.get('type', '')
        print(f"No summary: experiment {self.code} has the workload type {workload_type!r}, "
              f"which belongs to no benchmark that bexhoma knows.")
        self._test_results = [(False, f"No summary: workload type {workload_type!r} belongs to no benchmark")]
        self._print_test_summary()

    def scrape_interval(self) -> float:
        """
        Scrape interval of the cluster Prometheus in seconds, from ``cluster.config``.

        :return: ``monitor.scrape_interval``, or :data:`DEFAULT_SCRAPE_INTERVAL_SECONDS`.
        :rtype: float
        """
        try:
            monitor = self.cluster.config['credentials']['k8s']['monitor']
            return float(monitor.get('scrape_interval', DEFAULT_SCRAPE_INTERVAL_SECONDS))
        except (AttributeError, KeyError, TypeError, ValueError):
            return float(DEFAULT_SCRAPE_INTERVAL_SECONDS)
    def short_phase_connections(self, evaluate: object, component: str, connections) -> set:
        """
        Connections whose phase window was too short to measure the component's CPU.

        The window is the one the fetch queried (``Interval length`` in its
        ``bexhoma-metrics-{connection}-{component}.log``), or for a job the
        time its pods ran when that is shorter
        (:func:`~bexhoma.monitoring_math.job_lifetime`); the threshold is
        :func:`~bexhoma.monitoring_math.min_measurable_window`, lower for a job
        whose queries select only its own pods. A connection without such a
        log line (older results) is never short.

        :param evaluate: Evaluator with the result folder as ``path``.
        :param component: Monitoring component, e.g. ``loading``, ``benchmarker``.
        :param connections: Connection names to check.
        :return: The short ones.
        :rtype: set
        """
        connections_config = read_connections(evaluate.path)
        scoped = scoped_job_connections(connections_config, component)
        short = set()
        for connection in connections:
            threshold = min_measurable_window(component, self.scrape_interval(), connection in scoped)
            window = missing_metrics.fetch_window(
                Path(evaluate.path) / missing_metrics.fetch_log_name(connection, component))
            if window is None:
                continue
            lifetime = job_lifetime(connections_config, connection, component)
            if lifetime is not None:
                window = min(window, lifetime)
            if window < threshold:
                short.add(connection)
        return short
    @staticmethod
    def mark_not_measurable(df: pd.DataFrame, short: set, column: str = "CPU [CPUs]") -> pd.DataFrame:
        """
        Show ``n/a`` instead of a value for connections whose phase was too short.

        Apply after testing the column and after rounding: the column becomes text.

        :param df: Monitoring table, one row per connection.
        :param short: Connections from :meth:`short_phase_connections`.
        :param column: The column to mark.
        :return: ``df``, unchanged without short connections.
        :rtype: pandas.DataFrame
        """
        rows = [connection for connection in df.index if connection in short]
        if not rows or column not in df.columns:
            return df
        df = df.copy()
        df[column] = ["n/a" if connection in short else f"{value:.2f}"
                      for connection, value in df[column].items()]
        return df
    def show_summary_monitoring_table(self, evaluate: object, component: str) -> Tuple[list, set]:
        """
        Build a list of DataFrames containing CPU and RAM monitoring metrics for one component.

        :param evaluate: Evaluator object exposing get_monitoring_metric().
        :param component: Component name used as the metric scope (e.g. 'loading', 'benchmarking').
        :return: List of single-column DataFrames (one per collected metric), and the
                 connections whose phase window was too short to measure ``CPU [CPUs]``
                 (:meth:`short_phase_connections`): their 0 or NaN is no gap.
        :rtype: tuple[list, set]
        """
        df_monitoring = list()
        ##########
        df = evaluate.get_monitoring_metric(metric='total_cpu_util_s', component=component)
        short = self.short_phase_connections(evaluate, component, df.columns) if not df.empty else set()
        # a dead pod of the previous phase may still be in the sum, see counter_total()
        df = counter_total(df, component, scoped_job_connections(
            read_connections(evaluate.path), component, 'total_cpu_util_s'))
        df_cleaned = pd.DataFrame(df)
        df_cleaned.columns = ["CPU [CPUs]"]
        if not df_cleaned.empty:
            df_monitoring.append(df_cleaned.copy())
        ##########
        df = evaluate.get_monitoring_metric(metric='total_cpu_util', component=component)
        #df = evaluate.get_loading_metrics('total_cpu_util')
        df = df.max().sort_index()
        df_cleaned = pd.DataFrame(df)
        df_cleaned.columns = ["Max CPU"]
        if not df_cleaned.empty:
            df_monitoring.append(df_cleaned.copy())
        ##########
        df = evaluate.get_monitoring_metric(metric='total_cpu_memory', component=component)/1024
        #df = evaluate.get_loading_metrics('total_cpu_memory')/1024
        df = df.max().sort_index()
        df_cleaned = pd.DataFrame(df).round(2)
        df_cleaned.columns = ["Max RAM [Gb]"]
        if not df_cleaned.empty:
            df_monitoring.append(df_cleaned.copy())
        ##########
        df = evaluate.get_monitoring_metric(metric='total_cpu_memory_cached', component=component)/1024
        #df = evaluate.get_loading_metrics('total_cpu_memory_cached')/1024
        df = df.max().sort_index()
        df_cleaned = pd.DataFrame(df)
        df_cleaned.columns = ["Max RAM Cached [Gb]"]
        if not df_cleaned.empty:
            df_monitoring.append(df_cleaned.copy())
        return df_monitoring, short
    def show_summary_monitoring(self) -> None:
        """
        Print monitoring tables for all registered monitoring components and record test results.

        The ``### Monitoring`` header is only printed when at least one component
        has collected data.  Results are appended to ``self._test_results`` via
        :meth:`_record_test`.
        """
        if not (self.monitoring_active or self.cluster.monitor_cluster_active):
            return
        optional_components = self.workload.get('optional_monitoring_components', [])
        header_printed = False
        for component, title in self.workload['monitoring_components'].items():
            df_monitoring, short = self.show_summary_monitoring_table(self.evaluator, component)
            if len(df_monitoring) > 0:
                if not header_printed:
                    print("\n### Monitoring")
                    header_printed = True
                print(f"\n### {title}\n")
                df = pd.concat(df_monitoring, axis=1).round(2)
                df = df.reindex(index=evaluators.natural_sort(df.index))
                df.index.names = ["DBMS"]
                # a phase too short to hold the scrapes it needs is not measurable:
                # its row shows n/a and is left out of the test
                measurable = df.drop(index=[connection for connection in df.index if connection in short])
                print(self.mark_not_measurable(df, short).to_markdown(index=True, floatfmt=".2f"))
                passed = self.evaluator.test_results_column(measurable, "CPU [CPUs]")
                if not passed and component in optional_components:
                    # Data generator produces no CPU load when data is pre-existing; skip test.
                    self._record_skipped_test(f"{title} contains 0 or NaN in CPU [CPUs] (data pre-existing)")
                elif measurable.empty:
                    # every phase of the component ran shorter than it can be measured
                    self._record_skipped_test(f"{title} contains 0 or NaN in CPU [CPUs] (phase shorter than monitoring scrape interval)")
                else:
                    suffix = "no 0 or NaN" if passed else "0 or NaN"
                    self._record_test(passed, f"{title} contains {suffix} in CPU [CPUs]")
        # Without any data no CPU test above is recorded, and the fetch logs that
        # collect_missing_metrics() reads below may be missing too: nothing would fail.
        # Per component, no data can be right (a phase that did not run, e.g. loading
        # from a reused volume), so only an experiment without any data fails.
        try:
            phase_ran = self.benchmarking_is_active() or self.loading_is_active()
        except AttributeError:
            # neither flag known (e.g. a summary built from parts): a phase ran
            phase_ran = True
        if self.workload['monitoring_components'] and phase_ran:
            self._record_test(header_printed, "Monitoring returned data" if header_printed
                              else "Monitoring returned no data for any component")
        self._show_expected_metrics_check()
        # dbmsbenchmarker stores a metric Prometheus did not return as NaN (zeros
        # before 0.18.0), so why it is missing is only in the logs of the processes fetching it
        missing = missing_metrics.collect_missing_metrics(
            Path(self.evaluator.path), optional_components, scrape_interval=self.scrape_interval())
        if missing:
            print("\n### Missing Monitoring Metrics")
            for entry in missing:
                connection = f" for connection {entry.connection}" if entry.connection else ""
                expected = f", expected: {entry.expected}" if entry.expected else ""
                warning = f", warning: {entry.warning}" if entry.warning else ""
                failed = ", request failed" if entry.failed else ""
                print(f"* {entry.title}{connection} ({entry.source}{failed}{expected}{warning})")
        unexpected = [entry for entry in missing if not entry.expected and not entry.warning]
        warned = [entry for entry in missing if entry.warning]
        if unexpected:
            self._record_test(False, "Monitoring metrics missing")
        elif warned:
            # e.g. a DBMS component that did no disk I/O: its pods were scraped, but whether
            # no I/O is plausible (an in-memory DBMS) or a problem depends on the DBMS
            details = "; ".join(sorted({f"{entry.title} of {entry.component}: {entry.warning}" for entry in warned}))
            self._record_warning_test(f"Monitoring metrics missing ({details})")
        elif missing:
            # Every gap has a harmless reason, e.g. a data generator that exited
            # before the first scrape, or a series that only exists while non-zero.
            reasons = "; ".join(sorted({entry.expected for entry in missing}))
            self._record_skipped_test(f"Monitoring metrics missing ({reasons})")
        else:
            self._record_test(True, "No monitoring metrics missing")

    def _show_expected_metrics_check(self) -> None:
        """Record ``All expected metrics present`` from the result folder (see :mod:`bexhoma.expected_metrics`).

        Every metric a fetch was going to write must be in the folder, as its own
        file or, after ``-rp``, as a column of the aggregate. Only presence is
        checked: 0 or NaN over a whole window can be a correct value. Reads only
        local files, so ``bexhoma summary`` gives the same result on the run's
        folder, on one cleaned by ``-rp`` and on a published copy. The outcome is
        kept for ``report/metrics-check.csv``.
        """
        path = Path(self.evaluator.path)
        result = expected_metrics.check(path, self.workload.get(expected_metrics.WORKLOAD_KEY))
        self._expected_metrics_result = result
        label = "All expected metrics present"
        if result.skipped:
            if self.workload.get('monitoring_components'):
                self._record_skipped_test(f"{label} ({result.skipped})")
            return
        if result.list_missing:
            rows = self.workload.get(expected_metrics.WORKLOAD_KEY)
            self._record_test(False, f"{label} (list missing: {expected_metrics.FILENAME} "
                                     f"although queries.config records {rows} rows)")
            return
        if not result.rows:
            return
        if result.passed:
            self._record_test(True, f"{label} ({len(result.rows)} metric files)")
            return
        groups = expected_metrics.describe(result)
        print("\n### Expected Monitoring Metrics Missing")
        for connection, component_type, text in groups:
            print(f"* {connection} {component_type}: {text}")
            # the fetch log names the cause (traceback, kubectl exit code), when it is in the folder
            log = path / missing_metrics.fetch_log_name(connection, component_type)
            if log.is_file():
                lines = [line for line in log.read_text(encoding='utf-8', errors='replace').splitlines() if line.strip()]
                for line in lines[-3:]:
                    print(f"  * `{line[:200]}`")
        total = len(result.rows) + sum(1 for m in result.misses if m.status == expected_metrics.STATUS_NOT_FETCHED)
        examples = "; ".join(f"{c} {t}" for c, t, _ in groups[:5]) + ("; ..." if len(groups) > 5 else "")
        self._record_test(False, f"{label} (missing: {len(result.misses)} of {total}; {examples})")









# Example experiment class

class ExampleExperiment(ExperimentBase):
    """
    Class for defining a custom example experiment.
    This sets

    * the folder to the experiment - including query file and schema informations per dbms
    * name and information about the experiment
    """
    def __init__(self,
            cluster,
            code=None,
            queryfile = 'queries.config',
            num_experiment_to_apply = 1,
            timeout = 7200,
            script=None,
            ):
        ExperimentBase.__init__(self, cluster, code, num_experiment_to_apply, timeout)
        if script is None:
            script = 'empty'
        self.set_experiment(volume='example')
        self.set_experiment(script=script)
        self.set_experiments_configfolder('experiments/example')
        self.set_queryfile(queryfile)
        self.set_workload(
            name = 'Custom Example Queries',
            info = 'This experiment performs some custom queries.'
            )
        self.storage_label = 'example'                                      # label used to match persistent storage to this experiment
