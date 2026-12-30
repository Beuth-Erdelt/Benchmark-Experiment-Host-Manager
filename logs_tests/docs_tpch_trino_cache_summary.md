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
