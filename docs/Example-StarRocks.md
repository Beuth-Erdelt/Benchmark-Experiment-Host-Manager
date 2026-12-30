# Example: Benchmark StarRocks

This example shows how to benchmark StarRocks with TPC-H, TPC-DS and SSB on a single node and on a cluster managed by bexhoma.

<img src="https://raw.githubusercontent.com/Beuth-Erdelt/Benchmark-Experiment-Host-Manager/master/docs/workflow-sketch-simple.png"/>

[StarRocks](https://docs.starrocks.io/) is a vectorized MPP column store for analytical workloads, a Linux Foundation project under the Apache License 2.0, which allows publishing benchmark results.
Bexhoma runs it shared-nothing by default, as a single node (`StarRocks`: the all-in-one image `starrocks/allin1-ubuntu` runs one frontend (FE: SQL, catalog, planning) and one backend (BE: storage, execution)) or as a cluster (`StarRocksCluster`: one frontend and `-nw` backends in pods of their own, see [Cluster](#cluster)).
`StarRocksS3` is the single node in shared-data mode, with its tables in object storage (S3), see [Shared-Data](#shared-data); `StarRocksClusterS3` is a cluster in this mode, see [Shared-Data Cluster](#shared-data-cluster).
Queries run over JDBC (MySQL protocol of the frontend), loaders send Stream Load (HTTP) per file.

**The results are not official benchmark results.
Exact performance depends on a number of parameters.
You may get different results.
These examples are solely to illustrate how to use bexhoma and show the result evaluation.**

References:
1. [StarRocks](https://docs.starrocks.io/)
1. [StarRocks in Docker](https://hub.docker.com/r/starrocks/allin1-ubuntu), frontend [fe-ubuntu](https://hub.docker.com/r/starrocks/fe-ubuntu), backend [be-ubuntu](https://hub.docker.com/r/starrocks/be-ubuntu)
1. [Stream Load](https://docs.starrocks.io/docs/loading/StreamLoad/)
1. [Table design: key models, sort keys, partitions, buckets](https://docs.starrocks.io/docs/table_design/table_types/)
1. [TPC-H](https://www.tpc.org/tpch/)
1. [TPC-DS](https://www.tpc.org/tpcds/)
1. [Star Schema Benchmark](https://www.cs.umb.edu/~poneil/StarSchemaB.PDF)
1. [Orchestrating DBMS Benchmarking in the Cloud with Kubernetes](https://doi.org/10.1007/978-3-030-94437-7_6)
1. [A Cloud-Native Adoption of Classical DBMS Performance Benchmarks and Tools](https://doi.org/10.1007/978-3-031-68031-1_9)
1. Test script of this page: [test-docs-starrocks.sh](https://github.com/Beuth-Erdelt/Benchmark-Experiment-Host-Manager/blob/master/scripts/test-docs-starrocks.sh), [test-docs-starrocks.ps1](https://github.com/Beuth-Erdelt/Benchmark-Experiment-Host-Manager/blob/master/scripts/test-docs-starrocks.ps1)


## Perform TPC-H Benchmark

You will have to change the node selectors there (to names of nodes, that exist in your cluster - or to leave out the corresponding parameters):
```bash
BEXHOMA_NODE_SUT="cl-worker36"
BEXHOMA_NODE_LOAD="cl-worker38"
BEXHOMA_NODE_BENCHMARK="cl-worker38"
LOG_DIR="./logs_tests"
BEXHOMA_MS=10
BEXHOMA_STORAGE_CLASS="nvme"

mkdir -p $LOG_DIR
```

The experiment is run with the [tpch file](https://github.com/Beuth-Erdelt/Benchmark-Experiment-Host-Manager/blob/master/tpch.py).

Example:
```bash
bexhoma tpch \
  -dbms StarRocks \
  -sf 1 \
  -nc 1 \
  -ne 1 \
  -nlp 8 \
  -xdt \
  -ms $BEXHOMA_MS \
  -lc 16 \
  -lr 64Gi \
  -rc 16 \
  -rr 64Gi \
  -rnn $BEXHOMA_NODE_SUT -rnl $BEXHOMA_NODE_LOAD -rnb $BEXHOMA_NODE_BENCHMARK \
  -ks no \
  run &>$LOG_DIR/docs_tpch_starrocks.log
```

### Example Result

<details>
<summary>Show <a href="https://github.com/Beuth-Erdelt/Benchmark-Experiment-Host-Manager/blob/master/logs_tests/docs_tpch_starrocks_summary.md" target="_blank" rel="noopener">docs_tpch_starrocks.log</a></summary>

```markdown
## Show Summary

### Workload
TPC-H Queries SF=1
* Type: tpch
* Duration: 383s 
* Code: 1795948256
* This includes the reading queries of TPC-H.
* This experiment compares run time and resource consumption of TPC-H queries in different DBMS.
  * TPC-H (SF=1) data is loaded and benchmark is executed.
  * Query ordering is Q1 - Q22.
  * All instances use the same query parameters.
  * Timeout per query is 1800.
  * Data transfer volume per query is also measured.
  * Load durability is relaxed (-xld; restored after the load).
  * Experiment uses bexhoma version 0.13.1.
  * Experiment is limited to DBMS ['StarRocks'].
  * Import is handled by 8 processes (pods).
  * Loading is fixed to cl-worker38.
  * Benchmarking is fixed to cl-worker38.
  * SUT is fixed to cl-worker36.
  * Loading is tested with [1] threads, split into [8] pods.
  * Benchmarking is tested with [1] threads, split into [1] pods.
  * Benchmarking is run as [1] times the number of benchmarking pods.
  * Experiment is run once.
  * Maximum DBMS across the whole cluster is 10.
  * SUT requests 16 CPU and 64Gi RAM. CPU limit is 16. RAM limit is 64Gi.

### Connections
* starrocks-1-1-1-1-1 uses docker image starrocks/allin1-ubuntu:4.1.8
  * RAM:2164173156352
  * CPU:INTEL(R) XEON(R) PLATINUM 8570
  * Cores:224
  * host:6.8.0-147-generic
  * node:cl-worker36
  * disk:639718
  * datadisk:1736
  * cpu_list:0-223
  * requests_cpu:16
  * requests_memory:64Gi
  * limits_cpu:16
  * limits_memory:64Gi
  * resources_total: 16.0 CPU, 64.0 GiB RAM requested in 1 pods
    * sut: 1 x, 16.0 CPU, 64.0 GiB RAM
  * load_durability: relaxed
  * eval_parameters
    * code:1795948256

### Ingestion
* StarRocks-1: 50 of 50 units ok

### SUT Container Restarts
* bexhoma-sut-starrocks-1-1795948256-855bbf99d8-z9zgc: 0

### Workflow

#### Actual

* DBMS StarRocks-1 - Experiment 1 Client 1: tpch (1 pods)

#### Planned

* DBMS StarRocks-1 - Experiment 1 Client 1: tpch (1 pods)

### Loading

#### Per Run

| DBMS          |   experiment_run |   SF |   time_load |   time_preload |   time_generate |   time_ingest |   time_postload |   loading_pods |   threads | tenant_id   | type_tenants   |   num_tenants | vol_tenants   |   Throughput [SF/h] | loading_inherited   |
|:--------------|-----------------:|-----:|------------:|---------------:|----------------:|--------------:|----------------:|---------------:|----------:|:------------|:---------------|--------------:|:--------------|--------------------:|:--------------------|
| StarRocks-1-1 |                1 |    1 |       45.00 |           5.00 |           20.00 |          5.00 |            6.00 |              8 |         0 |             | None           |             0 | False         |               80.00 | False               |

### Benchmarking

#### Per Connection

| connection          | phase           | job               |   experiment_run |   client |   benchmark_run |   child |   SF |   num_of_queries |   num_of_executions |   time [s] |   Geo Times [s] |   Power@Size [~Q/h] |   Throughput@Size |   tenant_id |
|:--------------------|:----------------|:------------------|-----------------:|---------:|----------------:|--------:|-----:|-----------------:|--------------------:|-----------:|----------------:|--------------------:|------------------:|------------:|
| starrocks-1-1-1-1-1 | starrocks-1-1-1 | starrocks-1-1-1-1 |                1 |        1 |               1 |       1 | 1.00 |               22 |                  22 |          7 |            0.09 |            46925.77 |          11314.29 |          -1 |

#### Per Phase

| DBMS            | phase           |   experiment_run |   client |   benchmark_run |   pod_count |   SF |   num_of_queries |   num_of_executions |   time [s] |   Geo Times [s] |   Power@Size [~Q/h] |   Throughput@Size |   tenant_id |
|:----------------|:----------------|-----------------:|---------:|----------------:|------------:|-----:|-----------------:|--------------------:|-----------:|----------------:|--------------------:|------------------:|------------:|
| starrocks-1-1-1 | starrocks-1-1-1 |                1 |        1 |               1 |           1 | 1.00 |               22 |                  22 |          7 |            0.09 |            46925.77 |          11314.29 |          -1 |

#### Query Completion per Phase

| phase           |   pods | Pricing Summary Report (TPC-H Q1)   | Minimum Cost Supplier Query (TPC-H Q2)   | Shipping Priority (TPC-H Q3)   | Order Priority Checking Query (TPC-H Q4)   | Local Supplier Volume (TPC-H Q5)   | Forecasting Revenue Change (TPC-H Q6)   | Volume Shipping Query (TPC-H Q7)   | National Market Share (TPC-H Q8)   | Product Type Profit Measure (TPC-H Q9)   | Returned Item Reporting Query (TPC-H Q10)   | Important Stock Identification (TPC-H Q11)   | Shipping Modes and Order Priority (TPC-H Q12)   | Customer Distribution (TPC-H Q13)   | Promotion Effect Query (TPC-H Q14)   | Top Supplier Query (TPC-H Q15)   | Parts/Supplier Relationship (TPC-H Q16)   | Small-Quantity-Order Revenue (TPC-H Q17)   | Large Volume Customer (TPC-H Q18)   | Discounted Revenue (TPC-H Q19)   | Potential Part Promotion (TPC-H Q20)   | Suppliers Who Kept Orders Waiting Query (TPC-H Q21)   | Global Sales Opportunity Query (TPC-H Q22)   | complete   |
|:----------------|-------:|:------------------------------------|:-----------------------------------------|:-------------------------------|:-------------------------------------------|:-----------------------------------|:----------------------------------------|:-----------------------------------|:-----------------------------------|:-----------------------------------------|:--------------------------------------------|:---------------------------------------------|:------------------------------------------------|:------------------------------------|:-------------------------------------|:---------------------------------|:------------------------------------------|:-------------------------------------------|:------------------------------------|:---------------------------------|:---------------------------------------|:------------------------------------------------------|:---------------------------------------------|:-----------|
| starrocks-1-1-1 |      1 | 1/1                                 | 1/1                                      | 1/1                            | 1/1                                        | 1/1                                | 1/1                                     | 1/1                                | 1/1                                | 1/1                                      | 1/1                                         | 1/1                                          | 1/1                                             | 1/1                                 | 1/1                                  | 1/1                              | 1/1                                       | 1/1                                        | 1/1                                 | 1/1                              | 1/1                                    | 1/1                                                   | 1/1                                          | yes        |

Pods that completed each query, out of the pods the phase ran (`completed/pods`). Counted per phase, so a failure in one phase does not change another phase's row. `complete` = every pod completed every active query.

### Latency of Timer Execution [ms]
| Queries                                             |   starrocks-1-1-1-1-1 |
|:----------------------------------------------------|----------------------:|
| Pricing Summary Report (TPC-H Q1)                   |                136.34 |
| Minimum Cost Supplier Query (TPC-H Q2)              |                140.90 |
| Shipping Priority (TPC-H Q3)                        |                 87.08 |
| Order Priority Checking Query (TPC-H Q4)            |                 56.62 |
| Local Supplier Volume (TPC-H Q5)                    |                 87.83 |
| Forecasting Revenue Change (TPC-H Q6)               |                 36.06 |
| Volume Shipping Query (TPC-H Q7)                    |                107.44 |
| National Market Share (TPC-H Q8)                    |                 89.68 |
| Product Type Profit Measure (TPC-H Q9)              |                 90.61 |
| Returned Item Reporting Query (TPC-H Q10)           |                 87.37 |
| Important Stock Identification (TPC-H Q11)          |                 67.21 |
| Shipping Modes and Order Priority (TPC-H Q12)       |                 54.89 |
| Customer Distribution (TPC-H Q13)                   |                100.62 |
| Promotion Effect Query (TPC-H Q14)                  |                 64.85 |
| Top Supplier Query (TPC-H Q15)                      |                118.68 |
| Parts/Supplier Relationship (TPC-H Q16)             |                118.98 |
| Small-Quantity-Order Revenue (TPC-H Q17)            |                 43.53 |
| Large Volume Customer (TPC-H Q18)                   |                 76.37 |
| Discounted Revenue (TPC-H Q19)                      |                 43.99 |
| Potential Part Promotion (TPC-H Q20)                |                 61.44 |
| Suppliers Who Kept Orders Waiting Query (TPC-H Q21) |                 88.41 |
| Global Sales Opportunity Query (TPC-H Q22)          |                 47.50 |

### Errors (failed queries)

No errors

### Warnings (result mismatch)

No warnings

### Tests
* TEST passed: Loading measured in this experiment
* TEST passed: Data parameters as requested
* TEST passed: Init scripts without errors
* TEST passed: Loader pods without errors
* TEST passed: Loading completed without failures
* TEST passed: No SUT container restarts
* TEST skipped: SUT data survived container restarts (no restarts)
* TEST passed: SUT pods not replaced
* TEST passed: Host information complete
* TEST passed: Geo Times [s] contains no 0 or NaN
* TEST passed: Power@Size [~Q/h] contains no 0 or NaN
* TEST passed: Throughput@Size contains no 0 or NaN
* TEST passed: No SQL errors
* TEST passed: No SQL warnings
* TEST passed: All active queries counted in the totals
* TEST skipped: EXPLAIN captured for every active query (-se/--store-explain not used)
* TEST passed: Workflow as planned
* TEST passed: Results of all benchmarker pods
* TEST passed: Benchmarker pods without errors

Test successful!
```

</details>

This
* starts a clean instance of StarRocks (`-dbms`)
  * with 16 CPUs and 64 GiB RAM (`-rc`, `-lc`, `-rr`, `-lr`)
  * data directory inside the container
* creates the TPC-H schema (Duplicate Key tables, sorted and hashed by their primary key)
* starts 8 loader pods (`-nlp`)
  * with a data generator (init container) each, which generates a share of TPC-H data of SF=1 (`-sf`)
  * and a loading container each, which sends the flat files with Stream Load
* runs the check script (row counts, sizes, tablets)
* runs 1 stream of the 22 TPC-H queries (`-ne`) and measures the data transfer volume per query (`-xdt`)
* removes the SUT at the end (`-ks no`)
* shows a summary

### Status

You can watch the status while benchmark is running via `bexhoma status`.

### Cleanup

The script is supposed to clean up and remove everything from the cluster that is related to the experiment after finishing.
If something goes wrong, you can also clean up manually with `bexperiment stop` (removes everything) or `bexperiment stop -e <code>` (removes everything that is related to the experiment `<code>`).

### Evaluate Results

At the end of a benchmark you will see a summary; `bexhoma summary -e <code>` shows it again.


## Monitoring

```bash
bexhoma tpch \
  -dbms StarRocks \
  -sf 10 \
  -xqr 10 \
  -nc 1 \
  -ne 1 \
  -nlp 8 \
  -xdt \
  -m \
  -ma \
  -ms $BEXHOMA_MS \
  -lc 16 \
  -lr 64Gi \
  -rc 16 \
  -rr 64Gi \
  -rnn $BEXHOMA_NODE_SUT -rnl $BEXHOMA_NODE_LOAD -rnb $BEXHOMA_NODE_BENCHMARK \
  -ks no \
  run &>$LOG_DIR/docs_tpch_starrocks_monitoring.log
```

### Example Result

<details>
<summary>Show <a href="https://github.com/Beuth-Erdelt/Benchmark-Experiment-Host-Manager/blob/master/logs_tests/docs_tpch_starrocks_monitoring_summary.md" target="_blank" rel="noopener">docs_tpch_starrocks_monitoring.log</a></summary>

```markdown
## Show Summary

### Workload
TPC-H Queries SF=10
* Type: tpch
* Duration: 513s 
* Code: 1795964317
* This includes the reading queries of TPC-H.
* This experiment compares run time and resource consumption of TPC-H queries in different DBMS.
  * TPC-H (SF=10) data is loaded and benchmark is executed.
  * Query ordering is Q1 - Q22.
  * All instances use the same query parameters.
  * Timeout per query is 1800.
  * Data transfer volume per query is also measured.
  * Load durability is relaxed (-xld; restored after the load).
  * Experiment uses bexhoma version 0.13.1.
  * System metrics are monitored by a cluster-wide installation for the SUT.
  * Application metrics are monitored by sidecar containers.
  * Experiment is limited to DBMS ['StarRocks'].
  * Import is handled by 8 processes (pods).
  * Loading is fixed to cl-worker38.
  * Benchmarking is fixed to cl-worker38.
  * SUT is fixed to cl-worker36.
  * Each query is repeated 10 times.
  * Loading is tested with [1] threads, split into [8] pods.
  * Benchmarking is tested with [1] threads, split into [1] pods.
  * Benchmarking is run as [1] times the number of benchmarking pods.
  * Experiment is run once.
  * Maximum DBMS across the whole cluster is 10.
  * SUT requests 16 CPU and 64Gi RAM. CPU limit is 16. RAM limit is 64Gi.

### Connections
* starrocks-1-1-1-1-1 uses docker image starrocks/allin1-ubuntu:4.1.8
  * RAM:2164173156352
  * CPU:INTEL(R) XEON(R) PLATINUM 8570
  * Cores:224
  * host:6.8.0-147-generic
  * node:cl-worker36
  * disk:720528
  * datadisk:7306
  * cpu_list:0-223
  * requests_cpu:16
  * requests_memory:64Gi
  * limits_cpu:16
  * limits_memory:64Gi
  * resources_total: 16.0 CPU, 64.0 GiB RAM requested in 1 pods
    * sut: 1 x, 16.0 CPU, 64.0 GiB RAM
  * load_durability: relaxed
  * eval_parameters
    * code:1795964317

### Ingestion
* StarRocks-1: 50 of 50 units ok

### SUT Container Restarts
* bexhoma-sut-starrocks-1-1795964317-5dc4b78554-jjk7q: 0

### Workflow

#### Actual

* DBMS StarRocks-1 - Experiment 1 Client 1: tpch (1 pods)

#### Planned

* DBMS StarRocks-1 - Experiment 1 Client 1: tpch (1 pods)

### Loading

#### Per Run

| DBMS          |   experiment_run |   SF |   time_load |   time_preload |   time_generate |   time_ingest |   time_postload |   loading_pods |   threads | tenant_id   | type_tenants   |   num_tenants | vol_tenants   |   Throughput [SF/h] | loading_inherited   |
|:--------------|-----------------:|-----:|------------:|---------------:|----------------:|--------------:|----------------:|---------------:|----------:|:------------|:---------------|--------------:|:--------------|--------------------:|:--------------------|
| StarRocks-1-1 |                1 |   10 |       77.00 |           6.00 |           18.00 |         40.00 |            5.00 |              8 |         0 |             | None           |             0 | False         |              467.53 | False               |

### Benchmarking

#### Per Connection

| connection          | phase           | job               |   experiment_run |   client |   benchmark_run |   child |    SF |   num_of_queries |   num_of_executions |   time [s] |   Geo Times [s] |   Power@Size [~Q/h] |   Throughput@Size |   tenant_id |
|:--------------------|:----------------|:------------------|-----------------:|---------:|----------------:|--------:|------:|-----------------:|--------------------:|-----------:|----------------:|--------------------:|------------------:|------------:|
| starrocks-1-1-1-1-1 | starrocks-1-1-1 | starrocks-1-1-1-1 |                1 |        1 |               1 |       1 | 10.00 |               22 |                 220 |         76 |            0.15 |           262673.43 |         104210.53 |          -1 |

#### Per Phase

| DBMS            | phase           |   experiment_run |   client |   benchmark_run |   pod_count |    SF |   num_of_queries |   num_of_executions |   time [s] |   Geo Times [s] |   Power@Size [~Q/h] |   Throughput@Size |   tenant_id |
|:----------------|:----------------|-----------------:|---------:|----------------:|------------:|------:|-----------------:|--------------------:|-----------:|----------------:|--------------------:|------------------:|------------:|
| starrocks-1-1-1 | starrocks-1-1-1 |                1 |        1 |               1 |           1 | 10.00 |               22 |                 220 |         76 |            0.15 |           262673.43 |         104210.53 |          -1 |

#### Query Completion per Phase

| phase           |   pods | Pricing Summary Report (TPC-H Q1)   | Minimum Cost Supplier Query (TPC-H Q2)   | Shipping Priority (TPC-H Q3)   | Order Priority Checking Query (TPC-H Q4)   | Local Supplier Volume (TPC-H Q5)   | Forecasting Revenue Change (TPC-H Q6)   | Volume Shipping Query (TPC-H Q7)   | National Market Share (TPC-H Q8)   | Product Type Profit Measure (TPC-H Q9)   | Returned Item Reporting Query (TPC-H Q10)   | Important Stock Identification (TPC-H Q11)   | Shipping Modes and Order Priority (TPC-H Q12)   | Customer Distribution (TPC-H Q13)   | Promotion Effect Query (TPC-H Q14)   | Top Supplier Query (TPC-H Q15)   | Parts/Supplier Relationship (TPC-H Q16)   | Small-Quantity-Order Revenue (TPC-H Q17)   | Large Volume Customer (TPC-H Q18)   | Discounted Revenue (TPC-H Q19)   | Potential Part Promotion (TPC-H Q20)   | Suppliers Who Kept Orders Waiting Query (TPC-H Q21)   | Global Sales Opportunity Query (TPC-H Q22)   | complete   |
|:----------------|-------:|:------------------------------------|:-----------------------------------------|:-------------------------------|:-------------------------------------------|:-----------------------------------|:----------------------------------------|:-----------------------------------|:-----------------------------------|:-----------------------------------------|:--------------------------------------------|:---------------------------------------------|:------------------------------------------------|:------------------------------------|:-------------------------------------|:---------------------------------|:------------------------------------------|:-------------------------------------------|:------------------------------------|:---------------------------------|:---------------------------------------|:------------------------------------------------------|:---------------------------------------------|:-----------|
| starrocks-1-1-1 |      1 | 1/1                                 | 1/1                                      | 1/1                            | 1/1                                        | 1/1                                | 1/1                                     | 1/1                                | 1/1                                | 1/1                                      | 1/1                                         | 1/1                                          | 1/1                                             | 1/1                                 | 1/1                                  | 1/1                              | 1/1                                       | 1/1                                        | 1/1                                 | 1/1                              | 1/1                                    | 1/1                                                   | 1/1                                          | yes        |

Pods that completed each query, out of the pods the phase ran (`completed/pods`). Counted per phase, so a failure in one phase does not change another phase's row. `complete` = every pod completed every active query.

### Latency of Timer Execution [ms]
| Queries                                             |   starrocks-1-1-1-1-1 |
|:----------------------------------------------------|----------------------:|
| Pricing Summary Report (TPC-H Q1)                   |                490.44 |
| Minimum Cost Supplier Query (TPC-H Q2)              |                 72.55 |
| Shipping Priority (TPC-H Q3)                        |                185.88 |
| Order Priority Checking Query (TPC-H Q4)            |                 77.73 |
| Local Supplier Volume (TPC-H Q5)                    |                130.12 |
| Forecasting Revenue Change (TPC-H Q6)               |                 51.47 |
| Volume Shipping Query (TPC-H Q7)                    |                199.42 |
| National Market Share (TPC-H Q8)                    |                150.86 |
| Product Type Profit Measure (TPC-H Q9)              |                187.27 |
| Returned Item Reporting Query (TPC-H Q10)           |                252.08 |
| Important Stock Identification (TPC-H Q11)          |                133.35 |
| Shipping Modes and Order Priority (TPC-H Q12)       |                 91.09 |
| Customer Distribution (TPC-H Q13)                   |                201.38 |
| Promotion Effect Query (TPC-H Q14)                  |                158.04 |
| Top Supplier Query (TPC-H Q15)                      |                 78.25 |
| Parts/Supplier Relationship (TPC-H Q16)             |                191.31 |
| Small-Quantity-Order Revenue (TPC-H Q17)            |                129.32 |
| Large Volume Customer (TPC-H Q18)                   |                283.05 |
| Discounted Revenue (TPC-H Q19)                      |                117.86 |
| Potential Part Promotion (TPC-H Q20)                |                101.87 |
| Suppliers Who Kept Orders Waiting Query (TPC-H Q21) |                496.77 |
| Global Sales Opportunity Query (TPC-H Q22)          |                 64.49 |

### Errors (failed queries)

No errors

### Warnings (result mismatch)

No warnings

### Monitoring

### Loading phase: SUT deployment

| DBMS              |   CPU [CPUs] |   Max CPU |   Max RAM [Gb] |   Max RAM Cached [Gb] |
|:------------------|-------------:|----------:|---------------:|----------------------:|
| starrocks-1-1-1-1 |       214.20 |      3.90 |           9.88 |                 12.89 |

### Benchmarking phase: SUT deployment

| DBMS              |   CPU [CPUs] |   Max CPU |   Max RAM [Gb] |   Max RAM Cached [Gb] |
|:------------------|-------------:|----------:|---------------:|----------------------:|
| starrocks-1-1-1-1 |       274.32 |      6.49 |           7.94 |                 14.92 |

### Application Metrics

#### Loading phase: SUT deployment

| DBMS              |   Queries [queries/s] |   Failed Queries [count] |   Query Latency, 99th Percentile [ms] |   Rows Read [rows/s] |   Data Read [MiB/s] |
|:------------------|----------------------:|-------------------------:|--------------------------------------:|---------------------:|--------------------:|
| starrocks-1-1-1-1 |                  0.01 |                     0.00 |                                174.00 |                 0.00 |                0.00 |

#### Benchmarking phase: SUT deployment

| DBMS              |   Queries [queries/s] |   Failed Queries [count] |   Query Latency, 99th Percentile [ms] |   Rows Read [rows/s] |   Data Read [MiB/s] |
|:------------------|----------------------:|-------------------------:|--------------------------------------:|---------------------:|--------------------:|
| starrocks-1-1-1-1 |                  0.60 |                     0.00 |                                696.00 |          43853514.75 |              879.04 |

### Tests
* TEST passed: Loading measured in this experiment
* TEST passed: Data parameters as requested
* TEST passed: Init scripts without errors
* TEST passed: Loader pods without errors
* TEST passed: Loading completed without failures
* TEST passed: No SUT container restarts
* TEST skipped: SUT data survived container restarts (no restarts)
* TEST passed: SUT pods not replaced
* TEST passed: Host information complete
* TEST passed: Loading phase: SUT deployment contains no 0 or NaN in CPU [CPUs]
* TEST passed: Benchmarking phase: SUT deployment contains no 0 or NaN in CPU [CPUs]
* TEST passed: Monitoring returned data
* TEST passed: All expected metrics present (48 metric files)
* TEST passed: No monitoring metrics missing
* TEST passed: Geo Times [s] contains no 0 or NaN
* TEST passed: Power@Size [~Q/h] contains no 0 or NaN
* TEST passed: Throughput@Size contains no 0 or NaN
* TEST passed: No SQL errors
* TEST passed: No SQL warnings
* TEST passed: All active queries counted in the totals
* TEST skipped: EXPLAIN captured for every active query (-se/--store-explain not used)
* TEST passed: Workflow as planned
* TEST passed: Results of all benchmarker pods
* TEST passed: Benchmarker pods without errors

Test successful!
```

</details>

This runs each query 10 times (`-xqr`), so the benchmarking phase lasts long enough for the scrape interval, and collects hardware metrics (`-m`) and application metrics (`-ma`).

### Application Metrics

StarRocks has its own Prometheus endpoints, no exporter is needed: `/metrics` of the frontend (HTTP port 8030) and of the backend (HTTP port 8040).
Bexhoma scrapes both ports of the SUT pod (two scrape jobs, `discovery_config` in `cluster.config`) and sums over the scraped pods:

| Metric | Query | Title |
|---|---|---|
| `starrocks_query_rate` | `sum(rate(starrocks_fe_query_total[5m]))` | Queries [queries/s] |
| `starrocks_failed_queries` | `sum(starrocks_fe_query_err)` | Failed Queries [count] |
| `starrocks_query_latency_p99` | `max(starrocks_fe_query_latency_ms{quantile="0.99"})` | Query Latency, 99th Percentile [ms] |
| `starrocks_scan_rows_rate` | `sum(rate(starrocks_be_query_scan_rows[5m]))` | Rows Read [rows/s] |
| `starrocks_scan_bytes_rate` | `sum(rate(starrocks_be_query_scan_bytes[5m]))/1024/1024` | Data Read [MiB/s] |
| `starrocks_load_rows_rate` | `sum(rate(starrocks_be_load_rows[5m]))` | Rows Loaded [rows/s] |
| `starrocks_be_memory` | `sum(starrocks_be_process_mem_bytes)/1024/1024` | Memory of the Backends [MiB] |
| `starrocks_compaction_score` | `max(starrocks_fe_max_tablet_compaction_score)` | Highest Compaction Score of a Tablet |


## Persistent Storage

```bash
bexhoma tpch \
  -dbms StarRocks \
  -sf 10 \
  -nc 2 \
  -ne 1 \
  -nlp 8 \
  -xdt \
  -m \
  -ma \
  -ms $BEXHOMA_MS \
  -lc 16 \
  -lr 64Gi \
  -rc 16 \
  -rr 64Gi \
  -rsr \
  -rss 50Gi \
  -rst $BEXHOMA_STORAGE_CLASS \
  -rnn $BEXHOMA_NODE_SUT -rnl $BEXHOMA_NODE_LOAD -rnb $BEXHOMA_NODE_BENCHMARK \
  -ks no \
  run &>$LOG_DIR/docs_tpch_starrocks_storage.log
```

### Example Result

<details>
<summary>Show <a href="https://github.com/Beuth-Erdelt/Benchmark-Experiment-Host-Manager/blob/master/logs_tests/docs_tpch_starrocks_storage_summary.md" target="_blank" rel="noopener">docs_tpch_starrocks_storage.log</a></summary>

```markdown
## Show Summary

### Workload
TPC-H Queries SF=10
* Type: tpch
* Duration: 745s 
* Code: 1795965050
* This includes the reading queries of TPC-H.
* This experiment compares run time and resource consumption of TPC-H queries in different DBMS.
  * TPC-H (SF=10) data is loaded and benchmark is executed.
  * Query ordering is Q1 - Q22.
  * All instances use the same query parameters.
  * Timeout per query is 1800.
  * Data transfer volume per query is also measured.
  * Load durability is relaxed (-xld; restored after the load).
  * Experiment uses bexhoma version 0.13.1.
  * System metrics are monitored by a cluster-wide installation for the SUT.
  * Application metrics are monitored by sidecar containers.
  * Experiment is limited to DBMS ['StarRocks'].
  * Import is handled by 8 processes (pods).
  * Loading is fixed to cl-worker38.
  * Benchmarking is fixed to cl-worker38.
  * SUT is fixed to cl-worker36.
  * Database is persisted to disk of type nvme and size 50Gi. Persistent storage is removed at experiment start.
  * Loading is tested with [1] threads, split into [8] pods.
  * Benchmarking is tested with [1] threads, split into [1] pods.
  * Benchmarking is run as [1] times the number of benchmarking pods.
  * Experiment is run 2 times.
  * Maximum DBMS across the whole cluster is 10.
  * SUT requests 16 CPU and 64Gi RAM. CPU limit is 16. RAM limit is 64Gi.

### Connections
* starrocks-1-1-1-1-1 uses docker image starrocks/allin1-ubuntu:4.1.8
  * RAM:2164173156352
  * CPU:INTEL(R) XEON(R) PLATINUM 8570
  * Cores:224
  * host:6.8.0-147-generic
  * node:cl-worker36
  * disk:901473
  * datadisk:6604
  * volume_size:49G
  * volume_used:6.5G
  * cpu_list:0-223
  * requests_cpu:16
  * requests_memory:64Gi
  * limits_cpu:16
  * limits_memory:64Gi
  * resources_total: 16.0 CPU, 64.0 GiB RAM requested in 1 pods
    * sut: 1 x, 16.0 CPU, 64.0 GiB RAM
  * load_durability: relaxed
  * eval_parameters
    * code:1795965050
* starrocks-1-2-1-1-1 uses docker image starrocks/allin1-ubuntu:4.1.8
  * RAM:2164173156352
  * CPU:INTEL(R) XEON(R) PLATINUM 8570
  * Cores:224
  * host:6.8.0-147-generic
  * node:cl-worker36
  * disk:901251
  * datadisk:6605
  * volume_size:49G
  * volume_used:6.5G
  * cpu_list:0-223
  * requests_cpu:16
  * requests_memory:64Gi
  * limits_cpu:16
  * limits_memory:64Gi
  * resources_total: 16.0 CPU, 64.0 GiB RAM requested in 1 pods
    * sut: 1 x, 16.0 CPU, 64.0 GiB RAM
  * load_durability: relaxed
  * eval_parameters
    * code:1795965050

### Inherited Loading
* loading skipped, loading times copied from an earlier repetition: StarRocks-1-2

### Data Parameters of Reused Volumes
* StarRocks-1: DDL values of the volume: table_type=duplicate, sort_orders=key, sort_lineitem=key, partition_orders=none, partition_lineitem=none, buckets=auto, compression=lz4, replication_num=default
* StarRocks-1: loading values of the volume: script=Schema, indexing=Checks

### Ingestion
* StarRocks-1: 50 of 50 units ok

### SUT Container Restarts
* bexhoma-sut-starrocks-1-1795965050-6fd75bb645-4lfrg: 0
* bexhoma-sut-starrocks-1-1795965050-7d697b7bb7-bmwlp: 0

### Workflow

#### Actual

* DBMS StarRocks-1 - Experiment 1 Client 1: tpch (1 pods)
* DBMS StarRocks-1 - Experiment 2 Client 1: tpch (1 pods)

#### Planned

* DBMS StarRocks-1 - Experiment 1 Client 1: tpch (1 pods)
* DBMS StarRocks-1 - Experiment 2 Client 1: tpch (1 pods)

### Loading

#### Per Run

| DBMS          |   experiment_run |   SF |   time_load |   time_preload |   time_generate |   time_ingest |   time_postload |   loading_pods |   threads | tenant_id   | type_tenants   |   num_tenants | vol_tenants   |   Throughput [SF/h] | loading_inherited   |
|:--------------|-----------------:|-----:|------------:|---------------:|----------------:|--------------:|----------------:|---------------:|----------:|:------------|:---------------|--------------:|:--------------|--------------------:|:--------------------|
| StarRocks-1-1 |                1 |   10 |       99.00 |           8.00 |           19.00 |         52.00 |           12.00 |              8 |         0 |             | None           |             0 | False         |              363.64 | False               |
| StarRocks-1-2 |                2 |   10 |       99.00 |           8.00 |           19.00 |         52.00 |           12.00 |              8 |         0 |             | None           |             0 | False         |              363.64 | True                |

### Benchmarking

#### Per Connection

| connection          | phase           | job               |   experiment_run |   client |   benchmark_run |   child |    SF |   num_of_queries |   num_of_executions |   time [s] |   Geo Times [s] |   Power@Size [~Q/h] |   Throughput@Size |   tenant_id |
|:--------------------|:----------------|:------------------|-----------------:|---------:|----------------:|--------:|------:|-----------------:|--------------------:|-----------:|----------------:|--------------------:|------------------:|------------:|
| starrocks-1-1-1-1-1 | starrocks-1-1-1 | starrocks-1-1-1-1 |                1 |        1 |               1 |       1 | 10.00 |               22 |                  22 |         16 |            0.34 |           116435.47 |          49500.00 |          -1 |
| starrocks-1-2-1-1-1 | starrocks-1-2-1 | starrocks-1-2-1-1 |                2 |        1 |               1 |       1 | 10.00 |               22 |                  22 |         12 |            0.19 |           221943.05 |          66000.00 |          -1 |

#### Per Phase

| DBMS            | phase           |   experiment_run |   client |   benchmark_run |   pod_count |    SF |   num_of_queries |   num_of_executions |   time [s] |   Geo Times [s] |   Power@Size [~Q/h] |   Throughput@Size |   tenant_id |
|:----------------|:----------------|-----------------:|---------:|----------------:|------------:|------:|-----------------:|--------------------:|-----------:|----------------:|--------------------:|------------------:|------------:|
| starrocks-1-1-1 | starrocks-1-1-1 |                1 |        1 |               1 |           1 | 10.00 |               22 |                  22 |         16 |            0.34 |           116435.47 |          49500.00 |          -1 |
| starrocks-1-2-1 | starrocks-1-2-1 |                2 |        1 |               1 |           1 | 10.00 |               22 |                  22 |         12 |            0.19 |           221943.05 |          66000.00 |          -1 |

#### Query Completion per Phase

| phase           |   pods | Pricing Summary Report (TPC-H Q1)   | Minimum Cost Supplier Query (TPC-H Q2)   | Shipping Priority (TPC-H Q3)   | Order Priority Checking Query (TPC-H Q4)   | Local Supplier Volume (TPC-H Q5)   | Forecasting Revenue Change (TPC-H Q6)   | Volume Shipping Query (TPC-H Q7)   | National Market Share (TPC-H Q8)   | Product Type Profit Measure (TPC-H Q9)   | Returned Item Reporting Query (TPC-H Q10)   | Important Stock Identification (TPC-H Q11)   | Shipping Modes and Order Priority (TPC-H Q12)   | Customer Distribution (TPC-H Q13)   | Promotion Effect Query (TPC-H Q14)   | Top Supplier Query (TPC-H Q15)   | Parts/Supplier Relationship (TPC-H Q16)   | Small-Quantity-Order Revenue (TPC-H Q17)   | Large Volume Customer (TPC-H Q18)   | Discounted Revenue (TPC-H Q19)   | Potential Part Promotion (TPC-H Q20)   | Suppliers Who Kept Orders Waiting Query (TPC-H Q21)   | Global Sales Opportunity Query (TPC-H Q22)   | complete   |
|:----------------|-------:|:------------------------------------|:-----------------------------------------|:-------------------------------|:-------------------------------------------|:-----------------------------------|:----------------------------------------|:-----------------------------------|:-----------------------------------|:-----------------------------------------|:--------------------------------------------|:---------------------------------------------|:------------------------------------------------|:------------------------------------|:-------------------------------------|:---------------------------------|:------------------------------------------|:-------------------------------------------|:------------------------------------|:---------------------------------|:---------------------------------------|:------------------------------------------------------|:---------------------------------------------|:-----------|
| starrocks-1-1-1 |      1 | 1/1                                 | 1/1                                      | 1/1                            | 1/1                                        | 1/1                                | 1/1                                     | 1/1                                | 1/1                                | 1/1                                      | 1/1                                         | 1/1                                          | 1/1                                             | 1/1                                 | 1/1                                  | 1/1                              | 1/1                                       | 1/1                                        | 1/1                                 | 1/1                              | 1/1                                    | 1/1                                                   | 1/1                                          | yes        |
| starrocks-1-2-1 |      1 | 1/1                                 | 1/1                                      | 1/1                            | 1/1                                        | 1/1                                | 1/1                                     | 1/1                                | 1/1                                | 1/1                                      | 1/1                                         | 1/1                                          | 1/1                                             | 1/1                                 | 1/1                                  | 1/1                              | 1/1                                       | 1/1                                        | 1/1                                 | 1/1                              | 1/1                                    | 1/1                                                   | 1/1                                          | yes        |

Pods that completed each query, out of the pods the phase ran (`completed/pods`). Counted per phase, so a failure in one phase does not change another phase's row. `complete` = every pod completed every active query.

### Latency of Timer Execution [ms]
| Queries                                             |   starrocks-1-1-1-1-1 |   starrocks-1-2-1-1-1 |
|:----------------------------------------------------|----------------------:|----------------------:|
| Pricing Summary Report (TPC-H Q1)                   |               1232.39 |                572.28 |
| Minimum Cost Supplier Query (TPC-H Q2)              |                397.63 |                267.36 |
| Shipping Priority (TPC-H Q3)                        |                430.85 |                334.95 |
| Order Priority Checking Query (TPC-H Q4)            |                229.66 |                219.03 |
| Local Supplier Volume (TPC-H Q5)                    |                335.41 |                330.92 |
| Forecasting Revenue Change (TPC-H Q6)               |                113.86 |                 62.74 |
| Volume Shipping Query (TPC-H Q7)                    |                268.28 |                190.78 |
| National Market Share (TPC-H Q8)                    |                350.68 |                195.37 |
| Product Type Profit Measure (TPC-H Q9)              |                432.12 |                309.97 |
| Returned Item Reporting Query (TPC-H Q10)           |                458.26 |                158.01 |
| Important Stock Identification (TPC-H Q11)          |                134.88 |                 84.73 |
| Shipping Modes and Order Priority (TPC-H Q12)       |                224.21 |                101.55 |
| Customer Distribution (TPC-H Q13)                   |                530.39 |                183.40 |
| Promotion Effect Query (TPC-H Q14)                  |                331.12 |                 67.51 |
| Top Supplier Query (TPC-H Q15)                      |                183.82 |                 85.86 |
| Parts/Supplier Relationship (TPC-H Q16)             |                329.09 |                379.10 |
| Small-Quantity-Order Revenue (TPC-H Q17)            |                212.98 |                 72.11 |
| Large Volume Customer (TPC-H Q18)                   |                577.30 |                287.64 |
| Discounted Revenue (TPC-H Q19)                      |                208.92 |                102.62 |
| Potential Part Promotion (TPC-H Q20)                |                198.37 |                 95.25 |
| Suppliers Who Kept Orders Waiting Query (TPC-H Q21) |               1129.06 |                211.88 |
| Global Sales Opportunity Query (TPC-H Q22)          |                 95.53 |                 65.98 |

### Errors (failed queries)

No errors

### Warnings (result mismatch)

No warnings

### Monitoring

### Loading phase: SUT deployment

| DBMS              |   CPU [CPUs] |   Max CPU |   Max RAM [Gb] |   Max RAM Cached [Gb] |
|:------------------|-------------:|----------:|---------------:|----------------------:|
| starrocks-1-1-1-1 |       391.14 |      6.31 |           6.97 |                 11.31 |

### Benchmarking phase: SUT deployment

| DBMS              | CPU [CPUs]   |   Max CPU |   Max RAM [Gb] |   Max RAM Cached [Gb] |
|:------------------|:-------------|----------:|---------------:|----------------------:|
| starrocks-1-1-1-1 | n/a          |      0.36 |           1.72 |                  7.66 |
| starrocks-1-2-1-1 | n/a          |      3.48 |           1.38 |                  4.85 |

### Application Metrics

#### Loading phase: SUT deployment

| DBMS              |   Queries [queries/s] |   Failed Queries [count] |   Query Latency, 99th Percentile [ms] |   Rows Read [rows/s] |   Data Read [MiB/s] |
|:------------------|----------------------:|-------------------------:|--------------------------------------:|---------------------:|--------------------:|
| starrocks-1-1-1-1 |                  0.01 |                     0.00 |                                497.00 |                 0.00 |                0.00 |

#### Benchmarking phase: SUT deployment

| DBMS              |   Queries [queries/s] |   Failed Queries [count] |   Query Latency, 99th Percentile [ms] |   Rows Read [rows/s] |   Data Read [MiB/s] |
|:------------------|----------------------:|-------------------------:|--------------------------------------:|---------------------:|--------------------:|
| starrocks-1-1-1-1 |                  0.02 |                     0.00 |                                182.00 |                 0.00 |                0.00 |
| starrocks-1-2-1-1 |                  0.00 |                     0.00 |                                 19.00 |                 0.73 |                0.00 |

### Tests
* TEST passed: Loading measured in this experiment
* TEST passed: Data parameters as requested
* TEST passed: Init scripts without errors
* TEST passed: Loader pods without errors
* TEST passed: Loading completed without failures
* TEST passed: No SUT container restarts
* TEST skipped: SUT data survived container restarts (no restarts)
* TEST passed: SUT pods not replaced
* TEST passed: Host information complete
* TEST passed: Loading phase: SUT deployment contains no 0 or NaN in CPU [CPUs]
* TEST skipped: Benchmarking phase: SUT deployment contains 0 or NaN in CPU [CPUs] (phase shorter than monitoring scrape interval)
* TEST passed: Monitoring returned data
* TEST passed: All expected metrics present (111 metric files)
* TEST passed: No monitoring metrics missing
* TEST passed: Geo Times [s] contains no 0 or NaN
* TEST passed: Power@Size [~Q/h] contains no 0 or NaN
* TEST passed: Throughput@Size contains no 0 or NaN
* TEST passed: No SQL errors
* TEST passed: No SQL warnings
* TEST passed: All active queries counted in the totals
* TEST skipped: EXPLAIN captured for every active query (-se/--store-explain not used)
* TEST passed: Workflow as planned
* TEST passed: Results of all benchmarker pods
* TEST passed: Benchmarker pods without errors

Test successful!
```

</details>

The volume holds the tablets of the backend (`be/storage`) and the catalog of the frontend (`fe/meta`), which must survive together.
The second repetition (`-nc 2`) starts a new SUT pod on the loaded volume.
The all-in-one image registers its frontend and backend as `127.0.0.1`, so the catalog does not depend on the name of the pod.


## Variants

### Key Model

```bash
bexhoma tpch \
  -dbms StarRocks \
  -sf 1 \
  -xddl table_type=duplicate,primary \
  -ne 3 \
  -xrs 3 \
  -nlp 8 \
  -ms $BEXHOMA_MS \
  -lc 16 \
  -lr 64Gi \
  -rc 16 \
  -rr 64Gi \
  -rss 50Gi \
  -rnn $BEXHOMA_NODE_SUT -rnl $BEXHOMA_NODE_LOAD -rnb $BEXHOMA_NODE_BENCHMARK \
  -ks no \
  run &>$LOG_DIR/docs_tpch_starrocks_ddl.log
```

### Example Result

<details>
<summary>Show <a href="https://github.com/Beuth-Erdelt/Benchmark-Experiment-Host-Manager/blob/master/logs_tests/docs_tpch_starrocks_ddl_summary.md" target="_blank" rel="noopener">docs_tpch_starrocks_ddl.log</a></summary>

```markdown
## Show Summary

### Workload
TPC-H Queries SF=1
* Type: tpch
* Duration: 421s 
* Code: 1795949466
* This includes the reading queries of TPC-H.
* This experiment compares run time and resource consumption of TPC-H queries in different DBMS.
  * TPC-H (SF=1) data is loaded and benchmark is executed.
  * Query ordering is Q1 - Q22.
  * All instances use the same query parameters.
  * Timeout per query is 1800.
  * A TPC-H refresh stream (RF1+RF2) runs in parallel, with 3 pair(s) applied per round.
  * DDL parameters: table_type=duplicate,primary.
  * Load durability is relaxed (-xld; restored after the load).
  * Experiment uses bexhoma version 0.13.1.
  * Experiment is limited to DBMS ['StarRocks'].
  * Import is handled by 8 processes (pods).
  * Loading is fixed to cl-worker38.
  * Benchmarking is fixed to cl-worker38.
  * SUT is fixed to cl-worker36.
  * Database uses ephemeral storage of size 50Gi.
  * Loading is tested with [1] threads, split into [8] pods.
  * Benchmarking is tested with [1] threads, split into [1] pods.
  * Benchmarking is run as [3] times the number of benchmarking pods.
  * Experiment is run once.
  * Maximum DBMS across the whole cluster is 10.
  * SUT requests 16 CPU and 64Gi RAM. CPU limit is 16. RAM limit is 64Gi.

### Connections
* starrocks-1-1-1-1-1 uses docker image starrocks/allin1-ubuntu:4.1.8
  * RAM:2164173156352
  * CPU:INTEL(R) XEON(R) PLATINUM 8570
  * Cores:224
  * host:6.8.0-147-generic
  * node:cl-worker36
  * disk:651278
  * datadisk:1736
  * cpu_list:0-223
  * requests_cpu:16
  * requests_memory:64Gi
  * limits_cpu:16
  * limits_memory:64Gi
  * resources_total: 16.0 CPU, 64.0 GiB RAM requested in 1 pods
    * sut: 1 x, 16.0 CPU, 64.0 GiB RAM
  * load_durability: relaxed
  * eval_parameters
    * code:1795949466
    * ddl_table_type:duplicate
* starrocks-1-1-1-1-2 uses docker image starrocks/allin1-ubuntu:4.1.8
  * RAM:2164173156352
  * CPU:INTEL(R) XEON(R) PLATINUM 8570
  * Cores:224
  * host:6.8.0-147-generic
  * node:cl-worker36
  * disk:651278
  * datadisk:1736
  * cpu_list:0-223
  * requests_cpu:16
  * requests_memory:64Gi
  * limits_cpu:16
  * limits_memory:64Gi
  * resources_total: 16.0 CPU, 64.0 GiB RAM requested in 1 pods
    * sut: 1 x, 16.0 CPU, 64.0 GiB RAM
  * load_durability: relaxed
  * eval_parameters
    * code:1795949466
    * ddl_table_type:duplicate
* starrocks-1-1-1-1-3 uses docker image starrocks/allin1-ubuntu:4.1.8
  * RAM:2164173156352
  * CPU:INTEL(R) XEON(R) PLATINUM 8570
  * Cores:224
  * host:6.8.0-147-generic
  * node:cl-worker36
  * disk:651278
  * datadisk:1736
  * cpu_list:0-223
  * requests_cpu:16
  * requests_memory:64Gi
  * limits_cpu:16
  * limits_memory:64Gi
  * resources_total: 16.0 CPU, 64.0 GiB RAM requested in 1 pods
    * sut: 1 x, 16.0 CPU, 64.0 GiB RAM
  * load_durability: relaxed
  * eval_parameters
    * code:1795949466
    * ddl_table_type:duplicate
* starrocks-2-1-1-1-1 uses docker image starrocks/allin1-ubuntu:4.1.8
  * RAM:2164173156352
  * CPU:INTEL(R) XEON(R) PLATINUM 8570
  * Cores:224
  * host:6.8.0-147-generic
  * node:cl-worker36
  * disk:651514
  * datadisk:1891
  * cpu_list:0-223
  * requests_cpu:16
  * requests_memory:64Gi
  * limits_cpu:16
  * limits_memory:64Gi
  * resources_total: 16.0 CPU, 64.0 GiB RAM requested in 1 pods
    * sut: 1 x, 16.0 CPU, 64.0 GiB RAM
  * load_durability: relaxed
  * eval_parameters
    * code:1795949466
    * ddl_table_type:primary
* starrocks-2-1-1-1-2 uses docker image starrocks/allin1-ubuntu:4.1.8
  * RAM:2164173156352
  * CPU:INTEL(R) XEON(R) PLATINUM 8570
  * Cores:224
  * host:6.8.0-147-generic
  * node:cl-worker36
  * disk:651514
  * datadisk:1891
  * cpu_list:0-223
  * requests_cpu:16
  * requests_memory:64Gi
  * limits_cpu:16
  * limits_memory:64Gi
  * resources_total: 16.0 CPU, 64.0 GiB RAM requested in 1 pods
    * sut: 1 x, 16.0 CPU, 64.0 GiB RAM
  * load_durability: relaxed
  * eval_parameters
    * code:1795949466
    * ddl_table_type:primary
* starrocks-2-1-1-1-3 uses docker image starrocks/allin1-ubuntu:4.1.8
  * RAM:2164173156352
  * CPU:INTEL(R) XEON(R) PLATINUM 8570
  * Cores:224
  * host:6.8.0-147-generic
  * node:cl-worker36
  * disk:651514
  * datadisk:1891
  * cpu_list:0-223
  * requests_cpu:16
  * requests_memory:64Gi
  * limits_cpu:16
  * limits_memory:64Gi
  * resources_total: 16.0 CPU, 64.0 GiB RAM requested in 1 pods
    * sut: 1 x, 16.0 CPU, 64.0 GiB RAM
  * load_durability: relaxed
  * eval_parameters
    * code:1795949466
    * ddl_table_type:primary

### Ingestion
* StarRocks-1: 50 of 50 units ok
* StarRocks-2: 50 of 50 units ok

### SUT Container Restarts
* bexhoma-sut-starrocks-1-1795949466-5d455b75b8-hbsnn: 0
* bexhoma-sut-starrocks-2-1795949466-8484db94cd-x4b4s: 0

### Workflow

#### Actual

* DBMS StarRocks-1 - Experiment 1 Client 1: tpch (3 pods), tpch_refresh (1 pods)
* DBMS StarRocks-2 - Experiment 1 Client 1: tpch (3 pods), tpch_refresh (1 pods)

#### Planned

* DBMS StarRocks-1 - Experiment 1 Client 1: tpch (3 pods), tpch_refresh (1 pods)
* DBMS StarRocks-2 - Experiment 1 Client 1: tpch (3 pods), tpch_refresh (1 pods)

### Loading

#### Per Run

| DBMS          |   experiment_run |   SF |   time_load |   time_preload |   time_generate |   time_ingest |   time_postload |   loading_pods |   threads | tenant_id   | type_tenants   |   num_tenants | vol_tenants   |   Throughput [SF/h] | loading_inherited   |
|:--------------|-----------------:|-----:|------------:|---------------:|----------------:|--------------:|----------------:|---------------:|----------:|:------------|:---------------|--------------:|:--------------|--------------------:|:--------------------|
| StarRocks-1-1 |                1 |    1 |       40.00 |           4.00 |           19.00 |          5.00 |            5.00 |              8 |         0 |             | None           |             0 | False         |               90.00 | False               |
| StarRocks-2-1 |                1 |    1 |       51.00 |           5.00 |           25.00 |          4.00 |            4.00 |              8 |         0 |             | None           |             0 | False         |               70.59 | False               |

### Benchmarking

#### Per Connection

| connection          | phase           | job               |   experiment_run |   client |   benchmark_run |   child |   SF |   num_of_queries |   num_of_executions |   time [s] |   Geo Times [s] |   Power@Size [~Q/h] |   Throughput@Size |   tenant_id |
|:--------------------|:----------------|:------------------|-----------------:|---------:|----------------:|--------:|-----:|-----------------:|--------------------:|-----------:|----------------:|--------------------:|------------------:|------------:|
| starrocks-1-1-1-1-1 | starrocks-1-1-1 | starrocks-1-1-1-1 |                1 |        1 |               1 |       1 | 1.00 |               22 |                  22 |          7 |            0.08 |            46395.15 |          11314.29 |          -1 |
| starrocks-1-1-1-1-2 | starrocks-1-1-1 | starrocks-1-1-1-1 |                1 |        1 |               1 |       2 | 1.00 |               22 |                  22 |          7 |            0.07 |            48392.27 |          11314.29 |          -1 |
| starrocks-1-1-1-1-3 | starrocks-1-1-1 | starrocks-1-1-1-1 |                1 |        1 |               1 |       3 | 1.00 |               22 |                  22 |          7 |            0.06 |            56176.92 |          11314.29 |          -1 |
| starrocks-2-1-1-1-1 | starrocks-2-1-1 | starrocks-2-1-1-1 |                1 |        1 |               1 |       1 | 1.00 |               22 |                  22 |          5 |            0.07 |            50298.83 |          15840.00 |          -1 |
| starrocks-2-1-1-1-2 | starrocks-2-1-1 | starrocks-2-1-1-1 |                1 |        1 |               1 |       2 | 1.00 |               22 |                  22 |          6 |            0.07 |            52550.21 |          13200.00 |          -1 |
| starrocks-2-1-1-1-3 | starrocks-2-1-1 | starrocks-2-1-1-1 |                1 |        1 |               1 |       3 | 1.00 |               22 |                  22 |          6 |            0.08 |            43708.64 |          13200.00 |          -1 |

#### Per Phase

| DBMS            | phase           |   experiment_run |   client |   benchmark_run |   pod_count |   SF |   num_of_queries |   num_of_executions |   time [s] |   Geo Times [s] |   Power@Size [~Q/h] |   Throughput@Size |   tenant_id |
|:----------------|:----------------|-----------------:|---------:|----------------:|------------:|-----:|-----------------:|--------------------:|-----------:|----------------:|--------------------:|------------------:|------------:|
| starrocks-1-1-1 | starrocks-1-1-1 |                1 |        1 |               1 |           3 | 1.00 |               66 |                  66 |          7 |            0.07 |            50149.76 |          33942.86 |          -1 |
| starrocks-2-1-1 | starrocks-2-1-1 |                1 |        1 |               1 |           3 | 1.00 |               66 |                  66 |          6 |            0.07 |            48704.22 |          39600.00 |          -1 |

#### Query Completion per Phase

| phase           |   pods | Pricing Summary Report (TPC-H Q1)   | Minimum Cost Supplier Query (TPC-H Q2)   | Shipping Priority (TPC-H Q3)   | Order Priority Checking Query (TPC-H Q4)   | Local Supplier Volume (TPC-H Q5)   | Forecasting Revenue Change (TPC-H Q6)   | Volume Shipping Query (TPC-H Q7)   | National Market Share (TPC-H Q8)   | Product Type Profit Measure (TPC-H Q9)   | Returned Item Reporting Query (TPC-H Q10)   | Important Stock Identification (TPC-H Q11)   | Shipping Modes and Order Priority (TPC-H Q12)   | Customer Distribution (TPC-H Q13)   | Promotion Effect Query (TPC-H Q14)   | Top Supplier Query (TPC-H Q15)   | Parts/Supplier Relationship (TPC-H Q16)   | Small-Quantity-Order Revenue (TPC-H Q17)   | Large Volume Customer (TPC-H Q18)   | Discounted Revenue (TPC-H Q19)   | Potential Part Promotion (TPC-H Q20)   | Suppliers Who Kept Orders Waiting Query (TPC-H Q21)   | Global Sales Opportunity Query (TPC-H Q22)   | complete   |
|:----------------|-------:|:------------------------------------|:-----------------------------------------|:-------------------------------|:-------------------------------------------|:-----------------------------------|:----------------------------------------|:-----------------------------------|:-----------------------------------|:-----------------------------------------|:--------------------------------------------|:---------------------------------------------|:------------------------------------------------|:------------------------------------|:-------------------------------------|:---------------------------------|:------------------------------------------|:-------------------------------------------|:------------------------------------|:---------------------------------|:---------------------------------------|:------------------------------------------------------|:---------------------------------------------|:-----------|
| starrocks-1-1-1 |      3 | 3/3                                 | 3/3                                      | 3/3                            | 3/3                                        | 3/3                                | 3/3                                     | 3/3                                | 3/3                                | 3/3                                      | 3/3                                         | 3/3                                          | 3/3                                             | 3/3                                 | 3/3                                  | 3/3                              | 3/3                                       | 3/3                                        | 3/3                                 | 3/3                              | 3/3                                    | 3/3                                                   | 3/3                                          | yes        |
| starrocks-2-1-1 |      3 | 3/3                                 | 3/3                                      | 3/3                            | 3/3                                        | 3/3                                | 3/3                                     | 3/3                                | 3/3                                | 3/3                                      | 3/3                                         | 3/3                                          | 3/3                                             | 3/3                                 | 3/3                                  | 3/3                              | 3/3                                       | 3/3                                        | 3/3                                 | 3/3                              | 3/3                                    | 3/3                                                   | 3/3                                          | yes        |

Pods that completed each query, out of the pods the phase ran (`completed/pods`). Counted per phase, so a failure in one phase does not change another phase's row. `complete` = every pod completed every active query.

### tpch_refresh

| connection          | phase           | job               |   experiment_run |   client |   benchmark_run |   pod_count | benchmark_begin     | benchmark_end       |   benchmark_duration |
|:--------------------|:----------------|:------------------|-----------------:|---------:|----------------:|------------:|:--------------------|:--------------------|---------------------:|
| starrocks-1-1-1-2-1 | starrocks-1-1-1 | starrocks-1-1-1-2 |                1 |        1 |               2 |           1 | 2026-11-29 11:56:50 | 2026-11-29 11:56:51 |                    1 |
| starrocks-2-1-1-2-1 | starrocks-2-1-1 | starrocks-2-1-1-2 |                1 |        1 |               2 |           1 | 2026-11-29 11:57:39 | 2026-11-29 11:57:42 |                    3 |

### Latency of Timer Execution [ms]
| Queries                                             |   starrocks-1-1-1-1-1 |   starrocks-1-1-1-1-2 |   starrocks-1-1-1-1-3 |   starrocks-2-1-1-1-1 |   starrocks-2-1-1-1-2 |   starrocks-2-1-1-1-3 |
|:----------------------------------------------------|----------------------:|----------------------:|----------------------:|----------------------:|----------------------:|----------------------:|
| Pricing Summary Report (TPC-H Q1)                   |                245.80 |                223.59 |                121.57 |                110.57 |                130.51 |                145.60 |
| Minimum Cost Supplier Query (TPC-H Q2)              |                168.99 |                168.72 |                 84.14 |                 79.86 |                 78.75 |                138.93 |
| Shipping Priority (TPC-H Q3)                        |                 71.57 |                 72.65 |                 50.10 |                 57.58 |                 53.76 |                 77.66 |
| Order Priority Checking Query (TPC-H Q4)            |                 52.79 |                 50.63 |                 36.35 |                 39.88 |                 48.67 |                 51.57 |
| Local Supplier Volume (TPC-H Q5)                    |                 67.07 |                 71.56 |                 81.82 |                 89.55 |                 83.41 |                 94.40 |
| Forecasting Revenue Change (TPC-H Q6)               |                 38.13 |                 73.62 |                 43.84 |                 30.24 |                 24.60 |                 34.70 |
| Volume Shipping Query (TPC-H Q7)                    |                122.98 |                131.86 |                 87.44 |                 60.25 |                 61.42 |                 84.65 |
| National Market Share (TPC-H Q8)                    |                138.09 |                129.16 |                 93.72 |                 67.75 |                 59.66 |                 84.83 |
| Product Type Profit Measure (TPC-H Q9)              |                 98.73 |                 88.94 |                 82.76 |                 81.31 |                189.43 |                118.74 |
| Returned Item Reporting Query (TPC-H Q10)           |                 92.61 |                 87.39 |                 79.40 |                114.62 |                100.34 |                 78.83 |
| Important Stock Identification (TPC-H Q11)          |                 72.23 |                 83.35 |                 69.17 |                100.53 |                 86.77 |                 67.59 |
| Shipping Modes and Order Priority (TPC-H Q12)       |                 54.22 |                 55.40 |                 54.47 |                 62.30 |                 71.67 |                 52.87 |
| Customer Distribution (TPC-H Q13)                   |                 60.04 |                 42.64 |                 45.15 |                 99.75 |                 70.05 |                127.99 |
| Promotion Effect Query (TPC-H Q14)                  |                 54.24 |                 44.74 |                 54.27 |                 63.66 |                 48.46 |                 75.28 |
| Top Supplier Query (TPC-H Q15)                      |                 72.87 |                 48.51 |                 59.34 |                 60.79 |                 67.03 |                 88.63 |
| Parts/Supplier Relationship (TPC-H Q16)             |                207.59 |                189.61 |                 71.38 |                285.35 |                226.89 |                250.80 |
| Small-Quantity-Order Revenue (TPC-H Q17)            |                 36.38 |                 33.09 |                 40.90 |                 44.21 |                 36.69 |                 53.36 |
| Large Volume Customer (TPC-H Q18)                   |                 64.66 |                 59.70 |                 65.13 |                102.25 |                 69.54 |                127.44 |
| Discounted Revenue (TPC-H Q19)                      |                 42.76 |                 41.97 |                 41.21 |                 42.03 |                 40.88 |                 59.67 |
| Potential Part Promotion (TPC-H Q20)                |                 57.59 |                 54.46 |                 62.37 |                 70.68 |                 55.11 |                 64.07 |
| Suppliers Who Kept Orders Waiting Query (TPC-H Q21) |                101.47 |                 82.02 |                102.48 |                 73.18 |                 72.81 |                 79.44 |
| Global Sales Opportunity Query (TPC-H Q22)          |                 53.33 |                 51.34 |                 56.73 |                 45.00 |                 47.10 |                 49.68 |

### Errors (failed queries)

No errors

### Warnings (result mismatch)

No warnings

### Tests
* TEST passed: Loading measured in this experiment
* TEST passed: Data parameters as requested
* TEST passed: Init scripts without errors
* TEST passed: Loader pods without errors
* TEST passed: Loading completed without failures
* TEST passed: No SUT container restarts
* TEST skipped: SUT data survived container restarts (no restarts)
* TEST passed: SUT pods not replaced
* TEST passed: Host information complete
* TEST passed: Geo Times [s] contains no 0 or NaN
* TEST passed: Power@Size [~Q/h] contains no 0 or NaN
* TEST passed: Throughput@Size contains no 0 or NaN
* TEST passed: No SQL errors
* TEST passed: No SQL warnings
* TEST passed: All active queries counted in the totals
* TEST skipped: EXPLAIN captured for every active query (-se/--store-explain not used)
* TEST passed: Workflow as planned
* TEST passed: Results of all benchmarker pods
* TEST passed: Benchmarker pods without errors

Test successful!
```

</details>

This compares Duplicate Key tables with Primary Key tables (`-xddl table_type=duplicate,primary`, two configurations), each with 3 query streams and a refresh stream (`-xrs 3`).
On a Duplicate Key table a `DELETE` of RF2 writes a delete predicate, which every later read evaluates until base compaction (by default up to 24 h later); a Primary Key table deletes by key.


## Technical Details

### Configuration of Bexhoma

In `cluster.config` there is a section:

```python
'StarRocks': {
    'loadData': "mysql -h127.0.0.1 -P9030 -uroot -e 'CREATE DATABASE IF NOT EXISTS {database}' && mysql -h127.0.0.1 -P9030 -uroot {database} < {scriptname}",
    'template': {
        'version': '4.1.8',
        'alias': 'Columnwise-D',
        'docker_alias': 'CW-D',
        'dialect': 'PostgreSQL',
        'JDBC': {
            'auth': ['root', ''],
            'driver': 'com.mysql.cj.jdbc.Driver',
            'jar': ['mysql-connector-j-8.0.31.jar', 'slf4j-simple-1.7.21.jar'],
            'url': 'jdbc:mysql://{serverip}:9091/{dbname}?useSSL=false&allowPublicKeyRetrieval=true',
            'explain': ['EXPLAIN {query}'],
        },
        'init_SQL': "SET sql_mode = 'ONLY_FULL_GROUP_BY,PIPES_AS_CONCAT'",
    },
    'logfile': ['/data/deploy/starrocks/fe/log/fe.log', '/data/deploy/starrocks/be/log/be.INFO'],
    'datadir': '/data/deploy/starrocks/be/storage/',
    'priceperhourdollar': 0.0,
    'monitor': {...},
},
```

* The database is the name of the volume (`tpch`, `tpcds`, `ssb`); `loadData` creates it and runs each script in it.
* `dialect` is `PostgreSQL`: StarRocks runs the standard SQL of the PostgreSQL variants (e.g. `GROUP BY ROLLUP(...)` instead of MySQL's `WITH ROLLUP` in the TPC-DS main texts). The variants with the key `StarRocks` are picked on top, because the connection names start with `starrocks`.
* `init_SQL` runs on every connection: `PIPES_AS_CONCAT` makes `||` concatenate strings, as in the PostgreSQL variants (StarRocks' default is MySQL's logical OR).
* `logfile` lists the log files of the frontend (`fe.log`) and the backend (`be.INFO`); bexhoma stores both in the result folder at the end of every experiment run (`<pod>.dbms.logfile.fe.log`, `<pod>.dbms.logfile.be.INFO.log`). The image is installed in `/data/deploy`, so `bexhoma-data` is mounted at `/bexhoma-data`, as in every pod.

### Deployment

* [deploymenttemplate-StarRocks.yml](https://github.com/Beuth-Erdelt/Benchmark-Experiment-Host-Manager/blob/master/k8s/deploymenttemplate-StarRocks.yml), image `starrocks/allin1-ubuntu`, no privileges and no operator.
* The image's entrypoint starts FE and BE under supervisord and registers the backend; the image sets `default_replication_num = 1`, as one backend needs.
* Service ports: `port-dbms` 9091 → 9030 (MySQL protocol, JDBC), `port-sut-be-http` 8040 (Stream Load of the loaders), `port-sut-fe-http` 8030 (schema API of the frontend, used by the TPC-DS loader).
* The loaders send Stream Load straight to the backend: a frontend would answer with a redirect to the backend's registered address, which in this image is `127.0.0.1`.
* Readiness: the image's `health_check.sh` (backend registered, `/api/health` of FE and BE).
* One volume (`-rst`) for both data directories, mounted with `subPath`: `be/storage` (tablets) and `fe/meta` (catalog).
* Node settings: StarRocks has no hard start checks. `start_be.sh` raises the soft `nofile` limit to 65535 if it is below 60000; the template raises it to the hard limit first. The recommended `vm.max_map_count` only matters with `use_mmap_allocate_chunk=true`, which is off by default.

### Server Options

StarRocks reads its settings only from `fe.conf` and `be.conf`, not from command-line flags.
At start, the template appends every environment variable `SR_FE_<key>` to `fe.conf` and every `SR_BE_<key>` to `be.conf` as `<key> = <value>`; a later line wins over the image's one.
So `--set` reaches them through the env of the container, for example:

```bash
bexhoma tpch -dbms StarRocks -sf 1 \
  --set deployment[bexhoma-deployment-starrocks].container[dbms].env.SR_BE_pipeline_exec_thread_pool_thread_num=8 \
  run
```

| Variable | Template | Why |
|---|---|---|
| `SR_BE_mem_limit` | `80%` | memory the backend may use; StarRocks' default (90%) is of the container's memory limit (cgroup v1 and v2), and the frontend (Java heap up to 8 GiB) runs in the same container |

`pipeline_exec_thread_pool_thread_num` (default 0) follows the CPU quota and cpuset of the container, so `-lc` sizes the execution threads; a pod with a CPU request but no CPU limit sees all cores of the node.
Session variables (e.g. `pipeline_dop`, `enable_spill`, `query_mem_limit`) are not server options.

### Loading

The loaders send one Stream Load per file (HTTP `PUT`, `curl --location-trusted`), each a single transaction: all rows of the file or none.
`max_filter_ratio` stays 0, so one bad row fails the file.
The answer gives the status and the loaded rows: a file counts as loaded only with the status `Success` (or `Publish Timeout`, committed but not yet visible) and as many loaded rows as the file has lines. The loader reports each file (`BEXHOMA_INGEST`); a failed file is not retried and the loader pod fails.

* TPC-H ([loader_tpch_starrocks](https://github.com/Beuth-Erdelt/Benchmark-Experiment-Host-Manager/tree/master/images/tpch/loader_starrocks)): `lineitem` lists `l_linenumber` second, because key columns come first in StarRocks; the loader names the columns of `lineitem.tbl` in file order.
* TPC-DS ([loader_tpcds_starrocks](https://github.com/Beuth-Erdelt/Benchmark-Experiment-Host-Manager/tree/master/images/tpcds/loader_starrocks)): an empty field is NULL in TPC-DS. Stream Load makes it NULL for numbers and dates, but `''` for strings, so the loader reads the columns of the table from the frontend's schema API and stores `nullif(<column>, '')` for every string column.
* SSB ([loader_ssb_starrocks](https://github.com/Beuth-Erdelt/Benchmark-Experiment-Host-Manager/tree/master/images/ssb/loader_starrocks)): normal and flat (`-xsv flat`).

### Schema and Scripts

* [TPC-H StarRocks](https://github.com/Beuth-Erdelt/Benchmark-Experiment-Host-Manager/tree/master/experiments/tpch/StarRocks)
* [TPC-DS StarRocks](https://github.com/Beuth-Erdelt/Benchmark-Experiment-Host-Manager/tree/master/experiments/tpcds/StarRocks)
* [SSB StarRocks](https://github.com/Beuth-Erdelt/Benchmark-Experiment-Host-Manager/tree/master/experiments/ssb/StarRocks)

Every table needs a key model, a sort key and a distribution at creation:

* TPC-H: the key columns are the primary key of the benchmark, Duplicate Key (default) or Primary Key (`table_type`); tablets are hashed by the first key column, orders and lineitem by order key, so their join is local.
* TPC-DS: Duplicate Key tables, sorted by the primary key of the benchmark (`ORDER BY`) and hashed by its first column (sales and returns of a channel by item); `dbgen_version` has no key and one bucket.
* SSB: Duplicate Key tables; dimensions sorted and hashed by their key, `lineorder` hashed by order key and sorted by order date (`sort_lineorder`).
* CHAR is VARCHAR (StarRocks keeps no blank padding), TPC-DS `TIME` is `VARCHAR(8)`.
* `-xii` and `-xic` run placeholder scripts that only print a note, so the steps show in the loading logs: the sort key is StarRocks' prefix index, and every column gets zone maps; `unique_constraints` and `foreign_key_constraints` are unchecked hints for table pruning and materialized view rewrites, which the benchmark queries do not use.
* `-xis` runs `ANALYZE FULL TABLE ... WITH SYNC MODE` per table. Without it StarRocks collects statistics automatically in the background after a load (sampled for large tables), so the first queries may run before they are there.
* The check script reports row counts, `SHOW DATA` (size and tablets per table) and `SHOW BACKENDS`.

DDL parameters (`-xddl`, see [DDL parameters](DBMS.md#ddl-parameters--xddl)):

| Key | Benchmarks | Values | Default | Effect |
|---|---|---|---|---|
| `table_type` | TPC-H | `duplicate`, `primary` | `duplicate` | key model of all tables: Duplicate Key (append-only, fastest load; a DELETE of the refresh stream -xrs writes a delete predicate that every later read evaluates until base compaction) or Primary Key (unique keys, deletes and upserts by key) |
| `sort_orders` | TPC-H | `key`, `date` | `key` | sort key of orders: by key, or by date first so date ranges (Q3-Q5, Q7-Q10, Q12) skip data pages |
| `sort_lineitem` | TPC-H | `key`, `date` | `key` | sort key of lineitem: by key, or by ship date first so date ranges (Q1, Q6, Q7, Q14, Q15, Q20) skip data pages |
| `partition_orders` | TPC-H | `none`, `year`, `month` | `none` | partitions of orders by order date (expression partitioning): queries with a date range skip whole partitions; buckets are per partition. A Primary Key table would need the date in its key, so only with `table_type=duplicate` |
| `partition_lineitem` | TPC-H | `none`, `year`, `month` | `none` | partitions of lineitem by ship date (expression partitioning): queries with a ship date range (Q1, Q6, Q14, Q15, Q20) skip whole partitions; buckets are per partition. Only with `table_type=duplicate` |
| `sort_lineorder` | SSB | `date`, `key` | `date` | sort key of the fact table lineorder (lineorder_flat with -xsv flat): by order date first, so the date filters of all flights skip data pages, or by key |
| `buckets` | TPC-H, TPC-DS, SSB | `auto`, `1`, `4`, `8`, `12`, `16`, `32`, `64`, `128` | `auto` | buckets (tablets) per table or partition of all tables but the smallest dimensions (1 bucket): auto lets StarRocks choose from the data size and the number of backends; more buckets mean more parallel scans and more tablets to manage |
| `compression` | TPC-H, TPC-DS, SSB | `lz4`, `zstd`, `zlib`, `snappy` | `lz4` | compression of all tables (StarRocks default LZ4): bytes read vs. CPU per scan |
| `replication_num` | TPC-H, TPC-DS, SSB | `default`, `1`, `2`, `3` | `default` | copies of each tablet: default is default_replication_num of the frontend (1 on a single node); must not exceed the number of backends |
| `colocate_orders` | TPC-H | `off`, `on` | `off` | orders and lineitem in one colocation group (`colocate_with`): the same bucket of both tables is on the same backend, so their join on the order key runs without a shuffle (Colocate Join); takes effect on a cluster |
| `colocate_part` | TPC-H | `off`, `on` | `off` | part and partsupp in a colocation group of their own (the part key is INT, the order key BIGINT): their join on the part key runs without a shuffle; takes effect on a cluster |
| `colocate` | TPC-DS | `off`, `on` | `off` | the sales and returns tables of all three channels in one colocation group (all hashed by their item key): joins of sales and returns on the item key run without a shuffle; takes effect on a cluster |
| `bloom_lineitem` | TPC-H | `off`, `on` | `off` | bloom filter indexes on `l_partkey`, `l_suppkey`: data pages without a filtered value (`=`, `IN`, also the runtime filters of joins) are skipped; costs load time and space |
| `bloom_orders` | TPC-H | `off`, `on` | `off` | bloom filter index on `o_custkey` |
| `bloom_partsupp` | TPC-H | `off`, `on` | `off` | bloom filter index on `ps_suppkey` (the part key is the prefix of the sort key already) |
| `bloom_lineorder` | SSB | `off`, `on` | `off` | bloom filter indexes on `lo_custkey`, `lo_partkey`, `lo_suppkey` (star schema only; the flat schema filters on attributes) |

### Query Variants

`dialect` is `PostgreSQL`; the variants with the key `StarRocks` come on top, where StarRocks refuses the PostgreSQL variant.
Every variant returns the same result as the original query.

| Benchmark | Queries | Reason | Rewrite |
|---|---|---|---|
| TPC-H | Q8, Q10 | the PostgreSQL variant casts to `DOUBLE PRECISION`, a syntax error in StarRocks | the main text |
| TPC-H | Q22 | no `SUBSTRING(... FROM ... FOR ...)` | `substring(c_phone, 1, 2)` |
| TPC-DS | Q36, Q70, Q86 | `grouping()` is not allowed in `ORDER BY` | the sort keys are columns of a derived table |

The results were compared with PostgreSQL 18 on the same data (SF 1, rounded to 2 decimals): TPC-H 22 of 22, SSB 13 of 13 (normal and flat) and TPC-DS 99 of 99 are identical.
For TPC-DS, two of them need care in the comparison, not in StarRocks: Q14 sorts by columns of `ROLLUP` before `LIMIT 100`, and StarRocks (like MySQL) sorts NULL first in ascending order, PostgreSQL last; Q65 sorts strings before `LIMIT 100`, and PostgreSQL's default collation (`en_US.utf8` in the image) orders them differently from StarRocks' byte order.
The TPC-H results are also identical for the DDL variants `table_type=primary` with `sort_*=date`, and `partition_orders=month`, `partition_lineitem=year` with `compression=zstd`.

### Load Durability

`-xld` has no effect on StarRocks: there are no durability scripts for it.

### Reset Scripts

With `-ar`, the reset runs before each benchmarking round:

1. Statistics: n/a (collected automatically after loads, in full with `-xis`)
2. Persist: `reset-flush.sh`: `sync` (segment files of committed loads may still be dirty in the page cache)
3. Counters: n/a (the Prometheus counters of frontend and backend cannot be reset)

See [Reset scripts](DBMS.md#reset-scripts--ar) for the reset contract.


## TPC-DS

```bash
bexhoma tpcds \
  -dbms StarRocks \
  -sf 3 \
  -nc 1 \
  -ne 1 \
  -nlp 8 \
  -xdt \
  -m \
  -ma \
  -ms $BEXHOMA_MS \
  -lc 16 \
  -lr 64Gi \
  -rc 16 \
  -rr 64Gi \
  -rsr \
  -rss 50Gi \
  -rst $BEXHOMA_STORAGE_CLASS \
  -rnn $BEXHOMA_NODE_SUT -rnl $BEXHOMA_NODE_LOAD -rnb $BEXHOMA_NODE_BENCHMARK \
  -ks no \
  run &>$LOG_DIR/docs_tpcds_starrocks.log
```

### Example Result

<details>
<summary>Show <a href="https://github.com/Beuth-Erdelt/Benchmark-Experiment-Host-Manager/blob/master/logs_tests/docs_tpcds_starrocks_summary.md" target="_blank" rel="noopener">docs_tpcds_starrocks.log</a></summary>

```markdown
## Show Summary

### Workload
TPC-DS Queries SF=3
* Type: tpcds
* Duration: 453s 
* Code: 1795965903
* This includes the reading queries of TPC-DS.
* This experiment compares run time and resource consumption of TPC-DS queries in different DBMS.
  * TPC-DS (SF=3) data is loaded and benchmark is executed.
  * Query ordering is Q1 - Q99.
  * All instances use the same query parameters.
  * Timeout per query is 1800.
  * Data transfer volume per query is also measured.
  * Load durability is relaxed (-xld; restored after the load).
  * Experiment uses bexhoma version 0.13.1.
  * System metrics are monitored by a cluster-wide installation for the SUT.
  * Application metrics are monitored by sidecar containers.
  * Experiment is limited to DBMS ['StarRocks'].
  * Import is handled by 8 processes (pods).
  * Loading is fixed to cl-worker38.
  * Benchmarking is fixed to cl-worker38.
  * SUT is fixed to cl-worker36.
  * Database is persisted to disk of type nvme and size 50Gi. Persistent storage is removed at experiment start.
  * Loading is tested with [1] threads, split into [8] pods.
  * Benchmarking is tested with [1] threads, split into [1] pods.
  * Benchmarking is run as [1] times the number of benchmarking pods.
  * Experiment is run once.
  * Maximum DBMS across the whole cluster is 10.
  * SUT requests 16 CPU and 64Gi RAM. CPU limit is 16. RAM limit is 64Gi.

### Connections
* starrocks-1-1-1-1-1 uses docker image starrocks/allin1-ubuntu:4.1.8
  * RAM:2164173156352
  * CPU:INTEL(R) XEON(R) PLATINUM 8570
  * Cores:224
  * host:6.8.0-147-generic
  * node:cl-worker36
  * disk:843862
  * datadisk:2110
  * volume_size:49G
  * volume_used:2.1G
  * cpu_list:0-223
  * requests_cpu:16
  * requests_memory:64Gi
  * limits_cpu:16
  * limits_memory:64Gi
  * resources_total: 16.0 CPU, 64.0 GiB RAM requested in 1 pods
    * sut: 1 x, 16.0 CPU, 64.0 GiB RAM
  * load_durability: relaxed
  * eval_parameters
    * code:1795965903

### Ingestion
* StarRocks-1: 39 of 39 units ok

### SUT Container Restarts
* bexhoma-sut-starrocks-1-1795965903-95bb8b96f-9zgxl: 0

### Workflow

#### Actual

* DBMS StarRocks-1 - Experiment 1 Client 1: tpcds (1 pods)

#### Planned

* DBMS StarRocks-1 - Experiment 1 Client 1: tpcds (1 pods)

### Loading

#### Per Run

| DBMS          |   experiment_run |   SF |   time_load |   time_preload |   time_generate |   time_ingest |   time_postload |   loading_pods |   threads | tenant_id   | type_tenants   |   num_tenants | vol_tenants   |   Throughput [SF/h] | loading_inherited   |
|:--------------|-----------------:|-----:|------------:|---------------:|----------------:|--------------:|----------------:|---------------:|----------:|:------------|:---------------|--------------:|:--------------|--------------------:|:--------------------|
| StarRocks-1-1 |                1 |    3 |       84.00 |          10.00 |            1.00 |         57.00 |            7.00 |              8 |         0 |             | None           |             0 | False         |              128.57 | False               |

### Benchmarking

#### Per Connection

| connection          | phase           | job               |   experiment_run |   client |   benchmark_run |   child |   SF |   num_of_queries |   num_of_executions |   time [s] |   Geo Times [s] |   Power@Size [~Q/h] |   Throughput@Size |   tenant_id |
|:--------------------|:----------------|:------------------|-----------------:|---------:|----------------:|--------:|-----:|-----------------:|--------------------:|-----------:|----------------:|--------------------:|------------------:|------------:|
| starrocks-1-1-1-1-1 | starrocks-1-1-1 | starrocks-1-1-1-1 |                1 |        1 |               1 |       1 | 3.00 |               99 |                  99 |         33 |            0.09 |           121921.78 |          32400.00 |          -1 |

#### Per Phase

| DBMS            | phase           |   experiment_run |   client |   benchmark_run |   pod_count |   SF |   num_of_queries |   num_of_executions |   time [s] |   Geo Times [s] |   Power@Size [~Q/h] |   Throughput@Size |   tenant_id |
|:----------------|:----------------|-----------------:|---------:|----------------:|------------:|-----:|-----------------:|--------------------:|-----------:|----------------:|--------------------:|------------------:|------------:|
| starrocks-1-1-1 | starrocks-1-1-1 |                1 |        1 |               1 |           1 | 3.00 |               99 |                  99 |         33 |            0.09 |           121921.78 |          32400.00 |          -1 |

#### Query Completion per Phase

| phase           |   pods | TPC-DS Q1   | TPC-DS Q2   | TPC-DS Q3   | TPC-DS Q4   | TPC-DS Q5   | TPC-DS Q6   | TPC-DS Q7   | TPC-DS Q8   | TPC-DS Q9   | TPC-DS Q10   | TPC-DS Q11   | TPC-DS Q12   | TPC-DS Q13   | TPC-DS Q14a+b   | TPC-DS Q15   | TPC-DS Q16   | TPC-DS Q17   | TPC-DS Q18   | TPC-DS Q19   | TPC-DS Q20   | TPC-DS Q21   | TPC-DS Q22   | TPC-DS Q23a+b   | TPC-DS Q24a+b   | TPC-DS Q25   | TPC-DS Q26   | TPC-DS Q27   | TPC-DS Q28   | TPC-DS Q29   | TPC-DS Q30   | TPC-DS Q31   | TPC-DS Q32   | TPC-DS Q33   | TPC-DS Q34   | TPC-DS Q35   | TPC-DS Q36   | TPC-DS Q37   | TPC-DS Q38   | TPC-DS Q39a+b   | TPC-DS Q40   | TPC-DS Q41   | TPC-DS Q42   | TPC-DS Q43   | TPC-DS Q44   | TPC-DS Q45   | TPC-DS Q46   | TPC-DS Q47   | TPC-DS Q48   | TPC-DS Q49   | TPC-DS Q50   | TPC-DS Q51   | TPC-DS Q52   | TPC-DS Q53   | TPC-DS Q54   | TPC-DS Q55   | TPC-DS Q56   | TPC-DS Q57   | TPC-DS Q58   | TPC-DS Q59   | TPC-DS Q60   | TPC-DS Q61   | TPC-DS Q62   | TPC-DS Q63   | TPC-DS Q64   | TPC-DS Q65   | TPC-DS Q66   | TPC-DS Q67   | TPC-DS Q68   | TPC-DS Q69   | TPC-DS Q70   | TPC-DS Q71   | TPC-DS Q72   | TPC-DS Q73   | TPC-DS Q74   | TPC-DS Q75   | TPC-DS Q76   | TPC-DS Q77   | TPC-DS Q78   | TPC-DS Q79   | TPC-DS Q80   | TPC-DS Q81   | TPC-DS Q82   | TPC-DS Q83   | TPC-DS Q84   | TPC-DS Q85   | TPC-DS Q86   | TPC-DS Q87   | TPC-DS Q88   | TPC-DS Q89   | TPC-DS Q90   | TPC-DS Q91   | TPC-DS Q92   | TPC-DS Q93   | TPC-DS Q94   | TPC-DS Q95   | TPC-DS Q96   | TPC-DS Q97   | TPC-DS Q98   | TPC-DS Q99   | complete   |
|:----------------|-------:|:------------|:------------|:------------|:------------|:------------|:------------|:------------|:------------|:------------|:-------------|:-------------|:-------------|:-------------|:----------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:----------------|:----------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:----------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-----------|
| starrocks-1-1-1 |      1 | 1/1         | 1/1         | 1/1         | 1/1         | 1/1         | 1/1         | 1/1         | 1/1         | 1/1         | 1/1          | 1/1          | 1/1          | 1/1          | 1/1             | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1             | 1/1             | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1             | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | yes        |

Pods that completed each query, out of the pods the phase ran (`completed/pods`). Counted per phase, so a failure in one phase does not change another phase's row. `complete` = every pod completed every active query.

### Latency of Timer Execution [ms]
| Queries       |   starrocks-1-1-1-1-1 |
|:--------------|----------------------:|
| TPC-DS Q1     |                171.21 |
| TPC-DS Q2     |                214.77 |
| TPC-DS Q3     |                 61.11 |
| TPC-DS Q4     |                475.90 |
| TPC-DS Q5     |                162.48 |
| TPC-DS Q6     |                 90.68 |
| TPC-DS Q7     |                111.87 |
| TPC-DS Q8     |                 82.48 |
| TPC-DS Q9     |                 99.32 |
| TPC-DS Q10    |                 93.35 |
| TPC-DS Q11    |                210.99 |
| TPC-DS Q12    |                 65.86 |
| TPC-DS Q13    |                 86.17 |
| TPC-DS Q14a+b |               1797.68 |
| TPC-DS Q15    |                 56.55 |
| TPC-DS Q16    |                104.83 |
| TPC-DS Q17    |                 72.75 |
| TPC-DS Q18    |                 77.20 |
| TPC-DS Q19    |                 52.21 |
| TPC-DS Q20    |                 41.71 |
| TPC-DS Q21    |                 52.25 |
| TPC-DS Q22    |                257.89 |
| TPC-DS Q23a+b |                567.78 |
| TPC-DS Q24a+b |                188.93 |
| TPC-DS Q25    |                 62.34 |
| TPC-DS Q26    |                 56.10 |
| TPC-DS Q27    |                 72.59 |
| TPC-DS Q28    |                 92.58 |
| TPC-DS Q29    |                113.13 |
| TPC-DS Q30    |                 71.72 |
| TPC-DS Q31    |                104.02 |
| TPC-DS Q32    |                 41.34 |
| TPC-DS Q33    |                120.67 |
| TPC-DS Q34    |                 62.09 |
| TPC-DS Q35    |                 99.21 |
| TPC-DS Q36    |                 81.29 |
| TPC-DS Q37    |                 75.14 |
| TPC-DS Q38    |                 75.15 |
| TPC-DS Q39a+b |                207.47 |
| TPC-DS Q40    |                 83.73 |
| TPC-DS Q41    |                 84.72 |
| TPC-DS Q42    |                 33.85 |
| TPC-DS Q43    |                 51.81 |
| TPC-DS Q44    |                 68.38 |
| TPC-DS Q45    |                 57.49 |
| TPC-DS Q46    |                 36.94 |
| TPC-DS Q47    |                158.76 |
| TPC-DS Q48    |                 66.98 |
| TPC-DS Q49    |                 83.41 |
| TPC-DS Q50    |                 58.15 |
| TPC-DS Q51    |                143.83 |
| TPC-DS Q52    |                 37.26 |
| TPC-DS Q53    |                 56.66 |
| TPC-DS Q54    |                 52.99 |
| TPC-DS Q55    |                 28.92 |
| TPC-DS Q56    |                105.09 |
| TPC-DS Q57    |                216.44 |
| TPC-DS Q58    |                137.31 |
| TPC-DS Q59    |                268.41 |
| TPC-DS Q60    |                 84.89 |
| TPC-DS Q61    |                 56.17 |
| TPC-DS Q62    |                 54.46 |
| TPC-DS Q63    |                 56.00 |
| TPC-DS Q64    |                161.35 |
| TPC-DS Q65    |                 72.60 |
| TPC-DS Q66    |                 99.51 |
| TPC-DS Q67    |                452.30 |
| TPC-DS Q68    |                 56.44 |
| TPC-DS Q69    |                138.95 |
| TPC-DS Q70    |                 99.12 |
| TPC-DS Q71    |                 54.71 |
| TPC-DS Q72    |                104.77 |
| TPC-DS Q73    |                 39.02 |
| TPC-DS Q74    |                129.22 |
| TPC-DS Q75    |                150.00 |
| TPC-DS Q76    |                 50.85 |
| TPC-DS Q77    |                 91.30 |
| TPC-DS Q78    |                116.10 |
| TPC-DS Q79    |                 58.48 |
| TPC-DS Q80    |                201.98 |
| TPC-DS Q81    |                 88.73 |
| TPC-DS Q82    |                 51.57 |
| TPC-DS Q83    |                 72.41 |
| TPC-DS Q84    |                 50.03 |
| TPC-DS Q85    |                 61.74 |
| TPC-DS Q86    |                 40.33 |
| TPC-DS Q87    |                 84.99 |
| TPC-DS Q88    |                 91.45 |
| TPC-DS Q89    |                 51.51 |
| TPC-DS Q90    |                 48.82 |
| TPC-DS Q91    |                 55.22 |
| TPC-DS Q92    |                 37.77 |
| TPC-DS Q93    |                 47.11 |
| TPC-DS Q94    |                 79.46 |
| TPC-DS Q95    |                326.34 |
| TPC-DS Q96    |                 42.27 |
| TPC-DS Q97    |                 58.20 |
| TPC-DS Q98    |                166.84 |
| TPC-DS Q99    |                 68.76 |

### Errors (failed queries)

No errors

### Warnings (result mismatch)

No warnings

### Monitoring

### Loading phase: SUT deployment

| DBMS              |   CPU [CPUs] |   Max CPU |   Max RAM [Gb] |   Max RAM Cached [Gb] |
|:------------------|-------------:|----------:|---------------:|----------------------:|
| starrocks-1-1-1-1 |        86.25 |      0.81 |           1.63 |                  3.11 |

### Benchmarking phase: SUT deployment

| DBMS              | CPU [CPUs]   |   Max CPU |   Max RAM [Gb] |   Max RAM Cached [Gb] |
|:------------------|:-------------|----------:|---------------:|----------------------:|
| starrocks-1-1-1-1 | n/a          |      1.55 |           3.96 |                  5.90 |

### Application Metrics

#### Loading phase: SUT deployment

| DBMS              |   Queries [queries/s] |   Failed Queries [count] |   Query Latency, 99th Percentile [ms] |   Rows Read [rows/s] |   Data Read [MiB/s] |
|:------------------|----------------------:|-------------------------:|--------------------------------------:|---------------------:|--------------------:|
| starrocks-1-1-1-1 |                  0.01 |                     0.00 |                                140.00 |                 0.00 |                0.00 |

#### Benchmarking phase: SUT deployment

| DBMS              |   Queries [queries/s] |   Failed Queries [count] |   Query Latency, 99th Percentile [ms] |   Rows Read [rows/s] |   Data Read [MiB/s] |
|:------------------|----------------------:|-------------------------:|--------------------------------------:|---------------------:|--------------------:|
| starrocks-1-1-1-1 |                  0.28 |                     0.00 |                               1314.00 |           1766951.51 |               22.66 |

### Tests
* TEST passed: Loading measured in this experiment
* TEST passed: Data parameters as requested
* TEST passed: Init scripts without errors
* TEST passed: Loader pods without errors
* TEST passed: Loading completed without failures
* TEST passed: No SUT container restarts
* TEST skipped: SUT data survived container restarts (no restarts)
* TEST passed: SUT pods not replaced
* TEST passed: Host information complete
* TEST passed: Loading phase: SUT deployment contains no 0 or NaN in CPU [CPUs]
* TEST skipped: Benchmarking phase: SUT deployment contains 0 or NaN in CPU [CPUs] (phase shorter than monitoring scrape interval)
* TEST passed: Monitoring returned data
* TEST passed: All expected metrics present (74 metric files)
* TEST passed: No monitoring metrics missing
* TEST passed: Geo Times [s] contains no 0 or NaN
* TEST passed: Power@Size [~Q/h] contains no 0 or NaN
* TEST passed: Throughput@Size contains no 0 or NaN
* TEST passed: No SQL errors
* TEST passed: No SQL warnings
* TEST passed: All active queries counted in the totals
* TEST skipped: EXPLAIN captured for every active query (-se/--store-explain not used)
* TEST passed: Workflow as planned
* TEST passed: Results of all benchmarker pods
* TEST passed: Benchmarker pods without errors

Test successful!
```

</details>


## SSB

Star schema:

```bash
bexhoma ssb \
  -dbms StarRocks \
  -sf 10 \
  -nc 1 \
  -ne 1 \
  -nlp 8 \
  -xdt \
  -m \
  -ma \
  -ms $BEXHOMA_MS \
  -lc 16 \
  -lr 64Gi \
  -rc 16 \
  -rr 64Gi \
  -rnn $BEXHOMA_NODE_SUT -rnl $BEXHOMA_NODE_LOAD -rnb $BEXHOMA_NODE_BENCHMARK \
  -ks no \
  run &>$LOG_DIR/docs_ssb_starrocks.log
```

### Example Result: Star Schema

<details>
<summary>Show <a href="https://github.com/Beuth-Erdelt/Benchmark-Experiment-Host-Manager/blob/master/logs_tests/docs_ssb_starrocks_summary.md" target="_blank" rel="noopener">docs_ssb_starrocks.log</a></summary>

```markdown
## Show Summary

### Workload
SSB Queries SF=10
* Type: ssb
* Duration: 410s 
* Code: 1795966497
* This includes the 13 queries of the Star Schema Benchmark (O'Neil et al., revision 3, 2009) with the constants of the specification (Q2.3: brand 'MFGR#2239', as used by ClickHouse and Doris; the specification's text and SQL disagree there).
* This experiment compares run time and resource consumption of SSB queries in different DBMS.
  * Schema is the star schema (-xsv normal).
  * SSB (SF=10) data is loaded and benchmark is executed.
  * Queries use the constants of the specification (-xqv spec).
  * Query ordering is Q1.1 - Q4.3.
  * Timeout per query is 1800.
  * Data transfer volume per query is also measured.
  * Load durability is relaxed (-xld; restored after the load).
  * Experiment uses bexhoma version 0.13.1.
  * System metrics are monitored by a cluster-wide installation for the SUT.
  * Application metrics are monitored by sidecar containers.
  * Experiment is limited to DBMS ['StarRocks'].
  * Import is handled by 8 processes (pods).
  * Loading is fixed to cl-worker38.
  * Benchmarking is fixed to cl-worker38.
  * SUT is fixed to cl-worker36.
  * Loading is tested with [1] threads, split into [8] pods.
  * Benchmarking is tested with [1] threads, split into [1] pods.
  * Benchmarking is run as [1] times the number of benchmarking pods.
  * Experiment is run once.
  * Maximum DBMS across the whole cluster is 10.
  * SUT requests 16 CPU and 64Gi RAM. CPU limit is 16. RAM limit is 64Gi.

### Connections
* starrocks-1-1-1-1-1 uses docker image starrocks/allin1-ubuntu:4.1.8
  * RAM:2164173156352
  * CPU:INTEL(R) XEON(R) PLATINUM 8570
  * Cores:224
  * host:6.8.0-147-generic
  * node:cl-worker36
  * disk:780875
  * datadisk:3927
  * cpu_list:0-223
  * requests_cpu:16
  * requests_memory:64Gi
  * limits_cpu:16
  * limits_memory:64Gi
  * resources_total: 16.0 CPU, 64.0 GiB RAM requested in 1 pods
    * sut: 1 x, 16.0 CPU, 64.0 GiB RAM
  * load_durability: relaxed
  * eval_parameters
    * code:1795966497

### Ingestion
* StarRocks-1: 12 of 12 units ok

### SUT Container Restarts
* bexhoma-sut-starrocks-1-1795966497-7b46c644f5-5lstz: 0

### Workflow

#### Actual

* DBMS StarRocks-1 - Experiment 1 Client 1: ssb (1 pods)

#### Planned

* DBMS StarRocks-1 - Experiment 1 Client 1: ssb (1 pods)

### Loading

#### Per Run

| DBMS          |   experiment_run |   SF |   time_load |   time_preload |   time_generate |   time_ingest |   time_postload |   loading_pods |   threads | tenant_id   | type_tenants   |   num_tenants | vol_tenants   |   Throughput [SF/h] | loading_inherited   |
|:--------------|-----------------:|-----:|------------:|---------------:|----------------:|--------------:|----------------:|---------------:|----------:|:------------|:---------------|--------------:|:--------------|--------------------:|:--------------------|
| StarRocks-1-1 |                1 |   10 |       53.00 |           4.00 |           16.00 |         21.00 |            3.00 |              8 |         0 |             | None           |             0 | False         |              679.25 | False               |

### Benchmarking

#### Per Connection

| connection          | phase           | job               |   experiment_run |   client |   benchmark_run |   child |    SF |   num_of_queries |   num_of_executions |   time [s] |   Geo Times [s] |   Power@Size [~Q/h] |   Throughput@Size |   tenant_id |
|:--------------------|:----------------|:------------------|-----------------:|---------:|----------------:|--------:|------:|-----------------:|--------------------:|-----------:|----------------:|--------------------:|------------------:|------------:|
| starrocks-1-1-1-1-1 | starrocks-1-1-1 | starrocks-1-1-1-1 |                1 |        1 |               1 |       1 | 10.00 |               13 |                  13 |          3 |            0.10 |           399432.09 |         156000.00 |          -1 |

#### Per Phase

| DBMS            | phase           |   experiment_run |   client |   benchmark_run |   pod_count |    SF |   num_of_queries |   num_of_executions |   time [s] |   Geo Times [s] |   Power@Size [~Q/h] |   Throughput@Size |   tenant_id |
|:----------------|:----------------|-----------------:|---------:|----------------:|------------:|------:|-----------------:|--------------------:|-----------:|----------------:|--------------------:|------------------:|------------:|
| starrocks-1-1-1 | starrocks-1-1-1 |                1 |        1 |               1 |           1 | 10.00 |               13 |                  13 |          3 |            0.10 |           399432.09 |         156000.00 |          -1 |

#### Query Completion per Phase

| phase           |   pods | Q1.1: Revenue increase from eliminating discounts in a year (SSB Q1.1)   | Q1.2: Revenue increase from eliminating discounts in a month (SSB Q1.2)   | Q1.3: Revenue increase from eliminating discounts in a week (SSB Q1.3)   | Q2.1: Revenue by year and brand for a product category and supplier region (SSB Q2.1)   | Q2.2: Revenue by year and brand for a brand range and supplier region (SSB Q2.2)   | Q2.3: Revenue by year for one brand and supplier region (SSB Q2.3)   | Q3.1: Revenue by customer and supplier nation and year within a region (SSB Q3.1)   | Q3.2: Revenue by customer and supplier city and year within a nation (SSB Q3.2)   | Q3.3: Revenue by customer and supplier city and year for two cities (SSB Q3.3)   | Q3.4: Revenue by customer and supplier city for two cities in one month (SSB Q3.4)   | Q4.1: Profit by year and customer nation for a region and two manufacturers (SSB Q4.1)   | Q4.2: Profit by year, supplier nation and category for two years (SSB Q4.2)   | Q4.3: Profit by year, supplier city and brand for a nation and category (SSB Q4.3)   | complete   |
|:----------------|-------:|:-------------------------------------------------------------------------|:--------------------------------------------------------------------------|:-------------------------------------------------------------------------|:----------------------------------------------------------------------------------------|:-----------------------------------------------------------------------------------|:---------------------------------------------------------------------|:------------------------------------------------------------------------------------|:----------------------------------------------------------------------------------|:---------------------------------------------------------------------------------|:-------------------------------------------------------------------------------------|:-----------------------------------------------------------------------------------------|:------------------------------------------------------------------------------|:-------------------------------------------------------------------------------------|:-----------|
| starrocks-1-1-1 |      1 | 1/1                                                                      | 1/1                                                                       | 1/1                                                                      | 1/1                                                                                     | 1/1                                                                                | 1/1                                                                  | 1/1                                                                                 | 1/1                                                                               | 1/1                                                                              | 1/1                                                                                  | 1/1                                                                                      | 1/1                                                                           | 1/1                                                                                  | yes        |

Pods that completed each query, out of the pods the phase ran (`completed/pods`). Counted per phase, so a failure in one phase does not change another phase's row. `complete` = every pod completed every active query.

### Latency of Timer Execution [ms]
| Queries                                                                                |   starrocks-1-1-1-1-1 |
|:---------------------------------------------------------------------------------------|----------------------:|
| Q1.1: Revenue increase from eliminating discounts in a year (SSB Q1.1)                 |                130.77 |
| Q1.2: Revenue increase from eliminating discounts in a month (SSB Q1.2)                |                 33.99 |
| Q1.3: Revenue increase from eliminating discounts in a week (SSB Q1.3)                 |                 28.99 |
| Q2.1: Revenue by year and brand for a product category and supplier region (SSB Q2.1)  |                212.28 |
| Q2.2: Revenue by year and brand for a brand range and supplier region (SSB Q2.2)       |                 81.36 |
| Q2.3: Revenue by year for one brand and supplier region (SSB Q2.3)                     |                101.63 |
| Q3.1: Revenue by customer and supplier nation and year within a region (SSB Q3.1)      |                 94.45 |
| Q3.2: Revenue by customer and supplier city and year within a nation (SSB Q3.2)        |                 84.62 |
| Q3.3: Revenue by customer and supplier city and year for two cities (SSB Q3.3)         |                 84.63 |
| Q3.4: Revenue by customer and supplier city for two cities in one month (SSB Q3.4)     |                 45.17 |
| Q4.1: Profit by year and customer nation for a region and two manufacturers (SSB Q4.1) |                239.85 |
| Q4.2: Profit by year, supplier nation and category for two years (SSB Q4.2)            |                118.34 |
| Q4.3: Profit by year, supplier city and brand for a nation and category (SSB Q4.3)     |                132.00 |

### Errors (failed queries)

No errors

### Warnings (result mismatch)

No warnings

### Monitoring

### Loading phase: SUT deployment

| DBMS              |   CPU [CPUs] |   Max CPU |   Max RAM [Gb] |   Max RAM Cached [Gb] |
|:------------------|-------------:|----------:|---------------:|----------------------:|
| starrocks-1-1-1-1 |       135.92 |      4.11 |           1.65 |                  4.95 |

### Benchmarking phase: SUT deployment

| DBMS              | CPU [CPUs]   |   Max CPU |   Max RAM [Gb] |   Max RAM Cached [Gb] |
|:------------------|:-------------|----------:|---------------:|----------------------:|
| starrocks-1-1-1-1 | n/a          |      0.13 |           1.73 |                  5.02 |

### Application Metrics

#### Loading phase: SUT deployment

| DBMS              |   Queries [queries/s] |   Failed Queries [count] |   Query Latency, 99th Percentile [ms] |   Rows Read [rows/s] |   Data Read [MiB/s] |
|:------------------|----------------------:|-------------------------:|--------------------------------------:|---------------------:|--------------------:|
| starrocks-1-1-1-1 |                  0.01 |                     0.00 |                                135.00 |                 0.00 |                0.00 |

#### Benchmarking phase: SUT deployment

| DBMS              |   Queries [queries/s] |   Failed Queries [count] |   Query Latency, 99th Percentile [ms] |   Rows Read [rows/s] |   Data Read [MiB/s] |
|:------------------|----------------------:|-------------------------:|--------------------------------------:|---------------------:|--------------------:|
| starrocks-1-1-1-1 |                  0.02 |                     0.00 |                                 82.00 |                 0.00 |                0.00 |

### Tests
* TEST passed: Loading measured in this experiment
* TEST passed: Data parameters as requested
* TEST passed: Init scripts without errors
* TEST passed: Loader pods without errors
* TEST passed: Loading completed without failures
* TEST passed: No SUT container restarts
* TEST skipped: SUT data survived container restarts (no restarts)
* TEST passed: SUT pods not replaced
* TEST passed: Host information complete
* TEST passed: Loading phase: SUT deployment contains no 0 or NaN in CPU [CPUs]
* TEST skipped: Benchmarking phase: SUT deployment contains 0 or NaN in CPU [CPUs] (phase shorter than monitoring scrape interval)
* TEST passed: Monitoring returned data
* TEST passed: All expected metrics present (48 metric files)
* TEST passed: No monitoring metrics missing
* TEST passed: Geo Times [s] contains no 0 or NaN
* TEST passed: Power@Size [~Q/h] contains no 0 or NaN
* TEST passed: Throughput@Size contains no 0 or NaN
* TEST passed: No SQL errors
* TEST passed: No SQL warnings
* TEST passed: All active queries counted in the totals
* TEST skipped: EXPLAIN captured for every active query (-se/--store-explain not used)
* TEST passed: Workflow as planned
* TEST passed: Results of all benchmarker pods
* TEST passed: Benchmarker pods without errors

Test successful!
```

</details>

Flat schema:

```bash
bexhoma ssb \
  -dbms StarRocks \
  -sf 10 \
  -xsv flat \
  -nc 1 \
  -ne 1 \
  -nlp 8 \
  -xdt \
  -m \
  -ma \
  -ms $BEXHOMA_MS \
  -lc 16 \
  -lr 64Gi \
  -rc 16 \
  -rr 64Gi \
  -rnn $BEXHOMA_NODE_SUT -rnl $BEXHOMA_NODE_LOAD -rnb $BEXHOMA_NODE_BENCHMARK \
  -ks no \
  run &>$LOG_DIR/docs_ssb_starrocks_flat.log
```

### Example Result: Flat Schema

<details>
<summary>Show <a href="https://github.com/Beuth-Erdelt/Benchmark-Experiment-Host-Manager/blob/master/logs_tests/docs_ssb_starrocks_flat_summary.md" target="_blank" rel="noopener">docs_ssb_starrocks_flat.log</a></summary>

```markdown
## Show Summary

### Workload
SSB Queries SF=10
* Type: ssb
* Duration: 429s 
* Code: 1795966979
* This includes the 13 queries of the Star Schema Benchmark (O'Neil et al., revision 3, 2009) with the constants of the specification (Q2.3: brand 'MFGR#2239', as used by ClickHouse and Doris; the specification's text and SQL disagree there). The queries read the denormalized table lineorder_flat; year, month and week come from lo_orderdate.
* This experiment compares run time and resource consumption of SSB queries in different DBMS.
  * Schema is the flat table lineorder_flat (-xsv flat).
  * SSB (SF=10) data is loaded and benchmark is executed.
  * Queries use the constants of the specification (-xqv spec).
  * Query ordering is Q1.1 - Q4.3.
  * Timeout per query is 1800.
  * Data transfer volume per query is also measured.
  * Load durability is relaxed (-xld; restored after the load).
  * Experiment uses bexhoma version 0.13.1.
  * System metrics are monitored by a cluster-wide installation for the SUT.
  * Application metrics are monitored by sidecar containers.
  * Experiment is limited to DBMS ['StarRocks'].
  * Import is handled by 8 processes (pods).
  * Loading is fixed to cl-worker38.
  * Benchmarking is fixed to cl-worker38.
  * SUT is fixed to cl-worker36.
  * Loading is tested with [1] threads, split into [8] pods.
  * Benchmarking is tested with [1] threads, split into [1] pods.
  * Benchmarking is run as [1] times the number of benchmarking pods.
  * Experiment is run once.
  * Maximum DBMS across the whole cluster is 10.
  * SUT requests 16 CPU and 64Gi RAM. CPU limit is 16. RAM limit is 64Gi.

### Connections
* starrocks-1-1-1-1-1 uses docker image starrocks/allin1-ubuntu:4.1.8
  * RAM:2164173156352
  * CPU:INTEL(R) XEON(R) PLATINUM 8570
  * Cores:224
  * host:6.8.0-147-generic
  * node:cl-worker36
  * disk:787286
  * datadisk:10297
  * cpu_list:0-223
  * requests_cpu:16
  * requests_memory:64Gi
  * limits_cpu:16
  * limits_memory:64Gi
  * resources_total: 16.0 CPU, 64.0 GiB RAM requested in 1 pods
    * sut: 1 x, 16.0 CPU, 64.0 GiB RAM
  * load_durability: relaxed
  * eval_parameters
    * code:1795966979

### Ingestion
* StarRocks-1: 8 of 8 units ok

### SUT Container Restarts
* bexhoma-sut-starrocks-1-1795966979-ccdf666b7-8vmr6: 0

### Workflow

#### Actual

* DBMS StarRocks-1 - Experiment 1 Client 1: ssb (1 pods)

#### Planned

* DBMS StarRocks-1 - Experiment 1 Client 1: ssb (1 pods)

### Loading

#### Per Run

| DBMS          |   experiment_run |   SF |   time_load |   time_preload |   time_generate |   time_ingest |   time_postload |   loading_pods |   threads | tenant_id   | type_tenants   |   num_tenants | vol_tenants   |   Throughput [SF/h] | loading_inherited   |
|:--------------|-----------------:|-----:|------------:|---------------:|----------------:|--------------:|----------------:|---------------:|----------:|:------------|:---------------|--------------:|:--------------|--------------------:|:--------------------|
| StarRocks-1-1 |                1 |   10 |       96.00 |           3.00 |           17.00 |         59.00 |            8.00 |              8 |         0 |             | None           |             0 | False         |              375.00 | False               |

### Benchmarking

#### Per Connection

| connection          | phase           | job               |   experiment_run |   client |   benchmark_run |   child |    SF |   num_of_queries |   num_of_executions |   time [s] |   Geo Times [s] |   Power@Size [~Q/h] |   Throughput@Size |   tenant_id |
|:--------------------|:----------------|:------------------|-----------------:|---------:|----------------:|--------:|------:|-----------------:|--------------------:|-----------:|----------------:|--------------------:|------------------:|------------:|
| starrocks-1-1-1-1-1 | starrocks-1-1-1 | starrocks-1-1-1-1 |                1 |        1 |               1 |       1 | 10.00 |               13 |                  13 |          5 |            0.06 |           650749.40 |          93600.00 |          -1 |

#### Per Phase

| DBMS            | phase           |   experiment_run |   client |   benchmark_run |   pod_count |    SF |   num_of_queries |   num_of_executions |   time [s] |   Geo Times [s] |   Power@Size [~Q/h] |   Throughput@Size |   tenant_id |
|:----------------|:----------------|-----------------:|---------:|----------------:|------------:|------:|-----------------:|--------------------:|-----------:|----------------:|--------------------:|------------------:|------------:|
| starrocks-1-1-1 | starrocks-1-1-1 |                1 |        1 |               1 |           1 | 10.00 |               13 |                  13 |          5 |            0.06 |           650749.40 |          93600.00 |          -1 |

#### Query Completion per Phase

| phase           |   pods | Q1.1: Revenue increase from eliminating discounts in a year (SSB Q1.1)   | Q1.2: Revenue increase from eliminating discounts in a month (SSB Q1.2)   | Q1.3: Revenue increase from eliminating discounts in a week (SSB Q1.3)   | Q2.1: Revenue by year and brand for a product category and supplier region (SSB Q2.1)   | Q2.2: Revenue by year and brand for a brand range and supplier region (SSB Q2.2)   | Q2.3: Revenue by year for one brand and supplier region (SSB Q2.3)   | Q3.1: Revenue by customer and supplier nation and year within a region (SSB Q3.1)   | Q3.2: Revenue by customer and supplier city and year within a nation (SSB Q3.2)   | Q3.3: Revenue by customer and supplier city and year for two cities (SSB Q3.3)   | Q3.4: Revenue by customer and supplier city for two cities in one month (SSB Q3.4)   | Q4.1: Profit by year and customer nation for a region and two manufacturers (SSB Q4.1)   | Q4.2: Profit by year, supplier nation and category for two years (SSB Q4.2)   | Q4.3: Profit by year, supplier city and brand for a nation and category (SSB Q4.3)   | complete   |
|:----------------|-------:|:-------------------------------------------------------------------------|:--------------------------------------------------------------------------|:-------------------------------------------------------------------------|:----------------------------------------------------------------------------------------|:-----------------------------------------------------------------------------------|:---------------------------------------------------------------------|:------------------------------------------------------------------------------------|:----------------------------------------------------------------------------------|:---------------------------------------------------------------------------------|:-------------------------------------------------------------------------------------|:-----------------------------------------------------------------------------------------|:------------------------------------------------------------------------------|:-------------------------------------------------------------------------------------|:-----------|
| starrocks-1-1-1 |      1 | 1/1                                                                      | 1/1                                                                       | 1/1                                                                      | 1/1                                                                                     | 1/1                                                                                | 1/1                                                                  | 1/1                                                                                 | 1/1                                                                               | 1/1                                                                              | 1/1                                                                                  | 1/1                                                                                      | 1/1                                                                           | 1/1                                                                                  | yes        |

Pods that completed each query, out of the pods the phase ran (`completed/pods`). Counted per phase, so a failure in one phase does not change another phase's row. `complete` = every pod completed every active query.

### Latency of Timer Execution [ms]
| Queries                                                                                |   starrocks-1-1-1-1-1 |
|:---------------------------------------------------------------------------------------|----------------------:|
| Q1.1: Revenue increase from eliminating discounts in a year (SSB Q1.1)                 |                117.20 |
| Q1.2: Revenue increase from eliminating discounts in a month (SSB Q1.2)                |                 31.25 |
| Q1.3: Revenue increase from eliminating discounts in a week (SSB Q1.3)                 |                 25.90 |
| Q2.1: Revenue by year and brand for a product category and supplier region (SSB Q2.1)  |                156.86 |
| Q2.2: Revenue by year and brand for a brand range and supplier region (SSB Q2.2)       |                 72.43 |
| Q2.3: Revenue by year for one brand and supplier region (SSB Q2.3)                     |                 33.44 |
| Q3.1: Revenue by customer and supplier nation and year within a region (SSB Q3.1)      |                107.12 |
| Q3.2: Revenue by customer and supplier city and year within a nation (SSB Q3.2)        |                 72.92 |
| Q3.3: Revenue by customer and supplier city and year for two cities (SSB Q3.3)         |                 44.79 |
| Q3.4: Revenue by customer and supplier city for two cities in one month (SSB Q3.4)     |                 26.48 |
| Q4.1: Profit by year and customer nation for a region and two manufacturers (SSB Q4.1) |                101.10 |
| Q4.2: Profit by year, supplier nation and category for two years (SSB Q4.2)            |                 37.68 |
| Q4.3: Profit by year, supplier city and brand for a nation and category (SSB Q4.3)     |                 35.73 |

### Errors (failed queries)

No errors

### Warnings (result mismatch)

No warnings

### Monitoring

### Loading phase: SUT deployment

| DBMS              |   CPU [CPUs] |   Max CPU |   Max RAM [Gb] |   Max RAM Cached [Gb] |
|:------------------|-------------:|----------:|---------------:|----------------------:|
| starrocks-1-1-1-1 |       440.05 |     11.99 |           2.82 |                 12.27 |

### Benchmarking phase: SUT deployment

| DBMS              | CPU [CPUs]   |   Max CPU |   Max RAM [Gb] |   Max RAM Cached [Gb] |
|:------------------|:-------------|----------:|---------------:|----------------------:|
| starrocks-1-1-1-1 | n/a          |      0.12 |           2.15 |                 11.73 |

### Application Metrics

#### Loading phase: SUT deployment

| DBMS              |   Queries [queries/s] |   Failed Queries [count] |   Query Latency, 99th Percentile [ms] |   Rows Read [rows/s] |   Data Read [MiB/s] |
|:------------------|----------------------:|-------------------------:|--------------------------------------:|---------------------:|--------------------:|
| starrocks-1-1-1-1 |                  0.01 |                     0.00 |                                161.00 |                 0.00 |                0.00 |

#### Benchmarking phase: SUT deployment

| DBMS              |   Queries [queries/s] |   Failed Queries [count] |   Query Latency, 99th Percentile [ms] |   Rows Read [rows/s] |   Data Read [MiB/s] |
|:------------------|----------------------:|-------------------------:|--------------------------------------:|---------------------:|--------------------:|
| starrocks-1-1-1-1 |                  0.02 |                     0.00 |                                 23.00 |                 0.03 |                0.00 |

### Tests
* TEST passed: Loading measured in this experiment
* TEST passed: Data parameters as requested
* TEST passed: Init scripts without errors
* TEST passed: Loader pods without errors
* TEST passed: Loading completed without failures
* TEST passed: No SUT container restarts
* TEST skipped: SUT data survived container restarts (no restarts)
* TEST passed: SUT pods not replaced
* TEST passed: Host information complete
* TEST passed: Loading phase: SUT deployment contains no 0 or NaN in CPU [CPUs]
* TEST skipped: Benchmarking phase: SUT deployment contains 0 or NaN in CPU [CPUs] (phase shorter than monitoring scrape interval)
* TEST passed: Monitoring returned data
* TEST passed: All expected metrics present (48 metric files)
* TEST passed: No monitoring metrics missing
* TEST passed: Geo Times [s] contains no 0 or NaN
* TEST passed: Power@Size [~Q/h] contains no 0 or NaN
* TEST passed: Throughput@Size contains no 0 or NaN
* TEST passed: No SQL errors
* TEST passed: No SQL warnings
* TEST passed: All active queries counted in the totals
* TEST skipped: EXPLAIN captured for every active query (-se/--store-explain not used)
* TEST passed: Workflow as planned
* TEST passed: Results of all benchmarker pods
* TEST passed: Benchmarker pods without errors

Test successful!
```

</details>


## Refresh Stream

```bash
bexhoma tpch \
  -dbms StarRocks \
  -sf 1 \
  -ne 3 \
  -xrs 3 \
  -nlp 8 \
  -ms $BEXHOMA_MS \
  -lc 16 \
  -lr 64Gi \
  -rc 16 \
  -rr 64Gi \
  -rss 50Gi \
  -rnn $BEXHOMA_NODE_SUT -rnl $BEXHOMA_NODE_LOAD -rnb $BEXHOMA_NODE_BENCHMARK \
  -ks no \
  run &>$LOG_DIR/docs_tpch_starrocks_refresh.log
```

### Example Result

<details>
<summary>Show <a href="https://github.com/Beuth-Erdelt/Benchmark-Experiment-Host-Manager/blob/master/logs_tests/docs_tpch_starrocks_refresh_summary.md" target="_blank" rel="noopener">docs_tpch_starrocks_refresh.log</a></summary>

```markdown
## Show Summary

### Workload
TPC-H Queries SF=1
* Type: tpch
* Duration: 432s 
* Code: 1795951027
* This includes the reading queries of TPC-H.
* This experiment compares run time and resource consumption of TPC-H queries in different DBMS.
  * TPC-H (SF=1) data is loaded and benchmark is executed.
  * Query ordering is Q1 - Q22.
  * All instances use the same query parameters.
  * Timeout per query is 1800.
  * A TPC-H refresh stream (RF1+RF2) runs in parallel, with 3 pair(s) applied per round.
  * Load durability is relaxed (-xld; restored after the load).
  * Experiment uses bexhoma version 0.13.1.
  * Experiment is limited to DBMS ['StarRocks'].
  * Import is handled by 8 processes (pods).
  * Loading is fixed to cl-worker38.
  * Benchmarking is fixed to cl-worker38.
  * SUT is fixed to cl-worker36.
  * Database uses ephemeral storage of size 50Gi.
  * Loading is tested with [1] threads, split into [8] pods.
  * Benchmarking is tested with [1] threads, split into [1] pods.
  * Benchmarking is run as [3] times the number of benchmarking pods.
  * Experiment is run once.
  * Maximum DBMS across the whole cluster is 10.
  * SUT requests 16 CPU and 64Gi RAM. CPU limit is 16. RAM limit is 64Gi.

### Connections
* starrocks-1-1-1-1-1 uses docker image starrocks/allin1-ubuntu:4.1.8
  * RAM:2164173156352
  * CPU:INTEL(R) XEON(R) PLATINUM 8570
  * Cores:224
  * host:6.8.0-147-generic
  * node:cl-worker36
  * disk:772385
  * datadisk:1736
  * cpu_list:0-223
  * requests_cpu:16
  * requests_memory:64Gi
  * limits_cpu:16
  * limits_memory:64Gi
  * resources_total: 16.0 CPU, 64.0 GiB RAM requested in 1 pods
    * sut: 1 x, 16.0 CPU, 64.0 GiB RAM
  * load_durability: relaxed
  * eval_parameters
    * code:1795951027
* starrocks-1-1-1-1-2 uses docker image starrocks/allin1-ubuntu:4.1.8
  * RAM:2164173156352
  * CPU:INTEL(R) XEON(R) PLATINUM 8570
  * Cores:224
  * host:6.8.0-147-generic
  * node:cl-worker36
  * disk:772385
  * datadisk:1736
  * cpu_list:0-223
  * requests_cpu:16
  * requests_memory:64Gi
  * limits_cpu:16
  * limits_memory:64Gi
  * resources_total: 16.0 CPU, 64.0 GiB RAM requested in 1 pods
    * sut: 1 x, 16.0 CPU, 64.0 GiB RAM
  * load_durability: relaxed
  * eval_parameters
    * code:1795951027
* starrocks-1-1-1-1-3 uses docker image starrocks/allin1-ubuntu:4.1.8
  * RAM:2164173156352
  * CPU:INTEL(R) XEON(R) PLATINUM 8570
  * Cores:224
  * host:6.8.0-147-generic
  * node:cl-worker36
  * disk:772385
  * datadisk:1736
  * cpu_list:0-223
  * requests_cpu:16
  * requests_memory:64Gi
  * limits_cpu:16
  * limits_memory:64Gi
  * resources_total: 16.0 CPU, 64.0 GiB RAM requested in 1 pods
    * sut: 1 x, 16.0 CPU, 64.0 GiB RAM
  * load_durability: relaxed
  * eval_parameters
    * code:1795951027

### Ingestion
* StarRocks-1: 50 of 50 units ok

### SUT Container Restarts
* bexhoma-sut-starrocks-1-1795951027-6c4cbdccb8-5m64b: 0

### Workflow

#### Actual

* DBMS StarRocks-1 - Experiment 1 Client 1: tpch (3 pods), tpch_refresh (1 pods)

#### Planned

* DBMS StarRocks-1 - Experiment 1 Client 1: tpch (3 pods), tpch_refresh (1 pods)

### Loading

#### Per Run

| DBMS          |   experiment_run |   SF |   time_load |   time_preload |   time_generate |   time_ingest |   time_postload |   loading_pods |   threads | tenant_id   | type_tenants   |   num_tenants | vol_tenants   |   Throughput [SF/h] | loading_inherited   |
|:--------------|-----------------:|-----:|------------:|---------------:|----------------:|--------------:|----------------:|---------------:|----------:|:------------|:---------------|--------------:|:--------------|--------------------:|:--------------------|
| StarRocks-1-1 |                1 |    1 |       38.00 |           5.00 |           14.00 |          5.00 |            3.00 |              8 |         0 |             | None           |             0 | False         |               94.74 | False               |

### Benchmarking

#### Per Connection

| connection          | phase           | job               |   experiment_run |   client |   benchmark_run |   child |   SF |   num_of_queries |   num_of_executions |   time [s] |   Geo Times [s] |   Power@Size [~Q/h] |   Throughput@Size |   tenant_id |
|:--------------------|:----------------|:------------------|-----------------:|---------:|----------------:|--------:|-----:|-----------------:|--------------------:|-----------:|----------------:|--------------------:|------------------:|------------:|
| starrocks-1-1-1-1-1 | starrocks-1-1-1 | starrocks-1-1-1-1 |                1 |        1 |               1 |       1 | 1.00 |               22 |                  22 |          5 |            0.07 |            52005.93 |          15840.00 |          -1 |
| starrocks-1-1-1-1-2 | starrocks-1-1-1 | starrocks-1-1-1-1 |                1 |        1 |               1 |       2 | 1.00 |               22 |                  22 |          7 |            0.07 |            54010.42 |          11314.29 |          -1 |
| starrocks-1-1-1-1-3 | starrocks-1-1-1 | starrocks-1-1-1-1 |                1 |        1 |               1 |       3 | 1.00 |               22 |                  22 |          6 |            0.06 |            57955.87 |          13200.00 |          -1 |

#### Per Phase

| DBMS            | phase           |   experiment_run |   client |   benchmark_run |   pod_count |   SF |   num_of_queries |   num_of_executions |   time [s] |   Geo Times [s] |   Power@Size [~Q/h] |   Throughput@Size |   tenant_id |
|:----------------|:----------------|-----------------:|---------:|----------------:|------------:|-----:|-----------------:|--------------------:|-----------:|----------------:|--------------------:|------------------:|------------:|
| starrocks-1-1-1 | starrocks-1-1-1 |                1 |        1 |               1 |           3 | 1.00 |               66 |                  66 |          7 |            0.07 |            54602.09 |          33942.86 |          -1 |

#### Query Completion per Phase

| phase           |   pods | Pricing Summary Report (TPC-H Q1)   | Minimum Cost Supplier Query (TPC-H Q2)   | Shipping Priority (TPC-H Q3)   | Order Priority Checking Query (TPC-H Q4)   | Local Supplier Volume (TPC-H Q5)   | Forecasting Revenue Change (TPC-H Q6)   | Volume Shipping Query (TPC-H Q7)   | National Market Share (TPC-H Q8)   | Product Type Profit Measure (TPC-H Q9)   | Returned Item Reporting Query (TPC-H Q10)   | Important Stock Identification (TPC-H Q11)   | Shipping Modes and Order Priority (TPC-H Q12)   | Customer Distribution (TPC-H Q13)   | Promotion Effect Query (TPC-H Q14)   | Top Supplier Query (TPC-H Q15)   | Parts/Supplier Relationship (TPC-H Q16)   | Small-Quantity-Order Revenue (TPC-H Q17)   | Large Volume Customer (TPC-H Q18)   | Discounted Revenue (TPC-H Q19)   | Potential Part Promotion (TPC-H Q20)   | Suppliers Who Kept Orders Waiting Query (TPC-H Q21)   | Global Sales Opportunity Query (TPC-H Q22)   | complete   |
|:----------------|-------:|:------------------------------------|:-----------------------------------------|:-------------------------------|:-------------------------------------------|:-----------------------------------|:----------------------------------------|:-----------------------------------|:-----------------------------------|:-----------------------------------------|:--------------------------------------------|:---------------------------------------------|:------------------------------------------------|:------------------------------------|:-------------------------------------|:---------------------------------|:------------------------------------------|:-------------------------------------------|:------------------------------------|:---------------------------------|:---------------------------------------|:------------------------------------------------------|:---------------------------------------------|:-----------|
| starrocks-1-1-1 |      3 | 3/3                                 | 3/3                                      | 3/3                            | 3/3                                        | 3/3                                | 3/3                                     | 3/3                                | 3/3                                | 3/3                                      | 3/3                                         | 3/3                                          | 3/3                                             | 3/3                                 | 3/3                                  | 3/3                              | 3/3                                       | 3/3                                        | 3/3                                 | 3/3                              | 3/3                                    | 3/3                                                   | 3/3                                          | yes        |

Pods that completed each query, out of the pods the phase ran (`completed/pods`). Counted per phase, so a failure in one phase does not change another phase's row. `complete` = every pod completed every active query.

### tpch_refresh

| connection          | phase           | job               |   experiment_run |   client |   benchmark_run |   pod_count | benchmark_begin     | benchmark_end       |   benchmark_duration |
|:--------------------|:----------------|:------------------|-----------------:|---------:|----------------:|------------:|:--------------------|:--------------------|---------------------:|
| starrocks-1-1-1-2-1 | starrocks-1-1-1 | starrocks-1-1-1-2 |                1 |        1 |               2 |           1 | 2026-11-29 12:23:43 | 2026-11-29 12:23:45 |                    2 |

### Latency of Timer Execution [ms]
| Queries                                             |   starrocks-1-1-1-1-1 |   starrocks-1-1-1-1-2 |   starrocks-1-1-1-1-3 |
|:----------------------------------------------------|----------------------:|----------------------:|----------------------:|
| Pricing Summary Report (TPC-H Q1)                   |                105.88 |                142.49 |                114.98 |
| Minimum Cost Supplier Query (TPC-H Q2)              |                 90.36 |                127.10 |                 80.63 |
| Shipping Priority (TPC-H Q3)                        |                 55.24 |                 67.27 |                 47.52 |
| Order Priority Checking Query (TPC-H Q4)            |                 51.28 |                 56.07 |                 39.07 |
| Local Supplier Volume (TPC-H Q5)                    |                122.23 |                 64.52 |                 69.17 |
| Forecasting Revenue Change (TPC-H Q6)               |                 36.27 |                 36.30 |                 35.20 |
| Volume Shipping Query (TPC-H Q7)                    |                 91.06 |                 87.27 |                 87.87 |
| National Market Share (TPC-H Q8)                    |                 69.98 |                 87.22 |                 93.04 |
| Product Type Profit Measure (TPC-H Q9)              |                 85.64 |                101.20 |                 91.70 |
| Returned Item Reporting Query (TPC-H Q10)           |                 68.14 |                 80.17 |                 81.76 |
| Important Stock Identification (TPC-H Q11)          |                 71.74 |                 62.55 |                 61.39 |
| Shipping Modes and Order Priority (TPC-H Q12)       |                 50.14 |                 45.09 |                 38.05 |
| Customer Distribution (TPC-H Q13)                   |                 70.13 |                 54.34 |                 56.84 |
| Promotion Effect Query (TPC-H Q14)                  |                 60.19 |                 50.28 |                 37.62 |
| Top Supplier Query (TPC-H Q15)                      |                 75.70 |                 44.78 |                 48.21 |
| Parts/Supplier Relationship (TPC-H Q16)             |                208.60 |                199.13 |                203.93 |
| Small-Quantity-Order Revenue (TPC-H Q17)            |                 47.42 |                 36.42 |                 40.10 |
| Large Volume Customer (TPC-H Q18)                   |                 69.37 |                 59.62 |                 61.06 |
| Discounted Revenue (TPC-H Q19)                      |                 39.59 |                 37.91 |                 38.14 |
| Potential Part Promotion (TPC-H Q20)                |                 63.15 |                 58.53 |                 54.24 |
| Suppliers Who Kept Orders Waiting Query (TPC-H Q21) |                 77.60 |                 84.03 |                 86.53 |
| Global Sales Opportunity Query (TPC-H Q22)          |                 44.71 |                 48.43 |                 51.06 |

### Errors (failed queries)

No errors

### Warnings (result mismatch)

No warnings

### Tests
* TEST passed: Loading measured in this experiment
* TEST passed: Data parameters as requested
* TEST passed: Init scripts without errors
* TEST passed: Loader pods without errors
* TEST passed: Loading completed without failures
* TEST passed: No SUT container restarts
* TEST skipped: SUT data survived container restarts (no restarts)
* TEST passed: SUT pods not replaced
* TEST passed: Host information complete
* TEST passed: Geo Times [s] contains no 0 or NaN
* TEST passed: Power@Size [~Q/h] contains no 0 or NaN
* TEST passed: Throughput@Size contains no 0 or NaN
* TEST passed: No SQL errors
* TEST passed: No SQL warnings
* TEST passed: All active queries counted in the totals
* TEST skipped: EXPLAIN captured for every active query (-se/--store-explain not used)
* TEST passed: Workflow as planned
* TEST passed: Results of all benchmarker pods
* TEST passed: Benchmarker pods without errors

Test successful!
```

</details>

The refresh stream ([loader_tpch_refresh_starrocks](https://github.com/Beuth-Erdelt/Benchmark-Experiment-Host-Manager/tree/master/images/tpch_refresh/loader_starrocks)) applies RF1 with Stream Load and RF2 with `DELETE ... WHERE <key> IN (...)` in chunks of 10000 order keys (StarRocks' `max_allowed_in_element_num_of_delete`), over the MySQL protocol.


## Shared-Data

`StarRocksS3` is the single node in shared-data mode: the tables are in object storage, the backend keeps a cache on local storage.
It uses the scripts of `StarRocks`, so both can run in one experiment.
It needs an entry in `object_stores` of the cluster context, see [Object Stores](Config.md#object-stores); [Object Storage](Storage.md#object-storage) explains what to know when comparing the two.
Without S3 in the cluster, a store with the source `garage` is enough to try it out.

```bash
bexhoma tpch \
  -dbms StarRocks StarRocksS3 \
  -sf 3 \
  -xqr 2 \
  -nc 2 \
  -ne 1 \
  -nlp 8 \
  -xdt \
  -m \
  -ma \
  -ms $BEXHOMA_MS \
  -mse 1 \
  -lc 16 \
  -lr 64Gi \
  -rc 16 \
  -rr 64Gi \
  -rsr \
  -rss 50Gi \
  -rst $BEXHOMA_STORAGE_CLASS \
  -rnn $BEXHOMA_NODE_SUT -rnl $BEXHOMA_NODE_LOAD -rnb $BEXHOMA_NODE_BENCHMARK \
  -ks no \
  run &>$LOG_DIR/docs_tpch_starrocks_s3.log
```

* The volume (`-rst`) holds the catalog of the frontend and the cache of the backend; the bucket holds the tables. StarRocks can only read one with the other, so bexhoma keeps, reuses and removes them as a pair (`-rsr`).
* The mode belongs to the catalog and cannot be changed later: `StarRocksS3` has volumes of its own and never uses one of `StarRocks`.
* Bucket, endpoint and keys come from bexhoma. StarRocks reads the keys from its environment; they are in no configuration file, not in the catalog and not on the volume.
* `-ma` adds the S3 counters of the backend to the table "Object Storage I/O" of the summary, see [Monitoring](Monitoring.md). A benchmarking phase shorter than the scrape interval shows no or too small values.
* A store with `'tls_verify': False` is refused, since StarRocks cannot skip the check of the certificate. Use `ca_secret` instead.

<details>
<summary>Show <a href="https://github.com/Beuth-Erdelt/Benchmark-Experiment-Host-Manager/blob/master/logs_tests/docs_tpch_starrocks_s3_summary.md" target="_blank" rel="noopener">docs_tpch_starrocks_s3.log</a></summary>

```markdown
## Show Summary

### Workload
TPC-H Queries SF=3
* Type: tpch
* Duration: 2024s 
* Code: 1798622520
* This includes the reading queries of TPC-H.
* This experiment compares run time and resource consumption of TPC-H queries in different DBMS.
  * TPC-H (SF=3) data is loaded and benchmark is executed.
  * Query ordering is Q1 - Q22.
  * All instances use the same query parameters.
  * Timeout per query is 1800.
  * Data transfer volume per query is also measured.
  * Load durability is relaxed (-xld; restored after the load).
  * Experiment uses bexhoma version 0.15.0.
  * System metrics are monitored by a cluster-wide installation for the SUT.
  * Application metrics are monitored by sidecar containers.
  * Experiment is limited to DBMS ['StarRocks', 'StarRocksS3'].
  * Import is handled by 8 processes (pods).
  * Loading is fixed to cl-worker38.
  * Benchmarking is fixed to cl-worker38.
  * SUT is fixed to cl-worker36.
  * Each query is repeated 2 times.
  * Database is persisted to disk of type nvme and size 50Gi. Persistent storage is removed at experiment start.
  * Loading is tested with [1] threads, split into [8] pods.
  * Benchmarking is tested with [1] threads, split into [1] pods.
  * Benchmarking is run as [1] times the number of benchmarking pods.
  * Experiment is run 2 times.
  * Maximum DBMS per experiment is 1.
  * Experiment is stopped and removed from the cluster at the first failed test (-ff).
  * Loading of a configuration is aborted when its SUT and loading pods stay idle (below 0.05 CPUs) for 15 minutes.
  * SUT requests 16 CPU and 64Gi RAM. CPU limit is 16. RAM limit is 64Gi.
  * Object store is ceph.

### Connections
* starrocks-1-1-1-1-1 uses docker image starrocks/allin1-ubuntu:4.1.8
  * RAM:2164173156352
  * CPU:INTEL(R) XEON(R) PLATINUM 8570
  * Cores:224
  * host:6.8.0-147-generic
  * node:cl-worker36
  * disk:752310
  * datadisk:2922
  * volume_size:49G
  * volume_used:2.9G
  * cpu_list:0-223
  * requests_cpu:16
  * requests_memory:64Gi
  * limits_cpu:16
  * limits_memory:64Gi
  * resources_total: 16.0 CPU, 64.0 GiB RAM requested in 1 pods
    * sut: 1 x, 16.0 CPU, 64.0 GiB RAM
  * load_durability: relaxed
  * eval_parameters
    * code:1798622520
* starrocks-1-2-1-1-1 uses docker image starrocks/allin1-ubuntu:4.1.8
  * RAM:2164173156352
  * CPU:INTEL(R) XEON(R) PLATINUM 8570
  * Cores:224
  * host:6.8.0-147-generic
  * node:cl-worker36
  * disk:751794
  * datadisk:2925
  * volume_size:49G
  * volume_used:2.9G
  * cpu_list:0-223
  * requests_cpu:16
  * requests_memory:64Gi
  * limits_cpu:16
  * limits_memory:64Gi
  * resources_total: 16.0 CPU, 64.0 GiB RAM requested in 1 pods
    * sut: 1 x, 16.0 CPU, 64.0 GiB RAM
  * load_durability: relaxed
  * eval_parameters
    * code:1798622520
* starrockss3-1-1-1-1-1 uses docker image starrocks/allin1-ubuntu:4.1.8
  * RAM:2164173156352
  * CPU:INTEL(R) XEON(R) PLATINUM 8570
  * Cores:224
  * host:6.8.0-147-generic
  * node:cl-worker36
  * disk:752314
  * datadisk:949
  * volume_size:49G
  * volume_used:949M
  * cpu_list:0-223
  * requests_cpu:16
  * requests_memory:64Gi
  * limits_cpu:16
  * limits_memory:64Gi
  * resources_total: 16.0 CPU, 64.0 GiB RAM requested in 1 pods
    * sut: 1 x, 16.0 CPU, 64.0 GiB RAM
  * load_durability: relaxed
  * eval_parameters
    * code:1798622520
* starrockss3-1-2-1-1-1 uses docker image starrocks/allin1-ubuntu:4.1.8
  * RAM:2164173156352
  * CPU:INTEL(R) XEON(R) PLATINUM 8570
  * Cores:224
  * host:6.8.0-147-generic
  * node:cl-worker36
  * disk:752818
  * datadisk:45
  * volume_size:49G
  * volume_used:46M
  * cpu_list:0-223
  * requests_cpu:16
  * requests_memory:64Gi
  * limits_cpu:16
  * limits_memory:64Gi
  * resources_total: 16.0 CPU, 64.0 GiB RAM requested in 1 pods
    * sut: 1 x, 16.0 CPU, 64.0 GiB RAM
  * load_durability: relaxed
  * eval_parameters
    * code:1798622520

### Object Storage
* StarRocksS3-1-1
  * store: ceph
  * source: claim
  * endpoint: rook-ceph-rgw-object-store.rook-ceph.svc:80
  * region: us-east-1
  * path_style: True
  * bucket: bexhoma-172e5409-440e-4a17-ad43-8e299def4a11
  * prefix: data
  * pair: 5f56a4827b6a452c
  * reused: False
  * after loading: 197 objects, 948000662 bytes
* StarRocksS3-1-2
  * store: ceph
  * source: claim
  * endpoint: rook-ceph-rgw-object-store.rook-ceph.svc:80
  * region: us-east-1
  * path_style: True
  * bucket: bexhoma-172e5409-440e-4a17-ad43-8e299def4a11
  * prefix: data
  * pair: 5f56a4827b6a452c
  * reused: True
  * after loading: 199 objects, 948088513 bytes

### Inherited Loading
* loading skipped, loading times copied from an earlier repetition: StarRocks-1-2, StarRocksS3-1-2

### Data Parameters of Reused Volumes
* StarRocks-1: DDL values of the volume: table_type=duplicate, sort_orders=key, sort_lineitem=key, partition_orders=none, partition_lineitem=none, buckets=auto, compression=lz4, replication_num=default, colocate_orders=off, colocate_part=off, bloom_lineitem=off, bloom_orders=off, bloom_partsupp=off
* StarRocks-1: loading values of the volume: script=Schema, indexing=Checks
* StarRocksS3-1: DDL values of the volume: table_type=duplicate, sort_orders=key, sort_lineitem=key, partition_orders=none, partition_lineitem=none, buckets=auto, compression=lz4, replication_num=default, colocate_orders=off, colocate_part=off, bloom_lineitem=off, bloom_orders=off, bloom_partsupp=off
* StarRocksS3-1: loading values of the volume: script=Schema, indexing=Checks

### Ingestion
* StarRocks-1: 50 of 50 units ok
* StarRocksS3-1: 50 of 50 units ok

### SUT Container Restarts
* bexhoma-sut-starrocks-1-1798622520-7bbd98bbd5-vbq86: 0
* bexhoma-sut-starrocks-1-1798622520-df897ccbc-87zmq: 0
* bexhoma-sut-starrockss3-1-1798622520-84bf75df79-jrbp4: 0
* bexhoma-sut-starrockss3-1-1798622520-794d9fbb87-p65s9: 0

### Workflow

#### Actual

* DBMS StarRocks-1 - Experiment 1 Client 1: tpch (1 pods)
* DBMS StarRocks-1 - Experiment 2 Client 1: tpch (1 pods)
* DBMS StarRocksS3-1 - Experiment 1 Client 1: tpch (1 pods)
* DBMS StarRocksS3-1 - Experiment 2 Client 1: tpch (1 pods)

#### Planned

* DBMS StarRocks-1 - Experiment 1 Client 1: tpch (1 pods)
* DBMS StarRocks-1 - Experiment 2 Client 1: tpch (1 pods)
* DBMS StarRocksS3-1 - Experiment 1 Client 1: tpch (1 pods)
* DBMS StarRocksS3-1 - Experiment 2 Client 1: tpch (1 pods)

### Loading

#### Per Run

| DBMS            |   experiment_run |   SF |   time_load |   time_preload |   time_generate |   time_ingest |   time_postload |   loading_pods |   threads | tenant_id   | type_tenants   |   num_tenants | vol_tenants   |   Throughput [SF/h] | loading_inherited   |
|:----------------|-----------------:|-----:|------------:|---------------:|----------------:|--------------:|----------------:|---------------:|----------:|:------------|:---------------|--------------:|:--------------|--------------------:|:--------------------|
| StarRocks-1-1   |                1 |    3 |       51.00 |          12.00 |           17.00 |         13.00 |            9.00 |              8 |         0 |             | None           |             0 | False         |              211.76 | False               |
| StarRocks-1-2   |                2 |    3 |       51.00 |          12.00 |           17.00 |         13.00 |            9.00 |              8 |         0 |             | None           |             0 | False         |              211.76 | True                |
| StarRocksS3-1-1 |                1 |    3 |       64.00 |          14.00 |           23.00 |         17.00 |           10.00 |              8 |         0 |             | None           |             0 | False         |              168.75 | False               |
| StarRocksS3-1-2 |                2 |    3 |       64.00 |          14.00 |           23.00 |         17.00 |           10.00 |              8 |         0 |             | None           |             0 | False         |              168.75 | True                |

### Benchmarking

#### Phase Factors

| phase             | configuration   |   experiment_run | sut_parameters_BEXHOMA_WORKER_NAME   | sut_parameters_BEXHOMA_WORKER_SERVICE   | sut_storage_storageConfiguration   | sut_parameters_BEXHOMA_S3_ENDPOINT                 | sut_parameters_BEXHOMA_S3_REGION   | sut_parameters_BEXHOMA_S3_PATH_STYLE   | sut_parameters_BEXHOMA_S3_TLS_VERIFY   |
|:------------------|:----------------|-----------------:|:-------------------------------------|:----------------------------------------|:-----------------------------------|:---------------------------------------------------|:-----------------------------------|:---------------------------------------|:---------------------------------------|
| starrocks-1-1-1   | StarRocks-1     |                1 | bx-w-sr-nvme-tpch-3                  | bx-w-sr-nvme-tpch-3                     | starrocks                          | nan                                                | nan                                | nan                                    | nan                                    |
| starrocks-1-2-1   | StarRocks-1     |                2 | bx-w-sr-nvme-tpch-3                  | bx-w-sr-nvme-tpch-3                     | starrocks                          | nan                                                | nan                                | nan                                    | nan                                    |
| starrockss3-1-1-1 | StarRocksS3-1   |                1 | bx-w-sr3-nvme-ceph-tpch-3            | bx-w-sr3-nvme-ceph-tpch-3               | starrockss3                        | http://rook-ceph-rgw-object-store.rook-ceph.svc:80 | us-east-1                          | true                                   | true                                   |
| starrockss3-1-2-1 | StarRocksS3-1   |                2 | bx-w-sr3-nvme-ceph-tpch-3            | bx-w-sr3-nvme-ceph-tpch-3               | starrockss3                        | http://rook-ceph-rgw-object-store.rook-ceph.svc:80 | us-east-1                          | true                                   | true                                   |

One row per phase, with only the setup that differs between phases; everything else is the same for all phases. Columns are named as in the connection parameters: `pods` is the number of benchmarker pods of the phase, `host_requests_*`/`host_limits_*` are the SUT's resources, `arg_*` its DBMS arguments.

#### Per Connection

| connection            | phase             | job                 |   experiment_run |   client |   benchmark_run |   child |   SF |   num_of_queries |   num_of_executions |   time [s] |   Geo Times [s] |   Power@Size [~Q/h] |   Throughput@Size |   tenant_id |
|:----------------------|:------------------|:--------------------|-----------------:|---------:|----------------:|--------:|-----:|-----------------:|--------------------:|-----------:|----------------:|--------------------:|------------------:|------------:|
| starrocks-1-1-1-1-1   | starrocks-1-1-1   | starrocks-1-1-1-1   |                1 |        1 |               1 |       1 | 3.00 |               22 |                  44 |         12 |            0.10 |           124928.77 |          39600.00 |          -1 |
| starrocks-1-2-1-1-1   | starrocks-1-2-1   | starrocks-1-2-1-1   |                2 |        1 |               1 |       1 | 3.00 |               22 |                  44 |         10 |            0.09 |           142655.99 |          47520.00 |          -1 |
| starrockss3-1-1-1-1-1 | starrockss3-1-1-1 | starrockss3-1-1-1-1 |                1 |        1 |               1 |       1 | 3.00 |               22 |                  44 |         13 |            0.11 |           115579.27 |          36553.85 |          -1 |
| starrockss3-1-2-1-1-1 | starrockss3-1-2-1 | starrockss3-1-2-1-1 |                2 |        1 |               1 |       1 | 3.00 |               22 |                  44 |         20 |            0.17 |            70255.27 |          23760.00 |          -1 |

#### Per Phase

| DBMS              | phase             |   experiment_run |   client |   benchmark_run |   pod_count |   SF |   num_of_queries |   num_of_executions |   time [s] |   Geo Times [s] |   Power@Size [~Q/h] |   Throughput@Size |   tenant_id |
|:------------------|:------------------|-----------------:|---------:|----------------:|------------:|-----:|-----------------:|--------------------:|-----------:|----------------:|--------------------:|------------------:|------------:|
| starrocks-1-1-1   | starrocks-1-1-1   |                1 |        1 |               1 |           1 | 3.00 |               22 |                  44 |         12 |            0.10 |           124928.77 |          39600.00 |          -1 |
| starrocks-1-2-1   | starrocks-1-2-1   |                2 |        1 |               1 |           1 | 3.00 |               22 |                  44 |         10 |            0.09 |           142655.99 |          47520.00 |          -1 |
| starrockss3-1-1-1 | starrockss3-1-1-1 |                1 |        1 |               1 |           1 | 3.00 |               22 |                  44 |         13 |            0.11 |           115579.27 |          36553.85 |          -1 |
| starrockss3-1-2-1 | starrockss3-1-2-1 |                2 |        1 |               1 |           1 | 3.00 |               22 |                  44 |         20 |            0.17 |            70255.27 |          23760.00 |          -1 |

#### Query Completion per Phase

| phase             |   pods | Pricing Summary Report (TPC-H Q1)   | Minimum Cost Supplier Query (TPC-H Q2)   | Shipping Priority (TPC-H Q3)   | Order Priority Checking Query (TPC-H Q4)   | Local Supplier Volume (TPC-H Q5)   | Forecasting Revenue Change (TPC-H Q6)   | Volume Shipping Query (TPC-H Q7)   | National Market Share (TPC-H Q8)   | Product Type Profit Measure (TPC-H Q9)   | Returned Item Reporting Query (TPC-H Q10)   | Important Stock Identification (TPC-H Q11)   | Shipping Modes and Order Priority (TPC-H Q12)   | Customer Distribution (TPC-H Q13)   | Promotion Effect Query (TPC-H Q14)   | Top Supplier Query (TPC-H Q15)   | Parts/Supplier Relationship (TPC-H Q16)   | Small-Quantity-Order Revenue (TPC-H Q17)   | Large Volume Customer (TPC-H Q18)   | Discounted Revenue (TPC-H Q19)   | Potential Part Promotion (TPC-H Q20)   | Suppliers Who Kept Orders Waiting Query (TPC-H Q21)   | Global Sales Opportunity Query (TPC-H Q22)   | complete   |
|:------------------|-------:|:------------------------------------|:-----------------------------------------|:-------------------------------|:-------------------------------------------|:-----------------------------------|:----------------------------------------|:-----------------------------------|:-----------------------------------|:-----------------------------------------|:--------------------------------------------|:---------------------------------------------|:------------------------------------------------|:------------------------------------|:-------------------------------------|:---------------------------------|:------------------------------------------|:-------------------------------------------|:------------------------------------|:---------------------------------|:---------------------------------------|:------------------------------------------------------|:---------------------------------------------|:-----------|
| starrocks-1-1-1   |      1 | 1/1                                 | 1/1                                      | 1/1                            | 1/1                                        | 1/1                                | 1/1                                     | 1/1                                | 1/1                                | 1/1                                      | 1/1                                         | 1/1                                          | 1/1                                             | 1/1                                 | 1/1                                  | 1/1                              | 1/1                                       | 1/1                                        | 1/1                                 | 1/1                              | 1/1                                    | 1/1                                                   | 1/1                                          | yes        |
| starrocks-1-2-1   |      1 | 1/1                                 | 1/1                                      | 1/1                            | 1/1                                        | 1/1                                | 1/1                                     | 1/1                                | 1/1                                | 1/1                                      | 1/1                                         | 1/1                                          | 1/1                                             | 1/1                                 | 1/1                                  | 1/1                              | 1/1                                       | 1/1                                        | 1/1                                 | 1/1                              | 1/1                                    | 1/1                                                   | 1/1                                          | yes        |
| starrockss3-1-1-1 |      1 | 1/1                                 | 1/1                                      | 1/1                            | 1/1                                        | 1/1                                | 1/1                                     | 1/1                                | 1/1                                | 1/1                                      | 1/1                                         | 1/1                                          | 1/1                                             | 1/1                                 | 1/1                                  | 1/1                              | 1/1                                       | 1/1                                        | 1/1                                 | 1/1                              | 1/1                                    | 1/1                                                   | 1/1                                          | yes        |
| starrockss3-1-2-1 |      1 | 1/1                                 | 1/1                                      | 1/1                            | 1/1                                        | 1/1                                | 1/1                                     | 1/1                                | 1/1                                | 1/1                                      | 1/1                                         | 1/1                                          | 1/1                                             | 1/1                                 | 1/1                                  | 1/1                              | 1/1                                       | 1/1                                        | 1/1                                 | 1/1                              | 1/1                                    | 1/1                                                   | 1/1                                          | yes        |

Pods that completed each query, out of the pods the phase ran (`completed/pods`). Counted per phase, so a failure in one phase does not change another phase's row. `complete` = every pod completed every active query.

### Latency of Timer Execution [ms]
| Queries                                             |   starrocks-1-1-1-1-1 |   starrocks-1-2-1-1-1 |   starrockss3-1-1-1-1-1 |   starrockss3-1-2-1-1-1 |
|:----------------------------------------------------|----------------------:|----------------------:|------------------------:|------------------------:|
| Pricing Summary Report (TPC-H Q1)                   |                187.83 |                194.08 |                  285.94 |                 1369.05 |
| Minimum Cost Supplier Query (TPC-H Q2)              |                107.84 |                 94.26 |                  131.91 |                  803.49 |
| Shipping Priority (TPC-H Q3)                        |                 88.38 |                 73.75 |                  101.09 |                  882.22 |
| Order Priority Checking Query (TPC-H Q4)            |                 62.86 |                 46.39 |                   64.39 |                  383.24 |
| Local Supplier Volume (TPC-H Q5)                    |                 95.85 |                 95.04 |                   98.39 |                  176.28 |
| Forecasting Revenue Change (TPC-H Q6)               |                 41.45 |                 34.24 |                   38.00 |                   64.60 |
| Volume Shipping Query (TPC-H Q7)                    |                 97.95 |                 88.33 |                   78.22 |                  163.18 |
| National Market Share (TPC-H Q8)                    |                 98.16 |                 99.17 |                   85.36 |                  170.26 |
| Product Type Profit Measure (TPC-H Q9)              |                157.78 |                152.55 |                  133.94 |                  230.97 |
| Returned Item Reporting Query (TPC-H Q10)           |                119.76 |                 73.54 |                  106.13 |                  104.98 |
| Important Stock Identification (TPC-H Q11)          |                 77.79 |                 55.50 |                   70.11 |                   76.49 |
| Shipping Modes and Order Priority (TPC-H Q12)       |                 62.63 |                 48.33 |                   53.74 |                  237.19 |
| Customer Distribution (TPC-H Q13)                   |                 90.62 |                 84.92 |                   88.09 |                   88.86 |
| Promotion Effect Query (TPC-H Q14)                  |                 70.65 |                 50.84 |                   70.65 |                   65.12 |
| Top Supplier Query (TPC-H Q15)                      |                 75.60 |                 84.69 |                   64.19 |                   69.53 |
| Parts/Supplier Relationship (TPC-H Q16)             |                152.16 |                142.41 |                  114.39 |                  118.12 |
| Small-Quantity-Order Revenue (TPC-H Q17)            |                 49.86 |                 45.63 |                   60.09 |                   54.89 |
| Large Volume Customer (TPC-H Q18)                   |                108.70 |                117.13 |                  136.29 |                  130.30 |
| Discounted Revenue (TPC-H Q19)                      |                 46.02 |                 50.62 |                   57.92 |                   55.07 |
| Potential Part Promotion (TPC-H Q20)                |                 79.14 |                 54.94 |                  129.68 |                  112.90 |
| Suppliers Who Kept Orders Waiting Query (TPC-H Q21) |                134.20 |                115.56 |                  336.88 |                  142.31 |
| Global Sales Opportunity Query (TPC-H Q22)          |                 52.62 |                 45.65 |                   72.35 |                   82.45 |

### Errors (failed queries)

No errors

### Warnings (result mismatch)

No warnings

### Monitoring

### Loading phase: SUT deployment

| DBMS                |   CPU [CPUs] |   Max CPU |   Max RAM [Gb] |   Max RAM Cached [Gb] |
|:--------------------|-------------:|----------:|---------------:|----------------------:|
| starrocks-1-1-1-1   |        88.21 |      2.34 |           1.65 |                  3.95 |
| starrockss3-1-1-1-1 |        72.74 |      1.36 |           1.82 |                  3.27 |

### Benchmarking phase: SUT deployment

| DBMS                | CPU [CPUs]   |   Max CPU |   Max RAM [Gb] |   Max RAM Cached [Gb] |
|:--------------------|:-------------|----------:|---------------:|----------------------:|
| starrocks-1-1-1-1   | n/a          |      0.14 |           1.67 |                  3.97 |
| starrocks-1-2-1-1   | n/a          |      0.16 |           1.34 |                  2.73 |
| starrockss3-1-1-1-1 | n/a          |      0.16 |           1.87 |                  3.32 |
| starrockss3-1-2-1-1 | n/a          |      1.02 |           3.68 |                  5.21 |

### Object Storage I/O: Loading phase: SUT deployment

| DBMS                |   Network Rx [MiB] |   Network Tx [MiB] |   Filesystem Read [MiB] |   Filesystem Write [MiB] |   Read from the Local Cache of S3 [MiB] |   S3 Read [MiB] |   S3 Write [MiB] |   S3 Read Requests [count] |   S3 Objects Written [count] |
|:--------------------|-------------------:|-------------------:|------------------------:|-------------------------:|----------------------------------------:|----------------:|-----------------:|---------------------------:|-----------------------------:|
| starrockss3-1-1-1-1 |            3175.46 |             912.67 |                    0.00 |                   393.77 |                                    0.00 |            0.00 |           904.05 |                       0.00 |                       169.00 |

### Object Storage I/O: Benchmarking phase: SUT deployment

| DBMS                | Network Rx [MiB]   | Network Tx [MiB]   | Filesystem Read [MiB]   | Filesystem Write [MiB]   |   Read from the Local Cache of S3 [MiB] |   S3 Read [MiB] |   S3 Write [MiB] |   S3 Read Requests [count] |   S3 Objects Written [count] |
|:--------------------|:-------------------|:-------------------|:------------------------|:-------------------------|----------------------------------------:|----------------:|-----------------:|---------------------------:|-----------------------------:|
| starrockss3-1-1-1-1 | n/a                | n/a                | n/a                     | n/a                      |                                    0.00 |            0.00 |             0.00 |                       0.00 |                         0.00 |
| starrockss3-1-2-1-1 | n/a                | n/a                | n/a                     | n/a                      |                                  376.27 |          975.64 |             0.00 |                    1090.00 |                         0.00 |

### Application Metrics

#### Loading phase: SUT deployment

| DBMS                |   Queries [queries/s] |   Failed Queries [count] |   Query Latency, 99th Percentile [ms] |   Rows Read [rows/s] |   Data Read [MiB/s] |
|:--------------------|----------------------:|-------------------------:|--------------------------------------:|---------------------:|--------------------:|
| starrocks-1-1-1-1   |                  0.01 |                     0.00 |                                166.00 |                 0.00 |                0.00 |
| starrockss3-1-1-1-1 |                  0.01 |                     0.00 |                                148.00 |                 0.00 |                0.00 |

#### Benchmarking phase: SUT deployment

| DBMS                |   Queries [queries/s] |   Failed Queries [count] |   Query Latency, 99th Percentile [ms] |   Rows Read [rows/s] |   Data Read [MiB/s] |
|:--------------------|----------------------:|-------------------------:|--------------------------------------:|---------------------:|--------------------:|
| starrocks-1-1-1-1   |                  0.02 |                     0.00 |                                 66.00 |           1831338.64 |               40.49 |
| starrocks-1-2-1-1   |                  0.00 |                     0.00 |                                102.00 |                 0.83 |                0.00 |
| starrockss3-1-1-1-1 |                  0.02 |                     0.00 |                                 67.00 |                 0.07 |                0.00 |
| starrockss3-1-2-1-1 |                  0.12 |                     0.00 |                               2496.00 |           1506432.76 |               25.58 |

### Tests
* TEST passed: Loading measured in this experiment
* TEST passed: Data parameters as requested
* TEST passed: Init scripts without errors
* TEST passed: Loader pods without errors
* TEST passed: Loading completed without failures
* TEST passed: No SUT container restarts
* TEST skipped: SUT data survived container restarts (no restarts)
* TEST passed: SUT pods not replaced
* TEST passed: Host information complete
* TEST passed: Loading phase: SUT deployment contains no 0 or NaN in CPU [CPUs]
* TEST skipped: Benchmarking phase: SUT deployment contains 0 or NaN in CPU [CPUs] (phase shorter than monitoring scrape interval)
* TEST passed: Monitoring returned data
* TEST passed: All expected metrics present (255 metric files)
* TEST passed: No monitoring metrics missing
* TEST passed: Geo Times [s] contains no 0 or NaN
* TEST passed: Power@Size [~Q/h] contains no 0 or NaN
* TEST passed: Throughput@Size contains no 0 or NaN
* TEST passed: No SQL errors
* TEST passed: No SQL warnings
* TEST passed: No reconnects of the benchmarker
* TEST passed: All active queries counted in the totals
* TEST skipped: EXPLAIN captured for every active query (-se/--store-explain not used)
* TEST passed: Workflow as planned
* TEST passed: Results of all benchmarker pods
* TEST passed: Benchmarker pods without errors

Test successful!
```

</details>

### Cold and Hot Runs

The cache is empty whenever the server starts, and StarRocks fills it while loading.
So the first repetition of an experiment, which loads the data, already finds its tables in the cache as far as they fit.
A cold run needs a restart of the SUT: with `-nc 2` and `-rst`, the second repetition starts on the same volume and bucket with an empty cache.
Within a repetition, a query is hot when it is repeated (`-xqr 2`) or runs in a later round.
This applies to the cache on local storage only: like `StarRocks`, the backend has a page cache in memory, which also helps a repeated query.

### Cache Size

The cache takes up to 10 GiB on the volume, which must be large enough for it (`-rss`).
`--set` changes the size (one experiment per value).
With `0`, queries bypass the cache and read from the bucket (`skip_local_disk_cache`); the page cache in memory stays:

```bash
bexhoma tpch \
  -dbms StarRocksS3 \
  -sf 3 \
  -xqr 2 \
  -nc 1 \
  -ne 1 \
  -nlp 8 \
  --set 'deployment[bexhoma-deployment-starrocks-s3].container[dbms].env.BEXHOMA_S3_CACHE_SIZE=0' \
  -xdt \
  -m \
  -ma \
  -ms $BEXHOMA_MS \
  -mse 1 \
  -lc 16 \
  -lr 64Gi \
  -rc 16 \
  -rr 64Gi \
  -rsr \
  -rss 50Gi \
  -rst $BEXHOMA_STORAGE_CLASS \
  -rnn $BEXHOMA_NODE_SUT -rnl $BEXHOMA_NODE_LOAD -rnb $BEXHOMA_NODE_BENCHMARK \
  -ks no \
  run &>$LOG_DIR/docs_tpch_starrocks_s3_nocache.log
```

<details>
<summary>Show <a href="https://github.com/Beuth-Erdelt/Benchmark-Experiment-Host-Manager/blob/master/logs_tests/docs_tpch_starrocks_s3_nocache_summary.md" target="_blank" rel="noopener">docs_tpch_starrocks_s3_nocache.log</a></summary>

```markdown
## Show Summary

### Workload
TPC-H Queries SF=3
* Type: tpch
* Duration: 688s 
* Code: 1798624821
* This includes the reading queries of TPC-H.
* This experiment compares run time and resource consumption of TPC-H queries in different DBMS.
  * TPC-H (SF=3) data is loaded and benchmark is executed.
  * Query ordering is Q1 - Q22.
  * All instances use the same query parameters.
  * Timeout per query is 1800.
  * Data transfer volume per query is also measured.
  * Load durability is relaxed (-xld; restored after the load).
  * Experiment uses bexhoma version 0.15.0.
  * System metrics are monitored by a cluster-wide installation for the SUT.
  * Application metrics are monitored by sidecar containers.
  * Experiment is limited to DBMS ['StarRocksS3'].
  * Import is handled by 8 processes (pods).
  * Loading is fixed to cl-worker38.
  * Benchmarking is fixed to cl-worker38.
  * SUT is fixed to cl-worker36.
  * Each query is repeated 2 times.
  * Database is persisted to disk of type nvme and size 50Gi. Persistent storage is removed at experiment start.
  * Loading is tested with [1] threads, split into [8] pods.
  * Benchmarking is tested with [1] threads, split into [1] pods.
  * Benchmarking is run as [1] times the number of benchmarking pods.
  * Experiment is run once.
  * Maximum DBMS per experiment is 1.
  * Experiment is stopped and removed from the cluster at the first failed test (-ff).
  * Loading of a configuration is aborted when its SUT and loading pods stay idle (below 0.05 CPUs) for 15 minutes.
  * Deployment parameter overrides: [({'kind': 'deployment', 'workload': 'bexhoma-deployment-starrocks-s3', 'config': '', 'container': 'dbms', 'param': 'env.BEXHOMA_S3_CACHE_SIZE', 'target': 'container'}, '0')].
  * SUT requests 16 CPU and 64Gi RAM. CPU limit is 16. RAM limit is 64Gi.
  * Object store is ceph.

### Connections
* starrockss3-1-1-1-1-1 uses docker image starrocks/allin1-ubuntu:4.1.8
  * RAM:2164173156352
  * CPU:INTEL(R) XEON(R) PLATINUM 8570
  * Cores:224
  * host:6.8.0-147-generic
  * node:cl-worker36
  * disk:752363
  * datadisk:949
  * volume_size:49G
  * volume_used:949M
  * cpu_list:0-223
  * requests_cpu:16
  * requests_memory:64Gi
  * limits_cpu:16
  * limits_memory:64Gi
  * resources_total: 16.0 CPU, 64.0 GiB RAM requested in 1 pods
    * sut: 1 x, 16.0 CPU, 64.0 GiB RAM
  * load_durability: relaxed
  * eval_parameters
    * code:1798624821

### Object Storage
* StarRocksS3-1-1
  * store: ceph
  * source: claim
  * endpoint: rook-ceph-rgw-object-store.rook-ceph.svc:80
  * region: us-east-1
  * path_style: True
  * bucket: bexhoma-f6e8d5c3-1cd4-4d39-a298-25782962b513
  * prefix: data
  * pair: 0675cf6940fc4647
  * reused: False
  * after loading: 202 objects, 948025111 bytes

### Ingestion
* StarRocksS3-1: 50 of 50 units ok

### SUT Container Restarts
* bexhoma-sut-starrockss3-1-1798624821-6d4b96767d-dx46j: 0

### Workflow

#### Actual

* DBMS StarRocksS3-1 - Experiment 1 Client 1: tpch (1 pods)

#### Planned

* DBMS StarRocksS3-1 - Experiment 1 Client 1: tpch (1 pods)

### Loading

#### Per Run

| DBMS            |   experiment_run |   SF |   time_load |   time_preload |   time_generate |   time_ingest |   time_postload |   loading_pods |   threads | tenant_id   | type_tenants   |   num_tenants | vol_tenants   |   Throughput [SF/h] | loading_inherited   |
|:----------------|-----------------:|-----:|------------:|---------------:|----------------:|--------------:|----------------:|---------------:|----------:|:------------|:---------------|--------------:|:--------------|--------------------:|:--------------------|
| StarRocksS3-1-1 |                1 |    3 |       65.00 |          11.00 |           16.00 |         22.00 |           16.00 |              8 |         0 |             | None           |             0 | False         |              166.15 | False               |

### Benchmarking

#### Phase Factors

| phase             | configuration   |
|:------------------|:----------------|
| starrockss3-1-1-1 | StarRocksS3-1   |

One row per phase, with only the setup that differs between phases; everything else is the same for all phases. Columns are named as in the connection parameters: `pods` is the number of benchmarker pods of the phase, `host_requests_*`/`host_limits_*` are the SUT's resources, `arg_*` its DBMS arguments.

#### Per Connection

| connection            | phase             | job                 |   experiment_run |   client |   benchmark_run |   child |   SF |   num_of_queries |   num_of_executions |   time [s] |   Geo Times [s] |   Power@Size [~Q/h] |   Throughput@Size |   tenant_id |
|:----------------------|:------------------|:--------------------|-----------------:|---------:|----------------:|--------:|-----:|-----------------:|--------------------:|-----------:|----------------:|--------------------:|------------------:|------------:|
| starrockss3-1-1-1-1-1 | starrockss3-1-1-1 | starrockss3-1-1-1-1 |                1 |        1 |               1 |       1 | 3.00 |               22 |                  44 |         56 |            0.80 |            13956.64 |           8485.71 |          -1 |

#### Per Phase

| DBMS              | phase             |   experiment_run |   client |   benchmark_run |   pod_count |   SF |   num_of_queries |   num_of_executions |   time [s] |   Geo Times [s] |   Power@Size [~Q/h] |   Throughput@Size |   tenant_id |
|:------------------|:------------------|-----------------:|---------:|----------------:|------------:|-----:|-----------------:|--------------------:|-----------:|----------------:|--------------------:|------------------:|------------:|
| starrockss3-1-1-1 | starrockss3-1-1-1 |                1 |        1 |               1 |           1 | 3.00 |               22 |                  44 |         56 |            0.80 |            13956.64 |           8485.71 |          -1 |

#### Query Completion per Phase

| phase             |   pods | Pricing Summary Report (TPC-H Q1)   | Minimum Cost Supplier Query (TPC-H Q2)   | Shipping Priority (TPC-H Q3)   | Order Priority Checking Query (TPC-H Q4)   | Local Supplier Volume (TPC-H Q5)   | Forecasting Revenue Change (TPC-H Q6)   | Volume Shipping Query (TPC-H Q7)   | National Market Share (TPC-H Q8)   | Product Type Profit Measure (TPC-H Q9)   | Returned Item Reporting Query (TPC-H Q10)   | Important Stock Identification (TPC-H Q11)   | Shipping Modes and Order Priority (TPC-H Q12)   | Customer Distribution (TPC-H Q13)   | Promotion Effect Query (TPC-H Q14)   | Top Supplier Query (TPC-H Q15)   | Parts/Supplier Relationship (TPC-H Q16)   | Small-Quantity-Order Revenue (TPC-H Q17)   | Large Volume Customer (TPC-H Q18)   | Discounted Revenue (TPC-H Q19)   | Potential Part Promotion (TPC-H Q20)   | Suppliers Who Kept Orders Waiting Query (TPC-H Q21)   | Global Sales Opportunity Query (TPC-H Q22)   | complete   |
|:------------------|-------:|:------------------------------------|:-----------------------------------------|:-------------------------------|:-------------------------------------------|:-----------------------------------|:----------------------------------------|:-----------------------------------|:-----------------------------------|:-----------------------------------------|:--------------------------------------------|:---------------------------------------------|:------------------------------------------------|:------------------------------------|:-------------------------------------|:---------------------------------|:------------------------------------------|:-------------------------------------------|:------------------------------------|:---------------------------------|:---------------------------------------|:------------------------------------------------------|:---------------------------------------------|:-----------|
| starrockss3-1-1-1 |      1 | 1/1                                 | 1/1                                      | 1/1                            | 1/1                                        | 1/1                                | 1/1                                     | 1/1                                | 1/1                                | 1/1                                      | 1/1                                         | 1/1                                          | 1/1                                             | 1/1                                 | 1/1                                  | 1/1                              | 1/1                                       | 1/1                                        | 1/1                                 | 1/1                              | 1/1                                    | 1/1                                                   | 1/1                                          | yes        |

Pods that completed each query, out of the pods the phase ran (`completed/pods`). Counted per phase, so a failure in one phase does not change another phase's row. `complete` = every pod completed every active query.

### Latency of Timer Execution [ms]
| Queries                                             |   starrockss3-1-1-1-1-1 |
|:----------------------------------------------------|------------------------:|
| Pricing Summary Report (TPC-H Q1)                   |                 3952.99 |
| Minimum Cost Supplier Query (TPC-H Q2)              |                 2277.48 |
| Shipping Priority (TPC-H Q3)                        |                 3976.85 |
| Order Priority Checking Query (TPC-H Q4)            |                 2007.62 |
| Local Supplier Volume (TPC-H Q5)                    |                 1329.27 |
| Forecasting Revenue Change (TPC-H Q6)               |                  644.27 |
| Volume Shipping Query (TPC-H Q7)                    |                  619.64 |
| National Market Share (TPC-H Q8)                    |                  748.20 |
| Product Type Profit Measure (TPC-H Q9)              |                  472.77 |
| Returned Item Reporting Query (TPC-H Q10)           |                 1500.33 |
| Important Stock Identification (TPC-H Q11)          |                  958.48 |
| Shipping Modes and Order Priority (TPC-H Q12)       |                 1598.46 |
| Customer Distribution (TPC-H Q13)                   |                  769.34 |
| Promotion Effect Query (TPC-H Q14)                  |                  122.07 |
| Top Supplier Query (TPC-H Q15)                      |                  327.58 |
| Parts/Supplier Relationship (TPC-H Q16)             |                  619.34 |
| Small-Quantity-Order Revenue (TPC-H Q17)            |                  163.10 |
| Large Volume Customer (TPC-H Q18)                   |                  502.25 |
| Discounted Revenue (TPC-H Q19)                      |                  594.38 |
| Potential Part Promotion (TPC-H Q20)                |                  305.34 |
| Suppliers Who Kept Orders Waiting Query (TPC-H Q21) |                  598.21 |
| Global Sales Opportunity Query (TPC-H Q22)          |                  675.35 |

### Errors (failed queries)

No errors

### Warnings (result mismatch)

No warnings

### Monitoring

### Loading phase: SUT deployment

| DBMS                |   CPU [CPUs] |   Max CPU |   Max RAM [Gb] |   Max RAM Cached [Gb] |
|:--------------------|-------------:|----------:|---------------:|----------------------:|
| starrockss3-1-1-1-1 |        95.27 |      1.86 |           1.87 |                  3.46 |

### Benchmarking phase: SUT deployment

| DBMS                |   CPU [CPUs] |   Max CPU |   Max RAM [Gb] |   Max RAM Cached [Gb] |
|:--------------------|-------------:|----------:|---------------:|----------------------:|
| starrockss3-1-1-1-1 |        54.61 |      1.23 |           3.96 |                  5.66 |

### Object Storage I/O: Loading phase: SUT deployment

| DBMS                |   Network Rx [MiB] |   Network Tx [MiB] |   Filesystem Read [MiB] |   Filesystem Write [MiB] |   Read from the Local Cache of S3 [MiB] |   S3 Read [MiB] |   S3 Write [MiB] |   S3 Read Requests [count] |   S3 Objects Written [count] |
|:--------------------|-------------------:|-------------------:|------------------------:|-------------------------:|----------------------------------------:|----------------:|-----------------:|---------------------------:|-----------------------------:|
| starrockss3-1-1-1-1 |            3173.16 |             915.06 |                    0.00 |                   394.05 |                                    0.01 |            0.00 |           904.06 |                       1.00 |                       171.00 |

### Object Storage I/O: Benchmarking phase: SUT deployment

| DBMS                |   Network Rx [MiB] |   Network Tx [MiB] |   Filesystem Read [MiB] |   Filesystem Write [MiB] |   Read from the Local Cache of S3 [MiB] |   S3 Read [MiB] |   S3 Write [MiB] |   S3 Read Requests [count] |   S3 Objects Written [count] |
|:--------------------|-------------------:|-------------------:|------------------------:|-------------------------:|----------------------------------------:|----------------:|-----------------:|---------------------------:|-----------------------------:|
| starrockss3-1-1-1-1 |            8818.99 |              48.38 |                    0.00 |                     0.29 |                                   12.08 |         9556.54 |             0.05 |                   10890.00 |                         6.00 |

### Application Metrics

#### Loading phase: SUT deployment

| DBMS                |   Queries [queries/s] |   Failed Queries [count] |   Query Latency, 99th Percentile [ms] |   Rows Read [rows/s] |   Data Read [MiB/s] |
|:--------------------|----------------------:|-------------------------:|--------------------------------------:|---------------------:|--------------------:|
| starrockss3-1-1-1-1 |                  0.01 |                     0.00 |                                125.00 |                 0.00 |                0.00 |

#### Benchmarking phase: SUT deployment

| DBMS                |   Queries [queries/s] |   Failed Queries [count] |   Query Latency, 99th Percentile [ms] |   Rows Read [rows/s] |   Data Read [MiB/s] |
|:--------------------|----------------------:|-------------------------:|--------------------------------------:|---------------------:|--------------------:|
| starrockss3-1-1-1-1 |                  0.09 |                     0.00 |                               7633.00 |           1858673.65 |               32.31 |

### Tests
* TEST passed: Loading measured in this experiment
* TEST passed: Data parameters as requested
* TEST passed: Init scripts without errors
* TEST passed: Loader pods without errors
* TEST passed: Loading completed without failures
* TEST passed: No SUT container restarts
* TEST skipped: SUT data survived container restarts (no restarts)
* TEST passed: SUT pods not replaced
* TEST passed: Host information complete
* TEST passed: Loading phase: SUT deployment contains no 0 or NaN in CPU [CPUs]
* TEST passed: Benchmarking phase: SUT deployment contains no 0 or NaN in CPU [CPUs]
* TEST passed: Monitoring returned data
* TEST passed: All expected metrics present (96 metric files)
* TEST passed: No monitoring metrics missing
* TEST passed: Geo Times [s] contains no 0 or NaN
* TEST passed: Power@Size [~Q/h] contains no 0 or NaN
* TEST passed: Throughput@Size contains no 0 or NaN
* TEST passed: No SQL errors
* TEST passed: No SQL warnings
* TEST passed: No reconnects of the benchmarker
* TEST passed: All active queries counted in the totals
* TEST skipped: EXPLAIN captured for every active query (-se/--store-explain not used)
* TEST passed: Workflow as planned
* TEST passed: Results of all benchmarker pods
* TEST passed: Benchmarker pods without errors

Test successful!
```

</details>

### SSB and ClickBench

```bash
bexhoma ssb \
  -dbms StarRocksS3 \
  -sf 3 \
  -xqr 2 \
  -nc 1 \
  -ne 1 \
  -nlp 8 \
  -xdt \
  -m \
  -ma \
  -ms $BEXHOMA_MS \
  -lc 16 \
  -lr 64Gi \
  -rc 16 \
  -rr 64Gi \
  -rsr \
  -rss 50Gi \
  -rst $BEXHOMA_STORAGE_CLASS \
  -rnn $BEXHOMA_NODE_SUT -rnl $BEXHOMA_NODE_LOAD -rnb $BEXHOMA_NODE_BENCHMARK \
  -ks no \
  run &>$LOG_DIR/docs_ssb_starrocks_s3.log
```

<details>
<summary>Show <a href="https://github.com/Beuth-Erdelt/Benchmark-Experiment-Host-Manager/blob/master/logs_tests/docs_ssb_starrocks_s3_summary.md" target="_blank" rel="noopener">docs_ssb_starrocks_s3.log</a></summary>

```markdown
## Show Summary

### Workload
SSB Queries SF=3
* Type: ssb
* Duration: 1174s 
* Code: 1798622748
* This includes the 13 queries of the Star Schema Benchmark (O'Neil et al., revision 3, 2009) with the constants of the specification (Q2.3: brand 'MFGR#2239', as used by ClickHouse and Doris; the specification's text and SQL disagree there).
* This experiment compares run time and resource consumption of SSB queries in different DBMS.
  * Schema is the star schema (-xsv normal).
  * SSB (SF=3) data is loaded and benchmark is executed.
  * Queries use the constants of the specification (-xqv spec).
  * Query ordering is Q1.1 - Q4.3.
  * Timeout per query is 1800.
  * Data transfer volume per query is also measured.
  * Load durability is relaxed (-xld; restored after the load).
  * Experiment uses bexhoma version 0.15.0.
  * System metrics are monitored by a cluster-wide installation for the SUT.
  * Application metrics are monitored by sidecar containers.
  * Experiment is limited to DBMS ['StarRocks', 'StarRocksS3'].
  * Import is handled by 8 processes (pods).
  * Loading is fixed to cl-worker38.
  * Benchmarking is fixed to cl-worker38.
  * SUT is fixed to cl-worker36.
  * Each query is repeated 2 times.
  * Database is persisted to disk of type nvme and size 50Gi. Persistent storage is removed at experiment start.
  * Loading is tested with [1] threads, split into [8] pods.
  * Benchmarking is tested with [1] threads, split into [1] pods.
  * Benchmarking is run as [1] times the number of benchmarking pods.
  * Experiment is run once.
  * Maximum DBMS per experiment is 1.
  * Experiment is stopped and removed from the cluster at the first failed test (-ff).
  * Loading of a configuration is aborted when its SUT and loading pods stay idle (below 0.05 CPUs) for 15 minutes.
  * SUT requests 16 CPU and 64Gi RAM. CPU limit is 16. RAM limit is 64Gi.
  * Object store is ceph.

### Connections
* starrocks-1-1-1-1-1 uses docker image starrocks/allin1-ubuntu:4.1.8
  * RAM:2164173156352
  * CPU:INTEL(R) XEON(R) PLATINUM 8570
  * Cores:224
  * host:6.8.0-147-generic
  * node:cl-worker36
  * disk:751800
  * datadisk:1946
  * volume_size:49G
  * volume_used:2.0G
  * cpu_list:0-223
  * requests_cpu:16
  * requests_memory:64Gi
  * limits_cpu:16
  * limits_memory:64Gi
  * resources_total: 16.0 CPU, 64.0 GiB RAM requested in 1 pods
    * sut: 1 x, 16.0 CPU, 64.0 GiB RAM
  * load_durability: relaxed
  * eval_parameters
    * code:1798622748
* starrockss3-1-1-1-1-1 uses docker image starrocks/allin1-ubuntu:4.1.8
  * RAM:2164173156352
  * CPU:INTEL(R) XEON(R) PLATINUM 8570
  * Cores:224
  * host:6.8.0-147-generic
  * node:cl-worker36
  * disk:752317
  * datadisk:467
  * volume_size:49G
  * volume_used:468M
  * cpu_list:0-223
  * requests_cpu:16
  * requests_memory:64Gi
  * limits_cpu:16
  * limits_memory:64Gi
  * resources_total: 16.0 CPU, 64.0 GiB RAM requested in 1 pods
    * sut: 1 x, 16.0 CPU, 64.0 GiB RAM
  * load_durability: relaxed
  * eval_parameters
    * code:1798622748

### Object Storage
* StarRocksS3-1-1
  * store: ceph
  * source: claim
  * endpoint: rook-ceph-rgw-object-store.rook-ceph.svc:80
  * region: us-east-1
  * path_style: True
  * bucket: bexhoma-9f5fb4a7-d815-430c-a527-d5fc36dc79d9
  * prefix: data
  * pair: cedc7c97adf34d6b
  * reused: False
  * after loading: 83 objects, 443309919 bytes

### Ingestion
* StarRocks-1: 12 of 12 units ok
* StarRocksS3-1: 12 of 12 units ok

### SUT Container Restarts
* bexhoma-sut-starrocks-1-1798622748-67df45685b-qzr47: 0
* bexhoma-sut-starrockss3-1-1798622748-5b464f9b96-r7nss: 0

### Workflow

#### Actual

* DBMS StarRocks-1 - Experiment 1 Client 1: ssb (1 pods)
* DBMS StarRocksS3-1 - Experiment 1 Client 1: ssb (1 pods)

#### Planned

* DBMS StarRocks-1 - Experiment 1 Client 1: ssb (1 pods)
* DBMS StarRocksS3-1 - Experiment 1 Client 1: ssb (1 pods)

### Loading

#### Per Run

| DBMS            |   experiment_run |   SF |   time_load |   time_preload |   time_generate |   time_ingest |   time_postload |   loading_pods |   threads | tenant_id   | type_tenants   |   num_tenants | vol_tenants   |   Throughput [SF/h] | loading_inherited   |
|:----------------|-----------------:|-----:|------------:|---------------:|----------------:|--------------:|----------------:|---------------:|----------:|:------------|:---------------|--------------:|:--------------|--------------------:|:--------------------|
| StarRocks-1-1   |                1 |    3 |       48.00 |           9.00 |            6.00 |          7.00 |           26.00 |              8 |         0 |             | None           |             0 | False         |              225.00 | False               |
| StarRocksS3-1-1 |                1 |    3 |       58.00 |          12.00 |           18.00 |         10.00 |           18.00 |              8 |         0 |             | None           |             0 | False         |              186.21 | False               |

### Benchmarking

#### Phase Factors

| phase             | configuration   | sut_parameters_BEXHOMA_WORKER_NAME   | sut_parameters_BEXHOMA_WORKER_SERVICE   | sut_storage_storageConfiguration   | sut_parameters_BEXHOMA_S3_ENDPOINT                 | sut_parameters_BEXHOMA_S3_REGION   | sut_parameters_BEXHOMA_S3_PATH_STYLE   | sut_parameters_BEXHOMA_S3_TLS_VERIFY   |
|:------------------|:----------------|:-------------------------------------|:----------------------------------------|:-----------------------------------|:---------------------------------------------------|:-----------------------------------|:---------------------------------------|:---------------------------------------|
| starrocks-1-1-1   | StarRocks-1     | bx-w-sr-nvme-ssb-3                   | bx-w-sr-nvme-ssb-3                      | starrocks                          | nan                                                | nan                                | nan                                    | nan                                    |
| starrockss3-1-1-1 | StarRocksS3-1   | bx-w-sr3-nvme-ceph-ssb-3             | bx-w-sr3-nvme-ceph-ssb-3                | starrockss3                        | http://rook-ceph-rgw-object-store.rook-ceph.svc:80 | us-east-1                          | true                                   | true                                   |

One row per phase, with only the setup that differs between phases; everything else is the same for all phases. Columns are named as in the connection parameters: `pods` is the number of benchmarker pods of the phase, `host_requests_*`/`host_limits_*` are the SUT's resources, `arg_*` its DBMS arguments.

#### Per Connection

| connection            | phase             | job                 |   experiment_run |   client |   benchmark_run |   child |   SF |   num_of_queries |   num_of_executions |   time [s] |   Geo Times [s] |   Power@Size [~Q/h] |   Throughput@Size |   tenant_id |
|:----------------------|:------------------|:--------------------|-----------------:|---------:|----------------:|--------:|-----:|-----------------:|--------------------:|-----------:|----------------:|--------------------:|------------------:|------------:|
| starrocks-1-1-1-1-1   | starrocks-1-1-1   | starrocks-1-1-1-1   |                1 |        1 |               1 |       1 | 3.00 |               13 |                  26 |          3 |            0.07 |           173417.21 |          93600.00 |          -1 |
| starrockss3-1-1-1-1-1 | starrockss3-1-1-1 | starrockss3-1-1-1-1 |                1 |        1 |               1 |       1 | 3.00 |               13 |                  26 |          5 |            0.07 |           163160.25 |          56160.00 |          -1 |

#### Per Phase

| DBMS              | phase             |   experiment_run |   client |   benchmark_run |   pod_count |   SF |   num_of_queries |   num_of_executions |   time [s] |   Geo Times [s] |   Power@Size [~Q/h] |   Throughput@Size |   tenant_id |
|:------------------|:------------------|-----------------:|---------:|----------------:|------------:|-----:|-----------------:|--------------------:|-----------:|----------------:|--------------------:|------------------:|------------:|
| starrocks-1-1-1   | starrocks-1-1-1   |                1 |        1 |               1 |           1 | 3.00 |               13 |                  26 |          3 |            0.07 |           173417.21 |          93600.00 |          -1 |
| starrockss3-1-1-1 | starrockss3-1-1-1 |                1 |        1 |               1 |           1 | 3.00 |               13 |                  26 |          5 |            0.07 |           163160.25 |          56160.00 |          -1 |

#### Query Completion per Phase

| phase             |   pods | Q1.1: Revenue increase from eliminating discounts in a year (SSB Q1.1)   | Q1.2: Revenue increase from eliminating discounts in a month (SSB Q1.2)   | Q1.3: Revenue increase from eliminating discounts in a week (SSB Q1.3)   | Q2.1: Revenue by year and brand for a product category and supplier region (SSB Q2.1)   | Q2.2: Revenue by year and brand for a brand range and supplier region (SSB Q2.2)   | Q2.3: Revenue by year for one brand and supplier region (SSB Q2.3)   | Q3.1: Revenue by customer and supplier nation and year within a region (SSB Q3.1)   | Q3.2: Revenue by customer and supplier city and year within a nation (SSB Q3.2)   | Q3.3: Revenue by customer and supplier city and year for two cities (SSB Q3.3)   | Q3.4: Revenue by customer and supplier city for two cities in one month (SSB Q3.4)   | Q4.1: Profit by year and customer nation for a region and two manufacturers (SSB Q4.1)   | Q4.2: Profit by year, supplier nation and category for two years (SSB Q4.2)   | Q4.3: Profit by year, supplier city and brand for a nation and category (SSB Q4.3)   | complete   |
|:------------------|-------:|:-------------------------------------------------------------------------|:--------------------------------------------------------------------------|:-------------------------------------------------------------------------|:----------------------------------------------------------------------------------------|:-----------------------------------------------------------------------------------|:---------------------------------------------------------------------|:------------------------------------------------------------------------------------|:----------------------------------------------------------------------------------|:---------------------------------------------------------------------------------|:-------------------------------------------------------------------------------------|:-----------------------------------------------------------------------------------------|:------------------------------------------------------------------------------|:-------------------------------------------------------------------------------------|:-----------|
| starrocks-1-1-1   |      1 | 1/1                                                                      | 1/1                                                                       | 1/1                                                                      | 1/1                                                                                     | 1/1                                                                                | 1/1                                                                  | 1/1                                                                                 | 1/1                                                                               | 1/1                                                                              | 1/1                                                                                  | 1/1                                                                                      | 1/1                                                                           | 1/1                                                                                  | yes        |
| starrockss3-1-1-1 |      1 | 1/1                                                                      | 1/1                                                                       | 1/1                                                                      | 1/1                                                                                     | 1/1                                                                                | 1/1                                                                  | 1/1                                                                                 | 1/1                                                                               | 1/1                                                                              | 1/1                                                                                  | 1/1                                                                                      | 1/1                                                                           | 1/1                                                                                  | yes        |

Pods that completed each query, out of the pods the phase ran (`completed/pods`). Counted per phase, so a failure in one phase does not change another phase's row. `complete` = every pod completed every active query.

### Latency of Timer Execution [ms]
| Queries                                                                                |   starrocks-1-1-1-1-1 |   starrockss3-1-1-1-1-1 |
|:---------------------------------------------------------------------------------------|----------------------:|------------------------:|
| Q1.1: Revenue increase from eliminating discounts in a year (SSB Q1.1)                 |                 78.41 |                   86.28 |
| Q1.2: Revenue increase from eliminating discounts in a month (SSB Q1.2)                |                 29.37 |                   27.97 |
| Q1.3: Revenue increase from eliminating discounts in a week (SSB Q1.3)                 |                 29.83 |                   29.04 |
| Q2.1: Revenue by year and brand for a product category and supplier region (SSB Q2.1)  |                 86.67 |                  152.74 |
| Q2.2: Revenue by year and brand for a brand range and supplier region (SSB Q2.2)       |                 61.65 |                   94.21 |
| Q2.3: Revenue by year for one brand and supplier region (SSB Q2.3)                     |                 52.71 |                   89.29 |
| Q3.1: Revenue by customer and supplier nation and year within a region (SSB Q3.1)      |                 72.75 |                  105.02 |
| Q3.2: Revenue by customer and supplier city and year within a nation (SSB Q3.2)        |                 87.20 |                   61.15 |
| Q3.3: Revenue by customer and supplier city and year for two cities (SSB Q3.3)         |                 68.34 |                   56.73 |
| Q3.4: Revenue by customer and supplier city for two cities in one month (SSB Q3.4)     |                 47.89 |                   44.75 |
| Q4.1: Profit by year and customer nation for a region and two manufacturers (SSB Q4.1) |                125.97 |                   81.47 |
| Q4.2: Profit by year, supplier nation and category for two years (SSB Q4.2)            |                 67.03 |                   67.15 |
| Q4.3: Profit by year, supplier city and brand for a nation and category (SSB Q4.3)     |                 62.49 |                   58.30 |

### Errors (failed queries)

No errors

### Warnings (result mismatch)

No warnings

### Monitoring

### Loading phase: SUT deployment

| DBMS                |   CPU [CPUs] |   Max CPU |   Max RAM [Gb] |   Max RAM Cached [Gb] |
|:--------------------|-------------:|----------:|---------------:|----------------------:|
| starrocks-1-1-1-1   |        70.75 |      1.23 |           1.50 |                  2.94 |
| starrockss3-1-1-1-1 |        53.95 |      1.11 |           1.76 |                  2.70 |

### Benchmarking phase: SUT deployment

| DBMS                | CPU [CPUs]   |   Max CPU |   Max RAM [Gb] |   Max RAM Cached [Gb] |
|:--------------------|:-------------|----------:|---------------:|----------------------:|
| starrocks-1-1-1-1   | n/a          |      0.14 |           1.54 |                  2.84 |
| starrockss3-1-1-1-1 | n/a          |      0.12 |           1.80 |                  2.74 |

### Object Storage I/O: Loading phase: SUT deployment

| DBMS                |   Network Rx [MiB] |   Network Tx [MiB] |   Filesystem Read [MiB] |   Filesystem Write [MiB] |   Read from the Local Cache of S3 [MiB] |   S3 Read [MiB] |   S3 Write [MiB] |   S3 Read Requests [count] |   S3 Objects Written [count] |
|:--------------------|-------------------:|-------------------:|------------------------:|-------------------------:|----------------------------------------:|----------------:|-----------------:|---------------------------:|-----------------------------:|
| starrockss3-1-1-1-1 |            1770.17 |             430.32 |                    0.00 |                     0.71 |                                    0.01 |            0.00 |           422.76 |                       0.00 |                        54.00 |

### Object Storage I/O: Benchmarking phase: SUT deployment

| DBMS                | Network Rx [MiB]   | Network Tx [MiB]   | Filesystem Read [MiB]   | Filesystem Write [MiB]   |   Read from the Local Cache of S3 [MiB] |   S3 Read [MiB] |   S3 Write [MiB] |   S3 Read Requests [count] |   S3 Objects Written [count] |
|:--------------------|:-------------------|:-------------------|:------------------------|:-------------------------|----------------------------------------:|----------------:|-----------------:|---------------------------:|-----------------------------:|
| starrockss3-1-1-1-1 | n/a                | n/a                | n/a                     | n/a                      |                                   29.32 |            0.00 |             0.03 |                       0.00 |                         6.00 |

### Application Metrics

#### Loading phase: SUT deployment

| DBMS                |   Queries [queries/s] |   Failed Queries [count] |   Query Latency, 99th Percentile [ms] |   Rows Read [rows/s] |   Data Read [MiB/s] |
|:--------------------|----------------------:|-------------------------:|--------------------------------------:|---------------------:|--------------------:|
| starrocks-1-1-1-1   |                  0.01 |                     0.00 |                                175.00 |                 0.07 |                0.00 |
| starrockss3-1-1-1-1 |                  0.01 |                     0.00 |                                142.00 |                 0.00 |                0.00 |

#### Benchmarking phase: SUT deployment

| DBMS                |   Queries [queries/s] |   Failed Queries [count] |   Query Latency, 99th Percentile [ms] |   Rows Read [rows/s] |   Data Read [MiB/s] |
|:--------------------|----------------------:|-------------------------:|--------------------------------------:|---------------------:|--------------------:|
| starrocks-1-1-1-1   |                  0.01 |                     0.00 |                                 55.00 |                 0.27 |                0.00 |
| starrockss3-1-1-1-1 |                  0.02 |                     0.00 |                                 65.00 |             56227.57 |                0.65 |

### Tests
* TEST passed: Loading measured in this experiment
* TEST passed: Data parameters as requested
* TEST passed: Init scripts without errors
* TEST passed: Loader pods without errors
* TEST passed: Loading completed without failures
* TEST passed: No SUT container restarts
* TEST skipped: SUT data survived container restarts (no restarts)
* TEST passed: SUT pods not replaced
* TEST passed: Host information complete
* TEST passed: Loading phase: SUT deployment contains no 0 or NaN in CPU [CPUs]
* TEST skipped: Benchmarking phase: SUT deployment contains 0 or NaN in CPU [CPUs] (phase shorter than monitoring scrape interval)
* TEST passed: Monitoring returned data
* TEST passed: All expected metrics present (170 metric files)
* TEST passed: No monitoring metrics missing
* TEST passed: Geo Times [s] contains no 0 or NaN
* TEST passed: Power@Size [~Q/h] contains no 0 or NaN
* TEST passed: Throughput@Size contains no 0 or NaN
* TEST passed: No SQL errors
* TEST passed: No SQL warnings
* TEST passed: No reconnects of the benchmarker
* TEST passed: All active queries counted in the totals
* TEST skipped: EXPLAIN captured for every active query (-se/--store-explain not used)
* TEST passed: Workflow as planned
* TEST passed: Results of all benchmarker pods
* TEST passed: Benchmarker pods without errors

Test successful!
```

</details>

```bash
bexhoma clickbench \
  -dbms StarRocksS3 \
  -xrows 10000000 \
  -xqr 3 \
  -nlp 4 \
  -m \
  -ma \
  -ms $BEXHOMA_MS \
  -lc 16 \
  -lr 64Gi \
  -rc 16 \
  -rr 64Gi \
  -rsr \
  -rss 50Gi \
  -rst $BEXHOMA_STORAGE_CLASS \
  -rnn $BEXHOMA_NODE_SUT -rnl $BEXHOMA_NODE_LOAD -rnb $BEXHOMA_NODE_BENCHMARK \
  -ks no \
  run &>$LOG_DIR/docs_clickbench_starrocks_s3.log
```

<details>
<summary>Show <a href="https://github.com/Beuth-Erdelt/Benchmark-Experiment-Host-Manager/blob/master/logs_tests/docs_clickbench_starrocks_s3_summary.md" target="_blank" rel="noopener">docs_clickbench_starrocks_s3.log</a></summary>

```markdown
## Show Summary

### Workload
ClickBench Queries (10,000,000 rows of hits)
* Type: clickbench
* Duration: 2935s 
* Code: 1798631083
* This includes the 43 queries of ClickBench (https://github.com/ClickHouse/ClickBench) on the table hits, with the constants of upstream ClickBench. Each query runs three times: run 1, and the hot run = the smaller of runs 2 and 3.
* This experiment compares run time and resource consumption of the ClickBench queries in different DBMS.
  * Data is the hits table of ClickBench, downloaded by the generator (URL and SHA-256 in its log).
  * Import is limited to the first 10,000,000 rows (-xrows).
  * ClickBench data is loaded and benchmark is executed.
  * Queries use the constants of upstream ClickBench (-xqv fixed).
  * Each query runs 3 times in one stream (upstream: 3). Run 1 is the first run of a query; the hot run is the smaller of runs 2 and 3. No caches are dropped before run 1.
  * Timeout per query is 1800.
  * Load durability is relaxed (-xld; restored after the load).
  * Experiment uses bexhoma version 0.15.0.
  * System metrics are monitored by a cluster-wide installation for the SUT.
  * Application metrics are monitored by sidecar containers.
  * Experiment is limited to DBMS ['StarRocks', 'StarRocksS3'].
  * Import is handled by 4 processes (pods).
  * Loading is fixed to cl-worker38.
  * Benchmarking is fixed to cl-worker38.
  * SUT is fixed to cl-worker36.
  * Each query is repeated 3 times.
  * Database is persisted to disk of type nvme and size 50Gi. Persistent storage is removed at experiment start.
  * Loading is tested with [1] threads, split into [4] pods.
  * Benchmarking is tested with [1] threads, split into [1] pods.
  * Benchmarking is run as [1] times the number of benchmarking pods.
  * Experiment is run once.
  * Maximum DBMS per experiment is 1.
  * Experiment is stopped and removed from the cluster at the first failed test (-ff).
  * Loading of a configuration is aborted when its SUT and loading pods stay idle (below 0.05 CPUs) for 15 minutes.
  * SUT requests 16 CPU and 64Gi RAM. CPU limit is 16. RAM limit is 64Gi.
  * Object store is ceph.

### Connections
* starrocks-1-1-1-1-1 uses docker image starrocks/allin1-ubuntu:4.1.8
  * RAM:2164173156352
  * CPU:INTEL(R) XEON(R) PLATINUM 8570
  * Cores:224
  * host:6.8.0-147-generic
  * node:cl-worker36
  * disk:751419
  * datadisk:4279
  * volume_size:49G
  * volume_used:4.2G
  * cpu_list:0-223
  * requests_cpu:16
  * requests_memory:64Gi
  * limits_cpu:16
  * limits_memory:64Gi
  * resources_total: 16.0 CPU, 64.0 GiB RAM requested in 1 pods
    * sut: 1 x, 16.0 CPU, 64.0 GiB RAM
  * load_durability: relaxed
  * eval_parameters
    * code:1798631083
* starrockss3-1-1-1-1-1 uses docker image starrocks/allin1-ubuntu:4.1.8
  * RAM:2164173156352
  * CPU:INTEL(R) XEON(R) PLATINUM 8570
  * Cores:224
  * host:6.8.0-147-generic
  * node:cl-worker36
  * disk:751421
  * datadisk:1572
  * volume_size:49G
  * volume_used:1.6G
  * cpu_list:0-223
  * requests_cpu:16
  * requests_memory:64Gi
  * limits_cpu:16
  * limits_memory:64Gi
  * resources_total: 16.0 CPU, 64.0 GiB RAM requested in 1 pods
    * sut: 1 x, 16.0 CPU, 64.0 GiB RAM
  * load_durability: relaxed
  * eval_parameters
    * code:1798631083

### Object Storage
* StarRocksS3-1-1
  * store: ceph
  * source: claim
  * endpoint: rook-ceph-rgw-object-store.rook-ceph.svc:80
  * region: us-east-1
  * path_style: True
  * bucket: bexhoma-ed83aa39-521c-4889-9cfa-c801b4c3dc7b
  * prefix: data
  * pair: dbe0229e6862479e
  * reused: False
  * after loading: 76 objects, 1601672913 bytes

### Ingestion
* StarRocks-1: 4 of 4 units ok
* StarRocksS3-1: 4 of 4 units ok

### SUT Container Restarts
* bexhoma-sut-starrocks-1-1798631083-5c7ffb574-76tv7: 0
* bexhoma-sut-starrockss3-1-1798631083-b7b48bcdd-qbrm4: 0

### Workflow

#### Actual

* DBMS StarRocks-1 - Experiment 1 Client 1: clickbench (1 pods)
* DBMS StarRocksS3-1 - Experiment 1 Client 1: clickbench (1 pods)

#### Planned

* DBMS StarRocks-1 - Experiment 1 Client 1: clickbench (1 pods)
* DBMS StarRocksS3-1 - Experiment 1 Client 1: clickbench (1 pods)

### Loading

#### Per Run

| DBMS            |   experiment_run |   SF |   time_load |   time_preload |   time_generate |   time_ingest |   time_postload |   loading_pods |   threads | tenant_id   | type_tenants   |   num_tenants | vol_tenants   |   Throughput [SF/h] | loading_inherited   |
|:----------------|-----------------:|-----:|------------:|---------------:|----------------:|--------------:|----------------:|---------------:|----------:|:------------|:---------------|--------------:|:--------------|--------------------:|:--------------------|
| StarRocks-1-1   |                1 |    1 |       92.00 |          33.00 |            1.00 |         16.00 |           42.00 |              4 |         0 |             | None           |             0 | False         |               39.13 | False               |
| StarRocksS3-1-1 |                1 |    1 |      214.00 |          27.00 |            1.00 |        139.00 |           47.00 |              4 |         0 |             | None           |             0 | False         |               16.82 | False               |

### Benchmarking

#### Phase Factors

| phase             | configuration   | sut_parameters_BEXHOMA_WORKER_NAME     | sut_parameters_BEXHOMA_WORKER_SERVICE   | sut_storage_storageConfiguration   | sut_parameters_BEXHOMA_S3_ENDPOINT                 | sut_parameters_BEXHOMA_S3_REGION   | sut_parameters_BEXHOMA_S3_PATH_STYLE   | sut_parameters_BEXHOMA_S3_TLS_VERIFY   |
|:------------------|:----------------|:---------------------------------------|:----------------------------------------|:-----------------------------------|:---------------------------------------------------|:-----------------------------------|:---------------------------------------|:---------------------------------------|
| starrocks-1-1-1   | StarRocks-1     | bx-w-sr-nvme-clickbench-10000000       | bx-w-sr-nvme-clickbench-10000000        | starrocks                          | nan                                                | nan                                | nan                                    | nan                                    |
| starrockss3-1-1-1 | StarRocksS3-1   | bx-w-sr3-nvme-ceph-clickbench-10000000 | bx-w-sr3-nvme-ceph-clickbench-10000000  | starrockss3                        | http://rook-ceph-rgw-object-store.rook-ceph.svc:80 | us-east-1                          | true                                   | true                                   |

One row per phase, with only the setup that differs between phases; everything else is the same for all phases. Columns are named as in the connection parameters: `pods` is the number of benchmarker pods of the phase, `host_requests_*`/`host_limits_*` are the SUT's resources, `arg_*` its DBMS arguments.

#### Per Connection

| connection            | phase             | job                 |   experiment_run |   client |   benchmark_run |   child |   SF |   num_of_queries |   num_of_executions |   time [s] |   Geo Times [s] |   Power@Size [~Q/h] |   Throughput@Size |   tenant_id |
|:----------------------|:------------------|:--------------------|-----------------:|---------:|----------------:|--------:|-----:|-----------------:|--------------------:|-----------:|----------------:|--------------------:|------------------:|------------:|
| starrocks-1-1-1-1-1   | starrocks-1-1-1   | starrocks-1-1-1-1   |                1 |        1 |               1 |       1 | 1.00 |               43 |                 129 |         13 |            0.05 |            74407.43 |          35723.08 |          -1 |
| starrockss3-1-1-1-1-1 | starrockss3-1-1-1 | starrockss3-1-1-1-1 |                1 |        1 |               1 |       1 | 1.00 |               43 |                 129 |         14 |            0.05 |            70480.61 |          33171.43 |          -1 |

#### Per Phase

| DBMS              | phase             |   experiment_run |   client |   benchmark_run |   pod_count |   SF |   num_of_queries |   num_of_executions |   time [s] |   Geo Times [s] |   Power@Size [~Q/h] |   Throughput@Size |   tenant_id |
|:------------------|:------------------|-----------------:|---------:|----------------:|------------:|-----:|-----------------:|--------------------:|-----------:|----------------:|--------------------:|------------------:|------------:|
| starrocks-1-1-1   | starrocks-1-1-1   |                1 |        1 |               1 |           1 | 1.00 |               43 |                 129 |         13 |            0.05 |            74407.43 |          35723.08 |          -1 |
| starrockss3-1-1-1 | starrockss3-1-1-1 |                1 |        1 |               1 |           1 | 1.00 |               43 |                 129 |         14 |            0.05 |            70480.61 |          33171.43 |          -1 |

#### Query Completion per Phase

| phase             |   pods | Q1 (ClickBench Q0)   | Q2 (ClickBench Q1)   | Q3 (ClickBench Q2)   | Q4 (ClickBench Q3)   | Q5 (ClickBench Q4)   | Q6 (ClickBench Q5)   | Q7 (ClickBench Q6)   | Q8 (ClickBench Q7)   | Q9 (ClickBench Q8)   | Q10 (ClickBench Q9)   | Q11 (ClickBench Q10)   | Q12 (ClickBench Q11)   | Q13 (ClickBench Q12)   | Q14 (ClickBench Q13)   | Q15 (ClickBench Q14)   | Q16 (ClickBench Q15)   | Q17 (ClickBench Q16)   | Q18 (ClickBench Q17)   | Q19 (ClickBench Q18)   | Q20 (ClickBench Q19)   | Q21 (ClickBench Q20)   | Q22 (ClickBench Q21)   | Q23 (ClickBench Q22)   | Q24 (ClickBench Q23)   | Q25 (ClickBench Q24)   | Q26 (ClickBench Q25)   | Q27 (ClickBench Q26)   | Q28 (ClickBench Q27)   | Q29 (ClickBench Q28)   | Q30 (ClickBench Q29)   | Q31 (ClickBench Q30)   | Q32 (ClickBench Q31)   | Q33 (ClickBench Q32)   | Q34 (ClickBench Q33)   | Q35 (ClickBench Q34)   | Q36 (ClickBench Q35)   | Q37 (ClickBench Q36)   | Q38 (ClickBench Q37)   | Q39 (ClickBench Q38)   | Q40 (ClickBench Q39)   | Q41 (ClickBench Q40)   | Q42 (ClickBench Q41)   | Q43 (ClickBench Q42)   | complete   |
|:------------------|-------:|:---------------------|:---------------------|:---------------------|:---------------------|:---------------------|:---------------------|:---------------------|:---------------------|:---------------------|:----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------|
| starrocks-1-1-1   |      1 | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                   | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | yes        |
| starrockss3-1-1-1 |      1 | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                   | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | yes        |

Pods that completed each query, out of the pods the phase ran (`completed/pods`). Counted per phase, so a failure in one phase does not change another phase's row. `complete` = every pod completed every active query.

### ClickBench Runs [s]

| connection            |   queries run 1 |   run 1 sum [s] |   run 1 geo [s] |   queries hot |   hot sum [s] |   hot geo [s] |
|:----------------------|----------------:|----------------:|----------------:|--------------:|--------------:|--------------:|
| starrocks-1-1-1-1-1   |              43 |           3.773 |           0.059 |            43 |         2.968 |         0.043 |
| starrockss3-1-1-1-1-1 |              43 |           4.531 |           0.065 |            43 |         3.200 |         0.046 |

Run 1 = first run of each query, hot = smaller of runs 2 and 3 (missing unless both succeeded), as upstream ClickBench. No caches are dropped before run 1. Sum and geometric mean over the queries with a value; `queries` counts them.

### ClickBench Runs per Query [s]

| Queries              |   starrocks-1-1-1-1-1 run 1 |   starrocks-1-1-1-1-1 hot |   starrockss3-1-1-1-1-1 run 1 |   starrockss3-1-1-1-1-1 hot |
|:---------------------|----------------------------:|--------------------------:|------------------------------:|----------------------------:|
| Q1 (ClickBench Q0)   |                       0.071 |                     0.003 |                         0.060 |                       0.006 |
| Q2 (ClickBench Q1)   |                       0.035 |                     0.024 |                         0.107 |                       0.029 |
| Q3 (ClickBench Q2)   |                       0.029 |                     0.026 |                         0.044 |                       0.028 |
| Q4 (ClickBench Q3)   |                       0.030 |                     0.024 |                         0.036 |                       0.025 |
| Q5 (ClickBench Q4)   |                       0.051 |                     0.036 |                         0.049 |                       0.035 |
| Q6 (ClickBench Q5)   |                       0.073 |                     0.072 |                         0.070 |                       0.065 |
| Q7 (ClickBench Q6)   |                       0.030 |                     0.004 |                         0.029 |                       0.008 |
| Q8 (ClickBench Q7)   |                       0.032 |                     0.017 |                         0.048 |                       0.028 |
| Q9 (ClickBench Q8)   |                       0.055 |                     0.045 |                         0.058 |                       0.039 |
| Q10 (ClickBench Q9)  |                       0.090 |                     0.064 |                         0.080 |                       0.071 |
| Q11 (ClickBench Q10) |                       0.060 |                     0.052 |                         0.035 |                       0.031 |
| Q12 (ClickBench Q11) |                       0.056 |                     0.047 |                         0.032 |                       0.029 |
| Q13 (ClickBench Q12) |                       0.048 |                     0.043 |                         0.046 |                       0.042 |
| Q14 (ClickBench Q13) |                       0.085 |                     0.079 |                         0.062 |                       0.061 |
| Q15 (ClickBench Q14) |                       0.063 |                     0.048 |                         0.062 |                       0.058 |
| Q16 (ClickBench Q15) |                       0.061 |                     0.056 |                         0.044 |                       0.035 |
| Q17 (ClickBench Q16) |                       0.083 |                     0.092 |                         0.104 |                       0.091 |
| Q18 (ClickBench Q17) |                       0.017 |                     0.016 |                         0.033 |                       0.034 |
| Q19 (ClickBench Q18) |                       0.111 |                     0.116 |                         0.181 |                       0.152 |
| Q20 (ClickBench Q19) |                       0.009 |                     0.006 |                         0.011 |                       0.008 |
| Q21 (ClickBench Q20) |                       0.082 |                     0.034 |                         0.194 |                       0.058 |
| Q22 (ClickBench Q21) |                       0.034 |                     0.029 |                         0.068 |                       0.062 |
| Q23 (ClickBench Q22) |                       0.179 |                     0.079 |                         0.238 |                       0.111 |
| Q24 (ClickBench Q23) |                       0.206 |                     0.063 |                         0.450 |                       0.200 |
| Q25 (ClickBench Q24) |                       0.021 |                     0.029 |                         0.022 |                       0.017 |
| Q26 (ClickBench Q25) |                       0.050 |                     0.035 |                         0.031 |                       0.025 |
| Q27 (ClickBench Q26) |                       0.025 |                     0.020 |                         0.025 |                       0.019 |
| Q28 (ClickBench Q27) |                       0.078 |                     0.084 |                         0.040 |                       0.036 |
| Q29 (ClickBench Q28) |                       0.814 |                     0.633 |                         0.931 |                       0.642 |
| Q30 (ClickBench Q29) |                       0.051 |                     0.041 |                         0.054 |                       0.037 |
| Q31 (ClickBench Q30) |                       0.059 |                     0.052 |                         0.049 |                       0.040 |
| Q32 (ClickBench Q31) |                       0.069 |                     0.063 |                         0.049 |                       0.047 |
| Q33 (ClickBench Q32) |                       0.208 |                     0.210 |                         0.208 |                       0.233 |
| Q34 (ClickBench Q33) |                       0.225 |                     0.173 |                         0.249 |                       0.245 |
| Q35 (ClickBench Q34) |                       0.178 |                     0.194 |                         0.237 |                       0.185 |
| Q36 (ClickBench Q35) |                       0.054 |                     0.039 |                         0.086 |                       0.075 |
| Q37 (ClickBench Q36) |                       0.043 |                     0.043 |                         0.064 |                       0.060 |
| Q38 (ClickBench Q37) |                       0.046 |                     0.046 |                         0.040 |                       0.040 |
| Q39 (ClickBench Q38) |                       0.041 |                     0.041 |                         0.040 |                       0.040 |
| Q40 (ClickBench Q39) |                       0.119 |                     0.103 |                         0.169 |                       0.073 |
| Q41 (ClickBench Q40) |                       0.048 |                     0.035 |                         0.040 |                       0.027 |
| Q42 (ClickBench Q41) |                       0.025 |                     0.024 |                         0.029 |                       0.029 |
| Q43 (ClickBench Q42) |                       0.028 |                     0.028 |                         0.027 |                       0.025 |

### Latency of Timer Execution [ms]
| Queries              |   starrocks-1-1-1-1-1 |   starrockss3-1-1-1-1-1 |
|:---------------------|----------------------:|------------------------:|
| Q1 (ClickBench Q0)   |                 26.22 |                   23.92 |
| Q2 (ClickBench Q1)   |                 27.94 |                   58.43 |
| Q3 (ClickBench Q2)   |                 26.76 |                   33.48 |
| Q4 (ClickBench Q3)   |                 26.38 |                   29.90 |
| Q5 (ClickBench Q4)   |                 42.92 |                   40.03 |
| Q6 (ClickBench Q5)   |                 74.05 |                   68.98 |
| Q7 (ClickBench Q6)   |                 19.56 |                   19.60 |
| Q8 (ClickBench Q7)   |                 25.02 |                   36.60 |
| Q9 (ClickBench Q8)   |                 49.27 |                   50.35 |
| Q10 (ClickBench Q9)  |                 75.44 |                   74.76 |
| Q11 (ClickBench Q10) |                 56.28 |                   32.83 |
| Q12 (ClickBench Q11) |                 52.99 |                   30.38 |
| Q13 (ClickBench Q12) |                 45.52 |                   44.24 |
| Q14 (ClickBench Q13) |                 82.82 |                   63.04 |
| Q15 (ClickBench Q14) |                 52.95 |                   60.09 |
| Q16 (ClickBench Q15) |                 59.40 |                   39.52 |
| Q17 (ClickBench Q16) |                 89.82 |                   95.65 |
| Q18 (ClickBench Q17) |                 16.58 |                   33.98 |
| Q19 (ClickBench Q18) |                114.91 |                  166.79 |
| Q20 (ClickBench Q19) |                  7.30 |                    8.68 |
| Q21 (ClickBench Q20) |                 50.12 |                  105.64 |
| Q22 (ClickBench Q21) |                 31.28 |                   64.26 |
| Q23 (ClickBench Q22) |                113.29 |                  153.54 |
| Q24 (ClickBench Q23) |                111.97 |                  302.54 |
| Q25 (ClickBench Q24) |                 28.85 |                   19.06 |
| Q26 (ClickBench Q25) |                 40.75 |                   28.23 |
| Q27 (ClickBench Q26) |                 25.05 |                   21.73 |
| Q28 (ClickBench Q27) |                 85.93 |                   37.54 |
| Q29 (ClickBench Q28) |                709.97 |                  880.76 |
| Q30 (ClickBench Q29) |                 45.49 |                   44.02 |
| Q31 (ClickBench Q30) |                 55.37 |                   43.75 |
| Q32 (ClickBench Q31) |                 66.22 |                   51.39 |
| Q33 (ClickBench Q32) |                212.56 |                  227.37 |
| Q34 (ClickBench Q33) |                208.03 |                  249.00 |
| Q35 (ClickBench Q34) |                195.46 |                  206.37 |
| Q36 (ClickBench Q35) |                 48.44 |                   81.09 |
| Q37 (ClickBench Q36) |                 49.95 |                   61.30 |
| Q38 (ClickBench Q37) |                 46.60 |                   40.92 |
| Q39 (ClickBench Q38) |                 40.89 |                   40.51 |
| Q40 (ClickBench Q39) |                109.20 |                  118.95 |
| Q41 (ClickBench Q40) |                 40.21 |                   32.01 |
| Q42 (ClickBench Q41) |                 24.31 |                   28.73 |
| Q43 (ClickBench Q42) |                 30.56 |                   25.39 |

### Errors (failed queries)

No errors

### Warnings (result mismatch)

No warnings

### Monitoring

### Loading phase: SUT deployment

| DBMS                |   CPU [CPUs] |   Max CPU |   Max RAM [Gb] |   Max RAM Cached [Gb] |
|:--------------------|-------------:|----------:|---------------:|----------------------:|
| starrocks-1-1-1-1   |       202.39 |      4.00 |           4.44 |                  5.55 |
| starrockss3-1-1-1-1 |       268.27 |      2.48 |           8.45 |                  9.62 |

### Benchmarking phase: SUT deployment

| DBMS                | CPU [CPUs]   |   Max CPU |   Max RAM [Gb] |   Max RAM Cached [Gb] |
|:--------------------|:-------------|----------:|---------------:|----------------------:|
| starrocks-1-1-1-1   | n/a          |      1.87 |           7.47 |                 11.38 |
| starrockss3-1-1-1-1 | n/a          |      0.13 |           2.06 |                  4.10 |

### Object Storage I/O: Loading phase: SUT deployment

| DBMS                |   Network Rx [MiB] |   Network Tx [MiB] |   Filesystem Read [MiB] |   Filesystem Write [MiB] |   Read from the Local Cache of S3 [MiB] |   S3 Read [MiB] |   S3 Write [MiB] |   S3 Read Requests [count] |   S3 Objects Written [count] |
|:--------------------|-------------------:|-------------------:|------------------------:|-------------------------:|----------------------------------------:|----------------:|-----------------:|---------------------------:|-----------------------------:|
| starrockss3-1-1-1-1 |            7166.22 |            1548.62 |                    0.00 |                  1018.49 |                                    0.18 |            0.00 |          1527.81 |                       0.00 |                        43.00 |

### Object Storage I/O: Benchmarking phase: SUT deployment

| DBMS                | Network Rx [MiB]   | Network Tx [MiB]   | Filesystem Read [MiB]   | Filesystem Write [MiB]   |   Read from the Local Cache of S3 [MiB] |   S3 Read [MiB] |   S3 Write [MiB] |   S3 Read Requests [count] |   S3 Objects Written [count] |
|:--------------------|:-------------------|:-------------------|:------------------------|:-------------------------|----------------------------------------:|----------------:|-----------------:|---------------------------:|-----------------------------:|
| starrockss3-1-1-1-1 | n/a                | n/a                | n/a                     | n/a                      |                                    0.00 |            0.00 |             0.00 |                       0.00 |                         0.00 |

### Application Metrics

#### Loading phase: SUT deployment

| DBMS                |   Queries [queries/s] |   Failed Queries [count] |   Query Latency, 99th Percentile [ms] |   Rows Read [rows/s] |   Data Read [MiB/s] |
|:--------------------|----------------------:|-------------------------:|--------------------------------------:|---------------------:|--------------------:|
| starrocks-1-1-1-1   |                  0.01 |                     0.00 |                                151.00 |                 0.22 |                0.00 |
| starrockss3-1-1-1-1 |                  0.01 |                     0.00 |                                140.00 |                 0.61 |                0.00 |

#### Benchmarking phase: SUT deployment

| DBMS                |   Queries [queries/s] |   Failed Queries [count] |   Query Latency, 99th Percentile [ms] |   Rows Read [rows/s] |   Data Read [MiB/s] |
|:--------------------|----------------------:|-------------------------:|--------------------------------------:|---------------------:|--------------------:|
| starrocks-1-1-1-1   |                  0.16 |                     0.00 |                                 87.00 |           5969060.28 |               66.87 |
| starrockss3-1-1-1-1 |                  0.01 |                     0.00 |                                 18.00 |                 0.84 |                0.00 |

### Tests
* TEST passed: Loading measured in this experiment
* TEST passed: Data parameters as requested
* TEST passed: Init scripts without errors
* TEST passed: Loader pods without errors
* TEST passed: Loading completed without failures
* TEST passed: No SUT container restarts
* TEST skipped: SUT data survived container restarts (no restarts)
* TEST passed: SUT pods not replaced
* TEST passed: Host information complete
* TEST passed: Loading phase: SUT deployment contains no 0 or NaN in CPU [CPUs]
* TEST skipped: Benchmarking phase: SUT deployment contains 0 or NaN in CPU [CPUs] (phase shorter than monitoring scrape interval)
* TEST passed: Monitoring returned data
* TEST passed: All expected metrics present (170 metric files)
* TEST passed: No monitoring metrics missing
* TEST passed: Geo Times [s] contains no 0 or NaN
* TEST passed: Power@Size [~Q/h] contains no 0 or NaN
* TEST passed: Throughput@Size contains no 0 or NaN
* TEST passed: No SQL errors
* TEST passed: No SQL warnings
* TEST passed: No reconnects of the benchmarker
* TEST passed: All active queries counted in the totals
* TEST skipped: EXPLAIN captured for every active query (-se/--store-explain not used)
* TEST passed: Workflow as planned
* TEST passed: Results of all benchmarker pods
* TEST passed: Benchmarker pods without errors

Test successful!
```

</details>

### Deployment of the Shared-Data Node

[deploymenttemplate-StarRocksS3.yml](https://github.com/Beuth-Erdelt/Benchmark-Experiment-Host-Manager/blob/master/k8s/deploymenttemplate-StarRocksS3.yml) is the template of the single node, except:

* At every start, the container writes `run_mode = shared_data` to `fe.conf`. The image's own variable `RUN_MODE` does so only for an empty catalog, so a frontend on a reused volume would stop.
* As soon as the frontend answers, the container creates the storage volume `bexhoma` (StarRocks' name for a location in object storage) and makes it the default. The pod is ready after that.
* `aws.s3.use_aws_sdk_default_behavior` makes frontend and backend read the keys from `AWS_ACCESS_KEY_ID` and `AWS_SECRET_ACCESS_KEY`. Do not pass keys as `SR_FE_*` or `SR_BE_*`, which are printed to the pod log.
* `BEXHOMA_S3_CACHE_SIZE` sets `datacache_disk_size` of the backend, and turns off its adaptation to the free space.
* A certificate of `ca_secret` is added to the certificates of the system (backend) and of Java (frontend).

The docker entry is that of `StarRocks` with `'base_system': 'StarRocks'` (its scripts), `'object_storage': True`, a `storage_prefix` and `abbreviation` of its own (its volumes) and monitoring jobs for its pods.


## Cluster

`StarRocksCluster` runs the frontend and the backends in pods of their own: one frontend (StatefulSet) and `-nw` backends (the workers).
It uses the scripts, loaders and query variants of StarRocks.

### TPC-H

```bash
bexhoma tpch \
  -dbms StarRocksCluster \
  -sf 10 \
  -nc 2 \
  -ne 1 \
  -nlp 8 \
  -nw 3 \
  -xdt \
  -m \
  -ma \
  -ms $BEXHOMA_MS \
  -lc 16 \
  -lr 64Gi \
  -rc 16 \
  -rr 64Gi \
  -rsr \
  -rss 50Gi \
  -rst $BEXHOMA_STORAGE_CLASS \
  -rnn $BEXHOMA_NODE_SUT -rnl $BEXHOMA_NODE_LOAD -rnb $BEXHOMA_NODE_BENCHMARK \
  -rnw $BEXHOMA_NODES_WORKER \
  -ks no \
  run &>$LOG_DIR/docs_tpch_starrockscluster.log
```

This
* starts a frontend and 3 backends (`-nw`), the frontend and each backend on a node of their own as far as the nodes allow (`-rnw`)
  * the backends with 16 CPUs and 64 GiB RAM each (`-rc`, `-lc`, `-rr`, `-lr`) and a volume of 50 GiB each (`-rss`, `-rst`)
  * the frontend with the resources of its template and a volume of 10 GiB for the catalog
* registers the backends at the frontend
* creates the TPC-H schema with 3 copies of each tablet (StarRocks' default) and loads the data (`-nlp`)
* runs the 22 TPC-H queries, then starts new pods on the loaded volumes and runs them again (`-nc 2`)

### Example Result

<details>
<summary>Show <a href="https://github.com/Beuth-Erdelt/Benchmark-Experiment-Host-Manager/blob/master/logs_tests/docs_tpch_starrockscluster_summary.md" target="_blank" rel="noopener">docs_tpch_starrockscluster.log</a></summary>

```markdown
## Show Summary

### Workload
TPC-H Queries SF=10
* Type: tpch
* Duration: 894s 
* Code: 1795973896
* This includes the reading queries of TPC-H.
* This experiment compares run time and resource consumption of TPC-H queries in different DBMS.
  * TPC-H (SF=10) data is loaded and benchmark is executed.
  * Query ordering is Q1 - Q22.
  * All instances use the same query parameters.
  * Timeout per query is 1800.
  * Data transfer volume per query is also measured.
  * Load durability is relaxed (-xld; restored after the load).
  * Experiment uses bexhoma version 0.13.1.
  * System metrics are monitored by a cluster-wide installation for the SUT.
  * Application metrics are monitored by sidecar containers.
  * Experiment is limited to DBMS ['StarRocksCluster'].
  * Import is handled by 8 processes (pods).
  * Loading is fixed to cl-worker38.
  * Benchmarking is fixed to cl-worker38.
  * SUT is fixed to cl-worker36.
  * Workers are fixed to cl-worker36, cl-worker37, cl-worker29.
  * Database is persisted to disk of type nvme and size 50Gi. Persistent storage is removed at experiment start.
  * Loading is tested with [1] threads, split into [8] pods.
  * Benchmarking is tested with [1] threads, split into [1] pods.
  * Benchmarking is run as [1] times the number of benchmarking pods.
  * Experiment is run 2 times.
  * Maximum DBMS across the whole cluster is 10.
  * Distributed DBMS uses 3 worker nodes, 0 replicas and 0 shards per node.
  * SUT requests 16 CPU and 64Gi RAM. CPU limit is 16. RAM limit is 64Gi.

### Connections
* starrockscluster-1-1-1-1-1 uses docker image starrocks/fe-ubuntu:4.1.8
  * RAM:2164173156352
  * CPU:INTEL(R) XEON(R) PLATINUM 8570
  * Cores:224
  * host:6.8.0-147-generic
  * node:cl-worker36
  * disk:738117
  * cpu_list:0-223
  * requests_cpu:16
  * requests_memory:64Gi
  * limits_cpu:16
  * limits_memory:64Gi
  * fe 0
    * RAM:1081853997056
    * CPU:Intel(R) Xeon(R) Gold 6438Y+
    * Cores:128
    * host:6.8.0-137-generic
    * node:cl-worker37
    * disk:687771
    * datadisk:1
    * volume_size:9.8G
    * volume_used:660K
    * cpu_list:0-127
  * worker 0
    * RAM:1081853997056
    * CPU:Intel(R) Xeon(R) Gold 6438Y+
    * Cores:128
    * host:6.8.0-137-generic
    * node:cl-worker37
    * disk:687771
    * datadisk:7059
    * volume_size:49G
    * volume_used:7.0G
    * cpu_list:0-127
  * worker 1
    * RAM:1081742733312
    * CPU:AMD EPYC 7502 32-Core Processor
    * Cores:128
    * host:6.8.0-146-generic
    * node:cl-worker29
    * disk:774425
    * datadisk:7188
    * volume_size:49G
    * volume_used:7.1G
    * cpu_list:0-127
  * worker 2
    * RAM:2164173156352
    * CPU:INTEL(R) XEON(R) PLATINUM 8570
    * Cores:224
    * host:6.8.0-147-generic
    * node:cl-worker36
    * disk:738117
    * datadisk:7113
    * volume_size:49G
    * volume_used:7.0G
    * cpu_list:0-223
  * resources_total: 49.25 CPU, 196.5 GiB RAM requested in 5 pods
    * fe: 1 x, 1.0 CPU, 4.0 GiB RAM
    * worker: 3 x, 48.0 CPU, 192.0 GiB RAM
    * sut: 1 x, 0.25 CPU, 0.5 GiB RAM
  * load_durability: relaxed
  * eval_parameters
    * code:1795973896
    * BEXHOMA_WORKERS:3
* starrockscluster-1-2-1-1-1 uses docker image starrocks/fe-ubuntu:4.1.8
  * RAM:2164173156352
  * CPU:INTEL(R) XEON(R) PLATINUM 8570
  * Cores:224
  * host:6.8.0-147-generic
  * node:cl-worker36
  * disk:717412
  * cpu_list:0-223
  * requests_cpu:16
  * requests_memory:64Gi
  * limits_cpu:16
  * limits_memory:64Gi
  * fe 0
    * RAM:1081853997056
    * CPU:Intel(R) Xeon(R) Gold 6438Y+
    * Cores:128
    * host:6.8.0-137-generic
    * node:cl-worker37
    * disk:688447
    * datadisk:2
    * volume_size:9.8G
    * volume_used:1.4M
    * cpu_list:0-127
  * worker 0
    * RAM:2164173156352
    * CPU:INTEL(R) XEON(R) PLATINUM 8570
    * Cores:224
    * host:6.8.0-147-generic
    * node:cl-worker36
    * disk:730565
    * datadisk:7175
    * volume_size:49G
    * volume_used:7.1G
    * cpu_list:0-223
  * worker 1
    * RAM:1081742733312
    * CPU:AMD EPYC 7502 32-Core Processor
    * Cores:128
    * host:6.8.0-146-generic
    * node:cl-worker29
    * disk:774425
    * datadisk:7190
    * volume_size:49G
    * volume_used:7.1G
    * cpu_list:0-127
  * worker 2
    * RAM:1081853997056
    * CPU:Intel(R) Xeon(R) Gold 6438Y+
    * Cores:128
    * host:6.8.0-137-generic
    * node:cl-worker37
    * disk:688451
    * datadisk:7115
    * volume_size:49G
    * volume_used:7.0G
    * cpu_list:0-127
  * resources_total: 49.25 CPU, 196.5 GiB RAM requested in 5 pods
    * fe: 1 x, 1.0 CPU, 4.0 GiB RAM
    * worker: 3 x, 48.0 CPU, 192.0 GiB RAM
    * sut: 1 x, 0.25 CPU, 0.5 GiB RAM
  * load_durability: relaxed
  * eval_parameters
    * code:1795973896
    * BEXHOMA_WORKERS:3

### Inherited Loading
* loading skipped, loading times copied from an earlier repetition: StarRocksCluster-1-2

### Data Parameters of Reused Volumes
* StarRocksCluster-1: DDL values of the volume: table_type=duplicate, sort_orders=key, sort_lineitem=key, partition_orders=none, partition_lineitem=none, buckets=auto, compression=lz4, replication_num=default
* StarRocksCluster-1: loading values of the volume: script=Schema, indexing=Checks

### Ingestion
* StarRocksCluster-1: 50 of 50 units ok

### SUT Container Restarts
* bexhoma-sut-starrockscluster-1-1795973896-785645d7fb-wl8zn: 0
* bx-fe-src-nvme-tpch-10-0: 0
* bx-w-src-nvme-tpch-10-0: 0
* bx-w-src-nvme-tpch-10-1: 0
* bx-w-src-nvme-tpch-10-2: 0
* bexhoma-sut-starrockscluster-1-1795973896-58fdd98f8f-b5bvw: 0

### Workflow

#### Actual

* DBMS StarRocksCluster-1 - Experiment 1 Client 1: tpch (1 pods)
* DBMS StarRocksCluster-1 - Experiment 2 Client 1: tpch (1 pods)

#### Planned

* DBMS StarRocksCluster-1 - Experiment 1 Client 1: tpch (1 pods)
* DBMS StarRocksCluster-1 - Experiment 2 Client 1: tpch (1 pods)

### Loading

#### Per Run

| DBMS                 |   experiment_run |   SF |   time_load |   time_preload |   time_generate |   time_ingest |   time_postload |   loading_pods |   threads | tenant_id   | type_tenants   |   num_tenants | vol_tenants   |   Throughput [SF/h] | loading_inherited   |
|:---------------------|-----------------:|-----:|------------:|---------------:|----------------:|--------------:|----------------:|---------------:|----------:|:------------|:---------------|--------------:|:--------------|--------------------:|:--------------------|
| StarRocksCluster-1-1 |                1 |   10 |       91.00 |           6.00 |           20.00 |         42.00 |           13.00 |              8 |         0 |             | None           |             0 | False         |              395.60 | False               |
| StarRocksCluster-1-2 |                2 |   10 |       91.00 |           6.00 |           20.00 |         42.00 |           13.00 |              8 |         0 |             | None           |             0 | False         |              395.60 | True                |

### Benchmarking

#### Per Connection

| connection                 | phase                  | job                      |   experiment_run |   client |   benchmark_run |   child |    SF |   num_of_queries |   num_of_executions |   time [s] |   Geo Times [s] |   Power@Size [~Q/h] |   Throughput@Size |   tenant_id |
|:---------------------------|:-----------------------|:-------------------------|-----------------:|---------:|----------------:|--------:|------:|-----------------:|--------------------:|-----------:|----------------:|--------------------:|------------------:|------------:|
| starrockscluster-1-1-1-1-1 | starrockscluster-1-1-1 | starrockscluster-1-1-1-1 |                1 |        1 |               1 |       1 | 10.00 |               22 |                  22 |         17 |            0.38 |           101815.91 |          46588.24 |          -1 |
| starrockscluster-1-2-1-1-1 | starrockscluster-1-2-1 | starrockscluster-1-2-1-1 |                2 |        1 |               1 |       1 | 10.00 |               22 |                  22 |         16 |            0.37 |           105370.34 |          49500.00 |          -1 |

#### Per Phase

| DBMS                   | phase                  |   experiment_run |   client |   benchmark_run |   pod_count |    SF |   num_of_queries |   num_of_executions |   time [s] |   Geo Times [s] |   Power@Size [~Q/h] |   Throughput@Size |   tenant_id |
|:-----------------------|:-----------------------|-----------------:|---------:|----------------:|------------:|------:|-----------------:|--------------------:|-----------:|----------------:|--------------------:|------------------:|------------:|
| starrockscluster-1-1-1 | starrockscluster-1-1-1 |                1 |        1 |               1 |           1 | 10.00 |               22 |                  22 |         17 |            0.38 |           101815.91 |          46588.24 |          -1 |
| starrockscluster-1-2-1 | starrockscluster-1-2-1 |                2 |        1 |               1 |           1 | 10.00 |               22 |                  22 |         16 |            0.37 |           105370.34 |          49500.00 |          -1 |

#### Query Completion per Phase

| phase                  |   pods | Pricing Summary Report (TPC-H Q1)   | Minimum Cost Supplier Query (TPC-H Q2)   | Shipping Priority (TPC-H Q3)   | Order Priority Checking Query (TPC-H Q4)   | Local Supplier Volume (TPC-H Q5)   | Forecasting Revenue Change (TPC-H Q6)   | Volume Shipping Query (TPC-H Q7)   | National Market Share (TPC-H Q8)   | Product Type Profit Measure (TPC-H Q9)   | Returned Item Reporting Query (TPC-H Q10)   | Important Stock Identification (TPC-H Q11)   | Shipping Modes and Order Priority (TPC-H Q12)   | Customer Distribution (TPC-H Q13)   | Promotion Effect Query (TPC-H Q14)   | Top Supplier Query (TPC-H Q15)   | Parts/Supplier Relationship (TPC-H Q16)   | Small-Quantity-Order Revenue (TPC-H Q17)   | Large Volume Customer (TPC-H Q18)   | Discounted Revenue (TPC-H Q19)   | Potential Part Promotion (TPC-H Q20)   | Suppliers Who Kept Orders Waiting Query (TPC-H Q21)   | Global Sales Opportunity Query (TPC-H Q22)   | complete   |
|:-----------------------|-------:|:------------------------------------|:-----------------------------------------|:-------------------------------|:-------------------------------------------|:-----------------------------------|:----------------------------------------|:-----------------------------------|:-----------------------------------|:-----------------------------------------|:--------------------------------------------|:---------------------------------------------|:------------------------------------------------|:------------------------------------|:-------------------------------------|:---------------------------------|:------------------------------------------|:-------------------------------------------|:------------------------------------|:---------------------------------|:---------------------------------------|:------------------------------------------------------|:---------------------------------------------|:-----------|
| starrockscluster-1-1-1 |      1 | 1/1                                 | 1/1                                      | 1/1                            | 1/1                                        | 1/1                                | 1/1                                     | 1/1                                | 1/1                                | 1/1                                      | 1/1                                         | 1/1                                          | 1/1                                             | 1/1                                 | 1/1                                  | 1/1                              | 1/1                                       | 1/1                                        | 1/1                                 | 1/1                              | 1/1                                    | 1/1                                                   | 1/1                                          | yes        |
| starrockscluster-1-2-1 |      1 | 1/1                                 | 1/1                                      | 1/1                            | 1/1                                        | 1/1                                | 1/1                                     | 1/1                                | 1/1                                | 1/1                                      | 1/1                                         | 1/1                                          | 1/1                                             | 1/1                                 | 1/1                                  | 1/1                              | 1/1                                       | 1/1                                        | 1/1                                 | 1/1                              | 1/1                                    | 1/1                                                   | 1/1                                          | yes        |

Pods that completed each query, out of the pods the phase ran (`completed/pods`). Counted per phase, so a failure in one phase does not change another phase's row. `complete` = every pod completed every active query.

### Latency of Timer Execution [ms]
| Queries                                             |   starrockscluster-1-1-1-1-1 |   starrockscluster-1-2-1-1-1 |
|:----------------------------------------------------|-----------------------------:|-----------------------------:|
| Pricing Summary Report (TPC-H Q1)                   |                       555.49 |                       640.83 |
| Minimum Cost Supplier Query (TPC-H Q2)              |                       340.22 |                       328.96 |
| Shipping Priority (TPC-H Q3)                        |                       561.09 |                       626.74 |
| Order Priority Checking Query (TPC-H Q4)            |                       345.77 |                       333.88 |
| Local Supplier Volume (TPC-H Q5)                    |                       508.21 |                       451.12 |
| Forecasting Revenue Change (TPC-H Q6)               |                       206.62 |                       222.12 |
| Volume Shipping Query (TPC-H Q7)                    |                       406.22 |                       337.42 |
| National Market Share (TPC-H Q8)                    |                       411.67 |                       712.92 |
| Product Type Profit Measure (TPC-H Q9)              |                       736.41 |                       714.21 |
| Returned Item Reporting Query (TPC-H Q10)           |                       585.64 |                       653.55 |
| Important Stock Identification (TPC-H Q11)          |                       357.08 |                       208.34 |
| Shipping Modes and Order Priority (TPC-H Q12)       |                       211.06 |                       276.61 |
| Customer Distribution (TPC-H Q13)                   |                       428.21 |                       534.92 |
| Promotion Effect Query (TPC-H Q14)                  |                       163.20 |                       183.62 |
| Top Supplier Query (TPC-H Q15)                      |                       281.88 |                       168.00 |
| Parts/Supplier Relationship (TPC-H Q16)             |                       519.44 |                       326.11 |
| Small-Quantity-Order Revenue (TPC-H Q17)            |                       219.68 |                       213.60 |
| Large Volume Customer (TPC-H Q18)                   |                       403.01 |                       404.63 |
| Discounted Revenue (TPC-H Q19)                      |                       264.44 |                       209.93 |
| Potential Part Promotion (TPC-H Q20)                |                       197.59 |                       229.76 |
| Suppliers Who Kept Orders Waiting Query (TPC-H Q21) |                       681.36 |                       574.80 |
| Global Sales Opportunity Query (TPC-H Q22)          |                       172.77 |                       148.61 |

### Errors (failed queries)

No errors

### Warnings (result mismatch)

No warnings

### Monitoring

### Loading phase: component fe

| DBMS                     |   CPU [CPUs] |   Max CPU |   Max RAM [Gb] |   Max RAM Cached [Gb] |
|:-------------------------|-------------:|----------:|---------------:|----------------------:|
| starrockscluster-1-1-1-1 |        10.04 |      0.13 |           0.67 |                  0.68 |

### Loading phase: component worker

| DBMS                     |   CPU [CPUs] |   Max CPU |   Max RAM [Gb] |   Max RAM Cached [Gb] |
|:-------------------------|-------------:|----------:|---------------:|----------------------:|
| starrockscluster-1-1-1-1 |       354.30 |      7.60 |           5.51 |                 16.17 |

### Benchmarking phase: component fe

| DBMS                     | CPU [CPUs]   |   Max CPU |   Max RAM [Gb] |   Max RAM Cached [Gb] |
|:-------------------------|:-------------|----------:|---------------:|----------------------:|
| starrockscluster-1-1-1-1 | n/a          |      0.06 |           0.73 |                  0.73 |
| starrockscluster-1-2-1-1 | n/a          |      0.07 |           0.68 |                  0.68 |

### Benchmarking phase: component worker

| DBMS                     | CPU [CPUs]   |   Max CPU |   Max RAM [Gb] |   Max RAM Cached [Gb] |
|:-------------------------|:-------------|----------:|---------------:|----------------------:|
| starrockscluster-1-1-1-1 | n/a          |      0.95 |           9.47 |                 28.99 |
| starrockscluster-1-2-1-1 | n/a          |      0.13 |           0.97 |                  5.52 |

### Application Metrics

#### Loading phase: component worker

| DBMS                     |   Queries [queries/s] |   Failed Queries [count] |   Query Latency, 99th Percentile [ms] |   Rows Read [rows/s] |   Data Read [MiB/s] |
|:-------------------------|----------------------:|-------------------------:|--------------------------------------:|---------------------:|--------------------:|
| starrockscluster-1-1-1-1 |                  0.06 |                     0.00 |                                212.00 |                 0.00 |                0.00 |

#### Benchmarking phase: component worker

| DBMS                     |   Queries [queries/s] |   Failed Queries [count] |   Query Latency, 99th Percentile [ms] |   Rows Read [rows/s] |   Data Read [MiB/s] |
|:-------------------------|----------------------:|-------------------------:|--------------------------------------:|---------------------:|--------------------:|
| starrockscluster-1-1-1-1 |                  0.04 |                     0.00 |                                557.00 |            241789.96 |                6.14 |
| starrockscluster-1-2-1-1 |                  0.02 |                     0.00 |                                 24.00 |           1259224.96 |               26.96 |

### Tests
* TEST passed: Loading measured in this experiment
* TEST passed: Data parameters as requested
* TEST passed: Init scripts without errors
* TEST passed: Loader pods without errors
* TEST passed: Loading completed without failures
* TEST passed: No SUT container restarts
* TEST skipped: SUT data survived container restarts (no restarts)
* TEST passed: SUT pods not replaced
* TEST passed: Host information complete
* TEST passed: Loading phase: component fe contains no 0 or NaN in CPU [CPUs]
* TEST passed: Loading phase: component worker contains no 0 or NaN in CPU [CPUs]
* TEST skipped: Benchmarking phase: component fe contains 0 or NaN in CPU [CPUs] (phase shorter than monitoring scrape interval)
* TEST skipped: Benchmarking phase: component worker contains 0 or NaN in CPU [CPUs] (phase shorter than monitoring scrape interval)
* TEST passed: Monitoring returned data
* TEST passed: All expected metrics present (198 metric files)
* TEST passed: No monitoring metrics missing
* TEST passed: Geo Times [s] contains no 0 or NaN
* TEST passed: Power@Size [~Q/h] contains no 0 or NaN
* TEST passed: Throughput@Size contains no 0 or NaN
* TEST passed: No SQL errors
* TEST passed: No SQL warnings
* TEST passed: All active queries counted in the totals
* TEST skipped: EXPLAIN captured for every active query (-se/--store-explain not used)
* TEST passed: Workflow as planned
* TEST passed: Results of all benchmarker pods
* TEST passed: Benchmarker pods without errors

Test successful!
```

</details>

### Copies of the Tablets

```bash
bexhoma tpch \
  -dbms StarRocksCluster \
  -sf 10 \
  -xddl replication_num=1,3 \
  -nc 1 \
  -ne 1 \
  -nlp 8 \
  -nw 3 \
  -xdt \
  -ms $BEXHOMA_MS \
  -lc 16 \
  -lr 64Gi \
  -rc 16 \
  -rr 64Gi \
  -rnn $BEXHOMA_NODE_SUT -rnl $BEXHOMA_NODE_LOAD -rnb $BEXHOMA_NODE_BENCHMARK \
  -rnw $BEXHOMA_NODES_WORKER \
  -ks no \
  run &>$LOG_DIR/docs_tpch_starrockscluster_copies.log
```

This compares 1 and 3 copies of each tablet (`-xddl replication_num=1,3`, two configurations) on 3 backends.

### Example Result

<details>
<summary>Show <a href="https://github.com/Beuth-Erdelt/Benchmark-Experiment-Host-Manager/blob/master/logs_tests/docs_tpch_starrockscluster_copies_summary.md" target="_blank" rel="noopener">docs_tpch_starrockscluster_copies.log</a></summary>

```markdown
## Show Summary

### Workload
TPC-H Queries SF=10
* Type: tpch
* Duration: 696s 
* Code: 1795974918
* This includes the reading queries of TPC-H.
* This experiment compares run time and resource consumption of TPC-H queries in different DBMS.
  * TPC-H (SF=10) data is loaded and benchmark is executed.
  * Query ordering is Q1 - Q22.
  * All instances use the same query parameters.
  * Timeout per query is 1800.
  * Data transfer volume per query is also measured.
  * DDL parameters: replication_num=1,3.
  * Load durability is relaxed (-xld; restored after the load).
  * Experiment uses bexhoma version 0.13.1.
  * Experiment is limited to DBMS ['StarRocksCluster'].
  * Import is handled by 8 processes (pods).
  * Loading is fixed to cl-worker38.
  * Benchmarking is fixed to cl-worker38.
  * SUT is fixed to cl-worker36.
  * Workers are fixed to cl-worker36, cl-worker37, cl-worker29.
  * Loading is tested with [1] threads, split into [8] pods.
  * Benchmarking is tested with [1] threads, split into [1] pods.
  * Benchmarking is run as [1] times the number of benchmarking pods.
  * Experiment is run once.
  * Maximum DBMS across the whole cluster is 10.
  * Distributed DBMS uses 3 worker nodes, 0 replicas and 0 shards per node.
  * SUT requests 16 CPU and 64Gi RAM. CPU limit is 16. RAM limit is 64Gi.

### Connections
* starrockscluster-1-1-1-1-1 uses docker image starrocks/fe-ubuntu:4.1.8
  * RAM:2164173156352
  * CPU:INTEL(R) XEON(R) PLATINUM 8570
  * Cores:224
  * host:6.8.0-147-generic
  * node:cl-worker36
  * disk:925045
  * cpu_list:0-223
  * requests_cpu:16
  * requests_memory:64Gi
  * limits_cpu:16
  * limits_memory:64Gi
  * fe 0
    * RAM:1081742733312
    * CPU:AMD EPYC 7502 32-Core Processor
    * Cores:128
    * host:6.8.0-146-generic
    * node:cl-worker29
    * disk:788552
    * datadisk:1
    * cpu_list:0-127
  * worker 0
    * RAM:1081853997056
    * CPU:Intel(R) Xeon(R) Gold 6438Y+
    * Cores:128
    * host:6.8.0-137-generic
    * node:cl-worker37
    * disk:701717
    * datadisk:3104
    * cpu_list:0-127
  * worker 1
    * RAM:2164173156352
    * CPU:INTEL(R) XEON(R) PLATINUM 8570
    * Cores:224
    * host:6.8.0-147-generic
    * node:cl-worker36
    * disk:925045
    * datadisk:3258
    * cpu_list:0-223
  * worker 2
    * RAM:1081742733312
    * CPU:AMD EPYC 7502 32-Core Processor
    * Cores:128
    * host:6.8.0-146-generic
    * node:cl-worker29
    * disk:788552
    * datadisk:3067
    * cpu_list:0-127
  * resources_total: 49.25 CPU, 196.5 GiB RAM requested in 5 pods
    * fe: 1 x, 1.0 CPU, 4.0 GiB RAM
    * worker: 3 x, 48.0 CPU, 192.0 GiB RAM
    * sut: 1 x, 0.25 CPU, 0.5 GiB RAM
  * load_durability: relaxed
  * eval_parameters
    * code:1795974918
    * BEXHOMA_WORKERS:3
    * ddl_replication_num:1
* starrockscluster-2-1-1-1-1 uses docker image starrocks/fe-ubuntu:4.1.8
  * RAM:2164173156352
  * CPU:INTEL(R) XEON(R) PLATINUM 8570
  * Cores:224
  * host:6.8.0-147-generic
  * node:cl-worker36
  * disk:925045
  * cpu_list:0-223
  * requests_cpu:16
  * requests_memory:64Gi
  * limits_cpu:16
  * limits_memory:64Gi
  * fe 0
    * RAM:1081853997056
    * CPU:Intel(R) Xeon(R) Gold 6438Y+
    * Cores:128
    * host:6.8.0-137-generic
    * node:cl-worker37
    * disk:701717
    * datadisk:1
    * cpu_list:0-127
  * worker 0
    * RAM:2164173156352
    * CPU:INTEL(R) XEON(R) PLATINUM 8570
    * Cores:224
    * host:6.8.0-147-generic
    * node:cl-worker36
    * disk:925045
    * datadisk:7128
    * cpu_list:0-223
  * worker 1
    * RAM:1081742733312
    * CPU:AMD EPYC 7502 32-Core Processor
    * Cores:128
    * host:6.8.0-146-generic
    * node:cl-worker29
    * disk:788552
    * datadisk:7173
    * cpu_list:0-127
  * worker 2
    * RAM:1081853997056
    * CPU:Intel(R) Xeon(R) Gold 6438Y+
    * Cores:128
    * host:6.8.0-137-generic
    * node:cl-worker37
    * disk:701717
    * datadisk:7186
    * cpu_list:0-127
  * resources_total: 49.25 CPU, 196.5 GiB RAM requested in 5 pods
    * fe: 1 x, 1.0 CPU, 4.0 GiB RAM
    * worker: 3 x, 48.0 CPU, 192.0 GiB RAM
    * sut: 1 x, 0.25 CPU, 0.5 GiB RAM
  * load_durability: relaxed
  * eval_parameters
    * code:1795974918
    * BEXHOMA_WORKERS:3
    * ddl_replication_num:3

### Ingestion
* StarRocksCluster-1: 50 of 50 units ok
* StarRocksCluster-2: 50 of 50 units ok

### SUT Container Restarts
* bexhoma-sut-starrockscluster-1-1795974918-64f6c4ff45-tpn9f: 0
* bx-fe-src-1-1795974918-0: 0
* bx-w-src-1-1795974918-0: 0
* bx-w-src-1-1795974918-1: 0
* bx-w-src-1-1795974918-2: 0
* bexhoma-sut-starrockscluster-2-1795974918-595ff949b-5vwqg: 0
* bx-fe-src-2-1795974918-0: 0
* bx-w-src-2-1795974918-0: 0
* bx-w-src-2-1795974918-1: 0
* bx-w-src-2-1795974918-2: 0

### Workflow

#### Actual

* DBMS StarRocksCluster-1 - Experiment 1 Client 1: tpch (1 pods)
* DBMS StarRocksCluster-2 - Experiment 1 Client 1: tpch (1 pods)

#### Planned

* DBMS StarRocksCluster-1 - Experiment 1 Client 1: tpch (1 pods)
* DBMS StarRocksCluster-2 - Experiment 1 Client 1: tpch (1 pods)

### Loading

#### Per Run

| DBMS                 |   experiment_run |   SF |   time_load |   time_preload |   time_generate |   time_ingest |   time_postload |   loading_pods |   threads | tenant_id   | type_tenants   |   num_tenants | vol_tenants   |   Throughput [SF/h] | loading_inherited   |
|:---------------------|-----------------:|-----:|------------:|---------------:|----------------:|--------------:|----------------:|---------------:|----------:|:------------|:---------------|--------------:|:--------------|--------------------:|:--------------------|
| StarRocksCluster-1-1 |                1 |   10 |       86.00 |           6.00 |           21.00 |         41.00 |            8.00 |              8 |         0 |             | None           |             0 | False         |              418.60 | False               |
| StarRocksCluster-2-1 |                1 |   10 |       91.00 |           5.00 |           28.00 |         33.00 |           17.00 |              8 |         0 |             | None           |             0 | False         |              395.60 | False               |

### Benchmarking

#### Per Connection

| connection                 | phase                  | job                      |   experiment_run |   client |   benchmark_run |   child |    SF |   num_of_queries |   num_of_executions |   time [s] |   Geo Times [s] |   Power@Size [~Q/h] |   Throughput@Size |   tenant_id |
|:---------------------------|:-----------------------|:-------------------------|-----------------:|---------:|----------------:|--------:|------:|-----------------:|--------------------:|-----------:|----------------:|--------------------:|------------------:|------------:|
| starrockscluster-1-1-1-1-1 | starrockscluster-1-1-1 | starrockscluster-1-1-1-1 |                1 |        1 |               1 |       1 | 10.00 |               22 |                  22 |         14 |            0.30 |           130493.51 |          56571.43 |          -1 |
| starrockscluster-2-1-1-1-1 | starrockscluster-2-1-1 | starrockscluster-2-1-1-1 |                1 |        1 |               1 |       1 | 10.00 |               22 |                  22 |         15 |            0.36 |           108778.65 |          52800.00 |          -1 |

#### Per Phase

| DBMS                   | phase                  |   experiment_run |   client |   benchmark_run |   pod_count |    SF |   num_of_queries |   num_of_executions |   time [s] |   Geo Times [s] |   Power@Size [~Q/h] |   Throughput@Size |   tenant_id |
|:-----------------------|:-----------------------|-----------------:|---------:|----------------:|------------:|------:|-----------------:|--------------------:|-----------:|----------------:|--------------------:|------------------:|------------:|
| starrockscluster-1-1-1 | starrockscluster-1-1-1 |                1 |        1 |               1 |           1 | 10.00 |               22 |                  22 |         14 |            0.30 |           130493.51 |          56571.43 |          -1 |
| starrockscluster-2-1-1 | starrockscluster-2-1-1 |                1 |        1 |               1 |           1 | 10.00 |               22 |                  22 |         15 |            0.36 |           108778.65 |          52800.00 |          -1 |

#### Query Completion per Phase

| phase                  |   pods | Pricing Summary Report (TPC-H Q1)   | Minimum Cost Supplier Query (TPC-H Q2)   | Shipping Priority (TPC-H Q3)   | Order Priority Checking Query (TPC-H Q4)   | Local Supplier Volume (TPC-H Q5)   | Forecasting Revenue Change (TPC-H Q6)   | Volume Shipping Query (TPC-H Q7)   | National Market Share (TPC-H Q8)   | Product Type Profit Measure (TPC-H Q9)   | Returned Item Reporting Query (TPC-H Q10)   | Important Stock Identification (TPC-H Q11)   | Shipping Modes and Order Priority (TPC-H Q12)   | Customer Distribution (TPC-H Q13)   | Promotion Effect Query (TPC-H Q14)   | Top Supplier Query (TPC-H Q15)   | Parts/Supplier Relationship (TPC-H Q16)   | Small-Quantity-Order Revenue (TPC-H Q17)   | Large Volume Customer (TPC-H Q18)   | Discounted Revenue (TPC-H Q19)   | Potential Part Promotion (TPC-H Q20)   | Suppliers Who Kept Orders Waiting Query (TPC-H Q21)   | Global Sales Opportunity Query (TPC-H Q22)   | complete   |
|:-----------------------|-------:|:------------------------------------|:-----------------------------------------|:-------------------------------|:-------------------------------------------|:-----------------------------------|:----------------------------------------|:-----------------------------------|:-----------------------------------|:-----------------------------------------|:--------------------------------------------|:---------------------------------------------|:------------------------------------------------|:------------------------------------|:-------------------------------------|:---------------------------------|:------------------------------------------|:-------------------------------------------|:------------------------------------|:---------------------------------|:---------------------------------------|:------------------------------------------------------|:---------------------------------------------|:-----------|
| starrockscluster-1-1-1 |      1 | 1/1                                 | 1/1                                      | 1/1                            | 1/1                                        | 1/1                                | 1/1                                     | 1/1                                | 1/1                                | 1/1                                      | 1/1                                         | 1/1                                          | 1/1                                             | 1/1                                 | 1/1                                  | 1/1                              | 1/1                                       | 1/1                                        | 1/1                                 | 1/1                              | 1/1                                    | 1/1                                                   | 1/1                                          | yes        |
| starrockscluster-2-1-1 |      1 | 1/1                                 | 1/1                                      | 1/1                            | 1/1                                        | 1/1                                | 1/1                                     | 1/1                                | 1/1                                | 1/1                                      | 1/1                                         | 1/1                                          | 1/1                                             | 1/1                                 | 1/1                                  | 1/1                              | 1/1                                       | 1/1                                        | 1/1                                 | 1/1                              | 1/1                                    | 1/1                                                   | 1/1                                          | yes        |

Pods that completed each query, out of the pods the phase ran (`completed/pods`). Counted per phase, so a failure in one phase does not change another phase's row. `complete` = every pod completed every active query.

### Latency of Timer Execution [ms]
| Queries                                             |   starrockscluster-1-1-1-1-1 |   starrockscluster-2-1-1-1-1 |
|:----------------------------------------------------|-----------------------------:|-----------------------------:|
| Pricing Summary Report (TPC-H Q1)                   |                       612.06 |                       614.43 |
| Minimum Cost Supplier Query (TPC-H Q2)              |                       331.42 |                       327.53 |
| Shipping Priority (TPC-H Q3)                        |                       427.06 |                       581.42 |
| Order Priority Checking Query (TPC-H Q4)            |                       203.74 |                       279.93 |
| Local Supplier Volume (TPC-H Q5)                    |                       259.23 |                       502.31 |
| Forecasting Revenue Change (TPC-H Q6)               |                       100.86 |                       166.84 |
| Volume Shipping Query (TPC-H Q7)                    |                       251.73 |                       326.66 |
| National Market Share (TPC-H Q8)                    |                       317.38 |                       562.50 |
| Product Type Profit Measure (TPC-H Q9)              |                       423.30 |                       707.29 |
| Returned Item Reporting Query (TPC-H Q10)           |                       441.96 |                       512.97 |
| Important Stock Identification (TPC-H Q11)          |                       320.39 |                       296.26 |
| Shipping Modes and Order Priority (TPC-H Q12)       |                       175.96 |                       229.48 |
| Customer Distribution (TPC-H Q13)                   |                       420.98 |                       398.75 |
| Promotion Effect Query (TPC-H Q14)                  |                       145.83 |                       158.19 |
| Top Supplier Query (TPC-H Q15)                      |                       175.40 |                       200.82 |
| Parts/Supplier Relationship (TPC-H Q16)             |                       489.91 |                       333.80 |
| Small-Quantity-Order Revenue (TPC-H Q17)            |                       191.53 |                       186.94 |
| Large Volume Customer (TPC-H Q18)                   |                       375.37 |                       418.09 |
| Discounted Revenue (TPC-H Q19)                      |                       162.85 |                       208.63 |
| Potential Part Promotion (TPC-H Q20)                |                       187.08 |                       228.41 |
| Suppliers Who Kept Orders Waiting Query (TPC-H Q21) |                       664.27 |                       749.13 |
| Global Sales Opportunity Query (TPC-H Q22)          |                       166.27 |                       185.36 |

### Errors (failed queries)

No errors

### Warnings (result mismatch)

No warnings

### Tests
* TEST passed: Loading measured in this experiment
* TEST passed: Data parameters as requested
* TEST passed: Init scripts without errors
* TEST passed: Loader pods without errors
* TEST passed: Loading completed without failures
* TEST passed: No SUT container restarts
* TEST skipped: SUT data survived container restarts (no restarts)
* TEST passed: SUT pods not replaced
* TEST passed: Host information complete
* TEST passed: Geo Times [s] contains no 0 or NaN
* TEST passed: Power@Size [~Q/h] contains no 0 or NaN
* TEST passed: Throughput@Size contains no 0 or NaN
* TEST passed: No SQL errors
* TEST passed: No SQL warnings
* TEST passed: All active queries counted in the totals
* TEST skipped: EXPLAIN captured for every active query (-se/--store-explain not used)
* TEST passed: Workflow as planned
* TEST passed: Results of all benchmarker pods
* TEST passed: Benchmarker pods without errors

Test successful!
```

</details>

### TPC-DS

```bash
bexhoma tpcds \
  -dbms StarRocksCluster \
  -sf 3 \
  -nc 1 \
  -ne 1 \
  -nlp 8 \
  -nw 3 \
  -xdt \
  -m \
  -ma \
  -ms $BEXHOMA_MS \
  -lc 16 \
  -lr 64Gi \
  -rc 16 \
  -rr 64Gi \
  -rsr \
  -rss 50Gi \
  -rst $BEXHOMA_STORAGE_CLASS \
  -rnn $BEXHOMA_NODE_SUT -rnl $BEXHOMA_NODE_LOAD -rnb $BEXHOMA_NODE_BENCHMARK \
  -rnw $BEXHOMA_NODES_WORKER \
  -ks no \
  run &>$LOG_DIR/docs_tpcds_starrockscluster.log
```

### Example Result

<details>
<summary>Show <a href="https://github.com/Beuth-Erdelt/Benchmark-Experiment-Host-Manager/blob/master/logs_tests/docs_tpcds_starrockscluster_summary.md" target="_blank" rel="noopener">docs_tpcds_starrockscluster.log</a></summary>

```markdown
## Show Summary

### Workload
TPC-DS Queries SF=3
* Type: tpcds
* Duration: 466s 
* Code: 1795975709
* This includes the reading queries of TPC-DS.
* This experiment compares run time and resource consumption of TPC-DS queries in different DBMS.
  * TPC-DS (SF=3) data is loaded and benchmark is executed.
  * Query ordering is Q1 - Q99.
  * All instances use the same query parameters.
  * Timeout per query is 1800.
  * Data transfer volume per query is also measured.
  * Load durability is relaxed (-xld; restored after the load).
  * Experiment uses bexhoma version 0.13.1.
  * System metrics are monitored by a cluster-wide installation for the SUT.
  * Application metrics are monitored by sidecar containers.
  * Experiment is limited to DBMS ['StarRocksCluster'].
  * Import is handled by 8 processes (pods).
  * Loading is fixed to cl-worker38.
  * Benchmarking is fixed to cl-worker38.
  * SUT is fixed to cl-worker36.
  * Workers are fixed to cl-worker36, cl-worker37, cl-worker29.
  * Database is persisted to disk of type nvme and size 50Gi. Persistent storage is removed at experiment start.
  * Loading is tested with [1] threads, split into [8] pods.
  * Benchmarking is tested with [1] threads, split into [1] pods.
  * Benchmarking is run as [1] times the number of benchmarking pods.
  * Experiment is run once.
  * Maximum DBMS across the whole cluster is 10.
  * Distributed DBMS uses 3 worker nodes, 0 replicas and 0 shards per node.
  * SUT requests 16 CPU and 64Gi RAM. CPU limit is 16. RAM limit is 64Gi.

### Connections
* starrockscluster-1-1-1-1-1 uses docker image starrocks/fe-ubuntu:4.1.8
  * RAM:2164173156352
  * CPU:INTEL(R) XEON(R) PLATINUM 8570
  * Cores:224
  * host:6.8.0-147-generic
  * node:cl-worker36
  * disk:914120
  * cpu_list:0-223
  * requests_cpu:16
  * requests_memory:64Gi
  * limits_cpu:16
  * limits_memory:64Gi
  * fe 0
    * RAM:1081853997056
    * CPU:Intel(R) Xeon(R) Gold 6438Y+
    * Cores:128
    * host:6.8.0-137-generic
    * node:cl-worker37
    * disk:690932
    * datadisk:2
    * volume_size:9.8G
    * volume_used:1.1M
    * cpu_list:0-127
  * worker 0
    * RAM:1081853997056
    * CPU:Intel(R) Xeon(R) Gold 6438Y+
    * Cores:128
    * host:6.8.0-137-generic
    * node:cl-worker37
    * disk:690932
    * datadisk:2112
    * volume_size:49G
    * volume_used:2.1G
    * cpu_list:0-127
  * worker 1
    * RAM:2164173156352
    * CPU:INTEL(R) XEON(R) PLATINUM 8570
    * Cores:224
    * host:6.8.0-147-generic
    * node:cl-worker36
    * disk:914147
    * datadisk:2112
    * volume_size:49G
    * volume_used:2.1G
    * cpu_list:0-223
  * worker 2
    * RAM:1081742733312
    * CPU:AMD EPYC 7502 32-Core Processor
    * Cores:128
    * host:6.8.0-146-generic
    * node:cl-worker29
    * disk:777798
    * datadisk:2112
    * volume_size:49G
    * volume_used:2.1G
    * cpu_list:0-127
  * resources_total: 49.25 CPU, 196.5 GiB RAM requested in 5 pods
    * fe: 1 x, 1.0 CPU, 4.0 GiB RAM
    * worker: 3 x, 48.0 CPU, 192.0 GiB RAM
    * sut: 1 x, 0.25 CPU, 0.5 GiB RAM
  * load_durability: relaxed
  * eval_parameters
    * code:1795975709
    * BEXHOMA_WORKERS:3

### Ingestion
* StarRocksCluster-1: 39 of 39 units ok

### SUT Container Restarts
* bexhoma-sut-starrockscluster-1-1795975709-688fc4b4d-gbfx6: 0
* bx-fe-src-nvme-tpcds-3-0: 0
* bx-w-src-nvme-tpcds-3-0: 0
* bx-w-src-nvme-tpcds-3-1: 0
* bx-w-src-nvme-tpcds-3-2: 0

### Workflow

#### Actual

* DBMS StarRocksCluster-1 - Experiment 1 Client 1: tpcds (1 pods)

#### Planned

* DBMS StarRocksCluster-1 - Experiment 1 Client 1: tpcds (1 pods)

### Loading

#### Per Run

| DBMS                 |   experiment_run |   SF |   time_load |   time_preload |   time_generate |   time_ingest |   time_postload |   loading_pods |   threads | tenant_id   | type_tenants   |   num_tenants | vol_tenants   |   Throughput [SF/h] | loading_inherited   |
|:---------------------|-----------------:|-----:|------------:|---------------:|----------------:|--------------:|----------------:|---------------:|----------:|:------------|:---------------|--------------:|:--------------|--------------------:|:--------------------|
| StarRocksCluster-1-1 |                1 |    3 |       95.00 |           9.00 |            1.00 |         69.00 |            6.00 |              8 |         0 |             | None           |             0 | False         |              113.68 | False               |

### Benchmarking

#### Per Connection

| connection                 | phase                  | job                      |   experiment_run |   client |   benchmark_run |   child |   SF |   num_of_queries |   num_of_executions |   time [s] |   Geo Times [s] |   Power@Size [~Q/h] |   Throughput@Size |   tenant_id |
|:---------------------------|:-----------------------|:-------------------------|-----------------:|---------:|----------------:|--------:|-----:|-----------------:|--------------------:|-----------:|----------------:|--------------------:|------------------:|------------:|
| starrockscluster-1-1-1-1-1 | starrockscluster-1-1-1 | starrockscluster-1-1-1-1 |                1 |        1 |               1 |       1 | 3.00 |               99 |                  99 |         36 |            0.20 |            58139.20 |          29700.00 |          -1 |

#### Per Phase

| DBMS                   | phase                  |   experiment_run |   client |   benchmark_run |   pod_count |   SF |   num_of_queries |   num_of_executions |   time [s] |   Geo Times [s] |   Power@Size [~Q/h] |   Throughput@Size |   tenant_id |
|:-----------------------|:-----------------------|-----------------:|---------:|----------------:|------------:|-----:|-----------------:|--------------------:|-----------:|----------------:|--------------------:|------------------:|------------:|
| starrockscluster-1-1-1 | starrockscluster-1-1-1 |                1 |        1 |               1 |           1 | 3.00 |               99 |                  99 |         36 |            0.20 |            58139.20 |          29700.00 |          -1 |

#### Query Completion per Phase

| phase                  |   pods | TPC-DS Q1   | TPC-DS Q2   | TPC-DS Q3   | TPC-DS Q4   | TPC-DS Q5   | TPC-DS Q6   | TPC-DS Q7   | TPC-DS Q8   | TPC-DS Q9   | TPC-DS Q10   | TPC-DS Q11   | TPC-DS Q12   | TPC-DS Q13   | TPC-DS Q14a+b   | TPC-DS Q15   | TPC-DS Q16   | TPC-DS Q17   | TPC-DS Q18   | TPC-DS Q19   | TPC-DS Q20   | TPC-DS Q21   | TPC-DS Q22   | TPC-DS Q23a+b   | TPC-DS Q24a+b   | TPC-DS Q25   | TPC-DS Q26   | TPC-DS Q27   | TPC-DS Q28   | TPC-DS Q29   | TPC-DS Q30   | TPC-DS Q31   | TPC-DS Q32   | TPC-DS Q33   | TPC-DS Q34   | TPC-DS Q35   | TPC-DS Q36   | TPC-DS Q37   | TPC-DS Q38   | TPC-DS Q39a+b   | TPC-DS Q40   | TPC-DS Q41   | TPC-DS Q42   | TPC-DS Q43   | TPC-DS Q44   | TPC-DS Q45   | TPC-DS Q46   | TPC-DS Q47   | TPC-DS Q48   | TPC-DS Q49   | TPC-DS Q50   | TPC-DS Q51   | TPC-DS Q52   | TPC-DS Q53   | TPC-DS Q54   | TPC-DS Q55   | TPC-DS Q56   | TPC-DS Q57   | TPC-DS Q58   | TPC-DS Q59   | TPC-DS Q60   | TPC-DS Q61   | TPC-DS Q62   | TPC-DS Q63   | TPC-DS Q64   | TPC-DS Q65   | TPC-DS Q66   | TPC-DS Q67   | TPC-DS Q68   | TPC-DS Q69   | TPC-DS Q70   | TPC-DS Q71   | TPC-DS Q72   | TPC-DS Q73   | TPC-DS Q74   | TPC-DS Q75   | TPC-DS Q76   | TPC-DS Q77   | TPC-DS Q78   | TPC-DS Q79   | TPC-DS Q80   | TPC-DS Q81   | TPC-DS Q82   | TPC-DS Q83   | TPC-DS Q84   | TPC-DS Q85   | TPC-DS Q86   | TPC-DS Q87   | TPC-DS Q88   | TPC-DS Q89   | TPC-DS Q90   | TPC-DS Q91   | TPC-DS Q92   | TPC-DS Q93   | TPC-DS Q94   | TPC-DS Q95   | TPC-DS Q96   | TPC-DS Q97   | TPC-DS Q98   | TPC-DS Q99   | complete   |
|:-----------------------|-------:|:------------|:------------|:------------|:------------|:------------|:------------|:------------|:------------|:------------|:-------------|:-------------|:-------------|:-------------|:----------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:----------------|:----------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:----------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-----------|
| starrockscluster-1-1-1 |      1 | 1/1         | 1/1         | 1/1         | 1/1         | 1/1         | 1/1         | 1/1         | 1/1         | 1/1         | 1/1          | 1/1          | 1/1          | 1/1          | 1/1             | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1             | 1/1             | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1             | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | yes        |

Pods that completed each query, out of the pods the phase ran (`completed/pods`). Counted per phase, so a failure in one phase does not change another phase's row. `complete` = every pod completed every active query.

### Latency of Timer Execution [ms]
| Queries       |   starrockscluster-1-1-1-1-1 |
|:--------------|-----------------------------:|
| TPC-DS Q1     |                       548.97 |
| TPC-DS Q2     |                       407.84 |
| TPC-DS Q3     |                       144.77 |
| TPC-DS Q4     |                       773.05 |
| TPC-DS Q5     |                       382.17 |
| TPC-DS Q6     |                       206.81 |
| TPC-DS Q7     |                       265.28 |
| TPC-DS Q8     |                       190.98 |
| TPC-DS Q9     |                       252.56 |
| TPC-DS Q10    |                       237.57 |
| TPC-DS Q11    |                       506.65 |
| TPC-DS Q12    |                       165.64 |
| TPC-DS Q13    |                       262.53 |
| TPC-DS Q14a+b |                      2024.78 |
| TPC-DS Q15    |                       153.70 |
| TPC-DS Q16    |                       182.97 |
| TPC-DS Q17    |                       194.82 |
| TPC-DS Q18    |                       188.29 |
| TPC-DS Q19    |                       130.27 |
| TPC-DS Q20    |                       113.40 |
| TPC-DS Q21    |                       140.01 |
| TPC-DS Q22    |                       396.60 |
| TPC-DS Q23a+b |                       950.70 |
| TPC-DS Q24a+b |                       338.89 |
| TPC-DS Q25    |                       190.35 |
| TPC-DS Q26    |                       164.26 |
| TPC-DS Q27    |                       176.57 |
| TPC-DS Q28    |                       193.47 |
| TPC-DS Q29    |                       234.31 |
| TPC-DS Q30    |                       141.46 |
| TPC-DS Q31    |                       254.65 |
| TPC-DS Q32    |                       107.00 |
| TPC-DS Q33    |                       208.57 |
| TPC-DS Q34    |                       125.10 |
| TPC-DS Q35    |                       178.91 |
| TPC-DS Q36    |                       195.22 |
| TPC-DS Q37    |                       146.22 |
| TPC-DS Q38    |                       210.47 |
| TPC-DS Q39a+b |                       383.51 |
| TPC-DS Q40    |                       192.65 |
| TPC-DS Q41    |                       119.89 |
| TPC-DS Q42    |                        89.36 |
| TPC-DS Q43    |                        67.48 |
| TPC-DS Q44    |                       121.99 |
| TPC-DS Q45    |                       153.12 |
| TPC-DS Q46    |                       106.64 |
| TPC-DS Q47    |                       357.17 |
| TPC-DS Q48    |                       198.29 |
| TPC-DS Q49    |                       199.49 |
| TPC-DS Q50    |                       159.51 |
| TPC-DS Q51    |                       245.67 |
| TPC-DS Q52    |                        78.29 |
| TPC-DS Q53    |                       137.38 |
| TPC-DS Q54    |                       169.07 |
| TPC-DS Q55    |                        73.75 |
| TPC-DS Q56    |                       223.04 |
| TPC-DS Q57    |                       259.44 |
| TPC-DS Q58    |                       225.24 |
| TPC-DS Q59    |                       241.23 |
| TPC-DS Q60    |                       187.91 |
| TPC-DS Q61    |                       111.20 |
| TPC-DS Q62    |                       127.68 |
| TPC-DS Q63    |                       103.95 |
| TPC-DS Q64    |                       310.90 |
| TPC-DS Q65    |                       176.30 |
| TPC-DS Q66    |                       259.50 |
| TPC-DS Q67    |                       472.05 |
| TPC-DS Q68    |                        80.02 |
| TPC-DS Q69    |                       132.15 |
| TPC-DS Q70    |                       214.62 |
| TPC-DS Q71    |                       123.31 |
| TPC-DS Q72    |                       194.88 |
| TPC-DS Q73    |                        63.30 |
| TPC-DS Q74    |                       306.21 |
| TPC-DS Q75    |                       324.17 |
| TPC-DS Q76    |                       131.38 |
| TPC-DS Q77    |                       160.05 |
| TPC-DS Q78    |                       197.24 |
| TPC-DS Q79    |                       154.27 |
| TPC-DS Q80    |                       371.83 |
| TPC-DS Q81    |                       168.33 |
| TPC-DS Q82    |                       137.04 |
| TPC-DS Q83    |                       157.18 |
| TPC-DS Q84    |                       101.40 |
| TPC-DS Q85    |                       136.12 |
| TPC-DS Q86    |                        96.78 |
| TPC-DS Q87    |                       219.94 |
| TPC-DS Q88    |                       211.17 |
| TPC-DS Q89    |                       118.80 |
| TPC-DS Q90    |                        95.54 |
| TPC-DS Q91    |                       100.83 |
| TPC-DS Q92    |                        71.09 |
| TPC-DS Q93    |                       106.39 |
| TPC-DS Q94    |                       172.74 |
| TPC-DS Q95    |                       459.55 |
| TPC-DS Q96    |                       182.86 |
| TPC-DS Q97    |                       115.61 |
| TPC-DS Q98    |                       134.33 |
| TPC-DS Q99    |                       129.05 |

### Errors (failed queries)

No errors

### Warnings (result mismatch)

No warnings

### Monitoring

### Loading phase: component fe

| DBMS                     |   CPU [CPUs] |   Max CPU |   Max RAM [Gb] |   Max RAM Cached [Gb] |
|:-------------------------|-------------:|----------:|---------------:|----------------------:|
| starrockscluster-1-1-1-1 |        12.04 |      0.13 |           0.65 |                  0.65 |

### Loading phase: component worker

| DBMS                     |   CPU [CPUs] |   Max CPU |   Max RAM [Gb] |   Max RAM Cached [Gb] |
|:-------------------------|-------------:|----------:|---------------:|----------------------:|
| starrockscluster-1-1-1-1 |       112.95 |      2.06 |           2.59 |                  6.66 |

### Benchmarking phase: component fe

| DBMS                     |   CPU [CPUs] |   Max CPU |   Max RAM [Gb] |   Max RAM Cached [Gb] |
|:-------------------------|-------------:|----------:|---------------:|----------------------:|
| starrockscluster-1-1-1-1 |        19.01 |      0.43 |           0.74 |                  0.75 |

### Benchmarking phase: component worker

| DBMS                     |   CPU [CPUs] |   Max CPU |   Max RAM [Gb] |   Max RAM Cached [Gb] |
|:-------------------------|-------------:|----------:|---------------:|----------------------:|
| starrockscluster-1-1-1-1 |       150.49 |      4.80 |           6.95 |                 12.24 |

### Application Metrics

#### Loading phase: component worker

| DBMS                     |   Queries [queries/s] |   Failed Queries [count] |   Query Latency, 99th Percentile [ms] |   Rows Read [rows/s] |   Data Read [MiB/s] |
|:-------------------------|----------------------:|-------------------------:|--------------------------------------:|---------------------:|--------------------:|
| starrockscluster-1-1-1-1 |                  0.06 |                     0.00 |                                217.00 |                 0.00 |                0.00 |

#### Benchmarking phase: component worker

| DBMS                     |   Queries [queries/s] |   Failed Queries [count] |   Query Latency, 99th Percentile [ms] |   Rows Read [rows/s] |   Data Read [MiB/s] |
|:-------------------------|----------------------:|-------------------------:|--------------------------------------:|---------------------:|--------------------:|
| starrockscluster-1-1-1-1 |                  0.08 |                     0.00 |                               1579.00 |           3165553.85 |               45.18 |

### Tests
* TEST passed: Loading measured in this experiment
* TEST passed: Data parameters as requested
* TEST passed: Init scripts without errors
* TEST passed: Loader pods without errors
* TEST passed: Loading completed without failures
* TEST passed: No SUT container restarts
* TEST skipped: SUT data survived container restarts (no restarts)
* TEST passed: SUT pods not replaced
* TEST passed: Host information complete
* TEST passed: Loading phase: component fe contains no 0 or NaN in CPU [CPUs]
* TEST passed: Loading phase: component worker contains no 0 or NaN in CPU [CPUs]
* TEST passed: Benchmarking phase: component fe contains no 0 or NaN in CPU [CPUs]
* TEST passed: Benchmarking phase: component worker contains no 0 or NaN in CPU [CPUs]
* TEST passed: Monitoring returned data
* TEST passed: All expected metrics present (132 metric files)
* TEST passed: No monitoring metrics missing
* TEST passed: Geo Times [s] contains no 0 or NaN
* TEST passed: Power@Size [~Q/h] contains no 0 or NaN
* TEST passed: Throughput@Size contains no 0 or NaN
* TEST passed: No SQL errors
* TEST passed: No SQL warnings
* TEST passed: All active queries counted in the totals
* TEST skipped: EXPLAIN captured for every active query (-se/--store-explain not used)
* TEST passed: Workflow as planned
* TEST passed: Results of all benchmarker pods
* TEST passed: Benchmarker pods without errors

Test successful!
```

</details>

### SSB

```bash
bexhoma ssb \
  -dbms StarRocksCluster \
  -sf 10 \
  -nc 1 \
  -ne 1 \
  -nlp 8 \
  -nw 3 \
  -xdt \
  -m \
  -ma \
  -ms $BEXHOMA_MS \
  -lc 16 \
  -lr 64Gi \
  -rc 16 \
  -rr 64Gi \
  -rnn $BEXHOMA_NODE_SUT -rnl $BEXHOMA_NODE_LOAD -rnb $BEXHOMA_NODE_BENCHMARK \
  -rnw $BEXHOMA_NODES_WORKER \
  -ks no \
  run &>$LOG_DIR/docs_ssb_starrockscluster.log
```

### Example Result

<details>
<summary>Show <a href="https://github.com/Beuth-Erdelt/Benchmark-Experiment-Host-Manager/blob/master/logs_tests/docs_ssb_starrockscluster_summary.md" target="_blank" rel="noopener">docs_ssb_starrockscluster.log</a></summary>

```markdown
## Show Summary

### Workload
SSB Queries SF=10
* Type: ssb
* Duration: 548s 
* Code: 1795976335
* This includes the 13 queries of the Star Schema Benchmark (O'Neil et al., revision 3, 2009) with the constants of the specification (Q2.3: brand 'MFGR#2239', as used by ClickHouse and Doris; the specification's text and SQL disagree there).
* This experiment compares run time and resource consumption of SSB queries in different DBMS.
  * Schema is the star schema (-xsv normal).
  * SSB (SF=10) data is loaded and benchmark is executed.
  * Queries use the constants of the specification (-xqv spec).
  * Query ordering is Q1.1 - Q4.3.
  * Timeout per query is 1800.
  * Data transfer volume per query is also measured.
  * Load durability is relaxed (-xld; restored after the load).
  * Experiment uses bexhoma version 0.13.1.
  * System metrics are monitored by a cluster-wide installation for the SUT.
  * Application metrics are monitored by sidecar containers.
  * Experiment is limited to DBMS ['StarRocksCluster'].
  * Import is handled by 8 processes (pods).
  * Loading is fixed to cl-worker38.
  * Benchmarking is fixed to cl-worker38.
  * SUT is fixed to cl-worker36.
  * Workers are fixed to cl-worker36, cl-worker37, cl-worker29.
  * Loading is tested with [1] threads, split into [8] pods.
  * Benchmarking is tested with [1] threads, split into [1] pods.
  * Benchmarking is run as [1] times the number of benchmarking pods.
  * Experiment is run once.
  * Maximum DBMS across the whole cluster is 10.
  * Distributed DBMS uses 3 worker nodes, 0 replicas and 0 shards per node.
  * SUT requests 16 CPU and 64Gi RAM. CPU limit is 16. RAM limit is 64Gi.

### Connections
* starrockscluster-1-1-1-1-1 uses docker image starrocks/fe-ubuntu:4.1.8
  * RAM:2164173156352
  * CPU:INTEL(R) XEON(R) PLATINUM 8570
  * Cores:224
  * host:6.8.0-147-generic
  * node:cl-worker36
  * disk:918102
  * cpu_list:0-223
  * requests_cpu:16
  * requests_memory:64Gi
  * limits_cpu:16
  * limits_memory:64Gi
  * fe 0
    * RAM:1081853997056
    * CPU:Intel(R) Xeon(R) Gold 6438Y+
    * Cores:128
    * host:6.8.0-137-generic
    * node:cl-worker37
    * disk:694882
    * datadisk:1
    * cpu_list:0-127
  * worker 0
    * RAM:1081853997056
    * CPU:Intel(R) Xeon(R) Gold 6438Y+
    * Cores:128
    * host:6.8.0-137-generic
    * node:cl-worker37
    * disk:694882
    * datadisk:3949
    * cpu_list:0-127
  * worker 1
    * RAM:2164173156352
    * CPU:INTEL(R) XEON(R) PLATINUM 8570
    * Cores:224
    * host:6.8.0-147-generic
    * node:cl-worker36
    * disk:918102
    * datadisk:3949
    * cpu_list:0-223
  * worker 2
    * RAM:1081742733312
    * CPU:AMD EPYC 7502 32-Core Processor
    * Cores:128
    * host:6.8.0-146-generic
    * node:cl-worker29
    * disk:781746
    * datadisk:3949
    * cpu_list:0-127
  * resources_total: 49.25 CPU, 196.5 GiB RAM requested in 5 pods
    * fe: 1 x, 1.0 CPU, 4.0 GiB RAM
    * worker: 3 x, 48.0 CPU, 192.0 GiB RAM
    * sut: 1 x, 0.25 CPU, 0.5 GiB RAM
  * load_durability: relaxed
  * eval_parameters
    * code:1795976335
    * BEXHOMA_WORKERS:3

### Ingestion
* StarRocksCluster-1: 12 of 12 units ok

### SUT Container Restarts
* bexhoma-sut-starrockscluster-1-1795976335-55f5b97b45-wjq29: 0
* bx-fe-src-1-1795976335-0: 0
* bx-w-src-1-1795976335-0: 0
* bx-w-src-1-1795976335-1: 0
* bx-w-src-1-1795976335-2: 0

### Workflow

#### Actual

* DBMS StarRocksCluster-1 - Experiment 1 Client 1: ssb (1 pods)

#### Planned

* DBMS StarRocksCluster-1 - Experiment 1 Client 1: ssb (1 pods)

### Loading

#### Per Run

| DBMS                 |   experiment_run |   SF |   time_load |   time_preload |   time_generate |   time_ingest |   time_postload |   loading_pods |   threads | tenant_id   | type_tenants   |   num_tenants | vol_tenants   |   Throughput [SF/h] | loading_inherited   |
|:---------------------|-----------------:|-----:|------------:|---------------:|----------------:|--------------:|----------------:|---------------:|----------:|:------------|:---------------|--------------:|:--------------|--------------------:|:--------------------|
| StarRocksCluster-1-1 |                1 |   10 |       75.00 |           4.00 |           25.00 |         23.00 |           13.00 |              8 |         0 |             | None           |             0 | False         |              480.00 | False               |

### Benchmarking

#### Per Connection

| connection                 | phase                  | job                      |   experiment_run |   client |   benchmark_run |   child |    SF |   num_of_queries |   num_of_executions |   time [s] |   Geo Times [s] |   Power@Size [~Q/h] |   Throughput@Size |   tenant_id |
|:---------------------------|:-----------------------|:-------------------------|-----------------:|---------:|----------------:|--------:|------:|-----------------:|--------------------:|-----------:|----------------:|--------------------:|------------------:|------------:|
| starrockscluster-1-1-1-1-1 | starrockscluster-1-1-1 | starrockscluster-1-1-1-1 |                1 |        1 |               1 |       1 | 10.00 |               13 |                  13 |          7 |            0.21 |           177808.19 |          66857.14 |          -1 |

#### Per Phase

| DBMS                   | phase                  |   experiment_run |   client |   benchmark_run |   pod_count |    SF |   num_of_queries |   num_of_executions |   time [s] |   Geo Times [s] |   Power@Size [~Q/h] |   Throughput@Size |   tenant_id |
|:-----------------------|:-----------------------|-----------------:|---------:|----------------:|------------:|------:|-----------------:|--------------------:|-----------:|----------------:|--------------------:|------------------:|------------:|
| starrockscluster-1-1-1 | starrockscluster-1-1-1 |                1 |        1 |               1 |           1 | 10.00 |               13 |                  13 |          7 |            0.21 |           177808.19 |          66857.14 |          -1 |

#### Query Completion per Phase

| phase                  |   pods | Q1.1: Revenue increase from eliminating discounts in a year (SSB Q1.1)   | Q1.2: Revenue increase from eliminating discounts in a month (SSB Q1.2)   | Q1.3: Revenue increase from eliminating discounts in a week (SSB Q1.3)   | Q2.1: Revenue by year and brand for a product category and supplier region (SSB Q2.1)   | Q2.2: Revenue by year and brand for a brand range and supplier region (SSB Q2.2)   | Q2.3: Revenue by year for one brand and supplier region (SSB Q2.3)   | Q3.1: Revenue by customer and supplier nation and year within a region (SSB Q3.1)   | Q3.2: Revenue by customer and supplier city and year within a nation (SSB Q3.2)   | Q3.3: Revenue by customer and supplier city and year for two cities (SSB Q3.3)   | Q3.4: Revenue by customer and supplier city for two cities in one month (SSB Q3.4)   | Q4.1: Profit by year and customer nation for a region and two manufacturers (SSB Q4.1)   | Q4.2: Profit by year, supplier nation and category for two years (SSB Q4.2)   | Q4.3: Profit by year, supplier city and brand for a nation and category (SSB Q4.3)   | complete   |
|:-----------------------|-------:|:-------------------------------------------------------------------------|:--------------------------------------------------------------------------|:-------------------------------------------------------------------------|:----------------------------------------------------------------------------------------|:-----------------------------------------------------------------------------------|:---------------------------------------------------------------------|:------------------------------------------------------------------------------------|:----------------------------------------------------------------------------------|:---------------------------------------------------------------------------------|:-------------------------------------------------------------------------------------|:-----------------------------------------------------------------------------------------|:------------------------------------------------------------------------------|:-------------------------------------------------------------------------------------|:-----------|
| starrockscluster-1-1-1 |      1 | 1/1                                                                      | 1/1                                                                       | 1/1                                                                      | 1/1                                                                                     | 1/1                                                                                | 1/1                                                                  | 1/1                                                                                 | 1/1                                                                               | 1/1                                                                              | 1/1                                                                                  | 1/1                                                                                      | 1/1                                                                           | 1/1                                                                                  | yes        |

Pods that completed each query, out of the pods the phase ran (`completed/pods`). Counted per phase, so a failure in one phase does not change another phase's row. `complete` = every pod completed every active query.

### Latency of Timer Execution [ms]
| Queries                                                                                |   starrockscluster-1-1-1-1-1 |
|:---------------------------------------------------------------------------------------|-----------------------------:|
| Q1.1: Revenue increase from eliminating discounts in a year (SSB Q1.1)                 |                       431.56 |
| Q1.2: Revenue increase from eliminating discounts in a month (SSB Q1.2)                |                        90.54 |
| Q1.3: Revenue increase from eliminating discounts in a week (SSB Q1.3)                 |                        87.31 |
| Q2.1: Revenue by year and brand for a product category and supplier region (SSB Q2.1)  |                       307.89 |
| Q2.2: Revenue by year and brand for a brand range and supplier region (SSB Q2.2)       |                       226.64 |
| Q2.3: Revenue by year for one brand and supplier region (SSB Q2.3)                     |                       240.74 |
| Q3.1: Revenue by customer and supplier nation and year within a region (SSB Q3.1)      |                       214.81 |
| Q3.2: Revenue by customer and supplier city and year within a nation (SSB Q3.2)        |                       203.45 |
| Q3.3: Revenue by customer and supplier city and year for two cities (SSB Q3.3)         |                       177.80 |
| Q3.4: Revenue by customer and supplier city for two cities in one month (SSB Q3.4)     |                       127.60 |
| Q4.1: Profit by year and customer nation for a region and two manufacturers (SSB Q4.1) |                       305.37 |
| Q4.2: Profit by year, supplier nation and category for two years (SSB Q4.2)            |                       236.31 |
| Q4.3: Profit by year, supplier city and brand for a nation and category (SSB Q4.3)     |                       234.30 |

### Errors (failed queries)

No errors

### Warnings (result mismatch)

No warnings

### Monitoring

### Loading phase: component fe

| DBMS                     |   CPU [CPUs] |   Max CPU |   Max RAM [Gb] |   Max RAM Cached [Gb] |
|:-------------------------|-------------:|----------:|---------------:|----------------------:|
| starrockscluster-1-1-1-1 |        11.52 |      0.11 |           0.67 |                  0.67 |

### Loading phase: component worker

| DBMS                     |   CPU [CPUs] |   Max CPU |   Max RAM [Gb] |   Max RAM Cached [Gb] |
|:-------------------------|-------------:|----------:|---------------:|----------------------:|
| starrockscluster-1-1-1-1 |       217.28 |      5.49 |           2.97 |                 11.46 |

### Benchmarking phase: component fe

| DBMS                     | CPU [CPUs]   |   Max CPU |   Max RAM [Gb] |   Max RAM Cached [Gb] |
|:-------------------------|:-------------|----------:|---------------:|----------------------:|
| starrockscluster-1-1-1-1 | n/a          |      0.05 |           0.68 |                  0.69 |

### Benchmarking phase: component worker

| DBMS                     | CPU [CPUs]   |   Max CPU |   Max RAM [Gb] |   Max RAM Cached [Gb] |
|:-------------------------|:-------------|----------:|---------------:|----------------------:|
| starrockscluster-1-1-1-1 | n/a          |      0.06 |           1.60 |                 11.46 |

### Application Metrics

#### Loading phase: component worker

| DBMS                     |   Queries [queries/s] |   Failed Queries [count] |   Query Latency, 99th Percentile [ms] |   Rows Read [rows/s] |   Data Read [MiB/s] |
|:-------------------------|----------------------:|-------------------------:|--------------------------------------:|---------------------:|--------------------:|
| starrockscluster-1-1-1-1 |                  0.06 |                     0.00 |                                210.00 |                 0.00 |                0.00 |

#### Benchmarking phase: component worker

| DBMS                     |   Queries [queries/s] |   Failed Queries [count] |   Query Latency, 99th Percentile [ms] |   Rows Read [rows/s] |   Data Read [MiB/s] |
|:-------------------------|----------------------:|-------------------------:|--------------------------------------:|---------------------:|--------------------:|
| starrockscluster-1-1-1-1 |                  0.02 |                     0.00 |                                131.00 |             11730.66 |                0.17 |

### Tests
* TEST passed: Loading measured in this experiment
* TEST passed: Data parameters as requested
* TEST passed: Init scripts without errors
* TEST passed: Loader pods without errors
* TEST passed: Loading completed without failures
* TEST passed: No SUT container restarts
* TEST skipped: SUT data survived container restarts (no restarts)
* TEST passed: SUT pods not replaced
* TEST passed: Host information complete
* TEST passed: Loading phase: component fe contains no 0 or NaN in CPU [CPUs]
* TEST passed: Loading phase: component worker contains no 0 or NaN in CPU [CPUs]
* TEST skipped: Benchmarking phase: component fe contains 0 or NaN in CPU [CPUs] (phase shorter than monitoring scrape interval)
* TEST skipped: Benchmarking phase: component worker contains 0 or NaN in CPU [CPUs] (phase shorter than monitoring scrape interval)
* TEST passed: Monitoring returned data
* TEST passed: All expected metrics present (80 metric files)
* TEST passed: No monitoring metrics missing
* TEST passed: Geo Times [s] contains no 0 or NaN
* TEST passed: Power@Size [~Q/h] contains no 0 or NaN
* TEST passed: Throughput@Size contains no 0 or NaN
* TEST passed: No SQL errors
* TEST passed: No SQL warnings
* TEST passed: All active queries counted in the totals
* TEST skipped: EXPLAIN captured for every active query (-se/--store-explain not used)
* TEST passed: Workflow as planned
* TEST passed: Results of all benchmarker pods
* TEST passed: Benchmarker pods without errors

Test successful!
```

</details>

### Deployment of the Cluster

* [deploymenttemplate-StarRocksCluster.yml](https://github.com/Beuth-Erdelt/Benchmark-Experiment-Host-Manager/blob/master/k8s/deploymenttemplate-StarRocksCluster.yml), images `starrocks/fe-ubuntu` and `starrocks/be-ubuntu`, no privileges and no operator.
* Frontend: a StatefulSet of one pod with a volume for the catalog (`fe/meta`); it keeps the resources of its template (4 CPUs, 16 GiB RAM, Java heap 8 GiB). The experiment's resources and volume size go to the backends.
* Backends: the worker StatefulSet, one volume per backend for its tablets (`be/storage`).
* Frontend and backends run in FQDN mode: the catalog keeps their DNS names (`<pod>.<service>`), not their IPs. With `-rst`, bexhoma names the StatefulSets and their volumes after the storage, so a later experiment finds the same names, and new pods on the loaded volumes find the catalog and the tablets.
* The SUT pod is a client (the frontend image, for `mysql`): it runs the scripts against the frontend and registers each backend (`attachWorker`: `ALTER SYSTEM ADD BACKEND '<pod>.<service>:9050'`), unless the catalog has it already, then waits until the backend is alive.
* The SUT service routes to the frontend: 9091 → 9030 (MySQL protocol, JDBC and scripts), 8030 (schema API of the TPC-DS loader), and 8040 → 8030, so the loaders of StarRocks send Stream Load to the frontend unchanged; the frontend redirects each load to a backend.
* Colocation (`-xddl colocate_orders=on`, `colocate_part=on`, TPC-DS `colocate=on`): tables of a colocation group keep the same bucket on the same backends, so joins on the bucketing key run locally on each backend.
* Copies: StarRocks' default of 3 copies per tablet (`default_replication_num = 3`). With fewer backends, tables cannot be created (`Table replication num should be less than or equal to the number of available backends`); set `-xddl replication_num=1` or `2`.
* Reset (`-ar`): `reset-flush.sh` (`sync`) runs in every backend.
* Server options: `SR_FE_<key>` in the frontend's env goes to `fe.conf`, `SR_BE_<key>` in a backend's env to `be.conf`, e.g. `--set statefulset[bexhoma-worker].container[dbms].env.SR_BE_<key>=<value>`.
* Application metrics come from the frontend (8030) and every backend (8040), summed over the pods.
* Logs: frontend and backends log to the console (`--logconsole`), so bexhoma stores their logs with the results (`<pod>.dbms.log`, and `<pod>.dbms.previous.log` after a restart); there is no log on the shared volume, as the SUT pod is a client.


## Shared-Data Cluster

`StarRocksClusterS3` is the cluster in shared-data mode: one frontend and `-nw` compute nodes (the workers).
The tables are in object storage, each compute node keeps a cache on local storage.
It needs an entry in `object_stores` of the cluster context and follows the rules of the single node, see [Shared-Data](#shared-data).

### TPC-H

```bash
bexhoma tpch \
  -dbms StarRocksCluster StarRocksClusterS3 \
  -sf 3 \
  -xqr 2 \
  -nc 2 \
  -ne 1 \
  -nlp 8 \
  -nw 3 \
  -xdt \
  -m \
  -ma \
  -ms $BEXHOMA_MS \
  -mse 1 \
  -lc 16 \
  -lr 64Gi \
  -rc 16 \
  -rr 64Gi \
  -rsr \
  -rss 50Gi \
  -rst $BEXHOMA_STORAGE_CLASS \
  -rnn $BEXHOMA_NODE_SUT -rnl $BEXHOMA_NODE_LOAD -rnb $BEXHOMA_NODE_BENCHMARK \
  -rnw $BEXHOMA_NODES_WORKER \
  -ks no \
  run &>$LOG_DIR/docs_tpch_starrocksclusters3.log
```

* `StarRocksCluster` keeps 3 copies of each tablet on the volumes of its backends. In shared-data mode StarRocks stores a tablet once, and the store takes care of redundancy.
* `-rss` is the size of the volume of each worker: tablets for `StarRocksCluster`, the cache for `StarRocksClusterS3`.
* Cold and hot runs are those of [the single node](#cold-and-hot-runs): the cache of every compute node is empty at each start, and loading fills it.

<details>
<summary>Show <a href="https://github.com/Beuth-Erdelt/Benchmark-Experiment-Host-Manager/blob/master/logs_tests/docs_tpch_starrocksclusters3_summary.md" target="_blank" rel="noopener">docs_tpch_starrocksclusters3.log</a></summary>

```markdown
## Show Summary

### Workload
TPC-H Queries SF=3
* Type: tpch
* Duration: 2519s 
* Code: 1798624015
* This includes the reading queries of TPC-H.
* This experiment compares run time and resource consumption of TPC-H queries in different DBMS.
  * TPC-H (SF=3) data is loaded and benchmark is executed.
  * Query ordering is Q1 - Q22.
  * All instances use the same query parameters.
  * Timeout per query is 1800.
  * Data transfer volume per query is also measured.
  * Load durability is relaxed (-xld; restored after the load).
  * Experiment uses bexhoma version 0.15.0.
  * System metrics are monitored by a cluster-wide installation for the SUT.
  * Application metrics are monitored by sidecar containers.
  * Experiment is limited to DBMS ['StarRocksCluster', 'StarRocksClusterS3'].
  * Import is handled by 8 processes (pods).
  * Loading is fixed to cl-worker38.
  * Benchmarking is fixed to cl-worker38.
  * SUT is fixed to cl-worker36.
  * Workers are fixed to cl-worker36, cl-worker37, cl-worker29.
  * Each query is repeated 2 times.
  * Database is persisted to disk of type nvme and size 50Gi. Persistent storage is removed at experiment start.
  * Loading is tested with [1] threads, split into [8] pods.
  * Benchmarking is tested with [1] threads, split into [1] pods.
  * Benchmarking is run as [1] times the number of benchmarking pods.
  * Experiment is run 2 times.
  * Maximum DBMS per experiment is 1.
  * Experiment is stopped and removed from the cluster at the first failed test (-ff).
  * Loading of a configuration is aborted when its SUT and loading pods stay idle (below 0.05 CPUs) for 15 minutes.
  * Distributed DBMS uses 3 worker nodes, 0 replicas and 0 shards per node.
  * SUT requests 16 CPU and 64Gi RAM. CPU limit is 16. RAM limit is 64Gi.
  * Object store is ceph.

### Connections
* starrockscluster-1-1-1-1-1 uses docker image starrocks/fe-ubuntu:4.1.8
  * RAM:2164173156352
  * CPU:INTEL(R) XEON(R) PLATINUM 8570
  * Cores:224
  * host:6.8.0-147-generic
  * node:cl-worker36
  * disk:751848
  * cpu_list:0-223
  * requests_cpu:16
  * requests_memory:64Gi
  * limits_cpu:16
  * limits_memory:64Gi
  * fe 0
    * RAM:1081853997056
    * CPU:Intel(R) Xeon(R) Gold 6438Y+
    * Cores:128
    * host:6.8.0-137-generic
    * node:cl-worker37
    * disk:476179
    * datadisk:1
    * volume_size:9.8G
    * volume_used:840K
    * cpu_list:0-127
  * worker 0
    * RAM:1081853997056
    * CPU:Intel(R) Xeon(R) Gold 6438Y+
    * Cores:128
    * host:6.8.0-137-generic
    * node:cl-worker37
    * disk:476179
    * datadisk:2940
    * volume_size:49G
    * volume_used:2.9G
    * cpu_list:0-127
  * worker 1
    * RAM:1081742733312
    * CPU:AMD EPYC 7502 32-Core Processor
    * Cores:128
    * host:6.8.0-146-generic
    * node:cl-worker29
    * disk:665882
    * datadisk:2941
    * volume_size:49G
    * volume_used:2.9G
    * cpu_list:0-127
  * worker 2
    * RAM:2164173156352
    * CPU:INTEL(R) XEON(R) PLATINUM 8570
    * Cores:224
    * host:6.8.0-147-generic
    * node:cl-worker36
    * disk:752045
    * datadisk:2941
    * volume_size:49G
    * volume_used:2.9G
    * cpu_list:0-223
  * resources_total: 49.25 CPU, 196.5 GiB RAM requested in 5 pods
    * fe: 1 x, 1.0 CPU, 4.0 GiB RAM
    * worker: 3 x, 48.0 CPU, 192.0 GiB RAM
    * sut: 1 x, 0.25 CPU, 0.5 GiB RAM
  * load_durability: relaxed
  * eval_parameters
    * code:1798624015
    * BEXHOMA_WORKERS:3
* starrockscluster-1-2-1-1-1 uses docker image starrocks/fe-ubuntu:4.1.8
  * RAM:2164173156352
  * CPU:INTEL(R) XEON(R) PLATINUM 8570
  * Cores:224
  * host:6.8.0-147-generic
  * node:cl-worker36
  * disk:750831
  * cpu_list:0-223
  * requests_cpu:16
  * requests_memory:64Gi
  * limits_cpu:16
  * limits_memory:64Gi
  * fe 0
    * RAM:1081853997056
    * CPU:Intel(R) Xeon(R) Gold 6438Y+
    * Cores:128
    * host:6.8.0-137-generic
    * node:cl-worker37
    * disk:475155
    * datadisk:2
    * volume_size:9.8G
    * volume_used:1.7M
    * cpu_list:0-127
  * worker 0
    * RAM:1081853997056
    * CPU:Intel(R) Xeon(R) Gold 6438Y+
    * Cores:128
    * host:6.8.0-137-generic
    * node:cl-worker37
    * disk:475155
    * datadisk:2942
    * volume_size:49G
    * volume_used:2.9G
    * cpu_list:0-127
  * worker 1
    * RAM:2164173156352
    * CPU:INTEL(R) XEON(R) PLATINUM 8570
    * Cores:224
    * host:6.8.0-147-generic
    * node:cl-worker36
    * disk:750831
    * datadisk:2942
    * volume_size:49G
    * volume_used:2.9G
    * cpu_list:0-223
  * worker 2
    * RAM:1081742733312
    * CPU:AMD EPYC 7502 32-Core Processor
    * Cores:128
    * host:6.8.0-146-generic
    * node:cl-worker29
    * disk:664859
    * datadisk:2943
    * volume_size:49G
    * volume_used:2.9G
    * cpu_list:0-127
  * resources_total: 49.25 CPU, 196.5 GiB RAM requested in 5 pods
    * fe: 1 x, 1.0 CPU, 4.0 GiB RAM
    * worker: 3 x, 48.0 CPU, 192.0 GiB RAM
    * sut: 1 x, 0.25 CPU, 0.5 GiB RAM
  * load_durability: relaxed
  * eval_parameters
    * code:1798624015
    * BEXHOMA_WORKERS:3
* starrocksclusters3-1-1-1-1-1 uses docker image starrocks/fe-ubuntu:4.1.8
  * RAM:2164173156352
  * CPU:INTEL(R) XEON(R) PLATINUM 8570
  * Cores:224
  * host:6.8.0-147-generic
  * node:cl-worker36
  * disk:752364
  * datadisk:1
  * volume_size:974M
  * volume_used:24K
  * cpu_list:0-223
  * requests_cpu:16
  * requests_memory:64Gi
  * limits_cpu:16
  * limits_memory:64Gi
  * fe 0
    * RAM:1081853997056
    * CPU:Intel(R) Xeon(R) Gold 6438Y+
    * Cores:128
    * host:6.8.0-137-generic
    * node:cl-worker37
    * disk:476182
    * datadisk:1
    * volume_size:9.8G
    * volume_used:980K
    * cpu_list:0-127
  * worker 0
    * RAM:1081853997056
    * CPU:Intel(R) Xeon(R) Gold 6438Y+
    * Cores:128
    * host:6.8.0-137-generic
    * node:cl-worker37
    * disk:476182
    * datadisk:329
    * volume_size:49G
    * volume_used:329M
    * cpu_list:0-127
  * worker 1
    * RAM:2164173156352
    * CPU:INTEL(R) XEON(R) PLATINUM 8570
    * Cores:224
    * host:6.8.0-147-generic
    * node:cl-worker36
    * disk:752364
    * datadisk:337
    * volume_size:49G
    * volume_used:337M
    * cpu_list:0-223
  * worker 2
    * RAM:1081742733312
    * CPU:AMD EPYC 7502 32-Core Processor
    * Cores:128
    * host:6.8.0-146-generic
    * node:cl-worker29
    * disk:665882
    * datadisk:370
    * volume_size:49G
    * volume_used:370M
    * cpu_list:0-127
  * resources_total: 49.25 CPU, 196.5 GiB RAM requested in 5 pods
    * fe: 1 x, 1.0 CPU, 4.0 GiB RAM
    * worker: 3 x, 48.0 CPU, 192.0 GiB RAM
    * sut: 1 x, 0.25 CPU, 0.5 GiB RAM
  * load_durability: relaxed
  * eval_parameters
    * code:1798624015
    * BEXHOMA_WORKERS:3
* starrocksclusters3-1-2-1-1-1 uses docker image starrocks/fe-ubuntu:4.1.8
  * RAM:2164173156352
  * CPU:INTEL(R) XEON(R) PLATINUM 8570
  * Cores:224
  * host:6.8.0-147-generic
  * node:cl-worker36
  * disk:750832
  * datadisk:1
  * volume_size:974M
  * volume_used:24K
  * cpu_list:0-223
  * requests_cpu:16
  * requests_memory:64Gi
  * limits_cpu:16
  * limits_memory:64Gi
  * fe 0
    * RAM:1081853997056
    * CPU:Intel(R) Xeon(R) Gold 6438Y+
    * Cores:128
    * host:6.8.0-137-generic
    * node:cl-worker37
    * disk:475158
    * datadisk:2
    * volume_size:9.8G
    * volume_used:1.9M
    * cpu_list:0-127
  * worker 0
    * RAM:1081853997056
    * CPU:Intel(R) Xeon(R) Gold 6438Y+
    * Cores:128
    * host:6.8.0-137-generic
    * node:cl-worker37
    * disk:475158
    * datadisk:45
    * volume_size:49G
    * volume_used:45M
    * cpu_list:0-127
  * worker 1
    * RAM:2164173156352
    * CPU:INTEL(R) XEON(R) PLATINUM 8570
    * Cores:224
    * host:6.8.0-147-generic
    * node:cl-worker36
    * disk:750826
    * datadisk:45
    * volume_size:49G
    * volume_used:45M
    * cpu_list:0-223
  * worker 2
    * RAM:1081742733312
    * CPU:AMD EPYC 7502 32-Core Processor
    * Cores:128
    * host:6.8.0-146-generic
    * node:cl-worker29
    * disk:664859
    * datadisk:45
    * volume_size:49G
    * volume_used:45M
    * cpu_list:0-127
  * resources_total: 49.25 CPU, 196.5 GiB RAM requested in 5 pods
    * fe: 1 x, 1.0 CPU, 4.0 GiB RAM
    * worker: 3 x, 48.0 CPU, 192.0 GiB RAM
    * sut: 1 x, 0.25 CPU, 0.5 GiB RAM
  * load_durability: relaxed
  * eval_parameters
    * code:1798624015
    * BEXHOMA_WORKERS:3

### Object Storage
* StarRocksClusterS3-1-1
  * store: ceph
  * source: claim
  * endpoint: rook-ceph-rgw-object-store.rook-ceph.svc:80
  * region: us-east-1
  * path_style: True
  * bucket: bexhoma-1d539b7c-499c-4f55-ab7d-f151a2cbaf1c
  * prefix: data
  * pair: 0dbccb74a4b14fb8
  * reused: False
  * after loading: 288 objects, 947900378 bytes
* StarRocksClusterS3-1-2
  * store: ceph
  * source: claim
  * endpoint: rook-ceph-rgw-object-store.rook-ceph.svc:80
  * region: us-east-1
  * path_style: True
  * bucket: bexhoma-1d539b7c-499c-4f55-ab7d-f151a2cbaf1c
  * prefix: data
  * pair: 0dbccb74a4b14fb8
  * reused: True
  * after loading: 375 objects, 948750367 bytes

### Inherited Loading
* loading skipped, loading times copied from an earlier repetition: StarRocksCluster-1-2, StarRocksClusterS3-1-2

### Data Parameters of Reused Volumes
* StarRocksCluster-1: DDL values of the volume: table_type=duplicate, sort_orders=key, sort_lineitem=key, partition_orders=none, partition_lineitem=none, buckets=auto, compression=lz4, replication_num=default, colocate_orders=off, colocate_part=off, bloom_lineitem=off, bloom_orders=off, bloom_partsupp=off
* StarRocksCluster-1: loading values of the volume: script=Schema, indexing=Checks
* StarRocksClusterS3-1: DDL values of the volume: table_type=duplicate, sort_orders=key, sort_lineitem=key, partition_orders=none, partition_lineitem=none, buckets=auto, compression=lz4, replication_num=default, colocate_orders=off, colocate_part=off, bloom_lineitem=off, bloom_orders=off, bloom_partsupp=off
* StarRocksClusterS3-1: loading values of the volume: script=Schema, indexing=Checks

### Ingestion
* StarRocksCluster-1: 50 of 50 units ok
* StarRocksClusterS3-1: 50 of 50 units ok

### SUT Container Restarts
* bexhoma-sut-starrockscluster-1-1798624015-848d767f86-7lwq4: 0
* bx-fe-src-nvme-tpch-3-0: 0
* bx-w-src-nvme-tpch-3-0: 0
* bx-w-src-nvme-tpch-3-1: 0
* bx-w-src-nvme-tpch-3-2: 0
* bexhoma-sut-starrockscluster-1-1798624015-65cf5f6b6f-tskzs: 0
* bexhoma-sut-starrocksclusters3-1-1798624015-7d6b8fbffb-4dhk6: 0
* bx-fe-sc3-nvme-ceph-tpch-3-0: 0
* bx-w-sc3-nvme-ceph-tpch-3-0: 0
* bx-w-sc3-nvme-ceph-tpch-3-1: 0
* bx-w-sc3-nvme-ceph-tpch-3-2: 0
* bexhoma-sut-starrocksclusters3-1-1798624015-769f6cfbd-fqkt5: 0

### Workflow

#### Actual

* DBMS StarRocksCluster-1 - Experiment 1 Client 1: tpch (1 pods)
* DBMS StarRocksCluster-1 - Experiment 2 Client 1: tpch (1 pods)
* DBMS StarRocksClusterS3-1 - Experiment 1 Client 1: tpch (1 pods)
* DBMS StarRocksClusterS3-1 - Experiment 2 Client 1: tpch (1 pods)

#### Planned

* DBMS StarRocksCluster-1 - Experiment 1 Client 1: tpch (1 pods)
* DBMS StarRocksCluster-1 - Experiment 2 Client 1: tpch (1 pods)
* DBMS StarRocksClusterS3-1 - Experiment 1 Client 1: tpch (1 pods)
* DBMS StarRocksClusterS3-1 - Experiment 2 Client 1: tpch (1 pods)

### Loading

#### Per Run

| DBMS                   |   experiment_run |   SF |   time_load |   time_preload |   time_generate |   time_ingest |   time_postload |   loading_pods |   threads | tenant_id   | type_tenants   |   num_tenants | vol_tenants   |   Throughput [SF/h] | loading_inherited   |
|:-----------------------|-----------------:|-----:|------------:|---------------:|----------------:|--------------:|----------------:|---------------:|----------:|:------------|:---------------|--------------:|:--------------|--------------------:|:--------------------|
| StarRocksCluster-1-1   |                1 |    3 |       99.00 |          13.00 |           32.00 |         14.00 |           40.00 |              8 |         0 |             | None           |             0 | False         |              109.09 | False               |
| StarRocksCluster-1-2   |                2 |    3 |       99.00 |          13.00 |           32.00 |         14.00 |           40.00 |              8 |         0 |             | None           |             0 | False         |              109.09 | True                |
| StarRocksClusterS3-1-1 |                1 |    3 |       81.00 |          25.00 |           19.00 |         18.00 |           19.00 |              8 |         0 |             | None           |             0 | False         |              133.33 | False               |
| StarRocksClusterS3-1-2 |                2 |    3 |       81.00 |          25.00 |           19.00 |         18.00 |           19.00 |              8 |         0 |             | None           |             0 | False         |              133.33 | True                |

### Benchmarking

#### Phase Factors

| phase                    | configuration        |   experiment_run | sut_parameters_BEXHOMA_WORKER_LIST                                                                                                                                | sut_parameters_BEXHOMA_WORKER_LIST_SPACE                                                                                                                          | sut_parameters_BEXHOMA_WORKER_NAME   | sut_parameters_BEXHOMA_WORKER_SERVICE   | sut_parameters_BEXHOMA_WORKER_FIRST                   | sut_parameters_STATEFULSET_NAME   | sut_parameters_BEXHOMA_STORE_NAME   | sut_parameters_BEXHOMA_STORE_SERVICE   | sut_parameters_BEXHOMA_STORE_FIRST                            | sut_parameters_BEXHOMA_STORE_LIST                                                                                                                                                         | sut_parameters_BEXHOMA_FE_LIST                          | sut_parameters_BEXHOMA_FE_LIST_SPACE                    | sut_parameters_BEXHOMA_FE_NAME   | sut_parameters_BEXHOMA_FE_SERVICE   | sut_storage_storageConfiguration   | sut_parameters_BEXHOMA_S3_ENDPOINT                 | sut_parameters_BEXHOMA_S3_REGION   | sut_parameters_BEXHOMA_S3_PATH_STYLE   | sut_parameters_BEXHOMA_S3_TLS_VERIFY   |
|:-------------------------|:---------------------|-----------------:|:------------------------------------------------------------------------------------------------------------------------------------------------------------------|:------------------------------------------------------------------------------------------------------------------------------------------------------------------|:-------------------------------------|:----------------------------------------|:------------------------------------------------------|:----------------------------------|:------------------------------------|:---------------------------------------|:--------------------------------------------------------------|:------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|:--------------------------------------------------------|:--------------------------------------------------------|:---------------------------------|:------------------------------------|:-----------------------------------|:---------------------------------------------------|:-----------------------------------|:---------------------------------------|:---------------------------------------|
| starrockscluster-1-1-1   | StarRocksCluster-1   |                1 | bx-w-src-nvme-tpch-3-0.bx-w-src-nvme-tpch-3,bx-w-src-nvme-tpch-3-1.bx-w-src-nvme-tpch-3,bx-w-src-nvme-tpch-3-2.bx-w-src-nvme-tpch-3                               | bx-w-src-nvme-tpch-3-0.bx-w-src-nvme-tpch-3 bx-w-src-nvme-tpch-3-1.bx-w-src-nvme-tpch-3 bx-w-src-nvme-tpch-3-2.bx-w-src-nvme-tpch-3                               | bx-w-src-nvme-tpch-3                 | bx-w-src-nvme-tpch-3                    | bx-w-src-nvme-tpch-3-0.bx-w-src-nvme-tpch-3           | bx-w-src-nvme-tpch-3              | bx-store-src-nvme-tpch-3            | bx-store-src-nvme-tpch-3               | bx-store-src-nvme-tpch-3-0.bx-store-src-nvme-tpch-3           | bx-store-src-nvme-tpch-3-0.bx-store-src-nvme-tpch-3,bx-store-src-nvme-tpch-3-1.bx-store-src-nvme-tpch-3,bx-store-src-nvme-tpch-3-2.bx-store-src-nvme-tpch-3                               | bx-fe-src-nvme-tpch-3-0.bx-fe-src-nvme-tpch-3           | bx-fe-src-nvme-tpch-3-0.bx-fe-src-nvme-tpch-3           | bx-fe-src-nvme-tpch-3            | bx-fe-src-nvme-tpch-3               | starrockscluster                   | nan                                                | nan                                | nan                                    | nan                                    |
| starrockscluster-1-2-1   | StarRocksCluster-1   |                2 | bx-w-src-nvme-tpch-3-0.bx-w-src-nvme-tpch-3,bx-w-src-nvme-tpch-3-1.bx-w-src-nvme-tpch-3,bx-w-src-nvme-tpch-3-2.bx-w-src-nvme-tpch-3                               | bx-w-src-nvme-tpch-3-0.bx-w-src-nvme-tpch-3 bx-w-src-nvme-tpch-3-1.bx-w-src-nvme-tpch-3 bx-w-src-nvme-tpch-3-2.bx-w-src-nvme-tpch-3                               | bx-w-src-nvme-tpch-3                 | bx-w-src-nvme-tpch-3                    | bx-w-src-nvme-tpch-3-0.bx-w-src-nvme-tpch-3           | bx-w-src-nvme-tpch-3              | bx-store-src-nvme-tpch-3            | bx-store-src-nvme-tpch-3               | bx-store-src-nvme-tpch-3-0.bx-store-src-nvme-tpch-3           | bx-store-src-nvme-tpch-3-0.bx-store-src-nvme-tpch-3,bx-store-src-nvme-tpch-3-1.bx-store-src-nvme-tpch-3,bx-store-src-nvme-tpch-3-2.bx-store-src-nvme-tpch-3                               | bx-fe-src-nvme-tpch-3-0.bx-fe-src-nvme-tpch-3           | bx-fe-src-nvme-tpch-3-0.bx-fe-src-nvme-tpch-3           | bx-fe-src-nvme-tpch-3            | bx-fe-src-nvme-tpch-3               | starrockscluster                   | nan                                                | nan                                | nan                                    | nan                                    |
| starrocksclusters3-1-1-1 | StarRocksClusterS3-1 |                1 | bx-w-sc3-nvme-ceph-tpch-3-0.bx-w-sc3-nvme-ceph-tpch-3,bx-w-sc3-nvme-ceph-tpch-3-1.bx-w-sc3-nvme-ceph-tpch-3,bx-w-sc3-nvme-ceph-tpch-3-2.bx-w-sc3-nvme-ceph-tpch-3 | bx-w-sc3-nvme-ceph-tpch-3-0.bx-w-sc3-nvme-ceph-tpch-3 bx-w-sc3-nvme-ceph-tpch-3-1.bx-w-sc3-nvme-ceph-tpch-3 bx-w-sc3-nvme-ceph-tpch-3-2.bx-w-sc3-nvme-ceph-tpch-3 | bx-w-sc3-nvme-ceph-tpch-3            | bx-w-sc3-nvme-ceph-tpch-3               | bx-w-sc3-nvme-ceph-tpch-3-0.bx-w-sc3-nvme-ceph-tpch-3 | bx-w-sc3-nvme-ceph-tpch-3         | bx-store-sc3-nvme-ceph-tpch-3       | bx-store-sc3-nvme-ceph-tpch-3          | bx-store-sc3-nvme-ceph-tpch-3-0.bx-store-sc3-nvme-ceph-tpch-3 | bx-store-sc3-nvme-ceph-tpch-3-0.bx-store-sc3-nvme-ceph-tpch-3,bx-store-sc3-nvme-ceph-tpch-3-1.bx-store-sc3-nvme-ceph-tpch-3,bx-store-sc3-nvme-ceph-tpch-3-2.bx-store-sc3-nvme-ceph-tpch-3 | bx-fe-sc3-nvme-ceph-tpch-3-0.bx-fe-sc3-nvme-ceph-tpch-3 | bx-fe-sc3-nvme-ceph-tpch-3-0.bx-fe-sc3-nvme-ceph-tpch-3 | bx-fe-sc3-nvme-ceph-tpch-3       | bx-fe-sc3-nvme-ceph-tpch-3          | starrocksclusters3                 | http://rook-ceph-rgw-object-store.rook-ceph.svc:80 | us-east-1                          | true                                   | true                                   |
| starrocksclusters3-1-2-1 | StarRocksClusterS3-1 |                2 | bx-w-sc3-nvme-ceph-tpch-3-0.bx-w-sc3-nvme-ceph-tpch-3,bx-w-sc3-nvme-ceph-tpch-3-1.bx-w-sc3-nvme-ceph-tpch-3,bx-w-sc3-nvme-ceph-tpch-3-2.bx-w-sc3-nvme-ceph-tpch-3 | bx-w-sc3-nvme-ceph-tpch-3-0.bx-w-sc3-nvme-ceph-tpch-3 bx-w-sc3-nvme-ceph-tpch-3-1.bx-w-sc3-nvme-ceph-tpch-3 bx-w-sc3-nvme-ceph-tpch-3-2.bx-w-sc3-nvme-ceph-tpch-3 | bx-w-sc3-nvme-ceph-tpch-3            | bx-w-sc3-nvme-ceph-tpch-3               | bx-w-sc3-nvme-ceph-tpch-3-0.bx-w-sc3-nvme-ceph-tpch-3 | bx-w-sc3-nvme-ceph-tpch-3         | bx-store-sc3-nvme-ceph-tpch-3       | bx-store-sc3-nvme-ceph-tpch-3          | bx-store-sc3-nvme-ceph-tpch-3-0.bx-store-sc3-nvme-ceph-tpch-3 | bx-store-sc3-nvme-ceph-tpch-3-0.bx-store-sc3-nvme-ceph-tpch-3,bx-store-sc3-nvme-ceph-tpch-3-1.bx-store-sc3-nvme-ceph-tpch-3,bx-store-sc3-nvme-ceph-tpch-3-2.bx-store-sc3-nvme-ceph-tpch-3 | bx-fe-sc3-nvme-ceph-tpch-3-0.bx-fe-sc3-nvme-ceph-tpch-3 | bx-fe-sc3-nvme-ceph-tpch-3-0.bx-fe-sc3-nvme-ceph-tpch-3 | bx-fe-sc3-nvme-ceph-tpch-3       | bx-fe-sc3-nvme-ceph-tpch-3          | starrocksclusters3                 | http://rook-ceph-rgw-object-store.rook-ceph.svc:80 | us-east-1                          | true                                   | true                                   |

One row per phase, with only the setup that differs between phases; everything else is the same for all phases. Columns are named as in the connection parameters: `pods` is the number of benchmarker pods of the phase, `host_requests_*`/`host_limits_*` are the SUT's resources, `arg_*` its DBMS arguments.

#### Per Connection

| connection                   | phase                    | job                        |   experiment_run |   client |   benchmark_run |   child |   SF |   num_of_queries |   num_of_executions |   time [s] |   Geo Times [s] |   Power@Size [~Q/h] |   Throughput@Size |   tenant_id |
|:-----------------------------|:-------------------------|:---------------------------|-----------------:|---------:|----------------:|--------:|-----:|-----------------:|--------------------:|-----------:|----------------:|--------------------:|------------------:|------------:|
| starrockscluster-1-1-1-1-1   | starrockscluster-1-1-1   | starrockscluster-1-1-1-1   |                1 |        1 |               1 |       1 | 3.00 |               22 |                  44 |         16 |            0.20 |            57348.82 |          29700.00 |          -1 |
| starrockscluster-1-2-1-1-1   | starrockscluster-1-2-1   | starrockscluster-1-2-1-1   |                2 |        1 |               1 |       1 | 3.00 |               22 |                  44 |         18 |            0.23 |            49952.78 |          26400.00 |          -1 |
| starrocksclusters3-1-1-1-1-1 | starrocksclusters3-1-1-1 | starrocksclusters3-1-1-1-1 |                1 |        1 |               1 |       1 | 3.00 |               22 |                  44 |         16 |            0.20 |            57726.78 |          29700.00 |          -1 |
| starrocksclusters3-1-2-1-1-1 | starrocksclusters3-1-2-1 | starrocksclusters3-1-2-1-1 |                2 |        1 |               1 |       1 | 3.00 |               22 |                  44 |         23 |            0.26 |            45046.56 |          20660.87 |          -1 |

#### Per Phase

| DBMS                     | phase                    |   experiment_run |   client |   benchmark_run |   pod_count |   SF |   num_of_queries |   num_of_executions |   time [s] |   Geo Times [s] |   Power@Size [~Q/h] |   Throughput@Size |   tenant_id |
|:-------------------------|:-------------------------|-----------------:|---------:|----------------:|------------:|-----:|-----------------:|--------------------:|-----------:|----------------:|--------------------:|------------------:|------------:|
| starrockscluster-1-1-1   | starrockscluster-1-1-1   |                1 |        1 |               1 |           1 | 3.00 |               22 |                  44 |         16 |            0.20 |            57348.82 |          29700.00 |          -1 |
| starrockscluster-1-2-1   | starrockscluster-1-2-1   |                2 |        1 |               1 |           1 | 3.00 |               22 |                  44 |         18 |            0.23 |            49952.78 |          26400.00 |          -1 |
| starrocksclusters3-1-1-1 | starrocksclusters3-1-1-1 |                1 |        1 |               1 |           1 | 3.00 |               22 |                  44 |         16 |            0.20 |            57726.78 |          29700.00 |          -1 |
| starrocksclusters3-1-2-1 | starrocksclusters3-1-2-1 |                2 |        1 |               1 |           1 | 3.00 |               22 |                  44 |         23 |            0.26 |            45046.56 |          20660.87 |          -1 |

#### Query Completion per Phase

| phase                    |   pods | Pricing Summary Report (TPC-H Q1)   | Minimum Cost Supplier Query (TPC-H Q2)   | Shipping Priority (TPC-H Q3)   | Order Priority Checking Query (TPC-H Q4)   | Local Supplier Volume (TPC-H Q5)   | Forecasting Revenue Change (TPC-H Q6)   | Volume Shipping Query (TPC-H Q7)   | National Market Share (TPC-H Q8)   | Product Type Profit Measure (TPC-H Q9)   | Returned Item Reporting Query (TPC-H Q10)   | Important Stock Identification (TPC-H Q11)   | Shipping Modes and Order Priority (TPC-H Q12)   | Customer Distribution (TPC-H Q13)   | Promotion Effect Query (TPC-H Q14)   | Top Supplier Query (TPC-H Q15)   | Parts/Supplier Relationship (TPC-H Q16)   | Small-Quantity-Order Revenue (TPC-H Q17)   | Large Volume Customer (TPC-H Q18)   | Discounted Revenue (TPC-H Q19)   | Potential Part Promotion (TPC-H Q20)   | Suppliers Who Kept Orders Waiting Query (TPC-H Q21)   | Global Sales Opportunity Query (TPC-H Q22)   | complete   |
|:-------------------------|-------:|:------------------------------------|:-----------------------------------------|:-------------------------------|:-------------------------------------------|:-----------------------------------|:----------------------------------------|:-----------------------------------|:-----------------------------------|:-----------------------------------------|:--------------------------------------------|:---------------------------------------------|:------------------------------------------------|:------------------------------------|:-------------------------------------|:---------------------------------|:------------------------------------------|:-------------------------------------------|:------------------------------------|:---------------------------------|:---------------------------------------|:------------------------------------------------------|:---------------------------------------------|:-----------|
| starrockscluster-1-1-1   |      1 | 1/1                                 | 1/1                                      | 1/1                            | 1/1                                        | 1/1                                | 1/1                                     | 1/1                                | 1/1                                | 1/1                                      | 1/1                                         | 1/1                                          | 1/1                                             | 1/1                                 | 1/1                                  | 1/1                              | 1/1                                       | 1/1                                        | 1/1                                 | 1/1                              | 1/1                                    | 1/1                                                   | 1/1                                          | yes        |
| starrockscluster-1-2-1   |      1 | 1/1                                 | 1/1                                      | 1/1                            | 1/1                                        | 1/1                                | 1/1                                     | 1/1                                | 1/1                                | 1/1                                      | 1/1                                         | 1/1                                          | 1/1                                             | 1/1                                 | 1/1                                  | 1/1                              | 1/1                                       | 1/1                                        | 1/1                                 | 1/1                              | 1/1                                    | 1/1                                                   | 1/1                                          | yes        |
| starrocksclusters3-1-1-1 |      1 | 1/1                                 | 1/1                                      | 1/1                            | 1/1                                        | 1/1                                | 1/1                                     | 1/1                                | 1/1                                | 1/1                                      | 1/1                                         | 1/1                                          | 1/1                                             | 1/1                                 | 1/1                                  | 1/1                              | 1/1                                       | 1/1                                        | 1/1                                 | 1/1                              | 1/1                                    | 1/1                                                   | 1/1                                          | yes        |
| starrocksclusters3-1-2-1 |      1 | 1/1                                 | 1/1                                      | 1/1                            | 1/1                                        | 1/1                                | 1/1                                     | 1/1                                | 1/1                                | 1/1                                      | 1/1                                         | 1/1                                          | 1/1                                             | 1/1                                 | 1/1                                  | 1/1                              | 1/1                                       | 1/1                                        | 1/1                                 | 1/1                              | 1/1                                    | 1/1                                                   | 1/1                                          | yes        |

Pods that completed each query, out of the pods the phase ran (`completed/pods`). Counted per phase, so a failure in one phase does not change another phase's row. `complete` = every pod completed every active query.

### Latency of Timer Execution [ms]
| Queries                                             |   starrockscluster-1-1-1-1-1 |   starrockscluster-1-2-1-1-1 |   starrocksclusters3-1-1-1-1-1 |   starrocksclusters3-1-2-1-1-1 |
|:----------------------------------------------------|-----------------------------:|-----------------------------:|-------------------------------:|-------------------------------:|
| Pricing Summary Report (TPC-H Q1)                   |                       382.95 |                       477.75 |                         382.90 |                        1519.73 |
| Minimum Cost Supplier Query (TPC-H Q2)              |                       225.17 |                       308.44 |                         319.48 |                        1136.29 |
| Shipping Priority (TPC-H Q3)                        |                       240.13 |                       340.06 |                         238.56 |                        1044.18 |
| Order Priority Checking Query (TPC-H Q4)            |                       158.82 |                       197.38 |                         142.92 |                         608.76 |
| Local Supplier Volume (TPC-H Q5)                    |                       272.73 |                       329.56 |                         210.50 |                         248.95 |
| Forecasting Revenue Change (TPC-H Q6)               |                       133.10 |                       143.66 |                          89.93 |                          86.31 |
| Volume Shipping Query (TPC-H Q7)                    |                       252.05 |                       285.64 |                         195.53 |                         247.07 |
| National Market Share (TPC-H Q8)                    |                       270.45 |                       317.85 |                         225.17 |                         263.40 |
| Product Type Profit Measure (TPC-H Q9)              |                       284.76 |                       332.28 |                         264.64 |                         314.25 |
| Returned Item Reporting Query (TPC-H Q10)           |                       192.41 |                       209.03 |                         242.87 |                         178.04 |
| Important Stock Identification (TPC-H Q11)          |                       124.14 |                       147.32 |                         141.30 |                         132.75 |
| Shipping Modes and Order Priority (TPC-H Q12)       |                       142.88 |                       146.15 |                         134.86 |                         126.49 |
| Customer Distribution (TPC-H Q13)                   |                       218.12 |                       260.31 |                         238.17 |                         276.12 |
| Promotion Effect Query (TPC-H Q14)                  |                        97.53 |                       130.67 |                         155.41 |                          90.22 |
| Top Supplier Query (TPC-H Q15)                      |                       148.97 |                       161.18 |                         123.83 |                         151.60 |
| Parts/Supplier Relationship (TPC-H Q16)             |                       193.05 |                       181.63 |                         238.83 |                         175.72 |
| Small-Quantity-Order Revenue (TPC-H Q17)            |                       123.91 |                       134.24 |                         128.49 |                         126.53 |
| Large Volume Customer (TPC-H Q18)                   |                       202.34 |                       206.80 |                         229.24 |                         211.73 |
| Discounted Revenue (TPC-H Q19)                      |                       168.51 |                       187.49 |                         127.56 |                         127.04 |
| Potential Part Promotion (TPC-H Q20)                |                       165.56 |                       180.01 |                         160.69 |                         200.79 |
| Suppliers Who Kept Orders Waiting Query (TPC-H Q21) |                       263.40 |                       301.97 |                         309.93 |                         277.95 |
| Global Sales Opportunity Query (TPC-H Q22)          |                       125.21 |                       129.97 |                         110.78 |                         124.52 |

### Errors (failed queries)

No errors

### Warnings (result mismatch)

No warnings

### Monitoring

### Loading phase: component fe

| DBMS                       |   CPU [CPUs] |   Max CPU |   Max RAM [Gb] |   Max RAM Cached [Gb] |
|:---------------------------|-------------:|----------:|---------------:|----------------------:|
| starrockscluster-1-1-1-1   |        17.71 |      0.11 |           0.74 |                  0.74 |
| starrocksclusters3-1-1-1-1 |        17.37 |      0.13 |           0.85 |                  0.86 |

### Loading phase: component worker

| DBMS                       |   CPU [CPUs] |   Max CPU |   Max RAM [Gb] |   Max RAM Cached [Gb] |
|:---------------------------|-------------:|----------:|---------------:|----------------------:|
| starrockscluster-1-1-1-1   |       156.39 |      2.76 |           3.48 |                  8.35 |
| starrocksclusters3-1-1-1-1 |        98.46 |      2.10 |           3.85 |                  6.95 |

### Benchmarking phase: component fe

| DBMS                       | CPU [CPUs]   |   Max CPU |   Max RAM [Gb] |   Max RAM Cached [Gb] |
|:---------------------------|:-------------|----------:|---------------:|----------------------:|
| starrockscluster-1-1-1-1   | n/a          |      0.03 |           0.78 |                  0.78 |
| starrockscluster-1-2-1-1   | n/a          |      0.30 |           0.81 |                  0.81 |
| starrocksclusters3-1-1-1-1 | n/a          |      0.10 |           0.90 |                  0.90 |
| starrocksclusters3-1-2-1-1 | n/a          |      0.12 |           0.93 |                  0.94 |

### Benchmarking phase: component worker

| DBMS                       | CPU [CPUs]   |   Max CPU |   Max RAM [Gb] |   Max RAM Cached [Gb] |
|:---------------------------|:-------------|----------:|---------------:|----------------------:|
| starrockscluster-1-1-1-1   | n/a          |      1.01 |           3.20 |                 10.24 |
| starrockscluster-1-2-1-1   | n/a          |      0.05 |           0.87 |                  2.38 |
| starrocksclusters3-1-1-1-1 | n/a          |      0.06 |           1.29 |                  3.78 |
| starrocksclusters3-1-2-1-1 | n/a          |      0.08 |           0.95 |                  2.46 |

### Object Storage I/O: Loading phase: component fe

| DBMS                       |   Network Rx [MiB] |   Network Tx [MiB] |   Filesystem Read [MiB] |   Filesystem Write [MiB] |
|:---------------------------|-------------------:|-------------------:|------------------------:|-------------------------:|
| starrocksclusters3-1-1-1-1 |               0.54 |               1.40 |                    0.00 |                     0.92 |

### Object Storage I/O: Loading phase: component worker

| DBMS                       |   Network Rx [MiB] |   Network Tx [MiB] |   Filesystem Read [MiB] |   Filesystem Write [MiB] |   Read from the Local Cache of S3 [MiB] |   S3 Read [MiB] |   S3 Write [MiB] |   S3 Read Requests [count] |   S3 Objects Written [count] |
|:---------------------------|-------------------:|-------------------:|------------------------:|-------------------------:|----------------------------------------:|----------------:|-----------------:|---------------------------:|-----------------------------:|
| starrocksclusters3-1-1-1-1 |            5406.36 |            3156.10 |                    0.00 |                     0.00 |                                    0.03 |            0.03 |           904.01 |                      42.00 |                       268.00 |

### Object Storage I/O: Benchmarking phase: component fe

| DBMS                       | Network Rx [MiB]   | Network Tx [MiB]   | Filesystem Read [MiB]   | Filesystem Write [MiB]   |
|:---------------------------|:-------------------|:-------------------|:------------------------|:-------------------------|
| starrocksclusters3-1-1-1-1 | n/a                | n/a                | n/a                     | n/a                      |
| starrocksclusters3-1-2-1-1 | n/a                | n/a                | n/a                     | n/a                      |

### Object Storage I/O: Benchmarking phase: component worker

| DBMS                       | Network Rx [MiB]   | Network Tx [MiB]   | Filesystem Read [MiB]   | Filesystem Write [MiB]   |   Read from the Local Cache of S3 [MiB] |   S3 Read [MiB] |   S3 Write [MiB] |   S3 Read Requests [count] |   S3 Objects Written [count] |
|:---------------------------|:-------------------|:-------------------|:------------------------|:-------------------------|----------------------------------------:|----------------:|-----------------:|---------------------------:|-----------------------------:|
| starrocksclusters3-1-1-1-1 | n/a                | n/a                | n/a                     | n/a                      |                                  124.53 |            0.07 |             0.00 |                       2.00 |                         0.00 |
| starrocksclusters3-1-2-1-1 | n/a                | n/a                | n/a                     | n/a                      |                                   58.58 |          327.29 |             0.07 |                     380.00 |                         8.00 |

### Application Metrics

#### Loading phase: component worker

| DBMS                       |   Queries [queries/s] |   Failed Queries [count] |   Query Latency, 99th Percentile [ms] |   Rows Read [rows/s] |   Data Read [MiB/s] |
|:---------------------------|----------------------:|-------------------------:|--------------------------------------:|---------------------:|--------------------:|
| starrockscluster-1-1-1-1   |                  0.07 |                     0.00 |                                230.00 |                 0.25 |                0.00 |
| starrocksclusters3-1-1-1-1 |                  0.14 |                     0.00 |                                341.00 |                 0.02 |                0.00 |

#### Benchmarking phase: component worker

| DBMS                       |   Queries [queries/s] |   Failed Queries [count] |   Query Latency, 99th Percentile [ms] |   Rows Read [rows/s] |   Data Read [MiB/s] |
|:---------------------------|----------------------:|-------------------------:|--------------------------------------:|---------------------:|--------------------:|
| starrockscluster-1-1-1-1   |                  0.09 |                     0.00 |                                354.00 |           1265378.18 |               11.61 |
| starrockscluster-1-2-1-1   |                  0.02 |                     0.00 |                                 41.00 |            963632.89 |               21.33 |
| starrocksclusters3-1-1-1-1 |                  0.14 |                     0.00 |                                428.00 |            501372.10 |                8.47 |
| starrocksclusters3-1-2-1-1 |                  0.12 |                     0.00 |                               2695.00 |             92538.01 |                2.15 |

### Tests
* TEST passed: Loading measured in this experiment
* TEST passed: Data parameters as requested
* TEST passed: Init scripts without errors
* TEST passed: Loader pods without errors
* TEST passed: Loading completed without failures
* TEST passed: No SUT container restarts
* TEST skipped: SUT data survived container restarts (no restarts)
* TEST passed: SUT pods not replaced
* TEST passed: Host information complete
* TEST passed: Loading phase: component fe contains no 0 or NaN in CPU [CPUs]
* TEST passed: Loading phase: component worker contains no 0 or NaN in CPU [CPUs]
* TEST skipped: Benchmarking phase: component fe contains 0 or NaN in CPU [CPUs] (phase shorter than monitoring scrape interval)
* TEST skipped: Benchmarking phase: component worker contains 0 or NaN in CPU [CPUs] (phase shorter than monitoring scrape interval)
* TEST passed: Monitoring returned data
* TEST passed: All expected metrics present (447 metric files)
* TEST passed: No monitoring metrics missing
* TEST passed: Geo Times [s] contains no 0 or NaN
* TEST passed: Power@Size [~Q/h] contains no 0 or NaN
* TEST passed: Throughput@Size contains no 0 or NaN
* TEST passed: No SQL errors
* TEST passed: No SQL warnings
* TEST passed: No reconnects of the benchmarker
* TEST passed: All active queries counted in the totals
* TEST skipped: EXPLAIN captured for every active query (-se/--store-explain not used)
* TEST passed: Workflow as planned
* TEST passed: Results of all benchmarker pods
* TEST passed: Benchmarker pods without errors

Test successful!
```

</details>

### Number of Compute Nodes

The compute nodes hold no data, so a bucket can be used with another number of them.
Without `-rsr`, this run finds the data of the run above, which was loaded with 3 compute nodes:

```bash
bexhoma tpch \
  -dbms StarRocksClusterS3 \
  -sf 3 \
  -xqr 2 \
  -nc 1 \
  -ne 1 \
  -nlp 8 \
  -nw 2 \
  -xdt \
  -m \
  -ma \
  -ms $BEXHOMA_MS \
  -mse 1 \
  -lc 16 \
  -lr 64Gi \
  -rc 16 \
  -rr 64Gi \
  -rss 50Gi \
  -rst $BEXHOMA_STORAGE_CLASS \
  -rnn $BEXHOMA_NODE_SUT -rnl $BEXHOMA_NODE_LOAD -rnb $BEXHOMA_NODE_BENCHMARK \
  -rnw $BEXHOMA_NODES_WORKER \
  -ks no \
  run &>$LOG_DIR/docs_tpch_starrocksclusters3_nw2.log
```

* The client pod drops the compute nodes of the earlier run from the catalog. StarRocks then spreads the tablets over the nodes of this run without moving data. The client pod waits for that, at most 2 minutes, since a new node has no tablets at first and would take no part in the queries.
* The loading times in the results are those of the run that loaded the data.
* The number of tablets is chosen at loading time (`-xddl buckets=auto`). With more compute nodes than tablets of a table, some of the nodes have nothing to scan.
* All other clusters refuse a volume that was loaded with another number of workers.

<details>
<summary>Show <a href="https://github.com/Beuth-Erdelt/Benchmark-Experiment-Host-Manager/blob/master/logs_tests/docs_tpch_starrocksclusters3_nw2_summary.md" target="_blank" rel="noopener">docs_tpch_starrocksclusters3_nw2.log</a></summary>

```markdown
## Show Summary

### Workload
TPC-H Queries SF=3
* Type: tpch
* Duration: 441s 
* Code: 1798626681
* This includes the reading queries of TPC-H.
* This experiment compares run time and resource consumption of TPC-H queries in different DBMS.
  * TPC-H (SF=3) data is loaded and benchmark is executed.
  * Query ordering is Q1 - Q22.
  * All instances use the same query parameters.
  * Timeout per query is 1800.
  * Data transfer volume per query is also measured.
  * Load durability is relaxed (-xld; restored after the load).
  * Experiment uses bexhoma version 0.15.0.
  * System metrics are monitored by a cluster-wide installation for the SUT.
  * Application metrics are monitored by sidecar containers.
  * Experiment is limited to DBMS ['StarRocksClusterS3'].
  * Import is handled by 8 processes (pods).
  * Loading is fixed to cl-worker38.
  * Benchmarking is fixed to cl-worker38.
  * SUT is fixed to cl-worker36.
  * Workers are fixed to cl-worker36, cl-worker37, cl-worker29.
  * Each query is repeated 2 times.
  * Database is persisted to disk of type nvme and size 50Gi.
  * Loading is tested with [1] threads, split into [8] pods.
  * Benchmarking is tested with [1] threads, split into [1] pods.
  * Benchmarking is run as [1] times the number of benchmarking pods.
  * Experiment is run once.
  * Maximum DBMS per experiment is 1.
  * Experiment is stopped and removed from the cluster at the first failed test (-ff).
  * Loading of a configuration is aborted when its SUT and loading pods stay idle (below 0.05 CPUs) for 15 minutes.
  * Distributed DBMS uses 2 worker nodes, 0 replicas and 0 shards per node.
  * SUT requests 16 CPU and 64Gi RAM. CPU limit is 16. RAM limit is 64Gi.
  * Object store is ceph.

### Connections
* starrocksclusters3-1-1-1-1-1 uses docker image starrocks/fe-ubuntu:4.1.8
  * RAM:2164173156352
  * CPU:INTEL(R) XEON(R) PLATINUM 8570
  * Cores:224
  * host:6.8.0-147-generic
  * node:cl-worker36
  * disk:750338
  * datadisk:1
  * volume_size:974M
  * volume_used:24K
  * cpu_list:0-223
  * requests_cpu:16
  * requests_memory:64Gi
  * limits_cpu:16
  * limits_memory:64Gi
  * fe 0
    * RAM:1081853997056
    * CPU:Intel(R) Xeon(R) Gold 6438Y+
    * Cores:128
    * host:6.8.0-137-generic
    * node:cl-worker37
    * disk:475164
    * datadisk:3
    * volume_size:9.8G
    * volume_used:2.3M
    * cpu_list:0-127
  * worker 0
    * RAM:1081853997056
    * CPU:Intel(R) Xeon(R) Gold 6438Y+
    * Cores:128
    * host:6.8.0-137-generic
    * node:cl-worker37
    * disk:475164
    * datadisk:44
    * volume_size:49G
    * volume_used:44M
    * cpu_list:0-127
  * worker 1
    * RAM:1081742733312
    * CPU:AMD EPYC 7502 32-Core Processor
    * Cores:128
    * host:6.8.0-146-generic
    * node:cl-worker29
    * disk:664859
    * datadisk:44
    * volume_size:49G
    * volume_used:45M
    * cpu_list:0-127
  * resources_total: 33.25 CPU, 132.5 GiB RAM requested in 4 pods
    * fe: 1 x, 1.0 CPU, 4.0 GiB RAM
    * worker: 2 x, 32.0 CPU, 128.0 GiB RAM
    * sut: 1 x, 0.25 CPU, 0.5 GiB RAM
  * eval_parameters
    * code:1798626681
    * BEXHOMA_WORKERS:2

### Object Storage
* StarRocksClusterS3-1-1
  * store: ceph
  * source: claim
  * endpoint: rook-ceph-rgw-object-store.rook-ceph.svc:80
  * region: us-east-1
  * path_style: True
  * bucket: bexhoma-1d539b7c-499c-4f55-ab7d-f151a2cbaf1c
  * prefix: data
  * pair: 0dbccb74a4b14fb8
  * reused: True
  * after loading: 383 objects, 948842725 bytes

### Reused Storage
* loading skipped, loading times inherited from an earlier experiment: StarRocksClusterS3-1

### Data Parameters of Reused Volumes
* StarRocksClusterS3-1: DDL values of the volume: table_type=duplicate, sort_orders=key, sort_lineitem=key, partition_orders=none, partition_lineitem=none, buckets=auto, compression=lz4, replication_num=default, colocate_orders=off, colocate_part=off, bloom_lineitem=off, bloom_orders=off, bloom_partsupp=off
* StarRocksClusterS3-1: loading values of the volume: script=Schema, indexing=Checks

### SUT Container Restarts
* bexhoma-sut-starrocksclusters3-1-1798626681-75b8889b44-kvsh2: 0
* bx-fe-sc3-nvme-ceph-tpch-3-0: 0
* bx-w-sc3-nvme-ceph-tpch-3-0: 0
* bx-w-sc3-nvme-ceph-tpch-3-1: 0

### Workflow

#### Actual

* DBMS StarRocksClusterS3-1 - Experiment 1 Client 1: tpch (1 pods)

#### Planned

* DBMS StarRocksClusterS3-1 - Experiment 1 Client 1: tpch (1 pods)

### Loading

#### Per Run

| DBMS                   |   experiment_run |   SF |   time_load |   time_preload |   time_generate |   time_ingest |   time_postload |   loading_pods |   threads | tenant_id   | type_tenants   |   num_tenants | vol_tenants   |   Throughput [SF/h] | loading_inherited   |
|:-----------------------|-----------------:|-----:|------------:|---------------:|----------------:|--------------:|----------------:|---------------:|----------:|:------------|:---------------|--------------:|:--------------|--------------------:|:--------------------|
| StarRocksClusterS3-1-1 |                1 |    3 |       81.00 |          25.00 |           19.00 |         18.00 |           19.00 |              0 |         0 |             | None           |             0 | False         |              133.33 | True                |

### Benchmarking

#### Phase Factors

| phase                    | configuration        |
|:-------------------------|:---------------------|
| starrocksclusters3-1-1-1 | StarRocksClusterS3-1 |

One row per phase, with only the setup that differs between phases; everything else is the same for all phases. Columns are named as in the connection parameters: `pods` is the number of benchmarker pods of the phase, `host_requests_*`/`host_limits_*` are the SUT's resources, `arg_*` its DBMS arguments.

#### Per Connection

| connection                   | phase                    | job                        |   experiment_run |   client |   benchmark_run |   child |   SF |   num_of_queries |   num_of_executions |   time [s] |   Geo Times [s] |   Power@Size [~Q/h] |   Throughput@Size |   tenant_id |
|:-----------------------------|:-------------------------|:---------------------------|-----------------:|---------:|----------------:|--------:|-----:|-----------------:|--------------------:|-----------:|----------------:|--------------------:|------------------:|------------:|
| starrocksclusters3-1-1-1-1-1 | starrocksclusters3-1-1-1 | starrocksclusters3-1-1-1-1 |                1 |        1 |               1 |       1 | 3.00 |               22 |                  44 |         25 |            0.27 |            43088.83 |          19008.00 |          -1 |

#### Per Phase

| DBMS                     | phase                    |   experiment_run |   client |   benchmark_run |   pod_count |   SF |   num_of_queries |   num_of_executions |   time [s] |   Geo Times [s] |   Power@Size [~Q/h] |   Throughput@Size |   tenant_id |
|:-------------------------|:-------------------------|-----------------:|---------:|----------------:|------------:|-----:|-----------------:|--------------------:|-----------:|----------------:|--------------------:|------------------:|------------:|
| starrocksclusters3-1-1-1 | starrocksclusters3-1-1-1 |                1 |        1 |               1 |           1 | 3.00 |               22 |                  44 |         25 |            0.27 |            43088.83 |          19008.00 |          -1 |

#### Query Completion per Phase

| phase                    |   pods | Pricing Summary Report (TPC-H Q1)   | Minimum Cost Supplier Query (TPC-H Q2)   | Shipping Priority (TPC-H Q3)   | Order Priority Checking Query (TPC-H Q4)   | Local Supplier Volume (TPC-H Q5)   | Forecasting Revenue Change (TPC-H Q6)   | Volume Shipping Query (TPC-H Q7)   | National Market Share (TPC-H Q8)   | Product Type Profit Measure (TPC-H Q9)   | Returned Item Reporting Query (TPC-H Q10)   | Important Stock Identification (TPC-H Q11)   | Shipping Modes and Order Priority (TPC-H Q12)   | Customer Distribution (TPC-H Q13)   | Promotion Effect Query (TPC-H Q14)   | Top Supplier Query (TPC-H Q15)   | Parts/Supplier Relationship (TPC-H Q16)   | Small-Quantity-Order Revenue (TPC-H Q17)   | Large Volume Customer (TPC-H Q18)   | Discounted Revenue (TPC-H Q19)   | Potential Part Promotion (TPC-H Q20)   | Suppliers Who Kept Orders Waiting Query (TPC-H Q21)   | Global Sales Opportunity Query (TPC-H Q22)   | complete   |
|:-------------------------|-------:|:------------------------------------|:-----------------------------------------|:-------------------------------|:-------------------------------------------|:-----------------------------------|:----------------------------------------|:-----------------------------------|:-----------------------------------|:-----------------------------------------|:--------------------------------------------|:---------------------------------------------|:------------------------------------------------|:------------------------------------|:-------------------------------------|:---------------------------------|:------------------------------------------|:-------------------------------------------|:------------------------------------|:---------------------------------|:---------------------------------------|:------------------------------------------------------|:---------------------------------------------|:-----------|
| starrocksclusters3-1-1-1 |      1 | 1/1                                 | 1/1                                      | 1/1                            | 1/1                                        | 1/1                                | 1/1                                     | 1/1                                | 1/1                                | 1/1                                      | 1/1                                         | 1/1                                          | 1/1                                             | 1/1                                 | 1/1                                  | 1/1                              | 1/1                                       | 1/1                                        | 1/1                                 | 1/1                              | 1/1                                    | 1/1                                                   | 1/1                                          | yes        |

Pods that completed each query, out of the pods the phase ran (`completed/pods`). Counted per phase, so a failure in one phase does not change another phase's row. `complete` = every pod completed every active query.

### Latency of Timer Execution [ms]
| Queries                                             |   starrocksclusters3-1-1-1-1-1 |
|:----------------------------------------------------|-------------------------------:|
| Pricing Summary Report (TPC-H Q1)                   |                        1896.60 |
| Minimum Cost Supplier Query (TPC-H Q2)              |                         971.55 |
| Shipping Priority (TPC-H Q3)                        |                        1319.39 |
| Order Priority Checking Query (TPC-H Q4)            |                         577.38 |
| Local Supplier Volume (TPC-H Q5)                    |                         266.13 |
| Forecasting Revenue Change (TPC-H Q6)               |                         100.00 |
| Volume Shipping Query (TPC-H Q7)                    |                         282.05 |
| National Market Share (TPC-H Q8)                    |                         282.70 |
| Product Type Profit Measure (TPC-H Q9)              |                         376.21 |
| Returned Item Reporting Query (TPC-H Q10)           |                         202.81 |
| Important Stock Identification (TPC-H Q11)          |                         148.07 |
| Shipping Modes and Order Priority (TPC-H Q12)       |                         130.60 |
| Customer Distribution (TPC-H Q13)                   |                         229.06 |
| Promotion Effect Query (TPC-H Q14)                  |                          98.88 |
| Top Supplier Query (TPC-H Q15)                      |                         150.32 |
| Parts/Supplier Relationship (TPC-H Q16)             |                         209.46 |
| Small-Quantity-Order Revenue (TPC-H Q17)            |                         119.99 |
| Large Volume Customer (TPC-H Q18)                   |                         211.23 |
| Discounted Revenue (TPC-H Q19)                      |                         130.07 |
| Potential Part Promotion (TPC-H Q20)                |                         172.00 |
| Suppliers Who Kept Orders Waiting Query (TPC-H Q21) |                         261.86 |
| Global Sales Opportunity Query (TPC-H Q22)          |                         129.28 |

### Errors (failed queries)

No errors

### Warnings (result mismatch)

No warnings

### Monitoring

### Benchmarking phase: component fe

| DBMS                       | CPU [CPUs]   |   Max CPU |   Max RAM [Gb] |   Max RAM Cached [Gb] |
|:---------------------------|:-------------|----------:|---------------:|----------------------:|
| starrocksclusters3-1-1-1-1 | n/a          |      0.10 |           0.81 |                  0.82 |

### Benchmarking phase: component worker

| DBMS                       | CPU [CPUs]   |   Max CPU |   Max RAM [Gb] |   Max RAM Cached [Gb] |
|:---------------------------|:-------------|----------:|---------------:|----------------------:|
| starrocksclusters3-1-1-1-1 | n/a          |      0.23 |           1.21 |                  2.41 |

### Object Storage I/O: Benchmarking phase: component fe

| DBMS                       | Network Rx [MiB]   | Network Tx [MiB]   | Filesystem Read [MiB]   | Filesystem Write [MiB]   |
|:---------------------------|:-------------------|:-------------------|:------------------------|:-------------------------|
| starrocksclusters3-1-1-1-1 | n/a                | n/a                | n/a                     | n/a                      |

### Object Storage I/O: Benchmarking phase: component worker

| DBMS                       | Network Rx [MiB]   | Network Tx [MiB]   | Filesystem Read [MiB]   | Filesystem Write [MiB]   |   Read from the Local Cache of S3 [MiB] |   S3 Read [MiB] |   S3 Write [MiB] |   S3 Read Requests [count] |   S3 Objects Written [count] |
|:---------------------------|:-------------------|:-------------------|:------------------------|:-------------------------|----------------------------------------:|----------------:|-----------------:|---------------------------:|-----------------------------:|
| starrocksclusters3-1-1-1-1 | n/a                | n/a                | n/a                     | n/a                      |                                    0.00 |            0.00 |             0.00 |                       0.00 |                         0.00 |

### Application Metrics

#### Benchmarking phase: component worker

| DBMS                       |   Queries [queries/s] |   Failed Queries [count] |   Query Latency, 99th Percentile [ms] |   Rows Read [rows/s] |   Data Read [MiB/s] |
|:---------------------------|----------------------:|-------------------------:|--------------------------------------:|---------------------:|--------------------:|
| starrocksclusters3-1-1-1-1 |                  0.08 |                     0.00 |                                 64.00 |                 1.68 |                0.00 |

### Tests
* TEST skipped: Loading measured in this experiment (storage reused, loading times inherited: StarRocksClusterS3-1)
* TEST passed: Data parameters as requested
* TEST passed: Init scripts without errors
* TEST passed: Loading completed without failures
* TEST passed: No SUT container restarts
* TEST skipped: SUT data survived container restarts (no restarts)
* TEST passed: SUT pods not replaced
* TEST passed: Host information complete
* TEST skipped: Benchmarking phase: component fe contains 0 or NaN in CPU [CPUs] (phase shorter than monitoring scrape interval)
* TEST skipped: Benchmarking phase: component worker contains 0 or NaN in CPU [CPUs] (phase shorter than monitoring scrape interval)
* TEST passed: Monitoring returned data
* TEST passed: All expected metrics present (83 metric files)
* TEST passed: No monitoring metrics missing
* TEST passed: Geo Times [s] contains no 0 or NaN
* TEST passed: Power@Size [~Q/h] contains no 0 or NaN
* TEST passed: Throughput@Size contains no 0 or NaN
* TEST passed: No SQL errors
* TEST passed: No SQL warnings
* TEST passed: No reconnects of the benchmarker
* TEST passed: All active queries counted in the totals
* TEST skipped: EXPLAIN captured for every active query (-se/--store-explain not used)
* TEST passed: Workflow as planned
* TEST passed: Results of all benchmarker pods
* TEST passed: Benchmarker pods without errors

Test successful!
```

</details>

### Cache Size of the Compute Nodes

The cache takes up to 10 GiB on each compute node.
`--set` changes the size (one experiment per value), and `0` makes queries bypass the cache:

```bash
bexhoma tpch \
  -dbms StarRocksClusterS3 \
  -sf 3 \
  -xqr 2 \
  -nc 1 \
  -ne 1 \
  -nlp 8 \
  -nw 3 \
  --set 'statefulset[bexhoma-worker].container[dbms].env.BEXHOMA_S3_CACHE_SIZE=0' \
  -xdt \
  -m \
  -ma \
  -ms $BEXHOMA_MS \
  -mse 1 \
  -lc 16 \
  -lr 64Gi \
  -rc 16 \
  -rr 64Gi \
  -rsr \
  -rss 50Gi \
  -rst $BEXHOMA_STORAGE_CLASS \
  -rnn $BEXHOMA_NODE_SUT -rnl $BEXHOMA_NODE_LOAD -rnb $BEXHOMA_NODE_BENCHMARK \
  -rnw $BEXHOMA_NODES_WORKER \
  -ks no \
  run &>$LOG_DIR/docs_tpch_starrocksclusters3_nocache.log
```

<details>
<summary>Show <a href="https://github.com/Beuth-Erdelt/Benchmark-Experiment-Host-Manager/blob/master/logs_tests/docs_tpch_starrocksclusters3_nocache_summary.md" target="_blank" rel="noopener">docs_tpch_starrocksclusters3_nocache.log</a></summary>

```markdown
## Show Summary

### Workload
TPC-H Queries SF=3
* Type: tpch
* Duration: 678s 
* Code: 1798627213
* This includes the reading queries of TPC-H.
* This experiment compares run time and resource consumption of TPC-H queries in different DBMS.
  * TPC-H (SF=3) data is loaded and benchmark is executed.
  * Query ordering is Q1 - Q22.
  * All instances use the same query parameters.
  * Timeout per query is 1800.
  * Data transfer volume per query is also measured.
  * Load durability is relaxed (-xld; restored after the load).
  * Experiment uses bexhoma version 0.15.0.
  * System metrics are monitored by a cluster-wide installation for the SUT.
  * Application metrics are monitored by sidecar containers.
  * Experiment is limited to DBMS ['StarRocksClusterS3'].
  * Import is handled by 8 processes (pods).
  * Loading is fixed to cl-worker38.
  * Benchmarking is fixed to cl-worker38.
  * SUT is fixed to cl-worker36.
  * Workers are fixed to cl-worker36, cl-worker37, cl-worker29.
  * Each query is repeated 2 times.
  * Database is persisted to disk of type nvme and size 50Gi. Persistent storage is removed at experiment start.
  * Loading is tested with [1] threads, split into [8] pods.
  * Benchmarking is tested with [1] threads, split into [1] pods.
  * Benchmarking is run as [1] times the number of benchmarking pods.
  * Experiment is run once.
  * Maximum DBMS per experiment is 1.
  * Experiment is stopped and removed from the cluster at the first failed test (-ff).
  * Loading of a configuration is aborted when its SUT and loading pods stay idle (below 0.05 CPUs) for 15 minutes.
  * Deployment parameter overrides: [({'kind': 'statefulset', 'workload': 'bexhoma-worker', 'config': '', 'container': 'dbms', 'param': 'env.BEXHOMA_S3_CACHE_SIZE', 'target': 'container'}, '0')].
  * Distributed DBMS uses 3 worker nodes, 0 replicas and 0 shards per node.
  * SUT requests 16 CPU and 64Gi RAM. CPU limit is 16. RAM limit is 64Gi.
  * Object store is ceph.

### Connections
* starrocksclusters3-1-1-1-1-1 uses docker image starrocks/fe-ubuntu:4.1.8
  * RAM:2164173156352
  * CPU:INTEL(R) XEON(R) PLATINUM 8570
  * Cores:224
  * host:6.8.0-147-generic
  * node:cl-worker36
  * disk:750877
  * datadisk:1
  * volume_size:974M
  * volume_used:24K
  * cpu_list:0-223
  * requests_cpu:16
  * requests_memory:64Gi
  * limits_cpu:16
  * limits_memory:64Gi
  * fe 0
    * RAM:1081853997056
    * CPU:Intel(R) Xeon(R) Gold 6438Y+
    * Cores:128
    * host:6.8.0-137-generic
    * node:cl-worker37
    * disk:475180
    * datadisk:1
    * volume_size:9.8G
    * volume_used:980K
    * cpu_list:0-127
  * worker 0
    * RAM:1081853997056
    * CPU:Intel(R) Xeon(R) Gold 6438Y+
    * Cores:128
    * host:6.8.0-137-generic
    * node:cl-worker37
    * disk:475180
    * datadisk:44
    * volume_size:49G
    * volume_used:44M
    * cpu_list:0-127
  * worker 1
    * RAM:1081742733312
    * CPU:AMD EPYC 7502 32-Core Processor
    * Cores:128
    * host:6.8.0-146-generic
    * node:cl-worker29
    * disk:664864
    * datadisk:44
    * volume_size:49G
    * volume_used:44M
    * cpu_list:0-127
  * worker 2
    * RAM:2164173156352
    * CPU:INTEL(R) XEON(R) PLATINUM 8570
    * Cores:224
    * host:6.8.0-147-generic
    * node:cl-worker36
    * disk:750877
    * datadisk:44
    * volume_size:49G
    * volume_used:44M
    * cpu_list:0-223
  * resources_total: 49.25 CPU, 196.5 GiB RAM requested in 5 pods
    * fe: 1 x, 1.0 CPU, 4.0 GiB RAM
    * worker: 3 x, 48.0 CPU, 192.0 GiB RAM
    * sut: 1 x, 0.25 CPU, 0.5 GiB RAM
  * load_durability: relaxed
  * eval_parameters
    * code:1798627213
    * BEXHOMA_WORKERS:3

### Object Storage
* StarRocksClusterS3-1-1
  * store: ceph
  * source: claim
  * endpoint: rook-ceph-rgw-object-store.rook-ceph.svc:80
  * region: us-east-1
  * path_style: True
  * bucket: bexhoma-972187a8-2961-4063-8e88-d605b38b6f93
  * prefix: data
  * pair: 063e54b225814ffb
  * reused: False
  * after loading: 284 objects, 947837073 bytes

### Ingestion
* StarRocksClusterS3-1: 50 of 50 units ok

### SUT Container Restarts
* bexhoma-sut-starrocksclusters3-1-1798627213-6946cf6b5-t89xk: 0
* bx-fe-sc3-nvme-ceph-tpch-3-0: 0
* bx-w-sc3-nvme-ceph-tpch-3-0: 0
* bx-w-sc3-nvme-ceph-tpch-3-1: 0
* bx-w-sc3-nvme-ceph-tpch-3-2: 0

### Workflow

#### Actual

* DBMS StarRocksClusterS3-1 - Experiment 1 Client 1: tpch (1 pods)

#### Planned

* DBMS StarRocksClusterS3-1 - Experiment 1 Client 1: tpch (1 pods)

### Loading

#### Per Run

| DBMS                   |   experiment_run |   SF |   time_load |   time_preload |   time_generate |   time_ingest |   time_postload |   loading_pods |   threads | tenant_id   | type_tenants   |   num_tenants | vol_tenants   |   Throughput [SF/h] | loading_inherited   |
|:-----------------------|-----------------:|-----:|------------:|---------------:|----------------:|--------------:|----------------:|---------------:|----------:|:------------|:---------------|--------------:|:--------------|--------------------:|:--------------------|
| StarRocksClusterS3-1-1 |                1 |    3 |       63.00 |          12.00 |           23.00 |         18.00 |           10.00 |              8 |         0 |             | None           |             0 | False         |              171.43 | False               |

### Benchmarking

#### Phase Factors

| phase                    | configuration        |
|:-------------------------|:---------------------|
| starrocksclusters3-1-1-1 | StarRocksClusterS3-1 |

One row per phase, with only the setup that differs between phases; everything else is the same for all phases. Columns are named as in the connection parameters: `pods` is the number of benchmarker pods of the phase, `host_requests_*`/`host_limits_*` are the SUT's resources, `arg_*` its DBMS arguments.

#### Per Connection

| connection                   | phase                    | job                        |   experiment_run |   client |   benchmark_run |   child |   SF |   num_of_queries |   num_of_executions |   time [s] |   Geo Times [s] |   Power@Size [~Q/h] |   Throughput@Size |   tenant_id |
|:-----------------------------|:-------------------------|:---------------------------|-----------------:|---------:|----------------:|--------:|-----:|-----------------:|--------------------:|-----------:|----------------:|--------------------:|------------------:|------------:|
| starrocksclusters3-1-1-1-1-1 | starrocksclusters3-1-1-1 | starrocksclusters3-1-1-1-1 |                1 |        1 |               1 |       1 | 3.00 |               22 |                  44 |         62 |            1.06 |            10493.77 |           7664.52 |          -1 |

#### Per Phase

| DBMS                     | phase                    |   experiment_run |   client |   benchmark_run |   pod_count |   SF |   num_of_queries |   num_of_executions |   time [s] |   Geo Times [s] |   Power@Size [~Q/h] |   Throughput@Size |   tenant_id |
|:-------------------------|:-------------------------|-----------------:|---------:|----------------:|------------:|-----:|-----------------:|--------------------:|-----------:|----------------:|--------------------:|------------------:|------------:|
| starrocksclusters3-1-1-1 | starrocksclusters3-1-1-1 |                1 |        1 |               1 |           1 | 3.00 |               22 |                  44 |         62 |            1.06 |            10493.77 |           7664.52 |          -1 |

#### Query Completion per Phase

| phase                    |   pods | Pricing Summary Report (TPC-H Q1)   | Minimum Cost Supplier Query (TPC-H Q2)   | Shipping Priority (TPC-H Q3)   | Order Priority Checking Query (TPC-H Q4)   | Local Supplier Volume (TPC-H Q5)   | Forecasting Revenue Change (TPC-H Q6)   | Volume Shipping Query (TPC-H Q7)   | National Market Share (TPC-H Q8)   | Product Type Profit Measure (TPC-H Q9)   | Returned Item Reporting Query (TPC-H Q10)   | Important Stock Identification (TPC-H Q11)   | Shipping Modes and Order Priority (TPC-H Q12)   | Customer Distribution (TPC-H Q13)   | Promotion Effect Query (TPC-H Q14)   | Top Supplier Query (TPC-H Q15)   | Parts/Supplier Relationship (TPC-H Q16)   | Small-Quantity-Order Revenue (TPC-H Q17)   | Large Volume Customer (TPC-H Q18)   | Discounted Revenue (TPC-H Q19)   | Potential Part Promotion (TPC-H Q20)   | Suppliers Who Kept Orders Waiting Query (TPC-H Q21)   | Global Sales Opportunity Query (TPC-H Q22)   | complete   |
|:-------------------------|-------:|:------------------------------------|:-----------------------------------------|:-------------------------------|:-------------------------------------------|:-----------------------------------|:----------------------------------------|:-----------------------------------|:-----------------------------------|:-----------------------------------------|:--------------------------------------------|:---------------------------------------------|:------------------------------------------------|:------------------------------------|:-------------------------------------|:---------------------------------|:------------------------------------------|:-------------------------------------------|:------------------------------------|:---------------------------------|:---------------------------------------|:------------------------------------------------------|:---------------------------------------------|:-----------|
| starrocksclusters3-1-1-1 |      1 | 1/1                                 | 1/1                                      | 1/1                            | 1/1                                        | 1/1                                | 1/1                                     | 1/1                                | 1/1                                | 1/1                                      | 1/1                                         | 1/1                                          | 1/1                                             | 1/1                                 | 1/1                                  | 1/1                              | 1/1                                       | 1/1                                        | 1/1                                 | 1/1                              | 1/1                                    | 1/1                                                   | 1/1                                          | yes        |

Pods that completed each query, out of the pods the phase ran (`completed/pods`). Counted per phase, so a failure in one phase does not change another phase's row. `complete` = every pod completed every active query.

### Latency of Timer Execution [ms]
| Queries                                             |   starrocksclusters3-1-1-1-1-1 |
|:----------------------------------------------------|-------------------------------:|
| Pricing Summary Report (TPC-H Q1)                   |                        3387.45 |
| Minimum Cost Supplier Query (TPC-H Q2)              |                        2330.80 |
| Shipping Priority (TPC-H Q3)                        |                        3362.31 |
| Order Priority Checking Query (TPC-H Q4)            |                        1942.47 |
| Local Supplier Volume (TPC-H Q5)                    |                        1808.74 |
| Forecasting Revenue Change (TPC-H Q6)               |                         855.67 |
| Volume Shipping Query (TPC-H Q7)                    |                        1204.78 |
| National Market Share (TPC-H Q8)                    |                        1336.36 |
| Product Type Profit Measure (TPC-H Q9)              |                        1018.73 |
| Returned Item Reporting Query (TPC-H Q10)           |                        1505.88 |
| Important Stock Identification (TPC-H Q11)          |                        1072.60 |
| Shipping Modes and Order Priority (TPC-H Q12)       |                        1448.48 |
| Customer Distribution (TPC-H Q13)                   |                        1206.22 |
| Promotion Effect Query (TPC-H Q14)                  |                         420.41 |
| Top Supplier Query (TPC-H Q15)                      |                         351.92 |
| Parts/Supplier Relationship (TPC-H Q16)             |                         770.21 |
| Small-Quantity-Order Revenue (TPC-H Q17)            |                         415.46 |
| Large Volume Customer (TPC-H Q18)                   |                         654.96 |
| Discounted Revenue (TPC-H Q19)                      |                         769.51 |
| Potential Part Promotion (TPC-H Q20)                |                         391.11 |
| Suppliers Who Kept Orders Waiting Query (TPC-H Q21) |                        1036.94 |
| Global Sales Opportunity Query (TPC-H Q22)          |                         526.72 |

### Errors (failed queries)

No errors

### Warnings (result mismatch)

No warnings

### Monitoring

### Loading phase: component fe

| DBMS                       |   CPU [CPUs] |   Max CPU |   Max RAM [Gb] |   Max RAM Cached [Gb] |
|:---------------------------|-------------:|----------:|---------------:|----------------------:|
| starrocksclusters3-1-1-1-1 |        19.65 |      0.20 |           0.83 |                  0.83 |

### Loading phase: component worker

| DBMS                       |   CPU [CPUs] |   Max CPU |   Max RAM [Gb] |   Max RAM Cached [Gb] |
|:---------------------------|-------------:|----------:|---------------:|----------------------:|
| starrocksclusters3-1-1-1-1 |       108.25 |      2.49 |           2.04 |                  4.67 |

### Benchmarking phase: component fe

| DBMS                       |   CPU [CPUs] |   Max CPU |   Max RAM [Gb] |   Max RAM Cached [Gb] |
|:---------------------------|-------------:|----------:|---------------:|----------------------:|
| starrocksclusters3-1-1-1-1 |        20.62 |      0.36 |           0.99 |                  1.00 |

### Benchmarking phase: component worker

| DBMS                       |   CPU [CPUs] |   Max CPU |   Max RAM [Gb] |   Max RAM Cached [Gb] |
|:---------------------------|-------------:|----------:|---------------:|----------------------:|
| starrocksclusters3-1-1-1-1 |       105.53 |      2.38 |           3.83 |                  5.84 |

### Object Storage I/O: Loading phase: component fe

| DBMS                       |   Network Rx [MiB] |   Network Tx [MiB] |   Filesystem Read [MiB] |   Filesystem Write [MiB] |
|:---------------------------|-------------------:|-------------------:|------------------------:|-------------------------:|
| starrocksclusters3-1-1-1-1 |               0.54 |               1.34 |                    0.00 |                     1.11 |

### Object Storage I/O: Loading phase: component worker

| DBMS                       |   Network Rx [MiB] |   Network Tx [MiB] |   Filesystem Read [MiB] |   Filesystem Write [MiB] |   Read from the Local Cache of S3 [MiB] |   S3 Read [MiB] |   S3 Write [MiB] |   S3 Read Requests [count] |   S3 Objects Written [count] |
|:---------------------------|-------------------:|-------------------:|------------------------:|-------------------------:|----------------------------------------:|----------------:|-----------------:|---------------------------:|-----------------------------:|
| starrocksclusters3-1-1-1-1 |            5379.16 |            3127.45 |                    0.00 |                     0.00 |                                    0.00 |            0.04 |           903.94 |                      47.00 |                       263.00 |

### Object Storage I/O: Benchmarking phase: component fe

| DBMS                       |   Network Rx [MiB] |   Network Tx [MiB] |   Filesystem Read [MiB] |   Filesystem Write [MiB] |
|:---------------------------|-------------------:|-------------------:|------------------------:|-------------------------:|
| starrocksclusters3-1-1-1-1 |               0.61 |               3.97 |                    0.00 |                     0.21 |

### Object Storage I/O: Benchmarking phase: component worker

| DBMS                       |   Network Rx [MiB] |   Network Tx [MiB] |   Filesystem Read [MiB] |   Filesystem Write [MiB] |   Read from the Local Cache of S3 [MiB] |   S3 Read [MiB] |   S3 Write [MiB] |   S3 Read Requests [count] |   S3 Objects Written [count] |
|:---------------------------|-------------------:|-------------------:|------------------------:|-------------------------:|----------------------------------------:|----------------:|-----------------:|---------------------------:|-----------------------------:|
| starrocksclusters3-1-1-1-1 |            6992.76 |             142.86 |                    0.00 |                     0.00 |                                    0.00 |         9001.78 |             0.06 |                   11466.00 |                        16.00 |

### Application Metrics

#### Loading phase: component worker

| DBMS                       |   Queries [queries/s] |   Failed Queries [count] |   Query Latency, 99th Percentile [ms] |   Rows Read [rows/s] |   Data Read [MiB/s] |
|:---------------------------|----------------------:|-------------------------:|--------------------------------------:|---------------------:|--------------------:|
| starrocksclusters3-1-1-1-1 |                  0.16 |                     0.00 |                                312.00 |                 0.00 |                0.00 |

#### Benchmarking phase: component worker

| DBMS                       |   Queries [queries/s] |   Failed Queries [count] |   Query Latency, 99th Percentile [ms] |   Rows Read [rows/s] |   Data Read [MiB/s] |
|:---------------------------|----------------------:|-------------------------:|--------------------------------------:|---------------------:|--------------------:|
| starrocksclusters3-1-1-1-1 |                  0.10 |                     0.00 |                               6130.00 |           1785915.20 |               31.98 |

### Tests
* TEST passed: Loading measured in this experiment
* TEST passed: Data parameters as requested
* TEST passed: Init scripts without errors
* TEST passed: Loader pods without errors
* TEST passed: Loading completed without failures
* TEST passed: No SUT container restarts
* TEST skipped: SUT data survived container restarts (no restarts)
* TEST passed: SUT pods not replaced
* TEST passed: Host information complete
* TEST passed: Loading phase: component fe contains no 0 or NaN in CPU [CPUs]
* TEST passed: Loading phase: component worker contains no 0 or NaN in CPU [CPUs]
* TEST passed: Benchmarking phase: component fe contains no 0 or NaN in CPU [CPUs]
* TEST passed: Benchmarking phase: component worker contains no 0 or NaN in CPU [CPUs]
* TEST passed: Monitoring returned data
* TEST passed: All expected metrics present (166 metric files)
* TEST passed: No monitoring metrics missing
* TEST passed: Geo Times [s] contains no 0 or NaN
* TEST passed: Power@Size [~Q/h] contains no 0 or NaN
* TEST passed: Throughput@Size contains no 0 or NaN
* TEST passed: No SQL errors
* TEST passed: No SQL warnings
* TEST passed: No reconnects of the benchmarker
* TEST passed: All active queries counted in the totals
* TEST skipped: EXPLAIN captured for every active query (-se/--store-explain not used)
* TEST passed: Workflow as planned
* TEST passed: Results of all benchmarker pods
* TEST passed: Benchmarker pods without errors

Test successful!
```

</details>

### SSB and ClickBench on the Shared-Data Cluster

```bash
bexhoma ssb \
  -dbms StarRocksClusterS3 \
  -sf 3 \
  -xqr 2 \
  -nc 1 \
  -ne 1 \
  -nlp 8 \
  -nw 3 \
  -xdt \
  -m \
  -ma \
  -ms $BEXHOMA_MS \
  -lc 16 \
  -lr 64Gi \
  -rc 16 \
  -rr 64Gi \
  -rsr \
  -rss 50Gi \
  -rst $BEXHOMA_STORAGE_CLASS \
  -rnn $BEXHOMA_NODE_SUT -rnl $BEXHOMA_NODE_LOAD -rnb $BEXHOMA_NODE_BENCHMARK \
  -rnw $BEXHOMA_NODES_WORKER \
  -ks no \
  run &>$LOG_DIR/docs_ssb_starrocksclusters3.log
```

<details>
<summary>Show <a href="https://github.com/Beuth-Erdelt/Benchmark-Experiment-Host-Manager/blob/master/logs_tests/docs_ssb_starrocksclusters3_summary.md" target="_blank" rel="noopener">docs_ssb_starrocksclusters3.log</a></summary>

```markdown
## Show Summary

### Workload
SSB Queries SF=3
* Type: ssb
* Duration: 1448s 
* Code: 1798624077
* This includes the 13 queries of the Star Schema Benchmark (O'Neil et al., revision 3, 2009) with the constants of the specification (Q2.3: brand 'MFGR#2239', as used by ClickHouse and Doris; the specification's text and SQL disagree there).
* This experiment compares run time and resource consumption of SSB queries in different DBMS.
  * Schema is the star schema (-xsv normal).
  * SSB (SF=3) data is loaded and benchmark is executed.
  * Queries use the constants of the specification (-xqv spec).
  * Query ordering is Q1.1 - Q4.3.
  * Timeout per query is 1800.
  * Data transfer volume per query is also measured.
  * Load durability is relaxed (-xld; restored after the load).
  * Experiment uses bexhoma version 0.15.0.
  * System metrics are monitored by a cluster-wide installation for the SUT.
  * Application metrics are monitored by sidecar containers.
  * Experiment is limited to DBMS ['StarRocksCluster', 'StarRocksClusterS3'].
  * Import is handled by 8 processes (pods).
  * Loading is fixed to cl-worker38.
  * Benchmarking is fixed to cl-worker38.
  * SUT is fixed to cl-worker36.
  * Workers are fixed to cl-worker36, cl-worker37, cl-worker29.
  * Each query is repeated 2 times.
  * Database is persisted to disk of type nvme and size 50Gi. Persistent storage is removed at experiment start.
  * Loading is tested with [1] threads, split into [8] pods.
  * Benchmarking is tested with [1] threads, split into [1] pods.
  * Benchmarking is run as [1] times the number of benchmarking pods.
  * Experiment is run once.
  * Maximum DBMS per experiment is 1.
  * Experiment is stopped and removed from the cluster at the first failed test (-ff).
  * Loading of a configuration is aborted when its SUT and loading pods stay idle (below 0.05 CPUs) for 15 minutes.
  * Distributed DBMS uses 3 worker nodes, 0 replicas and 0 shards per node.
  * SUT requests 16 CPU and 64Gi RAM. CPU limit is 16. RAM limit is 64Gi.
  * Object store is ceph.

### Connections
* starrockscluster-1-1-1-1-1 uses docker image starrocks/fe-ubuntu:4.1.8
  * RAM:2164173156352
  * CPU:INTEL(R) XEON(R) PLATINUM 8570
  * Cores:224
  * host:6.8.0-147-generic
  * node:cl-worker36
  * disk:751845
  * cpu_list:0-223
  * requests_cpu:16
  * requests_memory:64Gi
  * limits_cpu:16
  * limits_memory:64Gi
  * fe 0
    * RAM:1081853997056
    * CPU:Intel(R) Xeon(R) Gold 6438Y+
    * Cores:128
    * host:6.8.0-137-generic
    * node:cl-worker37
    * disk:476179
    * datadisk:1
    * volume_size:9.8G
    * volume_used:700K
    * cpu_list:0-127
  * worker 0
    * RAM:1081853997056
    * CPU:Intel(R) Xeon(R) Gold 6438Y+
    * Cores:128
    * host:6.8.0-137-generic
    * node:cl-worker37
    * disk:476179
    * datadisk:1972
    * volume_size:49G
    * volume_used:2.0G
    * cpu_list:0-127
  * worker 1
    * RAM:1081742733312
    * CPU:AMD EPYC 7502 32-Core Processor
    * Cores:128
    * host:6.8.0-146-generic
    * node:cl-worker29
    * disk:665882
    * datadisk:1972
    * volume_size:49G
    * volume_used:2.0G
    * cpu_list:0-127
  * worker 2
    * RAM:2164173156352
    * CPU:INTEL(R) XEON(R) PLATINUM 8570
    * Cores:224
    * host:6.8.0-147-generic
    * node:cl-worker36
    * disk:751846
    * datadisk:1972
    * volume_size:49G
    * volume_used:2.0G
    * cpu_list:0-223
  * resources_total: 49.25 CPU, 196.5 GiB RAM requested in 5 pods
    * fe: 1 x, 1.0 CPU, 4.0 GiB RAM
    * worker: 3 x, 48.0 CPU, 192.0 GiB RAM
    * sut: 1 x, 0.25 CPU, 0.5 GiB RAM
  * load_durability: relaxed
  * eval_parameters
    * code:1798624077
    * BEXHOMA_WORKERS:3
* starrocksclusters3-1-1-1-1-1 uses docker image starrocks/fe-ubuntu:4.1.8
  * RAM:2164173156352
  * CPU:INTEL(R) XEON(R) PLATINUM 8570
  * Cores:224
  * host:6.8.0-147-generic
  * node:cl-worker36
  * disk:752561
  * datadisk:1
  * volume_size:974M
  * volume_used:24K
  * cpu_list:0-223
  * requests_cpu:16
  * requests_memory:64Gi
  * limits_cpu:16
  * limits_memory:64Gi
  * fe 0
    * RAM:1081853997056
    * CPU:Intel(R) Xeon(R) Gold 6438Y+
    * Cores:128
    * host:6.8.0-137-generic
    * node:cl-worker37
    * disk:476181
    * datadisk:1
    * volume_size:9.8G
    * volume_used:820K
    * cpu_list:0-127
  * worker 0
    * RAM:2164173156352
    * CPU:INTEL(R) XEON(R) PLATINUM 8570
    * Cores:224
    * host:6.8.0-147-generic
    * node:cl-worker36
    * disk:752561
    * datadisk:202
    * volume_size:49G
    * volume_used:202M
    * cpu_list:0-223
  * worker 1
    * RAM:1081742733312
    * CPU:AMD EPYC 7502 32-Core Processor
    * Cores:128
    * host:6.8.0-146-generic
    * node:cl-worker29
    * disk:665882
    * datadisk:177
    * volume_size:49G
    * volume_used:177M
    * cpu_list:0-127
  * worker 2
    * RAM:1081853997056
    * CPU:Intel(R) Xeon(R) Gold 6438Y+
    * Cores:128
    * host:6.8.0-137-generic
    * node:cl-worker37
    * disk:476181
    * datadisk:176
    * volume_size:49G
    * volume_used:176M
    * cpu_list:0-127
  * resources_total: 49.25 CPU, 196.5 GiB RAM requested in 5 pods
    * fe: 1 x, 1.0 CPU, 4.0 GiB RAM
    * worker: 3 x, 48.0 CPU, 192.0 GiB RAM
    * sut: 1 x, 0.25 CPU, 0.5 GiB RAM
  * load_durability: relaxed
  * eval_parameters
    * code:1798624077
    * BEXHOMA_WORKERS:3

### Object Storage
* StarRocksClusterS3-1-1
  * store: ceph
  * source: claim
  * endpoint: rook-ceph-rgw-object-store.rook-ceph.svc:80
  * region: us-east-1
  * path_style: True
  * bucket: bexhoma-9fed283d-04ff-4697-a651-3683847947ee
  * prefix: data
  * pair: 80f65c40b7674256
  * reused: False
  * after loading: 120 objects, 443376174 bytes

### Ingestion
* StarRocksCluster-1: 12 of 12 units ok
* StarRocksClusterS3-1: 12 of 12 units ok

### SUT Container Restarts
* bexhoma-sut-starrockscluster-1-1798624077-65fb74cd85-6dqx2: 0
* bx-fe-src-nvme-ssb-3-0: 0
* bx-w-src-nvme-ssb-3-0: 0
* bx-w-src-nvme-ssb-3-1: 0
* bx-w-src-nvme-ssb-3-2: 0
* bexhoma-sut-starrocksclusters3-1-1798624077-d766b9b48-tltz7: 0
* bx-fe-sc3-nvme-ceph-ssb-3-0: 0
* bx-w-sc3-nvme-ceph-ssb-3-0: 0
* bx-w-sc3-nvme-ceph-ssb-3-1: 0
* bx-w-sc3-nvme-ceph-ssb-3-2: 0

### Workflow

#### Actual

* DBMS StarRocksCluster-1 - Experiment 1 Client 1: ssb (1 pods)
* DBMS StarRocksClusterS3-1 - Experiment 1 Client 1: ssb (1 pods)

#### Planned

* DBMS StarRocksCluster-1 - Experiment 1 Client 1: ssb (1 pods)
* DBMS StarRocksClusterS3-1 - Experiment 1 Client 1: ssb (1 pods)

### Loading

#### Per Run

| DBMS                   |   experiment_run |   SF |   time_load |   time_preload |   time_generate |   time_ingest |   time_postload |   loading_pods |   threads | tenant_id   | type_tenants   |   num_tenants | vol_tenants   |   Throughput [SF/h] | loading_inherited   |
|:-----------------------|-----------------:|-----:|------------:|---------------:|----------------:|--------------:|----------------:|---------------:|----------:|:------------|:---------------|--------------:|:--------------|--------------------:|:--------------------|
| StarRocksCluster-1-1   |                1 |    3 |      101.00 |          14.00 |           37.00 |          8.00 |           42.00 |              8 |         0 |             | None           |             0 | False         |              106.93 | False               |
| StarRocksClusterS3-1-1 |                1 |    3 |       44.00 |          17.00 |            6.00 |         11.00 |           10.00 |              8 |         0 |             | None           |             0 | False         |              245.45 | False               |

### Benchmarking

#### Phase Factors

| phase                    | configuration        | sut_parameters_BEXHOMA_WORKER_LIST                                                                                                                          | sut_parameters_BEXHOMA_WORKER_LIST_SPACE                                                                                                                    | sut_parameters_BEXHOMA_WORKER_NAME   | sut_parameters_BEXHOMA_WORKER_SERVICE   | sut_parameters_BEXHOMA_WORKER_FIRST                 | sut_parameters_STATEFULSET_NAME   | sut_parameters_BEXHOMA_STORE_NAME   | sut_parameters_BEXHOMA_STORE_SERVICE   | sut_parameters_BEXHOMA_STORE_FIRST                          | sut_parameters_BEXHOMA_STORE_LIST                                                                                                                                                   | sut_parameters_BEXHOMA_FE_LIST                        | sut_parameters_BEXHOMA_FE_LIST_SPACE                  | sut_parameters_BEXHOMA_FE_NAME   | sut_parameters_BEXHOMA_FE_SERVICE   | sut_storage_storageConfiguration   | sut_parameters_BEXHOMA_S3_ENDPOINT                 | sut_parameters_BEXHOMA_S3_REGION   | sut_parameters_BEXHOMA_S3_PATH_STYLE   | sut_parameters_BEXHOMA_S3_TLS_VERIFY   |
|:-------------------------|:---------------------|:------------------------------------------------------------------------------------------------------------------------------------------------------------|:------------------------------------------------------------------------------------------------------------------------------------------------------------|:-------------------------------------|:----------------------------------------|:----------------------------------------------------|:----------------------------------|:------------------------------------|:---------------------------------------|:------------------------------------------------------------|:------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|:------------------------------------------------------|:------------------------------------------------------|:---------------------------------|:------------------------------------|:-----------------------------------|:---------------------------------------------------|:-----------------------------------|:---------------------------------------|:---------------------------------------|
| starrockscluster-1-1-1   | StarRocksCluster-1   | bx-w-src-nvme-ssb-3-0.bx-w-src-nvme-ssb-3,bx-w-src-nvme-ssb-3-1.bx-w-src-nvme-ssb-3,bx-w-src-nvme-ssb-3-2.bx-w-src-nvme-ssb-3                               | bx-w-src-nvme-ssb-3-0.bx-w-src-nvme-ssb-3 bx-w-src-nvme-ssb-3-1.bx-w-src-nvme-ssb-3 bx-w-src-nvme-ssb-3-2.bx-w-src-nvme-ssb-3                               | bx-w-src-nvme-ssb-3                  | bx-w-src-nvme-ssb-3                     | bx-w-src-nvme-ssb-3-0.bx-w-src-nvme-ssb-3           | bx-w-src-nvme-ssb-3               | bx-store-src-nvme-ssb-3             | bx-store-src-nvme-ssb-3                | bx-store-src-nvme-ssb-3-0.bx-store-src-nvme-ssb-3           | bx-store-src-nvme-ssb-3-0.bx-store-src-nvme-ssb-3,bx-store-src-nvme-ssb-3-1.bx-store-src-nvme-ssb-3,bx-store-src-nvme-ssb-3-2.bx-store-src-nvme-ssb-3                               | bx-fe-src-nvme-ssb-3-0.bx-fe-src-nvme-ssb-3           | bx-fe-src-nvme-ssb-3-0.bx-fe-src-nvme-ssb-3           | bx-fe-src-nvme-ssb-3             | bx-fe-src-nvme-ssb-3                | starrockscluster                   | nan                                                | nan                                | nan                                    | nan                                    |
| starrocksclusters3-1-1-1 | StarRocksClusterS3-1 | bx-w-sc3-nvme-ceph-ssb-3-0.bx-w-sc3-nvme-ceph-ssb-3,bx-w-sc3-nvme-ceph-ssb-3-1.bx-w-sc3-nvme-ceph-ssb-3,bx-w-sc3-nvme-ceph-ssb-3-2.bx-w-sc3-nvme-ceph-ssb-3 | bx-w-sc3-nvme-ceph-ssb-3-0.bx-w-sc3-nvme-ceph-ssb-3 bx-w-sc3-nvme-ceph-ssb-3-1.bx-w-sc3-nvme-ceph-ssb-3 bx-w-sc3-nvme-ceph-ssb-3-2.bx-w-sc3-nvme-ceph-ssb-3 | bx-w-sc3-nvme-ceph-ssb-3             | bx-w-sc3-nvme-ceph-ssb-3                | bx-w-sc3-nvme-ceph-ssb-3-0.bx-w-sc3-nvme-ceph-ssb-3 | bx-w-sc3-nvme-ceph-ssb-3          | bx-store-sc3-nvme-ceph-ssb-3        | bx-store-sc3-nvme-ceph-ssb-3           | bx-store-sc3-nvme-ceph-ssb-3-0.bx-store-sc3-nvme-ceph-ssb-3 | bx-store-sc3-nvme-ceph-ssb-3-0.bx-store-sc3-nvme-ceph-ssb-3,bx-store-sc3-nvme-ceph-ssb-3-1.bx-store-sc3-nvme-ceph-ssb-3,bx-store-sc3-nvme-ceph-ssb-3-2.bx-store-sc3-nvme-ceph-ssb-3 | bx-fe-sc3-nvme-ceph-ssb-3-0.bx-fe-sc3-nvme-ceph-ssb-3 | bx-fe-sc3-nvme-ceph-ssb-3-0.bx-fe-sc3-nvme-ceph-ssb-3 | bx-fe-sc3-nvme-ceph-ssb-3        | bx-fe-sc3-nvme-ceph-ssb-3           | starrocksclusters3                 | http://rook-ceph-rgw-object-store.rook-ceph.svc:80 | us-east-1                          | true                                   | true                                   |

One row per phase, with only the setup that differs between phases; everything else is the same for all phases. Columns are named as in the connection parameters: `pods` is the number of benchmarker pods of the phase, `host_requests_*`/`host_limits_*` are the SUT's resources, `arg_*` its DBMS arguments.

#### Per Connection

| connection                   | phase                    | job                        |   experiment_run |   client |   benchmark_run |   child |   SF |   num_of_queries |   num_of_executions |   time [s] |   Geo Times [s] |   Power@Size [~Q/h] |   Throughput@Size |   tenant_id |
|:-----------------------------|:-------------------------|:---------------------------|-----------------:|---------:|----------------:|--------:|-----:|-----------------:|--------------------:|-----------:|----------------:|--------------------:|------------------:|------------:|
| starrockscluster-1-1-1-1-1   | starrockscluster-1-1-1   | starrockscluster-1-1-1-1   |                1 |        1 |               1 |       1 | 3.00 |               13 |                  26 |          7 |            0.15 |            71556.16 |          40114.29 |          -1 |
| starrocksclusters3-1-1-1-1-1 | starrocksclusters3-1-1-1 | starrocksclusters3-1-1-1-1 |                1 |        1 |               1 |       1 | 3.00 |               13 |                  26 |          6 |            0.16 |            70783.16 |          46800.00 |          -1 |

#### Per Phase

| DBMS                     | phase                    |   experiment_run |   client |   benchmark_run |   pod_count |   SF |   num_of_queries |   num_of_executions |   time [s] |   Geo Times [s] |   Power@Size [~Q/h] |   Throughput@Size |   tenant_id |
|:-------------------------|:-------------------------|-----------------:|---------:|----------------:|------------:|-----:|-----------------:|--------------------:|-----------:|----------------:|--------------------:|------------------:|------------:|
| starrockscluster-1-1-1   | starrockscluster-1-1-1   |                1 |        1 |               1 |           1 | 3.00 |               13 |                  26 |          7 |            0.15 |            71556.16 |          40114.29 |          -1 |
| starrocksclusters3-1-1-1 | starrocksclusters3-1-1-1 |                1 |        1 |               1 |           1 | 3.00 |               13 |                  26 |          6 |            0.16 |            70783.16 |          46800.00 |          -1 |

#### Query Completion per Phase

| phase                    |   pods | Q1.1: Revenue increase from eliminating discounts in a year (SSB Q1.1)   | Q1.2: Revenue increase from eliminating discounts in a month (SSB Q1.2)   | Q1.3: Revenue increase from eliminating discounts in a week (SSB Q1.3)   | Q2.1: Revenue by year and brand for a product category and supplier region (SSB Q2.1)   | Q2.2: Revenue by year and brand for a brand range and supplier region (SSB Q2.2)   | Q2.3: Revenue by year for one brand and supplier region (SSB Q2.3)   | Q3.1: Revenue by customer and supplier nation and year within a region (SSB Q3.1)   | Q3.2: Revenue by customer and supplier city and year within a nation (SSB Q3.2)   | Q3.3: Revenue by customer and supplier city and year for two cities (SSB Q3.3)   | Q3.4: Revenue by customer and supplier city for two cities in one month (SSB Q3.4)   | Q4.1: Profit by year and customer nation for a region and two manufacturers (SSB Q4.1)   | Q4.2: Profit by year, supplier nation and category for two years (SSB Q4.2)   | Q4.3: Profit by year, supplier city and brand for a nation and category (SSB Q4.3)   | complete   |
|:-------------------------|-------:|:-------------------------------------------------------------------------|:--------------------------------------------------------------------------|:-------------------------------------------------------------------------|:----------------------------------------------------------------------------------------|:-----------------------------------------------------------------------------------|:---------------------------------------------------------------------|:------------------------------------------------------------------------------------|:----------------------------------------------------------------------------------|:---------------------------------------------------------------------------------|:-------------------------------------------------------------------------------------|:-----------------------------------------------------------------------------------------|:------------------------------------------------------------------------------|:-------------------------------------------------------------------------------------|:-----------|
| starrockscluster-1-1-1   |      1 | 1/1                                                                      | 1/1                                                                       | 1/1                                                                      | 1/1                                                                                     | 1/1                                                                                | 1/1                                                                  | 1/1                                                                                 | 1/1                                                                               | 1/1                                                                              | 1/1                                                                                  | 1/1                                                                                      | 1/1                                                                           | 1/1                                                                                  | yes        |
| starrocksclusters3-1-1-1 |      1 | 1/1                                                                      | 1/1                                                                       | 1/1                                                                      | 1/1                                                                                     | 1/1                                                                                | 1/1                                                                  | 1/1                                                                                 | 1/1                                                                               | 1/1                                                                              | 1/1                                                                                  | 1/1                                                                                      | 1/1                                                                           | 1/1                                                                                  | yes        |

Pods that completed each query, out of the pods the phase ran (`completed/pods`). Counted per phase, so a failure in one phase does not change another phase's row. `complete` = every pod completed every active query.

### Latency of Timer Execution [ms]
| Queries                                                                                |   starrockscluster-1-1-1-1-1 |   starrocksclusters3-1-1-1-1-1 |
|:---------------------------------------------------------------------------------------|-----------------------------:|-------------------------------:|
| Q1.1: Revenue increase from eliminating discounts in a year (SSB Q1.1)                 |                       177.27 |                         240.90 |
| Q1.2: Revenue increase from eliminating discounts in a month (SSB Q1.2)                |                        84.74 |                          88.53 |
| Q1.3: Revenue increase from eliminating discounts in a week (SSB Q1.3)                 |                        80.33 |                          80.32 |
| Q2.1: Revenue by year and brand for a product category and supplier region (SSB Q2.1)  |                       234.81 |                         235.78 |
| Q2.2: Revenue by year and brand for a brand range and supplier region (SSB Q2.2)       |                       195.51 |                         165.69 |
| Q2.3: Revenue by year for one brand and supplier region (SSB Q2.3)                     |                       173.11 |                         162.51 |
| Q3.1: Revenue by customer and supplier nation and year within a region (SSB Q3.1)      |                       171.41 |                         167.83 |
| Q3.2: Revenue by customer and supplier city and year within a nation (SSB Q3.2)        |                       165.66 |                         168.08 |
| Q3.3: Revenue by customer and supplier city and year for two cities (SSB Q3.3)         |                       140.45 |                         149.93 |
| Q3.4: Revenue by customer and supplier city for two cities in one month (SSB Q3.4)     |                       104.50 |                         101.45 |
| Q4.1: Profit by year and customer nation for a region and two manufacturers (SSB Q4.1) |                       220.74 |                         215.13 |
| Q4.2: Profit by year, supplier nation and category for two years (SSB Q4.2)            |                       162.59 |                         164.30 |
| Q4.3: Profit by year, supplier city and brand for a nation and category (SSB Q4.3)     |                       147.06 |                         147.27 |

### Errors (failed queries)

No errors

### Warnings (result mismatch)

No warnings

### Monitoring

### Loading phase: component fe

| DBMS                       |   CPU [CPUs] |   Max CPU |   Max RAM [Gb] |   Max RAM Cached [Gb] |
|:---------------------------|-------------:|----------:|---------------:|----------------------:|
| starrockscluster-1-1-1-1   |        15.53 |      0.13 |           0.70 |                  0.70 |
| starrocksclusters3-1-1-1-1 |        12.87 |      0.13 |           0.82 |                  0.82 |

### Loading phase: component worker

| DBMS                       |   CPU [CPUs] |   Max CPU |   Max RAM [Gb] |   Max RAM Cached [Gb] |
|:---------------------------|-------------:|----------:|---------------:|----------------------:|
| starrockscluster-1-1-1-1   |        87.60 |      2.23 |           2.12 |                  5.93 |
| starrocksclusters3-1-1-1-1 |        59.33 |      1.61 |           1.36 |                  3.33 |

### Benchmarking phase: component fe

| DBMS                       | CPU [CPUs]   |   Max CPU |   Max RAM [Gb] |   Max RAM Cached [Gb] |
|:---------------------------|:-------------|----------:|---------------:|----------------------:|
| starrockscluster-1-1-1-1   | n/a          |      0.03 |           0.73 |                  0.73 |
| starrocksclusters3-1-1-1-1 | n/a          |      0.05 |           0.84 |                  0.84 |

### Benchmarking phase: component worker

| DBMS                       | CPU [CPUs]   |   Max CPU |   Max RAM [Gb] |   Max RAM Cached [Gb] |
|:---------------------------|:-------------|----------:|---------------:|----------------------:|
| starrockscluster-1-1-1-1   | n/a          |      0.06 |           1.36 |                  5.32 |
| starrocksclusters3-1-1-1-1 | n/a          |      0.07 |           1.36 |                  3.32 |

### Object Storage I/O: Loading phase: component fe

| DBMS                       |   Network Rx [MiB] |   Network Tx [MiB] |   Filesystem Read [MiB] |   Filesystem Write [MiB] |
|:---------------------------|-------------------:|-------------------:|------------------------:|-------------------------:|
| starrocksclusters3-1-1-1-1 |               0.48 |               1.11 |                    0.00 |                     0.54 |

### Object Storage I/O: Loading phase: component worker

| DBMS                       |   Network Rx [MiB] |   Network Tx [MiB] |   Filesystem Read [MiB] |   Filesystem Write [MiB] |   Read from the Local Cache of S3 [MiB] |   S3 Read [MiB] |   S3 Write [MiB] |   S3 Read Requests [count] |   S3 Objects Written [count] |
|:---------------------------|-------------------:|-------------------:|------------------------:|-------------------------:|----------------------------------------:|----------------:|-----------------:|---------------------------:|-----------------------------:|
| starrocksclusters3-1-1-1-1 |            2795.72 |            1461.91 |                    0.00 |                     0.00 |                                    0.04 |            0.03 |           422.80 |                      38.00 |                        99.00 |

### Object Storage I/O: Benchmarking phase: component fe

| DBMS                       | Network Rx [MiB]   | Network Tx [MiB]   | Filesystem Read [MiB]   | Filesystem Write [MiB]   |
|:---------------------------|:-------------------|:-------------------|:------------------------|:-------------------------|
| starrocksclusters3-1-1-1-1 | n/a                | n/a                | n/a                     | n/a                      |

### Object Storage I/O: Benchmarking phase: component worker

| DBMS                       | Network Rx [MiB]   | Network Tx [MiB]   | Filesystem Read [MiB]   | Filesystem Write [MiB]   |   Read from the Local Cache of S3 [MiB] |   S3 Read [MiB] |   S3 Write [MiB] |   S3 Read Requests [count] |   S3 Objects Written [count] |
|:---------------------------|:-------------------|:-------------------|:------------------------|:-------------------------|----------------------------------------:|----------------:|-----------------:|---------------------------:|-----------------------------:|
| starrocksclusters3-1-1-1-1 | n/a                | n/a                | n/a                     | n/a                      |                                    0.00 |            0.00 |             0.00 |                       0.00 |                         0.00 |

### Application Metrics

#### Loading phase: component worker

| DBMS                       |   Queries [queries/s] |   Failed Queries [count] |   Query Latency, 99th Percentile [ms] |   Rows Read [rows/s] |   Data Read [MiB/s] |
|:---------------------------|----------------------:|-------------------------:|--------------------------------------:|---------------------:|--------------------:|
| starrockscluster-1-1-1-1   |                  0.06 |                     0.00 |                                200.00 |                 0.13 |                0.00 |
| starrocksclusters3-1-1-1-1 |                  0.14 |                     0.00 |                                217.00 |                 0.04 |                0.00 |

#### Benchmarking phase: component worker

| DBMS                       |   Queries [queries/s] |   Failed Queries [count] |   Query Latency, 99th Percentile [ms] |   Rows Read [rows/s] |   Data Read [MiB/s] |
|:---------------------------|----------------------:|-------------------------:|--------------------------------------:|---------------------:|--------------------:|
| starrockscluster-1-1-1-1   |                  0.01 |                     0.00 |                                 72.00 |                 0.35 |                0.00 |
| starrocksclusters3-1-1-1-1 |                  0.02 |                     0.00 |                                115.00 |                 0.13 |                0.00 |

### Tests
* TEST passed: Loading measured in this experiment
* TEST passed: Data parameters as requested
* TEST passed: Init scripts without errors
* TEST passed: Loader pods without errors
* TEST passed: Loading completed without failures
* TEST passed: No SUT container restarts
* TEST skipped: SUT data survived container restarts (no restarts)
* TEST passed: SUT pods not replaced
* TEST passed: Host information complete
* TEST passed: Loading phase: component fe contains no 0 or NaN in CPU [CPUs]
* TEST passed: Loading phase: component worker contains no 0 or NaN in CPU [CPUs]
* TEST skipped: Benchmarking phase: component fe contains 0 or NaN in CPU [CPUs] (phase shorter than monitoring scrape interval)
* TEST skipped: Benchmarking phase: component worker contains 0 or NaN in CPU [CPUs] (phase shorter than monitoring scrape interval)
* TEST passed: Monitoring returned data
* TEST passed: All expected metrics present (298 metric files)
* TEST passed: No monitoring metrics missing
* TEST passed: Geo Times [s] contains no 0 or NaN
* TEST passed: Power@Size [~Q/h] contains no 0 or NaN
* TEST passed: Throughput@Size contains no 0 or NaN
* TEST passed: No SQL errors
* TEST passed: No SQL warnings
* TEST passed: No reconnects of the benchmarker
* TEST passed: All active queries counted in the totals
* TEST skipped: EXPLAIN captured for every active query (-se/--store-explain not used)
* TEST passed: Workflow as planned
* TEST passed: Results of all benchmarker pods
* TEST passed: Benchmarker pods without errors

Test successful!
```

</details>

```bash
bexhoma clickbench \
  -dbms StarRocksClusterS3 \
  -xrows 10000000 \
  -xqr 3 \
  -nlp 4 \
  -nw 3 \
  -m \
  -ma \
  -ms $BEXHOMA_MS \
  -lc 16 \
  -lr 64Gi \
  -rc 16 \
  -rr 64Gi \
  -rsr \
  -rss 50Gi \
  -rst $BEXHOMA_STORAGE_CLASS \
  -rnn $BEXHOMA_NODE_SUT -rnl $BEXHOMA_NODE_LOAD -rnb $BEXHOMA_NODE_BENCHMARK \
  -rnw $BEXHOMA_NODES_WORKER \
  -ks no \
  run &>$LOG_DIR/docs_clickbench_starrocksclusters3.log
```

<details>
<summary>Show <a href="https://github.com/Beuth-Erdelt/Benchmark-Experiment-Host-Manager/blob/master/logs_tests/docs_clickbench_starrocksclusters3_summary.md" target="_blank" rel="noopener">docs_clickbench_starrocksclusters3.log</a></summary>

```markdown
## Show Summary

### Workload
ClickBench Queries (10,000,000 rows of hits)
* Type: clickbench
* Duration: 3359s 
* Code: 1798631159
* This includes the 43 queries of ClickBench (https://github.com/ClickHouse/ClickBench) on the table hits, with the constants of upstream ClickBench. Each query runs three times: run 1, and the hot run = the smaller of runs 2 and 3.
* This experiment compares run time and resource consumption of the ClickBench queries in different DBMS.
  * Data is the hits table of ClickBench, downloaded by the generator (URL and SHA-256 in its log).
  * Import is limited to the first 10,000,000 rows (-xrows).
  * ClickBench data is loaded and benchmark is executed.
  * Queries use the constants of upstream ClickBench (-xqv fixed).
  * Each query runs 3 times in one stream (upstream: 3). Run 1 is the first run of a query; the hot run is the smaller of runs 2 and 3. No caches are dropped before run 1.
  * Timeout per query is 1800.
  * Load durability is relaxed (-xld; restored after the load).
  * Experiment uses bexhoma version 0.15.0.
  * System metrics are monitored by a cluster-wide installation for the SUT.
  * Application metrics are monitored by sidecar containers.
  * Experiment is limited to DBMS ['StarRocksCluster', 'StarRocksClusterS3'].
  * Import is handled by 4 processes (pods).
  * Loading is fixed to cl-worker38.
  * Benchmarking is fixed to cl-worker38.
  * SUT is fixed to cl-worker36.
  * Workers are fixed to cl-worker36, cl-worker37, cl-worker29.
  * Each query is repeated 3 times.
  * Database is persisted to disk of type nvme and size 50Gi. Persistent storage is removed at experiment start.
  * Loading is tested with [1] threads, split into [4] pods.
  * Benchmarking is tested with [1] threads, split into [1] pods.
  * Benchmarking is run as [1] times the number of benchmarking pods.
  * Experiment is run once.
  * Maximum DBMS per experiment is 1.
  * Experiment is stopped and removed from the cluster at the first failed test (-ff).
  * Loading of a configuration is aborted when its SUT and loading pods stay idle (below 0.05 CPUs) for 15 minutes.
  * Distributed DBMS uses 3 worker nodes, 0 replicas and 0 shards per node.
  * SUT requests 16 CPU and 64Gi RAM. CPU limit is 16. RAM limit is 64Gi.
  * Object store is ceph.

### Connections
* starrockscluster-1-1-1-1-1 uses docker image starrocks/fe-ubuntu:4.1.8
  * RAM:2164173156352
  * CPU:INTEL(R) XEON(R) PLATINUM 8570
  * Cores:224
  * host:6.8.0-147-generic
  * node:cl-worker36
  * disk:751422
  * cpu_list:0-223
  * requests_cpu:16
  * requests_memory:64Gi
  * limits_cpu:16
  * limits_memory:64Gi
  * fe 0
    * RAM:2164173156352
    * CPU:INTEL(R) XEON(R) PLATINUM 8570
    * Cores:224
    * host:6.8.0-147-generic
    * node:cl-worker36
    * disk:751422
    * datadisk:1
    * volume_size:9.8G
    * volume_used:984K
    * cpu_list:0-223
  * worker 0
    * RAM:2164173156352
    * CPU:INTEL(R) XEON(R) PLATINUM 8570
    * Cores:224
    * host:6.8.0-147-generic
    * node:cl-worker36
    * disk:751422
    * datadisk:4280
    * volume_size:49G
    * volume_used:4.2G
    * cpu_list:0-223
  * worker 1
    * RAM:1081853997056
    * CPU:Intel(R) Xeon(R) Gold 6438Y+
    * Cores:128
    * host:6.8.0-137-generic
    * node:cl-worker37
    * disk:475362
    * datadisk:4280
    * volume_size:49G
    * volume_used:4.2G
    * cpu_list:0-127
  * worker 2
    * RAM:1081742733312
    * CPU:AMD EPYC 7502 32-Core Processor
    * Cores:128
    * host:6.8.0-146-generic
    * node:cl-worker29
    * disk:664865
    * datadisk:4280
    * volume_size:49G
    * volume_used:4.2G
    * cpu_list:0-127
  * resources_total: 49.25 CPU, 196.5 GiB RAM requested in 5 pods
    * fe: 1 x, 1.0 CPU, 4.0 GiB RAM
    * worker: 3 x, 48.0 CPU, 192.0 GiB RAM
    * sut: 1 x, 0.25 CPU, 0.5 GiB RAM
  * load_durability: relaxed
  * eval_parameters
    * code:1798631159
    * BEXHOMA_WORKERS:3
* starrocksclusters3-1-1-1-1-1 uses docker image starrocks/fe-ubuntu:4.1.8
  * RAM:2164173156352
  * CPU:INTEL(R) XEON(R) PLATINUM 8570
  * Cores:224
  * host:6.8.0-147-generic
  * node:cl-worker36
  * disk:751424
  * datadisk:1
  * volume_size:974M
  * volume_used:24K
  * cpu_list:0-223
  * requests_cpu:16
  * requests_memory:64Gi
  * limits_cpu:16
  * limits_memory:64Gi
  * fe 0
    * RAM:1081853997056
    * CPU:Intel(R) Xeon(R) Gold 6438Y+
    * Cores:128
    * host:6.8.0-137-generic
    * node:cl-worker37
    * disk:475375
    * datadisk:2
    * volume_size:9.8G
    * volume_used:1.3M
    * cpu_list:0-127
  * worker 0
    * RAM:1081853997056
    * CPU:Intel(R) Xeon(R) Gold 6438Y+
    * Cores:128
    * host:6.8.0-137-generic
    * node:cl-worker37
    * disk:475375
    * datadisk:554
    * volume_size:49G
    * volume_used:554M
    * cpu_list:0-127
  * worker 1
    * RAM:1081742733312
    * CPU:AMD EPYC 7502 32-Core Processor
    * Cores:128
    * host:6.8.0-146-generic
    * node:cl-worker29
    * disk:664860
    * datadisk:555
    * volume_size:49G
    * volume_used:555M
    * cpu_list:0-127
  * worker 2
    * RAM:2164173156352
    * CPU:INTEL(R) XEON(R) PLATINUM 8570
    * Cores:224
    * host:6.8.0-147-generic
    * node:cl-worker36
    * disk:751424
    * datadisk:552
    * volume_size:49G
    * volume_used:552M
    * cpu_list:0-223
  * resources_total: 49.25 CPU, 196.5 GiB RAM requested in 5 pods
    * fe: 1 x, 1.0 CPU, 4.0 GiB RAM
    * worker: 3 x, 48.0 CPU, 192.0 GiB RAM
    * sut: 1 x, 0.25 CPU, 0.5 GiB RAM
  * load_durability: relaxed
  * eval_parameters
    * code:1798631159
    * BEXHOMA_WORKERS:3

### Object Storage
* StarRocksClusterS3-1-1
  * store: ceph
  * source: claim
  * endpoint: rook-ceph-rgw-object-store.rook-ceph.svc:80
  * region: us-east-1
  * path_style: True
  * bucket: bexhoma-eee89d5f-ff32-45b5-a67e-409b26f59fc9
  * prefix: data
  * pair: 42fc4e4454dc4b18
  * reused: False
  * after loading: 106 objects, 1601700504 bytes

### Ingestion
* StarRocksCluster-1: 4 of 4 units ok
* StarRocksClusterS3-1: 4 of 4 units ok

### SUT Container Restarts
* bexhoma-sut-starrockscluster-1-1798631159-76787f9f59-hpvhx: 0
* bx-fe-src-nvme-clickbench-10000000-0: 0
* bx-w-src-nvme-clickbench-10000000-0: 0
* bx-w-src-nvme-clickbench-10000000-1: 0
* bx-w-src-nvme-clickbench-10000000-2: 0
* bexhoma-sut-starrocksclusters3-1-1798631159-7c86d5c6dc-cpc8q: 0
* bx-fe-sc3-nvme-ceph-clickbench-10000000-0: 0
* bx-w-sc3-nvme-ceph-clickbench-10000000-0: 0
* bx-w-sc3-nvme-ceph-clickbench-10000000-1: 0
* bx-w-sc3-nvme-ceph-clickbench-10000000-2: 0

### Workflow

#### Actual

* DBMS StarRocksCluster-1 - Experiment 1 Client 1: clickbench (1 pods)
* DBMS StarRocksClusterS3-1 - Experiment 1 Client 1: clickbench (1 pods)

#### Planned

* DBMS StarRocksCluster-1 - Experiment 1 Client 1: clickbench (1 pods)
* DBMS StarRocksClusterS3-1 - Experiment 1 Client 1: clickbench (1 pods)

### Loading

#### Per Run

| DBMS                   |   experiment_run |   SF |   time_load |   time_preload |   time_generate |   time_ingest |   time_postload |   loading_pods |   threads | tenant_id   | type_tenants   |   num_tenants | vol_tenants   |   Throughput [SF/h] | loading_inherited   |
|:-----------------------|-----------------:|-----:|------------:|---------------:|----------------:|--------------:|----------------:|---------------:|----------:|:------------|:---------------|--------------:|:--------------|--------------------:|:--------------------|
| StarRocksCluster-1-1   |                1 |    1 |      130.00 |          60.00 |            1.00 |         26.00 |           43.00 |              4 |         0 |             | None           |             0 | False         |               27.69 | False               |
| StarRocksClusterS3-1-1 |                1 |    1 |      163.00 |          51.00 |            1.00 |         38.00 |           73.00 |              4 |         0 |             | None           |             0 | False         |               22.09 | False               |

### Benchmarking

#### Phase Factors

| phase                    | configuration        | sut_parameters_BEXHOMA_WORKER_LIST                                                                                                                                                                                                              | sut_parameters_BEXHOMA_WORKER_LIST_SPACE                                                                                                                                                                                                        | sut_parameters_BEXHOMA_WORKER_NAME     | sut_parameters_BEXHOMA_WORKER_SERVICE   | sut_parameters_BEXHOMA_WORKER_FIRST                                             | sut_parameters_STATEFULSET_NAME        | sut_parameters_BEXHOMA_STORE_NAME          | sut_parameters_BEXHOMA_STORE_SERVICE       | sut_parameters_BEXHOMA_STORE_FIRST                                                      | sut_parameters_BEXHOMA_STORE_LIST                                                                                                                                                                                                                                       | sut_parameters_BEXHOMA_FE_LIST                                                    | sut_parameters_BEXHOMA_FE_LIST_SPACE                                              | sut_parameters_BEXHOMA_FE_NAME          | sut_parameters_BEXHOMA_FE_SERVICE       | sut_storage_storageConfiguration   | sut_parameters_BEXHOMA_S3_ENDPOINT                 | sut_parameters_BEXHOMA_S3_REGION   | sut_parameters_BEXHOMA_S3_PATH_STYLE   | sut_parameters_BEXHOMA_S3_TLS_VERIFY   |
|:-------------------------|:---------------------|:------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|:------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|:---------------------------------------|:----------------------------------------|:--------------------------------------------------------------------------------|:---------------------------------------|:-------------------------------------------|:-------------------------------------------|:----------------------------------------------------------------------------------------|:------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|:----------------------------------------------------------------------------------|:----------------------------------------------------------------------------------|:----------------------------------------|:----------------------------------------|:-----------------------------------|:---------------------------------------------------|:-----------------------------------|:---------------------------------------|:---------------------------------------|
| starrockscluster-1-1-1   | StarRocksCluster-1   | bx-w-src-nvme-clickbench-10000000-0.bx-w-src-nvme-clickbench-10000000,bx-w-src-nvme-clickbench-10000000-1.bx-w-src-nvme-clickbench-10000000,bx-w-src-nvme-clickbench-10000000-2.bx-w-src-nvme-clickbench-10000000                               | bx-w-src-nvme-clickbench-10000000-0.bx-w-src-nvme-clickbench-10000000 bx-w-src-nvme-clickbench-10000000-1.bx-w-src-nvme-clickbench-10000000 bx-w-src-nvme-clickbench-10000000-2.bx-w-src-nvme-clickbench-10000000                               | bx-w-src-nvme-clickbench-10000000      | bx-w-src-nvme-clickbench-10000000       | bx-w-src-nvme-clickbench-10000000-0.bx-w-src-nvme-clickbench-10000000           | bx-w-src-nvme-clickbench-10000000      | bx-store-src-nvme-clickbench-10000000      | bx-store-src-nvme-clickbench-10000000      | bx-store-src-nvme-clickbench-10000000-0.bx-store-src-nvme-clickbench-10000000           | bx-store-src-nvme-clickbench-10000000-0.bx-store-src-nvme-clickbench-10000000,bx-store-src-nvme-clickbench-10000000-1.bx-store-src-nvme-clickbench-10000000,bx-store-src-nvme-clickbench-10000000-2.bx-store-src-nvme-clickbench-10000000                               | bx-fe-src-nvme-clickbench-10000000-0.bx-fe-src-nvme-clickbench-10000000           | bx-fe-src-nvme-clickbench-10000000-0.bx-fe-src-nvme-clickbench-10000000           | bx-fe-src-nvme-clickbench-10000000      | bx-fe-src-nvme-clickbench-10000000      | starrockscluster                   | nan                                                | nan                                | nan                                    | nan                                    |
| starrocksclusters3-1-1-1 | StarRocksClusterS3-1 | bx-w-sc3-nvme-ceph-clickbench-10000000-0.bx-w-sc3-nvme-ceph-clickbench-10000000,bx-w-sc3-nvme-ceph-clickbench-10000000-1.bx-w-sc3-nvme-ceph-clickbench-10000000,bx-w-sc3-nvme-ceph-clickbench-10000000-2.bx-w-sc3-nvme-ceph-clickbench-10000000 | bx-w-sc3-nvme-ceph-clickbench-10000000-0.bx-w-sc3-nvme-ceph-clickbench-10000000 bx-w-sc3-nvme-ceph-clickbench-10000000-1.bx-w-sc3-nvme-ceph-clickbench-10000000 bx-w-sc3-nvme-ceph-clickbench-10000000-2.bx-w-sc3-nvme-ceph-clickbench-10000000 | bx-w-sc3-nvme-ceph-clickbench-10000000 | bx-w-sc3-nvme-ceph-clickbench-10000000  | bx-w-sc3-nvme-ceph-clickbench-10000000-0.bx-w-sc3-nvme-ceph-clickbench-10000000 | bx-w-sc3-nvme-ceph-clickbench-10000000 | bx-store-sc3-nvme-ceph-clickbench-10000000 | bx-store-sc3-nvme-ceph-clickbench-10000000 | bx-store-sc3-nvme-ceph-clickbench-10000000-0.bx-store-sc3-nvme-ceph-clickbench-10000000 | bx-store-sc3-nvme-ceph-clickbench-10000000-0.bx-store-sc3-nvme-ceph-clickbench-10000000,bx-store-sc3-nvme-ceph-clickbench-10000000-1.bx-store-sc3-nvme-ceph-clickbench-10000000,bx-store-sc3-nvme-ceph-clickbench-10000000-2.bx-store-sc3-nvme-ceph-clickbench-10000000 | bx-fe-sc3-nvme-ceph-clickbench-10000000-0.bx-fe-sc3-nvme-ceph-clickbench-10000000 | bx-fe-sc3-nvme-ceph-clickbench-10000000-0.bx-fe-sc3-nvme-ceph-clickbench-10000000 | bx-fe-sc3-nvme-ceph-clickbench-10000000 | bx-fe-sc3-nvme-ceph-clickbench-10000000 | starrocksclusters3                 | http://rook-ceph-rgw-object-store.rook-ceph.svc:80 | us-east-1                          | true                                   | true                                   |

One row per phase, with only the setup that differs between phases; everything else is the same for all phases. Columns are named as in the connection parameters: `pods` is the number of benchmarker pods of the phase, `host_requests_*`/`host_limits_*` are the SUT's resources, `arg_*` its DBMS arguments.

#### Per Connection

| connection                   | phase                    | job                        |   experiment_run |   client |   benchmark_run |   child |   SF |   num_of_queries |   num_of_executions |   time [s] |   Geo Times [s] |   Power@Size [~Q/h] |   Throughput@Size |   tenant_id |
|:-----------------------------|:-------------------------|:---------------------------|-----------------:|---------:|----------------:|--------:|-----:|-----------------:|--------------------:|-----------:|----------------:|--------------------:|------------------:|------------:|
| starrockscluster-1-1-1-1-1   | starrockscluster-1-1-1   | starrockscluster-1-1-1-1   |                1 |        1 |               1 |       1 | 1.00 |               43 |                 129 |         13 |            0.05 |            67780.66 |          35723.08 |          -1 |
| starrocksclusters3-1-1-1-1-1 | starrocksclusters3-1-1-1 | starrocksclusters3-1-1-1-1 |                1 |        1 |               1 |       1 | 1.00 |               43 |                 129 |         15 |            0.07 |            52596.17 |          30960.00 |          -1 |

#### Per Phase

| DBMS                     | phase                    |   experiment_run |   client |   benchmark_run |   pod_count |   SF |   num_of_queries |   num_of_executions |   time [s] |   Geo Times [s] |   Power@Size [~Q/h] |   Throughput@Size |   tenant_id |
|:-------------------------|:-------------------------|-----------------:|---------:|----------------:|------------:|-----:|-----------------:|--------------------:|-----------:|----------------:|--------------------:|------------------:|------------:|
| starrockscluster-1-1-1   | starrockscluster-1-1-1   |                1 |        1 |               1 |           1 | 1.00 |               43 |                 129 |         13 |            0.05 |            67780.66 |          35723.08 |          -1 |
| starrocksclusters3-1-1-1 | starrocksclusters3-1-1-1 |                1 |        1 |               1 |           1 | 1.00 |               43 |                 129 |         15 |            0.07 |            52596.17 |          30960.00 |          -1 |

#### Query Completion per Phase

| phase                    |   pods | Q1 (ClickBench Q0)   | Q2 (ClickBench Q1)   | Q3 (ClickBench Q2)   | Q4 (ClickBench Q3)   | Q5 (ClickBench Q4)   | Q6 (ClickBench Q5)   | Q7 (ClickBench Q6)   | Q8 (ClickBench Q7)   | Q9 (ClickBench Q8)   | Q10 (ClickBench Q9)   | Q11 (ClickBench Q10)   | Q12 (ClickBench Q11)   | Q13 (ClickBench Q12)   | Q14 (ClickBench Q13)   | Q15 (ClickBench Q14)   | Q16 (ClickBench Q15)   | Q17 (ClickBench Q16)   | Q18 (ClickBench Q17)   | Q19 (ClickBench Q18)   | Q20 (ClickBench Q19)   | Q21 (ClickBench Q20)   | Q22 (ClickBench Q21)   | Q23 (ClickBench Q22)   | Q24 (ClickBench Q23)   | Q25 (ClickBench Q24)   | Q26 (ClickBench Q25)   | Q27 (ClickBench Q26)   | Q28 (ClickBench Q27)   | Q29 (ClickBench Q28)   | Q30 (ClickBench Q29)   | Q31 (ClickBench Q30)   | Q32 (ClickBench Q31)   | Q33 (ClickBench Q32)   | Q34 (ClickBench Q33)   | Q35 (ClickBench Q34)   | Q36 (ClickBench Q35)   | Q37 (ClickBench Q36)   | Q38 (ClickBench Q37)   | Q39 (ClickBench Q38)   | Q40 (ClickBench Q39)   | Q41 (ClickBench Q40)   | Q42 (ClickBench Q41)   | Q43 (ClickBench Q42)   | complete   |
|:-------------------------|-------:|:---------------------|:---------------------|:---------------------|:---------------------|:---------------------|:---------------------|:---------------------|:---------------------|:---------------------|:----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------|
| starrockscluster-1-1-1   |      1 | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                   | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | yes        |
| starrocksclusters3-1-1-1 |      1 | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                   | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | yes        |

Pods that completed each query, out of the pods the phase ran (`completed/pods`). Counted per phase, so a failure in one phase does not change another phase's row. `complete` = every pod completed every active query.

### ClickBench Runs [s]

| connection                   |   queries run 1 |   run 1 sum [s] |   run 1 geo [s] |   queries hot |   hot sum [s] |   hot geo [s] |
|:-----------------------------|----------------:|----------------:|----------------:|--------------:|--------------:|--------------:|
| starrockscluster-1-1-1-1-1   |              43 |           3.857 |           0.065 |            43 |         3.206 |         0.049 |
| starrocksclusters3-1-1-1-1-1 |              43 |           4.641 |           0.081 |            43 |         3.910 |         0.065 |

Run 1 = first run of each query, hot = smaller of runs 2 and 3 (missing unless both succeeded), as upstream ClickBench. No caches are dropped before run 1. Sum and geometric mean over the queries with a value; `queries` counts them.

### ClickBench Runs per Query [s]

| Queries              |   starrockscluster-1-1-1-1-1 run 1 |   starrockscluster-1-1-1-1-1 hot |   starrocksclusters3-1-1-1-1-1 run 1 |   starrocksclusters3-1-1-1-1-1 hot |
|:---------------------|-----------------------------------:|---------------------------------:|-------------------------------------:|-----------------------------------:|
| Q1 (ClickBench Q0)   |                              0.053 |                            0.003 |                                0.072 |                              0.009 |
| Q2 (ClickBench Q1)   |                              0.039 |                            0.025 |                                0.048 |                              0.039 |
| Q3 (ClickBench Q2)   |                              0.028 |                            0.023 |                                0.039 |                              0.035 |
| Q4 (ClickBench Q3)   |                              0.032 |                            0.026 |                                0.035 |                              0.034 |
| Q5 (ClickBench Q4)   |                              0.048 |                            0.042 |                                0.071 |                              0.051 |
| Q6 (ClickBench Q5)   |                              0.108 |                            0.091 |                                0.107 |                              0.109 |
| Q7 (ClickBench Q6)   |                              0.050 |                            0.004 |                                0.034 |                              0.009 |
| Q8 (ClickBench Q7)   |                              0.041 |                            0.028 |                                0.072 |                              0.040 |
| Q9 (ClickBench Q8)   |                              0.065 |                            0.061 |                                0.079 |                              0.071 |
| Q10 (ClickBench Q9)  |                              0.127 |                            0.103 |                                0.154 |                              0.105 |
| Q11 (ClickBench Q10) |                              0.054 |                            0.052 |                                0.054 |                              0.046 |
| Q12 (ClickBench Q11) |                              0.065 |                            0.049 |                                0.052 |                              0.050 |
| Q13 (ClickBench Q12) |                              0.098 |                            0.088 |                                0.109 |                              0.099 |
| Q14 (ClickBench Q13) |                              0.140 |                            0.117 |                                0.118 |                              0.118 |
| Q15 (ClickBench Q14) |                              0.100 |                            0.091 |                                0.128 |                              0.114 |
| Q16 (ClickBench Q15) |                              0.049 |                            0.043 |                                0.055 |                              0.054 |
| Q17 (ClickBench Q16) |                              0.095 |                            0.089 |                                0.101 |                              0.098 |
| Q18 (ClickBench Q17) |                              0.027 |                            0.022 |                                0.061 |                              0.065 |
| Q19 (ClickBench Q18) |                              0.128 |                            0.122 |                                0.154 |                              0.138 |
| Q20 (ClickBench Q19) |                              0.008 |                            0.007 |                                0.019 |                              0.013 |
| Q21 (ClickBench Q20) |                              0.083 |                            0.055 |                                0.055 |                              0.045 |
| Q22 (ClickBench Q21) |                              0.053 |                            0.054 |                                0.058 |                              0.056 |
| Q23 (ClickBench Q22) |                              0.195 |                            0.148 |                                0.101 |                              0.083 |
| Q24 (ClickBench Q23) |                              0.187 |                            0.103 |                                0.247 |                              0.182 |
| Q25 (ClickBench Q24) |                              0.023 |                            0.017 |                                0.032 |                              0.033 |
| Q26 (ClickBench Q25) |                              0.021 |                            0.018 |                                0.042 |                              0.043 |
| Q27 (ClickBench Q26) |                              0.021 |                            0.019 |                                0.032 |                              0.032 |
| Q28 (ClickBench Q27) |                              0.056 |                            0.049 |                                0.063 |                              0.044 |
| Q29 (ClickBench Q28) |                              0.526 |                            0.460 |                                0.818 |                              0.656 |
| Q30 (ClickBench Q29) |                              0.052 |                            0.037 |                                0.109 |                              0.067 |
| Q31 (ClickBench Q30) |                              0.072 |                            0.073 |                                0.093 |                              0.094 |
| Q32 (ClickBench Q31) |                              0.084 |                            0.081 |                                0.106 |                              0.100 |
| Q33 (ClickBench Q32) |                              0.206 |                            0.179 |                                0.202 |                              0.183 |
| Q34 (ClickBench Q33) |                              0.256 |                            0.235 |                                0.239 |                              0.239 |
| Q35 (ClickBench Q34) |                              0.214 |                            0.198 |                                0.237 |                              0.243 |
| Q36 (ClickBench Q35) |                              0.059 |                            0.052 |                                0.078 |                              0.069 |
| Q37 (ClickBench Q36) |                              0.060 |                            0.052 |                                0.085 |                              0.068 |
| Q38 (ClickBench Q37) |                              0.045 |                            0.041 |                                0.063 |                              0.048 |
| Q39 (ClickBench Q38) |                              0.046 |                            0.039 |                                0.061 |                              0.060 |
| Q40 (ClickBench Q39) |                              0.121 |                            0.101 |                                0.163 |                              0.118 |
| Q41 (ClickBench Q40) |                              0.045 |                            0.039 |                                0.063 |                              0.054 |
| Q42 (ClickBench Q41) |                              0.044 |                            0.035 |                                0.079 |                              0.049 |
| Q43 (ClickBench Q42) |                              0.034 |                            0.033 |                                0.054 |                              0.046 |

### Latency of Timer Execution [ms]
| Queries              |   starrockscluster-1-1-1-1-1 |   starrocksclusters3-1-1-1-1-1 |
|:---------------------|-----------------------------:|-------------------------------:|
| Q1 (ClickBench Q0)   |                        19.96 |                          30.02 |
| Q2 (ClickBench Q1)   |                        30.61 |                          44.37 |
| Q3 (ClickBench Q2)   |                        27.73 |                          36.59 |
| Q4 (ClickBench Q3)   |                        28.88 |                          36.32 |
| Q5 (ClickBench Q4)   |                        43.99 |                          59.26 |
| Q6 (ClickBench Q5)   |                        98.72 |                         110.46 |
| Q7 (ClickBench Q6)   |                        19.63 |                          17.82 |
| Q8 (ClickBench Q7)   |                        33.57 |                          51.58 |
| Q9 (ClickBench Q8)   |                        62.44 |                          75.67 |
| Q10 (ClickBench Q9)  |                       111.88 |                         121.94 |
| Q11 (ClickBench Q10) |                        57.48 |                          59.49 |
| Q12 (ClickBench Q11) |                        54.50 |                          51.03 |
| Q13 (ClickBench Q12) |                        93.91 |                         103.35 |
| Q14 (ClickBench Q13) |                       130.12 |                         123.06 |
| Q15 (ClickBench Q14) |                        96.82 |                         119.27 |
| Q16 (ClickBench Q15) |                        45.88 |                          54.84 |
| Q17 (ClickBench Q16) |                        95.38 |                         100.47 |
| Q18 (ClickBench Q17) |                        25.07 |                          64.90 |
| Q19 (ClickBench Q18) |                       125.49 |                         144.71 |
| Q20 (ClickBench Q19) |                         7.72 |                          15.27 |
| Q21 (ClickBench Q20) |                        66.77 |                          49.43 |
| Q22 (ClickBench Q21) |                        56.09 |                          57.05 |
| Q23 (ClickBench Q22) |                       175.71 |                          89.71 |
| Q24 (ClickBench Q23) |                       135.84 |                         210.14 |
| Q25 (ClickBench Q24) |                        20.30 |                          32.70 |
| Q26 (ClickBench Q25) |                        20.52 |                          43.38 |
| Q27 (ClickBench Q26) |                        20.43 |                          32.76 |
| Q28 (ClickBench Q27) |                        54.20 |                          55.30 |
| Q29 (ClickBench Q28) |                       486.13 |                         718.57 |
| Q30 (ClickBench Q29) |                        42.05 |                          83.61 |
| Q31 (ClickBench Q30) |                        74.36 |                          94.82 |
| Q32 (ClickBench Q31) |                        83.69 |                         102.19 |
| Q33 (ClickBench Q32) |                       188.53 |                         191.60 |
| Q34 (ClickBench Q33) |                       249.38 |                         243.36 |
| Q35 (ClickBench Q34) |                       205.97 |                         242.77 |
| Q36 (ClickBench Q35) |                        57.56 |                          73.71 |
| Q37 (ClickBench Q36) |                        57.25 |                          74.82 |
| Q38 (ClickBench Q37) |                        43.32 |                          57.35 |
| Q39 (ClickBench Q38) |                        41.72 |                          60.06 |
| Q40 (ClickBench Q39) |                       110.21 |                         134.77 |
| Q41 (ClickBench Q40) |                        41.53 |                          59.07 |
| Q42 (ClickBench Q41) |                        38.58 |                          59.73 |
| Q43 (ClickBench Q42) |                        33.37 |                          49.65 |

### Errors (failed queries)

No errors

### Warnings (result mismatch)

No warnings

### Monitoring

### Loading phase: component fe

| DBMS                       |   CPU [CPUs] |   Max CPU |   Max RAM [Gb] |   Max RAM Cached [Gb] |
|:---------------------------|-------------:|----------:|---------------:|----------------------:|
| starrockscluster-1-1-1-1   |        15.22 |      0.18 |           0.68 |                  0.68 |
| starrocksclusters3-1-1-1-1 |        29.86 |      0.10 |           1.01 |                  1.01 |

### Loading phase: component worker

| DBMS                       |   CPU [CPUs] |   Max CPU |   Max RAM [Gb] |   Max RAM Cached [Gb] |
|:---------------------------|-------------:|----------:|---------------:|----------------------:|
| starrockscluster-1-1-1-1   |       407.28 |      5.41 |           6.80 |                 12.78 |
| starrocksclusters3-1-1-1-1 |       220.36 |      5.22 |           5.51 |                  9.28 |

### Benchmarking phase: component fe

| DBMS                       | CPU [CPUs]   |   Max CPU |   Max RAM [Gb] |   Max RAM Cached [Gb] |
|:---------------------------|:-------------|----------:|---------------:|----------------------:|
| starrockscluster-1-1-1-1   | n/a          |      0.03 |           0.69 |                  0.70 |
| starrocksclusters3-1-1-1-1 | n/a          |      0.05 |           0.99 |                  0.99 |

### Benchmarking phase: component worker

| DBMS                       | CPU [CPUs]   |   Max CPU |   Max RAM [Gb] |   Max RAM Cached [Gb] |
|:---------------------------|:-------------|----------:|---------------:|----------------------:|
| starrockscluster-1-1-1-1   | n/a          |      0.05 |           1.88 |                 12.73 |
| starrocksclusters3-1-1-1-1 | n/a          |      0.05 |           7.16 |                 10.67 |

### Object Storage I/O: Loading phase: component fe

| DBMS                       |   Network Rx [MiB] |   Network Tx [MiB] |   Filesystem Read [MiB] |   Filesystem Write [MiB] |
|:---------------------------|-------------------:|-------------------:|------------------------:|-------------------------:|
| starrocksclusters3-1-1-1-1 |               1.43 |               3.81 |                    0.00 |                     2.21 |

### Object Storage I/O: Loading phase: component worker

| DBMS                       |   Network Rx [MiB] |   Network Tx [MiB] |   Filesystem Read [MiB] |   Filesystem Write [MiB] |   Read from the Local Cache of S3 [MiB] |   S3 Read [MiB] |   S3 Write [MiB] |   S3 Read Requests [count] |   S3 Objects Written [count] |
|:---------------------------|-------------------:|-------------------:|------------------------:|-------------------------:|----------------------------------------:|----------------:|-----------------:|---------------------------:|-----------------------------:|
| starrocksclusters3-1-1-1-1 |           11698.24 |            6089.33 |                    0.00 |                     0.59 |                                  117.04 |            0.94 |          1527.86 |                       6.00 |                        69.00 |

### Object Storage I/O: Benchmarking phase: component fe

| DBMS                       | Network Rx [MiB]   | Network Tx [MiB]   | Filesystem Read [MiB]   | Filesystem Write [MiB]   |
|:---------------------------|:-------------------|:-------------------|:------------------------|:-------------------------|
| starrocksclusters3-1-1-1-1 | n/a                | n/a                | n/a                     | n/a                      |

### Object Storage I/O: Benchmarking phase: component worker

| DBMS                       | Network Rx [MiB]   | Network Tx [MiB]   | Filesystem Read [MiB]   | Filesystem Write [MiB]   |   Read from the Local Cache of S3 [MiB] |   S3 Read [MiB] |   S3 Write [MiB] |   S3 Read Requests [count] |   S3 Objects Written [count] |
|:---------------------------|:-------------------|:-------------------|:------------------------|:-------------------------|----------------------------------------:|----------------:|-----------------:|---------------------------:|-----------------------------:|
| starrocksclusters3-1-1-1-1 | n/a                | n/a                | n/a                     | n/a                      |                                    0.00 |            0.00 |             0.01 |                       0.00 |                         1.00 |

### Application Metrics

#### Loading phase: component worker

| DBMS                       |   Queries [queries/s] |   Failed Queries [count] |   Query Latency, 99th Percentile [ms] |   Rows Read [rows/s] |   Data Read [MiB/s] |
|:---------------------------|----------------------:|-------------------------:|--------------------------------------:|---------------------:|--------------------:|
| starrockscluster-1-1-1-1   |                  0.06 |                     0.00 |                                121.00 |           3802630.54 |               24.46 |
| starrocksclusters3-1-1-1-1 |                  0.08 |                     0.00 |                                228.00 |                 0.80 |                0.00 |

#### Benchmarking phase: component worker

| DBMS                       |   Queries [queries/s] |   Failed Queries [count] |   Query Latency, 99th Percentile [ms] |   Rows Read [rows/s] |   Data Read [MiB/s] |
|:---------------------------|----------------------:|-------------------------:|--------------------------------------:|---------------------:|--------------------:|
| starrockscluster-1-1-1-1   |                  0.05 |                     0.00 |                                 36.00 |           2471168.92 |               17.99 |
| starrocksclusters3-1-1-1-1 |                  0.23 |                     0.00 |                                151.00 |           3774385.72 |               24.28 |

### Tests
* TEST passed: Loading measured in this experiment
* TEST passed: Data parameters as requested
* TEST passed: Init scripts without errors
* TEST passed: Loader pods without errors
* TEST passed: Loading completed without failures
* TEST passed: No SUT container restarts
* TEST skipped: SUT data survived container restarts (no restarts)
* TEST passed: SUT pods not replaced
* TEST passed: Host information complete
* TEST passed: Loading phase: component fe contains no 0 or NaN in CPU [CPUs]
* TEST passed: Loading phase: component worker contains no 0 or NaN in CPU [CPUs]
* TEST skipped: Benchmarking phase: component fe contains 0 or NaN in CPU [CPUs] (phase shorter than monitoring scrape interval)
* TEST skipped: Benchmarking phase: component worker contains 0 or NaN in CPU [CPUs] (phase shorter than monitoring scrape interval)
* TEST passed: Monitoring returned data
* TEST passed: All expected metrics present (298 metric files)
* TEST passed: No monitoring metrics missing
* TEST passed: Geo Times [s] contains no 0 or NaN
* TEST passed: Power@Size [~Q/h] contains no 0 or NaN
* TEST passed: Throughput@Size contains no 0 or NaN
* TEST passed: No SQL errors
* TEST passed: No SQL warnings
* TEST passed: No reconnects of the benchmarker
* TEST passed: All active queries counted in the totals
* TEST skipped: EXPLAIN captured for every active query (-se/--store-explain not used)
* TEST passed: Workflow as planned
* TEST passed: Results of all benchmarker pods
* TEST passed: Benchmarker pods without errors

Test successful!
```

</details>

### Deployment of the Shared-Data Cluster

[deploymenttemplate-StarRocksClusterS3.yml](https://github.com/Beuth-Erdelt/Benchmark-Experiment-Host-Manager/blob/master/k8s/deploymenttemplate-StarRocksClusterS3.yml) is the template of the [cluster](#deployment-of-the-cluster), except:

* The frontend starts with `run_mode = shared_data` and creates the storage volume `bexhoma` before it is ready, as for the [single node](#deployment-of-the-shared-data-node).
* The workers run `start_cn.sh`; the image `starrocks/be-ubuntu` contains the compute node, too. Server options `SR_BE_<key>` go to `cn.conf`.
* The volume of a compute node is emptied at every start. It is only a cache and does not belong to the pair of bucket and volumes. The volume of the frontend (catalog) and the small volume `bexhoma-storage`, which carries the labels, belong to it.
* The client pod registers the compute nodes (`ALTER SYSTEM ADD COMPUTE NODE`). It also sets `skip_local_disk_cache`: on if the compute nodes have a cache of size `0`, else off.

The docker entry is that of `StarRocksCluster` with `'object_storage': {'volume': 'labels', 'cache': ['worker']}`, names and monitoring jobs of its own, and the S3 metrics of `StarRocksS3`.
