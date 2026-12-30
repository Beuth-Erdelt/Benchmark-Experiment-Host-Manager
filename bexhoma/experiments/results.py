"""
Result files of one experiment: paths, uploads to and downloads from the dashboard pod, the zip, runtime failures.

The experiment keeps its result folder (``<resultfolder>/<code>``) locally and in the
dashboard pod (``/results/<code>``). :class:`ResultStore` is the part of
:class:`~bexhoma.experiments.base.ExperimentBase` that moves files between the two and
keeps the failed tests found while the experiment ran (``experiment.results``, #1052).

Authors: Patrick K. Erdelt
Copyright (C) 2026 Patrick K. Erdelt
SPDX-License-Identifier: AGPL-3.0-or-later
See LICENSE for details.
"""
from __future__ import annotations

import json
import os
import threading
from pathlib import Path
from typing import TYPE_CHECKING

from bexhoma import console
from ..cluster.process import EXEC_LONG_TIMEOUT_SECONDS
from ..parallel_steps import OrderedUpload

if TYPE_CHECKING:
    from .base import ExperimentBase

__all__ = ['ResultStore']


class ResultStore:
    """Result files of an experiment, local and in the dashboard pod.

    Reads code, result folder and cluster from the experiment it belongs to, so a
    change of ``experiment.path`` or ``experiment.code`` applies here too.

    :param experiment: The experiment.
    """

    #: Result file with the failed tests found while the experiment ran (one reason per entry).
    RUNTIME_FAILURES_FILE = 'bexhoma-runtime-failures.json'

    #: Copies metric CSVs of one connection to another (``MetricsCollector.copy_fetched``).
    #: Shipped as a file, because ``$`` in an inline ``sh -c`` would be expanded by
    #: the local shell on Linux and not on Windows.
    COPY_METRICS_SCRIPT = (
        '#!/bin/sh\n'
        '# usage: bexhoma-copy-metrics.sh FOLDER SOURCE TARGET COMPONENT_TYPE...\n'
        'folder=$1; src=$2; tgt=$3; shift 3\n'
        'cd "$folder" || exit 1\n'
        'for t in "$@"; do\n'
        '  for f in query_${t}_metric_*_${src}.csv; do\n'
        '    [ -f "$f" ] || continue\n'
        '    g="${f%_${src}.csv}_${tgt}.csv"\n'
        '    { echo "$tgt"; tail -n +2 "$f"; } > "$g.tmp" && mv "$g.tmp" "$g"\n'
        '  done\n'
        'done\n'
    )

    def __init__(self, experiment: ExperimentBase) -> None:
        self._experiment = experiment
        self.pod_dashboard = ""  # name of the dashboard pod, found on first use
        self._copy_metrics_script = ""  # the uploaded copy script, see ensure_copy_metrics_script()
        self._lock = threading.RLock()  # see result_files_lock()
        self._ordered_upload: OrderedUpload | None = None  # see upload_result_files()

    # ------------------------------------------------------------------
    # Paths
    # ------------------------------------------------------------------

    def result_filename_local(self, filename: str) -> str:
        """
        Returns filename including path in result folder.

        :param filename: name of a file in a result folder
        :return: experiment.path / filename
        """
        return self.result_filename(filename, False)

    def result_filename_remote(self, filename: str, posix: bool = True) -> str:
        """
        Returns filename including path in the result folder of the dashboard pod.

        :param filename: name of a file in a result folder
        :param posix: iff posix format should be used
        :return: /results / filename
        """
        path = Path(r"/results") / filename
        if posix:
            return path.as_posix()
        else:
            return str(path)

    def result_filename(self, filename: str, posix: bool = True) -> str:
        """
        Returns filename including path in a local result folder.

        :param filename: name of a file in a result folder
        :param posix: iff posix format should be used
        :return: experiment.path / filename
        """
        path = Path(self._experiment.path) / filename
        if posix:
            return path.as_posix()
        else:
            return str(path)

    def has_result_files(self) -> bool:
        """Whether the result folder has the files a summary is built from.

        ``queries.config`` and ``connections.config`` are written with the first
        benchmarking round (or at the end of a load-only run); an experiment
        aborted before that (e.g. a load that failed before it ran) has neither.

        :rtype: bool
        """
        return all(os.path.isfile(self.result_filename_local(name))
                   for name in ('queries.config', 'connections.config'))

    # ------------------------------------------------------------------
    # Dashboard pod
    # ------------------------------------------------------------------

    def _dashboard_pod(self) -> str:
        """The dashboard pod, looked up once; empty while there is none."""
        if not len(self.pod_dashboard):
            pods = self._experiment.cluster.api.get_pods(component='dashboard')
            if len(pods) > 0:
                self.pod_dashboard = pods[0]
        return self.pod_dashboard

    def upload_experiment_file(self, filename: str) -> str:
        """
        Upload a result file to the dashboard pod.

        :param filename: Name of the file relative to the experiment result folder.
        :return: Output of the upload command, or empty string when no dashboard pod is available.
        """
        pod = self._dashboard_pod()
        if not pod:
            return ""
        experiment = self._experiment
        filename_local = experiment.path+'/.' if not filename else experiment.path+'/'+filename
        filename_remote = '/results/'+str(experiment.code)+'/'+filename
        return experiment.cluster.exec.upload_file(filename_local=filename_local, filename_remote=filename_remote,
                                                   pod=pod)

    def upload_experiment_files(self, filenames: list) -> str:
        """
        Upload several result files to the dashboard pod in one go (see ``cluster.exec.upload_files()``).

        :param filenames: Names of files relative to the experiment result folder.
        :return: Output of the upload command, or empty string when no dashboard pod is available.
        """
        filenames = list(dict.fromkeys(filenames))
        if not filenames:
            return ""
        if len(filenames) == 1:
            return self.upload_experiment_file(filenames[0])
        pod = self._dashboard_pod()
        if not pod:
            return ""
        experiment = self._experiment
        return experiment.cluster.exec.upload_files(
            filenames_local=[experiment.path+'/'+filename for filename in filenames],
            dir_remote='/results/'+str(experiment.code), pod=pod)

    def result_files_lock(self) -> threading.RLock:
        """Lock for the result files every connection reads and rewrites.

        ``connections.config``, ``protocol.json`` and ``experiments.config``
        are read, changed and written again by each job submission and job
        end; with several configurations at once (see
        :func:`~bexhoma.parallel_steps.run_steps`) only one may do so at a time.

        :return: The lock of this experiment.
        """
        return self._lock

    def upload_result_files(self, filenames: list) -> None:
        """Upload result files that other configurations may rewrite meanwhile.

        Like :meth:`upload_experiment_files`, but uploads requested by several
        threads at the same time are merged and never overtake each other (see
        :class:`~bexhoma.parallel_steps.OrderedUpload`): the pod always ends
        with the newest local version.

        :param filenames: Names of files relative to the experiment result folder.
        """
        with self.result_files_lock():
            uploader = self._ordered_upload
            if uploader is None:
                uploader = self._ordered_upload = OrderedUpload(
                    lambda names: self.upload_experiment_files(names))
        uploader.upload(filenames)

    def ensure_copy_metrics_script(self) -> str:
        """Write and upload the metrics copy script once per experiment.

        :return: Its filename in the result folder.
        """
        filename = 'bexhoma-copy-metrics.sh'
        if self._copy_metrics_script != filename:
            with open(self.result_filename_local(filename), 'w', newline='\n') as f:
                f.write(self.COPY_METRICS_SCRIPT)
            self.upload_experiment_file(filename)
            self._copy_metrics_script = filename
        return filename

    def download_experiment_file(self, filename: str) -> str:
        """
        Download a result file from the dashboard pod.

        An empty ``filename`` downloads the whole experiment result folder,
        packed into a single archive in the pod (see
        :meth:`bexhoma.cluster.exec.ClusterExec.download_folder`).

        :param filename: Name of the file relative to the experiment result folder.
        :return: Output of the download command, or empty string when no dashboard pod is available.
        """
        pod = self._dashboard_pod()
        if not pod:
            return ""
        experiment = self._experiment
        if not filename:
            return experiment.cluster.exec.download_folder(folder_remote='/results/'+str(experiment.code),
                                                           folder_local=experiment.path, pod=pod)
        filename_local = experiment.path+'/'+filename
        filename_remote = '/results/'+str(experiment.code)+'/'+filename
        return experiment.cluster.exec.download_file(filename_local=filename_local, filename_remote=filename_remote,
                                                     pod=pod)

    def zip(self) -> None:
        """
        Zip the result folder in the dashboard pod.
        """
        experiment = self._experiment
        cluster = experiment.cluster
        pod_dashboard = cluster.components.get_dashboard_pod_name(component='dashboard')
        if len(pod_dashboard) > 0:
            status = cluster.api.get_pod_status(pod_dashboard)
            console.info(pod_dashboard, status)
            while status != "Running":
                experiment.wait(10)
                status = cluster.api.get_pod_status(pod_dashboard)
                console.info(pod_dashboard, status)
            # zip the complete folder, with sub directories
            command = f'cd /results;zip -r {experiment.code}.zip {experiment.code}'
            cluster.exec.execute_command_in_pod(command=command, pod=pod_dashboard, container="dashboard",
                                                timeout=EXEC_LONG_TIMEOUT_SECONDS)

    # ------------------------------------------------------------------
    # Failed tests found while the experiment ran
    # ------------------------------------------------------------------

    def record_runtime_failure(self, reason: str) -> None:
        """Record a failed test found while the experiment ran, once per reason.

        The reason goes to the experiment's ``_runtime_test_results`` and to
        :attr:`RUNTIME_FAILURES_FILE` in the result folder, so a later
        ``bexhoma summary`` shows it as well (:meth:`runtime_test_results`).

        :param reason: Label of the failed test.
        """
        results = self._experiment._runtime_test_results
        if (False, reason) in results:
            return
        results.append((False, reason))
        filename = self._runtime_failures_filename()
        if filename is None:
            # stand-ins without a result folder; the reason is kept in memory
            return
        try:
            reasons = self._read_runtime_failures(filename)
            if reason not in reasons:
                reasons.append(reason)
                tmp_filename = filename + '.tmp'
                with open(tmp_filename, 'w', encoding='utf-8') as handle:
                    json.dump(reasons, handle, indent=2)
                os.replace(tmp_filename, filename)
        except OSError as exc:
            console.warning(f"{'Experiment':30s}: runtime failure not stored in the result folder: {exc}")

    def _runtime_failures_filename(self) -> str | None:
        """Path of :attr:`RUNTIME_FAILURES_FILE`, or ``None`` without an existing result folder."""
        folder = getattr(self._experiment, 'path', '')
        if not folder or not os.path.isdir(folder):
            return None
        return self.result_filename_local(self.RUNTIME_FAILURES_FILE)

    @staticmethod
    def _read_runtime_failures(filename: str) -> list:
        """The reasons stored in a :attr:`RUNTIME_FAILURES_FILE`; empty if there is none.

        :param filename: Path of the file.
        :rtype: list[str]
        """
        if not os.path.isfile(filename):
            return []
        try:
            with open(filename, encoding='utf-8') as handle:
                reasons = json.load(handle)
        except (OSError, ValueError):
            return []
        return [str(reason) for reason in reasons] if isinstance(reasons, list) else []

    def runtime_test_results(self) -> list:
        """Failed tests found while the experiment ran: in memory and stored in the result folder.

        A summary built later (``bexhoma summary``) has nothing in memory; the
        stored reasons are its only source. Each reason appears once.

        :return: ``(False, reason)`` pairs.
        :rtype: list[tuple[bool, str]]
        """
        results = list(getattr(self._experiment, '_runtime_test_results', []))
        filename = self._runtime_failures_filename()
        for reason in (self._read_runtime_failures(filename) if filename else []):
            if (False, reason) not in results:
                results.append((False, reason))
        return results

    def record_runtime_gaps(self) -> None:
        """Record what the cluster layer gave up on while the experiment ran as failed tests.

        So far: pod logs that could not be stored (:meth:`bexhoma.cluster.archive.ClusterArchive.store_pod_log`).
        A missing benchmarker log is also caught by ``Results of all benchmarker pods``;
        a missing loader log would otherwise go unnoticed. And kubectl commands
        that had to work and did not (:meth:`bexhoma.cluster.exec.ClusterExec.kubectl_checked`),
        e.g. a ``create`` or a cleanup ``delete``.
        """
        cluster = getattr(self._experiment, 'cluster', None)
        for filename in sorted(set(getattr(getattr(cluster, 'archive', None), 'logs_not_stored', []) or [])):
            self.record_runtime_failure(f"Pod log stored: {filename}")
        for call in sorted(set(getattr(cluster, 'calls_failed', []) or [])):
            self.record_runtime_failure(f"Cluster call: {call}")
