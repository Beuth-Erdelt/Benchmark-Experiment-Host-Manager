# Example: Benchmark StarRocks

This example shows how to benchmark StarRocks with TPC-H, TPC-DS and SSB on a single node managed by bexhoma.

<img src="https://raw.githubusercontent.com/Beuth-Erdelt/Benchmark-Experiment-Host-Manager/master/docs/workflow-sketch-simple.png"/>

[StarRocks](https://docs.starrocks.io/) is a vectorized MPP column store for analytical workloads, a Linux Foundation project under the Apache License 2.0, which allows publishing benchmark results.
Bexhoma runs it shared-nothing as a single node: the all-in-one image `starrocks/allin1-ubuntu` (4.1.8) runs one frontend (FE: SQL, catalog, planning) and one backend (BE: storage, execution).
Queries run over JDBC (MySQL protocol of the frontend), loaders send Stream Load (HTTP) per file.

**The results are not official benchmark results.
Exact performance depends on a number of parameters.
You may get different results.
These examples are solely to illustrate how to use bexhoma and show the result evaluation.**

References:
1. [StarRocks](https://docs.starrocks.io/)
1. [StarRocks in Docker](https://hub.docker.com/r/starrocks/allin1-ubuntu)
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
    'logfile': '',
    'datadir': '/data/deploy/starrocks/be/storage/',
    'priceperhourdollar': 0.0,
    'monitor': {...},
},
```

* The database is the name of the volume (`tpch`, `tpcds`, `ssb`); `loadData` creates it and runs each script in it.
* `dialect` is `PostgreSQL`: StarRocks runs the standard SQL of the PostgreSQL variants (e.g. `GROUP BY ROLLUP(...)` instead of MySQL's `WITH ROLLUP` in the TPC-DS main texts). The variants with the key `StarRocks` are picked on top, because the connection names start with `starrocks`.
* `init_SQL` runs on every connection: `PIPES_AS_CONCAT` makes `||` concatenate strings, as in the PostgreSQL variants (StarRocks' default is MySQL's logical OR).
* `logfile` is empty: the image is installed in `/data/deploy`, so the SUT has no `bexhoma-data` at `/data` and bexhoma copies no log there ([#1001](https://github.com/Beuth-Erdelt/Benchmark-Experiment-Host-Manager/issues/1001) moves the mount to `/bexhoma-data`). The log of the frontend is `/data/deploy/starrocks/fe/log/fe.log`, that of the backend `/data/deploy/starrocks/be/log/be.INFO`.

### Deployment

* [deploymenttemplate-StarRocks.yml](https://github.com/Beuth-Erdelt/Benchmark-Experiment-Host-Manager/blob/master/k8s/deploymenttemplate-StarRocks.yml), image `starrocks/allin1-ubuntu:4.1.8`, no privileges and no operator.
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
| `buckets` | TPC-H, TPC-DS, SSB | `auto`, `1`, `4`, `8`, `16`, `32`, `64`, `128` | `auto` | buckets (tablets) per table or partition of all tables but the smallest dimensions (1 bucket): auto lets StarRocks choose from the data size and the number of backends; more buckets mean more parallel scans and more tablets to manage |
| `compression` | TPC-H, TPC-DS, SSB | `lz4`, `zstd`, `zlib`, `snappy` | `lz4` | compression of all tables (StarRocks default LZ4): bytes read vs. CPU per scan |
| `replication_num` | TPC-H, TPC-DS, SSB | `default`, `1`, `2`, `3` | `default` | copies of each tablet: default is default_replication_num of the frontend (1 on a single node); must not exceed the number of backends |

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

Flat schema: the same with `-xsv flat` (log `docs_ssb_starrocks_flat.log`).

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
