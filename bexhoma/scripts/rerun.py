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

Data the original run created is there for the rerun to find: a volume the
original loaded would be reused, raw data it generated would not be generated
again, and the rerun would measure neither. So the first call of the rerun,
the one that creates the experiment, also removes the volume (``-rsr``) when
the original loaded its own, and generates the raw data again (``-xrd``, where
the entry script has it) when the original generated it
(:func:`_fresh_data_options`). Data the original found already there is left
as it is. Later calls continued the original experiment and found only what it
had created itself, as they do in the rerun.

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
from bexhoma.literal_files import read_config_file

__all__ = ["RerunError", "rerun_commands", "rerun"]

#: Entry script of a YAML-driven run.
_YAML_ENTRY = "experiment"

#: Options that name the experiment code in the argument vector of an entry script.
_CODE_OPTIONS = ("-e", "--experiment")

#: Options that name the Kubernetes context in the argument vector of an entry script.
_CONTEXT_OPTIONS = ("-cx", "--context")

#: What a generator of raw data prints when it finds the data already generated
#: (``images/*/generator/generator.sh``); its log is ``*.datagenerator.log``.
_RAW_DATA_FOUND = "Raw folder exists, I do nothing"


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


def _storage_reused(source: Path) -> Optional[list[bool]]:
    """
    Whether each connection of the original found a volume loaded by an earlier experiment.

    :param source: The result folder of the experiment.
    :return: One value per connection; ``None`` if ``connections.config`` does not say.
    """
    filename = source / "connections.config"
    if not filename.is_file():
        return None
    connections = read_config_file(filename)
    if not connections or any("storage_reused" not in connection for connection in connections):
        return None
    return [bool(connection["storage_reused"]) for connection in connections]


def _raw_data_generated(source: Path) -> Optional[bool]:
    """
    Whether a generator of the original generated raw data, instead of finding it.

    :param source: The result folder of the experiment.
    :return: ``None`` if the folder has no generator log.
    """
    logs = sorted(source.glob("*.datagenerator.log"))
    if not logs:
        return None
    return any(_RAW_DATA_FOUND not in log.read_text(encoding="utf-8", errors="replace") for log in logs)


def _fresh_data_options(source: Path, options: dict, notes: list[str]) -> list[str]:
    """
    The options the first call of a rerun needs to create the data again that the original created.

    :param source: The result folder of the experiment.
    :param options: The parsed options of the first recorded call.
    :param notes: Gets a line for every change, and for what cannot be decided.
    :return: The options to append to the arguments.
    """
    added = []
    persistent = bool(options.get("request_storage_type"))
    removed = options.get("request_storage_remove") or options.get("request_storage_remove_per_repetition")
    if persistent and not removed and not options.get("skip_loading"):
        reused = _storage_reused(source)
        if reused is None:
            notes.append("connections.config does not say whether the original reused a volume: "
                         "the rerun may reuse the volume the original loaded")
        elif not any(reused):
            added.append("-rsr")
            notes.append("-rsr: the original loaded its own volume, the rerun removes it and loads again")
        elif not all(reused):
            notes.append("only some configurations of the original reused a volume: "
                         "the rerun may also reuse the volumes the others loaded")
    if "recreate_data" in options and not options["recreate_data"]:
        generated = _raw_data_generated(source)
        if generated is None:
            notes.append("no generator log: the rerun may use raw data the original generated")
        elif generated:
            added.append("-xrd")
            notes.append("-xrd: the original generated its raw data, the rerun generates it again")
    return added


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
                   context: Optional[str] = None,
                   notes: Optional[list[str]] = None) -> list[list[str]]:
    """
    The commands that run the experiment of ``source`` again, in their order.

    :param source: The result folder of the experiment.
    :param new_code: The code of the rerun.
    :param find_script: Finds the entry script ``<name>.py`` (as ``bexhoma <name>`` does).
    :param context: Kubernetes context for the rerun, instead of the recorded one.
    :param notes: Gets a line for every option added to create the data again
        (:func:`_fresh_data_options`), and for what cannot be decided.
    :return: One command per recorded call.
    :raises RerunError: When the folder records no call, or one that cannot be repeated.
    """
    notes = [] if notes is None else notes
    calls = run_call.read_calls(str(source))
    if not calls:
        raise RerunError(
            f"{source} records no call ({run_call.CALL_FILE}); "
            "it was run before Bexhoma recorded calls, or not by an entry script")
    commands = []
    for position, recorded in enumerate(calls):
        entry = str(recorded.get("entry", ""))
        if entry != _YAML_ENTRY and not _is_benchmark_entry(entry):
            raise RerunError(f"{source} records a call of an unknown entry script: {entry!r}")
        script = find_script(entry)
        if script is None:
            raise RerunError(f"'{entry}.py' not found in {Path.cwd()} or any parent directory")
        if entry == _YAML_ENTRY:
            if context is not None:
                raise RerunError("-cx cannot be applied to a YAML-driven run; set the context in kubectl")
            if position == 0:
                notes.append("YAML-driven run: data the original created may be found and reused")
            commands.append(_yaml_command(script, source, new_code))
            continue
        argv = _without_option([str(argument) for argument in recorded.get("argv", [])], _CODE_OPTIONS)
        if context is not None:
            argv = _without_option(argv, _CONTEXT_OPTIONS) + ["-cx", context]
        if position == 0:
            argv += _fresh_data_options(source, recorded.get("options", {}), notes)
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
    notes: list[str] = []
    commands = rerun_commands(source, placeholder, find_script, context, notes)
    if any(placeholder in command for command in commands):
        new_code = run_call.reserve_code(resultfolder)
        commands = rerun_commands(source, new_code, find_script, context)
        print("{:30s}: runs experiment {} again with code {}".format("Experiment", code, new_code))
    else:
        print("{:30s}: runs experiment {} again".format("Experiment", code))
    for note in notes:
        print("{:30s}: {}".format("Experiment", note))
    environment = dict(os.environ, **{run_call.RERUN_ENV: str(code)})
    returncode = 0
    for command in commands:
        print("{:30s}: {}".format("Experiment", " ".join(command[1:])))
        returncode = subprocess.run(command, env=environment).returncode
        if returncode != 0:
            break
    return returncode
