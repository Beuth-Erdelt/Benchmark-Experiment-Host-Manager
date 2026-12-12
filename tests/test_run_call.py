"""
Tests of the call of a run in its result folder and of ``bexhoma run -e`` (#1041, E4a).

* :mod:`bexhoma.experiments.call`: what is recorded, when nothing is, and which
  options ``bexhoma summary`` restores from it;
* :mod:`bexhoma.scripts.rerun`: the commands that run an experiment again;
* ``bexhoma run`` in :mod:`bexhoma.scripts.experimentsmanager`.

Authors: Patrick K. Erdelt
Copyright (C) 2026 Patrick K. Erdelt
SPDX-License-Identifier: AGPL-3.0-or-later
See LICENSE for details.
"""
from __future__ import annotations

import contextlib
import io
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

from bexhoma.__version__ import __version__
from bexhoma.experiments import call
from bexhoma.scripts import experimentsmanager, rerun
from tests import test_summary_golden

__all__: list[str] = []


def _write_calls(folder: Path, *calls: dict) -> None:
    """Write a call file with ``calls`` into ``folder``."""
    (folder / call.CALL_FILE).write_text(json.dumps({"version": call.CALL_FORMAT_VERSION, "calls": list(calls)}))


def _scripts(root: Path):
    """A ``find_script`` that finds every ``<name>.py`` in ``root``."""
    return lambda name: root / f"{name}.py"


class RecordCallTest(unittest.TestCase):
    """:func:`call.remember_call` and :func:`call.record_call`."""

    def setUp(self) -> None:
        self.folder = Path(tempfile.mkdtemp())
        self.addCleanup(lambda: [p.unlink() for p in self.folder.iterdir()] and None)
        self.addCleanup(setattr, call, "_pending", None)
        self.environment = mock.patch.dict(os.environ, {}, clear=False)
        self.environment.start()
        self.addCleanup(self.environment.stop)
        os.environ.pop(call.RERUN_ENV, None)

    def test_nothing_without_a_remembered_call(self) -> None:
        call._pending = None
        call.record_call(str(self.folder), {"mode": "run"})
        self.assertFalse((self.folder / call.CALL_FILE).exists())

    def test_the_call_as_given_and_its_options(self) -> None:
        call.remember_call("bench", ["run", "-dbms", "PostgreSQL", "-m"])
        call.record_call(str(self.folder), {"mode": "run", "monitoring": True, "dbms": ["PostgreSQL"],
                                            "path": Path("x")})
        content = json.loads((self.folder / call.CALL_FILE).read_text())
        self.assertEqual(content["version"], call.CALL_FORMAT_VERSION)
        [recorded] = content["calls"]
        self.assertEqual(recorded["entry"], "bench")
        self.assertEqual(recorded["argv"], ["run", "-dbms", "PostgreSQL", "-m"])
        self.assertEqual(recorded["mode"], "run")
        self.assertEqual(recorded["bexhoma_version"], __version__)
        # what JSON cannot hold is kept as text
        self.assertEqual(recorded["options"], {"mode": "run", "monitoring": True, "dbms": ["PostgreSQL"],
                                               "path": "x"})
        self.assertIn("started", recorded)
        self.assertNotIn("rerun_of", recorded)

    def test_the_argv_of_the_process_by_default(self) -> None:
        with mock.patch.object(sys, "argv", ["bench.py", "load", "-sf", "3"]):
            call.remember_call("bench")
        call.record_call(str(self.folder), {"mode": "load"})
        self.assertEqual(call.read_calls(str(self.folder))[0]["argv"], ["load", "-sf", "3"])

    def test_a_continued_experiment_appends_its_call(self) -> None:
        call.remember_call("bench", ["load"])
        call.record_call(str(self.folder), {"mode": "load"})
        call.remember_call("bench", ["run", "-e", "42"])
        call.record_call(str(self.folder), {"mode": "run"})
        self.assertEqual([c["argv"] for c in call.read_calls(str(self.folder))], [["load"], ["run", "-e", "42"]])

    def test_a_summary_records_nothing(self) -> None:
        call.remember_call("bench", ["summary", "-e", "42"])
        call.record_call(str(self.folder), {"mode": "summary"})
        self.assertEqual(call.read_calls(str(self.folder)), [])

    def test_a_rerun_names_the_experiment_it_repeats(self) -> None:
        os.environ[call.RERUN_ENV] = "42"
        call.remember_call("bench", ["run"])
        call.record_call(str(self.folder), {"mode": "run"})
        self.assertEqual(call.read_calls(str(self.folder))[0]["rerun_of"], "42")

    def test_recorded_once_per_remembered_call(self) -> None:
        call.remember_call("bench", ["run"])
        call.record_call(str(self.folder), {"mode": "run"})
        call.record_call(str(self.folder), {"mode": "run"})
        self.assertEqual(len(call.read_calls(str(self.folder))), 1)

    def test_reserve_code_skips_a_taken_one(self) -> None:
        with mock.patch.object(call.time, "time", return_value=1000.2):
            (self.folder / "1000").mkdir()
            self.assertEqual(call.reserve_code(str(self.folder)), "1001")
        self.assertTrue((self.folder / "1001").is_dir())
        for sub in ("1000", "1001"):
            (self.folder / sub).rmdir()


class RestoreOptionsTest(unittest.TestCase):
    """:func:`call.restore_options`: what ``bexhoma summary`` takes from the call."""

    def _experiment(self):
        return SimpleNamespace(monitoring_active=True, monitor_app_active=True,
                               cluster=SimpleNamespace(monitor_cluster_active=False))

    def test_no_call_changes_nothing(self) -> None:
        experiment = self._experiment()
        call.restore_options(experiment, [])
        self.assertTrue(experiment.monitoring_active)
        self.assertTrue(experiment.monitor_app_active)

    def test_without_monitoring(self) -> None:
        experiment = self._experiment()
        call.restore_options(experiment, [{"options": {"monitoring": False, "monitoring_cluster": False,
                                                       "monitoring_app": False}}])
        self.assertFalse(experiment.monitoring_active)
        self.assertFalse(experiment.cluster.monitor_cluster_active)
        self.assertFalse(experiment.monitor_app_active)

    def test_cluster_monitoring(self) -> None:
        experiment = self._experiment()
        call.restore_options(experiment, [{"options": {"monitoring_cluster": True}}])
        self.assertTrue(experiment.monitoring_active)
        self.assertTrue(experiment.cluster.monitor_cluster_active)

    def test_the_last_call_decides(self) -> None:
        experiment = self._experiment()
        call.restore_options(experiment, [{"options": {"monitoring": True}}, {"options": {}}])
        self.assertFalse(experiment.monitoring_active)


class SameSummaryAsTheRunTest(unittest.TestCase):
    """A run without ``-m`` shows no monitoring and records no monitoring test in ``bexhoma summary`` either."""

    def _monitoring(self, options: dict) -> tuple[list, list]:
        with tempfile.TemporaryDirectory() as root:
            experiment = test_summary_golden._experiment(root)
            _write_calls(Path(experiment.path), {"entry": "bench", "argv": ["run"], "options": options})
            call.restore_options(experiment, call.read_calls(experiment.path))
            with contextlib.redirect_stdout(io.StringIO()):
                experiment.build_summary_header()
                header_tests = len(experiment._test_results)
                sections = experiment.build_summary_monitoring()
            return sections, experiment._test_results[header_tests:]

    def test_without_monitoring(self) -> None:
        sections, tests = self._monitoring({"monitoring": False, "monitoring_cluster": False})
        self.assertEqual(sections, [])
        self.assertEqual(tests, [])

    def test_with_monitoring(self) -> None:
        sections, tests = self._monitoring({"monitoring": True})
        self.assertTrue(sections)
        self.assertTrue(tests)


class RerunCommandsTest(unittest.TestCase):
    """:func:`rerun.rerun_commands`."""

    def setUp(self) -> None:
        self.root = Path(tempfile.mkdtemp())
        self.source = self.root / "42"
        self.source.mkdir()

    def tearDown(self) -> None:
        import shutil
        shutil.rmtree(self.root)

    def _commands(self, *calls: dict, context=None) -> list[list[str]]:
        _write_calls(self.source, *calls)
        return rerun.rerun_commands(self.source, "77", _scripts(self.root), context)

    def test_one_call_gets_the_new_code(self) -> None:
        [command] = self._commands({"entry": "tpch", "argv": ["run", "-dbms", "PostgreSQL", "-m"]})
        self.assertEqual(command, [sys.executable, str(self.root / "tpch.py"),
                                   "run", "-dbms", "PostgreSQL", "-m", "-e", "77"])

    def test_every_spelling_of_the_old_code_is_replaced(self) -> None:
        commands = self._commands(
            {"entry": "tpch", "argv": ["load", "-e", "42", "-et", "5"]},
            {"entry": "tpch", "argv": ["run", "--experiment", "42", "-ex", "report"]},
            {"entry": "tpch", "argv": ["run", "--experiment=42"]},
            {"entry": "tpch", "argv": ["run", "-e42"]},
        )
        self.assertEqual([c[2:] for c in commands], [
            ["load", "-et", "5", "-e", "77"],
            ["run", "-ex", "report", "-e", "77"],
            ["run", "-e", "77"],
            ["run", "-e", "77"],
        ])

    def test_the_context_is_replaced(self) -> None:
        [command] = self._commands({"entry": "ycsb", "argv": ["run", "-cx", "old", "-m"]}, context="new")
        self.assertEqual(command[2:], ["run", "-m", "-cx", "new", "-e", "77"])

    def test_a_catalog_driven_yaml_runs_from_its_copies(self) -> None:
        (self.source / "experiment.yml").write_text("workload: {name: tpch}\n")
        (self.source / "contract_catalog.yml").write_text("{}\n")
        [command] = self._commands({"entry": "experiment", "argv": ["/elsewhere/experiment.yml"]})
        self.assertEqual(command, [sys.executable, str(self.root / "experiment.py"),
                                   str(self.source / "experiment.yml"), "-c", str(self.source / "contract_catalog.yml"),
                                   "--experiment-code", "77"])

    def test_a_self_specified_yaml_picks_its_own_code(self) -> None:
        (self.source / "experiment.yaml").write_text("workload: tpch\n")
        [command] = self._commands({"entry": "experiment", "argv": ["experiment.yaml"]})
        self.assertEqual(command[2:], [str(self.source / "experiment.yaml")])

    def test_refused(self) -> None:
        cases = {
            "no call": (),
            "unknown entry": ({"entry": "nonsense", "argv": []},),
            "not a name": ({"entry": "../tpch", "argv": []},),
            "yaml without copy": ({"entry": "experiment", "argv": []},),
        }
        for name, calls in cases.items():
            with self.subTest(name):
                (self.source / call.CALL_FILE).unlink(missing_ok=True)
                with self.assertRaises(rerun.RerunError):
                    if calls:
                        self._commands(*calls)
                    else:
                        rerun.rerun_commands(self.source, "77", _scripts(self.root))

    def test_context_refused_for_yaml(self) -> None:
        (self.source / "experiment.yml").write_text("{}\n")
        with self.assertRaises(rerun.RerunError):
            self._commands({"entry": "experiment", "argv": []}, context="new")

    def test_entry_script_not_found(self) -> None:
        _write_calls(self.source, {"entry": "tpch", "argv": ["run"]})
        with self.assertRaises(rerun.RerunError):
            rerun.rerun_commands(self.source, "77", lambda name: None)


class FreshDataTest(unittest.TestCase):
    """The first call of a rerun creates the data again that the original created."""

    PERSISTENT = {"request_storage_type": "nvme", "recreate_data": False}

    def setUp(self) -> None:
        self.root = Path(tempfile.mkdtemp())
        self.source = self.root / "42"
        self.source.mkdir()

    def tearDown(self) -> None:
        import shutil
        shutil.rmtree(self.root)

    def _folder(self, reused: list | None = None, generator_logs: tuple = ()) -> None:
        if reused is not None:
            (self.source / "connections.config").write_text(repr([{"name": f"c{i}", "storage_reused": r}
                                                                    for i, r in enumerate(reused)]))
        for i, text in enumerate(generator_logs):
            (self.source / f"bexhoma-loading-pg-1-42-1-1-1-p{i}.datagenerator.log").write_text(text)

    def _first(self, options: dict, more_calls: int = 0) -> tuple[list[list[str]], list[str]]:
        calls = [{"entry": "tpch", "argv": ["load"], "options": options}]
        calls += [{"entry": "tpch", "argv": ["run", "-e", "42"], "options": options}] * more_calls
        _write_calls(self.source, *calls)
        notes: list[str] = []
        commands = rerun.rerun_commands(self.source, "77", _scripts(self.root), notes=notes)
        return [c[2:] for c in commands], notes

    def test_own_volume_and_generated_data_are_created_again(self) -> None:
        self._folder([False, False], ("generated", "Raw folder exists, I do nothing"))
        commands, notes = self._first(self.PERSISTENT, more_calls=1)
        # only the first call: the later one continued the experiment
        self.assertEqual(commands, [["load", "-rsr", "-xrd", "-e", "77"], ["run", "-e", "77"]])
        self.assertEqual(len(notes), 2)

    def test_reused_volume_and_found_data_stay(self) -> None:
        self._folder([True], ("Raw folder exists, I do nothing",))
        commands, notes = self._first(self.PERSISTENT)
        self.assertEqual((commands, notes), ([["load", "-e", "77"]], []))

    def test_some_reused(self) -> None:
        self._folder([True, False], ("Raw folder exists, I do nothing",))
        commands, notes = self._first(self.PERSISTENT)
        self.assertEqual(commands, [["load", "-e", "77"]])
        self.assertEqual(len(notes), 1)

    def test_nothing_to_decide_from(self) -> None:
        commands, notes = self._first(self.PERSISTENT)
        self.assertEqual(commands, [["load", "-e", "77"]])
        self.assertEqual(len(notes), 2)

    def test_no_volume_to_remove(self) -> None:
        self._folder([False])
        cases = {
            "ephemeral": {"request_storage_type": None},
            "removed anyway": {"request_storage_type": "nvme", "request_storage_remove": True},
            "removed per repetition": {"request_storage_type": "nvme",
                                       "request_storage_remove_per_repetition": True},
            "nothing loaded": {"request_storage_type": "nvme", "skip_loading": True},
        }
        for name, options in cases.items():
            with self.subTest(name):
                self.assertEqual(self._first(options), ([["load", "-e", "77"]], []))

    def test_no_recreate_option_or_already_set(self) -> None:
        self._folder(None, ("generated",))
        for options in ({}, {"recreate_data": True}):
            with self.subTest(options):
                self.assertEqual(self._first(options), ([["load", "-e", "77"]], []))

    def test_yaml_gets_a_note(self) -> None:
        (self.source / "experiment.yml").write_text("{}")
        _write_calls(self.source, {"entry": "experiment", "argv": []})
        notes: list[str] = []
        rerun.rerun_commands(self.source, "77", _scripts(self.root), notes=notes)
        self.assertEqual(len(notes), 1)


class RerunTest(unittest.TestCase):
    """:func:`rerun.rerun`: new code, environment, order, stop on failure."""

    def setUp(self) -> None:
        self.root = Path(tempfile.mkdtemp())
        self.source = self.root / "42"
        self.source.mkdir()

    def tearDown(self) -> None:
        import shutil
        shutil.rmtree(self.root)

    def _rerun(self, returncodes: list[int]) -> tuple[int, list]:
        ran = []

        def fake_run(command, env=None, **_kwargs):
            ran.append((command, env[call.RERUN_ENV]))
            return subprocess.CompletedProcess(command, returncodes[len(ran) - 1])

        with mock.patch.object(rerun.subprocess, "run", side_effect=fake_run), \
                mock.patch.object(call.time, "time", return_value=5000), \
                contextlib.redirect_stdout(io.StringIO()):
            code = rerun.rerun(str(self.root), "42", _scripts(self.root))
        return code, ran

    def test_calls_in_order_with_a_new_code(self) -> None:
        _write_calls(self.source, {"entry": "tpch", "argv": ["load"]}, {"entry": "tpch", "argv": ["run", "-e", "42"]})
        code, ran = self._rerun([0, 1])
        self.assertEqual(code, 1)
        self.assertEqual([command[2:] for command, _ in ran], [["load", "-e", "5000"], ["run", "-e", "5000"]])
        self.assertEqual({env for _, env in ran}, {"42"})
        self.assertTrue((self.root / "5000").is_dir())

    def test_a_failed_call_ends_the_rerun(self) -> None:
        _write_calls(self.source, {"entry": "tpch", "argv": ["load"]}, {"entry": "tpch", "argv": ["run"]})
        code, ran = self._rerun([2, 0])
        self.assertEqual((code, len(ran)), (2, 1))

    def test_nothing_is_reserved_when_refused(self) -> None:
        _write_calls(self.source, {"entry": "tpch", "argv": ["load"]}, {"entry": "nonsense", "argv": []})
        with self.assertRaises(rerun.RerunError):
            self._rerun([0, 0])
        self.assertEqual(sorted(p.name for p in self.root.iterdir()), ["42"])

    def test_no_code_reserved_for_a_self_specified_yaml(self) -> None:
        (self.source / "experiment.yaml").write_text("workload: tpch\n")
        _write_calls(self.source, {"entry": "experiment", "argv": ["experiment.yaml"]})
        self._rerun([0])
        self.assertEqual(sorted(p.name for p in self.root.iterdir()), ["42"])

    def test_no_result_folder(self) -> None:
        with self.assertRaises(rerun.RerunError):
            rerun.rerun(str(self.root), "43", _scripts(self.root))


class ManageRunTest(unittest.TestCase):
    """``bexhoma run`` in the experiments manager."""

    def _manage(self, argv: list[str], resultfolder: str = "/nowhere") -> int:
        cluster = SimpleNamespace(resultfolder=resultfolder, config={'benchmarker': {'resultfolder': resultfolder}})
        with mock.patch.object(sys, "argv", ["bexhoma"] + argv), \
                mock.patch.object(experimentsmanager.clusters, "Kubernetes", return_value=cluster) as kubernetes, \
                contextlib.redirect_stdout(io.StringIO()), \
                self.assertRaises(SystemExit) as raised:
            experimentsmanager.manage()
        self.kubernetes = kubernetes
        return raised.exception.code

    def test_needs_an_experiment(self) -> None:
        self.assertEqual(self._manage(["run"]), 1)

    def test_refusal_exits_1(self) -> None:
        self.assertEqual(self._manage(["run", "-e", "42"]), 1)
        # offline: the result folder is all it reads
        self.assertFalse(self.kubernetes.call_args.kwargs["connect"])

    def test_exit_code_of_the_rerun(self) -> None:
        with mock.patch.object(experimentsmanager, "rerun", return_value=3) as fake:
            self.assertEqual(self._manage(["run", "-e", "42", "-cx", "other"]), 3)
        self.assertEqual(fake.call_args.args[:2], ("/nowhere", "42"))
        self.assertEqual(fake.call_args.kwargs["context"], "other")


if __name__ == "__main__":
    unittest.main()
