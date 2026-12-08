"""Tests for bounded loading and diagnostics-before-teardown behavior."""
from __future__ import annotations

from datetime import datetime, timedelta
from types import SimpleNamespace
import unittest
from unittest import mock

from bexhoma.cluster.api import ClusterApi
from bexhoma.cluster.exec import ClusterExec
from bexhoma.cluster.jobs import ClusterJobs
from bexhoma.cluster.queue import ClusterQueue
from bexhoma.clusters import Kubernetes
from bexhoma.configurations.lifecycle import LifecycleManager
from bexhoma.configurations.loading import LoadingCoordinator
from bexhoma.experiments.base import ExperimentBase
from bexhoma.experiments.main_loop import MainLoop
from bexhoma.experiments.results import ResultStore

__all__ = []


class LoadingFailureTest(unittest.TestCase):
    """Verify failed and overlong loads preserve their diagnostic evidence."""

    def test_terminal_job_failure_is_distinct_from_an_incomplete_job(self) -> None:
        """A Kubernetes Failed condition must be observable by the execution host."""
        cluster = Kubernetes.__new__(Kubernetes)
        cluster.exec = ClusterExec(cluster)
        cluster.api = ClusterApi(cluster)
        cluster.appname = "bexhoma"
        cluster.namespace = "benchmarks"
        cluster.logger = mock.Mock()
        cluster.v1batches = mock.Mock()
        cluster.jobs = ClusterJobs(cluster)
        cluster.v1batches.read_namespaced_job_status.return_value = SimpleNamespace(
            status=SimpleNamespace(conditions=[SimpleNamespace(
                type="Failed", status="True",
            )]),
        )

        self.assertTrue(cluster.jobs.get_job_failed("loader-job"))

    def test_load_abort_reason_covers_failure_and_per_configuration_timeout(self) -> None:
        """Failure and timeout must both stop a load, while an active load may continue."""
        experiment = ExperimentBase.__new__(ExperimentBase)
        experiment.results = ResultStore(experiment)
        experiment.main_loop = MainLoop(experiment)
        experiment.max_loading_minutes = 2
        experiment.max_loading_idle_minutes = 0
        experiment.cluster = mock.Mock()
        experiment.cluster.jobs.get_jobs.return_value = ["loader-job"]
        experiment.cluster.api.get_pods.return_value = []   # no loading pod waits for the scheduler
        config = SimpleNamespace(
            appname="bexhoma", code="42", configuration="PostgreSQL-1",
            loading_started=True, loading_finished=False,
            loading_started_at=datetime(2026, 8, 25, 12, 0, 0),
        )
        now = datetime(2026, 8, 25, 12, 1, 0)

        experiment.cluster.jobs.get_job_failed.return_value = True
        self.assertIn("loader-job", experiment.main_loop._loading_abort_reason(config, now))

        experiment.cluster.jobs.get_job_failed.return_value = False
        self.assertIsNone(experiment.main_loop._loading_abort_reason(config, now))
        timed_out = experiment.main_loop._loading_abort_reason(
            config, now + timedelta(minutes=2)
        )
        self.assertIn("2 minute", timed_out)

        config.loading_started = False
        config.loading_started_at = None
        self.assertIsNone(experiment.main_loop._loading_abort_reason(config, now))
        self.assertIsNone(config.loading_started_at)

        config.loading_started = True
        config.loading_finished = True
        self.assertIsNone(experiment.main_loop._loading_abort_reason(config, now))
        self.assertIsNone(config.loading_started_at)

        experiment._runtime_test_results = []
        with (
            mock.patch.object(
                MainLoop, "_loading_abort_reason", return_value="load failed"
            ),
            mock.patch.object(ExperimentBase, "remove_experiment") as remove,
        ):
            self.assertTrue(experiment.main_loop._abort_loading_if_needed(config, now))
        self.assertEqual(experiment._runtime_test_results, [(False, "load failed")])
        remove.assert_called_once_with()

    def test_stopping_loading_captures_diagnostics_before_deletion(self) -> None:
        """Logs and Kubernetes descriptions must be stored before objects disappear."""
        calls: list[tuple[str, str]] = []

        class Cluster:
            """Record diagnostic and deletion calls made by the lifecycle manager."""

            def get_jobs(self, *_args):
                return ["loader-job"]

            def get_job_status(self, _job):
                return 0

            def get_job_pods(self, *_args, **_kwargs):
                return ["loader-pod"]

            def get_pods(self, **_kwargs):
                return ["sut-pod"]

            def get_pod_status(self, _pod):
                return "Failed"

            def get_pod_containers(self, _pod):
                return ["loader"]

            def pod_log_exists(self, _pod, _container=""):
                return False

            def pod_description_exists(self, _pod):
                return False

            def job_description_exists(self, _job):
                return False

            def store_pod_log(self, pod_name, container="", number=None):
                calls.append(("pod-log", f"{pod_name}:{container}"))

            def store_previous_pod_logs(self, pod_name, number=None):
                calls.append(("previous-pod-log", pod_name))

            def store_pod_description(self, pod_name, number=None):
                calls.append(("pod-description", pod_name))

            def store_job_description(self, jobname):
                calls.append(("job-description", jobname))

            def delete_job(self, job):
                calls.append(("delete-job", job))

            def delete_pod(self, pod):
                calls.append(("delete-pod", pod))

        cluster = Cluster()
        # the fake records the calls of the archive and the jobs (cluster.archive, cluster.jobs) in the same list
        cluster.archive = cluster
        cluster.jobs = cluster
        cluster.api = cluster
        config = SimpleNamespace(
            appname="bexhoma", configuration="PostgreSQL-1", code="42",
            num_experiment_to_apply_done=0,
            experiment=SimpleNamespace(cluster=cluster),
        )

        LifecycleManager(config).stop_loading()

        first_delete = next(
            index for index, call in enumerate(calls) if call[0].startswith("delete")
        )
        self.assertTrue(all(
            not call[0].startswith("delete") for call in calls[:first_delete]
        ))
        self.assertIn(("pod-log", "loader-pod:loader"), calls)
        self.assertIn(("pod-log", "sut-pod:loader"), calls)
        self.assertIn(("previous-pod-log", "sut-pod"), calls)
        self.assertNotIn(("previous-pod-log", "loader-pod"), calls)
        self.assertIn(("job-description", "loader-job"), calls)

    def test_failed_loader_pod_is_captured_while_its_job_may_retry(self) -> None:
        """A failed attempt must be saved without waiting for terminal Job failure."""
        cluster = mock.Mock()
        cluster.appname = "bexhoma"
        cluster.jobs.get_job_status.return_value = 0
        cluster.jobs.get_jobs.return_value = ["loader-job"]
        cluster.jobs.get_job_pods.return_value = ["failed-pod"]
        cluster.api.get_pod_status.return_value = "Failed"
        cluster.api.get_pod_containers.return_value = ["loader"]
        cluster.archive.pod_log_exists.return_value = False
        cluster.archive.pod_description_exists.return_value = False
        cluster.api.get_pods_labels.return_value = {}
        config = SimpleNamespace(
            loading_deactivated=False, loading_active=True,
            appname="bexhoma", code="42", configuration="PostgreSQL-1",
            experiment=SimpleNamespace(cluster=cluster, code="42"),
        )

        LoadingCoordinator(config).check()

        cluster.archive.store_pod_log.assert_called_once_with(
            pod_name="failed-pod", container="loader"
        )
        cluster.archive.store_pod_description.assert_called_once_with(
            pod_name="failed-pod"
        )

    @staticmethod
    def _loading_config(cluster: mock.Mock) -> mock.Mock:
        """Build a configuration with one two-pod loader entry on ``cluster``."""
        config = mock.Mock()
        config.appname = "bexhoma"
        config.code = "42"
        config.configuration = "PgDuckDB-3"
        config.num_experiment_to_apply_done = 0
        config.loading_failed_fatal = ""
        config.experiment_dict = {"loader": [{"parallelism": 2, "num_pods": 2}]}
        config.experiment.cluster = cluster
        config.manifest.create_manifest_loading.return_value = "loading-job.yml"
        # start_pod() waits for the Schema scripts' label
        cluster.api.get_pods_labels.return_value = {"sut-pod": {"schema": "True"}}
        return config

    @staticmethod
    def _queue_cluster() -> Kubernetes:
        """Build a cluster whose message-queue commands are mocked."""
        cluster = Kubernetes.__new__(Kubernetes)
        cluster.exec = ClusterExec(cluster)
        cluster.api = ClusterApi(cluster)
        cluster.queue = ClusterQueue(cluster)
        cluster.queue.refill_messagequeue = mock.Mock()
        cluster.wait = mock.Mock()
        return cluster

    def test_chunk_queue_is_refilled_after_a_transient_push_failure(self) -> None:
        """A lost push reply must be retried from a cleared queue."""
        cluster = self._queue_cluster()
        # First attempt: the reply is lost (dropped connection).
        cluster.queue.refill_messagequeue.side_effect = [None, 2]

        cluster.queue.fill_messagequeue(queue="chunks", length=2)

        self.assertEqual(cluster.queue.refill_messagequeue.call_count, 2)
        cluster.wait.assert_called_once_with(10)

    def test_chunk_queue_gives_up_after_every_attempt_fails(self) -> None:
        """A queue that never reaches its length must raise after all attempts."""
        cluster = self._queue_cluster()
        cluster.queue.refill_messagequeue.return_value = 1

        with self.assertRaisesRegex(RuntimeError, "in 3 attempts"):
            cluster.queue.fill_messagequeue(queue="chunks", length=2)

        self.assertEqual(cluster.queue.refill_messagequeue.call_count, 3)
        self.assertEqual(cluster.wait.call_count, 2)

    def test_chunk_queue_is_cleared_and_filled_in_one_exec(self) -> None:
        """One exec clears the queue and pushes 1..n at once; its last line is the length."""
        cluster = Kubernetes.__new__(Kubernetes)
        cluster.exec = ClusterExec(cluster)
        cluster.api = ClusterApi(cluster)
        cluster.logger = mock.Mock()
        cluster.api.get_pods = mock.Mock(return_value=["redis-pod"])
        cluster.exec.execute_command_in_pod_api = mock.Mock(return_value=("", "3\n", ""))
        cluster.queue = ClusterQueue(cluster)

        self.assertEqual(cluster.queue.refill_messagequeue(queue="chunks", length=3), 3)

        cluster.exec.execute_command_in_pod_api.assert_called_once_with(
            command="redis-cli del chunks > /dev/null && redis-cli rpush chunks 1 2 3", pod="redis-pod")
        cluster.exec.execute_command_in_pod_api.return_value = ("", "", "error")
        self.assertIsNone(cluster.queue.refill_messagequeue(queue="chunks", length=3))

    def test_loading_job_is_not_started_when_its_chunk_queue_fails(self) -> None:
        """The loading job must be sized by its entry and depend on a filled queue."""
        cluster = mock.Mock()
        config = self._loading_config(cluster)

        LoadingCoordinator(config).start_pod()
        cluster.queue.fill_messagequeue.assert_called_once_with(
            queue="bexhoma-loading-PgDuckDB-3-42-1-1", length=2)
        cluster.create_object_from_file.assert_called_once_with("loading-job.yml")

        cluster.reset_mock()
        cluster.queue.fill_messagequeue.side_effect = RuntimeError("queue short")
        with self.assertRaises(RuntimeError):
            LoadingCoordinator(config).start_pod()
        cluster.create_object_from_file.assert_not_called()

if __name__ == "__main__":
    unittest.main()
