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
    python scripts/compare-validated-experiments.py D:/data/benchmarks/agent/cohorts/20261215T232446457541
    python scripts/compare-validated-experiments.py D:/data/benchmarks/agent/2026121* --diff-only
    python scripts/compare-validated-experiments.py inbox/a.yml inbox/b.yml --csv designs.csv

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
import re
import sys
from pathlib import Path
from typing import Any, Callable

import yaml

# The working tree, not an installed copy, decides how the catalog is read.
REPO_ROOT = Path(__file__).resolve().parents[1]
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


def _cell(value: str, width: int) -> str:
    if width and len(value) > width:
        value = value[: width - 1] + "…"
    return value.replace("|", "\\|")


def _setting(key: str, row: Row) -> str:
    return f"{key} ({row.note})" if row.note else key


def to_markdown(files: list[Path], keys: list[str], rows: dict[str, Row],
                diff_only: bool, width: int) -> str:
    labels = [column_label(f) for f in files]
    shown = [k for k in keys if not diff_only or rows[k].differs]
    lines = [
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
    return "\n".join(lines)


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
    args = parser.parse_args(argv)

    files = find_specifications(args.paths)
    if not files:
        print("no experiment specifications found", file=sys.stderr)
        return 1
    catalog = None
    if not args.raw:
        catalog = yaml.safe_load(Path(args.catalog).read_text(encoding="utf-8"))
    keys, rows = build_matrix(files, catalog)
    markdown = to_markdown(files, keys, rows, args.diff_only, args.width)
    if args.output:
        Path(args.output).write_text(markdown + "\n", encoding="utf-8")
    else:
        sys.stdout.reconfigure(encoding="utf-8")
        print(markdown)
    if args.csv:
        write_csv(args.csv, files, keys, rows, args.diff_only)
    return 0


if __name__ == "__main__":
    sys.exit(main())
