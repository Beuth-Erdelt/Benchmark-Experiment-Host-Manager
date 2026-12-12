## Show Summary

### Workload
ClickBench Queries (hits (all rows))
* Type: clickbench
* Duration: 698s 
* Code: 1796922579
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
  * disk:1228855
  * datadisk:41902
  * cpu_list:0-223
  * requests_cpu:16
  * requests_memory:32Gi
  * limits_cpu:16
  * limits_memory:32Gi
  * resources_total: 16.0 CPU, 32.0 GiB RAM requested in 1 pods
    * sut: 1 x, 16.0 CPU, 32.0 GiB RAM
  * load_durability: relaxed
  * eval_parameters
    * code:1796922579

### Ingestion
* StarRocks-1: 4 of 4 units ok

### SUT Container Restarts
* bexhoma-sut-starrocks-1-1796922579-7f765b465c-gfzgw: 0

### Workflow

#### Actual

* DBMS StarRocks-1 - Experiment 1 Client 1: clickbench (1 pods)

#### Planned

* DBMS StarRocks-1 - Experiment 1 Client 1: clickbench (1 pods)

### Loading

#### Per Run

| DBMS          |   experiment_run |   SF |   time_load |   time_preload |   time_generate |   time_ingest |   time_postload |   loading_pods |   threads | tenant_id   | type_tenants   |   num_tenants | vol_tenants   |   Throughput [SF/h] | loading_inherited   |
|:--------------|-----------------:|-----:|------------:|---------------:|----------------:|--------------:|----------------:|---------------:|----------:|:------------|:---------------|--------------:|:--------------|--------------------:|:--------------------|
| StarRocks-1-1 |                1 |    1 |      404.00 |           1.00 |            6.00 |        224.00 |            1.00 |              4 |         0 |             | None           |             0 | False         |                8.91 | False               |

### Benchmarking

#### Per Connection

| connection          | phase           | job               |   experiment_run |   client |   benchmark_run |   child |   SF |   num_of_queries |   num_of_executions |   time [s] |   Geo Times [s] |   Power@Size [~Q/h] |   Throughput@Size |   tenant_id |
|:--------------------|:----------------|:------------------|-----------------:|---------:|----------------:|--------:|-----:|-----------------:|--------------------:|-----------:|----------------:|--------------------:|------------------:|------------:|
| starrocks-1-1-1-1-1 | starrocks-1-1-1 | starrocks-1-1-1-1 |                1 |        1 |               1 |       1 | 1.00 |               43 |                  43 |         31 |            0.21 |            17212.05 |           4993.55 |          -1 |

#### Per Phase

| DBMS            | phase           |   experiment_run |   client |   benchmark_run |   pod_count |   SF |   num_of_queries |   num_of_executions |   time [s] |   Geo Times [s] |   Power@Size [~Q/h] |   Throughput@Size |   tenant_id |
|:----------------|:----------------|-----------------:|---------:|----------------:|------------:|-----:|-----------------:|--------------------:|-----------:|----------------:|--------------------:|------------------:|------------:|
| starrocks-1-1-1 | starrocks-1-1-1 |                1 |        1 |               1 |           1 | 1.00 |               43 |                  43 |         31 |            0.21 |            17212.05 |           4993.55 |          -1 |

#### Query Completion per Phase

| phase           |   pods | Q1 (ClickBench Q0)   | Q2 (ClickBench Q1)   | Q3 (ClickBench Q2)   | Q4 (ClickBench Q3)   | Q5 (ClickBench Q4)   | Q6 (ClickBench Q5)   | Q7 (ClickBench Q6)   | Q8 (ClickBench Q7)   | Q9 (ClickBench Q8)   | Q10 (ClickBench Q9)   | Q11 (ClickBench Q10)   | Q12 (ClickBench Q11)   | Q13 (ClickBench Q12)   | Q14 (ClickBench Q13)   | Q15 (ClickBench Q14)   | Q16 (ClickBench Q15)   | Q17 (ClickBench Q16)   | Q18 (ClickBench Q17)   | Q19 (ClickBench Q18)   | Q20 (ClickBench Q19)   | Q21 (ClickBench Q20)   | Q22 (ClickBench Q21)   | Q23 (ClickBench Q22)   | Q24 (ClickBench Q23)   | Q25 (ClickBench Q24)   | Q26 (ClickBench Q25)   | Q27 (ClickBench Q26)   | Q28 (ClickBench Q27)   | Q29 (ClickBench Q28)   | Q30 (ClickBench Q29)   | Q31 (ClickBench Q30)   | Q32 (ClickBench Q31)   | Q33 (ClickBench Q32)   | Q34 (ClickBench Q33)   | Q35 (ClickBench Q34)   | Q36 (ClickBench Q35)   | Q37 (ClickBench Q36)   | Q38 (ClickBench Q37)   | Q39 (ClickBench Q38)   | Q40 (ClickBench Q39)   | Q41 (ClickBench Q40)   | Q42 (ClickBench Q41)   | Q43 (ClickBench Q42)   | complete   |
|:----------------|-------:|:---------------------|:---------------------|:---------------------|:---------------------|:---------------------|:---------------------|:---------------------|:---------------------|:---------------------|:----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------|
| starrocks-1-1-1 |      1 | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                   | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | yes        |

Pods that completed each query, out of the pods the phase ran (`completed/pods`). Counted per phase, so a failure in one phase does not change another phase's row. `complete` = every pod completed every active query.

### ClickBench Runs [s]

| connection          |   queries run 1 |   run 1 sum [s] |   run 1 geo [s] |
|:--------------------|----------------:|----------------:|----------------:|
| starrocks-1-1-1-1-1 |              43 |          26.252 |           0.209 |

Run 1 = first run of each query; the queries ran fewer than three times (-xqr), so there is no hot run. No caches are dropped before run 1. Sum and geometric mean over the queries with a value; `queries` counts them.

### ClickBench Runs per Query [s]

| Queries              |   starrocks-1-1-1-1-1 run 1 |
|:---------------------|----------------------------:|
| Q1 (ClickBench Q0)   |                       0.083 |
| Q2 (ClickBench Q1)   |                       0.072 |
| Q3 (ClickBench Q2)   |                       0.063 |
| Q4 (ClickBench Q3)   |                       0.150 |
| Q5 (ClickBench Q4)   |                       0.260 |
| Q6 (ClickBench Q5)   |                       0.605 |
| Q7 (ClickBench Q6)   |                       0.036 |
| Q8 (ClickBench Q7)   |                       0.047 |
| Q9 (ClickBench Q8)   |                       0.285 |
| Q10 (ClickBench Q9)  |                       0.435 |
| Q11 (ClickBench Q10) |                       0.164 |
| Q12 (ClickBench Q11) |                       0.138 |
| Q13 (ClickBench Q12) |                       0.402 |
| Q14 (ClickBench Q13) |                       0.482 |
| Q15 (ClickBench Q14) |                       0.522 |
| Q16 (ClickBench Q15) |                       0.257 |
| Q17 (ClickBench Q16) |                       0.780 |
| Q18 (ClickBench Q17) |                       0.067 |
| Q19 (ClickBench Q18) |                       1.506 |
| Q20 (ClickBench Q19) |                       0.015 |
| Q21 (ClickBench Q20) |                       0.586 |
| Q22 (ClickBench Q21) |                       0.533 |
| Q23 (ClickBench Q22) |                       1.331 |
| Q24 (ClickBench Q23) |                       0.981 |
| Q25 (ClickBench Q24) |                       0.038 |
| Q26 (ClickBench Q25) |                       0.095 |
| Q27 (ClickBench Q26) |                       0.030 |
| Q28 (ClickBench Q27) |                       0.610 |
| Q29 (ClickBench Q28) |                       5.135 |
| Q30 (ClickBench Q29) |                       0.079 |
| Q31 (ClickBench Q30) |                       0.242 |
| Q32 (ClickBench Q31) |                       0.409 |
| Q33 (ClickBench Q32) |                       2.656 |
| Q34 (ClickBench Q33) |                       3.404 |
| Q35 (ClickBench Q34) |                       2.969 |
| Q36 (ClickBench Q35) |                       0.452 |
| Q37 (ClickBench Q36) |                       0.053 |
| Q38 (ClickBench Q37) |                       0.047 |
| Q39 (ClickBench Q38) |                       0.035 |
| Q40 (ClickBench Q39) |                       0.088 |
| Q41 (ClickBench Q40) |                       0.043 |
| Q42 (ClickBench Q41) |                       0.036 |
| Q43 (ClickBench Q42) |                       0.030 |

### Latency of Timer Execution [ms]
| Queries              |   starrocks-1-1-1-1-1 |
|:---------------------|----------------------:|
| Q1 (ClickBench Q0)   |                 83.32 |
| Q2 (ClickBench Q1)   |                 71.67 |
| Q3 (ClickBench Q2)   |                 63.42 |
| Q4 (ClickBench Q3)   |                150.41 |
| Q5 (ClickBench Q4)   |                259.94 |
| Q6 (ClickBench Q5)   |                605.08 |
| Q7 (ClickBench Q6)   |                 36.45 |
| Q8 (ClickBench Q7)   |                 46.76 |
| Q9 (ClickBench Q8)   |                285.08 |
| Q10 (ClickBench Q9)  |                435.42 |
| Q11 (ClickBench Q10) |                164.09 |
| Q12 (ClickBench Q11) |                138.00 |
| Q13 (ClickBench Q12) |                401.59 |
| Q14 (ClickBench Q13) |                481.54 |
| Q15 (ClickBench Q14) |                521.89 |
| Q16 (ClickBench Q15) |                256.84 |
| Q17 (ClickBench Q16) |                780.34 |
| Q18 (ClickBench Q17) |                 66.71 |
| Q19 (ClickBench Q18) |               1506.37 |
| Q20 (ClickBench Q19) |                 14.80 |
| Q21 (ClickBench Q20) |                585.68 |
| Q22 (ClickBench Q21) |                533.37 |
| Q23 (ClickBench Q22) |               1330.58 |
| Q24 (ClickBench Q23) |                980.92 |
| Q25 (ClickBench Q24) |                 37.53 |
| Q26 (ClickBench Q25) |                 95.16 |
| Q27 (ClickBench Q26) |                 30.00 |
| Q28 (ClickBench Q27) |                610.45 |
| Q29 (ClickBench Q28) |               5134.90 |
| Q30 (ClickBench Q29) |                 79.38 |
| Q31 (ClickBench Q30) |                242.34 |
| Q32 (ClickBench Q31) |                408.62 |
| Q33 (ClickBench Q32) |               2655.68 |
| Q34 (ClickBench Q33) |               3404.05 |
| Q35 (ClickBench Q34) |               2969.35 |
| Q36 (ClickBench Q35) |                452.36 |
| Q37 (ClickBench Q36) |                 52.58 |
| Q38 (ClickBench Q37) |                 46.51 |
| Q39 (ClickBench Q38) |                 35.16 |
| Q40 (ClickBench Q39) |                 87.83 |
| Q41 (ClickBench Q40) |                 43.37 |
| Q42 (ClickBench Q41) |                 36.05 |
| Q43 (ClickBench Q42) |                 30.23 |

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
