"""
Kubernetes cluster management for bexhoma experiments.

Provides :class:`Kubernetes` for managing experiment deployments on Kubernetes,
and :class:`AWS` for AWS-specific Kubernetes clusters.

Authors: Patrick K. Erdelt
Copyright (C) 2020 Patrick K. Erdelt
SPDX-License-Identifier: AGPL-3.0-or-later
See LICENSE for details.
"""
import time
import kubernetes.client as kubernetes_client
import kubernetes.config as kubernetes_config
from kubernetes.client.rest import ApiException
import subprocess
import os
import logging
import socket
import ast
from typing import Any

from urllib3.exceptions import MaxRetryError, ProtocolError
from urllib3.util.retry import Retry

from bexhoma import console
from .cluster.api import API_NOT_CALLED, ClusterApi
from .cluster.archive import ClusterArchive
from .cluster.components import ClusterComponents
from .cluster.exec import ClusterExec
from .cluster.jobs import ClusterJobs
from .cluster.object_storage import ClusterObjectStorage
from .cluster.process import CLUSTER_OUTAGE_BUDGET_SECONDS, _shorten, decode_output, run_process, start_process
from .cluster.queue import ClusterQueue
from .cluster_calls import CALL_STATS, ClusterUnreachable, ThrottledTokenRefresh, _api_retry_deadlines, bounded_api_retry
from .object_storage import parse_stores


#: Hard ceiling on one eksctl call, in seconds; scaling a nodegroup waits for the nodes.
EKSCTL_TIMEOUT_SECONDS = 1800

#: Seconds an EKS nodegroup may take to reach its size (:meth:`AWS.wait_for_nodegroup`).
NODEGROUP_TIMEOUT_SECONDS = 3600

#: Attempts at writing a Secret (:meth:`Kubernetes.apply_secret`).
SECRET_ATTEMPTS = 3


#: Retries of the Kubernetes Python client on connection errors. urllib3 waits
#: 0, 2, 4, 8, 16 and then 30 seconds between attempts, so 14 retries wait
#: about :data:`CLUSTER_OUTAGE_BUDGET_SECONDS` in total. Read errors are only
#: retried for idempotent HTTP methods, so no request is ever applied twice.
CLUSTER_API_RETRIES = 14
CLUSTER_API_BACKOFF_FACTOR = 1
CLUSTER_API_BACKOFF_MAX_SECONDS = 30

#: Default (connect, read) timeout in seconds of every Kubernetes Python client
#: request. Without it urllib3 waits indefinitely, so a connection the API
#: server accepts but never answers (e.g. a load balancer forwarding the TLS
#: handshake to a hung backend) blocks for minutes instead of being retried.
#: The connect timeout also covers the TLS handshake.
CLUSTER_API_TIMEOUT_SECONDS = (5, 60)


def label_arguments(labels: dict) -> str:
    """
    Render labels as the ``key="value"`` arguments of ``kubectl label``.

    :param labels: Label name to value.
    :return: Space-separated arguments.
    """
    return " ".join(f'{key}="{value}"' for key, value in labels.items())


class Kubernetes():
    """
    Manages bexhoma experiments on a Kubernetes cluster.

    Holds the connection to the cluster (context, API clients, the retry after an
    API error) and changes objects in it (deletes, labels, secrets, manifests).
    Its parts are components: :attr:`api` (reads), :attr:`exec` (kubectl,
    commands in pods, uploads and downloads), :attr:`object_storage` (buckets),
    :attr:`archive` (descriptions, logs and manifests), :attr:`queue` (Redis), :attr:`jobs` (jobs of the
    experiments) and :attr:`components` (dashboard, message queue, monitoring,
    directories, stopping the parts of an experiment). The state of an experiment (workload, query file,
    folder of its configuration files, resources, DDL parameters) belongs to the
    experiment (:class:`bexhoma.experiments.base.ExperimentBase`); the cluster only
    knows the code of the experiment whose files it archives (``archive.set_code()``).

    Subclass: :class:`AWS` (K8s on AWS with EKS nodegroup scaling).
    """

    def __init__(
        self,
        clusterconfig='cluster.config',
        yamlfolder='k8s/',
        context=None,
        connect=True,
    ):
        """
        Initialise the Kubernetes cluster manager.

        :param clusterconfig: Path to the cluster configuration file.
        :param yamlfolder: Folder containing Kubernetes manifest templates.
        :param context: kubectl context name.  ``None`` means use the current context.
        :param connect: Whether to establish Kubernetes API access via :meth:`cluster_access`.
            Set to ``False`` for purely local operations (e.g. reading stored results)
            that do not need a live cluster connection.
        """
        self.logger = logging.getLogger('bexhoma')
        self.clusterconfig = clusterconfig
        self.appname = 'bexhoma'
        self.namespace = 'bexhoma'

        with open(clusterconfig) as f:
            config_text = f.read()
            self.config = ast.literal_eval(config_text)

        # Kubernetes API clients — initialised by cluster_access()
        self.v1core: Any = None
        self.v1apps: Any = None
        self.v1batches: Any = None
        self.v1storage: Any = None
        self.v1policy: Any = None
        self.v1custom: Any = None

        # Context metadata defaults; overwritten below if a context is found
        self.yamlfolder = yamlfolder
        self.contextdata = {}
        self.host = 'localhost'
        # Local base port for port-forwards to the SUT (the remote port is the service's port-dbms)
        self.port = 9091
        self.storage_classes = []
        # object stores (S3) of the context, by name (see bexhoma.object_storage)
        self.object_stores = {}

        # The given context, otherwise the current one of the kubeconfig
        if context is None:
            try:
                context = kubernetes_config.list_kube_config_contexts()[1]['name']
            except (kubernetes_config.ConfigException, OSError) as e:
                console.warning(f"WARN: No current Kubernetes context found in kubeconfig: {e}")
        if context is not None:
            self._read_context_config(context)

        self.context = context
        self.calls_failed: list[str] = []                               # kubectl commands that had to work and did not (kubectl_checked)
        self.resultfolder = self.config['benchmarker']['resultfolder'].replace("\\", "/").replace("C:", "")
        self.monitoring_active = True
        self.monitor_app_active = True
        # True with -mc: fetch system metrics of all components, not only of the SUT
        self.monitor_cluster_active = False

        self.max_sut = None

        # catalog of the cluster configuration: datasets (init scripts per volume) and DBMS
        self.volumes = self.config['volumes']
        self.dockers = self.config['dockers']
        # descriptions, logs and manifests of the experiment in its result folder
        self.archive = ClusterArchive(self)
        # Redis of the experiments: chunk queues and pod counters
        self.queue = ClusterQueue(self)
        # Jobs of the experiments: status, pods, deletion
        self.jobs = ClusterJobs(self)
        # dashboard, message queue, monitoring, directories; stopping the parts of an experiment
        self.components = ClusterComponents(self)
        # kubectl, commands in pods, uploads and downloads, descriptions, port forwards
        self.exec = ClusterExec(self)
        # reads through the API (kubectl as fallback): pods, PVCs, services, logs, storage classes
        self.api = ClusterApi(self)
        # bucket claims and S3 operations (in the dashboard pod)
        self.object_storage = ClusterObjectStorage(self)
        if connect:
            self.cluster_access()

    def _read_context_config(self, context):
        """
        Read the settings of a context from ``credentials.k8s`` in ``cluster.config``.

        Sets ``contextdata``, ``port``, ``namespace``, ``appname``,
        ``storage_classes`` and ``object_stores``. Missing entries keep their defaults and print a
        warning naming what is missing.

        :param context: kubectl context name.
        :raises ObjectStorageError: An entry of ``object_stores`` is invalid.
        """
        config_k8s = self.config.get('credentials', {}).get('k8s', {})
        contexts = config_k8s.get('context', {})
        if context not in contexts:
            console.warning(f"WARN: Kubernetes context {context} not found in {self.clusterconfig} "
                            f"(credentials.k8s.context has: {', '.join(contexts) or 'none'})")
            return
        self.contextdata = contexts[context]
        for key in ('port', 'namespace'):
            if key not in self.contextdata:
                console.warning(f"WARN: Kubernetes context {context} in {self.clusterconfig} has no '{key}'")
        self.port = self.contextdata.get('port', self.port)
        self.namespace = self.contextdata.get('namespace', self.namespace)
        self.appname = config_k8s.get('appname', self.appname)
        self.storage_classes = self.contextdata.get('storage_classes', [])
        self.object_stores = parse_stores(self.contextdata.get('object_stores'))

    def cluster_access(self):
        """
        Initialise Kubernetes API clients using the configured context.

        Sets ``self.v1core``, ``self.v1apps``, ``self.v1batches``,
        ``self.v1storage``, ``self.v1policy`` and ``self.v1custom``. Prints a warning if the cluster cannot be reached.
        """
        self.logger.debug(f'Kubernetes.cluster_access({self.context})')
        try:
            kubernetes_config.load_kube_config(context=self.context)
            self.v1core = kubernetes_client.CoreV1Api(api_client=self._new_api_client())
            self.v1apps = kubernetes_client.AppsV1Api(api_client=self._new_api_client())
            self.v1batches = kubernetes_client.BatchV1Api(api_client=self._new_api_client())
            self.v1storage = kubernetes_client.StorageV1Api(api_client=self._new_api_client())
            self.v1policy = kubernetes_client.PolicyV1Api(api_client=self._new_api_client())
            self.v1custom = kubernetes_client.CustomObjectsApi(api_client=self._new_api_client())
            # exec swaps the request method of its client while it runs, so it
            # gets clients of its own, one per exec at a time (see _take_exec_client())
            self.v1exec = kubernetes_client.CoreV1Api(api_client=self._new_api_client())
        except Exception as error:  # noqa: BLE001 - the kubeconfig and its token plugins raise many types
            console.warning(f"WARN: Could not connect to Kubernetes (context {self.context}): "
                            f"{type(error).__name__}: {_shorten(error, 200)}")

    def _new_api_client(self) -> kubernetes_client.ApiClient:
        """Create an API client for the context that retries connection errors.

        Equivalent to ``kubernetes_config.new_client_from_config()``, except
        that the retry policy must be set before the client builds its
        connection pool. Without it, an unreachable API server raises a
        urllib3 error that none of the ``ApiException`` handlers catch.
        Requests that do not set ``_request_timeout`` themselves get
        :data:`CLUSTER_API_TIMEOUT_SECONDS`, so a stalled connection is retried.
        When the retries are spent, the request raises :class:`ClusterUnreachable`
        (an ``ApiException``) instead of urllib3's ``MaxRetryError``. The body of
        the answer is read in the wrapper too: a connection the API server resets
        while it sends the body raises urllib3's ``ProtocolError`` there, which
        becomes :class:`ClusterUnreachable` for an idempotent method.
        The token refresh hook is throttled (see
        :class:`~bexhoma.cluster_calls.ThrottledTokenRefresh`), so an exec
        token plugin runs about once a minute instead of before every request.
        """
        configuration: Any = kubernetes_client.Configuration()
        kubernetes_config.load_kube_config(context=self.context, client_configuration=configuration)
        configuration.retries = Retry(
            total=CLUSTER_API_RETRIES,
            backoff_factor=CLUSTER_API_BACKOFF_FACTOR,
            backoff_max=CLUSTER_API_BACKOFF_MAX_SECONDS,
        )
        if getattr(configuration, 'refresh_api_key_hook', None) is not None:
            configuration.refresh_api_key_hook = ThrottledTokenRefresh(configuration.refresh_api_key_hook)
        api_client = kubernetes_client.ApiClient(configuration=configuration)
        # the client passes timeout=None to urllib3 when no _request_timeout is
        # given, which overrides any pool default, so set it per request
        request: Any = api_client.rest_client.request

        def request_with_timeout(*args, _request_timeout=None, **kwargs):
            started = time.monotonic()
            try:
                response = request(*args, _request_timeout=_request_timeout or CLUSTER_API_TIMEOUT_SECONDS, **kwargs)
                # The client reads the body only later, outside urllib3's retries and
                # this wrapper; read it here (read() caches it for the client).
                try:
                    if callable(getattr(response, 'read', None)):
                        response.read()
                except ProtocolError as error:
                    method = str(args[0] if args else kwargs.get('method', '')).upper()
                    if method not in Retry.DEFAULT_ALLOWED_METHODS:
                        raise   # may have been applied already: never asked again
                    console.error("{:30s}: cluster connection broken while reading the answer of {} ({})".format(
                        "Experiment", method, _shorten(error, 200)))
                    raise ClusterUnreachable(f"connection broken while reading the answer: {error}") from error
                return response
            except MaxRetryError as error:
                console.error("{:30s}: cluster unreachable through the Kubernetes API, retries spent ({})".format(
                    "Experiment", _shorten(error.reason, 200)))
                raise ClusterUnreachable(str(error.reason)) from error
            finally:
                CALL_STATS.record_api(time.monotonic() - started)

        api_client.rest_client.request = request_with_timeout  # type: ignore[method-assign]
        return api_client

    def get_available_storage_types(self) -> list:
        """
        Return the SUT persistent-volume storage class names valid for the current cluster context.

        ``None`` and ``''`` (ephemeral / no PVC) and ``'ramdisk'`` (in-memory, handled specially by
        :meth:`~bexhoma.configurations.base.SutConfiguration.use_ramdisk`) are always valid,
        independent of the cluster. Any other value must be declared in the cluster configuration
        file under ``credentials.k8s.context.<name>.storage_classes``, since actual Kubernetes
        StorageClass names differ from cluster to cluster.

        :return: Valid values for ``--request-storage-type``.
        :rtype: list
        """
        return [None, '', 'ramdisk'] + list(self.storage_classes)

    def wait(self, sec, silent=False):
        """
        Sleep for ``sec`` seconds, optionally printing progress messages.

        :param sec: Number of seconds to wait.
        :param silent: If ``True``, suppress all output.
        """
        intervals = int(sec)
        if not silent:
            console.info(f"{'- waiting ' + str(sec) + 's -':30s}: ", end="")
        time.sleep(intervals)
        if not silent:
            console.info("done")

    def delete_deployment(self, deployment):
        """
        Delete a Kubernetes Deployment by name, with its ReplicaSets and Pods.

        :param deployment: Name of the Deployment to delete.
        """
        self.logger.debug('Kubernetes.delete_deployment()')
        result = self.api._call_api(
            'AppsV1Api->delete_namespaced_deployment',
            lambda: self.v1apps.delete_namespaced_deployment(
                name=deployment, namespace=self.namespace,
                body=kubernetes_client.V1DeleteOptions(propagation_policy='Background')),
            client='v1apps')
        if result is API_NOT_CALLED:
            self.exec.kubectl_checked('delete deployment ' + deployment, missing_ok=True)

    def delete_secrets(self, label_selector):
        """
        Delete all Secrets matching a label selector.

        :param label_selector: Label selector, e.g. ``experiment=123,component=tls``.
        """
        self.logger.debug(f'Kubernetes.delete_secrets({label_selector})')
        result = self.api._call_api(
            'CoreV1Api->delete_collection_namespaced_secret',
            lambda: self.v1core.delete_collection_namespaced_secret(
                namespace=self.namespace, label_selector=label_selector))
        if result is API_NOT_CALLED:
            self.exec.kubectl_checked('delete secret -l ' + label_selector, missing_ok=True)

    def delete_pod_disruption_budgets(self, label_selector):
        """
        Delete all PodDisruptionBudgets matching a label selector.

        :param label_selector: Label selector, e.g. ``app=bexhoma,component=worker,experiment=123``.
        """
        self.logger.debug(f'Kubernetes.delete_pod_disruption_budgets({label_selector})')
        result = self.api._call_api(
            'PolicyV1Api->delete_collection_namespaced_pod_disruption_budget',
            lambda: self.v1policy.delete_collection_namespaced_pod_disruption_budget(
                namespace=self.namespace, label_selector=label_selector),
            client='v1policy')
        if result is API_NOT_CALLED:
            self.exec.kubectl_checked('delete pdb -l ' + label_selector, missing_ok=True)

    def label_pod(self, pod, labels):
        """
        Set labels of a Pod, overwriting existing values.

        :param pod: Name of the Pod.
        :param labels: Label name to value; values are written as strings.
        :return: ``True`` if the labels were written, ``None`` otherwise.
        """
        return self._label_object('pod', pod, labels)

    def label_pvc(self, pvc, labels):
        """
        Set labels of a PersistentVolumeClaim, overwriting existing values.

        :param pvc: Name of the PVC.
        :param labels: Label name to value; values are written as strings.
        :return: ``True`` if the labels were written, ``None`` otherwise.
        """
        return self._label_object('pvc', pvc, labels)

    def _label_object(self, kind, name, labels):
        """
        Patch the labels of a Pod or PVC, like ``kubectl label --overwrite``.

        :param kind: ``pod`` or ``pvc``.
        :param name: Name of the object.
        :param labels: Label name to value.
        :return: ``True`` if the labels were written, ``None`` otherwise.
        """
        self.logger.debug(f'Kubernetes.label_{kind}({name}, {labels})')
        if not labels:
            return True
        body = {'metadata': {'labels': {key: str(value) for key, value in labels.items()}}}
        if kind == 'pod':
            api_name = 'CoreV1Api->patch_namespaced_pod'

            def call():
                return self.v1core.patch_namespaced_pod(name=name, namespace=self.namespace, body=body)
        else:
            api_name = 'CoreV1Api->patch_namespaced_persistent_volume_claim'

            def call():
                return self.v1core.patch_namespaced_persistent_volume_claim(
                    name=name, namespace=self.namespace, body=body)
        result = self.api._call_api(api_name, call, definitive=(400, 404, 422))
        if result is API_NOT_CALLED:
            if self.exec.kubectl(f'label {kind} {name} --overwrite {label_arguments(labels)}') is None:
                return None
            return True
        return None if result is None else True

    @bounded_api_retry
    def get_nodes(self, app='', nodegroup_type='', nodegroup_name=''):
        """
        Return node objects matching the given label selectors.

        :param app: ``app`` label value.  Defaults to ``self.appname``.
        :param nodegroup_type: ``type`` label value (e.g. ``sut``).
        :param nodegroup_name: ``name`` label value (e.g. ``sut_high_memory``).
        :return: List of Kubernetes node objects.
        """
        self.logger.debug('Kubernetes.get_nodes()')
        if not app:
            app = self.appname
        label = 'app=' + app
        if nodegroup_type:
            label += ',type=' + nodegroup_type
        if nodegroup_name:
            label += ',name=' + nodegroup_name
        try:
            api_response = self.v1core.list_node(label_selector=label)
            if api_response.items:
                return api_response.items
            else:
                return []
        except ApiException as e:
            self._retry_after_api_error("list_node for get_nodes", e, 'get_nodes')
            return self.get_nodes(
                app=app, nodegroup_type=nodegroup_type, nodegroup_name=nodegroup_name
            )

    def _report_api_error(self, name, error, action="new access token"):
        """
        Print one status line for a failed call to the cluster.

        The full exception (HTTP headers and body) goes to the debug log only.

        :param name: Called method, for the message.
        :param error: The exception, or a short text saying what failed.
        :param action: What happens next, e.g. a retry with a new access token.
        """
        if isinstance(error, str):
            detail = error
        else:
            status = getattr(error, 'status', None)
            reason = str(getattr(error, 'reason', None) or error).strip()
            reason = reason.splitlines()[0] if reason else type(error).__name__
            detail = f"{status} {reason}" if status else reason
        console.error("{:30s}: failure in connecting ({}) when calling {}, {}".format(
            "Experiment", detail, name, action))
        self.logger.debug(f"{name}: {error}")

    def _retry_after_api_error(self, name, error, handler):
        """
        Prepare a handler's next attempt after a failed API call, or give up.

        While the cluster is unreachable (status 0, :class:`ClusterUnreachable`)
        the handler keeps asking, so a run waits out a long outage (#986).
        Any other error (e.g. 401, 403, 500) is retried with a new access token
        for :data:`CLUSTER_OUTAGE_BUDGET_SECONDS` since the handler's first
        failure, or since the cluster was last unreachable; then it is raised,
        so the run ends with that error instead of hanging.

        :param name: Called API method, for messages.
        :param error: The ``ApiException``.
        :param handler: Name of the handler, decorated with
            :func:`bounded_api_retry`.
        :raises ApiException: ``error``, once the budget is spent.
        """
        deadlines = _api_retry_deadlines()
        now = time.monotonic()
        if getattr(error, 'status', None) == 0 or deadlines.get(handler) is None:
            deadlines[handler] = now + CLUSTER_OUTAGE_BUDGET_SECONDS
        elif now > deadlines[handler]:
            self._report_api_error(
                name, error, action=f"giving up after {CLUSTER_OUTAGE_BUDGET_SECONDS}s")
            raise error
        self._report_api_error(name, error)
        self.cluster_access()
        self.wait(2)

    @bounded_api_retry
    def delete_stateful_set(self, name):
        """
        Delete a StatefulSet by name.  A 404 (already gone) counts as success.

        :param name: Name of the StatefulSet to delete.
        """
        self.logger.debug(f'Kubernetes.delete_stateful_set({name})')
        body = kubernetes_client.V1DeleteOptions()
        try:
            self.v1apps.delete_namespaced_stateful_set(name, self.namespace, body=body)
        except ApiException as e:
            if e.status != 404:
                self._retry_after_api_error("delete_namespaced_stateful_set", e, 'delete_stateful_set')
                return self.delete_stateful_set(name=name)

    @bounded_api_retry
    def delete_pod(self, name):
        """
        Delete a Pod by name.  A 404 (already gone) is silently ignored.

        :param name: Name of the Pod to delete.
        """
        self.logger.debug(f'Kubernetes.delete_pod({name})')
        body = kubernetes_client.V1DeleteOptions()
        try:
            self.v1core.delete_namespaced_pod(name, self.namespace, body=body)
        except ApiException as e:
            if e.status != 404:
                self._retry_after_api_error("delete_namespaced_pod", e, 'delete_pod')
                return self.delete_pod(name=name)

    def delete_pvc(self, name):
        """
        Delete a PersistentVolumeClaim by name. A 404 (already gone) counts as success.

        :param name: Name of the PVC to delete.
        :return: ``True`` if deleted (or already gone), ``False`` on error.
        """
        self.logger.debug(f'Kubernetes.delete_pvc({name})')
        body = kubernetes_client.V1DeleteOptions()
        try:
            self.v1core.delete_namespaced_persistent_volume_claim(name, self.namespace, body=body)
            return True
        except ApiException as e:
            if e.status == 404:
                return True
            self._report_api_error("delete_namespaced_persistent_volume_claim", e)
            self.cluster_access()
            self.wait(2)
            return False

    def apply_secret(self, body):
        """
        Create a Secret, or replace it when one of that name exists.

        The Secret is sent through the API, not through a manifest file, so its
        keys never land in the result folder. A failed request is sent again with
        a new access token, :data:`SECRET_ATTEMPTS` times in all.

        :param body: Secret document (dict) with ``metadata.name``.
        :raises RuntimeError: The Secret could not be written; pods that mount it would never start.
        """
        name = body['metadata']['name']
        self.logger.debug(f'Kubernetes.apply_secret({name})')
        for attempt in range(1, SECRET_ATTEMPTS + 1):
            call = "create_namespaced_secret"
            try:
                try:
                    self.v1core.create_namespaced_secret(self.namespace, body)
                except ApiException as e:
                    if e.status != 409:
                        raise
                    call = "replace_namespaced_secret"
                    self.v1core.replace_namespaced_secret(name, self.namespace, body)
                return
            except ApiException as e:
                self._report_api_error(call, e)
                if attempt == SECRET_ATTEMPTS:
                    raise RuntimeError(
                        f"Secret {name} could not be written ({call}: {e.status} {e.reason})") from e
                self.cluster_access()
                self.wait(2)

    def delete_secret(self, name):
        """
        Delete a Secret by name. A 404 (already gone) counts as success.

        :param name: Name of the Secret to delete.
        :return: ``True`` if deleted (or already gone), ``False`` on error.
        """
        self.logger.debug(f'Kubernetes.delete_secret({name})')
        body = kubernetes_client.V1DeleteOptions()
        try:
            self.v1core.delete_namespaced_secret(name, self.namespace, body=body)
            return True
        except ApiException as e:
            if e.status == 404:
                return True
            self._report_api_error("delete_namespaced_secret", e)
            self.cluster_access()
            return False

    @bounded_api_retry
    def delete_service(self, name):
        """
        Delete a Service by name.  A 404 (already gone) counts as success.

        :param name: Name of the Service to delete.
        """
        self.logger.debug(f'Kubernetes.delete_service({name})')
        body = kubernetes_client.V1DeleteOptions()
        try:
            self.v1core.delete_namespaced_service(name, self.namespace, body=body)
        except ApiException as e:
            if e.status != 404:
                self._retry_after_api_error("delete_namespaced_service", e, 'delete_service')
                return self.delete_service(name=name)

    def create_object_from_file(self, filename_source):
        """
        Apply a Kubernetes manifest file via ``kubectl create``.

        The manifest is copied to the result folder first
        (:meth:`~bexhoma.cluster.archive.ClusterArchive.copy_manifest`), then applied.

        :param filename_source: Path to the source manifest template file.
        :return: Whether the object was created; a failure is recorded
            (see :meth:`~bexhoma.cluster.exec.ClusterExec.kubectl_checked`).
        :raises FileNotFoundError: The template does not exist.
        """
        if not os.path.isfile(filename_source):
            raise FileNotFoundError(f"Manifest not found: {filename_source}")
        filename_replaced = self.archive.copy_manifest(filename_source)
        created = self.exec.kubectl_checked('create -f ' + filename_replaced.as_posix())
        self.logger.debug(
            f"Copied manifest from {filename_source} to {filename_replaced.as_posix()}"
            + (" and run it" if created else ", but could not create it"))
        return created

    def check_dbms_connection(self, ip, port):
        """
        Test whether a TCP connection to ``ip:port`` can be established.

        Used to probe DBMS readiness before starting a benchmark.

        :param ip: Hostname or IP address to connect to.
        :param port: TCP port number.
        :return: ``True`` if the connection succeeded, ``False`` otherwise.
        """
        found = False
        s = socket.socket()
        s.settimeout(10)
        try:
            s.connect((ip, port))
            found = True
            console.info(f"Somebody is answering at {ip}:{port}")
        except Exception:
            console.info(f"Nobody is answering yet at {ip}:{port}")
        finally:
            s.close()
        return found


class AWS(Kubernetes):
    """
    AWS EKS extension of the Kubernetes cluster manager.

    Adds ``eksctl``-based nodegroup scaling and AWS-specific node label handling.
    """

    def __init__(
        self,
        clusterconfig='cluster.config',
        yamlfolder='k8s/',
        context=None,
        connect=True,
    ):
        """
        Construct a new :class:`AWS` cluster manager.

        :param clusterconfig: Path to the cluster configuration file.
        :param yamlfolder: Folder containing Kubernetes manifest templates.
        :param context: kubectl context name (also used as the EKS cluster name).
        :param connect: Whether to establish Kubernetes API access via :meth:`cluster_access`.
        """
        super().__init__(
            clusterconfig=clusterconfig,
            context=context,
            yamlfolder=yamlfolder,
            connect=connect,
        )
        # context doubles as the EKS cluster name for eksctl commands
        self.cluster = self.context

    def eksctl(self, command):
        """
        Run an ``eksctl`` command and return its stdout.

        A failure (exit code, timeout after :data:`EKSCTL_TIMEOUT_SECONDS`) is
        printed with eksctl's stderr and kept in :attr:`calls_failed`.

        :param command: eksctl subcommand string (without the ``eksctl`` prefix).
        :return: stdout of the eksctl command, or ``None`` on failure.
        """
        fullcommand = f'eksctl {command}'
        self.logger.debug(f'AWS.eksctl({fullcommand})')
        try:
            result = start_process(run_process, fullcommand, timeout=EKSCTL_TIMEOUT_SECONDS)
        except subprocess.TimeoutExpired:
            reason = f"timed out after {EKSCTL_TIMEOUT_SECONDS}s"
        else:
            if result.returncode == 0:
                return decode_output(result.stdout)
            reason = ' '.join(decode_output(result.stderr).split())[:200] or f"exit code {result.returncode}"
        console.error(f"{'Experiment':30s}: ERROR - eksctl {command} failed: {reason}")
        self.__dict__.setdefault('calls_failed', []).append(f"eksctl {command}: {reason}")
        return None

    @bounded_api_retry
    def get_nodes(self, app='', nodegroup_type='', nodegroup_name=''):
        """
        Return node objects matching the given selectors.

        Overrides :meth:`Kubernetes.get_nodes` to use the EKS-specific
        ``alpha.eksctl.io/nodegroup-name`` label instead of the generic ``name`` label.

        :param app: ``app`` label value.  Defaults to ``self.appname``.
        :param nodegroup_type: ``type`` label value.
        :param nodegroup_name: EKS nodegroup name (``alpha.eksctl.io/nodegroup-name``).
        :return: List of Kubernetes node objects.
        """
        self.logger.debug('AWS.get_nodes()')
        if not app:
            app = self.appname
        label = 'app=' + app
        if nodegroup_type:
            label += ',type=' + nodegroup_type
        if nodegroup_name:
            label += ',alpha.eksctl.io/nodegroup-name=' + nodegroup_name
        try:
            api_response = self.v1core.list_node(label_selector=label)
            if api_response.items:
                return api_response.items
            else:
                return []
        except ApiException as e:
            self._retry_after_api_error("list_node for get_nodes", e, 'get_nodes')
            return self.get_nodes(
                app=app, nodegroup_type=nodegroup_type, nodegroup_name=nodegroup_name
            )

    def scale_nodegroups(self, nodegroup_names, size=None):
        """
        Scale multiple EKS nodegroups.

        :param nodegroup_names: Dict mapping nodegroup name to default target size.
        :param size: If given, overrides the default size for every nodegroup.
        """
        console.info(f"AWS.scale_nodegroups({nodegroup_names}, {size})")
        for nodegroup_name, size_default in nodegroup_names.items():
            if size is not None:
                size_default = size
            self.scale_nodegroup(nodegroup_name, size_default)

    def scale_nodegroup(self, nodegroup_name, size):
        """
        Scale a single EKS nodegroup to the requested number of nodes.

        No-ops if the nodegroup is already at the target size.

        :param nodegroup_name: EKS nodegroup name.
        :param size: Desired number of nodes.
        :return: eksctl output, or ``None`` if already at the target size.
        """
        console.info(f"AWS.scale_nodegroup({nodegroup_name}, {size})")
        if not self.check_nodegroup(nodegroup_name=nodegroup_name, num_nodes_aux_planned=size):
            command = f"scale nodegroup --cluster={self.cluster} --nodes={size} --name={nodegroup_name}"
            return self.eksctl(command)

    def get_nodegroup_size(self, nodegroup_type='', nodegroup_name=''):
        """
        Return the current number of ready nodes in an EKS nodegroup.

        :param nodegroup_type: ``type`` label value.
        :param nodegroup_name: EKS nodegroup name.
        :return: Number of nodes currently in the nodegroup.
        """
        nodes = self.get_nodes(nodegroup_type=nodegroup_type, nodegroup_name=nodegroup_name)
        num_nodes = len(nodes)
        self.logger.debug(f'AWS.get_nodegroup_size({nodegroup_type},{nodegroup_name}) = {num_nodes}')
        return num_nodes

    def check_nodegroup(self, nodegroup_type='', nodegroup_name='', num_nodes_aux_planned=0):
        """
        Return whether a nodegroup is at the expected size.

        :param nodegroup_type: ``type`` label value.
        :param nodegroup_name: EKS nodegroup name.
        :param num_nodes_aux_planned: Expected node count.
        :return: ``True`` if actual count equals ``num_nodes_aux_planned``.
        """
        num_nodes_actual = self.get_nodegroup_size(
            nodegroup_type=nodegroup_type, nodegroup_name=nodegroup_name
        )
        self.logger.debug(f'AWS.check_nodegroup({nodegroup_type}, {nodegroup_name}, {num_nodes_aux_planned}) = {num_nodes_actual}')
        return num_nodes_aux_planned == num_nodes_actual

    def wait_for_nodegroups(self, nodegroup_names, size=None):
        """
        Block until all listed EKS nodegroups reach their target sizes.

        :param nodegroup_names: Dict mapping nodegroup name to default target size.
        :param size: If given, overrides the default size for every nodegroup.
        """
        console.info(f"AWS.wait_for_nodegroups({nodegroup_names})")
        for nodegroup_name, size_default in nodegroup_names.items():
            if size is not None:
                size_default = size
            self.wait_for_nodegroup(nodegroup_name=nodegroup_name, num_nodes_aux_planned=size_default)

    def wait_for_nodegroup(self, nodegroup_type='', nodegroup_name='', num_nodes_aux_planned=0):
        """
        Block until a single EKS nodegroup reaches the target size, polling every 30 s.

        :param nodegroup_type: ``type`` label value.
        :param nodegroup_name: EKS nodegroup name.
        :param num_nodes_aux_planned: Desired node count.
        :return: ``True`` once the nodegroup is at the target size.
        :raises RuntimeError: Not at the target size after :data:`NODEGROUP_TIMEOUT_SECONDS`.
        """
        started = time.monotonic()
        while not self.check_nodegroup(
            nodegroup_type=nodegroup_type,
            nodegroup_name=nodegroup_name,
            num_nodes_aux_planned=num_nodes_aux_planned,
        ):
            if time.monotonic() - started >= NODEGROUP_TIMEOUT_SECONDS:
                raise RuntimeError(
                    f"Nodegroup {nodegroup_type},{nodegroup_name} did not reach {num_nodes_aux_planned} nodes "
                    f"within {NODEGROUP_TIMEOUT_SECONDS}s")
            self.wait(30)
        console.info(f"Nodegroup {nodegroup_type},{nodegroup_name} ready")
        return True
