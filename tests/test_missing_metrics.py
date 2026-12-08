"""
Unit tests for :mod:`bexhoma.missing_metrics`.

Authors: Patrick K. Erdelt
Copyright (C) 2026 Patrick K. Erdelt
SPDX-License-Identifier: AGPL-3.0-or-later
See LICENSE for details.
"""
from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from bexhoma import missing_metrics, report_writer

_URL = "http://bexhoma-service-monitoring-default.perdelt.svc.cluster.local:9090/api/v1/query_range"
_LINE = ('ERROR:root:Metrics missing for CPU Memory (sum(container_memory_working_set_bytes{container="dbms"}))'
         f': {_URL}')
_LINE_CONNECTION = ('ERROR:root:Metrics missing for CPU Throttle (sum(rate(x[1m]))) for connection '
                    f'postgresql-1-1-1-1-1: {_URL}')


class ParseMissingMetricsTest(unittest.TestCase):
    """The dbmsbenchmarker log line is split into title, query and connection."""

    def test_title_and_query(self) -> None:
        [entry] = missing_metrics.parse_missing_metrics("noise\n" + _LINE + "\n" + _URL + "\n", "a.log")
        self.assertEqual(entry.title, "CPU Memory")
        self.assertEqual(entry.query, 'sum(container_memory_working_set_bytes{container="dbms"})')
        self.assertEqual(entry.connection, "")
        self.assertEqual(entry.source, "a.log")

    def test_connection(self) -> None:
        [entry] = missing_metrics.parse_missing_metrics(_LINE_CONNECTION)
        self.assertEqual((entry.title, entry.query, entry.connection), ("CPU Throttle", "sum(rate(x[1m]))", "postgresql-1-1-1-1-1"))

    def test_repeated_message_counts_once(self) -> None:
        self.assertEqual(len(missing_metrics.parse_missing_metrics(_LINE + "\n" + _LINE)), 1)

    def test_label_without_query_is_kept_whole(self) -> None:
        [entry] = missing_metrics.parse_missing_metrics("ERROR:root:Metrics missing for CPU")
        self.assertEqual(entry.title, "CPU")

    def test_logger_of_dbmsbenchmarker_0_19(self) -> None:
        # DBMSBenchmarker 0.19.0 logs to its module logger; older result folders have ERROR:root:
        for line in [_LINE, _LINE_CONNECTION]:
            new = line.replace('ERROR:root:', 'ERROR:dbmsbenchmarker.monitor:')
            self.assertEqual(missing_metrics.parse_missing_metrics(new), missing_metrics.parse_missing_metrics(line))
        failed = FailedRequestTest._ERROR.replace('ERROR:root:', 'ERROR:dbmsbenchmarker.monitor:')
        [entry] = missing_metrics.parse_missing_metrics(failed)
        self.assertEqual((entry.title, entry.connection, entry.failed), ("CPU Throttle", "pg-1", True))

    def test_clean_log(self) -> None:
        self.assertEqual(missing_metrics.parse_missing_metrics("Fetch metric interval 1 to 2 = 1 s span\n"), [])

    def test_title_with_parentheses(self) -> None:
        line = ('ERROR:root:Metrics missing for Max Transaction Duration (WAL Wait) '
                '(max(pg_stat_activity_max_tx_duration{wait_event=~"WALWrite|WalSync"})) '
                f'for connection pgduckdb-1-1-1-1: {_URL}')
        [entry] = missing_metrics.parse_missing_metrics(line)
        self.assertEqual(entry.title, "Max Transaction Duration (WAL Wait)")
        self.assertEqual(entry.query, 'max(pg_stat_activity_max_tx_duration{wait_event=~"WALWrite|WalSync"})')
        self.assertEqual(entry.connection, "pgduckdb-1-1-1-1")

    def test_component_comes_from_the_log_name(self) -> None:
        fetch_log = missing_metrics.fetch_log_name("pgduckdb-1-1-1-1", "datagenerator")
        [entry] = missing_metrics.parse_missing_metrics(_LINE, fetch_log)
        self.assertEqual(entry.component, "datagenerator")
        [entry] = missing_metrics.parse_missing_metrics(_LINE, "bexhoma-benchmarker-x-1-abc.dbmsbenchmarker.log")
        self.assertEqual(entry.component, "benchmarking")


class FailedRequestTest(unittest.TestCase):
    """A request that raised (Prometheus unreachable, HTTP error) writes no file, and is never excused."""

    _ERROR = ('ERROR:root:Caught an error fetching CPU Throttle (sum(rate(x[1m]))) for connection pg-1: '
              "HTTPConnectionPool(host='x', port=9090): Max retries exceeded (Caused by NewConnectionError(...))")

    def test_parsed_as_failed(self) -> None:
        [entry] = missing_metrics.parse_missing_metrics(self._ERROR + "\nTraceback (most recent call last):\n")
        self.assertEqual((entry.title, entry.query, entry.connection, entry.failed),
                         ("CPU Throttle", "sum(rate(x[1m]))", "pg-1", True))
        [entry] = missing_metrics.parse_missing_metrics(_LINE_CONNECTION)
        self.assertFalse(entry.failed)

    def test_not_excused_by_sparse_or_optional(self) -> None:
        connections = [{"name": "pg-1", "monitoring": {"metrics": {
            "throttle": {"title": "CPU Throttle", "sparse": True}}}}]
        with tempfile.TemporaryDirectory() as tmp_dir:
            result_dir = Path(tmp_dir)
            (result_dir / "connections.config").write_text(repr(connections))
            (result_dir / missing_metrics.fetch_log_name("pg-1", "datagenerator")).write_text(self._ERROR)
            [entry] = missing_metrics.collect_missing_metrics(result_dir, ["datagenerator"])
        self.assertEqual((entry.expected, entry.warning, entry.failed), ("", "", True))


class CollectMissingMetricsTest(unittest.TestCase):
    """Both the dashboard-pod fetch logs and the benchmarker pod logs are scanned."""

    def test_both_sources(self) -> None:
        with tempfile.TemporaryDirectory() as tmp_dir:
            result_dir = Path(tmp_dir)
            (result_dir / missing_metrics.fetch_log_name("PostgreSQL-1-1-1", "benchmarking")).write_text(_LINE)
            (result_dir / "bexhoma-benchmarker-postgresql-1-123-1-1-1-qp9nt.dbmsbenchmarker.log").write_text(_LINE_CONNECTION)
            (result_dir / "bexhoma-sut-postgresql-1-123-1-abc.dbms.log").write_text(_LINE)
            missing = missing_metrics.collect_missing_metrics(result_dir)
        self.assertEqual([entry.source for entry in missing], [
            "bexhoma-benchmarker-postgresql-1-123-1-1-1-qp9nt.dbmsbenchmarker.log",
            "bexhoma-metrics-PostgreSQL-1-1-1-benchmarking.log",
        ])

    def test_gap_logged_by_both_processes_counts_once(self) -> None:
        def line(connection: str) -> str:
            return ('ERROR:root:Metrics missing for Locks (sum(x{wait_event_type="Lock"})) '
                    f'for connection {connection}: {_URL}')
        with tempfile.TemporaryDirectory() as tmp_dir:
            result_dir = Path(tmp_dir)
            (result_dir / missing_metrics.fetch_log_name("pgduckdb-1-1-1-1", "benchmarking")).write_text(
                line("pgduckdb-1-1-1-1"))
            (result_dir / "bexhoma-benchmarker-pgduckdb-1-123-1-1-1-cwkhp.dbmsbenchmarker.log").write_text(
                line("pgduckdb-1-1-1-1-1"))
            missing = missing_metrics.collect_missing_metrics(result_dir)
        self.assertEqual([entry.source for entry in missing], ["bexhoma-metrics-pgduckdb-1-1-1-1-benchmarking.log"])

    def test_same_metric_in_two_phases_is_kept_twice(self) -> None:
        with tempfile.TemporaryDirectory() as tmp_dir:
            result_dir = Path(tmp_dir)
            for component in ("loading", "benchmarking"):
                (result_dir / missing_metrics.fetch_log_name("PostgreSQL-1-1-1", component)).write_text(_LINE)
            missing = missing_metrics.collect_missing_metrics(result_dir)
        self.assertEqual(sorted(entry.component for entry in missing), ["benchmarking", "loading"])

    def test_expected_gaps_carry_their_reason(self) -> None:
        connections = [{"name": "pg", "monitoring": {"metrics": {
            "throttle": {"title": "CPU Throttle", "sparse": True},
            "memory": {"title": "CPU Memory"},
        }}}]
        with tempfile.TemporaryDirectory() as tmp_dir:
            result_dir = Path(tmp_dir)
            (result_dir / "connections.config").write_text(repr(connections))
            (result_dir / missing_metrics.fetch_log_name("pg-1", "datagenerator")).write_text(_LINE)
            (result_dir / missing_metrics.fetch_log_name("pg-1", "loader")).write_text(_LINE_CONNECTION)
            (result_dir / missing_metrics.fetch_log_name("pg-1", "benchmarking")).write_text(_LINE)
            missing = missing_metrics.collect_missing_metrics(result_dir, ["datagenerator"])
        expected = {(entry.component, entry.title): entry.expected for entry in missing}
        self.assertEqual(expected, {
            ("datagenerator", "CPU Memory"): missing_metrics.EXPECTED_DATA_PREEXISTING,
            ("loader", "CPU Throttle"): missing_metrics.EXPECTED_SPARSE,
            ("benchmarking", "CPU Memory"): "",
        })

    def test_optional_component_that_ran_is_not_pre_existing(self) -> None:
        """A data generator with CPU data ran (-xrd): its gaps are judged like any other.

        One that left no CPU data either did not run: the data was pre-existing.
        """
        connections = [{"name": "pg", "monitoring": {"metrics": {
            "total_cpu_util": {"title": "CPU Utilization"},
            "throttle": {"title": "CPU Throttle", "sparse": True},
            "fs_write": {"title": "FS Write", "activity_dependent": "total_cpu_util"},
        }}}]

        def line(title: str, connection: str) -> str:
            return f'ERROR:root:Metrics missing for {title} (sum(x)) for connection {connection}: {_URL}'
        with tempfile.TemporaryDirectory() as tmp_dir:
            result_dir = Path(tmp_dir)
            (result_dir / "connections.config").write_text(repr(connections))
            # pg-1: the generator ran, only throttling and disk writes have no series
            (result_dir / missing_metrics.fetch_log_name("pg-1", "datagenerator")).write_text(
                line("CPU Throttle", "pg-1") + "\n" + line("FS Write", "pg-1"))
            # pg-2: the generator left no trace, CPU utilization is missing too
            (result_dir / missing_metrics.fetch_log_name("pg-2", "datagenerator")).write_text(
                "\n".join(line(title, "pg-2") for title in ("CPU Utilization", "CPU Throttle", "FS Write")))
            missing = missing_metrics.collect_missing_metrics(result_dir, ["datagenerator"])
        reasons = {(entry.connection, entry.title): (entry.expected, entry.warning) for entry in missing}
        self.assertEqual(reasons, {
            ("pg-1", "CPU Throttle"): (missing_metrics.EXPECTED_SPARSE, ""),
            ("pg-1", "FS Write"): ("", missing_metrics.WARNING_NO_ACTIVITY),
            ("pg-2", "CPU Utilization"): (missing_metrics.EXPECTED_DATA_PREEXISTING, ""),
            ("pg-2", "CPU Throttle"): (missing_metrics.EXPECTED_DATA_PREEXISTING, ""),
            ("pg-2", "FS Write"): (missing_metrics.EXPECTED_DATA_PREEXISTING, ""),
        })

    def test_sparse_components_only_excuse_the_listed_components(self) -> None:
        connections = [{"name": "pg", "monitoring": {"metrics": {
            "memory": {"title": "CPU Memory", "sparse_components": ["loader", "benchmarker"]},
        }}}]
        with tempfile.TemporaryDirectory() as tmp_dir:
            result_dir = Path(tmp_dir)
            (result_dir / "connections.config").write_text(repr(connections))
            for component in ("loader", "benchmarker", "loading", "benchmarking"):
                (result_dir / missing_metrics.fetch_log_name("pg-1", component)).write_text(_LINE)
            missing = missing_metrics.collect_missing_metrics(result_dir)
        expected = {entry.component: entry.expected for entry in missing}
        self.assertEqual(expected, {
            "loader": missing_metrics.EXPECTED_SPARSE,
            "benchmarker": missing_metrics.EXPECTED_SPARSE,
            "loading": "",
            "benchmarking": "",
        })

    def test_an_activity_dependent_gap_is_a_warning_when_the_pods_were_scraped(self) -> None:
        """Filesystem I/O of a worker without disk I/O: CPU has data, so the pods were scraped."""
        metrics = {
            "cpu": {"title": "CPU", "active": True},
            "fs_read": {"title": "FS Read", "activity_dependent": "cpu", "sparse_components": ["loader"]},
        }
        connections = [{"name": "kv", "monitoring": {"metrics": metrics, "metrics_worker": metrics}}]
        def gap(title: str) -> str:
            return f"ERROR:root:Metrics missing for {title} (sum(x)) for connection kv-1: {_URL}\n"
        with tempfile.TemporaryDirectory() as tmp_dir:
            result_dir = Path(tmp_dir)
            (result_dir / "connections.config").write_text(repr(connections))
            # scraped: only the filesystem metric is missing
            (result_dir / missing_metrics.fetch_log_name("kv-1", "workerloading")).write_text(gap("FS Read"))
            # not scraped: CPU is missing as well
            (result_dir / missing_metrics.fetch_log_name("kv-1", "loading")).write_text(gap("FS Read") + gap("CPU"))
            # a client: sparse for it, so expected, not a warning
            (result_dir / missing_metrics.fetch_log_name("kv-1", "loader")).write_text(gap("FS Read"))
            missing = missing_metrics.collect_missing_metrics(result_dir)
        verdict = {(entry.component, entry.title): (entry.expected, entry.warning) for entry in missing}
        self.assertEqual(verdict, {
            ("workerloading", "FS Read"): ("", missing_metrics.WARNING_NO_ACTIVITY),
            ("loading", "FS Read"): ("", ""),
            ("loading", "CPU"): ("", ""),
            ("loader", "FS Read"): (missing_metrics.EXPECTED_SPARSE, ""),
        })

    def test_an_inactive_reference_metric_does_not_excuse_a_gap(self) -> None:
        metrics = {"cpu": {"title": "CPU", "active": False},
                   "fs_read": {"title": "FS Read", "activity_dependent": "cpu"}}
        with tempfile.TemporaryDirectory() as tmp_dir:
            result_dir = Path(tmp_dir)
            (result_dir / "connections.config").write_text(repr([{"name": "kv", "monitoring": {"metrics": metrics}}]))
            (result_dir / missing_metrics.fetch_log_name("kv-1", "loading")).write_text(
                f"ERROR:root:Metrics missing for FS Read (sum(x)) for connection kv-1: {_URL}\n")
            missing = missing_metrics.collect_missing_metrics(result_dir)
        self.assertEqual([entry.warning for entry in missing], [""])

    def test_a_reference_inactive_in_another_connection_does_not_excuse_a_gap(self) -> None:
        """The activity map is by title: CPU disabled anywhere means no evidence anywhere."""
        active = {"cpu": {"title": "CPU", "active": True},
                  "fs_read": {"title": "FS Read", "activity_dependent": "cpu"}}
        inactive = {"cpu": {"title": "CPU", "active": False},
                    "fs_read": {"title": "FS Read", "activity_dependent": "cpu"}}
        connections = [{"name": "a", "monitoring": {"metrics": active}},
                       {"name": "b", "monitoring": {"metrics": inactive}}]
        with tempfile.TemporaryDirectory() as tmp_dir:
            result_dir = Path(tmp_dir)
            (result_dir / "connections.config").write_text(repr(connections))
            (result_dir / missing_metrics.fetch_log_name("b-1", "loading")).write_text(
                f"ERROR:root:Metrics missing for FS Read (sum(x)) for connection b-1: {_URL}\n")
            missing = missing_metrics.collect_missing_metrics(result_dir)
        self.assertEqual([entry.warning for entry in missing], [""])

    def test_a_benchmarker_gap_finds_the_deduplicated_reference_gap(self) -> None:
        """Both logs miss CPU, only the benchmarker misses FS Read: still a failure, not a warning."""
        metrics = {"cpu": {"title": "CPU", "active": True},
                   "fs_read": {"title": "FS Read", "activity_dependent": "cpu"}}
        def gap(title: str, connection: str) -> str:
            return f"ERROR:root:Metrics missing for {title} (sum(x)) for connection {connection}: {_URL}\n"
        with tempfile.TemporaryDirectory() as tmp_dir:
            result_dir = Path(tmp_dir)
            (result_dir / "connections.config").write_text(repr([{"name": "pg", "monitoring": {"metrics": metrics}}]))
            (result_dir / missing_metrics.fetch_log_name("pg-1-1-1-1", "benchmarking")).write_text(
                gap("CPU", "pg-1-1-1-1"))
            (result_dir / "bexhoma-benchmarker-pg-1-123-1-1-1-cwkhp.dbmsbenchmarker.log").write_text(
                gap("CPU", "pg-1-1-1-1-1") + gap("FS Read", "pg-1-1-1-1-1"))
            missing = missing_metrics.collect_missing_metrics(result_dir)
        verdict = {(entry.title, entry.connection): entry.warning for entry in missing}
        self.assertEqual(verdict, {("CPU", "pg-1-1-1-1"): "", ("FS Read", "pg-1-1-1-1-1"): ""})

    def test_gaps_in_short_windows_are_expected(self) -> None:
        """A gap is expected below the window the component needs at the scrape interval (30 s)."""
        windows = {("pg-1", "benchmarking"): 11, ("pg-2", "benchmarking"): 45,
                   ("pg-1", "benchmarker"): 45, ("pg-2", "benchmarker"): 600}
        with tempfile.TemporaryDirectory() as tmp_dir:
            result_dir = Path(tmp_dir)
            def gap(connection: str) -> str:
                return f"ERROR:root:Metrics missing for CPU (sum(x)) for connection {connection}: {_URL}"
            for (connection, component), window in windows.items():
                (result_dir / missing_metrics.fetch_log_name(connection, component)).write_text(
                    f"### python metrics.py\nInterval length {window}s\n{gap(connection)}\n")
            # an old log without the Interval length line
            (result_dir / missing_metrics.fetch_log_name("pg-3", "benchmarking")).write_text(gap("pg-3"))
            missing = missing_metrics.collect_missing_metrics(result_dir, scrape_interval=30)
            without_interval = missing_metrics.collect_missing_metrics(result_dir)
        expected = {(entry.connection.split("-")[1], entry.component): entry.expected for entry in missing}
        short = missing_metrics.EXPECTED_SHORT_PHASE
        self.assertEqual(expected, {
            ("1", "benchmarking"): short,     # SUT: 11 s < 1.2 x 30
            ("2", "benchmarking"): "",        # SUT: 45 s measurable
            ("1", "benchmarker"): short,      # job: 45 s < 2 x 30
            ("2", "benchmarker"): "",         # job: 600 s, a real gap
            ("3", "benchmarking"): "",        # no Interval length line: as before
        })
        self.assertTrue(all(entry.expected == "" for entry in without_interval))

    def test_gaps_of_short_lived_job_pods_are_expected(self) -> None:
        """A loader inside a long loading window counts by the time its pods ran (scoped: 36 s, rate: 60 s)."""
        def connection(name: str, sensor: list) -> dict:
            return {"name": name, "monitoring": {}, "hostsystem": {"loading_timespans": {"sensor": sensor}}}
        connections = [
            connection("pg-1", [(1000, 1017), (1001, 1018)]),  # 18 s
            connection("pg-2", [(1000, 1040)]),                # 40 s
            connection("pg-3", []),                            # no times stored
        ]
        def gap(title: str, query: str, name: str) -> str:
            return f"ERROR:root:Metrics missing for {title} ({query}) for connection {name}: {_URL}"
        with tempfile.TemporaryDirectory() as tmp_dir:
            result_dir = Path(tmp_dir)
            (result_dir / "connections.config").write_text(repr(connections))
            for name in ("pg-1", "pg-2", "pg-3"):
                lines = [gap("Memory", "sum(container_memory_working_set_bytes{})", name),
                         gap("CPU Utilization", "sum(irate(container_cpu_usage_seconds_total{}[5m]))", name)]
                for component in ("loader", "loading"):
                    (result_dir / missing_metrics.fetch_log_name(name, component)).write_text(
                        "### python metrics.py\nInterval length 153s\n" + "\n".join(lines) + "\n")
            missing = missing_metrics.collect_missing_metrics(result_dir, scrape_interval=30, jobs_scoped=True)
        expected = {(entry.connection, entry.component, entry.title): entry.expected for entry in missing}
        job = missing_metrics.EXPECTED_SHORT_JOB
        self.assertEqual(expected, {
            ("pg-1", "loader", "Memory"): job,              # 18 s < 36 s
            ("pg-1", "loader", "CPU Utilization"): job,     # 18 s < 60 s
            ("pg-2", "loader", "Memory"): "",               # 40 s: one scrape landed
            ("pg-2", "loader", "CPU Utilization"): job,     # 40 s < 60 s: irate needs two
            ("pg-3", "loader", "Memory"): "",               # window counts: 153 s
            ("pg-3", "loader", "CPU Utilization"): "",
            ("pg-1", "loading", "Memory"): "",              # the SUT runs all the window
            ("pg-1", "loading", "CPU Utilization"): "",
            ("pg-2", "loading", "Memory"): "",
            ("pg-2", "loading", "CPU Utilization"): "",
            ("pg-3", "loading", "Memory"): "",
            ("pg-3", "loading", "CPU Utilization"): "",
        })

    def test_fetch_window(self) -> None:
        with tempfile.TemporaryDirectory() as tmp_dir:
            log = Path(tmp_dir) / "bexhoma-metrics-pg-1-loader.log"
            self.assertIsNone(missing_metrics.fetch_window(log))
            log.write_text("### python metrics.py\nInterval length 118s\nMetric total_cpu_util\n")
            self.assertEqual(missing_metrics.fetch_window(log), 118)
            log.write_text("### python metrics.py\n")
            self.assertIsNone(missing_metrics.fetch_window(log))

    def test_fetch_logs_have_their_own_files_md_group(self) -> None:
        with tempfile.TemporaryDirectory() as tmp_dir:
            result_dir = Path(tmp_dir)
            (result_dir / missing_metrics.fetch_log_name("PostgreSQL-1-1-1", "benchmarking")).write_text("x")
            groups = report_writer._group_result_files(result_dir)
        self.assertEqual([path.name for path in groups["metrics-fetch"]], ["bexhoma-metrics-PostgreSQL-1-1-1-benchmarking.log"])


class HealthSummaryTest(unittest.TestCase):
    """index.md's Health Summary names missing metrics, or says there are none."""

    def test_missing_metrics_are_named(self) -> None:
        missing = missing_metrics.parse_missing_metrics(_LINE + "\n" + _LINE_CONNECTION, "a.log")
        lines = report_writer._build_health_summary_lines(0, {}, None, missing)
        line = next(line for line in lines if "Missing monitoring metrics" in line)
        self.assertIn(": 2 (CPU Memory, CPU Throttle)", line)
        self.assertIn("monitoring.md", line)

    def test_expected_gaps_get_their_own_line(self) -> None:
        missing = [missing_metrics.MissingMetric("a.log", "CPU Memory", component="datagenerator",
                                                 expected=missing_metrics.EXPECTED_DATA_PREEXISTING)]
        lines = report_writer._build_health_summary_lines(0, {}, None, missing)
        self.assertIn("- Missing monitoring metrics: none", lines)
        self.assertTrue(any(line.startswith("- Expected monitoring gaps: 1 (data pre-existing)") for line in lines))

    def test_none_missing(self) -> None:
        self.assertIn("- Missing monitoring metrics: none", report_writer._build_health_summary_lines(0, {}, None, []))

    def test_no_line_without_monitoring(self) -> None:
        lines = report_writer._build_health_summary_lines(0, {})
        self.assertFalse(any("monitoring metrics" in line for line in lines))


def _gap(title: str, query: str, connection: str) -> str:
    return f"ERROR:root:Metrics missing for {title} ({query}) for connection {connection}: {_URL}"


class BoundariesTest(unittest.TestCase):
    """Limits of the expected gaps: a window or job lifetime equal to the threshold is measurable (#1059)."""

    def collect(self, connections: list, logs: dict, **kwargs) -> dict:
        with tempfile.TemporaryDirectory() as tmp_dir:
            result_dir = Path(tmp_dir)
            (result_dir / "connections.config").write_text(repr(connections))
            for (connection, component), (window, lines) in logs.items():
                (result_dir / missing_metrics.fetch_log_name(connection, component)).write_text(
                    f"### python metrics.py\nInterval length {window}s\n" + "\n".join(lines) + "\n")
            missing = missing_metrics.collect_missing_metrics(result_dir, scrape_interval=30, **kwargs)
        return {(entry.connection, entry.component): entry.expected for entry in missing}

    def test_window_equal_to_the_threshold_is_measurable(self) -> None:
        gap = _gap("CPU", "sum(x)", "pg-1")
        self.assertEqual(self.collect([], {("pg-1", "benchmarker"): (60, [gap])}, jobs_scoped=False),
                         {("pg-1", "benchmarker"): ""})
        self.assertEqual(self.collect([], {("pg-1", "benchmarker"): (59, [gap])}, jobs_scoped=False),
                         {("pg-1", "benchmarker"): missing_metrics.EXPECTED_SHORT_PHASE})

    def test_job_lifetime_equal_to_the_threshold_is_measurable(self) -> None:
        def connection(end: int) -> dict:
            return {"name": "pg-1", "monitoring": {}, "hostsystem": {"loading_timespans": {"sensor": [(1000, end)]}}}
        logs = {("pg-1", "loader"): (600, [_gap("CPU", "sum(x)", "pg-1")])}
        self.assertEqual(self.collect([connection(1060)], logs, jobs_scoped=False), {("pg-1", "loader"): ""})
        self.assertEqual(self.collect([connection(1059)], logs, jobs_scoped=False),
                         {("pg-1", "loader"): missing_metrics.EXPECTED_SHORT_JOB})

    def test_scope_is_found_by_the_name_and_by_the_name_without_the_client(self) -> None:
        """Scoped job queries need one scrape (36 s at 30 s), unscoped ones two (60 s)."""
        def connection(name: str) -> dict:
            return {"name": name, "monitoring": {"metrics": {"cpu": {"query": "all"}},
                                                 "metrics_loading": {"cpu": {"query": "own pods"}}}}
        logs = {("pg-1", "loader"): (45, [_gap("CPU", "sum(x)", "pg-1")]),
                ("pg-2-1", "loader"): (45, [_gap("CPU", "sum(x)", "pg-2-1")]),
                ("pg-3", "loader"): (45, [_gap("CPU", "sum(x)", "pg-3")])}
        self.assertEqual(self.collect([connection("pg-1"), connection("pg-2")], logs), {
            ("pg-1", "loader"): "",
            ("pg-2-1", "loader"): "",
            ("pg-3", "loader"): missing_metrics.EXPECTED_SHORT_PHASE,
        })

    def test_sparse_metrics_only_in_metric_sets(self) -> None:
        connections = [{"name": "pg-1", "monitoring": {
            "metrics": {"locks": {"title": "Locks", "sparse": True}},
            "shell": {"other": {"title": "Other", "sparse": True}}}}]
        with tempfile.TemporaryDirectory() as tmp_dir:
            (Path(tmp_dir) / "connections.config").write_text(repr(connections))
            titles, _, _ = missing_metrics._sparse_titles(Path(tmp_dir))
        self.assertEqual(titles, {"Locks"})

    def test_a_label_without_a_query_is_not_split(self) -> None:
        self.assertIsNone(missing_metrics._split_label("Locks)"))
        self.assertEqual(missing_metrics._split_label("Wait (s) (sum(x))"), ("Wait (s)", "sum(x)", ""))


if __name__ == "__main__":
    unittest.main()
