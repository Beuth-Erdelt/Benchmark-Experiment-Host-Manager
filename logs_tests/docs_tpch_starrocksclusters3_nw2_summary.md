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
