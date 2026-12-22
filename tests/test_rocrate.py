"""
Tests of the RO-Crate of a result folder (#1041, E4): :mod:`bexhoma.export.rocrate`.

* the crate lists exactly the files of the folder, with correct sizes and hashes;
* inputs and results of the run, status, times and container images;
* the crate is valid: ro-crate-py reads it and the RO-Crate validator passes the
  required checks of Process Run Crate 0.5. Both are test-only dependencies
  (decision D3) and installed in CI; without them that test is skipped.

Authors: Patrick K. Erdelt
Copyright (C) 2026 Patrick K. Erdelt
SPDX-License-Identifier: AGPL-3.0-or-later
See LICENSE for details.
"""
from __future__ import annotations

import contextlib
import hashlib
import importlib.util
import io
import json
import shutil
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace

from bexhoma.experiments import call
from bexhoma.export import rocrate
from bexhoma.export.base import EXPORTER_NAMES, parse_export_names
from bexhoma.export.summary import exporters

__all__: list[str] = []

CODE = "1234567890"
# Parts of the messages requests/urllib3 give a failed download, as roc-validator reports them
NETWORK_ERRORS = ("Connection aborted", "RemoteDisconnected", "ConnectionError", "Max retries exceeded",
                  "Read timed out", "NameResolutionError", "Temporary failure in name resolution")

WORKLOAD = {"name": "Made-up Workload", "intro": "An experiment.", "info": "One DBMS.", "duration": 90}

MANIFEST = """apiVersion: apps/v1
kind: Deployment
spec:
  template:
    spec:
      containers:
      - name: dbms
        image: postgres:18.6
      - name: exporter
        image: 'quay.io/prometheuscommunity/postgres-exporter:v0.20.1'
      initContainers:
        - image: bexhoma/generator:0.13.5@sha256:abc123
"""


def _folder(root: Path) -> Path:
    """A made-up cleaned result folder with a call, a manifest, results and a report."""
    folder = root / CODE
    (folder / "report").mkdir(parents=True)
    (folder / call.CALL_FILE).write_text(json.dumps({"version": 1, "calls": [
        {"entry": "bench", "argv": ["load"], "started": "2026-12-08T10:00:00+00:00", "bexhoma_version": "0.13.5"},
        {"entry": "bench", "argv": ["run", "-e", CODE], "started": "2026-12-08T11:00:00+00:00",
         "bexhoma_version": "0.13.6"},
    ]}))
    (folder / "experiment.yml").write_text("workload: {}\n")
    (folder / f"bexhoma-sut-pg-1-{CODE}-1.yml").write_text(MANIFEST)
    (folder / "connections.config").write_text('[{"name": "pg-1", "active": true}]')
    # the config of a job in an older result folder: a Python literal
    (folder / "pg-1-1-1-1.config").write_text("[{'name': 'pg-1-1-1-1', 'active': True}]")
    (folder / "evaluation.dict").write_text("{}")
    (folder / "query_benchmarker_metric_total_cpu_util.csv").write_text("pg-1\n1.0\n")
    (folder / "bexhoma-benchmarker.pg-1.all.df.parquet").write_bytes(b"PAR1")
    (folder / "bexhoma-sut-pg-1.dbms.log").write_text("ready\n")
    (folder / "report" / "index.md").write_text("# Report\n")
    return folder


def _graph(crate: dict) -> dict[str, dict]:
    return {entity["@id"]: entity for entity in crate["@graph"]}


def _ids(value) -> list[str]:
    """The ids of a reference or a list of references."""
    return [reference["@id"] for reference in (value if isinstance(value, list) else [value])]


class BuildCrateTest(unittest.TestCase):

    def setUp(self) -> None:
        self.root = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.root)
        self.folder = _folder(self.root)

    def _crate(self, tests=((True, "a"),)) -> dict:
        return rocrate.build_crate(self.folder, CODE, WORKLOAD, list(tests))

    def test_lists_exactly_the_files_with_size_and_hash(self) -> None:
        rocrate.write_crate(self.folder, self._crate())
        # a crate written again does not list itself
        crate = self._crate()
        graph = _graph(crate)
        on_disk = sorted(path.relative_to(self.folder).as_posix() for path in self.folder.rglob("*")
                         if path.is_file() and path.name != rocrate.METADATA_FILE)
        self.assertEqual(sorted(_ids(graph["./"]["hasPart"])), on_disk)
        for relative in on_disk:
            with self.subTest(relative):
                entity = graph[relative]
                data = (self.folder / relative).read_bytes()
                self.assertEqual(entity["@type"], "File")
                self.assertEqual(entity["contentSize"], str(len(data)))
                self.assertEqual(entity["sha256"], hashlib.sha256(data).hexdigest())

    def test_formats(self) -> None:
        graph = _graph(self._crate())
        self.assertEqual(graph["report/index.md"]["encodingFormat"], "text/markdown")
        self.assertEqual(graph["connections.config"]["encodingFormat"], "application/json")
        self.assertNotIn("description", graph["connections.config"])
        self.assertEqual(graph["pg-1-1-1-1.config"]["encodingFormat"], "text/plain")
        self.assertIn("literal_eval", graph["pg-1-1-1-1.config"]["description"])
        self.assertIn("literal_eval", graph["evaluation.dict"]["description"])
        self.assertEqual(graph["bexhoma-benchmarker.pg-1.all.df.parquet"]["encodingFormat"],
                         "application/vnd.apache.parquet")
        self.assertTrue(all("encodingFormat" in e for e in graph.values() if e.get("@type") == "File"))

    def test_the_run(self) -> None:
        crate = self._crate()
        graph = _graph(crate)
        root = graph["./"]
        self.assertEqual(root["identifier"], CODE)
        # the crate of a result folder is for internal use: no open licence
        self.assertEqual(root["license"], {"@id": "#internal-use"})
        self.assertIn("not licensed", graph["#internal-use"]["name"])
        self.assertNotIn("https://creativecommons.org/licenses/by/4.0/", graph)
        self.assertIn("internal use", root["description"])
        self.assertEqual(root["conformsTo"], {"@id": "https://w3id.org/ro/wfrun/process/0.5"})
        action = graph[root["mentions"]["@id"]]
        self.assertEqual(action["@type"], "CreateAction")
        # inputs: the call and the YAML copy; results: everything else
        self.assertEqual(sorted(_ids(action["object"])), [call.CALL_FILE, "experiment.yml"])
        self.assertEqual(sorted(_ids(action["object"]) + _ids(action["result"])), sorted(_ids(root["hasPart"])))
        # the version of the call that created the experiment
        bexhoma = graph[action["instrument"]["@id"]]
        self.assertEqual((bexhoma["@type"], bexhoma["version"]), ("SoftwareApplication", "0.13.5"))
        self.assertEqual(action["startTime"], "2026-12-08T10:00:00+00:00")
        self.assertEqual(action["endTime"], "2026-12-08T11:01:30+00:00")
        self.assertEqual(action["actionStatus"], "http://schema.org/CompletedActionStatus")
        self.assertNotIn("error", action)
        self.assertIn("cluster.config", action["description"])

    def test_container_images_of_the_manifests(self) -> None:
        graph = _graph(self._crate())
        action = graph["#run-" + CODE]
        images = {graph[i]["name"]: graph[i] for i in _ids(action["containerImage"])}
        self.assertEqual(sorted(images), ["bexhoma/generator", "postgres", "prometheuscommunity/postgres-exporter"])
        self.assertEqual((images["postgres"]["registry"], images["postgres"]["tag"]), ("docker.io", "18.6"))
        self.assertEqual(images["prometheuscommunity/postgres-exporter"]["registry"], "quay.io")
        self.assertEqual(images["bexhoma/generator"]["sha256"], "abc123")
        self.assertEqual(images["bexhoma/generator"]["tag"], "0.13.5")

    def test_failed_test(self) -> None:
        action = _graph(self._crate([(True, "a"), (False, "b"), (None, "c")]))["#run-" + CODE]
        self.assertEqual(action["actionStatus"], "http://schema.org/FailedActionStatus")
        self.assertEqual(action["error"], "Tests failed: 1 of 3")

    def test_published_copy(self) -> None:
        # the crate bexhoma publish writes: CC BY 4.0, and no status without a summary
        graph = _graph(rocrate.build_crate(self.folder, CODE, WORKLOAD, None, published=True))
        root = graph["./"]
        self.assertEqual(root["license"], {"@id": "https://creativecommons.org/licenses/by/4.0/"})
        self.assertNotIn("#internal-use", graph)
        self.assertIn("bexhoma publish", root["description"])
        action = graph["#run-" + CODE]
        self.assertNotIn("actionStatus", action)
        self.assertNotIn("error", action)

    def test_without_call(self) -> None:
        (self.folder / call.CALL_FILE).unlink()
        graph = _graph(self._crate())
        action = graph["#run-" + CODE]
        self.assertNotIn("startTime", action)
        self.assertNotIn("version", graph[action["instrument"]["@id"]])
        self.assertEqual(action["object"], {"@id": "experiment.yml"})

    def test_exporter_writes_into_the_folder(self) -> None:
        experiment = SimpleNamespace(path=str(self.folder), code=CODE, workload=WORKLOAD)
        with contextlib.redirect_stdout(io.StringIO()):
            rocrate.RoCrateExporter().export(SimpleNamespace(tests=[(True, "a")]), experiment)
        crate = json.loads((self.folder / rocrate.METADATA_FILE).read_text())
        self.assertIn("./", _graph(crate))


class ChoiceTest(unittest.TestCase):

    def test_chosen_by_name_after_the_report(self) -> None:
        self.assertEqual(EXPORTER_NAMES, ("report", "rocrate"))
        self.assertEqual(parse_export_names("rocrate,report"), ["rocrate", "report"])
        chosen = exporters(["rocrate", "report"])
        self.assertEqual([exporter.name for exporter in chosen], ["report", "rocrate"])
        self.assertTrue(all(exporter.needs_clean_folder for exporter in chosen))


@unittest.skipUnless(importlib.util.find_spec("rocrate") and importlib.util.find_spec("rocrate_validator"),
                     "ro-crate-py and roc-validator are test-only dependencies (installed in CI)")
class ValidCrateTest(unittest.TestCase):

    def setUp(self) -> None:
        self.root = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.root)
        self.folder = _folder(self.root)
        rocrate.write_crate(self.folder, rocrate.build_crate(self.folder, CODE, WORKLOAD, [(True, "a")]))

    def test_ro_crate_py_reads_it(self) -> None:
        from rocrate.rocrate import ROCrate
        crate = ROCrate(str(self.folder))
        self.assertEqual(crate.root_dataset["identifier"], CODE)
        files = [path for path in self.folder.rglob("*") if path.is_file() and path.name != rocrate.METADATA_FILE]
        self.assertEqual(len([e for e in crate.get_entities() if e.type == "File"]), len(files))

    def test_validator_passes_the_required_checks(self) -> None:
        self._validate()

    def test_validator_passes_the_published_crate(self) -> None:
        rocrate.write_crate(self.folder, rocrate.build_crate(self.folder, CODE, WORKLOAD, None, published=True))
        self._validate()

    def _validate(self) -> None:
        from rocrate_validator import models, services
        settings = services.ValidationSettings(rocrate_uri=str(self.folder),
                                               profile_identifier="process-run-crate-0.5",
                                               requirement_severity=models.Severity.REQUIRED)
        result = services.validate(settings)
        messages = [str(issue.message) for issue in result.get_issues()]
        # roc-validator fetches the JSON-LD context and profile resources while validating and
        # reports a failed download as an issue: that is the network, not the crate (#1089)
        if messages and all(any(marker in message for marker in NETWORK_ERRORS) for message in messages):
            self.skipTest(f"roc-validator could not fetch remote resources: {messages}")
        self.assertTrue(result.passed(), messages)


if __name__ == "__main__":
    unittest.main()
