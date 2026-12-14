## Show Summary

### Workload
ClickBench Queries (hits (all rows))
* Type: clickbench
* Duration: 3909s 
* Code: 1796924159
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
  * disk:1291717
  * datadisk:99901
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
    * code:1796924159

### Ingestion
* PgDuckDB-1: 4 of 4 units ok

### SUT Container Restarts
* bexhoma-sut-pgduckdb-1-1796924159-8dff4897-llf9r: 0

### Workflow

#### Actual

* DBMS PgDuckDB-1 - Experiment 1 Client 1: clickbench (1 pods)

#### Planned

* DBMS PgDuckDB-1 - Experiment 1 Client 1: clickbench (1 pods)

### Loading

#### Per Run

| DBMS         |   experiment_run |   SF |   time_load |   time_preload |   time_generate |   time_ingest |   time_postload |   loading_pods |   threads | tenant_id   | type_tenants   |   num_tenants | vol_tenants   |   Throughput [SF/h] | loading_inherited   |
|:-------------|-----------------:|-----:|------------:|---------------:|----------------:|--------------:|----------------:|---------------:|----------:|:------------|:---------------|--------------:|:--------------|--------------------:|:--------------------|
| PgDuckDB-1-1 |                1 |    1 |     1100.00 |           3.00 |           11.00 |        465.00 |          389.00 |              4 |         0 |             | None           |             0 | False         |                3.27 | False               |

### Benchmarking

#### Per Connection

| connection         | phase          | job              |   experiment_run |   client |   benchmark_run |   child |   SF |   num_of_queries |   num_of_executions |   time [s] |   Geo Times [s] |   Power@Size [~Q/h] |   Throughput@Size |   tenant_id |
|:-------------------|:---------------|:-----------------|-----------------:|---------:|----------------:|--------:|-----:|-----------------:|--------------------:|-----------:|----------------:|--------------------:|------------------:|------------:|
| pgduckdb-1-1-1-1-1 | pgduckdb-1-1-1 | pgduckdb-1-1-1-1 |                1 |        1 |               1 |       1 | 1.00 |               43 |                  43 |       2564 |           58.62 |               61.42 |             60.37 |          -1 |

#### Per Phase

| DBMS           | phase          |   experiment_run |   client |   benchmark_run |   pod_count |   SF |   num_of_queries |   num_of_executions |   time [s] |   Geo Times [s] |   Power@Size [~Q/h] |   Throughput@Size |   tenant_id |
|:---------------|:---------------|-----------------:|---------:|----------------:|------------:|-----:|-----------------:|--------------------:|-----------:|----------------:|--------------------:|------------------:|------------:|
| pgduckdb-1-1-1 | pgduckdb-1-1-1 |                1 |        1 |               1 |           1 | 1.00 |               43 |                  43 |       2564 |           58.62 |               61.42 |             60.37 |          -1 |

#### Query Completion per Phase

| phase          |   pods | Q1 (ClickBench Q0)   | Q2 (ClickBench Q1)   | Q3 (ClickBench Q2)   | Q4 (ClickBench Q3)   | Q5 (ClickBench Q4)   | Q6 (ClickBench Q5)   | Q7 (ClickBench Q6)   | Q8 (ClickBench Q7)   | Q9 (ClickBench Q8)   | Q10 (ClickBench Q9)   | Q11 (ClickBench Q10)   | Q12 (ClickBench Q11)   | Q13 (ClickBench Q12)   | Q14 (ClickBench Q13)   | Q15 (ClickBench Q14)   | Q16 (ClickBench Q15)   | Q17 (ClickBench Q16)   | Q18 (ClickBench Q17)   | Q19 (ClickBench Q18)   | Q20 (ClickBench Q19)   | Q21 (ClickBench Q20)   | Q22 (ClickBench Q21)   | Q23 (ClickBench Q22)   | Q24 (ClickBench Q23)   | Q25 (ClickBench Q24)   | Q26 (ClickBench Q25)   | Q27 (ClickBench Q26)   | Q28 (ClickBench Q27)   | Q29 (ClickBench Q28)   | Q30 (ClickBench Q29)   | Q31 (ClickBench Q30)   | Q32 (ClickBench Q31)   | Q33 (ClickBench Q32)   | Q34 (ClickBench Q33)   | Q35 (ClickBench Q34)   | Q36 (ClickBench Q35)   | Q37 (ClickBench Q36)   | Q38 (ClickBench Q37)   | Q39 (ClickBench Q38)   | Q40 (ClickBench Q39)   | Q41 (ClickBench Q40)   | Q42 (ClickBench Q41)   | Q43 (ClickBench Q42)   | complete   |
|:---------------|-------:|:---------------------|:---------------------|:---------------------|:---------------------|:---------------------|:---------------------|:---------------------|:---------------------|:---------------------|:----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------|
| pgduckdb-1-1-1 |      1 | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                   | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | yes        |

Pods that completed each query, out of the pods the phase ran (`completed/pods`). Counted per phase, so a failure in one phase does not change another phase's row. `complete` = every pod completed every active query.

### ClickBench Runs [s]

| connection         |   queries run 1 |   run 1 sum [s] |   run 1 geo [s] |
|:-------------------|----------------:|----------------:|----------------:|
| pgduckdb-1-1-1-1-1 |              43 |        2561.935 |          58.614 |

Run 1 = first run of each query; the queries ran fewer than three times (-xqr), so there is no hot run. No caches are dropped before run 1. Sum and geometric mean over the queries with a value; `queries` counts them.

### ClickBench Runs per Query [s]

| Queries              |   pgduckdb-1-1-1-1-1 run 1 |
|:---------------------|---------------------------:|
| Q1 (ClickBench Q0)   |                     56.409 |
| Q2 (ClickBench Q1)   |                     50.554 |
| Q3 (ClickBench Q2)   |                     50.588 |
| Q4 (ClickBench Q3)   |                     61.584 |
| Q5 (ClickBench Q4)   |                     64.938 |
| Q6 (ClickBench Q5)   |                     56.966 |
| Q7 (ClickBench Q6)   |                     59.938 |
| Q8 (ClickBench Q7)   |                     54.123 |
| Q9 (ClickBench Q8)   |                     57.125 |
| Q10 (ClickBench Q9)  |                     57.620 |
| Q11 (ClickBench Q10) |                     71.384 |
| Q12 (ClickBench Q11) |                     53.772 |
| Q13 (ClickBench Q12) |                     53.646 |
| Q14 (ClickBench Q13) |                     52.190 |
| Q15 (ClickBench Q14) |                     51.739 |
| Q16 (ClickBench Q15) |                     52.266 |
| Q17 (ClickBench Q16) |                     56.416 |
| Q18 (ClickBench Q17) |                     62.766 |
| Q19 (ClickBench Q18) |                     56.914 |
| Q20 (ClickBench Q19) |                     67.656 |
| Q21 (ClickBench Q20) |                     70.624 |
| Q22 (ClickBench Q21) |                     77.066 |
| Q23 (ClickBench Q22) |                     87.017 |
| Q24 (ClickBench Q23) |                     92.002 |
| Q25 (ClickBench Q24) |                     54.518 |
| Q26 (ClickBench Q25) |                     43.821 |
| Q27 (ClickBench Q26) |                     41.387 |
| Q28 (ClickBench Q27) |                     40.233 |
| Q29 (ClickBench Q28) |                     56.658 |
| Q30 (ClickBench Q29) |                     46.843 |
| Q31 (ClickBench Q30) |                     46.677 |
| Q32 (ClickBench Q31) |                     54.117 |
| Q33 (ClickBench Q32) |                     59.211 |
| Q34 (ClickBench Q33) |                     54.750 |
| Q35 (ClickBench Q34) |                     57.085 |
| Q36 (ClickBench Q35) |                     63.712 |
| Q37 (ClickBench Q36) |                     72.152 |
| Q38 (ClickBench Q37) |                     66.477 |
| Q39 (ClickBench Q38) |                     79.759 |
| Q40 (ClickBench Q39) |                     55.539 |
| Q41 (ClickBench Q40) |                     77.800 |
| Q42 (ClickBench Q41) |                     56.690 |
| Q43 (ClickBench Q42) |                     59.202 |

### Latency of Timer Execution [ms]
| Queries              |   pgduckdb-1-1-1-1-1 |
|:---------------------|---------------------:|
| Q1 (ClickBench Q0)   |             56408.88 |
| Q2 (ClickBench Q1)   |             50554.06 |
| Q3 (ClickBench Q2)   |             50587.66 |
| Q4 (ClickBench Q3)   |             61584.11 |
| Q5 (ClickBench Q4)   |             64937.88 |
| Q6 (ClickBench Q5)   |             56965.54 |
| Q7 (ClickBench Q6)   |             59938.31 |
| Q8 (ClickBench Q7)   |             54123.37 |
| Q9 (ClickBench Q8)   |             57124.51 |
| Q10 (ClickBench Q9)  |             57620.25 |
| Q11 (ClickBench Q10) |             71383.59 |
| Q12 (ClickBench Q11) |             53771.94 |
| Q13 (ClickBench Q12) |             53646.44 |
| Q14 (ClickBench Q13) |             52189.97 |
| Q15 (ClickBench Q14) |             51738.98 |
| Q16 (ClickBench Q15) |             52265.64 |
| Q17 (ClickBench Q16) |             56415.61 |
| Q18 (ClickBench Q17) |             62765.74 |
| Q19 (ClickBench Q18) |             56914.27 |
| Q20 (ClickBench Q19) |             67655.75 |
| Q21 (ClickBench Q20) |             70624.05 |
| Q22 (ClickBench Q21) |             77065.56 |
| Q23 (ClickBench Q22) |             87017.48 |
| Q24 (ClickBench Q23) |             92002.49 |
| Q25 (ClickBench Q24) |             54518.37 |
| Q26 (ClickBench Q25) |             43820.99 |
| Q27 (ClickBench Q26) |             41387.37 |
| Q28 (ClickBench Q27) |             40232.88 |
| Q29 (ClickBench Q28) |             56657.83 |
| Q30 (ClickBench Q29) |             46843.41 |
| Q31 (ClickBench Q30) |             46677.20 |
| Q32 (ClickBench Q31) |             54117.42 |
| Q33 (ClickBench Q32) |             59211.40 |
| Q34 (ClickBench Q33) |             54749.90 |
| Q35 (ClickBench Q34) |             57084.78 |
| Q36 (ClickBench Q35) |             63711.51 |
| Q37 (ClickBench Q36) |             72152.34 |
| Q38 (ClickBench Q37) |             66477.13 |
| Q39 (ClickBench Q38) |             79759.32 |
| Q40 (ClickBench Q39) |             55539.18 |
| Q41 (ClickBench Q40) |             77799.96 |
| Q42 (ClickBench Q41) |             56689.93 |
| Q43 (ClickBench Q42) |             59201.97 |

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
