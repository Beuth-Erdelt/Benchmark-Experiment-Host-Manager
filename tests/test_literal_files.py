"""
bexhoma.literal_files: configs of a result folder are JSON or a Python literal, read once per version, written as JSON.

Authors: Patrick K. Erdelt
Copyright (C) 2026 Patrick K. Erdelt
SPDX-License-Identifier: AGPL-3.0-or-later
See LICENSE for details.
"""
import json
import os
import tempfile
import unittest
from unittest import mock

from bexhoma import literal_files


class ReadLiteralFileTest(unittest.TestCase):
    def setUp(self):
        literal_files.clear_cache()
        self.folder = tempfile.TemporaryDirectory()
        self.path = os.path.join(self.folder.name, "connections.config")
        self._write("[{'name': 'a', 'monitoring': {}}]")

    def tearDown(self):
        literal_files.clear_cache()
        self.folder.cleanup()

    def _write(self, text, mtime_ns=None):
        with open(self.path, "w", encoding="utf-8") as file:
            file.write(text)
        if mtime_ns is not None:
            os.utime(self.path, ns=(mtime_ns, mtime_ns))

    def test_parses_once_while_the_file_is_unchanged(self):
        with mock.patch.object(literal_files, "parse_config", wraps=literal_files.parse_config) as parse:
            first = literal_files.read_literal_file(self.path)
            second = literal_files.read_literal_file(self.path)
        self.assertEqual(parse.call_count, 1)
        self.assertEqual(first, second)

    def test_every_caller_gets_its_own_copy(self):
        first = literal_files.read_literal_file(self.path)
        first[0]['name'] = 'changed'
        first.append({})
        self.assertEqual(literal_files.read_literal_file(self.path), [{'name': 'a', 'monitoring': {}}])

    def test_a_file_written_again_is_parsed_again(self):
        self._write("[{'name': 'a'}]", mtime_ns=1_000_000_000)
        self.assertEqual(literal_files.read_literal_file(self.path), [{'name': 'a'}])
        self._write("[{'name': 'b'}]", mtime_ns=2_000_000_000)
        self.assertEqual(literal_files.read_literal_file(self.path), [{'name': 'b'}])

    def test_errors_are_those_of_reading_and_parsing(self):
        with self.assertRaises(OSError):
            literal_files.read_literal_file(os.path.join(self.folder.name, "missing.config"))
        self._write("[{'name': ")
        with self.assertRaises(SyntaxError):
            literal_files.read_literal_file(self.path)
        self._write("[open('x')]")
        with self.assertRaises(ValueError):
            literal_files.read_literal_file(self.path)

    def test_the_cache_is_bounded(self):
        with mock.patch.object(literal_files, "CACHE_SIZE", 2):
            for index in range(3):
                path = os.path.join(self.folder.name, f"{index}.config")
                with open(path, "w", encoding="utf-8") as file:
                    file.write(str(index))
                self.assertEqual(literal_files.read_literal_file(path), index)
            self.assertEqual(len(literal_files._cache), 2)


class ConfigFileTest(unittest.TestCase):
    def setUp(self):
        literal_files.clear_cache()
        self.folder = tempfile.TemporaryDirectory()
        self.path = os.path.join(self.folder.name, "connections.config")

    def tearDown(self):
        literal_files.clear_cache()
        self.folder.cleanup()

    def test_written_as_json_and_read_back(self):
        config = [{'name': 'a', 'active': True, 'timeout': None, 'jar': ('x.jar',)}]
        literal_files.write_config_file(self.path, config)
        with open(self.path, encoding="utf-8") as file:
            written = json.load(file)
        # tuples become lists
        self.assertEqual(written, [{'name': 'a', 'active': True, 'timeout': None, 'jar': ['x.jar']}])
        self.assertEqual(literal_files.read_config_file(self.path), written)
        self.assertEqual(literal_files.read_literal_file(self.path), written)
        self.assertFalse(os.path.exists(self.path + '.tmp'))

    def test_a_python_literal_of_an_older_result_folder_is_read(self):
        with open(self.path, "w", encoding="utf-8") as file:
            file.write("[{'name': 'a', 'active': True, 'timeout': None}]")
        expected = [{'name': 'a', 'active': True, 'timeout': None}]
        self.assertEqual(literal_files.read_config_file(self.path), expected)
        self.assertEqual(literal_files.read_literal_file(self.path), expected)


if __name__ == "__main__":
    unittest.main()
