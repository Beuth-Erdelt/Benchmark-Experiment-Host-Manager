"""
Log archive of a cluster object: descriptions, logs and manifests of one experiment.

Pod and job descriptions, pod logs (also of the previous instance of a
restarted container) and the manifests bexhoma creates are kept in the result
folder of the experiment (``<resultfolder>/<code>``). The experiment owns its
code (:class:`bexhoma.experiments.base.ExperimentBase`) and binds the archive to
it with :meth:`ClusterArchive.set_code`.

Authors: Patrick K. Erdelt
Copyright (C) 2026 Patrick K. Erdelt
SPDX-License-Identifier: AGPL-3.0-or-later
See LICENSE for details.
"""
from __future__ import annotations

import os
from pathlib import Path
from typing import TYPE_CHECKING

from ..__version__ import __version__


def log_file_paths(logfile) -> list[str]:
    """
    Paths of the log files a DBMS writes in its container (``logfile`` in ``cluster.config``).

    :param logfile: One path, a list of paths, or empty / ``None`` for none.
    :return: The non-empty paths, in the given order.
    :rtype: list[str]
    """
    if not logfile:
        return []
    if isinstance(logfile, str):
        logfile = [logfile]
    return [str(path) for path in logfile if path]


if TYPE_CHECKING:
    from ..clusters import Kubernetes

__all__ = ['ClusterArchive']


class ClusterArchive:
    """Descriptions, logs and manifests of one experiment in its result folder.

    Reads from the cluster through the :class:`~bexhoma.clusters.Kubernetes`
    object it belongs to (``cluster.archive``).

    :param cluster: The cluster object.
    """

    def __init__(self, cluster: Kubernetes) -> None:
        self._cluster = cluster
        self.code = None                                                # experiment whose files are archived, see set_code()
        self.logs_not_stored: list[str] = []                            # logs that could not be read; failed tests of the experiment

    def set_code(self, code) -> None:
        """
        Bind the archive to the experiment whose files it stores.

        Pod and job descriptions, logs and copied manifests are stored in the
        result folder of this experiment (``<resultfolder>/<code>``).

        :param code: Unique experiment identifier string.
        """
        self.code = code

    def copy_manifest(self, filename_source) -> Path:
        """
        Copy a manifest to the result folder, with ``BEXHOMA_PACKAGE_VERSION`` filled in.

        The copy goes to the experiment's result folder, or, without a code,
        to the root of the result folder (e.g. cluster-wide components like
        the dashboard).

        :param filename_source: Path to the source manifest template file.
        :return: Path of the copy.
        """
        filename = Path(filename_source)
        path = Path(self._cluster.config['benchmarker']['resultfolder'])
        if self.code is not None:
            path = path / self.code
        filename_replaced = path / filename.name
        os.makedirs(path, exist_ok=True)
        with open(filename_source, "r") as template:
            data = template.read()
            data = data.replace("BEXHOMA_PACKAGE_VERSION", __version__)
            with open(filename_replaced, "w") as template_filled:
                template_filled.write(data)
        return filename_replaced

    def _pod_label(self, pod_name, number=None):
        """
        Build the filename base for a pod's stored log/description files.

        Inserts ``number`` (the experiment-run index) directly after the
        experiment code segment of ``pod_name`` — e.g.
        ``bexhoma-sut-postgresql-32gi-1784910886-3-7bd45c7b95-pwzkz`` — so
        SUT log/describe filenames follow the same
        ``<configuration>-<code>-<experiment_run>-...`` scheme already used
        for job manifest filenames, instead of trailing it after
        Kubernetes' own pod-hash/random suffix.

        :param pod_name: Name of the Pod, as assigned by Kubernetes.
        :param number: Optional experiment-run index.
        :return: ``pod_name`` with ``number`` spliced in after the experiment code.
        :rtype: str
        """
        if number is None:
            return pod_name
        code = str(self.code)
        prefix, separator, suffix = pod_name.partition(code)
        if not separator:
            return f"{pod_name}-{number}"
        return f"{prefix}{code}-{number}{suffix}"

    def store_pod_description(self, pod_name, container='', number=None):
        """
        Fetch and persist ``kubectl describe pod`` output to the result folder.

        The file is not overwritten if it already exists.  Up to 10 retries are
        attempted in case of transient kubectl failures.

        :param pod_name: Name of the Pod to describe.
        :param container: Accepted for API compatibility but ignored — ``kubectl describe``
            is not container-sensitive.
        :param number: Optional experiment-run index, spliced into the filename
            directly after the experiment code — see :meth:`_pod_label`.
        """
        resultfolder = self._cluster.config['benchmarker']['resultfolder'].replace("\\", "/").replace("C:", "")
        pod_label = self._pod_label(pod_name, number)
        filename_log = f"{resultfolder}/{self.code}/{pod_label}.describe.log"
        if not os.path.isfile(filename_log):
            attempt = 1
            while attempt < 10:
                stdout = self._cluster.exec.pod_description(pod_name, container)
                if stdout:
                    with open(filename_log, "w", encoding='utf-8') as f:
                        f.write(stdout)
                    return
                else:
                    attempt += 1

    def store_job_description(self, jobname):
        """
        Fetch and persist ``kubectl describe job`` output to the result folder.

        The file is not overwritten if it already exists. Up to 10 retries are
        attempted in case of transient kubectl failures. ``jobname`` already
        encodes ``experiment_run``/``data_job`` (see
        :meth:`~bexhoma.configurations.manifest.ManifestBuilder.create_manifest_job`),
        so unlike :meth:`store_pod_description` no separate ``number`` splicing
        is needed here.

        :param jobname: Name of the Job to describe.
        """
        resultfolder = self._cluster.config['benchmarker']['resultfolder'].replace("\\", "/").replace("C:", "")
        # ".describe.job.log" (not ".describe.log") so it's unambiguously
        # globbable apart from per-pod describes with the same jobname prefix
        # (report_writer.py links the two under separate, clearly labelled
        # provenance sections instead of one mixed pod+job list).
        filename_log = f"{resultfolder}/{self.code}/{jobname}.describe.job.log"
        if not os.path.isfile(filename_log):
            attempt = 1
            while attempt < 10:
                stdout = self._cluster.exec.job_description(jobname)
                if stdout:
                    with open(filename_log, "w", encoding='utf-8') as f:
                        f.write(stdout)
                    return
                else:
                    attempt += 1

    def job_description_exists(self, jobname):
        """
        Return whether a cached ``describe`` file exists in the result folder.

        :param jobname: Name of the Job.
        :return: ``True`` if the ``.describe.job.log`` file exists on disk.
        """
        resultfolder = self._cluster.config['benchmarker']['resultfolder'].replace("\\", "/").replace("C:", "")
        filename_log = f"{resultfolder}/{self.code}/{jobname}.describe.job.log"
        return os.path.isfile(filename_log)

    def pod_description_exists(self, pod_name, container=''):
        """
        Return whether a cached ``describe`` file exists in the result folder.

        :param pod_name: Name of the Pod.
        :param container: Accepted for API compatibility but ignored — ``kubectl describe``
            is not container-sensitive.
        :return: ``True`` if the ``.describe.log`` file exists on disk.
        """
        resultfolder = self._cluster.config['benchmarker']['resultfolder'].replace("\\", "/").replace("C:", "")
        filename_log = f"{resultfolder}/{self.code}/{pod_name}.describe.log"
        return os.path.isfile(filename_log)

    def store_pod_log(self, pod_name, container='', number=None, previous=False):
        """
        Fetch and persist ``kubectl logs`` output to the result folder.

        The file is not overwritten if it already exists.  Up to 10 retries are
        attempted in case of transient kubectl failures.

        :param pod_name: Name of the Pod.
        :param container: Container name within the Pod (optional).
        :param number: Optional experiment-run index, spliced into the filename
            directly after the experiment code — see :meth:`_pod_label`.
        :param previous: Store the log of the container's previous, terminated
            instance as ``<label>.<container>.previous.log``. Only valid for a
            container that has restarted — see :meth:`store_previous_pod_logs`.
        """
        resultfolder = self._cluster.config['benchmarker']['resultfolder'].replace("\\", "/").replace("C:", "")
        pod_label = self._pod_label(pod_name, number)
        suffix = ".previous.log" if previous else ".log"
        if container:
            filename_log = f"{resultfolder}/{self.code}/{pod_label}.{container}{suffix}"
        else:
            filename_log = f"{resultfolder}/{self.code}/{pod_label}{suffix}"
        if not os.path.isfile(filename_log):
            attempt = 1
            while attempt < 10:
                self._cluster.logger.debug(f"{'Bexhoma':30s}: (try #{attempt}) stores pod log into {filename_log}")
                stdout = self._cluster.api.pod_log(pod_name, container, previous=previous)
                if stdout is None:
                    print(f"{'Bexhoma':30s}: no data error for log {filename_log}")
                    attempt += 1
                elif stdout:
                    with open(filename_log, "w", encoding='utf-8') as f:
                        f.write(stdout)
                    return
                else:
                    attempt += 1
            # An empty log can be right (a container that prints nothing); only a log
            # that could not be read at all is a gap. The experiment records these as
            # failed tests (ExperimentBase._record_runtime_gaps).
            if stdout is None:
                print(f"{'Bexhoma':30s}: gave up storing log {filename_log}")
                self.logs_not_stored.append(os.path.basename(filename_log))

    @staticmethod
    def log_file_names(paths) -> list[str]:
        """
        Local file names of log files, see :meth:`store_pod_log_files`.

        The file name of each path, ending in ``.log`` so the file is found
        with the other logs; paths with the same file name get a number
        (``2-``, ``3-``, ...) in front of the later ones.

        :param paths: Paths inside the container.
        :return: One name per path.
        :rtype: list[str]
        """
        names = []
        for path in paths:
            name = os.path.basename(path.rstrip('/')) or 'logfile'
            if not name.endswith('.log'):
                name += '.log'
            candidate, number = name, 1
            while candidate in names:
                number += 1
                candidate = f"{number}-{name}"
            names.append(candidate)
        return names

    def store_pod_log_files(self, pod_name, container, paths, number=None) -> None:
        """
        Copy log files a DBMS writes inside its container into the result folder.

        Each file is stored as ``<label>.<container>.logfile.<name>`` (see
        :meth:`_pod_label` and :meth:`log_file_names`), next to the
        container's stdout log, once per ``number``. The file is read with
        ``cat`` in the container, so links are followed and the image needs no
        ``tar`` (as ``kubectl cp`` would). A file that cannot be read (e.g. a
        path that does not exist in this image) is reported in one line and
        skipped: it is no gap in the experiment's logs.

        :param pod_name: Name of the Pod.
        :param container: Container that writes the files.
        :param paths: Paths of the files inside the container.
        :param number: Optional experiment-run index, as for :meth:`store_pod_log`.
        """
        resultfolder = self._cluster.config['benchmarker']['resultfolder'].replace("\\", "/").replace("C:", "")
        pod_label = self._pod_label(pod_name, number)
        for path, name in zip(paths, self.log_file_names(paths)):
            filename_local = f"{resultfolder}/{self.code}/{pod_label}.{container}.logfile.{name}"
            if os.path.isfile(filename_local):
                continue
            _, stdout, stderr = self._cluster.exec.execute_command_in_pod(
                f"cat '{path}'", pod=pod_name, container=container)
            data = stdout if isinstance(stdout, bytes) else (stdout or '').encode('utf-8')
            error = stderr.decode('utf-8', 'replace') if isinstance(stderr, bytes) else (stderr or '')
            if not data and error.strip():
                print(f"{'Bexhoma':30s}: no log file {path} in {pod_name} ({container}): {error.strip()}")
                continue
            self._cluster.logger.debug(f"{'Bexhoma':30s}: stores log file {path} into {filename_local}")
            with open(filename_local, "wb") as f:
                f.write(data)

    def store_previous_pod_logs(self, pod_name, number=None, counts=None):
        """
        Persist the previous-instance log of every container that restarted.

        The running container's log starts after the restart, so it never says
        why the container died; ``kubectl logs --previous`` does, until the
        next restart replaces it. Containers that never restarted have no
        previous instance and are skipped. So are containers that have
        terminated (:meth:`~bexhoma.cluster.api.ClusterApi.get_terminated_containers`): the kubelet has already
        removed their previous instances, and their own log is the log of the
        last instance.

        :param pod_name: Name of the Pod.
        :param number: Optional experiment-run index, as for :meth:`store_pod_log`.
        :param counts: Restart counts per container if already read
            (:meth:`~bexhoma.cluster.api.ClusterApi.get_pod_restart_counts`), else they are read here.
        """
        if counts is None:
            counts = self._cluster.api.get_pod_restart_counts(pod_name)
        if counts is None:
            # unknown: kubectl could not read them, so neither the logs
            return
        restarted = [container for container, restarts in counts.items() if restarts > 0]
        if not restarted:
            return
        terminated = self._cluster.api.get_terminated_containers(pod_name)
        for container in restarted:
            if container not in terminated:
                self.store_pod_log(pod_name, container, number=number, previous=True)

    def pod_log_exists(self, pod_name, container=''):
        """
        Return whether a cached log file exists in the result folder.

        :param pod_name: Name of the Pod.
        :param container: Container name within the Pod (optional).
        :return: ``True`` if the ``.log`` file exists on disk.
        """
        resultfolder = self._cluster.config['benchmarker']['resultfolder'].replace("\\", "/").replace("C:", "")
        if container:
            filename_log = f"{resultfolder}/{self.code}/{pod_name}.{container}.log"
        else:
            filename_log = f"{resultfolder}/{self.code}/{pod_name}.log"
        return os.path.isfile(filename_log)
