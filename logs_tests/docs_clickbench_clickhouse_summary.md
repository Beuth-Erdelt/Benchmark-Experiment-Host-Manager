## Show Summary

### Workload
ClickBench Queries (hits (all rows))
* Type: clickbench
* Duration: 697s 
* Code: 1796299246
* This includes the 43 queries of ClickBench (https://github.com/ClickHouse/ClickBench) on the table hits, with the constants of upstream ClickBench. Each query runs three times: run 1, and the hot run = the smaller of runs 2 and 3.
* This experiment compares run time and resource consumption of the ClickBench queries in different DBMS.
  * Data is the hits table of ClickBench, downloaded by the generator (URL and SHA-256 in its log).
  * Each loading pod sends its rows in load commands of 10,000,000 rows, each committed on its own (-xbatch).
  * ClickBench data is loaded and benchmark is executed.
  * Queries use the constants of upstream ClickBench (-xqv fixed).
  * Each query runs 1 time(s) in one stream (upstream: 3), so only run 1 is reported, no hot run. No caches are dropped before run 1.
  * Timeout per query is 1800.
  * Data transfer volume per query is also measured.
  * Load durability is relaxed (-xld; restored after the load).
  * Experiment uses bexhoma version 0.13.4.
  * Experiment is limited to DBMS ['ClickHouse'].
  * Import is handled by 4 processes (pods).
  * Loading is fixed to cl-worker38.
  * Benchmarking is fixed to cl-worker38.
  * SUT is fixed to cl-worker36.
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
  * disk:1080015
  * datadisk:46872
  * volume_size:1.8T
  * volume_used:1.1T
  * cpu_list:0-223
  * requests_cpu:16
  * requests_memory:32Gi
  * limits_cpu:16
  * limits_memory:32Gi
  * resources_total: 16.0 CPU, 32.0 GiB RAM requested in 1 pods
    * sut: 1 x, 16.0 CPU, 32.0 GiB RAM
  * load_durability: relaxed
  * eval_parameters
    * code:1796299246

### Ingestion
* ClickHouse-1: 4 of 4 units ok

### SUT Container Restarts
* bexhoma-sut-clickhouse-1-1796299246-559b8f99dc-sm68h: 0

### Workflow

#### Actual

* DBMS ClickHouse-1 - Experiment 1 Client 1: clickbench (1 pods)

#### Planned

* DBMS ClickHouse-1 - Experiment 1 Client 1: clickbench (1 pods)

### Loading

#### Per Run

| DBMS           |   experiment_run |   SF |   time_load |   time_preload |   time_generate |   time_ingest |   time_postload |   loading_pods |   threads | tenant_id   | type_tenants   |   num_tenants | vol_tenants   |   Throughput [SF/h] | loading_inherited   |
|:---------------|-----------------:|-----:|------------:|---------------:|----------------:|--------------:|----------------:|---------------:|----------:|:------------|:---------------|--------------:|:--------------|--------------------:|:--------------------|
| ClickHouse-1-1 |                1 |    1 |      453.00 |           1.00 |            7.00 |        188.00 |            1.00 |              4 |         0 |             | None           |             0 | False         |                7.95 | False               |

### Benchmarking

#### Per Connection

| connection           | phase            | job                |   experiment_run |   client |   benchmark_run |   child |   SF |   num_of_queries |   num_of_executions |   time [s] |   Geo Times [s] |   Power@Size [~Q/h] |   Throughput@Size |   tenant_id |
|:---------------------|:-----------------|:-------------------|-----------------:|---------:|----------------:|--------:|-----:|-----------------:|--------------------:|-----------:|----------------:|--------------------:|------------------:|------------:|
| clickhouse-1-1-1-1-1 | clickhouse-1-1-1 | clickhouse-1-1-1-1 |                1 |        1 |               1 |       1 | 1.00 |               43 |                  43 |         24 |            0.12 |            31533.44 |           6450.00 |          -1 |

#### Per Phase

| DBMS             | phase            |   experiment_run |   client |   benchmark_run |   pod_count |   SF |   num_of_queries |   num_of_executions |   time [s] |   Geo Times [s] |   Power@Size [~Q/h] |   Throughput@Size |   tenant_id |
|:-----------------|:-----------------|-----------------:|---------:|----------------:|------------:|-----:|-----------------:|--------------------:|-----------:|----------------:|--------------------:|------------------:|------------:|
| clickhouse-1-1-1 | clickhouse-1-1-1 |                1 |        1 |               1 |           1 | 1.00 |               43 |                  43 |         24 |            0.12 |            31533.44 |           6450.00 |          -1 |

#### Query Completion per Phase

| phase            |   pods | Q1 (ClickBench Q0)   | Q2 (ClickBench Q1)   | Q3 (ClickBench Q2)   | Q4 (ClickBench Q3)   | Q5 (ClickBench Q4)   | Q6 (ClickBench Q5)   | Q7 (ClickBench Q6)   | Q8 (ClickBench Q7)   | Q9 (ClickBench Q8)   | Q10 (ClickBench Q9)   | Q11 (ClickBench Q10)   | Q12 (ClickBench Q11)   | Q13 (ClickBench Q12)   | Q14 (ClickBench Q13)   | Q15 (ClickBench Q14)   | Q16 (ClickBench Q15)   | Q17 (ClickBench Q16)   | Q18 (ClickBench Q17)   | Q19 (ClickBench Q18)   | Q20 (ClickBench Q19)   | Q21 (ClickBench Q20)   | Q22 (ClickBench Q21)   | Q23 (ClickBench Q22)   | Q24 (ClickBench Q23)   | Q25 (ClickBench Q24)   | Q26 (ClickBench Q25)   | Q27 (ClickBench Q26)   | Q28 (ClickBench Q27)   | Q29 (ClickBench Q28)   | Q30 (ClickBench Q29)   | Q31 (ClickBench Q30)   | Q32 (ClickBench Q31)   | Q33 (ClickBench Q32)   | Q34 (ClickBench Q33)   | Q35 (ClickBench Q34)   | Q36 (ClickBench Q35)   | Q37 (ClickBench Q36)   | Q38 (ClickBench Q37)   | Q39 (ClickBench Q38)   | Q40 (ClickBench Q39)   | Q41 (ClickBench Q40)   | Q42 (ClickBench Q41)   | Q43 (ClickBench Q42)   | complete   |
|:-----------------|-------:|:---------------------|:---------------------|:---------------------|:---------------------|:---------------------|:---------------------|:---------------------|:---------------------|:---------------------|:----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------|
| clickhouse-1-1-1 |      1 | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                   | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | yes        |

Pods that completed each query, out of the pods the phase ran (`completed/pods`). Counted per phase, so a failure in one phase does not change another phase's row. `complete` = every pod completed every active query.

### ClickBench Runs [s]

| connection           |   queries run 1 |   run 1 sum [s] |   run 1 geo [s] |
|:---------------------|----------------:|----------------:|----------------:|
| clickhouse-1-1-1-1-1 |              43 |          11.040 |           0.114 |

Run 1 = first run of each query; the queries ran fewer than three times (-xqr), so there is no hot run. No caches are dropped before run 1. Sum and geometric mean over the queries with a value; `queries` counts them.

### ClickBench Runs per Query [s]

| Queries              |   clickhouse-1-1-1-1-1 run 1 |
|:---------------------|-----------------------------:|
| Q1 (ClickBench Q0)   |                        0.044 |
| Q2 (ClickBench Q1)   |                        0.006 |
| Q3 (ClickBench Q2)   |                        0.033 |
| Q4 (ClickBench Q3)   |                        0.043 |
| Q5 (ClickBench Q4)   |                        0.251 |
| Q6 (ClickBench Q5)   |                        0.214 |
| Q7 (ClickBench Q6)   |                        0.020 |
| Q8 (ClickBench Q7)   |                        0.018 |
| Q9 (ClickBench Q8)   |                        0.298 |
| Q10 (ClickBench Q9)  |                        0.358 |
| Q11 (ClickBench Q10) |                        0.112 |
| Q12 (ClickBench Q11) |                        0.118 |
| Q13 (ClickBench Q12) |                        0.214 |
| Q14 (ClickBench Q13) |                        0.267 |
| Q15 (ClickBench Q14) |                        0.230 |
| Q16 (ClickBench Q15) |                        0.134 |
| Q17 (ClickBench Q16) |                        0.474 |
| Q18 (ClickBench Q17) |                        0.178 |
| Q19 (ClickBench Q18) |                        0.929 |
| Q20 (ClickBench Q19) |                        0.016 |
| Q21 (ClickBench Q20) |                        0.522 |
| Q22 (ClickBench Q21) |                        0.416 |
| Q23 (ClickBench Q22) |                        0.669 |
| Q24 (ClickBench Q23) |                        0.225 |
| Q25 (ClickBench Q24) |                        0.031 |
| Q26 (ClickBench Q25) |                        0.092 |
| Q27 (ClickBench Q26) |                        0.030 |
| Q28 (ClickBench Q27) |                        0.061 |
| Q29 (ClickBench Q28) |                        1.039 |
| Q30 (ClickBench Q29) |                        0.035 |
| Q31 (ClickBench Q30) |                        0.149 |
| Q32 (ClickBench Q31) |                        0.220 |
| Q33 (ClickBench Q32) |                        0.899 |
| Q34 (ClickBench Q33) |                        1.145 |
| Q35 (ClickBench Q34) |                        1.037 |
| Q36 (ClickBench Q35) |                        0.278 |
| Q37 (ClickBench Q36) |                        0.037 |
| Q38 (ClickBench Q37) |                        0.037 |
| Q39 (ClickBench Q38) |                        0.029 |
| Q40 (ClickBench Q39) |                        0.078 |
| Q41 (ClickBench Q40) |                        0.021 |
| Q42 (ClickBench Q41) |                        0.016 |
| Q43 (ClickBench Q42) |                        0.019 |

### Latency of Timer Execution [ms]
| Queries              |   clickhouse-1-1-1-1-1 |
|:---------------------|-----------------------:|
| Q1 (ClickBench Q0)   |                  44.32 |
| Q2 (ClickBench Q1)   |                   6.17 |
| Q3 (ClickBench Q2)   |                  33.28 |
| Q4 (ClickBench Q3)   |                  43.32 |
| Q5 (ClickBench Q4)   |                 250.58 |
| Q6 (ClickBench Q5)   |                 214.27 |
| Q7 (ClickBench Q6)   |                  20.24 |
| Q8 (ClickBench Q7)   |                  18.48 |
| Q9 (ClickBench Q8)   |                 297.52 |
| Q10 (ClickBench Q9)  |                 357.72 |
| Q11 (ClickBench Q10) |                 112.14 |
| Q12 (ClickBench Q11) |                 117.51 |
| Q13 (ClickBench Q12) |                 213.59 |
| Q14 (ClickBench Q13) |                 266.82 |
| Q15 (ClickBench Q14) |                 230.49 |
| Q16 (ClickBench Q15) |                 133.92 |
| Q17 (ClickBench Q16) |                 473.78 |
| Q18 (ClickBench Q17) |                 177.84 |
| Q19 (ClickBench Q18) |                 928.98 |
| Q20 (ClickBench Q19) |                  16.47 |
| Q21 (ClickBench Q20) |                 521.55 |
| Q22 (ClickBench Q21) |                 415.66 |
| Q23 (ClickBench Q22) |                 668.54 |
| Q24 (ClickBench Q23) |                 225.15 |
| Q25 (ClickBench Q24) |                  30.69 |
| Q26 (ClickBench Q25) |                  91.56 |
| Q27 (ClickBench Q26) |                  30.09 |
| Q28 (ClickBench Q27) |                  61.07 |
| Q29 (ClickBench Q28) |                1038.77 |
| Q30 (ClickBench Q29) |                  34.55 |
| Q31 (ClickBench Q30) |                 148.60 |
| Q32 (ClickBench Q31) |                 219.70 |
| Q33 (ClickBench Q32) |                 898.89 |
| Q34 (ClickBench Q33) |                1144.77 |
| Q35 (ClickBench Q34) |                1037.26 |
| Q36 (ClickBench Q35) |                 278.28 |
| Q37 (ClickBench Q36) |                  37.12 |
| Q38 (ClickBench Q37) |                  36.63 |
| Q39 (ClickBench Q38) |                  29.46 |
| Q40 (ClickBench Q39) |                  78.07 |
| Q41 (ClickBench Q40) |                  20.77 |
| Q42 (ClickBench Q41) |                  16.35 |
| Q43 (ClickBench Q42) |                  18.98 |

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
