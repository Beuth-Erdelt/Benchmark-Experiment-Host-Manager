---
title: 'Bexhoma: Cloud-Native Orchestration of Repeatable DBMS Benchmarking Experiments on Kubernetes'
tags:
  - Python
  - database management systems
  - benchmarking
  - performance evaluation
  - Kubernetes
  - cloud-native
  - reproducibility
authors:
  - name: Patrick K. Erdelt
    orcid: 0000-0002-3359-2386
    corresponding: true
    affiliation: 1
affiliations:
  - name: Berliner Hochschule für Technik (BHT), Berlin, Germany
    index: 1
date: 18 November 2026
bibliography: paper.bib
---

# Summary

Database management systems (DBMS) store and query the data behind most
scientific and commercial software. How fast a DBMS answers depends not only
on the product, but also on hardware, memory, storage, server settings, data
size, and the number of clients. Measuring these effects fairly is laborious and error-prone
[@Raasveldt2018FBC32099503209955; @DBLPconfsigmodKerstenKZ18].

Bexhoma (Benchmark Experiment Host Manager) is a Python package that turns
such a measurement into a single command. It starts a DBMS as a container in
a Kubernetes cluster [@Burns2016Borg], attaches monitoring, generates and
loads benchmark data in parallel, runs one or more benchmark drivers, collects
logs and hardware metrics, checks the result for plausibility, writes a
report, and removes everything again. One command can also describe a
series of experiments, e.g., several DBMS, client counts, or repetitions. Bexhoma is the orchestrator described in
@Erdelt2022Orchestrating and builds on DBMS-Benchmarker [@Erdelt2022DBMSBenchmarker].

![Workflow of one Bexhoma experiment: deploy the system under test (SUT) and
monitoring, create the schema, generate and load data in $n$ parallel pods,
build indexes, run $m$ parallel benchmark pods, and evaluate.\label{fig:workflow}](docs/workflow-sketch-simple.png)

# Statement of need

Performance evaluation of DBMS is a core method in database research and in
the engineering of data-intensive systems [@KounevLK20]. In the cloud, the
components of an experiment (DBMS, data generators, loaders, drivers,
monitoring) run on machines the experimenter does not own and that change
over time. Repeating an experiment requires recreating all of them in the
same configuration, which is rarely documented completely [@He2019Statistics; @Seybold2017CloudReady].

Bexhoma targets researchers and engineers who need to (i) compare DBMS, or
configurations of one DBMS, under identical, documented conditions; (ii) vary
parameters such as resources, scale factor, number of client pods, or
tenancy and observe the effect; (iii) scale out data loading and workload
drivers to reproduce cloud-native client behaviour [@Erdelt2024CloudNative];
and (iv) repeat an experiment later or on another cluster. All components run
as containers in Kubernetes. Every experiment stores its configuration, manifests, image versions,
host information of all nodes, and raw logs, so that it can be re-evaluated
or re-run without the original environment.

# State of the field

Workload drivers such as YCSB [@Cooper2010YCSB], OLTP-Bench and its successor
BenchBase [@Difallah2013OLTPBench], HammerDB [@HammerDB], and the TPC
specifications for TPC-H [@TPCH] and TPC-DS [@Poess2002TPCDS] together with the Star Schema Benchmark
[@ONeil2009SSB] define *what* is executed. They do not deploy the DBMS, load
data at scale, monitor resources, or manage a series of experiments.
Frameworks that do address the process include Mowgli and Kaa
[@Seybold2019Mowgli; @Seybold2019Kaa], which automate evaluations of
distributed DBMS on IaaS virtual machines, and the framework of
@Brent2019Versatile, which automates single-host benchmarks. Industrial
pipelines run fixed benchmark suites continuously against one DBMS to detect
regressions [@Ingo2020MongoDB; @Daly2021Virtuous; @Grambow2019Continuous].
Kubernetes operators such as Theodolite [@Henning2022Theodolite] and
Cloud-Native-Bench [@VanKenhove2023CloudNativeBench] automate scalability
benchmarks of cloud-native applications in general, but do not model the
schema, loading, and indexing phases of a DBMS.

Reproducibility remains the main concern. Few cloud performance studies follow
basic methodological principles [@Papadopoulos2021Principles], cloud network
variability makes results with few repetitions non-reproducible
[@Uta2020BigData], and DBMS comparisons are usually reported in too little
detail to be replicated [@Taipalus2024Comparisons]. Packaging experiments as
containers is the recommended remedy [@Fischer2024Reproducible], and
cloud-specific dimensions such as multi-tenancy are missing from classical
benchmarks [@vanRenen2023CAB].

Bexhoma differs in three ways. First, it uses Kubernetes as the execution
layer, so every component (including drivers and monitoring) is a scheduled,
resource-limited container on any conforming cluster, from Minikube to
managed cloud services. Second, it integrates existing, established drivers
rather than reimplementing workloads, and scales them out as parallel pods
with synchronized start. Third, it treats a parameter grid, not a single run,
as the unit of work, and evaluates all runs into one comparable result.
Contributing these properties to an existing driver was not feasible, because
they cut across all drivers; Bexhoma therefore wraps them.

# Minimal working example

Bexhoma is installed from PyPI; its container images are published on Docker
Hub (<https://hub.docker.com/u/bexhoma>), and the full documentation is at
<https://bexhoma.readthedocs.io>. It needs `kubectl` configured for a cluster
with dynamic volume provisioning; all in-cluster components (monitoring,
message queue, result storage, dashboard) are deployed on first use.

```bash
pip install bexhoma
cp k8s-cluster.config cluster.config  # set context, namespace, resultfolder
bexhoma tpch run -dbms PostgreSQL -sf 1 -nlp 8 -xii -xic -xis -tr
```

This starts PostgreSQL, generates and loads TPC-H data of scale factor 1 with
eight parallel loader pods (`-nlp 8`), creates indexes, constraints, and
statistics afterwards, runs the 22 TPC-H queries, tests the result (`-tr`),
prints a summary, and cleans up. An abridged summary is shown below.

```text
### Loading
| DBMS           | time_load | time_generate | time_ingest | loading_pods |
| PostgreSQL-1-1 |     81.00 |         35.00 |        9.00 |            8 |
### Benchmarking - Per Phase
| DBMS             | pod_count | num_of_queries | Geo Times [s] | Power@Size [~Q/h] |
| postgresql-1-1-1 |         1 |             22 |          0.29 |          13462.62 |
### Tests
* TEST passed: Loader pods without errors
* TEST passed: No SUT container restarts
* TEST passed: No SQL errors
* TEST passed: Workflow as planned
```

Comma-separated values define an experiment series. The following command
runs YCSB workload A against PostgreSQL with two target throughputs, each
first with 64 driver threads in one pod and then with the same 64 threads
split across eight pods:

```bash
bexhoma ycsb run -dbms PostgreSQL -sf 1 -xwl a -xtb 16384 \
  -nlp 1 -nlt 64 -xnlf 4 -nbp 1,8 -nbt 64 -xnbf 2,3 -tr
```

`bexhoma status` shows running experiments, and `bexhoma summary -e <code>`
re-evaluates a finished experiment from its result folder without a cluster.

# Software design

Bexhoma separates *what* is benchmarked from *how* it is run
(\autoref{fig:architecture}). A local orchestrator, the Python process,
plans the experiment and drives Kubernetes. Everything else runs in the
cluster: the system under test (SUT) with optional worker pods, a Prometheus
monitor [@Rabenstein2015Prometheus] with cAdvisor, loader jobs, benchmarker
jobs, a Redis message queue that synchronizes parallel pods, and an evaluator.
Results land on a shared volume and are copied to the local result folder.

![Components of a Bexhoma experiment. The orchestrator triggers loading and
maintenance; benchmarker pods send queries to the SUT; the monitor collects
metrics of all components; the evaluator reads the stored
observations.\label{fig:architecture}](docs/experiment-with-orchestrator.png){ width=85% }

**Generic core, declarative systems.** The core modules contain no DBMS
names. Everything a DBMS needs (its Kubernetes manifest, the command to run
scripts, its JDBC connection, its script folders, and which benchmarks it
supports) lives in its entry in `cluster.config`. A missing benchmark key
means the DBMS is not offered for that benchmark.

**Benchmarks as self-registering packages.** Each benchmark is one folder in
`bexhoma/benchmarks/` with a fixed set of classes. A registry discovers the
folders at import time; generic code never imports a specific benchmark.
Contract tests enforce both rules, and check every benchmark for completeness.

**Explicit phases and tests.** An experiment moves through labelled phases
(schema, data, index, reset, benchmark) whose timestamps are stored on pods
and volumes, so a loaded volume can be reused safely. Each run ends with
automated plausibility tests, and failed loads stop the experiment instead of
producing silently wrong numbers; a volume is only marked as loaded after a
successful load.

## Adding a DBMS

A DBMS is added without changing Python code:

1. Write a Kubernetes manifest `k8s/deploymenttemplate-NewDBMS.yml`, starting
   from the provided skeleton.
2. Add scripts per benchmark in `experiments/<benchmark>/NewDBMS/`: schema,
   indexes, checks, and optionally reset and durability scripts and a
   declaration of DDL parameters.
3. Provide the client side in `images/`: a loader image for TPC-H, TPC-DS,
   and SSB (`images/<benchmark>/loader_<dbms>`, with a job template in
   `k8s/`), and the JDBC driver, YCSB binding, BenchBase profile, or HammerDB
   client in the driver images where it is not yet included.
4. Add an entry to the `dockers` section of `cluster.config`:

```python
'NewDBMS': {
    'loadData': 'newsql -d {database} < {scriptname}',
    'storage_prefix': 'newdbms',
    'template': {'alias': 'General-X', 'dialect': 'PostgreSQL',
                 'JDBC': {'driver': 'org.newdbms.Driver',
                          'url': 'jdbc:newdbms://{serverip}:9091/{database}',
                          'auth': ['user', 'password'], 'jar': 'newdbms.jar'}},
    'benchmarks': {
        'tpch': {'loading_template': 'jobtemplate-loading-tpch-NewDBMS.yml',
                 'reset_scripts': ['reset-tpch.sql']},
        'ycsb': {'loading_parameters': {'BEXHOMA_DBMS_TYPE': 'jdbc'}},
    },
},
```

`-dbms NewDBMS` is then accepted by `tpch` and `ycsb`. Optional keys cover
environment variables of SUT and jobs, worker nodes of distributed systems,
connection poolers, multi-tenancy, and variants that depend on command-line
options.

## Adding a benchmark

A benchmark is a folder that registers itself through a descriptor:

```text
bexhoma/benchmarks/mybench/
  __init__.py    DESCRIPTOR: name, result types, classes, entry script
  benchmark.py   workload description and evaluator factory
  experiment.py  jobs of loader and benchmarker, asset folder
  evaluator.py   parses pod logs into pandas DataFrames
  collector.py   compares several experiments
  cli.py         command line, built on the shared base parser
```

The evaluator maps the tool's own column names to common ones, so that
summaries, monitoring tables, and cross-experiment comparisons work without
further code. Container images for the driver go to `images/mybench/`, and
job templates to `k8s/`.

# Features

**Workloads.** TPC-H (optionally with refresh streams), TPC-DS, and SSB via
DBMS-Benchmarker; TPC-C via HammerDB and BenchBase, plus further BenchBase
workloads; YCSB; hardware micro-benchmarks (fio, sysbench, netperf, sockperf)
without a DBMS.

**Systems.** More than 20 DBMS, including PostgreSQL, MySQL, MariaDB,
MariaDB ColumnStore, MonetDB, ClickHouse, Citus, CockroachDB, YugabyteDB,
TiDB, Cassandra, Redis, Valkey, Dragonfly, Garnet, PgDuckDB, PgBouncer, and
external database services. Tested on AWS, Google Cloud, Azure, IBM Cloud,
Oracle Cloud, on-premises clusters, and Minikube.

**Configuring the system under test.** Without editing templates or scripts,
and many as comma-separated sweeps within one experiment:

- server options and `emptyDir` volumes (e.g., tmpfs) of any container via
  `--set`;
- DDL parameters filled into the schema scripts (`-xddl`, e.g., fill factor);
- durability during loading only (`-xld durable|relaxed|unsafe`), restored
  before benchmarking;
- indexes, constraints, and statistics after loading (`-xii -xic -xis`);
- a uniform reset before each round (`-ar`): statistics, checkpoint or flush,
  activity counters;
- CPU and RAM requests and limits, GPUs, node placement, storage class and
  size;
- workers, replicas, and shards of distributed DBMS; connection-pool sizes;
- multi-tenancy as schema, database, or container per tenant
  [@Erdelt2026MultiTenant].

**Experiment control.**

- parameter grids over DBMS, their configuration, scale factor, client pods,
  and repetitions;
- parallel data generation and loading; scale-out of drivers to $n$ pods
  with synchronized start and a constant total number of threads;
- persistent volumes that skip reloading, labelled with how they were loaded;
- a cluster-wide limit on concurrent SUTs for shared clusters.

**Observation and evaluation.**

- hardware metrics of SUT, loaders, and drivers via Prometheus, plus
  application metrics via DBMS exporters;
- SUT restart and out-of-memory detection with data-survival checks;
- per-pod, per-phase, and per-experiment tables as pandas DataFrames
  [@reback2020pandas; @mckinney-proc-scipy-2010], usable in Jupyter
  [@Kluyver2016jupyter];
- a tiered Markdown report and machine-readable result contract;
- an optional, bounded language-model agent that designs experiments from a
  versioned catalog and interprets the report.

# Research impact statement

Bexhoma has been developed in the open since 2019 and is published on PyPI.
It was the experimental platform for a series of peer-reviewed studies:
repeatable cloud-based DBMS benchmarking [@Erdelt2021Framework], the
orchestration of benchmarking with Kubernetes [@Erdelt2022Orchestrating],
the cloud-native adoption of classical benchmarks with scaled-out drivers
[@Erdelt2024CloudNative], and a study of multi-tenant architectures in
PostgreSQL [@Erdelt2026MultiTenant]. It also served as the cluster environment for evaluating
DBMS-Benchmarker [@Erdelt2022DBMSBenchmarker]. Each documented example is
backed by one of 36 test scripts (each in Bash and PowerShell) whose logs are versioned in the
repository and summarized in a public status badge, so readers can compare
their own runs with ours.

# AI usage disclosure

<!-- TODO (author): confirm or correct the tools, versions and scope below. -->
Generative AI coding assistants (Anthropic Claude via Claude Code) assisted in refactoring, writing tests, and drafting documentation
of the software. A first draft of this paper was produced with
Claude Opus 5.5 from the repository's README and documentation. The author
made all design decisions, reviewed and edited all generated code, text, and
references, verified every reference against its DOI, and validated changes
with the unit-test suite and the documented cluster runs.

# Acknowledgements

<!-- TODO (author): add funding sources and grant numbers, and contributors. -->
We thank all contributors to Bexhoma and the developers of the integrated
open-source benchmark tools.

# References
