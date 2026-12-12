## Show Summary

### Workload
ClickBench Queries (hits (all rows))
* Type: clickbench
* Duration: 765s 
* Code: 1796914953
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
  * disk:1200969
  * datadisk:49336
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
    * code:1796914953

### Ingestion
* ClickHouse-1: 4 of 4 units ok

### SUT Container Restarts
* bexhoma-sut-clickhouse-1-1796914953-79d445c457-xl4s6: 0

### Workflow

#### Actual

* DBMS ClickHouse-1 - Experiment 1 Client 1: clickbench (1 pods)

#### Planned

* DBMS ClickHouse-1 - Experiment 1 Client 1: clickbench (1 pods)

### Loading

#### Per Run

| DBMS           |   experiment_run |   SF |   time_load |   time_preload |   time_generate |   time_ingest |   time_postload |   loading_pods |   threads | tenant_id   | type_tenants   |   num_tenants | vol_tenants   |   Throughput [SF/h] | loading_inherited   |
|:---------------|-----------------:|-----:|------------:|---------------:|----------------:|--------------:|----------------:|---------------:|----------:|:------------|:---------------|--------------:|:--------------|--------------------:|:--------------------|
| ClickHouse-1-1 |                1 |    1 |      490.00 |           1.00 |            9.00 |        234.00 |            1.00 |              4 |         0 |             | None           |             0 | False         |                7.35 | False               |

### Benchmarking

#### Per Connection

| connection           | phase            | job                |   experiment_run |   client |   benchmark_run |   child |   SF |   num_of_queries |   num_of_executions |   time [s] |   Geo Times [s] |   Power@Size [~Q/h] |   Throughput@Size |   tenant_id |
|:---------------------|:-----------------|:-------------------|-----------------:|---------:|----------------:|--------:|-----:|-----------------:|--------------------:|-----------:|----------------:|--------------------:|------------------:|------------:|
| clickhouse-1-1-1-1-1 | clickhouse-1-1-1 | clickhouse-1-1-1-1 |                1 |        1 |               1 |       1 | 1.00 |               43 |                 129 |         28 |            0.08 |            46762.47 |          16585.71 |          -1 |

#### Per Phase

| DBMS             | phase            |   experiment_run |   client |   benchmark_run |   pod_count |   SF |   num_of_queries |   num_of_executions |   time [s] |   Geo Times [s] |   Power@Size [~Q/h] |   Throughput@Size |   tenant_id |
|:-----------------|:-----------------|-----------------:|---------:|----------------:|------------:|-----:|-----------------:|--------------------:|-----------:|----------------:|--------------------:|------------------:|------------:|
| clickhouse-1-1-1 | clickhouse-1-1-1 |                1 |        1 |               1 |           1 | 1.00 |               43 |                 129 |         28 |            0.08 |            46762.47 |          16585.71 |          -1 |

#### Query Completion per Phase

| phase            |   pods | Q1 (ClickBench Q0)   | Q2 (ClickBench Q1)   | Q3 (ClickBench Q2)   | Q4 (ClickBench Q3)   | Q5 (ClickBench Q4)   | Q6 (ClickBench Q5)   | Q7 (ClickBench Q6)   | Q8 (ClickBench Q7)   | Q9 (ClickBench Q8)   | Q10 (ClickBench Q9)   | Q11 (ClickBench Q10)   | Q12 (ClickBench Q11)   | Q13 (ClickBench Q12)   | Q14 (ClickBench Q13)   | Q15 (ClickBench Q14)   | Q16 (ClickBench Q15)   | Q17 (ClickBench Q16)   | Q18 (ClickBench Q17)   | Q19 (ClickBench Q18)   | Q20 (ClickBench Q19)   | Q21 (ClickBench Q20)   | Q22 (ClickBench Q21)   | Q23 (ClickBench Q22)   | Q24 (ClickBench Q23)   | Q25 (ClickBench Q24)   | Q26 (ClickBench Q25)   | Q27 (ClickBench Q26)   | Q28 (ClickBench Q27)   | Q29 (ClickBench Q28)   | Q30 (ClickBench Q29)   | Q31 (ClickBench Q30)   | Q32 (ClickBench Q31)   | Q33 (ClickBench Q32)   | Q34 (ClickBench Q33)   | Q35 (ClickBench Q34)   | Q36 (ClickBench Q35)   | Q37 (ClickBench Q36)   | Q38 (ClickBench Q37)   | Q39 (ClickBench Q38)   | Q40 (ClickBench Q39)   | Q41 (ClickBench Q40)   | Q42 (ClickBench Q41)   | Q43 (ClickBench Q42)   | complete   |
|:-----------------|-------:|:---------------------|:---------------------|:---------------------|:---------------------|:---------------------|:---------------------|:---------------------|:---------------------|:---------------------|:----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------|
| clickhouse-1-1-1 |      1 | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                   | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | yes        |

Pods that completed each query, out of the pods the phase ran (`completed/pods`). Counted per phase, so a failure in one phase does not change another phase's row. `complete` = every pod completed every active query.

### ClickBench Runs [s]

| connection           |   queries run 1 |   run 1 sum [s] |   run 1 geo [s] |   queries hot |   hot sum [s] |   hot geo [s] |
|:---------------------|----------------:|----------------:|----------------:|--------------:|--------------:|--------------:|
| clickhouse-1-1-1-1-1 |              43 |           9.809 |           0.104 |            43 |         7.372 |         0.072 |

Run 1 = first run of each query, hot = smaller of runs 2 and 3 (missing unless both succeeded), as upstream ClickBench. No caches are dropped before run 1. Sum and geometric mean over the queries with a value; `queries` counts them.

### ClickBench Runs per Query [s]

| Queries              |   clickhouse-1-1-1-1-1 run 1 |   clickhouse-1-1-1-1-1 hot |
|:---------------------|-----------------------------:|---------------------------:|
| Q1 (ClickBench Q0)   |                        0.057 |                      0.004 |
| Q2 (ClickBench Q1)   |                        0.008 |                      0.004 |
| Q3 (ClickBench Q2)   |                        0.038 |                      0.030 |
| Q4 (ClickBench Q3)   |                        0.041 |                      0.026 |
| Q5 (ClickBench Q4)   |                        0.256 |                      0.152 |
| Q6 (ClickBench Q5)   |                        0.219 |                      0.196 |
| Q7 (ClickBench Q6)   |                        0.021 |                      0.012 |
| Q8 (ClickBench Q7)   |                        0.014 |                      0.013 |
| Q9 (ClickBench Q8)   |                        0.255 |                      0.226 |
| Q10 (ClickBench Q9)  |                        0.283 |                      0.253 |
| Q11 (ClickBench Q10) |                        0.091 |                      0.099 |
| Q12 (ClickBench Q11) |                        0.139 |                      0.096 |
| Q13 (ClickBench Q12) |                        0.155 |                      0.165 |
| Q14 (ClickBench Q13) |                        0.266 |                      0.240 |
| Q15 (ClickBench Q14) |                        0.220 |                      0.209 |
| Q16 (ClickBench Q15) |                        0.129 |                      0.126 |
| Q17 (ClickBench Q16) |                        0.451 |                      0.439 |
| Q18 (ClickBench Q17) |                        0.176 |                      0.178 |
| Q19 (ClickBench Q18) |                        0.855 |                      0.706 |
| Q20 (ClickBench Q19) |                        0.020 |                      0.005 |
| Q21 (ClickBench Q20) |                        0.575 |                      0.157 |
| Q22 (ClickBench Q21) |                        0.414 |                      0.058 |
| Q23 (ClickBench Q22) |                        0.589 |                      0.250 |
| Q24 (ClickBench Q23) |                        0.140 |                      0.043 |
| Q25 (ClickBench Q24) |                        0.028 |                      0.026 |
| Q26 (ClickBench Q25) |                        0.084 |                      0.079 |
| Q27 (ClickBench Q26) |                        0.027 |                      0.025 |
| Q28 (ClickBench Q27) |                        0.057 |                      0.054 |
| Q29 (ClickBench Q28) |                        0.963 |                      0.769 |
| Q30 (ClickBench Q29) |                        0.031 |                      0.030 |
| Q31 (ClickBench Q30) |                        0.133 |                      0.113 |
| Q32 (ClickBench Q31) |                        0.228 |                      0.129 |
| Q33 (ClickBench Q32) |                        0.752 |                      0.630 |
| Q34 (ClickBench Q33) |                        0.862 |                      0.723 |
| Q35 (ClickBench Q34) |                        0.791 |                      0.710 |
| Q36 (ClickBench Q35) |                        0.245 |                      0.229 |
| Q37 (ClickBench Q36) |                        0.030 |                      0.024 |
| Q38 (ClickBench Q37) |                        0.019 |                      0.018 |
| Q39 (ClickBench Q38) |                        0.017 |                      0.016 |
| Q40 (ClickBench Q39) |                        0.084 |                      0.068 |
| Q41 (ClickBench Q40) |                        0.018 |                      0.020 |
| Q42 (ClickBench Q41) |                        0.013 |                      0.012 |
| Q43 (ClickBench Q42) |                        0.018 |                      0.010 |

### Latency of Timer Execution [ms]
| Queries              |   clickhouse-1-1-1-1-1 |
|:---------------------|-----------------------:|
| Q1 (ClickBench Q0)   |                  21.87 |
| Q2 (ClickBench Q1)   |                   5.47 |
| Q3 (ClickBench Q2)   |                  32.73 |
| Q4 (ClickBench Q3)   |                  32.88 |
| Q5 (ClickBench Q4)   |                 197.00 |
| Q6 (ClickBench Q5)   |                 204.39 |
| Q7 (ClickBench Q6)   |                  15.60 |
| Q8 (ClickBench Q7)   |                  13.58 |
| Q9 (ClickBench Q8)   |                 251.92 |
| Q10 (ClickBench Q9)  |                 275.77 |
| Q11 (ClickBench Q10) |                  99.40 |
| Q12 (ClickBench Q11) |                 113.12 |
| Q13 (ClickBench Q12) |                 174.98 |
| Q14 (ClickBench Q13) |                 252.65 |
| Q15 (ClickBench Q14) |                 214.97 |
| Q16 (ClickBench Q15) |                 127.33 |
| Q17 (ClickBench Q16) |                 443.15 |
| Q18 (ClickBench Q17) |                 177.79 |
| Q19 (ClickBench Q18) |                 782.93 |
| Q20 (ClickBench Q19) |                  10.76 |
| Q21 (ClickBench Q20) |                 301.10 |
| Q22 (ClickBench Q21) |                 176.86 |
| Q23 (ClickBench Q22) |                 364.82 |
| Q24 (ClickBench Q23) |                  78.00 |
| Q25 (ClickBench Q24) |                  26.58 |
| Q26 (ClickBench Q25) |                  80.86 |
| Q27 (ClickBench Q26) |                  27.58 |
| Q28 (ClickBench Q27) |                  55.50 |
| Q29 (ClickBench Q28) |                 839.16 |
| Q30 (ClickBench Q29) |                  30.24 |
| Q31 (ClickBench Q30) |                 122.86 |
| Q32 (ClickBench Q31) |                 166.23 |
| Q33 (ClickBench Q32) |                 679.66 |
| Q34 (ClickBench Q33) |                 843.70 |
| Q35 (ClickBench Q34) |                 762.31 |
| Q36 (ClickBench Q35) |                 234.92 |
| Q37 (ClickBench Q36) |                  26.34 |
| Q38 (ClickBench Q37) |                  18.17 |
| Q39 (ClickBench Q38) |                  16.85 |
| Q40 (ClickBench Q39) |                  75.51 |
| Q41 (ClickBench Q40) |                  20.56 |
| Q42 (ClickBench Q41) |                  12.35 |
| Q43 (ClickBench Q42) |                  13.28 |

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
