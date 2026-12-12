## Show Summary

### Workload
ClickBench Queries (hits (all rows))
* Type: clickbench
* Duration: 3246s 
* Code: 1796919298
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
  * disk:1201274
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
    * code:1796919298

### Ingestion
* MariaDBCS-1: 1 of 1 units ok

### SUT Container Restarts
* bexhoma-sut-mariadbcs-1-1796919298-795ff67dcb-tgvb7: 0

### Workflow

#### Actual

* DBMS MariaDBCS-1 - Experiment 1 Client 1: clickbench (1 pods)

#### Planned

* DBMS MariaDBCS-1 - Experiment 1 Client 1: clickbench (1 pods)

### Loading

#### Per Run

| DBMS          |   experiment_run |   SF |   time_load |   time_preload |   time_generate |   time_ingest |   time_postload |   loading_pods |   threads | tenant_id   | type_tenants   |   num_tenants | vol_tenants   |   Throughput [SF/h] | loading_inherited   |
|:--------------|-----------------:|-----:|------------:|---------------:|----------------:|--------------:|----------------:|---------------:|----------:|:------------|:---------------|--------------:|:--------------|--------------------:|:--------------------|
| MariaDBCS-1-1 |                1 |    1 |     1783.00 |           2.00 |            0.00 |       1775.00 |            3.00 |              1 |         0 |             | None           |             0 | False         |                2.02 | False               |

### Benchmarking

#### Per Connection

| connection          | phase           | job               |   experiment_run |   client |   benchmark_run |   child |   SF |   num_of_queries |   num_of_executions |   time [s] |   Geo Times [s] |   Power@Size [~Q/h] |   Throughput@Size |   tenant_id |
|:--------------------|:----------------|:------------------|-----------------:|---------:|----------------:|--------:|-----:|-----------------:|--------------------:|-----------:|----------------:|--------------------:|------------------:|------------:|
| mariadbcs-1-1-1-1-1 | mariadbcs-1-1-1 | mariadbcs-1-1-1-1 |                1 |        1 |               1 |       1 | 1.00 |               43 |                  43 |       1265 |            7.16 |              503.86 |            122.37 |          -1 |

#### Per Phase

| DBMS            | phase           |   experiment_run |   client |   benchmark_run |   pod_count |   SF |   num_of_queries |   num_of_executions |   time [s] |   Geo Times [s] |   Power@Size [~Q/h] |   Throughput@Size |   tenant_id |
|:----------------|:----------------|-----------------:|---------:|----------------:|------------:|-----:|-----------------:|--------------------:|-----------:|----------------:|--------------------:|------------------:|------------:|
| mariadbcs-1-1-1 | mariadbcs-1-1-1 |                1 |        1 |               1 |           1 | 1.00 |               43 |                  43 |       1265 |            7.16 |              503.86 |            122.37 |          -1 |

#### Query Completion per Phase

| phase           |   pods | Q1 (ClickBench Q0)   | Q2 (ClickBench Q1)   | Q3 (ClickBench Q2)   | Q4 (ClickBench Q3)   | Q5 (ClickBench Q4)   | Q6 (ClickBench Q5)   | Q7 (ClickBench Q6)   | Q8 (ClickBench Q7)   | Q9 (ClickBench Q8)   | Q10 (ClickBench Q9)   | Q11 (ClickBench Q10)   | Q12 (ClickBench Q11)   | Q13 (ClickBench Q12)   | Q14 (ClickBench Q13)   | Q15 (ClickBench Q14)   | Q16 (ClickBench Q15)   | Q17 (ClickBench Q16)   | Q18 (ClickBench Q17)   | Q19 (ClickBench Q18)   | Q20 (ClickBench Q19)   | Q21 (ClickBench Q20)   | Q22 (ClickBench Q21)   | Q23 (ClickBench Q22)   | Q24 (ClickBench Q23)   | Q25 (ClickBench Q24)   | Q26 (ClickBench Q25)   | Q27 (ClickBench Q26)   | Q28 (ClickBench Q27)   | Q29 (ClickBench Q28)   | Q30 (ClickBench Q29)   | Q31 (ClickBench Q30)   | Q32 (ClickBench Q31)   | Q33 (ClickBench Q32)   | Q34 (ClickBench Q33)   | Q35 (ClickBench Q34)   | Q36 (ClickBench Q35)   | Q37 (ClickBench Q36)   | Q38 (ClickBench Q37)   | Q39 (ClickBench Q38)   | Q40 (ClickBench Q39)   | Q41 (ClickBench Q40)   | Q42 (ClickBench Q41)   | Q43 (ClickBench Q42)   | complete   |
|:----------------|-------:|:---------------------|:---------------------|:---------------------|:---------------------|:---------------------|:---------------------|:---------------------|:---------------------|:---------------------|:----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------|
| mariadbcs-1-1-1 |      1 | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                   | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | yes        |

Pods that completed each query, out of the pods the phase ran (`completed/pods`). Counted per phase, so a failure in one phase does not change another phase's row. `complete` = every pod completed every active query.

### ClickBench Runs [s]

| connection          |   queries run 1 |   run 1 sum [s] |   run 1 geo [s] |
|:--------------------|----------------:|----------------:|----------------:|
| mariadbcs-1-1-1-1-1 |              43 |        1262.487 |           7.145 |

Run 1 = first run of each query; the queries ran fewer than three times (-xqr), so there is no hot run. No caches are dropped before run 1. Sum and geometric mean over the queries with a value; `queries` counts them.

### ClickBench Runs per Query [s]

| Queries              |   mariadbcs-1-1-1-1-1 run 1 |
|:---------------------|----------------------------:|
| Q1 (ClickBench Q0)   |                       0.744 |
| Q2 (ClickBench Q1)   |                       0.257 |
| Q3 (ClickBench Q2)   |                       0.999 |
| Q4 (ClickBench Q3)   |                       0.807 |
| Q5 (ClickBench Q4)   |                       1.842 |
| Q6 (ClickBench Q5)   |                       3.665 |
| Q7 (ClickBench Q6)   |                       0.720 |
| Q8 (ClickBench Q7)   |                       0.382 |
| Q9 (ClickBench Q8)   |                       5.974 |
| Q10 (ClickBench Q9)  |                      18.990 |
| Q11 (ClickBench Q10) |                       7.314 |
| Q12 (ClickBench Q11) |                      10.494 |
| Q13 (ClickBench Q12) |                      62.306 |
| Q14 (ClickBench Q13) |                      75.704 |
| Q15 (ClickBench Q14) |                      78.792 |
| Q16 (ClickBench Q15) |                       3.681 |
| Q17 (ClickBench Q16) |                       7.811 |
| Q18 (ClickBench Q17) |                       5.068 |
| Q19 (ClickBench Q18) |                      19.456 |
| Q20 (ClickBench Q19) |                       0.292 |
| Q21 (ClickBench Q20) |                      23.418 |
| Q22 (ClickBench Q21) |                      41.763 |
| Q23 (ClickBench Q22) |                      52.646 |
| Q24 (ClickBench Q23) |                     160.845 |
| Q25 (ClickBench Q24) |                      67.078 |
| Q26 (ClickBench Q25) |                      74.109 |
| Q27 (ClickBench Q26) |                      70.391 |
| Q28 (ClickBench Q27) |                      23.935 |
| Q29 (ClickBench Q28) |                     157.899 |
| Q30 (ClickBench Q29) |                      59.205 |
| Q31 (ClickBench Q30) |                      75.635 |
| Q32 (ClickBench Q31) |                      81.190 |
| Q33 (ClickBench Q32) |                      30.136 |
| Q34 (ClickBench Q33) |                      12.595 |
| Q35 (ClickBench Q34) |                      11.940 |
| Q36 (ClickBench Q35) |                       4.447 |
| Q37 (ClickBench Q36) |                       1.513 |
| Q38 (ClickBench Q37) |                       6.263 |
| Q39 (ClickBench Q38) |                       0.285 |
| Q40 (ClickBench Q39) |                       0.901 |
| Q41 (ClickBench Q40) |                       0.293 |
| Q42 (ClickBench Q41) |                       0.293 |
| Q43 (ClickBench Q42) |                       0.410 |

### Latency of Timer Execution [ms]
| Queries              |   mariadbcs-1-1-1-1-1 |
|:---------------------|----------------------:|
| Q1 (ClickBench Q0)   |                743.88 |
| Q2 (ClickBench Q1)   |                256.61 |
| Q3 (ClickBench Q2)   |                999.36 |
| Q4 (ClickBench Q3)   |                806.91 |
| Q5 (ClickBench Q4)   |               1841.87 |
| Q6 (ClickBench Q5)   |               3664.84 |
| Q7 (ClickBench Q6)   |                719.79 |
| Q8 (ClickBench Q7)   |                382.39 |
| Q9 (ClickBench Q8)   |               5973.78 |
| Q10 (ClickBench Q9)  |              18989.86 |
| Q11 (ClickBench Q10) |               7314.16 |
| Q12 (ClickBench Q11) |              10493.70 |
| Q13 (ClickBench Q12) |              62305.66 |
| Q14 (ClickBench Q13) |              75703.79 |
| Q15 (ClickBench Q14) |              78791.91 |
| Q16 (ClickBench Q15) |               3681.26 |
| Q17 (ClickBench Q16) |               7811.19 |
| Q18 (ClickBench Q17) |               5068.08 |
| Q19 (ClickBench Q18) |              19456.40 |
| Q20 (ClickBench Q19) |                292.50 |
| Q21 (ClickBench Q20) |              23418.01 |
| Q22 (ClickBench Q21) |              41762.80 |
| Q23 (ClickBench Q22) |              52646.06 |
| Q24 (ClickBench Q23) |             160844.61 |
| Q25 (ClickBench Q24) |              67077.68 |
| Q26 (ClickBench Q25) |              74109.21 |
| Q27 (ClickBench Q26) |              70391.48 |
| Q28 (ClickBench Q27) |              23935.23 |
| Q29 (ClickBench Q28) |             157898.69 |
| Q30 (ClickBench Q29) |              59205.14 |
| Q31 (ClickBench Q30) |              75634.92 |
| Q32 (ClickBench Q31) |              81189.83 |
| Q33 (ClickBench Q32) |              30135.53 |
| Q34 (ClickBench Q33) |              12594.89 |
| Q35 (ClickBench Q34) |              11940.29 |
| Q36 (ClickBench Q35) |               4447.20 |
| Q37 (ClickBench Q36) |               1512.95 |
| Q38 (ClickBench Q37) |               6262.58 |
| Q39 (ClickBench Q38) |                284.60 |
| Q40 (ClickBench Q39) |                901.18 |
| Q41 (ClickBench Q40) |                293.10 |
| Q42 (ClickBench Q41) |                292.74 |
| Q43 (ClickBench Q42) |                410.28 |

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
