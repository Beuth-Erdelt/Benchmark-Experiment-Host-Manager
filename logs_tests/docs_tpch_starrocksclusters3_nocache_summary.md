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
