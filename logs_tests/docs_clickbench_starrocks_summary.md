## Show Summary

### Workload
ClickBench Queries (hits (all rows))
* Type: clickbench
* Duration: 711s 
* Code: 1796380487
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
  * disk:913771
  * datadisk:43131
  * cpu_list:0-223
  * requests_cpu:16
  * requests_memory:32Gi
  * limits_cpu:16
  * limits_memory:32Gi
  * resources_total: 16.0 CPU, 32.0 GiB RAM requested in 1 pods
    * sut: 1 x, 16.0 CPU, 32.0 GiB RAM
  * load_durability: relaxed
  * eval_parameters
    * code:1796380487

### Ingestion
* StarRocks-1: 4 of 4 units ok

### SUT Container Restarts
* bexhoma-sut-starrocks-1-1796380487-7d84f6c6b5-fgm4h: 0

### Workflow

#### Actual

* DBMS StarRocks-1 - Experiment 1 Client 1: clickbench (1 pods)

#### Planned

* DBMS StarRocks-1 - Experiment 1 Client 1: clickbench (1 pods)

### Loading

#### Per Run

| DBMS          |   experiment_run |   SF |   time_load |   time_preload |   time_generate |   time_ingest |   time_postload |   loading_pods |   threads | tenant_id   | type_tenants   |   num_tenants | vol_tenants   |   Throughput [SF/h] | loading_inherited   |
|:--------------|-----------------:|-----:|------------:|---------------:|----------------:|--------------:|----------------:|---------------:|----------:|:------------|:---------------|--------------:|:--------------|--------------------:|:--------------------|
| StarRocks-1-1 |                1 |    1 |      401.00 |           3.00 |            6.00 |        211.00 |            3.00 |              4 |         0 |             | None           |             0 | False         |                8.98 | False               |

### Benchmarking

#### Per Connection

| connection          | phase           | job               |   experiment_run |   client |   benchmark_run |   child |   SF |   num_of_queries |   num_of_executions |   time [s] |   Geo Times [s] |   Power@Size [~Q/h] |   Throughput@Size |   tenant_id |
|:--------------------|:----------------|:------------------|-----------------:|---------:|----------------:|--------:|-----:|-----------------:|--------------------:|-----------:|----------------:|--------------------:|------------------:|------------:|
| starrocks-1-1-1-1-1 | starrocks-1-1-1 | starrocks-1-1-1-1 |                1 |        1 |               1 |       1 | 1.00 |               43 |                  43 |         31 |            0.21 |            17242.82 |           4993.55 |          -1 |

#### Per Phase

| DBMS            | phase           |   experiment_run |   client |   benchmark_run |   pod_count |   SF |   num_of_queries |   num_of_executions |   time [s] |   Geo Times [s] |   Power@Size [~Q/h] |   Throughput@Size |   tenant_id |
|:----------------|:----------------|-----------------:|---------:|----------------:|------------:|-----:|-----------------:|--------------------:|-----------:|----------------:|--------------------:|------------------:|------------:|
| starrocks-1-1-1 | starrocks-1-1-1 |                1 |        1 |               1 |           1 | 1.00 |               43 |                  43 |         31 |            0.21 |            17242.82 |           4993.55 |          -1 |

#### Query Completion per Phase

| phase           |   pods | Q1 (ClickBench Q0)   | Q2 (ClickBench Q1)   | Q3 (ClickBench Q2)   | Q4 (ClickBench Q3)   | Q5 (ClickBench Q4)   | Q6 (ClickBench Q5)   | Q7 (ClickBench Q6)   | Q8 (ClickBench Q7)   | Q9 (ClickBench Q8)   | Q10 (ClickBench Q9)   | Q11 (ClickBench Q10)   | Q12 (ClickBench Q11)   | Q13 (ClickBench Q12)   | Q14 (ClickBench Q13)   | Q15 (ClickBench Q14)   | Q16 (ClickBench Q15)   | Q17 (ClickBench Q16)   | Q18 (ClickBench Q17)   | Q19 (ClickBench Q18)   | Q20 (ClickBench Q19)   | Q21 (ClickBench Q20)   | Q22 (ClickBench Q21)   | Q23 (ClickBench Q22)   | Q24 (ClickBench Q23)   | Q25 (ClickBench Q24)   | Q26 (ClickBench Q25)   | Q27 (ClickBench Q26)   | Q28 (ClickBench Q27)   | Q29 (ClickBench Q28)   | Q30 (ClickBench Q29)   | Q31 (ClickBench Q30)   | Q32 (ClickBench Q31)   | Q33 (ClickBench Q32)   | Q34 (ClickBench Q33)   | Q35 (ClickBench Q34)   | Q36 (ClickBench Q35)   | Q37 (ClickBench Q36)   | Q38 (ClickBench Q37)   | Q39 (ClickBench Q38)   | Q40 (ClickBench Q39)   | Q41 (ClickBench Q40)   | Q42 (ClickBench Q41)   | Q43 (ClickBench Q42)   | complete   |
|:----------------|-------:|:---------------------|:---------------------|:---------------------|:---------------------|:---------------------|:---------------------|:---------------------|:---------------------|:---------------------|:----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------|
| starrocks-1-1-1 |      1 | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                   | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | yes        |

Pods that completed each query, out of the pods the phase ran (`completed/pods`). Counted per phase, so a failure in one phase does not change another phase's row. `complete` = every pod completed every active query.

### ClickBench Runs [s]

| connection          |   queries run 1 |   run 1 sum [s] |   run 1 geo [s] |
|:--------------------|----------------:|----------------:|----------------:|
| starrocks-1-1-1-1-1 |              43 |          25.412 |           0.209 |

Run 1 = first run of each query; the queries ran fewer than three times (-xqr), so there is no hot run. No caches are dropped before run 1. Sum and geometric mean over the queries with a value; `queries` counts them.

### ClickBench Runs per Query [s]

| Queries              |   starrocks-1-1-1-1-1 run 1 |
|:---------------------|----------------------------:|
| Q1 (ClickBench Q0)   |                       0.056 |
| Q2 (ClickBench Q1)   |                       0.049 |
| Q3 (ClickBench Q2)   |                       0.064 |
| Q4 (ClickBench Q3)   |                       0.150 |
| Q5 (ClickBench Q4)   |                       0.244 |
| Q6 (ClickBench Q5)   |                       0.630 |
| Q7 (ClickBench Q6)   |                       0.043 |
| Q8 (ClickBench Q7)   |                       0.062 |
| Q9 (ClickBench Q8)   |                       0.260 |
| Q10 (ClickBench Q9)  |                       0.387 |
| Q11 (ClickBench Q10) |                       0.155 |
| Q12 (ClickBench Q11) |                       0.144 |
| Q13 (ClickBench Q12) |                       0.322 |
| Q14 (ClickBench Q13) |                       0.425 |
| Q15 (ClickBench Q14) |                       0.445 |
| Q16 (ClickBench Q15) |                       0.389 |
| Q17 (ClickBench Q16) |                       0.795 |
| Q18 (ClickBench Q17) |                       0.049 |
| Q19 (ClickBench Q18) |                       1.408 |
| Q20 (ClickBench Q19) |                       0.016 |
| Q21 (ClickBench Q20) |                       0.611 |
| Q22 (ClickBench Q21) |                       0.537 |
| Q23 (ClickBench Q22) |                       1.279 |
| Q24 (ClickBench Q23) |                       1.017 |
| Q25 (ClickBench Q24) |                       0.042 |
| Q26 (ClickBench Q25) |                       0.116 |
| Q27 (ClickBench Q26) |                       0.030 |
| Q28 (ClickBench Q27) |                       0.779 |
| Q29 (ClickBench Q28) |                       5.063 |
| Q30 (ClickBench Q29) |                       0.072 |
| Q31 (ClickBench Q30) |                       0.366 |
| Q32 (ClickBench Q31) |                       0.377 |
| Q33 (ClickBench Q32) |                       2.215 |
| Q34 (ClickBench Q33) |                       3.149 |
| Q35 (ClickBench Q34) |                       2.894 |
| Q36 (ClickBench Q35) |                       0.430 |
| Q37 (ClickBench Q36) |                       0.051 |
| Q38 (ClickBench Q37) |                       0.046 |
| Q39 (ClickBench Q38) |                       0.035 |
| Q40 (ClickBench Q39) |                       0.078 |
| Q41 (ClickBench Q40) |                       0.046 |
| Q42 (ClickBench Q41) |                       0.037 |
| Q43 (ClickBench Q42) |                       0.045 |

### Latency of Timer Execution [ms]
| Queries              |   starrocks-1-1-1-1-1 |
|:---------------------|----------------------:|
| Q1 (ClickBench Q0)   |                 56.36 |
| Q2 (ClickBench Q1)   |                 49.07 |
| Q3 (ClickBench Q2)   |                 64.39 |
| Q4 (ClickBench Q3)   |                149.86 |
| Q5 (ClickBench Q4)   |                243.82 |
| Q6 (ClickBench Q5)   |                629.59 |
| Q7 (ClickBench Q6)   |                 43.46 |
| Q8 (ClickBench Q7)   |                 62.12 |
| Q9 (ClickBench Q8)   |                259.86 |
| Q10 (ClickBench Q9)  |                387.12 |
| Q11 (ClickBench Q10) |                155.18 |
| Q12 (ClickBench Q11) |                144.16 |
| Q13 (ClickBench Q12) |                322.44 |
| Q14 (ClickBench Q13) |                425.38 |
| Q15 (ClickBench Q14) |                444.96 |
| Q16 (ClickBench Q15) |                389.19 |
| Q17 (ClickBench Q16) |                795.43 |
| Q18 (ClickBench Q17) |                 48.69 |
| Q19 (ClickBench Q18) |               1407.94 |
| Q20 (ClickBench Q19) |                 16.23 |
| Q21 (ClickBench Q20) |                611.16 |
| Q22 (ClickBench Q21) |                537.48 |
| Q23 (ClickBench Q22) |               1278.52 |
| Q24 (ClickBench Q23) |               1017.23 |
| Q25 (ClickBench Q24) |                 42.34 |
| Q26 (ClickBench Q25) |                115.97 |
| Q27 (ClickBench Q26) |                 30.14 |
| Q28 (ClickBench Q27) |                778.71 |
| Q29 (ClickBench Q28) |               5063.19 |
| Q30 (ClickBench Q29) |                 71.53 |
| Q31 (ClickBench Q30) |                365.93 |
| Q32 (ClickBench Q31) |                377.46 |
| Q33 (ClickBench Q32) |               2214.89 |
| Q34 (ClickBench Q33) |               3149.45 |
| Q35 (ClickBench Q34) |               2894.02 |
| Q36 (ClickBench Q35) |                430.22 |
| Q37 (ClickBench Q36) |                 51.08 |
| Q38 (ClickBench Q37) |                 45.73 |
| Q39 (ClickBench Q38) |                 35.29 |
| Q40 (ClickBench Q39) |                 77.80 |
| Q41 (ClickBench Q40) |                 46.46 |
| Q42 (ClickBench Q41) |                 36.97 |
| Q43 (ClickBench Q42) |                 45.27 |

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
