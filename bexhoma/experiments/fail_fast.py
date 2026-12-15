"""
Fail-fast mode (``-ff``, #1091): stop the whole experiment as soon as a test fails.

The checks of :mod:`bexhoma.live_checks` run when they apply: after the
loading of a configuration, after each of its benchmarker jobs, and at the
end of each repetition. Every pass also looks for a test that failed while
the experiment ran (``results.record_runtime_failure``, e.g. a job in
Kubernetes' terminal Failed condition). The first failure stops the
experiment: it is recorded as a failed test, every component is removed
and the loop ends; the experiment then shows its summary as usual.

Only failures stop the experiment; warnings and skipped tests do not.
Without ``-ff`` nothing is checked.

Authors: Patrick K. Erdelt
Copyright (C) 2026 Patrick K. Erdelt
SPDX-License-Identifier: AGPL-3.0-or-later
See LICENSE for details.
"""
from __future__ import annotations

from typing import TYPE_CHECKING, Optional

from bexhoma import live_checks
from bexhoma.loading_checks import check_benchmarker_pods, check_loader_pods

if TYPE_CHECKING:
    from bexhoma.configurations.base import SutConfiguration
    from .base import ExperimentBase
    from .main_loop import MainLoop

__all__ = ["FailFast"]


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

    def stop(self, reasons: list[str], checkpoint: str = '', configuration: str = '') -> bool:
        """Stop the experiment if a check failed.

        :param reasons: Labels of the failed checks; empty: nothing failed.
        :param checkpoint: When the checks ran, e.g. ``loading``.
        :param configuration: The configuration the checks were about.
        :return: True if the experiment was stopped.
        """
        if not reasons or not self.enabled or self.stopped:
            return False
        where = f" after {checkpoint} of {configuration}" if checkpoint else ''
        reason = f"Stopped early{where} (-ff): {'; '.join(reasons)}"
        print(f"{'Experiment':30s}: {reason}; removing all components")
        self.stopped = reason
        self._experiment.results.record_runtime_failure(reason)
        self._experiment.remove_experiment()
        return True

    def check_runtime_failures(self) -> bool:
        """Stop the experiment if a test failed while it ran since the last pass.

        Only the failures of this process count: those of an earlier process
        (a resumed experiment) are in the result folder, not in memory.

        :return: True if the experiment was stopped.
        """
        if not self.enabled or self.stopped:
            return False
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

    def after_jobs(self, config: SutConfiguration) -> bool:
        """Run the checks of a configuration after benchmarker jobs of it ended.

        Failed benchmarker pods, restarts of SUT containers, and SUT pods replaced since loading.

        :param config: The configuration.
        :return: True if the experiment was stopped.
        """
        if not self.enabled or self.stopped:
            return False
        experiment = self._experiment
        failed = live_checks.failed_pods(check_benchmarker_pods(
            getattr(experiment, 'path', ''), self._cluster.appname, experiment.code, [config.configuration]))
        reasons = [live_checks.failed_pods_label(live_checks.BENCHMARKER_PODS, failed)] if failed else []
        reasons += self._sut_reasons(config)
        return self.stop(reasons, 'a benchmark round', config.configuration)

    def after_repetition(self, config: SutConfiguration) -> bool:
        """Run the SUT checks at the end of a repetition, before its SUT is stopped.

        :param config: The configuration, with all rounds of the repetition done.
        :return: True if the experiment was stopped.
        """
        if not self.enabled or self.stopped:
            return False
        return self.stop(self._sut_reasons(config), f'repetition {self._repetition(config)}', config.configuration)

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
