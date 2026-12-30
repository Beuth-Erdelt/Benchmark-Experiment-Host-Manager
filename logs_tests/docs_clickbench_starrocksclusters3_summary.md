## Show Summary

### Workload
ClickBench Queries (10,000,000 rows of hits)
* Type: clickbench
* Duration: 3359s 
* Code: 1798631159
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
  * Experiment is limited to DBMS ['StarRocksCluster', 'StarRocksClusterS3'].
  * Import is handled by 4 processes (pods).
  * Loading is fixed to cl-worker38.
  * Benchmarking is fixed to cl-worker38.
  * SUT is fixed to cl-worker36.
  * Workers are fixed to cl-worker36, cl-worker37, cl-worker29.
  * Each query is repeated 3 times.
  * Database is persisted to disk of type nvme and size 50Gi. Persistent storage is removed at experiment start.
  * Loading is tested with [1] threads, split into [4] pods.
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
  * disk:751422
  * cpu_list:0-223
  * requests_cpu:16
  * requests_memory:64Gi
  * limits_cpu:16
  * limits_memory:64Gi
  * fe 0
    * RAM:2164173156352
    * CPU:INTEL(R) XEON(R) PLATINUM 8570
    * Cores:224
    * host:6.8.0-147-generic
    * node:cl-worker36
    * disk:751422
    * datadisk:1
    * volume_size:9.8G
    * volume_used:984K
    * cpu_list:0-223
  * worker 0
    * RAM:2164173156352
    * CPU:INTEL(R) XEON(R) PLATINUM 8570
    * Cores:224
    * host:6.8.0-147-generic
    * node:cl-worker36
    * disk:751422
    * datadisk:4280
    * volume_size:49G
    * volume_used:4.2G
    * cpu_list:0-223
  * worker 1
    * RAM:1081853997056
    * CPU:Intel(R) Xeon(R) Gold 6438Y+
    * Cores:128
    * host:6.8.0-137-generic
    * node:cl-worker37
    * disk:475362
    * datadisk:4280
    * volume_size:49G
    * volume_used:4.2G
    * cpu_list:0-127
  * worker 2
    * RAM:1081742733312
    * CPU:AMD EPYC 7502 32-Core Processor
    * Cores:128
    * host:6.8.0-146-generic
    * node:cl-worker29
    * disk:664865
    * datadisk:4280
    * volume_size:49G
    * volume_used:4.2G
    * cpu_list:0-127
  * resources_total: 49.25 CPU, 196.5 GiB RAM requested in 5 pods
    * fe: 1 x, 1.0 CPU, 4.0 GiB RAM
    * worker: 3 x, 48.0 CPU, 192.0 GiB RAM
    * sut: 1 x, 0.25 CPU, 0.5 GiB RAM
  * load_durability: relaxed
  * eval_parameters
    * code:1798631159
    * BEXHOMA_WORKERS:3
* starrocksclusters3-1-1-1-1-1 uses docker image starrocks/fe-ubuntu:4.1.8
  * RAM:2164173156352
  * CPU:INTEL(R) XEON(R) PLATINUM 8570
  * Cores:224
  * host:6.8.0-147-generic
  * node:cl-worker36
  * disk:751424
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
    * disk:475375
    * datadisk:2
    * volume_size:9.8G
    * volume_used:1.3M
    * cpu_list:0-127
  * worker 0
    * RAM:1081853997056
    * CPU:Intel(R) Xeon(R) Gold 6438Y+
    * Cores:128
    * host:6.8.0-137-generic
    * node:cl-worker37
    * disk:475375
    * datadisk:554
    * volume_size:49G
    * volume_used:554M
    * cpu_list:0-127
  * worker 1
    * RAM:1081742733312
    * CPU:AMD EPYC 7502 32-Core Processor
    * Cores:128
    * host:6.8.0-146-generic
    * node:cl-worker29
    * disk:664860
    * datadisk:555
    * volume_size:49G
    * volume_used:555M
    * cpu_list:0-127
  * worker 2
    * RAM:2164173156352
    * CPU:INTEL(R) XEON(R) PLATINUM 8570
    * Cores:224
    * host:6.8.0-147-generic
    * node:cl-worker36
    * disk:751424
    * datadisk:552
    * volume_size:49G
    * volume_used:552M
    * cpu_list:0-223
  * resources_total: 49.25 CPU, 196.5 GiB RAM requested in 5 pods
    * fe: 1 x, 1.0 CPU, 4.0 GiB RAM
    * worker: 3 x, 48.0 CPU, 192.0 GiB RAM
    * sut: 1 x, 0.25 CPU, 0.5 GiB RAM
  * load_durability: relaxed
  * eval_parameters
    * code:1798631159
    * BEXHOMA_WORKERS:3

### Object Storage
* StarRocksClusterS3-1-1
  * store: ceph
  * source: claim
  * endpoint: rook-ceph-rgw-object-store.rook-ceph.svc:80
  * region: us-east-1
  * path_style: True
  * bucket: bexhoma-eee89d5f-ff32-45b5-a67e-409b26f59fc9
  * prefix: data
  * pair: 42fc4e4454dc4b18
  * reused: False
  * after loading: 106 objects, 1601700504 bytes

### Ingestion
* StarRocksCluster-1: 4 of 4 units ok
* StarRocksClusterS3-1: 4 of 4 units ok

### SUT Container Restarts
* bexhoma-sut-starrockscluster-1-1798631159-76787f9f59-hpvhx: 0
* bx-fe-src-nvme-clickbench-10000000-0: 0
* bx-w-src-nvme-clickbench-10000000-0: 0
* bx-w-src-nvme-clickbench-10000000-1: 0
* bx-w-src-nvme-clickbench-10000000-2: 0
* bexhoma-sut-starrocksclusters3-1-1798631159-7c86d5c6dc-cpc8q: 0
* bx-fe-sc3-nvme-ceph-clickbench-10000000-0: 0
* bx-w-sc3-nvme-ceph-clickbench-10000000-0: 0
* bx-w-sc3-nvme-ceph-clickbench-10000000-1: 0
* bx-w-sc3-nvme-ceph-clickbench-10000000-2: 0

### Workflow

#### Actual

* DBMS StarRocksCluster-1 - Experiment 1 Client 1: clickbench (1 pods)
* DBMS StarRocksClusterS3-1 - Experiment 1 Client 1: clickbench (1 pods)

#### Planned

* DBMS StarRocksCluster-1 - Experiment 1 Client 1: clickbench (1 pods)
* DBMS StarRocksClusterS3-1 - Experiment 1 Client 1: clickbench (1 pods)

### Loading

#### Per Run

| DBMS                   |   experiment_run |   SF |   time_load |   time_preload |   time_generate |   time_ingest |   time_postload |   loading_pods |   threads | tenant_id   | type_tenants   |   num_tenants | vol_tenants   |   Throughput [SF/h] | loading_inherited   |
|:-----------------------|-----------------:|-----:|------------:|---------------:|----------------:|--------------:|----------------:|---------------:|----------:|:------------|:---------------|--------------:|:--------------|--------------------:|:--------------------|
| StarRocksCluster-1-1   |                1 |    1 |      130.00 |          60.00 |            1.00 |         26.00 |           43.00 |              4 |         0 |             | None           |             0 | False         |               27.69 | False               |
| StarRocksClusterS3-1-1 |                1 |    1 |      163.00 |          51.00 |            1.00 |         38.00 |           73.00 |              4 |         0 |             | None           |             0 | False         |               22.09 | False               |

### Benchmarking

#### Phase Factors

| phase                    | configuration        | sut_parameters_BEXHOMA_WORKER_LIST                                                                                                                                                                                                              | sut_parameters_BEXHOMA_WORKER_LIST_SPACE                                                                                                                                                                                                        | sut_parameters_BEXHOMA_WORKER_NAME     | sut_parameters_BEXHOMA_WORKER_SERVICE   | sut_parameters_BEXHOMA_WORKER_FIRST                                             | sut_parameters_STATEFULSET_NAME        | sut_parameters_BEXHOMA_STORE_NAME          | sut_parameters_BEXHOMA_STORE_SERVICE       | sut_parameters_BEXHOMA_STORE_FIRST                                                      | sut_parameters_BEXHOMA_STORE_LIST                                                                                                                                                                                                                                       | sut_parameters_BEXHOMA_FE_LIST                                                    | sut_parameters_BEXHOMA_FE_LIST_SPACE                                              | sut_parameters_BEXHOMA_FE_NAME          | sut_parameters_BEXHOMA_FE_SERVICE       | sut_storage_storageConfiguration   | sut_parameters_BEXHOMA_S3_ENDPOINT                 | sut_parameters_BEXHOMA_S3_REGION   | sut_parameters_BEXHOMA_S3_PATH_STYLE   | sut_parameters_BEXHOMA_S3_TLS_VERIFY   |
|:-------------------------|:---------------------|:------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|:------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|:---------------------------------------|:----------------------------------------|:--------------------------------------------------------------------------------|:---------------------------------------|:-------------------------------------------|:-------------------------------------------|:----------------------------------------------------------------------------------------|:------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|:----------------------------------------------------------------------------------|:----------------------------------------------------------------------------------|:----------------------------------------|:----------------------------------------|:-----------------------------------|:---------------------------------------------------|:-----------------------------------|:---------------------------------------|:---------------------------------------|
| starrockscluster-1-1-1   | StarRocksCluster-1   | bx-w-src-nvme-clickbench-10000000-0.bx-w-src-nvme-clickbench-10000000,bx-w-src-nvme-clickbench-10000000-1.bx-w-src-nvme-clickbench-10000000,bx-w-src-nvme-clickbench-10000000-2.bx-w-src-nvme-clickbench-10000000                               | bx-w-src-nvme-clickbench-10000000-0.bx-w-src-nvme-clickbench-10000000 bx-w-src-nvme-clickbench-10000000-1.bx-w-src-nvme-clickbench-10000000 bx-w-src-nvme-clickbench-10000000-2.bx-w-src-nvme-clickbench-10000000                               | bx-w-src-nvme-clickbench-10000000      | bx-w-src-nvme-clickbench-10000000       | bx-w-src-nvme-clickbench-10000000-0.bx-w-src-nvme-clickbench-10000000           | bx-w-src-nvme-clickbench-10000000      | bx-store-src-nvme-clickbench-10000000      | bx-store-src-nvme-clickbench-10000000      | bx-store-src-nvme-clickbench-10000000-0.bx-store-src-nvme-clickbench-10000000           | bx-store-src-nvme-clickbench-10000000-0.bx-store-src-nvme-clickbench-10000000,bx-store-src-nvme-clickbench-10000000-1.bx-store-src-nvme-clickbench-10000000,bx-store-src-nvme-clickbench-10000000-2.bx-store-src-nvme-clickbench-10000000                               | bx-fe-src-nvme-clickbench-10000000-0.bx-fe-src-nvme-clickbench-10000000           | bx-fe-src-nvme-clickbench-10000000-0.bx-fe-src-nvme-clickbench-10000000           | bx-fe-src-nvme-clickbench-10000000      | bx-fe-src-nvme-clickbench-10000000      | starrockscluster                   | nan                                                | nan                                | nan                                    | nan                                    |
| starrocksclusters3-1-1-1 | StarRocksClusterS3-1 | bx-w-sc3-nvme-ceph-clickbench-10000000-0.bx-w-sc3-nvme-ceph-clickbench-10000000,bx-w-sc3-nvme-ceph-clickbench-10000000-1.bx-w-sc3-nvme-ceph-clickbench-10000000,bx-w-sc3-nvme-ceph-clickbench-10000000-2.bx-w-sc3-nvme-ceph-clickbench-10000000 | bx-w-sc3-nvme-ceph-clickbench-10000000-0.bx-w-sc3-nvme-ceph-clickbench-10000000 bx-w-sc3-nvme-ceph-clickbench-10000000-1.bx-w-sc3-nvme-ceph-clickbench-10000000 bx-w-sc3-nvme-ceph-clickbench-10000000-2.bx-w-sc3-nvme-ceph-clickbench-10000000 | bx-w-sc3-nvme-ceph-clickbench-10000000 | bx-w-sc3-nvme-ceph-clickbench-10000000  | bx-w-sc3-nvme-ceph-clickbench-10000000-0.bx-w-sc3-nvme-ceph-clickbench-10000000 | bx-w-sc3-nvme-ceph-clickbench-10000000 | bx-store-sc3-nvme-ceph-clickbench-10000000 | bx-store-sc3-nvme-ceph-clickbench-10000000 | bx-store-sc3-nvme-ceph-clickbench-10000000-0.bx-store-sc3-nvme-ceph-clickbench-10000000 | bx-store-sc3-nvme-ceph-clickbench-10000000-0.bx-store-sc3-nvme-ceph-clickbench-10000000,bx-store-sc3-nvme-ceph-clickbench-10000000-1.bx-store-sc3-nvme-ceph-clickbench-10000000,bx-store-sc3-nvme-ceph-clickbench-10000000-2.bx-store-sc3-nvme-ceph-clickbench-10000000 | bx-fe-sc3-nvme-ceph-clickbench-10000000-0.bx-fe-sc3-nvme-ceph-clickbench-10000000 | bx-fe-sc3-nvme-ceph-clickbench-10000000-0.bx-fe-sc3-nvme-ceph-clickbench-10000000 | bx-fe-sc3-nvme-ceph-clickbench-10000000 | bx-fe-sc3-nvme-ceph-clickbench-10000000 | starrocksclusters3                 | http://rook-ceph-rgw-object-store.rook-ceph.svc:80 | us-east-1                          | true                                   | true                                   |

One row per phase, with only the setup that differs between phases; everything else is the same for all phases. Columns are named as in the connection parameters: `pods` is the number of benchmarker pods of the phase, `host_requests_*`/`host_limits_*` are the SUT's resources, `arg_*` its DBMS arguments.

#### Per Connection

| connection                   | phase                    | job                        |   experiment_run |   client |   benchmark_run |   child |   SF |   num_of_queries |   num_of_executions |   time [s] |   Geo Times [s] |   Power@Size [~Q/h] |   Throughput@Size |   tenant_id |
|:-----------------------------|:-------------------------|:---------------------------|-----------------:|---------:|----------------:|--------:|-----:|-----------------:|--------------------:|-----------:|----------------:|--------------------:|------------------:|------------:|
| starrockscluster-1-1-1-1-1   | starrockscluster-1-1-1   | starrockscluster-1-1-1-1   |                1 |        1 |               1 |       1 | 1.00 |               43 |                 129 |         13 |            0.05 |            67780.66 |          35723.08 |          -1 |
| starrocksclusters3-1-1-1-1-1 | starrocksclusters3-1-1-1 | starrocksclusters3-1-1-1-1 |                1 |        1 |               1 |       1 | 1.00 |               43 |                 129 |         15 |            0.07 |            52596.17 |          30960.00 |          -1 |

#### Per Phase

| DBMS                     | phase                    |   experiment_run |   client |   benchmark_run |   pod_count |   SF |   num_of_queries |   num_of_executions |   time [s] |   Geo Times [s] |   Power@Size [~Q/h] |   Throughput@Size |   tenant_id |
|:-------------------------|:-------------------------|-----------------:|---------:|----------------:|------------:|-----:|-----------------:|--------------------:|-----------:|----------------:|--------------------:|------------------:|------------:|
| starrockscluster-1-1-1   | starrockscluster-1-1-1   |                1 |        1 |               1 |           1 | 1.00 |               43 |                 129 |         13 |            0.05 |            67780.66 |          35723.08 |          -1 |
| starrocksclusters3-1-1-1 | starrocksclusters3-1-1-1 |                1 |        1 |               1 |           1 | 1.00 |               43 |                 129 |         15 |            0.07 |            52596.17 |          30960.00 |          -1 |

#### Query Completion per Phase

| phase                    |   pods | Q1 (ClickBench Q0)   | Q2 (ClickBench Q1)   | Q3 (ClickBench Q2)   | Q4 (ClickBench Q3)   | Q5 (ClickBench Q4)   | Q6 (ClickBench Q5)   | Q7 (ClickBench Q6)   | Q8 (ClickBench Q7)   | Q9 (ClickBench Q8)   | Q10 (ClickBench Q9)   | Q11 (ClickBench Q10)   | Q12 (ClickBench Q11)   | Q13 (ClickBench Q12)   | Q14 (ClickBench Q13)   | Q15 (ClickBench Q14)   | Q16 (ClickBench Q15)   | Q17 (ClickBench Q16)   | Q18 (ClickBench Q17)   | Q19 (ClickBench Q18)   | Q20 (ClickBench Q19)   | Q21 (ClickBench Q20)   | Q22 (ClickBench Q21)   | Q23 (ClickBench Q22)   | Q24 (ClickBench Q23)   | Q25 (ClickBench Q24)   | Q26 (ClickBench Q25)   | Q27 (ClickBench Q26)   | Q28 (ClickBench Q27)   | Q29 (ClickBench Q28)   | Q30 (ClickBench Q29)   | Q31 (ClickBench Q30)   | Q32 (ClickBench Q31)   | Q33 (ClickBench Q32)   | Q34 (ClickBench Q33)   | Q35 (ClickBench Q34)   | Q36 (ClickBench Q35)   | Q37 (ClickBench Q36)   | Q38 (ClickBench Q37)   | Q39 (ClickBench Q38)   | Q40 (ClickBench Q39)   | Q41 (ClickBench Q40)   | Q42 (ClickBench Q41)   | Q43 (ClickBench Q42)   | complete   |
|:-------------------------|-------:|:---------------------|:---------------------|:---------------------|:---------------------|:---------------------|:---------------------|:---------------------|:---------------------|:---------------------|:----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------|
| starrockscluster-1-1-1   |      1 | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                   | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | yes        |
| starrocksclusters3-1-1-1 |      1 | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                   | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | yes        |

Pods that completed each query, out of the pods the phase ran (`completed/pods`). Counted per phase, so a failure in one phase does not change another phase's row. `complete` = every pod completed every active query.

### ClickBench Runs [s]

| connection                   |   queries run 1 |   run 1 sum [s] |   run 1 geo [s] |   queries hot |   hot sum [s] |   hot geo [s] |
|:-----------------------------|----------------:|----------------:|----------------:|--------------:|--------------:|--------------:|
| starrockscluster-1-1-1-1-1   |              43 |           3.857 |           0.065 |            43 |         3.206 |         0.049 |
| starrocksclusters3-1-1-1-1-1 |              43 |           4.641 |           0.081 |            43 |         3.910 |         0.065 |

Run 1 = first run of each query, hot = smaller of runs 2 and 3 (missing unless both succeeded), as upstream ClickBench. No caches are dropped before run 1. Sum and geometric mean over the queries with a value; `queries` counts them.

### ClickBench Runs per Query [s]

| Queries              |   starrockscluster-1-1-1-1-1 run 1 |   starrockscluster-1-1-1-1-1 hot |   starrocksclusters3-1-1-1-1-1 run 1 |   starrocksclusters3-1-1-1-1-1 hot |
|:---------------------|-----------------------------------:|---------------------------------:|-------------------------------------:|-----------------------------------:|
| Q1 (ClickBench Q0)   |                              0.053 |                            0.003 |                                0.072 |                              0.009 |
| Q2 (ClickBench Q1)   |                              0.039 |                            0.025 |                                0.048 |                              0.039 |
| Q3 (ClickBench Q2)   |                              0.028 |                            0.023 |                                0.039 |                              0.035 |
| Q4 (ClickBench Q3)   |                              0.032 |                            0.026 |                                0.035 |                              0.034 |
| Q5 (ClickBench Q4)   |                              0.048 |                            0.042 |                                0.071 |                              0.051 |
| Q6 (ClickBench Q5)   |                              0.108 |                            0.091 |                                0.107 |                              0.109 |
| Q7 (ClickBench Q6)   |                              0.050 |                            0.004 |                                0.034 |                              0.009 |
| Q8 (ClickBench Q7)   |                              0.041 |                            0.028 |                                0.072 |                              0.040 |
| Q9 (ClickBench Q8)   |                              0.065 |                            0.061 |                                0.079 |                              0.071 |
| Q10 (ClickBench Q9)  |                              0.127 |                            0.103 |                                0.154 |                              0.105 |
| Q11 (ClickBench Q10) |                              0.054 |                            0.052 |                                0.054 |                              0.046 |
| Q12 (ClickBench Q11) |                              0.065 |                            0.049 |                                0.052 |                              0.050 |
| Q13 (ClickBench Q12) |                              0.098 |                            0.088 |                                0.109 |                              0.099 |
| Q14 (ClickBench Q13) |                              0.140 |                            0.117 |                                0.118 |                              0.118 |
| Q15 (ClickBench Q14) |                              0.100 |                            0.091 |                                0.128 |                              0.114 |
| Q16 (ClickBench Q15) |                              0.049 |                            0.043 |                                0.055 |                              0.054 |
| Q17 (ClickBench Q16) |                              0.095 |                            0.089 |                                0.101 |                              0.098 |
| Q18 (ClickBench Q17) |                              0.027 |                            0.022 |                                0.061 |                              0.065 |
| Q19 (ClickBench Q18) |                              0.128 |                            0.122 |                                0.154 |                              0.138 |
| Q20 (ClickBench Q19) |                              0.008 |                            0.007 |                                0.019 |                              0.013 |
| Q21 (ClickBench Q20) |                              0.083 |                            0.055 |                                0.055 |                              0.045 |
| Q22 (ClickBench Q21) |                              0.053 |                            0.054 |                                0.058 |                              0.056 |
| Q23 (ClickBench Q22) |                              0.195 |                            0.148 |                                0.101 |                              0.083 |
| Q24 (ClickBench Q23) |                              0.187 |                            0.103 |                                0.247 |                              0.182 |
| Q25 (ClickBench Q24) |                              0.023 |                            0.017 |                                0.032 |                              0.033 |
| Q26 (ClickBench Q25) |                              0.021 |                            0.018 |                                0.042 |                              0.043 |
| Q27 (ClickBench Q26) |                              0.021 |                            0.019 |                                0.032 |                              0.032 |
| Q28 (ClickBench Q27) |                              0.056 |                            0.049 |                                0.063 |                              0.044 |
| Q29 (ClickBench Q28) |                              0.526 |                            0.460 |                                0.818 |                              0.656 |
| Q30 (ClickBench Q29) |                              0.052 |                            0.037 |                                0.109 |                              0.067 |
| Q31 (ClickBench Q30) |                              0.072 |                            0.073 |                                0.093 |                              0.094 |
| Q32 (ClickBench Q31) |                              0.084 |                            0.081 |                                0.106 |                              0.100 |
| Q33 (ClickBench Q32) |                              0.206 |                            0.179 |                                0.202 |                              0.183 |
| Q34 (ClickBench Q33) |                              0.256 |                            0.235 |                                0.239 |                              0.239 |
| Q35 (ClickBench Q34) |                              0.214 |                            0.198 |                                0.237 |                              0.243 |
| Q36 (ClickBench Q35) |                              0.059 |                            0.052 |                                0.078 |                              0.069 |
| Q37 (ClickBench Q36) |                              0.060 |                            0.052 |                                0.085 |                              0.068 |
| Q38 (ClickBench Q37) |                              0.045 |                            0.041 |                                0.063 |                              0.048 |
| Q39 (ClickBench Q38) |                              0.046 |                            0.039 |                                0.061 |                              0.060 |
| Q40 (ClickBench Q39) |                              0.121 |                            0.101 |                                0.163 |                              0.118 |
| Q41 (ClickBench Q40) |                              0.045 |                            0.039 |                                0.063 |                              0.054 |
| Q42 (ClickBench Q41) |                              0.044 |                            0.035 |                                0.079 |                              0.049 |
| Q43 (ClickBench Q42) |                              0.034 |                            0.033 |                                0.054 |                              0.046 |

### Latency of Timer Execution [ms]
| Queries              |   starrockscluster-1-1-1-1-1 |   starrocksclusters3-1-1-1-1-1 |
|:---------------------|-----------------------------:|-------------------------------:|
| Q1 (ClickBench Q0)   |                        19.96 |                          30.02 |
| Q2 (ClickBench Q1)   |                        30.61 |                          44.37 |
| Q3 (ClickBench Q2)   |                        27.73 |                          36.59 |
| Q4 (ClickBench Q3)   |                        28.88 |                          36.32 |
| Q5 (ClickBench Q4)   |                        43.99 |                          59.26 |
| Q6 (ClickBench Q5)   |                        98.72 |                         110.46 |
| Q7 (ClickBench Q6)   |                        19.63 |                          17.82 |
| Q8 (ClickBench Q7)   |                        33.57 |                          51.58 |
| Q9 (ClickBench Q8)   |                        62.44 |                          75.67 |
| Q10 (ClickBench Q9)  |                       111.88 |                         121.94 |
| Q11 (ClickBench Q10) |                        57.48 |                          59.49 |
| Q12 (ClickBench Q11) |                        54.50 |                          51.03 |
| Q13 (ClickBench Q12) |                        93.91 |                         103.35 |
| Q14 (ClickBench Q13) |                       130.12 |                         123.06 |
| Q15 (ClickBench Q14) |                        96.82 |                         119.27 |
| Q16 (ClickBench Q15) |                        45.88 |                          54.84 |
| Q17 (ClickBench Q16) |                        95.38 |                         100.47 |
| Q18 (ClickBench Q17) |                        25.07 |                          64.90 |
| Q19 (ClickBench Q18) |                       125.49 |                         144.71 |
| Q20 (ClickBench Q19) |                         7.72 |                          15.27 |
| Q21 (ClickBench Q20) |                        66.77 |                          49.43 |
| Q22 (ClickBench Q21) |                        56.09 |                          57.05 |
| Q23 (ClickBench Q22) |                       175.71 |                          89.71 |
| Q24 (ClickBench Q23) |                       135.84 |                         210.14 |
| Q25 (ClickBench Q24) |                        20.30 |                          32.70 |
| Q26 (ClickBench Q25) |                        20.52 |                          43.38 |
| Q27 (ClickBench Q26) |                        20.43 |                          32.76 |
| Q28 (ClickBench Q27) |                        54.20 |                          55.30 |
| Q29 (ClickBench Q28) |                       486.13 |                         718.57 |
| Q30 (ClickBench Q29) |                        42.05 |                          83.61 |
| Q31 (ClickBench Q30) |                        74.36 |                          94.82 |
| Q32 (ClickBench Q31) |                        83.69 |                         102.19 |
| Q33 (ClickBench Q32) |                       188.53 |                         191.60 |
| Q34 (ClickBench Q33) |                       249.38 |                         243.36 |
| Q35 (ClickBench Q34) |                       205.97 |                         242.77 |
| Q36 (ClickBench Q35) |                        57.56 |                          73.71 |
| Q37 (ClickBench Q36) |                        57.25 |                          74.82 |
| Q38 (ClickBench Q37) |                        43.32 |                          57.35 |
| Q39 (ClickBench Q38) |                        41.72 |                          60.06 |
| Q40 (ClickBench Q39) |                       110.21 |                         134.77 |
| Q41 (ClickBench Q40) |                        41.53 |                          59.07 |
| Q42 (ClickBench Q41) |                        38.58 |                          59.73 |
| Q43 (ClickBench Q42) |                        33.37 |                          49.65 |

### Errors (failed queries)

No errors

### Warnings (result mismatch)

No warnings

### Monitoring

### Loading phase: component fe

| DBMS                       |   CPU [CPUs] |   Max CPU |   Max RAM [Gb] |   Max RAM Cached [Gb] |
|:---------------------------|-------------:|----------:|---------------:|----------------------:|
| starrockscluster-1-1-1-1   |        15.22 |      0.18 |           0.68 |                  0.68 |
| starrocksclusters3-1-1-1-1 |        29.86 |      0.10 |           1.01 |                  1.01 |

### Loading phase: component worker

| DBMS                       |   CPU [CPUs] |   Max CPU |   Max RAM [Gb] |   Max RAM Cached [Gb] |
|:---------------------------|-------------:|----------:|---------------:|----------------------:|
| starrockscluster-1-1-1-1   |       407.28 |      5.41 |           6.80 |                 12.78 |
| starrocksclusters3-1-1-1-1 |       220.36 |      5.22 |           5.51 |                  9.28 |

### Benchmarking phase: component fe

| DBMS                       | CPU [CPUs]   |   Max CPU |   Max RAM [Gb] |   Max RAM Cached [Gb] |
|:---------------------------|:-------------|----------:|---------------:|----------------------:|
| starrockscluster-1-1-1-1   | n/a          |      0.03 |           0.69 |                  0.70 |
| starrocksclusters3-1-1-1-1 | n/a          |      0.05 |           0.99 |                  0.99 |

### Benchmarking phase: component worker

| DBMS                       | CPU [CPUs]   |   Max CPU |   Max RAM [Gb] |   Max RAM Cached [Gb] |
|:---------------------------|:-------------|----------:|---------------:|----------------------:|
| starrockscluster-1-1-1-1   | n/a          |      0.05 |           1.88 |                 12.73 |
| starrocksclusters3-1-1-1-1 | n/a          |      0.05 |           7.16 |                 10.67 |

### Object Storage I/O: Loading phase: component fe

| DBMS                       |   Network Rx [MiB] |   Network Tx [MiB] |   Filesystem Read [MiB] |   Filesystem Write [MiB] |
|:---------------------------|-------------------:|-------------------:|------------------------:|-------------------------:|
| starrocksclusters3-1-1-1-1 |               1.43 |               3.81 |                    0.00 |                     2.21 |

### Object Storage I/O: Loading phase: component worker

| DBMS                       |   Network Rx [MiB] |   Network Tx [MiB] |   Filesystem Read [MiB] |   Filesystem Write [MiB] |   Read from the Local Cache of S3 [MiB] |   S3 Read [MiB] |   S3 Write [MiB] |   S3 Read Requests [count] |   S3 Objects Written [count] |
|:---------------------------|-------------------:|-------------------:|------------------------:|-------------------------:|----------------------------------------:|----------------:|-----------------:|---------------------------:|-----------------------------:|
| starrocksclusters3-1-1-1-1 |           11698.24 |            6089.33 |                    0.00 |                     0.59 |                                  117.04 |            0.94 |          1527.86 |                       6.00 |                        69.00 |

### Object Storage I/O: Benchmarking phase: component fe

| DBMS                       | Network Rx [MiB]   | Network Tx [MiB]   | Filesystem Read [MiB]   | Filesystem Write [MiB]   |
|:---------------------------|:-------------------|:-------------------|:------------------------|:-------------------------|
| starrocksclusters3-1-1-1-1 | n/a                | n/a                | n/a                     | n/a                      |

### Object Storage I/O: Benchmarking phase: component worker

| DBMS                       | Network Rx [MiB]   | Network Tx [MiB]   | Filesystem Read [MiB]   | Filesystem Write [MiB]   |   Read from the Local Cache of S3 [MiB] |   S3 Read [MiB] |   S3 Write [MiB] |   S3 Read Requests [count] |   S3 Objects Written [count] |
|:---------------------------|:-------------------|:-------------------|:------------------------|:-------------------------|----------------------------------------:|----------------:|-----------------:|---------------------------:|-----------------------------:|
| starrocksclusters3-1-1-1-1 | n/a                | n/a                | n/a                     | n/a                      |                                    0.00 |            0.00 |             0.01 |                       0.00 |                         1.00 |

### Application Metrics

#### Loading phase: component worker

| DBMS                       |   Queries [queries/s] |   Failed Queries [count] |   Query Latency, 99th Percentile [ms] |   Rows Read [rows/s] |   Data Read [MiB/s] |
|:---------------------------|----------------------:|-------------------------:|--------------------------------------:|---------------------:|--------------------:|
| starrockscluster-1-1-1-1   |                  0.06 |                     0.00 |                                121.00 |           3802630.54 |               24.46 |
| starrocksclusters3-1-1-1-1 |                  0.08 |                     0.00 |                                228.00 |                 0.80 |                0.00 |

#### Benchmarking phase: component worker

| DBMS                       |   Queries [queries/s] |   Failed Queries [count] |   Query Latency, 99th Percentile [ms] |   Rows Read [rows/s] |   Data Read [MiB/s] |
|:---------------------------|----------------------:|-------------------------:|--------------------------------------:|---------------------:|--------------------:|
| starrockscluster-1-1-1-1   |                  0.05 |                     0.00 |                                 36.00 |           2471168.92 |               17.99 |
| starrocksclusters3-1-1-1-1 |                  0.23 |                     0.00 |                                151.00 |           3774385.72 |               24.28 |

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
