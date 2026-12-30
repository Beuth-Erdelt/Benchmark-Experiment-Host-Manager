"""
The content model of the summary: a tree of :class:`Section` objects.

The summary of an experiment is built once as sections; every output format
(stdout, the Markdown report) renders the same sections. :func:`render_stdout`
is the stdout format.

Names no benchmark and no DBMS: the content comes from the benchmarks' hooks.

Authors: Patrick K. Erdelt
Copyright (C) 2020 Patrick K. Erdelt
SPDX-License-Identifier: AGPL-3.0-or-later
See LICENSE for details.
"""
from dataclasses import dataclass, field

import pandas as pd
from typing import Any

__all__ = ["APPLICATION_METRICS_KEY", "MONITORING_KEY_PREFIX", "Section", "render_stdout", "text_section"]

#: :attr:`Section.key` of the CPU/RAM table of a monitoring component is this prefix plus the component.
MONITORING_KEY_PREFIX = "monitoring:"
#: :attr:`Section.key` of the ``Application Metrics`` section.
APPLICATION_METRICS_KEY = "application-metrics"


@dataclass
class Section:
    """
    A titled block of summary content, shared by the stdout renderer
    (:func:`render_stdout`) and the Markdown report writer
    (:mod:`bexhoma.export.report`).

    Hooks that used to ``print()`` their content directly now build and
    return a tree of :class:`Section` objects instead, so the two renderers
    can format the same underlying data independently (see
    ``bexhoma/experiments/README.md`` §9 for the full rationale).

    :param heading: Section title, without the leading ``#`` characters.
    :param level: Markdown heading depth (``3`` = ``###``, ``4`` = ``####``).
    :param blank_after_heading: Whether an extra blank line follows the
        heading before its content, matching the exact spacing of the
        ``print()`` call this section replaces.
    :param dataframe: Tabular content, rendered via ``.to_markdown()`` when set.
    :param index: Forwarded to ``.to_markdown(index=...)``.
    :param floatfmt: Forwarded to ``.to_markdown(floatfmt=...)``; ``None``
        omits the argument entirely (matches call sites that never set it).
    :param skip_if_empty: When ``True``, an empty ``dataframe`` is not
        rendered at all (the heading still is) — matches call sites that
        guard their ``print(df.to_markdown(...))`` with ``if not df.empty``.
    :param lines: Freeform bullet/text lines, rendered when there is no
        tabular content (or in addition to it, after the table).
    :param children: Nested subsections, rendered after this section's own
        content.
    :param link_connections: Hint to the Markdown report writer that
        ``dataframe``'s index holds connection names, which should be
        rewritten into links to ``connections.md`` before rendering. Ignored
        by :func:`render_stdout`.
    :param key: Stable name of the section for a consumer that needs one
        particular section of a list, independent of its heading (e.g.
        ``monitoring:<component>`` for the CPU/RAM table of a monitoring
        component, which the report reuses). Ignored by :func:`render_stdout`.
    """
    heading: str
    level: int = 3
    blank_after_heading: bool = True
    dataframe: pd.DataFrame | None = None
    index: bool = True
    floatfmt: str | tuple[str, ...] | None = ".2f"
    skip_if_empty: bool = False
    lines: list[str] | None = None
    children: list["Section"] = field(default_factory=list)
    link_connections: bool = False
    key: str | None = None


def text_section(heading: str, lines: list[str], level: int = 3) -> Section:
    """
    A section of text lines right below its heading, as the summary prints
    a heading followed by bullet points.

    :param heading: Section title, without the leading ``#`` characters.
    :param lines: Lines printed after the heading, one ``print()`` each.
    :param level: Markdown heading depth.
    :return: The section.
    :rtype: Section
    """
    return Section(heading=heading, level=level, blank_after_heading=False, lines=lines)


def _render_section_stdout(section: Section) -> None:
    """
    Print one :class:`Section` and its children, reproducing the exact
    ``print()`` sequence the pre-refactor hooks used to emit inline.

    :param section: Section to print.
    """
    heading_line = "\n" + "#" * section.level + " " + section.heading
    if section.blank_after_heading:
        heading_line += "\n"
    print(heading_line)
    if section.dataframe is not None and not (section.skip_if_empty and section.dataframe.empty):
        kwargs: dict[str, Any] = {"index": section.index}
        if section.floatfmt is not None:
            kwargs["floatfmt"] = section.floatfmt
        print(section.dataframe.to_markdown(**kwargs))
    if section.lines:
        for line in section.lines:
            print(line)
    for child in section.children:
        _render_section_stdout(child)


def render_stdout(document: list[Section]) -> None:
    """
    Print a list of top-level :class:`Section` objects to stdout.

    :param document: Top-level sections in display order.
    """
    for section in document:
        _render_section_stdout(section)
