"""
kubectl as a local process: starting it, its timeouts, and an unreachable cluster.

Module-level helpers of the cluster object (:class:`bexhoma.clusters.Kubernetes`)
and of its component :mod:`.exec`, and for code without a cluster object such as
the loader threads (:func:`run_kubectl`): starting a process again when the
host refuses (:func:`start_process`), telling a lost connection from a failed
command (:func:`is_cluster_connection_error`), waiting for an unreachable
cluster (:func:`wait_for_cluster`), decoding output, and the markers of a
script run in a pod (:func:`wrap_script`).

Authors: Patrick K. Erdelt
Copyright (C) 2026 Patrick K. Erdelt
SPDX-License-Identifier: AGPL-3.0-or-later
See LICENSE for details.
"""
from __future__ import annotations

import platform
import subprocess
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Optional

from ..cluster_calls import CALL_STATS


#: Retries passed to ``kubectl cp``'s own ``--retries`` flag. kubectl's exec-based
#: tar transport can truncate its stdout stream mid-copy on larger payloads,
#: surfacing as ``error: unexpected EOF`` with zero retries (the default);
#: ``--retries`` makes kubectl resume the tar stream at the last byte offset
#: instead of failing outright. See https://github.com/kubernetes/kubectl/issues/1425.
KUBECTL_CP_INTERNAL_RETRIES = 20


#: Ceiling on packing a result folder into an archive inside a pod, in
#: seconds (see ClusterExec.download_folder). A read on a network file system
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


#: How long a single cluster call keeps retrying while the cluster cannot be
#: reached. The API server is only reachable over a VPN that can drop for a
#: minute or more; pods inside the cluster keep running meanwhile, so the host
#: can safely wait for the connection to come back.
CLUSTER_OUTAGE_BUDGET_SECONDS = 300


#: Pause between two kubectl attempts while the cluster cannot be reached.
CLUSTER_OUTAGE_RETRY_SECONDS = 10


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
