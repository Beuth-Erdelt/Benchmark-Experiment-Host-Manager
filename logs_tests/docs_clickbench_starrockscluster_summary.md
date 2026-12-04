## Show Summary

### Workload
ClickBench Queries (hits (all rows))
* Type: clickbench
* Duration: 786s 
* Code: 1796382300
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
  * disk:898074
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
    * disk:1102031
    * datadisk:1
    * cpu_list:0-127
  * worker 0
    * RAM:1081742733312
    * CPU:AMD EPYC 7502 32-Core Processor
    * Cores:128
    * host:6.8.0-146-generic
    * node:cl-worker29
    * disk:1102117
    * datadisk:25600
    * cpu_list:0-127
  * worker 1
    * RAM:1081853997056
    * CPU:Intel(R) Xeon(R) Gold 6438Y+
    * Cores:128
    * host:6.8.0-137-generic
    * node:cl-worker37
    * disk:529274
    * datadisk:24977
    * cpu_list:0-127
  * worker 2
    * RAM:2164173156352
    * CPU:INTEL(R) XEON(R) PLATINUM 8570
    * Cores:224
    * host:6.8.0-147-generic
    * node:cl-worker36
    * disk:898428
    * datadisk:27618
    * cpu_list:0-223
  * resources_total: 49.25 CPU, 100.5 GiB RAM requested in 5 pods
    * fe: 1 x, 1.0 CPU, 4.0 GiB RAM
    * worker: 3 x, 48.0 CPU, 96.0 GiB RAM
    * sut: 1 x, 0.25 CPU, 0.5 GiB RAM
  * load_durability: relaxed
  * eval_parameters
    * code:1796382300
    * BEXHOMA_WORKERS:3

### Ingestion
* StarRocksCluster-1: 4 of 4 units ok

### SUT Container Restarts
* bexhoma-sut-starrockscluster-1-1796382300-8b69bf99c-zmt6z: 0
* bx-fe-src-1-1796382300-0: 0
* bx-w-src-1-1796382300-0: 0
* bx-w-src-1-1796382300-1: 0
* bx-w-src-1-1796382300-2: 0

### Workflow

#### Actual

* DBMS StarRocksCluster-1 - Experiment 1 Client 1: clickbench (1 pods)

#### Planned

* DBMS StarRocksCluster-1 - Experiment 1 Client 1: clickbench (1 pods)

### Loading

#### Per Run

| DBMS                 |   experiment_run |   SF |   time_load |   time_preload |   time_generate |   time_ingest |   time_postload |   loading_pods |   threads | tenant_id   | type_tenants   |   num_tenants | vol_tenants   |   Throughput [SF/h] | loading_inherited   |
|:---------------------|-----------------:|-----:|------------:|---------------:|----------------:|--------------:|----------------:|---------------:|----------:|:------------|:---------------|--------------:|:--------------|--------------------:|:--------------------|
| StarRocksCluster-1-1 |                1 |    1 |      443.00 |           3.00 |            3.00 |        268.00 |            3.00 |              4 |         0 |             | None           |             0 | False         |                8.13 | False               |

### Benchmarking

#### Per Connection

| connection                 | phase                  | job                      |   experiment_run |   client |   benchmark_run |   child |   SF |   num_of_queries |   num_of_executions |   time [s] |   Geo Times [s] |   Power@Size [~Q/h] |   Throughput@Size |   tenant_id |
|:---------------------------|:-----------------------|:-------------------------|-----------------:|---------:|----------------:|--------:|-----:|-----------------:|--------------------:|-----------:|----------------:|--------------------:|------------------:|------------:|
| starrockscluster-1-1-1-1-1 | starrockscluster-1-1-1 | starrockscluster-1-1-1-1 |                1 |        1 |               1 |       1 | 1.00 |               43 |                  43 |         32 |            0.26 |            13743.22 |           4837.50 |          -1 |

#### Per Phase

| DBMS                   | phase                  |   experiment_run |   client |   benchmark_run |   pod_count |   SF |   num_of_queries |   num_of_executions |   time [s] |   Geo Times [s] |   Power@Size [~Q/h] |   Throughput@Size |   tenant_id |
|:-----------------------|:-----------------------|-----------------:|---------:|----------------:|------------:|-----:|-----------------:|--------------------:|-----------:|----------------:|--------------------:|------------------:|------------:|
| starrockscluster-1-1-1 | starrockscluster-1-1-1 |                1 |        1 |               1 |           1 | 1.00 |               43 |                  43 |         32 |            0.26 |            13743.22 |           4837.50 |          -1 |

#### Query Completion per Phase

| phase                  |   pods | Q1 (ClickBench Q0)   | Q2 (ClickBench Q1)   | Q3 (ClickBench Q2)   | Q4 (ClickBench Q3)   | Q5 (ClickBench Q4)   | Q6 (ClickBench Q5)   | Q7 (ClickBench Q6)   | Q8 (ClickBench Q7)   | Q9 (ClickBench Q8)   | Q10 (ClickBench Q9)   | Q11 (ClickBench Q10)   | Q12 (ClickBench Q11)   | Q13 (ClickBench Q12)   | Q14 (ClickBench Q13)   | Q15 (ClickBench Q14)   | Q16 (ClickBench Q15)   | Q17 (ClickBench Q16)   | Q18 (ClickBench Q17)   | Q19 (ClickBench Q18)   | Q20 (ClickBench Q19)   | Q21 (ClickBench Q20)   | Q22 (ClickBench Q21)   | Q23 (ClickBench Q22)   | Q24 (ClickBench Q23)   | Q25 (ClickBench Q24)   | Q26 (ClickBench Q25)   | Q27 (ClickBench Q26)   | Q28 (ClickBench Q27)   | Q29 (ClickBench Q28)   | Q30 (ClickBench Q29)   | Q31 (ClickBench Q30)   | Q32 (ClickBench Q31)   | Q33 (ClickBench Q32)   | Q34 (ClickBench Q33)   | Q35 (ClickBench Q34)   | Q36 (ClickBench Q35)   | Q37 (ClickBench Q36)   | Q38 (ClickBench Q37)   | Q39 (ClickBench Q38)   | Q40 (ClickBench Q39)   | Q41 (ClickBench Q40)   | Q42 (ClickBench Q41)   | Q43 (ClickBench Q42)   | complete   |
|:-----------------------|-------:|:---------------------|:---------------------|:---------------------|:---------------------|:---------------------|:---------------------|:---------------------|:---------------------|:---------------------|:----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------|
| starrockscluster-1-1-1 |      1 | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                   | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | yes        |

Pods that completed each query, out of the pods the phase ran (`completed/pods`). Counted per phase, so a failure in one phase does not change another phase's row. `complete` = every pod completed every active query.

### ClickBench Runs [s]

| connection                 |   queries run 1 |   run 1 sum [s] |   run 1 geo [s] |
|:---------------------------|----------------:|----------------:|----------------:|
| starrockscluster-1-1-1-1-1 |              43 |          22.747 |           0.262 |

Run 1 = first run of each query; the queries ran fewer than three times (-xqr), so there is no hot run. No caches are dropped before run 1. Sum and geometric mean over the queries with a value; `queries` counts them.

### ClickBench Runs per Query [s]

| Queries              |   starrockscluster-1-1-1-1-1 run 1 |
|:---------------------|-----------------------------------:|
| Q1 (ClickBench Q0)   |                              0.129 |
| Q2 (ClickBench Q1)   |                              0.091 |
| Q3 (ClickBench Q2)   |                              0.083 |
| Q4 (ClickBench Q3)   |                              0.117 |
| Q5 (ClickBench Q4)   |                              0.202 |
| Q6 (ClickBench Q5)   |                              0.807 |
| Q7 (ClickBench Q6)   |                              0.070 |
| Q8 (ClickBench Q7)   |                              0.091 |
| Q9 (ClickBench Q8)   |                              0.339 |
| Q10 (ClickBench Q9)  |                              0.485 |
| Q11 (ClickBench Q10) |                              0.217 |
| Q12 (ClickBench Q11) |                              0.238 |
| Q13 (ClickBench Q12) |                              0.460 |
| Q14 (ClickBench Q13) |                              0.478 |
| Q15 (ClickBench Q14) |                              0.955 |
| Q16 (ClickBench Q15) |                              0.249 |
| Q17 (ClickBench Q16) |                              0.544 |
| Q18 (ClickBench Q17) |                              0.083 |
| Q19 (ClickBench Q18) |                              0.871 |
| Q20 (ClickBench Q19) |                              0.022 |
| Q21 (ClickBench Q20) |                              0.672 |
| Q22 (ClickBench Q21) |                              0.373 |
| Q23 (ClickBench Q22) |                              0.836 |
| Q24 (ClickBench Q23) |                              1.004 |
| Q25 (ClickBench Q24) |                              0.060 |
| Q26 (ClickBench Q25) |                              0.107 |
| Q27 (ClickBench Q26) |                              0.061 |
| Q28 (ClickBench Q27) |                              0.442 |
| Q29 (ClickBench Q28) |                              3.821 |
| Q30 (ClickBench Q29) |                              0.147 |
| Q31 (ClickBench Q30) |                              0.440 |
| Q32 (ClickBench Q31) |                              0.433 |
| Q33 (ClickBench Q32) |                              2.093 |
| Q34 (ClickBench Q33) |                              2.384 |
| Q35 (ClickBench Q34) |                              2.221 |
| Q36 (ClickBench Q35) |                              0.314 |
| Q37 (ClickBench Q36) |                              0.096 |
| Q38 (ClickBench Q37) |                              0.104 |
| Q39 (ClickBench Q38) |                              0.078 |
| Q40 (ClickBench Q39) |                              0.195 |
| Q41 (ClickBench Q40) |                              0.078 |
| Q42 (ClickBench Q41) |                              0.189 |
| Q43 (ClickBench Q42) |                              0.071 |

### Latency of Timer Execution [ms]
| Queries              |   starrockscluster-1-1-1-1-1 |
|:---------------------|-----------------------------:|
| Q1 (ClickBench Q0)   |                       129.20 |
| Q2 (ClickBench Q1)   |                        91.22 |
| Q3 (ClickBench Q2)   |                        83.12 |
| Q4 (ClickBench Q3)   |                       116.61 |
| Q5 (ClickBench Q4)   |                       201.92 |
| Q6 (ClickBench Q5)   |                       807.30 |
| Q7 (ClickBench Q6)   |                        69.55 |
| Q8 (ClickBench Q7)   |                        90.57 |
| Q9 (ClickBench Q8)   |                       338.85 |
| Q10 (ClickBench Q9)  |                       485.01 |
| Q11 (ClickBench Q10) |                       216.51 |
| Q12 (ClickBench Q11) |                       238.16 |
| Q13 (ClickBench Q12) |                       460.21 |
| Q14 (ClickBench Q13) |                       477.50 |
| Q15 (ClickBench Q14) |                       954.62 |
| Q16 (ClickBench Q15) |                       249.26 |
| Q17 (ClickBench Q16) |                       544.11 |
| Q18 (ClickBench Q17) |                        83.38 |
| Q19 (ClickBench Q18) |                       870.65 |
| Q20 (ClickBench Q19) |                        21.95 |
| Q21 (ClickBench Q20) |                       672.46 |
| Q22 (ClickBench Q21) |                       372.75 |
| Q23 (ClickBench Q22) |                       836.35 |
| Q24 (ClickBench Q23) |                      1003.92 |
| Q25 (ClickBench Q24) |                        60.27 |
| Q26 (ClickBench Q25) |                       107.10 |
| Q27 (ClickBench Q26) |                        60.52 |
| Q28 (ClickBench Q27) |                       441.74 |
| Q29 (ClickBench Q28) |                      3820.73 |
| Q30 (ClickBench Q29) |                       146.80 |
| Q31 (ClickBench Q30) |                       439.79 |
| Q32 (ClickBench Q31) |                       432.69 |
| Q33 (ClickBench Q32) |                      2093.38 |
| Q34 (ClickBench Q33) |                      2383.78 |
| Q35 (ClickBench Q34) |                      2220.87 |
| Q36 (ClickBench Q35) |                       314.30 |
| Q37 (ClickBench Q36) |                        95.65 |
| Q38 (ClickBench Q37) |                       103.89 |
| Q39 (ClickBench Q38) |                        77.89 |
| Q40 (ClickBench Q39) |                       195.01 |
| Q41 (ClickBench Q40) |                        78.09 |
| Q42 (ClickBench Q41) |                       188.73 |
| Q43 (ClickBench Q42) |                        71.08 |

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
