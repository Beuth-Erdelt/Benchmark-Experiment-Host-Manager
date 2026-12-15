"""
The draft catalog is the catalog contract plus the parts no experiment has
verified yet, and nothing else.

``contracts/contract_catalog_draft.yml`` keeps DDL parameters, monitoring
(``observe:``) and the ``analytical-ssd`` profiles that derive parallelism and
per-client memory from ``cpu_limit`` and ``clients``, which
``contracts/contract_catalog.yml`` leaves out or keeps fixed. Every other part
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
from bexhoma import spec

_ROOT = Path(__file__).resolve().parent.parent
_CATALOG = _ROOT / "contracts" / "contract_catalog.yml"
_DRAFT = _ROOT / "contracts" / "contract_catalog_draft.yml"

#: Systems whose ``analytical-ssd`` profile differs between draft and catalog.
_DRAFT_PROFILES = ("PostgreSQL", "PgDuckDB")


def _without_draft_parts(draft: dict) -> dict:
    """Return the draft with every part the catalog contract leaves out removed."""
    slim = copy.deepcopy(draft)
    del slim["catalog_concepts"]["ddl"]
    fields = slim["experiment_schema"]["fields"]
    del fields["observe"]
    del fields["systems"]["item_fields"]["ddl"]
    fields["discriminates"]["values"].remove("ddl")
    for system in slim["systems"].values():
        if isinstance(system, dict):
            system.pop("ddl", None)
    return _without_draft_profiles(slim)


def _without_draft_profiles(catalog: dict) -> dict:
    """Return the catalog with the profiles the draft changes removed."""
    slim = copy.deepcopy(catalog)
    for name in _DRAFT_PROFILES:
        del slim["systems"][name]["profiles"]["analytical-ssd"]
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
