"""
Components of an experiment in the cluster: dashboard, message queue, monitoring, directories.

Starting, finding and stopping the parts bexhoma deploys into the cluster: the
dashboard, the message queue (its deployment; its contents are
:mod:`.queue`), the cluster-wide monitoring, the data and result directories
(PVCs), and stopping the SUT, monitoring, loading and benchmarking of an
experiment. Port forwards to the dashboard and the SUT run through the cluster
object's ``kubectl port-forward``.

Authors: Patrick K. Erdelt
Copyright (C) 2026 Patrick K. Erdelt
SPDX-License-Identifier: AGPL-3.0-or-later
See LICENSE for details.
"""
from __future__ import annotations

import socket
import time
import urllib.parse
from datetime import datetime, timedelta, timezone
from typing import TYPE_CHECKING, Callable

from bexhoma import console

#: Where every pod mounts the shared volume ``bexhoma-data`` (raw data of the generators, loaders
#: and refresh jobs, DBMS logs copied after loading). Not ``/data``: some images keep their own
#: files there, which a mount would hide.
DATA_VOLUME_PATH = "/bexhoma-data"

if TYPE_CHECKING:
    from ..clusters import Kubernetes

__all__ = ['ClusterComponents']

#: Local address of the port forwards: this computer only. A DBMS with its default password, or
#: Jupyter, must not be reachable from the network.
FORWARD_ADDRESS = '127.0.0.1'

#: Seconds a component (dashboard, message queue, volume, monitoring) may take to start or stop.
#: Long enough for pulling the image of the dashboard.
COMPONENT_TIMEOUT_SECONDS = 900

#: Seconds until a component counts as rejected: its manifest was refused and nothing of it exists.
COMPONENT_REJECTED_SECONDS = 60

#: Components that do not belong to a SUT: those of the whole cluster stay, the others have a stop of their own.
NOT_SUT_COMPONENTS = frozenset({'dashboard', 'messagequeue', 'objectstore', 'monitoring', 'loading', 'benchmarker'})


class ClusterComponents:
    """Components of the experiments in the cluster (``cluster.components``).

    :param cluster: The cluster object.
    """

    def __init__(self, cluster: Kubernetes) -> None:
        self._cluster = cluster
        # True if cAdvisors and Prometheus run independently of bexhoma
        self.monitor_cluster_exists = False

    def _pod_waiting_reason(self, component: str) -> str:
        """Why the pods of a component do not run yet, e.g. ``ImagePullBackOff``; empty if unknown.

        :param component: ``component`` label value.
        """
        reasons: list = []
        for pod in self._cluster.api.get_pods(component=component) or []:
            reasons += self._cluster.api.get_pod_waiting_reasons(pod) or []
            unschedulable = self._cluster.api.get_pod_unschedulable(pod)
            if unschedulable:
                reasons.append(f"not schedulable: {unschedulable[1]}")
        return ', '.join(dict.fromkeys(reasons))

    def _wait_for_component(self, title: str, ready: Callable[[], bool], problem: str = 'did not start',
                            component: str = '', created: bool | None = True) -> None:
        """Wait until a component is ready (or gone), for a limited time.

        Prints why its pods wait whenever that changes, and ``done`` at the end.

        :param title: Name of the component, for the messages.
        :param ready: Whether the wait is over.
        :param problem: What went wrong if it is not over in time.
        :param component: ``component`` label value of its pods; empty if it has none.
        :param created: Result of :meth:`~bexhoma.clusters.Kubernetes.create_object_from_file`.
            ``False`` alone is no failure: a part of the manifest may have existed before.
        :raises RuntimeError: Not ready after :data:`COMPONENT_TIMEOUT_SECONDS`, or the manifest was
            refused and nothing of it exists after :data:`COMPONENT_REJECTED_SECONDS`.
        """
        started = time.monotonic()
        reason = ''
        while not ready():
            elapsed = time.monotonic() - started
            now = self._pod_waiting_reason(component) if component else ''
            if now and now != reason:
                console.info(f"{now}...", end="")
            reason = now or reason
            detail = f" ({reason})" if reason else ""
            if elapsed >= COMPONENT_TIMEOUT_SECONDS:
                console.info("failed")
                raise RuntimeError(f"{title} {problem} within {COMPONENT_TIMEOUT_SECONDS}s{detail}")
            if (created is False and elapsed >= COMPONENT_REJECTED_SECONDS
                    and not (component and self._cluster.api.get_pods(component=component))):
                console.info("failed")
                raise RuntimeError(f"{title} {problem}: the cluster refused its manifest (see the kubectl error above)")
            self._cluster.wait(10, silent=True)
        console.info("done")

    def get_dashboard_name(self, app='', component='dashboard'):
        """
        Build a canonical name string for the dashboard component.

        :param app: App name.  Defaults to ``self._cluster.appname``.
        :param component: Component label.  Defaults to ``dashboard``.
        :return: Name string in the format ``<app>_<component>``.
        """
        if not app:
            app = self._cluster.appname
        name = f"{app}_{component}"
        self._cluster.logger.debug(f'ClusterComponents.get_dashboard_name({name})')
        return name

    def get_messagequeue_name(self, app='', component='messagequeue'):
        """
        Build a canonical name string for the message-queue component.

        :param app: App name.  Defaults to ``self._cluster.appname``.
        :param component: Component label.  Defaults to ``messagequeue``.
        :return: Name string in the format ``<app>_<component>``.
        """
        if not app:
            app = self._cluster.appname
        name = f"{app}_{component}"
        self._cluster.logger.debug(f'ClusterComponents.create_messagequeue({name})')
        return name

    def is_dashboard_running(self):
        """
        Return whether the dashboard Pod exists and is in the ``Running`` phase.

        :return: ``True`` if the dashboard is running.
        """
        pod_dashboard = self.get_dashboard_pod_name(app=self._cluster.appname, component='dashboard')
        if pod_dashboard:
            self._cluster.logger.debug('ClusterComponents.is_dashboard_running()=exists')
            status = self._cluster.api.get_pod_status(pod_dashboard)
            if status == "Running":
                self._cluster.logger.debug('ClusterComponents.is_dashboard_running() is running')
                return True
        return False

    def start_dashboard(self, app='', component='dashboard'):
        """
        Start the dashboard Deployment and its Service if not already running.

        Manifest template: ``deploymenttemplate-bexhoma-dashboard.yml``.

        :param app: App name passed to :meth:`get_dashboard_name`.
        :param component: Component label.  Defaults to ``dashboard``.
        """
        if len(self.get_dashboard_pod_name()):
            console.info(f"{'Dashboard':30s}: is running")
            return
        console.info(f"{'Dashboard':30s}: is starting...", end="")
        deployment = 'deploymenttemplate-bexhoma-dashboard.yml'
        self.get_dashboard_name(app, component)
        self._cluster.logger.debug(f'ClusterComponents.start_dashboard({deployment})')
        created = self._cluster.create_object_from_file(self._cluster.yamlfolder + deployment)
        self._wait_for_component('Dashboard', self.is_dashboard_running, component='dashboard', created=created)

    def is_monitoring_healthy(self):
        """
        Probe Prometheus by issuing a ``query_range`` request from inside the dashboard pod.

        Queries ``sum(node_memory_MemTotal_bytes)`` over a 5-minute window ending
        4 minutes ago.  Returns ``True`` if Prometheus responds with HTTP 200.

        :return: ``True`` if Prometheus is reachable and healthy.
        """
        self._cluster.logger.debug('ClusterComponents.is_monitoring_healthy()')
        config_k8s = self._cluster.config['credentials']['k8s']
        if 'service_monitoring' in config_k8s['monitor']:
            url = config_k8s['monitor']['service_monitoring'].format(
                namespace=self._cluster.namespace, service="monitoring"
            )
            query = "sum(node_memory_MemTotal_bytes)"
            safe_query = urllib.parse.quote_plus(query)
            try:
                pod_dashboard = self.get_dashboard_pod_name()
                self._cluster.logger.debug(f'Inside pod {pod_dashboard}')
                now = datetime.now(timezone.utc)
                start = now - timedelta(seconds=300)
                end = now - timedelta(seconds=240)
                query_url = (
                    f"{url}query_range?query={safe_query}"
                    f"&start={int(start.timestamp())}&end={int(end.timestamp())}&step=60"
                )
                self._cluster.logger.debug(f'Test URL {query_url}')
                command = f"curl -L --max-time 10 -is '{query_url}' | head -n 1 | cut -d ' ' -f2"
                self._cluster.logger.debug(f'Command {command}')
                _, stdout, _ = self._cluster.exec.execute_command_in_pod(
                    pod=pod_dashboard, command=command, container="dashboard"
                )
                status = stdout
                self._cluster.logger.debug(f'Status {status}')
                if status:
                    return int(status) == 200
                return False
            except Exception as e:
                console.error(e)
                return False

    def start_monitoring_cluster(self, app='', component='monitoring'):
        """
        Make sure cluster-wide system metrics exist: a preinstalled Prometheus, or else the cAdvisor daemonset.

        Waits up to 100 seconds for an existing Prometheus to become healthy before
        deploying the daemonset.  Manifest template: ``daemonsettemplate-monitoring.yml``.
        The daemonset is scraped by the per-experiment Prometheus.
        Used by ``-m`` and ``-mc`` alike; :attr:`~bexhoma.clusters.Kubernetes.monitor_cluster_active` tells them apart.

        :param app: App name (unused; kept for API consistency).
        :param component: Component label.  Defaults to ``monitoring``.
        """
        self.monitor_cluster_exists = self.is_monitoring_healthy()
        if self.monitor_cluster_exists:
            return
        # Give an existing Prometheus up to 100 s to become healthy before deploying
        for _ in range(10):
            self._cluster.wait(10, silent=True)
            self.monitor_cluster_exists = self.is_monitoring_healthy()
            if self.monitor_cluster_exists:
                return
        endpoints = self._cluster.api.get_service_endpoints(service_name="bexhoma-service-monitoring-default")
        if endpoints:
            self._cluster.logger.debug('ClusterComponents.start_monitoring_cluster()=exists')
            console.info(f"{'Cluster monitoring':30s}: is running")
            return
        self._cluster.logger.debug('ClusterComponents.start_monitoring_cluster()=deploy')
        deployment = 'daemonsettemplate-monitoring.yml'
        created = self._cluster.create_object_from_file(self._cluster.yamlfolder + deployment)
        console.info(f"{'Cluster monitoring':30s}: starting...")
        self._wait_for_component(
            'Cluster monitoring',
            lambda: bool(self._cluster.api.get_service_endpoints(service_name="bexhoma-service-monitoring-default")),
            component=component, created=created)

    def is_messagequeue_running(self, component='messagequeue'):
        """
        Return whether the message-queue Pod exists and is in the ``Running`` phase.

        :param component: Component label to query.  Defaults to ``messagequeue``.
        :return: ``True`` if the message queue is running.
        """
        pods_messagequeue = self._cluster.api.get_pods(component=component)
        if pods_messagequeue:
            pod_messagequeue = pods_messagequeue[0]
            self._cluster.logger.debug('ClusterComponents.is_messagequeue_running()=exists')
            status = self._cluster.api.get_pod_status(pod_messagequeue)
            if status == "Running":
                self._cluster.logger.debug('ClusterComponents.is_messagequeue_running() is running')
                return True
        return False

    def start_messagequeue(self, app='', component='messagequeue'):
        """
        Start the message-queue Deployment if not already running.

        Manifest template: ``deploymenttemplate-bexhoma-messagequeue.yml``.

        :param app: App name passed to :meth:`get_messagequeue_name`.
        :param component: Component label.  Defaults to ``messagequeue``.
        """
        pods_messagequeue = self._cluster.api.get_pods(component=component)
        if pods_messagequeue:
            self._cluster.logger.debug('ClusterComponents.start_messagequeue()=exists')
            console.info(f"{'Message Queue':30s}: is running")
            return
        console.info(f"{'Message Queue':30s}: is starting...", end="")
        deployment = 'deploymenttemplate-bexhoma-messagequeue.yml'
        self.get_messagequeue_name(app, component)
        self._cluster.logger.debug(f'ClusterComponents.start_messagequeue({deployment})')
        created = self._cluster.create_object_from_file(self._cluster.yamlfolder + deployment)
        self._wait_for_component(
            'Message Queue', self.is_messagequeue_running, component='messagequeue', created=created)

    def start_datadir(self):
        """
        Provision the shared data-source PVC if it does not exist.

        The PVC is used by data-generator pods for writing and by loader pods
        for reading.  Manifest template: ``pvc-bexhoma-data.yml``.
        """
        app = self._cluster.appname
        pvcs = self._cluster.api.get_pvc(app=app, component='data-source', experiment='', configuration='')
        if pvcs:
            console.info(f"{'Data Directory':30s}: is running")
            return
        console.info(f"{'Data Directory':30s}: is starting...", end="")
        deployment = 'pvc-bexhoma-data.yml'
        created = self._cluster.create_object_from_file(self._cluster.yamlfolder + deployment)
        self._wait_for_component(
            'Data Directory',
            lambda: bool(self._cluster.api.get_pvc(app=app, component='data-source', experiment='', configuration='')),
            created=created)

    def start_resultdir(self):
        """
        Provision the shared results PVC if it does not exist.

        Benchmarker pods write results here; the evaluator pod reads from here.
        Collected metrics are also stored here.
        Manifest template: ``pvc-bexhoma-results.yml``.
        """
        app = self._cluster.appname
        pvcs = self._cluster.api.get_pvc(app=app, component='results', experiment='', configuration='')
        if pvcs:
            console.info(f"{'Result Directory':30s}: is running")
            return
        console.info(f"{'Result Directory':30s}: is starting...", end="")
        deployment = 'pvc-bexhoma-results.yml'
        created = self._cluster.create_object_from_file(self._cluster.yamlfolder + deployment)
        self._wait_for_component(
            'Result Directory',
            lambda: bool(self._cluster.api.get_pvc(app=app, component='results', experiment='', configuration='')),
            created=created)

    def get_dashboard_pod_name(self, app='', component='dashboard'):
        """
        Return the name of the dashboard Pod, or ``""`` if none exists.

        :param app: App name (passed to :meth:`~bexhoma.cluster.api.ClusterApi.get_pods`; unused if empty).
        :param component: Component label.  Defaults to ``dashboard``.
        :return: Pod name string, or ``""`` if no dashboard Pod was found.
        """
        pods_dashboard = self._cluster.api.get_pods(component=component)
        if pods_dashboard:
            self._cluster.logger.debug('ClusterComponents.get_dashboard_pod_name()=exists')
            return pods_dashboard[0]
        self._cluster.logger.debug('ClusterComponents.get_dashboard_pod_name()=not exists')
        return ""

    def restart_dashboard(self, app='', component='dashboard'):
        """
        Force-restart the dashboard by deleting its Pod (Kubernetes will recreate it).

        :param app: App name (passed to :meth:`get_dashboard_pod_name`).
        :param component: Component label.  Defaults to ``dashboard``.
        """
        self._cluster.logger.debug('ClusterComponents.restart_dashboard()')
        pod_dashboard = self.get_dashboard_pod_name(app=app, component=component)
        if pod_dashboard:
            self._cluster.delete_pod(pod_dashboard)

    def stop_dashboard(self, app='', component='dashboard'):
        """
        Stop the dashboard Deployment and its Service if running.

        :param app: ``app`` label value.  Defaults to ``self._cluster.appname`` via sub-calls.
        :param component: ``component`` label value.  Defaults to ``dashboard``.
        """
        self._cluster.logger.debug('ClusterComponents.stop_dashboard()')
        if not len(self.get_dashboard_pod_name()):
            console.info(f"{'Dashboard':30s}: is not running")
            return
        console.info(f"{'Dashboard':30s}: is stopping...", end="")
        for deployment in self._cluster.api.get_deployments(app=app, component=component):
            self._cluster.delete_deployment(deployment)
        for service in self._cluster.api.get_services(app=app, component=component):
            self._cluster.delete_service(service)
        self._wait_for_component('Dashboard', lambda: not self.is_dashboard_running(), problem='did not stop')

    def stop_messagequeue(self, app='', component='messagequeue'):
        """
        Stop the message-queue Deployment and its Service if running.

        :param app: ``app`` label value.  Defaults to ``self._cluster.appname`` via sub-calls.
        :param component: ``component`` label value.  Defaults to ``messagequeue``.
        """
        self._cluster.logger.debug('ClusterComponents.stop_messagequeue()')
        if not self.is_messagequeue_running(component=component):
            console.info(f"{'Message Queue':30s}: is not running")
            return
        console.info(f"{'Message Queue':30s}: is stopping...", end="")
        for deployment in self._cluster.api.get_deployments(app=app, component=component):
            self._cluster.delete_deployment(deployment)
        for service in self._cluster.api.get_services(app=app, component=component):
            self._cluster.delete_service(service)
        self._wait_for_component(
            'Message Queue', lambda: not self.is_messagequeue_running(component=component), problem='did not stop')

    def stop_loading(self, experiment='', configuration=''):
        """
        Stop all loading Jobs and their Pods in the cluster.

        :param experiment: Filter by experiment code (optional).
        :param configuration: Filter by DBMS configuration name (optional).
        """
        app = self._cluster.appname
        component = 'loading'
        jobs = self._cluster.jobs.get_jobs(app, component, experiment, configuration)
        for job in jobs:
            success = self._cluster.jobs.get_job_status(job)
            console.info(job, success)
            self._cluster.jobs.delete_job(job)
        pods = self._cluster.jobs.get_job_pods(app, component, experiment, configuration)
        for pod in pods:
            status = self._cluster.api.get_pod_status(pod)
            console.info(pod, status)
            self._cluster.delete_pod(pod)

    def stop_monitoring(self, app='', component='monitoring', experiment='', configuration=''):
        """
        Stop all monitoring Deployments and their Services in the cluster.

        :param app: ``app`` label value.
        :param component: Component label.  Defaults to ``monitoring``.
        :param experiment: Filter by experiment code (optional).
        :param configuration: Filter by DBMS configuration name (optional).
        """
        for deployment in self._cluster.api.get_deployments(
            app=app, component=component, experiment=experiment, configuration=configuration
        ):
            self._cluster.delete_deployment(deployment)
        for service in self._cluster.api.get_services(
            app=app, component=component, experiment=experiment, configuration=configuration
        ):
            self._cluster.delete_service(service)

    def _further_sut_components(self, app='', experiment='', configuration='') -> list[str]:
        """
        Return the components of the SUTs in the cluster besides ``sut`` itself.

        A DBMS names its components freely (e.g. ``pd`` and ``tikv`` of TiDB, ``fe`` of
        StarRocks), so they are read from the labels of what is there. Objects without a
        ``configuration`` label belong to the whole cluster and are left out.

        :param app: ``app`` label value.
        :param experiment: Filter by experiment code (optional).
        :param configuration: Filter by DBMS configuration name (optional).
        :return: ``worker`` and ``pool``, then the others found, sorted.
        """
        api = self._cluster.api
        found = set()
        for list_objects in (api.list_deployments_full, api.list_stateful_sets_full,
                             api.list_services_full, api.list_jobs_full):
            for item in list_objects(app=app, experiment=experiment, configuration=configuration) or []:
                labels = item.metadata.labels or {}
                if labels.get('component') and labels.get('configuration'):
                    found.add(labels['component'])
        return ['worker', 'pool'] + sorted(found - NOT_SUT_COMPONENTS - {'sut', 'worker', 'pool'})

    def stop_sut(self, app='', component='sut', experiment='', configuration=''):
        """
        Stop all SUT Deployments, StatefulSets, Services, PodDisruptionBudgets and Jobs in the cluster.

        When ``component='sut'``, all further components of the SUTs are stopped, too
        (workers, pools and whatever else the DBMS consists of). Volumes are kept.

        :param app: ``app`` label value.
        :param component: Component label.  Defaults to ``sut``.
        :param experiment: Filter by experiment code (optional).
        :param configuration: Filter by DBMS configuration name (optional).
        """
        for deployment in self._cluster.api.get_deployments(
            app=app, component=component, experiment=experiment, configuration=configuration
        ):
            self._cluster.delete_deployment(deployment)
        for service in self._cluster.api.get_services(
            app=app, component=component, experiment=experiment, configuration=configuration
        ):
            self._cluster.delete_service(service)
        for stateful_set in self._cluster.api.get_stateful_sets(
            app=app, component=component, experiment=experiment, configuration=configuration
        ):
            self._cluster.delete_stateful_set(stateful_set)
        labels = {'app': app, 'component': component, 'experiment': experiment, 'configuration': configuration}
        self._cluster.delete_pod_disruption_budgets(
            ",".join(f"{key}={value}" for key, value in labels.items() if value))
        # e.g. the init job of a cluster
        for job in self._cluster.jobs.get_jobs(
            app=app, component=component, experiment=experiment, configuration=configuration
        ) or []:
            self._cluster.jobs.delete_job(job)
        if component == 'sut':
            for further in self._further_sut_components(app, experiment, configuration):
                self.stop_sut(app=app, component=further, experiment=experiment, configuration=configuration)

    def stop_benchmarker(self, experiment='', configuration=''):
        """
        Stop all benchmarker Jobs and their Pods in the cluster.

        :param experiment: Filter by experiment code (optional).
        :param configuration: Filter by DBMS configuration name (optional).
        """
        app = self._cluster.appname
        component = 'benchmarker'
        jobs = self._cluster.jobs.get_jobs(app, component, experiment, configuration)
        for job in jobs:
            success = self._cluster.jobs.get_job_status(job)
            console.info(job, success)
            self._cluster.jobs.delete_job(job)
        pods = self._cluster.jobs.get_job_pods(app, component, experiment, configuration)
        for pod in pods:
            status = self._cluster.api.get_pod_status(pod)
            console.info(pod, status)
            self._cluster.delete_pod(pod)

    def forward_dashboard_ports(self):
        """
        Forward the dashboard Pod's ports (8050 and 8888) to localhost.

        Port 8050 is the DBMSBenchmarker result dashboard; port 8888 is Jupyter.
        """
        console.info("forward_dashboard_ports")
        pod_dashboard = self.get_dashboard_pod_name(component='dashboard')
        if pod_dashboard:
            fullcommand = f'port-forward pod/{pod_dashboard} 8050:8050 8888:8888 --address {FORWARD_ADDRESS}'
            self._cluster.exec._port_forward(fullcommand)

    @staticmethod
    def find_free_local_port(base_port, tries=100, address=FORWARD_ADDRESS):
        """
        Return the first local port from ``base_port`` on that can be bound.

        Tries ``base_port``, ``base_port+1``, ... so that several port-forwards
        (several DBMS, several clusters) can run at the same time.

        :param base_port: First port to try (the context's ``port``).
        :param tries: Number of ports to try.
        :param address: Local address the port-forward listens on.
        :return: Free port number, or ``None`` if none of the ports is free.
        """
        for port in range(int(base_port), int(base_port) + tries):
            with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
                try:
                    s.bind((address, port))
                    return port
                except OSError:
                    continue
        return None

    def forward_sut_port(self, experiment='', configuration=''):
        """
        Forward the SUT master service port to localhost.

        The local port is the first free one from the context's ``port`` on,
        the remote port is the service's ``port-dbms``.

        :param experiment: Filter by experiment code (optional).
        :param configuration: Filter by DBMS configuration name (optional).
        """
        console.info("forward_sut_port")
        if experiment is None:
            experiment = ''
        if configuration is None:
            configuration = ''
        pods_master = self._cluster.api.get_services(
            component='sut', experiment=experiment, configuration=configuration
        )
        if pods_master:
            pod_master = pods_master[0]
            port = self.find_free_local_port(self._cluster.port)
            if port is None:
                console.error(f"ERROR: No free local port from {self._cluster.port} on")
                return
            console.info(f"Connect to {pod_master} via localhost:{port}")
            fullcommand = f'port-forward svc/{pod_master} {port}:port-dbms --address {FORWARD_ADDRESS}'
            self._cluster.exec._port_forward(fullcommand)
