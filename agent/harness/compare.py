"""Compare several studies: ``bexhoma agent compare <what> ID|PATH [...]``.

The command line only. It finds the studies the caller names and hands them to
the module that compares them:

- ``design``: :mod:`agent.harness.compare_designs`, the validated experiment
  specifications, setting by setting; it also takes experiment YAML files,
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

    bexhoma agent compare design ID|PATH [...] [--trajectories DIR]
                                 [--phase initial|latest|all] [--keep-copies]
                                 [--diff-only] [--width N] [--raw] [--catalog FILE]
                                 [--no-stats] [--outlier-share F]
                                 [--groups FILE|NAME | --no-groups]
                                 [--output FILE] [--csv DIR]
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
import os
import re
import sys
from collections.abc import Sequence
from pathlib import Path

import yaml

from agent.harness import compare_designs, compare_interpretations, execute, study

__all__ = ["CompareError", "cohort_investigations", "main", "resolve_inputs"]

#: Where ``bexhoma agent lifecycle`` keeps the logs of a cohort, below the trajectories.
COHORTS = "cohorts"
#: The line a lifecycle's log names its investigation with.
_RE_INVESTIGATION = re.compile(r"^investigation:\s*(.+?)\s*$", re.MULTILINE)
_RE_WILDCARD = re.compile(r"[*?\[]")
#: The catalog ``compare design`` reads values with, relative to the working directory.
DEFAULT_CATALOG = os.path.join("contracts", "contract_catalog.yml")
_YAML_SUFFIXES = (".yml", ".yaml")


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


def _resolve_one(name: str, trajectories: Path | None, files: bool) -> list[Path]:
    if files and Path(name).is_file() and Path(name).suffix in _YAML_SUFFIXES:
        return [Path(name).resolve()]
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


def resolve_inputs(names: Sequence[str], trajectories: Path | None,
                   files: bool = False) -> list[Path]:
    """Return the study directories the names mean, each once, in the order named.

    :param names: Paths, names or unique name prefixes of studies, cohort folders
        or timestamps; each may hold wildcards.
    :param trajectories: The folder holding the studies, or ``None`` to accept
        paths only.
    :param files: Also accept YAML files, returned as they are.
    :return: The study directories, and the files when accepted.
    :rtype: list[Path]
    :raises CompareError: When a name matches no study, or more than one.
    """
    found: list[Path] = []

    def add(paths: list[Path]) -> None:
        found.extend(path for path in paths if path not in found)

    for raw in names:
        if not _RE_WILDCARD.search(raw):
            add(_resolve_one(raw, trajectories, files))
            continue
        expanded = sorted(glob.glob(raw))
        if not expanded and trajectories is not None:
            expanded = sorted(glob.glob(str(trajectories / raw)))
        # A wildcard also matches what is no study (archives, the cohorts folder).
        matched = []
        for name in expanded:
            try:
                matched.extend(_resolve_one(name, trajectories, files))
            except CompareError:
                continue
        if not matched:
            raise CompareError(f"no study matches {raw!r}")
        add(matched)
    return found


def _rules_file(value: str, trajectories: Path | None) -> Path:
    """The rule file ``--groups`` names: a path, or a name under ``<trajectories>/groups``."""
    if Path(value).is_file():
        return Path(value)
    if trajectories is not None:
        folder = trajectories / compare_designs.GROUPS_DIRECTORY
        for name in (value, *(value + suffix for suffix in _YAML_SUFFIXES)):
            if (folder / name).is_file():
                return folder / name
    raise CompareError(f"no rule file {value!r}"
                       + (f" in {trajectories / compare_designs.GROUPS_DIRECTORY}"
                          if trajectories is not None else ""))


def _rules(args: argparse.Namespace, designs: list[compare_designs.Design],
           trajectories: Path | None) -> compare_designs.Rules | None:
    """The grouping rules: those ``--groups`` names, else those written for the question."""
    if args.no_groups:
        return None
    if args.groups:
        rules = compare_designs.load_rules(_rules_file(args.groups, trajectories))
    else:
        if trajectories is None:
            return None
        rules, passed = compare_designs.find_rules(
            designs, trajectories / compare_designs.GROUPS_DIRECTORY)
        for line in passed:
            print(f"passed over rule file {line}", file=sys.stderr)
        if rules is not None:
            print(f"groups: {rules.path}, written for this question", file=sys.stderr)
    if rules is not None and (others := compare_designs.other_questions(rules, designs)):
        print(f"warning: the rules in {rules.path} were written for another question than "
              f"{', '.join(others)} ask", file=sys.stderr)
    return rules


def _design(args: argparse.Namespace, paths: list[Path], trajectories: Path | None) -> int:
    """Print the comparison of the designs, and write it as CSV when asked."""
    designs, skipped = compare_designs.load(paths, args.phase, args.keep_copies)
    for line in skipped:
        print(f"left out {line}", file=sys.stderr)
    try:
        rules = _rules(args, designs, trajectories)
    except (CompareError, OSError, ValueError, yaml.YAMLError) as error:
        print(f"error: --groups: {error}", file=sys.stderr)
        return 2
    catalog = None
    if not args.raw:
        try:
            catalog = yaml.safe_load(Path(args.catalog).read_text(encoding="utf-8"))
        except (OSError, yaml.YAMLError) as error:
            print(f"error: --catalog {args.catalog}: {error}; pass --catalog or --raw",
                  file=sys.stderr)
            return 2
    keys, rows = compare_designs.build_matrix(designs, catalog)
    markdown = compare_designs.render(
        designs, keys, rows, diff_only=args.diff_only, width=args.width,
        outlier_share=None if args.no_stats else args.outlier_share, rules=rules,
        catalog=None if args.raw else args.catalog, phase=args.phase, texts=args.text or ())
    if args.output:
        Path(args.output).write_text(markdown, encoding="utf-8")
    else:
        print(markdown, end="")
    if args.csv is not None and designs:
        for path in compare_designs.write_csv(designs, keys, rows, args.csv, rules,
                                              args.diff_only):
            print(f"wrote {path}", file=sys.stderr)
    return 0 if designs else 1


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
        description="Compare several studies: their designs, or their interpretations "
                    "of the same result.")
    commands = parser.add_subparsers(dest="command", required=True)
    design = commands.add_parser(
        "design", help="the validated designs of several studies, setting by setting")
    design.add_argument(
        "studies", nargs="+", metavar="ID|PATH",
        help="studies (path, name or unique name prefix under --trajectories), "
             "cohorts (folder or timestamp under <trajectories>/cohorts) or experiment YAML files")
    design.add_argument(
        "--trajectories", type=Path, default=None,
        help="folder holding the study directories "
             "(default: <result folder>/agent from cluster.config)")
    design.add_argument(
        "--phase", choices=compare_designs.PHASES, default="initial",
        help="which designs of a study: its first phase's (default), the latest "
             "validated one, or all of them, follow-ups included")
    design.add_argument(
        "--keep-copies", action="store_true",
        help="also compare a study copied from one already compared (copy_of)")
    design.add_argument("-d", "--diff-only", action="store_true",
                        help="show only settings whose values differ")
    design.add_argument("-w", "--width", type=int, default=60,
                        help="truncate Markdown cells to this many characters; 0 = never "
                             "(default: 60)")
    design.add_argument("--raw", action="store_true",
                        help="compare the values as written, without the catalog")
    design.add_argument("--catalog", default=DEFAULT_CATALOG,
                        help="contract catalog for defaults, quantities and sets "
                             f"(default: {DEFAULT_CATALOG})")
    design.add_argument("--no-stats", action="store_true",
                        help="leave out the statistics of the settings and the medoid")
    design.add_argument("--outlier-share", type=float, default=0.1,
                        help="a value at most this share of the designs have is an outlier, "
                             "when most designs share another; always at least one design "
                             "(default: 0.1)")
    grouping = design.add_mutually_exclusive_group()
    grouping.add_argument(
        "--groups", default=None, metavar="FILE|NAME",
        help="YAML rules that sort the designs into groups by what they mean for the "
             "question: a file, or NAME for <trajectories>/groups/NAME.yml (default: the "
             "file there written for the question the designs ask, if any; see "
             "dev/agent/groups-*.yml)")
    grouping.add_argument("--no-groups", action="store_true",
                          help="no groups, even when a rule file was written for the question")
    design.add_argument("--text", action="append", default=None, metavar="FIELD",
                        help="show this field of every design in full, e.g. hypothesis or "
                             "title (a dotted path), the most typical design first; "
                             "repeatable")
    design.add_argument("-o", "--output", default=None, metavar="FILE",
                        help="write the Markdown to this file instead of the console")
    design.add_argument("--csv", type=Path, default=None, metavar="DIR",
                        help="also write designs.csv, settings.csv, statistics.csv and "
                             "distances.csv here")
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
        studies hold nothing to compare, 2 when a name matches no study, or a
        rule file or the catalog cannot be read.
    :rtype: int
    """
    args = _parser().parse_args(argv)
    trajectories = args.trajectories or study.default_trajectories()
    try:
        paths = resolve_inputs(args.studies, trajectories, files=args.command == "design")
    except CompareError as error:
        print(f"error: {error}", file=sys.stderr)
        return 2
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    if args.command == "design":
        return _design(args, paths, trajectories)
    return _interpretation(args, paths)


if __name__ == "__main__":
    sys.exit(main())
