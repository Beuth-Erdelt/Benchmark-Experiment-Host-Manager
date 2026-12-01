"""
Experiment class for ClickBench experiments.

Provides :class:`ClickBenchExperiment`, which extends :class:`DbmsBenchmarkerExperiment`
to orchestrate downloading the ``hits`` data set, loading it, and running the 43
ClickBench queries via the DBMSBenchmarker tool inside a Kubernetes cluster.

Authors: Patrick K. Erdelt
Copyright (C) 2026 Patrick K. Erdelt
SPDX-License-Identifier: AGPL-3.0-or-later
See LICENSE for details.
"""
from dbmsbenchmarker import parameter
import logging
import urllib3

from bexhoma.benchmarks.dbmsbenchmarker.experiment import DbmsBenchmarkerExperiment
from bexhoma.benchmarks.clickbench.benchmark import ClickBench, storage_label

urllib3.disable_warnings()
logging.basicConfig(level=logging.ERROR)

__all__ = ["ClickBenchExperiment"]


class ClickBenchExperiment(DbmsBenchmarkerExperiment):
    """
    ClickBench experiment: orchestrates data download, loading, and DBMSBenchmarker
    query execution inside a Kubernetes cluster.

    Registers a :class:`~bexhoma.benchmarks.clickbench.benchmark.ClickBench` benchmark
    object and pre-populates the experiment dict template. Workload configuration is
    delegated to :meth:`~bexhoma.benchmarks.clickbench.benchmark.ClickBench.configure_workload`.
    """

    #: Every DBMS may be swept across CPU, RAM and storage class.
    supports_storage_sweep = True

    def __init__(self,
                 cluster,
                 code=None,
                 queryfile='queries-clickbench.config',
                 SF='1',
                 num_experiment_to_apply=1,
                 timeout=7200):
        """
        :param cluster: Cluster object.
        :param code: Experiment identifier; auto-generated if ``None``.
        :param queryfile: DBMSBenchmarker query config file name.
        :param SF: Kept for the common interface; ClickBench has one data set.
        :param num_experiment_to_apply: Repetition count.
        :param timeout: Per-query timeout in seconds.
        """
        DbmsBenchmarkerExperiment.__init__(self, cluster=cluster, code=code, num_experiment_to_apply=num_experiment_to_apply, timeout=timeout)
        self.SF = SF
        self.use_distributed_datasource = False
        self.set_experiment(volume='clickbench')
        self.cluster.set_experiments_configfolder('experiments/clickbench')
        parameter.defaultParameters = {'SF': str(SF)}
        self.set_queryfile(queryfile)
        self.set_additional_labels(SF=SF)
        self.set_workload(
            name='ClickBench Queries',
            info='This experiment performs the ClickBench queries.',
            type='clickbench',
        )
        self.storage_label = storage_label(0)
        self.add_benchmark(ClickBench(SF=SF))
        self.experiment_dict_template = {
            "loader": [
                {
                    "name":        "clickbench-loader",
                    "benchmarker": "dbmsbenchmarker",
                    "template":    "",   # every configuration sets its DBMS's loading_template from cluster.config
                    "parallelism": 1,
                    "num_pods":    1,
                    "target":      "sut",
                    "parameters":  {},
                },
            ],
            "benchmarker": [[
                {
                    "name":        "clickbench",
                    "benchmarker": "dbmsbenchmarker",
                    "template":    "jobtemplate-benchmarking-dbmsbenchmarker.yml",
                    "parallelism": 1,
                    "num_pods":    1,
                    "target":      "sut",
                    "parameters":  {},
                },
            ]],
        }
