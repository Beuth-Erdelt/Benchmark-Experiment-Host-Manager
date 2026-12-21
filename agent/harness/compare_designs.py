"""Compare designs: the validated experiment specifications of several studies.

``bexhoma agent compare design`` puts the designs side by side, e.g. the
replicas of ``bexhoma agent lifecycle --replicas N --dry-run``: one row per
setting (a flattened YAML key path), one column per design. Which studies to
compare is the command line's business (:mod:`agent.harness.compare`); this
module takes their directories, or experiment YAML files, and picks the design
of each:

- ``initial``: the design of the first phase, ``phases/01-design``,
- ``latest``: the design of the last phase that validated one, a follow-up
  when an interpretation authored one,
- ``all``: every validated design, follow-ups included; a column of a later
  phase is labelled ``<study>/<NN-phase>``.

A study copied from another one (``copy_of`` in ``study.yml``, as
``lifecycle --interpret --replicas N`` makes them) carries that one's design.
Of the studies that share an origin only the first named is compared, unless
copies are asked for. When the studies ask different questions (``task.txt``),
the output says which column asks which.

The output has five parts, a sixth with grouping rules and one per field to
show in full:

- **Runs**: per design from a study, the model, the turns of its phase and the
  ``validate`` calls, how many were refused and by which check, read from the
  study's trajectory; with more than one model also a summary per model.
- **Groups** (with rules): each design in the first group of the rules whose
  conditions it meets, with the conditions that put it there, and per group
  how many designs each model has and what outcome to expect. The rules belong
  to a question, not to this module: a rule file may say which (``question:``,
  the text of the ``task.txt`` it was written for), and :func:`find_rules`
  picks the file in ``<trajectories>/groups/`` written for the question every
  design asks. See ``dev/agent/groups-pgduckdb-aggregation.yml``. A condition names a
  ``setting`` as the matrix does (``systems[*]`` matches every system) and one
  operator: ``is``, ``is_not``, ``in``, ``not_in`` (values as the catalog reads
  them), ``has_all``, ``has_any``, ``lacks_any`` (list items), ``min_ge``,
  ``min_lt``, ``max_ge``, ``max_lt`` (the smallest or largest number among the
  items), ``items_lt``, ``items_ge`` (how many items), or ``written_contains``
  (the cell as written, e.g. ``(override)``).
- **Settings**: the matrix, one row per setting and one column per design.
- **Statistics**: per setting, the most common value and how many designs
  have it, the other values with their counts, and the outliers: values that
  at most a given share of the designs have (at least one), named with their
  designs and models. A setting without a value most designs share lists only
  how many distinct values it has. With more than one model, each model's most
  common value is shown too. A count like ``false ×12 (7 unset)`` means 7 of
  the 12 designs did not write the setting and get the catalog default. For
  lists and per-configuration values (``workload.rounds``,
  ``resources.cpu.request: 8 / 32``), the items column says in how many
  designs each item occurs (``4: 37/40``), as such a setting rarely has a
  majority.
- **Medoid** (with the statistics, from three designs on): the most typical
  design, the one with the fewest differences to all the others, and the next
  ones. Unlike a design assembled from the most common values, it is one an
  agent wrote, and it does not depend on how ties between common values are
  broken. A difference is a setting whose values differ, each counting 1: free
  text (title, hypothesis) is left out, a knob both designs get from
  ``derive:`` follows from their resources and is not counted again (an
  ``override:`` counts), and a resource's request and limit are one setting.
  Several designs may tie; the section then says what they differ in. With
  more than one model, each model's own medoid is shown too.
- **Texts** (``--text FIELD``, repeatable): a field such as the hypothesis in
  full, one section per field, the most typical design first by the same
  differences as the medoid, grouped by model when there are several, medoids
  marked. ``designs.csv`` always carries the title and hypothesis.

Cells show the values as written. Whether a row differs is decided on the
values as the catalog reads them, unless no catalog is given:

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
per configuration (``8 / 64 (derive)``); a design that does not set the knob
counts as the catalog's default for it. Such a row names ``override`` as its
source, so the raw ``override.<knob>`` row is left out.

Rows are normalized so that one setting is one row:

- lists of unnamed mappings show one row per field, the items joined by
  `` / `` (``resources.cpu.request: 8 / 16``); a one-item ``memory:`` list
  reads like a ``memory:`` mapping,
- with the catalog, ``loading.post_load`` and ``systems[X].post_load`` become
  the post_load each system resolves to (``systems[X].post_load.indexes``),
- a setting with the same values for every system in every design is shown
  once as ``systems[*]``,
- a setting only some designs have stays next to its neighbours.

In the Markdown table ``null`` shows as ``–``, like an unset field.

Nothing here reaches the model.

    bexhoma agent compare design ID|PATH [...] [--phase initial|latest|all] [--groups FILE|NAME]
                                 [--text FIELD ...]

Authors: Patrick K. Erdelt
Copyright (C) 2026 Patrick K. Erdelt
SPDX-License-Identifier: AGPL-3.0-or-later
See LICENSE for details.
"""
from __future__ import annotations

import csv
import re
import statistics
import sys
from collections import Counter
from collections.abc import Sequence
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Callable

import yaml

from agent.harness import study as study_record, trajectory, validation
from bexhoma import spec, spec_argv

__all__ = ["CSV_TEXTS", "FREE_TEXT", "GROUPS_DIRECTORY", "PHASES", "Design", "Group", "Row",
           "Rules", "Run", "assign_groups", "build_matrix", "differing", "distance_matrix",
           "field_text", "find_rules", "load", "load_rules", "medoids", "other_questions",
           "read_run", "render", "texts_markdown", "write_csv"]

VALIDATED_NAME = "validated-experiment.yml"
#: Which designs of a study to compare (see the module docstring).
PHASES = ("initial", "latest", "all")
#: Where rule files live below the trajectories, one per question.
GROUPS_DIRECTORY = "groups"
_RULE_SUFFIXES = (".yml", ".yaml")
MISSING = "–"
ITEM_SEPARATOR = " / "
_QUESTION_FILE = "task.txt"
_QUESTION_WIDTH = 120
_RE_INDEX = re.compile(r"\[[^\]]*\]")
_RE_RESOURCE_MEMORY = re.compile(r"^resources\.(memory|storage)\.(request|limit|size)$")
_RE_RESOURCE_CPU = re.compile(r"^resources\.cpu\.(request|limit)$")
_RE_OVERRIDE = re.compile(r"^systems\[([^\]]+)\]\.override\.(.+)$")
_RE_KNOB = re.compile(r"^systems\[([^\]]+)\]\.knobs\.(.+)$")
_RE_SYSTEM = re.compile(r"^systems\[([^\]]+)\](\..+)$")
_ITEM_WIDTH = 24  # longer "items" are free text, not a list
_BINARY_UNITS = (("Ti", 1024 ** 4), ("Gi", 1024 ** 3), ("Mi", 1024 ** 2), ("Ki", 1024))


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


def read_run(study: Path, phase: str) -> Run | None:
    """Return how the agent arrived at the design of one phase, else ``None``.

    :param study: The study directory.
    :param phase: The phase folder's name, ``NN-<phase>``.
    :return: The run, or ``None`` when the trajectory has no such phase.
    :rtype: Run | None
    """
    number = phase.split("-", 1)[0]
    events = trajectory.phase_events(study, int(number)) if number.isdigit() else []
    if not events:
        return None
    run = Run()
    for event in events:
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


# ── Designs ───────────────────────────────────────────────────────────────────

@dataclass
class Design:
    """One design to compare: its file, its study and phase, and how it came about."""

    label: str
    path: Path
    document: dict[str, Any]
    study: Path | None = None
    phase: str | None = None
    run: Run | None = None
    question: str | None = None


def _load(path: Path) -> dict[str, Any]:
    try:
        document = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    except (OSError, yaml.YAMLError) as error:
        print(f"warning: {path} is not valid YAML: {error}", file=sys.stderr)
        return {}
    return document if isinstance(document, dict) else {}


def _question(study: Path) -> str | None:
    """The question a study asks, whitespace normalised, or ``None`` when unknown."""
    path = study / _QUESTION_FILE
    if not path.is_file():
        return None
    return " ".join(path.read_text(encoding="utf-8", errors="replace").split()) or None


def _origin(study: Path) -> str:
    """The study whose design a study carries: the one it was copied from, else itself."""
    record = study_record.load(study) or {}
    return str(record.get("copy_of") or study.name)


def _label(study: Path, phase: str) -> str:
    return study.name if phase.startswith("01-") else f"{study.name}/{phase}"


def _design_phases(study: Path, phase: str) -> list[Path]:
    """The phase folders of a study whose designs to compare."""
    folders = [folder for folder in trajectory.phase_directories(study)
               if (folder / VALIDATED_NAME).is_file()]
    if phase == "initial":
        return [folder for folder in folders[:1] if folder.name.startswith("01-")]
    if phase == "latest":
        return folders[-1:]
    return folders


def _study_design(study: Path, folder: Path) -> Design:
    path = folder / VALIDATED_NAME
    return Design(_label(study, folder.name), path, _load(path), study, folder.name,
                  read_run(study, folder.name), _question(study))


def _file_design(path: Path) -> Design:
    """A design given as a file; one inside a study's phase folder keeps its study."""
    if path.name == VALIDATED_NAME and path.parent.parent.name == trajectory.PHASES_DIRECTORY:
        return _study_design(path.parent.parent.parent, path.parent)
    return Design(path.stem, path, _load(path))


def load(paths: Sequence[Path], phase: str = "initial", keep_copies: bool = False
         ) -> tuple[list[Design], list[str]]:
    """Return the designs to compare, in the order given, and what was left out.

    :param paths: Study directories and experiment YAML files.
    :param phase: ``initial``, ``latest`` or ``all`` (see the module docstring).
    :param keep_copies: Also compare a study whose origin an earlier study shares.
    :return: The designs, and one line per study left out and why.
    :rtype: tuple[list[Design], list[str]]
    """
    if phase not in PHASES:
        raise ValueError(f"phase must be one of {', '.join(PHASES)}, not {phase!r}")
    designs: list[Design] = []
    skipped: list[str] = []
    origins: dict[str, str] = {}
    for path in paths:
        if path.is_file():
            designs.append(_file_design(path))
            continue
        origin = _origin(path)
        if origin in origins and not keep_copies:
            skipped.append(f"{path.name}: carries the design of {origin}, "
                           f"compared as {origins[origin]}")
            continue
        origins.setdefault(origin, path.name)
        folders = _design_phases(path, phase)
        if not folders:
            skipped.append(f"{path.name}: no validated design (--phase {phase})")
        designs.extend(_study_design(path, folder) for folder in folders)
    return designs, skipped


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
            return lambda value: _bytes_label(validation.knob_number(value, "memory", units))
    return None


def _knob_label(value: Any, knob_type: str | None, units: list[str]) -> str:
    """Show a knob value; a memory knob as an amount (``16Gi``)."""
    if knob_type == "memory" and value is not None:
        try:
            return _bytes_label(validation.knob_number(value, "memory", units))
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


def build_matrix(designs: Sequence[Design], catalog: dict[str, Any] | None
                 ) -> tuple[list[str], dict[str, Row]]:
    """Return the row keys in order of first appearance and their rows.

    :param designs: From :func:`load`.
    :param catalog: Read values as this catalog does; ``None`` compares the
        values as written.
    :return: The row keys and the rows, one per setting.
    """
    files = [design.path for design in designs]
    documents = [design.document for design in designs]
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
    """The values of one setting across the designs, as the catalog reads them."""

    counts: Counter
    unset: Counter
    designs: dict[str, list[int]]

    @classmethod
    def of(cls, row: Row) -> "Distribution":
        designs: dict[str, list[int]] = {}
        for index, value in enumerate(row.effective):
            designs.setdefault(value, []).append(index)
        unset = Counter(e for e, w in zip(row.effective, row.written) if w in (MISSING, "null"))
        return cls(Counter(row.effective), unset, designs)

    def label(self, value: str, width: int = 0) -> str:
        """``value ×count``, with how many of them were not written."""
        text = f"{_cell(value, width)} ×{self.counts[value]}"
        return f"{text} ({self.unset[value]} unset)" if self.unset[value] else text


def _outlier_limit(total: int, share: float) -> int:
    """At most this many designs may share a value for it to be an outlier."""
    return max(1, int(total * share))


def classify(dist: Distribution, total: int, share: float
             ) -> tuple[str | None, list[str], list[str]]:
    """Return the majority value, the other values and the outliers of a setting.

    A value most designs have is the majority; without one there are no
    outliers, only values. An outlier is a value no more than ``share`` of the
    designs have.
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
    """In how many designs each item of a list-valued setting occurs, most common first.

    Only for settings most designs give as several short items; a single value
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
        f"Majority: the value more than half of the {total} designs have. Outliers: values"
        f" at most {_outlier_limit(total, share)} design(s) have ({share:.0%}), when there is a"
        f" majority. Values as the catalog reads them; \"unset\" designs get the default.", "",
        "Items: for a list (``[4, 8]``) or one value per configuration (``8 / 32``), in how"
        " many designs each item occurs.", "",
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
                        for i in dist.designs[v]) for v in outliers),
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
    lines += ["", f"{len(keys)} settings: {len(keys) - differing} the same in all {total} designs,"
              f" {differing} differ."]
    return lines + [""]


# ── Medoid ────────────────────────────────────────────────────────────────────

#: Free text: two designs nearly always word it differently, which tells nothing.
FREE_TEXT = ("title", "hypothesis")
_RE_RESOURCE_FAMILY = re.compile(r"^(resources\.(?:cpu|memory))\.(?:request|limit)$")
_DERIVED = " (derive)"
#: How many designs after the medoid(s) the Markdown lists.
_NEXT_DESIGNS = 3


def _family(key: str) -> str:
    """The setting a row counts as: a resource's request and limit are one."""
    match = _RE_RESOURCE_FAMILY.match(key)
    return match.group(1) if match else key


def differing(keys: list[str], rows: dict[str, Row], indices: Sequence[int]
              ) -> dict[str, list[str]]:
    """Return the settings on which the designs ``indices`` differ, with their rows.

    Values as the catalog reads them, each setting counted once:

    - free text (:data:`FREE_TEXT`) is left out,
    - a knob every one of these designs gets from ``derive:`` is left out, as it
      follows from settings that are counted already; an ``override:`` counts,
    - a resource's request and limit are one setting (``resources.cpu``).

    :param keys: From :func:`build_matrix`, as are ``rows``.
    :param indices: The designs, by position.
    :return: ``{setting: [row keys that differ]}``, in row order.
    :rtype: dict[str, list[str]]
    """
    found: dict[str, list[str]] = {}
    for key in keys:
        if key in FREE_TEXT:
            continue
        row = rows[key]
        if len({row.effective[i] for i in indices}) < 2:
            continue
        if _RE_KNOB.match(key) and all(row.written[i].endswith(_DERIVED) for i in indices):
            continue
        found.setdefault(_family(key), []).append(key)
    return found


def distance_matrix(keys: list[str], rows: dict[str, Row], total: int) -> list[list[int]]:
    """Return how many settings each pair of designs differs on (see :func:`differing`)."""
    matrix = [[0] * total for _ in range(total)]
    for a in range(total):
        for b in range(a + 1, total):
            matrix[a][b] = matrix[b][a] = len(differing(keys, rows, (a, b)))
    return matrix


def medoids(matrix: list[list[int]], indices: Sequence[int] | None = None
            ) -> tuple[list[int], dict[int, int]]:
    """Return the medoids of some designs and each one's sum of distances to the others.

    The medoid is the design with the smallest sum; all of them when several tie.

    :param matrix: From :func:`distance_matrix`.
    :param indices: The designs to choose among and sum over; default all.
    :return: The medoids by position, and the sums.
    :rtype: tuple[list[int], dict[int, int]]
    """
    indices = list(range(len(matrix))) if indices is None else list(indices)
    sums = {a: sum(matrix[a][b] for b in indices) for a in indices}
    if not sums:
        return [], sums
    least = min(sums.values())
    return [a for a in indices if sums[a] == least], sums


def medoid_markdown(labels: list[str], runs: list[Run | None], keys: list[str],
                    rows: dict[str, Row], width: int, raw: bool,
                    matrix: list[list[int]] | None = None) -> list[str]:
    """The medoid: the most typical design, the next ones, and how tied medoids differ."""
    total = len(labels)
    if total < 3:
        return []
    if matrix is None:
        matrix = distance_matrix(keys, rows, total)
    found, sums = medoids(matrix)
    models = [run.short_model if run else MISSING for run in runs]
    counted = len(differing(keys, rows, range(total)))
    lines = [
        "## Medoid", "",
        "The design with the fewest differences to all the others. A difference is a setting"
        " whose values differ, each counting 1; "
        + ("values as written, so a derived knob counts like a choice." if raw else
           "values as the catalog reads them. Left out: title and hypothesis, and a knob both"
           " designs get derived from their resources. A resource's request and limit count"
           " as one setting.")
        + f" {counted} settings differ among the {total} designs.", "",
        "| rank | column | model | differences | mean per design |",
        "|---|---|---|---|---|",
    ]
    ranked = sorted(range(total), key=lambda i: (sums[i], labels[i]))
    shown = ranked[:len(found) + _NEXT_DESIGNS]
    for index in shown:
        rank = 1 + sum(value < sums[index] for value in sums.values())
        lines.append(f"| {rank} | {labels[index]} | {models[index]} | {sums[index]}"
                     f" | {sums[index] / (total - 1):.2f} |")
    if len(found) > 1:
        lines += ["", f"{len(found)} designs tie as medoid. They differ in:", "",
                  "| setting | " + " | ".join(labels[i] for i in found) + " |",
                  "|---|" + "---|" * len(found)]
        for setting, members in differing(keys, rows, found).items():
            row = rows[members[0]]
            lines.append(f"| {_cell(setting, 0)} | "
                         + " | ".join(_cell(row.effective[i], width) for i in found) + " |")
    per_model = list(dict.fromkeys(models)) if len(set(models)) > 1 else []
    if per_model:
        lines += ["", "Per model, among its own designs:", "",
                  "| model | designs | medoid | differences | mean per design |",
                  "|---|---|---|---|---|"]
        for model in per_model:
            members = [i for i, m in enumerate(models) if m == model]
            best, own = medoids(matrix, members)
            others = max(len(members) - 1, 1)
            lines.append(f"| {model} | {len(members)} | {', '.join(labels[i] for i in best)}"
                         f" | {own[best[0]]} | {own[best[0]] / others:.2f} |")
    return lines + [""]


# ── Texts ─────────────────────────────────────────────────────────────────────

#: Fields every row of ``designs.csv`` carries in full.
CSV_TEXTS = ("title", "hypothesis")


def field_text(document: dict[str, Any], path: str) -> str | None:
    """Return a field of a design as one line of text, or ``None`` when it is not set.

    :param document: The design.
    :param path: A dotted path (``hypothesis``, ``workload.name``).
    :return: The text, whitespace normalised; a list or mapping in YAML flow style.
    :rtype: str | None
    """
    node: Any = document
    for part in path.split("."):
        if not isinstance(node, dict) or part not in node:
            return None
        node = node[part]
    if node is None:
        return None
    if isinstance(node, (dict, list)):
        return yaml.safe_dump(node, default_flow_style=True, sort_keys=False).strip()
    return _scalar(node)


def _medoid_marks(labels: list[str], models: list[str], matrix: list[list[int]]
                  ) -> dict[int, list[str]]:
    """Which designs are a medoid: of all designs, and of their model's."""
    marks: dict[int, list[str]] = {}
    if len(labels) >= 3:
        for index in medoids(matrix)[0]:
            marks.setdefault(index, []).append("medoid")
    if len(set(models)) > 1:
        for model in dict.fromkeys(models):
            members = [i for i, m in enumerate(models) if m == model]
            if len(members) > 1:
                for index in medoids(matrix, members)[0]:
                    marks.setdefault(index, []).append(f"medoid of {model}")
    return marks


def texts_markdown(designs: Sequence[Design], fields: Sequence[str],
                   matrix: list[list[int]]) -> list[str]:
    """One section per field: its full text in every design, most typical design first.

    With several models, grouped by model in order of first appearance.
    """
    labels = [design.label for design in designs]
    models = [design.run.short_model if design.run else MISSING for design in designs]
    sums = [sum(distances) for distances in matrix]
    marks = _medoid_marks(labels, models, matrix)
    groups = list(dict.fromkeys(models)) if len(set(models)) > 1 else [None]
    lines: list[str] = []
    for path in fields:
        lines += [f"## {path}", "",
                  f"The {path} of each design in full, the most typical design first: by"
                  " its differences to all designs, counted as for the medoid.", ""]
        for model in groups:
            members = [i for i, m in enumerate(models) if model is None or m == model]
            if model is not None:
                lines += [f"### {model}", ""]
            for index in sorted(members, key=lambda i: (sums[i], labels[i])):
                mark = f" ({', '.join(marks[index])})" if index in marks else ""
                text = field_text(designs[index].document, path)
                lines += [f"**{labels[index]}**: {sums[index]} differences{mark}", "",
                          text if text is not None else MISSING, ""]
    return lines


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


@dataclass
class Rules:
    """A rule file: the groups in order, and the question they were written for."""

    path: Path
    groups: list[Group]
    question: str | None = None


def _normalised(text: Any) -> str | None:
    """A question with its whitespace normalised, or ``None`` when there is none."""
    if text is None:
        return None
    return " ".join(str(text).split()) or None


def _read_rules(path: Path) -> dict[str, Any]:
    document = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    if not isinstance(document, dict):
        raise ValueError(f"{path} is no mapping of question and groups")
    return document


def load_rules(path: str | Path) -> Rules:
    """Read a rule file: groups in order, the first that matches wins.

    A group with ``any:`` matches when one of its conditions holds, one with
    ``all:`` when every condition holds, and one with neither matches every
    design, so it belongs last.

    :param path: The rule file.
    :return: The rules.
    :rtype: Rules
    :raises ValueError: When the file defines no groups, or a group or
        condition is malformed.
    """
    path = Path(path)
    document = _read_rules(path)
    groups = []
    for entry in document.get("groups") or []:
        if not isinstance(entry, dict) or "name" not in entry:
            raise ValueError(f"{path}: every group needs a name, not {entry!r}")
        if "any" in entry and "all" in entry:
            raise ValueError(f"group {entry.get('name')!r}: use any or all, not both")
        conditions = entry.get("all") or entry.get("any") or []
        for condition in conditions:
            operators = set(condition) - {"setting"} if isinstance(condition, dict) else set()
            if ("setting" not in condition or len(operators) != 1
                    or not operators <= OPERATORS):
                raise ValueError(f"group {entry.get('name')!r}: a condition needs a setting "
                                 f"and one of {sorted(OPERATORS)}, not {condition}")
        groups.append(Group(str(entry["name"]), str(entry.get("expect") or "").strip(),
                            list(conditions), "all" in entry))
    if not groups:
        raise ValueError(f"{path} defines no groups")
    return Rules(path, groups, _normalised(document.get("question")))


def find_rules(designs: Sequence[Design], folder: Path) -> tuple[Rules | None, list[str]]:
    """Return the rule file in ``folder`` written for the question the designs ask.

    Only when every design whose question is known asks the same one. A file
    that cannot be read is passed over, as it may belong to another question.

    :param designs: From :func:`load`.
    :param folder: The rule files, ``<trajectories>/groups``.
    :return: The rules, or ``None`` when no file was written for that question,
        and one line per file passed over.
    :rtype: tuple[Rules | None, list[str]]
    :raises ValueError: When several files were written for that question, or
        the one that was is malformed.
    """
    questions = {design.question for design in designs if design.question}
    if len(questions) != 1 or not folder.is_dir():
        return None, []
    question = questions.pop()
    matches, passed = [], []
    for path in sorted(folder.iterdir()):
        if path.suffix not in _RULE_SUFFIXES or not path.is_file():
            continue
        try:
            written_for = _normalised(_read_rules(path).get("question"))
        except (OSError, ValueError, yaml.YAMLError) as error:
            passed.append(f"{path}: {error}")
            continue
        if written_for == question:
            matches.append(path)
    if len(matches) > 1:
        raise ValueError("several rule files were written for this question: "
                         + ", ".join(str(path) for path in matches) + "; pick one with --groups")
    return (load_rules(matches[0]) if matches else None), passed


def other_questions(rules: Rules, designs: Sequence[Design]) -> list[str]:
    """Return the labels of the designs that ask another question than the rules were written for."""
    if rules.question is None:
        return []
    return [design.label for design in designs
            if design.question is not None and design.question != rules.question]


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


def groups_markdown(rules: Rules, labels: list[str], runs: list[Run | None],
                    assigned: list[tuple[Group | None, list[str]]], width: int,
                    others: Sequence[str] = ()) -> list[str]:
    """The groups: how many designs each has, per model, and why each design is in it."""
    groups = rules.groups
    models = [run.short_model if run else MISSING for run in runs]
    per_model = list(dict.fromkeys(models)) if len(set(models)) > 1 else []
    lines = ["## Groups", "",
             f"Rules: {rules.path}"
             + (f", written for the question \"{_cell(rules.question, width and _QUESTION_WIDTH)}\""
                if rules.question else "") + ".", ""]
    if others:
        lines += [f"These designs ask another question, so the rules may not fit them:"
                  f" {', '.join(others)}.", ""]
    lines += ["The first group whose conditions a design meets; the groups are checked in"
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


def _questions_markdown(designs: Sequence[Design], width: int) -> list[str]:
    """Which column asks which question, when the designs answer more than one."""
    asked: dict[str, list[str]] = {}
    for design in designs:
        if design.question is not None:
            asked.setdefault(design.question, []).append(design.label)
    if len(asked) < 2:
        return []
    lines = [f"The designs answer {len(asked)} different questions; comparing them"
             " compares the questions as well.", "", "| question | columns |", "|---|---|"]
    for question, labels in asked.items():
        lines.append(f"| {_cell(question, width and _QUESTION_WIDTH)} | {', '.join(labels)} |")
    return lines + [""]


def render(designs: Sequence[Design], keys: list[str], rows: dict[str, Row], *,
           diff_only: bool = False, width: int = 60, outlier_share: float | None = 0.1,
           rules: Rules | None = None, catalog: str | None = None,
           phase: str = "initial", texts: Sequence[str] = ()) -> str:
    """Return the comparison as Markdown.

    :param designs: From :func:`load`.
    :param keys: From :func:`build_matrix`, as are ``rows``.
    :param diff_only: Show only the settings that differ.
    :param width: Truncate cells to this many characters; 0 never does.
    :param outlier_share: Add the statistics, with this share for outliers;
        ``None`` leaves them out.
    :param rules: Grouping rules, from :func:`load_rules` or :func:`find_rules`.
    :param catalog: The catalog the values were read with, for the heading;
        ``None`` when they were compared as written.
    :param phase: Which designs of each study were picked, for the heading.
    :param texts: Fields to show in full, one section each (see :func:`texts_markdown`).
    :return: The Markdown text.
    :rtype: str
    """
    if not designs:
        return "# Comparison of 0 designs\n\nNo designs found.\n"
    labels = [design.label for design in designs]
    runs = [design.run for design in designs]
    shown = [k for k in keys if not diff_only or rows[k].differs]
    reading = f"values as {catalog} reads them" if catalog else "values as written"
    heading = "1 design" if len(designs) == 1 else f"{len(designs)} designs"
    lines = [f"# Comparison of {heading}", "",
             f"Designs: {phase}; {reading}.", ""]
    lines += _questions_markdown(designs, width)
    lines += runs_markdown(labels, runs)
    if rules:
        lines += groups_markdown(rules, labels, runs,
                                 assign_groups(rules.groups, rows, len(designs)), width,
                                 other_questions(rules, designs))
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
        f"{len(designs)} designs, {len(keys)} settings, {differing} differ"
        f" ({MISSING} = not set in that design, or null).",
        "",
        "| column | file |",
        "|---|---|",
    ]
    lines += [f"| {design.label} | {design.path} |" for design in designs]
    matrix = distance_matrix(keys, rows, len(designs)) if outlier_share is not None or texts else []
    if outlier_share is not None:
        lines += [""] + statistics_markdown(labels, runs, keys, rows, diff_only, width,
                                            outlier_share)
        lines += medoid_markdown(labels, runs, keys, rows, width, raw=catalog is None,
                                 matrix=matrix)
    if texts:
        lines += [""] + texts_markdown(designs, texts, matrix)
    return "\n".join(lines).rstrip("\n") + "\n"


def write_csv(designs: Sequence[Design], keys: list[str], rows: dict[str, Row],
              directory: Path, rules: Rules | None = None,
              diff_only: bool = False) -> list[Path]:
    """Write the comparison in long format, untruncated.

    :param designs: From :func:`load`.
    :param keys: From :func:`build_matrix`, as are ``rows``.
    :param directory: Created if missing.
    :param rules: Grouping rules; their group and reasons go into ``designs.csv``.
    :param diff_only: Only the settings that differ.
    :return: The files written: ``designs.csv``, ``settings.csv``, ``statistics.csv``,
        ``distances.csv``.
    :rtype: list[Path]
    """
    directory.mkdir(parents=True, exist_ok=True)
    labels = [design.label for design in designs]
    assigned = (assign_groups(rules.groups, rows, len(designs)) if rules
                else [(None, [])] * len(designs))
    shown = [key for key in keys if not diff_only or rows[key].differs]
    # Distances over every setting: --diff-only only shortens the tables.
    matrix = distance_matrix(keys, rows, len(designs))
    design_rows = []
    for design, (group, reasons), distances in zip(designs, assigned, matrix):
        run = design.run
        design_rows.append([
            design.label, design.study.name if design.study else "", design.phase or "",
            str(design.path), run.model if run else "",
            run.turns if run and run.turns is not None else "",
            run.validations if run else "", run.refused if run else "",
            "; ".join(f"{k} ×{n}" for k, n in run.refusals.most_common()) if run else "",
            group.name if group else "", "; ".join(reasons), sum(distances),
            *[field_text(design.document, path) or "" for path in CSV_TEXTS]])
    statistics_rows = []
    for key in shown:
        dist = Distribution.of(rows[key])
        for value, count in dist.counts.most_common():
            indices = dist.designs[value]
            statistics_rows.append([
                key, value, count, round(count / len(designs), 4), dist.unset[value],
                "; ".join(dict.fromkeys(designs[i].run.model for i in indices
                                        if designs[i].run)),
                "; ".join(labels[i] for i in indices)])
    tables = {
        "designs.csv": (["label", "study", "phase", "file", "model", "turns", "validations",
                         "refused", "refused_by", "group", "because", "distance_sum",
                         *CSV_TEXTS],
                        design_rows),
        "settings.csv": (["setting", "differs", "note", *labels],
                         [[key, rows[key].differs, rows[key].note, *rows[key].written]
                          for key in shown]),
        "statistics.csv": (["setting", "value", "count", "share", "unset", "models",
                            "labels"], statistics_rows),
        "distances.csv": (["label", *labels],
                          [[label, *distances] for label, distances in zip(labels, matrix)]),
    }
    written = []
    for name, (header, table) in tables.items():
        path = directory / name
        with path.open("w", encoding="utf-8", newline="") as handle:
            writer = csv.writer(handle)
            writer.writerow(header)
            writer.writerows(table)
        written.append(path)
    return written
