"""Tests for :mod:`agent.harness.compare_designs`: designs side by side (#1113).

Authors: Patrick K. Erdelt
Copyright (C) 2026 Patrick K. Erdelt
SPDX-License-Identifier: AGPL-3.0-or-later
See LICENSE for details.
"""
from __future__ import annotations

import copy
import csv
import io
import json
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

import yaml

from agent.harness import compare, compare_designs as designs_module
from agent.harness.compare_designs import Design, build_matrix, flatten

_CATALOG = yaml.safe_load(Path("contracts/contract_catalog.yml").read_text(encoding="utf-8"))

#: A design as the agent writes one: two systems, two CPU sizes, one override.
_BASE = {
    "title": "PgDuckDB vs PostgreSQL",
    "hypothesis": "PgDuckDB is faster.",
    "discriminates": ["system", "concurrency", "cpu"],
    "mode": "run",
    "workload": {"name": "tpch",
                 "params": {"scaling_factor": 10, "active_queries": [1, 13, 18]},
                 "rounds": [1, 2, 4], "repetitions": 3},
    "loading": {"post_load": {"statistics": True, "indexes": False, "constraints": False}},
    "systems": [{"name": "PostgreSQL", "profile": "analytical-ssd"},
                {"name": "PgDuckDB", "profile": "analytical-ssd",
                 "override": {"duckdb_force_execution": True}}],
    "resources": {"cpu": [{"request": "32", "limit": "32"}, {"request": "64", "limit": "64"}],
                  "memory": {"request": "64Gi", "limit": "64Gi"}},
}


def _design(label: str, changes=None, document=None) -> Design:
    document = copy.deepcopy(document if document is not None else _BASE)
    for change in changes or []:
        change(document)
    return Design(label, Path(f"{label}.yml"), document)


def _matrix(*designs: Design, catalog=_CATALOG):
    keys, rows = build_matrix(list(designs), catalog)
    return keys, rows


class FlattenTest(unittest.TestCase):

    def test_rows_are_settings(self) -> None:
        flat = flatten({"a": {"b": [1, 2]},
                        "systems": [{"name": "X", "profile": "p"}],
                        "cpu": [{"request": "8"}, {"request": "16", "limit": "16"}],
                        "memory": [{"request": "4Gi"}]})
        self.assertEqual(flat["a.b"], "[1, 2]")
        self.assertEqual(flat["systems[X].profile"], "p")
        self.assertEqual(flat["cpu.request"], "8 / 16")
        self.assertEqual(flat["cpu.limit"], "– / 16")
        # A one-item list reads like the mapping it can replace.
        self.assertEqual(flat["memory.request"], "4Gi")

    def test_a_setting_only_one_design_has_stays_next_to_its_neighbours(self) -> None:
        keys = designs_module.merge_key_order([{"a": "1", "c": "1"}, {"a": "1", "b": "1", "c": "1"}])
        self.assertEqual(keys, ["a", "b", "c"])


class MatrixTest(unittest.TestCase):

    def test_values_are_compared_as_the_catalog_reads_them(self) -> None:
        def other_spelling(document):
            document["resources"]["cpu"] = [{"request": 32, "limit": "32.0"},
                                            {"request": "64000m", "limit": 64}]
            document["resources"]["memory"] = {"request": "65536Mi", "limit": "64Gi"}
            document["discriminates"] = ["cpu", "system", "concurrency"]
            del document["mode"]
        _keys, rows = _matrix(_design("a"), _design("b", [other_spelling]))
        for key in ("resources.cpu.request", "resources.cpu.limit",
                    "resources.memory.request", "discriminates", "mode"):
            with self.subTest(key=key):
                self.assertFalse(rows[key].differs, rows[key].effective)
        self.assertIn("default run", rows["mode"].note)
        # Without the catalog the spellings differ.
        _keys, raw = _matrix(_design("a"), _design("b", [other_spelling]), catalog=None)
        self.assertTrue(raw["resources.cpu.request"].differs)

    def test_a_difference_is_a_difference(self) -> None:
        def less_memory(document):
            document["resources"]["memory"] = {"request": "32Gi", "limit": "32Gi"}
        _keys, rows = _matrix(_design("a"), _design("b", [less_memory]))
        self.assertTrue(rows["resources.memory.request"].differs)
        self.assertFalse(rows["workload.rounds"].differs)

    def test_systems_with_the_same_values_collapse_and_knobs_are_resolved(self) -> None:
        keys, rows = _matrix(_design("a"), _design("b"))
        self.assertIn("systems[*].profile", keys)
        self.assertIn("systems[*].post_load.statistics", keys)
        self.assertNotIn("loading.post_load.statistics", keys)
        knob = "systems[PgDuckDB].knobs.duckdb_force_execution"
        self.assertIn(knob, keys)
        self.assertIn("(override)", rows[knob].written[0])
        self.assertNotIn("systems[PgDuckDB].override.duckdb_force_execution", keys)

    def test_a_system_post_load_replaces_the_shared_one(self) -> None:
        def own_post_load(document):
            document["systems"][0]["post_load"] = {"statistics": False}
        _keys, rows = _matrix(_design("a"), _design("b", [own_post_load]))
        self.assertTrue(rows["systems[PostgreSQL].post_load.statistics"].differs)
        self.assertFalse(rows["systems[PgDuckDB].post_load.statistics"].differs)


class StatisticsAndGroupsTest(unittest.TestCase):

    def setUp(self) -> None:
        def no_statistics(document):
            document["loading"]["post_load"]["statistics"] = False

        def one_round(document):
            document["workload"]["rounds"] = [1]

        def less_memory(document):
            document["resources"]["memory"] = {"request": "32Gi", "limit": "32Gi"}
        self.designs = [_design("good1"), _design("good2"), _design("good3"),
                        _design("nostats", [no_statistics]), _design("oneround", [one_round]),
                        _design("small", [less_memory, no_statistics])]
        self.keys, self.rows = _matrix(*self.designs)
        self.temporary = tempfile.TemporaryDirectory()
        self.root = Path(self.temporary.name)

    def tearDown(self) -> None:
        self.temporary.cleanup()

    def _rules(self, document) -> Path:
        path = self.root / "rules.yml"
        path.write_text(yaml.safe_dump(document), encoding="utf-8")
        return path

    def test_majority_and_outliers(self) -> None:
        dist = designs_module.Distribution.of(self.rows["workload.rounds"])
        majority, others, outliers = designs_module.classify(dist, 6, 0.2)
        self.assertEqual((majority, others, outliers), ("[1, 2, 4]", [], ["[1]"]))
        text = designs_module.render(self.designs, self.keys, self.rows, outlier_share=0.2)
        self.assertIn("## Statistics", text)
        self.assertIn("[1] ×1: oneround", text)

    def test_the_first_matching_group_wins(self) -> None:
        groups = designs_module.load_rules(self._rules({"groups": [
            {"name": "partial", "any": [{"setting": "workload.rounds", "items_lt": 2}]},
            {"name": "confounded",
             "any": [{"setting": "systems[*].post_load.statistics", "is_not": True}]},
            {"name": "deviates", "all": [
                {"setting": "resources.memory.request", "is_not": "64Gi"},
                {"setting": "workload.params.active_queries", "has_all": [13, 18]}]},
            {"name": "rest"},
        ]})).groups
        assigned = designs_module.assign_groups(groups, self.rows, len(self.designs))
        self.assertEqual([group.name for group, _ in assigned],
                         ["rest", "rest", "rest", "confounded", "partial", "confounded"])
        self.assertEqual(assigned[4][1], ["workload.rounds = [1]"])

    def test_operators(self) -> None:
        holds = designs_module._holds
        self.assertTrue(holds("in", ["32Gi", "16Gi"], "32Gi", "32Gi"))
        self.assertTrue(holds("not_in", ["32Gi"], "64Gi", "64Gi"))
        self.assertTrue(holds("has_any", [13, 99], "[1, 13, 18]", "[1, 13, 18]"))
        self.assertTrue(holds("lacks_any", [1, 99], "[1, 13, 18]", "[1, 13, 18]"))
        self.assertTrue(holds("min_ge", 8, "8 / 32", "8 / 32"))
        self.assertTrue(holds("max_lt", 64, "8 / 32", "8 / 32"))
        self.assertTrue(holds("items_ge", 3, "[1, 2, 4]", "[1, 2, 4]"))
        self.assertTrue(holds("written_contains", "(override)", "true", "true (override)"))
        self.assertFalse(holds("min_ge", 8, "–", "–"))

    def test_invalid_rules_are_refused(self) -> None:
        for document in ({"groups": []},
                         {"groups": [{"name": "x", "any": [{"setting": "a", "bigger": 1}]}]},
                         {"groups": [{"name": "x", "any": [{"setting": "a", "is": 1, "in": [1]}]}]},
                         {"groups": [{"name": "x", "any": [], "all": []}]},
                         {"groups": [{"any": []}]},
                         ["not", "a", "mapping"]):
            with self.subTest(document=document), self.assertRaises(ValueError):
                designs_module.load_rules(self._rules(document))

    def test_csv_is_long_format(self) -> None:
        rules = designs_module.load_rules(self._rules({"groups": [
            {"name": "partial", "any": [{"setting": "workload.rounds", "items_lt": 2}]},
            {"name": "rest"}]}))
        written = designs_module.write_csv(self.designs, self.keys, self.rows,
                                           self.root / "csv", rules, diff_only=True)
        self.assertEqual([path.name for path in written],
                         ["designs.csv", "settings.csv", "statistics.csv", "distances.csv"])
        with written[0].open(encoding="utf-8") as handle:
            rows = list(csv.DictReader(handle))
        self.assertEqual([(row["label"], row["group"]) for row in rows][3:5],
                         [("nostats", "rest"), ("oneround", "partial")])
        with written[1].open(encoding="utf-8") as handle:
            settings = list(csv.reader(handle))
        self.assertEqual(settings[0], ["setting", "differs", "note",
                                       *[design.label for design in self.designs]])
        self.assertTrue(all(row[1] == "True" for row in settings[1:]))
        with written[2].open(encoding="utf-8") as handle:
            statistics = list(csv.DictReader(handle))
        self.assertIn({"value": "[1]", "labels": "oneround"},
                      [{"value": row["value"], "labels": row["labels"]} for row in statistics
                       if row["setting"] == "workload.rounds"])


def _event(kind: str, **fields) -> str:
    return json.dumps({"type": kind, **fields})


class LoadTest(unittest.TestCase):
    """Studies on disk: phases, runs, copies and questions."""

    def setUp(self) -> None:
        self.temporary = tempfile.TemporaryDirectory()
        self.root = Path(self.temporary.name)

    def tearDown(self) -> None:
        self.temporary.cleanup()

    def _study(self, name: str, phases=("01-design",), copy_of=None, question="Q?",
               refused: bool = False) -> Path:
        study = self.root / name
        events = []
        for number, phase in enumerate(phases, 1):
            folder = study / "phases" / phase
            folder.mkdir(parents=True)
            document = copy.deepcopy(_BASE)
            document["workload"]["repetitions"] = number
            (folder / "validated-experiment.yml").write_text(yaml.safe_dump(document),
                                                            encoding="utf-8")
            events += [_event("meta", phase=phase.split("-", 1)[1], model=f"m{number}"),
                       _event("assistant"),
                       _event("tool_call", tool="validate", result={
                           "valid": False,
                           "errors": [{"stage": "catalog", "kind": "catalog_rejected"}]})
                       if refused else _event("assistant"),
                       _event("tool_call", tool="validate", result={"valid": True}),
                       _event("outcome", turns=7)]
        (study / "trajectory.jsonl").write_text("\n".join(events) + "\n", encoding="utf-8")
        (study / "task.txt").write_text(question + "\n", encoding="utf-8")
        record = {"study_version": 1, "study_id": name, "status": "designed"}
        if copy_of:
            record["copy_of"] = copy_of
        (study / "study.yml").write_text(yaml.safe_dump(record), encoding="utf-8")
        return study

    def test_phases_initial_latest_and_all(self) -> None:
        study = self._study("s1", phases=("01-design", "02-interpret"))
        expected = {"initial": ["s1"], "latest": ["s1/02-interpret"],
                    "all": ["s1", "s1/02-interpret"]}
        for phase, labels in expected.items():
            with self.subTest(phase=phase):
                found, skipped = designs_module.load([study], phase)
                self.assertEqual([design.label for design in found], labels)
                self.assertEqual(skipped, [])
        with self.assertRaises(ValueError):
            designs_module.load([study], "first")

    def test_a_study_without_a_design_is_named(self) -> None:
        study = self.root / "empty"
        (study / "phases" / "01-design").mkdir(parents=True)
        found, skipped = designs_module.load([study])
        self.assertEqual(found, [])
        self.assertEqual(skipped, ["empty: no validated design (--phase initial)"])
        self.assertIn("No designs found.", designs_module.render([], [], {}))

    def test_copies_are_compared_once(self) -> None:
        studies = [self._study("orig"), self._study("orig-1", copy_of="orig"),
                   self._study("orig-2", copy_of="orig"), self._study("other")]
        found, skipped = designs_module.load(studies)
        self.assertEqual([design.label for design in found], ["orig", "other"])
        self.assertEqual(skipped, ["orig-1: carries the design of orig, compared as orig",
                                   "orig-2: carries the design of orig, compared as orig"])
        # Copies without their origin: the first named stands for the others.
        found, _ = designs_module.load(studies[1:])
        self.assertEqual([design.label for design in found], ["orig-1", "other"])
        found, skipped = designs_module.load(studies, keep_copies=True)
        self.assertEqual(len(found), 4)
        self.assertEqual(skipped, [])

    def test_the_run_of_each_phase(self) -> None:
        study = self._study("s1", phases=("01-design", "02-interpret"), refused=True)
        found, _ = designs_module.load([study], "all")
        first, second = (design.run for design in found)
        self.assertEqual((first.model, second.model), ("m1", "m2"))
        self.assertEqual((first.turns, first.validations, first.refused), (7, 2, 1))
        self.assertEqual(dict(first.refusals), {"catalog:catalog_rejected": 1})

    def test_files_and_a_file_inside_a_study(self) -> None:
        study = self._study("s1")
        loose = self.root / "loose.yml"
        loose.write_text(yaml.safe_dump(_BASE), encoding="utf-8")
        found, _ = designs_module.load(
            [loose, study / "phases" / "01-design" / "validated-experiment.yml"])
        self.assertEqual([(d.label, d.study is not None, d.run is not None) for d in found],
                         [("loose", False, False), ("s1", True, True)])

    def test_different_questions_are_named(self) -> None:
        studies = [self._study("a", question="Is X faster?"),
                   self._study("b", question="Is  X\nfaster?"),
                   self._study("c", question="Is Y faster?")]
        found, _ = designs_module.load(studies)
        keys, rows = build_matrix(found, _CATALOG)
        text = designs_module.render(found, keys, rows)
        self.assertIn("The designs answer 2 different questions", text)
        self.assertIn("| Is X faster? | a, b |", text)
        found, _ = designs_module.load(studies[:2])
        keys, rows = build_matrix(found, _CATALOG)
        self.assertNotIn("different questions", designs_module.render(found, keys, rows))


class RulesPerQuestionTest(unittest.TestCase):
    """Rule files belong to a question and are found by it."""

    def setUp(self) -> None:
        self.temporary = tempfile.TemporaryDirectory()
        self.root = Path(self.temporary.name)
        self.folder = self.root / designs_module.GROUPS_DIRECTORY
        self.folder.mkdir()

    def tearDown(self) -> None:
        self.temporary.cleanup()

    def _rule_file(self, name: str, question=None, text=None) -> Path:
        path = self.folder / name
        document = {"groups": [{"name": "all"}]}
        if question is not None:
            document["question"] = question
        path.write_text(text if text is not None else yaml.safe_dump(document),
                        encoding="utf-8")
        return path

    @staticmethod
    def _designs(*questions):
        return [Design(f"d{index}", Path(f"d{index}.yml"), {}, question=question)
                for index, question in enumerate(questions)]

    def test_the_file_written_for_the_question_is_found(self) -> None:
        self._rule_file("other.yml", "Is Y faster?")
        wanted = self._rule_file("x.yaml", "Is X\n  faster?")
        self._rule_file("broken.yml", text="groups: [\n")
        self._rule_file("notes.txt", "Is X faster?")
        rules, passed = designs_module.find_rules(
            self._designs("Is X faster?", None, "Is X faster?"), self.folder)
        self.assertEqual((rules.path, rules.question), (wanted, "Is X faster?"))
        self.assertEqual(len(passed), 1)
        self.assertIn("broken.yml", passed[0])

    def test_no_file_for_several_questions_or_none(self) -> None:
        self._rule_file("x.yml", "Is X faster?")
        for questions in (("Is X faster?", "Is Y faster?"), (None,), ("Is Z faster?",)):
            with self.subTest(questions=questions):
                self.assertIsNone(designs_module.find_rules(self._designs(*questions),
                                                            self.folder)[0])
        self.assertIsNone(designs_module.find_rules(self._designs("Is X faster?"),
                                                    self.root / "missing")[0])

    def test_two_files_for_one_question_are_refused(self) -> None:
        self._rule_file("a.yml", "Is X faster?")
        self._rule_file("b.yml", "Is X faster?")
        with self.assertRaisesRegex(ValueError, "several rule files"):
            designs_module.find_rules(self._designs("Is X faster?"), self.folder)

    def test_designs_of_another_question_are_named(self) -> None:
        rules = designs_module.load_rules(self._rule_file("x.yml", "Is X faster?"))
        designs = self._designs("Is X faster?", "Is Y faster?", None)
        self.assertEqual(designs_module.other_questions(rules, designs), ["d1"])
        keys, rows = build_matrix(designs, None)
        text = designs_module.render(designs, keys, rows, rules=rules)
        self.assertIn('written for the question "Is X faster?"', text)
        self.assertIn("may not fit them: d1.", text)
        unbound = designs_module.load_rules(self._rule_file("any.yml"))
        self.assertEqual(designs_module.other_questions(unbound, designs), [])


class CommandTest(unittest.TestCase):

    def setUp(self) -> None:
        self.temporary = tempfile.TemporaryDirectory()
        self.root = Path(self.temporary.name)
        self.a = self.root / "a.yml"
        self.b = self.root / "b.yml"
        self.a.write_text(yaml.safe_dump(_BASE), encoding="utf-8")
        document = copy.deepcopy(_BASE)
        document["workload"]["rounds"] = [1]
        self.b.write_text(yaml.safe_dump(document), encoding="utf-8")

    def tearDown(self) -> None:
        self.temporary.cleanup()

    def _main(self, *arguments: str) -> tuple[int, str]:
        output = io.StringIO()
        with redirect_stdout(output), redirect_stderr(io.StringIO()):
            code = compare.main(["design", *arguments])
        return code, output.getvalue()

    def test_files_compare_and_write_csv(self) -> None:
        code, text = self._main(str(self.a), str(self.b), "--diff-only",
                                "--csv", str(self.root / "out"))
        self.assertEqual(code, 0)
        self.assertIn("# Comparison of 2 designs", text)
        self.assertIn("| ≠ | workload.rounds |", text)
        self.assertNotIn("| title |", text)
        self.assertTrue((self.root / "out" / "statistics.csv").is_file())

    def test_output_file_and_raw(self) -> None:
        code, text = self._main(str(self.root / "*.yml"), "--raw", "--no-stats",
                                "-o", str(self.root / "out.md"))
        self.assertEqual((code, text), (0, ""))
        written = (self.root / "out.md").read_text(encoding="utf-8")
        self.assertIn("values as written", written)
        self.assertNotIn("## Statistics", written)

    def test_text_shows_fields_in_full(self) -> None:
        code, text = self._main(str(self.a), str(self.b), "--no-stats",
                                "--text", "hypothesis", "--text", "workload.rounds")
        self.assertEqual(code, 0)
        self.assertNotIn("## Medoid", text)
        self.assertIn("## hypothesis", text)
        self.assertIn("## workload.rounds", text)
        self.assertIn("**b**: 1 differences\n\n[1]\n", text)

    def test_exit_codes(self) -> None:
        rules = self.root / "rules.yml"
        rules.write_text("groups: []\n", encoding="utf-8")
        self.assertEqual(self._main(str(self.a), "--groups", str(rules))[0], 2)
        self.assertEqual(self._main(str(self.a), "--catalog", str(self.root / "none.yml"))[0], 2)
        self.assertEqual(self._main(str(self.root / "nope.yml"))[0], 2)
        (self.root / "s" / "phases").mkdir(parents=True)
        (self.root / "s" / "trajectory.jsonl").write_text("")
        self.assertEqual(self._main(str(self.root / "s"))[0], 1)

    def test_rules_by_name_by_question_or_none(self) -> None:
        study = self.root / "s1"
        (study / "phases" / "01-design").mkdir(parents=True)
        (study / "phases" / "01-design" / "validated-experiment.yml").write_text(
            yaml.safe_dump(_BASE), encoding="utf-8")
        (study / "trajectory.jsonl").write_text("")
        (study / "task.txt").write_text("Is X faster?")
        groups = self.root / "groups"
        groups.mkdir()
        (groups / "x.yml").write_text(yaml.safe_dump(
            {"question": "Is X faster?", "groups": [{"name": "mine"}]}), encoding="utf-8")
        (groups / "y.yml").write_text(yaml.safe_dump(
            {"question": "Is Y faster?", "groups": [{"name": "theirs"}]}), encoding="utf-8")
        base = ("s1", "--trajectories", str(self.root), "--no-stats")
        self.assertIn("| mine | 1 |", self._main(*base)[1])
        self.assertIn("| theirs | 1 |", self._main(*base, "--groups", "y")[1])
        self.assertIn("| theirs | 1 |", self._main(*base, "--groups", "y.yml")[1])
        self.assertIn("| theirs | 1 |", self._main(*base, "--groups", str(groups / "y.yml"))[1])
        code, text = self._main(*base, "--no-groups")
        self.assertEqual(code, 0)
        self.assertNotIn("## Groups", text)
        self.assertEqual(self._main(*base, "--groups", "z")[0], 2)
        (groups / "x2.yml").write_text((groups / "x.yml").read_text(encoding="utf-8"),
                                       encoding="utf-8")
        self.assertEqual(self._main(*base)[0], 2)

    def test_interpretation_takes_no_files(self) -> None:
        with redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()):
            self.assertEqual(compare.main(["interpretation", str(self.a)]), 2)


def _rounds(rounds):
    def change(document):
        document["workload"]["rounds"] = rounds
    return change


def _post_load(option, value):
    def change(document):
        document["loading"]["post_load"][option] = value
    return change


def _memory(amount):
    def change(document):
        document["resources"]["memory"] = {"request": amount, "limit": amount}
    return change


class MedoidTest(unittest.TestCase):
    """The most typical design (#1119)."""

    def _differing(self, *designs, catalog=_CATALOG):
        keys, rows = _matrix(*designs, catalog=catalog)
        return designs_module.differing(keys, rows, range(len(designs)))

    def test_the_design_closest_to_all_others_is_the_medoid(self) -> None:
        designs = [_design("a", [_rounds([1, 4])]), _design("typical"),
                   _design("b", [_post_load("statistics", False)]),
                   _design("c", [_post_load("indexes", True)])]
        keys, rows = _matrix(*designs)
        matrix = designs_module.distance_matrix(keys, rows, len(designs))
        self.assertEqual(matrix[1], [1, 0, 1, 1])
        self.assertEqual(matrix[0][2], 2)
        found, sums = designs_module.medoids(matrix)
        self.assertEqual(found, [1])
        self.assertEqual(sums, {0: 5, 1: 3, 2: 5, 3: 5})
        # Among a, b and c alone, they tie.
        self.assertEqual(designs_module.medoids(matrix, [0, 2, 3])[0], [0, 2, 3])

    def test_free_text_does_not_count(self) -> None:
        def reworded(document):
            document["title"] = "Another title"
            document["hypothesis"] = "Another hypothesis."
        self.assertEqual(self._differing(_design("a"), _design("b", [reworded])), {})

    def test_a_derived_knob_counts_with_its_resource_and_request_and_limit_once(self) -> None:
        def cpu(document):
            document["resources"]["cpu"] = [{"request": "8", "limit": "8"},
                                            {"request": "16", "limit": "16"}]
        for change, family in ((_memory("32Gi"), "resources.memory"), (cpu, "resources.cpu")):
            with self.subTest(family=family):
                keys, rows = _matrix(_design("a"), _design("b", [change]))
                # The derived knobs differ in the matrix ...
                self.assertTrue(any(designs_module._RE_KNOB.match(key) and rows[key].differs
                                    for key in keys))
                # ... but only the resource counts, once.
                found = designs_module.differing(keys, rows, (0, 1))
                self.assertEqual(list(found), [family])
                self.assertEqual(found[family], [f"{family}.request", f"{family}.limit"])

    def test_an_overridden_knob_counts(self) -> None:
        def override(document):
            document["systems"][0]["override"] = {"shared_buffers": "8GB"}
        found = self._differing(_design("a"), _design("b", [override]))
        self.assertEqual(list(found), ["systems[PostgreSQL].knobs.shared_buffers"])

    def test_markdown_names_tied_medoids_and_what_they_differ_in(self) -> None:
        designs = [_design("x"), _design("y", [_rounds([1, 4])]), _design("z", [_rounds([1])])]
        keys, rows = _matrix(*designs)
        markdown = designs_module.render(designs, keys, rows, catalog="catalog")
        section = markdown[markdown.index("## Medoid"):]
        self.assertIn("3 designs tie as medoid", section)
        self.assertIn("| workload.rounds | [1, 2, 4] | [1, 4] | [1] |", section)
        self.assertIn("| 1 | x | – | 2 | 1.00 |", section)
        self.assertNotIn("Per model", section)

    def test_markdown_shows_each_models_medoid(self) -> None:
        designs = [_design("a1"), _design("a2", [_rounds([1, 4])]), _design("b1", [_rounds([1, 4])]),
                   _design("b2", [_rounds([1, 4]), _post_load("indexes", True)])]
        for design, model in zip(designs, ["org/A@1", "org/A@1", "org/B@1", "org/B@1"]):
            design.run = designs_module.Run(model=model)
        keys, rows = _matrix(*designs)
        markdown = designs_module.render(designs, keys, rows, catalog="catalog")
        section = markdown[markdown.index("## Medoid"):]
        # a2 and b1 are the same design from two models: the medoids of all four.
        self.assertIn("| 1 | a2 | A | 2 | 0.67 |", section)
        self.assertIn("| 1 | b1 | B | 2 | 0.67 |", section)
        self.assertIn("| A | 2 | a1, a2 | 1 | 1.00 |", section)
        self.assertIn("| B | 2 | b1, b2 | 1 | 1.00 |", section)

    def test_without_statistics_or_with_two_designs_there_is_no_medoid(self) -> None:
        three = [_design("a"), _design("b", [_rounds([1])]), _design("c", [_rounds([2])])]
        keys, rows = _matrix(*three)
        self.assertNotIn("## Medoid", designs_module.render(three, keys, rows, outlier_share=None))
        keys, rows = _matrix(*three[:2])
        self.assertNotIn("## Medoid", designs_module.render(three[:2], keys, rows))

    def test_raw_values_count_as_written(self) -> None:
        designs = [_design("a"), _design("b", [_memory("32Gi")]),
                   _design("c", [_memory("32768Mi")])]
        keys, rows = _matrix(*designs, catalog=None)
        # Without the catalog 32Gi and 32768Mi differ; request and limit still count once.
        self.assertEqual(list(designs_module.differing(keys, rows, (1, 2))), ["resources.memory"])
        markdown = designs_module.render(designs, keys, rows, catalog=None)
        self.assertIn("values as written", markdown[markdown.index("## Medoid"):])

    def test_csv_has_the_distances(self) -> None:
        designs = [_design("a", [_rounds([1, 4])]), _design("typical"),
                   _design("b", [_post_load("statistics", False)])]
        keys, rows = _matrix(*designs)
        with tempfile.TemporaryDirectory() as directory:
            written = designs_module.write_csv(designs, keys, rows, Path(directory), diff_only=True)
            with written[0].open(encoding="utf-8") as handle:
                sums = {row["label"]: row["distance_sum"] for row in csv.DictReader(handle)}
            with written[3].open(encoding="utf-8") as handle:
                distances = list(csv.reader(handle))
        self.assertEqual(sums, {"a": "3", "typical": "2", "b": "3"})
        self.assertEqual(distances, [["label", "a", "typical", "b"], ["a", "0", "1", "2"],
                                     ["typical", "1", "0", "1"], ["b", "2", "1", "0"]])


def _hypothesis(text):
    def change(document):
        document["hypothesis"] = text
    return change


class TextsTest(unittest.TestCase):
    """Free text in full, most typical design first (#1121)."""

    def test_field_text(self) -> None:
        document = {"hypothesis": "PgDuckDB\n  is   faster.", "workload": {"name": "tpch"},
                    "discriminates": ["system", "cpu"], "unset": None}
        self.assertEqual(designs_module.field_text(document, "hypothesis"), "PgDuckDB is faster.")
        self.assertEqual(designs_module.field_text(document, "workload.name"), "tpch")
        self.assertEqual(designs_module.field_text(document, "discriminates"), "[system, cpu]")
        for path in ("unset", "missing", "workload.name.deeper", "hypothesis.x"):
            self.assertIsNone(designs_module.field_text(document, path))

    def test_most_typical_first_grouped_by_model_with_medoids_marked(self) -> None:
        long = "A mechanism, a criterion and rival explanations. " * 5
        designs = [_design("a1", [_rounds([1, 4]), _post_load("indexes", True)]),
                   _design("a2", [_hypothesis(long)]),
                   _design("a3", [_rounds([1, 4])]),
                   _design("b1", [_rounds([1])])]
        designs[3].document.pop("hypothesis")
        for design, model in zip(designs, ["org/A@1", "org/A@1", "org/A@1", "org/B@1"]):
            design.run = designs_module.Run(model=model)
        keys, rows = _matrix(*designs)
        markdown = designs_module.render(designs, keys, rows, outlier_share=None,
                                         texts=["hypothesis"])
        section = markdown[markdown.index("## hypothesis"):]
        # Within model A: a3 (3 differences) and a2 (4), then a1 (5); a3 is the medoid of all
        # four and of A.
        order = [section.index(f"**{label}**") for label in ("a3", "a2", "a1")]
        self.assertEqual(order, sorted(order))
        self.assertLess(section.index("### A"), section.index("### B"))
        self.assertIn("**a3**: 3 differences (medoid, medoid of A)", section)
        self.assertIn(" ".join(long.split()), section)  # never cut
        self.assertIn("**b1**: 4 differences\n\n–\n", section)  # no hypothesis, one design of B

    def test_one_model_is_not_grouped(self) -> None:
        designs = [_design("a"), _design("b", [_rounds([1])])]
        keys, rows = _matrix(*designs)
        markdown = designs_module.render(designs, keys, rows, texts=["title"])
        section = markdown[markdown.index("## title"):]
        self.assertNotIn("###", section)
        self.assertNotIn("(medoid", section)  # fewer than three designs
        self.assertIn("**a**: 1 differences\n\nPgDuckDB vs PostgreSQL\n", section)

    def test_csv_has_title_and_hypothesis(self) -> None:
        designs = [_design("a", [_hypothesis("One\n  line.")]), _design("b")]
        designs[1].document.pop("title")
        keys, rows = _matrix(*designs)
        with tempfile.TemporaryDirectory() as directory:
            written = designs_module.write_csv(designs, keys, rows, Path(directory))
            with written[0].open(encoding="utf-8") as handle:
                found = [(row["title"], row["hypothesis"]) for row in csv.DictReader(handle)]
        self.assertEqual(found, [("PgDuckDB vs PostgreSQL", "One line."),
                                 ("", "PgDuckDB is faster.")])


if __name__ == "__main__":
    unittest.main()
