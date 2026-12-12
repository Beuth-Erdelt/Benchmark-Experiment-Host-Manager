"""
The output formats of the summary: :class:`Exporter`.

An exporter reads a built and tested :class:`~bexhoma.export.summary.Summary`
and writes it in one format. The text on stdout is always written; the
others are chosen by name (:data:`EXPORTER_NAMES`, ``-ex/--export``).

Kept free of heavy imports, so the command line can check the names while
it is parsed, not hours later when the summary is written.

Authors: Patrick K. Erdelt
Copyright (C) 2026 Patrick K. Erdelt
SPDX-License-Identifier: AGPL-3.0-or-later
See LICENSE for details.
"""
from __future__ import annotations

from abc import ABC, abstractmethod
from typing import TYPE_CHECKING, ClassVar

if TYPE_CHECKING:
    from bexhoma.export.summary import Summary

__all__ = ["EXPORTER_NAMES", "Exporter", "parse_export_names"]

#: Names of the exporters that can be chosen, in the order they are written: the
#: crate comes last, so that it lists the files of the report.
EXPORTER_NAMES: tuple[str, ...] = ("report", "rocrate")


class Exporter(ABC):
    """
    One output format of the summary.

    :cvar name: Name to choose it by (``-ex``); empty for the text, which is always written.
    :cvar needs_clean_folder: Whether it describes the result folder after the
        cleanup (:func:`~bexhoma.export.cleanup.clean_result_folder`), which
        then runs once before the first such exporter.
    """
    name: ClassVar[str] = ""
    needs_clean_folder: ClassVar[bool] = False

    @abstractmethod
    def export(self, summary: Summary, experiment) -> None:
        """
        Write the summary in this format.

        :param summary: The summary, built and tested.
        :param experiment: The experiment the summary belongs to.
        """
        raise NotImplementedError


def parse_export_names(value: str) -> list[str]:
    """
    The exporter names of a comma-separated list, as ``-ex/--export`` takes it.

    :param value: E.g. ``"report"``; blanks around the names are ignored.
    :return: The names, without repeats, in the order given.
    :rtype: list[str]
    :raises ValueError: For a name that is not in :data:`EXPORTER_NAMES`.
    """
    names: list[str] = []
    for name in (part.strip() for part in value.split(",")):
        if not name or name in names:
            continue
        if name not in EXPORTER_NAMES:
            raise ValueError(f"unknown export {name!r}, known: {', '.join(EXPORTER_NAMES)}")
        names.append(name)
    return names
