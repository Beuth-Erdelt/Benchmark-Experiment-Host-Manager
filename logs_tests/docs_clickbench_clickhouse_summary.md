## Show Summary

### Workload
ClickBench Queries (hits (all rows))
* Type: clickbench
* Duration: 731s 
* Code: 1796840189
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
  * Experiment uses bexhoma version 0.13.6.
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
  * disk:1172911
  * datadisk:47661
  * volume_size:1.8T
  * volume_used:1.2T
  * cpu_list:0-223
  * requests_cpu:16
  * requests_memory:32Gi
  * limits_cpu:16
  * limits_memory:32Gi
  * resources_total: 16.0 CPU, 32.0 GiB RAM requested in 1 pods
    * sut: 1 x, 16.0 CPU, 32.0 GiB RAM
  * load_durability: relaxed
  * eval_parameters
    * code:1796840189

### Ingestion
* ClickHouse-1: 4 of 4 units ok

### SUT Container Restarts
* bexhoma-sut-clickhouse-1-1796840189-7bb56cdb87-sl22l: 0

### Workflow

#### Actual

* DBMS ClickHouse-1 - Experiment 1 Client 1: clickbench (1 pods)

#### Planned

* DBMS ClickHouse-1 - Experiment 1 Client 1: clickbench (1 pods)

### Loading

#### Per Run

| DBMS           |   experiment_run |   SF |   time_load |   time_preload |   time_generate |   time_ingest |   time_postload |   loading_pods |   threads | tenant_id   | type_tenants   |   num_tenants | vol_tenants   |   Throughput [SF/h] | loading_inherited   |
|:---------------|-----------------:|-----:|------------:|---------------:|----------------:|--------------:|----------------:|---------------:|----------:|:------------|:---------------|--------------:|:--------------|--------------------:|:--------------------|
| ClickHouse-1-1 |                1 |    1 |      456.00 |           1.00 |            4.00 |        228.00 |            2.00 |              4 |         0 |             | None           |             0 | False         |                7.89 | False               |

### Benchmarking

#### Per Connection

| connection           | phase            | job                |   experiment_run |   client |   benchmark_run |   child |   SF |   num_of_queries |   num_of_executions |   time [s] |   Geo Times [s] |   Power@Size [~Q/h] |   Throughput@Size |   tenant_id |
|:---------------------|:-----------------|:-------------------|-----------------:|---------:|----------------:|--------:|-----:|-----------------:|--------------------:|-----------:|----------------:|--------------------:|------------------:|------------:|
| clickhouse-1-1-1-1-1 | clickhouse-1-1-1 | clickhouse-1-1-1-1 |                1 |        1 |               1 |       1 | 1.00 |               43 |                 129 |         28 |            0.08 |            47858.58 |          16585.71 |          -1 |

#### Per Phase

| DBMS             | phase            |   experiment_run |   client |   benchmark_run |   pod_count |   SF |   num_of_queries |   num_of_executions |   time [s] |   Geo Times [s] |   Power@Size [~Q/h] |   Throughput@Size |   tenant_id |
|:-----------------|:-----------------|-----------------:|---------:|----------------:|------------:|-----:|-----------------:|--------------------:|-----------:|----------------:|--------------------:|------------------:|------------:|
| clickhouse-1-1-1 | clickhouse-1-1-1 |                1 |        1 |               1 |           1 | 1.00 |               43 |                 129 |         28 |            0.08 |            47858.58 |          16585.71 |          -1 |

#### Query Completion per Phase

| phase            |   pods | Q1 (ClickBench Q0)   | Q2 (ClickBench Q1)   | Q3 (ClickBench Q2)   | Q4 (ClickBench Q3)   | Q5 (ClickBench Q4)   | Q6 (ClickBench Q5)   | Q7 (ClickBench Q6)   | Q8 (ClickBench Q7)   | Q9 (ClickBench Q8)   | Q10 (ClickBench Q9)   | Q11 (ClickBench Q10)   | Q12 (ClickBench Q11)   | Q13 (ClickBench Q12)   | Q14 (ClickBench Q13)   | Q15 (ClickBench Q14)   | Q16 (ClickBench Q15)   | Q17 (ClickBench Q16)   | Q18 (ClickBench Q17)   | Q19 (ClickBench Q18)   | Q20 (ClickBench Q19)   | Q21 (ClickBench Q20)   | Q22 (ClickBench Q21)   | Q23 (ClickBench Q22)   | Q24 (ClickBench Q23)   | Q25 (ClickBench Q24)   | Q26 (ClickBench Q25)   | Q27 (ClickBench Q26)   | Q28 (ClickBench Q27)   | Q29 (ClickBench Q28)   | Q30 (ClickBench Q29)   | Q31 (ClickBench Q30)   | Q32 (ClickBench Q31)   | Q33 (ClickBench Q32)   | Q34 (ClickBench Q33)   | Q35 (ClickBench Q34)   | Q36 (ClickBench Q35)   | Q37 (ClickBench Q36)   | Q38 (ClickBench Q37)   | Q39 (ClickBench Q38)   | Q40 (ClickBench Q39)   | Q41 (ClickBench Q40)   | Q42 (ClickBench Q41)   | Q43 (ClickBench Q42)   | complete   |
|:-----------------|-------:|:---------------------|:---------------------|:---------------------|:---------------------|:---------------------|:---------------------|:---------------------|:---------------------|:---------------------|:----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------|
| clickhouse-1-1-1 |      1 | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                   | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | yes        |

Pods that completed each query, out of the pods the phase ran (`completed/pods`). Counted per phase, so a failure in one phase does not change another phase's row. `complete` = every pod completed every active query.

### ClickBench Runs [s]

| connection           |   queries run 1 |   run 1 sum [s] |   run 1 geo [s] |   queries hot |   hot sum [s] |   hot geo [s] |
|:---------------------|----------------:|----------------:|----------------:|--------------:|--------------:|--------------:|
| clickhouse-1-1-1-1-1 |              43 |           9.198 |           0.098 |            43 |         7.323 |         0.070 |

Run 1 = first run of each query, hot = smaller of runs 2 and 3 (missing unless both succeeded), as upstream ClickBench. No caches are dropped before run 1. Sum and geometric mean over the queries with a value; `queries` counts them.

### ClickBench Runs per Query [s]

| Queries              |   clickhouse-1-1-1-1-1 run 1 |   clickhouse-1-1-1-1-1 hot |
|:---------------------|-----------------------------:|---------------------------:|
| Q1 (ClickBench Q0)   |                        0.058 |                      0.005 |
| Q2 (ClickBench Q1)   |                        0.006 |                      0.003 |
| Q3 (ClickBench Q2)   |                        0.034 |                      0.020 |
| Q4 (ClickBench Q3)   |                        0.042 |                      0.022 |
| Q5 (ClickBench Q4)   |                        0.214 |                      0.145 |
| Q6 (ClickBench Q5)   |                        0.204 |                      0.152 |
| Q7 (ClickBench Q6)   |                        0.019 |                      0.013 |
| Q8 (ClickBench Q7)   |                        0.016 |                      0.014 |
| Q9 (ClickBench Q8)   |                        0.250 |                      0.227 |
| Q10 (ClickBench Q9)  |                        0.318 |                      0.292 |
| Q11 (ClickBench Q10) |                        0.101 |                      0.086 |
| Q12 (ClickBench Q11) |                        0.192 |                      0.089 |
| Q13 (ClickBench Q12) |                        0.175 |                      0.155 |
| Q14 (ClickBench Q13) |                        0.222 |                      0.214 |
| Q15 (ClickBench Q14) |                        0.187 |                      0.210 |
| Q16 (ClickBench Q15) |                        0.136 |                      0.124 |
| Q17 (ClickBench Q16) |                        0.462 |                      0.419 |
| Q18 (ClickBench Q17) |                        0.165 |                      0.158 |
| Q19 (ClickBench Q18) |                        0.751 |                      0.657 |
| Q20 (ClickBench Q19) |                        0.017 |                      0.005 |
| Q21 (ClickBench Q20) |                        0.293 |                      0.144 |
| Q22 (ClickBench Q21) |                        0.356 |                      0.050 |
| Q23 (ClickBench Q22) |                        0.610 |                      0.223 |
| Q24 (ClickBench Q23) |                        0.110 |                      0.044 |
| Q25 (ClickBench Q24) |                        0.025 |                      0.023 |
| Q26 (ClickBench Q25) |                        0.076 |                      0.077 |
| Q27 (ClickBench Q26) |                        0.025 |                      0.022 |
| Q28 (ClickBench Q27) |                        0.051 |                      0.052 |
| Q29 (ClickBench Q28) |                        0.745 |                      0.716 |
| Q30 (ClickBench Q29) |                        0.034 |                      0.037 |
| Q31 (ClickBench Q30) |                        0.194 |                      0.114 |
| Q32 (ClickBench Q31) |                        0.180 |                      0.145 |
| Q33 (ClickBench Q32) |                        0.644 |                      0.578 |
| Q34 (ClickBench Q33) |                        0.997 |                      0.817 |
| Q35 (ClickBench Q34) |                        0.832 |                      0.845 |
| Q36 (ClickBench Q35) |                        0.286 |                      0.271 |
| Q37 (ClickBench Q36) |                        0.031 |                      0.030 |
| Q38 (ClickBench Q37) |                        0.021 |                      0.018 |
| Q39 (ClickBench Q38) |                        0.021 |                      0.018 |
| Q40 (ClickBench Q39) |                        0.055 |                      0.053 |
| Q41 (ClickBench Q40) |                        0.017 |                      0.014 |
| Q42 (ClickBench Q41) |                        0.014 |                      0.013 |
| Q43 (ClickBench Q42) |                        0.014 |                      0.011 |

### Latency of Timer Execution [ms]
| Queries              |   clickhouse-1-1-1-1-1 |
|:---------------------|-----------------------:|
| Q1 (ClickBench Q0)   |                  22.97 |
| Q2 (ClickBench Q1)   |                   4.49 |
| Q3 (ClickBench Q2)   |                  24.53 |
| Q4 (ClickBench Q3)   |                  29.47 |
| Q5 (ClickBench Q4)   |                 195.95 |
| Q6 (ClickBench Q5)   |                 171.21 |
| Q7 (ClickBench Q6)   |                  15.45 |
| Q8 (ClickBench Q7)   |                  15.41 |
| Q9 (ClickBench Q8)   |                 239.53 |
| Q10 (ClickBench Q9)  |                 305.06 |
| Q11 (ClickBench Q10) |                  91.83 |
| Q12 (ClickBench Q11) |                 127.38 |
| Q13 (ClickBench Q12) |                 161.77 |
| Q14 (ClickBench Q13) |                 220.20 |
| Q15 (ClickBench Q14) |                 208.57 |
| Q16 (ClickBench Q15) |                 130.31 |
| Q17 (ClickBench Q16) |                 444.69 |
| Q18 (ClickBench Q17) |                 162.32 |
| Q19 (ClickBench Q18) |                 703.14 |
| Q20 (ClickBench Q19) |                   9.44 |
| Q21 (ClickBench Q20) |                 194.00 |
| Q22 (ClickBench Q21) |                 152.21 |
| Q23 (ClickBench Q22) |                 352.52 |
| Q24 (ClickBench Q23) |                  66.80 |
| Q25 (ClickBench Q24) |                  24.26 |
| Q26 (ClickBench Q25) |                  76.38 |
| Q27 (ClickBench Q26) |                  24.89 |
| Q28 (ClickBench Q27) |                  51.57 |
| Q29 (ClickBench Q28) |                 725.76 |
| Q30 (ClickBench Q29) |                  37.81 |
| Q31 (ClickBench Q30) |                 168.76 |
| Q32 (ClickBench Q31) |                 158.41 |
| Q33 (ClickBench Q32) |                 622.68 |
| Q34 (ClickBench Q33) |                 923.12 |
| Q35 (ClickBench Q34) |                 892.18 |
| Q36 (ClickBench Q35) |                 278.48 |
| Q37 (ClickBench Q36) |                  30.29 |
| Q38 (ClickBench Q37) |                  18.88 |
| Q39 (ClickBench Q38) |                  19.01 |
| Q40 (ClickBench Q39) |                  55.06 |
| Q41 (ClickBench Q40) |                  15.03 |
| Q42 (ClickBench Q41) |                  13.21 |
| Q43 (ClickBench Q42) |                  12.55 |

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
