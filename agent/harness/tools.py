"""The tools the design-phase agent may call, and the path policy bounding them.

The whitelist in :class:`Workspace` is the contract boundary. The agent can only
write where this module lets it, so "the run stayed inside the contract" is a
property the harness enforces rather than a rule the prompt asks for. The model
gets no shell, network, or direct cluster access; ``submit`` can only launch the
validated specification through the fixed experiment entry point.

Authors: Leonhard Liu
Copyright (C) 2026 Patrick K. Erdelt
SPDX-License-Identifier: AGPL-3.0-or-later
See LICENSE for details.
"""
from __future__ import annotations

import ast
import hashlib
import itertools
import json
import math
import os
import re
import shutil
import statistics
import subprocess
import sys
import time
from collections.abc import Sequence
from pathlib import Path
from typing import Any

import yaml

from agent.harness import validation
from agent.harness import _runlock

__all__ = [
    "ToolError", "Workspace", "default_result_root", "derive_state",
    "experiment_state", "without_submit", "TERMINAL_STATES",
    "DESIGN_TOOLS", "INTERPRET_TOOLS", "FOLLOWUP_AUTHOR_TOOLS",
    "NO_COMPARISON_TABLES",
]

#: A benchmarking page without either per-query comparison tables or a
#: characterisable numeric sweep has nothing the deterministic assessor can use.
NO_COMPARISON_TABLES = (
    "the report has no recognizable per-phase or per-query comparison tables"
)

#: Bexhoma reads its settings from this file in the working directory, and the
#: experiment path the agent submits through does not let a caller choose
#: another one. Reading the same file is therefore how the agent and Bexhoma
#: agree on where results land, on any cluster, without a second setting.
_CLUSTER_CONFIG = "cluster.config"

#: Suffixes a written specification may carry. The write tool exists to produce
#: an experiment.yml and nothing else, so anything else is refused rather than
#: silently accepted and then rejected by the YAML loader.
_SPEC_SUFFIXES = (".yml", ".yaml")

#: Evidence is cited the way the result contract records it, so a record stays
#: valid when its result folder moves; absolute read paths are accepted too.
_EVIDENCE_PATHS_DESCRIPTION = (
    "Files you opened with read_file, relative to the result folder, e.g. "
    "report/index.md. The absolute path you read is accepted as well."
)

#: The inbox is shared by agent runs started side by side, and the model picks
#: its draft's name, usually from the task. A name another run already holds is
#: therefore given a two-digit counter instead of being overwritten.
_DRAFT_COUNTER = re.compile(r"^(?P<base>.+)_(?P<number>\d{2})$")
_DRAFT_COUNTER_LIMIT = 99

#: How long submit waits for bexhoma to create its preassigned result folder.
#: The run itself continues long after this.
_CODE_WAIT_SECONDS = 120
_RUN_LOCK = ".bexhoma-agent.lock"
#: Status-file states of an experiment that has not reached a terminal one.
_UNFINISHED_STATES = ("reserved", "starting", "running")
#: Terminal states: ``finished`` has a report; ``stopped`` started its result
#: folder but its process ended without a report, whether stopped or crashed;
#: ``failed`` ended before it created a result folder.
TERMINAL_STATES = ("finished", "stopped", "failed")
_SUBMITTED_SPEC = "submitted-experiment.yml"
#: Archived beside the phase's own trajectory whenever validation fully
#: passes, so a dry run still leaves the design behind even though it is
#: never handed to :meth:`Workspace.submit`.
_VALIDATED_SPEC = "validated-experiment.yml"
_STAGED_CATALOG = "submitted-contract_catalog.yml"
_STAGED_RESULT_CONTRACT = "submitted-contract_result.yml"
_STAGED_ENVIRONMENT = "submitted-environment.yml"
#: The handbook and its appendix travel with the result as they were when the
#: design was written: they shaped it, and the trajectory holds only a digest.
_ARCHIVED_HANDBOOK = "handbook.md"
_ARCHIVED_HANDBOOK_APPENDIX = "handbook_appendix.md"

#: Largest slice of a single file handed back by :meth:`Workspace.read_file`.
#: bexhoma's report is written for a human with a scrollbar: its six pages come
#: to roughly 700k tokens, more than ten times what the model can hold. Reading
#: one of the big pages whole ends the run with a context-length error, so a
#: read is capped and the agent is told in the payload that it was cut.
_READ_CHARACTER_LIMIT = 24_000
#: A section is already a targeted read, so keep it smaller than a whole-file
#: read. The agent can request a more specific nested heading when necessary.
_SECTION_CHARACTER_LIMIT = 12_000
#: Contracts and specifications are semantic units: return them complete or
#: reject them, never silently remove their tail.
_AUTHORITATIVE_CHARACTER_LIMIT = 56_000
_AUTHORITATIVE_FILENAMES = {
    "contract_catalog.yml", "contract_result.yml", "handbook.md",
    "environment.yml", "experiment.yml", "submitted-experiment.yml",
}
#: Ceiling on file text returned during one model conversation when the served
#: context window is unknown. This bounds prompt growth even when the model
#: keeps opening large evidence pages.
_READ_CONTEXT_CHARACTER_LIMIT = 110_000
#: Share of the prompt room (context window minus the per-turn output ceiling)
#: that file text may occupy. The rest holds the system prompt, the task, tool
#: calls and the model's own earlier turns.
_READ_SHARE_OF_PROMPT_ROOM = 0.6
#: Characters per token when sizing the read budget. Contract YAML and English
#: prose tokenize at roughly 3.5 to 4 characters per token; 3.5 errs low.
_READ_CHARACTERS_PER_TOKEN = 3.5


def read_budget_for_window(context_window: int | None, max_tokens: int) -> int:
    """Size one conversation's file-reading allowance from the model's window.

    Every turn reserves ``max_tokens`` for the answer, so only the rest of the
    window can hold the prompt. File text gets a fixed share of that rest.

    :param context_window: Tokens the server accepts per request, or ``None``
        when it does not publish the figure.
    :param max_tokens: The per-turn output ceiling.
    :return: Cumulative characters of file text one conversation may receive.
    :rtype: int
    """
    if context_window is None:
        return _READ_CONTEXT_CHARACTER_LIMIT
    prompt_room = max(context_window - max_tokens, 0)
    return int(prompt_room * _READ_SHARE_OF_PROMPT_ROOM * _READ_CHARACTERS_PER_TOKEN)

#: A phase is suspicious when its aggregate latency differs by at least this
#: factor from the median of the other repetitions at the same concurrency.
#: The result remains usable; this is a disclosure gate, not an invalidation.
_REPETITION_ANOMALY_RATIO = 3.0
#: Relative noise assumed for a single measurement even when its repetitions
#: agree exactly. One repetition, or repetitions that happen to land on the
#: same value, would otherwise claim perfect precision and make every step look
#: resolvable. Like observed scatter it shrinks with the number of repetitions.
_SHAPE_NOISE_FLOOR = 0.05

#: Factors the catalog lets an experiment isolate. Everything the contract can
#: express is characterisable; anything else is refused at design time.
_DISCRIMINATING_FACTORS = {"system", "concurrency", "cpu", "memory", "storage_class"}
#: Of those, the factors whose levels have no order: they are ranked at each
#: fixed context, never fitted to a curve.
_CATEGORICAL_FACTORS = ("system", "storage_class")

#: Aggregate metrics worth characterising, by the direction that is an
#: improvement. Exact names first, then substrings so a benchmarker this
#: contract has not met yet still yields a characterisation.
_HIGHER_IS_BETTER = (
    "[OVERALL].Throughput(ops/sec)", "Throughput@Size", "Power@Size [~Q/h]",
)
_LOWER_IS_BETTER = ("Geo Times [s]",)
_METRIC_SUBSTRINGS = (
    ("throughput", "higher_is_better"), ("latency", "lower_is_better"),
)

#: A phase rate the report forms by adding up its pods' own rates (YCSB), and the
#: per-pod duration each of those rates was measured over.
#: Report headings the assessor reads its per-phase evidence from. The pooled
#: table counts only queries that succeeded in every connection; the other two
#: (DBMSBenchmarker, report schema 1.9.0) say which phase completed which query,
#: and give the pooled metrics over the phases that completed all of them.
_PER_PHASE = "#### Per Phase"
_PER_PHASE_COMPLETE = "#### Per Phase (Complete Phases Only)"
_QUERY_COMPLETION = "#### Query Completion per Phase"
_LATENCY_COMPLETE = "### Latency of Timer Execution [ms] (Complete Phases Only)"
_PHASE_FACTORS = "#### Phase Factors"
#: Columns of Phase Factors that name a phase's place, not its setup.
_PHASE_PLACE = ("configuration", "experiment_run", "client")
#: Complete repetitions every level of a sweep, and every system of a ranking,
#: needs before the assessor builds a claim from complete phases only. Policy,
#: chosen conservative: one surviving repetition cannot show its level's
#: noise, and a level that kept only one of its runs mostly failed.
_MIN_COMPLETE_REPETITIONS = 2

_SUMMED_RATE = "[OVERALL].Throughput(ops/sec)"
_POD_DURATION_MS = "[OVERALL].RunTime(ms)"
_MILLISECONDS_PER_SECOND = 1000.0

#: Policy, not a scientific boundary: how far a summed rate may exceed its
#: common-duration approximation before no shape or ranking is built on it. It
#: is set to catch large distortions, such as the doubled rates of 2026-09-24.
_RATE_DISCREPANCY_LIMIT = 0.20

#: Relative slack for a phase rate to count as the sum of its pods' rates, which
#: the report rounds to two decimals each.
_RATE_ROUNDING_TOLERANCE = 1e-3

#: Unit each ordered factor is swept in, for the assessor's own prose.
_FACTOR_UNITS = {"concurrency": "clients", "cpu": "cores", "memory": "GiB"}

#: Shapes an ordered series may take. They describe the series, not whether it
#: is good news: a latency series that rises throughout is getting worse.
_SHAPE_VALUES = {
    "rises_throughout", "falls_throughout", "saturates_at_level",
    "reverses_beyond_level", "flat", "non_monotone",
}

_MARKDOWN_HEADING = re.compile(r"^(#{1,6})[ \t]+(.+?)\s*$", re.MULTILINE)
_MARKDOWN_LINK = re.compile(r"!?\[[^]]*]\(([^)]+)\)")


class ToolError(Exception):
    """Raised when a tool call is refused, most often for leaving the write scope.

    :ivar kind: Stable name of the refusal, returned beside its message so the
        model, the trajectory and the tests can tell refusals apart without
        depending on their wording.
    """

    def __init__(self, message: str, kind: str) -> None:
        super().__init__(message)
        self.kind = kind


def default_result_root(
    root: Path, cluster_config: str = _CLUSTER_CONFIG,
) -> Path | None:
    """Return the result folder Bexhoma is configured to write into.

    The agent waits for the exact directory Bexhoma creates, so this is read
    from Bexhoma's own configuration rather than defaulted to a path this
    package invented. A relative value resolves against the repository, which
    lets a checkout keep its results beside itself; an absolute one is used as
    given.

    :param root: Repository root, for resolving relative paths.
    :param cluster_config: Bexhoma's cluster configuration file.
    :return: The configured result folder, or ``None`` when the file is absent
        or does not declare one.
    :rtype: Path | None
    """
    source = Path(cluster_config)
    if not source.is_absolute():
        source = root / source
    try:
        configured = ast.literal_eval(
            source.read_text(encoding="utf-8"))["benchmarker"]["resultfolder"]
    except (OSError, SyntaxError, ValueError, KeyError, TypeError):
        return None
    if not isinstance(configured, str) or not configured.strip():
        return None
    # Bexhoma normalises Windows paths this way before using the value, so the
    # two sides would otherwise disagree on a Windows-authored configuration.
    folder = Path(configured.replace("\\", "/").replace("C:", ""))
    return folder if folder.is_absolute() else (root / folder)


def derive_state(entry: dict[str, Any]) -> str | None:
    """Derive an experiment's state from its status entry and its result folder.

    A report makes it ``finished``. A process that is gone without a report
    makes it ``stopped`` once it had created its result folder, else
    ``failed``. Otherwise the recorded state stands.

    :param entry: A status file's content, with ``results`` and ``pid``.
    :return: The state.
    :rtype: str | None
    """
    state = entry.get("state")
    results = entry.get("results")
    result_directory = Path(str(results)) if results else None
    if result_directory is not None and (result_directory / "report" / "index.md").is_file():
        return "finished"
    if state in TERMINAL_STATES:
        return state
    pid = entry.get("pid")
    if isinstance(pid, int) and pid > 0 and not _runlock.pid_alive(pid):
        return "stopped" if result_directory is not None and result_directory.is_dir() else "failed"
    return state


def experiment_state(status_dir: Path, code: str) -> str | None:
    """Return the derived state of one submitted experiment.

    :param status_dir: The folder of the status files.
    :param code: The experiment code.
    :return: The state, or ``None`` when the experiment has no status file.
    :rtype: str | None
    """
    try:
        entry = json.loads((Path(status_dir) / f"{code}.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    return derive_state(entry) if isinstance(entry, dict) else None


class Workspace:
    """Filesystem scope for one agent run.

    :ivar root: Directory relative paths are resolved against, except the
        ``inbox/`` prefix which resolves under :attr:`inbox`.
    :ivar inbox: The only directory the agent may write into; the result
        folder's ``agent/inbox``, passed as an absolute path by the harness.
    :ivar catalog_path: Path to ``contract_catalog.yml``, used by ``validate``.
    :ivar environment_path: Path to ``environment.yml``, or ``None`` to skip the
        cluster-fit checks.
    :ivar allow_parallel_runs: Whether ``submit`` may start a run while another
        agent-started experiment is still benchmarking in this result root.
    """

    def __init__(
        self,
        root: str,
        inbox: str,
        catalog_path: str,
        environment_path: str | None = None,
        method_path: str | None = None,
        results_root: str | None = None,
        status_dir: str = "status",
        run_directory: Path | None = None,
        allow_parallel_runs: bool = False,
    ) -> None:
        self.root = Path(root).resolve()
        self.inbox = (self.root / inbox).resolve()
        self.catalog_path = str((self.root / catalog_path).resolve())
        self.environment_path = (
            str((self.root / environment_path).resolve()) if environment_path else None
        )
        self.method_path = (
            str((self.root / method_path).resolve()) if method_path else None
        )
        # The handbook as the prompts name it, which a refused read quotes back.
        self._method_named = method_path or None
        self.results_root = Path(results_root).resolve() if results_root else None
        self.status_dir = (self.root / status_dir).resolve()
        self.run_directory = run_directory
        self.allow_parallel_runs = allow_parallel_runs
        self._validated: dict[Path, tuple[str, ...]] = {}
        self._written_drafts: set[Path] = set()
        self.read_budget = _READ_CONTEXT_CHARACTER_LIMIT
        self.reset_read_context()
        # Result folders whose report and linked files are readable: none while
        # designing, the lineage of the parent while authoring a follow-up, and
        # the interpreted result plus its lineage while interpreting.
        self._result_directories: list[Path] = []
        self._reachable_result_files: set[Path] = set()
        # While interpreting, nothing but the reachable result files is readable.
        self._result_only = False
        self.inbox.mkdir(parents=True, exist_ok=True)
        self.status_dir.mkdir(parents=True, exist_ok=True)
        # The architecture permits contracts, the environment descriptor, and
        # the agent's drafts. The result root is not among them: a result folder
        # becomes readable only when the harness names it as part of a lineage.
        self._readable_roots = [(self.root / "contracts").resolve(), self.inbox]
        self._readable_files = {self.catalog_path}
        if self.environment_path:
            self._readable_files.add(self.environment_path)
        if self.method_path:
            self._readable_files.add(self.method_path)
        # The handbook's appendix (local interface notes and the source list)
        # sits beside it. It is readable but not required, so it costs the
        # read budget only when the agent asks for it.
        self.method_appendix_path: str | None = None
        if self.method_path:
            method = Path(self.method_path)
            appendix = method.with_name(f"{method.stem}_appendix.md")
            if appendix.is_file():
                self.method_appendix_path = str(appendix)
                self._readable_files.add(self.method_appendix_path)

    def set_read_budget(self, characters: int) -> None:
        """Set how much file text one model conversation may receive.

        :param characters: Cumulative characters per conversation, usually
            from :func:`read_budget_for_window`.
        """
        self.read_budget = characters

    def reset_read_context(self) -> None:
        """Start a fresh model context with a fresh cumulative read allowance.

        Validation state deliberately survives this reset. Interpretation and
        follow-up authoring use separate model conversations, so evidence returned
        to the first must not consume the second conversation's allowance.
        """
        self._returned_read_characters = 0
        self._returned_reads: dict[tuple[Path, str | None, int], tuple[str, int]] = {}

    def _admit_reports(self, report_paths: Sequence[str]) -> None:
        """Make each report index and its archived experiment readable.

        Reading a Markdown page of an admitted result adds the local files it
        links to; unrelated experiments never become readable merely because
        they share a result root.

        :param report_paths: ``report/index.md`` entry points.
        :raises ToolError: When a report lies outside the result root.
        """
        for report_path in report_paths:
            report = self._resolve_path(report_path)
            if self.results_root is None or not report.is_relative_to(self.results_root):
                raise ToolError("the report is outside the configured result root",
                                "outside_result_root")
            directory = report.parent.parent
            self._result_directories.append(directory)
            self._reachable_result_files.add(report)
            experiment = directory / "experiment.yml"
            if experiment.is_file():
                self._reachable_result_files.add(experiment)

    def restrict_to_result(
        self, report_path: str, result_contract_path: str,
        lineage_reports: Sequence[str] = (), extra_files: Sequence[str] = (),
    ) -> None:
        """Restrict reads to one result, its lineage, and files reachable from their reports.

        The report index, its archived experiment, and the exact result
        contract are the initial interface. The reports of the experiments this
        one follows up join it, so a follow-up can be read against its parent.

        :param report_path: Exact ``report/index.md`` entry point.
        :param result_contract_path: Exact contract governing that result.
        :param lineage_reports: Report entry points of the ``follow_up_of`` chain.
        :param extra_files: Files the harness wrote for this context.
        """
        self._result_directories = []
        self._reachable_result_files = set()
        self._admit_reports([report_path, *lineage_reports])
        self._reachable_result_files.add(self._resolve_path(result_contract_path))
        self._reachable_result_files.update(self._resolve_path(path) for path in extra_files)
        # The handbook is methodological knowledge, not evidence: reading a
        # result soundly needs the same principles that designing one does.
        if self.method_path:
            self._reachable_result_files.add(Path(self.method_path))
        if self.method_appendix_path:
            self._reachable_result_files.add(Path(self.method_appendix_path))
        self._result_only = True
        self.reset_read_context()

    def restore_design_reads(self, lineage_reports: Sequence[str] = ()) -> None:
        """Restore the catalog, environment, and inbox read boundary.

        :param lineage_reports: Report entry points a follow-up author may also
            read: the parent's and its ancestors'. Design passes none.
        """
        self._result_directories = []
        self._reachable_result_files = set()
        self._admit_reports(lineage_reports)
        self._result_only = False
        self.reset_read_context()

    def _resolve_path(self, path: str) -> Path:
        """Resolve one model-visible path.

        An absolute path is taken as given. A relative path whose first segment
        is the inbox directory's name resolves under :attr:`inbox`, which is the
        result folder's ``agent/inbox`` and no longer necessarily below
        :attr:`root`; every other relative path resolves against :attr:`root`.
        """
        source = Path(path)
        if source.is_absolute():
            return source.resolve()
        parts = source.parts
        if parts and parts[0] == self.inbox.name:
            return self.inbox.joinpath(*parts[1:]).resolve()
        return (self.root / source).resolve()

    def _resolve_in_inbox(self, path: str) -> Path:
        """Resolve an agent-supplied path, refusing anything outside the inbox.

        Resolution happens before the check so that ``..`` segments and symlinks
        cannot walk out of the scope.

        :param path: Path as the agent wrote it, ``inbox/<name>.yml``.
        :return: The resolved absolute path.
        :rtype: Path
        :raises ToolError: When the path leaves the inbox or is not a spec file.
        """
        candidate = self._resolve_path(path)
        if candidate.parent != self.inbox:
            raise ToolError(
                f"path {path!r} is outside the write scope; "
                f"write specifications directly into {self.inbox.name}/",
                "outside_write_scope",
            )
        if candidate.suffix not in _SPEC_SUFFIXES:
            raise ToolError(f"path {path!r} must end in {' or '.join(_SPEC_SUFFIXES)}",
                            "wrong_suffix")
        return candidate

    def _resolve_readable(self, path: str) -> Path:
        """Resolve an agent-supplied path, refusing anything outside the read scope.

        :param path: Path as the agent wrote it, relative to :attr:`root`.
        :return: The resolved absolute path.
        :rtype: Path
        :raises ToolError: When the path is not inside the read scope.
        """
        candidate = self._resolve_path(path)
        if candidate in self._reachable_result_files:
            return candidate
        if (handbook := self._handbook_named(candidate)) is not None:
            return handbook
        if self._result_only:
            raise ToolError(
                f"path {path!r} is not reachable from the selected report"
                + self._handbook_hint(candidate),
                "not_reachable",
            )
        if str(candidate) in self._readable_files:
            return candidate
        if any(candidate.is_relative_to(root) for root in self._readable_roots):
            return candidate
        raise ToolError(
            f"path {path!r} is outside the read scope; you may read the contract "
            "files you were pointed at, the reports you were pointed at and the "
            "files they link to, and your own drafts, and nothing else"
            + self._handbook_hint(candidate),
            "outside_read_scope",
        )

    def _handbook_named(self, candidate: Path) -> Path | None:
        """Return the handbook or its appendix when a read names it by file name.

        Interpretations asked for ``handbook.md``, which resolves beside the
        report, and spent a turn on the refusal before asking again by the
        exact path. The handbook is readable in every phase that has one, so a
        read whose file name is the handbook's is served from the handbook.

        :param candidate: The resolved path of the read.
        :return: The handbook or its appendix, or ``None`` when the read names
            neither, or names a file that exists at that path.
        :rtype: Path | None
        """
        if candidate.is_file():
            return None
        for readable in (self.method_path, self.method_appendix_path):
            if readable and candidate.name == Path(readable).name:
                return Path(readable)
        return None

    def model_path(self, source: Path) -> str:
        """Return the path the prompts name a readable file by.

        :param source: A resolved path :meth:`_resolve_readable` returned.
        :return: The handbook's or its appendix's path as the prompts name it,
            else ``source`` itself.
        :rtype: str
        """
        if self._method_named and self.method_path and source == Path(self.method_path):
            return self._method_named
        if (self._method_named and self.method_appendix_path
                and source == Path(self.method_appendix_path)):
            return str(Path(self._method_named).with_name(source.name))
        return str(source)

    def _handbook_hint(self, candidate: Path) -> str:
        """Name the handbook's readable path when a refused read was aiming at it.

        The prompts name the handbook relative to :attr:`root`, beside absolute
        report paths. Models have prefixed it with a slash or guessed a mount
        point, and a refusal that only said the path was out of scope set them
        guessing further, one turn per guess.

        :param candidate: The resolved path that was refused.
        :return: A clause to append to the refusal, or ``""`` when the read was
            not aimed at the handbook or its appendix.
        :rtype: str
        """
        if not self._method_named:
            return ""
        named = Path(self._method_named)
        if candidate.name == named.name:
            return f"; the handbook is readable as {self._method_named!r}, exactly as written"
        if self.method_appendix_path and candidate.name == Path(self.method_appendix_path).name:
            appendix = named.with_name(Path(self.method_appendix_path).name)
            return f"; the handbook appendix is readable as {str(appendix)!r}, exactly as written"
        return ""

    def peek_text(self, path: str) -> str:
        """Return a readable file's text for the harness's own checks.

        Unlike :meth:`read_file`, nothing reaches the model, so the read budget
        is neither charged nor consulted.

        :param path: Path as the agent wrote it, relative to :attr:`root`.
        :return: The file's full text.
        :rtype: str
        :raises ToolError: When the path is not inside the read scope.
        """
        return self._resolve_readable(path).read_text(encoding="utf-8")

    def read_file(
        self, path: str, section: str | None = None, offset: int = 0,
    ) -> dict[str, Any]:
        """Read a file the agent is allowed to see.

        :param path: Path to read, relative to :attr:`root`.
        :param section: Optional exact Markdown heading. When supplied, return
            that heading and its contents instead of the beginning of the file.
        :param offset: Character offset within the selected Markdown section.
            Use the ``next_offset`` returned by a truncated section read.
        :return: ``{"path": path, "bytes": n, "text": contents}``, plus a
            ``"truncated"`` note when the file was too long to return whole.
        :rtype: dict[str, Any]
        """
        source = self._resolve_readable(path)
        text = source.read_text(encoding="utf-8")
        payload: dict[str, Any] = {"path": path, "bytes": len(text.encode("utf-8"))}
        if source != self._resolve_path(path):
            # Served by file name (see _handbook_named): say which file it was,
            # so the model and the harness's checks use the real path.
            payload["read_as"] = self.model_path(source)
        suffix = source.suffix.lower()
        authoritative = (
            str(source) in self._readable_files
            or source.parent == self.inbox
            or source.name in _AUTHORITATIVE_FILENAMES
        )

        if section is not None and suffix != ".md":
            return {"kind": "section_not_markdown",
                    "error": "section is only supported for Markdown files", "path": path}
        if not isinstance(offset, int) or isinstance(offset, bool) or offset < 0:
            return {"kind": "invalid_offset",
                    "error": "offset must be a non-negative integer", "path": path}
        if offset and section is None:
            return {
                "kind": "offset_without_section",
                "error": "offset is only supported together with a Markdown section",
                "path": path,
            }
        if section is None and suffix == ".md" and len(text) > _READ_CHARACTER_LIMIT:
            headings = [match.group(0).strip() for match in _MARKDOWN_HEADING.finditer(text)]
            return {
                "kind": "file_too_large",
                "error": "this Markdown file is too large for a whole-file read; request a section",
                "path": path,
                "available_sections": headings[:40],
                "more_sections": max(0, len(headings) - 40),
            }
        # A section read is explicitly partial and paginated via next_offset,
        # so the whole-or-nothing rule only governs whole-file reads.
        whole_authoritative = authoritative and section is None
        if whole_authoritative and len(text) > _AUTHORITATIVE_CHARACTER_LIMIT:
            return {
                "kind": "authoritative_file_too_large",
                "error": (
                    f"authoritative file has {len(text)} characters, above the "
                    f"{_AUTHORITATIVE_CHARACTER_LIMIT}-character whole-file limit"
                ),
                "path": path,
            }

        limit = _READ_CHARACTER_LIMIT
        if section is not None:
            selected = _markdown_section(text, section)
            if selected is None:
                headings = [match.group(0).strip() for match in _MARKDOWN_HEADING.finditer(text)]
                return {
                    "kind": "no_such_section",
                    "error": f"no Markdown section named {section!r} in {path}",
                    "available_sections": headings[:40],
                    "more_sections": max(0, len(headings) - 40),
                }
            text = selected
            # The heading as the file writes it, which may differ from the
            # request in level or case (see _markdown_section).
            heading = selected.split("\n", 1)[0].strip()
            payload["section"] = heading
            if heading != section.strip():
                payload["requested_section"] = section
            limit = _SECTION_CHARACTER_LIMIT
            if offset > len(text):
                return {
                    "kind": "offset_past_section",
                    "error": (
                        f"offset {offset} is past the selected section's "
                        f"{len(text)} characters"
                    ),
                    "path": path,
                    "section": section,
                }
            payload["offset"] = offset
            payload["selected_characters"] = len(text)
            text = text[offset:]
        elif whole_authoritative:
            limit = len(text)

        # The conversation keeps every tool result, so unchanged text that was
        # already returned is still in front of the model. Sending it again
        # would only spend the budget on a duplicate.
        read_key = (source, section, offset)
        digest = hashlib.sha256(text.encode("utf-8")).hexdigest()
        previous = self._returned_reads.get(read_key)
        if previous is not None and previous[0] == digest:
            payload["unchanged"] = (
                "this exact content was already returned earlier in this "
                "conversation and has not changed since; use that copy"
            )
            if section is not None and previous[1] < len(text):
                payload["next_offset"] = offset + previous[1]
            payload["context_characters_remaining"] = (
                self.read_budget - self._returned_read_characters
            )
            return payload

        remaining = self.read_budget - self._returned_read_characters
        if remaining <= 0:
            return {
                "kind": "read_budget_exhausted",
                "error": "file-reading context budget is exhausted; answer from the evidence already read",
                "path": path,
            }
        if whole_authoritative and len(text) > remaining:
            return {
                "kind": "read_budget_too_small",
                "error": (
                    "authoritative file does not fit the remaining file-reading context budget; "
                    "no partial content was returned"
                ),
                "path": path,
            }
        shown = min(limit, remaining)
        if len(text) > shown:
            if section is not None:
                payload["next_offset"] = offset + shown
                payload["truncated"] = (
                    f"the selected content has more characters; {shown} characters are "
                    f"shown from offset {offset}. Continue with offset={offset + shown}"
                )
            else:
                payload["truncated"] = (
                    f"the selected content holds {len(text)} characters; only the first "
                    f"{shown} are shown"
                )
            text = text[:shown]
        payload["text"] = text
        payload["returned_characters"] = len(text)
        self._returned_reads[read_key] = (digest, len(text))
        self._returned_read_characters += len(text)
        payload["context_characters_remaining"] = (
            self.read_budget - self._returned_read_characters
        )
        self._discover_result_links(source)
        return payload

    def admit_links(self, path: str) -> None:
        """Authorize the result files a reachable Markdown page links to.

        The harness uses this to act on the report index before the model has
        read it; the page itself is not served and counts as unread.

        :param path: A page inside the read scope.
        :raises ToolError: When the page is not inside the read scope.
        """
        self._discover_result_links(self._resolve_readable(path))

    def _discover_result_links(self, source: Path) -> None:
        """Authorize local result files linked from one read Markdown page.

        A link only reaches files of the result folder the page belongs to, so
        no admitted result opens a door into another one.
        """
        if source.suffix.lower() != ".md":
            return
        directory = next((directory for directory in self._result_directories
                          if source.is_relative_to(directory)), None)
        if directory is None:
            return
        text = source.read_text(encoding="utf-8")
        for match in _MARKDOWN_LINK.finditer(text):
            target = match.group(1).strip().split(maxsplit=1)[0].strip("<>")
            if not target or target.startswith(("#", "http://", "https://")):
                continue
            target = target.split("#", 1)[0]
            resolved = (source.parent / target).resolve()
            if resolved.is_relative_to(directory) and resolved.is_file():
                self._reachable_result_files.add(resolved)

    def write_file(self, path: str, text: str) -> dict[str, Any]:
        """Write an experiment specification into the inbox.

        A draft this workspace wrote earlier is replaced. A file that already
        exists under the requested name but was not written here belongs to
        another run, so the draft is saved under the next free numbered name
        instead, and the result names that path.

        :param path: Destination path, relative to :attr:`root`.
        :param text: Full file contents; any previous version is replaced.
        :return: ``{"written": path, "bytes": n}``, plus a ``note`` when the
            draft was saved under a numbered name.
        :rtype: dict[str, Any]
        """
        requested = self._resolve_in_inbox(path)
        destination = requested
        if requested not in self._written_drafts:
            destination = self._claim_draft(requested)
            self._written_drafts.add(destination)
        destination.write_text(text, encoding="utf-8")
        result: dict[str, Any] = {"written": path, "bytes": len(text.encode("utf-8"))}
        if destination != requested:
            written = path[: len(path) - len(requested.name)] + destination.name
            result["written"] = written
            result["note"] = (
                f"{path} already belongs to another run, so your draft was saved "
                f"as {written}; use that path from now on"
            )
        return result

    def _claim_draft(self, requested: Path) -> Path:
        """Create a new draft file exclusively, numbering the name if it is taken.

        A requested name that already carries a counter, such as ``x_01`` next
        to an existing ``x``, continues that sequence rather than stacking a
        second counter onto it. Exclusive creation keeps two runs claiming the
        same number at the same moment from both getting it.
        """
        base = requested.stem
        match = _DRAFT_COUNTER.match(base)
        if match and requested.with_name(match["base"] + requested.suffix).exists():
            base = match["base"]
        names = [requested.name] + [
            f"{base}_{number:02d}{requested.suffix}"
            for number in range(1, _DRAFT_COUNTER_LIMIT + 1)
        ]
        for name in names:
            candidate = requested.with_name(name)
            try:
                os.close(os.open(candidate, os.O_CREAT | os.O_EXCL | os.O_WRONLY))
            except FileExistsError:
                continue
            return candidate
        raise ToolError(
            f"{requested.name} and all its numbered variants up to "
            f"_{_DRAFT_COUNTER_LIMIT} exist; choose another name",
            "draft_names_exhausted",
        )

    def invalidate_validation(self, path: str) -> None:
        """Forget any earlier validation approval for one inbox file.

        :param path: Specification path relative to :attr:`root`.
        """
        self._validated.pop(self._resolve_in_inbox(path), None)

    def assess_comparison_quality(
        self, path: str, specification: str | None = None,
    ) -> dict[str, Any]:
        """Summarize result quality and claims that can be checked mechanically.

        :param path: Path to a report's ``benchmarking.md`` evidence page.
        :param specification: Archived experiment specification, when already loaded.
        :return: Deterministic quality assessment for the interpretation gate.
        :rtype: dict[str, Any]
        """
        source = self._resolve_readable(path)
        if specification is None:
            experiment_path = source.parent.parent / "experiment.yml"
            if experiment_path.is_file():
                specification = experiment_path.read_text(encoding="utf-8")
        report_path = source.parent / "index.md"
        monitoring_path = source.parent / "monitoring.md"
        result = _assess_comparison_quality(
            source.read_text(encoding="utf-8"),
            specification,
            report_path.read_text(encoding="utf-8") if report_path.is_file() else None,
            (
                monitoring_path.read_text(encoding="utf-8")
                if monitoring_path.is_file() else None
            ),
        )
        if "error" not in result:
            result["path"] = path
        return result

    def validate(self, path: str) -> dict[str, Any]:
        """Dry-run validate a written specification.

        :param path: Path of the specification, relative to :attr:`root`.
        :return: The verdict from :func:`agent.harness.validation.validate_spec`.
        :rtype: dict[str, Any]
        """
        target = self._resolve_in_inbox(path)
        result = validation.validate_spec(
            str(target), self.catalog_path, self.environment_path,
            str(self.root / _CLUSTER_CONFIG))
        if result.get("valid") and result.get("environment_checked"):
            self._validated[target] = self._fingerprint(target)
            # Archived even when the phase never submits (--dry-run, or a
            # submission the model never gets to): otherwise a passing design
            # would leave nothing behind but its name in the inbox.
            if self.run_directory is not None:
                (self.run_directory / _VALIDATED_SPEC).write_bytes(target.read_bytes())
        else:
            self._validated.pop(target, None)
        return result

    def submit(self, path: str) -> dict[str, Any]:
        """Hand a validated specification to bexhoma and return its experiment code.

        bexhoma is launched detached, so the run outlives this process and the
        agent can exit rather than sit through twenty minutes of benchmarking.
        Submission is allowed only for the exact bytes that passed validation.
        The shared result root carries a lock naming the detached child as its
        holder for as long as that child runs, preventing agent-started
        benchmark runs from overlapping.

        :param path: Path of the specification to submit.
        :return: ``{"code": ..., "log": ...}``, or ``{"error": ...}``.
        :rtype: dict[str, Any]
        """
        specification = self._resolve_in_inbox(path)
        if self.results_root is None:
            raise ToolError("no result folder configured, so a run cannot be tracked",
                            "no_result_root")
        contents = specification.read_bytes()
        approved = self._validated.get(specification)
        if approved is None:
            raise ToolError(
                "submit refused: specification has not passed full catalog and "
                "environment validation",
                "not_validated",
            )
        if approved != self._fingerprint(specification, contents):
            raise ToolError(
                "submit refused: specification or validation inputs changed "
                "since validate",
                "changed_since_validate",
            )

        lock_path = self.results_root / _RUN_LOCK
        # Deciding that no other run is active and reserving this run's code
        # happen under one gate. A submission that has claimed the lock has
        # then always reserved its code as well, so the next one deciding
        # whether the lock is stale sees it among the unfinished experiments.
        try:
            with _runlock.gate(lock_path) as lock:
                parallel = lock.held()
                if parallel and not self.allow_parallel_runs:
                    # The lock file outlives the process that wrote it. A
                    # controller restarted into a new container gets a fresh
                    # PID namespace, where the recorded PID may belong to an
                    # unrelated live process, and the lock would then never
                    # look free again. The status files, refreshed from the
                    # result folders, say whether an agent-started experiment
                    # is genuinely unfinished; with none, the lock is stale.
                    if self._unfinished_experiments():
                        raise ToolError(
                            "submit refused: another agent-started experiment "
                            "is still running", "experiment_running")
                    parallel = False
                # With parallel runs allowed, the lock stays with its current
                # holder; this run simply does not wait for it, and says so in
                # its result so the trajectory records the choice.
                code = self._new_code()
                if not parallel:
                    lock.set_holder(os.getpid())
        except TimeoutError as error:
            raise ToolError(f"submit refused: {error}", "submit_refused") from error

        try:
            # Each submission of a phase keeps its own archive under its code:
            # a phase executed again after a stopped run must not overwrite the
            # specification, inputs and log the stopped run's status points to.
            if self.run_directory is not None:
                archive = self.run_directory / code
                archive.mkdir(parents=True, exist_ok=True)
            else:
                archive = self.inbox
            submitted = archive / _SUBMITTED_SPEC
            submitted.write_bytes(contents)
            provenance = self._stage_provenance(submitted)
            log_path = (archive if self.run_directory is not None else self.root) / "bexhoma.log"
            with log_path.open("w", encoding="utf-8") as log:
                process = subprocess.Popen(
                    [sys.executable, "-m", "agent.harness.submit", str(submitted),
                     "--catalog", self.catalog_path, "--experiment-code", code],
                    cwd=self.root, stdout=log, stderr=subprocess.STDOUT,
                    start_new_session=True,
                )
        except Exception:
            if not parallel:
                _runlock.release(lock_path)
            # Release the reserved code: nothing was launched under it.
            (self.status_dir / f"{code}.json").unlink(missing_ok=True)
            raise
        # Hand the lock to the detached child's own PID, so it stays held for as
        # long as that process runs -- even after this one exits -- without
        # relying on descriptor inheritance, which Windows does not support here.
        if not parallel:
            _runlock.record(lock_path, process.pid)
        self._write_status(
            code, submitted, process.pid, provenance, str(log_path), "starting"
        )

        launch = self._await_result_folder(code, process)
        if launch == "exited":
            self._write_status(
                code, submitted, process.pid, provenance, str(log_path), "failed"
            )
            raise ToolError(
                f"bexhoma exited with status {process.returncode} before creating "
                f"result folder {code}; see {log_path}",
                "bexhoma_failed",
            )
        if launch == "timeout":
            # The child is deliberately left alone. It is still benchmarking, and
            # killing it would discard real cluster work over a slow start. Name
            # the run instead, so it can be followed or stopped on purpose rather
            # than found later by accident.
            return {
                "code": code,
                "state": "starting",
                "pid": process.pid,
                "log": str(log_path),
                "spec": str(submitted),
                "message": (
                    f"bexhoma has not created result folder {code} within "
                    f"{_CODE_WAIT_SECONDS}s but is still running"
                ),
                "parallel_with_running_experiment": parallel,
            }
        self._archive_provenance(code, provenance)
        self._write_status(
            code, submitted, process.pid, provenance, str(log_path), "running"
        )
        return {
            "code": code,
            "state": "running",
            "pid": process.pid,
            "log": str(log_path),
            "spec": str(submitted),
            "parallel_with_running_experiment": parallel,
        }

    def _fingerprint(
        self, specification: Path, contents: bytes | None = None,
    ) -> tuple[str, ...]:
        """Bind approval to the specification and both validation inputs."""
        paths = [Path(self.catalog_path)]
        if self.environment_path:
            paths.append(Path(self.environment_path))
        spec_hash = (
            hashlib.sha256(contents).hexdigest()
            if contents is not None else _sha256(specification)
        )
        return (spec_hash, *(_sha256(path) for path in paths))

    def _new_code(self) -> str:
        """Allocate the exact experiment code before launch, atomically.

        The code is a rounded wall-clock second, so two submissions started in
        the same second would otherwise pick the same one, overwrite each
        other's status file and both point at a single result folder. The
        status file therefore doubles as the reservation: it is created
        exclusively, so of two runs racing for a code exactly one wins it and
        the other moves on to the next second.

        :return: The reserved experiment code.
        :rtype: str
        """
        code = round(time.time())
        while True:
            if not (self.results_root / str(code)).exists():
                try:
                    self._reserve_code(str(code))
                except FileExistsError:
                    # Another submission holds this code already.
                    pass
                else:
                    return str(code)
            code += 1

    def _reserve_code(self, code: str) -> None:
        """Claim one experiment code by creating its status file exclusively.

        The record deliberately omits the specification path, which is not
        written yet. Readers that need one skip an entry without it, so a
        reservation left behind by a failed submission is inert rather than
        misleading.

        :param code: Candidate experiment code.
        :raises FileExistsError: When the code is already reserved.
        """
        with (self.status_dir / f"{code}.json").open("x", encoding="utf-8") as status:
            json.dump({
                "code": code,
                "state": "reserved",
                "results": str(self.results_root / code),
            }, status, indent=2)

    def _await_result_folder(self, code: str, process: subprocess.Popen[Any]) -> str:
        """Wait briefly for the exact result folder assigned to the child.

        :param code: Experiment code preassigned to the detached run.
        :param process: The detached bexhoma process.
        :return: ``"started"`` once the folder exists, ``"exited"`` when the
            child stopped without creating one, or ``"timeout"`` when it is
            still running and has not created one yet.
        :rtype: str
        """
        deadline = time.monotonic() + _CODE_WAIT_SECONDS
        while time.monotonic() < deadline:
            if (self.results_root / code).is_dir():
                return "started"
            if process.poll() is not None:
                return "exited"
            time.sleep(2)
        return "timeout"

    def _stage_provenance(self, submitted: Path) -> dict[str, str]:
        """Snapshot the exact inputs, beside the submitted specification, before
        the detached process starts."""
        staging_directory = submitted.parent
        sources = {
            "experiment.yml": submitted,
            "contract_catalog.yml": Path(self.catalog_path),
        }
        result_contract = self.root / "contracts" / "contract_result.yml"
        if result_contract.is_file():
            sources["contract_result.yml"] = result_contract
        if self.environment_path:
            sources["environment.yml"] = Path(self.environment_path)
        # A design without a handbook (the ablation's other arm) archives none,
        # so the result folder shows which kind of run it was.
        if self.method_path:
            sources[_ARCHIVED_HANDBOOK] = Path(self.method_path)
        if self.method_appendix_path:
            sources[_ARCHIVED_HANDBOOK_APPENDIX] = Path(self.method_appendix_path)

        staged_paths = {
            "experiment.yml": submitted,
            "contract_catalog.yml": staging_directory / _STAGED_CATALOG,
            "contract_result.yml": staging_directory / _STAGED_RESULT_CONTRACT,
            "environment.yml": staging_directory / _STAGED_ENVIRONMENT,
            _ARCHIVED_HANDBOOK: staging_directory / f"submitted-{_ARCHIVED_HANDBOOK}",
            _ARCHIVED_HANDBOOK_APPENDIX:
                staging_directory / f"submitted-{_ARCHIVED_HANDBOOK_APPENDIX}",
        }
        for destination, source in sources.items():
            staged = staged_paths[destination]
            if staged != source:
                shutil.copyfile(source, staged)
        return {destination: str(staged_paths[destination]) for destination in sources}

    def _archive_provenance(self, code: str, provenance: dict[str, str]) -> None:
        """Copy staged agent inputs into an available result folder."""
        result = self.results_root / code
        for destination, source in provenance.items():
            shutil.copyfile(source, result / destination)

    def _write_status(
        self,
        code: str,
        specification: Path,
        pid: int,
        provenance: dict[str, str],
        log: str,
        state: str,
    ) -> None:
        """Record a submitted experiment so a later run can find it."""
        (self.status_dir / f"{code}.json").write_text(json.dumps({
            "code": code,
            "state": state,
            "spec": str(specification),
            "results": str(self.results_root / code),
            "pid": pid,
            "log": log,
            "provenance": provenance,
        }, indent=2), encoding="utf-8")

    def _unfinished_experiments(self) -> list[dict[str, Any]]:
        """Return submitted experiments that have not reached a terminal state.

        :return: Status entries still reserved, starting or running, as
            :meth:`list_results` derives them from the result folders.
        :rtype: list[dict[str, Any]]
        """
        return [entry for entry in self.list_results()["experiments"]
                if entry.get("state") in _UNFINISHED_STATES]

    def list_results(self) -> dict[str, Any]:
        """List experiments submitted from this workspace, newest first.

        State is derived from the result folder, then a changed terminal state
        is persisted so both this API and direct status-file readers agree.
        No background watcher is required.

        :return: ``{"experiments": [...]}``.
        :rtype: dict[str, Any]
        """
        experiments = []
        for status_file in sorted(self.status_dir.glob("*.json"), reverse=True):
            entry = json.loads(status_file.read_text(encoding="utf-8"))
            stored_state = entry.get("state")
            result_directory = Path(entry["results"])
            provenance = entry.get("provenance")
            if result_directory.is_dir() and isinstance(provenance, dict):
                self._archive_provenance(str(entry["code"]), provenance)
            report = result_directory / "report" / "index.md"
            entry["state"] = derive_state(entry)
            if entry.get("state") != stored_state:
                # Persist the derived terminal state. The harness does not need
                # a separate watcher, and status files stop misleading humans
                # and tools that inspect them directly.
                status_file.write_text(json.dumps(entry, indent=2), encoding="utf-8")
            entry["report"] = str(report) if report.is_file() else None
            experiments.append(entry)
        return {"experiments": experiments}

    def call(self, name: str, arguments: dict[str, Any]) -> dict[str, Any]:
        """Dispatch one tool call by name.

        A refused or malformed call comes back as an ``error`` result rather than
        an exception, so the model can correct itself instead of the run dying.

        :param name: Tool name as the model emitted it.
        :param arguments: Decoded tool arguments.
        :return: The tool's result, or ``{"error": message}``.
        :rtype: dict[str, Any]
        """
        try:
            if name == "read_file":
                return self.read_file(
                    arguments["path"], arguments.get("section"), arguments.get("offset", 0)
                )
            if name == "assess_comparison_quality":
                return self.assess_comparison_quality(arguments["path"])
            if name == "write_file":
                return self.write_file(arguments["path"], arguments["text"])
            if name == "validate":
                return self.validate(arguments["path"])
            if name == "submit":
                return self.submit(arguments["path"])
            if name == "list_results":
                return self.list_results()
            return {
                "kind": "unknown_tool",
                "error": f"unknown tool {name!r}; check the tools you were given",
            }
        except ToolError as error:
            return {"kind": error.kind, "error": str(error)}
        except KeyError as error:
            return {"kind": "missing_argument", "error": str(error)}
        except OSError as error:
            return {"kind": "io_error", "error": str(error)}


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _markdown_section(text: str, requested: str) -> str | None:
    """Return one Markdown section, including its heading.

    The title must match, ignoring case. The level must match too when the
    request gives one, unless no heading of that level has the title: then the
    one heading of any level that has it is taken. Requests such as
    ``## Workload`` for a page's ``### Workload`` were refused, at one turn
    each, although the refusal listed the right heading.
    """
    query = requested.strip()
    query_match = re.fullmatch(r"(#{1,6})[ \t]+(.+)", query)
    wanted_level = len(query_match.group(1)) if query_match else None
    wanted_title = (query_match.group(2) if query_match else query).strip().casefold()
    headings = list(_MARKDOWN_HEADING.finditer(text))
    titled = [
        (index, heading) for index, heading in enumerate(headings)
        if heading.group(2).strip().casefold() == wanted_title
    ]
    matches = [
        (index, heading) for index, heading in titled
        if wanted_level is None or len(heading.group(1)) == wanted_level
    ] or titled
    if len(matches) != 1:
        return None
    index, heading = matches[0]
    level = len(heading.group(1))
    end = len(text)
    for following in headings[index + 1:]:
        if len(following.group(1)) <= level:
            end = following.start()
            break
    return text[heading.start():end].rstrip() + "\n"


def _parse_query_latency(text: str) -> dict[str, Any]:
    """Parse the report's per-query timer table into phase-level means."""
    section = _markdown_section(text, "### Latency of Timer Execution [ms]")
    if section is None:
        return {"kind": "latency_table_unreadable",
                "error": "latency section is missing or ambiguous"}
    lines = section.splitlines()
    if len(lines) < 4:
        return {"kind": "latency_table_unreadable",
                "error": "latency section has no Markdown table"}
    headers = [cell.strip() for cell in lines[1].strip("|").split("|")]
    groups: list[tuple[int, int]] = []
    for connection in headers[1:]:
        parts = connection.split("-")
        try:
            experiment_run, client = int(parts[-4]), int(parts[-3])
        except (IndexError, ValueError):
            return {"kind": "latency_table_unreadable",
                    "error": f"cannot decode connection heading {connection!r}"}
        groups.append((experiment_run, client))

    queries: dict[int, dict[tuple[int, int], float]] = {}
    names: dict[int, str] = {}
    phase_widths: dict[tuple[int, int], int] = {}
    for line in lines[3:]:
        if not line.startswith("|"):
            break
        cells = [cell.strip() for cell in line.strip("|").split("|")]
        match = re.search(r"\(TPC-H Q(\d+)\)", cells[0])
        if match is None:
            continue
        if len(cells) - 1 != len(groups):
            return {"kind": "latency_table_unreadable",
                    "error": f"Q{match.group(1)} has a different column count"}
        phase_values: dict[tuple[int, int], list[float]] = {}
        try:
            values = [float(value) for value in cells[1:]]
        except ValueError:
            return {"kind": "latency_table_unreadable",
                    "error": f"Q{match.group(1)} contains a non-numeric latency"}
        for group, value in zip(groups, values):
            phase_values.setdefault(group, []).append(value)
        query_number = int(match.group(1))
        names[query_number] = cells[0]
        queries[query_number] = {
            group: statistics.mean(values) for group, values in phase_values.items()
        }
        for group, values in phase_values.items():
            phase_widths[group] = len(values)
    if not queries:
        return {"kind": "latency_table_unreadable",
                "error": "latency table contains no TPC-H query rows"}
    return {"queries": queries, "names": names, "phase_widths": phase_widths}


def _markdown_table(text: str, heading: str) -> tuple[list[str], list[list[str]]] | None:
    """Parse the first Markdown table under one exact heading."""
    section = _markdown_section(text, heading)
    if section is None:
        return None
    lines = section.splitlines()
    table_start = next(
        (index for index, line in enumerate(lines) if line.startswith("|")), None
    )
    if table_start is None or table_start + 2 >= len(lines):
        return None
    headers = [cell.strip() for cell in lines[table_start].strip("|").split("|")]
    rows: list[list[str]] = []
    for line in lines[table_start + 2:]:
        if not line.startswith("|"):
            break
        cells = [cell.strip() for cell in line.strip("|").split("|")]
        if len(cells) == len(headers):
            rows.append(cells)
    return headers, rows


def _plain_markdown_cell(value: str) -> str:
    """Return a Markdown link's label, or the unchanged plain cell."""
    match = re.fullmatch(r"\[([^]]+)]\([^)]+\)", value.strip())
    return match.group(1) if match else value.strip()


def _query_number(value: str) -> int | None:
    """Extract a TPC-H query number from one report label."""
    match = re.search(r"\(TPC-H Q(\d+)\)", value)
    return int(match.group(1)) if match else None


def _phase_quality(text: str) -> tuple[set[str], list[dict[str, Any]]]:
    """Return configurations and suspicious aggregate-latency repetitions."""
    table = _markdown_table(text, _PER_PHASE) or _markdown_table(text, _PER_PHASE_COMPLETE)
    if table is None:
        return set(), []
    headers, rows = table
    required = {"phase", "experiment_run", "client", "Geo Times [s]"}
    if not required.issubset(headers):
        return set(), []
    positions = {name: headers.index(name) for name in required}
    groups: dict[tuple[str, int], list[tuple[int, float, str]]] = {}
    configurations: set[str] = set()
    for row in rows:
        phase = _plain_markdown_cell(row[positions["phase"]])
        try:
            experiment_run = int(row[positions["experiment_run"]])
            client = int(row[positions["client"]])
            latency = float(row[positions["Geo Times [s]"]])
        except ValueError:
            continue
        configuration = phase.rsplit("-", 2)[0]
        configurations.add(configuration)
        groups.setdefault((configuration, client), []).append(
            (experiment_run, latency, phase)
        )

    anomalies: list[dict[str, Any]] = []
    for (configuration, client), repetitions in sorted(groups.items()):
        if len(repetitions) < 3:
            continue
        for experiment_run, latency, phase in repetitions:
            peers = [value for run, value, _ in repetitions if run != experiment_run]
            if latency <= 0 or not peers or any(value <= 0 for value in peers):
                continue
            peer_median = statistics.median(peers)
            ratio = max(latency / peer_median, peer_median / latency)
            if ratio >= _REPETITION_ANOMALY_RATIO:
                anomalies.append({
                    "phase": phase,
                    "configuration": configuration,
                    "client": client,
                    "experiment_run": experiment_run,
                    "metric": "Geo Times [s]",
                    "value": latency,
                    "peer_median": round(peer_median, 2),
                    "ratio": round(ratio, 2),
                    "status": "suspect_not_invalid",
                })
    return configurations, anomalies


def _error_coverage(text: str) -> tuple[set[int], dict[str, set[int]], int]:
    """Return planned queries, errored queries by configuration, and error count."""
    table = _markdown_table(text, "### Errors (failed queries)")
    if table is None:
        return set(), {}, 0
    headers, rows = table
    query_columns = {
        index: query_number for index, header in enumerate(headers)
        if (query_number := _query_number(header)) is not None
    }
    errors: dict[str, set[int]] = {}
    total = 0
    for row in rows:
        connection = _plain_markdown_cell(row[0])
        parts = connection.rsplit("-", 4)
        if len(parts) != 5:
            continue
        configuration = parts[0]
        for index, query_number in query_columns.items():
            try:
                count = int(float(row[index]))
            except ValueError:
                continue
            if count > 0:
                errors.setdefault(configuration, set()).add(query_number)
                total += count
    return set(query_columns.values()), errors, total


def _completion_matrix(text: str) -> dict[str, dict[str, Any]] | None:
    """Parse the report's per-phase query completion.

    :param text: The report's ``benchmarking.md`` page.
    :return: Phase to its pod count, whether every pod completed every query,
        and the queries some pod failed; ``None`` when the report has no
        completion table (an older report, or a non-DBMSBenchmarker workload).
    :rtype: dict[str, dict[str, Any]] | None
    """
    table = _markdown_table(text, _QUERY_COMPLETION)
    if table is None or not {"phase", "pods", "complete"}.issubset(table[0]):
        return None
    headers, rows = table
    query_columns = [
        index for index, header in enumerate(headers)
        if header not in {"phase", "pods", "complete"}
    ]
    matrix: dict[str, dict[str, Any]] = {}
    for row in rows:
        try:
            pods = int(row[headers.index("pods")])
        except ValueError:
            continue
        failed = []
        for index in query_columns:
            completed, _, total = row[index].partition("/")
            if not (completed.strip().isdigit() and total.strip().isdigit()):
                continue
            if int(completed) < int(total):
                failed.append(headers[index])
        matrix[_plain_markdown_cell(row[headers.index("phase")])] = {
            "pods": pods,
            "complete": row[headers.index("complete")].strip().casefold() == "yes",
            "failed_queries": failed,
        }
    return matrix or None


def _completion_by_level(
    matrix: dict[str, dict[str, Any]],
    experiment: dict[str, Any],
    resource_cells: list[dict[str, float]],
    factor: str,
    context: dict[str, Any],
) -> dict[str, str]:
    """Count, per level of one factor, how many phases completed every query.

    :param matrix: Output of :func:`_completion_matrix`.
    :param experiment: The archived experiment.yml.
    :param resource_cells: Output of :func:`_resource_dimensions`.
    :param factor: The factor the claim varies.
    :param context: The peer factors the claim holds fixed.
    :return: Level (as text) to ``"complete/total"`` phases.
    :rtype: dict[str, str]
    """
    tally: dict[Any, list[int]] = {}
    for phase, entry in matrix.items():
        dimensions = _configuration_dimensions(phase.rsplit("-", 2)[0], experiment, resource_cells)
        if dimensions is None:
            continue
        dimensions["concurrency"] = float(entry["pods"])
        if factor not in dimensions or any(dimensions.get(peer) != value for peer, value in context.items()):
            continue
        counts = tally.setdefault(dimensions[factor], [0, 0])
        counts[0] += int(entry["complete"])
        counts[1] += 1
    return {
        (f"{level:g}" if isinstance(level, float) else str(level)): f"{complete}/{total}"
        for level, (complete, total) in sorted(tally.items(), key=lambda item: str(item[0]))
    }


def _complete_phase_claims(
    text: str, specification: str | None, matrix: dict[str, dict[str, Any]],
) -> dict[str, Any] | None:
    """Build claims from the phases that completed every query, conservatively.

    The pooled per-phase table loses every query that failed anywhere, so any
    failure clears its claims. The complete-phases table keeps the full query
    set over fewer phases. A claim is built from it only when every level of a
    sweep, and every system of a ranking, kept at least
    :data:`_MIN_COMPLETE_REPETITIONS` complete repetitions; each claim carries
    how many phases per level completed, so its means never travel without
    the failures they leave out.

    :param text: The report's ``benchmarking.md`` page.
    :param specification: The archived ``experiment.yml``.
    :param matrix: Output of :func:`_completion_matrix`.
    :return: The characterisation over complete phases, or ``None`` when the
        report or specification cannot support one.
    :rtype: dict[str, Any] | None
    """
    experiment = _loaded_specification(specification)
    resource_cells = _resource_dimensions(experiment) if experiment else None
    if resource_cells is None or _markdown_table(text, _PER_PHASE_COMPLETE) is None:
        return None
    characterization = _shape_claims(text, specification, heading=_PER_PHASE_COMPLETE)
    thin: set[str] = set()
    kept: dict[str, list[dict[str, Any]]] = {"ordered_sweeps": [], "categorical_comparisons": []}
    for kind in kept:
        for claim in characterization.get(kind, []):
            if claim.get("withheld") or any(
                value["repetitions"] < _MIN_COMPLETE_REPETITIONS for value in claim["values"]
            ):
                thin.add(claim["factor"])
                continue
            claim["scope"] = "complete_phases_only"
            claim["completion_by_level"] = _completion_by_level(
                matrix, experiment, resource_cells, claim["factor"], claim["context"])
            kept[kind].append(claim)
    # A factor is supported only when none of its claims was too thin to build.
    for kind in kept:
        kept[kind] = [claim for claim in kept[kind] if claim["factor"] not in thin]
    characterization.update(kept)
    characterization["unsupported_factors"] = sorted(
        set(characterization.get("unsupported_factors", [])) | thin)
    incomplete = sorted(phase for phase, entry in matrix.items() if not entry["complete"])
    characterization["scope"] = "complete_phases_only"
    characterization["excluded_phases"] = sorted(
        set(characterization.get("excluded_phases", [])) | set(incomplete))
    characterization["incomplete_phases"] = [
        {"phase": phase, "failed_queries": matrix[phase]["failed_queries"]}
        for phase in incomplete
    ]
    characterization["scope_reason"] = (
        "Queries failed in some phases, so the pooled per-phase table cannot carry "
        "these claims. They are built from the phases in which every pod completed "
        "every query, which share one query set, and only where every level kept at "
        f"least {_MIN_COMPLETE_REPETITIONS} complete repetitions. completion_by_level "
        "says how many phases per level completed: a level whose runs partly failed "
        "is measured only by its surviving runs, so report its failures beside its "
        "mean. Name the incomplete phases in the validity scope; their failures are "
        "a finding of their own."
    )
    if thin:
        characterization["thin_reason"] = (
            f"Fewer than {_MIN_COMPLETE_REPETITIONS} complete repetitions at some "
            "level or system, so no claim is built for these factors: "
            + ", ".join(sorted(thin))
        )
    return characterization


def _query_evidence(text: str) -> dict[str, Any]:
    """Summarize complete query rows by configuration and actual concurrency."""
    evidence: dict[str, Any] = {
        "source_section": "### Latency of Timer Execution [ms]",
        "queries": [], "omitted_queries": [],
        "latency_by_context": [], "failures": [],
        "reason": "Per-query evidence is unavailable without complete phase and latency tables.",
        "aggregation": (
            "Arithmetic mean of connection timings within each phase, then equal-weight "
            "mean across repetitions at the same configuration and concurrency. "
            "Min/max describe phase means, not confidence intervals. These execution "
            "timings are not the report's aggregate Geo Times."
        ),
        "scope": (
            "Only the listed queries and observed settings are summarized. Check "
            "query-specific reversals before generalizing an aggregate ranking. "
            "Successful timings do not establish that restarts were harmless or "
            "that missing queries would have the same ranking."
        ),
    }
    matrix = _completion_matrix(text)
    phases = _phase_pods(text, _PER_PHASE)
    if phases is None:
        # The pooled table is empty once every query failed somewhere; the
        # completion table still names every phase and its pods, which is
        # enough to place the failures.
        if matrix is None:
            return evidence
        phases = {}
        for phase, entry in matrix.items():
            if entry["pods"] <= 0 or len(phase.rsplit("-", 2)) != 3:
                return evidence
            phases[phase] = (phase.rsplit("-", 2)[0], entry["pods"])

    # Keep failures localized; configuration-wide coverage cannot say which load failed.
    error_headers, error_rows = _markdown_table(text, "### Errors (failed queries)") or ([], [])
    failures: dict[tuple[str, int], float] = {}
    for row in error_rows:
        phase = _plain_markdown_cell(row[0]).rsplit("-", 2)[0]
        for header, cell in zip(error_headers[1:], row[1:]):
            query = _query_number(header)
            if query is None:
                continue
            try:
                count = float(cell)
            except ValueError:
                continue
            if math.isfinite(count) and count > 0:
                key = (phase, query)
                failures[key] = failures.get(key, 0) + count
    evidence["failures"] = [
        {"phase": phase, "configuration": phases.get(phase, (None, None))[0],
         "concurrency": phases.get(phase, (None, None))[1],
         "query": query, "errors": count}
        for (phase, query), count in sorted(failures.items())
    ]

    latency_table = _markdown_table(text, evidence["source_section"])
    complete_only = False
    if latency_table is None:
        # The pooled latency table drops every query that failed anywhere. The
        # complete-phases table keeps all of them, over the phases in which
        # every pod completed every query; only those phases have columns.
        complete_phases = _phase_pods(text, _PER_PHASE_COMPLETE)
        latency_table = _markdown_table(text, _LATENCY_COMPLETE)
        if matrix is None or not complete_phases or latency_table is None:
            return evidence
        complete_only = True
        phases = complete_phases
        evidence["source_section"] = _LATENCY_COMPLETE
    headers, rows = latency_table
    columns: dict[str, list[int]] = {}
    for position, header in enumerate(headers[1:], 1):
        phase = _plain_markdown_cell(header).rsplit("-", 2)[0]
        if phase not in phases:
            return evidence
        columns.setdefault(phase, []).append(position)
    if set(columns) != set(phases) or any(
        len(columns[phase]) != context[1] for phase, context in phases.items()
    ):
        return evidence

    contexts: dict[tuple[str, int], dict[str, Any]] = {}
    # Failures in left-out phases do not touch the timings of the complete ones.
    failed_queries = {query for phase, query in failures if not complete_only or phase in phases}
    for row in rows:
        query = _query_number(row[0])
        if query is None:
            continue
        try:
            values = [float(cell) for cell in row[1:]]
        except ValueError:
            values = []
        if query in failed_queries or not values or any(
            not math.isfinite(value) or value <= 0 for value in values
        ):
            evidence["omitted_queries"].append(query)
            continue
        evidence["queries"].append(query)
        repetitions: dict[tuple[str, int], list[float]] = {}
        for phase, positions in columns.items():
            repetitions.setdefault(phases[phase], []).append(
                statistics.mean(values[position - 1] for position in positions)
            )
        for context, means in repetitions.items():
            contexts.setdefault(context, {})[str(query)] = {
                "mean_ms": round(statistics.mean(means), 2),
                "min_ms": round(min(means), 2), "max_ms": round(max(means), 2),
                "repetitions": len(means),
            }
    # What a configuration was (its resources, its settings) comes with its
    # numbers, so it is never decoded from the phase name.
    setup = _context_factors(_phase_factors(text), phases)
    evidence["latency_by_context"] = [
        {"configuration": configuration, "concurrency": concurrency,
         **({"factors": setup[(configuration, concurrency)]}
            if setup.get((configuration, concurrency)) else {}),
         "queries": queries}
        for (configuration, concurrency), queries in sorted(contexts.items())
    ]
    evidence["reason"] = (
        "Each summarized query has positive finite timings for every reported connection "
        "and no recorded query error. Omitted rows are not evidence of success. "
        "Failure locations come from the Errors table; other validity checks still apply."
    )
    if complete_only:
        _scope_to_complete_phases(evidence, phases, matrix)
    return evidence


def _phase_factors(text: str) -> dict[str, dict[str, str]]:
    """Read each phase's setup from the report's Phase Factors table.

    :param text: The report's ``benchmarking.md`` page.
    :return: Phase to the factors set for it, without the columns that only
        place it (configuration, repetition, round); empty for a report
        without the table.
    :rtype: dict[str, dict[str, str]]
    """
    table = _markdown_table(text, _PHASE_FACTORS)
    if table is None or not table[0] or table[0][0] != "phase":
        return {}
    headers, rows = table
    return {
        _plain_markdown_cell(row[0]): {
            header: cell for header, cell in zip(headers[1:], row[1:])
            if header not in _PHASE_PLACE and cell
        }
        for row in rows
    }


def _context_factors(
    factors: dict[str, dict[str, str]], phases: dict[str, tuple[str, int]],
) -> dict[tuple[str, int], dict[str, str]]:
    """Return the factors every phase of a configuration and concurrency shares.

    :param factors: Output of :func:`_phase_factors`.
    :param phases: Phase to ``(configuration, pods)``.
    :return: ``(configuration, pods)`` to the factors with one value across its phases.
    :rtype: dict[tuple[str, int], dict[str, str]]
    """
    grouped: dict[tuple[str, int], list[dict[str, str]]] = {}
    for phase, context in phases.items():
        if phase in factors:
            grouped.setdefault(context, []).append(factors[phase])
    shared = {}
    for context, members in grouped.items():
        # pods is the context's concurrency, already named beside it
        shared[context] = {
            column: value for column, value in members[0].items()
            if column != "pods" and all(member.get(column) == value for member in members[1:])
        }
    return shared


def _phase_pods(text: str, heading: str) -> dict[str, tuple[str, int]] | None:
    """Read each phase's configuration and pod count from a per-phase table.

    :param text: The report's ``benchmarking.md`` page.
    :param heading: The per-phase table to read.
    :return: Phase to ``(configuration, pods)``, or ``None`` when the table is
        missing, empty, or has a row that does not decode.
    :rtype: dict[str, tuple[str, int]] | None
    """
    table = _markdown_table(text, heading)
    if table is None or not {"phase", "pod_count"}.issubset(table[0]):
        return None
    headers, rows = table
    phases = {}
    for row in rows:
        phase = _plain_markdown_cell(row[headers.index("phase")])
        try:
            pods = int(row[headers.index("pod_count")])
        except ValueError:
            return None
        if pods <= 0 or len(phase.rsplit("-", 2)) != 3:
            return None
        phases[phase] = (phase.rsplit("-", 2)[0], pods)
    return phases or None


def _scope_to_complete_phases(
    evidence: dict[str, Any],
    phases: dict[str, tuple[str, int]],
    matrix: dict[str, dict[str, Any]],
) -> None:
    """Restrict per-query evidence from complete phases, conservatively.

    A configuration and concurrency keeps its timings only when at least
    :data:`_MIN_COMPLETE_REPETITIONS` of its phases completed every query, and
    each one carries how many of its phases completed.

    :param evidence: The query evidence, changed in place.
    :param phases: The complete phases, to ``(configuration, pods)``.
    :param matrix: Output of :func:`_completion_matrix`.
    """
    completion: dict[tuple[str, int], list[int]] = {}
    for phase, entry in matrix.items():
        counts = completion.setdefault((phase.rsplit("-", 2)[0], entry["pods"]), [0, 0])
        counts[0] += int(entry["complete"])
        counts[1] += 1
    repetitions: dict[tuple[str, int], int] = {}
    for context in phases.values():
        repetitions[context] = repetitions.get(context, 0) + 1
    kept, thin = [], []
    for entry in evidence["latency_by_context"]:
        context = (entry["configuration"], entry["concurrency"])
        complete, total = completion.get(context, [repetitions.get(context, 0)] * 2)
        if repetitions.get(context, 0) < _MIN_COMPLETE_REPETITIONS:
            thin.append({"configuration": context[0], "concurrency": context[1],
                         "completion": f"{complete}/{total}"})
            continue
        kept.append({**entry, "completion": f"{complete}/{total}"})
    evidence["latency_by_context"] = kept
    evidence["evidence_scope"] = "complete_phases_only"
    evidence["excluded_phases"] = sorted(phase for phase, entry in matrix.items() if not entry["complete"])
    if thin:
        evidence["thin_contexts"] = thin
    evidence["reason"] = (
        "Queries failed in some phases, so these timings come from the phases in which "
        "every pod completed every query, and only where at least "
        f"{_MIN_COMPLETE_REPETITIONS} such phases share a configuration and concurrency. "
        "They describe the surviving runs; they are no evidence that the failed runs "
        "would have looked the same. 'completion' says how many phases of each context "
        "completed; report it beside the timings, and the failures as a finding."
    )


def _numeric_quantity(value: Any, factor: str) -> float | None:
    """Return one CPU or memory limit in a common numeric unit."""
    if isinstance(value, bool) or not isinstance(value, (int, float, str)):
        return None
    match = re.fullmatch(r"\s*([0-9]+(?:\.[0-9]+)?)\s*([A-Za-z]*)\s*", str(value))
    if match is None:
        return None
    number = float(match.group(1))
    # Kubernetes' decimal suffixes are case-sensitive (M is mega, m milli), so
    # they are matched before the binary ones are compared ignoring case.
    decimal = {"k": 1e3, "M": 1e6, "G": 1e9, "T": 1e12}.get(match.group(2))
    if factor == "memory" and decimal is not None:
        return number * decimal / (1024 ** 3)
    suffix = match.group(2).casefold()
    if factor == "cpu":
        return number / 1000 if suffix == "m" else number if not suffix else None
    memory_multipliers = {
        "": 1 / (1024 ** 3), "ki": 1 / (1024 ** 2), "mi": 1 / 1024,
        "gi": 1, "ti": 1024,
    }
    multiplier = memory_multipliers.get(suffix)
    return number * multiplier if multiplier is not None else None


def _resource_dimensions(experiment: dict[str, Any]) -> list[dict[str, float | str]] | None:
    """Return the CPU and memory values, and the storage class, of each resolved resource cell.

    The storage class is a categorical level: its name, or ``ephemeral`` for a
    null entry or an unset field.
    """
    resources = experiment.get("resources")
    if not isinstance(resources, dict):
        return None
    cpu = resources.get("cpu")
    memory = resources.get("memory")
    storage = resources.get("storage_class")
    cpu_cells = cpu if isinstance(cpu, list) else [cpu]
    memory_cells = memory if isinstance(memory, list) else [memory]
    storage_cells = storage if isinstance(storage, list) and storage else [storage]
    cell_count = max(len(cpu_cells), len(memory_cells), len(storage_cells))
    if any(len(cells) not in (1, cell_count) for cells in (cpu_cells, memory_cells, storage_cells)):
        return None

    dimensions = []
    for index in range(cell_count):
        values: dict[str, float | str] = {}
        for factor, cells in (("cpu", cpu_cells), ("memory", memory_cells)):
            cell = cells[index if len(cells) > 1 else 0]
            if not isinstance(cell, dict):
                return None
            numeric = _numeric_quantity(cell.get("limit", cell.get("request")), factor)
            if numeric is None:
                return None
            values[factor] = numeric
        storage_cell = storage_cells[index if len(storage_cells) > 1 else 0]
        if storage_cell is not None and not isinstance(storage_cell, str):
            return None
        values["storage_class"] = storage_cell or validation.STORAGE_EPHEMERAL
        dimensions.append(values)
    return dimensions


def _configuration_cell(
    configuration: str, experiment: dict[str, Any], cell_count: int,
) -> tuple[str, int] | None:
    """Decode which system and which resource cell one report label names.

    :param configuration: A report configuration label such as ``postgresql-2``.
    :param experiment: The archived experiment.yml.
    :param cell_count: How many resource cells the specification resolved to.
    :return: The system name and the zero-based cell index, or ``None`` when the
        label does not decode.
    :rtype: tuple[str, int] | None
    """
    systems = experiment.get("systems")
    if not isinstance(systems, list):
        return None
    normalized = configuration.casefold()
    matches = []
    for system in systems:
        if not isinstance(system, dict) or not isinstance(system.get("name"), str):
            return None
        name = system["name"]
        slug = re.sub(r"[^a-z0-9]+", "-", name.casefold()).strip("-")
        if normalized == slug or normalized.startswith(f"{slug}-"):
            matches.append((len(slug), name, slug))
    if not matches:
        return None
    _, system_name, system_slug = max(matches)

    cell_index = 0
    if cell_count > 1:
        suffix = normalized[len(system_slug):].strip("-")
        match = re.fullmatch(r"(\d+)", suffix)
        if match is None:
            return None
        cell_index = int(match.group(1)) - 1
        if cell_index not in range(cell_count):
            return None
    return system_name, cell_index


def _configuration_dimensions(
    configuration: str, experiment: dict[str, Any], resource_cells: list[dict[str, float]],
) -> dict[str, str | float] | None:
    """Decode contract factors from one report configuration label."""
    decoded = _configuration_cell(configuration, experiment, len(resource_cells))
    if decoded is None:
        return None
    system_name, cell_index = decoded
    return {"system": system_name, **resource_cells[cell_index]}


def _configuration_resources(
    configuration: str, experiment: dict[str, Any],
) -> dict[str, str] | None:
    """Return the CPU and memory one report configuration actually ran with.

    The report labels its rows ``postgresql-1``, ``postgresql-2`` and so on, and
    says nowhere what hardware each of them had, so a reader comparing two rows
    has to open the connections page to learn which is which. Resolving the
    sweep the way :func:`agent.harness.validation.resolved_configurations` does
    puts that mapping next to the measurements instead.

    :param configuration: A report configuration label such as ``postgresql-2``.
    :param experiment: The archived experiment.yml.
    :return: The CPU and memory settings as the specification wrote them, or
        ``None`` when the label or the specification does not decode.
    :rtype: dict[str, str] | None
    """
    cells = validation.resolved_configurations(experiment)
    decoded = _configuration_cell(configuration, experiment, len(cells))
    if decoded is None:
        return None
    _, cell_index = decoded
    labels = {}
    for resource, cell in cells[cell_index].items():
        if resource == "storage_class":
            labels[resource] = cell or validation.STORAGE_EPHEMERAL
            continue
        value = cell.get("limit", cell.get("request")) if isinstance(cell, dict) else None
        if value is None:
            return None
        labels[resource] = str(value)
    return labels


def _level_noise(values: list[float], mean: float) -> float:
    """Estimate how precisely one level's mean is known from its repetitions.

    A single measurement scatters by the repetitions' standard deviation, or by
    the noise floor when that is larger. The mean of ``n`` independent
    repetitions is ``sqrt(n)`` times more precise than one of them (its standard
    error), so repetitions that agree resolve smaller steps than one run can.

    :param values: Every measurement taken at this factor level.
    :param mean: Mean of those measurements.
    :return: Half-width below which a difference is not resolvable here.
    :rtype: float
    """
    scatter = statistics.stdev(values) if len(values) > 1 else 0.0
    return max(scatter, _SHAPE_NOISE_FLOOR * abs(mean)) / math.sqrt(len(values))


def _step_direction(
    first: tuple[float, float], second: tuple[float, float],
) -> int:
    """Compare two adjacent levels given as ``(mean, noise)``.

    :return: ``1`` when the second is resolvably higher, ``-1`` when resolvably
        lower, and ``0`` when the repetitions cannot tell them apart.
    :rtype: int
    """
    first_mean, first_noise = first
    second_mean, second_noise = second
    if abs(second_mean - first_mean) <= first_noise + second_noise:
        return 0
    return 1 if second_mean > first_mean else -1


def _consistent_direction(steps: list[int]) -> int | None:
    """Return the single resolvable direction in ``steps``.

    :return: ``0`` when nothing is resolvable, ``1`` or ``-1`` when every
        resolvable step agrees, and ``None`` when they disagree.
    :rtype: int | None
    """
    directions = {step for step in steps if step}
    if len(directions) > 1:
        return None
    return directions.pop() if directions else 0


def _classify_shape(
    levels: list[tuple[float, float, float]],
) -> tuple[str, float | None]:
    """Classify an ordered series and name the level where it turns.

    Steps its own repetitions cannot resolve count as no movement, so noise does
    not masquerade as a trend. The names describe the series, not whether it is
    good news: a latency series that rises throughout is getting worse.

    :param levels: Ordered ``(level, mean, noise)`` triples.
    :return: The shape and, where the shape has one, its turning level.
    :rtype: tuple[str, float | None]
    """
    steps = [
        _step_direction((first_mean, first_noise), (second_mean, second_noise))
        for (_, first_mean, first_noise), (_, second_mean, second_noise)
        in itertools.pairwise(levels)
    ]
    overall = _consistent_direction(steps)
    if overall == 0:
        return "flat", None
    if overall is not None:
        if steps[-1]:
            return ("rises_throughout" if overall > 0 else "falls_throughout"), None
        # It moved, then stopped moving. Saturation begins where the trailing run
        # of unresolvable steps starts, which is the last level that gained.
        index = len(steps)
        while index and not steps[index - 1]:
            index -= 1
        return "saturates_at_level", levels[index][0]
    # Resolvable steps disagree. A single reversal about one turning point is
    # still a shape; alternating up and down is not.
    for turn in range(1, len(steps)):
        before = _consistent_direction(steps[:turn])
        after = _consistent_direction(steps[turn:])
        if before and after and before == -after:
            return "reverses_beyond_level", levels[turn][0]
    return "non_monotone", None


def _characterized_metrics(headers: list[str]) -> list[tuple[str, str]]:
    """Choose the aggregate metrics worth characterising, without naming a workload.

    Exact names are recognised first so a report's headline metrics win; the
    substrings keep a benchmarker this contract has not met yet working unaided.

    :param headers: Column headers of the per-phase summary table.
    :return: Each metric with the direction that counts as an improvement.
    :rtype: list[tuple[str, str]]
    """
    directions: dict[str, str] = {}
    for header in headers:
        if header in _HIGHER_IS_BETTER:
            directions[header] = "higher_is_better"
        elif header in _LOWER_IS_BETTER:
            directions[header] = "lower_is_better"
        else:
            for needle, direction in _METRIC_SUBSTRINGS:
                if needle in header.casefold():
                    directions[header] = direction
                    break
    return [(header, directions[header]) for header in headers if header in directions]


def _expected_levels(
    factor: str, experiment: dict[str, Any], resource_cells: list[dict[str, float | str]],
) -> set[float | str]:
    """Return the levels the specification declared for one factor."""
    if factor == "system":
        return {
            system["name"] for system in experiment.get("systems", [])
            if isinstance(system, dict) and isinstance(system.get("name"), str)
        }
    if factor != "concurrency":
        return {cell[factor] for cell in resource_cells}
    workload = experiment.get("workload")
    declared = workload.get("rounds") if isinstance(workload, dict) else None
    # A round runs its rounds entry times the declared client threads; only
    # workloads with a benchmarking block (YCSB) declare more than one.
    benchmarking = experiment.get("benchmarking")
    threads = benchmarking.get("threads") if isinstance(benchmarking, dict) else None
    if not isinstance(threads, int) or isinstance(threads, bool):
        threads = 1
    return {
        float(level * threads) for level in declared or []
        if isinstance(level, (int, float)) and not isinstance(level, bool)
    }


def _common_duration_rate(
    rates: list[float], durations: list[float],
) -> tuple[float, float, float]:
    """Compare a sum of rates with the rate over the longest contributing duration.

    A rate times its duration approximately recovers the work behind it. Spread
    over the longest duration, that work gives the rate a group sustained if all
    of its members started together. Adding the rates instead counts a member
    that finished early as if it had kept going. The approximation ignores
    staggered starts and report rounding, so it is a check on the sum, not a
    corrected throughput.

    :param rates: Each member's own rate.
    :param durations: The duration each rate was measured over, in any one unit.
    :return: The summed rate, the common-duration approximation, and the relative
        excess of the first over the second.
    :rtype: tuple[float, float, float]
    """
    summed = sum(rates)
    approximation = sum(
        rate * duration for rate, duration in zip(rates, durations)
    ) / max(durations)
    return summed, approximation, summed / approximation - 1


def _rate_aggregation(text: str) -> dict[str, Any]:
    """Check that every summed phase rate adds up pods measured over comparable durations.

    :param text: The report's ``benchmarking.md`` page.
    :return: The status, the measurements of every multi-pod phase, the phases
        that could not be checked, and the phases whose summed rate carries no
        shape or ranking.
    :rtype: dict[str, Any]
    """
    not_applicable = {
        "status": "not_applicable", "metric": _SUMMED_RATE, "withheld_phases": [],
    }
    phase_table = _markdown_table(text, "#### Per Phase")
    if phase_table is None or not {"phase", "pod_count", _SUMMED_RATE}.issubset(
        phase_table[0]
    ):
        return not_applicable
    headers, rows = phase_table
    phases: dict[str, tuple[int, float]] = {}
    unchecked: dict[str, str] = {}
    for row in rows:
        phase = _plain_markdown_cell(row[headers.index("phase")])
        try:
            pods = int(row[headers.index("pod_count")])
            reported = float(row[headers.index(_SUMMED_RATE)])
        except ValueError:
            unchecked[phase] = "the phase row has no usable pod count or rate"
            continue
        if phase in phases:
            unchecked[phase] = "the phase appears in more than one row"
        elif pods > 1:
            phases[phase] = (pods, reported)
    if not phases and not unchecked:
        return not_applicable

    # Each pod's rate and duration cells by phase, or None without a usable table.
    connection_table = _markdown_table(text, "#### Per Connection")
    pod_rows: dict[str, list[tuple[str, str]]] | None = None
    if connection_table is not None and {
        "phase", _SUMMED_RATE, _POD_DURATION_MS,
    }.issubset(connection_table[0]):
        connection_headers, connection_rows = connection_table
        pod_rows = {}
        for row in connection_rows:
            phase = _plain_markdown_cell(row[connection_headers.index("phase")])
            pod_rows.setdefault(phase, []).append((
                row[connection_headers.index(_SUMMED_RATE)],
                row[connection_headers.index(_POD_DURATION_MS)],
            ))

    measured = []
    for phase, (pods, reported) in sorted(phases.items()):
        if phase in unchecked:
            continue
        if pod_rows is None:
            unchecked[phase] = "the report has no per-pod rates and durations"
            continue
        if len(pod_rows.get(phase, [])) != pods:
            unchecked[phase] = (
                f"{len(pod_rows.get(phase, []))} pod rows for {pods} pods"
            )
            continue
        try:
            rates = [float(rate) for rate, _ in pod_rows[phase]]
            durations = [
                float(duration) / _MILLISECONDS_PER_SECOND
                for _, duration in pod_rows[phase]
            ]
        except ValueError:
            unchecked[phase] = "a pod rate or duration is not a number"
            continue
        if any(
            not math.isfinite(value) or value <= 0 for value in rates + durations
        ):
            unchecked[phase] = "a pod rate or duration is zero or not finite"
            continue
        summed, approximation, excess = _common_duration_rate(rates, durations)
        if abs(summed - reported) > _RATE_ROUNDING_TOLERANCE * abs(reported):
            unchecked[phase] = "the phase rate is not the sum of its pods' rates"
            continue
        measured.append({
            "phase": phase,
            "pods": pods,
            "summed_rate": round(summed, 2),
            "common_duration_rate_approximation": round(approximation, 2),
            "shortest_pod_seconds": round(min(durations), 3),
            "longest_pod_seconds": round(max(durations), 3),
            "excess": round(excess, 3),
            "material_discrepancy": excess > _RATE_DISCREPANCY_LIMIT,
        })

    discrepant = [entry["phase"] for entry in measured if entry["material_discrepancy"]]
    if discrepant:
        status = "material_discrepancy"
    elif unchecked:
        status = "unchecked"
    else:
        status = "no_material_discrepancy_detected"
    return {
        "status": status,
        "metric": _SUMMED_RATE,
        "limit": _RATE_DISCREPANCY_LIMIT,
        "phases": measured,
        "unchecked_phases": [
            {"phase": phase, "reason": reason} for phase, reason in sorted(unchecked.items())
        ],
        "withheld_phases": sorted(set(discrepant) | set(unchecked)),
        "explanation": (
            f"Each phase's {_SUMMED_RATE} adds up its pods' own rates, which equals "
            "the rate over the whole round only when every pod ran for the same "
            "time. The common-duration approximation spreads each pod's work "
            "(rate times duration) over the longest pod duration; it ignores "
            "staggered starts and is a check on the sum, not a corrected "
            "throughput or capacity. A phase whose sum exceeds it by more than "
            f"{_RATE_DISCREPANCY_LIMIT:.0%}, or that could not be checked, carries "
            "no shape or ranking for this metric. 'No material discrepancy "
            "detected' does not establish steady operation or synchronized starts."
        ),
    }


def _decode_observations(
    experiment: dict[str, Any],
    headers: list[str],
    rows: list[list[str]],
    metrics: list[tuple[str, str]],
    resource_cells: list[dict[str, float]],
    withheld_phases: frozenset[str] = frozenset(),
) -> tuple[
    list[tuple[dict[str, str | float], dict[str, float]]],
    dict[str, dict[str, str | float]],
    dict[str, tuple[dict[str, str | float], list[str]]],
]:
    """Decode each report row into its factor coordinates and metric values.

    :param withheld_phases: Phases whose summed rate failed its aggregation
        check; that metric is marked NaN so no claim is built on it.
    :return: The observations, each holding only the metrics its round
        measured; the phases left out because they measured nothing, each with
        its factor coordinates; and the phases that measured some metrics but
        not others, each with its factor coordinates and the metrics it lacks.
    :rtype: tuple[list[tuple[dict[str, str | float], dict[str, float]]],
        dict[str, dict[str, str | float]],
        dict[str, tuple[dict[str, str | float], list[str]]]]
    """
    # A YCSB pod runs several client threads and its report totals them per
    # round; a TPC-H pod is a single stream, so there the pod count is the
    # client count.
    clients = "threads" if "threads" in headers else "pod_count"
    positions = {name: headers.index(name) for name in ("phase", clients)}
    positions.update({metric: headers.index(metric) for metric, _ in metrics})
    observations = []
    excluded = {}
    partial = {}
    for row in rows:
        phase = _plain_markdown_cell(row[positions["phase"]])
        dimensions = _configuration_dimensions(
            phase.rsplit("-", 2)[0], experiment, resource_cells
        )
        if dimensions is None:
            continue
        try:
            dimensions["concurrency"] = float(row[positions[clients]])
            values = {metric: float(row[positions[metric]]) for metric, _ in metrics}
        except ValueError:
            continue
        # None of these metrics can be zero in a round that ran, so a zero or NaN
        # means that metric was not measured (the report's "contains 0 or NaN"
        # checks fail on it). Averaged in, it would drown the real level
        # differences. It is dropped for that metric alone: a benchmarker that
        # wrote no latency profile still measured its throughput.
        missing = [
            metric for metric, value in values.items()
            if not math.isfinite(value) or value <= 0
        ]
        if len(missing) == len(values):
            excluded[phase] = dimensions
            continue
        if missing:
            partial[phase] = (dimensions, missing)
            values = {
                metric: value for metric, value in values.items() if metric not in missing
            }
        # Marked rather than dropped: leaving the phase out would let the
        # remaining levels form a different, equally unsupported curve.
        if phase in withheld_phases and _SUMMED_RATE in values:
            values[_SUMMED_RATE] = math.nan
        observations.append((dimensions, values))
    return observations, excluded, partial


def _group_by_context(
    observations: list[tuple[dict[str, str | float], dict[str, float]]],
    factor: str,
    peers: list[str],
) -> dict[tuple[tuple[str, str | float], ...], dict[Any, list[dict[str, float]]]]:
    """Group observations by the peer factors held fixed, then by this factor's level."""
    grouped: dict[
        tuple[tuple[str, str | float], ...], dict[Any, list[dict[str, float]]]
    ] = {}
    for dimensions, values in observations:
        if factor not in dimensions or any(peer not in dimensions for peer in peers):
            continue
        context = tuple((peer, dimensions[peer]) for peer in peers)
        level = dimensions[factor]
        grouped.setdefault(context, {}).setdefault(level, []).append(values)
    return grouped


def _ordered_sweep_claims(
    factor: str,
    discriminates: list[str],
    experiment: dict[str, Any],
    observations: list[tuple[dict[str, str | float], dict[str, float]]],
    resource_cells: list[dict[str, float]],
    metrics: list[tuple[str, str]],
) -> list[dict[str, Any]]:
    """Characterise one ordered factor, once per metric and per fixed peer context."""
    expected_levels = _expected_levels(factor, experiment, resource_cells)
    peers = [item for item in discriminates if item != factor]
    claims = []
    for context, measurements in sorted(
        _group_by_context(observations, factor, peers).items(),
        key=lambda item: str(item[0]),
    ):
        levels = {float(level): values for level, values in measurements.items()}
        if len(levels) < 2 or set(levels) != expected_levels:
            continue
        for metric, direction in metrics:
            # Rounds that did not measure this metric hold no value for it.
            per_level = {
                level: [values[metric] for values in repetitions if metric in values]
                for level, repetitions in levels.items()
            }
            if not all(per_level.values()):
                continue
            if any(math.isnan(value) for values in per_level.values() for value in values):
                claims.append({
                    "factor": factor, "context": dict(context), "metric": metric,
                    "withheld": True,
                })
                continue
            summary = sorted(
                (level, statistics.mean(values), _level_noise(values, statistics.mean(values)))
                for level, values in per_level.items()
            )
            shape, turning_level = _classify_shape(summary)
            highest_mean = summary[-1][1]
            claims.append({
                "factor": factor,
                "factor_unit": _FACTOR_UNITS.get(factor, "levels"),
                "context": dict(context),
                "metric": metric,
                "direction": direction,
                "shape": shape,
                "turning_level": turning_level,
                "values": [
                    {
                        "level": level,
                        "mean": round(mean, 2),
                        "minimum": round(min(per_level[level]), 2),
                        "maximum": round(max(per_level[level]), 2),
                        "spread": round(
                            max(per_level[level]) - min(per_level[level]), 2
                        ),
                        "resolution": round(noise, 2),
                        "repetitions": len(per_level[level]),
                        "highest_level_ratio": (
                            round(highest_mean / mean, 3) if mean else None
                        ),
                    }
                    for level, mean, noise in summary
                ],
                "marginal_returns": [
                    {
                        "from_level": first_level,
                        "to_level": second_level,
                        "metric_gain_per_factor_unit": round(
                            (second_mean - first_mean) / (second_level - first_level), 2
                        ),
                    }
                    for (first_level, first_mean, _), (second_level, second_mean, _)
                    in itertools.pairwise(summary)
                ],
            })
    return claims


def _categorical_claims(
    factor: str,
    discriminates: list[str],
    experiment: dict[str, Any],
    observations: list[tuple[dict[str, str | float], dict[str, float]]],
    resource_cells: list[dict[str, float | str]],
    metrics: list[tuple[str, str]],
) -> list[dict[str, Any]]:
    """Rank the levels of one categorical factor at each fixed context, once per metric.

    The levels have no order -- systems, storage backends -- so they are
    ranked, never fitted to a curve.
    """
    expected_levels = _expected_levels(factor, experiment, resource_cells)
    peers = [item for item in discriminates if item != factor]
    claims = []
    for context, measurements in sorted(
        _group_by_context(observations, factor, peers).items(),
        key=lambda item: str(item[0]),
    ):
        if len(measurements) < 2 or set(measurements) != expected_levels:
            continue
        for metric, direction in metrics:
            # Rounds that did not measure this metric hold no value for it.
            per_level = {
                level: [values[metric] for values in repetitions if metric in values]
                for level, repetitions in measurements.items()
            }
            if not all(per_level.values()):
                continue
            if any(math.isnan(value) for values in per_level.values() for value in values):
                claims.append({
                    "factor": factor, "context": dict(context), "metric": metric,
                    "withheld": True,
                })
                continue
            means = {
                str(level): round(statistics.mean(values), 2)
                for level, values in per_level.items()
            }
            repetitions = {str(level): len(values) for level, values in per_level.items()}
            # Best first, which for a latency metric is the smallest.
            better = -1 if direction == "higher_is_better" else 1
            claims.append({
                "factor": factor,
                "context": dict(context),
                "metric": metric,
                "direction": direction,
                "ranking": sorted(
                    means, key=lambda level: (better * means[level], level)
                ),
                "values": [
                    {"level": level, "mean": means[level],
                     "repetitions": repetitions[level]}
                    for level in sorted(means)
                ],
            })
    return claims


def _loaded_specification(specification: str | None) -> dict[str, Any] | None:
    """Parse the archived experiment.yml, or return ``None`` when it is unusable."""
    if not specification:
        return None
    try:
        experiment = yaml.safe_load(specification)
    except yaml.YAMLError:
        return None
    return experiment if isinstance(experiment, dict) else None


def _unsupported(reason: str) -> dict[str, Any]:
    """Return a characterisation that claims nothing, and says why."""
    return {
        "ordered_sweeps": [], "categorical_comparisons": [],
        "unsupported_factors": [reason] if isinstance(reason, str) else list(reason),
    }


def _shape_claims(
    text: str,
    specification: str | None,
    withheld_phases: frozenset[str] = frozenset(),
    discrepant_phases: frozenset[str] = frozenset(),
    heading: str = _PER_PHASE,
) -> dict[str, Any]:
    """Build typed claims from the factors the archived specification varied.

    :param text: The report's ``benchmarking.md`` page.
    :param specification: The archived ``experiment.yml``, when it is available.
    :param withheld_phases: Phases whose summed rate failed its aggregation check.
    :param heading: The per-phase table the claims are built from.
    :param discrepant_phases: Those of them whose pods were measured running for
        materially different times.
    :return: Ordered sweeps, categorical comparisons, the claims withheld because
        they rest on such a rate, and the factors that could not be characterised.
    :rtype: dict[str, Any]
    """
    if not specification:
        return _unsupported("archived experiment specification is unavailable")
    experiment = _loaded_specification(specification)
    if experiment is None:
        return _unsupported("archived experiment specification is invalid")
    discriminates = experiment.get("discriminates")
    if not isinstance(discriminates, list) or any(
        factor not in _DISCRIMINATING_FACTORS for factor in discriminates
    ):
        return _unsupported("discriminates is absent or unsupported")

    table = _markdown_table(text, heading)
    resource_cells = _resource_dimensions(experiment)
    if table is None or resource_cells is None:
        return _unsupported(discriminates)
    headers, rows = table
    metrics = _characterized_metrics(headers)
    if not metrics or not {"phase", "pod_count"}.issubset(headers):
        return _unsupported(discriminates)
    observations, excluded, partial = _decode_observations(
        experiment, headers, rows, metrics, resource_cells, withheld_phases
    )

    unsupported = []
    ordered_sweeps = []
    for factor in (item for item in discriminates if item not in _CATEGORICAL_FACTORS):
        claims = _ordered_sweep_claims(
            factor, discriminates, experiment, observations, resource_cells, metrics
        )
        ordered_sweeps.extend(claims)
        if not claims:
            unsupported.append(factor)
    categorical = []
    for factor in (item for item in _CATEGORICAL_FACTORS if item in discriminates):
        claims = _categorical_claims(
            factor, discriminates, experiment, observations, resource_cells, metrics
        )
        categorical.extend(claims)
        if not claims:
            unsupported.append(factor)
    # A round whose rate was dropped because it was not measured leaves no rate
    # to mark, but a pod-duration skew measured in it still speaks against the
    # comparison it belonged to; without this, the remaining rounds would form
    # the very curve the check withheld.
    dropped_skews = [
        dimensions for phase, dimensions in excluded.items()
        if phase in discrepant_phases
    ] + [
        dimensions for phase, (dimensions, missing) in partial.items()
        if phase in discrepant_phases and _SUMMED_RATE in missing
    ]
    for claim in ordered_sweeps + categorical:
        if claim["metric"] == _SUMMED_RATE and any(
            all(dimensions.get(peer) == level for peer, level in claim["context"].items())
            for dimensions in dropped_skews
        ):
            claim["withheld"] = True
    withheld = [
        {key: claim[key] for key in ("factor", "context", "metric")}
        for claim in ordered_sweeps + categorical if claim.get("withheld")
    ]
    characterization = {
        "ordered_sweeps": [claim for claim in ordered_sweeps if not claim.get("withheld")],
        "categorical_comparisons": [
            claim for claim in categorical if not claim.get("withheld")
        ],
        "unsupported_factors": unsupported,
        "excluded_phases": list(excluded),
    }
    if withheld:
        characterization["withheld_claims"] = withheld
        characterization["withheld_reason"] = (
            "These claims rest on a summed rate that failed its aggregation check "
            "(see rate_aggregation) in at least one of their rounds, even where "
            "that round is excluded for another reason, so the report's figures "
            "cannot support their shape or ranking. Other metrics are unaffected. "
            "Do not rebuild these claims in prose from the same figures."
        )
    if excluded:
        characterization["exclusion_reason"] = (
            "These rounds reported zero or NaN for every characterised metric, so "
            "they measured nothing and are left out of every shape and ranking "
            "here. Disclose them; only the remaining rounds count as repetitions."
        )
    if partial:
        characterization["partially_excluded_phases"] = {
            phase: missing for phase, (_, missing) in partial.items()
        }
        characterization["partial_exclusion_reason"] = (
            "These rounds reported zero or NaN for the listed metrics only, e.g. "
            "a benchmarker that wrote no latency profile. They are left out of "
            "the shapes and rankings of those metrics and count as repetitions "
            "for the others. Disclose them; a metric that reads 0 or NaN in the "
            "report was not measured, it is not a measured zero."
        )
    return characterization


#: Failed-check labels that query failures cause. With a completion table they
#: are located in the phases that did not complete every query. Matching
#: Bexhoma's English labels is deliberate coupling, as for monitoring below: a
#: label this misses keeps the safe, unlocated answer.
_QUERY_FAILURE_LABELS = (
    re.compile(r"^SQL errors$"),
    re.compile(r"^(Geo Times \[s\]|Power@Size \[~Q/h\]|Throughput@Size) contains 0 or NaN$"),
    re.compile(r"^Some active queries missing from the totals\b"),
)


def _validity_scope(
    report_text: str | None, benchmarking_text: str, monitoring_text: str | None,
    matrix: dict[str, dict[str, Any]] | None = None,
) -> dict[str, Any]:
    """Locate the phases and performance metrics touched by failed checks.

    :param matrix: Output of :func:`_completion_matrix`, when the report has
        one; it locates query-failure checks in the incomplete phases. Every
        other failed check that is not monitoring-only still counts against
        the whole result.
    """
    benchmark_table = _markdown_table(benchmarking_text, _PER_PHASE)
    benchmark_phases: set[str] = set()
    if benchmark_table is not None and "phase" in benchmark_table[0]:
        position = benchmark_table[0].index("phase")
        benchmark_phases = {
            _plain_markdown_cell(row[position]) for row in benchmark_table[1]
        }
    if matrix:
        benchmark_phases |= set(matrix)
    incomplete = sorted(phase for phase, entry in (matrix or {}).items() if not entry["complete"])

    tests = _markdown_table(report_text or "", "### Tests")
    failed_labels = []
    if tests is not None and {"status", "label"}.issubset(tests[0]):
        status_position = tests[0].index("status")
        label_position = tests[0].index("label")
        failed_labels = [
            row[label_position] for row in tests[1]
            if row[status_position].strip().casefold() == "failed"
        ]

    affected_phases: set[str] = set()
    details = []
    monitoring_only = bool(failed_labels)
    # Bexhoma writes its check labels as English sentences, so recognising the
    # CPU-monitoring family means matching its wording. Deliberate coupling: any
    # label this misses -- a query failure, a loading timeout, a reworded check --
    # falls through to "performance may be affected", which is the safe answer.
    monitoring_pattern = re.compile(
        r"^(.*?): (.*?) contains (?:no )?0 or NaN in CPU \[CPUs\]$",
        re.IGNORECASE,
    )
    for label in failed_labels:
        match = monitoring_pattern.fullmatch(label.strip())
        if match is None:
            monitoring_only = False
            if matrix and any(pattern.search(label.strip()) for pattern in _QUERY_FAILURE_LABELS):
                affected_phases.update(incomplete)
                details.append({
                    "failed_check": label,
                    "affected_phases": incomplete,
                    "scope": "query failures in these phases; benchmarking.md's "
                             "Query Completion per Phase lists the queries",
                })
                continue
            details.append({"failed_check": label, "affected_phases": []})
            continue
        heading = f"### {match.group(1)}: {match.group(2)}"
        table = _markdown_table(monitoring_text or "", heading)
        phases = []
        if table is not None and "CPU [CPUs]" in table[0]:
            cpu_position = table[0].index("CPU [CPUs]")
            for row in table[1]:
                try:
                    value = float(row[cpu_position])
                except ValueError:
                    continue
                if value == 0 or not math.isfinite(value):
                    phases.append(_plain_markdown_cell(row[0]))
        affected_phases.update(phases)
        details.append({
            "failed_check": label,
            "affected_phases": sorted(phases),
            "scope": "monitoring data only",
        })
    scope = {
        "failed_checks": len(failed_labels),
        "benchmark_phase_count": len(benchmark_phases),
        "affected_phase_count": len(affected_phases),
        "affected_phases": sorted(affected_phases),
        "performance_metrics_affected": bool(failed_labels) and not monitoring_only,
        "details": details,
    }
    if matrix:
        scope["complete_phases"] = sorted(set(matrix) - set(incomplete))
        scope["incomplete_phases"] = incomplete
    return scope


def _assess_comparison_quality(
    text: str,
    specification: str | None = None,
    report_text: str | None = None,
    monitoring_text: str | None = None,
) -> dict[str, Any]:
    """Build the deterministic quality record used by the interpretation gate."""
    latency = _parse_query_latency(text)
    common_queries = set(latency.get("queries", {})) if "error" not in latency else set()
    configurations, anomalies = _phase_quality(text)
    planned_queries, errors, error_count = _error_coverage(text)
    planned_queries.update(common_queries)
    configurations.update(errors)
    aggregation = _rate_aggregation(text)
    characterization = _shape_claims(
        text, specification, frozenset(aggregation["withheld_phases"]),
        frozenset(
            entry["phase"] for entry in aggregation.get("phases", [])
            if entry["material_discrepancy"]
        ),
    )
    matrix = _completion_matrix(text)
    complete_claims = (
        _complete_phase_claims(text, specification, matrix)
        if error_count and matrix else None
    )
    if complete_claims is not None and (
        complete_claims["ordered_sweeps"] or complete_claims["categorical_comparisons"]
    ):
        characterization = complete_claims
    elif error_count:
        invalid_factors = {
            claim["factor"] for claim in characterization["ordered_sweeps"]
        }
        invalid_factors.update(
            claim["factor"]
            for claim in characterization["categorical_comparisons"]
        )
        characterization["ordered_sweeps"] = []
        characterization["categorical_comparisons"] = []
        characterization["unsupported_factors"] = sorted(
            set(characterization["unsupported_factors"]) | invalid_factors
        )
        characterization["unusable_reason"] = (
            "Planned queries failed; aggregate factor claims are withheld. Inspect "
            "query_evidence for the successful subset and the actual failure phases. "
            "Do not infer full-workload performance from subset timings or assume "
            "that every phase failed. Empty typed claims do not license the same "
            "unsupported claims in prose."
        )
        if complete_claims is not None:
            characterization["unusable_reason"] += (
                " The complete phases do not support a claim either: "
                + complete_claims.get(
                    "thin_reason", "they do not cover every level of a varied factor.")
            )
    has_query_comparison = bool(planned_queries or configurations)
    if (
        not has_query_comparison
        and _markdown_table(text, _PER_PHASE) is None
        and _markdown_table(text, _PER_PHASE_COMPLETE) is None
        and not characterization["ordered_sweeps"]
        and not characterization["categorical_comparisons"]
    ):
        return {"kind": "no_comparison_tables", "error": NO_COMPARISON_TABLES}

    # Bexhoma labels its configurations postgresql-1, postgresql-2 and so on and
    # states nowhere in the metric tables what hardware each of them received, so
    # a reader comparing two rows would otherwise have to guess which is which.
    experiment = _loaded_specification(specification)
    coverage = {}
    for configuration in sorted(configurations):
        errored = errors.get(configuration, set())
        coverage[configuration] = {
            "resources": (
                _configuration_resources(configuration, experiment)
                if experiment is not None else None
            ),
            "completed_queries": sorted(planned_queries - errored),
            "errored_queries": sorted(errored),
            "completed_count": len(planned_queries - errored),
            "planned_count": len(planned_queries),
        }
    coverage_status = (
        "partial" if error_count else "complete" if has_query_comparison
        else "not_applicable"
    )
    throughput_status = (
        "not_comparable" if error_count else "comparable" if has_query_comparison
        else "not_applicable"
    )
    return {
        "query_coverage": coverage_status,
        "planned_queries": sorted(planned_queries),
        "common_successful_queries": sorted(common_queries),
        "unresolved_queries": sorted({query for values in errors.values() for query in values}),
        "systems": coverage,
        "coverage_scope": (
            "Configuration coverage marks a query incomplete if any recorded execution "
            "failed. It does not mean that query failed at every concurrency or "
            "repetition. See query_evidence.failures for the observed locations."
        ),
        "error_count": error_count,
        "query_evidence": _query_evidence(text),
        "whole_workload_throughput": throughput_status,
        "whole_workload_throughput_reason": (
            "At least one planned query errored, so wall time and completed-query "
            "counts do not represent the same whole workload across systems."
            if error_count else
            "Every planned query completed, so whole-workload throughput is comparable."
            if has_query_comparison else
            "This report has no per-query workload whose completion can be compared."
        ),
        "suspect_repetitions": anomalies,
        "anomaly_policy": (
            f"Warn when Geo Times differs by at least {_REPETITION_ANOMALY_RATIO:g}x "
            "from the median of peer repetitions at the same concurrency; do not "
            "invalidate it automatically."
        ),
        "result_characterization": characterization,
        "rate_aggregation": aggregation,
        "validity_scope": _validity_scope(report_text, text, monitoring_text, matrix),
    }


#: Tool definitions in the OpenAI function-calling shape, which is what the
#: self-hosted server speaks. Descriptions are deliberately short: what a good
#: experiment looks like belongs in the catalog and the system prompt, not here.
TOOL_SCHEMAS: list[dict[str, Any]] = [
    {
        "type": "function",
        "function": {
            "name": "read_file",
            "description": (
                "Read an allowed contract, draft, or result file. For large "
                "Markdown reports, an exact heading with section is required. "
                "If a section is truncated, continue it with the returned next_offset. "
                "Contracts and specifications are returned whole or not at all."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "path": {
                        "type": "string",
                        "description": "Path to read, e.g. contracts/contract_catalog.yml",
                    },
                    "section": {
                        "type": "string",
                        "description": (
                            "Optional exact Markdown heading, e.g. '### Errors (failed queries)'. "
                            "Use this for large report pages instead of reading their beginning."
                        ),
                    },
                    "offset": {
                        "type": "integer",
                        "minimum": 0,
                        "description": (
                            "Character offset within a selected Markdown section. Only use "
                            "the next_offset returned by an earlier truncated section read."
                        ),
                    },
                },
                "required": ["path"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "write_file",
            "description": (
                "Write an experiment specification into the inbox directory. "
                "Always write the complete file; there is no partial edit. "
                "If another run already holds the name, the file is saved under "
                "a numbered name; the result's 'written' is the path to use."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "path": {
                        "type": "string",
                        "description": "Destination path inside the inbox, e.g. inbox/join-study.yml",
                    },
                    "text": {"type": "string", "description": "Full YAML contents of the file."},
                },
                "required": ["path", "text"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "validate",
            "description": (
                "Dry-run check a written specification against the catalog and the "
                "cluster environment. Runs nothing and costs no cluster time."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "path": {
                        "type": "string",
                        "description": "Path of the specification to check.",
                    },
                },
                "required": ["path"],
            },
        },
    },
]

_SUBMIT = {
    "type": "function",
    "function": {
        "name": "submit",
        "description": (
            "Hand a validated specification to the cluster to run. Returns the "
            "experiment code the results will be filed under. Only call this "
            "once, on a specification that has already validated."
        ),
        "parameters": {
            "type": "object",
            "properties": {"path": {"type": "string", "description": "Specification to run."}},
            "required": ["path"],
        },
    },
}

_ASSESS_COMPARISON_QUALITY = {
    "type": "function",
    "function": {
        "name": "assess_comparison_quality",
        "description": (
            "Deterministically assess one benchmarking.md page. It checks query "
            "coverage where available and characterizes every contract-declared "
            "system, concurrency, CPU, or memory factor the aggregate table exposes."
        ),
        "parameters": {
            "type": "object",
            "properties": {
                "path": {
                    "type": "string",
                    "description": "Path to the report's benchmarking.md page.",
                },
            },
            "required": ["path"],
        },
    },
}

_RECORD_INTERPRETATION = {
    "type": "function",
    "function": {
        "name": "record_interpretation",
        "description": (
            "Record whether every explicit part of the user's question is settled "
            "before writing the closing study report. This does not start a run."
        ),
        "parameters": {
            "type": "object",
            "properties": {
                "hypothesis_verdict": {
                    "type": "object",
                    "properties": {
                        "status": {
                            "type": "string",
                            "enum": [
                                "supported", "refuted", "inconclusive", "invalid",
                            ],
                        },
                        "conclusion": {"type": "string"},
                        "evidence_paths": {
                            "description": _EVIDENCE_PATHS_DESCRIPTION,
                            "type": "array",
                            "items": {"type": "string"},
                            "minItems": 1,
                        },
                    },
                    "required": ["status", "conclusion", "evidence_paths"],
                },
                "questions": {
                    "type": "array",
                    "items": {
                        "type": "object",
                        "properties": {
                            "question": {"type": "string"},
                            "status": {
                                "type": "string",
                                "enum": ["settled", "partial", "unresolved"],
                            },
                            "validity": {
                                "type": "string",
                                "enum": ["supported", "limited", "invalid"],
                            },
                            "conclusion": {"type": "string"},
                            "evidence": {"type": "string"},
                            "evidence_paths": {
                                "description": _EVIDENCE_PATHS_DESCRIPTION,
                                "type": "array",
                                "items": {"type": "string"},
                                "minItems": 1,
                            },
                            "missing": {"type": "string"},
                        },
                        "required": [
                            "question", "status", "validity", "conclusion",
                            "evidence", "evidence_paths", "missing",
                        ],
                    },
                    "minItems": 1,
                },
                "observations": {
                    "type": "array",
                    "description": (
                        "The report values your verdict and questions rest on, one "
                        "cell each, as the report shows it: source is <file>#<heading> "
                        "of the table, metric its column, condition the columns and "
                        "values that pick exactly one row. A table with a phase column "
                        "also takes the factors the claims name and the Phase Factors "
                        "columns of its page, so pick rows by the factor varied, e.g. "
                        "{system: PgDuckDB, cpu: 4, concurrency: 2}. Where a phase "
                        "is repeated, add experiment_run for one run, or leave it out "
                        "and quote the mean over all runs. The harness "
                        "checks every value against the report. Empty only when the "
                        "verdict is invalid; at most 24."
                    ),
                    "items": {
                        "type": "object",
                        "properties": {
                            "id": {"type": "string", "description": "o1, o2, ..."},
                            "metric": {"type": "string"},
                            "condition": {
                                "type": "object",
                                "description": "column or factor name to one value",
                            },
                            "value": {"type": "number"},
                            "source": {
                                "type": "string",
                                "description": "e.g. report/benchmarking.md#Per Phase",
                            },
                        },
                        "required": ["id", "metric", "condition", "value", "source"],
                    },
                    "maxItems": 24,
                },
                "claims": {
                    "type": "array",
                    "description": (
                        "The claims your verdict rests on, each a short statement "
                        "about one question: kind value (one observation), comparison "
                        "(levels of system or storage_class ranked), trend (concurrency, "
                        "cpu or memory swept), interaction (how the difference between "
                        "the levels of one factor changes along another) or check (a "
                        "validity finding); stance toward the hypothesis; "
                        "derived_from the observation ids (o1, ...) and assessor "
                        "claim ids (a1, ...) it rests on. A claim resting on an "
                        "assessor claim keeps its ranking or shape; to disagree, "
                        "rest it on observations and file a dispute. Empty only "
                        "when the verdict is invalid; at most 12."
                    ),
                    "items": {
                        "type": "object",
                        "properties": {
                            "id": {"type": "string", "description": "c1, c2, ..."},
                            "question": {
                                "type": "integer", "minimum": 0,
                                "description": "index into questions",
                            },
                            "kind": {
                                "type": "string",
                                "enum": ["value", "comparison", "trend", "interaction",
                                         "check"],
                            },
                            "stance": {
                                "type": "string",
                                "enum": ["supports", "refutes", "neutral"],
                            },
                            "statement": {"type": "string"},
                            "derived_from": {"type": "array", "items": {"type": "string"}},
                            "factor": {
                                "type": "string",
                                "description": "comparison, trend and interaction: the "
                                               "factor, one of discriminates",
                            },
                            "by": {
                                "type": "string",
                                "description": "interaction: the ordered factor along "
                                               "which the difference changes",
                            },
                            "change": {
                                "type": "string",
                                "enum": ["widens", "narrows", "reverses", "constant",
                                         "non_monotone"],
                                "description": "interaction: how the difference "
                                               "between the factor's levels moves along by",
                            },
                            "measure": {
                                "type": "string",
                                "enum": ["absolute", "relative"],
                                "description": "interaction: whether change is about "
                                               "the difference (absolute) or the ratio "
                                               "(relative) between the levels",
                            },
                            "ranking": {
                                "type": "array", "items": {"type": "string"},
                                "description": "comparison: the levels, best first",
                            },
                            "shape": {
                                "type": "string",
                                "enum": sorted(_SHAPE_VALUES),
                                "description": "trend: the shape of the sweep",
                            },
                        },
                        "required": [
                            "id", "question", "kind", "stance", "statement",
                            "derived_from",
                        ],
                    },
                    "maxItems": 12,
                },
                "validity": {
                    "type": "object",
                    "properties": {
                        "scope": {"type": "string"},
                        "evidence_paths": {
                            "description": _EVIDENCE_PATHS_DESCRIPTION,
                            "type": "array",
                            "items": {"type": "string"},
                            "minItems": 1,
                        },
                    },
                    "required": ["scope", "evidence_paths"],
                },
                "disputes": {
                    "type": "array",
                    "description": (
                        "Optional. Where the deterministic characterization is "
                        "wrong or misleading for this question, say which claim "
                        "and why. Disputes are filed with the record and change "
                        "nothing the harness computed; they are how you "
                        "disagree, instead of restating a claim you do not hold."
                    ),
                    "items": {
                        "type": "object",
                        "properties": {
                            "claim": {
                                "type": "string",
                                "description": (
                                    "Which assessor claim this disputes, in your "
                                    "own words, naming its factor, fixed context "
                                    "and metric, e.g. '<factor> sweep at "
                                    "<context>, <metric>'."
                                ),
                            },
                            "reason": {"type": "string"},
                        },
                        "required": ["claim", "reason"],
                    },
                },
                "follow_up": {
                    "type": "object",
                    "properties": {
                        "action": {"type": "string", "enum": ["finish", "followup"]},
                        "rationale": {"type": "string"},
                        "unresolved_question": {"type": "string"},
                        "experiment_goal": {"type": "string"},
                        "target_queries": {
                            "type": "array",
                            "items": {"type": "integer", "minimum": 1},
                        },
                        "workload_scope": {
                            "type": "string",
                            "enum": ["parent", "subset", "full"],
                            "description": (
                                "Which queries the follow-up runs: parent keeps "
                                "this experiment's query list, subset narrows it "
                                "to target_queries, full widens it to every query "
                                "of the benchmark."
                            ),
                        },
                        "cost_rationale": {"type": "string"},
                        "independent_repeat": {"type": "boolean"},
                    },
                    "required": [
                        "action", "rationale", "unresolved_question",
                        "experiment_goal", "target_queries",
                        "workload_scope", "cost_rationale",
                    ],
                },
            },
            "required": [
                "hypothesis_verdict", "validity", "questions", "observations",
                "claims", "follow_up",
            ],
        },
    },
}

#: Tools for the design phase: read the contracts, write a specification, check
#: it, and hand it over.
DESIGN_TOOLS: list[dict[str, Any]] = TOOL_SCHEMAS + [_SUBMIT]

#: Tools for the interpretation phase. There is nothing to write: the agent
#: finds what finished and reads its way through the result folder.
INTERPRET_TOOLS: list[dict[str, Any]] = [
    schema for schema in TOOL_SCHEMAS if schema["function"]["name"] == "read_file"
] + [
    _ASSESS_COMPARISON_QUALITY, _RECORD_INTERPRETATION,
]

#: If the decision is to continue, authoring gets another fresh context and the
#: normal write/validate/submit boundary. A copy, not an alias: two names for
#: one list would let a change meant for one phase reach the other silently.
FOLLOWUP_AUTHOR_TOOLS: list[dict[str, Any]] = list(DESIGN_TOOLS)


def without_submit(schemas: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Return the same tools with ``submit`` withheld, for a dry run.

    Returns a new list rather than editing the caller's: these schema lists are
    module-level and shared between phases, so an in-place edit would outlive
    the run that asked for it.

    :param schemas: Tool schemas a phase would normally offer.
    :return: The same schemas without the submission tool.
    :rtype: list[dict[str, Any]]
    """
    return [schema for schema in schemas if schema["function"]["name"] != "submit"]
