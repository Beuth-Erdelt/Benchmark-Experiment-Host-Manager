## Show Summary

### Workload
ClickBench Queries (10,000,000 rows of hits)
* Type: clickbench
* Duration: 1045s 
* Code: 1798635317
* This includes the 43 queries of ClickBench (https://github.com/ClickHouse/ClickBench) on the table hits, with the constants of upstream ClickBench. Each query runs three times: run 1, and the hot run = the smaller of runs 2 and 3.
* This experiment compares run time and resource consumption of the ClickBench queries in different DBMS.
  * Data is the hits table of ClickBench, downloaded by the generator (URL and SHA-256 in its log).
  * Import is limited to the first 10,000,000 rows (-xrows).
  * ClickBench data is loaded and benchmark is executed.
  * Queries use the constants of upstream ClickBench (-xqv fixed).
  * Each query runs 3 times in one stream (upstream: 3). Run 1 is the first run of a query; the hot run is the smaller of runs 2 and 3. No caches are dropped before run 1.
  * Timeout per query is 1800.
  * Load durability is relaxed (-xld; restored after the load).
  * Experiment uses bexhoma version 0.15.0.
  * System metrics are monitored by a cluster-wide installation for the SUT.
  * Application metrics are monitored by sidecar containers.
  * Experiment is limited to DBMS ['ClickHouse', 'ClickHouseS3'].
  * Import is handled by 4 processes (pods).
  * Loading is fixed to cl-worker38.
  * Benchmarking is fixed to cl-worker38.
  * SUT is fixed to cl-worker36.
  * Each query is repeated 3 times.
  * Database is persisted to disk of type nvme and size 50Gi. Persistent storage is removed at experiment start.
  * Loading is tested with [1] threads, split into [4] pods.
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
  * disk:750411
  * datadisk:2789
  * volume_size:49G
  * volume_used:2.8G
  * cpu_list:0-223
  * requests_cpu:16
  * requests_memory:64Gi
  * limits_cpu:16
  * limits_memory:64Gi
  * resources_total: 16.0 CPU, 64.0 GiB RAM requested in 1 pods
    * sut: 1 x, 16.0 CPU, 64.0 GiB RAM
  * load_durability: relaxed
  * eval_parameters
    * code:1798635317
* clickhouses3-1-1-1-1-1 uses docker image clickhouse/clickhouse-server:26.8.34.13
  * RAM:2164173156352
  * CPU:INTEL(R) XEON(R) PLATINUM 8570
  * Cores:224
  * host:6.8.0-147-generic
  * node:cl-worker36
  * disk:750415
  * datadisk:125
  * volume_size:49G
  * volume_used:125M
  * cpu_list:0-223
  * requests_cpu:16
  * requests_memory:64Gi
  * limits_cpu:16
  * limits_memory:64Gi
  * resources_total: 16.0 CPU, 64.0 GiB RAM requested in 1 pods
    * sut: 1 x, 16.0 CPU, 64.0 GiB RAM
  * load_durability: relaxed
  * eval_parameters
    * code:1798635317

### Object Storage
* ClickHouseS3-1-1
  * store: ceph
  * source: claim
  * endpoint: rook-ceph-rgw-object-store.rook-ceph.svc:80
  * region: us-east-1
  * path_style: True
  * bucket: bexhoma-e854a146-aa90-434c-9ef9-b50462b3fdb9
  * prefix: data
  * pair: 3ad9a294acf14e2f
  * reused: False
  * after loading: 11974 objects, 2878185605 bytes

### Ingestion
* ClickHouse-1: 4 of 4 units ok
* ClickHouseS3-1: 4 of 4 units ok

### SUT Container Restarts
* bexhoma-sut-clickhouse-1-1798635317-7b8445f995-7sl7t: 0
* bexhoma-sut-clickhouses3-1-1798635317-77bdff8d5c-rcfx2: 0

### Workflow

#### Actual

* DBMS ClickHouse-1 - Experiment 1 Client 1: clickbench (1 pods)
* DBMS ClickHouseS3-1 - Experiment 1 Client 1: clickbench (1 pods)

#### Planned

* DBMS ClickHouse-1 - Experiment 1 Client 1: clickbench (1 pods)
* DBMS ClickHouseS3-1 - Experiment 1 Client 1: clickbench (1 pods)

### Loading

#### Per Run

| DBMS             |   experiment_run |   SF |   time_load |   time_preload |   time_generate |   time_ingest |   time_postload |   loading_pods |   threads | tenant_id   | type_tenants   |   num_tenants | vol_tenants   |   Throughput [SF/h] | loading_inherited   |
|:-----------------|-----------------:|-----:|------------:|---------------:|----------------:|--------------:|----------------:|---------------:|----------:|:------------|:---------------|--------------:|:--------------|--------------------:|:--------------------|
| ClickHouse-1-1   |                1 |    1 |       45.00 |          24.00 |            1.00 |          6.00 |           14.00 |              4 |         0 |             | None           |             0 | False         |               80.00 | False               |
| ClickHouseS3-1-1 |                1 |    1 |       49.00 |          13.00 |            1.00 |         26.00 |            9.00 |              4 |         0 |             | None           |             0 | False         |               73.47 | False               |

### Benchmarking

#### Phase Factors

| phase              | configuration   | sut_parameters_BEXHOMA_WORKER_NAME     | sut_parameters_BEXHOMA_WORKER_SERVICE   | sut_storage_storageConfiguration   | sut_parameters_BEXHOMA_S3_ENDPOINT                 | sut_parameters_BEXHOMA_S3_REGION   | sut_parameters_BEXHOMA_S3_PATH_STYLE   | sut_parameters_BEXHOMA_S3_TLS_VERIFY   |
|:-------------------|:----------------|:---------------------------------------|:----------------------------------------|:-----------------------------------|:---------------------------------------------------|:-----------------------------------|:---------------------------------------|:---------------------------------------|
| clickhouse-1-1-1   | ClickHouse-1    | bx-w-ch-nvme-clickbench-10000000       | bx-w-ch-nvme-clickbench-10000000        | clickhouse                         | nan                                                | nan                                | nan                                    | nan                                    |
| clickhouses3-1-1-1 | ClickHouseS3-1  | bx-w-cs3-nvme-ceph-clickbench-10000000 | bx-w-cs3-nvme-ceph-clickbench-10000000  | clickhouses3                       | http://rook-ceph-rgw-object-store.rook-ceph.svc:80 | us-east-1                          | true                                   | true                                   |

One row per phase, with only the setup that differs between phases; everything else is the same for all phases. Columns are named as in the connection parameters: `pods` is the number of benchmarker pods of the phase, `host_requests_*`/`host_limits_*` are the SUT's resources, `arg_*` its DBMS arguments.

#### Per Connection

| connection             | phase              | job                  |   experiment_run |   client |   benchmark_run |   child |   SF |   num_of_queries |   num_of_executions |   time [s] |   Geo Times [s] |   Power@Size [~Q/h] |   Throughput@Size |   tenant_id |
|:-----------------------|:-------------------|:---------------------|-----------------:|---------:|----------------:|--------:|-----:|-----------------:|--------------------:|-----------:|----------------:|--------------------:|------------------:|------------:|
| clickhouse-1-1-1-1-1   | clickhouse-1-1-1   | clickhouse-1-1-1-1   |                1 |        1 |               1 |       1 | 1.00 |               43 |                 129 |          8 |            0.02 |           151718.31 |          58050.00 |          -1 |
| clickhouses3-1-1-1-1-1 | clickhouses3-1-1-1 | clickhouses3-1-1-1-1 |                1 |        1 |               1 |       1 | 1.00 |               43 |                 129 |         26 |            0.03 |           130532.24 |          17861.54 |          -1 |

#### Per Phase

| DBMS               | phase              |   experiment_run |   client |   benchmark_run |   pod_count |   SF |   num_of_queries |   num_of_executions |   time [s] |   Geo Times [s] |   Power@Size [~Q/h] |   Throughput@Size |   tenant_id |
|:-------------------|:-------------------|-----------------:|---------:|----------------:|------------:|-----:|-----------------:|--------------------:|-----------:|----------------:|--------------------:|------------------:|------------:|
| clickhouse-1-1-1   | clickhouse-1-1-1   |                1 |        1 |               1 |           1 | 1.00 |               43 |                 129 |          8 |            0.02 |           151718.31 |          58050.00 |          -1 |
| clickhouses3-1-1-1 | clickhouses3-1-1-1 |                1 |        1 |               1 |           1 | 1.00 |               43 |                 129 |         26 |            0.03 |           130532.24 |          17861.54 |          -1 |

#### Query Completion per Phase

| phase              |   pods | Q1 (ClickBench Q0)   | Q2 (ClickBench Q1)   | Q3 (ClickBench Q2)   | Q4 (ClickBench Q3)   | Q5 (ClickBench Q4)   | Q6 (ClickBench Q5)   | Q7 (ClickBench Q6)   | Q8 (ClickBench Q7)   | Q9 (ClickBench Q8)   | Q10 (ClickBench Q9)   | Q11 (ClickBench Q10)   | Q12 (ClickBench Q11)   | Q13 (ClickBench Q12)   | Q14 (ClickBench Q13)   | Q15 (ClickBench Q14)   | Q16 (ClickBench Q15)   | Q17 (ClickBench Q16)   | Q18 (ClickBench Q17)   | Q19 (ClickBench Q18)   | Q20 (ClickBench Q19)   | Q21 (ClickBench Q20)   | Q22 (ClickBench Q21)   | Q23 (ClickBench Q22)   | Q24 (ClickBench Q23)   | Q25 (ClickBench Q24)   | Q26 (ClickBench Q25)   | Q27 (ClickBench Q26)   | Q28 (ClickBench Q27)   | Q29 (ClickBench Q28)   | Q30 (ClickBench Q29)   | Q31 (ClickBench Q30)   | Q32 (ClickBench Q31)   | Q33 (ClickBench Q32)   | Q34 (ClickBench Q33)   | Q35 (ClickBench Q34)   | Q36 (ClickBench Q35)   | Q37 (ClickBench Q36)   | Q38 (ClickBench Q37)   | Q39 (ClickBench Q38)   | Q40 (ClickBench Q39)   | Q41 (ClickBench Q40)   | Q42 (ClickBench Q41)   | Q43 (ClickBench Q42)   | complete   |
|:-------------------|-------:|:---------------------|:---------------------|:---------------------|:---------------------|:---------------------|:---------------------|:---------------------|:---------------------|:---------------------|:----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------|
| clickhouse-1-1-1   |      1 | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                   | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | yes        |
| clickhouses3-1-1-1 |      1 | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                   | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | yes        |

Pods that completed each query, out of the pods the phase ran (`completed/pods`). Counted per phase, so a failure in one phase does not change another phase's row. `complete` = every pod completed every active query.

### ClickBench Runs [s]

| connection             |   queries run 1 |   run 1 sum [s] |   run 1 geo [s] |   queries hot |   hot sum [s] |   hot geo [s] |
|:-----------------------|----------------:|----------------:|----------------:|--------------:|--------------:|--------------:|
| clickhouse-1-1-1-1-1   |              43 |           1.701 |           0.028 |            43 |         1.386 |         0.023 |
| clickhouses3-1-1-1-1-1 |              43 |          18.816 |           0.092 |            43 |         1.530 |         0.026 |

Run 1 = first run of each query, hot = smaller of runs 2 and 3 (missing unless both succeeded), as upstream ClickBench. No caches are dropped before run 1. Sum and geometric mean over the queries with a value; `queries` counts them.

### ClickBench Runs per Query [s]

| Queries              |   clickhouse-1-1-1-1-1 run 1 |   clickhouse-1-1-1-1-1 hot |   clickhouses3-1-1-1-1-1 run 1 |   clickhouses3-1-1-1-1-1 hot |
|:---------------------|-----------------------------:|---------------------------:|-------------------------------:|-----------------------------:|
| Q1 (ClickBench Q0)   |                        0.045 |                      0.004 |                          0.047 |                        0.004 |
| Q2 (ClickBench Q1)   |                        0.004 |                      0.003 |                          0.005 |                        0.003 |
| Q3 (ClickBench Q2)   |                        0.012 |                      0.008 |                          0.391 |                        0.013 |
| Q4 (ClickBench Q3)   |                        0.010 |                      0.008 |                          0.196 |                        0.010 |
| Q5 (ClickBench Q4)   |                        0.035 |                      0.028 |                          0.036 |                        0.036 |
| Q6 (ClickBench Q5)   |                        0.039 |                      0.038 |                          0.395 |                        0.045 |
| Q7 (ClickBench Q6)   |                        0.010 |                      0.007 |                          0.112 |                        0.007 |
| Q8 (ClickBench Q7)   |                        0.010 |                      0.011 |                          0.011 |                        0.010 |
| Q9 (ClickBench Q8)   |                        0.044 |                      0.056 |                          0.183 |                        0.032 |
| Q10 (ClickBench Q9)  |                        0.091 |                      0.036 |                          0.054 |                        0.037 |
| Q11 (ClickBench Q10) |                        0.014 |                      0.014 |                          0.486 |                        0.017 |
| Q12 (ClickBench Q11) |                        0.015 |                      0.015 |                          0.319 |                        0.021 |
| Q13 (ClickBench Q12) |                        0.032 |                      0.033 |                          0.044 |                        0.040 |
| Q14 (ClickBench Q13) |                        0.039 |                      0.041 |                          0.042 |                        0.042 |
| Q15 (ClickBench Q14) |                        0.038 |                      0.035 |                          0.148 |                        0.040 |
| Q16 (ClickBench Q15) |                        0.020 |                      0.020 |                          0.023 |                        0.022 |
| Q17 (ClickBench Q16) |                        0.055 |                      0.053 |                          0.062 |                        0.064 |
| Q18 (ClickBench Q17) |                        0.025 |                      0.025 |                          0.035 |                        0.033 |
| Q19 (ClickBench Q18) |                        0.080 |                      0.074 |                          0.340 |                        0.091 |
| Q20 (ClickBench Q19) |                        0.007 |                      0.003 |                          0.010 |                        0.004 |
| Q21 (ClickBench Q20) |                        0.043 |                      0.020 |                          0.987 |                        0.025 |
| Q22 (ClickBench Q21) |                        0.056 |                      0.018 |                          0.442 |                        0.018 |
| Q23 (ClickBench Q22) |                        0.074 |                      0.045 |                          1.327 |                        0.063 |
| Q24 (ClickBench Q23) |                        0.047 |                      0.038 |                         10.259 |                        0.064 |
| Q25 (ClickBench Q24) |                        0.012 |                      0.011 |                          0.019 |                        0.020 |
| Q26 (ClickBench Q25) |                        0.017 |                      0.015 |                          0.027 |                        0.020 |
| Q27 (ClickBench Q26) |                        0.013 |                      0.012 |                          0.019 |                        0.018 |
| Q28 (ClickBench Q27) |                        0.014 |                      0.013 |                          0.152 |                        0.019 |
| Q29 (ClickBench Q28) |                        0.152 |                      0.126 |                          0.984 |                        0.113 |
| Q30 (ClickBench Q29) |                        0.018 |                      0.019 |                          0.028 |                        0.022 |
| Q31 (ClickBench Q30) |                        0.027 |                      0.027 |                          0.464 |                        0.033 |
| Q32 (ClickBench Q31) |                        0.047 |                      0.028 |                          0.482 |                        0.033 |
| Q33 (ClickBench Q32) |                        0.063 |                      0.062 |                          0.075 |                        0.070 |
| Q34 (ClickBench Q33) |                        0.103 |                      0.103 |                          0.100 |                        0.096 |
| Q35 (ClickBench Q34) |                        0.152 |                      0.116 |                          0.105 |                        0.105 |
| Q36 (ClickBench Q35) |                        0.048 |                      0.052 |                          0.047 |                        0.044 |
| Q37 (ClickBench Q36) |                        0.036 |                      0.025 |                          0.032 |                        0.031 |
| Q38 (ClickBench Q37) |                        0.029 |                      0.022 |                          0.024 |                        0.023 |
| Q39 (ClickBench Q38) |                        0.021 |                      0.024 |                          0.024 |                        0.024 |
| Q40 (ClickBench Q39) |                        0.060 |                      0.054 |                          0.071 |                        0.067 |
| Q41 (ClickBench Q40) |                        0.021 |                      0.018 |                          0.181 |                        0.019 |
| Q42 (ClickBench Q41) |                        0.012 |                      0.013 |                          0.017 |                        0.017 |
| Q43 (ClickBench Q42) |                        0.013 |                      0.012 |                          0.014 |                        0.015 |

### Latency of Timer Execution [ms]
| Queries              |   clickhouse-1-1-1-1-1 |   clickhouses3-1-1-1-1-1 |
|:---------------------|-----------------------:|-------------------------:|
| Q1 (ClickBench Q0)   |                  17.61 |                    18.22 |
| Q2 (ClickBench Q1)   |                   3.58 |                     3.90 |
| Q3 (ClickBench Q2)   |                   9.23 |                   139.54 |
| Q4 (ClickBench Q3)   |                   8.64 |                    72.95 |
| Q5 (ClickBench Q4)   |                  32.62 |                    35.69 |
| Q6 (ClickBench Q5)   |                  39.13 |                   161.55 |
| Q7 (ClickBench Q6)   |                   8.08 |                    42.12 |
| Q8 (ClickBench Q7)   |                  10.63 |                    10.53 |
| Q9 (ClickBench Q8)   |                  60.05 |                    83.44 |
| Q10 (ClickBench Q9)  |                  56.72 |                    43.28 |
| Q11 (ClickBench Q10) |                  14.02 |                   174.82 |
| Q12 (ClickBench Q11) |                  15.05 |                   120.29 |
| Q13 (ClickBench Q12) |                  34.53 |                    41.67 |
| Q14 (ClickBench Q13) |                  41.03 |                    41.98 |
| Q15 (ClickBench Q14) |                  36.22 |                    76.23 |
| Q16 (ClickBench Q15) |                  21.31 |                    22.51 |
| Q17 (ClickBench Q16) |                  53.92 |                    64.15 |
| Q18 (ClickBench Q17) |                  25.40 |                    34.02 |
| Q19 (ClickBench Q18) |                  84.30 |                   177.31 |
| Q20 (ClickBench Q19) |                   4.30 |                     6.11 |
| Q21 (ClickBench Q20) |                  28.68 |                   347.20 |
| Q22 (ClickBench Q21) |                  31.00 |                   160.53 |
| Q23 (ClickBench Q22) |                  55.13 |                   485.58 |
| Q24 (ClickBench Q23) |                  41.52 |                  3463.56 |
| Q25 (ClickBench Q24) |                  11.36 |                    20.78 |
| Q26 (ClickBench Q25) |                  16.33 |                    23.57 |
| Q27 (ClickBench Q26) |                  13.46 |                    19.90 |
| Q28 (ClickBench Q27) |                  13.18 |                    63.76 |
| Q29 (ClickBench Q28) |                 136.19 |                   405.61 |
| Q30 (ClickBench Q29) |                  19.01 |                    24.77 |
| Q31 (ClickBench Q30) |                  27.50 |                   176.48 |
| Q32 (ClickBench Q31) |                  34.29 |                   183.00 |
| Q33 (ClickBench Q32) |                  62.85 |                    72.03 |
| Q34 (ClickBench Q33) |                 155.08 |                   100.31 |
| Q35 (ClickBench Q34) |                 135.19 |                   115.22 |
| Q36 (ClickBench Q35) |                  53.44 |                    44.70 |
| Q37 (ClickBench Q36) |                  32.16 |                    31.35 |
| Q38 (ClickBench Q37) |                  25.66 |                    23.36 |
| Q39 (ClickBench Q38) |                  23.08 |                    24.14 |
| Q40 (ClickBench Q39) |                  57.37 |                    69.67 |
| Q41 (ClickBench Q40) |                  18.87 |                    73.09 |
| Q42 (ClickBench Q41) |                  12.93 |                    16.84 |
| Q43 (ClickBench Q42) |                  16.36 |                    14.71 |

### Errors (failed queries)

No errors

### Warnings (result mismatch)

No warnings

### Monitoring

### Loading phase: SUT deployment

| DBMS                 |   CPU [CPUs] |   Max CPU |   Max RAM [Gb] |   Max RAM Cached [Gb] |
|:---------------------|-------------:|----------:|---------------:|----------------------:|
| clickhouse-1-1-1-1   |        54.17 |      1.59 |           4.44 |                  4.80 |
| clickhouses3-1-1-1-1 |        67.72 |      1.01 |           9.89 |                  9.94 |

### Benchmarking phase: SUT deployment

| DBMS                 | CPU [CPUs]   |   Max CPU |   Max RAM [Gb] |   Max RAM Cached [Gb] |
|:---------------------|:-------------|----------:|---------------:|----------------------:|
| clickhouse-1-1-1-1   | n/a          |      0.13 |           0.59 |                  3.33 |
| clickhouses3-1-1-1-1 | n/a          |      1.42 |           1.78 |                  3.13 |

### Object Storage I/O: Loading phase: SUT deployment

| DBMS                 |   Network Rx [MiB] |   Network Tx [MiB] |   Filesystem Read [MiB] |   Filesystem Write [MiB] |   S3 Read [MiB] |   S3 Write [MiB] |   S3 Read Requests [count] |   S3 Write Requests [count] |   Read from the Local Cache of S3 [MiB] |
|:---------------------|-------------------:|-------------------:|------------------------:|-------------------------:|----------------:|-----------------:|---------------------------:|----------------------------:|----------------------------------------:|
| clickhouses3-1-1-1-1 |            3054.15 |            2784.50 |                    0.00 |                    95.18 |         1334.09 |          2744.85 |                    4492.00 |                    12018.00 |                                  147.56 |

### Object Storage I/O: Benchmarking phase: SUT deployment

| DBMS                 | Network Rx [MiB]   | Network Tx [MiB]   | Filesystem Read [MiB]   | Filesystem Write [MiB]   |   S3 Read [MiB] |   S3 Write [MiB] |   S3 Read Requests [count] |   S3 Write Requests [count] |   Read from the Local Cache of S3 [MiB] |
|:---------------------|:-------------------|:-------------------|:------------------------|:-------------------------|----------------:|-----------------:|---------------------------:|----------------------------:|----------------------------------------:|
| clickhouses3-1-1-1-1 | n/a                | n/a                | n/a                     | n/a                      |            0.00 |             0.00 |                       0.00 |                        0.00 |                                    0.00 |

### Application Metrics

#### Loading phase: SUT deployment

| DBMS                 |   Queries [queries/s] |   Running Queries [count] |   Failed Queries [count] |   Rows Read [rows/s] |   Data Read, uncompressed [MiB/s] |
|:---------------------|----------------------:|--------------------------:|-------------------------:|---------------------:|----------------------------------:|
| clickhouse-1-1-1-1   |                  0.02 |                      4.00 |                     0.00 |             41180.68 |                             28.84 |
| clickhouses3-1-1-1-1 |                  0.02 |                      0.00 |                     0.00 |             42523.72 |                             29.97 |

#### Benchmarking phase: SUT deployment

| DBMS                 |   Queries [queries/s] |   Running Queries [count] |   Failed Queries [count] |   Rows Read [rows/s] |   Data Read, uncompressed [MiB/s] |
|:---------------------|----------------------:|--------------------------:|-------------------------:|---------------------:|----------------------------------:|
| clickhouse-1-1-1-1   |                  0.02 |                      0.00 |                     0.00 |             39444.00 |                             26.63 |
| clickhouses3-1-1-1-1 |                  0.03 |                      0.00 |                     0.00 |             40783.81 |                             28.41 |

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
