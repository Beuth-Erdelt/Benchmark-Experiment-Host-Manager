"""
The main loop of an experiment: one pass over all configurations after the other until every
configuration has run its rounds.

:meth:`MainLoop.work_benchmark_list` starts SUTs, loads them, submits the benchmark rounds,
ends finished jobs and removes SUTs; one handler per phase (#959). The loop is the part
of :class:`~bexhoma.experiments.base.ExperimentBase` reached as ``experiment.main_loop``
(#1052); settings, configurations and the hooks of a benchmark (e.g. ``end_benchmarking``)
stay on the experiment.

Authors: Patrick K. Erdelt
Copyright (C) 2026 Patrick K. Erdelt
SPDX-License-Identifier: AGPL-3.0-or-later
See LICENSE for details.
"""
from __future__ import annotations

import time
from datetime import datetime, timedelta, timezone
import json
import functools
from typing import TYPE_CHECKING, Optional

from bexhoma import console, sut_restarts
from bexhoma.metric_fetching import MetricFetchBatch
from bexhoma.parallel_steps import run_steps
from bexhoma.cluster_calls import CALL_STATS, stored_pods
from bexhoma.cluster.archive import log_file_paths
from bexhoma.configurations.manifest import JobSpec
from bexhoma.configurations.sut_pod import SutPodMissing
from bexhoma.loading_idle import (IdleWatch, cpu_cores_from_result,
                                  loading_cpu_query)
from .fail_fast import FailFast

if TYPE_CHECKING:
    from bexhoma.configurations.base import SutConfiguration
    from .base import ExperimentBase

#: Divisor to convert the ``--experiment-timeout`` CLI value (minutes) to seconds.
SECONDS_PER_MINUTE = 60

#: Minutes a benchmark round may take from submission until all of its pods
#: have passed the synchronised start (the round pod counter reaching 0).
#: Rounds normally start within seconds; a pod that cannot be scheduled
#: would otherwise leave the others waiting for it forever. The benchmark
#: itself, once started, has no limit.
BENCHMARK_START_TIMEOUT_MINUTES = 15

#: Minutes a loading pod may stay unschedulable (``PodScheduled=False``,
#: reason ``Unschedulable``, e.g. "Too many pods") before its load is aborted.
#: The loaders of a job wait for each other at a barrier, so one pod that is
#: never placed leaves the others waiting forever, also without ``-lt``.
LOADING_UNSCHEDULABLE_TIMEOUT_MINUTES = 15

#: Default of ``-spt/--sut-pending-timeout``: minutes a SUT pod may stay
#: ``Pending`` (not scheduled, image or volume not ready) before the experiment
#: is aborted. Waiting for a slot (``-ms``, ``-mse``) does not count: there is
#: no pod yet.
SUT_PENDING_TIMEOUT_MINUTES = 60

#: Samples in a row without a CPU value after which the idle check of a load says so.
LOADING_IDLE_UNKNOWN_WARN = 5

#: Container waiting reasons that mean a loading pod cannot pull its image.
IMAGE_PULL_WAITING_REASONS = frozenset({'ErrImagePull', 'ImagePullBackOff'})

#: Wait before the next loop pass after a step of bexhoma itself whose next
#: step needs no change in the cluster (a job ended and deleted, a stuck round
#: skipped, a stopped SUT gone). Every other pass waits the full interval.
FOLLOW_UP_WAIT_SECONDS = 0

#: Follow-up waits in a row before the loop waits the full interval again, so
#: a state that does not resolve never turns into a tight loop.
MAX_FOLLOW_UP_WAITS_IN_A_ROW = 3

class LoopPass:
    """The state of one pass of :meth:`MainLoop.work_benchmark_list` over all configurations.

    :param intervals: Seconds until the next pass, as planned so far; a step may shorten it.
    :param pods: Numbers of SUT pods at the start of the pass, see :meth:`MainLoop._sut_pod_counts`.
    """

    def __init__(self, intervals: int, pods: dict) -> None:
        self.intervals_wait = intervals
        #: SUT pods running and pending, of this experiment and cluster-wide; counted up by SUTs started in this pass
        self.pods = pods
        #: SUTs started in this pass per DBMS, not seen by the cluster yet
        self.pending_dbms: dict[str, int] = {}
        #: metric fetches of all configurations of this pass run together, in parallel
        self.submit_batch = MetricFetchBatch()
        #: job submissions of this pass, run side by side after the loop (_submit_round())
        self.submissions: list = []
        #: container tenants ready in this pass for their next round: name -> (run, client)
        self.tenants_ready: dict[str, tuple[int, int]] = {}
        #: a benchmark round was submitted in this pass
        self.benchmark_submitted = False

    def count_started_sut(self, config) -> None:
        """Count a SUT started in this pass as pending, for the caps of the configurations after it."""
        self.pods['experiment_pending'] += 1
        self.pods['cluster_pending'] += 1
        if config.max_sut_dbms is not None:
            self.pending_dbms[config.docker] = self.pending_dbms.get(config.docker, 0) + 1


__all__ = ['MainLoop', 'LoopPass']


class MainLoop:
    """The main loop of an experiment and its handlers per phase.

    Reads settings and configurations from the experiment it belongs to and calls
    the experiment's hooks; keeps only the state of the loop itself.

    :param experiment: The experiment.
    """

    def __init__(self, experiment: ExperimentBase) -> None:
        self._experiment = experiment
        # configuration -> (round counter key, submission time) until all pods of the round started
        self._benchmark_rounds_starting: dict[str, tuple[str, datetime]] = {}
        self._round_counters_unreadable: dict[str, datetime] = {}  # round counter key -> since when
        self._sut_pending_since: dict[str, datetime] = {}        # configuration -> first pass that saw its SUT pending
        self._image_pull_waits_seen: set[str] = set()           # loading pods reported as waiting for their image
        self._follow_up_waits_in_a_row = 0                       # short waits in a row, see _follow_up_wait()
        self._jobs_ended: set = set()                            # jobs whose end was handled, see _ended_jobs()
        self.fail_fast = FailFast(experiment, self)              # -ff: stop at the first failed test (#1091)

    @property
    def _cluster(self):
        """The cluster object of the experiment."""
        return self._experiment.cluster

    def _loading_abort_reason(
        self,
        config: "SutConfiguration",
        now: datetime,
    ) -> Optional[str]:
        """Return why an active load, or a cluster that cannot be formed, must abort; ``None`` while it may continue."""
        fatal = getattr(config, 'loading_failed_fatal', '')
        if fatal:
            return f"Loading of {config.configuration} failed: {fatal}"
        reason = self._failed_init_job(config)
        if reason:
            return reason
        if not config.loading_started or config.loading_finished:
            config.loading_started_at = None
            config.loading_idle_watch = None
            return None

        jobs = self._cluster.jobs.get_jobs(
            app=config.appname, component='loading', experiment=config.code,
            configuration=config.configuration,
        ) or []
        for job in jobs:
            if self._cluster.jobs.get_job_failed(job):
                return (
                    f"Loading job {job} for {config.configuration} reached "
                    "Kubernetes' terminal Failed condition"
                )
        reason = self._unschedulable_loading_pod(config, now)
        if reason:
            return reason
        reason = self._loading_idle_reason(config, now)
        if reason:
            return reason

        if config.loading_started_at is None:
            config.loading_started_at = now
        if self._experiment.max_loading_minutes is None:
            return None
        elapsed_seconds = (now - config.loading_started_at).total_seconds()
        if elapsed_seconds >= self._experiment.max_loading_minutes * SECONDS_PER_MINUTE:
            return (
                f"Loading for {config.configuration} exceeded its "
                f"{self._experiment.max_loading_minutes} minute timeout"
            )
        return None

    def _failed_init_job(self, config: "SutConfiguration") -> Optional[str]:
        """Return why the experiment must abort because the init job of a cluster failed, or ``None``.

        The init job (``component: init``) forms the cluster of a clustered DBMS
        once its workers run. Without it the workers may never become ready, or
        the load would start on a cluster that was never formed, so it is
        checked whether or not a load has started. A job that is still retrying
        has no terminal ``Failed`` condition and is left alone.

        :param config: Configuration whose init job is checked; nothing is asked
            for a DBMS whose manifest has none.
        :return: The abort reason, or ``None``.
        """
        if 'init' not in getattr(config, 'deployment_infos', {}).get('job', {}):
            return None
        jobs = self._cluster.jobs.get_jobs(
            app=config.appname, component='init', experiment=config.code,
            configuration=config.configuration,
        ) or []
        for job in jobs:
            if self._cluster.jobs.get_job_failed(job):
                return (
                    f"Init job {job} of {config.configuration} reached Kubernetes' terminal "
                    "Failed condition, so the cluster was not formed"
                )
        return None

    def _loading_idle_reason(self, config: "SutConfiguration", now: datetime) -> Optional[str]:
        """Return why the load must abort because it makes no progress, or ``None``.

        A load whose SUT and loading pods together stay below
        :data:`~bexhoma.loading_idle.LOADING_IDLE_CPU_CORES` for
        :attr:`max_loading_idle_minutes` is taken as stuck (a lock wait, a
        deadlock, a hung connection): it would never end by itself. Labels and
        pod states can't tell this apart from a long, healthy step, CPU can (see
        :mod:`bexhoma.loading_idle`). The CPU is sampled once per
        :data:`~bexhoma.loading_idle.LOADING_IDLE_SAMPLE_SECONDS`; without
        monitoring (``-m``/``-mc``) or with ``-lit 0`` nothing is checked.

        :param config: Configuration whose load is checked.
        :param now: Current time (UTC, naive, as the experiment loop passes it).
        :return: The abort reason, or ``None``.
        """
        if self._experiment.max_loading_idle_minutes <= 0 or not self._experiment.monitoring_active:
            return None
        watch = getattr(config, 'loading_idle_watch', None)
        if watch is None:
            watch = IdleWatch(minutes=self._experiment.max_loading_idle_minutes)
            config.loading_idle_watch = watch
        if not watch.due(now):
            return None
        if watch.update(now, self._loading_cpu_cores(config)):
            return (
                f"Loading of {config.configuration} made no progress: its SUT and loading pods used less than "
                f"{watch.cpu_cores} CPUs for {self._experiment.max_loading_idle_minutes} minutes (-lit)"
            )
        if watch.unknown == LOADING_IDLE_UNKNOWN_WARN:
            error = getattr(config, 'loading_idle_error', '') or 'no samples of its pods in Prometheus'
            console.warning(f"{config.configuration:30s}: WARNING - idle check of the load could not read the CPU of "
                            f"its pods {watch.unknown} times in a row ({error})")
        return None

    def _loading_cpu_cores(self, config: "SutConfiguration") -> Optional[float]:
        """CPUs the SUT and loading pods of a configuration use together, or ``None`` when unknown."""
        from bexhoma import environment
        pods: list = []
        for component in ('sut', 'loading'):
            pods += self._cluster.api.get_pods(
                app=config.appname, component=component, experiment=config.code,
                configuration=config.configuration) or []
        if not pods:
            return None
        try:
            result = environment.query_prometheus(self._cluster, loading_cpu_query(pods, self._cluster.namespace))
        except Exception as exc:
            config.loading_idle_error = f"{type(exc).__name__}: {exc}"
            return None
        return cpu_cores_from_result(result)

    def _unschedulable_loading_pod(self, config: "SutConfiguration", now: datetime) -> Optional[str]:
        """Return why the load must abort because a loading pod cannot be placed, or ``None``.

        A loading pod that stays ``Pending`` with ``PodScheduled=False`` (reason
        ``Unschedulable``) for :data:`LOADING_UNSCHEDULABLE_TIMEOUT_MINUTES`
        since the scheduler first refused it blocks the other pods of its job at
        the loader barrier. Only ``Pending`` pods are read, so a load whose pods
        all run costs one list call per pass.

        :param config: Configuration whose loading pods are checked.
        :param now: Current time (UTC, naive, as the experiment loop passes it).
        :return: The abort reason, with the scheduler's message; ``None`` otherwise.
        """
        pending = self._cluster.api.get_pods(
            app=config.appname, component='loading', experiment=config.code,
            configuration=config.configuration, status='Pending') or []
        for pod in pending:
            unschedulable = self._cluster.api.get_pod_unschedulable(pod)
            if not unschedulable:
                continue
            since, message = unschedulable
            if since.tzinfo is not None:
                since = since.astimezone(timezone.utc).replace(tzinfo=None)
            if (now - since).total_seconds() >= LOADING_UNSCHEDULABLE_TIMEOUT_MINUTES * SECONDS_PER_MINUTE:
                return (
                    f"Loading pod {pod} of {config.configuration} could not be scheduled for "
                    f"{LOADING_UNSCHEDULABLE_TIMEOUT_MINUTES} minutes ({message.strip() or 'Unschedulable'}); "
                    "the other loading pods wait for it"
                )
        return None

    def _start_sut_or_abort(self, config: "SutConfiguration") -> bool:
        """Start the SUT of a configuration; abort the experiment when it is refused.

        :meth:`LifecycleManager.start_sut` refuses with a :class:`ValueError` before
        anything of the configuration exists, e.g. for a volume that holds an
        unfinished or failed load or is on another storage class. The refusal is
        handled like a load that failed before it ran: a failed test with the
        reason, diagnostics, and every component of the experiment removed, instead
        of a traceback that leaves the other configurations running.

        :param config: The configuration whose SUT starts.
        :return: False if the experiment was aborted.
        :rtype: bool
        """
        try:
            config.lifecycle.start_sut()
            return True
        except ValueError as exc:
            reason = str(exc)
            prefix = config.configuration + ': '
            if reason.startswith(prefix):
                reason = reason[len(prefix):]
            console.info(f"{config.configuration:30s}: SUT not started: {reason}")
            config.loader.fail_loading_fatally(reason)
            self._abort_loading_if_needed(config, datetime.now(timezone.utc).replace(tzinfo=None))
            return False

    def _abort_loading_if_needed(
        self,
        config: "SutConfiguration",
        now: datetime,
    ) -> bool:
        """Capture diagnostics and remove the experiment when loading must abort."""
        reason = self._loading_abort_reason(config, now)
        if reason is None:
            return False
        console.info(
            f"{'Experiment':30s}: {reason}; capturing diagnostics and "
            "removing all components"
        )
        self._experiment.results.record_runtime_failure(reason)
        self._experiment.remove_experiment()
        return True

    def _note_image_pull_waits(self, config: "SutConfiguration") -> None:
        """Record a failed test when a loading pod of an active load waits for its image.

        The load is not aborted (the pull may still succeed). Loading times are
        taken inside the containers, so the wait itself is not measured; it only
        lengthens the loading time (first start to last end over all pods) when
        it delays this pod while other pods, or this pod's generator, already
        run. Such loading times are flagged. Each pod is reported once.

        :param config: Configuration whose loading pods are checked.
        """
        if not config.loading_started or config.loading_finished:
            return
        pods = self._cluster.jobs.get_job_pods(
            app=config.appname, component='loading', experiment=config.code,
            configuration=config.configuration) or []
        for pod in pods:
            if pod in self._image_pull_waits_seen:
                continue
            reasons = [reason for reason in self._cluster.api.get_pod_waiting_reasons(pod)
                       if reason in IMAGE_PULL_WAITING_REASONS]
            if not reasons:
                continue
            self._image_pull_waits_seen.add(pod)
            reason = (f"Loading pod {pod} of {config.configuration} waits for its image "
                      f"({', '.join(sorted(set(reasons)))}); the wait is not measured, but the "
                      f"loading time of repetition {config.num_experiment_to_apply_done + 1} "
                      f"includes it if other pods, or this pod's generator, already run")
            console.warning(f"{config.configuration:30s}: {reason}")
            self._experiment.results.record_runtime_failure(reason)

    def _benchmark_start_abort_reason(
        self,
        config: "SutConfiguration",
        now: datetime,
    ) -> Optional[str]:
        """Return why a starting benchmark round must be skipped, or ``None`` while it may continue."""
        starting = self._benchmark_rounds_starting.get(config.configuration)
        if starting is None:
            return None
        round_counter_key, submitted_at = starting
        pods_missing = self._cluster.queue.get_pod_counter(round_counter_key)
        # An unreadable counter is no evidence of a stuck round. Only one that stays
        # unreadable is: the key is gone, so the pods wait for it for good.
        if pods_missing is None:
            unreadable_since = self._round_counters_unreadable.setdefault(round_counter_key, now)
            if (now - unreadable_since).total_seconds() < BENCHMARK_START_TIMEOUT_MINUTES * SECONDS_PER_MINUTE:
                return None
            return (
                f"Benchmark round of {config.configuration} counts as not started: its pod counter "
                f"could not be read for {BENCHMARK_START_TIMEOUT_MINUTES} minutes"
            )
        self._round_counters_unreadable.pop(round_counter_key, None)
        if pods_missing <= 0:
            del self._benchmark_rounds_starting[config.configuration]
            return None
        elapsed_seconds = (now - submitted_at).total_seconds()
        if elapsed_seconds < BENCHMARK_START_TIMEOUT_MINUTES * SECONDS_PER_MINUTE:
            return None
        return (
            f"Benchmark round of {config.configuration} did not start within "
            f"{BENCHMARK_START_TIMEOUT_MINUTES} minutes ({pods_missing} pods still missing)"
        )

    def _skip_benchmark_round_if_not_started(
        self,
        config: "SutConfiguration",
        jobs: list[str],
        now: datetime,
    ) -> bool:
        """Capture diagnostics and delete a benchmark round whose pods did not all start in time.

        The configuration then proceeds with its next round, so the other
        rounds and systems are still measured.

        :param config: Configuration whose round is checked.
        :param jobs: Benchmarker jobs of that configuration still present.
        :param now: Current time (UTC).
        :return: ``True`` if the round was skipped.
        :rtype: bool
        """
        reason = self._benchmark_start_abort_reason(config, now)
        if reason is None:
            return False
        console.info(f"{config.configuration:30s}: {reason}; capturing diagnostics and skipping the round")
        self._experiment.results.record_runtime_failure(reason)
        self._round_counters_unreadable.pop(self._benchmark_rounds_starting[config.configuration][0], None)
        pods = self._cluster.jobs.get_job_pods(
            app=self._cluster.appname, component='benchmarker',
            experiment=self._experiment.code, configuration=config.configuration)
        # Descriptions of pending pods name the scheduler's reason, and the
        # job's own description lists pods it could not create.
        for job in jobs:
            self._cluster.archive.store_job_description(job)
        for pod in pods:
            self._cluster.archive.store_pod_description(pod_name=pod)
            if self._cluster.api.get_pod_status(pod) in ('Running', 'Succeeded', 'Failed'):
                for container in self._cluster.api.get_pod_containers(pod):
                    if container:
                        self._cluster.archive.store_pod_log(pod, container)
        # The job goes first so that it cannot replace the pods deleted next.
        for job in jobs:
            self._cluster.jobs.delete_job(job)
            self._ended_jobs().add(job)
        for pod in pods:
            self._cluster.jobs.delete_job_pods(jobname=pod)
        del self._benchmark_rounds_starting[config.configuration]
        return True

    def _waits_for_slot(self, config) -> Optional[str]:
        """Name a configuration of this experiment that waits for the SUT slot ``config`` holds.

        It has not started its SUT yet, is not done, and a cap counts both
        SUTs: ``-mse`` (this experiment), ``-ms`` (cluster-wide), or the
        ``max_sut_dbms`` of its own DBMS when both run the same one. Keeping
        ``config``'s SUT would then make it wait forever.

        :param config: The configuration about to keep its SUT.
        :return: The waiting configuration's name, or None.
        :rtype: str or None
        """
        experiment_cap = self._experiment.max_sut is not None or self._cluster.max_sut is not None
        for other in self._experiment.configurations:
            if other is config or other.experiment_done:
                continue
            dbms_cap = other.max_sut_dbms is not None and other.docker == config.docker
            if not (experiment_cap or dbms_cap):
                continue
            # a SUT still being removed between repetitions waits for a slot too
            if getattr(other, 'sut_removing', False) or not other.status.sut_exists():
                return other.configuration
        return None

    def _prepare_next_repetition(self, config) -> None:
        """Get a configuration ready for its next repetition, without starting its SUT.

        Resets the configuration and marks its stopped SUT as being removed
        (``config.sut_removing``). The main loop does not touch the
        configuration until the SUT is gone (see :meth:`_sut_still_removing`),
        and serves the other configurations meanwhile. The SUT is then started
        by the main loop like the first one, so ``-mse``, ``-ms`` and
        ``max_sut_dbms`` are checked again: while the old SUT is removed its
        slot is free, and another experiment may take it. Starting here
        without that check would run both SUTs side by side.

        :param config: The configuration whose repetition has ended and whose SUT was stopped.
        """
        self._experiment.client = 0
        config.reset_sut()
        config.sut_removing = True

    def _sut_still_removing(self, config) -> bool:
        """Whether the stopped SUT of a configuration is still being removed.

        Checked first in every pass for a configuration whose repetition ended
        (:meth:`_prepare_next_repetition`): a terminating SUT pod still has
        phase ``Running``, so the configuration must not be looked at before
        it is gone.

        :param config: Configuration to check.
        :return: True while the SUT exists; False once it is gone (the mark is
            then cleared) or if the configuration was not being removed.
        """
        if not getattr(config, 'sut_removing', False):
            return False
        if config.status.sut_exists():
            console.info(f"{config.configuration:30s}: still being removed")
            return True
        console.info(f"{config.configuration:30s}: starts again")
        config.sut_removing = False
        return False

    def _ended_jobs(self) -> set:
        """Names of benchmarker jobs this process has ended and deleted.

        A deleted job vanishes from the job list asynchronously. Both loops of
        :meth:`work_benchmark_list` ignore these jobs, so a job still listed
        right after its deletion is neither ended twice nor blocks the next
        round. Job names contain run, client and benchmark index, so they
        never repeat within an experiment.

        :return: The (mutable) set.
        """
        return self._jobs_ended

    def _store_finished_job_pod(self, job: str, pod: str) -> None:
        """Store logs of all containers and the description of a finished benchmarker pod.

        Once every file exists, the pod is remembered (see
        :func:`~bexhoma.cluster_calls.stored_pods`) and not inspected again
        in later passes. If a file is missing, the next pass tries again.

        :param job: Name of the job the pod belongs to (for the log).
        :param pod: Name of the pod (phase Succeeded or Failed).
        """
        if pod in stored_pods(self._cluster):
            return
        containers = [container for container in self._cluster.api.get_pod_containers(pod) if len(container) > 0]
        for container in containers:
            self._cluster.logger.debug(f"Store logs of job {job} pod {pod} container {container}")
            self._cluster.archive.store_pod_log(pod, container)
        if not self._cluster.archive.pod_description_exists(pod_name=pod):
            self._cluster.logger.debug(f"Store description of job {job} pod {pod}")
            self._cluster.archive.store_pod_description(pod_name=pod)
        if (containers
                and all(self._cluster.archive.pod_log_exists(pod, container) is True for container in containers)
                and self._cluster.archive.pod_description_exists(pod_name=pod) is True):
            stored_pods(self._cluster).add(pod)

    def _upload_ended_job_files(self, filenames: list) -> None:
        """Upload the files written by :meth:`end_benchmarking` for the jobs of one pass.

        One upload for all; if that fails, file by file as before: a
        connection's own config only warns, ``connections.config`` raises.

        :param filenames: Names collected in ``pending_uploads``.
        """
        filenames = list(dict.fromkeys(filenames))
        if not filenames:
            return
        try:
            self._experiment.results.upload_experiment_files(filenames)
            return
        except RuntimeError as exc:
            console.warning("{:30s}: WARNING - joint upload failed, uploading one by one: {}".format("Experiment", exc))
        for filename in filenames:
            if filename == 'connections.config':
                self._experiment.results.upload_experiment_file(filename=filename)
                continue
            try:
                self._experiment.results.upload_experiment_file(filename=filename)
            except Exception as exc:
                console.warning("{:30s}: WARNING - could not upload {}: {}".format("Experiment", filename, exc))

    def _run_parallel_steps(self, steps: list, summary: str, count=len) -> list:
        """Run the steps of one loop pass side by side, one per configuration.

        Up to :attr:`max_parallel_steps` at once (1 = one by one, in order, as
        before); see :func:`~bexhoma.parallel_steps.run_steps`.

        :param steps: Callables without arguments.
        :param summary: Line printed when more than one unit was done, with ``{}`` for the number.
        :param count: Number of units done, from the list of results.
        :return: The results, in the order of ``steps``.
        """
        started = time.monotonic()
        calls_started = CALL_STATS.snapshot()
        results = run_steps(steps, self._experiment.max_parallel_steps)
        done = count(results)
        if done > 1:
            console.info("{:30s}: {} in {:.1f}s ({} at once; {})".format(
                "Experiment", summary.format(done), time.monotonic() - started,
                max(1, min(self._experiment.max_parallel_steps, len(steps))), CALL_STATS.since(calls_started)))
        return results

    def _next_round_position(self, config) -> Optional[tuple[int, int]]:
        """Return the client round a configuration runs next, as ``(repetition, client)``.

        A configuration whose rounds of this repetition are all submitted runs
        round 1 of its next repetition, if there is one.

        :param config: The configuration.
        :return: ``(repetition, client)``, both 1-based; None when it runs no
            further round.
        :rtype: tuple[int, int] or None
        """
        if config.experiment_done:
            return None
        rounds = config.experiment_dict.get("benchmarker") or []
        if not rounds:
            return None
        experiment_run = config.num_experiment_to_apply_done + 1
        if config.client <= len(rounds):
            return (experiment_run, config.client)
        if experiment_run < config.num_experiment_to_apply:
            return (experiment_run + 1, 1)
        return None

    def _release_tenant_rounds(self, tenants_ready: dict) -> list:
        """Return the container tenants whose next client round starts now.

        With ``tenant_per == 'container'`` every tenant is a configuration of its
        own. A tenant that could start its next round only reports it (in
        ``tenants_ready``); the round starts when every tenant that still has to
        run this round, or an earlier one, is ready for it. All tenants of the
        round then submit in the same pass, so their reset scripts run side by
        side and none runs while another tenant still benchmarks. A tenant
        that drops out (done, or no rounds left) is not waited for.

        :param tenants_ready: Configuration name -> ``(repetition, client)`` of
            the round it is ready for, collected in this pass only: a tenant
            that is not ready in a pass (e.g. unhealthy) is not counted.
        :return: The configurations to submit now, in the order of
            :attr:`configurations`.
        :rtype: list
        """
        released = []
        for position in sorted(set(tenants_ready.values())):
            pending = [config for config in self._experiment.configurations
                       if (p := self._next_round_position(config)) is not None and p <= position]
            waiting_for = [config.configuration for config in pending
                           if tenants_ready.get(config.configuration) != position]
            if waiting_for:
                for name, ready in tenants_ready.items():
                    if ready == position:
                        console.info("{:30s}: waits for tenants {} to be ready for round {}".format(
                            name, ", ".join(waiting_for), position[1]))
                continue
            console.info(f"#### Starting round {position[1]} of repetition {position[0]}")
            released += pending
        return released

    def _queue_round(self, config, app: str, submit_batch: MetricFetchBatch) -> functools.partial:
        """Set the pod counters of a configuration's next client round and return its submission.

        Advances ``config.client``; the returned step
        runs :meth:`_submit_round` side by side with the rounds of the other
        configurations of the pass.

        :param config: The configuration; ``config.client`` names the round to start.
        :param app: App name of the cluster, part of the counter keys.
        :param submit_batch: Batch for the loading-metric fetches.
        :return: The submission step.
        :rtype: functools.partial
        """
        client = str(config.client)
        experiment_run = str(config.num_experiment_to_apply_done + 1)
        client_round = config.experiment_dict["benchmarker"][config.client - 1]
        config.client += 1
        is_first_in_round = config.client > self._experiment.client
        if is_first_in_round:
            console.info("{:30s}: Reset experiment counter. This is first run of client number {}.".format(
                "Experiment", config.client - 1))
            self._experiment.client = config.client
        # Round counter is per-configuration: initialize for every config so
        # each SUT's pods find their own key already set in Redis.
        round_idx = config.client - 2  # 0-based index of the round just started
        benchmarker_rounds = config.experiment_dict.get("benchmarker") or []
        if round_idx < len(benchmarker_rounds):
            total_round_pods = sum(entry["parallelism"] for entry in benchmarker_rounds[round_idx])
        else:
            total_round_pods = 0
        round_counter_key = (f'{app}-benchmarker-podcount-round-{experiment_run}-{client}-'
                             f'{config.configuration}-{self._experiment.code}')
        self._cluster.queue.set_pod_counter(queue=round_counter_key, value=total_round_pods)
        console.info("{:30s}: Round pod counter {} initialized to {}.".format(
            "Experiment", round_counter_key, total_round_pods))
        if is_first_in_round and self._experiment.tenant_per == 'container':
            # Experiment counter spans all configurations so every
            # container-tenancy pod waits for the full cross-SUT cohort.
            total_exp_pods = sum(
                sum(entry["parallelism"] for entry in c_rounds[round_idx])
                for c in self._experiment.configurations
                for c_rounds in [c.experiment_dict.get("benchmarker") or []]
                if round_idx < len(c_rounds)
            )
            exp_bm_key = f'{app}-benchmarker-podcount-exp-{self._experiment.code}'
            self._cluster.queue.set_pod_counter(queue=exp_bm_key, value=total_exp_pods)
            console.info("{:30s}: Benchmarker experiment counter {} initialized to {}.".format(
                "Experiment", exp_bm_key, total_exp_pods))
        console.info(f"{config.configuration:30s}: benchmarks done {config.num_experiment_to_apply_done} of "
                     f"{config.num_experiment_to_apply}. This will be client {client}")
        # counters are set; the jobs of all configurations are submitted together after the loop
        return functools.partial(
            self._submit_round, config, client_round, experiment_run, client,
            round_counter_key, submit_batch)

    def _submit_round(self, config, client_round: list, experiment_run: str, client: str,
                      round_counter_key: str, fetch_batch: MetricFetchBatch) -> None:
        """Submit the benchmarker jobs of one client round of a configuration (experiment dict path).

        Runs side by side with the rounds of other configurations; the round
        and experiment pod counters are set before (in the loop).

        :param config: The configuration.
        :param client_round: Its entries of ``experiment_dict['benchmarker']`` for this round.
        :param experiment_run: Repetition, 1-based, as string.
        :param client: Client round, 1-based, as string.
        :param round_counter_key: Redis key of the round pod counter.
        :param fetch_batch: Batch for the loading-metric fetches.
        """
        try:
            for bm_idx, bench_entry in enumerate(client_round):
                benchmark_index = bm_idx + 1
                connection = f"{config.configuration}-{experiment_run}-{client}-{benchmark_index}".lower()
                console.info(f"{connection:30s}: start benchmarking (benchmark_run={benchmark_index})")
                reset_seconds = 0
                reset_failed = None                 # None: no reset ran for this entry
                if self._experiment.resetscript_active and bench_entry.get("resetscript"):
                    reset_seconds = config.loader.exec_reset_script(
                        f'reset_{experiment_run}_{client}_{benchmark_index}',
                        bench_entry["resetscript"])
                    reset_failed = config.loader.last_reset_failed
                if bench_entry.get("parameters"):
                    # Assign directly to avoid the side effect in
                    # set_benchmarking_parameters() that overwrites
                    # experiment_dict["benchmarker"][0], which would
                    # corrupt subsequent -nc repetitions.
                    config.benchmarking_parameters = bench_entry["parameters"].copy()
                config.runner.run_pod(
                    JobSpec(connection=connection, configuration=config.configuration, client=client,
                            parallelism=bench_entry["parallelism"], benchmark_run=str(benchmark_index),
                            template_override=bench_entry.get("template", "")),
                    reset_seconds=reset_seconds,
                    reset_failed=reset_failed,
                    fetch_batch=fetch_batch,
                )
        except SutPodMissing as error:
            # only this round is lost: the other configurations go on
            reason = f"Benchmark round {client} of {config.configuration} not submitted completely: {error}"
            console.warning(f"{config.configuration:30s}: {reason}")
            self._experiment.results.record_runtime_failure(reason)
        # Timed from here, not from the counter, so that reset
        # scripts run before submission do not count.
        self._benchmark_rounds_starting[config.configuration] = (
            round_counter_key, datetime.now(timezone.utc).replace(tzinfo=None))

    def _end_finished_jobs(self, config, end_batch: MetricFetchBatch, end_uploads: list) -> tuple:
        """Store the pods of a configuration's benchmarker jobs and end the jobs that succeeded.

        Runs side by side with the other configurations of the pass.

        :param config: The configuration.
        :param end_batch: Batch for the benchmarking-metric fetches.
        :param end_uploads: Collects the files to upload before ``end_batch`` runs.
        :return: ``(running, incomplete, ended)``: a job is listed, a job has
            not succeeded yet, names of the jobs ended and deleted now.
        """
        running = False
        incomplete = False
        ended = []
        app = self._cluster.appname
        component = 'benchmarker'
        configuration = config.configuration
        # jobs already ended and deleted by this process may still be listed
        jobs = [job for job in (self._cluster.jobs.get_jobs(app, component, self._experiment.code, configuration) or [])
                if job not in self._ended_jobs()]
        # all pods to these jobs
        pods = self._cluster.jobs.get_job_pods(app, component, self._experiment.code, configuration) or []
        # status per job
        for job in jobs:
            running = True
            # status per pod
            for p in pods:
                if p not in stored_pods(self._cluster) and not self._cluster.archive.pod_log_exists(p):
                    status = self._cluster.api.get_pod_status(p)
                    self._cluster.logger.debug(f'job-pod {p} has status {status}')
                    if status == 'Succeeded' or status == 'Failed':
                        self._store_finished_job_pod(job, p)
            success = self._cluster.jobs.get_job_status(job)
            self._cluster.logger.debug(f'job {job} has success status {success}')
            if not success:
                # a job in Kubernetes' terminal Failed condition (e.g. backoffLimit 0) never succeeds:
                # it is ended like a finished one, so the run goes on instead of waiting for it forever
                if not self._cluster.jobs.get_job_failed(job):
                    incomplete = True
                    continue
                reason = f"Benchmarking job {job} for {configuration} reached Kubernetes' terminal Failed condition"
                console.info(f"{'Experiment':30s}: {reason}")
                self._experiment.results.record_runtime_failure(reason)
            # status per pod
            for p in pods:
                status = self._cluster.api.get_pod_status(p)
                self._cluster.logger.debug(f'job-pod {p} has status {status}')
                if status == 'Succeeded' or status == 'Failed':
                    self._store_finished_job_pod(job, p)
                    self._cluster.delete_pod(p)
            self._experiment.end_benchmarking(job, config, fetch_batch=end_batch, pending_uploads=end_uploads)
            self._cluster.jobs.delete_job(job)
            self._ended_jobs().add(job)
            config.host.check_volumes()
            ended.append(job)
        return running, incomplete, ended

    def _follow_up_wait(self, current: int, reason: str) -> int:
        """Shorten the next wait of the main loop after a step that needs no cluster change.

        :param current: The next wait as planned so far.
        :param reason: Why, for the debug log.
        :return: The next wait: :data:`FOLLOW_UP_WAIT_SECONDS`, unless
            :data:`MAX_FOLLOW_UP_WAITS_IN_A_ROW` short waits came before.
        """
        if self._follow_up_waits_in_a_row >= MAX_FOLLOW_UP_WAITS_IN_A_ROW:
            return current
        self._cluster.logger.debug(f"next loop pass without waiting: {reason}")
        return min(current, FOLLOW_UP_WAIT_SECONDS)

    def _leaves_sut_running(self, config, stop_after_starting: bool, stop_after_benchmarking: bool) -> bool:
        """Whether this repetition of a configuration ends with its SUT left running.

        Only the last repetition may (``-ks yes``, the default in modes load
        and start); earlier ones stop and restart the SUT like any run, so
        ``-nc`` is honoured. ``-m start`` stops before loading and never
        repeats. A SUT another configuration waits for is stopped instead of
        kept (see :meth:`_waits_for_slot`), so under a cap only the last
        configurations to finish keep theirs.

        :param config: The configuration whose repetition has run all its benchmarks.
        :param stop_after_starting: As in :meth:`work_benchmark_list`.
        :param stop_after_benchmarking: As in :meth:`work_benchmark_list`.
        :return: True to keep the SUT, False to stop it (and start the next repetition, if any).
        :rtype: bool
        """
        if not stop_after_benchmarking:
            return False
        if not stop_after_starting and config.num_experiment_to_apply_done + 1 < config.num_experiment_to_apply:
            return False
        waiting = self._waits_for_slot(config)
        if waiting is not None:
            console.info(f"{config.configuration:30s}: stopped instead of kept, {waiting} waits for its slot")
            self._experiment.workload.setdefault('sut_stopped', {})[config.configuration] = (
                f"stopped instead of kept: {waiting} waited for its slot")
            if stop_after_starting:
                # -m start never repeats: the stop below must not start it again
                config.num_experiment_to_apply_done = config.num_experiment_to_apply - 1
            return False
        return True

    def work_benchmark_list(self, intervals: int = 30, stop_after_starting: bool = False,
                            stop_after_loading: bool = False, stop_after_benchmarking: bool = False) -> None:
        """
        Run typical workflow:

        1) start SUT
        2) start monitoring
        3) start loading (at first scripts (schema or loading via pull), then optionally parallel loading pods)
        4) run benchmarker jobs corresponding to list given via add_benchmark_list()
        5) remove everything when done

        Every pass looks at each configuration once and hands it to the step of
        its phase (:meth:`_work_on_configuration`), then submits the rounds of
        the pass and ends the finished benchmarker jobs.

        If ``self._experiment.max_experiment_minutes`` is set (via ``--experiment-timeout``),
        the elapsed wall-clock time is checked at every iteration; once it is
        reached, the experiment is aborted via :meth:`remove_experiment` and this
        method returns early, regardless of which phase is currently running.

        With ``-ff`` (``experiment.fail_fast``), the checks of :class:`FailFast` run after
        the loading of a configuration, after its benchmarker jobs ended and at the end of
        a repetition, and every pass looks for a test that failed while running; the first
        failure removes the experiment and this method returns early as well.

        :param intervals: Seconds to wait before checking change of status
        :param stop_after_starting: stops after phase 2)
        :param stop_after_loading: stops after phase 3)
        :param stop_after_benchmarking: stops after phase 4) This tells if SUT should not be removed when all
            benchmarking has finished. Set to True if we want to have loaded SUTs for inspection.
        """
        self._note_cluster_monitoring()
        self._store_experiment_dicts()
        intervals_wait = 0
        do = True
        experiment_start_time = datetime.now(timezone.utc).replace(tzinfo=None)
        self._follow_up_waits_in_a_row = 0
        while do:
            self._experiment.wait(intervals_wait)
            if 0 < intervals and intervals_wait < intervals:
                self._follow_up_waits_in_a_row += 1
            else:
                self._follow_up_waits_in_a_row = 0
            pass_started = time.monotonic()
            pass_calls_started = CALL_STATS.snapshot()
            if self._experiment_timed_out(experiment_start_time):
                return
            # a step of this pass may shorten the next wait (see _follow_up_wait())
            loop_pass = LoopPass(intervals, self._sut_pod_counts())
            for config in self._experiment.configurations:
                if not self._work_on_configuration(config, loop_pass, stop_after_starting, stop_after_benchmarking):
                    return
                if self.fail_fast.stopped:
                    return
            # queued after the loop, so that no tenant is looked at again in this pass
            # while the jobs of its released round are not submitted yet
            for config in self._release_tenant_rounds(loop_pass.tenants_ready):
                loop_pass.submissions.append(self._queue_round(config, self._cluster.appname, loop_pass.submit_batch))
                loop_pass.benchmark_submitted = True
            self._run_parallel_steps(loop_pass.submissions, "submitted {} benchmark rounds")
            loop_pass.submit_batch.run(self._experiment.max_parallel_fetches)
            running, incomplete = self._end_jobs_of_pass(loop_pass)
            if self.fail_fast.stopped or self.fail_fast.check_runtime_failures():
                return
            intervals_wait = loop_pass.intervals_wait
            console.info("{:30s}: took {:.1f}s ({})".format(
                "Loop pass", time.monotonic() - pass_started, CALL_STATS.since(pass_calls_started)))
            do = self._loop_goes_on(running, incomplete, loop_pass.benchmark_submitted, stop_after_starting)

    def _note_cluster_monitoring(self) -> None:
        """Note whether a Prometheus server runs in the cluster (``cluster.components.monitor_cluster_exists``)."""
        if self._cluster.components.is_monitoring_healthy():
            self._cluster.components.monitor_cluster_exists = True
            console.info("{:30s}: is running".format("Cluster monitoring"))
        else:
            self._cluster.components.monitor_cluster_exists = False

    def _store_experiment_dicts(self) -> None:
        """Write the experiment dict of every configuration with jobs to the result folder."""
        for config in self._experiment.configurations:
            if config.experiment_dict["loader"] or config.experiment_dict["benchmarker"]:
                filename = f"bexhoma-experiment-dict-{config.configuration}-{self._experiment.code}.json".lower()
                filepath = self._experiment.results.result_filename_local(filename)
                with open(filepath, 'w') as _f:
                    json.dump(config.experiment_dict, _f, indent=2)

    def _experiment_timed_out(self, experiment_start_time: datetime) -> bool:
        """Abort the experiment once ``--experiment-timeout`` is reached.

        :param experiment_start_time: Start of the main loop (naive UTC).
        :return: True if the experiment was aborted and removed.
        """
        if self._experiment.max_experiment_minutes is None:
            return False
        elapsed = datetime.now(timezone.utc).replace(tzinfo=None) - experiment_start_time
        elapsed_minutes = elapsed.total_seconds() / SECONDS_PER_MINUTE
        if elapsed_minutes < self._experiment.max_experiment_minutes:
            return False
        console.warning("{:30s}: exceeded maximum timeout of {} minutes ({:.1f} elapsed) - stopping and removing "
                        "all components".format("Experiment", self._experiment.max_experiment_minutes, elapsed_minutes))
        self._experiment.results.record_runtime_failure(
            f"Experiment ended by --experiment-timeout after {self._experiment.max_experiment_minutes} minutes")
        self._experiment.remove_experiment()
        return True

    def _sut_pod_counts(self) -> dict:
        """Count the running and pending SUT pods of this experiment and of the cluster.

        :return: Counts by ``experiment_running``, ``experiment_pending``, ``cluster_running``, ``cluster_pending``.
        :rtype: dict
        """
        return {
            'experiment_running': len(self._cluster.api.get_pods(
                app=self._experiment.appname, component='sut', experiment=self._experiment.code, status='Running')),
            'experiment_pending': len(self._cluster.api.get_pods(
                app=self._experiment.appname, component='sut', experiment=self._experiment.code, status='Pending')),
            'cluster_running': len(self._cluster.api.get_pods(
                app=self._experiment.appname, component='sut', status='Running')),
            'cluster_pending': len(self._cluster.api.get_pods(
                app=self._experiment.appname, component='sut', status='Pending')),
        }

    @staticmethod
    def _has_rounds_left(config) -> bool:
        """Whether a configuration still has a benchmark round to run in this repetition.

        :param config: The configuration.
        """
        rounds = config.experiment_dict["benchmarker"]
        return bool(rounds) and config.client <= len(rounds)

    def _work_on_configuration(self, config, loop_pass: LoopPass, stop_after_starting: bool,
                               stop_after_benchmarking: bool) -> bool:
        """Do the next step of one configuration in a pass of the main loop.

        By phase: a SUT being removed between repetitions, a SUT not running
        yet (:meth:`_work_on_sut_not_running`), loading not started yet
        (:meth:`_start_loading_when_ready`), loading (:meth:`_print_loading_progress`),
        loaded (:meth:`_work_on_loaded`).

        :param config: The configuration.
        :param loop_pass: State of this pass.
        :param stop_after_starting: As in :meth:`work_benchmark_list`.
        :param stop_after_benchmarking: As in :meth:`work_benchmark_list`.
        :return: False if the experiment was aborted, True otherwise.
        """
        # a SUT stopped between repetitions: wait until it is gone
        if getattr(config, 'sut_removing', False):
            if not self._sut_still_removing(config):
                # gone: start it in the next pass, with fresh pod counts for the caps
                loop_pass.intervals_wait = self._follow_up_wait(
                    loop_pass.intervals_wait, f"{config.configuration} SUT removed")
            return True
        if not config.status.sut_running():
            return self._work_on_sut_not_running(config, loop_pass)
        self._sut_pending_since.pop(config.configuration, None)
        # check if loading is done
        config.loader.check()
        if self._abort_loading_if_needed(config, datetime.now(timezone.utc).replace(tzinfo=None)):
            return False
        self._note_image_pull_waits(config)
        if not config.loading_started and not self._start_loading_when_ready(config):
            return True
        # a load that ended before it ran (start_exec: refused -xld, failed upload) counts
        # as finished, so abort here, before a benchmark starts against an empty database
        if config.loading_failed_fatal and self._abort_loading_if_needed(
                config, datetime.now(timezone.utc).replace(tzinfo=None)):
            return False
        if config.loading_finished and self.fail_fast.after_loading(config):
            return False
        if config.loading_finished and self._has_rounds_left(config) and self._waits_for_monitoring(config):
            return True
        self._store_init_job_pods(config)
        if self._experiment.tenant_per == 'container' and not config.loading_finished:
            self._start_tenant_phase(config)
        if config.loading_finished:
            self._work_on_loaded(config, loop_pass, stop_after_starting, stop_after_benchmarking)
        else:
            self._print_loading_progress(config)
        return True

    def _work_on_sut_not_running(self, config, loop_pass: LoopPass) -> bool:
        """Start the SUT of a configuration, if no cap holds it back.

        :param config: The configuration, whose SUT does not run.
        :param loop_pass: State of this pass; counts the started SUT.
        :return: False if the experiment was aborted, True otherwise.
        """
        if self._abort_loading_if_needed(config, datetime.now(timezone.utc).replace(tzinfo=None)):
            return False
        if config.experiment_done:
            return True
        if config.status.sut_pending():
            console.info(f"{config.configuration:30s}: is pending")
            return not self._abort_if_sut_pending_too_long(config, datetime.now(timezone.utc).replace(tzinfo=None))
        if self._sut_slot_free(config, loop_pass):
            console.info(f"{config.configuration:30s}: will start now")
            self._sut_pending_since.pop(config.configuration, None)
            if not self._start_sut_or_abort(config):
                return False
            loop_pass.count_started_sut(config)
        return True

    def _abort_if_sut_pending_too_long(self, config, now: datetime) -> bool:
        """Abort the experiment when the SUT of a configuration stays pending for ``-spt`` minutes.

        The time counts from the first pass that saw the SUT pending, and anew
        for every start of a SUT (each repetition).

        :param config: The configuration, whose SUT is pending.
        :param now: Current time (UTC, naive).
        :return: True if the experiment was aborted and removed.
        """
        limit = self._experiment.max_sut_pending_minutes
        since = self._sut_pending_since.setdefault(config.configuration, now)
        if limit <= 0 or (now - since).total_seconds() < limit * SECONDS_PER_MINUTE:
            return False
        reason = (f"SUT of {config.configuration} was pending for {limit} minutes (-spt): "
                  f"{self._sut_pending_cause(config)}")
        console.warning(f"{'Experiment':30s}: {reason} - stopping and removing all components")
        self._experiment.results.record_runtime_failure(reason)
        self._experiment.remove_experiment()
        return True

    def _sut_pending_cause(self, config) -> str:
        """Why the SUT pods of a configuration are pending, as far as the cluster says.

        :param config: The configuration.
        """
        causes = []
        for pod in self._cluster.api.get_pods(app=config.appname, component='sut', experiment=config.code,
                                              configuration=config.configuration, status='Pending') or []:
            unschedulable = self._cluster.api.get_pod_unschedulable(pod)
            if unschedulable:
                causes.append(unschedulable[1].strip() or 'Unschedulable')
            else:
                causes += self._cluster.api.get_pod_waiting_reasons(pod)
        return ', '.join(dict.fromkeys(causes)) or 'no reason reported by the cluster'

    def _sut_slot_free(self, config, loop_pass: LoopPass) -> bool:
        """Whether a configuration may start its SUT now: ``-mse``, ``-ms`` and ``max_sut_dbms`` are checked.

        Every cap that holds it back is printed.

        :param config: The configuration.
        :param loop_pass: State of this pass, with the SUT pods counted at its start and started in it.
        """
        pods = loop_pass.pods
        free = True
        if self._experiment.max_sut is not None:
            if pods['experiment_running'] + pods['experiment_pending'] >= self._experiment.max_sut:
                console.info(f"{config.configuration:30s}: has to wait - {pods['experiment_running']} running and "
                             f"{pods['experiment_pending']} pending pods: max is {self._experiment.max_sut} "
                             "pods per experiment")
                free = False
        if self._cluster.max_sut is not None:
            if pods['cluster_running'] + pods['cluster_pending'] >= self._cluster.max_sut:
                console.info(f"{config.configuration:30s}: has to wait - {pods['cluster_running']} running and "
                             f"{pods['cluster_pending']} pending pods: max is {self._cluster.max_sut} pods per cluster")
                free = False
        if config.max_sut_dbms is not None:
            dbms_type = config.docker
            num_running_dbms = len(self._cluster.api.get_pods(
                app=self._experiment.appname, component='sut', dbms=dbms_type, status='Running'))
            num_pending_dbms = len(self._cluster.api.get_pods(
                app=self._experiment.appname, component='sut', dbms=dbms_type, status='Pending'))
            if num_running_dbms + num_pending_dbms + loop_pass.pending_dbms.get(dbms_type, 0) >= config.max_sut_dbms:
                console.info(f"{config.configuration:30s}: has to wait - {num_running_dbms} running and "
                             f"{num_pending_dbms} pending pods of dbms {dbms_type}: "
                             f"max is {config.max_sut_dbms} pods per dbms")
                free = False
        return free

    def _waits_for_monitoring(self, config) -> bool:
        """Start the monitoring of a configuration that needs it and does not have it yet.

        :param config: The configuration.
        :return: True while the configuration waits for its monitoring.
        """
        if not config.monitoring_active or config.status.monitoring_running():
            return False
        console.info(f"{config.configuration:30s}: waits for monitoring")
        if not config.status.monitoring_pending():
            config.lifecycle.start_monitoring()
        return True

    def _waits_for_health(self, config, ready: str = '') -> bool:
        """Whether a running SUT, or one of its workers, has not passed its health check yet.

        :param config: The configuration.
        :param ready: Printed for a healthy running SUT, if given.
        :return: True while the configuration waits for a health check.
        """
        if config.status.sut_running():
            if not config.status.sut_healthy():
                console.info(f"{config.configuration:30s}: waits for health check to succeed")
                return True
            if not config.status.workers_healthy():
                console.info(f"{config.configuration:30s}: waits for health check of workers to succeed")
                return True
            if ready:
                console.info(f"{config.configuration:30s}: {ready}")
        return False

    @staticmethod
    def _delay_prepare(config) -> int:
        """Seconds a started SUT gets before it is loaded or benchmarked (``delay_prepare`` of the DBMS, default 60).

        :param config: The configuration.
        """
        delay = 60
        if 'delay_prepare' in config.dockertemplate:
            # config demands other delay
            delay = config.dockertemplate['delay_prepare']
        return delay

    def _start_loading_when_ready(self, config) -> bool:
        """Start loading a configuration once its monitoring, health checks and delay allow it.

        :param config: The configuration, not loading yet.
        :return: True if loading started (or the tenant is ready for it), False while it waits.
        """
        if self._has_rounds_left(config) and self._waits_for_monitoring(config):
            return False
        if self._waits_for_health(config, ready="is not loaded yet"):
            return False
        now = datetime.now(timezone.utc).replace(tzinfo=None)
        if config.loading_after_time is not None:
            if now < config.loading_after_time:
                console.info("{:30s}: will start loading but not before {}".format(
                    config.configuration, config.loading_after_time.strftime('%Y-%m-%d %H:%M:%S')))
                return False
        else:
            delay = self._delay_prepare(config)
            if delay > 0:
                config.loading_after_time = now + timedelta(seconds=delay)
                console.info("{:30s}: will start loading but not before {} (that is in {} secs)".format(
                    config.configuration, config.loading_after_time.strftime('%Y-%m-%d %H:%M:%S'), delay))
                return False
        if self._experiment.tenant_per == 'container':
            # this container has to wait for others
            config.tenant_ready_to_load = True
        else:
            self._start_loader(config)
        return True

    @staticmethod
    def _start_loader(config) -> None:
        """Run the loading scripts of a configuration and, if it has them, start its loader pods.

        :param config: The configuration.
        """
        if config.loading_active:
            config.loader.start_exec()
            config.loader.start_pod(parallelism=config.num_loading, num_pods=config.num_loading_pods)
        else:
            config.loader.start_exec()

    def _store_init_job_pods(self, config) -> None:
        """Store logs and description of the init job pods of a configuration that ended.

        A failed pod is an attempt the job has retried; a job that failed for
        good ends the experiment (:meth:`_failed_init_job`).

        :param config: The configuration.
        """
        pods = self._cluster.jobs.get_job_pods(app=self._cluster.appname, component='init',
                                               experiment=self._experiment.code, configuration=config.configuration)
        for pod in pods:
            status = self._cluster.api.get_pod_status(pod)
            self._cluster.logger.debug(f"Pod {pod} has status {status}")
            if status in ("Succeeded", "Failed"):
                self._cluster.logger.debug(f"Store logs of starter job pod {pod}")
                self._cluster.archive.store_pod_log(pod_name=pod)
                if not self._cluster.archive.pod_description_exists(pod_name=pod):
                    self._cluster.logger.debug(f"Store description of pod {pod}")
                    self._cluster.archive.store_pod_description(pod_name=pod)

    def _start_tenant_phase(self, config) -> None:
        """Container tenancy: start loading, or indexing, of all tenants once every tenant is ready for it.

        :param config: A tenant whose loading has not finished: loading starts
            unless it has started, otherwise indexing, unless it has started.
        """
        if not config.tenant_started_to_load:
            if all(config_tmp.tenant_ready_to_load for config_tmp in self._experiment.configurations):
                self._start_tenants_loading()
        elif not config.tenant_started_to_index:
            if all(config_tmp.tenant_ready_to_index for config_tmp in self._experiment.configurations):
                self._start_tenants_indexing()

    def _start_tenants_loading(self) -> None:
        """Container tenancy: set the experiment-wide loader counters and start loading all tenants."""
        console.info("#### Starting to load")
        # Initialize experiment-level loader counter to total loading pods
        # across all configurations (count-down to zero). A configuration
        # with several parallel loader entries (experiment_dict['loader'])
        # contributes the sum of all its entries' pod counts, not just the
        # primary entry's num_loading_pods.
        total_loading_pods = sum(
            (sum(
                entry.get('num_pods', entry.get('parallelism', 1))
                for entry in config_tmp.experiment_dict['loader']
            ) if config_tmp.experiment_dict['loader'] else config_tmp.num_loading_pods)
            for config_tmp in self._experiment.configurations
            if config_tmp.loading_active
        )
        app_name = self._cluster.appname
        exp_loader_key = f'{app_name}-loader-podcount-exp-{self._experiment.code}'
        self._cluster.queue.set_pod_counter(queue=exp_loader_key, value=total_loading_pods)
        exp_gen_key = f'{app_name}-generator-podcount-exp-{self._experiment.code}'
        self._cluster.queue.set_pod_counter(queue=exp_gen_key, value=total_loading_pods)
        for config_tmp in self._experiment.configurations:
            config_tmp.tenant_started_to_load = True
            self._start_loader(config_tmp)

    def _start_tenants_indexing(self) -> None:
        """Container tenancy: run the index scripts of all tenants."""
        console.info("#### Starting to index")
        for config_tmp in self._experiment.configurations:
            config_tmp.tenant_started_to_index = True
            try:
                config_tmp.loader.load_data(scripts=config_tmp.indexscript, time_offset=config_tmp.time_loading,
                                            time_start_int=config_tmp.time_loading_start, script_type='index')
            except RuntimeError as exc:
                # no 'index' label will come: the experiment aborts with diagnostics
                reason = f"index scripts could not be uploaded: {exc}"
                console.warning(f"{config_tmp.configuration:30s}: {reason}")
                config_tmp.loader.fail_loading_fatally(reason)

    def _print_loading_progress(self, config) -> None:
        """Print that a configuration is loading, with the parallel loading jobs done if it has several.

        :param config: The configuration.
        """
        progress = ""
        if len(config.experiment_dict['loader']) > 1:
            sut_labels = self._cluster.api.get_pods_labels(
                app=self._cluster.appname, component='sut',
                experiment=self._experiment.code, configuration=config.configuration)
            if len(sut_labels) > 0:
                labels = next(iter(sut_labels.values()))
                num_data_jobs = labels.get('num_data_jobs')
                num_data_jobs_ready = labels.get('num_data_jobs_ready', '0')
                if num_data_jobs:
                    progress = f" ({num_data_jobs_ready}/{num_data_jobs} parallel loading jobs done)"
        console.info(f"{config.configuration:30s}: is loading{progress}")

    def _waits_before_benchmarking(self, config) -> bool:
        """Whether a loaded configuration waits before its first round: a SUT started from a PVC gets ``delay_prepare``.

        :param config: The configuration, loaded.
        :return: True while it waits.
        """
        now = datetime.now(timezone.utc).replace(tzinfo=None)
        if config.loading_after_time is None:
            # we have started from PVC
            delay = self._delay_prepare(config)
            if delay > 0:
                config.loading_after_time = now + timedelta(seconds=delay)
                console.info("{:30s}: will start benchmarking but not before {} (that is in {} secs)".format(
                    config.configuration, config.loading_after_time.strftime('%Y-%m-%d %H:%M:%S'), delay))
                return True
        elif not now >= config.loading_after_time:
            # system might not be ready yet
            console.info("{:30s}: will start benchmarking but not before {}".format(
                config.configuration, config.loading_after_time.strftime('%Y-%m-%d %H:%M:%S')))
            return True
        return False

    def _work_on_loaded(self, config, loop_pass: LoopPass, stop_after_starting: bool,
                        stop_after_benchmarking: bool) -> None:
        """Start the next benchmark round of a loaded configuration, or end its repetition after the last one.

        :param config: The configuration, loaded.
        :param loop_pass: State of this pass; collects the round submissions.
        :param stop_after_starting: As in :meth:`work_benchmark_list`.
        :param stop_after_benchmarking: As in :meth:`work_benchmark_list`.
        """
        if self._waits_for_health(config):
            return
        if self._waits_before_benchmarking(config):
            return
        if self._has_rounds_left(config) and self._waits_for_monitoring(config):
            return
        app = self._cluster.appname
        if self._has_active_jobs(config, loop_pass):
            return
        if self._has_rounds_left(config):
            if self._experiment.tenant_per == 'container':
                # a container tenant starts a round, and its reset, only together
                # with the other tenants: released after this loop
                position = self._next_round_position(config)
                if position is not None:
                    loop_pass.tenants_ready[config.configuration] = position
                return
            # submit all parallel entries in this client round
            loop_pass.submissions.append(self._queue_round(config, app, loop_pass.submit_batch))
            loop_pass.benchmark_submitted = True
        elif not self._leaves_sut_running(config, stop_after_starting, stop_after_benchmarking):
            self._stop_repetition(config)
        else:
            self._keep_sut(config)

    def _has_active_jobs(self, config, loop_pass: LoopPass) -> bool:
        """Whether benchmarker jobs of a configuration are still listed; a round that did not start is skipped.

        Defers benchmark submission and stop_sut() while any jobs exist,
        whether still running or succeeded-but-not-yet-cleaned-up.
        end_benchmarking() runs after the pass (:meth:`_end_jobs_of_pass`);
        stop_sut() must not fire until it has processed all completed jobs
        and deleted them.

        :param config: The configuration.
        :param loop_pass: State of this pass; a skipped round shortens its wait.
        """
        # jobs already ended and deleted by this process may still be listed
        active_jobs = [
            job for job in (self._cluster.jobs.get_jobs(self._cluster.appname, 'benchmarker', self._experiment.code,
                                                        configuration=config.configuration) or [])
            if job not in self._ended_jobs()]
        if not active_jobs:
            return False
        if any(not self._cluster.jobs.get_job_status(j) for j in active_jobs):
            if self._skip_benchmark_round_if_not_started(config, active_jobs,
                                                         datetime.now(timezone.utc).replace(tzinfo=None)):
                loop_pass.intervals_wait = self._follow_up_wait(
                    loop_pass.intervals_wait, f"{config.configuration} round skipped")
                return True
            console.info(f"{config.configuration:30s}: has running benchmarks")
        return True

    def _sut_pods_with_containers(self, config) -> list:
        """The pods of a configuration's SUT, each with the containers of its manifest.

        The pods of the SUT's Deployments, StatefulSets and Jobs, each with
        the containers and init containers of its manifest (``deployment_infos``).

        :param config: The configuration.
        :return: ``(pod, info)`` pairs.
        :rtype: list
        """
        app = self._cluster.appname
        infos = config.deployment_infos
        pods_with_containers = []
        for deployment, info in infos.get('deployment', {}).items():
            for pod in self._cluster.api.get_pods(app, deployment, self._experiment.code, config.configuration):
                pods_with_containers.append((pod, info))
        # a Job's pods carry the component label of a StatefulSet (e.g. CockroachDB's
        # cluster-init job, component=worker): found by the Job's name, they are kept
        # out of the StatefulSet's pods
        job_pods = []
        for info in infos.get('job', {}).values():
            for pod in self._cluster.jobs.get_job_pods(app=app, experiment=self._experiment.code,
                                                       configuration=config.configuration, jobname=info['name']) or []:
                job_pods.append((pod, info))
        job_pod_names = {pod for pod, _ in job_pods}
        for statefulset, info in infos.get('statefulset', {}).items():
            for pod in config.get_worker_pods(component=statefulset):
                if pod not in job_pod_names:
                    pods_with_containers.append((pod, info))
        pods_with_containers.extend(job_pods)
        return pods_with_containers

    def _store_sut_logs(self, config) -> None:
        """Store logs, previous logs, descriptions and restarts of the SUT pods at the end of a repetition.

        :param config: The configuration.
        """
        number = config.num_experiment_to_apply_done+1
        pod_restarts: dict[str, dict] = {}
        # log files the DBMS writes in its container ('logfile' in cluster.config)
        log_files = log_file_paths((getattr(config, 'dockertemplate', None) or {}).get('logfile'))
        # the infos of the SUT's Jobs: their pods are marked in the snapshot
        job_infos = list(config.deployment_infos.get('job', {}).values())
        for pod, info in self._sut_pods_with_containers(config):
            for container in info.get('containers', []) + info.get('init_containers', []):
                self._cluster.archive.store_pod_log(pod, container, number=number)
            if log_files and 'dbms' in info.get('containers', []):
                self._cluster.archive.store_pod_log_files(pod, 'dbms', log_files, number=number)
            # one read of the restart counts for the previous logs, the summary and the snapshot
            # None (unknown) is kept as unknown: "" and {} in the summary and snapshot
            per_container = self._cluster.api.get_pod_restart_counts(pod) or {}
            self._cluster.archive.store_previous_pod_logs(pod, number=number, counts=per_container)
            if not self._cluster.archive.pod_description_exists(pod_name=pod):
                self._cluster.logger.debug(f"Store description of pod {pod}")
                self._cluster.archive.store_pod_description(pod_name=pod, number=number)
            restarts = config.host.get_host_restarts(pod, counts=per_container)
            job = info['name'] if any(info is job_info for job_info in job_infos) else ''
            pod_restarts[pod] = sut_restarts.restart_snapshot_entry(
                restarts, per_container, uid=self._cluster.api.get_pod_uid(pod), job=job)
            summary = sut_restarts.format_restart_summary(restarts, per_container)
            console.info(f"{config.configuration:30s}: had {summary} restarts at worker {pod}")
        restarts_filename = self._experiment.results.result_filename_local(
            f"bexhoma-sut-{config.configuration}-{self._experiment.code}-{number}-restarts.json".lower())
        with open(restarts_filename, 'w') as _f:
            json.dump(pod_restarts, _f, indent=2)

    def _stop_repetition(self, config) -> None:
        """End a repetition of a configuration: store the SUT's logs, stop it, and prepare the next repetition.

        :param config: The configuration, with all rounds of the repetition done.
        """
        if getattr(getattr(self._experiment, 'args', None), 'mode', None) == 'load':
            # load-only: no benchmarker job ever runs, so register the connection,
            # create /results/{code}, upload configs and fetch loading metrics here
            connection = (config.configuration+'-'+str(config.num_experiment_to_apply_done+1)+'-1').lower()
            config.runner.run_pod(JobSpec(connection=connection, configuration=config.configuration), only_prepare=True)
        console.info(f"{config.configuration:30s}: can be stopped")
        self._store_sut_logs(config)
        if self.fail_fast.after_repetition(config):
            return
        config.lifecycle.stop_sut()
        config.num_experiment_to_apply_done = config.num_experiment_to_apply_done + 1
        if config.num_experiment_to_apply_done < config.num_experiment_to_apply:
            # the loop waits for the removal and serves the others meanwhile
            self._prepare_next_repetition(config)
        else:
            config.experiment_done = True

    def _keep_sut(self, config) -> None:
        """End the last repetition of a configuration with its SUT left running, and note how to reach it.

        :param config: The configuration, with all rounds done.
        """
        console.info(f"{config.configuration:30s}: can be stopped, but we leave it running")
        command = config.lifecycle.generate_port_forward()
        if 'sut_service' not in self._experiment.workload:
            self._experiment.workload['sut_service'] = dict()
        self._experiment.workload['sut_service'][config.configuration] = config.get_service_sut(config.configuration)
        console.info(f"{config.configuration:30s}: Ready: {command}")
        if config.client == 1 and config.num_experiment_to_apply_done < config.num_experiment_to_apply:
            client = str(config.client)
            config.client = config.client+1
            if config.num_experiment_to_apply > 1:
                connection = (config.configuration+'-'+str(config.num_experiment_to_apply_done+1)+'-'+client).lower()
            else:
                connection = (config.configuration+'-'+client).lower()
            config.runner.run_pod(JobSpec(connection=connection, configuration=config.configuration, client=client),
                                  only_prepare=True)
            config.num_experiment_to_apply_done = config.num_experiment_to_apply
        config.experiment_done = True

    def _end_jobs_of_pass(self, loop_pass: LoopPass) -> tuple:
        """End the finished benchmarker jobs of all configurations, side by side (:meth:`_end_finished_jobs`).

        :param loop_pass: State of this pass; an ended job shortens its wait.
        :return: ``(running, incomplete)``: a benchmarker job is listed, a job has not succeeded yet.
        :rtype: tuple
        """
        running = False
        incomplete = False
        end_batch = MetricFetchBatch()
        # files of the jobs ended in this pass, uploaded together before end_batch runs
        end_uploads: list = []
        results = self._run_parallel_steps(
            [functools.partial(self._end_finished_jobs, config, end_batch, end_uploads)
             for config in self._experiment.configurations],
            "ended {} benchmarker jobs", count=lambda results: sum(len(ended) for _, _, ended in results))
        for job_running, job_incomplete, ended in results:
            running = running or job_running
            incomplete = incomplete or job_incomplete
            for job in ended:
                # the next round needs nothing from the cluster
                loop_pass.intervals_wait = self._follow_up_wait(loop_pass.intervals_wait, f"{job} job ended")
        self._upload_ended_job_files(end_uploads)
        end_batch.run(self._experiment.max_parallel_fetches)
        for config, (_, _, ended) in zip(self._experiment.configurations, results):
            if ended and self.fail_fast.after_jobs(config, ended):
                break
        return running, incomplete

    def _loop_goes_on(self, running: bool, incomplete: bool, benchmark_submitted: bool,
                      stop_after_starting: bool) -> bool:
        """Whether the main loop needs another pass.

        :param running: A benchmarker job is listed.
        :param incomplete: A benchmarker job has not succeeded yet.
        :param benchmark_submitted: A round was submitted in this pass.
        :param stop_after_starting: As in :meth:`work_benchmark_list`.
        """
        if not running:
            # No benchmarker jobs exist: stop the loop once every configuration
            # has finished all its experiment repetitions.
            return not all(config.experiment_done for config in self._experiment.configurations)
        # A job was submitted this iteration: the Kubernetes API may not yet
        # return it from get_jobs(), so incomplete would be False even though
        # the job is actually running. Force another pass so the new job can be
        # observed before the termination check fires.
        do = benchmark_submitted
        for config in self._experiment.configurations:
            if config.status.sut_pending():
                self._cluster.logger.debug(f"{config.configuration} pending")
                do = True
            if not config.loading_started or not config.loading_finished:
                self._cluster.logger.debug(f"{config.configuration} not loaded")
                do = True
            still_has_benchmarks = self._has_rounds_left(config)
            if still_has_benchmarks:
                self._cluster.logger.debug(f"{config.configuration} still benchmarks to run")
                do = True
            # The stop of a repetition (stop_sut, then the next start) is deferred to
            # the next pass while active jobs exist. When the last job of a
            # repetition was just processed, still_has_benchmarks is False
            # (client counter not yet reset) but another repetition is pending.
            # Keep the loop running so the stop can fire next pass.
            if not stop_after_starting and config.num_experiment_to_apply_done < config.num_experiment_to_apply:
                self._cluster.logger.debug(f"{config.configuration} more repetitions pending: "
                                           f"{config.num_experiment_to_apply_done}/{config.num_experiment_to_apply}")
                do = True
            if stop_after_starting:
                if config.num_experiment_to_apply_done < config.num_experiment_to_apply:
                    self._cluster.logger.debug(f"{config.configuration} still not done: "
                                               f"{config.num_experiment_to_apply_done}/{config.num_experiment_to_apply}")
                    do = True
        if incomplete:
            self._cluster.logger.debug("there are still running benchmark jobs")
            do = True
        return do
