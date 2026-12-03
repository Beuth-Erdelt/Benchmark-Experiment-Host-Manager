## Show Summary

### Workload
ClickBench Queries (hits (all rows))
* Type: clickbench
* Duration: 3632s 
* Code: 1796299308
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
  * Experiment is limited to DBMS ['MariaDBCS'].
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
  * SUT requests 16 CPU and 128Gi RAM. CPU limit is 16. RAM limit is 128Gi.

### Connections
* mariadbcs-1-1-1-1-1 uses docker image mariadb:12.3.3
  * RAM:2164173156352
  * CPU:INTEL(R) XEON(R) PLATINUM 8570
  * Cores:224
  * host:6.8.0-147-generic
  * node:cl-worker36
  * disk:1252419
  * datadisk:18037
  * cpu_list:0-223
  * args:['--max_connections=1500', '--character-set-server=utf8mb4', '--collation-server=utf8mb4_bin']
  * requests_cpu:16
  * requests_memory:128Gi
  * limits_cpu:16
  * limits_memory:128Gi
  * resources_total: 16.0 CPU, 128.0 GiB RAM requested in 1 pods
    * sut: 1 x, 16.0 CPU, 128.0 GiB RAM
  * load_durability: relaxed
  * eval_parameters
    * code:1796299308

### Ingestion
* MariaDBCS-1: 1 of 1 units ok

### SUT Container Restarts
* bexhoma-sut-mariadbcs-1-1796299308-6455ff8c8b-nnrvj: 0

### Workflow

#### Actual

* DBMS MariaDBCS-1 - Experiment 1 Client 1: clickbench (1 pods)

#### Planned

* DBMS MariaDBCS-1 - Experiment 1 Client 1: clickbench (1 pods)

### Loading

#### Per Run

| DBMS          |   experiment_run |   SF |   time_load |   time_preload |   time_generate |   time_ingest |   time_postload |   loading_pods |   threads | tenant_id   | type_tenants   |   num_tenants | vol_tenants   |   Throughput [SF/h] | loading_inherited   |
|:--------------|-----------------:|-----:|------------:|---------------:|----------------:|--------------:|----------------:|---------------:|----------:|:------------|:---------------|--------------:|:--------------|--------------------:|:--------------------|
| MariaDBCS-1-1 |                1 |    1 |     2124.00 |           3.00 |            0.00 |       2117.00 |            3.00 |              1 |         0 |             | None           |             0 | False         |                1.69 | False               |

### Benchmarking

#### Per Connection

| connection          | phase           | job               |   experiment_run |   client |   benchmark_run |   child |   SF |   num_of_queries |   num_of_executions |   time [s] |   Geo Times [s] |   Power@Size [~Q/h] |   Throughput@Size |   tenant_id |
|:--------------------|:----------------|:------------------|-----------------:|---------:|----------------:|--------:|-----:|-----------------:|--------------------:|-----------:|----------------:|--------------------:|------------------:|------------:|
| mariadbcs-1-1-1-1-1 | mariadbcs-1-1-1 | mariadbcs-1-1-1-1 |                1 |        1 |               1 |       1 | 1.00 |               43 |                  43 |       1334 |            7.76 |              464.63 |            116.04 |          -1 |

#### Per Phase

| DBMS            | phase           |   experiment_run |   client |   benchmark_run |   pod_count |   SF |   num_of_queries |   num_of_executions |   time [s] |   Geo Times [s] |   Power@Size [~Q/h] |   Throughput@Size |   tenant_id |
|:----------------|:----------------|-----------------:|---------:|----------------:|------------:|-----:|-----------------:|--------------------:|-----------:|----------------:|--------------------:|------------------:|------------:|
| mariadbcs-1-1-1 | mariadbcs-1-1-1 |                1 |        1 |               1 |           1 | 1.00 |               43 |                  43 |       1334 |            7.76 |              464.63 |            116.04 |          -1 |

#### Query Completion per Phase

| phase           |   pods | Q1 (ClickBench Q0)   | Q2 (ClickBench Q1)   | Q3 (ClickBench Q2)   | Q4 (ClickBench Q3)   | Q5 (ClickBench Q4)   | Q6 (ClickBench Q5)   | Q7 (ClickBench Q6)   | Q8 (ClickBench Q7)   | Q9 (ClickBench Q8)   | Q10 (ClickBench Q9)   | Q11 (ClickBench Q10)   | Q12 (ClickBench Q11)   | Q13 (ClickBench Q12)   | Q14 (ClickBench Q13)   | Q15 (ClickBench Q14)   | Q16 (ClickBench Q15)   | Q17 (ClickBench Q16)   | Q18 (ClickBench Q17)   | Q19 (ClickBench Q18)   | Q20 (ClickBench Q19)   | Q21 (ClickBench Q20)   | Q22 (ClickBench Q21)   | Q23 (ClickBench Q22)   | Q24 (ClickBench Q23)   | Q25 (ClickBench Q24)   | Q26 (ClickBench Q25)   | Q27 (ClickBench Q26)   | Q28 (ClickBench Q27)   | Q29 (ClickBench Q28)   | Q30 (ClickBench Q29)   | Q31 (ClickBench Q30)   | Q32 (ClickBench Q31)   | Q33 (ClickBench Q32)   | Q34 (ClickBench Q33)   | Q35 (ClickBench Q34)   | Q36 (ClickBench Q35)   | Q37 (ClickBench Q36)   | Q38 (ClickBench Q37)   | Q39 (ClickBench Q38)   | Q40 (ClickBench Q39)   | Q41 (ClickBench Q40)   | Q42 (ClickBench Q41)   | Q43 (ClickBench Q42)   | complete   |
|:----------------|-------:|:---------------------|:---------------------|:---------------------|:---------------------|:---------------------|:---------------------|:---------------------|:---------------------|:---------------------|:----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------|
| mariadbcs-1-1-1 |      1 | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                   | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | yes        |

Pods that completed each query, out of the pods the phase ran (`completed/pods`). Counted per phase, so a failure in one phase does not change another phase's row. `complete` = every pod completed every active query.

### ClickBench Runs [s]

| connection          |   queries run 1 |   run 1 sum [s] |   run 1 geo [s] |
|:--------------------|----------------:|----------------:|----------------:|
| mariadbcs-1-1-1-1-1 |              43 |        1328.013 |           7.748 |

Run 1 = first run of each query; the queries ran fewer than three times (-xqr), so there is no hot run. No caches are dropped before run 1. Sum and geometric mean over the queries with a value; `queries` counts them.

### ClickBench Runs per Query [s]

| Queries              |   mariadbcs-1-1-1-1-1 run 1 |
|:---------------------|----------------------------:|
| Q1 (ClickBench Q0)   |                       0.875 |
| Q2 (ClickBench Q1)   |                       0.321 |
| Q3 (ClickBench Q2)   |                       1.036 |
| Q4 (ClickBench Q3)   |                       0.908 |
| Q5 (ClickBench Q4)   |                       2.809 |
| Q6 (ClickBench Q5)   |                       3.257 |
| Q7 (ClickBench Q6)   |                       0.762 |
| Q8 (ClickBench Q7)   |                       0.369 |
| Q9 (ClickBench Q8)   |                       6.638 |
| Q10 (ClickBench Q9)  |                      31.340 |
| Q11 (ClickBench Q10) |                      10.982 |
| Q12 (ClickBench Q11) |                      12.512 |
| Q13 (ClickBench Q12) |                      72.212 |
| Q14 (ClickBench Q13) |                      73.731 |
| Q15 (ClickBench Q14) |                      80.023 |
| Q16 (ClickBench Q15) |                       4.428 |
| Q17 (ClickBench Q16) |                       8.998 |
| Q18 (ClickBench Q17) |                       3.997 |
| Q19 (ClickBench Q18) |                      20.288 |
| Q20 (ClickBench Q19) |                       0.540 |
| Q21 (ClickBench Q20) |                      17.905 |
| Q22 (ClickBench Q21) |                      78.150 |
| Q23 (ClickBench Q22) |                      48.423 |
| Q24 (ClickBench Q23) |                     152.916 |
| Q25 (ClickBench Q24) |                      77.306 |
| Q26 (ClickBench Q25) |                      72.597 |
| Q27 (ClickBench Q26) |                      67.859 |
| Q28 (ClickBench Q27) |                      22.460 |
| Q29 (ClickBench Q28) |                     175.843 |
| Q30 (ClickBench Q29) |                      60.736 |
| Q31 (ClickBench Q30) |                      68.313 |
| Q32 (ClickBench Q31) |                      79.572 |
| Q33 (ClickBench Q32) |                      26.768 |
| Q34 (ClickBench Q33) |                      15.226 |
| Q35 (ClickBench Q34) |                      13.439 |
| Q36 (ClickBench Q35) |                       4.458 |
| Q37 (ClickBench Q36) |                       1.655 |
| Q38 (ClickBench Q37) |                       6.112 |
| Q39 (ClickBench Q38) |                       0.278 |
| Q40 (ClickBench Q39) |                       0.998 |
| Q41 (ClickBench Q40) |                       0.355 |
| Q42 (ClickBench Q41) |                       0.278 |
| Q43 (ClickBench Q42) |                       0.341 |

### Latency of Timer Execution [ms]
| Queries              |   mariadbcs-1-1-1-1-1 |
|:---------------------|----------------------:|
| Q1 (ClickBench Q0)   |                875.41 |
| Q2 (ClickBench Q1)   |                321.42 |
| Q3 (ClickBench Q2)   |               1035.81 |
| Q4 (ClickBench Q3)   |                907.85 |
| Q5 (ClickBench Q4)   |               2808.56 |
| Q6 (ClickBench Q5)   |               3257.35 |
| Q7 (ClickBench Q6)   |                762.11 |
| Q8 (ClickBench Q7)   |                369.01 |
| Q9 (ClickBench Q8)   |               6638.41 |
| Q10 (ClickBench Q9)  |              31339.53 |
| Q11 (ClickBench Q10) |              10982.11 |
| Q12 (ClickBench Q11) |              12512.31 |
| Q13 (ClickBench Q12) |              72211.91 |
| Q14 (ClickBench Q13) |              73730.61 |
| Q15 (ClickBench Q14) |              80022.68 |
| Q16 (ClickBench Q15) |               4428.15 |
| Q17 (ClickBench Q16) |               8998.12 |
| Q18 (ClickBench Q17) |               3996.57 |
| Q19 (ClickBench Q18) |              20287.80 |
| Q20 (ClickBench Q19) |                540.00 |
| Q21 (ClickBench Q20) |              17904.94 |
| Q22 (ClickBench Q21) |              78149.61 |
| Q23 (ClickBench Q22) |              48423.46 |
| Q24 (ClickBench Q23) |             152915.66 |
| Q25 (ClickBench Q24) |              77305.69 |
| Q26 (ClickBench Q25) |              72597.11 |
| Q27 (ClickBench Q26) |              67859.19 |
| Q28 (ClickBench Q27) |              22460.41 |
| Q29 (ClickBench Q28) |             175842.60 |
| Q30 (ClickBench Q29) |              60736.09 |
| Q31 (ClickBench Q30) |              68312.90 |
| Q32 (ClickBench Q31) |              79572.43 |
| Q33 (ClickBench Q32) |              26767.77 |
| Q34 (ClickBench Q33) |              15225.83 |
| Q35 (ClickBench Q34) |              13438.63 |
| Q36 (ClickBench Q35) |               4458.00 |
| Q37 (ClickBench Q36) |               1654.70 |
| Q38 (ClickBench Q37) |               6111.63 |
| Q39 (ClickBench Q38) |                278.04 |
| Q40 (ClickBench Q39) |                998.43 |
| Q41 (ClickBench Q40) |                354.56 |
| Q42 (ClickBench Q41) |                278.47 |
| Q43 (ClickBench Q42) |                341.26 |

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
