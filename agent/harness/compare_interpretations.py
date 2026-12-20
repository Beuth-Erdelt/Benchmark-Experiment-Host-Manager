"""Compare several interpretations of the same results, value by value and claim by claim.

Each study keeps its own copy of the summary of every experiment it
interpreted (``summaries/<code>.yml``). Several studies -- other models, other
prompts, replicas of one study -- may have interpreted the same result. Their
verdicts are compared directly; their observations line up on
``(source, row, metric)`` and their claims on ``(kind, factor, by, metrics)``,
the comparison keys of ``agent_summary_contract``. A summary written before
1.2.0 has neither and contributes its verdict only.

A summary the harness accepted after failed repair rounds (``incomplete_record``)
is marked as such: the sections it left out are absent because they were
refused, not because the model had nothing to say, and a verdict without claims
was never checked against the assessor. Numbers agree by amount, so ``6750``
and ``6750.0`` are the same value. With more than one model, a table per model
says what each did: its verdicts, how they stand against their claims, how many
records were checked or accepted after failed repairs, and how many
observations and claims it typically filed.

Each verdict is also checked against its own claims (:func:`consistency`).
The claims are grouped by the question they answer, and each question takes
one stance from them: ``supports``, ``refutes``, ``mixed`` or ``open``. Taking
the hypothesis as the conjunction of the questions, a question that refutes
implies ``refuted``, all questions supporting imply ``supported``, anything
else ``inconclusive``. A verdict that differs from that is marked: stronger than
its claims, weaker than its claims, or contradicting them. ``check`` claims
speak to validity, not to the result, and take no part. The questions come from
the request, not the hypothesis, so a mismatch is a reason to read the record,
not proof of a wrong verdict.

Only a study's own copy is read: the summary beside a result is whichever
interpretation wrote last, not necessarily this study's.

    bexhoma agent compare interpretation ID|PATH [...] [--experiment CODE] [--csv DIR]

Authors: Patrick K. Erdelt
Copyright (C) 2026 Patrick K. Erdelt
SPDX-License-Identifier: AGPL-3.0-or-later
See LICENSE for details.
"""
from __future__ import annotations

import csv
import statistics
from collections.abc import Sequence
from pathlib import Path
from typing import Any

import yaml

__all__ = ["Consistency", "Interpretation", "claim_key", "consistency", "load",
           "observation_key", "render", "write_csv"]

_SUMMARIES = "summaries"
#: Claim kinds that speak to validity rather than to the result; no stance of theirs counts.
_VALIDITY_KINDS = frozenset({"check"})
#: Labels of :func:`consistency`, in the order the per-model table counts them.
FOLLOWS = "follows"
STRONGER = "stronger than claims"
WEAKER = "weaker than claims"
CONTRADICTS = "contradicts"
NO_CLAIMS = "no claims"
NOT_APPLICABLE = "not applicable"
_LABELS = (FOLLOWS, STRONGER, WEAKER, CONTRADICTS, NO_CLAIMS, NOT_APPLICABLE)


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

    @property
    def incomplete(self) -> dict[str, Any] | None:
        """Return ``incomplete_record`` (rounds, omitted sections) or ``None`` if fully checked."""
        record = self.summary.get("incomplete_record")
        return record if isinstance(record, dict) else None

    @property
    def omitted(self) -> list[str]:
        """Return the sections the harness left out after failed repairs."""
        omitted = (self.incomplete or {}).get("omitted")
        return list(omitted) if isinstance(omitted, dict) else []

    @property
    def dropped(self) -> dict[str, int]:
        """Return how many single entries of each section were left out, the rest kept."""
        dropped = (self.incomplete or {}).get("dropped")
        return ({str(field): len(reasons) for field, reasons in dropped.items()
                 if isinstance(reasons, list)} if isinstance(dropped, dict) else {})

    @property
    def recorded(self) -> str:
        """Say how the harness accepted the record: ``checked`` or after how many rounds."""
        if self.incomplete is None:
            return "checked"
        rounds = self.incomplete.get("rounds")
        text = f"after {rounds} failed rounds" if rounds else "after failed rounds"
        text += f", omitted {', '.join(self.omitted)}" if self.omitted else ""
        return text + "".join(f", dropped {count} of {field}"
                              for field, count in self.dropped.items())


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


class Consistency:
    """A verdict against its claims: what the claims imply and how the verdict relates.

    :ivar label: One of ``follows``, ``stronger than claims``, ``weaker than
        claims``, ``contradicts``, ``no claims`` or ``not applicable``.
    :ivar implied: The verdict the claims imply, empty when there are none to go by.
    :ivar questions: ``(question, stance, claim ids)`` per question, in claim order.
    """

    def __init__(self, label: str, implied: str,
                 questions: list[tuple[str, str, list[str]]]) -> None:
        self.label = label
        self.implied = implied
        self.questions = questions

    @property
    def reason(self) -> str:
        """Say per question which stance its claims take, and which claims those are."""
        return "; ".join(f"{question or '(no question)'}: {stance} ({', '.join(ids)})"
                         for question, stance, ids in self.questions)


def _question_stance(stances: Sequence[str]) -> str:
    """Return the one stance of a question: ``supports``, ``refutes``, ``mixed`` or ``open``."""
    supports, refutes = "supports" in stances, "refutes" in stances
    if supports and refutes:
        return "mixed"
    if supports:
        return "supports"
    return "refutes" if refutes else "open"


def consistency(interpretation: Interpretation) -> Consistency:
    """Check a verdict against the claims the same record carries.

    The claims are grouped by question; a question with only ``check`` claims
    is left out. The hypothesis is taken as the conjunction of the questions:
    one refuting question implies ``refuted``, every question supporting
    implies ``supported``, and mixed or open questions otherwise leave it
    ``inconclusive``.

    :param interpretation: One study's summary of one experiment.
    :return: The implied verdict and how the recorded one relates to it.
    """
    verdict = interpretation.verdict
    grouped: dict[str, list[dict[str, Any]]] = {}
    for claim in interpretation.claims:
        if claim.get("kind") in _VALIDITY_KINDS:
            continue
        grouped.setdefault(str(claim.get("question") or ""), []).append(claim)
    questions = [(question, _question_stance([str(claim.get("stance")) for claim in claims]),
                  [str(claim.get("id")) for claim in claims])
                 for question, claims in grouped.items()]
    if verdict not in ("supported", "refuted", "inconclusive"):
        # An invalid verdict rests on validity, not on claims; none is expected.
        return Consistency(NOT_APPLICABLE, "", questions)
    if not questions:
        return Consistency(NO_CLAIMS, "", questions)
    stances = {stance for _, stance, _ in questions}
    if "refutes" in stances:
        implied = "refuted"
    elif stances == {"supports"}:
        implied = "supported"
    else:
        implied = "inconclusive"
    if verdict == implied:
        label = FOLLOWS
    elif verdict == "inconclusive":
        label = WEAKER
    elif implied == "inconclusive":
        label = STRONGER
    else:
        label = CONTRADICTS
    return Consistency(label, implied, questions)


def _cell(value: Any) -> str:
    return str(value).replace("|", "\\|").replace("\n", " ")


def _comparable(value: Any) -> str:
    """Return a key under which equal values meet: numbers by amount, containers item by item."""
    if isinstance(value, bool):
        return repr(value)
    if isinstance(value, (int, float)):
        return repr(float(value))
    if isinstance(value, (list, tuple)):
        return "[" + ", ".join(_comparable(item) for item in value) + "]"
    if isinstance(value, dict):
        items = sorted(value.items(), key=lambda pair: str(pair[0]))
        return "{" + ", ".join(f"{key!r}: {_comparable(item)}" for key, item in items) + "}"
    return repr(value)


def _agreement(values: list[Any], present: int, total: int) -> str:
    """Say whether the interpretations that have an entry agree, and how many have one."""
    if present < 2:
        return f"only {present} of {total}"
    same = len({_comparable(value) for value in values}) == 1
    return ("same" if same else "differs") + ("" if present == total else f", {present} of {total}")


def _count_verdicts(members: Sequence[Interpretation]) -> dict[str, list[str]]:
    """Group the studies by verdict, the most common verdict first."""
    counts: dict[str, list[str]] = {}
    for item in members:
        counts.setdefault(item.verdict, []).append(item.study)
    return dict(sorted(counts.items(), key=lambda pair: -len(pair[1])))


def _per_model(interpretations: Sequence[Interpretation]) -> list[str]:
    """Build the table of what each model did, one row per model in order of appearance.

    :return: The table lines, or none when only one model interpreted.
    """
    models: dict[str, list[Interpretation]] = {}
    for item in interpretations:
        models.setdefault(item.model or "(unknown)", []).append(item)
    if len(models) < 2:
        return []
    lines = ["", "## Per model", "",
             "| model | interpretations | verdicts | against claims | checked | "
             "after failed repairs | omitted observations | omitted claims | "
             "observations (median) | claims (median) |",
             "|---|---|---|---|---|---|---|---|---|---|"]
    for model, items in models.items():
        verdicts = ", ".join(f"{len(studies)} {verdict or '(no verdict)'}"
                             for verdict, studies in _count_verdicts(items).items())
        labels = [consistency(item).label for item in items]
        against = ", ".join(f"{labels.count(label)} {label}"
                            for label in _LABELS if label in labels)
        incomplete = [item for item in items if item.incomplete is not None]
        lines.append("| " + " | ".join(_cell(part) for part in (
            model, len(items), verdicts, against, len(items) - len(incomplete), len(incomplete),
            sum("observations" in item.omitted for item in incomplete),
            sum("claims" in item.omitted for item in incomplete),
            f"{statistics.median(len(item.observations) for item in items):g}",
            f"{statistics.median(len(item.claims) for item in items):g}")) + " |")
    return lines


def _verdicts(members: Sequence[Interpretation]) -> list[str]:
    """Count the verdicts, naming the studies of every one but the most common.

    :return: The verdict line and, if any study was recorded after failed
        repairs, a line naming those studies and what they left out.
    """
    counts = _count_verdicts(members)
    parts = [f"{len(studies)} {verdict or '(no verdict)'}"
             + ("" if index == 0 else f" ({', '.join(studies)})")
             for index, (verdict, studies) in enumerate(counts.items())]
    lines = [f"Verdicts: {'same' if len(counts) == 1 else 'differs'}: {', '.join(parts)}"]
    incomplete = [item for item in members if item.incomplete is not None]
    if incomplete:
        sections = sorted({section for item in incomplete for section in item.omitted})
        left_out = "; ".join(
            f"{section} omitted in {sum(section in item.omitted for item in incomplete)}"
            for section in sections)
        lines += ["", f"Recorded after failed repairs: {len(incomplete)} of {len(members)}"
                  + (f" ({left_out})" if left_out else "") + ": "
                  + ", ".join(f"{item.study} ({item.verdict})" for item in incomplete)]
    return lines


def _against_claims(members: Sequence[Interpretation]) -> list[str]:
    """List the verdicts that do not follow from their own claims, with the reason.

    :return: The section lines; a single line when every verdict follows.
    """
    checked = [(item, consistency(item)) for item in members]
    labels = [result.label for _, result in checked]
    lines = ["### Verdict against claims", "",
             ", ".join(f"{labels.count(label)} {label}" for label in _LABELS if label in labels)
             + "."]
    differing = [(item, result) for item, result in checked
                 if result.label in (STRONGER, WEAKER, CONTRADICTS)]
    if differing:
        lines += ["", "| study | verdict | claims imply | against claims | questions |",
                  "|---|---|---|---|---|"]
        lines += ["| " + " | ".join(_cell(part) for part in (
            item.study, item.verdict, result.implied, result.label, result.reason)) + " |"
            for item, result in differing]
    return lines


def render(interpretations: Sequence[Interpretation]) -> str:
    """Build the Markdown comparison, one section per experiment.

    :param interpretations: From :func:`load`.
    :return: The Markdown text.
    """
    lines = [f"# Comparison of {len({item.study for item in interpretations})} studies", ""]
    if not interpretations:
        return "\n".join(lines + ["No summaries found.", ""])
    lines += ["| study | model | experiment | verdict | against claims | observations | "
              "claims | recorded |",
              "|---|---|---|---|---|---|---|---|"]
    lines += [f"| {item.study} | {_cell(item.model)} | {item.code} | {item.verdict} | "
              f"{consistency(item).label} | "
              f"{len(item.observations)} | {len(item.claims)} | {_cell(item.recorded)} |"
              for item in interpretations]
    lines += _per_model(interpretations)
    for code in sorted({item.code for item in interpretations}):
        members = [item for item in interpretations if item.code == code]
        studies = [item.study for item in members]
        header = " | ".join(studies)
        lines += ["", f"## Experiment {code}", "", *_verdicts(members), "",
                  *_against_claims(members), ""]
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
            ["study", "model", "experiment", "verdict", "implied_verdict", "against_claims",
             "question_stances", "conclusion", "observations", "claims", "failed_rounds",
             "omitted"],
            [[item.study, item.model, item.code, item.verdict, result.implied, result.label,
              result.reason, (item.summary.get("verdict") or {}).get("conclusion", ""),
              len(item.observations), len(item.claims),
              (item.incomplete or {}).get("rounds", ""), ", ".join(item.omitted)]
             for item, result in ((item, consistency(item)) for item in interpretations)]),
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
