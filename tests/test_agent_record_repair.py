"""Tests for structured tool arguments that arrive as text (#1112).

Models and server parsers deliver nested arguments as strings in several
shapes; every case here is taken from interpretation trajectories. The decoding
follows only the tool's JSON schema types, never a field name.

Authors: Patrick K. Erdelt
Copyright (C) 2026 Patrick K. Erdelt
SPDX-License-Identifier: AGPL-3.0-or-later
See LICENSE for details.
"""
from __future__ import annotations

import unittest

from agent.harness import tools
from agent.harness.model_client import restore_structured

#: A schema of the shapes a tool may declare, with names that mean nothing.
_SCHEMA = {
    "type": "object",
    "properties": {
        "rows": {"type": "array", "items": {
            "type": "object", "properties": {"tags": {"type": "array"}}}},
        "box": {"type": "object", "properties": {
            "word": {"type": "string"}, "paths": {"type": "array"}}},
        "either": {"type": ["array", "string"]},
        "maybe": {"type": ["object", "null"]},
        "text": {"type": "string"},
    },
}


class RestoreStructuredTest(unittest.TestCase):

    def _restore(self, **arguments):
        """Return the decoded arguments and the decoded paths."""
        restored, paths, _ = restore_structured(arguments, _SCHEMA)
        return restored, paths

    def test_json_text_is_decoded_where_the_schema_wants_structure(self) -> None:
        arguments, restored = self._restore(rows='[{"a": 1}]', box='{"word": "w"}')
        self.assertEqual(arguments, {"rows": [{"a": 1}], "box": {"word": "w"}})
        self.assertEqual(restored, ["rows", "box"])

    def test_trailing_text_after_the_value_is_ignored(self) -> None:
        arguments, restored = self._restore(box='{"word": "w", "paths": ["p"]},')
        self.assertEqual(arguments["box"], {"word": "w", "paths": ["p"]})
        self.assertEqual(restored, ["box"])

    def test_array_items_without_brackets_are_wrapped(self) -> None:
        arguments, _ = self._restore(rows='{"a": 1}, {"a": 2}')
        self.assertEqual(arguments["rows"], [{"a": 1}, {"a": 2}])
        # A single object where an array belongs becomes its only item.
        self.assertEqual(self._restore(rows='{"a": 1}')[0]["rows"], [{"a": 1}])

    def test_a_leftover_parameter_tag_around_the_value_is_stripped(self) -> None:
        arguments, restored = self._restore(rows='<atem:parameter name="items">[{"a": 1}]')
        self.assertEqual((arguments["rows"], restored), ([{"a": 1}], ["rows"]))
        closed = '<parameter name="items">[{"a": 1}]</parameter>'
        self.assertEqual(self._restore(rows=closed)[0]["rows"], [{"a": 1}])
        self.assertEqual(self._restore(rows='<atem:parameter name="items">[]')[0]["rows"], [])

    def test_parameter_tags_become_the_keys_of_an_object(self) -> None:
        # What arrived when the server parsed only the outer level: the object's
        # keys as tags, values as text, the rest of the object lost.
        arguments, restored = self._restore(box='<parameter name="word">supported')
        self.assertEqual((arguments["box"], restored), ({"word": "supported"}, ["box"]))
        both = ('<parameter name="word">w</parameter>\n'
                '<parameter name="paths">["a", "b"]</parameter>')
        arguments, restored = self._restore(box=both)
        # A value inside is decoded again by its own schema.
        self.assertEqual(arguments["box"], {"word": "w", "paths": ["a", "b"]})
        self.assertEqual(restored, ["box", "box.paths"])

    def test_nested_text_is_decoded_by_the_nested_schema(self) -> None:
        arguments, restored = self._restore(rows=[{"tags": '["x"]'}], box={"paths": '["p"]'})
        self.assertEqual(arguments, {"rows": [{"tags": ["x"]}], "box": {"paths": ["p"]}})
        self.assertEqual(restored, ["rows[0].tags", "box.paths"])

    def test_what_the_schema_allows_as_text_or_cannot_decode_is_left_alone(self) -> None:
        arguments = {"text": '["looks", "like", "json"]', "either": '["x"]',
                     "rows": "three rows", "box": "", "extra": '{"a": 1}',
                     "maybe": '["wrong", "type"]'}
        restored_arguments, restored, undecoded = restore_structured(dict(arguments), _SCHEMA)
        self.assertEqual((restored_arguments, restored), (arguments, []))
        # Text that would not decode is named with the reason; an empty string is not.
        self.assertEqual([entry.split(":")[0] for entry in undecoded], ["rows", "maybe"])
        self.assertIn("not valid JSON", undecoded[0])
        self.assertIn("another type", undecoded[1])
        # A union that allows an object decodes one.
        self.assertEqual(self._restore(maybe='{"a": 1}')[0]["maybe"], {"a": 1})

    def test_text_beside_a_tag_is_not_taken_for_an_object(self) -> None:
        arguments, restored = self._restore(box='see <parameter name="word">w')
        self.assertEqual((arguments["box"], restored), ('see <parameter name="word">w', []))

    def test_a_record_from_a_trajectory_is_restored_by_the_tool_schema(self) -> None:
        """Muse-Glimmer sent three lists wrapped in tags; Ornith sent validity as tags."""
        parameters = tools._RECORD_INTERPRETATION["function"]["parameters"]
        sent = {
            "hypothesis_verdict": {"status": "refuted", "conclusion": "c",
                                   "evidence_paths": ["report/index.md"]},
            "questions": '<atem:parameter name="items">[{"question": "q", "status": "settled"}]',
            "claims": '{"id": "c1", "question": 0}, {"id": "c2", "question": 0}',
            "validity": '<parameter name="scope">8 failed checks',
            "disputes": '<atem:parameter name="items">[]',
        }
        arguments, restored, undecoded = restore_structured(sent, parameters)
        self.assertEqual(arguments["questions"], [{"question": "q", "status": "settled"}])
        self.assertEqual([claim["id"] for claim in arguments["claims"]], ["c1", "c2"])
        self.assertEqual(arguments["validity"], {"scope": "8 failed checks"})
        self.assertEqual(arguments["disputes"], [])
        self.assertEqual(sorted(restored), ["claims", "disputes", "questions", "validity"])
        self.assertEqual(undecoded, [])

    def test_an_array_cut_off_before_its_bracket_is_closed(self) -> None:
        """Ornith's questions ended after the last object, without the bracket."""
        arguments, restored = self._restore(rows='[{"a": 1}, {"a": 2}')
        self.assertEqual((arguments["rows"], restored), ([{"a": 1}, {"a": 2}], ["rows"]))

    def test_an_array_inside_an_object_of_one_key_is_unwrapped(self) -> None:
        """Muse sent disputes as {"items": []}."""
        arguments, restored = self._restore(rows={"items": [{"a": 1}]})
        self.assertEqual((arguments["rows"], restored), ([{"a": 1}], ["rows"]))
        # Where an object is allowed, or with more keys, it stays as sent.
        self.assertEqual(self._restore(maybe={"items": []})[0]["maybe"], {"items": []})
        self.assertEqual(self._restore(rows={"a": [], "b": []})[0]["rows"], {"a": [], "b": []})

    def test_invalid_json_is_named_with_where_it_breaks(self) -> None:
        """GLM wrote a value as 0/3 inside otherwise valid JSON."""
        _, restored, undecoded = restore_structured(
            {"rows": '[{"a": 0/3}]'}, _SCHEMA)
        self.assertEqual(restored, [])
        self.assertEqual(len(undecoded), 1)
        self.assertRegex(undecoded[0], r"^rows: text that is not valid JSON \(.+ at character \d+\)$")


if __name__ == "__main__":
    unittest.main()
