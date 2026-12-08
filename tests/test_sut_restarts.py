"""
Unit tests for :mod:`bexhoma.sut_restarts` and the restart detail it feeds
into :mod:`bexhoma.report_writer`.

Authors: Patrick K. Erdelt
Copyright (C) 2026 Patrick K. Erdelt
SPDX-License-Identifier: AGPL-3.0-or-later
See LICENSE for details.
"""
from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import pandas as pd

from bexhoma import report_writer, sut_restarts
from bexhoma.cluster.api import ClusterApi
from bexhoma.cluster.archive import ClusterArchive
from bexhoma.cluster.exec import ClusterExec
from bexhoma.cluster.process import KubectlResult
from bexhoma.clusters import Kubernetes

_POD = "bexhoma-sut-postgresql-1-123-6b87f4bbb5-l9sr2"

# Trimmed from a real capture of an OOMKilled PostgreSQL SUT without a PVC.
_DESCRIBE_TEMPLATE = """Name:                 {pod}
Namespace:            test
Status:               Running
Containers:
  dbms:
    Container ID:  containerd://45c9
    Image:         postgres:18.3
    Args:
      -c
      work_mem=1024MB
    State:          Running
      Started:      Sat, 26 Sep 2026 23:08:25 +0000
    Last State:     Terminated
      Reason:       OOMKilled
      Exit Code:    137
      Started:      Sat, 26 Sep 2026 22:54:22 +0000
      Finished:     Sat, 26 Sep 2026 23:08:22 +0000
    Ready:          True
    Restart Count:  1
    Readiness:  exec [/bin/sh -c if pg_isready -h localhost; then
  exit 0;
fi
] delay=15s timeout=1s period=60s #success=3 #failure=3
    Environment:
      POSTGRES_HOST_AUTH_METHOD:  trust
      PGDATA:                     /var/lib/postgresql/data/pgdata
    Mounts:
      /dev/shm from dshm (rw)
{extra_mount}  monitor-application:
    Container ID:  containerd://1124
    State:          Running
      Started:      Sat, 26 Sep 2026 22:54:23 +0000
    Ready:          True
    Restart Count:  0
    Mounts:                       <none>
Conditions:
  Type                        Status
  Ready                       True
Volumes:
  dshm:
    Type:        EmptyDir (a temporary directory that shares a pod's lifetime)
    Medium:      Memory
{extra_volume}QoS Class:       Guaranteed
"""


def _describe(pod: str = _POD, with_pvc: bool = False) -> str:
    extra_mount = "      /var/lib/postgresql/data from benchmark-storage-volume (rw)\n" if with_pvc else ""
    extra_volume = (
        "  benchmark-storage-volume:\n"
        "    Type:       PersistentVolumeClaim (a reference to a PersistentVolumeClaim in the same namespace)\n"
        "    ClaimName:  bexhoma-storage\n"
    ) if with_pvc else ""
    return _DESCRIBE_TEMPLATE.format(pod=pod, extra_mount=extra_mount, extra_volume=extra_volume)


def _write_result(result_dir: Path, restarts: str | dict, describe_text: str | None) -> None:
    (result_dir / "bexhoma-sut-postgresql-1-1784910886-1-restarts.json").write_text(json.dumps({_POD: restarts}))
    if describe_text is not None:
        (result_dir / f"bexhoma-sut-postgresql-1-123-1-{_POD[-16:]}.describe.log").write_text(describe_text)


class ParseDescribeLogTest(unittest.TestCase):
    """The parser must pick up the Last State block, env and mounts per container."""

    def test_oomkilled_container(self) -> None:
        description = sut_restarts.parse_describe_log(_describe())
        self.assertEqual(description.name, _POD)
        dbms = description.containers["dbms"]
        self.assertEqual(dbms.restart_count, 1)
        self.assertEqual(dbms.reason, "OOMKilled")
        self.assertEqual(dbms.exit_code, "137")
        self.assertEqual(dbms.finished, "Sat, 26 Sep 2026 23:08:22 +0000")
        self.assertEqual(dbms.env["PGDATA"], "/var/lib/postgresql/data/pgdata")
        self.assertEqual(dbms.mounts, [("/dev/shm", "dshm")])
        self.assertEqual(description.containers["monitor-application"].mounts, [])
        self.assertEqual(description.volume_types, {"dshm": "EmptyDir"})

    def test_data_volume_requires_mount_above_pgdata(self) -> None:
        without_pvc = sut_restarts.parse_describe_log(_describe())
        with_pvc = sut_restarts.parse_describe_log(_describe(with_pvc=True))
        self.assertFalse(sut_restarts.has_data_volume(without_pvc.containers["dbms"], without_pvc.volume_types))
        self.assertTrue(sut_restarts.has_data_volume(with_pvc.containers["dbms"], with_pvc.volume_types))

    def test_shared_data_volume_is_no_state_at_any_path(self) -> None:
        """bexhoma-data holds raw data, not the DBMS's state: at /bexhoma-data and, in older results, at /data."""
        types = {"benchmark-data-volume": "PersistentVolumeClaim", "benchmark-storage-volume": "PersistentVolumeClaim"}
        for path in ("/bexhoma-data", "/data"):
            container = sut_restarts.ContainerState(name="dbms", mounts=[(path, "benchmark-data-volume")])
            self.assertFalse(sut_restarts.has_data_volume(container, types), path)

    def test_storage_at_data_is_state(self) -> None:
        """Redis, Valkey, Garnet and Dragonfly keep their data in /data, on the storage volume."""
        container = sut_restarts.ContainerState(name="dbms", mounts=[("/data", "benchmark-storage-volume")])
        self.assertTrue(sut_restarts.has_data_volume(container, {"benchmark-storage-volume": "PersistentVolumeClaim"}))


class RestartCountsTest(unittest.TestCase):
    """Should warning lines ever surround the counts, they are dropped."""

    _KLOG = "E0928 10:11:12.123456   1234 memcache.go:265] couldn't get current server API group list\n"

    def test_clean_drops_kubectl_warnings(self) -> None:
        self.assertEqual(sut_restarts.clean_restart_counts(self._KLOG + "1 0"), "1 0")
        self.assertEqual(sut_restarts.clean_restart_counts(self._KLOG), "")
        self.assertEqual(sut_restarts.clean_restart_counts(None), "")

    def test_summary_breaks_down_only_on_restarts(self) -> None:
        summary = sut_restarts.format_restart_summary
        self.assertEqual(summary("0 0", {"dbms": 0, "exporter": 0}), "0")
        self.assertEqual(summary("2 0", {"dbms": 2, "exporter": 0}), "2 (dbms=2, exporter=0)")
        self.assertEqual(summary("1 2", {}), "3")
        self.assertEqual(summary("", {}), "unknown")

    def test_read_tolerates_polluted_snapshot(self) -> None:
        with tempfile.TemporaryDirectory() as tmp_dir:
            result_dir = Path(tmp_dir)
            _write_result(result_dir, self._KLOG + "1 0", None)
            self.assertEqual(sut_restarts.read_restart_counts(result_dir), ({_POD: 1}, {_POD: "1 0"}))

    def test_summaries_match_run_log(self) -> None:
        cases = [
            ("0 0", "0"),
            (sut_restarts.restart_snapshot_entry("0 0", {"dbms": 0, "exporter": 0}), "0"),
            (sut_restarts.restart_snapshot_entry("2 0", {"dbms": 2, "exporter": 0}), "2 (dbms=2, exporter=0)"),
            ("1 2", "3"),
        ]
        for entry, expected in cases:
            with self.subTest(entry=entry), tempfile.TemporaryDirectory() as tmp_dir:
                result_dir = Path(tmp_dir)
                _write_result(result_dir, entry, None)
                self.assertEqual(sut_restarts.read_restart_summaries(result_dir), {_POD: expected})


class CollectRestartDetailsTest(unittest.TestCase):
    """Restart counts come from restarts.json; reasons from the describe log."""

    def test_no_restarts_yields_nothing(self) -> None:
        with tempfile.TemporaryDirectory() as tmp_dir:
            result_dir = Path(tmp_dir)
            _write_result(result_dir, "0 0", _describe())
            self.assertEqual(sut_restarts.collect_restart_details(result_dir), [])

    def test_oomkill_without_pvc_loses_data(self) -> None:
        with tempfile.TemporaryDirectory() as tmp_dir:
            result_dir = Path(tmp_dir)
            _write_result(result_dir, "1 0", _describe())
            details = sut_restarts.collect_restart_details(result_dir)
        self.assertEqual(len(details), 1)
        self.assertEqual((details[0].container, details[0].reason, details[0].data_volume), ("dbms", "OOMKilled", False))
        self.assertEqual(sut_restarts.summarize_reasons(details), {"OOMKilled": 1})

    def test_oomkill_with_pvc_keeps_data(self) -> None:
        with tempfile.TemporaryDirectory() as tmp_dir:
            result_dir = Path(tmp_dir)
            _write_result(result_dir, "1 0", _describe(with_pvc=True))
            details = sut_restarts.collect_restart_details(result_dir)
        self.assertTrue(details[0].data_volume)

    def test_missing_describe_log_is_unknown(self) -> None:
        with tempfile.TemporaryDirectory() as tmp_dir:
            result_dir = Path(tmp_dir)
            _write_result(result_dir, "2 0", None)
            details = sut_restarts.collect_restart_details(result_dir)
        self.assertEqual((details[0].reason, details[0].data_volume, details[0].restarts), ("unknown", None, 2))


class ReportRestartDetailTest(unittest.TestCase):
    """The report must surface the reason and the lost data, not just a count."""

    def test_health_summary_names_reason_and_lost_data(self) -> None:
        details = [sut_restarts.RestartDetail(pod=_POD, restarts=1, container="dbms", reason="OOMKilled", data_volume=False)]
        lines = report_writer._build_health_summary_lines(1, {}, details)
        restart_line = next(line for line in lines if "SUT container restarts" in line)
        self.assertIn("OOMKilled: 1", restart_line)
        self.assertIn("1 without a data volume", restart_line)

    def test_health_summary_without_details_keeps_old_line(self) -> None:
        lines = report_writer._build_health_summary_lines(0, {})
        self.assertIn("- SUT container restarts: none", lines)

    def test_connections_md_lists_reason_under_pod(self) -> None:
        with tempfile.TemporaryDirectory() as tmp_dir:
            result_dir = Path(tmp_dir)
            report_dir = result_dir / "report"
            report_dir.mkdir()
            _write_result(result_dir, "1 0", _describe())
            details = sut_restarts.collect_restart_details(result_dir)
            lines = report_writer._build_connections_md_lines(
                pd.DataFrame(), result_dir, report_dir, {_POD: "1 0"}, details,
            )
        pod_index = lines.index(f"* {_POD}: 1 0")
        self.assertIn("dbms: OOMKilled (exit 137)", lines[pod_index + 1])
        self.assertIn("on-disk state was lost", lines[pod_index + 1])
        self.assertIn("](../bexhoma-sut-", lines[pod_index + 1])
        self.assertNotIn("crashed instance", lines[pod_index + 1])

    def test_connections_md_links_previous_log(self) -> None:
        with tempfile.TemporaryDirectory() as tmp_dir:
            result_dir = Path(tmp_dir)
            report_dir = result_dir / "report"
            report_dir.mkdir()
            _write_result(result_dir, "1 0", _describe())
            previous_log = f"bexhoma-sut-postgresql-1-123-1-{_POD[-16:]}.dbms.previous.log"
            (result_dir / previous_log).write_text("PANIC: could not write to file\n")
            details = sut_restarts.collect_restart_details(result_dir)
            lines = report_writer._build_connections_md_lines(
                pd.DataFrame(), result_dir, report_dir, {_POD: "1 0"}, details,
            )
        self.assertEqual(details[0].previous_log, previous_log)
        pod_index = lines.index(f"* {_POD}: 1 0")
        self.assertIn(f"crashed instance: [{previous_log}](../{previous_log})", lines[pod_index + 1])


class PreviousPodLogTest(unittest.TestCase):
    """Only a restarted container has a previous instance whose log is fetched."""

    def _cluster(self) -> Kubernetes:
        cluster = Kubernetes.__new__(Kubernetes)
        cluster.exec = ClusterExec(cluster)
        cluster.api = ClusterApi(cluster)
        cluster.exec.kubectl = mock.Mock()
        cluster.exec.kubectl_result = mock.Mock()
        cluster.archive = ClusterArchive(cluster)
        return cluster

    def test_pod_log_previous_flag(self) -> None:
        cluster = self._cluster()
        cluster.api.pod_log("sut-pod", "dbms", previous=True)
        cluster.exec.kubectl.assert_called_once_with("logs sut-pod --container=dbms --previous --tail=-1")

    def test_restart_counts_per_container(self) -> None:
        cluster = self._cluster()
        cluster.exec.kubectl_result.side_effect = [KubectlResult(True, "dbms monitor-application", "", 0),
                                              KubectlResult(True, "1 0", "", 0)]
        self.assertEqual(cluster.api.get_pod_restart_counts("sut-pod"), {"dbms": 1, "monitor-application": 0})

    def test_restart_counts_of_vanished_pod(self) -> None:
        cluster = self._cluster()
        cluster.exec.kubectl_result.return_value = KubectlResult(
            False, "", 'Error from server (NotFound): pods "sut-pod" not found', 1)
        self.assertEqual(cluster.api.get_pod_restart_counts("sut-pod"), {})

    def test_unreadable_restart_counts_are_unknown(self) -> None:
        """A failed read is not "no restarts" (#1003)."""
        cluster = self._cluster()
        cluster.exec.kubectl_result.return_value = KubectlResult(False, "", "Unable to connect to the server", 1)
        self.assertIsNone(cluster.api.get_pod_restart_counts("sut-pod"))
        cluster.archive.store_pod_log = mock.Mock()
        cluster.archive.store_previous_pod_logs("sut-pod", number=1)
        cluster.archive.store_pod_log.assert_not_called()

    def test_stores_only_restarted_containers(self) -> None:
        cluster = self._cluster()
        cluster.api.get_pod_restart_counts = mock.Mock(return_value={"dbms": 1, "monitor-application": 0})
        cluster.api.get_terminated_containers = mock.Mock(return_value=set())
        cluster.archive.store_pod_log = mock.Mock()
        cluster.archive.store_previous_pod_logs("sut-pod", number=3)
        cluster.archive.store_pod_log.assert_called_once_with("sut-pod", "dbms", number=3, previous=True)

    def test_skips_terminated_containers(self) -> None:
        # a completed job pod (e.g. CockroachDB cluster-init) that restarted:
        # the kubelet has removed the previous instances, --previous is "not found"
        cluster = self._cluster()
        cluster.api.get_pod_restart_counts = mock.Mock(return_value={"cluster-init": 2})
        cluster.api.get_terminated_containers = mock.Mock(return_value={"cluster-init"})
        cluster.archive.store_pod_log = mock.Mock()
        cluster.archive.store_previous_pod_logs("init-pod", number=2)
        cluster.archive.store_pod_log.assert_not_called()

    def test_no_state_read_without_restarts(self) -> None:
        cluster = self._cluster()
        cluster.api.get_terminated_containers = mock.Mock()
        cluster.archive.store_pod_log = mock.Mock()
        cluster.archive.store_previous_pod_logs("sut-pod", counts={"dbms": 0})
        cluster.api.get_terminated_containers.assert_not_called()
        cluster.archive.store_pod_log.assert_not_called()

    def test_terminated_containers_by_kubectl(self) -> None:
        cluster = self._cluster()
        cluster.exec.kubectl.return_value = "cluster-init"
        self.assertEqual(cluster.api.get_terminated_containers("init-pod"), {"cluster-init"})
        cluster.exec.kubectl.return_value = None
        self.assertEqual(cluster.api.get_terminated_containers("init-pod"), set())


if __name__ == "__main__":
    unittest.main()
