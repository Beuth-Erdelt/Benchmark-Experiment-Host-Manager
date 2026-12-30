# Example: Benchmark Doris

This example shows how to benchmark Apache Doris with TPC-H, TPC-DS, SSB and ClickBench, on a single node and on a cluster managed by bexhoma.

<img src="https://raw.githubusercontent.com/Beuth-Erdelt/Benchmark-Experiment-Host-Manager/master/docs/workflow-sketch-simple.png"/>

[Apache Doris](https://doris.apache.org/) is a vectorized MPP column store for analytical workloads, a project of the Apache Software Foundation under the Apache License 2.0, which allows publishing benchmark results.
Bexhoma runs it shared-nothing as a single node: the all-in-one image `apache/doris:all-in-one-4.1.5` runs one frontend (FE: SQL, catalog, planning) and one backend (BE: storage, execution).
`DorisCluster` runs one frontend and several backends in pods of their own, see [Cluster](#cluster).
Queries run over JDBC (MySQL protocol of the frontend), loaders send Stream Load (HTTP) per file.
[StarRocks](Example-StarRocks.md) started as a fork of Doris, so the two setups are built alike.

**The results are not official benchmark results.
Exact performance depends on a number of parameters.
You may get different results.
These examples are solely to illustrate how to use bexhoma and show the result evaluation.**

References:
1. [Apache Doris](https://doris.apache.org/)
1. [Apache Doris in Docker](https://hub.docker.com/r/apache/doris)
1. [TPC-H](https://www.tpc.org/tpch/)
1. [TPC-DS](https://www.tpc.org/tpcds/)
1. [Star Schema Benchmark](https://www.cs.umb.edu/~poneil/StarSchemaB.PDF)
1. [ClickBench](https://github.com/ClickHouse/ClickBench)


## Perform TPC-H Benchmark

You will have to change the node selectors there (to names of nodes, that exist in your cluster - or to leave out the corresponding parameters):
```bash
BEXHOMA_NODE_SUT="cl-worker36"
BEXHOMA_NODE_LOAD="cl-worker38"
BEXHOMA_NODE_BENCHMARK="cl-worker38"
BEXHOMA_NODES_WORKER="cl-worker36+cl-worker37+cl-worker29"
LOG_DIR="./logs_tests"
BEXHOMA_MS=10
BEXHOMA_STORAGE_CLASS="nvme"

mkdir -p $LOG_DIR
```

The experiment is run with the [tpch file](https://github.com/Beuth-Erdelt/Benchmark-Experiment-Host-Manager/blob/master/tpch.py).

Example:
```bash
bexhoma tpch \
  -dbms Doris \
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
  run &>$LOG_DIR/docs_tpch_doris.log
```

### Example Result

<details>
<summary>Show <a href="https://github.com/Beuth-Erdelt/Benchmark-Experiment-Host-Manager/blob/master/logs_tests/docs_tpch_doris_summary.md" target="_blank" rel="noopener">docs_tpch_doris.log</a></summary>

```markdown
## Show Summary

### Workload
TPC-H Queries SF=1
* Type: tpch
* Duration: 430s 
* Code: 1798471265
* This includes the reading queries of TPC-H.
* This experiment compares run time and resource consumption of TPC-H queries in different DBMS.
  * TPC-H (SF=1) data is loaded and benchmark is executed.
  * Query ordering is Q1 - Q22.
  * All instances use the same query parameters.
  * Timeout per query is 1800.
  * Data transfer volume per query is also measured.
  * Load durability is relaxed (-xld; restored after the load).
  * Experiment uses bexhoma version 0.14.4.
  * Experiment is limited to DBMS ['Doris'].
  * Import is handled by 8 processes (pods).
  * Loading is fixed to cl-worker38.
  * Benchmarking is fixed to cl-worker38.
  * SUT is fixed to cl-worker36.
  * Loading is tested with [1] threads, split into [8] pods.
  * Benchmarking is tested with [1] threads, split into [1] pods.
  * Benchmarking is run as [1] times the number of benchmarking pods.
  * Experiment is run once.
  * Maximum DBMS across the whole cluster is 10.
  * Experiment is stopped and removed from the cluster at the first failed test (-ff).
  * Loading is not checked for idleness: that needs monitoring (-m or -mc).
  * SUT requests 16 CPU and 64Gi RAM. CPU limit is 16. RAM limit is 64Gi.

### Connections
* doris-1-1-1-1-1 uses docker image apache/doris:all-in-one-4.1.5
  * RAM:2164173156352
  * CPU:INTEL(R) XEON(R) PLATINUM 8570
  * Cores:224
  * host:6.8.0-147-generic
  * node:cl-worker36
  * disk:686551
  * datadisk:684
  * cpu_list:0-223
  * requests_cpu:16
  * requests_memory:64Gi
  * limits_cpu:16
  * limits_memory:64Gi
  * resources_total: 16.0 CPU, 64.0 GiB RAM requested in 1 pods
    * sut: 1 x, 16.0 CPU, 64.0 GiB RAM
  * load_durability: relaxed
  * eval_parameters
    * code:1798471265

### Ingestion
* Doris-1: 50 of 50 units ok

### SUT Container Restarts
* bexhoma-sut-doris-1-1798471265-669b969fcd-gjpzx: 0

### Workflow

#### Actual

* DBMS Doris-1 - Experiment 1 Client 1: tpch (1 pods)

#### Planned

* DBMS Doris-1 - Experiment 1 Client 1: tpch (1 pods)

### Loading

#### Per Run

| DBMS      |   experiment_run |   SF |   time_load |   time_preload |   time_generate |   time_ingest |   time_postload |   loading_pods |   threads | tenant_id   | type_tenants   |   num_tenants | vol_tenants   |   Throughput [SF/h] | loading_inherited   |
|:----------|-----------------:|-----:|------------:|---------------:|----------------:|--------------:|----------------:|---------------:|----------:|:------------|:---------------|--------------:|:--------------|--------------------:|:--------------------|
| Doris-1-1 |                1 |    1 |       62.00 |          10.00 |           18.00 |          6.00 |           22.00 |              8 |         0 |             | None           |             0 | False         |               58.06 | False               |

### Benchmarking

#### Phase Factors

| phase       | configuration   |
|:------------|:----------------|
| doris-1-1-1 | Doris-1         |

One row per phase, with only the setup that differs between phases; everything else is the same for all phases. Columns are named as in the connection parameters: `pods` is the number of benchmarker pods of the phase, `host_requests_*`/`host_limits_*` are the SUT's resources, `arg_*` its DBMS arguments.

#### Per Connection

| connection      | phase       | job           |   experiment_run |   client |   benchmark_run |   child |   SF |   num_of_queries |   num_of_executions |   time [s] |   Geo Times [s] |   Power@Size [~Q/h] |   Throughput@Size |   tenant_id |
|:----------------|:------------|:--------------|-----------------:|---------:|----------------:|--------:|-----:|-----------------:|--------------------:|-----------:|----------------:|--------------------:|------------------:|------------:|
| doris-1-1-1-1-1 | doris-1-1-1 | doris-1-1-1-1 |                1 |        1 |               1 |       1 | 1.00 |               22 |                  22 |         10 |            0.13 |            30329.20 |           7920.00 |          -1 |

#### Per Phase

| DBMS        | phase       |   experiment_run |   client |   benchmark_run |   pod_count |   SF |   num_of_queries |   num_of_executions |   time [s] |   Geo Times [s] |   Power@Size [~Q/h] |   Throughput@Size |   tenant_id |
|:------------|:------------|-----------------:|---------:|----------------:|------------:|-----:|-----------------:|--------------------:|-----------:|----------------:|--------------------:|------------------:|------------:|
| doris-1-1-1 | doris-1-1-1 |                1 |        1 |               1 |           1 | 1.00 |               22 |                  22 |         10 |            0.13 |            30329.20 |           7920.00 |          -1 |

#### Query Completion per Phase

| phase       |   pods | Pricing Summary Report (TPC-H Q1)   | Minimum Cost Supplier Query (TPC-H Q2)   | Shipping Priority (TPC-H Q3)   | Order Priority Checking Query (TPC-H Q4)   | Local Supplier Volume (TPC-H Q5)   | Forecasting Revenue Change (TPC-H Q6)   | Volume Shipping Query (TPC-H Q7)   | National Market Share (TPC-H Q8)   | Product Type Profit Measure (TPC-H Q9)   | Returned Item Reporting Query (TPC-H Q10)   | Important Stock Identification (TPC-H Q11)   | Shipping Modes and Order Priority (TPC-H Q12)   | Customer Distribution (TPC-H Q13)   | Promotion Effect Query (TPC-H Q14)   | Top Supplier Query (TPC-H Q15)   | Parts/Supplier Relationship (TPC-H Q16)   | Small-Quantity-Order Revenue (TPC-H Q17)   | Large Volume Customer (TPC-H Q18)   | Discounted Revenue (TPC-H Q19)   | Potential Part Promotion (TPC-H Q20)   | Suppliers Who Kept Orders Waiting Query (TPC-H Q21)   | Global Sales Opportunity Query (TPC-H Q22)   | complete   |
|:------------|-------:|:------------------------------------|:-----------------------------------------|:-------------------------------|:-------------------------------------------|:-----------------------------------|:----------------------------------------|:-----------------------------------|:-----------------------------------|:-----------------------------------------|:--------------------------------------------|:---------------------------------------------|:------------------------------------------------|:------------------------------------|:-------------------------------------|:---------------------------------|:------------------------------------------|:-------------------------------------------|:------------------------------------|:---------------------------------|:---------------------------------------|:------------------------------------------------------|:---------------------------------------------|:-----------|
| doris-1-1-1 |      1 | 1/1                                 | 1/1                                      | 1/1                            | 1/1                                        | 1/1                                | 1/1                                     | 1/1                                | 1/1                                | 1/1                                      | 1/1                                         | 1/1                                          | 1/1                                             | 1/1                                 | 1/1                                  | 1/1                              | 1/1                                       | 1/1                                        | 1/1                                 | 1/1                              | 1/1                                    | 1/1                                                   | 1/1                                          | yes        |

Pods that completed each query, out of the pods the phase ran (`completed/pods`). Counted per phase, so a failure in one phase does not change another phase's row. `complete` = every pod completed every active query.

### Latency of Timer Execution [ms]
| Queries                                             |   doris-1-1-1-1-1 |
|:----------------------------------------------------|------------------:|
| Pricing Summary Report (TPC-H Q1)                   |            267.40 |
| Minimum Cost Supplier Query (TPC-H Q2)              |            170.87 |
| Shipping Priority (TPC-H Q3)                        |            135.93 |
| Order Priority Checking Query (TPC-H Q4)            |            141.84 |
| Local Supplier Volume (TPC-H Q5)                    |            165.67 |
| Forecasting Revenue Change (TPC-H Q6)               |             36.11 |
| Volume Shipping Query (TPC-H Q7)                    |            143.97 |
| National Market Share (TPC-H Q8)                    |            308.90 |
| Product Type Profit Measure (TPC-H Q9)              |            242.56 |
| Returned Item Reporting Query (TPC-H Q10)           |            144.71 |
| Important Stock Identification (TPC-H Q11)          |            129.98 |
| Shipping Modes and Order Priority (TPC-H Q12)       |            237.22 |
| Customer Distribution (TPC-H Q13)                   |             84.33 |
| Promotion Effect Query (TPC-H Q14)                  |             57.93 |
| Top Supplier Query (TPC-H Q15)                      |             53.17 |
| Parts/Supplier Relationship (TPC-H Q16)             |            139.58 |
| Small-Quantity-Order Revenue (TPC-H Q17)            |             62.66 |
| Large Volume Customer (TPC-H Q18)                   |             88.64 |
| Discounted Revenue (TPC-H Q19)                      |             52.90 |
| Potential Part Promotion (TPC-H Q20)                |             85.73 |
| Suppliers Who Kept Orders Waiting Query (TPC-H Q21) |            207.17 |
| Global Sales Opportunity Query (TPC-H Q22)          |             90.50 |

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
* TEST passed: No reconnects of the benchmarker
* TEST passed: All active queries counted in the totals
* TEST skipped: EXPLAIN captured for every active query (-se/--store-explain not used)
* TEST passed: Workflow as planned
* TEST passed: Results of all benchmarker pods
* TEST passed: Benchmarker pods without errors

Test successful!
```

</details>

All examples of this page are in the script [test-docs-doris.sh](https://github.com/Beuth-Erdelt/Benchmark-Experiment-Host-Manager/blob/master/scripts/test-docs-doris.sh).


## Perform TPC-H Benchmark with Monitoring

`-m` collects hardware metrics of the SUT, `-ma` the application metrics of frontend and backend (see [Application Metrics](#application-metrics)).

```bash
bexhoma tpch \
  -dbms Doris \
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
  run &>$LOG_DIR/docs_tpch_doris_monitoring.log
```

### Example Result

<details>
<summary>Show <a href="https://github.com/Beuth-Erdelt/Benchmark-Experiment-Host-Manager/blob/master/logs_tests/docs_tpch_doris_monitoring_summary.md" target="_blank" rel="noopener">docs_tpch_doris_monitoring.log</a></summary>

```markdown
## Show Summary

### Workload
TPC-H Queries SF=10
* Type: tpch
* Duration: 609s 
* Code: 1798471841
* This includes the reading queries of TPC-H.
* This experiment compares run time and resource consumption of TPC-H queries in different DBMS.
  * TPC-H (SF=10) data is loaded and benchmark is executed.
  * Query ordering is Q1 - Q22.
  * All instances use the same query parameters.
  * Timeout per query is 1800.
  * Data transfer volume per query is also measured.
  * Load durability is relaxed (-xld; restored after the load).
  * Experiment uses bexhoma version 0.14.4.
  * System metrics are monitored by a cluster-wide installation for the SUT.
  * Application metrics are monitored by sidecar containers.
  * Experiment is limited to DBMS ['Doris'].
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
  * Experiment is stopped and removed from the cluster at the first failed test (-ff).
  * Loading of a configuration is aborted when its SUT and loading pods stay idle (below 0.05 CPUs) for 15 minutes.
  * SUT requests 16 CPU and 64Gi RAM. CPU limit is 16. RAM limit is 64Gi.

### Connections
* doris-1-1-1-1-1 uses docker image apache/doris:all-in-one-4.1.5
  * RAM:2164173156352
  * CPU:INTEL(R) XEON(R) PLATINUM 8570
  * Cores:224
  * host:6.8.0-147-generic
  * node:cl-worker36
  * disk:691980
  * datadisk:6111
  * cpu_list:0-223
  * requests_cpu:16
  * requests_memory:64Gi
  * limits_cpu:16
  * limits_memory:64Gi
  * resources_total: 16.0 CPU, 64.0 GiB RAM requested in 1 pods
    * sut: 1 x, 16.0 CPU, 64.0 GiB RAM
  * load_durability: relaxed
  * eval_parameters
    * code:1798471841

### Ingestion
* Doris-1: 50 of 50 units ok

### SUT Container Restarts
* bexhoma-sut-doris-1-1798471841-6d4bb5d6bd-nv7v8: 0

### Workflow

#### Actual

* DBMS Doris-1 - Experiment 1 Client 1: tpch (1 pods)

#### Planned

* DBMS Doris-1 - Experiment 1 Client 1: tpch (1 pods)

### Loading

#### Per Run

| DBMS      |   experiment_run |   SF |   time_load |   time_preload |   time_generate |   time_ingest |   time_postload |   loading_pods |   threads | tenant_id   | type_tenants   |   num_tenants | vol_tenants   |   Throughput [SF/h] | loading_inherited   |
|:----------|-----------------:|-----:|------------:|---------------:|----------------:|--------------:|----------------:|---------------:|----------:|:------------|:---------------|--------------:|:--------------|--------------------:|:--------------------|
| Doris-1-1 |                1 |   10 |       86.00 |          12.00 |           19.00 |         40.00 |            6.00 |              8 |         0 |             | None           |             0 | False         |              418.60 | False               |

### Benchmarking

#### Phase Factors

| phase       | configuration   |
|:------------|:----------------|
| doris-1-1-1 | Doris-1         |

One row per phase, with only the setup that differs between phases; everything else is the same for all phases. Columns are named as in the connection parameters: `pods` is the number of benchmarker pods of the phase, `host_requests_*`/`host_limits_*` are the SUT's resources, `arg_*` its DBMS arguments.

#### Per Connection

| connection      | phase       | job           |   experiment_run |   client |   benchmark_run |   child |    SF |   num_of_queries |   num_of_executions |   time [s] |   Geo Times [s] |   Power@Size [~Q/h] |   Throughput@Size |   tenant_id |
|:----------------|:------------|:--------------|-----------------:|---------:|----------------:|--------:|------:|-----------------:|--------------------:|-----------:|----------------:|--------------------:|------------------:|------------:|
| doris-1-1-1-1-1 | doris-1-1-1 | doris-1-1-1-1 |                1 |        1 |               1 |       1 | 10.00 |               22 |                 220 |         79 |            0.16 |           267004.40 |         100253.16 |          -1 |

#### Per Phase

| DBMS        | phase       |   experiment_run |   client |   benchmark_run |   pod_count |    SF |   num_of_queries |   num_of_executions |   time [s] |   Geo Times [s] |   Power@Size [~Q/h] |   Throughput@Size |   tenant_id |
|:------------|:------------|-----------------:|---------:|----------------:|------------:|------:|-----------------:|--------------------:|-----------:|----------------:|--------------------:|------------------:|------------:|
| doris-1-1-1 | doris-1-1-1 |                1 |        1 |               1 |           1 | 10.00 |               22 |                 220 |         79 |            0.16 |           267004.40 |         100253.16 |          -1 |

#### Query Completion per Phase

| phase       |   pods | Pricing Summary Report (TPC-H Q1)   | Minimum Cost Supplier Query (TPC-H Q2)   | Shipping Priority (TPC-H Q3)   | Order Priority Checking Query (TPC-H Q4)   | Local Supplier Volume (TPC-H Q5)   | Forecasting Revenue Change (TPC-H Q6)   | Volume Shipping Query (TPC-H Q7)   | National Market Share (TPC-H Q8)   | Product Type Profit Measure (TPC-H Q9)   | Returned Item Reporting Query (TPC-H Q10)   | Important Stock Identification (TPC-H Q11)   | Shipping Modes and Order Priority (TPC-H Q12)   | Customer Distribution (TPC-H Q13)   | Promotion Effect Query (TPC-H Q14)   | Top Supplier Query (TPC-H Q15)   | Parts/Supplier Relationship (TPC-H Q16)   | Small-Quantity-Order Revenue (TPC-H Q17)   | Large Volume Customer (TPC-H Q18)   | Discounted Revenue (TPC-H Q19)   | Potential Part Promotion (TPC-H Q20)   | Suppliers Who Kept Orders Waiting Query (TPC-H Q21)   | Global Sales Opportunity Query (TPC-H Q22)   | complete   |
|:------------|-------:|:------------------------------------|:-----------------------------------------|:-------------------------------|:-------------------------------------------|:-----------------------------------|:----------------------------------------|:-----------------------------------|:-----------------------------------|:-----------------------------------------|:--------------------------------------------|:---------------------------------------------|:------------------------------------------------|:------------------------------------|:-------------------------------------|:---------------------------------|:------------------------------------------|:-------------------------------------------|:------------------------------------|:---------------------------------|:---------------------------------------|:------------------------------------------------------|:---------------------------------------------|:-----------|
| doris-1-1-1 |      1 | 1/1                                 | 1/1                                      | 1/1                            | 1/1                                        | 1/1                                | 1/1                                     | 1/1                                | 1/1                                | 1/1                                      | 1/1                                         | 1/1                                          | 1/1                                             | 1/1                                 | 1/1                                  | 1/1                              | 1/1                                       | 1/1                                        | 1/1                                 | 1/1                              | 1/1                                    | 1/1                                                   | 1/1                                          | yes        |

Pods that completed each query, out of the pods the phase ran (`completed/pods`). Counted per phase, so a failure in one phase does not change another phase's row. `complete` = every pod completed every active query.

### Latency of Timer Execution [ms]
| Queries                                             |   doris-1-1-1-1-1 |
|:----------------------------------------------------|------------------:|
| Pricing Summary Report (TPC-H Q1)                   |           1567.84 |
| Minimum Cost Supplier Query (TPC-H Q2)              |            186.47 |
| Shipping Priority (TPC-H Q3)                        |            102.05 |
| Order Priority Checking Query (TPC-H Q4)            |            113.24 |
| Local Supplier Volume (TPC-H Q5)                    |            127.69 |
| Forecasting Revenue Change (TPC-H Q6)               |             60.83 |
| Volume Shipping Query (TPC-H Q7)                    |            240.02 |
| National Market Share (TPC-H Q8)                    |            303.43 |
| Product Type Profit Measure (TPC-H Q9)              |            258.04 |
| Returned Item Reporting Query (TPC-H Q10)           |             91.76 |
| Important Stock Identification (TPC-H Q11)          |            159.95 |
| Shipping Modes and Order Priority (TPC-H Q12)       |            139.31 |
| Customer Distribution (TPC-H Q13)                   |            252.66 |
| Promotion Effect Query (TPC-H Q14)                  |            134.18 |
| Top Supplier Query (TPC-H Q15)                      |            106.03 |
| Parts/Supplier Relationship (TPC-H Q16)             |            181.31 |
| Small-Quantity-Order Revenue (TPC-H Q17)            |             88.12 |
| Large Volume Customer (TPC-H Q18)                   |            266.77 |
| Discounted Revenue (TPC-H Q19)                      |             69.99 |
| Potential Part Promotion (TPC-H Q20)                |            145.20 |
| Suppliers Who Kept Orders Waiting Query (TPC-H Q21) |            241.78 |
| Global Sales Opportunity Query (TPC-H Q22)          |             94.48 |

### Errors (failed queries)

No errors

### Warnings (result mismatch)

No warnings

### Monitoring

### Loading phase: SUT deployment

| DBMS          |   CPU [CPUs] |   Max CPU |   Max RAM [Gb] |   Max RAM Cached [Gb] |
|:--------------|-------------:|----------:|---------------:|----------------------:|
| doris-1-1-1-1 |       282.26 |      6.20 |           9.01 |                  9.65 |

### Benchmarking phase: SUT deployment

| DBMS          |   CPU [CPUs] |   Max CPU |   Max RAM [Gb] |   Max RAM Cached [Gb] |
|:--------------|-------------:|----------:|---------------:|----------------------:|
| doris-1-1-1-1 |       501.96 |      9.77 |          12.52 |                 19.84 |

### Application Metrics

#### Loading phase: SUT deployment

| DBMS          |   Queries [queries/s] |   Failed Queries [count] |   Query Latency, 99th Percentile [ms] |   Rows Read [rows/s] |   Data Read [MiB/s] |
|:--------------|----------------------:|-------------------------:|--------------------------------------:|---------------------:|--------------------:|
| doris-1-1-1-1 |                  0.01 |                     0.00 |                                 14.00 |            324266.19 |                0.00 |

#### Benchmarking phase: SUT deployment

| DBMS          |   Queries [queries/s] |   Failed Queries [count] |   Query Latency, 99th Percentile [ms] |   Rows Read [rows/s] |   Data Read [MiB/s] |
|:--------------|----------------------:|-------------------------:|--------------------------------------:|---------------------:|--------------------:|
| doris-1-1-1-1 |                  0.61 |                     0.00 |                               1712.00 |         555364940.57 |            13747.13 |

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
* TEST passed: No reconnects of the benchmarker
* TEST passed: All active queries counted in the totals
* TEST skipped: EXPLAIN captured for every active query (-se/--store-explain not used)
* TEST passed: Workflow as planned
* TEST passed: Results of all benchmarker pods
* TEST passed: Benchmarker pods without errors

Test successful!
```

</details>


## Use Persistent Storage

The second repetition (`-nc 2`) finds the data on the volume.

```bash
bexhoma tpch \
  -dbms Doris \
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
  run &>$LOG_DIR/docs_tpch_doris_storage.log
```

### Example Result

<details>
<summary>Show <a href="https://github.com/Beuth-Erdelt/Benchmark-Experiment-Host-Manager/blob/master/logs_tests/docs_tpch_doris_storage_summary.md" target="_blank" rel="noopener">docs_tpch_doris_storage.log</a></summary>

```markdown
## Show Summary

### Workload
TPC-H Queries SF=10
* Type: tpch
* Duration: 717s 
* Code: 1798472558
* This includes the reading queries of TPC-H.
* This experiment compares run time and resource consumption of TPC-H queries in different DBMS.
  * TPC-H (SF=10) data is loaded and benchmark is executed.
  * Query ordering is Q1 - Q22.
  * All instances use the same query parameters.
  * Timeout per query is 1800.
  * Data transfer volume per query is also measured.
  * Load durability is relaxed (-xld; restored after the load).
  * Experiment uses bexhoma version 0.14.4.
  * System metrics are monitored by a cluster-wide installation for the SUT.
  * Application metrics are monitored by sidecar containers.
  * Experiment is limited to DBMS ['Doris'].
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
  * Experiment is stopped and removed from the cluster at the first failed test (-ff).
  * Loading of a configuration is aborted when its SUT and loading pods stay idle (below 0.05 CPUs) for 15 minutes.
  * SUT requests 16 CPU and 64Gi RAM. CPU limit is 16. RAM limit is 64Gi.

### Connections
* doris-1-1-1-1-1 uses docker image apache/doris:all-in-one-4.1.5
  * RAM:2164173156352
  * CPU:INTEL(R) XEON(R) PLATINUM 8570
  * Cores:224
  * host:6.8.0-147-generic
  * node:cl-worker36
  * disk:685962
  * datadisk:5518
  * volume_size:49G
  * volume_used:5.4G
  * cpu_list:0-223
  * requests_cpu:16
  * requests_memory:64Gi
  * limits_cpu:16
  * limits_memory:64Gi
  * resources_total: 16.0 CPU, 64.0 GiB RAM requested in 1 pods
    * sut: 1 x, 16.0 CPU, 64.0 GiB RAM
  * load_durability: relaxed
  * eval_parameters
    * code:1798472558
* doris-1-2-1-1-1 uses docker image apache/doris:all-in-one-4.1.5
  * RAM:2164173156352
  * CPU:INTEL(R) XEON(R) PLATINUM 8570
  * Cores:224
  * host:6.8.0-147-generic
  * node:cl-worker36
  * disk:685965
  * datadisk:5518
  * volume_size:49G
  * volume_used:5.4G
  * cpu_list:0-223
  * requests_cpu:16
  * requests_memory:64Gi
  * limits_cpu:16
  * limits_memory:64Gi
  * resources_total: 16.0 CPU, 64.0 GiB RAM requested in 1 pods
    * sut: 1 x, 16.0 CPU, 64.0 GiB RAM
  * load_durability: relaxed
  * eval_parameters
    * code:1798472558

### Inherited Loading
* loading skipped, loading times copied from an earlier repetition: Doris-1-2

### Data Parameters of Reused Volumes
* Doris-1: DDL values of the volume: table_type=duplicate, partition_orders=none, partition_lineitem=none, buckets=auto, compression=lz4, replication_num=default, colocate_orders=off, colocate_part=off, bloom_lineitem=off, bloom_orders=off, bloom_partsupp=off
* Doris-1: loading values of the volume: script=Schema, indexing=Checks

### Ingestion
* Doris-1: 50 of 50 units ok

### SUT Container Restarts
* bexhoma-sut-doris-1-1798472558-66459485f7-q59xc: 0
* bexhoma-sut-doris-1-1798472558-6965d856f6-255zd: 0

### Workflow

#### Actual

* DBMS Doris-1 - Experiment 1 Client 1: tpch (1 pods)
* DBMS Doris-1 - Experiment 2 Client 1: tpch (1 pods)

#### Planned

* DBMS Doris-1 - Experiment 1 Client 1: tpch (1 pods)
* DBMS Doris-1 - Experiment 2 Client 1: tpch (1 pods)

### Loading

#### Per Run

| DBMS      |   experiment_run |   SF |   time_load |   time_preload |   time_generate |   time_ingest |   time_postload |   loading_pods |   threads | tenant_id   | type_tenants   |   num_tenants | vol_tenants   |   Throughput [SF/h] | loading_inherited   |
|:----------|-----------------:|-----:|------------:|---------------:|----------------:|--------------:|----------------:|---------------:|----------:|:------------|:---------------|--------------:|:--------------|--------------------:|:--------------------|
| Doris-1-1 |                1 |   10 |       91.00 |           8.00 |           18.00 |         45.00 |            8.00 |              8 |         0 |             | None           |             0 | False         |              395.60 | False               |
| Doris-1-2 |                2 |   10 |       91.00 |           8.00 |           18.00 |         45.00 |            8.00 |              8 |         0 |             | None           |             0 | False         |              395.60 | True                |

### Benchmarking

#### Phase Factors

| phase       | configuration   |   experiment_run |
|:------------|:----------------|-----------------:|
| doris-1-1-1 | Doris-1         |                1 |
| doris-1-2-1 | Doris-1         |                2 |

One row per phase, with only the setup that differs between phases; everything else is the same for all phases. Columns are named as in the connection parameters: `pods` is the number of benchmarker pods of the phase, `host_requests_*`/`host_limits_*` are the SUT's resources, `arg_*` its DBMS arguments.

#### Per Connection

| connection      | phase       | job           |   experiment_run |   client |   benchmark_run |   child |    SF |   num_of_queries |   num_of_executions |   time [s] |   Geo Times [s] |   Power@Size [~Q/h] |   Throughput@Size |   tenant_id |
|:----------------|:------------|:--------------|-----------------:|---------:|----------------:|--------:|------:|-----------------:|--------------------:|-----------:|----------------:|--------------------:|------------------:|------------:|
| doris-1-1-1-1-1 | doris-1-1-1 | doris-1-1-1-1 |                1 |        1 |               1 |       1 | 10.00 |               22 |                  22 |         13 |            0.24 |           163294.97 |          60923.08 |          -1 |
| doris-1-2-1-1-1 | doris-1-2-1 | doris-1-2-1-1 |                2 |        1 |               1 |       1 | 10.00 |               22 |                  22 |         14 |            0.28 |           139927.92 |          56571.43 |          -1 |

#### Per Phase

| DBMS        | phase       |   experiment_run |   client |   benchmark_run |   pod_count |    SF |   num_of_queries |   num_of_executions |   time [s] |   Geo Times [s] |   Power@Size [~Q/h] |   Throughput@Size |   tenant_id |
|:------------|:------------|-----------------:|---------:|----------------:|------------:|------:|-----------------:|--------------------:|-----------:|----------------:|--------------------:|------------------:|------------:|
| doris-1-1-1 | doris-1-1-1 |                1 |        1 |               1 |           1 | 10.00 |               22 |                  22 |         13 |            0.24 |           163294.97 |          60923.08 |          -1 |
| doris-1-2-1 | doris-1-2-1 |                2 |        1 |               1 |           1 | 10.00 |               22 |                  22 |         14 |            0.28 |           139927.92 |          56571.43 |          -1 |

#### Query Completion per Phase

| phase       |   pods | Pricing Summary Report (TPC-H Q1)   | Minimum Cost Supplier Query (TPC-H Q2)   | Shipping Priority (TPC-H Q3)   | Order Priority Checking Query (TPC-H Q4)   | Local Supplier Volume (TPC-H Q5)   | Forecasting Revenue Change (TPC-H Q6)   | Volume Shipping Query (TPC-H Q7)   | National Market Share (TPC-H Q8)   | Product Type Profit Measure (TPC-H Q9)   | Returned Item Reporting Query (TPC-H Q10)   | Important Stock Identification (TPC-H Q11)   | Shipping Modes and Order Priority (TPC-H Q12)   | Customer Distribution (TPC-H Q13)   | Promotion Effect Query (TPC-H Q14)   | Top Supplier Query (TPC-H Q15)   | Parts/Supplier Relationship (TPC-H Q16)   | Small-Quantity-Order Revenue (TPC-H Q17)   | Large Volume Customer (TPC-H Q18)   | Discounted Revenue (TPC-H Q19)   | Potential Part Promotion (TPC-H Q20)   | Suppliers Who Kept Orders Waiting Query (TPC-H Q21)   | Global Sales Opportunity Query (TPC-H Q22)   | complete   |
|:------------|-------:|:------------------------------------|:-----------------------------------------|:-------------------------------|:-------------------------------------------|:-----------------------------------|:----------------------------------------|:-----------------------------------|:-----------------------------------|:-----------------------------------------|:--------------------------------------------|:---------------------------------------------|:------------------------------------------------|:------------------------------------|:-------------------------------------|:---------------------------------|:------------------------------------------|:-------------------------------------------|:------------------------------------|:---------------------------------|:---------------------------------------|:------------------------------------------------------|:---------------------------------------------|:-----------|
| doris-1-1-1 |      1 | 1/1                                 | 1/1                                      | 1/1                            | 1/1                                        | 1/1                                | 1/1                                     | 1/1                                | 1/1                                | 1/1                                      | 1/1                                         | 1/1                                          | 1/1                                             | 1/1                                 | 1/1                                  | 1/1                              | 1/1                                       | 1/1                                        | 1/1                                 | 1/1                              | 1/1                                    | 1/1                                                   | 1/1                                          | yes        |
| doris-1-2-1 |      1 | 1/1                                 | 1/1                                      | 1/1                            | 1/1                                        | 1/1                                | 1/1                                     | 1/1                                | 1/1                                | 1/1                                      | 1/1                                         | 1/1                                          | 1/1                                             | 1/1                                 | 1/1                                  | 1/1                              | 1/1                                       | 1/1                                        | 1/1                                 | 1/1                              | 1/1                                    | 1/1                                                   | 1/1                                          | yes        |

Pods that completed each query, out of the pods the phase ran (`completed/pods`). Counted per phase, so a failure in one phase does not change another phase's row. `complete` = every pod completed every active query.

### Latency of Timer Execution [ms]
| Queries                                             |   doris-1-1-1-1-1 |   doris-1-2-1-1-1 |
|:----------------------------------------------------|------------------:|------------------:|
| Pricing Summary Report (TPC-H Q1)                   |           1814.24 |           1732.48 |
| Minimum Cost Supplier Query (TPC-H Q2)              |            311.42 |            768.07 |
| Shipping Priority (TPC-H Q3)                        |            253.83 |            341.20 |
| Order Priority Checking Query (TPC-H Q4)            |            170.05 |            198.55 |
| Local Supplier Volume (TPC-H Q5)                    |            330.94 |            336.09 |
| Forecasting Revenue Change (TPC-H Q6)               |             93.81 |             79.11 |
| Volume Shipping Query (TPC-H Q7)                    |            199.44 |            363.30 |
| National Market Share (TPC-H Q8)                    |            400.72 |            399.41 |
| Product Type Profit Measure (TPC-H Q9)              |            392.64 |            395.89 |
| Returned Item Reporting Query (TPC-H Q10)           |            191.95 |            227.43 |
| Important Stock Identification (TPC-H Q11)          |            161.91 |            193.36 |
| Shipping Modes and Order Priority (TPC-H Q12)       |             97.15 |            147.27 |
| Customer Distribution (TPC-H Q13)                   |            394.49 |            438.69 |
| Promotion Effect Query (TPC-H Q14)                  |            144.97 |            122.08 |
| Top Supplier Query (TPC-H Q15)                      |            131.68 |            165.48 |
| Parts/Supplier Relationship (TPC-H Q16)             |            241.41 |            198.94 |
| Small-Quantity-Order Revenue (TPC-H Q17)            |             98.13 |            131.24 |
| Large Volume Customer (TPC-H Q18)                   |            709.19 |            716.79 |
| Discounted Revenue (TPC-H Q19)                      |             87.42 |            102.23 |
| Potential Part Promotion (TPC-H Q20)                |            154.97 |            171.25 |
| Suppliers Who Kept Orders Waiting Query (TPC-H Q21) |            274.94 |            340.89 |
| Global Sales Opportunity Query (TPC-H Q22)          |            105.74 |            121.06 |

### Errors (failed queries)

No errors

### Warnings (result mismatch)

No warnings

### Monitoring

### Loading phase: SUT deployment

| DBMS          |   CPU [CPUs] |   Max CPU |   Max RAM [Gb] |   Max RAM Cached [Gb] |
|:--------------|-------------:|----------:|---------------:|----------------------:|
| doris-1-1-1-1 |       285.97 |      7.64 |           5.15 |                 10.90 |

### Benchmarking phase: SUT deployment

| DBMS          | CPU [CPUs]   |   Max CPU |   Max RAM [Gb] |   Max RAM Cached [Gb] |
|:--------------|:-------------|----------:|---------------:|----------------------:|
| doris-1-1-1-1 | n/a          |      3.05 |          11.26 |                 18.85 |
| doris-1-2-1-1 | n/a          |      0.88 |           2.61 |                  2.62 |

### Application Metrics

#### Loading phase: SUT deployment

| DBMS          |   Queries [queries/s] |   Failed Queries [count] |   Query Latency, 99th Percentile [ms] |   Rows Read [rows/s] |   Data Read [MiB/s] |
|:--------------|----------------------:|-------------------------:|--------------------------------------:|---------------------:|--------------------:|
| doris-1-1-1-1 |                  0.01 |                     0.00 |                                 16.00 |            323953.53 |                0.00 |

#### Benchmarking phase: SUT deployment

| DBMS          |   Queries [queries/s] |   Failed Queries [count] |   Query Latency, 99th Percentile [ms] |   Rows Read [rows/s] |   Data Read [MiB/s] |
|:--------------|----------------------:|-------------------------:|--------------------------------------:|---------------------:|--------------------:|
| doris-1-1-1-1 |                  0.08 |                     0.00 |                               1752.00 |           1270139.58 |               14.69 |
| doris-1-2-1-1 |                  0.00 |                     0.00 |                                 12.00 |          45271749.23 |             1272.40 |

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
* TEST passed: No reconnects of the benchmarker
* TEST passed: All active queries counted in the totals
* TEST skipped: EXPLAIN captured for every active query (-se/--store-explain not used)
* TEST passed: Workflow as planned
* TEST passed: Results of all benchmarker pods
* TEST passed: Benchmarker pods without errors

Test successful!
```

</details>


## Variants of the Schema

The key model as a factor, with a refresh stream (see [DDL parameters](#schema-and-scripts)):

```bash
bexhoma tpch \
  -dbms Doris \
  -sf 1 \
  -xddl table_type=duplicate,unique \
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
  run &>$LOG_DIR/docs_tpch_doris_ddl.log
```

### Example Result

<details>
<summary>Show <a href="https://github.com/Beuth-Erdelt/Benchmark-Experiment-Host-Manager/blob/master/logs_tests/docs_tpch_doris_ddl_summary.md" target="_blank" rel="noopener">docs_tpch_doris_ddl.log</a></summary>

```markdown
## Show Summary

### Workload
TPC-H Queries SF=1
* Type: tpch
* Duration: 530s 
* Code: 1798473373
* This includes the reading queries of TPC-H.
* This experiment compares run time and resource consumption of TPC-H queries in different DBMS.
  * TPC-H (SF=1) data is loaded and benchmark is executed.
  * Query ordering is Q1 - Q22.
  * All instances use the same query parameters.
  * Timeout per query is 1800.
  * A TPC-H refresh stream (RF1+RF2) runs in parallel, with 3 pair(s) applied per round.
  * DDL parameters: table_type=duplicate,unique.
  * Load durability is relaxed (-xld; restored after the load).
  * Experiment uses bexhoma version 0.14.4.
  * Experiment is limited to DBMS ['Doris'].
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
  * Experiment is stopped and removed from the cluster at the first failed test (-ff).
  * Loading is not checked for idleness: that needs monitoring (-m or -mc).
  * SUT requests 16 CPU and 64Gi RAM. CPU limit is 16. RAM limit is 64Gi.

### Connections
* doris-1-1-1-1-1 uses docker image apache/doris:all-in-one-4.1.5
  * RAM:2164173156352
  * CPU:INTEL(R) XEON(R) PLATINUM 8570
  * Cores:224
  * host:6.8.0-147-generic
  * node:cl-worker36
  * disk:687423
  * datadisk:684
  * cpu_list:0-223
  * requests_cpu:16
  * requests_memory:64Gi
  * limits_cpu:16
  * limits_memory:64Gi
  * resources_total: 16.0 CPU, 64.0 GiB RAM requested in 1 pods
    * sut: 1 x, 16.0 CPU, 64.0 GiB RAM
  * load_durability: relaxed
  * eval_parameters
    * code:1798473373
    * ddl_table_type:duplicate
* doris-1-1-1-1-2 uses docker image apache/doris:all-in-one-4.1.5
  * RAM:2164173156352
  * CPU:INTEL(R) XEON(R) PLATINUM 8570
  * Cores:224
  * host:6.8.0-147-generic
  * node:cl-worker36
  * disk:687423
  * datadisk:684
  * cpu_list:0-223
  * requests_cpu:16
  * requests_memory:64Gi
  * limits_cpu:16
  * limits_memory:64Gi
  * resources_total: 16.0 CPU, 64.0 GiB RAM requested in 1 pods
    * sut: 1 x, 16.0 CPU, 64.0 GiB RAM
  * load_durability: relaxed
  * eval_parameters
    * code:1798473373
    * ddl_table_type:duplicate
* doris-1-1-1-1-3 uses docker image apache/doris:all-in-one-4.1.5
  * RAM:2164173156352
  * CPU:INTEL(R) XEON(R) PLATINUM 8570
  * Cores:224
  * host:6.8.0-147-generic
  * node:cl-worker36
  * disk:687423
  * datadisk:684
  * cpu_list:0-223
  * requests_cpu:16
  * requests_memory:64Gi
  * limits_cpu:16
  * limits_memory:64Gi
  * resources_total: 16.0 CPU, 64.0 GiB RAM requested in 1 pods
    * sut: 1 x, 16.0 CPU, 64.0 GiB RAM
  * load_durability: relaxed
  * eval_parameters
    * code:1798473373
    * ddl_table_type:duplicate
* doris-2-1-1-1-1 uses docker image apache/doris:all-in-one-4.1.5
  * RAM:2164173156352
  * CPU:INTEL(R) XEON(R) PLATINUM 8570
  * Cores:224
  * host:6.8.0-147-generic
  * node:cl-worker36
  * disk:687907
  * datadisk:707
  * cpu_list:0-223
  * requests_cpu:16
  * requests_memory:64Gi
  * limits_cpu:16
  * limits_memory:64Gi
  * resources_total: 16.0 CPU, 64.0 GiB RAM requested in 1 pods
    * sut: 1 x, 16.0 CPU, 64.0 GiB RAM
  * load_durability: relaxed
  * eval_parameters
    * code:1798473373
    * ddl_table_type:unique
* doris-2-1-1-1-2 uses docker image apache/doris:all-in-one-4.1.5
  * RAM:2164173156352
  * CPU:INTEL(R) XEON(R) PLATINUM 8570
  * Cores:224
  * host:6.8.0-147-generic
  * node:cl-worker36
  * disk:687907
  * datadisk:707
  * cpu_list:0-223
  * requests_cpu:16
  * requests_memory:64Gi
  * limits_cpu:16
  * limits_memory:64Gi
  * resources_total: 16.0 CPU, 64.0 GiB RAM requested in 1 pods
    * sut: 1 x, 16.0 CPU, 64.0 GiB RAM
  * load_durability: relaxed
  * eval_parameters
    * code:1798473373
    * ddl_table_type:unique
* doris-2-1-1-1-3 uses docker image apache/doris:all-in-one-4.1.5
  * RAM:2164173156352
  * CPU:INTEL(R) XEON(R) PLATINUM 8570
  * Cores:224
  * host:6.8.0-147-generic
  * node:cl-worker36
  * disk:687907
  * datadisk:707
  * cpu_list:0-223
  * requests_cpu:16
  * requests_memory:64Gi
  * limits_cpu:16
  * limits_memory:64Gi
  * resources_total: 16.0 CPU, 64.0 GiB RAM requested in 1 pods
    * sut: 1 x, 16.0 CPU, 64.0 GiB RAM
  * load_durability: relaxed
  * eval_parameters
    * code:1798473373
    * ddl_table_type:unique

### Ingestion
* Doris-1: 50 of 50 units ok
* Doris-2: 50 of 50 units ok

### SUT Container Restarts
* bexhoma-sut-doris-1-1798473373-7f68569b86-sdxfz: 0
* bexhoma-sut-doris-2-1798473373-74c77857b6-st4g6: 0

### Workflow

#### Actual

* DBMS Doris-1 - Experiment 1 Client 1: tpch (3 pods), tpch_refresh (1 pods)
* DBMS Doris-2 - Experiment 1 Client 1: tpch (3 pods), tpch_refresh (1 pods)

#### Planned

* DBMS Doris-1 - Experiment 1 Client 1: tpch (3 pods), tpch_refresh (1 pods)
* DBMS Doris-2 - Experiment 1 Client 1: tpch (3 pods), tpch_refresh (1 pods)

### Loading

#### Per Run

| DBMS      |   experiment_run |   SF |   time_load |   time_preload |   time_generate |   time_ingest |   time_postload |   loading_pods |   threads | tenant_id   | type_tenants   |   num_tenants | vol_tenants   |   Throughput [SF/h] | loading_inherited   |
|:----------|-----------------:|-----:|------------:|---------------:|----------------:|--------------:|----------------:|---------------:|----------:|:------------|:---------------|--------------:|:--------------|--------------------:|:--------------------|
| Doris-1-1 |                1 |    1 |       45.00 |           9.00 |           18.00 |          5.00 |            5.00 |              8 |         0 |             | None           |             0 | False         |               80.00 | False               |
| Doris-2-1 |                1 |    1 |       57.00 |          10.00 |           26.00 |          6.00 |            7.00 |              8 |         0 |             | None           |             0 | False         |               63.16 | False               |

### Benchmarking

#### Phase Factors

| phase       | configuration   |
|:------------|:----------------|
| doris-1-1-1 | Doris-1         |
| doris-2-1-1 | Doris-2         |

One row per phase, with only the setup that differs between phases; everything else is the same for all phases. Columns are named as in the connection parameters: `pods` is the number of benchmarker pods of the phase, `host_requests_*`/`host_limits_*` are the SUT's resources, `arg_*` its DBMS arguments.

#### Per Connection

| connection      | phase       | job           |   experiment_run |   client |   benchmark_run |   child |   SF |   num_of_queries |   num_of_executions |   time [s] |   Geo Times [s] |   Power@Size [~Q/h] |   Throughput@Size |   tenant_id |
|:----------------|:------------|:--------------|-----------------:|---------:|----------------:|--------:|-----:|-----------------:|--------------------:|-----------:|----------------:|--------------------:|------------------:|------------:|
| doris-1-1-1-1-1 | doris-1-1-1 | doris-1-1-1-1 |                1 |        1 |               1 |       1 | 1.00 |               22 |                  22 |          9 |            0.24 |            15062.29 |           8800.00 |          -1 |
| doris-1-1-1-1-2 | doris-1-1-1 | doris-1-1-1-1 |                1 |        1 |               1 |       2 | 1.00 |               22 |                  22 |          9 |            0.20 |            17910.93 |           8800.00 |          -1 |
| doris-1-1-1-1-3 | doris-1-1-1 | doris-1-1-1-1 |                1 |        1 |               1 |       3 | 1.00 |               22 |                  22 |          9 |            0.20 |            18364.87 |           8800.00 |          -1 |
| doris-2-1-1-1-1 | doris-2-1-1 | doris-2-1-1-1 |                1 |        1 |               1 |       1 | 1.00 |               22 |                  22 |          7 |            0.17 |            21517.74 |          11314.29 |          -1 |
| doris-2-1-1-1-2 | doris-2-1-1 | doris-2-1-1-1 |                1 |        1 |               1 |       2 | 1.00 |               22 |                  22 |          8 |            0.24 |            15073.04 |           9900.00 |          -1 |
| doris-2-1-1-1-3 | doris-2-1-1 | doris-2-1-1-1 |                1 |        1 |               1 |       3 | 1.00 |               22 |                  22 |          7 |            0.16 |            21938.76 |          11314.29 |          -1 |

#### Per Phase

| DBMS        | phase       |   experiment_run |   client |   benchmark_run |   pod_count |   SF |   num_of_queries |   num_of_executions |   time [s] |   Geo Times [s] |   Power@Size [~Q/h] |   Throughput@Size |   tenant_id |
|:------------|:------------|-----------------:|---------:|----------------:|------------:|-----:|-----------------:|--------------------:|-----------:|----------------:|--------------------:|------------------:|------------:|
| doris-1-1-1 | doris-1-1-1 |                1 |        1 |               1 |           3 | 1.00 |               66 |                  66 |          9 |            0.21 |            17047.70 |          26400.00 |          -1 |
| doris-2-1-1 | doris-2-1-1 |                1 |        1 |               1 |           3 | 1.00 |               66 |                  66 |          8 |            0.19 |            19234.01 |          29700.00 |          -1 |

#### Query Completion per Phase

| phase       |   pods | Pricing Summary Report (TPC-H Q1)   | Minimum Cost Supplier Query (TPC-H Q2)   | Shipping Priority (TPC-H Q3)   | Order Priority Checking Query (TPC-H Q4)   | Local Supplier Volume (TPC-H Q5)   | Forecasting Revenue Change (TPC-H Q6)   | Volume Shipping Query (TPC-H Q7)   | National Market Share (TPC-H Q8)   | Product Type Profit Measure (TPC-H Q9)   | Returned Item Reporting Query (TPC-H Q10)   | Important Stock Identification (TPC-H Q11)   | Shipping Modes and Order Priority (TPC-H Q12)   | Customer Distribution (TPC-H Q13)   | Promotion Effect Query (TPC-H Q14)   | Top Supplier Query (TPC-H Q15)   | Parts/Supplier Relationship (TPC-H Q16)   | Small-Quantity-Order Revenue (TPC-H Q17)   | Large Volume Customer (TPC-H Q18)   | Discounted Revenue (TPC-H Q19)   | Potential Part Promotion (TPC-H Q20)   | Suppliers Who Kept Orders Waiting Query (TPC-H Q21)   | Global Sales Opportunity Query (TPC-H Q22)   | complete   |
|:------------|-------:|:------------------------------------|:-----------------------------------------|:-------------------------------|:-------------------------------------------|:-----------------------------------|:----------------------------------------|:-----------------------------------|:-----------------------------------|:-----------------------------------------|:--------------------------------------------|:---------------------------------------------|:------------------------------------------------|:------------------------------------|:-------------------------------------|:---------------------------------|:------------------------------------------|:-------------------------------------------|:------------------------------------|:---------------------------------|:---------------------------------------|:------------------------------------------------------|:---------------------------------------------|:-----------|
| doris-1-1-1 |      3 | 3/3                                 | 3/3                                      | 3/3                            | 3/3                                        | 3/3                                | 3/3                                     | 3/3                                | 3/3                                | 3/3                                      | 3/3                                         | 3/3                                          | 3/3                                             | 3/3                                 | 3/3                                  | 3/3                              | 3/3                                       | 3/3                                        | 3/3                                 | 3/3                              | 3/3                                    | 3/3                                                   | 3/3                                          | yes        |
| doris-2-1-1 |      3 | 3/3                                 | 3/3                                      | 3/3                            | 3/3                                        | 3/3                                | 3/3                                     | 3/3                                | 3/3                                | 3/3                                      | 3/3                                         | 3/3                                          | 3/3                                             | 3/3                                 | 3/3                                  | 3/3                              | 3/3                                       | 3/3                                        | 3/3                                 | 3/3                              | 3/3                                    | 3/3                                                   | 3/3                                          | yes        |

Pods that completed each query, out of the pods the phase ran (`completed/pods`). Counted per phase, so a failure in one phase does not change another phase's row. `complete` = every pod completed every active query.

### tpch_refresh

| connection      | phase       | job           |   experiment_run |   client |   benchmark_run |   pod_count | benchmark_begin     | benchmark_end       |   benchmark_duration |
|:----------------|:------------|:--------------|-----------------:|---------:|----------------:|------------:|:--------------------|:--------------------|---------------------:|
| doris-1-1-1-2-1 | doris-1-1-1 | doris-1-1-1-2 |                1 |        1 |               2 |           1 | 2026-12-28 17:02:54 | 2026-12-28 17:02:55 |                    1 |
| doris-2-1-1-2-1 | doris-2-1-1 | doris-2-1-1-2 |                1 |        1 |               2 |           1 | 2026-12-28 17:03:51 | 2026-12-28 17:03:54 |                    3 |

### Latency of Timer Execution [ms]
| Queries                                             |   doris-1-1-1-1-1 |   doris-1-1-1-1-2 |   doris-1-1-1-1-3 |   doris-2-1-1-1-1 |   doris-2-1-1-1-2 |   doris-2-1-1-1-3 |
|:----------------------------------------------------|------------------:|------------------:|------------------:|------------------:|------------------:|------------------:|
| Pricing Summary Report (TPC-H Q1)                   |            450.13 |            448.63 |            324.75 |            294.28 |            261.77 |            483.15 |
| Minimum Cost Supplier Query (TPC-H Q2)              |            304.21 |            300.11 |            222.15 |             19.49 |            181.27 |             10.64 |
| Shipping Priority (TPC-H Q3)                        |            139.67 |            251.99 |            250.22 |            173.83 |            137.89 |            175.00 |
| Order Priority Checking Query (TPC-H Q4)            |            226.49 |            503.22 |            502.78 |            475.46 |            330.60 |            474.00 |
| Local Supplier Volume (TPC-H Q5)                    |            551.31 |            275.52 |            266.48 |            384.93 |            207.49 |            384.27 |
| Forecasting Revenue Change (TPC-H Q6)               |            133.41 |             31.93 |             32.91 |             37.97 |            288.44 |             42.73 |
| Volume Shipping Query (TPC-H Q7)                    |            138.74 |            368.68 |            372.92 |            321.40 |            560.83 |            421.69 |
| National Market Share (TPC-H Q8)                    |            507.19 |            773.85 |            775.07 |            771.63 |            338.04 |            754.52 |
| Product Type Profit Measure (TPC-H Q9)              |            553.39 |            343.36 |            343.35 |            380.05 |            394.64 |            387.08 |
| Returned Item Reporting Query (TPC-H Q10)           |            298.47 |            223.01 |            225.55 |            120.74 |            156.99 |            138.58 |
| Important Stock Identification (TPC-H Q11)          |            231.13 |             18.27 |             20.14 |             13.88 |            614.47 |             12.25 |
| Shipping Modes and Order Priority (TPC-H Q12)       |            306.25 |            551.94 |            507.88 |            446.13 |            383.97 |            459.84 |
| Customer Distribution (TPC-H Q13)                   |            453.98 |            198.15 |            195.42 |            288.85 |             84.55 |            274.71 |
| Promotion Effect Query (TPC-H Q14)                  |            192.60 |            122.15 |            115.36 |            127.74 |            382.24 |            125.70 |
| Top Supplier Query (TPC-H Q15)                      |            121.47 |            100.25 |             97.98 |            144.08 |            134.84 |             91.12 |
| Parts/Supplier Relationship (TPC-H Q16)             |            291.05 |            156.03 |            205.32 |            204.35 |            434.69 |            302.11 |
| Small-Quantity-Order Revenue (TPC-H Q17)            |             66.39 |            229.22 |            228.16 |            125.59 |            148.80 |            130.82 |
| Large Volume Customer (TPC-H Q18)                   |            257.22 |            370.59 |            367.50 |            216.82 |            170.16 |            379.06 |
| Discounted Revenue (TPC-H Q19)                      |            136.83 |             66.12 |             66.82 |            192.91 |             84.88 |             51.79 |
| Potential Part Promotion (TPC-H Q20)                |            215.60 |            183.06 |            177.31 |            131.34 |            334.89 |            163.75 |
| Suppliers Who Kept Orders Waiting Query (TPC-H Q21) |            313.12 |            296.69 |            308.40 |            260.21 |            321.41 |            235.69 |
| Global Sales Opportunity Query (TPC-H Q22)          |            165.36 |            122.41 |            106.54 |             86.76 |            132.36 |             85.03 |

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
* TEST passed: No reconnects of the benchmarker
* TEST passed: All active queries counted in the totals
* TEST skipped: EXPLAIN captured for every active query (-se/--store-explain not used)
* TEST passed: Workflow as planned
* TEST passed: Results of all benchmarker pods
* TEST passed: Benchmarker pods without errors
* TEST passed: tpch_refresh: Every job has a duration

Test successful!
```

</details>


## TPC-DS

```bash
bexhoma tpcds \
  -dbms Doris \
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
  run &>$LOG_DIR/docs_tpcds_doris.log
```

### Example Result

<details>
<summary>Show <a href="https://github.com/Beuth-Erdelt/Benchmark-Experiment-Host-Manager/blob/master/logs_tests/docs_tpcds_doris_summary.md" target="_blank" rel="noopener">docs_tpcds_doris.log</a></summary>

```markdown
## Show Summary

### Workload
TPC-DS Queries SF=3
* Type: tpcds
* Duration: 520s 
* Code: 1798473995
* This includes the reading queries of TPC-DS.
* This experiment compares run time and resource consumption of TPC-DS queries in different DBMS.
  * TPC-DS (SF=3) data is loaded and benchmark is executed.
  * Query ordering is Q1 - Q99.
  * All instances use the same query parameters.
  * Timeout per query is 1800.
  * Data transfer volume per query is also measured.
  * Load durability is relaxed (-xld; restored after the load).
  * Experiment uses bexhoma version 0.14.4.
  * System metrics are monitored by a cluster-wide installation for the SUT.
  * Application metrics are monitored by sidecar containers.
  * Experiment is limited to DBMS ['Doris'].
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
  * Experiment is stopped and removed from the cluster at the first failed test (-ff).
  * Loading of a configuration is aborted when its SUT and loading pods stay idle (below 0.05 CPUs) for 15 minutes.
  * SUT requests 16 CPU and 64Gi RAM. CPU limit is 16. RAM limit is 64Gi.

### Connections
* doris-1-1-1-1-1 uses docker image apache/doris:all-in-one-4.1.5
  * RAM:2164173156352
  * CPU:INTEL(R) XEON(R) PLATINUM 8570
  * Cores:224
  * host:6.8.0-147-generic
  * node:cl-worker36
  * disk:686105
  * datadisk:1025
  * volume_size:49G
  * volume_used:1.1G
  * cpu_list:0-223
  * requests_cpu:16
  * requests_memory:64Gi
  * limits_cpu:16
  * limits_memory:64Gi
  * resources_total: 16.0 CPU, 64.0 GiB RAM requested in 1 pods
    * sut: 1 x, 16.0 CPU, 64.0 GiB RAM
  * load_durability: relaxed
  * eval_parameters
    * code:1798473995

### Ingestion
* Doris-1: 39 of 39 units ok

### SUT Container Restarts
* bexhoma-sut-doris-1-1798473995-5647fc8957-8mhdk: 0

### Workflow

#### Actual

* DBMS Doris-1 - Experiment 1 Client 1: tpcds (1 pods)

#### Planned

* DBMS Doris-1 - Experiment 1 Client 1: tpcds (1 pods)

### Loading

#### Per Run

| DBMS      |   experiment_run |   SF |   time_load |   time_preload |   time_generate |   time_ingest |   time_postload |   loading_pods |   threads | tenant_id   | type_tenants   |   num_tenants | vol_tenants   |   Throughput [SF/h] | loading_inherited   |
|:----------|-----------------:|-----:|------------:|---------------:|----------------:|--------------:|----------------:|---------------:|----------:|:------------|:---------------|--------------:|:--------------|--------------------:|:--------------------|
| Doris-1-1 |                1 |    3 |      109.00 |           8.00 |            1.00 |         76.00 |           14.00 |              8 |         0 |             | None           |             0 | False         |               99.08 | False               |

### Benchmarking

#### Phase Factors

| phase       | configuration   |
|:------------|:----------------|
| doris-1-1-1 | Doris-1         |

One row per phase, with only the setup that differs between phases; everything else is the same for all phases. Columns are named as in the connection parameters: `pods` is the number of benchmarker pods of the phase, `host_requests_*`/`host_limits_*` are the SUT's resources, `arg_*` its DBMS arguments.

#### Per Connection

| connection      | phase       | job           |   experiment_run |   client |   benchmark_run |   child |   SF |   num_of_queries |   num_of_executions |   time [s] |   Geo Times [s] |   Power@Size [~Q/h] |   Throughput@Size |   tenant_id |
|:----------------|:------------|:--------------|-----------------:|---------:|----------------:|--------:|-----:|-----------------:|--------------------:|-----------:|----------------:|--------------------:|------------------:|------------:|
| doris-1-1-1-1-1 | doris-1-1-1 | doris-1-1-1-1 |                1 |        1 |               1 |       1 | 3.00 |               99 |                  99 |         38 |            0.18 |            63790.66 |          28136.84 |          -1 |

#### Per Phase

| DBMS        | phase       |   experiment_run |   client |   benchmark_run |   pod_count |   SF |   num_of_queries |   num_of_executions |   time [s] |   Geo Times [s] |   Power@Size [~Q/h] |   Throughput@Size |   tenant_id |
|:------------|:------------|-----------------:|---------:|----------------:|------------:|-----:|-----------------:|--------------------:|-----------:|----------------:|--------------------:|------------------:|------------:|
| doris-1-1-1 | doris-1-1-1 |                1 |        1 |               1 |           1 | 3.00 |               99 |                  99 |         38 |            0.18 |            63790.66 |          28136.84 |          -1 |

#### Query Completion per Phase

| phase       |   pods | TPC-DS Q1   | TPC-DS Q2   | TPC-DS Q3   | TPC-DS Q4   | TPC-DS Q5   | TPC-DS Q6   | TPC-DS Q7   | TPC-DS Q8   | TPC-DS Q9   | TPC-DS Q10   | TPC-DS Q11   | TPC-DS Q12   | TPC-DS Q13   | TPC-DS Q14a+b   | TPC-DS Q15   | TPC-DS Q16   | TPC-DS Q17   | TPC-DS Q18   | TPC-DS Q19   | TPC-DS Q20   | TPC-DS Q21   | TPC-DS Q22   | TPC-DS Q23a+b   | TPC-DS Q24a+b   | TPC-DS Q25   | TPC-DS Q26   | TPC-DS Q27   | TPC-DS Q28   | TPC-DS Q29   | TPC-DS Q30   | TPC-DS Q31   | TPC-DS Q32   | TPC-DS Q33   | TPC-DS Q34   | TPC-DS Q35   | TPC-DS Q36   | TPC-DS Q37   | TPC-DS Q38   | TPC-DS Q39a+b   | TPC-DS Q40   | TPC-DS Q41   | TPC-DS Q42   | TPC-DS Q43   | TPC-DS Q44   | TPC-DS Q45   | TPC-DS Q46   | TPC-DS Q47   | TPC-DS Q48   | TPC-DS Q49   | TPC-DS Q50   | TPC-DS Q51   | TPC-DS Q52   | TPC-DS Q53   | TPC-DS Q54   | TPC-DS Q55   | TPC-DS Q56   | TPC-DS Q57   | TPC-DS Q58   | TPC-DS Q59   | TPC-DS Q60   | TPC-DS Q61   | TPC-DS Q62   | TPC-DS Q63   | TPC-DS Q64   | TPC-DS Q65   | TPC-DS Q66   | TPC-DS Q67   | TPC-DS Q68   | TPC-DS Q69   | TPC-DS Q70   | TPC-DS Q71   | TPC-DS Q72   | TPC-DS Q73   | TPC-DS Q74   | TPC-DS Q75   | TPC-DS Q76   | TPC-DS Q77   | TPC-DS Q78   | TPC-DS Q79   | TPC-DS Q80   | TPC-DS Q81   | TPC-DS Q82   | TPC-DS Q83   | TPC-DS Q84   | TPC-DS Q85   | TPC-DS Q86   | TPC-DS Q87   | TPC-DS Q88   | TPC-DS Q89   | TPC-DS Q90   | TPC-DS Q91   | TPC-DS Q92   | TPC-DS Q93   | TPC-DS Q94   | TPC-DS Q95   | TPC-DS Q96   | TPC-DS Q97   | TPC-DS Q98   | TPC-DS Q99   | complete   |
|:------------|-------:|:------------|:------------|:------------|:------------|:------------|:------------|:------------|:------------|:------------|:-------------|:-------------|:-------------|:-------------|:----------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:----------------|:----------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:----------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-----------|
| doris-1-1-1 |      1 | 1/1         | 1/1         | 1/1         | 1/1         | 1/1         | 1/1         | 1/1         | 1/1         | 1/1         | 1/1          | 1/1          | 1/1          | 1/1          | 1/1             | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1             | 1/1             | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1             | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | yes        |

Pods that completed each query, out of the pods the phase ran (`completed/pods`). Counted per phase, so a failure in one phase does not change another phase's row. `complete` = every pod completed every active query.

### Latency of Timer Execution [ms]
| Queries       |   doris-1-1-1-1-1 |
|:--------------|------------------:|
| TPC-DS Q1     |            214.24 |
| TPC-DS Q2     |            247.03 |
| TPC-DS Q3     |             84.88 |
| TPC-DS Q4     |           2700.28 |
| TPC-DS Q5     |            356.76 |
| TPC-DS Q6     |            120.43 |
| TPC-DS Q7     |            125.28 |
| TPC-DS Q8     |            158.34 |
| TPC-DS Q9     |            290.09 |
| TPC-DS Q10    |            175.42 |
| TPC-DS Q11    |           1600.53 |
| TPC-DS Q12    |            107.48 |
| TPC-DS Q13    |            177.25 |
| TPC-DS Q14a+b |           1467.07 |
| TPC-DS Q15    |             57.46 |
| TPC-DS Q16    |             74.45 |
| TPC-DS Q17    |            244.07 |
| TPC-DS Q18    |            321.32 |
| TPC-DS Q19    |             99.38 |
| TPC-DS Q20    |             76.34 |
| TPC-DS Q21    |             67.63 |
| TPC-DS Q22    |            289.47 |
| TPC-DS Q23a+b |           1171.83 |
| TPC-DS Q24a+b |            286.58 |
| TPC-DS Q25    |            317.35 |
| TPC-DS Q26    |            105.95 |
| TPC-DS Q27    |            113.33 |
| TPC-DS Q28    |            282.96 |
| TPC-DS Q29    |            282.29 |
| TPC-DS Q30    |            142.35 |
| TPC-DS Q31    |            506.10 |
| TPC-DS Q32    |             77.77 |
| TPC-DS Q33    |            470.34 |
| TPC-DS Q34    |             61.80 |
| TPC-DS Q35    |            293.82 |
| TPC-DS Q36    |            113.12 |
| TPC-DS Q37    |             60.43 |
| TPC-DS Q38    |            423.52 |
| TPC-DS Q39a+b |            319.20 |
| TPC-DS Q40    |            137.19 |
| TPC-DS Q41    |             65.49 |
| TPC-DS Q42    |             50.14 |
| TPC-DS Q43    |             45.34 |
| TPC-DS Q44    |            450.07 |
| TPC-DS Q45    |            181.93 |
| TPC-DS Q46    |            119.39 |
| TPC-DS Q47    |            445.86 |
| TPC-DS Q48    |            127.38 |
| TPC-DS Q49    |            113.41 |
| TPC-DS Q50    |            122.36 |
| TPC-DS Q51    |            157.13 |
| TPC-DS Q52    |             47.41 |
| TPC-DS Q53    |             74.98 |
| TPC-DS Q54    |            174.13 |
| TPC-DS Q55    |             45.26 |
| TPC-DS Q56    |            187.68 |
| TPC-DS Q57    |            378.07 |
| TPC-DS Q58    |            201.46 |
| TPC-DS Q59    |            317.38 |
| TPC-DS Q60    |            194.67 |
| TPC-DS Q61    |            112.35 |
| TPC-DS Q62    |             59.77 |
| TPC-DS Q63    |             67.42 |
| TPC-DS Q64    |            757.83 |
| TPC-DS Q65    |            177.68 |
| TPC-DS Q66    |            427.27 |
| TPC-DS Q67    |            507.61 |
| TPC-DS Q68    |             61.45 |
| TPC-DS Q69    |            153.66 |
| TPC-DS Q70    |            106.89 |
| TPC-DS Q71    |            177.97 |
| TPC-DS Q72    |           1014.16 |
| TPC-DS Q73    |             52.21 |
| TPC-DS Q74    |           1562.89 |
| TPC-DS Q75    |            563.42 |
| TPC-DS Q76    |             95.10 |
| TPC-DS Q77    |            253.65 |
| TPC-DS Q78    |            205.36 |
| TPC-DS Q79    |            113.91 |
| TPC-DS Q80    |            334.56 |
| TPC-DS Q81    |            131.13 |
| TPC-DS Q82    |             50.70 |
| TPC-DS Q83    |            159.29 |
| TPC-DS Q84    |             67.44 |
| TPC-DS Q85    |            455.93 |
| TPC-DS Q86    |             63.26 |
| TPC-DS Q87    |            422.43 |
| TPC-DS Q88    |            300.51 |
| TPC-DS Q89    |             73.61 |
| TPC-DS Q90    |             80.36 |
| TPC-DS Q91    |            114.05 |
| TPC-DS Q92    |             48.45 |
| TPC-DS Q93    |            108.19 |
| TPC-DS Q94    |             92.78 |
| TPC-DS Q95    |            138.90 |
| TPC-DS Q96    |             58.43 |
| TPC-DS Q97    |            108.53 |
| TPC-DS Q98    |            102.94 |
| TPC-DS Q99    |             82.40 |

### Errors (failed queries)

No errors

### Warnings (result mismatch)

No warnings

### Monitoring

### Loading phase: SUT deployment

| DBMS          |   CPU [CPUs] |   Max CPU |   Max RAM [Gb] |   Max RAM Cached [Gb] |
|:--------------|-------------:|----------:|---------------:|----------------------:|
| doris-1-1-1-1 |       287.78 |      2.48 |           7.83 |                  9.30 |

### Benchmarking phase: SUT deployment

| DBMS          |   CPU [CPUs] |   Max CPU |   Max RAM [Gb] |   Max RAM Cached [Gb] |
|:--------------|-------------:|----------:|---------------:|----------------------:|
| doris-1-1-1-1 |       170.11 |      4.94 |          10.37 |                 12.38 |

### Application Metrics

#### Loading phase: SUT deployment

| DBMS          |   Queries [queries/s] |   Failed Queries [count] |   Query Latency, 99th Percentile [ms] |   Rows Read [rows/s] |   Data Read [MiB/s] |
|:--------------|----------------------:|-------------------------:|--------------------------------------:|---------------------:|--------------------:|
| doris-1-1-1-1 |                  0.01 |                     0.00 |                                 26.00 |           5016213.44 |               18.80 |

#### Benchmarking phase: SUT deployment

| DBMS          |   Queries [queries/s] |   Failed Queries [count] |   Query Latency, 99th Percentile [ms] |   Rows Read [rows/s] |   Data Read [MiB/s] |
|:--------------|----------------------:|-------------------------:|--------------------------------------:|---------------------:|--------------------:|
| doris-1-1-1-1 |                  0.30 |                     0.00 |                               2689.00 |          13203899.32 |              105.81 |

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
* TEST passed: All expected metrics present (74 metric files)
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


## SSB

Star schema:

```bash
bexhoma ssb \
  -dbms Doris \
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
  run &>$LOG_DIR/docs_ssb_doris.log
```

### Example Result

<details>
<summary>Show <a href="https://github.com/Beuth-Erdelt/Benchmark-Experiment-Host-Manager/blob/master/logs_tests/docs_ssb_doris_summary.md" target="_blank" rel="noopener">docs_ssb_doris.log</a></summary>

```markdown
## Show Summary

### Workload
SSB Queries SF=10
* Type: ssb
* Duration: 432s 
* Code: 1798474740
* This includes the 13 queries of the Star Schema Benchmark (O'Neil et al., revision 3, 2009) with the constants of the specification (Q2.3: brand 'MFGR#2239', as used by ClickHouse and Doris; the specification's text and SQL disagree there).
* This experiment compares run time and resource consumption of SSB queries in different DBMS.
  * Schema is the star schema (-xsv normal).
  * SSB (SF=10) data is loaded and benchmark is executed.
  * Queries use the constants of the specification (-xqv spec).
  * Query ordering is Q1.1 - Q4.3.
  * Timeout per query is 1800.
  * Data transfer volume per query is also measured.
  * Load durability is relaxed (-xld; restored after the load).
  * Experiment uses bexhoma version 0.14.4.
  * System metrics are monitored by a cluster-wide installation for the SUT.
  * Application metrics are monitored by sidecar containers.
  * Experiment is limited to DBMS ['Doris'].
  * Import is handled by 8 processes (pods).
  * Loading is fixed to cl-worker38.
  * Benchmarking is fixed to cl-worker38.
  * SUT is fixed to cl-worker36.
  * Loading is tested with [1] threads, split into [8] pods.
  * Benchmarking is tested with [1] threads, split into [1] pods.
  * Benchmarking is run as [1] times the number of benchmarking pods.
  * Experiment is run once.
  * Maximum DBMS across the whole cluster is 10.
  * Experiment is stopped and removed from the cluster at the first failed test (-ff).
  * Loading of a configuration is aborted when its SUT and loading pods stay idle (below 0.05 CPUs) for 15 minutes.
  * SUT requests 16 CPU and 64Gi RAM. CPU limit is 16. RAM limit is 64Gi.

### Connections
* doris-1-1-1-1-1 uses docker image apache/doris:all-in-one-4.1.5
  * RAM:2164173156352
  * CPU:INTEL(R) XEON(R) PLATINUM 8570
  * Cores:224
  * host:6.8.0-147-generic
  * node:cl-worker36
  * disk:689081
  * datadisk:2908
  * cpu_list:0-223
  * requests_cpu:16
  * requests_memory:64Gi
  * limits_cpu:16
  * limits_memory:64Gi
  * resources_total: 16.0 CPU, 64.0 GiB RAM requested in 1 pods
    * sut: 1 x, 16.0 CPU, 64.0 GiB RAM
  * load_durability: relaxed
  * eval_parameters
    * code:1798474740

### Ingestion
* Doris-1: 12 of 12 units ok

### SUT Container Restarts
* bexhoma-sut-doris-1-1798474740-59675b6565-s7jff: 0

### Workflow

#### Actual

* DBMS Doris-1 - Experiment 1 Client 1: ssb (1 pods)

#### Planned

* DBMS Doris-1 - Experiment 1 Client 1: ssb (1 pods)

### Loading

#### Per Run

| DBMS      |   experiment_run |   SF |   time_load |   time_preload |   time_generate |   time_ingest |   time_postload |   loading_pods |   threads | tenant_id   | type_tenants   |   num_tenants | vol_tenants   |   Throughput [SF/h] | loading_inherited   |
|:----------|-----------------:|-----:|------------:|---------------:|----------------:|--------------:|----------------:|---------------:|----------:|:------------|:---------------|--------------:|:--------------|--------------------:|:--------------------|
| Doris-1-1 |                1 |   10 |       61.00 |           4.00 |           17.00 |         25.00 |            5.00 |              8 |         0 |             | None           |             0 | False         |              590.16 | False               |

### Benchmarking

#### Phase Factors

| phase       | configuration   |
|:------------|:----------------|
| doris-1-1-1 | Doris-1         |

One row per phase, with only the setup that differs between phases; everything else is the same for all phases. Columns are named as in the connection parameters: `pods` is the number of benchmarker pods of the phase, `host_requests_*`/`host_limits_*` are the SUT's resources, `arg_*` its DBMS arguments.

#### Per Connection

| connection      | phase       | job           |   experiment_run |   client |   benchmark_run |   child |    SF |   num_of_queries |   num_of_executions |   time [s] |   Geo Times [s] |   Power@Size [~Q/h] |   Throughput@Size |   tenant_id |
|:----------------|:------------|:--------------|-----------------:|---------:|----------------:|--------:|------:|-----------------:|--------------------:|-----------:|----------------:|--------------------:|------------------:|------------:|
| doris-1-1-1-1-1 | doris-1-1-1 | doris-1-1-1-1 |                1 |        1 |               1 |       1 | 10.00 |               13 |                  13 |          5 |            0.12 |           314224.83 |          93600.00 |          -1 |

#### Per Phase

| DBMS        | phase       |   experiment_run |   client |   benchmark_run |   pod_count |    SF |   num_of_queries |   num_of_executions |   time [s] |   Geo Times [s] |   Power@Size [~Q/h] |   Throughput@Size |   tenant_id |
|:------------|:------------|-----------------:|---------:|----------------:|------------:|------:|-----------------:|--------------------:|-----------:|----------------:|--------------------:|------------------:|------------:|
| doris-1-1-1 | doris-1-1-1 |                1 |        1 |               1 |           1 | 10.00 |               13 |                  13 |          5 |            0.12 |           314224.83 |          93600.00 |          -1 |

#### Query Completion per Phase

| phase       |   pods | Q1.1: Revenue increase from eliminating discounts in a year (SSB Q1.1)   | Q1.2: Revenue increase from eliminating discounts in a month (SSB Q1.2)   | Q1.3: Revenue increase from eliminating discounts in a week (SSB Q1.3)   | Q2.1: Revenue by year and brand for a product category and supplier region (SSB Q2.1)   | Q2.2: Revenue by year and brand for a brand range and supplier region (SSB Q2.2)   | Q2.3: Revenue by year for one brand and supplier region (SSB Q2.3)   | Q3.1: Revenue by customer and supplier nation and year within a region (SSB Q3.1)   | Q3.2: Revenue by customer and supplier city and year within a nation (SSB Q3.2)   | Q3.3: Revenue by customer and supplier city and year for two cities (SSB Q3.3)   | Q3.4: Revenue by customer and supplier city for two cities in one month (SSB Q3.4)   | Q4.1: Profit by year and customer nation for a region and two manufacturers (SSB Q4.1)   | Q4.2: Profit by year, supplier nation and category for two years (SSB Q4.2)   | Q4.3: Profit by year, supplier city and brand for a nation and category (SSB Q4.3)   | complete   |
|:------------|-------:|:-------------------------------------------------------------------------|:--------------------------------------------------------------------------|:-------------------------------------------------------------------------|:----------------------------------------------------------------------------------------|:-----------------------------------------------------------------------------------|:---------------------------------------------------------------------|:------------------------------------------------------------------------------------|:----------------------------------------------------------------------------------|:---------------------------------------------------------------------------------|:-------------------------------------------------------------------------------------|:-----------------------------------------------------------------------------------------|:------------------------------------------------------------------------------|:-------------------------------------------------------------------------------------|:-----------|
| doris-1-1-1 |      1 | 1/1                                                                      | 1/1                                                                       | 1/1                                                                      | 1/1                                                                                     | 1/1                                                                                | 1/1                                                                  | 1/1                                                                                 | 1/1                                                                               | 1/1                                                                              | 1/1                                                                                  | 1/1                                                                                      | 1/1                                                                           | 1/1                                                                                  | yes        |

Pods that completed each query, out of the pods the phase ran (`completed/pods`). Counted per phase, so a failure in one phase does not change another phase's row. `complete` = every pod completed every active query.

### Latency of Timer Execution [ms]
| Queries                                                                                |   doris-1-1-1-1-1 |
|:---------------------------------------------------------------------------------------|------------------:|
| Q1.1: Revenue increase from eliminating discounts in a year (SSB Q1.1)                 |            167.30 |
| Q1.2: Revenue increase from eliminating discounts in a month (SSB Q1.2)                |             35.43 |
| Q1.3: Revenue increase from eliminating discounts in a week (SSB Q1.3)                 |             35.69 |
| Q2.1: Revenue by year and brand for a product category and supplier region (SSB Q2.1)  |            263.04 |
| Q2.2: Revenue by year and brand for a brand range and supplier region (SSB Q2.2)       |            110.17 |
| Q2.3: Revenue by year for one brand and supplier region (SSB Q2.3)                     |             98.17 |
| Q3.1: Revenue by customer and supplier nation and year within a region (SSB Q3.1)      |            147.09 |
| Q3.2: Revenue by customer and supplier city and year within a nation (SSB Q3.2)        |            109.77 |
| Q3.3: Revenue by customer and supplier city and year for two cities (SSB Q3.3)         |             92.95 |
| Q3.4: Revenue by customer and supplier city for two cities in one month (SSB Q3.4)     |             66.52 |
| Q4.1: Profit by year and customer nation for a region and two manufacturers (SSB Q4.1) |            222.86 |
| Q4.2: Profit by year, supplier nation and category for two years (SSB Q4.2)            |            152.87 |
| Q4.3: Profit by year, supplier city and brand for a nation and category (SSB Q4.3)     |            286.17 |

### Errors (failed queries)

No errors

### Warnings (result mismatch)

No warnings

### Monitoring

### Loading phase: SUT deployment

| DBMS          |   CPU [CPUs] |   Max CPU |   Max RAM [Gb] |   Max RAM Cached [Gb] |
|:--------------|-------------:|----------:|---------------:|----------------------:|
| doris-1-1-1-1 |       246.24 |      4.55 |           8.88 |                  9.08 |

### Benchmarking phase: SUT deployment

| DBMS          | CPU [CPUs]   |   Max CPU |   Max RAM [Gb] |   Max RAM Cached [Gb] |
|:--------------|:-------------|----------:|---------------:|----------------------:|
| doris-1-1-1-1 | n/a          |      0.43 |           3.97 |                  6.79 |

### Application Metrics

#### Loading phase: SUT deployment

| DBMS          |   Queries [queries/s] |   Failed Queries [count] |   Query Latency, 99th Percentile [ms] |   Rows Read [rows/s] |   Data Read [MiB/s] |
|:--------------|----------------------:|-------------------------:|--------------------------------------:|---------------------:|--------------------:|
| doris-1-1-1-1 |                  0.01 |                     0.00 |                                 26.00 |            237443.28 |                0.00 |

#### Benchmarking phase: SUT deployment

| DBMS          |   Queries [queries/s] |   Failed Queries [count] |   Query Latency, 99th Percentile [ms] |   Rows Read [rows/s] |   Data Read [MiB/s] |
|:--------------|----------------------:|-------------------------:|--------------------------------------:|---------------------:|--------------------:|
| doris-1-1-1-1 |                  0.02 |                     0.00 |                                280.00 |           1282230.52 |                4.66 |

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
* TEST passed: No reconnects of the benchmarker
* TEST passed: All active queries counted in the totals
* TEST skipped: EXPLAIN captured for every active query (-se/--store-explain not used)
* TEST passed: Workflow as planned
* TEST passed: Results of all benchmarker pods
* TEST passed: Benchmarker pods without errors

Test successful!
```

</details>

One denormalized table (`-xsv flat`):

```bash
bexhoma ssb \
  -dbms Doris \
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
  run &>$LOG_DIR/docs_ssb_doris_flat.log
```

### Example Result

<details>
<summary>Show <a href="https://github.com/Beuth-Erdelt/Benchmark-Experiment-Host-Manager/blob/master/logs_tests/docs_ssb_doris_flat_summary.md" target="_blank" rel="noopener">docs_ssb_doris_flat.log</a></summary>

```markdown
## Show Summary

### Workload
SSB Queries SF=10
* Type: ssb
* Duration: 464s 
* Code: 1798475273
* This includes the 13 queries of the Star Schema Benchmark (O'Neil et al., revision 3, 2009) with the constants of the specification (Q2.3: brand 'MFGR#2239', as used by ClickHouse and Doris; the specification's text and SQL disagree there). The queries read the denormalized table lineorder_flat; year, month and week come from lo_orderdate.
* This experiment compares run time and resource consumption of SSB queries in different DBMS.
  * Schema is the flat table lineorder_flat (-xsv flat).
  * SSB (SF=10) data is loaded and benchmark is executed.
  * Queries use the constants of the specification (-xqv spec).
  * Query ordering is Q1.1 - Q4.3.
  * Timeout per query is 1800.
  * Data transfer volume per query is also measured.
  * Load durability is relaxed (-xld; restored after the load).
  * Experiment uses bexhoma version 0.14.4.
  * System metrics are monitored by a cluster-wide installation for the SUT.
  * Application metrics are monitored by sidecar containers.
  * Experiment is limited to DBMS ['Doris'].
  * Import is handled by 8 processes (pods).
  * Loading is fixed to cl-worker38.
  * Benchmarking is fixed to cl-worker38.
  * SUT is fixed to cl-worker36.
  * Loading is tested with [1] threads, split into [8] pods.
  * Benchmarking is tested with [1] threads, split into [1] pods.
  * Benchmarking is run as [1] times the number of benchmarking pods.
  * Experiment is run once.
  * Maximum DBMS across the whole cluster is 10.
  * Experiment is stopped and removed from the cluster at the first failed test (-ff).
  * Loading of a configuration is aborted when its SUT and loading pods stay idle (below 0.05 CPUs) for 15 minutes.
  * SUT requests 16 CPU and 64Gi RAM. CPU limit is 16. RAM limit is 64Gi.

### Connections
* doris-1-1-1-1-1 uses docker image apache/doris:all-in-one-4.1.5
  * RAM:2164173156352
  * CPU:INTEL(R) XEON(R) PLATINUM 8570
  * Cores:224
  * host:6.8.0-147-generic
  * node:cl-worker36
  * disk:698052
  * datadisk:11888
  * cpu_list:0-223
  * requests_cpu:16
  * requests_memory:64Gi
  * limits_cpu:16
  * limits_memory:64Gi
  * resources_total: 16.0 CPU, 64.0 GiB RAM requested in 1 pods
    * sut: 1 x, 16.0 CPU, 64.0 GiB RAM
  * load_durability: relaxed
  * eval_parameters
    * code:1798475273

### Ingestion
* Doris-1: 8 of 8 units ok

### SUT Container Restarts
* bexhoma-sut-doris-1-1798475273-849c56d697-vpbj5: 0

### Workflow

#### Actual

* DBMS Doris-1 - Experiment 1 Client 1: ssb (1 pods)

#### Planned

* DBMS Doris-1 - Experiment 1 Client 1: ssb (1 pods)

### Loading

#### Per Run

| DBMS      |   experiment_run |   SF |   time_load |   time_preload |   time_generate |   time_ingest |   time_postload |   loading_pods |   threads | tenant_id   | type_tenants   |   num_tenants | vol_tenants   |   Throughput [SF/h] | loading_inherited   |
|:----------|-----------------:|-----:|------------:|---------------:|----------------:|--------------:|----------------:|---------------:|----------:|:------------|:---------------|--------------:|:--------------|--------------------:|:--------------------|
| Doris-1-1 |                1 |   10 |      116.00 |           3.00 |           27.00 |         74.00 |            5.00 |              8 |         0 |             | None           |             0 | False         |              310.34 | False               |

### Benchmarking

#### Phase Factors

| phase       | configuration   |
|:------------|:----------------|
| doris-1-1-1 | Doris-1         |

One row per phase, with only the setup that differs between phases; everything else is the same for all phases. Columns are named as in the connection parameters: `pods` is the number of benchmarker pods of the phase, `host_requests_*`/`host_limits_*` are the SUT's resources, `arg_*` its DBMS arguments.

#### Per Connection

| connection      | phase       | job           |   experiment_run |   client |   benchmark_run |   child |    SF |   num_of_queries |   num_of_executions |   time [s] |   Geo Times [s] |   Power@Size [~Q/h] |   Throughput@Size |   tenant_id |
|:----------------|:------------|:--------------|-----------------:|---------:|----------------:|--------:|------:|-----------------:|--------------------:|-----------:|----------------:|--------------------:|------------------:|------------:|
| doris-1-1-1-1-1 | doris-1-1-1 | doris-1-1-1-1 |                1 |        1 |               1 |       1 | 10.00 |               13 |                  13 |          3 |            0.07 |           512558.84 |         156000.00 |          -1 |

#### Per Phase

| DBMS        | phase       |   experiment_run |   client |   benchmark_run |   pod_count |    SF |   num_of_queries |   num_of_executions |   time [s] |   Geo Times [s] |   Power@Size [~Q/h] |   Throughput@Size |   tenant_id |
|:------------|:------------|-----------------:|---------:|----------------:|------------:|------:|-----------------:|--------------------:|-----------:|----------------:|--------------------:|------------------:|------------:|
| doris-1-1-1 | doris-1-1-1 |                1 |        1 |               1 |           1 | 10.00 |               13 |                  13 |          3 |            0.07 |           512558.84 |         156000.00 |          -1 |

#### Query Completion per Phase

| phase       |   pods | Q1.1: Revenue increase from eliminating discounts in a year (SSB Q1.1)   | Q1.2: Revenue increase from eliminating discounts in a month (SSB Q1.2)   | Q1.3: Revenue increase from eliminating discounts in a week (SSB Q1.3)   | Q2.1: Revenue by year and brand for a product category and supplier region (SSB Q2.1)   | Q2.2: Revenue by year and brand for a brand range and supplier region (SSB Q2.2)   | Q2.3: Revenue by year for one brand and supplier region (SSB Q2.3)   | Q3.1: Revenue by customer and supplier nation and year within a region (SSB Q3.1)   | Q3.2: Revenue by customer and supplier city and year within a nation (SSB Q3.2)   | Q3.3: Revenue by customer and supplier city and year for two cities (SSB Q3.3)   | Q3.4: Revenue by customer and supplier city for two cities in one month (SSB Q3.4)   | Q4.1: Profit by year and customer nation for a region and two manufacturers (SSB Q4.1)   | Q4.2: Profit by year, supplier nation and category for two years (SSB Q4.2)   | Q4.3: Profit by year, supplier city and brand for a nation and category (SSB Q4.3)   | complete   |
|:------------|-------:|:-------------------------------------------------------------------------|:--------------------------------------------------------------------------|:-------------------------------------------------------------------------|:----------------------------------------------------------------------------------------|:-----------------------------------------------------------------------------------|:---------------------------------------------------------------------|:------------------------------------------------------------------------------------|:----------------------------------------------------------------------------------|:---------------------------------------------------------------------------------|:-------------------------------------------------------------------------------------|:-----------------------------------------------------------------------------------------|:------------------------------------------------------------------------------|:-------------------------------------------------------------------------------------|:-----------|
| doris-1-1-1 |      1 | 1/1                                                                      | 1/1                                                                       | 1/1                                                                      | 1/1                                                                                     | 1/1                                                                                | 1/1                                                                  | 1/1                                                                                 | 1/1                                                                               | 1/1                                                                              | 1/1                                                                                  | 1/1                                                                                      | 1/1                                                                           | 1/1                                                                                  | yes        |

Pods that completed each query, out of the pods the phase ran (`completed/pods`). Counted per phase, so a failure in one phase does not change another phase's row. `complete` = every pod completed every active query.

### Latency of Timer Execution [ms]
| Queries                                                                                |   doris-1-1-1-1-1 |
|:---------------------------------------------------------------------------------------|------------------:|
| Q1.1: Revenue increase from eliminating discounts in a year (SSB Q1.1)                 |            151.48 |
| Q1.2: Revenue increase from eliminating discounts in a month (SSB Q1.2)                |             40.64 |
| Q1.3: Revenue increase from eliminating discounts in a week (SSB Q1.3)                 |             34.28 |
| Q2.1: Revenue by year and brand for a product category and supplier region (SSB Q2.1)  |            187.16 |
| Q2.2: Revenue by year and brand for a brand range and supplier region (SSB Q2.2)       |             54.94 |
| Q2.3: Revenue by year for one brand and supplier region (SSB Q2.3)                     |             47.78 |
| Q3.1: Revenue by customer and supplier nation and year within a region (SSB Q3.1)      |            138.11 |
| Q3.2: Revenue by customer and supplier city and year within a nation (SSB Q3.2)        |             75.58 |
| Q3.3: Revenue by customer and supplier city and year for two cities (SSB Q3.3)         |             61.06 |
| Q3.4: Revenue by customer and supplier city for two cities in one month (SSB Q3.4)     |             42.87 |
| Q4.1: Profit by year and customer nation for a region and two manufacturers (SSB Q4.1) |            128.29 |
| Q4.2: Profit by year, supplier nation and category for two years (SSB Q4.2)            |             55.75 |
| Q4.3: Profit by year, supplier city and brand for a nation and category (SSB Q4.3)     |             49.96 |

### Errors (failed queries)

No errors

### Warnings (result mismatch)

No warnings

### Monitoring

### Loading phase: SUT deployment

| DBMS          |   CPU [CPUs] |   Max CPU |   Max RAM [Gb] |   Max RAM Cached [Gb] |
|:--------------|-------------:|----------:|---------------:|----------------------:|
| doris-1-1-1-1 |       649.97 |     13.32 |          14.06 |                 15.57 |

### Benchmarking phase: SUT deployment

| DBMS          | CPU [CPUs]   |   Max CPU |   Max RAM [Gb] |   Max RAM Cached [Gb] |
|:--------------|:-------------|----------:|---------------:|----------------------:|
| doris-1-1-1-1 | n/a          |      0.56 |           4.04 |                 15.72 |

### Application Metrics

#### Loading phase: SUT deployment

| DBMS          |   Queries [queries/s] |   Failed Queries [count] |   Query Latency, 99th Percentile [ms] |   Rows Read [rows/s] |   Data Read [MiB/s] |
|:--------------|----------------------:|-------------------------:|--------------------------------------:|---------------------:|--------------------:|
| doris-1-1-1-1 |                  0.01 |                     0.00 |                                 11.00 |            228357.47 |                0.00 |

#### Benchmarking phase: SUT deployment

| DBMS          |   Queries [queries/s] |   Failed Queries [count] |   Query Latency, 99th Percentile [ms] |   Rows Read [rows/s] |   Data Read [MiB/s] |
|:--------------|----------------------:|-------------------------:|--------------------------------------:|---------------------:|--------------------:|
| doris-1-1-1-1 |                  0.02 |                     0.00 |                                232.00 |            212418.11 |                0.00 |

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
* TEST passed: No reconnects of the benchmarker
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
  -dbms Doris \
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
  run &>$LOG_DIR/docs_tpch_doris_refresh.log
```

### Example Result

<details>
<summary>Show <a href="https://github.com/Beuth-Erdelt/Benchmark-Experiment-Host-Manager/blob/master/logs_tests/docs_tpch_doris_refresh_summary.md" target="_blank" rel="noopener">docs_tpch_doris_refresh.log</a></summary>

```markdown
## Show Summary

### Workload
TPC-H Queries SF=1
* Type: tpch
* Duration: 412s 
* Code: 1798475822
* This includes the reading queries of TPC-H.
* This experiment compares run time and resource consumption of TPC-H queries in different DBMS.
  * TPC-H (SF=1) data is loaded and benchmark is executed.
  * Query ordering is Q1 - Q22.
  * All instances use the same query parameters.
  * Timeout per query is 1800.
  * A TPC-H refresh stream (RF1+RF2) runs in parallel, with 3 pair(s) applied per round.
  * Load durability is relaxed (-xld; restored after the load).
  * Experiment uses bexhoma version 0.14.4.
  * Experiment is limited to DBMS ['Doris'].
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
  * Experiment is stopped and removed from the cluster at the first failed test (-ff).
  * Loading is not checked for idleness: that needs monitoring (-m or -mc).
  * SUT requests 16 CPU and 64Gi RAM. CPU limit is 16. RAM limit is 64Gi.

### Connections
* doris-1-1-1-1-1 uses docker image apache/doris:all-in-one-4.1.5
  * RAM:2164173156352
  * CPU:INTEL(R) XEON(R) PLATINUM 8570
  * Cores:224
  * host:6.8.0-147-generic
  * node:cl-worker36
  * disk:686846
  * datadisk:679
  * cpu_list:0-223
  * requests_cpu:16
  * requests_memory:64Gi
  * limits_cpu:16
  * limits_memory:64Gi
  * resources_total: 16.0 CPU, 64.0 GiB RAM requested in 1 pods
    * sut: 1 x, 16.0 CPU, 64.0 GiB RAM
  * load_durability: relaxed
  * eval_parameters
    * code:1798475822
* doris-1-1-1-1-2 uses docker image apache/doris:all-in-one-4.1.5
  * RAM:2164173156352
  * CPU:INTEL(R) XEON(R) PLATINUM 8570
  * Cores:224
  * host:6.8.0-147-generic
  * node:cl-worker36
  * disk:686846
  * datadisk:679
  * cpu_list:0-223
  * requests_cpu:16
  * requests_memory:64Gi
  * limits_cpu:16
  * limits_memory:64Gi
  * resources_total: 16.0 CPU, 64.0 GiB RAM requested in 1 pods
    * sut: 1 x, 16.0 CPU, 64.0 GiB RAM
  * load_durability: relaxed
  * eval_parameters
    * code:1798475822
* doris-1-1-1-1-3 uses docker image apache/doris:all-in-one-4.1.5
  * RAM:2164173156352
  * CPU:INTEL(R) XEON(R) PLATINUM 8570
  * Cores:224
  * host:6.8.0-147-generic
  * node:cl-worker36
  * disk:686846
  * datadisk:679
  * cpu_list:0-223
  * requests_cpu:16
  * requests_memory:64Gi
  * limits_cpu:16
  * limits_memory:64Gi
  * resources_total: 16.0 CPU, 64.0 GiB RAM requested in 1 pods
    * sut: 1 x, 16.0 CPU, 64.0 GiB RAM
  * load_durability: relaxed
  * eval_parameters
    * code:1798475822

### Ingestion
* Doris-1: 50 of 50 units ok

### SUT Container Restarts
* bexhoma-sut-doris-1-1798475822-9687dfd66-jqsqq: 0

### Workflow

#### Actual

* DBMS Doris-1 - Experiment 1 Client 1: tpch (3 pods), tpch_refresh (1 pods)

#### Planned

* DBMS Doris-1 - Experiment 1 Client 1: tpch (3 pods), tpch_refresh (1 pods)

### Loading

#### Per Run

| DBMS      |   experiment_run |   SF |   time_load |   time_preload |   time_generate |   time_ingest |   time_postload |   loading_pods |   threads | tenant_id   | type_tenants   |   num_tenants | vol_tenants   |   Throughput [SF/h] | loading_inherited   |
|:----------|-----------------:|-----:|------------:|---------------:|----------------:|--------------:|----------------:|---------------:|----------:|:------------|:---------------|--------------:|:--------------|--------------------:|:--------------------|
| Doris-1-1 |                1 |    1 |       38.00 |           5.00 |           15.00 |          5.00 |            6.00 |              8 |         0 |             | None           |             0 | False         |               94.74 | False               |

### Benchmarking

#### Phase Factors

| phase       | configuration   |
|:------------|:----------------|
| doris-1-1-1 | Doris-1         |

One row per phase, with only the setup that differs between phases; everything else is the same for all phases. Columns are named as in the connection parameters: `pods` is the number of benchmarker pods of the phase, `host_requests_*`/`host_limits_*` are the SUT's resources, `arg_*` its DBMS arguments.

#### Per Connection

| connection      | phase       | job           |   experiment_run |   client |   benchmark_run |   child |   SF |   num_of_queries |   num_of_executions |   time [s] |   Geo Times [s] |   Power@Size [~Q/h] |   Throughput@Size |   tenant_id |
|:----------------|:------------|:--------------|-----------------:|---------:|----------------:|--------:|-----:|-----------------:|--------------------:|-----------:|----------------:|--------------------:|------------------:|------------:|
| doris-1-1-1-1-1 | doris-1-1-1 | doris-1-1-1-1 |                1 |        1 |               1 |       1 | 1.00 |               22 |                  22 |          9 |            0.19 |            19032.60 |           8800.00 |          -1 |
| doris-1-1-1-1-2 | doris-1-1-1 | doris-1-1-1-1 |                1 |        1 |               1 |       2 | 1.00 |               22 |                  22 |          9 |            0.18 |            20143.29 |           8800.00 |          -1 |
| doris-1-1-1-1-3 | doris-1-1-1 | doris-1-1-1-1 |                1 |        1 |               1 |       3 | 1.00 |               22 |                  22 |          8 |            0.23 |            15641.42 |           9900.00 |          -1 |

#### Per Phase

| DBMS        | phase       |   experiment_run |   client |   benchmark_run |   pod_count |   SF |   num_of_queries |   num_of_executions |   time [s] |   Geo Times [s] |   Power@Size [~Q/h] |   Throughput@Size |   tenant_id |
|:------------|:------------|-----------------:|---------:|----------------:|------------:|-----:|-----------------:|--------------------:|-----------:|----------------:|--------------------:|------------------:|------------:|
| doris-1-1-1 | doris-1-1-1 |                1 |        1 |               1 |           3 | 1.00 |               66 |                  66 |          9 |            0.20 |            18167.77 |          26400.00 |          -1 |

#### Query Completion per Phase

| phase       |   pods | Pricing Summary Report (TPC-H Q1)   | Minimum Cost Supplier Query (TPC-H Q2)   | Shipping Priority (TPC-H Q3)   | Order Priority Checking Query (TPC-H Q4)   | Local Supplier Volume (TPC-H Q5)   | Forecasting Revenue Change (TPC-H Q6)   | Volume Shipping Query (TPC-H Q7)   | National Market Share (TPC-H Q8)   | Product Type Profit Measure (TPC-H Q9)   | Returned Item Reporting Query (TPC-H Q10)   | Important Stock Identification (TPC-H Q11)   | Shipping Modes and Order Priority (TPC-H Q12)   | Customer Distribution (TPC-H Q13)   | Promotion Effect Query (TPC-H Q14)   | Top Supplier Query (TPC-H Q15)   | Parts/Supplier Relationship (TPC-H Q16)   | Small-Quantity-Order Revenue (TPC-H Q17)   | Large Volume Customer (TPC-H Q18)   | Discounted Revenue (TPC-H Q19)   | Potential Part Promotion (TPC-H Q20)   | Suppliers Who Kept Orders Waiting Query (TPC-H Q21)   | Global Sales Opportunity Query (TPC-H Q22)   | complete   |
|:------------|-------:|:------------------------------------|:-----------------------------------------|:-------------------------------|:-------------------------------------------|:-----------------------------------|:----------------------------------------|:-----------------------------------|:-----------------------------------|:-----------------------------------------|:--------------------------------------------|:---------------------------------------------|:------------------------------------------------|:------------------------------------|:-------------------------------------|:---------------------------------|:------------------------------------------|:-------------------------------------------|:------------------------------------|:---------------------------------|:---------------------------------------|:------------------------------------------------------|:---------------------------------------------|:-----------|
| doris-1-1-1 |      3 | 3/3                                 | 3/3                                      | 3/3                            | 3/3                                        | 3/3                                | 3/3                                     | 3/3                                | 3/3                                | 3/3                                      | 3/3                                         | 3/3                                          | 3/3                                             | 3/3                                 | 3/3                                  | 3/3                              | 3/3                                       | 3/3                                        | 3/3                                 | 3/3                              | 3/3                                    | 3/3                                                   | 3/3                                          | yes        |

Pods that completed each query, out of the pods the phase ran (`completed/pods`). Counted per phase, so a failure in one phase does not change another phase's row. `complete` = every pod completed every active query.

### tpch_refresh

| connection      | phase       | job           |   experiment_run |   client |   benchmark_run |   pod_count | benchmark_begin     | benchmark_end       |   benchmark_duration |
|:----------------|:------------|:--------------|-----------------:|---------:|----------------:|------------:|:--------------------|:--------------------|---------------------:|
| doris-1-1-1-2-1 | doris-1-1-1 | doris-1-1-1-2 |                1 |        1 |               2 |           1 | 2026-12-28 17:42:48 | 2026-12-28 17:42:50 |                    2 |

### Latency of Timer Execution [ms]
| Queries                                             |   doris-1-1-1-1-1 |   doris-1-1-1-1-2 |   doris-1-1-1-1-3 |
|:----------------------------------------------------|------------------:|------------------:|------------------:|
| Pricing Summary Report (TPC-H Q1)                   |            259.94 |            384.08 |            406.63 |
| Minimum Cost Supplier Query (TPC-H Q2)              |            110.05 |             15.54 |            206.13 |
| Shipping Priority (TPC-H Q3)                        |            270.68 |            276.40 |            130.55 |
| Order Priority Checking Query (TPC-H Q4)            |            352.24 |            386.69 |            262.53 |
| Local Supplier Volume (TPC-H Q5)                    |            289.71 |            194.59 |            496.11 |
| Forecasting Revenue Change (TPC-H Q6)               |             29.04 |             53.43 |             69.02 |
| Volume Shipping Query (TPC-H Q7)                    |            605.39 |            542.27 |            273.36 |
| National Market Share (TPC-H Q8)                    |            694.79 |            704.37 |            762.38 |
| Product Type Profit Measure (TPC-H Q9)              |            489.42 |            477.65 |            472.93 |
| Returned Item Reporting Query (TPC-H Q10)           |            213.10 |            217.41 |            292.72 |
| Important Stock Identification (TPC-H Q11)          |             31.56 |             41.05 |            222.29 |
| Shipping Modes and Order Priority (TPC-H Q12)       |            415.85 |            424.75 |            359.97 |
| Customer Distribution (TPC-H Q13)                   |            267.82 |            260.69 |            361.60 |
| Promotion Effect Query (TPC-H Q14)                  |            118.70 |            115.07 |             99.87 |
| Top Supplier Query (TPC-H Q15)                      |            121.05 |            120.24 |            192.45 |
| Parts/Supplier Relationship (TPC-H Q16)             |            157.45 |            160.78 |            216.31 |
| Small-Quantity-Order Revenue (TPC-H Q17)            |            138.98 |            138.76 |             84.25 |
| Large Volume Customer (TPC-H Q18)                   |            344.30 |            338.87 |            217.81 |
| Discounted Revenue (TPC-H Q19)                      |             66.29 |             57.33 |            289.41 |
| Potential Part Promotion (TPC-H Q20)                |            117.49 |            119.02 |            103.73 |
| Suppliers Who Kept Orders Waiting Query (TPC-H Q21) |            380.08 |            378.91 |            296.16 |
| Global Sales Opportunity Query (TPC-H Q22)          |            108.41 |            109.20 |            165.47 |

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
* TEST passed: No reconnects of the benchmarker
* TEST passed: All active queries counted in the totals
* TEST skipped: EXPLAIN captured for every active query (-se/--store-explain not used)
* TEST passed: Workflow as planned
* TEST passed: Results of all benchmarker pods
* TEST passed: Benchmarker pods without errors
* TEST passed: tpch_refresh: Every job has a duration

Test successful!
```

</details>


## Technical Details

### Configuration of Bexhoma

In `cluster.config` there is a section:

```python
'Doris': {
    'loadData': "mysql -h127.0.0.1 -P9030 -uroot -e 'CREATE DATABASE IF NOT EXISTS {database}' && mysql -h127.0.0.1 -P9030 -uroot {database} < {scriptname}",
    'template': {
        'version': '4.1.5',
        'alias': 'Columnwise-E',
        'docker_alias': 'CW-E',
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
    'logfile': ['/opt/apache-doris/fe/log/fe.log', '/opt/apache-doris/be/log/be.INFO'],
    'datadir': '/opt/apache-doris/be/storage/',
    'priceperhourdollar': 0.0,
    'monitor': {...},
},
```

* The database is the name of the volume (`tpch`, `tpcds`, `ssb`, `clickbench`); `loadData` creates it and runs each script in it.
* `dialect` is `PostgreSQL`: Doris runs the standard SQL of the PostgreSQL variants (e.g. `GROUP BY ROLLUP(...)` instead of MySQL's `WITH ROLLUP` in the TPC-DS main texts). The variants with the key `Doris` are picked on top, because the connection names start with `doris`.
* `init_SQL` runs on every connection: `PIPES_AS_CONCAT` makes `||` concatenate strings, as in the PostgreSQL variants.
* `logfile` lists the log files of the frontend (`fe.log`) and the backend (`be.INFO`); bexhoma stores both in the result folder.

### Deployment

* [deploymenttemplate-Doris.yml](https://github.com/Beuth-Erdelt/Benchmark-Experiment-Host-Manager/blob/master/k8s/deploymenttemplate-Doris.yml), image `apache/doris:all-in-one-4.1.5`, no privileges and no operator.
* The image's entrypoint starts FE and BE and registers the backend; the image forces one copy per tablet (`force_olap_table_replication_num = 1`), as one backend needs.
* Service ports: `port-dbms` 9091 → 9030 (MySQL protocol, JDBC), `port-sut-be-http` 8040 (Stream Load of the loaders), `port-sut-fe-http` 8030 (schema API of the frontend, used by the TPC-DS loader).
* The loaders send Stream Load straight to the backend: a frontend would answer with a redirect to the backend's registered address, which in this image is `127.0.0.1`.
* Readiness: the image's `health_check.sh` (backend registered, `/api/health` of FE and BE).
* One volume (`-rst`) for both data directories, mounted with `subPath`: `be/storage` (tablets) and `fe/doris-meta` (catalog). The backend is registered as `127.0.0.1`, so the data is found again in a pod with another IP.
* Node settings: Doris wants `vm.max_map_count` of at least 2000000 on the node, which a pod cannot change. The image skips this check (`SKIP_CHECK_ULIMIT`), so the backend also starts with a lower value; set it on the node for large scale factors. The template raises the soft `nofile` limit to the hard limit (Doris wants at least 60000).

### Server Options

Doris reads its settings only from `fe.conf` and `be.conf`, not from command-line flags.
At start, the template appends every environment variable `DORIS_FE_<key>` to `fe.conf` and every `DORIS_BE_<key>` to `be.conf` as `<key> = <value>`; a later line wins over the image's one.
So `--set` reaches them through the env of the container, for example:

```bash
bexhoma tpch -dbms Doris -sf 1 \
  --set deployment[bexhoma-deployment-doris].container[dbms].env.DORIS_BE_mem_limit=70% \
  run
```

| Variable | Template | Why |
|---|---|---|
| `DORIS_BE_mem_limit` | `80%` | memory the backend may use, of the container's memory limit; the frontend runs in the same container |
| `FE_HEAP` | `8192m` | Java heap of the frontend, Doris' own default (the image has 2 GiB) |
| `BE_HEAP` | `2048m` | Java heap of the backend, Doris' own default (the image has 1 GiB) |

The all-in-one image is tuned for small test machines.
The template removes its `mem_limit` (40%) and its limits of the compaction threads (`base_compaction_num_threads_per_disk`, `cumulative_compaction_num_threads_per_disk`) from `be.conf`, so that Doris' own defaults hold.
With small memory limits (`-lr`), lower `FE_HEAP` as well: heaps and `mem_limit` together must fit into the container.

### Loading

The loaders send one Stream Load per file (HTTP `PUT`, `curl --location-trusted`), each a single transaction: all rows of the file or none.
`max_filter_ratio` stays 0, so one bad row fails the file.
A file counts as loaded only with the status `Success` (or `Publish Timeout`, committed but not yet visible) and as many loaded rows as the file has lines. The loader reports each file (`BEXHOMA_INGEST`); a failed file is not retried and the loader pod fails.

* TPC-H ([loader_tpch_doris](https://github.com/Beuth-Erdelt/Benchmark-Experiment-Host-Manager/tree/master/images/tpch/loader_doris)): `lineitem` lists `l_linenumber` second, because key columns come first in Doris; the loader names the columns of `lineitem.tbl` in file order.
* TPC-DS ([loader_tpcds_doris](https://github.com/Beuth-Erdelt/Benchmark-Experiment-Host-Manager/tree/master/images/tpcds/loader_doris)): an empty field is NULL in TPC-DS. Stream Load makes it NULL for numbers and dates, but `''` for strings, so the loader reads the columns of the table from the frontend's schema API and stores `nullif(<column>, '')` for every string column.
* SSB ([loader_ssb_doris](https://github.com/Beuth-Erdelt/Benchmark-Experiment-Host-Manager/tree/master/images/ssb/loader_doris)): normal and flat (`-xsv flat`). The fact tables list `lo_orderdate` first, because it leads the sort key; the loader names the columns in file order.
* TPC-H refresh stream ([loader_tpch_refresh_doris](https://github.com/Beuth-Erdelt/Benchmark-Experiment-Host-Manager/tree/master/images/tpch_refresh/loader_doris), `-xrs`): RF1 is a Stream Load, RF2 deletes by key in lists of 1024 keys, the most Doris takes in one `DELETE`.
* ClickBench ([loader_clickbench_doris](https://github.com/Beuth-Erdelt/Benchmark-Experiment-Host-Manager/tree/master/images/clickbench/loader_doris)): the rows go from stdin, one Stream Load per batch (`-xbatch`), each a transaction of its own. A Stream Load is capped in size (`streaming_load_max_mb` of the backend, 10 GB by default), so all rows of `hits` need `-xbatch`. The key columns come first in the table; the loader names the columns in file order.

### Schema and Scripts

* [TPC-H Doris](https://github.com/Beuth-Erdelt/Benchmark-Experiment-Host-Manager/tree/master/experiments/tpch/Doris)
* [TPC-DS Doris](https://github.com/Beuth-Erdelt/Benchmark-Experiment-Host-Manager/tree/master/experiments/tpcds/Doris)
* [SSB Doris](https://github.com/Beuth-Erdelt/Benchmark-Experiment-Host-Manager/tree/master/experiments/ssb/Doris)
* [ClickBench Doris](https://github.com/Beuth-Erdelt/Benchmark-Experiment-Host-Manager/tree/master/experiments/clickbench/Doris)

Every table needs a key model and a distribution at creation.
The key columns are the sort key and must be the first columns of the table; Doris has no separate sort key for these tables.

* TPC-H: the key columns are the primary key of the benchmark, Duplicate Key (default) or Unique Key (`table_type`); tablets are hashed by the first key column, orders and lineitem by order key.
* TPC-DS: Duplicate Key tables in the column order of the files, so dimensions are sorted by their key, sales and returns by date; sales and returns of a channel are hashed by item. `dbgen_version` has one bucket.
* SSB: Duplicate Key tables; dimensions sorted and hashed by their key, `lineorder` sorted by order date and hashed by order key.
* ClickBench: the table of upstream ClickBench, Duplicate Key, sorted by `CounterID`, `EventDate`, `UserID`, `EventTime`, `WatchID` and hashed by `UserID` into 192 buckets.
* CHAR is VARCHAR (Doris keeps no blank padding).
* `-xii` and `-xic` run placeholder scripts that only print a note, so the steps show in the loading logs: the sort key is Doris' prefix index, and every column gets zone maps.
* `-xis` runs `ANALYZE TABLE ... WITH SYNC` per table. Without it Doris collects statistics automatically in the background after a load, so the first queries may run before they are there.
* The check script reports row counts, `SHOW DATA` (size and tablets per table) and `SHOW BACKENDS`. Doris updates the sizes in the background: right after a load they may still be 0.

DDL parameters (`-xddl`, see [DDL parameters](DBMS.md#ddl-parameters--xddl)):

| Key | Benchmarks | Values | Default | Effect |
|---|---|---|---|---|
| `table_type` | TPC-H | `duplicate`, `unique` | `duplicate` | key model of all tables: Duplicate Key (append-only, fastest load; a DELETE of the refresh stream -xrs writes a delete predicate that every later read evaluates until base compaction) or Unique Key (merge-on-write: unique keys, deletes and upserts by key) |
| `partition_orders` | TPC-H | `none`, `year`, `month` | `none` | partitions of orders by order date (auto partitions): queries with a date range skip whole partitions; buckets are per partition. A Unique Key table would need the date in its key, so only with table_type=duplicate |
| `partition_lineitem` | TPC-H | `none`, `year`, `month` | `none` | partitions of lineitem by ship date (auto partitions): queries with a ship date range (Q1, Q6, Q14, Q15, Q20) skip whole partitions; buckets are per partition. Only with table_type=duplicate |
| `buckets` | TPC-H, TPC-DS, SSB | `auto`, `1`, `4`, `8`, `12`, `16`, `32`, `64`, `128` | `auto` | buckets (tablets) per table or partition of all tables but the smallest (1 bucket): auto lets Doris choose from the data size and the number of backends; more buckets mean more parallel scans and more tablets to manage |
| `compression` | TPC-H, TPC-DS, SSB | `lz4`, `zstd`, `zlib`, `snappy` | `lz4` | compression of all tables (Doris default LZ4): bytes read vs. CPU per scan |
| `replication_num` | TPC-H, TPC-DS, SSB, ClickBench | `default`, `1`, `2`, `3` | `default` | copies of each tablet: default is default_replication_num of the frontend (1 on a single node, 3 on a cluster); must not exceed the number of backends |
| `colocate_orders` | TPC-H | `off`, `on` | `off` | orders and lineitem in one colocation group: the same bucket of both tables is on the same backend, so their join on the order key runs without a shuffle (Colocate Join); takes effect on a cluster. All tables of a group need the same number of buckets, so it needs an explicit bucket count (buckets, not auto) |
| `colocate_part` | TPC-H | `off`, `on` | `off` | part and partsupp in one colocation group (a group of its own: the part key is INT, the order key BIGINT): their join on the part key runs without a shuffle; takes effect on a cluster. Needs an explicit bucket count (buckets, not auto) |
| `bloom_lineitem` | TPC-H | `off`, `on` | `off` | bloom filter indexes on the foreign keys of lineitem: data pages without a filtered value (=, IN, also runtime filters of joins) are skipped; costs load time and space |
| `bloom_orders` | TPC-H | `off`, `on` | `off` | bloom filter index on the foreign key of orders (o_custkey) |
| `bloom_partsupp` | TPC-H | `off`, `on` | `off` | bloom filter index on the supplier key of partsupp (the part key is its sort key prefix already) |
| `colocate` | TPC-DS | `off`, `on` | `off` | the sales and returns tables of all three channels in one colocation group (all are hashed by their item key): joins of sales and returns on the item key run without a shuffle (Colocate Join); takes effect on a cluster. All tables of a group need the same number of buckets, so it needs an explicit bucket count (buckets, not auto) |
| `bloom_lineorder` | SSB | `off`, `on` | `off` | bloom filter indexes on the dimension keys of lineorder (star schema only; the flat schema filters on attributes): data pages without a value of a join's runtime filter are skipped; costs load time and space |

### Query Variants

`dialect` is `PostgreSQL`; the variants with the key `Doris` come on top, where Doris refuses the PostgreSQL variant.

| Benchmark | Queries | Reason | Rewrite |
|---|---|---|---|
| TPC-H | Q8, Q10 | the PostgreSQL variant casts to `DOUBLE PRECISION`, a syntax error in Doris | the main text |
| TPC-DS | Q36, Q70, Q86 | `grouping()` is not allowed in `ORDER BY` | the sort keys are columns of a derived table |
| ClickBench | Q29 | Doris reads backslash escapes in string literals | the backreference is `\\1`, as in the Doris queries of upstream ClickBench |

The results were compared with PostgreSQL 18 on the same data (SF 1, rounded to 2 decimals): TPC-H 22 of 22, SSB 13 of 13 (normal and flat) and TPC-DS 98 of 99 are identical.

* TPC-DS Q17 differs: `stddev_samp` of a single value is 0 in Doris and NULL in PostgreSQL (and in the SQL standard). The query is not rewritten.
* TPC-DS Q14 and Q72 are identical if PostgreSQL sorts as Doris does (NULL first, strings by bytes), because they sort before `LIMIT 100`.
* 15 of the TPC-DS queries return no rows at SF 1 on both systems.

### Application Metrics

With `-ma`, Prometheus scrapes `/metrics` of the frontend (port 8030: queries, failed queries, latency) and of the backend (port 8040: rows and bytes read, rows loaded, memory).
The frontend exports its query metrics in total and again per user; bexhoma uses the total.

### Load Durability

`-xld` has no effect on Doris: there are no durability scripts for it.

### Reset Scripts

With `-ar`, the reset runs before each benchmarking round:

1. Statistics: n/a (collected automatically after loads, in full with `-xis`)
2. Persist: `reset-flush.sh`: `sync` (segment files of committed loads may still be dirty in the page cache)
3. Counters: n/a (the Prometheus counters of frontend and backend cannot be reset)

See [Reset scripts](DBMS.md#reset-scripts--ar) for the reset contract.


## ClickBench

```bash
bexhoma clickbench \
  -dbms Doris \
  -xqr 1 \
  -nlp 4 \
  -xbatch 10000000 \
  -xdt \
  -ms $BEXHOMA_MS \
  -t 1800 \
  -lc 16 \
  -lr 32Gi \
  -rc 16 \
  -rr 32Gi \
  -rss 100Gi \
  -rnn $BEXHOMA_NODE_SUT -rnl $BEXHOMA_NODE_LOAD -rnb $BEXHOMA_NODE_BENCHMARK \
  -ks no \
  run &>$LOG_DIR/docs_clickbench_doris.log
```

This loads all rows of `hits` in load commands of 10 million rows and runs the 43 queries once each.
The options are explained in [Benchmark: ClickBench](Example-ClickBench.md).

### Example Result

<details>
<summary>Show <a href="https://github.com/Beuth-Erdelt/Benchmark-Experiment-Host-Manager/blob/master/logs_tests/docs_clickbench_doris_summary.md" target="_blank" rel="noopener">docs_clickbench_doris.log</a></summary>

```markdown
## Show Summary

### Workload
ClickBench Queries (hits (all rows))
* Type: clickbench
* Duration: 829s 
* Code: 1798650639
* This includes the 43 queries of ClickBench (https://github.com/ClickHouse/ClickBench) on the table hits, with the constants of upstream ClickBench. Each query runs three times: run 1, and the hot run = the smaller of runs 2 and 3.
* This experiment compares run time and resource consumption of the ClickBench queries in different DBMS.
  * Data is the hits table of ClickBench, downloaded by the generator (URL and SHA-256 in its log).
  * Each loading pod sends its rows in load commands of 10,000,000 rows, each committed on its own (-xbatch).
  * ClickBench data is loaded and benchmark is executed.
  * Queries use the constants of upstream ClickBench (-xqv fixed).
  * Each query runs 1 time(s) in one stream (upstream: 3), so only run 1 is reported, no hot run. No caches are dropped before run 1.
  * Timeout per query is 1800.
  * Data transfer volume per query is also measured.
  * Load durability is relaxed (-xld; restored after the load).
  * Experiment uses bexhoma version 0.15.0.
  * Experiment is limited to DBMS ['Doris'].
  * Import is handled by 4 processes (pods).
  * Loading is fixed to cl-worker38.
  * Benchmarking is fixed to cl-worker38.
  * SUT is fixed to cl-worker36.
  * Database uses ephemeral storage of size 100Gi.
  * Loading is tested with [1] threads, split into [4] pods.
  * Benchmarking is tested with [1] threads, split into [1] pods.
  * Benchmarking is run as [1] times the number of benchmarking pods.
  * Experiment is run once.
  * Maximum DBMS per experiment is 1.
  * Experiment is stopped and removed from the cluster at the first failed test (-ff).
  * Loading is not checked for idleness: that needs monitoring (-m or -mc).
  * SUT requests 16 CPU and 32Gi RAM. CPU limit is 16. RAM limit is 32Gi.

### Connections
* doris-1-1-1-1-1 uses docker image apache/doris:all-in-one-4.1.5
  * RAM:2164173156352
  * CPU:INTEL(R) XEON(R) PLATINUM 8570
  * Cores:224
  * host:6.8.0-147-generic
  * node:cl-worker36
  * disk:791876
  * datadisk:29998
  * cpu_list:0-223
  * requests_cpu:16
  * requests_memory:32Gi
  * limits_cpu:16
  * limits_memory:32Gi
  * resources_total: 16.0 CPU, 32.0 GiB RAM requested in 1 pods
    * sut: 1 x, 16.0 CPU, 32.0 GiB RAM
  * load_durability: relaxed
  * eval_parameters
    * code:1798650639

### Ingestion
* Doris-1: 4 of 4 units ok

### SUT Container Restarts
* bexhoma-sut-doris-1-1798650639-65d5fdc4b9-bbqpc: 0

### Workflow

#### Actual

* DBMS Doris-1 - Experiment 1 Client 1: clickbench (1 pods)

#### Planned

* DBMS Doris-1 - Experiment 1 Client 1: clickbench (1 pods)

### Loading

#### Per Run

| DBMS      |   experiment_run |   SF |   time_load |   time_preload |   time_generate |   time_ingest |   time_postload |   loading_pods |   threads | tenant_id   | type_tenants   |   num_tenants | vol_tenants   |   Throughput [SF/h] | loading_inherited   |
|:----------|-----------------:|-----:|------------:|---------------:|----------------:|--------------:|----------------:|---------------:|----------:|:------------|:---------------|--------------:|:--------------|--------------------:|:--------------------|
| Doris-1-1 |                1 |    1 |      226.00 |           6.00 |            1.00 |        209.00 |           10.00 |              4 |         0 |             | None           |             0 | False         |               15.93 | False               |

### Benchmarking

#### Phase Factors

| phase       | configuration   |
|:------------|:----------------|
| doris-1-1-1 | Doris-1         |

One row per phase, with only the setup that differs between phases; everything else is the same for all phases. Columns are named as in the connection parameters: `pods` is the number of benchmarker pods of the phase, `host_requests_*`/`host_limits_*` are the SUT's resources, `arg_*` its DBMS arguments.

#### Per Connection

| connection      | phase       | job           |   experiment_run |   client |   benchmark_run |   child |   SF |   num_of_queries |   num_of_executions |   time [s] |   Geo Times [s] |   Power@Size [~Q/h] |   Throughput@Size |   tenant_id |
|:----------------|:------------|:--------------|-----------------:|---------:|----------------:|--------:|-----:|-----------------:|--------------------:|-----------:|----------------:|--------------------:|------------------:|------------:|
| doris-1-1-1-1-1 | doris-1-1-1 | doris-1-1-1-1 |                1 |        1 |               1 |       1 | 1.00 |               43 |                  43 |         69 |            0.37 |            10065.30 |           2243.48 |          -1 |

#### Per Phase

| DBMS        | phase       |   experiment_run |   client |   benchmark_run |   pod_count |   SF |   num_of_queries |   num_of_executions |   time [s] |   Geo Times [s] |   Power@Size [~Q/h] |   Throughput@Size |   tenant_id |
|:------------|:------------|-----------------:|---------:|----------------:|------------:|-----:|-----------------:|--------------------:|-----------:|----------------:|--------------------:|------------------:|------------:|
| doris-1-1-1 | doris-1-1-1 |                1 |        1 |               1 |           1 | 1.00 |               43 |                  43 |         69 |            0.37 |            10065.30 |           2243.48 |          -1 |

#### Query Completion per Phase

| phase       |   pods | Q1 (ClickBench Q0)   | Q2 (ClickBench Q1)   | Q3 (ClickBench Q2)   | Q4 (ClickBench Q3)   | Q5 (ClickBench Q4)   | Q6 (ClickBench Q5)   | Q7 (ClickBench Q6)   | Q8 (ClickBench Q7)   | Q9 (ClickBench Q8)   | Q10 (ClickBench Q9)   | Q11 (ClickBench Q10)   | Q12 (ClickBench Q11)   | Q13 (ClickBench Q12)   | Q14 (ClickBench Q13)   | Q15 (ClickBench Q14)   | Q16 (ClickBench Q15)   | Q17 (ClickBench Q16)   | Q18 (ClickBench Q17)   | Q19 (ClickBench Q18)   | Q20 (ClickBench Q19)   | Q21 (ClickBench Q20)   | Q22 (ClickBench Q21)   | Q23 (ClickBench Q22)   | Q24 (ClickBench Q23)   | Q25 (ClickBench Q24)   | Q26 (ClickBench Q25)   | Q27 (ClickBench Q26)   | Q28 (ClickBench Q27)   | Q29 (ClickBench Q28)   | Q30 (ClickBench Q29)   | Q31 (ClickBench Q30)   | Q32 (ClickBench Q31)   | Q33 (ClickBench Q32)   | Q34 (ClickBench Q33)   | Q35 (ClickBench Q34)   | Q36 (ClickBench Q35)   | Q37 (ClickBench Q36)   | Q38 (ClickBench Q37)   | Q39 (ClickBench Q38)   | Q40 (ClickBench Q39)   | Q41 (ClickBench Q40)   | Q42 (ClickBench Q41)   | Q43 (ClickBench Q42)   | complete   |
|:------------|-------:|:---------------------|:---------------------|:---------------------|:---------------------|:---------------------|:---------------------|:---------------------|:---------------------|:---------------------|:----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------|
| doris-1-1-1 |      1 | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                   | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | yes        |

Pods that completed each query, out of the pods the phase ran (`completed/pods`). Counted per phase, so a failure in one phase does not change another phase's row. `complete` = every pod completed every active query.

### ClickBench Runs [s]

| connection      |   queries run 1 |   run 1 sum [s] |   run 1 geo [s] |
|:----------------|----------------:|----------------:|----------------:|
| doris-1-1-1-1-1 |              43 |          64.447 |           0.358 |

Run 1 = first run of each query; the queries ran fewer than three times (-xqr), so there is no hot run. No caches are dropped before run 1. Sum and geometric mean over the queries with a value; `queries` counts them.

### ClickBench Runs per Query [s]

| Queries              |   doris-1-1-1-1-1 run 1 |
|:---------------------|------------------------:|
| Q1 (ClickBench Q0)   |                   0.050 |
| Q2 (ClickBench Q1)   |                   0.060 |
| Q3 (ClickBench Q2)   |                   0.079 |
| Q4 (ClickBench Q3)   |                   0.240 |
| Q5 (ClickBench Q4)   |                   0.081 |
| Q6 (ClickBench Q5)   |                   0.917 |
| Q7 (ClickBench Q6)   |                   0.005 |
| Q8 (ClickBench Q7)   |                   0.045 |
| Q9 (ClickBench Q8)   |                   0.450 |
| Q10 (ClickBench Q9)  |                   0.757 |
| Q11 (ClickBench Q10) |                   0.168 |
| Q12 (ClickBench Q11) |                   0.117 |
| Q13 (ClickBench Q12) |                   0.443 |
| Q14 (ClickBench Q13) |                   1.036 |
| Q15 (ClickBench Q14) |                   0.551 |
| Q16 (ClickBench Q15) |                   0.249 |
| Q17 (ClickBench Q16) |                   1.311 |
| Q18 (ClickBench Q17) |                   0.150 |
| Q19 (ClickBench Q18) |                   2.461 |
| Q20 (ClickBench Q19) |                   0.026 |
| Q21 (ClickBench Q20) |                   2.788 |
| Q22 (ClickBench Q21) |                   2.470 |
| Q23 (ClickBench Q22) |                   5.390 |
| Q24 (ClickBench Q23) |                   0.912 |
| Q25 (ClickBench Q24) |                   0.191 |
| Q26 (ClickBench Q25) |                   0.179 |
| Q27 (ClickBench Q26) |                   0.286 |
| Q28 (ClickBench Q27) |                   3.180 |
| Q29 (ClickBench Q28) |                  11.122 |
| Q30 (ClickBench Q29) |                   0.080 |
| Q31 (ClickBench Q30) |                   0.929 |
| Q32 (ClickBench Q31) |                   1.046 |
| Q33 (ClickBench Q32) |                   6.570 |
| Q34 (ClickBench Q33) |                   6.330 |
| Q35 (ClickBench Q34) |                  12.300 |
| Q36 (ClickBench Q35) |                   0.669 |
| Q37 (ClickBench Q36) |                   0.239 |
| Q38 (ClickBench Q37) |                   0.062 |
| Q39 (ClickBench Q38) |                   0.054 |
| Q40 (ClickBench Q39) |                   0.284 |
| Q41 (ClickBench Q40) |                   0.065 |
| Q42 (ClickBench Q41) |                   0.054 |
| Q43 (ClickBench Q42) |                   0.050 |

### Latency of Timer Execution [ms]
| Queries              |   doris-1-1-1-1-1 |
|:---------------------|------------------:|
| Q1 (ClickBench Q0)   |             49.76 |
| Q2 (ClickBench Q1)   |             60.17 |
| Q3 (ClickBench Q2)   |             79.37 |
| Q4 (ClickBench Q3)   |            240.33 |
| Q5 (ClickBench Q4)   |             80.67 |
| Q6 (ClickBench Q5)   |            917.05 |
| Q7 (ClickBench Q6)   |              4.98 |
| Q8 (ClickBench Q7)   |             44.68 |
| Q9 (ClickBench Q8)   |            450.45 |
| Q10 (ClickBench Q9)  |            757.02 |
| Q11 (ClickBench Q10) |            168.05 |
| Q12 (ClickBench Q11) |            117.11 |
| Q13 (ClickBench Q12) |            442.59 |
| Q14 (ClickBench Q13) |           1036.18 |
| Q15 (ClickBench Q14) |            550.73 |
| Q16 (ClickBench Q15) |            249.34 |
| Q17 (ClickBench Q16) |           1310.89 |
| Q18 (ClickBench Q17) |            150.48 |
| Q19 (ClickBench Q18) |           2461.09 |
| Q20 (ClickBench Q19) |             26.36 |
| Q21 (ClickBench Q20) |           2788.10 |
| Q22 (ClickBench Q21) |           2469.62 |
| Q23 (ClickBench Q22) |           5389.62 |
| Q24 (ClickBench Q23) |            911.73 |
| Q25 (ClickBench Q24) |            190.93 |
| Q26 (ClickBench Q25) |            179.39 |
| Q27 (ClickBench Q26) |            286.50 |
| Q28 (ClickBench Q27) |           3179.67 |
| Q29 (ClickBench Q28) |          11121.92 |
| Q30 (ClickBench Q29) |             80.20 |
| Q31 (ClickBench Q30) |            929.20 |
| Q32 (ClickBench Q31) |           1046.36 |
| Q33 (ClickBench Q32) |           6570.42 |
| Q34 (ClickBench Q33) |           6329.57 |
| Q35 (ClickBench Q34) |          12299.55 |
| Q36 (ClickBench Q35) |            669.33 |
| Q37 (ClickBench Q36) |            239.03 |
| Q38 (ClickBench Q37) |             61.82 |
| Q39 (ClickBench Q38) |             54.32 |
| Q40 (ClickBench Q39) |            283.61 |
| Q41 (ClickBench Q40) |             64.59 |
| Q42 (ClickBench Q41) |             54.26 |
| Q43 (ClickBench Q42) |             49.57 |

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
* TEST passed: No reconnects of the benchmarker
* TEST passed: All active queries counted in the totals
* TEST skipped: EXPLAIN captured for every active query (-se/--store-explain not used)
* TEST passed: Workflow as planned
* TEST passed: Results of all benchmarker pods
* TEST passed: Benchmarker pods without errors

Test successful!
```

</details>


## Cluster

`DorisCluster` runs the frontend and the backends in pods of their own: one frontend (StatefulSet) and `-nw` backends (the workers).
It uses the scripts, loaders and query variants of Doris.
The data is on the volumes of the backends (shared-nothing).

### TPC-H on the Cluster

```bash
bexhoma tpch \
  -dbms DorisCluster \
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
  run &>$LOG_DIR/docs_tpch_doriscluster.log
```

This
* starts a frontend and 3 backends (`-nw`), the frontend and each backend on a node of their own as far as the nodes allow (`-rnw`)
  * the backends with 16 CPUs and 64 GiB RAM each (`-rc`, `-lc`, `-rr`, `-lr`) and a volume of 50 GiB each (`-rss`, `-rst`)
  * the frontend with the resources of its template and a volume of 10 GiB for the catalog
* registers the backends at the frontend
* creates the TPC-H schema with 3 copies of each tablet (Doris' default) and loads the data (`-nlp`)
* runs the 22 TPC-H queries, then starts new pods on the loaded volumes and runs them again (`-nc 2`)

#### Example Result

<details>
<summary>Show <a href="https://github.com/Beuth-Erdelt/Benchmark-Experiment-Host-Manager/blob/master/logs_tests/docs_tpch_doriscluster_summary.md" target="_blank" rel="noopener">docs_tpch_doriscluster.log</a></summary>

```markdown
## Show Summary

### Workload
TPC-H Queries SF=10
* Type: tpch
* Duration: 1048s 
* Code: 1798649394
* This includes the reading queries of TPC-H.
* This experiment compares run time and resource consumption of TPC-H queries in different DBMS.
  * TPC-H (SF=10) data is loaded and benchmark is executed.
  * Query ordering is Q1 - Q22.
  * All instances use the same query parameters.
  * Timeout per query is 1800.
  * Data transfer volume per query is also measured.
  * Load durability is relaxed (-xld; restored after the load).
  * Experiment uses bexhoma version 0.15.0.
  * System metrics are monitored by a cluster-wide installation for the SUT.
  * Application metrics are monitored by sidecar containers.
  * Experiment is limited to DBMS ['DorisCluster'].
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
  * Maximum DBMS per experiment is 1.
  * Experiment is stopped and removed from the cluster at the first failed test (-ff).
  * Loading of a configuration is aborted when its SUT and loading pods stay idle (below 0.05 CPUs) for 15 minutes.
  * Distributed DBMS uses 3 worker nodes, 0 replicas and 0 shards per node.
  * SUT requests 16 CPU and 64Gi RAM. CPU limit is 16. RAM limit is 64Gi.

### Connections
* doriscluster-1-1-1-1-1 uses docker image apache/doris:fe-4.1.5
  * RAM:2164173156352
  * CPU:INTEL(R) XEON(R) PLATINUM 8570
  * Cores:224
  * host:6.8.0-147-generic
  * node:cl-worker36
  * disk:761852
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
    * disk:761852
    * datadisk:1
    * volume_size:9.8G
    * volume_used:468K
    * cpu_list:0-223
  * worker 0
    * RAM:2164173156352
    * CPU:INTEL(R) XEON(R) PLATINUM 8570
    * Cores:224
    * host:6.8.0-147-generic
    * node:cl-worker36
    * disk:761852
    * datadisk:6165
    * volume_size:49G
    * volume_used:6.1G
    * cpu_list:0-223
  * worker 1
    * RAM:1081853997056
    * CPU:Intel(R) Xeon(R) Gold 6438Y+
    * Cores:128
    * host:6.8.0-137-generic
    * node:cl-worker37
    * disk:484080
    * datadisk:6165
    * volume_size:49G
    * volume_used:6.1G
    * cpu_list:0-127
  * worker 2
    * RAM:1081742733312
    * CPU:AMD EPYC 7502 32-Core Processor
    * Cores:128
    * host:6.8.0-146-generic
    * node:cl-worker29
    * disk:673586
    * datadisk:6165
    * volume_size:49G
    * volume_used:6.1G
    * cpu_list:0-127
  * resources_total: 49.25 CPU, 202.5 GiB RAM requested in 5 pods
    * fe: 1 x, 1.0 CPU, 10.0 GiB RAM
    * worker: 3 x, 48.0 CPU, 192.0 GiB RAM
    * sut: 1 x, 0.25 CPU, 0.5 GiB RAM
  * load_durability: relaxed
  * eval_parameters
    * code:1798649394
    * BEXHOMA_WORKERS:3
* doriscluster-1-2-1-1-1 uses docker image apache/doris:fe-4.1.5
  * RAM:2164173156352
  * CPU:INTEL(R) XEON(R) PLATINUM 8570
  * Cores:224
  * host:6.8.0-147-generic
  * node:cl-worker36
  * disk:761879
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
    * disk:761869
    * datadisk:1
    * volume_size:9.8G
    * volume_used:824K
    * cpu_list:0-223
  * worker 0
    * RAM:2164173156352
    * CPU:INTEL(R) XEON(R) PLATINUM 8570
    * Cores:224
    * host:6.8.0-147-generic
    * node:cl-worker36
    * disk:761869
    * datadisk:6165
    * volume_size:49G
    * volume_used:6.1G
    * cpu_list:0-223
  * worker 1
    * RAM:1081742733312
    * CPU:AMD EPYC 7502 32-Core Processor
    * Cores:128
    * host:6.8.0-146-generic
    * node:cl-worker29
    * disk:673583
    * datadisk:6165
    * volume_size:49G
    * volume_used:6.1G
    * cpu_list:0-127
  * worker 2
    * RAM:1081853997056
    * CPU:Intel(R) Xeon(R) Gold 6438Y+
    * Cores:128
    * host:6.8.0-137-generic
    * node:cl-worker37
    * disk:484087
    * datadisk:6165
    * volume_size:49G
    * volume_used:6.1G
    * cpu_list:0-127
  * resources_total: 49.25 CPU, 202.5 GiB RAM requested in 5 pods
    * fe: 1 x, 1.0 CPU, 10.0 GiB RAM
    * worker: 3 x, 48.0 CPU, 192.0 GiB RAM
    * sut: 1 x, 0.25 CPU, 0.5 GiB RAM
  * load_durability: relaxed
  * eval_parameters
    * code:1798649394
    * BEXHOMA_WORKERS:3

### Inherited Loading
* loading skipped, loading times copied from an earlier repetition: DorisCluster-1-2

### Data Parameters of Reused Volumes
* DorisCluster-1: DDL values of the volume: table_type=duplicate, partition_orders=none, partition_lineitem=none, buckets=auto, compression=lz4, replication_num=default, colocate_orders=off, colocate_part=off, bloom_lineitem=off, bloom_orders=off, bloom_partsupp=off
* DorisCluster-1: loading values of the volume: script=Schema, indexing=Checks

### Ingestion
* DorisCluster-1: 50 of 50 units ok

### SUT Container Restarts
* bexhoma-sut-doriscluster-1-1798649394-64979f6469-zcsk2: 0
* bx-fe-doc-nvme-tpch-10-0: 0
* bx-w-doc-nvme-tpch-10-0: 0
* bx-w-doc-nvme-tpch-10-1: 0
* bx-w-doc-nvme-tpch-10-2: 0
* bexhoma-sut-doriscluster-1-1798649394-99db8c885-8wn6d: 0

### Workflow

#### Actual

* DBMS DorisCluster-1 - Experiment 1 Client 1: tpch (1 pods)
* DBMS DorisCluster-1 - Experiment 2 Client 1: tpch (1 pods)

#### Planned

* DBMS DorisCluster-1 - Experiment 1 Client 1: tpch (1 pods)
* DBMS DorisCluster-1 - Experiment 2 Client 1: tpch (1 pods)

### Loading

#### Per Run

| DBMS             |   experiment_run |   SF |   time_load |   time_preload |   time_generate |   time_ingest |   time_postload |   loading_pods |   threads | tenant_id   | type_tenants   |   num_tenants | vol_tenants   |   Throughput [SF/h] | loading_inherited   |
|:-----------------|-----------------:|-----:|------------:|---------------:|----------------:|--------------:|----------------:|---------------:|----------:|:------------|:---------------|--------------:|:--------------|--------------------:|:--------------------|
| DorisCluster-1-1 |                1 |   10 |       98.00 |          20.00 |           19.00 |         46.00 |           13.00 |              8 |         0 |             | None           |             0 | False         |              367.35 | False               |
| DorisCluster-1-2 |                2 |   10 |       98.00 |          20.00 |           19.00 |         46.00 |           13.00 |              8 |         0 |             | None           |             0 | False         |              367.35 | True                |

### Benchmarking

#### Phase Factors

| phase              | configuration   |   experiment_run |
|:-------------------|:----------------|-----------------:|
| doriscluster-1-1-1 | DorisCluster-1  |                1 |
| doriscluster-1-2-1 | DorisCluster-1  |                2 |

One row per phase, with only the setup that differs between phases; everything else is the same for all phases. Columns are named as in the connection parameters: `pods` is the number of benchmarker pods of the phase, `host_requests_*`/`host_limits_*` are the SUT's resources, `arg_*` its DBMS arguments.

#### Per Connection

| connection             | phase              | job                  |   experiment_run |   client |   benchmark_run |   child |    SF |   num_of_queries |   num_of_executions |   time [s] |   Geo Times [s] |   Power@Size [~Q/h] |   Throughput@Size |   tenant_id |
|:-----------------------|:-------------------|:---------------------|-----------------:|---------:|----------------:|--------:|------:|-----------------:|--------------------:|-----------:|----------------:|--------------------:|------------------:|------------:|
| doriscluster-1-1-1-1-1 | doriscluster-1-1-1 | doriscluster-1-1-1-1 |                1 |        1 |               1 |       1 | 10.00 |               22 |                  22 |         20 |            0.58 |            65148.06 |          39600.00 |          -1 |
| doriscluster-1-2-1-1-1 | doriscluster-1-2-1 | doriscluster-1-2-1-1 |                2 |        1 |               1 |       1 | 10.00 |               22 |                  22 |         21 |            0.67 |            57515.12 |          37714.29 |          -1 |

#### Per Phase

| DBMS               | phase              |   experiment_run |   client |   benchmark_run |   pod_count |    SF |   num_of_queries |   num_of_executions |   time [s] |   Geo Times [s] |   Power@Size [~Q/h] |   Throughput@Size |   tenant_id |
|:-------------------|:-------------------|-----------------:|---------:|----------------:|------------:|------:|-----------------:|--------------------:|-----------:|----------------:|--------------------:|------------------:|------------:|
| doriscluster-1-1-1 | doriscluster-1-1-1 |                1 |        1 |               1 |           1 | 10.00 |               22 |                  22 |         20 |            0.58 |            65148.06 |          39600.00 |          -1 |
| doriscluster-1-2-1 | doriscluster-1-2-1 |                2 |        1 |               1 |           1 | 10.00 |               22 |                  22 |         21 |            0.67 |            57515.12 |          37714.29 |          -1 |

#### Query Completion per Phase

| phase              |   pods | Pricing Summary Report (TPC-H Q1)   | Minimum Cost Supplier Query (TPC-H Q2)   | Shipping Priority (TPC-H Q3)   | Order Priority Checking Query (TPC-H Q4)   | Local Supplier Volume (TPC-H Q5)   | Forecasting Revenue Change (TPC-H Q6)   | Volume Shipping Query (TPC-H Q7)   | National Market Share (TPC-H Q8)   | Product Type Profit Measure (TPC-H Q9)   | Returned Item Reporting Query (TPC-H Q10)   | Important Stock Identification (TPC-H Q11)   | Shipping Modes and Order Priority (TPC-H Q12)   | Customer Distribution (TPC-H Q13)   | Promotion Effect Query (TPC-H Q14)   | Top Supplier Query (TPC-H Q15)   | Parts/Supplier Relationship (TPC-H Q16)   | Small-Quantity-Order Revenue (TPC-H Q17)   | Large Volume Customer (TPC-H Q18)   | Discounted Revenue (TPC-H Q19)   | Potential Part Promotion (TPC-H Q20)   | Suppliers Who Kept Orders Waiting Query (TPC-H Q21)   | Global Sales Opportunity Query (TPC-H Q22)   | complete   |
|:-------------------|-------:|:------------------------------------|:-----------------------------------------|:-------------------------------|:-------------------------------------------|:-----------------------------------|:----------------------------------------|:-----------------------------------|:-----------------------------------|:-----------------------------------------|:--------------------------------------------|:---------------------------------------------|:------------------------------------------------|:------------------------------------|:-------------------------------------|:---------------------------------|:------------------------------------------|:-------------------------------------------|:------------------------------------|:---------------------------------|:---------------------------------------|:------------------------------------------------------|:---------------------------------------------|:-----------|
| doriscluster-1-1-1 |      1 | 1/1                                 | 1/1                                      | 1/1                            | 1/1                                        | 1/1                                | 1/1                                     | 1/1                                | 1/1                                | 1/1                                      | 1/1                                         | 1/1                                          | 1/1                                             | 1/1                                 | 1/1                                  | 1/1                              | 1/1                                       | 1/1                                        | 1/1                                 | 1/1                              | 1/1                                    | 1/1                                                   | 1/1                                          | yes        |
| doriscluster-1-2-1 |      1 | 1/1                                 | 1/1                                      | 1/1                            | 1/1                                        | 1/1                                | 1/1                                     | 1/1                                | 1/1                                | 1/1                                      | 1/1                                         | 1/1                                          | 1/1                                             | 1/1                                 | 1/1                                  | 1/1                              | 1/1                                       | 1/1                                        | 1/1                                 | 1/1                              | 1/1                                    | 1/1                                                   | 1/1                                          | yes        |

Pods that completed each query, out of the pods the phase ran (`completed/pods`). Counted per phase, so a failure in one phase does not change another phase's row. `complete` = every pod completed every active query.

### Latency of Timer Execution [ms]
| Queries                                             |   doriscluster-1-1-1-1-1 |   doriscluster-1-2-1-1-1 |
|:----------------------------------------------------|-------------------------:|-------------------------:|
| Pricing Summary Report (TPC-H Q1)                   |                  1093.28 |                  1304.06 |
| Minimum Cost Supplier Query (TPC-H Q2)              |                   621.65 |                   814.13 |
| Shipping Priority (TPC-H Q3)                        |                   406.75 |                   498.40 |
| Order Priority Checking Query (TPC-H Q4)            |                   612.50 |                   697.11 |
| Local Supplier Volume (TPC-H Q5)                    |                   830.52 |                   984.39 |
| Forecasting Revenue Change (TPC-H Q6)               |                   111.74 |                   139.51 |
| Volume Shipping Query (TPC-H Q7)                    |                   862.13 |                   968.59 |
| National Market Share (TPC-H Q8)                    |                  1040.41 |                  1159.28 |
| Product Type Profit Measure (TPC-H Q9)              |                   687.19 |                   763.11 |
| Returned Item Reporting Query (TPC-H Q10)           |                   450.93 |                   513.07 |
| Important Stock Identification (TPC-H Q11)          |                   400.50 |                   367.18 |
| Shipping Modes and Order Priority (TPC-H Q12)       |                   564.95 |                   684.39 |
| Customer Distribution (TPC-H Q13)                   |                   902.80 |                  1068.28 |
| Promotion Effect Query (TPC-H Q14)                  |                   622.69 |                   651.31 |
| Top Supplier Query (TPC-H Q15)                      |                   519.09 |                   494.17 |
| Parts/Supplier Relationship (TPC-H Q16)             |                   521.10 |                   487.67 |
| Small-Quantity-Order Revenue (TPC-H Q17)            |                   376.82 |                   457.31 |
| Large Volume Customer (TPC-H Q18)                   |                   944.34 |                  1077.05 |
| Discounted Revenue (TPC-H Q19)                      |                   245.25 |                   281.26 |
| Potential Part Promotion (TPC-H Q20)                |                   573.09 |                   679.16 |
| Suppliers Who Kept Orders Waiting Query (TPC-H Q21) |                   880.55 |                   850.02 |
| Global Sales Opportunity Query (TPC-H Q22)          |                   325.15 |                   444.73 |

### Errors (failed queries)

No errors

### Warnings (result mismatch)

No warnings

### Monitoring

### Loading phase: component fe

| DBMS                 |   CPU [CPUs] |   Max CPU |   Max RAM [Gb] |   Max RAM Cached [Gb] |
|:---------------------|-------------:|----------:|---------------:|----------------------:|
| doriscluster-1-1-1-1 |        47.86 |      0.54 |           1.38 |                  1.38 |

### Loading phase: component worker

| DBMS                 |   CPU [CPUs] |   Max CPU |   Max RAM [Gb] |   Max RAM Cached [Gb] |
|:---------------------|-------------:|----------:|---------------:|----------------------:|
| doriscluster-1-1-1-1 |      1016.72 |     20.03 |          29.95 |                 45.35 |

### Benchmarking phase: component fe

| DBMS                 | CPU [CPUs]   |   Max CPU |   Max RAM [Gb] |   Max RAM Cached [Gb] |
|:---------------------|:-------------|----------:|---------------:|----------------------:|
| doriscluster-1-1-1-1 | n/a          |      0.17 |           1.38 |                  1.38 |
| doriscluster-1-2-1-1 | n/a          |      0.36 |           1.21 |                  1.21 |

### Benchmarking phase: component worker

| DBMS                 | CPU [CPUs]   |   Max CPU |   Max RAM [Gb] |   Max RAM Cached [Gb] |
|:---------------------|:-------------|----------:|---------------:|----------------------:|
| doriscluster-1-1-1-1 | n/a          |      2.06 |          11.54 |                 30.13 |
| doriscluster-1-2-1-1 | n/a          |      6.44 |          13.30 |                 16.41 |

### Application Metrics

#### Loading phase: component worker

| DBMS                 |   Queries [queries/s] |   Failed Queries [count] |   Query Latency, 99th Percentile [ms] |   Rows Read [rows/s] |   Data Read [MiB/s] |
|:---------------------|----------------------:|-------------------------:|--------------------------------------:|---------------------:|--------------------:|
| doriscluster-1-1-1-1 |                  0.07 |                     0.00 |                                 13.00 |           1268703.29 |               10.92 |

#### Benchmarking phase: component worker

| DBMS                 |   Queries [queries/s] |   Failed Queries [count] |   Query Latency, 99th Percentile [ms] |   Rows Read [rows/s] |   Data Read [MiB/s] |
|:---------------------|----------------------:|-------------------------:|--------------------------------------:|---------------------:|--------------------:|
| doriscluster-1-1-1-1 |                  0.04 |                     0.00 |                               1032.00 |           7347555.74 |              164.48 |
| doriscluster-1-2-1-1 |                  0.03 |                     0.00 |                                 20.00 |           2007132.32 |               56.94 |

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
* TEST passed: No reconnects of the benchmarker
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
  -dbms DorisCluster \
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
  run &>$LOG_DIR/docs_tpch_doriscluster_copies.log
```

This compares 1 and 3 copies of each tablet (`-xddl replication_num=1,3`, two configurations) on 3 backends.

#### Example Result

<details>
<summary>Show <a href="https://github.com/Beuth-Erdelt/Benchmark-Experiment-Host-Manager/blob/master/logs_tests/docs_tpch_doriscluster_copies_summary.md" target="_blank" rel="noopener">docs_tpch_doriscluster_copies.log</a></summary>

```markdown
## Show Summary

### Workload
TPC-H Queries SF=10
* Type: tpch
* Duration: 975s 
* Code: 1798660393
* This includes the reading queries of TPC-H.
* This experiment compares run time and resource consumption of TPC-H queries in different DBMS.
  * TPC-H (SF=10) data is loaded and benchmark is executed.
  * Query ordering is Q1 - Q22.
  * All instances use the same query parameters.
  * Timeout per query is 1800.
  * Data transfer volume per query is also measured.
  * DDL parameters: replication_num=1,3.
  * Load durability is relaxed (-xld; restored after the load).
  * Experiment uses bexhoma version 0.15.0.
  * Experiment is limited to DBMS ['DorisCluster'].
  * Import is handled by 8 processes (pods).
  * Loading is fixed to cl-worker38.
  * Benchmarking is fixed to cl-worker38.
  * SUT is fixed to cl-worker36.
  * Workers are fixed to cl-worker36, cl-worker37, cl-worker29.
  * Loading is tested with [1] threads, split into [8] pods.
  * Benchmarking is tested with [1] threads, split into [1] pods.
  * Benchmarking is run as [1] times the number of benchmarking pods.
  * Experiment is run once.
  * Maximum DBMS per experiment is 1.
  * Experiment is stopped and removed from the cluster at the first failed test (-ff).
  * Loading is not checked for idleness: that needs monitoring (-m or -mc).
  * Distributed DBMS uses 3 worker nodes, 0 replicas and 0 shards per node.
  * SUT requests 16 CPU and 64Gi RAM. CPU limit is 16. RAM limit is 64Gi.

### Connections
* doriscluster-1-1-1-1-1 uses docker image apache/doris:fe-4.1.5
  * RAM:2164173156352
  * CPU:INTEL(R) XEON(R) PLATINUM 8570
  * Cores:224
  * host:6.8.0-147-generic
  * node:cl-worker36
  * disk:765956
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
    * disk:765957
    * datadisk:1
    * cpu_list:0-223
  * worker 0
    * RAM:2164173156352
    * CPU:INTEL(R) XEON(R) PLATINUM 8570
    * Cores:224
    * host:6.8.0-147-generic
    * node:cl-worker36
    * disk:765957
    * datadisk:2291
    * cpu_list:0-223
  * worker 1
    * RAM:1081853997056
    * CPU:Intel(R) Xeon(R) Gold 6438Y+
    * Cores:128
    * host:6.8.0-137-generic
    * node:cl-worker37
    * disk:486067
    * datadisk:1906
    * cpu_list:0-127
  * worker 2
    * RAM:1081742733312
    * CPU:AMD EPYC 7502 32-Core Processor
    * Cores:128
    * host:6.8.0-146-generic
    * node:cl-worker29
    * disk:675656
    * datadisk:2084
    * cpu_list:0-127
  * resources_total: 49.25 CPU, 202.5 GiB RAM requested in 5 pods
    * fe: 1 x, 1.0 CPU, 10.0 GiB RAM
    * worker: 3 x, 48.0 CPU, 192.0 GiB RAM
    * sut: 1 x, 0.25 CPU, 0.5 GiB RAM
  * load_durability: relaxed
  * eval_parameters
    * code:1798660393
    * BEXHOMA_WORKERS:3
    * ddl_replication_num:1
* doriscluster-2-1-1-1-1 uses docker image apache/doris:fe-4.1.5
  * RAM:2164173156352
  * CPU:INTEL(R) XEON(R) PLATINUM 8570
  * Cores:224
  * host:6.8.0-147-generic
  * node:cl-worker36
  * disk:770368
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
    * disk:770368
    * datadisk:1
    * cpu_list:0-223
  * worker 0
    * RAM:2164173156352
    * CPU:INTEL(R) XEON(R) PLATINUM 8570
    * Cores:224
    * host:6.8.0-147-generic
    * node:cl-worker36
    * disk:770368
    * datadisk:6700
    * cpu_list:0-223
  * worker 1
    * RAM:1081853997056
    * CPU:Intel(R) Xeon(R) Gold 6438Y+
    * Cores:128
    * host:6.8.0-137-generic
    * node:cl-worker37
    * disk:491198
    * datadisk:7034
    * cpu_list:0-127
  * worker 2
    * RAM:1081742733312
    * CPU:AMD EPYC 7502 32-Core Processor
    * Cores:128
    * host:6.8.0-146-generic
    * node:cl-worker29
    * disk:680634
    * datadisk:7061
    * cpu_list:0-127
  * resources_total: 49.25 CPU, 202.5 GiB RAM requested in 5 pods
    * fe: 1 x, 1.0 CPU, 10.0 GiB RAM
    * worker: 3 x, 48.0 CPU, 192.0 GiB RAM
    * sut: 1 x, 0.25 CPU, 0.5 GiB RAM
  * load_durability: relaxed
  * eval_parameters
    * code:1798660393
    * BEXHOMA_WORKERS:3
    * ddl_replication_num:3

### Ingestion
* DorisCluster-1: 50 of 50 units ok
* DorisCluster-2: 50 of 50 units ok

### SUT Container Restarts
* bexhoma-sut-doriscluster-1-1798660393-59749c97b8-6j6xv: 0
* bx-fe-doc-1-1798660393-0: 0
* bx-w-doc-1-1798660393-0: 0
* bx-w-doc-1-1798660393-1: 0
* bx-w-doc-1-1798660393-2: 0
* bexhoma-sut-doriscluster-2-1798660393-5b994c9bdf-vh8zs: 0
* bx-fe-doc-2-1798660393-0: 0
* bx-w-doc-2-1798660393-0: 0
* bx-w-doc-2-1798660393-1: 0
* bx-w-doc-2-1798660393-2: 0

### Workflow

#### Actual

* DBMS DorisCluster-1 - Experiment 1 Client 1: tpch (1 pods)
* DBMS DorisCluster-2 - Experiment 1 Client 1: tpch (1 pods)

#### Planned

* DBMS DorisCluster-1 - Experiment 1 Client 1: tpch (1 pods)
* DBMS DorisCluster-2 - Experiment 1 Client 1: tpch (1 pods)

### Loading

#### Per Run

| DBMS             |   experiment_run |   SF |   time_load |   time_preload |   time_generate |   time_ingest |   time_postload |   loading_pods |   threads | tenant_id   | type_tenants   |   num_tenants | vol_tenants   |   Throughput [SF/h] | loading_inherited   |
|:-----------------|-----------------:|-----:|------------:|---------------:|----------------:|--------------:|----------------:|---------------:|----------:|:------------|:---------------|--------------:|:--------------|--------------------:|:--------------------|
| DorisCluster-1-1 |                1 |   10 |       70.00 |           5.00 |           19.00 |         37.00 |            9.00 |              8 |         0 |             | None           |             0 | False         |              514.29 | False               |
| DorisCluster-2-1 |                1 |   10 |       76.00 |           5.00 |           20.00 |         46.00 |            5.00 |              8 |         0 |             | None           |             0 | False         |              473.68 | False               |

### Benchmarking

#### Phase Factors

| phase              | configuration   |
|:-------------------|:----------------|
| doriscluster-1-1-1 | DorisCluster-1  |
| doriscluster-2-1-1 | DorisCluster-2  |

One row per phase, with only the setup that differs between phases; everything else is the same for all phases. Columns are named as in the connection parameters: `pods` is the number of benchmarker pods of the phase, `host_requests_*`/`host_limits_*` are the SUT's resources, `arg_*` its DBMS arguments.

#### Per Connection

| connection             | phase              | job                  |   experiment_run |   client |   benchmark_run |   child |    SF |   num_of_queries |   num_of_executions |   time [s] |   Geo Times [s] |   Power@Size [~Q/h] |   Throughput@Size |   tenant_id |
|:-----------------------|:-------------------|:---------------------|-----------------:|---------:|----------------:|--------:|------:|-----------------:|--------------------:|-----------:|----------------:|--------------------:|------------------:|------------:|
| doriscluster-1-1-1-1-1 | doriscluster-1-1-1 | doriscluster-1-1-1-1 |                1 |        1 |               1 |       1 | 10.00 |               22 |                  22 |         19 |            0.58 |            65903.94 |          41684.21 |          -1 |
| doriscluster-2-1-1-1-1 | doriscluster-2-1-1 | doriscluster-2-1-1-1 |                1 |        1 |               1 |       1 | 10.00 |               22 |                  22 |         20 |            0.64 |            59201.82 |          39600.00 |          -1 |

#### Per Phase

| DBMS               | phase              |   experiment_run |   client |   benchmark_run |   pod_count |    SF |   num_of_queries |   num_of_executions |   time [s] |   Geo Times [s] |   Power@Size [~Q/h] |   Throughput@Size |   tenant_id |
|:-------------------|:-------------------|-----------------:|---------:|----------------:|------------:|------:|-----------------:|--------------------:|-----------:|----------------:|--------------------:|------------------:|------------:|
| doriscluster-1-1-1 | doriscluster-1-1-1 |                1 |        1 |               1 |           1 | 10.00 |               22 |                  22 |         19 |            0.58 |            65903.94 |          41684.21 |          -1 |
| doriscluster-2-1-1 | doriscluster-2-1-1 |                1 |        1 |               1 |           1 | 10.00 |               22 |                  22 |         20 |            0.64 |            59201.82 |          39600.00 |          -1 |

#### Query Completion per Phase

| phase              |   pods | Pricing Summary Report (TPC-H Q1)   | Minimum Cost Supplier Query (TPC-H Q2)   | Shipping Priority (TPC-H Q3)   | Order Priority Checking Query (TPC-H Q4)   | Local Supplier Volume (TPC-H Q5)   | Forecasting Revenue Change (TPC-H Q6)   | Volume Shipping Query (TPC-H Q7)   | National Market Share (TPC-H Q8)   | Product Type Profit Measure (TPC-H Q9)   | Returned Item Reporting Query (TPC-H Q10)   | Important Stock Identification (TPC-H Q11)   | Shipping Modes and Order Priority (TPC-H Q12)   | Customer Distribution (TPC-H Q13)   | Promotion Effect Query (TPC-H Q14)   | Top Supplier Query (TPC-H Q15)   | Parts/Supplier Relationship (TPC-H Q16)   | Small-Quantity-Order Revenue (TPC-H Q17)   | Large Volume Customer (TPC-H Q18)   | Discounted Revenue (TPC-H Q19)   | Potential Part Promotion (TPC-H Q20)   | Suppliers Who Kept Orders Waiting Query (TPC-H Q21)   | Global Sales Opportunity Query (TPC-H Q22)   | complete   |
|:-------------------|-------:|:------------------------------------|:-----------------------------------------|:-------------------------------|:-------------------------------------------|:-----------------------------------|:----------------------------------------|:-----------------------------------|:-----------------------------------|:-----------------------------------------|:--------------------------------------------|:---------------------------------------------|:------------------------------------------------|:------------------------------------|:-------------------------------------|:---------------------------------|:------------------------------------------|:-------------------------------------------|:------------------------------------|:---------------------------------|:---------------------------------------|:------------------------------------------------------|:---------------------------------------------|:-----------|
| doriscluster-1-1-1 |      1 | 1/1                                 | 1/1                                      | 1/1                            | 1/1                                        | 1/1                                | 1/1                                     | 1/1                                | 1/1                                | 1/1                                      | 1/1                                         | 1/1                                          | 1/1                                             | 1/1                                 | 1/1                                  | 1/1                              | 1/1                                       | 1/1                                        | 1/1                                 | 1/1                              | 1/1                                    | 1/1                                                   | 1/1                                          | yes        |
| doriscluster-2-1-1 |      1 | 1/1                                 | 1/1                                      | 1/1                            | 1/1                                        | 1/1                                | 1/1                                     | 1/1                                | 1/1                                | 1/1                                      | 1/1                                         | 1/1                                          | 1/1                                             | 1/1                                 | 1/1                                  | 1/1                              | 1/1                                       | 1/1                                        | 1/1                                 | 1/1                              | 1/1                                    | 1/1                                                   | 1/1                                          | yes        |

Pods that completed each query, out of the pods the phase ran (`completed/pods`). Counted per phase, so a failure in one phase does not change another phase's row. `complete` = every pod completed every active query.

### Latency of Timer Execution [ms]
| Queries                                             |   doriscluster-1-1-1-1-1 |   doriscluster-2-1-1-1-1 |
|:----------------------------------------------------|-------------------------:|-------------------------:|
| Pricing Summary Report (TPC-H Q1)                   |                  1349.75 |                  1421.43 |
| Minimum Cost Supplier Query (TPC-H Q2)              |                   616.17 |                   598.09 |
| Shipping Priority (TPC-H Q3)                        |                   362.39 |                   411.73 |
| Order Priority Checking Query (TPC-H Q4)            |                   587.51 |                   678.60 |
| Local Supplier Volume (TPC-H Q5)                    |                   765.99 |                   817.35 |
| Forecasting Revenue Change (TPC-H Q6)               |                   111.12 |                   205.35 |
| Volume Shipping Query (TPC-H Q7)                    |                   928.15 |                  1028.19 |
| National Market Share (TPC-H Q8)                    |                  1144.89 |                  1347.14 |
| Product Type Profit Measure (TPC-H Q9)              |                   927.27 |                   838.58 |
| Returned Item Reporting Query (TPC-H Q10)           |                   409.79 |                   471.26 |
| Important Stock Identification (TPC-H Q11)          |                   341.75 |                   323.81 |
| Shipping Modes and Order Priority (TPC-H Q12)       |                   528.11 |                   612.98 |
| Customer Distribution (TPC-H Q13)                   |                   889.31 |                   949.82 |
| Promotion Effect Query (TPC-H Q14)                  |                   590.76 |                   579.41 |
| Top Supplier Query (TPC-H Q15)                      |                   498.59 |                   508.57 |
| Parts/Supplier Relationship (TPC-H Q16)             |                   540.26 |                   557.15 |
| Small-Quantity-Order Revenue (TPC-H Q17)            |                   331.31 |                   380.32 |
| Large Volume Customer (TPC-H Q18)                   |                   915.42 |                  1040.07 |
| Discounted Revenue (TPC-H Q19)                      |                   194.99 |                   245.56 |
| Potential Part Promotion (TPC-H Q20)                |                   550.59 |                   664.22 |
| Suppliers Who Kept Orders Waiting Query (TPC-H Q21) |                   994.21 |                   915.64 |
| Global Sales Opportunity Query (TPC-H Q22)          |                   331.80 |                   442.85 |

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
* TEST passed: No reconnects of the benchmarker
* TEST passed: All active queries counted in the totals
* TEST skipped: EXPLAIN captured for every active query (-se/--store-explain not used)
* TEST passed: Workflow as planned
* TEST passed: Results of all benchmarker pods
* TEST passed: Benchmarker pods without errors

Test successful!
```

</details>

### TPC-DS on the Cluster

```bash
bexhoma tpcds \
  -dbms DorisCluster \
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
  run &>$LOG_DIR/docs_tpcds_doriscluster.log
```

#### Example Result

<details>
<summary>Show <a href="https://github.com/Beuth-Erdelt/Benchmark-Experiment-Host-Manager/blob/master/logs_tests/docs_tpcds_doriscluster_summary.md" target="_blank" rel="noopener">docs_tpcds_doriscluster.log</a></summary>

```markdown
## Show Summary

### Workload
TPC-DS Queries SF=3
* Type: tpcds
* Duration: 783s 
* Code: 1798649690
* This includes the reading queries of TPC-DS.
* This experiment compares run time and resource consumption of TPC-DS queries in different DBMS.
  * TPC-DS (SF=3) data is loaded and benchmark is executed.
  * Query ordering is Q1 - Q99.
  * All instances use the same query parameters.
  * Timeout per query is 1800.
  * Data transfer volume per query is also measured.
  * Load durability is relaxed (-xld; restored after the load).
  * Experiment uses bexhoma version 0.15.0.
  * System metrics are monitored by a cluster-wide installation for the SUT.
  * Application metrics are monitored by sidecar containers.
  * Experiment is limited to DBMS ['DorisCluster'].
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
  * Maximum DBMS per experiment is 1.
  * Experiment is stopped and removed from the cluster at the first failed test (-ff).
  * Loading of a configuration is aborted when its SUT and loading pods stay idle (below 0.05 CPUs) for 15 minutes.
  * Distributed DBMS uses 3 worker nodes, 0 replicas and 0 shards per node.
  * SUT requests 16 CPU and 64Gi RAM. CPU limit is 16. RAM limit is 64Gi.

### Connections
* doriscluster-1-1-1-1-1 uses docker image apache/doris:fe-4.1.5
  * RAM:2164173156352
  * CPU:INTEL(R) XEON(R) PLATINUM 8570
  * Cores:224
  * host:6.8.0-147-generic
  * node:cl-worker36
  * disk:761868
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
    * disk:762075
    * datadisk:1
    * volume_size:9.8G
    * volume_used:988K
    * cpu_list:0-223
  * worker 0
    * RAM:2164173156352
    * CPU:INTEL(R) XEON(R) PLATINUM 8570
    * Cores:224
    * host:6.8.0-147-generic
    * node:cl-worker36
    * disk:762066
    * datadisk:1025
    * volume_size:49G
    * volume_used:1.1G
    * cpu_list:0-223
  * worker 1
    * RAM:1081742733312
    * CPU:AMD EPYC 7502 32-Core Processor
    * Cores:128
    * host:6.8.0-146-generic
    * node:cl-worker29
    * disk:673583
    * datadisk:1025
    * volume_size:49G
    * volume_used:1.1G
    * cpu_list:0-127
  * worker 2
    * RAM:1081853997056
    * CPU:Intel(R) Xeon(R) Gold 6438Y+
    * Cores:128
    * host:6.8.0-137-generic
    * node:cl-worker37
    * disk:484086
    * datadisk:1026
    * volume_size:49G
    * volume_used:1.1G
    * cpu_list:0-127
  * resources_total: 49.25 CPU, 202.5 GiB RAM requested in 5 pods
    * fe: 1 x, 1.0 CPU, 10.0 GiB RAM
    * worker: 3 x, 48.0 CPU, 192.0 GiB RAM
    * sut: 1 x, 0.25 CPU, 0.5 GiB RAM
  * load_durability: relaxed
  * eval_parameters
    * code:1798649690
    * BEXHOMA_WORKERS:3

### Ingestion
* DorisCluster-1: 39 of 39 units ok

### SUT Container Restarts
* bexhoma-sut-doriscluster-1-1798649690-7547bbf5bf-4smph: 0
* bx-fe-doc-nvme-tpcds-3-0: 0
* bx-w-doc-nvme-tpcds-3-0: 0
* bx-w-doc-nvme-tpcds-3-1: 0
* bx-w-doc-nvme-tpcds-3-2: 0

### Workflow

#### Actual

* DBMS DorisCluster-1 - Experiment 1 Client 1: tpcds (1 pods)

#### Planned

* DBMS DorisCluster-1 - Experiment 1 Client 1: tpcds (1 pods)

### Loading

#### Per Run

| DBMS             |   experiment_run |   SF |   time_load |   time_preload |   time_generate |   time_ingest |   time_postload |   loading_pods |   threads | tenant_id   | type_tenants   |   num_tenants | vol_tenants   |   Throughput [SF/h] | loading_inherited   |
|:-----------------|-----------------:|-----:|------------:|---------------:|----------------:|--------------:|----------------:|---------------:|----------:|:------------|:---------------|--------------:|:--------------|--------------------:|:--------------------|
| DorisCluster-1-1 |                1 |    3 |      107.00 |          15.00 |            1.00 |         80.00 |           11.00 |              8 |         0 |             | None           |             0 | False         |              100.93 | False               |

### Benchmarking

#### Phase Factors

| phase              | configuration   |
|:-------------------|:----------------|
| doriscluster-1-1-1 | DorisCluster-1  |

One row per phase, with only the setup that differs between phases; everything else is the same for all phases. Columns are named as in the connection parameters: `pods` is the number of benchmarker pods of the phase, `host_requests_*`/`host_limits_*` are the SUT's resources, `arg_*` its DBMS arguments.

#### Per Connection

| connection             | phase              | job                  |   experiment_run |   client |   benchmark_run |   child |   SF |   num_of_queries |   num_of_executions |   time [s] |   Geo Times [s] |   Power@Size [~Q/h] |   Throughput@Size |   tenant_id |
|:-----------------------|:-------------------|:---------------------|-----------------:|---------:|----------------:|--------:|-----:|-----------------:|--------------------:|-----------:|----------------:|--------------------:|------------------:|------------:|
| doriscluster-1-1-1-1-1 | doriscluster-1-1-1 | doriscluster-1-1-1-1 |                1 |        1 |               1 |       1 | 3.00 |               99 |                  99 |         91 |            0.52 |            21223.50 |          11749.45 |          -1 |

#### Per Phase

| DBMS               | phase              |   experiment_run |   client |   benchmark_run |   pod_count |   SF |   num_of_queries |   num_of_executions |   time [s] |   Geo Times [s] |   Power@Size [~Q/h] |   Throughput@Size |   tenant_id |
|:-------------------|:-------------------|-----------------:|---------:|----------------:|------------:|-----:|-----------------:|--------------------:|-----------:|----------------:|--------------------:|------------------:|------------:|
| doriscluster-1-1-1 | doriscluster-1-1-1 |                1 |        1 |               1 |           1 | 3.00 |               99 |                  99 |         91 |            0.52 |            21223.50 |          11749.45 |          -1 |

#### Query Completion per Phase

| phase              |   pods | TPC-DS Q1   | TPC-DS Q2   | TPC-DS Q3   | TPC-DS Q4   | TPC-DS Q5   | TPC-DS Q6   | TPC-DS Q7   | TPC-DS Q8   | TPC-DS Q9   | TPC-DS Q10   | TPC-DS Q11   | TPC-DS Q12   | TPC-DS Q13   | TPC-DS Q14a+b   | TPC-DS Q15   | TPC-DS Q16   | TPC-DS Q17   | TPC-DS Q18   | TPC-DS Q19   | TPC-DS Q20   | TPC-DS Q21   | TPC-DS Q22   | TPC-DS Q23a+b   | TPC-DS Q24a+b   | TPC-DS Q25   | TPC-DS Q26   | TPC-DS Q27   | TPC-DS Q28   | TPC-DS Q29   | TPC-DS Q30   | TPC-DS Q31   | TPC-DS Q32   | TPC-DS Q33   | TPC-DS Q34   | TPC-DS Q35   | TPC-DS Q36   | TPC-DS Q37   | TPC-DS Q38   | TPC-DS Q39a+b   | TPC-DS Q40   | TPC-DS Q41   | TPC-DS Q42   | TPC-DS Q43   | TPC-DS Q44   | TPC-DS Q45   | TPC-DS Q46   | TPC-DS Q47   | TPC-DS Q48   | TPC-DS Q49   | TPC-DS Q50   | TPC-DS Q51   | TPC-DS Q52   | TPC-DS Q53   | TPC-DS Q54   | TPC-DS Q55   | TPC-DS Q56   | TPC-DS Q57   | TPC-DS Q58   | TPC-DS Q59   | TPC-DS Q60   | TPC-DS Q61   | TPC-DS Q62   | TPC-DS Q63   | TPC-DS Q64   | TPC-DS Q65   | TPC-DS Q66   | TPC-DS Q67   | TPC-DS Q68   | TPC-DS Q69   | TPC-DS Q70   | TPC-DS Q71   | TPC-DS Q72   | TPC-DS Q73   | TPC-DS Q74   | TPC-DS Q75   | TPC-DS Q76   | TPC-DS Q77   | TPC-DS Q78   | TPC-DS Q79   | TPC-DS Q80   | TPC-DS Q81   | TPC-DS Q82   | TPC-DS Q83   | TPC-DS Q84   | TPC-DS Q85   | TPC-DS Q86   | TPC-DS Q87   | TPC-DS Q88   | TPC-DS Q89   | TPC-DS Q90   | TPC-DS Q91   | TPC-DS Q92   | TPC-DS Q93   | TPC-DS Q94   | TPC-DS Q95   | TPC-DS Q96   | TPC-DS Q97   | TPC-DS Q98   | TPC-DS Q99   | complete   |
|:-------------------|-------:|:------------|:------------|:------------|:------------|:------------|:------------|:------------|:------------|:------------|:-------------|:-------------|:-------------|:-------------|:----------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:----------------|:----------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:----------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-----------|
| doriscluster-1-1-1 |      1 | 1/1         | 1/1         | 1/1         | 1/1         | 1/1         | 1/1         | 1/1         | 1/1         | 1/1         | 1/1          | 1/1          | 1/1          | 1/1          | 1/1             | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1             | 1/1             | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1             | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | yes        |

Pods that completed each query, out of the pods the phase ran (`completed/pods`). Counted per phase, so a failure in one phase does not change another phase's row. `complete` = every pod completed every active query.

### Latency of Timer Execution [ms]
| Queries       |   doriscluster-1-1-1-1-1 |
|:--------------|-------------------------:|
| TPC-DS Q1     |                   589.51 |
| TPC-DS Q2     |                   461.15 |
| TPC-DS Q3     |                   297.90 |
| TPC-DS Q4     |                  4629.58 |
| TPC-DS Q5     |                  1693.69 |
| TPC-DS Q6     |                   450.66 |
| TPC-DS Q7     |                   381.86 |
| TPC-DS Q8     |                   814.88 |
| TPC-DS Q9     |                   302.22 |
| TPC-DS Q10    |                   607.59 |
| TPC-DS Q11    |                  3254.10 |
| TPC-DS Q12    |                   376.19 |
| TPC-DS Q13    |                   295.24 |
| TPC-DS Q14a+b |                  3828.87 |
| TPC-DS Q15    |                   168.04 |
| TPC-DS Q16    |                   168.74 |
| TPC-DS Q17    |                   532.33 |
| TPC-DS Q18    |                  1182.15 |
| TPC-DS Q19    |                   257.24 |
| TPC-DS Q20    |                   388.56 |
| TPC-DS Q21    |                   206.38 |
| TPC-DS Q22    |                   690.77 |
| TPC-DS Q23a+b |                  2360.70 |
| TPC-DS Q24a+b |                  1933.84 |
| TPC-DS Q25    |                   671.18 |
| TPC-DS Q26    |                   322.65 |
| TPC-DS Q27    |                   383.57 |
| TPC-DS Q28    |                   934.56 |
| TPC-DS Q29    |                   712.54 |
| TPC-DS Q30    |                   733.83 |
| TPC-DS Q31    |                  2087.14 |
| TPC-DS Q32    |                   113.60 |
| TPC-DS Q33    |                   622.68 |
| TPC-DS Q34    |                   122.80 |
| TPC-DS Q35    |                  1199.36 |
| TPC-DS Q36    |                   325.47 |
| TPC-DS Q37    |                   164.01 |
| TPC-DS Q38    |                  2153.59 |
| TPC-DS Q39a+b |                  1034.91 |
| TPC-DS Q40    |                   589.36 |
| TPC-DS Q41    |                   232.21 |
| TPC-DS Q42    |                   189.33 |
| TPC-DS Q43    |                   495.00 |
| TPC-DS Q44    |                   340.05 |
| TPC-DS Q45    |                   799.28 |
| TPC-DS Q46    |                   425.27 |
| TPC-DS Q47    |                  1829.72 |
| TPC-DS Q48    |                   337.47 |
| TPC-DS Q49    |                   181.01 |
| TPC-DS Q50    |                   427.08 |
| TPC-DS Q51    |                   316.18 |
| TPC-DS Q52    |                   184.20 |
| TPC-DS Q53    |                   355.72 |
| TPC-DS Q54    |                   510.88 |
| TPC-DS Q55    |                   178.76 |
| TPC-DS Q56    |                   545.40 |
| TPC-DS Q57    |                  1584.37 |
| TPC-DS Q58    |                   619.39 |
| TPC-DS Q59    |                   580.37 |
| TPC-DS Q60    |                   650.97 |
| TPC-DS Q61    |                   257.10 |
| TPC-DS Q62    |                   255.33 |
| TPC-DS Q63    |                   435.30 |
| TPC-DS Q64    |                  1949.45 |
| TPC-DS Q65    |                   301.01 |
| TPC-DS Q66    |                   901.86 |
| TPC-DS Q67    |                  1584.39 |
| TPC-DS Q68    |                   181.29 |
| TPC-DS Q69    |                   648.00 |
| TPC-DS Q70    |                   605.89 |
| TPC-DS Q71    |                   410.03 |
| TPC-DS Q72    |                  2544.06 |
| TPC-DS Q73    |                   114.07 |
| TPC-DS Q74    |                  3161.50 |
| TPC-DS Q75    |                  1489.21 |
| TPC-DS Q76    |                   357.65 |
| TPC-DS Q77    |                   969.72 |
| TPC-DS Q78    |                   354.94 |
| TPC-DS Q79    |                   426.97 |
| TPC-DS Q80    |                  1415.47 |
| TPC-DS Q81    |                   876.02 |
| TPC-DS Q82    |                   178.12 |
| TPC-DS Q83    |                   607.50 |
| TPC-DS Q84    |                   166.41 |
| TPC-DS Q85    |                   710.95 |
| TPC-DS Q86    |                   332.22 |
| TPC-DS Q87    |                  2337.95 |
| TPC-DS Q88    |                   385.45 |
| TPC-DS Q89    |                   257.60 |
| TPC-DS Q90    |                   166.47 |
| TPC-DS Q91    |                   426.57 |
| TPC-DS Q92    |                   111.33 |
| TPC-DS Q93    |                   393.55 |
| TPC-DS Q94    |                   339.28 |
| TPC-DS Q95    |                   686.50 |
| TPC-DS Q96    |                   155.65 |
| TPC-DS Q97    |                   150.64 |
| TPC-DS Q98    |                   396.82 |
| TPC-DS Q99    |                   290.62 |

### Errors (failed queries)

No errors

### Warnings (result mismatch)

No warnings

### Monitoring

### Loading phase: component fe

| DBMS                 |   CPU [CPUs] |   Max CPU |   Max RAM [Gb] |   Max RAM Cached [Gb] |
|:---------------------|-------------:|----------:|---------------:|----------------------:|
| doriscluster-1-1-1-1 |        94.20 |      1.26 |           3.12 |                  3.12 |

### Loading phase: component worker

| DBMS                 |   CPU [CPUs] |   Max CPU |   Max RAM [Gb] |   Max RAM Cached [Gb] |
|:---------------------|-------------:|----------:|---------------:|----------------------:|
| doriscluster-1-1-1-1 |       675.40 |      5.45 |           8.56 |                 12.06 |

### Benchmarking phase: component fe

| DBMS                 |   CPU [CPUs] |   Max CPU |   Max RAM [Gb] |   Max RAM Cached [Gb] |
|:---------------------|-------------:|----------:|---------------:|----------------------:|
| doriscluster-1-1-1-1 |        29.76 |      0.48 |           3.25 |                  3.26 |

### Benchmarking phase: component worker

| DBMS                 |   CPU [CPUs] |   Max CPU |   Max RAM [Gb] |   Max RAM Cached [Gb] |
|:---------------------|-------------:|----------:|---------------:|----------------------:|
| doriscluster-1-1-1-1 |      2293.75 |     29.86 |          11.85 |                 16.12 |

### Application Metrics

#### Loading phase: component worker

| DBMS                 |   Queries [queries/s] |   Failed Queries [count] |   Query Latency, 99th Percentile [ms] |   Rows Read [rows/s] |   Data Read [MiB/s] |
|:---------------------|----------------------:|-------------------------:|--------------------------------------:|---------------------:|--------------------:|
| doriscluster-1-1-1-1 |                  0.08 |                     0.00 |                                 12.00 |           2918693.31 |               10.62 |

#### Benchmarking phase: component worker

| DBMS                 |   Queries [queries/s] |   Failed Queries [count] |   Query Latency, 99th Percentile [ms] |   Rows Read [rows/s] |   Data Read [MiB/s] |
|:---------------------|----------------------:|-------------------------:|--------------------------------------:|---------------------:|--------------------:|
| doriscluster-1-1-1-1 |                  0.26 |                     0.00 |                               4616.00 |           7429932.27 |               74.54 |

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
* TEST passed: No reconnects of the benchmarker
* TEST passed: All active queries counted in the totals
* TEST skipped: EXPLAIN captured for every active query (-se/--store-explain not used)
* TEST passed: Workflow as planned
* TEST passed: Results of all benchmarker pods
* TEST passed: Benchmarker pods without errors

Test successful!
```

</details>

### SSB on the Cluster

```bash
bexhoma ssb \
  -dbms DorisCluster \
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
  run &>$LOG_DIR/docs_ssb_doriscluster.log
```

#### Example Result

<details>
<summary>Show <a href="https://github.com/Beuth-Erdelt/Benchmark-Experiment-Host-Manager/blob/master/logs_tests/docs_ssb_doriscluster_summary.md" target="_blank" rel="noopener">docs_ssb_doriscluster.log</a></summary>

```markdown
## Show Summary

### Workload
SSB Queries SF=10
* Type: ssb
* Duration: 615s 
* Code: 1798650577
* This includes the 13 queries of the Star Schema Benchmark (O'Neil et al., revision 3, 2009) with the constants of the specification (Q2.3: brand 'MFGR#2239', as used by ClickHouse and Doris; the specification's text and SQL disagree there).
* This experiment compares run time and resource consumption of SSB queries in different DBMS.
  * Schema is the star schema (-xsv normal).
  * SSB (SF=10) data is loaded and benchmark is executed.
  * Queries use the constants of the specification (-xqv spec).
  * Query ordering is Q1.1 - Q4.3.
  * Timeout per query is 1800.
  * Data transfer volume per query is also measured.
  * Load durability is relaxed (-xld; restored after the load).
  * Experiment uses bexhoma version 0.15.0.
  * System metrics are monitored by a cluster-wide installation for the SUT.
  * Application metrics are monitored by sidecar containers.
  * Experiment is limited to DBMS ['DorisCluster'].
  * Import is handled by 8 processes (pods).
  * Loading is fixed to cl-worker38.
  * Benchmarking is fixed to cl-worker38.
  * SUT is fixed to cl-worker36.
  * Workers are fixed to cl-worker36, cl-worker37, cl-worker29.
  * Loading is tested with [1] threads, split into [8] pods.
  * Benchmarking is tested with [1] threads, split into [1] pods.
  * Benchmarking is run as [1] times the number of benchmarking pods.
  * Experiment is run once.
  * Maximum DBMS per experiment is 1.
  * Experiment is stopped and removed from the cluster at the first failed test (-ff).
  * Loading of a configuration is aborted when its SUT and loading pods stay idle (below 0.05 CPUs) for 15 minutes.
  * Distributed DBMS uses 3 worker nodes, 0 replicas and 0 shards per node.
  * SUT requests 16 CPU and 64Gi RAM. CPU limit is 16. RAM limit is 64Gi.

### Connections
* doriscluster-1-1-1-1-1 uses docker image apache/doris:fe-4.1.5
  * RAM:2164173156352
  * CPU:INTEL(R) XEON(R) PLATINUM 8570
  * Cores:224
  * host:6.8.0-147-generic
  * node:cl-worker36
  * disk:774915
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
    * disk:775373
    * datadisk:1
    * cpu_list:0-223
  * worker 0
    * RAM:2164173156352
    * CPU:INTEL(R) XEON(R) PLATINUM 8570
    * Cores:224
    * host:6.8.0-147-generic
    * node:cl-worker36
    * disk:775525
    * datadisk:2559
    * cpu_list:0-223
  * worker 1
    * RAM:1081853997056
    * CPU:Intel(R) Xeon(R) Gold 6438Y+
    * Cores:128
    * host:6.8.0-137-generic
    * node:cl-worker37
    * disk:486987
    * datadisk:2908
    * cpu_list:0-127
  * worker 2
    * RAM:1081742733312
    * CPU:AMD EPYC 7502 32-Core Processor
    * Cores:128
    * host:6.8.0-146-generic
    * node:cl-worker29
    * disk:676130
    * datadisk:2559
    * cpu_list:0-127
  * resources_total: 49.25 CPU, 202.5 GiB RAM requested in 5 pods
    * fe: 1 x, 1.0 CPU, 10.0 GiB RAM
    * worker: 3 x, 48.0 CPU, 192.0 GiB RAM
    * sut: 1 x, 0.25 CPU, 0.5 GiB RAM
  * load_durability: relaxed
  * eval_parameters
    * code:1798650577
    * BEXHOMA_WORKERS:3

### Ingestion
* DorisCluster-1: 12 of 12 units ok

### SUT Container Restarts
* bexhoma-sut-doriscluster-1-1798650577-65f79d556-ng46l: 0
* bx-fe-doc-1-1798650577-0: 0
* bx-w-doc-1-1798650577-0: 0
* bx-w-doc-1-1798650577-1: 0
* bx-w-doc-1-1798650577-2: 0

### Workflow

#### Actual

* DBMS DorisCluster-1 - Experiment 1 Client 1: ssb (1 pods)

#### Planned

* DBMS DorisCluster-1 - Experiment 1 Client 1: ssb (1 pods)

### Loading

#### Per Run

| DBMS             |   experiment_run |   SF |   time_load |   time_preload |   time_generate |   time_ingest |   time_postload |   loading_pods |   threads | tenant_id   | type_tenants   |   num_tenants | vol_tenants   |   Throughput [SF/h] | loading_inherited   |
|:-----------------|-----------------:|-----:|------------:|---------------:|----------------:|--------------:|----------------:|---------------:|----------:|:------------|:---------------|--------------:|:--------------|--------------------:|:--------------------|
| DorisCluster-1-1 |                1 |   10 |      111.00 |           7.00 |           22.00 |         33.00 |           49.00 |              8 |         0 |             | None           |             0 | False         |              324.32 | False               |

### Benchmarking

#### Phase Factors

| phase              | configuration   |
|:-------------------|:----------------|
| doriscluster-1-1-1 | DorisCluster-1  |

One row per phase, with only the setup that differs between phases; everything else is the same for all phases. Columns are named as in the connection parameters: `pods` is the number of benchmarker pods of the phase, `host_requests_*`/`host_limits_*` are the SUT's resources, `arg_*` its DBMS arguments.

#### Per Connection

| connection             | phase              | job                  |   experiment_run |   client |   benchmark_run |   child |    SF |   num_of_queries |   num_of_executions |   time [s] |   Geo Times [s] |   Power@Size [~Q/h] |   Throughput@Size |   tenant_id |
|:-----------------------|:-------------------|:---------------------|-----------------:|---------:|----------------:|--------:|------:|-----------------:|--------------------:|-----------:|----------------:|--------------------:|------------------:|------------:|
| doriscluster-1-1-1-1-1 | doriscluster-1-1-1 | doriscluster-1-1-1-1 |                1 |        1 |               1 |       1 | 10.00 |               13 |                  13 |          7 |            0.30 |           120631.81 |          66857.14 |          -1 |

#### Per Phase

| DBMS               | phase              |   experiment_run |   client |   benchmark_run |   pod_count |    SF |   num_of_queries |   num_of_executions |   time [s] |   Geo Times [s] |   Power@Size [~Q/h] |   Throughput@Size |   tenant_id |
|:-------------------|:-------------------|-----------------:|---------:|----------------:|------------:|------:|-----------------:|--------------------:|-----------:|----------------:|--------------------:|------------------:|------------:|
| doriscluster-1-1-1 | doriscluster-1-1-1 |                1 |        1 |               1 |           1 | 10.00 |               13 |                  13 |          7 |            0.30 |           120631.81 |          66857.14 |          -1 |

#### Query Completion per Phase

| phase              |   pods | Q1.1: Revenue increase from eliminating discounts in a year (SSB Q1.1)   | Q1.2: Revenue increase from eliminating discounts in a month (SSB Q1.2)   | Q1.3: Revenue increase from eliminating discounts in a week (SSB Q1.3)   | Q2.1: Revenue by year and brand for a product category and supplier region (SSB Q2.1)   | Q2.2: Revenue by year and brand for a brand range and supplier region (SSB Q2.2)   | Q2.3: Revenue by year for one brand and supplier region (SSB Q2.3)   | Q3.1: Revenue by customer and supplier nation and year within a region (SSB Q3.1)   | Q3.2: Revenue by customer and supplier city and year within a nation (SSB Q3.2)   | Q3.3: Revenue by customer and supplier city and year for two cities (SSB Q3.3)   | Q3.4: Revenue by customer and supplier city for two cities in one month (SSB Q3.4)   | Q4.1: Profit by year and customer nation for a region and two manufacturers (SSB Q4.1)   | Q4.2: Profit by year, supplier nation and category for two years (SSB Q4.2)   | Q4.3: Profit by year, supplier city and brand for a nation and category (SSB Q4.3)   | complete   |
|:-------------------|-------:|:-------------------------------------------------------------------------|:--------------------------------------------------------------------------|:-------------------------------------------------------------------------|:----------------------------------------------------------------------------------------|:-----------------------------------------------------------------------------------|:---------------------------------------------------------------------|:------------------------------------------------------------------------------------|:----------------------------------------------------------------------------------|:---------------------------------------------------------------------------------|:-------------------------------------------------------------------------------------|:-----------------------------------------------------------------------------------------|:------------------------------------------------------------------------------|:-------------------------------------------------------------------------------------|:-----------|
| doriscluster-1-1-1 |      1 | 1/1                                                                      | 1/1                                                                       | 1/1                                                                      | 1/1                                                                                     | 1/1                                                                                | 1/1                                                                  | 1/1                                                                                 | 1/1                                                                               | 1/1                                                                              | 1/1                                                                                  | 1/1                                                                                      | 1/1                                                                           | 1/1                                                                                  | yes        |

Pods that completed each query, out of the pods the phase ran (`completed/pods`). Counted per phase, so a failure in one phase does not change another phase's row. `complete` = every pod completed every active query.

### Latency of Timer Execution [ms]
| Queries                                                                                |   doriscluster-1-1-1-1-1 |
|:---------------------------------------------------------------------------------------|-------------------------:|
| Q1.1: Revenue increase from eliminating discounts in a year (SSB Q1.1)                 |                   234.69 |
| Q1.2: Revenue increase from eliminating discounts in a month (SSB Q1.2)                |                    83.44 |
| Q1.3: Revenue increase from eliminating discounts in a week (SSB Q1.3)                 |                    70.16 |
| Q2.1: Revenue by year and brand for a product category and supplier region (SSB Q2.1)  |                   509.80 |
| Q2.2: Revenue by year and brand for a brand range and supplier region (SSB Q2.2)       |                   357.45 |
| Q2.3: Revenue by year for one brand and supplier region (SSB Q2.3)                     |                   285.54 |
| Q3.1: Revenue by customer and supplier nation and year within a region (SSB Q3.1)      |                   325.85 |
| Q3.2: Revenue by customer and supplier city and year within a nation (SSB Q3.2)        |                   358.61 |
| Q3.3: Revenue by customer and supplier city and year for two cities (SSB Q3.3)         |                   292.78 |
| Q3.4: Revenue by customer and supplier city for two cities in one month (SSB Q3.4)     |                   198.98 |
| Q4.1: Profit by year and customer nation for a region and two manufacturers (SSB Q4.1) |                   993.10 |
| Q4.2: Profit by year, supplier nation and category for two years (SSB Q4.2)            |                   688.31 |
| Q4.3: Profit by year, supplier city and brand for a nation and category (SSB Q4.3)     |                   447.64 |

### Errors (failed queries)

No errors

### Warnings (result mismatch)

No warnings

### Monitoring

### Loading phase: component fe

| DBMS                 |   CPU [CPUs] |   Max CPU |   Max RAM [Gb] |   Max RAM Cached [Gb] |
|:---------------------|-------------:|----------:|---------------:|----------------------:|
| doriscluster-1-1-1-1 |        43.97 |      0.45 |           1.42 |                  1.42 |

### Loading phase: component worker

| DBMS                 |   CPU [CPUs] |   Max CPU |   Max RAM [Gb] |   Max RAM Cached [Gb] |
|:---------------------|-------------:|----------:|---------------:|----------------------:|
| doriscluster-1-1-1-1 |       795.27 |     16.59 |          12.39 |                 18.43 |

### Benchmarking phase: component fe

| DBMS                 | CPU [CPUs]   |   Max CPU |   Max RAM [Gb] |   Max RAM Cached [Gb] |
|:---------------------|:-------------|----------:|---------------:|----------------------:|
| doriscluster-1-1-1-1 | n/a          |      0.15 |           1.43 |                  1.43 |

### Benchmarking phase: component worker

| DBMS                 | CPU [CPUs]   |   Max CPU |   Max RAM [Gb] |   Max RAM Cached [Gb] |
|:---------------------|:-------------|----------:|---------------:|----------------------:|
| doriscluster-1-1-1-1 | n/a          |      0.99 |           6.17 |                 13.89 |

### Application Metrics

#### Loading phase: component worker

| DBMS                 |   Queries [queries/s] |   Failed Queries [count] |   Query Latency, 99th Percentile [ms] |   Rows Read [rows/s] |   Data Read [MiB/s] |
|:---------------------|----------------------:|-------------------------:|--------------------------------------:|---------------------:|--------------------:|
| doriscluster-1-1-1-1 |                  0.09 |                     0.00 |                                 13.00 |           1172186.93 |                4.00 |

#### Benchmarking phase: component worker

| DBMS                 |   Queries [queries/s] |   Failed Queries [count] |   Query Latency, 99th Percentile [ms] |   Rows Read [rows/s] |   Data Read [MiB/s] |
|:---------------------|----------------------:|-------------------------:|--------------------------------------:|---------------------:|--------------------:|
| doriscluster-1-1-1-1 |                  0.01 |                     0.00 |                                166.00 |           1109310.00 |                3.79 |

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
* TEST passed: No reconnects of the benchmarker
* TEST passed: All active queries counted in the totals
* TEST skipped: EXPLAIN captured for every active query (-se/--store-explain not used)
* TEST passed: Workflow as planned
* TEST passed: Results of all benchmarker pods
* TEST passed: Benchmarker pods without errors

Test successful!
```

</details>

### ClickBench on the Cluster

```bash
bexhoma clickbench \
  -dbms DorisCluster \
  -xqr 1 \
  -nlp 4 \
  -nw 3 \
  -xbatch 10000000 \
  -xdt \
  -ms $BEXHOMA_MS \
  -t 1800 \
  -lc 16 \
  -lr 32Gi \
  -rc 16 \
  -rr 32Gi \
  -rss 100Gi \
  -rnn $BEXHOMA_NODE_SUT -rnl $BEXHOMA_NODE_LOAD -rnb $BEXHOMA_NODE_BENCHMARK \
  -rnw $BEXHOMA_NODES_WORKER \
  -ks no \
  run &>$LOG_DIR/docs_clickbench_doriscluster.log
```

#### Example Result

<details>
<summary>Show <a href="https://github.com/Beuth-Erdelt/Benchmark-Experiment-Host-Manager/blob/master/logs_tests/docs_clickbench_doriscluster_summary.md" target="_blank" rel="noopener">docs_clickbench_doriscluster.log</a></summary>

```markdown
## Show Summary

### Workload
ClickBench Queries (hits (all rows))
* Type: clickbench
* Duration: 826s 
* Code: 1798651345
* This includes the 43 queries of ClickBench (https://github.com/ClickHouse/ClickBench) on the table hits, with the constants of upstream ClickBench. Each query runs three times: run 1, and the hot run = the smaller of runs 2 and 3.
* This experiment compares run time and resource consumption of the ClickBench queries in different DBMS.
  * Data is the hits table of ClickBench, downloaded by the generator (URL and SHA-256 in its log).
  * Each loading pod sends its rows in load commands of 10,000,000 rows, each committed on its own (-xbatch).
  * ClickBench data is loaded and benchmark is executed.
  * Queries use the constants of upstream ClickBench (-xqv fixed).
  * Each query runs 1 time(s) in one stream (upstream: 3), so only run 1 is reported, no hot run. No caches are dropped before run 1.
  * Timeout per query is 1800.
  * Data transfer volume per query is also measured.
  * Load durability is relaxed (-xld; restored after the load).
  * Experiment uses bexhoma version 0.15.0.
  * Experiment is limited to DBMS ['DorisCluster'].
  * Import is handled by 4 processes (pods).
  * Loading is fixed to cl-worker38.
  * Benchmarking is fixed to cl-worker38.
  * SUT is fixed to cl-worker36.
  * Workers are fixed to cl-worker36, cl-worker37, cl-worker29.
  * Database uses ephemeral storage of size 100Gi.
  * Loading is tested with [1] threads, split into [4] pods.
  * Benchmarking is tested with [1] threads, split into [1] pods.
  * Benchmarking is run as [1] times the number of benchmarking pods.
  * Experiment is run once.
  * Maximum DBMS per experiment is 1.
  * Experiment is stopped and removed from the cluster at the first failed test (-ff).
  * Loading is not checked for idleness: that needs monitoring (-m or -mc).
  * Distributed DBMS uses 3 worker nodes, 0 replicas and 0 shards per node.
  * SUT requests 16 CPU and 32Gi RAM. CPU limit is 16. RAM limit is 32Gi.

### Connections
* doriscluster-1-1-1-1-1 uses docker image apache/doris:fe-4.1.5
  * RAM:2164173156352
  * CPU:INTEL(R) XEON(R) PLATINUM 8570
  * Cores:224
  * host:6.8.0-147-generic
  * node:cl-worker36
  * disk:792640
  * cpu_list:0-223
  * requests_cpu:16
  * requests_memory:32Gi
  * limits_cpu:16
  * limits_memory:32Gi
  * fe 0
    * RAM:2164173156352
    * CPU:INTEL(R) XEON(R) PLATINUM 8570
    * Cores:224
    * host:6.8.0-147-generic
    * node:cl-worker36
    * disk:792640
    * datadisk:1
    * cpu_list:0-223
  * worker 0
    * RAM:2164173156352
    * CPU:INTEL(R) XEON(R) PLATINUM 8570
    * Cores:224
    * host:6.8.0-147-generic
    * node:cl-worker36
    * disk:792640
    * datadisk:30627
    * cpu_list:0-223
  * worker 1
    * RAM:1081742733312
    * CPU:AMD EPYC 7502 32-Core Processor
    * Cores:128
    * host:6.8.0-146-generic
    * node:cl-worker29
    * disk:702405
    * datadisk:28832
    * cpu_list:0-127
  * worker 2
    * RAM:1081853997056
    * CPU:Intel(R) Xeon(R) Gold 6438Y+
    * Cores:128
    * host:6.8.0-137-generic
    * node:cl-worker37
    * disk:513789
    * datadisk:29692
    * cpu_list:0-127
  * resources_total: 49.25 CPU, 106.5 GiB RAM requested in 5 pods
    * fe: 1 x, 1.0 CPU, 10.0 GiB RAM
    * worker: 3 x, 48.0 CPU, 96.0 GiB RAM
    * sut: 1 x, 0.25 CPU, 0.5 GiB RAM
  * load_durability: relaxed
  * eval_parameters
    * code:1798651345
    * BEXHOMA_WORKERS:3

### Ingestion
* DorisCluster-1: 4 of 4 units ok

### SUT Container Restarts
* bexhoma-sut-doriscluster-1-1798651345-667c9d458d-27z7l: 0
* bx-fe-doc-1-1798651345-0: 0
* bx-w-doc-1-1798651345-0: 0
* bx-w-doc-1-1798651345-1: 0
* bx-w-doc-1-1798651345-2: 0

### Workflow

#### Actual

* DBMS DorisCluster-1 - Experiment 1 Client 1: clickbench (1 pods)

#### Planned

* DBMS DorisCluster-1 - Experiment 1 Client 1: clickbench (1 pods)

### Loading

#### Per Run

| DBMS             |   experiment_run |   SF |   time_load |   time_preload |   time_generate |   time_ingest |   time_postload |   loading_pods |   threads | tenant_id   | type_tenants   |   num_tenants | vol_tenants   |   Throughput [SF/h] | loading_inherited   |
|:-----------------|-----------------:|-----:|------------:|---------------:|----------------:|--------------:|----------------:|---------------:|----------:|:------------|:---------------|--------------:|:--------------|--------------------:|:--------------------|
| DorisCluster-1-1 |                1 |    1 |      284.00 |           8.00 |            1.00 |        269.00 |            6.00 |              4 |         0 |             | None           |             0 | False         |               12.68 | False               |

### Benchmarking

#### Phase Factors

| phase              | configuration   |
|:-------------------|:----------------|
| doriscluster-1-1-1 | DorisCluster-1  |

One row per phase, with only the setup that differs between phases; everything else is the same for all phases. Columns are named as in the connection parameters: `pods` is the number of benchmarker pods of the phase, `host_requests_*`/`host_limits_*` are the SUT's resources, `arg_*` its DBMS arguments.

#### Per Connection

| connection             | phase              | job                  |   experiment_run |   client |   benchmark_run |   child |   SF |   num_of_queries |   num_of_executions |   time [s] |   Geo Times [s] |   Power@Size [~Q/h] |   Throughput@Size |   tenant_id |
|:-----------------------|:-------------------|:---------------------|-----------------:|---------:|----------------:|--------:|-----:|-----------------:|--------------------:|-----------:|----------------:|--------------------:|------------------:|------------:|
| doriscluster-1-1-1-1-1 | doriscluster-1-1-1 | doriscluster-1-1-1-1 |                1 |        1 |               1 |       1 | 1.00 |               43 |                  43 |         41 |            0.38 |             9458.26 |           3775.61 |          -1 |

#### Per Phase

| DBMS               | phase              |   experiment_run |   client |   benchmark_run |   pod_count |   SF |   num_of_queries |   num_of_executions |   time [s] |   Geo Times [s] |   Power@Size [~Q/h] |   Throughput@Size |   tenant_id |
|:-------------------|:-------------------|-----------------:|---------:|----------------:|------------:|-----:|-----------------:|--------------------:|-----------:|----------------:|--------------------:|------------------:|------------:|
| doriscluster-1-1-1 | doriscluster-1-1-1 |                1 |        1 |               1 |           1 | 1.00 |               43 |                  43 |         41 |            0.38 |             9458.26 |           3775.61 |          -1 |

#### Query Completion per Phase

| phase              |   pods | Q1 (ClickBench Q0)   | Q2 (ClickBench Q1)   | Q3 (ClickBench Q2)   | Q4 (ClickBench Q3)   | Q5 (ClickBench Q4)   | Q6 (ClickBench Q5)   | Q7 (ClickBench Q6)   | Q8 (ClickBench Q7)   | Q9 (ClickBench Q8)   | Q10 (ClickBench Q9)   | Q11 (ClickBench Q10)   | Q12 (ClickBench Q11)   | Q13 (ClickBench Q12)   | Q14 (ClickBench Q13)   | Q15 (ClickBench Q14)   | Q16 (ClickBench Q15)   | Q17 (ClickBench Q16)   | Q18 (ClickBench Q17)   | Q19 (ClickBench Q18)   | Q20 (ClickBench Q19)   | Q21 (ClickBench Q20)   | Q22 (ClickBench Q21)   | Q23 (ClickBench Q22)   | Q24 (ClickBench Q23)   | Q25 (ClickBench Q24)   | Q26 (ClickBench Q25)   | Q27 (ClickBench Q26)   | Q28 (ClickBench Q27)   | Q29 (ClickBench Q28)   | Q30 (ClickBench Q29)   | Q31 (ClickBench Q30)   | Q32 (ClickBench Q31)   | Q33 (ClickBench Q32)   | Q34 (ClickBench Q33)   | Q35 (ClickBench Q34)   | Q36 (ClickBench Q35)   | Q37 (ClickBench Q36)   | Q38 (ClickBench Q37)   | Q39 (ClickBench Q38)   | Q40 (ClickBench Q39)   | Q41 (ClickBench Q40)   | Q42 (ClickBench Q41)   | Q43 (ClickBench Q42)   | complete   |
|:-------------------|-------:|:---------------------|:---------------------|:---------------------|:---------------------|:---------------------|:---------------------|:---------------------|:---------------------|:---------------------|:----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------|
| doriscluster-1-1-1 |      1 | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                   | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | yes        |

Pods that completed each query, out of the pods the phase ran (`completed/pods`). Counted per phase, so a failure in one phase does not change another phase's row. `complete` = every pod completed every active query.

### ClickBench Runs [s]

| connection             |   queries run 1 |   run 1 sum [s] |   run 1 geo [s] |
|:-----------------------|----------------:|----------------:|----------------:|
| doriscluster-1-1-1-1-1 |              43 |          35.300 |           0.381 |

Run 1 = first run of each query; the queries ran fewer than three times (-xqr), so there is no hot run. No caches are dropped before run 1. Sum and geometric mean over the queries with a value; `queries` counts them.

### ClickBench Runs per Query [s]

| Queries              |   doriscluster-1-1-1-1-1 run 1 |
|:---------------------|-------------------------------:|
| Q1 (ClickBench Q0)   |                          0.128 |
| Q2 (ClickBench Q1)   |                          0.070 |
| Q3 (ClickBench Q2)   |                          0.113 |
| Q4 (ClickBench Q3)   |                          0.155 |
| Q5 (ClickBench Q4)   |                          0.241 |
| Q6 (ClickBench Q5)   |                          0.855 |
| Q7 (ClickBench Q6)   |                          0.054 |
| Q8 (ClickBench Q7)   |                          0.126 |
| Q9 (ClickBench Q8)   |                          0.460 |
| Q10 (ClickBench Q9)  |                          0.658 |
| Q11 (ClickBench Q10) |                          0.183 |
| Q12 (ClickBench Q11) |                          0.231 |
| Q13 (ClickBench Q12) |                          0.700 |
| Q14 (ClickBench Q13) |                          0.816 |
| Q15 (ClickBench Q14) |                          0.836 |
| Q16 (ClickBench Q15) |                          0.281 |
| Q17 (ClickBench Q16) |                          0.764 |
| Q18 (ClickBench Q17) |                          0.134 |
| Q19 (ClickBench Q18) |                          1.140 |
| Q20 (ClickBench Q19) |                          0.018 |
| Q21 (ClickBench Q20) |                          0.779 |
| Q22 (ClickBench Q21) |                          0.399 |
| Q23 (ClickBench Q22) |                          1.165 |
| Q24 (ClickBench Q23) |                          0.473 |
| Q25 (ClickBench Q24) |                          0.135 |
| Q26 (ClickBench Q25) |                          0.176 |
| Q27 (ClickBench Q26) |                          0.140 |
| Q28 (ClickBench Q27) |                          1.273 |
| Q29 (ClickBench Q28) |                          4.914 |
| Q30 (ClickBench Q29) |                          0.075 |
| Q31 (ClickBench Q30) |                          0.608 |
| Q32 (ClickBench Q31) |                          0.860 |
| Q33 (ClickBench Q32) |                          5.351 |
| Q34 (ClickBench Q33) |                          4.392 |
| Q35 (ClickBench Q34) |                          3.960 |
| Q36 (ClickBench Q35) |                          0.607 |
| Q37 (ClickBench Q36) |                          0.246 |
| Q38 (ClickBench Q37) |                          0.267 |
| Q39 (ClickBench Q38) |                          0.206 |
| Q40 (ClickBench Q39) |                          0.427 |
| Q41 (ClickBench Q40) |                          0.275 |
| Q42 (ClickBench Q41) |                          0.256 |
| Q43 (ClickBench Q42) |                          0.349 |

### Latency of Timer Execution [ms]
| Queries              |   doriscluster-1-1-1-1-1 |
|:---------------------|-------------------------:|
| Q1 (ClickBench Q0)   |                   128.46 |
| Q2 (ClickBench Q1)   |                    70.03 |
| Q3 (ClickBench Q2)   |                   112.51 |
| Q4 (ClickBench Q3)   |                   155.45 |
| Q5 (ClickBench Q4)   |                   240.66 |
| Q6 (ClickBench Q5)   |                   854.94 |
| Q7 (ClickBench Q6)   |                    54.06 |
| Q8 (ClickBench Q7)   |                   125.66 |
| Q9 (ClickBench Q8)   |                   459.80 |
| Q10 (ClickBench Q9)  |                   657.62 |
| Q11 (ClickBench Q10) |                   183.15 |
| Q12 (ClickBench Q11) |                   231.36 |
| Q13 (ClickBench Q12) |                   700.14 |
| Q14 (ClickBench Q13) |                   815.91 |
| Q15 (ClickBench Q14) |                   836.31 |
| Q16 (ClickBench Q15) |                   281.22 |
| Q17 (ClickBench Q16) |                   764.43 |
| Q18 (ClickBench Q17) |                   134.43 |
| Q19 (ClickBench Q18) |                  1140.29 |
| Q20 (ClickBench Q19) |                    18.36 |
| Q21 (ClickBench Q20) |                   779.44 |
| Q22 (ClickBench Q21) |                   398.55 |
| Q23 (ClickBench Q22) |                  1165.44 |
| Q24 (ClickBench Q23) |                   472.63 |
| Q25 (ClickBench Q24) |                   135.45 |
| Q26 (ClickBench Q25) |                   176.08 |
| Q27 (ClickBench Q26) |                   139.94 |
| Q28 (ClickBench Q27) |                  1273.50 |
| Q29 (ClickBench Q28) |                  4914.40 |
| Q30 (ClickBench Q29) |                    74.80 |
| Q31 (ClickBench Q30) |                   607.57 |
| Q32 (ClickBench Q31) |                   860.33 |
| Q33 (ClickBench Q32) |                  5351.17 |
| Q34 (ClickBench Q33) |                  4391.71 |
| Q35 (ClickBench Q34) |                  3960.36 |
| Q36 (ClickBench Q35) |                   606.98 |
| Q37 (ClickBench Q36) |                   245.82 |
| Q38 (ClickBench Q37) |                   267.18 |
| Q39 (ClickBench Q38) |                   206.08 |
| Q40 (ClickBench Q39) |                   427.30 |
| Q41 (ClickBench Q40) |                   275.23 |
| Q42 (ClickBench Q41) |                   255.74 |
| Q43 (ClickBench Q42) |                   349.37 |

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
* TEST passed: No reconnects of the benchmarker
* TEST passed: All active queries counted in the totals
* TEST skipped: EXPLAIN captured for every active query (-se/--store-explain not used)
* TEST passed: Workflow as planned
* TEST passed: Results of all benchmarker pods
* TEST passed: Benchmarker pods without errors

Test successful!
```

</details>

### Deployment of the Cluster

* [deploymenttemplate-DorisCluster.yml](https://github.com/Beuth-Erdelt/Benchmark-Experiment-Host-Manager/blob/master/k8s/deploymenttemplate-DorisCluster.yml), images `apache/doris:fe-4.1.5` and `apache/doris:be-4.1.5`, no privileges and no operator.
* Frontend: a StatefulSet of one pod with a volume for the catalog (`fe/doris-meta`); it keeps the resources of its template (4 CPUs, 16 GiB RAM, Java heap 8 GiB). The experiment's resources and volume size go to the backends.
* Backends: the worker StatefulSet, one volume per backend for its tablets (`be/storage`).
* Frontend and backends run in FQDN mode (`enable_fqdn_mode`): the catalog keeps their DNS names (`<pod>.<service>`), not their IPs. With `-rst`, bexhoma names the StatefulSets and their volumes after the storage, so a later experiment finds the same names, and new pods on the loaded volumes find the catalog and the tablets.
* The SUT pod is a client (the frontend image, for `mysql`): it runs the scripts against the frontend and registers each backend (`attachWorker`: `ALTER SYSTEM ADD BACKEND '<pod>.<service>:9050'`), unless the catalog has it already, then waits until the backend is alive.
* The SUT service routes to the frontend: 9091 → 9030 (MySQL protocol, JDBC and scripts), 8030 (schema API of the TPC-DS loader), and 8040 → 8030, so the loaders of Doris send Stream Load to the frontend unchanged; the frontend redirects each load to a backend.
* Colocation (`-xddl colocate_orders=on`, `colocate_part=on`, TPC-DS `colocate=on`): tables of a colocation group keep the same bucket on the same backends, so joins on the bucketing key run locally on each backend.
* Copies: Doris' default of 3 copies per tablet (`default_replication_num = 3`). With fewer backends, tables cannot be created; set `-xddl replication_num=1` or `2`.
* Reset (`-ar`): `reset-flush.sh` (`sync`) runs in every backend.
* Server options: `DORIS_FE_<key>` in the frontend's env goes to `fe.conf`, `DORIS_BE_<key>` in a backend's env to `be.conf`, e.g. `--set statefulset[bexhoma-worker].container[dbms].env.DORIS_BE_<key>=<value>`.
* Application metrics come from the frontend (8030) and every backend (8040), summed over the pods.
* Logs: frontend and backends log to the console (`--console`), so bexhoma stores their logs with the results (`<pod>.dbms.log`, and `<pod>.dbms.previous.log` after a restart).
