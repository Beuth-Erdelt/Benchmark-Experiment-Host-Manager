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
import re
import logging
import socket
import ast

from urllib3.exceptions import MaxRetryError, ProtocolError
from urllib3.util.retry import Retry

from . import ceph_storage
from .cluster.archive import ClusterArchive
from .cluster.components import ClusterComponents
from .cluster.exec import ClusterExec
from .cluster.jobs import ClusterJobs
from .cluster.process import CLUSTER_OUTAGE_BUDGET_SECONDS, _is_not_found, _shorten, decode_output, start_process
from .cluster.queue import ClusterQueue
from .cluster_calls import CALL_STATS, ThrottledTokenRefresh, _api_retry_deadlines, bounded_api_retry



#: Hard ceiling on one eksctl call, in seconds; scaling a nodegroup waits for the nodes.
EKSCTL_TIMEOUT_SECONDS = 1800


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


class ClusterUnreachable(ApiException):
    """The Kubernetes API could not be reached, after the client's own retries.

    urllib3 raises ``MaxRetryError`` once :data:`CLUSTER_API_RETRIES` are spent
    (an outage longer than about :data:`CLUSTER_OUTAGE_BUDGET_SECONDS`). That
    error is no ``ApiException``, so it went past every handler and ended the
    experiment (#986). As an ``ApiException`` with status 0 it reaches them: they
    get a new access token and ask again, so a run waits out a longer outage,
    and status 0 never matches the 404 or 409 a handler takes as an answer.
    Converted are ``MaxRetryError`` (urllib3 retries a request whose connection
    broke after sending only for idempotent methods) and a ``ProtocolError``
    while reading the answer of an idempotent method (GET, HEAD, PUT, DELETE,
    OPTIONS, TRACE, as urllib3's ``Retry.DEFAULT_ALLOWED_METHODS``), e.g. a
    connection reset in the middle of a pod list (1795897394). So asking again
    never applies a request twice.
    """

    def __init__(self, reason: str):
        super().__init__(status=0, reason=f"cluster unreachable: {reason}")


#: Returned by :meth:`Kubernetes._call_api` when a request could not be
#: answered through the API (no client, or the API keeps failing): the caller
#: then asks kubectl as before.
API_NOT_CALLED = object()

#: Returned by :meth:`Kubernetes._read_pod` when the Pod could not be read
#: through the API; the same sentinel as :data:`API_NOT_CALLED`.
POD_NOT_READ = API_NOT_CALLED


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

    Provides Kubernetes API wrappers (pod/service/PVC queries and deletions). Its
    parts are components: :attr:`archive` (descriptions, logs and manifests),
    :attr:`queue` (Redis), :attr:`jobs` (jobs of the experiments), :attr:`components`
    (dashboard, message queue, monitoring, directories, stopping the parts of an
    experiment) and :attr:`exec` (kubectl, commands in pods, uploads and downloads). The state of an experiment (workload, query file,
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
        self.v1core = None
        self.v1apps = None
        self.v1batches = None
        self.v1storage = None
        # Ceph monitoring lookups, cached per run (see get_storage_class_info()
        # and get_ceph_metrics_support())
        self._storage_class_info = {}
        self._ceph_metrics_support = {}

        # Context metadata defaults; overwritten below if a context is found
        self.yamlfolder = yamlfolder
        self.contextdata = {}
        self.host = 'localhost'
        # Local base port for port-forwards to the SUT (the remote port is the service's port-dbms)
        self.port = 9091
        self.storage_classes = []

        # The given context, otherwise the current one of the kubeconfig
        if context is None:
            try:
                context = kubernetes_config.list_kube_config_contexts()[1]['name']
            except (kubernetes_config.ConfigException, OSError) as e:
                print(f"WARN: No current Kubernetes context found in kubeconfig: {e}")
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
        if connect:
            self.cluster_access()

    def _read_context_config(self, context):
        """
        Read the settings of a context from ``credentials.k8s`` in ``cluster.config``.

        Sets ``contextdata``, ``port``, ``namespace``, ``appname`` and
        ``storage_classes``. Missing entries keep their defaults and print a
        warning naming what is missing.

        :param context: kubectl context name.
        """
        config_k8s = self.config.get('credentials', {}).get('k8s', {})
        contexts = config_k8s.get('context', {})
        if context not in contexts:
            print(f"WARN: Kubernetes context {context} not found in {self.clusterconfig} "
                  f"(credentials.k8s.context has: {', '.join(contexts) or 'none'})")
            return
        self.contextdata = contexts[context]
        for key in ('port', 'namespace'):
            if key not in self.contextdata:
                print(f"WARN: Kubernetes context {context} in {self.clusterconfig} has no '{key}'")
        self.port = self.contextdata.get('port', self.port)
        self.namespace = self.contextdata.get('namespace', self.namespace)
        self.appname = config_k8s.get('appname', self.appname)
        self.storage_classes = self.contextdata.get('storage_classes', [])

    def cluster_access(self):
        """
        Initialise Kubernetes API clients using the configured context.

        Sets ``self.v1core``, ``self.v1apps``, ``self.v1batches`` and
        ``self.v1storage``. Prints a warning if the cluster cannot be reached.
        """
        self.logger.debug(f'Kubernetes.cluster_access({self.context})')
        try:
            kubernetes_config.load_kube_config(context=self.context)
            self.v1core = kubernetes_client.CoreV1Api(api_client=self._new_api_client())
            self.v1apps = kubernetes_client.AppsV1Api(api_client=self._new_api_client())
            self.v1batches = kubernetes_client.BatchV1Api(api_client=self._new_api_client())
            self.v1storage = kubernetes_client.StorageV1Api(api_client=self._new_api_client())
            # exec swaps the request method of its client while it runs, so it
            # gets clients of its own, one per exec at a time (see _take_exec_client())
            self.v1exec = kubernetes_client.CoreV1Api(api_client=self._new_api_client())
        except Exception:
            print("WARN: Could not connect to Kubernetes")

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
        configuration = kubernetes_client.Configuration()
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
        request = api_client.rest_client.request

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
                    print("{:30s}: cluster connection broken while reading the answer of {} ({})".format(
                        "Experiment", method, _shorten(error, 200)))
                    raise ClusterUnreachable(f"connection broken while reading the answer: {error}") from error
                return response
            except MaxRetryError as error:
                print("{:30s}: cluster unreachable through the Kubernetes API, retries spent ({})".format(
                    "Experiment", _shorten(error.reason, 200)))
                raise ClusterUnreachable(str(error.reason)) from error
            finally:
                CALL_STATS.record_api(time.monotonic() - started)

        api_client.rest_client.request = request_with_timeout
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
            print(f"{'- waiting ' + str(sec) + 's -':30s}: ", end="", flush=True)
        time.sleep(intervals)
        if not silent:
            print("done")

    def delete_deployment(self, deployment):
        """
        Delete a Kubernetes Deployment by name, with its ReplicaSets and Pods.

        :param deployment: Name of the Deployment to delete.
        """
        self.logger.debug('Kubernetes.delete_deployment()')
        result = self._call_api(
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
        result = self._call_api(
            'CoreV1Api->delete_collection_namespaced_secret',
            lambda: self.v1core.delete_collection_namespaced_secret(
                namespace=self.namespace, label_selector=label_selector))
        if result is API_NOT_CALLED:
            self.exec.kubectl_checked('delete secret -l ' + label_selector, missing_ok=True)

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
        result = self._call_api(api_name, call, definitive=(400, 404, 422))
        if result is API_NOT_CALLED:
            if self.exec.kubectl(f'label {kind} {name} --overwrite {label_arguments(labels)}') is None:
                return None
            return True
        return None if result is None else True

    @bounded_api_retry
    def get_deployments(self, app='', component='', experiment='', configuration=''):
        """
        Return names of Deployments matching the given label selectors.

        :param app: ``app`` label value.  Defaults to ``self.appname``.
        :param component: ``component`` label value (e.g. ``sut``, ``monitoring``).
        :param experiment: ``experiment`` label value (experiment code).
        :param configuration: ``configuration`` label value (DBMS config name).
        :return: List of Deployment names.
        """
        if not app:
            app = self.appname
        label = 'app=' + app
        if component:
            label += ',component=' + component
        if experiment:
            label += ',experiment=' + experiment
        if configuration:
            label += ',configuration=' + configuration
        self.logger.debug(f'Kubernetes.get_deployments({label})')
        try:
            api_response = self.v1apps.list_namespaced_deployment(self.namespace, label_selector=label)
            if api_response.items:
                return [p.metadata.name for p in api_response.items]
            else:
                return []
        except ApiException as e:
            self._retry_after_api_error("list_namespaced_deployment", e, 'get_deployments')
            return self.get_deployments(app=app, component=component, experiment=experiment, configuration=configuration)

    @bounded_api_retry
    def get_pods(self, app='', component='', experiment='', configuration='', dbms='', status=''):
        """
        Return names of Pods matching the given label selectors and optional phase.

        :param app: ``app`` label value.  Defaults to ``self.appname``.
        :param component: ``component`` label value.
        :param experiment: ``experiment`` label value.
        :param configuration: ``configuration`` label value.
        :param dbms: ``dbms`` label value (DBMS type, e.g. ``MonetDB``).
        :param status: Pod phase to filter by (e.g. ``Running``, ``Succeeded``).
        :return: List of Pod names.
        """
        self.logger.debug('Kubernetes.get_pods()')
        if not app:
            app = self.appname
        label = 'app=' + app
        if component:
            label += ',component=' + component
        if experiment:
            label += ',experiment=' + experiment
        if configuration:
            label += ',configuration=' + configuration
        if dbms:
            label += ',dbms=' + dbms
        field_selector = 'status.phase=' + status if status else ''
        self.logger.debug(f'get_pods label({label})')
        try:
            api_response = self.v1core.list_namespaced_pod(
                self.namespace, label_selector=label, field_selector=field_selector
            )
            if api_response.items:
                return [p.metadata.name for p in api_response.items]
            else:
                return []
        except ApiException as e:
            self._retry_after_api_error("list_namespaced_pod for get_pods", e, 'get_pods')
            return self.get_pods(
                app=app, component=component, experiment=experiment,
                configuration=configuration, dbms=dbms, status=status
            )

    @bounded_api_retry
    def get_stateful_sets(self, app='', component='', experiment='', configuration=''):
        """
        Return names of StatefulSets matching the given label selectors.

        :param app: ``app`` label value.  Defaults to ``self.appname``.
        :param component: ``component`` label value.
        :param experiment: ``experiment`` label value.
        :param configuration: ``configuration`` label value.
        :return: List of StatefulSet names.
        """
        self.logger.debug('Kubernetes.get_stateful_sets()')
        if not app:
            app = self.appname
        label = 'app=' + app
        if component:
            label += ',component=' + component
        if experiment:
            label += ',experiment=' + experiment
        if configuration:
            label += ',configuration=' + configuration
        self.logger.debug('get_stateful_sets' + label)
        try:
            api_response = self.v1apps.list_namespaced_stateful_set(self.namespace, label_selector=label)
            if api_response.items:
                return [p.metadata.name for p in api_response.items]
            else:
                return []
        except ApiException as e:
            self._retry_after_api_error("list_namespaced_stateful_set", e, 'get_stateful_sets')
            return self.get_stateful_sets(
                app=app, component=component, experiment=experiment, configuration=configuration
            )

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
        print("{:30s}: failure in connecting ({}) when calling {}, {}".format(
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


    def _call_api(self, name, call, client='v1core', definitive=(404,), attempts=3):
        """
        Send one request through the Kubernetes API; the caller falls back to kubectl.

        An API error is retried with a new access token. A status in
        ``definitive`` is the answer itself (e.g. 404: the object does not
        exist), on which kubectl would fail as well.

        :param name: API method, for messages.
        :param call: Function without arguments that sends the request; it
            looks the client up when called, so a retry uses the new one.
        :param client: Attribute holding the API client the request needs.
        :param definitive: HTTP statuses returned as ``None`` without a retry.
        :param attempts: API errors tolerated before giving up.
        :return: The reply; ``None`` for a status in ``definitive``;
            :data:`API_NOT_CALLED` if there is no API client or the API keeps
            failing, so the caller falls back to kubectl.
        """
        if getattr(self, client, None) is None:
            return API_NOT_CALLED
        try:
            return call()
        except ClusterUnreachable as e:
            # the client's retries are spent; kubectl waits for the cluster to come back
            self._report_api_error(name, e, action="falling back to kubectl")
            return API_NOT_CALLED
        except ApiException as e:
            if e.status in definitive:
                return None
            if attempts <= 1:
                self._report_api_error(name, e, action="falling back to kubectl")
                return API_NOT_CALLED
            self._report_api_error(name, e)
        except Exception as e:
            # a connection error the client's own retries did not overcome;
            # kubectl waits for the cluster to come back
            self._report_api_error(name, e, action="falling back to kubectl")
            return API_NOT_CALLED
        self.cluster_access()
        self.wait(2)
        return self._call_api(name, call, client=client, definitive=definitive, attempts=attempts - 1)

    def _read_pod(self, pod, attempts=3):
        """
        Read one Pod through the API.

        :param pod: Name of the Pod.
        :param attempts: API errors (other than 404) tolerated before giving up.
        :return: The ``V1Pod``; ``None`` if the Pod does not exist;
            :data:`POD_NOT_READ` if there is no API client or the API keeps
            failing, so the caller falls back to kubectl.
        """
        if not pod:
            return POD_NOT_READ
        return self._call_api(
            'CoreV1Api->read_namespaced_pod',
            lambda: self.v1core.read_namespaced_pod(name=pod, namespace=self.namespace),
            attempts=attempts)

    def get_pod_uid(self, pod) -> str:
        """
        Return the UID of a named Pod.

        A Pod that Kubernetes replaces (evicted, rescheduled) gets a new UID,
        also a StatefulSet Pod that keeps its name.

        :param pod: Name of the Pod.
        :return: The UID, or ``''`` if the Pod does not exist or cannot be read.
        :rtype: str
        """
        pod_object = self._read_pod(pod)
        if pod_object is None:
            return ''
        if pod_object is not POD_NOT_READ:
            return pod_object.metadata.uid or ''
        result = self.exec.kubectl(f'get pod {pod} -o jsonpath="{{.metadata.uid}}"')
        return (result or '').strip().strip('"')

    @bounded_api_retry
    def get_pod_status(self, pod, app=''):
        """
        Return the phase of a named Pod.

        Reads the Pod itself; a Pod without the ``app`` label ``app`` counts
        as not found, as when all Pods of ``app`` were listed.

        :param pod: Pod name to look up.
        :param app: ``app`` label value.  Defaults to ``self.appname``.
        :return: Phase string (e.g. ``Running``, ``Succeeded``) or ``""`` if not found.
        """
        self.logger.debug('Kubernetes.get_pod_status()')
        if not app:
            app = self.appname
        pod_object = self._read_pod(pod)
        if pod_object is None:
            return ""
        if pod_object is not POD_NOT_READ:
            if (pod_object.metadata.labels or {}).get('app') != app:
                return ""
            return pod_object.status.phase or ""
        try:
            api_response = self.v1core.list_namespaced_pod(self.namespace, label_selector='app=' + app)
            if api_response.items:
                for item in api_response.items:
                    if item.metadata.name == pod:
                        return item.status.phase
                return ""
            else:
                return ""
        except ApiException as e:
            self._retry_after_api_error("list_namespaced_pod for get_pod_status", e, 'get_pod_status')
            return self.get_pod_status(pod=pod, app=app)

    @bounded_api_retry
    def is_pod_ready(self, pod):
        """
        Return whether a Pod's ``Ready`` condition is ``True``.

        :param pod: Name of the Pod to check.
        :return: ``True`` if the Pod is ready, ``False`` otherwise.
        """
        self.logger.debug('Kubernetes.is_pod_ready()')
        try:
            api_response = self.v1core.read_namespaced_pod(name=pod, namespace=self.namespace)
            for condition in api_response.status.conditions:
                if condition.type == "Ready":
                    return condition.status == "True"
            return False
        except ApiException as e:
            self._retry_after_api_error("read_namespaced_pod for is_pod_ready", e, 'is_pod_ready')
            return self.is_pod_ready(pod=pod)

    @bounded_api_retry
    def get_pods_labels(self, app='', component='', experiment='', configuration=''):
        """
        Return a dict mapping Pod name to label dict for Pods matching the given selectors.

        :param app: ``app`` label value.  Defaults to ``self.appname``.
        :param component: ``component`` label value.
        :param experiment: ``experiment`` label value.
        :param configuration: ``configuration`` label value.
        :return: Dict ``{pod_name: labels_dict}``.
        """
        self.logger.debug('Kubernetes.get_pods_labels()')
        if not app:
            app = self.appname
        label = 'app=' + app
        if component:
            label += ',component=' + component
        if experiment:
            label += ',experiment=' + experiment
        if configuration:
            label += ',configuration=' + configuration
        pod_labels = {}
        try:
            api_response = self.v1core.list_namespaced_pod(self.namespace, label_selector=label)
            if api_response.items:
                for item in api_response.items:
                    pod_labels[item.metadata.name] = item.metadata.labels
            return pod_labels
        except ApiException as e:
            self._retry_after_api_error("list_namespaced_pod for get_pods_labels", e, 'get_pods_labels')
            return self.get_pods_labels(
                app=app, component=component, experiment=experiment, configuration=configuration
            )

    @bounded_api_retry
    def get_services(self, app='', component='', experiment='', configuration=''):
        """
        Return names of Services matching the given label selectors.

        :param app: ``app`` label value.  Defaults to ``self.appname``.
        :param component: ``component`` label value.
        :param experiment: ``experiment`` label value.
        :param configuration: ``configuration`` label value.
        :return: List of Service names.
        """
        self.logger.debug('Kubernetes.get_services()')
        if not app:
            app = self.appname
        label = 'app=' + app
        if component:
            label += ',component=' + component
        if experiment:
            label += ',experiment=' + experiment
        if configuration:
            label += ',configuration=' + configuration
        self.logger.debug(f'get_services({label})')
        try:
            api_response = self.v1core.list_namespaced_service(self.namespace, label_selector=label)
            if api_response.items:
                return [p.metadata.name for p in api_response.items]
            else:
                return []
        except ApiException as e:
            self._retry_after_api_error("list_namespaced_service", e, 'get_services')
            return self.get_services(
                app=app, component=component, experiment=experiment, configuration=configuration
            )

    @bounded_api_retry
    def get_ports_of_service(self, app='', component='', experiment='', configuration=''):
        """
        Return the port numbers exposed by the first Service matching the given selectors.

        :param app: ``app`` label value.  Defaults to ``self.appname``.
        :param component: ``component`` label value.
        :param experiment: ``experiment`` label value.
        :param configuration: ``configuration`` label value.
        :return: List of port number strings from the first matched Service.
        """
        self.logger.debug('Kubernetes.get_ports_of_service()')
        if not app:
            app = self.appname
        label = 'app=' + app
        if component:
            label += ',component=' + component
        if experiment:
            label += ',experiment=' + experiment
        if configuration:
            label += ',configuration=' + configuration
        self.logger.debug('get_ports_of_service' + label)
        try:
            api_response = self.v1core.list_namespaced_service(self.namespace, label_selector=label)
            if api_response.items:
                return [str(p.port) for p in api_response.items[0].spec.ports]
            else:
                return []
        except ApiException as e:
            self._retry_after_api_error("list_namespaced_service", e, 'get_ports_of_service')
            return self.get_ports_of_service(
                app=app, component=component, experiment=experiment, configuration=configuration
            )

    @bounded_api_retry
    def get_pvc(self, app='', component='', experiment='', configuration='', pvc=''):
        """
        Return names of PersistentVolumeClaims matching the given selectors.

        If ``pvc`` is provided, only the entry with that exact name is returned.

        :param app: ``app`` label value.  Defaults to ``self.appname``.
        :param component: ``component`` label value.
        :param experiment: ``experiment`` label value.
        :param configuration: ``configuration`` label value.
        :param pvc: Optional PVC name to filter by.
        :return: List of PVC names.
        """
        self.logger.debug('Kubernetes.get_pvc()')
        if not app:
            app = self.appname
        label = 'app=' + app
        if component:
            label += ',component=' + component
        if experiment:
            label += ',experiment=' + experiment
        if configuration:
            label += ',configuration=' + configuration
        self.logger.debug(f'get_pvc({label})')
        try:
            api_response = self.v1core.list_namespaced_persistent_volume_claim(
                self.namespace, label_selector=label
            )
            if pvc:
                return [p.metadata.name for p in api_response.items if p.metadata.name == pvc]
            else:
                return [p.metadata.name for p in api_response.items]
        except ApiException as e:
            self._retry_after_api_error("list_namespaced_persistent_volume_claim", e, 'get_pvc')
            return self.get_pvc(
                app=app, component=component, experiment=experiment, configuration=configuration
            )

    @bounded_api_retry
    def pvc_exists(self, name):
        """
        Return whether a PVC with the given name exists in the namespace.

        :param name: Name of the PVC to check.
        :return: ``True`` if the PVC exists, ``False`` if not found (HTTP 404).
        """
        self.logger.debug('Kubernetes.pvc_exists()')
        try:
            self.v1core.read_namespaced_persistent_volume_claim(
                namespace=self.namespace, name=name
            )
            return True
        except ApiException as e:
            if e.status == 404:
                return False
            else:
                self._retry_after_api_error("read_namespaced_persistent_volume_claim", e, 'pvc_exists')
                return self.pvc_exists(name=name)

    def get_pvc_by_selector(self, label_selector):
        """
        Return names of PersistentVolumeClaims matching a raw label selector.

        Unlike :meth:`get_pvc` the selector is not bound to bexhoma's labels, so
        PVCs created by others (e.g. a Helm chart's ``app=yb-tserver``) are found.
        Never raises: an API error gives an empty list.

        :param label_selector: Kubernetes label selector, e.g. ``app=yb-tserver``.
        :return: List of PVC names.
        """
        self.logger.debug(f'Kubernetes.get_pvc_by_selector({label_selector})')
        try:
            api_response = self.v1core.list_namespaced_persistent_volume_claim(
                self.namespace, label_selector=label_selector)
            return [p.metadata.name for p in api_response.items]
        except Exception as e:
            print(f"WARN: could not list PVCs with selector {label_selector} ({getattr(e, 'status', e)})")
            return []

    @bounded_api_retry
    def get_pvc_storage_class(self, name):
        """
        Return the storage class a PVC was provisioned on.

        :param name: Name of the PVC.
        :return: Its ``spec.storageClassName``, or ``None`` if the PVC does not
            exist (HTTP 404) or names no class.
        """
        self.logger.debug('Kubernetes.get_pvc_storage_class()')
        try:
            pvc = self.v1core.read_namespaced_persistent_volume_claim(
                namespace=self.namespace, name=name
            )
            return pvc.spec.storage_class_name
        except ApiException as e:
            if e.status == 404:
                return None
            self._retry_after_api_error("read_namespaced_persistent_volume_claim", e, 'get_pvc_storage_class')
            return self.get_pvc_storage_class(name=name)

    def get_storage_class_info(self, name):
        """
        Return a StorageClass's provisioner and, for Ceph CSI, its pool.

        Used to fill the ``{pool}`` monitoring placeholder. Never raises and
        never retries: any API error (missing class, no permission) is a
        warning and an empty result, so monitoring is switched off instead of
        failing the run. Cached per class.

        :param name: StorageClass name.
        :return: ``{'provisioner', 'pool', 'kind'}`` (``kind`` is ``'rbd'``,
            ``'cephfs'`` or ``''``), or ``{}`` when the class cannot be read.
        :rtype: dict
        """
        self.logger.debug('Kubernetes.get_storage_class_info()')
        if not name:
            return {}
        if name in self._storage_class_info:
            return self._storage_class_info[name]
        info = {}
        try:
            if self.v1storage is None:
                self.v1storage = kubernetes_client.StorageV1Api(api_client=self._new_api_client())
            storage_class = self.v1storage.read_storage_class(name=name)
            pool, kind = ceph_storage.ceph_pool_of(storage_class.provisioner, storage_class.parameters)
            info = {'provisioner': storage_class.provisioner or '', 'pool': pool, 'kind': kind}
        except Exception as e:
            status = getattr(e, 'status', None)
            print(f"WARN: could not read StorageClass {name} for storage monitoring "
                  f"({status if status is not None else e})")
        self._storage_class_info[name] = info
        return info

    def get_pvc_rbd_image(self, name):
        """
        Return the Ceph RBD image behind a PVC.

        Follows PVC ``spec.volumeName`` to the PV's
        ``spec.csi.volumeAttributes.imageName``. Never raises: an unbound PVC,
        a PV that is not CSI, a missing ``imageName`` (e.g. CephFS) or an API
        error give ``None``.

        :param name: PVC name in the current namespace.
        :return: Image name (``csi-vol-<uuid>``), or ``None``.
        :rtype: str or None
        """
        self.logger.debug('Kubernetes.get_pvc_rbd_image()')
        try:
            pvc = self.v1core.read_namespaced_persistent_volume_claim(namespace=self.namespace, name=name)
            volume_name = pvc.spec.volume_name
            if not volume_name:
                return None
            pv = self.v1core.read_persistent_volume(name=volume_name)
        except Exception as e:
            status = getattr(e, 'status', None)
            print(f"WARN: could not read the volume of PVC {name} for storage monitoring "
                  f"({status if status is not None else e})")
            return None
        csi = pv.spec.csi if pv.spec is not None else None
        image = (csi.volume_attributes or {}).get('imageName') if csi is not None else None
        return image if ceph_storage.is_valid_image_name(image) else None

    def get_ceph_metrics_support(self, pool):
        """
        Check once per pool whether Prometheus has the pool's Ceph metrics.

        Two instant queries through the dashboard pod: does the Ceph exporter
        report the pool (``ceph_pool_metadata``), and does it keep per-image
        RBD statistics for it (``ceph_rbd_write_bytes``)? A cluster without
        Ceph metrics thereby switches the Ceph monitoring metrics off instead
        of logging them as missing. Cached per pool.

        :param pool: Ceph pool name.
        :return: ``{'pool_metrics': bool, 'volume_metrics': bool}``, or ``None``
            when Prometheus could not be asked.
        :rtype: dict or None
        """
        self.logger.debug('Kubernetes.get_ceph_metrics_support()')
        if pool in self._ceph_metrics_support:
            return self._ceph_metrics_support[pool]
        # reuses environment.yml's Prometheus access (curl in the dashboard pod)
        from bexhoma import environment
        support = None
        url = environment._prometheus_url(self)
        pod = self.components.get_dashboard_pod_name() if url else ''
        if url and pod:
            try:
                pools = environment._query_prometheus(self, pod, url, ceph_storage.promql_pool_check([pool]))
                volumes = environment._query_prometheus(self, pod, url, ceph_storage.promql_volume_check([pool]))
                support = {
                    'pool_metrics': any(series.get('metric', {}).get('name') == pool for series in pools),
                    'volume_metrics': any(series.get('metric', {}).get('pool') == pool for series in volumes),
                }
            except Exception as e:
                print(f"WARN: could not check Ceph metrics of pool {pool} in Prometheus ({e})")
        self._ceph_metrics_support[pool] = support
        return support

    @bounded_api_retry
    def get_pvc_labels(self, app='', component='', experiment='', configuration='', pvc=''):
        """
        Return label dicts of PVCs matching the given selectors.

        :param app: ``app`` label value.  Defaults to ``self.appname``.
        :param component: ``component`` label value.
        :param experiment: ``experiment`` label value.
        :param configuration: ``configuration`` label value.
        :param pvc: Optional PVC name to filter by.
        :return: List of label dicts.
        """
        self.logger.debug('Kubernetes.get_pvc_labels()')
        if not app:
            app = self.appname
        label = 'app=' + app
        if component:
            label += ',component=' + component
        if experiment:
            label += ',experiment=' + experiment
        if configuration:
            label += ',configuration=' + configuration
        self.logger.debug('get_pvc' + label)
        try:
            api_response = self.v1core.list_namespaced_persistent_volume_claim(
                self.namespace, label_selector=label
            )
            if api_response.items:
                if pvc:
                    return [p.metadata.labels for p in api_response.items if p.metadata.name == pvc]
                else:
                    return [p.metadata.labels for p in api_response.items]
            else:
                return []
        except ApiException as e:
            self._retry_after_api_error("list_namespaced_persistent_volume_claim", e, 'get_pvc_labels')
            return self.get_pvc_labels(
                app=app, component=component, experiment=experiment,
                configuration=configuration, pvc=pvc
            )

    @bounded_api_retry
    def get_pvc_specs(self, app='', component='', experiment='', configuration='', pvc=''):
        """
        Return spec objects of PVCs matching the given selectors.

        :param app: ``app`` label value.  Defaults to ``self.appname``.
        :param component: ``component`` label value.
        :param experiment: ``experiment`` label value.
        :param configuration: ``configuration`` label value.
        :param pvc: Optional PVC name to filter by.
        :return: List of PVC spec objects.
        """
        self.logger.debug('Kubernetes.get_pvc_specs()')
        if not app:
            app = self.appname
        label = 'app=' + app
        if component:
            label += ',component=' + component
        if experiment:
            label += ',experiment=' + experiment
        if configuration:
            label += ',configuration=' + configuration
        self.logger.debug('get_pvc' + label)
        try:
            api_response = self.v1core.list_namespaced_persistent_volume_claim(
                self.namespace, label_selector=label
            )
            if api_response.items:
                if pvc:
                    return [p.spec for p in api_response.items if p.metadata.name == pvc]
                else:
                    return [p.spec for p in api_response.items]
            else:
                return []
        except ApiException as e:
            self._retry_after_api_error("list_namespaced_persistent_volume_claim", e, 'get_pvc_specs')
            return self.get_pvc_specs(
                app=app, component=component, experiment=experiment,
                configuration=configuration, pvc=pvc
            )

    @bounded_api_retry
    def get_pvc_status(self, app='', component='', experiment='', configuration='', pvc=''):
        """
        Return status objects of PVCs matching the given selectors.

        When ``pvc`` is given, returns the ``status`` of the matching PVC;
        otherwise returns the ``spec`` of all matched PVCs.

        :param app: ``app`` label value.  Defaults to ``self.appname``.
        :param component: ``component`` label value.
        :param experiment: ``experiment`` label value.
        :param configuration: ``configuration`` label value.
        :param pvc: Optional PVC name to filter by (returns ``status`` for match).
        :return: List of PVC status or spec objects.
        """
        self.logger.debug('Kubernetes.get_pvc_status()')
        if not app:
            app = self.appname
        label = 'app=' + app
        if component:
            label += ',component=' + component
        if experiment:
            label += ',experiment=' + experiment
        if configuration:
            label += ',configuration=' + configuration
        self.logger.debug('get_pvc' + label)
        try:
            api_response = self.v1core.list_namespaced_persistent_volume_claim(
                self.namespace, label_selector=label
            )
            if api_response.items:
                if pvc:
                    return [p.status for p in api_response.items if p.metadata.name == pvc]
                else:
                    return [p.spec for p in api_response.items]
            else:
                return []
        except ApiException as e:
            self._retry_after_api_error("list_namespaced_persistent_volume_claim", e, 'get_pvc_status')
            return self.get_pvc_status(
                app=app, component=component, experiment=experiment,
                configuration=configuration, pvc=pvc
            )

    # Bulk resource fetch: each method below issues exactly one API call and
    # returns the full objects (metadata, spec and status together), so that
    # callers needing many pods/PVCs/etc. can filter and read them in memory
    # instead of issuing one ``get_*``/``get_*_status`` round-trip each.
    def _build_label_selector(self, app: str = '', component: str = '', experiment: str = '', configuration: str = '') -> str:
        """
        Build a Kubernetes label selector string from app/component/experiment/configuration.

        :param app: ``app`` label value.
        :type app: str
        :param component: ``component`` label value.
        :type component: str
        :param experiment: ``experiment`` label value.
        :type experiment: str
        :param configuration: ``configuration`` label value.
        :type configuration: str
        :return: Comma-separated label selector string.
        :rtype: str
        """
        label = 'app=' + app
        if component:
            label += ',component=' + component
        if experiment:
            label += ',experiment=' + experiment
        if configuration:
            label += ',configuration=' + configuration
        return label

    @bounded_api_retry
    def list_pods_full(self, app: str = '', component: str = '', experiment: str = '', configuration: str = '') -> list:
        """
        Return full Pod objects matching the given label selectors in a single API call.

        :param app: ``app`` label value.  Defaults to ``self.appname``.
        :type app: str
        :param component: ``component`` label value.
        :type component: str
        :param experiment: ``experiment`` label value.
        :type experiment: str
        :param configuration: ``configuration`` label value.
        :type configuration: str
        :return: List of ``kubernetes.client.V1Pod`` objects.
        :rtype: list
        """
        if not app:
            app = self.appname
        label = self._build_label_selector(app=app, component=component, experiment=experiment, configuration=configuration)
        self.logger.debug(f'Kubernetes.list_pods_full({label})')
        try:
            api_response = self.v1core.list_namespaced_pod(self.namespace, label_selector=label)
            return api_response.items
        except ApiException as e:
            self._retry_after_api_error("list_namespaced_pod for list_pods_full", e, 'list_pods_full')
            return self.list_pods_full(app=app, component=component, experiment=experiment, configuration=configuration)

    @bounded_api_retry
    def list_pvcs_full(self, app: str = '', component: str = '', experiment: str = '', configuration: str = '') -> list:
        """
        Return full PersistentVolumeClaim objects matching the given label selectors in a single API call.

        :param app: ``app`` label value.  Defaults to ``self.appname``.
        :type app: str
        :param component: ``component`` label value.
        :type component: str
        :param experiment: ``experiment`` label value.
        :type experiment: str
        :param configuration: ``configuration`` label value.
        :type configuration: str
        :return: List of ``kubernetes.client.V1PersistentVolumeClaim`` objects.
        :rtype: list
        """
        if not app:
            app = self.appname
        label = self._build_label_selector(app=app, component=component, experiment=experiment, configuration=configuration)
        self.logger.debug(f'Kubernetes.list_pvcs_full({label})')
        try:
            api_response = self.v1core.list_namespaced_persistent_volume_claim(self.namespace, label_selector=label)
            return api_response.items
        except ApiException as e:
            self._retry_after_api_error("list_namespaced_persistent_volume_claim for list_pvcs_full", e, 'list_pvcs_full')
            return self.list_pvcs_full(app=app, component=component, experiment=experiment, configuration=configuration)

    @bounded_api_retry
    def list_deployments_full(self, app: str = '', component: str = '', experiment: str = '', configuration: str = '') -> list:
        """
        Return full Deployment objects matching the given label selectors in a single API call.

        :param app: ``app`` label value.  Defaults to ``self.appname``.
        :type app: str
        :param component: ``component`` label value.
        :type component: str
        :param experiment: ``experiment`` label value.
        :type experiment: str
        :param configuration: ``configuration`` label value.
        :type configuration: str
        :return: List of ``kubernetes.client.V1Deployment`` objects.
        :rtype: list
        """
        if not app:
            app = self.appname
        label = self._build_label_selector(app=app, component=component, experiment=experiment, configuration=configuration)
        self.logger.debug(f'Kubernetes.list_deployments_full({label})')
        try:
            api_response = self.v1apps.list_namespaced_deployment(self.namespace, label_selector=label)
            return api_response.items
        except ApiException as e:
            self._retry_after_api_error("list_namespaced_deployment for list_deployments_full", e, 'list_deployments_full')
            return self.list_deployments_full(app=app, component=component, experiment=experiment, configuration=configuration)

    @bounded_api_retry
    def list_stateful_sets_full(self, app: str = '', component: str = '', experiment: str = '', configuration: str = '') -> list:
        """
        Return full StatefulSet objects matching the given label selectors in a single API call.

        :param app: ``app`` label value.  Defaults to ``self.appname``.
        :type app: str
        :param component: ``component`` label value.
        :type component: str
        :param experiment: ``experiment`` label value.
        :type experiment: str
        :param configuration: ``configuration`` label value.
        :type configuration: str
        :return: List of ``kubernetes.client.V1StatefulSet`` objects.
        :rtype: list
        """
        if not app:
            app = self.appname
        label = self._build_label_selector(app=app, component=component, experiment=experiment, configuration=configuration)
        self.logger.debug(f'Kubernetes.list_stateful_sets_full({label})')
        try:
            api_response = self.v1apps.list_namespaced_stateful_set(self.namespace, label_selector=label)
            return api_response.items
        except ApiException as e:
            self._retry_after_api_error("list_namespaced_stateful_set for list_stateful_sets_full", e, 'list_stateful_sets_full')
            return self.list_stateful_sets_full(app=app, component=component, experiment=experiment, configuration=configuration)

    @bounded_api_retry
    def list_services_full(self, app: str = '', component: str = '', experiment: str = '', configuration: str = '') -> list:
        """
        Return full Service objects matching the given label selectors in a single API call.

        :param app: ``app`` label value.  Defaults to ``self.appname``.
        :type app: str
        :param component: ``component`` label value.
        :type component: str
        :param experiment: ``experiment`` label value.
        :type experiment: str
        :param configuration: ``configuration`` label value.
        :type configuration: str
        :return: List of ``kubernetes.client.V1Service`` objects.
        :rtype: list
        """
        if not app:
            app = self.appname
        label = self._build_label_selector(app=app, component=component, experiment=experiment, configuration=configuration)
        self.logger.debug(f'Kubernetes.list_services_full({label})')
        try:
            api_response = self.v1core.list_namespaced_service(self.namespace, label_selector=label)
            return api_response.items
        except ApiException as e:
            self._retry_after_api_error("list_namespaced_service for list_services_full", e, 'list_services_full')
            return self.list_services_full(app=app, component=component, experiment=experiment, configuration=configuration)

    @bounded_api_retry
    def list_jobs_full(self, app: str = '', component: str = '', experiment: str = '', configuration: str = '') -> list:
        """
        Return full Job objects matching the given label selectors in a single API call.

        Each returned object already carries ``spec.completions`` and
        ``status.succeeded``/``status.conditions``, so callers can determine
        completion without a further ``read_namespaced_job_status`` call per Job.

        :param app: ``app`` label value.  Defaults to ``self.appname``.
        :type app: str
        :param component: ``component`` label value.
        :type component: str
        :param experiment: ``experiment`` label value.
        :type experiment: str
        :param configuration: ``configuration`` label value.
        :type configuration: str
        :return: List of ``kubernetes.client.V1Job`` objects.
        :rtype: list
        """
        if not app:
            app = self.appname
        label = self._build_label_selector(app=app, component=component, experiment=experiment, configuration=configuration)
        self.logger.debug(f'Kubernetes.list_jobs_full({label})')
        try:
            api_response = self.v1batches.list_namespaced_job(self.namespace, label_selector=label)
            return api_response.items
        except ApiException as e:
            self._retry_after_api_error("list_namespaced_job for list_jobs_full", e, 'list_jobs_full')
            return self.list_jobs_full(app=app, component=component, experiment=experiment, configuration=configuration)

    @bounded_api_retry
    def get_stateful_set_pods(self, stateful_set=''):
        """
        Return names of Pods belonging to a given StatefulSet.

        Selects with the StatefulSet's own pod selector (``spec.selector``)
        and keeps the pods named ``<stateful_set>-<ordinal>``, in ordinal
        order. Works for StatefulSets bexhoma did not create (e.g. a Helm
        chart's ``yb-tserver``). The label ``statefulset.kubernetes.io/pod-name``
        carries the *pod's* name, so selecting it with the StatefulSet's name
        found nothing.

        :param stateful_set: Name of the StatefulSet.
        :return: List of Pod names; empty if the StatefulSet does not exist.
        """
        self.logger.debug(f'Kubernetes.get_stateful_set_pods({stateful_set})')
        if not stateful_set:
            return []
        try:
            stateful_set_object = self.v1apps.read_namespaced_stateful_set(stateful_set, self.namespace)
            match_labels = (stateful_set_object.spec.selector.match_labels or {}) if stateful_set_object.spec.selector else {}
            label = ','.join(f'{key}={value}' for key, value in sorted(match_labels.items()))
            api_response = self.v1core.list_namespaced_pod(self.namespace, label_selector=label)
        except ApiException as e:
            if e.status == 404:
                return []
            self._retry_after_api_error("list_namespaced_pod for get_stateful_set_pods", e, 'get_stateful_set_pods')
            return self.get_stateful_set_pods(stateful_set=stateful_set)
        ordinal = re.compile(re.escape(stateful_set) + r'-(\d+)$')
        pods = [(int(m.group(1)), p.metadata.name) for p in api_response.items
                for m in [ordinal.match(p.metadata.name)] if m]
        return [name for _, name in sorted(pods)]

    @bounded_api_retry
    def delete_stateful_set(self, name):
        """
        Delete a StatefulSet by name.

        :param name: Name of the StatefulSet to delete.
        """
        self.logger.debug(f'Kubernetes.delete_stateful_set({name})')
        body = kubernetes_client.V1DeleteOptions()
        try:
            self.v1apps.delete_namespaced_stateful_set(name, self.namespace, body=body)
        except ApiException as e:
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
        keys never land in the result folder.

        :param body: Secret document (dict) with ``metadata.name``.
        :return: ``True`` on success, ``False`` on error.
        """
        name = body['metadata']['name']
        self.logger.debug(f'Kubernetes.apply_secret({name})')
        try:
            self.v1core.create_namespaced_secret(self.namespace, body)
            return True
        except ApiException as e:
            if e.status != 409:
                self._report_api_error("create_namespaced_secret", e)
                self.cluster_access()
                return False
        try:
            self.v1core.replace_namespaced_secret(name, self.namespace, body)
            return True
        except ApiException as e:
            self._report_api_error("replace_namespaced_secret", e)
            self.cluster_access()
            return False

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
        Delete a Service by name.

        :param name: Name of the Service to delete.
        """
        self.logger.debug(f'Kubernetes.delete_service({name})')
        body = kubernetes_client.V1DeleteOptions()
        try:
            self.v1core.delete_namespaced_service(name, self.namespace, body=body)
        except ApiException as e:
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
        """
        if os.path.isfile(filename_source):
            filename_replaced = self.archive.copy_manifest(filename_source)
            created = self.exec.kubectl_checked('create -f ' + filename_replaced.as_posix())
            self.logger.debug(
                f"Copied manifest from {filename_source} to {filename_replaced.as_posix()}"
                + (" and run it" if created else ", but could not create it"))
            return created
        print(f"Manifest not found: {filename_source}")
        exit()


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
            print(f"Somebody is answering at {ip}:{port}")
        except Exception:
            print(f"Nobody is answering yet at {ip}:{port}")
        finally:
            s.close()
        return found


    def pod_log(self, pod, container='', previous=False):
        """
        Return the whole log of a given Pod or container.

        Read through the API (``read_namespaced_pod_log``), with
        ``kubectl logs --tail=-1`` as fallback.

        :param pod: Name of the Pod.
        :param container: Container name within the Pod (optional).
        :param previous: Return the log of the container's previous,
            terminated instance (``--previous``) instead of the running one.
            Only that log says why a restarted container died.
        :return: The log; ``None`` if it cannot be read (Pod or container
            gone, no previous instance, or kubectl failed).
        """
        def read_log():
            kwargs = {'container': container} if container else {}
            # the raw reply, decoded here: the client would fail on a log that is not UTF-8
            return self.v1core.read_namespaced_pod_log(
                name=pod, namespace=self.namespace, previous=previous, _preload_content=False, **kwargs)

        response = self._call_api('CoreV1Api->read_namespaced_pod_log', read_log, definitive=(400, 404))
        if response is None:
            return None
        if response is not API_NOT_CALLED:
            return decode_output(response.data)
        if container:
            fullcommand = 'logs ' + pod + ' --container=' + container
        else:
            fullcommand = 'logs ' + pod
        if previous:
            fullcommand = fullcommand + ' --previous'
        fullcommand = fullcommand + ' --tail=-1'
        return self.exec.kubectl(fullcommand)

    def get_pod_restart_counts(self, pod):
        """
        Return the restart count of every regular container in a Pod.

        :param pod: Name of the Pod.
        :return: Container name to ``restartCount``; empty if the Pod is gone,
            ``None`` if the counts could not be read (unknown, not "no restarts").
        """
        pod_object = self._read_pod(pod)
        if pod_object is None:
            return {}
        if pod_object is not POD_NOT_READ:
            statuses = (pod_object.status.container_statuses or []) if pod_object.status else []
            return {status.name: int(status.restart_count) for status in statuses
                    if status.restart_count is not None}
        names = self.exec.kubectl_result('get pods ' + pod + ' -o jsonpath="{.status.containerStatuses[*].name}"')
        counts = self.exec.kubectl_result('get pods ' + pod + ' -o jsonpath="{.status.containerStatuses[*].restartCount}"')
        if not names.ok or not counts.ok:
            if _is_not_found(names.stderr) or _is_not_found(counts.stderr):
                return {}
            # unknown, not "no restarts"
            return None
        names = names.stdout.split()
        counts = counts.stdout.split()
        if len(names) != len(counts):
            return None
        return {name: int(count) for name, count in zip(names, counts) if count.isdigit()}

    def get_terminated_containers(self, pod):
        """
        Return the regular containers of a Pod whose current instance has terminated.

        E.g. the container of a completed Job pod. The kubelet keeps only the
        last instance of a terminated container, so it has no previous
        instance whose log could be read.

        :param pod: Name of the Pod.
        :return: Set of container names; empty if the Pod is gone.
        """
        pod_object = self._read_pod(pod)
        if pod_object is None:
            return set()
        if pod_object is not POD_NOT_READ:
            statuses = (pod_object.status.container_statuses or []) if pod_object.status else []
            return {status.name for status in statuses
                    if status.state is not None and status.state.terminated is not None}
        names = self.exec.kubectl('get pods ' + pod + ' -o jsonpath="{.status.containerStatuses[?(@.state.terminated)].name}"')
        return set(names.split()) if names else set()

    def get_pod_waiting_reasons(self, pod):
        """
        Return why containers of a Pod are waiting (e.g. ``ImagePullBackOff``).

        :param pod: Name of the Pod.
        :return: Waiting reasons of init and regular containers; empty if none wait or the Pod is gone.
        """
        pod_object = self._read_pod(pod)
        if pod_object is None:
            return []
        if pod_object is not POD_NOT_READ:
            status = pod_object.status
            reasons = []
            for statuses in ((status.init_container_statuses, status.container_statuses) if status else ()):
                for container_status in statuses or []:
                    waiting = container_status.state.waiting if container_status.state else None
                    if waiting is not None and waiting.reason:
                        reasons.extend(waiting.reason.split())
            return reasons
        reasons = []
        for statuses in ('initContainerStatuses', 'containerStatuses'):
            output = self.exec.kubectl('get pods ' + pod + ' -o jsonpath="{.status.' + statuses + '[*].state.waiting.reason}"')
            reasons.extend(output.split() if output else [])
        return reasons

    def get_pod_unschedulable(self, pod):
        """
        Return since when and why the scheduler cannot place a Pod.

        Reads the Pod's ``PodScheduled`` condition: ``False`` with reason
        ``Unschedulable`` (e.g. "Too many pods", insufficient CPU, no node
        matches the selector).

        :param pod: Name of the Pod.
        :return: ``(since, message)`` with the condition's last transition time
            (timezone-aware) and the scheduler's message; ``None`` if the Pod is
            scheduled, gone, or could not be read.
        """
        pod_object = self._read_pod(pod)
        if pod_object is None or pod_object is POD_NOT_READ or pod_object.status is None:
            return None
        for condition in pod_object.status.conditions or []:
            if (condition.type == 'PodScheduled' and condition.status in (False, 'False')
                    and condition.reason == 'Unschedulable' and condition.last_transition_time is not None):
                return condition.last_transition_time, condition.message or ''
        return None

    def get_pod_containers(self, pod):
        """
        Return the names of all containers and init-containers in a Pod.

        :param pod: Name of the Pod.
        :return: List of container name strings (regular containers + init containers).
        """
        pod_object = self._read_pod(pod)
        if pod_object is None:
            return []
        if pod_object is not POD_NOT_READ:
            containers = [container.name for container in (pod_object.spec.containers or [])]
            init_containers = [container.name for container in (pod_object.spec.init_containers or [])]
            self.logger.debug(f"Pod {pod} has container {containers + init_containers}")
            return containers + init_containers
        fullcommand = 'get pods ' + pod + ' -o jsonpath="{.spec.containers[*].name}"'
        output = self.exec.kubectl(fullcommand)
        # kubectl() returns None when the Pod is already gone (e.g. diagnostics
        # captured after the Job was deleted); treat that as "no containers".
        containers = output.split(" ") if output else []
        fullcommand = 'get pods ' + pod + ' -o jsonpath="{.spec.initContainers[*].name}"'
        output = self.exec.kubectl(fullcommand)
        init_containers = output.split(" ") if output else []
        self.logger.debug(f"Pod {pod} has container {containers + init_containers}")
        return containers + init_containers


    def get_service_endpoints(self, service_name="bexhoma-service-monitoring-default"):
        """
        Return IP addresses of all endpoints for a named Service.

        Particularly useful for headless Services (e.g. to enumerate monitoring nodes).

        :param service_name: Name of the Service to query.
        :return: List of endpoint IP strings, or ``[]`` on error.
        """
        self.logger.debug(f"get_service_endpoints({service_name})")
        endpoints = self._call_api(
            'CoreV1Api->read_namespaced_endpoints',
            lambda: self.v1core.read_namespaced_endpoints(name=service_name, namespace=self.namespace))
        if endpoints is None:
            return []
        if endpoints is not API_NOT_CALLED:
            endpoints_list = [address.ip
                              for subset in (endpoints.subsets or [])
                              for address in (subset.addresses or [])]
            self.logger.debug(f"endpoints: {endpoints_list}")
            return endpoints_list
        endpoints_raw = self.exec.kubectl(
            "get endpoints -o jsonpath=\"{range .items[*]}{.metadata.name},"
            "{.subsets[*].addresses[*].ip}{'\\n'}{end}\""
        )
        try:
            for service_line in endpoints_raw.split("\n"):
                if service_line.startswith(service_name):
                    endpoints_string = service_line[service_line.find(",") + 1:]
                    endpoints_list = endpoints_string.split(" ")
                    self.logger.debug(f"endpoints: {endpoints_list}")
                    return endpoints_list
        except Exception as e:
            print("{:30s}: failure in reading endpoints of {} ({})".format("Experiment", service_name, e))
        return []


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
            result = start_process(subprocess.run, fullcommand, shell=True, capture_output=True, text=True,
                                   timeout=EKSCTL_TIMEOUT_SECONDS)
        except subprocess.TimeoutExpired:
            reason = f"timed out after {EKSCTL_TIMEOUT_SECONDS}s"
        else:
            if result.returncode == 0:
                return result.stdout
            reason = ' '.join((result.stderr or '').split())[:200] or f"exit code {result.returncode}"
        print(f"{'Experiment':30s}: ERROR - eksctl {command} failed: {reason}")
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
        print(f"AWS.scale_nodegroups({nodegroup_names}, {size})")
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
        print(f"AWS.scale_nodegroup({nodegroup_name}, {size})")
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
        print(f"AWS.wait_for_nodegroups({nodegroup_names})")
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
        """
        while not self.check_nodegroup(
            nodegroup_type=nodegroup_type,
            nodegroup_name=nodegroup_name,
            num_nodes_aux_planned=num_nodes_aux_planned,
        ):
            self.wait(30)
        print(f"Nodegroup {nodegroup_type},{nodegroup_name} ready")
        return True
