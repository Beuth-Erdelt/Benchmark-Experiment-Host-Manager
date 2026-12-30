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
