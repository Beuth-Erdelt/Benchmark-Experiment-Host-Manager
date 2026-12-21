#!/usr/bin/env python3
"""Run the prototype agent while lending its GPU back during benchmarks.

This is an operator-side wrapper. It lives in :mod:`agent` beside
:mod:`agent.lifecycle_controller`, its in-cluster counterpart, but it is not
part of the model-facing harness: nothing under :mod:`agent.harness` imports it,
and a submitted experiment does not need it. It invokes the agent's public CLI
as a child process and observes only the durable investigation trajectory and
result files -- including the status file in which the agent records where each
submitted run landed, which is how the two stay agreed on that without a second
setting. Both the agent and a submitted experiment continue to work unchanged
when this module is absent.

Lifecycle:

1. start vLLM and invoke the design phase;
2. after a successful submission, stop vLLM and wait for the report on disk;
3. restart vLLM for interpretation;
4. repeat steps 2-3 for an approved follow-up; and
5. stop vLLM after the final verdict, or after any failure/interruption.

An endpoint this machine does not own -- a hosted API, or an Ollama already
running -- has nothing to start or stop, so ``AGENT_MODEL_SERVER=external`` in
:file:`.env` keeps the same phase chain and drops steps 1, 3 and 5.

Several lifecycles started side by side can share one vLLM server with
``AGENT_MODEL_SERVER=shared``: each starts the server when it is not running
and reuses it when it is, but none stops it, since another lifecycle may still
be using it. Steps 2 and 5 are then left to the pod's idle watchdog.

``--replicas N`` runs N lifecycles for the same task in one process, in step:
:class:`CohortServer` starts the server once when every replica needs it and
stops it once when none does, so a round of designs, benchmarks or
interpretations pays for one server start, not N. A replica that reaches its
final verdict, or fails, leaves the cohort, and the next round runs with the
others.

Each step can also run on its own, on investigations that already exist:

- ``--dry-run`` stops after design, with the design validated but not submitted;
- ``--execute id1,id2`` submits the validated design of each investigation's
  latest phase -- its design, or the follow-up an interpretation authored --
  and then goes on like ``--resume``; with ``--no-interpret`` it stops once
  the report exists, and the model server is never started;
- ``--interpret id1,id2`` interprets each investigation's latest result once
  and stops, authoring any follow-up as a validated design only. With
  ``--replicas N`` each investigation is copied to ``<id>-1`` ... ``<id>-N``
  first, and each copy interprets the same result on its own.

Several investigations run in step on one model server, like replicas.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import signal
import subprocess
import sys
import tempfile
import threading
import time
import urllib.request
from collections import Counter
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, TextIO
from collections.abc import Callable, Iterable, Sequence

from dotenv import load_dotenv

from agent.harness import execute as execute_module
from agent.harness import study
from agent.harness.tools import Workspace, default_result_root

__all__ = ["AgentLifecycle", "CohortServer", "LifecycleConfig", "LifecycleError",
           "ModelServer", "main"]


#: How often the wait for a benchmark says that it is still waiting. A run takes
#: hours, and polling silently is indistinguishable from having died.
_WAIT_NOTICE_SECONDS = 600.0

#: How often the wait asks Kubernetes whether this benchmark's Pods are being
#: refused. Scheduling decisions change slowly, so this stays well above the
#: poll interval.
_SCHEDULING_CHECK_SECONDS = 120.0

#: How much of a refusal, or of the agent's own account, a failure message keeps.
_REASON_CHARS = 400

#: Validation calls passed to each design and follow-up authoring phase.
_DEFAULT_ATTEMPTS = 3

#: Times an interpretation whose follow-up was validated but not submitted is
#: repeated before the investigation is given up as unsubmittable.
_FOLLOWUP_SUBMIT_ATTEMPTS = 2

#: Times an interpretation that ended without a complete verdict, and without a
#: follow-up to submit, is repeated on the same result before the run fails.
_INCOMPLETE_INTERPRETATION_ATTEMPTS = 2

#: Subdirectory of Bexhoma's result folder that holds investigation
#: trajectories when ``--trajectories`` is not given, matching the agent CLI's
#: own default.
_TRAJECTORY_SUBDIR = "agent"

#: The only answers to who owns the model endpoint. ``bundled`` is started and
#: stopped by this wrapper; ``shared`` is started by whichever lifecycle needs it
#: first and stopped only by the pod's idle watchdog; ``external`` is already
#: running.
_BUNDLED_SERVER = "bundled"
_SHARED_SERVER = "shared"
_SERVER_OWNERS = frozenset({_BUNDLED_SERVER, _SHARED_SERVER, "external"})

#: Runs Bexhoma's experiment manager (the ``bexperiments`` console script) with
#: ``python -c`` rather than by locating the installed wrapper, whose name and
#: directory differ between POSIX and Windows.
_MANAGER_ENTRY = "from bexhoma.scripts.experimentsmanager import manage; manage()"


def _env_flag(name: str, default: bool) -> bool:
    """Read a boolean environment variable, tolerating the usual spellings.

    :param name: Environment variable to read.
    :param default: Value when it is unset or empty.
    :return: ``False`` for ``0``, ``false``, ``no`` or ``off``; ``True`` otherwise.
    :rtype: bool
    """
    value = os.environ.get(name)
    if value is None or not value.strip():
        return default
    return value.strip().lower() not in ("0", "false", "no", "off")


def _refused_pods(code: str) -> list[str] | None:
    """Return this benchmark's Pods that Kubernetes is refusing to schedule.

    Scheduling is the one failure the status file cannot express: the launching
    process stays healthy and the experiment stays ``running`` while no Pod ever
    starts. Kubernetes states the refusal plainly, so it is read directly.

    :param code: Experiment code, which every Pod of the run carries in its name.
    :return: One ``name: reason`` line per refused Pod, or ``None`` when
        Kubernetes could not be asked, which is never treated as a refusal.
    :rtype: list[str] | None
    """
    try:
        query = subprocess.run(
            ["kubectl", "get", "pods", "-o", "json"],
            capture_output=True, text=True, check=False, timeout=60,
        )
    except (OSError, subprocess.SubprocessError):
        return None
    if query.returncode:
        return None
    try:
        pods = json.loads(query.stdout).get("items", [])
    except json.JSONDecodeError:
        return None

    refused = []
    for pod in pods:
        name = pod.get("metadata", {}).get("name", "")
        if code not in name or pod.get("status", {}).get("phase") != "Pending":
            continue
        for condition in pod.get("status", {}).get("conditions", []):
            if (condition.get("type") == "PodScheduled"
                    and condition.get("status") == "False"):
                reason = condition.get("message") or condition.get("reason") or ""
                refused.append(f"{name}: {reason[:_REASON_CHARS]}")
                break
    return refused


#: Name of the model server's Job, as agent/model_server.sh defaults it.
_DEFAULT_MODEL_SERVER_JOB = "bexhoma-agent-model"

#: Kubernetes resource name under which a pod requests NVIDIA GPUs.
_GPU_RESOURCE = "nvidia.com/gpu"

#: The GPU facts of the server's node, as NVIDIA's GPU feature discovery
#: labels it. A node without these labels gives null values.
_GPU_LABELS = {
    "product": "nvidia.com/gpu.product",
    "memory_mib": "nvidia.com/gpu.memory",
    "family": "nvidia.com/gpu.family",
    "count_on_node": "nvidia.com/gpu.count",
    "driver": "nvidia.com/cuda.driver-version.full",
    "cuda": "nvidia.com/cuda.runtime-version.full",
}


def _now() -> str:
    """Return the current UTC time as the trajectory writes it."""
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def _kubectl() -> list[str]:
    """Return kubectl with the model server's context and namespace.

    Context and namespace are the model server's own (``MODEL_SERVER_CONTEXT``,
    ``MODEL_SERVER_NAMESPACE``), so a call reads where agent/model_server.sh
    created the server.
    """
    command = ["kubectl"]
    if os.environ.get("MODEL_SERVER_CONTEXT"):
        command += ["--context", os.environ["MODEL_SERVER_CONTEXT"]]
    if os.environ.get("MODEL_SERVER_NAMESPACE"):
        command += ["--namespace", os.environ["MODEL_SERVER_NAMESPACE"]]
    return command


def _kubectl_json(arguments: Sequence[str]) -> dict[str, Any] | None:
    """Run one read-only kubectl call against the model server's namespace.

    :param arguments: kubectl arguments after the context and namespace.
    :return: The parsed JSON answer, or ``None`` when kubectl failed.
    :rtype: dict[str, Any] | None
    """
    try:
        query = subprocess.run(
            [*_kubectl(), *arguments, "-o", "json"],
            capture_output=True, text=True, check=False, timeout=60,
        )
    except (OSError, subprocess.SubprocessError):
        return None
    if query.returncode:
        return None
    try:
        answer = json.loads(query.stdout)
    except json.JSONDecodeError:
        return None
    return answer if isinstance(answer, dict) else None


def _vllm_version(base_url: str | None) -> str | None:
    """Ask the server for its vLLM version (``GET /version``, beside ``/v1``).

    :param base_url: The OpenAI-compatible endpoint, usually ending in ``/v1``.
    :return: The version, or ``None`` when the server did not say.
    :rtype: str | None
    """
    if not base_url:
        return None
    root = base_url.rstrip("/")
    if root.endswith("/v1"):
        root = root[:-len("/v1")]
    try:
        with urllib.request.urlopen(f"{root}/version", timeout=5) as answer:
            version = json.loads(answer.read().decode("utf-8")).get("version")
    except (OSError, ValueError, AttributeError):
        return None
    return str(version) if version else None


def _condition_time(pod: dict[str, Any], condition_type: str) -> str | None:
    """Return when a pod condition last became true, or ``None``."""
    for condition in pod.get("status", {}).get("conditions", []):
        if condition.get("type") == condition_type and condition.get("status") == "True":
            return condition.get("lastTransitionTime")
    return None


def _idle_shutdown_seconds(containers: list[dict[str, Any]]) -> int | None:
    """Return the idle watchdog's window the pod was started with, or ``None``.

    :param containers: The pod's containers.
    :return: ``IDLE_SHUTDOWN_SECONDS`` of the first container that sets it.
    :rtype: int | None
    """
    for container in containers:
        for variable in container.get("env", []):
            if variable.get("name") == "IDLE_SHUTDOWN_SECONDS":
                value = str(variable.get("value", ""))
                return int(value) if value.isdigit() else None
    return None


def _default_temperature(server: dict[str, Any]) -> float | None:
    """Return the temperature the server applies when a request sends none.

    :param server: The server's container.
    :return: Its ``DEFAULT_TEMPERATURE``, which the manifest hands to vLLM's
        ``--override-generation-config``; ``None`` when it sets none, so the
        checkpoint's own generation_config.json applies.
    :rtype: float | None
    """
    for variable in server.get("env", []):
        if variable.get("name") == "DEFAULT_TEMPERATURE":
            try:
                return float(variable.get("value", ""))
            except (TypeError, ValueError):
                return None
    return None


#: The sampling parameters read from the server's request log, in its order.
_SAMPLING_FIELDS = ("temperature", "top_p", "top_k", "min_p", "repetition_penalty",
                    "presence_penalty", "frequency_penalty", "seed")
_RE_SAMPLING_FIELD = re.compile(r"\b(" + "|".join(_SAMPLING_FIELDS) + r")=([^,)\s]+)")
#: vLLM logs each request's resolved parameters as ``SamplingParams(...)`` when
#: started with ``--enable-log-requests``, as the manifests in agent/k8s/ do.
_SAMPLING_MARK = "SamplingParams("
#: How long reading the request log may take before the count is given up.
_SAMPLING_LOG_SECONDS = 300.0


def _sampling_value(text: str) -> Any:
    """Read one logged parameter value: a number, ``None``, or the text itself."""
    if text == "None":
        return None
    for kind in (int, float):
        try:
            return kind(text)
        except ValueError:
            pass
    return text


def _sampling_summary(lines: Iterable[str]) -> dict[str, Any]:
    """Count the requests in a vLLM request log by the sampling parameters they got.

    :param lines: The server's log lines.
    :return: ``requests``, the requests logged, and ``settings``, one entry per
        distinct combination of :data:`_SAMPLING_FIELDS` with its ``requests``,
        most frequent first.
    :rtype: dict[str, Any]
    """
    combinations: Counter = Counter()
    for line in lines:
        # The parameters follow the prompt in the same line, so a prompt that
        # mentions them cannot be mistaken for them.
        start = line.rfind(_SAMPLING_MARK)
        if start < 0:
            continue
        found: dict[str, str] = {}
        for name, value in _RE_SAMPLING_FIELD.findall(line[start:]):
            found.setdefault(name, value)
        combinations[tuple(found.get(name, "None") for name in _SAMPLING_FIELDS)] += 1
    return {"requests": sum(combinations.values()),
            "settings": [{**{name: _sampling_value(value)
                             for name, value in zip(_SAMPLING_FIELDS, combination)},
                          "requests": count}
                         for combination, count in combinations.most_common()]}


def _server_sampling(pod: str, container: str, since: str) -> dict[str, Any]:
    """Read which sampling parameters the server applied, from its request log.

    The log is streamed, never held whole: it grows with every request, and
    some vLLM versions log each request's prompt too.

    :param pod: The server's pod.
    :param container: Its server container.
    :param since: Only requests logged from then on (ISO time).
    :return: :func:`_sampling_summary` and ``since``, or ``error`` when the log
        could not be read; never raises.
    :rtype: dict[str, Any]
    """
    command = [*_kubectl(), "logs", pod, "-c", container, f"--since-time={since}"]
    deadline = time.monotonic() + _SAMPLING_LOG_SECONDS
    try:
        process = subprocess.Popen(command, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                                   text=True, encoding="utf-8", errors="replace")
    except OSError as error:
        return {"error": f"{type(error).__name__}: {error}"}

    def lines() -> Iterable[str]:
        for line in process.stdout:
            if time.monotonic() > deadline:
                raise TimeoutError(f"the log took longer than {_SAMPLING_LOG_SECONDS:g}s")
            yield line

    try:
        summary = _sampling_summary(lines())
        _, error = process.communicate(timeout=10)
    except (TimeoutError, subprocess.SubprocessError) as error:
        process.kill()
        process.communicate()
        return {"error": f"{type(error).__name__}: {error}"}
    if process.returncode:
        return {"error": f"kubectl logs failed: {' '.join(error.split())[:_REASON_CHARS]}"}
    return {"since": since, **summary}


def _model_server_facts(base_url: str | None = None) -> dict[str, Any]:
    """Describe the running model server: pod, node, GPU, image and times.

    Read from Kubernetes. A pod being deleted no longer serves and is skipped.
    Nothing here may stop the lifecycle, so a failed read is reported in
    ``facts_error`` instead of raised.

    :param base_url: The server's endpoint, to ask for the vLLM version; leave
        it out when the server may not answer (e.g. before stopping it).
    :return: ``pod`` (``None`` when no pod runs), ``container`` (the server's),
        ``node``,
        ``pod_scheduled_at``, ``pod_ready_at``, ``gpus_requested``, ``image``,
        ``image_id``, ``idle_shutdown_seconds`` (the idle watchdog's window),
        ``default_temperature`` (applied to requests that send none),
        ``gpu`` (see :data:`_GPU_LABELS`) and ``vllm_version``.
    :rtype: dict[str, Any]
    """
    job = os.environ.get("MODEL_SERVER_JOB", _DEFAULT_MODEL_SERVER_JOB)
    pods = _kubectl_json(["get", "pods", "-l", f"job-name={job}"])
    if pods is None:
        return {"facts_error": f"kubectl could not list the pods of Job {job}"}
    live = [pod for pod in pods.get("items", [])
            if not pod.get("metadata", {}).get("deletionTimestamp")]
    if not live:
        return {"pod": None}
    pod = live[0]
    containers = pod.get("spec", {}).get("containers", [])
    # The server is the container holding the GPU; a sidecar such as the idle
    # watchdog holds none.
    server = next((container for container in containers
                   if _GPU_RESOURCE in container.get("resources", {}).get("limits", {})),
                  containers[0] if containers else {})
    status = next((entry for entry in pod.get("status", {}).get("containerStatuses", [])
                   if entry.get("name") == server.get("name")), {})
    node = pod.get("spec", {}).get("nodeName")
    gpus = server.get("resources", {}).get("limits", {}).get(_GPU_RESOURCE)
    facts: dict[str, Any] = {
        "pod": pod.get("metadata", {}).get("name"),
        "container": server.get("name"),
        "node": node,
        "pod_scheduled_at": _condition_time(pod, "PodScheduled"),
        "pod_ready_at": _condition_time(pod, "Ready"),
        "gpus_requested": int(gpus) if str(gpus or "").isdigit() else gpus,
        "image": server.get("image"),
        "image_id": status.get("imageID"),
        "idle_shutdown_seconds": _idle_shutdown_seconds(containers),
        "default_temperature": _default_temperature(server),
        "gpu": None,
    }
    if node:
        # Nodes are cluster-scoped; a namespaced account may not read them.
        described = _kubectl_json(["get", "node", node])
        if described is None:
            facts["facts_error"] = f"kubectl could not read node {node}"
        else:
            labels = described.get("metadata", {}).get("labels", {})
            facts["gpu"] = {key: labels.get(label) for key, label in _GPU_LABELS.items()}
    facts["vllm_version"] = _vllm_version(base_url)
    return facts


def _seconds_between(start: str | None, end: str | None) -> int | None:
    """Return whole seconds between two ISO timestamps, or ``None``."""
    if not start or not end:
        return None
    try:
        begin = datetime.fromisoformat(start.replace("Z", "+00:00"))
        finish = datetime.fromisoformat(end.replace("Z", "+00:00"))
    except ValueError:
        return None
    return int((finish - begin).total_seconds())


class LifecycleError(RuntimeError):
    """Raised when an agent phase or benchmark cannot complete."""


@dataclass(frozen=True)
class LifecycleConfig:
    """Paths and timing used by :class:`AgentLifecycle`."""

    root: Path
    trajectories: Path
    status: Path
    inbox: Path
    server_script: Path
    #: Only set when an operator overrode it; otherwise each run's directory is
    #: read from the status file the agent wrote at submission.
    results: Path | None = None
    poll_seconds: float = 30.0
    benchmark_timeout_seconds: float = 0.0
    #: How long a benchmark's Pods may stay unschedulable before the run is
    #: given up. Zero lets them pend forever: on a shared cluster a Pod waiting
    #: for a node another tenant is using can be placed hours later.
    unschedulable_timeout_seconds: float = 0.0
    server_retry_seconds: float = 60.0
    server_start_attempts: int = 0


class ModelServer:
    """Small adapter around the independently usable server switch.

    ``bundled`` says who owns the endpoint. The vLLM server in
    :file:`agent/model_server.sh`, or its PowerShell port
    :file:`agent/model_server.ps1` on Windows, is this wrapper's to start and
    stop; a hosted API or an Ollama that is already running answers on its
    own, so switching it does nothing and the phase chain is all that is left
    to do. ``shared`` says that other lifecycles may be using the bundled
    server too, so it is started but never stopped from here.
    """

    def __init__(
        self,
        script: Path,
        bundled: bool = True,
        run_command: Callable[..., subprocess.CompletedProcess[Any]] = subprocess.run,
        shared: bool = False,
    ) -> None:
        self.script = script
        self.bundled = bundled
        self.shared = shared
        self._run_command = run_command

    def _command(self, state: str) -> list[str]:
        """Return the interpreter and switch-script call for this platform.

        The switch ships as a POSIX shell script and a PowerShell port with
        the same behaviour. A Windows workstation has no ``bash`` but always
        has ``powershell``, so the interpreter follows the script's suffix
        rather than being fixed.

        :param state: ``up`` or ``down``.
        :return: the argument vector for :func:`subprocess.run`.
        :rtype: list[str]
        """
        if self.script.suffix == ".ps1":
            return ["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass",
                    "-File", str(self.script), state]
        return ["bash", str(self.script), state]

    def switch(self, state: str) -> None:
        """Bring the server ``up`` or ``down``, failing on operator errors."""
        if state not in {"up", "down"}:
            raise ValueError(f"unsupported model-server state: {state}")
        if not self.bundled or (self.shared and state == "down"):
            return
        result = self._run_command(self._command(state), check=False)
        if result.returncode:
            raise LifecycleError(
                f"model-server command {state!r} failed with exit code {result.returncode}"
            )


class CohortServer:
    """One model server shared by several lifecycles that run in step.

    Each replica's :class:`AgentLifecycle` switches this object as it would
    its own server. A switch to the state the server is already in returns at
    once. A switch to the other state is a vote: the replica waits until every
    member of the cohort has asked for it, and the last one to ask switches
    the real server. ``up`` therefore waits until every running benchmark has
    its report, and ``down`` until no replica is still talking to the model.
    The votes pending at any moment are all for the same state, the one the
    server is not in, so a replica repeating a phase while the others wait for
    ``down`` finds the server up and goes on.

    :meth:`leave` takes a replica out of the cohort once its lifecycle has
    ended; the votes it no longer blocks may then complete. A failed switch is
    raised in every replica that voted for it, and each retries or fails as it
    would with its own server.
    """

    def __init__(self, server: ModelServer, members: int) -> None:
        if members < 1:
            raise ValueError("a cohort needs at least one member")
        self._server = server
        self.bundled = server.bundled
        self.shared = server.shared
        self._members = members
        #: The server is assumed down until the cohort has started it; ``up``
        #: on a server that already runs changes nothing.
        self._state = "down"
        self._votes = 0
        self._generation = 0
        self._failures: dict[int, BaseException] = {}
        self._condition = threading.Condition()

    @property
    def members(self) -> int:
        """Replicas still in the cohort."""
        with self._condition:
            return self._members

    def switch(self, state: str) -> None:
        """Vote for ``state`` and return once the cohort's server is in it.

        :param state: ``up`` or ``down``.
        :raises LifecycleError: When the switch the vote completed failed.
        """
        if state not in {"up", "down"}:
            raise ValueError(f"unsupported model-server state: {state}")
        if not self._server.bundled:
            # An endpoint this process does not own has nothing to wait for.
            self._server.switch(state)
            return
        with self._condition:
            if state == self._state:
                return
            generation = self._generation
            self._votes += 1
            if self._votes >= self._members:
                self._complete()
            else:
                print(f"model server goes {state} once "
                      f"{self._members - self._votes} more replica(s) ask for it",
                      flush=True)
                while self._generation == generation:
                    self._condition.wait()
            failure = self._failures.get(generation)
        if failure is not None:
            raise LifecycleError(f"cohort model server {state!r} failed: {failure}")

    def leave(self) -> None:
        """Take one replica out of the cohort, completing a vote it held up."""
        with self._condition:
            self._members -= 1
            if self._votes and self._votes >= self._members:
                self._complete()

    def _complete(self) -> None:
        """Switch the real server to the state voted for; hold the lock.

        Replicas that ask meanwhile block on the lock and then find the server
        in its new state.
        """
        target = "down" if self._state == "up" else "up"
        try:
            self._server.switch(target)
            self._state = target
        except Exception as error:  # noqa: BLE001 -- raised in every voter
            self._failures[self._generation] = error
        self._votes = 0
        self._generation += 1
        self._condition.notify_all()


class AgentLifecycle:
    """Coordinate server availability around otherwise unchanged agent runs."""

    def __init__(
        self,
        config: LifecycleConfig,
        agent_command: Sequence[str],
        server: ModelServer | CohortServer,
        sleep: Callable[[float], None] = time.sleep,
        interpret_model: str | None = None,
        baseline: bool = False,
        refused_pods: Callable[[str], list[str] | None] = _refused_pods,
        server_base_url: str | None = None,
        server_facts: Callable[[str | None], dict[str, Any]] | None = None,
        server_sampling: Callable[[str, str, str], dict[str, Any]] | None = None,
        output: TextIO | None = None,
        label: str = "",
        executor: Callable[[Path], dict[str, Any]] | None = None,
    ) -> None:
        """
        :param server_sampling: Reads which sampling parameters the server
            applied, from its pod, container and a start time; ``None`` reads
            :func:`_server_sampling`.
        :param output: Where the agent phases write, and where this
            lifecycle's messages are copied to; ``None`` leaves the phases on
            this process's console.
        :param label: Prefix of this lifecycle's console messages, which tells
            the replicas of a cohort apart.
        :param executor: Submits the validated design of an investigation's
            latest phase (:func:`agent.harness.execute.execute`); needed by
            :meth:`execute` only.
        """
        self.config = config
        self._output = output
        self.label = label
        self.agent_command = list(agent_command)
        self.server = server
        self._sleep = sleep
        self._refused_pods = refused_pods
        self._server_base_url = server_base_url
        #: ``None`` reads :func:`_model_server_facts`, looked up at each call.
        self._server_facts = server_facts
        #: ``None`` reads :func:`_server_sampling`, looked up at each call.
        self._server_sampling = server_sampling
        #: When the recorded start answered: the stop counts the requests from then on.
        self._server_answered_at: str | None = None
        #: The investigation the ``model_server`` events go to. The first start
        #: precedes the design phase that creates it, so events wait in
        #: :attr:`_pending_server_events` until it is known.
        self._investigation: Path | None = None
        self._pending_server_events: list[dict[str, Any]] = []
        #: Whether a start was recorded and its stop is still due.
        self._server_up = False
        self.interpret_model = interpret_model
        self.baseline = baseline
        self._executor = executor

    def run(self, task: str | None, resume: Path | None = None) -> Path:
        """Run through the final verdict and return its investigation directory.

        ``resume`` may identify an investigation with a successfully submitted
        design or follow-up. This makes the wrapper restartable without re-submitting an
        experiment after a terminal disconnect.
        """
        current: Path | None = None
        try:
            if resume is None:
                if not task:
                    raise LifecycleError("a task is required when not resuming a run")
                self._start_server()
                baseline_run = self._run_baseline(task) if self.baseline else None
                current = self._invoke_agent("design", task=task)
                self._set_investigation(current)
                if baseline_run is not None:
                    _link_baseline(current, baseline_run)
            else:
                current = resume.resolve()
                self._read_phase_state(current)
                self._set_investigation(current)

            refused_followups = 0
            incomplete_interpretations = 0
            while True:
                phase, outcome = self._read_phase_state(current)
                code = outcome.get("code")
                if code:
                    # Submission may return while the exact result directory is
                    # still starting, but the assigned code is already durable.
                    self._stop_server()
                    report = self._wait_for_report(str(code))
                    self._say(f"benchmark {code} finished: {report}")
                    self._start_server()
                    refused_followups = 0
                    incomplete_interpretations = 0
                    current = self._invoke_agent("interpret", source=current)
                    continue

                if self._is_final(phase, outcome):
                    return current
                # An interpretation that validated a follow-up but could not
                # submit it met a cluster that refused the submission, not a
                # model that failed to do its work. Repeating the phase is what
                # gets the experiment submitted; the count bounds it, so a
                # submission refused every time ends the run rather than looping.
                if (
                    phase == "interpret"
                    and outcome.get("validated_path")
                    and refused_followups < _FOLLOWUP_SUBMIT_ATTEMPTS
                ):
                    refused_followups += 1
                    self._say(
                        f"the interpretation authored a follow-up it could not "
                        f"submit; retrying that phase "
                        f"({refused_followups} of {_FOLLOWUP_SUBMIT_ATTEMPTS})"
                    )
                    current = self._invoke_agent("interpret", source=current)
                    continue
                # An interpretation that ended without a complete verdict and
                # without a follow-up to submit is repeated on the same result.
                # Raising instead used to fail the same way on every restart,
                # because a resumed run reads that same last outcome, so the Job
                # used up its retries without running the phase again. The count
                # restarts with each new benchmark and with each resume, which
                # the Job's backoff limit bounds.
                if (
                    phase == "interpret"
                    and not outcome.get("validated_path")
                    and incomplete_interpretations < _INCOMPLETE_INTERPRETATION_ATTEMPTS
                ):
                    incomplete_interpretations += 1
                    self._say(
                        f"the interpretation ended without a complete verdict; "
                        f"repeating that phase ({incomplete_interpretations} of "
                        f"{_INCOMPLETE_INTERPRETATION_ATTEMPTS})"
                    )
                    # A resumed run has not started the server yet; bringing up
                    # one that is already running changes nothing.
                    self._start_server()
                    current = self._invoke_agent("interpret", source=current)
                    continue
                raise LifecycleError(
                    f"agent {phase} phase produced neither a submitted benchmark "
                    "nor a complete final verdict"
                )
        finally:
            self._stop_server_at_exit()

    def execute(self, investigation: Path, interpret: bool = True) -> Path:
        """Submit the validated design of an investigation's latest phase.

        :param investigation: The investigation directory.
        :param interpret: Go on like :meth:`run` with ``resume``: interpret the
            result, and run its follow-ups. Otherwise stop once the report
            exists, without ever starting the model server.
        :return: The investigation directory.
        :rtype: Path
        :raises LifecycleError: When there is nothing to submit, the submission
            is refused, or the benchmark fails.
        """
        if self._executor is None:
            raise LifecycleError("this lifecycle has no executor for validated designs")
        self._set_investigation(investigation)
        self._say(f"investigation: {investigation}")
        try:
            submission = self._executor(investigation)
        except execute_module.ExecuteError as error:
            raise LifecycleError(str(error)) from error
        code = str(submission["code"])
        self._say(f"submitted benchmark {code}; log: {submission.get('log')}")
        if interpret:
            return self.run(task=None, resume=investigation)
        report = self._wait_for_report(code)
        self._say(f"benchmark {code} finished: {report}")
        return investigation

    def interpret_once(
        self, investigation: Path, extra_arguments: Sequence[str] = (),
    ) -> Path:
        """Interpret an investigation's latest result once, and stop.

        The phase runs as a dry run: a follow-up it decides on is authored and
        validated, not submitted, so :meth:`execute` can run it later.

        :param investigation: The investigation directory.
        :param extra_arguments: Added to the interpret phase's command line.
        :return: The investigation directory.
        :rtype: Path
        :raises LifecycleError: When the interpretation does not complete.
        """
        self._set_investigation(investigation)
        self._say(f"investigation: {investigation}")
        arguments = list(extra_arguments)
        if "--dry-run" not in self.agent_command:
            arguments.append("--dry-run")
        try:
            self._start_server()
            for attempt in range(_INCOMPLETE_INTERPRETATION_ATTEMPTS + 1):
                if attempt:
                    self._say(
                        f"the interpretation ended without a complete verdict; "
                        f"repeating that phase ({attempt} of "
                        f"{_INCOMPLETE_INTERPRETATION_ATTEMPTS})")
                self._invoke_agent("interpret", source=investigation,
                                   extra_arguments=arguments)
                _, outcome = self._read_phase_state(investigation)
                if outcome.get("phase_complete") is True:
                    return investigation
            raise LifecycleError(
                f"the interpretation of {investigation.name} did not complete")
        finally:
            self._stop_server_at_exit()

    def _stop_server_at_exit(self) -> None:
        """Stop the model server when a lifecycle ends, however it ends.

        Resource safety wins even when the model, benchmark, login, or the
        wrapper itself fails. down is idempotent and preserves the PVC.
        """
        primary_error = sys.exc_info()[0] is not None
        try:
            self._stop_server()
        except Exception as error:
            if not primary_error:
                raise
            self._say(f"warning: could not stop model server during cleanup: {error}",
                      error=True)

    def _say(self, message: str, error: bool = False) -> None:
        """Print a message on the console, labelled, and copy it to the output.

        :param message: The message.
        :param error: Print on standard error rather than standard output.
        """
        print(f"{self.label}{message}", file=sys.stderr if error else sys.stdout,
              flush=True)
        if self._output is not None:
            print(message, file=self._output, flush=True)

    def _set_investigation(self, investigation: Path) -> None:
        """Name the investigation and write the server events that waited for it."""
        self._investigation = investigation
        pending, self._pending_server_events = self._pending_server_events, []
        for event in pending:
            _append_event(investigation, event)

    def _record_server_event(self, action: str, **fields: Any) -> None:
        """Append a ``model_server`` event to the investigation's trajectory.

        The agent writes the trajectory only while a phase runs, and the
        lifecycle starts and stops the server only between phases, so the two
        never write at the same time.

        :param action: ``up`` or ``down``.
        :param fields: Times and the facts of :func:`_model_server_facts`.
        """
        event = {"ts": _now(), "type": "model_server", "action": action,
                 "owner": _SHARED_SERVER if self.server.shared else _BUNDLED_SERVER,
                 **fields}
        if self._investigation is None:
            self._pending_server_events.append(event)
        else:
            _append_event(self._investigation, event)

    def _read_server_facts(self, base_url: str | None) -> dict[str, Any]:
        """Read the server's facts; a failure is recorded, never raised."""
        try:
            return (self._server_facts or _model_server_facts)(base_url)
        except Exception as error:  # noqa: BLE001 -- the record must not stop the run
            return {"facts_error": f"{type(error).__name__}: {error}"}

    def _read_sampling(self, facts: dict[str, Any]) -> dict[str, Any] | None:
        """Read the sampling parameters the server applied since the recorded start.

        :param facts: The server's facts, naming its pod and container.
        :return: See :func:`_server_sampling`; ``None`` when no pod or start time
            is known. A failure is recorded, never raised.
        """
        if not facts.get("pod") or not facts.get("container") or not self._server_answered_at:
            return None
        try:
            return (self._server_sampling or _server_sampling)(
                facts["pod"], facts["container"], self._server_answered_at)
        except Exception as error:  # noqa: BLE001 -- the record must not stop the run
            return {"error": f"{type(error).__name__}: {error}"}

    def _stop_server(self) -> None:
        """Stop the model server and record how long it was online.

        The facts, and the sampling parameters from the server's request log,
        are read before the stop, while the pod still exists. A shared server
        is left running for other lifecycles; its event says so. Only a
        recorded start gets a stop event, so the stop in the final cleanup
        after an earlier stop records nothing.
        """
        record = self.server.bundled and self._server_up
        requested_at = _now()
        facts = self._read_server_facts(None) if record else {}
        sampling = self._read_sampling(facts) if record else None
        self.server.switch("down")
        if not record:
            return
        self._server_up = False
        if sampling is not None:
            facts["sampling"] = sampling
        if self.server.shared:
            self._record_server_event("down", requested_at=requested_at, stopped=False,
                                      **facts)
            return
        stopped_at = _now()
        self._record_server_event(
            "down", requested_at=requested_at, stopped=True, stopped_at=stopped_at,
            online_seconds=_seconds_between(facts.get("pod_ready_at"), stopped_at),
            **facts)

    def _start_server(self) -> None:
        """Start the model server, retrying while shared GPU capacity is unavailable.

        The first successful start after a stop is recorded as a
        ``model_server`` event: when it was asked for, when it answered, and
        the facts of the server (node, GPU, image, vLLM version).
        """
        requested_at = _now()
        attempt = 0
        while True:
            attempt += 1
            try:
                self.server.switch("up")
                if self.server.bundled and not self._server_up:
                    self._server_up = True
                    answered_at = _now()
                    self._server_answered_at = answered_at
                    self._record_server_event(
                        "up", requested_at=requested_at, answered_at=answered_at,
                        startup_seconds=_seconds_between(requested_at, answered_at),
                        attempts=attempt, **self._read_server_facts(self._server_base_url))
                return
            except LifecycleError as error:
                if (
                    self.config.server_start_attempts > 0
                    and attempt >= self.config.server_start_attempts
                ):
                    raise
                self._say(
                    f"warning: model server start attempt {attempt} failed: {error}; "
                    f"retrying in {self.config.server_retry_seconds:g}s",
                    error=True,
                )
                self._sleep(self.config.server_retry_seconds)

    def _invoke_agent(
        self, phase: str, task: str | None = None, source: Path | None = None,
        extra_arguments: Sequence[str] = (),
    ) -> Path:
        command = [*self.agent_command, "--phase", phase, *extra_arguments]
        record: Path | None = None
        if phase in ("design", "baseline"):
            command.extend(["--task", task or ""])
            # The child names its own investigation directory in this file.
            # Looking for the newest directory instead would hand every
            # lifecycle running side by side the same, latest one.
            descriptor, name = tempfile.mkstemp(prefix="agent-run-", suffix=".txt")
            os.close(descriptor)
            record = Path(name)
            command.extend(["--run-record", str(record)])
        else:
            if source is None:
                raise LifecycleError("interpretation needs the current investigation")
            command.extend(["--run", str(source)])
            if self.interpret_model:
                # Judging a finished result is harder than designing one, so the
                # verdict may run on a stronger model. argparse keeps the last
                # --model it parses, so this overrides the base command's.
                command.extend(["--model", self.interpret_model])

        self._say(f"starting the {phase} phase")
        log = source / "trajectory.jsonl" if source is not None else None
        previous_size = log.stat().st_size if log is not None and log.is_file() else None
        # A replica's phases write to its own log, so that several running
        # side by side do not interleave on one console.
        redirect: dict[str, Any] = (
            {"stdout": self._output, "stderr": subprocess.STDOUT}
            if self._output is not None else {}
        )
        try:
            result = subprocess.run(command, cwd=self.config.root, check=False, **redirect)
            recorded = record.read_text(encoding="utf-8").strip() if record else ""
        finally:
            if record is not None:
                record.unlink(missing_ok=True)
        if phase in ("design", "baseline"):
            investigation = Path(recorded) if recorded else None
            if investigation is None or not (investigation / "trajectory.jsonl").is_file():
                raise LifecycleError(
                    f"agent {phase} phase created no investigation "
                    f"(exit code {result.returncode})"
                )
            investigation = investigation.resolve()
        else:
            if source is None:
                raise LifecycleError("interpretation needs an investigation")
            investigation = source.resolve()
            current_log = investigation / "trajectory.jsonl"
            if (
                previous_size is None
                or not current_log.is_file()
                or current_log.stat().st_size <= previous_size
            ):
                raise LifecycleError(
                    f"agent interpret phase did not append to {current_log} "
                    f"(exit code {result.returncode})"
                )
        if result.returncode:
            raise LifecycleError(
                f"agent {phase} phase failed with exit code {result.returncode}; "
                f"investigation: {investigation}"
                f"{_failure_reason(investigation)}"
            )
        return investigation

    def _run_baseline(self, task: str) -> Path | None:
        """Answer the question from the bare model before the real design starts.

        The baseline is a comparison point, not part of the deliverable, so a
        failure here is reported and the run continues rather than being lost
        with it. The model server is already up for the design phase, so this
        adds one short model call and no extra server cycle.

        :param task: The question, forwarded verbatim to the baseline phase.
        :return: The baseline investigation directory, or ``None`` when it failed.
        :rtype: Path | None
        """
        try:
            baseline_run = self._invoke_agent("baseline", task=task)
        except LifecycleError as error:
            self._say(f"warning: baseline phase did not complete: {error}", error=True)
            return None
        self._say(f"baseline answer: {baseline_run / 'answer.md'}")
        return baseline_run

    def _read_phase_state(self, run: Path) -> tuple[str, dict[str, Any]]:
        log = run / "trajectory.jsonl"
        if not log.is_file():
            raise LifecycleError(f"trajectory log not found: {log}")
        phase: str | None = None
        outcome: dict[str, Any] | None = None
        for line in log.read_text(encoding="utf-8").splitlines():
            event = json.loads(line)
            if event.get("type") == "meta" and event.get("phase"):
                phase = str(event["phase"])
            elif event.get("type") == "outcome":
                outcome = event
        if phase not in {"design", "interpret"} or outcome is None:
            raise LifecycleError(f"trajectory has no complete phase outcome: {log}")
        return phase, outcome

    def _is_final(self, phase: str, outcome: dict[str, Any]) -> bool:
        if phase == "interpret":
            return outcome.get("phase_complete") is True
        # Only a dry run ends at design: it validates and stops, with no
        # benchmark to wait for. Any other design that reaches here submitted
        # nothing -- it ran out of validation attempts or turns -- and saying
        # "final verdict" of it would name an answer file that was never written.
        return "--dry-run" in self.agent_command and bool(outcome.get("summary"))

    def _result_directory(self, code: str, status_file: Path) -> Path:
        """Return where a submitted benchmark is writing its results.

        Read from the status file the agent wrote at submission, so the wrapper
        cannot disagree with the agent about where a run landed. ``--results``
        remains a fallback for a status file written before that field existed.

        :param code: Experiment code of the submitted benchmark.
        :param status_file: The agent's status file for that code.
        :return: The run's result directory.
        :rtype: Path
        :raises LifecycleError: When neither source can name the directory.
        """
        if status_file.is_file():
            recorded = json.loads(status_file.read_text(encoding="utf-8")).get("results")
            if recorded:
                return Path(recorded)
        if self.config.results is None:
            raise LifecycleError(
                f"cannot locate results for benchmark {code}: no directory recorded "
                f"in {status_file}, and no --results given"
            )
        return self.config.results / code

    def _wait_for_report(self, code: str) -> Path:
        status_file = self.config.status / f"{code}.json"
        report = self._result_directory(code, status_file) / "report" / "index.md"
        deadline = (
            time.monotonic() + self.config.benchmark_timeout_seconds
            if self.config.benchmark_timeout_seconds > 0 else None
        )
        # The switch script announces the shutdown itself when there is one.
        self._say(f"waiting for benchmark {code}")
        started = time.monotonic()
        next_notice = started + _WAIT_NOTICE_SECONDS
        next_scheduling_check = started + _SCHEDULING_CHECK_SECONDS
        refused_since: float | None = None
        while not report.is_file():
            if time.monotonic() >= next_notice:
                minutes = (time.monotonic() - started) / 60
                self._say(f"benchmark {code} still running after {minutes:.0f} min")
                next_notice += _WAIT_NOTICE_SECONDS
            if time.monotonic() >= next_scheduling_check:
                next_scheduling_check += _SCHEDULING_CHECK_SECONDS
                refused = self._refused_pods(code)
                if refused:
                    if refused_since is None:
                        refused_since = time.monotonic()
                        self._say(f"benchmark {code} has Pods the scheduler is "
                                  f"refusing:\n  " + "\n  ".join(refused))
                    elif (
                        self.config.unschedulable_timeout_seconds > 0
                        and time.monotonic() - refused_since
                        >= self.config.unschedulable_timeout_seconds
                    ):
                        # No state is recorded: the cleanup does not stop
                        # bexhoma's process, and while it may still run the
                        # harness must count this benchmark as occupying the
                        # cluster.
                        self._cleanup_failed_benchmark(code, "given up as unschedulable")
                        raise LifecycleError(
                            f"benchmark {code} was unschedulable for "
                            f"{self.config.unschedulable_timeout_seconds / 60:.0f} "
                            f"min and was "
                            f"given up:\n  " + "\n  ".join(refused)
                        )
                elif refused == []:
                    refused_since = None
            if status_file.is_file():
                status = json.loads(status_file.read_text(encoding="utf-8"))
                if status.get("state") in ("failed", "stopped"):
                    self._record_stopped_in_study(code, status["state"])
                    self._cleanup_failed_benchmark(code, status["state"])
                    raise LifecycleError(f"benchmark {code} is marked {status['state']}")
                pid = status.get("pid")
                if isinstance(pid, int) and pid > 0 and not _pid_alive(pid):
                    # Like the harness: a run that had created its result folder
                    # was stopped; one that had not failed to start.
                    state = "stopped" if report.parent.parent.is_dir() else "failed"
                    _record_benchmark_state(status_file, state)
                    self._record_stopped_in_study(code, state)
                    self._cleanup_failed_benchmark(code, state)
                    raise LifecycleError(
                        f"benchmark {code} process {pid} exited before producing {report}"
                    )
            if deadline is not None and time.monotonic() >= deadline:
                raise LifecycleError(f"timed out waiting for benchmark {code}: {report}")
            self._sleep(self.config.poll_seconds)
        _record_benchmark_state(status_file, "finished")
        return report

    def _record_stopped_in_study(self, code: str, state: str) -> None:
        """Note in the study that one of its benchmarks ended without a report.

        :param code: The experiment code.
        :param state: ``stopped`` or ``failed``, as the status file says.
        """
        if self._investigation is None:
            return
        record = study.load(self._investigation)
        if record is None:
            return
        study.set_standing(record, code, *study.unreported_standing(state))
        study.save(self._investigation, record)

    def _cleanup_failed_benchmark(self, code: str, reason: str = "failed") -> None:
        """Remove live Kubernetes objects of a run that will not finish.

        :param code: The experiment code.
        :param reason: How it ended, as the console says it: ``stopped``,
            ``failed`` or ``given up as unschedulable``.
        """
        self._say(f"benchmark {code} {reason}; removing its cluster resources")
        result = subprocess.run(
            [sys.executable, "-c", _MANAGER_ENTRY, "stop", "-e", code],
            cwd=self.config.root,
            check=False,
        )
        if result.returncode:
            self._say(
                f"warning: cleanup for benchmark {code} exited with "
                f"status {result.returncode}",
                error=True,
            )


def _record_benchmark_state(status_file: Path, state: str) -> None:
    """Persist a benchmark state the lifecycle has just observed.

    The harness writes ``running`` at submission and derives later states only
    when it lists results, which a sequential investigation never does, so
    without this the file keeps saying ``running`` after the benchmark ended.
    Only states the harness would derive itself are written -- a report means
    finished, an exited process without one means stopped, or failed when it
    had not created its result folder -- so the file and the harness's check
    against two runs sharing the cluster never disagree.

    :param status_file: The benchmark's status file; nothing is written when
        the harness recorded none.
    :type status_file: Path
    :param state: ``finished``, ``stopped`` or ``failed``.
    :type state: str
    """
    if not status_file.is_file():
        return
    status = json.loads(status_file.read_text(encoding="utf-8"))
    status["state"] = state
    status_file.write_text(json.dumps(status, indent=2), encoding="utf-8")


def _link_baseline(design_run: Path, baseline_run: Path) -> None:
    """Record in the design trajectory where the bare-model baseline answer lives.

    The baseline runs as its own investigation, so this one event is what ties
    the two together: reading the design trajectory then leads to the answer the
    full pipeline is being compared against.

    :param design_run: Investigation directory the design phase created.
    :param baseline_run: Investigation directory the baseline phase created.
    """
    _append_event(design_run, {
        "ts": _now(),
        "type": "baseline",
        "run": str(baseline_run),
        "answer": str(baseline_run / "answer.md"),
    })


def _append_event(run: Path, event: dict[str, Any]) -> None:
    """Append one event to an investigation's trajectory.

    :param run: Investigation directory.
    :param event: JSON-serialisable event, with ``ts`` and ``type``.
    """
    with (run / "trajectory.jsonl").open("a", encoding="utf-8") as log:
        log.write(json.dumps(event) + "\n")


def _failure_reason(run: Path) -> str:
    """Read from the trajectory why a phase stopped, to report it where it failed.

    The agent explains itself on the way out, but that scrolls past during a long
    run, and an exit code and a directory tell an operator nothing about why a
    question could not be answered. The refusal that ended the attempt, the
    harness's reason for ending the phase and the agent's own closing account
    are all durable, so they are repeated here. Only the last phase counts: an
    interpretation that fails writes no outcome, and the design's account from
    hours earlier would otherwise be reported as its own.

    :param run: Investigation directory of the phase that failed.
    :return: Indented lines to append to the error message, empty when the
        trajectory says nothing useful.
    :rtype: str
    """
    log = run / "trajectory.jsonl"
    if not log.is_file():
        return ""
    refusal = ""
    error = ""
    summary = ""
    crash_trace = ""
    for line in log.read_text(encoding="utf-8").splitlines():
        try:
            event = json.loads(line)
        except json.JSONDecodeError:
            # A killed process can leave its last line half written.
            continue
        if event.get("type") == "meta" and event.get("phase"):
            refusal = error = summary = crash_trace = ""
        elif event.get("type") == "tool_call":
            result = event.get("result") or {}
            refusals = result.get("errors") or []
            if refusals:
                refusal = str(refusals[0].get("message", "")).strip()
            elif result.get("error"):
                refusal = str(result["error"]).strip()
        elif event.get("type") == "phase_error":
            error = str(event.get("reason") or "").strip()
            if error and event.get("turns") is not None:
                error += f" after {event['turns']} turns"
            if event.get("traceback"):
                # A crash, not a refusal, ended the phase: the refusal before it
                # was one the agent had already been answered with.
                refusal = ""
                crash_trace = str(event["traceback"])
        elif event.get("type") == "outcome":
            summary = str(event.get("summary") or "").strip()
    parts = []
    if refusal:
        parts.append(f"last refusal: {refusal[:_REASON_CHARS]}")
    if error:
        parts.append(f"phase ended: {error[:_REASON_CHARS]}")
    if crash_trace:
        parts.append(f"traceback: {crash_trace}")
    if summary:
        parts.append(f"the agent reported: {summary[:_REASON_CHARS]}")
    return "".join(f"\n  {part}" for part in parts)


def _pid_alive(pid: int) -> bool:
    """Report whether a process ID is currently running.

    ``os.kill(pid, 0)`` is a POSIX liveness probe; on Windows signal 0 instead
    triggers a console-control event, so that platform is probed through the
    Win32 API directly.

    :param pid: Process ID to probe.
    :return: ``True`` if the process exists (including when its liveness
        cannot be determined because it belongs to another user), ``False``
        otherwise.
    :rtype: bool
    """
    if os.name == "nt":
        import ctypes
        process_query_limited_information = 0x1000
        handle = ctypes.windll.kernel32.OpenProcess(
            process_query_limited_information, False, pid
        )
        if not handle:
            return False
        ctypes.windll.kernel32.CloseHandle(handle)
        return True
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    except PermissionError:
        return True
    return True


def _raise_on_signal(number: int, _frame: Any) -> None:
    """Turn a termination signal into the exception the cleanup path expects.

    :param number: Signal number delivered to this process.
    :param _frame: Interrupted stack frame, unused.
    :raises LifecycleError: Always, so that :meth:`AgentLifecycle.run` stops the
        model server on its way out.
    """
    raise LifecycleError(f"received {signal.Signals(number).name}")


def _install_signal_handlers() -> None:
    """Make polite termination and terminal hangup run the cleanup path.

    Python's defaults end the process outright, which would leave the GPU held
    by a server nobody is going to use. Raising instead unwinds through
    ``subprocess.run``, which kills the agent child, and then through the
    ``finally`` block that shuts the server down.
    """
    for name in ("SIGTERM", "SIGHUP"):
        number = getattr(signal, name, None)
        if number is not None:
            signal.signal(number, _raise_on_signal)


def _path_from_root(root: Path, value: str) -> Path:
    path = Path(value)
    return path.resolve() if path.is_absolute() else (root / path).resolve()


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Run the agent with vLLM off while submitted benchmarks execute.")
    start = parser.add_mutually_exclusive_group(required=True)
    start.add_argument("--task", help="question for a new design run")
    start.add_argument("--resume", help="submitted investigation to resume")
    start.add_argument(
        "--execute", metavar="IDS",
        help="comma-separated investigations (name, unique name prefix or path) "
             "whose latest phase holds a validated design not yet submitted, "
             "e.g. from --dry-run: submit each, then go on like --resume")
    start.add_argument(
        "--interpret", metavar="IDS",
        help="comma-separated investigations: interpret the latest result of "
             "each once and stop; a follow-up is only authored and validated. "
             "With --replicas N, each investigation is copied to <id>-1 ... "
             "<id>-N first and every copy interprets the result on its own")
    parser.add_argument(
        "--no-interpret", action="store_true",
        help="with --execute: stop once the benchmark's report exists; the "
             "model server is never started")
    parser.add_argument("--model", default=os.environ.get("AGENT_MODEL"))
    parser.add_argument("--interpret-model",
                        default=os.environ.get("AGENT_INTERPRET_MODEL"),
                        help="model for the interpretation phase; defaults to "
                             "--model, so the verdict can run on a stronger "
                             "model than the design")
    parser.add_argument("--base-url", default=os.environ.get(
        "AGENT_BASE_URL", "http://localhost:8001/v1"))
    parser.add_argument("--api-key", default=os.environ.get("AGENT_API_KEY", "EMPTY"))
    parser.add_argument("--root", default=os.getcwd())
    parser.add_argument("--results", default=os.environ.get("AGENT_RESULTS"),
                        help="bexhoma's result folder; defaults to the resultfolder "
                             "declared in cluster.config")
    parser.add_argument("--trajectories", default=None,
                        help="directory holding investigation trajectories; "
                             "defaults to the 'agent' subdirectory of the "
                             "result folder declared in cluster.config")
    parser.add_argument("--status", default=None,
                        help="per-experiment status files; defaults to the "
                             "'status' subdirectory beside the trajectories")
    parser.add_argument(
        "--server-script",
        default="agent/model_server.ps1" if sys.platform == "win32"
        else "agent/model_server.sh",
    )
    parser.add_argument(
        "--model-server-manifest",
        default=os.environ.get("MODEL_SERVER_MANIFEST"),
        help="k8s manifest the server switch applies, e.g. "
             "agent/k8s/vllm-glm45-air-int4.yml to deploy GLM-4.5-Air "
             "instead of the default Qwen3.8 manifest; defaults to "
             "MODEL_SERVER_MANIFEST, and in turn to the server script's own "
             "default when neither is set",
    )
    parser.add_argument("--poll-seconds", type=float, default=30.0)
    parser.add_argument("--benchmark-timeout-seconds", type=float, default=0.0,
                        help="zero waits indefinitely")
    parser.add_argument("--unschedulable-timeout-seconds", type=float, default=0.0,
                        help="give a benchmark up, and remove it from the cluster, "
                             "once its Pods have been unschedulable this long; "
                             "zero lets them pend indefinitely")
    parser.add_argument("--server-retry-seconds", type=float, default=60.0)
    parser.add_argument(
        "--server-start-attempts", type=int, default=0,
        help="model-server start attempts; zero retries until capacity returns",
    )
    parser.add_argument("--attempts", type=int, default=_DEFAULT_ATTEMPTS)
    parser.add_argument("--followups", type=int, default=1)
    parser.add_argument(
        "--temperature", type=float, default=None,
        help="sampling temperature forwarded to every phase; by default none "
             "is sent and the model server's own default applies, which the "
             "manifests in agent/k8s set to the model card's recommendation "
             "(DEFAULT_TEMPERATURE); 0 decodes greedily")
    parser.add_argument("--max-tokens", type=int, default=16384)
    parser.add_argument(
        "--enable-thinking", action="store_true",
        default=_env_flag("AGENT_ENABLE_THINKING", default=False),
        help="ask the chat template for thinking mode on every turn via "
             "chat_template_kwargs (AGENT_ENABLE_THINKING); vLLM's switch for "
             "a hybrid reasoning model such as GLM-4.5-Air or Qwen3; forwarded "
             "to every phase's agent.harness.agent invocation",
    )
    parser.add_argument("--catalog", default="contracts/contract_catalog.yml")
    parser.add_argument("--environment", default="environment.yml",
                        help="cluster descriptor from `bexhoma environment create`; "
                             "defaults to environment.yml in the working directory")
    parser.add_argument("--method",
                        default=os.environ.get(
                            "AGENT_METHOD", "agent/handbook/handbook.md"),
                        help="experiment design handbook; set AGENT_METHOD empty, or "
                             "pass an empty string, to design without one")
    parser.add_argument("--inbox", default=None,
                        help="draft specifications directory; defaults to the "
                             "'inbox' subdirectory beside the trajectories")
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument(
        "--allow-parallel-runs", action="store_true",
        default=_env_flag("AGENT_ALLOW_PARALLEL_RUNS", default=False),
        help="let this investigation submit while another agent-started "
             "experiment is still benchmarking (AGENT_ALLOW_PARALLEL_RUNS); "
             "forwarded to every phase's agent.harness.agent invocation",
    )
    parser.add_argument(
        "--baseline", action=argparse.BooleanOptionalAction,
        default=_env_flag("AGENT_BASELINE", default=False),
        help="also answer the question with the bare model -- no catalog, "
             "handbook, or tools -- as a separate investigation, for comparison "
             "with the full pipeline (AGENT_BASELINE; off by default)",
    )
    parser.add_argument(
        "--replicas", type=int, default=1,
        help="run this many investigations of the task in step, sharing each "
             "model-server start; needs --allow-parallel-runs. With --interpret, "
             "interpret each result this many times, each in its own copy of "
             "the investigation. Not with --resume or --execute",
    )
    return parser


def _copy_investigation(source: Path, count: int) -> list[Path]:
    """Copy an investigation ``count`` times, to the next free ``<id>-<n>``.

    Each copy is a study of its own: its ``study.yml`` names it, and the
    investigation it was copied from. The source's final answer is not
    copied, since each copy writes its own.

    :param source: The investigation directory.
    :param count: How many copies.
    :return: The copies, in suffix order.
    :rtype: list[Path]
    """
    suffixes = (path.name[len(source.name) + 1:]
                for path in source.parent.glob(f"{source.name}-*"))
    first = max((int(suffix) for suffix in suffixes if suffix.isdigit()), default=0) + 1
    copies = []
    for number in range(first, first + count):
        target = source.parent / f"{source.name}-{number}"
        shutil.copytree(source, target)
        (target / "answer.md").unlink(missing_ok=True)
        record = study.load(target)
        if record is not None:
            record["study_id"] = target.name
            record["copy_of"] = source.name
            study.save(target, record)
        copies.append(target)
    return copies


def _report_of(config: LifecycleConfig, results_root: Path | None, code: str) -> Path:
    """Return where the report of a benchmark is, as the status file records it."""
    status_file = config.status / f"{code}.json"
    if status_file.is_file():
        recorded = json.loads(status_file.read_text(encoding="utf-8")).get("results")
        if recorded:
            return Path(recorded) / "report" / "index.md"
    base = config.results or results_root
    if base is None:
        raise LifecycleError(f"cannot locate the results of benchmark {code}")
    return base / code / "report" / "index.md"


#: One lifecycle of a cohort: the name of its log file, its console label, and
#: what it runs, which returns the line reported when it succeeded.
_Job = tuple[str, str, Callable[[AgentLifecycle], str]]


def _run_cohort(
    args: argparse.Namespace,
    config: LifecycleConfig,
    agent_command: Sequence[str],
    server: ModelServer,
    lifecycle_type: Callable[..., AgentLifecycle] | None = None,
    jobs: Sequence[_Job] | None = None,
    executor: Callable[[Path], dict[str, Any]] | None = None,
) -> int:
    """Run several lifecycles in step on one model server.

    By default these are ``args.replicas`` lifecycles of ``args.task``;
    ``jobs`` runs others instead, one per investigation of ``--execute`` or
    ``--interpret``. Each runs in its own thread and writes its phases to its
    own log under ``<trajectories>/cohorts/<timestamp>/``; the console keeps
    the lifecycles' own messages, labelled.

    :param args: Parsed arguments; ``replicas`` and ``task`` are used here.
    :param config: Paths and timing shared by every lifecycle.
    :param agent_command: The agent invocation shared by every lifecycle.
    :param server: The real model server, switched by the cohort.
    :param lifecycle_type: The lifecycle class; tests replace it.
    :param jobs: What each lifecycle runs; ``None`` runs the task's replicas.
    :param executor: Submits a validated design, for :meth:`AgentLifecycle.execute`.
    :return: Zero when every lifecycle succeeded, else one.
    :rtype: int
    """
    if jobs is None:
        jobs = [
            (f"replica-{number}", f"[replica {number}] ",
             lambda lifecycle: f"final verdict: "
                               f"{lifecycle.run(task=args.task) / 'answer.md'}")
            for number in range(1, args.replicas + 1)
        ]
    cohort = CohortServer(server, len(jobs))
    logs = (config.trajectories / "cohorts"
            / datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%f"))
    logs.mkdir(parents=True, exist_ok=True)
    print(f"running {len(jobs)} lifecycles in step; their logs are in {logs}",
          flush=True)
    outcomes: dict[int, str | BaseException] = {}

    def member(index: int, log_name: str, label: str,
               action: Callable[[AgentLifecycle], str]) -> None:
        try:
            with (logs / f"{log_name}.log").open("w", encoding="utf-8") as output:
                lifecycle = (lifecycle_type or AgentLifecycle)(
                    config, agent_command, cohort,
                    interpret_model=args.interpret_model, baseline=args.baseline,
                    server_base_url=args.base_url, output=output,
                    label=label, executor=executor)
                outcomes[index] = action(lifecycle)
        except BaseException as error:  # noqa: BLE001 -- reported per lifecycle
            outcomes[index] = error
            # Said now as well, not only in the summary after the slowest
            # member ends: a member failing at submission would otherwise
            # leave its log silent for as long as the others benchmark.
            print(f"{label}error: {error}", file=sys.stderr, flush=True)
            try:
                with (logs / f"{log_name}.log").open("a", encoding="utf-8") as output:
                    output.write(f"error: {error}\n")
            except OSError:
                pass
        finally:
            cohort.leave()

    threads = [threading.Thread(target=member, args=(index, *job), daemon=True,
                                name=job[0])
               for index, job in enumerate(jobs)]
    for thread in threads:
        thread.start()
    try:
        # A join with a timeout lets Ctrl-C and SIGTERM reach this thread.
        while any(thread.is_alive() for thread in threads):
            for thread in threads:
                thread.join(timeout=1.0)
    except (LifecycleError, KeyboardInterrupt) as error:
        # The lifecycles are daemon threads and end with this process; the
        # server they share is stopped here, since none of them will.
        print(f"error: {error}; stopping the model server", file=sys.stderr)
        server.switch("down")
        return 1

    failed = 0
    for index in sorted(outcomes):
        outcome = outcomes[index]
        label = jobs[index][1]
        if isinstance(outcome, BaseException):
            failed += 1
            print(f"{label}error: {outcome}", file=sys.stderr)
        else:
            print(f"{label}{outcome}")
    if server.shared:
        print("model server left running; its idle watchdog releases the GPU")
    elif server.bundled:
        print("model server is down")
    return 1 if failed else 0


def _identifiers(value: str) -> list[str]:
    return [part.strip() for part in value.split(",") if part.strip()]


def _step_jobs(
    args: argparse.Namespace, config: LifecycleConfig, results_root: Path | None,
) -> list[_Job]:
    """Resolve ``--execute`` or ``--interpret`` to the lifecycles they run.

    Every investigation is checked before anything starts, so a mistyped
    identifier or a missing report does not leave the others half run.

    :raises execute_module.ExecuteError: When an investigation cannot take
        the step.
    """
    jobs: list[_Job] = []
    if args.execute:
        for identifier in _identifiers(args.execute):
            investigation = execute_module.resolve_investigation(
                config.trajectories, identifier)
            execute_module.latest_validated_phase(investigation, config.status)
            interpret = not args.no_interpret

            def run(lifecycle: AgentLifecycle, investigation=investigation,
                    interpret=interpret) -> str:
                done = lifecycle.execute(investigation, interpret=interpret)
                return (f"final verdict: {done / 'answer.md'}" if interpret
                        else f"executed: {done}")
            jobs.append((investigation.name, f"[{investigation.name}] ", run))
        return jobs
    investigations = []
    for identifier in _identifiers(args.interpret):
        investigation = execute_module.resolve_investigation(
            config.trajectories, identifier)
        code = execute_module.latest_result_code(investigation)
        if code is None:
            raise execute_module.ExecuteError(
                f"{investigation.name} ran no benchmark, so there is nothing to interpret")
        try:
            report = _report_of(config, results_root, code)
        except LifecycleError as error:
            raise execute_module.ExecuteError(str(error)) from error
        if not report.is_file():
            raise execute_module.ExecuteError(
                f"{investigation.name}: benchmark {code} has no report yet: {report}")
        investigations.append(investigation)
    for investigation in investigations:
        if args.replicas > 1:
            targets = _copy_investigation(investigation, args.replicas)
            # The copies share one result folder; none may overwrite the
            # summary of the investigation they were copied from there.
            extra = ["--no-summary-beside-result"]
        else:
            targets, extra = [investigation], []
        for target in targets:
            def run(lifecycle: AgentLifecycle, target=target, extra=extra) -> str:
                return f"interpreted: {lifecycle.interpret_once(target, extra)}"
            jobs.append((target.name, f"[{target.name}] ", run))
    return jobs


def _argument_error(args: argparse.Namespace) -> str | None:
    """Return why the wrapper's arguments do not go together, or ``None``.

    :param args: Parsed arguments.
    :return: The error message, without its ``error:`` prefix.
    :rtype: str | None
    """
    if not args.model:
        return "no model given; pass --model or set AGENT_MODEL"
    if (
        args.poll_seconds <= 0
        or args.benchmark_timeout_seconds < 0
        or args.unschedulable_timeout_seconds < 0
        or args.server_retry_seconds <= 0
        or args.server_start_attempts < 0
        or args.replicas < 1
    ):
        return ("polling/retry intervals and replicas must be positive and "
                "timeouts/attempts cannot be negative")
    if args.replicas > 1 and args.resume:
        return ("--resume continues one investigation; resume each replica "
                "on its own, with AGENT_MODEL_SERVER=shared")
    if args.replicas > 1 and args.execute:
        return "--execute submits each design once; --replicas applies to --task and --interpret"
    if args.no_interpret and not args.execute:
        return "--no-interpret goes with --execute"
    if (
        args.execute and len(_identifiers(args.execute)) > 1
        and not args.allow_parallel_runs
    ):
        return ("--execute with several investigations submits several "
                "experiments at once; pass --allow-parallel-runs (or set "
                "AGENT_ALLOW_PARALLEL_RUNS=1)")
    if args.replicas > 1 and args.task and not args.allow_parallel_runs:
        return ("--replicas submits several experiments at once; pass "
                "--allow-parallel-runs (or set AGENT_ALLOW_PARALLEL_RUNS=1)")
    return None


def main() -> int:
    # Same .env as the agent CLI reads, so the wrapper and its child phase agree
    # on which model server is meant without exporting anything by hand.
    load_dotenv()
    _install_signal_handlers()
    args = _parser().parse_args()
    error = _argument_error(args)
    if error:
        print(f"error: {error}", file=sys.stderr)
        return 2

    root = Path(args.root).resolve()
    # Checked here as well as in the phase itself, so a mistyped handbook path
    # is reported before a model server is started for a run that cannot use it.
    if args.method and not _path_from_root(root, args.method).is_file():
        print(f"error: no experiment design handbook at "
              f"{_path_from_root(root, args.method)}. Pass an existing --method, "
              "or an empty one (set AGENT_METHOD empty) to design without a "
              "handbook.", file=sys.stderr)
        return 2

    results = Path(args.results).resolve() if args.results else None
    if args.trajectories:
        trajectories = _path_from_root(root, args.trajectories)
    else:
        result_root = results or default_result_root(root)
        if result_root is None:
            print("error: no result folder. Bexhoma reads one from cluster.config "
                  "(cp k8s-cluster.config cluster.config), or pass --results, set "
                  "AGENT_RESULTS, or pass --trajectories", file=sys.stderr)
            return 2
        trajectories = result_root / _TRAJECTORY_SUBDIR

    # The draft inbox and the status files are shared agent state, so they sit
    # beside the investigation directories unless the operator overrides them.
    status = _path_from_root(root, args.status) if args.status else trajectories / "status"
    inbox = _path_from_root(root, args.inbox) if args.inbox else trajectories / "inbox"

    config = LifecycleConfig(
        root=root,
        trajectories=trajectories,
        results=results,
        status=status,
        inbox=inbox,
        server_script=_path_from_root(root, args.server_script),
        poll_seconds=args.poll_seconds,
        benchmark_timeout_seconds=args.benchmark_timeout_seconds,
        unschedulable_timeout_seconds=args.unschedulable_timeout_seconds,
        server_retry_seconds=args.server_retry_seconds,
        server_start_attempts=args.server_start_attempts,
    )
    # Keep credentials out of the child process command line, where tools such
    # as ps expose them. The agent already reads this inherited environment
    # variable, including when --api-key supplied the wrapper's override.
    os.environ["AGENT_API_KEY"] = args.api_key
    # agent/model_server.sh and its PowerShell port read MODEL_SERVER_MANIFEST
    # from the environment, not from an argument, so this is how --model-server-
    # manifest reaches the switch invoked below.
    if args.model_server_manifest:
        os.environ["MODEL_SERVER_MANIFEST"] = args.model_server_manifest
    agent_command = [
        sys.executable, "-m", "agent.harness.agent",
        "--model", args.model,
        "--base-url", args.base_url,
        "--root", str(root),
        "--trajectories", str(config.trajectories),
        "--status", str(config.status),
        "--attempts", str(args.attempts),
        "--followups", str(args.followups),
        "--max-tokens", str(args.max_tokens),
        "--catalog", args.catalog,
        "--environment", args.environment,
        # Forwarded even when empty: an empty value is how a run is asked to
        # design without the handbook, which is what the ablation compares.
        "--method", args.method,
        "--inbox", str(config.inbox),
    ]
    # Only forwarded when the operator overrode it; otherwise the agent reads
    # the result folder from Bexhoma's own configuration.
    if config.results is not None:
        agent_command.extend(["--results", str(config.results)])
    # Only forwarded when given; otherwise the model server's default applies.
    if args.temperature is not None:
        agent_command.extend(["--temperature", str(args.temperature)])
    if args.dry_run:
        agent_command.append("--dry-run")
    if args.enable_thinking:
        agent_command.append("--enable-thinking")
    if args.allow_parallel_runs:
        agent_command.append("--allow-parallel-runs")

    # .env says who owns the endpoint: bundled means the vLLM server is started
    # and stopped here, shared means it is started here but left for its idle
    # watchdog to stop, external means it is already running and is left alone.
    # Anything else is a typo, and guessing at one would quietly change which
    # lifecycle a run gets.
    owner = os.environ.get("AGENT_MODEL_SERVER", _BUNDLED_SERVER)
    if owner not in _SERVER_OWNERS:
        print(
            f"error: AGENT_MODEL_SERVER is {owner!r}; it must be "
            f"{' or '.join(sorted(_SERVER_OWNERS))}",
            file=sys.stderr,
        )
        return 2
    bundled = owner in (_BUNDLED_SERVER, _SHARED_SERVER)
    shared = owner == _SHARED_SERVER
    # The switch script must not replace a pod running another model while
    # other lifecycles may be using it; this tells it so.
    if shared:
        os.environ["MODEL_SERVER_SHARED"] = "1"
    if args.execute or args.interpret:
        results_root = config.results or default_result_root(root)
        try:
            jobs = _step_jobs(args, config, results_root)
        except execute_module.ExecuteError as error:
            print(f"error: {error}", file=sys.stderr)
            return 2

        def executor(investigation: Path) -> dict[str, Any]:
            # A workspace per submission: the lifecycles submit from threads.
            workspace = Workspace(
                root=str(root), inbox=str(config.inbox), catalog_path=args.catalog,
                environment_path=args.environment or None,
                method_path=args.method or None,
                results_root=str(results_root) if results_root else None,
                status_dir=str(config.status),
                allow_parallel_runs=args.allow_parallel_runs)
            return execute_module.execute(investigation, workspace)

        return _run_cohort(
            args, config, agent_command,
            ModelServer(config.server_script, bundled, shared=shared),
            jobs=jobs, executor=executor)
    if args.replicas > 1:
        return _run_cohort(
            args, config, agent_command,
            ModelServer(config.server_script, bundled, shared=shared))
    lifecycle = AgentLifecycle(
        config, agent_command,
        ModelServer(config.server_script, bundled, shared=shared),
        interpret_model=args.interpret_model, baseline=args.baseline,
        server_base_url=args.base_url)
    try:
        final_run = lifecycle.run(
            task=args.task,
            resume=_path_from_root(root, args.resume) if args.resume else None,
        )
    except (LifecycleError, KeyboardInterrupt) as error:
        print(f"error: {error}", file=sys.stderr)
        return 1

    answer = final_run / "answer.md"
    print(f"final verdict: {answer}")
    if shared:
        print("model server left running; its idle watchdog releases the GPU")
    elif bundled:
        print("model server is down")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
