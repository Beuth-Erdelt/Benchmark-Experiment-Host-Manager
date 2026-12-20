"""Submit the validated design of an investigation's latest phase, without a model.

A dry run ends its design, or its interpretation's follow-up, with a validated
specification archived as ``phases/NN-<phase>/validated-experiment.yml`` and
nothing submitted. :func:`execute` hands that specification to the cluster
later, exactly as the agent's own ``submit`` tool would have: it is validated
again against the current catalog and environment, the run lock, experiment
code, status file and archived contracts are the same, and the trajectory gets
the ``outcome`` event a submitting phase writes. The investigation can then be
resumed like any submitted one.

:func:`resolve_investigation` and :func:`latest_result_code` are shared with
the lifecycle's ``--execute`` and ``--interpret``.

Authors: Patrick K. Erdelt
Copyright (C) 2026 Patrick K. Erdelt
SPDX-License-Identifier: AGPL-3.0-or-later
See LICENSE for details.
"""
from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Collection

import yaml

from agent.harness import study, tools

__all__ = ["ExecuteError", "execute", "latest_result_code", "latest_validated_phase",
           "resolve_investigation"]

_VALIDATED_SPEC = "validated-experiment.yml"
_SUBMITTED_SPEC = "submitted-experiment.yml"
_TRAJECTORY = "trajectory.jsonl"


class ExecuteError(RuntimeError):
    """Raised when an investigation has nothing that may be submitted."""


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def _events(investigation: Path) -> list[dict[str, Any]]:
    events = []
    for line in (investigation / _TRAJECTORY).read_text(encoding="utf-8").splitlines():
        try:
            event = json.loads(line)
        except json.JSONDecodeError:
            continue
        if isinstance(event, dict):
            events.append(event)
    return events


def resolve_investigation(trajectories: Path, identifier: str) -> Path:
    """Find an investigation by path, by name, or by a unique prefix of its name.

    :param trajectories: Folder holding the investigation directories.
    :param identifier: A path, a directory name such as ``20261216T003027624843``,
        or a prefix of one that matches no other.
    :return: The investigation directory.
    :rtype: Path
    :raises ExecuteError: When nothing, or more than one directory, matches.
    """
    identifier = identifier.strip()
    if not identifier:
        raise ExecuteError("empty investigation identifier")
    candidate = Path(identifier)
    for path in (candidate, trajectories / identifier):
        if (path / _TRAJECTORY).is_file():
            return path.resolve()
    # Only a bare name can be a prefix; a path is either an investigation or none.
    matches = [] if candidate.name != identifier else sorted(
        path for path in trajectories.glob(f"{identifier}*")
        if (path / _TRAJECTORY).is_file())
    if len(matches) == 1:
        return matches[0].resolve()
    if not matches:
        raise ExecuteError(f"no investigation {identifier!r} in {trajectories}")
    names = ", ".join(path.name for path in matches)
    raise ExecuteError(f"investigation {identifier!r} is ambiguous: {names}")


def _phase_directories(investigation: Path) -> list[Path]:
    phases = investigation / "phases"
    if not phases.is_dir():
        return []
    return sorted(path for path in phases.iterdir()
                  if path.is_dir() and path.name[:2].isdigit())


def phase_submissions(phase: Path) -> list[str]:
    """Return the codes a phase was submitted as, oldest first.

    Each submission keeps its archive in ``<phase>/<code>/``.

    :param phase: A phase directory.
    :return: The experiment codes.
    :rtype: list[str]
    """
    if not phase.is_dir():
        return []
    return sorted(path.name for path in phase.iterdir()
                  if path.is_dir() and path.name.isdigit()
                  and (path / _SUBMITTED_SPEC).is_file())


def latest_validated_phase(investigation: Path, status_dir: Path | None = None) -> Path:
    """Return the latest phase directory, which must hold a design to submit.

    Only the latest phase counts: a design that a later phase superseded is
    not submitted again. A design already submitted is submitted again only
    when every earlier submission of it ended without a report -- stopped, or
    failed to start -- which the status files in ``status_dir`` say.

    :param investigation: The investigation directory.
    :param status_dir: The folder of the status files; without it, a design
        already submitted is never submitted again.
    :return: The phase directory holding ``validated-experiment.yml``.
    :rtype: Path
    :raises ExecuteError: When the latest phase has no validated design, or
        a submission of it finished, may still run or cannot be judged.
    """
    phases = _phase_directories(investigation)
    if not phases:
        raise ExecuteError(f"{investigation.name} has no phases")
    latest = phases[-1]
    if not (latest / _VALIDATED_SPEC).is_file():
        raise ExecuteError(
            f"{investigation.name}: its latest phase {latest.name} validated no "
            "design, so there is nothing to execute")
    if (latest / _SUBMITTED_SPEC).is_file():
        # Archived before submissions had folders of their own: which code it
        # was is not recorded beside it.
        raise ExecuteError(
            f"{investigation.name}: the design of its latest phase {latest.name} "
            "was already submitted")
    for code in phase_submissions(latest):
        state = tools.experiment_state(status_dir, code) if status_dir else None
        if state not in ("stopped", "failed"):
            raise ExecuteError(
                f"{investigation.name}: the design of its latest phase {latest.name} "
                f"was already submitted as {code} ({state or 'state unknown'})")
    return latest


def latest_result_code(investigation: Path, exclude: Collection[str] = ()) -> str | None:
    """Return the code of the latest benchmark the investigation ran.

    That is the last code an ``outcome`` event submitted, or the result the
    last interpretation read, whichever came later.

    :param investigation: The investigation directory.
    :param exclude: Codes to pass over: earlier submissions of a phase that is
        executed again are not the result that phase interpreted.
    :return: The experiment code, or ``None`` when it ran none.
    :rtype: str | None
    """
    code: str | None = None
    for event in _events(investigation):
        if (event.get("type") == "outcome" and event.get("code")
                and str(event["code"]) not in exclude):
            code = str(event["code"])
        elif (event.get("type") == "meta" and event.get("phase") == "interpret"
              and event.get("report")):
            code = Path(str(event["report"])).parent.parent.name
    return code


def _scaling_factor(text: str) -> Any:
    try:
        return yaml.safe_load(text)["workload"]["params"].get("scaling_factor")
    except (yaml.YAMLError, KeyError, TypeError, AttributeError):
        return None


def _earlier_submissions(investigation: Path, phase: Path, code: str) -> list[str]:
    """Return the codes this phase was submitted as before ``code``, oldest first.

    Submissions archived in folders of their own are found there; an older one
    archived flat in the phase is found by the trajectory's outcome events.
    """
    earlier = [other for other in phase_submissions(phase) if other != code]
    for event in _events(investigation):
        other = str(event.get("code") or "")
        if event.get("type") != "outcome" or not other or other == code or other in earlier:
            continue
        submitted = Path(str(event.get("submitted_spec") or ""))
        if (event.get("executed_phase") == phase.name
                or submitted.parent.name == phase.name):
            earlier.append(other)
    return earlier


def _record_in_study(investigation: Path, phase: Path, code: str, text: str,
                     outcome: dict[str, Any], parent: str | None,
                     status_dir: Path | None) -> None:
    """Add the submitted experiment to ``study.yml``, reopening a closed study.

    An earlier submission of the same phase stays listed: it is marked as
    superseded by this one, and as stopped when it ended without a report.

    :param parent: The result the phase interpreted; the parent of a follow-up.
    :param status_dir: The folder of the status files.
    """
    record = study.load(investigation)
    if record is None:
        return
    if record.get("status") != "running":
        study.reopen(record)
    if phase.name.endswith("-design"):
        study.add_experiment(record, code, "initial", None, _scaling_factor(text))
    else:
        decision = outcome.get("followup_decision") or {}
        study.add_experiment(
            record, code,
            "repeat" if decision.get("independent_repeat") is True else "follow_up",
            parent, _scaling_factor(text))
    earlier = _earlier_submissions(investigation, phase, code)
    for previous in earlier:
        state = tools.experiment_state(status_dir, previous) if status_dir else None
        if state in ("stopped", "failed"):
            study.set_standing(record, previous, *study.unreported_standing(state))
    if earlier:
        study.supersede(record, earlier[-1], code)
    study.save(investigation, record)


def execute(
    investigation: Path,
    workspace: tools.Workspace,
) -> dict[str, Any]:
    """Validate and submit the design of the investigation's latest phase.

    :param investigation: The investigation directory.
    :param workspace: A workspace whose ``run_directory`` is ``None``; it is
        pointed at the phase directory, so ``bexhoma.log`` and the archived
        specification and contracts land in ``<phase>/<code>/``, beside the
        validated design.
    :return: The ``submit`` result: ``code``, ``state``, ``log``, ``spec``.
    :rtype: dict[str, Any]
    :raises ExecuteError: When there is nothing to submit, the design no longer
        validates, or the submission is refused.
    """
    phase = latest_validated_phase(investigation, workspace.status_dir)
    # A phase executed again after a stopped run reads the phase's own outcome
    # and the result it interpreted, not what the stopped submission recorded.
    earlier = set(_earlier_submissions(investigation, phase, ""))
    events = _events(investigation)
    outcome = next((event for event in reversed(events)
                    if event.get("type") == "outcome"
                    and str(event.get("code") or "") not in earlier), {})
    text = (phase / _VALIDATED_SPEC).read_text(encoding="utf-8")
    parent = latest_result_code(investigation, exclude=earlier)
    workspace.run_directory = phase
    # The design goes through the inbox, as every submission does. The draft it
    # was validated from may since have been replaced there by another run, so
    # it is written anew from the archived copy, under its old name if free.
    validated_name = Path(str(outcome.get("validated_path") or "")).stem or "execute"
    written = workspace.write_file(f"{workspace.inbox.name}/{validated_name}.yml",
                                   text)["written"]
    verdict = workspace.validate(written)
    if not (verdict.get("valid") and verdict.get("environment_checked")):
        messages = "; ".join(str(error.get("message", error))
                             for error in verdict.get("errors", [])) or "no reason given"
        raise ExecuteError(
            f"{investigation.name}: the design of {phase.name} no longer validates: "
            f"{messages}")
    try:
        submission = workspace.submit(written)
    except tools.ToolError as error:
        raise ExecuteError(f"{investigation.name}: {error}") from error
    code = str(submission["code"])

    followups = outcome.get("followups_remaining")
    if phase.name.endswith("-interpret") and isinstance(followups, int):
        # Running an authored follow-up spends one, as submitting it would have.
        followups = max(0, followups - 1)
    with (investigation / _TRAJECTORY).open("a", encoding="utf-8") as log:
        log.write(json.dumps({
            "ts": _now(), "type": "outcome",
            "executed_phase": phase.name,
            "validated_path": written,
            "code": code,
            "submitted_spec": submission.get("spec"),
            "followups_remaining": followups,
            "summary": f"Executed the validated design of phase {phase.name} "
                       f"as experiment {code}.",
            "phase_complete": True,
        }) + "\n")
    _record_in_study(investigation, phase, code, text, outcome, parent,
                     workspace.status_dir)
    # The dry run's answer named the design as the end of the study; the
    # study goes on, and reports/<phase>-answer.md keeps that answer.
    (investigation / "answer.md").unlink(missing_ok=True)
    return submission
