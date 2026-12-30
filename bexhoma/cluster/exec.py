"""
kubectl and commands in pods of a cluster object.

Runs ``kubectl`` in the context of the cluster (:meth:`ClusterExec.kubectl`,
:meth:`~ClusterExec.kubectl_result`, :meth:`~ClusterExec.kubectl_checked`),
commands in the containers of pods (through kubectl or the exec API), copies
files and folders into and out of pods, describes pods and jobs, and forwards
ports. An unreachable cluster is waited for (:mod:`.process`); a rejected
access token is renewed through the cluster object.

Authors: Patrick K. Erdelt
Copyright (C) 2026 Patrick K. Erdelt
SPDX-License-Identifier: AGPL-3.0-or-later
See LICENSE for details.
"""
from __future__ import annotations

import contextlib
import os
import posixpath
import subprocess
import tarfile
import threading
import time
import traceback
from typing import Any, TYPE_CHECKING

from kubernetes import client as kubernetes_client
from kubernetes.client.rest import ApiException
from kubernetes.stream import stream as kubernetes_stream

from bexhoma import console
from ..cluster_calls import CALL_STATS
from .process import (
    ARCHIVE_TIMEOUT_SECONDS,
    CLUSTER_KUBECTL_TIMEOUT_SECONDS,
    CLUSTER_OUTAGE_BUDGET_SECONDS,
    KUBECTL_CP_INTERNAL_RETRIES,
    CallRetries,
    KubectlResult,
    _is_not_found,
    _shorten,
    _strip_client_warnings,
    decode_output,
    exit_code_line,
    is_cluster_connection_error,
    is_unauthorized,
    run_process,
    script_end_line,
    start_process,
    to_unc,
    wait_for_cluster,
    wrap_script,
)

if TYPE_CHECKING:
    from ..clusters import Kubernetes

__all__ = ['ClusterExec']


class ClusterExec:
    """kubectl and commands in pods (``cluster.exec``), in the context of the cluster object.

    Holds the exec clients of the API (one per command running at the same
    time) and the directories created in pods by uploads.

    :param cluster: The cluster object.
    """

    def __init__(self, cluster: Kubernetes) -> None:
        self._cluster = cluster
        self._exec_lock = threading.Lock()
        # exec clients of the cluster's current v1exec: all of them, and those not in use
        self._exec_clients_of: Any = None
        self._exec_clients_all: list = []
        self._exec_clients_free: list = []
        # (pod, container, directory) created by _ensure_remote_dir()
        self._created_remote_dirs: set = set()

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
        console.info("{:30s}: kubectl failed ({}) when calling {}".format(
            "Experiment", detail, _shorten(command, 100)))
        self._cluster.logger.debug(f"kubectl {command} failed ({detail}):\n{output}")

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
        command is repeated, up to :data:`~bexhoma.cluster.process.CALL_TOKEN_RENEWALS` times.
        While the cluster cannot be reached, the
        command is retried for up to :data:`~bexhoma.cluster.process.CLUSTER_OUTAGE_BUDGET_SECONDS`.
        A call that hangs is ended after :data:`~bexhoma.cluster.process.CLUSTER_KUBECTL_TIMEOUT_SECONDS`
        and repeated once.
        Every command sent through here is safe to repeat (``get``, ``label
        --overwrite``, ``delete``, ``cp``, ``create`` of fixed-name objects);
        a ``create`` whose first attempt went through before its reply was
        lost reports ``AlreadyExists`` on the retry, which counts as success.

        :param command: kubectl subcommand string (without ``kubectl --context ...`` prefix).
        :return: The outcome; ``stderr`` holds kubectl's error message on failure.
        """
        fullcommand = f'kubectl --context {self._cluster.context} {command}'
        self._cluster.logger.debug(f'ClusterExec.kubectl({fullcommand})')
        retries = CallRetries()
        # whether an earlier attempt may have been carried out without a reply
        reply_lost = False
        while True:
            # stdout and stderr are kept separate, so that client-side
            # advisory warnings on stderr -- e.g. "Warning: Use tokens
            # from the TokenRequest API ..." -- can never land in the
            # stdout a caller like get_pod_containers() parses as pure
            # data; see CLUSTER_CLIENT_WARNING_PREFIXES.
            started = time.monotonic()
            try:
                result = start_process(run_process, fullcommand, timeout=CLUSTER_KUBECTL_TIMEOUT_SECONDS)
            except subprocess.TimeoutExpired:
                reason = f"timed out after {CLUSTER_KUBECTL_TIMEOUT_SECONDS}s"
                self._report_kubectl_error(command, reason)
                if retries.after_timeout():
                    reply_lost = True
                    continue
                return KubectlResult(False, '', reason, None)
            except Exception as e:
                self._report_kubectl_error(command, f"{type(e).__name__}: {e}")
                self._cluster.logger.debug(traceback.format_exc())
                return KubectlResult(False, '', f"{type(e).__name__}: {e}", None)
            finally:
                CALL_STATS.record_kubectl(time.monotonic() - started)
            stdout = _strip_client_warnings(decode_output(result.stdout or b''))
            if result.returncode == 0:
                return KubectlResult(True, stdout, decode_output(result.stderr or b''), 0)
            output_text = ((result.stdout or b'') + (result.stderr or b'')).decode('utf-8', errors='replace')
            if 'Unauthorized' in output_text and self._renew_token(retries, f"kubectl {command}: {output_text}"):
                continue
            if reply_lost and 'AlreadyExists' in output_text:
                # the first attempt went through before its reply was lost
                self._cluster.logger.debug(f"kubectl {command}: {output_text}")
                return KubectlResult(True, output_text, '', result.returncode)
            self._report_kubectl_error(command, f"exit code {result.returncode}", output_text)
            if is_cluster_connection_error(output_text) and retries.after_outage():
                reply_lost = True
                continue
            return KubectlResult(False, stdout, _strip_client_warnings(decode_output(result.stderr or b'')),
                                 result.returncode)

    def _renew_token(self, retries: CallRetries, message: str) -> bool:
        """
        Renew the access token after a rejected kubectl call.

        :param retries: Retries of the call.
        :param message: The rejection, for the debug log.
        :return: Whether the call may be repeated; False if the token was renewed often enough.
        """
        self._cluster.logger.debug(message)
        if not retries.may_renew_token():
            return False
        self._cluster._report_api_error("kubectl", "Unauthorized")
        self._cluster.cluster_access()
        self._cluster.wait(2)
        return True

    def kubectl_checked(self, command, missing_ok: bool = False) -> bool:
        """
        Run a ``kubectl`` command that must work, and record it when it does not.

        For commands that change the cluster (``create``, ``delete``): a
        failure is printed and kept in :attr:`calls_failed`, which the
        experiment turns into a failed test of the summary
        (:meth:`~bexhoma.experiments.results.ResultStore.record_runtime_gaps`).

        :param command: kubectl subcommand string (without ``kubectl --context ...`` prefix).
        :param missing_ok: Count ``NotFound`` as success, e.g. deleting what is already gone.
        :return: Whether the command worked.
        """
        result = self.kubectl_result(command)
        if result.ok or (missing_ok and _is_not_found(result.stderr)):
            return True
        reason = ' '.join(result.stderr.split())[:200] or f"exit code {result.returncode}"
        console.error(f"{'Experiment':30s}: ERROR - kubectl {command} failed: {reason}")
        # setdefault: stand-ins of the tests may skip __init__ of the cluster
        self._cluster.__dict__.setdefault('calls_failed', []).append(f"kubectl {command}: {reason}")
        return False

    def execute_command_in_pod(self, command, pod='', container='', params='',
                               retry_interrupted: bool = True, report_exit: bool = False,
                               timeout=CLUSTER_KUBECTL_TIMEOUT_SECONDS):
        """
        Execute a shell command inside a container of a running Pod.

        While the cluster cannot be reached, the command is retried for up to
        :data:`~bexhoma.cluster.process.CLUSTER_OUTAGE_BUDGET_SECONDS`. A connection that breaks while
        the command may already be running is retried too, unless
        ``retry_interrupted`` is ``False``; callers running a command that is
        not safe to repeat (e.g. a long SQL script) must pass ``False``.
        A rejected token is renewed, as in :meth:`kubectl_result`.

        A command that does not end within ``timeout`` (e.g. since its node is
        gone) is given up locally: stdout is empty and stderr says so. It may
        still run in the pod. A command that is safe to repeat is run once more
        first, unless it has a longer limit than the default.

        :param command: Shell command string.
        :param pod: Name of the target Pod.
        :param container: Container name within the Pod (optional for single-container pods).
        :param params: Unused; reserved for future use.
        :param retry_interrupted: Whether to retry after a connection broke mid-command.
        :param report_exit: Run the command as a script that is judged by its
            output (see :func:`bexhoma.configurations.loading.script_failed`):
            wrapped by :func:`~bexhoma.cluster.process.wrap_script`, with :func:`~bexhoma.cluster.process.script_end_line` and
            :func:`~bexhoma.cluster.process.exit_code_line` appended to stderr.
        :param timeout: Seconds the command may run. Pass
            :data:`~bexhoma.cluster.process.EXEC_LONG_TIMEOUT_SECONDS` for scripts and evaluations.
        :return: Tuple ``("", stdout_str, stderr_str)``.
        """
        if not pod:
            self._cluster.logger.debug(
                f'ClusterExec.execute_command_in_pod({command}): empty pod name given for command'
            )
            return "", "", ""
        original_command = command
        if report_exit:
            command = wrap_script(command)
        command_clean = command.replace('"', '\\"')
        if container:
            fullcommand = (
                f'kubectl --context {self._cluster.context} exec {pod} --container={container} -- sh -c "{command_clean}"'
            )
        else:
            fullcommand = (
                f'kubectl --context {self._cluster.context} exec {pod} -- sh -c "{command_clean}"'
            )
        self._cluster.logger.debug(f'ClusterExec.execute_command_in_pod({fullcommand})')
        retries = CallRetries()
        repeat_hanging = retry_interrupted and timeout is not None and timeout <= CLUSTER_KUBECTL_TIMEOUT_SECONDS
        while True:
            started = time.monotonic()
            try:
                result = start_process(run_process, fullcommand, timeout=timeout)
            except subprocess.TimeoutExpired:
                reason = f"timed out after {timeout}s"
                self._report_kubectl_error(f"exec {pod}", reason, original_command)
                if repeat_hanging and retries.after_timeout():
                    continue
                return "", "", (f"bexhoma: command {reason}\n"
                                + (script_end_line(original_command, "") if report_exit else ""))
            finally:
                CALL_STATS.record_kubectl(time.monotonic() - started)
            # a DBMS may print other encodings; one such character must not lose the whole output
            str_stdout = result.stdout.decode('utf-8', errors='replace')
            str_stderr = result.stderr.decode('utf-8', errors='replace')
            if is_unauthorized(str_stderr) and self._renew_token(retries, f"exec {pod}: {str_stderr}"):
                continue
            if (is_cluster_connection_error(str_stderr, include_interrupted=retry_interrupted)
                    and retries.after_outage()):
                continue
            if report_exit:
                str_stderr += script_end_line(original_command, str_stdout) + exit_code_line(result.returncode)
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
            if getattr(self._cluster, 'v1exec', None) is None:
                break
            kwargs = {'container': container} if container else {}
            started = time.monotonic()
            v1exec = None
            try:
                v1exec = self._take_exec_client()
                client = kubernetes_stream(
                    v1exec.connect_get_namespaced_pod_exec, pod, self._cluster.namespace,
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
                    self._cluster._report_api_error("connect_get_namespaced_pod_exec", "401 Unauthorized")
                    self._cluster.cluster_access()
                    continue
                self._cluster.logger.debug(f'execute_command_in_pod_api({command}) failed, using kubectl: {e}')
                break
            except Exception as e:
                self._cluster.logger.debug(f'execute_command_in_pod_api({command}) failed, using kubectl: {e!r}')
                break
            finally:
                if v1exec is not None:
                    self._return_exec_client(v1exec)
                CALL_STATS.record_api(time.monotonic() - started)
        return self.execute_command_in_pod(command=command, pod=pod, container=container, timeout=timeout)

    def execute_with_input_in_pod(self, command: list, data: str, pod: str, container: str = '',
                                  timeout: int = CLUSTER_KUBECTL_TIMEOUT_SECONDS) -> tuple:
        """
        Run a command in a Pod with input that must stay secret.

        ``data`` goes to standard input and is never logged or printed, also
        not when the call fails; ``command`` is, so it must hold no secret.
        The exec API cannot close standard input, so the command must know
        itself when it has read everything (e.g. one line).

        Only for commands that are safe to repeat: as in
        :meth:`execute_command_in_pod_api`, a failure of the API path runs the
        command again with ``kubectl exec -i``, and an unreachable cluster is
        waited for.

        :param command: Program and arguments; no shell is involved.
        :param data: Standard input.
        :param pod: Name of the target Pod.
        :param container: Container name within the Pod (optional).
        :param timeout: Seconds the command may run.
        :return: ``(stdout, stderr)``; on failure stdout is empty and stderr says why.
        """
        shown = ' '.join(command)
        self._cluster.logger.debug(f'ClusterExec.execute_with_input_in_pod({shown}) in {pod} (input not logged)')
        if getattr(self._cluster, 'v1exec', None) is not None:
            kwargs = {'container': container} if container else {}
            started = time.monotonic()
            v1exec = None
            try:
                v1exec = self._take_exec_client()
                client = kubernetes_stream(
                    v1exec.connect_get_namespaced_pod_exec, pod, self._cluster.namespace,
                    command=command, stderr=True, stdin=True, stdout=True,
                    tty=False, _preload_content=False, **kwargs)
                try:
                    client.write_stdin(data)
                    client.run_forever(timeout=timeout)
                    if client.is_open():
                        raise TimeoutError(f"command did not finish within {timeout}s")
                    return client.read_stdout() or "", client.read_stderr() or ""
                finally:
                    client.close()
            except Exception as e:
                # the type only: a message could repeat what was sent
                self._cluster.logger.debug(
                    f'execute_with_input_in_pod({shown}) failed with {type(e).__name__}, using kubectl')
            finally:
                if v1exec is not None:
                    self._return_exec_client(v1exec)
                CALL_STATS.record_api(time.monotonic() - started)
        fullcommand = ['kubectl', '--context', str(self._cluster.context), 'exec', '-i', pod]
        fullcommand += ([f'--container={container}'] if container else []) + ['--'] + command
        deadline = time.monotonic() + CLUSTER_OUTAGE_BUDGET_SECONDS
        while True:
            started = time.monotonic()
            try:
                result = start_process(subprocess.run, fullcommand, input=data.encode('utf-8'),
                                       stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=timeout)
            except subprocess.TimeoutExpired:
                return "", f"timed out after {timeout}s"
            except OSError as e:
                return "", f"kubectl could not be started: {type(e).__name__}"
            finally:
                CALL_STATS.record_kubectl(time.monotonic() - started)
            stderr = decode_output(result.stderr)
            if is_cluster_connection_error(stderr) and wait_for_cluster(deadline):
                continue
            return decode_output(result.stdout), stderr

    def _take_exec_client(self):
        """Take an exec client no other thread uses at the moment.

        ``kubernetes.stream.stream()`` swaps the request method of its client
        while it opens the websocket, so two execs at the same time need two
        clients (one shared client with a lock made them queue: 8 threads got
        1.3x instead of 2x). Clients are kept in a free list and reused across
        loop passes, so there are only as many as execs ran at the same time;
        the first one is ``self._cluster.v1exec``. After :meth:`~bexhoma.clusters.Kubernetes.cluster_access` (a new
        ``self._cluster.v1exec``) the older clients are dropped.

        :return: A ``CoreV1Api`` for exec; give it back with :meth:`_return_exec_client`.
        """
        with self._exec_clients_current():
            if self._exec_clients_free:
                return self._exec_clients_free.pop()
        v1exec = kubernetes_client.CoreV1Api(api_client=self._cluster._new_api_client())
        with self._exec_clients_current():
            self._exec_clients_all.append(v1exec)
        return v1exec

    def _return_exec_client(self, v1exec) -> None:
        """Give back a client from :meth:`_take_exec_client` (dropped if :meth:`~bexhoma.clusters.Kubernetes.cluster_access` renewed the clients meanwhile).

        :param v1exec: The client.
        """
        with self._exec_clients_current():
            if any(v1exec is c for c in self._exec_clients_all) and not any(v1exec is c for c in self._exec_clients_free):
                self._exec_clients_free.append(v1exec)

    @contextlib.contextmanager
    def _exec_clients_current(self):
        """Hold the exec lock; start a new set of exec clients if ``self._cluster.v1exec`` changed.

        Sets ``_exec_clients_all`` (clients of the current ``self._cluster.v1exec``)
        and ``_exec_clients_free`` (those not in use).
        """
        with self._exec_lock:
            if self._exec_clients_of is not self._cluster.v1exec:
                self._exec_clients_of = self._cluster.v1exec
                self._exec_clients_all = [self._cluster.v1exec]
                self._exec_clients_free = [self._cluster.v1exec]
            yield

    def upload_file(self, filename_remote, filename_local, pod, container="dashboard",
                    max_retries: int = 3) -> str:
        """
        Upload a local file into a Pod container using ``kubectl cp``.

        On Windows the local path is converted to a UNC path first. The command
        itself is given ``--retries`` so kubectl resumes a truncated tar stream
        (see :data:`~bexhoma.cluster.process.KUBECTL_CP_INTERNAL_RETRIES`) instead of failing outright.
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
                console.warning(f"upload_file: upload could not be verified for "
                                f"{pod}:{filename_remote} (attempt {attempt}/{max_retries})")
            # the directory may be gone: create it again before the retry
            self._remote_dirs().discard((pod, container, dir_remote))
            if attempt < max_retries:
                console.warning(f"upload_file: attempt {attempt}/{max_retries} failed, retrying in 10s ...")
                self._cluster.wait(10)
        raise RuntimeError(
            f'upload_file failed after {max_retries} attempts: '
            f'{filename_local} -> {pod}:{filename_remote}'
        )

    def _remote_dirs(self) -> set:
        """``(pod, container, directory)`` created by :meth:`_ensure_remote_dir` in this process."""
        return self._created_remote_dirs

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
                console.warning(f"upload_files: upload could not be verified for {pod}:{dir_remote} {names} "
                                f"(attempt {attempt}/{max_retries})")
            # leftovers of this attempt; the directory may be gone, too
            self.execute_command_in_pod(command=f"rm -rf '{staging_remote}'", pod=pod, container=container)
            self._remote_dirs().discard((pod, container, dir_remote))
            if attempt < max_retries:
                console.warning(f"upload_files: attempt {attempt}/{max_retries} failed, retrying in 10s ...")
                self._cluster.wait(10)
        raise RuntimeError(
            f'upload_files failed after {max_retries} attempts: {names} -> {pod}:{dir_remote}'
        )

    def download_file(self, filename_remote, filename_local, pod, container="dashboard",
                      max_retries: int = 3) -> str:
        """
        Download a file from a Pod container to the local machine using ``kubectl cp``.

        On Windows the local destination path is converted to a UNC path first.
        The command itself is given ``--retries`` so kubectl resumes a
        truncated tar stream (see :data:`~bexhoma.cluster.process.KUBECTL_CP_INTERNAL_RETRIES`) instead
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
                console.warning(f"download_file: attempt {attempt}/{max_retries} failed, retrying in 10s ...")
                self._cluster.wait(10)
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
            console.info(f"download_folder: {folder_remote} does not exist in pod {pod}, nothing to download")
            return ''
        # The exit status of timeout is not read back: a $? in the command
        # would be expanded by the local shell on Linux but not on Windows.
        # Elapsed time tells a timeout apart from other failures instead.
        start = time.monotonic()
        _, stdout, stderr = self.execute_command_in_pod(
            command=f"timeout -s KILL {archive_timeout} tar czf {archive_remote} -C {folder_remote} . && echo {ok_marker}",
            # tar is killed in the pod first
            pod=pod, container=container, timeout=archive_timeout + 60)
        if ok_marker not in stdout:
            self.execute_command_in_pod(command=f"rm -f {archive_remote}", pod=pod, container=container)
            if time.monotonic() - start >= archive_timeout:
                raise RuntimeError(
                    f'download_folder: packing {folder_remote} in pod {pod} did not finish within '
                    f'{archive_timeout}s; a read on the volume behind it probably hangs'
                )
            console.warning(f"download_folder: packing {folder_remote} in pod {pod} failed, falling back to plain copy: {stderr.strip()}")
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

    def _port_forward(self, command) -> bool:
        """
        Run a ``kubectl port-forward`` until it ends, and say why when it fails.

        Not through :meth:`kubectl`: a port forward runs until it is stopped,
        so the timeout of a kubectl call would end it after
        :data:`~bexhoma.cluster.process.CLUSTER_KUBECTL_TIMEOUT_SECONDS`.

        :param command: kubectl subcommand, ``port-forward ...``.
        :return: Whether kubectl ended without an error.
        """
        fullcommand = f'kubectl --context {self._cluster.context} {command}'
        self._cluster.logger.debug(f'ClusterExec._port_forward({fullcommand})')
        result = start_process(subprocess.run, fullcommand, shell=True, stderr=subprocess.PIPE)
        if result.returncode == 0:
            return True
        console.error(f"ERROR: kubectl {command} ended with exit code {result.returncode}: "
                      f"{' '.join(decode_output(result.stderr or b'').split())[:300]}")
        return False
