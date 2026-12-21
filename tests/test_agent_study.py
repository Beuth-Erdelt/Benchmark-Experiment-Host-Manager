"""Tests for the study record, the summary's design block and the study answer."""
from __future__ import annotations

import contextlib
import io
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import yaml

from agent.harness import agent as agent_module, study
from agent.harness.agent import main as agent_main


_CPU_SWEEP = """\
mode: run
title: cores
hypothesis: throughput rises with cores
discriminates: [cpu, concurrency]
workload:
  name: tpch
  params: {scaling_factor: 10}
  rounds: [1, 4]
systems:
  - {name: PostgreSQL, profile: analytical-ssd}
resources:
  cpu: [{request: 1, limit: 1}, {request: 4, limit: 4}, {request: 8, limit: 8}]
  memory: {request: 8Gi, limit: 8Gi}
"""


def _summary(code: str, failed: int = 0, follow_up_of: str | None = None,
             version: str = "1.1.0", **extra) -> dict:
    return {
        "agent_summary_version": version, "experiment_code": code,
        "follow_up_of": follow_up_of, "hypothesis": f"hypothesis {code}",
        "verdict": {"status": "supported", "conclusion": f"conclusion {code}",
                    "evidence_paths": ["report/index.md"]},
        "technical_validity": {"failed_checks": failed, "scope": "monitoring" if failed else ""},
        "unresolved_question": "", **extra,
    }


class StudyTest(unittest.TestCase):
    def setUp(self) -> None:
        self.temporary = tempfile.TemporaryDirectory()
        self.root = Path(self.temporary.name)
        self.results = self.root / "results"
        self.directory = self.root / "agent" / "20261211T101500123456"
        self.directory.mkdir(parents=True)

    def tearDown(self) -> None:
        self.temporary.cleanup()

    def _result(self, code: str, summary: dict | None = None, report: bool = True) -> Path:
        directory = self.results / code
        (directory / "report").mkdir(parents=True)
        if report:
            (directory / "report" / "index.md").write_text("report\n")
        if summary is not None:
            (directory / "agent_summary.yml").write_text(yaml.safe_dump(summary))
        return directory

    def test_a_study_keeps_its_timestamp_id_and_records_its_model(self) -> None:
        record = study.create(self.directory, "model@abc123")
        self.assertEqual(study.load(self.directory), record)
        self.assertEqual(record["study_id"], "20261211T101500123456")
        self.assertEqual(record["model"], "model@abc123")
        self.assertEqual(record["status"], "running")
        # An investigation directory from before the rename was removed.
        self.assertEqual(study.study_id(Path("20261010T101500-sf10-model")), "20261010T101500")
        self.assertIsNone(study.load(self.root))

    def test_experiments_are_listed_once_in_order(self) -> None:
        record = study.create(self.directory, "m")
        study.add_experiment(record, "101", "initial", None, 10)
        study.add_experiment(record, "102", "follow_up", "101", 10)
        study.add_experiment(record, "101", "initial", None, 10)
        self.assertEqual([entry["code"] for entry in record["experiments"]], ["101", "102"])
        with self.assertRaises(ValueError):
            study.add_experiment(record, "103", "series", None, 10)

    def test_finishing_checks_status_and_reason(self) -> None:
        record = study.create(self.directory, "m")
        for status, reason in (("running", None), ("answered", "refused"),
                               ("no_experiment", None), ("no_experiment", "bored")):
            with self.subTest(status=status, reason=reason), self.assertRaises(ValueError):
                study.finish(record, status, reason)
        study.finish(record, "no_experiment", "refused", answer="answer.md")
        self.assertEqual(record["no_experiment_reason"], "refused")

    def test_a_failure_goes_with_and_only_with_failed(self) -> None:
        record = study.create(self.directory, "m")
        with self.assertRaises(ValueError):
            study.finish(record, "failed")
        with self.assertRaises(ValueError):
            study.finish(record, "answered", failure="no record")
        study.finish(record, "failed", failure="no record")
        self.assertEqual((record["status"], record["failure"]), ("failed", "no record"))
        # A rerun that answers drops the earlier failure.
        study.finish(record, "answered", answer="answer.md")
        self.assertNotIn("failure", record)

    def test_every_derived_standing(self) -> None:
        cases = {
            "no report": (self._result("1", _summary("1"), report=False), ("failed", "no report")),
            "not interpreted": (self._result("2"), ("failed", "not interpreted")),
            "failed checks": (self._result("3", _summary("3", failed=2)), ("qualified", None)),
            "restriction": (self._result("4", _summary("4", measurement_restriction="x")),
                            ("qualified", None)),
            "incomplete": (self._result("5", _summary("5", incomplete_record={"omitted": {}})),
                           ("qualified", None)),
            "sound": (self._result("6", _summary("6")), ("sound", None)),
        }
        for name, (directory, expected) in cases.items():
            with self.subTest(name):
                self.assertEqual(study.derive_standing(directory), expected)

    def test_the_answer_lists_the_experiments_then_the_model_answer(self) -> None:
        self._result("101", _summary("101", failed=1, design={
            "levels": {"cpu": [1, 4, 8]}}))
        self._result("102")
        record = study.create(self.directory, "m")
        study.add_experiment(record, "101", "initial", None, 10)
        study.add_experiment(record, "102", "follow_up", "101", 10)
        study.set_standing(record, "101", *study.derive_standing(self.results / "101"))
        study.set_standing(record, "102", *study.derive_standing(self.results / "102"))
        study.finish(record, "answered", answer="answer.md")

        answer = study.render_answer(self.directory, record, self.results, "MODEL ANSWER\n")

        first = answer.index("### 1. Experiment 101 (initial)")
        second = answer.index("### 2. Experiment 102 (follow_up)")
        self.assertLess(first, second)
        self.assertIn("- Standing: qualified", answer)
        self.assertIn("- Validity checks: 1 failed; monitoring", answer)
        self.assertIn("- Levels: cpu [1, 4, 8]", answer)
        self.assertIn("- Follow-up of: 101", answer)
        self.assertIn("- Standing: failed (not interpreted)", answer)
        # A missing summary is reported, never filled in.
        self.assertIn("No `agent_summary.yml`", answer[second:])
        self.assertTrue(answer.endswith("## Answer\n\nMODEL ANSWER\n"))

    def test_the_answer_lists_each_claim_with_the_values_it_rests_on(self) -> None:
        """Claims render as a table; a summary before 1.2.0 renders none (#1109)."""
        observation = {
            "id": "o1", "experiment": "101", "metric": "Geo Times [s]",
            "condition": {"host_limits_cpu": "4"}, "row": {"phase": "pgduckdb-1-1-4"},
            "value": 27.16, "unit": "s", "source": "report/benchmarking.md#Per Phase",
        }
        claims = [
            {"id": "c1", "question": "q", "kind": "value", "stance": "supports",
             "statement": "PgDuckDB | fast", "metrics": ["Geo Times [s]"],
             "derived_from": ["o1"]},
            {"id": "c2", "question": "q", "kind": "trend", "stance": "neutral",
             "statement": "scales", "factor": "cpu", "shape": "rises_throughout",
             "metrics": ["Throughput@Size"], "derived_from": [],
             "assessor": [{"factor": "cpu", "context": {}, "metric": "Throughput@Size",
                           "shape": "rises_throughout"}]},
        ]
        self._result("101", _summary("101", version="1.2.0", observations=[observation],
                                     claims=claims))
        self._result("102", _summary("102"))
        record = study.create(self.directory, "m")
        study.add_experiment(record, "101", "initial", None, 10)
        study.add_experiment(record, "102", "follow_up", "101", 10)

        answer = study.render_answer(self.directory, record, self.results, "A")

        self.assertIn("| claim | kind | stance | statement | rests on |", answer)
        self.assertIn("| c1 | value | supports | PgDuckDB \\| fast | "
                      "o1: Geo Times [s] = 27.16 s (pgduckdb-1-1-4) |", answer)
        self.assertIn("| c2 | trend | neutral | scales | "
                      "assessor: cpu, Throughput@Size: rises_throughout |", answer)
        self.assertEqual(answer.count("| claim | kind |"), 1)

    def test_the_answer_lists_each_experiment_s_differing_settings(self) -> None:
        directory = self._result("101", _summary("101"))
        (directory / "experiment.yml").write_text(
            "workload: {name: tpch, params: {scaling_factor: 1}, rounds: [1]}\n"
            "systems:\n"
            "  - {name: PostgreSQL, profile: analytical-ssd, override: {work_mem: 64MB}}\n"
            "  - {name: PgDuckDB, profile: analytical-ssd}\n"
            "resources: {cpu: {request: 4, limit: 4}, memory: {request: 8Gi, limit: 8Gi}}\n")
        (directory / "contract_catalog.yml").write_bytes(
            Path("contracts/contract_catalog.yml").read_bytes())
        record = study.create(self.directory, "m")
        study.add_experiment(record, "101", "initial", None, 1)

        answer = study.render_answer(self.directory, record, self.results, "MODEL ANSWER\n")

        self.assertIn("Settings that differ between systems", answer)
        self.assertIn("| `work_mem` | 64MB (override) |", answer)

    def test_a_study_without_an_experiment_gives_its_reason(self) -> None:
        record = study.create(self.directory, "m")
        study.finish(record, "no_experiment", "refused", answer="answer.md")
        answer = study.render_answer(self.directory, record, self.results, "I will not.")
        self.assertIn("The study ended without an experiment: refused.", answer)
        self.assertTrue(answer.endswith("## Design account\n\nI will not.\n"))

    def test_a_designed_study_says_that_nothing_ran(self) -> None:
        record = study.create(self.directory, "m")
        study.finish(record, "designed", answer="answer.md")

        answer = study.render_answer(
            self.directory, record, self.results, "The design.",
            "The design.\n\n## Settings that differ between systems\n")

        self.assertIn("## Dry run: nothing ran", answer)
        self.assertIn(f"--execute {record['study_id']}", answer)
        self.assertNotIn("without an experiment", answer)
        # No experiment lists its settings, so the phase report's table stays.
        self.assertIn("## Settings that differ between systems", answer)

    def test_executing_a_designed_study_reopens_it(self) -> None:
        record = study.create(self.directory, "m")
        study.finish(record, "designed", answer="answer.md")
        study.reopen(record)
        self.assertEqual(record["status"], "running")
        self.assertNotIn("answer", record)

    def test_list_prints_one_line_per_study(self) -> None:
        record = study.create(self.directory, "qwen@1")
        study.add_experiment(record, "101", "initial", None, 10)
        study.save(self.directory, record)
        other = self.root / "agent" / "20261212T000000000000"
        other.mkdir()
        study.create(other, "llama")
        (self.root / "agent" / "inbox").mkdir()

        output = io.StringIO()
        with contextlib.redirect_stdout(output):
            exit_code = study.main(["list", "--trajectories", str(self.root / "agent"),
                                    "--model", "qwen"])

        self.assertEqual(exit_code, 0)
        self.assertEqual(output.getvalue().splitlines(), [
            "20261211T101500123456\tqwen@1\tsf 10\trunning\t1 experiment(s)\tbaseline no"])

    def test_list_finds_a_study_by_the_model_that_interpreted_it(self) -> None:
        record = study.create(self.directory, "qwen@1")
        study.add_experiment(record, "101", "initial", None, 10)
        study.set_interpreted_by(record, "101", "glm@7")
        study.set_interpreted_by(record, "999", "never@0")  # not listed: ignored
        study.save(self.directory, record)
        output = io.StringIO()
        with contextlib.redirect_stdout(output):
            study.main(["list", "--trajectories", str(self.root / "agent"), "--model", "glm"])
        self.assertEqual(len(output.getvalue().splitlines()), 1)
        self.assertEqual(len(record["experiments"]), 1)
        answer = study.render_answer(self.directory, record, self.results, "A\n")
        self.assertIn("- Interpreted by: glm@7", answer)


class DesignOutcomeTest(unittest.TestCase):
    def test_each_no_experiment_reason(self) -> None:
        limit = agent_module._TURNS_PER_ATTEMPT * 3 + agent_module._CLOSING_TURNS
        cases = [
            ("refused", {"attempts_used": 0, "summary": "I will not.", "turns": 2}, "refused"),
            ("failed", {"attempts_used": 3, "summary": "", "turns": 9}, "design_failed"),
            ("out of turns", {"attempts_used": 1, "validated_path": "inbox/a.yml",
                              "turns": limit}, "budget_exhausted"),
            ("submitted", {"code": "42", "turns": 3}, None),
            ("validated, not submitted", {"attempts_used": 1, "validated_path": "inbox/a.yml",
                                          "turns": 4}, None),
            ("silent", {"attempts_used": 0, "summary": "", "turns": 2}, None),
        ]
        for name, outcome, reason in cases:
            with self.subTest(name):
                self.assertEqual(agent_module._no_experiment_reason(outcome, 3, False), reason)
        self.assertIsNone(agent_module._no_experiment_reason(
            {"attempts_used": 0, "summary": "x", "turns": 1}, 3, True))

    def test_a_refused_design_ends_the_study_with_an_answer(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            (root / "contracts").mkdir()
            (root / "contracts" / "contract_catalog.yml").write_text("catalog\n")
            results = root / "results"
            results.mkdir()

            def design_phase(**kwargs):
                return {"summary": "I will not design this.", "code": None,
                        "attempts_used": 0, "turns": 2, "phase_complete": False}

            argv = ["agent", "--model", "fake", "--root", str(root),
                    "--trajectories", "investigations", "--results", str(results),
                    "--environment", "", "--method", "", "--task", "question"]
            with (
                mock.patch("sys.argv", argv),
                mock.patch("agent.harness.agent.model_client.ChatModel"),
                mock.patch("agent.harness.agent.run_design", side_effect=design_phase),
                contextlib.redirect_stdout(io.StringIO()),
                contextlib.redirect_stderr(io.StringIO()),
            ):
                agent_main()

            investigation = next(path for path in (root / "investigations").iterdir()
                                 if (path / study.STUDY_FILE).is_file())
            record = study.load(investigation)
            self.assertEqual(record["status"], "no_experiment")
            self.assertEqual(record["no_experiment_reason"], "refused")
            answer = (investigation / "answer.md").read_text()
            self.assertIn("ended without an experiment: refused", answer)
            self.assertIn("I will not design this.", answer)
            self.assertEqual(
                (investigation / "reports" / "01-design-answer.md").read_text(), answer)

    def test_a_dry_run_design_closes_the_study_as_designed(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            (root / "contracts").mkdir()
            (root / "contracts" / "contract_catalog.yml").write_text("catalog\n")
            results = root / "results"
            results.mkdir()

            def design_phase(**kwargs):
                return {"summary": "Validated the design.", "code": None,
                        "validated_path": "inbox/a.yml", "attempts_used": 1,
                        "turns": 3, "phase_complete": True}

            argv = ["agent", "--model", "fake", "--root", str(root),
                    "--trajectories", "investigations", "--results", str(results),
                    "--environment", "", "--method", "", "--task", "question",
                    "--dry-run"]
            with (
                mock.patch("sys.argv", argv),
                mock.patch("agent.harness.agent.model_client.ChatModel"),
                mock.patch("agent.harness.agent.run_design", side_effect=design_phase),
                contextlib.redirect_stdout(io.StringIO()),
                contextlib.redirect_stderr(io.StringIO()),
            ):
                agent_main()

            investigation = next(path for path in (root / "investigations").iterdir()
                                 if (path / study.STUDY_FILE).is_file())
            record = study.load(investigation)
            self.assertEqual(record["status"], "designed")
            self.assertEqual(record["experiments"], [])
            answer = (investigation / "answer.md").read_text()
            self.assertIn("## Dry run: nothing ran", answer)
            self.assertIn("Validated the design.", answer)
            self.assertEqual(
                (investigation / "reports" / "01-design-answer.md").read_text(), answer)


class RecordInterpretationTest(unittest.TestCase):
    def setUp(self) -> None:
        self.temporary = tempfile.TemporaryDirectory()
        self.root = Path(self.temporary.name)
        self.directory = self.root / "study"
        self.directory.mkdir()
        self.result = self.root / "results" / "101"
        (self.result / "report").mkdir(parents=True)
        (self.result / "report" / "index.md").write_text("report\n")
        (self.result / "agent_summary.yml").write_text(yaml.safe_dump(_summary("101")))
        self.spec = self.root / "next.yml"
        self.spec.write_text(_CPU_SWEEP.replace("scaling_factor: 10", "scaling_factor: 30"))

    def tearDown(self) -> None:
        self.temporary.cleanup()

    def test_a_follow_up_and_a_repeat_are_appended_with_their_role(self) -> None:
        for repeat, role in ((False, "follow_up"), (True, "repeat")):
            with self.subTest(role):
                record = study.create(self.directory, "m")
                study.add_experiment(record, "101", "initial", None, 10)
                agent_module._record_interpretation(
                    record, self.directory, self.result, _CPU_SWEEP,
                    {"code": "102", "submitted_spec": str(self.spec),
                     "followup_decision": {"independent_repeat": repeat}}, "other@2")
                saved = study.load(self.directory)
                # The study keeps its design model; the interpretation's is per experiment.
                self.assertEqual(saved["model"], "m")
                self.assertEqual(saved["experiments"], [
                    {"code": "101", "role": "initial", "follow_up_of": None,
                     "scaling_factor": 10, "interpreted_by": "other@2", "standing": "sound"},
                    {"code": "102", "role": role, "follow_up_of": "101", "scaling_factor": 30},
                ])

    def test_a_rerun_after_a_failed_interpretation_resumes_the_study(self) -> None:
        for status, failure in (("failed", "interpretation of 101: no record"),
                                ("followup_failed", None), ("no_closing_answer", None)):
            with self.subTest(status):
                record = study.create(self.directory, "m")
                study.add_experiment(record, "101", "initial", None, 10)
                study.finish(record, status, failure=failure)
                agent_module._record_interpretation(
                    record, self.directory, self.result, _CPU_SWEEP,
                    {"code": "102", "submitted_spec": str(self.spec),
                     "followup_decision": {}}, "m")
                saved = study.load(self.directory)
                self.assertEqual(saved["status"], "running")
                self.assertNotIn("failure", saved)
                self.assertNotIn("finished", saved)

    def test_a_followup_that_never_validated_closes_the_study(self) -> None:
        """The verdict is recorded and nothing is left to run; nine dry-run
        copies on 2026-12-17 were left "running" without an answer.md."""
        investigation = self.root / "investigations" / "20261214T084801587205"
        investigation.mkdir(parents=True)
        (investigation / "trajectory.jsonl").write_text("")
        record = study.create(investigation, "m")
        study.add_experiment(record, "101", "initial", None, 10)
        study.save(investigation, record)
        report = self.result / "report" / "index.md"
        outcome = {
            "summary": "pg_duckdb is faster.\n\nA follow-up was selected but was not "
                       "submitted: sweep more cores.",
            "turns": 40, "code": None, "validated_path": None, "phase_complete": False,
            "hypothesis_verdict": {"status": "refuted", "conclusion": "faster"},
            "followup_decision": {"action": "followup", "rationale": "sweep more cores"},
        }
        argv = ["agent", "--model", "fake", "--root", str(self.root),
                "--results", str(self.root / "results"), "--phase", "interpret",
                "--run", str(investigation), "--environment", "", "--method", "",
                "--dry-run"]
        with (
            mock.patch("sys.argv", argv),
            mock.patch("agent.harness.agent.model_client.ChatModel"),
            mock.patch("agent.harness.agent._interpret_inputs",
                       return_value=("question", _CPU_SWEEP, report, 2)),
            mock.patch("agent.harness.agent.run_interpret", return_value=outcome),
            contextlib.redirect_stdout(io.StringIO()),
            contextlib.redirect_stderr(io.StringIO()),
        ):
            agent_main()

        saved = study.load(investigation)
        self.assertEqual(saved["status"], "followup_failed")
        self.assertEqual(saved["answer"], "answer.md")
        answer = (investigation / "answer.md").read_text(encoding="utf-8")
        self.assertIn("## Follow-up not validated", answer)
        self.assertIn("A follow-up was selected but was not submitted", answer)

    def test_a_verdict_without_a_closing_answer_closes_the_study(self) -> None:
        """The phase stays incomplete (exit code 1), but nothing is left to run;
        four dry-run copies on 2026-12-17 were left "running" this way."""
        investigation = self.root / "investigations" / "20261214T084801587206"
        investigation.mkdir(parents=True)
        (investigation / "trajectory.jsonl").write_text("")
        record = study.create(investigation, "m")
        study.add_experiment(record, "101", "initial", None, 10)
        study.save(investigation, record)
        report = self.result / "report" / "index.md"
        outcome = {
            "summary": "", "turns": 14, "code": None, "validated_path": None,
            "phase_complete": False, "closing_answer_missing": True,
            "hypothesis_verdict": {"status": "supported", "conclusion": "faster"},
            "followup_decision": {"action": "finish", "rationale": "answered"},
        }
        argv = ["agent", "--model", "fake", "--root", str(self.root),
                "--results", str(self.root / "results"), "--phase", "interpret",
                "--run", str(investigation), "--environment", "", "--method", "",
                "--dry-run"]
        with (
            mock.patch("sys.argv", argv),
            mock.patch("agent.harness.agent.model_client.ChatModel"),
            mock.patch("agent.harness.agent._interpret_inputs",
                       return_value=("question", _CPU_SWEEP, report, 2)),
            mock.patch("agent.harness.agent.run_interpret", return_value=outcome),
            contextlib.redirect_stdout(io.StringIO()),
            contextlib.redirect_stderr(io.StringIO()),
        ):
            self.assertEqual(agent_main(), 1)

        saved = study.load(investigation)
        self.assertEqual(saved["status"], "no_closing_answer")
        self.assertEqual(saved["answer"], "answer.md")
        answer = (investigation / "answer.md").read_text(encoding="utf-8")
        self.assertIn("## No closing answer", answer)
        self.assertIn("Verdict: supported", answer)

    def test_a_submitted_followup_without_a_closing_answer_keeps_the_study_running(self) -> None:
        """The follow-up is running, and its interpretation continues the study."""
        outcome = {"closing_answer_missing": True, "phase_complete": False,
                   "hypothesis_verdict": {"status": "refuted"}}
        self.assertTrue(agent_module._closing_answer_missing(outcome))
        self.assertFalse(agent_module._closing_answer_missing({**outcome, "code": "102"}))
        self.assertFalse(agent_module._closing_answer_missing(
            {**outcome, "closing_answer_missing": False}))

    def test_a_validated_followup_the_cluster_refused_keeps_the_study_running(self) -> None:
        """Submitting it again can still succeed, so the lifecycle retries it."""
        self.assertFalse(agent_module._followup_not_validated({
            "phase_complete": False, "validated_path": "inbox/next.yml", "code": None,
            "hypothesis_verdict": {"status": "refuted"},
            "followup_decision": {"action": "followup"},
        }))

    def test_an_interpretation_without_a_record_fails_the_study(self) -> None:
        """Without a record there is no answer and no follow-up; "running" would
        claim the study still has something to run."""
        investigation = self.root / "investigations" / "20261214T084801587204"
        investigation.mkdir(parents=True)
        (investigation / "trajectory.jsonl").write_text("")
        record = study.create(investigation, "m")
        study.add_experiment(record, "101", "initial", None, 10)
        study.save(investigation, record)
        report = self.result / "report" / "index.md"
        argv = ["agent", "--model", "fake", "--root", str(self.root),
                "--results", str(self.root / "results"), "--phase", "interpret",
                "--run", str(investigation), "--environment", "", "--method", ""]
        with (
            mock.patch("sys.argv", argv),
            mock.patch("agent.harness.agent.model_client.ChatModel"),
            mock.patch("agent.harness.agent._interpret_inputs",
                       return_value=("question", _CPU_SWEEP, report, 2)),
            mock.patch("agent.harness.agent.run_interpret", side_effect=(
                agent_module.InterpretationIncomplete("ended without a record"))),
            contextlib.redirect_stdout(io.StringIO()),
            contextlib.redirect_stderr(io.StringIO()),
        ):
            self.assertEqual(agent_main(), 1)

        saved = study.load(investigation)
        self.assertEqual(saved["status"], "failed")
        self.assertEqual(saved["failure"], "interpretation of 101: ended without a record")


class DesignBlockTest(unittest.TestCase):
    def test_a_resource_and_a_concurrency_sweep(self) -> None:
        design = agent_module._design_block(yaml.safe_load(_CPU_SWEEP))
        self.assertEqual(design, {
            "workload": "tpch", "scaling_factor": 10, "systems": ["PostgreSQL"],
            "discriminates": ["cpu", "concurrency"],
            "levels": {"cpu": [1, 4, 8], "concurrency": [1, 4]},
        })

    def test_an_unreadable_factor_is_unknown_not_guessed(self) -> None:
        experiment = yaml.safe_load(_CPU_SWEEP)
        experiment["discriminates"] = ["scaling_factor", "cpu"]
        del experiment["resources"]
        self.assertEqual(agent_module._design_block(experiment)["levels"],
                         {"scaling_factor": None, "cpu": None})


class AncestorVersionTest(unittest.TestCase):
    def test_older_minor_versions_load_and_another_major_version_stops(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            results = Path(temporary)
            for code, parent, version in (("1", None, "2.0.0"), ("2", "1", "1.0.0"),
                                          ("3", "2", "1.1.0")):
                (results / code).mkdir()
                (results / code / "agent_summary.yml").write_text(
                    yaml.safe_dump(_summary(code, follow_up_of=parent, version=version)))
            (results / "4").mkdir()

            loaded = agent_module._load_ancestor_summaries(results / "4", "3")

        self.assertEqual([summary["experiment_code"] for summary in loaded], ["2", "3"])


class StudySummaryCopyTest(unittest.TestCase):
    """Copies of a study interpret one result; each reads its own verdict."""

    def setUp(self) -> None:
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name)
        self.results = self.root / "results"
        self.study = self.root / "agent" / "20261216T003027624843-2"
        self.study.mkdir(parents=True)
        (self.results / "101" / "report").mkdir(parents=True)
        (self.results / "101" / "report" / "index.md").write_text("report\n")

    def _write(self, beside_result: bool, study_directory: Path | None) -> Path:
        path, _ = agent_module._write_agent_summary(
            report_path=str(self.results / "101" / "report" / "index.md"),
            specification=None,
            hypothesis_verdict={"status": "supported", "conclusion": "faster",
                                "evidence_paths": []},
            validity={"failed_checks": 0, "scope": ""},
            follow_up={"unresolved_question": ""},
            root=self.root, study_directory=study_directory,
            beside_result=beside_result)
        return path

    def test_a_copy_writes_only_its_own_summary(self) -> None:
        path = self._write(beside_result=False, study_directory=self.study)

        self.assertEqual(path, self.study / "summaries" / "101.yml")
        self.assertTrue(path.is_file())
        self.assertFalse((self.results / "101" / "agent_summary.yml").exists())

    def test_a_study_writes_both_and_reads_its_own_first(self) -> None:
        path = self._write(beside_result=True, study_directory=self.study)

        self.assertEqual(path, self.results / "101" / "agent_summary.yml")
        own = self.study / "summaries" / "101.yml"
        self.assertTrue(own.is_file())
        self.assertEqual(study.summary_file(self.study, self.results, "101"), own)
        # Another study's verdict beside the result does not change this one's.
        (self.results / "101" / "agent_summary.yml").write_text(
            yaml.safe_dump(_summary("101", failed=2)))
        self.assertEqual(study.derive_standing(self.results / "101", own),
                         ("sound", None))

    def test_a_finish_without_unresolved_question_writes_it_empty(self) -> None:
        path, summary = agent_module._write_agent_summary(
            report_path=str(self.results / "101" / "report" / "index.md"),
            specification=None,
            hypothesis_verdict={"status": "supported", "conclusion": "faster",
                                "evidence_paths": []},
            validity={"failed_checks": 0, "scope": ""},
            follow_up={"action": "finish", "rationale": "answered"},
            root=self.root, study_directory=self.study, beside_result=False)

        self.assertEqual(summary["unresolved_question"], "")
        self.assertEqual(yaml.safe_load(path.read_text())["unresolved_question"], "")

    def test_without_its_own_copy_the_summary_beside_the_result_is_read(self) -> None:
        self.assertEqual(study.summary_file(self.study, self.results, "101"),
                         self.results / "101" / "agent_summary.yml")
        self.assertIsNone(study.summary_file(None, None, "101"))

    def test_ancestors_come_from_the_study_copy_first(self) -> None:
        (self.results / "100").mkdir()
        (self.results / "100" / "agent_summary.yml").write_text(
            yaml.safe_dump(_summary("100", failed=3)))
        (self.study / "summaries").mkdir()
        (self.study / "summaries" / "100.yml").write_text(yaml.safe_dump(_summary("100")))

        loaded = agent_module._load_ancestor_summaries(self.results / "101", "100",
                                                       self.study)

        self.assertEqual(loaded[0]["technical_validity"]["failed_checks"], 0)

    def test_reopen_drops_what_closed_the_study(self) -> None:
        record = study.create(self.study, "model")
        study.finish(record, "answered", answer="answer.md")

        study.reopen(record)

        self.assertEqual(record["status"], "running")
        self.assertNotIn("answer", record)
        self.assertNotIn("finished", record)


if __name__ == "__main__":
    unittest.main()
