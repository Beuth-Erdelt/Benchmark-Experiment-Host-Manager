## Show Summary

### Workload
ClickBench Queries (10,000,000 rows of hits)
* Type: clickbench
* Duration: 1288s 
* Code: 1798477489
* This includes the 43 queries of ClickBench (https://github.com/ClickHouse/ClickBench) on the table hits, with the constants of upstream ClickBench. Each query runs three times: run 1, and the hot run = the smaller of runs 2 and 3.
* This experiment compares run time and resource consumption of the ClickBench queries in different DBMS.
  * Data is the hits table of ClickBench, downloaded by the generator (URL and SHA-256 in its log).
  * Import is limited to the first 10,000,000 rows (-xrows).
  * Queries read their data from: table, parquet-s3 (-xsrc).
  * Each loading pod sends its rows in load commands of 10,000,000 rows, each committed on its own (-xbatch).
  * ClickBench data is loaded and benchmark is executed.
  * Queries use the constants of upstream ClickBench (-xqv fixed).
  * Each query runs 3 times in one stream (upstream: 3). Run 1 is the first run of a query; the hot run is the smaller of runs 2 and 3. No caches are dropped before run 1.
  * Timeout per query is 1800.
  * Load durability is relaxed (-xld; restored after the load).
  * Experiment uses bexhoma version 0.14.4.
  * System metrics are monitored by a cluster-wide installation for the SUT.
  * Application metrics are monitored by sidecar containers.
  * Experiment is limited to DBMS ['ClickHouse'].
  * Import is handled by 4 processes (pods).
  * Loading is fixed to cl-worker38.
  * Benchmarking is fixed to cl-worker38.
  * SUT is fixed to cl-worker36.
  * Each query is repeated 3 times.
  * Database is persisted to disk of type nvme and size 50Gi.
  * Loading is tested with [1] threads, split into [4] pods.
  * Benchmarking is tested with [1] threads, split into [1] pods.
  * Benchmarking is run as [1] times the number of benchmarking pods.
  * Experiment is run 2 times.
  * Maximum DBMS across the whole cluster is 1.
  * Experiment is stopped and removed from the cluster at the first failed test (-ff).
  * Loading of a configuration is aborted when its SUT and loading pods stay idle (below 0.05 CPUs) for 15 minutes.
  * SUT requests 16 CPU and 32Gi RAM. CPU limit is 16. RAM limit is 32Gi.
  * Object store is ceph.

### Connections
* clickhouse-1-1-1-1-1 uses docker image clickhouse/clickhouse-server:26.8.34.13
  * RAM:2164173156352
  * CPU:INTEL(R) XEON(R) PLATINUM 8570
  * Cores:224
  * host:6.8.0-147-generic
  * node:cl-worker36
  * disk:686328
  * datadisk:2852
  * volume_size:49G
  * volume_used:2.8G
  * cpu_list:0-223
  * requests_cpu:16
  * requests_memory:32Gi
  * limits_cpu:16
  * limits_memory:32Gi
  * resources_total: 16.0 CPU, 32.0 GiB RAM requested in 1 pods
    * sut: 1 x, 16.0 CPU, 32.0 GiB RAM
  * load_durability: relaxed
  * eval_parameters
    * code:1798477489
    * DATA_SOURCE:table
* clickhouse-1-2-1-1-1 uses docker image clickhouse/clickhouse-server:26.8.34.13
  * RAM:2164173156352
  * CPU:INTEL(R) XEON(R) PLATINUM 8570
  * Cores:224
  * host:6.8.0-147-generic
  * node:cl-worker36
  * disk:686330
  * datadisk:1458
  * volume_size:49G
  * volume_used:1.5G
  * cpu_list:0-223
  * requests_cpu:16
  * requests_memory:32Gi
  * limits_cpu:16
  * limits_memory:32Gi
  * resources_total: 16.0 CPU, 32.0 GiB RAM requested in 1 pods
    * sut: 1 x, 16.0 CPU, 32.0 GiB RAM
  * load_durability: relaxed
  * eval_parameters
    * code:1798477489
    * DATA_SOURCE:table
* clickhouse-2-1-1-1-1 uses docker image clickhouse/clickhouse-server:26.8.34.13
  * RAM:2164173156352
  * CPU:INTEL(R) XEON(R) PLATINUM 8570
  * Cores:224
  * host:6.8.0-147-generic
  * node:cl-worker36
  * disk:686329
  * datadisk:42
  * volume_size:49G
  * volume_used:42M
  * cpu_list:0-223
  * requests_cpu:16
  * requests_memory:32Gi
  * limits_cpu:16
  * limits_memory:32Gi
  * resources_total: 16.0 CPU, 32.0 GiB RAM requested in 1 pods
    * sut: 1 x, 16.0 CPU, 32.0 GiB RAM
  * load_durability: relaxed
  * eval_parameters
    * code:1798477489
    * DATA_SOURCE:parquet-s3
* clickhouse-2-2-1-1-1 uses docker image clickhouse/clickhouse-server:26.8.34.13
  * RAM:2164173156352
  * CPU:INTEL(R) XEON(R) PLATINUM 8570
  * Cores:224
  * host:6.8.0-147-generic
  * node:cl-worker36
  * disk:686331
  * datadisk:69
  * volume_size:49G
  * volume_used:69M
  * cpu_list:0-223
  * requests_cpu:16
  * requests_memory:32Gi
  * limits_cpu:16
  * limits_memory:32Gi
  * resources_total: 16.0 CPU, 32.0 GiB RAM requested in 1 pods
    * sut: 1 x, 16.0 CPU, 32.0 GiB RAM
  * load_durability: relaxed
  * eval_parameters
    * code:1798477489
    * DATA_SOURCE:parquet-s3

### Object Storage
* ClickHouse-2-1
  * store: ceph
  * source: claim
  * endpoint: <redacted>:80
  * region: us-east-1
  * path_style: True
  * bucket: <redacted>
  * pair: 2b09e63e9fc9488c
  * reused: False
  * after loading: 1 objects, 1397136564 bytes
* ClickHouse-2-2
  * store: ceph
  * source: claim
  * endpoint: <redacted>:80
  * region: us-east-1
  * path_style: True
  * bucket: <redacted>
  * pair: 2b09e63e9fc9488c
  * reused: True
  * after loading: 1 objects, 1397136564 bytes

### Inherited Loading
* loading skipped, loading times copied from an earlier repetition: ClickHouse-1-2, ClickHouse-2-2

### Data Parameters of Reused Volumes
* ClickHouse-1: loading values of the volume: script=Schema, indexing=Checks
* ClickHouse-2: loading values of the volume: script=Schema, indexing=Checks

### Ingestion
* ClickHouse-1: 4 of 4 units ok
* ClickHouse-2: 1 of 1 units ok

### SUT Container Restarts
* bexhoma-sut-clickhouse-1-1798477489-7698f65d4b-rc7w2: 0
* bexhoma-sut-clickhouse-1-1798477489-ffbbc556f-65t8s: 0
* bexhoma-sut-clickhouse-2-1798477489-69cb5886d7-cdk7p: 0
* bexhoma-sut-clickhouse-2-1798477489-69d5ff78c9-vws6f: 0

### Workflow

#### Actual

* DBMS ClickHouse-1 - Experiment 1 Client 1: clickbench (1 pods)
* DBMS ClickHouse-1 - Experiment 2 Client 1: clickbench (1 pods)
* DBMS ClickHouse-2 - Experiment 1 Client 1: clickbench (1 pods)
* DBMS ClickHouse-2 - Experiment 2 Client 1: clickbench (1 pods)

#### Planned

* DBMS ClickHouse-1 - Experiment 1 Client 1: clickbench (1 pods)
* DBMS ClickHouse-1 - Experiment 2 Client 1: clickbench (1 pods)
* DBMS ClickHouse-2 - Experiment 1 Client 1: clickbench (1 pods)
* DBMS ClickHouse-2 - Experiment 2 Client 1: clickbench (1 pods)

### Loading

#### Per Run

| DBMS           |   experiment_run |   SF |   time_load |   time_preload |   time_generate |   time_ingest |   time_postload |   loading_pods |   threads | tenant_id   | type_tenants   |   num_tenants | vol_tenants   |   Throughput [SF/h] | loading_inherited   |
|:---------------|-----------------:|-----:|------------:|---------------:|----------------:|--------------:|----------------:|---------------:|----------:|:------------|:---------------|--------------:|:--------------|--------------------:|:--------------------|
| ClickHouse-1-1 |                1 |    1 |       61.00 |           8.00 |            3.00 |          7.00 |            7.00 |              4 |         0 |             | None           |             0 | False         |               59.02 | False               |
| ClickHouse-1-2 |                2 |    1 |       61.00 |           8.00 |            3.00 |          7.00 |            7.00 |              4 |         0 |             | None           |             0 | False         |               59.02 | True                |
| ClickHouse-2-1 |                1 |    1 |       22.00 |           7.00 |            0.00 |          9.00 |            5.00 |              1 |         0 |             | None           |             0 | False         |              163.64 | False               |
| ClickHouse-2-2 |                2 |    1 |       22.00 |           7.00 |            0.00 |          9.00 |            5.00 |              1 |         0 |             | None           |             0 | False         |              163.64 | True                |

### Benchmarking

#### Phase Factors

| phase            | configuration   |   experiment_run |   loading_pods |   loading_parameters_PODS_TOTAL |   loading_parameters_PODS_PARALLEL | sut_parameters_BEXHOMA_WORKER_NAME               | sut_parameters_BEXHOMA_WORKER_SERVICE            | sut_parameters_BEXHOMA_S3_ENDPOINT                 | sut_parameters_BEXHOMA_S3_REGION   | sut_parameters_BEXHOMA_S3_PATH_STYLE   | sut_parameters_BEXHOMA_S3_TLS_VERIFY   |
|:-----------------|:----------------|-----------------:|---------------:|--------------------------------:|-----------------------------------:|:-------------------------------------------------|:-------------------------------------------------|:---------------------------------------------------|:-----------------------------------|:---------------------------------------|:---------------------------------------|
| clickhouse-1-1-1 | ClickHouse-1    |                1 |              4 |                               4 |                                  4 | bx-w-ch-nvme-clickbench-10000000                 | bx-w-ch-nvme-clickbench-10000000                 | nan                                                | nan                                | nan                                    | nan                                    |
| clickhouse-1-2-1 | ClickHouse-1    |                2 |              4 |                               4 |                                  4 | bx-w-ch-nvme-clickbench-10000000                 | bx-w-ch-nvme-clickbench-10000000                 | nan                                                | nan                                | nan                                    | nan                                    |
| clickhouse-2-1-1 | ClickHouse-2    |                1 |              1 |                               1 |                                  1 | bx-w-ch-nvme-ceph-clickbench-parquet-s3-10000000 | bx-w-ch-nvme-ceph-clickbench-parquet-s3-10000000 | http://<redacted>:80 | us-east-1                          | true                                   | true                                   |
| clickhouse-2-2-1 | ClickHouse-2    |                2 |              1 |                               1 |                                  1 | bx-w-ch-nvme-ceph-clickbench-parquet-s3-10000000 | bx-w-ch-nvme-ceph-clickbench-parquet-s3-10000000 | http://<redacted>:80 | us-east-1                          | true                                   | true                                   |

One row per phase, with only the setup that differs between phases; everything else is the same for all phases. Columns are named as in the connection parameters: `pods` is the number of benchmarker pods of the phase, `host_requests_*`/`host_limits_*` are the SUT's resources, `arg_*` its DBMS arguments.

#### Per Connection

| connection           | phase            | job                |   experiment_run |   client |   benchmark_run |   child |   SF |   num_of_queries |   num_of_executions |   time [s] |   Geo Times [s] |   Power@Size [~Q/h] |   Throughput@Size |   tenant_id |
|:---------------------|:-----------------|:-------------------|-----------------:|---------:|----------------:|--------:|-----:|-----------------:|--------------------:|-----------:|----------------:|--------------------:|------------------:|------------:|
| clickhouse-1-1-1-1-1 | clickhouse-1-1-1 | clickhouse-1-1-1-1 |                1 |        1 |               1 |       1 | 1.00 |               43 |                 129 |          7 |            0.02 |           170212.93 |          66342.86 |          -1 |
| clickhouse-1-2-1-1-1 | clickhouse-1-2-1 | clickhouse-1-2-1-1 |                2 |        1 |               1 |       1 | 1.00 |               43 |                 129 |         11 |            0.02 |           144354.34 |          42218.18 |          -1 |
| clickhouse-2-1-1-1-1 | clickhouse-2-1-1 | clickhouse-2-1-1-1 |                1 |        1 |               1 |       1 | 1.00 |               43 |                 129 |         37 |            0.16 |            21972.52 |          12551.35 |          -1 |
| clickhouse-2-2-1-1-1 | clickhouse-2-2-1 | clickhouse-2-2-1-1 |                2 |        1 |               1 |       1 | 1.00 |               43 |                 129 |         36 |            0.17 |            21070.35 |          12900.00 |          -1 |

#### Per Phase

| DBMS             | phase            |   experiment_run |   client |   benchmark_run |   pod_count |   SF |   num_of_queries |   num_of_executions |   time [s] |   Geo Times [s] |   Power@Size [~Q/h] |   Throughput@Size |   tenant_id |
|:-----------------|:-----------------|-----------------:|---------:|----------------:|------------:|-----:|-----------------:|--------------------:|-----------:|----------------:|--------------------:|------------------:|------------:|
| clickhouse-1-1-1 | clickhouse-1-1-1 |                1 |        1 |               1 |           1 | 1.00 |               43 |                 129 |          7 |            0.02 |           170212.93 |          66342.86 |          -1 |
| clickhouse-1-2-1 | clickhouse-1-2-1 |                2 |        1 |               1 |           1 | 1.00 |               43 |                 129 |         11 |            0.02 |           144354.34 |          42218.18 |          -1 |
| clickhouse-2-1-1 | clickhouse-2-1-1 |                1 |        1 |               1 |           1 | 1.00 |               43 |                 129 |         37 |            0.16 |            21972.52 |          12551.35 |          -1 |
| clickhouse-2-2-1 | clickhouse-2-2-1 |                2 |        1 |               1 |           1 | 1.00 |               43 |                 129 |         36 |            0.17 |            21070.35 |          12900.00 |          -1 |

#### Query Completion per Phase

| phase            |   pods | Q1 (ClickBench Q0)   | Q2 (ClickBench Q1)   | Q3 (ClickBench Q2)   | Q4 (ClickBench Q3)   | Q5 (ClickBench Q4)   | Q6 (ClickBench Q5)   | Q7 (ClickBench Q6)   | Q8 (ClickBench Q7)   | Q9 (ClickBench Q8)   | Q10 (ClickBench Q9)   | Q11 (ClickBench Q10)   | Q12 (ClickBench Q11)   | Q13 (ClickBench Q12)   | Q14 (ClickBench Q13)   | Q15 (ClickBench Q14)   | Q16 (ClickBench Q15)   | Q17 (ClickBench Q16)   | Q18 (ClickBench Q17)   | Q19 (ClickBench Q18)   | Q20 (ClickBench Q19)   | Q21 (ClickBench Q20)   | Q22 (ClickBench Q21)   | Q23 (ClickBench Q22)   | Q24 (ClickBench Q23)   | Q25 (ClickBench Q24)   | Q26 (ClickBench Q25)   | Q27 (ClickBench Q26)   | Q28 (ClickBench Q27)   | Q29 (ClickBench Q28)   | Q30 (ClickBench Q29)   | Q31 (ClickBench Q30)   | Q32 (ClickBench Q31)   | Q33 (ClickBench Q32)   | Q34 (ClickBench Q33)   | Q35 (ClickBench Q34)   | Q36 (ClickBench Q35)   | Q37 (ClickBench Q36)   | Q38 (ClickBench Q37)   | Q39 (ClickBench Q38)   | Q40 (ClickBench Q39)   | Q41 (ClickBench Q40)   | Q42 (ClickBench Q41)   | Q43 (ClickBench Q42)   | complete   |
|:-----------------|-------:|:---------------------|:---------------------|:---------------------|:---------------------|:---------------------|:---------------------|:---------------------|:---------------------|:---------------------|:----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------|
| clickhouse-1-1-1 |      1 | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                   | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | yes        |
| clickhouse-1-2-1 |      1 | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                   | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | yes        |
| clickhouse-2-1-1 |      1 | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                   | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | yes        |
| clickhouse-2-2-1 |      1 | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                   | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | yes        |

Pods that completed each query, out of the pods the phase ran (`completed/pods`). Counted per phase, so a failure in one phase does not change another phase's row. `complete` = every pod completed every active query.

### ClickBench Runs [s]

| connection           |   queries run 1 |   run 1 sum [s] |   run 1 geo [s] |   queries hot |   hot sum [s] |   hot geo [s] |
|:---------------------|----------------:|----------------:|----------------:|--------------:|--------------:|--------------:|
| clickhouse-1-1-1-1-1 |              43 |           1.515 |           0.025 |            43 |         1.257 |         0.020 |
| clickhouse-1-2-1-1-1 |              43 |           2.530 |           0.038 |            43 |         1.455 |         0.023 |
| clickhouse-2-1-1-1-1 |              43 |          14.521 |           0.241 |            43 |         7.783 |         0.125 |
| clickhouse-2-2-1-1-1 |              43 |          14.392 |           0.241 |            43 |         7.796 |         0.131 |

Run 1 = first run of each query, hot = smaller of runs 2 and 3 (missing unless both succeeded), as upstream ClickBench. No caches are dropped before run 1. Sum and geometric mean over the queries with a value; `queries` counts them.

### ClickBench Runs per Query [s]

| Queries              |   clickhouse-1-1-1-1-1 run 1 |   clickhouse-1-1-1-1-1 hot |   clickhouse-1-2-1-1-1 run 1 |   clickhouse-1-2-1-1-1 hot |   clickhouse-2-1-1-1-1 run 1 |   clickhouse-2-1-1-1-1 hot |   clickhouse-2-2-1-1-1 run 1 |   clickhouse-2-2-1-1-1 hot |
|:---------------------|-----------------------------:|---------------------------:|-----------------------------:|---------------------------:|-----------------------------:|---------------------------:|-----------------------------:|---------------------------:|
| Q1 (ClickBench Q0)   |                        0.041 |                      0.003 |                        0.044 |                      0.003 |                        0.055 |                      0.011 |                        0.111 |                      0.013 |
| Q2 (ClickBench Q1)   |                        0.004 |                      0.003 |                        0.008 |                      0.004 |                        0.357 |                      0.045 |                        0.375 |                      0.129 |
| Q3 (ClickBench Q2)   |                        0.013 |                      0.009 |                        0.029 |                      0.011 |                        0.364 |                      0.062 |                        0.541 |                      0.057 |
| Q4 (ClickBench Q3)   |                        0.010 |                      0.008 |                        0.024 |                      0.010 |                        0.273 |                      0.057 |                        0.235 |                      0.116 |
| Q5 (ClickBench Q4)   |                        0.032 |                      0.027 |                        0.036 |                      0.035 |                        0.098 |                      0.085 |                        0.173 |                      0.078 |
| Q6 (ClickBench Q5)   |                        0.039 |                      0.037 |                        0.061 |                      0.037 |                        0.304 |                      0.063 |                        0.174 |                      0.104 |
| Q7 (ClickBench Q6)   |                        0.011 |                      0.007 |                        0.018 |                      0.008 |                        0.229 |                      0.071 |                        0.164 |                      0.142 |
| Q8 (ClickBench Q7)   |                        0.009 |                      0.009 |                        0.017 |                      0.011 |                        0.142 |                      0.259 |                        0.555 |                      0.227 |
| Q9 (ClickBench Q8)   |                        0.031 |                      0.031 |                        0.041 |                      0.032 |                        0.345 |                      0.062 |                        0.235 |                      0.070 |
| Q10 (ClickBench Q9)  |                        0.054 |                      0.034 |                        0.062 |                      0.037 |                        0.150 |                      0.114 |                        0.157 |                      0.111 |
| Q11 (ClickBench Q10) |                        0.017 |                      0.013 |                        0.026 |                      0.016 |                        0.484 |                      0.062 |                        0.473 |                      0.111 |
| Q12 (ClickBench Q11) |                        0.014 |                      0.015 |                        0.020 |                      0.017 |                        0.157 |                      0.273 |                        0.096 |                      0.058 |
| Q13 (ClickBench Q12) |                        0.030 |                      0.031 |                        0.033 |                      0.032 |                        0.124 |                      0.106 |                        0.079 |                      0.075 |
| Q14 (ClickBench Q13) |                        0.034 |                      0.036 |                        0.044 |                      0.040 |                        0.236 |                      0.294 |                        0.097 |                      0.369 |
| Q15 (ClickBench Q14) |                        0.036 |                      0.034 |                        0.044 |                      0.037 |                        0.219 |                      0.089 |                        0.232 |                      0.309 |
| Q16 (ClickBench Q15) |                        0.019 |                      0.020 |                        0.020 |                      0.022 |                        0.068 |                      0.079 |                        0.058 |                      0.066 |
| Q17 (ClickBench Q16) |                        0.053 |                      0.050 |                        0.130 |                      0.120 |                        0.189 |                      0.357 |                        0.161 |                      0.096 |
| Q18 (ClickBench Q17) |                        0.025 |                      0.025 |                        0.028 |                      0.026 |                        0.243 |                      0.174 |                        0.089 |                      0.111 |
| Q19 (ClickBench Q18) |                        0.076 |                      0.074 |                        0.096 |                      0.073 |                        0.436 |                      0.122 |                        0.669 |                      0.353 |
| Q20 (ClickBench Q19) |                        0.008 |                      0.003 |                        0.014 |                      0.004 |                        0.160 |                      0.122 |                        0.223 |                      0.086 |
| Q21 (ClickBench Q20) |                        0.042 |                      0.022 |                        0.163 |                      0.024 |                        0.710 |                      0.196 |                        0.507 |                      0.180 |
| Q22 (ClickBench Q21) |                        0.053 |                      0.015 |                        0.057 |                      0.016 |                        0.557 |                      0.456 |                        0.191 |                      0.392 |
| Q23 (ClickBench Q22) |                        0.088 |                      0.051 |                        0.174 |                      0.045 |                        1.325 |                      0.567 |                        1.514 |                      0.843 |
| Q24 (ClickBench Q23) |                        0.046 |                      0.036 |                        0.295 |                      0.043 |                        1.502 |                      0.890 |                        1.253 |                      0.843 |
| Q25 (ClickBench Q24) |                        0.012 |                      0.011 |                        0.014 |                      0.012 |                        0.334 |                      0.148 |                        0.289 |                      0.154 |
| Q26 (ClickBench Q25) |                        0.016 |                      0.016 |                        0.018 |                      0.015 |                        0.106 |                      0.058 |                        0.099 |                      0.114 |
| Q27 (ClickBench Q26) |                        0.012 |                      0.011 |                        0.013 |                      0.012 |                        0.086 |                      0.087 |                        0.101 |                      0.098 |
| Q28 (ClickBench Q27) |                        0.013 |                      0.012 |                        0.017 |                      0.014 |                        0.398 |                      0.300 |                        0.257 |                      0.289 |
| Q29 (ClickBench Q28) |                        0.152 |                      0.120 |                        0.282 |                      0.144 |                        0.780 |                      0.279 |                        1.184 |                      0.260 |
| Q30 (ClickBench Q29) |                        0.020 |                      0.019 |                        0.025 |                      0.021 |                        0.233 |                      0.035 |                        0.242 |                      0.034 |
| Q31 (ClickBench Q30) |                        0.025 |                      0.025 |                        0.052 |                      0.044 |                        0.564 |                      0.460 |                        0.390 |                      0.187 |
| Q32 (ClickBench Q31) |                        0.044 |                      0.028 |                        0.130 |                      0.051 |                        0.671 |                      0.396 |                        0.496 |                      0.326 |
| Q33 (ClickBench Q32) |                        0.063 |                      0.058 |                        0.096 |                      0.068 |                        0.363 |                      0.201 |                        0.350 |                      0.188 |
| Q34 (ClickBench Q33) |                        0.110 |                      0.103 |                        0.110 |                      0.110 |                        0.579 |                      0.234 |                        0.600 |                      0.208 |
| Q35 (ClickBench Q34) |                        0.107 |                      0.102 |                        0.106 |                      0.105 |                        0.498 |                      0.272 |                        0.177 |                      0.179 |
| Q36 (ClickBench Q35) |                        0.035 |                      0.035 |                        0.036 |                      0.037 |                        0.091 |                      0.098 |                        0.079 |                      0.046 |
| Q37 (ClickBench Q36) |                        0.024 |                      0.023 |                        0.026 |                      0.023 |                        0.248 |                      0.088 |                        0.122 |                      0.097 |
| Q38 (ClickBench Q37) |                        0.016 |                      0.017 |                        0.016 |                      0.015 |                        0.076 |                      0.048 |                        0.185 |                      0.120 |
| Q39 (ClickBench Q38) |                        0.014 |                      0.015 |                        0.017 |                      0.013 |                        0.192 |                      0.095 |                        0.157 |                      0.076 |
| Q40 (ClickBench Q39) |                        0.036 |                      0.037 |                        0.040 |                      0.037 |                        0.235 |                      0.143 |                        0.407 |                      0.233 |
| Q41 (ClickBench Q40) |                        0.012 |                      0.012 |                        0.021 |                      0.012 |                        0.250 |                      0.109 |                        0.538 |                      0.101 |
| Q42 (ClickBench Q41) |                        0.010 |                      0.011 |                        0.015 |                      0.011 |                        0.057 |                      0.087 |                        0.149 |                      0.088 |
| Q43 (ClickBench Q42) |                        0.009 |                      0.009 |                        0.011 |                      0.010 |                        0.033 |                      0.033 |                        0.204 |                      0.061 |

### Latency of Timer Execution [ms]
| Queries              |   clickhouse-1-1-1-1-1 |   clickhouse-1-2-1-1-1 |   clickhouse-2-1-1-1-1 |   clickhouse-2-2-1-1-1 |
|:---------------------|-----------------------:|-----------------------:|-----------------------:|-----------------------:|
| Q1 (ClickBench Q0)   |                  16.12 |                  16.90 |                  26.30 |                  46.09 |
| Q2 (ClickBench Q1)   |                   3.40 |                   5.59 |                 150.11 |                 224.80 |
| Q3 (ClickBench Q2)   |                  10.13 |                  17.24 |                 194.83 |                 225.78 |
| Q4 (ClickBench Q3)   |                   8.76 |                  14.59 |                 163.94 |                 159.62 |
| Q5 (ClickBench Q4)   |                  30.23 |                  35.17 |                 135.64 |                 123.04 |
| Q6 (ClickBench Q5)   |                  37.93 |                  45.64 |                 145.33 |                 175.46 |
| Q7 (ClickBench Q6)   |                   8.39 |                  12.08 |                 134.22 |                 152.27 |
| Q8 (ClickBench Q7)   |                   9.34 |                  13.57 |                 221.60 |                 342.80 |
| Q9 (ClickBench Q8)   |                  30.87 |                  35.83 |                 162.17 |                 127.31 |
| Q10 (ClickBench Q9)  |                  40.96 |                  45.33 |                 168.20 |                 126.99 |
| Q11 (ClickBench Q10) |                  14.86 |                  19.17 |                 224.70 |                 254.08 |
| Q12 (ClickBench Q11) |                  17.04 |                  18.81 |                 264.91 |                  73.63 |
| Q13 (ClickBench Q12) |                  30.78 |                  32.39 |                 113.58 |                  97.29 |
| Q14 (ClickBench Q13) |                  36.06 |                  41.13 |                 286.08 |                 299.20 |
| Q15 (ClickBench Q14) |                  35.51 |                  39.75 |                 158.90 |                 303.76 |
| Q16 (ClickBench Q15) |                  19.75 |                  24.72 |                  99.18 |                  90.73 |
| Q17 (ClickBench Q16) |                  51.20 |                 123.70 |                 324.16 |                 139.82 |
| Q18 (ClickBench Q17) |                  24.83 |                  27.06 |                 237.03 |                 107.18 |
| Q19 (ClickBench Q18) |                  74.67 |                  83.38 |                 255.34 |                 460.39 |
| Q20 (ClickBench Q19) |                   4.78 |                   8.08 |                 176.15 |                 226.17 |
| Q21 (ClickBench Q20) |                  28.50 |                  71.44 |                 370.32 |                 333.63 |
| Q22 (ClickBench Q21) |                  28.79 |                  29.80 |                 524.46 |                 403.54 |
| Q23 (ClickBench Q22) |                  64.32 |                  89.58 |                 910.16 |                1234.19 |
| Q24 (ClickBench Q23) |                  41.37 |                 127.35 |                1151.36 |                1021.64 |
| Q25 (ClickBench Q24) |                  11.65 |                  12.95 |                 263.49 |                 225.06 |
| Q26 (ClickBench Q25) |                  15.98 |                  16.43 |                  75.63 |                 168.03 |
| Q27 (ClickBench Q26) |                  12.35 |                  14.14 |                 252.52 |                 141.33 |
| Q28 (ClickBench Q27) |                  12.66 |                  14.81 |                 411.62 |                 296.68 |
| Q29 (ClickBench Q28) |                 131.59 |                 196.64 |                 461.29 |                 638.13 |
| Q30 (ClickBench Q29) |                  19.56 |                  22.58 |                 102.15 |                 104.64 |
| Q31 (ClickBench Q30) |                  24.95 |                  47.43 |                 558.56 |                 270.86 |
| Q32 (ClickBench Q31) |                  33.56 |                  79.08 |                 528.02 |                 478.96 |
| Q33 (ClickBench Q32) |                  60.93 |                  85.44 |                 372.47 |                 281.68 |
| Q34 (ClickBench Q33) |                 106.76 |                 111.08 |                 390.60 |                 371.76 |
| Q35 (ClickBench Q34) |                 103.75 |                 105.54 |                 409.18 |                 192.25 |
| Q36 (ClickBench Q35) |                  35.21 |                  36.45 |                 100.52 |                  58.07 |
| Q37 (ClickBench Q36) |                  22.89 |                  25.01 |                 144.56 |                 116.39 |
| Q38 (ClickBench Q37) |                  16.58 |                  16.28 |                  57.67 |                 178.05 |
| Q39 (ClickBench Q38) |                  14.59 |                  15.10 |                 154.74 |                 126.01 |
| Q40 (ClickBench Q39) |                  37.59 |                  38.09 |                 178.31 |                 327.43 |
| Q41 (ClickBench Q40) |                  12.17 |                  15.30 |                 182.94 |                 254.33 |
| Q42 (ClickBench Q41) |                  10.47 |                  12.57 |                  78.83 |                 132.35 |
| Q43 (ClickBench Q42) |                   9.45 |                  10.86 |                  33.25 |                 133.32 |

### Errors (failed queries)

No errors

### Warnings (result mismatch)

No warnings

### Monitoring

### Loading phase: SUT deployment

| DBMS               |   CPU [CPUs] |   Max CPU |   Max RAM [Gb] |   Max RAM Cached [Gb] |
|:-------------------|-------------:|----------:|---------------:|----------------------:|
| clickhouse-1-1-1-1 |        52.45 |      1.54 |           0.56 |                  3.34 |
| clickhouse-2-1-1-1 |         6.47 |      0.10 |           0.33 |                  0.36 |

### Benchmarking phase: SUT deployment

| DBMS               | CPU [CPUs]   |   Max CPU |   Max RAM [Gb] |   Max RAM Cached [Gb] |
|:-------------------|:-------------|----------:|---------------:|----------------------:|
| clickhouse-1-1-1-1 | n/a          |      0.09 |           0.56 |                  3.36 |
| clickhouse-1-2-1-1 | n/a          |      0.10 |           0.31 |                  0.36 |
| clickhouse-2-1-1-1 | 48.64        |      1.57 |           1.76 |                  1.81 |
| clickhouse-2-2-1-1 | 20.26        |      1.02 |           1.45 |                  1.52 |

### Object Storage I/O: Loading phase: SUT deployment

| DBMS               |   Network Rx [MiB] |   Network Tx [MiB] |   Filesystem Read [MiB] |   Filesystem Write [MiB] |   S3 Read [MiB] |   S3 Write [MiB] |   S3 Read Requests [count] |   S3 Write Requests [count] |   Read from the Local Cache of S3 [MiB] |
|:-------------------|-------------------:|-------------------:|------------------------:|-------------------------:|----------------:|-----------------:|---------------------------:|----------------------------:|----------------------------------------:|
| clickhouse-2-1-1-1 |               0.01 |               2.88 |                    0.00 |                    12.90 |            0.00 |             0.00 |                       0.00 |                        0.00 |                                    0.00 |

### Object Storage I/O: Benchmarking phase: SUT deployment

| DBMS               |   Network Rx [MiB] |   Network Tx [MiB] |   Filesystem Read [MiB] |   Filesystem Write [MiB] |   S3 Read [MiB] |   S3 Write [MiB] |   S3 Read Requests [count] |   S3 Write Requests [count] |   Read from the Local Cache of S3 [MiB] |
|:-------------------|-------------------:|-------------------:|------------------------:|-------------------------:|----------------:|-----------------:|---------------------------:|----------------------------:|----------------------------------------:|
| clickhouse-2-1-1-1 |            5447.00 |               9.59 |                    0.00 |                     8.73 |         1975.20 |             0.00 |                    1652.00 |                        0.00 |                                    0.00 |
| clickhouse-2-2-1-1 |            1836.18 |               4.36 |                    0.00 |                    12.46 |          333.83 |             0.00 |                     403.00 |                        0.00 |                                    0.00 |

### Application Metrics

#### Loading phase: SUT deployment

| DBMS               |   Queries [queries/s] |   Running Queries [count] |   Failed Queries [count] |   Rows Read [rows/s] |   Data Read, uncompressed [MiB/s] |
|:-------------------|----------------------:|--------------------------:|-------------------------:|---------------------:|----------------------------------:|
| clickhouse-1-1-1-1 |                  0.02 |                      0.00 |                     0.00 |             40757.00 |                             29.10 |
| clickhouse-2-1-1-1 |                  0.00 |                      0.00 |                     0.00 |              1854.64 |                              0.05 |

#### Benchmarking phase: SUT deployment

| DBMS               |   Queries [queries/s] |   Running Queries [count] |   Failed Queries [count] |   Rows Read [rows/s] |   Data Read, uncompressed [MiB/s] |
|:-------------------|----------------------:|--------------------------:|-------------------------:|---------------------:|----------------------------------:|
| clickhouse-1-1-1-1 |                  0.11 |                      0.00 |                     0.00 |            637971.69 |                             29.09 |
| clickhouse-1-2-1-1 |                  0.28 |                      1.00 |                     0.00 |           2255703.45 |                             40.71 |
| clickhouse-2-1-1-1 |                  0.23 |                      1.00 |                     0.00 |           3509419.05 |                             26.01 |
| clickhouse-2-2-1-1 |                  0.10 |                      1.00 |                     0.00 |           1798759.41 |                              6.06 |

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
