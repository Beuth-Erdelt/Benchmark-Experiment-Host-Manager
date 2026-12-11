## Show Summary

### Workload
ClickBench Queries (hits (all rows))
* Type: clickbench
* Duration: 3238s 
* Code: 1796844321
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
  * Experiment uses bexhoma version 0.13.6.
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
  * disk:1155057
  * datadisk:18036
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
    * code:1796844321

### Ingestion
* MariaDBCS-1: 1 of 1 units ok

### SUT Container Restarts
* bexhoma-sut-mariadbcs-1-1796844321-75f7f6b988-5988m: 0

### Workflow

#### Actual

* DBMS MariaDBCS-1 - Experiment 1 Client 1: clickbench (1 pods)

#### Planned

* DBMS MariaDBCS-1 - Experiment 1 Client 1: clickbench (1 pods)

### Loading

#### Per Run

| DBMS          |   experiment_run |   SF |   time_load |   time_preload |   time_generate |   time_ingest |   time_postload |   loading_pods |   threads | tenant_id   | type_tenants   |   num_tenants | vol_tenants   |   Throughput [SF/h] | loading_inherited   |
|:--------------|-----------------:|-----:|------------:|---------------:|----------------:|--------------:|----------------:|---------------:|----------:|:------------|:---------------|--------------:|:--------------|--------------------:|:--------------------|
| MariaDBCS-1-1 |                1 |    1 |     1838.00 |           2.00 |            1.00 |       1830.00 |            3.00 |              1 |         0 |             | None           |             0 | False         |                1.96 | False               |

### Benchmarking

#### Per Connection

| connection          | phase           | job               |   experiment_run |   client |   benchmark_run |   child |   SF |   num_of_queries |   num_of_executions |   time [s] |   Geo Times [s] |   Power@Size [~Q/h] |   Throughput@Size |   tenant_id |
|:--------------------|:----------------|:------------------|-----------------:|---------:|----------------:|--------:|-----:|-----------------:|--------------------:|-----------:|----------------:|--------------------:|------------------:|------------:|
| mariadbcs-1-1-1-1-1 | mariadbcs-1-1-1 | mariadbcs-1-1-1-1 |                1 |        1 |               1 |       1 | 1.00 |               43 |                  43 |       1171 |            6.61 |              545.78 |            132.19 |          -1 |

#### Per Phase

| DBMS            | phase           |   experiment_run |   client |   benchmark_run |   pod_count |   SF |   num_of_queries |   num_of_executions |   time [s] |   Geo Times [s] |   Power@Size [~Q/h] |   Throughput@Size |   tenant_id |
|:----------------|:----------------|-----------------:|---------:|----------------:|------------:|-----:|-----------------:|--------------------:|-----------:|----------------:|--------------------:|------------------:|------------:|
| mariadbcs-1-1-1 | mariadbcs-1-1-1 |                1 |        1 |               1 |           1 | 1.00 |               43 |                  43 |       1171 |            6.61 |              545.78 |            132.19 |          -1 |

#### Query Completion per Phase

| phase           |   pods | Q1 (ClickBench Q0)   | Q2 (ClickBench Q1)   | Q3 (ClickBench Q2)   | Q4 (ClickBench Q3)   | Q5 (ClickBench Q4)   | Q6 (ClickBench Q5)   | Q7 (ClickBench Q6)   | Q8 (ClickBench Q7)   | Q9 (ClickBench Q8)   | Q10 (ClickBench Q9)   | Q11 (ClickBench Q10)   | Q12 (ClickBench Q11)   | Q13 (ClickBench Q12)   | Q14 (ClickBench Q13)   | Q15 (ClickBench Q14)   | Q16 (ClickBench Q15)   | Q17 (ClickBench Q16)   | Q18 (ClickBench Q17)   | Q19 (ClickBench Q18)   | Q20 (ClickBench Q19)   | Q21 (ClickBench Q20)   | Q22 (ClickBench Q21)   | Q23 (ClickBench Q22)   | Q24 (ClickBench Q23)   | Q25 (ClickBench Q24)   | Q26 (ClickBench Q25)   | Q27 (ClickBench Q26)   | Q28 (ClickBench Q27)   | Q29 (ClickBench Q28)   | Q30 (ClickBench Q29)   | Q31 (ClickBench Q30)   | Q32 (ClickBench Q31)   | Q33 (ClickBench Q32)   | Q34 (ClickBench Q33)   | Q35 (ClickBench Q34)   | Q36 (ClickBench Q35)   | Q37 (ClickBench Q36)   | Q38 (ClickBench Q37)   | Q39 (ClickBench Q38)   | Q40 (ClickBench Q39)   | Q41 (ClickBench Q40)   | Q42 (ClickBench Q41)   | Q43 (ClickBench Q42)   | complete   |
|:----------------|-------:|:---------------------|:---------------------|:---------------------|:---------------------|:---------------------|:---------------------|:---------------------|:---------------------|:---------------------|:----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------|
| mariadbcs-1-1-1 |      1 | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                   | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | yes        |

Pods that completed each query, out of the pods the phase ran (`completed/pods`). Counted per phase, so a failure in one phase does not change another phase's row. `complete` = every pod completed every active query.

### ClickBench Runs [s]

| connection          |   queries run 1 |   run 1 sum [s] |   run 1 geo [s] |
|:--------------------|----------------:|----------------:|----------------:|
| mariadbcs-1-1-1-1-1 |              43 |        1167.964 |           6.596 |

Run 1 = first run of each query; the queries ran fewer than three times (-xqr), so there is no hot run. No caches are dropped before run 1. Sum and geometric mean over the queries with a value; `queries` counts them.

### ClickBench Runs per Query [s]

| Queries              |   mariadbcs-1-1-1-1-1 run 1 |
|:---------------------|----------------------------:|
| Q1 (ClickBench Q0)   |                       0.996 |
| Q2 (ClickBench Q1)   |                       0.437 |
| Q3 (ClickBench Q2)   |                       0.997 |
| Q4 (ClickBench Q3)   |                       0.880 |
| Q5 (ClickBench Q4)   |                       2.728 |
| Q6 (ClickBench Q5)   |                       3.097 |
| Q7 (ClickBench Q6)   |                       0.708 |
| Q8 (ClickBench Q7)   |                       0.326 |
| Q9 (ClickBench Q8)   |                       6.896 |
| Q10 (ClickBench Q9)  |                      13.598 |
| Q11 (ClickBench Q10) |                      11.603 |
| Q12 (ClickBench Q11) |                      10.013 |
| Q13 (ClickBench Q12) |                      73.487 |
| Q14 (ClickBench Q13) |                      65.637 |
| Q15 (ClickBench Q14) |                      59.581 |
| Q16 (ClickBench Q15) |                       3.193 |
| Q17 (ClickBench Q16) |                       8.371 |
| Q18 (ClickBench Q17) |                       4.249 |
| Q19 (ClickBench Q18) |                      20.340 |
| Q20 (ClickBench Q19) |                       0.062 |
| Q21 (ClickBench Q20) |                      17.654 |
| Q22 (ClickBench Q21) |                      56.788 |
| Q23 (ClickBench Q22) |                      46.689 |
| Q24 (ClickBench Q23) |                     146.733 |
| Q25 (ClickBench Q24) |                      65.101 |
| Q26 (ClickBench Q25) |                      64.625 |
| Q27 (ClickBench Q26) |                      60.635 |
| Q28 (ClickBench Q27) |                      22.094 |
| Q29 (ClickBench Q28) |                     148.826 |
| Q30 (ClickBench Q29) |                      58.414 |
| Q31 (ClickBench Q30) |                      64.440 |
| Q32 (ClickBench Q31) |                      65.780 |
| Q33 (ClickBench Q32) |                      26.293 |
| Q34 (ClickBench Q33) |                      13.005 |
| Q35 (ClickBench Q34) |                      12.033 |
| Q36 (ClickBench Q35) |                       4.264 |
| Q37 (ClickBench Q36) |                       0.886 |
| Q38 (ClickBench Q37) |                       4.612 |
| Q39 (ClickBench Q38) |                       0.278 |
| Q40 (ClickBench Q39) |                       0.753 |
| Q41 (ClickBench Q40) |                       0.288 |
| Q42 (ClickBench Q41) |                       0.273 |
| Q43 (ClickBench Q42) |                       0.301 |

### Latency of Timer Execution [ms]
| Queries              |   mariadbcs-1-1-1-1-1 |
|:---------------------|----------------------:|
| Q1 (ClickBench Q0)   |                995.78 |
| Q2 (ClickBench Q1)   |                437.36 |
| Q3 (ClickBench Q2)   |                996.56 |
| Q4 (ClickBench Q3)   |                879.52 |
| Q5 (ClickBench Q4)   |               2728.09 |
| Q6 (ClickBench Q5)   |               3096.95 |
| Q7 (ClickBench Q6)   |                708.00 |
| Q8 (ClickBench Q7)   |                326.26 |
| Q9 (ClickBench Q8)   |               6895.84 |
| Q10 (ClickBench Q9)  |              13598.08 |
| Q11 (ClickBench Q10) |              11602.58 |
| Q12 (ClickBench Q11) |              10012.68 |
| Q13 (ClickBench Q12) |              73487.46 |
| Q14 (ClickBench Q13) |              65637.20 |
| Q15 (ClickBench Q14) |              59581.44 |
| Q16 (ClickBench Q15) |               3192.94 |
| Q17 (ClickBench Q16) |               8371.33 |
| Q18 (ClickBench Q17) |               4249.13 |
| Q19 (ClickBench Q18) |              20339.91 |
| Q20 (ClickBench Q19) |                 62.22 |
| Q21 (ClickBench Q20) |              17654.40 |
| Q22 (ClickBench Q21) |              56787.60 |
| Q23 (ClickBench Q22) |              46688.91 |
| Q24 (ClickBench Q23) |             146733.24 |
| Q25 (ClickBench Q24) |              65101.48 |
| Q26 (ClickBench Q25) |              64625.48 |
| Q27 (ClickBench Q26) |              60634.58 |
| Q28 (ClickBench Q27) |              22094.23 |
| Q29 (ClickBench Q28) |             148825.65 |
| Q30 (ClickBench Q29) |              58413.98 |
| Q31 (ClickBench Q30) |              64439.69 |
| Q32 (ClickBench Q31) |              65779.96 |
| Q33 (ClickBench Q32) |              26293.24 |
| Q34 (ClickBench Q33) |              13004.71 |
| Q35 (ClickBench Q34) |              12033.35 |
| Q36 (ClickBench Q35) |               4264.45 |
| Q37 (ClickBench Q36) |                885.81 |
| Q38 (ClickBench Q37) |               4611.56 |
| Q39 (ClickBench Q38) |                277.90 |
| Q40 (ClickBench Q39) |                752.93 |
| Q41 (ClickBench Q40) |                288.47 |
| Q42 (ClickBench Q41) |                272.66 |
| Q43 (ClickBench Q42) |                300.59 |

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
