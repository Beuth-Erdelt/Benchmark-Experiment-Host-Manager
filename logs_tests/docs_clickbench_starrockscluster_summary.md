## Show Summary

### Workload
ClickBench Queries (hits (all rows))
* Type: clickbench
* Duration: 804s 
* Code: 1796848331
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
  * disk:1197084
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
    * disk:1409745
    * datadisk:1
    * cpu_list:0-127
  * worker 0
    * RAM:1081742733312
    * CPU:AMD EPYC 7502 32-Core Processor
    * Cores:128
    * host:6.8.0-146-generic
    * node:cl-worker29
    * disk:1409833
    * datadisk:25847
    * cpu_list:0-127
  * worker 1
    * RAM:2164173156352
    * CPU:INTEL(R) XEON(R) PLATINUM 8570
    * Cores:224
    * host:6.8.0-147-generic
    * node:cl-worker36
    * disk:1198696
    * datadisk:26730
    * cpu_list:0-223
  * worker 2
    * RAM:1081853997056
    * CPU:Intel(R) Xeon(R) Gold 6438Y+
    * Cores:128
    * host:6.8.0-137-generic
    * node:cl-worker37
    * disk:692896
    * datadisk:25633
    * cpu_list:0-127
  * resources_total: 49.25 CPU, 100.5 GiB RAM requested in 5 pods
    * fe: 1 x, 1.0 CPU, 4.0 GiB RAM
    * worker: 3 x, 48.0 CPU, 96.0 GiB RAM
    * sut: 1 x, 0.25 CPU, 0.5 GiB RAM
  * load_durability: relaxed
  * eval_parameters
    * code:1796848331
    * BEXHOMA_WORKERS:3

### Ingestion
* StarRocksCluster-1: 4 of 4 units ok

### SUT Container Restarts
* bexhoma-sut-starrockscluster-1-1796848331-6d7bb75b6-hqlch: 0
* bx-fe-src-1-1796848331-0: 0
* bx-w-src-1-1796848331-0: 0
* bx-w-src-1-1796848331-1: 0
* bx-w-src-1-1796848331-2: 0

### Workflow

#### Actual

* DBMS StarRocksCluster-1 - Experiment 1 Client 1: clickbench (1 pods)

#### Planned

* DBMS StarRocksCluster-1 - Experiment 1 Client 1: clickbench (1 pods)

### Loading

#### Per Run

| DBMS                 |   experiment_run |   SF |   time_load |   time_preload |   time_generate |   time_ingest |   time_postload |   loading_pods |   threads | tenant_id   | type_tenants   |   num_tenants | vol_tenants   |   Throughput [SF/h] | loading_inherited   |
|:---------------------|-----------------:|-----:|------------:|---------------:|----------------:|--------------:|----------------:|---------------:|----------:|:------------|:---------------|--------------:|:--------------|--------------------:|:--------------------|
| StarRocksCluster-1-1 |                1 |    1 |      491.00 |           2.00 |           11.00 |        304.00 |            1.00 |              4 |         0 |             | None           |             0 | False         |                7.33 | False               |

### Benchmarking

#### Per Connection

| connection                 | phase                  | job                      |   experiment_run |   client |   benchmark_run |   child |   SF |   num_of_queries |   num_of_executions |   time [s] |   Geo Times [s] |   Power@Size [~Q/h] |   Throughput@Size |   tenant_id |
|:---------------------------|:-----------------------|:-------------------------|-----------------:|---------:|----------------:|--------:|-----:|-----------------:|--------------------:|-----------:|----------------:|--------------------:|------------------:|------------:|
| starrockscluster-1-1-1-1-1 | starrockscluster-1-1-1 | starrockscluster-1-1-1-1 |                1 |        1 |               1 |       1 | 1.00 |               43 |                  43 |         27 |            0.26 |            13881.23 |           5733.33 |          -1 |

#### Per Phase

| DBMS                   | phase                  |   experiment_run |   client |   benchmark_run |   pod_count |   SF |   num_of_queries |   num_of_executions |   time [s] |   Geo Times [s] |   Power@Size [~Q/h] |   Throughput@Size |   tenant_id |
|:-----------------------|:-----------------------|-----------------:|---------:|----------------:|------------:|-----:|-----------------:|--------------------:|-----------:|----------------:|--------------------:|------------------:|------------:|
| starrockscluster-1-1-1 | starrockscluster-1-1-1 |                1 |        1 |               1 |           1 | 1.00 |               43 |                  43 |         27 |            0.26 |            13881.23 |           5733.33 |          -1 |

#### Query Completion per Phase

| phase                  |   pods | Q1 (ClickBench Q0)   | Q2 (ClickBench Q1)   | Q3 (ClickBench Q2)   | Q4 (ClickBench Q3)   | Q5 (ClickBench Q4)   | Q6 (ClickBench Q5)   | Q7 (ClickBench Q6)   | Q8 (ClickBench Q7)   | Q9 (ClickBench Q8)   | Q10 (ClickBench Q9)   | Q11 (ClickBench Q10)   | Q12 (ClickBench Q11)   | Q13 (ClickBench Q12)   | Q14 (ClickBench Q13)   | Q15 (ClickBench Q14)   | Q16 (ClickBench Q15)   | Q17 (ClickBench Q16)   | Q18 (ClickBench Q17)   | Q19 (ClickBench Q18)   | Q20 (ClickBench Q19)   | Q21 (ClickBench Q20)   | Q22 (ClickBench Q21)   | Q23 (ClickBench Q22)   | Q24 (ClickBench Q23)   | Q25 (ClickBench Q24)   | Q26 (ClickBench Q25)   | Q27 (ClickBench Q26)   | Q28 (ClickBench Q27)   | Q29 (ClickBench Q28)   | Q30 (ClickBench Q29)   | Q31 (ClickBench Q30)   | Q32 (ClickBench Q31)   | Q33 (ClickBench Q32)   | Q34 (ClickBench Q33)   | Q35 (ClickBench Q34)   | Q36 (ClickBench Q35)   | Q37 (ClickBench Q36)   | Q38 (ClickBench Q37)   | Q39 (ClickBench Q38)   | Q40 (ClickBench Q39)   | Q41 (ClickBench Q40)   | Q42 (ClickBench Q41)   | Q43 (ClickBench Q42)   | complete   |
|:-----------------------|-------:|:---------------------|:---------------------|:---------------------|:---------------------|:---------------------|:---------------------|:---------------------|:---------------------|:---------------------|:----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------|
| starrockscluster-1-1-1 |      1 | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                   | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | yes        |

Pods that completed each query, out of the pods the phase ran (`completed/pods`). Counted per phase, so a failure in one phase does not change another phase's row. `complete` = every pod completed every active query.

### ClickBench Runs [s]

| connection                 |   queries run 1 |   run 1 sum [s] |   run 1 geo [s] |
|:---------------------------|----------------:|----------------:|----------------:|
| starrockscluster-1-1-1-1-1 |              43 |          24.107 |           0.259 |

Run 1 = first run of each query; the queries ran fewer than three times (-xqr), so there is no hot run. No caches are dropped before run 1. Sum and geometric mean over the queries with a value; `queries` counts them.

### ClickBench Runs per Query [s]

| Queries              |   starrockscluster-1-1-1-1-1 run 1 |
|:---------------------|-----------------------------------:|
| Q1 (ClickBench Q0)   |                              0.114 |
| Q2 (ClickBench Q1)   |                              0.095 |
| Q3 (ClickBench Q2)   |                              0.085 |
| Q4 (ClickBench Q3)   |                              0.109 |
| Q5 (ClickBench Q4)   |                              0.199 |
| Q6 (ClickBench Q5)   |                              0.527 |
| Q7 (ClickBench Q6)   |                              0.052 |
| Q8 (ClickBench Q7)   |                              0.083 |
| Q9 (ClickBench Q8)   |                              0.316 |
| Q10 (ClickBench Q9)  |                              0.474 |
| Q11 (ClickBench Q10) |                              0.181 |
| Q12 (ClickBench Q11) |                              0.217 |
| Q13 (ClickBench Q12) |                              0.449 |
| Q14 (ClickBench Q13) |                              0.567 |
| Q15 (ClickBench Q14) |                              0.968 |
| Q16 (ClickBench Q15) |                              0.244 |
| Q17 (ClickBench Q16) |                              0.575 |
| Q18 (ClickBench Q17) |                              0.072 |
| Q19 (ClickBench Q18) |                              0.953 |
| Q20 (ClickBench Q19) |                              0.017 |
| Q21 (ClickBench Q20) |                              0.686 |
| Q22 (ClickBench Q21) |                              0.451 |
| Q23 (ClickBench Q22) |                              0.879 |
| Q24 (ClickBench Q23) |                              1.089 |
| Q25 (ClickBench Q24) |                              0.073 |
| Q26 (ClickBench Q25) |                              0.107 |
| Q27 (ClickBench Q26) |                              0.073 |
| Q28 (ClickBench Q27) |                              0.631 |
| Q29 (ClickBench Q28) |                              3.939 |
| Q30 (ClickBench Q29) |                              0.140 |
| Q31 (ClickBench Q30) |                              0.488 |
| Q32 (ClickBench Q31) |                              0.476 |
| Q33 (ClickBench Q32) |                              2.236 |
| Q34 (ClickBench Q33) |                              2.921 |
| Q35 (ClickBench Q34) |                              2.521 |
| Q36 (ClickBench Q35) |                              0.396 |
| Q37 (ClickBench Q36) |                              0.099 |
| Q38 (ClickBench Q37) |                              0.104 |
| Q39 (ClickBench Q38) |                              0.076 |
| Q40 (ClickBench Q39) |                              0.195 |
| Q41 (ClickBench Q40) |                              0.091 |
| Q42 (ClickBench Q41) |                              0.073 |
| Q43 (ClickBench Q42) |                              0.061 |

### Latency of Timer Execution [ms]
| Queries              |   starrockscluster-1-1-1-1-1 |
|:---------------------|-----------------------------:|
| Q1 (ClickBench Q0)   |                       113.92 |
| Q2 (ClickBench Q1)   |                        95.40 |
| Q3 (ClickBench Q2)   |                        85.48 |
| Q4 (ClickBench Q3)   |                       109.09 |
| Q5 (ClickBench Q4)   |                       198.93 |
| Q6 (ClickBench Q5)   |                       526.89 |
| Q7 (ClickBench Q6)   |                        51.89 |
| Q8 (ClickBench Q7)   |                        82.98 |
| Q9 (ClickBench Q8)   |                       315.99 |
| Q10 (ClickBench Q9)  |                       474.28 |
| Q11 (ClickBench Q10) |                       181.06 |
| Q12 (ClickBench Q11) |                       217.06 |
| Q13 (ClickBench Q12) |                       449.44 |
| Q14 (ClickBench Q13) |                       566.75 |
| Q15 (ClickBench Q14) |                       968.36 |
| Q16 (ClickBench Q15) |                       244.13 |
| Q17 (ClickBench Q16) |                       575.36 |
| Q18 (ClickBench Q17) |                        71.94 |
| Q19 (ClickBench Q18) |                       953.28 |
| Q20 (ClickBench Q19) |                        17.47 |
| Q21 (ClickBench Q20) |                       686.35 |
| Q22 (ClickBench Q21) |                       451.03 |
| Q23 (ClickBench Q22) |                       878.77 |
| Q24 (ClickBench Q23) |                      1089.24 |
| Q25 (ClickBench Q24) |                        73.32 |
| Q26 (ClickBench Q25) |                       107.37 |
| Q27 (ClickBench Q26) |                        73.30 |
| Q28 (ClickBench Q27) |                       631.14 |
| Q29 (ClickBench Q28) |                      3939.07 |
| Q30 (ClickBench Q29) |                       139.66 |
| Q31 (ClickBench Q30) |                       487.99 |
| Q32 (ClickBench Q31) |                       476.15 |
| Q33 (ClickBench Q32) |                      2236.07 |
| Q34 (ClickBench Q33) |                      2921.34 |
| Q35 (ClickBench Q34) |                      2520.56 |
| Q36 (ClickBench Q35) |                       395.91 |
| Q37 (ClickBench Q36) |                        99.29 |
| Q38 (ClickBench Q37) |                       103.85 |
| Q39 (ClickBench Q38) |                        76.13 |
| Q40 (ClickBench Q39) |                       195.49 |
| Q41 (ClickBench Q40) |                        91.11 |
| Q42 (ClickBench Q41) |                        73.20 |
| Q43 (ClickBench Q42) |                        60.82 |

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
