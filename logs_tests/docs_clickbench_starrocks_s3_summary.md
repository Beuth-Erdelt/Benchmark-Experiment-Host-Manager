## Show Summary

### Workload
ClickBench Queries (10,000,000 rows of hits)
* Type: clickbench
* Duration: 2935s 
* Code: 1798631083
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
  * Experiment is limited to DBMS ['StarRocks', 'StarRocksS3'].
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
* starrocks-1-1-1-1-1 uses docker image starrocks/allin1-ubuntu:4.1.8
  * RAM:2164173156352
  * CPU:INTEL(R) XEON(R) PLATINUM 8570
  * Cores:224
  * host:6.8.0-147-generic
  * node:cl-worker36
  * disk:751419
  * datadisk:4279
  * volume_size:49G
  * volume_used:4.2G
  * cpu_list:0-223
  * requests_cpu:16
  * requests_memory:64Gi
  * limits_cpu:16
  * limits_memory:64Gi
  * resources_total: 16.0 CPU, 64.0 GiB RAM requested in 1 pods
    * sut: 1 x, 16.0 CPU, 64.0 GiB RAM
  * load_durability: relaxed
  * eval_parameters
    * code:1798631083
* starrockss3-1-1-1-1-1 uses docker image starrocks/allin1-ubuntu:4.1.8
  * RAM:2164173156352
  * CPU:INTEL(R) XEON(R) PLATINUM 8570
  * Cores:224
  * host:6.8.0-147-generic
  * node:cl-worker36
  * disk:751421
  * datadisk:1572
  * volume_size:49G
  * volume_used:1.6G
  * cpu_list:0-223
  * requests_cpu:16
  * requests_memory:64Gi
  * limits_cpu:16
  * limits_memory:64Gi
  * resources_total: 16.0 CPU, 64.0 GiB RAM requested in 1 pods
    * sut: 1 x, 16.0 CPU, 64.0 GiB RAM
  * load_durability: relaxed
  * eval_parameters
    * code:1798631083

### Object Storage
* StarRocksS3-1-1
  * store: ceph
  * source: claim
  * endpoint: rook-ceph-rgw-object-store.rook-ceph.svc:80
  * region: us-east-1
  * path_style: True
  * bucket: bexhoma-ed83aa39-521c-4889-9cfa-c801b4c3dc7b
  * prefix: data
  * pair: dbe0229e6862479e
  * reused: False
  * after loading: 76 objects, 1601672913 bytes

### Ingestion
* StarRocks-1: 4 of 4 units ok
* StarRocksS3-1: 4 of 4 units ok

### SUT Container Restarts
* bexhoma-sut-starrocks-1-1798631083-5c7ffb574-76tv7: 0
* bexhoma-sut-starrockss3-1-1798631083-b7b48bcdd-qbrm4: 0

### Workflow

#### Actual

* DBMS StarRocks-1 - Experiment 1 Client 1: clickbench (1 pods)
* DBMS StarRocksS3-1 - Experiment 1 Client 1: clickbench (1 pods)

#### Planned

* DBMS StarRocks-1 - Experiment 1 Client 1: clickbench (1 pods)
* DBMS StarRocksS3-1 - Experiment 1 Client 1: clickbench (1 pods)

### Loading

#### Per Run

| DBMS            |   experiment_run |   SF |   time_load |   time_preload |   time_generate |   time_ingest |   time_postload |   loading_pods |   threads | tenant_id   | type_tenants   |   num_tenants | vol_tenants   |   Throughput [SF/h] | loading_inherited   |
|:----------------|-----------------:|-----:|------------:|---------------:|----------------:|--------------:|----------------:|---------------:|----------:|:------------|:---------------|--------------:|:--------------|--------------------:|:--------------------|
| StarRocks-1-1   |                1 |    1 |       92.00 |          33.00 |            1.00 |         16.00 |           42.00 |              4 |         0 |             | None           |             0 | False         |               39.13 | False               |
| StarRocksS3-1-1 |                1 |    1 |      214.00 |          27.00 |            1.00 |        139.00 |           47.00 |              4 |         0 |             | None           |             0 | False         |               16.82 | False               |

### Benchmarking

#### Phase Factors

| phase             | configuration   | sut_parameters_BEXHOMA_WORKER_NAME     | sut_parameters_BEXHOMA_WORKER_SERVICE   | sut_storage_storageConfiguration   | sut_parameters_BEXHOMA_S3_ENDPOINT                 | sut_parameters_BEXHOMA_S3_REGION   | sut_parameters_BEXHOMA_S3_PATH_STYLE   | sut_parameters_BEXHOMA_S3_TLS_VERIFY   |
|:------------------|:----------------|:---------------------------------------|:----------------------------------------|:-----------------------------------|:---------------------------------------------------|:-----------------------------------|:---------------------------------------|:---------------------------------------|
| starrocks-1-1-1   | StarRocks-1     | bx-w-sr-nvme-clickbench-10000000       | bx-w-sr-nvme-clickbench-10000000        | starrocks                          | nan                                                | nan                                | nan                                    | nan                                    |
| starrockss3-1-1-1 | StarRocksS3-1   | bx-w-sr3-nvme-ceph-clickbench-10000000 | bx-w-sr3-nvme-ceph-clickbench-10000000  | starrockss3                        | http://rook-ceph-rgw-object-store.rook-ceph.svc:80 | us-east-1                          | true                                   | true                                   |

One row per phase, with only the setup that differs between phases; everything else is the same for all phases. Columns are named as in the connection parameters: `pods` is the number of benchmarker pods of the phase, `host_requests_*`/`host_limits_*` are the SUT's resources, `arg_*` its DBMS arguments.

#### Per Connection

| connection            | phase             | job                 |   experiment_run |   client |   benchmark_run |   child |   SF |   num_of_queries |   num_of_executions |   time [s] |   Geo Times [s] |   Power@Size [~Q/h] |   Throughput@Size |   tenant_id |
|:----------------------|:------------------|:--------------------|-----------------:|---------:|----------------:|--------:|-----:|-----------------:|--------------------:|-----------:|----------------:|--------------------:|------------------:|------------:|
| starrocks-1-1-1-1-1   | starrocks-1-1-1   | starrocks-1-1-1-1   |                1 |        1 |               1 |       1 | 1.00 |               43 |                 129 |         13 |            0.05 |            74407.43 |          35723.08 |          -1 |
| starrockss3-1-1-1-1-1 | starrockss3-1-1-1 | starrockss3-1-1-1-1 |                1 |        1 |               1 |       1 | 1.00 |               43 |                 129 |         14 |            0.05 |            70480.61 |          33171.43 |          -1 |

#### Per Phase

| DBMS              | phase             |   experiment_run |   client |   benchmark_run |   pod_count |   SF |   num_of_queries |   num_of_executions |   time [s] |   Geo Times [s] |   Power@Size [~Q/h] |   Throughput@Size |   tenant_id |
|:------------------|:------------------|-----------------:|---------:|----------------:|------------:|-----:|-----------------:|--------------------:|-----------:|----------------:|--------------------:|------------------:|------------:|
| starrocks-1-1-1   | starrocks-1-1-1   |                1 |        1 |               1 |           1 | 1.00 |               43 |                 129 |         13 |            0.05 |            74407.43 |          35723.08 |          -1 |
| starrockss3-1-1-1 | starrockss3-1-1-1 |                1 |        1 |               1 |           1 | 1.00 |               43 |                 129 |         14 |            0.05 |            70480.61 |          33171.43 |          -1 |

#### Query Completion per Phase

| phase             |   pods | Q1 (ClickBench Q0)   | Q2 (ClickBench Q1)   | Q3 (ClickBench Q2)   | Q4 (ClickBench Q3)   | Q5 (ClickBench Q4)   | Q6 (ClickBench Q5)   | Q7 (ClickBench Q6)   | Q8 (ClickBench Q7)   | Q9 (ClickBench Q8)   | Q10 (ClickBench Q9)   | Q11 (ClickBench Q10)   | Q12 (ClickBench Q11)   | Q13 (ClickBench Q12)   | Q14 (ClickBench Q13)   | Q15 (ClickBench Q14)   | Q16 (ClickBench Q15)   | Q17 (ClickBench Q16)   | Q18 (ClickBench Q17)   | Q19 (ClickBench Q18)   | Q20 (ClickBench Q19)   | Q21 (ClickBench Q20)   | Q22 (ClickBench Q21)   | Q23 (ClickBench Q22)   | Q24 (ClickBench Q23)   | Q25 (ClickBench Q24)   | Q26 (ClickBench Q25)   | Q27 (ClickBench Q26)   | Q28 (ClickBench Q27)   | Q29 (ClickBench Q28)   | Q30 (ClickBench Q29)   | Q31 (ClickBench Q30)   | Q32 (ClickBench Q31)   | Q33 (ClickBench Q32)   | Q34 (ClickBench Q33)   | Q35 (ClickBench Q34)   | Q36 (ClickBench Q35)   | Q37 (ClickBench Q36)   | Q38 (ClickBench Q37)   | Q39 (ClickBench Q38)   | Q40 (ClickBench Q39)   | Q41 (ClickBench Q40)   | Q42 (ClickBench Q41)   | Q43 (ClickBench Q42)   | complete   |
|:------------------|-------:|:---------------------|:---------------------|:---------------------|:---------------------|:---------------------|:---------------------|:---------------------|:---------------------|:---------------------|:----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------|
| starrocks-1-1-1   |      1 | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                   | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | yes        |
| starrockss3-1-1-1 |      1 | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                   | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | yes        |

Pods that completed each query, out of the pods the phase ran (`completed/pods`). Counted per phase, so a failure in one phase does not change another phase's row. `complete` = every pod completed every active query.

### ClickBench Runs [s]

| connection            |   queries run 1 |   run 1 sum [s] |   run 1 geo [s] |   queries hot |   hot sum [s] |   hot geo [s] |
|:----------------------|----------------:|----------------:|----------------:|--------------:|--------------:|--------------:|
| starrocks-1-1-1-1-1   |              43 |           3.773 |           0.059 |            43 |         2.968 |         0.043 |
| starrockss3-1-1-1-1-1 |              43 |           4.531 |           0.065 |            43 |         3.200 |         0.046 |

Run 1 = first run of each query, hot = smaller of runs 2 and 3 (missing unless both succeeded), as upstream ClickBench. No caches are dropped before run 1. Sum and geometric mean over the queries with a value; `queries` counts them.

### ClickBench Runs per Query [s]

| Queries              |   starrocks-1-1-1-1-1 run 1 |   starrocks-1-1-1-1-1 hot |   starrockss3-1-1-1-1-1 run 1 |   starrockss3-1-1-1-1-1 hot |
|:---------------------|----------------------------:|--------------------------:|------------------------------:|----------------------------:|
| Q1 (ClickBench Q0)   |                       0.071 |                     0.003 |                         0.060 |                       0.006 |
| Q2 (ClickBench Q1)   |                       0.035 |                     0.024 |                         0.107 |                       0.029 |
| Q3 (ClickBench Q2)   |                       0.029 |                     0.026 |                         0.044 |                       0.028 |
| Q4 (ClickBench Q3)   |                       0.030 |                     0.024 |                         0.036 |                       0.025 |
| Q5 (ClickBench Q4)   |                       0.051 |                     0.036 |                         0.049 |                       0.035 |
| Q6 (ClickBench Q5)   |                       0.073 |                     0.072 |                         0.070 |                       0.065 |
| Q7 (ClickBench Q6)   |                       0.030 |                     0.004 |                         0.029 |                       0.008 |
| Q8 (ClickBench Q7)   |                       0.032 |                     0.017 |                         0.048 |                       0.028 |
| Q9 (ClickBench Q8)   |                       0.055 |                     0.045 |                         0.058 |                       0.039 |
| Q10 (ClickBench Q9)  |                       0.090 |                     0.064 |                         0.080 |                       0.071 |
| Q11 (ClickBench Q10) |                       0.060 |                     0.052 |                         0.035 |                       0.031 |
| Q12 (ClickBench Q11) |                       0.056 |                     0.047 |                         0.032 |                       0.029 |
| Q13 (ClickBench Q12) |                       0.048 |                     0.043 |                         0.046 |                       0.042 |
| Q14 (ClickBench Q13) |                       0.085 |                     0.079 |                         0.062 |                       0.061 |
| Q15 (ClickBench Q14) |                       0.063 |                     0.048 |                         0.062 |                       0.058 |
| Q16 (ClickBench Q15) |                       0.061 |                     0.056 |                         0.044 |                       0.035 |
| Q17 (ClickBench Q16) |                       0.083 |                     0.092 |                         0.104 |                       0.091 |
| Q18 (ClickBench Q17) |                       0.017 |                     0.016 |                         0.033 |                       0.034 |
| Q19 (ClickBench Q18) |                       0.111 |                     0.116 |                         0.181 |                       0.152 |
| Q20 (ClickBench Q19) |                       0.009 |                     0.006 |                         0.011 |                       0.008 |
| Q21 (ClickBench Q20) |                       0.082 |                     0.034 |                         0.194 |                       0.058 |
| Q22 (ClickBench Q21) |                       0.034 |                     0.029 |                         0.068 |                       0.062 |
| Q23 (ClickBench Q22) |                       0.179 |                     0.079 |                         0.238 |                       0.111 |
| Q24 (ClickBench Q23) |                       0.206 |                     0.063 |                         0.450 |                       0.200 |
| Q25 (ClickBench Q24) |                       0.021 |                     0.029 |                         0.022 |                       0.017 |
| Q26 (ClickBench Q25) |                       0.050 |                     0.035 |                         0.031 |                       0.025 |
| Q27 (ClickBench Q26) |                       0.025 |                     0.020 |                         0.025 |                       0.019 |
| Q28 (ClickBench Q27) |                       0.078 |                     0.084 |                         0.040 |                       0.036 |
| Q29 (ClickBench Q28) |                       0.814 |                     0.633 |                         0.931 |                       0.642 |
| Q30 (ClickBench Q29) |                       0.051 |                     0.041 |                         0.054 |                       0.037 |
| Q31 (ClickBench Q30) |                       0.059 |                     0.052 |                         0.049 |                       0.040 |
| Q32 (ClickBench Q31) |                       0.069 |                     0.063 |                         0.049 |                       0.047 |
| Q33 (ClickBench Q32) |                       0.208 |                     0.210 |                         0.208 |                       0.233 |
| Q34 (ClickBench Q33) |                       0.225 |                     0.173 |                         0.249 |                       0.245 |
| Q35 (ClickBench Q34) |                       0.178 |                     0.194 |                         0.237 |                       0.185 |
| Q36 (ClickBench Q35) |                       0.054 |                     0.039 |                         0.086 |                       0.075 |
| Q37 (ClickBench Q36) |                       0.043 |                     0.043 |                         0.064 |                       0.060 |
| Q38 (ClickBench Q37) |                       0.046 |                     0.046 |                         0.040 |                       0.040 |
| Q39 (ClickBench Q38) |                       0.041 |                     0.041 |                         0.040 |                       0.040 |
| Q40 (ClickBench Q39) |                       0.119 |                     0.103 |                         0.169 |                       0.073 |
| Q41 (ClickBench Q40) |                       0.048 |                     0.035 |                         0.040 |                       0.027 |
| Q42 (ClickBench Q41) |                       0.025 |                     0.024 |                         0.029 |                       0.029 |
| Q43 (ClickBench Q42) |                       0.028 |                     0.028 |                         0.027 |                       0.025 |

### Latency of Timer Execution [ms]
| Queries              |   starrocks-1-1-1-1-1 |   starrockss3-1-1-1-1-1 |
|:---------------------|----------------------:|------------------------:|
| Q1 (ClickBench Q0)   |                 26.22 |                   23.92 |
| Q2 (ClickBench Q1)   |                 27.94 |                   58.43 |
| Q3 (ClickBench Q2)   |                 26.76 |                   33.48 |
| Q4 (ClickBench Q3)   |                 26.38 |                   29.90 |
| Q5 (ClickBench Q4)   |                 42.92 |                   40.03 |
| Q6 (ClickBench Q5)   |                 74.05 |                   68.98 |
| Q7 (ClickBench Q6)   |                 19.56 |                   19.60 |
| Q8 (ClickBench Q7)   |                 25.02 |                   36.60 |
| Q9 (ClickBench Q8)   |                 49.27 |                   50.35 |
| Q10 (ClickBench Q9)  |                 75.44 |                   74.76 |
| Q11 (ClickBench Q10) |                 56.28 |                   32.83 |
| Q12 (ClickBench Q11) |                 52.99 |                   30.38 |
| Q13 (ClickBench Q12) |                 45.52 |                   44.24 |
| Q14 (ClickBench Q13) |                 82.82 |                   63.04 |
| Q15 (ClickBench Q14) |                 52.95 |                   60.09 |
| Q16 (ClickBench Q15) |                 59.40 |                   39.52 |
| Q17 (ClickBench Q16) |                 89.82 |                   95.65 |
| Q18 (ClickBench Q17) |                 16.58 |                   33.98 |
| Q19 (ClickBench Q18) |                114.91 |                  166.79 |
| Q20 (ClickBench Q19) |                  7.30 |                    8.68 |
| Q21 (ClickBench Q20) |                 50.12 |                  105.64 |
| Q22 (ClickBench Q21) |                 31.28 |                   64.26 |
| Q23 (ClickBench Q22) |                113.29 |                  153.54 |
| Q24 (ClickBench Q23) |                111.97 |                  302.54 |
| Q25 (ClickBench Q24) |                 28.85 |                   19.06 |
| Q26 (ClickBench Q25) |                 40.75 |                   28.23 |
| Q27 (ClickBench Q26) |                 25.05 |                   21.73 |
| Q28 (ClickBench Q27) |                 85.93 |                   37.54 |
| Q29 (ClickBench Q28) |                709.97 |                  880.76 |
| Q30 (ClickBench Q29) |                 45.49 |                   44.02 |
| Q31 (ClickBench Q30) |                 55.37 |                   43.75 |
| Q32 (ClickBench Q31) |                 66.22 |                   51.39 |
| Q33 (ClickBench Q32) |                212.56 |                  227.37 |
| Q34 (ClickBench Q33) |                208.03 |                  249.00 |
| Q35 (ClickBench Q34) |                195.46 |                  206.37 |
| Q36 (ClickBench Q35) |                 48.44 |                   81.09 |
| Q37 (ClickBench Q36) |                 49.95 |                   61.30 |
| Q38 (ClickBench Q37) |                 46.60 |                   40.92 |
| Q39 (ClickBench Q38) |                 40.89 |                   40.51 |
| Q40 (ClickBench Q39) |                109.20 |                  118.95 |
| Q41 (ClickBench Q40) |                 40.21 |                   32.01 |
| Q42 (ClickBench Q41) |                 24.31 |                   28.73 |
| Q43 (ClickBench Q42) |                 30.56 |                   25.39 |

### Errors (failed queries)

No errors

### Warnings (result mismatch)

No warnings

### Monitoring

### Loading phase: SUT deployment

| DBMS                |   CPU [CPUs] |   Max CPU |   Max RAM [Gb] |   Max RAM Cached [Gb] |
|:--------------------|-------------:|----------:|---------------:|----------------------:|
| starrocks-1-1-1-1   |       202.39 |      4.00 |           4.44 |                  5.55 |
| starrockss3-1-1-1-1 |       268.27 |      2.48 |           8.45 |                  9.62 |

### Benchmarking phase: SUT deployment

| DBMS                | CPU [CPUs]   |   Max CPU |   Max RAM [Gb] |   Max RAM Cached [Gb] |
|:--------------------|:-------------|----------:|---------------:|----------------------:|
| starrocks-1-1-1-1   | n/a          |      1.87 |           7.47 |                 11.38 |
| starrockss3-1-1-1-1 | n/a          |      0.13 |           2.06 |                  4.10 |

### Object Storage I/O: Loading phase: SUT deployment

| DBMS                |   Network Rx [MiB] |   Network Tx [MiB] |   Filesystem Read [MiB] |   Filesystem Write [MiB] |   Read from the Local Cache of S3 [MiB] |   S3 Read [MiB] |   S3 Write [MiB] |   S3 Read Requests [count] |   S3 Objects Written [count] |
|:--------------------|-------------------:|-------------------:|------------------------:|-------------------------:|----------------------------------------:|----------------:|-----------------:|---------------------------:|-----------------------------:|
| starrockss3-1-1-1-1 |            7166.22 |            1548.62 |                    0.00 |                  1018.49 |                                    0.18 |            0.00 |          1527.81 |                       0.00 |                        43.00 |

### Object Storage I/O: Benchmarking phase: SUT deployment

| DBMS                | Network Rx [MiB]   | Network Tx [MiB]   | Filesystem Read [MiB]   | Filesystem Write [MiB]   |   Read from the Local Cache of S3 [MiB] |   S3 Read [MiB] |   S3 Write [MiB] |   S3 Read Requests [count] |   S3 Objects Written [count] |
|:--------------------|:-------------------|:-------------------|:------------------------|:-------------------------|----------------------------------------:|----------------:|-----------------:|---------------------------:|-----------------------------:|
| starrockss3-1-1-1-1 | n/a                | n/a                | n/a                     | n/a                      |                                    0.00 |            0.00 |             0.00 |                       0.00 |                         0.00 |

### Application Metrics

#### Loading phase: SUT deployment

| DBMS                |   Queries [queries/s] |   Failed Queries [count] |   Query Latency, 99th Percentile [ms] |   Rows Read [rows/s] |   Data Read [MiB/s] |
|:--------------------|----------------------:|-------------------------:|--------------------------------------:|---------------------:|--------------------:|
| starrocks-1-1-1-1   |                  0.01 |                     0.00 |                                151.00 |                 0.22 |                0.00 |
| starrockss3-1-1-1-1 |                  0.01 |                     0.00 |                                140.00 |                 0.61 |                0.00 |

#### Benchmarking phase: SUT deployment

| DBMS                |   Queries [queries/s] |   Failed Queries [count] |   Query Latency, 99th Percentile [ms] |   Rows Read [rows/s] |   Data Read [MiB/s] |
|:--------------------|----------------------:|-------------------------:|--------------------------------------:|---------------------:|--------------------:|
| starrocks-1-1-1-1   |                  0.16 |                     0.00 |                                 87.00 |           5969060.28 |               66.87 |
| starrockss3-1-1-1-1 |                  0.01 |                     0.00 |                                 18.00 |                 0.84 |                0.00 |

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
