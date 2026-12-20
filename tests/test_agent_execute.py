"""Tests for submitting the validated design of an investigation's latest phase."""
from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path
from typing import Any

from agent.harness import execute, study, tools

_SPEC = "mode: run\nworkload:\n  name: tpch\n  params: {scaling_factor: 10}\n"


class _Workspace:
    """Records what :func:`execute.execute` asks of the real workspace."""

    def __init__(self, inbox: Path, valid: bool = True, refuse: bool = False,
                 status_dir: Path | None = None, code: str = "1797000001",
                 results: Path | None = None) -> None:
        self.inbox = inbox
        self.run_directory: Path | None = None
        self.valid = valid
        self.refuse = refuse
        self.status_dir = status_dir
        self.code = code
        self.results = results
        self.calls: list[tuple[str, str]] = []

    def write_file(self, path: str, text: str) -> dict[str, Any]:
        self.calls.append(("write_file", path))
        return {"written": path, "bytes": len(text)}

    def validate(self, path: str) -> dict[str, Any]:
        self.calls.append(("validate", path))
        if self.valid:
            return {"valid": True, "errors": [], "environment_checked": True}
        return {"valid": False, "errors": [{"message": "node is gone"}],
                "environment_checked": True}

    def submit(self, path: str) -> dict[str, Any]:
        self.calls.append(("submit", path))
        if self.refuse:
            raise tools.ToolError("submit refused: another experiment is running",
                                  "experiment_running")
        # Like the real submit: the archive goes to <phase>/<code>/, and the
        # status file names the run's process and result folder.
        archive = self.run_directory / self.code
        archive.mkdir()
        spec = archive / "submitted-experiment.yml"
        spec.write_text(_SPEC, encoding="utf-8")
        if self.status_dir is not None:
            _status(self.status_dir, self.code, "running", self.results)
        return {"code": self.code, "state": "running", "log": str(archive / "bexhoma.log"),
                "spec": str(spec)}


def _status(status_dir: Path, code: str, state: str, results: Path | None,
            pid: int = 0) -> None:
    status_dir.mkdir(parents=True, exist_ok=True)
    (status_dir / f"{code}.json").write_text(json.dumps({
        "code": code, "state": state, "pid": pid,
        "results": str(results / code) if results else None}), encoding="utf-8")


def _events(investigation: Path) -> list[dict[str, Any]]:
    return [json.loads(line) for line in
            (investigation / "trajectory.jsonl").read_text(encoding="utf-8").splitlines()]


class ExecuteTest(unittest.TestCase):
    def setUp(self) -> None:
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.trajectories = Path(self.temporary.name) / "agent"
        self.inbox = self.trajectories / "inbox"
        self.inbox.mkdir(parents=True)

    def _investigation(self, name: str, events: list[dict[str, Any]],
                       phases: dict[str, dict[str, str]]) -> Path:
        investigation = self.trajectories / name
        investigation.mkdir()
        (investigation / "trajectory.jsonl").write_text(
            "".join(json.dumps(event) + "\n" for event in events), encoding="utf-8")
        for phase, files in phases.items():
            (investigation / "phases" / phase).mkdir(parents=True)
            for file, text in files.items():
                (investigation / "phases" / phase / file).write_text(text, encoding="utf-8")
        return investigation

    def _dry_run_design(self, name: str = "20261216T003027624843") -> Path:
        investigation = self._investigation(name, [
            {"type": "meta", "phase": "design"},
            {"type": "outcome", "validated_path": "inbox/aggregation_01.yml",
             "code": None, "followups_remaining": 2, "phase_complete": True,
             "summary": "validated"},
        ], {"01-design": {"validated-experiment.yml": _SPEC}})
        record = study.create(investigation, "model")
        study.finish(record, "designed", answer="answer.md")
        study.save(investigation, record)
        (investigation / "answer.md").write_text("dry run\n", encoding="utf-8")
        (investigation / "reports").mkdir(exist_ok=True)
        (investigation / "reports" / "01-design-answer.md").write_text(
            "dry run\n", encoding="utf-8")
        return investigation

    def test_identifiers_resolve_by_name_prefix_and_path(self) -> None:
        first = self._dry_run_design("20261216T003027624843")
        self._dry_run_design("20261216T003027626842")

        self.assertEqual(execute.resolve_investigation(self.trajectories, first.name), first)
        self.assertEqual(execute.resolve_investigation(self.trajectories, "20261216T0030276248"),
                         first)
        self.assertEqual(execute.resolve_investigation(self.trajectories, str(first)), first)
        with self.assertRaisesRegex(execute.ExecuteError, "ambiguous"):
            execute.resolve_investigation(self.trajectories, "20261216T00302762")
        with self.assertRaisesRegex(execute.ExecuteError, "no investigation"):
            execute.resolve_investigation(self.trajectories, "2025")
        # A path that is no investigation is not tried as a prefix.
        with self.assertRaisesRegex(execute.ExecuteError, "no investigation"):
            execute.resolve_investigation(self.trajectories, str(first) + "-gone")

    def test_a_dry_run_design_is_submitted_and_the_study_goes_on(self) -> None:
        investigation = self._dry_run_design()
        workspace = _Workspace(self.inbox)

        submission = execute.execute(investigation, workspace)

        self.assertEqual(submission["code"], "1797000001")
        self.assertEqual(workspace.run_directory, investigation / "phases" / "01-design")
        # Written anew under the name it was validated as, then validated again.
        self.assertEqual([name for name, _ in workspace.calls],
                         ["write_file", "validate", "submit"])
        self.assertEqual(workspace.calls[0][1], "inbox/aggregation_01.yml")
        outcome = _events(investigation)[-1]
        self.assertEqual(outcome["type"], "outcome")
        self.assertEqual(outcome["code"], "1797000001")
        self.assertEqual(outcome["executed_phase"], "01-design")
        self.assertEqual(outcome["followups_remaining"], 2)
        record = study.load(investigation)
        self.assertEqual(record["status"], "running")
        self.assertEqual(record["experiments"], [{
            "code": "1797000001", "role": "initial", "follow_up_of": None,
            "scaling_factor": 10}])
        self.assertFalse((investigation / "answer.md").exists())
        # The dry run's answer stays with the phase that gave it.
        self.assertEqual(
            (investigation / "reports" / "01-design-answer.md").read_text(), "dry run\n")
        self.assertEqual(execute.latest_result_code(investigation), "1797000001")

    def test_a_validated_follow_up_spends_a_follow_up_and_names_its_parent(self) -> None:
        investigation = self._investigation("20261216T003028548617", [
            {"type": "meta", "phase": "design"},
            {"type": "outcome", "code": "1797000000", "followups_remaining": 2},
            {"type": "meta", "phase": "interpret",
             "report": "/results/1797000000/report/index.md"},
            {"type": "outcome", "validated_path": "inbox/follow.yml", "code": None,
             "followups_remaining": 2, "phase_complete": True,
             "followup_decision": {"action": "followup", "independent_repeat": False}},
        ], {"01-design": {"validated-experiment.yml": _SPEC,
                          "submitted-experiment.yml": _SPEC},
            "02-interpret": {"validated-experiment.yml": _SPEC}})
        study.save(investigation, {"study_id": investigation.name, "status": "answered",
                                   "experiments": [{"code": "1797000000",
                                                    "role": "initial"}]})

        execute.execute(investigation, _Workspace(self.inbox))

        self.assertEqual(_events(investigation)[-1]["followups_remaining"], 1)
        experiments = study.load(investigation)["experiments"]
        self.assertEqual(experiments[-1]["role"], "follow_up")
        self.assertEqual(experiments[-1]["follow_up_of"], "1797000000")

    def test_only_an_unsubmitted_design_of_the_latest_phase_runs(self) -> None:
        submitted = self._investigation("a", [{"type": "meta", "phase": "design"}], {
            "01-design": {"validated-experiment.yml": _SPEC,
                          "submitted-experiment.yml": _SPEC}})
        superseded = self._investigation("b", [{"type": "meta", "phase": "design"}], {
            "01-design": {"validated-experiment.yml": _SPEC},
            "02-interpret": {}})
        nothing = self._investigation("c", [{"type": "meta", "phase": "design"}], {})

        for investigation, message in ((submitted, "already submitted"),
                                       (superseded, "validated no design"),
                                       (nothing, "has no phases")):
            with self.assertRaisesRegex(execute.ExecuteError, message):
                execute.execute(investigation, _Workspace(self.inbox))

    def test_a_phase_stopped_without_a_report_runs_again_and_is_superseded(self) -> None:
        investigation = self._dry_run_design()
        status_dir = self.trajectories / "status"
        results = Path(self.temporary.name) / "results"
        phase = investigation / "phases" / "01-design"

        execute.execute(investigation, _Workspace(
            self.inbox, status_dir=status_dir, code="1797000001", results=results))
        # Still running: a second execution is refused.
        with self.assertRaisesRegex(execute.ExecuteError, "1797000001 \\(running\\)"):
            execute.execute(investigation, _Workspace(self.inbox, status_dir=status_dir))
        # The benchmark started its result folder, then its process ended
        # without a report: stopped.
        (results / "1797000001").mkdir(parents=True)
        _status(status_dir, "1797000001", "stopped", results)

        workspace = _Workspace(self.inbox, status_dir=status_dir, code="1797000002",
                               results=results)
        execute.execute(investigation, workspace)

        # Each submission keeps its own archive.
        self.assertEqual(execute.phase_submissions(phase), ["1797000001", "1797000002"])
        # The rerun is written under the name the design phase validated it as.
        self.assertEqual(workspace.calls[0][1], "inbox/aggregation_01.yml")
        experiments = study.load(investigation)["experiments"]
        self.assertEqual([entry["code"] for entry in experiments],
                         ["1797000001", "1797000002"])
        self.assertEqual(experiments[0]["standing"], "stopped")
        self.assertEqual(experiments[0]["superseded_by"], "1797000002")
        self.assertEqual(experiments[1]["supersedes"], "1797000001")
        self.assertNotIn("standing", experiments[1])
        self.assertEqual(execute.latest_result_code(investigation), "1797000002")

        record = study.load(investigation)
        answer = study.render_answer(investigation, record, results, "answer")
        self.assertIn("Stopped before it finished", answer)
        # A stopped run names its result folder, never a report it does not have.
        self.assertIn(f"- Result folder: {(results / '1797000001').as_posix()} (no report)",
                      answer)
        self.assertNotIn("1797000001/report/index.md", answer)
        self.assertIn(f"- Report: {(results / '1797000002').as_posix()}/report/index.md",
                      answer)
        self.assertIn("Superseded by: 1797000002", answer)
        self.assertIn("Supersedes: 1797000001", answer)

    def test_a_finished_submission_is_never_run_again(self) -> None:
        investigation = self._dry_run_design()
        status_dir = self.trajectories / "status"
        results = Path(self.temporary.name) / "results"
        execute.execute(investigation, _Workspace(
            self.inbox, status_dir=status_dir, results=results))
        (results / "1797000001" / "report").mkdir(parents=True)
        (results / "1797000001" / "report" / "index.md").write_text("# report\n")

        with self.assertRaisesRegex(execute.ExecuteError, "1797000001 \\(finished\\)"):
            execute.execute(investigation, _Workspace(self.inbox, status_dir=status_dir))
        # Without the status files nothing can be judged, so nothing runs again.
        with self.assertRaisesRegex(execute.ExecuteError, "state unknown"):
            execute.latest_validated_phase(investigation)

    def test_a_follow_up_run_again_keeps_its_parent_and_its_budget(self) -> None:
        investigation = self._investigation("20261216T003028548618", [
            {"type": "meta", "phase": "design"},
            {"type": "outcome", "code": "1797000000", "followups_remaining": 2},
            {"type": "meta", "phase": "interpret",
             "report": "/results/1797000000/report/index.md"},
            {"type": "outcome", "validated_path": "inbox/follow.yml", "code": None,
             "followups_remaining": 2, "phase_complete": True,
             "followup_decision": {"action": "followup", "independent_repeat": False}},
        ], {"01-design": {"validated-experiment.yml": _SPEC},
            "02-interpret": {"validated-experiment.yml": _SPEC}})
        study.save(investigation, {"study_id": investigation.name, "status": "answered",
                                   "experiments": [{"code": "1797000000",
                                                    "role": "initial"}]})
        status_dir = self.trajectories / "status"
        results = Path(self.temporary.name) / "results"
        execute.execute(investigation, _Workspace(
            self.inbox, status_dir=status_dir, code="1797000001", results=results))
        (results / "1797000001").mkdir(parents=True)
        _status(status_dir, "1797000001", "stopped", results)

        workspace = _Workspace(self.inbox, status_dir=status_dir, code="1797000002",
                               results=results)
        execute.execute(investigation, workspace)

        self.assertEqual(workspace.calls[0][1], "inbox/follow.yml")
        # The follow-up was spent once, by its first submission's design.
        self.assertEqual(_events(investigation)[-1]["followups_remaining"], 1)
        experiments = study.load(investigation)["experiments"]
        self.assertEqual(experiments[-1]["follow_up_of"], "1797000000")
        self.assertEqual(experiments[-1]["supersedes"], "1797000001")

    def test_a_design_that_no_longer_validates_is_not_submitted(self) -> None:
        investigation = self._dry_run_design()
        workspace = _Workspace(self.inbox, valid=False)

        with self.assertRaisesRegex(execute.ExecuteError, "node is gone"):
            execute.execute(investigation, workspace)

        self.assertNotIn("submit", [name for name, _ in workspace.calls])
        self.assertEqual(len(_events(investigation)), 2)
        self.assertEqual(study.load(investigation)["status"], "designed")

    def test_a_refused_submission_is_reported_and_recorded_nowhere(self) -> None:
        investigation = self._dry_run_design()

        with self.assertRaisesRegex(execute.ExecuteError, "another experiment"):
            execute.execute(investigation, _Workspace(self.inbox, refuse=True))

        self.assertEqual(len(_events(investigation)), 2)
        self.assertTrue((investigation / "answer.md").is_file())


if __name__ == "__main__":
    unittest.main()
