"""
Checks of an experiment that can be judged before it has ended.

Each check is the failure logic of a test of the summary, as a function of
the result folder, the connection dicts or the restart snapshots: the
summary records its test from it, and ``--fail-fast`` (#1091) can run the
same check after a phase of the experiment, so the check while running and
the test of the summary cannot disagree. Labels are built here for the same
reason: a test that fails while running has the label of the summary test.

A check returns what failed, ``{}`` or ``[]`` if nothing failed, and ``None``
if it does not apply (the summary then records no test).

Authors: Patrick K. Erdelt
Copyright (C) 2026 Patrick K. Erdelt
SPDX-License-Identifier: AGPL-3.0-or-later
See LICENSE for details.
"""
import os
import re
from pathlib import Path
from typing import Optional

from bexhoma import sut_restarts

__all__ = [
    "LOADER_PODS", "BENCHMARKER_PODS", "LOADING_COMPLETED", "INIT_SCRIPTS", "SUT_RESTARTS", "SUT_PODS_NOT_REPLACED",
    "failed_pods", "failed_pods_label",
    "loading_failures", "loading_failures_label",
    "init_script_errors", "init_scripts_not_run", "init_scripts_label",
    "sut_restarts_total", "sut_restarts_label",
    "replaced_sut_pods", "replaced_sut_pods_label",
]

#: Title of the test on the loader pods (``* TEST passed: Loader pods without errors``).
LOADER_PODS = "Loader pods without errors"
#: Title of the test on the benchmarker pods.
BENCHMARKER_PODS = "Benchmarker pods without errors"
#: Title of the test on the reasons a load counts as failed.
LOADING_COMPLETED = "Loading completed without failures"
#: Title of the test on the loading scripts.
INIT_SCRIPTS = "Init scripts without errors"
#: Title of the test on the restarts of the SUT containers.
SUT_RESTARTS = "No SUT container restarts"
#: Title of the test on SUT pods replaced during a repetition (passed).
SUT_PODS_NOT_REPLACED = "SUT pods not replaced"

#: Loading script logs in the result folder: ``<app>-<phase>-<configuration>-<script>.<stdout|stderr>.log``.
_SCRIPT_LOG = r'^{}-(loading|schema|index|tenants)-(.+)\.(stdout|stderr)\.log$'


def failed_pods(checks: dict) -> dict[str, list[str]]:
    """The failures of the loader or benchmarker pods, per configuration.

    :param checks: Configuration to :class:`bexhoma.loading_checks.LoaderCheck`, from
        :func:`bexhoma.loading_checks.check_loader_pods` or
        :func:`bexhoma.loading_checks.check_benchmarker_pods`.
    :return: The failures of each configuration that has one.
    :rtype: dict[str, list[str]]
    """
    return {configuration: check.failures for configuration, check in checks.items() if check.failures}


def failed_pods_label(title: str, failed: dict) -> str:
    """Label of the test on loader or benchmarker pods.

    :param title: :data:`LOADER_PODS` or :data:`BENCHMARKER_PODS`.
    :param failed: From :func:`failed_pods`.
    :return: The title, with the number of failures per configuration if any.
    :rtype: str
    """
    if not failed:
        return title
    return "{} (failed: {})".format(title, "; ".join(
        f"{configuration}: {len(failures)}" for configuration, failures in sorted(failed.items())))


def loading_failures(connections: list) -> Optional[dict[str, list[str]]]:
    """The reasons a load counts as failed, per configuration.

    The reasons are collected while loading (``loading_failed`` of the
    connection, e.g. a SUT restart during the load or a script upload that
    failed). Each reason appears once per configuration.

    :param connections: Connection dicts of ``connections.config``; while the
        experiment runs, dicts with ``configuration`` and ``loading_failed`` do.
    :return: The reasons of each configuration that has one; ``None`` if no
        connection recorded ``loading_failed`` (results written before it was).
    :rtype: Optional[dict[str, list[str]]]
    """
    recorded = [c for c in connections if 'loading_failed' in c]
    if not recorded:
        return None
    failed: dict[str, list[str]] = {}
    for c in recorded:
        for reason in c['loading_failed'] or []:
            reasons = failed.setdefault(c.get('configuration', c['name']), [])
            if reason not in reasons:
                reasons.append(reason)
    return failed


def loading_failures_label(failed: dict) -> str:
    """Label of the test ``Loading completed without failures``.

    :param failed: From :func:`loading_failures`.
    :return: The title, with the reasons per configuration if any.
    :rtype: str
    """
    if not failed:
        return LOADING_COMPLETED
    return "{} (failed: {})".format(LOADING_COMPLETED, "; ".join(
        "{}: {}".format(configuration, ", ".join(reasons)) for configuration, reasons in sorted(failed.items())))


def _list_folder(folder: str) -> list[str]:
    """The sorted file names of a folder; empty if there is none."""
    return sorted(os.listdir(folder)) if folder and os.path.isdir(folder) else []


def init_script_errors(folder: str, appname: str, configurations: list) -> dict[str, list[str]]:
    """Loading scripts with errors, judged from their logs in the result folder.

    Covers the scripts run in the SUT pod (``<app>-loading-<configuration>-*``)
    and on worker pods (``<app>-<phase>-<configuration>-*``, phases schema,
    index, tenants); see :func:`bexhoma.configurations.loading.script_failed`.
    Scripts not in the folder are not run since loading skips them
    (``loading_skipped``); in older results their log says "No such file
    or directory" and fails.

    :param folder: Result folder of the experiment.
    :param appname: App label (file name prefix, e.g. ``bexhoma``).
    :param configurations: Configuration names of the experiment.
    :return: Failed log names (without app and phase prefix) per configuration.
    :rtype: dict[str, list[str]]
    """
    from bexhoma.configurations.loading import script_failed
    pattern = re.compile(_SCRIPT_LOG.format(re.escape(appname.lower())))
    # log names are lower case; longest name first: 'postgresql-1-0' before 'postgresql-1'
    original = {c.lower(): c for c in configurations}
    names = sorted(original, key=len, reverse=True)
    outputs: dict = {}
    for filename in _list_folder(folder):
        match = pattern.match(filename)
        if not match:
            continue
        configuration = next((name for name in names if match.group(2).startswith(name + '-')), None)
        if configuration is None:
            continue
        with open(os.path.join(folder, filename), encoding='utf-8', errors='replace') as file:
            outputs.setdefault((configuration, match.group(2)), {})[match.group(3)] = file.read()
    errors: dict[str, list[str]] = {}
    for (configuration, script), output in outputs.items():
        if script_failed(output.get('stdout', ''), output.get('stderr', '')):
            errors.setdefault(original[configuration], []).append(script[len(configuration) + 1:])
    return {configuration: sorted(scripts) for configuration, scripts in errors.items()}


def init_scripts_not_run(folder: str, appname: str, connections: list) -> dict[str, list[str]]:
    """Loading scripts of the folder that should have run but left no log (#982).

    A configuration that loaded (not reused, inherited or switched off) records
    the listed scripts its folder has (``loading_expected``). Every script run
    leaves a log: its stdout carries the end marker of
    :func:`bexhoma.cluster.process.wrap_script`, a lost connection a line on stderr.
    A script without any log of its configuration (SUT pod
    ``<app>-loading-<configuration>-[<tenant>-]<script>-<database>.<ext>``, worker
    pods ``<app>-<phase>-<configuration>-<script>-<pod>.<ext>``) did not run.
    Results written before ``loading_expected`` was recorded are not checked.

    :param folder: Result folder of the experiment.
    :param appname: App label (file name prefix, e.g. ``bexhoma``).
    :param connections: Connection dicts of ``connections.config``.
    :return: Scripts not run per configuration.
    :rtype: dict[str, list[str]]
    """
    expected: dict[str, list[str]] = {}
    for c in connections:
        if (c.get('storage_reused') or c.get('loading_inherited') or c.get('loading_deactivated')
                or not c.get('loading_expected')):
            continue
        scripts = expected.setdefault(c.get('configuration', c['name']), [])
        scripts += [s for s in c['loading_expected'] if s not in scripts]
    if not expected:
        return {}
    pattern = re.compile(_SCRIPT_LOG.format(re.escape(appname.lower())))
    # log names are lower case; longest name first: 'postgresql-1-0' before 'postgresql-1'
    names = sorted({c.lower() for c in expected}, key=len, reverse=True)
    logs: dict[str, list[str]] = {}
    for filename in _list_folder(folder):
        match = pattern.match(filename)
        if not match:
            continue
        configuration = next((name for name in names if match.group(2).startswith(name + '-')), None)
        if configuration is not None:
            logs.setdefault(configuration, []).append(match.group(2)[len(configuration) + 1:])
    not_run: dict[str, list[str]] = {}
    for configuration, scripts in expected.items():
        for script in scripts:
            stem, extension = os.path.splitext(script.lower())
            ran = re.compile(rf'^(?:\d+-)?{re.escape(stem)}-.+{re.escape(extension)}$')
            if not any(ran.match(log) for log in logs.get(configuration.lower(), [])):
                not_run.setdefault(configuration, []).append(script)
    return not_run


def init_scripts_label(errors: dict, not_run: dict, volume_errors: dict) -> str:
    """Label of the test ``Init scripts without errors``.

    :param errors: From :func:`init_script_errors`.
    :param not_run: From :func:`init_scripts_not_run`.
    :param volume_errors: Configuration to failed scripts per phase, of a reused volume.
    :return: The title, with what failed if anything did.
    :rtype: str
    """
    failed = ["{}: {}".format(configuration, ", ".join(scripts)) for configuration, scripts in sorted(errors.items())]
    failed += ["{}: not run {}".format(configuration, ", ".join(scripts))
               for configuration, scripts in sorted(not_run.items())]
    failed += ["{}: volume {}".format(configuration, ", ".join(f"{phase} {count}" for phase, count in phases.items()))
               for configuration, phases in sorted(volume_errors.items())]
    if not failed:
        return INIT_SCRIPTS
    return "{} (failed: {})".format(INIT_SCRIPTS, "; ".join(failed))


def sut_restarts_total(result_dir: Path) -> Optional[int]:
    """The number of restarts of the SUT containers, from the restart snapshots.

    Aggregated by max per pod, not summed across files, see
    :func:`bexhoma.sut_restarts.read_restart_counts`.

    :param result_dir: Result folder of the experiment.
    :return: The total; ``None`` if no snapshot was written.
    :rtype: Optional[int]
    """
    if not sorted(Path(result_dir).glob("bexhoma-sut-*-restarts.json")):
        return None
    per_pod_total, _ = sut_restarts.read_restart_counts(Path(result_dir))
    return sum(per_pod_total.values())


def sut_restarts_label(restarts: dict) -> str:
    """Label of the test ``No SUT container restarts``, with the restarted pods.

    The summary prints the title only and lists the restarts in its section;
    a check while running has no section, so the label names them.

    :param restarts: Pod name to its number of restarts, of pods that restarted.
    :return: The title, with the restarts per pod if any.
    :rtype: str
    """
    if not restarts:
        return SUT_RESTARTS
    return "{} (failed: {})".format(SUT_RESTARTS, "; ".join(
        f"{pod}: {count}" for pod, count in sorted(restarts.items())))


def replaced_sut_pods(connections: list, snapshot_uids: Optional[dict] = None) -> Optional[list[str]]:
    """The SUT and worker pods replaced during a repetition.

    Kubernetes replaces an evicted or rescheduled pod by a new one; its
    containers start with no restarts, so the restart test does not see it.
    The UIDs come from three readings: the SUT pod's when loading started
    (``sut_pod_uid_loading``), every pod's when a benchmarking round started
    (``pod_uid`` of the host information in ``connections.config``) and every
    pod's at the end of the repetition (``snapshot_uids``, from the restart
    snapshots). A UID at the end that no earlier reading saw is a pod replaced
    during the last round.

    A benchmark that replaces pods on purpose (e.g. to measure the time to
    recover) has to declare it; this check does not know about that yet.

    :param connections: Connection dicts of ``connections.config``.
    :param snapshot_uids: ``(configuration lower case, experiment_run)`` to pod
        name to UID, see :func:`bexhoma.sut_restarts.read_snapshot_uids`.
    :return: ``"<configuration> repetition <run> <pod>"`` per replaced pod;
        ``None`` if no connection has a UID.
    :rtype: Optional[list[str]]
    """
    uids: dict = {}
    known: dict = {}

    def add(key, uid):
        if uid:
            uids.setdefault(key, set()).add(uid)
            known.setdefault((key[0].lower(), key[1]), set()).add(uid)
    for c in connections:
        run = (c.get('configuration', c['name']), str(c.get('parameter', {}).get('numExperiment', '')))
        add(run + ('sut',), c.get('sut_pod_uid_loading', ''))
        add(run + ('sut',), c.get('hostsystem', {}).get('pod_uid', ''))
        for index, sut in enumerate(c.get('sut') or []):
            if isinstance(sut, dict):
                add(run + (f'sut {index}',), sut.get('pod_uid', ''))
        for component, workers in (c.get('worker') or {}).items():
            for index, worker in enumerate(workers or []):
                if isinstance(worker, dict):
                    add(run + (f'{component} {index}',), worker.get('pod_uid', ''))
    if not uids:
        return None
    replaced = sorted(f"{configuration} repetition {run} {pod}"
                      for (configuration, run, pod), found in uids.items() if len(found) > 1)
    for (configuration, run), pods in sorted((snapshot_uids or {}).items()):
        seen = known.get((configuration, run))
        if not seen:
            continue
        replaced += [f"{configuration} repetition {run} {pod} (after the last round started)"
                     for pod, uid in sorted(pods.items()) if uid not in seen]
    return replaced


def replaced_sut_pods_label(replaced: list) -> str:
    """Label of the test on replaced SUT pods.

    :param replaced: From :func:`replaced_sut_pods`.
    :return: :data:`SUT_PODS_NOT_REPLACED`, or the replaced pods.
    :rtype: str
    """
    if not replaced:
        return SUT_PODS_NOT_REPLACED
    return "SUT pods replaced during a repetition: " + ", ".join(replaced)
