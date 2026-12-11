## Show Summary

### Workload
ClickBench Queries (hits (all rows))
* Type: clickbench
* Duration: 3975s 
* Code: 1796849174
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
  * Experiment is limited to DBMS ['PgDuckDB'].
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
  * Deployment parameter overrides: [({'kind': 'deployment', 'workload': 'bexhoma-deployment-pg-duck', 'config': '', 'container': 'dbms', 'param': 'duckdb.force_execution', 'target': 'container'}, 'on'), ({'kind': 'deployment', 'workload': 'bexhoma-deployment-pg-duck', 'config': '', 'container': 'dbms', 'param': 'duckdb.max_memory', 'target': 'container'}, '8GB'), ({'kind': 'deployment', 'workload': 'bexhoma-deployment-pg-duck', 'config': '', 'container': 'dbms', 'param': 'shared_buffers', 'target': 'container'}, '8GB'), ({'kind': 'deployment', 'workload': 'bexhoma-deployment-pg-duck', 'config': '', 'container': 'dbms', 'param': 'effective_cache_size', 'target': 'container'}, '24GB'), ({'kind': 'deployment', 'workload': 'bexhoma-deployment-pg-duck', 'config': '', 'container': 'dbms', 'param': 'max_worker_processes', 'target': 'container'}, '31'), ({'kind': 'deployment', 'workload': 'bexhoma-deployment-pg-duck', 'config': '', 'container': 'dbms', 'param': 'max_parallel_workers', 'target': 'container'}, '16'), ({'kind': 'deployment', 'workload': 'bexhoma-deployment-pg-duck', 'config': '', 'container': 'dbms', 'param': 'max_parallel_workers_per_gather', 'target': 'container'}, '8'), ({'kind': 'deployment', 'workload': 'bexhoma-deployment-pg-duck', 'config': '', 'container': 'dbms', 'param': 'max_parallel_maintenance_workers', 'target': 'container'}, '8'), ({'kind': 'deployment', 'workload': 'bexhoma-deployment-pg-duck', 'config': '', 'container': 'dbms', 'param': 'work_mem', 'target': 'container'}, '64MB')].
  * SUT requests 16 CPU and 32Gi RAM. CPU limit is 16. RAM limit is 32Gi.

### Connections
* pgduckdb-1-1-1-1-1 uses docker image pgduckdb/pgduckdb:18-v1.1.1
  * RAM:2164173156352
  * CPU:INTEL(R) XEON(R) PLATINUM 8570
  * Cores:224
  * host:6.8.0-147-generic
  * node:cl-worker36
  * disk:1272416
  * datadisk:99910
  * volume_size:1.8T
  * volume_used:1.3T
  * cpu_list:0-223
  * args:['-c', 'shared_preload_libraries=pg_duckdb', '-c', 'max_connections=640', '-c', 'max_worker_processes=31', '-c', 'max_parallel_workers=16', '-c', 'max_parallel_workers_per_gather=8', '-c', 'max_parallel_maintenance_workers=8', '-c', 'shared_buffers=8GB', '-c', 'effective_cache_size=24GB', '-c', 'work_mem=64MB', '-c', 'maintenance_work_mem=2GB', '-c', 'autovacuum=off', '-c', 'wal_level=minimal', '-c', 'max_wal_senders=0', '-c', 'max_wal_size=32GB', '-c', 'checkpoint_timeout=1h', '-c', 'checkpoint_completion_target=1.0', '-c', 'lock_timeout=30s', '-c', 'idle_in_transaction_session_timeout=30000', '-c', 'duckdb.force_execution=on', '-c', 'duckdb.max_memory=8GB']
  * requests_cpu:16
  * requests_memory:32Gi
  * limits_cpu:16
  * limits_memory:32Gi
  * resources_total: 16.0 CPU, 32.0 GiB RAM requested in 1 pods
    * sut: 1 x, 16.0 CPU, 32.0 GiB RAM
  * load_durability: relaxed
  * eval_parameters
    * code:1796849174

### Ingestion
* PgDuckDB-1: 4 of 4 units ok

### SUT Container Restarts
* bexhoma-sut-pgduckdb-1-1796849174-5556df8646-72j6x: 0

### Workflow

#### Actual

* DBMS PgDuckDB-1 - Experiment 1 Client 1: clickbench (1 pods)

#### Planned

* DBMS PgDuckDB-1 - Experiment 1 Client 1: clickbench (1 pods)

### Loading

#### Per Run

| DBMS         |   experiment_run |   SF |   time_load |   time_preload |   time_generate |   time_ingest |   time_postload |   loading_pods |   threads | tenant_id   | type_tenants   |   num_tenants | vol_tenants   |   Throughput [SF/h] | loading_inherited   |
|:-------------|-----------------:|-----:|------------:|---------------:|----------------:|--------------:|----------------:|---------------:|----------:|:------------|:---------------|--------------:|:--------------|--------------------:|:--------------------|
| PgDuckDB-1-1 |                1 |    1 |     1086.00 |           3.00 |            4.00 |        483.00 |          363.00 |              4 |         0 |             | None           |             0 | False         |                3.31 | False               |

### Benchmarking

#### Per Connection

| connection         | phase          | job              |   experiment_run |   client |   benchmark_run |   child |   SF |   num_of_queries |   num_of_executions |   time [s] |   Geo Times [s] |   Power@Size [~Q/h] |   Throughput@Size |   tenant_id |
|:-------------------|:---------------|:-----------------|-----------------:|---------:|----------------:|--------:|-----:|-----------------:|--------------------:|-----------:|----------------:|--------------------:|------------------:|------------:|
| pgduckdb-1-1-1-1-1 | pgduckdb-1-1-1 | pgduckdb-1-1-1-1 |                1 |        1 |               1 |       1 | 1.00 |               43 |                  43 |       2610 |           59.44 |               60.57 |             59.31 |          -1 |

#### Per Phase

| DBMS           | phase          |   experiment_run |   client |   benchmark_run |   pod_count |   SF |   num_of_queries |   num_of_executions |   time [s] |   Geo Times [s] |   Power@Size [~Q/h] |   Throughput@Size |   tenant_id |
|:---------------|:---------------|-----------------:|---------:|----------------:|------------:|-----:|-----------------:|--------------------:|-----------:|----------------:|--------------------:|------------------:|------------:|
| pgduckdb-1-1-1 | pgduckdb-1-1-1 |                1 |        1 |               1 |           1 | 1.00 |               43 |                  43 |       2610 |           59.44 |               60.57 |             59.31 |          -1 |

#### Query Completion per Phase

| phase          |   pods | Q1 (ClickBench Q0)   | Q2 (ClickBench Q1)   | Q3 (ClickBench Q2)   | Q4 (ClickBench Q3)   | Q5 (ClickBench Q4)   | Q6 (ClickBench Q5)   | Q7 (ClickBench Q6)   | Q8 (ClickBench Q7)   | Q9 (ClickBench Q8)   | Q10 (ClickBench Q9)   | Q11 (ClickBench Q10)   | Q12 (ClickBench Q11)   | Q13 (ClickBench Q12)   | Q14 (ClickBench Q13)   | Q15 (ClickBench Q14)   | Q16 (ClickBench Q15)   | Q17 (ClickBench Q16)   | Q18 (ClickBench Q17)   | Q19 (ClickBench Q18)   | Q20 (ClickBench Q19)   | Q21 (ClickBench Q20)   | Q22 (ClickBench Q21)   | Q23 (ClickBench Q22)   | Q24 (ClickBench Q23)   | Q25 (ClickBench Q24)   | Q26 (ClickBench Q25)   | Q27 (ClickBench Q26)   | Q28 (ClickBench Q27)   | Q29 (ClickBench Q28)   | Q30 (ClickBench Q29)   | Q31 (ClickBench Q30)   | Q32 (ClickBench Q31)   | Q33 (ClickBench Q32)   | Q34 (ClickBench Q33)   | Q35 (ClickBench Q34)   | Q36 (ClickBench Q35)   | Q37 (ClickBench Q36)   | Q38 (ClickBench Q37)   | Q39 (ClickBench Q38)   | Q40 (ClickBench Q39)   | Q41 (ClickBench Q40)   | Q42 (ClickBench Q41)   | Q43 (ClickBench Q42)   | complete   |
|:---------------|-------:|:---------------------|:---------------------|:---------------------|:---------------------|:---------------------|:---------------------|:---------------------|:---------------------|:---------------------|:----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------|
| pgduckdb-1-1-1 |      1 | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                   | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | yes        |

Pods that completed each query, out of the pods the phase ran (`completed/pods`). Counted per phase, so a failure in one phase does not change another phase's row. `complete` = every pod completed every active query.

### ClickBench Runs [s]

| connection         |   queries run 1 |   run 1 sum [s] |   run 1 geo [s] |
|:-------------------|----------------:|----------------:|----------------:|
| pgduckdb-1-1-1-1-1 |              43 |        2607.858 |          59.438 |

Run 1 = first run of each query; the queries ran fewer than three times (-xqr), so there is no hot run. No caches are dropped before run 1. Sum and geometric mean over the queries with a value; `queries` counts them.

### ClickBench Runs per Query [s]

| Queries              |   pgduckdb-1-1-1-1-1 run 1 |
|:---------------------|---------------------------:|
| Q1 (ClickBench Q0)   |                     62.559 |
| Q2 (ClickBench Q1)   |                     56.157 |
| Q3 (ClickBench Q2)   |                     49.716 |
| Q4 (ClickBench Q3)   |                     56.077 |
| Q5 (ClickBench Q4)   |                     50.588 |
| Q6 (ClickBench Q5)   |                     51.360 |
| Q7 (ClickBench Q6)   |                     37.588 |
| Q8 (ClickBench Q7)   |                     36.823 |
| Q9 (ClickBench Q8)   |                     48.156 |
| Q10 (ClickBench Q9)  |                     43.022 |
| Q11 (ClickBench Q10) |                     57.306 |
| Q12 (ClickBench Q11) |                     56.440 |
| Q13 (ClickBench Q12) |                     55.097 |
| Q14 (ClickBench Q13) |                     62.341 |
| Q15 (ClickBench Q14) |                     58.393 |
| Q16 (ClickBench Q15) |                     54.975 |
| Q17 (ClickBench Q16) |                     71.808 |
| Q18 (ClickBench Q17) |                     55.098 |
| Q19 (ClickBench Q18) |                     53.689 |
| Q20 (ClickBench Q19) |                     74.277 |
| Q21 (ClickBench Q20) |                     80.967 |
| Q22 (ClickBench Q21) |                     77.706 |
| Q23 (ClickBench Q22) |                     87.180 |
| Q24 (ClickBench Q23) |                     84.996 |
| Q25 (ClickBench Q24) |                     61.290 |
| Q26 (ClickBench Q25) |                     57.684 |
| Q27 (ClickBench Q26) |                     57.251 |
| Q28 (ClickBench Q27) |                     59.491 |
| Q29 (ClickBench Q28) |                     71.378 |
| Q30 (ClickBench Q29) |                     58.886 |
| Q31 (ClickBench Q30) |                     51.410 |
| Q32 (ClickBench Q31) |                     54.402 |
| Q33 (ClickBench Q32) |                     56.688 |
| Q34 (ClickBench Q33) |                     55.245 |
| Q35 (ClickBench Q34) |                     53.637 |
| Q36 (ClickBench Q35) |                     54.502 |
| Q37 (ClickBench Q36) |                     63.863 |
| Q38 (ClickBench Q37) |                     57.525 |
| Q39 (ClickBench Q38) |                     79.917 |
| Q40 (ClickBench Q39) |                     58.740 |
| Q41 (ClickBench Q40) |                     87.355 |
| Q42 (ClickBench Q41) |                     87.058 |
| Q43 (ClickBench Q42) |                     59.216 |

### Latency of Timer Execution [ms]
| Queries              |   pgduckdb-1-1-1-1-1 |
|:---------------------|---------------------:|
| Q1 (ClickBench Q0)   |             62559.01 |
| Q2 (ClickBench Q1)   |             56156.87 |
| Q3 (ClickBench Q2)   |             49716.16 |
| Q4 (ClickBench Q3)   |             56077.32 |
| Q5 (ClickBench Q4)   |             50588.03 |
| Q6 (ClickBench Q5)   |             51360.32 |
| Q7 (ClickBench Q6)   |             37588.48 |
| Q8 (ClickBench Q7)   |             36823.18 |
| Q9 (ClickBench Q8)   |             48155.98 |
| Q10 (ClickBench Q9)  |             43022.35 |
| Q11 (ClickBench Q10) |             57306.14 |
| Q12 (ClickBench Q11) |             56439.80 |
| Q13 (ClickBench Q12) |             55096.56 |
| Q14 (ClickBench Q13) |             62340.57 |
| Q15 (ClickBench Q14) |             58393.22 |
| Q16 (ClickBench Q15) |             54974.59 |
| Q17 (ClickBench Q16) |             71807.67 |
| Q18 (ClickBench Q17) |             55098.33 |
| Q19 (ClickBench Q18) |             53688.95 |
| Q20 (ClickBench Q19) |             74276.86 |
| Q21 (ClickBench Q20) |             80967.46 |
| Q22 (ClickBench Q21) |             77706.06 |
| Q23 (ClickBench Q22) |             87180.03 |
| Q24 (ClickBench Q23) |             84996.23 |
| Q25 (ClickBench Q24) |             61289.82 |
| Q26 (ClickBench Q25) |             57683.59 |
| Q27 (ClickBench Q26) |             57251.26 |
| Q28 (ClickBench Q27) |             59491.06 |
| Q29 (ClickBench Q28) |             71378.03 |
| Q30 (ClickBench Q29) |             58886.04 |
| Q31 (ClickBench Q30) |             51410.23 |
| Q32 (ClickBench Q31) |             54402.05 |
| Q33 (ClickBench Q32) |             56687.86 |
| Q34 (ClickBench Q33) |             55244.64 |
| Q35 (ClickBench Q34) |             53636.76 |
| Q36 (ClickBench Q35) |             54502.39 |
| Q37 (ClickBench Q36) |             63863.00 |
| Q38 (ClickBench Q37) |             57525.01 |
| Q39 (ClickBench Q38) |             79917.49 |
| Q40 (ClickBench Q39) |             58739.57 |
| Q41 (ClickBench Q40) |             87354.83 |
| Q42 (ClickBench Q41) |             87058.21 |
| Q43 (ClickBench Q42) |             59216.42 |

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
