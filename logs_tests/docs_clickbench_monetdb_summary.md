## Show Summary

### Workload
ClickBench Queries (hits (all rows))
* Type: clickbench
* Duration: 3514s 
* Code: 1796915748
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
  * disk:1191023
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
    * code:1796915748

### Ingestion
* MonetDB-1: 4 of 4 units ok

### SUT Container Restarts
* bexhoma-sut-monetdb-1-1796915748-7578bfcc6-hf7pq: 0

### Workflow

#### Actual

* DBMS MonetDB-1 - Experiment 1 Client 1: clickbench (1 pods)

#### Planned

* DBMS MonetDB-1 - Experiment 1 Client 1: clickbench (1 pods)

### Loading

#### Per Run

| DBMS        |   experiment_run |   SF |   time_load |   time_preload |   time_generate |   time_ingest |   time_postload |   loading_pods |   threads | tenant_id   | type_tenants   |   num_tenants | vol_tenants   |   Throughput [SF/h] | loading_inherited   |
|:------------|-----------------:|-----:|------------:|---------------:|----------------:|--------------:|----------------:|---------------:|----------:|:------------|:---------------|--------------:|:--------------|--------------------:|:--------------------|
| MonetDB-1-1 |                1 |    1 |     3048.00 |           2.00 |            8.00 |       2850.00 |            1.00 |              4 |         0 |             | None           |             0 | False         |                1.18 | False               |

### Benchmarking

#### Per Connection

| connection        | phase         | job             |   experiment_run |   client |   benchmark_run |   child |   SF |   num_of_queries |   num_of_executions |   time [s] |   Geo Times [s] |   Power@Size [~Q/h] |   Throughput@Size |   tenant_id |
|:------------------|:--------------|:----------------|-----------------:|---------:|----------------:|--------:|-----:|-----------------:|--------------------:|-----------:|----------------:|--------------------:|------------------:|------------:|
| monetdb-1-1-1-1-1 | monetdb-1-1-1 | monetdb-1-1-1-1 |                1 |        1 |               1 |       1 | 1.00 |               43 |                  43 |        260 |            1.80 |             2003.49 |            595.38 |          -1 |

#### Per Phase

| DBMS          | phase         |   experiment_run |   client |   benchmark_run |   pod_count |   SF |   num_of_queries |   num_of_executions |   time [s] |   Geo Times [s] |   Power@Size [~Q/h] |   Throughput@Size |   tenant_id |
|:--------------|:--------------|-----------------:|---------:|----------------:|------------:|-----:|-----------------:|--------------------:|-----------:|----------------:|--------------------:|------------------:|------------:|
| monetdb-1-1-1 | monetdb-1-1-1 |                1 |        1 |               1 |           1 | 1.00 |               43 |                  43 |        260 |            1.80 |             2003.49 |            595.38 |          -1 |

#### Query Completion per Phase

| phase         |   pods | Q1 (ClickBench Q0)   | Q2 (ClickBench Q1)   | Q3 (ClickBench Q2)   | Q4 (ClickBench Q3)   | Q5 (ClickBench Q4)   | Q6 (ClickBench Q5)   | Q7 (ClickBench Q6)   | Q8 (ClickBench Q7)   | Q9 (ClickBench Q8)   | Q10 (ClickBench Q9)   | Q11 (ClickBench Q10)   | Q12 (ClickBench Q11)   | Q13 (ClickBench Q12)   | Q14 (ClickBench Q13)   | Q15 (ClickBench Q14)   | Q16 (ClickBench Q15)   | Q17 (ClickBench Q16)   | Q18 (ClickBench Q17)   | Q19 (ClickBench Q18)   | Q20 (ClickBench Q19)   | Q21 (ClickBench Q20)   | Q22 (ClickBench Q21)   | Q23 (ClickBench Q22)   | Q24 (ClickBench Q23)   | Q25 (ClickBench Q24)   | Q26 (ClickBench Q25)   | Q27 (ClickBench Q26)   | Q28 (ClickBench Q27)   | Q29 (ClickBench Q28)   | Q30 (ClickBench Q29)   | Q31 (ClickBench Q30)   | Q32 (ClickBench Q31)   | Q33 (ClickBench Q32)   | Q34 (ClickBench Q33)   | Q35 (ClickBench Q34)   | Q36 (ClickBench Q35)   | Q37 (ClickBench Q36)   | Q38 (ClickBench Q37)   | Q39 (ClickBench Q38)   | Q40 (ClickBench Q39)   | Q41 (ClickBench Q40)   | Q42 (ClickBench Q41)   | Q43 (ClickBench Q42)   | complete   |
|:--------------|-------:|:---------------------|:---------------------|:---------------------|:---------------------|:---------------------|:---------------------|:---------------------|:---------------------|:---------------------|:----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------|
| monetdb-1-1-1 |      1 | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                   | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | yes        |

Pods that completed each query, out of the pods the phase ran (`completed/pods`). Counted per phase, so a failure in one phase does not change another phase's row. `complete` = every pod completed every active query.

### ClickBench Runs [s]

| connection        |   queries run 1 |   run 1 sum [s] |   run 1 geo [s] |
|:------------------|----------------:|----------------:|----------------:|
| monetdb-1-1-1-1-1 |              43 |         254.624 |           1.797 |

Run 1 = first run of each query; the queries ran fewer than three times (-xqr), so there is no hot run. No caches are dropped before run 1. Sum and geometric mean over the queries with a value; `queries` counts them.

### ClickBench Runs per Query [s]

| Queries              |   monetdb-1-1-1-1-1 run 1 |
|:---------------------|--------------------------:|
| Q1 (ClickBench Q0)   |                     0.075 |
| Q2 (ClickBench Q1)   |                     0.203 |
| Q3 (ClickBench Q2)   |                     0.270 |
| Q4 (ClickBench Q3)   |                     0.088 |
| Q5 (ClickBench Q4)   |                     4.031 |
| Q6 (ClickBench Q5)   |                     4.583 |
| Q7 (ClickBench Q6)   |                     0.075 |
| Q8 (ClickBench Q7)   |                     0.338 |
| Q9 (ClickBench Q8)   |                     3.710 |
| Q10 (ClickBench Q9)  |                     6.049 |
| Q11 (ClickBench Q10) |                     0.522 |
| Q12 (ClickBench Q11) |                     0.691 |
| Q13 (ClickBench Q12) |                     2.844 |
| Q14 (ClickBench Q13) |                     6.409 |
| Q15 (ClickBench Q14) |                     2.932 |
| Q16 (ClickBench Q15) |                     2.159 |
| Q17 (ClickBench Q16) |                     7.451 |
| Q18 (ClickBench Q17) |                     7.268 |
| Q19 (ClickBench Q18) |                    14.441 |
| Q20 (ClickBench Q19) |                     0.174 |
| Q21 (ClickBench Q20) |                     1.616 |
| Q22 (ClickBench Q21) |                     0.662 |
| Q23 (ClickBench Q22) |                     0.739 |
| Q24 (ClickBench Q23) |                    45.413 |
| Q25 (ClickBench Q24) |                     0.499 |
| Q26 (ClickBench Q25) |                     0.412 |
| Q27 (ClickBench Q26) |                     0.405 |
| Q28 (ClickBench Q27) |                     4.326 |
| Q29 (ClickBench Q28) |                    27.070 |
| Q30 (ClickBench Q29) |                    19.187 |
| Q31 (ClickBench Q30) |                     2.300 |
| Q32 (ClickBench Q31) |                     2.490 |
| Q33 (ClickBench Q32) |                    16.995 |
| Q34 (ClickBench Q33) |                    27.121 |
| Q35 (ClickBench Q34) |                    25.531 |
| Q36 (ClickBench Q35) |                     7.976 |
| Q37 (ClickBench Q36) |                     0.913 |
| Q38 (ClickBench Q37) |                     0.875 |
| Q39 (ClickBench Q38) |                     0.858 |
| Q40 (ClickBench Q39) |                     2.070 |
| Q41 (ClickBench Q40) |                     0.994 |
| Q42 (ClickBench Q41) |                     1.174 |
| Q43 (ClickBench Q42) |                     0.683 |

### Latency of Timer Execution [ms]
| Queries              |   monetdb-1-1-1-1-1 |
|:---------------------|--------------------:|
| Q1 (ClickBench Q0)   |               74.53 |
| Q2 (ClickBench Q1)   |              203.06 |
| Q3 (ClickBench Q2)   |              269.71 |
| Q4 (ClickBench Q3)   |               88.20 |
| Q5 (ClickBench Q4)   |             4031.39 |
| Q6 (ClickBench Q5)   |             4582.93 |
| Q7 (ClickBench Q6)   |               75.19 |
| Q8 (ClickBench Q7)   |              337.52 |
| Q9 (ClickBench Q8)   |             3710.21 |
| Q10 (ClickBench Q9)  |             6049.38 |
| Q11 (ClickBench Q10) |              521.75 |
| Q12 (ClickBench Q11) |              691.33 |
| Q13 (ClickBench Q12) |             2843.76 |
| Q14 (ClickBench Q13) |             6409.21 |
| Q15 (ClickBench Q14) |             2932.01 |
| Q16 (ClickBench Q15) |             2158.64 |
| Q17 (ClickBench Q16) |             7450.89 |
| Q18 (ClickBench Q17) |             7267.98 |
| Q19 (ClickBench Q18) |            14440.90 |
| Q20 (ClickBench Q19) |              174.27 |
| Q21 (ClickBench Q20) |             1616.24 |
| Q22 (ClickBench Q21) |              661.90 |
| Q23 (ClickBench Q22) |              739.40 |
| Q24 (ClickBench Q23) |            45413.08 |
| Q25 (ClickBench Q24) |              498.52 |
| Q26 (ClickBench Q25) |              411.90 |
| Q27 (ClickBench Q26) |              405.48 |
| Q28 (ClickBench Q27) |             4326.06 |
| Q29 (ClickBench Q28) |            27069.63 |
| Q30 (ClickBench Q29) |            19186.72 |
| Q31 (ClickBench Q30) |             2299.92 |
| Q32 (ClickBench Q31) |             2490.41 |
| Q33 (ClickBench Q32) |            16995.25 |
| Q34 (ClickBench Q33) |            27120.95 |
| Q35 (ClickBench Q34) |            25531.14 |
| Q36 (ClickBench Q35) |             7975.58 |
| Q37 (ClickBench Q36) |              913.47 |
| Q38 (ClickBench Q37) |              875.07 |
| Q39 (ClickBench Q38) |              858.12 |
| Q40 (ClickBench Q39) |             2069.83 |
| Q41 (ClickBench Q40) |              994.44 |
| Q42 (ClickBench Q41) |             1174.31 |
| Q43 (ClickBench Q42) |              683.34 |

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
