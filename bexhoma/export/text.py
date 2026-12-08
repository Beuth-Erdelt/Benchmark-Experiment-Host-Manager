"""
The summary as Markdown text on stdout: :class:`TextExporter`.

Always written: it is the log of the run, which ``logs_tests/*_summary.md``
and ``demo-runs.py`` are cut from. Describes the complete result folder.

Authors: Patrick K. Erdelt
Copyright (C) 2026 Patrick K. Erdelt
SPDX-License-Identifier: AGPL-3.0-or-later
See LICENSE for details.
"""
from __future__ import annotations

from typing import TYPE_CHECKING

from bexhoma.export.base import Exporter
from bexhoma.export.sections import render_stdout

if TYPE_CHECKING:
    from bexhoma.export.summary import Summary

__all__ = ["TextExporter"]


class TextExporter(Exporter):
    """Print every section of the summary; the ``### Tests`` list follows at the end of the summary."""

    def export(self, summary: Summary, experiment) -> None:
        """
        Print the sections of the summary, in the order of :attr:`Summary.text`.

        :param summary: The summary, built and tested.
        :param experiment: The experiment the summary belongs to (unused).
        """
        render_stdout(summary.text)
