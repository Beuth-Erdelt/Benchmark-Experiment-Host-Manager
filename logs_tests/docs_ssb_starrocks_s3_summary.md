## Show Summary

### Workload
SSB Queries SF=3
* Type: ssb
* Duration: 1174s 
* Code: 1798622748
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
  * Experiment is run once.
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
  * disk:751800
  * datadisk:1946
  * volume_size:49G
  * volume_used:2.0G
  * cpu_list:0-223
  * requests_cpu:16
  * requests_memory:64Gi
  * limits_cpu:16
  * limits_memory:64Gi
  * resources_total: 16.0 CPU, 64.0 GiB RAM requested in 1 pods
    * sut: 1 x, 16.0 CPU, 64.0 GiB RAM
  * load_durability: relaxed
  * eval_parameters
    * code:1798622748
* starrockss3-1-1-1-1-1 uses docker image starrocks/allin1-ubuntu:4.1.8
  * RAM:2164173156352
  * CPU:INTEL(R) XEON(R) PLATINUM 8570
  * Cores:224
  * host:6.8.0-147-generic
  * node:cl-worker36
  * disk:752317
  * datadisk:467
  * volume_size:49G
  * volume_used:468M
  * cpu_list:0-223
  * requests_cpu:16
  * requests_memory:64Gi
  * limits_cpu:16
  * limits_memory:64Gi
  * resources_total: 16.0 CPU, 64.0 GiB RAM requested in 1 pods
    * sut: 1 x, 16.0 CPU, 64.0 GiB RAM
  * load_durability: relaxed
  * eval_parameters
    * code:1798622748

### Object Storage
* StarRocksS3-1-1
  * store: ceph
  * source: claim
  * endpoint: rook-ceph-rgw-object-store.rook-ceph.svc:80
  * region: us-east-1
  * path_style: True
  * bucket: bexhoma-9f5fb4a7-d815-430c-a527-d5fc36dc79d9
  * prefix: data
  * pair: cedc7c97adf34d6b
  * reused: False
  * after loading: 83 objects, 443309919 bytes

### Ingestion
* StarRocks-1: 12 of 12 units ok
* StarRocksS3-1: 12 of 12 units ok

### SUT Container Restarts
* bexhoma-sut-starrocks-1-1798622748-67df45685b-qzr47: 0
* bexhoma-sut-starrockss3-1-1798622748-5b464f9b96-r7nss: 0

### Workflow

#### Actual

* DBMS StarRocks-1 - Experiment 1 Client 1: ssb (1 pods)
* DBMS StarRocksS3-1 - Experiment 1 Client 1: ssb (1 pods)

#### Planned

* DBMS StarRocks-1 - Experiment 1 Client 1: ssb (1 pods)
* DBMS StarRocksS3-1 - Experiment 1 Client 1: ssb (1 pods)

### Loading

#### Per Run

| DBMS            |   experiment_run |   SF |   time_load |   time_preload |   time_generate |   time_ingest |   time_postload |   loading_pods |   threads | tenant_id   | type_tenants   |   num_tenants | vol_tenants   |   Throughput [SF/h] | loading_inherited   |
|:----------------|-----------------:|-----:|------------:|---------------:|----------------:|--------------:|----------------:|---------------:|----------:|:------------|:---------------|--------------:|:--------------|--------------------:|:--------------------|
| StarRocks-1-1   |                1 |    3 |       48.00 |           9.00 |            6.00 |          7.00 |           26.00 |              8 |         0 |             | None           |             0 | False         |              225.00 | False               |
| StarRocksS3-1-1 |                1 |    3 |       58.00 |          12.00 |           18.00 |         10.00 |           18.00 |              8 |         0 |             | None           |             0 | False         |              186.21 | False               |

### Benchmarking

#### Phase Factors

| phase             | configuration   | sut_parameters_BEXHOMA_WORKER_NAME   | sut_parameters_BEXHOMA_WORKER_SERVICE   | sut_storage_storageConfiguration   | sut_parameters_BEXHOMA_S3_ENDPOINT                 | sut_parameters_BEXHOMA_S3_REGION   | sut_parameters_BEXHOMA_S3_PATH_STYLE   | sut_parameters_BEXHOMA_S3_TLS_VERIFY   |
|:------------------|:----------------|:-------------------------------------|:----------------------------------------|:-----------------------------------|:---------------------------------------------------|:-----------------------------------|:---------------------------------------|:---------------------------------------|
| starrocks-1-1-1   | StarRocks-1     | bx-w-sr-nvme-ssb-3                   | bx-w-sr-nvme-ssb-3                      | starrocks                          | nan                                                | nan                                | nan                                    | nan                                    |
| starrockss3-1-1-1 | StarRocksS3-1   | bx-w-sr3-nvme-ceph-ssb-3             | bx-w-sr3-nvme-ceph-ssb-3                | starrockss3                        | http://rook-ceph-rgw-object-store.rook-ceph.svc:80 | us-east-1                          | true                                   | true                                   |

One row per phase, with only the setup that differs between phases; everything else is the same for all phases. Columns are named as in the connection parameters: `pods` is the number of benchmarker pods of the phase, `host_requests_*`/`host_limits_*` are the SUT's resources, `arg_*` its DBMS arguments.

#### Per Connection

| connection            | phase             | job                 |   experiment_run |   client |   benchmark_run |   child |   SF |   num_of_queries |   num_of_executions |   time [s] |   Geo Times [s] |   Power@Size [~Q/h] |   Throughput@Size |   tenant_id |
|:----------------------|:------------------|:--------------------|-----------------:|---------:|----------------:|--------:|-----:|-----------------:|--------------------:|-----------:|----------------:|--------------------:|------------------:|------------:|
| starrocks-1-1-1-1-1   | starrocks-1-1-1   | starrocks-1-1-1-1   |                1 |        1 |               1 |       1 | 3.00 |               13 |                  26 |          3 |            0.07 |           173417.21 |          93600.00 |          -1 |
| starrockss3-1-1-1-1-1 | starrockss3-1-1-1 | starrockss3-1-1-1-1 |                1 |        1 |               1 |       1 | 3.00 |               13 |                  26 |          5 |            0.07 |           163160.25 |          56160.00 |          -1 |

#### Per Phase

| DBMS              | phase             |   experiment_run |   client |   benchmark_run |   pod_count |   SF |   num_of_queries |   num_of_executions |   time [s] |   Geo Times [s] |   Power@Size [~Q/h] |   Throughput@Size |   tenant_id |
|:------------------|:------------------|-----------------:|---------:|----------------:|------------:|-----:|-----------------:|--------------------:|-----------:|----------------:|--------------------:|------------------:|------------:|
| starrocks-1-1-1   | starrocks-1-1-1   |                1 |        1 |               1 |           1 | 3.00 |               13 |                  26 |          3 |            0.07 |           173417.21 |          93600.00 |          -1 |
| starrockss3-1-1-1 | starrockss3-1-1-1 |                1 |        1 |               1 |           1 | 3.00 |               13 |                  26 |          5 |            0.07 |           163160.25 |          56160.00 |          -1 |

#### Query Completion per Phase

| phase             |   pods | Q1.1: Revenue increase from eliminating discounts in a year (SSB Q1.1)   | Q1.2: Revenue increase from eliminating discounts in a month (SSB Q1.2)   | Q1.3: Revenue increase from eliminating discounts in a week (SSB Q1.3)   | Q2.1: Revenue by year and brand for a product category and supplier region (SSB Q2.1)   | Q2.2: Revenue by year and brand for a brand range and supplier region (SSB Q2.2)   | Q2.3: Revenue by year for one brand and supplier region (SSB Q2.3)   | Q3.1: Revenue by customer and supplier nation and year within a region (SSB Q3.1)   | Q3.2: Revenue by customer and supplier city and year within a nation (SSB Q3.2)   | Q3.3: Revenue by customer and supplier city and year for two cities (SSB Q3.3)   | Q3.4: Revenue by customer and supplier city for two cities in one month (SSB Q3.4)   | Q4.1: Profit by year and customer nation for a region and two manufacturers (SSB Q4.1)   | Q4.2: Profit by year, supplier nation and category for two years (SSB Q4.2)   | Q4.3: Profit by year, supplier city and brand for a nation and category (SSB Q4.3)   | complete   |
|:------------------|-------:|:-------------------------------------------------------------------------|:--------------------------------------------------------------------------|:-------------------------------------------------------------------------|:----------------------------------------------------------------------------------------|:-----------------------------------------------------------------------------------|:---------------------------------------------------------------------|:------------------------------------------------------------------------------------|:----------------------------------------------------------------------------------|:---------------------------------------------------------------------------------|:-------------------------------------------------------------------------------------|:-----------------------------------------------------------------------------------------|:------------------------------------------------------------------------------|:-------------------------------------------------------------------------------------|:-----------|
| starrocks-1-1-1   |      1 | 1/1                                                                      | 1/1                                                                       | 1/1                                                                      | 1/1                                                                                     | 1/1                                                                                | 1/1                                                                  | 1/1                                                                                 | 1/1                                                                               | 1/1                                                                              | 1/1                                                                                  | 1/1                                                                                      | 1/1                                                                           | 1/1                                                                                  | yes        |
| starrockss3-1-1-1 |      1 | 1/1                                                                      | 1/1                                                                       | 1/1                                                                      | 1/1                                                                                     | 1/1                                                                                | 1/1                                                                  | 1/1                                                                                 | 1/1                                                                               | 1/1                                                                              | 1/1                                                                                  | 1/1                                                                                      | 1/1                                                                           | 1/1                                                                                  | yes        |

Pods that completed each query, out of the pods the phase ran (`completed/pods`). Counted per phase, so a failure in one phase does not change another phase's row. `complete` = every pod completed every active query.

### Latency of Timer Execution [ms]
| Queries                                                                                |   starrocks-1-1-1-1-1 |   starrockss3-1-1-1-1-1 |
|:---------------------------------------------------------------------------------------|----------------------:|------------------------:|
| Q1.1: Revenue increase from eliminating discounts in a year (SSB Q1.1)                 |                 78.41 |                   86.28 |
| Q1.2: Revenue increase from eliminating discounts in a month (SSB Q1.2)                |                 29.37 |                   27.97 |
| Q1.3: Revenue increase from eliminating discounts in a week (SSB Q1.3)                 |                 29.83 |                   29.04 |
| Q2.1: Revenue by year and brand for a product category and supplier region (SSB Q2.1)  |                 86.67 |                  152.74 |
| Q2.2: Revenue by year and brand for a brand range and supplier region (SSB Q2.2)       |                 61.65 |                   94.21 |
| Q2.3: Revenue by year for one brand and supplier region (SSB Q2.3)                     |                 52.71 |                   89.29 |
| Q3.1: Revenue by customer and supplier nation and year within a region (SSB Q3.1)      |                 72.75 |                  105.02 |
| Q3.2: Revenue by customer and supplier city and year within a nation (SSB Q3.2)        |                 87.20 |                   61.15 |
| Q3.3: Revenue by customer and supplier city and year for two cities (SSB Q3.3)         |                 68.34 |                   56.73 |
| Q3.4: Revenue by customer and supplier city for two cities in one month (SSB Q3.4)     |                 47.89 |                   44.75 |
| Q4.1: Profit by year and customer nation for a region and two manufacturers (SSB Q4.1) |                125.97 |                   81.47 |
| Q4.2: Profit by year, supplier nation and category for two years (SSB Q4.2)            |                 67.03 |                   67.15 |
| Q4.3: Profit by year, supplier city and brand for a nation and category (SSB Q4.3)     |                 62.49 |                   58.30 |

### Errors (failed queries)

No errors

### Warnings (result mismatch)

No warnings

### Monitoring

### Loading phase: SUT deployment

| DBMS                |   CPU [CPUs] |   Max CPU |   Max RAM [Gb] |   Max RAM Cached [Gb] |
|:--------------------|-------------:|----------:|---------------:|----------------------:|
| starrocks-1-1-1-1   |        70.75 |      1.23 |           1.50 |                  2.94 |
| starrockss3-1-1-1-1 |        53.95 |      1.11 |           1.76 |                  2.70 |

### Benchmarking phase: SUT deployment

| DBMS                | CPU [CPUs]   |   Max CPU |   Max RAM [Gb] |   Max RAM Cached [Gb] |
|:--------------------|:-------------|----------:|---------------:|----------------------:|
| starrocks-1-1-1-1   | n/a          |      0.14 |           1.54 |                  2.84 |
| starrockss3-1-1-1-1 | n/a          |      0.12 |           1.80 |                  2.74 |

### Object Storage I/O: Loading phase: SUT deployment

| DBMS                |   Network Rx [MiB] |   Network Tx [MiB] |   Filesystem Read [MiB] |   Filesystem Write [MiB] |   Read from the Local Cache of S3 [MiB] |   S3 Read [MiB] |   S3 Write [MiB] |   S3 Read Requests [count] |   S3 Objects Written [count] |
|:--------------------|-------------------:|-------------------:|------------------------:|-------------------------:|----------------------------------------:|----------------:|-----------------:|---------------------------:|-----------------------------:|
| starrockss3-1-1-1-1 |            1770.17 |             430.32 |                    0.00 |                     0.71 |                                    0.01 |            0.00 |           422.76 |                       0.00 |                        54.00 |

### Object Storage I/O: Benchmarking phase: SUT deployment

| DBMS                | Network Rx [MiB]   | Network Tx [MiB]   | Filesystem Read [MiB]   | Filesystem Write [MiB]   |   Read from the Local Cache of S3 [MiB] |   S3 Read [MiB] |   S3 Write [MiB] |   S3 Read Requests [count] |   S3 Objects Written [count] |
|:--------------------|:-------------------|:-------------------|:------------------------|:-------------------------|----------------------------------------:|----------------:|-----------------:|---------------------------:|-----------------------------:|
| starrockss3-1-1-1-1 | n/a                | n/a                | n/a                     | n/a                      |                                   29.32 |            0.00 |             0.03 |                       0.00 |                         6.00 |

### Application Metrics

#### Loading phase: SUT deployment

| DBMS                |   Queries [queries/s] |   Failed Queries [count] |   Query Latency, 99th Percentile [ms] |   Rows Read [rows/s] |   Data Read [MiB/s] |
|:--------------------|----------------------:|-------------------------:|--------------------------------------:|---------------------:|--------------------:|
| starrocks-1-1-1-1   |                  0.01 |                     0.00 |                                175.00 |                 0.07 |                0.00 |
| starrockss3-1-1-1-1 |                  0.01 |                     0.00 |                                142.00 |                 0.00 |                0.00 |

#### Benchmarking phase: SUT deployment

| DBMS                |   Queries [queries/s] |   Failed Queries [count] |   Query Latency, 99th Percentile [ms] |   Rows Read [rows/s] |   Data Read [MiB/s] |
|:--------------------|----------------------:|-------------------------:|--------------------------------------:|---------------------:|--------------------:|
| starrocks-1-1-1-1   |                  0.01 |                     0.00 |                                 55.00 |                 0.27 |                0.00 |
| starrockss3-1-1-1-1 |                  0.02 |                     0.00 |                                 65.00 |             56227.57 |                0.65 |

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
* TEST passed: All expected metrics present (170 metric files)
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
