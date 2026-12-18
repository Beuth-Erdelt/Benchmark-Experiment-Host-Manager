#!/usr/bin/env python3
"""
Compare validated experiment specifications side by side.

Builds a matrix with one row per setting (flattened YAML key path) and one
column per validated experiment file, e.g. the designs of the replicas of
``bexhoma agent lifecycle --replicas N --dry-run``.

Each PATH may be

- an experiment YAML file,
- a cohort folder (``<trajectories>/cohorts/<id>``): its ``*.log``
  files name the investigations of that cohort,
- any other folder: searched recursively for ``validated-experiment.yml``
  (an investigation folder, or the whole trajectories folder).

Run from the repo root, e.g.:
    python dev/agent/compare-validated-experiments.py D:/data/benchmarks/agent/cohorts/20261215T232446457541
    python dev/agent/compare-validated-experiments.py D:/data/benchmarks/agent/cohorts/* --diff-only
    python dev/agent/compare-validated-experiments.py inbox/a.yml inbox/b.yml --csv designs.csv

The output has three parts, and a fourth with ``--groups``:

- **Runs**: for a design inside an investigation, the model, the turns of its
  phase and the ``validate`` calls, how many were refused and by which check
  (read from the investigation's ``trajectory.jsonl``); with more than one
  model also a summary per model.
- **Groups** (with ``--groups RULES.yml``): each design in the first group of
  the rules whose conditions it meets, with the conditions that put it there,
  and per group how many designs each model has and what outcome to expect.
  The rules belong to a study, not to this script; see
  ``dev/agent/groups-pgduckdb-aggregation.yml``. A condition names a
  ``setting`` as the matrix does (``systems[*]`` matches every system) and one
  operator: ``is``, ``is_not``, ``in``, ``not_in`` (values as the catalog reads
  them), ``has_all``, ``has_any``, ``lacks_any`` (list items), ``min_ge``,
  ``min_lt``, ``max_ge``, ``max_lt`` (the smallest or largest number among the
  items), ``items_lt``, ``items_ge`` (how many items), or ``written_contains``
  (the cell as written, e.g. ``(override)``).
- **Settings**: the matrix, one row per setting and one column per file.
- **Statistics**: per setting, the most common value and how many files have
  it, the other values with their counts, and the outliers: values that at
  most ``--outlier-share`` of the files have (at least one file), named with
  their files and models. A setting without a value most files share lists
  only how many distinct values it has. With more than one model, each model's
  most common value is shown too. A count like ``false ×12 (7 unset)`` means
  7 of the 12 files did not write the setting and get the catalog default.
  For lists and per-configuration values (``workload.rounds``,
  ``resources.cpu.request: 8 / 32``), the items column says in how many files
  each item occurs (``4: 37/40``), as such a setting rarely has a majority.

Cells show the values as written. Whether a row differs is decided on the
values as the catalog reads them (``--raw`` turns this off):

- an unset field counts as its catalog default, and ``null`` as unset, so
  ``mode: run`` next to no ``mode`` is no difference; the row then names the
  default,
- quantities count by amount: CPU in cores, resource memory and storage as
  Kubernetes quantities, ``type: memory`` knobs in the system's own units
  (``4GB`` = ``4096MB``; ``6Gi`` = ``6GB``, as the catalog's
  ``memory_knob_format`` rewrites it); a row of quantities lists the amounts,
- lists whose items come from a fixed ``values:`` set (``discriminates``) are
  sets: their order does not count.

With the catalog, each system also gets one row per knob its profile or
``override:`` sets (``systems[PgDuckDB].knobs.duckdb.max_memory``): the value
the run is given, as Bexhoma resolves it -- profile ``knobs:``, ``derive:``
evaluated against each configuration's limits, then ``override:`` -- with its
source. A knob that takes different values across configurations shows one
per configuration (``8 / 64 (derive)``); a file that does not set the knob
counts as the catalog's default for it. Such a row names ``override`` as its
source, so the raw ``override.<knob>`` row is left out.

Rows are normalized so that one setting is one row:

- lists of unnamed mappings show one row per field, the items joined by
  `` / `` (``resources.cpu.request: 8 / 16``); a one-item ``memory:`` list
  reads like a ``memory:`` mapping,
- with the catalog, ``loading.post_load`` and ``systems[X].post_load`` become
  the post_load each system resolves to (``systems[X].post_load.indexes``),
- a setting with the same values for every system in every file is shown once
  as ``systems[*]``,
- a setting only some files have stays next to its neighbours; cohort columns
  are in investigation-id order.

In the Markdown table ``null`` shows as ``–``, like an unset field.
"""

from __future__ import annotations

import argparse
import csv
import glob
import json
import re
import statistics
import sys
from collections import Counter
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Callable

import yaml

# The working tree, not an installed copy, decides how the catalog is read.
REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO_ROOT))

from agent.harness import validation  # noqa: E402
from bexhoma import spec, spec_argv  # noqa: E402

VALIDATED_NAME = "validated-experiment.yml"
MISSING = "–"
ITEM_SEPARATOR = " / "
DEFAULT_CATALOG = REPO_ROOT / "contracts" / "contract_catalog.yml"
_RE_INVESTIGATION = re.compile(r"^investigation:\s*(.+?)\s*$", re.MULTILINE)
_RE_INDEX = re.compile(r"\[[^\]]*\]")
_RE_RESOURCE_MEMORY = re.compile(r"^resources\.(memory|storage)\.(request|limit|size)$")
_RE_RESOURCE_CPU = re.compile(r"^resources\.cpu\.(request|limit)$")
_RE_OVERRIDE = re.compile(r"^systems\[([^\]]+)\]\.override\.(.+)$")
_RE_KNOB = re.compile(r"^systems\[([^\]]+)\]\.knobs\.(.+)$")
_RE_SYSTEM = re.compile(r"^systems\[([^\]]+)\](\..+)$")
_ITEM_WIDTH = 24  # longer "items" are free text, not a list
_BINARY_UNITS = (("Ti", 1024 ** 4), ("Gi", 1024 ** 3), ("Mi", 1024 ** 2), ("Ki", 1024))


# ── Finding the files ─────────────────────────────────────────────────────────

def _cohort_investigations(folder: Path) -> list[Path]:
    """Return the investigation folders named in a cohort's replica logs."""
    found: list[Path] = []
    for log in sorted(folder.glob("*.log")):
        text = log.read_text(encoding="utf-8", errors="replace")
        for match in _RE_INVESTIGATION.finditer(text):
            path = Path(match.group(1))
            if path not in found:
                found.append(path)
    # The logs finish in any order; the investigation ids sort by start time.
    return sorted(found, key=lambda path: path.name)


def find_specifications(paths: list[str]) -> list[Path]:
    """Expand the command-line paths to a list of specification files."""
    files: list[Path] = []
    for raw in paths:
        # PowerShell does not expand wildcards, so do it here.
        matches = [Path(p) for p in sorted(glob.glob(raw))] or [Path(raw)]
        for path in matches:
            if path.is_file():
                candidates = [path]
            elif path.is_dir():
                folders = _cohort_investigations(path) or [path]
                candidates = [f for folder in folders
                              for f in sorted(folder.rglob(VALIDATED_NAME))]
            else:
                print(f"warning: {path} does not exist", file=sys.stderr)
                continue
            if not candidates:
                print(f"warning: no {VALIDATED_NAME} below {path}", file=sys.stderr)
            files.extend(c for c in candidates if c not in files)
    return files


def column_label(path: Path) -> str:
    """Short column name: the investigation id, plus the phase if not the first."""
    if path.name == VALIDATED_NAME and path.parent.parent.name == "phases":
        investigation = path.parent.parent.parent.name
        phase = path.parent.name
        return investigation if phase.startswith("01-") else f"{investigation}/{phase}"
    return path.stem


# ── Runs ──────────────────────────────────────────────────────────────────────

@dataclass
class Run:
    """How the agent arrived at one design: model, turns and validate calls."""

    model: str = MISSING
    turns: int | None = None
    validations: int = 0
    refused: int = 0
    refusals: Counter = field(default_factory=Counter)

    @property
    def short_model(self) -> str:
        """The model without its organization and revision (``GLM-4.7-Flash``)."""
        return self.model.split("@")[0].rsplit("/", 1)[-1]


def _phase_segment(trajectory: Path, phase_number: int) -> list[dict[str, Any]]:
    """Return the events of the ``phase_number``-th phase of a trajectory.

    A phase starts at its ``meta`` event; the phases are numbered as the
    harness numbers the ``phases/NN-<phase>`` folders (``_phase_number`` in
    ``agent/harness/agent.py``).
    """
    segments: list[list[dict[str, Any]]] = [[]]
    for line in trajectory.read_text(encoding="utf-8", errors="replace").splitlines():
        try:
            event = json.loads(line)
        except json.JSONDecodeError:
            continue
        if event.get("type") == "meta" and event.get("phase") in {"design", "interpret"}:
            segments.append([])
        segments[-1].append(event)
    return segments[phase_number] if 0 < phase_number < len(segments) else []


def read_run(path: Path) -> Run | None:
    """Return the run that produced a ``phases/NN-<phase>/`` design, else ``None``."""
    if path.parent.parent.name != "phases":
        return None
    trajectory = path.parent.parent.parent / "trajectory.jsonl"
    number = path.parent.name.split("-", 1)[0]
    if not trajectory.is_file() or not number.isdigit():
        return None
    run = Run()
    for event in _phase_segment(trajectory, int(number)):
        kind = event.get("type")
        if kind == "meta":
            run.model = str(event.get("model") or MISSING)
        elif kind == "assistant":
            run.turns = (run.turns or 0) + 1
        elif kind == "tool_call" and event.get("tool") == "validate":
            run.validations += 1
            result = event.get("result")
            if isinstance(result, dict) and not result.get("valid", True):
                run.refused += 1
                for error in result.get("errors") or []:
                    if isinstance(error, dict):
                        run.refusals[f"{error.get('stage')}:{error.get('kind')}"] += 1
        elif kind == "outcome" and isinstance(event.get("turns"), int):
            run.turns = event["turns"]
    return run


def _range(numbers: list[int]) -> str:
    if not numbers:
        return MISSING
    low, high = min(numbers), max(numbers)
    return f"{statistics.median(numbers):g} ({low}–{high})" if low != high else str(low)


def runs_markdown(labels: list[str], runs: list[Run | None]) -> list[str]:
    """The runs table, one row per file, and with several models one per model."""
    if not any(runs):
        return []
    lines = ["## Runs", "",
             "| column | model | turns | validate | refused | refused by |",
             "|---|---|---|---|---|---|"]
    for label, run in zip(labels, runs):
        if run is None:
            lines.append(f"| {label} | {MISSING} | | | | |")
            continue
        reasons = ", ".join(f"{k} ×{n}" if n > 1 else k for k, n in run.refusals.most_common())
        lines.append(f"| {label} | {run.model} | {run.turns if run.turns is not None else MISSING}"
                     f" | {run.validations} | {run.refused} | {reasons} |")
    models = list(dict.fromkeys(run.model for run in runs if run))
    if len(models) > 1:
        lines += ["", "| model | designs | turns median (range) | validate | refused | refused by |",
                  "|---|---|---|---|---|---|"]
        for model in models:
            group = [run for run in runs if run and run.model == model]
            reasons = sum((run.refusals for run in group), Counter())
            lines.append(
                f"| {model} | {len(group)} | {_range([r.turns for r in group if r.turns is not None])}"
                f" | {sum(r.validations for r in group)} | {sum(r.refused for r in group)}"
                f" | {', '.join(f'{k} ×{n}' for k, n in reasons.most_common())} |")
    return lines + [""]


# ── Flattening ────────────────────────────────────────────────────────────────

def _scalar(value: Any) -> str:
    if value is None:
        return "null"
    if isinstance(value, bool):
        return "true" if value else "false"
    return " ".join(str(value).split())


def flatten(node: Any, prefix: str = "") -> dict[str, str]:
    """Flatten a YAML tree to ``{key.path: value}``.

    Lists of scalars stay one cell (``[1, 2, 4]``). Lists of mappings are keyed
    by their ``name`` when every item has one (``systems[PgDuckDB].profile``).
    Other lists of mappings give one row per field, with the items' values
    joined by `` / `` (``resources.cpu.request: 8 / 16``): position is no
    identity, and a one-item list reads like the single mapping it can replace.
    """
    flat: dict[str, str] = {}
    if isinstance(node, dict):
        if not node and prefix:
            flat[prefix] = "{}"
        for key, value in node.items():
            flat.update(flatten(value, f"{prefix}.{key}" if prefix else str(key)))
    elif isinstance(node, list):
        if all(not isinstance(item, (dict, list)) for item in node):
            flat[prefix] = "[" + ", ".join(_scalar(item) for item in node) + "]"
        elif all(isinstance(item, dict) and "name" in item for item in node):
            for item in node:
                flat.update(flatten(item, f"{prefix}[{item['name']}]"))
        else:
            parts = [flatten(item, prefix) if isinstance(item, (dict, list))
                     else {prefix: _scalar(item)} for item in node]
            for key in dict.fromkeys(k for part in parts for k in part):
                flat[key] = ITEM_SEPARATOR.join(part.get(key, MISSING) for part in parts)
    else:
        flat[prefix] = _scalar(node)
    return flat


def merge_key_order(flats: list[dict[str, str]]) -> list[str]:
    """Return all row keys, each new one placed after its predecessor in its file.

    So a setting only one file has stays next to its neighbours
    (``resources.memory.request`` after ``resources.cpu.limit``) instead of
    trailing at the end.
    """
    keys: list[str] = []
    for flat in flats:
        previous = None
        for key in flat:
            if key not in keys:
                keys.insert(keys.index(previous) + 1 if previous else 0, key)
            previous = key
    return keys


def normalize_post_load(document: dict[str, Any]) -> dict[str, Any]:
    """Give each system the post_load it resolves to, as Bexhoma does.

    A system's own ``post_load:`` replaces the shared ``loading.post_load``, so
    both spellings compare as ``systems[X].post_load.<option>``.
    """
    loading = document.get("loading")
    systems = document.get("systems")
    if not isinstance(loading, dict) or "post_load" not in loading or not isinstance(systems, list):
        return document
    shared = loading.get("post_load") or {}
    document = dict(document)
    document["loading"] = {k: v for k, v in loading.items() if k != "post_load"}
    document["systems"] = [
        {**system, "post_load": spec.effective_post_load(system, shared)}
        if isinstance(system, dict) else system for system in systems]
    return document


# ── Reading values as the catalog does ────────────────────────────────────────

def catalog_fields(catalog: dict[str, Any], workload: str | None) -> dict[str, dict[str, Any]]:
    """Return the catalog definition of every field, keyed like :func:`flatten`.

    List items are keyed with their index removed (``resources.cpu.request``).
    Covers the experiment schema and, for ``workload``, its params, loading,
    post-load and benchmarking fields.
    """
    found: dict[str, dict[str, Any]] = {}

    def walk(fields: Any, prefix: str) -> None:
        if not isinstance(fields, dict):
            return
        for name, definition in fields.items():
            if not isinstance(definition, dict):
                continue
            path = f"{prefix}.{name}" if prefix else name
            found.setdefault(path, definition)
            walk(definition.get("fields"), path)
            walk(definition.get("item_fields"), path)

    # The workload's own contract first: its definition (and default) of a field
    # is more specific than the experiment schema's.
    contract = catalog.get("workloads", {}).get(workload) or {}
    walk(contract.get("params"), "workload.params")
    loading = contract.get("loading") or {}
    walk(loading, "loading")
    walk(loading.get("post_load"), "loading.post_load")
    walk(contract.get("benchmarking"), "benchmarking")
    walk(catalog.get("experiment_schema", {}).get("fields"), "")
    return found


def _bytes_label(num_bytes: float) -> str:
    """Show a byte count in the largest binary unit it reaches (``59.6Gi``)."""
    for unit, size in _BINARY_UNITS:
        if num_bytes >= size:
            return f"{num_bytes / size:.4g}{unit}"
    return f"{num_bytes:.4g}"


def _system_knob(catalog: dict[str, Any], system: str, knob: str) -> tuple[dict[str, Any], list[str]]:
    """Return a system's catalog definition of a knob, and the system's memory units."""
    try:
        definition = spec.resolve_system_definition(catalog, system)
    except spec.SpecError:
        return {}, []
    knob_definition = (definition.get("knobs") or {}).get(knob)
    return (knob_definition if isinstance(knob_definition, dict) else {},
            list(definition.get("memory_units") or []))


def quantity_reader(catalog: dict[str, Any], key: str) -> Callable[[str], str] | None:
    """Return how to read the values of row ``key`` as an amount, or ``None``.

    The reader returns the amount as a label; a value it cannot read is kept.
    """
    general = _RE_INDEX.sub("", key)
    if _RE_RESOURCE_CPU.match(general):
        return lambda value: f"{spec.parse_cpu_quantity(value):g}"
    if _RE_RESOURCE_MEMORY.match(general):
        return lambda value: _bytes_label(spec.parse_memory_quantity(value))
    override = _RE_OVERRIDE.match(key)
    if override:
        knob, units = _system_knob(catalog, *override.groups())
        if knob.get("type") == "memory":
            # The harness's own reading of a memory knob: the system's units, else a
            # Kubernetes quantity, as memory_knob_format rewrites it.
            return lambda value: _bytes_label(validation._knob_number(value, "memory", units))
    return None


def _knob_label(value: Any, knob_type: str | None, units: list[str]) -> str:
    """Show a knob value; a memory knob as an amount (``16Gi``)."""
    if knob_type == "memory" and value is not None:
        try:
            return _bytes_label(validation._knob_number(value, "memory", units))
        except (ValueError, TypeError):
            pass
    return _scalar(value)


def _knob_source(catalog: dict[str, Any], system_spec: dict[str, Any], knob: str) -> str:
    """Name where a resolved knob's value comes from: override, derive or profile."""
    if knob in (system_spec.get("override") or {}):
        return "override"
    profile_name = system_spec.get("profile")
    if profile_name:
        profile = spec.resolve_profile(catalog, system_spec["name"], profile_name)
        if knob in (profile.get("derive") or {}):
            return "derive"
        if knob in (profile.get("knobs") or {}):
            return "profile"
    return ""


def resolved_knobs(catalog: dict[str, Any], document: dict[str, Any],
                   path: Path) -> dict[str, tuple[str, str]]:
    """Return the knobs each system is given, as ``{row key: (cell, amount)}``.

    Resolved per configuration as Bexhoma does (profile, ``derive:``,
    ``override:``); the cell adds the source, the amount compares without it.
    """
    try:
        cells = spec_argv.resolve_resource_cells(catalog, document)
    except (spec.SpecError, KeyError, TypeError, ValueError, IndexError) as error:
        print(f"warning: {path}: knobs not resolved: {error}", file=sys.stderr)
        return {}
    values: dict[str, list[str]] = {}
    sources: dict[str, str] = {}
    for system_spec, resolved, _ in cells:
        definition, units = _system_knob(catalog, system_spec["name"], "")
        for name, knob in resolved.knobs.items():
            key = f"systems[{system_spec['name']}].knobs.{name}"
            values.setdefault(key, []).append(_knob_label(knob.value, knob.type, units))
            sources[key] = _knob_source(catalog, system_spec, name)
    found = {}
    for key, labels in values.items():
        amount = labels[0] if len(set(labels)) == 1 else " / ".join(labels)
        found[key] = (f"{amount} ({sources[key]})" if sources[key] else amount, amount)
    return found


def _knob_default(catalog: dict[str, Any], key: str) -> str:
    """The catalog default of the knob a ``systems[X].knobs.<knob>`` row shows."""
    system, knob = _RE_KNOB.match(key).groups()
    definition, units = _system_knob(catalog, system, knob)
    if "default" not in definition:
        return MISSING
    return _knob_label(definition["default"], definition.get("type"), units)


def _insert_after_systems(flat: dict[str, str], extra: dict[str, str]) -> dict[str, str]:
    """Place the knob rows right after a file's ``systems`` rows."""
    keys = list(flat)
    last = max((i for i, k in enumerate(keys) if k.startswith("systems[")), default=len(keys) - 1)
    merged: dict[str, str] = {}
    for index, key in enumerate(keys):
        merged[key] = flat[key]
        if index == last:
            merged.update(extra)
    if not keys:
        merged.update(extra)
    return merged


def _read(reader: Callable[[str], str], value: str) -> str:
    try:
        return reader(value)
    except (ValueError, TypeError, spec.SpecError):
        return value


def effective_value(value: str, definition: dict[str, Any],
                    reader: Callable[[str], str] | None) -> str:
    """Return a cell's value as the catalog reads it (see the module docstring)."""
    if value in (MISSING, "null"):
        return _scalar(definition["default"]) if "default" in definition else MISSING
    if "values" in definition and value.startswith("[") and value.endswith("]"):
        items = [item.strip() for item in value[1:-1].split(",") if item.strip()]
        return "[" + ", ".join(sorted(items)) + "]"
    if not reader:
        return value
    # One amount per list item (resources.cpu.request: 8 / 16).
    return ITEM_SEPARATOR.join(_read(reader, part) if part != MISSING else part
                               for part in value.split(ITEM_SEPARATOR))


def field_key(key: str) -> str:
    """The catalog field a row key reads like (see :func:`catalog_fields`)."""
    general = _RE_INDEX.sub("", key)
    if general.startswith("systems.post_load."):
        return "loading." + general[len("systems."):]
    return general


# ── Matrix ────────────────────────────────────────────────────────────────────

class Row:
    """One setting: its values as written and as the catalog reads them."""

    def __init__(self, written: list[str], effective: list[str], note: str = "") -> None:
        self.written = written
        self.effective = effective
        self.note = note

    @property
    def differs(self) -> bool:
        return len(set(self.effective)) > 1


def _load(path: Path) -> dict[str, Any]:
    try:
        document = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    except yaml.YAMLError as error:
        print(f"warning: {path} is not valid YAML: {error}", file=sys.stderr)
        return {}
    return document if isinstance(document, dict) else {}


def build_matrix(files: list[Path], catalog: dict[str, Any] | None
                 ) -> tuple[list[str], dict[str, Row]]:
    """Return the row keys in order of first appearance and their rows.

    :param catalog: Read values as this catalog does; ``None`` compares the
        values as written.
    """
    documents = [_load(path) for path in files]
    if catalog:
        documents = [normalize_post_load(document) for document in documents]
    flats = [flatten(document) for document in documents]
    knobs = [resolved_knobs(catalog, document, path) if catalog else {}
             for document, path in zip(documents, files)]
    # A resolved knob row names its override as the source: the raw override
    # row would only repeat it.
    flats = [{k: v for k, v in flat.items()
              if not (_RE_OVERRIDE.match(k) and _override_to_knob(k) in found)}
             for flat, found in zip(flats, knobs)]
    flats = [_insert_after_systems(flat, {k: cell for k, (cell, _) in found.items()})
             for flat, found in zip(flats, knobs)]
    keys = merge_key_order(flats)
    fields = [catalog_fields(catalog, (d.get("workload") or {}).get("name"))
              if catalog else {} for d in documents]

    rows: dict[str, Row] = {}
    for key in keys:
        written = [flat.get(key, MISSING) for flat in flats]
        if not catalog:
            rows[key] = Row(written, written)
            continue
        if _RE_KNOB.match(key):
            default = _knob_default(catalog, key)
            effective = [found[key][1] if key in found else default for found in knobs]
            notes = ["resolved"] + ([f"default {default}"] if default != MISSING
                                    and MISSING in written else [])
            rows[key] = Row(written, effective, "; ".join(notes))
            continue
        reader = quantity_reader(catalog, key)
        general = field_key(key)
        definitions = [f.get(general, {}) for f in fields]
        effective = [effective_value(value, definition, reader)
                     for value, definition in zip(written, definitions)]
        notes = []
        defaults = {_scalar(d["default"]) for d in definitions if "default" in d}
        if len(defaults) == 1 and set(written) & {MISSING, "null"}:
            notes.append(f"default {defaults.pop()}")
        # The amounts only when reading changed a value, else they repeat the cells.
        if reader and len(set(effective)) > 1 and any(
                w not in (e, MISSING) for w, e in zip(written, effective)):
            notes.append("amounts " + ", ".join(dict.fromkeys(e for e in effective if e != MISSING)))
        rows[key] = Row(written, effective, "; ".join(notes))
    systems = list(dict.fromkeys(
        s["name"] for d in documents for s in (d.get("systems") or [])
        if isinstance(s, dict) and "name" in s))
    return collapse_systems(keys, rows, systems)


def _override_to_knob(key: str) -> str:
    system, knob = _RE_OVERRIDE.match(key).groups()
    return f"systems[{system}].knobs.{knob}"


def collapse_systems(keys: list[str], rows: dict[str, Row], systems: list[str]
                     ) -> tuple[list[str], dict[str, Row]]:
    """Show a setting once when every system has the same values in every file.

    ``systems[PostgreSQL].knobs.work_mem`` and ``systems[PgDuckDB].knobs.work_mem``
    become ``systems[*].knobs.work_mem`` (or ``systems[A,B]`` when not all
    systems have the row). Rows that differ between systems stay apart.
    """
    groups: dict[str, list[str]] = {}
    for key in keys:
        match = _RE_SYSTEM.match(key)
        if match:
            groups.setdefault(match.group(2), []).append(key)
    merged_keys: list[str] = []
    merged_rows: dict[str, Row] = {}
    for key in keys:
        match = _RE_SYSTEM.match(key)
        members = groups.get(match.group(2), []) if match else []
        if len(members) < 2:
            merged_keys.append(key)
            merged_rows[key] = rows[key]
            continue
        first = rows[members[0]]
        if any((rows[m].written, rows[m].effective, rows[m].note)
               != (first.written, first.effective, first.note) for m in members[1:]):
            merged_keys.append(key)
            merged_rows[key] = rows[key]
            continue
        if key != members[0]:
            continue
        names = [_RE_SYSTEM.match(m).group(1) for m in members]
        label = "*" if set(names) == set(systems) else ",".join(names)
        merged = f"systems[{label}]{match.group(2)}"
        merged_keys.append(merged)
        merged_rows[merged] = first
    return merged_keys, merged_rows


# ── Statistics ────────────────────────────────────────────────────────────────

@dataclass
class Distribution:
    """The values of one setting across the files, as the catalog reads them."""

    counts: Counter
    unset: Counter
    files: dict[str, list[int]]

    @classmethod
    def of(cls, row: Row) -> "Distribution":
        files: dict[str, list[int]] = {}
        for index, value in enumerate(row.effective):
            files.setdefault(value, []).append(index)
        unset = Counter(e for e, w in zip(row.effective, row.written) if w in (MISSING, "null"))
        return cls(Counter(row.effective), unset, files)

    def label(self, value: str, width: int = 0) -> str:
        """``value ×count``, with how many of them were not written."""
        text = f"{_cell(value, width)} ×{self.counts[value]}"
        return f"{text} ({self.unset[value]} unset)" if self.unset[value] else text


def _outlier_limit(total: int, share: float) -> int:
    """At most this many files may share a value for it to be an outlier."""
    return max(1, int(total * share))


def classify(dist: Distribution, total: int, share: float
             ) -> tuple[str | None, list[str], list[str]]:
    """Return the majority value, the other values and the outliers of a setting.

    A value most files have is the majority; without one there are no
    outliers, only values. An outlier is a value no more than ``share`` of the
    files have.
    """
    ranked = [value for value, _ in dist.counts.most_common()]
    majority = ranked[0] if dist.counts[ranked[0]] * 2 > total else None
    if majority is None:
        return None, ranked, []
    limit = _outlier_limit(total, share)
    outliers = [v for v in ranked[1:] if dist.counts[v] <= limit]
    others = [v for v in ranked[1:] if dist.counts[v] > limit]
    return majority, others, outliers


def _items(value: str) -> list[str] | None:
    """Split a list (``[4, 8]``) or per-configuration value (``8 / 32``) into its items."""
    if value.startswith("[") and value.endswith("]"):
        return [item.strip() for item in value[1:-1].split(",") if item.strip()]
    if ITEM_SEPARATOR in value:
        return [item.strip() for item in value.split(ITEM_SEPARATOR)]
    return None


def item_shares(values: list[str]) -> str:
    """In how many files each item of a list-valued setting occurs, most common first.

    Only for settings most files give as several short items; a single value
    counts as one item.
    """
    split = [_items(value) or [value] for value in values if value != MISSING]
    if (sum(len(items) > 1 for items in split) * 2 <= len(values)
            or any(len(item) > _ITEM_WIDTH for items in split for item in items)):
        return ""
    counts = Counter(item for items in split for item in dict.fromkeys(items))
    return ", ".join(f"{item}: {count}/{len(values)}" for item, count in counts.most_common())


def statistics_markdown(labels: list[str], runs: list[Run | None], keys: list[str],
                        rows: dict[str, Row], diff_only: bool, width: int,
                        share: float) -> list[str]:
    """The statistics table: how common each setting's values are, and the outliers."""
    total = len(labels)
    models = [run.short_model if run else MISSING for run in runs]
    per_model = list(dict.fromkeys(models)) if len(set(models)) > 1 else []
    lines = [
        "## Statistics", "",
        f"Majority: the value more than half of the {total} files have. Outliers: values"
        f" at most {_outlier_limit(total, share)} file(s) have ({share:.0%}), when there is a"
        f" majority. Values as the catalog reads them; \"unset\" files get the default.", "",
        "Items: for a list (``[4, 8]``) or one value per configuration (``8 / 32``), in how"
        " many files each item occurs.", "",
        "| setting | majority | share | other values | outliers | items |"
        + "".join(f" {m} |" for m in per_model),
        "|---|---|---|---|---|---|" + "---|" * len(per_model),
    ]
    for key in keys:
        row = rows[key]
        if diff_only and not row.differs:
            continue
        dist = Distribution.of(row)
        majority, others, outliers = classify(dist, total, share)
        if len(dist.counts) * 2 > total > 1 and majority is None:
            # Free text (title, hypothesis): the values themselves tell nothing.
            cells = [MISSING, "", f"{len(dist.counts)} distinct values", "", ""]
        else:
            top = majority if majority is not None else others.pop(0)
            shown = others[:6]
            rest = f", +{len(others) - len(shown)} more" if len(others) > len(shown) else ""
            cells = [
                dist.label(top, width) + ("" if majority is not None else " (no majority)"),
                f"{dist.counts[top]}/{total} ({dist.counts[top] / total:.0%})",
                ", ".join(dist.label(v, width) for v in shown) + rest,
                "; ".join(
                    dist.label(v, width) + ": " + ", ".join(
                        labels[i] + (f" ({models[i]})" if per_model else "")
                        for i in dist.files[v]) for v in outliers),
                item_shares(row.effective) if row.differs else "",
            ]
        for model in per_model:
            values = Counter(v for v, m in zip(row.effective, models) if m == model)
            value, count = values.most_common(1)[0]
            size = sum(values.values())
            cells.append(f"{_cell(value, width)} {count}/{size}" if count < size
                         else _cell(value, width))
        lines.append(f"| {_cell(key, 0)} | " + " | ".join(cells) + " |")
    differing = sum(rows[k].differs for k in keys)
    lines += ["", f"{len(keys)} settings: {len(keys) - differing} the same in all {total} files,"
              f" {differing} differ."]
    return lines + [""]


def write_statistics_csv(target: str, files: list[Path], runs: list[Run | None],
                         keys: list[str], rows: dict[str, Row], diff_only: bool) -> None:
    """One line per setting and value: its count, how many unset, and its files."""
    models = [run.model if run else "" for run in runs]
    with open(target, "w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle)
        writer.writerow(["setting", "value", "count", "share", "unset", "models", "files"])
        for key in keys:
            row = rows[key]
            if diff_only and not row.differs:
                continue
            dist = Distribution.of(row)
            for value, count in dist.counts.most_common():
                indices = dist.files[value]
                writer.writerow([key, value, count, round(count / len(files), 4),
                                 dist.unset[value],
                                 "; ".join(dict.fromkeys(models[i] for i in indices)),
                                 "; ".join(str(files[i]) for i in indices)])


# ── Groups ────────────────────────────────────────────────────────────────────

_RE_SYSTEM_PREFIX = re.compile(r"^systems\[[^\]]*\]")
_RE_NUMBER = re.compile(r"^-?\d+(?:\.\d+)?")
_ITEM_OPERATORS = {"has_all", "has_any", "lacks_any"}
_NUMBER_OPERATORS = {"min_ge", "min_lt", "max_ge", "max_lt", "items_lt", "items_ge"}
_VALUE_OPERATORS = {"is", "is_not", "in", "not_in", "written_contains"}
OPERATORS = _ITEM_OPERATORS | _NUMBER_OPERATORS | _VALUE_OPERATORS


@dataclass
class Group:
    """A named class of designs, with the conditions that put a design in it."""

    name: str
    expect: str = ""
    conditions: list[dict[str, Any]] = field(default_factory=list)
    match_all: bool = False


def _rule_value(value: Any) -> str:
    """A rule's value spelled like a matrix cell (``[1, 13, 18]``, ``true``)."""
    if isinstance(value, list):
        return "[" + ", ".join(_scalar(item) for item in value) + "]"
    return _scalar(value)


def load_groups(path: str) -> list[Group]:
    """Read the grouping rules: groups in order, the first that matches wins.

    A group with ``any:`` matches when one of its conditions holds, one with
    ``all:`` when every condition holds, and one with neither matches every
    design, so it belongs last.
    """
    document = yaml.safe_load(Path(path).read_text(encoding="utf-8")) or {}
    groups = []
    for entry in document.get("groups") or []:
        if "any" in entry and "all" in entry:
            raise ValueError(f"group {entry.get('name')!r}: use any or all, not both")
        conditions = entry.get("all") or entry.get("any") or []
        for condition in conditions:
            operators = set(condition) - {"setting"}
            if "setting" not in condition or len(operators) != 1 or not operators <= OPERATORS:
                raise ValueError(f"group {entry.get('name')!r}: a condition needs a setting "
                                 f"and one of {sorted(OPERATORS)}, not {condition}")
        groups.append(Group(str(entry["name"]), str(entry.get("expect") or "").strip(),
                            list(conditions), "all" in entry))
    if not groups:
        raise ValueError(f"{path} defines no groups")
    return groups


def _matching_rows(rows: dict[str, Row], setting: str) -> list[Row]:
    """The rows a rule's setting names; ``systems[*]`` names every system's row."""
    if setting in rows:
        return [rows[setting]]
    general = _RE_SYSTEM_PREFIX.sub("systems[*]", setting)
    return [row for key, row in rows.items()
            if _RE_SYSTEM_PREFIX.sub("systems[*]", key) == general]


def _numbers(value: str) -> list[float]:
    found = []
    for item in _items(value) or [value]:
        match = _RE_NUMBER.match(item.strip())
        if match:
            found.append(float(match.group(0)))
    return found


def _holds(operator: str, expected: Any, effective: str, written: str) -> bool:
    """Whether one design's value of a setting meets one condition."""
    if operator == "written_contains":
        return str(expected) in written
    if operator in ("is", "is_not"):
        return (effective == _rule_value(expected)) == (operator == "is")
    if operator in ("in", "not_in"):
        return (effective in {_rule_value(v) for v in expected}) == (operator == "in")
    if operator in _ITEM_OPERATORS:
        items = set(_items(effective) or [effective])
        wanted = {_scalar(v) for v in (expected if isinstance(expected, list) else [expected])}
        if operator == "has_all":
            return wanted <= items
        if operator == "has_any":
            return bool(wanted & items)
        return not wanted <= items
    if operator in ("items_lt", "items_ge"):
        count = len([i for i in (_items(effective) or [effective]) if i != MISSING])
        return count < expected if operator == "items_lt" else count >= expected
    numbers = _numbers(effective)
    if not numbers:
        return False
    value = min(numbers) if operator.startswith("min") else max(numbers)
    return value >= expected if operator.endswith("_ge") else value < expected


def _condition_reason(condition: dict[str, Any], rows: dict[str, Row], index: int) -> str | None:
    """Why a design meets a condition (``post_load.statistics = false``), else ``None``."""
    operator = next(k for k in condition if k != "setting")
    for row in _matching_rows(rows, condition["setting"]):
        effective, written = row.effective[index], row.written[index]
        if _holds(operator, condition[operator], effective, written):
            shown = written if operator == "written_contains" else effective
            return f"{condition['setting']} = {shown}"
    return None


def assign_groups(groups: list[Group], rows: dict[str, Row], total: int
                  ) -> list[tuple[Group | None, list[str]]]:
    """Return each design's group and the conditions that put it there."""
    assigned = []
    for index in range(total):
        found: tuple[Group | None, list[str]] = (None, [])
        for group in groups:
            reasons = [_condition_reason(c, rows, index) for c in group.conditions]
            met = [r for r in reasons if r is not None]
            if (not group.conditions or (group.match_all and len(met) == len(reasons))
                    or (not group.match_all and met)):
                found = (group, met)
                break
        assigned.append(found)
    return assigned


def groups_markdown(groups: list[Group], labels: list[str], runs: list[Run | None],
                    assigned: list[tuple[Group | None, list[str]]], width: int) -> list[str]:
    """The groups: how many designs each has, per model, and why each design is in it."""
    models = [run.short_model if run else MISSING for run in runs]
    per_model = list(dict.fromkeys(models)) if len(set(models)) > 1 else []
    lines = ["## Groups", "",
             "The first group whose conditions a design meets; the groups are checked in"
             " the order the rules list them.", "",
             "| group | designs |" + "".join(f" {m} |" for m in per_model) + " expected |",
             "|---|---|" + "---|" * len(per_model) + "---|"]
    ungrouped = [i for i, (group, _) in enumerate(assigned) if group is None]
    for group in groups + ([Group("(no group)")] if ungrouped else []):
        members = [i for i, (g, _) in enumerate(assigned)
                   if (g is group if group.name != "(no group)" else g is None)]
        counts = Counter(models[i] for i in members)
        lines.append(f"| {group.name} | {len(members)} |"
                     + "".join(f" {counts[m] or MISSING} |" for m in per_model)
                     + f" {' '.join(group.expect.split())} |")
    lines += ["", "| column | model | group | because |", "|---|---|---|---|"]
    order = {id(g): n for n, g in enumerate(groups)}
    for index in sorted(range(len(labels)),
                        key=lambda i: (order.get(id(assigned[i][0]), len(groups)), labels[i])):
        group, reasons = assigned[index]
        lines.append(f"| {labels[index]} | {models[index]} | "
                     f"{group.name if group else '(no group)'} | "
                     f"{'; '.join(_cell(r, width) for r in reasons)} |")
    return lines + [""]


def _cell(value: str, width: int) -> str:
    if width and len(value) > width:
        value = value[: width - 1] + "…"
    return value.replace("|", "\\|")


def _setting(key: str, row: Row) -> str:
    return f"{key} ({row.note})" if row.note else key


def to_markdown(files: list[Path], keys: list[str], rows: dict[str, Row],
                diff_only: bool, width: int, runs: list[Run | None] | None = None,
                outlier_share: float | None = None,
                groups: list[Group] | None = None) -> str:
    """The runs, the groups, the settings matrix and, with ``outlier_share``, the statistics."""
    labels = [column_label(f) for f in files]
    runs = runs or [None] * len(files)
    shown = [k for k in keys if not diff_only or rows[k].differs]
    lines = runs_markdown(labels, runs)
    if groups:
        lines += groups_markdown(groups, labels, runs,
                                 assign_groups(groups, rows, len(files)), width)
    lines += [
        "## Settings", "",
        "| ≠ | setting | " + " | ".join(labels) + " |",
        "|---|---|" + "---|" * len(labels),
    ]
    for key in shown:
        row = rows[key]
        mark = "≠" if row.differs else ""
        lines.append(f"| {mark} | {_cell(_setting(key, row), 0)} | "
                     + " | ".join(_cell(MISSING if v == "null" else v, width)
                                  for v in row.written) + " |")
    differing = sum(rows[k].differs for k in keys)
    lines += [
        "",
        f"{len(files)} files, {len(keys)} settings, {differing} differ"
        f" ({MISSING} = not set in that file, or null).",
        "",
        "| column | file |",
        "|---|---|",
    ]
    lines += [f"| {label} | {path} |" for label, path in zip(labels, files)]
    if outlier_share is not None:
        lines += [""] + statistics_markdown(labels, runs, keys, rows, diff_only, width,
                                            outlier_share)
    return "\n".join(lines).rstrip("\n")


def write_csv(target: str, files: list[Path], keys: list[str],
              rows: dict[str, Row], diff_only: bool) -> None:
    with open(target, "w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle)
        writer.writerow(["differs", "setting", "note"] + [str(f) for f in files])
        for key in keys:
            row = rows[key]
            if diff_only and not row.differs:
                continue
            writer.writerow([row.differs, key, row.note] + row.written)


# ── Main ──────────────────────────────────────────────────────────────────────

def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Compare validated experiment YAMLs as a settings × files matrix.")
    parser.add_argument("paths", nargs="+",
                        help="experiment YAMLs, investigation/cohort/trajectories folders")
    parser.add_argument("-d", "--diff-only", action="store_true",
                        help="show only settings whose values differ between files")
    parser.add_argument("-w", "--width", type=int, default=60,
                        help="truncate Markdown cells to this many characters; 0 = never "
                             "(default: 60)")
    parser.add_argument("-o", "--output", help="write the Markdown table to this file")
    parser.add_argument("--csv", help="also write the full matrix (untruncated) as CSV")
    parser.add_argument("--catalog", default=str(DEFAULT_CATALOG),
                        help="contract catalog for defaults, quantities and sets "
                             "(default: contracts/contract_catalog.yml)")
    parser.add_argument("--raw", action="store_true",
                        help="compare the values as written, without the catalog")
    parser.add_argument("--no-stats", action="store_true",
                        help="leave out the statistics of the settings")
    parser.add_argument("--outlier-share", type=float, default=0.1,
                        help="a value at most this share of the files have is an outlier, "
                             "when most files share another; always at least one file "
                             "(default: 0.1)")
    parser.add_argument("--stats-csv",
                        help="also write every setting's values with counts and files as CSV")
    parser.add_argument("--groups",
                        help="YAML rules that sort the designs into groups, e.g. by quality "
                             "and expected outcome (see dev/agent/groups-*.yml)")
    args = parser.parse_args(argv)

    files = find_specifications(args.paths)
    if not files:
        print("no experiment specifications found", file=sys.stderr)
        return 1
    try:
        groups = load_groups(args.groups) if args.groups else None
    except (OSError, ValueError, KeyError, yaml.YAMLError) as error:
        print(f"error: --groups {args.groups}: {error}", file=sys.stderr)
        return 1
    catalog = None
    if not args.raw:
        catalog = yaml.safe_load(Path(args.catalog).read_text(encoding="utf-8"))
    keys, rows = build_matrix(files, catalog)
    runs = [read_run(path) for path in files]
    markdown = to_markdown(files, keys, rows, args.diff_only, args.width, runs,
                           None if args.no_stats else args.outlier_share, groups)
    if args.output:
        Path(args.output).write_text(markdown + "\n", encoding="utf-8")
    else:
        sys.stdout.reconfigure(encoding="utf-8")
        print(markdown)
    if args.csv:
        write_csv(args.csv, files, keys, rows, args.diff_only)
    if args.stats_csv:
        write_statistics_csv(args.stats_csv, files, runs, keys, rows, args.diff_only)
    return 0


if __name__ == "__main__":
    sys.exit(main())
