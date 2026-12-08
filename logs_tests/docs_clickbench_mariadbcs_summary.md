## Show Summary

### Workload
ClickBench Queries (hits (all rows))
* Type: clickbench
* Duration: 3478s 
* Code: 1796584436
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
  * Experiment uses bexhoma version 0.13.5.
  * Experiment is limited to DBMS ['MariaDBCS'].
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
  * SUT requests 16 CPU and 128Gi RAM. CPU limit is 16. RAM limit is 128Gi.

### Connections
* mariadbcs-1-1-1-1-1 uses docker image mariadb:12.3.3
  * RAM:2164173156352
  * CPU:INTEL(R) XEON(R) PLATINUM 8570
  * Cores:224
  * host:6.8.0-147-generic
  * node:cl-worker36
  * disk:948361
  * datadisk:18037
  * cpu_list:0-223
  * args:['--max_connections=1500', '--character-set-server=utf8mb4', '--collation-server=utf8mb4_bin']
  * requests_cpu:16
  * requests_memory:128Gi
  * limits_cpu:16
  * limits_memory:128Gi
  * resources_total: 16.0 CPU, 128.0 GiB RAM requested in 1 pods
    * sut: 1 x, 16.0 CPU, 128.0 GiB RAM
  * load_durability: relaxed
  * eval_parameters
    * code:1796584436

### Ingestion
* MariaDBCS-1: 1 of 1 units ok

### SUT Container Restarts
* bexhoma-sut-mariadbcs-1-1796584436-7ff64fdfcb-kc28g: 0

### Workflow

#### Actual

* DBMS MariaDBCS-1 - Experiment 1 Client 1: clickbench (1 pods)

#### Planned

* DBMS MariaDBCS-1 - Experiment 1 Client 1: clickbench (1 pods)

### Loading

#### Per Run

| DBMS          |   experiment_run |   SF |   time_load |   time_preload |   time_generate |   time_ingest |   time_postload |   loading_pods |   threads | tenant_id   | type_tenants   |   num_tenants | vol_tenants   |   Throughput [SF/h] | loading_inherited   |
|:--------------|-----------------:|-----:|------------:|---------------:|----------------:|--------------:|----------------:|---------------:|----------:|:------------|:---------------|--------------:|:--------------|--------------------:|:--------------------|
| MariaDBCS-1-1 |                1 |    1 |     1838.00 |           4.00 |            0.00 |       1825.00 |            5.00 |              1 |         0 |             | None           |             0 | False         |                1.96 | False               |

### Benchmarking

#### Per Connection

| connection          | phase           | job               |   experiment_run |   client |   benchmark_run |   child |   SF |   num_of_queries |   num_of_executions |   time [s] |   Geo Times [s] |   Power@Size [~Q/h] |   Throughput@Size |   tenant_id |
|:--------------------|:----------------|:------------------|-----------------:|---------:|----------------:|--------:|-----:|-----------------:|--------------------:|-----------:|----------------:|--------------------:|------------------:|------------:|
| mariadbcs-1-1-1-1-1 | mariadbcs-1-1-1 | mariadbcs-1-1-1-1 |                1 |        1 |               1 |       1 | 1.00 |               43 |                  43 |       1403 |            7.68 |              469.39 |            110.33 |          -1 |

#### Per Phase

| DBMS            | phase           |   experiment_run |   client |   benchmark_run |   pod_count |   SF |   num_of_queries |   num_of_executions |   time [s] |   Geo Times [s] |   Power@Size [~Q/h] |   Throughput@Size |   tenant_id |
|:----------------|:----------------|-----------------:|---------:|----------------:|------------:|-----:|-----------------:|--------------------:|-----------:|----------------:|--------------------:|------------------:|------------:|
| mariadbcs-1-1-1 | mariadbcs-1-1-1 |                1 |        1 |               1 |           1 | 1.00 |               43 |                  43 |       1403 |            7.68 |              469.39 |            110.33 |          -1 |

#### Query Completion per Phase

| phase           |   pods | Q1 (ClickBench Q0)   | Q2 (ClickBench Q1)   | Q3 (ClickBench Q2)   | Q4 (ClickBench Q3)   | Q5 (ClickBench Q4)   | Q6 (ClickBench Q5)   | Q7 (ClickBench Q6)   | Q8 (ClickBench Q7)   | Q9 (ClickBench Q8)   | Q10 (ClickBench Q9)   | Q11 (ClickBench Q10)   | Q12 (ClickBench Q11)   | Q13 (ClickBench Q12)   | Q14 (ClickBench Q13)   | Q15 (ClickBench Q14)   | Q16 (ClickBench Q15)   | Q17 (ClickBench Q16)   | Q18 (ClickBench Q17)   | Q19 (ClickBench Q18)   | Q20 (ClickBench Q19)   | Q21 (ClickBench Q20)   | Q22 (ClickBench Q21)   | Q23 (ClickBench Q22)   | Q24 (ClickBench Q23)   | Q25 (ClickBench Q24)   | Q26 (ClickBench Q25)   | Q27 (ClickBench Q26)   | Q28 (ClickBench Q27)   | Q29 (ClickBench Q28)   | Q30 (ClickBench Q29)   | Q31 (ClickBench Q30)   | Q32 (ClickBench Q31)   | Q33 (ClickBench Q32)   | Q34 (ClickBench Q33)   | Q35 (ClickBench Q34)   | Q36 (ClickBench Q35)   | Q37 (ClickBench Q36)   | Q38 (ClickBench Q37)   | Q39 (ClickBench Q38)   | Q40 (ClickBench Q39)   | Q41 (ClickBench Q40)   | Q42 (ClickBench Q41)   | Q43 (ClickBench Q42)   | complete   |
|:----------------|-------:|:---------------------|:---------------------|:---------------------|:---------------------|:---------------------|:---------------------|:---------------------|:---------------------|:---------------------|:----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------|
| mariadbcs-1-1-1 |      1 | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                   | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | yes        |

Pods that completed each query, out of the pods the phase ran (`completed/pods`). Counted per phase, so a failure in one phase does not change another phase's row. `complete` = every pod completed every active query.

### ClickBench Runs [s]

| connection          |   queries run 1 |   run 1 sum [s] |   run 1 geo [s] |
|:--------------------|----------------:|----------------:|----------------:|
| mariadbcs-1-1-1-1-1 |              43 |        1396.966 |           7.669 |

Run 1 = first run of each query; the queries ran fewer than three times (-xqr), so there is no hot run. No caches are dropped before run 1. Sum and geometric mean over the queries with a value; `queries` counts them.

### ClickBench Runs per Query [s]

| Queries              |   mariadbcs-1-1-1-1-1 run 1 |
|:---------------------|----------------------------:|
| Q1 (ClickBench Q0)   |                       0.806 |
| Q2 (ClickBench Q1)   |                       0.258 |
| Q3 (ClickBench Q2)   |                       1.098 |
| Q4 (ClickBench Q3)   |                       0.843 |
| Q5 (ClickBench Q4)   |                       1.892 |
| Q6 (ClickBench Q5)   |                       3.026 |
| Q7 (ClickBench Q6)   |                       0.744 |
| Q8 (ClickBench Q7)   |                       0.383 |
| Q9 (ClickBench Q8)   |                       5.243 |
| Q10 (ClickBench Q9)  |                      21.565 |
| Q11 (ClickBench Q10) |                      12.954 |
| Q12 (ClickBench Q11) |                      13.479 |
| Q13 (ClickBench Q12) |                      79.728 |
| Q14 (ClickBench Q13) |                      83.497 |
| Q15 (ClickBench Q14) |                      83.042 |
| Q16 (ClickBench Q15) |                       3.717 |
| Q17 (ClickBench Q16) |                       7.958 |
| Q18 (ClickBench Q17) |                       5.506 |
| Q19 (ClickBench Q18) |                      19.492 |
| Q20 (ClickBench Q19) |                       0.362 |
| Q21 (ClickBench Q20) |                      23.589 |
| Q22 (ClickBench Q21) |                      58.767 |
| Q23 (ClickBench Q22) |                      59.217 |
| Q24 (ClickBench Q23) |                     145.052 |
| Q25 (ClickBench Q24) |                      80.075 |
| Q26 (ClickBench Q25) |                      84.085 |
| Q27 (ClickBench Q26) |                      76.935 |
| Q28 (ClickBench Q27) |                      20.318 |
| Q29 (ClickBench Q28) |                     203.259 |
| Q30 (ClickBench Q29) |                      60.380 |
| Q31 (ClickBench Q30) |                      83.490 |
| Q32 (ClickBench Q31) |                      84.104 |
| Q33 (ClickBench Q32) |                      20.860 |
| Q34 (ClickBench Q33) |                      12.733 |
| Q35 (ClickBench Q34) |                      23.819 |
| Q36 (ClickBench Q35) |                       5.326 |
| Q37 (ClickBench Q36) |                       1.203 |
| Q38 (ClickBench Q37) |                       5.936 |
| Q39 (ClickBench Q38) |                       0.324 |
| Q40 (ClickBench Q39) |                       0.781 |
| Q41 (ClickBench Q40) |                       0.262 |
| Q42 (ClickBench Q41) |                       0.288 |
| Q43 (ClickBench Q42) |                       0.567 |

### Latency of Timer Execution [ms]
| Queries              |   mariadbcs-1-1-1-1-1 |
|:---------------------|----------------------:|
| Q1 (ClickBench Q0)   |                805.70 |
| Q2 (ClickBench Q1)   |                257.76 |
| Q3 (ClickBench Q2)   |               1098.01 |
| Q4 (ClickBench Q3)   |                842.93 |
| Q5 (ClickBench Q4)   |               1891.90 |
| Q6 (ClickBench Q5)   |               3026.36 |
| Q7 (ClickBench Q6)   |                744.18 |
| Q8 (ClickBench Q7)   |                382.65 |
| Q9 (ClickBench Q8)   |               5243.29 |
| Q10 (ClickBench Q9)  |              21564.98 |
| Q11 (ClickBench Q10) |              12953.86 |
| Q12 (ClickBench Q11) |              13478.78 |
| Q13 (ClickBench Q12) |              79728.42 |
| Q14 (ClickBench Q13) |              83497.37 |
| Q15 (ClickBench Q14) |              83041.62 |
| Q16 (ClickBench Q15) |               3717.22 |
| Q17 (ClickBench Q16) |               7957.91 |
| Q18 (ClickBench Q17) |               5506.00 |
| Q19 (ClickBench Q18) |              19492.13 |
| Q20 (ClickBench Q19) |                361.64 |
| Q21 (ClickBench Q20) |              23588.77 |
| Q22 (ClickBench Q21) |              58767.30 |
| Q23 (ClickBench Q22) |              59217.48 |
| Q24 (ClickBench Q23) |             145052.11 |
| Q25 (ClickBench Q24) |              80074.57 |
| Q26 (ClickBench Q25) |              84085.30 |
| Q27 (ClickBench Q26) |              76934.62 |
| Q28 (ClickBench Q27) |              20317.87 |
| Q29 (ClickBench Q28) |             203259.46 |
| Q30 (ClickBench Q29) |              60380.20 |
| Q31 (ClickBench Q30) |              83489.63 |
| Q32 (ClickBench Q31) |              84104.40 |
| Q33 (ClickBench Q32) |              20859.82 |
| Q34 (ClickBench Q33) |              12732.72 |
| Q35 (ClickBench Q34) |              23819.42 |
| Q36 (ClickBench Q35) |               5326.26 |
| Q37 (ClickBench Q36) |               1203.39 |
| Q38 (ClickBench Q37) |               5936.27 |
| Q39 (ClickBench Q38) |                324.40 |
| Q40 (ClickBench Q39) |                781.10 |
| Q41 (ClickBench Q40) |                262.37 |
| Q42 (ClickBench Q41) |                288.03 |
| Q43 (ClickBench Q42) |                567.34 |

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
