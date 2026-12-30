"""Loading coordination and async data-loading for bexhoma configurations."""
from __future__ import annotations

import json
import logging
import os
import re
import shutil
import subprocess
import time
import threading
from dataclasses import dataclass, replace
from datetime import datetime, timezone
from math import ceil
from timeit import default_timer
from typing import Any, Callable, Optional, TYPE_CHECKING

from bexhoma import console
from ..cluster.process import (
    EXEC_LONG_TIMEOUT_SECONDS, exit_code_line, run_kubectl, script_end_line, start_process, wrap_script)
from ..cluster_calls import stored_pods
from .. import ddl_parameters
from .. import sut_restarts
from .manifest import JobSpec
from .sut_pod import first_sut_pod

if TYPE_CHECKING:
    from .base import SutConfiguration

__all__ = ['LoadingCoordinator', 'load_data_asynch', 'loading_script_errors', 'script_failed']

# kubectl exec reports a non-zero exit of the command on stderr; psql/ysqlsh go on
# after a failed statement and exit 0, so their error lines count too
# ("psql:/tmp/x.sql:14: ERROR:", mysql "ERROR 1146 ...", cockroach "ERROR: ...")
# Client errors in other formats (#848): a client's own "<client>: error: ..." (e.g. a
# connection failure), "Code: 60. DB::Exception: ...", "InvalidRequest: Error from server: ..."
# "bexhoma: kubectl exit code N" is appended by bexhoma whenever kubectl exits non-zero
# (cluster.process.exit_code_line): the script's own exit code, or a broken connection or stream,
# after which the outcome is unknown. It covers clients whose error lines match nothing
# here but that exit non-zero (mclient, cqlsh SyntaxException, sqlcmd -b).
_SCRIPT_ERROR_STDERR = re.compile(
    r'command terminated with exit code [1-9]|^bexhoma: kubectl exit code [1-9]'
    r'|^bexhoma: script ended without'
    r'|(^|:\s)(ERROR|FATAL|PANIC)\b'
    r'|^[\w.-]+: error:|\bDB::Exception\b|\bError from server\b', re.M)
# redis-cli prints error replies on stdout and exits 0; sqlplus prints its own errors
# (SP2-nnnn, e.g. an unknown command) on stdout, goes on even under WHENEVER SQLERROR
# EXIT, and exits 0
# Scripts run through cluster.process.wrap_script print BEXHOMA_SCRIPT_END:failed on a non-zero exit
_SCRIPT_ERROR_STDOUT = re.compile(
    r'^(\(error\) )?(ERR|WRONGTYPE|NOAUTH|NOPERM)\b|^SP2-\d{4}:|^BEXHOMA_SCRIPT_END:failed', re.M)


def script_failed(stdout: str, stderr: str) -> bool:
    """Whether a script run in a pod failed, judged from its output.

    No output at all means success; NOTICE/INFO lines (e.g. of ``VACUUM VERBOSE``)
    and client warnings do not count.

    :param stdout: Standard output of the script.
    :param stderr: Standard error of the script (with kubectl's exit-code line).
    :return: True if the script failed.
    :rtype: bool
    """
    return bool(_SCRIPT_ERROR_STDERR.search(stderr or '') or _SCRIPT_ERROR_STDOUT.search(stdout or ''))


def loading_script_errors(labels: dict) -> dict:
    """Failed loading scripts per phase, from the ``errors_<phase>`` labels of a SUT pod or volume.

    :param labels: Labels of the pod or PVC.
    :return: Phase to number of failed scripts, only phases with failures.
    :rtype: dict[str, int]
    """
    return {key[len('errors_'):]: int(value) for key, value in labels.items()
            if key.startswith('errors_') and str(value).isdigit() and int(value) > 0}


#: Attempts at writing the labels of a loading phase that kubectl rejects. An
#: unreachable cluster is retried before (see :func:`bexhoma.cluster.process.run_kubectl`).
LABEL_WRITE_ATTEMPTS = 3

#: Pause between two attempts at writing labels.
LABEL_WRITE_RETRY_SECONDS = 10

#: Characters of kubectl's stderr kept in a failure reason.
LABEL_ERROR_CHARS = 200


class LoaderThreadFailure(RuntimeError):
    """A loader thread could not write or read the labels that drive the load."""


def _kubectl_error(result) -> str:
    """Short form of why a kubectl command failed, for a failure reason."""
    text = ' '.join(result.stderr.split()) or f'exit code {result.returncode}'
    return text if len(text) <= LABEL_ERROR_CHARS else text[:LABEL_ERROR_CHARS - 3] + '...'


def write_loading_labels(kind: str, name: str, labels: dict, context: str) -> None:
    """Write the labels of a loading phase to a SUT pod or volume.

    The labels are the only way a loader thread reports to the experiment loop:
    a lost ``<phase>=True`` would make it wait for good. A rejected write is
    retried :data:`LABEL_WRITE_ATTEMPTS` times.

    :param kind: ``'pods'`` or ``'pvc'``.
    :param name: Name of the pod or PVC.
    :param labels: Label name to value.
    :param context: Kubernetes context.
    :raises LoaderThreadFailure: If the labels could not be written.
    """
    command = f'label {kind} {name} --overwrite '
    for key, value in labels.items():
        command = command + f" {key}={value}"
    for attempt in range(1, LABEL_WRITE_ATTEMPTS + 1):
        result = run_kubectl(command, context)
        if result.ok:
            return
        logging.getLogger('load_data_asynch').warning(
            f"label {kind} {name}: attempt {attempt}/{LABEL_WRITE_ATTEMPTS} failed: {_kubectl_error(result)}")
        if attempt < LABEL_WRITE_ATTEMPTS:
            time.sleep(LABEL_WRITE_RETRY_SECONDS)
    raise LoaderThreadFailure(f"labels of {kind} {name} could not be written ({_kubectl_error(result)})")


def read_pod_labels(pod: str, context: str) -> dict:
    """Read the labels of a SUT pod in a loader thread.

    :param pod: Name of the pod.
    :param context: Kubernetes context.
    :return: Label name to value.
    :raises LoaderThreadFailure: If the labels could not be read.
    """
    result = run_kubectl(f'get pod {pod} -o jsonpath="{{.metadata.labels}}"', context)
    if not result.ok:
        raise LoaderThreadFailure(f"labels of pod {pod} could not be read ({_kubectl_error(result)})")
    try:
        return json.loads(result.stdout)
    except ValueError:
        raise LoaderThreadFailure(f"labels of pod {pod} could not be read (no JSON: {result.stdout[:80]!r})")


@dataclass(frozen=True)
class LoadTask:
    """What one loader thread (:func:`load_data_asynch`) runs, where, and how it labels the SUT.

    Built once per call of :meth:`LoadingCoordinator.load_data`; the threads of
    the tenants differ only in ``scripts``, ``databases``, ``num_tenants`` and
    ``id_tenant`` (:func:`dataclasses.replace`).

    :param app: App label, part of the names of the log files.
    :param configuration: DBMS configuration name.
    :param pod_sut: Name of the SUT pod to execute the scripts in.
    :param scriptfolder: Path inside the pod where the scripts reside.
    :param scripts: Script filenames to execute, in order.
    :param load_command: Shell command template of the DBMS (``loadData`` in
        cluster.config) with ``{scriptname}``, ``{service_name}``,
        ``{namespace}`` and ``{database}`` placeholders.
    :param path: Local result folder for the log files.
    :param volume: PVC to label (empty: no PVC labels).
    :param context: Kubernetes context for kubectl.
    :param service_name: Service name filled into ``load_command``.
    :param namespace: Kubernetes namespace filled into ``load_command``.
    :param databases: Databases the scripts run in, each in turn.
    :param script_type: Label key written to pod/PVC (``'schema'``, ``'index'``, ``'tenants'``).
    :param time_offset: Seconds of earlier phases, added to ``time_loading``.
    :param time_workers: Seconds the scripts of this phase ran on the worker pods
        before, part of ``time_<script_type>``.
    :param time_start_int: Unix timestamp of the start of the whole load (0 = now).
        Only written as ``time_loading_start``; ``time_<script_type>`` and the
        part of ``time_loading`` added here are timed from this phase's own start.
    :param num_tenants: Total number of tenants; 0 means single-tenant mode.
    :param id_tenant: Index of this tenant (0-based).
    """
    app: str
    configuration: str
    pod_sut: str
    scriptfolder: str
    scripts: tuple
    load_command: str
    path: str
    volume: str
    context: str
    service_name: str
    namespace: str = ''
    databases: tuple = ()
    script_type: str = 'schema'
    time_offset: float = 0
    time_workers: int = 0
    time_start_int: int = 0
    num_tenants: int = 0
    id_tenant: int = 0


def load_data_asynch(
    task: LoadTask,
    on_failure: Optional[Callable[[str, bool], None]] = None,
    stop: Optional[threading.Event] = None,
):
    """Run :func:`_run_loading_scripts` and report what goes wrong instead of dying silently.

    It runs in a thread of its own. Before, an exception there (a label that
    could not be written or read) ended the thread without a trace, and the
    experiment loop waited for a label that never came.

    :param task: What to run.
    :param on_failure: Called as ``on_failure(reason, fatal)`` from this thread.
        ``fatal`` is ``True`` when the SUT pod's labels are lost, so the load
        cannot finish. Without it, the exception is raised.
    :param stop: Set when the load was given up: the thread runs no further
        script and stops waiting for other tenants.
    """
    def report_volume_failure(reason: str) -> None:
        if on_failure is None:
            raise LoaderThreadFailure(reason)
        on_failure(reason, False)

    try:
        _run_loading_scripts(task, report_volume_failure=report_volume_failure, stop=stop)
    except Exception as exc:
        if on_failure is None:
            raise
        reason = f"{task.script_type} scripts: {exc}"
        if not isinstance(exc, LoaderThreadFailure):
            reason = f"{task.script_type} scripts: loader thread ended with {type(exc).__name__}: {exc}"
        logging.getLogger('load_data_asynch').error(f"{task.configuration}: {reason}")
        on_failure(reason, True)


def _execute_in_sut(command: str, pod: str, context: str, logger: logging.Logger) -> tuple:
    """Run a command in the ``dbms`` container of the SUT pod through ``kubectl exec``.

    Scripts run once: a broken connection is not retried, and there is no
    timeout, since a load script may run for hours. Its outcome is judged by
    :func:`script_failed` from the end marker and kubectl's exit code.

    :param command: Shell command.
    :param pod: SUT pod.
    :param context: Kubernetes context.
    :param logger: Logger of the loading thread.
    :return: ``("", stdout, stderr)``; stderr ends with the lines of a missing end marker and of kubectl's exit code.
    :rtype: tuple
    """
    fullcommand = (
        'kubectl --context {context} exec {pod} --container=dbms -- bash -c "{command}"'
        .format(context=context, pod=pod,
                command=wrap_script(command).replace('"', '\\"').replace('\n', '\\n')))
    logger.debug(f'execute_command_in_pod_sut({fullcommand})')
    proc = start_process(
        subprocess.Popen,
        fullcommand, stdin=subprocess.PIPE,
        stdout=subprocess.PIPE, stderr=subprocess.PIPE, shell=True)
    stdout, stderr = proc.communicate()
    # a DBMS may print other encodings; one such character must not fail the load
    stdout_text = stdout.decode('utf-8', errors='replace')
    stderr_text = stderr.decode('utf-8', errors='replace')
    logger.debug(stdout_text)
    logger.debug(stderr_text)
    # the end marker (wrap_script) is missing when the pod or the stream went away,
    # which kubectl may end with exit code 0; kubectl's own exit code for the rest
    return "", stdout_text, (stderr_text + script_end_line(command, stdout_text)
                             + exit_code_line(proc.returncode))


def _run_loading_script(task: LoadTask, script: str, db: str, shellcommand: str,
                        logger: logging.Logger) -> tuple:
    """Run one SQL or shell script of a loading phase in the SUT pod and write its output to the result folder.

    :param task: The loading phase.
    :param script: File name of the script; other than ``.sql`` and ``.sh`` it is not run.
    :param db: Database the script runs against.
    :param shellcommand: Command template that runs a shell script.
    :param logger: Logger of the loading thread.
    :return: ``(stdout, stderr)``, both empty for a script that is not run.
    :rtype: tuple
    """
    filename, file_extension = os.path.splitext(script)
    extension = file_extension.lower()
    if extension == '.sql':
        template = task.load_command
    elif extension == '.sh':
        template = shellcommand
    else:
        return '', ''
    _, stdout, stderr = _execute_in_sut(
        template.format(scriptname=task.scriptfolder + script,
                        service_name=task.service_name,
                        namespace=task.namespace, database=db),
        task.pod_sut, task.context, logger)
    for stream, text in (('stdout', stdout), ('stderr', stderr)):
        filename_log = (
            task.path + f'/{task.app}-loading-{task.configuration}-{filename}-{db}{extension}.{stream}.log'
            .lower())
        if len(text) > 0:
            with open(filename_log, 'w', encoding='utf-8') as file:
                file.write(text)
    return stdout, stderr


def _wait_for_previous_tenants(task: LoadTask, stopped: Callable[[], bool], logger: logging.Logger,
                               time_loading_start: int, time_phase_start: int) -> Optional[tuple]:
    """Wait until every earlier tenant has finished this phase (label ``num_tenants_ready`` of the SUT pod).

    :param task: The loading phase of this tenant.
    :param stopped: Whether the load was given up.
    :param logger: Logger of the loading thread.
    :param time_loading_start: Start of loading, kept unless the pod has a label for it.
    :param time_phase_start: Start of this phase, kept unless the pod has a label for it.
    :return: ``(time_loading_start, time_phase_start)`` as the first tenant labelled them,
        None if the load was given up.
    :rtype: tuple or None
    """
    num_tenants_ready = 0
    while True:
        if stopped():
            logger.info(f"{task.configuration}: load given up, tenant {task.id_tenant} stops waiting")
            return None
        labels_pod = read_pod_labels(task.pod_sut, task.context)
        logger.debug(f"#### Found labels {task.id_tenant}: {labels_pod}")
        if 'time_loading_start' in labels_pod:
            time_loading_start = int(labels_pod['time_loading_start'])
        if 'loading_phase_start' in labels_pod:
            time_phase_start = int(labels_pod['loading_phase_start'])
        if 'num_tenants_ready' in labels_pod:
            num_tenants_ready = int(labels_pod['num_tenants_ready'])
        logger.debug(
            f"num_tenants_ready, id_tenant: {num_tenants_ready}, {task.id_tenant}")
        if num_tenants_ready == task.id_tenant:
            return time_loading_start, time_phase_start
        time.sleep(1)


def _run_loading_scripts(
    task: LoadTask,
    report_volume_failure: Optional[Callable[[str], None]] = None,
    stop: Optional[threading.Event] = None,
):
    """Execute loading scripts inside the SUT pod in a background thread.

    Runs SQL and shell scripts in sequence inside the pod, labels the SUT pod
    and its PVC with timing and completion metadata, and handles multi-tenant
    ordering via a count-down label on the pod.

    :param task: What to run (:class:`LoadTask`).
    :param report_volume_failure: Called with the reason when the PVC's labels
        could not be written. The pod's labels drive the load, so it goes on.
    :param stop: Set when the load was given up (see :func:`load_data_asynch`).
    :raises LoaderThreadFailure: If the pod's labels could not be written or read.
    """
    app, configuration, pod_sut = task.app, task.configuration, task.pod_sut
    volume, context, script_type = task.volume, task.context, task.script_type
    time_offset, time_start_int = task.time_offset, task.time_start_int
    num_tenants, id_tenant = task.num_tenants, task.id_tenant
    logger = logging.getLogger('load_data_asynch')

    def stopped() -> bool:
        return stop is not None and stop.is_set()

    def write_labels(labels: dict) -> None:
        write_loading_labels('pods', pod_sut, labels, context)
        if len(volume) > 0:
            try:
                write_loading_labels('pvc', volume, labels, context)
            except LoaderThreadFailure as exc:
                if report_volume_failure is None:
                    raise
                report_volume_failure(f"{script_type} scripts: {exc}")

    time_scriptgroup_start = default_timer()
    # This phase is timed from its own start; time_loading_start is when the
    # whole load started (earlier phases pass it in), kept as a label only.
    # time_offset already holds the earlier phases' durations.
    time_now = str(datetime.now())
    time_phase_start = int(datetime.timestamp(
        datetime.strptime(time_now, '%Y-%m-%d %H:%M:%S.%f')))
    if time_start_int == 0:
        time_loading_start = time_phase_start
    else:
        time_loading_start = int(time_start_int)
    logger.debug("#### time_scriptgroup_start: " + str(time_scriptgroup_start))
    logger.debug("#### time_loading_start: " + str(time_loading_start))
    logger.debug("#### time_phase_start: " + str(time_phase_start))
    logger.debug("#### time_loading before scripts: " + str(time_offset))
    # mark pod as loading started
    labels: dict[str, Any] = dict()
    labels[script_type] = 'False'
    labels["num_tenants"] = num_tenants
    if (num_tenants > 0 and id_tenant == 0) or num_tenants == 0:
        logger.debug(f"#### First tenant {id_tenant} logs starting time")
        labels['time_loading_start'] = time_loading_start
        # no time_ prefix: pod labels time_* are read back as script times
        labels['loading_phase_start'] = time_phase_start
        labels['num_tenants_ready'] = 0
        labels[f'errors_{script_type}'] = 0
    write_labels(labels)
    # execute scripts
    times_script = dict()
    num_failed = 0                                                          # scripts with errors (script_failed), labelled errors_<script_type>
    # sh -e: the first failing command ends the script with its exit code, which kubectl
    # reports (script_failed); without it only the last command's exit code counts
    shellcommand = 'if [ -f {scriptname} ]; then sh -e {scriptname}; else exit 0; fi'
    for db in task.databases:
        for c in task.scripts:
            if stopped():
                logger.info(f"{configuration}: load given up, {script_type} script {c} not run")
                return
            time_scrip_start = default_timer()
            filename, file_extension = os.path.splitext(c)
            stdout, stderr = _run_loading_script(task, c, db, shellcommand, logger)
            if script_failed(stdout, stderr):
                num_failed += 1
                logger.warning(f"{configuration}: loading script {c} failed (see {app}-loading-{configuration}-{filename}-*.stderr.log)")
            time_scrip_end = default_timer()
            sep = filename.find("-")
            if sep > 0:
                subscript_type = filename[:sep].lower()
                times_script[subscript_type] = time_scrip_end - time_scrip_start
                logger.debug(
                    "#### script=" + str(subscript_type)
                    + " time=" + str(times_script[subscript_type]))
    # wait for all previous tenants to finish before writing final label
    if num_tenants > 0:
        times = _wait_for_previous_tenants(task, stopped, logger, time_loading_start, time_phase_start)
        if times is None:
            return
        time_loading_start, time_phase_start = times
    # compute and write final timing labels
    time_scriptgroup_end = default_timer()
    time_now = str(datetime.now())
    time_loading_end = int(datetime.timestamp(
        datetime.strptime(time_now, '%Y-%m-%d %H:%M:%S.%f')))
    time_phase = time_loading_end - time_phase_start + task.time_workers
    time_loading = time_phase + time_offset
    logger.debug("#### time_scriptgroup_end: " + str(time_scriptgroup_end))
    logger.debug("#### time_loading_end: " + str(time_loading_end))
    logger.debug("#### time_loading after scripts: " + str(time_loading))
    labels = dict()
    labels['num_tenants_ready'] = id_tenant + 1
    labels[f'time_{script_type}'] = time_phase
    labels['time_loading_end'] = time_loading_end
    if num_failed > 0:
        # only written when > 0, so a tenant without errors keeps another tenant's count
        labels[f'errors_{script_type}'] = num_failed
    if (num_tenants > 0 and id_tenant == num_tenants - 1) or num_tenants == 0:
        logger.debug(f"#### Last tenant {id_tenant} marks loading as finished")
        labels[script_type] = 'True'
        labels['time_loading'] = time_loading
    for subscript_type, time_subscript_type in times_script.items():
        labels[f'time_{subscript_type}'] = ceil(time_subscript_type)
    write_labels(labels)


class LoadingCoordinator:
    """Coordinates data loading into the SUT via in-cluster jobs and direct scripts.

    :param config: The parent configuration this coordinator belongs to.
    :type config: SutConfiguration
    """

    def __init__(self, config: SutConfiguration) -> None:
        """Initialise with a back-reference to the parent configuration.

        :param config: Parent :class:`SutConfiguration` instance.
        :type config: SutConfiguration
        """
        self._config = config
        self.last_reset_failed: list = []                                             # scripts that failed in the last reset (exec_reset_script)
        self.workers_failed: list = []                                                # scripts that failed in the last run on the workers
        self.thread_failures: list[tuple[str, bool]] = []                       # (reason, fatal) reported by loader threads, taken by take_thread_failures()
        self.stop_threads = threading.Event()                                   # set when the load is given up; a new one per load (start_exec)

    def __getstate__(self) -> dict:
        """State for copying a configuration (e.g. the resource sweep): no event, no thread failures.

        A copy is a configuration of its own, with no load and no loader threads yet.
        """
        state = self.__dict__.copy()
        del state['stop_threads']
        state['thread_failures'] = []
        return state

    def __setstate__(self, state: dict) -> None:
        """Restore a copy, with an event of its own."""
        self.__dict__.update(state)
        self.stop_threads = threading.Event()

    def report_thread_failure(self, reason: str, fatal: bool = True) -> None:
        """Record what went wrong in a loader thread (:func:`load_data_asynch`).

        Called from the thread; the experiment loop takes it over in
        :meth:`take_thread_failures`. A fatal failure also tells the other loader
        threads of this load to stop.

        :param reason: What went wrong.
        :param fatal: ``True`` if the load cannot finish (labels of the SUT pod lost).
        """
        self.thread_failures.append((reason, fatal))
        if fatal:
            self.stop_threads.set()

    def take_thread_failures(self) -> None:
        """Turn failures reported by loader threads into loading failures.

        A fatal one ends the load with :meth:`fail_loading_fatally`, so the
        experiment aborts with that reason instead of waiting for a label that
        will not come. Any other one is a loading failure: the summary shows it,
        and the volume is not marked as loaded.
        """
        cfg = self._config
        while self.thread_failures:
            reason, fatal = self.thread_failures.pop(0)
            reason = f"loader thread: {reason}"
            console.warning(f"{cfg.configuration:30s}: {reason}")
            if fatal and not getattr(cfg, 'loading_failed_fatal', ''):
                self.fail_loading_fatally(reason)
            else:
                cfg.loading_failed.append(reason)

    def start_pod(
        self,
        app: str = '',
        component: str = 'loading',
        experiment: str = '',
        configuration: str = '',
        parallelism: int = 1,
        num_pods: int = 1,
    ) -> None:
        """Start one Kubernetes loading job per entry in ``experiment_dict['loader']``.

        Each entry runs as an independent, concurrently-submitted Job sized by
        its own ``parallelism``/``num_pods`` (populated via
        :meth:`SutConfiguration.set_loading` for the primary entry and
        :meth:`SutConfiguration.add_loading_parameters` for additional ones).
        When ``experiment_dict['loader']`` has no entries at all, a single job
        is submitted from ``parallelism``/``num_pods`` directly, matching the
        legacy (non ``experiment_dict``) behaviour.

        A round counter — sized to the sum of ``num_pods`` across all entries,
        the same unit each entry's own job counter already uses — is always
        initialised once before any job is submitted, so every entry's pods
        start their actual workload at the same wall-clock moment (mirrors the
        benchmarker round counter). It is set unconditionally, even for a
        single entry, so loader/generator pods can wait on it without needing
        to know how many loader entries exist; with one entry it simply equals
        that entry's own job counter. When more than one entry is configured,
        each entry's own job-counter/queue keys are additionally suffixed by
        its 1-based position (``data_job``) so concurrent jobs with different
        pod counts never share countdown state, and that same position is
        forwarded as ``benchmark_run`` to
        :meth:`.manifest.ManifestBuilder.create_manifest_loading` so each
        job/pod gets a distinct name.

        :param app: App label.
        :param component: Component label (default ``'loading'``).
        :param experiment: Experiment code.
        :param configuration: DBMS configuration name.
        :param parallelism: Number of parallel pods; used only as a fallback
            when ``experiment_dict['loader']`` has no entries.
        :param num_pods: Total pods that must complete; used only as a
            fallback when ``experiment_dict['loader']`` has no entries.
        :raises RuntimeError: If the chunk-assignment queue does not end up
            at exactly ``entry_parallelism`` items after being (re)populated,
            which would otherwise let pods race on a corrupted assignment.
        """
        cfg = self._config
        if len(app) == 0:
            app = cfg.appname
        if len(configuration) == 0:
            configuration = cfg.configuration
        if len(experiment) == 0:
            experiment = cfg.code
        # Loading is redone from scratch for every experiment_run (a fresh SUT
        # pod is deployed per run), so the chunk-assignment queue must be
        # scoped by experiment_run too -- otherwise a leftover/likely-empty
        # queue from a previous run's population can desynchronise which
        # chunk index a pod gets (see delete + length-check below).
        experiment_run = str(cfg.num_experiment_to_apply_done + 1)
        cfg.logger.debug(f"LoadingCoordinator.start_pod({configuration})")
        if not self.wait_for_schema(app=app, experiment=experiment, configuration=configuration):
            return
        if getattr(cfg, 'loading_failed_fatal', ''):
            # start_exec() ended the load (see fail_loading_fatally): no loading jobs
            return
        loader_entries = cfg.experiment_dict['loader'] or [
            {'parallelism': parallelism, 'num_pods': num_pods}]
        # Always initialised (even for a single entry) so loader/generator pods can
        # unconditionally wait on this key without needing to know num_data_jobs
        # themselves; with one entry it just equals that entry's own job counter.
        round_key = f'{app}-loader-podcount-round-{cfg.configuration}-{cfg.code}'
        total_pods = sum(
            entry.get('num_pods', entry.get('parallelism', 1))
            for entry in loader_entries)
        cfg.experiment.cluster.queue.set_pod_counter(queue=round_key, value=total_pods)
        for data_job, loader_entry in enumerate(loader_entries, start=1):
            entry_parallelism = loader_entry.get('parallelism', 1)
            entry_num_pods = loader_entry.get('num_pods', entry_parallelism)
            # Always suffixed by data_job, even when there is only one entry —
            # matching how the benchmarker side always includes benchmark_run
            # in its job names/keys (e.g. "PostgreSQL-1-1-1") regardless of
            # whether a second entry makes it a "real" multi-entry round.
            # Keeping this unconditional means every loader/generator shell
            # script can unconditionally use $BEXHOMA_DATA_JOB, with no
            # "only if there's more than one entry" branch to forget to add.
            benchmark_run = str(data_job)
            suffix = f'-{data_job}'
            queue_name = f'{app}-{component}-{cfg.configuration}-{cfg.code}-{experiment_run}{suffix}'
            # Clear any leftover entries before repopulating, then verify the
            # queue ends up at exactly entry_parallelism items (retrying on a
            # transient kubectl-exec failure). A short queue would make one
            # pod's lpop come back empty further down the line (its
            # generator.sh then fails loudly instead of silently colliding
            # with another pod's chunk index).
            cfg.experiment.cluster.queue.fill_messagequeue(queue=queue_name, length=entry_parallelism)
            if 'parameters' in loader_entry:
                cfg._push_pod_configs(
                    queue_key=queue_name,
                    num_pods=entry_parallelism,
                    parameters=loader_entry.get('parameters', {}),
                    pod_parameters=loader_entry.get('pod_parameters', []),
                )
            generator_key = '{}-{}-job-{}-{}{}'.format(
                app, 'generator-podcount', cfg.configuration, cfg.code, suffix)
            cfg.experiment.cluster.queue.set_pod_counter(queue=generator_key, value=entry_num_pods)
            loader_key = '{}-{}-job-{}-{}{}'.format(
                app, 'loader-podcount', cfg.configuration, cfg.code, suffix)
            cfg.experiment.cluster.queue.set_pod_counter(queue=loader_key, value=entry_num_pods)
            entry_env = dict(loader_entry.get('parameters', {}))
            entry_env['BEXHOMA_DATA_JOB'] = str(data_job)
            job = cfg.manifest.create_manifest_loading(
                JobSpec(app=app, component='loading', experiment=experiment, configuration=configuration,
                        parallelism=entry_parallelism, num_pods=entry_num_pods, benchmark_run=benchmark_run,
                        template_override=loader_entry.get('template', '')),
                env=entry_env)
            cfg.logger.debug("Deploy " + job)
            cfg.experiment.cluster.create_object_from_file(job)

    def wait_for_schema(self, app: str, experiment: str, configuration: str, interval: int = 2) -> bool:
        """Wait until the Schema scripts have labeled the SUT pod ``schema=True``.

        :meth:`start_exec` runs the Schema scripts in a background thread, and
        :meth:`start_pod` is called right after it. The loaders may need what the
        scripts create (e.g. the MySQL user ``root@'%'`` with its password), so
        the jobs are created only when the label is set.

        The wait is limited by ``--loading-timeout`` (no limit without it). On
        timeout, ``loading_started_at`` is set to the start of the wait, so the
        experiment loop's loading timeout aborts the configuration in its next
        pass (with diagnostics); the wait blocks that loop meanwhile.

        :param app: App label of the SUT pod.
        :param experiment: Experiment code.
        :param configuration: DBMS configuration name.
        :param interval: Seconds between two checks of the label.
        If a Schema script failed (label ``errors_schema``), the load ends with
        :meth:`fail_loading_fatally`, so the experiment aborts with that reason
        instead of starting loaders that fail the same way.

        A loader thread that could not write its labels (see
        :meth:`take_thread_failures`) ends the wait the same way.

        :return: False if the loading timeout ran out before the label was set,
            a Schema script failed, or a loader thread failed.
        :rtype: bool
        """
        cfg = self._config
        timeout_minutes = getattr(cfg.experiment, 'max_loading_minutes', None)
        wait_started_at = datetime.now(timezone.utc).replace(tzinfo=None)
        t_start = default_timer()
        waiting = False
        while True:
            self.take_thread_failures()
            if getattr(cfg, 'loading_failed_fatal', ''):
                # e.g. the Schema thread could not write schema=True: no label will come
                return False
            pod_labels = cfg.experiment.cluster.api.get_pods_labels(
                app=app, component='sut', experiment=experiment, configuration=configuration)
            done = [labels for labels in pod_labels.values() if labels.get('schema') == 'True']
            if done:
                failed = loading_script_errors(done[0]).get('schema', 0)
                if failed:
                    # the loaders need what the scripts create (and usually the same
                    # connection): starting them only turns this into a loader failure
                    reason = f"{failed} Schema script(s) failed (see *-loading-*.stderr.log)"
                    console.info(f"{configuration:30s}: {reason}, loading jobs not started")
                    self.fail_loading_fatally(reason)
                    return False
                break
            if cfg.loading_finished:
                # start_exec() could not upload the scripts: no label will come
                break
            if timeout_minutes is not None and default_timer() - t_start >= timeout_minutes * 60:
                console.warning(f"{configuration:30s}: WARNING - no schema=True after the {timeout_minutes} minute loading timeout, "
                                "loading jobs not started")
                cfg.loading_started_at = wait_started_at
                return False
            if not waiting:
                console.info(f"{configuration:30s}: waits for the Schema scripts (schema=True) before starting the loading jobs")
                waiting = True
            time.sleep(interval)
        if waiting:
            console.info(f"{configuration:30s}: Schema scripts done after {int(default_timer() - t_start)}s")
        return True

    def start_exec(self, delay: int = 0) -> bool:
        """Start data ingestion by running init scripts directly inside the SUT pod.

        :param delay: Seconds to wait after invoking scripts.
        :return: True if loading was initiated, False if SUT is not running.
        :rtype: bool
        """
        cfg = self._config
        app = cfg.appname
        component = 'sut'
        configuration = cfg.configuration
        cfg.logger.debug(f"LoadingCoordinator.start_exec({configuration})")
        pods = cfg.experiment.cluster.api.get_pods(app, component, cfg.experiment.code, configuration)
        if len(pods) > 0:
            pod_sut = pods[0]
            status = cfg.experiment.cluster.api.get_pod_status(pod_sut)
            if status != "Running":
                return False
            cfg.logger.debug(f"check if {pod_sut} is running")
            self.check()
            if not cfg.loading_started:
                # restarts during the load make it a failed load (see check())
                # None when unknown: check_sut_restarts_during_loading() then checks nothing
                counts = cfg.experiment.cluster.api.get_pod_restart_counts(pod_sut)
                cfg.sut_restarts_at_loading_start = sum(counts.values()) if counts is not None else None
                # a pod replaced during the load has a new UID, but no restarts.
                # Its labels are gone, so it looks "not loaded yet" and would be
                # loaded again while the old loader jobs may still write through the
                # service: abort instead. The first UID of the repetition is kept
                # (reset_sut() clears it between repetitions).
                uid = cfg.experiment.cluster.api.get_pod_uid(pod_sut)
                first_uid = getattr(cfg, 'sut_pod_uid_at_loading_start', '')
                if first_uid and uid and uid != first_uid:
                    # client is 1 until the first benchmark round of the repetition is submitted
                    rounds = int(getattr(cfg, 'client', 1) or 1) - 1
                    phase = (f"during benchmarking ({rounds} round{'s' if rounds > 1 else ''} submitted)"
                             if rounds > 0 else "during loading")
                    reason = (f"SUT pod {pod_sut} replaced {phase} "
                              f"(UID {first_uid} -> {uid}); it is not loaded again")
                    console.warning(f"{cfg.configuration:30s}: {reason}")
                    self.store_replaced_pod_snapshot(pod_sut, uid)
                    self.fail_loading_fatally(reason)
                    return False
                if not first_uid:
                    cfg.sut_pod_uid_at_loading_start = uid
                cfg.apply_load_durability()
                conflicts = cfg.load_durability_conflicts()
                if conflicts:
                    # nothing loaded yet: the experiment aborts with diagnostics
                    # (MainLoop._loading_abort_reason), no load time is spent
                    reason = "-xld {} cannot take effect: {}".format(cfg.load_durability, "; ".join(conflicts))
                    console.warning(f"{cfg.configuration:30s}: {reason}")
                    self.fail_loading_fatally(reason)
                    return False
                # a new load: threads of an earlier, given-up load keep their own event
                self.stop_threads = threading.Event()
                try:
                    self.load_data(scripts=cfg.initscript)
                except RuntimeError as exc:
                    reason = f"init scripts could not be uploaded: {exc}"
                    console.warning(f"{cfg.configuration:30s}: {reason}")
                    self.fail_loading_fatally(reason)
                    return False
            if delay > 0:
                cfg.wait(delay)
            return True
        return False

    def get_list_of_pvc(self) -> list:
        """Return a flat list of all PVC names claimed by this configuration.

        :return: List of PVC name strings.
        :rtype: list[str]
        """
        cfg = self._config
        list_of_pvc = []
        if 'deployment' in cfg.deployment_infos:
            for _, deployment in cfg.deployment_infos['deployment'].items():
                if 'pvc' in deployment:
                    list_of_pvc.extend(deployment['pvc'])
        if 'statefulset' in cfg.deployment_infos:
            for _, statefulset in cfg.deployment_infos['statefulset'].items():
                if 'pvc' in statefulset:
                    list_of_pvc.extend(statefulset['pvc'])
        return list_of_pvc

    def get_volume_to_label(self) -> str:
        """Return the PVC name that should receive the storage timing labels.

        :return: PVC name string.
        :rtype: str
        """
        cfg = self._config
        storageConfiguration = cfg.get_storage_configuration()
        name_pvc = cfg.generate_component_name(
            app=cfg.appname, component='storage',
            experiment=cfg.storage_label, configuration=storageConfiguration)
        volume = name_pvc
        list_of_pvc = self.get_list_of_pvc()
        console.info(f"{cfg.configuration:30s}: list of pvcs {list_of_pvc}")
        if len(list_of_pvc) > 0:
            volume = list_of_pvc[0]
            console.info(f"{cfg.configuration:30s}: will be labeling {volume}")
        return volume

    def script_database(self) -> str:
        """Database the scripts run in the SUT pod connect to, without database tenancy.

        The benchmark's own database when its loading parameters declare one
        (``BEXHOMA_DATABASE``, e.g. for a tool that loads into a database of its own on MySQL, whose JDBC
        database ``mysql`` holds no benchmark tables), else the connection's JDBC
        database, else the experiment's volume. With database tenancy the scripts
        run in ``tenant_<n>`` instead, so a script must not select a database itself.

        :return: Database name filled into the DBMS's ``loadData`` command.
        :rtype: str
        """
        cfg = self._config
        parameters = getattr(cfg, 'loading_parameters', None)
        if isinstance(parameters, dict) and parameters.get('BEXHOMA_DATABASE'):
            return str(parameters['BEXHOMA_DATABASE'])
        c = cfg.dockertemplate['template']
        if 'JDBC' in c and 'database' in c['JDBC']:
            return c['JDBC']['database']
        return cfg.experiment.volume

    def ddl_fill_values(self) -> dict:
        """Text per placeholder of this configuration's DDL parameters.

        Empty when the script folder declares no DDL parameters
        (:mod:`bexhoma.ddl_parameters`): its scripts are uploaded unchanged.

        :return: Text per key.
        :rtype: dict[str, str]
        """
        cfg = self._config
        declarations = ddl_parameters.load_declarations(
            cfg.experiment.experiments_configfolder, cfg.path_experiment_docker)
        if not declarations:
            return {}
        return ddl_parameters.fill_values(
            declarations, ddl_parameters.resolve(declarations, cfg.ddl_parameters))

    def upload_script(self, script: str, values: dict, filename_in_container: str,
                      filename_in_resultfolder: str) -> bool:
        """Fill a script of the configuration's folder, keep it in the result folder and upload it.

        :param script: Script filename in the configuration's folder.
        :param values: Text per placeholder; empty uploads the script unchanged.
        :param filename_in_container: Target path in the SUT's ``dbms`` container.
        :param filename_in_resultfolder: Copy in the result folder.
        :return: False when the script is not in the folder (nothing uploaded).
        :rtype: bool
        """
        cfg = self._config
        filename_source = (cfg.experiment.experiments_configfolder
                           + '/' + cfg.path_experiment_docker + '/' + script)
        if not os.path.isfile(filename_source):
            return False
        if values:
            with open(filename_source, "r") as initscript_template:
                data = ddl_parameters.fill(initscript_template.read(), values)
            with open(filename_in_resultfolder, "w") as initscript_filled:
                initscript_filled.write(data)
        else:
            shutil.copy(filename_source, filename_in_resultfolder)
        cfg.experiment.cluster.exec.upload_file(
            filename_remote=filename_in_container,
            filename_local=filename_in_resultfolder,
            pod=cfg.pod_sut, container="dbms")
        cfg.execute_command_in_pod_sut(
            f"sed -i 's/\\r$//' {filename_in_container}")
        return True

    def prepare_init_dbms(self, scripts: list) -> None:
        """Copy DDL scripts into the SUT pod for loading, filled with the DDL parameters.

        :param scripts: List of script filenames from the experiment's initscript list.
        """
        cfg = self._config
        cfg.logger.debug('LoadingCoordinator.prepare_init_dbms()')
        cfg.pod_sut = first_sut_pod(cfg)
        scriptfolder = '/tmp/'
        database = self.script_database()
        values = self.ddl_fill_values()
        if cfg.num_tenants > 0 and cfg.tenant_per == 'schema':
            for tenant in range(cfg.num_tenants):
                console.info(f"{cfg.configuration:30s}: scripts for tenant #{tenant}")
                for script in scripts:
                    filename_base, file_extension = os.path.splitext(script)
                    self.upload_script(
                        script, {**values, 'BEXHOMA_SCHEMA': f"tenant_{tenant}"},
                        filename_in_container=scriptfolder + f'/{tenant}-{script}',
                        filename_in_resultfolder=(
                            cfg.experiment.path
                            + f'/{cfg.appname}-loading-{cfg.configuration}-{tenant}-{filename_base}'
                              f'-{database}{file_extension.lower()}.log'.lower()))
            return
        if cfg.num_tenants > 0 and cfg.tenant_per == 'database':
            script = 'initdatabases.sql'
            filename_base, file_extension = os.path.splitext(script)
            filename_in_resultfolder = (
                cfg.experiment.path
                + f'/{cfg.appname}-loading-{cfg.configuration}-{filename_base}-{database}{file_extension.lower()}.log'.lower())
            filename_in_container = scriptfolder + script
            script_create_database = ''
            for tenant in range(cfg.num_tenants):
                if cfg.volume_per_tenant:
                    script_create_database += (
                        f"CREATE TABLESPACE tenant_{tenant} LOCATION '/tenant_{tenant}';\n")
                    script_create_database += (
                        f"CREATE DATABASE tenant_{tenant} TABLESPACE tenant_{tenant};\n")
                else:
                    script_create_database += f'CREATE DATABASE tenant_{tenant};\n'
            with open(filename_in_resultfolder, "w") as initscript_filled:
                initscript_filled.write(script_create_database)
            cfg.experiment.cluster.exec.upload_file(
                filename_remote=filename_in_container,
                filename_local=filename_in_resultfolder,
                pod=cfg.pod_sut, container="dbms")
            cfg.execute_command_in_pod_sut(
                f"sed -i 's/\\r$//' {filename_in_container}")
        for script in scripts:
            filename_base, file_extension = os.path.splitext(script)
            self.upload_script(
                script, values,
                filename_in_container=scriptfolder + script,
                filename_in_resultfolder=(
                    cfg.experiment.path
                    + f'/{cfg.appname}-loading-{cfg.configuration}-{filename_base}-{database}{file_extension.lower()}.log'.lower()))

    def check(self) -> None:
        """Check loading status, update timing attributes, and clean up finished jobs.

        Failed or succeeded pod diagnostics are stored as soon as they become
        available. If a loading job has succeeded, this also reads timing labels
        from the SUT pod, deletes the job and its pods, and triggers index loading
        if configured. Pod labels update ``loading_started`` / ``loading_finished``.
        """
        cfg = self._config
        if cfg.loading_deactivated:
            cfg.loading_started = True
            cfg.loading_finished = True
            cfg.loading_active = False
            cfg.monitor_loading = False
            return
        self.take_thread_failures()
        loading_pods_active = self._check_loading_jobs() if cfg.loading_active else False
        self._check_phase_labels(loading_pods_active)

    def _check_loading_jobs(self) -> bool:
        """One pass over the loading jobs of the configuration (:meth:`check`).

        Stores the logs and descriptions of finished pods; a succeeded job is
        finished (:meth:`_finish_loading_job`).

        :return: Whether loading pods are still active: ``False`` once the last
            loading job of the configuration has succeeded.
        :rtype: bool
        """
        cfg = self._config
        cluster = cfg.experiment.cluster
        app = cluster.appname
        component = 'loading'
        experiment = cfg.code
        configuration = cfg.configuration
        loading_pods_active = True
        # the status of all loading jobs together; each job is asked below again
        cluster.jobs.get_job_status(
            app=app, component=component,
            experiment=experiment, configuration=configuration)
        jobs = cluster.jobs.get_jobs(app, component, cfg.code, configuration)
        for job in jobs:
            cluster.logger.debug(f"Found running job {job}")
            success = cluster.jobs.get_job_status(job)
            cluster.logger.debug(f'job {job} has success status {success}')
            # only this job's pods: a finished job deletes them below, while
            # parallel loading jobs of the same configuration may still run
            pods = cluster.jobs.get_job_pods(
                app=app, component=component,
                experiment=experiment, configuration=configuration, jobname=job) or []
            self._store_finished_job_pods(job, pods)
            if success and self._finish_loading_job(job, pods):
                loading_pods_active = False
        return loading_pods_active

    def _store_finished_job_pods(self, job: str, pods: list) -> None:
        """Store the logs and descriptions of the finished pods of a loading job, once.

        :param job: Name of the loading job.
        :param pods: Its pods.
        """
        cluster = self._config.experiment.cluster
        for pod in pods:
            # finished pods whose files are all stored are not inspected again
            if pod in stored_pods(cluster):
                continue
            status = cluster.api.get_pod_status(pod)
            cluster.logger.debug(f"Pod {pod} has status {status}")
            if status not in ("Succeeded", "Failed"):
                continue
            containers = cluster.api.get_pod_containers(pod)
            all_stored = len(containers) > 0
            for container in containers:
                if len(container) > 0:
                    if not cluster.archive.pod_log_exists(pod_name=pod, container=container):
                        cluster.logger.debug(f"Store logs of job {job} pod {pod} container {container}")
                        cluster.archive.store_pod_log(pod_name=pod, container=container)
                    all_stored = all_stored and cluster.archive.pod_log_exists(
                        pod_name=pod, container=container) is True
            if not cluster.archive.pod_description_exists(pod_name=pod):
                cluster.logger.debug(f"Store description of job {job} pod {pod}")
                cluster.archive.store_pod_description(pod_name=pod)
            if all_stored and cluster.archive.pod_description_exists(pod_name=pod) is True:
                stored_pods(cluster).add(pod)

    def _finish_loading_job(self, job: str, pods: list) -> bool:
        """Finish a succeeded loading job: bookkeeping, cleanup, times, index phase.

        With more than one loader entry, several loading jobs run concurrently;
        only the one that pushes ``num_data_jobs_ready`` to ``num_data_jobs``
        finalizes (writes ``data=True``, starts the index phase). Safe without a
        distributed lock because a single orchestrator process is the only
        writer of this label.

        :param job: Name of the succeeded loading job.
        :param pods: Its pods.
        :return: Whether it was the last loading job of the configuration.
        :rtype: bool
        """
        cfg = self._config
        cluster = cfg.experiment.cluster
        if cfg.loading_failed_fatal:
            # the experiment aborts; the job stays for the diagnostics
            return False
        cluster.logger.debug(f'job {job} will be suspended and parallel loading will be considered finished')
        pod_labels = cluster.api.get_pods_labels(
            app=cluster.appname, component='sut',
            experiment=cfg.code, configuration=cfg.configuration)
        num_data_jobs = len(cfg.experiment_dict['loader']) or 1
        is_last_data_job = num_data_jobs <= 1
        loader_name, data_job_idx = self._loader_entry_of_job(job)
        if len(pod_labels) > 0:
            pod = next(iter(pod_labels.keys()))
            self._read_loading_times(pod_labels[pod])
            if num_data_jobs > 1:
                is_last_data_job = self._note_data_job_done(
                    job, pod, pod_labels[pod], num_data_jobs, data_job_idx, loader_name)
        self._store_finished_job(job, pods)
        pods_sut = cluster.api.get_pods(
            app=cluster.appname, component='sut',
            experiment=cfg.code, configuration=cfg.configuration)
        if len(pods_sut) > 0:
            self._label_loading_times(
                job, pods_sut[0], loader_name, is_last_data_job, pod_labels.get(pods_sut[0], {}))
        if cfg.loading_failed_fatal:
            # a label was lost: the job stays, as the only trace of what was loaded
            return False
        for pod in pods:
            cluster.delete_pod(pod)
        cluster.jobs.delete_job(job)
        if is_last_data_job and len(cfg.indexscript):
            self._start_index_phase()
        return is_last_data_job

    def _loader_entry_of_job(self, job: str) -> tuple:
        """The loader entry a loading job belongs to.

        Job names are always suffixed with the 1-based loader-entry position
        (data_job, see :meth:`start_pod`); the entry's human-readable name is
        recovered from it, so log output says which of the (possibly parallel)
        loaders a status refers to.

        :param job: Name of the loading job.
        :return: ``(name, position)``; ``('', None)`` if the job names no entry.
        :rtype: tuple[str, int | None]
        """
        loader = self._config.experiment_dict['loader']
        try:
            data_job_idx = int(job.rsplit('-', 1)[-1])
        except ValueError:
            return '', None
        if 1 <= data_job_idx <= len(loader):
            return loader[data_job_idx - 1].get('name', ''), data_job_idx
        return '', None

    def _note_data_job_done(self, job: str, pod: str, labels: dict, num_data_jobs: int,
                            data_job_idx, loader_name: str) -> bool:
        """Count a finished one of several parallel loading jobs on the SUT pod.

        Per-entry ``data_job_{i}_done`` labels (written here, persisted on the
        pod, and read back from the labels fetched before) name exactly which
        entries remain, rather than just "all other entries": those may include
        ones that finished in an earlier :meth:`check`.

        :param job: Name of the finished loading job.
        :param pod: Name of the SUT pod.
        :param labels: Labels of the SUT pod, read before.
        :param num_data_jobs: Number of parallel loading jobs.
        :param data_job_idx: Position of the job's loader entry, or ``None``.
        :param loader_name: Name of the job's loader entry.
        :return: Whether it was the last of them.
        :rtype: bool
        """
        cfg = self._config
        new_ready = int(labels.get('num_data_jobs_ready', 0)) + 1
        is_last_data_job = new_ready >= num_data_jobs
        job_labels = {'num_data_jobs': num_data_jobs, 'num_data_jobs_ready': new_ready}
        if data_job_idx is not None:
            job_labels[f'data_job_{data_job_idx}_done'] = True
        self._label_sut_pod(pod, job_labels)
        still_loading = [
            entry.get('name', str(i))
            for i, entry in enumerate(cfg.experiment_dict['loader'], start=1)
            if i != data_job_idx and labels.get(f'data_job_{i}_done') != 'True'
        ] if not is_last_data_job else []
        console.info("{:30s}: loader '{}' finished ({}/{} parallel loading jobs done{})".format(
            cfg.configuration, loader_name or job, new_ready, num_data_jobs,
            "; still loading: " + ", ".join(still_loading) if still_loading else ""))
        return is_last_data_job

    def _label_sut_pod(self, pod: str, labels: dict) -> None:
        """Write labels that drive the loading phase to the SUT pod.

        The experiment loop reads the state of the load from them, and nothing
        writes a lost one again. So a rejected write is retried
        :data:`LABEL_WRITE_ATTEMPTS` times, and then the load fails.

        :param pod: Name of the SUT pod.
        :param labels: Label name to value.
        """
        for attempt in range(1, LABEL_WRITE_ATTEMPTS + 1):
            if self._config.experiment.cluster.label_pod(pod, labels):
                return
            if attempt < LABEL_WRITE_ATTEMPTS:
                time.sleep(LABEL_WRITE_RETRY_SECONDS)
        reason = f"labels of SUT pod {pod} could not be written: {', '.join(labels)}"
        console.warning(f"{self._config.configuration:30s}: {reason}")
        self.fail_loading_fatally(reason)

    def _label_volume(self, volume: str, labels: dict) -> None:
        """Write the labels of a load to its volume, which a later experiment reads.

        This experiment does not need them, so a write that stays rejected is
        a failed test, not the end of the load.

        :param volume: Name of the PVC.
        :param labels: Label name to value.
        """
        cfg = self._config
        for attempt in range(1, LABEL_WRITE_ATTEMPTS + 1):
            if cfg.experiment.cluster.label_pvc(volume, labels):
                return
            if attempt < LABEL_WRITE_ATTEMPTS:
                time.sleep(LABEL_WRITE_RETRY_SECONDS)
        reason = f"Labels of volume {volume} could not be written: {', '.join(labels)}"
        console.warning(f"{cfg.configuration:30s}: {reason}")
        cfg.experiment.results.record_runtime_failure(reason)

    def _store_finished_job(self, job: str, pods: list) -> None:
        """Store the logs and descriptions of a finished loading job and its pods.

        Before the job is deleted, which happens once the labels are written.

        :param job: Name of the loading job.
        :param pods: Its pods.
        """
        cfg = self._config
        cluster = cfg.experiment.cluster
        for pod in pods:
            status = cluster.api.get_pod_status(pod)
            cluster.logger.debug(f"Pod {pod} has status {status}")
            cluster.logger.debug(f"Store logs of job {job} pod {pod}")
            containers = cluster.api.get_pod_containers(pod)
            for container in containers:
                if len(container) > 0:
                    cluster.archive.store_pod_log(pod_name=pod, container=container)
            if not cluster.archive.pod_description_exists(pod_name=pod):
                cluster.logger.debug(f"Store description of job {job} pod {pod}")
                cluster.archive.store_pod_description(pod_name=pod)
        if not cluster.archive.job_description_exists(jobname=job):
            cluster.logger.debug(f"Store description of job {job}")
            # Captured just before deletion (not on an earlier poll) so the
            # Job's own Events include every Pod it ever spawned over its
            # full lifetime -- e.g. a failed Pod's replacement -- which
            # survives even after that failed Pod object itself has already
            # been garbage-collected and dropped out of `pods` above.
            cluster.archive.store_job_description(jobname=job)
        cfg.experiment.end_loading(job)

    @staticmethod
    def _timespan(pairs: list) -> int:
        """Seconds from the first start to the last end of ``(start, end)`` pairs."""
        return max(end for (_, end) in pairs) - min(start for (start, _) in pairs)

    def _timing_of_loading_jobs(self, job: str) -> tuple:
        """Start and end times of a finished loading job and of the parallel jobs that ended before.

        :param job: Name of the finished loading job; job names end with the
            position of their loader entry (:meth:`_loader_entry_of_job`).
        :return: Triple of ``(start, end)`` lists: datagenerator, sensor, total.
        :rtype: tuple[list, list, list]
        """
        cfg = self._config
        jobs = [job]
        prefix, _, position = job.rpartition('-')
        if len(cfg.experiment_dict['loader']) > 1 and position.isdigit():
            # a job that still runs has no stored logs yet; the last one to end sees all
            jobs = [f'{prefix}-{i}' for i in range(1, len(cfg.experiment_dict['loader']) + 1)]
        generator, sensor = [], []
        for name in jobs:
            timing_datagenerator, timing_sensor, _ = cfg.experiment.get_job_timing_loading(name)
            generator += timing_datagenerator
            sensor += timing_sensor
        return generator, sensor, generator + sensor

    def _label_loading_times(self, job: str, pod_sut: str, loader_name: str, is_last_data_job: bool,
                             labels: dict) -> None:
        """Compute the times of a finished loading job and label the SUT pod and its volume.

        ``time_loading`` is the sum of the running times (#1160): schema scripts,
        generator and loader so far; the index phase adds its own. Each part runs
        from its first start to its last end, over the pods of all loading jobs.
        Waiting between the parts does not count.

        :param job: Name of the loading job.
        :param pod_sut: Name of the SUT pod.
        :param loader_name: Name of the job's loader entry, for the log.
        :param is_last_data_job: Whether it was the last loading job; then ``data=True`` is written too.
        :param labels: Labels of the SUT pod, read before.
        """
        cfg = self._config
        cluster = cfg.experiment.cluster
        console.info("{:30s}: showing loader times{}".format(
            cfg.configuration, f" ({loader_name})" if loader_name else ""))
        timing_datagenerator, timing_sensor, timing_total = self._timing_of_loading_jobs(job)
        console.info(f"{cfg.configuration:30s}: generator times (start/end per pod and container) {timing_datagenerator}")
        console.info(f"{cfg.configuration:30s}: loader times (start/end per pod and container) {timing_sensor}")
        console.info(f"{cfg.configuration:30s}: total times (start/end per pod and container) {timing_total}")
        generator_time = 0
        loader_time = 0
        cfg.loading_timespans = {
            'datagenerator': timing_datagenerator,
            'sensor': timing_sensor,
            'total': timing_total,
        }
        if not timing_total:
            console.warning(f"{cfg.configuration:30s}: no timing data found for job {job}")
            cfg.experiment.results.record_runtime_failure(f"Start and end times of job {job}")
        if len(timing_datagenerator) > 0:
            cluster.logger.debug(
                f"Generator times (duration per pod [s]): {[end - start for (start, end) in timing_datagenerator]}")
            generator_time = self._timespan(timing_datagenerator)
            console.info(f"{cfg.configuration:30s}: generator timespan (first to last [s]) = {generator_time}")
        if len(timing_sensor) > 0:
            cluster.logger.debug(
                f"Loader times (duration per pod [s]): {[end - start for (start, end) in timing_sensor]}")
            loader_time = self._timespan(timing_sensor)
            console.info(f"{cfg.configuration:30s}: loader timespan (first to last [s]) = {loader_time}")
        if len(timing_datagenerator) > 0 and len(timing_sensor) > 0:
            console.info(f"{cfg.configuration:30s}: total timespan (first to last [s]) = {self._timespan(timing_total)}")
        time_now = str(datetime.now())
        cfg.time_loading_end = int(datetime.timestamp(datetime.strptime(time_now, '%Y-%m-%d %H:%M:%S.%f')))
        # an earlier one of several loading jobs has already added its times to time_loading
        cfg.time_schema = float(labels.get('time_schema', cfg.time_loading))
        cfg.time_loading = ceil(cfg.time_schema + generator_time + loader_time)
        cfg.time_generating = generator_time
        cfg.time_ingesting = loader_time
        cluster.logger.debug("LOADING LABELS")
        cluster.logger.debug(cfg.time_loading_start)
        cluster.logger.debug(cfg.time_loading_end)
        cluster.logger.debug(cfg.time_loading)
        time_labels = {
            'time_loading_end': cfg.time_loading_end,
            'time_loading_start': cfg.time_loading_start,
            'time_schema': ceil(cfg.time_schema),
            'time_ingested': loader_time,
            'time_loading': cfg.time_loading,
            'time_generated': generator_time,
        }
        if is_last_data_job:
            time_labels['data'] = True
        self._label_sut_pod(pod_sut, time_labels)
        if cfg.use_storage() and not cfg.use_ramdisk():
            volume = self.get_volume_to_label()
            if volume:
                self._label_volume(volume, time_labels)

    def _start_index_phase(self) -> None:
        """Start the index scripts after the last loading job.

        With container tenancy, the experiment loop starts them once all tenants
        are loaded (``tenant_ready_to_index``).
        """
        cfg = self._config
        if cfg.tenant_per == 'container' and not cfg.loading_finished:
            cfg.tenant_ready_to_index = True
            return
        try:
            self.load_data(
                scripts=cfg.indexscript,
                time_offset=cfg.time_loading,
                time_start_int=cfg.time_loading_start,
                script_type='index')
        except RuntimeError as exc:
            # no 'index' label will come: the experiment aborts
            # with diagnostics (see MainLoop._loading_abort_reason)
            reason = f"index scripts could not be uploaded: {exc}"
            console.warning(f"{cfg.configuration:30s}: {reason}")
            cfg.loading_failed.append(reason)
            cfg.loading_failed_fatal = reason

    @staticmethod
    def _phase_state(labels: dict, loading_pods_active: bool, index_expected: bool) -> tuple:
        """Whether loading has started and finished, from the phase labels of the SUT pod.

        Priority: index (always last) > data > schema. With an index phase
        expected, ``data`` alone is not the end: its background thread may not
        have written ``index`` yet (fire-and-forget ``thread.start()`` racing
        this poll).

        :param labels: Labels of the SUT pod.
        :param loading_pods_active: Whether loading pods still run.
        :param index_expected: Whether index scripts are configured.
        :return: ``(started, finished)``.
        :rtype: tuple[bool, bool]
        """
        if 'index' in labels:
            return True, labels['index'] == 'True'
        if 'data' in labels:
            return True, False if index_expected else labels['data'] == 'True'
        if 'schema' in labels and not loading_pods_active:
            return True, labels['schema'] == 'True'
        if any(key in labels for key in ('schema', 'data', 'index')):
            return True, False
        return False, False

    def _check_phase_labels(self, loading_pods_active: bool) -> None:
        """Update the loading state and times from the labels of the SUT pod.

        :param loading_pods_active: Whether loading pods still run.
        """
        cfg = self._config
        pod_labels = cfg.experiment.cluster.api.get_pods_labels(
            app=cfg.appname, component='sut',
            experiment=cfg.experiment.code, configuration=cfg.configuration)
        if len(pod_labels) == 0:
            return
        pod = next(iter(pod_labels.keys()))
        labels = pod_labels[pod]
        cfg.loading_started, cfg.loading_finished = self._phase_state(
            labels, loading_pods_active, len(cfg.indexscript) > 0)
        # Write loaded=True once the terminal phase is done.
        if cfg.loading_finished and labels.get('loaded') != 'True':
            self._mark_loaded(pod, labels)
        self._read_loading_times(labels)
        if 'time_schema' in labels:
            cfg.time_schema = float(labels['time_schema'])
        if 'time_generated' in labels:
            cfg.time_generating = float(labels['time_generated'])
        if 'time_ingested' in labels:
            cfg.time_ingesting = float(labels['time_ingested'])
        if 'time_index' in labels:
            cfg.time_index = float(labels['time_index'])

    def _mark_loaded(self, pod: str, labels: dict) -> None:
        """Label the SUT pod and its volume at the end of the load.

        The phase is over for the pod either way; the volume is marked loaded
        only after a clean load, so a failed one is never reused.

        :param pod: Name of the SUT pod.
        :param labels: Its labels.
        """
        cfg = self._config
        cluster = cfg.experiment.cluster
        cluster.label_pod(pod, {'loaded': True})
        self.check_sut_restarts_during_loading(pod)
        script_errors = loading_script_errors(labels)
        failed = bool(cfg.loading_failed or script_errors)
        if failed:
            console.warning("{:30s}: loading failed ({}), the volume is not marked as loaded".format(
                cfg.configuration, "; ".join(
                              cfg.loading_failed
                              + [f"failed {phase} scripts: {count}" for phase, count in script_errors.items()])))
            cluster.label_pod(pod, {'loading_failed': True})
        # an inherited volume keeps the labels of the load that filled it
        if cfg.use_storage() and not cfg.use_ramdisk() and not cfg.loading_inherited:
            volume = self.get_volume_to_label()
            if volume:
                # what the volume holds: DDL and loading values, shape (see
                # SutConfiguration.volume_parameter_labels); a reuse reads them
                volume_labels = {'loaded': False, 'loading_failed': True} if failed else {'loaded': True}
                volume_labels.update(cfg.volume_parameter_labels())
                self._label_volume(volume, volume_labels)

    def _read_loading_times(self, labels: dict) -> None:
        """Take the loading times from the labels of the SUT pod.

        :param labels: Labels of the SUT pod.
        """
        cfg = self._config
        if 'time_loading_start' in labels:
            cfg.time_loading_start = int(labels['time_loading_start'])
        if 'time_loading_end' in labels:
            cfg.time_loading_end = int(labels['time_loading_end'])
        if 'time_loading' in labels:
            cfg.time_loading = float(labels['time_loading'])
        for key, value in labels.items():
            if key.startswith("time_"):
                cfg.times_scripts[key[len("time_"):]] = float(value)

    def store_replaced_pod_snapshot(self, pod: str, uid: str) -> None:
        """Write this repetition's restart snapshot for a SUT pod that replaced the loaded one.

        The experiment aborts right after, so the snapshot of the end of the
        repetition (``bexhoma-sut-*-restarts.json``, with the pod UIDs) is never
        written; this one is. The summary then sees the new UID (``SUT pods not
        replaced``) and the new pod's restart counts.

        :param pod: Name of the new SUT pod.
        :param uid: Its UID.
        """
        cfg = self._config
        try:
            # unknown counts are stored as unknown ("" and {})
            per_container = cfg.experiment.cluster.api.get_pod_restart_counts(pod) or {}
            counts = sut_restarts.clean_restart_counts(" ".join(str(count) for count in per_container.values()))
            experiment_run = str(cfg.num_experiment_to_apply_done + 1)
            filename = cfg.experiment.results.result_filename_local(
                f"bexhoma-sut-{cfg.configuration}-{cfg.code}-{experiment_run}-restarts.json".lower())
            snapshot = {}
            if os.path.isfile(filename):
                with open(filename, encoding='utf-8') as handle:
                    snapshot = json.load(handle)
            snapshot[pod] = sut_restarts.restart_snapshot_entry(counts, per_container, uid=uid)
            with open(filename, 'w', encoding='utf-8') as handle:
                json.dump(snapshot, handle, indent=2)
        except (AttributeError, OSError, TypeError, ValueError) as exc:
            console.warning(f"{cfg.configuration:30s}: restart snapshot of {pod} not stored: {exc}")

    def fail_loading_fatally(self, reason: str) -> None:
        """End this configuration's load before it ran, so the experiment aborts.

        Loading counts as started and finished (nothing waits for a label that
        will not come, no loading job is created), and the reason is recorded as
        fatal: the experiment loop aborts with diagnostics in its next pass
        (:meth:`MainLoop._loading_abort_reason`), instead of benchmarking
        an unloaded SUT.

        :param reason: Why loading cannot run.
        """
        cfg = self._config
        # loader threads still running for this load run no further script
        self.stop_threads.set()
        cfg.loading_failed.append(reason)
        cfg.loading_failed_fatal = reason
        cfg.loading_started = True
        cfg.loading_finished = True
        cfg.loading_active = False

    def check_sut_restarts_during_loading(self, pod: str) -> None:
        """Add a loading failure if the SUT pod's containers restarted since loading started.

        A restart during the load (e.g. an OOM kill at the end of the ingest) can
        lose data or make later scripts fail; the load is not trusted then. Nothing
        is checked when the count at loading start is unknown (storage reused,
        loading by an earlier bexhoma process).

        :param pod: Name of the SUT pod.
        """
        cfg = self._config
        before = getattr(cfg, 'sut_restarts_at_loading_start', None)
        if before is None:
            return
        counts = cfg.experiment.cluster.api.get_pod_restart_counts(pod)
        if counts is None:
            console.warning(f"{cfg.configuration:30s}: WARNING - restarts of the SUT during loading unknown, "
                            "its restart counts could not be read")
            return
        after = sum(counts.values())
        if after > before:
            cfg.loading_failed.append("SUT restarted {} time{} during loading".format(
                after - before, '' if after - before == 1 else 's'))

    def split_worker_scripts(self, scripts: list) -> tuple:
        """Split a script list into the part for the SUT pod and the part for the workers.

        With :attr:`SutConfiguration.script_target` ``'workers'``, shell scripts
        (``.sh``) run in the ``dbms`` container of every worker pod, where the data
        is (e.g. a ``SAVE`` per Dragonfly cluster node). SQL scripts keep running
        once through ``loadData``, which addresses the cluster through its service.
        With the default ``'sut'`` everything runs in the SUT pod, as before.

        :param scripts: Script filenames in execution order.
        :return: ``(scripts_for_sut, scripts_for_workers)``, each in the given order.
        :rtype: tuple[list, list]
        """
        if getattr(self._config, 'script_target', 'sut') != 'workers':
            return list(scripts), []
        for_workers = [s for s in scripts if os.path.splitext(s)[1].lower() == '.sh']
        for_sut = [s for s in scripts if s not in for_workers]
        return for_sut, for_workers

    def run_scripts_on_workers(self, scripts: list, script_type: str) -> int:
        """Run shell scripts in the ``dbms`` container of every worker pod, in parallel.

        Each script is uploaded to ``/tmp/`` of every stateful worker pod and run
        there; stdout/stderr go to one log per pod and script. Scripts missing in
        the experiment folder are skipped, as for the SUT pod.

        :param scripts: Shell script filenames (from :meth:`split_worker_scripts`).
        :param script_type: Label of the phase, used in the log file names
            (e.g. ``'reset_1_1_1'`` or ``'index'``).
        :return: Seconds until the slowest pod finished (0 if nothing ran).
            The scripts that failed (see :func:`script_failed`) or could not be
            run are in :attr:`workers_failed` as ``'<script> (<pod>)'``.
        :rtype: int
        """
        cfg = self._config
        self.workers_failed = []
        sources = []
        for script in scripts:
            source = (cfg.experiment.experiments_configfolder
                      + '/' + cfg.path_experiment_docker + '/' + script)
            if os.path.isfile(source):
                sources.append((script, source))
        if not sources:
            return 0
        pods = cfg.get_worker_pods(only_stateful=True)
        if not pods:
            console.warning(f"{cfg.configuration:30s}: no worker pods found for scripts {[s for s, _ in sources]}")
            self.workers_failed = [f'{script} (no worker pods)' for script, _ in sources]
            return 0
        elapsed_per_pod = {}

        def run_in_pod(pod):
            t_start = default_timer()
            for script, source in sources:
                try:
                    failed = self._run_script_on_worker(script, source, pod, script_type)
                except Exception as error:  # noqa: BLE001 - it would only end this thread, and nobody would know
                    console.warning(f"{cfg.configuration:30s}: script {script} could not be run on {pod}: {error}")
                    failed = True
                if failed:
                    self.workers_failed.append(f'{script} ({pod})')
            elapsed_per_pod[pod] = default_timer() - t_start

        threads = [threading.Thread(target=run_in_pod, args=(pod,)) for pod in pods]
        for thread in threads:
            thread.start()
        for thread in threads:
            thread.join()
        elapsed = int(max(elapsed_per_pod.values())) if elapsed_per_pod else 0
        self.workers_failed.sort()
        console.info("{:30s}: scripts {} ran on {} worker pods in {}s{}".format(
            cfg.configuration, [s for s, _ in sources], len(pods), elapsed,
            f" - FAILED: {', '.join(self.workers_failed)}" if self.workers_failed else ""))
        return elapsed

    def _run_script_on_worker(self, script: str, source: str, pod: str, script_type: str) -> bool:
        """Upload a shell script to a worker pod, run it and store its output.

        :param script: Filename of the script.
        :param source: Its local path.
        :param pod: Name of the worker pod.
        :param script_type: As in :meth:`run_scripts_on_workers`.
        :return: Whether it failed (see :func:`script_failed`).
        :raises RuntimeError: The upload failed.
        """
        cfg = self._config
        target = '/tmp/' + script
        cfg.experiment.cluster.exec.upload_file(
            filename_remote=target, filename_local=source, pod=pod, container='dbms')
        cfg.experiment.cluster.exec.execute_command_in_pod(
            f"sed -i 's/\\r$//' {target}", pod=pod, container='dbms')
        _, stdout, stderr = cfg.experiment.cluster.exec.execute_command_in_pod(
            f'sh -e {target}', pod=pod, container='dbms', retry_interrupted=False,
            report_exit=True, timeout=EXEC_LONG_TIMEOUT_SECONDS)
        filename, file_extension = os.path.splitext(script)
        for suffix, content in (('.stdout.log', stdout), ('.stderr.log', stderr)):
            if content:
                log_path = (
                    cfg.experiment.path
                    + f'/{cfg.appname}-{script_type}-{cfg.configuration}-{filename}-{pod}{file_extension.lower()}{suffix}'.lower())
                with open(log_path, 'w', encoding='utf-8') as fh:
                    fh.write(content)
        return script_failed(stdout, stderr)

    def _report_reset(self, script_type: str, elapsed: int) -> None:
        """Print the duration of a reset and the scripts that failed in it.

        :param script_type: Label of the reset (e.g. ``'reset_1_1_1'``), part of the log file names.
        :param elapsed: Seconds the reset took.
        """
        cfg = self._config
        failed = getattr(self, 'last_reset_failed', [])
        console.info("{:30s}: reset ({}) completed in {}s{}".format(
            cfg.configuration, script_type, elapsed,
            " - FAILED: {} (see {}-{}-*.stderr.log)".format(
                       ', '.join(failed), cfg.appname, script_type) if failed else ""))

    def exec_reset_script(self, script_type: str, scripts: list) -> int:
        """Execute reset scripts synchronously in the SUT pod before a benchmarking round.

        Unlike :meth:`load_data`, this method runs in the caller's thread and
        blocks until every script has finished.  It is intended for lightweight
        pre-benchmark maintenance (e.g. ``CHECKPOINT``, ``VACUUM ANALYZE``) where
        spawning an async thread is unnecessary.

        Honors the same tenancy model as :meth:`load_data` / :meth:`prepare_init_dbms`:
        for ``tenant_per == 'schema'`` each script runs once, as reset scripts cover
        the whole database, from the file of tenant 0 :meth:`prepare_init_dbms` already
        uploaded (``<tenant>-<script>``);
        for ``tenant_per == 'database'`` each script runs once per tenant against
        database ``tenant_<n>``; for ``tenant_per == 'container'`` no fan-out is needed
        here because each container tenant is already a separate :class:`SutConfiguration`
        (and therefore a separate call to this method) upstream.

        Scripts missing in the experiment folder are skipped with a message, as
        in :meth:`run_scripts_on_workers`.

        On completion the SUT pod is labelled with:

        - ``<script_type>=True``
        - ``time_<script_type>=<elapsed_seconds>``

        Unlike the loading-phase labels in :meth:`check`, this is pod-only, not
        also written to the PVC: a reset is tied to one specific benchmarking
        round of one specific experiment run, whereas a PVC can be reused across
        reruns/experiments, so a stale ``reset_<run>_<client>_<idx>`` label left on
        the volume from a previous run could be misread as belonging to the
        current one.

        :param script_type: Label key written on completion (e.g. ``'reset_1_1_1'``).
        :param scripts: List of script filenames to execute (from the calling
            entry's ``resetscript`` list).
        :return: Elapsed seconds spent running the scripts (0 if none ran), so the
            caller can attach it to the connection about to be submitted. The
            scripts that failed (see :func:`script_failed`) are in
            :attr:`last_reset_failed`; missing ones are not failures.
        :rtype: int
        """
        cfg = self._config
        self.last_reset_failed = []
        if not scripts:
            return 0
        if 'loadData' not in cfg.dockertemplate:
            console.info(f"{cfg.configuration:30s}: no loadData command found, skipping reset")
            return 0
        folder = cfg.experiment.experiments_configfolder + '/' + cfg.path_experiment_docker
        missing = [s for s in scripts if not os.path.isfile(folder + '/' + s)]
        if missing:
            # as in loading: only scripts of the folder run; one the folder does not
            # have means nothing to do for this DBMS, not an error (#982)
            scripts = [s for s in scripts if s not in missing]
            if not scripts:
                return 0
        scripts, scripts_workers = self.split_worker_scripts(scripts)
        elapsed_workers = self.run_scripts_on_workers(scripts_workers, script_type)
        self.last_reset_failed += getattr(self, 'workers_failed', [])
        if not scripts:
            self._report_reset(script_type, elapsed_workers)
            cfg.pod_sut = first_sut_pod(cfg)
            cfg.experiment.cluster.label_pod(
                cfg.pod_sut, {script_type: True, f'time_{script_type}': elapsed_workers})
            return elapsed_workers
        self.prepare_init_dbms(scripts)
        cfg.pod_sut = first_sut_pod(cfg)
        service_name = cfg.get_service_sut(configuration=cfg.configuration)
        default_database = self.script_database()
        scriptfolder = '/tmp/'
        # sh -e as in load_data_asynch: the first failing command fails the script
        shellcommand = 'if [ -f {s} ]; then sh -e {s}; else exit 0; fi'
        # (script, script-as-uploaded-in-pod, target database, tenant tag for log naming)
        targets = []
        if cfg.num_tenants > 0 and cfg.tenant_per == 'schema':
            # whole database, so one run covers every tenant schema
            for script in scripts:
                targets.append((script, f'0-{script}', default_database, ''))
        elif cfg.num_tenants > 0 and cfg.tenant_per == 'database':
            for tenant in range(cfg.num_tenants):
                for script in scripts:
                    targets.append((script, script, f'tenant_{tenant}', str(tenant)))
        else:
            for script in scripts:
                targets.append((script, script, default_database, ''))
        t_start = default_timer()
        for script, script_in_pod, database, tenant_tag in targets:
            filename, file_extension = os.path.splitext(script)
            if file_extension.lower() == '.sql':
                cmd = cfg.dockertemplate['loadData'].format(
                    scriptname=scriptfolder + script_in_pod,
                    service_name=service_name,
                    namespace=cfg.experiment.cluster.namespace,
                    database=database,
                )
            elif file_extension.lower() == '.sh':
                cmd = shellcommand.format(s=scriptfolder + script_in_pod)
            else:
                continue
            # loadData may hold a newline (MonetDB: printf of the credentials);
            # escape it as the loading path does, a raw one breaks the sh -c string
            cmd = cmd.replace('\n', '\\n')
            # A reset script may be half-applied when the connection breaks,
            # so it is only retried if it never reached the pod.
            _, stdout, stderr = cfg.execute_command_in_pod_sut(
                cmd, retry_interrupted=False, report_exit=True, timeout=EXEC_LONG_TIMEOUT_SECONDS)
            if script_failed(stdout, stderr):
                name = f'{script} ({tenant_tag})' if tenant_tag else script
                if name not in self.last_reset_failed:
                    self.last_reset_failed.append(name)
            for suffix, content in (('.stdout.log', stdout), ('.stderr.log', stderr)):
                if content:
                    tenant_infix = f'-{tenant_tag}' if tenant_tag else ''
                    log_path = (
                        cfg.experiment.path
                        + f'/{cfg.appname}-{script_type}-{cfg.configuration}{tenant_infix}-{filename}-{database}'
                          f'{file_extension.lower()}{suffix}'.lower())
                    with open(log_path, 'w', encoding='utf-8') as fh:
                        fh.write(content)
        elapsed = int(default_timer() - t_start) + elapsed_workers
        self._report_reset(script_type, elapsed)
        cfg.experiment.cluster.label_pod(
            cfg.pod_sut, {script_type: True, f'time_{script_type}': elapsed})
        return elapsed

    def load_data(
        self,
        scripts: list,
        time_offset: float = 0,
        time_start_int: int = 0,
        script_type: str = 'schema',
    ) -> None:
        """Start async loading of SQL/shell scripts into the SUT.

        Calls :func:`load_data_asynch` in threads — one per tenant for
        schema/database tenancy, one thread otherwise.

        :param scripts: List of script filenames to execute.
        :param time_offset: Previously elapsed seconds added to the total duration.
        :param time_start_int: Unix timestamp when loading started (0 = compute now).
        :param script_type: Phase label key written to pod/PVC on completion
            (``'schema'``, ``'index'``, ``'tenants'``).
        """
        cfg = self._config
        cfg.logger.debug('LoadingCoordinator.load_data()')
        cfg.loading_started = True
        # Only scripts of the folder run. A listed script the folder does not have is
        # not missing: the DBMS has nothing to do in that step (e.g. save-snapshot.sh
        # only for Redis/Dragonfly). It is recorded (loading_skipped), not reported.
        # The scripts of the folder must run: they are recorded (loading_expected),
        # and the summary fails a test for one that left no log (#982).
        folder = cfg.experiment.experiments_configfolder + '/' + cfg.path_experiment_docker
        missing = [s for s in scripts if not os.path.isfile(folder + '/' + s)]
        if missing:
            scripts = [s for s in scripts if s not in missing]
            cfg.loading_skipped = sorted(set(getattr(cfg, 'loading_skipped', [])) | set(missing))
        cfg.loading_expected = list(dict.fromkeys(list(getattr(cfg, 'loading_expected', [])) + scripts))
        # shell scripts meant for the data nodes run there first (synchronously,
        # short); their time is part of this phase
        scripts, scripts_workers = self.split_worker_scripts(scripts)
        time_workers = self.run_scripts_on_workers(scripts_workers, script_type)
        cfg.loading_failed += [f"{script_type} script {failed}" for failed in self.workers_failed]
        self.prepare_init_dbms(scripts)
        service_name = cfg.get_service_sut(configuration=cfg.configuration)
        cfg.pod_sut = first_sut_pod(cfg)
        console.info(f"{cfg.configuration:30s}: connect to pod {cfg.pod_sut} to load scripts")
        scriptfolder = '/tmp/'
        commands = scripts.copy()
        database = self.script_database()
        databases = [database]
        use_storage = cfg.use_storage()
        use_ramdisk = cfg.use_ramdisk()
        if use_storage and not use_ramdisk:
            volume = self.get_volume_to_label()
        else:
            volume = ''
        console.info(f"{cfg.configuration:30s}: start asynch loading scripts of type {script_type}")
        if 'loadData' not in cfg.dockertemplate:
            # no label will come from a script that is not run
            reason = "no loadData command in the cluster configuration"
            console.warning(f"{cfg.configuration:30s}: {reason}")
            self.fail_loading_fatally(reason)
            return
        task = LoadTask(
            app=cfg.appname, configuration=cfg.configuration, pod_sut=cfg.pod_sut,
            scriptfolder=scriptfolder, scripts=tuple(commands),
            load_command=cfg.dockertemplate['loadData'], path=cfg.experiment.path, volume=volume,
            context=cfg.experiment.cluster.context, service_name=service_name,
            namespace=cfg.experiment.cluster.namespace, databases=tuple(databases),
            script_type=script_type, time_offset=time_offset, time_workers=time_workers,
            time_start_int=time_start_int)
        if cfg.num_tenants > 0:
            if cfg.tenant_per == 'schema':
                for tenant in range(cfg.num_tenants):
                    self._start_loader_thread('schema-wise', replace(
                        task, scripts=tuple(f'{tenant}-{c}' for c in commands),
                        num_tenants=cfg.num_tenants, id_tenant=tenant))
                    time.sleep(1)
            elif cfg.tenant_per == 'database':
                if script_type == 'schema':
                    create_databases = replace(task, scripts=("initdatabases.sql",), script_type="tenants",
                                               time_workers=0)
                    cfg.logger.debug(f"load_data_asynch - run create database scripts {create_databases}")
                    load_data_asynch(create_databases, on_failure=self.report_thread_failure, stop=self.stop_threads)
                    if self.stop_threads.is_set():
                        # the databases of the tenants could not be created
                        return
                for tenant in range(cfg.num_tenants):
                    self._start_loader_thread('database-wise', replace(
                        task, databases=(f'tenant_{tenant}',), num_tenants=cfg.num_tenants, id_tenant=tenant))
                    time.sleep(1)
            elif cfg.tenant_per == 'container':
                self._start_loader_thread('container-wise', task)
            console.info(f"{cfg.configuration:30s}: runs scripts {commands}")
        else:
            self._start_loader_thread('', task)

    def _start_loader_thread(self, kind: str, task: LoadTask) -> None:
        """Run a :class:`LoadTask` in a loader thread of its own (:func:`load_data_asynch`).

        :param kind: How the scripts are split up, for the debug log (e.g. ``'schema-wise'``).
        :param task: What the thread runs.
        """
        self._config.logger.debug(f"load_data_asynch - run {kind + ' ' if kind else ''}scripts {task}")
        thread = threading.Thread(target=load_data_asynch, args=(task,),
                                  kwargs={'on_failure': self.report_thread_failure, 'stop': self.stop_threads})
        thread.start()
