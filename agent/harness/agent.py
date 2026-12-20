"""The agent loop: design an experiment, submit it, then interpret what came back.

One reusable tool-calling loop drives bounded contexts with different prompts,
tools, and stopping rules. Each invocation is one phase of an investigation.
Every phase appends to the investigation's single trajectory; separate phase
reports preserve local detail and each completed interpretation answers for
exactly one result folder. Durable state is rebuilt from the event log rather
than from model memory.

    python -m agent.harness.agent --task "..."          # design and submit
    python -m agent.harness.agent --phase interpret --report .../report/index.md

Authors: Leonhard Liu
Copyright (C) 2026 Patrick K. Erdelt
SPDX-License-Identifier: AGPL-3.0-or-later
See LICENSE for details.
"""
from __future__ import annotations

import argparse
import functools
import hashlib
import json
import math
import os
import re
import sys
import traceback
from dataclasses import asdict
from datetime import datetime, timezone
from pathlib import Path, PurePosixPath
from typing import Any
from collections.abc import Callable, Sequence

import yaml
from dotenv import load_dotenv

from agent.harness import model_client, observations, prompts, revision, study, tools, validation

__all__ = ["Trajectory", "run_baseline", "run_design", "run_interpret"]

_DEFAULT_INBOX = "inbox"
_DEFAULT_STATUS = "status"
_DEFAULT_CATALOG = os.path.join("contracts", "contract_catalog.yml")
_DEFAULT_RESULT_CONTRACT = os.path.join("contracts", "contract_result.yml")
_DEFAULT_ENVIRONMENT = "environment.yml"
#: The experiment design handbook: what makes a design sound, beside what the catalog
#: makes legal and what the result contract makes claimable.
_DEFAULT_METHOD = "agent/handbook/handbook.md"
#: Subdirectory of Bexhoma's result folder that holds investigation
#: trajectories when ``--trajectories`` is not given. Keeping them beside the
#: benchmark results, rather than inside this checkout, means a working tree
#: carries no run artifacts of its own.
_TRAJECTORY_SUBDIR = "agent"
_DEFAULT_BASE_URL = "http://localhost:8000/v1"
_AGENT_SUMMARY_NAME = "agent_summary.yml"
_AGENT_SUMMARY_VERSION = "1.2.0"
#: Kinds of claim a record may make, and how each relates to the hypothesis.
_CLAIM_KINDS = ("value", "comparison", "trend", "interaction", "check")
#: Factors whose levels have no order are ranked; ordered ones are swept. The
#: same split the assessor makes, so a claim and an assessor claim compare.
_ORDERED_FACTORS = tuple(sorted(tools._DISCRIMINATING_FACTORS - set(tools._CATEGORICAL_FACTORS)))
_FACTOR_KINDS = {
    "comparison": tools._CATEGORICAL_FACTORS,
    "trend": _ORDERED_FACTORS,
    "interaction": tuple(sorted(tools._DISCRIMINATING_FACTORS)),
}
_KIND_HINTS = {
    "comparison": "; an ordered factor is swept, which is a trend",
    "trend": "; levels without an order are ranked, which is a comparison",
    "interaction": "",
}
#: How the difference between the levels of one factor moves along another.
_INTERACTION_CHANGES = ("widens", "narrows", "reverses", "constant", "non_monotone")
#: An interaction compares two levels of each factor, so two by two cells.
_MIN_INTERACTION_CELLS = 4
#: Whether an interaction's change is about the difference or the ratio.
_INTERACTION_MEASURES = ("absolute", "relative")
_CLAIM_STANCES = ("supports", "refutes", "neutral")
#: Most claims one record may carry: those the verdict rests on, not a retelling.
_MAX_CLAIMS = 12
#: Factors whose levels the summary's design block can name; the same ones the
#: assessor reads off a specification.
_DESIGN_FACTORS = frozenset({"system", "concurrency", "cpu", "memory", "storage_class"})
#: Summary fields that say who wrote a verdict; a later prompt never sees them.
_SUMMARY_PROVENANCE = frozenset({"model", "harness_version"})
#: Where a follow-up's queries come from (``follow_up.workload_scope``): the
#: parent's list unchanged, a narrower ``target_queries`` list, or every query
#: of the benchmark. Only ``full`` may widen what the parent ran.
WORKLOAD_SCOPES = ("parent", "subset", "full")
#: Numbered variants tried when an investigation's timestamp name is taken.
_INVESTIGATION_NAME_LIMIT = 99

#: Validate calls allowed per run: one first attempt plus two repairs.
_DEFAULT_ATTEMPTS = 3
#: Follow-up experiments the agent is told it will be offered.
_DEFAULT_FOLLOWUPS = 1
#: Tokens a single turn may generate, thinking included. A reasoning model
#: reading a large report needs room to think and still write its answer.
_DEFAULT_MAX_TOKENS = 16384

#: Turns allowed per validation attempt. Four cover read, read, write, validate;
#: the slack absorbs a model that narrates or rewrites before validating.
_TURNS_PER_ATTEMPT = 6
#: Turns allowed for reading a result folder, which is many small reads.
_INTERPRET_TURNS = 24
#: Extra turns beyond the budget, for the closing answer.
_CLOSING_TURNS = 2
#: Extra turns, at most, for reading what a refused interpretation record
#: names as missing: the report, its validity checks and the contract, the
#: required handbook chapters, then the record again. One read each.
_PREREQUISITE_TURNS = 3 + len(prompts.INTERPRET_METHOD_SECTIONS) + 1

#: Told to the agent when a budgeted tool runs out, so its last turn is a report
#: rather than more attempts it cannot make.
_EXHAUSTED_NOTICE = (
    "Your {tool} budget is used up, so no further calls are available this run. "
    "Stop editing and reply with a short account, in plain sentences, of where "
    "you got to and what was still unresolved."
)

#: Shown instead when the last attempt succeeded: the budget bounds editing, not
#: the act of handing over a specification that already passed.
_EXHAUSTED_WITH_PASS_NOTICE = (
    "Your {tool} budget is used up, but the last file you validated passed. "
    "Submit that exact file now, then reply with a short account of what you "
    "designed. Do not edit it further -- there is no attempt left to re-check it."
)

#: Shown on a dry run whose last attempt passed. Nothing can be handed over, but
#: nothing failed either; the notice for a failed attempt asks what was left
#: unresolved, which leads a model to report a passing design as unconfirmed.
_EXHAUSTED_DRY_RUN_PASS_NOTICE = (
    "Your {tool} budget is used up, and the last file you validated passed. "
    "This run ends at validation, so nothing further is needed: reply with a "
    "short account, in plain sentences, of what you designed."
)

#: Given to a model whose turn produced only internal reasoning: no tool call
#: and no visible answer, whether the server cut the turn off for length or the
#: model ended it on its own mid-thought. Without this the empty turn would be
#: read as the model's closing answer and end the phase with nothing done.
_STALLED_TURN_NOTICE = (
    "Your previous turn produced only internal reasoning -- no tool call and no "
    "answer -- and none of it was kept. Stop deliberating and act now: make a "
    "single tool call, or write your closing answer, on this turn. If a decision "
    "is still open, pick the reasonable default and move on rather than weighing "
    "it further."
)

#: Given instead when the turn was cut off because its reasoning began
#: repeating itself; see ``model_client.REPETITION_FINISH_REASON``.
_REPEATING_TURN_NOTICE = (
    "Your previous turn was cut off because its reasoning began repeating the "
    "same passage word for word, and none of it was kept. Do not deliberate "
    "again: act now on what you had already concluded, with a single tool call "
    "or your closing answer, on this turn. If a decision is still open, pick the "
    "reasonable default and move on."
)

#: Consecutive reasoning-only turns tolerated before the phase is left to end.
#: One nudge is usually enough; a model that ignores several in a row is stuck,
#: and each of its turns is expensive, so the loop stops paying for them.
_MAX_CONSECUTIVE_STALLS = 3


def _reply(model: model_client.ChatModel, messages: list[dict[str, Any]],
           tools: list[dict[str, Any]] | None, quiet: bool) -> model_client.Reply:
    """Ask the model for its next turn, without reasoning after a stalled one.

    A reasoning model at temperature 0 that deliberated itself into the token
    ceiling tends to repeat that deliberation word for word when asked again,
    nudge or not. The turn after a stall therefore asks the chat template to
    skip reasoning, so the model has to act on what it already concluded.

    :param model: The chat model.
    :param messages: The conversation so far.
    :param tools: Tool schemas offered this turn, or ``None``.
    :param quiet: Whether the previous turn stalled.
    :return: The model's turn.
    :rtype: model_client.Reply
    """
    if quiet:
        return model.reply(messages, tools, thinking=False)
    return model.reply(messages, tools)

#: Turns a baseline answer may take. One is the norm; the slack lets a reasoning
#: model that spent its first turn thinking be nudged into actually answering.
_BASELINE_MAX_TURNS = _MAX_CONSECUTIVE_STALLS + 1

#: Given to a baseline turn that produced only reasoning. The baseline has no
#: tools, so unlike ``_STALLED_TURN_NOTICE`` it asks only for the answer.
_BASELINE_STALLED_NOTICE = (
    "Your previous turn produced only internal reasoning and no answer. Stop "
    "deliberating and write your short, direct answer now."
)
_BASELINE_REPEATING_NOTICE = (
    "Your previous turn was cut off because its reasoning began repeating the "
    "same passage word for word. Do not deliberate again: write your short, "
    "direct answer now."
)


def _stall_notice(reply: model_client.Reply, repeating: str, stalled: str) -> tuple[str, str]:
    """Pick the nudge for a turn that produced only reasoning.

    :param reply: The stalled turn.
    :param repeating: Notice for a turn cut off because it repeated itself.
    :param stalled: Notice for any other reasoning-only turn.
    :return: The notice, and the progress line's account of the stall.
    :rtype: tuple[str, str]
    """
    if reply.finish_reason == model_client.REPETITION_FINISH_REASON:
        return repeating, "reasoning began repeating itself; cut it off"
    return stalled, "turn produced only reasoning"

def _timestamp() -> str:
    """Return the current UTC time in ISO 8601 form.

    :return: Timestamp, e.g. ``2026-08-18T12:01:28+00:00``.
    :rtype: str
    """
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def _file_sha256(path: str | None) -> str | None:
    source = Path(path) if path else None
    return hashlib.sha256(source.read_bytes()).hexdigest() if source and source.is_file() else None


#: How much of a refused tool call's message the running commentary repeats.
_PROGRESS_ERROR_CHARS = 120

#: Markdown heading, used to check which handbook chapters a revision still has.
_MARKDOWN_HEADING = re.compile(r"^#{1,6}[ \t]+.+?\s*$", re.MULTILINE)


def _present_method_sections(method: Path | None) -> tuple[str, ...]:
    """Return the required handbook chapters that the handbook actually has.

    The chapter list is stated by heading, and headings get rewritten as the
    handbook is revised. Requiring a chapter that no longer exists would make
    the verdict unreachable, so a heading absent from the file is dropped
    rather than demanded.

    :param method: Resolved handbook path, or ``None`` when none is configured.
    :return: Required chapter headings present in the file, in reading order.
    :rtype: tuple[str, ...]
    """
    if method is None or not method.is_file():
        return ()
    text = method.read_text(encoding="utf-8", errors="replace")
    present = {match.group(0).strip() for match in _MARKDOWN_HEADING.finditer(text)}
    return tuple(
        section for section in prompts.INTERPRET_METHOD_SECTIONS if section in present
    )


class Trajectory:
    """Append-only event log for one complete investigation.

    :ivar directory: Run directory holding the log and its companion files.
    :ivar path: Path of the JSON-lines log itself.
    """

    def __init__(self, directory: Path) -> None:
        self.directory = directory
        self.directory.mkdir(parents=True, exist_ok=True)
        self.path = self.directory / "trajectory.jsonl"

    def record(self, event_type: str, **fields: Any) -> None:
        """Append one event, flushing immediately so a crashed run keeps its log.

        :param event_type: Event kind, e.g. ``"tool_call"``.
        :param fields: Event payload; must be JSON-serialisable.
        """
        event = {"ts": _timestamp(), "type": event_type, **fields}
        with self.path.open("a", encoding="utf-8") as log:
            log.write(json.dumps(event, ensure_ascii=False) + "\n")


def _loggable(tool: str, result: dict[str, Any]) -> dict[str, Any]:
    """Drop file contents from a logged result, keeping the byte count."""
    if tool == "read_file" and "text" in result:
        return {key: value for key, value in result.items() if key != "text"}
    return result


def _progress(line: str, stage: str | None, turn: int) -> None:
    """Print what the phase is doing now, so a long run is visibly alive.

    A phase spends minutes at a time inside a single model call and writes
    everything durable to the trajectory, which leaves the terminal silent. This
    is that missing running commentary and nothing else: the trajectory stays
    the record.

    :param line: What is happening, already phrased for a reader.
    :param stage: Stage label when a phase has several, otherwise ``None``.
    :param turn: Model turn the line belongs to.
    """
    prefix = f"{stage} turn {turn}" if stage else f"turn {turn}"
    print(f"[{prefix}] {line}", flush=True)


def _tool_progress(tool: str, arguments: dict[str, Any], result: dict[str, Any]) -> str:
    """Describe one tool call and how it came out, in a single line."""
    path = str(arguments.get("path", "")).strip()
    section = str(arguments.get("section", "")).strip()
    target = f"{path} [{section}]" if section else path
    line = f"{tool} {target}".rstrip()
    error = result.get("error") if isinstance(result, dict) else None
    if error:
        first_line = str(error).splitlines()[0][:_PROGRESS_ERROR_CHARS]
        return f"{line} -- refused: {first_line}"
    if tool == "validate":
        if result.get("valid"):
            return f"{line} -- passed"
        refusals = result.get("errors") or []
        first = refusals[0] if refusals else {}
        stage = str(first.get("stage", "")).strip()
        message = str(first.get("message", "")).splitlines()[0][:_PROGRESS_ERROR_CHARS]
        return f"{line} -- refused by the {stage} check: {message}" if message else line
    if tool == "submit" and result.get("code"):
        return f"{line} -- submitted as experiment {result['code']}"
    return line


def _phase_account(trajectory_path: Path, phase: str, outcome: dict[str, Any]) -> list[str]:
    """Say why a phase ended without finishing, in plain sentences.

    The trajectory holds the evidence already -- every refusal, the notice that
    ended a spent budget, and the model's own closing account, which is where a
    question that turned out to be unanswerable is described. An operator should
    not have to open that file to find out what stopped the run.

    :param trajectory_path: The phase's trajectory log.
    :param phase: ``design`` or ``interpret``.
    :param outcome: The phase outcome as recorded.
    :return: Lines to print, most important first.
    :rtype: list[str]
    """
    attempts = 0
    refusal = ""
    exhausted = False
    last_validate_passed = False
    for event in _trajectory_events(trajectory_path):
        if event.get("type") == "budget_exhausted":
            exhausted = True
            continue
        if event.get("type") != "tool_call":
            continue
        result = event.get("result") or {}
        if event.get("tool") == "validate":
            attempts += 1
            refusals = result.get("errors") or []
            if refusals:
                last_validate_passed = False
                stage = str(refusals[0].get("stage", "")).strip() or "catalog"
                message = str(refusals[0].get("message", "")).strip()
                refusal = f"the {stage} check refused it: {message}"
            elif result.get("valid"):
                # A later successful validation supersedes an earlier refusal:
                # the design that stood at the end of the phase was accepted.
                last_validate_passed = True
                refusal = ""
        elif result.get("error"):
            refusal = refusal or str(result["error"]).strip()

    if phase == "design":
        lines = ["error: the design phase submitted no experiment."]
        if last_validate_passed:
            spent = " and its validation budget was then spent" if exhausted else ""
            lines.append(
                f"A specification passed validation{spent} but the phase ended "
                "before it was submitted to the cluster."
            )
        elif attempts and refusal:
            spent = " and its validation budget was spent" if exhausted else ""
            lines.append(
                f"The specification was validated {attempts} time(s){spent}. "
                f"Last time, {refusal}"
            )
        elif refusal:
            lines.append(f"The last tool call was refused: {refusal}")
        else:
            lines.append(
                "No specification was ever validated, so the phase ran out of turns "
                "before it had something to submit."
            )
    elif phase == "baseline":
        lines = [
            "error: the baseline phase produced no answer.",
            "The model returned no visible text, most likely spending the whole "
            "per-turn token budget on internal reasoning. Raise --max-tokens and "
            "retry.",
        ]
    else:
        lines = ["error: the interpretation recorded no complete verdict."]
        if refusal:
            lines.append(f"The last tool call was refused: {refusal}")

    summary = str(outcome.get("summary") or "").strip()
    if summary:
        lines.append(f"The agent's own account of the attempt: {summary}")
    return lines


def _spent_budget_warning(trajectory_path: Path) -> str | None:
    """Return a warning when the current phase used up its tool budget.

    A phase can still succeed after spending it -- a dry run whose design
    passed, for instance -- and nothing else on the console would then say that
    the model kept re-checking until no attempt was left.

    :param trajectory_path: The run's trajectory log.
    :return: The warning line, or ``None`` when the budget was not spent.
    :rtype: str | None
    """
    events = _trajectory_events(trajectory_path)
    phase_starts = [index for index, event in enumerate(events)
                    if event.get("type") == "meta"]
    phase_events = events[phase_starts[-1]:] if phase_starts else events
    for event in phase_events:
        if event.get("type") == "budget_exhausted":
            return (f"warning: the {event.get('tool')} budget was used up in this "
                    "phase; the reasoning trace shows how the attempts were spent.")
    return None


def _trajectory_events(path: Path) -> list[dict[str, Any]]:
    """Read a trajectory log, skipping a line a killed process left half-written."""
    events: list[dict[str, Any]] = []
    if not path.is_file():
        return events
    for line in path.read_text(encoding="utf-8").splitlines():
        try:
            events.append(json.loads(line))
        except json.JSONDecodeError:
            continue
    return events


def _converse(
    messages: list[dict[str, Any]],
    model: model_client.ChatModel,
    workspace: tools.Workspace,
    trajectory: Trajectory,
    tool_schemas: list[dict[str, Any]],
    max_turns: int,
    limited_tool: str | None = None,
    limit: int = 0,
    done_when: Callable[[str, dict[str, Any]], bool] | None = None,
    handover_pending: Callable[[list[tuple[str, dict[str, Any], dict[str, Any]]]], bool] | None = None,
    tool_handler: Callable[[str, dict[str, Any]], dict[str, Any]] | None = None,
    closing_validator: Callable[[str], str | None] | None = None,
    stage: str | None = None,
    require_done: bool = False,
    ended_on_pass: Callable[[list[tuple[str, dict[str, Any], dict[str, Any]]]], bool] | None = None,
    repair_tool: str | None = None,
    repair_turns: int = 0,
    prerequisite_turns: int = 0,
) -> tuple[str, int, list[tuple[str, dict[str, Any], dict[str, Any]]]]:
    """Drive the model until it stops calling tools, the phase is done, or turns run out.

    Tools are withdrawn once the phase is finished or its budget is spent, so the
    closing turn can only be the plain-sentence answer each phase asks for.

    :param messages: Opening conversation; extended in place.
    :param model: The chat model to drive.
    :param workspace: Filesystem scope and tool implementations.
    :param trajectory: Event log for this run.
    :param tool_schemas: Tools this phase offers.
    :param max_turns: Hard ceiling on model turns.
    :param limited_tool: Name of a tool that may only be called so many times.
    :param limit: How many times that tool may be called.
    :param done_when: Called with each tool result; returning ``True`` ends the phase.
    :param handover_pending: Called with the events so far once the budget is
        spent; ``True`` keeps the tools available for a handover still owed,
        such as submitting a specification that has already passed.
    :param tool_handler: Optional dispatcher for stage-local record tools.
    :param closing_validator: Return an error message for an invalid closing answer.
    :param stage: Optional stage label written on assistant and tool events.
    :param require_done: Reject a text-only answer until ``done_when`` has fired.
    :param ended_on_pass: Called with the events so far once the budget is
        spent where no handover follows; ``True`` means the last attempt
        passed, so the closing notice says so instead of asking what was left
        unresolved.
    :param repair_tool: The phase's record tool. A call to it refused on the
        last turn earns one more turn to repair the record, up to
        ``repair_turns`` times.
    :param repair_turns: How many such extra turns the phase may grant.
    :param prerequisite_turns: How many extra turns the phase may grant, in
        all, for reading what a refused call to ``repair_tool`` names in its
        ``missing`` list. A refusal for missing prerequisites needs one read per
        item and then the record again, which a single repair turn cannot hold;
        the phase is extended to that many turns after the refusal, at most.
    :return: The closing text, the turns used, and every tool call made.
    :rtype: tuple[str, int, list[tuple[str, dict, dict]]]
    """
    remaining = limit
    repairs_left = repair_turns
    prerequisites_left = prerequisite_turns
    finished = False
    notified = False
    summary = ""
    # A server's tool-call parser typically only pattern-matches a name out of
    # the completion; it does not itself refuse a name the ``tools`` field
    # never offered. Checked here so a withheld tool -- ``submit`` on a
    # ``--dry-run``, in particular -- cannot be reached even if the model
    # emits it anyway.
    offered_tool_names = {schema["function"]["name"] for schema in tool_schemas}
    events: list[tuple[str, dict[str, Any], dict[str, Any]]] = []
    turn = 0
    stalls = 0

    while turn < max_turns:
        turn += 1
        spent = limited_tool is not None and remaining <= 0
        # Spending the budget bounds how often a design may be re-checked. When
        # the last check passed, withdrawing every tool would also withdraw the
        # handover, discarding a specification that is ready to run.
        pending = bool(spent and not finished and handover_pending
                       and handover_pending(events))
        if spent and not finished and not notified:
            if pending:
                notice = _EXHAUSTED_WITH_PASS_NOTICE
            elif ended_on_pass is not None and ended_on_pass(events):
                notice = _EXHAUSTED_DRY_RUN_PASS_NOTICE
            else:
                notice = _EXHAUSTED_NOTICE
            messages.append({"role": "user", "content": notice.format(tool=limited_tool)})
            trajectory.record("budget_exhausted", turn=turn, tool=limited_tool,
                              handover_pending=pending)
            notified = True
        _progress("waiting for the model", stage, turn)
        quiet = stalls > 0
        reply = _reply(
            model, messages,
            None if (finished or (spent and not pending)) else tool_schemas, quiet)
        stage_field = {"stage": stage} if stage else {}
        quiet_field = {"thinking_disabled": True} if quiet else {}
        trajectory.record("assistant", turn=turn, text=reply.text,
                          reasoning=reply.reasoning,
                          tool_calls=[asdict(call) for call in reply.tool_calls],
                          usage=reply.usage, finish_reason=reply.finish_reason,
                          generation_budget=reply.generation_budget,
                          response_model=reply.response_model,
                          **quiet_field, **stage_field)
        messages.append(reply.message)

        # A turn that produced only reasoning -- no tool call, no visible answer
        # -- is not the model's closing answer. It happens when a reasoning
        # model loops on its own deliberation until the server cuts the turn off
        # for length, until the model client cuts it off because the reasoning
        # began repeating itself, or until the model ends the turn itself still
        # mid-thought.
        # Reading that empty turn as the answer would end the phase with nothing
        # done, so instead the model is told what happened and given another
        # turn. A model that does this several times in a row is stuck and each
        # of its turns is costly, so after a few nudges the loop stops and lets
        # the phase end. A stall on the last turn would leave the nudge no turn
        # to act on, so it brings one more; the cap on consecutive stalls bounds
        # these as well.
        cut_off = reply.finish_reason == model_client.REPETITION_FINISH_REASON
        stalled = (not reply.tool_calls and not reply.text.strip()
                   and (reply.reasoning.strip() or cut_off) and not finished)
        if stalled and stalls < _MAX_CONSECUTIVE_STALLS:
            stalls += 1
            if turn == max_turns:
                max_turns += 1
                trajectory.record("stall_turn_granted", turn=turn, **stage_field)
            # A replayed assistant turn with neither content nor tool calls is
            # rejected by some servers; a reasoning-only turn has both missing,
            # so give it an empty string to keep the exchange valid.
            messages[-1].setdefault("content", "")
            notice, account = _stall_notice(reply, _REPEATING_TURN_NOTICE,
                                            _STALLED_TURN_NOTICE)
            messages.append({"role": "user", "content": notice})
            _progress(f"{account}; asking it to act "
                      f"(nudge {stalls} of {_MAX_CONSECUTIVE_STALLS})", stage, turn)
            trajectory.record("turn_stalled", turn=turn, consecutive=stalls,
                              finish_reason=reply.finish_reason,
                              generation_budget=reply.generation_budget,
                              completion_tokens=reply.usage.get("completion_tokens"),
                              **stage_field)
            continue
        stalls = 0

        if not reply.tool_calls:
            if require_done and done_when is not None and not finished:
                notice = (
                    "The required structured record is still missing. Call the "
                    "record tool you were given before writing the closing answer."
                )
                messages.append({"role": "user", "content": notice})
                trajectory.record("completion_rejected", turn=turn,
                                  reason="required record missing", **stage_field)
                continue
            closing_error = closing_validator(reply.text) if closing_validator else None
            if closing_error is not None:
                messages.append({
                    "role": "user",
                    "content": f"The closing answer is invalid: {closing_error}",
                })
                trajectory.record("completion_rejected", turn=turn,
                                  reason=closing_error, **stage_field)
                continue
            summary = reply.text
            break

        for call in reply.tool_calls:
            if call.decode_error is not None:
                result: dict[str, Any] = {
                    "kind": "undecodable_arguments",
                    "error": f"could not decode arguments: {call.decode_error}",
                }
            elif finished:
                result = {"kind": "phase_complete",
                          "error": "the phase is already complete; no further tools were run"}
            elif call.name == limited_tool and remaining <= 0:
                result = {"kind": "budget_exhausted",
                          "error": f"{limited_tool} budget of {limit} call(s) is exhausted"}
            elif call.name not in offered_tool_names:
                result = {"kind": "tool_not_offered",
                          "error": f"tool {call.name!r} is not offered in this phase"}
            else:
                # A phase's own handler runs harness checks around the workspace
                # tools; a path they refuse must reach the model as a refusal,
                # as Workspace.call returns it, not end the phase.
                try:
                    result = (tool_handler or workspace.call)(call.name, call.arguments)
                except tools.ToolError as error:
                    result = {"kind": error.kind, "error": str(error)}
                if call.name == limited_tool:
                    remaining -= 1
                if done_when is not None and done_when(call.name, result):
                    finished = True
            if call.restored and isinstance(result, dict):
                # Said beside the result, whatever it is, so the model learns to
                # send structure as JSON rather than relying on the decoding.
                result = {**result, "decoded_from_text": {
                    "arguments": call.restored,
                    "note": ("these arguments arrived as text or wrapped and were "
                             "decoded; send arrays and objects as JSON values, "
                             "not as strings"),
                }}
            if call.undecoded and isinstance(result, dict):
                # The tool's own refusal ("must be a list") reads as nonsense to a
                # model that believes it sent one; this says what actually came.
                result = {**result, "sent_as_text": {
                    "arguments": call.undecoded,
                    "note": ("these arguments arrived as a string, not as a JSON "
                             "array or object; send the value itself"),
                }}
            events.append((call.name, call.arguments, result))
            _progress(_tool_progress(call.name, call.arguments, result), stage, turn)
            trajectory.record("tool_call", turn=turn, tool=call.name,
                              args=call.arguments, result=_loggable(call.name, result),
                              **stage_field)
            messages.append({"role": "tool", "tool_call_id": call.id,
                             "content": json.dumps(result, ensure_ascii=False)})

        # A record refused for missing prerequisites names them; reading them
        # takes a turn each before the record can come again. A refusal near the
        # end of the phase gets those turns, from a bounded allowance.
        missing = max((
            len(call_result["missing"])
            for name, _, call_result in events[len(events) - len(reply.tool_calls):]
            if name == repair_tool and isinstance(call_result.get("missing"), list)
        ), default=0)
        if missing and not finished and prerequisites_left > 0:
            granted = min(prerequisites_left, max(0, turn + missing + 1 - max_turns))
            if granted:
                max_turns += granted
                prerequisites_left -= granted
                trajectory.record("prerequisite_turns_granted", turn=turn,
                                  granted=granted, remaining=prerequisites_left,
                                  **stage_field)
        # A record accepted on the last turn left no turn for the closing answer,
        # and a phase without one counts as incomplete although its work is done.
        # It gets that one turn, with the tools withdrawn because it is finished.
        if finished and turn == max_turns:
            max_turns += 1
        # A record refused on the last turn would end the phase with nothing,
        # although the refusal says exactly what to repair; a finished benchmark
        # is lost for one malformed field. It gets a turn to repair the record,
        # bounded so a model that cannot repair it does not run on.
        elif (
            not finished and turn == max_turns and repairs_left > 0
            and any(call.name == repair_tool for call in reply.tool_calls)
        ):
            max_turns += 1
            repairs_left -= 1
            trajectory.record("repair_turn_granted", turn=turn,
                              remaining=repairs_left, **stage_field)

    return summary, turn, events


def _outcome(trajectory: Trajectory, **fields: Any) -> dict[str, Any]:
    """Record and return a phase outcome."""
    trajectory.record("outcome", **fields)
    return fields


def _report_failed_checks(path: Path) -> int | None:
    """Return the failed-check count from report frontmatter, if valid."""
    try:
        _, frontmatter, _ = path.read_text(encoding="utf-8").split("---", 2)
        failed = yaml.safe_load(frontmatter)["overall_status"]["failed"]
    except (OSError, ValueError, KeyError, TypeError, yaml.YAMLError):
        return None
    return failed if isinstance(failed, int) and not isinstance(failed, bool) else None


def _evidence_candidates(
    value: str, result_directory: Path, root: Path, lineage: Sequence[Path] = (),
) -> list[Path]:
    """Return the files a cited evidence path may name, most likely first.

    The result contract defines evidence paths as relative to the result
    folder, while reads use absolute or workspace-relative paths. A model that
    read ``D:\\data\\benchmarks\\<code>\\report\\index.md`` and then cited
    ``report/index.md``, as the contract asks, was refused as having read
    nothing. Every form is therefore tried: result-relative, anchored on the
    result's own code, workspace-relative, and the path as written. Backslashes
    count as separators and a drive letter as a root, so a Windows path reads
    the same on Linux; anchoring on the code finds the file even after the
    result folder was moved to another location. A file of a lineage member is
    found the same way, anchored on that member's code. A ``#heading`` after
    the file, the form an observation's source takes, names the file: models
    citing ``report/benchmarking.md#Per Phase`` as evidence were refused as
    unread until their turns ran out.

    :param value: The evidence path as the model wrote it.
    :param result_directory: The result folder being interpreted.
    :param root: The workspace root that read paths are relative to.
    :param lineage: Result folders of the experiments this one follows up.
    :return: Resolved, distinct candidate files.
    :rtype: list[Path]
    """
    text = value.partition("#")[0].strip() or value.strip()
    parts = PurePosixPath(text.replace("\\", "/")).parts
    absolute = bool(parts) and (
        parts[0].startswith("/") or re.fullmatch(r"[A-Za-z]:", parts[0]) is not None
    )
    candidates = [Path(text)] if absolute else [result_directory.joinpath(*parts)]
    for directory in (result_directory, *lineage):
        code = os.path.normcase(directory.name)
        anchors = [index for index, part in enumerate(parts)
                   if os.path.normcase(part) == code]
        if anchors and anchors[-1] + 1 < len(parts):
            candidates.append(directory.joinpath(*parts[anchors[-1] + 1:]))
    if not absolute:
        candidates.append(root / text)
    resolved: list[Path] = []
    for candidate in candidates:
        try:
            path = candidate.resolve()
        except (OSError, ValueError):
            continue
        if path not in resolved:
            resolved.append(path)
    return resolved


def _result_relative(
    value: str, result_directory: Path, root: Path, lineage: Sequence[Path] = (),
) -> str:
    """Return a cited evidence path in its portable, result-relative form.

    :param value: The evidence path as the model wrote it.
    :param result_directory: The result folder it belongs to.
    :param root: The workspace root that read paths are relative to.
    :param lineage: Result folders of the experiments this one follows up; a
        file of one of them is written as ``../<code>/<path>``.
    :return: The POSIX path relative to the result folder, or the path as
        written when no candidate lies inside it or a lineage folder.
    :rtype: str
    """
    candidates = _evidence_candidates(value, result_directory, root, lineage)
    folders = [(result_directory, ""),
               *((member, f"../{member.name}/") for member in lineage)]
    # An existing file wins over a path that only lies inside a folder, so a
    # lineage citation is not taken for a missing file of this result.
    for existing in (True, False):
        for directory, prefix in folders:
            for path in candidates:
                if path.is_relative_to(directory) and (path.is_file() or not existing):
                    return prefix + path.relative_to(directory).as_posix()
    return value


def _write_agent_summary(
    report_path: str,
    specification: str | None,
    hypothesis_verdict: dict[str, Any],
    validity: dict[str, Any],
    follow_up: dict[str, Any],
    root: Path,
    incomplete: dict[str, Any] | None = None,
    restriction: str = "",
    provenance: dict[str, Any] | None = None,
    lineage: Sequence[Path] = (),
    study_id: str | None = None,
    study_directory: Path | None = None,
    beside_result: bool = True,
    observations: Sequence[dict[str, Any]] = (),
    claims: Sequence[dict[str, Any]] = (),
) -> tuple[Path, dict[str, Any]]:
    """Persist one compact, portable interpretation beside its result.

    The study keeps its own copy too (:func:`study.summary_file` reads it
    first). Copies of a study that interpret one result side by side write only
    that copy, so none of them overwrites the summary beside the result.

    :param report_path: Entry point of the interpreted result folder.
    :param specification: Exact experiment specification, when one exists.
    :param hypothesis_verdict: Recorded scientific verdict.
    :param validity: Recorded mechanical validity assessment.
    :param follow_up: Recorded finish-or-follow-up decision.
    :param root: Workspace root used to resolve model-visible evidence paths.
    :param incomplete: Refusal count and omitted parts of a record accepted
        incomplete, or ``None`` for a complete record.
    :param restriction: The harness's qualification of a measurement in this
        result, or an empty string when there is none.
    :param provenance: The model of the interpretation
        (:func:`model_client.model_provenance`), or ``None`` when unknown.
    :param lineage: Result folders of the experiments this one follows up,
        whose files the verdict may also cite.
    :param study_id: The study that interpreted it, ``None`` outside a study.
    :param study_directory: The study directory, for its own copy; ``None``
        outside a study.
    :param beside_result: Whether the summary is also written beside the result.
    :param observations: The report values the verdict quotes, as the harness
        checked them.
    :param claims: The claims the verdict rests on, as the harness checked them.
    :return: Written path (beside the result, else the study's copy) and summary object.
    :rtype: tuple[Path, dict[str, Any]]
    """
    report = Path(report_path)
    report = report.resolve() if report.is_absolute() else (root / report).resolve()
    result_directory = report.parent.parent
    try:
        experiment = yaml.safe_load(specification) if specification else None
    except yaml.YAMLError:
        experiment = None
    if not isinstance(experiment, dict):
        experiment = {}

    evidence_paths = [
        _result_relative(value, result_directory, root, lineage)
        for value in hypothesis_verdict["evidence_paths"]
    ]

    summary = {
        "agent_summary_version": _AGENT_SUMMARY_VERSION,
        "experiment_code": result_directory.name,
        "follow_up_of": experiment.get("follow_up_of"),
        "hypothesis": experiment.get("hypothesis"),
        "verdict": {
            "status": hypothesis_verdict["status"],
            "conclusion": hypothesis_verdict["conclusion"],
            "evidence_paths": evidence_paths,
        },
        "technical_validity": {
            "failed_checks": validity["failed_checks"],
            # Absent when an incomplete record left the model's validity account out.
            "scope": validity.get("scope"),
        },
        # A finish may leave the question out; the contract writes it empty then.
        "unresolved_question": follow_up.get("unresolved_question") or "",
        "study": study_id,
        "design": _design_block(experiment) if experiment else None,
        "observations": [dict(entry) for entry in observations],
        "claims": [dict(entry) for entry in claims],
    }
    # A later follow-up reads this file as settled history, so a record the
    # harness accepted incomplete has to say so here and not only in the trajectory.
    if incomplete:
        summary["incomplete_record"] = incomplete
    # The verdict is the model's and may rest on a measurement the harness could
    # not vouch for; the harness files its restriction beside it rather than
    # overruling the verdict.
    if restriction:
        summary["measurement_restriction"] = restriction
    # Which weights wrote the verdict, and which harness drove them, travel
    # with the result folder.
    if provenance:
        summary["model"] = provenance
    summary["harness_version"] = revision.HARNESS_VERSION
    text = yaml.safe_dump(summary, sort_keys=False, allow_unicode=True)
    targets = []
    if beside_result or study_directory is None:
        targets.append(result_directory / _AGENT_SUMMARY_NAME)
    if study_directory is not None:
        targets.append(study_directory / study.SUMMARIES_DIRECTORY
                       / f"{result_directory.name}.yml")
    for target in targets:
        target.parent.mkdir(parents=True, exist_ok=True)
        temporary = target.with_name(f".{target.name}.tmp")
        temporary.write_text(text, encoding="utf-8")
        temporary.replace(target)
    return targets[0], summary


def _level(value: float | str) -> float | int | str:
    """Write a whole-number level as an integer, so 4.0 cores read as 4."""
    return int(value) if isinstance(value, float) and value.is_integer() else value


def _design_block(experiment: dict[str, Any]) -> dict[str, Any]:
    """Describe what an experiment varied, for the summary.

    The levels come from the same extraction the assessor uses, so the summary
    and the assessment cannot disagree about which levels an experiment had.

    :param experiment: The archived experiment.yml.
    :return: Workload, scale factor, systems, ``discriminates``, and the levels
        of each declared factor; ``None`` for a factor whose levels cannot be read.
    :rtype: dict[str, Any]
    """
    workload = experiment.get("workload") if isinstance(experiment.get("workload"), dict) else {}
    params = workload.get("params") if isinstance(workload.get("params"), dict) else {}
    declared = experiment.get("discriminates")
    discriminates = [factor for factor in declared if isinstance(factor, str)] \
        if isinstance(declared, list) else []
    cells = tools._resource_dimensions(experiment) or []
    levels: dict[str, Any] = {}
    for factor in discriminates:
        if factor not in _DESIGN_FACTORS or (factor not in ("system", "concurrency") and not cells):
            levels[factor] = None
            continue
        values = [_level(value) for value in tools._expected_levels(factor, experiment, cells)]
        numeric = all(isinstance(value, (int, float)) for value in values)
        levels[factor] = sorted(values) if numeric else sorted(values, key=str)
    return {
        "workload": workload.get("name"),
        "scaling_factor": params.get("scaling_factor"),
        "systems": [system["name"] for system in experiment.get("systems", [])
                    if isinstance(system, dict) and isinstance(system.get("name"), str)],
        "discriminates": discriminates,
        "levels": levels,
    }


def _compatible_summary_version(value: Any) -> bool:
    """Report whether a summary of this version can be read: same major version.

    Minor versions only add optional fields, so an older or newer minor version
    still reads; a different major version does not.
    """
    if not isinstance(value, str):
        return False
    return value.split(".", 1)[0] == _AGENT_SUMMARY_VERSION.split(".", 1)[0]


def _incomplete_record_notice(incomplete: dict[str, Any]) -> str:
    """Tell the reader of the final answer which parts of its record are missing.

    :param incomplete: Refusal count and omitted parts, each with its refusal.
    :type incomplete: dict[str, Any]
    :return: One Markdown paragraph for the end of the answer.
    :rtype: str
    """
    parts = [f"`{field}` ({reason})" for field, reason in incomplete["omitted"].items()]
    parts += [f"single entries of `{field}` ({'; '.join(reasons)})"
              for field, reasons in (incomplete.get("dropped") or {}).items()]
    return (
        "**Incomplete record.** The harness accepted this interpretation after "
        f"{incomplete['rounds']} refused attempts and left out the parts that "
        f"still failed its checks: {'; '.join(parts)}. The verdict cites only evidence "
        "the model read from this result; the harness checks that, not whether "
        "the evidence supports the conclusion. No follow-up was started on the "
        "basis of this record."
    )


def _load_ancestor_summaries(
    result_directory: Path, follow_up_of: Any, study_directory: Path | None = None,
) -> list[dict[str, Any]]:
    """Load compact ancestor records by following parent experiment codes.

    :param result_directory: Directory of the result being interpreted.
    :param follow_up_of: Its parent experiment code, if any.
    :param study_directory: The study, whose own copies of the summaries win
        over the ones beside the results; ``None`` outside a study.
    :return: Valid summaries ordered from the oldest ancestor to the newest.
    :rtype: list[dict[str, Any]]
    """
    summaries: list[dict[str, Any]] = []
    seen = {result_directory.name}
    experiment_code = follow_up_of
    result_root = result_directory.parent.resolve()
    while isinstance(experiment_code, str) and experiment_code.isdigit():
        if experiment_code in seen:
            break
        seen.add(experiment_code)
        source = study.summary_file(study_directory, result_root, experiment_code)
        try:
            summary = yaml.safe_load(source.read_text(encoding="utf-8"))
        except (OSError, yaml.YAMLError):
            break
        if (
            not isinstance(summary, dict)
            or not _compatible_summary_version(summary.get("agent_summary_version"))
            or summary.get("experiment_code") != experiment_code
            or not isinstance(summary.get("verdict"), dict)
        ):
            break
        # The model and harness of an earlier verdict are provenance for
        # readers, not evidence for the next design, so the prompt does not see them.
        summaries.append({key: value for key, value in summary.items()
                          if key not in _SUMMARY_PROVENANCE})
        experiment_code = summary.get("follow_up_of")
    summaries.reverse()
    return summaries


#: The harness file that compares a follow-up's deployment with its lineage's.
_LINEAGE_FACTS_NAME = "lineage.yml"

#: Deployment facts compared across a lineage. Two experiments that agree on all
#: of them ran the same software on the same machines.
_DEPLOYMENT_FIELDS = (
    "bexhoma_version", "catalog_sha256", "nodes", "cpu_models", "kernels", "images",
)

#: Lines of ``report/connections.md`` that carry a deployment fact, by field.
_CONNECTION_FACT = re.compile(
    r"^\* (host_node|host_CPU|host_host|dockerimage): (.+?)\s*$", re.MULTILINE)
_CONNECTION_FIELDS = {
    "host_node": "nodes", "host_CPU": "cpu_models",
    "host_host": "kernels", "dockerimage": "images",
}


def _result_lineage(result_directory: Path) -> list[Path]:
    """Return the result folders of the ``follow_up_of`` chain, oldest first.

    The chain is followed through the archived ``experiment.yml`` of each
    sibling result folder, so it does not depend on an earlier interpretation
    having succeeded. It stops at a folder without a report, and at a cycle.

    :param result_directory: The result folder being interpreted.
    :return: Lineage result folders, the parent last; empty for an initial experiment.
    :rtype: list[Path]
    """
    lineage: list[Path] = []
    seen = {result_directory.name}
    current = result_directory
    while True:
        try:
            experiment = yaml.safe_load(
                (current / "experiment.yml").read_text(encoding="utf-8"))
        except (OSError, yaml.YAMLError):
            break
        parent = experiment.get("follow_up_of") if isinstance(experiment, dict) else None
        parent = str(parent) if parent is not None else ""
        if not parent.isdigit() or parent in seen:
            break
        seen.add(parent)
        current = result_directory.parent / parent
        if not (current / "report" / "index.md").is_file():
            break
        lineage.append(current)
    lineage.reverse()
    return lineage


def _lineage_entries(lineage: Sequence[Path]) -> list[dict[str, str]]:
    """Describe a lineage for a prompt: code, relation and report, oldest first.

    :param lineage: Result folders, the parent last.
    :return: One ``{experiment_code, relation, report}`` per folder.
    :rtype: list[dict[str, str]]
    """
    entries = []
    for index, directory in enumerate(lineage):
        generations = len(lineage) - index
        entries.append({
            "experiment_code": directory.name,
            "relation": "parent" if generations == 1 else f"{generations} generations back",
            "report": str(directory / "report" / "index.md"),
        })
    return entries


def _deployment_facts(result_directory: Path) -> dict[str, Any]:
    """Read what one result says about the software and machines it ran on.

    :param result_directory: A result folder.
    :return: The :data:`_DEPLOYMENT_FIELDS`, plus ``generated_at``; a field the
        folder does not record is ``None`` or an empty list.
    :rtype: dict[str, Any]
    """
    facts: dict[str, Any] = {"bexhoma_version": None, "generated_at": None}
    try:
        _, frontmatter, _ = (result_directory / "report" / "index.md").read_text(
            encoding="utf-8").split("---", 2)
        header = yaml.safe_load(frontmatter)
    except (OSError, ValueError, yaml.YAMLError):
        header = None
    if isinstance(header, dict):
        facts["bexhoma_version"] = header.get("bexhoma_version")
        facts["generated_at"] = header.get("generated_at")
    facts["catalog_sha256"] = _file_sha256(str(result_directory / "contract_catalog.yml"))
    found: dict[str, set[str]] = {field: set() for field in _CONNECTION_FIELDS.values()}
    try:
        connections = (result_directory / "report" / "connections.md").read_text(
            encoding="utf-8")
    except OSError:
        connections = ""
    for match in _CONNECTION_FACT.finditer(connections):
        found[_CONNECTION_FIELDS[match.group(1)]].add(match.group(2))
    facts.update({field: sorted(values) for field, values in found.items()})
    return facts


def _write_lineage_facts(
    target_directory: Path, result_directory: Path, lineage: Sequence[Path],
) -> Path | None:
    """Write how this result's deployment compares with each lineage member's.

    Telling whether two runs used the same images, catalog and nodes means
    comparing hashes and tags across two long reports; the harness does that
    once, and the model judges what a difference means.

    :param target_directory: Where the file goes: the phase directory.
    :param result_directory: The result folder being interpreted.
    :param lineage: Its lineage, oldest first.
    :return: The written file, or ``None`` when there is no lineage.
    :rtype: Path | None
    """
    if not lineage:
        return None
    this = _deployment_facts(result_directory)
    members = []
    for directory, entry in zip(lineage, _lineage_entries(lineage)):
        other = _deployment_facts(directory)
        differences = [
            {"field": field, "this": this[field], "earlier": other[field]}
            for field in _DEPLOYMENT_FIELDS if this[field] != other[field]
        ]
        unknown = [field for field in _DEPLOYMENT_FIELDS
                   if this[field] in (None, []) and other[field] in (None, [])]
        members.append({
            **entry,
            "generated_at": other["generated_at"],
            "deployment_identical": not differences and not unknown,
            "differences": differences,
            "unknown": unknown,
        })
    document = {
        "experiment_code": result_directory.name,
        "generated_at": this["generated_at"],
        "deployment": {field: this[field] for field in _DEPLOYMENT_FIELDS},
        "lineage": members,
    }
    target_directory.mkdir(parents=True, exist_ok=True)
    target = target_directory / _LINEAGE_FACTS_NAME
    target.write_text(yaml.safe_dump(document, sort_keys=False, allow_unicode=True),
                      encoding="utf-8")
    return target


def _submission_owed(
    events: list[tuple[str, dict[str, Any], dict[str, Any]]],
) -> bool:
    """Report whether a specification has passed validation but not been submitted.

    :param events: Tool calls made in this phase so far.
    :return: ``True`` when the most recent validation passed and nothing was
        submitted afterwards.
    :rtype: bool
    """
    for name, _, result in reversed(events):
        if name == "submit" and "code" in result:
            return False
        if name == "validate":
            return bool(result.get("valid"))
    return False


def run_baseline(
    task: str,
    model: model_client.ChatModel,
    trajectory: Trajectory,
) -> dict[str, Any]:
    """Answer the question from the bare model, with no contract, handbook, or tools.

    This is the other end of the ablation the ``--method`` switch begins. The
    full pipeline reads a catalog, consults a handbook, runs a benchmark and
    interprets it; this asks the model the question directly and records the
    answer in the same trajectory format, so the two answers can be compared.

    :param task: The question to answer, verbatim.
    :param model: The chat model to drive.
    :param trajectory: Event log for this run.
    :return: ``{"summary", "turns", "phase_complete"}``.
    :rtype: dict[str, Any]
    """
    messages = prompts.baseline_messages(task)
    trajectory.record("meta", phase="baseline", model=model.model,
                      model_provenance=model_client.model_provenance(
                          model.model, model.base_url),
                      harness=revision.harness_revision(),
                      params={"base_url": model.base_url,
                              "temperature": model.temperature,
                              "max_tokens": model.max_tokens,
                              "extra_body": model.extra_body},
                      catalog_sha256=None, environment_sha256=None,
                      environment_present=False, method_sha256=None,
                      method_present=False, budgets={})
    trajectory.record("task", text=task)

    answer = ""
    turn = 0
    stalls = 0
    while turn < _BASELINE_MAX_TURNS:
        turn += 1
        _progress("waiting for the model", "baseline", turn)
        quiet = stalls > 0
        reply = _reply(model, messages, None, quiet)
        trajectory.record("assistant", turn=turn, text=reply.text,
                          reasoning=reply.reasoning, tool_calls=[],
                          usage=reply.usage, finish_reason=reply.finish_reason,
                          generation_budget=reply.generation_budget,
                          response_model=reply.response_model,
                          **({"thinking_disabled": True} if quiet else {}),
                          stage="baseline")
        messages.append(reply.message)
        if reply.text.strip():
            answer = reply.text
            break
        # An empty turn that is only hidden reasoning is not the answer; nudge
        # the model to write one, the way the tool-calling loop does, but a few
        # times at most because each stalled turn costs a full generation.
        cut_off = reply.finish_reason == model_client.REPETITION_FINISH_REASON
        if (reply.reasoning.strip() or cut_off) and stalls < _MAX_CONSECUTIVE_STALLS:
            stalls += 1
            messages[-1].setdefault("content", "")
            notice, account = _stall_notice(reply, _BASELINE_REPEATING_NOTICE,
                                            _BASELINE_STALLED_NOTICE)
            messages.append({"role": "user", "content": notice})
            _progress(f"{account}; asking it to answer "
                      f"(nudge {stalls} of {_MAX_CONSECUTIVE_STALLS})", "baseline", turn)
            trajectory.record("turn_stalled", turn=turn, consecutive=stalls,
                              finish_reason=reply.finish_reason,
                              generation_budget=reply.generation_budget,
                              completion_tokens=reply.usage.get("completion_tokens"),
                              stage="baseline")
            continue
        break

    return _outcome(trajectory, summary=answer, turns=turn,
                    phase_complete=bool(answer.strip()))


def run_design(
    task: str,
    workspace: tools.Workspace,
    model: model_client.ChatModel,
    trajectory: Trajectory,
    catalog_path: str,
    catalog_sha256: str,
    environment_path: str | None,
    method_path: str | None = None,
    attempts: int = _DEFAULT_ATTEMPTS,
    followups: int = _DEFAULT_FOLLOWUPS,
    dry_run: bool = False,
) -> dict[str, Any]:
    """Turn a question into a validated experiment and hand it to the cluster.

    :param task: The question to answer, verbatim.
    :param workspace: Filesystem scope and tool implementations.
    :param model: The chat model to drive.
    :param trajectory: Event log for this run.
    :param catalog_path: Path the agent is told to read the catalog from.
    :param catalog_sha256: Digest of that catalog, recorded for provenance.
    :param environment_path: Path to the environment descriptor, or ``None``.
    :param method_path: Path to the handbook, or ``None`` when this
        deployment configures none.
    :param attempts: How many validate calls the agent may make.
    :param followups: How many follow-up experiments it is told it will get.
    :param dry_run: Withhold the submission tool so nothing reaches the cluster.
    :return: ``{"validated_path", "code", "summary", "attempts_used", "turns"}``.
    :rtype: dict[str, Any]
    """
    messages = prompts.design_messages(
        task=task, catalog_path=catalog_path, environment_path=environment_path,
        method_path=method_path, inbox=workspace.inbox.name, attempts=attempts,
        followups=followups, dry_run=dry_run)
    trajectory.record("meta", phase="design", model=model.model,
                      model_provenance=model_client.model_provenance(
                          model.model, model.base_url),
                      harness=revision.harness_revision(),
                      params={"base_url": model.base_url,
                              "temperature": model.temperature,
                              "max_tokens": model.max_tokens,
                              "extra_body": model.extra_body},
                      catalog_sha256=catalog_sha256,
                      environment_sha256=_file_sha256(environment_path),
                      environment_present=environment_path is not None,
                      method_sha256=_file_sha256(method_path),
                      method_present=method_path is not None,
                      budgets={"validate_attempts": attempts, "followups": followups})
    trajectory.record("task", text=task)

    design_tools = (
        tools.without_submit(tools.DESIGN_TOOLS) if dry_run else tools.DESIGN_TOOLS
    )
    gate = _DesignSpaceGate(workspace, environment_path, method_path)

    def handler(name: str, arguments: dict[str, Any]) -> dict[str, Any]:
        if name == "read_file":
            return gate.read_file(arguments)
        if name == "write_file" and (missing := gate.missing()):
            return {
                "kind": "contracts_unread",
                "error": "read every contract you were pointed at before authoring",
                "missing": missing,
            }
        return workspace.call(name, arguments)

    summary, turns, events = _converse(
        messages, model, workspace, trajectory, design_tools,
        max_turns=_TURNS_PER_ATTEMPT * attempts + _CLOSING_TURNS,
        limited_tool="validate", limit=attempts,
        done_when=lambda name, result: name == "submit" and "code" in result,
        handover_pending=None if dry_run else _submission_owed,
        # A dry run never submits, so a submission still owed is simply a last
        # validation that passed.
        ended_on_pass=_submission_owed if dry_run else None,
        tool_handler=handler)

    validated = [args["path"] for name, args, result in events
                 if name == "validate" and result.get("valid")]
    submissions = [result for name, _, result in events
                   if name == "submit" and "code" in result]
    # The phase is complete once its real work is done: an experiment reached
    # the cluster, or -- for a dry run -- a specification passed validation. The
    # closing prose the model is asked for afterwards is a courtesy for the
    # reader, not the deliverable, so its absence does not make the phase fail.
    phase_complete = bool(submissions) or (dry_run and bool(validated))
    return _outcome(trajectory,
                    validated_path=validated[-1] if validated else None,
                    code=submissions[-1]["code"] if submissions else None,
                    submitted_spec=submissions[-1].get("spec") if submissions else None,
                    followups_remaining=followups,
                    summary=summary,
                    phase_complete=phase_complete,
                    attempts_used=sum(1 for name, _, _ in events if name == "validate"),
                    turns=turns)


#: The handbook chapter that routes a question to the others. Requiring this one
#: keeps a single chapter read from standing in for having consulted the
#: handbook at all.
_HANDBOOK_ENTRY_SECTION = "## Navigation"


def _is_handbook_entry(section: str | None) -> bool:
    """Report whether a read covers the handbook's routing chapter.

    A whole-file read (no section) covers it by definition; a section read does
    so only when it names that chapter, in either the bare or the hashed form
    ``read_file`` accepts.

    :param section: The ``section`` argument as the model emitted it, if any.
    :return: True when this read shows the agent the routing chapter.
    :rtype: bool
    """
    if section is None:
        return True
    wanted = _HANDBOOK_ENTRY_SECTION.lstrip("#").strip().casefold()
    return section.strip().lstrip("#").strip().casefold() == wanted


class _DesignSpaceGate:
    """Track whether one fresh context has consulted the whole design space yet.

    Initial design and both follow-up contexts must read the catalog and the
    environment before acting on either. Holding the tracking here writes that
    rule once, so it cannot drift between design, follow-up selection, and
    follow-up authoring.

    The handbook is longer than a whole-file read allows, so it is consulted one
    chapter at a time. Any single chapter would otherwise satisfy this gate while
    leaving the agent ignorant of the rest, so the chapter that routes to the
    others is the one required here.

    :ivar required: Authoritative files this context has to read before acting.
    """

    def __init__(
        self, workspace: tools.Workspace, environment_path: str | None,
        method_path: str | None = None,
    ) -> None:
        self._workspace = workspace
        self.required = {Path(workspace.catalog_path).resolve()}
        if environment_path:
            self.required.add((workspace.root / environment_path).resolve())
        self._handbook: Path | None = None
        if method_path:
            self._handbook = (workspace.root / method_path).resolve()
            self.required.add(self._handbook)
        self._seen: set[Path] = set()

    def read_file(self, arguments: dict[str, Any]) -> dict[str, Any]:
        """Serve one read, remembering it only when content came back.

        :param arguments: Tool arguments as the model emitted them.
        :return: The read result, unchanged.
        :rtype: dict[str, Any]
        """
        result = self._workspace.call("read_file", arguments)
        if "text" not in result:
            return result
        source = (self._workspace.root / arguments["path"]).resolve()
        if source == self._handbook and not _is_handbook_entry(arguments.get("section")):
            return result
        self._seen.add(source)
        return result

    def missing(self) -> list[str]:
        """Return the required files this context has not read yet.

        :return: Sorted paths, empty once the design space has been consulted.
            The handbook names the chapter that satisfies it, since reading any
            other chapter leaves it outstanding.
        :rtype: list[str]
        """
        return sorted(
            f"{path} (read its {_HANDBOOK_ENTRY_SECTION} section first)"
            if path == self._handbook else str(path)
            for path in self.required - self._seen
        )


#: What the interpretation records when the report holds no comparison tables to
#: assess, either because no benchmarking page exists or because its benchmarker
#: does not produce per-query tables.
_QUALITY_NOT_APPLICABLE = {
    "query_coverage": "not_applicable",
    "whole_workload_throughput": "not_applicable",
    "suspect_repetitions": [],
}

_EMPTY_RESULT_CLAIMS: dict[str, list[Any]] = {
    "ordered_sweeps": [], "categorical_comparisons": [],
}


def _checkable_result_claims(characterization: dict[str, Any]) -> dict[str, Any]:
    """Project assessor detail onto the conclusion the model must commit to.

    Only the claim is asked for, never the measurements behind it. The harness
    already holds those and files them with the record, so making the model
    retype them would buy nothing and cost a repair round per slipped digit.
    """
    # A claim built from complete phases only keeps that scope and its
    # completion counts: the means alone would read as the whole result.
    def scoped(result: dict[str, Any], claim: dict[str, Any]) -> dict[str, Any]:
        if "scope" in result:
            claim["scope"] = result["scope"]
            claim["completion_by_level"] = result.get("completion_by_level", {})
        return claim

    ordered = [
        scoped(result, {
            "id": result.get("id"),
            "factor": result["factor"],
            "context": result["context"],
            "metric": result["metric"],
            "shape": result["shape"],
            "turning_level": result["turning_level"],
        })
        for result in characterization.get("ordered_sweeps", [])
    ]
    categorical = [
        scoped(result, {
            "id": result.get("id"),
            "factor": result["factor"],
            "context": result["context"],
            "metric": result["metric"],
            "ranking": result["ranking"],
        })
        for result in characterization.get("categorical_comparisons", [])
    ]
    claims: dict[str, Any] = {
        "ordered_sweeps": ordered, "categorical_comparisons": categorical,
    }
    if characterization.get("withheld_claims"):
        claims["withheld_claims"] = characterization["withheld_claims"]
    return claims


def _level_key(level: Any) -> str:
    """Return a level name without case and punctuation, to match spellings of it."""
    return re.sub(r"[^0-9a-z]", "", str(level).casefold())


def _claim_refusal(error: str, kind: str = "invalid_claims", **extra: Any) -> dict[str, Any]:
    """Return a refusal of the claims section."""
    return {"kind": kind, "error": error, **extra}


def _structure_error(
    field: str, kind: str, claim: dict[str, Any], cells: list[dict[str, Any]],
    discriminates: list[str],
) -> dict[str, Any] | None:
    """Refuse a claim whose observations do not have the shape its kind needs.

    Every observation of this result carries the factor levels of its phase
    (``setup``). Observations are grouped by metric and by the levels of the
    factors the claim holds fixed, so a claim may span several of those
    contexts, but each context has to show what the kind says:

    - comparison: each context has at least two levels of its factor;
    - trend: one level of every other unordered factor (one system), and each
      context at least two levels of its factor -- a change of the difference
      between systems is an interaction;
    - interaction: some context has at least two levels of ``by``, each with
      at least two levels of the factor.

    :return: The refusal, or ``None`` when the observations fit.
    """
    factor, by = claim["factor"], claim.get("by")
    held = [name for name in discriminates if name not in (factor, by)]
    if kind == "trend":
        mixed = [name for name in held if name in tools._CATEGORICAL_FACTORS
                 and len({cell["setup"].get(name) for cell in cells}) > 1]
        if mixed:
            return {"kind": "claim_structure", "error": (
                f"{field} is a trend of {factor} but its observations span several "
                f"levels of {', '.join(mixed)}; a trend is about one of them, so file one "
                "trend per level, or an interaction when the claim is about how their "
                f"difference changes along {factor}")}
    contexts: dict[tuple[Any, ...], list[dict[str, Any]]] = {}
    for cell in cells:
        key = (cell["metric"], *(cell["setup"].get(name) for name in held))
        contexts.setdefault(key, []).append(cell)
    if kind in ("comparison", "trend"):
        lone = sorted(
            cell["id"] for members in contexts.values()
            if len({member["setup"].get(factor) for member in members}) < 2
            for cell in members)
        if lone:
            return {"kind": "claim_structure", "error": (
                f"{field} is a {kind} of {factor}, but {', '.join(lone)} has no "
                f"observation of the same metric at another level of {factor} with "
                f"{', '.join(held) or 'nothing else'} held fixed")}
        return None
    for members in contexts.values():
        levels: dict[Any, set[Any]] = {}
        for member in members:
            levels.setdefault(member["setup"].get(by), set()).add(member["setup"].get(factor))
        if sum(len(values) >= 2 for values in levels.values()) >= 2:
            return None
    return {"kind": "claim_structure", "error": (
        f"{field} is an interaction of {factor} by {by}: it needs observations of one "
        f"metric at two levels of {factor} for each of at least two levels of {by}, "
        f"with {', '.join(held) or 'nothing else'} held fixed")}


def _number_assessor_claims(characterization: Any) -> None:
    """Give every claim of the assessor an id a recorded claim can refer to.

    ``a1``, ``a2``, ... in the order the assessment lists them, ordered sweeps
    first; the assessment is deterministic, so a second run gives the same ids.

    :param characterization: The assessment's ``result_characterization``,
        changed in place; anything else is left alone.
    """
    if not isinstance(characterization, dict):
        return
    number = 0
    for key in ("ordered_sweeps", "categorical_comparisons"):
        numbered = []
        for claim in characterization.get(key) or []:
            number += 1
            numbered.append({"id": f"a{number}", **claim})
        characterization[key] = numbered


def _withheld_rate_notice(assessment: dict[str, Any] | None) -> str:
    """Qualify the answer whenever the assessor cannot vouch for a summed rate.

    Written by the harness rather than the model, so it stands even when the
    model's record was accepted incomplete or its prose repeats the sum. It
    follows the aggregation check itself rather than the claims withheld on it,
    because a comparison too incomplete to build is still one the model can
    rebuild in prose from the same sums.

    :param assessment: The full comparison-quality assessment, if one ran.
    :type assessment: dict[str, Any] | None
    :return: One Markdown paragraph, or an empty string when every summed rate
        passed its check.
    :rtype: str
    """
    if not assessment:
        return ""
    aggregation = assessment.get("rate_aggregation", {})
    discrepant = [
        entry for entry in aggregation.get("phases", []) if entry["material_discrepancy"]
    ]
    # An excluded round's sum enters no comparison, and a round that could not be
    # checked is no evidence against the others; it is disclosed as excluded.
    excluded = set(
        assessment.get("result_characterization", {}).get("excluded_phases", []))
    unchecked = [
        entry for entry in aggregation.get("unchecked_phases", [])
        if entry["phase"] not in excluded
    ]
    if not discrepant and not unchecked:
        return ""
    reasons = []
    if discrepant:
        largest = max(discrepant, key=lambda entry: entry["excess"])
        reasons.append(
            f"in {len(discrepant)} phase(s) the pods ran for different lengths of "
            f"time, and the summed rate exceeds its common-duration approximation "
            f"by up to {largest['excess']:.0%} ({largest['phase']}: "
            f"{largest['summed_rate']:,.0f} summed against about "
            f"{largest['common_duration_rate_approximation']:,.0f})"
        )
    if unchecked:
        reasons.append(f"{len(unchecked)} phase(s) could not be checked")
    return (
        "**Throughput claims withheld by the harness.** Each phase's "
        f"`{aggregation['metric']}` adds up its pods' own rates, which is the rate "
        "over the whole round only when every pod ran for the same time. Here "
        f"{'; '.join(reasons)}. The "
        "reported sums therefore cannot support the requested throughput shape or "
        "comparison, and the approximation is a check, not a corrected figure. "
        "This does not mean the experiment failed; its other measurements are "
        "unaffected."
    )


def _is_one_of(value: Any, allowed: set[str]) -> bool:
    """Report whether a value the model sent is one of a closed set of words.

    Testing membership directly raises for an object or a list, which are
    unhashable. Nex-N2.5-mini sent each question's validity as an object, and
    the resulting TypeError ended the whole phase instead of refusing the record.

    :param value: The value as the model sent it.
    :param allowed: The words it must be one of.
    :return: ``True`` when the value is one of them.
    :rtype: bool
    """
    return isinstance(value, str) and value in allowed


class _InterpretationGate:
    """Require validity-first reads and trace every cited evidence path."""

    def __init__(
        self,
        workspace: tools.Workspace,
        report_path: str,
        result_contract_path: str,
        method_path: str | None = None,
        specification: str | None = None,
        lineage: Sequence[Path] = (),
    ) -> None:
        self._workspace = workspace
        self.report = self._resolve(report_path)
        self.result_directory = self.report.parent.parent
        self.lineage = list(lineage)
        self.result_contract = self._resolve(result_contract_path)
        self.benchmarking = self.report.parent / "benchmarking.md"
        self.failed_checks = _report_failed_checks(self.report)
        self._read_paths: set[Path] = set()
        self._validity_read = False
        self.comparison_quality: dict[str, Any] | None = None
        self._failed_repairs = 0
        self.accepted_after_failed_repairs: dict[str, Any] | None = None
        #: The questions that passed one by one in a record accepted incomplete;
        #: ``None`` when the questions were filed as sent.
        self.kept_questions: list[dict[str, Any]] | None = None
        self.result_claims: dict[str, Any] | None = None
        self.validity_scope: dict[str, Any] | None = None
        #: The observations of the last record whose observations passed, in
        #: the form the summary files them; ``None`` until one has.
        self.observations: list[dict[str, Any]] | None = None
        #: The claims of the last record whose claims passed, as filed.
        self.claims: list[dict[str, Any]] | None = None
        #: Specification, resource cells and concurrency per phase, read once.
        self._setup_inputs: tuple[Any, Any, dict[str, float]] | None = None
        self._specification = specification
        #: The handbook as the prompts name it, which refusals repeat.
        self._method_named = method_path
        self.method = self._resolve(method_path) if method_path else None
        self.required_method_sections = _present_method_sections(self.method)
        self._method_sections_read: set[str] = set()

    def _resolve(self, path: str) -> Path:
        """Resolve one model-visible path against the workspace root."""
        source = Path(path)
        return source.resolve() if source.is_absolute() else (
            self._workspace.root / source
        ).resolve()

    def read_file(self, arguments: dict[str, Any]) -> dict[str, Any]:
        """Serve and record one successful evidence read."""
        result = self._workspace.call("read_file", arguments)
        if "text" not in result:
            return result
        # A read served from another path than the one asked for (the
        # handbook by its file name) counts as a read of the file served.
        source = self._resolve(result.get("read_as") or arguments["path"])
        self._read_paths.add(source)
        if source == self.method and result.get("section"):
            self._method_sections_read.add(str(result["section"]).strip())
        section = str(result.get("section", "")).lstrip("# ").strip().casefold()
        if source == self.report and (not result.get("section") or section == "tests"):
            self._validity_read = True
            result["overall_status_failed"] = self.failed_checks
        return result

    def _cited(self, path: str) -> Path | None:
        """Return the read file a cited evidence path names, or ``None``."""
        return next((
            candidate for candidate in _evidence_candidates(
                path, self.result_directory, self._workspace.root, self.lineage)
            if candidate in self._read_paths
        ), None)

    def _in_results(self, source: Path) -> bool:
        """Report whether a read file belongs to this result or its lineage."""
        return any(source.is_relative_to(directory)
                   for directory in (self.result_directory, *self.lineage))

    def _uncited_codes(self, texts: Sequence[str], paths: Sequence[str]) -> list[str]:
        """Return lineage codes named in the texts without a cited file of theirs.

        A statement about an earlier experiment rests on that experiment's
        report, so naming its code obliges citing something read from it.
        """
        cited = [source for source in (self._cited(path) for path in paths) if source]
        return [
            member.name for member in self.lineage
            if any(re.search(rf"\b{re.escape(member.name)}\b", text) for text in texts)
            and not any(source.is_relative_to(member) for source in cited)
        ]

    @staticmethod
    def _uncited_codes_error(field: str, codes: list[str]) -> dict[str, Any]:
        """Refuse a statement that names an earlier experiment it does not cite."""
        return {
            "kind": "lineage_code_uncited",
            "error": (
                f"{field} names experiment {', '.join(codes)}; cite a file you read "
                "from each experiment it names, as ../<code>/report/<file>"
            ),
            "codes": codes,
        }

    def _unread(self, paths: Any) -> list[str] | None:
        """Return unread paths, or ``None`` when the path list is malformed."""
        if (
            not isinstance(paths, list) or not paths
            or any(not isinstance(path, str) or not path.strip() for path in paths)
        ):
            return None
        return sorted(path for path in paths if self._cited(path) is None)

    def _unread_error(self, error: str, unread: list[str]) -> dict[str, Any]:
        """Refuse unread evidence, naming what was read so it can be cited.

        Echoing back only the refused strings left a model that had read the
        files unable to see what differed; it spent a whole turn's budget
        guessing. Listing the reads gives it paths it can copy.
        """
        def citable(path: Path) -> str:
            if path.is_relative_to(self.result_directory):
                return path.relative_to(self.result_directory).as_posix()
            for member in self.lineage:
                if path.is_relative_to(member):
                    return f"../{member.name}/{path.relative_to(member).as_posix()}"
            return str(path)

        read = sorted(citable(path) for path in self._read_paths)
        return {
            "kind": "unread_evidence",
            "error": error,
            "unread": unread,
            "read": read,
            "hint": "cite paths relative to the result folder, e.g. report/index.md",
        }

    def assess_comparison_quality(self, arguments: dict[str, Any]) -> dict[str, Any]:
        """Run and retain the deterministic comparison-quality assessment."""
        source = self._resolve(str(arguments.get("path", "")))
        if source != self.benchmarking:
            return {
                "kind": "wrong_benchmarking_page",
                "error": "assess the benchmarking.md page beside the report index",
                "expected": str(self.benchmarking),
            }
        result = self._workspace.assess_comparison_quality(
            arguments["path"], self._specification
        )
        if "error" not in result:
            _number_assessor_claims(result.get("result_characterization"))
            self.comparison_quality = result
            self.result_claims = _checkable_result_claims(
                result.get("result_characterization", {})
            )
            self.validity_scope = result.get("validity_scope")
            if (
                not isinstance(self.validity_scope, dict)
                or self.validity_scope.get("failed_checks") != self.failed_checks
            ):
                self.validity_scope = {
                    "affected_phases": [],
                    "performance_metrics_affected": bool(self.failed_checks),
                }
            self._read_paths.add(source)
            return result
        # A benchmarker whose report carries neither per-phase nor per-query
        # comparison tables leaves nothing to assess. Treating that as an unmet
        # precondition would make its record unreachable, so it counts as assessed.
        if result.get("kind") == "no_comparison_tables":
            self.comparison_quality = dict(_QUALITY_NOT_APPLICABLE)
            self.result_claims = dict(_EMPTY_RESULT_CLAIMS)
            self._read_paths.add(source)
            return {**_QUALITY_NOT_APPLICABLE, "reason": result["error"]}
        return result

    def _prerequisites_error(self) -> dict[str, Any] | None:
        """Refuse a record before its prerequisites, naming all that are missing.

        The reads of the report, its validity checks and the contract, the
        required handbook chapters, and the comparison-quality assessment are
        each a precondition. Naming only the first one missing cost a refused
        record and a turn per precondition; the list names them all, one read
        each, and the conversation grants turns for them (``missing``).

        :return: The refusal, or ``None`` when every prerequisite is met. Its
            kind is that of the one kind of prerequisite missing, or
            ``prerequisites_missing`` when several are.
        :rtype: dict[str, Any] | None
        """
        groups: list[tuple[str, str, list[str]]] = []
        missing_reads = []
        if self.report not in self._read_paths:
            missing_reads.append(str(self.report))
        if self.result_contract not in self._read_paths:
            missing_reads.append(str(self.result_contract))
        if not self._validity_read:
            missing_reads.append(f"{self.report} — whole file or Tests section")
        if missing_reads:
            groups.append(("inputs_unread",
                           "read the report, validity checks, and result contract",
                           missing_reads))
        unread_chapters = [
            section for section in self.required_method_sections
            if section not in self._method_sections_read
        ]
        if unread_chapters:
            groups.append(("handbook_unread", "read the required handbook chapters",
                           [f"{self._method_named} — {section}"
                            for section in unread_chapters]))
        # The assessment still has to have been run -- the verdict is meant to be
        # formed against it -- but the model is no longer asked to retype what it
        # said. The harness holds those values and files them with the record.
        # The harness runs it before the first turn, so it is missing only when
        # that run failed.
        if self.benchmarking.is_file() and self.comparison_quality is None:
            groups.append(("quality_not_assessed",
                           "run assess_comparison_quality on benchmarking.md",
                           [str(self.benchmarking)]))
        if not groups:
            return None
        return {
            "kind": groups[0][0] if len(groups) == 1 else "prerequisites_missing",
            "error": "before recording a verdict, "
                     + "; ".join(step for _, step, _ in groups),
            "missing": [item for _, _, items in groups for item in items],
        }

    def _evidence_error(self, arguments: dict[str, Any]) -> dict[str, Any] | None:
        """Refuse a record whose verdict does not cite read evidence from this result.

        These rules are never waived. The reads, the assessment and the verdict's
        own cited evidence are what make the record a verdict about this result
        at all; everything else in it can be left out, but not these. They
        establish that the cited files were read, not that their contents
        support the conclusion.

        :param arguments: The record the model offered.
        :type arguments: dict[str, Any]
        :return: The refusal, or ``None`` when the verdict cites only evidence
            read from this result.
        :rtype: dict[str, Any] | None
        """
        # A call that carries nothing is a transport or generation failure, not a
        # disagreement about content. Saying which field is missing would send the
        # model hunting for a mistake it did not make, so name the real problem.
        if not arguments:
            return {
                "kind": "no_arguments",
                "error": (
                    "record_interpretation arrived with no arguments; send the "
                    "whole record as one object in a single call"
                )
            }
        if (refusal := self._prerequisites_error()) is not None:
            return refusal
        if self.failed_checks is None:
            return {"kind": "report_status_missing",
                    "error": "report frontmatter has no valid overall_status.failed count"}

        hypothesis_verdict = arguments.get("hypothesis_verdict")
        verdict_statuses = {"supported", "refuted", "inconclusive", "invalid"}
        if (
            not isinstance(hypothesis_verdict, dict)
            or not _is_one_of(hypothesis_verdict.get("status"), verdict_statuses)
            or not isinstance(hypothesis_verdict.get("conclusion"), str)
            or not hypothesis_verdict["conclusion"].strip()
        ):
            return {
                "kind": "invalid_verdict",
                "error": (
                    "hypothesis_verdict needs a status that is one of "
                    f"{', '.join(sorted(verdict_statuses))}, and a non-empty "
                    "conclusion"
                )
            }
        verdict_paths = hypothesis_verdict.get("evidence_paths")
        unread_verdict = self._unread(verdict_paths)
        if unread_verdict is None:
            return {"kind": "invalid_verdict",
                    "error": "hypothesis_verdict needs non-empty evidence_paths"}
        if unread_verdict:
            return self._unread_error(
                "hypothesis_verdict cites unread evidence", unread_verdict)
        outside_result = [
            path for path in verdict_paths if not self._in_results(self._cited(path))
        ]
        if outside_result:
            return {
                "kind": "evidence_outside_result",
                "error": (
                    "hypothesis_verdict evidence must be inside this result folder"
                    + (" or a result folder of its lineage" if self.lineage else "")
                ),
                "outside": outside_result,
            }
        if not any(self._cited(path).is_relative_to(self.result_directory)
                   for path in verdict_paths):
            return {
                "kind": "no_evidence_from_this_result",
                "error": "hypothesis_verdict must cite at least one file of this result folder",
            }
        uncited = self._uncited_codes([hypothesis_verdict["conclusion"]], verdict_paths)
        if uncited:
            return self._uncited_codes_error("hypothesis_verdict.conclusion", uncited)
        return None

    @staticmethod
    def _disputes_error(arguments: dict[str, Any]) -> dict[str, Any] | None:
        """Check the optional disputes of computed claims."""
        disputes = arguments.get("disputes", [])
        if not isinstance(disputes, list):
            return {"kind": "invalid_disputes",
                    "error": "disputes must be a list of {claim, reason} objects"}
        for dispute in disputes:
            if (
                not isinstance(dispute, dict)
                or not isinstance(dispute.get("claim"), str)
                or not dispute["claim"].strip()
                or not isinstance(dispute.get("reason"), str)
                or not dispute["reason"].strip()
            ):
                return {
                    "kind": "invalid_disputes",
                    "error": "every dispute needs a non-empty claim and reason",
                }
        return None

    def _validity_error(self, arguments: dict[str, Any]) -> dict[str, Any] | None:
        """Check the model's account of what the failed validity checks affect."""
        validity = arguments.get("validity")
        if not isinstance(validity, dict):
            return {"kind": "invalid_validity", "error": "validity must be an object"}
        # How many checks failed, which phases they scope and whether they touch
        # the performance metrics are all read off the report by the harness; the
        # scope sentence is the model's own account of what that means here.
        if not isinstance(validity.get("scope"), str):
            return {"kind": "invalid_validity", "error": "validity.scope must be text"}
        if self.failed_checks > 0 and not validity["scope"].strip():
            return {"kind": "invalid_validity",
                    "error": "failed validity checks require a scope explanation"}
        unread_validity = self._unread(validity.get("evidence_paths"))
        if unread_validity is None:
            return {"kind": "invalid_validity",
                    "error": "validity.evidence_paths must be a non-empty path list"}
        if unread_validity:
            return self._unread_error("validity cites unread evidence", unread_validity)
        if self.report not in {
            self._cited(path) for path in validity["evidence_paths"]
        }:
            return {"kind": "invalid_validity",
                    "error": "validity evidence must cite the report index"}
        # Claims built from complete phases only leave the failed phases out of
        # every mean; a record that carries them must say which phases those are.
        characterization = (self.comparison_quality or {}).get("result_characterization", {})
        if characterization.get("scope") == "complete_phases_only" and (
            characterization.get("ordered_sweeps") or characterization.get("categorical_comparisons")
        ):
            unnamed = [
                entry["phase"] for entry in characterization.get("incomplete_phases", [])
                if entry["phase"] not in validity["scope"]
            ]
            if unnamed:
                return {
                    "kind": "incomplete_phase_unnamed",
                    "error": (
                        "the assessed claims cover complete phases only; name every "
                        "incomplete phase in validity.scope, exactly as written"
                    ),
                    "missing": unnamed,
                }
        return None

    def _questions_error(self, arguments: dict[str, Any]) -> dict[str, Any] | None:
        """Check the assessment of each explicit question in the request."""
        questions = arguments.get("questions")
        if not isinstance(questions, list) or not questions:
            return {"kind": "invalid_questions", "error": "questions must be a non-empty list"}
        for index, question in enumerate(questions):
            if (error := self._question_error(index, question)) is not None:
                return error
        return None

    def _question_error(self, index: int, question: Any) -> dict[str, Any] | None:
        """Check one question's assessment; ``None`` when it passes."""
        statuses = {"settled", "partial", "unresolved"}
        validity_states = {"supported", "limited", "invalid"}
        text_fields = {"question", "status", "conclusion", "evidence", "missing"}
        if not isinstance(question, dict):
            return {"kind": "invalid_questions",
                    "error": f"questions[{index}] must be an object"}
        # A refusal that only said "valid states" left the model guessing
        # which field was wrong, so each names the field and its words.
        for field, allowed in (("status", statuses), ("validity", validity_states)):
            if not _is_one_of(question.get(field), allowed):
                return {"kind": "invalid_questions", "error": (
                    f"questions[{index}].{field} must be one word: "
                    f"{', '.join(sorted(allowed))}"
                )}
        not_text = sorted(
            field for field in text_fields if not isinstance(question.get(field), str)
        )
        if not_text:
            return {"kind": "invalid_questions",
                    "error": f"questions[{index}] needs text in: {', '.join(not_text)}"}
        unread_evidence = self._unread(question.get("evidence_paths"))
        if unread_evidence is None:
            return {"kind": "invalid_questions",
                    "error": "every question needs non-empty evidence_paths"}
        if unread_evidence:
            return self._unread_error("question cites unread evidence", unread_evidence)
        uncited = self._uncited_codes(
            [question["conclusion"], question["evidence"]], question["evidence_paths"])
        if uncited:
            return self._uncited_codes_error(f"questions[{index}]", uncited)
        if question["status"] == "settled" and question["missing"].strip():
            return {"kind": "invalid_questions",
                    "error": "a settled question cannot list missing evidence; "
                    "use partial or unresolved"}
        if question["status"] == "settled" and question["validity"] != "supported":
            return {"kind": "invalid_questions",
                    "error": "a settled question requires supported evidence"}
        if question["status"] != "settled" and not question["missing"].strip():
            return {"kind": "invalid_questions",
                    "error": "a partial or unresolved question must name missing evidence"}
        return None

    def _observations_error(self, arguments: dict[str, Any]) -> dict[str, Any] | None:
        """Check every quoted value against the report cell it names.

        On success the observations are kept in the form the summary files
        them: the experiment the page belongs to, the page relative to that
        experiment's folder, and the unit the column name carries.
        """
        self.observations = None
        entries = arguments.get("observations")
        if not isinstance(entries, list):
            return {"kind": "invalid_observations",
                    "error": "observations must be a list of {id, metric, condition, value, source}"}
        verdict = arguments.get("hypothesis_verdict") or {}
        if not entries and verdict.get("status") != "invalid":
            return {"kind": "invalid_observations",
                    "error": "observations may be empty only when the verdict is invalid; "
                             "quote at least one report value the verdict rests on"}
        if len(entries) > observations.MAX_OBSERVATIONS:
            return {"kind": "invalid_observations",
                    "error": f"at most {observations.MAX_OBSERVATIONS} observations; "
                             "keep those the verdict and questions rest on"}
        kept: list[dict[str, Any]] = []
        seen: set[str] = set()
        for index, entry in enumerate(entries):
            if (error := self._observation_error(index, entry, seen, kept)) is not None:
                return error
        self.observations = kept
        return None

    def _observation_error(self, index: int, entry: Any, seen: set[str],
                           kept: list[dict[str, Any]]) -> dict[str, Any] | None:
        """Check one quoted value against its report cell, filing it in ``kept`` when it passes.

        :param seen: Ids used by earlier observations; this one's is added.
        :return: The refusal, or ``None`` when the value was filed.
        """
        field = f"observations[{index}]"
        if not isinstance(entry, dict):
            return {"kind": "invalid_observations", "error": f"{field} must be an object"}
        identifier, metric = entry.get("id"), entry.get("metric")
        condition, value = entry.get("condition", {}), entry.get("value")
        if not isinstance(identifier, str) or not identifier.strip() or identifier in seen:
            return {"kind": "invalid_observations",
                    "error": f"{field}.id must be a non-empty id used once, e.g. o{index + 1}"}
        seen.add(identifier)
        if not isinstance(metric, str) or not metric.strip():
            return {"kind": "invalid_observations",
                    "error": f"{field}.metric must name a column of the table"}
        if not isinstance(condition, dict) or any(
                isinstance(item, (dict, list)) or item is None
                for item in condition.values()):
            return {"kind": "invalid_observations",
                    "error": f"{field}.condition must map column names to single values"}
        if isinstance(value, bool) or not isinstance(value, (int, float)) \
                or not math.isfinite(value):
            return {"kind": "invalid_observations",
                    "error": f"{field}.value must be a number"}
        source = entry.get("source")
        parts = observations.split_source(source) if isinstance(source, str) else None
        if parts is None:
            return {"kind": "invalid_observations",
                    "error": f"{field}.source must be <file>#<heading>, "
                             "e.g. report/benchmarking.md#Per Phase"}
        path, heading = parts
        page = self._cited(path)
        if page is None:
            return self._unread_error(f"{field} cites an unread page", [path])
        if not self._in_results(page):
            return {"kind": "evidence_outside_result",
                    "error": f"{field}.source must be a page of this result "
                             "or of its lineage"}
        try:
            text = page.read_text(encoding="utf-8")
        except OSError as error:
            return {"kind": "invalid_observations",
                    "error": f"{field}.source cannot be read: {error}"}
        folder = next(directory for directory in (self.result_directory, *self.lineage)
                      if page.is_relative_to(directory))
        # A row may be picked by the factors the claims name (cpu, system):
        # their levels are this experiment's, so a lineage page has none.
        refusal, match = observations.verify(
            text, heading, metric, condition, float(value),
            self._phase_setup if folder == self.result_directory else None)
        if refusal is not None:
            return {**refusal, "error": f"{field}: {refusal['error']}"}
        entry = {
            "id": identifier,
            "experiment": folder.name,
            "metric": match["metric"],
            "condition": dict(condition),
            "row": match["row"],
            "value": value,
            "unit": match["unit"],
            "source": f"{page.relative_to(folder).as_posix()}#{heading}",
        }
        if match.get("aggregate"):
            entry.update(aggregate=match["aggregate"], repetitions=match["repetitions"])
        # The factor levels of the cell's phase, read off this experiment's
        # specification as the assessor reads them; a lineage experiment
        # has its own specification, so its cells carry none.
        if folder == self.result_directory and match["phase"] and (
                setup := self._phase_setup(match["phase"])) is not None:
            entry["setup"] = setup
        kept.append(entry)
        return None


    def _phase_setup(self, phase: str) -> dict[str, Any] | None:
        """Return the levels of the varied factors one phase of this result ran with.

        System, CPU, memory and storage class come from the configuration and
        the archived specification, concurrency from the per-phase table, as
        the assessor decodes them; only the factors in ``discriminates``.

        :param phase: A phase of this result, ``<configuration>-<run>-<client>``.
        :return: Factor to level, or ``None`` when the phase does not decode.
        """
        if self._setup_inputs is None:
            try:
                experiment = yaml.safe_load(self._specification) if self._specification else None
            except yaml.YAMLError:
                experiment = None
            cells = tools._resource_dimensions(experiment) if isinstance(experiment, dict) else None
            try:
                text = self.benchmarking.read_text(encoding="utf-8")
            except OSError:
                text = ""
            self._setup_inputs = (experiment, cells, observations.phase_concurrency(text))
        experiment, cells, concurrency = self._setup_inputs
        discriminates = self._discriminates()
        if not isinstance(experiment, dict) or not cells or not discriminates:
            return None
        dimensions = tools._configuration_dimensions(phase.rsplit("-", 2)[0], experiment, cells)
        if dimensions is None:
            return None
        if phase in concurrency:
            dimensions["concurrency"] = concurrency[phase]
        if any(factor not in dimensions for factor in discriminates):
            return None
        return {factor: dimensions[factor] for factor in discriminates}

    def _factor_levels(self, factor: str) -> dict[str, str]:
        """Return an unordered factor's levels by their spelling-free key.

        Systems as experiment.yml names them, storage classes as its resources
        resolve them, so ``pg_duckdb`` and ``PgDuckDB`` rank the same level.

        :return: Key to level name; empty when the specification names none.
        """
        try:
            experiment = yaml.safe_load(self._specification) if self._specification else None
        except yaml.YAMLError:
            return {}
        if not isinstance(experiment, dict):
            return {}
        if factor == "system":
            names = [str(system.get("name")) for system in experiment.get("systems") or []
                     if isinstance(system, dict) and system.get("name")]
        elif factor == "storage_class":
            names = [str(cell["storage_class"])
                     for cell in tools._resource_dimensions(experiment) or []]
        else:
            names = []
        return {_level_key(name): name for name in names}

    def _factors_with_levels(self, factors: list[str]) -> str:
        """Name factors for a refusal, each with this experiment's levels where it names them."""
        named = []
        for factor in factors:
            levels = self._factor_levels(factor)
            named.append(f"{factor} ({', '.join(levels.values())})" if levels else factor)
        return ", ".join(named)

    def _factor_named_by(self, ranking: Any, factors: list[str]) -> str:
        """Say which factor a claim's ranking names the levels of, when exactly one fits.

        A model that ranked the systems but left out ``factor`` is told the one
        word to add, read off this experiment's levels rather than assumed.

        :return: ``"; ..."`` to append to the refusal, or empty when none or several fit.
        """
        if not isinstance(ranking, list) or not ranking \
                or not all(isinstance(level, str) for level in ranking):
            return ""
        fitting = [factor for factor in factors
                   if (levels := self._factor_levels(factor))
                   and all(_level_key(level) in levels for level in ranking)]
        if len(fitting) != 1:
            return ""
        return (f"; its ranking names levels of {fitting[0]}, so add "
                f'"factor": "{fitting[0]}"')

    def _assessor_claims(self) -> dict[str, dict[str, Any]]:
        """Return the assessor's claims by id, as the model was given them."""
        claims = self.result_claims or {}
        return {
            claim["id"]: claim
            for key in ("ordered_sweeps", "categorical_comparisons")
            for claim in claims.get(key) or [] if claim.get("id")
        }

    def _discriminates(self) -> list[str] | None:
        """Return the factors the archived experiment varies, or ``None`` when unknown."""
        try:
            experiment = yaml.safe_load(self._specification) if self._specification else None
        except yaml.YAMLError:
            return None
        factors = experiment.get("discriminates") if isinstance(experiment, dict) else None
        return [str(factor) for factor in factors] if isinstance(factors, list) else None

    def _claims_error(self, arguments: dict[str, Any]) -> dict[str, Any] | None:
        """Check the claims the verdict rests on, and what each rests on in turn.

        On success the claims are kept as the summary files them: the question
        by its text, the metrics read off what they rest on, and an assessor
        claim by its content, since its id means nothing outside this run.
        """
        self.claims = None
        entries = arguments.get("claims")
        verdict = arguments.get("hypothesis_verdict") or {}

        if not isinstance(entries, list):
            return _claim_refusal("claims must be a list of {id, question, kind, stance, "
                                  "statement, derived_from}")
        if not entries and verdict.get("status") != "invalid":
            return _claim_refusal("claims may be empty only when the verdict is invalid; "
                                  "state at least one claim the verdict rests on")
        if len(entries) > _MAX_CLAIMS:
            return _claim_refusal(f"at most {_MAX_CLAIMS} claims; keep those the verdict rests on")
        questions = arguments.get("questions")
        questions = questions if isinstance(questions, list) else []
        observed = {
            entry["id"]: entry for entry in arguments.get("observations") or []
            if isinstance(entry, dict) and isinstance(entry.get("id"), str)
        }
        assessed = self._assessor_claims()
        discriminates = self._discriminates()
        kept: list[dict[str, Any]] = []
        seen: set[str] = set()
        filed = {entry["id"]: entry for entry in self.observations or []}
        for index, claim in enumerate(entries):
            if (error := self._claim_error(index, claim, seen, kept, questions=questions,
                                           observed=observed, filed=filed, assessed=assessed,
                                           discriminates=discriminates)) is not None:
                return error
        stances = {claim["stance"] for claim in kept}
        needed = {"supported": "supports", "refuted": "refutes"}.get(verdict.get("status"))
        if needed and needed not in stances:
            return _claim_refusal(f"the verdict is {verdict['status']}, so at least one claim "
                                  f"must have stance {needed}", "verdict_without_claim")
        self.claims = kept
        return None

    def _claim_error(
        self, index: int, claim: Any, seen: set[str], kept: list[dict[str, Any]], *,
        questions: list[Any], observed: dict[str, Any], filed: dict[str, dict[str, Any]],
        assessed: dict[str, dict[str, Any]], discriminates: list[str] | None,
    ) -> dict[str, Any] | None:
        """Check one claim and what it rests on, filing it in ``kept`` when it passes.

        :param seen: Ids used by earlier claims; this one's is added.
        :param questions: The record's questions, which a claim names by index.
        :param observed: The observations a claim may cite, by id, as sent.
        :param filed: The same observations as the harness filed them, by id.
        :return: The refusal, or ``None`` when the claim was filed.
        """
        field = f"claims[{index}]"
        if not isinstance(claim, dict):
            return _claim_refusal(f"{field} must be an object")
        identifier = claim.get("id")
        if not isinstance(identifier, str) or not identifier.strip() or identifier in seen:
            return _claim_refusal(f"{field}.id must be a non-empty id used once, e.g. c{index + 1}")
        seen.add(identifier)
        question = claim.get("question")
        if isinstance(question, bool) or not isinstance(question, int) \
                or not 0 <= question < len(questions):
            return _claim_refusal(f"{field}.question must be the index of a question in "
                                  f"questions, 0 to {len(questions) - 1}")
        kind, stance = claim.get("kind"), claim.get("stance")
        if not _is_one_of(kind, set(_CLAIM_KINDS)):
            return _claim_refusal(f"{field}.kind must be one word: {', '.join(_CLAIM_KINDS)}")
        if not _is_one_of(stance, set(_CLAIM_STANCES)):
            return _claim_refusal(f"{field}.stance must be one word: {', '.join(_CLAIM_STANCES)}")
        statement = claim.get("statement")
        if not isinstance(statement, str) or not statement.strip():
            return _claim_refusal(f"{field}.statement must be a non-empty sentence")
        derived = claim.get("derived_from", [])
        if not isinstance(derived, list) or any(not isinstance(item, str) for item in derived):
            return _claim_refusal(f"{field}.derived_from must be a list of ids")
        if (error := self._claim_reference_error(
                field, kind, derived, observed, assessed)) is not None:
            return error
        sources = [observed[item] for item in derived if item in observed]
        links = [assessed[item] for item in derived if item in assessed]
        asked = questions[question]
        kept_claim: dict[str, Any] = {
            "id": identifier,
            "question": str(asked.get("question", "")) if isinstance(asked, dict) else "",
            "kind": kind, "stance": stance, "statement": statement.strip(),
        }
        if (error := self._claim_fields_error(
                field, kind, claim, kept_claim, discriminates)) is not None:
            return error
        for item in derived:
            if item in assessed and (error := self._link_error(
                    field, kind, kept_claim, item, assessed[item])):
                return error
        cells = [filed.get(item) for item in derived if item in observed]
        if kind in _FACTOR_KINDS and cells and discriminates and all(
                cell is not None and "setup" in cell for cell in cells):
            if (error := _structure_error(field, kind, kept_claim, cells,
                                          discriminates)) is not None:
                return error
        kept_claim["metrics"] = sorted({entry["metric"] for entry in [*sources, *links]
                                        if isinstance(entry.get("metric"), str)})
        kept_claim["derived_from"] = [item for item in derived if item in observed]
        if links:
            kept_claim["assessor"] = [
                {key: value for key, value in link.items()
                 if key in ("factor", "context", "metric", "shape", "ranking")}
                for link in links
            ]
        kept.append(kept_claim)
        return None

    @staticmethod
    def _claim_reference_error(field: str, kind: str, derived: list[str],
                               observed: dict[str, Any],
                               assessed: dict[str, Any]) -> dict[str, Any] | None:
        """Refuse a claim whose references do not resolve or do not fit its kind."""
        unknown = [item for item in derived if item not in observed and item not in assessed]
        if unknown:
            return _claim_refusal(
                f"{field}.derived_from names ids that are neither an observation "
                f"nor an assessor claim: {', '.join(unknown)}", "unknown_reference",
                observations=sorted(observed), assessor_claims=sorted(assessed))
        sources = [item for item in derived if item in observed]
        links = [item for item in derived if item in assessed]
        if kind != "check" and not derived:
            return _claim_refusal(f"{field} is a {kind} claim and must name what it "
                                  "rests on in derived_from")
        if kind == "value" and (len(sources) != 1 or links):
            return _claim_refusal(f"{field} is a value claim: it rests on exactly one "
                                  "observation; several quantities make a comparison, "
                                  "trend or interaction")
        if kind == "interaction" and (len(sources) < _MIN_INTERACTION_CELLS or links):
            return _claim_refusal(f"{field} is an interaction: it rests on observations only, "
                                  f"at least {_MIN_INTERACTION_CELLS} (two levels of each "
                                  "factor)")
        if kind in ("comparison", "trend") and not links and len(sources) < 2:
            return _claim_refusal(f"{field} is a {kind}: it rests on an assessor claim or "
                                  "on at least two observations")
        return None

    def _claim_fields_error(self, field: str, kind: str, claim: dict[str, Any],
                            kept_claim: dict[str, Any],
                            discriminates: list[str] | None) -> dict[str, Any] | None:
        """Check the fields a claim's kind asks for and file them in ``kept_claim``.

        A comparison's ranking is filed by the experiment's own level names.
        """
        if kind in _FACTOR_KINDS:
            allowed = [factor for factor in _FACTOR_KINDS[kind]
                       if discriminates is None or factor in discriminates]
            factor = claim.get("factor")
            if not _is_one_of(factor, set(allowed)):
                return _claim_refusal(
                    f"{field} is a {kind} claim and needs the factor it is about, "
                    f"one of {self._factors_with_levels(allowed) or 'none this experiment varies'}"
                    + _KIND_HINTS[kind] + self._factor_named_by(claim.get("ranking"), allowed))
            kept_claim["factor"] = factor
        if kind == "interaction":
            allowed = [factor for factor in _ORDERED_FACTORS
                       if factor != kept_claim["factor"]
                       and (discriminates is None or factor in discriminates)]
            by = claim.get("by")
            if not _is_one_of(by, set(allowed)):
                return _claim_refusal(
                    f"{field} is an interaction and needs by: the ordered factor "
                    f"along which the difference changes, one of "
                    f"{', '.join(allowed) or 'none this experiment varies'}")
            change = claim.get("change")
            if not _is_one_of(change, set(_INTERACTION_CHANGES)):
                return _claim_refusal(f"{field} is an interaction and needs change: how the "
                                      f"difference between the levels of {kept_claim['factor']} "
                                      f"moves along {by}, one of "
                                      + ", ".join(_INTERACTION_CHANGES))
            measure = claim.get("measure")
            if not _is_one_of(measure, set(_INTERACTION_MEASURES)):
                return _claim_refusal(f"{field} is an interaction and needs measure: whether "
                                      "change is about the absolute difference or the ratio "
                                      "between the levels, absolute or relative; the two can "
                                      "move in opposite directions")
            kept_claim["by"] = by
            kept_claim["change"] = change
            kept_claim["measure"] = measure
        if kind == "comparison":
            ranking = claim.get("ranking")
            if not isinstance(ranking, list) or len(ranking) < 2 or any(
                    not isinstance(level, str) or not level.strip() for level in ranking):
                levels = self._factor_levels(kept_claim["factor"])
                return _claim_refusal(
                    f"{field} is a comparison and needs ranking: the levels it compares, "
                    "best first, as a list"
                    + (f"; the levels of {kept_claim['factor']} in this experiment are "
                       f"{', '.join(levels.values())}" if levels else ""))
            levels = self._factor_levels(kept_claim["factor"])
            if levels:
                named = [levels.get(_level_key(level)) for level in ranking]
                if None in named or len(set(named)) != len(named):
                    return _claim_refusal(
                        f"{field}.ranking must name distinct levels of "
                        f"{kept_claim['factor']}, one of {', '.join(levels.values())}")
                ranking = named
            kept_claim["ranking"] = ranking
        if kind == "trend":
            shape = claim.get("shape")
            if not _is_one_of(shape, tools._SHAPE_VALUES):
                return _claim_refusal(f"{field} is a trend and needs shape, one of "
                                      + ", ".join(sorted(tools._SHAPE_VALUES)))
            kept_claim["shape"] = shape
        return None

    @staticmethod
    def _link_error(field: str, kind: str, claim: dict[str, Any], identifier: str,
                    assessed: dict[str, Any]) -> dict[str, Any] | None:
        """Refuse a claim that rests on an assessor claim but says otherwise."""
        expected = "trend" if "shape" in assessed else "comparison"
        hint = (f"agree with {identifier}, or derive the claim from observations and "
                f"say in disputes why {identifier} is wrong")
        if kind != expected:
            return {"kind": "contradicts_assessor",
                    "error": f"{field} is a {kind} claim but {identifier} is a {expected}; {hint}"}
        if claim.get("factor") != assessed.get("factor"):
            return {"kind": "contradicts_assessor",
                    "error": f"{field} is about {claim.get('factor')} but {identifier} "
                             f"about {assessed.get('factor')}; {hint}"}
        if kind == "trend" and claim["shape"] != assessed.get("shape"):
            return {"kind": "contradicts_assessor",
                    "error": f"{field} gives shape {claim['shape']} where {identifier} "
                             f"found {assessed.get('shape')}; {hint}"}
        if kind == "comparison" and [_level_key(level) for level in claim["ranking"]] != [
                _level_key(level) for level in assessed.get("ranking") or []]:
            return {"kind": "contradicts_assessor",
                    "error": f"{field} ranks {claim['ranking']} where {identifier} "
                             f"ranked {assessed.get('ranking')}; {hint}"}
        return None

    @staticmethod
    def _follow_up_error(arguments: dict[str, Any]) -> dict[str, Any] | None:
        """Check the finish-or-follow-up decision for internal consistency."""
        follow_up = arguments.get("follow_up")
        if not isinstance(follow_up, dict):
            return {"kind": "invalid_follow_up", "error": "follow_up must be an object"}
        action = follow_up.get("action")
        if not _is_one_of(action, {"finish", "followup"}):
            return {"kind": "invalid_follow_up",
                    "error": "follow_up.action must be finish or followup"}
        if not isinstance(follow_up.get("rationale"), str) or not follow_up["rationale"]:
            return {"kind": "invalid_follow_up", "error": (
                "follow_up needs a rationale: text saying why this result is enough "
                "(finish) or why another experiment is needed (followup)")}
        target_queries = follow_up.get("target_queries")
        if (
            not isinstance(target_queries, list)
            or any(
                isinstance(query, bool) or not isinstance(query, int)
                for query in target_queries
            )
        ):
            return {"kind": "invalid_follow_up",
                    "error": "follow_up.target_queries must be a list of query numbers"}
        scope = follow_up.get("workload_scope")
        if not _is_one_of(scope, set(WORKLOAD_SCOPES)):
            return {"kind": "invalid_follow_up",
                    "error": "follow_up.workload_scope must be parent, subset or full"}
        if not isinstance(follow_up.get("cost_rationale"), str):
            return {"kind": "invalid_follow_up", "error": "follow_up.cost_rationale must be text"}
        independent_repeat = follow_up.get("independent_repeat", False)
        if not isinstance(independent_repeat, bool):
            return {"kind": "invalid_follow_up",
                    "error": "follow_up.independent_repeat must be true or false"}
        if independent_repeat and (
            action != "followup" or target_queries or scope != "parent"
        ):
            return {
                "kind": "invalid_follow_up",
                "error": (
                    "an independent repeat reruns its parent unchanged, so it needs "
                    "action=followup, workload_scope=parent and an empty "
                    "target_queries list"
                )
            }
        if action == "followup" and (
            not follow_up.get("unresolved_question")
            or not follow_up.get("experiment_goal")
            or not follow_up.get("cost_rationale")
        ):
            return {
                "kind": "invalid_follow_up",
                "error": (
                    "a followup needs an unresolved question, experiment goal, "
                    "and cost rationale"
                )
            }
        if action == "followup" and (scope == "subset") != bool(target_queries):
            # Says which of the two the model set, and both ways out.
            sent = ("workload_scope is subset but target_queries is empty: list the "
                    "queries to run, or use workload_scope parent or full"
                    if scope == "subset" else
                    f"workload_scope is {scope} but target_queries names "
                    f"{json.dumps(target_queries)}: use workload_scope subset to run only "
                    f"those queries, or leave target_queries empty to run the {scope} workload")
            return {
                "kind": "invalid_follow_up",
                "error": (
                    "workload_scope=subset needs a non-empty target_queries list, "
                    "and only subset may name target_queries; " + sent
                )
            }
        set_on_finish = [name for name in ("unresolved_question", "experiment_goal",
                                           "target_queries") if follow_up.get(name)]
        if scope != "parent":
            set_on_finish.append(f"workload_scope={scope}")
        if action == "finish" and set_on_finish:
            return {
                "kind": "invalid_follow_up",
                "error": (
                    "finish must leave unresolved_question, experiment_goal, and "
                    "target_queries empty, with workload_scope=parent; set here: "
                    + ", ".join(set_on_finish)
                    + "; empty them to finish, or use action followup to run the next "
                    "experiment"
                )
            }
        return None

    def _follow_up_scope_error(self, arguments: dict[str, Any]) -> dict[str, Any] | None:
        """Refuse widening a workload that already runs every query.

        :param arguments: The record the model offered, already internally consistent.
        :return: The refusal, or ``None`` when the scope changes what runs.
        """
        if arguments["follow_up"]["workload_scope"] != "full" or not self._specification:
            return None
        try:
            parent = yaml.safe_load(self._specification)
        except yaml.YAMLError:
            return None
        if isinstance(parent, dict) and validation.active_queries(parent) is None:
            return {
                "kind": "invalid_follow_up",
                "error": (
                    "this experiment already runs every query of its benchmark, so "
                    "workload_scope=full changes nothing; use parent"
                ),
            }
        return None

    def _section_errors(self, arguments: dict[str, Any]) -> dict[str, dict[str, Any]]:
        """Check each part the model writes beside its verdict, independently.

        :param arguments: The record the model offered.
        :type arguments: dict[str, Any]
        :return: The refusal of every part that fails, keyed by its record field
            in the order the parts are checked; empty when all of them pass.
        :rtype: dict[str, dict[str, Any]]
        """
        checks = {
            "disputes": self._disputes_error,
            "validity": self._validity_error,
            "questions": self._questions_error,
            "observations": self._observations_error,
            "claims": self._claims_error,
            "follow_up": lambda arguments: (
                self._follow_up_error(arguments) or self._follow_up_scope_error(arguments)
            ),
        }
        errors = {
            field: error for field, check in checks.items()
            if (error := check(arguments)) is not None
        }
        # Claims rest on the observations; with those left out, they would
        # point at nothing.
        if "observations" in errors and "claims" not in errors:
            errors["claims"] = {"kind": "invalid_claims",
                                "error": "claims rest on observations that did not pass"}
        return errors

    def _validate_record(self, arguments: dict[str, Any]) -> dict[str, Any]:
        """Check one structured interpretation record, refusing what is unusable.

        A refusal names the first problem as before and lists every other
        failing part under ``also_refused``, so one round can repair them all;
        naming one per round let the repair budget run out with parts the
        model was never told about.
        """
        evidence = self._evidence_error(arguments)
        # The parts beside the verdict read its status; when the verdict has no
        # status word they cannot be checked, and its refusal comes alone.
        verdict = arguments.get("hypothesis_verdict")
        if evidence is not None and not (
                isinstance(verdict, dict) and isinstance(verdict.get("status"), str)):
            return evidence
        refusals = ([("hypothesis_verdict", evidence)] if evidence is not None else []) \
            + list(self._section_errors(arguments).items())
        if not refusals:
            return {"recorded": True, "questions": len(arguments["questions"])}
        refusal = dict(refusals[0][1])
        if len(refusals) > 1:
            refusal["also_refused"] = [{"field": field, **error} for field, error in refusals[1:]]
        return refusal

    #: Consecutive refusals of one record before the harness stops refusing. A
    #: model that cannot satisfy a structural rule after this many tries is not
    #: going to, and a phase that dies here throws away a finished benchmark.
    #: A refusal for a missing prerequisite read or assessment does not use up
    #: a try: it is never waived, and the model fixes it by reading, not by
    #: repairing the record.
    MAX_REPAIR_ROUNDS = 4

    def validate_record(self, arguments: dict[str, Any]) -> dict[str, Any]:
        """Validate a record, and accept it incomplete once repair has stalled.

        Only the parts beside the verdict can be waived, and a waived part is
        left out of the record rather than filed unchecked. A record whose
        verdict does not cite read evidence from this result is refused however
        long repair has run.

        :param arguments: The record the model offered.
        :type arguments: dict[str, Any]
        :return: The acceptance, or the refusal to hand back to the model.
        :rtype: dict[str, Any]
        """
        result = self._validate_record(arguments)
        if result.get("recorded"):
            self._failed_repairs = 0
            return result
        if arguments and self._prerequisites_error() is not None:
            return result
        self._failed_repairs += 1
        if (
            self._failed_repairs < self.MAX_REPAIR_ROUNDS
            or self._evidence_error(arguments) is not None
        ):
            return result
        # Accepted incomplete: the verdict cites only evidence the model read from
        # this result, some part beside it does not pass, and the alternative is
        # losing the interpretation altogether. The failing parts are left out
        # rather than filed unchecked, and the record names each one with its
        # refusal.
        errors = self._section_errors(arguments)
        dropped = self._salvage(arguments, errors)
        self.accepted_after_failed_repairs = {
            "rounds": self._failed_repairs,
            "omitted": {field: error["error"] for field, error in errors.items()},
        }
        if dropped:
            self.accepted_after_failed_repairs["dropped"] = dropped
        return {
            "recorded": True,
            "accepted_after_failed_repairs": self.accepted_after_failed_repairs,
        }

    def _salvage(
        self, arguments: dict[str, Any], errors: dict[str, dict[str, Any]],
    ) -> dict[str, list[str]]:
        """Keep each entry of a failing list section that passes on its own.

        Only for a record accepted after failed repairs: refusing stays strict,
        so the model still repairs the whole record while it can. Left out
        whole, one bad observation cost every observation and then every claim.
        Each question, observation and claim is checked alone with the check
        the record uses; a claim stays only when everything it cites stays,
        and it takes its question's text from the record even when that
        question itself fails. A section that keeps an entry leaves ``errors``.

        :param arguments: The record as accepted.
        :param errors: The failing sections, by field; updated in place.
        :return: Per section, why each dropped entry was dropped; empty when
            nothing was dropped one by one.
        """
        dropped: dict[str, list[str]] = {}
        questions = arguments.get("questions")
        if "questions" in errors and isinstance(questions, list):
            kept_questions = []
            for index, question in enumerate(questions):
                if (error := self._question_error(index, question)) is None:
                    kept_questions.append(question)
                else:
                    dropped.setdefault("questions", []).append(error["error"])
            if kept_questions:
                self.kept_questions = kept_questions
                del errors["questions"]
        entries = arguments.get("observations")
        if "observations" in errors and isinstance(entries, list):
            kept_observations: list[dict[str, Any]] = []
            seen: set[str] = set()
            for index, entry in enumerate(entries):
                if index >= observations.MAX_OBSERVATIONS:
                    error = {"error": f"observations[{index}]: past the first "
                                      f"{observations.MAX_OBSERVATIONS}"}
                else:
                    error = self._observation_error(index, entry, seen, kept_observations)
                if error is not None:
                    dropped.setdefault("observations", []).append(error["error"])
            if kept_observations:
                self.observations = kept_observations
                del errors["observations"]
        claims = arguments.get("claims")
        if "claims" in errors and isinstance(claims, list):
            # Whatever observations were filed, whole or one by one; a claim
            # citing any other is dropped with the reference refusal.
            filed = {entry["id"]: entry for entry in self.observations or []}
            observed = {entry["id"]: entry for entry in entries or []
                        if isinstance(entry, dict) and entry.get("id") in filed} \
                if isinstance(entries, list) else {}
            kept_claims: list[dict[str, Any]] = []
            seen = set()
            assessed, discriminates = self._assessor_claims(), self._discriminates()
            for index, claim in enumerate(claims):
                if index >= _MAX_CLAIMS:
                    error = {"error": f"claims[{index}]: past the first {_MAX_CLAIMS}"}
                else:
                    error = self._claim_error(
                        index, claim, seen, kept_claims,
                        questions=questions if isinstance(questions, list) else [],
                        observed=observed, filed=filed, assessed=assessed,
                        discriminates=discriminates)
                if error is not None:
                    dropped.setdefault("claims", []).append(error["error"])
            if kept_claims:
                verdict = arguments.get("hypothesis_verdict") or {}
                needed = {"supported": "supports", "refuted": "refutes"}.get(verdict.get("status"))
                if needed and needed not in {claim["stance"] for claim in kept_claims}:
                    dropped.setdefault("claims", []).append(
                        f"the verdict is {verdict['status']}, but no kept claim has "
                        f"stance {needed}")
                self.claims = kept_claims
                del errors["claims"]
        return dropped

    def harness_validity_scope(self) -> dict[str, Any]:
        """Give the validity figures the harness reads off the report itself.

        :return: Failed-check count, affected phases, and whether the failures
            reach the performance metrics.
        :rtype: dict[str, Any]
        """
        scope = self.validity_scope or {}
        figures = {
            "failed_checks": self.failed_checks,
            "affected_phases": scope.get("affected_phases", []),
            "performance_metrics_affected": scope.get(
                "performance_metrics_affected", bool(self.failed_checks)),
        }
        for field in ("complete_phases", "incomplete_phases"):
            if field in scope:
                figures[field] = scope[field]
        return figures


class InterpretationIncomplete(RuntimeError):
    """Raised when an interpretation phase ends without its structured record."""


def _assess_before_first_turn(
    gate: _InterpretationGate, workspace: tools.Workspace,
    messages: list[dict[str, Any]], trajectory: Trajectory,
) -> None:
    """Run the comparison-quality assessment and hand its result to the model.

    The assessment is deterministic and every record needs it. Left to the
    model, it was called late or not at all: the record was refused for it, and
    without its per-query timings the model paged through the benchmarking
    page instead. Its result joins the opening message; the tool stays offered.

    :param gate: The interpretation's gate, which keeps the result.
    :param workspace: The read scope; the report index's links join it, as
        they would once the model read the index.
    :param messages: The opening conversation; its last message is extended.
    :param trajectory: Where the run is recorded, as a tool call of turn 0.
    """
    if not gate.benchmarking.is_file():
        return
    arguments = {"path": str(gate.benchmarking)}
    try:
        workspace.admit_links(str(gate.report))
        result = gate.assess_comparison_quality(arguments)
    except tools.ToolError:
        # A page the report does not link stays the model's to reach, or not.
        return
    trajectory.record("tool_call", turn=0, tool="assess_comparison_quality",
                      args=arguments, result=_loggable("assess_comparison_quality", result),
                      stage="evidence_interpretation", by_harness=True)
    note = (
        f"\n\nThe harness has run assess_comparison_quality on {gate.benchmarking} "
        "for you. Its result:\n\n" + json.dumps(result, ensure_ascii=False)
    )
    if messages and messages[-1].get("role") == "user":
        messages[-1] = {**messages[-1], "content": str(messages[-1]["content"]) + note}
    else:
        messages.append({"role": "user", "content": note.strip()})


def _interpret_evidence(
    messages: list[dict[str, Any]],
    workspace: tools.Workspace,
    model: model_client.ChatModel,
    trajectory: Trajectory,
    report_path: str,
    result_contract_path: str,
    method_path: str | None = None,
    specification: str | None = None,
    lineage: Sequence[Path] = (),
    lineage_facts: Path | None = None,
) -> tuple[
    str, dict[str, Any], list[dict[str, Any]], dict[str, Any],
    dict[str, Any], dict[str, Any], dict[str, Any], list[Any], int,
    dict[str, Any] | None, list[dict[str, Any]], list[dict[str, Any]],
]:
    """Read the finished result folder and record how far it answers the question.

    :param messages: Opening conversation for this context.
    :param workspace: Filesystem scope and tool implementations.
    :param model: The chat model to drive.
    :param trajectory: Event log for this investigation.
    :param report_path: Exact report entry point for this experiment.
    :param result_contract_path: Exact result contract governing the report.
    :param lineage: Result folders this experiment follows up, oldest first;
        their reports are readable and citable too.
    :param lineage_facts: The harness's deployment comparison, when there is a lineage.
    :return: Report, scientific verdict, question assessments, validity
        assessment, comparison quality, checkable result claims, follow-up plan,
        events, turns used, -- when the record was accepted incomplete --
        the refusal count and the parts left out, otherwise ``None``, the
        observations the harness checked against the report, and the claims
        resting on them.
    :rtype: tuple[str, dict[str, Any], list[dict[str, Any]], dict[str, Any],
        dict[str, Any], dict[str, Any], dict[str, Any], list, int,
        dict[str, Any] | None, list[dict[str, Any]], list[dict[str, Any]]]
    """
    hypothesis_verdict: dict[str, Any] = {}
    question_assessments: list[dict[str, Any]] = []
    validity_assessment: dict[str, Any] = {}
    comparison_quality: dict[str, Any] = {}
    result_claims: dict[str, Any] = {}
    follow_up: dict[str, Any] = {}
    checked_observations: list[dict[str, Any]] = []
    checked_claims: list[dict[str, Any]] = []
    workspace.restrict_to_result(
        report_path, result_contract_path,
        lineage_reports=[str(directory / "report" / "index.md") for directory in lineage],
        extra_files=[str(lineage_facts)] if lineage_facts else [],
    )
    gate = _InterpretationGate(
        workspace, report_path, result_contract_path, method_path, specification,
        lineage=lineage)

    def handler(name: str, arguments: dict[str, Any]) -> dict[str, Any]:
        if name == "read_file":
            return gate.read_file(arguments)
        if name == "assess_comparison_quality":
            return gate.assess_comparison_quality(arguments)
        if name != "record_interpretation":
            return workspace.call(name, arguments)
        result = gate.validate_record(arguments)
        if result.get("recorded"):
            incomplete = gate.accepted_after_failed_repairs
            omitted = incomplete["omitted"] if incomplete else {}
            hypothesis_verdict.update(arguments["hypothesis_verdict"])
            if "questions" not in omitted:
                question_assessments[:] = (gate.kept_questions if gate.kept_questions is not None
                                           else arguments["questions"])
            if "validity" not in omitted:
                validity_assessment.update(arguments["validity"])
            # Filed as the harness checked them, with experiment and unit
            # resolved; an omitted section leaves none.
            checked_observations[:] = (
                [] if "observations" in omitted else gate.observations or [])
            checked_claims[:] = [] if "claims" in omitted else gate.claims or []
            # The claims and the quality summary come from the assessor, not from
            # the model: they are what the harness measured, and asking for them
            # back only ever tested transcription.
            comparison_quality.update(
                gate.comparison_quality or dict(_QUALITY_NOT_APPLICABLE))
            result_claims.update(gate.result_claims or dict(_EMPTY_RESULT_CLAIMS))
            validity_assessment.update(gate.harness_validity_scope())
            if arguments.get("disputes") and "disputes" not in omitted:
                result_claims["disputes"] = arguments["disputes"]
            if incomplete:
                # Cluster time is not spent on an interpretation the harness could
                # not fully check. The open question survives when the model's own
                # decision passed, so a person can still take it up by hand.
                proposed = {} if "follow_up" in omitted else arguments["follow_up"]
                follow_up.update({
                    "action": "finish",
                    "rationale": (
                        "The harness accepted this interpretation incomplete, so "
                        "it starts no follow-up on its basis."
                    ),
                    "unresolved_question": proposed.get("unresolved_question") or "",
                    "experiment_goal": "",
                    "target_queries": [],
                    "workload_scope": "parent",
                    "cost_rationale": "",
                })
            else:
                follow_up.update(arguments["follow_up"])
        return result

    trajectory.record("stage", name="evidence_interpretation", context_reset=True)
    _assess_before_first_turn(gate, workspace, messages, trajectory)
    interpretation, turns, events = _converse(
        messages, model, workspace, trajectory, tools.INTERPRET_TOOLS,
        max_turns=_INTERPRET_TURNS + _CLOSING_TURNS,
        done_when=lambda name, result: name == "record_interpretation"
        and result.get("recorded") is True,
        tool_handler=handler, stage="evidence_interpretation",
        require_done=True,
        # The gate accepts a record incomplete after this many refusals, so as
        # many repair turns always reach an accepted record when the verdict holds.
        repair_tool="record_interpretation",
        repair_turns=_InterpretationGate.MAX_REPAIR_ROUNDS,
        prerequisite_turns=_PREREQUISITE_TURNS)
    if gate.comparison_quality:
        comparison_quality["details"] = gate.comparison_quality
    return (
        interpretation, hypothesis_verdict, question_assessments, validity_assessment,
        comparison_quality, result_claims, follow_up, events, turns,
        gate.accepted_after_failed_repairs, checked_observations, checked_claims,
    )


def _query_list_text(queries: frozenset[int] | None) -> str:
    """Name a query set for a refusal: its numbers, or all of the benchmark's."""
    return str(sorted(queries)) if queries is not None else "every query (none listed)"


def _workload_scope_error(
    decision: dict[str, Any], parent: Any, followup: dict[str, Any],
) -> tuple[str, str] | None:
    """Check a follow-up's query list against the workload scope it was approved with.

    A decision recorded before ``workload_scope`` existed counts as ``subset``
    when it names ``target_queries`` and as ``parent`` otherwise, so an old
    ``full_workload_required=true`` can no longer widen a workload.

    :param decision: The approved follow-up decision.
    :param parent: The parsed parent specification, or ``None`` when unavailable.
    :param followup: The parsed follow-up specification.
    :return: ``(message, kind)`` of the refusal, or ``None`` when the list fits.
    """
    target = decision.get("target_queries") or []
    scope = decision.get("workload_scope") or ("subset" if target else "parent")
    actual = validation.active_queries(followup)
    if scope == "subset":
        expected = frozenset(target)
        if actual != expected:
            return (
                "the approved follow-up narrows the workload to target_queries, so it "
                f"requires workload.params.active_queries={sorted(expected)}, got "
                f"{_query_list_text(actual)}",
                "wrong_target_queries",
            )
    elif scope == "full":
        if actual is not None:
            return (
                "the approved follow-up widens the workload to every query of the "
                "benchmark, so omit workload.params.active_queries; got "
                f"{_query_list_text(actual)}",
                "workload_not_full",
            )
    elif isinstance(parent, dict):
        expected = validation.active_queries(parent)
        if actual != expected:
            return (
                "the approved follow-up keeps its parent's queries "
                f"{_query_list_text(expected)}, got {_query_list_text(actual)}; only "
                "a decision with workload_scope=full widens the workload",
                "workload_changed",
            )
    return None


def _author_followup(
    task: str,
    specification: str | None,
    interpretation: str,
    decision: dict[str, Any],
    ancestor_summaries: list[dict[str, Any]],
    experiment_code: str,
    workspace: tools.Workspace,
    model: model_client.ChatModel,
    trajectory: Trajectory,
    catalog_path: str,
    environment_path: str | None,
    method_path: str | None,
    attempts: int,
    dry_run: bool,
    lineage_reports: Sequence[dict[str, str]] = (),
) -> tuple[str, list[Any], int]:
    """Write and submit the chosen follow-up in another fresh mutation context.

    :param task: The original question, verbatim.
    :param specification: The experiment that produced the preceding evidence.
    :param interpretation: The closing interpretation of that evidence.
    :param decision: The recorded follow-up decision being acted on.
    :param ancestor_summaries: Compact records from earlier lineage members.
    :param experiment_code: Parent result code required by ``follow_up_of``.
    :param lineage_reports: The parent's report and its ancestors', oldest
        first, as ``{experiment_code, relation, report}``; readable here.
    :param workspace: Filesystem scope and tool implementations.
    :param model: The chat model to drive.
    :param trajectory: Event log for this investigation.
    :param catalog_path: Path the agent is told to read the catalog from.
    :param environment_path: Path to the environment descriptor, or ``None``.
    :param attempts: How many validate calls the agent may make.
    :param dry_run: Withhold the submission tool so nothing reaches the cluster.
    :return: Closing account, events, and turns used.
    :rtype: tuple[str, list, int]
    """
    workspace.restore_design_reads([entry["report"] for entry in lineage_reports])
    gate = _DesignSpaceGate(workspace, environment_path, method_path)

    try:
        parent_experiment = yaml.safe_load(specification) if specification else None
    except yaml.YAMLError:
        parent_experiment = None

    def methodology_error(message: str, path: str, kind: str) -> dict[str, Any]:
        """Reject a follow-up before shared validation can approve it."""
        workspace.invalidate_validation(path)
        return {
            "valid": False,
            "errors": [{"stage": "methodology", "kind": kind, "message": message}],
            "environment_checked": False,
            "estimate": {"runs": None, "duration_min": None},
        }

    def handler(name: str, arguments: dict[str, Any]) -> dict[str, Any]:
        if name == "read_file":
            return gate.read_file(arguments)
        if name == "write_file" and (missing := gate.missing()):
            return {"kind": "contracts_unread",
                    "error": "read every contract you were pointed at before authoring",
                    "missing": missing}
        if name == "validate":
            try:
                draft = workspace.peek_text(arguments.get("path", ""))
            except tools.ToolError as error:
                return {"kind": error.kind, "error": str(error)}
            except OSError as error:
                return {"kind": "io_error", "error": str(error)}
            try:
                experiment = yaml.safe_load(draft)
            except yaml.YAMLError:
                experiment = None
            if not isinstance(experiment, dict):
                return methodology_error("the follow-up must be a YAML object",
                                         arguments["path"], "followup_not_object")
            if experiment.get("follow_up_of") != experiment_code:
                return methodology_error(
                    f"follow_up_of must equal the parent experiment code {experiment_code!r}",
                    arguments["path"], "wrong_parent",
                )
            if isinstance(parent_experiment, dict):
                ignored = {"title", "hypothesis", "discriminates", "follow_up_of"}
                parent_execution = {
                    key: value for key, value in parent_experiment.items() if key not in ignored
                }
                followup_execution = {
                    key: value for key, value in experiment.items() if key not in ignored
                }
                repeat = decision.get("independent_repeat") is True
                if repeat and followup_execution != parent_execution:
                    return methodology_error(
                        "the approved follow-up is an independent repeat, so it must "
                        "keep every execution setting of its parent; change only its "
                        "title, hypothesis, discriminates or follow_up_of",
                        arguments["path"], "repeat_changes_settings",
                    )
                if not repeat and followup_execution == parent_execution:
                    return methodology_error(
                        "the follow-up repeats its parent's execution settings; "
                        "change at least one controlled treatment",
                        arguments["path"], "repeats_parent",
                    )
            if (error := _workload_scope_error(
                    decision, parent_experiment, experiment)) is not None:
                message, kind = error
                return methodology_error(message, arguments["path"], kind)
        return workspace.call(name, arguments)

    trajectory.record("stage", name="followup_authoring", context_reset=True)
    messages = prompts.followup_author_messages(
        task=task, specification=specification, interpretation=interpretation,
        decision=decision, ancestor_summaries=ancestor_summaries,
        experiment_code=experiment_code, catalog_path=catalog_path,
        environment_path=environment_path, method_path=method_path,
        inbox=workspace.inbox.name, attempts=attempts, dry_run=dry_run,
        lineage_reports=lineage_reports)
    author_tools = tools.FOLLOWUP_AUTHOR_TOOLS
    if dry_run:
        author_tools = tools.without_submit(author_tools)
    summary, turns, events = _converse(
        messages, model, workspace, trajectory, author_tools,
        max_turns=_TURNS_PER_ATTEMPT * attempts + _CLOSING_TURNS,
        limited_tool="validate", limit=attempts,
        done_when=(
            (lambda name, result: name == "validate" and result.get("valid") is True)
            if dry_run else
            (lambda name, result: name == "submit" and "code" in result)
        ),
        handover_pending=None if dry_run else _submission_owed,
        tool_handler=handler, stage="followup_authoring")
    return summary, events, turns


def run_interpret(
    task: str,
    report_path: str,
    specification: str | None,
    workspace: tools.Workspace,
    model: model_client.ChatModel,
    trajectory: Trajectory,
    result_contract_path: str,
    followups: int = _DEFAULT_FOLLOWUPS,
    catalog_path: str = _DEFAULT_CATALOG,
    environment_path: str | None = _DEFAULT_ENVIRONMENT,
    method_path: str | None = None,
    attempts: int = _DEFAULT_ATTEMPTS,
    dry_run: bool = False,
    study_id: str | None = None,
    study_directory: Path | None = None,
    summary_beside_result: bool = True,
) -> dict[str, Any]:
    """Read a finished result folder and say what it means.

    :param task: The original question, verbatim.
    :param report_path: Entry point of the finished result folder.
    :param specification: The experiment that ran, or ``None`` if unavailable.
    :param workspace: Filesystem scope and tool implementations.
    :param model: The chat model to drive.
    :param trajectory: Event log for this run.
    :param result_contract_path: Path to ``contract_result.yml``.
    :param followups: Follow-up experiments still available.
    :param study_id: The study this interpretation belongs to, recorded in the
        summary; ``None`` outside a study.
    :param study_directory: The study directory, which keeps its own copy of
        the summary; ``None`` outside a study.
    :param summary_beside_result: Whether the summary is also written beside
        the result; off for copies of a study interpreting one result.
    :return: Interpretation summary, evidence reads, and any follow-up submission.
    :rtype: dict[str, Any]
    """
    report = Path(report_path)
    report = (
        report.resolve()
        if report.is_absolute() else (workspace.root / report).resolve()
    )
    result_directory = report.parent.parent
    experiment_code = result_directory.name
    # A follow-up is read against the experiments it follows up: their reports
    # are readable, and the harness compares their deployments with this one's.
    lineage = _result_lineage(result_directory)
    lineage_facts = _write_lineage_facts(
        workspace.run_directory or workspace.inbox, result_directory, lineage)
    if lineage_facts:
        trajectory.record("artifact", phase="interpret", lineage_facts=str(lineage_facts))
    messages = prompts.interpret_messages(
        task=task, report_path=report_path, result_contract_path=result_contract_path,
        specification=specification, method_path=method_path, followups=followups,
        lineage_reports=_lineage_entries(lineage),
        lineage_facts_path=str(lineage_facts) if lineage_facts else None)
    trajectory.record("meta", phase="interpret", model=model.model,
                      model_provenance=model_client.model_provenance(
                          model.model, model.base_url),
                      harness=revision.harness_revision(),
                      params={"base_url": model.base_url,
                              "temperature": model.temperature,
                              "max_tokens": model.max_tokens,
                              "extra_body": model.extra_body},
                      report=report_path,
                      catalog_sha256=_file_sha256(catalog_path),
                      environment_sha256=_file_sha256(environment_path),
                      method_sha256=_file_sha256(method_path),
                      result_contract_sha256=_file_sha256(result_contract_path),
                      lineage=[directory.name for directory in lineage],
                      budgets={"followups": followups})
    trajectory.record("task", text=task)

    (
        interpretation,
        hypothesis_verdict,
        question_assessments,
        validity_assessment,
        comparison_quality,
        result_claims,
        decision,
        all_events,
        total_turns,
        record_incomplete,
        checked_observations,
        checked_claims,
    ) = _interpret_evidence(
        messages, workspace, model, trajectory, report_path, result_contract_path,
        method_path, specification, lineage=lineage, lineage_facts=lineage_facts,
    )
    all_events = list(all_events)
    # A phase that ran out of turns before recording leaves nothing to summarise;
    # say so instead of failing on the first field the record would have carried.
    if not hypothesis_verdict:
        trajectory.record("phase_error", phase="interpret",
                          reason="no structured interpretation was recorded",
                          turns=total_turns)
        raise InterpretationIncomplete(
            "the interpretation phase ended without a structured record after "
            f"{total_turns} turns"
        )
    author_summary = ""
    rate_notice = _withheld_rate_notice(comparison_quality.get("details"))
    agent_summary_path, agent_summary = _write_agent_summary(
        report_path=report_path, specification=specification,
        hypothesis_verdict=hypothesis_verdict, validity=validity_assessment,
        follow_up=decision, root=workspace.root, incomplete=record_incomplete,
        restriction=rate_notice, observations=checked_observations,
        claims=checked_claims,
        provenance=model_client.model_provenance(model.model, model.base_url),
        lineage=lineage, study_id=study_id, study_directory=study_directory,
        beside_result=summary_beside_result,
    )
    trajectory.record("artifact", phase="interpret",
                      agent_summary=str(agent_summary_path))
    ancestor_summaries = _load_ancestor_summaries(
        result_directory, agent_summary.get("follow_up_of"), study_directory
    )

    if decision.get("action") == "followup" and followups > 0:
        # The author designs on the interpretation it is handed, so it gets the
        # harness's qualification too, not only the model's own prose.
        author_summary, author_events, author_turns = _author_followup(
            task=task, specification=specification,
            interpretation="\n\n".join(
                part for part in (interpretation, rate_notice) if part),
            decision=decision, ancestor_summaries=ancestor_summaries,
            experiment_code=experiment_code,
            workspace=workspace, model=model,
            trajectory=trajectory, catalog_path=catalog_path,
            environment_path=environment_path, method_path=method_path,
            attempts=attempts, dry_run=dry_run,
            # The follow-up's parent is this result, so its lineage gains it.
            lineage_reports=_lineage_entries([*lineage, result_directory]))
        all_events.extend(author_events)
        total_turns += author_turns

    summary_parts = [interpretation] if interpretation else []
    summary_parts.append(rate_notice)
    if record_incomplete:
        summary_parts.append(_incomplete_record_notice(record_incomplete))
    if decision.get("action") == "followup" and followups > 0:
        summary_parts.append(author_summary or (
            "A follow-up was selected but was not submitted: " + decision.get("rationale", "")
        ))
    summary = "\n\n".join(part for part in summary_parts if part)

    reads = [result for name, _, result in all_events if name == "read_file" and "bytes" in result]
    validated = [args["path"] for name, args, result in all_events
                 if name == "validate" and result.get("valid")]
    submissions = [result for name, _, result in all_events if name == "submit" and "code" in result]
    phase_complete = bool(interpretation) and bool(decision) and (
        decision.get("action") != "followup" or followups <= 0 or bool(submissions)
        or (dry_run and bool(validated))
    )
    return _outcome(trajectory, summary=summary, turns=total_turns,
                    validated_path=validated[-1] if validated else None,
                    code=submissions[-1]["code"] if submissions else None,
                    submitted_spec=submissions[-1].get("spec") if submissions else None,
                    followups_remaining=max(0, followups - len(submissions)),
                    question_assessments=question_assessments,
                    observations=checked_observations,
                    claims=checked_claims,
                    hypothesis_verdict=hypothesis_verdict,
                    validity_assessment=validity_assessment,
                    comparison_quality=comparison_quality,
                    result_claims=result_claims,
                    incomplete_record=record_incomplete,
                    followup_decision=decision or None,
                    agent_summary_path=str(agent_summary_path),
                    ancestor_summaries_loaded=len(ancestor_summaries),
                    closing_answer_missing=not interpretation,
                    phase_complete=phase_complete,
                    files_read=[result["path"] for result in reads],
                    bytes_read=sum(result["bytes"] for result in reads),
                    characters_returned=sum(
                        result.get("returned_characters", 0) for result in reads
                    ))


def _resolve_spec_reference(
    reference: str, run_directory: Path, root: Path,
) -> Path:
    """Resolve a specification path recorded in a trajectory outcome.

    A submitted run records an absolute ``submitted_spec``. A dry run records
    only the model-facing ``validated_path``, ``inbox/<name>.yml``, which
    resolves against the investigation directory's parent -- the ``agent/``
    folder that also holds the shared ``inbox/`` -- rather than the checkout.

    :param reference: The recorded path, absolute or ``inbox/<name>.yml``.
    :param run_directory: The investigation directory the outcome belongs to.
    :param root: Repository root, for any other relative reference.
    :return: The resolved path.
    :rtype: Path
    """
    path = Path(reference)
    if path.is_absolute():
        return path
    if path.parts and path.parts[0] == _DEFAULT_INBOX:
        return run_directory.parent.joinpath(*path.parts)
    return root / path


def _carry_forward(
    run_directory: Path, root: Path,
) -> tuple[str, str | None, str | None, int | None]:
    """Rebuild what the next phase needs from an investigation's log.

    Deterministic on purpose: the task verbatim, the specification that ran and
    the experiment code are kept, and the rejected drafts that preceded them are
    dropped. They stay in the log for anyone analysing how many attempts a run
    took; they simply do not belong in the context used to read results.

    :param run_directory: Directory of the investigation being continued.
    :param root: Repository root, for resolving the specification path.
    :return: Task, current specification, experiment code, and remaining
        follow-up budget.
    """
    task, spec_path, code, followups = "", None, None, None
    for line in (run_directory / "trajectory.jsonl").read_text(encoding="utf-8").splitlines():
        event = json.loads(line)
        if event["type"] == "task":
            task = event["text"]
        elif event["type"] == "meta":
            followups = event.get("budgets", {}).get("followups", followups)
            if event.get("phase") == "interpret" and event.get("report"):
                code = Path(event["report"]).parent.parent.name
        elif event["type"] == "outcome":
            spec_path = event.get("submitted_spec") or event.get("validated_path") or spec_path
            code = event.get("code") or code
            followups = event.get("followups_remaining", followups)
    specification = None
    archived = run_directory / "submitted-experiment.yml"
    if not archived.is_file():
        # Each submission is archived in <phase>/<code>/; the one that ran
        # under the current code is the specification. Older investigations
        # archived the submission in the phase itself.
        own = sorted((run_directory / "phases").glob(f"*/{code}/submitted-experiment.yml")
                     ) if code else []
        phase_archives = own or sorted(
            (run_directory / "phases").glob("*/submitted-experiment.yml")
        )
        if phase_archives:
            archived = phase_archives[-1]
    source = archived if archived.is_file() else (
        _resolve_spec_reference(spec_path, run_directory, root) if spec_path else None
    )
    if source and source.is_file():
        specification = source.read_text(encoding="utf-8")
    return task, specification, code, followups


def _env_flag(name: str) -> bool:
    """Read a boolean environment variable, tolerating the usual spellings.

    :param name: Environment variable to read.
    :return: ``False`` when unset, empty, ``0``, ``false``, ``no`` or ``off``;
        ``True`` otherwise.
    :rtype: bool
    """
    value = os.environ.get(name)
    if value is None or not value.strip():
        return False
    return value.strip().lower() not in ("0", "false", "no", "off")


def _parse_extra_body(text: str) -> dict[str, Any]:
    """Parse the extra request fields given on the command line.

    :param text: A JSON object, or an empty string for none.
    :return: The fields to add to every request body.
    :rtype: dict[str, Any]
    :raises ValueError: When the text is not a JSON object.
    """
    if not text.strip():
        return {}
    fields = json.loads(text)
    if not isinstance(fields, dict):
        raise ValueError(f"--extra-body must be a JSON object, not {type(fields).__name__}")
    return fields


def _build_parser() -> argparse.ArgumentParser:
    """Build the command-line parser.

    :return: Configured parser.
    :rtype: argparse.ArgumentParser
    """
    parser = argparse.ArgumentParser(
        description="Design an experiment and submit it, or interpret a finished one.")
    parser.add_argument("-p", "--phase", choices=("design", "interpret", "baseline"),
                        default="design")
    parser.add_argument("-t", "--task", help="question to answer; required for design")
    parser.add_argument(
        "--run", help="investigation directory to continue (interpret phase)"
    )
    parser.add_argument(
        "--report", help="exact report/index.md to interpret without local status state"
    )
    parser.add_argument("-m", "--model", default=os.environ.get("AGENT_MODEL"),
                        help="model identifier the server serves (default: $AGENT_MODEL)")
    parser.add_argument("-u", "--base-url", default=os.environ.get("AGENT_BASE_URL", _DEFAULT_BASE_URL))
    parser.add_argument("-k", "--api-key", default=os.environ.get("AGENT_API_KEY", "EMPTY"))
    parser.add_argument("-r", "--root", default=os.getcwd())
    parser.add_argument("-i", "--inbox", default=None,
                        help="directory the agent writes draft specifications "
                             "into; defaults to the 'agent/inbox' subdirectory "
                             "of the result folder declared in cluster.config")
    parser.add_argument("-c", "--catalog", default=_DEFAULT_CATALOG)
    parser.add_argument("-M", "--method",
                        default=os.environ.get("AGENT_METHOD", _DEFAULT_METHOD),
                        help="experiment design handbook; set AGENT_METHOD empty, or "
                             "pass an empty path, to design without one")
    parser.add_argument("-e", "--environment", default=_DEFAULT_ENVIRONMENT,
                        help="cluster descriptor from `bexhoma environment create`; "
                             "defaults to environment.yml in the working directory; "
                             "pass an empty string only for a dry run")
    parser.add_argument("-R", "--results", default=os.environ.get("AGENT_RESULTS"),
                        help="bexhoma's result folder; defaults to the resultfolder "
                             "declared in cluster.config")
    parser.add_argument("-d", "--trajectories", default=None,
                        help="directory holding investigation trajectories; "
                             "defaults to the 'agent' subdirectory of the "
                             "result folder declared in cluster.config")
    parser.add_argument("--status", default=None,
                        help="directory holding the per-experiment status "
                             "files; defaults to the 'agent/status' "
                             "subdirectory of the result folder declared in "
                             "cluster.config")
    parser.add_argument("-a", "--attempts", type=int, default=_DEFAULT_ATTEMPTS)
    parser.add_argument("-f", "--followups", type=int, default=_DEFAULT_FOLLOWUPS)
    parser.add_argument(
        "--temperature", type=float, default=None,
        help="sampling temperature sent with every request; by default none "
             "is sent and the model server's own default applies, which the "
             "manifests in agent/k8s set to the model card's recommendation "
             "(DEFAULT_TEMPERATURE); 0 decodes greedily")
    parser.add_argument(
        "--enable-thinking", action="store_true",
        default=_env_flag("AGENT_ENABLE_THINKING"),
        help="ask the chat template for thinking mode on every turn via "
             "chat_template_kwargs (default: $AGENT_ENABLE_THINKING); vLLM's "
             "documented switch for a hybrid reasoning model (glm45, qwen3); "
             "off by default since a strict OpenAI-compatible server could "
             "reject the extra field"
    )
    parser.add_argument(
        "--extra-body", default=os.environ.get("AGENT_EXTRA_BODY", ""),
        help="JSON object added to every request body (default: "
             "$AGENT_EXTRA_BODY), for fields an endpoint defines beyond the "
             "OpenAI API, such as OpenRouter's provider routing"
    )
    parser.add_argument("--max-tokens", type=int, default=_DEFAULT_MAX_TOKENS,
                        help="ceiling on tokens generated per turn, thinking included")
    parser.add_argument("--allow-parallel-runs", action="store_true",
                        help="submit even while another agent-started experiment "
                             "is still benchmarking in this result folder; the "
                             "two then share the cluster")
    parser.add_argument("--dry-run", action="store_true",
                        help="design and validate only; do not submit to the cluster")
    parser.add_argument("--run-record", default=None,
                        help="file this phase writes its investigation directory "
                             "into, so a wrapper running several agents side by "
                             "side learns which directory is its own")
    parser.add_argument(
        "--summary-beside-result", action=argparse.BooleanOptionalAction, default=True,
        help="interpret: also write agent_summary.yml beside the result, not only "
             "into the study's summaries/ folder; the lifecycle turns it off for "
             "copies of a study that interpret one result side by side")
    return parser


def _record_run_directory(record: str | None, run_directory: Path) -> None:
    """Tell a wrapper which investigation directory this phase is writing.

    Scanning the trajectory folder for the newest directory cannot tell
    concurrent agents apart, so the wrapper names a file and reads it back.

    :param record: The ``--run-record`` path, or ``None`` when no wrapper asked.
    :param run_directory: The investigation directory, after any relocation.
    """
    if record:
        Path(record).write_text(str(run_directory.resolve()), encoding="utf-8")


def _new_investigation_directory(trajectories: Path) -> Path:
    """Create an investigation directory that no other agent shares.

    The name is a timestamp, and agents started on the same clock tick --
    Windows' clock can advance in steps of about 15 ms -- would otherwise both
    take it and interleave their trajectories. The directory is therefore
    created exclusively, and a name already taken gets a counter.

    :param trajectories: Folder holding the investigation directories.
    :return: The newly created, empty investigation directory.
    """
    trajectories.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now().strftime("%Y%m%dT%H%M%S%f")
    names = [stamp] + [
        f"{stamp}-{number:02d}" for number in range(1, _INVESTIGATION_NAME_LIMIT + 1)
    ]
    for name in names:
        candidate = trajectories / name
        try:
            candidate.mkdir()
        except FileExistsError:
            continue
        return candidate
    raise FileExistsError(f"investigation {stamp} and all its numbered variants exist")


def _phase_number(run_directory: Path) -> int:
    """Return the next one-based phase number in an investigation."""
    log = run_directory / "trajectory.jsonl"
    if not log.is_file():
        return 1
    count = 0
    for line in log.read_text(encoding="utf-8").splitlines():
        try:
            event = json.loads(line)
        except json.JSONDecodeError:
            continue
        if event.get("type") == "meta" and event.get("phase") in {"design", "interpret"}:
            count += 1
    return count + 1


def _resolve_investigation(root: Path, value: str) -> Path:
    """Resolve ``--run`` relative to the repository for predictable replay."""
    path = Path(value)
    return path.resolve() if path.is_absolute() else (root / path).resolve()


def _fallback_summary(phase: str, outcome: dict[str, Any]) -> str:
    """Stand in for a closing account the model never wrote.

    A reasoning model can spend its whole per-turn token budget thinking and
    then return an empty final message. When the phase's real work already
    succeeded, the run is still complete, so this keeps its report from being
    blank by stating plainly what was accomplished.

    :param phase: ``design`` or ``interpret``.
    :param outcome: The phase outcome as recorded.
    :return: A short plain-sentence account.
    :rtype: str
    """
    if phase == "design" and outcome.get("code"):
        specification = outcome.get("validated_path") or "the validated specification"
        return (
            f"Submitted experiment {outcome['code']} from {specification}. The "
            "model produced no closing summary of its own before the phase ended."
        )
    if phase == "design" and outcome.get("validated_path"):
        return (
            f"Validated {outcome['validated_path']} without submitting it. The "
            "model produced no closing summary of its own before the phase ended."
        )
    return "The model produced no closing summary of its own before the phase ended."


def _write_reasoning_trace(
    trajectory_path: Path, reports: Path, phase_number: int, phase: str,
) -> Path:
    """Render this phase's turn-by-turn reasoning from the trajectory log.

    The trajectory records each turn's private reasoning next to the action it
    took, but interleaved across every phase as JSON lines. This lifts the
    current phase's turns into a readable Markdown trace -- what the model
    deliberated, verbatim, and the tool call each turn made, the drafted
    specification included, since that survives nowhere else in prose form. It
    is the model's own account, not a validated justification.

    :param trajectory_path: The investigation's ``trajectory.jsonl``.
    :param reports: The investigation's ``reports`` directory.
    :param phase_number: 1-based phase number, for the filename.
    :param phase: ``design``, ``interpret`` or ``baseline``.
    :return: The written file's path.
    :rtype: Path
    """
    events = _trajectory_events(trajectory_path)
    phase_starts = [index for index, event in enumerate(events)
                    if event.get("type") == "meta"]
    phase_events = events[phase_starts[-1]:] if phase_starts else events

    lines = [
        f"# {phase.capitalize()} reasoning",
        "",
        "_The model's own turn-by-turn deliberation for this phase, rendered "
        "verbatim from `trajectory.jsonl`. It records what the model weighed, "
        f"not a validated justification; the closing summary is in "
        f"`{phase_number:02d}-{phase}.md`._",
    ]
    turn_number = 0
    for event in phase_events:
        if event.get("type") == "assistant":
            turn_number += 1
            heading = f"## Turn {turn_number}"
            if event.get("stage"):
                heading += f" — {event['stage']}"
            reasoning = (event.get("reasoning") or "").strip()
            lines += ["", heading, "",
                      reasoning or "_(no reasoning recorded for this turn)_"]
        elif event.get("type") == "tool_call":
            arguments = event.get("args") or {}
            line = _tool_progress(
                event.get("tool", ""), arguments, event.get("result") or {}
            )
            lines += ["", f"→ {line}"]
            if event.get("tool") == "write_file" and isinstance(
                arguments.get("text"), str
            ):
                lines += ["", "```yaml", arguments["text"].rstrip(), "```"]
    trace = reports / f"{phase_number:02d}-{phase}-reasoning.md"
    trace.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return trace


def _write_reports(
    run_directory: Path,
    trajectory: Trajectory,
    phase_number: int,
    phase: str,
    summary: str,
    final: bool,
    model_line: str | None = None,
    render_answer: Callable[[str, str], str] | None = None,
    catalog_path: Path | None = None,
) -> tuple[Path, Path | None]:
    """Preserve a phase account and expose a completed interpretation as the answer.

    :param model_line: The model of the phase (:func:`model_client.provenance_line`),
        appended to both reports so that each names the weights behind it.
    :param render_answer: Builds ``answer.md`` around the phase account and the
        whole phase report, for a study (:func:`study.render_answer`); the phase
        report stays the plain account.
    :param catalog_path: The catalog the phase ran with, for the settings table
        when the phase directory holds no staged copy.
    """
    reports = run_directory / "reports"
    reports.mkdir(parents=True, exist_ok=True)
    account = summary
    if tuning := _tuning_section(run_directory / "phases" / f"{phase_number:02d}-{phase}", catalog_path):
        summary = f"{summary}\n\n{tuning}"
    if model_line:
        summary = f"{summary}\n\n---\n\n_{model_line}_"
        account = f"{account}\n\n---\n\n_{model_line}_"
    phase_report = reports / f"{phase_number:02d}-{phase}.md"
    phase_report.write_text(summary + "\n", encoding="utf-8")
    reasoning_trace = _write_reasoning_trace(
        trajectory.path, reports, phase_number, phase
    )
    final_report: Path | None = None
    if final:
        final_report = run_directory / "answer.md"
        # A study lists every experiment's settings itself (study.render_answer).
        answer = render_answer(account, summary) if render_answer else summary + "\n"
        final_report.write_text(answer, encoding="utf-8")
        # answer.md is the study's current answer, and executing a design or a
        # follow-up removes it; the phase keeps its own copy.
        (reports / f"{phase_number:02d}-{phase}-answer.md").write_text(
            answer, encoding="utf-8")
    trajectory.record(
        "artifact", phase=phase, phase_number=phase_number,
        phase_report=str(phase_report),
        reasoning_trace=str(reasoning_trace),
        final_report=str(final_report) if final_report else None,
    )
    return phase_report, final_report


def _tuning_section(phase_directory: Path, catalog_path: Path | None) -> str | None:
    """Disclose what differs between the systems of the specification this phase validated.

    Written by the harness from ``validated-experiment.yml``, so the disclosure
    that comparable tuning effort asks for (handbook M2.4) does not depend on
    the model's account.

    :param phase_directory: The phase's directory under ``phases/``.
    :param catalog_path: Fallback catalog when the phase staged none.
    :return: A Markdown section, or ``None`` when the phase validated no
        specification comparing several systems.
    :rtype: str | None
    """
    specification = phase_directory / tools._VALIDATED_SPEC
    catalog = phase_directory / tools._STAGED_CATALOG
    if not catalog.is_file():
        catalog = catalog_path
    if not specification.is_file() or catalog is None:
        return None
    table = validation.describe_tuning_differences(str(specification), str(catalog))
    if table is None:
        return None
    return "\n".join([
        "## Settings that differ between systems",
        "",
        "_Listed by the harness from the specification validated in this phase: "
        "each value with its source (override, derive, profile, catalog default, "
        "or the template's own value); a resource sweep shows one value per "
        "configuration._",
        "",
        *table,
    ])


def _report_unreachable(
    error: model_client.ModelUnreachable, base_url: str, trajectory: Trajectory,
) -> int:
    """Report an endpoint that never answered, the way setup mistakes are reported.

    :param error: The failure raised by the model adapter.
    :param base_url: Endpoint the phase was configured to use.
    :param trajectory: Event log, so an abandoned phase is still auditable.
    :return: Process exit code.
    :rtype: int
    """
    trajectory.record("aborted", reason="model endpoint unreachable", base_url=base_url)
    print(f"error: no answer from the model endpoint at {base_url}. Check that a "
          "server is running there and that --base-url matches it, including the "
          "/v1 suffix most OpenAI-compatible servers expect; pass --base-url or "
          "set AGENT_BASE_URL.", file=sys.stderr)
    print(f"  {error}", file=sys.stderr)
    return 2


def _report_context_exhausted(
    error: model_client.ContextWindowExhausted, max_tokens: int, trajectory: Trajectory,
) -> int:
    """Report a conversation that outgrew the server's context window.

    :param error: The failure raised by the model adapter.
    :param max_tokens: Per-turn ceiling the phase was configured with.
    :param trajectory: Event log, so an abandoned phase is still auditable.
    :return: Process exit code.
    :rtype: int
    """
    trajectory.record("aborted", reason="context window exhausted", max_tokens=max_tokens)
    # Each turn's output is already narrowed to the room the window leaves, so
    # a smaller --max-tokens would not have helped; the conversation itself is
    # what no longer fits.
    print("error: the conversation no longer leaves room for an answer within the "
          "model server's context window, even with this turn's output narrowed "
          f"below --max-tokens ({max_tokens}). Rerun the phase so it starts from a "
          "fresh context, or serve the model with a larger context window.",
          file=sys.stderr)
    print(f"  {error}", file=sys.stderr)
    return 2


class _SetupError(Exception):
    """A phase cannot start: a missing or wrong argument, file or folder (exit code 2)."""


def _phase_paths(args, root: Path) -> tuple:
    """Resolve the report, result folder, shared agent state and investigation directory of a phase.

    :param args: Parsed command line.
    :param root: Repository root.
    :return: ``(explicit_report, results, inbox, status, source, run_directory)``;
        ``source`` is the investigation an interpretation continues, or None.
    :rtype: tuple
    :raises _SetupError: For a wrong ``--report``, no result folder, or a
        ``--run`` without trajectory.
    """
    explicit_report = (
        _resolve_investigation(root, args.report) if args.report else None
    )
    if explicit_report is not None and (
        explicit_report.name != "index.md" or explicit_report.parent.name != "report"
    ):
        raise _SetupError("--report must name a report/index.md entry point")
    results = Path(args.results).resolve() if args.results else tools.default_result_root(root)
    if results is None and args.phase == "interpret" and explicit_report is not None:
        results = explicit_report.parent.parent.parent
    if results is None:
        raise _SetupError("no result folder. Bexhoma reads one from cluster.config "
                          "(cp k8s-cluster.config cluster.config), or pass --results / set "
                          "AGENT_RESULTS")
    trajectories = (
        root / args.trajectories if args.trajectories
        else results / _TRAJECTORY_SUBDIR
    )
    # The draft inbox and the per-experiment status files are shared, cross-run
    # agent state, so they sit beside the investigation directories rather than
    # in the checkout -- the same move the trajectories themselves already made.
    inbox = args.inbox or str(trajectories / _DEFAULT_INBOX)
    status = args.status or str(trajectories / _DEFAULT_STATUS)
    source: Path | None = None
    if args.phase in ("design", "baseline"):
        run_directory = _new_investigation_directory(trajectories)
    else:
        source = _resolve_investigation(root, args.run) if args.run else None
        if source is not None and not (source / "trajectory.jsonl").is_file():
            raise _SetupError(f"investigation has no trajectory: {source}")
        if source is None and not args.report:
            raise _SetupError("interpretation requires --run or --report")
        run_directory = source or _new_investigation_directory(trajectories)
    return explicit_report, results, inbox, status, source, run_directory


def _interpret_inputs(args, root: Path, source: Path | None, explicit_report: Path | None,
                      results: Path) -> tuple:
    """Return what the interpret phase works on: task, specification, report and follow-up budget.

    The task and specification come from the investigation it continues, the
    archived ``experiment.yml`` of the result, or the command line.

    :param args: Parsed command line.
    :param root: Repository root.
    :param source: Investigation the phase continues, or None.
    :param explicit_report: ``--report``, or None.
    :param results: Result folder.
    :return: ``(task, specification, report, carried_followups)``.
    :rtype: tuple
    :raises _SetupError: If the finished report does not exist.
    """
    if source is not None:
        task, specification, code, carried_followups = _carry_forward(source, root)
    else:
        task, specification, code, carried_followups = args.task or "", None, None, None
    report = explicit_report if explicit_report is not None else (
        results / str(code) / "report" / "index.md"
    )
    if not report.is_file():
        raise _SetupError(f"finished report not found: {report}")
    result_directory = report.parent.parent
    code = result_directory.name
    archived_specification = result_directory / "experiment.yml"
    if archived_specification.is_file():
        specification = archived_specification.read_text(encoding="utf-8")
        if not task:
            try:
                experiment = yaml.safe_load(specification)
            except yaml.YAMLError:
                experiment = None
            if isinstance(experiment, dict):
                task = str(
                    experiment.get("hypothesis")
                    or experiment.get("title")
                    or "Interpret this experiment."
                )
    if not task:
        task = "Interpret this experiment according to its result contract."
    return task, specification, report, carried_followups


def _scaling_factor(specification: str | None) -> Any:
    """Return the scale factor of a specification, given as text or as a file path.

    :param specification: YAML text, or the path of a submitted specification.
    :return: ``workload.params.scaling_factor``, or ``None`` when absent or unreadable.
    """
    if not specification:
        return None
    text = specification
    if "\n" not in specification:
        try:
            text = Path(specification).read_text(encoding="utf-8")
        except (OSError, ValueError):
            return None
    try:
        experiment = yaml.safe_load(text)
        return experiment["workload"]["params"].get("scaling_factor")
    except (yaml.YAMLError, KeyError, TypeError, AttributeError):
        return None


def _no_experiment_reason(outcome: dict[str, Any], attempts: int, dry_run: bool) -> str | None:
    """Say why a design phase ended without an experiment, when that end is final.

    A spec that validated but was not handed over is a submission problem, and
    the study stays resumable; so does a dry run, which never submits by design.

    :param outcome: What :func:`run_design` returned.
    :param attempts: The validate budget of the phase.
    :param dry_run: Whether submission was withheld.
    :return: ``budget_exhausted``, ``refused`` or ``design_failed``, or ``None``
        when the study goes on.
    """
    if outcome.get("code") or dry_run:
        return None
    if outcome.get("turns", 0) >= _TURNS_PER_ATTEMPT * attempts + _CLOSING_TURNS:
        return "budget_exhausted"
    if outcome.get("validated_path"):
        return None
    if not outcome.get("attempts_used"):
        return "refused" if (outcome.get("summary") or "").strip() else None
    return "design_failed"


def _record_design(
    record: dict[str, Any], run_directory: Path, outcome: dict[str, Any],
    attempts: int, dry_run: bool,
) -> None:
    """Record a design phase in the study: its experiment, or why there is none."""
    if outcome.get("code"):
        study.add_experiment(record, str(outcome["code"]), "initial", None,
                             _scaling_factor(outcome.get("submitted_spec")))
    elif reason := _no_experiment_reason(outcome, attempts, dry_run):
        study.finish(record, "no_experiment", reason, answer="answer.md")
    elif dry_run and outcome.get("validated_path"):
        study.finish(record, "designed", answer="answer.md")
    study.save(run_directory, record)


def _record_interpretation(
    record: dict[str, Any], run_directory: Path, result_directory: Path,
    specification: str | None, outcome: dict[str, Any], model: str,
) -> None:
    """Record an interpretation in the study: its model, the result's standing and any follow-up.

    :param record: The study record.
    :param run_directory: The study directory.
    :param result_directory: The interpreted result folder.
    :param specification: Its archived experiment.yml.
    :param outcome: What :func:`run_interpret` returned.
    :param model: The served model id of the interpretation.
    """
    code = result_directory.name
    # A rerun of an interpretation that failed, whose follow-up never
    # validated, or that ended without a closing answer, resumes the study.
    if record.get("status") in ("failed", "followup_failed", "no_closing_answer"):
        record["status"] = "running"
        for key in ("failure", "finished"):
            record.pop(key, None)
    try:
        experiment = yaml.safe_load(specification) if specification else None
    except yaml.YAMLError:
        experiment = None
    parent = experiment.get("follow_up_of") if isinstance(experiment, dict) else None
    # A study started before study records existed lists none of its experiments.
    study.add_experiment(record, code, "follow_up" if parent else "initial",
                         str(parent) if parent else None, _scaling_factor(specification))
    summary = study.summary_file(run_directory, result_directory.parent, code)
    if summary is not None and summary.is_file():
        study.set_interpreted_by(record, code, model)
    study.set_standing(record, code, *study.derive_standing(result_directory, summary))
    if outcome.get("code"):
        decision = outcome.get("followup_decision") or {}
        study.add_experiment(
            record, str(outcome["code"]),
            "repeat" if decision.get("independent_repeat") is True else "follow_up",
            code, _scaling_factor(outcome.get("submitted_spec")))
    study.save(run_directory, record)


def _followup_not_validated(outcome: dict[str, Any]) -> bool:
    """Return whether an interpretation chose a follow-up that never validated.

    The verdict was recorded, but no follow-up specification passed validation,
    so there is neither a submitted experiment nor a design to execute later. A
    validated follow-up that the cluster refused is not this case: submitting
    it again can still succeed.

    :param outcome: What :func:`run_interpret` returned.
    :rtype: bool
    """
    decision = outcome.get("followup_decision") or {}
    return (
        decision.get("action") == "followup"
        and not outcome.get("phase_complete")
        and bool(outcome.get("hypothesis_verdict"))
        and not outcome.get("validated_path")
        and not outcome.get("code")
    )


def _closing_answer_missing(outcome: dict[str, Any]) -> bool:
    """Return whether an interpretation recorded its verdict but wrote no closing answer.

    The model spent its last turn thinking and returned no text, so the phase
    is incomplete. Without a submitted follow-up nothing is left to run, so the
    study ends rather than staying "running". A submitted follow-up is still
    running, and its interpretation continues the study.

    :param outcome: What :func:`run_interpret` returned.
    :rtype: bool
    """
    return (
        bool(outcome.get("closing_answer_missing"))
        and not outcome.get("phase_complete")
        and bool(outcome.get("hypothesis_verdict"))
        and not outcome.get("code")
    )


def _study_answer(
    record: dict[str, Any] | None, run_directory: Path, results: Path, phase: str,
    final: bool, outcome: dict[str, Any],
) -> tuple[bool, Callable[[str, str], str] | None]:
    """Close the study when its answer is final, and say how to render that answer.

    :param record: The study record, or ``None`` outside a study.
    :param run_directory: The study directory.
    :param results: Bexhoma's result folder.
    :param phase: The phase that just ran.
    :param final: Whether the phase's account is the final answer.
    :param outcome: What the phase returned.
    :return: Whether an ``answer.md`` is written, and the function that builds
        it around the phase account, or ``None`` for the plain account.
    :rtype: tuple[bool, Callable[[str, str], str] | None]
    """
    if record is None:
        return final, None
    if final and phase == "interpret":
        study.finish(record, "incomplete" if outcome.get("incomplete_record") else "answered",
                     answer="answer.md")
        study.save(run_directory, record)
    elif phase == "interpret" and _followup_not_validated(outcome):
        # The verdict is recorded and nothing is left to run, so the study does
        # not stay "running". The phase still counts as incomplete, so a
        # lifecycle repeats it, and that rerun reopens the study.
        study.finish(record, "followup_failed", answer="answer.md")
        study.save(run_directory, record)
        final = True
    elif phase == "interpret" and _closing_answer_missing(outcome):
        # The same for a verdict without a closing answer: the phase stays
        # incomplete, the study ends, and a rerun reopens it.
        study.finish(record, "no_closing_answer", answer="answer.md")
        study.save(run_directory, record)
        final = True
    # A design that ended without an experiment has an answer too: its reason.
    final = final or record.get("status") == "no_experiment"
    if record.get("status") == "running":
        return final, None
    return final, functools.partial(study.render_answer, run_directory, record, results)


def _phase_outcome(args, outcome: dict) -> tuple:
    """Return whether a phase is complete, whether its report is final, and its closing account.

    :param args: Parsed command line.
    :param outcome: What the phase returned.
    :return: ``(complete, final, summary_text)``.
    :rtype: tuple
    """
    complete = outcome.get("phase_complete")
    if complete is None:
        complete = bool(outcome.get("code")) or (
            bool(outcome.get("summary"))
            and (args.phase == "interpret" or args.dry_run)
        )
    final = bool(complete) and not outcome.get("code")
    summary_text = outcome.get("summary") or ""
    if not summary_text:
        print("error: the model produced no closing answer; it most likely spent the "
              "whole per-turn token budget thinking. Raise --max-tokens and retry.",
              file=sys.stderr)
        # The closing prose is not the deliverable. When the phase's real work
        # already succeeded, stand in for the missing account so the report is
        # not blank; only a phase that also failed its work is left to
        # _phase_account below.
        if complete:
            summary_text = _fallback_summary(args.phase, outcome)
    return complete, final, summary_text


def _print_phase_result(phase: str, run_directory: Path, trajectory: Trajectory, phase_report: Path,
                        outcome: dict, complete) -> int:
    """Print where the phase left its results and, for an incomplete phase, why.

    :param phase: Name of the phase.
    :param run_directory: Investigation directory.
    :param trajectory: Trajectory of the investigation.
    :param phase_report: Report of the phase.
    :param outcome: What the phase returned.
    :param complete: Whether the phase is complete.
    :return: Process exit code; zero for a complete phase.
    :rtype: int
    """
    print(f"investigation: {run_directory}")
    print(f"trajectory: {trajectory.path}")
    print(f"phase report: {phase_report}")
    print(f"reasoning trace: {phase_report.with_name(phase_report.stem + '-reasoning.md')}")
    for key in ("validated_path", "code", "files_read", "bytes_read", "characters_returned"):
        if outcome.get(key):
            print(f"  {key}: {outcome[key]}")
    if complete and (warning := _spent_budget_warning(trajectory.path)):
        print(warning, file=sys.stderr)
    if not complete:
        for line in _phase_account(trajectory.path, phase, outcome):
            print(line, file=sys.stderr)
        return 1
    return 0


#: Name of the file a crashed phase leaves its traceback in, in its phase directory.
CRASH_TRACEBACK = "traceback.txt"


def _record_crash(crash: dict[str, Any], error: BaseException) -> None:
    """Keep a crashed phase's traceback in its investigation directory, and fail its study.

    The traceback otherwise goes only to the console, and a cohort prints a
    replica's last refusal, which was the agent's own and not the cause. The
    study would stay ``running`` with nothing left to run it, so a study still
    running is closed as ``failed``; one the phase already closed keeps its status.

    :param crash: ``trajectory``, ``phase``, ``run_directory`` and
        ``directory`` (the phase directory) of the running phase.
    :param error: The exception that ended it.
    """
    path = crash["directory"] / CRASH_TRACEBACK
    reason = f"crashed: {type(error).__name__}: {error}"
    try:
        path.write_text("".join(traceback.format_exception(error)), encoding="utf-8")
        crash["trajectory"].record(
            "phase_error", phase=crash["phase"], traceback=str(path), reason=reason)
        record = study.load(crash["run_directory"])
        if record is not None and record.get("status") == "running":
            study.finish(record, "failed", failure=f"{crash['phase']} {reason}")
            study.save(crash["run_directory"], record)
    except OSError:
        # The original error is the one to report; never mask it with this one.
        pass


def main() -> int:
    """Run one phase from the command line.

    An exception the phase does not handle is recorded in the investigation
    directory and raised again, so the exit code and the console stay as they were.

    :return: Process exit code; zero when the phase produced what it should.
    :rtype: int
    """
    crash: dict[str, Any] = {}
    try:
        return _main(crash)
    except Exception as error:
        if crash:
            _record_crash(crash, error)
        raise


def _main(crash: dict[str, Any]) -> int:
    """Run one phase; :func:`main` without the crash record.

    :param crash: Filled with the phase's trajectory and directory once they exist.
    :return: Process exit code; zero when the phase produced what it should.
    :rtype: int
    """
    # Fills AGENT_MODEL/AGENT_BASE_URL/AGENT_API_KEY from the repository's .env
    # when they are not already exported, so the parser defaults below see them.
    # A real environment variable wins over the file, and a flag over both.
    load_dotenv()
    args = _build_parser().parse_args()
    if not args.model:
        print("error: no model given; pass --model or set AGENT_MODEL", file=sys.stderr)
        return 2
    try:
        extra_body = _parse_extra_body(args.extra_body)
    except ValueError as error:
        print(f"error: {error}", file=sys.stderr)
        return 2

    root = Path(args.root).resolve()
    try:
        explicit_report, results, inbox, status, source, run_directory = _phase_paths(args, root)
    except _SetupError as error:
        print(f"error: {error}", file=sys.stderr)
        return 2

    phase_number = _phase_number(run_directory)
    phase_directory = run_directory / "phases" / f"{phase_number:02d}-{args.phase}"
    phase_directory.mkdir(parents=True, exist_ok=True)
    _record_run_directory(args.run_record, run_directory)
    trajectory = Trajectory(run_directory)
    crash.update(trajectory=trajectory, phase=args.phase, run_directory=run_directory,
                 directory=phase_directory)
    model = model_client.ChatModel(model=args.model, base_url=args.base_url,
                                   api_key=args.api_key, temperature=args.temperature,
                                   max_tokens=args.max_tokens,
                                   enable_thinking=args.enable_thinking,
                                   extra_body=extra_body)
    try:
        model.resolve_served_model()
    except model_client.ModelNotServed as error:
        trajectory.record("setup_error", error=str(error))
        print(f"error: {error}", file=sys.stderr)
        return 2
    # An empty value is how a run is deliberately asked to design without the
    # handbook, which is the other arm of the with/without ablation. A path that
    # names no file is a typo, and silently designing without the handbook would
    # turn it into a different experiment than the one that was asked for. The
    # baseline phase uses no handbook at all, so the path is not consulted there.
    method_path = args.method or None
    if (
        args.phase != "baseline"
        and method_path is not None
        and not (root / method_path).is_file()
    ):
        print(f"error: no experiment design handbook at {root / method_path}. "
              "Pass an existing --method, or an empty one (set AGENT_METHOD empty) "
              "to design without a handbook.", file=sys.stderr)
        return 2
    # The baseline phase has no tools and no design space, so it needs no
    # workspace; building one would only assert a catalog it never reads.
    workspace = None if args.phase == "baseline" else tools.Workspace(
        root=str(root), inbox=inbox, catalog_path=args.catalog,
        environment_path=args.environment or None, method_path=method_path,
        results_root=str(results),
        status_dir=status, run_directory=phase_directory,
        allow_parallel_runs=args.allow_parallel_runs)
    if workspace is not None:
        window = model.context_window()
        if not isinstance(window, int):
            window = None
        workspace.set_read_budget(tools.read_budget_for_window(window, args.max_tokens))
        trajectory.record("read_budget", context_window=window,
                          max_tokens=args.max_tokens, characters=workspace.read_budget)

    print(f"{args.phase} phase with {model.model} at {args.base_url}", flush=True)
    print(f"investigation: {run_directory}", flush=True)

    # The study record; a bare-model baseline and a standalone --report have none.
    record: dict[str, Any] | None = None
    if args.phase == "baseline":
        if not args.task:
            print("error: --task is required for the baseline phase", file=sys.stderr)
            return 2
        (run_directory / "task.txt").write_text(args.task + "\n", encoding="utf-8")
        try:
            outcome = run_baseline(task=args.task, model=model, trajectory=trajectory)
        except model_client.ModelUnreachable as error:
            return _report_unreachable(error, args.base_url, trajectory)
        except model_client.ContextWindowExhausted as error:
            return _report_context_exhausted(error, args.max_tokens, trajectory)
    elif args.phase == "design":
        if not args.task:
            print("error: --task is required for the design phase", file=sys.stderr)
            return 2
        catalog = root / args.catalog
        if not catalog.is_file():
            print(f"error: catalog not found at {catalog}", file=sys.stderr)
            return 2
        (run_directory / "task.txt").write_text(args.task + "\n", encoding="utf-8")
        record = study.create(run_directory, str(model.model))
        try:
            outcome = run_design(
                task=args.task, workspace=workspace, model=model, trajectory=trajectory,
                catalog_path=args.catalog,
                catalog_sha256=hashlib.sha256(catalog.read_bytes()).hexdigest(),
                environment_path=(
                    args.environment if (root / args.environment).is_file() else None
                ),
                method_path=method_path,
                attempts=args.attempts, followups=args.followups, dry_run=args.dry_run)
        except model_client.ModelUnreachable as error:
            return _report_unreachable(error, args.base_url, trajectory)
        except model_client.ContextWindowExhausted as error:
            return _report_context_exhausted(error, args.max_tokens, trajectory)
        _record_design(record, run_directory, outcome, args.attempts, args.dry_run)
    else:
        try:
            task, specification, report, carried_followups = _interpret_inputs(
                args, root, source, explicit_report, results)
        except _SetupError as error:
            print(f"error: {error}", file=sys.stderr)
            return 2
        result_directory = report.parent.parent
        task_file = run_directory / "task.txt"
        if not task_file.is_file():
            task_file.write_text(task + "\n", encoding="utf-8")
        result_contract = result_directory / "contract_result.yml"
        record = study.load(run_directory)
        try:
            outcome = run_interpret(
                task=task, report_path=str(report), specification=specification,
                workspace=workspace, model=model, trajectory=trajectory,
                study_id=study.study_id(run_directory) if record is not None else None,
                study_directory=run_directory if record is not None else None,
                summary_beside_result=args.summary_beside_result,
                result_contract_path=(
                    str(result_contract) if result_contract.is_file()
                    else _DEFAULT_RESULT_CONTRACT
                ),
                followups=min(args.followups, carried_followups)
                if carried_followups is not None else args.followups,
                catalog_path=args.catalog,
                environment_path=(
                    args.environment if (root / args.environment).is_file() else None
                ),
                method_path=method_path,
                attempts=args.attempts, dry_run=args.dry_run)
        except model_client.ModelUnreachable as error:
            return _report_unreachable(error, args.base_url, trajectory)
        except model_client.ContextWindowExhausted as error:
            return _report_context_exhausted(error, args.max_tokens, trajectory)
        except InterpretationIncomplete as error:
            print(f"error: {error}", file=sys.stderr)
            # Without a record there is neither an answer nor a follow-up, so the
            # study would otherwise stay "running" with nothing left to run.
            if record is not None:
                study.finish(record, "failed", failure=(
                    f"interpretation of {result_directory.name}: {error}"))
                study.save(run_directory, record)
            return 1
        if record is not None:
            _record_interpretation(record, run_directory, result_directory,
                                   specification, outcome, str(model.model))

    complete, final, summary_text = _phase_outcome(args, outcome)
    final, render = _study_answer(record, run_directory, results, args.phase, final, outcome)
    phase_report, _ = _write_reports(
        run_directory, trajectory, phase_number, args.phase, summary_text, final,
        model_client.provenance_line(
            model_client.model_provenance(model.model, model.base_url)),
        render_answer=render, catalog_path=root / args.catalog,
    )

    return _print_phase_result(args.phase, run_directory, trajectory, phase_report, outcome, complete)


if __name__ == "__main__":
    sys.exit(main())
