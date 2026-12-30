## Show Summary

### Workload
SSB Queries SF=3
* Type: ssb
* Duration: 1253s 
* Code: 1798625720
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
  * Experiment is run once.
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
  * disk:750836
  * datadisk:1508
  * volume_size:49G
  * volume_used:1.5G
  * cpu_list:0-223
  * requests_cpu:16
  * requests_memory:64Gi
  * limits_cpu:16
  * limits_memory:64Gi
  * resources_total: 16.0 CPU, 64.0 GiB RAM requested in 1 pods
    * sut: 1 x, 16.0 CPU, 64.0 GiB RAM
  * load_durability: relaxed
  * eval_parameters
    * code:1798625720
* clickhouses3-1-1-1-1-1 uses docker image clickhouse/clickhouse-server:26.8.34.13
  * RAM:2164173156352
  * CPU:INTEL(R) XEON(R) PLATINUM 8570
  * Cores:224
  * host:6.8.0-147-generic
  * node:cl-worker36
  * disk:750334
  * datadisk:94
  * volume_size:49G
  * volume_used:94M
  * cpu_list:0-223
  * requests_cpu:16
  * requests_memory:64Gi
  * limits_cpu:16
  * limits_memory:64Gi
  * resources_total: 16.0 CPU, 64.0 GiB RAM requested in 1 pods
    * sut: 1 x, 16.0 CPU, 64.0 GiB RAM
  * load_durability: relaxed
  * eval_parameters
    * code:1798625720

### Object Storage
* ClickHouseS3-1-1
  * store: ceph
  * source: claim
  * endpoint: rook-ceph-rgw-object-store.rook-ceph.svc:80
  * region: us-east-1
  * path_style: True
  * bucket: bexhoma-d6b756bb-fedc-4120-ac4e-aa65882a9fac
  * prefix: data
  * pair: d92cea0bc90049d0
  * reused: False
  * after loading: 1245 objects, 1474816534 bytes

### Ingestion
* ClickHouse-1: 12 of 12 units ok
* ClickHouseS3-1: 12 of 12 units ok

### SUT Container Restarts
* bexhoma-sut-clickhouse-1-1798625720-c7f6c9f6f-5p275: 0
* bexhoma-sut-clickhouses3-1-1798625720-f6b7d4b65-9kpz6: 0

### Workflow

#### Actual

* DBMS ClickHouse-1 - Experiment 1 Client 1: ssb (1 pods)
* DBMS ClickHouseS3-1 - Experiment 1 Client 1: ssb (1 pods)

#### Planned

* DBMS ClickHouse-1 - Experiment 1 Client 1: ssb (1 pods)
* DBMS ClickHouseS3-1 - Experiment 1 Client 1: ssb (1 pods)

### Loading

#### Per Run

| DBMS             |   experiment_run |   SF |   time_load |   time_preload |   time_generate |   time_ingest |   time_postload |   loading_pods |   threads | tenant_id   | type_tenants   |   num_tenants | vol_tenants   |   Throughput [SF/h] | loading_inherited   |
|:-----------------|-----------------:|-----:|------------:|---------------:|----------------:|--------------:|----------------:|---------------:|----------:|:------------|:---------------|--------------:|:--------------|--------------------:|:--------------------|
| ClickHouse-1-1   |                1 |    3 |       79.00 |          11.00 |           53.00 |          5.00 |           10.00 |              8 |         0 |             | None           |             0 | False         |              136.71 | False               |
| ClickHouseS3-1-1 |                1 |    3 |       60.00 |          13.00 |           23.00 |         10.00 |           14.00 |              8 |         0 |             | None           |             0 | False         |              180.00 | False               |

### Benchmarking

#### Phase Factors

| phase              | configuration   | sut_parameters_BEXHOMA_WORKER_NAME   | sut_parameters_BEXHOMA_WORKER_SERVICE   | sut_storage_storageConfiguration   | sut_parameters_BEXHOMA_S3_ENDPOINT                 | sut_parameters_BEXHOMA_S3_REGION   | sut_parameters_BEXHOMA_S3_PATH_STYLE   | sut_parameters_BEXHOMA_S3_TLS_VERIFY   |
|:-------------------|:----------------|:-------------------------------------|:----------------------------------------|:-----------------------------------|:---------------------------------------------------|:-----------------------------------|:---------------------------------------|:---------------------------------------|
| clickhouse-1-1-1   | ClickHouse-1    | bx-w-ch-nvme-ssb-3                   | bx-w-ch-nvme-ssb-3                      | clickhouse                         | nan                                                | nan                                | nan                                    | nan                                    |
| clickhouses3-1-1-1 | ClickHouseS3-1  | bx-w-cs3-nvme-ceph-ssb-3             | bx-w-cs3-nvme-ceph-ssb-3                | clickhouses3                       | http://rook-ceph-rgw-object-store.rook-ceph.svc:80 | us-east-1                          | true                                   | true                                   |

One row per phase, with only the setup that differs between phases; everything else is the same for all phases. Columns are named as in the connection parameters: `pods` is the number of benchmarker pods of the phase, `host_requests_*`/`host_limits_*` are the SUT's resources, `arg_*` its DBMS arguments.

#### Per Connection

| connection             | phase              | job                  |   experiment_run |   client |   benchmark_run |   child |   SF |   num_of_queries |   num_of_executions |   time [s] |   Geo Times [s] |   Power@Size [~Q/h] |   Throughput@Size |   tenant_id |
|:-----------------------|:-------------------|:---------------------|-----------------:|---------:|----------------:|--------:|-----:|-----------------:|--------------------:|-----------:|----------------:|--------------------:|------------------:|------------:|
| clickhouse-1-1-1-1-1   | clickhouse-1-1-1   | clickhouse-1-1-1-1   |                1 |        1 |               1 |       1 | 3.00 |               13 |                  26 |          4 |            0.04 |           299535.09 |          70200.00 |          -1 |
| clickhouses3-1-1-1-1-1 | clickhouses3-1-1-1 | clickhouses3-1-1-1-1 |                1 |        1 |               1 |       1 | 3.00 |               13 |                  26 |          9 |            0.13 |            88241.89 |          31200.00 |          -1 |

#### Per Phase

| DBMS               | phase              |   experiment_run |   client |   benchmark_run |   pod_count |   SF |   num_of_queries |   num_of_executions |   time [s] |   Geo Times [s] |   Power@Size [~Q/h] |   Throughput@Size |   tenant_id |
|:-------------------|:-------------------|-----------------:|---------:|----------------:|------------:|-----:|-----------------:|--------------------:|-----------:|----------------:|--------------------:|------------------:|------------:|
| clickhouse-1-1-1   | clickhouse-1-1-1   |                1 |        1 |               1 |           1 | 3.00 |               13 |                  26 |          4 |            0.04 |           299535.09 |          70200.00 |          -1 |
| clickhouses3-1-1-1 | clickhouses3-1-1-1 |                1 |        1 |               1 |           1 | 3.00 |               13 |                  26 |          9 |            0.13 |            88241.89 |          31200.00 |          -1 |

#### Query Completion per Phase

| phase              |   pods | Q1.1: Revenue increase from eliminating discounts in a year (SSB Q1.1)   | Q1.2: Revenue increase from eliminating discounts in a month (SSB Q1.2)   | Q1.3: Revenue increase from eliminating discounts in a week (SSB Q1.3)   | Q2.1: Revenue by year and brand for a product category and supplier region (SSB Q2.1)   | Q2.2: Revenue by year and brand for a brand range and supplier region (SSB Q2.2)   | Q2.3: Revenue by year for one brand and supplier region (SSB Q2.3)   | Q3.1: Revenue by customer and supplier nation and year within a region (SSB Q3.1)   | Q3.2: Revenue by customer and supplier city and year within a nation (SSB Q3.2)   | Q3.3: Revenue by customer and supplier city and year for two cities (SSB Q3.3)   | Q3.4: Revenue by customer and supplier city for two cities in one month (SSB Q3.4)   | Q4.1: Profit by year and customer nation for a region and two manufacturers (SSB Q4.1)   | Q4.2: Profit by year, supplier nation and category for two years (SSB Q4.2)   | Q4.3: Profit by year, supplier city and brand for a nation and category (SSB Q4.3)   | complete   |
|:-------------------|-------:|:-------------------------------------------------------------------------|:--------------------------------------------------------------------------|:-------------------------------------------------------------------------|:----------------------------------------------------------------------------------------|:-----------------------------------------------------------------------------------|:---------------------------------------------------------------------|:------------------------------------------------------------------------------------|:----------------------------------------------------------------------------------|:---------------------------------------------------------------------------------|:-------------------------------------------------------------------------------------|:-----------------------------------------------------------------------------------------|:------------------------------------------------------------------------------|:-------------------------------------------------------------------------------------|:-----------|
| clickhouse-1-1-1   |      1 | 1/1                                                                      | 1/1                                                                       | 1/1                                                                      | 1/1                                                                                     | 1/1                                                                                | 1/1                                                                  | 1/1                                                                                 | 1/1                                                                               | 1/1                                                                              | 1/1                                                                                  | 1/1                                                                                      | 1/1                                                                           | 1/1                                                                                  | yes        |
| clickhouses3-1-1-1 |      1 | 1/1                                                                      | 1/1                                                                       | 1/1                                                                      | 1/1                                                                                     | 1/1                                                                                | 1/1                                                                  | 1/1                                                                                 | 1/1                                                                               | 1/1                                                                              | 1/1                                                                                  | 1/1                                                                                      | 1/1                                                                           | 1/1                                                                                  | yes        |

Pods that completed each query, out of the pods the phase ran (`completed/pods`). Counted per phase, so a failure in one phase does not change another phase's row. `complete` = every pod completed every active query.

### Latency of Timer Execution [ms]
| Queries                                                                                |   clickhouse-1-1-1-1-1 |   clickhouses3-1-1-1-1-1 |
|:---------------------------------------------------------------------------------------|-----------------------:|-------------------------:|
| Q1.1: Revenue increase from eliminating discounts in a year (SSB Q1.1)                 |                  50.61 |                   779.01 |
| Q1.2: Revenue increase from eliminating discounts in a month (SSB Q1.2)                |                  41.24 |                    86.66 |
| Q1.3: Revenue increase from eliminating discounts in a week (SSB Q1.3)                 |                  27.09 |                    55.01 |
| Q2.1: Revenue by year and brand for a product category and supplier region (SSB Q2.1)  |                  40.44 |                   744.21 |
| Q2.2: Revenue by year and brand for a brand range and supplier region (SSB Q2.2)       |                  41.15 |                    52.21 |
| Q2.3: Revenue by year for one brand and supplier region (SSB Q2.3)                     |                  34.28 |                    48.97 |
| Q3.1: Revenue by customer and supplier nation and year within a region (SSB Q3.1)      |                  36.55 |                   424.12 |
| Q3.2: Revenue by customer and supplier city and year within a nation (SSB Q3.2)        |                  25.73 |                   149.37 |
| Q3.3: Revenue by customer and supplier city and year for two cities (SSB Q3.3)         |                  22.71 |                    38.50 |
| Q3.4: Revenue by customer and supplier city for two cities in one month (SSB Q3.4)     |                  24.01 |                    37.27 |
| Q4.1: Profit by year and customer nation for a region and two manufacturers (SSB Q4.1) |                  46.98 |                   470.30 |
| Q4.2: Profit by year, supplier nation and category for two years (SSB Q4.2)            |                  47.24 |                    67.91 |
| Q4.3: Profit by year, supplier city and brand for a nation and category (SSB Q4.3)     |                  47.41 |                    67.40 |

### Errors (failed queries)

No errors

### Warnings (result mismatch)

No warnings

### Monitoring

### Loading phase: SUT deployment

| DBMS                 |   CPU [CPUs] |   Max CPU |   Max RAM [Gb] |   Max RAM Cached [Gb] |
|:---------------------|-------------:|----------:|---------------:|----------------------:|
| clickhouse-1-1-1-1   |        44.87 |      0.37 |           2.16 |                  2.40 |
| clickhouses3-1-1-1-1 |        60.78 |      0.90 |           0.51 |                  0.59 |

### Benchmarking phase: SUT deployment

| DBMS                 | CPU [CPUs]   |   Max CPU |   Max RAM [Gb] |   Max RAM Cached [Gb] |
|:---------------------|:-------------|----------:|---------------:|----------------------:|
| clickhouse-1-1-1-1   | n/a          |      0.11 |           0.46 |                  1.94 |
| clickhouses3-1-1-1-1 | n/a          |      0.20 |           0.83 |                  1.08 |

### Object Storage I/O: Loading phase: SUT deployment

| DBMS                 |   Network Rx [MiB] |   Network Tx [MiB] |   Filesystem Read [MiB] |   Filesystem Write [MiB] |   S3 Read [MiB] |   S3 Write [MiB] |   S3 Read Requests [count] |   S3 Write Requests [count] |   Read from the Local Cache of S3 [MiB] |
|:---------------------|-------------------:|-------------------:|------------------------:|-------------------------:|----------------:|-----------------:|---------------------------:|----------------------------:|----------------------------------------:|
| clickhouses3-1-1-1-1 |            1602.80 |            1426.04 |                    0.01 |                    60.46 |          701.22 |          1406.49 |                     412.00 |                     1245.00 |                                    4.88 |

### Object Storage I/O: Benchmarking phase: SUT deployment

| DBMS                 | Network Rx [MiB]   | Network Tx [MiB]   | Filesystem Read [MiB]   | Filesystem Write [MiB]   |   S3 Read [MiB] |   S3 Write [MiB] |   S3 Read Requests [count] |   S3 Write Requests [count] |   Read from the Local Cache of S3 [MiB] |
|:---------------------|:-------------------|:-------------------|:------------------------|:-------------------------|----------------:|-----------------:|---------------------------:|----------------------------:|----------------------------------------:|
| clickhouses3-1-1-1-1 | n/a                | n/a                | n/a                     | n/a                      |            0.00 |             0.00 |                       0.00 |                        0.00 |                                    0.00 |

### Application Metrics

#### Loading phase: SUT deployment

| DBMS                 |   Queries [queries/s] |   Running Queries [count] |   Failed Queries [count] |   Rows Read [rows/s] |   Data Read, uncompressed [MiB/s] |
|:---------------------|----------------------:|--------------------------:|-------------------------:|---------------------:|----------------------------------:|
| clickhouse-1-1-1-1   |                  0.06 |                      0.00 |                     0.00 |             73958.12 |                              6.72 |
| clickhouses3-1-1-1-1 |                  0.06 |                      0.00 |                     0.00 |             73750.89 |                              6.71 |

#### Benchmarking phase: SUT deployment

| DBMS                 |   Queries [queries/s] |   Running Queries [count] |   Failed Queries [count] |   Rows Read [rows/s] |   Data Read, uncompressed [MiB/s] |
|:---------------------|----------------------:|--------------------------:|-------------------------:|---------------------:|----------------------------------:|
| clickhouse-1-1-1-1   |                  0.05 |                      0.00 |                     0.00 |             70051.47 |                              6.18 |
| clickhouses3-1-1-1-1 |                  0.07 |                      0.00 |                     0.00 |             72061.62 |                              6.55 |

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
* TEST passed: All expected metrics present (174 metric files)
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
