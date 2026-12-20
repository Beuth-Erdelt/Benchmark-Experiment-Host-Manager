"""Tests for :mod:`agent.harness.compare`: interpretations side by side (#1109).

Authors: Patrick K. Erdelt
Copyright (C) 2026 Patrick K. Erdelt
SPDX-License-Identifier: AGPL-3.0-or-later
See LICENSE for details.
"""
from __future__ import annotations

import csv
import io
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path

import yaml

from agent.harness import compare, study


def _observation(identifier, phase, value, condition=None, metric="Power@Size [~Q/h]"):
    return {"id": identifier, "experiment": "101", "metric": metric,
            "condition": condition or {"phase": phase}, "row": {"phase": phase},
            "value": value, "unit": "~Q/h", "source": "report/benchmarking.md#Per Phase",
            "setup": {"system": phase.split("-")[0], "cpu": 4.0}}


def _claim(identifier, stance, ranking, metrics=("Power@Size [~Q/h]",)):
    return {"id": identifier, "question": "q", "kind": "comparison", "stance": stance,
            "statement": "s", "factor": "system", "ranking": list(ranking),
            "metrics": list(metrics), "derived_from": ["o1", "o2"]}


class CompareTest(unittest.TestCase):

    def setUp(self) -> None:
        self.temporary = tempfile.TemporaryDirectory()
        self.root = Path(self.temporary.name)
        self._study("s1", "supported", [
            _observation("o1", "pgduckdb-1-1-1", 4759.53),
            _observation("o2", "postgresql-1-1-1", 2592.55),
        ], [_claim("c1", "supports", ["PgDuckDB", "PostgreSQL"]),
            {"id": "c2", "kind": "interaction", "stance": "supports", "factor": "system",
             "by": "cpu", "change": "narrows", "measure": "relative",
             "metrics": ["Power@Size [~Q/h]"], "derived_from": []}])
        # Picks the same cell by other columns, and one cell s1 did not quote.
        self._study("s2", "refuted", [
            _observation("o1", "pgduckdb-1-1-1", 4759.53, {"host_limits_cpu": "4",
                                                           "configuration": "PgDuckDB-1"}),
            _observation("o2", "postgresql-1-1-2", 1585.96),
        ], [_claim("c1", "refutes", ["PgDuckDB", "PostgreSQL"]),
            {"id": "c2", "kind": "interaction", "stance": "supports", "factor": "system",
             "by": "cpu", "change": "widens", "measure": "absolute",
             "metrics": ["Power@Size [~Q/h]"], "derived_from": []}])
        # Interpreted before 1.2.0: a verdict, nothing to line up.
        self._study("s3", "supported", None, None, version="1.1.0")

    def tearDown(self) -> None:
        self.temporary.cleanup()

    def _study(self, name, verdict, observations, claims, version="1.2.0"):
        summary = {"agent_summary_version": version, "experiment_code": "101",
                   "verdict": {"status": verdict, "conclusion": f"{name} says {verdict}"},
                   "model": {"model": f"model-{name}"}}
        if observations is not None:
            summary.update(observations=observations, claims=claims)
        folder = self.root / name / "summaries"
        folder.mkdir(parents=True)
        (folder / "101.yml").write_text(yaml.safe_dump(summary), encoding="utf-8")
        # A summary beside the result is another interpretation's; never read.
        (self.root / name / "summaries" / "notes.txt").write_text("x")

    def _load(self):
        return compare.load([self.root / name for name in ("s1", "s2", "s3")])

    def test_the_same_cell_lines_up_however_it_was_picked(self) -> None:
        text = compare.render(self._load())
        self.assertIn("| report/benchmarking.md#Per Phase | phase=pgduckdb-1-1-1 | "
                      "Power@Size [~Q/h] | ~Q/h | 4759.53 | 4759.53 |  | same, 2 of 3 |", text)
        self.assertIn("phase=postgresql-1-1-2 | Power@Size [~Q/h] | ~Q/h |  | 1585.96 |  | "
                      "only 1 of 3 |", text)

    def test_claims_line_up_on_what_they_are_about(self) -> None:
        text = compare.render(self._load())
        # Same ranking, opposite stance: they differ.
        self.assertIn("| comparison | system |  | Power@Size [~Q/h] | "
                      "c1 supports: PgDuckDB > PostgreSQL | c1 refutes: PgDuckDB > PostgreSQL "
                      "|  | differs, 2 of 3 |", text)
        # The ratio narrows, the difference widens: both shown with their measure.
        self.assertIn("| interaction | system | cpu | Power@Size [~Q/h] | "
                      "c2 supports: narrows (relative) | c2 supports: widens (absolute) |  | "
                      "differs, 2 of 3 |", text)
        self.assertIn("Verdicts: differs: 2 supported, 1 refuted (s2)", text)
        self.assertIn("| s3 | model-s3 | 101 | supported | no claims | 0 | 0 | checked |", text)
        self.assertNotIn("Recorded after failed repairs", text)

    def test_a_table_per_model_says_what_each_did(self) -> None:
        # A second study of model-s1, accepted after failed repairs without claims.
        path = self.root / "s5" / "summaries" / "101.yml"
        path.parent.mkdir(parents=True)
        path.write_text(yaml.safe_dump({
            "agent_summary_version": "1.2.0", "experiment_code": "101",
            "verdict": {"status": "refuted", "conclusion": "c"},
            "model": {"model": "model-s1"},
            "observations": [_observation("o1", "pgduckdb-1-1-1", 4759.53)], "claims": [],
            "incomplete_record": {"rounds": 4, "omitted": {"claims": "claims[0]: ..."}}}),
            encoding="utf-8")
        text = compare.render(compare.load([self.root / name for name in ("s1", "s2", "s5")]))
        self.assertIn("| model | interpretations | verdicts | against claims | checked | "
                      "after failed repairs | omitted observations | omitted claims | "
                      "observations (median) | claims (median) |", text)
        self.assertIn("| model-s1 | 2 | 1 supported, 1 refuted | 1 follows, 1 no claims | "
                      "1 | 1 | 0 | 1 | 1.5 | 1 |", text)
        self.assertIn("| model-s2 | 1 | 1 refuted | 1 follows | 1 | 0 | 0 | 0 | 2 | 2 |", text)
        # One model only: no table.
        self.assertNotIn("## Per model", compare.render(compare.load([self.root / "s1"])))

    def test_numbers_agree_by_amount(self) -> None:
        self.assertEqual(compare._agreement([6750, 6750.0], 2, 2), "same")
        self.assertEqual(compare._agreement([[6750, "a"], [6750.0, "a"]], 2, 2), "same")
        self.assertEqual(compare._agreement([True, 1], 2, 2), "differs")
        self.assertEqual(compare._agreement([6750, 6750.5], 2, 3), "differs, 2 of 3")

    def test_a_record_accepted_after_failed_repairs_is_marked(self) -> None:
        path = self.root / "s4" / "summaries" / "101.yml"
        path.parent.mkdir(parents=True)
        path.write_text(yaml.safe_dump({
            "agent_summary_version": "1.2.0", "experiment_code": "101",
            "verdict": {"status": "refuted", "conclusion": "c"},
            "model": {"model": "model-s4"}, "observations": [], "claims": [],
            "incomplete_record": {"rounds": 4, "omitted": {
                "observations": "observations[0]: ...", "claims": "claims[0]: ..."}}},
            sort_keys=False), encoding="utf-8")
        interpretations = compare.load([self.root / name for name in ("s1", "s2", "s3", "s4")])
        text = compare.render(interpretations)
        self.assertIn("| s4 | model-s4 | 101 | refuted | no claims | 0 | 0 | "
                      "after 4 failed rounds, omitted observations, claims |", text)
        self.assertIn("Verdicts: differs: 2 supported, 2 refuted (s2, s4)", text)
        self.assertIn("Recorded after failed repairs: 1 of 4 (claims omitted in 1; "
                      "observations omitted in 1): s4 (refuted)", text)
        compare.write_csv(interpretations, self.root / "csv")
        with (self.root / "csv" / "verdicts.csv").open(encoding="utf-8") as handle:
            rows = {row["study"]: row for row in csv.DictReader(handle)}
        self.assertEqual((rows["s4"]["failed_rounds"], rows["s4"]["omitted"]),
                         ("4", "observations, claims"))
        self.assertEqual((rows["s1"]["failed_rounds"], rows["s1"]["omitted"]), ("", ""))

    def test_a_verdict_is_checked_against_its_claims_question_by_question(self) -> None:
        faster, cores = "Is A faster?", "Does it depend on cores?"

        def claim(identifier, question, stance, kind="comparison"):
            return {"id": identifier, "question": question, "kind": kind, "stance": stance}

        def judged(verdict, claims):
            return compare.consistency(compare.Interpretation(
                "s", "101", {"verdict": {"status": verdict}, "claims": claims}))

        # One question refutes: the conjunction is refuted.
        both = [claim("c1", faster, "supports"), claim("c2", cores, "refutes", "interaction")]
        self.assertEqual((judged("refuted", both).label, judged("refuted", both).implied),
                         ("follows", "refuted"))
        # Inconclusive although a question refutes: weaker than the claims.
        self.assertEqual(judged("inconclusive", both).label, "weaker than claims")
        # Supported although a question refutes.
        self.assertEqual(judged("supported", both).label, "contradicts")
        # Supported, but the cores question has only neutral claims: one part unbacked.
        unbacked = judged("supported", [claim("c1", faster, "supports"),
                                        claim("c2", cores, "neutral", "trend")])
        self.assertEqual((unbacked.label, unbacked.implied), ("stronger than claims",
                                                              "inconclusive"))
        self.assertEqual(unbacked.reason,
                         "Is A faster?: supports (c1); Does it depend on cores?: open (c2)")
        # Both stances on one question leave it mixed, hence inconclusive.
        mixed = judged("inconclusive", [claim("c1", faster, "supports"),
                                        claim("c2", faster, "refutes")])
        self.assertEqual((mixed.label, mixed.reason), ("follows", "Is A faster?: mixed (c1, c2)"))
        # Refuted, though every question supports.
        self.assertEqual(judged("refuted", [claim("c1", faster, "supports")]).label,
                         "contradicts")
        # Check claims speak to validity: neither a stance nor a question of their own.
        checks = [claim("c1", faster, "supports"), claim("c2", cores, "refutes", "check")]
        self.assertEqual(judged("supported", checks).label, "follows")
        self.assertEqual(judged("refuted", [claim("c1", cores, "refutes", "check")]).label,
                         "no claims")
        # No claims at all, and an invalid verdict, which needs none.
        self.assertEqual((judged("supported", []).label, judged("supported", []).implied),
                         ("no claims", ""))
        self.assertEqual(judged("invalid", both).label, "not applicable")

    def test_verdicts_that_do_not_follow_their_claims_are_listed(self) -> None:
        path = self.root / "s6" / "summaries" / "101.yml"
        path.parent.mkdir(parents=True)
        path.write_text(yaml.safe_dump({
            "agent_summary_version": "1.2.0", "experiment_code": "101",
            "verdict": {"status": "inconclusive", "conclusion": "c"},
            "model": {"model": "model-s6"}, "observations": [],
            "claims": [_claim("c1", "refutes", ["PostgreSQL", "PgDuckDB"])]}), encoding="utf-8")
        interpretations = compare.load([self.root / name for name in ("s1", "s2", "s3", "s6")])
        text = compare.render(interpretations)
        self.assertIn("| s6 | model-s6 | 101 | inconclusive | weaker than claims | 0 | 1 | "
                      "checked |", text)
        self.assertIn("### Verdict against claims\n\n"
                      "2 follows, 1 weaker than claims, 1 no claims.", text)
        self.assertIn("| s6 | inconclusive | refuted | weaker than claims | q: refutes (c1) |",
                      text)
        self.assertNotIn("| s1 | supported | supported |", text)
        compare.write_csv(interpretations, self.root / "csv")
        with (self.root / "csv" / "verdicts.csv").open(encoding="utf-8") as handle:
            rows = {row["study"]: row for row in csv.DictReader(handle)}
        self.assertEqual((rows["s6"]["implied_verdict"], rows["s6"]["against_claims"],
                          rows["s6"]["question_stances"]),
                         ("refuted", "weaker than claims", "q: refutes (c1)"))
        # s1's interaction claim names no question; it groups under "(no question)".
        self.assertEqual(rows["s1"]["question_stances"],
                         "q: supports (c1); (no question): supports (c2)")
        self.assertEqual((rows["s3"]["implied_verdict"], rows["s3"]["against_claims"]),
                         ("", "no claims"))

    def test_entries_dropped_one_by_one_are_counted(self) -> None:
        item = compare.Interpretation("s7", "101", {
            "verdict": {"status": "refuted"},
            "incomplete_record": {"rounds": 4, "omitted": {"follow_up": "x"},
                                  "dropped": {"observations": ["a", "b"], "claims": ["c"]}}})
        self.assertEqual(item.dropped, {"observations": 2, "claims": 1})
        self.assertEqual(item.recorded, "after 4 failed rounds, omitted follow_up, "
                                        "dropped 2 of observations, dropped 1 of claims")

    def test_one_experiment_or_none_at_all(self) -> None:
        self.assertEqual(compare.load([self.root / "s1"], experiment="999"), [])
        self.assertIn("No summaries found.", compare.render([]))

    def test_csv_is_long_format(self) -> None:
        written = compare.write_csv(self._load(), self.root / "csv")
        self.assertEqual([path.name for path in written],
                         ["verdicts.csv", "observations.csv", "claims.csv"])
        with (self.root / "csv" / "observations.csv").open(encoding="utf-8") as handle:
            rows = list(csv.DictReader(handle))
        self.assertEqual(len(rows), 4)
        self.assertEqual(rows[0]["row"], "phase=pgduckdb-1-1-1")
        self.assertEqual(rows[0]["setup_system"], "pgduckdb")
        with (self.root / "csv" / "claims.csv").open(encoding="utf-8") as handle:
            claims = list(csv.DictReader(handle))
        self.assertEqual([(row["study"], row["finding"]) for row in claims], [
            ("s1", "PgDuckDB > PostgreSQL"), ("s1", "narrows (relative)"),
            ("s2", "PgDuckDB > PostgreSQL"), ("s2", "widens (absolute)")])

    def test_the_command_takes_ids_under_the_trajectories_folder(self) -> None:
        output = io.StringIO()
        with redirect_stdout(output):
            code = study.main(["compare", "s1", "s2", "--trajectories", str(self.root),
                               "--csv", str(self.root / "out")])
        self.assertEqual(code, 0)
        self.assertIn("# Comparison of 2 studies", output.getvalue())
        self.assertTrue((self.root / "out" / "claims.csv").is_file())
        self.assertEqual(study.main(["compare", "nope", "--trajectories", str(self.root)]), 2)


if __name__ == "__main__":
    unittest.main()
