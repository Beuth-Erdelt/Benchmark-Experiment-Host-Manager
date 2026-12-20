"""Compare several studies: ``bexhoma agent compare <what> ID|PATH [...]``.

The command line only. It finds the studies the caller names and hands them to
the module that compares them:

- ``interpretation``: :mod:`agent.harness.compare_interpretations`, the verdicts,
  observations and claims of each study's own summaries.

A study is named the way ``bexhoma agent lifecycle --execute`` names one: by
its path, its directory name under ``--trajectories``, or a prefix of that name
no other study has. A cohort names all of its studies at once: its folder
``<trajectories>/cohorts/<timestamp>``, the path to it, or the timestamp alone.
The cohort's logs say which investigation each lifecycle ran. A cohort is looked
for first, since the timestamp of a cohort of replicas is also a prefix of the
names of its studies. Wildcards are expanded here, as PowerShell leaves them to
the program. A study named twice is compared once, where it was first named.

Nothing here reaches the model.

    bexhoma agent compare interpretation ID|PATH [...] [--trajectories DIR]
                                         [--experiment CODE] [--csv DIR]

Authors: Patrick K. Erdelt
Copyright (C) 2026 Patrick K. Erdelt
SPDX-License-Identifier: AGPL-3.0-or-later
See LICENSE for details.
"""
from __future__ import annotations

import argparse
import glob
import re
import sys
from collections.abc import Sequence
from pathlib import Path

from agent.harness import compare_interpretations, execute, study

__all__ = ["CompareError", "cohort_investigations", "main", "resolve_inputs"]

#: Where ``bexhoma agent lifecycle`` keeps the logs of a cohort, below the trajectories.
COHORTS = "cohorts"
#: The line a lifecycle's log names its investigation with.
_RE_INVESTIGATION = re.compile(r"^investigation:\s*(.+?)\s*$", re.MULTILINE)
_RE_WILDCARD = re.compile(r"[*?\[]")


class CompareError(ValueError):
    """Raised when a name the caller gave matches no study, or more than one."""


def cohort_investigations(folder: Path, trajectories: Path | None) -> list[Path]:
    """Return the investigations a cohort ran, in the order of their names.

    :param folder: The cohort's folder of ``*.log`` files.
    :param trajectories: Where to look for an investigation by its name when the
        path its log gives does not exist here, e.g. a log written on another
        machine; ``None`` keeps the path as written.
    :return: The investigation directories that exist; empty when the folder
        holds no lifecycle logs.
    :rtype: list[Path]
    """
    found: list[Path] = []
    for log in sorted(folder.glob("*.log")):
        text = log.read_text(encoding="utf-8", errors="replace")
        for match in _RE_INVESTIGATION.finditer(text):
            path = Path(match.group(1))
            if not path.is_dir() and trajectories is not None:
                path = trajectories / path.name
            if path.is_dir() and path.resolve() not in found:
                found.append(path.resolve())
    # The logs finish in any order; the investigation names sort by start time.
    return sorted(found, key=lambda path: path.name)


def _cohort_folder(name: str, trajectories: Path | None) -> Path | None:
    """Return the cohort folder a name means, or ``None`` when it means none."""
    candidates = [Path(name)]
    if trajectories is not None:
        candidates.append(trajectories / COHORTS / name)
    for path in candidates:
        if path.is_dir() and any(path.glob("*.log")):
            return path
    return None


def _resolve_one(name: str, trajectories: Path | None) -> list[Path]:
    cohort = _cohort_folder(name, trajectories)
    if cohort is not None:
        investigations = cohort_investigations(cohort, trajectories)
        if not investigations:
            raise CompareError(f"cohort {cohort} names no investigation that exists")
        return investigations
    if trajectories is None:
        path = Path(name)
        if path.is_dir():
            return [path.resolve()]
        raise CompareError(f"no study {name!r}; pass --trajectories to look it up by name")
    try:
        return [execute.resolve_investigation(trajectories, name)]
    except execute.ExecuteError as error:
        raise CompareError(str(error)) from error


def resolve_inputs(names: Sequence[str], trajectories: Path | None) -> list[Path]:
    """Return the study directories the names mean, each once, in the order named.

    :param names: Paths, names or unique name prefixes of studies, cohort folders
        or timestamps; each may hold wildcards.
    :param trajectories: The folder holding the studies, or ``None`` to accept
        paths only.
    :return: The study directories.
    :rtype: list[Path]
    :raises CompareError: When a name matches no study, or more than one.
    """
    found: list[Path] = []

    def add(paths: list[Path]) -> None:
        found.extend(path for path in paths if path not in found)

    for raw in names:
        if not _RE_WILDCARD.search(raw):
            add(_resolve_one(raw, trajectories))
            continue
        expanded = sorted(glob.glob(raw))
        if not expanded and trajectories is not None:
            expanded = sorted(glob.glob(str(trajectories / raw)))
        # A wildcard also matches what is no study (archives, the cohorts folder).
        matched = []
        for name in expanded:
            try:
                matched.extend(_resolve_one(name, trajectories))
            except CompareError:
                continue
        if not matched:
            raise CompareError(f"no study matches {raw!r}")
        add(matched)
    return found


def _interpretation(args: argparse.Namespace, directories: list[Path]) -> int:
    """Print the comparison of the interpretations, and write it as CSV when asked."""
    interpretations = compare_interpretations.load(directories, args.experiment)
    print(compare_interpretations.render(interpretations), end="")
    if args.csv is not None:
        for path in compare_interpretations.write_csv(interpretations, args.csv):
            print(f"wrote {path}", file=sys.stderr)
    return 0 if interpretations else 1


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="bexhoma agent compare",
        description="Compare several studies: their interpretations of the same result.")
    commands = parser.add_subparsers(dest="command", required=True)
    interpretation = commands.add_parser(
        "interpretation",
        help="the verdicts, observations and claims of several interpretations")
    interpretation.add_argument(
        "studies", nargs="+", metavar="ID|PATH",
        help="studies (path, name or unique name prefix under --trajectories) "
             "or cohorts (folder or timestamp under <trajectories>/cohorts)")
    interpretation.add_argument(
        "--trajectories", type=Path, default=None,
        help="folder holding the study directories "
             "(default: <result folder>/agent from cluster.config)")
    interpretation.add_argument(
        "--experiment", default=None,
        help="only this experiment code (default: every one interpreted)")
    interpretation.add_argument(
        "--csv", type=Path, default=None, metavar="DIR",
        help="also write verdicts.csv, observations.csv and claims.csv here")
    return parser


def main(argv: list[str] | None = None) -> int:
    """Compare the studies the arguments name.

    :return: Process exit code: 0 when something was compared, 1 when the
        studies hold nothing to compare, 2 when a name matches no study.
    :rtype: int
    """
    args = _parser().parse_args(argv)
    trajectories = args.trajectories or study.default_trajectories()
    try:
        directories = resolve_inputs(args.studies, trajectories)
    except CompareError as error:
        print(f"error: {error}", file=sys.stderr)
        return 2
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    return _interpretation(args, directories)


if __name__ == "__main__":
    sys.exit(main())
