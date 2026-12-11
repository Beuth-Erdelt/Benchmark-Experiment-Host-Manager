## Show Summary

### Workload
ClickBench Queries (hits (all rows))
* Type: clickbench
* Duration: 694s 
* Code: 1796847596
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
  * disk:1214774
  * datadisk:43727
  * cpu_list:0-223
  * requests_cpu:16
  * requests_memory:32Gi
  * limits_cpu:16
  * limits_memory:32Gi
  * resources_total: 16.0 CPU, 32.0 GiB RAM requested in 1 pods
    * sut: 1 x, 16.0 CPU, 32.0 GiB RAM
  * load_durability: relaxed
  * eval_parameters
    * code:1796847596

### Ingestion
* StarRocks-1: 4 of 4 units ok

### SUT Container Restarts
* bexhoma-sut-starrocks-1-1796847596-7865f775c7-7bmlq: 0

### Workflow

#### Actual

* DBMS StarRocks-1 - Experiment 1 Client 1: clickbench (1 pods)

#### Planned

* DBMS StarRocks-1 - Experiment 1 Client 1: clickbench (1 pods)

### Loading

#### Per Run

| DBMS          |   experiment_run |   SF |   time_load |   time_preload |   time_generate |   time_ingest |   time_postload |   loading_pods |   threads | tenant_id   | type_tenants   |   num_tenants | vol_tenants   |   Throughput [SF/h] | loading_inherited   |
|:--------------|-----------------:|-----:|------------:|---------------:|----------------:|--------------:|----------------:|---------------:|----------:|:------------|:---------------|--------------:|:--------------|--------------------:|:--------------------|
| StarRocks-1-1 |                1 |    1 |      416.00 |           2.00 |           12.00 |        227.00 |            1.00 |              4 |         0 |             | None           |             0 | False         |                8.65 | False               |

### Benchmarking

#### Per Connection

| connection          | phase           | job               |   experiment_run |   client |   benchmark_run |   child |   SF |   num_of_queries |   num_of_executions |   time [s] |   Geo Times [s] |   Power@Size [~Q/h] |   Throughput@Size |   tenant_id |
|:--------------------|:----------------|:------------------|-----------------:|---------:|----------------:|--------:|-----:|-----------------:|--------------------:|-----------:|----------------:|--------------------:|------------------:|------------:|
| starrocks-1-1-1-1-1 | starrocks-1-1-1 | starrocks-1-1-1-1 |                1 |        1 |               1 |       1 | 1.00 |               43 |                  43 |         36 |            0.22 |            16517.17 |           4300.00 |          -1 |

#### Per Phase

| DBMS            | phase           |   experiment_run |   client |   benchmark_run |   pod_count |   SF |   num_of_queries |   num_of_executions |   time [s] |   Geo Times [s] |   Power@Size [~Q/h] |   Throughput@Size |   tenant_id |
|:----------------|:----------------|-----------------:|---------:|----------------:|------------:|-----:|-----------------:|--------------------:|-----------:|----------------:|--------------------:|------------------:|------------:|
| starrocks-1-1-1 | starrocks-1-1-1 |                1 |        1 |               1 |           1 | 1.00 |               43 |                  43 |         36 |            0.22 |            16517.17 |           4300.00 |          -1 |

#### Query Completion per Phase

| phase           |   pods | Q1 (ClickBench Q0)   | Q2 (ClickBench Q1)   | Q3 (ClickBench Q2)   | Q4 (ClickBench Q3)   | Q5 (ClickBench Q4)   | Q6 (ClickBench Q5)   | Q7 (ClickBench Q6)   | Q8 (ClickBench Q7)   | Q9 (ClickBench Q8)   | Q10 (ClickBench Q9)   | Q11 (ClickBench Q10)   | Q12 (ClickBench Q11)   | Q13 (ClickBench Q12)   | Q14 (ClickBench Q13)   | Q15 (ClickBench Q14)   | Q16 (ClickBench Q15)   | Q17 (ClickBench Q16)   | Q18 (ClickBench Q17)   | Q19 (ClickBench Q18)   | Q20 (ClickBench Q19)   | Q21 (ClickBench Q20)   | Q22 (ClickBench Q21)   | Q23 (ClickBench Q22)   | Q24 (ClickBench Q23)   | Q25 (ClickBench Q24)   | Q26 (ClickBench Q25)   | Q27 (ClickBench Q26)   | Q28 (ClickBench Q27)   | Q29 (ClickBench Q28)   | Q30 (ClickBench Q29)   | Q31 (ClickBench Q30)   | Q32 (ClickBench Q31)   | Q33 (ClickBench Q32)   | Q34 (ClickBench Q33)   | Q35 (ClickBench Q34)   | Q36 (ClickBench Q35)   | Q37 (ClickBench Q36)   | Q38 (ClickBench Q37)   | Q39 (ClickBench Q38)   | Q40 (ClickBench Q39)   | Q41 (ClickBench Q40)   | Q42 (ClickBench Q41)   | Q43 (ClickBench Q42)   | complete   |
|:----------------|-------:|:---------------------|:---------------------|:---------------------|:---------------------|:---------------------|:---------------------|:---------------------|:---------------------|:---------------------|:----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------|
| starrocks-1-1-1 |      1 | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                   | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | yes        |

Pods that completed each query, out of the pods the phase ran (`completed/pods`). Counted per phase, so a failure in one phase does not change another phase's row. `complete` = every pod completed every active query.

### ClickBench Runs [s]

| connection          |   queries run 1 |   run 1 sum [s] |   run 1 geo [s] |
|:--------------------|----------------:|----------------:|----------------:|
| starrocks-1-1-1-1-1 |              43 |          27.632 |           0.218 |

Run 1 = first run of each query; the queries ran fewer than three times (-xqr), so there is no hot run. No caches are dropped before run 1. Sum and geometric mean over the queries with a value; `queries` counts them.

### ClickBench Runs per Query [s]

| Queries              |   starrocks-1-1-1-1-1 run 1 |
|:---------------------|----------------------------:|
| Q1 (ClickBench Q0)   |                       0.056 |
| Q2 (ClickBench Q1)   |                       0.055 |
| Q3 (ClickBench Q2)   |                       0.066 |
| Q4 (ClickBench Q3)   |                       0.128 |
| Q5 (ClickBench Q4)   |                       0.264 |
| Q6 (ClickBench Q5)   |                       0.598 |
| Q7 (ClickBench Q6)   |                       0.034 |
| Q8 (ClickBench Q7)   |                       0.048 |
| Q9 (ClickBench Q8)   |                       0.270 |
| Q10 (ClickBench Q9)  |                       0.459 |
| Q11 (ClickBench Q10) |                       0.154 |
| Q12 (ClickBench Q11) |                       0.227 |
| Q13 (ClickBench Q12) |                       0.354 |
| Q14 (ClickBench Q13) |                       0.419 |
| Q15 (ClickBench Q14) |                       1.011 |
| Q16 (ClickBench Q15) |                       0.312 |
| Q17 (ClickBench Q16) |                       0.783 |
| Q18 (ClickBench Q17) |                       0.056 |
| Q19 (ClickBench Q18) |                       1.372 |
| Q20 (ClickBench Q19) |                       0.015 |
| Q21 (ClickBench Q20) |                       0.637 |
| Q22 (ClickBench Q21) |                       0.511 |
| Q23 (ClickBench Q22) |                       1.586 |
| Q24 (ClickBench Q23) |                       1.483 |
| Q25 (ClickBench Q24) |                       0.042 |
| Q26 (ClickBench Q25) |                       0.101 |
| Q27 (ClickBench Q26) |                       0.029 |
| Q28 (ClickBench Q27) |                       0.797 |
| Q29 (ClickBench Q28) |                       5.711 |
| Q30 (ClickBench Q29) |                       0.072 |
| Q31 (ClickBench Q30) |                       0.306 |
| Q32 (ClickBench Q31) |                       0.443 |
| Q33 (ClickBench Q32) |                       2.338 |
| Q34 (ClickBench Q33) |                       3.314 |
| Q35 (ClickBench Q34) |                       2.764 |
| Q36 (ClickBench Q35) |                       0.455 |
| Q37 (ClickBench Q36) |                       0.061 |
| Q38 (ClickBench Q37) |                       0.051 |
| Q39 (ClickBench Q38) |                       0.039 |
| Q40 (ClickBench Q39) |                       0.089 |
| Q41 (ClickBench Q40) |                       0.047 |
| Q42 (ClickBench Q41) |                       0.039 |
| Q43 (ClickBench Q42) |                       0.035 |

### Latency of Timer Execution [ms]
| Queries              |   starrocks-1-1-1-1-1 |
|:---------------------|----------------------:|
| Q1 (ClickBench Q0)   |                 56.42 |
| Q2 (ClickBench Q1)   |                 55.29 |
| Q3 (ClickBench Q2)   |                 66.00 |
| Q4 (ClickBench Q3)   |                128.23 |
| Q5 (ClickBench Q4)   |                263.98 |
| Q6 (ClickBench Q5)   |                598.01 |
| Q7 (ClickBench Q6)   |                 33.83 |
| Q8 (ClickBench Q7)   |                 47.99 |
| Q9 (ClickBench Q8)   |                269.95 |
| Q10 (ClickBench Q9)  |                459.13 |
| Q11 (ClickBench Q10) |                154.41 |
| Q12 (ClickBench Q11) |                226.67 |
| Q13 (ClickBench Q12) |                353.80 |
| Q14 (ClickBench Q13) |                418.58 |
| Q15 (ClickBench Q14) |               1011.36 |
| Q16 (ClickBench Q15) |                311.58 |
| Q17 (ClickBench Q16) |                783.39 |
| Q18 (ClickBench Q17) |                 56.35 |
| Q19 (ClickBench Q18) |               1371.95 |
| Q20 (ClickBench Q19) |                 15.30 |
| Q21 (ClickBench Q20) |                636.96 |
| Q22 (ClickBench Q21) |                510.73 |
| Q23 (ClickBench Q22) |               1586.45 |
| Q24 (ClickBench Q23) |               1482.71 |
| Q25 (ClickBench Q24) |                 42.04 |
| Q26 (ClickBench Q25) |                101.17 |
| Q27 (ClickBench Q26) |                 28.82 |
| Q28 (ClickBench Q27) |                797.08 |
| Q29 (ClickBench Q28) |               5711.00 |
| Q30 (ClickBench Q29) |                 71.57 |
| Q31 (ClickBench Q30) |                305.65 |
| Q32 (ClickBench Q31) |                442.86 |
| Q33 (ClickBench Q32) |               2338.11 |
| Q34 (ClickBench Q33) |               3314.29 |
| Q35 (ClickBench Q34) |               2763.96 |
| Q36 (ClickBench Q35) |                455.48 |
| Q37 (ClickBench Q36) |                 60.71 |
| Q38 (ClickBench Q37) |                 50.51 |
| Q39 (ClickBench Q38) |                 39.32 |
| Q40 (ClickBench Q39) |                 89.39 |
| Q41 (ClickBench Q40) |                 46.85 |
| Q42 (ClickBench Q41) |                 39.28 |
| Q43 (ClickBench Q42) |                 34.92 |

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
