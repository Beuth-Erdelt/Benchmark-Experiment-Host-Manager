## Show Summary

### Workload
SSB Queries SF=3
* Type: ssb
* Duration: 1448s 
* Code: 1798624077
* This includes the 13 queries of the Star Schema Benchmark (O'Neil et al., revision 3, 2009) with the constants of the specification (Q2.3: brand 'MFGR#2239', as used by ClickHouse and Doris; the specification's text and SQL disagree there).
* This experiment compares run time and resource consumption of SSB queries in different DBMS.
  * Schema is the star schema (-xsv normal).
  * SSB (SF=3) data is loaded and benchmark is executed.
  * Queries use the constants of the specification (-xqv spec).
  * Query ordering is Q1.1 - Q4.3.
  * Timeout per query is 1800.
  * Data transfer volume per query is also measured.
  * Load durability is relaxed (-xld; restored after the load).
  * Experiment uses bexhoma version 0.15.0.
  * System metrics are monitored by a cluster-wide installation for the SUT.
  * Application metrics are monitored by sidecar containers.
  * Experiment is limited to DBMS ['StarRocksCluster', 'StarRocksClusterS3'].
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
  * Distributed DBMS uses 3 worker nodes, 0 replicas and 0 shards per node.
  * SUT requests 16 CPU and 64Gi RAM. CPU limit is 16. RAM limit is 64Gi.
  * Object store is ceph.

### Connections
* starrockscluster-1-1-1-1-1 uses docker image starrocks/fe-ubuntu:4.1.8
  * RAM:2164173156352
  * CPU:INTEL(R) XEON(R) PLATINUM 8570
  * Cores:224
  * host:6.8.0-147-generic
  * node:cl-worker36
  * disk:751845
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
    * disk:476179
    * datadisk:1
    * volume_size:9.8G
    * volume_used:700K
    * cpu_list:0-127
  * worker 0
    * RAM:1081853997056
    * CPU:Intel(R) Xeon(R) Gold 6438Y+
    * Cores:128
    * host:6.8.0-137-generic
    * node:cl-worker37
    * disk:476179
    * datadisk:1972
    * volume_size:49G
    * volume_used:2.0G
    * cpu_list:0-127
  * worker 1
    * RAM:1081742733312
    * CPU:AMD EPYC 7502 32-Core Processor
    * Cores:128
    * host:6.8.0-146-generic
    * node:cl-worker29
    * disk:665882
    * datadisk:1972
    * volume_size:49G
    * volume_used:2.0G
    * cpu_list:0-127
  * worker 2
    * RAM:2164173156352
    * CPU:INTEL(R) XEON(R) PLATINUM 8570
    * Cores:224
    * host:6.8.0-147-generic
    * node:cl-worker36
    * disk:751846
    * datadisk:1972
    * volume_size:49G
    * volume_used:2.0G
    * cpu_list:0-223
  * resources_total: 49.25 CPU, 196.5 GiB RAM requested in 5 pods
    * fe: 1 x, 1.0 CPU, 4.0 GiB RAM
    * worker: 3 x, 48.0 CPU, 192.0 GiB RAM
    * sut: 1 x, 0.25 CPU, 0.5 GiB RAM
  * load_durability: relaxed
  * eval_parameters
    * code:1798624077
    * BEXHOMA_WORKERS:3
* starrocksclusters3-1-1-1-1-1 uses docker image starrocks/fe-ubuntu:4.1.8
  * RAM:2164173156352
  * CPU:INTEL(R) XEON(R) PLATINUM 8570
  * Cores:224
  * host:6.8.0-147-generic
  * node:cl-worker36
  * disk:752561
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
    * disk:476181
    * datadisk:1
    * volume_size:9.8G
    * volume_used:820K
    * cpu_list:0-127
  * worker 0
    * RAM:2164173156352
    * CPU:INTEL(R) XEON(R) PLATINUM 8570
    * Cores:224
    * host:6.8.0-147-generic
    * node:cl-worker36
    * disk:752561
    * datadisk:202
    * volume_size:49G
    * volume_used:202M
    * cpu_list:0-223
  * worker 1
    * RAM:1081742733312
    * CPU:AMD EPYC 7502 32-Core Processor
    * Cores:128
    * host:6.8.0-146-generic
    * node:cl-worker29
    * disk:665882
    * datadisk:177
    * volume_size:49G
    * volume_used:177M
    * cpu_list:0-127
  * worker 2
    * RAM:1081853997056
    * CPU:Intel(R) Xeon(R) Gold 6438Y+
    * Cores:128
    * host:6.8.0-137-generic
    * node:cl-worker37
    * disk:476181
    * datadisk:176
    * volume_size:49G
    * volume_used:176M
    * cpu_list:0-127
  * resources_total: 49.25 CPU, 196.5 GiB RAM requested in 5 pods
    * fe: 1 x, 1.0 CPU, 4.0 GiB RAM
    * worker: 3 x, 48.0 CPU, 192.0 GiB RAM
    * sut: 1 x, 0.25 CPU, 0.5 GiB RAM
  * load_durability: relaxed
  * eval_parameters
    * code:1798624077
    * BEXHOMA_WORKERS:3

### Object Storage
* StarRocksClusterS3-1-1
  * store: ceph
  * source: claim
  * endpoint: rook-ceph-rgw-object-store.rook-ceph.svc:80
  * region: us-east-1
  * path_style: True
  * bucket: bexhoma-9fed283d-04ff-4697-a651-3683847947ee
  * prefix: data
  * pair: 80f65c40b7674256
  * reused: False
  * after loading: 120 objects, 443376174 bytes

### Ingestion
* StarRocksCluster-1: 12 of 12 units ok
* StarRocksClusterS3-1: 12 of 12 units ok

### SUT Container Restarts
* bexhoma-sut-starrockscluster-1-1798624077-65fb74cd85-6dqx2: 0
* bx-fe-src-nvme-ssb-3-0: 0
* bx-w-src-nvme-ssb-3-0: 0
* bx-w-src-nvme-ssb-3-1: 0
* bx-w-src-nvme-ssb-3-2: 0
* bexhoma-sut-starrocksclusters3-1-1798624077-d766b9b48-tltz7: 0
* bx-fe-sc3-nvme-ceph-ssb-3-0: 0
* bx-w-sc3-nvme-ceph-ssb-3-0: 0
* bx-w-sc3-nvme-ceph-ssb-3-1: 0
* bx-w-sc3-nvme-ceph-ssb-3-2: 0

### Workflow

#### Actual

* DBMS StarRocksCluster-1 - Experiment 1 Client 1: ssb (1 pods)
* DBMS StarRocksClusterS3-1 - Experiment 1 Client 1: ssb (1 pods)

#### Planned

* DBMS StarRocksCluster-1 - Experiment 1 Client 1: ssb (1 pods)
* DBMS StarRocksClusterS3-1 - Experiment 1 Client 1: ssb (1 pods)

### Loading

#### Per Run

| DBMS                   |   experiment_run |   SF |   time_load |   time_preload |   time_generate |   time_ingest |   time_postload |   loading_pods |   threads | tenant_id   | type_tenants   |   num_tenants | vol_tenants   |   Throughput [SF/h] | loading_inherited   |
|:-----------------------|-----------------:|-----:|------------:|---------------:|----------------:|--------------:|----------------:|---------------:|----------:|:------------|:---------------|--------------:|:--------------|--------------------:|:--------------------|
| StarRocksCluster-1-1   |                1 |    3 |      101.00 |          14.00 |           37.00 |          8.00 |           42.00 |              8 |         0 |             | None           |             0 | False         |              106.93 | False               |
| StarRocksClusterS3-1-1 |                1 |    3 |       44.00 |          17.00 |            6.00 |         11.00 |           10.00 |              8 |         0 |             | None           |             0 | False         |              245.45 | False               |

### Benchmarking

#### Phase Factors

| phase                    | configuration        | sut_parameters_BEXHOMA_WORKER_LIST                                                                                                                          | sut_parameters_BEXHOMA_WORKER_LIST_SPACE                                                                                                                    | sut_parameters_BEXHOMA_WORKER_NAME   | sut_parameters_BEXHOMA_WORKER_SERVICE   | sut_parameters_BEXHOMA_WORKER_FIRST                 | sut_parameters_STATEFULSET_NAME   | sut_parameters_BEXHOMA_STORE_NAME   | sut_parameters_BEXHOMA_STORE_SERVICE   | sut_parameters_BEXHOMA_STORE_FIRST                          | sut_parameters_BEXHOMA_STORE_LIST                                                                                                                                                   | sut_parameters_BEXHOMA_FE_LIST                        | sut_parameters_BEXHOMA_FE_LIST_SPACE                  | sut_parameters_BEXHOMA_FE_NAME   | sut_parameters_BEXHOMA_FE_SERVICE   | sut_storage_storageConfiguration   | sut_parameters_BEXHOMA_S3_ENDPOINT                 | sut_parameters_BEXHOMA_S3_REGION   | sut_parameters_BEXHOMA_S3_PATH_STYLE   | sut_parameters_BEXHOMA_S3_TLS_VERIFY   |
|:-------------------------|:---------------------|:------------------------------------------------------------------------------------------------------------------------------------------------------------|:------------------------------------------------------------------------------------------------------------------------------------------------------------|:-------------------------------------|:----------------------------------------|:----------------------------------------------------|:----------------------------------|:------------------------------------|:---------------------------------------|:------------------------------------------------------------|:------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|:------------------------------------------------------|:------------------------------------------------------|:---------------------------------|:------------------------------------|:-----------------------------------|:---------------------------------------------------|:-----------------------------------|:---------------------------------------|:---------------------------------------|
| starrockscluster-1-1-1   | StarRocksCluster-1   | bx-w-src-nvme-ssb-3-0.bx-w-src-nvme-ssb-3,bx-w-src-nvme-ssb-3-1.bx-w-src-nvme-ssb-3,bx-w-src-nvme-ssb-3-2.bx-w-src-nvme-ssb-3                               | bx-w-src-nvme-ssb-3-0.bx-w-src-nvme-ssb-3 bx-w-src-nvme-ssb-3-1.bx-w-src-nvme-ssb-3 bx-w-src-nvme-ssb-3-2.bx-w-src-nvme-ssb-3                               | bx-w-src-nvme-ssb-3                  | bx-w-src-nvme-ssb-3                     | bx-w-src-nvme-ssb-3-0.bx-w-src-nvme-ssb-3           | bx-w-src-nvme-ssb-3               | bx-store-src-nvme-ssb-3             | bx-store-src-nvme-ssb-3                | bx-store-src-nvme-ssb-3-0.bx-store-src-nvme-ssb-3           | bx-store-src-nvme-ssb-3-0.bx-store-src-nvme-ssb-3,bx-store-src-nvme-ssb-3-1.bx-store-src-nvme-ssb-3,bx-store-src-nvme-ssb-3-2.bx-store-src-nvme-ssb-3                               | bx-fe-src-nvme-ssb-3-0.bx-fe-src-nvme-ssb-3           | bx-fe-src-nvme-ssb-3-0.bx-fe-src-nvme-ssb-3           | bx-fe-src-nvme-ssb-3             | bx-fe-src-nvme-ssb-3                | starrockscluster                   | nan                                                | nan                                | nan                                    | nan                                    |
| starrocksclusters3-1-1-1 | StarRocksClusterS3-1 | bx-w-sc3-nvme-ceph-ssb-3-0.bx-w-sc3-nvme-ceph-ssb-3,bx-w-sc3-nvme-ceph-ssb-3-1.bx-w-sc3-nvme-ceph-ssb-3,bx-w-sc3-nvme-ceph-ssb-3-2.bx-w-sc3-nvme-ceph-ssb-3 | bx-w-sc3-nvme-ceph-ssb-3-0.bx-w-sc3-nvme-ceph-ssb-3 bx-w-sc3-nvme-ceph-ssb-3-1.bx-w-sc3-nvme-ceph-ssb-3 bx-w-sc3-nvme-ceph-ssb-3-2.bx-w-sc3-nvme-ceph-ssb-3 | bx-w-sc3-nvme-ceph-ssb-3             | bx-w-sc3-nvme-ceph-ssb-3                | bx-w-sc3-nvme-ceph-ssb-3-0.bx-w-sc3-nvme-ceph-ssb-3 | bx-w-sc3-nvme-ceph-ssb-3          | bx-store-sc3-nvme-ceph-ssb-3        | bx-store-sc3-nvme-ceph-ssb-3           | bx-store-sc3-nvme-ceph-ssb-3-0.bx-store-sc3-nvme-ceph-ssb-3 | bx-store-sc3-nvme-ceph-ssb-3-0.bx-store-sc3-nvme-ceph-ssb-3,bx-store-sc3-nvme-ceph-ssb-3-1.bx-store-sc3-nvme-ceph-ssb-3,bx-store-sc3-nvme-ceph-ssb-3-2.bx-store-sc3-nvme-ceph-ssb-3 | bx-fe-sc3-nvme-ceph-ssb-3-0.bx-fe-sc3-nvme-ceph-ssb-3 | bx-fe-sc3-nvme-ceph-ssb-3-0.bx-fe-sc3-nvme-ceph-ssb-3 | bx-fe-sc3-nvme-ceph-ssb-3        | bx-fe-sc3-nvme-ceph-ssb-3           | starrocksclusters3                 | http://rook-ceph-rgw-object-store.rook-ceph.svc:80 | us-east-1                          | true                                   | true                                   |

One row per phase, with only the setup that differs between phases; everything else is the same for all phases. Columns are named as in the connection parameters: `pods` is the number of benchmarker pods of the phase, `host_requests_*`/`host_limits_*` are the SUT's resources, `arg_*` its DBMS arguments.

#### Per Connection

| connection                   | phase                    | job                        |   experiment_run |   client |   benchmark_run |   child |   SF |   num_of_queries |   num_of_executions |   time [s] |   Geo Times [s] |   Power@Size [~Q/h] |   Throughput@Size |   tenant_id |
|:-----------------------------|:-------------------------|:---------------------------|-----------------:|---------:|----------------:|--------:|-----:|-----------------:|--------------------:|-----------:|----------------:|--------------------:|------------------:|------------:|
| starrockscluster-1-1-1-1-1   | starrockscluster-1-1-1   | starrockscluster-1-1-1-1   |                1 |        1 |               1 |       1 | 3.00 |               13 |                  26 |          7 |            0.15 |            71556.16 |          40114.29 |          -1 |
| starrocksclusters3-1-1-1-1-1 | starrocksclusters3-1-1-1 | starrocksclusters3-1-1-1-1 |                1 |        1 |               1 |       1 | 3.00 |               13 |                  26 |          6 |            0.16 |            70783.16 |          46800.00 |          -1 |

#### Per Phase

| DBMS                     | phase                    |   experiment_run |   client |   benchmark_run |   pod_count |   SF |   num_of_queries |   num_of_executions |   time [s] |   Geo Times [s] |   Power@Size [~Q/h] |   Throughput@Size |   tenant_id |
|:-------------------------|:-------------------------|-----------------:|---------:|----------------:|------------:|-----:|-----------------:|--------------------:|-----------:|----------------:|--------------------:|------------------:|------------:|
| starrockscluster-1-1-1   | starrockscluster-1-1-1   |                1 |        1 |               1 |           1 | 3.00 |               13 |                  26 |          7 |            0.15 |            71556.16 |          40114.29 |          -1 |
| starrocksclusters3-1-1-1 | starrocksclusters3-1-1-1 |                1 |        1 |               1 |           1 | 3.00 |               13 |                  26 |          6 |            0.16 |            70783.16 |          46800.00 |          -1 |

#### Query Completion per Phase

| phase                    |   pods | Q1.1: Revenue increase from eliminating discounts in a year (SSB Q1.1)   | Q1.2: Revenue increase from eliminating discounts in a month (SSB Q1.2)   | Q1.3: Revenue increase from eliminating discounts in a week (SSB Q1.3)   | Q2.1: Revenue by year and brand for a product category and supplier region (SSB Q2.1)   | Q2.2: Revenue by year and brand for a brand range and supplier region (SSB Q2.2)   | Q2.3: Revenue by year for one brand and supplier region (SSB Q2.3)   | Q3.1: Revenue by customer and supplier nation and year within a region (SSB Q3.1)   | Q3.2: Revenue by customer and supplier city and year within a nation (SSB Q3.2)   | Q3.3: Revenue by customer and supplier city and year for two cities (SSB Q3.3)   | Q3.4: Revenue by customer and supplier city for two cities in one month (SSB Q3.4)   | Q4.1: Profit by year and customer nation for a region and two manufacturers (SSB Q4.1)   | Q4.2: Profit by year, supplier nation and category for two years (SSB Q4.2)   | Q4.3: Profit by year, supplier city and brand for a nation and category (SSB Q4.3)   | complete   |
|:-------------------------|-------:|:-------------------------------------------------------------------------|:--------------------------------------------------------------------------|:-------------------------------------------------------------------------|:----------------------------------------------------------------------------------------|:-----------------------------------------------------------------------------------|:---------------------------------------------------------------------|:------------------------------------------------------------------------------------|:----------------------------------------------------------------------------------|:---------------------------------------------------------------------------------|:-------------------------------------------------------------------------------------|:-----------------------------------------------------------------------------------------|:------------------------------------------------------------------------------|:-------------------------------------------------------------------------------------|:-----------|
| starrockscluster-1-1-1   |      1 | 1/1                                                                      | 1/1                                                                       | 1/1                                                                      | 1/1                                                                                     | 1/1                                                                                | 1/1                                                                  | 1/1                                                                                 | 1/1                                                                               | 1/1                                                                              | 1/1                                                                                  | 1/1                                                                                      | 1/1                                                                           | 1/1                                                                                  | yes        |
| starrocksclusters3-1-1-1 |      1 | 1/1                                                                      | 1/1                                                                       | 1/1                                                                      | 1/1                                                                                     | 1/1                                                                                | 1/1                                                                  | 1/1                                                                                 | 1/1                                                                               | 1/1                                                                              | 1/1                                                                                  | 1/1                                                                                      | 1/1                                                                           | 1/1                                                                                  | yes        |

Pods that completed each query, out of the pods the phase ran (`completed/pods`). Counted per phase, so a failure in one phase does not change another phase's row. `complete` = every pod completed every active query.

### Latency of Timer Execution [ms]
| Queries                                                                                |   starrockscluster-1-1-1-1-1 |   starrocksclusters3-1-1-1-1-1 |
|:---------------------------------------------------------------------------------------|-----------------------------:|-------------------------------:|
| Q1.1: Revenue increase from eliminating discounts in a year (SSB Q1.1)                 |                       177.27 |                         240.90 |
| Q1.2: Revenue increase from eliminating discounts in a month (SSB Q1.2)                |                        84.74 |                          88.53 |
| Q1.3: Revenue increase from eliminating discounts in a week (SSB Q1.3)                 |                        80.33 |                          80.32 |
| Q2.1: Revenue by year and brand for a product category and supplier region (SSB Q2.1)  |                       234.81 |                         235.78 |
| Q2.2: Revenue by year and brand for a brand range and supplier region (SSB Q2.2)       |                       195.51 |                         165.69 |
| Q2.3: Revenue by year for one brand and supplier region (SSB Q2.3)                     |                       173.11 |                         162.51 |
| Q3.1: Revenue by customer and supplier nation and year within a region (SSB Q3.1)      |                       171.41 |                         167.83 |
| Q3.2: Revenue by customer and supplier city and year within a nation (SSB Q3.2)        |                       165.66 |                         168.08 |
| Q3.3: Revenue by customer and supplier city and year for two cities (SSB Q3.3)         |                       140.45 |                         149.93 |
| Q3.4: Revenue by customer and supplier city for two cities in one month (SSB Q3.4)     |                       104.50 |                         101.45 |
| Q4.1: Profit by year and customer nation for a region and two manufacturers (SSB Q4.1) |                       220.74 |                         215.13 |
| Q4.2: Profit by year, supplier nation and category for two years (SSB Q4.2)            |                       162.59 |                         164.30 |
| Q4.3: Profit by year, supplier city and brand for a nation and category (SSB Q4.3)     |                       147.06 |                         147.27 |

### Errors (failed queries)

No errors

### Warnings (result mismatch)

No warnings

### Monitoring

### Loading phase: component fe

| DBMS                       |   CPU [CPUs] |   Max CPU |   Max RAM [Gb] |   Max RAM Cached [Gb] |
|:---------------------------|-------------:|----------:|---------------:|----------------------:|
| starrockscluster-1-1-1-1   |        15.53 |      0.13 |           0.70 |                  0.70 |
| starrocksclusters3-1-1-1-1 |        12.87 |      0.13 |           0.82 |                  0.82 |

### Loading phase: component worker

| DBMS                       |   CPU [CPUs] |   Max CPU |   Max RAM [Gb] |   Max RAM Cached [Gb] |
|:---------------------------|-------------:|----------:|---------------:|----------------------:|
| starrockscluster-1-1-1-1   |        87.60 |      2.23 |           2.12 |                  5.93 |
| starrocksclusters3-1-1-1-1 |        59.33 |      1.61 |           1.36 |                  3.33 |

### Benchmarking phase: component fe

| DBMS                       | CPU [CPUs]   |   Max CPU |   Max RAM [Gb] |   Max RAM Cached [Gb] |
|:---------------------------|:-------------|----------:|---------------:|----------------------:|
| starrockscluster-1-1-1-1   | n/a          |      0.03 |           0.73 |                  0.73 |
| starrocksclusters3-1-1-1-1 | n/a          |      0.05 |           0.84 |                  0.84 |

### Benchmarking phase: component worker

| DBMS                       | CPU [CPUs]   |   Max CPU |   Max RAM [Gb] |   Max RAM Cached [Gb] |
|:---------------------------|:-------------|----------:|---------------:|----------------------:|
| starrockscluster-1-1-1-1   | n/a          |      0.06 |           1.36 |                  5.32 |
| starrocksclusters3-1-1-1-1 | n/a          |      0.07 |           1.36 |                  3.32 |

### Object Storage I/O: Loading phase: component fe

| DBMS                       |   Network Rx [MiB] |   Network Tx [MiB] |   Filesystem Read [MiB] |   Filesystem Write [MiB] |
|:---------------------------|-------------------:|-------------------:|------------------------:|-------------------------:|
| starrocksclusters3-1-1-1-1 |               0.48 |               1.11 |                    0.00 |                     0.54 |

### Object Storage I/O: Loading phase: component worker

| DBMS                       |   Network Rx [MiB] |   Network Tx [MiB] |   Filesystem Read [MiB] |   Filesystem Write [MiB] |   Read from the Local Cache of S3 [MiB] |   S3 Read [MiB] |   S3 Write [MiB] |   S3 Read Requests [count] |   S3 Objects Written [count] |
|:---------------------------|-------------------:|-------------------:|------------------------:|-------------------------:|----------------------------------------:|----------------:|-----------------:|---------------------------:|-----------------------------:|
| starrocksclusters3-1-1-1-1 |            2795.72 |            1461.91 |                    0.00 |                     0.00 |                                    0.04 |            0.03 |           422.80 |                      38.00 |                        99.00 |

### Object Storage I/O: Benchmarking phase: component fe

| DBMS                       | Network Rx [MiB]   | Network Tx [MiB]   | Filesystem Read [MiB]   | Filesystem Write [MiB]   |
|:---------------------------|:-------------------|:-------------------|:------------------------|:-------------------------|
| starrocksclusters3-1-1-1-1 | n/a                | n/a                | n/a                     | n/a                      |

### Object Storage I/O: Benchmarking phase: component worker

| DBMS                       | Network Rx [MiB]   | Network Tx [MiB]   | Filesystem Read [MiB]   | Filesystem Write [MiB]   |   Read from the Local Cache of S3 [MiB] |   S3 Read [MiB] |   S3 Write [MiB] |   S3 Read Requests [count] |   S3 Objects Written [count] |
|:---------------------------|:-------------------|:-------------------|:------------------------|:-------------------------|----------------------------------------:|----------------:|-----------------:|---------------------------:|-----------------------------:|
| starrocksclusters3-1-1-1-1 | n/a                | n/a                | n/a                     | n/a                      |                                    0.00 |            0.00 |             0.00 |                       0.00 |                         0.00 |

### Application Metrics

#### Loading phase: component worker

| DBMS                       |   Queries [queries/s] |   Failed Queries [count] |   Query Latency, 99th Percentile [ms] |   Rows Read [rows/s] |   Data Read [MiB/s] |
|:---------------------------|----------------------:|-------------------------:|--------------------------------------:|---------------------:|--------------------:|
| starrockscluster-1-1-1-1   |                  0.06 |                     0.00 |                                200.00 |                 0.13 |                0.00 |
| starrocksclusters3-1-1-1-1 |                  0.14 |                     0.00 |                                217.00 |                 0.04 |                0.00 |

#### Benchmarking phase: component worker

| DBMS                       |   Queries [queries/s] |   Failed Queries [count] |   Query Latency, 99th Percentile [ms] |   Rows Read [rows/s] |   Data Read [MiB/s] |
|:---------------------------|----------------------:|-------------------------:|--------------------------------------:|---------------------:|--------------------:|
| starrockscluster-1-1-1-1   |                  0.01 |                     0.00 |                                 72.00 |                 0.35 |                0.00 |
| starrocksclusters3-1-1-1-1 |                  0.02 |                     0.00 |                                115.00 |                 0.13 |                0.00 |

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
* TEST passed: All expected metrics present (298 metric files)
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
