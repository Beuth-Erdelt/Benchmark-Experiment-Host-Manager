"""Check the values an interpretation quotes against the report tables they come from.

An observation is one cell of a report table, named the way a reader would
name it: the page and heading of the table (``source``), the column
(``metric``), the row (``condition``, columns and their values) and the value
read there. The harness looks the cell up and refuses an observation whose
value is not what the report shows, so every observation that reaches the
record is one a reader finds in the report. Interpretations of the same result
can then be compared value by value instead of sentence by sentence.

Two interpretations may pick the same row by different columns, so the
harness also names the row it matched by one column that tells the rows of
that table apart (``phase`` where the table has it): the key on which
observations of several interpretations line up.

A table that names its phases in a ``phase`` column also offers the setup of
each phase from the page's Phase Factors table, so a row can be picked by the
factor the experiment varied (``host_limits_cpu: 4``) rather than by a phase
name the reader would have to decode. Such a row can also be picked by the
factor's own name (``cpu: 4``, ``system: PgDuckDB``), the name the claims use:
the harness decodes each phase's levels as the assessor does and matches them.

An experiment that repeats its phases (``experiment_run``) has one row per
repetition, and the comparison assessment reports the mean over them. A
condition that picks exactly the repetitions of one phase -- the same
configuration and client, every one of its runs -- with the value of their
mean is an observation too: the harness computes the mean from the cells and
names the row ``phase: <configuration>-*-<client>`` with ``aggregate: mean``.
A ``phase`` condition may name that group the same way.

Authors: Patrick K. Erdelt
Copyright (C) 2026 Patrick K. Erdelt
SPDX-License-Identifier: AGPL-3.0-or-later
See LICENSE for details.
"""
from __future__ import annotations

import fnmatch
import math
import re
from collections.abc import Callable
from decimal import Decimal, InvalidOperation
from typing import Any

from agent.harness import tools

__all__ = ["MAX_OBSERVATIONS", "phase_concurrency", "split_source", "unit_of", "verify"]

#: Most observations one record may carry. They back the verdict's numbers; a
#: record that copies whole tables compares worse, not better.
MAX_OBSERVATIONS = 24

_PHASE_FACTORS = "Phase Factors"
#: Per-phase tables that give each phase's concurrency, in the order tried.
_PER_PHASE = ("Per Phase", "Per Phase (Complete Phases Only)")
#: A unit at the end of a column name: ``Throughput (requests/second)``,
#: ``Geo Times [s]``, ``[OVERALL].Throughput(ops/sec)``.
_UNIT = re.compile(r"[(\[]([^()\[\]]+)[)\]]\s*$")


def split_source(source: str) -> tuple[str, str] | None:
    """Split ``<file>#<heading>`` into its path and heading.

    :param source: The source as the model wrote it.
    :return: ``(path, heading)``, or ``None`` when either part is empty.
    """
    path, separator, heading = source.partition("#")
    heading = heading.lstrip("#").strip()
    if not separator or not path.strip() or not heading:
        return None
    return path.strip(), heading


def unit_of(metric: str) -> str | None:
    """Return the unit a column name ends with, or ``None`` when it names none.

    :param metric: A report column name.
    """
    match = _UNIT.search(metric)
    return match.group(1).strip() if match else None


def _plain(value: str) -> str:
    """Return a table cell without Markdown link or emphasis markup."""
    return tools._plain_markdown_cell(value).strip("*` ")


def _number(value: Any) -> float | None:
    """Return a cell or condition value as a finite number, or ``None``."""
    if isinstance(value, bool):
        return None
    try:
        number = float(str(value).replace(",", "").strip())
    except ValueError:
        return None
    return number if math.isfinite(number) else None


def _same(cell: str, wanted: Any) -> bool:
    """Report whether a cell holds a condition value: numerically, else as text."""
    cell_number, wanted_number = _number(cell), _number(wanted)
    if cell_number is not None and wanted_number is not None:
        return cell_number == wanted_number
    return cell.casefold() == str(wanted).strip().casefold()


def _same_level(level: Any, wanted: Any, factor: str) -> bool:
    """Report whether a condition value names one factor level of a phase.

    CPU and memory compare as quantities (``64Gi`` is ``64``), anything else
    as a name, ignoring case and punctuation (``pg_duckdb`` is ``PgDuckDB``).
    """
    if level is None:
        return False
    if factor in ("cpu", "memory"):
        quantity = tools._numeric_quantity(wanted, factor)
        return quantity is not None and _number(level) is not None \
            and math.isclose(quantity, float(level), rel_tol=1e-9)
    if _number(level) is not None and _number(wanted) is not None:
        return _number(level) == _number(wanted)
    def key(text: Any) -> str:
        return re.sub(r"[^0-9a-z]", "", str(text).casefold())
    return key(level) == key(wanted)


def _decimals(text: str) -> int:
    """Return how many decimal places a number is written with."""
    try:
        exponent = Decimal(text.replace(",", "").strip()).as_tuple().exponent
    except InvalidOperation:
        return 0
    return max(0, -exponent) if isinstance(exponent, int) else 0


def _value_matches(cell: str, value: float) -> bool:
    """Report whether a quoted value is the cell, as shown or rounded further.

    The report rounds what it shows; a quote may round it once more. Either
    rounding may move the value by half a unit of its last place.
    """
    shown = _number(cell)
    if shown is None:
        return False
    tolerance = 0.5 * 10 ** -_decimals(cell) + 0.5 * 10 ** -_decimals(repr(value))
    return abs(shown - value) <= tolerance * (1 + 1e-9)


#: Most headings a refusal names, so a long page does not flood the reply.
_MAX_NAMED_HEADINGS = 12


def _tabled_headings_hint(text: str, heading: str) -> str:
    """Name the headings of this page that hold a table, for a refusal.

    Read off the page itself, so it names whatever tables a report has. Those
    whose title contains the cited heading come first and alone, since a model
    citing ``Per Phase`` most likely meant one of them.

    :return: ``"; ..."`` to append to the refusal, or empty when the page has none.
    """
    titles = [match.group(2).strip() for match in re.finditer(r"^(#+)\s+(.+?)\s*$", text, re.M)]
    tabled = list(dict.fromkeys(
        title for title in titles
        if title != heading and tools._markdown_table(text, title) is not None))
    near = [title for title in tabled if heading.strip().casefold() in title.casefold()]
    named = (near or tabled)[:_MAX_NAMED_HEADINGS]
    if not named:
        return ""
    return ("; headings " + ("that hold a table and contain it" if near
                             else "that hold a table on this page")
            + ": " + ", ".join(f"'{title}'" for title in named))


def _rows(text: str, heading: str) -> tuple[list[str], list[str], list[dict[str, str]]] | None:
    """Return a table's columns and rows, each row joined with its phase's factors.

    :param text: The report page.
    :param heading: The table's heading, at any level.
    :return: Column names (the table's own, then the factor columns it gains),
        the table's own column names, and rows; ``None`` when no table sits
        under exactly one such heading.
    """
    table = tools._markdown_table(text, heading)
    if table is None:
        return None
    headers, cells = table
    rows = [{header: _plain(cell) for header, cell in zip(headers, row)} for row in cells]
    if "phase" not in headers or heading.casefold() == _PHASE_FACTORS.casefold():
        return headers, headers, rows
    factors = tools._markdown_table(text, _PHASE_FACTORS)
    if factors is None or not factors[0] or factors[0][0] != "phase":
        return headers, headers, rows
    factor_headers = [header for header in factors[0] if header not in headers]
    by_phase = {
        _plain(row[0]): {header: _plain(cell) for header, cell in zip(factors[0], row)}
        for row in factors[1]
    }
    for row in rows:
        setup = by_phase.get(row["phase"], {})
        row.update({header: setup.get(header, "") for header in factor_headers})
    return headers + factor_headers, headers, rows


def _repetition_of(phase: str) -> tuple[str, str, str] | None:
    """Split ``<configuration>-<experiment_run>-<client>`` into its parts, or ``None``."""
    parts = phase.rsplit("-", 2)
    if len(parts) != 3 or not parts[1].isdigit() or not parts[2].isdigit():
        return None
    return parts[0], parts[1], parts[2]


def _repetitions(rows: list[dict[str, str]], phase: str) -> list[dict[str, str]]:
    """Return the rows of every repetition of a phase: same configuration and client."""
    own = _repetition_of(phase)
    if own is None:
        return []
    return [row for row in rows
            if (other := _repetition_of(row.get("phase", ""))) is not None
            and (other[0], other[2]) == (own[0], own[2])]


def _group_name(phase: str) -> str:
    """Name the repetitions of a phase together: ``<configuration>-*-<client>``."""
    configuration, _, client = _repetition_of(phase)  # type: ignore[misc]
    return f"{configuration}-*-{client}"


def _mean_of(cells: list[str]) -> float | None:
    """Return the mean of numeric cells, or ``None`` when one is not a number."""
    numbers = [_number(cell) for cell in cells]
    if not numbers or any(number is None for number in numbers):
        return None
    return sum(numbers) / len(numbers)  # type: ignore[arg-type]


def _repetition_hint(rows: list[dict[str, str]], row: dict[str, str], metric: str,
                     value: float) -> str:
    """Say where a value that is not in the matched row comes from, among its repetitions.

    :return: ``; <value> is the mean ...`` or ``; <value> is in <phase> ...``, or
        an empty string when it is neither.
    """
    group = _repetitions(rows, row.get("phase", ""))
    if len(group) < 2:
        return ""
    cells = [other[metric] for other in group]
    if _mean_matches(cells, value) is not None:
        return (f"; {value} is the mean of the {len(group)} repetitions of "
                f"{_group_name(row['phase'])}: to quote it, pick them all "
                f"(phase: {_group_name(row['phase'])}, no experiment_run)")
    for other in group:
        if other is not row and _value_matches(other[metric], value):
            run = _repetition_of(other["phase"])[1]  # type: ignore[index]
            return f"; {value} is in {other['phase']}, experiment_run {run}"
    return ""


def _mean_matches(cells: list[str], value: float) -> float | None:
    """Return the mean of the cells when the quoted value is that mean, else ``None``.

    Each cell is rounded as shown, so their mean may be off by half a unit of
    the cells' last place; the quote may round it once more.
    """
    mean = _mean_of(cells)
    if len(cells) < 2 or mean is None:
        return None
    tolerance = 0.5 * 10 ** -max(_decimals(cell) for cell in cells) \
        + 0.5 * 10 ** -_decimals(repr(value))
    return mean if abs(mean - value) <= tolerance * (1 + 1e-9) else None


def _is_repetition_group(matching: list[dict[str, str]], rows: list[dict[str, str]]) -> bool:
    """Report whether the rows are exactly all repetitions of one phase, more than one."""
    if len(matching) < 2 or any(_repetition_of(row.get("phase", "")) is None
                                for row in matching):
        return False
    group = _repetitions(rows, matching[0]["phase"])
    return len(group) == len(matching) and all(any(row is other for other in group)
                                               for row in matching)


def _identity(own: list[str], rows: list[dict[str, str]], row: dict[str, str],
              metric: str) -> dict[str, str]:
    """Name a row by the first column whose values tell the table's rows apart.

    ``phase`` comes first, then the table's own columns left to right. A table
    where no single column does uses all its own columns but the metric.
    """
    for column in ("phase", *own):
        if column in own and column != metric and row[column]:
            values = [other[column] for other in rows]
            if len(set(values)) == len(values):
                return {column: row[column]}
    return {column: row[column] for column in own if column != metric}


def _phases(text: str) -> list[str]:
    """Return the phases a page names in its Phase Factors or per-phase table."""
    for heading in (_PHASE_FACTORS, *_PER_PHASE):
        table = tools._markdown_table(text, heading)
        if table is not None and "phase" in table[0]:
            position = table[0].index("phase")
            return [_plain(row[position]) for row in table[1]]
    return []


def _phase_of_column(column: str, phases: list[str]) -> str | None:
    """Return the phase a column of a transposed table belongs to, if any.

    A table with one column per connection (``<phase>-<benchmark_run>-<pod>``)
    or per phase holds the same metric in every such column.
    """
    owners = [phase for phase in phases if column == phase or column.startswith(f"{phase}-")]
    return max(owners, key=len) if owners else None


def phase_concurrency(text: str) -> dict[str, float]:
    """Return each phase's concurrency as the assessor counts it.

    Client threads where the per-phase table has them (YCSB totals its pods'
    threads per round), else the benchmarker pods, each one stream.

    :param text: The report's ``benchmarking.md`` page.
    :return: Phase to concurrency; empty when no per-phase table decodes.
    """
    for heading in _PER_PHASE:
        table = tools._markdown_table(text, heading)
        if table is None or "phase" not in table[0]:
            continue
        headers, cells = table
        clients = "threads" if "threads" in headers else "pod_count"
        if clients not in headers:
            continue
        concurrency = {}
        for row in cells:
            number = _number(_plain(row[headers.index(clients)]))
            if number is not None:
                concurrency[_plain(row[headers.index("phase")])] = number
        if concurrency:
            return concurrency
    return {}


def verify(text: str, heading: str, metric: str, condition: dict[str, Any],
           value: float, setup: Callable[[str], dict[str, Any] | None] | None = None,
           ) -> tuple[dict[str, Any] | None, dict[str, Any] | None]:
    """Check one observation against the table it names.

    :param text: The report page the source names.
    :param heading: The heading of the table.
    :param metric: The column the value is read from.
    :param condition: Columns and values that pick exactly one row, or every
        repetition of one phase when the value is their mean.
    :param value: The value quoted.
    :param setup: A phase's factor levels (``system``, ``cpu``, ...), or
        ``None`` when unknown; with it a table with a ``phase`` column lets the
        condition name factors that are not its columns.
    :return: ``(None, match)`` when the cell holds the value, otherwise
        ``(refusal, None)``, the refusal saying what the model needs to
        correct it. ``match`` holds ``row``, the matched row
        (:func:`_identity`); ``phase``, the phase the cell belongs to or
        ``None``; and ``metric`` and ``unit`` as filed. A table with one column
        per connection or phase holds one metric, named by its heading, and
        the column becomes part of the row (``connection``), so the same
        quantity has the same metric whichever column was quoted. The mean
        over the repetitions of one phase also carries ``aggregate`` (``mean``)
        and ``repetitions``; its row is ``phase: <configuration>-*-<client>``
        and ``phase`` one of the repetitions, whose factor levels they share.
    """
    table = _rows(text, heading)
    if table is None:
        return {"kind": "no_table",
                "error": f"no table under exactly one heading '{heading}' on this page"
                + _tabled_headings_hint(text, heading)}, None
    columns, own, rows = table
    if metric not in columns and metric.casefold() == heading.casefold() \
            and "phase" not in own and _phase_of_column(own[-1], _phases(text)):
        # A table with a column per connection is filed with its heading as
        # the metric and the column as the row's connection; a quote may
        # name the cell the same way.
        connection = condition.get("connection")
        if not isinstance(connection, str) or connection not in own[1:]:
            return {"kind": "unknown_metric",
                    "error": f"'{heading}' has one column per connection: name the "
                             "column as condition.connection (or as the metric) and "
                             f"the row by {own[0]}", "columns": columns}, None
        metric = connection
        condition = {key: wanted for key, wanted in condition.items() if key != "connection"}
    if metric not in columns:
        return {"kind": "unknown_metric",
                "error": f"'{metric}' is not a column of '{heading}'", "columns": columns}, None
    levels: dict[str, dict[str, Any]] = {}
    if setup is not None and "phase" in own:
        for row in rows:
            levels[row["phase"]] = setup(row["phase"]) or {}
    factors = sorted({factor for phase in levels.values() for factor in phase})
    unknown = [key for key in condition if key not in columns and key not in factors]
    if unknown:
        return {"kind": "unknown_condition",
                "error": f"condition names columns '{heading}' does not have: "
                         + ", ".join(unknown)
                         + (f"; besides its columns it takes the factors {', '.join(factors)}"
                            if factors else ""),
                "columns": columns, **({"factors": factors} if factors else {})}, None

    def same_phase(row: dict[str, str], wanted: Any) -> bool:
        # <configuration>-*-<client> names every repetition of a phase.
        if isinstance(wanted, str) and "*" in wanted:
            return fnmatch.fnmatchcase(row["phase"].casefold(), wanted.strip().casefold())
        return _same(row["phase"], wanted)

    def picked(row: dict[str, str]) -> bool:
        return all(
            same_phase(row, wanted) if key == "phase" and "phase" in own
            else _same(row[key], wanted) if key in columns
            else _same_level(levels.get(row["phase"], {}).get(key), wanted, key)
            for key, wanted in condition.items()
        )

    matching = [row for row in rows if picked(row)]
    repetitions = "phase" in own and _is_repetition_group(matching, rows)
    if repetitions and _mean_matches([row[metric] for row in matching], value) is not None:
        group = _group_name(matching[0]["phase"])
        return None, {"row": {"phase": group}, "phase": matching[0]["phase"],
                      "metric": metric, "unit": unit_of(metric),
                      "aggregate": "mean", "repetitions": len(matching)}
    if len(matching) != 1:
        refusal: dict[str, Any] = {
            "kind": "no_row" if not matching else "several_rows",
            "error": (
                f"condition matches {len(matching)} rows of '{heading}'; it must "
                "pick exactly one, e.g. by adding phase"
                + (" or experiment_run" if "experiment_run" in columns else "")
            ),
            **({"phases": [row.get("phase", "") for row in matching][:12]}
               if "phase" in columns and matching else {}),
        }
        if repetitions:
            mean = _mean_of([row[metric] for row in matching])
            refusal["error"] += (
                f"; these are the {len(matching)} repetitions of "
                f"{_group_name(matching[0]['phase'])}"
                + (f": quote their mean, {mean:.2f}, or name one experiment_run"
                   if mean is not None else ""))
        return refusal, None
    cell = matching[0][metric]
    if not _value_matches(cell, value):
        error = f"the report shows {cell or 'an empty cell'} there, not {value}"
        if "phase" in own:
            error += _repetition_hint(rows, matching[0], metric, value)
        return {"kind": "value_mismatch", "error": error, "shown": cell}, None
    row = _identity(own, rows, matching[0], metric)
    if "phase" in own:
        return None, {"row": row, "phase": matching[0]["phase"] or None,
                      "metric": metric, "unit": unit_of(metric)}
    owner = _phase_of_column(metric, _phases(text))
    if owner is not None:
        first = own[0]
        return None, {"row": {first: matching[0][first], "connection": metric},
                      "phase": owner, "metric": heading, "unit": unit_of(heading)}
    return None, {"row": row, "phase": None, "metric": metric, "unit": unit_of(metric)}
