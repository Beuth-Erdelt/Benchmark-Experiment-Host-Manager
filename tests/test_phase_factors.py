"""
Unit tests for :func:`bexhoma.collectors.base.get_phase_factors` and the
report's ``#### Phase Factors`` section (#1105).

Authors: Patrick K. Erdelt
Copyright (C) 2026 Patrick K. Erdelt
SPDX-License-Identifier: AGPL-3.0-or-later
See LICENSE for details.
"""
from __future__ import annotations

import types
import unittest

import pandas as pd

from bexhoma.benchmarks.base import Benchmark
from bexhoma.collectors import get_phase_factors
from bexhoma.evaluators.base import EvaluatorBase

_CODE = "1797455674"


def _connections(tenants: bool = False) -> pd.DataFrame:
    """Per-pod connection rows of two systems at two core counts, two rounds."""
    rows = []
    for system, image in (("PgDuckDB", "pgduckdb:18"), ("PostgreSQL", "postgres:18.6")):
        for number, cores in ((1, 4), (2, 16)):
            configuration = f"{system}-{number}"
            for client, pods in ((1, 1), (2, 4)):
                phase = f"{configuration.lower()}-1-{client}"
                for pod in range(1, pods + 1):
                    rows.append({
                        "code": _CODE, "phase": phase, "job": f"{phase}-1",
                        "connection": f"{phase}-1-{pod}", "configuration": configuration,
                        "experiment_run": 1, "client": client, "pods": pods,
                        "dockerimage": image, "host_limits_cpu": str(cores),
                        "host_limits_memory": "64Gi",
                        "host_pod_uid": f"uid-{phase}-{pod}",
                        "time_load": 100.0 + number, "benchmark_duration": 20 + pod,
                        "arg_duckdb.threads": str(cores) if system == "PgDuckDB" else None,
                        "sut_parameters_BEXHOMA_WORKER_NAME": f"bx-w-{number}-{_CODE}",
                        "sut_storage_storageConfiguration": configuration.lower(),
                        "num_tenants": 2 if tenants else 0,
                        "benchmarking_parameters_TENANT_NUM": (2 if tenants else 0)
                        if system == "PostgreSQL" else None,
                        "benchmarking_parameters_TENANT_BY": "" if system == "PostgreSQL" else None,
                        # parallel jobs of a mixed workload would differ within a phase
                        "benchmarking_parameters_STREAM": f"s{pod}",
                    })
    return pd.DataFrame(rows)


class PhaseFactorsTest(unittest.TestCase):
    """One row per phase, with exactly the setup that differs between phases."""

    def test_one_row_per_phase_with_the_varying_setup(self) -> None:
        table = get_phase_factors(_connections())
        self.assertEqual(table.index.name, "phase")
        self.assertEqual(list(table.index), [
            "pgduckdb-1-1-1", "pgduckdb-1-1-2", "pgduckdb-2-1-1", "pgduckdb-2-1-2",
            "postgresql-1-1-1", "postgresql-1-1-2", "postgresql-2-1-1", "postgresql-2-1-2"])
        self.assertEqual(list(table.columns), [
            "configuration", "client", "pods", "dockerimage", "host_limits_cpu",
            "arg_duckdb.threads"])
        self.assertEqual(table.loc["pgduckdb-2-1-2", "host_limits_cpu"], "16")
        self.assertEqual(table.loc["pgduckdb-2-1-2", "pods"], 4)
        self.assertEqual(table.loc["pgduckdb-2-1-2", "configuration"], "PgDuckDB-2")

    def test_measurements_identifiers_and_constants_are_no_factors(self) -> None:
        columns = set(get_phase_factors(_connections()).columns)
        for column in ("time_load", "benchmark_duration", "host_pod_uid", "connection", "job",
                       "code", "experiment_run", "host_limits_memory"):
            self.assertNotIn(column, columns)

    def test_generated_names_and_configuration_copies_are_left_out(self) -> None:
        columns = set(get_phase_factors(_connections()).columns)
        self.assertNotIn("sut_parameters_BEXHOMA_WORKER_NAME", columns)
        self.assertNotIn("sut_storage_storageConfiguration", columns)

    def test_a_column_with_several_values_in_one_phase_is_left_out(self) -> None:
        self.assertNotIn("benchmarking_parameters_STREAM", get_phase_factors(_connections()).columns)

    def test_unset_values_stay_blank(self) -> None:
        table = get_phase_factors(_connections())
        self.assertTrue(pd.isna(table.loc["postgresql-2-1-1", "arg_duckdb.threads"]))

    def test_tenant_parameters_only_with_tenants(self) -> None:
        self.assertFalse(any("TENANT" in column for column in get_phase_factors(_connections())))
        self.assertIn("benchmarking_parameters_TENANT_NUM",
                      get_phase_factors(_connections(tenants=True)).columns)

    def test_no_connections_no_table(self) -> None:
        self.assertTrue(get_phase_factors(pd.DataFrame()).empty)
        self.assertTrue(get_phase_factors(None).empty)


class RecordedFactorsTest(unittest.TestCase):
    """DDL parameters (``-xddl``) and data sources (``-xsrc``) reach the table from the recorded connections."""

    def _table(self, *recorded: dict) -> pd.DataFrame:
        """Phase factors of one Doris configuration per dict of recorded parameters."""
        rows: dict = {}
        evaluator = types.SimpleNamespace(get_threads=lambda parameters: 0)
        for number, values in enumerate(recorded, start=1):
            phase = f"doris-{number}-1-1"
            EvaluatorBase.add_connection_to_result(evaluator, {
                "name": f"{phase}-1-1", "configuration": f"Doris-{number}", "phase": phase, "job": f"{phase}-1",
                "parameter": {"code": _CODE, "numExperiment": 1, "client": 1, "dockerimage": "doris",
                              "parallelism": 1, "num_worker": 0, **values,
                              # all effective values, defaults included
                              "connection_parameter": {"ddl_parameters": {"buckets": f"default-{number}"}}},
                "hostsystem": {"datadisk": 0},
                "time_loading": 1, "time_schema": 1, "time_generated": 0, "time_ingested": 0, "time_index": 0,
            }, phase, rows)
        return get_phase_factors(pd.DataFrame(rows).T)

    def test_a_swept_ddl_parameter_is_a_factor(self) -> None:
        table = self._table({"ddl_table_type": "duplicate"}, {"ddl_table_type": "unique"})
        self.assertEqual(list(table.columns), ["configuration", "ddl_table_type"])
        self.assertEqual(list(table["ddl_table_type"]), ["duplicate", "unique"])

    def test_constant_and_default_ddl_parameters_are_no_factors(self) -> None:
        table = self._table({"ddl_table_type": "unique"}, {"ddl_table_type": "unique"})
        self.assertEqual(list(table.columns), ["configuration"])

    def test_the_data_source_is_a_factor(self) -> None:
        table = self._table({"DATA_SOURCE": "table"}, {"DATA_SOURCE": "parquet"}, {"DATA_SOURCE": "parquet-s3"})
        self.assertEqual(list(table.columns), ["configuration", "data_source"])
        self.assertEqual(list(table["data_source"]), ["table", "parquet", "parquet-s3"])


class PhaseFactorsSectionTest(unittest.TestCase):
    def test_the_section_shows_the_table_and_says_what_it_holds(self) -> None:
        section = Benchmark._phase_factors_section(_connections())
        self.assertEqual((section.heading, section.level), ("Phase Factors", 4))
        self.assertEqual(len(section.dataframe), 8)
        self.assertIn("One row per phase", section.lines[1])

    def test_without_connections_only_the_heading(self) -> None:
        section = Benchmark._phase_factors_section(pd.DataFrame())
        self.assertTrue(section.dataframe.empty)
        self.assertTrue(section.skip_if_empty)
        self.assertIsNone(section.lines)


if __name__ == "__main__":
    unittest.main()
