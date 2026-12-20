"""The study record: one question, the experiments that answered it, and the answer.

An investigation directory is a study. Its name, the timestamp it was created
at, is the study ID and never changes. ``study.yml`` beside the trajectory says
which experiments the study ran, in which role, and how it ended; only the
harness writes it, never the model. The final ``answer.md`` opens with a list of
those experiments, built from each one's ``agent_summary.yml``, followed by the
model's answer unchanged. The study keeps its own copy of each summary under
``summaries/<code>.yml`` and reads that one first: several copies of a study
may interpret one result folder, and the one ``agent_summary.yml`` beside it
can hold only one of their verdicts.

Nothing here reaches the model.

    python -m agent.harness.study list [--model TEXT] [--status STATUS]
    python -m agent.harness.study compare ID [ID ...] [--experiment CODE] [--csv DIR]

Authors: Leonhard Liu
Copyright (C) 2026 Patrick K. Erdelt
SPDX-License-Identifier: AGPL-3.0-or-later
See LICENSE for details.
"""
from __future__ import annotations

import argparse
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import yaml

from agent.harness import validation

__all__ = [
    "STANDINGS", "STUDY_FILE", "STUDY_VERSION", "SUMMARIES_DIRECTORY", "add_experiment",
    "create", "derive_standing", "finish", "load", "render_answer", "reopen", "save",
    "set_interpreted_by", "set_standing", "study_id", "summary_file", "supersede", "unreported_standing",
]

STUDY_FILE = "study.yml"
STUDY_VERSION = 1

#: How an experiment came into the study.
ROLES = ("initial", "follow_up", "repeat")
#: How a study stands: still running, answered, answered on an incomplete record,
#: ended before any experiment ran, failed when an interpretation ended without
#: any record, so the study can neither answer nor follow up, followup_failed
#: when an interpretation recorded its verdict and chose a follow-up but never
#: validated one, no_closing_answer when an interpretation recorded its verdict
#: but the model wrote no closing answer, or designed when a dry run validated a
#: design and submitted nothing. Executing a design, or rerunning an
#: interpretation, reopens it.
STATUSES = ("running", "answered", "incomplete", "no_experiment", "failed",
            "followup_failed", "no_closing_answer", "designed")
#: Why a study ended without an experiment.
NO_EXPERIMENT_REASONS = ("refused", "design_failed", "budget_exhausted")
#: How an experiment of the study stands: ``sound``, ``qualified`` and
#: ``failed`` as :func:`derive_standing` derives them; ``stopped`` when its
#: benchmark started but its process ended without a report.
STANDINGS = ("sound", "qualified", "failed", "stopped")

#: Written by the agent harness beside a result's report after interpreting it.
_AGENT_SUMMARY_NAME = "agent_summary.yml"
#: The study's own copies of its summaries, one ``<code>.yml`` per experiment.
SUMMARIES_DIRECTORY = "summaries"


def summary_file(directory: Path | None, results_root: Path | None, code: str) -> Path | None:
    """Return the summary of one experiment as this study sees it.

    The study's own copy wins; the summary beside the result is the fallback,
    for studies interpreted before they kept copies.

    :param directory: The study directory, or ``None`` outside a study.
    :param results_root: Bexhoma's result folder, or ``None`` when unknown.
    :param code: The experiment code.
    :return: The file to read, or ``None`` when there is neither.
    :rtype: Path | None
    """
    if directory is not None:
        own = directory / SUMMARIES_DIRECTORY / f"{code}.yml"
        if own.is_file():
            return own
    if results_root is None:
        return None
    return results_root / str(code) / _AGENT_SUMMARY_NAME


def _now() -> str:
    """Return the current UTC time in ISO 8601 form."""
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def study_id(directory: Path) -> str:
    """Return the study ID of an investigation directory.

    Directories once carried ``-sf<scale>-<model>`` after the timestamp; the
    ID of such a directory is the timestamp part.

    :param directory: The investigation directory.
    :return: Its timestamp name.
    :rtype: str
    """
    return directory.name.split("-sf", 1)[0]


def create(directory: Path, model: str) -> dict[str, Any]:
    """Start the record of a new study and write it.

    :param directory: The new investigation directory.
    :param model: The served model id of the design phase.
    :return: The record.
    :rtype: dict[str, Any]
    """
    record = {
        "study_version": STUDY_VERSION,
        "study_id": study_id(directory),
        "question_ref": "task.txt",
        "created": _now(),
        "model": model,
        "status": "running",
        "experiments": [],
    }
    save(directory, record)
    return record


def load(directory: Path) -> dict[str, Any] | None:
    """Read a study record.

    :param directory: The investigation directory.
    :return: The record, or ``None`` for an investigation that has none (one
        made before study records existed, or a bare-model baseline).
    :rtype: dict[str, Any] | None
    """
    try:
        record = yaml.safe_load((directory / STUDY_FILE).read_text(encoding="utf-8"))
    except (OSError, yaml.YAMLError):
        return None
    return record if isinstance(record, dict) else None


def save(directory: Path, record: dict[str, Any]) -> None:
    """Write a study record atomically.

    :param directory: The investigation directory.
    :param record: The record to write.
    """
    target = directory / STUDY_FILE
    temporary = directory / f".{STUDY_FILE}.tmp"
    temporary.write_text(yaml.safe_dump(record, sort_keys=False, allow_unicode=True),
                         encoding="utf-8")
    temporary.replace(target)


def _experiment(record: dict[str, Any], code: str) -> dict[str, Any] | None:
    return next((entry for entry in record.get("experiments", [])
                 if entry.get("code") == code), None)


def add_experiment(
    record: dict[str, Any], code: str, role: str, follow_up_of: str | None,
    scaling_factor: Any,
) -> None:
    """Append an experiment the study ran; a code already listed is left alone.

    :param record: The study record.
    :param code: The experiment code.
    :param role: One of :data:`ROLES`.
    :param follow_up_of: The parent's code, ``None`` for the initial experiment.
    :param scaling_factor: The experiment's scale factor, when it has one.
    :raises ValueError: For an unknown role.
    """
    if role not in ROLES:
        raise ValueError(f"unknown experiment role {role!r}")
    if _experiment(record, code) is not None:
        return
    record.setdefault("experiments", []).append({
        "code": code, "role": role, "follow_up_of": follow_up_of,
        "scaling_factor": scaling_factor,
    })


def set_standing(
    record: dict[str, Any], code: str, standing: str, failure: str | None = None,
) -> None:
    """Record how an experiment of the study stands, as derived just now.

    :param record: The study record.
    :param code: A code listed in the record.
    :param standing: One of :data:`STANDINGS`.
    :param failure: Why it failed or stopped.
    :raises ValueError: For an unknown standing.
    """
    if standing not in STANDINGS:
        raise ValueError(f"unknown standing {standing!r}")
    entry = _experiment(record, code)
    if entry is None:
        return
    entry["standing"] = standing
    if failure:
        entry["failure"] = failure
    else:
        entry.pop("failure", None)


def set_interpreted_by(record: dict[str, Any], code: str, model: str) -> None:
    """Record which served model interpreted an experiment of the study.

    The study's ``model`` is the design phase's; an interpretation may run on
    another, e.g. in a copy made by ``--interpret ID --replicas N``.

    :param record: The study record.
    :param code: A code listed in the record.
    :param model: The served model id of the interpretation.
    """
    entry = _experiment(record, code)
    if entry is not None:
        entry["interpreted_by"] = model


def _models(record: dict[str, Any]) -> list[str]:
    """Return every model of a study: the design phase's, then each interpretation's."""
    return [str(record.get("model")), *(str(entry["interpreted_by"])
                                        for entry in record.get("experiments") or []
                                        if entry.get("interpreted_by"))]


def unreported_standing(state: str | None) -> tuple[str, str]:
    """Return the standing of an experiment whose benchmark ended without a report.

    :param state: Its status-file state: ``stopped`` when its process ended
        after it had created its result folder, ``failed`` when before.
    :return: The standing and why.
    :rtype: tuple[str, str]
    """
    if state == "stopped":
        return "stopped", ("no report: its bexhoma process ended before the "
                           "benchmark finished")
    return "failed", "no report: bexhoma ended before it created the result folder"


def supersede(record: dict[str, Any], earlier: str, later: str) -> None:
    """Record that a phase was executed again: ``later`` replaces ``earlier``.

    Both stay in the study; the earlier one keeps its own standing.

    :param record: The study record.
    :param earlier: The code of the earlier submission of the phase.
    :param later: The code of the submission that replaces it.
    """
    old, new = _experiment(record, earlier), _experiment(record, later)
    if old is None or new is None or earlier == later:
        return
    old["superseded_by"] = later
    new["supersedes"] = earlier


def finish(
    record: dict[str, Any], status: str, no_experiment_reason: str | None = None,
    answer: str | None = None, failure: str | None = None,
) -> None:
    """Close a study.

    A study closed as ``failed`` may be closed again by a rerun of the phase
    that failed; the earlier failure is then dropped.

    :param record: The study record.
    :param status: One of :data:`STATUSES` other than ``running``.
    :param no_experiment_reason: One of :data:`NO_EXPERIMENT_REASONS`; only
        with ``no_experiment``.
    :param answer: The answer file, relative to the study directory.
    :param failure: What failed; only with ``failed``.
    :raises ValueError: For an unknown status or reason, or a reason or
        failure given with another status.
    """
    if status not in STATUSES or status == "running":
        raise ValueError(f"a study cannot finish as {status!r}")
    if (status == "no_experiment") != (no_experiment_reason is not None):
        raise ValueError("a no-experiment reason goes with, and only with, no_experiment")
    if (status == "failed") != (failure is not None):
        raise ValueError("a failure goes with, and only with, failed")
    if no_experiment_reason is not None and no_experiment_reason not in NO_EXPERIMENT_REASONS:
        raise ValueError(f"unknown no-experiment reason {no_experiment_reason!r}")
    record["status"] = status
    record.pop("failure", None)
    if failure:
        record["failure"] = failure
    if no_experiment_reason:
        record["no_experiment_reason"] = no_experiment_reason
    if answer:
        record["answer"] = answer
    record["finished"] = _now()


def reopen(record: dict[str, Any]) -> None:
    """Mark a closed study as running again, because another experiment of it starts.

    A dry run closes its study with the validated design or follow-up as the
    answer; executing that design later continues the same study.

    :param record: The study record.
    """
    record["status"] = "running"
    for key in ("failure", "finished", "answer", "no_experiment_reason"):
        record.pop(key, None)


def _summary(path: Path | None) -> dict[str, Any] | None:
    """Read an agent summary file, or ``None`` when there is no usable one."""
    if path is None:
        return None
    try:
        summary = yaml.safe_load(path.read_text(encoding="utf-8"))
    except (OSError, yaml.YAMLError):
        return None
    if not isinstance(summary, dict) or not isinstance(summary.get("verdict"), dict):
        return None
    return summary


def derive_standing(
    result_directory: Path, summary_path: Path | None = None,
) -> tuple[str, str | None]:
    """Derive an experiment's standing from its result folder and its summary.

    ``sound``: a report and a complete summary, no failed checks, no
    restriction. ``qualified``: a report, but failed checks, an incomplete
    record or a measurement restriction. ``failed``: no report, or no
    successful interpretation. Operator decisions (withdrawn, superseded) are
    not part of this.

    :param result_directory: The experiment's result folder.
    :param summary_path: The summary to judge, from :func:`summary_file`;
        ``None`` reads the one beside the result.
    :return: The standing and, for ``failed``, why.
    :rtype: tuple[str, str | None]
    """
    if not (result_directory / "report" / "index.md").is_file():
        return "failed", "no report"
    summary = _summary(summary_path or result_directory / _AGENT_SUMMARY_NAME)
    if summary is None:
        return "failed", "not interpreted"
    validity = summary.get("technical_validity")
    failed_checks = validity.get("failed_checks") if isinstance(validity, dict) else None
    if (
        failed_checks != 0 or summary.get("incomplete_record")
        or summary.get("measurement_restriction")
    ):
        return "qualified", None
    return "sound", None


def _bullet(label: str, value: Any) -> str:
    return f"- {label}: {value}"


def _cell(value: Any) -> str:
    """Return a value as one Markdown table cell."""
    return str(value).replace("|", "\\|").replace("\n", " ")


def _rests_on(claim: dict[str, Any], observations: dict[str, dict[str, Any]]) -> str:
    """Name what a claim rests on: each observation with its value and row."""
    parts = []
    for identifier in claim.get("derived_from") or []:
        observation = observations.get(identifier)
        if observation is None:
            parts.append(identifier)
            continue
        unit = f" {observation['unit']}" if observation.get("unit") else ""
        row = ", ".join(str(value) for value in (observation.get("row") or {}).values())
        if observation.get("aggregate"):
            row += f", {observation['aggregate']} of {observation.get('repetitions')} repetitions"
        parts.append(f"{identifier}: {observation.get('metric')} = "
                     f"{observation.get('value')}{unit}" + (f" ({row})" if row else ""))
    for link in claim.get("assessor") or []:
        finding = link.get("shape") or " > ".join(str(level) for level in link.get("ranking") or [])
        parts.append(f"assessor: {link.get('factor')}, {link.get('metric')}: {finding}")
    return "; ".join(parts)


def _claims_table(summary: dict[str, Any]) -> list[str]:
    """Render a summary's claims, each with the checked values it rests on.

    :param summary: An ``agent_summary.yml``; one before version 1.2.0 has no
        claims and renders nothing.
    :return: Markdown lines, empty when there are no claims.
    """
    claims = summary.get("claims") or []
    if not claims:
        return []
    observations = {entry.get("id"): entry for entry in summary.get("observations") or []}
    lines = ["", "Claims (each value checked against the report by the harness):", "",
             "| claim | kind | stance | statement | rests on |", "|---|---|---|---|---|"]
    for claim in claims:
        lines.append("| " + " | ".join(_cell(value) for value in (
            claim.get("id"), claim.get("kind"), claim.get("stance"),
            claim.get("statement"), _rests_on(claim, observations))) + " |")
    return lines


def _experiment_section(
    index: int, entry: dict[str, Any], results_root: Path | None,
    directory: Path | None = None,
) -> list[str]:
    """Render one experiment of the study from its summary, never from the trajectory."""
    code = entry.get("code")
    lines = [f"### {index}. Experiment {code} ({entry.get('role')})", ""]
    if entry.get("follow_up_of"):
        lines.append(_bullet("Follow-up of", entry["follow_up_of"]))
    standing = entry.get("standing", "not derived")
    if entry.get("failure"):
        standing += f" ({entry['failure']})"
    lines.append(_bullet("Standing", standing))
    if entry.get("interpreted_by"):
        lines.append(_bullet("Interpreted by", entry["interpreted_by"]))
    if entry.get("supersedes"):
        lines.append(_bullet("Supersedes", f"{entry['supersedes']}, an earlier "
                             "submission of the same phase"))
    if entry.get("superseded_by"):
        lines.append(_bullet("Superseded by", f"{entry['superseded_by']}, which "
                             "executed the same phase again"))
    result_directory = results_root / str(code) if results_root else None
    summary = _summary(summary_file(directory, results_root, str(code)))
    if summary is None and entry.get("standing") == "stopped":
        lines.append("- Stopped before it finished: there is no report, so it "
                     "was not interpreted.")
    elif summary is None:
        lines.append("- No `agent_summary.yml`: this experiment was not interpreted.")
    else:
        verdict = summary["verdict"]
        lines.append(_bullet("Hypothesis", summary.get("hypothesis") or "none recorded"))
        lines.append(_bullet("Verdict", f"{verdict.get('status')}. {verdict.get('conclusion')}"))
        validity = summary.get("technical_validity") or {}
        checks = f"{validity.get('failed_checks')} failed"
        if validity.get("scope"):
            checks += f"; {validity['scope']}"
        lines.append(_bullet("Validity checks", checks))
        design = summary.get("design")
        if isinstance(design, dict) and design.get("levels"):
            levels = "; ".join(
                f"{factor} {values}" if values is not None else f"{factor} unknown"
                for factor, values in design["levels"].items())
            lines.append(_bullet("Levels", levels))
        if summary.get("incomplete_record"):
            incomplete = summary["incomplete_record"]
            parts = list(incomplete.get("omitted") or {})
            parts += [f"{len(reasons)} dropped from {field}"
                      for field, reasons in (incomplete.get("dropped") or {}).items()]
            lines.append(_bullet("Incomplete record", ", ".join(parts)))
        if summary.get("measurement_restriction"):
            lines.append(_bullet("Measurement restriction", summary["measurement_restriction"]))
        lines += _claims_table(summary)
    if result_directory is not None:
        report = result_directory / "report" / "index.md"
        if entry.get("standing") == "stopped" and not report.is_file():
            lines.append(_bullet("Result folder", f"{result_directory.as_posix()} (no report)"))
        else:
            lines.append(_bullet("Report", report.as_posix()))
        table = validation.describe_tuning_differences(
            str(result_directory / "experiment.yml"), str(result_directory / "contract_catalog.yml"))
        if table is not None:
            lines += ["", "Settings that differ between systems (from the experiment's "
                      "`experiment.yml`; source in parentheses):", "", *table]
    return lines


def render_answer(
    directory: Path, record: dict[str, Any], results_root: Path | None, model_answer: str,
    phase_report: str | None = None,
) -> str:
    """Build a study's ``answer.md``: its experiments, then the model's answer.

    The list of experiments is the harness's, from each experiment's summary; a
    missing summary is reported as missing. The model's answer follows
    unchanged. A study without an experiment gives its reason instead, followed
    by the design phase's own account; a dry run's design says that nothing ran.

    :param directory: The study directory.
    :param record: The study record.
    :param results_root: Bexhoma's result folder.
    :param model_answer: The model's closing answer for the last phase.
    :param phase_report: That phase's whole report. A dry run's design has no
        experiment to list settings for, so its answer keeps the report's own
        table of the settings that differ.
    :return: The Markdown text.
    :rtype: str
    """
    identifier = record.get("study_id") or study_id(directory)
    lines = [f"# Study {identifier}", ""]
    experiments = record.get("experiments") or []
    if record.get("status") == "designed":
        lines += [
            "## Dry run: nothing ran",
            "",
            "The design was validated and not submitted; no benchmark ran, so "
            "there is no result and no verdict yet. Run it with "
            f"`bexhoma agent lifecycle --execute {identifier}`.",
            "",
            "## Design account",
            "",
            (phase_report or model_answer).strip(),
        ]
        return "\n".join(lines) + "\n"
    if record.get("status") == "no_experiment" or not experiments:
        lines += [
            "## No experiment",
            "",
            f"The study ended without an experiment: "
            f"{record.get('no_experiment_reason', 'unknown')}.",
            "",
            "## Design account",
            "",
            model_answer.strip(),
        ]
        return "\n".join(lines) + "\n"
    lines += [
        "## Experiments of this study",
        "",
        "_Listed by the harness from each experiment's `agent_summary.yml`, in the "
        "order the study ran them._",
    ]
    for index, entry in enumerate(experiments, 1):
        lines += [""] + _experiment_section(index, entry, results_root, directory)
    if record.get("status") == "followup_failed":
        lines += [
            "",
            "## Follow-up not validated",
            "",
            "The interpretation recorded its verdict and chose a follow-up, but no "
            "follow-up specification passed validation, so none can run. The "
            "verdict below stands on the experiments above; the question the "
            "follow-up was meant to settle stays open. Interpreting the last "
            "result again reopens the study.",
        ]
    if record.get("status") == "no_closing_answer":
        lines += [
            "",
            "## No closing answer",
            "",
            "The interpretation recorded its verdict, but the model wrote no closing "
            "answer: it spent its last turn thinking and returned no text. The "
            "interpretation is incomplete. The verdict stands in the experiment's "
            "`agent_summary.yml`, summarised above; it has no account in the "
            "model's own words. Interpreting the last result again reopens the study.",
        ]
    lines += ["", "## Answer", "", model_answer.strip()]
    return "\n".join(lines) + "\n"


def _studies(trajectories: Path) -> list[tuple[Path, dict[str, Any]]]:
    """Return every study under a trajectories folder, oldest first."""
    found = []
    for directory in sorted(path for path in trajectories.iterdir() if path.is_dir()):
        record = load(directory)
        if record is not None:
            found.append((directory, record))
    return found


def _list_line(directory: Path, record: dict[str, Any]) -> str:
    experiments = record.get("experiments") or []
    scales = sorted({str(entry.get("scaling_factor")) for entry in experiments
                     if entry.get("scaling_factor") is not None})
    baseline = "yes" if (directory / "baseline").is_dir() or record.get("baseline") else "no"
    return "\t".join([
        str(record.get("study_id")), str(record.get("model")),
        "sf " + (",".join(scales) or "-"), str(record.get("status")),
        f"{len(experiments)} experiment(s)", f"baseline {baseline}",
    ])


def _default_trajectories() -> Path | None:
    """Return ``<result folder>/agent`` from ``cluster.config``, when it names one."""
    from agent.harness import tools

    results = tools.default_result_root(Path.cwd())
    return results / "agent" if results else None


def _compare(args: argparse.Namespace) -> int:
    """Print the comparison of the named studies, and write it as CSV when asked."""
    from agent.harness import compare

    trajectories = args.trajectories or _default_trajectories()
    directories = []
    for name in args.studies:
        path = Path(name)
        if not path.is_dir() and trajectories is not None:
            path = trajectories / name
        if not path.is_dir():
            print(f"error: no study {name}", file=sys.stderr)
            return 2
        directories.append(path)
    interpretations = compare.load(directories, args.experiment)
    print(compare.render(interpretations), end="")
    if args.csv is not None:
        for path in compare.write_csv(interpretations, args.csv):
            print(f"wrote {path}", file=sys.stderr)
    return 0 if interpretations else 1


def main(argv: list[str] | None = None) -> int:
    """List studies, one line each, or compare the interpretations of several.

    :return: Process exit code.
    :rtype: int
    """
    parser = argparse.ArgumentParser(prog="python -m agent.harness.study")
    commands = parser.add_subparsers(dest="command", required=True)
    listing = commands.add_parser("list", help="one line per study")
    listing.add_argument("--trajectories", type=Path, default=None,
                         help="folder holding the study directories "
                              "(default: <result folder>/agent from cluster.config)")
    listing.add_argument("--model", default=None, help="only studies whose design or interpreting model contains this")
    listing.add_argument("--status", choices=STATUSES, default=None)
    comparing = commands.add_parser(
        "compare", help="compare the verdicts, observations and claims of several studies")
    comparing.add_argument("studies", nargs="+",
                           help="study IDs (directories under --trajectories) or paths")
    comparing.add_argument("--trajectories", type=Path, default=None,
                           help="folder holding the study directories "
                                "(default: <result folder>/agent from cluster.config)")
    comparing.add_argument("--experiment", default=None,
                           help="only this experiment code (default: every one interpreted)")
    comparing.add_argument("--csv", type=Path, default=None, metavar="DIR",
                           help="also write verdicts.csv, observations.csv and claims.csv here")
    args = parser.parse_args(argv)
    if args.command == "compare":
        return _compare(args)
    trajectories = args.trajectories or _default_trajectories()
    if trajectories is None or not trajectories.is_dir():
        print("error: no trajectories folder; pass --trajectories", file=sys.stderr)
        return 2
    for directory, record in _studies(trajectories):
        if args.model and not any(args.model in model for model in _models(record)):
            continue
        if args.status and record.get("status") != args.status:
            continue
        print(_list_line(directory, record))
    return 0


if __name__ == "__main__":
    sys.exit(main())
