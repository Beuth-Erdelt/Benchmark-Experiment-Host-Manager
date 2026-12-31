"""Core DBMS configuration class for bexhoma experiments."""
from __future__ import annotations

import copy
from datetime import datetime
import logging
import os
import re
from typing import TYPE_CHECKING, Any, Optional, cast

from bexhoma import ceph_storage, console, ddl_parameters, object_storage
from bexhoma.cli_args import abbreviate_storage_name, limit_name, storage_suffix
from bexhoma.load_durability import (DEFAULT_LEVEL, conflicting_set_args, expand_durability_placeholders,
                                     server_wide_settings)

from ..cluster.process import CLUSTER_KUBECTL_TIMEOUT_SECONDS
from .benchmarking import BenchmarkRunner
from .host import HostProbe
from .lifecycle import LifecycleManager
from .loading import LoadingCoordinator
from .manifest import ManifestBuilder
from .metrics import MetricsCollector
from .object_storage import ObjectStorageManager
from .status import ComponentStatus

if TYPE_CHECKING:
    from bexhoma.loading_idle import IdleWatch

__all__ = ['SutConfiguration']


def component_counts(resources: dict) -> dict:
    """The pods of the StatefulSet components sized on their own (``replicas_<component>``, see :meth:`SutConfiguration.get_num_worker`).

    Not the SUT and the pool: they are Deployments and hold no part of the data.

    :param resources: :attr:`SutConfiguration.resources`.
    :return: Number of pods per ``component`` label.
    :rtype: dict[str, int]
    """
    return {key[len('replicas_'):]: int(count) for key, count in resources.items()
            if key.startswith('replicas_') and key not in ('replicas_sut', 'replicas_pooling')}


class SutConfiguration:
    """Manage a single DBMS configuration plugged into a bexhoma experiment.

    A configuration object is created for each DBMS variant under test and
    attached to a :class:`~bexhoma.experiments.base` experiment.  It holds
    all deployment parameters, tracks loading and benchmarking state, and
    provides access to eight specialised helper objects:

    * :attr:`status` — :class:`~.status.ComponentStatus`
    * :attr:`host` — :class:`~.host.HostProbe`
    * :attr:`lifecycle` — :class:`~.lifecycle.LifecycleManager`
    * :attr:`loader` — :class:`~.loading.LoadingCoordinator`
    * :attr:`runner` — :class:`~.benchmarking.BenchmarkRunner`
    * :attr:`metrics` — :class:`~.metrics.MetricsCollector`
    * :attr:`manifest` — :class:`~.manifest.ManifestBuilder`
    * :attr:`object_storage` — :class:`~.object_storage.ObjectStorageManager`
    """

    #: Class-level counter used to give each configuration a unique suffix.
    configurations: dict = {}

    # Set while the experiment runs, absent before: read them with getattr().
    volume_labels: dict            #: Labels of the loaded volume this configuration found.
    loading_skipped: list          #: Listed loading scripts that the folder of the DBMS does not have.
    loading_expected: list         #: Loading scripts that must leave a log.
    loading_idle_watch: IdleWatch | None   #: Watches a load for progress (``-lit``).
    loading_idle_error: str        #: Why the CPU of the loading pods could not be read.

    def __init__(
        self,
        experiment,
        docker: Optional[str] = None,
        configuration: str = '',
        script: Optional[str] = None,
        alias: Optional[str] = None,
        num_experiment_to_apply: Optional[int] = None,
        clients: list | None = None,
        dialect: str = '',
        worker: int = 0,
        dockerimage: str = '',
    ) -> None:
        """Initialise a DBMS configuration that is plugged into an experiment.

        :param experiment: Parent experiment object this configuration belongs to.
        :param docker: Name of the Docker image (used as SUT template key).
        :param configuration: Human-readable configuration name; defaults to docker + counter suffix.
        :param script: Key of the init script to use for loading; defaults to experiment's script.
        :param alias: Optional display alias shown in result reports; by default the
            ``template.alias`` of the DBMS in ``cluster.config``.
        :param num_experiment_to_apply: Number of benchmark runs to perform; defaults to
            experiment setting.
        :param clients: Unused legacy parameter.
        :param dialect: SQL dialect string forwarded to dbmsbenchmarker; by default the
            ``template.dialect`` of the DBMS in ``cluster.config``.
        :param worker: Number of worker pods to co-deploy alongside the SUT.
        :param dockerimage: Docker image name of the SUT.
        """
        if clients is None:
            clients = [1]
        self.logger = logging.getLogger('bexhoma')                              #: Logger for this configuration.
        self.experiment = experiment                                             #: Parent experiment object.
        self.docker: str = cast(str, docker)                                                     #: Name of the Docker image.
        if len(configuration) == 0:
            configuration = self.docker
            if configuration not in SutConfiguration.configurations:
                SutConfiguration.configurations[configuration] = 1
            else:
                SutConfiguration.configurations[configuration] += 1
            configuration = configuration + '-' + str(SutConfiguration.configurations[configuration])
        self.configuration = configuration                                       #: Name of the configuration; default: docker image name with counter suffix.
        self.volume = self.experiment.volume                                     #: Name of the persistent volume used by this configuration.
        if docker is not None:
            self.dockertemplate = copy.deepcopy(                                 #: Template of the Docker information taken from cluster.config.
                self.experiment.cluster.dockers[self.docker])
        if script is not None:
            self.script = script                                                 #: Key of the init script used for loading.
            self.initscript = self.experiment.cluster.volumes[
                self.experiment.volume]['initscripts'][self.script]              #: Init script definition dict.
        else:
            self.script = self.experiment.script                                 #: Key of the init script used for loading.
            self.initscript = self.experiment.cluster.volumes[
                self.experiment.volume]['initscripts'][self.script]              #: Init script definition dict.
        self.indexing = self.experiment.indexing                                 #: Key of the indexing script, or falsy if no separate indexing step.
        if self.indexing:
            self.indexscript = self.experiment.cluster.volumes[
                self.experiment.volume]['initscripts'][self.indexing]            #: Indexing script definition dict.
        else:
            self.indexscript = []                                                #: Empty when no separate indexing step is configured.
        self.load_durability = getattr(experiment, 'load_durability', DEFAULT_LEVEL)  #: Requested import durability (-xld): durable, relaxed or unsafe.
        self.load_durability_scripts: list | None = None                         #: Durability scripts included in the loading phase; None until loading starts.
        if alias is None and docker is not None:
            alias = (self.dockertemplate.get('template') or {}).get('alias')     # one alias per DBMS: template.alias in cluster.config
        self.alias = alias                                                       #: Human-readable alias for this configuration in result reports; default: ``template.alias`` of the DBMS.
        if num_experiment_to_apply is not None:
            self.num_experiment_to_apply = num_experiment_to_apply              #: Number of benchmarking runs to perform.
        else:
            self.num_experiment_to_apply = self.experiment.num_experiment_to_apply  #: Number of benchmarking runs to perform.
        self.num_experiment_to_apply_done = 0                                   #: Number of benchmarking runs completed so far.
        self.appname = self.experiment.cluster.appname                          #: Kubernetes app label used to identify bexhoma resources.
        self.code = self.experiment.code                                 #: Unique experiment run code shared across all configurations in this run.
        self.path = self.experiment.path                                         #: Filesystem path to the experiment's working directory.
        self.resources: dict = {}                                                      #: Dict of Kubernetes resource requests/limits for the SUT pod.
        self.ddl_parameters: dict = {}                                                 #: DDL schema parameters for init scripts.
        self.ddl_given: set = set()                                                   #: DDL keys whose value was given (-xddl, -nwr/-nws), not a default.
        self.volume_check: dict = {}                                                   #: Reused volume: its DDL and loading values against the requested ones (see apply_volume_parameters).
        self.eval_parameters: dict = {}                                                #: Parameters forwarded to dbmsbenchmarker for evaluation.
        self.storage: dict = {}                                                        #: Parameters for persistent storage.
        self.nodes: dict = {}                                                          #: Dict of node infos to guide component placement.
        self.loading_parameters: dict = {}                                             #: Parameters for the loading component.
        self.sut_parameters: dict = {}                                                 #: Parameters for the SUT and worker components.
        self.pod_sut = ''                                                        #: Name of the SUT's master pod.
        self.set_resources(**self.experiment.resources)
        self.set_ddl_parameters(**self.experiment.ddl_parameters)
        self.set_eval_parameters(**self.experiment.eval_parameters)
        self.connection_management: dict = {}                                          #: Dict of connection management parameters.
        self.set_connection_management(**self.experiment.connection_management)
        self.set_storage(**self.experiment.storage)
        self.set_nodes(**self.experiment.nodes)
        self.experiment_dict: dict = {"loader": [], "benchmarker": []}          #: Central experiment dict describing all loader and benchmarker jobs.
        self.set_loading_parameters(**self.experiment.loading_parameters)
        self.set_sut_parameters(**self.experiment.sut_parameters)
        self.loading_patch: Any = None                                           #: Patch dict applied to the loading job YAML manifest.
        self.patch_loading(self.experiment.loading_patch)
        self.benchmarking_patch: Any = None                                      #: Patch dict applied to the benchmarking job YAML manifest.
        self.patch_benchmarking(self.experiment.benchmarking_patch)
        self.benchmarking_parameters: dict = {}                                        #: Dict of parameters forwarded to the benchmarking tool.
        self.set_benchmarking_parameters(**self.experiment.benchmarking_parameters)
        self.benchmarking_parameters_list: list = []                                   #: List of per-run benchmarking parameter dicts.
        self.additional_labels: dict = {}                                              #: Extra Kubernetes labels added to all managed pods.
        self.set_additional_labels(**self.experiment.additional_labels)
        self.experiment.add_configuration(self)
        self.experiment_name = self.code                                         #: Identifier of experiment.
        if not dialect and docker is not None:
            dialect = (self.dockertemplate.get('template') or {}).get('dialect', '')   # one dialect per DBMS: template.dialect in cluster.config
        self.dialect = dialect                                                   #: SQL dialect string forwarded to dbmsbenchmarker; default: ``template.dialect`` of the DBMS.
        self.use_distributed_datasource = False                                  #: True iff the SUT should mount 'benchmark-data-volume' as source of non-generated data.
        # scaling
        self.num_worker = worker                                                 #: Number of worker pods to deploy alongside the SUT.
        self.num_loading = 0                                                     #: Number of parallel loading threads.
        self.num_loading_pods = 0                                                #: Number of loading pods currently active.
        self.num_tenants = self.experiment.num_tenants                          #: Number of tenants for multi-tenant experiments.
        self.tenant_per = self.experiment.tenant_per                             #: Tenancy mode: '', 'schema', 'database', or 'container'.
        self.tenant_ready_to_load = False                                        #: True once this tenant's SUT is ready to accept loading.
        self.tenant_started_to_load = False                                      #: True once loading for this tenant has been initiated.
        self.tenant_ready_to_index = False                                       #: True once this tenant's SUT is ready to accept indexing.
        self.tenant_started_to_index = False                                     #: True once indexing for this tenant has been initiated.
        # monitoring flags
        self.monitor_app_active = experiment.monitor_app_active                  #: True iff application-level monitoring is active.
        self.monitoring_active = experiment.monitoring_active                    #: True iff Prometheus-based cluster monitoring is active.
        self.prometheus_interval = experiment.prometheus_interval                #: Prometheus scrape interval in seconds.
        self.prometheus_timeout = experiment.prometheus_timeout                  #: Prometheus scrape timeout in seconds.
        self.loading_active = experiment.loading_active                          #: True iff a loading component should be deployed.
        self.loading_deactivated = experiment.loading_deactivated                #: Do not load at all and do not test for loading.
        self.monitor_loading = True                                              #: Fetch metrics for the loading phase when monitoring is active.
        self.loading_metrics_fetched: dict = {}                                  #: experiment_run -> (connection, component types) whose loading metrics later connections of that run copy.
        self.monitoring_sut = True                                               #: Fetch SUT metrics when monitoring is active.
        self._jobtemplate_loading = ""                                           #: Name of YAML template file for the loading job (backing field).
        self.storage_label = experiment.storage_label                            #: Kubernetes node label used to select the storage node for PVs.
        self.experiment_done = False                                             #: True once the SUT has performed the experiment completely.
        self.dockerimage = dockerimage                                            #: Docker image name of the SUT.
        self.sut_template = "deploymenttemplate-" + self.docker + ".yml"        #: Name of YAML manifest in k8s/ for SUT deployment.
        self.path_experiment_docker = self.docker                                #: Experiment subfolder matching the docker image name.
        self.connection_parameter: dict = {}                                           #: Collects parameters that may be interesting for result evaluation.
        self.time_loading: float = 0                                              #: Seconds taken for the initial data load.
        self.storage_reused = False                                              #: True iff the SUT found a loaded volume from an earlier experiment, so loading was skipped and its times inherited.
        self.loading_inherited = False                                           #: True iff this repetition found a loaded volume (of this or an earlier experiment), so it did not load and its loading times are copied.
        self.loading_failed: list = []                                                 #: Why this repetition's load counts as failed (SUT restart, script upload); its volume is then never labelled loaded=True.
        self.loading_failed_fatal = ''                                           #: Reason that aborts the experiment (e.g. index scripts could not be uploaded); empty while loading may go on.
        self.sut_restarts_at_loading_start = None                                #: Sum of the SUT pod's container restarts when this repetition's loading started.
        self.sut_pod_uid_at_loading_start = ''                                   #: UID of the SUT pod when this repetition's loading started ('' if unknown).
        self.storage_monitoring: dict | None = None                              #: Storage placeholders for Ceph monitoring (see resolve_storage_monitoring()), resolved once after deployment.
        self.time_generating: float = 0                                           #: Seconds taken for data generation.
        self.time_ingesting: float = 0                                            #: Seconds taken for ingesting existing data.
        self.time_schema: float = 0                                               #: Seconds taken for schema creation.
        self.time_index: float = 0                                                #: Seconds taken for index creation.
        self.times_scripts: dict = {}                                                  #: Per-script timing dict.
        self.loading_started = False                                             #: True once loading has been initiated.
        self.loading_started_at: Optional[datetime] = None                       #: Local wall-clock start used for the load-only timeout.
        self.loading_after_time = None                                           #: Optional unix timestamp after which loading should start.
        self.loading_finished = False                                            #: True once loading has completed.
        self.client: Any = 1                                                     #: Current position in the benchmarker sequence.
        self.time_loading_start = 0                                                #: Unix timestamp when loading started.
        self.time_loading_end = 0                                                  #: Unix timestamp when loading ended.
        self.loading_timespans: dict = {}                                              #: Per-container (start, end) pairs for loading pods.
        self.benchmarking_timespans: dict = {}                                         #: Per-container (start, end) pairs for benchmarking pods.
        self.sut_service_name = ""                                               #: Fixed service name for SUTs not controlled by bexhoma.
        self.sut_pod_name = ""                                                   #: Fixed pod name for SUTs not controlled by bexhoma.
        self.sut_container_name = "dbms"                                         #: Container name in the SUT pod used for monitoring and exec.
        self.sut_startup_args: list = []                                               #: Args set for the SUT container in YAML at startup.
        self.statefulset_name = ""                                               #: Name of the stateful set managing pods of a distributed DBMS.
        self.deployment_infos: dict = {}                                               #: Info about deployed deployments, stateful sets, PVCs, pods, and containers.
        self.sut_has_pool = False                                                #: True iff there is a pool component (for monitoring).
        self.is_sut_ready = False                                                #: True once the SUT pod reports ready.
        self.are_worker_ready = False                                            #: True once all worker pods report ready.
        self.are_pool_ready = False                                              #: True once all pool (e.g. PGBouncer) pods report ready.
        self.reset_sut()
        self.benchmark: Any = None                                               #: Optional dbmsbenchmarker instance.
        self.current_benchmark_connection = ""                                   #: Name of the connection currently being benchmarked.
        self.volume_per_tenant = False                                           #: True iff each tenant gets its own persistent volume.
        self.service = ""                                                        #: Name of the Kubernetes Service currently exposing the SUT.
        self.worker_startup_args: list = []                                            #: Args set for the worker container in YAML at startup.
        self.tls_secret = ''                                                     #: Name of the SUT's TLS Secret (see bexhoma.tls); empty when the DBMS uses none.
        self.ssh_secret = ''                                                     #: Name of the SUT's SSH key Secret (see bexhoma.ssh); empty when the DBMS uses none.
        self.script_target = 'sut'                                               #: Where shell init/reset scripts run: 'sut' (first SUT pod) or 'workers' (every worker pod).
        self.components_off: set = set()                                        #: StatefulSet components of the template that are not deployed (see lifecycle.switched_off_components).
        self.data_components: list | None = None                                 #: StatefulSet components that get the experiment's resources and volume size; None = all.
        self.sut_role = 'data'                                                   #: 'data' (SUT pod holds data) or 'placeholder' (entry point/client/helper; keeps template resources).
        self.pvc_selector = ''                                                   #: Label selector of extra PVCs for storage monitoring (volumes bexhoma did not create, e.g. 'app=yb-tserver').
        self.connection = ""                                                     #: Name of the dbmsbenchmarker connection currently being executed.
        self.current_benchmark_start = 0                                         #: Unix timestamp when the current benchmark run started.
        self.volumeid = ""                                                       #: Identifier of the persistent volume claimed by this configuration.
        self.max_sut_dbms = None                                                 #: Max SUT pods of this DBMS type (config.docker) allowed in the cluster at once; None means no limit.
        self.resource_sweep = True                                               #: False keeps this configuration once in a -rc/-lc/-rr/-lr/-rst sweep, e.g. for a database service outside of K8s.
        self.worker_metric_strip_container = False                               #: When True, strip container filter from Prometheus metric queries (e.g. for YugabyteDB).
        # Specialised helper objects — created last so they can reference self safely.
        self.status = ComponentStatus(self)
        self.host = HostProbe(self)
        self.lifecycle = LifecycleManager(self)
        self.loader = LoadingCoordinator(self)
        self.runner = BenchmarkRunner(self)
        self.metrics = MetricsCollector(self)
        self.manifest = ManifestBuilder(self)
        self.object_storage = ObjectStorageManager(self)

    # ------------------------------------------------------------------
    # jobtemplate_loading property
    # ------------------------------------------------------------------

    @property
    def jobtemplate_loading(self) -> str:
        """Name of the YAML template file used for the loading job.

        :return: Template file name.
        :rtype: str
        """
        return self._jobtemplate_loading

    @jobtemplate_loading.setter
    def jobtemplate_loading(self, template: str) -> None:
        """Set the loading job template and keep the experiment dict in sync.

        When a non-empty template is assigned, the ``template`` field of the
        first loader entry in ``experiment_dict`` is updated.

        :param template: YAML template file name.
        :type template: str
        """
        self._jobtemplate_loading = template
        if template and self.experiment_dict.get('loader'):
            self.experiment_dict['loader'][0]['template'] = template

    # ------------------------------------------------------------------
    # State reset
    # ------------------------------------------------------------------

    def reset_sut(self) -> None:
        """Forget that the SUT has been loaded and benchmarked."""
        self.time_loading = 0
        self.time_generating = 0
        self.time_ingesting = 0
        self.time_schema = 0
        self.time_index = 0
        self.loading_started = False
        self.loading_started_at = None
        self.loading_after_time = None
        self.loading_finished = False
        self.loading_inherited = False
        self.loading_failed = []
        self.loading_failed_fatal = ''
        self.sut_restarts_at_loading_start = None
        self.sut_pod_uid_at_loading_start = ''
        self.storage_monitoring = None
        self.client = 1
        self.is_sut_ready = False
        self.are_worker_ready = False
        self.tenant_ready_to_load = False
        self.tenant_started_to_load = False
        self.tenant_ready_to_index = False
        self.tenant_started_to_index = False

    def removes_storage_now(self) -> bool:
        """Whether starting the SUT now deletes its existing PVCs first.

        ``-rsr`` deletes them before the first repetition only,
        ``-rsrp`` before every repetition (``-nc``). Never once loading has
        finished: the volume then holds this repetition's data.

        :return: True if existing PVCs of the SUT are to be deleted.
        :rtype: bool
        """
        if self.loading_finished:
            return False
        # entry scripts with their own parser may not know -rsrp
        args = self.experiment.args_dict
        if args.get('request_storage_remove_per_repetition'):
            return True
        return bool(args.get('request_storage_remove')) and self.num_experiment_to_apply_done == 0

    # ------------------------------------------------------------------
    # Benchmark sequence
    # ------------------------------------------------------------------

    def add_benchmark_list(self, list_clients: list) -> None:
        """Add a list of benchmarker-instance counts for the current SUT.

        Example: ``[1, 2, 1]`` schedules three sequential rounds with 1, 2, and 1
        benchmarker instances.  Also reconstructs ``experiment_dict["benchmarker"]``
        so that each client round carries the correct parallelism and the per-round
        parameters accumulated in ``benchmarking_parameters_list``.

        :param list_clients: List of benchmarker-instance counts.
        :type list_clients: list
        """
        if not list_clients:
            self.experiment_dict['benchmarker'] = []
            return
        if not self.experiment_dict['benchmarker']:
            raise ValueError(f"{self.configuration}: {len(list_clients)} benchmark rounds requested, but "
                             "the configuration has no benchmarker entry to repeat (experiment_dict)")
        template_entries = self.experiment_dict['benchmarker'][0]
        new_benchmarker = []
        for i, parallelism in enumerate(list_clients):
            per_round_params = (
                self.benchmarking_parameters_list[i]
                if i < len(self.benchmarking_parameters_list)
                else {}
            )
            round_entries = [
                {
                    'name':             tmpl['name'],
                    'benchmarker':      tmpl['benchmarker'],
                    'template':         tmpl['template'],
                    'parallelism':      tmpl['parallelism'] if tmpl.get('fixed_parallelism') else int(parallelism),
                    'num_pods':         tmpl['num_pods']    if tmpl.get('fixed_parallelism') else int(parallelism),
                    'target':           tmpl.get('target', 'sut'),
                    'parameters':       {**tmpl['parameters'], **per_round_params},
                    'fixed_parallelism': tmpl.get('fixed_parallelism', False),
                    'resetscript':      tmpl.get('resetscript', []),
                }
                for tmpl in template_entries
            ]
            new_benchmarker.append(round_entries)
        self.experiment_dict['benchmarker'] = new_benchmarker

    def add_benchmarking_parameters(self, parallelism: int | None = None, **env_vars) -> None:
        """Add a new sequential client round to the experiment dict.

        Clones the first benchmarker entry's header keys and merges ``env_vars``
        on top of that entry's parameters.  When ``parallelism`` is ``None``,
        inherits the template entry's parallelism.

        Also appends ``env_vars`` to ``benchmarking_parameters_list`` for backward
        compatibility.

        :param parallelism: Pod count for this client round; inherits template if ``None``.
        :type parallelism: int
        :param env_vars: ENV vars injected into the job container for this round.
        """
        merged_env_vars = {**self.experiment.default_benchmarking_parameters, **env_vars}
        self.benchmarking_parameters_list.append(merged_env_vars)
        if not self.experiment_dict['benchmarker'] or not self.experiment_dict['benchmarker'][0]:
            return
        template_entries = self.experiment_dict['benchmarker'][0]
        pod_count = parallelism if parallelism is not None else template_entries[0]['parallelism']
        round_entries = [
            {
                'name':        tmpl['name'],
                'benchmarker': tmpl['benchmarker'],
                'template':    tmpl['template'],
                'parallelism': pod_count,
                'num_pods':    pod_count,
                'target':      tmpl.get('target', 'sut'),
                'parameters':  {**tmpl['parameters'], **merged_env_vars},
                'resetscript': tmpl.get('resetscript', []),
            }
            for tmpl in template_entries
        ]
        self.experiment_dict['benchmarker'].append(round_entries)

    def add_parallel_benchmark(
        self,
        name: str,
        template: str,
        benchmarker: str,
        parallelism: int = 1,
        target: str = 'sut',
        resetscript: list | None = None,
        **env_vars,
    ) -> None:
        """Add a parallel benchmark to the last client round.

        Creates a new entry inside the last inner list of
        ``experiment_dict["benchmarker"]``, enabling multiple benchmarks to run
        simultaneously within one client round.

        :param name: Short identifier for this benchmark entry.
        :param template: K8s job template filename.
        :param benchmarker: Name of the benchmarking tool that the job runs.
        :param parallelism: Number of pods.
        :param target: Component the job runs against (default ``'sut'``).
        :param resetscript: Scripts exec'd synchronously on the SUT before this
            entry's pod is submitted (e.g. ``['reset-<benchmark>.sql']``).
        :param env_vars: ENV vars injected into the container.
        """
        if not self.experiment_dict['benchmarker']:
            self.experiment_dict['benchmarker'].append([])
        entry = {
            'name':        name,
            'benchmarker': benchmarker,
            'template':    template,
            'parallelism': parallelism,
            'num_pods':    parallelism,
            'target':      target,
            'parameters':  env_vars,
            'resetscript': resetscript if resetscript is not None else [],
        }
        self.experiment_dict['benchmarker'][-1].append(entry)

    def set_benchmark_resetscript(self, scripts: list, name: str | None = None) -> None:
        """Attach a reset-script list to entries of the benchmarker round template.

        Sets ``resetscript`` on entries of ``experiment_dict["benchmarker"][0]``,
        which :meth:`add_benchmark_list` and :meth:`add_benchmarking_parameters`
        use as the template for every subsequent round, so calling this once
        before either of them applies the scripts to all rounds.

        :param scripts: List of script filenames exec'd synchronously on the SUT
            before this entry's pod is submitted (e.g. ``['reset-<benchmark>.sql']``).
        :param name: Name of the entry to target; ``None`` targets every entry
            in the round template.
        """
        if not self.experiment_dict['benchmarker'] or not self.experiment_dict['benchmarker'][0]:
            return
        for entry in self.experiment_dict['benchmarker'][0]:
            if name is None or entry['name'] == name:
                entry['resetscript'] = scripts

    def add_loading_parameters(
        self,
        name: str,
        template: str,
        benchmarker: str,
        parallelism: int = 1,
        num_pods: int | None = None,
        target: str = 'sut',
        **env_vars,
    ) -> None:
        """Add a parallel loader entry to the experiment dict.

        All loader entries run simultaneously during the loading phase, each as
        an independent Kubernetes Job (see :meth:`.loading.LoadingCoordinator.start_pod`).
        Experiment-wide :attr:`~bexhoma.experiments.base.default_loading_parameters`
        are merged in first, same as :meth:`set_loading_parameters` does for the
        primary (index-0) entry; ``env_vars`` win on conflict.

        :param name: Short identifier for this loader entry.
        :param template: K8s job template filename.
        :param benchmarker: Tool name — identifies the evaluator's ``log_to_df_loading()``.
        :param parallelism: Max concurrent pods (K8s ``spec.parallelism``).
        :param num_pods: Total pods that must complete (K8s ``spec.completions``).
            Defaults to ``parallelism``.
        :param target: Component the job runs against (default ``'sut'``).
        :param env_vars: ENV vars injected into the container.
        """
        parameters = {**self.experiment.default_loading_parameters, **env_vars}
        entry = {
            'name':        name,
            'benchmarker': benchmarker,
            'template':    template,
            'parallelism': parallelism,
            'num_pods':    num_pods if num_pods is not None else parallelism,
            'target':      target,
            'parameters':  parameters,
        }
        self.experiment_dict['loader'].append(entry)

    def set_experiment_dict(self, d: dict) -> None:
        """Replace the entire experiment dict.

        :param d: New experiment dict with ``"loader"`` and ``"benchmarker"`` keys.
        :type d: dict
        """
        self.experiment_dict = d

    # ------------------------------------------------------------------
    # Timing helpers
    # ------------------------------------------------------------------

    def wait(self, sec: int, silent: bool = False) -> None:
        """Wait for a number of seconds, optionally printing a message.

        :param sec: Number of seconds to wait.
        :param silent: When True, suppress output.
        """
        return self.experiment.cluster.wait(sec, silent)

    # ------------------------------------------------------------------
    # Parameter setters
    # ------------------------------------------------------------------

    def set_connection_management(self, **kwargs) -> None:
        """Set connection management data for the benchmarker component.

        :param kwargs: Dict of connection management parameters, e.g. ``timeout=60``.
        """
        self.connection_management = kwargs

    def set_resources(self, **kwargs) -> None:
        """Set Kubernetes resource requests/limits for the SUT.

        :param kwargs: Resource dict, e.g. ``requests={'cpu': 4}``.
        """
        self.resources = {**self.resources, **kwargs}

    def set_script_target(self, target: str) -> None:
        """Set where shell init and reset scripts run.

        ``'workers'`` runs ``.sh`` scripts in every stateful worker pod (where the
        data of a cluster is, e.g. ``SAVE`` per Dragonfly or Redis cluster node);
        SQL scripts keep running once through ``loadData``.

        :param target: ``'sut'`` (default) or ``'workers'``.
        :raises ValueError: For any other value.
        """
        if target not in ('sut', 'workers'):
            raise ValueError(f"script target must be 'sut' or 'workers', got {target!r}")
        self.script_target = target

    def set_data_components(self, components: Optional[list]) -> None:
        """Set the StatefulSet components that hold data.

        Only these get the experiment's ``-rc/-rr/-lc/-lr`` and ``-rss``; the
        others (e.g. TiDB's PD) keep the resources and volume size of the
        template. ``None`` means all StatefulSets (the default).

        :param components: ``component`` labels, e.g. ``['tikv']``, or ``None``.
        """
        self.data_components = None if components is None else list(components)

    def receives_experiment_resources(self, component: str) -> bool:
        """Return True iff a StatefulSet component gets the experiment's resources and volume size.

        :param component: ``component`` label of the StatefulSet.
        :rtype: bool
        """
        data_components = getattr(self, 'data_components', None)
        return data_components is None or component in data_components

    def set_sut_role(self, role: str) -> None:
        """Set whether the SUT Deployment holds data.

        A ``'placeholder'`` SUT (entry point, client or helper pod of a cluster)
        keeps the resources of its template; node pinning (``-rnn``) still applies.

        :param role: ``'data'`` (default) or ``'placeholder'``.
        :raises ValueError: For any other value.
        """
        if role not in ('data', 'placeholder'):
            raise ValueError(f"SUT role must be 'data' or 'placeholder', got {role!r}")
        self.sut_role = role

    def set_pvc_selector(self, label_selector: str) -> None:
        """Add the PVCs of a label selector to the volumes of the storage metrics.

        For volumes bexhoma does not create itself, e.g. the tserver PVCs of the
        YugabyteDB Helm chart (``app=yb-tserver``), so ``{rbd_images}`` covers them.

        :param label_selector: Kubernetes label selector; empty switches it off.
        """
        self.pvc_selector = label_selector or ''

    def set_storage(self, **kwargs) -> None:
        """Set storage parameters for the SUT's persistent volume.

        :param kwargs: Storage dict, e.g. ``storageSize='100Gi'``.
        """
        self.storage = {**self.storage, **kwargs}

    def set_additional_labels(self, **kwargs) -> None:
        """Set extra Kubernetes labels added to all managed pods.

        :param kwargs: Label dict, e.g. ``SF=100``.
        """
        self.additional_labels = {**self.additional_labels, **kwargs}

    def set_ddl_parameters(self, **kwargs) -> None:
        """Set DDL parameters that are substituted in init scripts.

        Merges into the parameters set so far (e.g. the experiment's).

        :param kwargs: Parameter dict, e.g. ``index='btree'``.
        """
        self.ddl_parameters = {**self.ddl_parameters, **kwargs}

    def set_eval_parameters(self, **kwargs) -> None:
        """Set evaluation parameters forwarded to the benchmarker component.

        :param kwargs: Parameter dict, e.g. ``type='noindex'``.
        """
        self.eval_parameters = {**self.eval_parameters, **kwargs}

    def set_sut_parameters(self, **kwargs) -> None:
        """Set ENV vars for the SUT and worker components.

        :param kwargs: Parameter dict, e.g. ``PARALLEL='64'``.
        """
        self.sut_parameters = kwargs

    def set_loading_parameters(self, **kwargs) -> None:
        """Set ENV vars for the loading component.

        Merges experiment-wide defaults first; per-configuration ``kwargs`` win on conflict.
        Also updates the first loader entry in ``experiment_dict`` when present.

        :param kwargs: Parameter dict, e.g. ``PARALLEL='64'``.
        """
        self.loading_parameters = {**self.experiment.default_loading_parameters, **kwargs}
        if self.experiment_dict['loader']:
            self.experiment_dict['loader'][0]['parameters'].update(self.loading_parameters)

    def set_loading(self, parallel: int, num_pods: int | None = None) -> None:
        """Set job parameters for loading: parallel pods and total pod count.

        :param parallel: Number of parallel pods.
        :param num_pods: Total number of pods; defaults to ``parallel``.
        """
        self.num_loading = int(parallel)
        self.num_loading_pods = int(num_pods) if num_pods is not None else int(parallel)
        if self.num_loading_pods < self.num_loading:
            self.num_loading_pods = self.num_loading
        if self.experiment_dict['loader']:
            self.experiment_dict['loader'][0]['parallelism'] = self.num_loading
            self.experiment_dict['loader'][0]['num_pods'] = self.num_loading_pods

    def patch_loading(self, patch) -> None:
        """Apply a YAML patch string to the loading job manifest.

        :param patch: YAML-formatted patch string.
        """
        self.loading_patch = patch

    def patch_benchmarking(self, patch) -> None:
        """Apply a YAML patch string to the benchmarking job manifest.

        :param patch: YAML-formatted patch string.
        """
        self.benchmarking_patch = patch

    def set_benchmarking_parameters(self, **kwargs) -> None:
        """Set ENV vars for the benchmarking component.

        Merges experiment-wide defaults first; per-configuration ``kwargs`` win on conflict.
        Also broadcasts onto every entry in the first benchmarker round in
        ``experiment_dict`` — an entry's own pre-existing ``parameters`` (e.g. a
        co-running different-tool benchmark's own ``SF`` override) win over this
        broadcast on conflict, mirroring the precedence ``create_manifest_benchmarking()``
        applies at job-submission time.

        :param kwargs: Parameter dict.
        """
        self.benchmarking_parameters = {**self.experiment.default_benchmarking_parameters, **kwargs}
        if self.experiment_dict['benchmarker'] and self.experiment_dict['benchmarker'][0]:
            for entry in self.experiment_dict['benchmarker'][0]:
                entry['parameters'] = {**self.benchmarking_parameters, **entry['parameters']}

    def set_nodes(self, **kwargs) -> None:
        """Set node selector parameters for experiment components.

        :param kwargs: Node info dict, e.g. ``sut='sut', loading='auxiliary'``.
        """
        self.nodes = kwargs

    def set_experiment(
        self,
        instance=None,
        volume=None,
        docker=None,
        script=None,
        indexing=None,
    ) -> None:
        """Read experiment details from the cluster config.

        :param instance: Unused.
        :param volume: Override the persistent volume.
        :param docker: Unused.
        :param script: Override the init script key.
        :param indexing: Override the indexing script key.
        """
        if volume is not None:
            self.volume = volume
            self.volumeid = self.experiment.cluster.volumes[self.experiment.volume]['id']
        if script is not None:
            self.script = script
            self.initscript = self.experiment.cluster.volumes[
                self.experiment.volume]['initscripts'][self.script]
        if indexing is not None:
            self.indexing = indexing
            self.indexscript = self.experiment.cluster.volumes[
                self.experiment.volume]['initscripts'][self.indexing]

    def apply_load_durability(self) -> list:
        """Replace the ``-xld`` placeholders of the init and post-load scripts (once).

        ``durability.sql`` and ``restoredurability.sql`` in :attr:`initscript` /
        :attr:`indexscript` (from the cluster config) become the scripts of the
        level that the DBMS folder (``experiments/<benchmark>/<path_experiment_docker>``)
        has, as for index or constraint scripts.

        :return: The included durability scripts.
        :rtype: list
        """
        if self.load_durability_scripts is not None:
            return self.load_durability_scripts
        folder = os.path.join(self.experiment.experiments_configfolder, self.path_experiment_docker)
        before = set(self.initscript) | set(self.indexscript)
        self.initscript = expand_durability_placeholders(self.initscript, self.load_durability, folder)
        self.indexscript = expand_durability_placeholders(self.indexscript, self.load_durability, folder)
        self.load_durability_scripts = [s for s in self.initscript + self.indexscript if s not in before]
        console.info(f"{self.configuration:30s}: load durability {self.load_durability}, scripts {self.load_durability_scripts}")
        self.connection_parameter['load_durability'] = self.load_durability
        return self.load_durability_scripts

    # ------------------------------------------------------------------
    # Pod config distribution
    # ------------------------------------------------------------------

    def _push_pod_configs(
        self,
        queue_key: str,
        num_pods: int,
        parameters: dict,
        pod_parameters: list,
    ) -> None:
        """Push per-pod merged configurations to Redis.

        For each pod index 1..num_pods, merges ``parameters`` with the
        corresponding entry from ``pod_parameters`` (if present) and stores
        the result as a JSON string at ``{queue_key}-config-{i}``.

        :param queue_key: Base Redis queue key.
        :param num_pods: Number of pods in this job.
        :param parameters: Default parameter dict shared by all pods.
        :param pod_parameters: Per-pod override dicts.
        """
        self.experiment.cluster.queue.set_messagequeue_values(self._pod_configs(queue_key, num_pods, parameters, pod_parameters))

    @staticmethod
    def _pod_configs(queue_key: str, num_pods: int, parameters: dict, pod_parameters: list) -> dict:
        """Per-pod merged configurations, as :meth:`_push_pod_configs` stores them.

        :param queue_key: Base Redis queue key.
        :param num_pods: Number of pods in this job.
        :param parameters: Default parameter dict shared by all pods.
        :param pod_parameters: Per-pod override dicts.
        :return: ``{queue_key}-config-{i}`` to the merged dict, for i in 1..num_pods.
        """
        configs = {}
        for i in range(1, num_pods + 1):
            merged = dict(parameters)
            if pod_parameters and i - 1 < len(pod_parameters):
                merged.update(pod_parameters[i - 1])
            configs[f"{queue_key}-config-{i}"] = merged
        return configs

    # ------------------------------------------------------------------
    # Component naming
    # ------------------------------------------------------------------

    def generate_component_name(
        self,
        app: str = '',
        component: str = '',
        experiment: str = '',
        configuration: str = '',
        experiment_run: str = '',
        client: str = '',
        benchmark_run: str = '',
    ) -> str:
        """Generate a Kubernetes-compatible name for a component.

        Format: ``{app}-{component}-{configuration}-{experiment}[-{experiment_run}][-{client}[-{benchmark_run}]]``

        :param app: App the component belongs to.
        :param component: Component type, e.g. ``'sut'`` or ``'benchmarker'``.
        :param experiment: Unique experiment identifier.
        :param configuration: DBMS configuration name.
        :param experiment_run: Repetition index (omitted when empty).
        :param client: Sequential client-round index (omitted when empty).
        :param benchmark_run: Parallel benchmark index within a client round (omitted when empty).
        :return: Lower-case component name string.
        :rtype: str
        """
        if len(app) == 0:
            app = self.appname
        if len(configuration) == 0:
            configuration = self.configuration
        if len(experiment) == 0:
            experiment = self.code
        if len(experiment_run) != 0:
            experiment_run = '-' + experiment_run
        if len(client) > 0:
            if len(benchmark_run) > 0:
                name = (
                    f"{app}-{component}-{configuration}-{experiment}"
                    f"{experiment_run}-{client}-{benchmark_run}"
                ).lower()
            else:
                name = (
                    f"{app}-{component}-{configuration}-{experiment}"
                    f"{experiment_run}-{client}"
                ).lower()
        else:
            name = f"{app}-{component}-{configuration}-{experiment}{experiment_run}".lower()
        return name

    def get_experiment_name(self) -> str:
        """Return the experiment run code identifying this experiment across all configurations.

        :return: Experiment code string.
        :rtype: str
        """
        return self.code

    def get_service_sut(self, configuration: str) -> str:
        """Return the name of the Kubernetes service for the SUT.

        :param configuration: Name of the DBMS configuration.
        :return: Service name.
        :rtype: str
        """
        if len(self.sut_service_name) > 0:
            return self.sut_service_name
        return self.generate_component_name(
            app=self.appname,
            component='sut',
            experiment=self.get_experiment_name(),
            configuration=configuration,
        )

    # ------------------------------------------------------------------
    # Worker naming and pod discovery
    # ------------------------------------------------------------------

    def get_worker_name(self, component: str = 'worker') -> str:
        """Return the name of a StatefulSet of the SUT (and of its headless Service).

        ``bx-<w|component>-<storage name>-<storage_label>``, e.g.
        ``bx-w-ci-cephcsi-<benchmark>-100`` or ``bx-tikv-ti-nvme-<benchmark>-10``: short,
        because Kubernetes limits StatefulSet names to 52 characters (the pod
        label ``controller-revision-hash`` adds ``-<10 hex>`` and may have
        63), and Redis limits hostname length. Named by the storage label, not
        the experiment code, so the worker volumes (``bxw-<name>-<i>``, from
        the ``volumeClaimTemplate`` ``bxw``) are found again by later
        experiments. Without persistent storage there are no worker volumes to
        find, and two configurations of one DBMS (a sweep) or two experiments
        running at the same time would share the name, so it is
        ``bx-<w|component>-<configuration>-<code>``, e.g. ``bx-w-chc-2-1793362663``.
        A longer name is shortened by :func:`bexhoma.cli_args.limit_name`.

        :param component: Component label of the StatefulSet, e.g. ``'worker'`` or ``'pd'``.
        :return: StatefulSet name.
        :rtype: str
        """
        if self.use_storage():
            experiment, configuration = self.storage_label, self.get_storage_configuration()
        else:
            dockers = getattr(getattr(getattr(self, 'experiment', None), 'cluster', None), 'dockers', None)
            experiment, configuration = str(self.code), abbreviate_storage_name(self.configuration, dockers)
        return limit_name(self.generate_component_name(
            app='bx',
            component='w' if component == 'worker' else component,
            experiment=experiment,
            configuration=configuration,
        ))

    def get_num_worker(self, component: str = 'worker') -> int:
        """Return the resolved replica count for a StatefulSet-kind component.

        Falls back to :attr:`num_worker` when no ``replicas_<component>`` override
        was set via :meth:`set_resources`. This is what lets a SUT with a single
        StatefulSet component (e.g. CockroachDB's or Redis's ``worker``) keep
        using ``-nw`` unchanged, while a SUT with several independently-sized
        StatefulSet components (e.g. TiDB's ``pd`` and ``tikv``) can size each
        one separately by setting ``replicas_<component>`` via :meth:`set_resources`.

        :param component: Component label of the StatefulSet, e.g. ``'worker'`` or ``'pd'``.
        :return: Number of replicas to run for this component.
        :rtype: int
        """
        return self.resources.get(f'replicas_{component}', self.num_worker)

    def get_worker_pods(self, component: str = 'worker', only_stateful: bool = False) -> list:
        """Return a list of all worker pod names for the current SUT.

        When :attr:`statefulset_name` is set (StatefulSets bexhoma did not
        create, e.g. YugabyteDB's ``yb-tserver`` and ``yb-master``), returns
        the pods of the component's own StatefulSet (``deployment_infos``),
        falling back to :attr:`statefulset_name` for an unknown component.
        Otherwise finds pods via the standard bexhoma label selector.

        :param component: Component label used in the label selector.
        :param only_stateful: When True, return only stateful set pods (pods
            whose names end with a numeric index).
        :return: List of pod name strings.
        :rtype: list[str]
        """
        if self.statefulset_name:
            name = (self.deployment_infos.get('statefulset', {}).get(component, {}).get('name')
                    or self.statefulset_name)
            return self.experiment.cluster.api.get_stateful_set_pods(name)
        pods_worker = self.experiment.cluster.api.get_pods(
            app=self.appname,
            component=component,
            experiment=self.code,
            configuration=self.configuration,
        )
        pods_worker_stateful = [pod for pod in pods_worker if re.search(r"-\d+$", pod)]
        if self.num_worker > 0:
            console.info(f"{self.configuration:30s}: worker pods found: {pods_worker}")
            console.info(f"{self.configuration:30s}: worker pods found (only stateful set pods): {pods_worker_stateful}")
        if only_stateful:
            return pods_worker_stateful
        return pods_worker

    def get_worker_endpoints(self) -> list:
        """Return endpoints of the headless service monitoring distributed DBMS workers.

        When :attr:`statefulset_name` is set (external stateful set, e.g. YugabyteDB),
        returns bare pod names.  Otherwise returns ``{pod}.{service}`` entries.

        :return: List of endpoint strings.
        :rtype: list[str]
        """
        endpoints = []
        pods_worker = self.get_worker_pods()
        if self.statefulset_name:
            for pod in pods_worker:
                endpoints.append(pod)
                console.info(f"{self.configuration:30s}: worker endpoint: {pod}")
        else:
            name_worker = self.get_worker_name()
            for pod in pods_worker:
                endpoint = f'{pod}.{name_worker}'
                endpoints.append(endpoint)
                console.info(f"{self.configuration:30s}: worker endpoint: {endpoint}")
        self.logger.debug(f"get_worker_endpoints({endpoints})")
        return endpoints

    # ------------------------------------------------------------------
    # Metric query substitution
    # ------------------------------------------------------------------

    @staticmethod
    def pods_pattern(configuration: str, experiment: str) -> str:
        """Pod regex for ``{pods}`` of workers: every pod whose name contains ``<configuration>-<experiment>``.

        The pattern the cAdvisor templates had literally before ``{pods}``; the SUT
        query set uses :meth:`deployment_pods_pattern`.

        :param configuration: Configuration name, or a regex group of worker names.
        :param experiment: Experiment code; empty for workers.
        :return: The regex.
        :rtype: str
        """
        return f"(.*){configuration}-{experiment}(.*)"

    @staticmethod
    def sut_pods_pattern(app: str, configuration: str, experiment: str) -> str:
        """Pod regex for ``{pods}``: the pods of this configuration's components.

        ``<app>-<component>-<configuration>-<experiment>-…``: the SUT, its pool and its
        jobs; the SUT query set falls back to it when no Deployments are known
        (:meth:`deployment_pods_pattern`). Component names contain no ``-`` and Prometheus anchors the regex, so
        a configuration whose name ends with this one (``xpg-1`` for ``pg-1``) does
        not match.

        :param app: App name, e.g. ``bexhoma``.
        :param configuration: Configuration name, lower case.
        :param experiment: Experiment code.
        :return: The regex.
        :rtype: str
        """
        return f"{app.lower()}-[a-z0-9]+-{configuration}-{experiment}-.*"

    def deployment_pods_pattern(self) -> str:
        """Pod regex for ``{pods}`` of the SUT query set: the pods of this configuration's Deployments.

        ``(<deployment>|…)-.*`` with the names of :attr:`deployment_infos` (the SUT
        and, e.g., its pool), so the configuration's loading and benchmarker jobs are
        not counted as the SUT: their pods carry no ``dbms`` container, but the
        network and "CPU Others" queries have no such filter. Without known
        Deployments (a DBMS not deployed by bexhoma), :meth:`sut_pods_pattern` of
        this configuration and experiment.

        :return: The regex.
        :rtype: str
        """
        names = sorted(
            deployment['name'] for deployment in (self.deployment_infos or {}).get('deployment', {}).values()
            if deployment.get('name'))
        if not names:
            return self.sut_pods_pattern(self.appname, self.configuration.lower(), self.get_experiment_name())
        return f"({'|'.join(names)})-.*"

    #: Longest name of a loading or benchmarker job. Kubernetes names a job's pods
    #: ``<jobname>-<5 characters>`` and cuts ``<jobname>-`` to 58 characters first;
    #: a longer job name would make jobs share their pod names, so it is refused
    #: (:meth:`check_job_name_lengths`).
    MAX_JOB_NAME = 57

    def longest_job_names(self, loading: bool = True, benchmarking: bool = True) -> list:
        """The longest loading and benchmarker job names this configuration creates.

        The numbers at the end of a job name grow with the repetition, the client
        round, the benchmark of a round and the loading (data) job, so the jobs
        with the last numbers have the longest names.

        :param loading: Include the loading job.
        :param benchmarking: Include the benchmarker job (if there are rounds).
        :return: Job names.
        :rtype: list
        """
        experiment_run = str(max(1, int(self.num_experiment_to_apply)))
        names = []
        if loading:
            names.append(self.generate_component_name(
                component='loading', experiment_run=experiment_run, client='1',
                benchmark_run=str(max(1, len(self.experiment_dict['loader'] or [])))))
        rounds = self.experiment_dict['benchmarker'] or []
        if benchmarking and rounds:
            names.append(self.generate_component_name(
                component='benchmarker', experiment_run=experiment_run, client=str(len(rounds)),
                benchmark_run=str(max(1, max(len(entries) for entries in rounds)))))
        return names

    def check_job_name_lengths(self, loading: bool = True, benchmarking: bool = True) -> None:
        """Refuse a configuration whose job names exceed :attr:`MAX_JOB_NAME` characters.

        :param loading: Check the loading jobs.
        :param benchmarking: Check the benchmarker jobs.
        :raises ValueError: For a job name that is too long, with the name and how
            many characters the configuration name must lose.
        """
        for name in self.longest_job_names(loading=loading, benchmarking=benchmarking):
            if len(name) > self.MAX_JOB_NAME:
                raise ValueError(
                    f"{self.configuration}: job name {name} has {len(name)} characters, at most "
                    f"{self.MAX_JOB_NAME} are allowed (Kubernetes cuts the pod names of longer jobs, "
                    f"so jobs would share their pods). Shorten the configuration name by at least "
                    f"{len(name) - self.MAX_JOB_NAME} characters")

    def job_pods_pattern(self, jobname: str, all_jobs_with_prefix: bool = False) -> str:
        """Pod regex for ``{pods}`` selecting the pods of one job.

        Kubernetes names a job's pods ``<jobname>-<5 characters>``; job names
        are at most :attr:`MAX_JOB_NAME` characters, so the name is not cut.
        Prometheus anchors the regex, so ``…-1-1`` does not match the pods of
        ``…-1-10``.

        :param jobname: Job name, as :meth:`generate_component_name` gives it.
        :param all_jobs_with_prefix: Match every job whose name starts with
            ``<jobname>-`` instead (the loading jobs of a repetition).
        :return: The regex.
        :rtype: str
        """
        if all_jobs_with_prefix:
            return jobname + "-.+"
        return jobname + "-[a-z0-9]{5}"

    def monitoring_namespace(self) -> str:
        """Namespace for ``{namespace}`` in metric templates.

        :return: The cluster context's namespace; empty without a cluster context (tests).
        :rtype: str
        """
        contextdata = getattr(self.experiment.cluster, 'contextdata', None) or {}
        return contextdata.get('namespace', '')

    def set_metric_of_config_default(
        self,
        metric: str,
        host: str,
        gpuid: str,
        schema: str,
        database: str,
        experiment: str | None = None,
        pods: str | None = None,
    ) -> str:
        """Substitute placeholders in a PromQL query for bexhoma-managed components.

        :param metric: Parametrised PromQL query string.
        :param host: Hostname of the node to monitor.
        :param gpuid: GPU identifier (or empty string).
        :param schema: Database schema name.
        :param database: Database name.
        :param experiment: Experiment code; defaults to :attr:`code`.
        :param pods: Pod regex for ``{pods}``; defaults to :meth:`deployment_pods_pattern`
            of this configuration (a job's own pods: :meth:`job_pods_pattern`).
        :return: Filled PromQL query string.
        :rtype: str
        """
        if experiment is None:
            experiment = self.code
        configuration = self.configuration.lower()
        experiment_name = self.get_experiment_name()
        if pods is None:
            pods = self.deployment_pods_pattern()
        return metric.format(
            host=host,
            gpuid=gpuid,
            configuration=configuration,
            experiment=experiment_name,
            schema=schema,
            database=database,
            pods=pods,
            namespace=self.monitoring_namespace(),
            **self.storage_placeholder_values(),
        )

    def set_metric_of_config(
        self,
        metric: str,
        host: str,
        gpuid: str,
        schema: str,
        database: str,
        component: str = '',
    ) -> str:
        """Substitute placeholders in a PromQL query, routing by deployment type.

        When :attr:`worker_metric_strip_container` is True (e.g. YugabyteDB),
        strips the ``container="dbms"`` filter from the query and uses the
        component name directly as the configuration label — matching the
        external stateful set naming convention.

        :param metric: Parametrised PromQL query string.
        :param host: Hostname of the node to monitor.
        :param gpuid: GPU identifier (or empty string).
        :param schema: Database schema name.
        :param database: Database name.
        :param component: Stateful set component name; optional.
        :return: Filled PromQL query string.
        :rtype: str
        """
        if self.worker_metric_strip_container:
            metric = metric.replace(', container="dbms"', '')
            metric = metric.replace(', container_label_io_kubernetes_container_name="dbms"', '')
            return metric.format(
                host=host, gpuid=gpuid, configuration=component, experiment='',
                pods=self.pods_pattern(component, ''), namespace=self.monitoring_namespace(),
                **self.storage_placeholder_values())
        if self.num_worker > 0:
            if len(component) == 0:
                components = list(self.deployment_infos['statefulset'].keys())
                names_of_workers = [
                    self.get_worker_name(component=c).lower() for c in components
                ]
                configuration = '(' + '|'.join(names_of_workers) + ')'
                return metric.format(
                    host=host, gpuid=gpuid, configuration=configuration,
                    experiment="", schema=schema, database=database,
                    pods=self.pods_pattern(configuration, ''), namespace=self.monitoring_namespace(),
                    **self.storage_placeholder_values())
            name_worker = self.get_worker_name(component=component)
            return metric.format(
                host=host, gpuid=gpuid, configuration=name_worker,
                experiment="", schema=schema, database=database,
                pods=self.pods_pattern(name_worker, ''), namespace=self.monitoring_namespace(),
                **self.storage_placeholder_values())
        experiment_name = self.get_experiment_name()
        self.logger.debug(
            f"set_metric_of_config_default({metric}, {host}, {gpuid}, "
            f"experiment={experiment_name}, schema={schema}, database={database})")
        return self.set_metric_of_config_default(
            metric, host, gpuid, experiment=experiment_name,
            schema=schema, database=database)

    # ------------------------------------------------------------------
    # Pod execution and file transfer
    # ------------------------------------------------------------------

    def execute_command_in_pod_sut(
        self,
        command: str,
        pod: str = '',
        container: str = '',
        params: str = '',
        retry_interrupted: bool = True,
        api: bool = False,
        report_exit: bool = False,
        timeout: float = CLUSTER_KUBECTL_TIMEOUT_SECONDS,
    ):
        """Run a shell command inside the SUT container.

        Defaults to the current SUT pod and the container named ``"dbms"``.

        :param command: Shell command to run.
        :param pod: Pod name; defaults to :attr:`pod_sut`.
        :param container: Container name; defaults to :attr:`sut_container_name`.
        :param params: Optional additional parameters (currently unused).
        :param retry_interrupted: Whether to rerun the command after the
            cluster connection broke mid-command; ``False`` for commands that
            are not safe to repeat.
        :param api: Run it through the Python client
            (``cluster.exec.execute_command_in_pod_api()``, falls back to kubectl);
            only for read-only commands that are safe to repeat.
        :param report_exit: Append kubectl's non-zero exit code to stderr
            (see :func:`bexhoma.cluster.process.exit_code_line`).
        :param timeout: Seconds the command may run.
        :return: stdout of the shell command.
        """
        if len(pod) == 0:
            pod = self.pod_sut
        if len(container) == 0:
            container = self.sut_container_name
        if self.pod_sut == '':
            self.check_sut()
        if api and hasattr(self.experiment.cluster.exec, 'execute_command_in_pod_api'):
            return self.experiment.cluster.exec.execute_command_in_pod_api(
                command=command, pod=pod, container=container, timeout=timeout)
        return self.experiment.cluster.exec.execute_command_in_pod(
            command=command, pod=pod, container=container, params=params,
            retry_interrupted=retry_interrupted, report_exit=report_exit, timeout=timeout)

    def upload_experiment_file(self, filename: str):
        """Upload a file to the experiment's result storage.

        :param filename: Path of the file to upload.
        :return: Result of the upload operation.
        """
        return self.experiment.results.upload_experiment_file(filename)

    def download_experiment_file(self, filename: str):
        """Download a file from the experiment's result storage.

        :param filename: Path of the file to download.
        :return: Result of the download operation.
        """
        return self.experiment.results.download_experiment_file(filename)

    # ------------------------------------------------------------------
    # SUT lifecycle helpers
    # ------------------------------------------------------------------

    def attach_worker(self) -> None:
        """Attach worker nodes to the SUT master via the ``attachWorker`` command."""
        self.logger.debug('Try to attach worker to master')
        if (self.num_worker > 0
                and 'attachWorker' in self.dockertemplate
                and len(self.dockertemplate['attachWorker']) > 0):
            console.info(f"{self.configuration:30s}: try to attach workers to master")
            pods = self.experiment.cluster.api.get_pods(
                component='sut', configuration=self.configuration, experiment=self.code)
            name_worker = self.get_worker_name()
            if len(pods) > 0:
                console.info(f"{self.configuration:30s}: master found")
                pod_sut = pods[0]
                num_worker = 0
                console.info(f"{self.configuration:30s}: looking for worker pods")
                while num_worker < self.num_worker:
                    self.wait(5)
                    num_worker = 0
                    pods_worker = self.get_worker_pods()
                    for pod in pods_worker:
                        status = self.experiment.cluster.api.get_pod_status(pod)
                        if status == "Running":
                            num_worker += 1
                            console.info(f"{self.configuration:30s}: found running worker {num_worker}")
                    console.info(f"{self.configuration:30s}: found {num_worker} running workers of {self.num_worker}")
                console.info(f"{self.configuration:30s}: list of workers")
                pods_worker = self.get_worker_pods()
                resultfolder = (
                    self.experiment.cluster.config['benchmarker']['resultfolder']
                    .replace("\\", "/")
                    .replace("C:", "")
                )
                for pod in pods_worker:
                    console.info(f"{self.configuration:30s}: worker {pod}.{name_worker} attached")
                    self.logger.debug(
                        f'Worker attached: {pod}.{name_worker}')
                    _, stdout, _ = self.execute_command_in_pod_sut(
                        self.dockertemplate['attachWorker'].format(
                            worker=pod, service_sut=name_worker),
                        pod_sut)
                    filename_log = (
                        f"{resultfolder}/{self.code}/{pod}.attach."
                        f"{self.num_experiment_to_apply_done + 1}.log"
                    )
                    with open(filename_log, "w", encoding='utf-8') as logfile:
                        logfile.write(stdout)

    def check_sut(self) -> bool:
        """Check if the SUT pod is running and store its name in :attr:`pod_sut`.

        :return: True if at least one SUT pod was found.
        :rtype: bool
        """
        pods = self.experiment.cluster.api.get_pods(
            app=self.appname,
            component='sut',
            configuration=self.configuration,
            experiment=self.code,
        )
        if len(pods) > 0:
            self.pod_sut = pods[0]
            return True
        return False

    # ------------------------------------------------------------------
    # Storage helpers
    # ------------------------------------------------------------------

    def get_list_of_pvc(self) -> list:
        """Return a flat list of all PVC names currently claimed by this configuration.

        :return: List of PVC name strings.
        :rtype: list[str]
        """
        list_of_pvc = []
        if 'deployment' in self.deployment_infos:
            for _, deployment in self.deployment_infos['deployment'].items():
                if 'pvc' in deployment:
                    list_of_pvc.extend(deployment['pvc'])
        if 'statefulset' in self.deployment_infos:
            for _, statefulset in self.deployment_infos['statefulset'].items():
                if 'pvc' in statefulset:
                    list_of_pvc.extend(statefulset['pvc'])
        return list_of_pvc

    def resolve_storage_monitoring(self) -> dict:
        """Resolve the storage placeholders of monitoring queries, once.

        Fills ``{storage_class}``, ``{pool}`` and ``{rbd_images}`` from this
        configuration's volumes (see :mod:`bexhoma.ceph_storage`). Ephemeral
        and ``ramdisk`` storage make no API call. Never raises: whatever
        cannot be resolved stays empty and ``reason`` says why, so the metrics
        that need it are switched off. Call it only after the SUT is
        deployed, when its PVCs exist.

        :return: The ``storage_monitoring`` record, also kept on the configuration.
        :rtype: dict
        """
        resolved = getattr(self, 'storage_monitoring', None)
        if resolved is not None:
            return resolved
        storage_class = self.storage.get('storageClassName') if self.storage else None
        if storage_class is None:
            record = ceph_storage.storage_monitoring_record(reason='ephemeral storage: no Ceph volume')
        elif storage_class == 'ramdisk':
            record = ceph_storage.storage_monitoring_record(reason='ramdisk: no Ceph volume')
        else:
            record = self._resolve_ceph_storage(storage_class)
        self.storage_monitoring = record
        return record

    def _resolve_ceph_storage(self, configured_class: str) -> dict:
        """Look up class, pool, RBD images and Prometheus support of this configuration's PVCs.

        :param configured_class: ``storageClassName`` as configured (``''`` is
            the cluster's default class).
        :return: The ``storage_monitoring`` record.
        :rtype: dict
        """
        cluster = self.experiment.cluster
        pvcs = self.get_list_of_pvc()
        pvc_selector = getattr(self, 'pvc_selector', '')
        if pvc_selector:
            # volumes bexhoma did not create (e.g. a Helm chart's tservers)
            pvcs = pvcs + [pvc for pvc in cluster.api.get_pvc_by_selector(pvc_selector) if pvc not in pvcs]
        storage_class = configured_class
        if pvcs:
            storage_class = cluster.api.get_pvc_storage_class(pvcs[0]) or configured_class
        if not storage_class:
            return ceph_storage.storage_monitoring_record(reason='no PVC found to resolve the default storage class')
        info = cluster.api.get_storage_class_info(storage_class)
        provisioner, pool, kind = info.get('provisioner', ''), info.get('pool', ''), info.get('kind', '')
        if not info:
            return ceph_storage.storage_monitoring_record(
                storage_class, reason=f'StorageClass {storage_class} could not be read')
        if not pool:
            return ceph_storage.storage_monitoring_record(
                storage_class, provisioner, reason=f'{provisioner or "unknown provisioner"} is not a Ceph CSI provisioner')
        images = ''
        if kind == 'rbd':
            images = ceph_storage.rbd_images_pattern(
                [image for image in (cluster.api.get_pvc_rbd_image(pvc) for pvc in pvcs) if image])
        support = cluster.api.get_ceph_metrics_support(pool)
        if support is None:
            return ceph_storage.storage_monitoring_record(
                storage_class, provisioner, pool, kind, images,
                pool_metrics=None, volume_metrics=None,
                reason='Prometheus could not be asked for Ceph metrics')
        pool_metrics = support['pool_metrics']
        volume_metrics = pool_metrics and support['volume_metrics'] and bool(images)
        reasons = []
        if not pool_metrics:
            reasons.append(f'Prometheus has no Ceph metrics for pool {pool}')
        elif kind != 'rbd':
            reasons.append(f'{kind}: no per-volume statistics')
        elif not support['volume_metrics']:
            reasons.append(f'Prometheus has no per-image statistics for pool {pool}')
        elif not images:
            reasons.append('no RBD image found for the PVCs ' + ', '.join(pvcs) if pvcs else 'no PVC found')
        return ceph_storage.storage_monitoring_record(
            storage_class, provisioner, pool, kind, images,
            pool_metrics=pool_metrics, volume_metrics=volume_metrics, reason='; '.join(reasons))

    def storage_placeholder_values(self) -> dict:
        """Return the storage placeholder values for monitoring queries.

        Empty strings until :meth:`resolve_storage_monitoring` has run, so a
        query using them is switched off rather than formatted with a guess.

        :return: ``{'storage_class': ..., 'pool': ..., 'rbd_images': ...}``.
        :rtype: dict
        """
        record = getattr(self, 'storage_monitoring', None)
        placeholders = (record or {}).get('placeholders', {})
        return {name: placeholders.get(name, '') for name in ceph_storage.STORAGE_PLACEHOLDERS}

    def unserved_metric_needs(self) -> dict:
        """What this configuration cannot serve of the ``needs`` metric definitions declare for object storage.

        A metric of ``cluster.config`` with ``'needs': 'object_storage'`` (e.g. the DBMS's own S3
        counters) is only of use for a SUT with a bucket, one with ``'needs': 'ceph_rgw'`` only when
        that bucket lies on a Ceph whose gateways are in Prometheus. Without a bucket nothing is asked.

        :return: Each need that is not served -> the reason.
        :rtype: dict[str, str]
        """
        if not self.uses_object_storage():
            reason = 'the SUT uses no object storage'
            return {object_storage.NEEDS_OBJECT_STORAGE: reason, object_storage.NEEDS_CEPH_GATEWAY: reason}
        store = cast(object_storage.ObjectStore, self.get_object_store())
        if store.source != 'claim':
            return {object_storage.NEEDS_CEPH_GATEWAY: f'store {store.name}: not a bucket claim on Ceph'}
        api = self.experiment.cluster.api
        provisioner = api.get_storage_class_info(store.storage_class).get('provisioner', '')
        if not provisioner.endswith(object_storage.CEPH_BUCKET_PROVISIONER):
            return {object_storage.NEEDS_CEPH_GATEWAY:
                    f'{provisioner or "unknown provisioner"} is not the bucket provisioner of Ceph'}
        support = api.get_ceph_gateway_metrics_support()
        if support:
            return {}
        return {object_storage.NEEDS_CEPH_GATEWAY:
                'Prometheus could not be asked for metrics of the Ceph object gateways' if support is None
                else 'Prometheus has no metrics of the Ceph object gateways'}

    def use_ramdisk(self) -> bool:
        """Return True iff the storage class is ``'ramdisk'``.

        :rtype: bool
        """
        return (
            self.storage.get('storageClassName') is not None
            and self.storage['storageClassName'] == 'ramdisk'
        )

    def uses_tls_secret(self) -> bool:
        """Return True iff the DBMS entry in the cluster config asks for a TLS Secret.

        Set by ``'tls': {'secret': True}`` in the docker entry of ``cluster.config``.

        :rtype: bool
        """
        tls = (getattr(self, 'dockertemplate', None) or {}).get('tls') or {}
        return bool(tls.get('secret', False))

    def uses_ssh_secret(self) -> bool:
        """Return True iff the DBMS entry in the cluster config asks for an SSH key Secret.

        Set by ``'ssh': {'secret': True}`` in the docker entry of ``cluster.config``.

        :rtype: bool
        """
        ssh = (getattr(self, 'dockertemplate', None) or {}).get('ssh') or {}
        return bool(ssh.get('secret', False))

    def object_storage_use(self) -> Optional[object_storage.ObjectStorageUse]:
        """What the DBMS entry in the cluster config declares with ``object_storage``.

        :return: The declaration, or ``None`` if the DBMS uses no object storage.
        :rtype: bexhoma.object_storage.ObjectStorageUse or None
        """
        return object_storage.object_storage_use(getattr(self, 'dockertemplate', None))

    def uses_object_storage(self) -> bool:
        """Return True iff the DBMS entry in the cluster config asks for a bucket.

        Set by ``'object_storage': True`` (or a dict) in the docker entry of ``cluster.config``.

        :rtype: bool
        """
        return self.object_storage_use() is not None

    def get_object_store(self) -> Optional[object_storage.ObjectStore]:
        """The object store of the SUT: ``-ros``, or the only one the cluster config declares.

        :return: The store, or ``None`` if the DBMS uses no object storage.
        :raises bexhoma.object_storage.ObjectStorageError: No, or no unambiguous, store.
        :rtype: bexhoma.object_storage.ObjectStore or None
        """
        if not self.uses_object_storage():
            return None
        cluster = self.experiment.cluster
        # entry scripts with their own parser may not know -ros
        store = object_storage.select_store(
            getattr(cluster, 'object_stores', None) or {},
            self.experiment.args_dict.get('request_object_store'), [self.configuration])
        if store is None or store.source != 'garage':
            return store
        host = cluster.contextdata['service_sut'].format(service='{service}', namespace=cluster.namespace)
        return object_storage.garage_store(store, cluster.appname, self.code, host)

    def use_storage(self) -> bool:
        """Return True iff persistent storage is configured for the SUT.

        :rtype: bool
        """
        if not self.storage:
            return False
        storageClassName = self.storage.get('storageClassName', '')
        if storageClassName is None:
            return False
        if 'storageConfiguration' not in self.storage:
            self.storage['storageConfiguration'] = ''
        return True

    def get_storage_configuration(self) -> str:
        """Return the name that identifies this configuration's volumes.

        It is ``storageConfiguration`` (the configuration name when unset),
        shortened by the abbreviation of the DBMS it starts with
        (``dockers.<DBMS>.abbreviation`` of the cluster config, see
        :func:`bexhoma.cli_args.abbreviate_storage_name`), followed by the
        storage class when the SUT gets a volume of a named class, e.g.
        ``pg-cephcsi``. A volume is found again by this name alone, so the
        class has to be part of it: otherwise data loaded on one backend would
        be reused on another. Ephemeral storage, the cluster's default class
        (``''``) and ``ramdisk`` add nothing. A name that already ends with the
        class is kept as it is. A DBMS with object storage also gets the name
        of its store, for the same reason. DDL and other loading values are not part of
        the name; the volume stores them as labels
        (:meth:`volume_parameter_labels`).

        :return: Name used for the SUT's PVC, its ``configuration`` label and
            the worker StatefulSets.
        :rtype: str
        """
        dockers = getattr(getattr(getattr(self, 'experiment', None), 'cluster', None), 'dockers', None)
        storage_configuration = abbreviate_storage_name(
            self.storage.get('storageConfiguration') or self.configuration, dockers)
        storage_class = self.storage.get('storageClassName')
        if storage_class is None or storage_class == 'ramdisk':
            return storage_configuration
        suffixes = [storage_suffix(storage_class)] if storage_class else []
        if getattr(self, 'uses_object_storage', lambda: False)():
            suffixes.append(storage_suffix(cast(object_storage.ObjectStore, self.get_object_store()).name))
        if not suffixes or storage_configuration.lower().endswith('-' + '-'.join(suffixes)):
            return storage_configuration
        for suffix in suffixes:
            if not storage_configuration.lower().endswith(f'-{suffix}'):
                storage_configuration = f'{storage_configuration}-{suffix}'
        return storage_configuration

    def load_parameters(self) -> dict:
        """Values that define the loaded data besides the DDL parameters.

        The init script list (e.g. ``Schema`` or ``Schema-Columnar``), the
        post-load list (indexes, constraints, statistics; ``none`` without)
        and the experiment's :attr:`~bexhoma.experiments.base.ExperimentBase.data_parameters`
        (e.g. the order in which keys are inserted).

        :return: Value per key, as strings.
        :rtype: dict[str, str]
        """
        values = {'script': str(self.script), 'indexing': str(self.indexing or 'none')}
        values.update({key: str(value) for key, value in getattr(self.experiment, 'data_parameters', {}).items()})
        return values

    def volume_parameter_labels(self) -> dict:
        """Labels a loaded volume gets, so a later experiment knows what it holds.

        ``ddl_<key>`` per DDL parameter, ``load_<key>`` per
        :meth:`load_parameters` value, ``shape_num_worker``,
        ``shape_replicas_<component>`` (:func:`component_counts`) and
        ``shape_state=stable``. Values that are no valid label value are left
        out (see :func:`bexhoma.ddl_parameters.volume_labels`).

        :return: Label name to value.
        :rtype: dict[str, str]
        """
        labels = ddl_parameters.volume_labels(self.ddl_parameters)
        labels.update(ddl_parameters.volume_labels(self.load_parameters(), prefix='load_'))
        labels['shape_num_worker'] = str(self.num_worker)
        labels.update({f'shape_replicas_{component}': str(count) for component, count in component_counts(getattr(self, 'resources', {})).items()})
        labels['shape_state'] = 'stable'
        return labels

    def check_volume_shape(self, volume: str, labels: dict) -> None:
        """Refuse a reused volume loaded for another number of workers (or pods of another component).

        The run cannot take the volume's shape: its workers are deployed from
        ``-nw``, and data of a volume set loaded for fewer or more workers is
        incomplete or misplaced. A volume without the label (loaded before the
        label existed) passes. So does another number when the workers' volumes are only a cache of
        tables in object storage (``cache`` of ``object_storage``).

        :param volume: Name of the volume, for the message.
        :param labels: Labels of the volume.
        :raises ValueError: For another worker count, or a volume whose shape
            was changing (``shape_state`` not ``stable``).
        """
        state = labels.get('shape_state')
        if state is not None and state != 'stable':
            raise ValueError(
                f"{self.configuration}: existing storage {volume} has shape_state={state} "
                f"(its workers were being changed); remove it (-rsr)")
        found = labels.get('shape_num_worker')
        if found is not None and found != str(self.num_worker):
            use = getattr(self, 'object_storage_use', lambda: None)()
            if use is not None and 'worker' in use.cache:
                console.info(f"{self.configuration:30s}: loaded with {found} workers, used with {self.num_worker}: "
                             f"the tables are in object storage")
                return
            raise ValueError(
                f"{self.configuration}: existing storage {volume} was loaded with {found} workers, "
                f"but {self.num_worker} are requested; remove it (-rsr) or request -nw {found}")
        for component, count in component_counts(getattr(self, 'resources', {})).items():
            found = labels.get(f'shape_replicas_{component}')
            if found is not None and found != str(count):
                raise ValueError(
                    f"{self.configuration}: existing storage {volume} was loaded with {found} {component} pods, "
                    f"but {count} are requested; remove it (-rsr) or request {found}")

    def load_durability_conflicts(self) -> list:
        """``--set`` values that keep the load from running with the requested ``-xld`` level.

        A durability script names the server-wide values it needs in a
        ``-- server-wide: name=value ...`` line (:func:`bexhoma.load_durability.server_wide_settings`):
        values that cannot be set per database or session, so a value fixed with
        ``--set`` (on the command line) wins and the load would run with another
        durability than requested. Call after :meth:`apply_load_durability`.

        :return: One message per conflicting ``--set`` operation; empty if none.
        :rtype: list[str]
        """
        folder = os.path.join(self.experiment.experiments_configfolder, self.path_experiment_docker)
        required = server_wide_settings(self.load_durability_scripts or [], folder)
        if not required:
            return []
        return conflicting_set_args(required, getattr(self.experiment, 'dbms_args', []), self.configuration)

    def check_volume_loaded(self, volume: str, labels: dict) -> None:
        """Refuse an existing volume whose load did not end cleanly.

        A volume found before this experiment loaded anything must hold a
        finished, clean load: ``loaded=False`` means its load never ended
        (aborted, crashed), ``loading_failed=True`` that it failed (see
        :meth:`LoadingCoordinator.check`). Reusing it would benchmark partial
        data. A volume without a ``loaded`` label predates the label and is
        reused as before. A later repetition that finds the volume this
        experiment loaded goes on; its failure is in the tests already.

        :param volume: Name of the PVC.
        :param labels: Labels of the PVC.
        :raises ValueError: If the volume holds an unfinished or failed load.
        """
        if self.num_experiment_to_apply_done > 0 or self.loading_started or self.loading_finished:
            return
        if labels.get('loading_failed') == 'True':
            raise ValueError(
                f"{self.configuration}: existing storage {volume} holds a failed load "
                f"(loading_failed=True); remove it (-rsr)")
        if labels.get('loaded') == 'False':
            raise ValueError(
                f"{self.configuration}: existing storage {volume} holds an unfinished load "
                f"(loaded=False); remove it (-rsr)")

    def apply_volume_parameters(self, labels: dict) -> dict:
        """Take the DDL values of a reused volume and compare all loading values.

        The volume's values win (they describe the data): they become this
        configuration's DDL parameters, fill every script that still runs
        (post-load, reset) and are recorded. Differences to given values are
        reported (:attr:`volume_check`, the summary's "Reused Storage" and the
        test ``Data parameters as requested``), never refused.

        :param labels: All labels of the reused volume.
        :return: :attr:`volume_check`: per kind (``ddl``, ``load``) the report
            of :func:`bexhoma.ddl_parameters.compare_with_volume`, plus the
            requested DDL values.
        :rtype: dict
        """
        declarations = getattr(self, 'ddl_declarations', {})
        requested = dict(self.ddl_parameters)
        effective, ddl_report = ddl_parameters.compare_with_volume(
            requested, self.ddl_given, labels,
            {key: declaration['default'] for key, declaration in declarations.items()})
        if declarations:
            self.ddl_parameters = effective
            self.set_eval_parameters(**{f'ddl_{key}': effective[key] for key in self.ddl_given if key in effective})
        load = self.load_parameters()
        _, load_report = ddl_parameters.compare_with_volume(load, set(load), labels, load, prefix='load_')
        self.volume_check = {'ddl': ddl_report, 'ddl_requested': requested, 'load': load_report}
        # failed loading scripts per phase, counted when the volume was loaded (load_data_asynch);
        # no errors_ label at all: loaded before the count existed, unknown
        counts = {key[len('errors_'):]: value for key, value in labels.items() if key.startswith('errors_')}
        if counts:
            loading_errors = {phase: int(value) for phase, value in counts.items()
                              if str(value).isdigit() and int(value) > 0}
            self.volume_check['loading_errors'] = loading_errors
        if counts and loading_errors:
            console.warning("{:30s}: volume was loaded with failed scripts: {}".format(
                self.configuration, ", ".join(f"{k} {v}" for k, v in loading_errors.items())))
        for kind, report in (('DDL', ddl_report), ('loading', load_report)):
            if report['from_volume']:
                console.info("{:30s}: {} values taken from the volume: {}".format(
                    self.configuration, kind, ", ".join(f"{k}={v}" for k, v in report['from_volume'].items())))
            for key, (wanted, found) in report['differences'].items():
                console.info(f"{self.configuration:30s}: volume loaded with {key}={found} (requested {wanted}): the run uses the volume's value; "
                             "-rsr reloads")
            if report['assumed']:
                console.info("{:30s}: volume has no {} label for {}: assumed as requested/default".format(
                    self.configuration, kind, ", ".join(report['assumed'])))
        return self.volume_check

    def use_ephemeral_storage(self) -> bool:
        """Return True iff ephemeral-storage resources should be requested for the SUT.

        This is the case when a storage size is configured but no storage class
        is set, meaning no persistent volume is created and the database files
        live in the container's ephemeral storage.

        :rtype: bool
        """
        if not self.storage:
            return False
        return (
            self.storage.get('storageClassName') is None
            and bool(self.storage.get('storageSize', ''))
        )
