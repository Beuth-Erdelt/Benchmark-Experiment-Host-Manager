"""
The draft catalog is the catalog contract plus the parts no experiment has
verified yet, and nothing else.

``contracts/contract_catalog_draft.yml`` keeps DDL parameters, monitoring
(``observe:``), the ``max_cpu_limit`` derive input and the ``analytical-ssd``
profiles that derive parallelism from ``cpu_limit`` and per-client memory from
``max_cpu_limit`` and ``clients``, with the PgDuckDB ``memory_budget`` that
charges either engine, which ``contracts/contract_catalog.yml`` leaves out or
keeps fixed. Every other part
has to stay identical, so a change made to one file only fails here.

Authors: Patrick K. Erdelt
Copyright (C) 2026 Patrick K. Erdelt
SPDX-License-Identifier: AGPL-3.0-or-later
See LICENSE for details.
"""
from __future__ import annotations

import copy
import unittest
from pathlib import Path

import yaml

from agent.harness import validation
from bexhoma import spec, spec_argv

_ROOT = Path(__file__).resolve().parent.parent
_CATALOG = _ROOT / "contracts" / "contract_catalog.yml"
_DRAFT = _ROOT / "contracts" / "contract_catalog_draft.yml"

#: Systems whose ``analytical-ssd`` profile differs between draft and catalog.
_DRAFT_PROFILES = ("PostgreSQL", "PgDuckDB")


def _without_draft_parts(draft: dict) -> dict:
    """Return the draft with every part the catalog contract leaves out removed."""
    slim = copy.deepcopy(draft)
    del slim["catalog_concepts"]["ddl"]
    derive = slim["catalog_concepts"]["derive"]
    del derive["max_cpu_limit"]
    derive["inputs"].remove("max_cpu_limit")
    fields = slim["experiment_schema"]["fields"]
    del fields["observe"]
    del fields["systems"]["item_fields"]["ddl"]
    fields["discriminates"]["values"].remove("ddl")
    for system in slim["systems"].values():
        if isinstance(system, dict):
            system.pop("ddl", None)
    return _without_draft_profiles(slim)


def _without_draft_profiles(catalog: dict) -> dict:
    """Return the catalog with the profiles and the budget the draft changes removed."""
    slim = copy.deepcopy(catalog)
    for name in _DRAFT_PROFILES:
        del slim["systems"][name]["profiles"]["analytical-ssd"]
    del slim["systems"]["PgDuckDB"]["memory_budget"]
    return slim


class CatalogDraftTest(unittest.TestCase):
    """The draft equals the catalog contract plus the parked parts."""

    @classmethod
    def setUpClass(cls) -> None:
        cls.catalog = spec.load_catalog(str(_CATALOG))
        cls.draft = spec.load_catalog(str(_DRAFT))

    def test_catalog_has_no_draft_parts(self) -> None:
        """The catalog contract offers neither DDL parameters nor observe:."""
        fields = self.catalog["experiment_schema"]["fields"]
        self.assertNotIn("observe", fields)
        self.assertNotIn("ddl", fields["systems"]["item_fields"])
        self.assertNotIn("ddl", fields["discriminates"]["values"])
        self.assertNotIn("ddl", self.catalog["catalog_concepts"])
        for name, system in self.catalog["systems"].items():
            self.assertNotIn("ddl", system, name)

    def test_draft_is_catalog_plus_draft_parts(self) -> None:
        """Removing the parked parts from the draft gives the catalog contract."""
        draft = _without_draft_parts(self.draft)
        self.assertEqual(draft.pop("catalog_contract_version"),
                         f"{self.catalog['catalog_contract_version']}-draft")
        catalog = _without_draft_profiles(self.catalog)
        catalog.pop("catalog_contract_version")
        self.assertEqual(draft, catalog)

    def test_draft_profiles_derive_from_clients_and_cores(self) -> None:
        """The draft sizes analytical-ssd per client and core; the catalog keeps it fixed."""
        for name in _DRAFT_PROFILES:
            draft = self.draft["systems"][name]["profiles"]["analytical-ssd"]
            catalog = self.catalog["systems"][name]["profiles"]["analytical-ssd"]
            self.assertTrue(any("clients" in expression for expression in draft["derive"].values()), name)
            self.assertFalse(any("clients" in expression for expression in catalog["derive"].values()), name)
        knobs = self.catalog["systems"]["PostgreSQL"]["profiles"]["analytical-ssd"]["knobs"]
        self.assertEqual(knobs["max_worker_processes"], 6)

    def test_draft_cpu_sweep_changes_cores_not_memory(self) -> None:
        """Across a cpu sweep the workers follow each level, the memory knobs stay fixed."""
        experiment = {
            "workload": {"name": "tpch", "rounds": [1, 4], "params": {"scaling_factor": 10}},
            "systems": [{"name": "PostgreSQL", "profile": "analytical-ssd"},
                        {"name": "PgDuckDB", "profile": "analytical-ssd"}],
            "resources": {"cpu": [{"request": 8, "limit": 8}, {"request": 32, "limit": 32}],
                          "memory": {"request": "64Gi", "limit": "64Gi"}},
        }
        cells = spec_argv.resolve_resource_cells(self.draft, experiment)
        knobs = {}
        for system_spec, resolved, _ in cells:
            for name, knob in resolved.knobs.items():
                knobs.setdefault((system_spec["name"], name), []).append(knob.value)
        for system in _DRAFT_PROFILES:
            self.assertEqual(knobs[(system, "max_parallel_workers")], [8, 32], system)
            self.assertEqual(len(set(knobs[(system, "work_mem")])), 1, system)
        self.assertEqual(knobs[("PgDuckDB", "duckdb.threads")], [8, 32])
        self.assertEqual(len(set(knobs[("PgDuckDB", "duckdb.max_memory")])), 1)
        # One share per client, no worker shares: a DuckDB query runs no
        # PostgreSQL workers. 0.6875 * 64Gi / 4 clients = 11Gi.
        self.assertEqual(knobs[("PgDuckDB", "duckdb.max_memory")][0], "11264MB")
        self.assertEqual(validation._resource_scaling_warnings(self.draft, experiment), [])

    def test_draft_budgets_give_both_engines_the_same_memory(self) -> None:
        """At the largest cpu level both budgets reach the limit.

        PostgreSQL spends the 0.6875 share on clients and workers, so a smaller
        level leaves part of it unused; PgDuckDB spends it on one DuckDB
        instance per client at every level, as its threads need no own share.
        The cohort that motivated this (20261216T153116970696) got 1.1Gi per
        DuckDB instance instead of 5.5Gi.
        """
        experiment = {
            "workload": {"name": "tpch", "rounds": [1, 8], "params": {"scaling_factor": 10}},
            "systems": [{"name": "PostgreSQL", "profile": "analytical-ssd"},
                        {"name": "PgDuckDB", "profile": "analytical-ssd",
                         "override": {"duckdb_force_execution": True}}],
            "resources": {"cpu": [{"request": 16, "limit": 16}, {"request": 32, "limit": 32}],
                          "memory": {"request": "64Gi", "limit": "64Gi"}},
        }
        budgets = {entry["label"]: entry for entry in validation._memory_budgets(self.draft, experiment)}
        self.assertEqual(len(budgets), 4, budgets)
        for label, entry in budgets.items():
            if "cpu=32" in label or label.startswith("PgDuckDB"):
                # within 0.5%: derived memory knobs are rounded down to whole MB
                self.assertAlmostEqual(entry["worst_case"], entry["limit"],
                                       delta=0.005 * entry["limit"], msg=label)
                self.assertLessEqual(entry["worst_case"], entry["limit"], label)
            else:
                self.assertLess(entry["worst_case"], entry["limit"], label)

    def test_max_cpu_limit_of_one_cell_is_its_cpu_limit(self) -> None:
        """Without a sweep max_cpu_limit equals cpu_limit, also for callers that do not pass it."""
        resources = {"memory_limit": "64Gi", "cpu_limit": 16, "storage_class": None, "clients": 4}
        resolved = spec.resolve_system(self.draft, {"name": "PostgreSQL", "profile": "analytical-ssd"},
                                       resources)
        self.assertEqual(resolved.knobs["work_mem"].value,
                         str(int(0.6875 * 64 * 1024 ** 3 / (4 * (4 + 16)))))

    def test_catalog_refuses_draft_parts(self) -> None:
        """An experiment.yml using observe: or systems[].ddl validates only against the draft."""
        experiment = yaml.safe_load((_ROOT / "dev" / "catalog" / "experiment-ycsb.yml")
                                    .read_text(encoding="utf-8"))
        experiment["observe"] = {"monitoring_sut": True, "metrics": ["total_cpu_util"]}
        errors = validation._check_contract_shape(self.catalog, experiment)
        self.assertTrue(errors and "observe" in errors[0]["message"], errors)
        self.assertEqual(validation._check_contract_shape(self.draft, experiment), [])

        del experiment["observe"]
        experiment["systems"][0]["ddl"] = {"fillfactor": 80}
        errors = validation._check_contract_shape(self.catalog, experiment)
        self.assertTrue(errors and "ddl" in errors[0]["message"], errors)
        with self.assertRaises(spec.SpecError):
            spec.validate_ddl(self.catalog, experiment)
        self.assertEqual(validation._check_contract_shape(self.draft, experiment), [])
        spec.validate_ddl(self.draft, experiment)


if __name__ == "__main__":
    unittest.main()
