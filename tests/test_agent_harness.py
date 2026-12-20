"""Focused tests for the agent's validation and submission boundary."""
from __future__ import annotations

import argparse
import contextlib
import io
import json
import os
import shutil
import sys
import tempfile
import threading
import time
import unittest
from pathlib import Path
from typing import Any
from unittest import mock

import yaml

from agent.harness import _runlock, agent as agent_module, prompts, revision, submit as submit_adapter
from agent.harness.agent import (
    Trajectory,
    _carry_forward,
    _phase_account,
    _phase_number,
    _write_reasoning_trace,
    _write_reports,
    main as agent_main,
    run_design,
    run_interpret,
)
import httpx
from openai import (
    APIConnectionError, BadRequestError, InternalServerError, RateLimitError,
)

from agent.harness.model_client import (
    ChatModel, ContextWindowExhausted, ModelNotServed, ModelUnreachable, Reply,
    ToolCall,
)
from agent.harness import model_client as model_client_module
from agent.harness import study as study_module
from agent.harness import tools as tools_module
from agent.harness import validate as validate_cli
from agent.harness import validation
from agent.harness.tools import (
    DESIGN_TOOLS,
    FOLLOWUP_AUTHOR_TOOLS,
    INTERPRET_TOOLS,
    ToolError,
    Workspace,
    default_result_root,
    without_submit,
)


_SPEC = """\
mode: run
title: comparison
hypothesis: one system is faster under concurrency
discriminates: [system, concurrency]
workload:
  name: tpch
  params: {scaling_factor: 1, active_queries: [5]}
  rounds: [1, 2]
  repetitions: 3
systems:
  - {name: PostgreSQL, profile: analytical-ssd}
  - {name: PgDuckDB, profile: analytical-ssd}
resources:
  cpu: {request: 4, limit: 4}
  memory: {request: 8Gi, limit: 8Gi}
  storage: {size: 10Gi}
"""

_YCSB_SPEC = """\
mode: run
title: key-value smoke test
hypothesis: a second client stream raises throughput on one PostgreSQL instance
discriminates: [concurrency]
workload:
  name: ycsb
  params: {workload: a, scaling_factor: 1, target_base: 1000,
    loading_target_factors: [1], benchmarking_target_factors: [1]}
  rounds: [1, 2]
  repetitions: 2
systems:
  - {name: PostgreSQL, profile: analytical-ssd}
resources:
  cpu: {request: 4, limit: 4}
  memory: {request: 8Gi, limit: 8Gi}
  storage: {size: 10Gi}
"""

_ENVIRONMENT = """\
resource_limits:
  max_allocatable_cpu: 64
  max_allocatable_memory: 128Gi
"""

_REPORT_PATH = "results/old/report/index.md"
_RESULT_CONTRACT_PATH = "contracts/contract_result.yml"
_REPORT = """\
---
overall_status:
  passed: 7
  failed: 0
  skipped: 0
---
### Tests

| status | label |
|---|---|
| passed | Workflow as planned |

### Overview

| phase | Throughput (requests/second) |
|---|---|
| postgresql-1-1-1 | 1458.35 |
| postgresql-1-1-2 | 1372.72 |
| pgduckdb-1-1-1 | 2100.50 |
| pgduckdb-1-1-2 | 2300.25 |

[Benchmarking](benchmarking.md)
[Execution](execution.md)
"""

#: Four cells of the fixture report, two systems at two concurrencies, beside
#: the one every scripted record quotes.
_CELLS = [
    {"id": f"o{number}", "metric": "Throughput (requests/second)",
     "condition": {"phase": phase}, "value": value,
     "source": f"{_REPORT_PATH}#Overview"}
    for number, (phase, value) in enumerate((
        ("postgresql-1-1-1", 1458.35), ("postgresql-1-1-2", 1372.72),
        ("pgduckdb-1-1-1", 2100.5), ("pgduckdb-1-1-2", 2300.25)), start=1)
]

#: The claim every scripted record makes, resting on its one observation.
_CLAIM = {
    "id": "c1", "question": 0, "kind": "value", "stance": "supports",
    "statement": "postgresql-1 serves 1458 requests per second", "derived_from": ["o1"],
}

#: The observation every scripted record quotes: one cell of the fixture report.
_OBSERVATION = {
    "id": "o1", "metric": "Throughput (requests/second)",
    "condition": {"phase": "postgresql-1-1-1"}, "value": 1458.35,
    "source": f"{_REPORT_PATH}#Overview",
}


class _Process:
    pid = 4242

    def poll(self):
        return None


class _Model:
    model = "fake"
    base_url = "http://fake/v1"
    temperature = 0.0
    max_tokens = 1000

    def __init__(self, replies: list[Reply]) -> None:
        self.replies = replies
        self.extra_body: dict[str, Any] = {}
        self.tool_sets: list[set[str]] = []
        self.messages: list[list[dict[str, Any]]] = []
        self.thinking: list[bool | None] = []

    def reply(self, _messages, tools=None, thinking=None):
        self.messages.append(list(_messages))
        self.thinking.append(thinking)
        self.tool_sets.append({tool["function"]["name"] for tool in (tools or [])})
        return self.replies.pop(0)


def _tool_reply(*calls: ToolCall) -> Reply:
    return Reply("", "", list(calls), {"role": "assistant", "content": ""}, {})


def _text_reply(text: str) -> Reply:
    return Reply(text, "", [], {"role": "assistant", "content": text}, {})


def _reasoning_only_reply(finish_reason: str = "stop") -> Reply:
    """Return a turn that produced only reasoning: no tool call, no answer.

    :param finish_reason: ``length`` when the server cut the turn off, ``stop``
        when the model ended it itself still mid-thought.
    """
    return Reply(
        "", "reasoning that never reached a conclusion", [],
        {"role": "assistant"}, {"completion_tokens": 4096},
        finish_reason=finish_reason,
    )


def _interpretation_text() -> str:
    """Return one result-contract-shaped answer for scripted model tests."""
    return """\
# Result interpretation

## Hypothesis

The benchmark question.

## Verdict

The validity checks support the stated scope.

## Evidence

The decisive measured result.

## Follow-up

No follow-up is needed.
"""


def _followup_spec(query: int = 5, code: str = "old") -> str:
    """Return a lineage-correct specification with one controlled change."""
    specification = _SPEC.replace(
        "discriminates: [system, concurrency]",
        f"discriminates: [system, concurrency]\nfollow_up_of: \"{code}\"",
    )
    specification = specification.replace(
        "active_queries: [5]", f"active_queries: [{query}]"
    )
    return specification.replace(
        "cpu: {request: 4, limit: 4}", "cpu: {request: 8, limit: 8}"
    )


def _per_connection(pods: list[tuple[str, float, float]]) -> str:
    """Render a per-pod report table from ``(phase, rate, duration_ms)`` rows."""
    lines = [
        "#### Per Connection", "",
        "| | phase | [OVERALL].Throughput(ops/sec) | [OVERALL].RunTime(ms) |",
        "|:--|:--|--:|--:|",
    ]
    lines += [
        f"| {phase}-1-{index} | {phase} | {rate} | {duration} |"
        for index, (phase, rate, duration) in enumerate(pods, 1)
    ]
    return "\n".join(lines) + "\n"


def _equal_pods(
    phase: str, total: float, pods: int, duration_ms: float = 10000.0,
) -> list[tuple[str, float, float]]:
    """Split one phase's rate evenly across pods that all ran equally long."""
    return [(phase, total / pods, duration_ms)] * pods


_FALSE_PEAK_SPEC = _YCSB_SPEC.replace("rounds: [1, 2]", "rounds: [1, 2, 4]")

_FALSE_PEAK_PHASES = """\
#### Per Phase

| phase | experiment_run | pod_count | [OVERALL].Throughput(ops/sec) | [READ].99thPercentileLatency(us) |
|:--|--:|--:|--:|--:|
| postgresql-1-1-1 | 1 | 1 | 1000 | 300 |
| postgresql-1-1-2 | 1 | 2 | 3000 | 400 |
| postgresql-1-1-3 | 1 | 4 | 2000 | 800 |
| postgresql-1-2-1 | 2 | 1 | 1000 | 310 |
| postgresql-1-2-2 | 2 | 2 | 3000 | 410 |
| postgresql-1-2-3 | 2 | 4 | 2000 | 820 |

"""


def _false_peak_report(level_two_pods: list[tuple[float, float]]) -> str:
    """Return a YCSB page whose summed rates peak at two pods.

    :param level_two_pods: ``(rate, duration_ms)`` of the two pods in each
        two-pod phase; the four-pod phases always ran equally long.
    """
    pods = []
    for run in (1, 2):
        pods += [(f"postgresql-1-{run}-2", rate, duration)
                 for rate, duration in level_two_pods]
        pods += _equal_pods(f"postgresql-1-{run}-3", 2000, 4, 4000.0)
    return _FALSE_PEAK_PHASES + _per_connection(pods)


def _record_arguments(
    questions: list[dict[str, Any]], failed_checks: int = 0, scope: str = "",
    comparison_quality: dict[str, Any] | None = None,
    result_claims: dict[str, Any] | None = None,
    follow_up: dict[str, Any] | None = None,
    hypothesis_verdict: dict[str, Any] | None = None,
    observations: list[dict[str, Any]] | None = None,
    claims: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    """Build one complete interpretation record for scripted model tests.

    Its one claim rests on the one observation and takes the verdict's side, so
    a record with any verdict but invalid passes the claims check.
    """
    normalized = [
        {
            **question,
            "validity": question.get("validity", "supported"),
            "evidence_paths": question.get("evidence_paths", [_REPORT_PATH]),
        }
        for question in questions
    ]
    verdict = hypothesis_verdict or {
        "status": "inconclusive",
        "conclusion": "The current experiment does not settle the hypothesis.",
        "evidence_paths": [_REPORT_PATH],
    }
    stance = "refutes" if verdict.get("status") == "refuted" else "supports"
    return {
        "hypothesis_verdict": verdict,
        "validity": {
            "failed_checks": failed_checks,
            "scope": scope,
            "affected_phases": [],
            "performance_metrics_affected": failed_checks > 0,
            "evidence_paths": [_REPORT_PATH],
        },
        "comparison_quality": comparison_quality or {
            "query_coverage": "not_applicable",
            "whole_workload_throughput": "not_applicable",
            "suspect_repetitions": [],
        },
        "result_claims": result_claims or {
            "ordered_sweeps": [], "categorical_comparisons": [],
        },
        "questions": normalized,
        "observations": [dict(_OBSERVATION)] if observations is None else observations,
        "claims": [{**_CLAIM, "stance": stance}] if claims is None else claims,
        "follow_up": follow_up or {
            "action": "finish",
            "rationale": "the current result is sufficient",
            "unresolved_question": "",
            "experiment_goal": "",
            "target_queries": [],
            "workload_scope": "parent",
            "cost_rationale": "No additional cluster time is needed.",
        },
    }


def _only_investigation(trajectories: Path) -> Path:
    """Return the one investigation directory under a trajectories folder.

    The folder also holds the shared ``inbox/`` and ``status/`` directories, and
    the order a directory lists its entries in is not defined, so the
    investigation is the entry that carries a trajectory.
    """
    investigations = [
        path for path in trajectories.iterdir()
        if (path / "trajectory.jsonl").is_file()
    ]
    assert len(investigations) == 1, investigations
    return investigations[0]


def _evidence_record_reply(identifier: str, arguments: dict) -> Reply:
    """Read the required evidence and submit one interpretation record."""
    return _tool_reply(
        ToolCall(f"{identifier}-report", "read_file", {"path": _REPORT_PATH}),
        ToolCall(
            f"{identifier}-contract", "read_file", {"path": _RESULT_CONTRACT_PATH}
        ),
        ToolCall(identifier, "record_interpretation", arguments),
    )


class WorkspaceTest(unittest.TestCase):
    def setUp(self) -> None:
        self.temporary = tempfile.TemporaryDirectory()
        self.root = Path(self.temporary.name).resolve()
        (self.root / "contracts").mkdir()
        (self.root / "results").mkdir()
        (self.root / "environment.yml").write_text(_ENVIRONMENT)
        self.run = self.root / "trajectory"
        self.run.mkdir()
        for name in ("contract_catalog.yml", "contract_result.yml"):
            shutil.copyfile(Path("contracts") / name, self.root / "contracts" / name)
        report = self.root / _REPORT_PATH
        report.parent.mkdir(parents=True)
        report.write_text(_REPORT)
        self.workspace = Workspace(
            root=str(self.root), inbox="inbox",
            catalog_path="contracts/contract_catalog.yml",
            environment_path="environment.yml",
            results_root=str(self.root / "results"), run_directory=self.run,
        )
        # These tests read and assess result pages directly. Which result files a
        # context may read is tested on its own in ResultReadScopeTest.
        self.workspace._readable_roots.append((self.root / "results").resolve())
        self.path = "inbox/followup.yml"

    def tearDown(self) -> None:
        self.temporary.cleanup()

    def _validate(self) -> None:
        self.workspace.write_file(self.path, _SPEC)
        self.assertTrue(self.workspace.validate(self.path)["valid"])

    def test_an_explicit_null_reads_as_an_omitted_optional_field(self) -> None:
        """The catalog documents null as meaning unset; rejecting it contradicts that."""
        self.workspace.write_file(
            self.path, _SPEC.replace("  storage: {size: 10Gi}",
                                     "  storage: {size: 10Gi}\n  storage_class: null"))

        verdict = self.workspace.validate(self.path)

        self.assertTrue(verdict["valid"], verdict.get("errors"))

    def test_a_throughput_sweep_of_factors_is_a_list_of_numbers(self) -> None:
        """The catalog declares these sweeps as list[float]; the validator must know it."""
        self.workspace.write_file(self.path, _YCSB_SPEC)

        verdict = self.workspace.validate(self.path)

        self.assertTrue(verdict["valid"], verdict.get("errors"))

    def test_the_method_contract_is_readable_and_hashed_into_provenance(self) -> None:
        """The third contract has to reach the model and the trajectory alike."""
        method = self.root / "agent" / "handbook" / "handbook.md"
        method.parent.mkdir(parents=True, exist_ok=True)
        method.write_text("# Method contract\n\n- M1.1 state a refutable claim\n")
        workspace = Workspace(
            root=str(self.root), inbox="inbox",
            catalog_path="contracts/contract_catalog.yml",
            environment_path="environment.yml",
            method_path="agent/handbook/handbook.md",
            results_root=str(self.root / "results"), run_directory=self.run,
        )

        self.assertIn("M1.1", workspace.read_file("agent/handbook/handbook.md")["text"])

    def test_the_handbook_appendix_beside_it_is_readable(self) -> None:
        method = self.root / "agent" / "handbook" / "handbook.md"
        method.parent.mkdir(parents=True, exist_ok=True)
        method.write_text("# Method contract\n")
        (method.parent / "handbook_appendix.md").write_text("# Appendix\n\n## Sources\n")
        (method.parent / "handbook_source_map.md").write_text("# Not for the agent\n")
        workspace = Workspace(
            root=str(self.root), inbox="inbox",
            catalog_path="contracts/contract_catalog.yml",
            method_path="agent/handbook/handbook.md",
            results_root=str(self.root / "results"), run_directory=self.run,
        )

        result = workspace.read_file("agent/handbook/handbook_appendix.md", "## Sources")
        self.assertIn("## Sources", result["text"])
        with self.assertRaises(ToolError):
            workspace.peek_text("agent/handbook/handbook_source_map.md")

    @unittest.skipIf(sys.platform == "win32", "the message shows native path separators")
    def test_a_read_aimed_at_the_handbook_is_served_from_it(self) -> None:
        """Models guessed mount points for turns on end when the refusal said
        only 'no'. A guess whose file name is the handbook's is served from the
        handbook; a file of that name that exists elsewhere is refused with a
        hint to the handbook's path."""
        method = self.root / "agent" / "handbook" / "handbook.md"
        method.parent.mkdir(parents=True, exist_ok=True)
        method.write_text("# Method contract\n")
        (method.parent / "handbook_appendix.md").write_text("# Appendix\n")
        workspace = Workspace(
            root=str(self.root), inbox="inbox",
            catalog_path="contracts/contract_catalog.yml",
            method_path="agent/handbook/handbook.md",
            results_root=str(self.root / "results"), run_directory=self.run,
        )

        def served_as(path: str) -> str:
            return workspace.call("read_file", {"path": path})["read_as"]

        def refusal(path: str) -> str:
            return workspace.call("read_file", {"path": path})["error"]

        # Design phase: the read scope is the contracts, the inbox and the handbook.
        self.assertEqual(served_as("/agent/handbook/handbook.md"), "agent/handbook/handbook.md")
        self.assertEqual(served_as("handbook_appendix.md"),
                         "agent/handbook/handbook_appendix.md")
        self.assertNotIn("handbook", refusal("/etc/hostname"))

        workspace.restrict_to_result(_REPORT_PATH, _RESULT_CONTRACT_PATH)

        for guess in ("/agent/handbook/handbook.md", "handbook.md",
                      "../handbook/handbook.md", "/state/results/1/agent/handbook/handbook.md"):
            self.assertEqual(served_as(guess), "agent/handbook/handbook.md")
        # A real file of the handbook's name is not the handbook.
        elsewhere = self.root / "results" / "old" / "report" / "handbook.md"
        elsewhere.write_text("# Not the handbook\n")
        self.assertEqual(
            workspace.call("read_file", {"path": str(elsewhere)})["kind"], "not_reachable")
        self.assertIn("readable as 'agent/handbook/handbook.md'", refusal(str(elsewhere)))
        self.assertNotIn("handbook", refusal("results/old/report/secret.md"))

    def test_a_claim_no_measurement_could_refute_is_rejected(self) -> None:
        """M1.1: adequacy language means every possible run confirms the hypothesis."""
        self.workspace.write_file(self.path, _SPEC.replace(
            "hypothesis: one system is faster under concurrency",
            "hypothesis: both systems perform acceptably under concurrency"))

        verdict = self.workspace.validate(self.path)

        self.assertFalse(verdict["valid"])
        self.assertIn("M1.1", verdict["errors"][0]["message"])

    def test_a_claim_naming_a_threshold_is_accepted(self) -> None:
        """The check refuses vagueness, not any particular wording."""
        self.workspace.write_file(self.path, _SPEC.replace(
            "hypothesis: one system is faster under concurrency",
            "hypothesis: PgDuckDB completes the workload in under 60 seconds"))

        verdict = self.workspace.validate(self.path)

        self.assertTrue(verdict["valid"], verdict.get("errors"))

    def test_an_elastic_resource_envelope_is_rejected_in_a_comparison(self) -> None:
        """M2.3: a burstable arm receives whatever the node has spare."""
        self.workspace.write_file(self.path, _SPEC.replace(
            "  cpu: {request: 4, limit: 4}", "  cpu: {request: 2, limit: 4}"))

        verdict = self.workspace.validate(self.path)

        self.assertFalse(verdict["valid"])
        message = verdict["errors"][0]["message"]
        self.assertIn("M2.3", message)
        self.assertEqual(verdict["errors"][0]["kind"], "elastic_envelope")

    def test_a_workload_with_no_declared_minimum_still_needs_repetition(self) -> None:
        """M5.1 binds every comparison, not only the workloads the catalog covers."""
        self.workspace.write_file(
            self.path, _YCSB_SPEC.replace("  repetitions: 2", "  repetitions: 1"))

        verdict = self.workspace.validate(self.path)

        self.assertFalse(verdict["valid"])
        self.assertIn("M5.1", verdict["errors"][0]["message"])

    def test_independent_method_violations_are_reported_together(self) -> None:
        """One lesson per attempt spends the budget on round trips, not on design."""
        self.workspace.write_file(self.path, _YCSB_SPEC.replace(
            "  repetitions: 2", "  repetitions: 1").replace(
            "  cpu: {request: 4, limit: 4}", "  cpu: {request: 2, limit: 4}"))

        verdict = self.workspace.validate(self.path)

        self.assertFalse(verdict["valid"])
        cited = " ".join(error["message"] for error in verdict["errors"])
        self.assertIn("M2.3", cited)
        self.assertIn("M5.1", cited)

    def test_a_single_treatment_is_told_how_to_become_an_experiment(self) -> None:
        """discriminates cannot be emptied, so the only way out is a second treatment."""
        self.workspace.write_file(
            self.path, _YCSB_SPEC.replace("  rounds: [1, 2]", "  rounds: [1]"))

        verdict = self.workspace.validate(self.path)

        self.assertFalse(verdict["valid"])
        message = verdict["errors"][0]["message"]
        self.assertIn("a second entry in rounds", message)

    def test_a_ddl_sweep_is_a_factor(self) -> None:
        """A list in systems[].ddl adds configurations, so discriminates must name ddl."""
        self._use_draft_catalog()
        swept = _YCSB_SPEC.replace(
            "profile: analytical-ssd}", "profile: analytical-ssd, ddl: {fillfactor: [100, 80]}}")
        self.workspace.write_file(self.path, swept)
        verdict = self.workspace.validate(self.path)
        self.assertFalse(verdict["valid"])
        self.assertIn("M2.6", verdict["errors"][0]["message"])
        self.assertIn("ddl", verdict["errors"][0]["message"])

        self.workspace.write_file(self.path, swept.replace(
            "discriminates: [concurrency]", "discriminates: [concurrency, ddl]"))
        self.assertTrue(self.workspace.validate(self.path)["valid"])

    def test_a_ddl_sweep_multiplies_the_runs(self) -> None:
        experiment = yaml.safe_load(_YCSB_SPEC)
        runs = validation.count_runs(experiment)
        experiment["systems"][0]["ddl"] = {"fillfactor": [100, 90, 80]}
        self.assertEqual(validation.count_runs(experiment), 3 * runs)
        experiment["systems"][0]["ddl"] = {"fillfactor": 80}
        self.assertEqual(validation.count_runs(experiment), runs)

    def test_a_single_factor_written_as_a_bare_number_says_what_to_write(self) -> None:
        """Blaming the contract leaves the author no way forward; name the shape instead."""
        self.workspace.write_file(
            self.path, _YCSB_SPEC.replace("loading_target_factors: [1]",
                                          "loading_target_factors: 1"))

        verdict = self.workspace.validate(self.path)

        self.assertFalse(verdict["valid"])
        self.assertEqual(verdict["errors"][0]["kind"], "wrong_type")

    def test_an_unavailable_storage_class_names_the_usable_ones(self) -> None:
        """A closed list the author cannot see has to be quoted back to them."""
        (self.root / "environment.yml").write_text(
            _ENVIRONMENT + "storage_classes:\n- {name: cephcsi, usable: true}\n"
            "- {name: shared, usable: true}\n- {name: ceph, usable: false}\n")
        self.workspace.write_file(
            self.path, _SPEC.replace("  storage: {size: 10Gi}",
                                     "  storage: {size: 10Gi}\n  storage_class: ssd"))

        verdict = self.workspace.validate(self.path)

        self.assertFalse(verdict["valid"])
        message = verdict["errors"][0]["message"]
        self.assertIn("cephcsi, shared", message)
        self.assertNotIn("ceph,", message)
        self.assertIn("Omit the field", message)

    def test_a_profile_storage_refusal_names_what_this_cluster_offers(self) -> None:
        """analytical-ssd allows ssd or node-local; a cluster without ssd offers node-local.

        Two copies of the pg_duckdb cohort were refused nvme by the profile,
        and one then wrote ssd, which the cluster does not have.
        """
        (self.root / "environment.yml").write_text(
            _ENVIRONMENT + "storage_classes:\n- {name: nvme, usable: true}\n")
        self.workspace.write_file(
            self.path, _SPEC.replace("  storage: {size: 10Gi}",
                                     "  storage: {size: 10Gi}\n  storage_class: nvme"))

        verdict = self.workspace.validate(self.path)

        self.assertFalse(verdict["valid"])
        message = verdict["errors"][0]["message"]
        self.assertIn("requires storage_class in ['ssd', None]", message)
        self.assertIn("PostgreSQL, PgDuckDB with profile 'analytical-ssd' can take only "
                      "no resources.storage_class at all (node-local storage).", message)
        self.assertNotIn("storage_class: ssd", message)

    def test_a_yaml_error_quotes_the_line_and_how_to_quote_a_colon(self) -> None:
        """A model handed only line and column repaired a different line three times."""
        self.workspace.write_file(
            self.path, "title: A vs B: which is faster\n" + _SPEC)

        verdict = self.workspace.validate(self.path)

        self.assertEqual(verdict["errors"][0]["kind"], "unreadable_input")
        message = verdict["errors"][0]["message"]
        self.assertIn("the line: title: A vs B: which is faster", message)
        self.assertIn("must be quoted", message)

    def test_a_listed_but_unusable_storage_class_is_refused(self) -> None:
        """The cluster may list a class bexhoma cannot provision on."""
        (self.root / "environment.yml").write_text(
            _ENVIRONMENT + "storage_classes:\n- {name: cephcsi, usable: true}\n"
            "- {name: cephxfs, usable: false}\n")
        # analytical-ssd's requires would refuse cephxfs before the cluster is asked.
        self.workspace.write_file(
            self.path, _SPEC.replace(", profile: analytical-ssd}", "}")
                            .replace("  storage: {size: 10Gi}",
                                     "  storage: {size: 10Gi}\n  storage_class: cephxfs"))

        verdict = self.workspace.validate(self.path)

        self.assertFalse(verdict["valid"])
        self.assertEqual(verdict["errors"][0]["kind"], "storage_class_unusable")
        self.assertIn("'cephxfs'", verdict["errors"][0]["message"])

    def test_submit_requires_unchanged_validated_bytes(self) -> None:
        self._validate()
        self.workspace.write_file(self.path, _SPEC + "# changed\n")
        self.assertEqual(self.workspace.call("submit", {"path": self.path})["kind"],
                         "changed_since_validate")

    def test_interpretation_reads_only_files_reachable_from_one_report(self) -> None:
        """A selected report must not expose unlinked or sibling-result files."""
        linked = self.root / "results" / "old" / "report" / "benchmarking.md"
        linked.write_text("linked evidence\n")
        unlinked = self.root / "results" / "old" / "report" / "secret.md"
        unlinked.write_text("unlinked evidence\n")
        sibling = self.root / "results" / "other" / "report" / "index.md"
        sibling.parent.mkdir(parents=True)
        sibling.write_text("other result\n")

        self.workspace.restrict_to_result(_REPORT_PATH, _RESULT_CONTRACT_PATH)

        self.assertIn("text", self.workspace.read_file(_REPORT_PATH))
        self.assertEqual(self.workspace.read_file(str(linked))["text"], "linked evidence\n")
        self.assertEqual(self.workspace.call(
            "read_file", {"path": str(unlinked)}
        )["kind"], "not_reachable")
        self.assertEqual(self.workspace.call(
            "read_file", {"path": str(sibling)}
        )["kind"], "not_reachable")

    def test_submit_is_bound_to_the_validated_contract(self) -> None:
        self._validate()
        catalog = self.root / "contracts" / "contract_catalog.yml"
        catalog.write_text(catalog.read_text() + "\n# changed\n")
        self.assertEqual(self.workspace.call("submit", {"path": self.path})["kind"],
                         "changed_since_validate")

    def test_an_oversized_file_is_cut_and_says_so(self) -> None:
        # bexhoma's report pages run to hundreds of thousands of tokens, so a
        # whole-file read would end the run with a context-length error.
        path = self.root / "results" / "big.log"
        path.write_text("x" * 40_000)
        result = self.workspace.read_file(str(path))
        self.assertEqual(result["bytes"], 40_000)
        self.assertEqual(len(result["text"]), 24_000)
        self.assertIn("only the first", result["truncated"])

    def test_a_small_file_is_returned_whole(self) -> None:
        self.workspace.write_file(self.path, _SPEC)
        result = self.workspace.read_file(self.path)
        self.assertEqual(result["text"], _SPEC)
        self.assertNotIn("truncated", result)

    def test_a_markdown_section_past_the_file_limit_is_addressable(self) -> None:
        text = "# Front\n" + "x" * 30_000 + "\n### Errors\nimportant evidence\n### Provenance\nlinks\n"
        path = self.root / "results" / "report.md"
        path.write_text(text)
        self.assertEqual(self.workspace.read_file(str(path))["kind"], "file_too_large")
        result = self.workspace.read_file(str(path), "### Errors")
        self.assertEqual(result["text"], "### Errors\nimportant evidence\n")

    def test_a_long_markdown_section_can_be_continued(self) -> None:
        section = "### Latency\n" + "x" * 14_000 + "\n"
        path = self.root / "results" / "report.md"
        path.write_text("# Report\n" + section + "### Provenance\nlinks\n")

        first = self.workspace.read_file(str(path), "### Latency")
        self.assertEqual(first["next_offset"], 12_000)
        self.assertIn("Continue with offset=12000", first["truncated"])
        second = self.workspace.read_file(
            str(path), "### Latency", first["next_offset"]
        )

        self.assertEqual(first["text"] + second["text"], section)
        self.assertNotIn("truncated", second)

    def test_read_offset_requires_a_section_and_valid_range(self) -> None:
        path = self.root / "results" / "report.md"
        path.write_text("### Evidence\nshort\n")
        self.assertEqual(self.workspace.read_file(str(path), offset=1)["kind"],
                         "offset_without_section")
        self.assertIn(
            "past the selected section",
            self.workspace.read_file(str(path), "### Evidence", 10_000)["error"],
        )

    def test_comparison_quality_separates_coverage_and_flags_anomalies(self) -> None:
        report = self.root / "results" / "quality.md"
        report.write_text("""\
#### Per Phase

| phase | experiment_run | client | Geo Times [s] |
|:--|--:|--:|--:|
| pgduckdb-1-1-1 | 1 | 1 | 9.0 |
| pgduckdb-1-2-1 | 2 | 1 | 9.2 |
| pgduckdb-1-3-1 | 3 | 1 | 9.1 |
| postgresql-1-1-1 | 1 | 1 | 6.0 |
| postgresql-1-2-1 | 2 | 1 | 6.2 |
| postgresql-1-3-1 | 3 | 1 | 1.0 |

### Latency of Timer Execution [ms]
| Queries | pgduckdb-1-1-1-1-1 | postgresql-1-1-1-1-1 |
|:--|--:|--:|
| First (TPC-H Q1) | 10 | 8 |
| Third (TPC-H Q3) | 30 | 20 |

### Errors (failed queries)
| | First (TPC-H Q1) | Second (TPC-H Q2) | Third (TPC-H Q3) |
|:--|--:|--:|--:|
| postgresql-1-1-1-1-1 | 0 | 1 | 0 |
""")

        result = self.workspace.assess_comparison_quality(str(report))

        self.assertEqual(result["query_coverage"], "partial")
        self.assertEqual(result["unresolved_queries"], [2])
        self.assertEqual(result["whole_workload_throughput"], "not_comparable")
        self.assertEqual(
            result["systems"]["postgresql-1"]["completed_queries"], [1, 3]
        )
        self.assertEqual(
            result["suspect_repetitions"][0]["phase"], "postgresql-1-3-1"
        )
        self.assertEqual(
            result["suspect_repetitions"][0]["status"], "suspect_not_invalid"
        )

    def test_result_characterization_uses_declared_factors_not_workload_names(self) -> None:
        """A future workload gets the same numeric-sweep check from its report shape."""
        report = self.root / "results" / "future" / "report" / "benchmarking.md"
        report.parent.mkdir(parents=True)
        report.write_text("""\
#### Per Phase

| phase | experiment_run | pod_count | Aggregate Throughput [items/s] |
|:--|--:|--:|--:|
| postgresql-1-1-1 | 1 | 1 | 100 |
| postgresql-1-2-1 | 2 | 1 | 110 |
| postgresql-1-1-2 | 1 | 2 | 210 |
| postgresql-1-2-2 | 2 | 2 | 230 |
""")
        specification = """\
discriminates: [concurrency]
workload: {name: future-benchmarker, rounds: [1, 2]}
systems: [{name: PostgreSQL}]
resources:
  cpu: {request: 2, limit: 2}
  memory: {request: 4Gi, limit: 4Gi}
"""

        result = self.workspace.assess_comparison_quality(
            str(report), specification
        )["result_characterization"]

        self.assertEqual(result["unsupported_factors"], [])
        self.assertEqual(result["ordered_sweeps"][0]["shape"], "rises_throughout")
        self.assertEqual(
            [item["mean"] for item in result["ordered_sweeps"][0]["values"]],
            [105.0, 220.0],
        )

    def test_ordered_shape_vocabulary_has_deterministic_boundaries(self) -> None:
        """Every allowed typed shape follows from resolvable steps alone."""
        # Noiseless levels, so the five-percent floor alone decides resolvability.
        cases = [
            ([(1, 10), (2, 20), (3, 30)], ("rises_throughout", None)),
            ([(1, 30), (2, 20), (3, 10)], ("falls_throughout", None)),
            ([(1, 10), (2, 20), (3, 20.5)], ("saturates_at_level", 2)),
            ([(1, 10), (2, 20), (3, 12)], ("reverses_beyond_level", 2)),
            ([(1, 10), (2, 10.4), (3, 10.2)], ("flat", None)),
            ([(1, 10), (2, 20), (3, 18), (4, 30)], ("non_monotone", None)),
        ]

        for levels, expected in cases:
            with self.subTest(expected=expected[0]):
                noiseless = [
                    (level, mean, tools_module._SHAPE_NOISE_FLOOR * abs(mean))
                    for level, mean in levels
                ]
                self.assertEqual(tools_module._classify_shape(noiseless), expected)

    def test_a_step_inside_its_own_repetition_spread_is_not_a_trend(self) -> None:
        """Noise must not be read as movement, whichever way it happens to fall."""
        # Two levels 20 apart, but each level's own repetitions range over 60.
        noisy = [(1, 100.0, 30.0), (2, 120.0, 30.0)]
        self.assertEqual(tools_module._classify_shape(noisy), ("flat", None))
        # The same means, measured tightly, are a rise.
        tight = [(1, 100.0, 1.0), (2, 120.0, 1.0)]
        self.assertEqual(tools_module._classify_shape(tight), ("rises_throughout", None))

    def test_agreeing_repetitions_resolve_a_step_one_run_cannot(self) -> None:
        """The noise floor is per measurement, so repetitions narrow it like any noise."""
        def levels(repetitions: int) -> list[tuple[float, float, float]]:
            return [
                (level, value, tools_module._level_noise([value] * repetitions, value))
                for level, value in ((1, 100.0), (2, 108.0))
            ]

        self.assertEqual(tools_module._classify_shape(levels(1)), ("flat", None))
        self.assertEqual(
            tools_module._classify_shape(levels(10)), ("rises_throughout", None)
        )

    def test_latency_columns_are_characterized_alongside_throughput(self) -> None:
        """The question asked about response time, so latency needs a typed claim too."""
        metrics = tools_module._characterized_metrics([
            "phase", "pod_count", "[OVERALL].Throughput(ops/sec)",
            "[UPDATE].99thPercentileLatency(us)", "Geo Times [s]",
        ])
        self.assertEqual(metrics, [
            ("[OVERALL].Throughput(ops/sec)", "higher_is_better"),
            ("[UPDATE].99thPercentileLatency(us)", "lower_is_better"),
            ("Geo Times [s]", "lower_is_better"),
        ])

    def test_characterization_handles_resource_sweeps_and_system_comparisons(self) -> None:
        """Every factor type in the contract has a typed deterministic result."""
        report = self.root / "results" / "factors" / "report" / "benchmarking.md"
        report.parent.mkdir(parents=True)
        report.write_text("""\
#### Per Phase

| phase | experiment_run | pod_count | Throughput |
|:--|--:|--:|--:|
| postgresql-1-1-1 | 1 | 1 | 100 |
| postgresql-1-2-1 | 2 | 1 | 110 |
| postgresql-2-1-1 | 1 | 1 | 180 |
| postgresql-2-2-1 | 2 | 1 | 200 |
| pgduckdb-1-1-1 | 1 | 1 | 140 |
| pgduckdb-1-2-1 | 2 | 1 | 150 |
| pgduckdb-2-1-1 | 1 | 1 | 230 |
| pgduckdb-2-2-1 | 2 | 1 | 250 |
""")
        specification = """\
discriminates: [system, memory]
workload: {name: any-benchmarker, rounds: [1]}
systems: [{name: PostgreSQL}, {name: PgDuckDB}]
resources:
  cpu: {request: 2, limit: 2}
  memory:
    - {request: 4Gi, limit: 4Gi}
    - {request: 8Gi, limit: 8Gi}
"""

        result = self.workspace.assess_comparison_quality(
            str(report), specification
        )["result_characterization"]

        self.assertEqual(result["unsupported_factors"], [])
        self.assertEqual(len(result["ordered_sweeps"]), 2)
        self.assertTrue(all(
            item["factor"] == "memory" for item in result["ordered_sweeps"]
        ))
        self.assertEqual(len(result["categorical_comparisons"]), 2)
        self.assertTrue(all(
            item["ranking"] == ["PgDuckDB", "PostgreSQL"]
            for item in result["categorical_comparisons"]
        ))

    def test_characterization_handles_cpu_sweeps(self) -> None:
        """CPU cells use cores as ordered levels, including millicore input."""
        report = self.root / "results" / "cpu" / "report" / "benchmarking.md"
        report.parent.mkdir(parents=True)
        report.write_text("""\
#### Per Phase

| phase | experiment_run | pod_count | Throughput |
|:--|--:|--:|--:|
| postgresql-1-1-1 | 1 | 1 | 100 |
| postgresql-1-2-1 | 2 | 1 | 110 |
| postgresql-2-1-1 | 1 | 1 | 190 |
| postgresql-2-2-1 | 2 | 1 | 210 |
""")
        specification = """\
discriminates: [cpu]
workload: {name: any-benchmarker, rounds: [1]}
systems: [{name: PostgreSQL}]
resources:
  cpu:
    - {request: 500m, limit: 500m}
    - {request: 2, limit: 2}
  memory: {request: 4Gi, limit: 4Gi}
"""

        claim = self.workspace.assess_comparison_quality(
            str(report), specification
        )["result_characterization"]["ordered_sweeps"][0]

        self.assertEqual(claim["factor"], "cpu")
        self.assertEqual(
            [value["level"] for value in claim["values"]], [0.5, 2.0]
        )

    def test_rounds_that_measured_nothing_are_left_out_of_the_sweep(self) -> None:
        """A repetition that did no work must not flatten the levels it joins."""
        report = self.root / "results" / "dead-run" / "report" / "benchmarking.md"
        report.parent.mkdir(parents=True)
        report.write_text("""\
#### Per Phase

| phase | experiment_run | pod_count | Throughput |
|:--|--:|--:|--:|
| postgresql-1-1-1 | 1 | 1 | 0 |
| postgresql-1-1-2 | 1 | 2 | 0 |
| postgresql-1-1-3 | 1 | 4 | nan |
| postgresql-1-2-1 | 2 | 1 | 100 |
| postgresql-1-2-2 | 2 | 2 | 200 |
| postgresql-1-2-3 | 2 | 4 | 120 |
| postgresql-1-3-1 | 3 | 1 | 104 |
| postgresql-1-3-2 | 3 | 2 | 210 |
| postgresql-1-3-3 | 3 | 4 | 110 |
""")
        specification = """\
discriminates: [concurrency]
workload: {name: any-benchmarker, rounds: [1, 2, 4]}
systems: [{name: PostgreSQL}]
resources:
  cpu: {request: 2, limit: 2}
  memory: {request: 4Gi, limit: 4Gi}
"""

        result = self.workspace.assess_comparison_quality(
            str(report), specification
        )["result_characterization"]

        claim = result["ordered_sweeps"][0]
        self.assertEqual(
            (claim["shape"], claim["turning_level"]), ("reverses_beyond_level", 2.0)
        )
        self.assertEqual(
            [value["mean"] for value in claim["values"]], [102.0, 205.0, 115.0]
        )
        self.assertEqual(
            result["excluded_phases"],
            ["postgresql-1-1-1", "postgresql-1-1-2", "postgresql-1-1-3"],
        )

    def test_a_round_without_latency_still_counts_for_throughput(self) -> None:
        """A benchmarker that wrote no latency profile still measured its throughput."""
        report = self.root / "results" / "no-profile" / "report" / "benchmarking.md"
        report.parent.mkdir(parents=True)
        report.write_text("""\
#### Per Phase

| phase | experiment_run | pod_count | Throughput | Latency [ms] |
|:--|--:|--:|--:|--:|
| postgresql-1-1-1 | 1 | 1 | 100 | 2 |
| postgresql-1-1-2 | 1 | 2 | 200 | nan |
| postgresql-1-1-3 | 1 | 4 | 300 | 6 |
| postgresql-1-2-1 | 2 | 1 | 102 | 2 |
| postgresql-1-2-2 | 2 | 2 | 204 | 4 |
| postgresql-1-2-3 | 2 | 4 | 306 | 6 |
""")
        specification = """\
discriminates: [concurrency]
workload: {name: any-benchmarker, rounds: [1, 2, 4]}
systems: [{name: PostgreSQL}]
resources:
  cpu: {request: 2, limit: 2}
  memory: {request: 4Gi, limit: 4Gi}
"""

        result = self.workspace.assess_comparison_quality(
            str(report), specification
        )["result_characterization"]

        repetitions = {
            claim["metric"]: [value["repetitions"] for value in claim["values"]]
            for claim in result["ordered_sweeps"]
        }
        self.assertEqual(
            repetitions, {"Throughput": [2, 2, 2], "Latency [ms]": [2, 1, 2]}
        )
        self.assertEqual(result["excluded_phases"], [])
        self.assertEqual(
            result["partially_excluded_phases"],
            {"postgresql-1-1-2": ["Latency [ms]"]},
        )

    def test_concurrency_levels_count_client_threads_not_pods(self) -> None:
        """A YCSB pod runs several clients, so its sweep is labelled in clients."""
        report = self.root / "results" / "threads" / "report" / "benchmarking.md"
        report.parent.mkdir(parents=True)
        report.write_text("""\
#### Per Phase

| phase | experiment_run | threads | pod_count | [OVERALL].Throughput(ops/sec) |
|:--|--:|--:|--:|--:|
| postgresql-1-1-1 | 1 | 16 | 1 | 1000 |
| postgresql-1-1-2 | 1 | 32 | 2 | 2000 |

""" + _per_connection(_equal_pods("postgresql-1-1-2", 2000, 2)))
        specification = """\
discriminates: [concurrency]
workload: {name: ycsb, rounds: [1, 2]}
benchmarking: {pods: 1, threads: 16}
systems: [{name: PostgreSQL}]
resources:
  cpu: {request: 2, limit: 2}
  memory: {request: 4Gi, limit: 4Gi}
"""

        claim = self.workspace.assess_comparison_quality(
            str(report), specification
        )["result_characterization"]["ordered_sweeps"][0]

        self.assertEqual(claim["factor_unit"], "clients")
        self.assertEqual(
            [value["level"] for value in claim["values"]], [16.0, 32.0]
        )

    def test_rates_over_equal_durations_add_up_without_discrepancy(self) -> None:
        """Pods that ran equally long make the summed rate the whole-round rate."""
        self.assertEqual(
            tools_module._common_duration_rate([100.0, 50.0], [2.0, 2.0]),
            (150.0, 150.0, 0.0),
        )

    def test_rates_over_unequal_durations_are_measured_against_the_longest(self) -> None:
        """Two workers of 100/s for 1 s and 50/s for 2 s delivered 100/s, not 150/s."""
        self.assertEqual(
            tools_module._common_duration_rate([100.0, 50.0], [1.0, 2.0]),
            (150.0, 100.0, 0.5),
        )

    def test_a_false_throughput_peak_from_unequal_pod_durations_is_withheld(self) -> None:
        """The 2026-09-24 incident: a summed-rate peak must not become a typed shape."""
        report = self.root / "results" / "peak" / "report" / "benchmarking.md"
        report.parent.mkdir(parents=True)
        throughput = "[OVERALL].Throughput(ops/sec)"

        report.write_text(_false_peak_report([(1500.0, 2000.0), (1500.0, 2000.0)]))
        honest = self.workspace.assess_comparison_quality(str(report), _FALSE_PEAK_SPEC)
        report.write_text(_false_peak_report([(2000.0, 1000.0), (1000.0, 2000.0)]))
        distorted = self.workspace.assess_comparison_quality(
            str(report), _FALSE_PEAK_SPEC)

        # The same phase figures form a reversal when the pods ran equally long...
        self.assertEqual(
            honest["rate_aggregation"]["status"], "no_material_discrepancy_detected")
        self.assertEqual(
            [(claim["shape"], claim["turning_level"])
             for claim in honest["result_characterization"]["ordered_sweeps"]
             if claim["metric"] == throughput],
            [("reverses_beyond_level", 2.0)],
        )
        self.assertEqual(agent_module._withheld_rate_notice(honest), "")
        # ...and no throughput shape at all when they did not.
        aggregation = distorted["rate_aggregation"]
        self.assertEqual(aggregation["status"], "material_discrepancy")
        self.assertEqual(
            aggregation["withheld_phases"], ["postgresql-1-1-2", "postgresql-1-2-2"])
        entry = aggregation["phases"][0]
        self.assertEqual(
            (entry["summed_rate"], entry["common_duration_rate_approximation"],
             entry["excess"]),
            (3000.0, 2000.0, 0.5),
        )
        characterization = distorted["result_characterization"]
        self.assertNotIn(
            throughput,
            [claim["metric"] for claim in characterization["ordered_sweeps"]],
        )
        self.assertEqual(
            characterization["withheld_claims"],
            [{"factor": "concurrency", "context": {}, "metric": throughput}],
        )
        self.assertIn("50%", agent_module._withheld_rate_notice(distorted))

    def test_withholding_a_summed_rate_keeps_the_other_metrics(self) -> None:
        """A throughput aggregation failure says nothing against the latency series."""
        report = self.root / "results" / "peak" / "report" / "benchmarking.md"
        report.parent.mkdir(parents=True)
        report.write_text(_false_peak_report([(2000.0, 1000.0), (1000.0, 2000.0)]))

        sweeps = self.workspace.assess_comparison_quality(
            str(report), _FALSE_PEAK_SPEC)["result_characterization"]["ordered_sweeps"]

        self.assertEqual(
            [(claim["metric"], claim["shape"]) for claim in sweeps],
            [("[READ].99thPercentileLatency(us)", "rises_throughout")],
        )

    def test_a_summed_rate_that_cannot_be_checked_is_withheld(self) -> None:
        """Missing or unusable pod rows leave the sum unverified, not trusted."""
        report = self.root / "results" / "peak" / "report" / "benchmarking.md"
        report.parent.mkdir(parents=True)
        complete = [(1500.0, 2000.0), (1500.0, 2000.0)]
        cases = {
            "no per-pod table": _FALSE_PEAK_PHASES,
            "a missing pod row": _false_peak_report(complete[:1]),
            "a zero duration": _false_peak_report([(1500.0, 0.0), (1500.0, 2000.0)]),
            "a non-numeric rate": _false_peak_report([("n/a", 2000.0), (1500.0, 2000.0)]),
        }
        for case, page in cases.items():
            with self.subTest(case):
                report.write_text(page)

                result = self.workspace.assess_comparison_quality(
                    str(report), _FALSE_PEAK_SPEC)

                self.assertEqual(result["rate_aggregation"]["status"], "unchecked")
                self.assertIn(
                    "postgresql-1-1-2",
                    [entry["phase"]
                     for entry in result["rate_aggregation"]["unchecked_phases"]],
                )
                self.assertEqual(
                    [claim["metric"] for claim
                     in result["result_characterization"]["withheld_claims"]],
                    ["[OVERALL].Throughput(ops/sec)"],
                )
                self.assertIn(
                    "could not be checked",
                    agent_module._withheld_rate_notice(result),
                )

    def test_a_discrepancy_in_a_dropped_round_still_withholds_its_comparison(
        self,
    ) -> None:
        """Dropping a skewed round for another reason must not restore the curve."""
        report = self.root / "results" / "peak" / "report" / "benchmarking.md"
        report.parent.mkdir(parents=True)
        throughput = "[OVERALL].Throughput(ops/sec)"
        # Run 1's two-pod round ran its pods for unequal times and also reports
        # no latency, so it is dropped from the latency series; run 2's two-pod
        # round was even.
        phases = _FALSE_PEAK_PHASES.replace(
            "| postgresql-1-1-2 | 1 | 2 | 3000 | 400 |",
            "| postgresql-1-1-2 | 1 | 2 | 3000 | 0 |",
        )
        pods = (
            [("postgresql-1-1-2", 2000.0, 1000.0), ("postgresql-1-1-2", 1000.0, 2000.0)]
            + _equal_pods("postgresql-1-1-3", 2000, 4, 4000.0)
            + _equal_pods("postgresql-1-2-2", 3000, 2, 2000.0)
            + _equal_pods("postgresql-1-2-3", 2000, 4, 4000.0)
        )
        report.write_text(phases + _per_connection(pods))

        result = self.workspace.assess_comparison_quality(str(report), _FALSE_PEAK_SPEC)

        characterization = result["result_characterization"]
        self.assertEqual(characterization["excluded_phases"], [])
        self.assertEqual(
            characterization["partially_excluded_phases"],
            {"postgresql-1-1-2": ["[READ].99thPercentileLatency(us)"]},
        )
        self.assertEqual(
            characterization["withheld_claims"],
            [{"factor": "concurrency", "context": {}, "metric": throughput}],
        )
        # The latency series still comes from the rounds that remain.
        self.assertEqual(
            [(claim["metric"], claim["shape"])
             for claim in characterization["ordered_sweeps"]],
            [("[READ].99thPercentileLatency(us)", "rises_throughout")],
        )
        self.assertIn("50%", agent_module._withheld_rate_notice(result))

    def test_a_round_that_measured_nothing_restricts_no_other_round(self) -> None:
        """A failed round is already dropped; being uncheckable adds no restriction."""
        report = self.root / "results" / "peak" / "report" / "benchmarking.md"
        report.parent.mkdir(parents=True)
        throughput = "[OVERALL].Throughput(ops/sec)"
        phases = _FALSE_PEAK_PHASES.replace(
            "| postgresql-1-1-2 | 1 | 2 | 3000 | 400 |",
            "| postgresql-1-1-2 | 1 | 2 | 0 | 0 |",
        )
        pods = (
            [("postgresql-1-1-2", 0.0, 2000.0)] * 2
            + _equal_pods("postgresql-1-1-3", 2000, 4, 4000.0)
            + _equal_pods("postgresql-1-2-2", 3000, 2, 2000.0)
            + _equal_pods("postgresql-1-2-3", 2000, 4, 4000.0)
        )
        report.write_text(phases + _per_connection(pods))

        result = self.workspace.assess_comparison_quality(str(report), _FALSE_PEAK_SPEC)

        characterization = result["result_characterization"]
        self.assertEqual(characterization["excluded_phases"], ["postgresql-1-1-2"])
        self.assertNotIn("withheld_claims", characterization)
        self.assertEqual(
            [(claim["shape"], claim["turning_level"])
             for claim in characterization["ordered_sweeps"]
             if claim["metric"] == throughput],
            [("reverses_beyond_level", 2.0)],
        )
        self.assertEqual(agent_module._withheld_rate_notice(result), "")

    def test_a_rate_discrepancy_is_reported_without_a_complete_comparison(self) -> None:
        """The qualification follows the aggregation check, not a curve that was built."""
        report = self.root / "results" / "peak" / "report" / "benchmarking.md"
        report.parent.mkdir(parents=True)
        # The four-client level never reached the report, so no curve forms.
        phases = "\n".join(
            line for line in _FALSE_PEAK_PHASES.splitlines()
            if not line.startswith(("| postgresql-1-1-3", "| postgresql-1-2-3"))
        ) + "\n\n"
        pods = [
            (f"postgresql-1-{run}-2", rate, duration)
            for run in (1, 2)
            for rate, duration in [(2000.0, 1000.0), (1000.0, 2000.0)]
        ]
        report.write_text(phases + _per_connection(pods))

        result = self.workspace.assess_comparison_quality(str(report), _FALSE_PEAK_SPEC)

        self.assertEqual(result["rate_aggregation"]["status"], "material_discrepancy")
        self.assertEqual(result["result_characterization"]["ordered_sweeps"], [])
        self.assertNotIn("withheld_claims", result["result_characterization"])
        self.assertIn("50%", agent_module._withheld_rate_notice(result))

    def test_rates_that_are_not_summed_across_pods_need_no_check(self) -> None:
        """Single-pod rounds and reports without a summed rate keep their claims."""
        report = self.root / "results" / "single" / "report" / "benchmarking.md"
        report.parent.mkdir(parents=True)
        pages = {
            "single pods": ("""\
discriminates: [cpu]
workload: {name: ycsb, rounds: [1]}
systems: [{name: PostgreSQL}]
resources:
  cpu:
    - {request: 2, limit: 2}
    - {request: 4, limit: 4}
  memory: {request: 4Gi, limit: 4Gi}
""", """\
#### Per Phase

| phase | experiment_run | pod_count | [OVERALL].Throughput(ops/sec) |
|:--|--:|--:|--:|
| postgresql-1-1-1 | 1 | 1 | 1000 |
| postgresql-1-2-1 | 2 | 1 | 1010 |
| postgresql-2-1-1 | 1 | 1 | 2000 |
| postgresql-2-2-1 | 2 | 1 | 2020 |
"""),
            "no summed rate": (_SPEC.replace("[system, concurrency]", "[concurrency]")
                               .replace("  - {name: PgDuckDB, profile: analytical-ssd}\n", ""), """\
#### Per Phase

| phase | experiment_run | pod_count | Throughput@Size |
|:--|--:|--:|--:|
| postgresql-1-1-1 | 1 | 1 | 1000 |
| postgresql-1-1-2 | 1 | 2 | 2000 |
| postgresql-1-2-1 | 2 | 1 | 1010 |
| postgresql-1-2-2 | 2 | 2 | 2020 |
"""),
        }
        for case, (specification, page) in pages.items():
            with self.subTest(case):
                report.write_text(page)

                result = self.workspace.assess_comparison_quality(
                    str(report), specification)

                self.assertEqual(result["rate_aggregation"]["status"], "not_applicable")
                self.assertNotIn("withheld_claims", result["result_characterization"])
                self.assertEqual(
                    [claim["shape"]
                     for claim in result["result_characterization"]["ordered_sweeps"]],
                    ["rises_throughout"],
                )

    def test_assessor_labels_each_configuration_with_its_hardware(self) -> None:
        """Coverage entries name the CPU and memory their configuration ran with."""
        report = self.root / "results" / "labels" / "report" / "benchmarking.md"
        report.parent.mkdir(parents=True)
        report.write_text("""\
#### Per Phase

| phase | experiment_run | client | pod_count | Geo Times [s] | Throughput |
|:--|--:|--:|--:|--:|--:|
| postgresql-1-1-1 | 1 | 1 | 1 | 0.29 | 100 |
| postgresql-2-1-1 | 1 | 1 | 1 | 0.56 | 200 |
""")
        specification = """\
discriminates: [cpu]
workload: {name: any-benchmarker, rounds: [1]}
systems: [{name: PostgreSQL}]
resources:
  cpu:
    - {request: 16, limit: 16}
    - {request: 8, limit: 8}
  memory: {request: 64Gi, limit: 64Gi}
"""

        systems = self.workspace.assess_comparison_quality(
            str(report), specification
        )["systems"]

        self.assertEqual(
            systems["postgresql-1"]["resources"], {"cpu": "16", "memory": "64Gi"}
        )
        self.assertEqual(
            systems["postgresql-2"]["resources"], {"cpu": "8", "memory": "64Gi"}
        )

    def test_assessor_leaves_hardware_unknown_without_a_specification(self) -> None:
        """With no archived specification the hardware is reported null, not guessed."""
        report = self.root / "results" / "unlabelled" / "report" / "benchmarking.md"
        report.parent.mkdir(parents=True)
        report.write_text("""\
#### Per Phase

| phase | experiment_run | client | pod_count | Geo Times [s] | Throughput |
|:--|--:|--:|--:|--:|--:|
| postgresql-1-1-1 | 1 | 1 | 1 | 0.29 | 100 |
| postgresql-2-1-1 | 1 | 1 | 1 | 0.56 | 200 |
""")

        systems = self.workspace.assess_comparison_quality(str(report))["systems"]

        self.assertIsNone(systems["postgresql-1"]["resources"])
        self.assertIsNone(systems["postgresql-2"]["resources"])

    def test_assessor_scopes_monitoring_failure_without_tainting_performance(self) -> None:
        """A missing monitoring sample names its phase and leaves throughput usable."""
        result_directory = self.root / "results" / "scope"
        report_directory = result_directory / "report"
        report_directory.mkdir(parents=True)
        benchmarking = report_directory / "benchmarking.md"
        benchmarking.write_text("""\
#### Per Phase

| phase | experiment_run | pod_count | Throughput |
|:--|--:|--:|--:|
| postgresql-1-1-1 | 1 | 1 | 100 |
| postgresql-1-2-1 | 2 | 1 | 110 |
""")
        (report_directory / "index.md").write_text("""\
### Tests

| status | label |
|:--|:--|
| failed | Benchmarking phase: SUT deployment contains 0 or NaN in CPU [CPUs] |
""")
        (report_directory / "monitoring.md").write_text("""\
### Benchmarking phase: SUT deployment

| | CPU [CPUs] |
|:--|--:|
| postgresql-1-1-1 | 2.5 |
| postgresql-1-2-1 | 0.0 |
""")
        specification = """\
discriminates: [concurrency]
workload: {name: any-benchmarker, rounds: [1, 2]}
systems: [{name: PostgreSQL}]
resources:
  cpu: {request: 2, limit: 2}
  memory: {request: 4Gi, limit: 4Gi}
"""

        scope = self.workspace.assess_comparison_quality(
            str(benchmarking), specification
        )["validity_scope"]

        self.assertEqual(scope["affected_phases"], ["postgresql-1-2-1"])
        self.assertEqual(scope["affected_phase_count"], 1)
        self.assertEqual(scope["benchmark_phase_count"], 2)
        self.assertFalse(scope["performance_metrics_affected"])

    def test_validation_estimates_the_declared_timeout_budget(self) -> None:
        self.workspace.write_file(self.path, _SPEC)

        estimate = self.workspace.validate(self.path)["estimate"]

        self.assertEqual(estimate["runs"], 12)
        self.assertEqual(estimate["query_timeout_budget_min"], 360.0)
        self.assertEqual(estimate["declared_timeout_budget_min"], 360.0)
        self.assertIn("not a runtime prediction", estimate["basis"])

    def test_file_reads_have_a_cumulative_context_limit(self) -> None:
        allowance = tools_module._READ_CONTEXT_CHARACTER_LIMIT
        chunk = tools_module._READ_CHARACTER_LIMIT
        whole_reads, remainder = divmod(allowance, chunk)
        paths = []
        for number in range(whole_reads + 2):
            path = self.root / "results" / f"big{number}.log"
            path.write_text("x" * (chunk * 2))
            paths.append(str(path))
        for path in paths[:whole_reads]:
            self.assertIn("text", self.workspace.read_file(path))
        last = self.workspace.read_file(paths[whole_reads])
        self.assertEqual(last["returned_characters"], remainder)
        self.assertEqual(self.workspace.read_file(paths[-1])["kind"], "read_budget_exhausted")

    def test_a_fresh_model_context_resets_only_the_read_allowance(self) -> None:
        allowance = tools_module._READ_CONTEXT_CHARACTER_LIMIT
        chunk = tools_module._READ_CHARACTER_LIMIT
        path = self.root / "results" / "big.log"
        path.write_text("x" * (chunk * 2))
        for _ in range(allowance // chunk):
            self.workspace.read_file(str(path))
        self.workspace.reset_read_context()
        result = self.workspace.read_file(str(path))
        self.assertEqual(result["returned_characters"], chunk)
        self.assertEqual(
            result["context_characters_remaining"], allowance - chunk)

    def test_yaml_does_not_accept_markdown_sections(self) -> None:
        self.workspace.write_file(self.path, "# Comment\nvalue: true\n")
        result = self.workspace.read_file(self.path, "# Comment")
        self.assertEqual(result["kind"], "section_not_markdown")

    def test_authoritative_files_are_whole_or_error(self) -> None:
        catalog = self.root / "contracts" / "contract_catalog.yml"
        catalog.write_text(
            catalog.read_text(encoding="utf-8") + "\n# growth\n" + "x" * 500,
            encoding="utf-8",
        )
        result = self.workspace.read_file("contracts/contract_catalog.yml")
        self.assertEqual(len(result["text"]), len(catalog.read_text(encoding="utf-8")))
        self.assertNotIn("truncated", result)

        catalog.write_text("x" * 57_000)
        result = self.workspace.read_file("contracts/contract_catalog.yml")
        self.assertEqual(result["kind"], "authoritative_file_too_large")
        self.assertNotIn("text", result)

    def test_large_authoritative_markdown_allows_section_reads(self) -> None:
        handbook = self.root / "handbook.md"
        handbook.write_text(
            "# Handbook\n\n## Navigation\nstart here\n\n## Filler\n" + "x" * 60_000 + "\n"
        )
        self.workspace._readable_files.add(str(handbook))
        result = self.workspace.read_file("handbook.md", "## Navigation")
        self.assertNotIn("error", result)
        self.assertIn("start here", result["text"])

        result = self.workspace.read_file("handbook.md", "## Filler")
        self.assertNotIn("error", result)
        self.assertIn("next_offset", result)

    def test_an_unchanged_repeat_read_is_not_charged_again(self) -> None:
        first = self.workspace.read_file("contracts/contract_catalog.yml")
        repeat = self.workspace.read_file("contracts/contract_catalog.yml")
        self.assertNotIn("text", repeat)
        self.assertIn("unchanged", repeat)
        self.assertEqual(
            repeat["context_characters_remaining"], first["context_characters_remaining"])

        self.workspace.write_file(self.path, "first: 1\n")
        self.workspace.read_file(self.path)
        self.workspace.write_file(self.path, "second: 2\n")
        self.assertEqual(self.workspace.read_file(self.path)["text"], "second: 2\n")

        self.workspace.reset_read_context()
        self.assertIn("text", self.workspace.read_file("contracts/contract_catalog.yml"))

    def test_peek_text_leaves_the_read_budget_untouched(self) -> None:
        self.workspace.write_file(self.path, "first: 1\n")
        self.assertEqual(self.workspace.peek_text(self.path), "first: 1\n")
        self.assertIn("text", self.workspace.read_file(self.path))
        self.assertEqual(self.workspace._returned_read_characters, len("first: 1\n"))

    def test_read_budget_scales_with_the_prompt_room(self) -> None:
        budget = tools_module.read_budget_for_window
        self.assertEqual(budget(None, 16_384), 110_000)
        self.assertEqual(budget(131_072, 16_384), int(114_688 * 0.6 * 3.5))
        self.assertEqual(budget(131_072, 65_536), int(65_536 * 0.6 * 3.5))
        self.assertEqual(budget(32_768, 65_536), 0)

        self.workspace.set_read_budget(10)
        result = self.workspace.read_file("contracts/contract_catalog.yml")
        self.assertEqual(result["kind"], "read_budget_too_small")

    def _other_run(self) -> Workspace:
        """Return a second workspace sharing this one's inbox, as a parallel run would."""
        return Workspace(
            root=str(self.root), inbox="inbox",
            catalog_path="contracts/contract_catalog.yml",
            environment_path="environment.yml",
            results_root=str(self.root / "results"), run_directory=self.run,
        )

    def test_own_draft_is_rewritten_in_place(self) -> None:
        self.workspace.write_file(self.path, "first: 1\n")
        result = self.workspace.write_file(self.path, "second: 2\n")
        self.assertEqual(result["written"], self.path)
        self.assertNotIn("note", result)
        self.assertEqual((self.root / self.path).read_text(), "second: 2\n")

    def test_name_held_by_another_run_gets_a_counter(self) -> None:
        self.workspace.write_file(self.path, "mine: 1\n")
        other = self._other_run()
        result = other.write_file(self.path, "theirs: 1\n")
        self.assertEqual(result["written"], "inbox/followup_01.yml")
        self.assertIn("inbox/followup_01.yml", result["note"])
        self.assertEqual((self.root / self.path).read_text(), "mine: 1\n")
        # The numbered draft is now that run's own and is rewritten in place.
        again = other.write_file("inbox/followup_01.yml", "theirs: 2\n")
        self.assertEqual(again["written"], "inbox/followup_01.yml")

    def test_counter_continues_instead_of_stacking(self) -> None:
        self.workspace.write_file(self.path, "a: 1\n")
        self._other_run().write_file(self.path, "b: 1\n")
        # A third run asking for the numbered name continues the sequence.
        result = self._other_run().write_file("inbox/followup_01.yml", "c: 1\n")
        self.assertEqual(result["written"], "inbox/followup_02.yml")

    def test_a_name_that_merely_ends_in_digits_keeps_them(self) -> None:
        path = "inbox/tpch_sf_10.yml"
        self.workspace.write_file(path, "a: 1\n")
        result = self._other_run().write_file(path, "b: 1\n")
        self.assertEqual(result["written"], "inbox/tpch_sf_10_01.yml")

    def test_invalid_shapes_return_verdicts(self) -> None:
        self.workspace.write_file(self.path, "hello\n")
        self.assertFalse(self.workspace.validate(self.path)["valid"])
        self.workspace.write_file(self.path, _SPEC + "invented: true\n")
        result = self.workspace.validate(self.path)
        self.assertFalse(result["valid"])
        self.assertEqual(result["errors"][0]["kind"], "unknown_field")
        self.assertIn("'invented'", result["errors"][0]["message"])

    def test_catalog_engine_description_is_not_an_experiment_option(self) -> None:
        self.workspace.write_file(self.path, _SPEC)
        self.assertTrue(self.workspace.validate(self.path)["valid"])
        with_engine = _SPEC.replace(
            "{name: PgDuckDB, profile: analytical-ssd}",
            "{name: PgDuckDB, profile: analytical-ssd, engine: {execution: vectorized}}",
        )
        self.workspace.write_file(self.path, with_engine)
        result = self.workspace.validate(self.path)
        self.assertFalse(result["valid"])
        self.assertEqual(result["errors"][0]["kind"], "unknown_field")
        self.assertIn("'engine'", result["errors"][0]["message"])

    def test_resource_sweep_must_be_declared_as_a_factor(self) -> None:
        sweep = _SPEC.replace(
            "memory: {request: 8Gi, limit: 8Gi}",
            "memory:\n    - {request: 4Gi, limit: 4Gi}\n    - {request: 8Gi, limit: 8Gi}",
        )
        self.workspace.write_file(self.path, sweep)
        self.assertFalse(self.workspace.validate(self.path)["valid"])
        sweep = sweep.replace("[system, concurrency]", "[system, concurrency, memory]")
        self.workspace.write_file(self.path, sweep)
        result = self.workspace.validate(self.path)
        self.assertTrue(result["valid"])
        self.assertEqual(result["estimate"]["runs"], 24)

    def _both_resources_swept(self, cpus: list[str], memories: list[str]) -> str:
        """Build a spec sweeping cpu and memory, both declared as factors."""
        def cells(field: str, values: list[str]) -> str:
            entries = "".join(
                f"\n    - {{request: {value}, limit: {value}}}" for value in values
            )
            return f"{field}:{entries}"

        return (
            _SPEC
            .replace("[system, concurrency]", "[system, concurrency, cpu, memory]")
            .replace("cpu: {request: 4, limit: 4}", cells("cpu", cpus))
            .replace("memory: {request: 8Gi, limit: 8Gi}", cells("memory", memories))
        )

    def test_resources_swept_in_lockstep_cannot_attribute_either_factor(self) -> None:
        """Paired cpu and memory lists resolve to machines no contrast separates."""
        self.workspace.write_file(
            self.path, self._both_resources_swept(["2", "4"], ["4Gi", "8Gi"])
        )

        result = self.workspace.validate(self.path)

        self.assertFalse(result["valid"])
        message = result["errors"][0]["message"]
        self.assertEqual(result["errors"][0]["stage"], validation.METHODOLOGY_STAGE)
        self.assertEqual(result["errors"][0]["kind"], "factors_confounded")
        self.assertIn("cpu or memory", message)
        # The resolved machines are shown, because an author who believes the
        # two lists cross has no other way to see that they pair.
        self.assertIn("cpu=2, memory=4Gi", message)
        self.assertIn("cpu=4, memory=8Gi", message)
        self.assertEqual(
            result["estimate"]["configurations"],
            ["cpu=2, memory=4Gi", "cpu=4, memory=8Gi"],
        )

    def test_a_cross_written_out_in_full_is_attributable(self) -> None:
        """Repeating entries so every combination appears restores the contrast."""
        self.workspace.write_file(
            self.path,
            self._both_resources_swept(
                ["2", "4", "2", "4"], ["4Gi", "4Gi", "8Gi", "8Gi"]
            ),
        )

        result = self.workspace.validate(self.path)

        self.assertTrue(result["valid"], result["errors"])
        self.assertEqual(
            result["estimate"]["configurations"],
            ["cpu=2, memory=4Gi", "cpu=4, memory=4Gi",
             "cpu=2, memory=8Gi", "cpu=4, memory=8Gi"],
        )

    def _storage_swept(self, storage_classes: str, declared: str = "storage_class",
                       extra: str = "") -> str:
        """Build a spec sweeping the storage class, without the profile that restricts it."""
        return (
            _SPEC
            .replace(", profile: analytical-ssd}", "}")
            .replace("[system, concurrency]", f"[system, concurrency, {declared}]")
            .replace("  storage: {size: 10Gi}",
                     f"  storage: {{size: 10Gi{extra}}}\n  storage_class: {storage_classes}")
            + "placement: {sut: node-1}\n"
        )

    def _storage_environment(self) -> None:
        """Describe a cluster with node-1 and the two usable network storage classes."""
        (self.root / "environment.yml").write_text(
            _ENVIRONMENT + "nodes:\n- {name: node-1, allocatable: {cpu: '64', memory: 128Gi}}\n"
            "storage_classes:\n- {name: cephcsi, usable: true}\n- {name: shared, usable: true}\n"
            "- {name: cephxfs, usable: false}\n")

    def test_sweep_lists_of_unequal_length_are_refused_not_crashed(self) -> None:
        """Four cpu levels beside two storage classes pair with nothing: refuse them.

        Copy 4 of the pg_duckdb cohort wrote this, and the verdict's own
        configuration listing raised, which ended the design phase.
        """
        self._storage_environment()
        self.workspace.write_file(
            self.path,
            self._storage_swept("[cephcsi, null]")
            .replace("  cpu: {request: 4, limit: 4}",
                     "  cpu: [{request: 2, limit: 2}, {request: 4, limit: 4},"
                     " {request: 8, limit: 8}, {request: 16, limit: 16}]")
            .replace("[system, concurrency, storage_class]",
                     "[system, concurrency, cpu, storage_class]"),
        )

        result = self.workspace.validate(self.path)

        self.assertFalse(result["valid"])
        self.assertIn("must share one length", result["errors"][0]["message"])
        self.assertEqual(result["estimate"]["configurations"], [])

    def test_a_storage_sweep_resolves_one_configuration_per_backend(self) -> None:
        """A storage list is a resource sweep like cpu and memory."""
        self._storage_environment()
        self.workspace.write_file(self.path, self._storage_swept("[cephcsi, shared, null]"))

        result = self.workspace.validate(self.path)

        self.assertTrue(result["valid"], result["errors"])
        self.assertEqual(
            result["estimate"]["configurations"],
            ["cpu=4, memory=8Gi, storage_class=cephcsi",
             "cpu=4, memory=8Gi, storage_class=shared",
             "cpu=4, memory=8Gi, storage_class=ephemeral"],
        )
        # 2 systems x 3 backends x 2 rounds x 3 repetitions
        self.assertEqual(result["estimate"]["runs"], 36)
        self.assertNotIn("storage_placement",
                         [warning["kind"] for warning in result.get("warnings", [])])

    def test_a_storage_sweep_must_be_declared(self) -> None:
        self.workspace.write_file(
            self.path,
            self._storage_swept("[cephcsi, shared]").replace(
                "[system, concurrency, storage_class]", "[system, concurrency]"),
        )

        result = self.workspace.validate(self.path)

        self.assertFalse(result["valid"])
        self.assertIn("they differ on ['storage_class']", result["errors"][0]["message"])

    def test_a_repeated_storage_class_is_not_a_factor(self) -> None:
        """A list naming one backend only broadcasts it."""
        self.workspace.write_file(self.path, self._storage_swept("[cephcsi, cephcsi]"))

        result = self.workspace.validate(self.path)

        self.assertFalse(result["valid"])
        self.assertIn("they differ on ['storage_class']", result["errors"][0]["message"])

    def test_storage_swept_in_lockstep_with_memory_cannot_be_attributed(self) -> None:
        spec_text = (
            self._storage_swept("[cephcsi, shared]", "memory, storage_class")
            .replace("memory: {request: 8Gi, limit: 8Gi}",
                     "memory:\n    - {request: 4Gi, limit: 4Gi}\n    - {request: 8Gi, limit: 8Gi}")
        )
        self.workspace.write_file(self.path, spec_text)

        result = self.workspace.validate(self.path)

        self.assertFalse(result["valid"])
        message = result["errors"][0]["message"]
        self.assertEqual(result["errors"][0]["kind"], "factors_confounded")
        self.assertIn("memory or storage_class", message)
        self.assertIn("storage_class=cephcsi", message)

    def test_a_storage_factor_refuses_reused_volumes(self) -> None:
        self.workspace.write_file(
            self.path, self._storage_swept("[cephcsi, shared]", extra=", remove_existing: false"))

        result = self.workspace.validate(self.path)

        self.assertFalse(result["valid"])
        self.assertEqual(result["errors"][0]["kind"], "reused_storage")

    def test_an_unpinned_storage_sweep_is_warned_about(self) -> None:
        self._storage_environment()
        self.workspace.write_file(
            self.path,
            self._storage_swept("[cephcsi, shared]").replace("placement: {sut: node-1}\n", ""),
        )

        result = self.workspace.validate(self.path)

        self.assertTrue(result["valid"], result["errors"])
        self.assertEqual(result["warnings"][0]["kind"], "storage_placement")

    def _resource_swept(self, resource: str, systems: str | None = None) -> str:
        """Build a spec sweeping ``cpu`` or ``memory`` over two levels."""
        cells = {
            "cpu": ("cpu: {request: 4, limit: 4}",
                    "cpu:\n    - {request: 4, limit: 4}\n    - {request: 8, limit: 8}"),
            "memory": ("memory: {request: 8Gi, limit: 8Gi}",
                       "memory:\n    - {request: 8Gi, limit: 8Gi}\n    - {request: 16Gi, limit: 16Gi}"),
        }
        text = (_SPEC.replace(*cells[resource])
                .replace("[system, concurrency]", f"[system, concurrency, {resource}]"))
        if systems is not None:
            text = text.replace("  - {name: PostgreSQL, profile: analytical-ssd}\n"
                                "  - {name: PgDuckDB, profile: analytical-ssd}\n", systems)
        return text

    def _scaling_warnings(self, spec_text: str) -> list[dict[str, str]]:
        """Validate a spec and return its resource-scaling warnings."""
        self.workspace.write_file(self.path, spec_text)
        result = self.workspace.validate(self.path)
        self.assertTrue(result["valid"], result["errors"])
        return [warning for warning in result.get("warnings", [])
                if warning["kind"] == "resource_scaling_parity"]

    def test_a_cpu_sweep_reaching_one_system_s_knobs_only_is_warned_about(self) -> None:
        """duckdb.threads follows cpu_limit, PostgreSQL without a profile keeps its defaults."""
        warnings = self._scaling_warnings(self._resource_swept(
            "cpu",
            "  - {name: PostgreSQL}\n"
            "  - {name: PgDuckDB, profile: analytical-ssd}\n"))

        self.assertEqual(len(warnings), 1)
        message = warnings[0]["message"]
        self.assertIn("cpu varies across configurations (4, 8)", message)
        self.assertIn("duckdb.threads follow cpu_limit", message)
        self.assertIn("PostgreSQL: max_worker_processes 16", message)
        self.assertIn("M2.4", message)

    def _use_draft_catalog(self) -> None:
        """Validate against the draft catalog, which derives analytical-ssd from cores and clients."""
        shutil.copyfile(Path("contracts") / "contract_catalog_draft.yml",
                        self.root / "contracts" / "contract_catalog.yml")

    def test_a_cpu_sweep_of_the_shared_profile_is_not_warned_about(self) -> None:
        """analytical-ssd derives every system's cpu-bounding knobs from cpu_limit."""
        self.assertEqual(self._scaling_warnings(self._resource_swept("cpu")), [])

    def test_an_override_is_named_as_the_source_of_a_fixed_knob(self) -> None:
        warnings = self._scaling_warnings(self._resource_swept(
            "cpu",
            "  - {name: PostgreSQL, profile: analytical-ssd, override: {max_parallel_workers: 2}}\n"
            "  - {name: PgDuckDB, profile: analytical-ssd}\n"))

        self.assertIn("max_parallel_workers 2 (override)", warnings[0]["message"])

    def test_a_memory_sweep_derived_in_every_system_is_not_warned_about(self) -> None:
        """shared_buffers and work_mem follow memory_limit in both systems."""
        self.assertEqual(self._scaling_warnings(self._resource_swept("memory")), [])

    def _budget_result(self, spec_text: str) -> dict[str, Any]:
        """Validate a spec and return the verdict."""
        self.workspace.write_file(self.path, spec_text)
        result = self.workspace.validate(self.path)
        self.assertTrue(result["valid"], result["errors"])
        return result

    def test_every_system_s_worst_case_memory_fills_the_limit(self) -> None:
        """analytical-ssd splits the 5.5Gi past shared_buffers equally.

        S = 2 clients, cpu 4, W = min(2 * 3, 4, 6) = 4: PostgreSQL's 6
        shares are 5.5 / 6 GiB each, work_mem a quarter of one (H = 2 at 2x);
        PgDuckDB charges the costlier engine, its DuckDB instances get
        5.5 / 2 GiB each, so both reach the limit.
        """
        result = self._budget_result(_SPEC)

        self.assertEqual(result["estimate"]["memory_worst_case"], [
            "PostgreSQL cpu=4, memory=8Gi: 8 GiB of 8 GiB",
            "PgDuckDB cpu=4, memory=8Gi: 8 GiB of 8 GiB",
        ])
        self.assertNotIn("memory_budget", [w["kind"] for w in result.get("warnings", [])])

    def test_a_budget_within_the_limit_is_not_warned_about(self) -> None:
        """One client, cpu 4: work_mem 5.5 / 20 GiB, W = min(1 * 3, 4, 6) = 3,
        PostgreSQL 2.5 + 4 * 2 * 0.275 * 2 = 6.9 GiB, PgDuckDB
        2.5 + max(4.4, 1 * duckdb.max_memory 5.5) = 8 GiB."""
        result = self._budget_result(
            _SPEC.replace("rounds: [1, 2]", "rounds: [1]")
            .replace("[system, concurrency]", "[system]"))

        self.assertNotIn("memory_budget", [w["kind"] for w in result.get("warnings", [])])
        self.assertEqual(len(result["estimate"]["memory_worst_case"]), 2)

    def test_an_override_enters_the_budget(self) -> None:
        """duckdb.max_memory 8GB: PgDuckDB 2.5 + max((4 + 2) * 2 * 0.229 * 2, 2 * 8) = 18.5 GiB."""
        result = self._budget_result(_SPEC.replace(
            "  - {name: PgDuckDB, profile: analytical-ssd}",
            "  - {name: PgDuckDB, profile: analytical-ssd, override: {duckdb.max_memory: 8GB}}"))

        self.assertIn("PgDuckDB cpu=4, memory=8Gi: 18.5 GiB of 8 GiB",
                      result["estimate"]["memory_worst_case"])
        warning = next(w for w in result["warnings"] if w["kind"] == "memory_budget")
        self.assertIn("PgDuckDB cpu=4, memory=8Gi", warning["message"])
        self.assertIn("M2.4", warning["message"])

    def test_a_budget_formula_allows_only_arithmetic_min_and_max(self) -> None:
        names = {"a": 2.0, "duckdb.max_memory": 3.0}
        self.assertEqual(validation._evaluate_budget("max(a, duckdb.max_memory) * 2", names), 6.0)
        self.assertEqual(validation._evaluate_budget("min(a, 5) - a / 2", names), 1.0)
        for formula in ("__import__('os')", "a ** 2", "b + 1", "abs(a)"):
            with self.assertRaises(ValueError, msg=formula):
                validation._evaluate_budget(formula, names)

    def test_the_verdict_lists_settings_that_differ_with_their_source(self) -> None:
        result = self._budget_result(_SPEC.replace(
            "  - {name: PostgreSQL, profile: analytical-ssd}",
            "  - {name: PostgreSQL, profile: analytical-ssd, override: {work_mem: 512MB}}"))

        rows = {row["setting"]: row for row in result["tuning_differences"]}
        self.assertEqual(rows["work_mem"]["PostgreSQL"], "512MB (override)")
        self.assertTrue(rows["work_mem"]["PgDuckDB"].endswith(
            "(derive: 0.6875 * memory_limit / (4 * (clients + max_cpu_limit)))"))
        self.assertEqual(rows["duckdb.threads"], {
            "setting": "duckdb.threads", "PostgreSQL": "—", "PgDuckDB": "4 (derive: cpu_limit)"})
        # Equal in both systems, and fixed knobs are no setting.
        self.assertNotIn("shared_buffers", rows)
        self.assertNotIn("shared_preload_libraries", rows)

    def test_a_sweep_shows_one_value_per_configuration(self) -> None:
        result = self._budget_result(self._resource_swept("cpu"))

        rows = {row["setting"]: row for row in result["tuning_differences"]}
        self.assertEqual(rows["duckdb.threads"]["PgDuckDB"], "4 / 8 (derive: cpu_limit)")
        self.assertEqual(rows["duckdb_force_execution"]["PgDuckDB"], "false (default)")

    def test_a_single_system_lists_no_tuning_differences(self) -> None:
        self.workspace.write_file(self.path, _YCSB_SPEC)
        self.assertNotIn("tuning_differences", self.workspace.validate(self.path))

    def test_a_fixed_resource_or_a_single_system_is_not_warned_about(self) -> None:
        self.assertEqual(self._scaling_warnings(_SPEC), [])
        single = self._resource_swept(
            "cpu", "  - {name: PgDuckDB, profile: analytical-ssd}\n"
        ).replace("[system, concurrency, cpu]", "[concurrency, cpu]")
        self.assertEqual(self._scaling_warnings(single), [])

    def test_every_swept_storage_class_must_be_usable(self) -> None:
        self._storage_environment()
        self.workspace.write_file(self.path, self._storage_swept("[cephcsi, cephxfs]"))

        result = self.workspace.validate(self.path)

        self.assertFalse(result["valid"])
        self.assertEqual(result["errors"][0]["kind"], "storage_class_unusable")
        self.assertIn("'cephxfs'", result["errors"][0]["message"])

    def test_characterization_ranks_storage_backends(self) -> None:
        """Backends have no order, so they are ranked like systems, never fitted to a curve."""
        report = self.root / "results" / "storage" / "report" / "benchmarking.md"
        report.parent.mkdir(parents=True)
        report.write_text("""\
#### Per Phase

| phase | experiment_run | pod_count | Throughput@Size |
|:--|--:|--:|--:|
| postgresql-1-1-1 | 1 | 1 | 100 |
| postgresql-1-2-1 | 2 | 1 | 110 |
| postgresql-2-1-1 | 1 | 1 | 300 |
| postgresql-2-2-1 | 2 | 1 | 320 |
| postgresql-3-1-1 | 1 | 1 | 200 |
| postgresql-3-2-1 | 2 | 1 | 210 |
""")
        specification = """\
discriminates: [storage_class]
workload: {name: tpch, rounds: [1]}
systems: [{name: PostgreSQL}]
resources:
  cpu: {request: 2, limit: 2}
  memory: {request: 4Gi, limit: 4Gi}
  storage_class: [cephcsi, null, shared]
"""

        result = self.workspace.assess_comparison_quality(
            str(report), specification
        )["result_characterization"]

        self.assertEqual(result["unsupported_factors"], [])
        self.assertEqual(result["ordered_sweeps"], [])
        [claim] = result["categorical_comparisons"]
        self.assertEqual(claim["factor"], "storage_class")
        self.assertEqual(claim["ranking"], ["ephemeral", "shared", "cephcsi"])

    def test_cpu_only_sweep_has_distinct_resource_cell_identities(self) -> None:
        """Every CPU treatment must address a different runtime configuration."""
        experiment = yaml.safe_load(_SPEC)
        experiment["discriminates"].append("cpu")
        experiment["resources"]["cpu"] = [
            {"request": cpu, "limit": cpu} for cpu in (8, 16, 32)
        ]

        catalog = submit_adapter.catalog_spec.load_catalog(self.workspace.catalog_path)
        argv = submit_adapter.catalog_spec.build_argv(catalog, experiment)
        scoped_configurations = {
            argument.split("@", 1)[1].split(".container", 1)[0]
            for argument in argv
            if argument.startswith("deployment[") and "@" in argument
        }

        self.assertEqual(scoped_configurations, {
            f"{system}-{cell}"
            for system in ("PostgreSQL", "PgDuckDB")
            for cell in (1, 2, 3)
        })

    def test_loading_timeout_is_validated_and_translated(self) -> None:
        """The agent contract must expose Bexhoma's load-only deadline."""
        experiment = yaml.safe_load(_SPEC)
        catalog = submit_adapter.catalog_spec.load_catalog(self.workspace.catalog_path)
        self.assertNotIn(
            "--loading-timeout",
            submit_adapter.catalog_spec.build_argv(catalog, experiment),
        )
        experiment["loading"] = {"timeout_minutes": 15}
        self.workspace.write_file(self.path, yaml.safe_dump(experiment))

        verdict = self.workspace.validate(self.path)
        argv = submit_adapter.catalog_spec.build_argv(catalog, experiment)

        self.assertTrue(verdict["valid"])
        self.assertEqual(argv[argv.index("--loading-timeout") + 1], "15")

        experiment["loading"]["timeout_minutes"] = 0
        self.workspace.write_file(self.path, yaml.safe_dump(experiment))
        invalid = self.workspace.validate(self.path)
        self.assertFalse(invalid["valid"])
        self.assertEqual(invalid["errors"][0]["kind"], "below_minimum")

    def test_benchmarker_peak_limits_must_fit_its_pinned_node(self) -> None:
        """Concurrent benchmarker Pods must not hide an unsafe memory peak."""
        experiment = yaml.safe_load(_SPEC)
        experiment["placement"] = {
            "sut": "database-node",
            "benchmarking": "benchmark-node",
        }
        environment = {
            "nodes": [
                {
                    "name": "database-node",
                    "allocatable": {"cpu": 64, "memory": "64Gi"},
                    "free": {"cpu": 64, "memory": "64Gi"},
                },
                {
                    "name": "benchmark-node",
                    "allocatable": {"cpu": 128, "memory": "48Gi"},
                    "free": {"cpu": 128, "memory": "48Gi"},
                },
            ],
        }
        (self.root / "environment.yml").write_text(yaml.safe_dump(environment))
        self.workspace.write_file(self.path, yaml.safe_dump(experiment))

        fitting = self.workspace.validate(self.path)

        self.assertTrue(fitting["valid"])

        experiment["workload"]["rounds"] = [1, 2, 4]
        self.workspace.write_file(self.path, yaml.safe_dump(experiment))
        oversized = self.workspace.validate(self.path)

        self.assertFalse(oversized["valid"])
        self.assertEqual(oversized["errors"][0]["stage"], "environment")
        self.assertIn("4 benchmarker pod(s)", oversized["errors"][0]["message"])
        self.assertIn("64Gi", oversized["errors"][0]["message"])

    @unittest.skip("free-capacity pin check is disabled in validation.py")
    def test_a_pin_is_refused_when_the_node_has_no_free_capacity_recorded(self) -> None:
        """A descriptor that cannot see free capacity must not license a pin."""
        experiment = yaml.safe_load(_SPEC)
        experiment["placement"] = {"sut": "database-node"}
        environment = {
            "nodes": [
                {
                    "name": "database-node",
                    "allocatable": {"cpu": 64, "memory": "64Gi"},
                    "free": {},
                },
            ],
        }
        (self.root / "environment.yml").write_text(yaml.safe_dump(environment))
        self.workspace.write_file(self.path, yaml.safe_dump(experiment))

        blind = self.workspace.validate(self.path)

        self.assertFalse(blind["valid"])
        self.assertEqual(blind["errors"][0]["stage"], "environment")
        self.assertIn("placement.sut='database-node'", blind["errors"][0]["message"])
        self.assertEqual(blind["errors"][0]["kind"], "pin_without_free_capacity")

        # The same design without the pin is the way out the error points to.
        del experiment["placement"]
        self.workspace.write_file(self.path, yaml.safe_dump(experiment))
        self.assertTrue(self.workspace.validate(self.path)["valid"])

    def test_a_pin_is_accepted_once_free_capacity_is_known(self) -> None:
        """Known free capacity is what makes a pin checkable at all."""
        experiment = yaml.safe_load(_SPEC)
        experiment["placement"] = {"sut": "database-node"}
        environment = {
            "nodes": [
                {
                    "name": "database-node",
                    "allocatable": {"cpu": 64, "memory": "64Gi"},
                    "free": {"cpu": 32, "memory": "32Gi"},
                },
            ],
        }
        (self.root / "environment.yml").write_text(yaml.safe_dump(environment))
        self.workspace.write_file(self.path, yaml.safe_dump(experiment))

        self.assertTrue(self.workspace.validate(self.path)["valid"])

    def test_co_located_sut_limits_are_added_to_benchmarker_limits(self) -> None:
        """A shared node must fit resident databases as well as benchmarkers."""
        experiment = yaml.safe_load(_SPEC)
        experiment["placement"] = {
            "sut": "shared-node",
            "benchmarking": "benchmark-node",
        }
        environment = {
            "nodes": [
                {
                    "name": "shared-node",
                    "allocatable": {"cpu": 128, "memory": "64Gi"},
                    "free": {"cpu": 128, "memory": "64Gi"},
                },
                {
                    "name": "benchmark-node",
                    "allocatable": {"cpu": 128, "memory": "36Gi"},
                    "free": {"cpu": 128, "memory": "36Gi"},
                },
            ],
        }
        (self.root / "environment.yml").write_text(yaml.safe_dump(environment))
        self.workspace.write_file(self.path, yaml.safe_dump(experiment))
        self.assertTrue(self.workspace.validate(self.path)["valid"])

        experiment["placement"]["sut"] = "benchmark-node"
        self.workspace.write_file(self.path, yaml.safe_dump(experiment))
        co_located = self.workspace.validate(self.path)

        self.assertFalse(co_located["valid"])
        message = co_located["errors"][0]["message"]
        self.assertIn("one active SUT pod and 2 benchmarker pod(s)", message)
        self.assertIn("40Gi", message)

    def test_submit_requires_environment_checked_validation(self) -> None:
        """Catalog-only validation is useful for dry runs but cannot reach Kubernetes."""
        unchecked = Workspace(
            root=str(self.root), inbox="unchecked-inbox",
            catalog_path="contracts/contract_catalog.yml",
            results_root=str(self.root / "results"), run_directory=self.run,
        )
        path = "unchecked-inbox/experiment.yml"
        unchecked.write_file(path, _SPEC)

        verdict = unchecked.validate(path)
        result = unchecked.call("submit", {"path": path})

        self.assertTrue(verdict["valid"])
        self.assertFalse(verdict["environment_checked"])
        self.assertEqual(result["kind"], "not_validated")

    def test_inbox_and_status_may_live_outside_the_repository_root(self) -> None:
        """The harness points both at the result folder; nothing should need root."""
        elsewhere = self.root / "elsewhere"
        inbox = elsewhere / "inbox"
        status = elsewhere / "status"
        relocated = Workspace(
            root=str(self.root), inbox=str(inbox),
            catalog_path="contracts/contract_catalog.yml",
            environment_path="environment.yml",
            results_root=str(self.root / "results"), status_dir=str(status),
            run_directory=self.run,
        )
        path = "inbox/relocated.yml"
        relocated.write_file(path, _SPEC)
        self.assertTrue(relocated.validate(path)["valid"])

        def launch(argv, **_kwargs):
            code = argv[argv.index("--experiment-code") + 1]
            (self.root / "results" / code).mkdir()
            return _Process()

        with mock.patch("agent.harness.tools.subprocess.Popen", side_effect=launch):
            submitted = relocated.call("submit", {"path": path})

        self.assertTrue((inbox / "relocated.yml").is_file())
        self.assertTrue((status / f"{submitted['code']}.json").is_file())
        # Draft and status land only under the given (non-root) directories --
        # not written a level up, and not defaulted back under self.root.
        self.assertFalse((elsewhere / "relocated.yml").exists())
        self.assertFalse((self.root / f"{submitted['code']}.json").exists())

    def test_repeated_system_treatments_are_rejected_before_runtime_collapse(self) -> None:
        """One experiment cannot encode two knob variants with the same DBMS name."""
        repeated = yaml.safe_load(_SPEC)
        repeated["systems"] = [
            {
                "name": "PgDuckDB",
                "profile": "analytical-ssd",
                "override": {"duckdb_force_execution": True},
            },
            {
                "name": "PgDuckDB",
                "profile": "analytical-ssd",
                "override": {"duckdb_force_execution": False},
            },
        ]
        self.workspace.write_file(self.path, yaml.safe_dump(repeated))

        result = self.workspace.validate(self.path)

        self.assertFalse(result["valid"])
        self.assertEqual(result["errors"][0]["stage"], "methodology")
        self.assertEqual(result["errors"][0]["kind"], "repeated_system")

    def _use_draft_catalog(self) -> None:
        """Validate against the draft catalog, which keeps observe: and systems[].ddl."""
        shutil.copyfile(Path("contracts") / "contract_catalog_draft.yml",
                        self.root / "contracts" / "contract_catalog.yml")

    def _rejection(self, spec_text: str) -> str:
        return self._refusal(spec_text)["message"]

    def _refusal(self, spec_text: str) -> dict[str, str]:
        self.workspace.write_file(self.path, spec_text)
        result = self.workspace.validate(self.path)
        self.assertFalse(result["valid"], spec_text)
        return result["errors"][0]

    def test_values_are_checked_against_declared_bounds(self) -> None:
        for original, broken, expected in (
            ("scaling_factor: 1", "scaling_factor: 0", "below_minimum"),
            ("active_queries: [5]", "active_queries: [99]", "above_maximum"),
            ("active_queries: [5]", "active_queries: []", "empty_list"),
            ("rounds: [1, 2]", "rounds: [0, 2]", "below_minimum"),
            ("repetitions: 3", "repetitions: 0", "below_minimum"),
            ("scaling_factor: 1", "scaling_factor: two", "wrong_type"),
            ("active_queries: [5]", "active_queries: 5", "wrong_type"),
            ("cpu: {request: 4, limit: 4}", "cpu: {request: 9, limit: 4}", "request_exceeds_limit"),
        ):
            with self.subTest(broken):
                self.assertEqual(self._refusal(_SPEC.replace(original, broken))["kind"], expected)

    def test_declared_primitive_types_and_enums_are_checked(self) -> None:
        for original, broken, expected in (
            ("mode: run", "mode: nonsense", "not_allowed_value"),
            ("title: comparison", "title: 42", "wrong_type"),
            ("discriminates: [system, concurrency]",
             "discriminates: [system, 2]", "wrong_type"),
            ("active_queries: [5]", "active_queries: [5], measure_datatransfer: not-a-bool",
             "wrong_type"),
        ):
            with self.subTest(broken):
                self.assertEqual(self._refusal(_SPEC.replace(original, broken))["kind"], expected)

    def test_observe_is_accepted(self) -> None:
        self._use_draft_catalog()
        self._with_metric_environment()
        spec = _SPEC.replace(
            "resources:", "observe:\n  monitoring_sut: true\n  metrics: [total_cpu_util]\nresources:")
        self.workspace.write_file(self.path, spec)
        self.assertTrue(self.workspace.validate(self.path)["valid"])

    def test_monitoring_without_metrics_is_rejected(self) -> None:
        self._use_draft_catalog()
        spec = _SPEC.replace("resources:", "observe:\n  monitoring_sut: true\nresources:")
        self.assertIn("names no metric", self._rejection(spec))

    def test_unknown_observe_field_is_rejected(self) -> None:
        self._use_draft_catalog()
        broken = _SPEC.replace("resources:", "observe:\n  monitoring_gpu: true\nresources:")
        self.assertIn("monitoring_gpu", self._rejection(broken))

    def _with_metric_environment(self) -> None:
        (self.root / "environment.yml").write_text(
            _ENVIRONMENT + "monitoring:\n  hardware:\n"
            "    total_gpu_util: {title: GPU, kind: gauge, active: false, required: false, available: true}\n"
            "    total_cpu_util: {title: CPU, kind: gauge, active: true, required: true, available: true}\n"
        )

    def test_single_metrics_can_be_switched_on_per_experiment(self) -> None:
        self._use_draft_catalog()
        self._with_metric_environment()
        spec = _SPEC.replace(
            "resources:",
            "observe:\n  monitoring_sut: true\n  metrics: [total_gpu_util, total_cpu_util]\nresources:")
        self.workspace.write_file(self.path, spec)
        self.assertTrue(self.workspace.validate(self.path)["valid"])

    def test_metric_list_is_checked_against_the_environment(self) -> None:
        self._use_draft_catalog()
        self._with_metric_environment()
        for metrics, expected in (
            ("[total_disk_magic]", "not a hardware metric"),
            ("{total_gpu_util: true}", "list"),
        ):
            with self.subTest(metrics):
                spec = _SPEC.replace(
                    "resources:", f"observe:\n  monitoring_sut: true\n  metrics: {metrics}\nresources:")
                self.assertIn(expected, self._rejection(spec))

    def test_metric_list_needs_hardware_monitoring(self) -> None:
        self._use_draft_catalog()
        spec = _SPEC.replace("resources:", "observe:\n  metrics: [total_gpu_util]\nresources:")
        self.assertIn("monitoring_sut or observe.monitoring_cluster", self._rejection(spec))

    def test_malformed_nested_shape_returns_a_verdict(self) -> None:
        broken = yaml.safe_load(_SPEC)
        broken["workload"] = ["tpch"]
        self.workspace.write_file(self.path, yaml.safe_dump(broken))
        result = self.workspace.validate(self.path)
        self.assertFalse(result["valid"])
        self.assertIsNone(result["estimate"]["runs"])
        self.assertEqual(result["errors"][0]["kind"], "wrong_type")
        self.assertIn("workload", result["errors"][0]["message"])

    def test_updated_catalog_bounds_are_applied_without_code_changes(self) -> None:
        catalog = self.root / "contracts" / "contract_catalog.yml"
        changed = yaml.safe_load(catalog.read_text())
        changed["workloads"]["tpch"]["params"]["scaling_factor"]["min"] = 2
        catalog.write_text(yaml.safe_dump(changed))
        refusal = self._refusal(_SPEC)
        self.assertEqual(refusal["kind"], "below_minimum")
        self.assertIn("2", refusal["message"])

    def test_workload_bounds_apply_to_the_loading_block(self) -> None:
        self.assertEqual(self._refusal(_SPEC + "loading:\n  pods: 0\n")["kind"], "below_minimum")

    def test_ycsb_benchmarking_pods_and_threads_are_accepted(self) -> None:
        """The pod-count `rounds` sweep and the thread-count knob can be set together."""
        self.workspace.write_file(
            self.path, _YCSB_SPEC + "benchmarking:\n  pods: 4\n  threads: 128\n")

        verdict = self.workspace.validate(self.path)

        self.assertTrue(verdict["valid"], verdict.get("errors"))

    def test_a_multi_pod_ycsb_design_without_a_time_cap_is_warned_not_refused(self) -> None:
        """Fixed-work rounds stay legal; the risk to summed rates is named."""
        self.workspace.write_file(self.path, _YCSB_SPEC)

        verdict = self.workspace.validate(self.path)

        self.assertTrue(verdict["valid"], verdict.get("errors"))
        self.assertEqual(len(verdict["warnings"]), 1)
        self.assertIn("2 benchmarker pods", verdict["warnings"][0]["message"])
        self.assertIn("max_execution_time", verdict["warnings"][0]["message"])

    def test_a_ycsb_design_with_a_time_cap_needs_no_warning(self) -> None:
        self.workspace.write_file(self.path, _YCSB_SPEC.replace(
            "target_base: 1000,", "target_base: 1000, max_execution_time: 60,"))

        verdict = self.workspace.validate(self.path)

        self.assertTrue(verdict["valid"], verdict.get("errors"))
        self.assertNotIn("warnings", verdict)

    def test_a_single_pod_ycsb_round_needs_no_warning(self) -> None:
        """Nothing is summed across pods when every round runs one."""
        experiment = yaml.safe_load(
            _YCSB_SPEC.replace("  rounds: [1, 2]", "  rounds: [1]"))

        self.assertEqual(validation._design_warnings(experiment), [])

    def test_ycsb_pods_per_round_count_toward_the_time_cap_warning(self) -> None:
        """The effective pod count is the round entry times the pods per round."""
        self.workspace.write_file(
            self.path, _YCSB_SPEC + "benchmarking:\n  pods: 4\n")

        verdict = self.workspace.validate(self.path)

        self.assertTrue(verdict["valid"], verdict.get("errors"))
        self.assertIn("8 benchmarker pods", verdict["warnings"][0]["message"])

    def test_ycsb_verify_result_is_rejected(self) -> None:
        """The summary tests always run, so the former switch is an unknown field."""
        self.workspace.write_file(
            self.path, _YCSB_SPEC.replace(
                "loading_target_factors: [1], benchmarking_target_factors: [1]}",
                "loading_target_factors: [1], benchmarking_target_factors: [1],\n"
                "    verify_result: true}"))

        verdict = self.workspace.validate(self.path)

        self.assertFalse(verdict["valid"])
        self.assertIn("verify_result", str(verdict.get("errors")))

    def test_workload_bounds_apply_to_the_benchmarking_block(self) -> None:
        self.assertEqual(self._refusal(_YCSB_SPEC + "benchmarking:\n  threads: 0\n")["kind"],
                         "below_minimum")

    def test_a_restructured_catalog_yields_a_verdict_not_a_crash(self) -> None:
        catalog = self.root / "contracts" / "contract_catalog.yml"
        broken = yaml.safe_load(catalog.read_text())
        broken["experiment_schema"]["fields"]["workload"].pop("fields")
        catalog.write_text(yaml.safe_dump(broken))
        self.assertEqual(self._refusal(_SPEC)["kind"], "catalog_incomplete")

    def test_a_mistyped_contract_type_is_reported_not_ignored(self) -> None:
        catalog = self.root / "contracts" / "contract_catalog.yml"
        broken = yaml.safe_load(catalog.read_text())
        broken["experiment_schema"]["fields"]["title"]["type"] = "string"
        catalog.write_text(yaml.safe_dump(broken))
        self.assertEqual(self._refusal(_SPEC)["kind"], "unrecognised_type")

    def test_a_passing_validation_is_archived_even_without_a_submit(self) -> None:
        """A --dry-run design must leave the specification behind, not just its name."""
        self._validate()

        self.assertEqual(
            (self.run / "validated-experiment.yml").read_text(), _SPEC)

    def test_submit_preassigns_code_and_archives_provenance(self) -> None:
        self._validate()

        def launch(argv, **_kwargs):
            self.assertEqual(argv[1:3], ["-m", "agent.harness.submit"])
            code = argv[argv.index("--experiment-code") + 1]
            (self.root / "results" / code).mkdir()
            return _Process()

        with mock.patch("agent.harness.tools.subprocess.Popen", side_effect=launch):
            result = self.workspace.submit(self.path)

        result_dir = self.root / "results" / result["code"]
        self.assertEqual((result_dir / "experiment.yml").read_text(), _SPEC)
        self.assertTrue((result_dir / "contract_catalog.yml").is_file())
        self.assertTrue((result_dir / "contract_result.yml").is_file())
        # The submission keeps its own archive under its code, log included.
        archive = self.run / result["code"]
        self.assertEqual((archive / "submitted-experiment.yml").read_text(), _SPEC)
        self.assertTrue((archive / "submitted-contract_catalog.yml").is_file())
        self.assertEqual(Path(result["log"]), archive / "bexhoma.log")
        self.assertEqual(Path(result["spec"]), archive / "submitted-experiment.yml")
        self.assertFalse((self.run / "submitted-experiment.yml").exists())
        # A design without a handbook archives none.
        self.assertFalse((result_dir / "handbook.md").exists())
        self.assertFalse((result_dir / "handbook_appendix.md").exists())

    def test_submit_archives_the_handbook_and_its_appendix(self) -> None:
        """The handbook that shaped the design travels with its result."""
        handbook = self.root / "agent" / "handbook" / "handbook.md"
        handbook.parent.mkdir(parents=True)
        handbook.write_text("# Handbook\n")
        handbook.with_name("handbook_appendix.md").write_text("# Appendix\n")
        workspace = Workspace(
            root=str(self.root), inbox="inbox",
            catalog_path="contracts/contract_catalog.yml",
            environment_path="environment.yml",
            method_path="agent/handbook/handbook.md",
            results_root=str(self.root / "results"), run_directory=self.run,
        )
        workspace.write_file(self.path, _SPEC)
        self.assertTrue(workspace.validate(self.path)["valid"])

        def launch(argv, **_kwargs):
            code = argv[argv.index("--experiment-code") + 1]
            (self.root / "results" / code).mkdir()
            return _Process()

        with mock.patch("agent.harness.tools.subprocess.Popen", side_effect=launch):
            result = workspace.submit(self.path)

        result_dir = self.root / "results" / result["code"]
        self.assertEqual((result_dir / "handbook.md").read_text(), "# Handbook\n")
        self.assertEqual((result_dir / "handbook_appendix.md").read_text(), "# Appendix\n")

    def test_submit_names_a_run_it_launched_but_could_not_confirm(self) -> None:
        """A slow start must be reported as a live run, not as nothing having happened."""
        self._validate()

        with (
            mock.patch("agent.harness.tools.subprocess.Popen", return_value=_Process()),
            mock.patch("agent.harness.tools._CODE_WAIT_SECONDS", 0),
        ):
            result = self.workspace.submit(self.path)

        self.assertEqual(result["state"], "starting")
        self.assertEqual(result["pid"], 4242)
        self.assertTrue(result["code"])

        result_directory = self.root / "results" / result["code"]
        report = result_directory / "report" / "index.md"
        report.parent.mkdir(parents=True)
        report.write_text("finished\n")

        listing = self.workspace.list_results()["experiments"]

        self.assertEqual(listing[0]["code"], result["code"])
        self.assertEqual(listing[0]["state"], "finished")
        self.assertEqual((result_directory / "experiment.yml").read_text(), _SPEC)
        self.assertTrue((result_directory / "contract_catalog.yml").is_file())
        self.assertTrue((result_directory / "contract_result.yml").is_file())
        self.assertEqual(
            (result_directory / "environment.yml").read_text(), _ENVIRONMENT
        )

    def test_submit_reports_a_child_that_died_before_starting(self) -> None:
        """A dead child is a different failure from a slow one and reads differently."""
        self._validate()

        class _Dead(_Process):
            returncode = 3

            def poll(self):
                return 3

        with (
            mock.patch("agent.harness.tools.subprocess.Popen", return_value=_Dead()),
            self.assertRaises(ToolError) as refused,
        ):
            self.workspace.submit(self.path)

        self.assertIn("exited with status 3", str(refused.exception))

    def test_agent_side_submit_adapter_uses_bexhoma_resolver(self) -> None:
        specification = self.root / "submitted.yml"
        specification.write_text(_SPEC)
        parsed = argparse.Namespace()
        parser = mock.Mock()
        parser.parse_args.return_value = parsed
        entry_module = mock.Mock()
        entry_module.build_parser.return_value = parser
        with (
            mock.patch.object(submit_adapter.catalog_spec, "load_catalog", return_value={}),
            mock.patch.object(
                submit_adapter.catalog_spec, "build_argv", return_value=["-dbms", "PostgreSQL"]
            ) as build,
            mock.patch.object(
                submit_adapter.experiment_cli,
                "entry_module_for_workload",
                return_value=entry_module,
            ) as entry,
        ):
            submit_adapter.run(str(specification), "catalog.yml", "123")

        build.assert_called_once()
        entry.assert_called_once_with("tpch")
        parser.parse_args.assert_called_once_with(
            ["-dbms", "PostgreSQL", "-e", "123", "-rp"]
        )
        entry_module.run.assert_called_once_with(parsed)

    def test_agent_side_submit_adapter_applies_per_system_post_load(self) -> None:
        """A post_load choice made for one system alone must reach the run."""
        experiment = yaml.safe_load(_SPEC)
        experiment["loading"] = {"post_load": {"indexes": False}}
        experiment["systems"][0]["post_load"] = {"indexes": True}
        specification = self.root / "submitted.yml"
        specification.write_text(yaml.safe_dump(experiment))
        parsed = argparse.Namespace()
        parser = mock.Mock()
        parser.parse_args.return_value = parsed
        entry_module = mock.Mock()
        entry_module.build_parser.return_value = parser
        with mock.patch.object(
            submit_adapter.experiment_cli,
            "entry_module_for_workload",
            return_value=entry_module,
        ):
            submit_adapter.run(
                str(specification), str(self.workspace.catalog_path), "123")

        overrides = parsed.physical_design_overrides
        self.assertNotEqual(overrides["PostgreSQL"], overrides["PgDuckDB"])

    def test_agent_side_submit_adapter_routes_a_ycsb_specification(self) -> None:
        """A non-tpch workload runs through its own entry script, resources included."""
        specification = self.root / "submitted.yml"
        specification.write_text(yaml.safe_dump({
            "workload": {"name": "ycsb", "params": {"workload": "a"}},
            "resources": {"cpu": {"request": 4, "limit": 4}},
        }))
        parsed = argparse.Namespace()
        parser = mock.Mock()
        parser.parse_args.return_value = parsed
        entry_module = mock.Mock()
        entry_module.build_parser.return_value = parser
        with (
            mock.patch.object(submit_adapter.catalog_spec, "load_catalog", return_value={}),
            mock.patch.object(submit_adapter.catalog_spec, "build_argv", return_value=[]),
            mock.patch.object(
                submit_adapter.experiment_cli,
                "entry_module_for_workload",
                return_value=entry_module,
            ) as entry,
        ):
            submit_adapter.run(str(specification), "catalog.yml", "123")

        entry.assert_called_once_with("ycsb")
        self.assertTrue(parsed.apply_sut_resources)
        entry_module.run.assert_called_once_with(parsed)

    def test_list_results_persists_a_derived_finished_state(self) -> None:
        code = "42"
        report = self.root / "results" / code / "report" / "index.md"
        report.parent.mkdir(parents=True)
        report.write_text("finished\n")
        status = self.workspace.status_dir / f"{code}.json"
        status.write_text(json.dumps({
            "code": code,
            "state": "running",
            "results": str(report.parent.parent),
            "pid": 99999999,
        }))

        listing = self.workspace.list_results()["experiments"]

        self.assertEqual(listing[0]["state"], "finished")
        self.assertEqual(json.loads(status.read_text())["state"], "finished")

    def test_list_results_tells_a_stopped_run_from_one_that_never_started(self) -> None:
        """A process gone without a report: stopped once its result folder exists."""
        started = self.root / "results" / "42"
        started.mkdir(parents=True)
        for code, results in (("42", started), ("43", self.root / "results" / "43")):
            (self.workspace.status_dir / f"{code}.json").write_text(json.dumps({
                "code": code, "state": "running", "results": str(results),
                "pid": 99999999,
            }))

        listing = {entry["code"]: entry["state"]
                   for entry in self.workspace.list_results()["experiments"]}

        self.assertEqual(listing, {"42": "stopped", "43": "failed"})
        self.assertEqual(tools_module.experiment_state(self.workspace.status_dir, "42"), "stopped")
        self.assertIsNone(tools_module.experiment_state(self.workspace.status_dir, "44"))

    def test_two_submissions_of_one_phase_keep_their_own_archives(self) -> None:
        """A phase executed again must not overwrite what the first run's status names."""
        codes = []

        def launch(argv, **_kwargs):
            code = argv[argv.index("--experiment-code") + 1]
            (self.root / "results" / code).mkdir()
            codes.append(code)
            return _Process()

        with (
            mock.patch("agent.harness.tools.subprocess.Popen", side_effect=launch),
            mock.patch.object(Workspace, "_unfinished_experiments", return_value=[]),
        ):
            for _ in range(2):
                self._validate()
                self.workspace.submit(self.path)
                # The detached child is gone; the next submission may run.
                (self.root / "results" / ".bexhoma-agent.lock").unlink(missing_ok=True)

        self.assertEqual(len(set(codes)), 2)
        for code in codes:
            status = json.loads((self.workspace.status_dir / f"{code}.json").read_text())
            self.assertEqual(Path(status["spec"]),
                             self.run / code / "submitted-experiment.yml")
            self.assertEqual(Path(status["log"]), self.run / code / "bexhoma.log")
            self.assertTrue(all(Path(path).parent == self.run / code
                                for path in status["provenance"].values()))

    def _hold_run_lock(self, code: str, finished: bool) -> None:
        """Leave a held run lock behind an experiment, finished or not.

        This test process's own pid is guaranteed to be alive, standing in for
        the process recorded as holding the lock.
        """
        (self.root / "results" / ".bexhoma-agent.lock").write_text(str(os.getpid()))
        results = self.root / "results" / code
        results.mkdir(parents=True, exist_ok=True)
        if finished:
            (results / "report").mkdir()
            (results / "report" / "index.md").write_text("finished\n")
        (self.workspace.status_dir / f"{code}.json").write_text(json.dumps({
            "code": code, "state": "running", "results": str(results),
            "pid": os.getpid(),
        }))

    def test_submit_refuses_while_run_lock_is_held(self) -> None:
        self._validate()
        self._hold_run_lock("41", finished=False)

        result = self.workspace.call("submit", {"path": self.path})

        self.assertEqual(result["kind"], "experiment_running")

    def test_submit_claims_a_run_lock_whose_experiments_all_finished(self) -> None:
        """A lock file outlives the container that wrote it, and a restarted
        controller gets a fresh pid namespace where the recorded pid can match
        an unrelated live process. A follow-up could then never be submitted,
        although nothing was running. The result folders decide, not the pid.
        """
        self._validate()
        self._hold_run_lock("41", finished=True)
        (self.root / "results" / "999").mkdir(parents=True)

        with (
            mock.patch("agent.harness.tools.subprocess.Popen") as popen,
            mock.patch.object(Workspace, "_new_code", return_value="999"),
        ):
            popen.return_value = mock.Mock(pid=4321, returncode=None)
            result = self.workspace.call("submit", {"path": self.path})

        self.assertNotIn("error", result)
        self.assertFalse(result["parallel_with_running_experiment"])

    def test_submit_waits_for_a_claim_in_progress_and_then_sees_it(self) -> None:
        """Another agent claiming the lock must not look like a stale lock.

        Its claim and its code reservation happen under one gate. A submission
        arriving meanwhile waits and then finds the reservation, instead of
        judging the lock stale in between and overwriting it.
        """
        self._validate()
        lock_path = self.root / "results" / ".bexhoma-agent.lock"
        claiming = threading.Event()

        def other_agent() -> None:
            with _runlock.gate(lock_path) as lock:
                claiming.set()
                time.sleep(0.3)
                self.workspace._reserve_code("41")
                lock.set_holder(os.getpid())

        other = threading.Thread(target=other_agent)
        other.start()
        claiming.wait()
        try:
            with mock.patch("agent.harness.tools.subprocess.Popen") as popen:
                result = self.workspace.call("submit", {"path": self.path})
        finally:
            other.join()

        self.assertEqual(result["kind"], "experiment_running")
        popen.assert_not_called()
        self.assertEqual(lock_path.read_text(encoding="ascii"), str(os.getpid()))
        self.assertEqual(
            [path.name for path in self.workspace.status_dir.glob("*.json")], ["41.json"]
        )

    def test_submit_may_be_allowed_alongside_a_running_experiment(self) -> None:
        """Serial is the default; sharing the cluster is a deliberate choice."""
        self.workspace.allow_parallel_runs = True
        self._validate()
        (self.root / "results" / ".bexhoma-agent.lock").write_text(str(os.getpid()))

        # The detached bexhoma process is stood in for by its result folder,
        # which is what submit waits for before reporting the run as running.
        (self.root / "results" / "999").mkdir(parents=True)
        with (
            mock.patch("agent.harness.tools.subprocess.Popen") as popen,
            mock.patch.object(Workspace, "_new_code", return_value="999"),
        ):
            popen.return_value = mock.Mock(pid=4321, returncode=None)
            result = self.workspace.call("submit", {"path": self.path})

        self.assertNotIn("error", result)
        self.assertTrue(result["parallel_with_running_experiment"])

    def test_two_submissions_in_the_same_second_get_different_codes(self) -> None:
        """The code is a rounded second, so allocation has to be atomic.

        Without an exclusive reservation, two runs allowed to share the cluster
        would pick the same code, overwrite each other's status file and report
        one result folder for two experiments.
        """
        with mock.patch("agent.harness.tools.time.time", return_value=1000.0):
            first = self.workspace._new_code()
            second = self.workspace._new_code()

        self.assertNotEqual(first, second)
        self.assertEqual({first, second}, {"1000", "1001"})
        for code in (first, second):
            reserved = json.loads(
                (self.root / "status" / f"{code}.json").read_text(encoding="utf-8")
            )
            self.assertEqual(reserved["state"], "reserved")
            self.assertEqual(reserved["results"], str(self.root / "results" / code))

    def test_a_reserved_code_that_never_launched_is_released(self) -> None:
        """A submission that dies before launch must not keep the code it took."""
        self._validate()
        with mock.patch(
            "agent.harness.tools.subprocess.Popen", side_effect=OSError("no exec"),
        ), mock.patch("agent.harness.tools.time.time", return_value=2000.0):
            result = self.workspace.call("submit", {"path": self.path})

        self.assertIn("error", result)
        self.assertFalse((self.root / "status" / "2000.json").exists())

    def test_a_reservation_is_ignored_by_readers_that_need_a_specification(self) -> None:
        """A leftover reservation is inert: listed, but never mistaken for a run."""
        with mock.patch("agent.harness.tools.time.time", return_value=3000.0):
            code = self.workspace._new_code()

        listed = self.workspace.list_results()["experiments"]

        self.assertEqual([entry["code"] for entry in listed], [code])
        self.assertNotIn("spec", listed[0])
        self.assertIsNone(listed[0]["report"])

    def test_interpretation_can_submit_one_followup(self) -> None:
        assessment = {
            "question": "what causes degradation?", "status": "unresolved",
            "conclusion": "CPU contention is possible", "evidence": "latency rises",
            "missing": "a controlled CPU intervention",
        }
        decision = {
            "action": "followup", "rationale": "the catalog exposes a CPU sweep",
            "unresolved_question": "what causes degradation?",
            "experiment_goal": "vary CPU at fixed memory and compare the concurrency slope",
            "target_queries": [], "workload_scope": "parent",
            "cost_rationale": "The mechanism requires the complete concurrency workload.",
        }
        model = _Model([
            _evidence_record_reply(
                "record", _record_arguments([assessment], follow_up=decision)
            ),
            _text_reply(_interpretation_text()),
            _tool_reply(
                ToolCall("read-catalog", "read_file",
                         {"path": "contracts/contract_catalog.yml"}),
                ToolCall("write", "write_file", {
                    "path": self.path, "text": _followup_spec(),
                }),
                ToolCall("validate", "validate", {"path": self.path}),
                ToolCall("submit", "submit", {"path": self.path}),
            ),
            _text_reply("Follow-up submitted."),
        ])

        def launch(argv, **_kwargs):
            code = argv[argv.index("--experiment-code") + 1]
            (self.root / "results" / code).mkdir()
            return _Process()

        with mock.patch("agent.harness.tools.subprocess.Popen", side_effect=launch):
            outcome = run_interpret(
                task="question", report_path=_REPORT_PATH,
                specification=_SPEC, workspace=self.workspace, model=model,
                trajectory=Trajectory(self.run),
                result_contract_path=_RESULT_CONTRACT_PATH,
                followups=1, environment_path=None, attempts=1,
            )
        self.assertIsNotNone(outcome["code"])
        self.assertTrue(outcome["phase_complete"])
        self.assertEqual(outcome["followups_remaining"], 0)
        self.assertEqual(outcome["followup_decision"]["action"], "followup")
        self.assertEqual(
            outcome["question_assessments"], _record_arguments([assessment])["questions"]
        )
        self.assertNotIn("write_file", model.tool_sets[0])
        self.assertIn("write_file", model.tool_sets[2])

    def test_interpretation_persists_a_portable_scientific_summary(self) -> None:
        """Keep the lineage handoff structured and local to the result folder."""
        assessment = {
            "question": "is the hypothesis supported?", "status": "settled",
            "conclusion": "yes", "evidence": "the measured result supports it",
            "missing": "",
        }
        verdict = {
            "status": "supported",
            "conclusion": "The measured result supports the hypothesis.",
            "evidence_paths": [_REPORT_PATH],
        }
        model = _Model([
            _evidence_record_reply(
                "record", _record_arguments(
                    [assessment], hypothesis_verdict=verdict,
                ),
            ),
            _text_reply(_interpretation_text()),
        ])

        outcome = run_interpret(
            task="question", report_path=_REPORT_PATH,
            specification=_SPEC, workspace=self.workspace, model=model,
            trajectory=Trajectory(self.run),
            result_contract_path=_RESULT_CONTRACT_PATH,
            followups=0, environment_path=None,
        )

        summary_path = self.root / "results" / "old" / "agent_summary.yml"
        summary = yaml.safe_load(summary_path.read_text())
        self.assertEqual(summary["agent_summary_version"], "1.2.0")
        self.assertEqual(summary["experiment_code"], "old")
        self.assertIsNone(summary["follow_up_of"])
        # Interpreted outside a study; the design block comes from the spec.
        self.assertIsNone(summary["study"])
        self.assertEqual(summary["design"], {
            "workload": "tpch", "scaling_factor": 1,
            "systems": ["PostgreSQL", "PgDuckDB"],
            "discriminates": ["system", "concurrency"],
            "levels": {"system": ["PgDuckDB", "PostgreSQL"], "concurrency": [1, 2]},
        })
        self.assertEqual(
            summary["hypothesis"], "one system is faster under concurrency",
        )
        self.assertEqual(summary["verdict"]["status"], "supported")
        self.assertEqual(
            summary["verdict"]["evidence_paths"], ["report/index.md"],
        )
        # The quoted value, as the harness checked it, with experiment and unit.
        self.assertEqual(summary["observations"], [{
            "id": "o1", "experiment": "old", "metric": "Throughput (requests/second)",
            "condition": {"phase": "postgresql-1-1-1"},
            "row": {"phase": "postgresql-1-1-1"}, "value": 1458.35,
            "unit": "requests/second", "source": "report/index.md#Overview",
        }])
        self.assertEqual(outcome["observations"], summary["observations"])
        self.assertEqual([claim["id"] for claim in summary["claims"]], ["c1"])
        self.assertEqual(summary["claims"][0]["derived_from"], ["o1"])
        self.assertEqual(outcome["claims"], summary["claims"])
        self.assertEqual(summary["model"]["model"], "fake")
        self.assertFalse(summary["model"]["pinned"])
        self.assertEqual(summary["harness_version"], revision.HARNESS_VERSION)
        self.assertEqual(outcome["agent_summary_path"], str(summary_path))

    def test_followup_author_receives_only_compact_ancestor_summaries(self) -> None:
        """Use lineage memory without reopening an ancestor's report."""
        parent_directory = self.root / "results" / "123"
        parent_directory.mkdir()
        parent_summary = {
            "agent_summary_version": "1.0.0",
            "model": {"model": "ancestor-model", "pinned": False},
            "harness_version": "0.9.7",
            "experiment_code": "123",
            "follow_up_of": None,
            "hypothesis": "CPU is the limiting factor.",
            "verdict": {
                "status": "refuted",
                "conclusion": "Additional CPU did not improve throughput.",
                "evidence_paths": ["report/index.md"],
            },
            "technical_validity": {"failed_checks": 0, "scope": ""},
            "unresolved_question": "Is memory bandwidth limiting throughput?",
        }
        (parent_directory / "agent_summary.yml").write_text(
            yaml.safe_dump(parent_summary, sort_keys=False), encoding="utf-8",
        )
        specification = _SPEC.replace(
            "discriminates: [system, concurrency]",
            'discriminates: [system, concurrency]\nfollow_up_of: "123"',
        )
        assessment = {
            "question": "what causes degradation?", "status": "unresolved",
            "conclusion": "the cause remains unknown", "evidence": "latency rises",
            "missing": "a controlled memory intervention",
        }
        decision = {
            "action": "followup", "rationale": "a memory sweep is feasible",
            "unresolved_question": "is memory bandwidth limiting throughput?",
            "experiment_goal": "vary memory while holding CPU fixed",
            "target_queries": [], "workload_scope": "parent",
            "cost_rationale": "The complete workload exposes the concurrency slope.",
        }
        model = _Model([
            _evidence_record_reply(
                "record", _record_arguments([assessment], follow_up=decision),
            ),
            _text_reply(_interpretation_text()),
            _tool_reply(
                ToolCall(
                    "catalog", "read_file",
                    {"path": "contracts/contract_catalog.yml"},
                ),
                ToolCall("write", "write_file", {
                    "path": self.path, "text": _followup_spec(),
                }),
                ToolCall("validate", "validate", {"path": self.path}),
            ),
            _text_reply("The follow-up validates."),
        ])

        outcome = run_interpret(
            task="question", report_path=_REPORT_PATH,
            specification=specification, workspace=self.workspace, model=model,
            trajectory=Trajectory(self.run),
            result_contract_path=_RESULT_CONTRACT_PATH,
            followups=1, environment_path=None, attempts=1, dry_run=True,
        )

        author_prompt = "\n".join(
            str(message.get("content", ""))
            for exchange in model.messages
            for message in exchange
            if "Earlier ancestor summaries" in str(message.get("content", ""))
        )
        self.assertIn("CPU is the limiting factor", author_prompt)
        self.assertIn("Additional CPU did not improve throughput", author_prompt)
        self.assertNotIn("ancestor-model", author_prompt)
        self.assertNotIn("0.9.7", author_prompt)
        self.assertEqual(outcome["ancestor_summaries_loaded"], 1)

    def test_interpretation_dry_run_validates_without_submit(self) -> None:
        assessment = {
            "question": "mechanism?", "status": "partial",
            "conclusion": "CPU indicated", "evidence": "same memory slopes",
            "missing": "controlled intervention",
        }
        decision = {
            "action": "followup", "rationale": "a CPU sweep is feasible",
            "unresolved_question": "mechanism?",
            "experiment_goal": "vary CPU at fixed memory",
            "target_queries": [], "workload_scope": "parent",
            "cost_rationale": "The concurrency slope needs the full workload.",
        }
        model = _Model([
            _evidence_record_reply(
                "record", _record_arguments([assessment], follow_up=decision)
            ),
            _text_reply(_interpretation_text()),
            _tool_reply(
                ToolCall("catalog", "read_file",
                         {"path": "contracts/contract_catalog.yml"}),
                ToolCall("write", "write_file", {
                    "path": self.path, "text": _followup_spec(),
                }),
                ToolCall("validate", "validate", {"path": self.path}),
            ),
            _text_reply("The proposed follow-up validates."),
        ])

        outcome = run_interpret(
            task="question", report_path=_REPORT_PATH,
            specification=_SPEC, workspace=self.workspace, model=model,
            trajectory=Trajectory(self.run),
            result_contract_path=_RESULT_CONTRACT_PATH,
            followups=1, environment_path=None, attempts=1, dry_run=True,
        )

        self.assertTrue(outcome["phase_complete"])
        self.assertIsNone(outcome["code"])
        self.assertEqual(outcome["validated_path"], self.path)
        self.assertNotIn("submit", model.tool_sets[2])

    def test_cost_aware_followup_rejects_a_broader_query_set(self) -> None:
        assessment = {
            "question": "why did Q2 time out?", "status": "unresolved",
            "conclusion": "the timeout is unexplained", "evidence": "Q2 failed",
            "missing": "a focused longer-timeout run",
        }
        decision = {
            "action": "followup", "rationale": "Q2 needs a controlled retry",
            "unresolved_question": "why did Q2 time out?",
            "experiment_goal": "retry only Q2 with a longer timeout",
            "target_queries": [2], "workload_scope": "subset",
            "cost_rationale": "The other queries cannot resolve the Q2 timeout.",
        }
        focused_spec = _followup_spec(query=2)
        model = _Model([
            _evidence_record_reply(
                "record", _record_arguments([assessment], follow_up=decision)
            ),
            _text_reply(_interpretation_text()),
            _tool_reply(
                ToolCall("catalog", "read_file", {"path": "contracts/contract_catalog.yml"}),
                ToolCall("write-broad", "write_file", {
                    "path": self.path, "text": _followup_spec(query=5),
                }),
                ToolCall("validate-broad", "validate", {"path": self.path}),
            ),
            _tool_reply(
                ToolCall("write-focused", "write_file", {
                    "path": self.path, "text": focused_spec,
                }),
                ToolCall("validate-focused", "validate", {"path": self.path}),
            ),
            _text_reply("The focused follow-up validates."),
        ])

        outcome = run_interpret(
            task="question", report_path=_REPORT_PATH, specification=_SPEC,
            workspace=self.workspace, model=model, trajectory=Trajectory(self.run),
            result_contract_path=_RESULT_CONTRACT_PATH, followups=1,
            environment_path=None, attempts=2, dry_run=True,
        )

        self.assertEqual(outcome["validated_path"], self.path)
        validate_results = [
            event["result"] for event in map(
                json.loads,
                (self.run / "trajectory.jsonl").read_text().splitlines(),
            )
            if event.get("tool") == "validate"
        ]
        self.assertFalse(validate_results[0]["valid"])
        self.assertTrue(validate_results[1]["valid"])

    def _validate_results_for_scope(
        self, scope: str, first: str, second: str,
    ) -> list[dict]:
        """Author a follow-up under one workload scope, trying two drafts in turn."""
        assessment = {
            "question": "does the advantage depend on cores?", "status": "partial",
            "conclusion": "two CPU levels only", "evidence": "latency at 4 and 8 cores",
            "missing": "more CPU levels",
        }
        decision = {
            "action": "followup", "rationale": "the CPU range is narrow",
            "unresolved_question": "does the advantage depend on cores?",
            "experiment_goal": "add CPU levels",
            "target_queries": [], "workload_scope": scope,
            "cost_rationale": "One more CPU level.",
        }
        model = _Model([
            _evidence_record_reply(
                "record", _record_arguments([assessment], follow_up=decision)
            ),
            _text_reply(_interpretation_text()),
            _tool_reply(
                ToolCall("catalog", "read_file", {"path": "contracts/contract_catalog.yml"}),
                ToolCall("write-first", "write_file", {"path": self.path, "text": first}),
                ToolCall("validate-first", "validate", {"path": self.path}),
            ),
            _tool_reply(
                ToolCall("write-second", "write_file", {"path": self.path, "text": second}),
                ToolCall("validate-second", "validate", {"path": self.path}),
            ),
            _text_reply("The follow-up validates."),
        ])
        run_interpret(
            task="question", report_path=_REPORT_PATH, specification=_SPEC,
            workspace=self.workspace, model=model, trajectory=Trajectory(self.run),
            result_contract_path=_RESULT_CONTRACT_PATH, followups=1,
            environment_path=None, attempts=2, dry_run=True,
        )
        return [
            event["result"] for event in map(
                json.loads, (self.run / "trajectory.jsonl").read_text().splitlines())
            if event.get("tool") == "validate"
        ]

    def test_a_parent_scope_follow_up_keeps_its_parents_queries(self) -> None:
        """A follow-up approved to keep its parent's query subset must not widen it.

        Study 20261215T032157294933 recorded the old ``full_workload_required=true``
        meaning the parent's three queries; the author read it as all 22.
        """
        widened = _followup_spec().replace(", active_queries: [5]", "")
        results = self._validate_results_for_scope("parent", widened, _followup_spec())
        self.assertFalse(results[0]["valid"])
        self.assertEqual(results[0]["errors"][0]["kind"], "workload_changed")
        self.assertTrue(results[1]["valid"])

    def test_a_full_scope_follow_up_omits_its_query_list(self) -> None:
        """Widening is explicit: the follow-up then runs every query of the benchmark."""
        widened = _followup_spec().replace(", active_queries: [5]", "")
        results = self._validate_results_for_scope("full", _followup_spec(), widened)
        self.assertFalse(results[0]["valid"])
        self.assertEqual(results[0]["errors"][0]["kind"], "workload_not_full")
        self.assertTrue(results[1]["valid"])

    def test_a_decision_without_a_workload_scope_never_widens(self) -> None:
        """A decision recorded before workload_scope keeps its parent's queries."""
        parent = yaml.safe_load(_SPEC)
        widened = yaml.safe_load(_followup_spec().replace(", active_queries: [5]", ""))
        legacy = {"target_queries": [], "full_workload_required": True}
        self.assertEqual(
            agent_module._workload_scope_error(legacy, parent, widened)[1],
            "workload_changed",
        )
        self.assertIsNone(agent_module._workload_scope_error(
            legacy, parent, yaml.safe_load(_followup_spec())))
        focused = {"target_queries": [2]}
        self.assertEqual(
            agent_module._workload_scope_error(
                focused, parent, yaml.safe_load(_followup_spec()))[1],
            "wrong_target_queries",
        )

    def test_the_interpret_prompt_names_the_parents_queries(self) -> None:
        """The model chooses a scope knowing what parent and full each mean here."""
        def system(specification: str) -> str:
            content = prompts.interpret_messages(
                task="question", report_path=_REPORT_PATH,
                result_contract_path=_RESULT_CONTRACT_PATH, specification=specification,
            )[0]["content"]
            return " ".join(content.split())

        subset = system(_SPEC)
        self.assertIn("`parent` keeps this experiment's queries ([5])", subset)
        self.assertIn("more than the 1 this experiment ran", subset)
        everything = system(_SPEC.replace(", active_queries: [5]", ""))
        self.assertIn("so `full` is not available", everything)

    def test_validation_repair_keeps_the_full_previous_verdict_in_context(self) -> None:
        """A retry must see the complete structured rejection it is repairing."""
        invalid_specification = _SPEC.replace("mode: run", "mode: unknown")
        model = _Model([
            _tool_reply(
                ToolCall("catalog", "read_file", {
                    "path": "contracts/contract_catalog.yml",
                }),
                ToolCall("write-invalid", "write_file", {
                    "path": self.path, "text": invalid_specification,
                }),
                ToolCall("validate-invalid", "validate", {"path": self.path}),
            ),
            _tool_reply(
                ToolCall("write-valid", "write_file", {
                    "path": self.path, "text": _SPEC,
                }),
                ToolCall("validate-valid", "validate", {"path": self.path}),
            ),
            _text_reply("The repaired design validates."),
        ])

        outcome = run_design(
            task="question", workspace=self.workspace, model=model,
            trajectory=Trajectory(self.run),
            catalog_path="contracts/contract_catalog.yml",
            catalog_sha256="0" * 64, environment_path=None,
            attempts=2, dry_run=True,
        )

        previous_verdict = next(
            json.loads(message["content"])
            for message in model.messages[1]
            if message.get("tool_call_id") == "validate-invalid"
        )
        self.assertFalse(previous_verdict["valid"])
        self.assertTrue(previous_verdict["errors"])
        self.assertIn("estimate", previous_verdict)
        self.assertEqual(outcome["validated_path"], self.path)

    def test_followup_requires_exact_lineage_and_a_controlled_change(self) -> None:
        """Lineage metadata alone must not turn a repeated run into a follow-up."""
        assessment = {
            "question": "what causes degradation?", "status": "unresolved",
            "conclusion": "the cause is unknown", "evidence": "latency rises",
            "missing": "a controlled CPU intervention",
        }
        decision = {
            "action": "followup", "rationale": "a CPU intervention is feasible",
            "unresolved_question": "what causes degradation?",
            "experiment_goal": "vary CPU while holding the workload fixed",
            "target_queries": [], "workload_scope": "parent",
            "cost_rationale": "The full workload is needed for its concurrency slope.",
        }
        wrong_lineage = _followup_spec(code="different")
        repeated = _SPEC.replace(
            "discriminates: [system, concurrency]",
            'discriminates: [system, concurrency]\nfollow_up_of: "old"',
        )
        model = _Model([
            _evidence_record_reply(
                "record", _record_arguments([assessment], follow_up=decision)
            ),
            _text_reply("The current result leaves the cause unresolved."),
            _tool_reply(
                ToolCall("catalog", "read_file", {
                    "path": "contracts/contract_catalog.yml",
                }),
                ToolCall("write-wrong", "write_file", {
                    "path": self.path, "text": wrong_lineage,
                }),
                ToolCall("validate-wrong", "validate", {"path": self.path}),
            ),
            _tool_reply(
                ToolCall("write-repeat", "write_file", {
                    "path": self.path, "text": repeated,
                }),
                ToolCall("validate-repeat", "validate", {"path": self.path}),
            ),
            _tool_reply(
                ToolCall("write-changed", "write_file", {
                    "path": self.path, "text": _followup_spec(),
                }),
                ToolCall("validate-changed", "validate", {"path": self.path}),
            ),
            _text_reply("The controlled follow-up validates."),
        ])

        outcome = run_interpret(
            task="question", report_path=_REPORT_PATH, specification=_SPEC,
            workspace=self.workspace, model=model, trajectory=Trajectory(self.run),
            result_contract_path=_RESULT_CONTRACT_PATH, followups=1,
            environment_path=None, attempts=3, dry_run=True,
        )

        self.assertEqual(outcome["validated_path"], self.path)
        validations = [
            event["result"] for event in map(
                json.loads, (self.run / "trajectory.jsonl").read_text().splitlines()
            ) if event.get("tool") == "validate"
        ]
        self.assertEqual(validations[0]["errors"][0]["kind"], "wrong_parent")
        self.assertEqual(validations[1]["errors"][0]["kind"], "repeats_parent")
        self.assertTrue(validations[2]["valid"])

    def test_an_approved_independent_repeat_keeps_its_parents_settings(self) -> None:
        """Checking that a result reproduces is a follow-up, but only if nothing changes."""
        assessment = {
            "question": "does the slowdown reproduce?", "status": "partial",
            "conclusion": "one experiment shows it", "evidence": "latency rises",
            "missing": "an independent rerun",
        }
        decision = {
            "action": "followup",
            "rationale": "one experiment cannot show that its result repeats",
            "unresolved_question": "does the slowdown reproduce?",
            "experiment_goal": "rerun the parent unchanged as a new experiment",
            "target_queries": [], "workload_scope": "parent",
            "cost_rationale": "Only the complete original run is a repeat of it.",
            "independent_repeat": True,
        }
        subset = {**decision, "target_queries": [5], "workload_scope": "subset"}
        repeated = _SPEC.replace(
            "discriminates: [system, concurrency]",
            'discriminates: [system, concurrency]\nfollow_up_of: "old"',
        )
        model = _Model([
            _evidence_record_reply(
                "subset", _record_arguments([assessment], follow_up=subset)
            ),
            _tool_reply(ToolCall(
                "record", "record_interpretation",
                _record_arguments([assessment], follow_up=decision),
            )),
            _text_reply("Whether the slowdown reproduces is still open."),
            _tool_reply(
                ToolCall("catalog", "read_file", {
                    "path": "contracts/contract_catalog.yml",
                }),
                ToolCall("write-changed", "write_file", {
                    "path": self.path, "text": _followup_spec(),
                }),
                ToolCall("validate-changed", "validate", {"path": self.path}),
            ),
            _tool_reply(
                ToolCall("write-repeat", "write_file", {
                    "path": self.path, "text": repeated,
                }),
                ToolCall("validate-repeat", "validate", {"path": self.path}),
            ),
            _text_reply("The independent repeat validates."),
        ])

        outcome = run_interpret(
            task="question", report_path=_REPORT_PATH, specification=_SPEC,
            workspace=self.workspace, model=model, trajectory=Trajectory(self.run),
            result_contract_path=_RESULT_CONTRACT_PATH, followups=1,
            environment_path=None, attempts=2, dry_run=True,
        )

        self.assertEqual(outcome["validated_path"], self.path)
        events = [
            json.loads(line)
            for line in (self.run / "trajectory.jsonl").read_text().splitlines()
        ]
        rejected_records = [
            event for event in events
            if event.get("tool") == "record_interpretation"
            and "error" in event.get("result", {})
        ]
        self.assertEqual(len(rejected_records), 1)
        self.assertEqual(rejected_records[0]["result"]["kind"], "invalid_follow_up")
        validations = [
            event["result"] for event in events if event.get("tool") == "validate"
        ]
        self.assertEqual(validations[0]["errors"][0]["kind"], "repeat_changes_settings")
        self.assertTrue(validations[1]["valid"])

    def test_design_dry_run_withholds_submit_without_disarming_later_runs(self) -> None:
        """The withheld tool must be scoped to this run, not to the imported module."""
        model = _Model([
            _tool_reply(
                ToolCall("catalog", "read_file",
                         {"path": "contracts/contract_catalog.yml"}),
                ToolCall("write", "write_file", {"path": self.path, "text": _SPEC}),
                ToolCall("validate", "validate", {"path": self.path}),
            ),
            _text_reply("The design validates."),
        ])

        outcome = run_design(
            task="question", workspace=self.workspace, model=model,
            trajectory=Trajectory(self.run), catalog_path="contracts/contract_catalog.yml",
            catalog_sha256="0" * 64, environment_path=None, attempts=1, dry_run=True,
        )

        self.assertIsNone(outcome["code"])
        self.assertEqual(outcome["validated_path"], self.path)
        self.assertNotIn("submit", model.tool_sets[0])
        # The module's own lists must be exactly as they were before this run.
        self.assertIn(
            "submit", {tool["function"]["name"] for tool in DESIGN_TOOLS})
        self.assertIn(
            "submit", {tool["function"]["name"] for tool in FOLLOWUP_AUTHOR_TOOLS})

    def test_design_dry_run_prompt_does_not_ask_for_the_withheld_submit(self) -> None:
        """A prompt demanding a tool the model was not offered invites the call.

        Models that trust the prompt over the tool list keep calling submit and
        reasoning about why it was refused instead of stopping after validation.
        """
        model = _Model([
            _tool_reply(
                ToolCall("catalog", "read_file",
                         {"path": "contracts/contract_catalog.yml"}),
                ToolCall("write", "write_file", {"path": self.path, "text": _SPEC}),
                ToolCall("validate", "validate", {"path": self.path}),
            ),
            _text_reply("The design validates."),
        ])

        run_design(
            task="question", workspace=self.workspace, model=model,
            trajectory=Trajectory(self.run), catalog_path="contracts/contract_catalog.yml",
            catalog_sha256="0" * 64, environment_path=None, attempts=1, dry_run=True,
        )

        dry_run_prompt = model.messages[0][0]["content"]
        self.assertNotIn("submit", dry_run_prompt)
        self.assertIn('Once validate returns "valid": true', dry_run_prompt)
        real_prompt = prompts.design_messages(
            task="question", catalog_path="contracts/contract_catalog.yml",
            environment_path=None, method_path=None, inbox="inbox",
            attempts=1, followups=0,
        )[0]["content"]
        self.assertIn("call submit once on that same file", real_prompt)
        self.assertIn("- submit(path)", real_prompt)

    def test_a_dry_run_that_spends_its_budget_on_a_passing_design_is_told_so(self) -> None:
        """The closing notice must not suggest that a passing design failed.

        Nothing can be handed over in a dry run, and the notice for a failed
        attempt asks what was left unresolved, which led a model to report a
        design that had passed ten times as unconfirmed.
        """
        model = _Model([
            _tool_reply(
                ToolCall("catalog", "read_file",
                         {"path": "contracts/contract_catalog.yml"}),
                ToolCall("write", "write_file", {"path": self.path, "text": _SPEC}),
                ToolCall("validate", "validate", {"path": self.path}),
            ),
            _text_reply("The design validates."),
        ])

        run_design(
            task="question", workspace=self.workspace, model=model,
            trajectory=Trajectory(self.run), catalog_path="contracts/contract_catalog.yml",
            catalog_sha256="0" * 64, environment_path=None, attempts=1, dry_run=True,
        )

        notice = model.messages[1][-1]["content"]
        self.assertIn("the last file you validated passed", notice)
        self.assertNotIn("unresolved", notice)
        self.assertNotIn("Submit", notice)
        self.assertEqual(model.tool_sets[1], set())

    def test_a_spent_budget_is_reported_even_when_the_phase_succeeded(self) -> None:
        """Only the current phase's budget counts, not an earlier phase's."""
        trajectory = Trajectory(self.run)
        trajectory.record("meta", phase="design")
        trajectory.record("budget_exhausted", turn=3, tool="validate",
                          handover_pending=False)

        warning = agent_module._spent_budget_warning(trajectory.path)

        self.assertIsNotNone(warning)
        self.assertIn("validate budget was used up", warning)
        trajectory.record("meta", phase="interpret")
        self.assertIsNone(agent_module._spent_budget_warning(trajectory.path))

    def test_design_dry_run_refuses_a_submit_call_the_model_was_not_offered(self) -> None:
        """A model that calls submit anyway must not reach the cluster.

        Withholding ``submit`` from the tool schema is only a hint to the
        server; nothing stops a model from emitting the call regardless, so
        the dispatcher itself must refuse it.
        """
        model = _Model([
            _tool_reply(
                ToolCall("catalog", "read_file",
                         {"path": "contracts/contract_catalog.yml"}),
                ToolCall("write", "write_file", {"path": self.path, "text": _SPEC}),
                ToolCall("validate", "validate", {"path": self.path}),
            ),
            _tool_reply(ToolCall("submit", "submit", {"path": self.path})),
            _text_reply("The design validates."),
        ])

        outcome = run_design(
            task="question", workspace=self.workspace, model=model,
            trajectory=Trajectory(self.run), catalog_path="contracts/contract_catalog.yml",
            catalog_sha256="0" * 64, environment_path=None, attempts=1, dry_run=True,
        )

        self.assertIsNone(outcome["code"])
        self.assertEqual(outcome["validated_path"], self.path)
        submit_result = next(
            json.loads(event)
            for event in (self.run / "trajectory.jsonl").read_text().splitlines()
            if json.loads(event).get("tool") == "submit"
        )["result"]
        self.assertEqual(submit_result["kind"], "tool_not_offered")

    def test_initial_design_reads_the_catalog_before_writing(self) -> None:
        """Initial authoring must enforce the same contract boundary as a follow-up."""
        model = _Model([
            _tool_reply(ToolCall(
                "too-early", "write_file", {"path": self.path, "text": _SPEC}
            )),
            _tool_reply(
                ToolCall(
                    "catalog", "read_file",
                    {"path": "contracts/contract_catalog.yml"},
                ),
                ToolCall("write", "write_file", {"path": self.path, "text": _SPEC}),
                ToolCall("validate", "validate", {"path": self.path}),
            ),
            _text_reply("The design validates."),
        ])

        outcome = run_design(
            task="question", workspace=self.workspace, model=model,
            trajectory=Trajectory(self.run),
            catalog_path="contracts/contract_catalog.yml",
            catalog_sha256="0" * 64, environment_path=None,
            attempts=1, dry_run=True,
        )

        self.assertEqual(outcome["validated_path"], self.path)
        events = [
            json.loads(line)
            for line in (self.run / "trajectory.jsonl").read_text().splitlines()
        ]
        rejected = [
            event for event in events
            if event.get("tool") == "write_file"
            and "error" in event.get("result", {})
        ]
        self.assertEqual(len(rejected), 1)
        self.assertEqual(rejected[0]["result"]["kind"], "contracts_unread")

    def test_a_design_that_passes_on_its_last_attempt_can_still_be_submitted(self) -> None:
        """The budget bounds re-checking, not handing over a specification that passed."""
        model = _Model([
            _tool_reply(
                ToolCall("catalog", "read_file",
                         {"path": "contracts/contract_catalog.yml"}),
                ToolCall("write", "write_file", {"path": self.path, "text": _SPEC}),
                ToolCall("validate", "validate", {"path": self.path}),
            ),
            _tool_reply(ToolCall("submit", "submit", {"path": self.path})),
            _text_reply("Submitted."),
        ])

        # submit waits for the result folder the detached process would create.
        (self.root / "results" / "999").mkdir(parents=True)
        with (
            mock.patch.object(
                tools_module.subprocess, "Popen", return_value=_Process()),
            mock.patch.object(Workspace, "_new_code", return_value="999"),
        ):
            outcome = run_design(
                task="question", workspace=self.workspace, model=model,
                trajectory=Trajectory(self.run),
                catalog_path="contracts/contract_catalog.yml",
                catalog_sha256="0" * 64, environment_path=None, attempts=1,
            )

        self.assertIsNotNone(outcome["code"])
        events = [
            json.loads(line)
            for line in (self.run / "trajectory.jsonl").read_text().splitlines()
        ]
        exhausted = next(
            event for event in events if event["type"] == "budget_exhausted")
        self.assertTrue(exhausted["handover_pending"])

    def test_a_submitted_design_is_complete_without_a_closing_summary(self) -> None:
        """A reasoning model can burn its whole turn thinking and answer nothing.

        The experiment still reached the cluster, so the phase is complete and
        must not be reported as a failure.
        """
        model = _Model([
            _tool_reply(
                ToolCall("catalog", "read_file",
                         {"path": "contracts/contract_catalog.yml"}),
                ToolCall("write", "write_file", {"path": self.path, "text": _SPEC}),
                ToolCall("validate", "validate", {"path": self.path}),
            ),
            _tool_reply(ToolCall("submit", "submit", {"path": self.path})),
            _text_reply(""),
        ])

        (self.root / "results" / "999").mkdir(parents=True)
        with (
            mock.patch.object(
                tools_module.subprocess, "Popen", return_value=_Process()),
            mock.patch.object(Workspace, "_new_code", return_value="999"),
        ):
            outcome = run_design(
                task="question", workspace=self.workspace, model=model,
                trajectory=Trajectory(self.run),
                catalog_path="contracts/contract_catalog.yml",
                catalog_sha256="0" * 64, environment_path=None, attempts=1,
            )

        self.assertEqual(outcome["summary"], "")
        self.assertTrue(outcome["phase_complete"])
        self.assertIsNotNone(outcome["code"])

    def test_a_reasoning_only_turn_does_not_end_the_phase(self) -> None:
        """A turn with only reasoning -- no tool call, no answer -- is not an answer.

        The old loop read that empty turn as the closing answer and stopped,
        losing a phase that had done no work. Now the model is told what
        happened and spends another turn. This holds whether the server cut the
        turn off (``length``) or the model ended it itself mid-thought (``stop``).
        """
        model = _Model([
            _reasoning_only_reply("stop"),
            _tool_reply(
                ToolCall("catalog", "read_file",
                         {"path": "contracts/contract_catalog.yml"}),
                ToolCall("write", "write_file", {"path": self.path, "text": _SPEC}),
                ToolCall("validate", "validate", {"path": self.path}),
            ),
            _tool_reply(ToolCall("submit", "submit", {"path": self.path})),
            _text_reply("Submitted the comparison."),
        ])

        (self.root / "results" / "999").mkdir(parents=True)
        with (
            mock.patch.object(
                tools_module.subprocess, "Popen", return_value=_Process()),
            mock.patch.object(Workspace, "_new_code", return_value="999"),
        ):
            outcome = run_design(
                task="question", workspace=self.workspace, model=model,
                trajectory=Trajectory(self.run),
                catalog_path="contracts/contract_catalog.yml",
                catalog_sha256="0" * 64, environment_path=None, attempts=1,
            )

        self.assertEqual(outcome["summary"], "Submitted the comparison.")
        self.assertIsNotNone(outcome["code"])
        events = [
            json.loads(line)
            for line in (self.run / "trajectory.jsonl").read_text().splitlines()
        ]
        stalled = [event for event in events if event["type"] == "turn_stalled"]
        self.assertEqual(len(stalled), 1)
        self.assertEqual(stalled[0]["consecutive"], 1)
        self.assertEqual(stalled[0]["finish_reason"], "stop")
        self.assertEqual(stalled[0]["completion_tokens"], 4096)
        # Only the turn right after the stall is asked to skip its reasoning.
        self.assertEqual(model.thinking, [None, False, None, None])
        assistant = [event for event in events if event["type"] == "assistant"]
        self.assertEqual([event.get("thinking_disabled") for event in assistant],
                         [None, True, None, None])

    def test_a_stall_on_the_last_turn_still_gets_its_retry(self) -> None:
        """A model that reasons into the token ceiling on the last turn is not
        cut off by the turn ceiling before the nudge can take effect."""
        model = _Model([
            _reasoning_only_reply("length"),
            _tool_reply(ToolCall("record", "record", {})),
            _text_reply("Recorded."),
        ])
        handled = []

        def handler(name, arguments):
            handled.append(name)
            return {"recorded": True}

        summary, turns, events = agent_module._converse(
            [{"role": "user", "content": "question"}], model, self.workspace,
            Trajectory(self.run),
            [{"type": "function", "function": {"name": "record", "parameters": {}}}],
            max_turns=1, tool_handler=handler, require_done=True,
            done_when=lambda name, result: result.get("recorded") is True)

        self.assertEqual(handled, ["record"])
        self.assertEqual(summary, "Recorded.")
        self.assertEqual(model.thinking, [None, False, None])
        types = [json.loads(line)["type"]
                 for line in (self.run / "trajectory.jsonl").read_text().splitlines()]
        self.assertIn("stall_turn_granted", types)

    def test_a_model_that_only_ever_reasons_is_not_nudged_forever(self) -> None:
        """Each stalled turn is costly; a model ignoring the nudges is let go."""
        model = _Model([_reasoning_only_reply("stop")] * 20)

        outcome = run_design(
            task="question", workspace=self.workspace, model=model,
            trajectory=Trajectory(self.run),
            catalog_path="contracts/contract_catalog.yml",
            catalog_sha256="0" * 64, environment_path=None, attempts=1,
        )

        self.assertIsNone(outcome["code"])
        self.assertFalse(outcome["phase_complete"])
        events = [
            json.loads(line)
            for line in (self.run / "trajectory.jsonl").read_text().splitlines()
        ]
        stalled = [event for event in events if event["type"] == "turn_stalled"]
        self.assertEqual([event["consecutive"] for event in stalled], [1, 2, 3])

    def test_phase_account_does_not_cite_a_superseded_refusal(self) -> None:
        """An earlier failed attempt is not why a later, passing design stopped."""
        log = self.run / "trajectory.jsonl"
        events = [
            {"type": "tool_call", "tool": "validate", "result": {
                "valid": False,
                "errors": [{"stage": "methodology", "message": "M2.3: elastic CPU"}],
            }},
            {"type": "tool_call", "tool": "validate", "result": {
                "valid": True, "errors": [],
            }},
            {"type": "budget_exhausted", "turn": 3},
        ]
        log.write_text(
            "\n".join(json.dumps(event) for event in events) + "\n", encoding="utf-8"
        )

        lines = _phase_account(log, "design", {"summary": ""})

        self.assertNotIn("M2.3", " ".join(lines))
        self.assertIn("passed validation", " ".join(lines))

    def test_design_reads_the_method_contract_before_writing(self) -> None:
        """The handbook is a required read, not an optional reference."""
        method = self.root / "agent" / "handbook" / "handbook.md"
        method.parent.mkdir(parents=True, exist_ok=True)
        method.write_text("# Method contract\n\n- M1.1 state a refutable claim\n")
        workspace = Workspace(
            root=str(self.root), inbox="inbox",
            catalog_path="contracts/contract_catalog.yml",
            environment_path=None, method_path="agent/handbook/handbook.md",
            results_root=str(self.root / "results"), run_directory=self.run,
        )
        model = _Model([
            _tool_reply(
                ToolCall("catalog", "read_file",
                         {"path": "contracts/contract_catalog.yml"}),
                ToolCall("write", "write_file", {"path": self.path, "text": _SPEC}),
            ),
            _tool_reply(
                ToolCall("method", "read_file",
                         {"path": "agent/handbook/handbook.md"}),
                ToolCall("write", "write_file", {"path": self.path, "text": _SPEC}),
                ToolCall("validate", "validate", {"path": self.path}),
            ),
            _text_reply("The design validates."),
        ])

        outcome = run_design(
            task="question", workspace=workspace, model=model,
            trajectory=Trajectory(self.run),
            catalog_path="contracts/contract_catalog.yml",
            catalog_sha256="0" * 64, environment_path=None,
            method_path="agent/handbook/handbook.md", attempts=1, dry_run=True,
        )

        self.assertEqual(outcome["validated_path"], self.path)
        events = [
            json.loads(line)
            for line in (self.run / "trajectory.jsonl").read_text().splitlines()
        ]
        refused = [
            event for event in events
            if event.get("tool") == "write_file"
            and "error" in event.get("result", {})
        ]
        self.assertEqual(len(refused), 1)
        self.assertIn("handbook.md", str(refused[0]["result"]["missing"]))
        meta = next(event for event in events if event.get("type") == "meta")
        self.assertTrue(meta["method_present"])
        self.assertEqual(len(meta["method_sha256"]), 64)

    def test_one_handbook_chapter_does_not_stand_in_for_navigation(self) -> None:
        """A chapter read leaves the gate closed; the routing chapter opens it."""
        method = self.root / "agent" / "handbook" / "handbook.md"
        method.parent.mkdir(parents=True, exist_ok=True)
        method.write_text(
            "# Experiment Design Handbook\n\n"
            "## Navigation\n\nRead M1 for any claim.\n\n"
            "## M1. The claim\n\n- M1.1 state a refutable claim\n"
        )
        workspace = Workspace(
            root=str(self.root), inbox="inbox",
            catalog_path="contracts/contract_catalog.yml",
            environment_path=None,
            method_path="agent/handbook/handbook.md",
            results_root=str(self.root / "results"), run_directory=self.run,
        )
        model = _Model([
            _tool_reply(
                ToolCall("catalog", "read_file",
                         {"path": "contracts/contract_catalog.yml"}),
                ToolCall("chapter", "read_file",
                         {"path": "agent/handbook/handbook.md",
                          "section": "## M1. The claim"}),
                ToolCall("write", "write_file", {"path": self.path, "text": _SPEC}),
            ),
            _tool_reply(
                ToolCall("navigation", "read_file",
                         {"path": "agent/handbook/handbook.md",
                          "section": "## Navigation"}),
                ToolCall("write", "write_file", {"path": self.path, "text": _SPEC}),
                ToolCall("validate", "validate", {"path": self.path}),
            ),
            _text_reply("The design validates."),
        ])

        outcome = run_design(
            task="question", workspace=workspace, model=model,
            trajectory=Trajectory(self.run),
            catalog_path="contracts/contract_catalog.yml",
            catalog_sha256="0" * 64, environment_path=None,
            method_path="agent/handbook/handbook.md", attempts=1,
            dry_run=True,
        )

        self.assertEqual(outcome["validated_path"], self.path)
        events = [
            json.loads(line)
            for line in (self.run / "trajectory.jsonl").read_text().splitlines()
        ]
        refused = [
            event for event in events
            if event.get("tool") == "write_file"
            and "error" in event.get("result", {})
        ]
        self.assertEqual(len(refused), 1)
        missing = str(refused[0]["result"]["missing"])
        self.assertIn("handbook.md", missing)
        self.assertIn("Navigation", missing)

    def test_interpretation_cannot_finish_without_question_coverage(self) -> None:
        assessment = {
            "question": "is it faster?", "status": "settled", "conclusion": "no",
            "evidence": "latency is higher", "missing": "",
        }
        model = _Model([
            _text_reply("A premature answer."),
            _evidence_record_reply("record", _record_arguments([assessment])),
            _text_reply(_interpretation_text()),
        ])

        outcome = run_interpret(
            task="question", report_path=_REPORT_PATH,
            specification=_SPEC, workspace=self.workspace, model=model,
            trajectory=Trajectory(self.run),
            result_contract_path=_RESULT_CONTRACT_PATH,
            followups=0, environment_path=None, attempts=1,
        )

        self.assertEqual(outcome["summary"], _interpretation_text())
        self.assertTrue(outcome["phase_complete"])
        events = [json.loads(line) for line in (self.run / "trajectory.jsonl").read_text().splitlines()]
        self.assertTrue(any(event["type"] == "completion_rejected" for event in events))

    def test_interpretation_requires_deterministic_comparison_quality(self) -> None:
        benchmarking = self.root / "results" / "old" / "report" / "benchmarking.md"
        benchmarking.write_text("""\
#### Per Phase
| phase | experiment_run | client | Geo Times [s] |
|:--|--:|--:|--:|
| postgresql-1-1-1 | 1 | 1 | 2.0 |
| postgresql-1-2-1 | 2 | 1 | 2.1 |
| postgresql-1-3-1 | 3 | 1 | 2.2 |

### Latency of Timer Execution [ms]
| Queries | postgresql-1-1-1-1-1 |
|:--|--:|
| First (TPC-H Q1) | 10 |
""")
        assessment = {
            "question": "is it stable?", "status": "settled",
            "conclusion": "yes", "evidence": "three similar repetitions",
            "missing": "", "evidence_paths": [_REPORT_PATH, str(benchmarking)],
        }
        quality = {
            "query_coverage": "complete",
            "whole_workload_throughput": "comparable",
            "suspect_repetitions": [],
        }
        accepted = _record_arguments([assessment], comparison_quality=quality)
        model = _Model([
            _evidence_record_reply("too-early", accepted),
            _tool_reply(ToolCall(
                "quality", "assess_comparison_quality", {"path": str(benchmarking)}
            )),
            _tool_reply(ToolCall("record", "record_interpretation", accepted)),
            _text_reply(_interpretation_text()),
        ])

        outcome = run_interpret(
            task="question", report_path=_REPORT_PATH, specification=_SPEC,
            workspace=self.workspace, model=model, trajectory=Trajectory(self.run),
            result_contract_path=_RESULT_CONTRACT_PATH, followups=0,
            environment_path=None,
        )

        self.assertEqual(outcome["comparison_quality"]["query_coverage"], "complete")
        events = [
            json.loads(line)
            for line in (self.run / "trajectory.jsonl").read_text().splitlines()
        ]
        rejected = [
            event for event in events
            if event.get("tool") == "record_interpretation"
            and "error" in event.get("result", {})
        ]
        self.assertEqual(len(rejected), 1)

    def test_a_report_without_comparison_tables_is_assessed_not_blocked(self) -> None:
        """YCSB's benchmarker writes no per-query tables; the record must stay reachable."""
        benchmarking = self.root / "results" / "old" / "report" / "benchmarking.md"
        benchmarking.write_text("""\
#### Per Phase

| DBMS | phase | pod_count | [OVERALL].Throughput(ops/sec) |
|:--|:--|--:|--:|
| postgresql-1-1-1 | postgresql-1-1-1 | 1 | 999.86 |
| postgresql-1-1-2 | postgresql-1-1-2 | 2 | 1999.39 |
""")
        assessment = {
            "question": "does latency rise with load?", "status": "settled",
            "conclusion": "yes", "evidence": "the 99th percentile grows",
            "missing": "", "evidence_paths": [_REPORT_PATH, str(benchmarking)],
        }
        quality = {
            "query_coverage": "not_applicable",
            "whole_workload_throughput": "not_applicable",
            "suspect_repetitions": [],
        }
        claims = {
            "ordered_sweeps": [{
                "factor": "concurrency",
                "context": {"system": "PostgreSQL"},
                "metric": "[OVERALL].Throughput(ops/sec)",
                "shape": "rises_throughout",
                "turning_level": None,
            }],
            "categorical_comparisons": [],
        }
        accepted = _record_arguments(
            [assessment], comparison_quality=quality, result_claims=claims
        )
        model = _Model([
            _evidence_record_reply("too-early", accepted),
            _tool_reply(ToolCall(
                "quality", "assess_comparison_quality", {"path": str(benchmarking)}
            )),
            _tool_reply(ToolCall("record", "record_interpretation", accepted)),
            _text_reply(_interpretation_text()),
        ])

        outcome = run_interpret(
            task="question", report_path=_REPORT_PATH, specification=_SPEC,
            workspace=self.workspace, model=model, trajectory=Trajectory(self.run),
            result_contract_path=_RESULT_CONTRACT_PATH, followups=0,
            environment_path=None,
        )

        self.assertTrue(outcome["phase_complete"])
        self.assertEqual(
            outcome["comparison_quality"]["query_coverage"], "not_applicable")

    def test_a_false_plateau_from_the_model_never_reaches_the_record(self) -> None:
        """The incident's false plateau must not survive into the filed claims."""
        benchmarking = self.root / "results" / "old" / "report" / "benchmarking.md"
        benchmarking.write_text("""\
#### Per Phase

| phase | experiment_run | pod_count | [OVERALL].Throughput(ops/sec) |
|:--|--:|--:|--:|
| postgresql-1-1-1 | 1 | 16 | 25000 |
| postgresql-1-2-1 | 2 | 16 | 27000 |
| postgresql-1-3-1 | 3 | 16 | 26000 |
| postgresql-1-1-2 | 1 | 32 | 52000 |
| postgresql-1-2-2 | 2 | 32 | 54000 |
| postgresql-1-3-2 | 3 | 32 | 56000 |

""" + _per_connection(
            _equal_pods("postgresql-1-1-1", 25000, 16)
            + _equal_pods("postgresql-1-2-1", 27000, 16)
            + _equal_pods("postgresql-1-3-1", 26000, 16)
            + _equal_pods("postgresql-1-1-2", 52000, 32)
            + _equal_pods("postgresql-1-2-2", 54000, 32)
            + _equal_pods("postgresql-1-3-2", 56000, 32)
        ))
        assessment = {
            "question": "did throughput saturate?", "status": "settled",
            "conclusion": "no", "evidence": "the mean more than doubled",
            "missing": "", "evidence_paths": [_REPORT_PATH, str(benchmarking)],
        }
        correct_claims = {
            "ordered_sweeps": [{
                "factor": "concurrency",
                "context": {},
                "metric": "[OVERALL].Throughput(ops/sec)",
                "shape": "rises_throughout",
                "turning_level": None,
            }],
            "categorical_comparisons": [],
        }
        wrong_claims = json.loads(json.dumps(correct_claims))
        wrong_claims["ordered_sweeps"][0]["shape"] = "saturates_at_level"
        wrong_claims["ordered_sweeps"][0]["turning_level"] = 16.0
        quality = {
            "query_coverage": "not_applicable",
            "whole_workload_throughput": "not_applicable",
            "suspect_repetitions": [],
        }
        wrong = _record_arguments(
            [assessment], comparison_quality=quality, result_claims=wrong_claims
        )
        accepted = _record_arguments(
            [assessment], comparison_quality=quality, result_claims=correct_claims
        )
        self.assertNotEqual(wrong, accepted)
        model = _Model([
            _evidence_record_reply("too-early", wrong),
            _tool_reply(ToolCall(
                "characterize", "assess_comparison_quality", {"path": str(benchmarking)}
            )),
            _tool_reply(ToolCall("wrong", "record_interpretation", wrong)),
            _text_reply(_interpretation_text()),
        ])

        outcome = run_interpret(
            task="did throughput saturate?", report_path=_REPORT_PATH,
            specification=_YCSB_SPEC.replace("rounds: [1, 2]", "rounds: [16, 32]"),
            workspace=self.workspace, model=model, trajectory=Trajectory(self.run),
            result_contract_path=_RESULT_CONTRACT_PATH, followups=0,
            environment_path=None,
        )

        # The model asserted a plateau; what gets filed is what was measured.
        self.assertEqual(
            outcome["result_claims"]["ordered_sweeps"][0]["shape"],
            "rises_throughout",
        )
        self.assertIsNone(
            outcome["result_claims"]["ordered_sweeps"][0]["turning_level"])

    def test_an_empty_record_call_is_named_as_such(self) -> None:
        """A call that carries nothing must not be reported as a field mismatch."""
        assessment = {
            "question": "is it faster?", "status": "settled", "conclusion": "yes",
            "evidence": "the measured latency is lower", "missing": "",
        }
        model = _Model([
            _evidence_record_reply("empty", {}),
            _tool_reply(ToolCall("empty", "record_interpretation", {})),
            _tool_reply(ToolCall(
                "full", "record_interpretation", _record_arguments([assessment])
            )),
            _text_reply(_interpretation_text()),
        ])

        run_interpret(
            task="is it faster?", report_path=_REPORT_PATH, specification=_SPEC,
            workspace=self.workspace, model=model, trajectory=Trajectory(self.run),
            result_contract_path=_RESULT_CONTRACT_PATH, followups=0,
            environment_path=None,
        )

        events = [
            json.loads(line)
            for line in (self.run / "trajectory.jsonl").read_text().splitlines()
        ]
        refusals = [
            event["result"]["kind"] for event in events
            if event.get("tool") == "record_interpretation"
            and "error" in event.get("result", {})
        ]
        self.assertTrue(refusals)
        self.assertEqual(refusals[0], "no_arguments")

    def test_a_disputed_claim_is_filed_beside_the_measured_one(self) -> None:
        """Disagreement belongs on the record, not in a refusal loop."""
        assessment = {
            "question": "is it faster?", "status": "settled", "conclusion": "yes",
            "evidence": "the measured latency is lower", "missing": "",
        }
        disputes = [{
            "claim": "concurrency sweep, throughput",
            "reason": "one repetition did no work, so the level means are pooled zeros",
        }]
        arguments = {**_record_arguments([assessment]), "disputes": disputes}
        model = _Model([
            _evidence_record_reply("record", arguments),
            _tool_reply(ToolCall("record", "record_interpretation", arguments)),
            _text_reply(_interpretation_text()),
        ])

        outcome = run_interpret(
            task="is it faster?", report_path=_REPORT_PATH, specification=_SPEC,
            workspace=self.workspace, model=model, trajectory=Trajectory(self.run),
            result_contract_path=_RESULT_CONTRACT_PATH, followups=0,
            environment_path=None,
        )

        self.assertEqual(outcome["result_claims"]["disputes"], disputes)

    def test_a_stalled_repair_stops_costing_the_whole_interpretation(self) -> None:
        """A usable verdict must survive a structural rule the model cannot satisfy."""
        assessment = {
            "question": "is it faster?", "status": "settled", "conclusion": "yes",
            "evidence": "the measured latency is lower", "missing": "",
        }
        # Structurally wrong in a way the model never repairs: a finish that also
        # names a follow-up goal.
        broken = _record_arguments([assessment], follow_up={
            "action": "finish",
            "rationale": "the current result is sufficient",
            "unresolved_question": "whether it holds at 64 clients",
            "experiment_goal": "extend the sweep",
            "target_queries": [],
            "workload_scope": "parent",
            "cost_rationale": "One more round.",
        })
        replies = [_evidence_record_reply("first", broken)]
        for index in range(agent_module._InterpretationGate.MAX_REPAIR_ROUNDS):
            replies.append(
                _tool_reply(ToolCall(f"try-{index}", "record_interpretation", broken)))
        replies.append(_text_reply(_interpretation_text()))
        model = _Model(replies)

        outcome = run_interpret(
            task="is it faster?", report_path=_REPORT_PATH, specification=_SPEC,
            workspace=self.workspace, model=model, trajectory=Trajectory(self.run),
            result_contract_path=_RESULT_CONTRACT_PATH, followups=0,
            environment_path=None,
        )

        self.assertEqual(
            outcome["hypothesis_verdict"]["status"], "inconclusive")
        stalled = outcome["incomplete_record"]
        self.assertEqual(stalled["rounds"],
                         agent_module._InterpretationGate.MAX_REPAIR_ROUNDS)
        self.assertEqual(list(stalled["omitted"]), ["follow_up"])
        self.assertIn("finish", stalled["omitted"]["follow_up"])
        # The parts that passed are filed; the one that failed is left out.
        self.assertEqual(len(outcome["question_assessments"]), 1)
        self.assertEqual(outcome["followup_decision"]["experiment_goal"], "")
        self.assertIn("Incomplete record", outcome["summary"])
        summary = yaml.safe_load(
            (self.root / "results" / "old" / agent_module._AGENT_SUMMARY_NAME)
            .read_text())
        self.assertEqual(summary["incomplete_record"], stalled)

    def test_a_stalled_repair_drops_single_entries_not_whole_sections(self) -> None:
        """One bad observation used to cost every observation and then every
        claim; now each entry stands or falls alone (#1112)."""
        good = {"question": "is it faster?", "status": "settled", "conclusion": "yes",
                "evidence": "the measured throughput", "missing": ""}
        bad = {"question": "does it scale?", "status": "maybe", "conclusion": "c",
               "evidence": "e", "missing": ""}
        wrong_value = {**_OBSERVATION, "id": "o2", "value": 9999.0}
        claims = [
            {**_CLAIM, "id": "c1"},
            {**_CLAIM, "id": "c2", "derived_from": ["o2"]},
            # Answers the failing question: kept, with that question's text.
            {**_CLAIM, "id": "c3", "question": 1},
        ]
        broken = _record_arguments([good, bad], observations=[dict(_OBSERVATION), wrong_value],
                                   claims=claims)
        replies = [_evidence_record_reply("first", broken)]
        for index in range(agent_module._InterpretationGate.MAX_REPAIR_ROUNDS):
            replies.append(
                _tool_reply(ToolCall(f"try-{index}", "record_interpretation", broken)))
        replies.append(_text_reply(_interpretation_text()))

        outcome = run_interpret(
            task="is it faster?", report_path=_REPORT_PATH, specification=_SPEC,
            workspace=self.workspace, model=_Model(replies), trajectory=Trajectory(self.run),
            result_contract_path=_RESULT_CONTRACT_PATH, followups=0,
            environment_path=None,
        )

        stalled = outcome["incomplete_record"]
        self.assertEqual(stalled["omitted"], {})
        self.assertEqual(sorted(stalled["dropped"]), ["claims", "observations", "questions"])
        self.assertIn("observations[1]", stalled["dropped"]["observations"][0])
        self.assertIn("o2", stalled["dropped"]["claims"][0])
        self.assertIn("questions[1].status", stalled["dropped"]["questions"][0])
        self.assertEqual([entry["question"] for entry in outcome["question_assessments"]],
                         ["is it faster?"])
        summary = yaml.safe_load(
            (self.root / "results" / "old" / agent_module._AGENT_SUMMARY_NAME).read_text())
        self.assertEqual([entry["id"] for entry in summary["observations"]], ["o1"])
        self.assertEqual([(claim["id"], claim["question"]) for claim in summary["claims"]],
                         [("c1", "is it faster?"), ("c3", "does it scale?")])
        self.assertEqual(summary["incomplete_record"], stalled)
        self.assertIn("single entries of `observations`", outcome["summary"])

    def test_a_stalled_repair_still_omits_a_section_with_no_entry_left(self) -> None:
        good = {"question": "is it faster?", "status": "settled", "conclusion": "yes",
                "evidence": "the measured throughput", "missing": ""}
        broken = _record_arguments([good], observations=[{**_OBSERVATION, "value": 9999.0}])
        replies = [_evidence_record_reply("first", broken)]
        for index in range(agent_module._InterpretationGate.MAX_REPAIR_ROUNDS):
            replies.append(
                _tool_reply(ToolCall(f"try-{index}", "record_interpretation", broken)))
        replies.append(_text_reply(_interpretation_text()))

        outcome = run_interpret(
            task="is it faster?", report_path=_REPORT_PATH, specification=_SPEC,
            workspace=self.workspace, model=_Model(replies), trajectory=Trajectory(self.run),
            result_contract_path=_RESULT_CONTRACT_PATH, followups=0,
            environment_path=None,
        )

        stalled = outcome["incomplete_record"]
        # Nothing left to file: the section is omitted, and its one claim with it.
        self.assertEqual(sorted(stalled["omitted"]), ["claims", "observations"])
        self.assertEqual(len(stalled["dropped"]["claims"]), 1)

    def _record_refusals(self) -> list[dict]:
        """Return the record_interpretation results the trajectory logged, in order."""
        events = [json.loads(line)
                  for line in (self.run / "trajectory.jsonl").read_text().splitlines()]
        return [event["result"] for event in events
                if event.get("tool") == "record_interpretation"]

    def test_a_refusal_names_every_failing_part_at_once(self) -> None:
        """One part per round let the repair budget run out on parts the model
        was never told about (#1112)."""
        assessment = {
            "question": "is it faster?", "status": "settled", "conclusion": "yes",
            "evidence": "the measured latency is lower", "missing": "",
        }
        broken = {**_record_arguments([assessment], follow_up={"action": "maybe"}),
                  "disputes": "none"}
        model = _Model([
            _evidence_record_reply("first", broken),
            _tool_reply(ToolCall("repaired", "record_interpretation",
                                 _record_arguments([assessment]))),
            _text_reply(_interpretation_text()),
        ])

        outcome = run_interpret(
            task="is it faster?", report_path=_REPORT_PATH, specification=_SPEC,
            workspace=self.workspace, model=model, trajectory=Trajectory(self.run),
            result_contract_path=_RESULT_CONTRACT_PATH, followups=0,
            environment_path=None,
        )

        refusal = self._record_refusals()[0]
        # The first part keeps the refusal's own kind; the others follow it.
        self.assertEqual(refusal["kind"], "invalid_disputes")
        self.assertEqual([entry["field"] for entry in refusal["also_refused"]], ["follow_up"])
        self.assertTrue(all(entry["error"] for entry in refusal["also_refused"]))
        self.assertIsNone(outcome.get("incomplete_record"))

    def test_a_verdict_refusal_also_names_the_failing_parts(self) -> None:
        assessment = {
            "question": "is it faster?", "status": "settled", "conclusion": "yes",
            "evidence": "the measured latency is lower", "missing": "",
        }
        broken = _record_arguments([assessment])
        broken = {**broken, "disputes": "none",
                  "hypothesis_verdict": {**broken["hypothesis_verdict"], "evidence_paths": []}}
        model = _Model([
            _evidence_record_reply("first", broken),
            _tool_reply(ToolCall("repaired", "record_interpretation",
                                 _record_arguments([assessment]))),
            _text_reply(_interpretation_text()),
        ])

        run_interpret(
            task="is it faster?", report_path=_REPORT_PATH, specification=_SPEC,
            workspace=self.workspace, model=model, trajectory=Trajectory(self.run),
            result_contract_path=_RESULT_CONTRACT_PATH, followups=0,
            environment_path=None,
        )

        refusal = self._record_refusals()[0]
        self.assertIn("evidence_paths", refusal["error"])
        self.assertEqual([entry["field"] for entry in refusal["also_refused"]], ["disputes"])

    def test_a_call_decoded_from_text_says_so_beside_its_result(self) -> None:
        assessment = {
            "question": "is it faster?", "status": "settled", "conclusion": "yes",
            "evidence": "the measured latency is lower", "missing": "",
        }
        arguments = _record_arguments([assessment])
        model = _Model([
            _tool_reply(
                ToolCall("report", "read_file", {"path": _REPORT_PATH}),
                ToolCall("contract", "read_file", {"path": _RESULT_CONTRACT_PATH}),
                ToolCall("decoded", "record_interpretation", arguments, restored=["questions"],
                         undecoded=["disputes: text that is not valid JSON"]),
            ),
            _text_reply(_interpretation_text()),
        ])

        run_interpret(
            task="is it faster?", report_path=_REPORT_PATH, specification=_SPEC,
            workspace=self.workspace, model=model, trajectory=Trajectory(self.run),
            result_contract_path=_RESULT_CONTRACT_PATH, followups=0,
            environment_path=None,
        )

        decoded = [result for result in self._record_refusals() if "decoded_from_text" in result]
        self.assertEqual(len(decoded), 1)
        self.assertEqual(decoded[0]["decoded_from_text"]["arguments"], ["questions"])
        self.assertTrue(decoded[0]["recorded"])
        self.assertEqual(decoded[0]["sent_as_text"]["arguments"],
                         ["disputes: text that is not valid JSON"])

    def test_a_stalled_repair_never_waives_the_evidence_reads(self) -> None:
        """Refusing long enough must not turn an unread verdict into a recorded one."""
        assessment = {
            "question": "is it faster?", "status": "settled", "conclusion": "yes",
            "evidence": "the measured latency is lower", "missing": "",
        }
        record = _record_arguments([assessment])
        model = _Model([
            _tool_reply(ToolCall(f"try-{index}", "record_interpretation", record))
            for index in range(agent_module._InterpretationGate.MAX_REPAIR_ROUNDS + 1)
        ] + [_text_reply("I could not record this.")] * 30)

        with self.assertRaises(agent_module.InterpretationIncomplete):
            run_interpret(
                task="is it faster?", report_path=_REPORT_PATH, specification=_SPEC,
                workspace=self.workspace, model=model, trajectory=Trajectory(self.run),
                result_contract_path=_RESULT_CONTRACT_PATH, followups=0,
                environment_path=None,
            )

    def test_a_stalled_repair_never_waives_the_verdict_evidence(self) -> None:
        """A verdict without read evidence from its own result stays refused."""
        assessment = {
            "question": "is it faster?", "status": "settled", "conclusion": "yes",
            "evidence": "the measured latency is lower", "missing": "",
        }
        unread = "results/old/report/execution.md"
        (self.root / unread).write_text("### Per Phase\n\nMeasured evidence.\n")
        outside = "results/other/report/index.md"
        (self.root / outside).parent.mkdir(parents=True)
        (self.root / outside).write_text(_REPORT)
        verdicts = {
            "no evidence cited": {"status": "supported", "conclusion": "faster"},
            "evidence never read": {
                "status": "supported", "conclusion": "faster",
                "evidence_paths": [unread],
            },
            "evidence from another result": {
                "status": "supported", "conclusion": "faster",
                "evidence_paths": [outside],
            },
        }
        for case, verdict in verdicts.items():
            with self.subTest(case):
                record = _record_arguments([assessment], hypothesis_verdict=verdict)
                model = _Model(
                    [_evidence_record_reply("first", record)] + [
                        _tool_reply(ToolCall(
                            f"try-{index}", "record_interpretation", record))
                        for index in range(
                            agent_module._InterpretationGate.MAX_REPAIR_ROUNDS)
                    ] + [_text_reply("I could not record this.")] * 30)

                with self.assertRaises(agent_module.InterpretationIncomplete):
                    run_interpret(
                        task="is it faster?", report_path=_REPORT_PATH,
                        specification=_SPEC, workspace=self.workspace, model=model,
                        trajectory=Trajectory(self.run),
                        result_contract_path=_RESULT_CONTRACT_PATH, followups=0,
                        environment_path=None,
                    )

    def test_an_incomplete_record_never_starts_a_follow_up(self) -> None:
        """Cluster time is not spent on a record the harness could not fully check."""
        # Structurally wrong in a way the model never repairs: a settled question
        # that still lists missing evidence.
        broken = _record_arguments([{
            "question": "is it faster?", "status": "settled", "conclusion": "yes",
            "evidence": "the measured latency is lower", "missing": "a larger scale",
        }], follow_up={
            "action": "followup", "rationale": "the catalog exposes a CPU sweep",
            "unresolved_question": "what causes degradation?",
            "experiment_goal": "vary CPU at fixed memory",
            "target_queries": [], "workload_scope": "parent",
            "cost_rationale": "The mechanism requires the complete workload.",
        })
        # No follow-up authoring turns are scripted: starting one would run out
        # of replies rather than pass silently.
        model = _Model([_evidence_record_reply("first", broken)] + [
            _tool_reply(ToolCall(f"try-{index}", "record_interpretation", broken))
            for index in range(agent_module._InterpretationGate.MAX_REPAIR_ROUNDS - 1)
        ] + [_text_reply(_interpretation_text())])

        outcome = run_interpret(
            task="is it faster?", report_path=_REPORT_PATH, specification=_SPEC,
            workspace=self.workspace, model=model, trajectory=Trajectory(self.run),
            result_contract_path=_RESULT_CONTRACT_PATH, followups=1,
            environment_path=None,
        )

        self.assertEqual(list(outcome["incomplete_record"]["omitted"]), ["questions"])
        self.assertEqual(outcome["question_assessments"], [])
        self.assertEqual(outcome["followup_decision"]["action"], "finish")
        self.assertIsNone(outcome["code"])
        self.assertTrue(outcome["phase_complete"])
        summary = yaml.safe_load(
            (self.root / "results" / "old" / agent_module._AGENT_SUMMARY_NAME)
            .read_text())
        self.assertEqual(summary["unresolved_question"], "what causes degradation?")

    def test_the_withheld_throughput_notice_survives_an_incomplete_record(self) -> None:
        """The harness's qualification does not depend on the model's record passing."""
        benchmarking = self.root / "results" / "old" / "report" / "benchmarking.md"
        benchmarking.write_text(
            _false_peak_report([(2000.0, 1000.0), (1000.0, 2000.0)]))
        broken = _record_arguments([{
            "question": "what is the throughput?", "status": "settled",
            "conclusion": "it peaks at two clients", "evidence": "the summed rates",
            "missing": "a larger sweep",
        }])
        model = _Model([_tool_reply(
            ToolCall("report", "read_file", {"path": _REPORT_PATH}),
            ToolCall("contract", "read_file", {"path": _RESULT_CONTRACT_PATH}),
            ToolCall("assess", "assess_comparison_quality", {"path": str(benchmarking)}),
            ToolCall("first", "record_interpretation", broken),
        )] + [
            _tool_reply(ToolCall(f"try-{index}", "record_interpretation", broken))
            for index in range(agent_module._InterpretationGate.MAX_REPAIR_ROUNDS - 1)
        ] + [_text_reply(_interpretation_text())])

        outcome = run_interpret(
            task="what is the throughput?", report_path=_REPORT_PATH,
            specification=_FALSE_PEAK_SPEC, workspace=self.workspace, model=model,
            trajectory=Trajectory(self.run), result_contract_path=_RESULT_CONTRACT_PATH,
            followups=0, environment_path=None,
        )

        self.assertEqual(list(outcome["incomplete_record"]["omitted"]), ["questions"])
        self.assertIn("Throughput claims withheld by the harness", outcome["summary"])
        self.assertIn("Incomplete record", outcome["summary"])
        self.assertEqual(
            [claim["metric"] for claim in outcome["result_claims"]["withheld_claims"]],
            ["[OVERALL].Throughput(ops/sec)"],
        )

    def test_the_withheld_throughput_restriction_is_handed_on(self) -> None:
        """A 'supported' verdict on a withheld peak reaches later phases qualified."""
        benchmarking = self.root / "results" / "old" / "report" / "benchmarking.md"
        benchmarking.write_text(
            _false_peak_report([(2000.0, 1000.0), (1000.0, 2000.0)]))
        record = _record_arguments([{
            "question": "where does throughput peak?", "status": "partial",
            "conclusion": "it peaks at two clients", "evidence": "the summed rates",
            "missing": "a wider client sweep",
        }], hypothesis_verdict={
            "status": "supported", "conclusion": "throughput peaks at two clients",
            "evidence_paths": [_REPORT_PATH],
        }, follow_up={
            "action": "followup", "rationale": "the peak should be located precisely",
            "unresolved_question": "where exactly does throughput peak?",
            "experiment_goal": "sweep clients more finely around two",
            "target_queries": [], "workload_scope": "parent",
            "cost_rationale": "The complete workload exposes the peak.",
        })
        model = _Model([
            _tool_reply(
                ToolCall("report", "read_file", {"path": _REPORT_PATH}),
                ToolCall("contract", "read_file", {"path": _RESULT_CONTRACT_PATH}),
                ToolCall(
                    "assess", "assess_comparison_quality", {"path": str(benchmarking)}),
                ToolCall("record", "record_interpretation", record),
            ),
            _text_reply(_interpretation_text()),
            _text_reply("No follow-up was written."),
        ])

        run_interpret(
            task="where does throughput peak?", report_path=_REPORT_PATH,
            specification=_FALSE_PEAK_SPEC, workspace=self.workspace, model=model,
            trajectory=Trajectory(self.run), result_contract_path=_RESULT_CONTRACT_PATH,
            followups=1, environment_path=None, attempts=1, dry_run=True,
        )

        # The harness does not overrule the model's verdict; it files the
        # restriction beside it for the next experiment in the lineage...
        summary = yaml.safe_load(
            (self.root / "results" / "old" / agent_module._AGENT_SUMMARY_NAME)
            .read_text())
        self.assertEqual(summary["verdict"]["status"], "supported")
        self.assertIn("50%", summary["measurement_restriction"])
        # ...and the follow-up author of this very run reads it too.
        author_prompt = "\n".join(
            str(message.get("content", ""))
            for exchange in model.messages
            for message in exchange
            if "Approved follow-up decision" in str(message.get("content", ""))
        )
        self.assertIn("Throughput claims withheld by the harness", author_prompt)

    def test_empty_calls_count_once_toward_the_repair_limit(self) -> None:
        """Two empty calls must not bring the next faulty record within one refusal."""
        broken = _record_arguments([{
            "question": "is it faster?", "status": "settled", "conclusion": "yes",
            "evidence": "the measured latency is lower", "missing": "a larger scale",
        }])
        model = _Model([
            _evidence_record_reply("empty", {}),
            _tool_reply(ToolCall("empty-again", "record_interpretation", {})),
            _tool_reply(ToolCall("broken", "record_interpretation", broken)),
            _tool_reply(ToolCall("broken-again", "record_interpretation", broken)),
            _text_reply(_interpretation_text()),
        ])

        outcome = run_interpret(
            task="is it faster?", report_path=_REPORT_PATH, specification=_SPEC,
            workspace=self.workspace, model=model, trajectory=Trajectory(self.run),
            result_contract_path=_RESULT_CONTRACT_PATH, followups=0,
            environment_path=None,
        )

        self.assertEqual(outcome["incomplete_record"]["rounds"],
                         agent_module._InterpretationGate.MAX_REPAIR_ROUNDS)

    def test_a_missing_prerequisite_does_not_use_up_a_repair_try(self) -> None:
        """A record refused for a missing read is never waived; counting it left
        copy 5 of the pg_duckdb study three tries to repair its questions."""
        broken = _record_arguments([{
            "question": "is it faster?", "status": "settled", "conclusion": "yes",
            "evidence": "the measured latency is lower", "missing": "a larger scale",
        }])
        model = _Model([
            _tool_reply(ToolCall("too-early", "record_interpretation", broken)),
            _evidence_record_reply("broken", broken),
        ] + [
            _tool_reply(ToolCall(f"again-{index}", "record_interpretation", broken))
            for index in range(agent_module._InterpretationGate.MAX_REPAIR_ROUNDS - 1)
        ] + [_text_reply(_interpretation_text())])

        outcome = run_interpret(
            task="question", report_path=_REPORT_PATH, specification=_SPEC,
            workspace=self.workspace, model=model, trajectory=Trajectory(self.run),
            result_contract_path=_RESULT_CONTRACT_PATH, followups=0,
            environment_path=None,
        )

        self.assertEqual(outcome["incomplete_record"]["rounds"],
                         agent_module._InterpretationGate.MAX_REPAIR_ROUNDS)
        kinds = [
            event["result"].get("kind") for event in self._run_events()
            if event.get("tool") == "record_interpretation"
            and "error" in event.get("result", {})
        ]
        self.assertEqual(len(kinds), agent_module._InterpretationGate.MAX_REPAIR_ROUNDS)
        self.assertEqual(kinds[0], "inputs_unread")

    def test_an_interpretation_that_never_records_fails_readably(self) -> None:
        """Running out of turns must report the phase, not break on a missing field."""
        model = _Model([_text_reply("I could not record this.")] * 30)

        with self.assertRaises(agent_module.InterpretationIncomplete):
            run_interpret(
                task="question", report_path=_REPORT_PATH, specification=_SPEC,
                workspace=self.workspace, model=model, trajectory=Trajectory(self.run),
                result_contract_path=_RESULT_CONTRACT_PATH, followups=0,
                environment_path=None,
            )

    def test_an_object_where_a_word_belongs_is_refused_not_a_crash(self) -> None:
        """Nex-N2.5-mini sent each question's validity as {scope, evidence_paths};
        the membership test raised on the unhashable dict and killed the phase.
        A list is unhashable too, wherever a closed set of words is expected."""
        assessment = {
            "question": "is it faster?", "status": "settled", "conclusion": "yes",
            "evidence": "the measured latency is lower", "missing": "",
        }
        valid = _record_arguments([assessment])
        object_validity = _record_arguments([{
            **assessment,
            "validity": {"scope": "Q1 only", "evidence_paths": [_REPORT_PATH]},
        }])
        list_action = {**valid, "follow_up": {**valid["follow_up"], "action": ["finish"]}}
        list_status = {**valid, "hypothesis_verdict": {
            **valid["hypothesis_verdict"], "status": ["inconclusive"]}}
        model = _Model([
            _evidence_record_reply("object", object_validity),
            _tool_reply(ToolCall("list", "record_interpretation", list_action)),
            _tool_reply(ToolCall("status", "record_interpretation", list_status)),
            _tool_reply(ToolCall("valid", "record_interpretation", valid)),
            _text_reply(_interpretation_text()),
        ])

        outcome = run_interpret(
            task="is it faster?", report_path=_REPORT_PATH, specification=_SPEC,
            workspace=self.workspace, model=model, trajectory=Trajectory(self.run),
            result_contract_path=_RESULT_CONTRACT_PATH, followups=0,
            environment_path=None,
        )

        self.assertTrue(outcome["phase_complete"])
        self.assertIsNone(outcome["incomplete_record"])
        refusals = [
            event["result"]["error"]
            for event in map(json.loads, (self.run / "trajectory.jsonl").read_text().splitlines())
            if event["type"] == "tool_call" and event["tool"] == "record_interpretation"
            and "error" in event["result"]
        ]
        self.assertEqual(refusals, [
            "questions[0].validity must be one word: invalid, limited, supported",
            "follow_up.action must be finish or followup",
            "hypothesis_verdict needs a status that is one of inconclusive, invalid, "
            "refuted, supported, and a non-empty conclusion",
        ])

    def test_a_record_accepted_on_the_last_turn_still_gets_its_closing_answer(self) -> None:
        """Without the closing text the phase counted as incomplete, and the Job
        that ran it failed although the verdict had been recorded."""
        assessment = {
            "question": "is it faster?", "status": "settled", "conclusion": "yes",
            "evidence": "the measured latency is lower", "missing": "",
        }
        last_turn = agent_module._INTERPRET_TURNS + agent_module._CLOSING_TURNS
        reads = [
            _tool_reply(ToolCall(f"read-{turn}", "read_file", {"path": _REPORT_PATH}))
            for turn in range(last_turn - 1)
        ]
        model = _Model([
            *reads,
            _evidence_record_reply("record", _record_arguments([assessment])),
            _text_reply(_interpretation_text()),
        ])

        outcome = run_interpret(
            task="is it faster?", report_path=_REPORT_PATH, specification=_SPEC,
            workspace=self.workspace, model=model, trajectory=Trajectory(self.run),
            result_contract_path=_RESULT_CONTRACT_PATH, followups=0,
            environment_path=None,
        )

        self.assertTrue(outcome["phase_complete"])
        self.assertEqual(outcome["turns"], last_turn + 1)
        # The closing turn is offered without tools: the phase is finished.
        self.assertEqual(model.tool_sets[-1], set())

    def test_interpretation_requires_report_contract_and_read_evidence(self) -> None:
        assessment = {
            "question": "is it faster?", "status": "settled", "conclusion": "yes",
            "evidence": "the measured latency is lower", "missing": "",
        }
        unread_path = "results/old/report/execution.md"
        (self.root / unread_path).write_text("### Per Phase\n\nMeasured evidence.\n")
        arguments = _record_arguments([{
            **assessment, "evidence_paths": [unread_path],
        }])
        model = _Model([
            _tool_reply(ToolCall(
                "too-early", "record_interpretation", arguments
            )),
            _tool_reply(
                ToolCall("report", "read_file", {"path": _REPORT_PATH}),
                ToolCall("still-early", "record_interpretation", arguments),
            ),
            _tool_reply(
                ToolCall(
                    "contract", "read_file", {"path": _RESULT_CONTRACT_PATH}
                ),
                ToolCall("unread", "record_interpretation", arguments),
            ),
            _tool_reply(
                ToolCall("evidence", "read_file", {"path": unread_path}),
                ToolCall("record", "record_interpretation", arguments),
            ),
            _text_reply(_interpretation_text()),
        ])

        outcome = run_interpret(
            task="question", report_path=_REPORT_PATH, specification=_SPEC,
            workspace=self.workspace, model=model, trajectory=Trajectory(self.run),
            result_contract_path=_RESULT_CONTRACT_PATH, followups=0,
            environment_path=None, attempts=1,
        )

        self.assertTrue(outcome["phase_complete"])
        events = [
            json.loads(line)
            for line in (self.run / "trajectory.jsonl").read_text().splitlines()
        ]
        rejected = [
            event for event in events
            if event.get("tool") == "record_interpretation"
            and "error" in event.get("result", {})
        ]
        self.assertEqual(len(rejected), 3)

    def _evidence_gate(self, workspace: Workspace, report_path: str):
        """Open one result for interpretation and read its report."""
        workspace.restrict_to_result(report_path, _RESULT_CONTRACT_PATH)
        gate = agent_module._InterpretationGate(
            workspace, report_path, _RESULT_CONTRACT_PATH)
        self.assertIn("text", gate.read_file({"path": report_path}))
        return gate

    def test_a_claim_refusal_names_the_factor_and_levels_of_this_experiment(self) -> None:
        """GLM ranked the systems but left out the factor five times (#1112)."""
        self.workspace.restrict_to_result(_REPORT_PATH, _RESULT_CONTRACT_PATH)
        gate = agent_module._InterpretationGate(
            self.workspace, _REPORT_PATH, _RESULT_CONTRACT_PATH, specification=_SPEC)
        discriminates = ["system", "concurrency"]

        def refusal(claim):
            return gate._claim_fields_error("claims[0]", "comparison", claim, {},
                                            discriminates)["error"]

        no_factor = refusal({"ranking": ["pg_duckdb", "PostgreSQL"]})
        self.assertIn("one of system (PostgreSQL, PgDuckDB)", no_factor)
        self.assertIn('its ranking names levels of system, so add "factor": "system"',
                      no_factor)
        # A ranking of levels this experiment does not have suggests nothing.
        self.assertNotIn("so add", refusal({"ranking": ["MySQL", "PostgreSQL"]}))
        no_ranking = gate._claim_fields_error("claims[0]", "comparison", {"factor": "system"},
                                              {}, discriminates)["error"]
        self.assertIn("the levels of system in this experiment are PostgreSQL, PgDuckDB",
                      no_ranking)

    def test_cited_evidence_matches_its_read_in_every_path_form(self) -> None:
        """A model read the report by its absolute path and cited it the way the
        result contract asks, relative to the result folder; the gate resolved
        that against the workspace root and refused it as unread."""
        report = self.root / _REPORT_PATH
        gate = self._evidence_gate(self.workspace, str(report))
        forms = [
            "report/index.md", "./report/index.md", "report\\index.md",
            "old/report/index.md", _REPORT_PATH, str(report),
            report.as_posix().replace("/", "\\"),
            "D:\\data\\benchmarks\\old\\report\\index.md",
            "/data/benchmarks/old/report/index.md",
            # An observation's source form names the page it is on.
            "report/index.md#Tests", "report/index.md### Tests",
        ]
        for form in forms:
            with self.subTest(form):
                self.assertEqual(gate._unread([form]), [])
        self.assertEqual(
            gate._unread(["report/execution.md", "../other/report/index.md"]),
            ["../other/report/index.md", "report/execution.md"],
        )

    def test_cited_evidence_survives_a_moved_result_folder(self) -> None:
        """Reads and citations agree wherever the result folder now lives, and
        the stored record carries no absolute path."""
        archive = self.root / "archive"
        shutil.copytree(self.root / "results", archive)
        moved = Workspace(
            root=str(self.root), inbox="inbox",
            catalog_path="contracts/contract_catalog.yml",
            environment_path="environment.yml",
            results_root=str(archive), run_directory=self.run,
        )
        gate = self._evidence_gate(moved, "archive/old/report/index.md")
        old_location = str(self.root / _REPORT_PATH)
        self.assertEqual(gate._unread(["report/index.md", old_location]), [])
        self.assertEqual(
            agent_module._result_relative(old_location, archive / "old", self.root),
            "report/index.md",
        )

    def test_an_unread_evidence_refusal_names_what_was_read(self) -> None:
        """Echoing only the refused paths left the model guessing what differed."""
        gate = self._evidence_gate(self.workspace, _REPORT_PATH)

        refusal = gate._unread_error("cites unread evidence", ["report/x.md"])

        self.assertEqual(refusal["unread"], ["report/x.md"])
        self.assertIn("report/index.md", refusal["read"])

    def _run_events(self) -> list[dict[str, Any]]:
        """Return the events this test's run recorded."""
        return [
            json.loads(line)
            for line in (self.run / "trajectory.jsonl").read_text().splitlines()
        ]

    def _handbook_workspace(self, headings: tuple[str, ...]) -> Workspace:
        """Build a workspace whose handbook carries exactly these chapters."""
        method = self.root / "agent" / "handbook" / "handbook.md"
        method.parent.mkdir(parents=True, exist_ok=True)
        method.write_text("# Experiment Design Handbook\n\n" + "\n\n".join(
            f"{heading}\n\nWhat this chapter says about method.\n"
            for heading in headings
        ))
        return Workspace(
            root=str(self.root), inbox="inbox",
            catalog_path="contracts/contract_catalog.yml",
            environment_path="environment.yml",
            method_path="agent/handbook/handbook.md",
            results_root=str(self.root / "results"), run_directory=self.run,
        )

    def test_a_verdict_waits_for_the_required_handbook_chapters(self) -> None:
        """Interpretation is where the design's method claims are judged, so the
        chapters that govern that judgement must be read before a verdict."""
        workspace = self._handbook_workspace(prompts.INTERPRET_METHOD_SECTIONS)
        arguments = _record_arguments([{
            "question": "is it faster?", "status": "settled", "conclusion": "yes",
            "evidence": "the measured latency is lower", "missing": "",
            "evidence_paths": [_REPORT_PATH],
        }])
        chapter_reads = [
            ToolCall(section, "read_file", {
                "path": "agent/handbook/handbook.md", "section": section,
            })
            for section in prompts.INTERPRET_METHOD_SECTIONS
        ]
        model = _Model([
            _tool_reply(
                ToolCall("report", "read_file", {"path": _REPORT_PATH}),
                ToolCall("contract", "read_file", {"path": _RESULT_CONTRACT_PATH}),
                ToolCall("too-early", "record_interpretation", arguments),
            ),
            _tool_reply(*chapter_reads,
                        ToolCall("record", "record_interpretation", arguments)),
            _text_reply(_interpretation_text()),
        ])

        outcome = run_interpret(
            task="question", report_path=_REPORT_PATH, specification=_SPEC,
            workspace=workspace, model=model, trajectory=Trajectory(self.run),
            result_contract_path=_RESULT_CONTRACT_PATH, followups=0,
            environment_path=None, attempts=1,
            method_path="agent/handbook/handbook.md",
        )

        self.assertTrue(outcome["phase_complete"])
        events = [
            json.loads(line)
            for line in (self.run / "trajectory.jsonl").read_text().splitlines()
        ]
        rejections = [
            event["result"] for event in events
            if event.get("tool") == "record_interpretation"
            and "error" in event.get("result", {})
        ]
        self.assertEqual(len(rejections), 1)
        self.assertEqual(rejections[0]["kind"], "handbook_unread")
        self.assertEqual(len(rejections[0]["missing"]),
                         len(prompts.INTERPRET_METHOD_SECTIONS))

    def test_missing_prerequisites_are_refused_at_once(self) -> None:
        """Refusing reads, chapters and the assessment one after another spent
        a turn per refusal; one refusal names everything still missing."""
        workspace = self._handbook_workspace(prompts.INTERPRET_METHOD_SECTIONS)
        arguments = _record_arguments([{
            "question": "is it faster?", "status": "settled", "conclusion": "yes",
            "evidence": "the measured latency is lower", "missing": "",
            "evidence_paths": [_REPORT_PATH],
        }])
        model = _Model([
            _tool_reply(ToolCall("too-early", "record_interpretation", arguments)),
            _tool_reply(
                ToolCall("report", "read_file", {"path": _REPORT_PATH}),
                ToolCall("contract", "read_file", {"path": _RESULT_CONTRACT_PATH}),
                *[ToolCall(section, "read_file", {
                    "path": "agent/handbook/handbook.md", "section": section,
                }) for section in prompts.INTERPRET_METHOD_SECTIONS],
                ToolCall("record", "record_interpretation", arguments),
            ),
            _text_reply(_interpretation_text()),
        ])

        outcome = run_interpret(
            task="question", report_path=_REPORT_PATH, specification=_SPEC,
            workspace=workspace, model=model, trajectory=Trajectory(self.run),
            result_contract_path=_RESULT_CONTRACT_PATH, followups=0,
            environment_path=None, attempts=1,
            method_path="agent/handbook/handbook.md",
        )

        self.assertTrue(outcome["phase_complete"])
        rejections = [
            event["result"] for event in self._run_events()
            if event.get("tool") == "record_interpretation"
            and "error" in event.get("result", {})
        ]
        self.assertEqual(len(rejections), 1)
        self.assertEqual(rejections[0]["kind"], "prerequisites_missing")
        self.assertTrue(rejections[0]["error"].startswith("before recording a verdict"))
        missing = rejections[0]["missing"]
        self.assertGreater(len(missing), len(prompts.INTERPRET_METHOD_SECTIONS))
        for section in prompts.INTERPRET_METHOD_SECTIONS:
            self.assertTrue(any(section in str(item) for item in missing), section)

    def test_the_handbook_is_served_by_its_file_name(self) -> None:
        """Models shortened the handbook path to its file name; the read was
        refused as unreachable and cost a turn without bringing a chapter."""
        workspace = self._handbook_workspace(prompts.INTERPRET_METHOD_SECTIONS)
        section = prompts.INTERPRET_METHOD_SECTIONS[0]

        result = workspace.read_file("handbook.md", section=section)

        self.assertEqual(result["section"], section)
        self.assertIn("read_as", result)
        self.assertTrue(str(result["read_as"]).endswith("handbook.md"))
        self.assertNotEqual(result["read_as"], "handbook.md")

    def test_a_chapter_read_by_its_file_name_counts_for_the_verdict(self) -> None:
        """The gate counts what was served, not the path as the model wrote it."""
        workspace = self._handbook_workspace(prompts.INTERPRET_METHOD_SECTIONS)
        arguments = _record_arguments([{
            "question": "is it faster?", "status": "settled", "conclusion": "yes",
            "evidence": "the measured latency is lower", "missing": "",
            "evidence_paths": [_REPORT_PATH],
        }])
        model = _Model([
            _tool_reply(
                ToolCall("report", "read_file", {"path": _REPORT_PATH}),
                ToolCall("contract", "read_file", {"path": _RESULT_CONTRACT_PATH}),
                *[ToolCall(section, "read_file", {
                    "path": "handbook.md", "section": section,
                }) for section in prompts.INTERPRET_METHOD_SECTIONS],
                ToolCall("record", "record_interpretation", arguments),
            ),
            _text_reply(_interpretation_text()),
        ])

        outcome = run_interpret(
            task="question", report_path=_REPORT_PATH, specification=_SPEC,
            workspace=workspace, model=model, trajectory=Trajectory(self.run),
            result_contract_path=_RESULT_CONTRACT_PATH, followups=0,
            environment_path=None, attempts=1,
            method_path="agent/handbook/handbook.md",
        )

        self.assertTrue(outcome["phase_complete"])
        self.assertFalse([
            event for event in self._run_events()
            if event.get("tool") == "record_interpretation"
            and "error" in event.get("result", {})
        ])

    def test_a_section_is_found_whatever_its_heading_level(self) -> None:
        """A heading asked for at the wrong level or case was refused, and the
        model re-read the page to find out why."""
        workspace = self._handbook_workspace(prompts.INTERPRET_METHOD_SECTIONS)
        section = prompts.INTERPRET_METHOD_SECTIONS[1]
        asked = "### " + section.lstrip("#").strip().lower()

        result = workspace.read_file("agent/handbook/handbook.md", section=asked)

        self.assertEqual(result["section"], section)
        self.assertEqual(result["requested_section"], asked)
        self.assertNotIn("read_as", result)

    def test_the_harness_assesses_comparison_quality_before_the_first_turn(self) -> None:
        """The assessment is deterministic and every verdict needs it, so the
        model receives its result instead of spending turns to request it."""
        benchmarking = self.root / "results" / "old" / "report" / "benchmarking.md"
        benchmarking.write_text(
            _false_peak_report([(2000.0, 1000.0), (1000.0, 2000.0)]))
        record = _record_arguments([{
            "question": "where does throughput peak?", "status": "partial",
            "conclusion": "it peaks at two clients", "evidence": "the summed rates",
            "missing": "a wider client sweep",
        }])
        model = _Model([
            _tool_reply(
                ToolCall("report", "read_file", {"path": _REPORT_PATH}),
                ToolCall("contract", "read_file", {"path": _RESULT_CONTRACT_PATH}),
                ToolCall("record", "record_interpretation", record),
            ),
            _text_reply(_interpretation_text()),
        ])

        outcome = run_interpret(
            task="where does throughput peak?", report_path=_REPORT_PATH,
            specification=_FALSE_PEAK_SPEC, workspace=self.workspace, model=model,
            trajectory=Trajectory(self.run), result_contract_path=_RESULT_CONTRACT_PATH,
            followups=0, environment_path=None, attempts=1,
        )

        self.assertTrue(outcome["phase_complete"])
        pre_run = [
            event for event in self._run_events()
            if event.get("tool") == "assess_comparison_quality"
        ]
        self.assertEqual(len(pre_run), 1)
        self.assertEqual(pre_run[0]["turn"], 0)
        self.assertTrue(pre_run[0]["by_harness"])
        opening = "\n".join(str(message.get("content", "")) for message in model.messages[0])
        self.assertIn("The harness has run assess_comparison_quality", opening)
        self.assertFalse([
            event for event in self._run_events()
            if event.get("tool") == "record_interpretation"
            and event.get("result", {}).get("kind") == "quality_not_assessed"
        ])

    def test_a_chapter_the_handbook_no_longer_has_is_not_demanded(self) -> None:
        """Headings get rewritten between revisions; demanding a heading that no
        longer exists would make the verdict unreachable."""
        present = tuple(prompts.INTERPRET_METHOD_SECTIONS[:2])
        workspace = self._handbook_workspace(present)
        arguments = _record_arguments([{
            "question": "is it faster?", "status": "settled", "conclusion": "yes",
            "evidence": "the measured latency is lower", "missing": "",
            "evidence_paths": [_REPORT_PATH],
        }])
        model = _Model([
            _tool_reply(
                ToolCall("report", "read_file", {"path": _REPORT_PATH}),
                ToolCall("contract", "read_file", {"path": _RESULT_CONTRACT_PATH}),
                *[
                    ToolCall(section, "read_file", {
                        "path": "agent/handbook/handbook.md",
                        "section": section,
                    })
                    for section in present
                ],
                ToolCall("record", "record_interpretation", arguments),
            ),
            _text_reply(_interpretation_text()),
        ])

        outcome = run_interpret(
            task="question", report_path=_REPORT_PATH, specification=_SPEC,
            workspace=workspace, model=model, trajectory=Trajectory(self.run),
            result_contract_path=_RESULT_CONTRACT_PATH, followups=0,
            environment_path=None, attempts=1,
            method_path="agent/handbook/handbook.md",
        )

        self.assertTrue(outcome["phase_complete"])

    def test_failed_validity_checks_require_exact_count_and_scope(self) -> None:
        report = _REPORT.replace("failed: 0", "failed: 1")
        (self.root / _REPORT_PATH).write_text(report)
        assessment = {
            "question": "is latency usable?", "status": "settled",
            "conclusion": "yes", "evidence": "latency is present", "missing": "",
        }
        wrong_count = _record_arguments([assessment])
        missing_scope = _record_arguments([assessment], failed_checks=1)
        invalid_question = _record_arguments(
            [{**assessment, "validity": "invalid"}],
            failed_checks=1, scope="Monitoring failed; latency remained valid.",
        )
        accepted = _record_arguments(
            [assessment], failed_checks=1,
            scope="Monitoring failed; the latency check passed and is unaffected.",
        )
        model = _Model([
            _tool_reply(
                ToolCall("report", "read_file", {"path": _REPORT_PATH}),
                ToolCall(
                    "contract", "read_file", {"path": _RESULT_CONTRACT_PATH}
                ),
                ToolCall("wrong-count", "record_interpretation", wrong_count),
            ),
            _tool_reply(ToolCall(
                "missing-scope", "record_interpretation", missing_scope
            )),
            _tool_reply(ToolCall(
                "invalid-question", "record_interpretation", invalid_question
            )),
            _tool_reply(ToolCall("record", "record_interpretation", accepted)),
            _text_reply(_interpretation_text()),
        ])

        outcome = run_interpret(
            task="question", report_path=_REPORT_PATH, specification=_SPEC,
            workspace=self.workspace, model=model, trajectory=Trajectory(self.run),
            result_contract_path=_RESULT_CONTRACT_PATH, followups=0,
            environment_path=None, attempts=1,
        )

        self.assertEqual(outcome["validity_assessment"], accepted["validity"])
        events = [
            json.loads(line)
            for line in (self.run / "trajectory.jsonl").read_text().splitlines()
        ]
        rejected = [
            event for event in events
            if event.get("tool") == "record_interpretation"
            and "error" in event.get("result", {})
        ]
        self.assertEqual(len(rejected), 3)

    def test_the_harness_supplies_the_validity_figures_it_reads_off_the_report(
            self) -> None:
        """A record that leaves out the computed figures is complete, not faulty."""
        (self.root / _REPORT_PATH).write_text(_REPORT.replace("failed: 0", "failed: 1"))
        assessment = {
            "question": "is latency usable?", "status": "settled",
            "conclusion": "yes", "evidence": "latency is present", "missing": "",
        }
        record = _record_arguments(
            [assessment],
            scope="Monitoring failed; the latency check passed and is unaffected.",
        )
        record["validity"] = {
            key: record["validity"][key] for key in ("scope", "evidence_paths")
        }
        model = _Model([
            _evidence_record_reply("record", record),
            _text_reply(_interpretation_text()),
        ])

        outcome = run_interpret(
            task="question", report_path=_REPORT_PATH, specification=_SPEC,
            workspace=self.workspace, model=model, trajectory=Trajectory(self.run),
            result_contract_path=_RESULT_CONTRACT_PATH, followups=0,
            environment_path=None,
        )

        self.assertIsNone(outcome["incomplete_record"])
        self.assertEqual(outcome["validity_assessment"]["failed_checks"], 1)
        self.assertEqual(outcome["validity_assessment"]["affected_phases"], [])
        self.assertTrue(
            outcome["validity_assessment"]["performance_metrics_affected"])
        record_tool = next(
            schema["function"] for schema in tools_module.INTERPRET_TOOLS
            if schema["function"]["name"] == "record_interpretation")
        validity_schema = record_tool["parameters"]["properties"]["validity"]
        self.assertEqual(validity_schema["required"], ["scope", "evidence_paths"])

    def test_settled_interpretation_cannot_list_missing_evidence(self) -> None:
        invalid = {
            "question": "what causes degradation?", "status": "settled",
            "conclusion": "memory starvation", "evidence": "throughput falls",
            "missing": "direct memory measurements",
        }
        corrected = {**invalid, "status": "partial"}
        model = _Model([
            _tool_reply(
                ToolCall("report", "read_file", {"path": _REPORT_PATH}),
                ToolCall(
                    "contract", "read_file", {"path": _RESULT_CONTRACT_PATH}
                ),
                ToolCall(
                    "invalid", "record_interpretation", _record_arguments([invalid])
                ),
            ),
            _tool_reply(ToolCall(
                "corrected", "record_interpretation", _record_arguments([corrected])
            )),
            _text_reply(_interpretation_text()),
        ])

        outcome = run_interpret(
            task="question", report_path=_REPORT_PATH,
            specification=_SPEC, workspace=self.workspace, model=model,
            trajectory=Trajectory(self.run),
            result_contract_path=_RESULT_CONTRACT_PATH,
            followups=0, environment_path=None, attempts=1,
        )

        self.assertEqual(
            outcome["question_assessments"], _record_arguments([corrected])["questions"]
        )
        events = [json.loads(line) for line in
                  (self.run / "trajectory.jsonl").read_text().splitlines()]
        rejected = [event for event in events
                    if event.get("tool") == "record_interpretation"
                    and "error" in event.get("result", {})]
        self.assertEqual(len(rejected), 1)

class ResourceQuantityTest(unittest.TestCase):

    def test_decimal_memory_suffixes_decode(self) -> None:
        """A specification with memory: 64G left every factor unsupported."""
        quantity = tools_module._numeric_quantity
        self.assertEqual(quantity("64Gi", "memory"), 64)
        self.assertAlmostEqual(quantity("64G", "memory"), 64e9 / 1024 ** 3)
        self.assertAlmostEqual(quantity("512M", "memory"), 512e6 / 1024 ** 3)
        self.assertAlmostEqual(quantity("1T", "memory"), 1e12 / 1024 ** 3)
        self.assertEqual(quantity("500m", "cpu"), 0.5)
        self.assertIsNone(quantity("4G", "cpu"))
        cells = tools_module._resource_dimensions({"resources": {
            "cpu": [{"limit": "4"}, {"limit": "16"}], "memory": {"limit": "64G"}}})
        self.assertEqual([cell["cpu"] for cell in cells], [4.0, 16.0])


class AssessorClaimIdTest(unittest.TestCase):

    def test_assessor_claims_are_numbered_in_the_order_listed(self) -> None:
        characterization = {
            "ordered_sweeps": [{"factor": "cpu"}, {"factor": "concurrency"}],
            "categorical_comparisons": [{"factor": "system"}],
            "unsupported_factors": [],
        }
        agent_module._number_assessor_claims(characterization)
        self.assertEqual(
            [claim["id"] for key in ("ordered_sweeps", "categorical_comparisons")
             for claim in characterization[key]], ["a1", "a2", "a3"])
        # Their checkable projection keeps the id a claim refers to.
        projected = agent_module._checkable_result_claims({
            **characterization,
            "ordered_sweeps": [{**claim, "context": {}, "metric": "m", "shape": "flat",
                                "turning_level": None}
                               for claim in characterization["ordered_sweeps"]],
            "categorical_comparisons": [{**claim, "context": {}, "metric": "m",
                                         "ranking": ["a", "b"]}
                                        for claim in characterization["categorical_comparisons"]],
        })
        self.assertEqual(projected["categorical_comparisons"][0]["id"], "a3")
        agent_module._number_assessor_claims(None)


class RefusalKindTest(unittest.TestCase):
    """Every refusal names its kind, whichever gate refuses.

    The model reads the message; the kind is what a reader of the trajectory,
    and these tests, can rely on when the message is reworded.
    """

    setUp = WorkspaceTest.setUp
    tearDown = WorkspaceTest.tearDown
    _evidence_gate = WorkspaceTest._evidence_gate

    def _assert_kinds(self, check, cases) -> None:
        for name, arguments, kind in cases:
            with self.subTest(name):
                self.assertEqual(check(arguments)["kind"], kind)

    def test_follow_up_decisions(self) -> None:
        good = _record_arguments([])["follow_up"]
        cases = [
            ("not an object", {"follow_up": "finish"}, "invalid_follow_up"),
            ("unknown action", {"follow_up": {**good, "action": "stop"}}, "invalid_follow_up"),
            ("no rationale", {"follow_up": {**good, "rationale": ""}}, "invalid_follow_up"),
            ("query names", {"follow_up": {**good, "target_queries": ["Q1"]}}, "invalid_follow_up"),
            ("workload scope", {"follow_up": {**good, "workload_scope": "everything"}},
             "invalid_follow_up"),
            ("cost rationale", {"follow_up": {**good, "cost_rationale": 3}}, "invalid_follow_up"),
            ("repeat flag", {"follow_up": {**good, "independent_repeat": "yes"}},
             "invalid_follow_up"),
        ]
        self._assert_kinds(agent_module._InterpretationGate._follow_up_error, cases)

    def test_observations(self) -> None:
        """Every quoted value is a report cell the harness found (#1109)."""
        gate = self._evidence_gate(self.workspace, _REPORT_PATH)
        record = _record_arguments([])

        def with_observation(**change):
            return {**record, "observations": [{**_OBSERVATION, **change}]}

        cases = [
            ("not a list", {**record, "observations": {}}, "invalid_observations"),
            ("empty for an inconclusive verdict", {**record, "observations": []},
             "invalid_observations"),
            ("no id", with_observation(id=""), "invalid_observations"),
            ("value as text", with_observation(value="1458.35"), "invalid_observations"),
            ("nested condition", with_observation(condition={"phase": ["a"]}),
             "invalid_observations"),
            ("source without heading", with_observation(source=_REPORT_PATH),
             "invalid_observations"),
            ("unread page", with_observation(source="report/execution.md#Overview"),
             "unread_evidence"),
            ("wrong value", with_observation(value=1500), "value_mismatch"),
            ("unknown column", with_observation(metric="Throughput"), "unknown_metric"),
            ("no row", with_observation(condition={"phase": "mysql-1-1-1"}), "no_row"),
        ]
        self._assert_kinds(gate._observations_error, cases)
        duplicate = {**record, "observations": [dict(_OBSERVATION), dict(_OBSERVATION)]}
        self.assertEqual(gate._observations_error(duplicate)["kind"], "invalid_observations")
        # An invalid verdict may rest on no value at all.
        invalid = {**record, "observations": [],
                   "hypothesis_verdict": {**record["hypothesis_verdict"], "status": "invalid"}}
        self.assertIsNone(gate._observations_error(invalid))
        # A passing record is kept in the form the summary files it.
        self.assertIsNone(gate._observations_error(record))
        self.assertEqual(gate.observations, [{
            "id": "o1", "experiment": "old", "metric": "Throughput (requests/second)",
            "condition": {"phase": "postgresql-1-1-1"},
            "row": {"phase": "postgresql-1-1-1"}, "value": 1458.35,
            "unit": "requests/second", "source": "report/index.md#Overview",
        }])

    _QUESTION = {"question": "Is it fast?", "status": "settled", "conclusion": "yes",
                 "evidence": "the overview", "missing": ""}

    def test_claims(self) -> None:
        """Every claim names what it rests on, and the verdict has a claim behind it (#1109)."""
        gate = self._evidence_gate(self.workspace, _REPORT_PATH)
        gate._specification = _SPEC
        record = _record_arguments([self._QUESTION], observations=_CELLS)

        def with_claim(**change):
            return {**record, "claims": [{**_CLAIM, **change}]}

        comparison = {"kind": "comparison", "factor": "system",
                      "ranking": ["PgDuckDB", "PostgreSQL"], "derived_from": ["o1", "o3"]}
        trend = {"kind": "trend", "factor": "concurrency", "shape": "falls_throughout",
                 "derived_from": ["o1", "o2"]}
        interaction = {"kind": "interaction", "factor": "system", "by": "concurrency",
                       "change": "widens", "measure": "absolute",
                       "derived_from": ["o1", "o2", "o3", "o4"]}
        cases = [
            ("not a list", {**record, "claims": {}}, "invalid_claims"),
            ("empty for an inconclusive verdict", {**record, "claims": []}, "invalid_claims"),
            ("no id", with_claim(id=""), "invalid_claims"),
            ("question out of range", with_claim(question=1), "invalid_claims"),
            ("question as text", with_claim(question="0"), "invalid_claims"),
            ("unknown kind", with_claim(kind="ranking"), "invalid_claims"),
            ("unknown stance", with_claim(stance="agrees"), "invalid_claims"),
            ("no statement", with_claim(statement=" "), "invalid_claims"),
            ("unknown reference", with_claim(derived_from=["o9"]), "unknown_reference"),
            ("value resting on nothing", with_claim(derived_from=[]), "invalid_claims"),
            ("value resting on two observations", with_claim(derived_from=["o1", "o2"]),
             "invalid_claims"),
            ("comparison on one observation", with_claim(**{**comparison,
                                                            "derived_from": ["o1"]}),
             "invalid_claims"),
            ("comparison of an ordered factor", with_claim(**{**comparison,
                                                             "factor": "concurrency"}),
             "invalid_claims"),
            ("trend of an unordered factor", with_claim(**{**trend, "factor": "system"}),
             "invalid_claims"),
            ("interaction on three observations", with_claim(**{
                **interaction, "derived_from": ["o1", "o2", "o3"]}), "invalid_claims"),
            ("interaction by its own factor", with_claim(**{**interaction,
                                                           "factor": "concurrency"}),
             "invalid_claims"),
            ("interaction by an unordered factor", with_claim(**{**interaction,
                                                                "by": "system"}),
             "invalid_claims"),
            ("interaction without change", with_claim(**{**interaction, "change": "grows"}),
             "invalid_claims"),
            ("interaction without measure", with_claim(**{**interaction, "measure": None}),
             "invalid_claims"),
            ("comparison without factor", with_claim(**{**comparison, "factor": ""}),
             "invalid_claims"),
            ("comparison of a factor not varied", with_claim(**{**comparison, "factor": "cpu"}),
             "invalid_claims"),
            ("comparison without ranking", with_claim(**{**comparison, "ranking": ["a"]}),
             "invalid_claims"),
            ("trend without shape", with_claim(**{**trend, "shape": None}),
             "invalid_claims"),
            ("supported verdict, no supporting claim", {
                **with_claim(stance="neutral"),
                "hypothesis_verdict": {**record["hypothesis_verdict"], "status": "supported"}},
             "verdict_without_claim"),
        ]
        self._assert_kinds(gate._claims_error, cases)
        duplicate = {**record, "claims": [dict(_CLAIM), dict(_CLAIM)]}
        self.assertEqual(gate._claims_error(duplicate)["kind"], "invalid_claims")
        # A check may rest on nothing; the others may rest on observations.
        self.assertIsNone(gate._claims_error(with_claim(kind="check", derived_from=[])))
        self.assertIsNone(gate._claims_error(with_claim(**comparison)))
        # Levels are filed as experiment.yml names them, however they were spelled.
        self.assertIsNone(gate._claims_error(with_claim(**{
            **comparison, "ranking": ["pg_duckdb", "postgresql"]})))
        self.assertEqual(gate.claims[0]["ranking"], ["PgDuckDB", "PostgreSQL"])
        for ranking in (["MySQL", "PostgreSQL"], ["PgDuckDB", "pgduckdb"]):
            with self.subTest(ranking=ranking):
                self.assertEqual(gate._claims_error(with_claim(**{
                    **comparison, "ranking": ranking}))["kind"], "invalid_claims")
        self.assertIsNone(gate._claims_error(with_claim(**trend)))
        self.assertIsNone(gate._claims_error(with_claim(**interaction)))
        self.assertEqual(
            {key: gate.claims[0][key] for key in ("factor", "by", "change", "measure")},
            {"factor": "system", "by": "concurrency", "change": "widens",
             "measure": "absolute"})
        # Filed with the question's text and the metric of what it rests on.
        self.assertIsNone(gate._claims_error(record))
        self.assertEqual(gate.claims, [{
            "id": "c1", "question": "Is it fast?", "kind": "value", "stance": "supports",
            "statement": _CLAIM["statement"], "metrics": ["Throughput (requests/second)"],
            "derived_from": ["o1"],
        }])

    def test_a_claim_resting_on_an_assessor_claim_keeps_its_finding(self) -> None:
        gate = self._evidence_gate(self.workspace, _REPORT_PATH)
        gate._specification = _SPEC.replace("discriminates: [system, concurrency]",
                                            "discriminates: [system, concurrency, cpu]")
        gate.result_claims = {
            "ordered_sweeps": [{
                "id": "a1", "factor": "concurrency", "context": {"system": "PostgreSQL"},
                "metric": "Throughput@Size", "shape": "rises_throughout",
                "turning_level": None}],
            "categorical_comparisons": [{
                "id": "a2", "factor": "system", "context": {"concurrency": 4.0},
                "metric": "Geo Times [s]", "ranking": ["PgDuckDB", "PostgreSQL"]}],
        }
        record = _record_arguments([self._QUESTION], observations=_CELLS)
        trend = {"kind": "trend", "factor": "concurrency", "shape": "rises_throughout",
                 "derived_from": ["a1"]}
        comparison = {"kind": "comparison", "factor": "system",
                      "ranking": ["pgduckdb", "postgresql"], "derived_from": ["a2", "o1"]}

        def check(**claim):
            return gate._claims_error({**record, "claims": [{**_CLAIM, **claim}]})

        self.assertIsNone(check(**trend))
        self.assertEqual(gate.claims[0]["assessor"], [{
            "factor": "concurrency", "context": {"system": "PostgreSQL"},
            "metric": "Throughput@Size", "shape": "rises_throughout"}])
        self.assertEqual(gate.claims[0]["derived_from"], [])
        self.assertIsNone(check(**comparison))
        self.assertEqual(gate.claims[0]["metrics"],
                         ["Geo Times [s]", "Throughput (requests/second)"])
        contradictions = {
            "another shape": {**trend, "shape": "saturates_at_level"},
            "another ranking": {**comparison, "ranking": ["PostgreSQL", "PgDuckDB"]},
            "another kind": {**trend, "derived_from": ["a2"]},
            "another factor": {**trend, "factor": "cpu"},
        }
        for name, claim in contradictions.items():
            with self.subTest(name):
                refusal = check(**claim)
                self.assertEqual(refusal["kind"], "contradicts_assessor")
                self.assertIn("disputes", refusal["error"])
        # The same finding resting on observations alone is the model's own.
        self.assertIsNone(check(**{**comparison, "ranking": ["PostgreSQL", "PgDuckDB"],
                                   "derived_from": ["o1", "o3"]}))

    def test_a_claim_s_observations_have_the_shape_its_kind_needs(self) -> None:
        """Each observation carries its phase's factor levels; claims are checked on them."""
        gate = self._evidence_gate(self.workspace, _REPORT_PATH)
        gate._specification = _SPEC
        (self.root / _REPORT_PATH).with_name("benchmarking.md").write_text(
            "#### Per Phase\n\n| phase | pod_count |\n|---|---|\n"
            "| postgresql-1-1-1 | 1 |\n| postgresql-1-1-2 | 2 |\n"
            "| pgduckdb-1-1-1 | 1 |\n| pgduckdb-1-1-2 | 2 |\n")
        record = _record_arguments([self._QUESTION], observations=_CELLS)
        self.assertIsNone(gate._observations_error(record))
        self.assertEqual([cell["setup"] for cell in gate.observations], [
            {"system": "PostgreSQL", "concurrency": 1.0},
            {"system": "PostgreSQL", "concurrency": 2.0},
            {"system": "PgDuckDB", "concurrency": 1.0},
            {"system": "PgDuckDB", "concurrency": 2.0}])

        def check(**claim):
            return gate._claims_error({**record, "claims": [{**_CLAIM, **claim}]})

        trend = {"kind": "trend", "factor": "concurrency", "shape": "falls_throughout"}
        comparison = {"kind": "comparison", "factor": "system",
                      "ranking": ["PgDuckDB", "PostgreSQL"]}
        interaction = {"kind": "interaction", "factor": "system", "by": "concurrency",
                       "change": "widens", "measure": "absolute",
                       "derived_from": ["o1", "o2", "o3", "o4"]}
        self.assertIsNone(check(**trend, derived_from=["o1", "o2"]))
        self.assertIsNone(check(**comparison, derived_from=["o1", "o3", "o2", "o4"]))
        self.assertIsNone(check(**interaction))
        cases = {
            "trend across systems": check(**trend, derived_from=["o1", "o2", "o3", "o4"]),
            "trend at one level": check(**trend, derived_from=["o1", "o3"]),
            "comparison of one system": check(**comparison, derived_from=["o1", "o2"]),
            "comparison with a stray cell": check(**comparison,
                                                  derived_from=["o1", "o3", "o2"]),
        }
        for name, refusal in cases.items():
            with self.subTest(name):
                self.assertEqual(refusal["kind"], "claim_structure")
        self.assertIn("interaction", cases["trend across systems"]["error"])

    def test_observations_may_pick_rows_by_factor_names(self) -> None:
        """The factors the claims name pick the same cell as its phase."""
        gate = self._evidence_gate(self.workspace, _REPORT_PATH)
        gate._specification = _SPEC
        (self.root / _REPORT_PATH).with_name("benchmarking.md").write_text(
            "#### Per Phase\n\n| phase | pod_count |\n|---|---|\n"
            "| postgresql-1-1-1 | 1 |\n| postgresql-1-1-2 | 2 |\n"
            "| pgduckdb-1-1-1 | 1 |\n| pgduckdb-1-1-2 | 2 |\n")
        by_factor = {**_CELLS[3], "condition": {"system": "pg_duckdb", "concurrency": 2}}
        record = _record_arguments([self._QUESTION], observations=[by_factor])
        self.assertIsNone(gate._observations_error(record))
        self.assertEqual(gate.observations[0]["row"], {"phase": "pgduckdb-1-1-2"})
        self.assertEqual(gate.observations[0]["condition"],
                         {"system": "pg_duckdb", "concurrency": 2})
        unknown = {**_CELLS[3], "condition": {"cores": 2}}
        refusal = gate._observations_error(
            _record_arguments([self._QUESTION], observations=[unknown]))
        self.assertEqual(refusal["kind"], "unknown_condition")
        self.assertEqual(refusal["factors"], ["concurrency", "system"])

    def test_an_interaction_needs_two_levels_of_each_factor(self) -> None:
        def cell(identifier, system, concurrency, metric="m"):
            return {"id": identifier, "metric": metric,
                    "setup": {"system": system, "concurrency": concurrency}}

        claim = {"factor": "system", "by": "concurrency"}
        complete = [cell("o1", "A", 1), cell("o2", "B", 1), cell("o3", "A", 2), cell("o4", "B", 2)]
        structure = agent_module._structure_error
        discriminates = ["system", "concurrency"]
        self.assertIsNone(structure("c", "interaction", claim, complete, discriminates))
        one_level = [cell("o1", "A", 1), cell("o2", "B", 1), cell("o3", "A", 1),
                     cell("o4", "B", 1)]
        two_metrics = [cell("o1", "A", 1), cell("o2", "B", 1), cell("o3", "A", 2, "n"),
                       cell("o4", "B", 2, "n")]
        for name, cells in (("one level of by", one_level), ("two metrics", two_metrics)):
            with self.subTest(name):
                self.assertEqual(
                    structure("c", "interaction", claim, cells, discriminates)["kind"],
                    "claim_structure")

    def test_claims_are_left_out_with_the_observations_they_rest_on(self) -> None:
        gate = self._evidence_gate(self.workspace, _REPORT_PATH)
        record = _record_arguments(
            [self._QUESTION], observations=[{**_OBSERVATION, "value": 1500}])
        errors = gate._section_errors(record)
        self.assertEqual(errors["observations"]["kind"], "value_mismatch")
        self.assertEqual(errors["claims"]["kind"], "invalid_claims")

    def test_follow_up_workload_scopes(self) -> None:
        """Only subset names queries, and full must widen something."""
        followup = {
            **_record_arguments([])["follow_up"], "action": "followup",
            "unresolved_question": "more cores?", "experiment_goal": "add CPU levels",
            "cost_rationale": "one more level",
        }
        check = agent_module._InterpretationGate._follow_up_error
        cases = [
            ("subset without queries", {"workload_scope": "subset", "target_queries": []}),
            ("queries without subset", {"workload_scope": "parent", "target_queries": [2]}),
            ("full with queries", {"workload_scope": "full", "target_queries": [2]}),
            ("finish widening", {"action": "finish", "unresolved_question": "",
                                 "experiment_goal": "", "workload_scope": "full"}),
            ("repeat with a scope", {"workload_scope": "full", "independent_repeat": True}),
        ]
        for name, change in cases:
            with self.subTest(name):
                self.assertEqual(
                    check({"follow_up": {**followup, **change}})["kind"], "invalid_follow_up")
        for scope, queries in (("parent", []), ("subset", [2]), ("full", [])):
            with self.subTest(scope):
                self.assertIsNone(check({"follow_up": {
                    **followup, "workload_scope": scope, "target_queries": queries}}))
        # Each refusal says what was sent and both ways out (#1112).
        named = check({"follow_up": {**followup, "target_queries": [1, 13, 18]}})["error"]
        self.assertIn("workload_scope is parent but target_queries names [1, 13, 18]", named)
        empty = check({"follow_up": {**followup, "workload_scope": "subset"}})["error"]
        self.assertIn("workload_scope is subset but target_queries is empty", empty)
        finish = check({"follow_up": {**followup, "action": "finish",
                                      "experiment_goal": ""}})["error"]
        self.assertIn("set here: unresolved_question;", finish)

        full = {"follow_up": {**followup, "workload_scope": "full"}}
        gate = self._evidence_gate(self.workspace, _REPORT_PATH)
        gate._specification = _SPEC
        self.assertIsNone(gate._follow_up_scope_error(full))
        gate._specification = _SPEC.replace(", active_queries: [5]", "")
        self.assertEqual(gate._follow_up_scope_error(full)["kind"], "invalid_follow_up")

    def test_disputes(self) -> None:
        cases = [
            ("not a list", {"disputes": "none"}, "invalid_disputes"),
            ("empty claim", {"disputes": [{"claim": "", "reason": "x"}]}, "invalid_disputes"),
        ]
        self._assert_kinds(agent_module._InterpretationGate._disputes_error, cases)

    def test_validity_accounts(self) -> None:
        gate = self._evidence_gate(self.workspace, _REPORT_PATH)
        self.assertIn("text", gate.read_file({"path": _RESULT_CONTRACT_PATH}))
        cases = [
            ("not an object", {"validity": []}, "invalid_validity"),
            ("scope not text", {"validity": {"scope": 1}}, "invalid_validity"),
            ("no evidence", {"validity": {"scope": "", "evidence_paths": []}}, "invalid_validity"),
            ("not the report", {"validity": {"scope": "", "evidence_paths": [_RESULT_CONTRACT_PATH]}},
             "invalid_validity"),
        ]
        self._assert_kinds(gate._validity_error, cases)
        gate.failed_checks = 1
        self.assertEqual(gate._validity_error({"validity": {"scope": " "}})["kind"],
                         "invalid_validity")

    def test_question_assessments(self) -> None:
        gate = self._evidence_gate(self.workspace, _REPORT_PATH)
        good = {"question": "q", "status": "settled", "validity": "supported",
                "conclusion": "c", "evidence": "e", "missing": "",
                "evidence_paths": [_REPORT_PATH]}
        cases = [
            ("empty", {"questions": []}, "invalid_questions"),
            ("not an object", {"questions": ["q"]}, "invalid_questions"),
            ("status word", {"questions": [{**good, "status": "done"}]}, "invalid_questions"),
            ("text fields", {"questions": [{**good, "evidence": 1}]}, "invalid_questions"),
            ("no evidence", {"questions": [{**good, "evidence_paths": []}]}, "invalid_questions"),
            ("settled but missing", {"questions": [{**good, "missing": "x"}]}, "invalid_questions"),
            ("settled but limited", {"questions": [{**good, "validity": "limited"}]},
             "invalid_questions"),
            ("partial names nothing", {"questions": [{**good, "status": "partial"}]},
             "invalid_questions"),
        ]
        self._assert_kinds(gate._questions_error, cases)

    def test_a_report_without_a_failed_count(self) -> None:
        gate = self._evidence_gate(self.workspace, _REPORT_PATH)
        self.assertIn("text", gate.read_file({"path": _RESULT_CONTRACT_PATH}))
        gate.failed_checks = None
        self.assertEqual(gate._evidence_error(_record_arguments([]))["kind"],
                         "report_status_missing")

    def test_a_benchmarking_page_without_tables_counts_as_assessed(self) -> None:
        benchmarking = self.root / _REPORT_PATH
        benchmarking = benchmarking.parent / "benchmarking.md"
        benchmarking.write_text("# Benchmarking\n\nNo tables.\n")
        gate = self._evidence_gate(self.workspace, _REPORT_PATH)
        result = gate.assess_comparison_quality({"path": str(benchmarking)})
        self.assertEqual(result["reason"], tools_module.NO_COMPARISON_TABLES)
        self.assertIsNotNone(gate.comparison_quality)

    def test_tool_refusals(self) -> None:
        elsewhere = self.root / "elsewhere" / "1" / "report" / "index.md"
        with self.assertRaises(ToolError) as refused:
            self.workspace.restrict_to_result(str(elsewhere), _RESULT_CONTRACT_PATH)
        self.assertEqual(refused.exception.kind, "outside_result_root")
        self.assertEqual(self.workspace.call("write_file", {"path": "inbox/x.txt", "text": "a"})["kind"],
                         "wrong_suffix")
        self.assertEqual(self.workspace.call("read_file", {})["kind"], "missing_argument")
        self.assertEqual(self.workspace.call("read_file", {"path": _REPORT_PATH, "offset": -1})["kind"],
                         "invalid_offset")
        unrooted = Workspace(root=str(self.root), inbox="inbox",
                             catalog_path="contracts/contract_catalog.yml")
        unrooted.results_root = None
        self.assertEqual(unrooted.call("submit", {"path": self.path})["kind"], "no_result_root")

    def test_an_unreadable_latency_table(self) -> None:
        table = ("### Latency of Timer Execution [ms]\n"
                 "| DBMS | postgresql-1-1-1024-1 |\n"
                 "|:--|--:|\n"
                 "| Pricing Summary Report (TPC-H Q1) | {cells} |\n")
        for name, cells in (("column count", "1.0 | 2.0"), ("not a number", "fast")):
            with self.subTest(name):
                parsed = tools_module._parse_query_latency(table.format(cells=cells))
                self.assertEqual(parsed["kind"], "latency_table_unreadable")

    def test_the_loop_and_the_follow_up_author(self) -> None:
        """Refusals of the loop itself and of the follow-up author's own checks."""
        self.workspace.write_file("inbox/listed.yml", "- a list\n")
        model = _Model([
            _tool_reply(
                ToolCall("garbled", "validate", {}, decode_error="Expecting value"),
                ToolCall("early", "write_file", {"path": "inbox/early.yml", "text": "x: 1\n"}),
                ToolCall("outside", "validate", {"path": "/etc/hostname"}),
                ToolCall("listed", "validate", {"path": "inbox/listed.yml"}),
                ToolCall("spent", "validate", {"path": "inbox/listed.yml"}),
            ),
            _text_reply("No follow-up could be written."),
        ])
        agent_module._author_followup(
            task="question", specification=_SPEC, interpretation="answer",
            decision={"action": "followup", "target_queries": []},
            ancestor_summaries=[], experiment_code="old", workspace=self.workspace,
            model=model, trajectory=Trajectory(self.run),
            catalog_path="contracts/contract_catalog.yml", environment_path="environment.yml",
            method_path=None, attempts=2, dry_run=True,
        )
        results = [
            event["result"]
            for event in map(json.loads, (self.run / "trajectory.jsonl").read_text().splitlines())
            if event.get("type") == "tool_call"
        ]
        kinds = [result.get("kind") or result["errors"][0]["kind"] for result in results]
        self.assertEqual(kinds, ["undecodable_arguments", "contracts_unread", "outside_read_scope",
                                 "followup_not_object", "budget_exhausted"])

    def test_validation_errors(self) -> None:
        cases = [
            ("not a list", validation._check_value("x", {"type": "list"}, "p"), "wrong_type"),
            ("no numbers", validation._check_value([], {"type": "list[float]"}, "p"), "empty_list"),
            ("not a number", validation._check_value(["x"], {"type": "list[float]"}, "p"), "wrong_type"),
            ("no objects", validation._check_value([], {"type": "object or list[object]"}, "p"),
             "wrong_type"),
            ("no strings", validation._check_value([1], {"type": "str or null or list[str or null]"}, "p"),
             "wrong_type"),
            ("required", validation._check_fields({}, {"name": {"required": True}}, "p"), "missing_field"),
            ("quantity", validation._check_requests_fit_limits(
                {"cpu": {"request": "lots", "limit": "2"}}), "invalid_quantity"),
            ("systems", validation._check_systems_shape({"systems": "pg"}, {}), "wrong_type"),
            ("discriminates", validation._check_declared_factors({"discriminates": "cpu"}, {}),
             "wrong_type"),
            ("factor", validation._check_declared_factors(
                {"discriminates": ["moon"]}, {"discriminates": {"values": ["cpu"]}}), "unknown_factor"),
            ("catalog", validation._check_contract_shape("catalog", {})[0], "catalog_invalid"),
            ("free capacity", validation._check_placement_free_capacity(
                {"nodes": [{"name": "n"}]}, {"placement": {"sut": "n"}}), "pin_without_free_capacity"),
            ("component resources", validation._check_component_placement(
                {"workloads": {"w": {"component_resources": {"benchmarker": {}}}}},
                {"nodes": [{"name": "n"}]},
                {"workload": {"name": "w"}, "placement": {"benchmarking": "n"}}),
             "invalid_component_resources"),
        ]
        for name, error, kind in cases:
            with self.subTest(name):
                self.assertEqual(error["kind"], kind)

    def test_a_stale_or_unreadable_cluster_config(self) -> None:
        self.workspace.write_file(self.path, _SPEC)
        cluster_config = self.root / "cluster.config"
        for name, text, kind in (("unreadable", "{'credentials': ", "cluster_config_unreadable"),
                                 ("stale", "{'credentials': {}}", "environment_stale")):
            with self.subTest(name):
                cluster_config.write_text(text)
                verdict = validation.validate_spec(
                    str(self.root / self.path), str(self.root / "contracts" / "contract_catalog.yml"),
                    str(self.root / "environment.yml"), str(cluster_config))
                self.assertIn(kind, [error["kind"] for error in verdict["errors"]])


class BaselineTest(unittest.TestCase):
    """The bare-model baseline phase: the question, one answer, no machinery."""

    def _events(self, run: Path) -> list[dict[str, Any]]:
        return [
            json.loads(line)
            for line in (run / "trajectory.jsonl").read_text().splitlines()
        ]

    def test_baseline_answers_the_question_with_no_contract_or_tools(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            run = Path(directory)
            model = _Model([_text_reply("PostgreSQL is usually faster here.")])

            outcome = agent_module.run_baseline(
                task="Which system is faster?", model=model,
                trajectory=Trajectory(run),
            )

            self.assertEqual(
                outcome["summary"], "PostgreSQL is usually faster here."
            )
            self.assertTrue(outcome["phase_complete"])
            # No tool schema is offered, and the question is the whole user turn.
            self.assertEqual(model.tool_sets, [set()])
            self.assertEqual(
                model.messages[0][-1],
                {"role": "user", "content": "Which system is faster?"},
            )
            events = self._events(run)
            meta = next(event for event in events if event["type"] == "meta")
            self.assertEqual(meta["phase"], "baseline")
            self.assertFalse(meta["method_present"])
            self.assertFalse(meta["environment_present"])
            self.assertTrue(any(event["type"] == "outcome" for event in events))

    def test_baseline_nudges_a_reasoning_only_turn_into_an_answer(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            run = Path(directory)
            model = _Model([
                _reasoning_only_reply(),
                _text_reply("Measure it, but expect PgDuckDB to win on scans."),
            ])

            outcome = agent_module.run_baseline(
                task="Which system is faster?", model=model,
                trajectory=Trajectory(run),
            )

            self.assertEqual(
                outcome["summary"],
                "Measure it, but expect PgDuckDB to win on scans.",
            )
            self.assertEqual(outcome["turns"], 2)
            self.assertTrue(
                any(event["type"] == "turn_stalled" for event in self._events(run))
            )

    def test_baseline_that_only_ever_reasons_is_an_incomplete_phase(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            run = Path(directory)
            model = _Model([
                _reasoning_only_reply()
                for _ in range(agent_module._BASELINE_MAX_TURNS)
            ])

            outcome = agent_module.run_baseline(
                task="Which system is faster?", model=model,
                trajectory=Trajectory(run),
            )

            self.assertEqual(outcome["summary"], "")
            self.assertFalse(outcome["phase_complete"])

    def test_baseline_phase_writes_answer_and_report_through_the_cli(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            results = root / "results"
            results.mkdir()

            def baseline_phase(**kwargs):
                trajectory = kwargs["trajectory"]
                trajectory.record("meta", phase="baseline", model="qwen3.5:9b",
                                  budgets={})
                trajectory.record("task", text="question")
                outcome = {
                    "summary": "A direct answer.", "turns": 1, "phase_complete": True,
                }
                trajectory.record("outcome", **outcome)
                return outcome

            argv = [
                "agent", "--phase", "baseline", "--model", "qwen3.5:9b",
                "--root", str(root), "--trajectories", "investigations",
                "--results", str(results), "--environment", "", "--method", "",
                "--task", "question",
            ]
            with (
                mock.patch("sys.argv", argv),
                mock.patch(
                    "agent.harness.agent.model_client.ChatModel"
                ) as model_class,
                mock.patch(
                    "agent.harness.agent.run_baseline", side_effect=baseline_phase
                ),
            ):
                model_class.return_value.model = "qwen3.5:9b"
                self.assertEqual(agent_main(), 0)

                investigation = _only_investigation(root / "investigations")
                # the answer ends with the model that wrote it
                self.assertEqual(
                    (investigation / "answer.md").read_text().strip(),
                    "A direct answer.\n\n---\n\n_Model: qwen3.5:9b. The weights are "
                    "not pinned: the provider may serve other weights under this name._",
                )
                self.assertTrue(
                    (investigation / "reports" / "01-baseline.md").is_file()
                )


class PhaseTest(unittest.TestCase):
    def test_design_defaults_to_three_validation_attempts(self) -> None:
        """The direct agent CLI must leave room for a first check and five repairs."""
        arguments = agent_module._build_parser().parse_args([])

        self.assertEqual(arguments.attempts, 3)

    def test_enable_thinking_defaults_off_and_follows_its_env_var(self) -> None:
        """Off by default so an unrelated OpenAI-compatible server is never sent
        an extra field it might reject; opt in only via env or --enable-thinking."""
        self.assertFalse(agent_module._build_parser().parse_args([]).enable_thinking)

        with mock.patch.dict(os.environ, {"AGENT_ENABLE_THINKING": "true"}):
            arguments = agent_module._build_parser().parse_args([])
        self.assertTrue(arguments.enable_thinking)

    def test_extra_body_follows_its_env_var_and_must_be_an_object(self) -> None:
        """Unset means no extra fields; anything but a JSON object is refused
        rather than sent to an endpoint in a shape it cannot mean."""
        with mock.patch.dict(os.environ, {}, clear=False):
            os.environ.pop("AGENT_EXTRA_BODY", None)
            arguments = agent_module._build_parser().parse_args([])
        self.assertEqual(agent_module._parse_extra_body(arguments.extra_body), {})

        routing = '{"provider": {"order": ["crusoe"]}}'
        with mock.patch.dict(os.environ, {"AGENT_EXTRA_BODY": routing}):
            arguments = agent_module._build_parser().parse_args([])
        self.assertEqual(agent_module._parse_extra_body(arguments.extra_body),
                         {"provider": {"order": ["crusoe"]}})

        for text in ('["crusoe"]', "provider=crusoe"):
            with self.assertRaises(ValueError):
                agent_module._parse_extra_body(text)

    def test_a_crashed_phase_keeps_its_traceback_in_the_investigation(self) -> None:
        """A cohort replica crashed in validate and left only its console behind."""
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory).resolve()
            (root / "contracts").mkdir()
            (root / "contracts" / "contract_catalog.yml").write_text("version: 1\n")
            (root / "results").mkdir()
            argv = [
                "agent", "--model", "Qwen/Qwen3.8-27B-FP8",
                "--root", str(root), "--trajectories", "investigations",
                "--results", str(root / "results"), "--environment", "", "--method", "",
                "--task", "question",
            ]
            with (
                mock.patch("sys.argv", argv),
                mock.patch("agent.harness.agent.model_client.ChatModel") as model_class,
                mock.patch("agent.harness.agent.run_design",
                           side_effect=IndexError("list index out of range")),
            ):
                model_class.return_value.model = "Qwen/Qwen3.8-27B-FP8"
                # Raised again, so the exit code and the console stay as they were.
                with self.assertRaises(IndexError):
                    agent_main()

            investigation = _only_investigation(root / "investigations")
            saved = investigation / "phases" / "01-design" / agent_module.CRASH_TRACEBACK
            self.assertIn("IndexError: list index out of range", saved.read_text(encoding="utf-8"))
            self.assertIn("Traceback", saved.read_text(encoding="utf-8"))
            last = json.loads(
                (investigation / "trajectory.jsonl").read_text(encoding="utf-8").splitlines()[-1])
            self.assertEqual(last["type"], "phase_error")
            self.assertEqual(last["reason"], "crashed: IndexError: list index out of range")
            self.assertEqual(Path(last["traceback"]), saved)
            # Nothing is left to run it, so the study does not stay "running".
            record = study_module.load(investigation)
            self.assertEqual(record["status"], "failed")
            self.assertEqual(record["failure"],
                             "design crashed: IndexError: list index out of range")
            self.assertIn("finished", record)

    def test_completed_design_keeps_its_timestamp_directory(self) -> None:
        """The investigation keeps its timestamp name; model and scale stay in the trajectory."""
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory).resolve()
            (root / "contracts").mkdir()
            (root / "contracts" / "contract_catalog.yml").write_text("version: 1\n")
            results = root / "results"
            results.mkdir()

            def design_phase(**kwargs):
                trajectory = kwargs["trajectory"]
                workspace = kwargs["workspace"]
                submitted = workspace.run_directory / "submitted-experiment.yml"
                submitted.write_text(_SPEC)
                workspace.status_dir.joinpath("42.json").write_text(json.dumps({
                    "code": "42",
                    "spec": str(submitted),
                    "log": str(workspace.run_directory / "bexhoma.log"),
                    "provenance": {
                        "contract_catalog.yml": str(
                            workspace.run_directory / "submitted-contract_catalog.yml"
                        ),
                    },
                }))
                trajectory.record(
                    "meta", phase="design", model="Qwen/Qwen3.8-27B-FP8",
                    budgets={"followups": 1},
                )
                trajectory.record("task", text="question")
                outcome = {
                    "summary": "design account", "code": "42",
                    "submitted_spec": str(submitted), "followups_remaining": 1,
                }
                trajectory.record("outcome", **outcome)
                return outcome

            argv = [
                "agent", "--model", "Qwen/Qwen3.8-27B-FP8",
                "--root", str(root), "--trajectories", "investigations",
                "--results", str(results), "--environment", "", "--method", "",
                "--status", "durable-status",
                "--task", "question",
            ]
            with (
                mock.patch("sys.argv", argv),
                mock.patch(
                    "agent.harness.agent.model_client.ChatModel"
                ) as model_class,
                mock.patch(
                    "agent.harness.agent.run_design", side_effect=design_phase
                ),
            ):
                model_class.return_value.model = "Qwen/Qwen3.8-27B-FP8"
                self.assertEqual(agent_main(), 0)

            investigation = _only_investigation(root / "investigations")
            self.assertRegex(investigation.name, r"^\d{8}T\d{12}(-\d{2})?$")
            events = [
                json.loads(line)
                for line in (investigation / "trajectory.jsonl").read_text().splitlines()
            ]
            self.assertFalse(any(event["type"].startswith("investigation_")
                                 for event in events))
            task, specification, code, followups = _carry_forward(
                investigation, root
            )
            self.assertEqual((task, specification, code, followups), (
                "question", _SPEC, "42", 1,
            ))
            status = json.loads(
                (root / "durable-status" / "42.json").read_text()
            )
            self.assertEqual(
                Path(status["spec"]),
                investigation / "phases" / "01-design" / "submitted-experiment.yml",
            )
            self.assertTrue(Path(status["log"]).is_relative_to(investigation))
            self.assertTrue(
                Path(status["provenance"]["contract_catalog.yml"]).is_relative_to(
                    investigation
                )
            )

    def test_a_submitted_design_without_a_summary_still_succeeds(self) -> None:
        """An empty closing message is not a phase failure once an experiment ran."""
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "contracts").mkdir()
            (root / "contracts" / "contract_catalog.yml").write_text("version: 1\n")
            results = root / "results"
            results.mkdir()

            def design_phase(**kwargs):
                trajectory = kwargs["trajectory"]
                submitted = kwargs["workspace"].run_directory / "submitted-experiment.yml"
                submitted.write_text(_SPEC)
                trajectory.record(
                    "meta", phase="design", model="qwen3.5:9b", budgets={"followups": 1},
                )
                trajectory.record("task", text="question")
                outcome = {
                    "summary": "", "code": "77", "phase_complete": True,
                    "validated_path": "inbox/spec.yml",
                    "submitted_spec": str(submitted), "followups_remaining": 1,
                }
                trajectory.record("outcome", **outcome)
                return outcome

            argv = [
                "agent", "--model", "qwen3.5:9b", "--root", str(root),
                "--trajectories", "investigations", "--results", str(results),
                "--environment", "", "--method", "", "--task", "question",
            ]
            stderr = io.StringIO()
            with (
                mock.patch("sys.argv", argv),
                mock.patch(
                    "agent.harness.agent.model_client.ChatModel"
                ) as model_class,
                mock.patch(
                    "agent.harness.agent.run_design", side_effect=design_phase
                ),
                contextlib.redirect_stderr(stderr),
            ):
                model_class.return_value.model = "qwen3.5:9b"
                self.assertEqual(agent_main(), 0)

            self.assertIn("no closing answer", stderr.getvalue())
            self.assertNotIn("submitted no experiment", stderr.getvalue())
            investigation = _only_investigation(root / "investigations")
            self.assertNotIn("-sf", investigation.name)
            phase_report = (
                investigation / "reports" / "01-design.md"
            ).read_text()
            self.assertIn("Submitted experiment 77", phase_report)

    def test_an_unreachable_endpoint_reads_like_the_other_setup_errors(self) -> None:
        """A wrong --base-url is a misconfiguration, not a crash to decipher."""
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "contracts").mkdir()
            (root / "contracts" / "contract_catalog.yml").write_text("version: 1\n")
            (root / "results").mkdir()

            argv = [
                "agent", "--model", "fake", "--root", str(root),
                "--trajectories", "investigations", "--results", str(root / "results"),
                "--environment", "", "--method", "", "--task", "question",
                "--base-url", "http://127.0.0.1:9/v1",
            ]
            unreachable = ModelUnreachable("no answer from http://127.0.0.1:9/v1")
            stderr = io.StringIO()
            with (
                mock.patch("sys.argv", argv),
                mock.patch("agent.harness.agent.model_client.ChatModel"),
                mock.patch("agent.harness.agent.run_design", side_effect=unreachable),
                contextlib.redirect_stderr(stderr),
            ):
                # Exit 2 is what every other misconfiguration in main() returns.
                self.assertEqual(agent_main(), 2)

            self.assertIn("no answer from the model endpoint", stderr.getvalue())
            self.assertIn("http://127.0.0.1:9/v1", stderr.getvalue())
            # The abandoned phase stays auditable rather than vanishing.
            log = next((root / "investigations").glob("*/trajectory.jsonl"))
            events = [json.loads(line) for line in log.read_text().splitlines()]
            self.assertEqual(events[-1]["type"], "aborted")

    def test_a_handbook_path_that_names_no_file_is_refused(self) -> None:
        """Silently designing without it would run the ablation's other arm."""
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "contracts").mkdir()
            (root / "contracts" / "contract_catalog.yml").write_text("version: 1\n")
            (root / "results").mkdir()

            argv = [
                "agent", "--model", "fake", "--root", str(root),
                "--trajectories", "investigations", "--results", str(root / "results"),
                "--environment", "", "--task", "question",
                "--method", "agent/experiment_design_handbok.md",
            ]
            stderr = io.StringIO()
            with (
                mock.patch("sys.argv", argv),
                mock.patch("agent.harness.agent.model_client.ChatModel"),
                mock.patch("agent.harness.agent.run_design") as design,
                contextlib.redirect_stderr(stderr),
            ):
                self.assertEqual(agent_main(), 2)

            design.assert_not_called()
            self.assertIn("no experiment design handbook at", stderr.getvalue())

    def test_an_exhausted_context_window_is_reported_and_recorded(self) -> None:
        """A phase that outgrew the window must say so, not die mid-turn."""
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "contracts").mkdir()
            (root / "contracts" / "contract_catalog.yml").write_text("version: 1\n")
            (root / "results").mkdir()

            argv = [
                "agent", "--model", "fake", "--root", str(root),
                "--trajectories", "investigations", "--results", str(root / "results"),
                "--environment", "", "--method", "", "--task", "question", "--max-tokens", "32768",
            ]
            exhausted = ContextWindowExhausted("0 of 65536 tokens left for an answer")
            stderr = io.StringIO()
            with (
                mock.patch("sys.argv", argv),
                mock.patch("agent.harness.agent.model_client.ChatModel"),
                mock.patch("agent.harness.agent.run_design", side_effect=exhausted),
                contextlib.redirect_stderr(stderr),
            ):
                self.assertEqual(agent_main(), 2)

            self.assertIn("context window", stderr.getvalue())
            self.assertIn("32768", stderr.getvalue())
            log = next((root / "investigations").glob("*/trajectory.jsonl"))
            events = [json.loads(line) for line in log.read_text().splitlines()]
            self.assertEqual(events[-1]["type"], "aborted")
            self.assertEqual(events[-1]["reason"], "context window exhausted")

    def test_cli_reuses_one_investigation_and_writes_one_result_answer(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "contracts").mkdir()
            (root / "contracts" / "contract_catalog.yml").write_text("version: 1\n")
            results = root / "results"
            results.mkdir()

            def design_phase(**kwargs):
                trajectory = kwargs["trajectory"]
                trajectory.record("meta", phase="design", budgets={"followups": 1})
                trajectory.record("task", text="question")
                outcome = {
                    "summary": "design account", "code": "42",
                    "submitted_spec": None, "followups_remaining": 1,
                }
                trajectory.record("outcome", **outcome)
                return outcome

            design_argv = [
                "agent", "--model", "fake", "--root", str(root),
                "--trajectories", "investigations", "--results", str(results),
                "--environment", "", "--method", "", "--task", "question",
            ]
            with (
                mock.patch("sys.argv", design_argv),
                mock.patch("agent.harness.agent.model_client.ChatModel"),
                mock.patch("agent.harness.agent.run_design", side_effect=design_phase),
            ):
                self.assertEqual(agent_main(), 0)

            # "investigations" also holds the shared inbox/ and status/
            # directories now, siblings of the investigation directories.
            investigations = [
                path for path in (root / "investigations").iterdir()
                if (path / "trajectory.jsonl").is_file()
            ]
            self.assertEqual(len(investigations), 1)
            investigation = investigations[0]
            self.assertFalse((investigation / "answer.md").exists())

            report = results / "42" / "report" / "index.md"
            report.parent.mkdir(parents=True)
            report.write_text("finished\n")

            def interpret_phase(**kwargs):
                trajectory = kwargs["trajectory"]
                trajectory.record("meta", phase="interpret", report=str(report))
                trajectory.record("task", text="question")
                outcome = {
                    "summary": "# Result interpretation\n\nCurrent result only",
                    "code": None, "followups_remaining": 1,
                    "phase_complete": True,
                }
                trajectory.record("outcome", **outcome)
                return outcome

            interpret_argv = [
                "agent", "--phase", "interpret", "--model", "fake",
                "--root", str(root), "--trajectories", "investigations",
                "--results", str(results), "--environment", "", "--method", "",
                "--run", str(investigation),
            ]
            with (
                mock.patch("sys.argv", interpret_argv),
                mock.patch("agent.harness.agent.model_client.ChatModel"),
                mock.patch("agent.harness.agent.run_interpret", side_effect=interpret_phase),
            ):
                self.assertEqual(agent_main(), 0)

            self.assertEqual([
                path for path in (root / "investigations").iterdir()
                if (path / "trajectory.jsonl").is_file()
            ], [investigation])
            self.assertTrue((investigation / "reports" / "01-design.md").is_file())
            self.assertTrue((investigation / "reports" / "02-interpret.md").read_text().startswith(
                "# Result interpretation\n\nCurrent result only\n\n---\n\n_Model: "))
            # The answer lists the study's experiments, then the model's answer unchanged.
            answer = (investigation / "answer.md").read_text()
            self.assertTrue(answer.startswith(f"# Study {investigation.name}\n"), answer)
            self.assertIn("### 1. Experiment 42 (initial)", answer)
            self.assertIn("No `agent_summary.yml`", answer)
            self.assertIn(
                "## Answer\n\n# Result interpretation\n\nCurrent result only\n\n---\n\n_Model: ",
                answer)
            record = yaml.safe_load((investigation / "study.yml").read_text())
            self.assertEqual(record["status"], "answered")
            self.assertEqual(record["study_id"], investigation.name)
            self.assertEqual(record["experiments"], [{
                "code": "42", "role": "initial", "follow_up_of": None,
                "scaling_factor": None, "standing": "failed", "failure": "not interpreted"}])
            phases = [
                json.loads(line).get("phase")
                for line in (investigation / "trajectory.jsonl").read_text().splitlines()
                if json.loads(line).get("type") == "meta"
            ]
            self.assertEqual(phases, ["design", "interpret"])

    def test_cli_interprets_an_exact_report_without_local_run_state(self) -> None:
        """The portable path needs only one result folder and model endpoint."""
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory).resolve()
            contracts = root / "contracts"
            contracts.mkdir()
            shutil.copyfile(
                Path("contracts/contract_catalog.yml"),
                contracts / "contract_catalog.yml",
            )
            results = root / "results"
            report = results / "42" / "report" / "index.md"
            report.parent.mkdir(parents=True)
            report.write_text("finished\n")
            (results / "42" / "experiment.yml").write_text(_SPEC)
            shutil.copyfile(
                Path("contracts/contract_result.yml"),
                results / "42" / "contract_result.yml",
            )

            def interpret_phase(**kwargs):
                self.assertEqual(kwargs["report_path"], str(report))
                self.assertEqual(
                    kwargs["task"], "one system is faster under concurrency"
                )
                self.assertEqual(kwargs["specification"], _SPEC)
                trajectory = kwargs["trajectory"]
                trajectory.record("meta", phase="interpret", report=str(report))
                return {
                    "summary": "One-result answer", "code": None,
                    "phase_complete": True,
                }

            argv = [
                "agent", "--phase", "interpret", "--model", "fake",
                "--root", str(root), "--trajectories", "investigations",
                "--environment", "", "--method", "", "--report", str(report),
            ]
            with (
                mock.patch("sys.argv", argv),
                mock.patch("agent.harness.agent.model_client.ChatModel"),
                mock.patch(
                    "agent.harness.agent.run_interpret", side_effect=interpret_phase
                ),
            ):
                self.assertEqual(agent_main(), 0)

            investigation = _only_investigation(root / "investigations")
            self.assertTrue(
                (investigation / "answer.md").read_text().startswith(
                    "One-result answer\n\n---\n\n_Model: ")
            )

    def test_only_completed_interpretation_creates_answer(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            investigation = Path(directory)
            trajectory = Trajectory(investigation)

            first_report, first_answer = _write_reports(
                investigation, trajectory, 1, "design", "design account", False
            )
            self.assertEqual(first_report.read_text(), "design account\n")
            self.assertIsNone(first_answer)
            self.assertFalse((investigation / "answer.md").exists())

            final_report, final_answer = _write_reports(
                investigation, trajectory, 2, "interpret", "one result", True
            )
            self.assertEqual(final_report.read_text(), "one result\n")
            self.assertEqual(final_answer, investigation / "answer.md")
            self.assertEqual(final_answer.read_text(), "one result\n")

    def test_a_phase_report_discloses_the_validated_settings(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            investigation = Path(directory)
            phase = investigation / "phases" / "01-design"
            phase.mkdir(parents=True)
            (phase / "validated-experiment.yml").write_text(_SPEC, encoding="utf-8")

            report, _ = _write_reports(
                investigation, Trajectory(investigation), 1, "design", "design account",
                False, "Model: m", catalog_path=Path("contracts/contract_catalog.yml"))

            text = report.read_text(encoding="utf-8")
            self.assertTrue(text.startswith("design account\n\n## Settings that differ between systems"))
            self.assertIn("| `duckdb.threads` | — | 4 (derive: cpu_limit) |", text)
            self.assertTrue(text.endswith("---\n\n_Model: m_\n"))

    def test_reasoning_trace_renders_this_phases_turns_only(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            investigation = Path(directory)
            reports = investigation / "reports"
            reports.mkdir()
            events = [
                {"type": "meta", "phase": "design"},
                {"type": "task", "text": "question"},
                {"type": "assistant", "turn": 1,
                 "reasoning": "Read the catalog first.", "text": ""},
                {"type": "tool_call", "turn": 1, "tool": "read_file",
                 "args": {"path": "contracts/contract_catalog.yml"},
                 "result": {"bytes": 100}},
                {"type": "assistant", "turn": 2,
                 "reasoning": "Ten gigabytes -> scaling_factor: 10.", "text": ""},
                {"type": "tool_call", "turn": 2, "tool": "write_file",
                 "args": {"path": "inbox/x.yml", "text": "mode: run\ntitle: x\n"},
                 "result": {"written": "inbox/x.yml", "bytes": 20}},
                {"type": "tool_call", "turn": 2, "tool": "validate",
                 "args": {"path": "inbox/x.yml"}, "result": {"valid": True, "errors": []}},
                {"type": "assistant", "turn": 3, "reasoning": "", "text": "done"},
            ]
            # A prior phase's turn must not leak into this phase's trace.
            (investigation / "trajectory.jsonl").write_text(
                json.dumps({"type": "assistant", "turn": 1, "reasoning": "earlier phase"})
                + "\n" + "".join(json.dumps(event) + "\n" for event in events),
                encoding="utf-8",
            )

            trace = _write_reasoning_trace(
                investigation / "trajectory.jsonl", reports, 1, "design"
            )

            text = trace.read_text(encoding="utf-8")
            self.assertNotIn("earlier phase", text)
            self.assertIn("## Turn 1", text)
            self.assertIn("Read the catalog first.", text)
            self.assertIn("## Turn 2", text)
            self.assertIn("Ten gigabytes -> scaling_factor: 10.", text)
            self.assertIn("→ validate inbox/x.yml -- passed", text)
            self.assertIn("```yaml\nmode: run\ntitle: x\n```", text)
            self.assertIn("## Turn 3", text)
            self.assertIn("_(no reasoning recorded for this turn)_", text)
            self.assertEqual(trace, reports / "01-design-reasoning.md")

    def test_phase_number_counts_all_phases_in_one_trajectory(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            investigation = Path(directory)
            (investigation / "trajectory.jsonl").write_text(
                "".join(json.dumps(event) + "\n" for event in (
                    {"type": "meta", "phase": "design"},
                    {"type": "outcome", "code": "41"},
                    {"type": "meta", "phase": "interpret"},
                    {"type": "outcome", "code": "42"},
                )),
                encoding="utf-8",
            )

            self.assertEqual(_phase_number(investigation), 3)

    def test_agents_started_on_the_same_clock_tick_get_their_own_directory(self) -> None:
        """A shared timestamp name would interleave two agents' trajectories."""
        with tempfile.TemporaryDirectory() as directory:
            trajectories = Path(directory)
            with mock.patch.object(agent_module, "datetime") as clock:
                clock.now.return_value.strftime.return_value = "20260927T100000000000"
                first = agent_module._new_investigation_directory(trajectories)
                second = agent_module._new_investigation_directory(trajectories)

            self.assertEqual(first.name, "20260927T100000000000")
            self.assertEqual(second.name, "20260927T100000000000-01")
            self.assertTrue(first.is_dir() and second.is_dir())

    def test_stages_expose_only_the_tools_they_need(self) -> None:
        def names(schemas):
            return {tool["function"]["name"] for tool in schemas}
        self.assertEqual(
            names(INTERPRET_TOOLS),
            {
                "read_file", "assess_comparison_quality", "record_interpretation",
            },
        )
        self.assertEqual(
            names(FOLLOWUP_AUTHOR_TOOLS),
            {"read_file", "write_file", "validate", "submit"},
        )

    def test_concise_question_keeps_operational_context_out_of_user_message(self) -> None:
        question = "At SF10, which system handles concurrent reporting better?"

        messages = prompts.design_messages(
            task=question, catalog_path="contracts/contract_catalog.yml",
            environment_path="environment.yml",
            method_path="agent/handbook/handbook.md", inbox="inbox",
            attempts=3, followups=1,
        )

        self.assertEqual(messages[1], {"role": "user", "content": question})
        self.assertIn("contracts/contract_catalog.yml", messages[0]["content"])
        self.assertIn("environment.yml", messages[0]["content"])
        self.assertIn("no shell", messages[0]["content"])

    def test_withholding_submit_leaves_every_phase_tool_list_intact(self) -> None:
        """A dry run must not take submit away from the phases that still need it."""
        def names(schemas):
            return {tool["function"]["name"] for tool in schemas}

        # Two names for one list would let a dry run disarm a later real run.
        self.assertIsNot(FOLLOWUP_AUTHOR_TOOLS, DESIGN_TOOLS)

        withheld = without_submit(DESIGN_TOOLS)

        self.assertNotIn("submit", names(withheld))
        self.assertIn("submit", names(DESIGN_TOOLS))
        self.assertIn("submit", names(FOLLOWUP_AUTHOR_TOOLS))

    @unittest.skipIf(sys.platform == "win32", "POSIX absolute path")
    def test_result_root_comes_from_the_config_bexhoma_reads(self) -> None:
        """Agent and Bexhoma must agree on the folder without a second setting."""
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            config = root / "cluster.config"

            config.write_text("{'benchmarker': {'resultfolder': 'benchmarks'}}")
            self.assertEqual(default_result_root(root), root / "benchmarks")

            config.write_text("{'benchmarker': {'resultfolder': '/srv/benchmarks'}}")
            self.assertEqual(default_result_root(root), Path("/srv/benchmarks"))

            # Bexhoma normalises Windows paths, so this side has to as well.
            config.write_text("{'benchmarker': {'resultfolder': 'C:\\\\bench'}}")
            self.assertEqual(default_result_root(root), Path("/bench"))

    def test_result_root_is_absent_rather_than_guessed(self) -> None:
        """No configuration must not silently become somebody's home directory."""
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            self.assertIsNone(default_result_root(root))

            (root / "cluster.config").write_text("{'benchmarker': {}}")
            self.assertIsNone(default_result_root(root))

            (root / "cluster.config").write_text("not a python literal {")
            self.assertIsNone(default_result_root(root))

    def test_carry_forward_prefers_immutable_submitted_spec(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            run = Path(directory)
            (run / "submitted-experiment.yml").write_text("immutable\n")
            events = [
                {"type": "meta", "budgets": {"followups": 1}},
                {"type": "task", "text": "question"},
                {"type": "outcome", "validated_path": "inbox/mutable.yml", "code": "42"},
            ]
            (run / "trajectory.jsonl").write_text(
                "".join(json.dumps(event) + "\n" for event in events))
            task, specification, code, followups = _carry_forward(
                run, Path(directory)
            )
            self.assertEqual(
                (task, specification, code, followups),
                ("question", "immutable\n", "42", 1),
            )

    def test_interpret_prompt_is_scoped_to_one_result(self) -> None:
        messages = prompts.interpret_messages(
            task="Which configuration is faster?",
            report_path="results/42/report/index.md",
            result_contract_path="results/42/contract_result.yml",
            specification=_SPEC,
        )

        system = messages[0]["content"]
        self.assertIn("read this one result", system)
        self.assertIn("answer_contract", system)
        self.assertIn("Discuss this experiment", system)
        self.assertNotIn("previous experiment", messages[1]["content"])
        # An initial experiment has no lineage, so its prompt names none.
        self.assertNotIn("Earlier experiments of this investigation", system)

    def test_interpret_prompt_names_the_chapters_without_their_lessons(self) -> None:
        """Naming which mistakes to avoid would move the guidance into the prompt,
        leaving no way to tell whether a better verdict came from the handbook."""
        messages = prompts.interpret_messages(
            task="Which configuration is faster?",
            report_path="results/42/report/index.md",
            result_contract_path="results/42/contract_result.yml",
            specification=_SPEC,
            method_path="agent/handbook/handbook.md",
        )

        system = messages[0]["content"]
        self.assertIn("agent/handbook/handbook.md", system)
        for section in prompts.INTERPRET_METHOD_SECTIONS:
            self.assertIn(section, system)
        for lesson in ("aggregate", "per-client", "latency alongside", "bound the"):
            self.assertNotIn(lesson, system)

    def test_interpret_prompt_carries_no_requirement_without_a_handbook(self) -> None:
        messages = prompts.interpret_messages(
            task="Which configuration is faster?",
            report_path="results/42/report/index.md",
            result_contract_path="results/42/contract_result.yml",
            specification=_SPEC,
        )

        self.assertNotIn("Method before verdict", messages[0]["content"])
        self.assertNotIn("opens the handbook", messages[0]["content"])

    def test_interpret_prompt_says_read_file_opens_the_handbook(self) -> None:
        """Told only to follow the report's links, models looked for the handbook
        relative to the report and guessed paths for turns on end."""
        messages = prompts.interpret_messages(
            task="Which configuration is faster?",
            report_path="/state/results/42/report/index.md",
            result_contract_path="/state/results/42/contract_result.yml",
            specification=_SPEC,
            method_path="agent/handbook/handbook.md",
        )

        system = messages[0]["content"]
        read_file = system[system.index("- read_file("):system.index("- assess_comparison_quality(")]
        self.assertIn("It also opens the handbook at agent/handbook/handbook.md.", read_file)
        self.assertIn("the report does not link to it", system)


@unittest.skipIf(sys.platform == "win32", "uses the POSIX true/false commands")
class ClusterCredentialTest(unittest.TestCase):
    """A design phase can outlive the cluster session it was launched with."""

    def setUp(self) -> None:
        self.submit = submit_adapter
        self.previous = os.environ.get("AGENT_CLUSTER_LOGIN")

    def tearDown(self) -> None:
        if self.previous is None:
            os.environ.pop("AGENT_CLUSTER_LOGIN", None)
        else:
            os.environ["AGENT_CLUSTER_LOGIN"] = self.previous

    def test_no_configured_command_is_not_an_error(self) -> None:
        os.environ.pop("AGENT_CLUSTER_LOGIN", None)

        self.assertIsNone(self.submit.refresh_cluster_credentials())

    def test_a_failed_login_stops_the_submission(self) -> None:
        """Submitting on an expired session wastes the whole design phase."""
        os.environ["AGENT_CLUSTER_LOGIN"] = "echo denied >&2; exit 3"

        with self.assertRaises(RuntimeError) as raised:
            self.submit.refresh_cluster_credentials()

        self.assertIn("denied", str(raised.exception))

    def test_a_successful_login_lets_the_submission_proceed(self) -> None:
        os.environ["AGENT_CLUSTER_LOGIN"] = "true"

        self.assertIsNone(self.submit.refresh_cluster_credentials())


class ValidateCliTest(unittest.TestCase):
    """The structured verdict is reachable from the command line, not only the tool."""

    def setUp(self) -> None:
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name)
        (self.root / "contracts").mkdir()
        shutil.copyfile(
            Path("contracts") / "contract_catalog.yml",
            self.root / "contracts" / "contract_catalog.yml",
        )
        self.catalog = str(self.root / "contracts" / "contract_catalog.yml")
        self.environment = self.root / "environment.yml"
        self.environment.write_text(_ENVIRONMENT)
        self.spec = self.root / "experiment.yml"
        self.spec.write_text(_SPEC)

    def _run(self, *argv: str) -> tuple[int, dict[str, Any]]:
        """Run the CLI, returning its exit code and the parsed JSON verdict."""
        captured = io.StringIO()
        with contextlib.redirect_stdout(captured):
            code = validate_cli.main(list(argv))
        return code, json.loads(captured.getvalue())

    def test_a_valid_specification_exits_zero_with_a_verdict(self) -> None:
        code, verdict = self._run(
            str(self.spec), "--catalog", self.catalog,
            "--environment", str(self.environment),
        )

        self.assertEqual(code, 0)
        self.assertTrue(verdict["valid"], verdict.get("errors"))
        self.assertTrue(verdict["environment_checked"])

    def test_a_methodology_violation_exits_one_and_names_the_principle(self) -> None:
        self.spec.write_text(_SPEC.replace(
            "hypothesis: one system is faster under concurrency",
            "hypothesis: both systems perform acceptably under concurrency"))

        code, verdict = self._run(
            str(self.spec), "--catalog", self.catalog,
            "--environment", str(self.environment),
        )

        self.assertEqual(code, 1)
        self.assertFalse(verdict["valid"])
        self.assertIn("M1.1", verdict["errors"][0]["message"])

    def test_an_empty_environment_skips_the_cluster_fit_checks(self) -> None:
        code, verdict = self._run(
            str(self.spec), "--catalog", self.catalog, "--environment", "",
        )

        self.assertEqual(code, 0)
        self.assertFalse(verdict["environment_checked"])

    def test_a_missing_specification_is_reported_as_a_parse_failure(self) -> None:
        code, verdict = self._run(
            str(self.root / "absent.yml"), "--catalog", self.catalog,
            "--environment", str(self.environment),
        )

        self.assertEqual(code, 1)
        self.assertEqual(verdict["errors"][0]["stage"], "parse")

    def test_the_environment_argument_is_required(self) -> None:
        """A silent skip that still exits zero is the confusing case to prevent."""
        with self.assertRaises(SystemExit):
            validate_cli.main([str(self.spec), "--catalog", self.catalog])


class HarnessRevisionTest(unittest.TestCase):
    def test_a_trajectory_identifies_the_harness_that_drove_it(self) -> None:
        """Comparing two runs is only sound when the harness is comparable too."""
        record = revision.harness_revision()

        self.assertEqual(record["version"], revision.HARNESS_VERSION)
        self.assertRegex(record["version"], r"^\d+\.\d+\.\d+$")
        self.assertEqual(len(record["text_sha256"]), 64)
        self.assertEqual(len(record["sources_sha256"]), 64)
        self.assertTrue(record["bexhoma_version"])
        # Nothing is read from git: bexhoma also runs from a package or an image.
        self.assertNotIn("commit", record)

    def test_model_visible_text_matches_the_recorded_version(self) -> None:
        """Text the model reads changed: bump HARNESS_VERSION, then TEXT_FINGERPRINT."""
        self.assertEqual(
            revision.text_fingerprint(), revision.TEXT_FINGERPRINT,
            "the harness text the model can read has changed. Bump "
            "HARNESS_VERSION in agent/harness/revision.py (minor if the model "
            "sees the change, patch if not) and set TEXT_FINGERPRINT to "
            f"{revision.text_fingerprint()}",
        )

    def test_comments_and_docstrings_leave_the_text_fingerprint_alone(self) -> None:
        """Only text that can reach the model counts, not notes for readers."""
        plain = 'def f():\n    return {"error": "refused"}\n'
        annotated = (
            '"""Module notes."""\n# a comment\ndef f():\n'
            '    """Why it refuses."""\n    return {"error": "refused"}\n'
        )

        self.assertEqual(revision._text_literals(plain), revision._text_literals(annotated))
        self.assertNotEqual(
            revision._text_literals(plain),
            revision._text_literals(plain.replace("refused", "declined")),
        )

    def test_f_string_text_counts_and_its_placeholders_do_not(self) -> None:
        literals = revision._text_literals('x = f"budget of {limit} is exhausted"\n')

        self.assertIn("budget of ", literals)
        self.assertIn(" is exhausted", literals)

    def test_editing_the_harness_changes_the_recorded_fingerprint(self) -> None:
        """An uncommitted edit is exactly what a version alone would miss."""
        before = revision.sources_sha256()
        extra = Path(agent_module.__file__).resolve().parent / "_fingerprint_probe.py"
        extra.write_text("# temporary\n", encoding="utf-8")
        self.addCleanup(extra.unlink)

        self.assertNotEqual(revision.sources_sha256(), before)

    def test_line_endings_do_not_change_the_source_digest(self) -> None:
        """A Windows checkout and a Linux image of the same code digest alike."""
        with tempfile.TemporaryDirectory() as directory:
            lf, crlf = Path(directory, "lf.py"), Path(directory, "crlf.py")
            lf.write_bytes(b"x = 1\ny = 2\n")
            crlf.write_bytes(b"x = 1\r\ny = 2\r\n")

            self.assertEqual(revision._normalised(lf), revision._normalised(crlf))


def _http_response(status: int) -> httpx.Response:
    """Build a real response with no headers, as the openai errors inspect it."""
    return httpx.Response(status, request=httpx.Request("POST", "http://model"))


class ChatModelTest(unittest.TestCase):
    @staticmethod
    def _model(max_tokens: int = 100, window: Any = None, usage: Any = None) -> ChatModel:
        """Build a client whose server answers with one canned completion.

        :param max_tokens: Configured per-turn ceiling.
        :param window: ``max_model_len`` the served model publishes, or ``None``
            to publish none at all.
        :param usage: Usage payload the server reports, if any.
        """
        message = mock.Mock()
        message.content = "answer"
        message.tool_calls = []
        message.model_dump.return_value = {
            "role": "assistant", "content": "answer", "reasoning": "hidden",
        }
        reported = mock.Mock()
        reported.model_dump.return_value = usage or {"completion_tokens": 12}
        choice = mock.Mock(message=message, finish_reason="stop")
        response = mock.Mock(choices=[choice], usage=reported)
        model = ChatModel.__new__(ChatModel)
        model.model = "fake"
        model.base_url = "http://fake/v1"
        model.temperature = 0.0
        model.max_tokens = max_tokens
        model.enable_thinking = False
        model.extra_body = {}
        model._context_window = None
        model._context_window_asked = False
        model._counted_messages = 0
        model._counted_prompt_tokens = 0
        model._tokenize_url = None
        model._http = mock.Mock()
        model._sleep = mock.Mock()
        model._client = mock.Mock()
        model._client.chat.completions.create.return_value = response
        served = mock.Mock(id="fake")
        if window is None:
            del served.max_model_len
        else:
            served.max_model_len = window
        model._client.models.list.return_value = mock.Mock(data=[served])
        return model

    @staticmethod
    def _rate_limited() -> RateLimitError:
        """Build the refusal a metered endpoint raises, with no retry-after header."""
        response = _http_response(429)
        return RateLimitError("rate limit exceeded", response=response, body=None)

    @staticmethod
    def _bad_request(message: str) -> BadRequestError:
        """Build the 400 a server raises, carrying ``message`` as its text."""
        return BadRequestError(message, response=_http_response(400), body=None)

    def test_a_metered_endpoint_refusing_a_turn_is_waited_out(self) -> None:
        """A per-minute quota clears on its own; losing the phase to it does not."""
        model = self._model()
        answer = model._client.chat.completions.create.return_value
        model._client.chat.completions.create.side_effect = [
            self._rate_limited(), self._rate_limited(), answer,
        ]

        reply = model.reply([{"role": "user", "content": "question"}])

        self.assertEqual(reply.text, "answer")
        self.assertEqual(model._sleep.call_count, 2)
        first, second = (call.args[0] for call in model._sleep.call_args_list)
        self.assertGreater(second, first)

    def test_a_momentary_server_failure_is_waited_out_too(self) -> None:
        """A hosted endpoint out of capacity recovers; the investigation should survive it."""
        model = self._model()
        answer = model._client.chat.completions.create.return_value
        failure = InternalServerError(
            "upstream connect error", response=_http_response(503), body=None)
        model._client.chat.completions.create.side_effect = [failure, answer]

        reply = model.reply([{"role": "user", "content": "question"}])

        self.assertEqual(reply.text, "answer")
        self.assertEqual(model._sleep.call_count, 1)

    def test_a_self_hosted_server_that_dropped_the_connection_is_waited_out(self) -> None:
        """A restart of the local server should not lose the investigation either."""
        model = self._model()
        answer = model._client.chat.completions.create.return_value
        failure = APIConnectionError(message="Connection error.", request=httpx.Request("POST", "http://model"))
        model._client.chat.completions.create.side_effect = [failure, answer]

        reply = model.reply([{"role": "user", "content": "question"}])

        self.assertEqual(reply.text, "answer")
        self.assertEqual(model._sleep.call_count, 1)

    def test_single_served_model_replaces_a_stale_configured_alias(self) -> None:
        """A dedicated endpoint makes its sole advertised identifier unambiguous."""
        model = self._model()
        model._client.models.list.return_value.data[0].id = "served-id"

        selected = model.resolve_served_model()

        self.assertEqual(selected, "served-id")
        self.assertEqual(model.model, "served-id")

    def test_exact_model_match_is_kept_on_a_multi_model_endpoint(self) -> None:
        """Discovery must not replace an explicit match with another model."""
        model = self._model()
        model._client.models.list.return_value.data.append(mock.Mock(id="other"))

        selected = model.resolve_served_model()

        self.assertEqual(selected, "fake")

    def test_multi_model_endpoint_requires_an_exact_configured_match(self) -> None:
        """Choosing arbitrarily between several advertised models is unsafe."""
        model = self._model()
        model.model = "missing"
        model._client.models.list.return_value.data.append(mock.Mock(id="other"))

        with self.assertRaises(ModelNotServed):
            model.resolve_served_model()

    def test_an_endpoint_that_never_stops_refusing_is_reported_as_unreachable(self) -> None:
        """Waiting forever would hide a quota that is exhausted, not merely busy."""
        model = self._model()
        model._client.chat.completions.create.side_effect = self._rate_limited()

        with self.assertRaises(ModelUnreachable):
            model.reply([{"role": "user", "content": "question"}])

    def test_a_server_that_never_comes_back_is_reported_as_unreachable(self) -> None:
        """A wrong --base-url must not hang the phase waiting for an answer."""
        model = self._model()
        model._client.chat.completions.create.side_effect = APIConnectionError(
            message="Connection error.", request=httpx.Request("POST", "http://model"))

        with self.assertRaises(ModelUnreachable):
            model.reply([{"role": "user", "content": "question"}])

    def test_a_window_published_under_the_hosted_name_is_honoured(self) -> None:
        """vLLM calls it max_model_len; a hosted API calls it max_context_length."""
        model = self._model(max_tokens=32768)
        served = model._client.models.list.return_value.data[0]
        served.max_context_length = 2000

        model.reply([{"role": "user", "content": "question"}])

        reserved = model._client.chat.completions.create.call_args.kwargs["max_tokens"]
        self.assertLessEqual(reserved, 2000)

    def test_current_reasoning_field_is_logged_but_not_replayed(self) -> None:
        model = self._model()

        reply = model.reply([{"role": "user", "content": "question"}])

        self.assertEqual(reply.reasoning, "hidden")
        self.assertNotIn("reasoning", reply.message)
        request = model._client.chat.completions.create.call_args.kwargs
        self.assertNotIn("extra_body", request)

    def test_no_temperature_is_sent_unless_one_was_given(self) -> None:
        """Without one, the server's default applies; zero is greedy, not unset."""
        model = self._model()
        model.temperature = None
        model.reply([{"role": "user", "content": "question"}])
        request = model._client.chat.completions.create.call_args.kwargs
        self.assertNotIn("temperature", request)

        for given in (0.0, 0.6):
            model.temperature = given
            model.reply([{"role": "user", "content": "question"}])
            request = model._client.chat.completions.create.call_args.kwargs
            self.assertEqual(request["temperature"], given)

    def test_the_temperature_flag_defaults_to_none(self) -> None:
        """No --temperature leaves the choice to the model server."""
        parser = agent_module._build_parser()
        self.assertIsNone(parser.parse_args([]).temperature)
        self.assertEqual(parser.parse_args(["--temperature", "0"]).temperature, 0.0)

    def test_the_turn_reports_its_finish_reason_and_generation_budget(self) -> None:
        """Both are needed to tell a truncated turn from a completed one."""
        model = self._model(max_tokens=256)
        model._client.chat.completions.create.return_value.choices[0].finish_reason = (
            "length"
        )

        reply = model.reply([{"role": "user", "content": "question"}])

        self.assertEqual(reply.finish_reason, "length")
        self.assertEqual(reply.generation_budget, 256)

    def test_a_finish_reason_the_server_omits_is_reported_as_unknown(self) -> None:
        """A non-string field (absent, or a test double) must not leak through."""
        model = self._model()
        model._client.chat.completions.create.return_value.choices[0].finish_reason = (
            mock.Mock()
        )

        reply = model.reply([{"role": "user", "content": "question"}])

        self.assertEqual(reply.finish_reason, "")

    def test_a_floating_alias_reports_the_snapshot_it_resolved_to(self) -> None:
        """A hosted API answering ``gpt-4o`` with a dated snapshot must be kept."""
        model = self._model()
        model._client.chat.completions.create.return_value.model = "gpt-4o-2024-08-06"

        reply = model.reply([{"role": "user", "content": "question"}])

        self.assertEqual(reply.response_model, "gpt-4o-2024-08-06")

    def test_a_response_model_the_server_omits_is_reported_as_unknown(self) -> None:
        """A non-string field (absent, or a test double) must not leak through."""
        model = self._model()
        del model._client.chat.completions.create.return_value.model

        reply = model.reply([{"role": "user", "content": "question"}])

        self.assertEqual(reply.response_model, "")

    def test_a_turn_reserves_only_what_the_context_window_leaves(self) -> None:
        """Asking for a fixed ceiling on a full conversation is what overflows."""
        model = self._model(max_tokens=32768, window=2000)

        model.reply([{"role": "user", "content": "question"}])

        reserved = model._client.chat.completions.create.call_args.kwargs["max_tokens"]
        self.assertLess(reserved, model.max_tokens)
        self.assertLessEqual(reserved, 2000)
        self.assertGreater(reserved, 0)

    def test_a_server_without_a_published_window_keeps_the_configured_ceiling(self) -> None:
        """Only a server that states its window may narrow the per-turn ceiling."""
        model = self._model(max_tokens=256)

        model.reply([{"role": "user", "content": "question"}])

        request = model._client.chat.completions.create.call_args.kwargs
        self.assertEqual(request["max_tokens"], 256)

    def test_a_conversation_with_no_room_left_stops_before_the_server_refuses(self) -> None:
        """A refused request would end the phase with no record of why."""
        model = self._model(max_tokens=32768, window=2000)

        with self.assertRaises(ContextWindowExhausted):
            model.reply([{"role": "user", "content": "filler " * 1000}])

        model._client.chat.completions.create.assert_not_called()

    def test_the_next_turn_is_sized_from_the_count_the_server_reported(self) -> None:
        """A local estimate of a long conversation would drift; the server's count does not."""
        model = self._model(max_tokens=32768, window=8000,
                            usage={"prompt_tokens": 6000, "completion_tokens": 12})
        messages: list[dict[str, Any]] = [{"role": "user", "content": "question"}]

        model.reply(messages)
        messages.append({"role": "assistant", "content": "answer"})
        model.reply(messages)

        reserved = model._client.chat.completions.create.call_args.kwargs["max_tokens"]
        self.assertLess(reserved, 8000 - 6000)

    def test_a_server_that_hid_its_window_is_retried_within_the_one_it_names(self) -> None:
        """A hosted endpoint often refuses with a 400 rather than advertising its window."""
        model = self._model(max_tokens=32768)
        answer = model._client.chat.completions.create.return_value
        model._client.chat.completions.create.side_effect = [
            self._bad_request(
                "This model's maximum context length is 8000 tokens. However, you "
                "requested 32768 output tokens and your prompt contains at least "
                "1500 input tokens, for a total of at least 34268 tokens."
            ),
            answer,
        ]

        reply = model.reply([{"role": "user", "content": "question"}])

        self.assertEqual(reply.text, "answer")
        self.assertEqual(model._context_window, 8000)
        reserved = model._client.chat.completions.create.call_args.kwargs["max_tokens"]
        self.assertLessEqual(reserved, 8000)

    def test_a_reply_ceiling_above_the_whole_window_is_retried_within_it(self) -> None:
        """A ceiling larger than the window alone is refused in a second phrasing.

        The wording is the BHT LLM API's, which names the window through
        ``max_model_len`` instead of "maximum context length".
        """
        model = self._model(max_tokens=65536)
        answer = model._client.chat.completions.create.return_value
        model._client.chat.completions.create.side_effect = [
            self._bad_request(
                "max_tokens=65536cannot be greater than "
                "max_model_len=max_total_tokens=32768. Please request fewer "
                "output tokens. (parameter=max_tokens, value=65536)"
            ),
            answer,
        ]

        reply = model.reply([{"role": "user", "content": "question"}])

        self.assertEqual(reply.text, "answer")
        self.assertEqual(model._context_window, 32768)
        reserved = model._client.chat.completions.create.call_args.kwargs["max_tokens"]
        self.assertLessEqual(reserved, 32768)

    def test_a_turn_with_no_tool_call_drops_an_empty_tool_calls_list(self) -> None:
        """A stray "tool_calls": [] must not survive into the replayed message.

        Some servers serialize a plain text turn with an explicit empty list
        rather than omitting the field, which exclude_none does not catch.
        Replayed unchanged, at least one vLLM chat template (llama3_json)
        rejects any history message whose tool_calls length is not exactly
        1 -- a text-only turn included -- with a 400 that has nothing to do
        with the request that then fails.
        """
        model = self._model()
        message = model._client.chat.completions.create.return_value.choices[0].message
        message.model_dump.return_value = {
            "role": "assistant", "content": "answer", "tool_calls": [],
        }

        reply = model.reply([{"role": "user", "content": "question"}])

        self.assertNotIn("tool_calls", reply.message)

    def test_more_than_one_tool_call_is_trimmed_to_the_first(self) -> None:
        """A message with several tool calls cannot be replayed by every
        chat template -- vLLM's llama3_json accepts exactly one -- so only
        the first survives into both the parsed reply and the message sent
        back into history, even though the model returned two.
        """
        model = self._model()
        first_call = mock.Mock(id="call_1")
        first_call.function.name = "read_file"
        first_call.function.arguments = '{"path": "a"}'
        second_call = mock.Mock(id="call_2")
        second_call.function.name = "write_file"
        second_call.function.arguments = '{"path": "b"}'
        message = model._client.chat.completions.create.return_value.choices[0].message
        message.tool_calls = [first_call, second_call]
        message.model_dump.return_value = {
            "role": "assistant",
            "tool_calls": [
                {"id": "call_1", "type": "function",
                 "function": {"name": "read_file", "arguments": '{"path": "a"}'}},
                {"id": "call_2", "type": "function",
                 "function": {"name": "write_file", "arguments": '{"path": "b"}'}},
            ],
        }

        reply = model.reply(
            [{"role": "user", "content": "question"}],
            tools=[{"type": "function", "function": {"name": "read_file"}}],
        )

        self.assertEqual([call.id for call in reply.tool_calls], ["call_1"])
        self.assertEqual(len(reply.message["tool_calls"]), 1)
        self.assertEqual(reply.message["tool_calls"][0]["id"], "call_1")

    def _reply_with_arguments(self, arguments: str) -> Reply:
        """Answer one turn with a single read_file call carrying ``arguments``."""
        model = self._model()
        call = mock.Mock(id="call_1")
        call.function.name = "read_file"
        call.function.arguments = arguments
        message = model._client.chat.completions.create.return_value.choices[0].message
        message.tool_calls = [call]
        message.model_dump.return_value = {
            "role": "assistant",
            "tool_calls": [{"id": "call_1", "type": "function",
                            "function": {"name": "read_file", "arguments": arguments}}],
        }
        return model.reply(
            [{"role": "user", "content": "question"}],
            tools=[{"type": "function", "function": {"name": "read_file"}}],
        )

    def test_glued_argument_objects_keep_only_the_first(self) -> None:
        """Gemma 4 behind OpenRouter glued its parallel calls into one argument
        string, and replaying it verbatim made the provider refuse every later
        request ("function.arguments must be valid JSON"). The first object is
        kept, as the first of several separate calls would be."""
        reply = self._reply_with_arguments('{"path": "a"}{"path": "b"}')

        self.assertIsNone(reply.tool_calls[0].decode_error)
        self.assertEqual(reply.tool_calls[0].arguments, {"path": "a"})
        self.assertEqual(reply.message["tool_calls"][0]["function"]["arguments"],
                         '{"path": "a"}')

    def test_structure_sent_as_text_is_decoded_and_replayed_decoded(self) -> None:
        """A list wrapped in a leftover parameter tag reaches the tool as a list,
        and the history shows the call as acted on (#1112)."""
        model = self._model()
        arguments = json.dumps({"rows": '<atem:parameter name="items">[1, 2]', "path": "a"})
        call = mock.Mock(id="call_1")
        call.function.name = "read_file"
        call.function.arguments = arguments
        message = model._client.chat.completions.create.return_value.choices[0].message
        message.tool_calls = [call]
        message.model_dump.return_value = {
            "role": "assistant",
            "tool_calls": [{"id": "call_1", "type": "function",
                            "function": {"name": "read_file", "arguments": arguments}}],
        }
        schema = {"type": "object", "properties": {"rows": {"type": "array"},
                                                   "path": {"type": "string"}}}
        with contextlib.redirect_stderr(io.StringIO()) as stderr:
            reply = model.reply([{"role": "user", "content": "question"}], tools=[
                {"type": "function", "function": {"name": "read_file", "parameters": schema}}])

        self.assertEqual(reply.tool_calls[0].arguments, {"rows": [1, 2], "path": "a"})
        self.assertEqual(reply.tool_calls[0].restored, ["rows"])
        self.assertEqual(json.loads(reply.message["tool_calls"][0]["function"]["arguments"]),
                         {"rows": [1, 2], "path": "a"})
        self.assertIn("decoded rows", stderr.getvalue())
        self.assertNotIn("several argument objects", stderr.getvalue())

    def test_undecodable_arguments_are_replayed_as_an_empty_object(self) -> None:
        """The model is told its call failed, and the history it is replayed in
        stays valid JSON so the next request is not refused as a whole."""
        reply = self._reply_with_arguments('{"path": ')

        self.assertIsNotNone(reply.tool_calls[0].decode_error)
        self.assertEqual(reply.message["tool_calls"][0]["function"]["arguments"], "{}")

    def test_parallel_tool_calls_is_sent_false_whenever_tools_are_offered(self) -> None:
        """A best-effort hint some servers honour at generation time; harmless
        either way since the reply is trimmed to one call regardless."""
        model = self._model()

        model.reply(
            [{"role": "user", "content": "question"}],
            tools=[{"type": "function", "function": {"name": "tool"}}],
        )

        request = model._client.chat.completions.create.call_args.kwargs
        self.assertIs(request["parallel_tool_calls"], False)

    def test_parallel_tool_calls_is_not_sent_without_tools(self) -> None:
        """Meaningless on a turn that offers no tools at all."""
        model = self._model()

        model.reply([{"role": "user", "content": "question"}])

        request = model._client.chat.completions.create.call_args.kwargs
        self.assertNotIn("parallel_tool_calls", request)

    def test_enable_thinking_is_not_sent_by_default(self) -> None:
        """Left off so a strict OpenAI-compatible server is not sent a field it
        does not recognise; opt-in only, see the --enable-thinking CLI flag."""
        model = self._model()

        model.reply([{"role": "user", "content": "question"}])

        request = model._client.chat.completions.create.call_args.kwargs
        self.assertNotIn("extra_body", request)

    def test_enable_thinking_true_asks_the_chat_template_for_reasoning(self) -> None:
        """vLLM's documented switch for a hybrid reasoning model (glm45, qwen3)."""
        model = self._model()
        model.enable_thinking = True

        model.reply([{"role": "user", "content": "question"}])

        request = model._client.chat.completions.create.call_args.kwargs
        self.assertEqual(
            request["extra_body"], {"chat_template_kwargs": {"enable_thinking": True}}
        )

    def test_extra_body_reaches_every_request_beside_the_thinking_switch(self) -> None:
        """OpenRouter's provider routing travels in the body, and turning on
        thinking must neither drop it nor be stored back into it."""
        model = self._model()
        model.extra_body = {"provider": {"quantizations": ["bf16"]}}
        model.enable_thinking = True

        model.reply([{"role": "user", "content": "question"}])

        request = model._client.chat.completions.create.call_args.kwargs
        self.assertEqual(request["extra_body"], {
            "provider": {"quantizations": ["bf16"]},
            "chat_template_kwargs": {"enable_thinking": True},
        })
        self.assertEqual(model.extra_body, {"provider": {"quantizations": ["bf16"]}})

    def test_thinking_false_turns_reasoning_off_for_that_request_only(self) -> None:
        """The retry after a stalled turn; the configured switch is not changed."""
        model = self._model()
        model.extra_body = {"provider": {"quantizations": ["bf16"]}}
        model.enable_thinking = True

        model.reply([{"role": "user", "content": "question"}], thinking=False)

        request = model._client.chat.completions.create.call_args.kwargs
        self.assertEqual(request["extra_body"], {
            "provider": {"quantizations": ["bf16"]},
            "chat_template_kwargs": {"enable_thinking": False},
        })
        self.assertTrue(model.enable_thinking)
        self.assertEqual(model.extra_body, {"provider": {"quantizations": ["bf16"]}})

    def test_a_named_window_with_no_room_left_is_reported_not_crashed(self) -> None:
        """The refusal must surface as the recorded stop reason, not an uncaught 400."""
        model = self._model(max_tokens=32768)
        model._client.chat.completions.create.side_effect = self._bad_request(
            "This model's maximum context length is 2000 tokens. However, you "
            "requested 32768 output tokens and your prompt contains at least "
            "1900 input tokens, for a total of at least 34668 tokens."
        )

        with self.assertRaises(ContextWindowExhausted):
            model.reply([{"role": "user", "content": "question"}])

        self.assertEqual(model._client.chat.completions.create.call_count, 1)

    def test_a_bad_request_that_is_not_about_context_length_is_left_alone(self) -> None:
        """Only a context-length refusal is recoverable; other 400s must propagate."""
        model = self._model()
        model._client.chat.completions.create.side_effect = self._bad_request(
            "Unknown parameter: 'reasoning_effort'."
        )

        with self.assertRaises(BadRequestError):
            model.reply([{"role": "user", "content": "question"}])

    def test_a_retry_the_server_still_refuses_stops_the_phase(self) -> None:
        """If the narrowed turn overruns the window too, there is nothing left to try."""
        model = self._model(max_tokens=32768)
        model._client.chat.completions.create.side_effect = [
            self._bad_request(
                "This model's maximum context length is 8000 tokens. However, you "
                "requested 32768 output tokens and your prompt contains at least "
                "1500 input tokens."
            ),
            self._bad_request(
                "This model's maximum context length is 8000 tokens. However, you "
                "requested 5988 output tokens and your prompt contains at least "
                "7900 input tokens."
            ),
        ]

        with self.assertRaises(ContextWindowExhausted):
            model.reply([{"role": "user", "content": "question"}])

    @staticmethod
    def _counts(*counts: int) -> list[Any]:
        """Build the answers a vLLM tokenizer endpoint gives, one per count."""
        answers = []
        for count in counts:
            answer = mock.Mock()
            answer.json.return_value = {"count": count, "max_model_len": 0}
            answers.append(answer)
        return answers

    def test_the_tokenizer_lives_beside_the_openai_path(self) -> None:
        self.assertEqual(model_client_module._tokenize_url("http://localhost:8001/v1"),
                         "http://localhost:8001/tokenize")
        self.assertEqual(model_client_module._tokenize_url("http://host/v1/"),
                         "http://host/tokenize")

    def test_a_turn_near_the_window_is_sized_on_an_exact_count(self) -> None:
        """A 32k-character tool result full of numbers was estimated at 3
        characters per token, the estimate fell short, and the phase died with
        60k tokens of room left. Near the window, the appended messages are
        counted by the server instead: what they add on top of its last count."""
        model = self._model(max_tokens=16000, window=20000,
                            usage={"prompt_tokens": 6000, "completion_tokens": 12})
        model._tokenize_url = "http://fake/tokenize"
        tools = [{"type": "function", "function": {"name": "read_file"}}]
        messages: list[dict[str, Any]] = [{"role": "user", "content": "question"}]
        model.reply(messages, tools)
        messages += [{"role": "assistant", "content": "answer"},
                     {"role": "tool", "content": "1,2;" * 4000}]
        model._http.post.side_effect = self._counts(9000, 5800)

        reply = model.reply(messages, tools)

        # 6000 counted, plus the 3200 the new messages add, plus the margin.
        self.assertEqual(reply.generation_budget, 20000 - 9200 - 512)
        whole, before = (call.kwargs["json"] for call in model._http.post.call_args_list)
        self.assertEqual(whole["messages"], messages)
        self.assertEqual(before["messages"], messages[:1])
        self.assertEqual(whole["tools"], tools)

    def test_a_turn_far_from_the_window_is_not_counted(self) -> None:
        """Counting costs a request; a turn that fits even at one token per
        character does not need it."""
        model = self._model(max_tokens=1000, window=100000)
        model._tokenize_url = "http://fake/tokenize"

        reply = model.reply([{"role": "user", "content": "question"}])

        self.assertEqual(reply.generation_budget, 1000)
        model._http.post.assert_not_called()

    def test_a_server_without_a_tokenizer_falls_back_to_the_estimate(self) -> None:
        """A hosted endpoint has no /tokenize; it is asked once, then estimated."""
        model = self._model(max_tokens=19500, window=20000)
        model._tokenize_url = "http://fake/tokenize"
        model._http.post.side_effect = httpx.ConnectError("refused")
        messages = [{"role": "user", "content": "question"}]

        with contextlib.redirect_stderr(io.StringIO()):
            model.reply(messages)
            model.reply(messages)

        self.assertIsNone(model._tokenize_url)
        self.assertEqual(model._http.post.call_count, 1)

    def test_an_at_least_figure_is_a_floor_not_a_count(self) -> None:
        """vLLM reports "at least N input tokens" as the window minus the
        requested output plus one, without counting. Anchoring on it let the
        retry shrink by only the margin, and the server refused it again."""
        model = self._model(max_tokens=65536)
        answer = model._client.chat.completions.create.return_value
        model._client.chat.completions.create.side_effect = [
            self._bad_request(
                "This model's maximum context length is 131072 tokens. However, "
                "you requested 65536 output tokens and your prompt contains at "
                "least 65537 input tokens, for a total of at least 131073 tokens."
            ),
            answer,
        ]
        messages = [{"role": "user", "content": "x" * 160000}]

        reply = model.reply(messages)

        self.assertEqual(model._counted_prompt_tokens, 0)
        # The estimate of the real prompt (80000) exceeds the floor and wins.
        self.assertEqual(reply.generation_budget,
                         131072 - model._prompt_tokens(messages) - 512)
        self.assertLess(reply.generation_budget, 131072 - 80000)

    def test_a_count_the_server_states_exactly_is_anchored(self) -> None:
        model = self._model(max_tokens=32768)
        answer = model._client.chat.completions.create.return_value
        model._client.chat.completions.create.side_effect = [
            self._bad_request(
                "This model's maximum context length is 8000 tokens. However, you "
                "requested 32768 tokens (3000 in the messages, 29768 in the "
                "completion)."
            ),
            answer,
        ]

        model.reply([{"role": "user", "content": "question"}])

        self.assertEqual(model._counted_prompt_tokens, 3000)


_LINEAGE_CONNECTIONS = """\
### Shared by All Connections

* host_CPU: CPU A
* host_host: 6.8.0
* host_node: {node}
* dockerimage: postgres:18.6
"""


class _Stream:
    """A streamed reply: yields its chunks and records how far it was read."""

    def __init__(self, chunks: list[Any], failure: Exception | None = None) -> None:
        self.chunks = chunks
        self.failure = failure
        self.read = 0
        self.closed = False

    def __iter__(self):
        for chunk in self.chunks:
            if self.closed:
                return
            self.read += 1
            yield chunk
        if self.failure is not None:
            raise self.failure

    def close(self) -> None:
        self.closed = True


def _chunk(reasoning: str | None = None, content: str | None = None,
           tool_call: dict[str, Any] | None = None, finish_reason: str | None = None,
           usage: dict[str, int] | None = None, reasoning_field: str = "reasoning") -> Any:
    """Build one chunk of a streamed chat completion as vLLM sends it."""
    from openai.types.chat import ChatCompletionChunk
    delta: dict[str, Any] = {}
    if reasoning is not None:
        delta[reasoning_field] = reasoning
    if content is not None:
        delta["content"] = content
    if tool_call is not None:
        delta["tool_calls"] = [tool_call]
    choices = [] if usage is not None else [
        {"index": 0, "delta": delta, "finish_reason": finish_reason}]
    return ChatCompletionChunk.model_validate({
        "id": "chatcmpl-1", "object": "chat.completion.chunk", "created": 1,
        "model": "served", "choices": choices, "usage": usage,
    })


class StreamedReplyTest(unittest.TestCase):
    """A streamed turn is assembled like a plain one, and cut off when it loops."""

    @staticmethod
    def _model(*streams: _Stream) -> ChatModel:
        model = ChatModelTest._model(max_tokens=65536)
        model._stream = True
        model._client.chat.completions.create.side_effect = list(streams)
        return model

    def test_a_streamed_tool_call_is_assembled_from_its_fragments(self) -> None:
        stream = _Stream([
            _chunk(reasoning="Read the catalog "),
            _chunk(reasoning="first."),
            _chunk(tool_call={"index": 0, "id": "call-1", "type": "function",
                              "function": {"name": "read_file", "arguments": '{"pa'}}),
            _chunk(tool_call={"index": 0, "function": {"arguments": 'th": "a.yml"}'}}),
            _chunk(finish_reason="tool_calls"),
            _chunk(usage={"prompt_tokens": 10, "completion_tokens": 7,
                          "total_tokens": 17}),
        ])
        model = self._model(stream)

        reply = model.reply([{"role": "user", "content": "question"}])

        request = model._client.chat.completions.create.call_args.kwargs
        self.assertTrue(request["stream"])
        self.assertEqual(request["stream_options"], {"include_usage": True})
        self.assertEqual(reply.reasoning, "Read the catalog first.")
        self.assertEqual(reply.text, "")
        self.assertEqual([(call.id, call.name, call.arguments) for call in reply.tool_calls],
                         [("call-1", "read_file", {"path": "a.yml"})])
        self.assertEqual(reply.finish_reason, "tool_calls")
        self.assertEqual(reply.usage["completion_tokens"], 7)
        self.assertEqual(reply.response_model, "served")
        # Reasoning is logged but never replayed.
        self.assertNotIn("reasoning", reply.message)
        self.assertEqual(reply.message["tool_calls"][0]["function"]["arguments"],
                         '{"path": "a.yml"}')

    def test_the_legacy_reasoning_field_and_plain_text_are_kept(self) -> None:
        stream = _Stream([
            _chunk(reasoning="Short.", reasoning_field="reasoning_content"),
            _chunk(content="The answer."),
            _chunk(finish_reason="stop"),
        ])
        reply = self._model(stream).reply([{"role": "user", "content": "question"}])

        self.assertEqual(reply.reasoning, "Short.")
        self.assertEqual(reply.text, "The answer.")
        self.assertEqual(reply.finish_reason, "stop")

    def test_reasoning_that_repeats_itself_is_cut_off_early(self) -> None:
        """Four paragraphs repeated verbatim, as GLM-4.7-Flash did 280 times."""
        cycle = "".join(
            f"Paragraph {n}: I will set up the experiment with two systems, several "
            f"CPU levels and several concurrency levels, ensuring a thorough "
            f"investigation of the performance characteristics of each one.\n\n"
            for n in range(4))
        text = "Let me design the experiment.\n\n" + cycle * 280
        pieces = [text[i:i + 40] for i in range(0, len(text), 40)]
        stream = _Stream([_chunk(reasoning=piece) for piece in pieces]
                         + [_chunk(finish_reason="length")])
        reply = self._model(stream).reply([{"role": "user", "content": "question"}])

        self.assertEqual(reply.finish_reason, model_client_module.REPETITION_FINISH_REASON)
        self.assertTrue(stream.closed)
        self.assertLess(stream.read, len(pieces) / 20)
        self.assertTrue(text.startswith(reply.reasoning))
        self.assertEqual(reply.text, "")
        self.assertEqual(reply.tool_calls, [])
        self.assertEqual(reply.usage, {})

    def test_visible_text_that_repeats_itself_is_dropped(self) -> None:
        """A looping answer is not a closing answer: no text survives the cut."""
        line = "The design varies system, CPU and concurrency in a full factorial. "
        pieces = [line] * 200
        stream = _Stream([_chunk(content=piece) for piece in pieces])
        reply = self._model(stream).reply([{"role": "user", "content": "question"}])

        self.assertEqual(reply.finish_reason, model_client_module.REPETITION_FINISH_REASON)
        self.assertEqual(reply.text, "")
        self.assertLess(stream.read, 100)

    def test_long_reasoning_that_moves_on_is_not_cut_off(self) -> None:
        text = " ".join(f"step {n} weighs option {n * 7 % 13} against {n * 3}."
                        for n in range(3000))
        pieces = [text[i:i + 50] for i in range(0, len(text), 50)]
        stream = _Stream([_chunk(reasoning=piece) for piece in pieces]
                         + [_chunk(finish_reason="length")])
        reply = self._model(stream).reply([{"role": "user", "content": "question"}])

        self.assertEqual(reply.finish_reason, "length")
        self.assertEqual(reply.reasoning, text)
        self.assertFalse(stream.closed)

    def test_a_stream_that_breaks_off_is_retried(self) -> None:
        broken = _Stream([_chunk(reasoning="Half a")],
                         failure=httpx.RemoteProtocolError("peer closed connection"))
        whole = _Stream([_chunk(content="Done."), _chunk(finish_reason="stop")])
        model = self._model(broken, whole)

        reply = model.reply([{"role": "user", "content": "question"}])

        self.assertEqual(reply.text, "Done.")
        self.assertEqual(reply.reasoning, "")
        model._sleep.assert_called_once()

    def test_a_model_built_by_its_constructor_streams(self) -> None:
        self.assertTrue(ChatModel("m", "http://localhost:1/v1")._stream)
        self.assertFalse(ChatModel("m", "http://localhost:1/v1", stream=False)._stream)


class HandlerRefusalTest(unittest.TestCase):
    """A path a phase's own handler refuses reaches the model as a refusal."""

    def setUp(self) -> None:
        self.directory = tempfile.TemporaryDirectory()
        self.run = Path(self.directory.name)

    def tearDown(self) -> None:
        self.directory.cleanup()

    def test_a_tool_error_in_a_handler_does_not_end_the_phase(self) -> None:
        """On 2026-12-17 a follow-up author validated a contract file; its
        methodology check raised outside_write_scope and the phase crashed."""
        model = _Model([
            _tool_reply(ToolCall("bad", "validate", {"path": "contracts/draft.yml"})),
            _tool_reply(ToolCall("good", "validate", {"path": "inbox/followup.yml"})),
            _text_reply("Validated."),
        ])

        def handler(name, arguments):
            if not arguments["path"].startswith("inbox/"):
                raise tools_module.ToolError(
                    f"path {arguments['path']!r} is outside the write scope",
                    "outside_write_scope")
            return {"valid": True}

        summary, _, events = agent_module._converse(
            [{"role": "user", "content": "question"}], model, mock.Mock(),
            Trajectory(self.run),
            [{"type": "function", "function": {"name": "validate", "parameters": {}}}],
            max_turns=5, tool_handler=handler, limited_tool="validate", limit=3,
            done_when=lambda name, result: result.get("valid") is True)

        self.assertEqual(summary, "Validated.")
        self.assertEqual([result for _, _, result in events], [
            {"kind": "outside_write_scope",
             "error": "path 'contracts/draft.yml' is outside the write scope"},
            {"valid": True},
        ])
        refusal = json.loads(model.messages[1][-1]["content"])
        self.assertEqual(refusal["kind"], "outside_write_scope")


class RepetitionNudgeTest(unittest.TestCase):
    """A turn cut off for repeating itself is nudged with its own notice."""

    def setUp(self) -> None:
        self.directory = tempfile.TemporaryDirectory()
        self.run = Path(self.directory.name)
        self.workspace = mock.Mock()

    def tearDown(self) -> None:
        self.directory.cleanup()

    def _converse(self, first: Reply) -> tuple[_Model, list[dict[str, Any]]]:
        model = _Model([first, _tool_reply(ToolCall("record", "record", {})),
                        _text_reply("Recorded.")])
        summary, _, _ = agent_module._converse(
            [{"role": "user", "content": "question"}], model, self.workspace,
            Trajectory(self.run),
            [{"type": "function", "function": {"name": "record", "parameters": {}}}],
            max_turns=5, tool_handler=lambda name, arguments: {"recorded": True},
            require_done=True,
            done_when=lambda name, result: result.get("recorded") is True)
        self.assertEqual(summary, "Recorded.")
        events = [json.loads(line)
                  for line in (self.run / "trajectory.jsonl").read_text().splitlines()]
        return model, events

    def test_the_nudge_names_the_repetition_and_thinking_is_switched_off(self) -> None:
        cut = Reply("", "the same paragraph again", [], {"role": "assistant"}, {},
                    finish_reason=model_client_module.REPETITION_FINISH_REASON)
        model, events = self._converse(cut)

        self.assertEqual(model.messages[1][-1]["content"],
                         agent_module._REPEATING_TURN_NOTICE)
        self.assertEqual(model.thinking, [None, False, None])
        stalled = [event for event in events if event["type"] == "turn_stalled"]
        self.assertEqual(stalled[0]["finish_reason"],
                         model_client_module.REPETITION_FINISH_REASON)

    def test_a_cut_off_turn_without_reasoning_is_not_taken_as_the_answer(self) -> None:
        cut = Reply("", "", [], {"role": "assistant"}, {},
                    finish_reason=model_client_module.REPETITION_FINISH_REASON)
        model, _ = self._converse(cut)

        self.assertEqual(model.messages[1][-1]["content"],
                         agent_module._REPEATING_TURN_NOTICE)

    def test_any_other_stall_keeps_the_general_notice(self) -> None:
        model, _ = self._converse(_reasoning_only_reply("length"))

        self.assertEqual(model.messages[1][-1]["content"],
                         agent_module._STALLED_TURN_NOTICE)


class LineageTest(unittest.TestCase):
    """A follow-up is read against the experiments it follows up.

    Three result folders: 101 is the initial experiment, 102 follows it up, and
    999 is unrelated. The interpreter of 102 may read 101's report and cite it;
    999 stays closed to every context, and design reads no result at all.
    """

    def setUp(self) -> None:
        self.temporary = tempfile.TemporaryDirectory()
        self.root = Path(self.temporary.name).resolve()
        (self.root / "contracts").mkdir()
        shutil.copyfile(Path("contracts") / "contract_catalog.yml",
                        self.root / "contracts" / "contract_catalog.yml")
        shutil.copyfile(Path("contracts") / "contract_result.yml",
                        self.root / "contracts" / "contract_result.yml")
        self.results = self.root / "results"
        self._result("101", None, node="node-a")
        self._result("102", "101", node="node-a")
        self._result("999", None, node="node-a")
        self.run = self.root / "trajectory"
        self.run.mkdir()
        self.workspace = Workspace(
            root=str(self.root), inbox="inbox",
            catalog_path="contracts/contract_catalog.yml",
            results_root=str(self.results), run_directory=self.run,
        )

    def tearDown(self) -> None:
        self.temporary.cleanup()

    def _result(self, code: str, parent: str | None, node: str) -> Path:
        directory = self.results / code
        (directory / "report").mkdir(parents=True)
        (directory / "report" / "index.md").write_text(
            "---\nbexhoma_version: 0.13.6\ngenerated_at: '2026-12-11'\n"
            + _REPORT.split("---\n", 2)[1] + "---\n" + _REPORT.split("---\n", 2)[2]
            + "[Connections](connections.md)\n[Outside](../999/report/index.md)\n")
        # No benchmarking page, so no assessment is owed before recording.
        (directory / "report" / "connections.md").write_text(
            _LINEAGE_CONNECTIONS.format(node=node))
        (directory / "contract_catalog.yml").write_text("catalog\n")
        specification = _SPEC if parent is None else _followup_spec(code=parent)
        (directory / "experiment.yml").write_text(specification)
        return directory

    def _report(self, code: str) -> str:
        return str(self.results / code / "report" / "index.md")

    def test_design_reads_no_result(self) -> None:
        """M0: the result root is not part of the design read scope."""
        refused = self.workspace.call("read_file", {"path": self._report("101")})
        self.assertEqual(refused["kind"], "outside_read_scope")

    def test_a_follow_up_author_reads_its_lineage_and_nothing_else(self) -> None:
        self.workspace.restore_design_reads([self._report("101")])

        self.assertIn("text", self.workspace.read_file(self._report("101")))
        # A linked page of the admitted result becomes readable ...
        connections = str(self.results / "101" / "report" / "connections.md")
        self.assertIn("text", self.workspace.read_file(connections))
        # ... but neither a link into another result folder nor an unlinked file.
        unlinked = self.results / "101" / "unlinked.md"
        unlinked.write_text("# not linked\n")
        for path in (self._report("999"), str(unlinked)):
            with self.subTest(path):
                self.assertEqual(self.workspace.call("read_file", {"path": path})["kind"],
                                 "outside_read_scope")
        self.workspace.restore_design_reads()
        self.assertEqual(
            self.workspace.call("read_file", {"path": self._report("101")})["kind"],
            "outside_read_scope")

    def test_an_interpreter_reads_this_result_and_its_lineage(self) -> None:
        self.workspace.restrict_to_result(
            self._report("102"), _RESULT_CONTRACT_PATH, lineage_reports=[self._report("101")])

        for code in ("101", "102"):
            with self.subTest(code):
                self.assertIn("text", self.workspace.read_file(self._report(code)))
                self.assertIn("text", self.workspace.read_file(
                    str(self.results / code / "experiment.yml")))
        self.assertEqual(
            self.workspace.call("read_file", {"path": self._report("999")})["kind"],
            "not_reachable")

    def test_the_lineage_follows_the_archived_follow_up_of(self) -> None:
        self._result("103", "102", node="node-a")
        lineage = agent_module._result_lineage(self.results / "103")
        self.assertEqual([directory.name for directory in lineage], ["101", "102"])
        self.assertEqual(agent_module._result_lineage(self.results / "101"), [])

    def test_a_cycle_or_a_missing_parent_ends_the_lineage(self) -> None:
        (self.results / "101" / "experiment.yml").write_text(_followup_spec(code="102"))
        self.assertEqual(
            [directory.name for directory in agent_module._result_lineage(self.results / "102")],
            ["101"])
        self._result("104", "777", node="node-a")
        self.assertEqual(agent_module._result_lineage(self.results / "104"), [])

    def test_the_facts_file_names_each_deployment_difference(self) -> None:
        facts = agent_module._write_lineage_facts(
            self.run, self.results / "102", [self.results / "101"])
        identical = yaml.safe_load(facts.read_text(encoding="utf-8"))["lineage"][0]
        self.assertEqual(identical["relation"], "parent")
        self.assertTrue(identical["deployment_identical"], identical)

        (self.results / "101" / "report" / "connections.md").write_text(
            _LINEAGE_CONNECTIONS.format(node="node-b"))
        facts = agent_module._write_lineage_facts(
            self.run, self.results / "102", [self.results / "101"])
        moved = yaml.safe_load(facts.read_text(encoding="utf-8"))["lineage"][0]
        self.assertFalse(moved["deployment_identical"])
        self.assertEqual(moved["differences"],
                         [{"field": "nodes", "this": ["node-a"], "earlier": ["node-b"]}])
        self.assertIsNone(agent_module._write_lineage_facts(
            self.run, self.results / "101", []))

    def _gate(self):
        self.workspace.restrict_to_result(
            self._report("102"), _RESULT_CONTRACT_PATH, lineage_reports=[self._report("101")])
        gate = agent_module._InterpretationGate(
            self.workspace, self._report("102"), _RESULT_CONTRACT_PATH,
            lineage=[self.results / "101"])
        for path in (self._report("102"), _RESULT_CONTRACT_PATH, self._report("101")):
            self.assertIn("text", gate.read_file({"path": path}))
        return gate

    def _verdict(self, conclusion: str, paths: list[str]) -> dict[str, Any]:
        return _record_arguments([], hypothesis_verdict={
            "status": "supported", "conclusion": conclusion, "evidence_paths": paths})

    def test_a_verdict_may_cite_its_parent_beside_this_result(self) -> None:
        gate = self._gate()
        accepted = gate._evidence_error(self._verdict(
            "From 1 to 32 cores (101 and this run) throughput rises.",
            ["report/index.md", "../101/report/index.md"]))
        self.assertIsNone(accepted)

    def test_a_verdict_rests_on_this_result(self) -> None:
        gate = self._gate()
        refused = gate._evidence_error(self._verdict("Throughput rises.",
                                                     ["../101/report/index.md"]))
        self.assertEqual(refused["kind"], "no_evidence_from_this_result")

    def test_naming_an_earlier_experiment_requires_citing_it(self) -> None:
        gate = self._gate()
        refused = gate._evidence_error(self._verdict(
            "Experiment 101 saturated earlier.", ["report/index.md"]))
        self.assertEqual(refused["kind"], "lineage_code_uncited")
        self.assertEqual(refused["codes"], ["101"])
        question = {"question": "q", "status": "settled", "validity": "supported",
                    "conclusion": "as in 101", "evidence": "e", "missing": "",
                    "evidence_paths": ["report/index.md"]}
        self.assertEqual(gate._questions_error({"questions": [question]})["kind"],
                         "lineage_code_uncited")

    def test_an_unrelated_result_is_never_evidence(self) -> None:
        gate = self._gate()
        refused = gate._evidence_error(self._verdict(
            "Throughput rises.", ["report/index.md", "../999/report/index.md"]))
        self.assertEqual(refused["kind"], "unread_evidence")

    def test_the_summary_cites_a_parent_file_beside_this_result(self) -> None:
        self.assertEqual(
            agent_module._result_relative(
                "101/report/index.md", self.results / "102", self.root,
                [self.results / "101"]),
            "../101/report/index.md")
        self.assertEqual(
            agent_module._result_relative(
                "report/index.md", self.results / "102", self.root, [self.results / "101"]),
            "report/index.md")

    def test_interpreting_a_follow_up_offers_its_lineage(self) -> None:
        arguments = self._verdict(
            "Joined with 101, throughput rises.",
            ["report/index.md", "../101/report/index.md"])
        arguments["validity"]["evidence_paths"] = ["report/index.md"]
        arguments["questions"] = [{
            "question": "Does throughput rise?", "status": "settled",
            "validity": "supported", "conclusion": "yes", "evidence": "the reports",
            "missing": "", "evidence_paths": ["report/index.md"]}]
        arguments["observations"] = [
            {**_OBSERVATION, "source": "report/index.md#Overview"},
            {**_OBSERVATION, "id": "o2", "source": "../101/report/index.md#Overview"},
        ]
        model = _Model([
            _tool_reply(
                ToolCall("report", "read_file", {"path": self._report("102")}),
                ToolCall("parent", "read_file", {"path": self._report("101")}),
                ToolCall("contract", "read_file", {"path": _RESULT_CONTRACT_PATH}),
                ToolCall("record", "record_interpretation", arguments),
            ),
            _text_reply(_interpretation_text()),
        ])

        outcome = run_interpret(
            task="question", report_path=self._report("102"),
            specification=_followup_spec(code="101"),
            workspace=self.workspace, model=model, trajectory=Trajectory(self.run),
            result_contract_path=_RESULT_CONTRACT_PATH, followups=0,
            environment_path=None, attempts=1,
        )

        self.assertTrue(outcome["phase_complete"])
        system = model.messages[0][0]["content"]
        self.assertIn("Earlier experiments of this investigation", system)
        self.assertIn(f"- 101 (parent): {self._report('101')}", system)
        self.assertIn(str(self.run / "lineage.yml"), system)
        summary = yaml.safe_load(
            (self.results / "102" / "agent_summary.yml").read_text(encoding="utf-8"))
        self.assertEqual(summary["verdict"]["evidence_paths"],
                         ["report/index.md", "../101/report/index.md"])
        # Each observation names the experiment its page belongs to, and the
        # page relative to that experiment's folder.
        self.assertEqual(
            [(entry["experiment"], entry["source"]) for entry in summary["observations"]],
            [("102", "report/index.md#Overview"), ("101", "report/index.md#Overview")])
        meta = [json.loads(line) for line in
                (self.run / "trajectory.jsonl").read_text().splitlines()]
        self.assertEqual(
            [event["lineage"] for event in meta if event.get("type") == "meta"], [["101"]])

    def test_the_follow_up_author_is_told_which_reports_it_may_read(self) -> None:
        messages = prompts.followup_author_messages(
            task="q", specification=_SPEC, interpretation="i", decision={},
            ancestor_summaries=[], experiment_code="102",
            catalog_path="contracts/contract_catalog.yml", environment_path=None,
            method_path=None, inbox="inbox", attempts=1,
            lineage_reports=agent_module._lineage_entries(
                [self.results / "101", self.results / "102"]))
        system = messages[0]["content"]
        self.assertIn(f"- 101 (2 generations back): {self._report('101')}", system)
        self.assertIn(f"- 102 (parent): {self._report('102')}", system)


if __name__ == "__main__":
    unittest.main()
