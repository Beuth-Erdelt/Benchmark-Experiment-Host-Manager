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
from timeit import default_timer
import os
from datetime import datetime
import re
import pandas as pd
import copy
from collections import Counter
from types import SimpleNamespace
from pathlib import Path
import math
from typing import Any, Tuple, Optional

from bexhoma import console, evaluators
from bexhoma.__version__ import __version__
from bexhoma.benchmarks.base import MONITORING_KEY_PREFIX, Section, render_stdout, text_section
from bexhoma import expected_metrics
from bexhoma import missing_metrics
from bexhoma import test_status
from bexhoma.monitoring_math import (counter_total, job_lifetime, min_measurable_window, read_connections,
                                     scoped_job_connections, DEFAULT_SCRAPE_INTERVAL_SECONDS, JOB_COMPONENTS)
from bexhoma.cli_args import split_storage_types, resource_cells, set_cell_storage, resolve_keep_sut, split_worker_nodes, check_tenant_loading_pods, gpu_request
from bexhoma import ddl_parameters
from bexhoma.cluster.process import EXEC_LONG_TIMEOUT_SECONDS
from bexhoma.load_durability import DEFAULT_LEVEL as LOAD_DURABILITY_DEFAULT
from bexhoma import live_checks, object_storage, sut_restarts
from bexhoma.experiments.fail_fast import STOPPED_EARLY
from bexhoma.ssh import SSH_COMPONENT
from bexhoma.tls import TLS_COMPONENT
from bexhoma.metric_fetching import DEFAULT_MAX_PARALLEL_FETCHES, MetricFetchBatch
from bexhoma.parallel_steps import DEFAULT_MAX_PARALLEL_STEPS
from bexhoma.experiments import call
from bexhoma.experiments.main_loop import SUT_PENDING_TIMEOUT_MINUTES, MainLoop
from bexhoma.experiments.results import ResultStore
from bexhoma.literal_files import read_config_file, write_config_file
from bexhoma.loading_idle import (LOADING_IDLE_CPU_CORES, LOADING_IDLE_MINUTES)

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
            self.code = call.reserve_code(self.cluster.resultfolder)   # code of experiment
        else:
            self.code = str(code)                                       # code of experiment
        self.path = self.cluster.resultfolder+"/"+self.code             # path to result folder (read from cluster.config)
        if not path.isdir(self.path):
            makedirs(self.path)
        self.cluster.archive.set_code(self.code)
        self.results = ResultStore(self)                                # result files, uploads, runtime failures (#1052)
        self.main_loop = MainLoop(self)                                 # the main loop and its handlers per phase (#1052)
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
        self.num_experiment_to_apply = num_experiment_to_apply          # how many times should the experiment run in a row?
        self.max_sut = None                                             # max number of SUT in the cluster at the same time
        self.max_parallel_fetches = DEFAULT_MAX_PARALLEL_FETCHES        # metrics.py runs at the same time after a loop pass (1 = one by one)
        self.max_parallel_steps = DEFAULT_MAX_PARALLEL_STEPS            # configurations whose job submissions / job ends of a loop pass run at the same time (1 = one by one)
        self.keep_sut = False                                          # keep each configuration's last SUT running at the end (-ks/-ss, resolved in prepare_testbed)
        self.load_durability = LOAD_DURABILITY_DEFAULT                 # durability of the DBMS during the load (-xld): durable, relaxed or unsafe
        self.fail_fast: bool = True                                      # -ff (default) / -nff: stop the experiment at the first failed test (#1091)
        self.max_experiment_minutes: Optional[int] = None                # abort and remove experiment from cluster after this many minutes; None = no limit
        self.max_loading_minutes: Optional[int] = None                   # abort a configuration that remains in loading after this many minutes; None = no limit
        self.max_loading_idle_minutes: int = LOADING_IDLE_MINUTES        # abort a load whose SUT and loading pods stay idle this long (-lit); 0 = no check
        self.max_sut_pending_minutes: int = SUT_PENDING_TIMEOUT_MINUTES  # abort when a SUT pod stays pending this long (-spt); 0 = no limit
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
        self.default_parameters = {}                                    # parameters that hold for all queries of the workload, e.g. SF
        self.additional_labels = dict()                                 # dict of additional labels for components
        self.workload: dict = {}                                              # dict containing workload infos - will be written to query.config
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
        self.args: Any = None                                           # command line parameters as an object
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
        self._test_results: list[tuple[Any, str]] = []                   # collected (passed, label) pairs for show_summary; passed: True/False/None/test_status.WARNING
        self._runtime_test_results: list[tuple[Any, str]] = []           # failures detected before show_summary rebuilds its test list
        self._tests_printed = 0                                          # tests printed by all summaries of this process (never reset)
        self._tests_failed = 0                                           # failed tests among them; non-zero makes process() return 1
        self.exit_code = 0                                               # what process() returned: 1 if a test failed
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
        self.check_object_storage()
        if self.args.mode == 'start':
            start = default_timer()
            start_datetime = str(datetime.now())
            console.info("{:30s}: has code {}".format("Experiment", self.code))
            console.info("{:30s}: starts at {} ({})".format("Experiment", start_datetime, start))
            console.info("{:30s}: {}".format("Experiment", self.workload['info']))
            # configure number of clients per config = 0
            list_clients: list = []
            self.add_benchmark_list(list_clients)
            self.benchmarking_active = False
            # persist workflow_planned before work_benchmark_list() so a crash mid-run
            # (e.g. during cube building on resume) still leaves it in queries.config
            self.store_workflow_results()
            start = default_timer()
            start_datetime = str(datetime.now())
            # run workflow
            self._work(stop_after_benchmarking=True, stop_after_loading=True, stop_after_starting=True)
            # total time of experiment
            end = default_timer()
            end_datetime = str(datetime.now())
            duration_experiment = end - start
            console.info("{:30s}: ends at {} ({}) - {:.2f}s total".format("Experiment", end_datetime, end, duration_experiment))
            self.workload['duration'] = math.ceil(duration_experiment)
            self.evaluate_results()
            self.store_workflow_results()
            self._show_summary_or_abort_note()
        elif self.args.mode == 'load':
            start = default_timer()
            start_datetime = str(datetime.now())
            console.info("{:30s}: has code {}".format("Experiment", self.code))
            console.info("{:30s}: starts at {} ({})".format("Experiment", start_datetime, start))
            console.info("{:30s}: {}".format("Experiment", self.workload['info']))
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
            self._work(stop_after_benchmarking=self.keep_sut, stop_after_loading=True)
            # total time of experiment
            end = default_timer()
            end_datetime = str(datetime.now())
            duration_experiment = end - start
            console.info("{:30s}: ends at {} ({}) - {:.2f}s total".format("Experiment", end_datetime, end, duration_experiment))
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
            console.info("{:30s}: has code {}".format("Experiment", self.code))
            console.info("{:30s}: starts at {} ({})".format("Experiment", start_datetime, start))
            console.info("{:30s}: {}".format("Experiment", self.workload['info']))
            self.warn_missing_reset_scripts()
            self.notice_missing_post_load_scripts()
            # persist workflow_planned before work_benchmark_list() so a crash mid-run
            # (e.g. during cube building on resume) still leaves it in queries.config
            self.store_workflow_results()
            # run workflow
            self._work(stop_after_benchmarking=self.keep_sut)
            # total time of experiment
            end = default_timer()
            end_datetime = str(datetime.now())
            duration_experiment = end - start
            console.info("{:30s}: ends at {} ({}) - {:.2f}s total".format("Experiment", end_datetime, end, duration_experiment))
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

    def _show_summary_or_abort_note(self) -> None:
        """Print the summary, or a short one when the experiment ended before its first result."""
        self.results.record_runtime_gaps()
        if self.results.has_result_files():
            self.show_summary(write_report=getattr(self.args, 'write_report', False),
                              exports=getattr(self.args, 'export', None) or [])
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
        self._test_results = self.results.runtime_test_results()
        # the logs of the loading scripts and loader pods are in the result folder even then
        connections = [{'name': c.configuration, 'configuration': c.configuration}
                       for c in getattr(self, 'configurations', [])]
        render_stdout(self._init_script_sections(connections) + self._loader_pod_sections(connections))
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
        return [int(entry) for entry in value.split(",")] if value else []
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
        # the call of the entry script, for `bexhoma summary` and `bexhoma run -e`
        call.record_call(self.path, parameter)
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
        # entry scripts with their own parser may not know -xmt
        max_time = getattr(args, 'max_time', 0)
        self._set_monitoring(args, num_run, datatransfer, max_time)
        self._set_sut_resources(args)
        self._set_node_placement(args)
        self._describe_testbed(args, mode, num_run, max_time)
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
        :raises ValueError: For a sweep the experiment cannot do, a storage
            type the cluster does not have, or GPUs without a node label.
        """
        gpu_request(args.request_gpu, args.request_gpu_type)   # refused before anything is started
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
        # entry scripts with their own parser may not know -ff; fail fast is the default
        self.fail_fast = bool(getattr(args, 'fail_fast', True))
        if args.loading_timeout is not None:
            self.max_loading_minutes = int(args.loading_timeout)
        if getattr(args, 'loading_idle_timeout', None) is not None:
            self.max_loading_idle_minutes = int(args.loading_idle_timeout)
        if getattr(args, 'sut_pending_timeout', None) is not None:
            self.max_sut_pending_minutes = int(args.sut_pending_timeout)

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
        self._info(f"\nExperiment uses bexhoma version {__version__}.")

    def _set_monitoring(self, args: SimpleNamespace, num_run: int, datatransfer, max_time: int = 0) -> None:
        """System and application metrics (-m/-mc/-ma) (step of :meth:`prepare_testbed`).

        :param args: The CLI arguments.
        :param num_run: Repetitions of each query (DBMSBenchmarker).
        :param datatransfer: Whether result sets are transferred.
        :param max_time: Limit in seconds for all runs of a query together (DBMSBenchmarker), 0 for no limit.
        """
        if args.monitoring or args.monitoring_cluster:
            # system metrics always come from a cluster-wide installation;
            # -m and -mc only differ in the components whose metrics are fetched
            self.monitoring_active = True
            self.cluster.monitor_cluster_active = bool(args.monitoring_cluster)
            if num_run > 0:
                self.set_querymanagement_monitoring(numRun=num_run, delay=10, datatransfer=datatransfer, maxTime=max_time)
            self.cluster.components.start_monitoring_cluster()
            if args.monitoring_cluster:
                self._info("\nSystem metrics are monitored by a cluster-wide installation for all components.")
            else:
                self._info("\nSystem metrics are monitored by a cluster-wide installation for the SUT.")
        else:
            # we want to just run the queries
            self.set_querymanagement_quicktest(numRun=num_run, datatransfer=datatransfer, maxTime=max_time)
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
        gpus, gpu_type = gpu_request(args.request_gpu, args.request_gpu_type)
        self.set_resources(
            requests={'cpu': cell['cpu'], 'memory': cell['memory'], 'gpu': gpus},
            limits={'cpu': cell['cpu_limit'], 'memory': cell['memory_limit']},
            nodeSelector={'cpu': str(args.request_cpu_type), 'gpu': gpu_type},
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
                    'gpu': str(args.request_gpu_type or ''),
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

    def _describe_testbed(self, args: SimpleNamespace, mode: str, num_run: int, max_time: int = 0) -> None:
        """Describe the rest of the testbed in ``workload['info']`` (step of :meth:`prepare_testbed`).

        :param args: The CLI arguments.
        :param mode: ``run``, ``load`` or ``start``.
        :param num_run: Repetitions of each query (DBMSBenchmarker).
        :param max_time: Limit in seconds for all runs of a query together (DBMSBenchmarker), 0 for no limit.
        """
        if num_run > 1:
            self._info(f"\nEach query is repeated {num_run} times.")
        if max_time > 0:
            self._info(f"\nAll runs of a query together are limited to {max_time} s per connection (-xmt).")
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
        if self.fail_fast:
            self._info("\nExperiment is stopped and removed from the cluster at the first failed test (-ff).")
        if self.max_sut_pending_minutes > 0:
            self._info(f"\nExperiment is aborted when a SUT stays pending for {self.max_sut_pending_minutes} minutes.")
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
        gpus, gpu_type = gpu_request(args.request_gpu, args.request_gpu_type)
        if gpu_type:
            self._info(f"\nSUT requests {gpus} GPU(s) on a node labeled gpu={gpu_type}.")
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
                          configuration: Any) -> None:
        """
        Adds a configuration object to the list of configurations of this experiment.
        When a new configuration object is instanciated, an experiment object has to be provided.
        This method is then called automatically.

        :param configuration: Configuration object
        """
        self.configurations.append(configuration)

    def _work(self, **kwargs) -> None:
        """Run the main loop, then remove the object store that was started for this experiment, if any.

        :param kwargs: Arguments of :meth:`~bexhoma.experiments.main_loop.MainLoop.work_benchmark_list`.
        """
        try:
            self.main_loop.work_benchmark_list(**kwargs)
        finally:
            self.stop_object_store()

    def stop_object_store(self) -> None:
        """Remove the Garage of this experiment, unless a SUT that is kept (``-ks``) needs it.

        A failure becomes a failed test of the experiment.
        """
        garage = [config for config in self.configurations if config.object_storage.volume_owner is not None]
        if not garage:
            return
        kept = [config.configuration for config in garage if config.object_storage.bucket is not None]
        if kept:
            console.info(f"{'Object storage':30s}: Garage is kept for {', '.join(kept)}; "
                         f"'bexhoma stop -e {self.code}' removes both, and the volumes")
            return
        try:
            self.cluster.object_storage.garage.stop(self.code)
        except object_storage.ObjectStorageError as error:
            console.info(f"{'Object storage':30s}: {error}")
            self.results.record_runtime_failure(f'Object storage removed ({error})')

    def check_object_storage(self) -> None:
        """
        Refuse an experiment whose object storage (``-ros``) is misconfigured, before anything starts.

        :raises bexhoma.object_storage.ObjectStorageError: An unknown or ambiguous store, ``-ros``
            without a DBMS that uses it, or tenants with a volume each.
        """
        if getattr(getattr(self, 'args', None), 'mode', None) == 'summary':
            return
        users = [config.configuration for config in self.configurations if config.uses_object_storage()]
        store = object_storage.select_store(
            getattr(self.cluster, 'object_stores', None) or {}, self.args_dict.get('request_object_store'), users)
        if store is None:
            return
        if self.multi_tenant_volume:
            raise object_storage.ObjectStorageError(
                f"{', '.join(users)}: a volume per tenant (-mtv) is not possible with object storage")
        self._info(f"\nObject store is {store.name}.")
        if store.source == 'garage':
            self._info(" It is a Garage started for this experiment (for compatibility, not for performance) and "
                       "removed at its end, with the volumes of the SUTs that use it.")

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
                console.info(f"{config.configuration:30s}: SUT is not managed by bexhoma, not swept across resources or DDL parameters")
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
                        requests = {'cpu': cell['cpu'], 'memory': cell['memory'],
                                    'gpu': clone.resources.get('requests', {}).get('gpu', 0)},
                        limits = {'cpu': cell['cpu_limit'], 'memory': cell['memory_limit']},
                        nodes_worker = cell.get('worker_nodes'),
                        )
                    set_cell_storage(clone, f'{base_storage}-{resource_number}', cell)
                if combo:
                    # no persistent volume here (refused by resolve_ddl_parameters())
                    clone.ddl_parameters = {**clone.ddl_parameters, **combo}
                    clone.set_eval_parameters(**{f'ddl_{key}': value for key, value in combo.items()})
                    console.info("{:30s}: DDL parameters {}".format(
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
    @staticmethod
    def _max_time_setting(maxTime: int) -> dict:
        """
        The query management setting for a limit of all runs of a query together.

        :param maxTime: Limit in seconds, 0 for no limit
        :return: ``{'maxTime': ...}``, or empty without a limit, so that ``queries.config`` stays as it is
        :rtype: dict
        """
        return {'maxTime': maxTime} if maxTime > 0 else {}
    def set_querymanagement_quicktest(self,
                                      numRun: int = 1,
                                      datatransfer: bool = False,
                                      maxTime: int = 0) -> None:
        """
        Sets some parameters that are supposed to be suitable for a quick functional test:

        * small number of runs
        * no delay
        * optional data transfer
        * no monitoring

        :param numRun: Number of runs per query (this is for the benchmarker component)
        :param datatransfer: If data should we retrieved and compared
        :param maxTime: Limit in seconds for all runs of a query together, 0 for no limit
        """
        self.set_query_management(
            **self._max_time_setting(maxTime),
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
                    'store': 'parquet',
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
            datatransfer: bool = False,
            maxTime: int = 0) -> None:
        """
        Sets some parameters that are supposed to be suitable for a monitoring test:

        * high number of runs
        * optional delay
        * optional data transfer
        * monitoring active

        :param numRun: Number of runs per query (this is for the benchmarker component)
        :param delay: Number of seconds to wait between queries (this is for the benchmarker component)
        :param datatransfer: If data should we retrieved and compared
        :param maxTime: Limit in seconds for all runs of a query together, 0 for no limit
        """
        self.set_query_management(
            **self._max_time_setting(maxTime),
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

        The logs are parsed after the download: in a re-evaluation the pod still has the DataFrames of the
        previous evaluation, and the download would replace the new ones with them.
        """
        self.cluster.logger.debug('base.evaluate_results()')
        if not self.results.has_result_files():
            console.warning("{:30s}: no results to evaluate (the experiment ended before its first result)".format("Experiment"))
            console.info("{:30s}: uploading full results".format("Experiment"))
            self.results.upload_experiment_file(filename='')
            return
        if len(pod_dashboard) == 0:
            pod_dashboard = self.get_dashboard_pod()
        if self.monitoring_active:
            # fixed phases plus every SUT/cluster/app component registered during the run
            component_types = ['loading', 'benchmarking', 'loader', 'benchmarker'] + list(self.workload['monitoring_components'])
            for component_type in component_types:
                console.info("{:30s}: transforming metrics for {}".format("Experiment", component_type))
                cmd = f'python metrics.evaluation.py -r /results/ -db -ct {component_type} -e {self.code}'
                _, stdout, _ = self.cluster.exec.execute_command_in_pod(
                    command=cmd, pod=pod_dashboard, container="dashboard", timeout=EXEC_LONG_TIMEOUT_SECONDS)
                self.cluster.logger.debug(stdout)
                console.info("{:30s}: transforming metrics for {} completed".format("Experiment", component_type))
        # download evaluation cubes
        console.info("{:30s}: downloading partial results".format("Experiment"))
        self.results.download_experiment_file(filename='')
        self.evaluator.evaluate_results(pod_dashboard)
        self.workload['workflow_errors'] = self.evaluator.workflow_errors
        console.info("{:30s}: uploading full results".format("Experiment"))
        self.results.upload_experiment_file(filename='')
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
                console.info(p, status)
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
            console.info(job, success)
            self.cluster.jobs.delete_job(job)
        # all pods to these jobs
        #self.cluster.jobs.get_job_pods(app, component, self.code, configuration)
        pods = self.cluster.jobs.get_job_pods(app, component, self.code, configuration)
        for p in pods:
            status = self.cluster.api.get_pod_status(p)
            console.info(p, status)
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
        # "all" does not include Secrets (TLS material and SSH keys of the SUTs, see bexhoma.tls, bexhoma.ssh)
        self.cluster.delete_secrets('experiment='+self.code+',component='+TLS_COMPONENT)
        self.cluster.delete_secrets('experiment='+self.code+',component='+SSH_COMPONENT)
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
    def stopped_early(self) -> Optional[str]:
        """Why ``-ff`` stopped the experiment early, or ``None`` if it did not.

        Read from the tests that failed while the experiment ran: in memory, or
        in the result folder for a later ``bexhoma summary``.

        :return: The label of the failed test ``Stopped early ...``.
        :rtype: Optional[str]
        """
        results = getattr(self, 'results', None)
        for passed, label in (results.runtime_test_results() if results is not None else []):
            if passed is False and label.startswith(STOPPED_EARLY):
                return label
        return None
    def _record_workflow_test(self, workflow_actual: dict, workflow_planned: dict) -> None:
        """Record the test ``Workflow as planned``; skipped when ``-ff`` stopped the experiment early.

        An experiment stopped early has not run all planned rounds; the stop
        is a failed test of its own.

        :param workflow_actual: Reconstructed actual workflow dict.
        :param workflow_planned: Planned workflow dict from the workload config.
        """
        if self.stopped_early():
            self._record_skipped_test("Workflow as planned (stopped early, -ff)")
        else:
            self._record_test(self.test_workflow(workflow_actual, workflow_planned), "Workflow as planned")
    def _record_test(self, passed: bool, label: str) -> bool:
        """
        Append a test result to the internal collector and return the passed flag.

        Coerces ``passed`` to a native ``bool`` before storing: callers sometimes
        pass a ``numpy.bool_`` (e.g. from a pandas ``==`` comparison), and
        ``export/report.py``'s frontmatter counters use ``is True``/``is False``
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
    @staticmethod
    def _object_storage_sections(connections_sorted: list) -> list[Section]:
        """
        Build the section on the buckets of the SUTs, one entry per configuration and repetition.

        :param connections_sorted: Connection dicts of ``connections.config``.
        :return: The section ``Object Storage``, or nothing if no DBMS used a bucket.
        :rtype: list[Section]
        """
        lines = []
        seen = set()
        for c in connections_sorted:
            record = c.get('object_storage')
            title = "{}-{}".format(c.get('configuration', c['name']), c.get('parameter', {}).get('numExperiment', '?'))
            if not record or title in seen:
                continue
            seen.add(title)
            lines.append(f"* {title}")
            lines += [f"  * {key}: {record[key]}" for key in (
                'store', 'source', 'endpoint', 'region', 'path_style', 'bucket', 'prefix', 'pair', 'reused')
                if record.get(key) not in (None, '')]
            if record.get('objects') is not None:
                lines.append(f"  * after loading: {record['objects']} objects, {record['bytes']} bytes")
        return [text_section("Object Storage", lines)] if lines else []

    def _loading_provenance_sections(self, connections_sorted: list) -> list[Section]:
        """
        Build the sections on which configurations did not load in this experiment, and record the loading test.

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

        Also builds the sections of the checks of the loaded data that follow
        (reused volumes, init scripts, loader pods, failed loading).

        :param connections_sorted: Connection dicts of ``connections.config``.
        :return: The sections, in the order they are shown.
        :rtype: list[Section]
        """
        if (getattr(self, 'workload', None) or {}).get('loading_active') is False:
            self._record_skipped_test("Loading measured in this experiment (no loading phase in this experiment)")
            return self._volume_check_sections(connections_sorted)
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
        sections = []
        if deactivated:
            sections.append(text_section("Loading Skipped", [
                "* loading skipped by -sl, DBMS not managed by bexhoma, nothing loaded or measured: {}".format(", ".join(deactivated))]))
            reasons.append("loading skipped by -sl, DBMS not managed by bexhoma: {}".format(", ".join(deactivated)))
        if reused:
            sections.append(text_section("Reused Storage", [
                "* loading skipped, loading times inherited from an earlier experiment: {}".format(", ".join(reused))]))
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
            sections.append(text_section("Inherited Loading", [
                "* loading skipped, loading times copied from an earlier repetition: {}".format(", ".join(inherited))]))
        sections += self._volume_check_sections(connections_sorted)
        sections += self._init_script_sections(connections_sorted)
        sections += self._loader_pod_sections(connections_sorted)
        sections += self._loading_failure_sections(connections_sorted)
        return sections

    def _loader_pod_sections(self, connections_sorted: list) -> list[Section]:
        """
        Build the sections on failed loader pods and failed ingestion units, and record the test ``Loader pods without errors``.

        Judged from the result folder only (:func:`bexhoma.loading_checks.check_loader_pods`):
        stored pod and job descriptions of the loading jobs and the
        ``BEXHOMA_INGEST`` lines of the loader container logs. Records nothing
        when no loader pod of this experiment was stored (loading by scripts
        only, or a reused volume).

        :param connections_sorted: Connection dicts of ``connections.config``.
        :return: The sections ``Ingestion`` and ``Loader Pods with Errors``, when they have content.
        :rtype: list[Section]
        """
        from bexhoma.loading_checks import check_loader_pods
        configurations = sorted({c.get('configuration', c['name']) for c in connections_sorted})
        checks = check_loader_pods(getattr(self, 'path', ''), getattr(self, 'appname', 'bexhoma'),
                                   getattr(self, 'code', ''), configurations)
        if not checks:
            return []
        sections = []
        units = [u for check in checks.values() for u in check.units]
        if units:
            lines = []
            for configuration, check in sorted(checks.items()):
                if check.units:
                    num_ok = sum(1 for u in check.units if u.ok)
                    lines.append(f"* {configuration}: {num_ok} of {len(check.units)} units ok")
            sections.append(text_section("Ingestion", lines))
        failed = live_checks.failed_pods(checks)
        if failed:
            sections.append(text_section("Loader Pods with Errors", [
                f"* {configuration}: {failure}"
                for configuration, failures in sorted(failed.items()) for failure in failures]))
        self._record_test(not failed, live_checks.failed_pods_label(live_checks.LOADER_PODS, failed))
        return sections

    def _benchmarker_pod_sections(self, connections_sorted: list) -> list[Section]:
        """
        Build the section on failed benchmarker pods and record the test ``Benchmarker pods without errors``.

        Judged from the stored pod and job descriptions of the benchmarking jobs
        (:func:`bexhoma.loading_checks.check_benchmarker_pods`). A pod that
        failed and was started again by its job (e.g. evicted) counts, even
        when the job ended complete. Records nothing when no benchmarker pod
        description was stored.

        :param connections_sorted: Connection dicts of ``connections.config``.
        :return: The section ``Benchmarker Pods with Errors``, when a pod failed.
        :rtype: list[Section]
        """
        from bexhoma.loading_checks import check_benchmarker_pods
        configurations = sorted({c.get('configuration', c['name']) for c in connections_sorted})
        checks = check_benchmarker_pods(getattr(self, 'path', ''), getattr(self, 'appname', 'bexhoma'),
                                        getattr(self, 'code', ''), configurations)
        if not checks:
            return []
        failed = live_checks.failed_pods(checks)
        self._record_test(not failed, live_checks.failed_pods_label(live_checks.BENCHMARKER_PODS, failed))
        if failed:
            return [text_section("Benchmarker Pods with Errors", [
                f"* {configuration}: {failure}"
                for configuration, failures in sorted(failed.items()) for failure in failures])]
        return []

    def _loading_failure_sections(self, connections_sorted: list) -> list[Section]:
        """
        Build the section on why a load counts as failed, and record the test ``Loading completed without failures``.

        The reasons are collected while loading (``loading_failed`` of the
        connection, e.g. a SUT restart during the load or a script upload that
        failed). A volume of a failed load is never labelled ``loaded=True``.
        Results written before ``loading_failed`` was recorded record nothing.

        :param connections_sorted: Connection dicts of ``connections.config``.
        :return: The section ``Failed Loading``, when a load failed.
        :rtype: list[Section]
        """
        failed = live_checks.loading_failures(connections_sorted)
        if failed is None:
            return []
        self._record_test(not failed, live_checks.loading_failures_label(failed))
        if failed:
            return [text_section("Failed Loading", [
                f"* {configuration}: {reason}"
                for configuration, reasons in sorted(failed.items()) for reason in reasons])]
        return []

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
        return live_checks.init_script_errors(getattr(self, 'path', ''), getattr(self, 'appname', 'bexhoma'),
                                              configurations)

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
        return live_checks.init_scripts_not_run(getattr(self, 'path', ''), getattr(self, 'appname', 'bexhoma'),
                                                connections_sorted)

    def _init_script_sections(self, connections_sorted: list) -> list[Section]:
        """
        Build the section on loading scripts that failed, and record the test ``Init scripts without errors``.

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
        :return: The section ``Init Scripts with Errors``, when a script failed or did not run.
        :rtype: list[Section]
        """
        configurations = {c.get('configuration', c['name']) for c in connections_sorted}
        errors = self._init_script_errors(list(configurations))
        volume_errors: dict = {}
        unknown: set = set()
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
            return []
        if errors or volume_errors or not_run:
            lines = ["* {}: {}".format(configuration, ", ".join(scripts))
                     for configuration, scripts in sorted(errors.items())]
            lines += ["* {}: not run: {}".format(configuration, ", ".join(scripts))
                      for configuration, scripts in sorted(not_run.items())]
            lines += ["* {}: reused volume was loaded with failed scripts: {}".format(
                          configuration, ", ".join(f"{phase} {count}" for phase, count in phases.items()))
                      for configuration, phases in sorted(volume_errors.items())]
            self._record_test(False, live_checks.init_scripts_label(errors, not_run, volume_errors))
            return [text_section("Init Scripts with Errors", lines)]
        if unknown:
            self._record_skipped_test("{} (unknown, volume loaded before error counts: {})".format(
                live_checks.INIT_SCRIPTS, ", ".join(sorted(unknown))))
        else:
            self._record_test(True, live_checks.INIT_SCRIPTS)
        return []

    def _volume_check_sections(self, connections_sorted: list) -> list[Section]:
        """
        Build the section on the DDL and loading values reused volumes brought along, and record their test.

        A reused volume's values win over the requested ones (it holds the
        data, see ``SutConfiguration.apply_volume_parameters``). The test
        ``Data parameters as requested`` fails when a given value differs from
        the volume's, is skipped when a volume has no label for a value (loaded
        before the labels existed: assumed as requested), and passes otherwise.
        Results written before ``volume_check`` was recorded record nothing.

        :param connections_sorted: Connection dicts of ``connections.config``.
        :return: The section ``Data Parameters of Reused Volumes``, when a volume brought values.
        :rtype: list[Section]
        """
        recorded = [c for c in connections_sorted if 'volume_check' in c]
        if not recorded:
            return []
        checks: dict = {}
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
        sections = []
        if lines or differences or assumed:
            lines += [f"* differs, the run used the volume's value: {difference}" for difference in differences]
            if assumed:
                lines.append("* no label on the volume (loaded before the labels existed), assumed as requested: {}".format(
                    ", ".join(assumed)))
            sections.append(text_section("Data Parameters of Reused Volumes", lines))
        if differences:
            self._record_test(False, "Data parameters as requested (volume differs: {})".format("; ".join(differences)))
        elif assumed:
            self._record_skipped_test("Data parameters as requested (unknown, assumed: {})".format(", ".join(assumed)))
        else:
            self._record_test(True, "Data parameters as requested")
        return sections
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
                filename = self.results.result_filename_local("queries.config")#self.path+"/queries.config"
                # queries.config is only written once run_pod() submits the first
                # benchmarker job; it may not exist yet if the experiment was aborted
                # (e.g. --experiment-timeout) during loading or before the first round.
                if os.path.isfile(filename):
                    queryconfig = read_config_file(filename)
                    for k,v in self.workload.items():
                        queryconfig[k] = v
                    # atomic write: see matching comment in
                    # configurations/benchmarking.py::BenchmarkRunner.run_pod()
                    write_config_file(filename, queryconfig)
        filename = 'queries.config'
        filename_local = self.results.result_filename_local(filename)
        if os.path.isfile(filename_local):
            console.info("{:30s}: uploading workload file".format("Experiment"))
            self.results.upload_experiment_file(filename=filename)

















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
            scripts = []
            for client_round in config.experiment_dict.get('benchmarker') or []:
                for entry in client_round:
                    scripts += [s for s in entry.get('resetscript') or [] if s not in scripts]
            if not scripts:
                console.warning(f"{config.configuration:30s}: WARNING - -ar is set, but there is no reset script for this DBMS and benchmark")
                warned.append(config.configuration)
                continue
            folder = self.experiments_configfolder + '/' + config.path_experiment_docker
            missing = [s for s in scripts if not os.path.isfile(folder + '/' + s)]
            if missing:
                console.warning(f"{config.configuration:30s}: WARNING - reset scripts {missing} not found in {folder}, they will be skipped")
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
        skipped: dict = {}
        for config in self.configurations:
            if getattr(config, 'loading_deactivated', False):
                continue
            folder = self.experiments_configfolder + '/' + config.path_experiment_docker
            for script in config.indexscript or []:
                step = next((name for prefix, name in self.POST_LOAD_STEPS.items() if script.startswith(prefix)), None)
                if step and not os.path.isfile(folder + '/' + script):
                    skipped.setdefault(config.configuration, []).append(step)
        for configuration, steps in skipped.items():
            console.info(f"{configuration:30s}: no script for {', '.join(steps)} in this DBMS, skipped")
        return skipped




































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
                console.error(e)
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
                filename_local = self.results.result_filename_local(filename)
                (timing_start, timing_end) = get_job_timing(filename_local)
                #(timing_start, timing_end) = get_job_timing(self.path+"/"+filename)
                self.cluster.logger.debug(f"Found times {(timing_start, timing_end)}")
                if (timing_start, timing_end) == (0,0):
                    console.error(f"Error in {filename}: no start and end times")
                    # the pod is left out of the job's timing, so the phase may look shorter
                    self.results.record_runtime_failure(f"Start and end time in pod log {filename}")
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
    def end_benchmarking(self,
                         jobname: str,
                         config: Any = None,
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
                return self.results.upload_experiment_file(filename=filename)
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
            if not self._store_benchmarker_times(jobname, config, job_labels[jobname], upload, fetch):
                return
        evaluator = self._evaluator_of_job(jobname)
        # the evaluator keeps counters; parsing is CPU-bound and gains nothing from threads
        with self.results.result_files_lock():
            evaluator.end_benchmarking(jobname)

    def _evaluator_of_job(self, jobname: str):
        """Return the evaluator of a benchmarker job: of its benchmark in the round (last part of the name), else the experiment's.

        :param jobname: Name of the job.
        :return: The evaluator.
        """
        if self.benchmarks:
            try:
                benchmark_run = int(jobname.split("-")[-1])
                return self.benchmarks[benchmark_run - 1].evaluator
            except (IndexError, ValueError):
                return self.evaluator
        return self.evaluator

    def _store_benchmarker_times(self, jobname: str, config, labels: dict, upload, fetch) -> bool:
        """Store the times of a benchmarker job's pods in the connection files and fetch the metrics of the job.

        :param jobname: Name of the job.
        :param config: The configuration, or None.
        :param labels: Labels of the job (``start_time``, ``connection``).
        :param upload: Uploads a file of the result folder to the dashboard pod.
        :param fetch: Fetches (or queues) the metrics of a component.
        :return: False if the job has no start and end times (recorded as a failed test).
        :rtype: bool
        """
        # get pairs (start,end) of benchmarking pods
        timing_benchmarker = self.get_job_timing_benchmarking(jobname)
        if not timing_benchmarker:
            console.warning(f"{jobname:30s}: no timing data found for job {jobname}")
            self.results.record_runtime_failure(f"Start and end times of job {jobname}")
            return False
        # Unzip the pairs into two separate lists: firsts and seconds
        firsts, seconds = zip(*timing_benchmarker)
        # Find the minimum of the first entries and the maximum of the second entries
        start_time = min(firsts)
        end_time = max(seconds)
        if config is not None:
            config.benchmarking_timespans = {}
            config.benchmarking_timespans['benchmarker'] = timing_benchmarker
        start_time_job = int(labels['start_time'])
        connection = labels['connection']
        if config is not None:
            self._write_individual_timespans(config, connection, upload)
        time_now = str(datetime.now())
        end_time_job = int(datetime.timestamp(datetime.strptime(time_now,'%Y-%m-%d %H:%M:%S.%f')))
        console.info(f"{connection:30s}: showing benchmarker times")
        console.info(f"{connection:30s}: benchmarker timespan job from {start_time_job} to {end_time_job}")
        console.info(f"{connection:30s}: benchmarker timespan pods from {start_time} to {end_time}")
        console.info(f"{connection:30s}: benchmarker timespan (start to end single container [s]) = {end_time-start_time}")
        console.info(f"{connection:30s}: benchmarker times (start/end per pod and container) = {timing_benchmarker}")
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
            if config is not None and config.benchmark is not None:
                self._write_connections_timespans(config, connection, upload)
            # get monitoring for benchmarking
            if self.monitoring_active:
                window = dict(connection=connection, connection_file=connection+'.config', experiment=self.code,
                              time_start=start_time, time_end=end_time, pod_dashboard=pod_dashboard)
                self._fetch_benchmarking_metrics(config, connection, window, fetch)
        return True

    def _write_individual_timespans(self, config, connection: str, upload) -> None:
        """Write the benchmarking timespans into the connection's own config file and upload it.

        Persisted at once, whether or not there is a dashboard pod, so the
        timing survives a later overwrite of the combined ``connections.config``
        (e.g. by dbmsbenchmarker's benchmark.py expansion). The upload keeps
        :meth:`evaluate_results`' download from overwriting it with the pod's
        copy written at job submission.

        :param config: The configuration, with ``benchmarking_timespans``.
        :param connection: Name of the connection.
        :param upload: Uploads a file of the result folder to the dashboard pod.
        """
        individual_config_path = self.path + "/" + connection + ".config"
        if not os.path.exists(individual_config_path):
            console.warning(f"{connection:30s}: WARNING - individual config not found: {individual_config_path}")
            return
        try:
            individual_conns = read_config_file(individual_config_path)
            for ki, ci in enumerate(individual_conns):
                if ci['name'] == connection:
                    individual_conns[ki]['hostsystem']['benchmarking_timespans'] = config.benchmarking_timespans
                    break
            write_config_file(individual_config_path, individual_conns)
            console.info(f"{connection:30s}: wrote benchmarking_timespans to {individual_config_path}")
            upload(connection + '.config')
        except Exception as exc:
            console.warning(f"{connection:30s}: WARNING - could not update {individual_config_path}: {exc}")

    def _write_connections_timespans(self, config, connection: str, upload) -> None:
        """Write the benchmarking timespans of a connection into ``connections.config`` and upload it.

        :param config: The configuration, with ``benchmarking_timespans``.
        :param connection: Name of the connection.
        :param upload: Uploads a file of the result folder to the dashboard pod.
        """
        filename = 'connections.config'
        connectionfile = self.path+"/"+filename
        # jobs of other configurations may end at the same time (see parallel_steps)
        with self.results.result_files_lock():
            connections = read_config_file(connectionfile)
            for c in connections:
                if c['name'] == connection:
                    c['hostsystem']['benchmarking_timespans'] = config.benchmarking_timespans
                    console.info("{:30s}: found and updated times {}".format(c['name'], config.benchmarking_timespans))
                    break
            write_config_file(connectionfile, connections)
        # upload connections infos with benchmarking times
        stdout = upload(filename)
        self.cluster.logger.debug(stdout)

    def _fetch_benchmarking_metrics(self, config, connection: str, window: dict, fetch) -> None:
        """Fetch the metrics of the benchmarking phase: SUT, further deployments, StatefulSets, benchmarker.

        The benchmarker is not part of the SUT: only ``-mc`` fetches it.

        :param config: The configuration.
        :param connection: Name of the connection.
        :param window: ``connection``, ``connection_file``, ``experiment``,
            ``time_start``, ``time_end`` and ``pod_dashboard`` of the fetches.
        :param fetch: Fetches (or queues) the metrics of a component.
        """
        if 'deployment' in config.deployment_infos:
            for name, deployment in config.deployment_infos['deployment'].items():
                console.info(f"{connection:30s}: needs monitoring (common metrics) for deployment {name}")
                if name=='sut' and config.monitoring_sut:
                    console.info(f"{connection:30s}: collecting execution metrics of SUT at connection {connection}")
                    fetch(title="Benchmarking phase: SUT deployment", container="dbms", component=name,
                          component_type="benchmarking", metrics_type="metrics", **window)
                elif name!='sut':
                    console.info(f"{connection:30s}: collecting execution metrics of {name} at connection {connection}")
                    fetch(title=f"Benchmarking phase: component {name}", container=deployment['containers'][0],
                          component=name, component_type=f"{name}benchmarking", metrics_type="metrics", **window)
        if 'statefulset' in config.deployment_infos:
            for name in config.deployment_infos['statefulset']:
                console.info(f"{connection:30s}: needs monitoring (custom metrics) for stateful set {name}")
                console.info(f"{connection:30s}: collecting execution metrics of {name} at connection {connection}")
                fetch(title=f"Benchmarking phase: component {name}", container="dbms", component=name,
                      component_type=f"{name}benchmarking", metrics_type=f"metrics_{name}", **window)
        if self.cluster.monitor_cluster_active:
            console.info(f"{connection:30s}: collecting metrics of benchmarker at connection {connection}")
            fetch(title="Benchmarking phase: component benchmarker", container="dbmsbenchmarker",
                  component="benchmarker", component_type="benchmarker", metrics_type="metrics", **window)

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
    def build_summary_header(self) -> tuple:  # noqa: C901 - existing, not split yet (#1014)
        """
        Build the header of the summary: workload metadata, per-connection details and the checks of loading and SUT pods.

        Reads ``queries.config`` into ``self.workload`` and records the tests of
        the header (loading, SUT restarts, replaced pods, host information).

        :return: Tuple of (sections, connections_sorted, monitoring_applications) where sections
                 are the header's sections in display order, connections_sorted is a list of
                 connection dicts ordered by name and monitoring_applications maps component
                 title to a DataFrame of application metrics.
        """
        sections = [Section(heading="Show Summary", level=2, blank_after_heading=False)]
        pd.set_option("display.max_rows", None)
        pd.set_option('display.max_colwidth', None)
        pd.set_option('display.max_rows', 500)
        pd.set_option('display.max_columns', 500)
        pd.set_option('display.width', 1000)
        resultfolder = self.cluster.config['benchmarker']['resultfolder']
        code = self.code
        self.workload = read_config_file(resultfolder+"/"+code+"/queries.config")
        lines = [self.workload['name'], "* Type: "+self.workload['type']]
        if 'duration' in self.workload:
            lines.append("* Duration: {}s ".format(self.workload['duration']))
        else:
            lines.append("* Duration: {}s ".format('missing'))
        lines.append("* Code: "+code)
        lines.append("* "+self.workload['intro'])
        lines.append("* "+self.workload['info'].replace('\n', '\n  * '))
        if 'workflow_errors' in self.workload and len(self.workload['workflow_errors']) > 0:
            for error, messages in self.workload['workflow_errors'].items():
                lines.append("* Error: "+error)
                lines += ["  * "+message for message in messages]
        sections.append(text_section("Workload", lines))
        if 'sut_service' in self.workload or 'sut_stopped' in self.workload:
            lines = []
            for c in sorted(self.workload.get('sut_service', {})):
                lines += [c, "* {}".format(self.generate_port_forward(self.workload['sut_service'][c]))]
            for c in sorted(self.workload.get('sut_stopped', {})):
                lines += [c, "* {}".format(self.workload['sut_stopped'][c])]
            sections.append(text_section("Services", lines))
        connections = read_config_file(resultfolder+"/"+code+"/connections.config")
        connections_sorted = sorted(connections, key=lambda c: c['name'])
        monitoring_applications = dict()
        for component, title in (self.workload.get('monitoring_components') or {}).items():
            df_monitoring_app = self._application_metrics(connections_sorted, component)
            if df_monitoring_app is not None:
                monitoring_applications[title] = df_monitoring_app
        lines = []
        for c in connections_sorted:
            lines.append("* {} uses docker image {}".format(c['name'], c['parameter']['dockerimage']))
            lines += [f"  * {key}:{info}" for key, info in c['hostsystem'].items() if 'timespan' not in key and key != 'pod_uid' and info is not None and not info=="" and not str(info)=="0" and not info==[]]
            if 'sut' in c and len(c['sut']) > 0:
                for i, sut in enumerate(c['sut']):
                    lines.append(f"  * sut {i}")
                    lines += [f"    * {key}:{info}" for key, info in sut.items() if 'timespan' not in key and key != 'pod_uid' and info is not None and not info=="" and not str(info)=="0" and not info==[]]
            if 'worker' in c and len(c['worker']) > 0:
                for worker_type in c['worker'].keys():
                    for i, worker in enumerate(c['worker'][worker_type]):
                        lines.append(f"  * {worker_type} {i}")
                        lines += [f"    * {key}:{info}" for key, info in worker.items() if 'timespan' not in key and key != 'pod_uid' and not info=="" and not str(info)=="0" and not info==[]]
            if 'connection_parameter' in c['parameter'] and len(c['parameter']['connection_parameter']) > 0:
                for i, parameters in c['parameter']['connection_parameter'].items():
                    if i == "resources_total" and isinstance(parameters, dict):
                        # requested by the SUT pod plus all StatefulSets (dbms containers)
                        lines.append("  * resources_total: {} CPU, {} GiB RAM requested in {} pods".format(
                            parameters.get('cpu'), parameters.get('memory_gib'), parameters.get('pods')))
                        for component, entry in parameters.get('components', {}).items():
                            lines.append("    * {}: {} x, {} CPU, {} GiB RAM".format(
                                component, entry.get('replicas'), entry.get('cpu'), entry.get('memory_gib')))
                    if i == "load_durability":
                        lines.append(f"  * load_durability: {parameters}")
                    if i == "eval_parameters":
                        lines.append("  * "+i)
                        lines += [f"    * {key}:{info}" for key, info in parameters.items() if 'timespan' not in key and not info=="" and not str(info)=="0" and not info==[]]
        sections.append(text_section("Connections", lines))
        sections += self._object_storage_sections(connections_sorted)
        sections += self._loading_provenance_sections(connections_sorted)
        result_dir = Path(resultfolder) / code
        total_restarts = live_checks.sut_restarts_total(result_dir)
        if total_restarts is not None:
            per_pod_summary = sut_restarts.read_restart_summaries(result_dir)
            restart_details = sut_restarts.collect_restart_details(result_dir)
            lines = []
            for pod, summary in per_pod_summary.items():
                lines.append(f"* {pod}: {summary}")
                lines += [f"  * {sut_restarts.format_detail(detail)}" for detail in restart_details if detail.pod == pod]
            sections.append(text_section("SUT Container Restarts", lines))
            self._record_test(total_restarts == 0, live_checks.SUT_RESTARTS)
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
        sections += self._test_sut_pods_not_replaced(connections_sorted, sut_restarts.read_snapshot_uids(result_dir, code))
        self._test_host_info_complete(connections_sorted)
        return sections, connections_sorted, monitoring_applications
    def _application_metrics(self, connections: list[dict], component: str) -> Optional[pd.DataFrame]:
        """
        The curated application metrics of one monitoring component, one row per connection.

        For each connection the first five active metrics of type ``application`` that
        have data; DBMS may have different ones, the table has the columns of all.
        Counters as their growth (:func:`~bexhoma.monitoring_math.counter_total`),
        everything else as the maximum.

        :param connections: Connection dicts of ``connections.config``, ordered by name.
        :param component: Monitoring component, e.g. ``benchmarking``.
        :return: One column per metric, index ``DBMS``, or ``None`` when no metric has data.
        :rtype: pandas.DataFrame | None
        """
        data = {}
        shown: dict = {}
        for connection in connections:
            column = connection.get('orig_name', connection['name'])
            number = 0
            for metricname, metric in ((connection.get('monitoring') or {}).get('metrics') or {}).items():
                if number >= 5:
                    break
                if metric['type'] == 'application' and metric['active'] == True:  # noqa: E712 - the value may be a numpy.bool_, which is not True
                    if metricname not in data:
                        data[metricname] = self.evaluator.get_monitoring_metric(metric=metricname, component=component)
                    if column in data[metricname].columns:
                        shown.setdefault(metricname, metric)
                        number += 1
        list_monitoring_app = list()
        for metricname, metric in shown.items():
            df = data[metricname]
            if metric['metric'] == 'counter':
                df = counter_total(df, component)
            else:
                df = df.max().sort_index()
            df_cleaned = pd.DataFrame(df)
            df_cleaned.columns = [metric['title']]
            if not df_cleaned.empty:
                list_monitoring_app.append(df_cleaned.copy())
        if len(list_monitoring_app) == 0:
            return None
        df_monitoring_app = pd.concat(list_monitoring_app, axis=1).round(2)
        df_monitoring_app = df_monitoring_app.reindex(index=evaluators.natural_sort(df_monitoring_app.index))
        return df_monitoring_app.rename_axis(index="DBMS")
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
    def _test_sut_pods_not_replaced(self, connections_sorted: list, snapshot_uids: Optional[dict] = None) -> list[Section]:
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
        :return: The section ``SUT Pods Replaced``, when a pod was replaced.
        :rtype: list[Section]
        """
        replaced = live_checks.replaced_sut_pods(connections_sorted, snapshot_uids)
        if replaced is None:
            return []
        self._record_test(not replaced, live_checks.replaced_sut_pods_label(replaced))
        if replaced:
            return [text_section("SUT Pods Replaced", [f"* {entry}" for entry in replaced])]
        return []
    def show_summary(self, write_report: bool = False, exports=()):
        """
        Tell that this experiment has no summary.

        A summary is built by the benchmarks of an experiment (see
        :meth:`~bexhoma.experiments.mixed.MixedExperiment.show_summary`). An experiment of
        this base class has none: ``bexhoma summary`` arrives here for a result folder
        whose workload ``type`` no registered benchmark claims.

        Recorded as a failed test, so ``bexhoma summary`` exits 1 instead of
        ending without any test.

        :param write_report: Accepted for signature parity; no report is written.
        :param exports: Accepted for signature parity; nothing is exported.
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
    def short_phase_connections(self, evaluate: Any, component: str, connections) -> set:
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
    def show_summary_monitoring_table(self, evaluate: Any, component: str) -> Tuple[list, set]:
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
    #: Traffic of the pods of a component in the table of :meth:`_object_storage_io_section`.
    OBJECT_STORAGE_IO_METRICS = (
        ('total_network_rx', 'Network Rx [MiB]'), ('total_network_tx', 'Network Tx [MiB]'),
        ('total_fs_read', 'Filesystem Read [MiB]'), ('total_fs_write', 'Filesystem Write [MiB]'))
    def _object_storage_io_section(self, component: str, title: str, short: set) -> list[Section]:
        """
        Build the table of network, disk and S3 traffic of one component, for connections with a bucket.

        With data in object storage most traffic goes over the network, and disk I/O shows only the
        local cache. The network metrics count all traffic of the pods, so the clients' as well; the
        S3 counters of the DBMS (application metrics that need object storage, ``-ma``) tell the
        part of the object store. A client component is only shown when its jobs use the bucket.

        :param component: Monitoring component, e.g. ``benchmarking``.
        :param title: Title of the component.
        :param short: Connections whose phase was too short to measure the pods
            (:meth:`short_phase_connections`).
        :return: The section, or nothing without a bucket or without data.
        :rtype: list[Section]
        """
        connections = {}
        for connection in read_connections(self.evaluator.path):
            record = connection.get('object_storage')
            if record and (component not in JOB_COMPONENTS or record.get('jobs')):
                connections[connection['name']] = connection
        if not connections:
            return []
        metrics = list(self.OBJECT_STORAGE_IO_METRICS)
        s3_metrics = {}
        for connection in connections.values():
            for key, metric in ((connection.get('monitoring') or {}).get('metrics') or {}).items():
                if (metric.get('type') == 'application' and metric.get('active')
                        and metric.get('needs') == object_storage.NEEDS_OBJECT_STORAGE):
                    s3_metrics[key] = metric['title']
        columns = []
        for key, column in metrics + list(s3_metrics.items()):
            df = self.evaluator.get_monitoring_metric(metric=key, component=component)
            df = df[[name for name in df.columns if name in connections]]
            if df.empty:
                continue
            total = counter_total(df, component, scoped_job_connections(list(connections.values()), component, key))
            table = pd.DataFrame({column: total}).round(2)
            columns.append(table if key in s3_metrics else self.mark_not_measurable(table, short, column))
        if not columns:
            return []
        df = pd.concat(columns, axis=1)
        df = df.reindex(index=evaluators.natural_sort(df.index))
        df.index.names = ["DBMS"]
        return [Section(heading=f"Object Storage I/O: {title}", level=3, dataframe=df, link_connections=True,
                        key=f"{MONITORING_KEY_PREFIX}object_storage:{component}")]
    def build_summary_monitoring(self) -> list[Section]:
        """
        Build the monitoring tables for all registered monitoring components and record test results.

        The ``### Monitoring`` heading is only shown when at least one component
        has collected data. The table of a component has the key
        ``monitoring:<component>``; the report shows the same tables. Results
        are appended to ``self._test_results`` via :meth:`_record_test`.

        :return: The sections, in the order they are shown.
        :rtype: list[Section]
        """
        if not (self.monitoring_active or self.cluster.monitor_cluster_active):
            return []
        sections = []
        sections_io = []
        optional_components = self.workload.get('optional_monitoring_components', [])
        header_printed = False
        for component, title in self.workload['monitoring_components'].items():
            df_monitoring, short = self.show_summary_monitoring_table(self.evaluator, component)
            if len(df_monitoring) > 0:
                if not header_printed:
                    sections.append(Section(heading="Monitoring", level=3, blank_after_heading=False))
                    header_printed = True
                df = pd.concat(df_monitoring, axis=1).round(2)
                df = df.reindex(index=evaluators.natural_sort(df.index))
                df.index.names = ["DBMS"]
                # a phase too short to hold the scrapes it needs is not measurable:
                # its row shows n/a and is left out of the test
                measurable = df.drop(index=[connection for connection in df.index if connection in short])
                sections.append(Section(heading=title, level=3, dataframe=self.mark_not_measurable(df, short),
                                        link_connections=True, key=MONITORING_KEY_PREFIX + component))
                sections_io += self._object_storage_io_section(component, title, short)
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
        sections += sections_io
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
        sections += self._expected_metrics_sections()
        # dbmsbenchmarker stores a metric Prometheus did not return as NaN (zeros
        # before 0.18.0), so why it is missing is only in the logs of the processes fetching it
        missing = missing_metrics.collect_missing_metrics(
            Path(self.evaluator.path), optional_components, scrape_interval=self.scrape_interval())
        if missing:
            lines = []
            for entry in missing:
                connection = f" for connection {entry.connection}" if entry.connection else ""
                expected = f", expected: {entry.expected}" if entry.expected else ""
                warning = f", warning: {entry.warning}" if entry.warning else ""
                failed = ", request failed" if entry.failed else ""
                lines.append(f"* {entry.title}{connection} ({entry.source}{failed}{expected}{warning})")
            sections.append(text_section("Missing Monitoring Metrics", lines))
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
        return sections

    def _expected_metrics_sections(self) -> list[Section]:
        """Record ``All expected metrics present`` from the result folder (see :mod:`bexhoma.expected_metrics`).

        Every metric a fetch was going to write must be in the folder, as its own
        file or, after ``-rp``, as a column of the aggregate. Only presence is
        checked: 0 or NaN over a whole window can be a correct value. Reads only
        local files, so ``bexhoma summary`` gives the same result on the run's
        folder, on one cleaned by ``-rp`` and on a published copy. The outcome is
        kept for ``report/metrics-check.csv``.

        :return: The section ``Expected Monitoring Metrics Missing``, when a metric is missing.
        :rtype: list[Section]
        """
        path = Path(self.evaluator.path)
        result = expected_metrics.check(path, self.workload.get(expected_metrics.WORKLOAD_KEY))
        self._expected_metrics_result = result
        label = "All expected metrics present"
        if result.skipped:
            if self.workload.get('monitoring_components'):
                self._record_skipped_test(f"{label} ({result.skipped})")
            return []
        if result.list_missing:
            rows = self.workload.get(expected_metrics.WORKLOAD_KEY)
            self._record_test(False, f"{label} (list missing: {expected_metrics.FILENAME} "
                                     f"although queries.config records {rows} rows)")
            return []
        if not result.rows:
            return []
        if result.passed:
            self._record_test(True, f"{label} ({len(result.rows)} metric files)")
            return []
        groups = expected_metrics.describe(result)
        lines = []
        for connection, component_type, text in groups:
            lines.append(f"* {connection} {component_type}: {text}")
            # the fetch log names the cause (traceback, kubectl exit code), when it is in the folder
            log = path / missing_metrics.fetch_log_name(connection, component_type)
            if log.is_file():
                log_lines = [line for line in log.read_text(encoding='utf-8', errors='replace').splitlines() if line.strip()]
                lines += [f"  * `{line[:200]}`" for line in log_lines[-3:]]
        total = len(result.rows) + sum(1 for m in result.misses if m.status == expected_metrics.STATUS_NOT_FETCHED)
        examples = "; ".join(f"{c} {t}" for c, t, _ in groups[:5]) + ("; ..." if len(groups) > 5 else "")
        self._record_test(False, f"{label} (missing: {len(result.misses)} of {total}; {examples})")
        return [text_section("Expected Monitoring Metrics Missing", lines)]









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
