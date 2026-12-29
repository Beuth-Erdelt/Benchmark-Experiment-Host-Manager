## Show Summary

### Workload
ClickBench Queries (10,000,000 rows of hits)
* Type: clickbench
* Duration: 1333s 
* Code: 1798478889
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
  * Experiment is limited to DBMS ['StarRocks'].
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
* starrocks-1-1-1-1-1 uses docker image starrocks/allin1-ubuntu:4.1.8
  * RAM:2164173156352
  * CPU:INTEL(R) XEON(R) PLATINUM 8570
  * Cores:224
  * host:6.8.0-147-generic
  * node:cl-worker36
  * disk:686846
  * datadisk:3801
  * volume_size:49G
  * volume_used:3.8G
  * cpu_list:0-223
  * requests_cpu:16
  * requests_memory:32Gi
  * limits_cpu:16
  * limits_memory:32Gi
  * resources_total: 16.0 CPU, 32.0 GiB RAM requested in 1 pods
    * sut: 1 x, 16.0 CPU, 32.0 GiB RAM
  * load_durability: relaxed
  * eval_parameters
    * code:1798478889
    * DATA_SOURCE:table
* starrocks-1-2-1-1-1 uses docker image starrocks/allin1-ubuntu:4.1.8
  * RAM:2164173156352
  * CPU:INTEL(R) XEON(R) PLATINUM 8570
  * Cores:224
  * host:6.8.0-147-generic
  * node:cl-worker36
  * disk:686849
  * datadisk:3802
  * volume_size:49G
  * volume_used:3.8G
  * cpu_list:0-223
  * requests_cpu:16
  * requests_memory:32Gi
  * limits_cpu:16
  * limits_memory:32Gi
  * resources_total: 16.0 CPU, 32.0 GiB RAM requested in 1 pods
    * sut: 1 x, 16.0 CPU, 32.0 GiB RAM
  * load_durability: relaxed
  * eval_parameters
    * code:1798478889
    * DATA_SOURCE:table
* starrocks-2-1-1-1-1 uses docker image starrocks/allin1-ubuntu:4.1.8
  * RAM:2164173156352
  * CPU:INTEL(R) XEON(R) PLATINUM 8570
  * Cores:224
  * host:6.8.0-147-generic
  * node:cl-worker36
  * disk:686848
  * datadisk:695
  * volume_size:49G
  * volume_used:695M
  * cpu_list:0-223
  * requests_cpu:16
  * requests_memory:32Gi
  * limits_cpu:16
  * limits_memory:32Gi
  * resources_total: 16.0 CPU, 32.0 GiB RAM requested in 1 pods
    * sut: 1 x, 16.0 CPU, 32.0 GiB RAM
  * load_durability: relaxed
  * eval_parameters
    * code:1798478889
    * DATA_SOURCE:parquet-s3
* starrocks-2-2-1-1-1 uses docker image starrocks/allin1-ubuntu:4.1.8
  * RAM:2164173156352
  * CPU:INTEL(R) XEON(R) PLATINUM 8570
  * Cores:224
  * host:6.8.0-147-generic
  * node:cl-worker36
  * disk:686858
  * datadisk:659
  * volume_size:49G
  * volume_used:660M
  * cpu_list:0-223
  * requests_cpu:16
  * requests_memory:32Gi
  * limits_cpu:16
  * limits_memory:32Gi
  * resources_total: 16.0 CPU, 32.0 GiB RAM requested in 1 pods
    * sut: 1 x, 16.0 CPU, 32.0 GiB RAM
  * load_durability: relaxed
  * eval_parameters
    * code:1798478889
    * DATA_SOURCE:parquet-s3

### Object Storage
* StarRocks-2-1
  * store: ceph
  * source: claim
  * endpoint: <redacted>:80
  * region: us-east-1
  * path_style: True
  * bucket: <redacted>
  * pair: 566f708b0cfb4346
  * reused: False
  * after loading: 1 objects, 1397136564 bytes
* StarRocks-2-2
  * store: ceph
  * source: claim
  * endpoint: <redacted>:80
  * region: us-east-1
  * path_style: True
  * bucket: <redacted>
  * pair: 566f708b0cfb4346
  * reused: True
  * after loading: 1 objects, 1397136564 bytes

### Inherited Loading
* loading skipped, loading times copied from an earlier repetition: StarRocks-1-2, StarRocks-2-2

### Data Parameters of Reused Volumes
* StarRocks-1: DDL values of the volume: replication_num=default
* StarRocks-1: loading values of the volume: script=Schema, indexing=Checks
* StarRocks-2: DDL values of the volume: replication_num=default
* StarRocks-2: loading values of the volume: script=Schema, indexing=Checks

### Ingestion
* StarRocks-1: 4 of 4 units ok
* StarRocks-2: 1 of 1 units ok

### SUT Container Restarts
* bexhoma-sut-starrocks-1-1798478889-76f5dd8f47-bjhlh: 0
* bexhoma-sut-starrocks-1-1798478889-868c4d6946-wc65r: 0
* bexhoma-sut-starrocks-2-1798478889-84695bd97d-jbjrh: 0
* bexhoma-sut-starrocks-2-1798478889-6b49fcc45-mj58t: 0

### Workflow

#### Actual

* DBMS StarRocks-1 - Experiment 1 Client 1: clickbench (1 pods)
* DBMS StarRocks-1 - Experiment 2 Client 1: clickbench (1 pods)
* DBMS StarRocks-2 - Experiment 1 Client 1: clickbench (1 pods)
* DBMS StarRocks-2 - Experiment 2 Client 1: clickbench (1 pods)

#### Planned

* DBMS StarRocks-1 - Experiment 1 Client 1: clickbench (1 pods)
* DBMS StarRocks-1 - Experiment 2 Client 1: clickbench (1 pods)
* DBMS StarRocks-2 - Experiment 1 Client 1: clickbench (1 pods)
* DBMS StarRocks-2 - Experiment 2 Client 1: clickbench (1 pods)

### Loading

#### Per Run

| DBMS          |   experiment_run |   SF |   time_load |   time_preload |   time_generate |   time_ingest |   time_postload |   loading_pods |   threads | tenant_id   | type_tenants   |   num_tenants | vol_tenants   |   Throughput [SF/h] | loading_inherited   |
|:--------------|-----------------:|-----:|------------:|---------------:|----------------:|--------------:|----------------:|---------------:|----------:|:------------|:---------------|--------------:|:--------------|--------------------:|:--------------------|
| StarRocks-1-1 |                1 |    1 |       58.00 |           7.00 |            5.00 |         16.00 |            8.00 |              4 |         0 |             | None           |             0 | False         |               62.07 | False               |
| StarRocks-1-2 |                2 |    1 |       58.00 |           7.00 |            5.00 |         16.00 |            8.00 |              4 |         0 |             | None           |             0 | False         |               62.07 | True                |
| StarRocks-2-1 |                1 |    1 |       28.00 |           7.00 |            0.00 |          9.00 |           11.00 |              1 |         0 |             | None           |             0 | False         |              128.57 | False               |
| StarRocks-2-2 |                2 |    1 |       28.00 |           7.00 |            0.00 |          9.00 |           11.00 |              1 |         0 |             | None           |             0 | False         |              128.57 | True                |

### Benchmarking

#### Phase Factors

| phase           | configuration   |   experiment_run |   loading_pods |   loading_parameters_PODS_TOTAL |   loading_parameters_PODS_PARALLEL | sut_parameters_BEXHOMA_WORKER_NAME               | sut_parameters_BEXHOMA_WORKER_SERVICE            | sut_parameters_BEXHOMA_S3_ENDPOINT                 | sut_parameters_BEXHOMA_S3_REGION   | sut_parameters_BEXHOMA_S3_PATH_STYLE   | sut_parameters_BEXHOMA_S3_TLS_VERIFY   |
|:----------------|:----------------|-----------------:|---------------:|--------------------------------:|-----------------------------------:|:-------------------------------------------------|:-------------------------------------------------|:---------------------------------------------------|:-----------------------------------|:---------------------------------------|:---------------------------------------|
| starrocks-1-1-1 | StarRocks-1     |                1 |              4 |                               4 |                                  4 | bx-w-sr-nvme-clickbench-10000000                 | bx-w-sr-nvme-clickbench-10000000                 | nan                                                | nan                                | nan                                    | nan                                    |
| starrocks-1-2-1 | StarRocks-1     |                2 |              4 |                               4 |                                  4 | bx-w-sr-nvme-clickbench-10000000                 | bx-w-sr-nvme-clickbench-10000000                 | nan                                                | nan                                | nan                                    | nan                                    |
| starrocks-2-1-1 | StarRocks-2     |                1 |              1 |                               1 |                                  1 | bx-w-sr-nvme-ceph-clickbench-parquet-s3-10000000 | bx-w-sr-nvme-ceph-clickbench-parquet-s3-10000000 | http://<redacted>:80 | us-east-1                          | true                                   | true                                   |
| starrocks-2-2-1 | StarRocks-2     |                2 |              1 |                               1 |                                  1 | bx-w-sr-nvme-ceph-clickbench-parquet-s3-10000000 | bx-w-sr-nvme-ceph-clickbench-parquet-s3-10000000 | http://<redacted>:80 | us-east-1                          | true                                   | true                                   |

One row per phase, with only the setup that differs between phases; everything else is the same for all phases. Columns are named as in the connection parameters: `pods` is the number of benchmarker pods of the phase, `host_requests_*`/`host_limits_*` are the SUT's resources, `arg_*` its DBMS arguments.

#### Per Connection

| connection          | phase           | job               |   experiment_run |   client |   benchmark_run |   child |   SF |   num_of_queries |   num_of_executions |   time [s] |   Geo Times [s] |   Power@Size [~Q/h] |   Throughput@Size |   tenant_id |
|:--------------------|:----------------|:------------------|-----------------:|---------:|----------------:|--------:|-----:|-----------------:|--------------------:|-----------:|----------------:|--------------------:|------------------:|------------:|
| starrocks-1-1-1-1-1 | starrocks-1-1-1 | starrocks-1-1-1-1 |                1 |        1 |               1 |       1 | 1.00 |               43 |                 129 |         13 |            0.05 |            71605.42 |          35723.08 |          -1 |
| starrocks-1-2-1-1-1 | starrocks-1-2-1 | starrocks-1-2-1-1 |                2 |        1 |               1 |       1 | 1.00 |               43 |                 129 |         13 |            0.05 |            76984.95 |          35723.08 |          -1 |
| starrocks-2-1-1-1-1 | starrocks-2-1-1 | starrocks-2-1-1-1 |                1 |        1 |               1 |       1 | 1.00 |               43 |                 129 |         98 |            0.44 |             8120.93 |           4738.78 |          -1 |
| starrocks-2-2-1-1-1 | starrocks-2-2-1 | starrocks-2-2-1-1 |                2 |        1 |               1 |       1 | 1.00 |               43 |                 129 |         95 |            0.42 |             8512.79 |           4888.42 |          -1 |

#### Per Phase

| DBMS            | phase           |   experiment_run |   client |   benchmark_run |   pod_count |   SF |   num_of_queries |   num_of_executions |   time [s] |   Geo Times [s] |   Power@Size [~Q/h] |   Throughput@Size |   tenant_id |
|:----------------|:----------------|-----------------:|---------:|----------------:|------------:|-----:|-----------------:|--------------------:|-----------:|----------------:|--------------------:|------------------:|------------:|
| starrocks-1-1-1 | starrocks-1-1-1 |                1 |        1 |               1 |           1 | 1.00 |               43 |                 129 |         13 |            0.05 |            71605.42 |          35723.08 |          -1 |
| starrocks-1-2-1 | starrocks-1-2-1 |                2 |        1 |               1 |           1 | 1.00 |               43 |                 129 |         13 |            0.05 |            76984.95 |          35723.08 |          -1 |
| starrocks-2-1-1 | starrocks-2-1-1 |                1 |        1 |               1 |           1 | 1.00 |               43 |                 129 |         98 |            0.44 |             8120.93 |           4738.78 |          -1 |
| starrocks-2-2-1 | starrocks-2-2-1 |                2 |        1 |               1 |           1 | 1.00 |               43 |                 129 |         95 |            0.42 |             8512.79 |           4888.42 |          -1 |

#### Query Completion per Phase

| phase           |   pods | Q1 (ClickBench Q0)   | Q2 (ClickBench Q1)   | Q3 (ClickBench Q2)   | Q4 (ClickBench Q3)   | Q5 (ClickBench Q4)   | Q6 (ClickBench Q5)   | Q7 (ClickBench Q6)   | Q8 (ClickBench Q7)   | Q9 (ClickBench Q8)   | Q10 (ClickBench Q9)   | Q11 (ClickBench Q10)   | Q12 (ClickBench Q11)   | Q13 (ClickBench Q12)   | Q14 (ClickBench Q13)   | Q15 (ClickBench Q14)   | Q16 (ClickBench Q15)   | Q17 (ClickBench Q16)   | Q18 (ClickBench Q17)   | Q19 (ClickBench Q18)   | Q20 (ClickBench Q19)   | Q21 (ClickBench Q20)   | Q22 (ClickBench Q21)   | Q23 (ClickBench Q22)   | Q24 (ClickBench Q23)   | Q25 (ClickBench Q24)   | Q26 (ClickBench Q25)   | Q27 (ClickBench Q26)   | Q28 (ClickBench Q27)   | Q29 (ClickBench Q28)   | Q30 (ClickBench Q29)   | Q31 (ClickBench Q30)   | Q32 (ClickBench Q31)   | Q33 (ClickBench Q32)   | Q34 (ClickBench Q33)   | Q35 (ClickBench Q34)   | Q36 (ClickBench Q35)   | Q37 (ClickBench Q36)   | Q38 (ClickBench Q37)   | Q39 (ClickBench Q38)   | Q40 (ClickBench Q39)   | Q41 (ClickBench Q40)   | Q42 (ClickBench Q41)   | Q43 (ClickBench Q42)   | complete   |
|:----------------|-------:|:---------------------|:---------------------|:---------------------|:---------------------|:---------------------|:---------------------|:---------------------|:---------------------|:---------------------|:----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------|
| starrocks-1-1-1 |      1 | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                   | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | yes        |
| starrocks-1-2-1 |      1 | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                   | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | yes        |
| starrocks-2-1-1 |      1 | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                   | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | yes        |
| starrocks-2-2-1 |      1 | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                   | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | yes        |

Pods that completed each query, out of the pods the phase ran (`completed/pods`). Counted per phase, so a failure in one phase does not change another phase's row. `complete` = every pod completed every active query.

### ClickBench Runs [s]

| connection          |   queries run 1 |   run 1 sum [s] |   run 1 geo [s] |   queries hot |   hot sum [s] |   hot geo [s] |
|:--------------------|----------------:|----------------:|----------------:|--------------:|--------------:|--------------:|
| starrocks-1-1-1-1-1 |              43 |           3.809 |           0.060 |            43 |         2.925 |         0.045 |
| starrocks-1-2-1-1-1 |              43 |           3.778 |           0.059 |            43 |         2.786 |         0.042 |
| starrocks-2-1-1-1-1 |              43 |          35.729 |           0.511 |            43 |        28.314 |         0.405 |
| starrocks-2-2-1-1-1 |              43 |          32.824 |           0.483 |            43 |        27.899 |         0.402 |

Run 1 = first run of each query, hot = smaller of runs 2 and 3 (missing unless both succeeded), as upstream ClickBench. No caches are dropped before run 1. Sum and geometric mean over the queries with a value; `queries` counts them.

### ClickBench Runs per Query [s]

| Queries              |   starrocks-1-1-1-1-1 run 1 |   starrocks-1-1-1-1-1 hot |   starrocks-1-2-1-1-1 run 1 |   starrocks-1-2-1-1-1 hot |   starrocks-2-1-1-1-1 run 1 |   starrocks-2-1-1-1-1 hot |   starrocks-2-2-1-1-1 run 1 |   starrocks-2-2-1-1-1 hot |
|:---------------------|----------------------------:|--------------------------:|----------------------------:|--------------------------:|----------------------------:|--------------------------:|----------------------------:|--------------------------:|
| Q1 (ClickBench Q0)   |                       0.099 |                     0.026 |                       0.084 |                     0.005 |                       0.295 |                     0.231 |                       1.141 |                     0.295 |
| Q2 (ClickBench Q1)   |                       0.180 |                     0.024 |                       0.033 |                     0.021 |                       0.626 |                     0.224 |                       0.556 |                     0.230 |
| Q3 (ClickBench Q2)   |                       0.026 |                     0.030 |                       0.025 |                     0.025 |                       0.483 |                     0.240 |                       0.477 |                     0.258 |
| Q4 (ClickBench Q3)   |                       0.031 |                     0.031 |                       0.037 |                     0.024 |                       0.607 |                     0.306 |                       0.611 |                     0.249 |
| Q5 (ClickBench Q4)   |                       0.050 |                     0.057 |                       0.044 |                     0.032 |                       0.370 |                     0.364 |                       0.359 |                     0.341 |
| Q6 (ClickBench Q5)   |                       0.127 |                     0.069 |                       0.078 |                     0.056 |                       0.679 |                     0.459 |                       0.810 |                     0.451 |
| Q7 (ClickBench Q6)   |                       0.029 |                     0.006 |                       0.030 |                     0.006 |                       0.415 |                     0.277 |                       0.414 |                     0.252 |
| Q8 (ClickBench Q7)   |                       0.038 |                     0.029 |                       0.040 |                     0.022 |                       0.240 |                     0.262 |                       0.231 |                     0.217 |
| Q9 (ClickBench Q8)   |                       0.081 |                     0.061 |                       0.075 |                     0.058 |                       0.580 |                     0.411 |                       0.429 |                     0.380 |
| Q10 (ClickBench Q9)  |                       0.082 |                     0.068 |                       0.149 |                     0.108 |                       0.520 |                     0.435 |                       0.445 |                     0.829 |
| Q11 (ClickBench Q10) |                       0.051 |                     0.053 |                       0.058 |                     0.042 |                       0.472 |                     0.221 |                       0.469 |                     0.228 |
| Q12 (ClickBench Q11) |                       0.057 |                     0.044 |                       0.049 |                     0.048 |                       0.287 |                     0.227 |                       0.231 |                     0.229 |
| Q13 (ClickBench Q12) |                       0.047 |                     0.044 |                       0.076 |                     0.040 |                       0.435 |                     0.321 |                       0.302 |                     0.300 |
| Q14 (ClickBench Q13) |                       0.086 |                     0.070 |                       0.075 |                     0.077 |                       0.345 |                     0.336 |                       0.351 |                     0.318 |
| Q15 (ClickBench Q14) |                       0.061 |                     0.051 |                       0.057 |                     0.057 |                       0.701 |                     0.326 |                       0.406 |                     0.323 |
| Q16 (ClickBench Q15) |                       0.054 |                     0.053 |                       0.057 |                     0.052 |                       0.443 |                     0.388 |                       0.381 |                     0.381 |
| Q17 (ClickBench Q16) |                       0.085 |                     0.084 |                       0.082 |                     0.085 |                       1.222 |                     0.953 |                       0.891 |                     0.865 |
| Q18 (ClickBench Q17) |                       0.016 |                     0.014 |                       0.018 |                     0.015 |                       0.867 |                     0.911 |                       0.788 |                     0.849 |
| Q19 (ClickBench Q18) |                       0.100 |                     0.097 |                       0.107 |                     0.100 |                       0.729 |                     0.501 |                       0.653 |                     0.497 |
| Q20 (ClickBench Q19) |                       0.010 |                     0.006 |                       0.010 |                     0.008 |                       0.308 |                     0.154 |                       0.278 |                     0.147 |
| Q21 (ClickBench Q20) |                       0.081 |                     0.033 |                       0.083 |                     0.031 |                       0.993 |                     0.668 |                       1.273 |                     0.640 |
| Q22 (ClickBench Q21) |                       0.032 |                     0.029 |                       0.032 |                     0.029 |                       0.712 |                     0.595 |                       0.601 |                     0.559 |
| Q23 (ClickBench Q22) |                       0.203 |                     0.073 |                       0.177 |                     0.075 |                       1.315 |                     0.914 |                       1.208 |                     0.779 |
| Q24 (ClickBench Q23) |                       0.167 |                     0.109 |                       0.199 |                     0.065 |                       5.440 |                     3.592 |                       4.848 |                     2.899 |
| Q25 (ClickBench Q24) |                       0.027 |                     0.025 |                       0.021 |                     0.020 |                       0.399 |                     0.258 |                       0.278 |                     0.247 |
| Q26 (ClickBench Q25) |                       0.029 |                     0.032 |                       0.018 |                     0.017 |                       0.238 |                     0.231 |                       0.221 |                     0.225 |
| Q27 (ClickBench Q26) |                       0.028 |                     0.025 |                       0.018 |                     0.018 |                       0.247 |                     0.248 |                       0.248 |                     0.241 |
| Q28 (ClickBench Q27) |                       0.045 |                     0.038 |                       0.042 |                     0.033 |                       0.510 |                     0.503 |                       0.487 |                     0.541 |
| Q29 (ClickBench Q28) |                       0.612 |                     0.546 |                       0.585 |                     0.525 |                       8.004 |                     7.321 |                       7.025 |                     7.785 |
| Q30 (ClickBench Q29) |                       0.086 |                     0.060 |                       0.103 |                     0.063 |                       0.256 |                     0.230 |                       0.279 |                     0.229 |
| Q31 (ClickBench Q30) |                       0.040 |                     0.035 |                       0.077 |                     0.075 |                       0.615 |                     0.375 |                       0.548 |                     0.526 |
| Q32 (ClickBench Q31) |                       0.058 |                     0.050 |                       0.120 |                     0.102 |                       0.346 |                     0.338 |                       0.342 |                     0.324 |
| Q33 (ClickBench Q32) |                       0.245 |                     0.208 |                       0.399 |                     0.198 |                       0.596 |                     0.613 |                       0.518 |                     0.522 |
| Q34 (ClickBench Q33) |                       0.258 |                     0.211 |                       0.222 |                     0.199 |                       1.571 |                     1.409 |                       1.385 |                     1.389 |
| Q35 (ClickBench Q34) |                       0.242 |                     0.254 |                       0.188 |                     0.180 |                       1.884 |                     1.487 |                       1.422 |                     1.354 |
| Q36 (ClickBench Q35) |                       0.051 |                     0.042 |                       0.046 |                     0.044 |                       0.391 |                     0.331 |                       0.357 |                     0.344 |
| Q37 (ClickBench Q36) |                       0.045 |                     0.042 |                       0.038 |                     0.032 |                       0.356 |                     0.257 |                       0.246 |                     0.212 |
| Q38 (ClickBench Q37) |                       0.042 |                     0.030 |                       0.033 |                     0.027 |                       0.203 |                     0.238 |                       0.231 |                     0.260 |
| Q39 (ClickBench Q38) |                       0.031 |                     0.031 |                       0.031 |                     0.027 |                       0.208 |                     0.236 |                       0.199 |                     0.241 |
| Q40 (ClickBench Q39) |                       0.086 |                     0.064 |                       0.061 |                     0.059 |                       0.214 |                     0.237 |                       0.288 |                     0.235 |
| Q41 (ClickBench Q40) |                       0.040 |                     0.027 |                       0.037 |                     0.029 |                       0.203 |                     0.237 |                       0.203 |                     0.234 |
| Q42 (ClickBench Q41) |                       0.027 |                     0.023 |                       0.031 |                     0.027 |                       0.193 |                     0.240 |                       0.198 |                     0.240 |
| Q43 (ClickBench Q42) |                       0.023 |                     0.021 |                       0.033 |                     0.028 |                       0.211 |                     0.210 |                       0.196 |                     0.234 |

### Latency of Timer Execution [ms]
| Queries              |   starrocks-1-1-1-1-1 |   starrocks-1-2-1-1-1 |   starrocks-2-1-1-1-1 |   starrocks-2-2-1-1-1 |
|:---------------------|----------------------:|----------------------:|----------------------:|----------------------:|
| Q1 (ClickBench Q0)   |                 52.71 |                 32.51 |                283.47 |                584.18 |
| Q2 (ClickBench Q1)   |                 76.33 |                 25.77 |                358.35 |                356.24 |
| Q3 (ClickBench Q2)   |                 28.70 |                 25.55 |                346.14 |                334.51 |
| Q4 (ClickBench Q3)   |                 31.02 |                 29.27 |                418.75 |                378.53 |
| Q5 (ClickBench Q4)   |                 62.61 |                 37.09 |                368.00 |                372.44 |
| Q6 (ClickBench Q5)   |                103.87 |                 64.67 |                542.38 |                583.10 |
| Q7 (ClickBench Q6)   |                 19.87 |                 20.78 |                345.98 |                321.67 |
| Q8 (ClickBench Q7)   |                 34.07 |                 28.69 |                259.06 |                233.82 |
| Q9 (ClickBench Q8)   |                 67.97 |                 68.76 |                471.89 |                401.56 |
| Q10 (ClickBench Q9)  |                 73.60 |                128.08 |                486.78 |                713.51 |
| Q11 (ClickBench Q10) |                 52.61 |                 54.03 |                321.64 |                314.94 |
| Q12 (ClickBench Q11) |                 49.98 |                 48.79 |                249.78 |                229.67 |
| Q13 (ClickBench Q12) |                 45.26 |                 53.34 |                416.89 |                301.90 |
| Q14 (ClickBench Q13) |                 78.46 |                 77.38 |                343.42 |                338.66 |
| Q15 (ClickBench Q14) |                 54.51 |                 58.67 |                457.05 |                350.98 |
| Q16 (ClickBench Q15) |                 53.56 |                 53.39 |                406.73 |                403.56 |
| Q17 (ClickBench Q16) |                 85.02 |                 84.30 |               1094.57 |                875.79 |
| Q18 (ClickBench Q17) |                 14.77 |                 16.44 |                955.19 |               1005.19 |
| Q19 (ClickBench Q18) |                 99.88 |                102.08 |                608.27 |                581.27 |
| Q20 (ClickBench Q19) |                  7.80 |                  8.62 |                205.56 |                203.31 |
| Q21 (ClickBench Q20) |                 49.63 |                 48.72 |                853.47 |                867.78 |
| Q22 (ClickBench Q21) |                 30.81 |                 30.40 |                642.15 |                579.49 |
| Q23 (ClickBench Q22) |                119.65 |                114.23 |               1051.65 |                944.90 |
| Q24 (ClickBench Q23) |                132.16 |                112.77 |               4360.22 |               3747.73 |
| Q25 (ClickBench Q24) |                 28.29 |                 24.87 |                341.51 |                260.23 |
| Q26 (ClickBench Q25) |                 31.36 |                 17.56 |                238.45 |                234.93 |
| Q27 (ClickBench Q26) |                 26.06 |                 19.02 |                248.33 |                244.55 |
| Q28 (ClickBench Q27) |                 41.64 |                 36.66 |                566.38 |                553.28 |
| Q29 (ClickBench Q28) |                609.86 |                578.61 |               7619.33 |               7934.96 |
| Q30 (ClickBench Q29) |                 69.18 |                 79.03 |                246.83 |                251.28 |
| Q31 (ClickBench Q30) |                 37.55 |                 81.85 |                600.59 |                542.55 |
| Q32 (ClickBench Q31) |                 54.58 |                109.31 |                341.13 |                337.93 |
| Q33 (ClickBench Q32) |                234.46 |                277.74 |                618.59 |                527.61 |
| Q34 (ClickBench Q33) |                236.35 |                215.36 |               1478.60 |               1417.96 |
| Q35 (ClickBench Q34) |                326.70 |                185.23 |               1643.90 |               1391.94 |
| Q36 (ClickBench Q35) |                 47.99 |                 45.49 |                355.27 |                349.48 |
| Q37 (ClickBench Q36) |                 43.79 |                 34.99 |                304.10 |                232.11 |
| Q38 (ClickBench Q37) |                 34.35 |                 29.63 |                235.18 |                251.11 |
| Q39 (ClickBench Q38) |                 31.27 |                 30.26 |                227.73 |                238.93 |
| Q40 (ClickBench Q39) |                 75.68 |                 60.34 |                230.13 |                254.29 |
| Q41 (ClickBench Q40) |                 31.93 |                 32.53 |                226.12 |                227.67 |
| Q42 (ClickBench Q41) |                 24.88 |                 29.22 |                231.29 |                226.40 |
| Q43 (ClickBench Q42) |                 23.08 |                 30.81 |                229.87 |                223.87 |

### Errors (failed queries)

No errors

### Warnings (result mismatch)

No warnings

### Monitoring

### Loading phase: SUT deployment

| DBMS              |   CPU [CPUs] |   Max CPU |   Max RAM [Gb] |   Max RAM Cached [Gb] |
|:------------------|-------------:|----------:|---------------:|----------------------:|
| starrocks-1-1-1-1 |       140.08 |      3.81 |           1.89 |                  4.95 |
| starrocks-2-1-1-1 |         8.99 |      0.20 |           1.13 |                  1.63 |

### Benchmarking phase: SUT deployment

| DBMS              | CPU [CPUs]   |   Max CPU |   Max RAM [Gb] |   Max RAM Cached [Gb] |
|:------------------|:-------------|----------:|---------------:|----------------------:|
| starrocks-1-1-1-1 | n/a          |      0.12 |           1.78 |                  5.45 |
| starrocks-1-2-1-1 | n/a          |      0.26 |           2.37 |                  4.48 |
| starrocks-2-1-1-1 | 130.69       |      2.17 |           6.38 |                  9.28 |
| starrocks-2-2-1-1 | 183.30       |      2.67 |           5.24 |                  7.28 |

### Object Storage I/O: Loading phase: SUT deployment

| DBMS              |   Network Rx [MiB] |   Network Tx [MiB] |   Filesystem Read [MiB] |   Filesystem Write [MiB] |
|:------------------|-------------------:|-------------------:|------------------------:|-------------------------:|
| starrocks-2-1-1-1 |               0.00 |               0.00 |                    0.00 |                     0.18 |

### Object Storage I/O: Benchmarking phase: SUT deployment

| DBMS              |   Network Rx [MiB] |   Network Tx [MiB] |   Filesystem Read [MiB] |   Filesystem Write [MiB] |
|:------------------|-------------------:|-------------------:|------------------------:|-------------------------:|
| starrocks-2-1-1-1 |            5329.61 |               6.75 |                    0.00 |                   190.09 |
| starrocks-2-2-1-1 |            5322.23 |               6.45 |                    1.39 |                   273.10 |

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
* TEST passed: All expected metrics present (192 metric files)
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
