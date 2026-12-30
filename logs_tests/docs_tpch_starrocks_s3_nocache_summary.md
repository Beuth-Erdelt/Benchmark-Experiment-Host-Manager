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
