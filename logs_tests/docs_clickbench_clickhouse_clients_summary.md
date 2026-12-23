## Show Summary

### Workload
ClickBench Queries (hits (all rows))
* Type: clickbench
* Duration: 2136s 
* Code: 1798047760
* This includes the 43 queries of ClickBench (https://github.com/ClickHouse/ClickBench) on the table hits, with the constants of upstream ClickBench. Each query runs three times: run 1, and the hot run = the smaller of runs 2 and 3.
* This experiment compares run time and resource consumption of the ClickBench queries in different DBMS.
  * Data is the hits table of ClickBench, downloaded by the generator (URL and SHA-256 in its log).
  * Each loading pod sends its rows in load commands of 10,000,000 rows, each committed on its own (-xbatch).
  * ClickBench data is loaded and benchmark is executed.
  * Queries use the constants of upstream ClickBench (-xqv fixed).
  * Each query runs 3 times in one stream (upstream: 3). Run 1 is the first run of a query; the hot run is the smaller of runs 2 and 3. No caches are dropped before run 1.
  * Timeout per query is 1800.
  * Load durability is relaxed (-xld; restored after the load).
  * Experiment uses bexhoma version 0.14.3.
  * System metrics are monitored by a cluster-wide installation for all components.
  * Experiment is limited to DBMS ['ClickHouse'].
  * Import is handled by 4 processes (pods).
  * Loading is fixed to cl-worker38.
  * Benchmarking is fixed to cl-worker38.
  * SUT is fixed to cl-worker36.
  * Each query is repeated 3 times.
  * Database uses ephemeral storage of size 100Gi.
  * Loading is tested with [1] threads, split into [4] pods.
  * Benchmarking is tested with [1] threads, split into [1] pods.
  * Benchmarking is run as [1, 2] times the number of benchmarking pods.
  * Experiment is run once.
  * Maximum DBMS across the whole cluster is 1.
  * Experiment is stopped and removed from the cluster at the first failed test (-ff).
  * Loading of a configuration is aborted when its SUT and loading pods stay idle (below 0.05 CPUs) for 15 minutes.
  * SUT requests 16 CPU and 32Gi RAM. CPU limit is 16. RAM limit is 32Gi.

### Connections
* clickhouse-1-1-1-1-1 uses docker image clickhouse/clickhouse-server:26.8.34.13
  * RAM:2164173156352
  * CPU:INTEL(R) XEON(R) PLATINUM 8570
  * Cores:224
  * host:6.8.0-147-generic
  * node:cl-worker36
  * disk:1300151
  * datadisk:49337
  * volume_size:1.8T
  * volume_used:1.3T
  * cpu_list:0-223
  * requests_cpu:16
  * requests_memory:32Gi
  * limits_cpu:16
  * limits_memory:32Gi
  * resources_total: 16.0 CPU, 32.0 GiB RAM requested in 1 pods
    * sut: 1 x, 16.0 CPU, 32.0 GiB RAM
  * load_durability: relaxed
  * eval_parameters
    * code:1798047760
* clickhouse-1-1-2-1-1 uses docker image clickhouse/clickhouse-server:26.8.34.13
  * RAM:2164173156352
  * CPU:INTEL(R) XEON(R) PLATINUM 8570
  * Cores:224
  * host:6.8.0-147-generic
  * node:cl-worker36
  * disk:1304953
  * datadisk:54131
  * volume_size:1.8T
  * volume_used:1.3T
  * cpu_list:0-223
  * requests_cpu:16
  * requests_memory:32Gi
  * limits_cpu:16
  * limits_memory:32Gi
  * resources_total: 16.0 CPU, 32.0 GiB RAM requested in 1 pods
    * sut: 1 x, 16.0 CPU, 32.0 GiB RAM
  * load_durability: relaxed
  * eval_parameters
    * code:1798047760
* clickhouse-1-1-2-1-2 uses docker image clickhouse/clickhouse-server:26.8.34.13
  * RAM:2164173156352
  * CPU:INTEL(R) XEON(R) PLATINUM 8570
  * Cores:224
  * host:6.8.0-147-generic
  * node:cl-worker36
  * disk:1304953
  * datadisk:54131
  * volume_size:1.8T
  * volume_used:1.3T
  * cpu_list:0-223
  * requests_cpu:16
  * requests_memory:32Gi
  * limits_cpu:16
  * limits_memory:32Gi
  * resources_total: 16.0 CPU, 32.0 GiB RAM requested in 1 pods
    * sut: 1 x, 16.0 CPU, 32.0 GiB RAM
  * load_durability: relaxed
  * eval_parameters
    * code:1798047760

### Ingestion
* ClickHouse-1: 4 of 4 units ok

### SUT Container Restarts
* bexhoma-sut-clickhouse-1-1798047760-79b9b64db6-8w5fz: 0

### Workflow

#### Actual

* DBMS ClickHouse-1 - Experiment 1 Client 1: clickbench (1 pods)
* DBMS ClickHouse-1 - Experiment 1 Client 2: clickbench (2 pods)

#### Planned

* DBMS ClickHouse-1 - Experiment 1 Client 1: clickbench (1 pods)
* DBMS ClickHouse-1 - Experiment 1 Client 2: clickbench (2 pods)

### Loading

#### Per Run

| DBMS           |   experiment_run |   SF |   time_load |   time_preload |   time_generate |   time_ingest |   time_postload |   loading_pods |   threads | tenant_id   | type_tenants   |   num_tenants | vol_tenants   |   Throughput [SF/h] | loading_inherited   |
|:---------------|-----------------:|-----:|------------:|---------------:|----------------:|--------------:|----------------:|---------------:|----------:|:------------|:---------------|--------------:|:--------------|--------------------:|:--------------------|
| ClickHouse-1-1 |                1 |    1 |     1715.00 |           4.00 |         1282.00 |        219.00 |            4.00 |              4 |         0 |             | None           |             0 | False         |                2.10 | False               |

### Benchmarking

#### Phase Factors

| phase            | configuration   |   client |   pods |
|:-----------------|:----------------|---------:|-------:|
| clickhouse-1-1-1 | ClickHouse-1    |        1 |      1 |
| clickhouse-1-1-2 | ClickHouse-1    |        2 |      2 |

One row per phase, with only the setup that differs between phases; everything else is the same for all phases. Columns are named as in the connection parameters: `pods` is the number of benchmarker pods of the phase, `host_requests_*`/`host_limits_*` are the SUT's resources, `arg_*` its DBMS arguments.

#### Per Connection

| connection           | phase            | job                |   experiment_run |   client |   benchmark_run |   child |   SF |   num_of_queries |   num_of_executions |   time [s] |   Geo Times [s] |   Power@Size [~Q/h] |   Throughput@Size |   tenant_id |
|:---------------------|:-----------------|:-------------------|-----------------:|---------:|----------------:|--------:|-----:|-----------------:|--------------------:|-----------:|----------------:|--------------------:|------------------:|------------:|
| clickhouse-1-1-1-1-1 | clickhouse-1-1-1 | clickhouse-1-1-1-1 |                1 |        1 |               1 |       1 | 1.00 |               43 |                 129 |         33 |            0.07 |            48158.81 |          14072.73 |          -1 |
| clickhouse-1-1-2-1-1 | clickhouse-1-1-2 | clickhouse-1-1-2-1 |                1 |        2 |               1 |       1 | 1.00 |               43 |                 129 |         54 |            0.11 |            34225.49 |           8600.00 |          -1 |
| clickhouse-1-1-2-1-2 | clickhouse-1-1-2 | clickhouse-1-1-2-1 |                1 |        2 |               1 |       2 | 1.00 |               43 |                 129 |         53 |            0.10 |            34781.61 |           8762.26 |          -1 |

#### Per Phase

| DBMS             | phase            |   experiment_run |   client |   benchmark_run |   pod_count |   SF |   num_of_queries |   num_of_executions |   time [s] |   Geo Times [s] |   Power@Size [~Q/h] |   Throughput@Size |   tenant_id |
|:-----------------|:-----------------|-----------------:|---------:|----------------:|------------:|-----:|-----------------:|--------------------:|-----------:|----------------:|--------------------:|------------------:|------------:|
| clickhouse-1-1-1 | clickhouse-1-1-1 |                1 |        1 |               1 |           1 | 1.00 |               43 |                 129 |         33 |            0.07 |            48158.81 |          14072.73 |          -1 |
| clickhouse-1-1-2 | clickhouse-1-1-2 |                1 |        2 |               1 |           2 | 1.00 |               86 |                 258 |         54 |            0.10 |            34502.43 |          17200.00 |          -1 |

#### Query Completion per Phase

| phase            |   pods | Q1 (ClickBench Q0)   | Q2 (ClickBench Q1)   | Q3 (ClickBench Q2)   | Q4 (ClickBench Q3)   | Q5 (ClickBench Q4)   | Q6 (ClickBench Q5)   | Q7 (ClickBench Q6)   | Q8 (ClickBench Q7)   | Q9 (ClickBench Q8)   | Q10 (ClickBench Q9)   | Q11 (ClickBench Q10)   | Q12 (ClickBench Q11)   | Q13 (ClickBench Q12)   | Q14 (ClickBench Q13)   | Q15 (ClickBench Q14)   | Q16 (ClickBench Q15)   | Q17 (ClickBench Q16)   | Q18 (ClickBench Q17)   | Q19 (ClickBench Q18)   | Q20 (ClickBench Q19)   | Q21 (ClickBench Q20)   | Q22 (ClickBench Q21)   | Q23 (ClickBench Q22)   | Q24 (ClickBench Q23)   | Q25 (ClickBench Q24)   | Q26 (ClickBench Q25)   | Q27 (ClickBench Q26)   | Q28 (ClickBench Q27)   | Q29 (ClickBench Q28)   | Q30 (ClickBench Q29)   | Q31 (ClickBench Q30)   | Q32 (ClickBench Q31)   | Q33 (ClickBench Q32)   | Q34 (ClickBench Q33)   | Q35 (ClickBench Q34)   | Q36 (ClickBench Q35)   | Q37 (ClickBench Q36)   | Q38 (ClickBench Q37)   | Q39 (ClickBench Q38)   | Q40 (ClickBench Q39)   | Q41 (ClickBench Q40)   | Q42 (ClickBench Q41)   | Q43 (ClickBench Q42)   | complete   |
|:-----------------|-------:|:---------------------|:---------------------|:---------------------|:---------------------|:---------------------|:---------------------|:---------------------|:---------------------|:---------------------|:----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------|
| clickhouse-1-1-1 |      1 | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                   | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | yes        |
| clickhouse-1-1-2 |      2 | 2/2                  | 2/2                  | 2/2                  | 2/2                  | 2/2                  | 2/2                  | 2/2                  | 2/2                  | 2/2                  | 2/2                   | 2/2                    | 2/2                    | 2/2                    | 2/2                    | 2/2                    | 2/2                    | 2/2                    | 2/2                    | 2/2                    | 2/2                    | 2/2                    | 2/2                    | 2/2                    | 2/2                    | 2/2                    | 2/2                    | 2/2                    | 2/2                    | 2/2                    | 2/2                    | 2/2                    | 2/2                    | 2/2                    | 2/2                    | 2/2                    | 2/2                    | 2/2                    | 2/2                    | 2/2                    | 2/2                    | 2/2                    | 2/2                    | 2/2                    | yes        |

Pods that completed each query, out of the pods the phase ran (`completed/pods`). Counted per phase, so a failure in one phase does not change another phase's row. `complete` = every pod completed every active query.

### ClickBench Runs [s]

| connection           |   queries run 1 |   run 1 sum [s] |   run 1 geo [s] |   queries hot |   hot sum [s] |   hot geo [s] |
|:---------------------|----------------:|----------------:|----------------:|--------------:|--------------:|--------------:|
| clickhouse-1-1-1-1-1 |              43 |          10.354 |           0.101 |            43 |         7.975 |         0.071 |
| clickhouse-1-1-2-1-1 |              43 |          18.026 |           0.142 |            43 |        14.168 |         0.096 |
| clickhouse-1-1-2-1-2 |              43 |          18.557 |           0.137 |            43 |        13.020 |         0.092 |

Run 1 = first run of each query, hot = smaller of runs 2 and 3 (missing unless both succeeded), as upstream ClickBench. No caches are dropped before run 1. Sum and geometric mean over the queries with a value; `queries` counts them.

### ClickBench Runs per Query [s]

| Queries              |   clickhouse-1-1-1-1-1 run 1 |   clickhouse-1-1-1-1-1 hot |   clickhouse-1-1-2-1-1 run 1 |   clickhouse-1-1-2-1-1 hot |   clickhouse-1-1-2-1-2 run 1 |   clickhouse-1-1-2-1-2 hot |
|:---------------------|-----------------------------:|---------------------------:|-----------------------------:|---------------------------:|-----------------------------:|---------------------------:|
| Q1 (ClickBench Q0)   |                        0.042 |                      0.004 |                        0.047 |                      0.004 |                        0.042 |                      0.004 |
| Q2 (ClickBench Q1)   |                        0.004 |                      0.003 |                        0.005 |                      0.003 |                        0.004 |                      0.004 |
| Q3 (ClickBench Q2)   |                        0.031 |                      0.021 |                        0.022 |                      0.027 |                        0.035 |                      0.049 |
| Q4 (ClickBench Q3)   |                        0.036 |                      0.024 |                        0.100 |                      0.033 |                        0.038 |                      0.036 |
| Q5 (ClickBench Q4)   |                        0.345 |                      0.219 |                        0.368 |                      0.463 |                        0.478 |                      0.215 |
| Q6 (ClickBench Q5)   |                        0.200 |                      0.144 |                        0.228 |                      0.304 |                        0.319 |                      0.166 |
| Q7 (ClickBench Q6)   |                        0.025 |                      0.014 |                        0.049 |                      0.016 |                        0.017 |                      0.016 |
| Q8 (ClickBench Q7)   |                        0.019 |                      0.014 |                        0.038 |                      0.018 |                        0.016 |                      0.014 |
| Q9 (ClickBench Q8)   |                        0.274 |                      0.266 |                        0.349 |                      0.390 |                        0.393 |                      0.403 |
| Q10 (ClickBench Q9)  |                        0.313 |                      0.299 |                        0.378 |                      0.442 |                        0.432 |                      0.404 |
| Q11 (ClickBench Q10) |                        0.090 |                      0.081 |                        0.092 |                      0.095 |                        0.095 |                      0.094 |
| Q12 (ClickBench Q11) |                        0.106 |                      0.094 |                        0.097 |                      0.093 |                        0.097 |                      0.097 |
| Q13 (ClickBench Q12) |                        0.181 |                      0.160 |                        0.185 |                      0.394 |                        0.575 |                      0.294 |
| Q14 (ClickBench Q13) |                        0.325 |                      0.419 |                        0.411 |                      0.398 |                        0.416 |                      0.392 |
| Q15 (ClickBench Q14) |                        0.187 |                      0.188 |                        0.346 |                      0.321 |                        0.359 |                      0.300 |
| Q16 (ClickBench Q15) |                        0.154 |                      0.149 |                        0.237 |                      0.154 |                        0.194 |                      0.197 |
| Q17 (ClickBench Q16) |                        0.425 |                      0.381 |                        0.673 |                      0.730 |                        0.762 |                      0.712 |
| Q18 (ClickBench Q17) |                        0.146 |                      0.143 |                        0.291 |                      0.288 |                        0.289 |                      0.272 |
| Q19 (ClickBench Q18) |                        0.687 |                      0.802 |                        1.416 |                      1.683 |                        1.427 |                      1.339 |
| Q20 (ClickBench Q19) |                        0.016 |                      0.005 |                        0.053 |                      0.006 |                        0.007 |                      0.005 |
| Q21 (ClickBench Q20) |                        0.484 |                      0.143 |                        0.701 |                      0.217 |                        0.570 |                      0.226 |
| Q22 (ClickBench Q21) |                        0.366 |                      0.050 |                        0.557 |                      0.043 |                        0.565 |                      0.044 |
| Q23 (ClickBench Q22) |                        0.519 |                      0.201 |                        0.990 |                      0.360 |                        0.990 |                      0.315 |
| Q24 (ClickBench Q23) |                        0.230 |                      0.043 |                        0.063 |                      0.050 |                        0.129 |                      0.053 |
| Q25 (ClickBench Q24) |                        0.024 |                      0.023 |                        0.025 |                      0.027 |                        0.027 |                      0.026 |
| Q26 (ClickBench Q25) |                        0.069 |                      0.067 |                        0.102 |                      0.108 |                        0.100 |                      0.108 |
| Q27 (ClickBench Q26) |                        0.026 |                      0.023 |                        0.027 |                      0.025 |                        0.026 |                      0.025 |
| Q28 (ClickBench Q27) |                        0.050 |                      0.046 |                        0.048 |                      0.053 |                        0.048 |                      0.053 |
| Q29 (ClickBench Q28) |                        1.588 |                      0.658 |                        1.303 |                      1.507 |                        1.244 |                      1.473 |
| Q30 (ClickBench Q29) |                        0.030 |                      0.029 |                        0.726 |                      0.028 |                        0.751 |                      0.028 |
| Q31 (ClickBench Q30) |                        0.127 |                      0.115 |                        0.173 |                      0.195 |                        0.177 |                      0.187 |
| Q32 (ClickBench Q31) |                        0.202 |                      0.130 |                        0.297 |                      0.217 |                        0.296 |                      0.228 |
| Q33 (ClickBench Q32) |                        0.680 |                      0.760 |                        2.155 |                      1.304 |                        2.125 |                      1.347 |
| Q34 (ClickBench Q33) |                        1.045 |                      1.015 |                        2.366 |                      1.514 |                        2.381 |                      1.586 |
| Q35 (ClickBench Q34) |                        0.842 |                      0.807 |                        2.461 |                      1.597 |                        2.464 |                      1.432 |
| Q36 (ClickBench Q35) |                        0.295 |                      0.288 |                        0.470 |                      0.918 |                        0.469 |                      0.738 |
| Q37 (ClickBench Q36) |                        0.032 |                      0.029 |                        0.032 |                      0.025 |                        0.069 |                      0.025 |
| Q38 (ClickBench Q37) |                        0.018 |                      0.019 |                        0.017 |                      0.018 |                        0.018 |                      0.017 |
| Q39 (ClickBench Q38) |                        0.023 |                      0.018 |                        0.017 |                      0.017 |                        0.017 |                      0.016 |
| Q40 (ClickBench Q39) |                        0.049 |                      0.044 |                        0.068 |                      0.047 |                        0.054 |                      0.045 |
| Q41 (ClickBench Q40) |                        0.019 |                      0.014 |                        0.014 |                      0.014 |                        0.016 |                      0.015 |
| Q42 (ClickBench Q41) |                        0.015 |                      0.013 |                        0.016 |                      0.013 |                        0.016 |                      0.012 |
| Q43 (ClickBench Q42) |                        0.013 |                      0.012 |                        0.014 |                      0.011 |                        0.013 |                      0.010 |

### Latency of Timer Execution [ms]
| Queries              |   clickhouse-1-1-1-1-1 |   clickhouse-1-1-2-1-1 |   clickhouse-1-1-2-1-2 |
|:---------------------|-----------------------:|-----------------------:|-----------------------:|
| Q1 (ClickBench Q0)   |                  16.78 |                  18.27 |                  16.32 |
| Q2 (ClickBench Q1)   |                   3.45 |                   4.10 |                   3.82 |
| Q3 (ClickBench Q2)   |                  24.39 |                  26.25 |                  53.65 |
| Q4 (ClickBench Q3)   |                  28.24 |                  57.23 |                  47.54 |
| Q5 (ClickBench Q4)   |                 289.58 |                 437.64 |                 388.56 |
| Q6 (ClickBench Q5)   |                 163.51 |                 280.15 |                 262.40 |
| Q7 (ClickBench Q6)   |                  17.62 |                  28.30 |                  16.17 |
| Q8 (ClickBench Q7)   |                  15.91 |                  24.85 |                  15.48 |
| Q9 (ClickBench Q8)   |                 272.44 |                 391.90 |                 400.10 |
| Q10 (ClickBench Q9)  |                 304.77 |                 437.50 |                 424.71 |
| Q11 (ClickBench Q10) |                  88.21 |                 102.43 |                 104.26 |
| Q12 (ClickBench Q11) |                 104.58 |                  94.95 |                 108.20 |
| Q13 (ClickBench Q12) |                 168.01 |                 377.01 |                 412.88 |
| Q14 (ClickBench Q13) |                 392.22 |                 402.11 |                 403.20 |
| Q15 (ClickBench Q14) |                 188.93 |                 330.05 |                 325.96 |
| Q16 (ClickBench Q15) |                 151.85 |                 197.13 |                 200.47 |
| Q17 (ClickBench Q16) |                 400.27 |                 821.68 |                 857.34 |
| Q18 (ClickBench Q17) |                 144.62 |                 289.83 |                 283.04 |
| Q19 (ClickBench Q18) |                 887.83 |                1669.24 |                1608.15 |
| Q20 (ClickBench Q19) |                   9.43 |                  21.99 |                   5.99 |
| Q21 (ClickBench Q20) |                 256.76 |                 401.01 |                 353.15 |
| Q22 (ClickBench Q21) |                 156.04 |                 219.43 |                 222.21 |
| Q23 (ClickBench Q22) |                 310.22 |                 664.08 |                 644.22 |
| Q24 (ClickBench Q23) |                 106.74 |                  57.22 |                  80.35 |
| Q25 (ClickBench Q24) |                  24.03 |                  28.01 |                  27.91 |
| Q26 (ClickBench Q25) |                  69.28 |                 107.36 |                 106.87 |
| Q27 (ClickBench Q26) |                  25.85 |                  25.77 |                  25.94 |
| Q28 (ClickBench Q27) |                  48.11 |                  64.38 |                  63.87 |
| Q29 (ClickBench Q28) |                 969.32 |                1543.91 |                1535.04 |
| Q30 (ClickBench Q29) |                  29.29 |                 261.04 |                 269.61 |
| Q31 (ClickBench Q30) |                 121.51 |                 188.56 |                 185.19 |
| Q32 (ClickBench Q31) |                 155.36 |                 244.81 |                 263.55 |
| Q33 (ClickBench Q32) |                 744.72 |                1823.19 |                1857.82 |
| Q34 (ClickBench Q33) |                1053.71 |                1859.38 |                1889.75 |
| Q35 (ClickBench Q34) |                 862.56 |                1894.75 |                1793.08 |
| Q36 (ClickBench Q35) |                 351.10 |                 827.42 |                 834.79 |
| Q37 (ClickBench Q36) |                  30.04 |                  27.68 |                  40.06 |
| Q38 (ClickBench Q37) |                  19.26 |                  18.13 |                  17.67 |
| Q39 (ClickBench Q38) |                  19.68 |                  16.76 |                  16.24 |
| Q40 (ClickBench Q39) |                  46.82 |                  57.09 |                  49.51 |
| Q41 (ClickBench Q40) |                  15.82 |                  13.85 |                  15.63 |
| Q42 (ClickBench Q41) |                  14.15 |                  13.79 |                  13.10 |
| Q43 (ClickBench Q42) |                  12.39 |                  12.22 |                  11.70 |

### Errors (failed queries)

No errors

### Warnings (result mismatch)

No warnings

### Monitoring

### Loading phase: SUT deployment

| DBMS               |   CPU [CPUs] |   Max CPU |   Max RAM [Gb] |   Max RAM Cached [Gb] |
|:-------------------|-------------:|----------:|---------------:|----------------------:|
| clickhouse-1-1-1-1 |       714.48 |      2.82 |          11.79 |                 31.94 |
| clickhouse-1-1-2-1 |       714.48 |      2.82 |          11.79 |                 31.94 |

### Loading phase: component data generator

| DBMS               |   CPU [CPUs] |   Max CPU |   Max RAM [Gb] |   Max RAM Cached [Gb] |
|:-------------------|-------------:|----------:|---------------:|----------------------:|
| clickhouse-1-1-1-1 |       794.90 |      1.40 |           2.60 |                  4.00 |
| clickhouse-1-1-2-1 |       794.90 |      1.40 |           2.60 |                  4.00 |

### Loading phase: component loader

| DBMS               |   CPU [CPUs] |   Max CPU |   Max RAM [Gb] |   Max RAM Cached [Gb] |
|:-------------------|-------------:|----------:|---------------:|----------------------:|
| clickhouse-1-1-1-1 |      1053.76 |      4.58 |           0.79 |                  4.00 |
| clickhouse-1-1-2-1 |      1053.76 |      4.58 |           0.79 |                  4.00 |

### Benchmarking phase: SUT deployment

| DBMS               | CPU [CPUs]   |   Max CPU |   Max RAM [Gb] |   Max RAM Cached [Gb] |
|:-------------------|:-------------|----------:|---------------:|----------------------:|
| clickhouse-1-1-1-1 | n/a          |      8.12 |           6.21 |                 31.99 |
| clickhouse-1-1-2-1 | 764.95       |     15.22 |          14.64 |                 31.81 |

### Benchmarking phase: component benchmarker

| DBMS               | CPU [CPUs]   |   Max CPU |   Max RAM [Gb] |   Max RAM Cached [Gb] |
|:-------------------|:-------------|----------:|---------------:|----------------------:|
| clickhouse-1-1-1-1 | n/a          |    nan    |           0.19 |                  0.19 |
| clickhouse-1-1-2-1 | 20.84        |      0.07 |           0.20 |                  0.21 |

### Missing Monitoring Metrics
* CPU Throttling Rate [s/s] for connection clickhouse-1-1-1-1 (bexhoma-metrics-clickhouse-1-1-1-1-benchmarker.log, expected: series exists only while non-zero)
* CPU Utilization [CPUs] for connection clickhouse-1-1-1-1 (bexhoma-metrics-clickhouse-1-1-1-1-benchmarker.log, expected: phase shorter than scrape interval)
* CPU Throttling Rate [s/s] for connection clickhouse-1-1-1-1 (bexhoma-metrics-clickhouse-1-1-1-1-datagenerator.log, expected: series exists only while non-zero)
* CPU Throttled Time [s] for connection clickhouse-1-1-1-1 (bexhoma-metrics-clickhouse-1-1-1-1-datagenerator.log, expected: series exists only while non-zero)
* CPU Throttling Rate [s/s] for connection clickhouse-1-1-1-1 (bexhoma-metrics-clickhouse-1-1-1-1-loader.log, expected: series exists only while non-zero)
* CPU Throttled Time [s] for connection clickhouse-1-1-1-1 (bexhoma-metrics-clickhouse-1-1-1-1-loader.log, expected: series exists only while non-zero)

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
* TEST passed: Loading phase: component data generator contains no 0 or NaN in CPU [CPUs]
* TEST passed: Loading phase: component loader contains no 0 or NaN in CPU [CPUs]
* TEST passed: Benchmarking phase: SUT deployment contains no 0 or NaN in CPU [CPUs]
* TEST passed: Benchmarking phase: component benchmarker contains no 0 or NaN in CPU [CPUs]
* TEST passed: Monitoring returned data
* TEST passed: All expected metrics present (160 metric files)
* TEST skipped: Monitoring metrics missing (phase shorter than scrape interval; series exists only while non-zero)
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
