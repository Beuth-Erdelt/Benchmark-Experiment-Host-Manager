# Benchmark Experiment Host Manager — Docker Images

This folder contains Docker images for all components of the Bexhoma benchmarking
experiments: data generators, workload drivers, loaders, evaluators, and monitoring.

## Orchestration of Benchmarking Experiments

<p align="center">
    <img src="https://raw.githubusercontent.com/Beuth-Erdelt/Benchmark-Experiment-Host-Manager/v0.5.6/docs/experiment-with-orchestrator.png" width="800">
</p>

For full power, use this tool as an orchestrator as in [2]. It also starts a monitoring
container using [Prometheus](https://prometheus.io/) and a metrics collector container
using [cAdvisor](https://github.com/google/cadvisor). For analytical use cases, the
Python package [dbmsbenchmarker](https://github.com/Beuth-Erdelt/DBMS-Benchmarker), [3],
is used as query executor and evaluator as in [1,2]. For transactional use cases,
HammerDB's TPC-C, Benchbase's TPC-C and YCSB are used as drivers for generating and
loading data and for running the workload as in [4].

---

## Licences of third-party components

The images are published on Docker Hub, so they redistribute the software of others they contain.
An image that adds such components (JDBC drivers, YCSB, redis-cli, TPC data generators, ...) has a `NOTICE` next to its Dockerfile, which is copied to `/licenses/NOTICE`, and its Dockerfile puts the licence texts of the versions used into `/licenses/`.
When you add or update a component, update the `NOTICE`, the licence texts in the Dockerfile and [THIRD_PARTY.md](../THIRD_PARTY.md).
The generator images of TPC-H, TPC-DS and SSB must keep the TPC EULA and the legend "THE TPC SOFTWARE IS AVAILABLE WITHOUT CHARGE FROM TPC." (TPC EULA, clause 9).

---

## User of the containers

| Images | User | Reason |
|---|---|---|
| Loaders | `1000:1000` | They only read the raw data and write to `/tmp`. |
| Loaders of Db2 and SQL Server | root | They install the client of the vendor when the container starts, because its licence does not allow to ship it. |
| Generators | root | They write to the volume `bexhoma-data`, whose folders belong to root. |
| Benchmarkers, evaluator | root | They write to `/results`, for DBMSBenchmarker and the evaluator the volume `bexhoma-results`, whose folders belong to root. |

A new loader sets `USER 1000:1000` as well (`tests/test_tool_exit.py` checks it) and writes to `/tmp` only, not to the folder of the raw data or to `~`.

---

## Subfolders

### Analytical query workloads

| Folder | Role | Description |
|---|---|---|
| [`benchmarker_dbmsbenchmarker/`](benchmarker_dbmsbenchmarker/) | Benchmarker | Runs [DBMSBenchmarker](https://github.com/Beuth-Erdelt/DBMS-Benchmarker) query workloads against a target DBMS over JDBC. Supports parallel streams, multi-tenant modes (schema / database / container), and synchronized start across pods. |
| [`evaluator_dbmsbenchmarker/`](evaluator_dbmsbenchmarker/) | Evaluator | Serves the DBMSBenchmarker results dashboard (port 8050) and a Jupyter Notebook server (port 8888) for post-experiment analysis. |

Both images are built from a `Dockerfile_template`; the `{version}` placeholder is
replaced by `create_Dockerfiles.py` with the target DBMSBenchmarker Git tag.

**Supported DBMS (JDBC drivers bundled):** PostgreSQL, MySQL, MariaDB, MonetDB,
SingleStore, YugabyteDB, ClickHouse.

---

### TPC-C / YCSB transactional workloads

| Folder | Role | Description |
|---|---|---|
| [`benchbase/`](benchbase/) | Generator + Benchmarker | Runs [Benchbase](https://github.com/cmu-db/benchbase) TPC-C or YCSB workloads. Two separate Dockerfiles: `Dockerfile_generator` (schema creation and data loading) and `Dockerfile_benchmarker` (timed workload execution). |
| [`hammerdb/benchmarker/`](hammerdb/benchmarker/) | Benchmarker | Runs [HammerDB](https://www.hammerdb.com/) TPC-C timed driver. Generates a `benchmark.tcl` script at runtime based on `HAMMERDB_TYPE` and runs it via `hammerdbcli`. |
| [`hammerdb/generator/`](hammerdb/generator/) | Generator | Runs HammerDB `buildschema` to create and populate the TPC-C schema. |
| [`ycsb/benchmarker/`](ycsb/benchmarker/) | Benchmarker | Runs [YCSB](https://github.com/brianfrankcooper/YCSB) workloads (a–f) against an already-loaded dataset. |
| [`ycsb/generator/`](ycsb/generator/) | Generator | Runs `ycsb load` to populate the target DBMS with a YCSB dataset. Each pod loads a distinct key-range partition. |

**HammerDB supported backends:** PostgreSQL, MySQL, MariaDB, Citus.

**YCSB supported backends:** JDBC (PostgreSQL, MySQL, MariaDB, MonetDB, SingleStore,
YugabyteDB), Redis, Redis Cluster.

---

### TPC-DS / TPC-H data generation and loading

Both benchmarks follow a two-phase approach: a generator pod writes flat files to a
shared persistent volume, then one or more loader pods import those files into the DBMS.

#### TPC-DS

| Folder | Role | Description |
|---|---|---|
| [`tpcds/generator/`](tpcds/generator/) | Generator | Runs the TPC-DS `dsdgen` tool to produce flat files. Supports parallel generation across pods and optional persistent storage. |
| [`tpcds/loader_postgresql/`](tpcds/loader_postgresql/) | Loader | Loads TPC-DS flat files into PostgreSQL via `psql \COPY`. |
| [`tpcds/loader_mysql/`](tpcds/loader_mysql/) | Loader | Loads TPC-DS flat files into MySQL. |
| [`tpcds/loader_mariadb/`](tpcds/loader_mariadb/) | Loader | Loads TPC-DS flat files into MariaDB. |
| [`tpcds/loader_monetdb/`](tpcds/loader_monetdb/) | Loader | Loads TPC-DS flat files into MonetDB. |
| [`tpcds/loader_clickhouse/`](tpcds/loader_clickhouse/) | Loader | Loads TPC-DS flat files into ClickHouse (also ClickHouseCluster) via `clickhouse-client INSERT ... FORMAT CSV`. |
| [`tpcds/loader_starrocks/`](tpcds/loader_starrocks/) | Loader | Loads TPC-DS flat files into StarRocks via Stream Load (`curl`), empty strings as NULL. |
| [`tpcds/loader_doris/`](tpcds/loader_doris/) | Loader | Loads TPC-DS flat files into Doris via Stream Load (`curl`), empty strings as NULL. |
| [`tpcds/loader_trino/`](tpcds/loader_trino/) | Loader | Fills the TPC-DS tables of Trino from its built-in generator with `INSERT ... SELECT` (`curl`). |
| [`tpcds/loader_db2/`](tpcds/loader_db2/) | Loader | Loads TPC-DS flat files into IBM Db2 as remote external tables (`ibm_db`). |

The `dsdgen` binary and `tpcds.idx` index file must be present in
`tpcds/generator/` before building the image (not included due to TPC licensing).

#### TPC-H

| Folder | Role | Description |
|---|---|---|
| [`tpch/generator/`](tpch/generator/) | Generator | Runs the TPC-H `dbgen` tool to produce flat files. Supports parallel generation across pods and optional persistent storage. |
| [`tpch/loader_postgresql/`](tpch/loader_postgresql/) | Loader | Loads TPC-H flat files into PostgreSQL via `psql \COPY`. |
| [`tpch/loader_mysql/`](tpch/loader_mysql/) | Loader | Loads TPC-H flat files into MySQL. |
| [`tpch/loader_mariadb/`](tpch/loader_mariadb/) | Loader | Loads TPC-H flat files into MariaDB. |
| [`tpch/loader_monetdb/`](tpch/loader_monetdb/) | Loader | Loads TPC-H flat files into MonetDB. |
| [`tpch/loader_clickhouse/`](tpch/loader_clickhouse/) | Loader | Loads TPC-H flat files into ClickHouse (also ClickHouseCluster) via `clickhouse-client INSERT ... FORMAT CSV`. |
| [`tpch/loader_starrocks/`](tpch/loader_starrocks/) | Loader | Loads TPC-H flat files into StarRocks via Stream Load (`curl`). |
| [`tpch/loader_doris/`](tpch/loader_doris/) | Loader | Loads TPC-H flat files into Doris via Stream Load (`curl`). |
| [`tpch/loader_trino/`](tpch/loader_trino/) | Loader | Fills the TPC-H tables of Trino from its built-in generator with `INSERT ... SELECT` (`curl`). |
| [`tpch/loader_sqlserver/`](tpch/loader_sqlserver/) | Loader | Loads TPC-H flat files into SQL Server via `bcp`. |
| [`tpch/loader_oracle/`](tpch/loader_oracle/) | Loader | Loads TPC-H flat files into Oracle Database via SQL*Loader (`sqlldr`). |
| [`tpch/loader_db2/`](tpch/loader_db2/) | Loader | Loads TPC-H flat files into IBM Db2 as remote external tables (`ibm_db`). |

The `dbgen` binary and `dists.dss` file must be present in `tpch/generator/`
before building the image (not included due to TPC licensing).

---

### Hardware benchmarks

The hardware benchmark follows a benchmarker-SUT pattern: the SUT container
runs an SSH daemon with sysbench and fio installed; the benchmarker connects
via SSH and triggers workloads remotely.

| Folder | Role | Description |
|---|---|---|
| [`hardware/benchmarker/`](hardware/benchmarker/) | Benchmarker | Connects to the SUT via SSH and runs sysbench (CPU/memory) or fio (disk I/O) workloads. Participates in the standard Bexhoma Redis-based pod synchronisation. |
| [`hardware/sut/`](hardware/sut/) | SUT | Runs an SSH daemon. Has sysbench and fio installed. Accepts workload commands from the benchmarker; no Bexhoma coordination logic runs here. |

---

### Infrastructure

| Folder | Role | Description |
|---|---|---|
| [`monitoring/`](monitoring/) | Monitoring | Runs a [Prometheus](https://prometheus.io/) instance. The scrape configuration is supplied at runtime via the `BEXHOMA_WORKERS` environment variable. |

---

## References

If you use Bexhoma in work contributing to a scientific publication, we kindly ask that
you cite our application note [2] or [1]:

[1] [A Framework for Supporting Repetition and Evaluation in the Process of Cloud-Based DBMS Performance Benchmarking](https://doi.org/10.1007/978-3-030-84924-5_6)
> Erdelt P.K. (2021)
> A Framework for Supporting Repetition and Evaluation in the Process of Cloud-Based DBMS Performance Benchmarking.
> In: Nambiar R., Poess M. (eds) Performance Evaluation and Benchmarking. TPCTC 2020.
> Lecture Notes in Computer Science, vol 12752. Springer, Cham.
> https://doi.org/10.1007/978-3-030-84924-5_6

[2] [Orchestrating DBMS Benchmarking in the Cloud with Kubernetes](https://doi.org/10.1007/978-3-030-94437-7_6)
> Erdelt P.K. (2022)
> Orchestrating DBMS Benchmarking in the Cloud with Kubernetes.
> In: Nambiar R., Poess M. (eds) Performance Evaluation and Benchmarking. TPCTC 2021.
> Lecture Notes in Computer Science, vol 13169. Springer, Cham.
> https://doi.org/10.1007/978-3-030-94437-7_6

[3] [DBMS-Benchmarker: Benchmark and Evaluate DBMS in Python](https://doi.org/10.21105/joss.04628)
> Erdelt P.K., Jestel J. (2022).
> DBMS-Benchmarker: Benchmark and Evaluate DBMS in Python.
> Journal of Open Source Software, 7(79), 4628
> https://doi.org/10.21105/joss.04628

[4] [A Cloud-Native Adoption of Classical DBMS Performance Benchmarks and Tools](https://doi.org/10.1007/978-3-031-68031-1_9)
> Erdelt, P.K. (2024).
> A Cloud-Native Adoption of Classical DBMS Performance Benchmarks and Tools.
> In: Nambiar, R., Poess, M. (eds) Performance Evaluation and Benchmarking. TPCTC 2023.
> Lecture Notes in Computer Science, vol 14247. Springer, Cham.
> https://doi.org/10.1007/978-3-031-68031-1_9
