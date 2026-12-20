"""Tests for :mod:`agent.harness.compare`: which studies a command line names (#1113).

Authors: Patrick K. Erdelt
Copyright (C) 2026 Patrick K. Erdelt
SPDX-License-Identifier: AGPL-3.0-or-later
See LICENSE for details.
"""
from __future__ import annotations

import io
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

import yaml

from agent.harness import compare, study


class CompareCommandTest(unittest.TestCase):

    def setUp(self) -> None:
        self.temporary = tempfile.TemporaryDirectory()
        self.root = Path(self.temporary.name)
        # A cohort of two replicas, and one study of another question.
        for name in ("20261218T025126178456-1", "20261218T025126178456-2", "20261219T100000000000"):
            self._study(name)
        self._cohort("20261218T025126178456", {
            "20261218T025126178456-2.log": "investigation: {root}/20261218T025126178456-2\n",
            "20261218T025126178456-1.log": (
                "investigation: {root}/20261218T025126178456-1\n"
                "error: agent interpret phase failed; investigation: {root}/elsewhere\n"),
        })
        # The archive of a study is no study.
        (self.root / "20261001T000000000000.zip").write_text("x")
        (self.root / "inbox").mkdir()

    def tearDown(self) -> None:
        self.temporary.cleanup()

    def _study(self, name: str) -> None:
        folder = self.root / name / "summaries"
        folder.mkdir(parents=True)
        (self.root / name / "trajectory.jsonl").write_text("")
        summary = {"agent_summary_version": "1.2.0", "experiment_code": "101",
                   "verdict": {"status": "supported", "conclusion": name},
                   "model": {"model": "m"}}
        (folder / "101.yml").write_text(yaml.safe_dump(summary), encoding="utf-8")

    def _cohort(self, timestamp: str, logs: dict[str, str]) -> None:
        folder = self.root / compare.COHORTS / timestamp
        folder.mkdir(parents=True)
        for name, text in logs.items():
            (folder / name).write_text(text.format(root=self.root), encoding="utf-8")

    def _names(self, *names: str) -> list[str]:
        return [path.name for path in compare.resolve_inputs(list(names), self.root)]

    def test_a_study_by_name_prefix_or_path(self) -> None:
        self.assertEqual(self._names("20261219T100000000000"), ["20261219T100000000000"])
        self.assertEqual(self._names("20261219"), ["20261219T100000000000"])
        self.assertEqual(self._names(str(self.root / "20261218T025126178456-2")),
                         ["20261218T025126178456-2"])

    def test_a_cohort_names_its_studies_in_order_before_a_prefix_would(self) -> None:
        # The timestamp is also a prefix of both replicas, which alone is ambiguous.
        expected = ["20261218T025126178456-1", "20261218T025126178456-2"]
        self.assertEqual(self._names("20261218T025126178456"), expected)
        self.assertEqual(self._names(str(self.root / "cohorts" / "20261218T025126178456")),
                         expected)

    def test_a_log_from_another_machine_is_read_by_the_study_name(self) -> None:
        self._cohort("20261220T000000000000", {
            "x.log": "investigation: /data/agent/20261219T100000000000\n"})
        self.assertEqual(self._names("20261220T000000000000"), ["20261219T100000000000"])

    def test_each_study_once_in_the_order_named(self) -> None:
        self.assertEqual(
            self._names("20261219T100000000000", "20261218T025126178456",
                        "20261218T025126178456-1"),
            ["20261219T100000000000", "20261218T025126178456-1", "20261218T025126178456-2"])

    def test_wildcards_match_studies_only(self) -> None:
        self.assertEqual(self._names("2026121*"), [
            "20261218T025126178456-1", "20261218T025126178456-2", "20261219T100000000000"])
        self.assertEqual(self._names(str(self.root / "*")), [
            "20261218T025126178456-1", "20261218T025126178456-2", "20261219T100000000000"])
        with self.assertRaises(compare.CompareError):
            self._names("1999*")

    def test_names_that_match_no_study_or_several(self) -> None:
        for name in ("nope", "2026121", "inbox"):
            with self.subTest(name=name), self.assertRaises(compare.CompareError):
                self._names(name)
        with self.assertRaises(compare.CompareError):
            compare.resolve_inputs(["20261219T100000000000"], None)
        self.assertEqual(
            [p.name for p in compare.resolve_inputs([str(self.root / "20261219T100000000000")],
                                                     None)],
            ["20261219T100000000000"])

    def test_interpretation_prints_and_writes_csv(self) -> None:
        output = io.StringIO()
        with redirect_stdout(output), redirect_stderr(io.StringIO()):
            code = compare.main(["interpretation", "20261218T025126178456",
                                 "--trajectories", str(self.root),
                                 "--csv", str(self.root / "out")])
        self.assertEqual(code, 0)
        self.assertIn("# Comparison of 2 studies", output.getvalue())
        self.assertTrue((self.root / "out" / "claims.csv").is_file())

    def test_exit_codes(self) -> None:
        with redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()):
            self.assertEqual(compare.main(["interpretation", "nope",
                                           "--trajectories", str(self.root)]), 2)
            self.assertEqual(compare.main(["interpretation", "20261219T100000000000",
                                           "--experiment", "999",
                                           "--trajectories", str(self.root)]), 1)

    def test_study_lists_and_no_longer_compares(self) -> None:
        with redirect_stderr(io.StringIO()), self.assertRaises(SystemExit):
            study.main(["compare", "20261219T100000000000", "--trajectories", str(self.root)])


if __name__ == "__main__":
    unittest.main()
