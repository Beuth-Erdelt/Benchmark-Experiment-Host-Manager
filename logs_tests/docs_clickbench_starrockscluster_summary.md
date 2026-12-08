## Show Summary

### Workload
ClickBench Queries (hits (all rows))
* Type: clickbench
* Duration: 801s 
* Code: 1796588720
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
  * Experiment is limited to DBMS ['StarRocksCluster'].
  * Import is handled by 4 processes (pods).
  * Loading is fixed to cl-worker38.
  * Benchmarking is fixed to cl-worker38.
  * SUT is fixed to cl-worker36.
  * Workers are fixed to cl-worker36, cl-worker37, cl-worker29.
  * Database uses ephemeral storage of size 100Gi.
  * Loading is tested with [1] threads, split into [4] pods.
  * Benchmarking is tested with [1] threads, split into [1] pods.
  * Benchmarking is run as [1] times the number of benchmarking pods.
  * Experiment is run once.
  * Maximum DBMS across the whole cluster is 10.
  * Loading is not checked for idleness: that needs monitoring (-m or -mc).
  * Distributed DBMS uses 3 worker nodes, 0 replicas and 0 shards per node.
  * SUT requests 16 CPU and 32Gi RAM. CPU limit is 16. RAM limit is 32Gi.

### Connections
* starrockscluster-1-1-1-1-1 uses docker image starrocks/fe-ubuntu:4.1.8
  * RAM:2164173156352
  * CPU:INTEL(R) XEON(R) PLATINUM 8570
  * Cores:224
  * host:6.8.0-147-generic
  * node:cl-worker36
  * disk:959437
  * cpu_list:0-223
  * requests_cpu:16
  * requests_memory:32Gi
  * limits_cpu:16
  * limits_memory:32Gi
  * fe 0
    * RAM:1081742733312
    * CPU:AMD EPYC 7502 32-Core Processor
    * Cores:128
    * host:6.8.0-146-generic
    * node:cl-worker29
    * disk:1376864
    * datadisk:1
    * cpu_list:0-127
  * worker 0
    * RAM:1081742733312
    * CPU:AMD EPYC 7502 32-Core Processor
    * Cores:128
    * host:6.8.0-146-generic
    * node:cl-worker29
    * disk:1376983
    * datadisk:26595
    * cpu_list:0-127
  * worker 1
    * RAM:1081853997056
    * CPU:Intel(R) Xeon(R) Gold 6438Y+
    * Cores:128
    * host:6.8.0-137-generic
    * node:cl-worker37
    * disk:625353
    * datadisk:27468
    * cpu_list:0-127
  * worker 2
    * RAM:2164173156352
    * CPU:INTEL(R) XEON(R) PLATINUM 8570
    * Cores:224
    * host:6.8.0-147-generic
    * node:cl-worker36
    * disk:960049
    * datadisk:28672
    * cpu_list:0-223
  * resources_total: 49.25 CPU, 100.5 GiB RAM requested in 5 pods
    * fe: 1 x, 1.0 CPU, 4.0 GiB RAM
    * worker: 3 x, 48.0 CPU, 96.0 GiB RAM
    * sut: 1 x, 0.25 CPU, 0.5 GiB RAM
  * load_durability: relaxed
  * eval_parameters
    * code:1796588720
    * BEXHOMA_WORKERS:3

### Ingestion
* StarRocksCluster-1: 4 of 4 units ok

### SUT Container Restarts
* bexhoma-sut-starrockscluster-1-1796588720-57c4b85c55-xhlqd: 0
* bx-fe-src-1-1796588720-0: 0
* bx-w-src-1-1796588720-0: 0
* bx-w-src-1-1796588720-1: 0
* bx-w-src-1-1796588720-2: 0

### Workflow

#### Actual

* DBMS StarRocksCluster-1 - Experiment 1 Client 1: clickbench (1 pods)

#### Planned

* DBMS StarRocksCluster-1 - Experiment 1 Client 1: clickbench (1 pods)

### Loading

#### Per Run

| DBMS                 |   experiment_run |   SF |   time_load |   time_preload |   time_generate |   time_ingest |   time_postload |   loading_pods |   threads | tenant_id   | type_tenants   |   num_tenants | vol_tenants   |   Throughput [SF/h] | loading_inherited   |
|:---------------------|-----------------:|-----:|------------:|---------------:|----------------:|--------------:|----------------:|---------------:|----------:|:------------|:---------------|--------------:|:--------------|--------------------:|:--------------------|
| StarRocksCluster-1-1 |                1 |    1 |      484.00 |           3.00 |            7.00 |        285.00 |            2.00 |              4 |         0 |             | None           |             0 | False         |                7.44 | False               |

### Benchmarking

#### Per Connection

| connection                 | phase                  | job                      |   experiment_run |   client |   benchmark_run |   child |   SF |   num_of_queries |   num_of_executions |   time [s] |   Geo Times [s] |   Power@Size [~Q/h] |   Throughput@Size |   tenant_id |
|:---------------------------|:-----------------------|:-------------------------|-----------------:|---------:|----------------:|--------:|-----:|-----------------:|--------------------:|-----------:|----------------:|--------------------:|------------------:|------------:|
| starrockscluster-1-1-1-1-1 | starrockscluster-1-1-1 | starrockscluster-1-1-1-1 |                1 |        1 |               1 |       1 | 1.00 |               43 |                  43 |         41 |            0.24 |            15150.31 |           3775.61 |          -1 |

#### Per Phase

| DBMS                   | phase                  |   experiment_run |   client |   benchmark_run |   pod_count |   SF |   num_of_queries |   num_of_executions |   time [s] |   Geo Times [s] |   Power@Size [~Q/h] |   Throughput@Size |   tenant_id |
|:-----------------------|:-----------------------|-----------------:|---------:|----------------:|------------:|-----:|-----------------:|--------------------:|-----------:|----------------:|--------------------:|------------------:|------------:|
| starrockscluster-1-1-1 | starrockscluster-1-1-1 |                1 |        1 |               1 |           1 | 1.00 |               43 |                  43 |         41 |            0.24 |            15150.31 |           3775.61 |          -1 |

#### Query Completion per Phase

| phase                  |   pods | Q1 (ClickBench Q0)   | Q2 (ClickBench Q1)   | Q3 (ClickBench Q2)   | Q4 (ClickBench Q3)   | Q5 (ClickBench Q4)   | Q6 (ClickBench Q5)   | Q7 (ClickBench Q6)   | Q8 (ClickBench Q7)   | Q9 (ClickBench Q8)   | Q10 (ClickBench Q9)   | Q11 (ClickBench Q10)   | Q12 (ClickBench Q11)   | Q13 (ClickBench Q12)   | Q14 (ClickBench Q13)   | Q15 (ClickBench Q14)   | Q16 (ClickBench Q15)   | Q17 (ClickBench Q16)   | Q18 (ClickBench Q17)   | Q19 (ClickBench Q18)   | Q20 (ClickBench Q19)   | Q21 (ClickBench Q20)   | Q22 (ClickBench Q21)   | Q23 (ClickBench Q22)   | Q24 (ClickBench Q23)   | Q25 (ClickBench Q24)   | Q26 (ClickBench Q25)   | Q27 (ClickBench Q26)   | Q28 (ClickBench Q27)   | Q29 (ClickBench Q28)   | Q30 (ClickBench Q29)   | Q31 (ClickBench Q30)   | Q32 (ClickBench Q31)   | Q33 (ClickBench Q32)   | Q34 (ClickBench Q33)   | Q35 (ClickBench Q34)   | Q36 (ClickBench Q35)   | Q37 (ClickBench Q36)   | Q38 (ClickBench Q37)   | Q39 (ClickBench Q38)   | Q40 (ClickBench Q39)   | Q41 (ClickBench Q40)   | Q42 (ClickBench Q41)   | Q43 (ClickBench Q42)   | complete   |
|:-----------------------|-------:|:---------------------|:---------------------|:---------------------|:---------------------|:---------------------|:---------------------|:---------------------|:---------------------|:---------------------|:----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------|
| starrockscluster-1-1-1 |      1 | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                   | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | yes        |

Pods that completed each query, out of the pods the phase ran (`completed/pods`). Counted per phase, so a failure in one phase does not change another phase's row. `complete` = every pod completed every active query.

### ClickBench Runs [s]

| connection                 |   queries run 1 |   run 1 sum [s] |   run 1 geo [s] |
|:---------------------------|----------------:|----------------:|----------------:|
| starrockscluster-1-1-1-1-1 |              43 |          21.710 |           0.238 |

Run 1 = first run of each query; the queries ran fewer than three times (-xqr), so there is no hot run. No caches are dropped before run 1. Sum and geometric mean over the queries with a value; `queries` counts them.

### ClickBench Runs per Query [s]

| Queries              |   starrockscluster-1-1-1-1-1 run 1 |
|:---------------------|-----------------------------------:|
| Q1 (ClickBench Q0)   |                              0.124 |
| Q2 (ClickBench Q1)   |                              0.090 |
| Q3 (ClickBench Q2)   |                              0.081 |
| Q4 (ClickBench Q3)   |                              0.108 |
| Q5 (ClickBench Q4)   |                              0.216 |
| Q6 (ClickBench Q5)   |                              0.648 |
| Q7 (ClickBench Q6)   |                              0.046 |
| Q8 (ClickBench Q7)   |                              0.086 |
| Q9 (ClickBench Q8)   |                              0.348 |
| Q10 (ClickBench Q9)  |                              0.481 |
| Q11 (ClickBench Q10) |                              0.203 |
| Q12 (ClickBench Q11) |                              0.228 |
| Q13 (ClickBench Q12) |                              0.704 |
| Q14 (ClickBench Q13) |                              0.497 |
| Q15 (ClickBench Q14) |                              0.517 |
| Q16 (ClickBench Q15) |                              0.233 |
| Q17 (ClickBench Q16) |                              0.602 |
| Q18 (ClickBench Q17) |                              0.092 |
| Q19 (ClickBench Q18) |                              0.893 |
| Q20 (ClickBench Q19) |                              0.021 |
| Q21 (ClickBench Q20) |                              0.604 |
| Q22 (ClickBench Q21) |                              0.344 |
| Q23 (ClickBench Q22) |                              0.770 |
| Q24 (ClickBench Q23) |                              1.068 |
| Q25 (ClickBench Q24) |                              0.061 |
| Q26 (ClickBench Q25) |                              0.104 |
| Q27 (ClickBench Q26) |                              0.056 |
| Q28 (ClickBench Q27) |                              0.482 |
| Q29 (ClickBench Q28) |                              3.575 |
| Q30 (ClickBench Q29) |                              0.122 |
| Q31 (ClickBench Q30) |                              0.398 |
| Q32 (ClickBench Q31) |                              0.417 |
| Q33 (ClickBench Q32) |                              1.953 |
| Q34 (ClickBench Q33) |                              2.438 |
| Q35 (ClickBench Q34) |                              2.305 |
| Q36 (ClickBench Q35) |                              0.229 |
| Q37 (ClickBench Q36) |                              0.081 |
| Q38 (ClickBench Q37) |                              0.081 |
| Q39 (ClickBench Q38) |                              0.071 |
| Q40 (ClickBench Q39) |                              0.153 |
| Q41 (ClickBench Q40) |                              0.066 |
| Q42 (ClickBench Q41) |                              0.058 |
| Q43 (ClickBench Q42) |                              0.054 |

### Latency of Timer Execution [ms]
| Queries              |   starrockscluster-1-1-1-1-1 |
|:---------------------|-----------------------------:|
| Q1 (ClickBench Q0)   |                       123.87 |
| Q2 (ClickBench Q1)   |                        89.62 |
| Q3 (ClickBench Q2)   |                        80.96 |
| Q4 (ClickBench Q3)   |                       108.29 |
| Q5 (ClickBench Q4)   |                       216.49 |
| Q6 (ClickBench Q5)   |                       648.13 |
| Q7 (ClickBench Q6)   |                        46.30 |
| Q8 (ClickBench Q7)   |                        85.85 |
| Q9 (ClickBench Q8)   |                       347.94 |
| Q10 (ClickBench Q9)  |                       481.03 |
| Q11 (ClickBench Q10) |                       202.86 |
| Q12 (ClickBench Q11) |                       227.78 |
| Q13 (ClickBench Q12) |                       703.96 |
| Q14 (ClickBench Q13) |                       497.35 |
| Q15 (ClickBench Q14) |                       517.06 |
| Q16 (ClickBench Q15) |                       232.81 |
| Q17 (ClickBench Q16) |                       601.85 |
| Q18 (ClickBench Q17) |                        92.15 |
| Q19 (ClickBench Q18) |                       893.43 |
| Q20 (ClickBench Q19) |                        21.31 |
| Q21 (ClickBench Q20) |                       603.85 |
| Q22 (ClickBench Q21) |                       344.29 |
| Q23 (ClickBench Q22) |                       769.84 |
| Q24 (ClickBench Q23) |                      1067.68 |
| Q25 (ClickBench Q24) |                        60.93 |
| Q26 (ClickBench Q25) |                       103.76 |
| Q27 (ClickBench Q26) |                        56.42 |
| Q28 (ClickBench Q27) |                       482.28 |
| Q29 (ClickBench Q28) |                      3574.52 |
| Q30 (ClickBench Q29) |                       122.36 |
| Q31 (ClickBench Q30) |                       397.93 |
| Q32 (ClickBench Q31) |                       417.40 |
| Q33 (ClickBench Q32) |                      1953.34 |
| Q34 (ClickBench Q33) |                      2438.49 |
| Q35 (ClickBench Q34) |                      2305.41 |
| Q36 (ClickBench Q35) |                       229.16 |
| Q37 (ClickBench Q36) |                        80.85 |
| Q38 (ClickBench Q37) |                        80.58 |
| Q39 (ClickBench Q38) |                        71.43 |
| Q40 (ClickBench Q39) |                       153.46 |
| Q41 (ClickBench Q40) |                        65.57 |
| Q42 (ClickBench Q41) |                        57.82 |
| Q43 (ClickBench Q42) |                        53.53 |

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
