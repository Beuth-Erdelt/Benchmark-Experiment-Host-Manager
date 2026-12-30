## Show Summary

### Workload
TPC-H Queries SF=3
* Type: tpch
* Duration: 1935s 
* Code: 1798625675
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
  * Experiment is limited to DBMS ['ClickHouse', 'ClickHouseS3'].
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
* clickhouse-1-1-1-1-1 uses docker image clickhouse/clickhouse-server:26.8.34.13
  * RAM:2164173156352
  * CPU:INTEL(R) XEON(R) PLATINUM 8570
  * Cores:224
  * host:6.8.0-147-generic
  * node:cl-worker36
  * disk:750814
  * datadisk:2594
  * volume_size:49G
  * volume_used:2.6G
  * cpu_list:0-223
  * requests_cpu:16
  * requests_memory:64Gi
  * limits_cpu:16
  * limits_memory:64Gi
  * resources_total: 16.0 CPU, 64.0 GiB RAM requested in 1 pods
    * sut: 1 x, 16.0 CPU, 64.0 GiB RAM
  * load_durability: relaxed
  * eval_parameters
    * code:1798625675
* clickhouse-1-2-1-1-1 uses docker image clickhouse/clickhouse-server:26.8.34.13
  * RAM:2164173156352
  * CPU:INTEL(R) XEON(R) PLATINUM 8570
  * Cores:224
  * host:6.8.0-147-generic
  * node:cl-worker36
  * disk:750356
  * datadisk:1373
  * volume_size:49G
  * volume_used:1.4G
  * cpu_list:0-223
  * requests_cpu:16
  * requests_memory:64Gi
  * limits_cpu:16
  * limits_memory:64Gi
  * resources_total: 16.0 CPU, 64.0 GiB RAM requested in 1 pods
    * sut: 1 x, 16.0 CPU, 64.0 GiB RAM
  * load_durability: relaxed
  * eval_parameters
    * code:1798625675
* clickhouses3-1-1-1-1-1 uses docker image clickhouse/clickhouse-server:26.8.34.13
  * RAM:2164173156352
  * CPU:INTEL(R) XEON(R) PLATINUM 8570
  * Cores:224
  * host:6.8.0-147-generic
  * node:cl-worker36
  * disk:750337
  * datadisk:85
  * volume_size:49G
  * volume_used:85M
  * cpu_list:0-223
  * requests_cpu:16
  * requests_memory:64Gi
  * limits_cpu:16
  * limits_memory:64Gi
  * resources_total: 16.0 CPU, 64.0 GiB RAM requested in 1 pods
    * sut: 1 x, 16.0 CPU, 64.0 GiB RAM
  * load_durability: relaxed
  * eval_parameters
    * code:1798625675
* clickhouses3-1-2-1-1-1 uses docker image clickhouse/clickhouse-server:26.8.34.13
  * RAM:2164173156352
  * CPU:INTEL(R) XEON(R) PLATINUM 8570
  * Cores:224
  * host:6.8.0-147-generic
  * node:cl-worker36
  * disk:750877
  * datadisk:66
  * volume_size:49G
  * volume_used:66M
  * cpu_list:0-223
  * requests_cpu:16
  * requests_memory:64Gi
  * limits_cpu:16
  * limits_memory:64Gi
  * resources_total: 16.0 CPU, 64.0 GiB RAM requested in 1 pods
    * sut: 1 x, 16.0 CPU, 64.0 GiB RAM
  * load_durability: relaxed
  * eval_parameters
    * code:1798625675

### Object Storage
* ClickHouseS3-1-1
  * store: ceph
  * source: claim
  * endpoint: rook-ceph-rgw-object-store.rook-ceph.svc:80
  * region: us-east-1
  * path_style: True
  * bucket: bexhoma-78a012ae-2d74-40b7-8fae-877f340f4c96
  * prefix: data
  * pair: 4c5a6b34934f41f4
  * reused: False
  * after loading: 2674 objects, 2595650600 bytes
* ClickHouseS3-1-2
  * store: ceph
  * source: claim
  * endpoint: rook-ceph-rgw-object-store.rook-ceph.svc:80
  * region: us-east-1
  * path_style: True
  * bucket: bexhoma-78a012ae-2d74-40b7-8fae-877f340f4c96
  * prefix: data
  * pair: 4c5a6b34934f41f4
  * reused: True
  * after loading: 802 objects, 1388648543 bytes

### Inherited Loading
* loading skipped, loading times copied from an earlier repetition: ClickHouse-1-2, ClickHouseS3-1-2

### Data Parameters of Reused Volumes
* ClickHouse-1: DDL values of the volume: order_orders=key, order_lineitem=key, partition_orders=none, partition_lineitem=none, index_granularity=8192, wide_parts=default, low_cardinality=off, codec=default
* ClickHouse-1: loading values of the volume: script=Schema, indexing=Checks
* ClickHouseS3-1: DDL values of the volume: order_orders=key, order_lineitem=key, partition_orders=none, partition_lineitem=none, index_granularity=8192, wide_parts=default, low_cardinality=off, codec=default
* ClickHouseS3-1: loading values of the volume: script=Schema, indexing=Checks

### Ingestion
* ClickHouse-1: 50 of 50 units ok
* ClickHouseS3-1: 50 of 50 units ok

### SUT Container Restarts
* bexhoma-sut-clickhouse-1-1798625675-67b57d78c8-h4vwr: 0
* bexhoma-sut-clickhouse-1-1798625675-568f599cb5-7p6jp: 0
* bexhoma-sut-clickhouses3-1-1798625675-bf7b85765-vb5qh: 0
* bexhoma-sut-clickhouses3-1-1798625675-67dcb4745f-rcj4b: 0

### Workflow

#### Actual

* DBMS ClickHouse-1 - Experiment 1 Client 1: tpch (1 pods)
* DBMS ClickHouse-1 - Experiment 2 Client 1: tpch (1 pods)
* DBMS ClickHouseS3-1 - Experiment 1 Client 1: tpch (1 pods)
* DBMS ClickHouseS3-1 - Experiment 2 Client 1: tpch (1 pods)

#### Planned

* DBMS ClickHouse-1 - Experiment 1 Client 1: tpch (1 pods)
* DBMS ClickHouse-1 - Experiment 2 Client 1: tpch (1 pods)
* DBMS ClickHouseS3-1 - Experiment 1 Client 1: tpch (1 pods)
* DBMS ClickHouseS3-1 - Experiment 2 Client 1: tpch (1 pods)

### Loading

#### Per Run

| DBMS             |   experiment_run |   SF |   time_load |   time_preload |   time_generate |   time_ingest |   time_postload |   loading_pods |   threads | tenant_id   | type_tenants   |   num_tenants | vol_tenants   |   Throughput [SF/h] | loading_inherited   |
|:-----------------|-----------------:|-----:|------------:|---------------:|----------------:|--------------:|----------------:|---------------:|----------:|:------------|:---------------|--------------:|:--------------|--------------------:|:--------------------|
| ClickHouse-1-1   |                1 |    3 |       82.00 |          11.00 |           45.00 |          9.00 |           17.00 |              8 |         0 |             | None           |             0 | False         |              131.71 | False               |
| ClickHouse-1-2   |                2 |    3 |       82.00 |          11.00 |           45.00 |          9.00 |           17.00 |              8 |         0 |             | None           |             0 | False         |              131.71 | True                |
| ClickHouseS3-1-1 |                1 |    3 |       65.00 |          16.00 |           19.00 |         14.00 |           16.00 |              8 |         0 |             | None           |             0 | False         |              166.15 | False               |
| ClickHouseS3-1-2 |                2 |    3 |       65.00 |          16.00 |           19.00 |         14.00 |           16.00 |              8 |         0 |             | None           |             0 | False         |              166.15 | True                |

### Benchmarking

#### Phase Factors

| phase              | configuration   |   experiment_run | sut_parameters_BEXHOMA_WORKER_NAME   | sut_parameters_BEXHOMA_WORKER_SERVICE   | sut_storage_storageConfiguration   | sut_parameters_BEXHOMA_S3_ENDPOINT                 | sut_parameters_BEXHOMA_S3_REGION   | sut_parameters_BEXHOMA_S3_PATH_STYLE   | sut_parameters_BEXHOMA_S3_TLS_VERIFY   |
|:-------------------|:----------------|-----------------:|:-------------------------------------|:----------------------------------------|:-----------------------------------|:---------------------------------------------------|:-----------------------------------|:---------------------------------------|:---------------------------------------|
| clickhouse-1-1-1   | ClickHouse-1    |                1 | bx-w-ch-nvme-tpch-3                  | bx-w-ch-nvme-tpch-3                     | clickhouse                         | nan                                                | nan                                | nan                                    | nan                                    |
| clickhouse-1-2-1   | ClickHouse-1    |                2 | bx-w-ch-nvme-tpch-3                  | bx-w-ch-nvme-tpch-3                     | clickhouse                         | nan                                                | nan                                | nan                                    | nan                                    |
| clickhouses3-1-1-1 | ClickHouseS3-1  |                1 | bx-w-cs3-nvme-ceph-tpch-3            | bx-w-cs3-nvme-ceph-tpch-3               | clickhouses3                       | http://rook-ceph-rgw-object-store.rook-ceph.svc:80 | us-east-1                          | true                                   | true                                   |
| clickhouses3-1-2-1 | ClickHouseS3-1  |                2 | bx-w-cs3-nvme-ceph-tpch-3            | bx-w-cs3-nvme-ceph-tpch-3               | clickhouses3                       | http://rook-ceph-rgw-object-store.rook-ceph.svc:80 | us-east-1                          | true                                   | true                                   |

One row per phase, with only the setup that differs between phases; everything else is the same for all phases. Columns are named as in the connection parameters: `pods` is the number of benchmarker pods of the phase, `host_requests_*`/`host_limits_*` are the SUT's resources, `arg_*` its DBMS arguments.

#### Per Connection

| connection             | phase              | job                  |   experiment_run |   client |   benchmark_run |   child |   SF |   num_of_queries |   num_of_executions |   time [s] |   Geo Times [s] |   Power@Size [~Q/h] |   Throughput@Size |   tenant_id |
|:-----------------------|:-------------------|:---------------------|-----------------:|---------:|----------------:|--------:|-----:|-----------------:|--------------------:|-----------:|----------------:|--------------------:|------------------:|------------:|
| clickhouse-1-1-1-1-1   | clickhouse-1-1-1   | clickhouse-1-1-1-1   |                1 |        1 |               1 |       1 | 3.00 |               22 |                  44 |         13 |            0.10 |           136567.75 |          36553.85 |          -1 |
| clickhouse-1-2-1-1-1   | clickhouse-1-2-1   | clickhouse-1-2-1-1   |                2 |        1 |               1 |       1 | 3.00 |               22 |                  44 |         14 |            0.11 |           114741.53 |          33942.86 |          -1 |
| clickhouses3-1-1-1-1-1 | clickhouses3-1-1-1 | clickhouses3-1-1-1-1 |                1 |        1 |               1 |       1 | 3.00 |               22 |                  44 |         26 |            0.28 |            40879.95 |          18276.92 |          -1 |
| clickhouses3-1-2-1-1-1 | clickhouses3-1-2-1 | clickhouses3-1-2-1-1 |                2 |        1 |               1 |       1 | 3.00 |               22 |                  44 |         24 |            0.27 |            44549.07 |          19800.00 |          -1 |

#### Per Phase

| DBMS               | phase              |   experiment_run |   client |   benchmark_run |   pod_count |   SF |   num_of_queries |   num_of_executions |   time [s] |   Geo Times [s] |   Power@Size [~Q/h] |   Throughput@Size |   tenant_id |
|:-------------------|:-------------------|-----------------:|---------:|----------------:|------------:|-----:|-----------------:|--------------------:|-----------:|----------------:|--------------------:|------------------:|------------:|
| clickhouse-1-1-1   | clickhouse-1-1-1   |                1 |        1 |               1 |           1 | 3.00 |               22 |                  44 |         13 |            0.10 |           136567.75 |          36553.85 |          -1 |
| clickhouse-1-2-1   | clickhouse-1-2-1   |                2 |        1 |               1 |           1 | 3.00 |               22 |                  44 |         14 |            0.11 |           114741.53 |          33942.86 |          -1 |
| clickhouses3-1-1-1 | clickhouses3-1-1-1 |                1 |        1 |               1 |           1 | 3.00 |               22 |                  44 |         26 |            0.28 |            40879.95 |          18276.92 |          -1 |
| clickhouses3-1-2-1 | clickhouses3-1-2-1 |                2 |        1 |               1 |           1 | 3.00 |               22 |                  44 |         24 |            0.27 |            44549.07 |          19800.00 |          -1 |

#### Query Completion per Phase

| phase              |   pods | Pricing Summary Report (TPC-H Q1)   | Minimum Cost Supplier Query (TPC-H Q2)   | Shipping Priority (TPC-H Q3)   | Order Priority Checking Query (TPC-H Q4)   | Local Supplier Volume (TPC-H Q5)   | Forecasting Revenue Change (TPC-H Q6)   | Volume Shipping Query (TPC-H Q7)   | National Market Share (TPC-H Q8)   | Product Type Profit Measure (TPC-H Q9)   | Returned Item Reporting Query (TPC-H Q10)   | Important Stock Identification (TPC-H Q11)   | Shipping Modes and Order Priority (TPC-H Q12)   | Customer Distribution (TPC-H Q13)   | Promotion Effect Query (TPC-H Q14)   | Top Supplier Query (TPC-H Q15)   | Parts/Supplier Relationship (TPC-H Q16)   | Small-Quantity-Order Revenue (TPC-H Q17)   | Large Volume Customer (TPC-H Q18)   | Discounted Revenue (TPC-H Q19)   | Potential Part Promotion (TPC-H Q20)   | Suppliers Who Kept Orders Waiting Query (TPC-H Q21)   | Global Sales Opportunity Query (TPC-H Q22)   | complete   |
|:-------------------|-------:|:------------------------------------|:-----------------------------------------|:-------------------------------|:-------------------------------------------|:-----------------------------------|:----------------------------------------|:-----------------------------------|:-----------------------------------|:-----------------------------------------|:--------------------------------------------|:---------------------------------------------|:------------------------------------------------|:------------------------------------|:-------------------------------------|:---------------------------------|:------------------------------------------|:-------------------------------------------|:------------------------------------|:---------------------------------|:---------------------------------------|:------------------------------------------------------|:---------------------------------------------|:-----------|
| clickhouse-1-1-1   |      1 | 1/1                                 | 1/1                                      | 1/1                            | 1/1                                        | 1/1                                | 1/1                                     | 1/1                                | 1/1                                | 1/1                                      | 1/1                                         | 1/1                                          | 1/1                                             | 1/1                                 | 1/1                                  | 1/1                              | 1/1                                       | 1/1                                        | 1/1                                 | 1/1                              | 1/1                                    | 1/1                                                   | 1/1                                          | yes        |
| clickhouse-1-2-1   |      1 | 1/1                                 | 1/1                                      | 1/1                            | 1/1                                        | 1/1                                | 1/1                                     | 1/1                                | 1/1                                | 1/1                                      | 1/1                                         | 1/1                                          | 1/1                                             | 1/1                                 | 1/1                                  | 1/1                              | 1/1                                       | 1/1                                        | 1/1                                 | 1/1                              | 1/1                                    | 1/1                                                   | 1/1                                          | yes        |
| clickhouses3-1-1-1 |      1 | 1/1                                 | 1/1                                      | 1/1                            | 1/1                                        | 1/1                                | 1/1                                     | 1/1                                | 1/1                                | 1/1                                      | 1/1                                         | 1/1                                          | 1/1                                             | 1/1                                 | 1/1                                  | 1/1                              | 1/1                                       | 1/1                                        | 1/1                                 | 1/1                              | 1/1                                    | 1/1                                                   | 1/1                                          | yes        |
| clickhouses3-1-2-1 |      1 | 1/1                                 | 1/1                                      | 1/1                            | 1/1                                        | 1/1                                | 1/1                                     | 1/1                                | 1/1                                | 1/1                                      | 1/1                                         | 1/1                                          | 1/1                                             | 1/1                                 | 1/1                                  | 1/1                              | 1/1                                       | 1/1                                        | 1/1                                 | 1/1                              | 1/1                                    | 1/1                                                   | 1/1                                          | yes        |

Pods that completed each query, out of the pods the phase ran (`completed/pods`). Counted per phase, so a failure in one phase does not change another phase's row. `complete` = every pod completed every active query.

### Latency of Timer Execution [ms]
| Queries                                             |   clickhouse-1-1-1-1-1 |   clickhouse-1-2-1-1-1 |   clickhouses3-1-1-1-1-1 |   clickhouses3-1-2-1-1-1 |
|:----------------------------------------------------|-----------------------:|-----------------------:|-------------------------:|-------------------------:|
| Pricing Summary Report (TPC-H Q1)                   |                 111.57 |                 171.46 |                  1166.25 |                  1352.41 |
| Minimum Cost Supplier Query (TPC-H Q2)              |                  57.98 |                  89.89 |                   735.12 |                   524.65 |
| Shipping Priority (TPC-H Q3)                        |                  72.86 |                 144.08 |                  1148.94 |                   624.88 |
| Order Priority Checking Query (TPC-H Q4)            |                 474.48 |                 580.42 |                   937.25 |                   879.11 |
| Local Supplier Volume (TPC-H Q5)                    |                  80.02 |                 102.42 |                   313.56 |                   384.82 |
| Forecasting Revenue Change (TPC-H Q6)               |                  28.83 |                  33.48 |                    43.46 |                    40.52 |
| Volume Shipping Query (TPC-H Q7)                    |                  60.05 |                  65.02 |                    80.15 |                    79.58 |
| National Market Share (TPC-H Q8)                    |                  82.91 |                  95.46 |                   440.72 |                   367.97 |
| Product Type Profit Measure (TPC-H Q9)              |                 102.03 |                 109.67 |                   177.80 |                   210.73 |
| Returned Item Reporting Query (TPC-H Q10)           |                 105.05 |                 142.83 |                   610.73 |                   423.71 |
| Important Stock Identification (TPC-H Q11)          |                  37.96 |                  45.46 |                   183.59 |                   175.65 |
| Shipping Modes and Order Priority (TPC-H Q12)       |                  56.48 |                  67.04 |                   317.96 |                   238.16 |
| Customer Distribution (TPC-H Q13)                   |                  56.19 |                  80.93 |                   333.08 |                   509.98 |
| Promotion Effect Query (TPC-H Q14)                  |                  37.00 |                  35.02 |                    53.04 |                    42.68 |
| Top Supplier Query (TPC-H Q15)                      |                  63.50 |                  61.47 |                    93.24 |                    77.64 |
| Parts/Supplier Relationship (TPC-H Q16)             |                  40.91 |                  68.71 |                   187.04 |                   110.11 |
| Small-Quantity-Order Revenue (TPC-H Q17)            |                  45.30 |                  51.04 |                   224.57 |                   192.25 |
| Large Volume Customer (TPC-H Q18)                   |                  78.31 |                  93.31 |                   325.06 |                   329.46 |
| Discounted Revenue (TPC-H Q19)                      |                  68.10 |                  78.43 |                   401.00 |                   400.20 |
| Potential Part Promotion (TPC-H Q20)                |                  54.56 |                  57.83 |                    74.58 |                    74.49 |
| Suppliers Who Kept Orders Waiting Query (TPC-H Q21) |                1640.20 |                1184.64 |                  1411.16 |                  1325.58 |
| Global Sales Opportunity Query (TPC-H Q22)          |                  83.03 |                  65.80 |                    71.62 |                    93.33 |

### Errors (failed queries)

No errors

### Warnings (result mismatch)

No warnings

### Monitoring

### Loading phase: SUT deployment

| DBMS                 |   CPU [CPUs] |   Max CPU |   Max RAM [Gb] |   Max RAM Cached [Gb] |
|:---------------------|-------------:|----------:|---------------:|----------------------:|
| clickhouse-1-1-1-1   |        52.76 |      0.82 |           0.50 |                  3.02 |
| clickhouses3-1-1-1-1 |        61.98 |      1.28 |           0.62 |                  0.67 |

### Benchmarking phase: SUT deployment

| DBMS                 | CPU [CPUs]   |   Max CPU |   Max RAM [Gb] |   Max RAM Cached [Gb] |
|:---------------------|:-------------|----------:|---------------:|----------------------:|
| clickhouse-1-1-1-1   | n/a          |      0.27 |           1.26 |                  3.80 |
| clickhouse-1-2-1-1   | n/a          |      0.12 |           0.39 |                  0.45 |
| clickhouses3-1-1-1-1 | n/a          |      1.25 |           1.34 |                  2.27 |
| clickhouses3-1-2-1-1 | n/a          |      1.52 |           1.38 |                  2.28 |

### Object Storage I/O: Loading phase: SUT deployment

| DBMS                 |   Network Rx [MiB] |   Network Tx [MiB] |   Filesystem Read [MiB] |   Filesystem Write [MiB] |   S3 Read [MiB] |   S3 Write [MiB] |   S3 Read Requests [count] |   S3 Write Requests [count] |   Read from the Local Cache of S3 [MiB] |
|:---------------------|-------------------:|-------------------:|------------------------:|-------------------------:|----------------:|-----------------:|---------------------------:|----------------------------:|----------------------------------------:|
| clickhouses3-1-1-1-1 |            2764.45 |            2502.19 |                    0.00 |                    48.38 |         1150.73 |          2475.41 |                     780.00 |                     2695.00 |                                    5.60 |

### Object Storage I/O: Benchmarking phase: SUT deployment

| DBMS                 | Network Rx [MiB]   | Network Tx [MiB]   | Filesystem Read [MiB]   | Filesystem Write [MiB]   |   S3 Read [MiB] |   S3 Write [MiB] |   S3 Read Requests [count] |   S3 Write Requests [count] |   Read from the Local Cache of S3 [MiB] |
|:---------------------|:-------------------|:-------------------|:------------------------|:-------------------------|----------------:|-----------------:|---------------------------:|----------------------------:|----------------------------------------:|
| clickhouses3-1-1-1-1 | n/a                | n/a                | n/a                     | n/a                      |          666.88 |             0.00 |                     521.00 |                        0.00 |                                 4942.70 |
| clickhouses3-1-2-1-1 | n/a                | n/a                | n/a                     | n/a                      |          942.42 |             0.00 |                     643.00 |                        0.00 |                                 8275.56 |

### Application Metrics

#### Loading phase: SUT deployment

| DBMS                 |   Queries [queries/s] |   Running Queries [count] |   Failed Queries [count] |   Rows Read [rows/s] |   Data Read, uncompressed [MiB/s] |
|:---------------------|----------------------:|--------------------------:|-------------------------:|---------------------:|----------------------------------:|
| clickhouse-1-1-1-1   |                  0.21 |                      0.00 |                     0.00 |             99860.47 |                             13.20 |
| clickhouses3-1-1-1-1 |                  0.23 |                      0.00 |                     0.00 |            104246.01 |                             13.85 |

#### Benchmarking phase: SUT deployment

| DBMS                 |   Queries [queries/s] |   Running Queries [count] |   Failed Queries [count] |   Rows Read [rows/s] |   Data Read, uncompressed [MiB/s] |
|:---------------------|----------------------:|--------------------------:|-------------------------:|---------------------:|----------------------------------:|
| clickhouse-1-1-1-1   |                  0.19 |                      0.00 |                     0.00 |             97658.10 |                             12.60 |
| clickhouse-1-2-1-1   |                  0.08 |                      0.00 |                     0.00 |           1496517.69 |                             37.86 |
| clickhouses3-1-1-1-1 |                  0.29 |                      1.00 |                     0.00 |           1535823.50 |                             48.89 |
| clickhouses3-1-2-1-1 |                  0.13 |                      1.00 |                     0.00 |           2428712.57 |                             56.74 |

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
* TEST passed: All expected metrics present (261 metric files)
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
