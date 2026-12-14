"""
The summary runs in four steps: build, test, clean, export (#1041, E3).

:func:`bexhoma.export.summary.summarize` writes the text first, cleans the
result folder once and only when a chosen exporter needs it, then runs the
chosen exporters and ends with the tests. ``-ex/--export`` chooses the
exporters by name and refuses an unknown name while the arguments are parsed;
``-rp`` is its short form for the report.

Authors: Patrick K. Erdelt
Copyright (C) 2026 Patrick K. Erdelt
SPDX-License-Identifier: AGPL-3.0-or-later
See LICENSE for details.
"""
import argparse
import contextlib
import io
import unittest
from unittest import mock

from bexhoma.cli_args import export_names, make_base_parser
from bexhoma.export import base, summary as summary_module
from bexhoma.export.base import EXPORTER_NAMES, Exporter, parse_export_names
from bexhoma.export.report import ReportExporter
from bexhoma.export.sections import Section
from bexhoma.export.summary import Summary, exporters, summarize

__all__ = []


class ParseExportNamesTest(unittest.TestCase):

    def test_comma_separated_without_repeats(self) -> None:
        self.assertEqual(parse_export_names(' report , report,'), ['report'])
        self.assertEqual(parse_export_names(''), [])

    def test_unknown_name_is_refused(self) -> None:
        with self.assertRaisesRegex(ValueError, "unknown export 'pdf', known: report"):
            parse_export_names('report,pdf')

    def test_every_name_has_an_exporter(self) -> None:
        self.assertEqual([exporter.name for exporter in exporters(list(EXPORTER_NAMES))], list(EXPORTER_NAMES))
        self.assertIsInstance(exporters(['report'])[0], ReportExporter)
        self.assertEqual(exporters([]), [])


class CommandLineTest(unittest.TestCase):

    def test_run_parser_takes_export(self) -> None:
        args = make_base_parser().parse_args(['-ex', 'report'])
        self.assertEqual(args.export, ['report'])
        self.assertFalse(args.write_report)
        self.assertEqual(make_base_parser().parse_args([]).export, [])

    def test_unknown_export_stops_while_parsing(self) -> None:
        with self.assertRaises(argparse.ArgumentTypeError):
            export_names('rocrate-v9')
        with contextlib.redirect_stderr(io.StringIO()) as error, self.assertRaises(SystemExit):
            make_base_parser().parse_args(['-ex', 'pdf'])
        self.assertIn("unknown export 'pdf'", error.getvalue())


class _Exporter(Exporter):
    """Records when it runs."""

    def __init__(self, log: list, name: str, needs_clean_folder: bool) -> None:
        self.log = log
        self.label = name
        self.needs_clean_folder = needs_clean_folder

    def export(self, summary, experiment) -> None:
        self.log.append(f'export {self.label}')


class _Benchmark:
    """Builds a summary of one section and records one test."""

    evaluator = object()

    def __init__(self, log: list) -> None:
        self.log = log

    def build_summary(self, experiment) -> Summary:
        self.log.append('build')
        return Summary(benchmark=self, header=[Section(heading='Show Summary', level=2, blank_after_heading=False)])

    def record_summary_tests(self, experiment, summary: Summary) -> None:
        self.log.append('test')
        summary.tests = [(True, 'a test')]


class SummarizeTest(unittest.TestCase):

    def run_summarize(self, chosen_needs_clean: list) -> list:
        log = []
        experiment = mock.Mock()
        experiment._print_test_summary.side_effect = lambda: log.append('tests')
        chosen = [_Exporter(log, f'e{i}', needs) for i, needs in enumerate(chosen_needs_clean)]
        output = io.StringIO()
        with mock.patch('bexhoma.export.cleanup.clean_result_folder', side_effect=lambda *a: log.append('clean')), \
                contextlib.redirect_stdout(output):
            summarize(experiment, _Benchmark(log), chosen)
        if '## Show Summary' in output.getvalue():
            log.insert(log.index('test') + 1, 'text')
        return log

    def test_text_only_never_cleans(self) -> None:
        self.assertEqual(self.run_summarize([]), ['build', 'test', 'text', 'tests'])

    def test_clean_once_before_the_exporters_that_need_it(self) -> None:
        self.assertEqual(self.run_summarize([False, True, True]),
                         ['build', 'test', 'text', 'clean', 'export e0', 'export e1', 'export e2', 'tests'])

    def test_no_clean_when_no_exporter_needs_it(self) -> None:
        self.assertEqual(self.run_summarize([False]), ['build', 'test', 'text', 'export e0', 'tests'])


class LayeringTest(unittest.TestCase):
    """The names of the exporters are kept where the command line can read them cheaply."""

    def test_base_imports_no_heavy_module(self) -> None:
        self.assertNotIn('pandas', vars(base))
        self.assertTrue(hasattr(summary_module, 'summarize'))


if __name__ == '__main__':
    unittest.main()
