## Show Summary

### Workload
ClickBench Queries (hits (all rows))
* Type: clickbench
* Duration: 3408s 
* Code: 1796304563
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
  * Experiment uses bexhoma version 0.13.4.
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
  * disk:1077915
  * datadisk:50687
  * cpu_list:0-223
  * requests_cpu:16
  * requests_memory:128Gi
  * limits_cpu:16
  * limits_memory:128Gi
  * resources_total: 16.0 CPU, 128.0 GiB RAM requested in 1 pods
    * sut: 1 x, 16.0 CPU, 128.0 GiB RAM
  * load_durability: relaxed
  * eval_parameters
    * code:1796304563

### Ingestion
* MonetDB-1: 4 of 4 units ok

### SUT Container Restarts
* bexhoma-sut-monetdb-1-1796304563-7f66dc5fd8-47vbv: 0

### Workflow

#### Actual

* DBMS MonetDB-1 - Experiment 1 Client 1: clickbench (1 pods)

#### Planned

* DBMS MonetDB-1 - Experiment 1 Client 1: clickbench (1 pods)

### Loading

#### Per Run

| DBMS        |   experiment_run |   SF |   time_load |   time_preload |   time_generate |   time_ingest |   time_postload |   loading_pods |   threads | tenant_id   | type_tenants   |   num_tenants | vol_tenants   |   Throughput [SF/h] | loading_inherited   |
|:------------|-----------------:|-----:|------------:|---------------:|----------------:|--------------:|----------------:|---------------:|----------:|:------------|:---------------|--------------:|:--------------|--------------------:|:--------------------|
| MonetDB-1-1 |                1 |    1 |     2948.00 |           1.00 |            8.00 |       2768.00 |            1.00 |              4 |         0 |             | None           |             0 | False         |                1.22 | False               |

### Benchmarking

#### Per Connection

| connection        | phase         | job             |   experiment_run |   client |   benchmark_run |   child |   SF |   num_of_queries |   num_of_executions |   time [s] |   Geo Times [s] |   Power@Size [~Q/h] |   Throughput@Size |   tenant_id |
|:------------------|:--------------|:----------------|-----------------:|---------:|----------------:|--------:|-----:|-----------------:|--------------------:|-----------:|----------------:|--------------------:|------------------:|------------:|
| monetdb-1-1-1-1-1 | monetdb-1-1-1 | monetdb-1-1-1-1 |                1 |        1 |               1 |       1 | 1.00 |               43 |                  43 |        259 |            1.77 |             2034.48 |            597.68 |          -1 |

#### Per Phase

| DBMS          | phase         |   experiment_run |   client |   benchmark_run |   pod_count |   SF |   num_of_queries |   num_of_executions |   time [s] |   Geo Times [s] |   Power@Size [~Q/h] |   Throughput@Size |   tenant_id |
|:--------------|:--------------|-----------------:|---------:|----------------:|------------:|-----:|-----------------:|--------------------:|-----------:|----------------:|--------------------:|------------------:|------------:|
| monetdb-1-1-1 | monetdb-1-1-1 |                1 |        1 |               1 |           1 | 1.00 |               43 |                  43 |        259 |            1.77 |             2034.48 |            597.68 |          -1 |

#### Query Completion per Phase

| phase         |   pods | Q1 (ClickBench Q0)   | Q2 (ClickBench Q1)   | Q3 (ClickBench Q2)   | Q4 (ClickBench Q3)   | Q5 (ClickBench Q4)   | Q6 (ClickBench Q5)   | Q7 (ClickBench Q6)   | Q8 (ClickBench Q7)   | Q9 (ClickBench Q8)   | Q10 (ClickBench Q9)   | Q11 (ClickBench Q10)   | Q12 (ClickBench Q11)   | Q13 (ClickBench Q12)   | Q14 (ClickBench Q13)   | Q15 (ClickBench Q14)   | Q16 (ClickBench Q15)   | Q17 (ClickBench Q16)   | Q18 (ClickBench Q17)   | Q19 (ClickBench Q18)   | Q20 (ClickBench Q19)   | Q21 (ClickBench Q20)   | Q22 (ClickBench Q21)   | Q23 (ClickBench Q22)   | Q24 (ClickBench Q23)   | Q25 (ClickBench Q24)   | Q26 (ClickBench Q25)   | Q27 (ClickBench Q26)   | Q28 (ClickBench Q27)   | Q29 (ClickBench Q28)   | Q30 (ClickBench Q29)   | Q31 (ClickBench Q30)   | Q32 (ClickBench Q31)   | Q33 (ClickBench Q32)   | Q34 (ClickBench Q33)   | Q35 (ClickBench Q34)   | Q36 (ClickBench Q35)   | Q37 (ClickBench Q36)   | Q38 (ClickBench Q37)   | Q39 (ClickBench Q38)   | Q40 (ClickBench Q39)   | Q41 (ClickBench Q40)   | Q42 (ClickBench Q41)   | Q43 (ClickBench Q42)   | complete   |
|:--------------|-------:|:---------------------|:---------------------|:---------------------|:---------------------|:---------------------|:---------------------|:---------------------|:---------------------|:---------------------|:----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------|
| monetdb-1-1-1 |      1 | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                   | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | yes        |

Pods that completed each query, out of the pods the phase ran (`completed/pods`). Counted per phase, so a failure in one phase does not change another phase's row. `complete` = every pod completed every active query.

### ClickBench Runs [s]

| connection        |   queries run 1 |   run 1 sum [s] |   run 1 geo [s] |
|:------------------|----------------:|----------------:|----------------:|
| monetdb-1-1-1-1-1 |              43 |         251.497 |           1.769 |

Run 1 = first run of each query; the queries ran fewer than three times (-xqr), so there is no hot run. No caches are dropped before run 1. Sum and geometric mean over the queries with a value; `queries` counts them.

### ClickBench Runs per Query [s]

| Queries              |   monetdb-1-1-1-1-1 run 1 |
|:---------------------|--------------------------:|
| Q1 (ClickBench Q0)   |                     0.053 |
| Q2 (ClickBench Q1)   |                     0.149 |
| Q3 (ClickBench Q2)   |                     0.230 |
| Q4 (ClickBench Q3)   |                     0.073 |
| Q5 (ClickBench Q4)   |                     3.927 |
| Q6 (ClickBench Q5)   |                     4.764 |
| Q7 (ClickBench Q6)   |                     0.073 |
| Q8 (ClickBench Q7)   |                     0.420 |
| Q9 (ClickBench Q8)   |                     3.059 |
| Q10 (ClickBench Q9)  |                     5.844 |
| Q11 (ClickBench Q10) |                     0.687 |
| Q12 (ClickBench Q11) |                     0.736 |
| Q13 (ClickBench Q12) |                     3.124 |
| Q14 (ClickBench Q13) |                     5.932 |
| Q15 (ClickBench Q14) |                     3.113 |
| Q16 (ClickBench Q15) |                     2.215 |
| Q17 (ClickBench Q16) |                     8.638 |
| Q18 (ClickBench Q17) |                     6.801 |
| Q19 (ClickBench Q18) |                    17.739 |
| Q20 (ClickBench Q19) |                     0.159 |
| Q21 (ClickBench Q20) |                     1.423 |
| Q22 (ClickBench Q21) |                     0.613 |
| Q23 (ClickBench Q22) |                     0.681 |
| Q24 (ClickBench Q23) |                    43.788 |
| Q25 (ClickBench Q24) |                     0.644 |
| Q26 (ClickBench Q25) |                     0.512 |
| Q27 (ClickBench Q26) |                     0.450 |
| Q28 (ClickBench Q27) |                     3.931 |
| Q29 (ClickBench Q28) |                    24.438 |
| Q30 (ClickBench Q29) |                    15.698 |
| Q31 (ClickBench Q30) |                     2.191 |
| Q32 (ClickBench Q31) |                     2.520 |
| Q33 (ClickBench Q32) |                    18.194 |
| Q34 (ClickBench Q33) |                    28.040 |
| Q35 (ClickBench Q34) |                    24.039 |
| Q36 (ClickBench Q35) |                     9.468 |
| Q37 (ClickBench Q36) |                     0.881 |
| Q38 (ClickBench Q37) |                     0.698 |
| Q39 (ClickBench Q38) |                     0.868 |
| Q40 (ClickBench Q39) |                     1.837 |
| Q41 (ClickBench Q40) |                     1.054 |
| Q42 (ClickBench Q41) |                     0.969 |
| Q43 (ClickBench Q42) |                     0.824 |

### Latency of Timer Execution [ms]
| Queries              |   monetdb-1-1-1-1-1 |
|:---------------------|--------------------:|
| Q1 (ClickBench Q0)   |               53.28 |
| Q2 (ClickBench Q1)   |              148.87 |
| Q3 (ClickBench Q2)   |              230.29 |
| Q4 (ClickBench Q3)   |               73.29 |
| Q5 (ClickBench Q4)   |             3927.37 |
| Q6 (ClickBench Q5)   |             4763.97 |
| Q7 (ClickBench Q6)   |               73.41 |
| Q8 (ClickBench Q7)   |              419.54 |
| Q9 (ClickBench Q8)   |             3058.54 |
| Q10 (ClickBench Q9)  |             5843.63 |
| Q11 (ClickBench Q10) |              687.05 |
| Q12 (ClickBench Q11) |              736.05 |
| Q13 (ClickBench Q12) |             3123.95 |
| Q14 (ClickBench Q13) |             5932.26 |
| Q15 (ClickBench Q14) |             3112.57 |
| Q16 (ClickBench Q15) |             2215.37 |
| Q17 (ClickBench Q16) |             8638.25 |
| Q18 (ClickBench Q17) |             6800.76 |
| Q19 (ClickBench Q18) |            17738.51 |
| Q20 (ClickBench Q19) |              158.87 |
| Q21 (ClickBench Q20) |             1422.87 |
| Q22 (ClickBench Q21) |              612.87 |
| Q23 (ClickBench Q22) |              681.41 |
| Q24 (ClickBench Q23) |            43787.77 |
| Q25 (ClickBench Q24) |              643.85 |
| Q26 (ClickBench Q25) |              511.97 |
| Q27 (ClickBench Q26) |              450.25 |
| Q28 (ClickBench Q27) |             3931.16 |
| Q29 (ClickBench Q28) |            24438.46 |
| Q30 (ClickBench Q29) |            15698.38 |
| Q31 (ClickBench Q30) |             2191.11 |
| Q32 (ClickBench Q31) |             2520.20 |
| Q33 (ClickBench Q32) |            18193.96 |
| Q34 (ClickBench Q33) |            28039.70 |
| Q35 (ClickBench Q34) |            24038.61 |
| Q36 (ClickBench Q35) |             9467.91 |
| Q37 (ClickBench Q36) |              881.13 |
| Q38 (ClickBench Q37) |              697.83 |
| Q39 (ClickBench Q38) |              868.15 |
| Q40 (ClickBench Q39) |             1837.04 |
| Q41 (ClickBench Q40) |             1054.27 |
| Q42 (ClickBench Q41) |              968.52 |
| Q43 (ClickBench Q42) |              823.96 |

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
