## Show Summary

### Workload
ClickBench Queries (hits (all rows))
* Type: clickbench
* Duration: 2587s 
* Code: 1796853192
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
  * disk:1207615
  * datadisk:99900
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
    * code:1796853192

### Ingestion
* PostgreSQL-1: 4 of 4 units ok

### SUT Container Restarts
* bexhoma-sut-postgresql-1-1796853192-67cf54bf66-g4zsp: 0

### Workflow

#### Actual

* DBMS PostgreSQL-1 - Experiment 1 Client 1: clickbench (1 pods)

#### Planned

* DBMS PostgreSQL-1 - Experiment 1 Client 1: clickbench (1 pods)

### Loading

#### Per Run

| DBMS           |   experiment_run |   SF |   time_load |   time_preload |   time_generate |   time_ingest |   time_postload |   loading_pods |   threads | tenant_id   | type_tenants   |   num_tenants | vol_tenants   |   Throughput [SF/h] | loading_inherited   |
|:---------------|-----------------:|-----:|------------:|---------------:|----------------:|--------------:|----------------:|---------------:|----------:|:------------|:---------------|--------------:|:--------------|--------------------:|:--------------------|
| PostgreSQL-1-1 |                1 |    1 |      943.00 |           3.00 |           12.00 |        414.00 |          291.00 |              4 |         0 |             | None           |             0 | False         |                3.82 | False               |

### Benchmarking

#### Per Connection

| connection           | phase            | job                |   experiment_run |   client |   benchmark_run |   child |   SF |   num_of_queries |   num_of_executions |   time [s] |   Geo Times [s] |   Power@Size [~Q/h] |   Throughput@Size |   tenant_id |
|:---------------------|:-----------------|:-------------------|-----------------:|---------:|----------------:|--------:|-----:|-----------------:|--------------------:|-----------:|----------------:|--------------------:|------------------:|------------:|
| postgresql-1-1-1-1-1 | postgresql-1-1-1 | postgresql-1-1-1-1 |                1 |        1 |               1 |       1 | 1.00 |               43 |                  43 |       1393 |           27.25 |              132.11 |            111.13 |          -1 |

#### Per Phase

| DBMS             | phase            |   experiment_run |   client |   benchmark_run |   pod_count |   SF |   num_of_queries |   num_of_executions |   time [s] |   Geo Times [s] |   Power@Size [~Q/h] |   Throughput@Size |   tenant_id |
|:-----------------|:-----------------|-----------------:|---------:|----------------:|------------:|-----:|-----------------:|--------------------:|-----------:|----------------:|--------------------:|------------------:|------------:|
| postgresql-1-1-1 | postgresql-1-1-1 |                1 |        1 |               1 |           1 | 1.00 |               43 |                  43 |       1393 |           27.25 |              132.11 |            111.13 |          -1 |

#### Query Completion per Phase

| phase            |   pods | Q1 (ClickBench Q0)   | Q2 (ClickBench Q1)   | Q3 (ClickBench Q2)   | Q4 (ClickBench Q3)   | Q5 (ClickBench Q4)   | Q6 (ClickBench Q5)   | Q7 (ClickBench Q6)   | Q8 (ClickBench Q7)   | Q9 (ClickBench Q8)   | Q10 (ClickBench Q9)   | Q11 (ClickBench Q10)   | Q12 (ClickBench Q11)   | Q13 (ClickBench Q12)   | Q14 (ClickBench Q13)   | Q15 (ClickBench Q14)   | Q16 (ClickBench Q15)   | Q17 (ClickBench Q16)   | Q18 (ClickBench Q17)   | Q19 (ClickBench Q18)   | Q20 (ClickBench Q19)   | Q21 (ClickBench Q20)   | Q22 (ClickBench Q21)   | Q23 (ClickBench Q22)   | Q24 (ClickBench Q23)   | Q25 (ClickBench Q24)   | Q26 (ClickBench Q25)   | Q27 (ClickBench Q26)   | Q28 (ClickBench Q27)   | Q29 (ClickBench Q28)   | Q30 (ClickBench Q29)   | Q31 (ClickBench Q30)   | Q32 (ClickBench Q31)   | Q33 (ClickBench Q32)   | Q34 (ClickBench Q33)   | Q35 (ClickBench Q34)   | Q36 (ClickBench Q35)   | Q37 (ClickBench Q36)   | Q38 (ClickBench Q37)   | Q39 (ClickBench Q38)   | Q40 (ClickBench Q39)   | Q41 (ClickBench Q40)   | Q42 (ClickBench Q41)   | Q43 (ClickBench Q42)   | complete   |
|:-----------------|-------:|:---------------------|:---------------------|:---------------------|:---------------------|:---------------------|:---------------------|:---------------------|:---------------------|:---------------------|:----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------|
| postgresql-1-1-1 |      1 | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                   | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | yes        |

Pods that completed each query, out of the pods the phase ran (`completed/pods`). Counted per phase, so a failure in one phase does not change another phase's row. `complete` = every pod completed every active query.

### ClickBench Runs [s]

| connection           |   queries run 1 |   run 1 sum [s] |   run 1 geo [s] |
|:---------------------|----------------:|----------------:|----------------:|
| postgresql-1-1-1-1-1 |              43 |        1391.394 |          27.251 |

Run 1 = first run of each query; the queries ran fewer than three times (-xqr), so there is no hot run. No caches are dropped before run 1. Sum and geometric mean over the queries with a value; `queries` counts them.

### ClickBench Runs per Query [s]

| Queries              |   postgresql-1-1-1-1-1 run 1 |
|:---------------------|-----------------------------:|
| Q1 (ClickBench Q0)   |                       20.305 |
| Q2 (ClickBench Q1)   |                       20.743 |
| Q3 (ClickBench Q2)   |                       20.426 |
| Q4 (ClickBench Q3)   |                       20.206 |
| Q5 (ClickBench Q4)   |                       30.355 |
| Q6 (ClickBench Q5)   |                       38.052 |
| Q7 (ClickBench Q6)   |                       21.489 |
| Q8 (ClickBench Q7)   |                       21.382 |
| Q9 (ClickBench Q8)   |                       35.717 |
| Q10 (ClickBench Q9)  |                       37.125 |
| Q11 (ClickBench Q10) |                       22.224 |
| Q12 (ClickBench Q11) |                       23.900 |
| Q13 (ClickBench Q12) |                       24.895 |
| Q14 (ClickBench Q13) |                       26.237 |
| Q15 (ClickBench Q14) |                       25.140 |
| Q16 (ClickBench Q15) |                       27.590 |
| Q17 (ClickBench Q16) |                      137.479 |
| Q18 (ClickBench Q17) |                       23.467 |
| Q19 (ClickBench Q18) |                       46.195 |
| Q20 (ClickBench Q19) |                       20.954 |
| Q21 (ClickBench Q20) |                       20.844 |
| Q22 (ClickBench Q21) |                       20.831 |
| Q23 (ClickBench Q22) |                       21.864 |
| Q24 (ClickBench Q23) |                       21.163 |
| Q25 (ClickBench Q24) |                       20.915 |
| Q26 (ClickBench Q25) |                       20.923 |
| Q27 (ClickBench Q26) |                       21.939 |
| Q28 (ClickBench Q27) |                       22.087 |
| Q29 (ClickBench Q28) |                       42.365 |
| Q30 (ClickBench Q29) |                       22.799 |
| Q31 (ClickBench Q30) |                       25.773 |
| Q32 (ClickBench Q31) |                       27.492 |
| Q33 (ClickBench Q32) |                      180.739 |
| Q34 (ClickBench Q33) |                       50.981 |
| Q35 (ClickBench Q34) |                       58.116 |
| Q36 (ClickBench Q35) |                       28.294 |
| Q37 (ClickBench Q36) |                       21.986 |
| Q38 (ClickBench Q37) |                       19.551 |
| Q39 (ClickBench Q38) |                       19.705 |
| Q40 (ClickBench Q39) |                       20.336 |
| Q41 (ClickBench Q40) |                       19.803 |
| Q42 (ClickBench Q41) |                       20.036 |
| Q43 (ClickBench Q42) |                       18.972 |

### Latency of Timer Execution [ms]
| Queries              |   postgresql-1-1-1-1-1 |
|:---------------------|-----------------------:|
| Q1 (ClickBench Q0)   |               20304.51 |
| Q2 (ClickBench Q1)   |               20743.02 |
| Q3 (ClickBench Q2)   |               20426.09 |
| Q4 (ClickBench Q3)   |               20206.18 |
| Q5 (ClickBench Q4)   |               30354.93 |
| Q6 (ClickBench Q5)   |               38051.77 |
| Q7 (ClickBench Q6)   |               21488.90 |
| Q8 (ClickBench Q7)   |               21382.10 |
| Q9 (ClickBench Q8)   |               35717.15 |
| Q10 (ClickBench Q9)  |               37124.68 |
| Q11 (ClickBench Q10) |               22223.71 |
| Q12 (ClickBench Q11) |               23900.05 |
| Q13 (ClickBench Q12) |               24894.74 |
| Q14 (ClickBench Q13) |               26236.75 |
| Q15 (ClickBench Q14) |               25139.71 |
| Q16 (ClickBench Q15) |               27590.08 |
| Q17 (ClickBench Q16) |              137479.49 |
| Q18 (ClickBench Q17) |               23467.49 |
| Q19 (ClickBench Q18) |               46195.31 |
| Q20 (ClickBench Q19) |               20953.99 |
| Q21 (ClickBench Q20) |               20844.47 |
| Q22 (ClickBench Q21) |               20830.50 |
| Q23 (ClickBench Q22) |               21863.72 |
| Q24 (ClickBench Q23) |               21163.03 |
| Q25 (ClickBench Q24) |               20914.54 |
| Q26 (ClickBench Q25) |               20923.14 |
| Q27 (ClickBench Q26) |               21939.10 |
| Q28 (ClickBench Q27) |               22086.52 |
| Q29 (ClickBench Q28) |               42364.98 |
| Q30 (ClickBench Q29) |               22799.46 |
| Q31 (ClickBench Q30) |               25772.82 |
| Q32 (ClickBench Q31) |               27491.95 |
| Q33 (ClickBench Q32) |              180739.01 |
| Q34 (ClickBench Q33) |               50981.00 |
| Q35 (ClickBench Q34) |               58116.24 |
| Q36 (ClickBench Q35) |               28294.43 |
| Q37 (ClickBench Q36) |               21986.04 |
| Q38 (ClickBench Q37) |               19550.76 |
| Q39 (ClickBench Q38) |               19705.26 |
| Q40 (ClickBench Q39) |               20336.30 |
| Q41 (ClickBench Q40) |               19802.70 |
| Q42 (ClickBench Q41) |               20035.94 |
| Q43 (ClickBench Q42) |               18971.80 |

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
