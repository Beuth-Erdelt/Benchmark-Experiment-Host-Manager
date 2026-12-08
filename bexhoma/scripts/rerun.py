"""
``bexhoma run -e <code>``: run an experiment again, from the call recorded in its result folder.

The result folder records the calls that ran into it
(:data:`bexhoma.experiments.call.CALL_FILE`). A rerun reserves a new code and
replays them in order, each with ``-e <new code>``, so a call that continued
the experiment (``load``, then ``run -e``) continues the new one. An earlier
``-e`` of the recorded arguments is replaced.

A YAML-driven run (``experiment.py``) is run again from the copies of its
``experiment.yml`` (and ``contract_catalog.yml``) in the result folder, not
from the arguments: they are what the run was built from.

The rerun records the code it repeats (``rerun_of`` in its own call file). It
uses the ``cluster.config`` and the Bexhoma of the working directory, which
may differ from those of the original run; the call file names the Bexhoma
version of each recorded call.

Authors: Patrick K. Erdelt
Copyright (C) 2026 Patrick K. Erdelt
SPDX-License-Identifier: AGPL-3.0-or-later
See LICENSE for details.
"""
from __future__ import annotations

import importlib.util
import os
import re
import subprocess
import sys
from pathlib import Path
from typing import Callable, Optional

from bexhoma.benchmarks import registry
from bexhoma.experiments import call as run_call

__all__ = ["RerunError", "rerun_commands", "rerun"]

#: Entry script of a YAML-driven run.
_YAML_ENTRY = "experiment"

#: Options that name the experiment code in the argument vector of an entry script.
_CODE_OPTIONS = ("-e", "--experiment")

#: Options that name the Kubernetes context in the argument vector of an entry script.
_CONTEXT_OPTIONS = ("-cx", "--context")


class RerunError(Exception):
    """The experiment cannot be run again from its result folder."""


def _is_benchmark_entry(entry: str) -> bool:
    """Whether ``entry`` is the entry script of a benchmark (``bexhoma.benchmarks.<entry>.cli``)."""
    if not re.fullmatch(r"[a-z][a-z0-9_]*", entry) or registry.descriptor_of(entry) is None:
        return False
    return importlib.util.find_spec(f"bexhoma.benchmarks.{entry}.cli") is not None


def _without_option(argv: list[str], options: tuple[str, ...]) -> list[str]:
    """
    The arguments without ``options`` and their values.

    :param argv: Arguments of an entry script.
    :param options: The spellings of one option that takes a value, short form first.
    :return: The other arguments, in their order.
    """
    short = options[0]
    result = []
    skip = False
    for argument in argv:
        if skip:
            skip = False
            continue
        if argument in options:
            skip = True
            continue
        if any(argument.startswith(option + "=") for option in options[1:]):
            continue
        # argparse also takes the value glued to the short form: -e123
        if argument.startswith(short) and argument[len(short):].isdigit():
            continue
        result.append(argument)
    return result


def _yaml_command(script: Path, source: Path, new_code: str) -> list[str]:
    """
    The command that runs a YAML-driven experiment again from its result folder.

    :param script: Path to ``experiment.py``.
    :param source: The result folder of the experiment.
    :param new_code: The code of the rerun.
    :raises RerunError: When the folder holds no copy of the YAML.
    """
    catalog_driven = source / "experiment.yml"
    self_specified = source / "experiment.yaml"
    if catalog_driven.is_file():
        command = [sys.executable, str(script), str(catalog_driven)]
        catalog = source / "contract_catalog.yml"
        if catalog.is_file():
            command += ["-c", str(catalog)]
        return command + ["--experiment-code", new_code]
    if self_specified.is_file():
        # the self-specified builder picks its own code
        return [sys.executable, str(script), str(self_specified)]
    raise RerunError(f"{source} records a YAML-driven run, but holds no experiment.yml or experiment.yaml")


def rerun_commands(source: Path, new_code: str, find_script: Callable[[str], Optional[Path]],
                   context: Optional[str] = None) -> list[list[str]]:
    """
    The commands that run the experiment of ``source`` again, in their order.

    :param source: The result folder of the experiment.
    :param new_code: The code of the rerun.
    :param find_script: Finds the entry script ``<name>.py`` (as ``bexhoma <name>`` does).
    :param context: Kubernetes context for the rerun, instead of the recorded one.
    :return: One command per recorded call.
    :raises RerunError: When the folder records no call, or one that cannot be repeated.
    """
    calls = run_call.read_calls(str(source))
    if not calls:
        raise RerunError(
            f"{source} records no call ({run_call.CALL_FILE}); "
            "it was run before Bexhoma recorded calls, or not by an entry script")
    commands = []
    for recorded in calls:
        entry = str(recorded.get("entry", ""))
        if entry != _YAML_ENTRY and not _is_benchmark_entry(entry):
            raise RerunError(f"{source} records a call of an unknown entry script: {entry!r}")
        script = find_script(entry)
        if script is None:
            raise RerunError(f"'{entry}.py' not found in {Path.cwd()} or any parent directory")
        if entry == _YAML_ENTRY:
            if context is not None:
                raise RerunError("-cx cannot be applied to a YAML-driven run; set the context in kubectl")
            commands.append(_yaml_command(script, source, new_code))
            continue
        argv = _without_option([str(argument) for argument in recorded.get("argv", [])], _CODE_OPTIONS)
        if context is not None:
            argv = _without_option(argv, _CONTEXT_OPTIONS) + ["-cx", context]
        commands.append([sys.executable, str(script)] + argv + ["-e", new_code])
    return commands


def rerun(resultfolder: str, code: str, find_script: Callable[[str], Optional[Path]],
          context: Optional[str] = None) -> int:
    """
    Run the experiment ``code`` again, as a new experiment.

    The calls run one after the other; a call that fails (exit code not 0,
    e.g. a failed test) ends the rerun.

    :param resultfolder: The folder of all results (``cluster.config``).
    :param code: Code of the experiment to run again.
    :param find_script: Finds the entry script ``<name>.py``.
    :param context: Kubernetes context for the rerun, instead of the recorded one.
    :return: Exit code of the last call that ran.
    :raises RerunError: When the experiment cannot be run again.
    """
    source = Path(resultfolder) / str(code)
    if not source.is_dir():
        raise RerunError(f"no result folder {source}")
    # check every call before anything runs or a code is reserved
    placeholder = "<code>"
    commands = rerun_commands(source, placeholder, find_script, context)
    if any(placeholder in command for command in commands):
        new_code = run_call.reserve_code(resultfolder)
        commands = rerun_commands(source, new_code, find_script, context)
        print("{:30s}: runs experiment {} again with code {}".format("Experiment", code, new_code))
    else:
        print("{:30s}: runs experiment {} again".format("Experiment", code))
    environment = dict(os.environ, **{run_call.RERUN_ENV: str(code)})
    returncode = 0
    for command in commands:
        print("{:30s}: {}".format("Experiment", " ".join(command[1:])))
        returncode = subprocess.run(command, env=environment).returncode
        if returncode != 0:
            break
    return returncode
