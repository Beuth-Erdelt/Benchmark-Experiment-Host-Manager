#!/usr/bin/env python3
"""
Compare validated experiment specifications side by side.

Builds a matrix with one row per setting (flattened YAML key path) and one
column per validated experiment file, e.g. the designs of the replicas of
``bexhoma agent lifecycle --replicas N --dry-run``.

Each PATH may be

- an experiment YAML file,
- a cohort folder (``<trajectories>/cohorts/<id>``): its ``replica-*.log``
  files name the investigations of that cohort,
- any other folder: searched recursively for ``validated-experiment.yml``
  (an investigation folder, or the whole trajectories folder).

Run from the repo root, e.g.:
    python scripts/compare-validated-experiments.py D:/data/benchmarks/agent/cohorts/20261215T232446457541
    python scripts/compare-validated-experiments.py D:/data/benchmarks/agent/2026121* --diff-only
    python scripts/compare-validated-experiments.py inbox/a.yml inbox/b.yml --csv designs.csv
"""

from __future__ import annotations

import argparse
import csv
import glob
import re
import sys
from pathlib import Path
from typing import Any

import yaml

VALIDATED_NAME = "validated-experiment.yml"
MISSING = "–"
_RE_INVESTIGATION = re.compile(r"^investigation:\s*(.+?)\s*$", re.MULTILINE)


# ── Finding the files ─────────────────────────────────────────────────────────

def _cohort_investigations(folder: Path) -> list[Path]:
    """Return the investigation folders named in a cohort's replica logs."""
    found: list[Path] = []
    for log in sorted(folder.glob("replica-*.log")):
        text = log.read_text(encoding="utf-8", errors="replace")
        for match in _RE_INVESTIGATION.finditer(text):
            path = Path(match.group(1))
            if path not in found:
                found.append(path)
    return found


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
    by their ``name`` when every item has one (``systems[PgDuckDB].profile``),
    by position otherwise.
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
        else:
            named = all(isinstance(item, dict) and "name" in item for item in node)
            for index, item in enumerate(node):
                key = item["name"] if named else index
                flat.update(flatten(item, f"{prefix}[{key}]"))
    else:
        flat[prefix] = _scalar(node)
    return flat


# ── Matrix ────────────────────────────────────────────────────────────────────

def build_matrix(files: list[Path]) -> tuple[list[str], dict[str, list[str]]]:
    """Return the row keys in order of first appearance and their values per file."""
    flats = []
    for path in files:
        try:
            flats.append(flatten(yaml.safe_load(path.read_text(encoding="utf-8")) or {}))
        except yaml.YAMLError as error:
            print(f"warning: {path} is not valid YAML: {error}", file=sys.stderr)
            flats.append({})
    keys: list[str] = []
    for flat in flats:
        keys.extend(k for k in flat if k not in keys)
    return keys, {k: [flat.get(k, MISSING) for flat in flats] for k in keys}


def _differs(values: list[str]) -> bool:
    return len(set(values)) > 1


def _cell(value: str, width: int) -> str:
    if width and len(value) > width:
        value = value[: width - 1] + "…"
    return value.replace("|", "\\|")


def to_markdown(files: list[Path], keys: list[str], rows: dict[str, list[str]],
                diff_only: bool, width: int) -> str:
    labels = [column_label(f) for f in files]
    shown = [k for k in keys if not diff_only or _differs(rows[k])]
    lines = [
        "| ≠ | setting | " + " | ".join(labels) + " |",
        "|---|---|" + "---|" * len(labels),
    ]
    for key in shown:
        mark = "≠" if _differs(rows[key]) else ""
        lines.append(f"| {mark} | {key} | "
                     + " | ".join(_cell(v, width) for v in rows[key]) + " |")
    differing = sum(_differs(rows[k]) for k in keys)
    lines += [
        "",
        f"{len(files)} files, {len(keys)} settings, {differing} differ"
        f" ({MISSING} = not set in that file).",
        "",
        "| column | file |",
        "|---|---|",
    ]
    lines += [f"| {label} | {path} |" for label, path in zip(labels, files)]
    return "\n".join(lines)


def write_csv(target: str, files: list[Path], keys: list[str],
              rows: dict[str, list[str]], diff_only: bool) -> None:
    with open(target, "w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle)
        writer.writerow(["differs", "setting"] + [str(f) for f in files])
        for key in keys:
            if diff_only and not _differs(rows[key]):
                continue
            writer.writerow([_differs(rows[key]), key] + rows[key])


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
    args = parser.parse_args(argv)

    files = find_specifications(args.paths)
    if not files:
        print("no experiment specifications found", file=sys.stderr)
        return 1
    keys, rows = build_matrix(files)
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
