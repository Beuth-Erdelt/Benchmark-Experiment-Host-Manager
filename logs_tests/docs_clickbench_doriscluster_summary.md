## Show Summary

### Workload
ClickBench Queries (hits (all rows))
* Type: clickbench
* Duration: 826s 
* Code: 1798651345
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
  * Experiment uses bexhoma version 0.15.0.
  * Experiment is limited to DBMS ['DorisCluster'].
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
  * Maximum DBMS per experiment is 1.
  * Experiment is stopped and removed from the cluster at the first failed test (-ff).
  * Loading is not checked for idleness: that needs monitoring (-m or -mc).
  * Distributed DBMS uses 3 worker nodes, 0 replicas and 0 shards per node.
  * SUT requests 16 CPU and 32Gi RAM. CPU limit is 16. RAM limit is 32Gi.

### Connections
* doriscluster-1-1-1-1-1 uses docker image apache/doris:fe-4.1.5
  * RAM:2164173156352
  * CPU:INTEL(R) XEON(R) PLATINUM 8570
  * Cores:224
  * host:6.8.0-147-generic
  * node:cl-worker36
  * disk:792640
  * cpu_list:0-223
  * requests_cpu:16
  * requests_memory:32Gi
  * limits_cpu:16
  * limits_memory:32Gi
  * fe 0
    * RAM:2164173156352
    * CPU:INTEL(R) XEON(R) PLATINUM 8570
    * Cores:224
    * host:6.8.0-147-generic
    * node:cl-worker36
    * disk:792640
    * datadisk:1
    * cpu_list:0-223
  * worker 0
    * RAM:2164173156352
    * CPU:INTEL(R) XEON(R) PLATINUM 8570
    * Cores:224
    * host:6.8.0-147-generic
    * node:cl-worker36
    * disk:792640
    * datadisk:30627
    * cpu_list:0-223
  * worker 1
    * RAM:1081742733312
    * CPU:AMD EPYC 7502 32-Core Processor
    * Cores:128
    * host:6.8.0-146-generic
    * node:cl-worker29
    * disk:702405
    * datadisk:28832
    * cpu_list:0-127
  * worker 2
    * RAM:1081853997056
    * CPU:Intel(R) Xeon(R) Gold 6438Y+
    * Cores:128
    * host:6.8.0-137-generic
    * node:cl-worker37
    * disk:513789
    * datadisk:29692
    * cpu_list:0-127
  * resources_total: 49.25 CPU, 106.5 GiB RAM requested in 5 pods
    * fe: 1 x, 1.0 CPU, 10.0 GiB RAM
    * worker: 3 x, 48.0 CPU, 96.0 GiB RAM
    * sut: 1 x, 0.25 CPU, 0.5 GiB RAM
  * load_durability: relaxed
  * eval_parameters
    * code:1798651345
    * BEXHOMA_WORKERS:3

### Ingestion
* DorisCluster-1: 4 of 4 units ok

### SUT Container Restarts
* bexhoma-sut-doriscluster-1-1798651345-667c9d458d-27z7l: 0
* bx-fe-doc-1-1798651345-0: 0
* bx-w-doc-1-1798651345-0: 0
* bx-w-doc-1-1798651345-1: 0
* bx-w-doc-1-1798651345-2: 0

### Workflow

#### Actual

* DBMS DorisCluster-1 - Experiment 1 Client 1: clickbench (1 pods)

#### Planned

* DBMS DorisCluster-1 - Experiment 1 Client 1: clickbench (1 pods)

### Loading

#### Per Run

| DBMS             |   experiment_run |   SF |   time_load |   time_preload |   time_generate |   time_ingest |   time_postload |   loading_pods |   threads | tenant_id   | type_tenants   |   num_tenants | vol_tenants   |   Throughput [SF/h] | loading_inherited   |
|:-----------------|-----------------:|-----:|------------:|---------------:|----------------:|--------------:|----------------:|---------------:|----------:|:------------|:---------------|--------------:|:--------------|--------------------:|:--------------------|
| DorisCluster-1-1 |                1 |    1 |      284.00 |           8.00 |            1.00 |        269.00 |            6.00 |              4 |         0 |             | None           |             0 | False         |               12.68 | False               |

### Benchmarking

#### Phase Factors

| phase              | configuration   |
|:-------------------|:----------------|
| doriscluster-1-1-1 | DorisCluster-1  |

One row per phase, with only the setup that differs between phases; everything else is the same for all phases. Columns are named as in the connection parameters: `pods` is the number of benchmarker pods of the phase, `host_requests_*`/`host_limits_*` are the SUT's resources, `arg_*` its DBMS arguments.

#### Per Connection

| connection             | phase              | job                  |   experiment_run |   client |   benchmark_run |   child |   SF |   num_of_queries |   num_of_executions |   time [s] |   Geo Times [s] |   Power@Size [~Q/h] |   Throughput@Size |   tenant_id |
|:-----------------------|:-------------------|:---------------------|-----------------:|---------:|----------------:|--------:|-----:|-----------------:|--------------------:|-----------:|----------------:|--------------------:|------------------:|------------:|
| doriscluster-1-1-1-1-1 | doriscluster-1-1-1 | doriscluster-1-1-1-1 |                1 |        1 |               1 |       1 | 1.00 |               43 |                  43 |         41 |            0.38 |             9458.26 |           3775.61 |          -1 |

#### Per Phase

| DBMS               | phase              |   experiment_run |   client |   benchmark_run |   pod_count |   SF |   num_of_queries |   num_of_executions |   time [s] |   Geo Times [s] |   Power@Size [~Q/h] |   Throughput@Size |   tenant_id |
|:-------------------|:-------------------|-----------------:|---------:|----------------:|------------:|-----:|-----------------:|--------------------:|-----------:|----------------:|--------------------:|------------------:|------------:|
| doriscluster-1-1-1 | doriscluster-1-1-1 |                1 |        1 |               1 |           1 | 1.00 |               43 |                  43 |         41 |            0.38 |             9458.26 |           3775.61 |          -1 |

#### Query Completion per Phase

| phase              |   pods | Q1 (ClickBench Q0)   | Q2 (ClickBench Q1)   | Q3 (ClickBench Q2)   | Q4 (ClickBench Q3)   | Q5 (ClickBench Q4)   | Q6 (ClickBench Q5)   | Q7 (ClickBench Q6)   | Q8 (ClickBench Q7)   | Q9 (ClickBench Q8)   | Q10 (ClickBench Q9)   | Q11 (ClickBench Q10)   | Q12 (ClickBench Q11)   | Q13 (ClickBench Q12)   | Q14 (ClickBench Q13)   | Q15 (ClickBench Q14)   | Q16 (ClickBench Q15)   | Q17 (ClickBench Q16)   | Q18 (ClickBench Q17)   | Q19 (ClickBench Q18)   | Q20 (ClickBench Q19)   | Q21 (ClickBench Q20)   | Q22 (ClickBench Q21)   | Q23 (ClickBench Q22)   | Q24 (ClickBench Q23)   | Q25 (ClickBench Q24)   | Q26 (ClickBench Q25)   | Q27 (ClickBench Q26)   | Q28 (ClickBench Q27)   | Q29 (ClickBench Q28)   | Q30 (ClickBench Q29)   | Q31 (ClickBench Q30)   | Q32 (ClickBench Q31)   | Q33 (ClickBench Q32)   | Q34 (ClickBench Q33)   | Q35 (ClickBench Q34)   | Q36 (ClickBench Q35)   | Q37 (ClickBench Q36)   | Q38 (ClickBench Q37)   | Q39 (ClickBench Q38)   | Q40 (ClickBench Q39)   | Q41 (ClickBench Q40)   | Q42 (ClickBench Q41)   | Q43 (ClickBench Q42)   | complete   |
|:-------------------|-------:|:---------------------|:---------------------|:---------------------|:---------------------|:---------------------|:---------------------|:---------------------|:---------------------|:---------------------|:----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------|
| doriscluster-1-1-1 |      1 | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                   | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | yes        |

Pods that completed each query, out of the pods the phase ran (`completed/pods`). Counted per phase, so a failure in one phase does not change another phase's row. `complete` = every pod completed every active query.

### ClickBench Runs [s]

| connection             |   queries run 1 |   run 1 sum [s] |   run 1 geo [s] |
|:-----------------------|----------------:|----------------:|----------------:|
| doriscluster-1-1-1-1-1 |              43 |          35.300 |           0.381 |

Run 1 = first run of each query; the queries ran fewer than three times (-xqr), so there is no hot run. No caches are dropped before run 1. Sum and geometric mean over the queries with a value; `queries` counts them.

### ClickBench Runs per Query [s]

| Queries              |   doriscluster-1-1-1-1-1 run 1 |
|:---------------------|-------------------------------:|
| Q1 (ClickBench Q0)   |                          0.128 |
| Q2 (ClickBench Q1)   |                          0.070 |
| Q3 (ClickBench Q2)   |                          0.113 |
| Q4 (ClickBench Q3)   |                          0.155 |
| Q5 (ClickBench Q4)   |                          0.241 |
| Q6 (ClickBench Q5)   |                          0.855 |
| Q7 (ClickBench Q6)   |                          0.054 |
| Q8 (ClickBench Q7)   |                          0.126 |
| Q9 (ClickBench Q8)   |                          0.460 |
| Q10 (ClickBench Q9)  |                          0.658 |
| Q11 (ClickBench Q10) |                          0.183 |
| Q12 (ClickBench Q11) |                          0.231 |
| Q13 (ClickBench Q12) |                          0.700 |
| Q14 (ClickBench Q13) |                          0.816 |
| Q15 (ClickBench Q14) |                          0.836 |
| Q16 (ClickBench Q15) |                          0.281 |
| Q17 (ClickBench Q16) |                          0.764 |
| Q18 (ClickBench Q17) |                          0.134 |
| Q19 (ClickBench Q18) |                          1.140 |
| Q20 (ClickBench Q19) |                          0.018 |
| Q21 (ClickBench Q20) |                          0.779 |
| Q22 (ClickBench Q21) |                          0.399 |
| Q23 (ClickBench Q22) |                          1.165 |
| Q24 (ClickBench Q23) |                          0.473 |
| Q25 (ClickBench Q24) |                          0.135 |
| Q26 (ClickBench Q25) |                          0.176 |
| Q27 (ClickBench Q26) |                          0.140 |
| Q28 (ClickBench Q27) |                          1.273 |
| Q29 (ClickBench Q28) |                          4.914 |
| Q30 (ClickBench Q29) |                          0.075 |
| Q31 (ClickBench Q30) |                          0.608 |
| Q32 (ClickBench Q31) |                          0.860 |
| Q33 (ClickBench Q32) |                          5.351 |
| Q34 (ClickBench Q33) |                          4.392 |
| Q35 (ClickBench Q34) |                          3.960 |
| Q36 (ClickBench Q35) |                          0.607 |
| Q37 (ClickBench Q36) |                          0.246 |
| Q38 (ClickBench Q37) |                          0.267 |
| Q39 (ClickBench Q38) |                          0.206 |
| Q40 (ClickBench Q39) |                          0.427 |
| Q41 (ClickBench Q40) |                          0.275 |
| Q42 (ClickBench Q41) |                          0.256 |
| Q43 (ClickBench Q42) |                          0.349 |

### Latency of Timer Execution [ms]
| Queries              |   doriscluster-1-1-1-1-1 |
|:---------------------|-------------------------:|
| Q1 (ClickBench Q0)   |                   128.46 |
| Q2 (ClickBench Q1)   |                    70.03 |
| Q3 (ClickBench Q2)   |                   112.51 |
| Q4 (ClickBench Q3)   |                   155.45 |
| Q5 (ClickBench Q4)   |                   240.66 |
| Q6 (ClickBench Q5)   |                   854.94 |
| Q7 (ClickBench Q6)   |                    54.06 |
| Q8 (ClickBench Q7)   |                   125.66 |
| Q9 (ClickBench Q8)   |                   459.80 |
| Q10 (ClickBench Q9)  |                   657.62 |
| Q11 (ClickBench Q10) |                   183.15 |
| Q12 (ClickBench Q11) |                   231.36 |
| Q13 (ClickBench Q12) |                   700.14 |
| Q14 (ClickBench Q13) |                   815.91 |
| Q15 (ClickBench Q14) |                   836.31 |
| Q16 (ClickBench Q15) |                   281.22 |
| Q17 (ClickBench Q16) |                   764.43 |
| Q18 (ClickBench Q17) |                   134.43 |
| Q19 (ClickBench Q18) |                  1140.29 |
| Q20 (ClickBench Q19) |                    18.36 |
| Q21 (ClickBench Q20) |                   779.44 |
| Q22 (ClickBench Q21) |                   398.55 |
| Q23 (ClickBench Q22) |                  1165.44 |
| Q24 (ClickBench Q23) |                   472.63 |
| Q25 (ClickBench Q24) |                   135.45 |
| Q26 (ClickBench Q25) |                   176.08 |
| Q27 (ClickBench Q26) |                   139.94 |
| Q28 (ClickBench Q27) |                  1273.50 |
| Q29 (ClickBench Q28) |                  4914.40 |
| Q30 (ClickBench Q29) |                    74.80 |
| Q31 (ClickBench Q30) |                   607.57 |
| Q32 (ClickBench Q31) |                   860.33 |
| Q33 (ClickBench Q32) |                  5351.17 |
| Q34 (ClickBench Q33) |                  4391.71 |
| Q35 (ClickBench Q34) |                  3960.36 |
| Q36 (ClickBench Q35) |                   606.98 |
| Q37 (ClickBench Q36) |                   245.82 |
| Q38 (ClickBench Q37) |                   267.18 |
| Q39 (ClickBench Q38) |                   206.08 |
| Q40 (ClickBench Q39) |                   427.30 |
| Q41 (ClickBench Q40) |                   275.23 |
| Q42 (ClickBench Q41) |                   255.74 |
| Q43 (ClickBench Q42) |                   349.37 |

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
