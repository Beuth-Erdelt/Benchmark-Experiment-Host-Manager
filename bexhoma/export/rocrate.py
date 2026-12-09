"""
The result folder as an RO-Crate: :class:`RoCrateExporter` (``-ex rocrate``).

Writes ``ro-crate-metadata.json`` into the cleaned-up result folder: RO-Crate
1.1, following the Process Run Crate profile 0.5 (a run of software with its
inputs and outputs). It contains

* the root ``Dataset``: the experiment, under CC BY 4.0, with every file of
  the folder (``hasPart``);
* one ``File`` per file: size, format and ``sha256``;
* one ``CreateAction`` for the run: Bexhoma as ``instrument`` with the version
  of the run, the inputs as ``object`` (the call of the run,
  ``bexhoma-call.json``, and the copies of the YAML the run was built from),
  the other files as ``result``, start and end, a status from the tests, and
  the container images of the submitted manifests (``containerImage``).

The crate describes the local result folder. It is not ready for publication:
the folder still names the namespace, nodes and IPs of the cluster.

Written by hand (decision D3 of ``dev/plan-summary-export.md``); a test
checks it with ro-crate-py and the RO-Crate validator.

Authors: Patrick K. Erdelt
Copyright (C) 2026 Patrick K. Erdelt
SPDX-License-Identifier: AGPL-3.0-or-later
See LICENSE for details.
"""
from __future__ import annotations

import hashlib
import json
import mimetypes
import re
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import TYPE_CHECKING, Any, Optional

from bexhoma import test_status
from bexhoma.experiments import call as run_call
from bexhoma.export.base import Exporter

if TYPE_CHECKING:
    from bexhoma.export.summary import Summary

__all__ = ["METADATA_FILE", "RoCrateExporter", "build_crate", "write_crate"]

#: Name of the metadata file in the root of the result folder.
METADATA_FILE = "ro-crate-metadata.json"

#: RO-Crate version the crate conforms to.
_RO_CRATE = "https://w3id.org/ro/crate/1.1"

#: Profile the crate conforms to.
_PROFILE = "https://w3id.org/ro/wfrun/process/0.5"

#: JSON-LD context: RO-Crate, and the terms of the workflow-run profiles (ContainerImage, ...).
_CONTEXT = [f"{_RO_CRATE}/context", "https://w3id.org/ro/terms/workflow-run/context"]

#: Licence of the result data.
_LICENSE = {"@id": "https://creativecommons.org/licenses/by/4.0/", "@type": "CreativeWork",
            "name": "Creative Commons Attribution 4.0 International", "identifier": "CC-BY-4.0"}

#: Bexhoma; its versioned identifier is :func:`_bexhoma_id`.
_BEXHOMA_URL = "https://github.com/Beuth-Erdelt/Benchmark-Experiment-Host-Manager"

#: Files in the root of the folder that are inputs of the run, not its results.
_INPUT_FILENAMES = (run_call.CALL_FILE, "experiment.yml", "experiment.yaml",
                    "contract_catalog.yml", "contract_result.yml", "catalog.yaml", "environment.yml")

#: What the folder does not contain, though a rerun needs it.
_NOT_CONTAINED = ("Not contained: the cluster configuration (cluster.config: DBMS templates, resources, "
                  "storage classes, monitoring), the container images (named in containerImage, as tags, "
                  "not digests) and generated benchmark data. The DBMS versions are in connections.config "
                  "and the SUT logs. The folder still names namespace, nodes and IPs of the cluster: "
                  "this crate is not ready for publication.")

#: Format of a file, by suffix; others are guessed by :mod:`mimetypes`, or left out.
_FORMATS = {
    ".json": "application/json",
    ".yml": "application/yaml",
    ".yaml": "application/yaml",
    ".csv": "text/csv",
    ".md": "text/markdown",
    ".log": "text/plain",
    ".txt": "text/plain",
    ".dict": "text/plain",
    ".parquet": "application/vnd.apache.parquet",
}

#: Description of a file, by suffix, where its format does not say enough.
_DESCRIPTIONS = {
    ".dict": "Python literal (repr), readable with ast.literal_eval",
}

#: Description of a ``.config`` file of an older result folder, which holds a Python literal, not JSON.
_LITERAL_CONFIG = "Python literal (repr), readable with ast.literal_eval"

#: An ``image:`` line of a Kubernetes manifest.
_IMAGE_LINE = re.compile(r"^\s*-?\s*image:\s*['\"]?([^'\"\s]+)['\"]?\s*$", re.MULTILINE)


def _references(ids: list[str]) -> Any:
    """References to the entities ``ids``: one value for one entity, as RO-Crate 1.1 recommends, else a list."""
    references = [{"@id": identifier} for identifier in ids]
    return references[0] if len(references) == 1 else references


def _sha256(path: Path) -> str:
    """The SHA-256 of a file, read in blocks."""
    digest = hashlib.sha256()
    with open(path, "rb") as file:
        for block in iter(lambda: file.read(1 << 20), b""):
            digest.update(block)
    return digest.hexdigest()


def _file_entity(result_dir: Path, path: Path) -> dict:
    """The ``File`` entity of one file of the folder."""
    relative = path.relative_to(result_dir).as_posix()
    entity: dict[str, Any] = {
        "@id": relative,
        "@type": "File",
        "name": path.name,
        "contentSize": str(path.stat().st_size),
        "sha256": _sha256(path),
    }
    suffix = path.suffix.lower()
    if suffix == ".config":
        # JSON since DBMS-Benchmarker 0.21.0; a Python literal in older result folders
        if _is_json(path):
            entity["encodingFormat"] = "application/json"
        else:
            entity["encodingFormat"] = "text/plain"
            entity["description"] = _LITERAL_CONFIG
        return entity
    encoding = _FORMATS.get(suffix) or mimetypes.guess_type(path.name)[0]
    if encoding:
        entity["encodingFormat"] = encoding
    if suffix in _DESCRIPTIONS:
        entity["description"] = _DESCRIPTIONS[suffix]
    return entity


def _is_json(path: Path) -> bool:
    """Whether a file holds JSON."""
    try:
        with open(path, encoding="utf-8") as file:
            json.load(file)
    except (OSError, ValueError):
        return False
    return True


def _files(result_dir: Path) -> list[Path]:
    """Every file of the folder but the metadata file, sorted by path."""
    return sorted((path for path in result_dir.rglob("*")
                   if path.is_file() and path.relative_to(result_dir).as_posix() != METADATA_FILE),
                  key=lambda path: path.relative_to(result_dir).as_posix())


def _image_entity(reference: str) -> dict:
    """
    The ``ContainerImage`` of an image reference ``[registry/]name[:tag][@sha256:digest]``.

    :param reference: As in the ``image:`` field of a manifest.
    """
    rest, _, digest = reference.partition("@")
    name, tag = rest, ""
    if ":" in rest.rsplit("/", 1)[-1]:
        name, tag = rest.rsplit(":", 1)
    registry = "docker.io"
    first, _, remainder = name.partition("/")
    if remainder and ("." in first or ":" in first or first == "localhost"):
        registry, name = first, remainder
    entity: dict[str, Any] = {
        "@id": f"#image/{reference}",
        "@type": "ContainerImage",
        "additionalType": {"@id": "https://w3id.org/ro/terms/workflow-run#DockerImage"},
        "registry": registry,
        "name": name,
    }
    if tag:
        entity["tag"] = tag
    if digest.startswith("sha256:"):
        entity["sha256"] = digest[len("sha256:"):]
    return entity


def _images(result_dir: Path) -> list[str]:
    """The container images of the submitted manifests (``*.yml``/``*.yaml`` in the root), sorted."""
    images: set[str] = set()
    for path in sorted(result_dir.glob("*.y*ml")):
        if path.name in _INPUT_FILENAMES:
            continue
        images.update(_IMAGE_LINE.findall(path.read_text(encoding="utf-8", errors="replace")))
    return sorted(images)


def _bexhoma_id(version: Optional[str]) -> str:
    """Identifier of Bexhoma in the version of the run: its release on PyPI."""
    return f"https://pypi.org/project/bexhoma/{version}/" if version else _BEXHOMA_URL


def _times(calls: list[dict], duration: Any) -> tuple[Optional[str], Optional[str]]:
    """
    Start and end of the run: the start of the first call, and the start of
    the last call plus the duration of the experiment.

    :param calls: The recorded calls, see :func:`bexhoma.experiments.call.read_calls`.
    :param duration: Duration of the experiment in seconds (``workload['duration']``), if known.
    :return: ISO 8601 times, ``None`` where unknown.
    """
    if not calls:
        return None, None
    start = calls[0].get("started")
    end = None
    last = calls[-1].get("started")
    if last and isinstance(duration, (int, float)):
        end = (datetime.fromisoformat(last) + timedelta(seconds=duration)).isoformat(timespec="seconds")
    return start, end


def build_crate(result_dir: Path, code: str, workload: dict, tests: list[tuple]) -> dict:
    """
    The RO-Crate metadata of a result folder.

    :param result_dir: The result folder, as it is when the crate is written.
    :param code: Code of the experiment.
    :param workload: The workload of the experiment (``name``, ``intro``, ``info``, ``duration``).
    :param tests: ``(passed, label)`` of every test of the summary.
    :return: The JSON-LD document.
    :rtype: dict
    """
    calls = run_call.read_calls(str(result_dir))
    version = calls[0].get("bexhoma_version") if calls else None
    files = [_file_entity(result_dir, path) for path in _files(result_dir)]
    inputs = [entity for entity in files if entity["@id"] in _INPUT_FILENAMES]
    results = [entity for entity in files if entity["@id"] not in _INPUT_FILENAMES]
    images = [_image_entity(reference) for reference in _images(result_dir)]
    counts = test_status.count_statuses(tests)
    start, end = _times(calls, workload.get("duration"))
    name = str(workload.get("name") or "")
    action_id = f"#run-{code}"

    bexhoma: dict[str, Any] = {"@id": _bexhoma_id(version), "@type": "SoftwareApplication",
                               "name": "Bexhoma", "url": _BEXHOMA_URL}
    if version:
        bexhoma["version"] = version
    description = " ".join(part for part in (str(workload.get("intro") or ""), str(workload.get("info") or ""))
                           if part)
    action: dict[str, Any] = {
        "@id": action_id,
        "@type": "CreateAction",
        "name": f"Bexhoma experiment {code}" + (f": {name}" if name else ""),
        "description": (f"{description} " if description else "") + _NOT_CONTAINED,
        "instrument": {"@id": bexhoma["@id"]},
        "object": _references([entity["@id"] for entity in inputs]),
        "result": _references([entity["@id"] for entity in results]),
        # a plain string, as in the examples of the profile
        "actionStatus": "http://schema.org/" + (
            "FailedActionStatus" if counts["failed"] else "CompletedActionStatus"),
    }
    if counts["failed"]:
        action["error"] = f"Tests failed: {counts['failed']} of {len(tests)}"
    if start:
        action["startTime"] = start
    if end:
        action["endTime"] = end
    if images:
        action["containerImage"] = _references([image["@id"] for image in images])
    root = {
        "@id": "./",
        "@type": "Dataset",
        "identifier": code,
        "name": f"Result of Bexhoma experiment {code}" + (f": {name}" if name else ""),
        "description": f"Result folder of the Bexhoma experiment {code}. {_NOT_CONTAINED}",
        "datePublished": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "license": {"@id": _LICENSE["@id"]},
        "conformsTo": {"@id": _PROFILE},
        "hasPart": _references([entity["@id"] for entity in files]),
        "mentions": {"@id": action_id},
    }
    graph = [
        {"@id": METADATA_FILE, "@type": "CreativeWork",
         "conformsTo": {"@id": _RO_CRATE}, "about": {"@id": "./"}},
        root,
        {"@id": _PROFILE, "@type": "CreativeWork", "name": "Process Run Crate", "version": "0.5"},
        _LICENSE,
        bexhoma,
        action,
    ] + images + files
    return {"@context": _CONTEXT, "@graph": graph}


def write_crate(result_dir: Path, crate: dict) -> Path:
    """
    Write the crate into the result folder.

    :param result_dir: The result folder.
    :param crate: The document of :func:`build_crate`.
    :return: Path of the metadata file.
    """
    target = result_dir / METADATA_FILE
    with open(target, "w", encoding="utf-8") as file:
        json.dump(crate, file, indent=2)
        file.write("\n")
    return target


class RoCrateExporter(Exporter):
    """
    ``ro-crate-metadata.json`` in the result folder (``-ex rocrate``).

    Describes the cleaned-up result folder, and the report too when it is
    written in the same summary (the report is written first).
    """
    name = "rocrate"
    needs_clean_folder = True

    def export(self, summary: Summary, experiment) -> None:
        """
        Write the crate of the result folder.

        :param summary: The summary, built and tested; its tests give the status of the run.
        :param experiment: The experiment (``path``, ``code``, ``workload``).
        """
        result_dir = Path(experiment.path)
        crate = build_crate(result_dir, str(experiment.code), experiment.workload, summary.tests)
        target = write_crate(result_dir, crate)
        print("{:30s}: RO-Crate written to {}".format("Experiment", target))
