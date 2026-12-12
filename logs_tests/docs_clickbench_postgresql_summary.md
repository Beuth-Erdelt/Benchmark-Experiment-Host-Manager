## Show Summary

### Workload
ClickBench Queries (hits (all rows))
* Type: clickbench
* Duration: 2783s 
* Code: 1796928104
* This includes the 43 queries of ClickBench (https://github.com/ClickHouse/ClickBench) on the table hits, with the constants of upstream ClickBench. Each query runs three times: run 1, and the hot run = the smaller of runs 2 and 3.
* This experiment compares run time and resource consumption of the ClickBench queries in different DBMS.
  * Data is the hits table of ClickBench, downloaded by the generator (URL and SHA-256 in its log).
  * Each loading pod sends its rows in load commands of 10,000,000 rows, each committed on its own (-xbatch).
  * ClickBench data is loaded and benchmark is executed.
  * Queries use the constants of upstream ClickBench (-xqv fixed).
  * Each query runs 1 time(s) in one stream (upstream: 3), so only run 1 is reported, no hot run. No caches are dropped before run 1.
  * Timeout per query is 1800.
  * Data transfer volume per query is also measured.
  * Import sets statistics recomputation after loading.
  * Load durability is relaxed (-xld; restored after the load).
  * Experiment uses bexhoma version 0.13.6.
  * Experiment is limited to DBMS ['PostgreSQL'].
  * Import is handled by 4 processes (pods).
  * Loading is fixed to cl-worker38.
  * Benchmarking is fixed to cl-worker38.
  * SUT is fixed to cl-worker36.
  * Database uses ephemeral storage of size 200Gi.
  * Loading is tested with [1] threads, split into [4] pods.
  * Benchmarking is tested with [1] threads, split into [1] pods.
  * Benchmarking is run as [1] times the number of benchmarking pods.
  * Experiment is run once.
  * Maximum DBMS across the whole cluster is 10.
  * Loading is not checked for idleness: that needs monitoring (-m or -mc).
  * Deployment parameter overrides: [({'kind': 'deployment', 'workload': 'bexhoma-deployment-postgres', 'config': '', 'container': 'dbms', 'param': 'shared_buffers', 'target': 'container'}, '8GB'), ({'kind': 'deployment', 'workload': 'bexhoma-deployment-postgres', 'config': '', 'container': 'dbms', 'param': 'effective_cache_size', 'target': 'container'}, '24GB'), ({'kind': 'deployment', 'workload': 'bexhoma-deployment-postgres', 'config': '', 'container': 'dbms', 'param': 'max_worker_processes', 'target': 'container'}, '31'), ({'kind': 'deployment', 'workload': 'bexhoma-deployment-postgres', 'config': '', 'container': 'dbms', 'param': 'max_parallel_workers', 'target': 'container'}, '16'), ({'kind': 'deployment', 'workload': 'bexhoma-deployment-postgres', 'config': '', 'container': 'dbms', 'param': 'max_parallel_workers_per_gather', 'target': 'container'}, '8'), ({'kind': 'deployment', 'workload': 'bexhoma-deployment-postgres', 'config': '', 'container': 'dbms', 'param': 'max_parallel_maintenance_workers', 'target': 'container'}, '8'), ({'kind': 'deployment', 'workload': 'bexhoma-deployment-postgres', 'config': '', 'container': 'dbms', 'param': 'work_mem', 'target': 'container'}, '64MB')].
  * SUT requests 16 CPU and 32Gi RAM. CPU limit is 16. RAM limit is 32Gi.

### Connections
* postgresql-1-1-1-1-1 uses docker image postgres:18.6
  * RAM:2164173156352
  * CPU:INTEL(R) XEON(R) PLATINUM 8570
  * Cores:224
  * host:6.8.0-147-generic
  * node:cl-worker36
  * disk:1241896
  * datadisk:99894
  * volume_size:1.8T
  * volume_used:1.2T
  * cpu_list:0-223
  * args:['-c', 'max_connections=640', '-c', 'max_worker_processes=31', '-c', 'max_parallel_workers=16', '-c', 'max_parallel_workers_per_gather=8', '-c', 'max_parallel_maintenance_workers=8', '-c', 'shared_buffers=8GB', '-c', 'effective_cache_size=24GB', '-c', 'work_mem=64MB', '-c', 'maintenance_work_mem=2GB', '-c', 'autovacuum=off', '-c', 'wal_level=minimal', '-c', 'max_wal_senders=0', '-c', 'max_wal_size=32GB', '-c', 'checkpoint_timeout=1h', '-c', 'checkpoint_completion_target=1.0', '-c', 'lock_timeout=30s', '-c', 'idle_in_transaction_session_timeout=30000']
  * requests_cpu:16
  * requests_memory:32Gi
  * limits_cpu:16
  * limits_memory:32Gi
  * resources_total: 16.0 CPU, 32.0 GiB RAM requested in 1 pods
    * sut: 1 x, 16.0 CPU, 32.0 GiB RAM
  * load_durability: relaxed
  * eval_parameters
    * code:1796928104

### Ingestion
* PostgreSQL-1: 4 of 4 units ok

### SUT Container Restarts
* bexhoma-sut-postgresql-1-1796928104-6bc48f7dcd-txv6k: 0

### Workflow

#### Actual

* DBMS PostgreSQL-1 - Experiment 1 Client 1: clickbench (1 pods)

#### Planned

* DBMS PostgreSQL-1 - Experiment 1 Client 1: clickbench (1 pods)

### Loading

#### Per Run

| DBMS           |   experiment_run |   SF |   time_load |   time_preload |   time_generate |   time_ingest |   time_postload |   loading_pods |   threads | tenant_id   | type_tenants   |   num_tenants | vol_tenants   |   Throughput [SF/h] | loading_inherited   |
|:---------------|-----------------:|-----:|------------:|---------------:|----------------:|--------------:|----------------:|---------------:|----------:|:------------|:---------------|--------------:|:--------------|--------------------:|:--------------------|
| PostgreSQL-1-1 |                1 |    1 |     1090.00 |           3.00 |            8.00 |        463.00 |          376.00 |              4 |         0 |             | None           |             0 | False         |                3.30 | False               |

### Benchmarking

#### Per Connection

| connection           | phase            | job                |   experiment_run |   client |   benchmark_run |   child |   SF |   num_of_queries |   num_of_executions |   time [s] |   Geo Times [s] |   Power@Size [~Q/h] |   Throughput@Size |   tenant_id |
|:---------------------|:-----------------|:-------------------|-----------------:|---------:|----------------:|--------:|-----:|-----------------:|--------------------:|-----------:|----------------:|--------------------:|------------------:|------------:|
| postgresql-1-1-1-1-1 | postgresql-1-1-1 | postgresql-1-1-1-1 |                1 |        1 |               1 |       1 | 1.00 |               43 |                  43 |       1448 |           28.36 |              126.94 |            106.91 |          -1 |

#### Per Phase

| DBMS             | phase            |   experiment_run |   client |   benchmark_run |   pod_count |   SF |   num_of_queries |   num_of_executions |   time [s] |   Geo Times [s] |   Power@Size [~Q/h] |   Throughput@Size |   tenant_id |
|:-----------------|:-----------------|-----------------:|---------:|----------------:|------------:|-----:|-----------------:|--------------------:|-----------:|----------------:|--------------------:|------------------:|------------:|
| postgresql-1-1-1 | postgresql-1-1-1 |                1 |        1 |               1 |           1 | 1.00 |               43 |                  43 |       1448 |           28.36 |              126.94 |            106.91 |          -1 |

#### Query Completion per Phase

| phase            |   pods | Q1 (ClickBench Q0)   | Q2 (ClickBench Q1)   | Q3 (ClickBench Q2)   | Q4 (ClickBench Q3)   | Q5 (ClickBench Q4)   | Q6 (ClickBench Q5)   | Q7 (ClickBench Q6)   | Q8 (ClickBench Q7)   | Q9 (ClickBench Q8)   | Q10 (ClickBench Q9)   | Q11 (ClickBench Q10)   | Q12 (ClickBench Q11)   | Q13 (ClickBench Q12)   | Q14 (ClickBench Q13)   | Q15 (ClickBench Q14)   | Q16 (ClickBench Q15)   | Q17 (ClickBench Q16)   | Q18 (ClickBench Q17)   | Q19 (ClickBench Q18)   | Q20 (ClickBench Q19)   | Q21 (ClickBench Q20)   | Q22 (ClickBench Q21)   | Q23 (ClickBench Q22)   | Q24 (ClickBench Q23)   | Q25 (ClickBench Q24)   | Q26 (ClickBench Q25)   | Q27 (ClickBench Q26)   | Q28 (ClickBench Q27)   | Q29 (ClickBench Q28)   | Q30 (ClickBench Q29)   | Q31 (ClickBench Q30)   | Q32 (ClickBench Q31)   | Q33 (ClickBench Q32)   | Q34 (ClickBench Q33)   | Q35 (ClickBench Q34)   | Q36 (ClickBench Q35)   | Q37 (ClickBench Q36)   | Q38 (ClickBench Q37)   | Q39 (ClickBench Q38)   | Q40 (ClickBench Q39)   | Q41 (ClickBench Q40)   | Q42 (ClickBench Q41)   | Q43 (ClickBench Q42)   | complete   |
|:-----------------|-------:|:---------------------|:---------------------|:---------------------|:---------------------|:---------------------|:---------------------|:---------------------|:---------------------|:---------------------|:----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------|
| postgresql-1-1-1 |      1 | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                   | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | yes        |

Pods that completed each query, out of the pods the phase ran (`completed/pods`). Counted per phase, so a failure in one phase does not change another phase's row. `complete` = every pod completed every active query.

### ClickBench Runs [s]

| connection           |   queries run 1 |   run 1 sum [s] |   run 1 geo [s] |
|:---------------------|----------------:|----------------:|----------------:|
| postgresql-1-1-1-1-1 |              43 |        1446.456 |          28.360 |

Run 1 = first run of each query; the queries ran fewer than three times (-xqr), so there is no hot run. No caches are dropped before run 1. Sum and geometric mean over the queries with a value; `queries` counts them.

### ClickBench Runs per Query [s]

| Queries              |   postgresql-1-1-1-1-1 run 1 |
|:---------------------|-----------------------------:|
| Q1 (ClickBench Q0)   |                       21.239 |
| Q2 (ClickBench Q1)   |                       21.011 |
| Q3 (ClickBench Q2)   |                       21.275 |
| Q4 (ClickBench Q3)   |                       20.973 |
| Q5 (ClickBench Q4)   |                       36.679 |
| Q6 (ClickBench Q5)   |                       37.268 |
| Q7 (ClickBench Q6)   |                       21.360 |
| Q8 (ClickBench Q7)   |                       22.743 |
| Q9 (ClickBench Q8)   |                       40.728 |
| Q10 (ClickBench Q9)  |                       34.868 |
| Q11 (ClickBench Q10) |                       32.615 |
| Q12 (ClickBench Q11) |                       21.338 |
| Q13 (ClickBench Q12) |                       23.412 |
| Q14 (ClickBench Q13) |                       24.110 |
| Q15 (ClickBench Q14) |                       24.576 |
| Q16 (ClickBench Q15) |                       25.313 |
| Q17 (ClickBench Q16) |                      136.419 |
| Q18 (ClickBench Q17) |                       31.740 |
| Q19 (ClickBench Q18) |                       51.098 |
| Q20 (ClickBench Q19) |                       24.973 |
| Q21 (ClickBench Q20) |                       20.745 |
| Q22 (ClickBench Q21) |                       20.622 |
| Q23 (ClickBench Q22) |                       19.502 |
| Q24 (ClickBench Q23) |                       22.593 |
| Q25 (ClickBench Q24) |                       20.703 |
| Q26 (ClickBench Q25) |                       20.163 |
| Q27 (ClickBench Q26) |                       19.627 |
| Q28 (ClickBench Q27) |                       17.028 |
| Q29 (ClickBench Q28) |                       53.945 |
| Q30 (ClickBench Q29) |                       25.846 |
| Q31 (ClickBench Q30) |                       31.527 |
| Q32 (ClickBench Q31) |                       34.065 |
| Q33 (ClickBench Q32) |                      189.275 |
| Q34 (ClickBench Q33) |                       46.531 |
| Q35 (ClickBench Q34) |                       48.200 |
| Q36 (ClickBench Q35) |                       24.328 |
| Q37 (ClickBench Q36) |                       23.830 |
| Q38 (ClickBench Q37) |                       24.643 |
| Q39 (ClickBench Q38) |                       23.595 |
| Q40 (ClickBench Q39) |                       24.971 |
| Q41 (ClickBench Q40) |                       17.792 |
| Q42 (ClickBench Q41) |                       19.360 |
| Q43 (ClickBench Q42) |                       23.827 |

### Latency of Timer Execution [ms]
| Queries              |   postgresql-1-1-1-1-1 |
|:---------------------|-----------------------:|
| Q1 (ClickBench Q0)   |               21238.72 |
| Q2 (ClickBench Q1)   |               21010.67 |
| Q3 (ClickBench Q2)   |               21274.90 |
| Q4 (ClickBench Q3)   |               20973.16 |
| Q5 (ClickBench Q4)   |               36679.08 |
| Q6 (ClickBench Q5)   |               37268.08 |
| Q7 (ClickBench Q6)   |               21360.45 |
| Q8 (ClickBench Q7)   |               22742.54 |
| Q9 (ClickBench Q8)   |               40728.10 |
| Q10 (ClickBench Q9)  |               34867.94 |
| Q11 (ClickBench Q10) |               32615.17 |
| Q12 (ClickBench Q11) |               21338.16 |
| Q13 (ClickBench Q12) |               23411.99 |
| Q14 (ClickBench Q13) |               24109.87 |
| Q15 (ClickBench Q14) |               24575.66 |
| Q16 (ClickBench Q15) |               25312.86 |
| Q17 (ClickBench Q16) |              136418.59 |
| Q18 (ClickBench Q17) |               31740.21 |
| Q19 (ClickBench Q18) |               51097.98 |
| Q20 (ClickBench Q19) |               24972.74 |
| Q21 (ClickBench Q20) |               20744.62 |
| Q22 (ClickBench Q21) |               20622.40 |
| Q23 (ClickBench Q22) |               19501.85 |
| Q24 (ClickBench Q23) |               22593.32 |
| Q25 (ClickBench Q24) |               20702.68 |
| Q26 (ClickBench Q25) |               20162.65 |
| Q27 (ClickBench Q26) |               19627.08 |
| Q28 (ClickBench Q27) |               17027.79 |
| Q29 (ClickBench Q28) |               53945.30 |
| Q30 (ClickBench Q29) |               25846.47 |
| Q31 (ClickBench Q30) |               31527.28 |
| Q32 (ClickBench Q31) |               34064.53 |
| Q33 (ClickBench Q32) |              189274.63 |
| Q34 (ClickBench Q33) |               46531.00 |
| Q35 (ClickBench Q34) |               48200.39 |
| Q36 (ClickBench Q35) |               24328.41 |
| Q37 (ClickBench Q36) |               23830.00 |
| Q38 (ClickBench Q37) |               24643.30 |
| Q39 (ClickBench Q38) |               23595.17 |
| Q40 (ClickBench Q39) |               24971.04 |
| Q41 (ClickBench Q40) |               17791.61 |
| Q42 (ClickBench Q41) |               19360.34 |
| Q43 (ClickBench Q42) |               23827.18 |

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
