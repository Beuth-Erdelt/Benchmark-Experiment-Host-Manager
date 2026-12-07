## Show Summary

### Workload
ClickBench Queries (hits (all rows))
* Type: clickbench
* Duration: 728s 
* Code: 1796587954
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
  * Experiment is limited to DBMS ['StarRocks'].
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
* starrocks-1-1-1-1-1 uses docker image starrocks/allin1-ubuntu:4.1.8
  * RAM:2164173156352
  * CPU:INTEL(R) XEON(R) PLATINUM 8570
  * Cores:224
  * host:6.8.0-147-generic
  * node:cl-worker36
  * disk:975898
  * datadisk:45168
  * cpu_list:0-223
  * requests_cpu:16
  * requests_memory:32Gi
  * limits_cpu:16
  * limits_memory:32Gi
  * resources_total: 16.0 CPU, 32.0 GiB RAM requested in 1 pods
    * sut: 1 x, 16.0 CPU, 32.0 GiB RAM
  * load_durability: relaxed
  * eval_parameters
    * code:1796587954

### Ingestion
* StarRocks-1: 4 of 4 units ok

### SUT Container Restarts
* bexhoma-sut-starrocks-1-1796587954-677fcf4cdf-4pffh: 0

### Workflow

#### Actual

* DBMS StarRocks-1 - Experiment 1 Client 1: clickbench (1 pods)

#### Planned

* DBMS StarRocks-1 - Experiment 1 Client 1: clickbench (1 pods)

### Loading

#### Per Run

| DBMS          |   experiment_run |   SF |   time_load |   time_preload |   time_generate |   time_ingest |   time_postload |   loading_pods |   threads | tenant_id   | type_tenants   |   num_tenants | vol_tenants   |   Throughput [SF/h] | loading_inherited   |
|:--------------|-----------------:|-----:|------------:|---------------:|----------------:|--------------:|----------------:|---------------:|----------:|:------------|:---------------|--------------:|:--------------|--------------------:|:--------------------|
| StarRocks-1-1 |                1 |    1 |      397.00 |           2.00 |            3.00 |        220.00 |            2.00 |              4 |         0 |             | None           |             0 | False         |                9.07 | False               |

### Benchmarking

#### Per Connection

| connection          | phase           | job               |   experiment_run |   client |   benchmark_run |   child |   SF |   num_of_queries |   num_of_executions |   time [s] |   Geo Times [s] |   Power@Size [~Q/h] |   Throughput@Size |   tenant_id |
|:--------------------|:----------------|:------------------|-----------------:|---------:|----------------:|--------:|-----:|-----------------:|--------------------:|-----------:|----------------:|--------------------:|------------------:|------------:|
| starrocks-1-1-1-1-1 | starrocks-1-1-1 | starrocks-1-1-1-1 |                1 |        1 |               1 |       1 | 1.00 |               43 |                  43 |         33 |            0.21 |            17632.25 |           4690.91 |          -1 |

#### Per Phase

| DBMS            | phase           |   experiment_run |   client |   benchmark_run |   pod_count |   SF |   num_of_queries |   num_of_executions |   time [s] |   Geo Times [s] |   Power@Size [~Q/h] |   Throughput@Size |   tenant_id |
|:----------------|:----------------|-----------------:|---------:|----------------:|------------:|-----:|-----------------:|--------------------:|-----------:|----------------:|--------------------:|------------------:|------------:|
| starrocks-1-1-1 | starrocks-1-1-1 |                1 |        1 |               1 |           1 | 1.00 |               43 |                  43 |         33 |            0.21 |            17632.25 |           4690.91 |          -1 |

#### Query Completion per Phase

| phase           |   pods | Q1 (ClickBench Q0)   | Q2 (ClickBench Q1)   | Q3 (ClickBench Q2)   | Q4 (ClickBench Q3)   | Q5 (ClickBench Q4)   | Q6 (ClickBench Q5)   | Q7 (ClickBench Q6)   | Q8 (ClickBench Q7)   | Q9 (ClickBench Q8)   | Q10 (ClickBench Q9)   | Q11 (ClickBench Q10)   | Q12 (ClickBench Q11)   | Q13 (ClickBench Q12)   | Q14 (ClickBench Q13)   | Q15 (ClickBench Q14)   | Q16 (ClickBench Q15)   | Q17 (ClickBench Q16)   | Q18 (ClickBench Q17)   | Q19 (ClickBench Q18)   | Q20 (ClickBench Q19)   | Q21 (ClickBench Q20)   | Q22 (ClickBench Q21)   | Q23 (ClickBench Q22)   | Q24 (ClickBench Q23)   | Q25 (ClickBench Q24)   | Q26 (ClickBench Q25)   | Q27 (ClickBench Q26)   | Q28 (ClickBench Q27)   | Q29 (ClickBench Q28)   | Q30 (ClickBench Q29)   | Q31 (ClickBench Q30)   | Q32 (ClickBench Q31)   | Q33 (ClickBench Q32)   | Q34 (ClickBench Q33)   | Q35 (ClickBench Q34)   | Q36 (ClickBench Q35)   | Q37 (ClickBench Q36)   | Q38 (ClickBench Q37)   | Q39 (ClickBench Q38)   | Q40 (ClickBench Q39)   | Q41 (ClickBench Q40)   | Q42 (ClickBench Q41)   | Q43 (ClickBench Q42)   | complete   |
|:----------------|-------:|:---------------------|:---------------------|:---------------------|:---------------------|:---------------------|:---------------------|:---------------------|:---------------------|:---------------------|:----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------|
| starrocks-1-1-1 |      1 | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                   | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | yes        |

Pods that completed each query, out of the pods the phase ran (`completed/pods`). Counted per phase, so a failure in one phase does not change another phase's row. `complete` = every pod completed every active query.

### ClickBench Runs [s]

| connection          |   queries run 1 |   run 1 sum [s] |   run 1 geo [s] |
|:--------------------|----------------:|----------------:|----------------:|
| starrocks-1-1-1-1-1 |              43 |          25.412 |           0.204 |

Run 1 = first run of each query; the queries ran fewer than three times (-xqr), so there is no hot run. No caches are dropped before run 1. Sum and geometric mean over the queries with a value; `queries` counts them.

### ClickBench Runs per Query [s]

| Queries              |   starrocks-1-1-1-1-1 run 1 |
|:---------------------|----------------------------:|
| Q1 (ClickBench Q0)   |                       0.059 |
| Q2 (ClickBench Q1)   |                       0.048 |
| Q3 (ClickBench Q2)   |                       0.060 |
| Q4 (ClickBench Q3)   |                       0.149 |
| Q5 (ClickBench Q4)   |                       0.267 |
| Q6 (ClickBench Q5)   |                       0.640 |
| Q7 (ClickBench Q6)   |                       0.029 |
| Q8 (ClickBench Q7)   |                       0.041 |
| Q9 (ClickBench Q8)   |                       0.291 |
| Q10 (ClickBench Q9)  |                       0.517 |
| Q11 (ClickBench Q10) |                       0.185 |
| Q12 (ClickBench Q11) |                       0.147 |
| Q13 (ClickBench Q12) |                       0.449 |
| Q14 (ClickBench Q13) |                       0.473 |
| Q15 (ClickBench Q14) |                       0.500 |
| Q16 (ClickBench Q15) |                       0.277 |
| Q17 (ClickBench Q16) |                       0.920 |
| Q18 (ClickBench Q17) |                       0.049 |
| Q19 (ClickBench Q18) |                       1.556 |
| Q20 (ClickBench Q19) |                       0.011 |
| Q21 (ClickBench Q20) |                       0.654 |
| Q22 (ClickBench Q21) |                       0.581 |
| Q23 (ClickBench Q22) |                       1.475 |
| Q24 (ClickBench Q23) |                       1.114 |
| Q25 (ClickBench Q24) |                       0.038 |
| Q26 (ClickBench Q25) |                       0.099 |
| Q27 (ClickBench Q26) |                       0.028 |
| Q28 (ClickBench Q27) |                       0.695 |
| Q29 (ClickBench Q28) |                       4.714 |
| Q30 (ClickBench Q29) |                       0.073 |
| Q31 (ClickBench Q30) |                       0.246 |
| Q32 (ClickBench Q31) |                       0.373 |
| Q33 (ClickBench Q32) |                       2.299 |
| Q34 (ClickBench Q33) |                       2.965 |
| Q35 (ClickBench Q34) |                       2.668 |
| Q36 (ClickBench Q35) |                       0.387 |
| Q37 (ClickBench Q36) |                       0.049 |
| Q38 (ClickBench Q37) |                       0.041 |
| Q39 (ClickBench Q38) |                       0.035 |
| Q40 (ClickBench Q39) |                       0.074 |
| Q41 (ClickBench Q40) |                       0.066 |
| Q42 (ClickBench Q41) |                       0.039 |
| Q43 (ClickBench Q42) |                       0.032 |

### Latency of Timer Execution [ms]
| Queries              |   starrocks-1-1-1-1-1 |
|:---------------------|----------------------:|
| Q1 (ClickBench Q0)   |                 59.03 |
| Q2 (ClickBench Q1)   |                 48.19 |
| Q3 (ClickBench Q2)   |                 59.74 |
| Q4 (ClickBench Q3)   |                148.71 |
| Q5 (ClickBench Q4)   |                266.77 |
| Q6 (ClickBench Q5)   |                639.63 |
| Q7 (ClickBench Q6)   |                 29.41 |
| Q8 (ClickBench Q7)   |                 41.22 |
| Q9 (ClickBench Q8)   |                291.10 |
| Q10 (ClickBench Q9)  |                516.53 |
| Q11 (ClickBench Q10) |                184.83 |
| Q12 (ClickBench Q11) |                146.55 |
| Q13 (ClickBench Q12) |                448.70 |
| Q14 (ClickBench Q13) |                472.57 |
| Q15 (ClickBench Q14) |                500.22 |
| Q16 (ClickBench Q15) |                277.34 |
| Q17 (ClickBench Q16) |                920.40 |
| Q18 (ClickBench Q17) |                 49.02 |
| Q19 (ClickBench Q18) |               1556.20 |
| Q20 (ClickBench Q19) |                 11.11 |
| Q21 (ClickBench Q20) |                653.68 |
| Q22 (ClickBench Q21) |                580.87 |
| Q23 (ClickBench Q22) |               1474.74 |
| Q24 (ClickBench Q23) |               1114.09 |
| Q25 (ClickBench Q24) |                 37.64 |
| Q26 (ClickBench Q25) |                 98.69 |
| Q27 (ClickBench Q26) |                 28.40 |
| Q28 (ClickBench Q27) |                695.25 |
| Q29 (ClickBench Q28) |               4713.98 |
| Q30 (ClickBench Q29) |                 73.20 |
| Q31 (ClickBench Q30) |                245.88 |
| Q32 (ClickBench Q31) |                373.46 |
| Q33 (ClickBench Q32) |               2298.60 |
| Q34 (ClickBench Q33) |               2965.00 |
| Q35 (ClickBench Q34) |               2668.12 |
| Q36 (ClickBench Q35) |                386.74 |
| Q37 (ClickBench Q36) |                 49.46 |
| Q38 (ClickBench Q37) |                 40.94 |
| Q39 (ClickBench Q38) |                 34.80 |
| Q40 (ClickBench Q39) |                 73.89 |
| Q41 (ClickBench Q40) |                 65.85 |
| Q42 (ClickBench Q41) |                 38.89 |
| Q43 (ClickBench Q42) |                 32.17 |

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
