## Show Summary

### Workload
ClickBench Queries (hits (all rows))
* Type: clickbench
* Duration: 3607s 
* Code: 1796580788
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
  * Experiment is limited to DBMS ['MonetDB'].
  * Import is handled by 4 processes (pods).
  * Loading is fixed to cl-worker38.
  * Benchmarking is fixed to cl-worker38.
  * SUT is fixed to cl-worker36.
  * Database uses ephemeral storage of size 150Gi.
  * Loading is tested with [1] threads, split into [4] pods.
  * Benchmarking is tested with [1] threads, split into [1] pods.
  * Benchmarking is run as [1] times the number of benchmarking pods.
  * Experiment is run once.
  * Maximum DBMS across the whole cluster is 10.
  * Loading is not checked for idleness: that needs monitoring (-m or -mc).
  * SUT requests 16 CPU and 128Gi RAM. CPU limit is 16. RAM limit is 128Gi.

### Connections
* monetdb-1-1-1-1-1 uses docker image monetdb/monetdb:Dec2025-SP3
  * RAM:2164173156352
  * CPU:INTEL(R) XEON(R) PLATINUM 8570
  * Cores:224
  * host:6.8.0-147-generic
  * node:cl-worker36
  * disk:986585
  * datadisk:47452
  * cpu_list:0-223
  * requests_cpu:16
  * requests_memory:128Gi
  * limits_cpu:16
  * limits_memory:128Gi
  * resources_total: 16.0 CPU, 128.0 GiB RAM requested in 1 pods
    * sut: 1 x, 16.0 CPU, 128.0 GiB RAM
  * load_durability: relaxed
  * eval_parameters
    * code:1796580788

### Ingestion
* MonetDB-1: 4 of 4 units ok

### SUT Container Restarts
* bexhoma-sut-monetdb-1-1796580788-5cf597bf9b-ps27k: 0

### Workflow

#### Actual

* DBMS MonetDB-1 - Experiment 1 Client 1: clickbench (1 pods)

#### Planned

* DBMS MonetDB-1 - Experiment 1 Client 1: clickbench (1 pods)

### Loading

#### Per Run

| DBMS        |   experiment_run |   SF |   time_load |   time_preload |   time_generate |   time_ingest |   time_postload |   loading_pods |   threads | tenant_id   | type_tenants   |   num_tenants | vol_tenants   |   Throughput [SF/h] | loading_inherited   |
|:------------|-----------------:|-----:|------------:|---------------:|----------------:|--------------:|----------------:|---------------:|----------:|:------------|:---------------|--------------:|:--------------|--------------------:|:--------------------|
| MonetDB-1-1 |                1 |    1 |     3065.00 |           3.00 |            3.00 |       2890.00 |            3.00 |              4 |         0 |             | None           |             0 | False         |                1.17 | False               |

### Benchmarking

#### Per Connection

| connection        | phase         | job             |   experiment_run |   client |   benchmark_run |   child |   SF |   num_of_queries |   num_of_executions |   time [s] |   Geo Times [s] |   Power@Size [~Q/h] |   Throughput@Size |   tenant_id |
|:------------------|:--------------|:----------------|-----------------:|---------:|----------------:|--------:|-----:|-----------------:|--------------------:|-----------:|----------------:|--------------------:|------------------:|------------:|
| monetdb-1-1-1-1-1 | monetdb-1-1-1 | monetdb-1-1-1-1 |                1 |        1 |               1 |       1 | 1.00 |               43 |                  43 |        334 |            2.23 |             1615.57 |            463.47 |          -1 |

#### Per Phase

| DBMS          | phase         |   experiment_run |   client |   benchmark_run |   pod_count |   SF |   num_of_queries |   num_of_executions |   time [s] |   Geo Times [s] |   Power@Size [~Q/h] |   Throughput@Size |   tenant_id |
|:--------------|:--------------|-----------------:|---------:|----------------:|------------:|-----:|-----------------:|--------------------:|-----------:|----------------:|--------------------:|------------------:|------------:|
| monetdb-1-1-1 | monetdb-1-1-1 |                1 |        1 |               1 |           1 | 1.00 |               43 |                  43 |        334 |            2.23 |             1615.57 |            463.47 |          -1 |

#### Query Completion per Phase

| phase         |   pods | Q1 (ClickBench Q0)   | Q2 (ClickBench Q1)   | Q3 (ClickBench Q2)   | Q4 (ClickBench Q3)   | Q5 (ClickBench Q4)   | Q6 (ClickBench Q5)   | Q7 (ClickBench Q6)   | Q8 (ClickBench Q7)   | Q9 (ClickBench Q8)   | Q10 (ClickBench Q9)   | Q11 (ClickBench Q10)   | Q12 (ClickBench Q11)   | Q13 (ClickBench Q12)   | Q14 (ClickBench Q13)   | Q15 (ClickBench Q14)   | Q16 (ClickBench Q15)   | Q17 (ClickBench Q16)   | Q18 (ClickBench Q17)   | Q19 (ClickBench Q18)   | Q20 (ClickBench Q19)   | Q21 (ClickBench Q20)   | Q22 (ClickBench Q21)   | Q23 (ClickBench Q22)   | Q24 (ClickBench Q23)   | Q25 (ClickBench Q24)   | Q26 (ClickBench Q25)   | Q27 (ClickBench Q26)   | Q28 (ClickBench Q27)   | Q29 (ClickBench Q28)   | Q30 (ClickBench Q29)   | Q31 (ClickBench Q30)   | Q32 (ClickBench Q31)   | Q33 (ClickBench Q32)   | Q34 (ClickBench Q33)   | Q35 (ClickBench Q34)   | Q36 (ClickBench Q35)   | Q37 (ClickBench Q36)   | Q38 (ClickBench Q37)   | Q39 (ClickBench Q38)   | Q40 (ClickBench Q39)   | Q41 (ClickBench Q40)   | Q42 (ClickBench Q41)   | Q43 (ClickBench Q42)   | complete   |
|:--------------|-------:|:---------------------|:---------------------|:---------------------|:---------------------|:---------------------|:---------------------|:---------------------|:---------------------|:---------------------|:----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------|
| monetdb-1-1-1 |      1 | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                   | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | yes        |

Pods that completed each query, out of the pods the phase ran (`completed/pods`). Counted per phase, so a failure in one phase does not change another phase's row. `complete` = every pod completed every active query.

### ClickBench Runs [s]

| connection        |   queries run 1 |   run 1 sum [s] |   run 1 geo [s] |
|:------------------|----------------:|----------------:|----------------:|
| monetdb-1-1-1-1-1 |              43 |         327.378 |           2.228 |

Run 1 = first run of each query; the queries ran fewer than three times (-xqr), so there is no hot run. No caches are dropped before run 1. Sum and geometric mean over the queries with a value; `queries` counts them.

### ClickBench Runs per Query [s]

| Queries              |   monetdb-1-1-1-1-1 run 1 |
|:---------------------|--------------------------:|
| Q1 (ClickBench Q0)   |                     0.084 |
| Q2 (ClickBench Q1)   |                     0.220 |
| Q3 (ClickBench Q2)   |                     0.232 |
| Q4 (ClickBench Q3)   |                     0.088 |
| Q5 (ClickBench Q4)   |                     7.069 |
| Q6 (ClickBench Q5)   |                     7.397 |
| Q7 (ClickBench Q6)   |                     0.113 |
| Q8 (ClickBench Q7)   |                     0.323 |
| Q9 (ClickBench Q8)   |                     6.213 |
| Q10 (ClickBench Q9)  |                     9.896 |
| Q11 (ClickBench Q10) |                     0.544 |
| Q12 (ClickBench Q11) |                     0.897 |
| Q13 (ClickBench Q12) |                     5.667 |
| Q14 (ClickBench Q13) |                    11.352 |
| Q15 (ClickBench Q14) |                     5.402 |
| Q16 (ClickBench Q15) |                     4.821 |
| Q17 (ClickBench Q16) |                     9.403 |
| Q18 (ClickBench Q17) |                     7.400 |
| Q19 (ClickBench Q18) |                    14.224 |
| Q20 (ClickBench Q19) |                     0.101 |
| Q21 (ClickBench Q20) |                     1.415 |
| Q22 (ClickBench Q21) |                     0.736 |
| Q23 (ClickBench Q22) |                     0.773 |
| Q24 (ClickBench Q23) |                    42.826 |
| Q25 (ClickBench Q24) |                     0.650 |
| Q26 (ClickBench Q25) |                     0.401 |
| Q27 (ClickBench Q26) |                     0.486 |
| Q28 (ClickBench Q27) |                     4.808 |
| Q29 (ClickBench Q28) |                    29.772 |
| Q30 (ClickBench Q29) |                    17.961 |
| Q31 (ClickBench Q30) |                     4.001 |
| Q32 (ClickBench Q31) |                     5.688 |
| Q33 (ClickBench Q32) |                    32.275 |
| Q34 (ClickBench Q33) |                    36.385 |
| Q35 (ClickBench Q34) |                    33.405 |
| Q36 (ClickBench Q35) |                    16.409 |
| Q37 (ClickBench Q36) |                     0.928 |
| Q38 (ClickBench Q37) |                     0.809 |
| Q39 (ClickBench Q38) |                     0.975 |
| Q40 (ClickBench Q39) |                     2.117 |
| Q41 (ClickBench Q40) |                     1.305 |
| Q42 (ClickBench Q41) |                     1.137 |
| Q43 (ClickBench Q42) |                     0.669 |

### Latency of Timer Execution [ms]
| Queries              |   monetdb-1-1-1-1-1 |
|:---------------------|--------------------:|
| Q1 (ClickBench Q0)   |               84.23 |
| Q2 (ClickBench Q1)   |              220.30 |
| Q3 (ClickBench Q2)   |              232.48 |
| Q4 (ClickBench Q3)   |               88.23 |
| Q5 (ClickBench Q4)   |             7069.44 |
| Q6 (ClickBench Q5)   |             7397.46 |
| Q7 (ClickBench Q6)   |              112.68 |
| Q8 (ClickBench Q7)   |              322.85 |
| Q9 (ClickBench Q8)   |             6213.05 |
| Q10 (ClickBench Q9)  |             9895.96 |
| Q11 (ClickBench Q10) |              544.25 |
| Q12 (ClickBench Q11) |              896.52 |
| Q13 (ClickBench Q12) |             5667.34 |
| Q14 (ClickBench Q13) |            11351.72 |
| Q15 (ClickBench Q14) |             5401.75 |
| Q16 (ClickBench Q15) |             4821.27 |
| Q17 (ClickBench Q16) |             9402.97 |
| Q18 (ClickBench Q17) |             7400.02 |
| Q19 (ClickBench Q18) |            14223.85 |
| Q20 (ClickBench Q19) |              100.80 |
| Q21 (ClickBench Q20) |             1414.54 |
| Q22 (ClickBench Q21) |              735.69 |
| Q23 (ClickBench Q22) |              773.06 |
| Q24 (ClickBench Q23) |            42825.74 |
| Q25 (ClickBench Q24) |              649.70 |
| Q26 (ClickBench Q25) |              400.93 |
| Q27 (ClickBench Q26) |              486.27 |
| Q28 (ClickBench Q27) |             4807.78 |
| Q29 (ClickBench Q28) |            29771.79 |
| Q30 (ClickBench Q29) |            17961.18 |
| Q31 (ClickBench Q30) |             4000.56 |
| Q32 (ClickBench Q31) |             5687.97 |
| Q33 (ClickBench Q32) |            32274.74 |
| Q34 (ClickBench Q33) |            36384.90 |
| Q35 (ClickBench Q34) |            33405.06 |
| Q36 (ClickBench Q35) |            16409.28 |
| Q37 (ClickBench Q36) |              928.21 |
| Q38 (ClickBench Q37) |              809.29 |
| Q39 (ClickBench Q38) |              975.04 |
| Q40 (ClickBench Q39) |             2117.31 |
| Q41 (ClickBench Q40) |             1305.43 |
| Q42 (ClickBench Q41) |             1137.23 |
| Q43 (ClickBench Q42) |              668.64 |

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
