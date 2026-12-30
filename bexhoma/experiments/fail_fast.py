"""
Fail-fast mode (``-ff``, #1091): stop the whole experiment as soon as a test fails.

The checks of :mod:`bexhoma.live_checks` run when they apply: after the
loading of a configuration, after each of its benchmarker jobs, and at the
end of each repetition. Every pass also looks for a test that failed while
the experiment ran (``results.record_runtime_failure``, e.g. a job in
Kubernetes' terminal Failed condition). The first failure stops the
experiment: it is recorded as a failed test, the logs and descriptions
of the pods still there are stored (loading and benchmarker pods, also
running ones; the SUT pods with their restart snapshot), every component
is removed and the loop ends; the experiment then shows its summary as
usual, with the test ``Workflow as planned`` skipped. With ``-ks`` the SUT
stays for inspection; only the loading and benchmarker jobs are removed.

Only failures stop the experiment; warnings and skipped tests do not.
Without ``-ff`` nothing is checked.

Authors: Patrick K. Erdelt
Copyright (C) 2026 Patrick K. Erdelt
SPDX-License-Identifier: AGPL-3.0-or-later
See LICENSE for details.
"""
from __future__ import annotations

from typing import Optional, Sequence, TYPE_CHECKING

from bexhoma import console, live_checks
from bexhoma.loading_checks import check_benchmarker_pods, check_loader_pods

if TYPE_CHECKING:
    from bexhoma.configurations.base import SutConfiguration
    from .base import ExperimentBase
    from .main_loop import MainLoop

__all__ = ["FailFast", "STOPPED_EARLY"]

#: Start of the label of the failed test that records the stop (``Stopped early after ... (-ff): ...``).
STOPPED_EARLY = "Stopped early"


class FailFast:
    """The checks of ``-ff`` and the stop of the experiment when one fails.

    :param experiment: The experiment; ``experiment.fail_fast`` switches the checks on.
    :param main_loop: The main loop, which lists the SUT pods of a configuration.
    """

    def __init__(self, experiment: ExperimentBase, main_loop: MainLoop) -> None:
        self._experiment = experiment
        self._main_loop = main_loop
        #: Why the experiment was stopped; ``None`` while it runs.
        self.stopped: Optional[str] = None
        # (configuration, repetition) whose loading was checked
        self._loading_checked: set = set()
        # (configuration, repetition) -> pod -> UID, read after loading
        self._pod_uids: dict = {}
        # failed runtime tests already looked at (the in-memory list starts empty in every process)
        self._runtime_failures_seen = 0

    @property
    def enabled(self) -> bool:
        """Whether ``-ff`` is set."""
        return bool(getattr(self._experiment, 'fail_fast', False))

    @property
    def _cluster(self):
        """The cluster object of the experiment."""
        return self._experiment.cluster

    @staticmethod
    def _repetition(config: SutConfiguration) -> int:
        """The number of the running repetition of a configuration, counted from 1."""
        return config.num_experiment_to_apply_done + 1

    def stop(self, reasons: list[str], checkpoint: str = '', configuration: str = '',
             sut_logs_stored: Optional[SutConfiguration] = None) -> bool:
        """Stop the experiment if a check failed.

        :param reasons: Labels of the failed checks; empty: nothing failed.
        :param checkpoint: When the checks ran, e.g. ``loading``.
        :param configuration: The configuration the checks were about.
        :param sut_logs_stored: A configuration whose SUT logs were stored just before.
        :return: True if the experiment was stopped.
        """
        if not reasons or not self.enabled or self.stopped:
            return False
        where = f" after {checkpoint} of {configuration}" if checkpoint else ''
        reason = f"{STOPPED_EARLY}{where} (-ff): {'; '.join(reasons)}"
        keep_sut = bool(getattr(self._experiment, 'keep_sut', False))
        console.info(f"{'Experiment':30s}: {reason}; storing logs and removing "
                     + ("the loading and benchmarker jobs, the SUTs are kept (-ks)" if keep_sut else "all components"))
        self.stopped = reason
        self._experiment.results.record_runtime_failure(reason)
        self._store_evidence(sut_logs_stored)
        if keep_sut:
            self._experiment.stop_benchmarker()
            self._experiment.stop_loading()
            for config in self._experiment.configurations:
                if self._sut_running(config):
                    command = config.lifecycle.generate_port_forward()
                    console.info(f"{config.configuration:30s}: kept for inspection: {command}")
        else:
            self._experiment.remove_experiment()
        return True

    @staticmethod
    def _sut_running(config: SutConfiguration) -> bool:
        """Whether the SUT of a configuration runs; ``False`` if that cannot be read."""
        try:
            return bool(config.status.sut_running())
        except Exception:  # noqa: BLE001 - the stop goes on without this SUT
            return False

    def _store_evidence(self, sut_logs_stored: Optional[SutConfiguration] = None) -> None:
        """Store what the summary needs before the pods are removed.

        Benchmarker jobs that succeeded but were not ended yet (in the pass of
        the stop) are ended as usual, with their results and metrics. Then the
        logs and descriptions of every loading and benchmarker pod, also of
        running ones (their logs end where the stop cut them), and the logs,
        previous logs, descriptions and restart snapshot of each running SUT
        whose loading has started, as at the end of a repetition (a SUT that
        is still starting has no logs yet; trying would only fail the test
        ``Pod log stored``). A failure is printed and the next
        step goes on: the experiment is removed in any case.

        :param sut_logs_stored: A configuration whose SUT logs were stored just before (end of a repetition).
        """
        cluster = self._cluster
        experiment = self._experiment
        try:
            from .main_loop import LoopPass
            self._main_loop._end_jobs_of_pass(LoopPass(0, {}))
        except Exception as exc:  # noqa: BLE001
            console.warning(f"{'Experiment':30s}: WARNING - finished benchmarker jobs not ended: {exc}")
        for component in ('loading', 'benchmarker'):
            try:
                pods = cluster.jobs.get_job_pods(cluster.appname, component, experiment.code, '') or []
            except Exception as exc:  # noqa: BLE001
                console.warning(f"{'Experiment':30s}: WARNING - {component} pods not listed: {exc}")
                continue
            for pod in pods:
                try:
                    self._main_loop._store_finished_job_pod(component, pod)
                except Exception as exc:  # noqa: BLE001
                    console.warning(f"{'Experiment':30s}: WARNING - logs of {pod} not stored: {exc}")
        for config in experiment.configurations:
            if (config is sut_logs_stored or not getattr(config, 'loading_started', False)
                    or not self._sut_running(config)):
                continue
            try:
                self._main_loop._store_sut_logs(config)
            except Exception as exc:  # noqa: BLE001
                console.warning(f"{config.configuration:30s}: WARNING - SUT logs not stored: {exc}")

    def check_runtime_failures(self) -> bool:
        """Stop the experiment if a test failed while it ran since the last pass.

        Only the failures of this process count: those of an earlier process
        (a resumed experiment) are in the result folder, not in memory.

        :return: True if the experiment was stopped.
        """
        if not self.enabled or self.stopped:
            return False
        # what the cluster layer gave up on (e.g. a pod log not stored) fails a test of the summary as well
        self._experiment.results.record_runtime_gaps()
        failures = [label for passed, label in getattr(self._experiment, '_runtime_test_results', [])
                    if passed is False]
        new = failures[self._runtime_failures_seen:]
        self._runtime_failures_seen = len(failures)
        return self.stop(new)

    def after_loading(self, config: SutConfiguration) -> bool:
        """Run the checks of a finished load, once per repetition of a configuration.

        Loading failures, loading scripts with errors or not run, and failed
        loader pods; then the UIDs of the SUT pods are kept for
        :meth:`after_jobs` and :meth:`after_repetition`.

        :param config: The configuration, whose loading has finished.
        :return: True if the experiment was stopped.
        """
        key = (config.configuration, self._repetition(config))
        if not self.enabled or self.stopped or key in self._loading_checked:
            return False
        self._loading_checked.add(key)
        experiment = self._experiment
        path, appname, code = getattr(experiment, 'path', ''), self._cluster.appname, experiment.code
        connection = {
            'name': config.configuration,
            'configuration': config.configuration,
            'loading_failed': list(getattr(config, 'loading_failed', [])),
            'storage_reused': getattr(config, 'storage_reused', False),
            'loading_inherited': getattr(config, 'loading_inherited', False),
            'loading_deactivated': bool(getattr(config, 'loading_deactivated', False)),
            'loading_expected': list(getattr(config, 'loading_expected', [])),
        }
        reasons = []
        failed = live_checks.loading_failures([connection])
        if failed:
            reasons.append(live_checks.loading_failures_label(failed))
        errors = live_checks.init_script_errors(path, appname, [config.configuration])
        not_run = live_checks.init_scripts_not_run(path, appname, [connection])
        if errors or not_run:
            reasons.append(live_checks.init_scripts_label(errors, not_run, {}))
        failed = live_checks.failed_pods(check_loader_pods(path, appname, code, [config.configuration]))
        if failed:
            reasons.append(live_checks.failed_pods_label(live_checks.LOADER_PODS, failed))
        if self.stop(reasons, 'loading', config.configuration):
            return True
        self._pod_uids[key] = {pod: uid for pod, uid in self._sut_pod_uids(config).items() if uid}
        return False

    def after_jobs(self, config: SutConfiguration, jobs: Sequence = ()) -> bool:
        """Run the checks of a configuration after benchmarker jobs of it ended.

        Failed benchmarker pods, the checks of the benchmark of each job
        (:meth:`bexhoma.evaluators.base.EvaluatorBase.live_checks`, e.g. a pod
        without a result), restarts of SUT containers, and SUT pods replaced
        since loading.

        :param config: The configuration.
        :param jobs: Names of the jobs that ended.
        :return: True if the experiment was stopped.
        """
        if not self.enabled or self.stopped:
            return False
        experiment = self._experiment
        failed = live_checks.failed_pods(check_benchmarker_pods(
            getattr(experiment, 'path', ''), self._cluster.appname, experiment.code, [config.configuration]))
        reasons = [live_checks.failed_pods_label(live_checks.BENCHMARKER_PODS, failed)] if failed else []
        for job in jobs:
            reasons += experiment._evaluator_of_job(job).live_checks(job)
        reasons += self._sut_reasons(config)
        return self.stop(reasons, 'a benchmark round', config.configuration)

    def after_repetition(self, config: SutConfiguration) -> bool:
        """Run the SUT checks at the end of a repetition, after its logs were stored and before its SUT is stopped.

        :param config: The configuration, with all rounds of the repetition done.
        :return: True if the experiment was stopped.
        """
        if not self.enabled or self.stopped:
            return False
        return self.stop(self._sut_reasons(config), f'repetition {self._repetition(config)}', config.configuration,
                         sut_logs_stored=config)

    def _sut_pods(self, config: SutConfiguration) -> list:
        """The pods of a configuration's SUT that stay (not those of its Jobs)."""
        job_infos = list(config.deployment_infos.get('job', {}).values())
        return [pod for pod, info in self._main_loop._sut_pods_with_containers(config)
                if not any(info is job_info for job_info in job_infos)]

    def _sut_pod_uids(self, config: SutConfiguration) -> dict:
        """Pod name to UID for the SUT pods of a configuration."""
        return {pod: self._cluster.api.get_pod_uid(pod) for pod in self._sut_pods(config)}

    def _sut_reasons(self, config: SutConfiguration) -> list[str]:
        """Failed SUT checks: restarted containers, and pods replaced since loading.

        Restart counts that cannot be read are not counted; the summary checks
        them again from the restart snapshots.

        :param config: The configuration.
        :return: Labels of the failed checks.
        """
        reasons = []
        restarts = {}
        for pod in self._sut_pods(config):
            counts = self._cluster.api.get_pod_restart_counts(pod) or {}
            if sum(counts.values()):
                restarts[pod] = sum(counts.values())
        if restarts:
            reasons.append(live_checks.sut_restarts_label(restarts))
        repetition = self._repetition(config)
        known = self._pod_uids.get((config.configuration, repetition), {})
        current = self._sut_pod_uids(config) if known else {}
        replaced = [f"{config.configuration} repetition {repetition} {pod}"
                    for pod, uid in sorted(known.items()) if current.get(pod) and current[pod] != uid]
        if replaced:
            reasons.append(live_checks.replaced_sut_pods_label(replaced))
        return reasons
