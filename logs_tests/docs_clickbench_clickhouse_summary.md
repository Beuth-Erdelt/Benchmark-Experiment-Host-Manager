## Show Summary

### Workload
ClickBench Queries (hits (all rows))
* Type: clickbench
* Duration: 689s 
* Code: 1796320959
* This includes the 43 queries of ClickBench (https://github.com/ClickHouse/ClickBench) on the table hits, with the constants of upstream ClickBench. Each query runs three times: run 1, and the hot run = the smaller of runs 2 and 3.
* This experiment compares run time and resource consumption of the ClickBench queries in different DBMS.
  * Data is the hits table of ClickBench, downloaded by the generator (URL and SHA-256 in its log).
  * Each loading pod sends its rows in load commands of 10,000,000 rows, each committed on its own (-xbatch).
  * ClickBench data is loaded and benchmark is executed.
  * Queries use the constants of upstream ClickBench (-xqv fixed).
  * Each query runs 3 times in one stream (upstream: 3). Run 1 is the first run of a query; the hot run is the smaller of runs 2 and 3. No caches are dropped before run 1.
  * Timeout per query is 1800.
  * Data transfer volume per query is also measured.
  * Load durability is relaxed (-xld; restored after the load).
  * Experiment uses bexhoma version 0.13.4.
  * Experiment is limited to DBMS ['ClickHouse'].
  * Import is handled by 4 processes (pods).
  * Loading is fixed to cl-worker38.
  * Benchmarking is fixed to cl-worker38.
  * SUT is fixed to cl-worker36.
  * Each query is repeated 3 times.
  * Database uses ephemeral storage of size 100Gi.
  * Loading is tested with [1] threads, split into [4] pods.
  * Benchmarking is tested with [1] threads, split into [1] pods.
  * Benchmarking is run as [1] times the number of benchmarking pods.
  * Experiment is run once.
  * Maximum DBMS across the whole cluster is 10.
  * Loading is not checked for idleness: that needs monitoring (-m or -mc).
  * SUT requests 16 CPU and 32Gi RAM. CPU limit is 16. RAM limit is 32Gi.

### Connections
* clickhouse-1-1-1-1-1 uses docker image clickhouse/clickhouse-server:26.8.34.13
  * RAM:2164173156352
  * CPU:INTEL(R) XEON(R) PLATINUM 8570
  * Cores:224
  * host:6.8.0-147-generic
  * node:cl-worker36
  * disk:914903
  * datadisk:49678
  * volume_size:1.8T
  * volume_used:894G
  * cpu_list:0-223
  * requests_cpu:16
  * requests_memory:32Gi
  * limits_cpu:16
  * limits_memory:32Gi
  * resources_total: 16.0 CPU, 32.0 GiB RAM requested in 1 pods
    * sut: 1 x, 16.0 CPU, 32.0 GiB RAM
  * load_durability: relaxed
  * eval_parameters
    * code:1796320959

### Ingestion
* ClickHouse-1: 4 of 4 units ok

### SUT Container Restarts
* bexhoma-sut-clickhouse-1-1796320959-55dd7cb987-xcxxc: 0

### Workflow

#### Actual

* DBMS ClickHouse-1 - Experiment 1 Client 1: clickbench (1 pods)

#### Planned

* DBMS ClickHouse-1 - Experiment 1 Client 1: clickbench (1 pods)

### Loading

#### Per Run

| DBMS           |   experiment_run |   SF |   time_load |   time_preload |   time_generate |   time_ingest |   time_postload |   loading_pods |   threads | tenant_id   | type_tenants   |   num_tenants | vol_tenants   |   Throughput [SF/h] | loading_inherited   |
|:---------------|-----------------:|-----:|------------:|---------------:|----------------:|--------------:|----------------:|---------------:|----------:|:------------|:---------------|--------------:|:--------------|--------------------:|:--------------------|
| ClickHouse-1-1 |                1 |    1 |      431.00 |           2.00 |            3.00 |        212.00 |            2.00 |              4 |         0 |             | None           |             0 | False         |                8.35 | False               |

### Benchmarking

#### Per Connection

| connection           | phase            | job                |   experiment_run |   client |   benchmark_run |   child |   SF |   num_of_queries |   num_of_executions |   time [s] |   Geo Times [s] |   Power@Size [~Q/h] |   Throughput@Size |   tenant_id |
|:---------------------|:-----------------|:-------------------|-----------------:|---------:|----------------:|--------:|-----:|-----------------:|--------------------:|-----------:|----------------:|--------------------:|------------------:|------------:|
| clickhouse-1-1-1-1-1 | clickhouse-1-1-1 | clickhouse-1-1-1-1 |                1 |        1 |               1 |       1 | 1.00 |               43 |                 129 |         30 |            0.08 |            49205.01 |          15480.00 |          -1 |

#### Per Phase

| DBMS             | phase            |   experiment_run |   client |   benchmark_run |   pod_count |   SF |   num_of_queries |   num_of_executions |   time [s] |   Geo Times [s] |   Power@Size [~Q/h] |   Throughput@Size |   tenant_id |
|:-----------------|:-----------------|-----------------:|---------:|----------------:|------------:|-----:|-----------------:|--------------------:|-----------:|----------------:|--------------------:|------------------:|------------:|
| clickhouse-1-1-1 | clickhouse-1-1-1 |                1 |        1 |               1 |           1 | 1.00 |               43 |                 129 |         30 |            0.08 |            49205.01 |          15480.00 |          -1 |

#### Query Completion per Phase

| phase            |   pods | Q1 (ClickBench Q0)   | Q2 (ClickBench Q1)   | Q3 (ClickBench Q2)   | Q4 (ClickBench Q3)   | Q5 (ClickBench Q4)   | Q6 (ClickBench Q5)   | Q7 (ClickBench Q6)   | Q8 (ClickBench Q7)   | Q9 (ClickBench Q8)   | Q10 (ClickBench Q9)   | Q11 (ClickBench Q10)   | Q12 (ClickBench Q11)   | Q13 (ClickBench Q12)   | Q14 (ClickBench Q13)   | Q15 (ClickBench Q14)   | Q16 (ClickBench Q15)   | Q17 (ClickBench Q16)   | Q18 (ClickBench Q17)   | Q19 (ClickBench Q18)   | Q20 (ClickBench Q19)   | Q21 (ClickBench Q20)   | Q22 (ClickBench Q21)   | Q23 (ClickBench Q22)   | Q24 (ClickBench Q23)   | Q25 (ClickBench Q24)   | Q26 (ClickBench Q25)   | Q27 (ClickBench Q26)   | Q28 (ClickBench Q27)   | Q29 (ClickBench Q28)   | Q30 (ClickBench Q29)   | Q31 (ClickBench Q30)   | Q32 (ClickBench Q31)   | Q33 (ClickBench Q32)   | Q34 (ClickBench Q33)   | Q35 (ClickBench Q34)   | Q36 (ClickBench Q35)   | Q37 (ClickBench Q36)   | Q38 (ClickBench Q37)   | Q39 (ClickBench Q38)   | Q40 (ClickBench Q39)   | Q41 (ClickBench Q40)   | Q42 (ClickBench Q41)   | Q43 (ClickBench Q42)   | complete   |
|:-----------------|-------:|:---------------------|:---------------------|:---------------------|:---------------------|:---------------------|:---------------------|:---------------------|:---------------------|:---------------------|:----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------|
| clickhouse-1-1-1 |      1 | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                   | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | yes        |

Pods that completed each query, out of the pods the phase ran (`completed/pods`). Counted per phase, so a failure in one phase does not change another phase's row. `complete` = every pod completed every active query.

### ClickBench Runs [s]

| connection           |   queries run 1 |   run 1 sum [s] |   run 1 geo [s] |   queries hot |   hot sum [s] |   hot geo [s] |
|:---------------------|----------------:|----------------:|----------------:|--------------:|--------------:|--------------:|
| clickhouse-1-1-1-1-1 |              43 |           8.357 |           0.090 |            43 |         6.933 |         0.068 |

Run 1 = first run of each query, hot = smaller of runs 2 and 3 (missing unless both succeeded), as upstream ClickBench. No caches are dropped before run 1. Sum and geometric mean over the queries with a value; `queries` counts them.

### ClickBench Runs per Query [s]

| Queries              |   clickhouse-1-1-1-1-1 run 1 |   clickhouse-1-1-1-1-1 hot |
|:---------------------|-----------------------------:|---------------------------:|
| Q1 (ClickBench Q0)   |                        0.047 |                      0.013 |
| Q2 (ClickBench Q1)   |                        0.006 |                      0.004 |
| Q3 (ClickBench Q2)   |                        0.037 |                      0.030 |
| Q4 (ClickBench Q3)   |                        0.024 |                      0.023 |
| Q5 (ClickBench Q4)   |                        0.196 |                      0.137 |
| Q6 (ClickBench Q5)   |                        0.160 |                      0.162 |
| Q7 (ClickBench Q6)   |                        0.024 |                      0.013 |
| Q8 (ClickBench Q7)   |                        0.020 |                      0.013 |
| Q9 (ClickBench Q8)   |                        0.244 |                      0.257 |
| Q10 (ClickBench Q9)  |                        0.280 |                      0.252 |
| Q11 (ClickBench Q10) |                        0.086 |                      0.088 |
| Q12 (ClickBench Q11) |                        0.095 |                      0.095 |
| Q13 (ClickBench Q12) |                        0.160 |                      0.149 |
| Q14 (ClickBench Q13) |                        0.206 |                      0.204 |
| Q15 (ClickBench Q14) |                        0.191 |                      0.176 |
| Q16 (ClickBench Q15) |                        0.109 |                      0.108 |
| Q17 (ClickBench Q16) |                        0.370 |                      0.363 |
| Q18 (ClickBench Q17) |                        0.151 |                      0.139 |
| Q19 (ClickBench Q18) |                        0.670 |                      0.616 |
| Q20 (ClickBench Q19) |                        0.014 |                      0.005 |
| Q21 (ClickBench Q20) |                        0.255 |                      0.125 |
| Q22 (ClickBench Q21) |                        0.316 |                      0.040 |
| Q23 (ClickBench Q22) |                        0.390 |                      0.192 |
| Q24 (ClickBench Q23) |                        0.081 |                      0.037 |
| Q25 (ClickBench Q24) |                        0.026 |                      0.022 |
| Q26 (ClickBench Q25) |                        0.201 |                      0.079 |
| Q27 (ClickBench Q26) |                        0.027 |                      0.025 |
| Q28 (ClickBench Q27) |                        0.053 |                      0.048 |
| Q29 (ClickBench Q28) |                        0.720 |                      0.659 |
| Q30 (ClickBench Q29) |                        0.029 |                      0.028 |
| Q31 (ClickBench Q30) |                        0.110 |                      0.110 |
| Q32 (ClickBench Q31) |                        0.149 |                      0.137 |
| Q33 (ClickBench Q32) |                        0.616 |                      0.551 |
| Q34 (ClickBench Q33) |                        0.896 |                      0.769 |
| Q35 (ClickBench Q34) |                        0.902 |                      0.809 |
| Q36 (ClickBench Q35) |                        0.344 |                      0.320 |
| Q37 (ClickBench Q36) |                        0.036 |                      0.026 |
| Q38 (ClickBench Q37) |                        0.018 |                      0.017 |
| Q39 (ClickBench Q38) |                        0.016 |                      0.016 |
| Q40 (ClickBench Q39) |                        0.044 |                      0.044 |
| Q41 (ClickBench Q40) |                        0.015 |                      0.013 |
| Q42 (ClickBench Q41) |                        0.013 |                      0.011 |
| Q43 (ClickBench Q42) |                        0.011 |                      0.011 |

### Latency of Timer Execution [ms]
| Queries              |   clickhouse-1-1-1-1-1 |
|:---------------------|-----------------------:|
| Q1 (ClickBench Q0)   |                  30.30 |
| Q2 (ClickBench Q1)   |                   4.62 |
| Q3 (ClickBench Q2)   |                  32.57 |
| Q4 (ClickBench Q3)   |                  23.47 |
| Q5 (ClickBench Q4)   |                 161.29 |
| Q6 (ClickBench Q5)   |                 166.31 |
| Q7 (ClickBench Q6)   |                  16.47 |
| Q8 (ClickBench Q7)   |                  15.48 |
| Q9 (ClickBench Q8)   |                 255.49 |
| Q10 (ClickBench Q9)  |                 262.85 |
| Q11 (ClickBench Q10) |                  87.57 |
| Q12 (ClickBench Q11) |                  95.48 |
| Q13 (ClickBench Q12) |                 153.00 |
| Q14 (ClickBench Q13) |                 206.96 |
| Q15 (ClickBench Q14) |                 183.66 |
| Q16 (ClickBench Q15) |                 107.93 |
| Q17 (ClickBench Q16) |                 367.80 |
| Q18 (ClickBench Q17) |                 144.11 |
| Q19 (ClickBench Q18) |                 635.88 |
| Q20 (ClickBench Q19) |                   8.33 |
| Q21 (ClickBench Q20) |                 169.57 |
| Q22 (ClickBench Q21) |                 132.34 |
| Q23 (ClickBench Q22) |                 258.14 |
| Q24 (ClickBench Q23) |                  53.41 |
| Q25 (ClickBench Q24) |                  23.42 |
| Q26 (ClickBench Q25) |                 140.22 |
| Q27 (ClickBench Q26) |                  26.51 |
| Q28 (ClickBench Q27) |                  49.75 |
| Q29 (ClickBench Q28) |                 679.62 |
| Q30 (ClickBench Q29) |                  29.39 |
| Q31 (ClickBench Q30) |                 110.94 |
| Q32 (ClickBench Q31) |                 143.54 |
| Q33 (ClickBench Q32) |                 581.23 |
| Q34 (ClickBench Q33) |                 832.47 |
| Q35 (ClickBench Q34) |                 989.58 |
| Q36 (ClickBench Q35) |                 334.38 |
| Q37 (ClickBench Q36) |                  29.45 |
| Q38 (ClickBench Q37) |                  17.47 |
| Q39 (ClickBench Q38) |                  16.25 |
| Q40 (ClickBench Q39) |                  45.74 |
| Q41 (ClickBench Q40) |                  14.15 |
| Q42 (ClickBench Q41) |                  12.29 |
| Q43 (ClickBench Q42) |                  11.51 |

### Errors (failed queries)

No errors

### Warnings (result mismatch)

No warnings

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
