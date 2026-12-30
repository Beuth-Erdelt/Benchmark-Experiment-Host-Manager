## Show Summary

### Workload
ClickBench Queries (hits (all rows))
* Type: clickbench
* Duration: 829s 
* Code: 1798650639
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
  * Experiment is limited to DBMS ['Doris'].
  * Import is handled by 4 processes (pods).
  * Loading is fixed to cl-worker38.
  * Benchmarking is fixed to cl-worker38.
  * SUT is fixed to cl-worker36.
  * Database uses ephemeral storage of size 100Gi.
  * Loading is tested with [1] threads, split into [4] pods.
  * Benchmarking is tested with [1] threads, split into [1] pods.
  * Benchmarking is run as [1] times the number of benchmarking pods.
  * Experiment is run once.
  * Maximum DBMS per experiment is 1.
  * Experiment is stopped and removed from the cluster at the first failed test (-ff).
  * Loading is not checked for idleness: that needs monitoring (-m or -mc).
  * SUT requests 16 CPU and 32Gi RAM. CPU limit is 16. RAM limit is 32Gi.

### Connections
* doris-1-1-1-1-1 uses docker image apache/doris:all-in-one-4.1.5
  * RAM:2164173156352
  * CPU:INTEL(R) XEON(R) PLATINUM 8570
  * Cores:224
  * host:6.8.0-147-generic
  * node:cl-worker36
  * disk:791876
  * datadisk:29998
  * cpu_list:0-223
  * requests_cpu:16
  * requests_memory:32Gi
  * limits_cpu:16
  * limits_memory:32Gi
  * resources_total: 16.0 CPU, 32.0 GiB RAM requested in 1 pods
    * sut: 1 x, 16.0 CPU, 32.0 GiB RAM
  * load_durability: relaxed
  * eval_parameters
    * code:1798650639

### Ingestion
* Doris-1: 4 of 4 units ok

### SUT Container Restarts
* bexhoma-sut-doris-1-1798650639-65d5fdc4b9-bbqpc: 0

### Workflow

#### Actual

* DBMS Doris-1 - Experiment 1 Client 1: clickbench (1 pods)

#### Planned

* DBMS Doris-1 - Experiment 1 Client 1: clickbench (1 pods)

### Loading

#### Per Run

| DBMS      |   experiment_run |   SF |   time_load |   time_preload |   time_generate |   time_ingest |   time_postload |   loading_pods |   threads | tenant_id   | type_tenants   |   num_tenants | vol_tenants   |   Throughput [SF/h] | loading_inherited   |
|:----------|-----------------:|-----:|------------:|---------------:|----------------:|--------------:|----------------:|---------------:|----------:|:------------|:---------------|--------------:|:--------------|--------------------:|:--------------------|
| Doris-1-1 |                1 |    1 |      226.00 |           6.00 |            1.00 |        209.00 |           10.00 |              4 |         0 |             | None           |             0 | False         |               15.93 | False               |

### Benchmarking

#### Phase Factors

| phase       | configuration   |
|:------------|:----------------|
| doris-1-1-1 | Doris-1         |

One row per phase, with only the setup that differs between phases; everything else is the same for all phases. Columns are named as in the connection parameters: `pods` is the number of benchmarker pods of the phase, `host_requests_*`/`host_limits_*` are the SUT's resources, `arg_*` its DBMS arguments.

#### Per Connection

| connection      | phase       | job           |   experiment_run |   client |   benchmark_run |   child |   SF |   num_of_queries |   num_of_executions |   time [s] |   Geo Times [s] |   Power@Size [~Q/h] |   Throughput@Size |   tenant_id |
|:----------------|:------------|:--------------|-----------------:|---------:|----------------:|--------:|-----:|-----------------:|--------------------:|-----------:|----------------:|--------------------:|------------------:|------------:|
| doris-1-1-1-1-1 | doris-1-1-1 | doris-1-1-1-1 |                1 |        1 |               1 |       1 | 1.00 |               43 |                  43 |         69 |            0.37 |            10065.30 |           2243.48 |          -1 |

#### Per Phase

| DBMS        | phase       |   experiment_run |   client |   benchmark_run |   pod_count |   SF |   num_of_queries |   num_of_executions |   time [s] |   Geo Times [s] |   Power@Size [~Q/h] |   Throughput@Size |   tenant_id |
|:------------|:------------|-----------------:|---------:|----------------:|------------:|-----:|-----------------:|--------------------:|-----------:|----------------:|--------------------:|------------------:|------------:|
| doris-1-1-1 | doris-1-1-1 |                1 |        1 |               1 |           1 | 1.00 |               43 |                  43 |         69 |            0.37 |            10065.30 |           2243.48 |          -1 |

#### Query Completion per Phase

| phase       |   pods | Q1 (ClickBench Q0)   | Q2 (ClickBench Q1)   | Q3 (ClickBench Q2)   | Q4 (ClickBench Q3)   | Q5 (ClickBench Q4)   | Q6 (ClickBench Q5)   | Q7 (ClickBench Q6)   | Q8 (ClickBench Q7)   | Q9 (ClickBench Q8)   | Q10 (ClickBench Q9)   | Q11 (ClickBench Q10)   | Q12 (ClickBench Q11)   | Q13 (ClickBench Q12)   | Q14 (ClickBench Q13)   | Q15 (ClickBench Q14)   | Q16 (ClickBench Q15)   | Q17 (ClickBench Q16)   | Q18 (ClickBench Q17)   | Q19 (ClickBench Q18)   | Q20 (ClickBench Q19)   | Q21 (ClickBench Q20)   | Q22 (ClickBench Q21)   | Q23 (ClickBench Q22)   | Q24 (ClickBench Q23)   | Q25 (ClickBench Q24)   | Q26 (ClickBench Q25)   | Q27 (ClickBench Q26)   | Q28 (ClickBench Q27)   | Q29 (ClickBench Q28)   | Q30 (ClickBench Q29)   | Q31 (ClickBench Q30)   | Q32 (ClickBench Q31)   | Q33 (ClickBench Q32)   | Q34 (ClickBench Q33)   | Q35 (ClickBench Q34)   | Q36 (ClickBench Q35)   | Q37 (ClickBench Q36)   | Q38 (ClickBench Q37)   | Q39 (ClickBench Q38)   | Q40 (ClickBench Q39)   | Q41 (ClickBench Q40)   | Q42 (ClickBench Q41)   | Q43 (ClickBench Q42)   | complete   |
|:------------|-------:|:---------------------|:---------------------|:---------------------|:---------------------|:---------------------|:---------------------|:---------------------|:---------------------|:---------------------|:----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------|
| doris-1-1-1 |      1 | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                   | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | yes        |

Pods that completed each query, out of the pods the phase ran (`completed/pods`). Counted per phase, so a failure in one phase does not change another phase's row. `complete` = every pod completed every active query.

### ClickBench Runs [s]

| connection      |   queries run 1 |   run 1 sum [s] |   run 1 geo [s] |
|:----------------|----------------:|----------------:|----------------:|
| doris-1-1-1-1-1 |              43 |          64.447 |           0.358 |

Run 1 = first run of each query; the queries ran fewer than three times (-xqr), so there is no hot run. No caches are dropped before run 1. Sum and geometric mean over the queries with a value; `queries` counts them.

### ClickBench Runs per Query [s]

| Queries              |   doris-1-1-1-1-1 run 1 |
|:---------------------|------------------------:|
| Q1 (ClickBench Q0)   |                   0.050 |
| Q2 (ClickBench Q1)   |                   0.060 |
| Q3 (ClickBench Q2)   |                   0.079 |
| Q4 (ClickBench Q3)   |                   0.240 |
| Q5 (ClickBench Q4)   |                   0.081 |
| Q6 (ClickBench Q5)   |                   0.917 |
| Q7 (ClickBench Q6)   |                   0.005 |
| Q8 (ClickBench Q7)   |                   0.045 |
| Q9 (ClickBench Q8)   |                   0.450 |
| Q10 (ClickBench Q9)  |                   0.757 |
| Q11 (ClickBench Q10) |                   0.168 |
| Q12 (ClickBench Q11) |                   0.117 |
| Q13 (ClickBench Q12) |                   0.443 |
| Q14 (ClickBench Q13) |                   1.036 |
| Q15 (ClickBench Q14) |                   0.551 |
| Q16 (ClickBench Q15) |                   0.249 |
| Q17 (ClickBench Q16) |                   1.311 |
| Q18 (ClickBench Q17) |                   0.150 |
| Q19 (ClickBench Q18) |                   2.461 |
| Q20 (ClickBench Q19) |                   0.026 |
| Q21 (ClickBench Q20) |                   2.788 |
| Q22 (ClickBench Q21) |                   2.470 |
| Q23 (ClickBench Q22) |                   5.390 |
| Q24 (ClickBench Q23) |                   0.912 |
| Q25 (ClickBench Q24) |                   0.191 |
| Q26 (ClickBench Q25) |                   0.179 |
| Q27 (ClickBench Q26) |                   0.286 |
| Q28 (ClickBench Q27) |                   3.180 |
| Q29 (ClickBench Q28) |                  11.122 |
| Q30 (ClickBench Q29) |                   0.080 |
| Q31 (ClickBench Q30) |                   0.929 |
| Q32 (ClickBench Q31) |                   1.046 |
| Q33 (ClickBench Q32) |                   6.570 |
| Q34 (ClickBench Q33) |                   6.330 |
| Q35 (ClickBench Q34) |                  12.300 |
| Q36 (ClickBench Q35) |                   0.669 |
| Q37 (ClickBench Q36) |                   0.239 |
| Q38 (ClickBench Q37) |                   0.062 |
| Q39 (ClickBench Q38) |                   0.054 |
| Q40 (ClickBench Q39) |                   0.284 |
| Q41 (ClickBench Q40) |                   0.065 |
| Q42 (ClickBench Q41) |                   0.054 |
| Q43 (ClickBench Q42) |                   0.050 |

### Latency of Timer Execution [ms]
| Queries              |   doris-1-1-1-1-1 |
|:---------------------|------------------:|
| Q1 (ClickBench Q0)   |             49.76 |
| Q2 (ClickBench Q1)   |             60.17 |
| Q3 (ClickBench Q2)   |             79.37 |
| Q4 (ClickBench Q3)   |            240.33 |
| Q5 (ClickBench Q4)   |             80.67 |
| Q6 (ClickBench Q5)   |            917.05 |
| Q7 (ClickBench Q6)   |              4.98 |
| Q8 (ClickBench Q7)   |             44.68 |
| Q9 (ClickBench Q8)   |            450.45 |
| Q10 (ClickBench Q9)  |            757.02 |
| Q11 (ClickBench Q10) |            168.05 |
| Q12 (ClickBench Q11) |            117.11 |
| Q13 (ClickBench Q12) |            442.59 |
| Q14 (ClickBench Q13) |           1036.18 |
| Q15 (ClickBench Q14) |            550.73 |
| Q16 (ClickBench Q15) |            249.34 |
| Q17 (ClickBench Q16) |           1310.89 |
| Q18 (ClickBench Q17) |            150.48 |
| Q19 (ClickBench Q18) |           2461.09 |
| Q20 (ClickBench Q19) |             26.36 |
| Q21 (ClickBench Q20) |           2788.10 |
| Q22 (ClickBench Q21) |           2469.62 |
| Q23 (ClickBench Q22) |           5389.62 |
| Q24 (ClickBench Q23) |            911.73 |
| Q25 (ClickBench Q24) |            190.93 |
| Q26 (ClickBench Q25) |            179.39 |
| Q27 (ClickBench Q26) |            286.50 |
| Q28 (ClickBench Q27) |           3179.67 |
| Q29 (ClickBench Q28) |          11121.92 |
| Q30 (ClickBench Q29) |             80.20 |
| Q31 (ClickBench Q30) |            929.20 |
| Q32 (ClickBench Q31) |           1046.36 |
| Q33 (ClickBench Q32) |           6570.42 |
| Q34 (ClickBench Q33) |           6329.57 |
| Q35 (ClickBench Q34) |          12299.55 |
| Q36 (ClickBench Q35) |            669.33 |
| Q37 (ClickBench Q36) |            239.03 |
| Q38 (ClickBench Q37) |             61.82 |
| Q39 (ClickBench Q38) |             54.32 |
| Q40 (ClickBench Q39) |            283.61 |
| Q41 (ClickBench Q40) |             64.59 |
| Q42 (ClickBench Q41) |             54.26 |
| Q43 (ClickBench Q42) |             49.57 |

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
