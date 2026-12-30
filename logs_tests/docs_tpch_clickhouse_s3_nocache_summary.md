## Show Summary

### Workload
TPC-H Queries SF=3
* Type: tpch
* Duration: 644s 
* Code: 1798627735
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
  * Experiment is limited to DBMS ['ClickHouseS3'].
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
  * Deployment parameter overrides: [({'kind': 'deployment', 'workload': 'bexhoma-deployment-clickhouse-s3', 'config': '', 'container': 'dbms', 'param': 'env.BEXHOMA_S3_CACHE_SIZE', 'target': 'container'}, '0')].
  * SUT requests 16 CPU and 64Gi RAM. CPU limit is 16. RAM limit is 64Gi.
  * Object store is ceph.

### Connections
* clickhouses3-1-1-1-1-1 uses docker image clickhouse/clickhouse-server:26.8.34.13
  * RAM:2164173156352
  * CPU:INTEL(R) XEON(R) PLATINUM 8570
  * Cores:224
  * host:6.8.0-147-generic
  * node:cl-worker36
  * disk:750370
  * datadisk:78
  * volume_size:49G
  * volume_used:78M
  * cpu_list:0-223
  * requests_cpu:16
  * requests_memory:64Gi
  * limits_cpu:16
  * limits_memory:64Gi
  * resources_total: 16.0 CPU, 64.0 GiB RAM requested in 1 pods
    * sut: 1 x, 16.0 CPU, 64.0 GiB RAM
  * load_durability: relaxed
  * eval_parameters
    * code:1798627735

### Object Storage
* ClickHouseS3-1-1
  * store: ceph
  * source: claim
  * endpoint: rook-ceph-rgw-object-store.rook-ceph.svc:80
  * region: us-east-1
  * path_style: True
  * bucket: bexhoma-92d4577b-7145-4177-bee5-a4115902d669
  * prefix: data
  * pair: 14bcb4a72ad84558
  * reused: False
  * after loading: 2663 objects, 2603918322 bytes

### Ingestion
* ClickHouseS3-1: 50 of 50 units ok

### SUT Container Restarts
* bexhoma-sut-clickhouses3-1-1798627735-5dffd5c464-bjn5p: 0

### Workflow

#### Actual

* DBMS ClickHouseS3-1 - Experiment 1 Client 1: tpch (1 pods)

#### Planned

* DBMS ClickHouseS3-1 - Experiment 1 Client 1: tpch (1 pods)

### Loading

#### Per Run

| DBMS             |   experiment_run |   SF |   time_load |   time_preload |   time_generate |   time_ingest |   time_postload |   loading_pods |   threads | tenant_id   | type_tenants   |   num_tenants | vol_tenants   |   Throughput [SF/h] | loading_inherited   |
|:-----------------|-----------------:|-----:|------------:|---------------:|----------------:|--------------:|----------------:|---------------:|----------:|:------------|:---------------|--------------:|:--------------|--------------------:|:--------------------|
| ClickHouseS3-1-1 |                1 |    3 |       62.00 |           8.00 |           19.00 |         16.00 |           19.00 |              8 |         0 |             | None           |             0 | False         |              174.19 | False               |

### Benchmarking

#### Phase Factors

| phase              | configuration   |
|:-------------------|:----------------|
| clickhouses3-1-1-1 | ClickHouseS3-1  |

One row per phase, with only the setup that differs between phases; everything else is the same for all phases. Columns are named as in the connection parameters: `pods` is the number of benchmarker pods of the phase, `host_requests_*`/`host_limits_*` are the SUT's resources, `arg_*` its DBMS arguments.

#### Per Connection

| connection             | phase              | job                  |   experiment_run |   client |   benchmark_run |   child |   SF |   num_of_queries |   num_of_executions |   time [s] |   Geo Times [s] |   Power@Size [~Q/h] |   Throughput@Size |   tenant_id |
|:-----------------------|:-------------------|:---------------------|-----------------:|---------:|----------------:|--------:|-----:|-----------------:|--------------------:|-----------:|----------------:|--------------------:|------------------:|------------:|
| clickhouses3-1-1-1-1-1 | clickhouses3-1-1-1 | clickhouses3-1-1-1-1 |                1 |        1 |               1 |       1 | 3.00 |               22 |                  44 |         56 |            1.04 |            10695.56 |           8485.71 |          -1 |

#### Per Phase

| DBMS               | phase              |   experiment_run |   client |   benchmark_run |   pod_count |   SF |   num_of_queries |   num_of_executions |   time [s] |   Geo Times [s] |   Power@Size [~Q/h] |   Throughput@Size |   tenant_id |
|:-------------------|:-------------------|-----------------:|---------:|----------------:|------------:|-----:|-----------------:|--------------------:|-----------:|----------------:|--------------------:|------------------:|------------:|
| clickhouses3-1-1-1 | clickhouses3-1-1-1 |                1 |        1 |               1 |           1 | 3.00 |               22 |                  44 |         56 |            1.04 |            10695.56 |           8485.71 |          -1 |

#### Query Completion per Phase

| phase              |   pods | Pricing Summary Report (TPC-H Q1)   | Minimum Cost Supplier Query (TPC-H Q2)   | Shipping Priority (TPC-H Q3)   | Order Priority Checking Query (TPC-H Q4)   | Local Supplier Volume (TPC-H Q5)   | Forecasting Revenue Change (TPC-H Q6)   | Volume Shipping Query (TPC-H Q7)   | National Market Share (TPC-H Q8)   | Product Type Profit Measure (TPC-H Q9)   | Returned Item Reporting Query (TPC-H Q10)   | Important Stock Identification (TPC-H Q11)   | Shipping Modes and Order Priority (TPC-H Q12)   | Customer Distribution (TPC-H Q13)   | Promotion Effect Query (TPC-H Q14)   | Top Supplier Query (TPC-H Q15)   | Parts/Supplier Relationship (TPC-H Q16)   | Small-Quantity-Order Revenue (TPC-H Q17)   | Large Volume Customer (TPC-H Q18)   | Discounted Revenue (TPC-H Q19)   | Potential Part Promotion (TPC-H Q20)   | Suppliers Who Kept Orders Waiting Query (TPC-H Q21)   | Global Sales Opportunity Query (TPC-H Q22)   | complete   |
|:-------------------|-------:|:------------------------------------|:-----------------------------------------|:-------------------------------|:-------------------------------------------|:-----------------------------------|:----------------------------------------|:-----------------------------------|:-----------------------------------|:-----------------------------------------|:--------------------------------------------|:---------------------------------------------|:------------------------------------------------|:------------------------------------|:-------------------------------------|:---------------------------------|:------------------------------------------|:-------------------------------------------|:------------------------------------|:---------------------------------|:---------------------------------------|:------------------------------------------------------|:---------------------------------------------|:-----------|
| clickhouses3-1-1-1 |      1 | 1/1                                 | 1/1                                      | 1/1                            | 1/1                                        | 1/1                                | 1/1                                     | 1/1                                | 1/1                                | 1/1                                      | 1/1                                         | 1/1                                          | 1/1                                             | 1/1                                 | 1/1                                  | 1/1                              | 1/1                                       | 1/1                                        | 1/1                                 | 1/1                              | 1/1                                    | 1/1                                                   | 1/1                                          | yes        |

Pods that completed each query, out of the pods the phase ran (`completed/pods`). Counted per phase, so a failure in one phase does not change another phase's row. `complete` = every pod completed every active query.

### Latency of Timer Execution [ms]
| Queries                                             |   clickhouses3-1-1-1-1-1 |
|:----------------------------------------------------|-------------------------:|
| Pricing Summary Report (TPC-H Q1)                   |                  1245.92 |
| Minimum Cost Supplier Query (TPC-H Q2)              |                  2327.26 |
| Shipping Priority (TPC-H Q3)                        |                  1082.88 |
| Order Priority Checking Query (TPC-H Q4)            |                  1066.48 |
| Local Supplier Volume (TPC-H Q5)                    |                  1068.08 |
| Forecasting Revenue Change (TPC-H Q6)               |                   351.08 |
| Volume Shipping Query (TPC-H Q7)                    |                   771.64 |
| National Market Share (TPC-H Q8)                    |                  1231.77 |
| Product Type Profit Measure (TPC-H Q9)              |                  1334.94 |
| Returned Item Reporting Query (TPC-H Q10)           |                  1284.35 |
| Important Stock Identification (TPC-H Q11)          |                  1849.52 |
| Shipping Modes and Order Priority (TPC-H Q12)       |                  1095.54 |
| Customer Distribution (TPC-H Q13)                   |                   587.24 |
| Promotion Effect Query (TPC-H Q14)                  |                   653.87 |
| Top Supplier Query (TPC-H Q15)                      |                   714.62 |
| Parts/Supplier Relationship (TPC-H Q16)             |                   787.94 |
| Small-Quantity-Order Revenue (TPC-H Q17)            |                   716.16 |
| Large Volume Customer (TPC-H Q18)                   |                   856.30 |
| Discounted Revenue (TPC-H Q19)                      |                  1200.07 |
| Potential Part Promotion (TPC-H Q20)                |                  1216.94 |
| Suppliers Who Kept Orders Waiting Query (TPC-H Q21) |                  2825.63 |
| Global Sales Opportunity Query (TPC-H Q22)          |                   545.88 |

### Errors (failed queries)

No errors

### Warnings (result mismatch)

No warnings

### Monitoring

### Loading phase: SUT deployment

| DBMS                 |   CPU [CPUs] |   Max CPU |   Max RAM [Gb] |   Max RAM Cached [Gb] |
|:---------------------|-------------:|----------:|---------------:|----------------------:|
| clickhouses3-1-1-1-1 |        63.71 |      1.22 |           0.49 |                  0.56 |

### Benchmarking phase: SUT deployment

| DBMS                 |   CPU [CPUs] |   Max CPU |   Max RAM [Gb] |   Max RAM Cached [Gb] |
|:---------------------|-------------:|----------:|---------------:|----------------------:|
| clickhouses3-1-1-1-1 |        60.82 |      1.15 |           1.28 |                  1.39 |

### Object Storage I/O: Loading phase: SUT deployment

| DBMS                 |   Network Rx [MiB] |   Network Tx [MiB] |   Filesystem Read [MiB] |   Filesystem Write [MiB] |   S3 Read [MiB] |   S3 Write [MiB] |   S3 Read Requests [count] |   S3 Write Requests [count] |   Read from the Local Cache of S3 [MiB] |
|:---------------------|-------------------:|-------------------:|------------------------:|-------------------------:|----------------:|-----------------:|---------------------------:|----------------------------:|----------------------------------------:|
| clickhouses3-1-1-1-1 |            2779.53 |            2510.52 |                    0.00 |                    54.32 |         1163.62 |          2483.29 |                    1354.00 |                     2684.00 |                                    0.00 |

### Object Storage I/O: Benchmarking phase: SUT deployment

| DBMS                 |   Network Rx [MiB] |   Network Tx [MiB] |   Filesystem Read [MiB] |   Filesystem Write [MiB] |   S3 Read [MiB] |   S3 Write [MiB] |   S3 Read Requests [count] |   S3 Write Requests [count] |   Read from the Local Cache of S3 [MiB] |
|:---------------------|-------------------:|-------------------:|------------------------:|-------------------------:|----------------:|-----------------:|---------------------------:|----------------------------:|----------------------------------------:|
| clickhouses3-1-1-1-1 |            8523.47 |              24.56 |                    0.00 |                    20.90 |         9409.84 |             0.00 |                   14779.00 |                        0.00 |                                    0.00 |

### Application Metrics

#### Loading phase: SUT deployment

| DBMS                 |   Queries [queries/s] |   Running Queries [count] |   Failed Queries [count] |   Rows Read [rows/s] |   Data Read, uncompressed [MiB/s] |
|:---------------------|----------------------:|--------------------------:|-------------------------:|---------------------:|----------------------------------:|
| clickhouses3-1-1-1-1 |                  0.23 |                      5.00 |                     0.00 |            104050.53 |                             13.84 |

#### Benchmarking phase: SUT deployment

| DBMS                 |   Queries [queries/s] |   Running Queries [count] |   Failed Queries [count] |   Rows Read [rows/s] |   Data Read, uncompressed [MiB/s] |
|:---------------------|----------------------:|--------------------------:|-------------------------:|---------------------:|----------------------------------:|
| clickhouses3-1-1-1-1 |                  0.34 |                      1.00 |                     0.00 |           2599268.47 |                             71.49 |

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
* TEST passed: All expected metrics present (98 metric files)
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
