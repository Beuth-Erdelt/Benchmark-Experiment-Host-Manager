# Example: Benchmark Trino

This example shows how to benchmark Trino with TPC-H and TPC-DS on a single node and on a cluster managed by bexhoma.

<img src="https://raw.githubusercontent.com/Beuth-Erdelt/Benchmark-Experiment-Host-Manager/master/docs/workflow-sketch-simple.png"/>

[Trino](https://trino.io/) is a distributed SQL query engine for analytical workloads.
It has no storage of its own: bexhoma keeps the tables as [Iceberg](https://iceberg.apache.org/) tables in object storage (S3), so Trino always needs a store, see [Object Storage](#object-storage).
Trino runs as a single node, or as a cluster of one coordinator and `-nw` workers (see [Cluster](#cluster)).
Queries run over JDBC, and Trino generates the data itself (see [Loading](#loading)).

Bexhoma uses version 484 of the image `trinodb/trino`.
Trino is under the Apache License 2.0, which allows publishing benchmark results.

**The results are not official benchmark results.
Exact performance depends on a number of parameters.
You may get different results.
These examples are solely to illustrate how to use bexhoma and show the result evaluation.**

References:
1. [Trino documentation](https://trino.io/docs/current/)
1. [Trino in Docker](https://hub.docker.com/r/trinodb/trino)
1. [Iceberg connector](https://trino.io/docs/current/connector/iceberg.html)
1. [TPC-H connector](https://trino.io/docs/current/connector/tpch.html), [TPC-DS connector](https://trino.io/docs/current/connector/tpcds.html)
1. [File system cache](https://trino.io/docs/current/object-storage/file-system-cache.html)
1. [TPC-H](https://www.tpc.org/tpch/)
1. [TPC-DS](https://www.tpc.org/tpcds/)
1. [Orchestrating DBMS Benchmarking in the Cloud with Kubernetes](https://doi.org/10.1007/978-3-030-94437-7_6)
1. [A Cloud-Native Adoption of Classical DBMS Performance Benchmarks and Tools](https://doi.org/10.1007/978-3-031-68031-1_9)
1. Test script of this page: [test-docs-trino.sh](https://github.com/Beuth-Erdelt/Benchmark-Experiment-Host-Manager/blob/master/scripts/test-docs-trino.sh), [test-docs-trino.ps1](https://github.com/Beuth-Erdelt/Benchmark-Experiment-Host-Manager/blob/master/scripts/test-docs-trino.ps1)


## Perform TPC-H Benchmark

Declare a store in `object_stores` of the cluster context first, see [Object Stores](Config.md#object-stores).
Without S3 in the cluster, a store with the source `garage` is enough to try it out.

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
  -dbms Trino \
  -sf 1 \
  -nc 1 \
  -ne 1 \
  -nlp 1 \
  -xdt \
  -ms $BEXHOMA_MS \
  -lc 16 \
  -lr 64Gi \
  -rc 16 \
  -rr 64Gi \
  -rnn $BEXHOMA_NODE_SUT -rnl $BEXHOMA_NODE_LOAD -rnb $BEXHOMA_NODE_BENCHMARK \
  -ks no \
  run &>$LOG_DIR/docs_tpch_trino.log
```

This
* creates a bucket and starts a single Trino node with 16 CPUs and 64 GiB RAM (`-rc`, `-lc`, `-rr`, `-lr`)
* creates the TPC-H schema in the bucket and lets Trino fill it at SF 1 (`-sf`)
* runs the 22 TPC-H queries, fetches the results and measures their size (`-xdt`, always needed for Trino, see [Fetching the Results](#fetching-the-results))
* removes the SUT and the bucket (`-ks no`)

### Evaluate Results

The results can be inspected as for every experiment, see [Example: TPC-H](Example-TPC-H.md).

<details>
<summary>Show <a href="https://github.com/Beuth-Erdelt/Benchmark-Experiment-Host-Manager/blob/master/logs_tests/docs_tpch_trino_summary.md" target="_blank" rel="noopener">docs_tpch_trino.log</a></summary>

```markdown
## Show Summary

### Workload
TPC-H Queries SF=1
* Type: tpch
* Duration: 425s 
* Code: 1798620405
* This includes the reading queries of TPC-H.
* This experiment compares run time and resource consumption of TPC-H queries in different DBMS.
  * TPC-H (SF=1) data is loaded and benchmark is executed.
  * Query ordering is Q1 - Q22.
  * All instances use the same query parameters.
  * Timeout per query is 1800.
  * Data transfer volume per query is also measured.
  * Load durability is relaxed (-xld; restored after the load).
  * Experiment uses bexhoma version 0.15.0.
  * Experiment is limited to DBMS ['Trino'].
  * Import is handled by 1 processes (pods).
  * Loading is fixed to cl-worker38.
  * Benchmarking is fixed to cl-worker38.
  * SUT is fixed to cl-worker36.
  * Loading is tested with [1] threads, split into [1] pods.
  * Benchmarking is tested with [1] threads, split into [1] pods.
  * Benchmarking is run as [1] times the number of benchmarking pods.
  * Experiment is run once.
  * Maximum DBMS per experiment is 1.
  * Experiment is stopped and removed from the cluster at the first failed test (-ff).
  * Loading is not checked for idleness: that needs monitoring (-m or -mc).
  * SUT requests 16 CPU and 64Gi RAM. CPU limit is 16. RAM limit is 64Gi.
  * Object store is ceph.

### Connections
* trino-1-1-1-1-1 uses docker image trinodb/trino:484
  * RAM:2164173156352
  * CPU:INTEL(R) XEON(R) PLATINUM 8570
  * Cores:224
  * host:6.8.0-147-generic
  * node:cl-worker36
  * disk:750552
  * datadisk:878
  * cpu_list:0-223
  * requests_cpu:16
  * requests_memory:64Gi
  * limits_cpu:16
  * limits_memory:64Gi
  * resources_total: 16.0 CPU, 64.0 GiB RAM requested in 1 pods
    * sut: 1 x, 16.0 CPU, 64.0 GiB RAM
  * load_durability: relaxed
  * eval_parameters
    * code:1798620405

### Object Storage
* Trino-1-1
  * store: ceph
  * source: claim
  * endpoint: rook-ceph-rgw-object-store.rook-ceph.svc:80
  * region: us-east-1
  * path_style: True
  * bucket: bexhoma-0775a27f-fa46-4a68-9616-70f7a3d8056e
  * prefix: data
  * pair: 97f3b811e7e247d2
  * reused: False
  * after loading: 63 objects, 220408088 bytes

### Ingestion
* Trino-1: 8 of 8 units ok

### SUT Container Restarts
* bexhoma-sut-trino-1-1798620405-7b4749d88d-h6xvw: 0

### Workflow

#### Actual

* DBMS Trino-1 - Experiment 1 Client 1: tpch (1 pods)

#### Planned

* DBMS Trino-1 - Experiment 1 Client 1: tpch (1 pods)

### Loading

#### Per Run

| DBMS      |   experiment_run |   SF |   time_load |   time_preload |   time_generate |   time_ingest |   time_postload |   loading_pods |   threads | tenant_id   | type_tenants   |   num_tenants | vol_tenants   |   Throughput [SF/h] | loading_inherited   |
|:----------|-----------------:|-----:|------------:|---------------:|----------------:|--------------:|----------------:|---------------:|----------:|:------------|:---------------|--------------:|:--------------|--------------------:|:--------------------|
| Trino-1-1 |                1 |    1 |       56.00 |          15.00 |            0.00 |         28.00 |           13.00 |              1 |         0 |             | None           |             0 | False         |               64.29 | False               |

### Benchmarking

#### Phase Factors

| phase       | configuration   |
|:------------|:----------------|
| trino-1-1-1 | Trino-1         |

One row per phase, with only the setup that differs between phases; everything else is the same for all phases. Columns are named as in the connection parameters: `pods` is the number of benchmarker pods of the phase, `host_requests_*`/`host_limits_*` are the SUT's resources, `arg_*` its DBMS arguments.

#### Per Connection

| connection      | phase       | job           |   experiment_run |   client |   benchmark_run |   child |   SF |   num_of_queries |   num_of_executions |   time [s] |   Geo Times [s] |   Power@Size [~Q/h] |   Throughput@Size |   tenant_id |
|:----------------|:------------|:--------------|-----------------:|---------:|----------------:|--------:|-----:|-----------------:|--------------------:|-----------:|----------------:|--------------------:|------------------:|------------:|
| trino-1-1-1-1-1 | trino-1-1-1 | trino-1-1-1-1 |                1 |        1 |               1 |       1 | 1.00 |               22 |                  22 |         27 |            0.91 |            26099.48 |           2933.33 |          -1 |

#### Per Phase

| DBMS        | phase       |   experiment_run |   client |   benchmark_run |   pod_count |   SF |   num_of_queries |   num_of_executions |   time [s] |   Geo Times [s] |   Power@Size [~Q/h] |   Throughput@Size |   tenant_id |
|:------------|:------------|-----------------:|---------:|----------------:|------------:|-----:|-----------------:|--------------------:|-----------:|----------------:|--------------------:|------------------:|------------:|
| trino-1-1-1 | trino-1-1-1 |                1 |        1 |               1 |           1 | 1.00 |               22 |                  22 |         27 |            0.91 |            26099.48 |           2933.33 |          -1 |

#### Query Completion per Phase

| phase       |   pods | Pricing Summary Report (TPC-H Q1)   | Minimum Cost Supplier Query (TPC-H Q2)   | Shipping Priority (TPC-H Q3)   | Order Priority Checking Query (TPC-H Q4)   | Local Supplier Volume (TPC-H Q5)   | Forecasting Revenue Change (TPC-H Q6)   | Volume Shipping Query (TPC-H Q7)   | National Market Share (TPC-H Q8)   | Product Type Profit Measure (TPC-H Q9)   | Returned Item Reporting Query (TPC-H Q10)   | Important Stock Identification (TPC-H Q11)   | Shipping Modes and Order Priority (TPC-H Q12)   | Customer Distribution (TPC-H Q13)   | Promotion Effect Query (TPC-H Q14)   | Top Supplier Query (TPC-H Q15)   | Parts/Supplier Relationship (TPC-H Q16)   | Small-Quantity-Order Revenue (TPC-H Q17)   | Large Volume Customer (TPC-H Q18)   | Discounted Revenue (TPC-H Q19)   | Potential Part Promotion (TPC-H Q20)   | Suppliers Who Kept Orders Waiting Query (TPC-H Q21)   | Global Sales Opportunity Query (TPC-H Q22)   | complete   |
|:------------|-------:|:------------------------------------|:-----------------------------------------|:-------------------------------|:-------------------------------------------|:-----------------------------------|:----------------------------------------|:-----------------------------------|:-----------------------------------|:-----------------------------------------|:--------------------------------------------|:---------------------------------------------|:------------------------------------------------|:------------------------------------|:-------------------------------------|:---------------------------------|:------------------------------------------|:-------------------------------------------|:------------------------------------|:---------------------------------|:---------------------------------------|:------------------------------------------------------|:---------------------------------------------|:-----------|
| trino-1-1-1 |      1 | 1/1                                 | 1/1                                      | 1/1                            | 1/1                                        | 1/1                                | 1/1                                     | 1/1                                | 1/1                                | 1/1                                      | 1/1                                         | 1/1                                          | 1/1                                             | 1/1                                 | 1/1                                  | 1/1                              | 1/1                                       | 1/1                                        | 1/1                                 | 1/1                              | 1/1                                    | 1/1                                                   | 1/1                                          | yes        |

Pods that completed each query, out of the pods the phase ran (`completed/pods`). Counted per phase, so a failure in one phase does not change another phase's row. `complete` = every pod completed every active query.

### Latency of Timer Execution [ms]
| Queries                                             |   trino-1-1-1-1-1 |
|:----------------------------------------------------|------------------:|
| Pricing Summary Report (TPC-H Q1)                   |            428.73 |
| Minimum Cost Supplier Query (TPC-H Q2)              |            420.87 |
| Shipping Priority (TPC-H Q3)                        |            116.21 |
| Order Priority Checking Query (TPC-H Q4)            |             97.15 |
| Local Supplier Volume (TPC-H Q5)                    |            338.87 |
| Forecasting Revenue Change (TPC-H Q6)               |             64.76 |
| Volume Shipping Query (TPC-H Q7)                    |            162.22 |
| National Market Share (TPC-H Q8)                    |            182.27 |
| Product Type Profit Measure (TPC-H Q9)              |            169.50 |
| Returned Item Reporting Query (TPC-H Q10)           |            118.35 |
| Important Stock Identification (TPC-H Q11)          |            112.14 |
| Shipping Modes and Order Priority (TPC-H Q12)       |            123.91 |
| Customer Distribution (TPC-H Q13)                   |             78.21 |
| Promotion Effect Query (TPC-H Q14)                  |             98.46 |
| Top Supplier Query (TPC-H Q15)                      |             95.40 |
| Parts/Supplier Relationship (TPC-H Q16)             |            114.92 |
| Small-Quantity-Order Revenue (TPC-H Q17)            |             93.07 |
| Large Volume Customer (TPC-H Q18)                   |            102.18 |
| Discounted Revenue (TPC-H Q19)                      |             89.49 |
| Potential Part Promotion (TPC-H Q20)                |            164.45 |
| Suppliers Who Kept Orders Waiting Query (TPC-H Q21) |            173.85 |
| Global Sales Opportunity Query (TPC-H Q22)          |            156.24 |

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


## Monitoring

```bash
bexhoma tpch \
  -dbms Trino \
  -sf 10 \
  -xqr 10 \
  -nc 1 \
  -ne 1 \
  -nlp 1 \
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
  run &>$LOG_DIR/docs_tpch_trino_monitoring.log
```

<details>
<summary>Show <a href="https://github.com/Beuth-Erdelt/Benchmark-Experiment-Host-Manager/blob/master/logs_tests/docs_tpch_trino_monitoring_summary.md" target="_blank" rel="noopener">docs_tpch_trino_monitoring.log</a></summary>

```markdown
## Show Summary

### Workload
TPC-H Queries SF=10
* Type: tpch
* Duration: 922s 
* Code: 1798620465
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
  * Experiment is limited to DBMS ['Trino'].
  * Import is handled by 1 processes (pods).
  * Loading is fixed to cl-worker38.
  * Benchmarking is fixed to cl-worker38.
  * SUT is fixed to cl-worker36.
  * Each query is repeated 10 times.
  * Loading is tested with [1] threads, split into [1] pods.
  * Benchmarking is tested with [1] threads, split into [1] pods.
  * Benchmarking is run as [1] times the number of benchmarking pods.
  * Experiment is run once.
  * Maximum DBMS per experiment is 1.
  * Experiment is stopped and removed from the cluster at the first failed test (-ff).
  * Loading of a configuration is aborted when its SUT and loading pods stay idle (below 0.05 CPUs) for 15 minutes.
  * SUT requests 16 CPU and 64Gi RAM. CPU limit is 16. RAM limit is 64Gi.
  * Object store is ceph.

### Connections
* trino-1-1-1-1-1 uses docker image trinodb/trino:484
  * RAM:2164173156352
  * CPU:INTEL(R) XEON(R) PLATINUM 8570
  * Cores:224
  * host:6.8.0-147-generic
  * node:cl-worker36
  * disk:750585
  * datadisk:879
  * cpu_list:0-223
  * requests_cpu:16
  * requests_memory:64Gi
  * limits_cpu:16
  * limits_memory:64Gi
  * resources_total: 16.0 CPU, 64.0 GiB RAM requested in 1 pods
    * sut: 1 x, 16.0 CPU, 64.0 GiB RAM
  * load_durability: relaxed
  * eval_parameters
    * code:1798620465

### Object Storage
* Trino-1-1
  * store: ceph
  * source: claim
  * endpoint: rook-ceph-rgw-object-store.rook-ceph.svc:80
  * region: us-east-1
  * path_style: True
  * bucket: bexhoma-449688e4-6af3-4549-bcef-648e83493299
  * prefix: data
  * pair: 74b712ecd81c4905
  * reused: False
  * after loading: 101 objects, 2262947597 bytes

### Ingestion
* Trino-1: 8 of 8 units ok

### SUT Container Restarts
* bexhoma-sut-trino-1-1798620465-7f576bd5bd-qt45d: 0

### Workflow

#### Actual

* DBMS Trino-1 - Experiment 1 Client 1: tpch (1 pods)

#### Planned

* DBMS Trino-1 - Experiment 1 Client 1: tpch (1 pods)

### Loading

#### Per Run

| DBMS      |   experiment_run |   SF |   time_load |   time_preload |   time_generate |   time_ingest |   time_postload |   loading_pods |   threads | tenant_id   | type_tenants   |   num_tenants | vol_tenants   |   Throughput [SF/h] | loading_inherited   |
|:----------|-----------------:|-----:|------------:|---------------:|----------------:|--------------:|----------------:|---------------:|----------:|:------------|:---------------|--------------:|:--------------|--------------------:|:--------------------|
| Trino-1-1 |                1 |   10 |       87.00 |          13.00 |            0.00 |         65.00 |            9.00 |              1 |         0 |             | None           |             0 | False         |              413.79 | False               |

### Benchmarking

#### Phase Factors

| phase       | configuration   |
|:------------|:----------------|
| trino-1-1-1 | Trino-1         |

One row per phase, with only the setup that differs between phases; everything else is the same for all phases. Columns are named as in the connection parameters: `pods` is the number of benchmarker pods of the phase, `host_requests_*`/`host_limits_*` are the SUT's resources, `arg_*` its DBMS arguments.

#### Per Connection

| connection      | phase       | job           |   experiment_run |   client |   benchmark_run |   child |    SF |   num_of_queries |   num_of_executions |   time [s] |   Geo Times [s] |   Power@Size [~Q/h] |   Throughput@Size |   tenant_id |
|:----------------|:------------|:--------------|-----------------:|---------:|----------------:|--------:|------:|-----------------:|--------------------:|-----------:|----------------:|--------------------:|------------------:|------------:|
| trino-1-1-1-1-1 | trino-1-1-1 | trino-1-1-1-1 |                1 |        1 |               1 |       1 | 10.00 |               22 |                 220 |        382 |            1.35 |           496702.01 |          20732.98 |          -1 |

#### Per Phase

| DBMS        | phase       |   experiment_run |   client |   benchmark_run |   pod_count |    SF |   num_of_queries |   num_of_executions |   time [s] |   Geo Times [s] |   Power@Size [~Q/h] |   Throughput@Size |   tenant_id |
|:------------|:------------|-----------------:|---------:|----------------:|------------:|------:|-----------------:|--------------------:|-----------:|----------------:|--------------------:|------------------:|------------:|
| trino-1-1-1 | trino-1-1-1 |                1 |        1 |               1 |           1 | 10.00 |               22 |                 220 |        382 |            1.35 |           496702.01 |          20732.98 |          -1 |

#### Query Completion per Phase

| phase       |   pods | Pricing Summary Report (TPC-H Q1)   | Minimum Cost Supplier Query (TPC-H Q2)   | Shipping Priority (TPC-H Q3)   | Order Priority Checking Query (TPC-H Q4)   | Local Supplier Volume (TPC-H Q5)   | Forecasting Revenue Change (TPC-H Q6)   | Volume Shipping Query (TPC-H Q7)   | National Market Share (TPC-H Q8)   | Product Type Profit Measure (TPC-H Q9)   | Returned Item Reporting Query (TPC-H Q10)   | Important Stock Identification (TPC-H Q11)   | Shipping Modes and Order Priority (TPC-H Q12)   | Customer Distribution (TPC-H Q13)   | Promotion Effect Query (TPC-H Q14)   | Top Supplier Query (TPC-H Q15)   | Parts/Supplier Relationship (TPC-H Q16)   | Small-Quantity-Order Revenue (TPC-H Q17)   | Large Volume Customer (TPC-H Q18)   | Discounted Revenue (TPC-H Q19)   | Potential Part Promotion (TPC-H Q20)   | Suppliers Who Kept Orders Waiting Query (TPC-H Q21)   | Global Sales Opportunity Query (TPC-H Q22)   | complete   |
|:------------|-------:|:------------------------------------|:-----------------------------------------|:-------------------------------|:-------------------------------------------|:-----------------------------------|:----------------------------------------|:-----------------------------------|:-----------------------------------|:-----------------------------------------|:--------------------------------------------|:---------------------------------------------|:------------------------------------------------|:------------------------------------|:-------------------------------------|:---------------------------------|:------------------------------------------|:-------------------------------------------|:------------------------------------|:---------------------------------|:---------------------------------------|:------------------------------------------------------|:---------------------------------------------|:-----------|
| trino-1-1-1 |      1 | 1/1                                 | 1/1                                      | 1/1                            | 1/1                                        | 1/1                                | 1/1                                     | 1/1                                | 1/1                                | 1/1                                      | 1/1                                         | 1/1                                          | 1/1                                             | 1/1                                 | 1/1                                  | 1/1                              | 1/1                                       | 1/1                                        | 1/1                                 | 1/1                              | 1/1                                    | 1/1                                                   | 1/1                                          | yes        |

Pods that completed each query, out of the pods the phase ran (`completed/pods`). Counted per phase, so a failure in one phase does not change another phase's row. `complete` = every pod completed every active query.

### Latency of Timer Execution [ms]
| Queries                                             |   trino-1-1-1-1-1 |
|:----------------------------------------------------|------------------:|
| Pricing Summary Report (TPC-H Q1)                   |            108.56 |
| Minimum Cost Supplier Query (TPC-H Q2)              |            192.60 |
| Shipping Priority (TPC-H Q3)                        |             99.01 |
| Order Priority Checking Query (TPC-H Q4)            |             90.08 |
| Local Supplier Volume (TPC-H Q5)                    |            130.98 |
| Forecasting Revenue Change (TPC-H Q6)               |             41.67 |
| Volume Shipping Query (TPC-H Q7)                    |            107.53 |
| National Market Share (TPC-H Q8)                    |            123.76 |
| Product Type Profit Measure (TPC-H Q9)              |             99.73 |
| Returned Item Reporting Query (TPC-H Q10)           |             87.10 |
| Important Stock Identification (TPC-H Q11)          |             84.97 |
| Shipping Modes and Order Priority (TPC-H Q12)       |             67.78 |
| Customer Distribution (TPC-H Q13)                   |             60.16 |
| Promotion Effect Query (TPC-H Q14)                  |             49.06 |
| Top Supplier Query (TPC-H Q15)                      |             61.27 |
| Parts/Supplier Relationship (TPC-H Q16)             |             93.29 |
| Small-Quantity-Order Revenue (TPC-H Q17)            |             57.66 |
| Large Volume Customer (TPC-H Q18)                   |             69.51 |
| Discounted Revenue (TPC-H Q19)                      |             49.78 |
| Potential Part Promotion (TPC-H Q20)                |            117.20 |
| Suppliers Who Kept Orders Waiting Query (TPC-H Q21) |            122.25 |
| Global Sales Opportunity Query (TPC-H Q22)          |            116.92 |

### Errors (failed queries)

No errors

### Warnings (result mismatch)

No warnings

### Monitoring

### Loading phase: SUT deployment

| DBMS          |   CPU [CPUs] |   Max CPU |   Max RAM [Gb] |   Max RAM Cached [Gb] |
|:--------------|-------------:|----------:|---------------:|----------------------:|
| trino-1-1-1-1 |       442.46 |     10.10 |          26.30 |                 26.30 |

### Benchmarking phase: SUT deployment

| DBMS          |   CPU [CPUs] |   Max CPU |   Max RAM [Gb] |   Max RAM Cached [Gb] |
|:--------------|-------------:|----------:|---------------:|----------------------:|
| trino-1-1-1-1 |      1836.17 |      6.78 |          28.40 |                 28.41 |

### Object Storage I/O: Loading phase: SUT deployment

| DBMS          |   Network Rx [MiB] |   Network Tx [MiB] |   Filesystem Read [MiB] |   Filesystem Write [MiB] |
|:--------------|-------------------:|-------------------:|------------------------:|-------------------------:|
| trino-1-1-1-1 |               2.30 |            2167.92 |                    0.00 |                     2.13 |

### Object Storage I/O: Benchmarking phase: SUT deployment

| DBMS          |   Network Rx [MiB] |   Network Tx [MiB] |   Filesystem Read [MiB] |   Filesystem Write [MiB] |
|:--------------|-------------------:|-------------------:|------------------------:|-------------------------:|
| trino-1-1-1-1 |           92703.62 |              96.09 |                    0.00 |                    11.96 |

### Application Metrics

#### Loading phase: SUT deployment

| DBMS          |   Queries [queries/s] |   Running Queries [count] |   Queued Queries [count] |   Failed Queries [count] |   Queries Killed for Memory [count] |
|:--------------|----------------------:|--------------------------:|-------------------------:|-------------------------:|------------------------------------:|
| trino-1-1-1-1 |                  0.13 |                      1.00 |                     0.00 |                     0.00 |                                0.00 |

#### Benchmarking phase: SUT deployment

| DBMS          |   Queries [queries/s] |   Running Queries [count] |   Queued Queries [count] |   Failed Queries [count] |   Queries Killed for Memory [count] |
|:--------------|----------------------:|--------------------------:|-------------------------:|-------------------------:|------------------------------------:|
| trino-1-1-1-1 |                  1.17 |                      1.00 |                     0.00 |                     0.00 |                                0.00 |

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
* TEST passed: All expected metrics present (62 metric files)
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

### Application Metrics

Trino has its own OpenMetrics endpoint, no exporter is needed: `/metrics` on the HTTP port.
It asks for a user name, without a password.
Bexhoma scrapes the coordinator and all workers and sums over them; only the coordinator counts queries.

| Metric | Query | Title |
|---|---|---|
| `trino_query_rate` | `sum(rate(trino_execution_name_QueryManager_CompletedQueries[5m]))` | Queries [queries/s] |
| `trino_running_queries` | `sum(trino_execution_name_QueryManager_RunningQueries)` | Running Queries [count] |
| `trino_queued_queries` | `sum(trino_execution_name_QueryManager_QueuedQueries)` | Queued Queries [count] |
| `trino_failed_queries` | `sum(trino_execution_name_QueryManager_FailedQueries)` | Failed Queries [count] |
| `trino_queries_killed_oom` | `sum(trino_memory_name_ClusterMemoryManager_QueriesKilledDueToOutOfMemory)` | Queries Killed for Memory [count] |
| `trino_input_rows_rate` | `sum(rate(trino_execution_name_SqlTaskManager_InputPositions[5m]))` | Rows Processed by Tasks [rows/s] |
| `trino_input_bytes_rate` | `sum(rate(trino_execution_name_SqlTaskManager_InputDataSize[5m]))/1024/1024` | Data Processed by Tasks [MiB/s] |
| `trino_memory_reserved` | `sum(trino_memory_type_MemoryPool_name_general_ReservedBytes)/1024/1024` | Memory Reserved by Queries [MiB] |
| `trino_running_splits` | `sum(trino_execution_executor_dedicated_name_ThreadPerDriverTaskExecutor_TotalRunningSplits)` | Running Splits [count] |

Trino has no counters for its requests to the object store there.
Use the network traffic (`-m`) for the volume, see [Object Storage Metrics](Monitoring.md#object-storage-metrics).


## Persistent Storage

```bash
bexhoma tpch \
  -dbms Trino \
  -sf 10 \
  -nc 2 \
  -ne 1 \
  -nlp 1 \
  -xdt \
  -m \
  -ma \
  -ms $BEXHOMA_MS \
  -lc 16 \
  -lr 64Gi \
  -rc 16 \
  -rr 64Gi \
  -rsr \
  -rst $BEXHOMA_STORAGE_CLASS \
  -rnn $BEXHOMA_NODE_SUT -rnl $BEXHOMA_NODE_LOAD -rnb $BEXHOMA_NODE_BENCHMARK \
  -ks no \
  run &>$LOG_DIR/docs_tpch_trino_storage.log
```

The volume holds the catalog, the bucket holds the tables.
Neither is of use without the other, so bexhoma keeps, reuses and removes them as a pair (`-rsr`), see [Lifetime of the Data](Storage.md#lifetime-of-the-data).
The catalog is small. The volume also has room for a [cache](#cache) of the tables: 20Gi, or the size given by `-rss`. `-rst` chooses its storage class, not that of the tables.

<details>
<summary>Show <a href="https://github.com/Beuth-Erdelt/Benchmark-Experiment-Host-Manager/blob/master/logs_tests/docs_tpch_trino_storage_summary.md" target="_blank" rel="noopener">docs_tpch_trino_storage.log</a></summary>

```markdown
## Show Summary

### Workload
TPC-H Queries SF=10
* Type: tpch
* Duration: 856s 
* Code: 1798620523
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
  * Experiment is limited to DBMS ['Trino'].
  * Import is handled by 1 processes (pods).
  * Loading is fixed to cl-worker38.
  * Benchmarking is fixed to cl-worker38.
  * SUT is fixed to cl-worker36.
  * Loading is tested with [1] threads, split into [1] pods.
  * Benchmarking is tested with [1] threads, split into [1] pods.
  * Benchmarking is run as [1] times the number of benchmarking pods.
  * Experiment is run 2 times.
  * Maximum DBMS per experiment is 1.
  * Experiment is stopped and removed from the cluster at the first failed test (-ff).
  * Loading of a configuration is aborted when its SUT and loading pods stay idle (below 0.05 CPUs) for 15 minutes.
  * SUT requests 16 CPU and 64Gi RAM. CPU limit is 16. RAM limit is 64Gi.
  * Object store is ceph.

### Connections
* trino-1-1-1-1-1 uses docker image trinodb/trino:484
  * RAM:2164173156352
  * CPU:INTEL(R) XEON(R) PLATINUM 8570
  * Cores:224
  * host:6.8.0-147-generic
  * node:cl-worker36
  * disk:750540
  * datadisk:879
  * cpu_list:0-223
  * requests_cpu:16
  * requests_memory:64Gi
  * limits_cpu:16
  * limits_memory:64Gi
  * resources_total: 16.0 CPU, 64.0 GiB RAM requested in 1 pods
    * sut: 1 x, 16.0 CPU, 64.0 GiB RAM
  * load_durability: relaxed
  * eval_parameters
    * code:1798620523
* trino-1-2-1-1-1 uses docker image trinodb/trino:484
  * RAM:2164173156352
  * CPU:INTEL(R) XEON(R) PLATINUM 8570
  * Cores:224
  * host:6.8.0-147-generic
  * node:cl-worker36
  * disk:750586
  * datadisk:878
  * cpu_list:0-223
  * requests_cpu:16
  * requests_memory:64Gi
  * limits_cpu:16
  * limits_memory:64Gi
  * resources_total: 16.0 CPU, 64.0 GiB RAM requested in 1 pods
    * sut: 1 x, 16.0 CPU, 64.0 GiB RAM
  * load_durability: relaxed
  * eval_parameters
    * code:1798620523

### Object Storage
* Trino-1-1
  * store: ceph
  * source: claim
  * endpoint: rook-ceph-rgw-object-store.rook-ceph.svc:80
  * region: us-east-1
  * path_style: True
  * bucket: bexhoma-9a12717a-adcc-42c6-856c-f3c1e48c1642
  * prefix: data
  * pair: 93604093ed4e4b9a
  * reused: False
  * after loading: 104 objects, 2264348010 bytes
* Trino-1-2
  * store: ceph
  * source: claim
  * endpoint: rook-ceph-rgw-object-store.rook-ceph.svc:80
  * region: us-east-1
  * path_style: True
  * bucket: bexhoma-9a12717a-adcc-42c6-856c-f3c1e48c1642
  * prefix: data
  * pair: 93604093ed4e4b9a
  * reused: True
  * after loading: 104 objects, 2264348010 bytes

### Inherited Loading
* loading skipped, loading times copied from an earlier repetition: Trino-1-2

### Data Parameters of Reused Volumes
* Trino-1: DDL values of the volume: format=parquet, partition_orders=none, partition_lineitem=none, sort_orders=none, sort_lineitem=none
* Trino-1: loading values of the volume: script=Schema, indexing=Checks

### Ingestion
* Trino-1: 8 of 8 units ok

### SUT Container Restarts
* bexhoma-sut-trino-1-1798620523-797b46f9b6-8lsvk: 0
* bexhoma-sut-trino-1-1798620523-6f8689dfb9-svjbp: 0

### Workflow

#### Actual

* DBMS Trino-1 - Experiment 1 Client 1: tpch (1 pods)
* DBMS Trino-1 - Experiment 2 Client 1: tpch (1 pods)

#### Planned

* DBMS Trino-1 - Experiment 1 Client 1: tpch (1 pods)
* DBMS Trino-1 - Experiment 2 Client 1: tpch (1 pods)

### Loading

#### Per Run

| DBMS      |   experiment_run |   SF |   time_load |   time_preload |   time_generate |   time_ingest |   time_postload |   loading_pods |   threads | tenant_id   | type_tenants   |   num_tenants | vol_tenants   |   Throughput [SF/h] | loading_inherited   |
|:----------|-----------------:|-----:|------------:|---------------:|----------------:|--------------:|----------------:|---------------:|----------:|:------------|:---------------|--------------:|:--------------|--------------------:|:--------------------|
| Trino-1-1 |                1 |   10 |      104.00 |          19.00 |            0.00 |         68.00 |           17.00 |              1 |         0 |             | None           |             0 | False         |              346.15 | False               |
| Trino-1-2 |                2 |   10 |      104.00 |          19.00 |            0.00 |         68.00 |           17.00 |              1 |         0 |             | None           |             0 | False         |              346.15 | True                |

### Benchmarking

#### Phase Factors

| phase       | configuration   |   experiment_run |
|:------------|:----------------|-----------------:|
| trino-1-1-1 | Trino-1         |                1 |
| trino-1-2-1 | Trino-1         |                2 |

One row per phase, with only the setup that differs between phases; everything else is the same for all phases. Columns are named as in the connection parameters: `pods` is the number of benchmarker pods of the phase, `host_requests_*`/`host_limits_*` are the SUT's resources, `arg_*` its DBMS arguments.

#### Per Connection

| connection      | phase       | job           |   experiment_run |   client |   benchmark_run |   child |    SF |   num_of_queries |   num_of_executions |   time [s] |   Geo Times [s] |   Power@Size [~Q/h] |   Throughput@Size |   tenant_id |
|:----------------|:------------|:--------------|-----------------:|---------:|----------------:|--------:|------:|-----------------:|--------------------:|-----------:|----------------:|--------------------:|------------------:|------------:|
| trino-1-1-1-1-1 | trino-1-1-1 | trino-1-1-1-1 |                1 |        1 |               1 |       1 | 10.00 |               22 |                  22 |         66 |            2.56 |           297676.80 |          12000.00 |          -1 |
| trino-1-2-1-1-1 | trino-1-2-1 | trino-1-2-1-1 |                2 |        1 |               1 |       1 | 10.00 |               22 |                  22 |         61 |            2.35 |           191425.82 |          12983.61 |          -1 |

#### Per Phase

| DBMS        | phase       |   experiment_run |   client |   benchmark_run |   pod_count |    SF |   num_of_queries |   num_of_executions |   time [s] |   Geo Times [s] |   Power@Size [~Q/h] |   Throughput@Size |   tenant_id |
|:------------|:------------|-----------------:|---------:|----------------:|------------:|------:|-----------------:|--------------------:|-----------:|----------------:|--------------------:|------------------:|------------:|
| trino-1-1-1 | trino-1-1-1 |                1 |        1 |               1 |           1 | 10.00 |               22 |                  22 |         66 |            2.56 |           297676.80 |          12000.00 |          -1 |
| trino-1-2-1 | trino-1-2-1 |                2 |        1 |               1 |           1 | 10.00 |               22 |                  22 |         61 |            2.35 |           191425.82 |          12983.61 |          -1 |

#### Query Completion per Phase

| phase       |   pods | Pricing Summary Report (TPC-H Q1)   | Minimum Cost Supplier Query (TPC-H Q2)   | Shipping Priority (TPC-H Q3)   | Order Priority Checking Query (TPC-H Q4)   | Local Supplier Volume (TPC-H Q5)   | Forecasting Revenue Change (TPC-H Q6)   | Volume Shipping Query (TPC-H Q7)   | National Market Share (TPC-H Q8)   | Product Type Profit Measure (TPC-H Q9)   | Returned Item Reporting Query (TPC-H Q10)   | Important Stock Identification (TPC-H Q11)   | Shipping Modes and Order Priority (TPC-H Q12)   | Customer Distribution (TPC-H Q13)   | Promotion Effect Query (TPC-H Q14)   | Top Supplier Query (TPC-H Q15)   | Parts/Supplier Relationship (TPC-H Q16)   | Small-Quantity-Order Revenue (TPC-H Q17)   | Large Volume Customer (TPC-H Q18)   | Discounted Revenue (TPC-H Q19)   | Potential Part Promotion (TPC-H Q20)   | Suppliers Who Kept Orders Waiting Query (TPC-H Q21)   | Global Sales Opportunity Query (TPC-H Q22)   | complete   |
|:------------|-------:|:------------------------------------|:-----------------------------------------|:-------------------------------|:-------------------------------------------|:-----------------------------------|:----------------------------------------|:-----------------------------------|:-----------------------------------|:-----------------------------------------|:--------------------------------------------|:---------------------------------------------|:------------------------------------------------|:------------------------------------|:-------------------------------------|:---------------------------------|:------------------------------------------|:-------------------------------------------|:------------------------------------|:---------------------------------|:---------------------------------------|:------------------------------------------------------|:---------------------------------------------|:-----------|
| trino-1-1-1 |      1 | 1/1                                 | 1/1                                      | 1/1                            | 1/1                                        | 1/1                                | 1/1                                     | 1/1                                | 1/1                                | 1/1                                      | 1/1                                         | 1/1                                          | 1/1                                             | 1/1                                 | 1/1                                  | 1/1                              | 1/1                                       | 1/1                                        | 1/1                                 | 1/1                              | 1/1                                    | 1/1                                                   | 1/1                                          | yes        |
| trino-1-2-1 |      1 | 1/1                                 | 1/1                                      | 1/1                            | 1/1                                        | 1/1                                | 1/1                                     | 1/1                                | 1/1                                | 1/1                                      | 1/1                                         | 1/1                                          | 1/1                                             | 1/1                                 | 1/1                                  | 1/1                              | 1/1                                       | 1/1                                        | 1/1                                 | 1/1                              | 1/1                                    | 1/1                                                   | 1/1                                          | yes        |

Pods that completed each query, out of the pods the phase ran (`completed/pods`). Counted per phase, so a failure in one phase does not change another phase's row. `complete` = every pod completed every active query.

### Latency of Timer Execution [ms]
| Queries                                             |   trino-1-1-1-1-1 |   trino-1-2-1-1-1 |
|:----------------------------------------------------|------------------:|------------------:|
| Pricing Summary Report (TPC-H Q1)                   |            364.36 |           1964.44 |
| Minimum Cost Supplier Query (TPC-H Q2)              |            380.91 |           1400.68 |
| Shipping Priority (TPC-H Q3)                        |             95.64 |            336.43 |
| Order Priority Checking Query (TPC-H Q4)            |             92.54 |            137.10 |
| Local Supplier Volume (TPC-H Q5)                    |            155.31 |            398.72 |
| Forecasting Revenue Change (TPC-H Q6)               |             74.57 |             72.65 |
| Volume Shipping Query (TPC-H Q7)                    |            143.12 |            222.17 |
| National Market Share (TPC-H Q8)                    |            185.87 |            218.87 |
| Product Type Profit Measure (TPC-H Q9)              |            124.02 |            121.62 |
| Returned Item Reporting Query (TPC-H Q10)           |            117.69 |            227.54 |
| Important Stock Identification (TPC-H Q11)          |            137.53 |            156.11 |
| Shipping Modes and Order Priority (TPC-H Q12)       |            106.29 |            104.27 |
| Customer Distribution (TPC-H Q13)                   |             65.96 |             85.49 |
| Promotion Effect Query (TPC-H Q14)                  |            100.42 |            115.95 |
| Top Supplier Query (TPC-H Q15)                      |             78.09 |             78.32 |
| Parts/Supplier Relationship (TPC-H Q16)             |            106.21 |            126.60 |
| Small-Quantity-Order Revenue (TPC-H Q17)            |             86.39 |            116.80 |
| Large Volume Customer (TPC-H Q18)                   |             87.54 |            108.93 |
| Discounted Revenue (TPC-H Q19)                      |             93.08 |            104.99 |
| Potential Part Promotion (TPC-H Q20)                |            145.23 |            195.93 |
| Suppliers Who Kept Orders Waiting Query (TPC-H Q21) |            135.31 |            295.51 |
| Global Sales Opportunity Query (TPC-H Q22)          |            106.77 |            176.92 |

### Errors (failed queries)

No errors

### Warnings (result mismatch)

No warnings

### Monitoring

### Loading phase: SUT deployment

| DBMS          |   CPU [CPUs] |   Max CPU |   Max RAM [Gb] |   Max RAM Cached [Gb] |
|:--------------|-------------:|----------:|---------------:|----------------------:|
| trino-1-1-1-1 |       475.75 |      7.72 |          22.11 |                 22.11 |

### Benchmarking phase: SUT deployment

| DBMS          |   CPU [CPUs] |   Max CPU |   Max RAM [Gb] |   Max RAM Cached [Gb] |
|:--------------|-------------:|----------:|---------------:|----------------------:|
| trino-1-1-1-1 |       209.25 |      5.07 |          22.81 |                 22.81 |
| trino-1-2-1-1 |       150.16 |      6.21 |          12.09 |                 12.10 |

### Object Storage I/O: Loading phase: SUT deployment

| DBMS          |   Network Rx [MiB] |   Network Tx [MiB] |   Filesystem Read [MiB] |   Filesystem Write [MiB] |
|:--------------|-------------------:|-------------------:|------------------------:|-------------------------:|
| trino-1-1-1-1 |               2.37 |            2167.53 |                    0.00 |                     2.45 |

### Object Storage I/O: Benchmarking phase: SUT deployment

| DBMS          |   Network Rx [MiB] |   Network Tx [MiB] |   Filesystem Read [MiB] |   Filesystem Write [MiB] |
|:--------------|-------------------:|-------------------:|------------------------:|-------------------------:|
| trino-1-1-1-1 |            5621.84 |               5.79 |                    0.00 |                     1.20 |
| trino-1-2-1-1 |            3999.11 |               3.99 |                    0.00 |                     0.04 |

### Application Metrics

#### Loading phase: SUT deployment

| DBMS          |   Queries [queries/s] |   Running Queries [count] |   Queued Queries [count] |   Failed Queries [count] |   Queries Killed for Memory [count] |
|:--------------|----------------------:|--------------------------:|-------------------------:|-------------------------:|------------------------------------:|
| trino-1-1-1-1 |                  0.13 |                      1.00 |                     0.00 |                     0.00 |                                0.00 |

#### Benchmarking phase: SUT deployment

| DBMS          |   Queries [queries/s] |   Running Queries [count] |   Queued Queries [count] |   Failed Queries [count] |   Queries Killed for Memory [count] |
|:--------------|----------------------:|--------------------------:|-------------------------:|-------------------------:|------------------------------------:|
| trino-1-1-1-1 |                  0.25 |                      1.00 |                     0.00 |                     0.00 |                                0.00 |
| trino-1-2-1-1 |                  0.12 |                      1.00 |                     0.00 |                     0.00 |                                0.00 |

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


## Cache

By default, Trino reads the tables from the bucket for every query.
Only metadata files are cached, in the memory of the coordinator.
`BEXHOMA_S3_CACHE_SIZE` turns on Trino's cache of the tables on local storage, with the given size:

```bash
bexhoma tpch \
  -dbms Trino \
  -sf 10 \
  -xqr 2 \
  -nc 2 \
  -ne 1 \
  -nlp 1 \
  --set 'deployment[bexhoma-deployment-trino].container[dbms].env.BEXHOMA_S3_CACHE_SIZE=20Gi' \
  -xdt \
  -m \
  -ma \
  -ms $BEXHOMA_MS \
  -lc 16 \
  -lr 64Gi \
  -rc 16 \
  -rr 64Gi \
  -rsr \
  -rss 30Gi \
  -rst $BEXHOMA_STORAGE_CLASS \
  -rnn $BEXHOMA_NODE_SUT -rnl $BEXHOMA_NODE_LOAD -rnb $BEXHOMA_NODE_BENCHMARK \
  -ks no \
  run &>$LOG_DIR/docs_tpch_trino_cache.log
```

* The cache is empty at every start of a pod, and loading does not fill it. So every repetition (`-nc`) starts cold, and a query is hot when it is repeated (`-xqr 2`).
* The cache is on the volume of the SUT, next to the catalog, or on the disk of the node without `-rst`. The storage class therefore also decides how fast a hot run is.
* Make the volume (`-rss`, default 20Gi) clearly larger than the cache: a full volume stops the catalog. A volume keeps its size when it is reused, so a larger one needs `-rsr`.
* On a cluster, every worker has a cache of its own, on a volume of its own. Set the size for the workers, too: `statefulset[bexhoma-worker].container[dbms].env.BEXHOMA_S3_CACHE_SIZE=20Gi`.

<details>
<summary>Show <a href="https://github.com/Beuth-Erdelt/Benchmark-Experiment-Host-Manager/blob/master/logs_tests/docs_tpch_trino_cache_summary.md" target="_blank" rel="noopener">docs_tpch_trino_cache.log</a></summary>

```markdown
## Show Summary

### Workload
TPC-H Queries SF=10
* Type: tpch
* Duration: 1029s 
* Code: 1798621581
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
  * Experiment is limited to DBMS ['Trino'].
  * Import is handled by 1 processes (pods).
  * Loading is fixed to cl-worker38.
  * Benchmarking is fixed to cl-worker38.
  * SUT is fixed to cl-worker36.
  * Each query is repeated 2 times.
  * Loading is tested with [1] threads, split into [1] pods.
  * Benchmarking is tested with [1] threads, split into [1] pods.
  * Benchmarking is run as [1] times the number of benchmarking pods.
  * Experiment is run 2 times.
  * Maximum DBMS per experiment is 1.
  * Experiment is stopped and removed from the cluster at the first failed test (-ff).
  * Loading of a configuration is aborted when its SUT and loading pods stay idle (below 0.05 CPUs) for 15 minutes.
  * Deployment parameter overrides: [({'kind': 'deployment', 'workload': 'bexhoma-deployment-trino', 'config': '', 'container': 'dbms', 'param': 'env.BEXHOMA_S3_CACHE_SIZE', 'target': 'container'}, '20Gi')].
  * SUT requests 16 CPU and 64Gi RAM. CPU limit is 16. RAM limit is 64Gi.
  * Object store is ceph.

### Connections
* trino-1-1-1-1-1 uses docker image trinodb/trino:484
  * RAM:2164173156352
  * CPU:INTEL(R) XEON(R) PLATINUM 8570
  * Cores:224
  * host:6.8.0-147-generic
  * node:cl-worker36
  * disk:750856
  * datadisk:879
  * cpu_list:0-223
  * requests_cpu:16
  * requests_memory:64Gi
  * limits_cpu:16
  * limits_memory:64Gi
  * resources_total: 16.0 CPU, 64.0 GiB RAM requested in 1 pods
    * sut: 1 x, 16.0 CPU, 64.0 GiB RAM
  * load_durability: relaxed
  * eval_parameters
    * code:1798621581
* trino-1-2-1-1-1 uses docker image trinodb/trino:484
  * RAM:2164173156352
  * CPU:INTEL(R) XEON(R) PLATINUM 8570
  * Cores:224
  * host:6.8.0-147-generic
  * node:cl-worker36
  * disk:750839
  * datadisk:878
  * cpu_list:0-223
  * requests_cpu:16
  * requests_memory:64Gi
  * limits_cpu:16
  * limits_memory:64Gi
  * resources_total: 16.0 CPU, 64.0 GiB RAM requested in 1 pods
    * sut: 1 x, 16.0 CPU, 64.0 GiB RAM
  * load_durability: relaxed
  * eval_parameters
    * code:1798621581

### Object Storage
* Trino-1-1
  * store: ceph
  * source: claim
  * endpoint: rook-ceph-rgw-object-store.rook-ceph.svc:80
  * region: us-east-1
  * path_style: True
  * bucket: bexhoma-aafb06c2-e08a-44eb-a95e-ce803ed6ae09
  * prefix: data
  * pair: 58cdbdd9f2f04069
  * reused: False
  * after loading: 102 objects, 2263691355 bytes
* Trino-1-2
  * store: ceph
  * source: claim
  * endpoint: rook-ceph-rgw-object-store.rook-ceph.svc:80
  * region: us-east-1
  * path_style: True
  * bucket: bexhoma-aafb06c2-e08a-44eb-a95e-ce803ed6ae09
  * prefix: data
  * pair: 58cdbdd9f2f04069
  * reused: True
  * after loading: 102 objects, 2263691355 bytes

### Inherited Loading
* loading skipped, loading times copied from an earlier repetition: Trino-1-2

### Data Parameters of Reused Volumes
* Trino-1: DDL values of the volume: format=parquet, partition_orders=none, partition_lineitem=none, sort_orders=none, sort_lineitem=none
* Trino-1: loading values of the volume: script=Schema, indexing=Checks

### Ingestion
* Trino-1: 8 of 8 units ok

### SUT Container Restarts
* bexhoma-sut-trino-1-1798621581-69fd674f65-jm7cq: 0
* bexhoma-sut-trino-1-1798621581-6f75f58d9b-d6b5t: 0

### Workflow

#### Actual

* DBMS Trino-1 - Experiment 1 Client 1: tpch (1 pods)
* DBMS Trino-1 - Experiment 2 Client 1: tpch (1 pods)

#### Planned

* DBMS Trino-1 - Experiment 1 Client 1: tpch (1 pods)
* DBMS Trino-1 - Experiment 2 Client 1: tpch (1 pods)

### Loading

#### Per Run

| DBMS      |   experiment_run |   SF |   time_load |   time_preload |   time_generate |   time_ingest |   time_postload |   loading_pods |   threads | tenant_id   | type_tenants   |   num_tenants | vol_tenants   |   Throughput [SF/h] | loading_inherited   |
|:----------|-----------------:|-----:|------------:|---------------:|----------------:|--------------:|----------------:|---------------:|----------:|:------------|:---------------|--------------:|:--------------|--------------------:|:--------------------|
| Trino-1-1 |                1 |   10 |      111.00 |          21.00 |            0.00 |         73.00 |           17.00 |              1 |         0 |             | None           |             0 | False         |              324.32 | False               |
| Trino-1-2 |                2 |   10 |      111.00 |          21.00 |            0.00 |         73.00 |           17.00 |              1 |         0 |             | None           |             0 | False         |              324.32 | True                |

### Benchmarking

#### Phase Factors

| phase       | configuration   |   experiment_run |
|:------------|:----------------|-----------------:|
| trino-1-1-1 | Trino-1         |                1 |
| trino-1-2-1 | Trino-1         |                2 |

One row per phase, with only the setup that differs between phases; everything else is the same for all phases. Columns are named as in the connection parameters: `pods` is the number of benchmarker pods of the phase, `host_requests_*`/`host_limits_*` are the SUT's resources, `arg_*` its DBMS arguments.

#### Per Connection

| connection      | phase       | job           |   experiment_run |   client |   benchmark_run |   child |    SF |   num_of_queries |   num_of_executions |   time [s] |   Geo Times [s] |   Power@Size [~Q/h] |   Throughput@Size |   tenant_id |
|:----------------|:------------|:--------------|-----------------:|---------:|----------------:|--------:|------:|-----------------:|--------------------:|-----------:|----------------:|--------------------:|------------------:|------------:|
| trino-1-1-1-1-1 | trino-1-1-1 | trino-1-1-1-1 |                1 |        1 |               1 |       1 | 10.00 |               22 |                  44 |         79 |            1.42 |           293102.55 |          20050.63 |          -1 |
| trino-1-2-1-1-1 | trino-1-2-1 | trino-1-2-1-1 |                2 |        1 |               1 |       1 | 10.00 |               22 |                  44 |         84 |            1.54 |           223468.81 |          18857.14 |          -1 |

#### Per Phase

| DBMS        | phase       |   experiment_run |   client |   benchmark_run |   pod_count |    SF |   num_of_queries |   num_of_executions |   time [s] |   Geo Times [s] |   Power@Size [~Q/h] |   Throughput@Size |   tenant_id |
|:------------|:------------|-----------------:|---------:|----------------:|------------:|------:|-----------------:|--------------------:|-----------:|----------------:|--------------------:|------------------:|------------:|
| trino-1-1-1 | trino-1-1-1 |                1 |        1 |               1 |           1 | 10.00 |               22 |                  44 |         79 |            1.42 |           293102.55 |          20050.63 |          -1 |
| trino-1-2-1 | trino-1-2-1 |                2 |        1 |               1 |           1 | 10.00 |               22 |                  44 |         84 |            1.54 |           223468.81 |          18857.14 |          -1 |

#### Query Completion per Phase

| phase       |   pods | Pricing Summary Report (TPC-H Q1)   | Minimum Cost Supplier Query (TPC-H Q2)   | Shipping Priority (TPC-H Q3)   | Order Priority Checking Query (TPC-H Q4)   | Local Supplier Volume (TPC-H Q5)   | Forecasting Revenue Change (TPC-H Q6)   | Volume Shipping Query (TPC-H Q7)   | National Market Share (TPC-H Q8)   | Product Type Profit Measure (TPC-H Q9)   | Returned Item Reporting Query (TPC-H Q10)   | Important Stock Identification (TPC-H Q11)   | Shipping Modes and Order Priority (TPC-H Q12)   | Customer Distribution (TPC-H Q13)   | Promotion Effect Query (TPC-H Q14)   | Top Supplier Query (TPC-H Q15)   | Parts/Supplier Relationship (TPC-H Q16)   | Small-Quantity-Order Revenue (TPC-H Q17)   | Large Volume Customer (TPC-H Q18)   | Discounted Revenue (TPC-H Q19)   | Potential Part Promotion (TPC-H Q20)   | Suppliers Who Kept Orders Waiting Query (TPC-H Q21)   | Global Sales Opportunity Query (TPC-H Q22)   | complete   |
|:------------|-------:|:------------------------------------|:-----------------------------------------|:-------------------------------|:-------------------------------------------|:-----------------------------------|:----------------------------------------|:-----------------------------------|:-----------------------------------|:-----------------------------------------|:--------------------------------------------|:---------------------------------------------|:------------------------------------------------|:------------------------------------|:-------------------------------------|:---------------------------------|:------------------------------------------|:-------------------------------------------|:------------------------------------|:---------------------------------|:---------------------------------------|:------------------------------------------------------|:---------------------------------------------|:-----------|
| trino-1-1-1 |      1 | 1/1                                 | 1/1                                      | 1/1                            | 1/1                                        | 1/1                                | 1/1                                     | 1/1                                | 1/1                                | 1/1                                      | 1/1                                         | 1/1                                          | 1/1                                             | 1/1                                 | 1/1                                  | 1/1                              | 1/1                                       | 1/1                                        | 1/1                                 | 1/1                              | 1/1                                    | 1/1                                                   | 1/1                                          | yes        |
| trino-1-2-1 |      1 | 1/1                                 | 1/1                                      | 1/1                            | 1/1                                        | 1/1                                | 1/1                                     | 1/1                                | 1/1                                | 1/1                                      | 1/1                                         | 1/1                                          | 1/1                                             | 1/1                                 | 1/1                                  | 1/1                              | 1/1                                       | 1/1                                        | 1/1                                 | 1/1                              | 1/1                                    | 1/1                                                   | 1/1                                          | yes        |

Pods that completed each query, out of the pods the phase ran (`completed/pods`). Counted per phase, so a failure in one phase does not change another phase's row. `complete` = every pod completed every active query.

### Latency of Timer Execution [ms]
| Queries                                             |   trino-1-1-1-1-1 |   trino-1-2-1-1-1 |
|:----------------------------------------------------|------------------:|------------------:|
| Pricing Summary Report (TPC-H Q1)                   |            280.00 |            908.21 |
| Minimum Cost Supplier Query (TPC-H Q2)              |            251.39 |            901.10 |
| Shipping Priority (TPC-H Q3)                        |            122.25 |            309.15 |
| Order Priority Checking Query (TPC-H Q4)            |            111.02 |            117.23 |
| Local Supplier Volume (TPC-H Q5)                    |            174.69 |            228.01 |
| Forecasting Revenue Change (TPC-H Q6)               |             57.98 |             61.22 |
| Volume Shipping Query (TPC-H Q7)                    |            150.06 |            284.07 |
| National Market Share (TPC-H Q8)                    |            201.83 |            362.93 |
| Product Type Profit Measure (TPC-H Q9)              |            177.68 |            204.81 |
| Returned Item Reporting Query (TPC-H Q10)           |            160.29 |            133.14 |
| Important Stock Identification (TPC-H Q11)          |            116.02 |            178.89 |
| Shipping Modes and Order Priority (TPC-H Q12)       |             97.96 |             97.62 |
| Customer Distribution (TPC-H Q13)                   |             69.99 |             86.48 |
| Promotion Effect Query (TPC-H Q14)                  |             76.18 |             87.21 |
| Top Supplier Query (TPC-H Q15)                      |             89.72 |             85.32 |
| Parts/Supplier Relationship (TPC-H Q16)             |            119.16 |            119.54 |
| Small-Quantity-Order Revenue (TPC-H Q17)            |             89.82 |             97.13 |
| Large Volume Customer (TPC-H Q18)                   |            108.87 |            105.93 |
| Discounted Revenue (TPC-H Q19)                      |             82.68 |             93.87 |
| Potential Part Promotion (TPC-H Q20)                |            158.20 |            151.12 |
| Suppliers Who Kept Orders Waiting Query (TPC-H Q21) |            131.84 |            145.12 |
| Global Sales Opportunity Query (TPC-H Q22)          |            100.99 |            108.60 |

### Errors (failed queries)

No errors

### Warnings (result mismatch)

No warnings

### Monitoring

### Loading phase: SUT deployment

| DBMS          |   CPU [CPUs] |   Max CPU |   Max RAM [Gb] |   Max RAM Cached [Gb] |
|:--------------|-------------:|----------:|---------------:|----------------------:|
| trino-1-1-1-1 |       438.41 |      7.49 |          18.96 |                 18.97 |

### Benchmarking phase: SUT deployment

| DBMS          |   CPU [CPUs] |   Max CPU |   Max RAM [Gb] |   Max RAM Cached [Gb] |
|:--------------|-------------:|----------:|---------------:|----------------------:|
| trino-1-1-1-1 |       579.74 |      8.25 |          26.27 |                 27.75 |
| trino-1-2-1-1 |       476.22 |      8.60 |          20.95 |                 22.39 |

### Object Storage I/O: Loading phase: SUT deployment

| DBMS          |   Network Rx [MiB] |   Network Tx [MiB] |   Filesystem Read [MiB] |   Filesystem Write [MiB] |
|:--------------|-------------------:|-------------------:|------------------------:|-------------------------:|
| trino-1-1-1-1 |               2.30 |            2168.83 |                    0.00 |                     2.32 |

### Object Storage I/O: Benchmarking phase: SUT deployment

| DBMS          |   Network Rx [MiB] |   Network Tx [MiB] |   Filesystem Read [MiB] |   Filesystem Write [MiB] |
|:--------------|-------------------:|-------------------:|------------------------:|-------------------------:|
| trino-1-1-1-1 |            1646.72 |               2.83 |                    0.05 |                  1423.04 |
| trino-1-2-1-1 |            1702.98 |               2.82 |                    0.00 |                  1190.63 |

### Application Metrics

#### Loading phase: SUT deployment

| DBMS          |   Queries [queries/s] |   Running Queries [count] |   Queued Queries [count] |   Failed Queries [count] |   Queries Killed for Memory [count] |
|:--------------|----------------------:|--------------------------:|-------------------------:|-------------------------:|------------------------------------:|
| trino-1-1-1-1 |                  0.13 |                      1.00 |                     0.00 |                     0.00 |                                0.00 |

#### Benchmarking phase: SUT deployment

| DBMS          |   Queries [queries/s] |   Running Queries [count] |   Queued Queries [count] |   Failed Queries [count] |   Queries Killed for Memory [count] |
|:--------------|----------------------:|--------------------------:|-------------------------:|-------------------------:|------------------------------------:|
| trino-1-1-1-1 |                  0.37 |                      1.00 |                     0.00 |                     0.00 |                                0.00 |
| trino-1-2-1-1 |                  0.23 |                      1.00 |                     0.00 |                     0.00 |                                0.00 |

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


## Partitions

```bash
bexhoma tpch \
  -dbms Trino \
  -sf 10 \
  -xddl partition_orders=none,year \
  -xddl partition_lineitem=none,year \
  -nc 1 \
  -ne 1 \
  -nlp 1 \
  -xdt \
  -ms $BEXHOMA_MS \
  -lc 16 \
  -lr 64Gi \
  -rc 16 \
  -rr 64Gi \
  -rnn $BEXHOMA_NODE_SUT -rnl $BEXHOMA_NODE_LOAD -rnb $BEXHOMA_NODE_BENCHMARK \
  -ks no \
  run &>$LOG_DIR/docs_tpch_trino_ddl.log
```

The sweep runs every combination, here 4. See [Schema and Scripts](#schema-and-scripts) for all parameters.

<details>
<summary>Show <a href="https://github.com/Beuth-Erdelt/Benchmark-Experiment-Host-Manager/blob/master/logs_tests/docs_tpch_trino_ddl_summary.md" target="_blank" rel="noopener">docs_tpch_trino_ddl.log</a></summary>

```markdown
## Show Summary

### Workload
TPC-H Queries SF=10
* Type: tpch
* Duration: 2055s 
* Code: 1798620585
* This includes the reading queries of TPC-H.
* This experiment compares run time and resource consumption of TPC-H queries in different DBMS.
  * TPC-H (SF=10) data is loaded and benchmark is executed.
  * Query ordering is Q1 - Q22.
  * All instances use the same query parameters.
  * Timeout per query is 1800.
  * DDL parameters: partition_orders=none,year, partition_lineitem=none,year.
  * Load durability is relaxed (-xld; restored after the load).
  * Experiment uses bexhoma version 0.15.0.
  * Experiment is limited to DBMS ['Trino'].
  * Import is handled by 1 processes (pods).
  * Loading is fixed to cl-worker38.
  * Benchmarking is fixed to cl-worker38.
  * SUT is fixed to cl-worker36.
  * Loading is tested with [1] threads, split into [1] pods.
  * Benchmarking is tested with [1] threads, split into [1] pods.
  * Benchmarking is run as [1] times the number of benchmarking pods.
  * Experiment is run once.
  * Maximum DBMS per experiment is 1.
  * Experiment is stopped and removed from the cluster at the first failed test (-ff).
  * Loading is not checked for idleness: that needs monitoring (-m or -mc).
  * SUT requests 16 CPU and 64Gi RAM. CPU limit is 16. RAM limit is 64Gi.
  * Object store is ceph.

### Connections
* trino-1-1-1-1-1 uses docker image trinodb/trino:484
  * RAM:2164173156352
  * CPU:INTEL(R) XEON(R) PLATINUM 8570
  * Cores:224
  * host:6.8.0-147-generic
  * node:cl-worker36
  * disk:750542
  * datadisk:879
  * cpu_list:0-223
  * requests_cpu:16
  * requests_memory:64Gi
  * limits_cpu:16
  * limits_memory:64Gi
  * resources_total: 16.0 CPU, 64.0 GiB RAM requested in 1 pods
    * sut: 1 x, 16.0 CPU, 64.0 GiB RAM
  * load_durability: relaxed
  * eval_parameters
    * code:1798620585
    * ddl_partition_orders:none
    * ddl_partition_lineitem:none
* trino-2-1-1-1-1 uses docker image trinodb/trino:484
  * RAM:2164173156352
  * CPU:INTEL(R) XEON(R) PLATINUM 8570
  * Cores:224
  * host:6.8.0-147-generic
  * node:cl-worker36
  * disk:750538
  * datadisk:879
  * cpu_list:0-223
  * requests_cpu:16
  * requests_memory:64Gi
  * limits_cpu:16
  * limits_memory:64Gi
  * resources_total: 16.0 CPU, 64.0 GiB RAM requested in 1 pods
    * sut: 1 x, 16.0 CPU, 64.0 GiB RAM
  * load_durability: relaxed
  * eval_parameters
    * code:1798620585
    * ddl_partition_orders:none
    * ddl_partition_lineitem:year
* trino-3-1-1-1-1 uses docker image trinodb/trino:484
  * RAM:2164173156352
  * CPU:INTEL(R) XEON(R) PLATINUM 8570
  * Cores:224
  * host:6.8.0-147-generic
  * node:cl-worker36
  * disk:750855
  * datadisk:879
  * cpu_list:0-223
  * requests_cpu:16
  * requests_memory:64Gi
  * limits_cpu:16
  * limits_memory:64Gi
  * resources_total: 16.0 CPU, 64.0 GiB RAM requested in 1 pods
    * sut: 1 x, 16.0 CPU, 64.0 GiB RAM
  * load_durability: relaxed
  * eval_parameters
    * code:1798620585
    * ddl_partition_orders:year
    * ddl_partition_lineitem:none
* trino-4-1-1-1-1 uses docker image trinodb/trino:484
  * RAM:2164173156352
  * CPU:INTEL(R) XEON(R) PLATINUM 8570
  * Cores:224
  * host:6.8.0-147-generic
  * node:cl-worker36
  * disk:751296
  * datadisk:879
  * cpu_list:0-223
  * requests_cpu:16
  * requests_memory:64Gi
  * limits_cpu:16
  * limits_memory:64Gi
  * resources_total: 16.0 CPU, 64.0 GiB RAM requested in 1 pods
    * sut: 1 x, 16.0 CPU, 64.0 GiB RAM
  * load_durability: relaxed
  * eval_parameters
    * code:1798620585
    * ddl_partition_orders:year
    * ddl_partition_lineitem:year

### Object Storage
* Trino-1-1
  * store: ceph
  * source: claim
  * endpoint: rook-ceph-rgw-object-store.rook-ceph.svc:80
  * region: us-east-1
  * path_style: True
  * bucket: bexhoma-91700d71-fe10-4459-a47c-0e30d7809284
  * prefix: data
  * pair: 3e01c4ed9f8245a3
  * reused: False
  * after loading: 99 objects, 2262046209 bytes
* Trino-2-1
  * store: ceph
  * source: claim
  * endpoint: rook-ceph-rgw-object-store.rook-ceph.svc:80
  * region: us-east-1
  * path_style: True
  * bucket: bexhoma-08555393-c60d-4060-a0ae-6565bd91c61f
  * prefix: data
  * pair: c72b397f3268401e
  * reused: False
  * after loading: 95 objects, 2195831470 bytes
* Trino-3-1
  * store: ceph
  * source: claim
  * endpoint: rook-ceph-rgw-object-store.rook-ceph.svc:80
  * region: us-east-1
  * path_style: True
  * bucket: bexhoma-5645bbd9-877a-4c2a-979a-bf750da7ce1c
  * prefix: data
  * pair: b20898411b6c4575
  * reused: False
  * after loading: 100 objects, 2259390612 bytes
* Trino-4-1
  * store: ceph
  * source: claim
  * endpoint: rook-ceph-rgw-object-store.rook-ceph.svc:80
  * region: us-east-1
  * path_style: True
  * bucket: bexhoma-08579085-b6d0-4540-b397-4126d636731c
  * prefix: data
  * pair: 601861df2f7a470a
  * reused: False
  * after loading: 94 objects, 2191545451 bytes

### Ingestion
* Trino-1: 8 of 8 units ok
* Trino-2: 8 of 8 units ok
* Trino-3: 8 of 8 units ok
* Trino-4: 8 of 8 units ok

### SUT Container Restarts
* bexhoma-sut-trino-1-1798620585-76b7fb6cb7-wj4r2: 0
* bexhoma-sut-trino-2-1798620585-569ff5d8c9-sslwt: 0
* bexhoma-sut-trino-3-1798620585-77ccfb4c55-bz95k: 0
* bexhoma-sut-trino-4-1798620585-8d5cc95c7-6htgs: 0

### Workflow

#### Actual

* DBMS Trino-1 - Experiment 1 Client 1: tpch (1 pods)
* DBMS Trino-2 - Experiment 1 Client 1: tpch (1 pods)
* DBMS Trino-3 - Experiment 1 Client 1: tpch (1 pods)
* DBMS Trino-4 - Experiment 1 Client 1: tpch (1 pods)

#### Planned

* DBMS Trino-1 - Experiment 1 Client 1: tpch (1 pods)
* DBMS Trino-2 - Experiment 1 Client 1: tpch (1 pods)
* DBMS Trino-3 - Experiment 1 Client 1: tpch (1 pods)
* DBMS Trino-4 - Experiment 1 Client 1: tpch (1 pods)

### Loading

#### Per Run

| DBMS      |   experiment_run |   SF |   time_load |   time_preload |   time_generate |   time_ingest |   time_postload |   loading_pods |   threads | tenant_id   | type_tenants   |   num_tenants | vol_tenants   |   Throughput [SF/h] | loading_inherited   |
|:----------|-----------------:|-----:|------------:|---------------:|----------------:|--------------:|----------------:|---------------:|----------:|:------------|:---------------|--------------:|:--------------|--------------------:|:--------------------|
| Trino-1-1 |                1 |   10 |       89.00 |          12.00 |            0.00 |         65.00 |           12.00 |              1 |         0 |             | None           |             0 | False         |              404.49 | False               |
| Trino-2-1 |                1 |   10 |       99.00 |          18.00 |            0.00 |         66.00 |           15.00 |              1 |         0 |             | None           |             0 | False         |              363.64 | False               |
| Trino-3-1 |                1 |   10 |       84.00 |          11.00 |            0.00 |         65.00 |            8.00 |              1 |         0 |             | None           |             0 | False         |              428.57 | False               |
| Trino-4-1 |                1 |   10 |       84.00 |          11.00 |            0.00 |         61.00 |           12.00 |              1 |         0 |             | None           |             0 | False         |              428.57 | False               |

### Benchmarking

#### Phase Factors

| phase       | configuration   |
|:------------|:----------------|
| trino-1-1-1 | Trino-1         |
| trino-2-1-1 | Trino-2         |
| trino-3-1-1 | Trino-3         |
| trino-4-1-1 | Trino-4         |

One row per phase, with only the setup that differs between phases; everything else is the same for all phases. Columns are named as in the connection parameters: `pods` is the number of benchmarker pods of the phase, `host_requests_*`/`host_limits_*` are the SUT's resources, `arg_*` its DBMS arguments.

#### Per Connection

| connection      | phase       | job           |   experiment_run |   client |   benchmark_run |   child |    SF |   num_of_queries |   num_of_executions |   time [s] |   Geo Times [s] |   Power@Size [~Q/h] |   Throughput@Size |   tenant_id |
|:----------------|:------------|:--------------|-----------------:|---------:|----------------:|--------:|------:|-----------------:|--------------------:|-----------:|----------------:|--------------------:|------------------:|------------:|
| trino-1-1-1-1-1 | trino-1-1-1 | trino-1-1-1-1 |                1 |        1 |               1 |       1 | 10.00 |               22 |                  22 |          6 |            0.16 |           228637.85 |         132000.00 |          -1 |
| trino-2-1-1-1-1 | trino-2-1-1 | trino-2-1-1-1 |                1 |        1 |               1 |       1 | 10.00 |               22 |                  22 |          7 |            0.13 |           278309.18 |         113142.86 |          -1 |
| trino-3-1-1-1-1 | trino-3-1-1 | trino-3-1-1-1 |                1 |        1 |               1 |       1 | 10.00 |               22 |                  22 |          5 |            0.14 |           262494.83 |         158400.00 |          -1 |
| trino-4-1-1-1-1 | trino-4-1-1 | trino-4-1-1-1 |                1 |        1 |               1 |       1 | 10.00 |               22 |                  22 |          7 |            0.14 |           260433.50 |         113142.86 |          -1 |

#### Per Phase

| DBMS        | phase       |   experiment_run |   client |   benchmark_run |   pod_count |    SF |   num_of_queries |   num_of_executions |   time [s] |   Geo Times [s] |   Power@Size [~Q/h] |   Throughput@Size |   tenant_id |
|:------------|:------------|-----------------:|---------:|----------------:|------------:|------:|-----------------:|--------------------:|-----------:|----------------:|--------------------:|------------------:|------------:|
| trino-1-1-1 | trino-1-1-1 |                1 |        1 |               1 |           1 | 10.00 |               22 |                  22 |          6 |            0.16 |           228637.85 |         132000.00 |          -1 |
| trino-2-1-1 | trino-2-1-1 |                1 |        1 |               1 |           1 | 10.00 |               22 |                  22 |          7 |            0.13 |           278309.18 |         113142.86 |          -1 |
| trino-3-1-1 | trino-3-1-1 |                1 |        1 |               1 |           1 | 10.00 |               22 |                  22 |          5 |            0.14 |           262494.83 |         158400.00 |          -1 |
| trino-4-1-1 | trino-4-1-1 |                1 |        1 |               1 |           1 | 10.00 |               22 |                  22 |          7 |            0.14 |           260433.50 |         113142.86 |          -1 |

#### Query Completion per Phase

| phase       |   pods | Pricing Summary Report (TPC-H Q1)   | Minimum Cost Supplier Query (TPC-H Q2)   | Shipping Priority (TPC-H Q3)   | Order Priority Checking Query (TPC-H Q4)   | Local Supplier Volume (TPC-H Q5)   | Forecasting Revenue Change (TPC-H Q6)   | Volume Shipping Query (TPC-H Q7)   | National Market Share (TPC-H Q8)   | Product Type Profit Measure (TPC-H Q9)   | Returned Item Reporting Query (TPC-H Q10)   | Important Stock Identification (TPC-H Q11)   | Shipping Modes and Order Priority (TPC-H Q12)   | Customer Distribution (TPC-H Q13)   | Promotion Effect Query (TPC-H Q14)   | Top Supplier Query (TPC-H Q15)   | Parts/Supplier Relationship (TPC-H Q16)   | Small-Quantity-Order Revenue (TPC-H Q17)   | Large Volume Customer (TPC-H Q18)   | Discounted Revenue (TPC-H Q19)   | Potential Part Promotion (TPC-H Q20)   | Suppliers Who Kept Orders Waiting Query (TPC-H Q21)   | Global Sales Opportunity Query (TPC-H Q22)   | complete   |
|:------------|-------:|:------------------------------------|:-----------------------------------------|:-------------------------------|:-------------------------------------------|:-----------------------------------|:----------------------------------------|:-----------------------------------|:-----------------------------------|:-----------------------------------------|:--------------------------------------------|:---------------------------------------------|:------------------------------------------------|:------------------------------------|:-------------------------------------|:---------------------------------|:------------------------------------------|:-------------------------------------------|:------------------------------------|:---------------------------------|:---------------------------------------|:------------------------------------------------------|:---------------------------------------------|:-----------|
| trino-1-1-1 |      1 | 1/1                                 | 1/1                                      | 1/1                            | 1/1                                        | 1/1                                | 1/1                                     | 1/1                                | 1/1                                | 1/1                                      | 1/1                                         | 1/1                                          | 1/1                                             | 1/1                                 | 1/1                                  | 1/1                              | 1/1                                       | 1/1                                        | 1/1                                 | 1/1                              | 1/1                                    | 1/1                                                   | 1/1                                          | yes        |
| trino-2-1-1 |      1 | 1/1                                 | 1/1                                      | 1/1                            | 1/1                                        | 1/1                                | 1/1                                     | 1/1                                | 1/1                                | 1/1                                      | 1/1                                         | 1/1                                          | 1/1                                             | 1/1                                 | 1/1                                  | 1/1                              | 1/1                                       | 1/1                                        | 1/1                                 | 1/1                              | 1/1                                    | 1/1                                                   | 1/1                                          | yes        |
| trino-3-1-1 |      1 | 1/1                                 | 1/1                                      | 1/1                            | 1/1                                        | 1/1                                | 1/1                                     | 1/1                                | 1/1                                | 1/1                                      | 1/1                                         | 1/1                                          | 1/1                                             | 1/1                                 | 1/1                                  | 1/1                              | 1/1                                       | 1/1                                        | 1/1                                 | 1/1                              | 1/1                                    | 1/1                                                   | 1/1                                          | yes        |
| trino-4-1-1 |      1 | 1/1                                 | 1/1                                      | 1/1                            | 1/1                                        | 1/1                                | 1/1                                     | 1/1                                | 1/1                                | 1/1                                      | 1/1                                         | 1/1                                          | 1/1                                             | 1/1                                 | 1/1                                  | 1/1                              | 1/1                                       | 1/1                                        | 1/1                                 | 1/1                              | 1/1                                    | 1/1                                                   | 1/1                                          | yes        |

Pods that completed each query, out of the pods the phase ran (`completed/pods`). Counted per phase, so a failure in one phase does not change another phase's row. `complete` = every pod completed every active query.

### Latency of Timer Execution [ms]
| Queries                                             |   trino-1-1-1-1-1 |   trino-2-1-1-1-1 |   trino-3-1-1-1-1 |   trino-4-1-1-1-1 |
|:----------------------------------------------------|------------------:|------------------:|------------------:|------------------:|
| Pricing Summary Report (TPC-H Q1)                   |            386.25 |            410.59 |            681.48 |            433.74 |
| Minimum Cost Supplier Query (TPC-H Q2)              |            331.32 |            246.97 |            352.34 |            272.09 |
| Shipping Priority (TPC-H Q3)                        |            154.74 |            106.79 |            123.73 |            112.81 |
| Order Priority Checking Query (TPC-H Q4)            |            143.35 |            225.04 |            108.23 |            100.39 |
| Local Supplier Volume (TPC-H Q5)                    |            238.85 |            220.39 |            178.49 |            164.57 |
| Forecasting Revenue Change (TPC-H Q6)               |            188.05 |            102.49 |             70.13 |             66.06 |
| Volume Shipping Query (TPC-H Q7)                    |            280.27 |            243.15 |            171.20 |            167.26 |
| National Market Share (TPC-H Q8)                    |            287.28 |            280.01 |            225.30 |            203.33 |
| Product Type Profit Measure (TPC-H Q9)              |            159.92 |            119.92 |            148.09 |            133.00 |
| Returned Item Reporting Query (TPC-H Q10)           |            149.00 |             93.75 |            114.11 |            116.32 |
| Important Stock Identification (TPC-H Q11)          |            147.09 |            118.19 |            118.50 |            131.27 |
| Shipping Modes and Order Priority (TPC-H Q12)       |            106.90 |             95.23 |            101.73 |             98.26 |
| Customer Distribution (TPC-H Q13)                   |             76.55 |             62.99 |             71.26 |             77.86 |
| Promotion Effect Query (TPC-H Q14)                  |             90.78 |             75.96 |             89.79 |             86.91 |
| Top Supplier Query (TPC-H Q15)                      |            131.96 |             82.57 |            103.34 |             93.45 |
| Parts/Supplier Relationship (TPC-H Q16)             |            154.70 |             99.41 |            117.99 |            108.50 |
| Small-Quantity-Order Revenue (TPC-H Q17)            |            107.33 |             76.69 |             92.70 |             92.61 |
| Large Volume Customer (TPC-H Q18)                   |            115.01 |             94.67 |            103.60 |            115.48 |
| Discounted Revenue (TPC-H Q19)                      |             97.84 |             72.43 |             85.68 |            159.01 |
| Potential Part Promotion (TPC-H Q20)                |            208.86 |            175.86 |            187.62 |            386.51 |
| Suppliers Who Kept Orders Waiting Query (TPC-H Q21) |            155.81 |            179.29 |            176.69 |            271.87 |
| Global Sales Opportunity Query (TPC-H Q22)          |            101.40 |             93.17 |            154.87 |            102.55 |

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


## Refresh Stream

```bash
bexhoma tpch \
  -dbms Trino \
  -sf 1 \
  -ne 3 \
  -xrs 3 \
  -nlp 1 \
  -xdt \
  -ms $BEXHOMA_MS \
  -lc 16 \
  -lr 64Gi \
  -rc 16 \
  -rr 64Gi \
  -rnn $BEXHOMA_NODE_SUT -rnl $BEXHOMA_NODE_LOAD -rnb $BEXHOMA_NODE_BENCHMARK \
  -ks no \
  run &>$LOG_DIR/docs_tpch_trino_refresh.log
```

The refresh stream inserts and deletes rows with SQL, one statement and one commit per table and batch.
Iceberg writes new files for each and keeps the old ones, as they belong to earlier snapshots: the bucket grows, and later queries read more files.

<details>
<summary>Show <a href="https://github.com/Beuth-Erdelt/Benchmark-Experiment-Host-Manager/blob/master/logs_tests/docs_tpch_trino_refresh_summary.md" target="_blank" rel="noopener">docs_tpch_trino_refresh.log</a></summary>

```markdown
## Show Summary

### Workload
TPC-H Queries SF=1
* Type: tpch
* Duration: 539s 
* Code: 1798620975
* This includes the reading queries of TPC-H.
* This experiment compares run time and resource consumption of TPC-H queries in different DBMS.
  * TPC-H (SF=1) data is loaded and benchmark is executed.
  * Query ordering is Q1 - Q22.
  * All instances use the same query parameters.
  * Timeout per query is 1800.
  * A TPC-H refresh stream (RF1+RF2) runs in parallel, with 3 pair(s) applied per round.
  * Load durability is relaxed (-xld; restored after the load).
  * Experiment uses bexhoma version 0.15.0.
  * Experiment is limited to DBMS ['Trino'].
  * Import is handled by 1 processes (pods).
  * Loading is fixed to cl-worker38.
  * Benchmarking is fixed to cl-worker38.
  * SUT is fixed to cl-worker36.
  * Loading is tested with [1] threads, split into [1] pods.
  * Benchmarking is tested with [1] threads, split into [1] pods.
  * Benchmarking is run as [3] times the number of benchmarking pods.
  * Experiment is run once.
  * Maximum DBMS per experiment is 1.
  * Experiment is stopped and removed from the cluster at the first failed test (-ff).
  * Loading is not checked for idleness: that needs monitoring (-m or -mc).
  * SUT requests 16 CPU and 64Gi RAM. CPU limit is 16. RAM limit is 64Gi.
  * Object store is ceph.

### Connections
* trino-1-1-1-1-1 uses docker image trinodb/trino:484
  * RAM:2164173156352
  * CPU:INTEL(R) XEON(R) PLATINUM 8570
  * Cores:224
  * host:6.8.0-147-generic
  * node:cl-worker36
  * disk:750590
  * datadisk:878
  * cpu_list:0-223
  * requests_cpu:16
  * requests_memory:64Gi
  * limits_cpu:16
  * limits_memory:64Gi
  * resources_total: 16.0 CPU, 64.0 GiB RAM requested in 1 pods
    * sut: 1 x, 16.0 CPU, 64.0 GiB RAM
  * load_durability: relaxed
  * eval_parameters
    * code:1798620975
* trino-1-1-1-1-2 uses docker image trinodb/trino:484
  * RAM:2164173156352
  * CPU:INTEL(R) XEON(R) PLATINUM 8570
  * Cores:224
  * host:6.8.0-147-generic
  * node:cl-worker36
  * disk:750590
  * datadisk:878
  * cpu_list:0-223
  * requests_cpu:16
  * requests_memory:64Gi
  * limits_cpu:16
  * limits_memory:64Gi
  * resources_total: 16.0 CPU, 64.0 GiB RAM requested in 1 pods
    * sut: 1 x, 16.0 CPU, 64.0 GiB RAM
  * load_durability: relaxed
  * eval_parameters
    * code:1798620975
* trino-1-1-1-1-3 uses docker image trinodb/trino:484
  * RAM:2164173156352
  * CPU:INTEL(R) XEON(R) PLATINUM 8570
  * Cores:224
  * host:6.8.0-147-generic
  * node:cl-worker36
  * disk:750590
  * datadisk:878
  * cpu_list:0-223
  * requests_cpu:16
  * requests_memory:64Gi
  * limits_cpu:16
  * limits_memory:64Gi
  * resources_total: 16.0 CPU, 64.0 GiB RAM requested in 1 pods
    * sut: 1 x, 16.0 CPU, 64.0 GiB RAM
  * load_durability: relaxed
  * eval_parameters
    * code:1798620975

### Object Storage
* Trino-1-1
  * store: ceph
  * source: claim
  * endpoint: rook-ceph-rgw-object-store.rook-ceph.svc:80
  * region: us-east-1
  * path_style: True
  * bucket: bexhoma-a3999f24-ed22-47f3-83df-01665a0b7181
  * prefix: data
  * pair: 481e5edcd48f463f
  * reused: False
  * after loading: 63 objects, 220378784 bytes

### Ingestion
* Trino-1: 8 of 8 units ok

### SUT Container Restarts
* bexhoma-sut-trino-1-1798620975-64856845c9-h7x4m: 0

### Workflow

#### Actual

* DBMS Trino-1 - Experiment 1 Client 1: tpch (3 pods), tpch_refresh (1 pods)

#### Planned

* DBMS Trino-1 - Experiment 1 Client 1: tpch (3 pods), tpch_refresh (1 pods)

### Loading

#### Per Run

| DBMS      |   experiment_run |   SF |   time_load |   time_preload |   time_generate |   time_ingest |   time_postload |   loading_pods |   threads | tenant_id   | type_tenants   |   num_tenants | vol_tenants   |   Throughput [SF/h] | loading_inherited   |
|:----------|-----------------:|-----:|------------:|---------------:|----------------:|--------------:|----------------:|---------------:|----------:|:------------|:---------------|--------------:|:--------------|--------------------:|:--------------------|
| Trino-1-1 |                1 |    1 |       58.00 |          15.00 |            0.00 |         32.00 |           11.00 |              1 |         0 |             | None           |             0 | False         |               62.07 | False               |

### Benchmarking

#### Phase Factors

| phase       | configuration   |
|:------------|:----------------|
| trino-1-1-1 | Trino-1         |

One row per phase, with only the setup that differs between phases; everything else is the same for all phases. Columns are named as in the connection parameters: `pods` is the number of benchmarker pods of the phase, `host_requests_*`/`host_limits_*` are the SUT's resources, `arg_*` its DBMS arguments.

#### Per Connection

| connection      | phase       | job           |   experiment_run |   client |   benchmark_run |   child |   SF |   num_of_queries |   num_of_executions |   time [s] |   Geo Times [s] |   Power@Size [~Q/h] |   Throughput@Size |   tenant_id |
|:----------------|:------------|:--------------|-----------------:|---------:|----------------:|--------:|-----:|-----------------:|--------------------:|-----------:|----------------:|--------------------:|------------------:|------------:|
| trino-1-1-1-1-1 | trino-1-1-1 | trino-1-1-1-1 |                1 |        1 |               1 |       1 | 1.00 |               22 |                  22 |          7 |            0.16 |            23052.76 |          11314.29 |          -1 |
| trino-1-1-1-1-2 | trino-1-1-1 | trino-1-1-1-1 |                1 |        1 |               1 |       2 | 1.00 |               22 |                  22 |          7 |            0.15 |            23589.99 |          11314.29 |          -1 |
| trino-1-1-1-1-3 | trino-1-1-1 | trino-1-1-1-1 |                1 |        1 |               1 |       3 | 1.00 |               22 |                  22 |          6 |            0.15 |            23260.41 |          13200.00 |          -1 |

#### Per Phase

| DBMS        | phase       |   experiment_run |   client |   benchmark_run |   pod_count |   SF |   num_of_queries |   num_of_executions |   time [s] |   Geo Times [s] |   Power@Size [~Q/h] |   Throughput@Size |   tenant_id |
|:------------|:------------|-----------------:|---------:|----------------:|------------:|-----:|-----------------:|--------------------:|-----------:|----------------:|--------------------:|------------------:|------------:|
| trino-1-1-1 | trino-1-1-1 |                1 |        1 |               1 |           3 | 1.00 |               66 |                  66 |          7 |            0.15 |            23300.01 |          33942.86 |          -1 |

#### Query Completion per Phase

| phase       |   pods | Pricing Summary Report (TPC-H Q1)   | Minimum Cost Supplier Query (TPC-H Q2)   | Shipping Priority (TPC-H Q3)   | Order Priority Checking Query (TPC-H Q4)   | Local Supplier Volume (TPC-H Q5)   | Forecasting Revenue Change (TPC-H Q6)   | Volume Shipping Query (TPC-H Q7)   | National Market Share (TPC-H Q8)   | Product Type Profit Measure (TPC-H Q9)   | Returned Item Reporting Query (TPC-H Q10)   | Important Stock Identification (TPC-H Q11)   | Shipping Modes and Order Priority (TPC-H Q12)   | Customer Distribution (TPC-H Q13)   | Promotion Effect Query (TPC-H Q14)   | Top Supplier Query (TPC-H Q15)   | Parts/Supplier Relationship (TPC-H Q16)   | Small-Quantity-Order Revenue (TPC-H Q17)   | Large Volume Customer (TPC-H Q18)   | Discounted Revenue (TPC-H Q19)   | Potential Part Promotion (TPC-H Q20)   | Suppliers Who Kept Orders Waiting Query (TPC-H Q21)   | Global Sales Opportunity Query (TPC-H Q22)   | complete   |
|:------------|-------:|:------------------------------------|:-----------------------------------------|:-------------------------------|:-------------------------------------------|:-----------------------------------|:----------------------------------------|:-----------------------------------|:-----------------------------------|:-----------------------------------------|:--------------------------------------------|:---------------------------------------------|:------------------------------------------------|:------------------------------------|:-------------------------------------|:---------------------------------|:------------------------------------------|:-------------------------------------------|:------------------------------------|:---------------------------------|:---------------------------------------|:------------------------------------------------------|:---------------------------------------------|:-----------|
| trino-1-1-1 |      3 | 3/3                                 | 3/3                                      | 3/3                            | 3/3                                        | 3/3                                | 3/3                                     | 3/3                                | 3/3                                | 3/3                                      | 3/3                                         | 3/3                                          | 3/3                                             | 3/3                                 | 3/3                                  | 3/3                              | 3/3                                       | 3/3                                        | 3/3                                 | 3/3                              | 3/3                                    | 3/3                                                   | 3/3                                          | yes        |

Pods that completed each query, out of the pods the phase ran (`completed/pods`). Counted per phase, so a failure in one phase does not change another phase's row. `complete` = every pod completed every active query.

### tpch_refresh

| connection      | phase       | job           |   experiment_run |   client |   benchmark_run |   pod_count | benchmark_begin     | benchmark_end       |   benchmark_duration |
|:----------------|:------------|:--------------|-----------------:|---------:|----------------:|------------:|:--------------------|:--------------------|---------------------:|
| trino-1-1-1-2-1 | trino-1-1-1 | trino-1-1-1-2 |                1 |        1 |               2 |           1 | 2026-12-30 10:02:45 | 2026-12-30 10:03:32 |                   47 |

### Latency of Timer Execution [ms]
| Queries                                             |   trino-1-1-1-1-1 |   trino-1-1-1-1-2 |   trino-1-1-1-1-3 |
|:----------------------------------------------------|------------------:|------------------:|------------------:|
| Pricing Summary Report (TPC-H Q1)                   |            539.63 |            593.83 |            462.67 |
| Minimum Cost Supplier Query (TPC-H Q2)              |            378.73 |            445.98 |            377.44 |
| Shipping Priority (TPC-H Q3)                        |            242.10 |            235.80 |            234.73 |
| Order Priority Checking Query (TPC-H Q4)            |            132.16 |            133.86 |            131.91 |
| Local Supplier Volume (TPC-H Q5)                    |            255.31 |            260.94 |            209.00 |
| Forecasting Revenue Change (TPC-H Q6)               |            103.82 |            102.86 |            130.02 |
| Volume Shipping Query (TPC-H Q7)                    |            201.26 |            208.56 |            201.66 |
| National Market Share (TPC-H Q8)                    |            248.39 |            231.42 |            245.94 |
| Product Type Profit Measure (TPC-H Q9)              |            154.04 |            132.99 |            167.49 |
| Returned Item Reporting Query (TPC-H Q10)           |            111.08 |            100.29 |            109.86 |
| Important Stock Identification (TPC-H Q11)          |            148.64 |            157.23 |            138.14 |
| Shipping Modes and Order Priority (TPC-H Q12)       |            135.01 |            107.16 |            139.12 |
| Customer Distribution (TPC-H Q13)                   |             82.41 |             84.51 |             71.95 |
| Promotion Effect Query (TPC-H Q14)                  |             90.12 |             87.95 |            100.22 |
| Top Supplier Query (TPC-H Q15)                      |            147.96 |            153.55 |            165.15 |
| Parts/Supplier Relationship (TPC-H Q16)             |            164.27 |            119.08 |            146.31 |
| Small-Quantity-Order Revenue (TPC-H Q17)            |            126.05 |            125.09 |            124.94 |
| Large Volume Customer (TPC-H Q18)                   |            139.70 |            133.88 |            134.96 |
| Discounted Revenue (TPC-H Q19)                      |             73.63 |             74.38 |             72.71 |
| Potential Part Promotion (TPC-H Q20)                |            150.35 |            152.69 |            160.25 |
| Suppliers Who Kept Orders Waiting Query (TPC-H Q21) |            139.12 |            135.63 |            132.77 |
| Global Sales Opportunity Query (TPC-H Q22)          |            124.56 |            128.11 |            127.20 |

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
  -dbms Trino \
  -sf 3 \
  -nc 1 \
  -ne 1 \
  -nlp 1 \
  -xdt \
  -m \
  -ma \
  -ms $BEXHOMA_MS \
  -lc 16 \
  -lr 64Gi \
  -rc 16 \
  -rr 64Gi \
  -rsr \
  -rst $BEXHOMA_STORAGE_CLASS \
  -rnn $BEXHOMA_NODE_SUT -rnl $BEXHOMA_NODE_LOAD -rnb $BEXHOMA_NODE_BENCHMARK \
  -ks no \
  run &>$LOG_DIR/docs_tpcds_trino.log
```

The data differs from that of the other DBMS in one respect, see [Loading](#loading).

<details>
<summary>Show <a href="https://github.com/Beuth-Erdelt/Benchmark-Experiment-Host-Manager/blob/master/logs_tests/docs_tpcds_trino_summary.md" target="_blank" rel="noopener">docs_tpcds_trino.log</a></summary>

```markdown
## Show Summary

### Workload
TPC-DS Queries SF=3
* Type: tpcds
* Duration: 806s 
* Code: 1798621537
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
  * Experiment is limited to DBMS ['Trino'].
  * Import is handled by 1 processes (pods).
  * Loading is fixed to cl-worker38.
  * Benchmarking is fixed to cl-worker38.
  * SUT is fixed to cl-worker36.
  * Loading is tested with [1] threads, split into [1] pods.
  * Benchmarking is tested with [1] threads, split into [1] pods.
  * Benchmarking is run as [1] times the number of benchmarking pods.
  * Experiment is run once.
  * Maximum DBMS per experiment is 1.
  * Experiment is stopped and removed from the cluster at the first failed test (-ff).
  * Loading of a configuration is aborted when its SUT and loading pods stay idle (below 0.05 CPUs) for 15 minutes.
  * SUT requests 16 CPU and 64Gi RAM. CPU limit is 16. RAM limit is 64Gi.
  * Object store is ceph.

### Connections
* trino-1-1-1-1-1 uses docker image trinodb/trino:484
  * RAM:2164173156352
  * CPU:INTEL(R) XEON(R) PLATINUM 8570
  * Cores:224
  * host:6.8.0-147-generic
  * node:cl-worker36
  * disk:752278
  * datadisk:880
  * cpu_list:0-223
  * requests_cpu:16
  * requests_memory:64Gi
  * limits_cpu:16
  * limits_memory:64Gi
  * resources_total: 16.0 CPU, 64.0 GiB RAM requested in 1 pods
    * sut: 1 x, 16.0 CPU, 64.0 GiB RAM
  * load_durability: relaxed
  * eval_parameters
    * code:1798621537

### Object Storage
* Trino-1-1
  * store: ceph
  * source: claim
  * endpoint: rook-ceph-rgw-object-store.rook-ceph.svc:80
  * region: us-east-1
  * path_style: True
  * bucket: bexhoma-db1bc65c-231b-4e2e-b270-5c47e4ef977f
  * prefix: data
  * pair: b56949659a8d418e
  * reused: False
  * after loading: 179 objects, 802571324 bytes

### Ingestion
* Trino-1: 25 of 25 units ok

### SUT Container Restarts
* bexhoma-sut-trino-1-1798621537-7d484ff97b-c2d4r: 0

### Workflow

#### Actual

* DBMS Trino-1 - Experiment 1 Client 1: tpcds (1 pods)

#### Planned

* DBMS Trino-1 - Experiment 1 Client 1: tpcds (1 pods)

### Loading

#### Per Run

| DBMS      |   experiment_run |   SF |   time_load |   time_preload |   time_generate |   time_ingest |   time_postload |   loading_pods |   threads | tenant_id   | type_tenants   |   num_tenants | vol_tenants   |   Throughput [SF/h] | loading_inherited   |
|:----------|-----------------:|-----:|------------:|---------------:|----------------:|--------------:|----------------:|---------------:|----------:|:------------|:---------------|--------------:|:--------------|--------------------:|:--------------------|
| Trino-1-1 |                1 |    3 |      275.00 |          23.00 |            0.00 |        238.00 |           14.00 |              1 |         0 |             | None           |             0 | False         |               39.27 | False               |

### Benchmarking

#### Phase Factors

| phase       | configuration   |
|:------------|:----------------|
| trino-1-1-1 | Trino-1         |

One row per phase, with only the setup that differs between phases; everything else is the same for all phases. Columns are named as in the connection parameters: `pods` is the number of benchmarker pods of the phase, `host_requests_*`/`host_limits_*` are the SUT's resources, `arg_*` its DBMS arguments.

#### Per Connection

| connection      | phase       | job           |   experiment_run |   client |   benchmark_run |   child |   SF |   num_of_queries |   num_of_executions |   time [s] |   Geo Times [s] |   Power@Size [~Q/h] |   Throughput@Size |   tenant_id |
|:----------------|:------------|:--------------|-----------------:|---------:|----------------:|--------:|-----:|-----------------:|--------------------:|-----------:|----------------:|--------------------:|------------------:|------------:|
| trino-1-1-1-1-1 | trino-1-1-1 | trino-1-1-1-1 |                1 |        1 |               1 |       1 | 3.00 |               99 |                  99 |        127 |            0.91 |            81731.58 |           8418.90 |          -1 |

#### Per Phase

| DBMS        | phase       |   experiment_run |   client |   benchmark_run |   pod_count |   SF |   num_of_queries |   num_of_executions |   time [s] |   Geo Times [s] |   Power@Size [~Q/h] |   Throughput@Size |   tenant_id |
|:------------|:------------|-----------------:|---------:|----------------:|------------:|-----:|-----------------:|--------------------:|-----------:|----------------:|--------------------:|------------------:|------------:|
| trino-1-1-1 | trino-1-1-1 |                1 |        1 |               1 |           1 | 3.00 |               99 |                  99 |        127 |            0.91 |            81731.58 |           8418.90 |          -1 |

#### Query Completion per Phase

| phase       |   pods | TPC-DS Q1   | TPC-DS Q2   | TPC-DS Q3   | TPC-DS Q4   | TPC-DS Q5   | TPC-DS Q6   | TPC-DS Q7   | TPC-DS Q8   | TPC-DS Q9   | TPC-DS Q10   | TPC-DS Q11   | TPC-DS Q12   | TPC-DS Q13   | TPC-DS Q14a+b   | TPC-DS Q15   | TPC-DS Q16   | TPC-DS Q17   | TPC-DS Q18   | TPC-DS Q19   | TPC-DS Q20   | TPC-DS Q21   | TPC-DS Q22   | TPC-DS Q23a+b   | TPC-DS Q24a+b   | TPC-DS Q25   | TPC-DS Q26   | TPC-DS Q27   | TPC-DS Q28   | TPC-DS Q29   | TPC-DS Q30   | TPC-DS Q31   | TPC-DS Q32   | TPC-DS Q33   | TPC-DS Q34   | TPC-DS Q35   | TPC-DS Q36   | TPC-DS Q37   | TPC-DS Q38   | TPC-DS Q39a+b   | TPC-DS Q40   | TPC-DS Q41   | TPC-DS Q42   | TPC-DS Q43   | TPC-DS Q44   | TPC-DS Q45   | TPC-DS Q46   | TPC-DS Q47   | TPC-DS Q48   | TPC-DS Q49   | TPC-DS Q50   | TPC-DS Q51   | TPC-DS Q52   | TPC-DS Q53   | TPC-DS Q54   | TPC-DS Q55   | TPC-DS Q56   | TPC-DS Q57   | TPC-DS Q58   | TPC-DS Q59   | TPC-DS Q60   | TPC-DS Q61   | TPC-DS Q62   | TPC-DS Q63   | TPC-DS Q64   | TPC-DS Q65   | TPC-DS Q66   | TPC-DS Q67   | TPC-DS Q68   | TPC-DS Q69   | TPC-DS Q70   | TPC-DS Q71   | TPC-DS Q72   | TPC-DS Q73   | TPC-DS Q74   | TPC-DS Q75   | TPC-DS Q76   | TPC-DS Q77   | TPC-DS Q78   | TPC-DS Q79   | TPC-DS Q80   | TPC-DS Q81   | TPC-DS Q82   | TPC-DS Q83   | TPC-DS Q84   | TPC-DS Q85   | TPC-DS Q86   | TPC-DS Q87   | TPC-DS Q88   | TPC-DS Q89   | TPC-DS Q90   | TPC-DS Q91   | TPC-DS Q92   | TPC-DS Q93   | TPC-DS Q94   | TPC-DS Q95   | TPC-DS Q96   | TPC-DS Q97   | TPC-DS Q98   | TPC-DS Q99   | complete   |
|:------------|-------:|:------------|:------------|:------------|:------------|:------------|:------------|:------------|:------------|:------------|:-------------|:-------------|:-------------|:-------------|:----------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:----------------|:----------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:----------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-----------|
| trino-1-1-1 |      1 | 1/1         | 1/1         | 1/1         | 1/1         | 1/1         | 1/1         | 1/1         | 1/1         | 1/1         | 1/1          | 1/1          | 1/1          | 1/1          | 1/1             | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1             | 1/1             | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1             | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | yes        |

Pods that completed each query, out of the pods the phase ran (`completed/pods`). Counted per phase, so a failure in one phase does not change another phase's row. `complete` = every pod completed every active query.

### Latency of Timer Execution [ms]
| Queries       |   trino-1-1-1-1-1 |
|:--------------|------------------:|
| TPC-DS Q1     |            605.76 |
| TPC-DS Q2     |            182.57 |
| TPC-DS Q3     |             81.36 |
| TPC-DS Q4     |            482.60 |
| TPC-DS Q5     |            273.79 |
| TPC-DS Q6     |            133.73 |
| TPC-DS Q7     |            103.64 |
| TPC-DS Q8     |            169.91 |
| TPC-DS Q9     |            251.89 |
| TPC-DS Q10    |            182.02 |
| TPC-DS Q11    |            164.54 |
| TPC-DS Q12    |            102.86 |
| TPC-DS Q13    |            115.34 |
| TPC-DS Q14a+b |           1077.42 |
| TPC-DS Q15    |             91.68 |
| TPC-DS Q16    |            168.90 |
| TPC-DS Q17    |            159.99 |
| TPC-DS Q18    |            143.47 |
| TPC-DS Q19    |            259.22 |
| TPC-DS Q20    |             78.63 |
| TPC-DS Q21    |             98.73 |
| TPC-DS Q22    |             78.64 |
| TPC-DS Q23a+b |            601.22 |
| TPC-DS Q24a+b |            483.97 |
| TPC-DS Q25    |            131.54 |
| TPC-DS Q26    |             93.49 |
| TPC-DS Q27    |            100.05 |
| TPC-DS Q28    |            117.48 |
| TPC-DS Q29    |            151.38 |
| TPC-DS Q30    |            103.70 |
| TPC-DS Q31    |            443.78 |
| TPC-DS Q32    |             82.96 |
| TPC-DS Q33    |            140.12 |
| TPC-DS Q34    |             93.12 |
| TPC-DS Q35    |            122.83 |
| TPC-DS Q36    |             82.43 |
| TPC-DS Q37    |             71.38 |
| TPC-DS Q38    |            197.71 |
| TPC-DS Q39a+b |            220.25 |
| TPC-DS Q40    |             80.88 |
| TPC-DS Q41    |            109.99 |
| TPC-DS Q42    |             51.09 |
| TPC-DS Q43    |             63.07 |
| TPC-DS Q44    |             93.42 |
| TPC-DS Q45    |             94.73 |
| TPC-DS Q46    |            108.85 |
| TPC-DS Q47    |            146.47 |
| TPC-DS Q48    |             97.07 |
| TPC-DS Q49    |            197.05 |
| TPC-DS Q50    |             94.65 |
| TPC-DS Q51    |            100.92 |
| TPC-DS Q52    |             63.35 |
| TPC-DS Q53    |             93.00 |
| TPC-DS Q54    |            178.35 |
| TPC-DS Q55    |             65.70 |
| TPC-DS Q56    |            331.54 |
| TPC-DS Q57    |            204.48 |
| TPC-DS Q58    |            211.40 |
| TPC-DS Q59    |            204.70 |
| TPC-DS Q60    |            138.81 |
| TPC-DS Q61    |            124.26 |
| TPC-DS Q62    |             85.32 |
| TPC-DS Q63    |             78.71 |
| TPC-DS Q64    |            570.36 |
| TPC-DS Q65    |             79.19 |
| TPC-DS Q66    |            163.56 |
| TPC-DS Q67    |             74.91 |
| TPC-DS Q68    |             92.03 |
| TPC-DS Q69    |            148.76 |
| TPC-DS Q70    |            111.31 |
| TPC-DS Q71    |             91.92 |
| TPC-DS Q72    |            160.11 |
| TPC-DS Q73    |             87.63 |
| TPC-DS Q74    |            137.97 |
| TPC-DS Q75    |            250.06 |
| TPC-DS Q76    |            182.60 |
| TPC-DS Q77    |            135.59 |
| TPC-DS Q78    |            166.82 |
| TPC-DS Q79    |             94.82 |
| TPC-DS Q80    |            203.23 |
| TPC-DS Q81    |            100.58 |
| TPC-DS Q82    |            116.94 |
| TPC-DS Q83    |            129.28 |
| TPC-DS Q84    |             70.93 |
| TPC-DS Q85    |            120.05 |
| TPC-DS Q86    |             56.18 |
| TPC-DS Q87    |            107.68 |
| TPC-DS Q88    |            241.94 |
| TPC-DS Q89    |             91.53 |
| TPC-DS Q90    |             98.10 |
| TPC-DS Q91    |            185.54 |
| TPC-DS Q92    |             86.14 |
| TPC-DS Q93    |             71.39 |
| TPC-DS Q94    |            122.21 |
| TPC-DS Q95    |            145.89 |
| TPC-DS Q96    |             75.78 |
| TPC-DS Q97    |             68.38 |
| TPC-DS Q98    |             69.75 |
| TPC-DS Q99    |             97.80 |

### Errors (failed queries)

No errors

### Warnings (result mismatch)

No warnings

### Monitoring

### Loading phase: SUT deployment

| DBMS          |   CPU [CPUs] |   Max CPU |   Max RAM [Gb] |   Max RAM Cached [Gb] |
|:--------------|-------------:|----------:|---------------:|----------------------:|
| trino-1-1-1-1 |       406.31 |      2.79 |          18.61 |                 18.61 |

### Benchmarking phase: SUT deployment

| DBMS          |   CPU [CPUs] |   Max CPU |   Max RAM [Gb] |   Max RAM Cached [Gb] |
|:--------------|-------------:|----------:|---------------:|----------------------:|
| trino-1-1-1-1 |       574.44 |      7.34 |          21.57 |                 21.57 |

### Object Storage I/O: Loading phase: SUT deployment

| DBMS          |   Network Rx [MiB] |   Network Tx [MiB] |   Filesystem Read [MiB] |   Filesystem Write [MiB] |
|:--------------|-------------------:|-------------------:|------------------------:|-------------------------:|
| trino-1-1-1-1 |               1.98 |             770.10 |                    0.00 |                     3.23 |

### Object Storage I/O: Benchmarking phase: SUT deployment

| DBMS          |   Network Rx [MiB] |   Network Tx [MiB] |   Filesystem Read [MiB] |   Filesystem Write [MiB] |
|:--------------|-------------------:|-------------------:|------------------------:|-------------------------:|
| trino-1-1-1-1 |            4275.37 |               6.61 |                    0.00 |                     1.95 |

### Application Metrics

#### Loading phase: SUT deployment

| DBMS          |   Queries [queries/s] |   Running Queries [count] |   Queued Queries [count] |   Failed Queries [count] |   Queries Killed for Memory [count] |
|:--------------|----------------------:|--------------------------:|-------------------------:|-------------------------:|------------------------------------:|
| trino-1-1-1-1 |                  0.38 |                      1.00 |                     0.00 |                     0.00 |                                0.00 |

#### Benchmarking phase: SUT deployment

| DBMS          |   Queries [queries/s] |   Running Queries [count] |   Queued Queries [count] |   Failed Queries [count] |   Queries Killed for Memory [count] |
|:--------------|----------------------:|--------------------------:|-------------------------:|-------------------------:|------------------------------------:|
| trino-1-1-1-1 |                  0.70 |                      1.00 |                     0.00 |                     4.00 |                                0.00 |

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
* TEST passed: All expected metrics present (88 metric files)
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


## Cluster

With `-nw`, Trino runs one coordinator (the SUT pod) and as many workers.
The coordinator then only plans the queries, the workers execute them.
A query waits until all workers have registered, so no query runs on fewer workers.

```bash
bexhoma tpch \
  -dbms Trino \
  -sf 10 \
  -nc 2 \
  -ne 1 \
  -nlp 1 \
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
  -rst $BEXHOMA_STORAGE_CLASS \
  -rnn $BEXHOMA_NODE_SUT -rnl $BEXHOMA_NODE_LOAD -rnb $BEXHOMA_NODE_BENCHMARK \
  -rnw $BEXHOMA_NODES_WORKER \
  -ks no \
  run &>$LOG_DIR/docs_tpch_trino_cluster.log
```

This
* starts a coordinator and 3 workers (`-nw`), each worker on a node of its own as far as the nodes allow (`-rnw`), all with 16 CPUs and 64 GiB RAM (`-rc`, `-lc`, `-rr`, `-lr`)
* lets the workers generate and load the TPC-H data
* runs the 22 TPC-H queries, then starts new pods on the same catalog and bucket and runs them again (`-nc 2`)

All data is in the bucket. With `-rst`, each worker gets a volume, which is only used by a [cache](#cache).

<details>
<summary>Show <a href="https://github.com/Beuth-Erdelt/Benchmark-Experiment-Host-Manager/blob/master/logs_tests/docs_tpch_trino_cluster_summary.md" target="_blank" rel="noopener">docs_tpch_trino_cluster.log</a></summary>

```markdown
## Show Summary

### Workload
TPC-H Queries SF=10
* Type: tpch
* Duration: 1082s 
* Code: 1798622782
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
  * Experiment is limited to DBMS ['Trino'].
  * Import is handled by 1 processes (pods).
  * Loading is fixed to cl-worker38.
  * Benchmarking is fixed to cl-worker38.
  * SUT is fixed to cl-worker36.
  * Workers are fixed to cl-worker36, cl-worker37, cl-worker29.
  * Loading is tested with [1] threads, split into [1] pods.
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
* trino-1-1-1-1-1 uses docker image trinodb/trino:484
  * RAM:2164173156352
  * CPU:INTEL(R) XEON(R) PLATINUM 8570
  * Cores:224
  * host:6.8.0-147-generic
  * node:cl-worker36
  * disk:751800
  * datadisk:878
  * cpu_list:0-223
  * requests_cpu:16
  * requests_memory:64Gi
  * limits_cpu:16
  * limits_memory:64Gi
  * worker 0
    * RAM:1081853997056
    * CPU:Intel(R) Xeon(R) Gold 6438Y+
    * Cores:128
    * host:6.8.0-137-generic
    * node:cl-worker37
    * disk:472129
    * datadisk:878
    * cpu_list:0-127
  * worker 1
    * RAM:1081742733312
    * CPU:AMD EPYC 7502 32-Core Processor
    * Cores:128
    * host:6.8.0-146-generic
    * node:cl-worker29
    * disk:664351
    * datadisk:878
    * cpu_list:0-127
  * worker 2
    * RAM:2164173156352
    * CPU:INTEL(R) XEON(R) PLATINUM 8570
    * Cores:224
    * host:6.8.0-147-generic
    * node:cl-worker36
    * disk:751800
    * datadisk:878
    * cpu_list:0-223
  * resources_total: 64.0 CPU, 256.0 GiB RAM requested in 4 pods
    * worker: 3 x, 48.0 CPU, 192.0 GiB RAM
    * sut: 1 x, 16.0 CPU, 64.0 GiB RAM
  * load_durability: relaxed
  * eval_parameters
    * code:1798622782
    * BEXHOMA_WORKERS:3
* trino-1-2-1-1-1 uses docker image trinodb/trino:484
  * RAM:2164173156352
  * CPU:INTEL(R) XEON(R) PLATINUM 8570
  * Cores:224
  * host:6.8.0-147-generic
  * node:cl-worker36
  * disk:752313
  * datadisk:878
  * cpu_list:0-223
  * requests_cpu:16
  * requests_memory:64Gi
  * limits_cpu:16
  * limits_memory:64Gi
  * worker 0
    * RAM:1081853997056
    * CPU:Intel(R) Xeon(R) Gold 6438Y+
    * Cores:128
    * host:6.8.0-137-generic
    * node:cl-worker37
    * disk:472129
    * datadisk:878
    * cpu_list:0-127
  * worker 1
    * RAM:2164173156352
    * CPU:INTEL(R) XEON(R) PLATINUM 8570
    * Cores:224
    * host:6.8.0-147-generic
    * node:cl-worker36
    * disk:752314
    * datadisk:878
    * cpu_list:0-223
  * worker 2
    * RAM:1081742733312
    * CPU:AMD EPYC 7502 32-Core Processor
    * Cores:128
    * host:6.8.0-146-generic
    * node:cl-worker29
    * disk:664350
    * datadisk:878
    * cpu_list:0-127
  * resources_total: 64.0 CPU, 256.0 GiB RAM requested in 4 pods
    * worker: 3 x, 48.0 CPU, 192.0 GiB RAM
    * sut: 1 x, 16.0 CPU, 64.0 GiB RAM
  * load_durability: relaxed
  * eval_parameters
    * code:1798622782
    * BEXHOMA_WORKERS:3

### Object Storage
* Trino-1-1
  * store: ceph
  * source: claim
  * endpoint: rook-ceph-rgw-object-store.rook-ceph.svc:80
  * region: us-east-1
  * path_style: True
  * bucket: bexhoma-8b4aecf1-426c-4115-a386-bc6988b80343
  * prefix: data
  * pair: 2c05837fe3764c3f
  * reused: False
  * after loading: 128 objects, 2277456108 bytes
* Trino-1-2
  * store: ceph
  * source: claim
  * endpoint: rook-ceph-rgw-object-store.rook-ceph.svc:80
  * region: us-east-1
  * path_style: True
  * bucket: bexhoma-8b4aecf1-426c-4115-a386-bc6988b80343
  * prefix: data
  * pair: 2c05837fe3764c3f
  * reused: True
  * after loading: 128 objects, 2277456108 bytes

### Inherited Loading
* loading skipped, loading times copied from an earlier repetition: Trino-1-2

### Data Parameters of Reused Volumes
* Trino-1: DDL values of the volume: format=parquet, partition_orders=none, partition_lineitem=none, sort_orders=none, sort_lineitem=none
* Trino-1: loading values of the volume: script=Schema, indexing=Checks

### Ingestion
* Trino-1: 8 of 8 units ok

### SUT Container Restarts
* bexhoma-sut-trino-1-1798622782-7fb577776d-phdzj: 0
* bx-w-tr-nvme-ceph-tpch-10-0: 0
* bx-w-tr-nvme-ceph-tpch-10-1: 0
* bx-w-tr-nvme-ceph-tpch-10-2: 0
* bexhoma-sut-trino-1-1798622782-56cf5c8964-dqpm9: 0

### Workflow

#### Actual

* DBMS Trino-1 - Experiment 1 Client 1: tpch (1 pods)
* DBMS Trino-1 - Experiment 2 Client 1: tpch (1 pods)

#### Planned

* DBMS Trino-1 - Experiment 1 Client 1: tpch (1 pods)
* DBMS Trino-1 - Experiment 2 Client 1: tpch (1 pods)

### Loading

#### Per Run

| DBMS      |   experiment_run |   SF |   time_load |   time_preload |   time_generate |   time_ingest |   time_postload |   loading_pods |   threads | tenant_id   | type_tenants   |   num_tenants | vol_tenants   |   Throughput [SF/h] | loading_inherited   |
|:----------|-----------------:|-----:|------------:|---------------:|----------------:|--------------:|----------------:|---------------:|----------:|:------------|:---------------|--------------:|:--------------|--------------------:|:--------------------|
| Trino-1-1 |                1 |   10 |      123.00 |          17.00 |            0.00 |         78.00 |           28.00 |              1 |         0 |             | None           |             0 | False         |              292.68 | False               |
| Trino-1-2 |                2 |   10 |      123.00 |          17.00 |            0.00 |         78.00 |           28.00 |              1 |         0 |             | None           |             0 | False         |              292.68 | True                |

### Benchmarking

#### Phase Factors

| phase       | configuration   |   experiment_run |
|:------------|:----------------|-----------------:|
| trino-1-1-1 | Trino-1         |                1 |
| trino-1-2-1 | Trino-1         |                2 |

One row per phase, with only the setup that differs between phases; everything else is the same for all phases. Columns are named as in the connection parameters: `pods` is the number of benchmarker pods of the phase, `host_requests_*`/`host_limits_*` are the SUT's resources, `arg_*` its DBMS arguments.

#### Per Connection

| connection      | phase       | job           |   experiment_run |   client |   benchmark_run |   child |    SF |   num_of_queries |   num_of_executions |   time [s] |   Geo Times [s] |   Power@Size [~Q/h] |   Throughput@Size |   tenant_id |
|:----------------|:------------|:--------------|-----------------:|---------:|----------------:|--------:|------:|-----------------:|--------------------:|-----------:|----------------:|--------------------:|------------------:|------------:|
| trino-1-1-1-1-1 | trino-1-1-1 | trino-1-1-1-1 |                1 |        1 |               1 |       1 | 10.00 |               22 |                  22 |         67 |            2.69 |           269848.94 |          11820.90 |          -1 |
| trino-1-2-1-1-1 | trino-1-2-1 | trino-1-2-1-1 |                2 |        1 |               1 |       1 | 10.00 |               22 |                  22 |         73 |            2.84 |           194139.86 |          10849.32 |          -1 |

#### Per Phase

| DBMS        | phase       |   experiment_run |   client |   benchmark_run |   pod_count |    SF |   num_of_queries |   num_of_executions |   time [s] |   Geo Times [s] |   Power@Size [~Q/h] |   Throughput@Size |   tenant_id |
|:------------|:------------|-----------------:|---------:|----------------:|------------:|------:|-----------------:|--------------------:|-----------:|----------------:|--------------------:|------------------:|------------:|
| trino-1-1-1 | trino-1-1-1 |                1 |        1 |               1 |           1 | 10.00 |               22 |                  22 |         67 |            2.69 |           269848.94 |          11820.90 |          -1 |
| trino-1-2-1 | trino-1-2-1 |                2 |        1 |               1 |           1 | 10.00 |               22 |                  22 |         73 |            2.84 |           194139.86 |          10849.32 |          -1 |

#### Query Completion per Phase

| phase       |   pods | Pricing Summary Report (TPC-H Q1)   | Minimum Cost Supplier Query (TPC-H Q2)   | Shipping Priority (TPC-H Q3)   | Order Priority Checking Query (TPC-H Q4)   | Local Supplier Volume (TPC-H Q5)   | Forecasting Revenue Change (TPC-H Q6)   | Volume Shipping Query (TPC-H Q7)   | National Market Share (TPC-H Q8)   | Product Type Profit Measure (TPC-H Q9)   | Returned Item Reporting Query (TPC-H Q10)   | Important Stock Identification (TPC-H Q11)   | Shipping Modes and Order Priority (TPC-H Q12)   | Customer Distribution (TPC-H Q13)   | Promotion Effect Query (TPC-H Q14)   | Top Supplier Query (TPC-H Q15)   | Parts/Supplier Relationship (TPC-H Q16)   | Small-Quantity-Order Revenue (TPC-H Q17)   | Large Volume Customer (TPC-H Q18)   | Discounted Revenue (TPC-H Q19)   | Potential Part Promotion (TPC-H Q20)   | Suppliers Who Kept Orders Waiting Query (TPC-H Q21)   | Global Sales Opportunity Query (TPC-H Q22)   | complete   |
|:------------|-------:|:------------------------------------|:-----------------------------------------|:-------------------------------|:-------------------------------------------|:-----------------------------------|:----------------------------------------|:-----------------------------------|:-----------------------------------|:-----------------------------------------|:--------------------------------------------|:---------------------------------------------|:------------------------------------------------|:------------------------------------|:-------------------------------------|:---------------------------------|:------------------------------------------|:-------------------------------------------|:------------------------------------|:---------------------------------|:---------------------------------------|:------------------------------------------------------|:---------------------------------------------|:-----------|
| trino-1-1-1 |      1 | 1/1                                 | 1/1                                      | 1/1                            | 1/1                                        | 1/1                                | 1/1                                     | 1/1                                | 1/1                                | 1/1                                      | 1/1                                         | 1/1                                          | 1/1                                             | 1/1                                 | 1/1                                  | 1/1                              | 1/1                                       | 1/1                                        | 1/1                                 | 1/1                              | 1/1                                    | 1/1                                                   | 1/1                                          | yes        |
| trino-1-2-1 |      1 | 1/1                                 | 1/1                                      | 1/1                            | 1/1                                        | 1/1                                | 1/1                                     | 1/1                                | 1/1                                | 1/1                                      | 1/1                                         | 1/1                                          | 1/1                                             | 1/1                                 | 1/1                                  | 1/1                              | 1/1                                       | 1/1                                        | 1/1                                 | 1/1                              | 1/1                                    | 1/1                                                   | 1/1                                          | yes        |

Pods that completed each query, out of the pods the phase ran (`completed/pods`). Counted per phase, so a failure in one phase does not change another phase's row. `complete` = every pod completed every active query.

### Latency of Timer Execution [ms]
| Queries                                             |   trino-1-1-1-1-1 |   trino-1-2-1-1-1 |
|:----------------------------------------------------|------------------:|------------------:|
| Pricing Summary Report (TPC-H Q1)                   |            356.34 |           1793.18 |
| Minimum Cost Supplier Query (TPC-H Q2)              |            244.05 |           1719.70 |
| Shipping Priority (TPC-H Q3)                        |            109.18 |            549.88 |
| Order Priority Checking Query (TPC-H Q4)            |             98.33 |            157.74 |
| Local Supplier Volume (TPC-H Q5)                    |            162.53 |            189.39 |
| Forecasting Revenue Change (TPC-H Q6)               |             68.23 |             79.10 |
| Volume Shipping Query (TPC-H Q7)                    |            153.65 |            236.09 |
| National Market Share (TPC-H Q8)                    |            226.40 |            627.26 |
| Product Type Profit Measure (TPC-H Q9)              |            116.43 |            159.65 |
| Returned Item Reporting Query (TPC-H Q10)           |            104.70 |            128.13 |
| Important Stock Identification (TPC-H Q11)          |            147.54 |            163.16 |
| Shipping Modes and Order Priority (TPC-H Q12)       |            105.95 |            159.93 |
| Customer Distribution (TPC-H Q13)                   |             65.37 |             75.50 |
| Promotion Effect Query (TPC-H Q14)                  |             92.54 |            161.87 |
| Top Supplier Query (TPC-H Q15)                      |             94.26 |            101.92 |
| Parts/Supplier Relationship (TPC-H Q16)             |            120.01 |            142.13 |
| Small-Quantity-Order Revenue (TPC-H Q17)            |             86.27 |             86.70 |
| Large Volume Customer (TPC-H Q18)                   |            265.74 |             87.49 |
| Discounted Revenue (TPC-H Q19)                      |             77.93 |             80.24 |
| Potential Part Promotion (TPC-H Q20)                |            247.35 |            149.74 |
| Suppliers Who Kept Orders Waiting Query (TPC-H Q21) |            197.87 |            140.57 |
| Global Sales Opportunity Query (TPC-H Q22)          |            138.22 |            110.62 |

### Errors (failed queries)

No errors

### Warnings (result mismatch)

No warnings

### Monitoring

### Loading phase: SUT deployment

| DBMS          |   CPU [CPUs] |   Max CPU |   Max RAM [Gb] |   Max RAM Cached [Gb] |
|:--------------|-------------:|----------:|---------------:|----------------------:|
| trino-1-1-1-1 |        36.34 |      0.46 |           1.47 |                  1.47 |

### Loading phase: component worker

| DBMS          |   CPU [CPUs] |   Max CPU |   Max RAM [Gb] |   Max RAM Cached [Gb] |
|:--------------|-------------:|----------:|---------------:|----------------------:|
| trino-1-1-1-1 |       889.98 |     16.92 |          43.93 |                 43.95 |

### Benchmarking phase: SUT deployment

| DBMS          |   CPU [CPUs] |   Max CPU |   Max RAM [Gb] |   Max RAM Cached [Gb] |
|:--------------|-------------:|----------:|---------------:|----------------------:|
| trino-1-1-1-1 |        27.20 |      0.48 |           1.83 |                  1.83 |
| trino-1-2-1-1 |        33.70 |      0.70 |           1.54 |                  1.55 |

### Benchmarking phase: component worker

| DBMS          |   CPU [CPUs] |   Max CPU |   Max RAM [Gb] |   Max RAM Cached [Gb] |
|:--------------|-------------:|----------:|---------------:|----------------------:|
| trino-1-1-1-1 |       856.95 |     15.03 |          43.99 |                 44.00 |
| trino-1-2-1-1 |       760.75 |     14.64 |          49.01 |                 49.02 |

### Object Storage I/O: Loading phase: SUT deployment

| DBMS          |   Network Rx [MiB] |   Network Tx [MiB] |   Filesystem Read [MiB] |   Filesystem Write [MiB] |
|:--------------|-------------------:|-------------------:|------------------------:|-------------------------:|
| trino-1-1-1-1 |              16.78 |               3.97 |                    0.00 |                     1.05 |

### Object Storage I/O: Loading phase: component worker

| DBMS          |   Network Rx [MiB] |   Network Tx [MiB] |   Filesystem Read [MiB] |   Filesystem Write [MiB] |
|:--------------|-------------------:|-------------------:|------------------------:|-------------------------:|
| trino-1-1-1-1 |            6960.66 |            9155.65 |                    0.00 |                     5.51 |

### Object Storage I/O: Benchmarking phase: SUT deployment

| DBMS          |   Network Rx [MiB] |   Network Tx [MiB] |   Filesystem Read [MiB] |   Filesystem Write [MiB] |
|:--------------|-------------------:|-------------------:|------------------------:|-------------------------:|
| trino-1-1-1-1 |             106.68 |              34.64 |                    0.00 |                     0.33 |
| trino-1-2-1-1 |             102.24 |              31.34 |                    0.00 |                     0.36 |

### Object Storage I/O: Benchmarking phase: component worker

| DBMS          |   Network Rx [MiB] |   Network Tx [MiB] |   Filesystem Read [MiB] |   Filesystem Write [MiB] |
|:--------------|-------------------:|-------------------:|------------------------:|-------------------------:|
| trino-1-1-1-1 |           10408.11 |            2112.00 |                    0.00 |                     3.71 |
| trino-1-2-1-1 |            8250.79 |            1398.56 |                    0.00 |                     4.16 |

### Application Metrics

#### Loading phase: SUT deployment

| DBMS          |   Queries [queries/s] |   Running Queries [count] |   Queued Queries [count] |   Failed Queries [count] |   Queries Killed for Memory [count] |
|:--------------|----------------------:|--------------------------:|-------------------------:|-------------------------:|------------------------------------:|
| trino-1-1-1-1 |                  0.13 |                      1.00 |                     0.00 |                     0.00 |                                0.00 |

#### Benchmarking phase: SUT deployment

| DBMS          |   Queries [queries/s] |   Running Queries [count] |   Queued Queries [count] |   Failed Queries [count] |   Queries Killed for Memory [count] |
|:--------------|----------------------:|--------------------------:|-------------------------:|-------------------------:|------------------------------------:|
| trino-1-1-1-1 |                  0.17 |                      1.00 |                     0.00 |                     0.00 |                                0.00 |
| trino-1-2-1-1 |                  0.13 |                      1.00 |                     0.00 |                     0.00 |                                0.00 |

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
* TEST passed: Loading phase: component worker contains no 0 or NaN in CPU [CPUs]
* TEST passed: Benchmarking phase: SUT deployment contains no 0 or NaN in CPU [CPUs]
* TEST passed: Benchmarking phase: component worker contains no 0 or NaN in CPU [CPUs]
* TEST passed: Monitoring returned data
* TEST passed: All expected metrics present (237 metric files)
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

### Cluster TPC-DS

```bash
bexhoma tpcds \
  -dbms Trino \
  -sf 10 \
  -nc 1 \
  -ne 1 \
  -nlp 1 \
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
  -rst $BEXHOMA_STORAGE_CLASS \
  -rnn $BEXHOMA_NODE_SUT -rnl $BEXHOMA_NODE_LOAD -rnb $BEXHOMA_NODE_BENCHMARK \
  -rnw $BEXHOMA_NODES_WORKER \
  -ks no \
  run &>$LOG_DIR/docs_tpcds_trino_cluster.log
```

<details>
<summary>Show <a href="https://github.com/Beuth-Erdelt/Benchmark-Experiment-Host-Manager/blob/master/logs_tests/docs_tpcds_trino_cluster_summary.md" target="_blank" rel="noopener">docs_tpcds_trino_cluster.log</a></summary>

```markdown
## Show Summary

### Workload
TPC-DS Queries SF=10
* Type: tpcds
* Duration: 949s 
* Code: 1798621660
* This includes the reading queries of TPC-DS.
* This experiment compares run time and resource consumption of TPC-DS queries in different DBMS.
  * TPC-DS (SF=10) data is loaded and benchmark is executed.
  * Query ordering is Q1 - Q99.
  * All instances use the same query parameters.
  * Timeout per query is 1800.
  * Data transfer volume per query is also measured.
  * Load durability is relaxed (-xld; restored after the load).
  * Experiment uses bexhoma version 0.15.0.
  * System metrics are monitored by a cluster-wide installation for the SUT.
  * Application metrics are monitored by sidecar containers.
  * Experiment is limited to DBMS ['Trino'].
  * Import is handled by 1 processes (pods).
  * Loading is fixed to cl-worker38.
  * Benchmarking is fixed to cl-worker38.
  * SUT is fixed to cl-worker36.
  * Workers are fixed to cl-worker36, cl-worker37, cl-worker29.
  * Loading is tested with [1] threads, split into [1] pods.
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
* trino-1-1-1-1-1 uses docker image trinodb/trino:484
  * RAM:2164173156352
  * CPU:INTEL(R) XEON(R) PLATINUM 8570
  * Cores:224
  * host:6.8.0-147-generic
  * node:cl-worker36
  * disk:752357
  * datadisk:878
  * cpu_list:0-223
  * requests_cpu:16
  * requests_memory:64Gi
  * limits_cpu:16
  * limits_memory:64Gi
  * worker 0
    * RAM:1081853997056
    * CPU:Intel(R) Xeon(R) Gold 6438Y+
    * Cores:128
    * host:6.8.0-137-generic
    * node:cl-worker37
    * disk:472124
    * datadisk:878
    * cpu_list:0-127
  * worker 1
    * RAM:2164173156352
    * CPU:INTEL(R) XEON(R) PLATINUM 8570
    * Cores:224
    * host:6.8.0-147-generic
    * node:cl-worker36
    * disk:750835
    * datadisk:879
    * cpu_list:0-223
  * worker 2
    * RAM:1081742733312
    * CPU:AMD EPYC 7502 32-Core Processor
    * Cores:128
    * host:6.8.0-146-generic
    * node:cl-worker29
    * disk:664356
    * datadisk:878
    * cpu_list:0-127
  * resources_total: 64.0 CPU, 256.0 GiB RAM requested in 4 pods
    * worker: 3 x, 48.0 CPU, 192.0 GiB RAM
    * sut: 1 x, 16.0 CPU, 64.0 GiB RAM
  * load_durability: relaxed
  * eval_parameters
    * code:1798621660
    * BEXHOMA_WORKERS:3

### Object Storage
* Trino-1-1
  * store: ceph
  * source: claim
  * endpoint: rook-ceph-rgw-object-store.rook-ceph.svc:80
  * region: us-east-1
  * path_style: True
  * bucket: bexhoma-8fd916f5-e48b-47de-9a09-f2a8122c47e1
  * prefix: data
  * pair: 5670319b698f4dca
  * reused: False
  * after loading: 259 objects, 2906550928 bytes

### Ingestion
* Trino-1: 25 of 25 units ok

### SUT Container Restarts
* bexhoma-sut-trino-1-1798621660-b779dd789-t6x79: 0
* bx-w-tr-nvme-ceph-tpcds-10-0: 0
* bx-w-tr-nvme-ceph-tpcds-10-1: 0
* bx-w-tr-nvme-ceph-tpcds-10-2: 0

### Workflow

#### Actual

* DBMS Trino-1 - Experiment 1 Client 1: tpcds (1 pods)

#### Planned

* DBMS Trino-1 - Experiment 1 Client 1: tpcds (1 pods)

### Loading

#### Per Run

| DBMS      |   experiment_run |   SF |   time_load |   time_preload |   time_generate |   time_ingest |   time_postload |   loading_pods |   threads | tenant_id   | type_tenants   |   num_tenants | vol_tenants   |   Throughput [SF/h] | loading_inherited   |
|:----------|-----------------:|-----:|------------:|---------------:|----------------:|--------------:|----------------:|---------------:|----------:|:------------|:---------------|--------------:|:--------------|--------------------:|:--------------------|
| Trino-1-1 |                1 |   10 |      285.00 |          28.00 |            0.00 |        241.00 |           16.00 |              1 |         0 |             | None           |             0 | False         |              126.32 | False               |

### Benchmarking

#### Phase Factors

| phase       | configuration   |
|:------------|:----------------|
| trino-1-1-1 | Trino-1         |

One row per phase, with only the setup that differs between phases; everything else is the same for all phases. Columns are named as in the connection parameters: `pods` is the number of benchmarker pods of the phase, `host_requests_*`/`host_limits_*` are the SUT's resources, `arg_*` its DBMS arguments.

#### Per Connection

| connection      | phase       | job           |   experiment_run |   client |   benchmark_run |   child |    SF |   num_of_queries |   num_of_executions |   time [s] |   Geo Times [s] |   Power@Size [~Q/h] |   Throughput@Size |   tenant_id |
|:----------------|:------------|:--------------|-----------------:|---------:|----------------:|--------:|------:|-----------------:|--------------------:|-----------:|----------------:|--------------------:|------------------:|------------:|
| trino-1-1-1-1-1 | trino-1-1-1 | trino-1-1-1-1 |                1 |        1 |               1 |       1 | 10.00 |               99 |                  99 |        246 |            1.97 |           246941.98 |          14487.80 |          -1 |

#### Per Phase

| DBMS        | phase       |   experiment_run |   client |   benchmark_run |   pod_count |    SF |   num_of_queries |   num_of_executions |   time [s] |   Geo Times [s] |   Power@Size [~Q/h] |   Throughput@Size |   tenant_id |
|:------------|:------------|-----------------:|---------:|----------------:|------------:|------:|-----------------:|--------------------:|-----------:|----------------:|--------------------:|------------------:|------------:|
| trino-1-1-1 | trino-1-1-1 |                1 |        1 |               1 |           1 | 10.00 |               99 |                  99 |        246 |            1.97 |           246941.98 |          14487.80 |          -1 |

#### Query Completion per Phase

| phase       |   pods | TPC-DS Q1   | TPC-DS Q2   | TPC-DS Q3   | TPC-DS Q4   | TPC-DS Q5   | TPC-DS Q6   | TPC-DS Q7   | TPC-DS Q8   | TPC-DS Q9   | TPC-DS Q10   | TPC-DS Q11   | TPC-DS Q12   | TPC-DS Q13   | TPC-DS Q14a+b   | TPC-DS Q15   | TPC-DS Q16   | TPC-DS Q17   | TPC-DS Q18   | TPC-DS Q19   | TPC-DS Q20   | TPC-DS Q21   | TPC-DS Q22   | TPC-DS Q23a+b   | TPC-DS Q24a+b   | TPC-DS Q25   | TPC-DS Q26   | TPC-DS Q27   | TPC-DS Q28   | TPC-DS Q29   | TPC-DS Q30   | TPC-DS Q31   | TPC-DS Q32   | TPC-DS Q33   | TPC-DS Q34   | TPC-DS Q35   | TPC-DS Q36   | TPC-DS Q37   | TPC-DS Q38   | TPC-DS Q39a+b   | TPC-DS Q40   | TPC-DS Q41   | TPC-DS Q42   | TPC-DS Q43   | TPC-DS Q44   | TPC-DS Q45   | TPC-DS Q46   | TPC-DS Q47   | TPC-DS Q48   | TPC-DS Q49   | TPC-DS Q50   | TPC-DS Q51   | TPC-DS Q52   | TPC-DS Q53   | TPC-DS Q54   | TPC-DS Q55   | TPC-DS Q56   | TPC-DS Q57   | TPC-DS Q58   | TPC-DS Q59   | TPC-DS Q60   | TPC-DS Q61   | TPC-DS Q62   | TPC-DS Q63   | TPC-DS Q64   | TPC-DS Q65   | TPC-DS Q66   | TPC-DS Q67   | TPC-DS Q68   | TPC-DS Q69   | TPC-DS Q70   | TPC-DS Q71   | TPC-DS Q72   | TPC-DS Q73   | TPC-DS Q74   | TPC-DS Q75   | TPC-DS Q76   | TPC-DS Q77   | TPC-DS Q78   | TPC-DS Q79   | TPC-DS Q80   | TPC-DS Q81   | TPC-DS Q82   | TPC-DS Q83   | TPC-DS Q84   | TPC-DS Q85   | TPC-DS Q86   | TPC-DS Q87   | TPC-DS Q88   | TPC-DS Q89   | TPC-DS Q90   | TPC-DS Q91   | TPC-DS Q92   | TPC-DS Q93   | TPC-DS Q94   | TPC-DS Q95   | TPC-DS Q96   | TPC-DS Q97   | TPC-DS Q98   | TPC-DS Q99   | complete   |
|:------------|-------:|:------------|:------------|:------------|:------------|:------------|:------------|:------------|:------------|:------------|:-------------|:-------------|:-------------|:-------------|:----------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:----------------|:----------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:----------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-----------|
| trino-1-1-1 |      1 | 1/1         | 1/1         | 1/1         | 1/1         | 1/1         | 1/1         | 1/1         | 1/1         | 1/1         | 1/1          | 1/1          | 1/1          | 1/1          | 1/1             | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1             | 1/1             | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1             | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | yes        |

Pods that completed each query, out of the pods the phase ran (`completed/pods`). Counted per phase, so a failure in one phase does not change another phase's row. `complete` = every pod completed every active query.

### Latency of Timer Execution [ms]
| Queries       |   trino-1-1-1-1-1 |
|:--------------|------------------:|
| TPC-DS Q1     |            516.39 |
| TPC-DS Q2     |            244.56 |
| TPC-DS Q3     |             94.45 |
| TPC-DS Q4     |            397.48 |
| TPC-DS Q5     |            492.68 |
| TPC-DS Q6     |            195.31 |
| TPC-DS Q7     |            123.56 |
| TPC-DS Q8     |            177.72 |
| TPC-DS Q9     |            186.54 |
| TPC-DS Q10    |            185.37 |
| TPC-DS Q11    |            179.64 |
| TPC-DS Q12    |             84.50 |
| TPC-DS Q13    |            137.72 |
| TPC-DS Q14a+b |            910.49 |
| TPC-DS Q15    |            127.59 |
| TPC-DS Q16    |            125.98 |
| TPC-DS Q17    |            134.34 |
| TPC-DS Q18    |            123.99 |
| TPC-DS Q19    |             90.23 |
| TPC-DS Q20    |             71.51 |
| TPC-DS Q21    |            163.25 |
| TPC-DS Q22    |             69.91 |
| TPC-DS Q23a+b |            459.08 |
| TPC-DS Q24a+b |            308.26 |
| TPC-DS Q25    |            174.43 |
| TPC-DS Q26    |            112.52 |
| TPC-DS Q27    |            102.89 |
| TPC-DS Q28    |            123.61 |
| TPC-DS Q29    |            138.15 |
| TPC-DS Q30    |            122.16 |
| TPC-DS Q31    |            195.68 |
| TPC-DS Q32    |             90.90 |
| TPC-DS Q33    |            154.51 |
| TPC-DS Q34    |            217.63 |
| TPC-DS Q35    |            121.18 |
| TPC-DS Q36    |             95.90 |
| TPC-DS Q37    |             85.60 |
| TPC-DS Q38    |             99.06 |
| TPC-DS Q39a+b |            219.99 |
| TPC-DS Q40    |             90.69 |
| TPC-DS Q41    |            158.47 |
| TPC-DS Q42    |             53.44 |
| TPC-DS Q43    |             65.27 |
| TPC-DS Q44    |            107.79 |
| TPC-DS Q45    |            103.08 |
| TPC-DS Q46    |            204.70 |
| TPC-DS Q47    |            199.63 |
| TPC-DS Q48    |             91.58 |
| TPC-DS Q49    |            310.14 |
| TPC-DS Q50    |            101.74 |
| TPC-DS Q51    |            214.74 |
| TPC-DS Q52    |            155.59 |
| TPC-DS Q53    |             97.33 |
| TPC-DS Q54    |            186.45 |
| TPC-DS Q55    |             65.74 |
| TPC-DS Q56    |            250.19 |
| TPC-DS Q57    |            183.58 |
| TPC-DS Q58    |            209.93 |
| TPC-DS Q59    |            137.22 |
| TPC-DS Q60    |            216.50 |
| TPC-DS Q61    |            180.31 |
| TPC-DS Q62    |             91.86 |
| TPC-DS Q63    |            100.92 |
| TPC-DS Q64    |            719.57 |
| TPC-DS Q65    |            139.27 |
| TPC-DS Q66    |            213.32 |
| TPC-DS Q67    |            120.69 |
| TPC-DS Q68    |            115.87 |
| TPC-DS Q69    |            306.31 |
| TPC-DS Q70    |            132.61 |
| TPC-DS Q71    |            113.23 |
| TPC-DS Q72    |            263.92 |
| TPC-DS Q73    |             95.76 |
| TPC-DS Q74    |            174.54 |
| TPC-DS Q75    |            236.17 |
| TPC-DS Q76    |            102.62 |
| TPC-DS Q77    |            292.68 |
| TPC-DS Q78    |            164.15 |
| TPC-DS Q79    |            112.17 |
| TPC-DS Q80    |            262.67 |
| TPC-DS Q81    |            122.88 |
| TPC-DS Q82    |             89.67 |
| TPC-DS Q83    |            195.98 |
| TPC-DS Q84    |             91.77 |
| TPC-DS Q85    |            156.66 |
| TPC-DS Q86    |             84.30 |
| TPC-DS Q87    |            113.00 |
| TPC-DS Q88    |            332.76 |
| TPC-DS Q89    |            130.89 |
| TPC-DS Q90    |             85.17 |
| TPC-DS Q91    |            263.82 |
| TPC-DS Q92    |             75.32 |
| TPC-DS Q93    |             67.27 |
| TPC-DS Q94    |            119.33 |
| TPC-DS Q95    |            137.98 |
| TPC-DS Q96    |             62.44 |
| TPC-DS Q97    |             70.24 |
| TPC-DS Q98    |             67.71 |
| TPC-DS Q99    |             85.61 |

### Errors (failed queries)

No errors

### Warnings (result mismatch)

No warnings

### Monitoring

### Loading phase: SUT deployment

| DBMS          |   CPU [CPUs] |   Max CPU |   Max RAM [Gb] |   Max RAM Cached [Gb] |
|:--------------|-------------:|----------:|---------------:|----------------------:|
| trino-1-1-1-1 |        64.34 |      0.57 |           1.62 |                  1.62 |

### Loading phase: component worker

| DBMS          |   CPU [CPUs] |   Max CPU |   Max RAM [Gb] |   Max RAM Cached [Gb] |
|:--------------|-------------:|----------:|---------------:|----------------------:|
| trino-1-1-1-1 |      1741.15 |     13.39 |          65.52 |                 65.54 |

### Benchmarking phase: SUT deployment

| DBMS          |   CPU [CPUs] |   Max CPU |   Max RAM [Gb] |   Max RAM Cached [Gb] |
|:--------------|-------------:|----------:|---------------:|----------------------:|
| trino-1-1-1-1 |        98.95 |      0.63 |          17.84 |                 17.85 |

### Benchmarking phase: component worker

| DBMS          |   CPU [CPUs] |   Max CPU |   Max RAM [Gb] |   Max RAM Cached [Gb] |
|:--------------|-------------:|----------:|---------------:|----------------------:|
| trino-1-1-1-1 |      3491.73 |     20.73 |          65.77 |                 65.79 |

### Object Storage I/O: Loading phase: SUT deployment

| DBMS          |   Network Rx [MiB] |   Network Tx [MiB] |   Filesystem Read [MiB] |   Filesystem Write [MiB] |
|:--------------|-------------------:|-------------------:|------------------------:|-------------------------:|
| trino-1-1-1-1 |              54.43 |              13.75 |                    0.00 |                     1.06 |

### Object Storage I/O: Loading phase: component worker

| DBMS          |   Network Rx [MiB] |   Network Tx [MiB] |   Filesystem Read [MiB] |   Filesystem Write [MiB] |
|:--------------|-------------------:|-------------------:|------------------------:|-------------------------:|
| trino-1-1-1-1 |            7589.73 |           10414.87 |                    0.00 |                     6.76 |

### Object Storage I/O: Benchmarking phase: SUT deployment

| DBMS          |   Network Rx [MiB] |   Network Tx [MiB] |   Filesystem Read [MiB] |   Filesystem Write [MiB] |
|:--------------|-------------------:|-------------------:|------------------------:|-------------------------:|
| trino-1-1-1-1 |             745.83 |             707.87 |                    0.00 |                     0.48 |

### Object Storage I/O: Benchmarking phase: component worker

| DBMS          |   Network Rx [MiB] |   Network Tx [MiB] |   Filesystem Read [MiB] |   Filesystem Write [MiB] |
|:--------------|-------------------:|-------------------:|------------------------:|-------------------------:|
| trino-1-1-1-1 |           32341.96 |            7391.95 |                    0.00 |                    14.73 |

### Application Metrics

#### Loading phase: SUT deployment

| DBMS          |   Queries [queries/s] |   Running Queries [count] |   Queued Queries [count] |   Failed Queries [count] |   Queries Killed for Memory [count] |
|:--------------|----------------------:|--------------------------:|-------------------------:|-------------------------:|------------------------------------:|
| trino-1-1-1-1 |                  0.36 |                      1.00 |                     0.00 |                     0.00 |                                0.00 |

#### Benchmarking phase: SUT deployment

| DBMS          |   Queries [queries/s] |   Running Queries [count] |   Queued Queries [count] |   Failed Queries [count] |   Queries Killed for Memory [count] |
|:--------------|----------------------:|--------------------------:|-------------------------:|-------------------------:|------------------------------------:|
| trino-1-1-1-1 |                  0.71 |                      1.00 |                     0.00 |                     4.00 |                                0.00 |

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
* TEST passed: Loading phase: component worker contains no 0 or NaN in CPU [CPUs]
* TEST passed: Benchmarking phase: SUT deployment contains no 0 or NaN in CPU [CPUs]
* TEST passed: Benchmarking phase: component worker contains no 0 or NaN in CPU [CPUs]
* TEST passed: Monitoring returned data
* TEST passed: All expected metrics present (158 metric files)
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


## Technical Details

### Configuration of Bexhoma

In `cluster.config` there is a section:

```python
'Trino': {
    'object_storage': {'cache': ['worker']},
    'loadData': "trino --server http://localhost:8080 --execute 'CREATE SCHEMA IF NOT EXISTS iceberg.{database}' && trino --server http://localhost:8080 --catalog iceberg --schema {database} --file {scriptname}",
    'template': {
        'version': '484',
        'alias': 'Query-Engine-A',
        'docker_alias': 'QE-A',
        'dialect': 'PostgreSQL',
        'JDBC': {
            'auth': ['trino', ''],
            'driver': 'io.trino.jdbc.TrinoDriver',
            'jar': 'trino-jdbc-484.jar',
            'url': 'jdbc:trino://{serverip}:9091/iceberg/{dbname}',
            'explain': ['EXPLAIN {query}'],
        },
    },
    'logfile': '',
    'datadir': '/data/trino/',
    'priceperhourdollar': 0.0,
    'monitor': {...},
},
```

* The schema is the name of the volume (`tpch`, `tpcds`); `loadData` creates it and runs each script in it.
* `dialect` is `PostgreSQL`: Trino runs the standard SQL of the PostgreSQL variants. The variants with the key `Trino` are picked on top, because the connection names start with `trino`.
* The versions of the image and of the JDBC driver belong together.

### Deployment

[deploymenttemplate-Trino.yml](https://github.com/Beuth-Erdelt/Benchmark-Experiment-Host-Manager/blob/master/k8s/deploymenttemplate-Trino.yml) has:

* The coordinator, container `dbms`. A script writes the configuration files at every start. Without workers, the coordinator also executes the queries.
* The catalog, container `catalog` in the same pod: a PostgreSQL for Trino's Iceberg JDBC catalog. It is reachable inside the pod only. It says which files in the bucket are a table, and holds no data of the benchmark.
* The workers, a StatefulSet. Their volumes hold only a cache, so `-nw` may change when the data is reused. Without `-nw` it is left out.
* An init container `cache-owner`, which creates the folder of the cache on the volume for the user of Trino. Without `-rst` it is left out.

The Java heap is 80% of the memory limit (`-lr`), as set in the image.

### Object Storage

* Bucket, endpoint and keys come from bexhoma, see [Object storage of a DBMS](DBMS.md#object-storage-of-a-dbms). The tables are below `<prefix>/trino`.
* Trino reads the keys from its environment. They are in no configuration file and not in the catalog. Do not set `s3.aws-access-key` as an option: Trino prints it to its log.
* A certificate of `ca_secret` is added to the trust store of Java. A store with `'tls_verify': False` is refused, since Trino cannot skip the check of the certificate.

### Server Options

Trino reads its settings from property files.
At start, the template writes every environment variable `TRINO_CONFIG_<key>` to `config.properties`, and every `TRINO_ICEBERG_<key>` to the properties of the Iceberg catalog.
A given option replaces the one that is there, so `--set` reaches all of them:

```bash
bexhoma tpch -dbms Trino -sf 1 -xdt \
  --set deployment[bexhoma-deployment-trino].container[dbms].env.TRINO_CONFIG_query.max-memory=100GB \
  run
```

On a cluster, the workers have an environment of their own: `statefulset[bexhoma-worker].container[dbms].env.<name>`.
Trino refuses to start with an option it does not know.

Two limits of Trino are worth knowing for large scaling factors.
A query that exceeds one of them fails:

| Option | Default | Limits |
|---|---|---|
| `query.max-memory` | 20GB | memory of a query on all nodes together |
| `query.max-memory-per-node` | 30% of the Java heap | memory of a query on one node |

### Fetching the Results

**Run Trino with `-xdt`.** Trino's JDBC driver returns at the first response, while the query is still running.
Without `-xdt` the result is not fetched and Trino cancels the query; the summary does not report this.

With `-xdt` the queries finish.
`Power@Size` and the execution latencies still only cover the time until the first response, so they are not comparable with those of other DBMS, see [Concepts](Concepts.md#times-behind-geo-times-powersize-and-throughputsize).

### Loading

Trino has generators for TPC-H and TPC-DS built in (catalogs `tpch` and `tpcds`).
The loader ([loader_tpch_trino](https://github.com/Beuth-Erdelt/Benchmark-Experiment-Host-Manager/tree/master/images/tpch/loader_trino), [loader_tpcds_trino](https://github.com/Beuth-Erdelt/Benchmark-Experiment-Host-Manager/tree/master/images/tpcds/loader_trino)) sends one `INSERT INTO ... SELECT` per table, and Trino generates the rows and writes the files.
There are no files of the benchmark and no data generator pods.

* **Loading times are not comparable with those of other DBMS**, which load generated files: here they include the generation of the data, and exclude the way from the loader to the DBMS.
* There is always one loader pod (`-nlp 1`). A second one would insert everything again.
* A table counts as loaded if its `INSERT` ends without an error and Trino reports written rows. The loader does not read the table to check it. A failed table is not retried, and the loader pod fails.

The generated data was compared with that of `dbgen` and `dsdgen` at SF 1, column by column:

| Benchmark | Result |
|---|---|
| TPC-H | all 8 tables are the same |
| TPC-DS | the same, except for the return reasons: Trino follows version 4.0.0 of TPC-DS, with 75 reasons at every scaling factor, and `dsdgen` 3.2.0 has 35 at SF 1. This concerns the table `reason`, the reason of each return, and the results of Q85 and Q93. The table `dbgen_version` describes the generator and differs, too |

### Schema and Scripts

* [TPC-H Trino](https://github.com/Beuth-Erdelt/Benchmark-Experiment-Host-Manager/tree/master/experiments/tpch/Trino)
* [TPC-DS Trino](https://github.com/Beuth-Erdelt/Benchmark-Experiment-Host-Manager/tree/master/experiments/tpcds/Trino)

* The tables are Iceberg tables of format version 2.
* CHAR is VARCHAR without trailing blanks, since Iceberg has no CHAR. TPC-DS `TIME` is VARCHAR.
* `-xii` and `-xic` run placeholder scripts that only print a note: Trino has no indexes and no keys.
* `-xis` runs `ANALYZE` per table. Trino also collects statistics while it writes a table.
* The check script reports row counts, number and size of the files per table, and the nodes.

DDL parameters (`-xddl`, see [DDL parameters](DBMS.md#ddl-parameters--xddl)):

| Key | Benchmarks | Values | Default | Effect |
|---|---|---|---|---|
| `format` | TPC-H, TPC-DS | `parquet`, `orc` | `parquet` | file format of all tables (Trino default Parquet) |
| `partition_orders` | TPC-H | `none`, `year`, `month` | `none` | partitions of orders by order date: queries with a date range skip whole files; more partitions mean more and smaller files, and more memory while loading |
| `partition_lineitem` | TPC-H | `none`, `year`, `month` | `none` | partitions of lineitem by ship date: queries with a ship date range (Q1, Q6, Q14, Q15, Q20) skip whole files; more partitions mean more and smaller files, and more memory while loading (month with sort_lineitem=date: over 3 GB at SF 1) |
| `sort_orders` | TPC-H | `none`, `date` | `none` | order of the rows in each file of orders: by order date, so date ranges skip row groups; costs load time |
| `sort_lineitem` | TPC-H | `none`, `date` | `none` | order of the rows in each file of lineitem: by ship date, so date ranges skip row groups; costs load time |

### Query Variants

The variants with the key `Trino` come on top of those for PostgreSQL:

| Benchmark | Queries | Reason | Rewrite |
|---|---|---|---|
| TPC-DS | Q3 | `GROUP BY` takes no alias of a column | the columns |
| TPC-DS | Q16, Q32, Q58, Q83, Q92, Q94, Q95 | a string is not converted to a date | `cast('...' as date)` |
| TPC-DS | Q36, Q70, Q86 | `grouping()` is not allowed in `ORDER BY` | the sort keys are columns of a derived table |
| TPC-DS | Q44 | the average of a `DECIMAL` has only the decimals of its column, which is too coarse to rank by | the average as `double` |

The results were compared with PostgreSQL 18 at SF 1, value by value.
For TPC-DS, both had the same return reasons, see [Loading](#loading).

* TPC-H: 22 of 22 agree. TPC-DS: 99 of 99 agree, 4 of them (Q1, Q34, Q54, Q73) with an empty result in both.
* Averages of a `DECIMAL` column are rounded to the decimals of the column. This shows in TPC-H Q1 and in TPC-DS Q7, Q9, Q18, Q26, Q27 and Q28.
* Where a query leaves the order of equal rows open, or sorts NULL or strings, rows may come in another order.

### Load Durability

`-xld` has no effect on Trino: there are no durability scripts for it.

### Reset Scripts

With `-ar`, the reset runs before each benchmarking round:

1. Statistics: n/a (collected while a table is written, again with `-xis`)
2. Persist: n/a (a commit ends after the files are in the object store)
3. Counters: n/a (the metrics of Trino cannot be reset)

See [Reset scripts](DBMS.md#reset-scripts--ar) for the reset contract.
