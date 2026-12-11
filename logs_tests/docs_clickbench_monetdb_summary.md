## Show Summary

### Workload
ClickBench Queries (hits (all rows))
* Type: clickbench
* Duration: 3321s 
* Code: 1796840966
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
  * disk:1166963
  * datadisk:47261
  * cpu_list:0-223
  * requests_cpu:16
  * requests_memory:128Gi
  * limits_cpu:16
  * limits_memory:128Gi
  * resources_total: 16.0 CPU, 128.0 GiB RAM requested in 1 pods
    * sut: 1 x, 16.0 CPU, 128.0 GiB RAM
  * load_durability: relaxed
  * eval_parameters
    * code:1796840966

### Ingestion
* MonetDB-1: 4 of 4 units ok

### SUT Container Restarts
* bexhoma-sut-monetdb-1-1796840966-5f46bff748-bkbwf: 0

### Workflow

#### Actual

* DBMS MonetDB-1 - Experiment 1 Client 1: clickbench (1 pods)

#### Planned

* DBMS MonetDB-1 - Experiment 1 Client 1: clickbench (1 pods)

### Loading

#### Per Run

| DBMS        |   experiment_run |   SF |   time_load |   time_preload |   time_generate |   time_ingest |   time_postload |   loading_pods |   threads | tenant_id   | type_tenants   |   num_tenants | vol_tenants   |   Throughput [SF/h] | loading_inherited   |
|:------------|-----------------:|-----:|------------:|---------------:|----------------:|--------------:|----------------:|---------------:|----------:|:------------|:---------------|--------------:|:--------------|--------------------:|:--------------------|
| MonetDB-1-1 |                1 |    1 |     2844.00 |           2.00 |            3.00 |       2660.00 |            1.00 |              4 |         0 |             | None           |             0 | False         |                1.27 | False               |

### Benchmarking

#### Per Connection

| connection        | phase         | job             |   experiment_run |   client |   benchmark_run |   child |   SF |   num_of_queries |   num_of_executions |   time [s] |   Geo Times [s] |   Power@Size [~Q/h] |   Throughput@Size |   tenant_id |
|:------------------|:--------------|:----------------|-----------------:|---------:|----------------:|--------:|-----:|-----------------:|--------------------:|-----------:|----------------:|--------------------:|------------------:|------------:|
| monetdb-1-1-1-1-1 | monetdb-1-1-1 | monetdb-1-1-1-1 |                1 |        1 |               1 |       1 | 1.00 |               43 |                  43 |        259 |            1.87 |             1925.16 |            597.68 |          -1 |

#### Per Phase

| DBMS          | phase         |   experiment_run |   client |   benchmark_run |   pod_count |   SF |   num_of_queries |   num_of_executions |   time [s] |   Geo Times [s] |   Power@Size [~Q/h] |   Throughput@Size |   tenant_id |
|:--------------|:--------------|-----------------:|---------:|----------------:|------------:|-----:|-----------------:|--------------------:|-----------:|----------------:|--------------------:|------------------:|------------:|
| monetdb-1-1-1 | monetdb-1-1-1 |                1 |        1 |               1 |           1 | 1.00 |               43 |                  43 |        259 |            1.87 |             1925.16 |            597.68 |          -1 |

#### Query Completion per Phase

| phase         |   pods | Q1 (ClickBench Q0)   | Q2 (ClickBench Q1)   | Q3 (ClickBench Q2)   | Q4 (ClickBench Q3)   | Q5 (ClickBench Q4)   | Q6 (ClickBench Q5)   | Q7 (ClickBench Q6)   | Q8 (ClickBench Q7)   | Q9 (ClickBench Q8)   | Q10 (ClickBench Q9)   | Q11 (ClickBench Q10)   | Q12 (ClickBench Q11)   | Q13 (ClickBench Q12)   | Q14 (ClickBench Q13)   | Q15 (ClickBench Q14)   | Q16 (ClickBench Q15)   | Q17 (ClickBench Q16)   | Q18 (ClickBench Q17)   | Q19 (ClickBench Q18)   | Q20 (ClickBench Q19)   | Q21 (ClickBench Q20)   | Q22 (ClickBench Q21)   | Q23 (ClickBench Q22)   | Q24 (ClickBench Q23)   | Q25 (ClickBench Q24)   | Q26 (ClickBench Q25)   | Q27 (ClickBench Q26)   | Q28 (ClickBench Q27)   | Q29 (ClickBench Q28)   | Q30 (ClickBench Q29)   | Q31 (ClickBench Q30)   | Q32 (ClickBench Q31)   | Q33 (ClickBench Q32)   | Q34 (ClickBench Q33)   | Q35 (ClickBench Q34)   | Q36 (ClickBench Q35)   | Q37 (ClickBench Q36)   | Q38 (ClickBench Q37)   | Q39 (ClickBench Q38)   | Q40 (ClickBench Q39)   | Q41 (ClickBench Q40)   | Q42 (ClickBench Q41)   | Q43 (ClickBench Q42)   | complete   |
|:--------------|-------:|:---------------------|:---------------------|:---------------------|:---------------------|:---------------------|:---------------------|:---------------------|:---------------------|:---------------------|:----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------|
| monetdb-1-1-1 |      1 | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                   | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | yes        |

Pods that completed each query, out of the pods the phase ran (`completed/pods`). Counted per phase, so a failure in one phase does not change another phase's row. `complete` = every pod completed every active query.

### ClickBench Runs [s]

| connection        |   queries run 1 |   run 1 sum [s] |   run 1 geo [s] |
|:------------------|----------------:|----------------:|----------------:|
| monetdb-1-1-1-1-1 |              43 |         255.383 |           1.870 |

Run 1 = first run of each query; the queries ran fewer than three times (-xqr), so there is no hot run. No caches are dropped before run 1. Sum and geometric mean over the queries with a value; `queries` counts them.

### ClickBench Runs per Query [s]

| Queries              |   monetdb-1-1-1-1-1 run 1 |
|:---------------------|--------------------------:|
| Q1 (ClickBench Q0)   |                     0.056 |
| Q2 (ClickBench Q1)   |                     0.150 |
| Q3 (ClickBench Q2)   |                     0.221 |
| Q4 (ClickBench Q3)   |                     0.091 |
| Q5 (ClickBench Q4)   |                     3.609 |
| Q6 (ClickBench Q5)   |                     5.128 |
| Q7 (ClickBench Q6)   |                     0.071 |
| Q8 (ClickBench Q7)   |                     0.477 |
| Q9 (ClickBench Q8)   |                     3.696 |
| Q10 (ClickBench Q9)  |                     6.006 |
| Q11 (ClickBench Q10) |                     0.599 |
| Q12 (ClickBench Q11) |                     0.870 |
| Q13 (ClickBench Q12) |                     2.997 |
| Q14 (ClickBench Q13) |                     6.849 |
| Q15 (ClickBench Q14) |                     3.037 |
| Q16 (ClickBench Q15) |                     2.173 |
| Q17 (ClickBench Q16) |                     7.381 |
| Q18 (ClickBench Q17) |                     6.898 |
| Q19 (ClickBench Q18) |                    13.992 |
| Q20 (ClickBench Q19) |                     0.252 |
| Q21 (ClickBench Q20) |                     1.704 |
| Q22 (ClickBench Q21) |                     0.750 |
| Q23 (ClickBench Q22) |                     0.785 |
| Q24 (ClickBench Q23) |                    43.680 |
| Q25 (ClickBench Q24) |                     0.576 |
| Q26 (ClickBench Q25) |                     0.606 |
| Q27 (ClickBench Q26) |                     0.563 |
| Q28 (ClickBench Q27) |                     4.360 |
| Q29 (ClickBench Q28) |                    25.989 |
| Q30 (ClickBench Q29) |                    18.113 |
| Q31 (ClickBench Q30) |                     2.774 |
| Q32 (ClickBench Q31) |                     2.648 |
| Q33 (ClickBench Q32) |                    19.063 |
| Q34 (ClickBench Q33) |                    25.091 |
| Q35 (ClickBench Q34) |                    28.416 |
| Q36 (ClickBench Q35) |                     8.393 |
| Q37 (ClickBench Q36) |                     0.991 |
| Q38 (ClickBench Q37) |                     0.874 |
| Q39 (ClickBench Q38) |                     0.879 |
| Q40 (ClickBench Q39) |                     1.642 |
| Q41 (ClickBench Q40) |                     0.999 |
| Q42 (ClickBench Q41) |                     1.172 |
| Q43 (ClickBench Q42) |                     0.763 |

### Latency of Timer Execution [ms]
| Queries              |   monetdb-1-1-1-1-1 |
|:---------------------|--------------------:|
| Q1 (ClickBench Q0)   |               55.82 |
| Q2 (ClickBench Q1)   |              150.04 |
| Q3 (ClickBench Q2)   |              220.77 |
| Q4 (ClickBench Q3)   |               91.03 |
| Q5 (ClickBench Q4)   |             3609.26 |
| Q6 (ClickBench Q5)   |             5127.86 |
| Q7 (ClickBench Q6)   |               70.62 |
| Q8 (ClickBench Q7)   |              477.45 |
| Q9 (ClickBench Q8)   |             3695.79 |
| Q10 (ClickBench Q9)  |             6005.88 |
| Q11 (ClickBench Q10) |              599.35 |
| Q12 (ClickBench Q11) |              869.63 |
| Q13 (ClickBench Q12) |             2996.96 |
| Q14 (ClickBench Q13) |             6849.35 |
| Q15 (ClickBench Q14) |             3037.45 |
| Q16 (ClickBench Q15) |             2173.48 |
| Q17 (ClickBench Q16) |             7380.93 |
| Q18 (ClickBench Q17) |             6897.91 |
| Q19 (ClickBench Q18) |            13992.03 |
| Q20 (ClickBench Q19) |              251.67 |
| Q21 (ClickBench Q20) |             1703.57 |
| Q22 (ClickBench Q21) |              750.04 |
| Q23 (ClickBench Q22) |              785.21 |
| Q24 (ClickBench Q23) |            43680.05 |
| Q25 (ClickBench Q24) |              576.30 |
| Q26 (ClickBench Q25) |              605.93 |
| Q27 (ClickBench Q26) |              562.90 |
| Q28 (ClickBench Q27) |             4359.68 |
| Q29 (ClickBench Q28) |            25989.23 |
| Q30 (ClickBench Q29) |            18112.71 |
| Q31 (ClickBench Q30) |             2773.68 |
| Q32 (ClickBench Q31) |             2647.57 |
| Q33 (ClickBench Q32) |            19062.91 |
| Q34 (ClickBench Q33) |            25090.51 |
| Q35 (ClickBench Q34) |            28416.37 |
| Q36 (ClickBench Q35) |             8392.69 |
| Q37 (ClickBench Q36) |              991.48 |
| Q38 (ClickBench Q37) |              874.07 |
| Q39 (ClickBench Q38) |              879.46 |
| Q40 (ClickBench Q39) |             1641.60 |
| Q41 (ClickBench Q40) |              999.30 |
| Q42 (ClickBench Q41) |             1171.89 |
| Q43 (ClickBench Q42) |              762.85 |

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
