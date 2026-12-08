## Show Summary

### Workload
ClickBench Queries (hits (all rows))
* Type: clickbench
* Duration: 736s 
* Code: 1796580012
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
  * Experiment uses bexhoma version 0.13.5.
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
  * disk:978190
  * datadisk:49284
  * volume_size:1.8T
  * volume_used:956G
  * cpu_list:0-223
  * requests_cpu:16
  * requests_memory:32Gi
  * limits_cpu:16
  * limits_memory:32Gi
  * resources_total: 16.0 CPU, 32.0 GiB RAM requested in 1 pods
    * sut: 1 x, 16.0 CPU, 32.0 GiB RAM
  * load_durability: relaxed
  * eval_parameters
    * code:1796580012

### Ingestion
* ClickHouse-1: 4 of 4 units ok

### SUT Container Restarts
* bexhoma-sut-clickhouse-1-1796580012-77dcb8865f-ls4qj: 0

### Workflow

#### Actual

* DBMS ClickHouse-1 - Experiment 1 Client 1: clickbench (1 pods)

#### Planned

* DBMS ClickHouse-1 - Experiment 1 Client 1: clickbench (1 pods)

### Loading

#### Per Run

| DBMS           |   experiment_run |   SF |   time_load |   time_preload |   time_generate |   time_ingest |   time_postload |   loading_pods |   threads | tenant_id   | type_tenants   |   num_tenants | vol_tenants   |   Throughput [SF/h] | loading_inherited   |
|:---------------|-----------------:|-----:|------------:|---------------:|----------------:|--------------:|----------------:|---------------:|----------:|:------------|:---------------|--------------:|:--------------|--------------------:|:--------------------|
| ClickHouse-1-1 |                1 |    1 |      471.00 |           3.00 |           11.00 |        235.00 |            2.00 |              4 |         0 |             | None           |             0 | False         |                7.64 | False               |

### Benchmarking

#### Per Connection

| connection           | phase            | job                |   experiment_run |   client |   benchmark_run |   child |   SF |   num_of_queries |   num_of_executions |   time [s] |   Geo Times [s] |   Power@Size [~Q/h] |   Throughput@Size |   tenant_id |
|:---------------------|:-----------------|:-------------------|-----------------:|---------:|----------------:|--------:|-----:|-----------------:|--------------------:|-----------:|----------------:|--------------------:|------------------:|------------:|
| clickhouse-1-1-1-1-1 | clickhouse-1-1-1 | clickhouse-1-1-1-1 |                1 |        1 |               1 |       1 | 1.00 |               43 |                 129 |         34 |            0.08 |            49244.87 |          13658.82 |          -1 |

#### Per Phase

| DBMS             | phase            |   experiment_run |   client |   benchmark_run |   pod_count |   SF |   num_of_queries |   num_of_executions |   time [s] |   Geo Times [s] |   Power@Size [~Q/h] |   Throughput@Size |   tenant_id |
|:-----------------|:-----------------|-----------------:|---------:|----------------:|------------:|-----:|-----------------:|--------------------:|-----------:|----------------:|--------------------:|------------------:|------------:|
| clickhouse-1-1-1 | clickhouse-1-1-1 |                1 |        1 |               1 |           1 | 1.00 |               43 |                 129 |         34 |            0.08 |            49244.87 |          13658.82 |          -1 |

#### Query Completion per Phase

| phase            |   pods | Q1 (ClickBench Q0)   | Q2 (ClickBench Q1)   | Q3 (ClickBench Q2)   | Q4 (ClickBench Q3)   | Q5 (ClickBench Q4)   | Q6 (ClickBench Q5)   | Q7 (ClickBench Q6)   | Q8 (ClickBench Q7)   | Q9 (ClickBench Q8)   | Q10 (ClickBench Q9)   | Q11 (ClickBench Q10)   | Q12 (ClickBench Q11)   | Q13 (ClickBench Q12)   | Q14 (ClickBench Q13)   | Q15 (ClickBench Q14)   | Q16 (ClickBench Q15)   | Q17 (ClickBench Q16)   | Q18 (ClickBench Q17)   | Q19 (ClickBench Q18)   | Q20 (ClickBench Q19)   | Q21 (ClickBench Q20)   | Q22 (ClickBench Q21)   | Q23 (ClickBench Q22)   | Q24 (ClickBench Q23)   | Q25 (ClickBench Q24)   | Q26 (ClickBench Q25)   | Q27 (ClickBench Q26)   | Q28 (ClickBench Q27)   | Q29 (ClickBench Q28)   | Q30 (ClickBench Q29)   | Q31 (ClickBench Q30)   | Q32 (ClickBench Q31)   | Q33 (ClickBench Q32)   | Q34 (ClickBench Q33)   | Q35 (ClickBench Q34)   | Q36 (ClickBench Q35)   | Q37 (ClickBench Q36)   | Q38 (ClickBench Q37)   | Q39 (ClickBench Q38)   | Q40 (ClickBench Q39)   | Q41 (ClickBench Q40)   | Q42 (ClickBench Q41)   | Q43 (ClickBench Q42)   | complete   |
|:-----------------|-------:|:---------------------|:---------------------|:---------------------|:---------------------|:---------------------|:---------------------|:---------------------|:---------------------|:---------------------|:----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------|
| clickhouse-1-1-1 |      1 | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                   | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | yes        |

Pods that completed each query, out of the pods the phase ran (`completed/pods`). Counted per phase, so a failure in one phase does not change another phase's row. `complete` = every pod completed every active query.

### ClickBench Runs [s]

| connection           |   queries run 1 |   run 1 sum [s] |   run 1 geo [s] |   queries hot |   hot sum [s] |   hot geo [s] |
|:---------------------|----------------:|----------------:|----------------:|--------------:|--------------:|--------------:|
| clickhouse-1-1-1-1-1 |              43 |           9.487 |           0.101 |            43 |         6.848 |         0.067 |

Run 1 = first run of each query, hot = smaller of runs 2 and 3 (missing unless both succeeded), as upstream ClickBench. No caches are dropped before run 1. Sum and geometric mean over the queries with a value; `queries` counts them.

### ClickBench Runs per Query [s]

| Queries              |   clickhouse-1-1-1-1-1 run 1 |   clickhouse-1-1-1-1-1 hot |
|:---------------------|-----------------------------:|---------------------------:|
| Q1 (ClickBench Q0)   |                        0.049 |                      0.004 |
| Q2 (ClickBench Q1)   |                        0.007 |                      0.004 |
| Q3 (ClickBench Q2)   |                        0.031 |                      0.019 |
| Q4 (ClickBench Q3)   |                        0.042 |                      0.024 |
| Q5 (ClickBench Q4)   |                        0.209 |                      0.135 |
| Q6 (ClickBench Q5)   |                        0.219 |                      0.170 |
| Q7 (ClickBench Q6)   |                        0.024 |                      0.015 |
| Q8 (ClickBench Q7)   |                        0.017 |                      0.016 |
| Q9 (ClickBench Q8)   |                        0.306 |                      0.248 |
| Q10 (ClickBench Q9)  |                        0.292 |                      0.251 |
| Q11 (ClickBench Q10) |                        0.095 |                      0.085 |
| Q12 (ClickBench Q11) |                        0.096 |                      0.085 |
| Q13 (ClickBench Q12) |                        0.204 |                      0.153 |
| Q14 (ClickBench Q13) |                        0.229 |                      0.209 |
| Q15 (ClickBench Q14) |                        0.181 |                      0.175 |
| Q16 (ClickBench Q15) |                        0.109 |                      0.109 |
| Q17 (ClickBench Q16) |                        0.469 |                      0.356 |
| Q18 (ClickBench Q17) |                        0.174 |                      0.147 |
| Q19 (ClickBench Q18) |                        0.753 |                      0.637 |
| Q20 (ClickBench Q19) |                        0.015 |                      0.005 |
| Q21 (ClickBench Q20) |                        0.494 |                      0.128 |
| Q22 (ClickBench Q21) |                        0.345 |                      0.050 |
| Q23 (ClickBench Q22) |                        0.528 |                      0.200 |
| Q24 (ClickBench Q23) |                        0.258 |                      0.043 |
| Q25 (ClickBench Q24) |                        0.025 |                      0.024 |
| Q26 (ClickBench Q25) |                        0.068 |                      0.068 |
| Q27 (ClickBench Q26) |                        0.025 |                      0.023 |
| Q28 (ClickBench Q27) |                        0.050 |                      0.047 |
| Q29 (ClickBench Q28) |                        0.883 |                      0.635 |
| Q30 (ClickBench Q29) |                        0.029 |                      0.027 |
| Q31 (ClickBench Q30) |                        0.122 |                      0.104 |
| Q32 (ClickBench Q31) |                        0.217 |                      0.128 |
| Q33 (ClickBench Q32) |                        0.715 |                      0.622 |
| Q34 (ClickBench Q33) |                        0.889 |                      0.792 |
| Q35 (ClickBench Q34) |                        0.886 |                      0.740 |
| Q36 (ClickBench Q35) |                        0.229 |                      0.221 |
| Q37 (ClickBench Q36) |                        0.039 |                      0.028 |
| Q38 (ClickBench Q37) |                        0.026 |                      0.019 |
| Q39 (ClickBench Q38) |                        0.022 |                      0.017 |
| Q40 (ClickBench Q39) |                        0.063 |                      0.049 |
| Q41 (ClickBench Q40) |                        0.018 |                      0.014 |
| Q42 (ClickBench Q41) |                        0.016 |                      0.013 |
| Q43 (ClickBench Q42) |                        0.018 |                      0.011 |

### Latency of Timer Execution [ms]
| Queries              |   clickhouse-1-1-1-1-1 |
|:---------------------|-----------------------:|
| Q1 (ClickBench Q0)   |                  19.26 |
| Q2 (ClickBench Q1)   |                   5.67 |
| Q3 (ClickBench Q2)   |                  23.17 |
| Q4 (ClickBench Q3)   |                  29.96 |
| Q5 (ClickBench Q4)   |                 167.90 |
| Q6 (ClickBench Q5)   |                 186.48 |
| Q7 (ClickBench Q6)   |                  19.55 |
| Q8 (ClickBench Q7)   |                  16.58 |
| Q9 (ClickBench Q8)   |                 274.89 |
| Q10 (ClickBench Q9)  |                 276.81 |
| Q11 (ClickBench Q10) |                  91.69 |
| Q12 (ClickBench Q11) |                  92.58 |
| Q13 (ClickBench Q12) |                 187.22 |
| Q14 (ClickBench Q13) |                 215.63 |
| Q15 (ClickBench Q14) |                 179.23 |
| Q16 (ClickBench Q15) |                 109.42 |
| Q17 (ClickBench Q16) |                 437.15 |
| Q18 (ClickBench Q17) |                 158.59 |
| Q19 (ClickBench Q18) |                 679.72 |
| Q20 (ClickBench Q19) |                   9.05 |
| Q21 (ClickBench Q20) |                 252.27 |
| Q22 (ClickBench Q21) |                 148.28 |
| Q23 (ClickBench Q22) |                 311.18 |
| Q24 (ClickBench Q23) |                 115.41 |
| Q25 (ClickBench Q24) |                  24.24 |
| Q26 (ClickBench Q25) |                  68.44 |
| Q27 (ClickBench Q26) |                  25.35 |
| Q28 (ClickBench Q27) |                  48.16 |
| Q29 (ClickBench Q28) |                 745.55 |
| Q30 (ClickBench Q29) |                  28.21 |
| Q31 (ClickBench Q30) |                 110.85 |
| Q32 (ClickBench Q31) |                 158.78 |
| Q33 (ClickBench Q32) |                 662.82 |
| Q34 (ClickBench Q33) |                 918.25 |
| Q35 (ClickBench Q34) |                 801.34 |
| Q36 (ClickBench Q35) |                 224.89 |
| Q37 (ClickBench Q36) |                  31.72 |
| Q38 (ClickBench Q37) |                  21.45 |
| Q39 (ClickBench Q38) |                  19.22 |
| Q40 (ClickBench Q39) |                  54.32 |
| Q41 (ClickBench Q40) |                  16.96 |
| Q42 (ClickBench Q41) |                  15.20 |
| Q43 (ClickBench Q42) |                  14.22 |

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
