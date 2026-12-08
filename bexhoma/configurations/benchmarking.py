"""Benchmarker pod lifecycle for bexhoma configurations."""
from __future__ import annotations

import os
import time
from dataclasses import replace
from datetime import datetime
from typing import TYPE_CHECKING, Optional

from dbmsbenchmarker import benchmarker, tools

from bexhoma.cluster_calls import CALL_STATS

from .manifest import JobSpec

if TYPE_CHECKING:
    from bexhoma.metric_fetching import MetricFetchBatch
    from .base import SutConfiguration

__all__ = ['BenchmarkRunner']


class BenchmarkRunner:
    """Creates and monitors benchmarker Kubernetes jobs for a configuration.

    :param config: The parent configuration this runner belongs to.
    :type config: SutConfiguration
    """

    def __init__(self, config: SutConfiguration) -> None:
        """Initialise with a back-reference to the parent configuration.

        :param config: Parent :class:`SutConfiguration` instance.
        :type config: SutConfiguration
        """
        self._config = config

    def run_pod(
        self,
        spec: JobSpec,
        alias: str = '',
        dialect: str = '',
        query: Optional[str] = None,
        only_prepare: bool = False,
        reset_seconds: float = 0.0,
        reset_failed: Optional[list] = None,
        fetch_batch: Optional[MetricFetchBatch] = None,
    ) -> None:
        """Start a benchmarker job pod and upload configs; the job is not waited for.

        Sets metadata in the connection config, copies ``query.config`` and
        ``connection.config`` to the first pod of the job (result folder is
        mounted into every pod), then optionally submits the job.

        :param spec: The job: ``connection`` (dbmsbenchmarker connection name,
            empty for ``self._config.configuration``), ``configuration`` (empty
            for the connection), ``component``, ``client``, ``parallelism``
            (also the number of pods), ``benchmark_run`` and
            ``template_override``. App, experiment code and repetition are the
            configuration's.
        :param alias: Display alias to anonymise the DBMS name.
        :param dialect: SQL dialect override string.
        :param query: Fix the benchmark to a single query; None means all.
        :param only_prepare: When True, upload configs but do not submit the job.
        :param reset_seconds: Seconds spent running this connection's reset script
            (0 if none ran), recorded on the connection as ``time_reset``.
        :param reset_failed: Reset scripts of this connection that failed, ``[]``
            if all ran fine, ``None`` if no reset ran; recorded on the connection
            as ``reset_failed`` (comma-separated, ``''`` = OK).
        :param fetch_batch: Queue the loading-metric fetches here instead of
            fetching right away, so the fetches of all configurations of one loop
            pass run in parallel.
        :raises RuntimeError: If the chunk-assignment queue cannot be filled
            with exactly ``parallelism`` items, which would otherwise let pods
            race on a corrupted assignment.
        """
        cfg = self._config
        started = time.monotonic()
        # submissions of several configurations may run side by side (see parallel_steps)
        calls_started = CALL_STATS.snapshot(own_thread=True)
        cfg.logger.debug('BenchmarkRunner.run_pod()')
        app = cfg.appname
        connection = spec.connection or cfg.configuration
        configuration = spec.configuration or connection
        component, parallelism, benchmark_run = spec.component, spec.parallelism, spec.benchmark_run
        code = cfg.code
        client = str(spec.client)
        if not cfg.client:
            cfg.client = client
        if len(dialect) == 0 and len(cfg.dialect) > 0:
            dialect = cfg.dialect
        experiment_run = str(cfg.num_experiment_to_apply_done + 1)
        cfg.current_benchmark_connection = connection
        cfg.logger.debug(
            f'BenchmarkRunner.run_pod(current_benchmark_connection = {cfg.current_benchmark_connection})')
        time_now = str(datetime.now())
        time_now_int = int(datetime.timestamp(
            datetime.strptime(time_now, '%Y-%m-%d %H:%M:%S.%f')))
        cfg.current_benchmark_start = int(time_now_int)
        c = self._connection_config(
            connection, configuration, alias, dialect, client, experiment_run, parallelism,
            benchmark_run, component, reset_seconds, reset_failed)
        cfg.logger.debug(f'BenchmarkRunner.run_pod(): {connection}')
        self._write_benchmark_files(c, connection, configuration, query, code)
        pods = cfg.experiment.cluster.api.get_pods(component='dashboard')
        if len(pods) > 0:
            # one copy and one exec for all four; the upload creates /results/{code};
            # merged with the uploads of configurations submitting at the same time
            cfg.experiment.results.upload_result_files(
                ['queries.config', c['name'] + '.config', 'connections.config', 'protocol.json'])
        bm_entry = self._fill_queues(app, component, connection, client, parallelism, benchmark_run)
        if not only_prepare:
            yamlfile = cfg.manifest.create_manifest_benchmarking(
                replace(spec, app=app, connection=connection, configuration=configuration, experiment=cfg.code,
                        experiment_run=experiment_run, client=client, num_pods=parallelism),
                alias=c['alias'], env=bm_entry.get('parameters', {}))
            cfg.experiment.cluster.create_object_from_file(yamlfile)
            # No waiting for the pod here: the experiment loop watches the job, and a
            # round whose pods do not start is skipped after BENCHMARK_START_TIMEOUT_MINUTES.
            # Waiting per job made N tenants start one after another.
            calls = CALL_STATS.since(calls_started, own_thread=True)
            print(f"{configuration:30s}: submitted benchmarker job in {time.monotonic() - started:.1f}s ({calls})")
        pods = cfg.experiment.cluster.api.get_pods(component='dashboard')
        if len(pods) > 0 and cfg.monitoring_active and cfg.monitor_loading:
            self._loading_metrics(connection, c['name'] + '.config', pods[0], fetch_batch)

    def _connection_config(self, connection: str, configuration: str, alias: str, dialect: str,
                           client: str, experiment_run: str, parallelism: int, benchmark_run: str,
                           component: str, reset_seconds: float, reset_failed: Optional[list]) -> dict:
        """Return the DBMS-Benchmarker connection of a benchmarker job, with its parameters and host info.

        Also measures the SUT pod's volume (:meth:`HostInspector.check_volumes`).

        :param connection: DBMS-Benchmarker connection name.
        :param configuration: The configuration the job benchmarks.
        :param alias: Display alias.
        :param dialect: SQL dialect.
        :param client: Client round, 1-based, as string.
        :param experiment_run: Repetition, 1-based, as string.
        :param parallelism: Number of benchmarker pods.
        :param benchmark_run: Parallel benchmark of the round, 1-based; empty for none.
        :param component: Component label of the job.
        :param reset_seconds: As in :meth:`run_pod`.
        :param reset_failed: As in :meth:`run_pod`.
        :return: The connection.
        :rtype: dict
        """
        cfg = self._config
        app = cfg.appname
        monitoring_host = cfg.generate_component_name(
            component='monitoring', configuration=configuration, experiment=cfg.code)
        service_name = cfg.get_service_sut(configuration=configuration)
        service_namespace = cfg.experiment.cluster.contextdata['namespace']
        service_host = cfg.experiment.cluster.contextdata['service_sut'].format(
            service=service_name, namespace=service_namespace)
        pods = cfg.experiment.cluster.api.get_pods(
            component='sut', configuration=configuration, experiment=cfg.code)
        cfg.pod_sut = pods[0]
        # {pods} of the job query sets: this connection's benchmarker job (named as
        # in create_manifest_job()) and every loading job of this repetition
        jobname_benchmarker = cfg.generate_component_name(
            app=app, component=component, experiment=cfg.code, configuration=configuration,
            experiment_run=experiment_run, client=client, benchmark_run=benchmark_run)
        jobname_loading = cfg.generate_component_name(
            component='loading', experiment_run=experiment_run)
        job_pods = {
            'metrics_benchmarker': cfg.job_pods_pattern(jobname_benchmarker),
            'metrics_loading': cfg.job_pods_pattern(jobname_loading, all_jobs_with_prefix=True),
        }
        c = cfg.metrics.get_connection_config(
            connection, alias, dialect,
            serverip=service_host, monitoring_host=monitoring_host, job_pods=job_pods)
        c['time_reset'] = reset_seconds
        c['reset_failed'] = None if reset_failed is None else ', '.join(reset_failed)
        if len(cfg.loading_parameters) > 0:
            cfg.connection_parameter['loading_parameters'] = cfg.loading_parameters.copy()
        if len(cfg.benchmarking_parameters) > 0:
            cfg.connection_parameter['benchmarking_parameters'] = cfg.benchmarking_parameters.copy()
        if len(cfg.sut_parameters) > 0:
            cfg.connection_parameter['sut_parameters'] = cfg.sut_parameters.copy()
        if len(cfg.eval_parameters) > 0:
            cfg.connection_parameter['eval_parameters'] = cfg.eval_parameters.copy()
        if len(cfg.ddl_parameters) > 0:
            cfg.connection_parameter['ddl_parameters'] = cfg.ddl_parameters.copy()
        c['parameter'] = cfg.eval_parameters.copy()
        c['parameter']['parallelism'] = parallelism
        c['parameter']['client'] = client
        c['parameter']['numExperiment'] = experiment_run
        c['parameter']['numBenchmark'] = benchmark_run
        c['parameter']['num_worker'] = cfg.num_worker
        c['parameter']['dockerimage'] = cfg.dockerimage
        c['parameter']['connection_parameter'] = cfg.connection_parameter
        c['hostsystem']['loading_timespans'] = cfg.loading_timespans
        c['hostsystem']['benchmarking_timespans'] = cfg.benchmarking_timespans
        # the SUT pod's volume was just measured for the host info, at the same path
        cfg.host.check_volumes(measured={cfg.pod_sut: (
            c['hostsystem'].get('volume_size'), c['hostsystem'].get('volume_used'))})
        if 'JDBC' in c:
            # connections.config is read inside the DBMSBenchmarker pod, whose
            # image keeps the drivers in jars/ relative to its working directory
            jar_folder = './jars/'
            if isinstance(c['JDBC']['jar'], list):
                for idx, jar_entry in enumerate(c['JDBC']['jar']):
                    c['JDBC']['jar'][idx] = jar_folder + jar_entry
            elif isinstance(c['JDBC']['jar'], str):
                c['JDBC']['jar'] = jar_folder + c['JDBC']['jar']
        return c

    def _write_benchmark_files(self, c: dict, connection: str, configuration: str,
                               query: Optional[str], code: str) -> None:
        """Write ``connections.config``, the connection's config, ``queries.config`` and ``protocol.json``.

        :param c: The connection.
        :param connection: DBMS-Benchmarker connection name.
        :param configuration: The configuration, for the printed result folder.
        :param query: Fix the benchmark to a single query; None means all.
        :param code: Experiment code.
        """
        cfg = self._config
        resultfolder = cfg.experiment.cluster.config['benchmarker']['resultfolder']
        experiments_configfolder = cfg.experiment.experiments_configfolder
        # connections.config, protocol.json and experiments.config are read and
        # rewritten by every connection: one configuration at a time
        with cfg.experiment.results.result_files_lock():
            cfg.benchmark = benchmarker.benchmarker(
                fixedConnection=connection,
                fixedQuery=query,
                result_path=resultfolder,
                batch=True,
                working='connection',
                code=code,
                # numRun, timer settings etc. of the experiment, merged into queries.config
                query_template=cfg.experiment.query_management,
            )
            cfg.code = cfg.benchmark.code
            print(f"{configuration:30s}: benchmarking results in folder {cfg.benchmark.path}")
            cfg.logger.debug(f'BenchmarkRunner.run_pod(Code={cfg.code})')
            connectionfile = cfg.benchmark.path + '/connections.config'
            if not os.path.isfile(connectionfile):
                connectionfile = experiments_configfolder + '/connections.config'
            if cfg.experiment.queryfile is not None:
                queryfile = experiments_configfolder + '/' + cfg.experiment.queryfile
            else:
                queryfile = experiments_configfolder + '/queries.config'
            cfg.benchmark.getConfig(connectionfile=connectionfile, queryfile=queryfile)
            active_queries = getattr(cfg.experiment, 'active_queries', None)
            if active_queries is not None:
                for query_number, query_entry in enumerate(cfg.benchmark.queryconfig['queries'], start=1):
                    query_entry['active'] = query_number in active_queries
            if c['name'] in cfg.benchmark.dbms:
                print("Rerun connection " + connection)
            else:
                cfg.benchmark.connections.append(c)
            cfg.benchmark.dbms[c['name']] = tools.dbms(c, False)
            filename = cfg.benchmark.path + '/connections.config'
            with open(filename, 'w') as output_file:
                output_file.write(str(cfg.benchmark.connections))
            filename = cfg.benchmark.path + '/' + c['name'] + '.config'
            with open(filename, 'w') as output_file:
                output_file.write(str([c]))
            if len(cfg.experiment.workload) > 0:
                for workload_key, workload_val in cfg.experiment.workload.items():
                    cfg.benchmark.queryconfig[workload_key] = workload_val
                filename = cfg.benchmark.path + '/queries.config'
                # atomic write: benchmarker pods read this shared file concurrently via
                # shutil.copyfile() while other configs' run_pod() calls may rewrite it;
                # a plain open(filename, 'w') truncates before writing, so a pod can
                # observe a 0-byte file mid-write. os.replace() is a single directory-entry
                # swap, so a concurrent reader always sees either the old or the new
                # complete file, never a truncated one.
                tmp_filename = filename + '.tmp'
                with open(tmp_filename, 'w') as output_file:
                    output_file.write(str(cfg.benchmark.queryconfig))
                os.replace(tmp_filename, filename)
            cfg.benchmark.reporterStore.readProtocol()
            cfg.benchmark.generateAllParameters()
            cfg.benchmark.reporterStore.writeProtocol()

    def _fill_queues(self, app: str, component: str, connection: str, client: str,
                     parallelism: int, benchmark_run: str) -> dict:
        """Fill the chunk-assignment queue, the per-pod configs and the job counter of a benchmarker job.

        :param app: App label.
        :param component: Component label of the job.
        :param connection: DBMS-Benchmarker connection name.
        :param client: Client round, 1-based, as string.
        :param parallelism: Number of benchmarker pods.
        :param benchmark_run: Parallel benchmark of the round, 1-based; empty for none.
        :return: The round entry of the job in ``experiment_dict["benchmarker"]``, ``{}`` if none.
        :rtype: dict
        """
        cfg = self._config
        queue_name = f'{app}-{component}-{connection}-{cfg.code}'
        cfg.experiment.cluster.queue.fill_messagequeue(queue=queue_name, length=parallelism)
        round_index = int(client) - 1
        benchmark_run_index = (int(benchmark_run) - 1) if benchmark_run else 0
        benchmarker_rounds = cfg.experiment_dict.get('benchmarker', [])
        bm_entry = {}
        # per-pod configs and the job counter in one MSET
        queue_values = {}
        if round_index < len(benchmarker_rounds):
            round_entries = benchmarker_rounds[round_index]
            if benchmark_run_index < len(round_entries):
                bm_entry = round_entries[benchmark_run_index]
                queue_values.update(cfg._pod_configs(
                    queue_key=queue_name,
                    num_pods=parallelism,
                    parameters=bm_entry.get('parameters', {}),
                    pod_parameters=bm_entry.get('pod_parameters', []),
                ))
        job_counter_key = f'{app}-{component}-podcount-job-{connection}-{cfg.code}'
        queue_values[job_counter_key] = parallelism
        cfg.experiment.cluster.queue.set_messagequeue_values(queue_values)
        return bm_entry

    def _loading_metrics(self, connection: str, connection_file: str, pod_dashboard: str,
                         fetch_batch: Optional[MetricFetchBatch]) -> None:
        """Fetch the loading-phase metrics for a connection, once per repetition.

        The loading window is the same for every benchmarker connection of a
        repetition, so only the first one queries Prometheus; later ones get a
        copy (see :meth:`MetricsCollector.copy_fetched`).

        :param connection: Benchmarker connection that needs the loading metrics.
        :param connection_file: Its connection config file.
        :param pod_dashboard: Name of the dashboard pod.
        :param fetch_batch: Batch to queue into; None fetches right away.
        """
        cfg = self._config
        experiment_run = cfg.num_experiment_to_apply_done + 1
        fetched = cfg.loading_metrics_fetched.get(experiment_run)
        if fetched is not None and fetched[0] != connection:
            source, component_types = fetched

            def copy() -> None:
                cfg.metrics.copy_fetched(source, connection, component_types, pod_dashboard)
            if fetch_batch is None:
                copy()
            else:
                fetch_batch.add_after(copy)
            return
        window = dict(connection=connection, connection_file=connection_file, experiment=cfg.code,
                      time_start=cfg.time_loading_start, time_end=cfg.time_loading_end,
                      pod_dashboard=pod_dashboard)
        fetches = []
        if 'deployment' in cfg.deployment_infos:
            for name, deployment in cfg.deployment_infos['deployment'].items():
                print(f"{connection:30s}: needs monitoring (common metrics) for deployment {name}")
                if name == 'sut' and cfg.monitoring_sut:
                    print(f"{connection:30s}: collecting loading metrics of SUT at connection {connection}")
                    fetches.append(dict(title="Loading phase: SUT deployment", container="dbms", component=name,
                                        component_type="loading", metrics_type="metrics"))
                elif name != 'sut':
                    print(f"{connection:30s}: collecting loading metrics of {name} at connection {connection}")
                    fetches.append(dict(title=f"Loading phase: component {name}", container=deployment['containers'][0],
                                        component=name, component_type=f"{name}loading", metrics_type="metrics"))
        if 'statefulset' in cfg.deployment_infos:
            for name in cfg.deployment_infos['statefulset']:
                print(f"{connection:30s}: needs monitoring (custom metrics) for stateful set {name}")
                fetches.append(dict(title=f"Loading phase: component {name}", container="dbms", component=name,
                                    component_type=f"{name}loading", metrics_type=f"metrics_{name}"))
        # loader components are not part of the SUT: only -mc fetches them
        if cfg.experiment.cluster.monitor_cluster_active:
            if "datagenerator" in cfg.experiment.components["loader"]:
                print(f"{connection:30s}: collecting metrics of data generator at connection {connection}")
                fetches.append(dict(title="Loading phase: component data generator", container="datagenerator",
                                    component="datagenerator", component_type="datagenerator",
                                    metrics_type="metrics", optional=True))
            print(f"{connection:30s}: collecting metrics of data injector at connection {connection}")
            fetches.append(dict(title="Loading phase: component loader", container="sensor", component="loader",
                                component_type="loader", metrics_type="metrics"))
        if not fetches:
            return
        cfg.loading_metrics_fetched[experiment_run] = (connection, [f['component_type'] for f in fetches])
        for fetch in fetches:
            if fetch_batch is None:
                cfg.metrics.fetch(**window, **fetch)
            else:
                fetch_batch.add_fetch(cfg, **window, **fetch)
