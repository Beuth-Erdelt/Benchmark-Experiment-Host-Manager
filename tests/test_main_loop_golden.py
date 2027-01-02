"""
Golden-master tests for the main loop ``MainLoop.work_benchmark_list()``.

Safety net for splitting the loop into one handler per phase (#959): for a table
of scenarios (caps, tenancy, repetitions, modes, failures), the loop runs against
a simulated cluster in which SUTs start, load and benchmark pass by pass. What
the loop decides must stay the same: the calls it makes on the cluster, the
configurations and the helpers it delegates to (in order, with arguments), what
it prints and logs, and the files it writes. Each scenario is compared with
``tests/snapshots/main_loop/<scenario>.txt``.

The helpers the loop delegates to and that talk to the cluster in depth
(starting a SUT, submitting and ending jobs, the loading abort checks) are
stubs here; they have tests of their own. The loop's own decisions, and the
helpers that only decide (:meth:`_release_tenant_rounds`,
:meth:`_leaves_sut_running`, :meth:`_prepare_next_repetition`, ...), run as
they are.

A deliberate change is accepted by regenerating the snapshots::

    BEXHOMA_UPDATE_SNAPSHOTS=1 python -m pytest tests/test_main_loop_golden.py

and reviewing the diff of ``tests/snapshots/main_loop/``.

Authors: Patrick K. Erdelt
Copyright (C) 2026 Patrick K. Erdelt
SPDX-License-Identifier: AGPL-3.0-or-later
See LICENSE for details.
"""
from __future__ import annotations

import functools
import os
import tempfile
import types
import unittest
from datetime import datetime, timedelta
from unittest import mock

from bexhoma.experiments import base, main_loop
from bexhoma.experiments.base import ExperimentBase
from bexhoma.experiments.main_loop import MainLoop
from bexhoma.experiments.results import ResultStore

SNAPSHOT_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'snapshots', 'main_loop')
UPDATE = os.environ.get('BEXHOMA_UPDATE_SNAPSHOTS') == '1'

#: Start of the simulated clock.
T0 = datetime(2026, 11, 30, 12, 0, 0)
#: A loop that runs longer than this many waits is stuck.
MAX_WAITS = 200


class Simulation:
    """The simulated cluster state, advanced by every wait of the loop."""

    def __init__(self) -> None:
        self.seconds = 0
        self.waits = 0
        self.log: list = []
        self.configs: list = []
        #: SUT pods of other experiments: (dbms, status)
        self.foreign_pods: list = []
        #: job name -> (configuration name, passes left until it succeeds)
        self.jobs: dict = {}
        #: pod name -> restarts of its containers (fail-fast scenarios)
        self.restarts: dict = {}
        self.experiment = None

    def record(self, name: str, *args, **kwargs) -> None:
        parts = [repr(a) for a in args] + [f"{k}={v!r}" for k, v in kwargs.items()]
        self.log.append(f"{name}({', '.join(parts)})")

    def now(self) -> datetime:
        return T0 + timedelta(seconds=self.seconds)

    def advance(self, seconds: int) -> None:
        self.waits += 1
        if self.waits > MAX_WAITS:
            raise RuntimeError('the main loop does not end')
        self.seconds += seconds
        for config in self.configs:
            config.sim_step()
        for job, (name, left) in list(self.jobs.items()):
            self.jobs[job] = (name, left - 1)


class FakeDatetime(datetime):
    """``datetime`` of the loop, on the simulated clock."""

    sim: Simulation = None

    @classmethod
    def now(cls, tz=None):
        moment = cls.sim.now()
        return cls(moment.year, moment.month, moment.day, moment.hour, moment.minute, moment.second, tzinfo=tz)


class RecordingLogger:
    """Logger whose debug lines are part of the record (they name the loop's reasons to go on)."""

    def __init__(self, sim: Simulation) -> None:
        self.sim = sim

    def debug(self, message, *args) -> None:
        self.sim.log.append(f"debug: {message}")

    info = warning = error = debug


class FakeArchive:
    """The log archive of the cluster object (``cluster.archive``), recording its calls."""

    def __init__(self, sim: Simulation) -> None:
        self.sim = sim
        self._described: set = set()

    def store_pod_log(self, pod_name, container='', number=None, previous=False):
        self.sim.record('cluster.archive.store_pod_log', pod_name, container, number=number)

    def pod_description_exists(self, pod_name):
        self.sim.record('cluster.archive.pod_description_exists', pod_name)
        return pod_name in self._described

    def store_pod_description(self, pod_name, number=None):
        self.sim.record('cluster.archive.store_pod_description', pod_name, number=number)
        self._described.add(pod_name)

    def store_previous_pod_logs(self, pod, number=None, counts=None):
        self.sim.record('cluster.archive.store_previous_pod_logs', pod, number=number, counts=counts)


class FakeQueue:
    """The Redis of the cluster object (``cluster.queue``), recording its calls."""

    def __init__(self, sim: Simulation) -> None:
        self.sim = sim

    def set_pod_counter(self, queue, value):
        self.sim.record('cluster.queue.set_pod_counter', queue, value)


class FakeJobs:
    """The jobs of the cluster object (``cluster.jobs``), answered from the simulation."""

    def __init__(self, sim: Simulation) -> None:
        self.sim = sim

    def get_job_pods(self, app='', component='', experiment='', configuration='', client='', jobname=''):
        self.sim.record('cluster.jobs.get_job_pods', app=app, component=component,
                        configuration=configuration, jobname=jobname)
        if component == 'init':
            return [f"{configuration}-init"]
        if jobname:
            return [f"{jobname}-pod"]
        return []

    def get_jobs(self, app='', component='', experiment='', configuration='', client=''):
        self.sim.record('cluster.jobs.get_jobs', app, component, experiment, configuration)
        return [job for job, (name, _) in self.sim.jobs.items() if name == configuration]

    def get_job_status(self, job):
        self.sim.record('cluster.jobs.get_job_status', job)
        return self.sim.jobs[job][1] <= 0


class FakeComponents:
    """The components of the cluster object (``cluster.components``), answered from the simulation."""

    def __init__(self, sim: Simulation, monitoring: bool) -> None:
        self.sim = sim
        self.monitoring = monitoring
        self.monitor_cluster_exists = None

    def is_monitoring_healthy(self):
        self.sim.record('cluster.components.is_monitoring_healthy')
        return self.monitoring


class FakeApi:
    """The reads of the cluster object (``cluster.api``), answered from the simulation."""

    def __init__(self, sim: Simulation) -> None:
        self.sim = sim

    def get_pods(self, app='', component='', experiment='', configuration='', dbms='', status=''):
        self.sim.record('cluster.api.get_pods', app, component, experiment, configuration, dbms=dbms, status=status)
        pods = []
        if component == 'sut':
            for config in self.sim.configs:
                state = config.sim_sut
                if state == 'absent' or (configuration and config.configuration != configuration):
                    continue
                if dbms and config.docker != dbms:
                    continue
                if status and status != {'pending': 'Pending', 'running': 'Running',
                                         'terminating': 'Running'}[state]:
                    continue
                pods.append(f"{config.configuration}-sut")
            if not experiment and not configuration:
                pods += [f"foreign-{i}" for i, (pod_dbms, pod_status) in enumerate(self.sim.foreign_pods)
                         if (not dbms or pod_dbms == dbms) and (not status or pod_status == status)]
        elif configuration:
            config = self.sim.config(configuration)
            if config.sim_sut != 'absent':
                pods.append(f"{configuration}-{component}")
        return pods

    def get_pod_status(self, pod):
        self.sim.record('cluster.api.get_pod_status', pod)
        return 'Succeeded'

    def get_pods_labels(self, app='', component='', experiment='', configuration=''):
        self.sim.record('cluster.api.get_pods_labels', app, component, experiment, configuration)
        return {f"{configuration}-sut": {'num_data_jobs': '2', 'num_data_jobs_ready': '1'}}

    def get_pod_restart_counts(self, pod):
        self.sim.record('cluster.api.get_pod_restart_counts', pod)
        return {'dbms': self.sim.restarts.get(pod, 0)}

    def get_pod_uid(self, pod):
        self.sim.record('cluster.api.get_pod_uid', pod)
        return f"uid-{pod}"


class FakeCluster:
    """The cluster calls of the loop, answered from the simulation."""

    def __init__(self, sim: Simulation, max_sut=None, monitoring=True) -> None:
        self.sim = sim
        self.monitoring = monitoring
        self.appname = 'bexhoma'
        self.max_sut = max_sut
        self.logger = RecordingLogger(sim)
        self.archive = FakeArchive(sim)
        self.queue = FakeQueue(sim)
        self.jobs = FakeJobs(sim)
        self.components = FakeComponents(sim, monitoring)
        self.api = FakeApi(sim)

    def wait(self, sec, silent=False):
        self.sim.record('cluster.wait', sec)
        self.sim.advance(sec)

class Recorder:
    """An object whose every method call is recorded and answered by ``answers``."""

    def __init__(self, sim: Simulation, prefix: str, **answers) -> None:
        self._sim = sim
        self._prefix = prefix
        self._answers = answers

    def __getattr__(self, name):
        if name.startswith('_'):
            raise AttributeError(name)

        def call(*args, **kwargs):
            self._sim.record(f"{self._prefix}.{name}", *args, **kwargs)
            answer = self._answers.get(name)
            return answer(*args, **kwargs) if callable(answer) else answer
        return call


class FakeConfig:
    """A configuration whose SUT, monitoring and loading follow the simulation."""

    def __init__(self, sim: Simulation, name: str, rounds=(1,), loaders=1, docker='PostgreSQL',
                 monitoring=True, loading_active=True, delay=None, repetitions=1, max_sut_dbms=None,
                 pending_passes=1, unhealthy_passes=0, unhealthy_worker_passes=0, load_passes=2, job_passes=2,
                 load_fails=False, from_pvc=False, removal_passes=1, unhealthy_after_load=0,
                 index_fails=False, monitoring_lost_after=None, restart_after_round=None,
                 loading_failed=None) -> None:
        self.sim = sim
        self.configuration = name
        self.docker = docker
        benchmarker = [[{'name': 'bench', 'benchmarker': 'b', 'template': 't', 'parallelism': p,
                         'num_pods': p, 'parameters': {}}] for p in rounds]
        self.experiment_dict = {'loader': [{'name': f"load{i}", 'num_pods': 1} for i in range(loaders)],
                                'benchmarker': benchmarker}
        self.client = 1
        self.monitoring_active = monitoring
        self.loading_active = loading_active
        self.dockertemplate = {} if delay is None else {'delay_prepare': delay}
        self.num_experiment_to_apply = repetitions
        self.num_experiment_to_apply_done = 0
        self.max_sut_dbms = max_sut_dbms
        self.num_loading = 2
        self.num_loading_pods = 1
        self.indexscript = ['index.sql']
        self.time_loading = 0
        self.time_loading_start = 0
        self.deployment_infos = {'deployment': {'sut': {'containers': ['dbms'], 'init_containers': []}},
                                 'statefulset': {'worker': {'containers': ['dbms']}},
                                 'job': {'init': {'name': f"{name}-init-job", 'containers': ['init']}}}
        self.experiment_done = False
        self._reset_loading()
        # simulation
        self.sim_sut = 'absent'
        self.sim_monitoring = 'absent'
        self.sim_pending_passes = pending_passes
        self.sim_unhealthy = unhealthy_passes
        self.sim_unhealthy_workers = unhealthy_worker_passes
        self.sim_load_passes = load_passes
        self.sim_job_passes = job_passes
        self.sim_load_fails = load_fails
        self.sim_from_pvc = from_pvc
        self.sim_removal_passes = removal_passes
        self.sim_removal_left = 0
        self.sim_unhealthy_after_load = unhealthy_after_load
        self.sim_index_fails = index_fails
        #: monitoring disappears once, when round ``monitoring_lost_after`` has been submitted
        self.sim_monitoring_lost_after = monitoring_lost_after
        self.sim_left = 0
        #: the SUT container restarts when the job of this round ends (fail-fast scenarios)
        self.sim_restart_after_round = restart_after_round
        #: reason of a load that finishes but counts as failed (fail-fast scenarios)
        self.sim_loading_failed = loading_failed
        self.loading_failed = []
        self.status = Recorder(sim, f"{name}.status",
                               sut_running=lambda: self.sim_sut in ('running', 'terminating'),
                               sut_pending=lambda: self.sim_sut == 'pending',
                               sut_exists=lambda: self.sim_sut != 'absent',
                               sut_healthy=lambda: self.sim_unhealthy <= 0,
                               workers_healthy=lambda: self.sim_unhealthy_workers <= 0,
                               monitoring_running=lambda: self.sim_monitoring == 'running',
                               monitoring_pending=lambda: self.sim_monitoring == 'pending')
        self.loader = Recorder(sim, f"{name}.loader", check=self._check, start_exec=self._start_exec,
                               load_data=self._load_data, fail_loading_fatally=self._fail_loading)
        self.lifecycle = Recorder(sim, f"{name}.lifecycle", start_monitoring=self._start_monitoring,
                                  stop_sut=self._stop_sut, generate_port_forward=f"kubectl port-forward {name}")
        self.runner = Recorder(sim, f"{name}.runner")
        self.host = Recorder(sim, f"{name}.host", get_host_restarts=lambda pod, counts=None: '0')
        sim.configs.append(self)

    def _reset_loading(self) -> None:
        self.loading_started = False
        self.loading_finished = False
        self.loading_failed_fatal = False
        self.loading_after_time = None
        self.tenant_ready_to_load = False
        self.tenant_started_to_load = False
        self.tenant_ready_to_index = False
        self.tenant_started_to_index = False

    def sim_step(self) -> None:
        if self.sim_sut == 'pending':
            self.sim_pending_passes -= 1
            if self.sim_pending_passes < 0:
                self.sim_sut = 'running'
        elif self.sim_sut == 'running':
            self.sim_unhealthy -= 1
            if self.sim_unhealthy < 0:
                self.sim_unhealthy_workers -= 1
        elif self.sim_sut == 'terminating':
            self.sim_removal_left -= 1
            if self.sim_removal_left <= 0:
                self.sim_sut = 'absent'
        if self.sim_monitoring == 'pending':
            self.sim_monitoring = 'running'
        if (self.sim_monitoring_lost_after is not None and self.client > self.sim_monitoring_lost_after
                and self.sim_monitoring == 'running'):
            self.sim_monitoring = 'absent'
            self.sim_monitoring_lost_after = None
        if self.loading_started:
            self.sim_left -= 1

    def sim_start_sut(self) -> None:
        self.sim_sut = 'pending'
        self.sim_pending_passes = max(self.sim_pending_passes, 0)
        if self.sim_from_pvc:
            self.loading_started = True
            self.loading_finished = True

    def _check(self) -> None:
        if not self.loading_started or self.loading_finished or self.sim_left > 0:
            return
        container = self.sim.experiment.tenant_per == 'container'
        if container and not self.tenant_started_to_index:
            self.tenant_ready_to_index = True
            return
        self.loading_finished = True
        if self.sim_loading_failed:
            self.loading_failed = [self.sim_loading_failed]
        self.sim_unhealthy = self.sim_unhealthy_after_load
        self.sim_unhealthy_workers = self.sim_unhealthy_after_load

    def _start_exec(self) -> None:
        self.loading_started = True
        self.sim_left = self.sim_load_passes
        if self.sim_load_fails:
            self.loading_finished = True
            self.loading_failed_fatal = True

    def _load_data(self, **kwargs) -> None:
        if self.sim_index_fails:
            raise RuntimeError('upload failed')
        self.sim_left = 1

    def _fail_loading(self, reason) -> None:
        self.loading_finished = True
        self.loading_failed_fatal = reason

    def _start_monitoring(self) -> None:
        self.sim_monitoring = 'pending'

    def _stop_sut(self) -> None:
        self.sim_sut = 'terminating'
        self.sim_removal_left = self.sim_removal_passes
        self.sim_monitoring = 'absent'

    def get_worker_pods(self, component=''):
        self.sim.record(f"{self.configuration}.get_worker_pods", component=component)
        return [f"{self.configuration}-worker-0", f"{self.configuration}-init-job-pod"]

    def get_service_sut(self, configuration):
        self.sim.record(f"{self.configuration}.get_service_sut", configuration)
        return f"bexhoma-sut-{configuration}"

    def reset_sut(self) -> None:
        self.sim.record(f"{self.configuration}.reset_sut")
        self.client = 1
        self._reset_loading()
        self.sim_unhealthy = 0
        self.sim_unhealthy_workers = 0


def make_experiment(sim: Simulation, folder: str, configs: list, max_sut=None, cluster_max_sut=None,
                    tenant_per='', mode='run', timeout=None, start_fails=(), cluster_monitoring=True,
                    abort_at_wait=None, skip_rounds=0, fail_fast=False) -> ExperimentBase:
    """An experiment whose helpers that talk to the cluster in depth are stubs."""
    e = ExperimentBase.__new__(ExperimentBase)
    e.results = ResultStore(e)
    e.main_loop = MainLoop(e)
    sim.experiment = e
    e.cluster = FakeCluster(sim, cluster_max_sut, cluster_monitoring)
    skipped = []
    e.code = '42'
    e.appname = 'bexhoma'
    e.configurations = configs
    e.max_sut = max_sut
    e.tenant_per = tenant_per
    e.max_experiment_minutes = timeout
    e.max_sut_pending_minutes = 0
    e.client = 0
    e.workload = {}
    e.args = types.SimpleNamespace(mode=mode)
    e.max_parallel_steps = 1
    e.max_parallel_fetches = 1
    e.fail_fast = fail_fast
    e.keep_sut = False
    e.benchmarks = []
    e.evaluator = types.SimpleNamespace(live_checks=lambda job: [])
    e.results.result_filename_local = lambda name: os.path.join(folder, name)

    def start_sut(config):
        sim.record('_start_sut_or_abort', config.configuration)
        if config.configuration in start_fails:
            return False
        config.sim_start_sut()
        return True

    def abort_loading(config, now):
        sim.record('_abort_loading_if_needed', config.configuration, now.isoformat())
        return bool(config.loading_failed_fatal) or (abort_at_wait is not None and sim.waits >= abort_at_wait)

    def submit(config, name, parallelism):
        sim.record('submit', name, parallelism)
        sim.jobs[name] = (config.configuration, config.sim_job_passes)

    def queue_round(config, app, batch):
        sim.record('_queue_round', config.configuration, app, config.client)
        name = f"{config.configuration}-{config.num_experiment_to_apply_done + 1}-{config.client}"
        parallelism = config.experiment_dict['benchmarker'][config.client - 1][0]['parallelism']
        config.client += 1
        return functools.partial(submit, config, name, parallelism)

    def end_jobs(config, end_batch, end_uploads):
        sim.record('_end_finished_jobs', config.configuration)
        jobs = [job for job, (name, _) in sim.jobs.items() if name == config.configuration]
        ended = [job for job in jobs if sim.jobs[job][1] <= 0]
        for job in ended:
            del sim.jobs[job]
            e.main_loop._ended_jobs().add(job)
            if config.sim_restart_after_round is not None and job.endswith(f"-{config.sim_restart_after_round}"):
                sim.restarts[f"{config.configuration}-sut"] = 1
        return bool(jobs), len(ended) < len(jobs), ended

    e.main_loop._start_sut_or_abort = start_sut
    e.main_loop._abort_loading_if_needed = abort_loading
    e.main_loop._note_image_pull_waits = lambda config: sim.record('_note_image_pull_waits', config.configuration)
    e.main_loop._queue_round = queue_round
    e.main_loop._end_finished_jobs = end_jobs
    def skip_round(config, jobs, now):
        sim.record('_skip_benchmark_round_if_not_started', config.configuration, jobs)
        if len(skipped) < skip_rounds:
            skipped.append(jobs)
            return True
        return False
    e.main_loop._skip_benchmark_round_if_not_started = skip_round
    e.main_loop._upload_ended_job_files = lambda uploads: sim.record('_upload_ended_job_files', len(uploads))
    e.results.record_runtime_failure = lambda message: sim.record('_record_runtime_failure', message)
    e.remove_experiment = lambda: sim.record('remove_experiment')
    return e


class FakeBatch:
    """A metric fetch batch without fetches."""

    def run(self, max_parallel=1) -> None:
        pass


def cfg(sim, name, **kwargs) -> FakeConfig:
    return FakeConfig(sim, name, **kwargs)


#: name -> (configurations, experiment options, work_benchmark_list options)
SCENARIOS = {
    'one-config-two-rounds': (
        lambda sim: [cfg(sim, 'pg-1', rounds=(1, 2))], {}, {}),
    'no-delay-no-monitoring-exec-only': (
        lambda sim: [cfg(sim, 'pg-1', delay=0, monitoring=False, loading_active=False)], {}, {}),
    'experiment-cap': (
        lambda sim: [cfg(sim, 'pg-1'), cfg(sim, 'pg-2')], {'max_sut': 1}, {}),
    'cluster-and-dbms-caps': (
        lambda sim: [cfg(sim, 'pg-1', max_sut_dbms=1), cfg(sim, 'pg-2', max_sut_dbms=1),
                     cfg(sim, 'my-1', docker='MySQL')],
        {'cluster_max_sut': 3, 'foreign': [('MySQL', 'Running')]}, {}),
    'repetitions': (
        lambda sim: [cfg(sim, 'pg-1', rounds=(1, 2), repetitions=2, removal_passes=2)], {}, {}),
    'tenant-container': (
        lambda sim: [cfg(sim, 'pg-1', rounds=(1, 2), load_passes=1), cfg(sim, 'pg-2', rounds=(1, 2), load_passes=3,
                                                                             job_passes=4)],
        {'tenant_per': 'container'}, {}),
    'tenant-container-index-fails': (
        lambda sim: [cfg(sim, 'pg-1', rounds=(1,), index_fails=True),
                     cfg(sim, 'pg-2', rounds=(1,), loading_active=False)],
        {'tenant_per': 'container'}, {}),
    'mode-start': (
        lambda sim: [cfg(sim, 'pg-1', rounds=()), cfg(sim, 'pg-2', rounds=())], {'mode': 'start'},
        {'stop_after_starting': True, 'stop_after_loading': True, 'stop_after_benchmarking': True}),
    'mode-load-keep': (
        lambda sim: [cfg(sim, 'pg-1', rounds=(), repetitions=2)], {'mode': 'load'},
        {'stop_after_loading': True, 'stop_after_benchmarking': True}),
    'mode-load-stop': (
        lambda sim: [cfg(sim, 'pg-1', rounds=())], {'mode': 'load'}, {'stop_after_loading': True}),
    'keep-but-another-waits': (
        lambda sim: [cfg(sim, 'pg-1'), cfg(sim, 'pg-2')], {'max_sut': 1}, {'stop_after_benchmarking': True}),
    'load-fails': (
        lambda sim: [cfg(sim, 'pg-1', delay=0, load_fails=True)], {}, {}),
    'experiment-timeout': (
        lambda sim: [cfg(sim, 'pg-1', load_passes=20)], {'timeout': 3}, {}),
    'start-fails': (
        lambda sim: [cfg(sim, 'pg-1')], {'start_fails': ('pg-1',)}, {}),
    'unhealthy-parallel-loaders': (
        lambda sim: [cfg(sim, 'pg-1', loaders=2, unhealthy_passes=1, unhealthy_worker_passes=1, pending_passes=2)],
        {}, {}),
    'unhealthy-without-monitoring': (
        lambda sim: [cfg(sim, 'pg-1', monitoring=False, unhealthy_passes=1, unhealthy_after_load=1)], {}, {}),
    'from-pvc': (
        lambda sim: [cfg(sim, 'pg-1', from_pvc=True, delay=0), cfg(sim, 'pg-2', from_pvc=True)], {}, {}),
    'exec-only-delayed-without-cluster-monitoring': (
        lambda sim: [cfg(sim, 'pg-1', loading_active=False)], {'cluster_monitoring': False}, {}),
    'loading-abort-while-pending': (
        lambda sim: [cfg(sim, 'pg-1', pending_passes=3)], {'abort_at_wait': 1}, {}),
    'loading-abort-while-running': (
        lambda sim: [cfg(sim, 'pg-1', load_passes=5)], {'abort_at_wait': 4}, {}),
    'pending-while-another-benchmarks': (
        lambda sim: [cfg(sim, 'pg-1', delay=0, job_passes=3), cfg(sim, 'pg-2', pending_passes=8)], {}, {}),
    'round-skipped': (
        lambda sim: [cfg(sim, 'pg-1', rounds=(1, 1), job_passes=3)], {'skip_rounds': 1}, {}),
    # #1046: the loop waits for monitoring while rounds are left (it is restarted before round 2),
    # but not after the last round, before the SUT stops
    'monitoring-lost-between-rounds': (
        lambda sim: [cfg(sim, 'pg-1', rounds=(1, 2), monitoring_lost_after=1)], {}, {}),
    'monitoring-lost-after-last-round': (
        lambda sim: [cfg(sim, 'pg-1', rounds=(1, 2), monitoring_lost_after=2)], {}, {}),
    'long-jobs': (
        lambda sim: [cfg(sim, 'pg-1', rounds=(3,), job_passes=4, monitoring=False)], {}, {'intervals': 10}),
    # #1091: -ff checks after loading, after jobs ended and at the end of a repetition; nothing fails
    'fail-fast-clean': (
        lambda sim: [cfg(sim, 'pg-1', rounds=(1, 2), repetitions=2)], {'fail_fast': True}, {}),
    # the SUT restarts in round 1: stopped after it, round 2 is never submitted
    'fail-fast-restart-after-round-1': (
        lambda sim: [cfg(sim, 'pg-1', rounds=(1, 2), restart_after_round=1)], {'fail_fast': True}, {}),
    # a load that finished but failed (e.g. a SUT restart during loading) stops all configurations;
    # pg-2 has not started loading: its SUT has no logs to store yet
    'fail-fast-loading-failed': (
        lambda sim: [cfg(sim, 'pg-1', loading_failed='SUT restarted 1 time during loading'),
                     cfg(sim, 'pg-2', pending_passes=3)], {'fail_fast': True}, {}),
    # without -ff the same restart only fails the summary test: all rounds run
    'restart-after-round-1-without-fail-fast': (
        lambda sim: [cfg(sim, 'pg-1', rounds=(1, 2), restart_after_round=1)], {}, {}),
}


def run_scenario(name: str) -> str:
    """Run one scenario and return its record."""
    make_configs, options, loop_options = SCENARIOS[name]
    options = dict(options)
    sim = Simulation()
    sim.foreign_pods = options.pop('foreign', [])
    FakeDatetime.sim = sim
    configs = make_configs(sim)
    with tempfile.TemporaryDirectory() as folder:
        e = make_experiment(sim, folder, configs, **options)

        def printed(*args, **kwargs):
            sim.log.append('print: ' + ' '.join(str(a) for a in args))
        call_stats = mock.Mock(snapshot=mock.Mock(return_value=None), since=mock.Mock(return_value='calls'))
        with mock.patch.object(base, 'datetime', FakeDatetime), \
                mock.patch.object(main_loop, 'datetime', FakeDatetime), \
                mock.patch.object(main_loop, 'time', types.SimpleNamespace(monotonic=lambda: 0.0)), \
                mock.patch.object(main_loop, 'CALL_STATS', call_stats), \
                mock.patch.object(main_loop, 'MetricFetchBatch', FakeBatch), \
                mock.patch('builtins.print', printed):
            e.main_loop.work_benchmark_list(**loop_options)
        lines = list(sim.log)
        lines.append('--- end')
        for config in configs:
            lines.append(f"{config.configuration}: client={config.client} done={config.num_experiment_to_apply_done}"
                         f" experiment_done={config.experiment_done} loading_started={config.loading_started}"
                         f" loading_finished={config.loading_finished}"
                         f" sut={config.sim_sut}")
        lines.append(f"experiment: client={e.client} workload={e.workload}"
                     f" monitor_cluster_exists={e.cluster.components.monitor_cluster_exists} waits={sim.waits}")
        for filename in sorted(os.listdir(folder)):
            with open(os.path.join(folder, filename)) as file:
                lines.append(f"--- file {filename}")
                lines.append(file.read())
    return '\n'.join(lines) + '\n'


class MainLoopGoldenTest(unittest.TestCase):
    """The decisions of the main loop stay the same."""

    def test_scenarios(self) -> None:
        for name in SCENARIOS:
            with self.subTest(scenario=name):
                record = run_scenario(name)
                path = os.path.join(SNAPSHOT_DIR, f"{name}.txt")
                if UPDATE:
                    os.makedirs(SNAPSHOT_DIR, exist_ok=True)
                    with open(path, 'w', newline='\n') as file:
                        file.write(record)
                    continue
                self.assertTrue(os.path.isfile(path), f'no snapshot {path}; create it with BEXHOMA_UPDATE_SNAPSHOTS=1')
                with open(path) as file:
                    self.assertEqual(record, file.read())

    def test_every_scenario_ends(self) -> None:
        """No scenario ends by the guard against a loop that never ends."""
        for name in SCENARIOS:
            with self.subTest(scenario=name):
                self.assertIn('--- end', run_scenario(name))


if __name__ == '__main__':
    unittest.main()
