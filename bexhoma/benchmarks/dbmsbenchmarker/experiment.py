"""
Experiment class for DBMSBenchmarker benchmarks.

Provides :class:`DbmsBenchmarkerExperiment`, which extends
:class:`MixedExperiment` to orchestrate the DBMSBenchmarker tool inside a
Kubernetes cluster, including loading, benchmarking, and result collection
phases.

Authors: Patrick K. Erdelt
Copyright (C) 2020 Patrick K. Erdelt
SPDX-License-Identifier: AGPL-3.0-or-later
See LICENSE for details.
"""
import logging
import urllib3

from bexhoma import console
from bexhoma.cluster.process import EXEC_LONG_TIMEOUT_SECONDS
from bexhoma.experiments.mixed import MixedExperiment
from bexhoma.benchmarks.dbmsbenchmarker.evaluator import DbmsBenchmarkerEvaluator

urllib3.disable_warnings()
logging.basicConfig(level=logging.ERROR)

__all__ = ["DbmsBenchmarkerExperiment"]


class DbmsBenchmarkerExperiment(MixedExperiment):
    """
    Experiment class for DBMSBenchmarker-based benchmarks.

    Provides ``evaluate_results`` (which joins per-connection results on a
    dashboard pod and builds the evaluation cube) and ``show_summary`` (which
    presents per-query latencies, errors, and warnings).

    TPC-H and TPC-DS subclass this to add their own benchmark registration and
    experiment dict template.

    Subclasses: :class:`TpchExperiment`, :class:`TpcdsExperiment`.
    """

    def __init__(self,
                 cluster,
                 code=None,
                 SF='1',
                 num_experiment_to_apply=1,
                 timeout=7200):
        """
        :param cluster: Cluster object.
        :param code: Experiment identifier; auto-generated if ``None``.
        :param SF: Scaling factor (forwarded to sub-class templates).
        :param num_experiment_to_apply: Repetition count.
        :param timeout: Per-query timeout in seconds.
        """
        MixedExperiment.__init__(self, cluster=cluster, code=code, num_experiment_to_apply=num_experiment_to_apply, timeout=timeout)
        self.evaluator = DbmsBenchmarkerEvaluator(
            code=self.code, path=self.cluster.resultfolder, include_loading=True, include_benchmarking=True)
        self.active_queries: list[int] | None = None
    def set_active_queries(self,
                           active_queries: list[int] | None) -> None:
        """
        Restrict the query workload to a set of query numbers.

        Only affects the per-experiment query config copy written to the
        result folder and uploaded to the cluster; the query config file in
        the corresponding ``experiments/`` folder is never modified. Query
        numbers are 1-based positions within the query config's ``queries``
        list. Queries not listed are marked inactive (``'active': False``)
        for this experiment.

        :param active_queries: 1-based query numbers to keep active, or
            ``None`` to leave every query's ``active`` flag as defined in the
            query config file.
        :type active_queries: list[int] | None
        """
        self.active_queries = active_queries
    def build_evaluation_cube(self, pod_dashboard: str) -> None:
        """
        Builds the evaluation cube in the dashboard pod (python benchmark.py read -e basic -scm).

        ``-e basic`` leaves out the statistics and the report of DBMSBenchmarker, which bexhoma does not read.
        A dashboard pod with a DBMSBenchmarker before 0.22.0 does not know it, so there the full evaluation
        (``-e yes``) is built. ``-scm`` skips dbmsbenchmarker's per-component (loading/streaming/loader/
        benchmarker/datagenerator) hardware metric aggregates, since bexhoma's own evaluators never read them
        (they are only consumed by dbmsbenchmarker's interactive evaluation notebooks).

        The output is persisted to ``evaluate_results.log`` in the result folder so the cube-building step can be
        inspected after the fact. It is uploaded at once: :meth:`evaluate_results` downloads the whole folder next,
        and the pod still has the log of the previous evaluation if this is a re-evaluation.

        :param pod_dashboard: Name of the dashboard pod
        """
        def build(mode: str) -> tuple[str, str]:
            _, stdout, stderr = self.cluster.exec.execute_command_in_pod(
                command=f'python benchmark.py read -e {mode} -scm -r /results/{self.code}',
                pod=pod_dashboard, container="dashboard", timeout=EXEC_LONG_TIMEOUT_SECONDS)
            self.cluster.logger.debug(stdout)
            return stdout, stderr
        stdout, stderr = build('basic')
        if "invalid choice: 'basic'" in stderr:
            console.info("full evaluation, since the dashboard pod has an older DBMSBenchmarker "
                         "(restart the dashboard with a current image)...", end="")
            stdout, stderr = build('yes')
        with open(f"{self.cluster.resultfolder}/{self.code}/evaluate_results.log", "w", encoding="utf-8") as f:
            f.write(stdout)
            if stderr:
                f.write(stderr)
        self.results.upload_experiment_file(filename='evaluate_results.log')
    def evaluate_results(self,
                         pod_dashboard: str = '') -> None:
        """
        Let the dashboard pod build the evaluations.
        This is specific to dbmsbenchmarker.

        1) All local logs are copied to the pod.
        2) All results of all DBMS are joined (merge.py of benchmarker) in dashboard pod
        3) Evaluation cube is built in dashboard pod, see :meth:`build_evaluation_cube`
        """
        self.cluster.logger.debug('dbmsbenchmarker.evaluate_results()')
        self.evaluator.evaluate_results(pod_dashboard)
        self.workload['workflow_errors'] = self.evaluator.workflow_errors
        if len(pod_dashboard) == 0:
            pod_dashboard = self.get_dashboard_pod()
        if self.monitoring_active:
            cmd = {}
            cmd['transform_benchmarking_metrics'] = f'python metrics.evaluation.py -r /results/ -db -ct loading -e {self.code}'
            _, stdout, _ = self.cluster.exec.execute_command_in_pod(command=cmd['transform_benchmarking_metrics'], pod=pod_dashboard, container="dashboard", timeout=EXEC_LONG_TIMEOUT_SECONDS)
            self.cluster.logger.debug(stdout)
            cmd['transform_benchmarking_metrics'] = f'python metrics.evaluation.py -r /results/ -db -ct stream -e {self.code}'
            _, stdout, _ = self.cluster.exec.execute_command_in_pod(command=cmd['transform_benchmarking_metrics'], pod=pod_dashboard, container="dashboard", timeout=EXEC_LONG_TIMEOUT_SECONDS)
            self.cluster.logger.debug(stdout)
            cmd['transform_benchmarking_metrics'] = f'python metrics.evaluation.py -r /results/ -db -ct loader -e {self.code}'
            _, stdout, _ = self.cluster.exec.execute_command_in_pod(command=cmd['transform_benchmarking_metrics'], pod=pod_dashboard, container="dashboard", timeout=EXEC_LONG_TIMEOUT_SECONDS)
            self.cluster.logger.debug(stdout)
            cmd['transform_benchmarking_metrics'] = f'python metrics.evaluation.py -r /results/ -db -ct benchmarker -e {self.code}'
            _, stdout, _ = self.cluster.exec.execute_command_in_pod(command=cmd['transform_benchmarking_metrics'], pod=pod_dashboard, container="dashboard", timeout=EXEC_LONG_TIMEOUT_SECONDS)
            self.cluster.logger.debug(stdout)
            for component_type in self.workload['monitoring_components']:
                cmd['transform_benchmarking_metrics'] = f'python metrics.evaluation.py -r /results/ -db -ct {component_type} -e {self.code}'
                _, stdout, _ = self.cluster.exec.execute_command_in_pod(command=cmd['transform_benchmarking_metrics'], pod=pod_dashboard, container="dashboard", timeout=EXEC_LONG_TIMEOUT_SECONDS)
                self.cluster.logger.debug(stdout)
        # specific to dbmsbenchmarker
        cmd = {}
        if self.benchmarking_is_active():
            #print("Join results ", end="", flush=True)
            console.info("{:30s}: join results...".format("Experiment"), end="")
            cmd['merge_results'] = 'python merge.py -r /results/ -c '+str(self.code)
            self.cluster.exec.execute_command_in_pod(command=cmd['merge_results'], pod=pod_dashboard, container="dashboard", timeout=EXEC_LONG_TIMEOUT_SECONDS)
            console.info("done!")
        #print("Build evaluation cube ", end="", flush=True)
        console.info("{:30s}: build evaluation cube...".format("Experiment"), end="")
        self.build_evaluation_cube(pod_dashboard)
        console.info("done!")
        # download evaluation cubes
        console.info("{:30s}: downloading partial results".format("Experiment"))
        self.results.download_experiment_file(filename='')
        console.info("{:30s}: uploading full results".format("Experiment"))
        self.results.upload_experiment_file(filename='')


