"""
Kubernetes cluster management for bexhoma experiments.

Provides :class:`Kubernetes` for managing experiment deployments on Kubernetes,
and :class:`AWS` for AWS-specific Kubernetes clusters.

Authors: Patrick K. Erdelt
Copyright (C) 2020 Patrick K. Erdelt
SPDX-License-Identifier: AGPL-3.0-or-later
See LICENSE for details.
"""
import contextlib
import functools
import time
import threading
import kubernetes.client as kubernetes_client
import kubernetes.config as kubernetes_config
from kubernetes.client.rest import ApiException
from kubernetes.stream import stream as kubernetes_stream
import subprocess
import traceback
import os
import posixpath
import re
import tarfile
import logging
import socket
import ast
import json
import urllib.request
import urllib.parse
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Optional

from urllib3.exceptions import MaxRetryError, ProtocolError
from urllib3.util.retry import Retry

from .__version__ import __version__
from . import ceph_storage
from .cluster_calls import CALL_STATS, ThrottledTokenRefresh

import platform

#: Retries passed to ``kubectl cp``'s own ``--retries`` flag. kubectl's exec-based
#: tar transport can truncate its stdout stream mid-copy on larger payloads,
#: surfacing as ``error: unexpected EOF`` with zero retries (the default);
#: ``--retries`` makes kubectl resume the tar stream at the last byte offset
#: instead of failing outright. See https://github.com/kubernetes/kubectl/issues/1425.
KUBECTL_CP_INTERNAL_RETRIES = 20

#: Ceiling on packing a result folder into an archive inside a pod, in
#: seconds (see Kubernetes.download_folder). A read on a network file system
#: such as CephFS can hang indefinitely; ``tar`` is then killed instead of
#: blocking the experiment forever.
ARCHIVE_TIMEOUT_SECONDS = 600

#: Hard ceiling on one kubectl() subprocess call, in seconds. Unlike the
#: Kubernetes Python client (see CLUSTER_API_TIMEOUT_SECONDS below), a shelled
#: -out ``kubectl`` call had no timeout at all: a connection the API server
#: (or an intermediate proxy) accepts but then silently stops answering on --
#: observed directly on this cluster via a kubectl logs call wedged in
#: subprocess.communicate() for over an hour -- blocked the whole run forever,
#: never reaching the retry/outage-budget logic below because that logic only
#: runs once the subprocess call returns. Generous rather than tight, since
#: this same method also runs ``kubectl cp`` of potentially large generated
#: benchmark data; a legitimate slow transfer must not be mistaken for a hang.
CLUSTER_KUBECTL_TIMEOUT_SECONDS = 600

#: Hard ceiling on one eksctl call, in seconds; scaling a nodegroup waits for the nodes.
EKSCTL_TIMEOUT_SECONDS = 1800

#: How long a single cluster call keeps retrying while the cluster cannot be
#: reached. The API server is only reachable over a VPN that can drop for a
#: minute or more; pods inside the cluster keep running meanwhile, so the host
#: can safely wait for the connection to come back.
CLUSTER_OUTAGE_BUDGET_SECONDS = 300

#: Pause between two kubectl attempts while the cluster cannot be reached.
CLUSTER_OUTAGE_RETRY_SECONDS = 10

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

#: kubectl messages meaning the request was never carried out, so any command
#: can be repeated. They are matched at the start of a line because the
#: operating system's (localized) explanation follows them. ``Forbidden``
#: belongs here because a flaky VPN makes the API server reject requests the
#: account is actually allowed to make, and a rejection happens before the
#: command runs. It is also what a context without its namespace produces,
#: which then fails only after the budget instead of at once.
CLUSTER_UNREACHABLE_MESSAGES = (
    'Unable to connect to the server',
    'The connection to the server',
    'Error from server: error dialing backend',
    'Error from server (Forbidden)',
)

#: Fragments of a kubectl ``error:`` line meaning the command failed before
#: anything was sent, so any command can be repeated. ``create -f`` first
#: downloads the OpenAPI schema to validate the manifest; a flaky connection
#: makes that download fail with ``failed to download openapi: unknown``.
CLUSTER_NOT_SENT_MESSAGES = (
    'failed to download openapi',
)

#: Client-side advisory lines kubectl prints to stderr on this cluster on
#: every single call (its auto-generated ServiceAccount tokens predate the
#: TokenRequest API). kubectl() merges stderr into stdout, and a naive
#: caller that treats the result as pure data -- e.g. get_pod_containers()
#: splitting on whitespace -- picks up stray words from the warning text
#: itself as if they were real output; "Use tokens from the TokenRequest
#: API ... secret-based tokens." contributes the bare word "tokens", which
#: showed up as a fabricated, nonexistent container name. Stripped here so
#: every caller of kubectl() gets clean data, not just the ones that
#: happen to post-filter it themselves (see clean_restart_counts() in
#: sut_restarts.py for the same class of problem solved locally instead).
CLUSTER_CLIENT_WARNING_PREFIXES = (
    'Warning: Use tokens from the TokenRequest API',
)


def _strip_client_warnings(text: str) -> str:
    """
    Remove known benign client-side kubectl warning lines from combined output.

    :param text: Decoded, combined stdout+stderr of a kubectl invocation.
    :return: The same text with any line starting with a known warning
        prefix removed.
    :rtype: str
    """
    lines = text.splitlines(keepends=True)
    kept = [line for line in lines if not line.lstrip().startswith(CLUSTER_CLIENT_WARNING_PREFIXES)]
    return ''.join(kept)

#: Fragments of a kubectl ``error:`` line meaning the connection broke while
#: the command may already have been running, so only commands that are safe
#: to repeat may be retried.
CLUSTER_INTERRUPTED_MESSAGES = (
    'context deadline exceeded',
    'client connection lost',
    'connection reset by peer',
    'use of closed network connection',
    'i/o timeout',
    'unexpected EOF',
)

#: Attempts at starting a local process (kubectl) before giving up. On the
#: Windows host CreateProcess now and then fails with "[WinError 5] Access is
#: denied" (seen 2026-10-22 in three runs of test-docs-reset, during the
#: result transfer). The process never started, so any command can be repeated.
PROCESS_START_ATTEMPTS = 5

#: Pause between two attempts at starting a local process.
PROCESS_START_RETRY_SECONDS = 5

#: Attempts at filling a chunk-assignment queue before giving up. Each attempt
#: clears and refills the queue, so a retry is always safe; it covers a push
#: whose reply was lost, which leaves the queue one entry short or long.
MESSAGEQUEUE_FILL_MAX_ATTEMPTS = 3

#: Seconds to wait between queue-fill attempts, matching the pause
#: :meth:`Kubernetes.upload_file` uses between its retries.
MESSAGEQUEUE_FILL_RETRY_SECONDS = 10

#: Returned by :meth:`Kubernetes._call_api` when a request could not be
#: answered through the API (no client, or the API keeps failing): the caller
#: then asks kubectl as before.
API_NOT_CALLED = object()

#: Returned by :meth:`Kubernetes._read_pod` when the Pod could not be read
#: through the API; the same sentinel as :data:`API_NOT_CALLED`.
POD_NOT_READ = API_NOT_CALLED

#: Encodings tried, in this order, to decode the bytes of an API reply.
OUTPUT_ENCODINGS = ("utf-8", "latin1", "cp1252")


def decode_output(raw: bytes) -> str:
    """
    Decode the bytes of an API reply.

    :param raw: Raw bytes.
    :return: Text decoded with the first of :data:`OUTPUT_ENCODINGS` that fits.
    """
    for encoding in OUTPUT_ENCODINGS:
        try:
            return raw.decode(encoding)
        except UnicodeDecodeError:
            continue
    return raw.decode("utf-8", errors="replace")


def label_arguments(labels: dict) -> str:
    """
    Render labels as the ``key="value"`` arguments of ``kubectl label``.

    :param labels: Label name to value.
    :return: Space-separated arguments.
    """
    return " ".join(f'{key}="{value}"' for key, value in labels.items())


def is_cluster_connection_error(output: str, include_interrupted: bool = True) -> bool:
    """
    Return whether kubectl output reports a lost connection to the cluster.

    :param output: Combined or stderr output of a kubectl command.
    :param include_interrupted: Also count a connection that broke while the
        command may already have been running (see
        :data:`CLUSTER_INTERRUPTED_MESSAGES`).
    :return: ``True`` if retrying once the cluster is reachable again makes sense.
    :rtype: bool
    """
    for line in output.splitlines():
        line = line.strip()
        if line.startswith(CLUSTER_UNREACHABLE_MESSAGES):
            return True
        if (line.startswith('error:')
                and any(message in line for message in CLUSTER_NOT_SENT_MESSAGES)):
            return True
        if (include_interrupted and line.startswith('error:')
                and any(message in line for message in CLUSTER_INTERRUPTED_MESSAGES)):
            return True
    return False


def exit_code_line(returncode) -> str:
    """
    Line to append to the stderr of a script run through ``kubectl exec``.

    kubectl exits with the script's exit code, and with a code of its own when
    the connection or the stream breaks (then the script's outcome is unknown,
    and kubectl's own message need not look like an error of the script).
    The line makes either visible to a check that reads the output only.

    :param returncode: Exit code of the kubectl process.
    :return: ``"bexhoma: kubectl exit code N\\n"`` for a non-zero code, else ``""``.
    :rtype: str
    """
    if not isinstance(returncode, int) or returncode == 0:
        return ''
    return f'\nbexhoma: kubectl exit code {returncode}\n'


#: Printed by a script run in a pod (see :func:`wrap_script`): ``ok`` or ``failed``.
SCRIPT_END_MARKER = 'BEXHOMA_SCRIPT_END:'


def wrap_script(command: str) -> str:
    """
    Make a script run in a pod print whether it ended, and how.

    The command runs in a subshell; ``BEXHOMA_SCRIPT_END:ok`` or
    ``BEXHOMA_SCRIPT_END:failed`` follows on stdout, by its exit code. When
    the pod or the stream goes away before the script ends, the marker is
    missing, whatever exit code kubectl reports (:func:`script_end_line`).
    No ``$?``: the command passes the local shell (cmd.exe or sh) inside
    double quotes, where only the remote shell may expand.

    :param command: Shell command run by ``sh -c`` or ``bash -c`` in the pod.
    :return: The wrapped command; an empty command stays empty.
    :rtype: str
    """
    if not command.strip():
        return command
    return f'( {command} ) && echo {SCRIPT_END_MARKER}ok || echo {SCRIPT_END_MARKER}failed'


def script_end_line(command: str, stdout: str) -> str:
    """
    Line to append to the stderr of a wrapped script that printed no end marker.

    :param command: The command before :func:`wrap_script`.
    :param stdout: Standard output of the script.
    :return: ``"bexhoma: script ended without BEXHOMA_SCRIPT_END ..."``, or ``""``
        when the marker is there or the command was empty.
    :rtype: str
    """
    if not command.strip() or SCRIPT_END_MARKER in (stdout or ''):
        return ''
    return f'\nbexhoma: script ended without {SCRIPT_END_MARKER} (the pod or the connection went away)\n'


#: Per thread: handler name -> deadline of its current run of failed API
#: calls (``None`` while it has not failed). Set by :func:`bounded_api_retry`.
_API_RETRY_STATE = threading.local()


def _api_retry_deadlines() -> dict:
    """Return this thread's handler deadlines (see :data:`_API_RETRY_STATE`)."""
    deadlines = getattr(_API_RETRY_STATE, 'deadlines', None)
    if deadlines is None:
        deadlines = _API_RETRY_STATE.deadlines = {}
    return deadlines


def bounded_api_retry(method):
    """
    Bound the retries of a handler that calls itself again after an API error.

    The handler's except block calls
    :meth:`Kubernetes._retry_after_api_error` and then itself. This decorator
    marks the outermost call, so all its retries share one deadline, which is
    forgotten once that call returns or raises.

    :param method: A ``Kubernetes`` method retrying through
        :meth:`Kubernetes._retry_after_api_error` under its own name.
    :return: The wrapped method.
    """
    @functools.wraps(method)
    def wrapper(self, *args, **kwargs):
        deadlines = _api_retry_deadlines()
        outermost = method.__name__ not in deadlines
        if outermost:
            deadlines[method.__name__] = None
        try:
            return method(self, *args, **kwargs)
        finally:
            if outermost:
                deadlines.pop(method.__name__, None)
    return wrapper


def _shorten(text: str, limit: int) -> str:
    """
    Cut a text for a status line.

    :param text: The text.
    :param limit: Maximum length, including the ``...`` that marks a cut.
    :return: ``text`` itself if it fits, else its start and ``...``.
    :rtype: str
    """
    text = str(text)
    return text if len(text) <= limit else text[:limit - 3] + "..."


def wait_for_cluster(deadline: float) -> bool:
    """
    Pause before retrying an unreachable cluster, unless the budget is spent.

    :param deadline: ``time.monotonic()`` value after which to give up.
    :return: ``True`` after pausing, ``False`` if the deadline has passed.
    :rtype: bool
    """
    remaining = deadline - time.monotonic()
    if remaining <= 0:
        print("{:30s}: cluster still unreachable, giving up".format("Experiment"))
        return False
    print("{:30s}: cluster unreachable, retrying in {}s (giving up in {}s)".format(
        "Experiment", CLUSTER_OUTAGE_RETRY_SECONDS, int(remaining)))
    time.sleep(CLUSTER_OUTAGE_RETRY_SECONDS)
    return True


def start_process(start, *args, **kwargs):
    """
    Call ``subprocess.Popen`` or ``subprocess.run``, retrying when the host refuses to start the process.

    Only a :class:`PermissionError` raised while starting is retried (see
    :data:`PROCESS_START_ATTEMPTS`); the command itself never ran then.

    :param start: ``subprocess.Popen`` or ``subprocess.run``.
    :param args: Positional arguments for ``start``.
    :param kwargs: Keyword arguments for ``start``.
    :return: What ``start`` returns.
    """
    for attempt in range(1, PROCESS_START_ATTEMPTS + 1):
        try:
            return start(*args, **kwargs)
        except PermissionError as e:
            if attempt == PROCESS_START_ATTEMPTS:
                raise
            print(f"Starting a local process failed ({e}), retrying in "
                  f"{PROCESS_START_RETRY_SECONDS}s (attempt {attempt}/{PROCESS_START_ATTEMPTS}) ...")
            time.sleep(PROCESS_START_RETRY_SECONDS)


def _is_not_found(output: str) -> bool:
    """Whether kubectl's output says the object does not exist."""
    return 'Error from server (NotFound)' in (output or '')


@dataclass(frozen=True)
class KubectlResult:
    """
    Outcome of one kubectl command run by :func:`run_kubectl`.

    :param ok: Whether kubectl exited with code 0.
    :param stdout: Decoded stdout, without known client warnings.
    :param stderr: Decoded stderr, or why the command did not finish.
    :param returncode: Exit code of kubectl; ``None`` if it timed out.
    """
    ok: bool
    stdout: str
    stderr: str
    returncode: Optional[int]


def run_kubectl(command: str, context: str,
                timeout: float = CLUSTER_KUBECTL_TIMEOUT_SECONDS,
                outage_budget: float = CLUSTER_OUTAGE_BUDGET_SECONDS) -> KubectlResult:
    """
    Run ``kubectl --context <context> <command>`` and tell whether it worked.

    For code without a :class:`Kubernetes` object, such as the loader threads
    (:func:`bexhoma.configurations.loading.load_data_asynch`), and only for
    commands that are safe to repeat (``get``, ``label --overwrite``): while the
    cluster cannot be reached, or a call hangs past ``timeout``, the command is
    retried for up to ``outage_budget`` seconds. Any other failure is returned
    at once, with kubectl's stderr, for the caller to decide.

    :param command: kubectl subcommand (without ``kubectl --context ...``).
    :param context: Kubernetes context.
    :param timeout: Seconds one call may take.
    :param outage_budget: Seconds to keep retrying an unreachable cluster.
    :return: The outcome of the last attempt.
    """
    deadline = time.monotonic() + outage_budget
    fullcommand = f'kubectl --context {context} {command}'
    while True:
        started = time.monotonic()
        proc = start_process(
            subprocess.Popen, fullcommand, stdin=subprocess.PIPE,
            stdout=subprocess.PIPE, stderr=subprocess.PIPE, shell=True)
        try:
            stdout, stderr = proc.communicate(timeout=timeout)
        except subprocess.TimeoutExpired:
            proc.kill()
            proc.communicate()
            CALL_STATS.record_kubectl(time.monotonic() - started)
            if wait_for_cluster(deadline):
                continue
            return KubectlResult(False, '', f'timed out after {timeout}s', None)
        CALL_STATS.record_kubectl(time.monotonic() - started)
        stdout_text = _strip_client_warnings(decode_output(stdout or b''))
        stderr_text = decode_output(stderr or b'')
        if proc.returncode == 0:
            return KubectlResult(True, stdout_text, stderr_text, 0)
        if is_cluster_connection_error(stderr_text) and wait_for_cluster(deadline):
            continue
        return KubectlResult(False, stdout_text, stderr_text, proc.returncode)


def to_unc(path: str) -> str:
    """
    Convert a local Windows drive path to a UNC administrative share path.

    ``D:/foo`` and ``D:\\foo`` become ``\\\\localhost\\D$\\foo``.
    On Linux/macOS the normalized path is returned unchanged.
    A path that is already UNC is returned unchanged.

    A trailing ``/.`` segment (the ``kubectl cp`` marker meaning "copy this
    directory's contents", not the directory itself, needed to avoid `kubectl
    cp` nesting the source directory inside an already-existing destination)
    is preserved, since ``Path()`` would otherwise silently drop it.
    """
    keep_dot_suffix = str(path).replace("\\", "/").endswith("/.")
    p = Path(path)

    if platform.system() != "Windows":
        result = str(p)
    elif str(p).startswith("\\\\"):
        result = str(p)
    else:
        drive = p.drive
        if drive:
            drive_letter = drive.rstrip(":").upper()
            rel = p.relative_to(drive + "\\")
            unc = f"\\\\localhost\\{drive_letter}$\\{rel.as_posix()}"
            result = unc.replace("/", "\\")
        else:
            result = str(p)

    if keep_dot_suffix:
        dot_separator = "\\." if platform.system() == "Windows" else "/."
        result = result.rstrip("\\/") + dot_separator
    return result


class Kubernetes():
    """
    Manages bexhoma experiments on a Kubernetes cluster.

    Provides Kubernetes API wrappers (pod/job/service/PVC queries and deletions),
    cluster component lifecycle methods (dashboard, message queue, monitoring, SUT),
    experiment bookkeeping (code, result folder, experiment list), and pod/job log
    persistence.

    Subclass: :class:`AWS` (K8s on AWS with EKS nodegroup scaling).
    """

    def __init__(
        self,
        clusterconfig='cluster.config',
        experiments_configfolder='experiments/',
        yamlfolder='k8s/',
        context=None,
        code=None,
        instance=None,
        volume=None,
        docker=None,
        script=None,
        queryfile=None,
        connect=True,
    ):
        """
        Initialise the Kubernetes cluster manager.

        :param clusterconfig: Path to the cluster configuration file.
        :param experiments_configfolder: Folder containing experiment sub-folders.
        :param yamlfolder: Folder containing Kubernetes manifest templates.
        :param context: kubectl context name.  ``None`` means use the current context.
        :param code: Unique identifier of an existing experiment to resume.
        :param instance: Instance key in ``config['instances']`` (legacy IaaS).
        :param volume: Volume key in ``config['volumes']``.
        :param docker: Docker image key in ``config['dockers']``.
        :param script: Init-script key within the chosen volume.
        :param queryfile: Path to the DBMSBenchmarker query config file.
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
        self.experiments = []
        self.benchmark = None
        self.experiments_configfolder = experiments_configfolder
        self.resultfolder = self.config['benchmarker']['resultfolder'].replace("\\", "/").replace("C:", "")
        self.queryfile = queryfile
        self.time_loading = 0
        self.resources = {}
        self.ddl_parameters = {}
        self.connection_management = {
            'numProcesses': None,
            'runsPerConnection': None,
            'timeout': None,
            'singleConnection': False,
        }
        self.query_management = {}
        self.workload = {}
        self.monitoring_active = True
        self.monitor_app_active = True
        # True with -mc: fetch system metrics of all components, not only of the SUT
        self.monitor_cluster_active = False
        # True if cAdvisors and Prometheus run independently of bexhoma
        self.monitor_cluster_exists = False

        self.max_sut = None

        # Experiment selection keys — populated by set_experiment()
        self.change_instance = False
        self.instance_key = None
        self.volume_key = None
        self.volume = None
        self.docker_key = None
        self.docker = None
        self.script_key = None
        self.initscript = None

        self.set_experiments(self.config['instances'], self.config['volumes'], self.config['dockers'])
        self.set_experiment(instance, volume, docker, script)
        self.set_code(code)
        if connect:
            self.cluster_access()
        self.experiments = []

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

    def set_code(self, code):
        """
        Set the unique identifier of the current experiment.

        If ``code`` is not ``None`` and an ``experiments.config`` file exists in
        the result folder, the stored experiment list is loaded from it.

        :param code: Unique experiment identifier string.
        """
        self.code = code
        if self.code is not None:
            resultfolder = self.config['benchmarker']['resultfolder']
            resultfolder += '/' + str(self.code)
            filename = resultfolder + '/experiments.config'
            if os.path.isfile(filename):
                print("experiments found")
                with open(filename, 'r') as f:
                    self.experiments = ast.literal_eval(f.read())

    def set_queryfile(self, queryfile):
        """
        Set the query config file for the DBMSBenchmarker benchmarker component.

        :param queryfile: Path to the DBMSBenchmarker query configuration file.
        """
        self.queryfile = queryfile

    def set_experiments_configfolder(self, experiments_configfolder):
        """
        Set the folder that contains experiment configuration sub-folders.

        Bexhoma expects sub-folders named by experiment type (``<benchmark>``),
        each containing a ``queries.config`` file and per-DBMS DDL schema folders.

        :param experiments_configfolder: Relative path to the experiments folder.
        """
        self.experiments_configfolder = experiments_configfolder

    def set_workload(self, **kwargs):
        """
        Set workload metadata for the experiment (e.g. ``name``, ``description``).

        :param kwargs: Arbitrary key/value pairs stored in ``self.workload``.
        """
        self.workload = kwargs

    def set_query_management(self, **kwargs):
        """
        Set DBMSBenchmarker query-management parameters.

        :param kwargs: Key/value pairs forwarded to DBMSBenchmarker (e.g. ``numRun=3``).
        """
        self.query_management = kwargs

    def set_connection_management(self, **kwargs):
        """
        Set DBMSBenchmarker connection-management parameters.

        Can be overridden per experiment or per DBMS configuration.

        :param kwargs: Key/value pairs (e.g. ``timeout=60``, ``numProcesses=4``).
        """
        self.connection_management = kwargs

    def set_resources(self, **kwargs):
        """
        Set Kubernetes resource requests/limits for the SUT component.

        Can be overridden per experiment or per DBMS configuration.

        :param kwargs: Key/value pairs (e.g. ``requests={'cpu': 4, 'memory': '16Gi'}``).
        """
        self.resources = kwargs

    def set_ddl_parameters(self, **kwargs):
        """
        Set DDL template substitution parameters.

        Values replace placeholders in DDL scripts executed during loading.
        Can be overridden per experiment or per DBMS configuration.

        :param kwargs: Key/value pairs (e.g. ``index='btree'``).
        """
        self.ddl_parameters = kwargs

    def log_experiment(self, experiment):
        """
        Append a step record to the experiment log and persist it to disk.

        The record is enriched with cluster-level metadata and appended to
        ``self.experiments``.  The list is written to ``experiments.config`` in
        the benchmark result folder.

        .. note::
            This method should be updated to produce YAML output and to handle
            detached parallel-loader workflows.

        :param experiment: Dict describing the current experiment step.
        """
        self.logger.debug('Kubernetes.log_experiment()')
        experiment['clusterconfig'] = self.clusterconfig
        experiment['experiments_configfolder'] = self.experiments_configfolder
        experiment['yamlfolder'] = self.yamlfolder
        experiment['queryfile'] = self.queryfile
        experiment['clustertype'] = "K8s"
        self.experiments.append(experiment)
        if self.benchmark is not None and self.benchmark.path is not None:
            filename = self.benchmark.path + '/experiments.config'
            with open(filename, 'w') as f:
                f.write(str(self.experiments))

    def set_experiments(self, instances=None, volumes=None, dockers=None):
        """
        Store the top-level experiment catalog from the cluster configuration.

        :param instances: Dict of IaaS instance specs (legacy, was for IaaS scaling).
        :param volumes: Dict of volume definitions carrying dataset metadata.
        :param dockers: Dict of Docker image descriptors and usage metadata.
        """
        self.logger.debug('Kubernetes.set_experiments()')
        self.instance = None
        self.instances = instances
        self.volumes = volumes
        self.dockers = dockers

    def set_experiment(self, instance=None, volume=None, docker=None, script=None):
        """
        Select a specific instance/volume/docker/script combination for the experiment.

        :param instance: Instance key within ``self.instances`` (legacy IaaS).
        :param volume: Volume key within ``self.volumes``.
        :param docker: Docker image key within ``self.dockers``.
        :param script: Init-script key within the selected volume's ``initscripts``.
        """
        self.logger.debug('Kubernetes.set_experiment()')
        self.change_instance = True
        if instance is not None:
            self.instance_key = instance
        if volume is not None:
            self.volume_key = volume
            self.volume = self.volumes[self.volume_key]['id']
        if docker is not None:
            self.docker_key = docker
            self.docker = self.dockers[self.docker_key]
        if script is not None:
            self.script_key = script
            self.initscript = self.volumes[self.volume_key]['initscripts'][self.script_key]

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
            self.kubectl_checked('delete deployment ' + deployment, missing_ok=True)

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
            self.kubectl_checked('delete secret -l ' + label_selector, missing_ok=True)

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
            if self.kubectl(f'label {kind} {name} --overwrite {label_arguments(labels)}') is None:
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

    def _report_kubectl_error(self, command, detail, output=""):
        """
        Print one status line for a failed kubectl command.

        The line carries kubectl's own error message (the first line that
        reads like one); the full output goes to the debug log only.

        :param command: kubectl subcommand, without the context prefix.
        :param detail: What failed, e.g. the exit code.
        :param output: Decoded output of the command, if any.
        """
        lines = [line.strip() for line in _strip_client_warnings(output or "").splitlines() if line.strip()]
        errors = [line for line in lines if line.lower().startswith('error')]
        message = (errors or lines or [""])[0]
        if message:
            detail = f"{detail}: {_shorten(message, 200)}"
        print("{:30s}: kubectl failed ({}) when calling {}".format(
            "Experiment", detail, _shorten(command, 100)))
        self.logger.debug(f"kubectl {command} failed ({detail}):\n{output}")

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
        result = self.kubectl(f'get pod {pod} -o jsonpath="{{.metadata.uid}}"')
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
        pod = self.get_dashboard_pod_name() if url else ''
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

        The manifest is copied to the experiment result folder (or, if no
        experiment ``code`` is set, directly to the result folder root, e.g.
        for cluster-wide components like the dashboard) with the
        ``BEXHOMA_PACKAGE_VERSION`` placeholder substituted, then applied.

        :param filename_source: Path to the source manifest template file.
        :return: Whether the object was created; a failure is recorded (see :meth:`kubectl_checked`).
        """
        filename = Path(filename_source)
        path = Path(self.config['benchmarker']['resultfolder'])
        if self.code is not None:
            path = path / self.code
        filename_replaced = path / filename.name
        if os.path.isfile(filename_source):
            os.makedirs(path, exist_ok=True)
            with open(filename_source, "r") as template:
                data = template.read()
                data = data.replace("BEXHOMA_PACKAGE_VERSION", __version__)
                with open(filename_replaced, "w") as template_filled:
                    template_filled.write(data)
            created = self.kubectl_checked('create -f ' + filename_replaced.as_posix())
            self.logger.debug(
                f"Copied manifest from {filename_source} to {filename_replaced.as_posix()}"
                + (" and run it" if created else ", but could not create it"))
            return created
        print(f"Manifest not found: {filename_source}")
        exit()

    def kubectl(self, command):
        """
        Run a ``kubectl`` command in the configured context and return its output.

        For commands whose output is read; a caller that must know whether a
        command worked (create, delete) uses :meth:`kubectl_result` or
        :meth:`kubectl_checked`.

        :param command: kubectl subcommand string (without ``kubectl --context ...`` prefix).
        :return: Decoded stdout string, or ``None`` on failure.
        """
        result = self.kubectl_result(command)
        return result.stdout if result.ok else None

    def kubectl_result(self, command) -> KubectlResult:
        """
        Run a ``kubectl`` command in the configured context and tell whether it worked.

        Decodes output using UTF-8, Latin-1, or CP-1252 (in that order).
        On an ``Unauthorized`` response the access token is refreshed and the
        command is retried once. While the cluster cannot be reached, the
        command is retried for up to :data:`CLUSTER_OUTAGE_BUDGET_SECONDS`.
        Every command sent through here is safe to repeat (``get``, ``label
        --overwrite``, ``delete``, ``cp``, ``create`` of fixed-name objects);
        a ``create`` whose first attempt went through before its reply was
        lost reports ``AlreadyExists`` on the retry, which counts as success.

        :param command: kubectl subcommand string (without ``kubectl --context ...`` prefix).
        :return: The outcome; ``stderr`` holds kubectl's error message on failure.
        """
        deadline = time.monotonic() + CLUSTER_OUTAGE_BUDGET_SECONDS

        def run_with_fallback(fullcommand, retried=False):
            encodings = ["utf-8", "latin1", "cp1252"]
            try:
                # stdout and stderr are kept separate (unlike the old
                # check_output(..., stderr=STDOUT)) so that client-side
                # advisory warnings on stderr -- e.g. "Warning: Use tokens
                # from the TokenRequest API ..." -- can never land in the
                # stdout a caller like get_pod_containers() parses as pure
                # data. Merging them let a stray word from such a warning
                # (e.g. "tokens") be picked up as a fabricated, nonexistent
                # container name; see CLUSTER_CLIENT_WARNING_PREFIXES.
                started = time.monotonic()
                try:
                    result = start_process(
                        subprocess.run,
                        fullcommand, shell=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                        timeout=CLUSTER_KUBECTL_TIMEOUT_SECONDS, check=True)
                finally:
                    CALL_STATS.record_kubectl(time.monotonic() - started)
                raw = result.stdout
            except subprocess.TimeoutExpired:
                self._report_kubectl_error(command, f"timed out after {CLUSTER_KUBECTL_TIMEOUT_SECONDS}s")
                if wait_for_cluster(deadline):
                    return run_with_fallback(fullcommand, retried=True)
                return KubectlResult(False, '', f"timed out after {CLUSTER_KUBECTL_TIMEOUT_SECONDS}s", None)
            except subprocess.CalledProcessError as e:
                combined_output = (e.output or b'') + (e.stderr or b'')
                output_text = combined_output.decode('utf-8', errors='replace')
                if 'Unauthorized' in output_text:
                    self._report_api_error("kubectl", "Unauthorized")
                    self.logger.debug(f"kubectl {command}: {output_text}")
                    self.cluster_access()
                    self.wait(2)
                    return run_with_fallback(fullcommand, retried)
                if retried and 'AlreadyExists' in output_text:
                    # the first attempt went through before its reply was lost
                    self.logger.debug(f"kubectl {command}: {output_text}")
                    return KubectlResult(True, output_text, '', e.returncode)
                self._report_kubectl_error(command, f"exit code {e.returncode}", output_text)
                if is_cluster_connection_error(output_text) and wait_for_cluster(deadline):
                    return run_with_fallback(fullcommand, retried=True)
                return KubectlResult(False, _strip_client_warnings(decode_output(e.output or b'')),
                                     _strip_client_warnings(decode_output(e.stderr or b'')), e.returncode)
            except Exception as e:
                self._report_kubectl_error(command, f"{type(e).__name__}: {e}")
                self.logger.debug(traceback.format_exc())
                return KubectlResult(False, '', f"{type(e).__name__}: {e}", None)
            for enc in encodings:
                try:
                    return KubectlResult(True, _strip_client_warnings(raw.decode(enc)),
                                         decode_output(result.stderr or b''), 0)
                except UnicodeDecodeError:
                    continue
            self._report_kubectl_error(command, "output in no known encoding")
            return KubectlResult(False, '', 'output in no known encoding', 0)

        fullcommand = f'kubectl --context {self.context} {command}'
        self.logger.debug(f'Kubernetes.kubectl({fullcommand})')
        return run_with_fallback(fullcommand)

    def kubectl_checked(self, command, missing_ok: bool = False) -> bool:
        """
        Run a ``kubectl`` command that must work, and record it when it does not.

        For commands that change the cluster (``create``, ``delete``): a
        failure is printed and kept in :attr:`calls_failed`, which the
        experiment turns into a failed test of the summary
        (:meth:`~bexhoma.experiments.base.ExperimentBase._record_runtime_gaps`).

        :param command: kubectl subcommand string (without ``kubectl --context ...`` prefix).
        :param missing_ok: Count ``NotFound`` as success, e.g. deleting what is already gone.
        :return: Whether the command worked.
        """
        result = self.kubectl_result(command)
        if result.ok or (missing_ok and _is_not_found(result.stderr)):
            return True
        reason = ' '.join(result.stderr.split())[:200] or f"exit code {result.returncode}"
        print(f"{'Experiment':30s}: ERROR - kubectl {command} failed: {reason}")
        # setdefault: stand-ins of the tests may skip __init__
        self.__dict__.setdefault('calls_failed', []).append(f"kubectl {command}: {reason}")
        return False

    def execute_command_in_pod(self, command, pod='', container='', params='',
                               retry_interrupted: bool = True, report_exit: bool = False):
        """
        Execute a shell command inside a container of a running Pod.

        While the cluster cannot be reached, the command is retried for up to
        :data:`CLUSTER_OUTAGE_BUDGET_SECONDS`. A connection that breaks while
        the command may already be running is retried too, unless
        ``retry_interrupted`` is ``False``; callers running a command that is
        not safe to repeat (e.g. a long SQL script) must pass ``False``.

        :param command: Shell command string.
        :param pod: Name of the target Pod.
        :param container: Container name within the Pod (optional for single-container pods).
        :param params: Unused; reserved for future use.
        :param retry_interrupted: Whether to retry after a connection broke mid-command.
        :param report_exit: Run the command as a script that is judged by its
            output (see :func:`bexhoma.configurations.loading.script_failed`):
            wrapped by :func:`wrap_script`, with :func:`script_end_line` and
            :func:`exit_code_line` appended to stderr.
        :return: Tuple ``("", stdout_str, stderr_str)``.
        """
        if not pod:
            self.logger.debug(
                f'Kubernetes.execute_command_in_pod({command}): empty pod name given for command'
            )
            return "", "", ""
        original_command = command
        if report_exit:
            command = wrap_script(command)
        command_clean = command.replace('"', '\\"')
        if container:
            fullcommand = (
                f'kubectl --context {self.context} exec {pod} --container={container} -- sh -c "{command_clean}"'
            )
        else:
            fullcommand = (
                f'kubectl --context {self.context} exec {pod} -- sh -c "{command_clean}"'
            )
        self.logger.debug(f'Kubernetes.execute_command_in_pod({fullcommand})')
        deadline = time.monotonic() + CLUSTER_OUTAGE_BUDGET_SECONDS
        while True:
            started = time.monotonic()
            proc = start_process(
                subprocess.Popen,
                fullcommand, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                stderr=subprocess.PIPE, shell=True
            )
            stdout, stderr = proc.communicate()
            CALL_STATS.record_kubectl(time.monotonic() - started)
            try:
                str_stdout = stdout.decode('utf-8')
                str_stderr = stderr.decode('utf-8')
            except UnicodeDecodeError as e:
                self._report_kubectl_error(f"exec {pod}", f"output not in UTF-8: {e}")
                self.logger.debug(f"stdout: {stdout!r}\nstderr: {stderr!r}")
                return "", stdout, stderr
            if (is_cluster_connection_error(str_stderr, include_interrupted=retry_interrupted)
                    and wait_for_cluster(deadline)):
                continue
            if report_exit:
                str_stderr += script_end_line(original_command, str_stdout) + exit_code_line(proc.returncode)
            return "", str_stdout, str_stderr

    def execute_command_in_pod_api(self, command, pod='', container='',
                                   timeout=CLUSTER_KUBECTL_TIMEOUT_SECONDS):
        """
        Execute a read-only shell command in a Pod through the Python client.

        About 0.26 s instead of 1.6 s for a kubectl process from the Windows
        host. The command runs as ``sh -c <command>`` without a local shell,
        so it needs no escaping for one (``$`` reaches the Pod as ``$``).

        Only for commands that are safe to repeat: whenever this path fails
        (no client, a rejected handshake, a broken connection, a timeout), the
        command runs again through :meth:`execute_command_in_pod`, with its
        outage handling. A rejected token (401) is renewed and tried once more
        here first.

        :param command: Shell command string.
        :param pod: Name of the target Pod.
        :param container: Container name within the Pod (optional).
        :param timeout: Seconds the command may run.
        :return: Tuple ``("", stdout_str, stderr_str)``, as :meth:`execute_command_in_pod`.
        """
        if not pod:
            return "", "", ""
        for attempt in range(2):
            if getattr(self, 'v1exec', None) is None:
                break
            kwargs = {'container': container} if container else {}
            started = time.monotonic()
            v1exec = None
            try:
                v1exec = self._take_exec_client()
                client = kubernetes_stream(
                    v1exec.connect_get_namespaced_pod_exec, pod, self.namespace,
                    command=['sh', '-c', command], stderr=True, stdin=False, stdout=True,
                    tty=False, _preload_content=False, **kwargs)
                try:
                    client.run_forever(timeout=timeout)
                    if client.is_open():
                        raise TimeoutError(f"command did not finish within {timeout}s")
                    stdout = client.read_stdout() or ""
                    stderr = client.read_stderr() or ""
                finally:
                    client.close()
                return "", stdout, stderr
            except ApiException as e:
                if attempt == 0 and 'Handshake status 401' in str(e.reason):
                    self._report_api_error("connect_get_namespaced_pod_exec", "401 Unauthorized")
                    self.cluster_access()
                    continue
                self.logger.debug(f'execute_command_in_pod_api({command}) failed, using kubectl: {e}')
                break
            except Exception as e:
                self.logger.debug(f'execute_command_in_pod_api({command}) failed, using kubectl: {e!r}')
                break
            finally:
                if v1exec is not None:
                    self._return_exec_client(v1exec)
                CALL_STATS.record_api(time.monotonic() - started)
        return self.execute_command_in_pod(command=command, pod=pod, container=container)

    def _take_exec_client(self):
        """Take an exec client no other thread uses at the moment.

        ``kubernetes.stream.stream()`` swaps the request method of its client
        while it opens the websocket, so two execs at the same time need two
        clients (one shared client with a lock made them queue: 8 threads got
        1.3x instead of 2x). Clients are kept in a free list and reused across
        loop passes, so there are only as many as execs ran at the same time;
        the first one is ``self.v1exec``. After :meth:`cluster_access` (a new
        ``self.v1exec``) the older clients are dropped.

        :return: A ``CoreV1Api`` for exec; give it back with :meth:`_return_exec_client`.
        """
        with self._exec_clients_current():
            if self._exec_clients_free:
                return self._exec_clients_free.pop()
        v1exec = kubernetes_client.CoreV1Api(api_client=self._new_api_client())
        with self._exec_clients_current():
            self._exec_clients_all.append(v1exec)
        return v1exec

    def _return_exec_client(self, v1exec) -> None:
        """Give back a client from :meth:`_take_exec_client` (dropped if :meth:`cluster_access` renewed the clients meanwhile).

        :param v1exec: The client.
        """
        with self._exec_clients_current():
            if any(v1exec is c for c in self._exec_clients_all) and not any(v1exec is c for c in self._exec_clients_free):
                self._exec_clients_free.append(v1exec)

    @contextlib.contextmanager
    def _exec_clients_current(self):
        """Hold the exec lock; start a new set of exec clients if ``self.v1exec`` changed.

        Sets ``_exec_clients_all`` (clients of the current ``self.v1exec``)
        and ``_exec_clients_free`` (those not in use).
        """
        with self.__dict__.setdefault('_exec_lock', threading.Lock()):
            if self.__dict__.get('_exec_clients_of') is not self.v1exec:
                self._exec_clients_of = self.v1exec
                self._exec_clients_all = [self.v1exec]
                self._exec_clients_free = [self.v1exec]
            yield

    def upload_file(self, filename_remote, filename_local, pod, container="dashboard",
                    max_retries: int = 3) -> str:
        """
        Upload a local file into a Pod container using ``kubectl cp``.

        On Windows the local path is converted to a UNC path first. The command
        itself is given ``--retries`` so kubectl resumes a truncated tar stream
        (see :data:`KUBECTL_CP_INTERNAL_RETRIES`) instead of failing outright.
        On top of that, this method retries the whole command up to
        ``max_retries`` times on transient failures (e.g. context deadline
        exceeded).  Raises ``RuntimeError`` if all attempts fail.

        ``filename_remote`` typically lives on a PVC also mounted by other pods
        (e.g. parallel benchmarker job pods reading ``/results/{code}/queries.config``
        from their own mount of the same volume). ``kubectl cp`` extracts its tar
        stream directly into the destination path, which is a truncate-then-write
        from the perspective of any other pod reading that path concurrently. To
        avoid a concurrent reader observing a partially-written (or empty) file,
        the upload lands at ``filename_remote + '.uploadtmp'`` first, then an
        ``mv`` executed inside the same pod performs an atomic rename into the
        final path -- rename is a single filesystem metadata operation, so any
        other pod's mount of the same PVC always sees either the previous
        complete file or the new complete file, never a truncated one.

        The rename is verified with a follow-up ``test -s`` inside the pod rather
        than trusted blindly: ``execute_command_in_pod()`` swallows exec failures
        (e.g. a transient RBAC/permission error on ``pods/exec``) by design, so an
        unchecked ``mv`` can silently fail while ``run_pod()`` goes on to submit
        the benchmarker Job believing the file is in place -- the pods then find
        nothing at their final path. A failed verification retries the whole
        upload (not just the rename), since the tmp file may also be gone.

        Directory uploads (``filename_local`` ending in ``/.``) skip the tmp path
        and rename and copy straight into ``filename_remote``. ``kubectl cp`` of a
        directory is a merge into the existing target -- files present only in
        the pod are kept -- which no single rename can do: ``rename()`` cannot
        replace a non-empty directory, and ``mv`` onto an existing directory
        moves the source *into* it instead. Such uploads are verified with
        ``test -d`` on the target.

        The remote directory is created with ``mkdir -p`` before the first
        upload into it (per Pod and container, in this process) and again
        before every retry: ``kubectl cp`` into a pod runs ``tar -C <dir>``,
        which fails hard on a missing directory. ``/results/{code}`` in
        particular is only created by benchmarking-job setup, so it does not
        exist when an experiment fails before any benchmarker job ran (e.g.
        during loading). The rename and its check run in one exec
        (``mv ... && test -s ... && echo UPLOAD_OK``), so a failed rename is
        never mistaken for an upload when an older file is in place.

        :param filename_remote: Destination path inside the container.
        :param filename_local: Source path on the local machine. A path ending
            in ``/.`` uploads the directory's contents.
        :param pod: Target Pod name.
        :param container: Target container name.  Defaults to ``dashboard``.
        :param max_retries: Maximum number of attempts before raising.
        :return: Output of the kubectl command.
        :raises RuntimeError: If every attempt returns a failure.
        """
        is_directory = filename_local.replace('\\', '/').endswith('/.')
        filename_local = to_unc(filename_local)
        if is_directory:
            filename_remote_target = filename_remote
            dir_remote = filename_remote.rstrip('/')
            verify = f"test -d '{filename_remote}' && echo UPLOAD_OK"
        else:
            filename_remote_target = filename_remote + '.uploadtmp'
            dir_remote = posixpath.dirname(filename_remote_target)
            verify = f"test -s '{filename_remote}' && echo UPLOAD_OK"
        if not is_directory:
            verify = f"mv '{filename_remote_target}' '{filename_remote}' && " + verify
        cmd = f'cp "{filename_local}" {pod}:{filename_remote_target} -c {container} --retries {KUBECTL_CP_INTERNAL_RETRIES}'
        for attempt in range(1, max_retries + 1):
            self._ensure_remote_dir(dir_remote, pod, container)
            result = self.kubectl(cmd)
            if result is not None:
                _, verify_stdout, _ = self.execute_command_in_pod(
                    command=verify, pod=pod, container=container)
                if 'UPLOAD_OK' in str(verify_stdout):
                    return result
                print(f"upload_file: upload could not be verified for "
                      f"{pod}:{filename_remote} (attempt {attempt}/{max_retries})")
            # the directory may be gone: create it again before the retry
            self._remote_dirs().discard((pod, container, dir_remote))
            if attempt < max_retries:
                print(f"upload_file: attempt {attempt}/{max_retries} failed, retrying in 10s ...")
                self.wait(10)
        raise RuntimeError(
            f'upload_file failed after {max_retries} attempts: '
            f'{filename_local} -> {pod}:{filename_remote}'
        )

    def _remote_dirs(self) -> set:
        """``(pod, container, directory)`` created by :meth:`_ensure_remote_dir` in this process."""
        return self.__dict__.setdefault('_created_remote_dirs', set())

    def _ensure_remote_dir(self, dir_remote, pod, container) -> None:
        """Create a directory in a Pod with ``mkdir -p``, once per Pod and container.

        :param dir_remote: Directory inside the container ('' does nothing).
        :param pod: Pod name.
        :param container: Container name.
        """
        if not dir_remote or (pod, container, dir_remote) in self._remote_dirs():
            return
        self.execute_command_in_pod(command=f"mkdir -p '{dir_remote}'", pod=pod, container=container)
        self._remote_dirs().add((pod, container, dir_remote))

    def upload_files(self, filenames_local, dir_remote, pod, container="dashboard",
                     max_retries: int = 3) -> str:
        """
        Upload several local files into one directory of a Pod container in two calls.

        Same guarantees as :meth:`upload_file` for each file: readers of the
        target directory see the old or the new complete file, never a partial
        one, and every file is checked to be in place. The files are copied
        into a fresh local folder, which ``kubectl cp`` creates as
        ``<dir_remote>/.upload-<id>`` (one call); one exec then renames each
        file into ``dir_remote`` (a rename on the same file system), removes
        the folder and checks every file (``test -s``). A failed attempt
        removes its staging folder and repeats everything.

        :param filenames_local: Paths of the local files; their base names are
            the names in ``dir_remote``.
        :param dir_remote: Target directory inside the container.
        :param pod: Target Pod name.
        :param container: Target container name.  Defaults to ``dashboard``.
        :param max_retries: Maximum number of attempts before raising.
        :return: Output of the ``kubectl cp`` command.
        :raises RuntimeError: If every attempt fails.
        """
        import shutil
        import tempfile
        import uuid
        names = [os.path.basename(filename) for filename in filenames_local]
        if len(set(names)) != len(names):
            raise ValueError(f"upload_files: file names must be unique: {names}")
        dir_remote = dir_remote.rstrip('/')
        for attempt in range(1, max_retries + 1):
            staging_remote = f"{dir_remote}/.upload-{uuid.uuid4().hex}"
            with tempfile.TemporaryDirectory() as staging_local:
                folder_local = os.path.join(staging_local, 'files')
                os.makedirs(folder_local)
                for filename in filenames_local:
                    try:
                        shutil.copyfile(filename, os.path.join(folder_local, os.path.basename(filename)))
                    except OSError as exc:
                        # as upload_file(), whose kubectl cp fails on a missing file
                        raise RuntimeError(f'upload_files failed: {filename} cannot be read ({exc})') from exc
                self._ensure_remote_dir(dir_remote, pod, container)
                result = self.kubectl(
                    f'cp "{to_unc(folder_local)}" {pod}:{staging_remote} -c {container} '
                    f'--retries {KUBECTL_CP_INTERNAL_RETRIES}')
            if result is not None:
                moves = [f"mv '{staging_remote}/{name}' '{dir_remote}/{name}'" for name in names]
                checks = [f"test -s '{dir_remote}/{name}'" for name in names]
                command = " && ".join(moves + [f"rmdir '{staging_remote}'"] + checks + ["echo UPLOAD_OK"])
                _, verify_stdout, _ = self.execute_command_in_pod(command=command, pod=pod, container=container)
                if 'UPLOAD_OK' in str(verify_stdout):
                    return result
                print(f"upload_files: upload could not be verified for {pod}:{dir_remote} {names} "
                      f"(attempt {attempt}/{max_retries})")
            # leftovers of this attempt; the directory may be gone, too
            self.execute_command_in_pod(command=f"rm -rf '{staging_remote}'", pod=pod, container=container)
            self._remote_dirs().discard((pod, container, dir_remote))
            if attempt < max_retries:
                print(f"upload_files: attempt {attempt}/{max_retries} failed, retrying in 10s ...")
                self.wait(10)
        raise RuntimeError(
            f'upload_files failed after {max_retries} attempts: {names} -> {pod}:{dir_remote}'
        )

    def download_file(self, filename_remote, filename_local, pod, container="dashboard",
                      max_retries: int = 3) -> str:
        """
        Download a file from a Pod container to the local machine using ``kubectl cp``.

        On Windows the local destination path is converted to a UNC path first.
        The command itself is given ``--retries`` so kubectl resumes a
        truncated tar stream (see :data:`KUBECTL_CP_INTERNAL_RETRIES`) instead
        of failing outright. On top of that, this method retries the whole
        command up to ``max_retries`` times on transient failures.  Raises
        ``RuntimeError`` if all attempts fail.

        :param filename_remote: Source path inside the container.
        :param filename_local: Destination path on the local machine.
        :param pod: Source Pod name.
        :param container: Source container name.  Defaults to ``dashboard``.
        :param max_retries: Maximum number of attempts before raising.
        :return: Output of the kubectl command.
        :raises RuntimeError: If every attempt returns a failure.
        """
        filename_local = to_unc(filename_local)
        cmd = f'cp {pod}:{filename_remote} "{filename_local}" -c {container} --retries {KUBECTL_CP_INTERNAL_RETRIES}'
        for attempt in range(1, max_retries + 1):
            result = self.kubectl(cmd)
            if result is not None:
                return result
            if attempt < max_retries:
                print(f"download_file: attempt {attempt}/{max_retries} failed, retrying in 10s ...")
                self.wait(10)
        raise RuntimeError(
            f'download_file failed after {max_retries} attempts: '
            f'{pod}:{filename_remote} -> {filename_local}'
        )

    def download_folder(self, folder_remote, folder_local, pod, container="dashboard",
                        max_retries: int = 3, archive_timeout: int = ARCHIVE_TIMEOUT_SECONDS) -> str:
        """
        Download the contents of a directory in a Pod container as one archive.

        ``kubectl cp`` of a directory sends every file through a single
        streamed tar and pays a per-file cost on the local side, which makes
        result folders with tens of thousands of small files slow enough to
        run into connection limits of the cluster's API endpoint. Instead, the
        directory is packed into one ``tar.gz`` inside the container, that
        single file is copied with :meth:`download_file`, unpacked locally with
        :mod:`tarfile` (so the same code works on Linux and Windows), and both
        archives are removed afterwards. Existing local files are overwritten,
        as with ``kubectl cp``.

        Packing is killed after ``archive_timeout`` seconds, since a read on
        the network file system behind the folder can hang indefinitely. A
        timeout raises ``RuntimeError``: a plain ``kubectl cp`` would read the
        same files and hang as well. If packing fails for another reason (e.g.
        no space left in ``/tmp``), the method falls back to a plain directory
        ``kubectl cp``.

        :param folder_remote: Source directory inside the container.
        :param folder_local: Destination directory on the local machine.
        :param pod: Source Pod name.
        :param container: Source container name.  Defaults to ``dashboard``.
        :param max_retries: Maximum number of copy attempts before raising.
        :param archive_timeout: Seconds after which packing is killed.
        :return: Output of the kubectl copy command.
        :raises RuntimeError: If packing times out or every copy attempt fails.
        """
        folder_remote = folder_remote.rstrip('/')
        if folder_remote.endswith('/.'):
            folder_remote = folder_remote[:-2]
        archive_name = 'bexhoma-download-' + posixpath.basename(folder_remote) + '.tar.gz'
        archive_remote = '/tmp/' + archive_name
        os.makedirs(folder_local, exist_ok=True)
        archive_local = os.path.join(folder_local, archive_name)
        ok_marker = 'BEXHOMA_ARCHIVE_OK'
        # a folder that was never written (e.g. no benchmarker pod ran) is nothing to download,
        # not a failure of packing; only an explicit answer skips it (a failed exec goes on as before)
        missing_marker = 'BEXHOMA_FOLDER_MISSING'
        _, stdout, _ = self.execute_command_in_pod(
            command=f"test -d {folder_remote} || echo {missing_marker}", pod=pod, container=container)
        if missing_marker in (stdout or ''):
            print(f"download_folder: {folder_remote} does not exist in pod {pod}, nothing to download")
            return ''
        # The exit status of timeout is not read back: a $? in the command
        # would be expanded by the local shell on Linux but not on Windows.
        # Elapsed time tells a timeout apart from other failures instead.
        start = time.monotonic()
        _, stdout, stderr = self.execute_command_in_pod(
            command=f"timeout -s KILL {archive_timeout} tar czf {archive_remote} -C {folder_remote} . && echo {ok_marker}",
            pod=pod, container=container)
        if ok_marker not in stdout:
            self.execute_command_in_pod(command=f"rm -f {archive_remote}", pod=pod, container=container)
            if time.monotonic() - start >= archive_timeout:
                raise RuntimeError(
                    f'download_folder: packing {folder_remote} in pod {pod} did not finish within '
                    f'{archive_timeout}s; a read on the volume behind it probably hangs'
                )
            print(f"download_folder: packing {folder_remote} in pod {pod} failed, falling back to plain copy: {stderr.strip()}")
            return self.download_file(filename_remote=folder_remote + '/.', filename_local=folder_local,
                                      pod=pod, container=container, max_retries=max_retries)
        try:
            result = self.download_file(filename_remote=archive_remote, filename_local=archive_local,
                                        pod=pod, container=container, max_retries=max_retries)
            with tarfile.open(archive_local, 'r:gz') as archive:
                if hasattr(tarfile, 'data_filter'):
                    archive.extractall(folder_local, filter='data')
                else:
                    root = os.path.realpath(folder_local)
                    for member in archive.getmembers():
                        target = os.path.realpath(os.path.join(root, member.name))
                        if os.path.commonpath([root, target]) != root:
                            raise RuntimeError(f'download_folder: unsafe path in archive: {member.name}')
                    archive.extractall(folder_local)
            return result
        finally:
            self.execute_command_in_pod(command=f"rm -f {archive_remote}", pod=pod, container=container)
            if os.path.isfile(archive_local):
                os.remove(archive_local)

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

    def pod_description(self, pod, container=''):
        """
        Return the ``kubectl describe pod`` output for a given Pod.

        The ``container`` parameter is accepted for API compatibility but is not
        forwarded to kubectl (describe is not container-sensitive).

        :param pod: Name of the Pod to describe.
        :param container: Ignored; kept for API compatibility.
        :return: kubectl output string.
        """
        container = ''  # describe pod is not container-sensitive
        if container:
            fullcommand = 'describe pod ' + pod + ' --container=' + container
        else:
            fullcommand = 'describe pod ' + pod
        return self.kubectl(fullcommand)

    def job_description(self, jobname):
        """
        Return the ``kubectl describe job`` output for a given Job.

        Unlike a Pod's describe, this captures the Job's own Events (e.g.
        ``SuccessfulCreate``/``BackoffLimitExceeded``) for every Pod the Job
        ever spawned -- including one that failed and was replaced, even
        after that Pod object itself has been garbage-collected.

        :param jobname: Name of the Job to describe.
        :return: kubectl output string.
        """
        return self.kubectl('describe job ' + jobname)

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
        return self.kubectl(fullcommand)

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
        names = self.kubectl_result('get pods ' + pod + ' -o jsonpath="{.status.containerStatuses[*].name}"')
        counts = self.kubectl_result('get pods ' + pod + ' -o jsonpath="{.status.containerStatuses[*].restartCount}"')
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
        names = self.kubectl('get pods ' + pod + ' -o jsonpath="{.status.containerStatuses[?(@.state.terminated)].name}"')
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
            output = self.kubectl('get pods ' + pod + ' -o jsonpath="{.status.' + statuses + '[*].state.waiting.reason}"')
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
        output = self.kubectl(fullcommand)
        # kubectl() returns None when the Pod is already gone (e.g. diagnostics
        # captured after the Job was deleted); treat that as "no containers".
        containers = output.split(" ") if output else []
        fullcommand = 'get pods ' + pod + ' -o jsonpath="{.spec.initContainers[*].name}"'
        output = self.kubectl(fullcommand)
        init_containers = output.split(" ") if output else []
        self.logger.debug(f"Pod {pod} has container {containers + init_containers}")
        return containers + init_containers

    @bounded_api_retry
    def get_jobs(self, app='', component='', experiment='', configuration='', client=''):
        """
        Return names of Jobs matching the given label selectors.

        :param app: ``app`` label value.  Defaults to ``self.appname``.
        :param component: ``component`` label value.
        :param experiment: ``experiment`` label value.
        :param configuration: ``configuration`` label value.
        :param client: ``client`` label value (legacy, may be unused).
        :return: List of Job names, or ``None`` on a 404 error.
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
        if client:
            label += ',client=' + client
        self.logger.debug(f'getJobs({label})')
        try:
            api_response = self.v1batches.list_namespaced_job(self.namespace, label_selector=label)
            if api_response.items:
                return [p.metadata.name for p in api_response.items]
            else:
                return []
        except ApiException as e:
            if e.status != 404:
                self._retry_after_api_error("list_namespaced_job", e, 'get_jobs')
                return self.get_jobs(
                    app=app, component=component, experiment=experiment,
                    configuration=configuration, client=client
                )

    @bounded_api_retry
    def get_jobs_labels(self, app='', component='', experiment='', configuration='', client=''):
        """
        Return a dict mapping Job name to label dict for Jobs matching the given selectors.

        :param app: ``app`` label value.  Defaults to ``self.appname``.
        :param component: ``component`` label value.
        :param experiment: ``experiment`` label value.
        :param configuration: ``configuration`` label value.
        :param client: ``client`` label value (legacy).
        :return: Dict ``{job_name: labels_dict}``, or ``[]`` if no Jobs found.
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
        if client:
            label += ',client=' + client
        self.logger.debug('get_jobs_labels ' + label)
        job_labels = {}
        try:
            api_response = self.v1batches.list_namespaced_job(self.namespace, label_selector=label)
            if api_response.items:
                for item in api_response.items:
                    job_labels[item.metadata.name] = item.metadata.labels
                return job_labels
            else:
                return []
        except ApiException as e:
            if e.status != 404:
                self._retry_after_api_error("list_namespaced_job", e, 'get_jobs_labels')
                return self.get_jobs_labels(
                    app=app, component=component, experiment=experiment,
                    configuration=configuration, client=client
                )

    @bounded_api_retry
    def get_job_status(self, jobname='', app='', component='', experiment='', configuration='', client=''):
        """
        Return the completion status of a Job.

        If ``jobname`` is empty, the first Job matching the given selectors is used.
        Returns ``True`` if the completion count has been reached, ``0`` if
        in-progress or on error, ``"no job"`` if no matching Job was found.

        :param jobname: Name of the Job (optional).
        :param app: ``app`` label value.  Defaults to ``self.appname``.
        :param component: ``component`` label value.
        :param experiment: ``experiment`` label value.
        :param configuration: ``configuration`` label value.
        :param client: ``client`` label value (legacy).
        :return: ``True``, ``0``, or ``"no job"``.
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
        if client:
            label += ',client=' + client
        self.logger.debug('getJobStatus ' + label)
        try:
            if not jobname:
                jobs = self.get_jobs(
                    app=app, component=component, experiment=experiment,
                    configuration=configuration, client=client
                )
                if not jobs:
                    return "no job"
                jobname = jobs[0]
            api_response = self.v1batches.read_namespaced_job_status(jobname, self.namespace)
            self.logger.debug(f"api_response.spec.completions {api_response.spec.completions}")
            self.logger.debug(f"api_response.status.succeeded {api_response.status.succeeded}")
            if (
                api_response.status.succeeded is not None
                and api_response.spec.completions <= api_response.status.succeeded
            ):
                self.logger.debug("Number of completions reached")
                return True
            if (
                api_response.status.succeeded is not None
                and api_response.status.succeeded > 0
                and api_response.status.conditions is not None
                and api_response.status.conditions
            ):
                self.logger.debug(api_response.status.conditions[0].type)
                return api_response.status.conditions[0].type == 'Complete'
            else:
                return 0
        except ApiException as e:
            if e.status != 404:
                self._retry_after_api_error("read_namespaced_job_status", e, 'get_job_status')
                return self.get_job_status(
                    jobname=jobname, app=app, component=component, experiment=experiment,
                    configuration=configuration, client=client
                )
            else:
                return 0

    @bounded_api_retry
    def get_job_failed(self, jobname: str) -> bool:
        """Return whether a Job has reached Kubernetes' terminal Failed condition.

        :param jobname: Name of the Job to inspect.
        :return: ``True`` only for a terminal ``Failed=True`` condition.
        :rtype: bool
        """
        try:
            response = self.v1batches.read_namespaced_job_status(
                jobname, self.namespace
            )
            conditions = getattr(response.status, 'conditions', None) or []
            return any(
                condition.type == 'Failed'
                and condition.status in (True, 'True')
                for condition in conditions
            )
        except ApiException as error:
            if error.status != 404:
                self._retry_after_api_error("read_namespaced_job_status for get_job_failed", error, 'get_job_failed')
                return self.get_job_failed(jobname)
            return False

    @bounded_api_retry
    def delete_job(self, jobname='', app='', component='', experiment='', configuration='', client=''):
        """
        Delete a Job by name or by matching label selectors.

        If ``jobname`` is empty, the first Job matching the given selectors is deleted.

        :param jobname: Name of the Job to delete (optional).
        :param app: ``app`` label value.  Defaults to ``self.appname``.
        :param component: ``component`` label value.
        :param experiment: ``experiment`` label value.
        :param configuration: ``configuration`` label value.
        :param client: ``client`` label value (legacy).
        :return: ``True`` on success, or ``None`` if the Job was not found.
        """
        self.logger.debug('Kubernetes.delete_job()')
        try:
            if not jobname:
                jobs = self.get_jobs(
                    app=app, component=component, experiment=experiment,
                    configuration=configuration, client=client
                )
                jobname = jobs[0]
            self.logger.debug(f'Kubernetes.delete_job({jobname})')
            # The API default for Jobs is to orphan their pods (kubectl cascades, the
            # client does not): e.g. a completed cluster-init pod outlived its SUT.
            self.v1batches.delete_namespaced_job(
                jobname, self.namespace, propagation_policy='Background')
            return True
        except ApiException as e:
            if e.status != 404:
                self._retry_after_api_error("delete_namespaced_job", e, 'delete_job')
                return self.delete_job(
                    jobname=jobname, app=app, component=component, experiment=experiment,
                    configuration=configuration, client=client
                )

    @bounded_api_retry
    def delete_job_pods(self, jobname='', app='', component='', experiment='', configuration='', client=''):
        """
        Delete all Pods of a Job identified by name or by matching label selectors.

        If ``jobname`` is empty, all Pods matching the given selectors are deleted
        individually by recursing with their names.

        :param jobname: Pod or Job name (optional).
        :param app: ``app`` label value.  Defaults to ``self.appname``.
        :param component: ``component`` label value.
        :param experiment: ``experiment`` label value.
        :param configuration: ``configuration`` label value.
        :param client: ``client`` label value (legacy).
        """
        self.logger.debug('Kubernetes.delete_job_pods()')
        body = kubernetes_client.V1DeleteOptions()
        try:
            if not jobname:
                pods = self.get_job_pods(
                    app=app, component=component, experiment=experiment,
                    configuration=configuration, client=client
                )
                if pods:
                    for pod in pods:
                        self.delete_job_pods(
                            jobname=pod, app=app, component=component, experiment=experiment,
                            configuration=configuration, client=client
                        )
                    return
            self.logger.debug(f'Kubernetes.delete_job_pods({jobname})')
            self.v1core.delete_namespaced_pod(jobname, self.namespace, body=body)
        except ApiException as e:
            if e.status != 404:
                self._retry_after_api_error("delete_namespaced_pod", e, 'delete_job_pods')
                return self.delete_job_pods(
                    jobname=jobname, app=app, component=component, experiment=experiment,
                    configuration=configuration, client=client
                )

    @bounded_api_retry
    def get_job_pods(self, app='', component='', experiment='', configuration='', client='', jobname=''):
        """
        Return names of Pods belonging to Jobs matching the given label selectors.

        :param app: ``app`` label value.  Defaults to ``self.appname``.
        :param component: ``component`` label value.
        :param experiment: ``experiment`` label value.
        :param configuration: ``configuration`` label value.
        :param client: ``client`` label value (legacy).
        :param jobname: Only the pods of this Job (``job-name`` label, set by Kubernetes).
        :return: List of Pod names, or ``None`` on a 404 error.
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
        if client:
            label += ',client=' + client
        if jobname:
            label += ',job-name=' + jobname
        self.logger.debug('getJobPods ' + label)
        try:
            api_response = self.v1core.list_namespaced_pod(self.namespace, label_selector=label)
            if api_response.items:
                return [p.metadata.name for p in api_response.items]
            else:
                return []
        except ApiException as e:
            if e.status != 404:
                self._retry_after_api_error("list_namespaced_pod for getJobPods", e, 'get_job_pods')
                return self.get_job_pods(
                    app=app, component=component, experiment=experiment,
                    configuration=configuration, client=client, jobname=jobname
                )

    def get_dashboard_name(self, app='', component='dashboard'):
        """
        Build a canonical name string for the dashboard component.

        :param app: App name.  Defaults to ``self.appname``.
        :param component: Component label.  Defaults to ``dashboard``.
        :return: Name string in the format ``<app>_<component>``.
        """
        if not app:
            app = self.appname
        name = f"{app}_{component}"
        self.logger.debug(f'Kubernetes.get_dashboard_name({name})')
        return name

    def get_messagequeue_name(self, app='', component='messagequeue'):
        """
        Build a canonical name string for the message-queue component.

        :param app: App name.  Defaults to ``self.appname``.
        :param component: Component label.  Defaults to ``messagequeue``.
        :return: Name string in the format ``<app>_<component>``.
        """
        if not app:
            app = self.appname
        name = f"{app}_{component}"
        self.logger.debug(f'Kubernetes.create_messagequeue({name})')
        return name

    def is_dashboard_running(self):
        """
        Return whether the dashboard Pod exists and is in the ``Running`` phase.

        :return: ``True`` if the dashboard is running.
        """
        pod_dashboard = self.get_dashboard_pod_name(app=self.appname, component='dashboard')
        if pod_dashboard:
            self.logger.debug('Kubernetes.is_dashboard_running()=exists')
            status = self.get_pod_status(pod_dashboard)
            if status == "Running":
                self.logger.debug('Kubernetes.is_dashboard_running() is running')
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
            print(f"{'Dashboard':30s}: is running")
            return
        print(f"{'Dashboard':30s}: is starting...", end="", flush=True)
        deployment = 'deploymenttemplate-bexhoma-dashboard.yml'
        self.get_dashboard_name(app, component)
        self.logger.debug(f'Kubernetes.start_dashboard({deployment})')
        self.create_object_from_file(self.yamlfolder + deployment)
        while not self.is_dashboard_running():
            self.wait(10, silent=True)
        print("done")

    def is_monitoring_healthy(self):
        """
        Probe Prometheus by issuing a ``query_range`` request from inside the dashboard pod.

        Queries ``sum(node_memory_MemTotal_bytes)`` over a 5-minute window ending
        4 minutes ago.  Returns ``True`` if Prometheus responds with HTTP 200.

        :return: ``True`` if Prometheus is reachable and healthy.
        """
        self.logger.debug('Kubernetes.is_monitoring_healthy()')
        config_k8s = self.config['credentials']['k8s']
        if 'service_monitoring' in config_k8s['monitor']:
            url = config_k8s['monitor']['service_monitoring'].format(
                namespace=self.namespace, service="monitoring"
            )
            query = "sum(node_memory_MemTotal_bytes)"
            safe_query = urllib.parse.quote_plus(query)
            try:
                pod_dashboard = self.get_dashboard_pod_name()
                self.logger.debug(f'Inside pod {pod_dashboard}')
                now = datetime.now(timezone.utc).replace(tzinfo=None)
                start = now - timedelta(seconds=300)
                end = now - timedelta(seconds=240)
                query_url = (
                    f"{url}query_range?query={safe_query}"
                    f"&start={int(start.timestamp())}&end={int(end.timestamp())}&step=60"
                )
                self.logger.debug(f'Test URL {query_url}')
                command = f"curl -L --max-time 10 -is '{query_url}' | head -n 1 | cut -d ' ' -f2"
                self.logger.debug(f'Command {command}')
                _, stdout, _ = self.execute_command_in_pod(
                    pod=pod_dashboard, command=command, container="dashboard"
                )
                status = stdout
                self.logger.debug(f'Status {status}')
                if status:
                    return int(status) == 200
                return False
            except Exception as e:
                print(e)
                return False

    def start_monitoring_cluster(self, app='', component='monitoring'):
        """
        Make sure cluster-wide system metrics exist: a preinstalled Prometheus, or else the cAdvisor daemonset.

        Waits up to 100 seconds for an existing Prometheus to become healthy before
        deploying the daemonset.  Manifest template: ``daemonsettemplate-monitoring.yml``.
        The daemonset is scraped by the per-experiment Prometheus.
        Used by ``-m`` and ``-mc`` alike; :attr:`monitor_cluster_active` tells them apart.

        :param app: App name (unused; kept for API consistency).
        :param component: Component label.  Defaults to ``monitoring``.
        """
        self.monitor_cluster_exists = self.is_monitoring_healthy()
        if self.monitor_cluster_exists:
            return
        # Give an existing Prometheus up to 100 s to become healthy before deploying
        for _ in range(10):
            self.wait(10, silent=True)
            self.monitor_cluster_exists = self.is_monitoring_healthy()
            if self.monitor_cluster_exists:
                return
        endpoints = self.get_service_endpoints(service_name="bexhoma-service-monitoring-default")
        if endpoints:
            self.logger.debug('Kubernetes.start_monitoring_cluster()=exists')
            print(f"{'Cluster monitoring':30s}: is running")
            return
        self.logger.debug('Kubernetes.start_monitoring_cluster()=deploy')
        deployment = 'daemonsettemplate-monitoring.yml'
        self.create_object_from_file(self.yamlfolder + deployment)
        print(f"{'Cluster monitoring':30s}: starting...")
        while not len(self.get_service_endpoints(service_name="bexhoma-service-monitoring-default")):
            self.wait(10, silent=True)
        print("done")

    def is_messagequeue_running(self, component='messagequeue'):
        """
        Return whether the message-queue Pod exists and is in the ``Running`` phase.

        :param component: Component label to query.  Defaults to ``messagequeue``.
        :return: ``True`` if the message queue is running.
        """
        pods_messagequeue = self.get_pods(component=component)
        if pods_messagequeue:
            pod_messagequeue = pods_messagequeue[0]
            self.logger.debug('Kubernetes.is_messagequeue_running()=exists')
            status = self.get_pod_status(pod_messagequeue)
            if status == "Running":
                self.logger.debug('Kubernetes.is_messagequeue_running() is running')
                return True
        return False

    def start_messagequeue(self, app='', component='messagequeue'):
        """
        Start the message-queue Deployment if not already running.

        Manifest template: ``deploymenttemplate-bexhoma-messagequeue.yml``.

        :param app: App name passed to :meth:`get_messagequeue_name`.
        :param component: Component label.  Defaults to ``messagequeue``.
        """
        pods_messagequeue = self.get_pods(component=component)
        if pods_messagequeue:
            self.logger.debug('Kubernetes.start_messagequeue()=exists')
            print(f"{'Message Queue':30s}: is running")
            return
        print(f"{'Message Queue':30s}: is starting...", end="", flush=True)
        deployment = 'deploymenttemplate-bexhoma-messagequeue.yml'
        self.get_messagequeue_name(app, component)
        self.logger.debug(f'Kubernetes.start_messagequeue({deployment})')
        self.create_object_from_file(self.yamlfolder + deployment)
        while not self.is_messagequeue_running():
            self.wait(10, silent=True)
        print("done")

    def start_datadir(self):
        """
        Provision the shared data-source PVC if it does not exist.

        The PVC is used by data-generator pods for writing and by loader pods
        for reading.  Manifest template: ``pvc-bexhoma-data.yml``.
        """
        app = self.appname
        pvcs = self.get_pvc(app=app, component='data-source', experiment='', configuration='')
        if pvcs:
            print(f"{'Data Directory':30s}: is running")
            return
        print(f"{'Data Directory':30s}: is starting...", end="", flush=True)
        deployment = 'pvc-bexhoma-data.yml'
        self.create_object_from_file(self.yamlfolder + deployment)
        while not len(self.get_pvc(app=app, component='data-source', experiment='', configuration='')):
            self.wait(10, silent=True)
        print("done")

    def start_resultdir(self):
        """
        Provision the shared results PVC if it does not exist.

        Benchmarker pods write results here; the evaluator pod reads from here.
        Collected metrics are also stored here.
        Manifest template: ``pvc-bexhoma-results.yml``.
        """
        app = self.appname
        pvcs = self.get_pvc(app=app, component='results', experiment='', configuration='')
        if pvcs:
            print(f"{'Result Directory':30s}: is running")
            return
        print(f"{'Result Directory':30s}: is starting...", end="", flush=True)
        deployment = 'pvc-bexhoma-results.yml'
        self.create_object_from_file(self.yamlfolder + deployment)
        while not len(self.get_pvc(app=app, component='results', experiment='', configuration='')):
            self.wait(10, silent=True)
        print("done")

    def get_dashboard_pod_name(self, app='', component='dashboard'):
        """
        Return the name of the dashboard Pod, or ``""`` if none exists.

        :param app: App name (passed to :meth:`get_pods`; unused if empty).
        :param component: Component label.  Defaults to ``dashboard``.
        :return: Pod name string, or ``""`` if no dashboard Pod was found.
        """
        pods_dashboard = self.get_pods(component=component)
        if pods_dashboard:
            self.logger.debug('Kubernetes.get_dashboard_pod_name()=exists')
            return pods_dashboard[0]
        self.logger.debug('Kubernetes.get_dashboard_pod_name()=not exists')
        return ""

    def restart_dashboard(self, app='', component='dashboard'):
        """
        Force-restart the dashboard by deleting its Pod (Kubernetes will recreate it).

        :param app: App name (passed to :meth:`get_dashboard_pod_name`).
        :param component: Component label.  Defaults to ``dashboard``.
        """
        self.logger.debug('Kubernetes.restart_dashboard()')
        pod_dashboard = self.get_dashboard_pod_name(app=app, component=component)
        if pod_dashboard:
            self.delete_pod(pod_dashboard)

    def stop_dashboard(self, app='', component='dashboard'):
        """
        Stop the dashboard Deployment and its Service if running.

        :param app: ``app`` label value.  Defaults to ``self.appname`` via sub-calls.
        :param component: ``component`` label value.  Defaults to ``dashboard``.
        """
        self.logger.debug('Kubernetes.stop_dashboard()')
        if not len(self.get_dashboard_pod_name()):
            print(f"{'Dashboard':30s}: is not running")
            return
        print(f"{'Dashboard':30s}: is stopping...", end="", flush=True)
        for deployment in self.get_deployments(app=app, component=component):
            self.delete_deployment(deployment)
        for service in self.get_services(app=app, component=component):
            self.delete_service(service)
        while self.is_dashboard_running():
            self.wait(10, silent=True)
        print("done")

    def stop_messagequeue(self, app='', component='messagequeue'):
        """
        Stop the message-queue Deployment and its Service if running.

        :param app: ``app`` label value.  Defaults to ``self.appname`` via sub-calls.
        :param component: ``component`` label value.  Defaults to ``messagequeue``.
        """
        self.logger.debug('Kubernetes.stop_messagequeue()')
        if not self.is_messagequeue_running(component=component):
            print(f"{'Message Queue':30s}: is not running")
            return
        print(f"{'Message Queue':30s}: is stopping...", end="", flush=True)
        for deployment in self.get_deployments(app=app, component=component):
            self.delete_deployment(deployment)
        for service in self.get_services(app=app, component=component):
            self.delete_service(service)
        while self.is_messagequeue_running(component=component):
            self.wait(10, silent=True)
        print("done")

    def stop_loading(self, experiment='', configuration=''):
        """
        Stop all loading Jobs and their Pods in the cluster.

        :param experiment: Filter by experiment code (optional).
        :param configuration: Filter by DBMS configuration name (optional).
        """
        app = self.appname
        component = 'loading'
        jobs = self.get_jobs(app, component, experiment, configuration)
        for job in jobs:
            success = self.get_job_status(job)
            print(job, success)
            self.delete_job(job)
        pods = self.get_job_pods(app, component, experiment, configuration)
        for pod in pods:
            status = self.get_pod_status(pod)
            print(pod, status)
            self.delete_pod(pod)

    def stop_monitoring(self, app='', component='monitoring', experiment='', configuration=''):
        """
        Stop all monitoring Deployments and their Services in the cluster.

        :param app: ``app`` label value.
        :param component: Component label.  Defaults to ``monitoring``.
        :param experiment: Filter by experiment code (optional).
        :param configuration: Filter by DBMS configuration name (optional).
        """
        for deployment in self.get_deployments(
            app=app, component=component, experiment=experiment, configuration=configuration
        ):
            self.delete_deployment(deployment)
        for service in self.get_services(
            app=app, component=component, experiment=experiment, configuration=configuration
        ):
            self.delete_service(service)

    def stop_sut(self, app='', component='sut', experiment='', configuration=''):
        """
        Stop all SUT Deployments, StatefulSets, and Services in the cluster.

        When ``component='sut'``, worker and pool sub-components are recursively stopped.

        :param app: ``app`` label value.
        :param component: Component label.  Defaults to ``sut``.
        :param experiment: Filter by experiment code (optional).
        :param configuration: Filter by DBMS configuration name (optional).
        """
        for deployment in self.get_deployments(
            app=app, component=component, experiment=experiment, configuration=configuration
        ):
            self.delete_deployment(deployment)
        for service in self.get_services(
            app=app, component=component, experiment=experiment, configuration=configuration
        ):
            self.delete_service(service)
        for stateful_set in self.get_stateful_sets(
            app=app, component=component, experiment=experiment, configuration=configuration
        ):
            self.delete_stateful_set(stateful_set)
        if component == 'sut':
            self.stop_sut(app=app, component='worker', experiment=experiment, configuration=configuration)
            self.stop_sut(app=app, component='pool', experiment=experiment, configuration=configuration)

    def stop_benchmarker(self, experiment='', configuration=''):
        """
        Stop all benchmarker Jobs and their Pods in the cluster.

        :param experiment: Filter by experiment code (optional).
        :param configuration: Filter by DBMS configuration name (optional).
        """
        app = self.appname
        component = 'benchmarker'
        jobs = self.get_jobs(app, component, experiment, configuration)
        for job in jobs:
            success = self.get_job_status(job)
            print(job, success)
            self.delete_job(job)
        pods = self.get_job_pods(app, component, experiment, configuration)
        for pod in pods:
            status = self.get_pod_status(pod)
            print(pod, status)
            self.delete_pod(pod)

    def forward_dashboard_ports(self):
        """
        Forward the dashboard Pod's ports (8050 and 8888) to localhost.

        Port 8050 is the DBMSBenchmarker result dashboard; port 8888 is Jupyter.
        """
        print("forward_dashboard_ports")
        pod_dashboard = self.get_dashboard_pod_name(component='dashboard')
        if pod_dashboard:
            fullcommand = f'port-forward pod/{pod_dashboard} 8050:8050 8888:8888 --address 0.0.0.0'
            self._port_forward(fullcommand)

    def _port_forward(self, command) -> bool:
        """
        Run a ``kubectl port-forward`` until it ends, and say why when it fails.

        Not through :meth:`kubectl`: a port forward runs until it is stopped,
        so the timeout of a kubectl call would end it after
        :data:`CLUSTER_KUBECTL_TIMEOUT_SECONDS`.

        :param command: kubectl subcommand, ``port-forward ...``.
        :return: Whether kubectl ended without an error.
        """
        fullcommand = f'kubectl --context {self.context} {command}'
        self.logger.debug(f'Kubernetes._port_forward({fullcommand})')
        result = start_process(subprocess.run, fullcommand, shell=True, stderr=subprocess.PIPE)
        if result.returncode == 0:
            return True
        print(f"ERROR: kubectl {command} ended with exit code {result.returncode}: "
              f"{' '.join(decode_output(result.stderr or b'').split())[:300]}")
        return False

    @staticmethod
    def find_free_local_port(base_port, tries=100, address='0.0.0.0'):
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
        print("forward_sut_port")
        if experiment is None:
            experiment = ''
        if configuration is None:
            configuration = ''
        pods_master = self.get_services(
            component='sut', experiment=experiment, configuration=configuration
        )
        if pods_master:
            pod_master = pods_master[0]
            port = self.find_free_local_port(self.port)
            if port is None:
                print(f"ERROR: No free local port from {self.port} on")
                return
            print(f"Connect to {pod_master} via localhost:{port}")
            fullcommand = f'port-forward svc/{pod_master} {port}:port-dbms --address 0.0.0.0'
            self._port_forward(fullcommand)

    def add_to_messagequeue(self, queue, data):
        """
        Push ``data`` onto the tail of a Redis list (message queue).

        :param queue: Redis key (queue name).
        :param data: Value to push onto the queue.
        :return: Resulting list length reported by ``RPUSH``, or ``None`` if
            the reply could not be parsed as an integer (e.g. the command
            failed and returned no numeric reply).
        :rtype: int or None
        """
        pods_messagequeue = self.get_pods(component='messagequeue')
        if pods_messagequeue:
            pod_messagequeue = pods_messagequeue[0]
        else:
            pod_messagequeue = 'bexhoma-messagequeue-5ff94984ff-mv9zn'
        self.logger.debug(f"I am using messagequeue {pod_messagequeue}")
        mq_command = f'redis-cli rpush {queue} {data} '
        _, stdout, _ = self.execute_command_in_pod(command=mq_command, pod=pod_messagequeue)
        try:
            return int(stdout.strip())
        except (TypeError, ValueError):
            return None

    def delete_messagequeue_key(self, queue):
        """
        Delete a Redis key.

        Used to clear a message queue before repopulating it, so that any
        leftover entries from an earlier (e.g. crashed or retried) population
        attempt cannot desynchronise the 1..N chunk assignment handed out to
        a fresh batch of pods.

        :param queue: Redis key to delete.
        """
        pods_messagequeue = self.get_pods(component='messagequeue')
        if pods_messagequeue:
            pod_messagequeue = pods_messagequeue[0]
        else:
            pod_messagequeue = 'bexhoma-messagequeue-5ff94984ff-mv9zn'
        self.logger.debug(f"I am using messagequeue {pod_messagequeue}")
        mq_command = f'redis-cli del {queue} '
        self.execute_command_in_pod(command=mq_command, pod=pod_messagequeue)

    def _messagequeue_pod(self) -> str:
        """Name of the Redis (message queue) pod."""
        pods_messagequeue = self.get_pods(component='messagequeue')
        if pods_messagequeue:
            pod_messagequeue = pods_messagequeue[0]
        else:
            pod_messagequeue = 'bexhoma-messagequeue-5ff94984ff-mv9zn'
        self.logger.debug(f"I am using messagequeue {pod_messagequeue}")
        return pod_messagequeue

    def refill_messagequeue(self, queue: str, length: int):
        """
        Clear a Redis list and push ``1..length`` onto it, in one exec.

        ``RPUSH`` of all numbers at once is atomic, and the command as a whole
        always leaves the same list, so it is safe to repeat.

        :param queue: Redis key (queue name).
        :param length: Number of chunk numbers to push.
        :return: List length reported by ``RPUSH``, or ``None`` if unreadable.
        :rtype: int or None
        """
        numbers = ' '.join(str(i) for i in range(1, length + 1))
        mq_command = f'redis-cli del {queue} > /dev/null && redis-cli rpush {queue} {numbers}'
        _, stdout, _ = self.execute_command_in_pod_api(command=mq_command, pod=self._messagequeue_pod())
        try:
            return int(str(stdout).strip().splitlines()[-1])
        except (TypeError, ValueError, IndexError):
            return None

    def set_messagequeue_values(self, values: dict) -> None:
        """
        Set several Redis keys to string values in one exec (``MSET``).

        Values are single-quoted as :meth:`set_pod_config` quotes them. If the
        reply is not ``OK``, every key is set on its own instead, as before.

        :param values: Redis key to value (str; a dict is stored as JSON).
        """
        if not values:
            return
        values = {key: (json.dumps(value) if isinstance(value, dict) else str(value))
                  for key, value in values.items()}

        def quoted(value: str) -> str:
            return "'" + value.replace("'", "'\\''") + "'"

        pod_messagequeue = self._messagequeue_pod()
        pairs = ' '.join(f"{key} {quoted(value)}" for key, value in values.items())
        _, stdout, _ = self.execute_command_in_pod_api(command=f"redis-cli mset {pairs}", pod=pod_messagequeue)
        if str(stdout).strip() == 'OK':
            return
        print(f"set_messagequeue_values: MSET of {len(values)} keys not confirmed ({str(stdout).strip()!r}), setting them one by one")
        for key, value in values.items():
            self.execute_command_in_pod(command=f"redis-cli set {key} {quoted(value)}", pod=pod_messagequeue)

    def fill_messagequeue(self, queue: str, length: int) -> None:
        """
        Replace a message queue's contents with the chunk numbers ``1..length``.

        Each parallel job pod pops one number to learn which chunk it owns, so
        the queue must hold exactly ``length`` items. ``refill_messagequeue``
        clears and fills the queue in one exec and swallows a failed exec
        (reports ``None``), so a dropped cluster connection would otherwise
        leave the queue short and one pod without a chunk. A wrong final
        length is therefore retried from a cleared queue, up to
        :data:`MESSAGEQUEUE_FILL_MAX_ATTEMPTS` times.

        :param queue: Redis key (queue name).
        :param length: Number of chunk numbers to push.
        :raises RuntimeError: If the queue never reaches ``length`` items.
        """
        pushed_length = None
        for attempt in range(1, MESSAGEQUEUE_FILL_MAX_ATTEMPTS + 1):
            pushed_length = self.refill_messagequeue(queue=queue, length=length)
            if pushed_length == length:
                return
            if attempt < MESSAGEQUEUE_FILL_MAX_ATTEMPTS:
                print(f"fill_messagequeue: queue {queue} has length {pushed_length} "
                      f"after pushing {length} entries (attempt "
                      f"{attempt}/{MESSAGEQUEUE_FILL_MAX_ATTEMPTS}), retrying in "
                      f"{MESSAGEQUEUE_FILL_RETRY_SECONDS}s ...")
                self.wait(MESSAGEQUEUE_FILL_RETRY_SECONDS)
        raise RuntimeError(
            f"Chunk-assignment queue {queue} has length {pushed_length} after "
            f"pushing {length} entries in {MESSAGEQUEUE_FILL_MAX_ATTEMPTS} attempts; "
            f"refusing to start its job, as its pods would race on a corrupted "
            f"chunk assignment."
        )

    def set_pod_counter(self, queue, value=0):
        """
        Set a Redis key to an integer value (used as a pod-count synchronisation counter).

        :param queue: Redis key to set.
        :param value: Integer value to assign.  Defaults to ``0``.
        """
        mq_command = f'redis-cli set {queue} {value} '
        # setting the same value again is harmless, so the API path may repeat it
        self.execute_command_in_pod_api(command=mq_command, pod=self._messagequeue_pod())

    def get_pod_counter(self, queue: str) -> int | None:
        """
        Read a pod-count synchronisation counter from Redis.

        :param queue: Redis key to read.
        :return: Current counter value, or ``None`` if the key is missing or
            the reply could not be read.
        :rtype: int or None
        """
        mq_command = f'redis-cli get {queue} '
        _, stdout, _ = self.execute_command_in_pod_api(command=mq_command, pod=self._messagequeue_pod())
        try:
            return int(stdout.strip())
        except (TypeError, ValueError, AttributeError):
            return None

    def set_pod_config(self, key: str, config: dict) -> None:
        """
        Store per-pod configuration as a JSON string in Redis.

        The JSON object is stored at ``key`` and can be retrieved by shell
        scripts running inside pods using ``redis-cli get <key>``.  The value
        is then expanded into ``BEXHOMA_POD_``-prefixed environment variables
        by ``bexhoma-pod-env.sh``.

        :param key: Redis key to store the configuration under.
        :type key: str
        :param config: Dict mapping parameter names to their values.
        :type config: dict
        """
        pods_messagequeue = self.get_pods(component='messagequeue')
        if pods_messagequeue:
            pod_messagequeue = pods_messagequeue[0]
        else:
            pod_messagequeue = 'bexhoma-messagequeue-5ff94984ff-mv9zn'
        self.logger.debug(f"I am using messagequeue {pod_messagequeue}")
        json_str = json.dumps(config)
        # Escape single quotes so the JSON can be safely wrapped in single quotes
        escaped = json_str.replace("'", "'\\''")
        mq_command = f"redis-cli set {key} '{escaped}'"
        self.execute_command_in_pod(command=mq_command, pod=pod_messagequeue)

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
        endpoints_raw = self.kubectl(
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


    def add_experiment(self, experiment):
        """
        Append an experiment object to this cluster's experiment list.

        :param experiment: Experiment object to add.
        """
        self.experiments.append(experiment)

    def _pod_label(self, pod_name, number=None):
        """
        Build the filename base for a pod's stored log/description files.

        Inserts ``number`` (the experiment-run index) directly after the
        experiment code segment of ``pod_name`` — e.g.
        ``bexhoma-sut-postgresql-32gi-1784910886-3-7bd45c7b95-pwzkz`` — so
        SUT log/describe filenames follow the same
        ``<configuration>-<code>-<experiment_run>-...`` scheme already used
        for job manifest filenames, instead of trailing it after
        Kubernetes' own pod-hash/random suffix.

        :param pod_name: Name of the Pod, as assigned by Kubernetes.
        :param number: Optional experiment-run index.
        :return: ``pod_name`` with ``number`` spliced in after the experiment code.
        :rtype: str
        """
        if number is None:
            return pod_name
        code = str(self.code)
        prefix, separator, suffix = pod_name.partition(code)
        if not separator:
            return f"{pod_name}-{number}"
        return f"{prefix}{code}-{number}{suffix}"

    def store_pod_description(self, pod_name, container='', number=None):
        """
        Fetch and persist ``kubectl describe pod`` output to the result folder.

        The file is not overwritten if it already exists.  Up to 10 retries are
        attempted in case of transient kubectl failures.

        :param pod_name: Name of the Pod to describe.
        :param container: Accepted for API compatibility but ignored — ``kubectl describe``
            is not container-sensitive.
        :param number: Optional experiment-run index, spliced into the filename
            directly after the experiment code — see :meth:`_pod_label`.
        """
        resultfolder = self.config['benchmarker']['resultfolder'].replace("\\", "/").replace("C:", "")
        pod_label = self._pod_label(pod_name, number)
        filename_log = f"{resultfolder}/{self.code}/{pod_label}.describe.log"
        if not os.path.isfile(filename_log):
            attempt = 1
            while attempt < 10:
                stdout = self.pod_description(pod_name, container)
                if stdout:
                    with open(filename_log, "w", encoding='utf-8') as f:
                        f.write(stdout)
                    return
                else:
                    attempt += 1

    def store_job_description(self, jobname):
        """
        Fetch and persist ``kubectl describe job`` output to the result folder.

        The file is not overwritten if it already exists. Up to 10 retries are
        attempted in case of transient kubectl failures. ``jobname`` already
        encodes ``experiment_run``/``data_job`` (see
        :meth:`~bexhoma.configurations.manifest.ManifestBuilder.create_manifest_job`),
        so unlike :meth:`store_pod_description` no separate ``number`` splicing
        is needed here.

        :param jobname: Name of the Job to describe.
        """
        resultfolder = self.config['benchmarker']['resultfolder'].replace("\\", "/").replace("C:", "")
        # ".describe.job.log" (not ".describe.log") so it's unambiguously
        # globbable apart from per-pod describes with the same jobname prefix
        # (report_writer.py links the two under separate, clearly labelled
        # provenance sections instead of one mixed pod+job list).
        filename_log = f"{resultfolder}/{self.code}/{jobname}.describe.job.log"
        if not os.path.isfile(filename_log):
            attempt = 1
            while attempt < 10:
                stdout = self.job_description(jobname)
                if stdout:
                    with open(filename_log, "w", encoding='utf-8') as f:
                        f.write(stdout)
                    return
                else:
                    attempt += 1

    def job_description_exists(self, jobname):
        """
        Return whether a cached ``describe`` file exists in the result folder.

        :param jobname: Name of the Job.
        :return: ``True`` if the ``.describe.job.log`` file exists on disk.
        """
        resultfolder = self.config['benchmarker']['resultfolder'].replace("\\", "/").replace("C:", "")
        filename_log = f"{resultfolder}/{self.code}/{jobname}.describe.job.log"
        return os.path.isfile(filename_log)

    def pod_description_exists(self, pod_name, container=''):
        """
        Return whether a cached ``describe`` file exists in the result folder.

        :param pod_name: Name of the Pod.
        :param container: Accepted for API compatibility but ignored — ``kubectl describe``
            is not container-sensitive.
        :return: ``True`` if the ``.describe.log`` file exists on disk.
        """
        resultfolder = self.config['benchmarker']['resultfolder'].replace("\\", "/").replace("C:", "")
        filename_log = f"{resultfolder}/{self.code}/{pod_name}.describe.log"
        return os.path.isfile(filename_log)

    def store_pod_log(self, pod_name, container='', number=None, previous=False):
        """
        Fetch and persist ``kubectl logs`` output to the result folder.

        The file is not overwritten if it already exists.  Up to 10 retries are
        attempted in case of transient kubectl failures.

        :param pod_name: Name of the Pod.
        :param container: Container name within the Pod (optional).
        :param number: Optional experiment-run index, spliced into the filename
            directly after the experiment code — see :meth:`_pod_label`.
        :param previous: Store the log of the container's previous, terminated
            instance as ``<label>.<container>.previous.log``. Only valid for a
            container that has restarted — see :meth:`store_previous_pod_logs`.
        """
        resultfolder = self.config['benchmarker']['resultfolder'].replace("\\", "/").replace("C:", "")
        pod_label = self._pod_label(pod_name, number)
        suffix = ".previous.log" if previous else ".log"
        if container:
            filename_log = f"{resultfolder}/{self.code}/{pod_label}.{container}{suffix}"
        else:
            filename_log = f"{resultfolder}/{self.code}/{pod_label}{suffix}"
        if not os.path.isfile(filename_log):
            attempt = 1
            while attempt < 10:
                self.logger.debug(f"{'Bexhoma':30s}: (try #{attempt}) stores pod log into {filename_log}")
                stdout = self.pod_log(pod_name, container, previous=previous)
                if stdout is None:
                    print(f"{'Bexhoma':30s}: no data error for log {filename_log}")
                    attempt += 1
                elif stdout:
                    with open(filename_log, "w", encoding='utf-8') as f:
                        f.write(stdout)
                    return
                else:
                    attempt += 1
            # An empty log can be right (a container that prints nothing); only a log
            # that could not be read at all is a gap. The experiment records these as
            # failed tests (ExperimentBase._record_runtime_gaps).
            if stdout is None:
                print(f"{'Bexhoma':30s}: gave up storing log {filename_log}")
                if not hasattr(self, 'logs_not_stored'):
                    self.logs_not_stored = []
                self.logs_not_stored.append(os.path.basename(filename_log))

    def store_previous_pod_logs(self, pod_name, number=None, counts=None):
        """
        Persist the previous-instance log of every container that restarted.

        The running container's log starts after the restart, so it never says
        why the container died; ``kubectl logs --previous`` does, until the
        next restart replaces it. Containers that never restarted have no
        previous instance and are skipped. So are containers that have
        terminated (:meth:`get_terminated_containers`): the kubelet has already
        removed their previous instances, and their own log is the log of the
        last instance.

        :param pod_name: Name of the Pod.
        :param number: Optional experiment-run index, as for :meth:`store_pod_log`.
        :param counts: Restart counts per container if already read
            (:meth:`get_pod_restart_counts`), else they are read here.
        """
        if counts is None:
            counts = self.get_pod_restart_counts(pod_name)
        if counts is None:
            # unknown: kubectl could not read them, so neither the logs
            return
        restarted = [container for container, restarts in counts.items() if restarts > 0]
        if not restarted:
            return
        terminated = self.get_terminated_containers(pod_name)
        for container in restarted:
            if container not in terminated:
                self.store_pod_log(pod_name, container, number=number, previous=True)

    def pod_log_exists(self, pod_name, container=''):
        """
        Return whether a cached log file exists in the result folder.

        :param pod_name: Name of the Pod.
        :param container: Container name within the Pod (optional).
        :return: ``True`` if the ``.log`` file exists on disk.
        """
        resultfolder = self.config['benchmarker']['resultfolder'].replace("\\", "/").replace("C:", "")
        if container:
            filename_log = f"{resultfolder}/{self.code}/{pod_name}.{container}.log"
        else:
            filename_log = f"{resultfolder}/{self.code}/{pod_name}.log"
        return os.path.isfile(filename_log)


class AWS(Kubernetes):
    """
    AWS EKS extension of the Kubernetes cluster manager.

    Adds ``eksctl``-based nodegroup scaling and AWS-specific node label handling.
    """

    def __init__(
        self,
        clusterconfig='cluster.config',
        experiments_configfolder='experiments/',
        yamlfolder='k8s/',
        context=None,
        code=None,
        instance=None,
        volume=None,
        docker=None,
        script=None,
        queryfile=None,
        connect=True,
    ):
        """
        Construct a new :class:`AWS` cluster manager.

        :param clusterconfig: Path to the cluster configuration file.
        :param experiments_configfolder: Folder containing experiment sub-folders.
        :param yamlfolder: Folder containing Kubernetes manifest templates.
        :param context: kubectl context name (also used as the EKS cluster name).
        :param code: Unique experiment identifier to resume.
        :param instance: Instance key (legacy IaaS).
        :param volume: Volume key in ``config['volumes']``.
        :param docker: Docker image key in ``config['dockers']``.
        :param script: Init-script key within the chosen volume.
        :param queryfile: Path to the DBMSBenchmarker query config file.
        :param connect: Whether to establish Kubernetes API access via :meth:`cluster_access`.
        """
        self.code = code
        super().__init__(
            clusterconfig=clusterconfig,
            experiments_configfolder=experiments_configfolder,
            context=context,
            yamlfolder=yamlfolder,
            code=self.code,
            instance=instance,
            volume=volume,
            docker=docker,
            script=script,
            queryfile=queryfile,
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
