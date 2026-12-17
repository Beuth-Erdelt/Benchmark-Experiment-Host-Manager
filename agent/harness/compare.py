"""Compare several interpretations of the same results, value by value and claim by claim.

Each study keeps its own copy of the summary of every experiment it
interpreted (``summaries/<code>.yml``). Several studies -- other models, other
prompts, replicas of one study -- may have interpreted the same result. Their
verdicts are compared directly; their observations line up on
``(source, row, metric)`` and their claims on ``(kind, factor, by, metrics)``,
the comparison keys of ``agent_summary_contract``. A summary written before
1.2.0 has neither and contributes its verdict only.

Only a study's own copy is read: the summary beside a result is whichever
interpretation wrote last, not necessarily this study's.

    python -m agent.harness.study compare ID [ID ...] [--experiment CODE] [--csv DIR]

Authors: Patrick K. Erdelt
Copyright (C) 2026 Patrick K. Erdelt
SPDX-License-Identifier: AGPL-3.0-or-later
See LICENSE for details.
"""
from __future__ import annotations

import csv
from collections.abc import Sequence
from pathlib import Path
from typing import Any

import yaml

__all__ = ["Interpretation", "claim_key", "load", "observation_key", "render", "write_csv"]

_SUMMARIES = "summaries"


class Interpretation:
    """One study's summary of one experiment."""

    def __init__(self, study: str, code: str, summary: dict[str, Any]) -> None:
        self.study = study
        self.code = code
        self.summary = summary

    @property
    def model(self) -> str:
        model = self.summary.get("model")
        return str(model.get("model")) if isinstance(model, dict) else ""

    @property
    def verdict(self) -> str:
        verdict = self.summary.get("verdict")
        return str(verdict.get("status")) if isinstance(verdict, dict) else ""

    @property
    def observations(self) -> list[dict[str, Any]]:
        return [entry for entry in self.summary.get("observations") or []
                if isinstance(entry, dict)]

    @property
    def claims(self) -> list[dict[str, Any]]:
        return [entry for entry in self.summary.get("claims") or [] if isinstance(entry, dict)]


def load(studies: Sequence[Path], experiment: str | None = None) -> list[Interpretation]:
    """Read every summary the given studies keep, in the order given.

    :param studies: Study directories.
    :param experiment: Only this experiment code, or every one when ``None``.
    :return: One interpretation per study and experiment it has a summary of.
    """
    found = []
    for directory in studies:
        folder = directory / _SUMMARIES
        if not folder.is_dir():
            continue
        for path in sorted(folder.glob("*.yml")):
            if experiment is not None and path.stem != experiment:
                continue
            try:
                summary = yaml.safe_load(path.read_text(encoding="utf-8"))
            except (OSError, yaml.YAMLError):
                continue
            if isinstance(summary, dict):
                found.append(Interpretation(directory.name, path.stem, summary))
    return found


def _text(value: Any) -> str:
    """Return a mapping as ``key=value; ...``, a list joined, anything else as text."""
    if isinstance(value, dict):
        return "; ".join(f"{key}={item}" for key, item in value.items())
    if isinstance(value, list):
        return ", ".join(str(item) for item in value)
    return "" if value is None else str(value)


def observation_key(observation: dict[str, Any]) -> tuple[str, str, str, str]:
    """Return ``(experiment, source, row, metric)``: where a cell is, however it was picked."""
    return (str(observation.get("experiment", "")), str(observation.get("source", "")),
            _text(observation.get("row")), str(observation.get("metric", "")))


def claim_key(claim: dict[str, Any]) -> tuple[str, str, str, str]:
    """Return ``(kind, factor, by, metrics)``: what a claim is about."""
    return (str(claim.get("kind", "")), str(claim.get("factor") or ""),
            str(claim.get("by") or ""), _text(claim.get("metrics") or []))


def finding(claim: dict[str, Any]) -> str:
    """Return what a claim found, beside its stance: ranking, shape or change."""
    if claim.get("ranking"):
        return " > ".join(str(level) for level in claim["ranking"])
    if claim.get("shape"):
        return str(claim["shape"])
    if claim.get("change"):
        measure = f" ({claim['measure']})" if claim.get("measure") else ""
        return f"{claim['change']}{measure}"
    return ""


def _cell(value: Any) -> str:
    return str(value).replace("|", "\\|").replace("\n", " ")


def _agreement(values: list[Any], present: int, total: int) -> str:
    """Say whether the interpretations that have an entry agree, and how many have one."""
    if present < 2:
        return f"only {present} of {total}"
    same = len({repr(value) for value in values}) == 1
    return ("same" if same else "differs") + ("" if present == total else f", {present} of {total}")


def render(interpretations: Sequence[Interpretation]) -> str:
    """Build the Markdown comparison, one section per experiment.

    :param interpretations: From :func:`load`.
    :return: The Markdown text.
    """
    lines = [f"# Comparison of {len({item.study for item in interpretations})} studies", ""]
    if not interpretations:
        return "\n".join(lines + ["No summaries found.", ""])
    lines += ["| study | model | experiment | verdict | observations | claims |",
              "|---|---|---|---|---|---|"]
    lines += [f"| {item.study} | {_cell(item.model)} | {item.code} | {item.verdict} | "
              f"{len(item.observations)} | {len(item.claims)} |" for item in interpretations]
    for code in sorted({item.code for item in interpretations}):
        members = [item for item in interpretations if item.code == code]
        studies = [item.study for item in members]
        header = " | ".join(studies)
        lines += ["", f"## Experiment {code}", "",
                  f"Verdicts: {_agreement([m.verdict for m in members], len(members), len(members))}"
                  f" ({', '.join(f'{m.study}: {m.verdict}' for m in members)})", ""]
        cells: dict[tuple[str, ...], dict[str, dict[str, Any]]] = {}
        for item in members:
            for observation in item.observations:
                cells.setdefault(observation_key(observation), {})[item.study] = observation
        lines += ["### Observations", ""]
        if cells:
            lines += [f"| source | row | metric | unit | {header} | agreement |",
                      "|---|---|---|---|" + "---|" * len(studies) + "---|"]
            for key in sorted(cells):
                by_study = cells[key]
                unit = next((entry.get("unit") for entry in by_study.values()
                             if entry.get("unit")), "")
                values = [by_study[study]["value"] for study in studies if study in by_study]
                lines.append("| " + " | ".join(_cell(part) for part in (
                    key[1], key[2], key[3], unit or "",
                    *(by_study[study]["value"] if study in by_study else "" for study in studies),
                    _agreement(values, len(values), len(studies)))) + " |")
        else:
            lines.append("None recorded.")
        claims: dict[tuple[str, ...], dict[str, list[dict[str, Any]]]] = {}
        for item in members:
            for claim in item.claims:
                claims.setdefault(claim_key(claim), {}).setdefault(item.study, []).append(claim)
        lines += ["", "### Claims", ""]
        if claims:
            lines += [f"| kind | factor | by | metrics | {header} | agreement |",
                      "|---|---|---|---|" + "---|" * len(studies) + "---|"]
            for key in sorted(claims):
                by_study = claims[key]
                summaries = {
                    study: sorted({(claim.get("stance"), finding(claim))
                                   for claim in by_study[study]})
                    for study in by_study
                }
                lines.append("| " + " | ".join(_cell(part) for part in (
                    *key,
                    *("<br>".join(f"{claim.get('id')} {claim.get('stance')}"
                                  + (f": {finding(claim)}" if finding(claim) else "")
                                  for claim in by_study[study]) if study in by_study else ""
                      for study in studies),
                    _agreement([summaries[study] for study in studies if study in summaries],
                               len(summaries), len(studies)))) + " |")
        else:
            lines.append("None recorded.")
    return "\n".join(lines) + "\n"


def write_csv(interpretations: Sequence[Interpretation], directory: Path) -> list[Path]:
    """Write the comparison in long format, one row per verdict, observation and claim.

    :param interpretations: From :func:`load`.
    :param directory: Created if missing.
    :return: The files written: ``verdicts.csv``, ``observations.csv``, ``claims.csv``.
    """
    directory.mkdir(parents=True, exist_ok=True)
    factors = sorted({factor for item in interpretations for observation in item.observations
                      for factor in (observation.get("setup") or {})})
    tables = {
        "verdicts.csv": (
            ["study", "model", "experiment", "verdict", "conclusion", "observations", "claims"],
            [[item.study, item.model, item.code, item.verdict,
              (item.summary.get("verdict") or {}).get("conclusion", ""),
              len(item.observations), len(item.claims)] for item in interpretations]),
        "observations.csv": (
            ["study", "model", "experiment", "id", "source", "row", "metric", "value", "unit",
             "condition", *(f"setup_{factor}" for factor in factors)],
            [[item.study, item.model, *observation_key(observation)[:1], observation.get("id"),
              *observation_key(observation)[1:], observation.get("value"),
              observation.get("unit") or "", _text(observation.get("condition")),
              *((observation.get("setup") or {}).get(factor, "") for factor in factors)]
             for item in interpretations for observation in item.observations]),
        "claims.csv": (
            ["study", "model", "experiment", "id", "kind", "factor", "by", "metrics", "stance",
             "finding", "question", "statement", "derived_from", "assessor"],
            [[item.study, item.model, item.code, claim.get("id"), *claim_key(claim),
              claim.get("stance"), finding(claim), claim.get("question", ""),
              claim.get("statement", ""), _text(claim.get("derived_from") or []),
              "; ".join(f"{link.get('factor')}/{_text(link.get('context'))}/{link.get('metric')}"
                        for link in claim.get("assessor") or [])]
             for item in interpretations for claim in item.claims]),
    }
    written = []
    for name, (header, rows) in tables.items():
        path = directory / name
        with path.open("w", encoding="utf-8", newline="") as handle:
            writer = csv.writer(handle)
            writer.writerow(header)
            writer.writerows(rows)
        written.append(path)
    return written
