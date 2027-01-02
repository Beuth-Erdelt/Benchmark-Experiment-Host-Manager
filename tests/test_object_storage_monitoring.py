"""
Tests of the metrics of object storage (#1070): which are collected for whom, and the tables of the summary.

Authors: Patrick K. Erdelt
Copyright (C) 2026 Patrick K. Erdelt
SPDX-License-Identifier: AGPL-3.0-or-later
See LICENSE for details.
"""
from __future__ import annotations

import ast
import os
import tempfile
import types
import unittest
from pathlib import Path
from unittest import mock

import pandas as pd

from bexhoma import environment, spec
from bexhoma import object_storage as s3
from bexhoma.collectors.base import CollectorBase
from bexhoma.configurations.base import SutConfiguration
from bexhoma.configurations.metrics import (MetricsCollector, application_metrics, apply_metric_override,
                                             switch_off_unserved)
from bexhoma.experiments.base import ExperimentBase
from bexhoma.export import report

from .object_storage_fakes import STORES
from .stubs import bare_cluster

REPO = Path(__file__).resolve().parent.parent
BUCKETS_ON_CEPH = "rook-ceph.ceph.rook.io/bucket"


def _monitor() -> dict:
    config = ast.literal_eval((REPO / "k8s-cluster.config").read_text(encoding="utf-8"))
    return config["credentials"]["k8s"]["monitor"]


def _configuration(store=None, provisioner=BUCKETS_ON_CEPH, support=True) -> SutConfiguration:
    """A configuration whose DBMS uses ``store`` (none: no object storage)."""
    cfg = object.__new__(SutConfiguration)
    cfg.configuration = "X-1"
    cfg.dockertemplate = {"object_storage": True} if store else {}
    api = mock.Mock()
    api.get_storage_class_info.return_value = {"provisioner": provisioner} if provisioner else {}
    api.get_ceph_gateway_metrics_support.return_value = support
    cfg.experiment = types.SimpleNamespace(
        args_dict={"request_object_store": store},
        cluster=types.SimpleNamespace(api=api, object_stores=s3.parse_stores(STORES)))
    return cfg


class NeedsTest(unittest.TestCase):
    """A metric that needs object storage is off where there is none, with the reason."""

    def test_unserved(self) -> None:
        both, gateway = {s3.NEEDS_OBJECT_STORAGE, s3.NEEDS_CEPH_GATEWAY}, {s3.NEEDS_CEPH_GATEWAY}
        for arguments, needs, reason in (
                ({}, both, "no object storage"),
                ({"store": "ceph"}, set(), ""),
                ({"store": "aws"}, gateway, "aws"),
                ({"store": "ceph", "provisioner": "other/bucket"}, gateway, "other/bucket"),
                ({"store": "ceph", "provisioner": ""}, gateway, "unknown provisioner"),
                ({"store": "ceph", "support": False}, gateway, "has no metrics"),
                ({"store": "ceph", "support": None}, gateway, "could not be asked")):
            with self.subTest(arguments):
                unserved = _configuration(**arguments).unserved_metric_needs()
                self.assertEqual(set(unserved), needs)
                for text in unserved.values():
                    self.assertIn(reason, text)

    def test_without_a_bucket_nothing_is_asked(self) -> None:
        cfg = _configuration()
        cfg.unserved_metric_needs()
        self.assertEqual(cfg.experiment.cluster.api.mock_calls, [])

    def test_switched_off_even_when_asked_for(self) -> None:
        metric = apply_metric_override("m", {"active": False, "needs": "ceph_rgw"}, {"m": True})
        self.assertTrue(switch_off_unserved(dict(metric), {})["active"])
        self.assertTrue(switch_off_unserved({"active": True}, {"ceph_rgw": "x"})["active"])
        metric = switch_off_unserved(metric, {"ceph_rgw": "no bucket"})
        self.assertEqual((metric["active"], metric["inactive_reason"]), (False, "no bucket"))

    def test_gateway_support_is_asked_once(self) -> None:
        for answer, expected in (([{"value": [0, "8"]}], True), ([], False), (RuntimeError("boom"), None)):
            with self.subTest(expected):
                cluster = bare_cluster()
                cluster.components = types.SimpleNamespace(get_dashboard_pod_name=lambda: "dashboard")
                side_effect = answer if isinstance(answer, Exception) else [answer]
                with mock.patch.object(environment, "_prometheus_url", return_value="http://p/api/v1/"), \
                        mock.patch.object(environment, "_query_prometheus", side_effect=side_effect) as query:
                    self.assertIs(cluster.api.get_ceph_gateway_metrics_support(), expected)
                    self.assertIs(cluster.api.get_ceph_gateway_metrics_support(), expected)
                    self.assertEqual(query.call_count, 1)


class DefinitionsTest(unittest.TestCase):
    """The definitions in k8s-cluster.config."""

    def test_gateways(self) -> None:
        metrics = {key: m for key, m in _monitor()["metrics"].items() if m.get("needs")}
        self.assertEqual(set(metrics), set(report._CEPH_GATEWAY_METRICS))
        self.assertLessEqual(set(metrics), set(CollectorBase.SHARED_METRICS))
        for key, metric in metrics.items():
            with self.subTest(key):
                self.assertEqual(metric["needs"], s3.NEEDS_CEPH_GATEWAY)
                self.assertTrue(environment._metric_series_names(metric["query"]))
                self.assertIn('{instance!=""}', metric["query"].format())

    def test_dbms_counters(self) -> None:
        for name, sets, keys in (
                ("clickhouse", ["clickhouse"], ["read", "write", "read_requests", "write_requests", "cache_read"]),
                ("starrocks", ["starrocks", "starrocks_shared_data"],
                 ["cache_read", "read", "write", "read_requests", "objects_written"]),
                ("starrocks", ["starrocks", "starrocks_external_files"], ["cache_read", "files_read"])):
            with self.subTest(sets):
                metrics, unknown = application_metrics(sets, _monitor())
                self.assertEqual(unknown, [])
                needing = [key for key, metric in metrics.items() if metric.get("needs") == s3.NEEDS_OBJECT_STORAGE]
                self.assertEqual(needing, [f"{name}_s3_{key}" for key in keys])
                # the summary shows the first five of a DBMS: they stay what they were
                self.assertFalse(set(needing) & set(list(metrics)[:5]))

    def test_environment_and_spec(self) -> None:
        cluster = types.SimpleNamespace(config={"credentials": {"k8s": {"monitor": _monitor()}}})
        with mock.patch.object(environment, "_available_series", return_value=(None, "")):
            described = environment.collect_monitoring_metrics(cluster)
        self.assertEqual(described["hardware"]["ceph_rgw_put"]["needs"], s3.NEEDS_CEPH_GATEWAY)
        with self.assertRaisesRegex(spec.SpecError, "object storage"):
            spec._validate_metrics({"monitoring": described}, ["ceph_rgw_put"], ["nvme"])


def _connection(name, bucket=True, jobs=False, active=True) -> dict:
    metrics = {
        "total_network_rx": {"type": "cluster", "active": True, "metric": "counter", "title": "Rx", "query": "a"},
        "x_s3_read": {"type": "application", "active": active, "metric": "counter", "title": "S3 Read [MiB]",
                      "needs": "object_storage", "query": "b"},
    }
    if not active:
        metrics["x_s3_read"]["inactive_reason"] = "the SUT uses no object storage"
    connection = {"name": name, "monitoring": {"metrics": metrics}, "storage_monitoring": {"reason": "ephemeral"}}
    if bucket:
        connection["object_storage"] = {"store": "ceph", "jobs": jobs}
    return connection


class ApplicationMetricsTest(unittest.TestCase):
    """A DBMS names one or several sets of application metrics."""

    CONFIG = ast.literal_eval((REPO / "k8s-cluster.config").read_text(encoding="utf-8"))
    MONITOR = CONFIG["credentials"]["k8s"]["monitor"]
    WITH_TABLES = {"starrocks_s3_read", "starrocks_s3_write", "starrocks_s3_read_requests", "starrocks_s3_objects_written"}

    def _collected(self, monitoring, bucket=True):
        """Keys of the active S3 metrics of a connection, all definitions, and what was printed."""
        cfg = mock.Mock(configuration="SR-1", dockertemplate={"monitor": monitoring}, deployment_infos={"statefulset": {}},
                        components_off=set())
        cfg.set_metric_of_config_default = lambda metric, **values: metric.format()
        connection = {"monitoring": {"metrics": {}}, "worker": {}}
        with mock.patch("builtins.print") as printed:
            MetricsCollector(cfg)._add_application_metrics(
                connection, self.MONITOR, dict(host="", gpuid="", schema="", database=""), {},
                {} if bucket else {"object_storage": "the SUT uses no object storage"})
        metrics = connection["monitoring"]["metrics"]
        active = {key for key, metric in metrics.items() if metric["active"] and metric.get("needs")}
        return active, metrics, str(printed.call_args_list)

    def test_metrics_follow_the_use_of_the_bucket(self) -> None:
        for dbms, bucket, expected in (
                ("StarRocksS3", True, self.WITH_TABLES | {"starrocks_s3_cache_read"}),
                ("StarRocks", True, {"starrocks_s3_files_read", "starrocks_s3_cache_read"}),
                ("StarRocks", False, set())):
            with self.subTest(dbms, bucket=bucket):
                active, metrics, printed = self._collected(self.CONFIG["dockers"][dbms]["monitor"], bucket)
                self.assertEqual(active, expected)
                self.assertTrue(metrics["starrocks_query_rate"]["active"])
                self.assertTrue(all(metric["component"] == "sut" for metric in metrics.values()))
                self.assertNotIn("not found", printed)
        self.assertEqual(metrics["starrocks_s3_files_read"]["query"],
                         'sum(starrocks_be_io_read_bytes{tag="NONE"})/1024/1024')

    def test_one_name(self) -> None:
        _, metrics, _ = self._collected({"sut": {"metrics": "mysql"}})
        self.assertEqual(set(metrics), set(self.MONITOR["mysql"]["metrics"]))

    def test_unknown_set_is_named(self) -> None:
        _, metrics, printed = self._collected({"sut": {"metrics": ["mysql", "nothing"]}})
        self.assertEqual(set(metrics), set(self.MONITOR["mysql"]["metrics"]))
        self.assertIn("type nothing not found", printed)
        self.assertEqual(self._collected({"sut": {"metrics": "nothing"}})[1], {})

    def test_sets_in_the_repository(self) -> None:
        """Every set exists, and no metric is in two sets of the same component."""
        for dbms, docker in self.CONFIG["dockers"].items():
            for component, monitoring in (docker.get("monitor") or {}).items():
                if not isinstance(monitoring, dict):
                    continue
                with self.subTest(dbms, component=component):
                    names = monitoring["metrics"]
                    names = [names] if isinstance(names, str) else names
                    self.assertLessEqual(set(names), set(self.MONITOR))
                    keys = [key for name in names for key in self.MONITOR[name]["metrics"]]
                    self.assertEqual(len(keys), len(set(keys)))

    def test_definitions_are_not_changed(self) -> None:
        before = repr(self.MONITOR)
        self._collected(self.CONFIG["dockers"]["StarRocks"]["monitor"], bucket=False)
        self.assertEqual(repr(self.MONITOR), before)


class TableTest(unittest.TestCase):
    """The table Object Storage I/O."""

    SERIES = {
        "total_network_rx": {"X-1-1-1-1": [10.0, 10.0, 110.0], "X-1-1-2-1": [0.0, 5.0, 7.0], "Y-1-1-1-1": [0.0, 1.0, 2.0]},
        "x_s3_read": {"X-1-1-1-1": [0.0, 40.0, 90.0], "X-1-1-2-1": [0.0, 1.0, 3.0]},
    }

    def _section(self, connections, component="benchmarking", short=()):
        with tempfile.TemporaryDirectory() as folder:
            Path(folder, "connections.config").write_text(repr(connections), encoding="utf-8")
            experiment = object.__new__(ExperimentBase)
            experiment.evaluator = types.SimpleNamespace(
                path=folder + os.sep,
                get_monitoring_metric=lambda metric, component: pd.DataFrame(self.SERIES.get(metric, {})))
            return experiment._object_storage_io_section(component, "SUT", set(short))

    def test_only_connections_with_a_bucket(self) -> None:
        connections = [_connection("X-1-1-1-1"), _connection("X-1-1-2-1"), _connection("Y-1-1-1-1", bucket=False)]
        section, = self._section(connections)
        self.assertEqual(section.heading, "Object Storage I/O: SUT")
        self.assertTrue(section.key.startswith(report.MONITORING_KEY_PREFIX))
        # no disk metrics here: a column without data is left out
        self.assertEqual(list(section.dataframe.columns), ["Network Rx [MiB]", "S3 Read [MiB]"])
        self.assertEqual(section.dataframe.loc["X-1-1-1-1"].tolist(), [100.0, 90.0])
        self.assertEqual(list(section.dataframe.index), ["X-1-1-1-1", "X-1-1-2-1"])
        self.assertEqual(self._section([_connection("Y-1-1-1-1", bucket=False)]), [])

    def test_clients_only_when_they_use_the_bucket(self) -> None:
        self.assertEqual(self._section([_connection("X-1-1-1-1")], "benchmarker"), [])
        self.assertEqual(len(self._section([_connection("X-1-1-1-1", jobs=True)], "benchmarker")), 1)

    def test_short_phase(self) -> None:
        connections = [_connection("X-1-1-1-1"), _connection("X-1-1-2-1")]
        section, = self._section(connections, short=["X-1-1-2-1"])
        self.assertEqual(section.dataframe["Network Rx [MiB]"].tolist(), ["100.00", "n/a"])

    def test_reason_is_not_the_one_of_the_volume(self) -> None:
        connections = [_connection("X-1-1-1-1", bucket=False, active=False)]
        self.assertEqual(report._inactive_connections(connections, "x_s3_read"),
                         {"X-1-1-1-1": "the SUT uses no object storage"})

    def test_gateways_in_the_report(self) -> None:
        definitions = {"ceph_rgw_put": {"title": "Put", "metric": "counter", "type": "cluster", "active": True}}
        evaluator = types.SimpleNamespace(
            get_monitoring_metric=lambda metric, component: pd.DataFrame({"X-1-1-1-1": [5.0, 25.0]}))
        section = report._build_ceph_storage_section(
            evaluator, [_connection("X-1-1-1-1")], definitions, {"benchmarking": "SUT"},
            metrics=report._CEPH_GATEWAY_METRICS, heading="Ceph Object Gateways",
            description=report._CEPH_GATEWAY_DESCRIPTION)
        self.assertEqual(section.heading, "Ceph Object Gateways")
        self.assertEqual(section.children[0].dataframe.loc["X-1-1-1-1", "Put"], 20.0)


if __name__ == "__main__":
    unittest.main()
