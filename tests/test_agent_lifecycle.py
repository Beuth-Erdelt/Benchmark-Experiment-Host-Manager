"""Tests for the optional operator-side vLLM lifecycle wrapper."""
from __future__ import annotations

import argparse
import ast
import copy
import io
import json
import os
import signal
import subprocess
import sys
import tempfile
import threading
import unittest
from pathlib import Path
from unittest import mock

import yaml

from agent import lifecycle as lifecycle_module
from agent.harness import study
from agent.lifecycle import (
    AgentLifecycle,
    CohortServer,
    LifecycleConfig,
    LifecycleError,
    ModelServer,
    _install_signal_handlers,
    _parser,
)
from agent import lifecycle_controller as controller_module
from agent.lifecycle_controller import (
    _events,
    _latest_resumable,
    _resume_benchmark_orchestrator,
    _write_in_cluster_kubeconfig,
    _write_runtime_cluster_config,
)

__all__: list[str] = []

MANIFEST = Path(__file__).parents[1] / "agent" / "k8s" / "vllm-qwen38-27b.yml"
CONTROLLER_MANIFEST = (
    Path(__file__).parents[1] / "agent" / "k8s" / "lifecycle-controller.yml"
)


def _model_job() -> dict:
    """Return the model server Job document from the shipped manifest."""
    documents = list(yaml.safe_load_all(MANIFEST.read_text(encoding="utf-8")))
    return next(document for document in documents if document.get("kind") == "Job")


def _model_pod() -> dict:
    """Return the pod template the model server Job runs."""
    return _model_job()["spec"]["template"]


def _watchdog_script() -> str:
    """Return the exact watchdog function and loop embedded in the pod."""
    startup = _model_pod()["spec"]["containers"][0]["args"][0]
    return startup[startup.index("probe_activity() {"):]


def _probe_program() -> str:
    """Return the embedded Python metric parser with a local-file input."""
    startup = _model_pod()["spec"]["containers"][0]["args"][0]
    start = startup.index("import sys\n", startup.index("probe_activity()"))
    end = startup.index("\nPY\n", start)
    program = startup[start:end]
    reader_start = program.index("    with urllib.request.urlopen(")
    reader_end = program.index("except OSError", reader_start)
    file_reader = """\
    with open(sys.argv[1], "rb") as response:
        body = response.read().decode("utf-8", "replace")
"""
    return program[:reader_start] + file_reader + program[reader_end:]


class _Server:
    bundled = True
    shared = False

    def __init__(self) -> None:
        self.actions: list[str] = []

    def switch(self, state: str) -> None:
        self.actions.append(state)


class _FlakyServer(_Server):
    def __init__(self, failed_starts: int) -> None:
        super().__init__()
        self.failed_starts = failed_starts

    def switch(self, state: str) -> None:
        super().switch(state)
        if state == "up" and self.failed_starts:
            self.failed_starts -= 1
            raise LifecycleError("no GPU capacity")


class _Lifecycle(AgentLifecycle):
    def __init__(self, *args, runs: list[Path], **kwargs) -> None:
        super().__init__(*args, **kwargs)
        self.runs = runs
        self.invocations: list[tuple[str, Path | None]] = []
        self.cleaned_codes: list[str] = []
        self.cleanup_reasons: list[str] = []

    def _invoke_agent(self, phase, task=None, source=None):
        self.invocations.append((phase, source))
        staged = self.runs.pop(0)
        if phase in ("design", "baseline"):
            return staged
        if source is None:
            raise AssertionError("interpretation requires an investigation")
        with (source / "trajectory.jsonl").open("a", encoding="utf-8") as destination:
            destination.write((staged / "trajectory.jsonl").read_text(encoding="utf-8"))
        return source

    def _cleanup_failed_benchmark(self, code: str, reason: str = "failed") -> None:
        """Record deterministic cleanup without calling a real cluster."""
        self.cleaned_codes.append(code)
        self.cleanup_reasons.append(reason)


def _trajectory(directory: Path, phase: str, **outcome) -> Path:
    directory.mkdir(parents=True)
    events = [
        {"type": "meta", "phase": phase},
        {"type": "outcome", **outcome},
    ]
    (directory / "trajectory.jsonl").write_text(
        "".join(json.dumps(event) + "\n" for event in events), encoding="utf-8")
    (directory / "answer.md").write_text(outcome.get("summary", ""), encoding="utf-8")
    return directory


class AgentLifecycleTest(unittest.TestCase):
    def test_main_keeps_api_key_out_of_child_command(self) -> None:
        """Pass a configured key through the environment, never through argv."""
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            final_run = root / "run"
            final_run.mkdir()
            arguments = argparse.Namespace(
                task="question",
                resume=None,
                execute=None,
                interpret=None,
                no_interpret=False,
                model="served-model",
                interpret_model=None,
                base_url="https://model.example/v1",
                api_key="cli-secret-value",
                root=str(root),
                results=None,
                trajectories="trajectories",
                status="status",
                server_script="agent/model_server.sh",
                model_server_manifest=None,
                poll_seconds=1.0,
                benchmark_timeout_seconds=0.0,
                unschedulable_timeout_seconds=0.0,
                server_retry_seconds=1.0,
                server_start_attempts=1,
                attempts=1,
                followups=0,
                temperature=0.0,
                max_tokens=1024,
                catalog="contracts/contract_catalog.yml",
                environment="dev/catalog/environment.yml",
                method="",
                inbox="inbox",
                dry_run=True,
                enable_thinking=False,
                allow_parallel_runs=False,
                baseline=False,
                replicas=1,
            )
            parser = mock.Mock()
            parser.parse_args.return_value = arguments
            lifecycle = mock.Mock()
            lifecycle.run.return_value = final_run

            with (
                mock.patch.object(lifecycle_module, "load_dotenv"),
                mock.patch.object(lifecycle_module, "_install_signal_handlers"),
                mock.patch.object(lifecycle_module, "_parser", return_value=parser),
                mock.patch.object(lifecycle_module, "ModelServer"),
                mock.patch.object(
                    lifecycle_module, "AgentLifecycle", return_value=lifecycle,
                ) as lifecycle_class,
                mock.patch.dict(os.environ, {"AGENT_API_KEY": "file-secret-value"}),
            ):
                self.assertEqual(lifecycle_module.main(), 0)
                child_command = lifecycle_class.call_args.args[1]
                self.assertEqual(os.environ["AGENT_API_KEY"], "cli-secret-value")

            self.assertNotIn("--api-key", child_command)
            self.assertNotIn("cli-secret-value", child_command)

    def test_enable_thinking_forwards_to_the_child_only_when_set(self) -> None:
        """Off by default, matching the direct agent CLI's own default."""
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            (root / "run").mkdir()
            for enabled, expected in ((False, False), (True, True)):
                arguments = self._wrapper_arguments(root, enable_thinking=enabled)
                parser = mock.Mock()
                parser.parse_args.return_value = arguments
                lifecycle = mock.Mock()
                lifecycle.run.return_value = root / "run"
                with (
                    mock.patch.object(lifecycle_module, "load_dotenv"),
                    mock.patch.object(lifecycle_module, "_install_signal_handlers"),
                    mock.patch.object(lifecycle_module, "_parser", return_value=parser),
                    mock.patch.object(lifecycle_module, "ModelServer"),
                    mock.patch.object(
                        lifecycle_module, "AgentLifecycle", return_value=lifecycle,
                    ) as lifecycle_class,
                ):
                    self.assertEqual(lifecycle_module.main(), 0)
                    child_command = lifecycle_class.call_args.args[1]
                self.assertEqual("--enable-thinking" in child_command, expected)

    def _wrapper_arguments(self, root: Path, **overrides) -> argparse.Namespace:
        """Build a complete wrapper argument set, so a test states only its point."""
        arguments = argparse.Namespace(
            task="question", resume=None, execute=None, interpret=None,
            no_interpret=False, model="served-model",
            interpret_model=None,
            base_url="https://model.example/v1", api_key="key", root=str(root),
            results=None, trajectories="trajectories", status="status",
            server_script="agent/model_server.sh", model_server_manifest=None,
            poll_seconds=1.0,
            benchmark_timeout_seconds=0.0, unschedulable_timeout_seconds=0.0,
            server_retry_seconds=1.0,
            server_start_attempts=1, attempts=1, followups=0, temperature=0.0,
            max_tokens=1024, catalog="contracts/contract_catalog.yml",
            environment="dev/catalog/environment.yml", method="", inbox="inbox",
            dry_run=True, enable_thinking=False, allow_parallel_runs=False,
            baseline=False, replicas=1,
        )
        for name, value in overrides.items():
            setattr(arguments, name, value)
        return arguments

    def _run_main(self, arguments: argparse.Namespace, environment: dict[str, str]) -> int:
        """Run the wrapper's ``main`` with everything below the argument check stubbed."""
        parser = mock.Mock()
        parser.parse_args.return_value = arguments
        lifecycle = mock.Mock()
        lifecycle.run.return_value = Path(arguments.root) / "run"
        with (
            mock.patch.object(lifecycle_module, "load_dotenv"),
            mock.patch.object(lifecycle_module, "_install_signal_handlers"),
            mock.patch.object(lifecycle_module, "_parser", return_value=parser),
            mock.patch.object(lifecycle_module, "ModelServer"),
            mock.patch.object(lifecycle_module, "AgentLifecycle", return_value=lifecycle),
            mock.patch.dict(os.environ, environment, clear=False),
        ):
            return lifecycle_module.main()

    def test_a_misspelled_model_server_owner_is_refused(self) -> None:
        """Only two answers exist, and guessing at a third changes the lifecycle."""
        with tempfile.TemporaryDirectory() as temporary:
            code = self._run_main(
                self._wrapper_arguments(Path(temporary)),
                {"AGENT_MODEL_SERVER": "bundeled"},
            )

        self.assertEqual(code, 2)

    def test_allow_parallel_runs_forwards_to_the_child_only_when_set(self) -> None:
        """Parallel lifecycles need every phase's agent to accept a busy cluster."""
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            (root / "run").mkdir()
            for enabled in (False, True):
                parser = mock.Mock()
                parser.parse_args.return_value = self._wrapper_arguments(
                    root, allow_parallel_runs=enabled)
                lifecycle = mock.Mock()
                lifecycle.run.return_value = root / "run"
                with (
                    mock.patch.object(lifecycle_module, "load_dotenv"),
                    mock.patch.object(lifecycle_module, "_install_signal_handlers"),
                    mock.patch.object(lifecycle_module, "_parser", return_value=parser),
                    mock.patch.object(lifecycle_module, "ModelServer"),
                    mock.patch.object(
                        lifecycle_module, "AgentLifecycle", return_value=lifecycle,
                    ) as lifecycle_class,
                ):
                    self.assertEqual(lifecycle_module.main(), 0)
                    child_command = lifecycle_class.call_args.args[1]
                self.assertEqual("--allow-parallel-runs" in child_command, enabled)

    def test_temperature_forwards_to_the_child_only_when_given(self) -> None:
        """Without one, the model server's default applies; zero stays zero."""
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            (root / "run").mkdir()
            for given, expected in ((None, None), (0.0, "0.0"), (0.6, "0.6")):
                parser = mock.Mock()
                parser.parse_args.return_value = self._wrapper_arguments(
                    root, temperature=given)
                lifecycle = mock.Mock()
                lifecycle.run.return_value = root / "run"
                with (
                    mock.patch.object(lifecycle_module, "load_dotenv"),
                    mock.patch.object(lifecycle_module, "_install_signal_handlers"),
                    mock.patch.object(lifecycle_module, "_parser", return_value=parser),
                    mock.patch.object(lifecycle_module, "ModelServer"),
                    mock.patch.object(
                        lifecycle_module, "AgentLifecycle", return_value=lifecycle,
                    ) as lifecycle_class,
                ):
                    self.assertEqual(lifecycle_module.main(), 0)
                    child_command = lifecycle_class.call_args.args[1]
                if expected is None:
                    self.assertNotIn("--temperature", child_command)
                else:
                    index = child_command.index("--temperature")
                    self.assertEqual(child_command[index + 1], expected)

    def test_the_temperature_flag_defaults_to_none(self) -> None:
        """No --temperature leaves the choice to the model server."""
        self.assertIsNone(lifecycle_module._parser().parse_args(["--task", "q"]).temperature)

    def test_a_shared_server_tells_the_switch_script_so(self) -> None:
        """The script must not replace another lifecycle's model pod."""
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            (root / "run").mkdir()
            parser = mock.Mock()
            parser.parse_args.return_value = self._wrapper_arguments(root)
            lifecycle = mock.Mock()
            lifecycle.run.return_value = root / "run"
            seen: list[str | None] = []

            def build(*_args, **_kwargs) -> mock.Mock:
                seen.append(os.environ.get("MODEL_SERVER_SHARED"))
                return lifecycle

            with (
                mock.patch.object(lifecycle_module, "load_dotenv"),
                mock.patch.object(lifecycle_module, "_install_signal_handlers"),
                mock.patch.object(lifecycle_module, "_parser", return_value=parser),
                mock.patch.object(lifecycle_module, "ModelServer") as server_class,
                mock.patch.object(lifecycle_module, "AgentLifecycle", side_effect=build),
                mock.patch.dict(os.environ, {"AGENT_MODEL_SERVER": "shared"}),
            ):
                os.environ.pop("MODEL_SERVER_SHARED", None)
                self.assertEqual(lifecycle_module.main(), 0)

        self.assertEqual(seen, ["1"])
        self.assertTrue(server_class.call_args.kwargs["shared"])

    def test_every_model_server_owner_is_accepted(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            for owner in ("bundled", "shared", "external"):
                (Path(temporary) / "run").mkdir(exist_ok=True)
                code = self._run_main(
                    self._wrapper_arguments(Path(temporary)),
                    {"AGENT_MODEL_SERVER": owner},
                )
                self.assertEqual(code, 0, owner)

    def test_a_handbook_path_that_names_no_file_is_refused(self) -> None:
        """A typo would otherwise silently run the ablation's other arm."""
        with tempfile.TemporaryDirectory() as temporary:
            code = self._run_main(
                self._wrapper_arguments(
                    Path(temporary), method="agent/experiment_design_handbok.md",
                ),
                {"AGENT_MODEL_SERVER": "bundled"},
            )

        self.assertEqual(code, 2)

    def test_an_empty_handbook_path_still_designs_without_one(self) -> None:
        """Empty is the deliberate no-handbook arm and stays legal."""
        with tempfile.TemporaryDirectory() as temporary:
            (Path(temporary) / "run").mkdir()
            code = self._run_main(
                self._wrapper_arguments(Path(temporary), method=""),
                {"AGENT_MODEL_SERVER": "bundled"},
            )

        self.assertEqual(code, 0)

    def test_controller_job_has_durable_state_and_retry_semantics(self) -> None:
        documents = list(yaml.safe_load_all(
            CONTROLLER_MANIFEST.read_text(encoding="utf-8")
        ))
        job = next(document for document in documents if document.get("kind") == "Job")
        pod = job["spec"]["template"]["spec"]

        self.assertEqual(pod["restartPolicy"], "OnFailure")
        self.assertEqual(pod["serviceAccountName"], "agent-lifecycle")
        self.assertNotIn("activeDeadlineSeconds", job["spec"])
        self.assertEqual(
            pod["volumes"][0]["persistentVolumeClaim"]["claimName"],
            "agent-lifecycle-state",
        )

    def test_controller_writes_rotating_in_cluster_credentials(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            account = root / "account"
            account.mkdir()
            (account / "ca.crt").write_text("certificate", encoding="utf-8")
            (account / "token").write_text("token", encoding="utf-8")
            destination = root / "kubeconfig.yml"

            _write_in_cluster_kubeconfig(
                destination, "research", "kubernetes.default.svc", "443", account
            )

            configuration = yaml.safe_load(destination.read_text(encoding="utf-8"))
            self.assertEqual(
                configuration["contexts"][0]["context"]["namespace"], "research"
            )
            self.assertEqual(
                configuration["users"][0]["user"]["tokenFile"],
                str(account / "token"),
            )

    def test_controller_forwards_attempts_and_max_tokens_only_when_set(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            (root / "input").mkdir()
            (root / "input" / "task.txt").write_text("question\n", encoding="utf-8")
            base_environment = {
                "AGENT_ROOT": str(root), "AGENT_STATE_ROOT": str(root / "state"),
                "AGENT_INPUT_DIRECTORY": str(root / "input"),
                "AGENT_LIFECYCLE_ID": "run", "POD_NAMESPACE": "research",
                "KUBERNETES_SERVICE_HOST": "10.0.0.1", "AGENT_MODEL": "model",
            }

            def command_for(extra: dict[str, str]) -> list[str]:
                with mock.patch.dict(os.environ, {**base_environment, **extra}, clear=True), \
                        mock.patch.object(controller_module, "_write_in_cluster_kubeconfig"), \
                        mock.patch.object(controller_module, "_write_runtime_cluster_config"), \
                        mock.patch.object(controller_module, "_refresh_environment"), \
                        mock.patch.object(controller_module.os, "execv") as execv:
                    controller_module.main()
                return execv.call_args.args[1]

            configured = command_for({"AGENT_ATTEMPTS": "10", "AGENT_MAX_TOKENS": "65536"})
            self.assertEqual(configured[configured.index("--attempts") + 1], "10")
            self.assertEqual(configured[configured.index("--max-tokens") + 1], "65536")

            defaulted = command_for({})
            self.assertNotIn("--attempts", defaulted)
            self.assertNotIn("--max-tokens", defaulted)

    def test_controller_injects_namespace_context_and_result_root(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            source = root / "source.config"
            destination = root / "cluster.config"
            source.write_text(
                repr({
                    "benchmarker": {"resultfolder": "/old"},
                    "credentials": {"k8s": {"context": {
                        "portable": {
                            "namespace": "old",
                            "port": 9091,
                            "storage_classes": ["shared"],
                        },
                    }}},
                }),
                encoding="utf-8",
            )

            _write_runtime_cluster_config(
                source, destination, "research", root / "results", "portable"
            )

            configuration = ast.literal_eval(destination.read_text(encoding="utf-8"))
            context = configuration["credentials"]["k8s"]["context"]
            self.assertEqual(list(context), ["agent-in-cluster"])
            self.assertEqual(context["agent-in-cluster"]["namespace"], "research")
            self.assertEqual(
                configuration["benchmarker"]["resultfolder"], str(root / "results")
            )

    def test_controller_recovers_submission_recorded_before_phase_outcome(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            trajectories = root / "trajectories"
            statuses = root / "status"
            run = trajectories / "run"
            phase = run / "phases" / "01-design"
            phase.mkdir(parents=True)
            statuses.mkdir()
            (run / "trajectory.jsonl").write_text(
                json.dumps({"type": "meta", "phase": "design"}) + "\n",
                encoding="utf-8",
            )
            specification = phase / "submitted-experiment.yml"
            specification.write_text("mode: run\n", encoding="utf-8")
            (statuses / "42.json").write_text(json.dumps({
                "code": "42",
                "spec": str(specification),
            }), encoding="utf-8")

            resumable = _latest_resumable(trajectories, statuses)

            self.assertEqual(resumable, run)
            recovered = _events(run)[-1]
            self.assertEqual(recovered["code"], "42")
            self.assertTrue(recovered["recovered_after_restart"])

    def test_controller_resumes_bexhoma_with_same_code_after_pod_restart(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            run = root / "trajectories" / "run"
            phase = run / "phases" / "01-design"
            statuses = root / "status"
            results = root / "results"
            phase.mkdir(parents=True)
            statuses.mkdir()
            results.mkdir()
            specification = phase / "submitted-experiment.yml"
            catalog = phase / "submitted-contract_catalog.yml"
            log = phase / "bexhoma.log"
            specification.write_text("mode: run\n", encoding="utf-8")
            catalog.write_text("catalog_contract_version: 1.0.0\n", encoding="utf-8")
            log.write_text("first process\n", encoding="utf-8")
            (run / "trajectory.jsonl").write_text(
                json.dumps({"type": "meta", "phase": "design"}) + "\n"
                + json.dumps({"type": "outcome", "code": "42"}) + "\n",
                encoding="utf-8",
            )
            status_file = statuses / "42.json"
            status_file.write_text(json.dumps({
                "code": "42",
                "state": "running",
                "pid": 99,
                "spec": str(specification),
                "results": str(results / "42"),
                "log": str(log),
                "provenance": {"contract_catalog.yml": str(catalog)},
            }), encoding="utf-8")
            process = mock.Mock(pid=1234)

            with mock.patch(
                "agent.lifecycle_controller.subprocess.Popen", return_value=process
            ) as launch:
                _resume_benchmark_orchestrator(run, statuses, results, root)

            command = launch.call_args.args[0]
            self.assertEqual(command[-2:], ["--experiment-code", "42"])
            self.assertEqual(command[command.index("--catalog") + 1], str(catalog))
            persisted = json.loads(status_file.read_text(encoding="utf-8"))
            self.assertEqual(persisted["pid"], 1234)
            self.assertTrue(persisted["resumed_after_controller_restart"])
            self.assertIn("resuming BeXhoma", log.read_text(encoding="utf-8"))

    def test_the_handbook_is_one_switch_from_the_wrapper_to_the_agent(self) -> None:
        """The ablation needs the handbook off without editing any file."""
        with mock.patch.dict(os.environ, {}, clear=False):
            os.environ.pop("AGENT_METHOD", None)
            default = _parser().parse_args(["--task", "q"])
        self.assertEqual(default.method, "agent/handbook/handbook.md")

        without = _parser().parse_args(["--task", "q", "--method", ""])
        self.assertEqual(without.method, "")

        with mock.patch.dict(os.environ, {"AGENT_METHOD": ""}):
            from_environment = _parser().parse_args(["--task", "q"])
        self.assertEqual(from_environment.method, "")

    def test_enable_thinking_defaults_off_and_follows_its_env_var(self) -> None:
        """The wrapper must accept the same flag the direct agent CLI takes."""
        with mock.patch.dict(os.environ, {}, clear=False):
            os.environ.pop("AGENT_ENABLE_THINKING", None)
            self.assertFalse(_parser().parse_args(["--task", "q"]).enable_thinking)

        with mock.patch.dict(os.environ, {"AGENT_ENABLE_THINKING": "true"}):
            arguments = _parser().parse_args(["--task", "q"])
        self.assertTrue(arguments.enable_thinking)

    def test_the_wrapper_defaults_to_three_validation_attempts(self) -> None:
        """The wrapper must pass the direct agent CLI's retry budget unchanged."""
        arguments = _parser().parse_args(["--task", "q"])

        self.assertEqual(arguments.attempts, 3)

    def test_model_manifest_accepts_h200_or_b200(self) -> None:
        expressions = _model_pod()["spec"]["affinity"]["nodeAffinity"][
            "requiredDuringSchedulingIgnoredDuringExecution"
        ]["nodeSelectorTerms"][0]["matchExpressions"]

        self.assertIn(
            {"key": "gpu", "operator": "In", "values": ["h200", "b200"]},
            expressions,
        )

    def test_model_pod_releases_the_gpu_when_it_is_left_idle(self) -> None:
        """The GPU must come back even when no wrapper is there to hand it back."""
        pod = _model_pod()
        container = pod["spec"]["containers"][0]
        environment = {entry["name"]: entry["value"] for entry in container["env"]}

        # Always would restart the pod the moment the watchdog ended it.
        self.assertEqual(pod["spec"]["restartPolicy"], "OnFailure")
        self.assertEqual(
            _model_job()["metadata"]["annotations"][
                "bexhoma.local/model-server-generation"],
            "idle-watchdog-v5",
        )
        self.assertGreater(int(environment["IDLE_SHUTDOWN_SECONDS"]), 0)
        self.assertGreater(int(environment["IDLE_POLL_SECONDS"]), 0)
        # The shell has to survive the server launch to be able to watch it.
        self.assertIn("VLLM_PID=$!", container["args"][0])

    def test_a_finished_model_server_is_removed_by_kubernetes(self) -> None:
        """A Completed pod must not linger once the watchdog has ended it."""
        job = _model_job()

        self.assertGreater(job["spec"]["ttlSecondsAfterFinished"], 0)
        # The Service finds the Job's pod, whose name is generated, by label.
        service = next(
            document for document in yaml.safe_load_all(
                MANIFEST.read_text(encoding="utf-8"))
            if document.get("kind") == "Service")
        labels = _model_pod()["metadata"]["labels"]
        for key, value in service["spec"]["selector"].items():
            self.assertEqual(labels[key], value)

    @unittest.skipIf(sys.platform == "win32", "needs a POSIX bash")
    def test_model_pod_startup_script_is_valid_shell(self) -> None:
        """This script only ever runs in-cluster, so syntax is checked here."""
        script = _model_pod()["spec"]["containers"][0]["args"][0]
        with tempfile.NamedTemporaryFile("w", suffix=".sh") as handle:
            handle.write(script)
            handle.flush()
            checked = subprocess.run(
                ["bash", "-n", handle.name], capture_output=True, text=True)

        self.assertEqual(checked.returncode, 0, checked.stderr)

    @unittest.skipIf(sys.platform == "win32", "needs a POSIX bash")
    def test_exact_pod_watchdog_stops_only_after_observed_activity_goes_idle(self) -> None:
        """Exercise the shipped loop with long and between-poll request signals."""
        watchdog = _watchdog_script()
        loop = watchdog[watchdog.index("idle_seconds=0"):]
        readings = self.root / "readings.txt"
        readings.write_text("0 0.000\n1 0.000\n0 1.000\n0 1.000\n0 1.000\n")
        position = self.root / "position.txt"
        position.write_text("1\n")
        script = f"""\
set -euo pipefail
IDLE_SHUTDOWN_SECONDS=2
IDLE_POLL_SECONDS=1
SHUTDOWN_GRACE_SECONDS=1
sleep() {{ :; }}
python3 -c 'import time; time.sleep(30)' &
VLLM_PID=$!
probe_activity() {{
    position=$(cat {position})
    sed -n "${{position}}p" {readings}
    echo $((position + 1)) > {position}
}}
{loop}
"""

        result = subprocess.run(
            ["bash", "-c", script], capture_output=True, text=True, timeout=10)

        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertGreaterEqual(int(position.read_text()), 6)
        self.assertIn("releasing the GPU", result.stdout)
        self.assertIn("kill -KILL", _watchdog_script())

    @unittest.skipIf(sys.platform == "win32", "needs a POSIX bash")
    def test_watchdog_fails_open_without_both_metric_classes(self) -> None:
        """Incomplete telemetry must not be treated as proof that the pod is idle."""
        metrics = self.root / "metrics.txt"
        metrics.write_text(
            'vllm:num_requests_running{model_name="test"} 0\n'
            'vllm:num_requests_waiting{model_name="test"} 0\n')

        result = subprocess.run(
            ["python3", "-c", _probe_program(), str(metrics)],
            capture_output=True, text=True, timeout=10)

        self.assertEqual(result.returncode, 1)
        self.assertIn("incomplete vLLM request metrics", result.stderr)

    @unittest.skipIf(sys.platform == "win32",
                     "os.kill(SIGTERM) terminates the process on Windows instead of calling the handler")
    def test_termination_signal_still_stops_the_model_server(self) -> None:
        """A polite kill must release the GPU, not strand it as the default would."""
        class _Signalled(_Lifecycle):
            def _invoke_agent(self, phase, task=None, source=None):
                os.kill(os.getpid(), signal.SIGTERM)
                raise AssertionError("the signal did not interrupt the phase")

        lifecycle = _Signalled(self.config, ["agent"], self.server, runs=[])
        previous = signal.getsignal(signal.SIGTERM)
        _install_signal_handlers()
        try:
            with self.assertRaisesRegex(LifecycleError, "SIGTERM"):
                lifecycle.run("question")
        finally:
            signal.signal(signal.SIGTERM, previous)

        self.assertEqual(self.server.actions, ["up", "down"])

    def setUp(self) -> None:
        self.temporary = tempfile.TemporaryDirectory()
        self.root = Path(self.temporary.name).resolve()
        self.trajectories = self.root / "trajectories"
        self.results = self.root / "results"
        self.status = self.root / "status"
        self.inbox = self.root / "inbox"
        for path in (self.trajectories, self.results, self.status, self.inbox):
            path.mkdir()
        self.config = LifecycleConfig(
            root=self.root,
            trajectories=self.trajectories,
            results=self.results,
            status=self.status,
            inbox=self.inbox,
            server_script=self.root / "server.sh",
            poll_seconds=0.001,
        )
        self.server = _Server()
        # No test may ask a real cluster about the model server.
        facts = mock.patch.object(lifecycle_module, "_model_server_facts",
                                  return_value={"pod": None})
        facts.start()
        self.addCleanup(facts.stop)

    def tearDown(self) -> None:
        self.temporary.cleanup()

    def _report(self, code: str) -> None:
        report = self.results / code / "report" / "index.md"
        report.parent.mkdir(parents=True)
        report.write_text("done\n", encoding="utf-8")

    def test_server_is_off_during_benchmark_and_after_final_verdict(self) -> None:
        design = _trajectory(
            self.trajectories / "1", "design", code="101", summary="submitted")
        final = _trajectory(
            self.trajectories / "2", "interpret", code=None,
            summary="final answer", phase_complete=True)
        self._report("101")
        lifecycle = _Lifecycle(
            self.config, ["agent"], self.server, runs=[design, final])

        result = lifecycle.run("question")

        self.assertEqual(result, design)
        self.assertEqual(self.server.actions, ["up", "down", "up", "down"])
        self.assertEqual(lifecycle.invocations, [("design", None), ("interpret", design)])

    def _server_events(self, run: Path) -> list[dict]:
        events = [json.loads(line) for line in (run / "trajectory.jsonl").read_text().splitlines()]
        return [event for event in events if event["type"] == "model_server"]

    def test_server_starts_and_stops_are_recorded_in_the_trajectory(self) -> None:
        """Each start and stop says where the server ran and how long it was online."""
        design = _trajectory(
            self.trajectories / "1", "design", code="101", summary="submitted")
        final = _trajectory(
            self.trajectories / "2", "interpret", code=None,
            summary="final answer", phase_complete=True)
        self._report("101")
        read = []
        facts = {"pod": "model-abc", "node": "gpu-node", "pod_ready_at": "2026-01-01T00:00:00Z",
                 "gpu": {"product": "NVIDIA-A100-80GB-PCIe"}, "vllm_version": "0.27.0"}
        lifecycle = _Lifecycle(
            self.config, ["agent"], self.server, runs=[design, final],
            server_base_url="http://localhost:8001/v1",
            server_facts=lambda base_url: read.append(base_url) or dict(facts))

        lifecycle.run("question")

        events = self._server_events(design)
        self.assertEqual([event["action"] for event in events], ["up", "down", "up", "down"])
        # The first start precedes the design phase and is written once it exists.
        lines = (design / "trajectory.jsonl").read_text().splitlines()
        self.assertEqual(json.loads(lines[2])["action"], "up")
        up, down = events[0], events[1]
        self.assertEqual(up["owner"], "bundled")
        self.assertEqual(up["attempts"], 1)
        self.assertEqual(up["gpu"]["product"], "NVIDIA-A100-80GB-PCIe")
        self.assertIsInstance(up["startup_seconds"], int)
        self.assertTrue(down["stopped"])
        self.assertEqual(down["node"], "gpu-node")
        self.assertGreater(down["online_seconds"], 0)
        # Only a start asks the server for its version; a stop reads facts only.
        self.assertEqual(read, ["http://localhost:8001/v1", None] * 2)

    def test_a_stop_without_a_recorded_start_is_not_recorded(self) -> None:
        """The cleanup stop after the benchmark's stop adds no second down event."""
        design = _trajectory(
            self.trajectories / "1", "design", code="101", summary="submitted")
        lifecycle = _Lifecycle(self.config, ["agent"], self.server, runs=[design],
                               server_facts=lambda _url: {"pod": None})
        lifecycle._set_investigation(design)

        lifecycle._stop_server()

        self.assertEqual(self.server.actions, ["down"])
        self.assertEqual(self._server_events(design), [])

    def test_a_shared_server_left_running_is_recorded_as_not_stopped(self) -> None:
        design = _trajectory(
            self.trajectories / "1", "design", code="101", summary="submitted")
        self.server.shared = True
        lifecycle = _Lifecycle(self.config, ["agent"], self.server, runs=[design],
                               server_facts=lambda _url: {"pod": "model-abc"})
        lifecycle._set_investigation(design)

        lifecycle._start_server()
        lifecycle._stop_server()

        up, down = self._server_events(design)
        self.assertEqual((up["owner"], down["owner"]), ("shared", "shared"))
        self.assertFalse(down["stopped"])
        self.assertNotIn("online_seconds", down)

    def test_an_external_server_is_not_recorded(self) -> None:
        design = _trajectory(
            self.trajectories / "1", "design", code="101", summary="submitted")
        self.server.bundled = False
        lifecycle = _Lifecycle(self.config, ["agent"], self.server, runs=[design],
                               server_facts=lambda _url: {"pod": "model-abc"})
        lifecycle._set_investigation(design)

        lifecycle._start_server()
        lifecycle._stop_server()

        self.assertEqual(self._server_events(design), [])

    def test_failing_facts_are_recorded_and_do_not_stop_the_run(self) -> None:
        design = _trajectory(
            self.trajectories / "1", "design", code="101", summary="submitted")

        def broken(_url):
            raise RuntimeError("no cluster")

        lifecycle = _Lifecycle(self.config, ["agent"], self.server, runs=[design],
                               server_facts=broken)
        lifecycle._set_investigation(design)

        lifecycle._start_server()

        (up,) = self._server_events(design)
        self.assertEqual(up["facts_error"], "RuntimeError: no cluster")

    def test_the_stop_records_the_sampling_the_server_applied(self) -> None:
        """Read from the request log since the start answered, before the pod is gone."""
        design = _trajectory(
            self.trajectories / "1", "design", code="101", summary="submitted")
        read = []

        def sampling(pod, container, since):
            read.append((pod, container, since, list(self.server.actions)))
            return {"since": since, "requests": 3, "settings": [{"temperature": 1.0,
                                                                  "requests": 3}]}

        lifecycle = _Lifecycle(self.config, ["agent"], self.server, runs=[design],
                               server_facts=lambda _url: {"pod": "model-abc",
                                                          "container": "vllm"},
                               server_sampling=sampling)
        lifecycle._set_investigation(design)

        lifecycle._start_server()
        lifecycle._stop_server()

        up, down = self._server_events(design)
        self.assertNotIn("sampling", up)
        self.assertEqual(down["sampling"]["settings"], [{"temperature": 1.0, "requests": 3}])
        # Read while the server still ran, from the time its start answered.
        self.assertEqual(read, [("model-abc", "vllm", up["answered_at"], ["up"])])

    def test_no_pod_or_a_failing_read_records_no_count(self) -> None:
        design = _trajectory(
            self.trajectories / "1", "design", code="101", summary="submitted")

        def broken(*_arguments):
            raise RuntimeError("no log")

        for facts, expected in (({"pod": None}, None),
                                ({"pod": "model-abc"}, None),
                                ({"pod": "model-abc", "container": "vllm"},
                                 {"error": "RuntimeError: no log"})):
            with self.subTest(facts=facts):
                lifecycle = _Lifecycle(self.config, ["agent"], self.server, runs=[design],
                                       server_facts=lambda _url, facts=facts: dict(facts),
                                       server_sampling=broken)
                lifecycle._set_investigation(design)
                lifecycle._start_server()
                lifecycle._stop_server()
                down = self._server_events(design)[-1]
                self.assertEqual(down.get("sampling"), expected)

    def test_baseline_phase_runs_before_design_and_is_linked_from_it(self) -> None:
        """The bare-model answer is its own investigation, referenced by the design."""
        baseline = _trajectory(
            self.trajectories / "0", "baseline", code=None,
            summary="a direct answer", phase_complete=True)
        design = _trajectory(
            self.trajectories / "1", "design", code="101", summary="submitted")
        final = _trajectory(
            self.trajectories / "2", "interpret", code=None,
            summary="final answer", phase_complete=True)
        self._report("101")
        lifecycle = _Lifecycle(
            self.config, ["agent"], self.server,
            runs=[baseline, design, final], baseline=True)

        result = lifecycle.run("question")

        self.assertEqual(result, design)
        self.assertEqual(
            lifecycle.invocations,
            [("baseline", None), ("design", None), ("interpret", design)],
        )
        events = [
            json.loads(line)
            for line in (design / "trajectory.jsonl").read_text().splitlines()
        ]
        link = next(event for event in events if event["type"] == "baseline")
        self.assertEqual(link["run"], str(baseline))
        self.assertEqual(link["answer"], str(baseline / "answer.md"))

    def test_a_failed_baseline_phase_does_not_stop_the_investigation(self) -> None:
        """The baseline is a comparison point; losing it must not lose the run."""
        design = _trajectory(
            self.trajectories / "1", "design", code="101", summary="submitted")
        final = _trajectory(
            self.trajectories / "2", "interpret", code=None,
            summary="final answer", phase_complete=True)
        self._report("101")

        class _BaselineFails(_Lifecycle):
            def _invoke_agent(self, phase, task=None, source=None):
                if phase == "baseline":
                    self.invocations.append((phase, source))
                    raise LifecycleError("baseline phase failed with exit code 1")
                return super()._invoke_agent(phase, task, source)

        lifecycle = _BaselineFails(
            self.config, ["agent"], self.server, runs=[design, final], baseline=True)

        result = lifecycle.run("question")

        self.assertEqual(result, design)
        self.assertEqual(
            lifecycle.invocations,
            [("baseline", None), ("design", None), ("interpret", design)],
        )

    def test_baseline_defaults_off_and_can_be_switched_on(self) -> None:
        with mock.patch.dict(os.environ, {"AGENT_BASELINE": ""}, clear=False):
            self.assertFalse(_parser().parse_args(["--task", "q"]).baseline)
            self.assertFalse(
                _parser().parse_args(["--task", "q", "--no-baseline"]).baseline
            )
            self.assertTrue(
                _parser().parse_args(["--task", "q", "--baseline"]).baseline
            )

    def test_an_endpoint_we_do_not_host_is_chained_without_being_switched(self) -> None:
        """A hosted API or a running Ollama needs the phase chain, not a server switch."""
        design = _trajectory(
            self.trajectories / "1", "design", code="101", summary="submitted")
        final = _trajectory(
            self.trajectories / "2", "interpret", code=None,
            summary="final answer", phase_complete=True)
        self._report("101")
        server = ModelServer(self.config.server_script, bundled=False)
        lifecycle = _Lifecycle(self.config, ["agent"], server, runs=[design, final])

        with mock.patch("agent.lifecycle.subprocess.run") as run_command:
            result = lifecycle.run("question")

        self.assertEqual(result, design)
        self.assertEqual(
            lifecycle.invocations, [("design", None), ("interpret", design)])
        run_command.assert_not_called()

    def test_a_design_that_never_submitted_is_a_failure_not_a_verdict(self) -> None:
        """Running out of validation attempts must not be reported as an answer."""
        design = _trajectory(
            self.trajectories / "1", "design", code=None,
            summary="I designed an experiment but the catalog refused it")
        lifecycle = _Lifecycle(self.config, ["agent"], self.server, runs=[design])

        with self.assertRaisesRegex(LifecycleError, "neither a submitted benchmark"):
            lifecycle.run("question")

    def test_a_dry_run_still_ends_at_a_validated_design(self) -> None:
        """With no benchmark to wait for, the validated design is the whole run."""
        design = _trajectory(
            self.trajectories / "1", "design", code=None, summary="validated")
        lifecycle = _Lifecycle(
            self.config, ["agent", "--dry-run"], self.server, runs=[design])

        self.assertEqual(lifecycle.run("question"), design)

    def test_who_owns_the_endpoint_decides_whether_the_switch_runs(self) -> None:
        """.env chooses the backend, so it also decides whether a server is switched."""
        commands: list[list[str]] = []

        def record(command: list[str], check: bool) -> subprocess.CompletedProcess:
            commands.append(command)
            return subprocess.CompletedProcess(command, 0)

        ModelServer(self.config.server_script, run_command=record).switch("up")
        ModelServer(
            self.config.server_script, bundled=False, run_command=record).switch("up")

        self.assertEqual(
            commands, [["bash", str(self.config.server_script), "up"]])

    def test_a_shared_server_is_started_but_never_stopped(self) -> None:
        """Another lifecycle may still be using it; its idle watchdog stops it."""
        design = _trajectory(
            self.trajectories / "1", "design", code="101", summary="submitted")
        final = _trajectory(
            self.trajectories / "2", "interpret", code=None,
            summary="final answer", phase_complete=True)
        self._report("101")
        commands: list[list[str]] = []

        def record(command: list[str], check: bool) -> subprocess.CompletedProcess:
            commands.append(command)
            return subprocess.CompletedProcess(command, 0)

        server = ModelServer(self.config.server_script, run_command=record, shared=True)
        lifecycle = _Lifecycle(self.config, ["agent"], server, runs=[design, final])

        lifecycle.run("question")

        self.assertEqual(
            [command[-1] for command in commands], ["up", "up"])

    def test_a_powershell_switch_script_is_run_through_powershell(self) -> None:
        """A Windows workstation has no bash, so a .ps1 switch uses powershell."""
        commands: list[list[str]] = []

        def record(command: list[str], check: bool) -> subprocess.CompletedProcess:
            commands.append(command)
            return subprocess.CompletedProcess(command, 0)

        script = self.root / "model_server.ps1"
        ModelServer(script, run_command=record).switch("down")

        self.assertEqual(
            commands,
            [["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass",
              "-File", str(script), "down"]])

    def test_followup_repeats_the_off_wait_on_cycle(self) -> None:
        design = _trajectory(
            self.trajectories / "1", "design", code="101", summary="submitted")
        followup = _trajectory(
            self.trajectories / "2", "interpret", code="102",
            summary="follow-up submitted", phase_complete=True)
        final = _trajectory(
            self.trajectories / "3", "interpret", code=None,
            summary="final answer", phase_complete=True)
        self._report("101")
        self._report("102")
        lifecycle = _Lifecycle(
            self.config, ["agent"], self.server, runs=[design, followup, final])

        lifecycle.run("question")

        self.assertEqual(
            self.server.actions, ["up", "down", "up", "down", "up", "down"])
        self.assertEqual(lifecycle.invocations[-1], ("interpret", design))

    def test_an_authored_followup_that_was_not_submitted_is_retried(self) -> None:
        """A validated follow-up whose submission the cluster refused -- a stale
        run lock did exactly this on 2026-09-22 -- must be attempted again
        rather than ending the investigation with no verdict."""
        design = _trajectory(
            self.trajectories / "1", "design", code="101", summary="submitted")
        refused = _trajectory(
            self.trajectories / "2", "interpret", code=None,
            validated_path="inbox/followup.yml", summary="could not submit")
        submitted = _trajectory(
            self.trajectories / "3", "interpret", code="102",
            summary="follow-up submitted", phase_complete=True)
        final = _trajectory(
            self.trajectories / "4", "interpret", code=None,
            summary="final answer", phase_complete=True)
        self._report("101")
        self._report("102")
        lifecycle = _Lifecycle(self.config, ["agent"], self.server,
                               runs=[design, refused, submitted, final])

        lifecycle.run("question")

        self.assertEqual([phase for phase, _ in lifecycle.invocations],
                         ["design", "interpret", "interpret", "interpret"])

    def test_a_followup_refused_again_and_again_ends_the_run(self) -> None:
        """The retry is bounded, so a permanently refused follow-up reports a
        failure instead of looping."""
        design = _trajectory(
            self.trajectories / "1", "design", code="101", summary="submitted")
        refusals = [
            _trajectory(self.trajectories / str(index), "interpret", code=None,
                        validated_path="inbox/followup.yml", summary="could not submit")
            for index in range(2, 6)
        ]
        self._report("101")
        lifecycle = _Lifecycle(self.config, ["agent"], self.server,
                               runs=[design, *refusals])

        with self.assertRaises(lifecycle_module.LifecycleError):
            lifecycle.run("question")

    def test_resume_does_not_start_model_before_waiting_for_active_benchmark(self) -> None:
        design = _trajectory(
            self.trajectories / "1", "design", code="101", summary="submitted")
        final = _trajectory(
            self.trajectories / "2", "interpret", code=None,
            summary="final answer", phase_complete=True)
        self._report("101")
        lifecycle = _Lifecycle(
            self.config, ["agent"], self.server, runs=[final])

        lifecycle.run(None, resume=design)

        self.assertEqual(self.server.actions, ["down", "up", "down"])

    def test_result_directory_comes_from_what_the_agent_recorded(self) -> None:
        """The wrapper must not need its own copy of where results land."""
        elsewhere = self.root / "somewhere-else" / "101"
        (self.status / "101.json").write_text(
            json.dumps({"code": "101", "results": str(elsewhere)}), encoding="utf-8")
        config = LifecycleConfig(**{**self.config.__dict__, "results": None})
        lifecycle = _Lifecycle(config, ["agent"], self.server, runs=[])

        located = lifecycle._result_directory("101", self.status / "101.json")

        self.assertEqual(located, elsewhere)

    def test_result_directory_without_any_source_is_an_error(self) -> None:
        """Silence here would mean polling a path nobody ever writes to."""
        config = LifecycleConfig(**{**self.config.__dict__, "results": None})
        lifecycle = _Lifecycle(config, ["agent"], self.server, runs=[])

        with self.assertRaisesRegex(LifecycleError, "cannot locate results"):
            lifecycle._result_directory("101", self.status / "missing.json")

    def test_failed_benchmark_still_leaves_server_down(self) -> None:
        design = _trajectory(
            self.trajectories / "1", "design", code="101", summary="submitted")
        (self.status / "101.json").write_text(
            json.dumps({"state": "failed"}), encoding="utf-8")
        lifecycle = _Lifecycle(
            self.config, ["agent"], self.server, runs=[], sleep=lambda _: None)

        with self.assertRaisesRegex(LifecycleError, "marked failed"):
            lifecycle.run(None, resume=design)

        self.assertEqual(self.server.actions, ["down", "down"])
        self.assertEqual(lifecycle.cleaned_codes, ["101"])

    def test_a_finished_benchmark_is_recorded_as_finished(self) -> None:
        """Nothing else in a sequential run corrects the state written at submission."""
        status_file = self.status / "101.json"
        status = {"code": "101", "state": "running", "results": str(self.results / "101")}
        status_file.write_text(json.dumps(status), encoding="utf-8")
        self._report("101")
        lifecycle = _Lifecycle(self.config, ["agent"], self.server, runs=[])

        lifecycle._wait_for_report("101")

        self.assertEqual(
            json.loads(status_file.read_text(encoding="utf-8")),
            {**status, "state": "finished"},
        )

    def test_a_benchmark_whose_process_exited_is_recorded_as_failed(self) -> None:
        status_file = self.status / "101.json"
        status_file.write_text(
            json.dumps({"code": "101", "state": "running", "pid": 4242}),
            encoding="utf-8")
        lifecycle = _Lifecycle(
            self.config, ["agent"], self.server, runs=[], sleep=lambda _: None,
            refused_pods=lambda _code: [])

        with (
            mock.patch("agent.lifecycle._pid_alive", return_value=False),
            self.assertRaisesRegex(LifecycleError, "exited before producing"),
        ):
            lifecycle._wait_for_report("101")

        self.assertEqual(
            json.loads(status_file.read_text(encoding="utf-8"))["state"], "failed")

    def test_a_benchmark_stopped_after_it_started_is_recorded_as_stopped(self) -> None:
        """A run that created its result folder and then ended has been stopped."""
        investigation = _trajectory(
            self.trajectories / "1", "design", code="101", summary="submitted")
        study.save(investigation, {"study_id": "1", "status": "running", "experiments": [
            {"code": "101", "role": "initial", "follow_up_of": None}]})
        (self.results / "101").mkdir(parents=True)
        status_file = self.status / "101.json"
        status_file.write_text(json.dumps({
            "code": "101", "state": "running", "pid": 4242,
            "results": str(self.results / "101")}), encoding="utf-8")
        lifecycle = _Lifecycle(
            self.config, ["agent"], self.server, runs=[], sleep=lambda _: None,
            refused_pods=lambda _code: [])
        lifecycle._set_investigation(investigation)

        with (
            mock.patch("agent.lifecycle._pid_alive", return_value=False),
            self.assertRaisesRegex(LifecycleError, "exited before producing"),
        ):
            lifecycle._wait_for_report("101")

        self.assertEqual(
            json.loads(status_file.read_text(encoding="utf-8"))["state"], "stopped")
        self.assertEqual(lifecycle.cleanup_reasons, ["stopped"])
        entry = study.load(investigation)["experiments"][0]
        self.assertEqual(entry["standing"], "stopped")
        self.assertIn("no report", entry["failure"])

    def test_a_benchmark_whose_process_may_still_run_keeps_its_state(self) -> None:
        """While bexhoma may still run, the harness must count the cluster as busy."""
        status_file = self.status / "101.json"
        refusal = ["bexhoma-sut-postgresql-1-101-abc: 0/28 nodes are available"]
        cases = {
            "given up as unschedulable": (
                LifecycleConfig(
                    **{**self.config.__dict__, "unschedulable_timeout_seconds": 900.0}),
                refusal, "unschedulable"),
            "no longer waited for": (
                LifecycleConfig(
                    **{**self.config.__dict__, "benchmark_timeout_seconds": 1.0}),
                [], "timed out"),
        }
        for case, (config, refused, message) in cases.items():
            with self.subTest(case):
                status_file.write_text(
                    json.dumps({"code": "101", "state": "running"}), encoding="utf-8")
                lifecycle = _Lifecycle(
                    config, ["agent"], self.server, runs=[], sleep=lambda _: None,
                    refused_pods=lambda _code, refused=refused: refused)

                with (
                    mock.patch("agent.lifecycle.time.monotonic", side_effect=_clock()),
                    self.assertRaisesRegex(LifecycleError, message),
                ):
                    lifecycle._wait_for_report("101")

                self.assertEqual(
                    json.loads(status_file.read_text(encoding="utf-8"))["state"],
                    "running")

    def test_failed_benchmark_cleanup_uses_the_exact_experiment_code(self) -> None:
        lifecycle = AgentLifecycle(self.config, ["agent"], self.server)

        with mock.patch(
            "agent.lifecycle.subprocess.run",
            return_value=mock.Mock(returncode=0),
        ) as run:
            lifecycle._cleanup_failed_benchmark("101")

        run.assert_called_once_with(
            [sys.executable, "-c", lifecycle_module._MANAGER_ENTRY,
             "stop", "-e", "101"],
            cwd=self.root,
            check=False,
        )

    def test_cleanup_says_how_the_benchmark_ended(self) -> None:
        """A stopped run is announced as stopped, not as failed."""
        lifecycle = AgentLifecycle(self.config, ["agent"], self.server)

        with (
            mock.patch("agent.lifecycle.subprocess.run",
                       return_value=mock.Mock(returncode=0)),
            mock.patch.object(lifecycle, "_say") as say,
        ):
            lifecycle._cleanup_failed_benchmark("101", "stopped")

        say.assert_called_once_with("benchmark 101 stopped; removing its cluster resources")

    def test_incomplete_final_phase_is_an_error_and_cleans_up(self) -> None:
        """Once its repetitions are spent, an interpretation that never completes
        ends the run, with the server released."""
        incomplete = _trajectory(
            self.trajectories / "1", "interpret", code=None,
            summary="partial", phase_complete=False)
        repeats = [
            _trajectory(self.trajectories / str(index), "interpret", code=None,
                        summary="partial", phase_complete=False)
            for index in range(2, 2 + lifecycle_module._INCOMPLETE_INTERPRETATION_ATTEMPTS)
        ]
        lifecycle = _Lifecycle(self.config, ["agent"], self.server, runs=repeats)

        with self.assertRaisesRegex(LifecycleError, "neither a submitted benchmark"):
            lifecycle.run(None, resume=incomplete)

        self.assertEqual(
            [phase for phase, _ in lifecycle.invocations],
            ["interpret"] * lifecycle_module._INCOMPLETE_INTERPRETATION_ATTEMPTS)
        self.assertEqual(self.server.actions[-1], "down")

    def test_a_resumed_incomplete_interpretation_is_repeated(self) -> None:
        """r1 of the 2026-09-29 Nex batch recorded an interpretation without its
        closing text. Every restart then read that same outcome and raised again
        without rerunning anything, until the Job's retries were gone."""
        incomplete = _trajectory(
            self.trajectories / "1", "interpret", code=None,
            summary="partial", phase_complete=False)
        final = _trajectory(
            self.trajectories / "2", "interpret", code=None,
            summary="final answer", phase_complete=True)
        lifecycle = _Lifecycle(self.config, ["agent"], self.server, runs=[final])

        lifecycle.run(None, resume=incomplete)

        self.assertEqual(lifecycle.invocations, [("interpret", incomplete)])
        # The resumed process starts the server before the model is needed.
        self.assertEqual(self.server.actions, ["up", "down"])

    def test_server_start_retries_until_shared_gpu_is_available(self) -> None:
        design = _trajectory(
            self.trajectories / "1", "design", code="101", summary="submitted")
        final = _trajectory(
            self.trajectories / "2", "interpret", code=None,
            summary="final answer", phase_complete=True)
        self._report("101")
        server = _FlakyServer(failed_starts=2)
        lifecycle = _Lifecycle(
            self.config, ["agent"], server, runs=[design, final], sleep=lambda _: None)

        lifecycle.run("question")

        self.assertEqual(
            server.actions, ["up", "up", "up", "down", "up", "down"])

    def test_finite_server_start_attempts_fail_and_clean_up(self) -> None:
        config = LifecycleConfig(
            **{
                **self.config.__dict__,
                "server_start_attempts": 2,
            }
        )
        server = _FlakyServer(failed_starts=2)
        lifecycle = _Lifecycle(
            config, ["agent"], server, runs=[], sleep=lambda _: None)

        with self.assertRaisesRegex(LifecycleError, "no GPU capacity"):
            lifecycle.run("question")

        self.assertEqual(server.actions, ["up", "up", "down"])

    def test_a_failed_phase_reports_what_refused_it(self) -> None:
        """An exit code and a path do not say why a question went unanswered."""
        investigation = _trajectory(
            self.trajectories / "one", "design", code="101", summary="submitted")
        lifecycle = AgentLifecycle(self.config, ["agent"], self.server)

        def refuse(*args, **kwargs):
            with (investigation / "trajectory.jsonl").open("a", encoding="utf-8") as log:
                log.write(json.dumps({"type": "meta", "phase": "interpret"}) + "\n")
                log.write(json.dumps({
                    "type": "tool_call", "tool": "validate",
                    "result": {"valid": False, "errors": [
                        {"stage": "catalog", "message": "resources.cpu is a sweep list"},
                    ]},
                }) + "\n")
                log.write(json.dumps({
                    "type": "outcome", "code": None,
                    "summary": "the catalog forbids the comparison this question needs",
                }) + "\n")
            return mock.Mock(returncode=1)

        with mock.patch("agent.lifecycle.subprocess.run", side_effect=refuse):
            with self.assertRaises(LifecycleError) as failure:
                lifecycle._invoke_agent("interpret", source=investigation)

        message = str(failure.exception)
        self.assertIn("resources.cpu is a sweep list", message)
        self.assertIn("the catalog forbids the comparison this question needs", message)

    def test_a_concurrent_agent_does_not_take_over_the_investigation(self) -> None:
        """Several lifecycles share one trajectory folder; each keeps its own run."""
        lifecycle = AgentLifecycle(self.config, ["agent"], self.server)

        def design(command, *args, **kwargs):
            own = _trajectory(self.trajectories / "20260926T100000000000",
                              "design", code="101", summary="submitted")
            # Another lifecycle's design phase finishes meanwhile, with a newer name.
            _trajectory(self.trajectories / "20260926T100000000001",
                        "design", code="102", summary="submitted")
            record = Path(command[command.index("--run-record") + 1])
            record.write_text(str(own), encoding="utf-8")
            return mock.Mock(returncode=0)

        with mock.patch("agent.lifecycle.subprocess.run", side_effect=design):
            result = lifecycle._invoke_agent("design", task="question")

        self.assertEqual(result, (self.trajectories / "20260926T100000000000").resolve())

    def test_real_invoker_appends_interpretation_to_same_investigation(self) -> None:
        investigation = _trajectory(
            self.trajectories / "one", "design", code="101", summary="submitted"
        )
        lifecycle = AgentLifecycle(self.config, ["agent"], self.server)

        def append_phase(*args, **kwargs):
            with (investigation / "trajectory.jsonl").open("a", encoding="utf-8") as log:
                log.write(json.dumps({"type": "meta", "phase": "interpret"}) + "\n")
                log.write(json.dumps({
                    "type": "outcome", "code": None,
                    "summary": "aggregated verdict", "phase_complete": True,
                }) + "\n")
            return mock.Mock(returncode=0)

        with mock.patch("agent.lifecycle.subprocess.run", side_effect=append_phase):
            result = lifecycle._invoke_agent("interpret", source=investigation)

        self.assertEqual(result, investigation)
        phases = [
            json.loads(line).get("phase")
            for line in (investigation / "trajectory.jsonl").read_text().splitlines()
            if json.loads(line).get("type") == "meta"
        ]
        self.assertEqual(phases, ["design", "interpret"])

    def test_the_verdict_may_run_on_a_stronger_model_than_the_design(self) -> None:
        investigation = _trajectory(
            self.trajectories / "one", "design", code="101", summary="submitted"
        )
        lifecycle = AgentLifecycle(
            self.config, ["agent", "--model", "small"], self.server,
            interpret_model="large",
        )
        commands: list[list[str]] = []

        def record(command, *args, **kwargs):
            commands.append(list(command))
            with (investigation / "trajectory.jsonl").open("a", encoding="utf-8") as log:
                log.write(json.dumps({"type": "meta", "phase": "interpret"}) + "\n")
                log.write(json.dumps({
                    "type": "outcome", "code": None,
                    "summary": "aggregated verdict", "phase_complete": True,
                }) + "\n")
            return mock.Mock(returncode=0)

        with mock.patch("agent.lifecycle.subprocess.run", side_effect=record):
            lifecycle._invoke_agent("interpret", source=investigation)

        # argparse keeps the last --model, so the override must come after the
        # base command's own for the interpretation to run on the larger model.
        command = commands[0]
        self.assertEqual(command[-2:], ["--model", "large"])
        self.assertGreater(
            len(command) - 2, command.index("--model"),
            "the design model must still be present and overridden, not removed",
        )

    def test_without_an_override_the_verdict_keeps_the_design_model(self) -> None:
        investigation = _trajectory(
            self.trajectories / "one", "design", code="101", summary="submitted"
        )
        lifecycle = AgentLifecycle(self.config, ["agent", "--model", "small"], self.server)
        commands: list[list[str]] = []

        def record(command, *args, **kwargs):
            commands.append(list(command))
            with (investigation / "trajectory.jsonl").open("a", encoding="utf-8") as log:
                log.write(json.dumps({"type": "meta", "phase": "interpret"}) + "\n")
                log.write(json.dumps({
                    "type": "outcome", "code": None,
                    "summary": "aggregated verdict", "phase_complete": True,
                }) + "\n")
            return mock.Mock(returncode=0)

        with mock.patch("agent.lifecycle.subprocess.run", side_effect=record):
            lifecycle._invoke_agent("interpret", source=investigation)

        self.assertEqual(commands[0].count("--model"), 1)


class UnschedulableBenchmarkTest(unittest.TestCase):
    """The wait gives up on a benchmark whose Pods the scheduler refuses."""

    def setUp(self) -> None:
        self.temporary = tempfile.TemporaryDirectory()
        self.root = Path(self.temporary.name)
        self.trajectories = self.root / "trajectories"
        self.results = self.root / "results"
        self.status = self.root / "status"
        self.inbox = self.root / "inbox"
        for path in (self.trajectories, self.results, self.status, self.inbox):
            path.mkdir()
        self.config = LifecycleConfig(
            root=self.root,
            trajectories=self.trajectories,
            results=self.results,
            status=self.status,
            inbox=self.inbox,
            server_script=self.root / "server.sh",
            poll_seconds=0.001,
            unschedulable_timeout_seconds=900.0,
        )
        self.server = _Server()
        # No test may ask a real cluster about the model server.
        facts = mock.patch.object(lifecycle_module, "_model_server_facts",
                                  return_value={"pod": None})
        facts.start()
        self.addCleanup(facts.stop)

    def tearDown(self) -> None:
        self.temporary.cleanup()

    def _waiting_lifecycle(self, refusals: list[list[str] | None]) -> _Lifecycle:
        """Build a lifecycle whose scheduling checks return `refusals` in turn."""
        (self.status / "101.json").write_text(
            json.dumps({"state": "running"}), encoding="utf-8")
        return _Lifecycle(
            self.config, ["agent"], self.server, runs=[],
            sleep=lambda _: None,
            refused_pods=lambda _code: refusals.pop(0) if refusals else [],
        )

    def test_a_pod_refused_past_the_grace_period_fails_the_benchmark(self) -> None:
        refusal = ["bexhoma-sut-postgresql-1-101-abc: 0/28 nodes are available"]
        lifecycle = self._waiting_lifecycle([refusal] * 40)

        with (
            mock.patch("agent.lifecycle.time.monotonic", side_effect=_clock()),
            self.assertRaisesRegex(LifecycleError, "unschedulable"),
        ):
            lifecycle._wait_for_report("101")

        self.assertEqual(lifecycle.cleaned_codes, ["101"])

    def test_pods_pend_indefinitely_without_an_unschedulable_timeout(self) -> None:
        report = self.results / "101" / "report" / "index.md"
        refusal = ["bexhoma-sut-postgresql-1-101-abc: 0/28 nodes are available"]
        self.config = LifecycleConfig(
            **{**self.config.__dict__, "unschedulable_timeout_seconds": 0.0})
        lifecycle = self._waiting_lifecycle([refusal] * 400)
        polls = []

        def sleep(_seconds: float) -> None:
            polls.append(1)
            if len(polls) == 300:
                report.parent.mkdir(parents=True, exist_ok=True)
                report.write_text("done", encoding="utf-8")

        lifecycle._sleep = sleep
        with mock.patch("agent.lifecycle.time.monotonic", side_effect=_clock()):
            self.assertEqual(lifecycle._wait_for_report("101"), report)

        self.assertEqual(lifecycle.cleaned_codes, [])

    def test_a_pod_that_schedules_within_the_grace_period_is_not_failed(self) -> None:
        report = self.results / "101" / "report" / "index.md"
        refusal = ["bexhoma-sut-postgresql-1-101-abc: 0/28 nodes are available"]
        # Refused twice, then placed; the report appears on the next poll.
        lifecycle = self._waiting_lifecycle([refusal, refusal, [], []])
        polls = []

        def sleep(_seconds: float) -> None:
            polls.append(1)
            if len(polls) == 5:
                report.parent.mkdir(parents=True, exist_ok=True)
                report.write_text("done", encoding="utf-8")

        lifecycle._sleep = sleep
        with mock.patch("agent.lifecycle.time.monotonic", side_effect=_clock()):
            self.assertEqual(lifecycle._wait_for_report("101"), report)

        self.assertEqual(lifecycle.cleaned_codes, [])

    def test_an_unreachable_cluster_never_counts_as_a_refusal(self) -> None:
        report = self.results / "101" / "report" / "index.md"
        lifecycle = self._waiting_lifecycle([None] * 40)
        polls = []

        def sleep(_seconds: float) -> None:
            polls.append(1)
            if len(polls) == 30:
                report.parent.mkdir(parents=True, exist_ok=True)
                report.write_text("done", encoding="utf-8")

        lifecycle._sleep = sleep
        with mock.patch("agent.lifecycle.time.monotonic", side_effect=_clock()):
            self.assertEqual(lifecycle._wait_for_report("101"), report)

        self.assertEqual(lifecycle.cleaned_codes, [])

    def test_only_this_benchmark_s_refused_pods_are_read(self) -> None:
        pods = {"items": [
            {"metadata": {"name": "bexhoma-sut-postgresql-1-101-abc"},
             "status": {"phase": "Pending", "conditions": [
                 {"type": "PodScheduled", "status": "False",
                  "message": "0/28 nodes are available"}]}},
            {"metadata": {"name": "bexhoma-sut-postgresql-1-999-xyz"},
             "status": {"phase": "Pending", "conditions": [
                 {"type": "PodScheduled", "status": "False",
                  "message": "someone else's problem"}]}},
            {"metadata": {"name": "bexhoma-sut-postgresql-1-101-run"},
             "status": {"phase": "Running", "conditions": [
                 {"type": "PodScheduled", "status": "True"}]}},
        ]}

        with mock.patch(
            "agent.lifecycle.subprocess.run",
            return_value=mock.Mock(returncode=0, stdout=json.dumps(pods)),
        ):
            refused = lifecycle_module._refused_pods("101")

        self.assertEqual(len(refused), 1)
        self.assertIn("101-abc", refused[0])

    def test_a_failing_kubectl_is_reported_as_unknown_not_as_refused(self) -> None:
        with mock.patch(
            "agent.lifecycle.subprocess.run",
            return_value=mock.Mock(returncode=1, stdout=""),
        ):
            self.assertIsNone(lifecycle_module._refused_pods("101"))

        with mock.patch("agent.lifecycle.subprocess.run", side_effect=OSError):
            self.assertIsNone(lifecycle_module._refused_pods("101"))


def _clock(step: float = 60.0):
    """Yield a monotonic clock advancing `step` seconds per reading."""
    current = 0.0
    while True:
        yield current
        current += step


class EnvironmentRefreshCommandTest(unittest.TestCase):
    """The in-cluster start refreshes an existing environment.yml and keeps its baseline (#965)."""

    def test_new_file_without_seed_is_created(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            destination = Path(temporary) / "environment.yml"
            command = controller_module._environment_command(destination, Path(temporary) / "absent.yml")
        self.assertNotIn("--refresh", command)
        self.assertEqual(command[command.index("--output") + 1], str(destination))

    def test_existing_file_is_refreshed_without_the_baseline(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            destination = Path(temporary) / "environment.yml"
            destination.write_text("{}\n", encoding="utf-8")
            seed = Path(temporary) / "seed.yml"
            seed.write_text("{}\n", encoding="utf-8")
            command = controller_module._environment_command(destination, seed)
        sections = command[command.index("--refresh") + 1].split(",")
        self.assertNotIn("baseline", sections)
        self.assertNotIn("current_load", sections)
        self.assertEqual(command[command.index("--input") + 1], str(destination))

    def test_seed_from_the_inputs_is_refreshed_into_the_destination(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            destination = Path(temporary) / "environment.yml"
            seed = Path(temporary) / "seed.yml"
            seed.write_text("{}\n", encoding="utf-8")
            command = controller_module._environment_command(destination, seed)
        self.assertEqual(command[command.index("--input") + 1], str(seed))
        self.assertEqual(command[command.index("--output") + 1], str(destination))



class ModelServerFactsTest(unittest.TestCase):
    """The facts of a ``model_server`` event, read from Kubernetes."""

    _POD = {
        "metadata": {"name": "bexhoma-agent-model-x1"},
        "spec": {
            "nodeName": "gpu-node",
            "containers": [
                {"name": "watchdog", "image": "busybox"},
                {"name": "vllm-container", "image": "vllm/vllm-openai@sha256:abc",
                 "env": [{"name": "IDLE_SHUTDOWN_SECONDS", "value": "600"}],
                 "resources": {"limits": {"nvidia.com/gpu": "1"}}},
            ],
        },
        "status": {
            "conditions": [
                {"type": "PodScheduled", "status": "True",
                 "lastTransitionTime": "2026-12-10T09:00:00Z"},
                {"type": "Ready", "status": "True",
                 "lastTransitionTime": "2026-12-10T09:20:00Z"},
            ],
            "containerStatuses": [
                {"name": "vllm-container", "imageID": "docker.io/vllm/vllm-openai@sha256:abc"},
            ],
        },
    }
    _NODE = {"metadata": {"labels": {
        "nvidia.com/gpu.product": "NVIDIA-A100-80GB-PCIe", "nvidia.com/gpu.memory": "81920",
        "nvidia.com/gpu.count": "1", "nvidia.com/cuda.driver-version.full": "580.178.04",
    }}}

    def _facts(self, answers: dict[str, dict | None], version: str | None = "0.27.0") -> dict:
        def kubectl(arguments):
            return answers[arguments[1]]

        with (mock.patch.object(lifecycle_module, "_kubectl_json", side_effect=kubectl),
              mock.patch.object(lifecycle_module, "_vllm_version", return_value=version)):
            return lifecycle_module._model_server_facts("http://localhost:8001/v1")

    def test_pod_node_gpu_and_times(self) -> None:
        facts = self._facts({"pods": {"items": [self._POD]}, "node": self._NODE})

        self.assertEqual(facts["pod"], "bexhoma-agent-model-x1")
        self.assertEqual(facts["node"], "gpu-node")
        self.assertEqual(facts["image"], "vllm/vllm-openai@sha256:abc")
        self.assertEqual(facts["image_id"], "docker.io/vllm/vllm-openai@sha256:abc")
        self.assertEqual(facts["gpus_requested"], 1)
        self.assertEqual(facts["idle_shutdown_seconds"], 600)
        self.assertIsNone(facts["default_temperature"])
        self.assertEqual(facts["pod_scheduled_at"], "2026-12-10T09:00:00Z")
        self.assertEqual(facts["pod_ready_at"], "2026-12-10T09:20:00Z")
        self.assertEqual(facts["gpu"]["product"], "NVIDIA-A100-80GB-PCIe")
        self.assertEqual(facts["gpu"]["memory_mib"], "81920")
        self.assertIsNone(facts["gpu"]["family"])
        self.assertEqual(facts["vllm_version"], "0.27.0")
        self.assertNotIn("facts_error", facts)

    def test_the_server_default_temperature_is_read_from_its_container(self) -> None:
        """What a request without a temperature got, for the trajectory."""
        pod = copy.deepcopy(self._POD)
        pod["spec"]["containers"][1]["env"].append(
            {"name": "DEFAULT_TEMPERATURE", "value": "0.7"})
        facts = self._facts({"pods": {"items": [pod]}, "node": self._NODE})
        self.assertEqual(facts["default_temperature"], 0.7)

    def test_manifests_hand_their_default_temperature_to_vllm(self) -> None:
        """A manifest's DEFAULT_TEMPERATURE only takes effect through the override."""
        manifests = Path(__file__).resolve().parents[1] / "agent" / "k8s"
        expected = {"vllm-qwen38-27b.yml": "1.0", "vllm-glm47-flash-30b.yml": "0.7",
                    "vllm-ornith-15-35b-a3b.yml": "0.6", "vllm-nex-n25-mini.yml": "0.7"}
        for name, value in expected.items():
            text = (manifests / name).read_text(encoding="utf-8")
            self.assertIn(f'- name: DEFAULT_TEMPERATURE\n              value: "{value}"', text, name)
            self.assertIn('--override-generation-config "{\\"temperature\\": $DEFAULT_TEMPERATURE}"',
                          text, name)

    def test_an_unreadable_node_keeps_the_pod_facts(self) -> None:
        facts = self._facts({"pods": {"items": [self._POD]}, "node": None})

        self.assertEqual(facts["node"], "gpu-node")
        self.assertIsNone(facts["gpu"])
        self.assertIn("gpu-node", facts["facts_error"])

    def test_no_live_pod(self) -> None:
        deleting = {**self._POD, "metadata": {"name": "old", "deletionTimestamp": "x"}}
        self.assertEqual(self._facts({"pods": {"items": [deleting]}}), {"pod": None})

    def test_unreadable_pods(self) -> None:
        self.assertIn("facts_error", self._facts({"pods": None}))

    def test_vllm_version_comes_from_beside_v1(self) -> None:
        answer = mock.MagicMock()
        answer.__enter__.return_value.read.return_value = b'{"version": "0.27.0"}'
        with mock.patch.object(lifecycle_module.urllib.request, "urlopen",
                               return_value=answer) as urlopen:
            self.assertEqual(lifecycle_module._vllm_version("http://host:8001/v1/"), "0.27.0")
        self.assertEqual(urlopen.call_args.args[0], "http://host:8001/version")

    def test_vllm_version_is_none_when_the_server_does_not_answer(self) -> None:
        with mock.patch.object(lifecycle_module.urllib.request, "urlopen",
                               side_effect=OSError("refused")):
            self.assertIsNone(lifecycle_module._vllm_version("http://host:8001/v1"))
        self.assertIsNone(lifecycle_module._vllm_version(None))

    def test_the_server_container_is_named(self) -> None:
        """The request log is read from it; the watchdog sidecar holds no GPU."""
        facts = self._facts({"pods": {"items": [self._POD]}, "node": self._NODE})
        self.assertEqual(facts["container"], "vllm-container")

    def test_every_manifest_logs_its_requests(self) -> None:
        """Without the request log, the sampling a run got cannot be recorded."""
        for manifest in sorted((Path(__file__).resolve().parents[1] / "agent" / "k8s")
                               .glob("vllm-*.yml")):
            self.assertIn("--enable-log-requests", manifest.read_text(encoding="utf-8"),
                          manifest.name)


def _request_line(temperature="1.0", top_p="0.95", top_k="64", prompt=None):
    """A request as vLLM 0.26 logs it with --enable-log-requests, copied from a
    Muse-Glimmer-30B server; ``prompt`` adds the prompt that other versions log."""
    logged = f"prompt: '{prompt}', " if prompt is not None else ""
    return (f"(APIServer pid=517) INFO 12-21 12:05:51 [request_logger.py:63] Received request "
            f"chatcmpl-a05e901bc874e45d: {logged}params: SamplingParams(n=1, "
            f"presence_penalty=0.0, frequency_penalty=0.0, repetition_penalty=1.0, "
            f"temperature={temperature}, top_p={top_p}, top_k={top_k}, min_p=0.0, seed=None, "
            f"stop=[], stop_token_ids=[], bad_words=[], thinking_token_budget=None, "
            f"include_stop_str_in_output=False, ignore_eos=False, max_tokens=64, "
            f"min_tokens=0, logprobs=None, prompt_logprobs=None, skip_special_tokens=False, "
            f"spaces_between_special_tokens=True, structured_outputs=None, extra_args=None), "
            f"lora_request: None.\n")


class ServerSamplingTest(unittest.TestCase):
    """Which sampling parameters the server applied, from its request log."""

    def test_requests_are_counted_by_their_parameters(self) -> None:
        lines = [_request_line(), "INFO some other line\n", _request_line(),
                 _request_line(temperature="0.2", top_k="-1"),
                 # A prompt that mentions the parameters is not read as them.
                 _request_line(prompt="use SamplingParams(temperature=0.0)")]
        summary = lifecycle_module._sampling_summary(lines)
        self.assertEqual(summary["requests"], 4)
        self.assertEqual(summary["settings"][0], {
            "temperature": 1.0, "top_p": 0.95, "top_k": 64, "min_p": 0.0,
            "repetition_penalty": 1.0, "presence_penalty": 0.0, "frequency_penalty": 0.0,
            "seed": None, "requests": 3})
        self.assertEqual((summary["settings"][1]["temperature"],
                          summary["settings"][1]["top_k"], summary["settings"][1]["requests"]),
                         (0.2, -1, 1))

    def test_an_empty_log_counts_no_requests(self) -> None:
        self.assertEqual(lifecycle_module._sampling_summary([]),
                         {"requests": 0, "settings": []})

    def _read(self, stdout: str, returncode: int = 0, stderr: str = "") -> tuple[dict, list]:
        process = mock.MagicMock()
        process.stdout = io.StringIO(stdout)
        process.communicate.return_value = ("", stderr)
        process.returncode = returncode
        with mock.patch.object(lifecycle_module.subprocess, "Popen",
                               return_value=process) as popen, \
                mock.patch.dict(os.environ, {"MODEL_SERVER_CONTEXT": "ctx",
                                             "MODEL_SERVER_NAMESPACE": "ns"}):
            summary = lifecycle_module._server_sampling("pod-1", "vllm", "2026-12-21T10:00:00+00:00")
        return summary, popen.call_args.args[0]

    def test_the_log_of_the_server_container_since_the_start_is_read(self) -> None:
        summary, command = self._read(_request_line() * 2)
        self.assertEqual(command, ["kubectl", "--context", "ctx", "--namespace", "ns", "logs",
                                   "pod-1", "-c", "vllm",
                                   "--since-time=2026-12-21T10:00:00+00:00"])
        self.assertEqual(summary["since"], "2026-12-21T10:00:00+00:00")
        self.assertEqual(summary["requests"], 2)

    def test_a_failed_read_is_an_error_not_a_count(self) -> None:
        summary, _ = self._read("", returncode=1, stderr="Error from server (NotFound)\n")
        self.assertEqual(summary, {"error": "kubectl logs failed: Error from server (NotFound)"})
        with mock.patch.object(lifecycle_module.subprocess, "Popen",
                               side_effect=FileNotFoundError("kubectl")):
            self.assertIn("FileNotFoundError",
                          lifecycle_module._server_sampling("p", "c", "t")["error"])



_MANIFEST = Path("agent/k8s/vllm-qwen38-27b.yml")


def _differences(rendered: str) -> list[tuple[str, str]]:
    """Pair each changed line of the rendered manifest with the original line."""
    original = _MANIFEST.read_text(encoding="utf-8").splitlines()
    lines = rendered.splitlines()
    assert len(lines) == len(original), "rendering added or removed lines"
    return [(before.strip(), after.strip())
            for before, after in zip(original, lines) if before != after]


class ModelServerIdleSecondsTest(unittest.TestCase):
    """MODEL_SERVER_IDLE_SECONDS replaces the watchdog window of the applied manifest."""

    _EXPECTED = [
        ("bexhoma.local/model-server-generation: idle-watchdog-v5",
         "bexhoma.local/model-server-generation: idle-watchdog-v5-idle600"),
        ('value: "1200"', 'value: "600"'),
    ]

    @unittest.skipIf(sys.platform == "win32", "needs a POSIX bash")
    def test_bash_renders_the_window_and_the_generation(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            applied = Path(directory) / "applied.yml"
            # The script's own apply_manifest, with kubectl keeping the file it gets.
            program = (
                'eval "$(sed -n \'/^apply_manifest() {/,/^}/p\' agent/model_server.sh)"\n'
                f'kubectl() {{ while [ "$1" != "-f" ]; do shift; done; cp "$2" "{applied.as_posix()}"; }}\n'
                f'MANIFEST={_MANIFEST.as_posix()}; IDLE_SECONDS=600; '
                'GENERATION=idle-watchdog-v5-idle600; apply_manifest\n')
            subprocess.run(["bash", "-c", program], check=True)
            self.assertEqual(_differences(applied.read_text(encoding="utf-8")), self._EXPECTED)

    @unittest.skipIf(sys.platform == "win32", "needs a POSIX bash")
    def test_bash_refuses_a_value_that_is_no_number_before_touching_the_cluster(self) -> None:
        result = subprocess.run(
            ["bash", "agent/model_server.sh", "up"], capture_output=True, text=True,
            env={**os.environ, "MODEL_SERVER_IDLE_SECONDS": "10m", "PATH": "/usr/bin:/bin"})
        self.assertEqual(result.returncode, 2)
        self.assertIn("whole number of seconds", result.stderr)

    @unittest.skipUnless(sys.platform == "win32", "the PowerShell port is for Windows")
    def test_powershell_applies_the_window_and_the_generation(self) -> None:
        """The script's own Invoke-ApplyManifest, with kubectl keeping the file it gets.

        Calling the whole function matters: PowerShell names ignore case, so a
        local ``$manifest`` once hid ``$MANIFEST`` from the rendering it calls.
        """
        program = r"""
$ErrorActionPreference = 'Stop'
$ast = [System.Management.Automation.Language.Parser]::ParseFile(
    (Resolve-Path agent\model_server.ps1).Path, [ref]$null, [ref]$null)
$names = 'Get-RenderedManifest', 'Invoke-ApplyManifest', 'Assert-LastExitCode'
foreach ($definition in $ast.FindAll({ param($n)
        $n -is [System.Management.Automation.Language.FunctionDefinitionAst] }, $true)) {
    if ($definition.Name -in $names) { . ([scriptblock]::Create($definition.Extent.Text)) }
}
$idleNamePattern = '^\s*- name: IDLE_SHUTDOWN_SECONDS\s*$'
$MANIFEST = $args[0]; $IDLE_SECONDS = '600'; $GENERATION = 'idle-watchdog-v5-idle600'
$CONTEXT = 'c'; $NAMESPACE = 'n'; $kept = $args[1]
function kubectl {
    Copy-Item -LiteralPath $args[[array]::IndexOf($args, '-f') + 1] -Destination $kept
    $global:LASTEXITCODE = 0
}
Invoke-ApplyManifest
if (Test-Path (Join-Path ([IO.Path]::GetTempPath()) "bexhoma-model-server-$PID.yml")) {
    throw 'the rendered manifest was left behind'
}
"""
        with tempfile.TemporaryDirectory() as directory:
            script = Path(directory) / "apply.ps1"
            script.write_text(program, encoding="utf-8")
            kept = Path(directory) / "applied.yml"
            subprocess.run(
                ["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", str(script),
                 str(_MANIFEST.resolve()), str(kept)],
                capture_output=True, text=True, check=True)
            self.assertEqual(_differences(kept.read_text(encoding="utf-8")), self._EXPECTED)

    @unittest.skipUnless(sys.platform == "win32", "the PowerShell port is for Windows")
    def test_powershell_refuses_a_value_that_is_no_number_before_touching_the_cluster(self) -> None:
        result = subprocess.run(
            ["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass",
             "-File", "agent/model_server.ps1", "up"], capture_output=True, text=True,
            env={**os.environ, "MODEL_SERVER_IDLE_SECONDS": "10m"})
        self.assertEqual(result.returncode, 2)
        self.assertIn("whole number of seconds", result.stderr)

    def test_every_manifest_has_a_window_to_replace(self) -> None:
        """Both scripts look for this exact line, followed by its value."""
        for manifest in sorted(Path("agent/k8s").glob("vllm-*.yml")):
            with self.subTest(manifest=manifest.name):
                lines = manifest.read_text(encoding="utf-8").splitlines()
                names = [index for index, line in enumerate(lines)
                         if line.strip() == "- name: IDLE_SHUTDOWN_SECONDS"]
                self.assertEqual(len(names), 1)
                self.assertTrue(lines[names[0] + 1].strip().startswith("value:"))


class CohortServerTest(unittest.TestCase):
    """Replicas in step share each start and stop of one model server."""

    def _vote(self, cohort: CohortServer, state: str,
              errors: list[BaseException]) -> threading.Thread:
        def vote() -> None:
            try:
                cohort.switch(state)
            except BaseException as error:  # noqa: BLE001 -- inspected by the test
                errors.append(error)

        thread = threading.Thread(target=vote, daemon=True)
        thread.start()
        return thread

    def test_the_server_switches_once_every_member_asked(self) -> None:
        server = _Server()
        cohort = CohortServer(server, 2)
        errors: list[BaseException] = []

        waiting = self._vote(cohort, "up", errors)
        waiting.join(timeout=0.2)
        self.assertTrue(waiting.is_alive())
        self.assertEqual(server.actions, [])

        cohort.switch("up")
        waiting.join(timeout=5)

        self.assertFalse(waiting.is_alive())
        self.assertEqual(server.actions, ["up"])
        self.assertEqual(errors, [])

    def test_asking_for_the_current_state_returns_at_once(self) -> None:
        """A replica repeating a phase while others wait for down goes on."""
        server = _Server()
        cohort = CohortServer(server, 2)
        cohort.switch("down")
        self.assertEqual(server.actions, [])

    def test_a_leaving_member_completes_the_vote_it_held_up(self) -> None:
        server = _Server()
        cohort = CohortServer(server, 2)
        errors: list[BaseException] = []

        waiting = self._vote(cohort, "up", errors)
        waiting.join(timeout=0.2)
        cohort.leave()
        waiting.join(timeout=5)

        self.assertFalse(waiting.is_alive())
        self.assertEqual(server.actions, ["up"])
        self.assertEqual(cohort.members, 1)

    def test_a_failed_switch_is_raised_in_every_voter(self) -> None:
        server = _FlakyServer(failed_starts=1)
        cohort = CohortServer(server, 2)
        errors: list[BaseException] = []

        waiting = self._vote(cohort, "up", errors)
        waiting.join(timeout=0.2)
        with self.assertRaisesRegex(LifecycleError, "no GPU capacity"):
            cohort.switch("up")
        waiting.join(timeout=5)
        self.assertEqual(len(errors), 1)

        # Both retry, as each lifecycle's start loop does, and now succeed.
        waiting = self._vote(cohort, "up", errors)
        cohort.switch("up")
        waiting.join(timeout=5)
        self.assertEqual(server.actions, ["up", "up"])
        self.assertEqual(len(errors), 1)

    def test_an_external_endpoint_is_not_waited_for(self) -> None:
        server = _Server()
        server.bundled = False
        cohort = CohortServer(server, 3)
        cohort.switch("up")
        self.assertEqual(server.actions, ["up"])


class CohortRunTest(unittest.TestCase):
    """Three replicas; one proposes a follow-up, the others finish."""

    def setUp(self) -> None:
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name).resolve()
        self.trajectories = self.root / "trajectories"
        self.results = self.root / "results"
        for path in (self.trajectories, self.results, self.root / "status",
                     self.root / "inbox"):
            path.mkdir()
        self.config = LifecycleConfig(
            root=self.root, trajectories=self.trajectories, results=self.results,
            status=self.root / "status", inbox=self.root / "inbox",
            server_script=self.root / "server.sh", poll_seconds=0.001)
        facts = mock.patch.object(lifecycle_module, "_model_server_facts",
                                  return_value={"pod": None})
        facts.start()
        self.addCleanup(facts.stop)

    def _staged(self, name: str, phase: str, **outcome) -> Path:
        return _trajectory(self.root / "staged" / name, phase, **outcome)

    def _report(self, code: str) -> None:
        report = self.results / code / "report" / "index.md"
        report.parent.mkdir(parents=True)
        report.write_text("done\n", encoding="utf-8")

    def _arguments(self, replicas: int) -> argparse.Namespace:
        return argparse.Namespace(replicas=replicas, task="question",
                                  interpret_model=None, baseline=False,
                                  base_url=None)

    def test_a_follow_up_round_runs_with_the_replicas_that_proposed_one(self) -> None:
        final = {"code": None, "summary": "final answer", "phase_complete": True}
        staged = {
            1: [self._staged("d1", "design", code="201", summary="submitted"),
                self._staged("f1", "interpret", **final)],
            2: [self._staged("d2", "design", code="202", summary="submitted"),
                self._staged("f2", "interpret", **final)],
            3: [self._staged("d3", "design", code="203", summary="submitted"),
                self._staged("i3", "interpret", code="204", summary="follow-up"),
                self._staged("f3", "interpret", **final)],
        }
        for code in ("201", "202", "203", "204"):
            self._report(code)
        server = _Server()
        built: dict[int, _Lifecycle] = {}

        def build(*args, label: str, **kwargs) -> _Lifecycle:
            number = int(label.split()[1].rstrip("]"))
            built[number] = _Lifecycle(*args, runs=staged[number], label=label,
                                       **kwargs)
            return built[number]

        code = lifecycle_module._run_cohort(
            self._arguments(3), self.config, ["agent"], server, lifecycle_type=build)

        self.assertEqual(code, 0)
        # Designs, benchmarks, interpretations, the follow-up's benchmark and
        # its interpretation: each pays for one start or stop, not three.
        self.assertEqual(server.actions, ["up", "down", "up", "down", "up", "down"])
        self.assertEqual([phase for phase, _ in built[3].invocations],
                         ["design", "interpret", "interpret"])
        self.assertEqual([phase for phase, _ in built[1].invocations],
                         ["design", "interpret"])
        logs = list((self.trajectories / "cohorts").glob("*/replica-*.log"))
        self.assertEqual(len(logs), 3)

    def test_a_failing_replica_does_not_hold_up_the_others(self) -> None:
        final = {"code": None, "summary": "final answer", "phase_complete": True}
        staged = {
            1: [self._staged("d1", "design", code="201", summary="submitted"),
                self._staged("f1", "interpret", **final)],
            # Designed, but submitted nothing: the lifecycle raises.
            2: [self._staged("d2", "design", code=None, summary="gave up")],
        }
        self._report("201")
        server = _Server()

        def build(*args, label: str, **kwargs) -> _Lifecycle:
            number = int(label.split()[1].rstrip("]"))
            return _Lifecycle(*args, runs=staged[number], label=label, **kwargs)

        code = lifecycle_module._run_cohort(
            self._arguments(2), self.config, ["agent"], server, lifecycle_type=build)

        self.assertEqual(code, 1)
        self.assertEqual(server.actions, ["up", "down", "up", "down"])

    def test_replicas_need_parallel_runs_and_no_resume(self) -> None:
        cases = (
            {"replicas": 2},
            {"replicas": 2, "allow_parallel_runs": True, "task": None,
             "resume": "run"},
            {"replicas": 0, "allow_parallel_runs": True},
        )
        helper = AgentLifecycleTest()
        for overrides in cases:
            code = helper._run_main(
                helper._wrapper_arguments(self.root, **overrides), {})
            self.assertEqual(code, 2, overrides)


class _StepLifecycle(AgentLifecycle):
    """Runs the interpret phase as a stub that appends a staged outcome."""

    def __init__(self, *args, outcomes: list[dict], **kwargs) -> None:
        super().__init__(*args, **kwargs)
        self.outcomes = outcomes
        self.invocations: list[tuple[str, Path | None, list[str]]] = []

    def _invoke_agent(self, phase, task=None, source=None, extra_arguments=()):
        self.invocations.append((phase, source, list(extra_arguments)))
        with (source / "trajectory.jsonl").open("a", encoding="utf-8") as log:
            log.write(json.dumps({"type": "meta", "phase": phase}) + "\n")
            log.write(json.dumps({"type": "outcome", **self.outcomes.pop(0)}) + "\n")
        return source


class StepTest(unittest.TestCase):
    """--execute and --interpret run one step on existing investigations."""

    def setUp(self) -> None:
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name).resolve()
        self.trajectories = self.root / "agent"
        self.results = self.root / "results"
        for path in (self.trajectories, self.results, self.root / "status",
                     self.root / "inbox"):
            path.mkdir()
        self.config = LifecycleConfig(
            root=self.root, trajectories=self.trajectories, results=self.results,
            status=self.root / "status", inbox=self.root / "inbox",
            server_script=self.root / "server.sh", poll_seconds=0.001)
        facts = mock.patch.object(lifecycle_module, "_model_server_facts",
                                  return_value={"pod": None})
        facts.start()
        self.addCleanup(facts.stop)

    def _investigation(self, name: str, code: str | None, report: bool = True) -> Path:
        investigation = _trajectory(self.trajectories / name, "design", code=code,
                                    summary="design", phase_complete=True)
        (investigation / "phases" / "01-design").mkdir(parents=True)
        (investigation / "phases" / "01-design" / "validated-experiment.yml").write_text(
            "mode: run\n", encoding="utf-8")
        lifecycle_module.study.save(investigation, {"study_id": name, "status": "running",
                                                    "experiments": []})
        if code and report:
            self._report(code)
        return investigation

    def _report(self, code: str) -> None:
        report = self.results / code / "report" / "index.md"
        report.parent.mkdir(parents=True, exist_ok=True)
        report.write_text("done\n", encoding="utf-8")

    def _executor(self, code: str, submitted: list[Path]):
        def submit(investigation: Path) -> dict:
            submitted.append(investigation)
            lifecycle_module._append_event(
                investigation, {"type": "outcome", "code": code, "summary": "executed"})
            self._report(code)
            return {"code": code, "log": "bexhoma.log"}
        return submit

    def _lifecycle(self, server, outcomes=(), executor=None) -> _StepLifecycle:
        return _StepLifecycle(self.config, ["agent"], server, sleep=lambda _: None,
                              outcomes=list(outcomes), executor=executor)

    def test_execute_without_interpretation_never_starts_the_server(self) -> None:
        investigation = self._investigation("20261216T1", code=None)
        server = _Server()
        submitted: list[Path] = []
        lifecycle = self._lifecycle(server, executor=self._executor("301", submitted))

        done = lifecycle.execute(investigation, interpret=False)

        self.assertEqual(done, investigation)
        self.assertEqual(submitted, [investigation])
        self.assertEqual(server.actions, [])
        self.assertEqual(lifecycle.invocations, [])

    def test_execute_with_interpretation_goes_on_like_resume(self) -> None:
        investigation = self._investigation("20261216T1", code=None)
        server = _Server()
        lifecycle = self._lifecycle(
            server, outcomes=[{"code": None, "summary": "verdict", "phase_complete": True}],
            executor=self._executor("301", []))

        lifecycle.execute(investigation)

        self.assertEqual([phase for phase, _, _ in lifecycle.invocations], ["interpret"])
        self.assertEqual(server.actions, ["down", "up", "down"])

    def test_a_refused_execution_is_a_lifecycle_error(self) -> None:
        def refuse(_investigation: Path) -> dict:
            raise lifecycle_module.execute_module.ExecuteError("nothing to execute")

        lifecycle = self._lifecycle(_Server(), executor=refuse)
        with self.assertRaisesRegex(LifecycleError, "nothing to execute"):
            lifecycle.execute(self._investigation("20261216T1", code=None),
                              interpret=False)

    def test_interpret_once_is_a_dry_run_and_repeats_an_incomplete_phase(self) -> None:
        investigation = self._investigation("20261216T1", code="301")
        server = _Server()
        lifecycle = self._lifecycle(server, outcomes=[
            {"summary": "", "phase_complete": False},
            {"summary": "verdict", "phase_complete": True},
        ])

        lifecycle.interpret_once(investigation, ["--no-summary-beside-result"])

        self.assertEqual(len(lifecycle.invocations), 2)
        self.assertEqual(lifecycle.invocations[0][2],
                         ["--no-summary-beside-result", "--dry-run"])
        self.assertEqual(server.actions, ["up", "down"])

    def test_copies_take_the_next_free_suffixes_and_are_studies_of_their_own(self) -> None:
        source = self._investigation("20261216T1", code="301")
        (source / "answer.md").write_text("earlier verdict\n", encoding="utf-8")

        first = lifecycle_module._copy_investigation(source, 2)
        again = lifecycle_module._copy_investigation(source, 1)

        self.assertEqual([path.name for path in first + again],
                         ["20261216T1-1", "20261216T1-2", "20261216T1-3"])
        record = lifecycle_module.study.load(first[1])
        self.assertEqual(record["study_id"], "20261216T1-2")
        self.assertEqual(record["copy_of"], "20261216T1")
        self.assertFalse((first[0] / "answer.md").exists())
        self.assertTrue((first[0] / "trajectory.jsonl").is_file())

    def _step_arguments(self, **overrides) -> argparse.Namespace:
        arguments = argparse.Namespace(execute=None, interpret=None, no_interpret=False,
                                       replicas=1)
        for name, value in overrides.items():
            setattr(arguments, name, value)
        return arguments

    def test_interpret_with_replicas_runs_one_copy_each(self) -> None:
        self._investigation("20261216T1", code="301")
        self._investigation("20261216T2", code="302")

        jobs = lifecycle_module._step_jobs(
            self._step_arguments(interpret="20261216T1, 20261216T2", replicas=3),
            self.config, self.results)

        self.assertEqual([name for name, _, _ in jobs], [
            "20261216T1-1", "20261216T1-2", "20261216T1-3",
            "20261216T2-1", "20261216T2-2", "20261216T2-3"])

        lifecycle = mock.Mock()
        lifecycle.interpret_once.side_effect = lambda target, extra: target
        jobs[0][2](lifecycle)
        lifecycle.interpret_once.assert_called_once_with(
            self.trajectories / "20261216T1-1", ["--no-summary-beside-result"])

    def test_one_interpretation_runs_in_place(self) -> None:
        investigation = self._investigation("20261216T1", code="301")

        jobs = lifecycle_module._step_jobs(
            self._step_arguments(interpret="20261216T1"), self.config, self.results)

        lifecycle = mock.Mock()
        lifecycle.interpret_once.side_effect = lambda target, extra: target
        jobs[0][2](lifecycle)
        lifecycle.interpret_once.assert_called_once_with(investigation, [])
        self.assertFalse((self.trajectories / "20261216T1-1").exists())

    def test_every_investigation_is_checked_before_anything_runs(self) -> None:
        self._investigation("20261216T1", code="301")
        self._investigation("20261216T2", code="302", report=False)
        self._investigation("20261216T3", code=None)
        submitted = self._investigation("20261216T4", code="304")
        (submitted / "phases" / "01-design" / "submitted-experiment.yml").write_text("x")

        cases = (
            ({"interpret": "20261216T1,20261216T2", "replicas": 2}, "no report yet"),
            ({"interpret": "20261216T3"}, "ran no benchmark"),
            ({"execute": "20261216T4"}, "already submitted"),
            ({"execute": "20261216T9"}, "no investigation"),
        )
        for overrides, message in cases:
            with self.subTest(**overrides):
                with self.assertRaisesRegex(lifecycle_module.execute_module.ExecuteError,
                                            message):
                    lifecycle_module._step_jobs(self._step_arguments(**overrides),
                                                self.config, self.results)
        # The check failed before the first investigation was copied.
        self.assertFalse((self.trajectories / "20261216T1-1").exists())

    def test_step_options_are_checked(self) -> None:
        cases = (
            {"no_interpret": True},
            {"task": None, "execute": "a,b"},
            {"task": None, "execute": "a", "replicas": 2, "allow_parallel_runs": True},
        )
        helper = AgentLifecycleTest()
        for overrides in cases:
            code = helper._run_main(helper._wrapper_arguments(self.root, **overrides), {})
            self.assertEqual(code, 2, overrides)


class FailureReasonTest(unittest.TestCase):
    def test_a_failed_interpretation_does_not_report_the_design_account(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            run = Path(temporary)
            events = [
                {"type": "meta", "phase": "design"},
                {"type": "tool_call", "tool": "validate",
                 "result": {"errors": [{"message": "design refusal"}]}},
                {"type": "outcome", "code": "301", "summary": "I designed an experiment"},
                {"type": "meta", "phase": "interpret"},
                {"type": "tool_call", "tool": "record_interpretation",
                 "result": {"kind": "unread_evidence", "error": "cites unread evidence"}},
                {"type": "phase_error", "phase": "interpret",
                 "reason": "no structured interpretation was recorded", "turns": 27},
            ]
            (run / "trajectory.jsonl").write_text(
                "".join(json.dumps(event) + "\n" for event in events), encoding="utf-8")

            reason = lifecycle_module._failure_reason(run)

        self.assertEqual(reason, "\n  last refusal: cites unread evidence"
                                 "\n  phase ended: no structured interpretation was "
                                 "recorded after 27 turns")

    def test_a_crash_reports_its_traceback_not_the_refusal_before_it(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            run = Path(temporary)
            events = [
                {"type": "meta", "phase": "design"},
                {"type": "tool_call", "tool": "validate",
                 "result": {"errors": [{"message": "M2.6: discriminates must name"}]}},
                {"type": "phase_error", "phase": "design",
                 "reason": "crashed: IndexError: list index out of range",
                 "traceback": "phases/01-design/traceback.txt"},
            ]
            (run / "trajectory.jsonl").write_text(
                "".join(json.dumps(event) + "\n" for event in events), encoding="utf-8")

            reason = lifecycle_module._failure_reason(run)

        self.assertEqual(reason, "\n  phase ended: crashed: IndexError: list index out of range"
                                 "\n  traceback: phases/01-design/traceback.txt")


if __name__ == "__main__":
    unittest.main()
