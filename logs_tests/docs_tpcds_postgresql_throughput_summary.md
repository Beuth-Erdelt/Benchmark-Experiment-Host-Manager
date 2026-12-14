## Show Summary

### Workload
TPC-DS Queries SF=1
* Type: tpcds
* Duration: 863s 
* Code: 1796916796
* This includes the reading queries of TPC-DS.
* This experiment compares run time and resource consumption of TPC-DS queries in different DBMS.
  * TPC-DS (SF=1) data is loaded and benchmark is executed.
  * Query ordering is Q1 - Q99.
  * All instances use the same query parameters.
  * Timeout per query is 1200.
  * Data transfer volume per query is also measured.
  * Import sets indexes and constraints after loading and recomputes statistics.
  * Load durability is relaxed (-xld; restored after the load).
  * Experiment uses bexhoma version 0.13.6.
  * Experiment is limited to DBMS ['PostgreSQL'].
  * Import is handled by 8 processes (pods).
  * Loading is fixed to cl-worker38.
  * Benchmarking is fixed to cl-worker38.
  * SUT is fixed to cl-worker36.
  * Database uses ephemeral storage of size 50Gi.
  * Loading is tested with [8] threads, split into [8] pods.
  * Benchmarking is tested with [1] threads, split into [1] pods.
  * Benchmarking is run as [1, 2] times the number of benchmarking pods.
  * Experiment is run once.
  * Maximum DBMS across the whole cluster is 10.
  * Loading is not checked for idleness: that needs monitoring (-m or -mc).
  * Deployment parameter overrides: [({'kind': 'deployment', 'workload': 'bexhoma-deployment-postgres', 'config': '', 'container': 'dbms', 'param': 'random_page_cost', 'target': 'container'}, '1.1'), ({'kind': 'deployment', 'workload': 'bexhoma-deployment-postgres', 'config': '', 'container': 'dbms', 'param': 'effective_io_concurrency', 'target': 'container'}, '200'), ({'kind': 'deployment', 'workload': 'bexhoma-deployment-postgres', 'config': '', 'container': 'dbms', 'param': 'io_method', 'target': 'container'}, 'io_uring'), ({'kind': 'deployment', 'workload': 'bexhoma-deployment-postgres', 'config': '', 'container': 'dbms', 'param': 'max_parallel_workers_per_gather', 'target': 'container'}, '2'), ({'kind': 'deployment', 'workload': 'bexhoma-deployment-postgres', 'config': '', 'container': 'dbms', 'param': 'max_parallel_workers', 'target': 'container'}, '4'), ({'kind': 'deployment', 'workload': 'bexhoma-deployment-postgres', 'config': '', 'container': 'dbms', 'param': 'max_worker_processes', 'target': 'container'}, '6'), ({'kind': 'deployment', 'workload': 'bexhoma-deployment-postgres', 'config': '', 'container': 'dbms', 'param': 'shared_buffers', 'target': 'container'}, '20GB'), ({'kind': 'deployment', 'workload': 'bexhoma-deployment-postgres', 'config': '', 'container': 'dbms', 'param': 'effective_cache_size', 'target': 'container'}, '48GB'), ({'kind': 'deployment', 'workload': 'bexhoma-deployment-postgres', 'config': '', 'container': 'dbms', 'param': 'work_mem', 'target': 'container'}, '1GB'), ({'kind': 'deployment', 'workload': 'bexhoma-deployment-postgres', 'config': '', 'container': 'dbms', 'param': 'maintenance_work_mem', 'target': 'container'}, '2GB')].
  * SUT requests 4 CPU and 64Gi RAM. RAM limit is 64Gi.

### Connections
* postgresql-1-1-1-1-1 uses docker image postgres:18.6
  * RAM:2164173156352
  * CPU:INTEL(R) XEON(R) PLATINUM 8570
  * Cores:224
  * host:6.8.0-147-generic
  * node:cl-worker36
  * disk:1130624
  * datadisk:5790
  * volume_size:1.8T
  * volume_used:1.1T
  * cpu_list:0-223
  * args:['-c', 'max_connections=640', '-c', 'max_worker_processes=6', '-c', 'max_parallel_workers=4', '-c', 'max_parallel_workers_per_gather=2', '-c', 'max_parallel_maintenance_workers=4', '-c', 'shared_buffers=20GB', '-c', 'effective_cache_size=48GB', '-c', 'work_mem=1GB', '-c', 'maintenance_work_mem=2GB', '-c', 'autovacuum=off', '-c', 'wal_level=minimal', '-c', 'max_wal_senders=0', '-c', 'max_wal_size=32GB', '-c', 'checkpoint_timeout=1h', '-c', 'checkpoint_completion_target=1.0', '-c', 'lock_timeout=30s', '-c', 'idle_in_transaction_session_timeout=30000', '-c', 'random_page_cost=1.1', '-c', 'effective_io_concurrency=200', '-c', 'io_method=io_uring']
  * requests_cpu:4
  * requests_memory:64Gi
  * limits_memory:64Gi
  * resources_total: 4.0 CPU, 64.0 GiB RAM requested in 1 pods
    * sut: 1 x, 4.0 CPU, 64.0 GiB RAM
  * load_durability: relaxed
  * eval_parameters
    * code:1796916796
* postgresql-1-1-2-1-1 uses docker image postgres:18.6
  * RAM:2164173156352
  * CPU:INTEL(R) XEON(R) PLATINUM 8570
  * Cores:224
  * host:6.8.0-147-generic
  * node:cl-worker36
  * disk:1135858
  * datadisk:5790
  * volume_size:1.8T
  * volume_used:1.1T
  * cpu_list:0-223
  * args:['-c', 'max_connections=640', '-c', 'max_worker_processes=6', '-c', 'max_parallel_workers=4', '-c', 'max_parallel_workers_per_gather=2', '-c', 'max_parallel_maintenance_workers=4', '-c', 'shared_buffers=20GB', '-c', 'effective_cache_size=48GB', '-c', 'work_mem=1GB', '-c', 'maintenance_work_mem=2GB', '-c', 'autovacuum=off', '-c', 'wal_level=minimal', '-c', 'max_wal_senders=0', '-c', 'max_wal_size=32GB', '-c', 'checkpoint_timeout=1h', '-c', 'checkpoint_completion_target=1.0', '-c', 'lock_timeout=30s', '-c', 'idle_in_transaction_session_timeout=30000', '-c', 'random_page_cost=1.1', '-c', 'effective_io_concurrency=200', '-c', 'io_method=io_uring']
  * requests_cpu:4
  * requests_memory:64Gi
  * limits_memory:64Gi
  * resources_total: 4.0 CPU, 64.0 GiB RAM requested in 1 pods
    * sut: 1 x, 4.0 CPU, 64.0 GiB RAM
  * load_durability: relaxed
  * eval_parameters
    * code:1796916796
* postgresql-1-1-2-1-2 uses docker image postgres:18.6
  * RAM:2164173156352
  * CPU:INTEL(R) XEON(R) PLATINUM 8570
  * Cores:224
  * host:6.8.0-147-generic
  * node:cl-worker36
  * disk:1135858
  * datadisk:5790
  * volume_size:1.8T
  * volume_used:1.1T
  * cpu_list:0-223
  * args:['-c', 'max_connections=640', '-c', 'max_worker_processes=6', '-c', 'max_parallel_workers=4', '-c', 'max_parallel_workers_per_gather=2', '-c', 'max_parallel_maintenance_workers=4', '-c', 'shared_buffers=20GB', '-c', 'effective_cache_size=48GB', '-c', 'work_mem=1GB', '-c', 'maintenance_work_mem=2GB', '-c', 'autovacuum=off', '-c', 'wal_level=minimal', '-c', 'max_wal_senders=0', '-c', 'max_wal_size=32GB', '-c', 'checkpoint_timeout=1h', '-c', 'checkpoint_completion_target=1.0', '-c', 'lock_timeout=30s', '-c', 'idle_in_transaction_session_timeout=30000', '-c', 'random_page_cost=1.1', '-c', 'effective_io_concurrency=200', '-c', 'io_method=io_uring']
  * requests_cpu:4
  * requests_memory:64Gi
  * limits_memory:64Gi
  * resources_total: 4.0 CPU, 64.0 GiB RAM requested in 1 pods
    * sut: 1 x, 4.0 CPU, 64.0 GiB RAM
  * load_durability: relaxed
  * eval_parameters
    * code:1796916796

### Ingestion
* PostgreSQL-1: 39 of 39 units ok

### SUT Container Restarts
* bexhoma-sut-postgresql-1-1796916796-5996bdffcc-dtdk9: 0

### Workflow

#### Actual

* DBMS PostgreSQL-1 - Experiment 1 Client 1: tpcds (1 pods)
* DBMS PostgreSQL-1 - Experiment 1 Client 2: tpcds (2 pods)

#### Planned

* DBMS PostgreSQL-1 - Experiment 1 Client 1: tpcds (1 pods)
* DBMS PostgreSQL-1 - Experiment 1 Client 2: tpcds (2 pods)

### Loading

#### Per Run

| DBMS           |   experiment_run |   SF |   time_load |   time_preload |   time_generate |   time_ingest |   time_postload |   loading_pods |   threads | tenant_id   | type_tenants   |   num_tenants | vol_tenants   |   Throughput [SF/h] | loading_inherited   |
|:---------------|-----------------:|-----:|------------:|---------------:|----------------:|--------------:|----------------:|---------------:|----------:|:------------|:---------------|--------------:|:--------------|--------------------:|:--------------------|
| PostgreSQL-1-1 |                1 |    1 |      100.00 |           3.00 |            1.00 |         44.00 |           44.00 |              8 |         0 |             | None           |             0 | False         |               36.00 | False               |

### Benchmarking

#### Per Connection

| connection           | phase            | job                |   experiment_run |   client |   benchmark_run |   child |   SF |   num_of_queries |   num_of_executions |   time [s] |   Geo Times [s] |   Power@Size [~Q/h] |   Throughput@Size |   tenant_id |
|:---------------------|:-----------------|:-------------------|-----------------:|---------:|----------------:|--------:|-----:|-----------------:|--------------------:|-----------:|----------------:|--------------------:|------------------:|------------:|
| postgresql-1-1-1-1-1 | postgresql-1-1-1 | postgresql-1-1-1-1 |                1 |        1 |               1 |       1 | 1.00 |               99 |                  99 |        173 |            0.36 |            10170.05 |           2060.12 |          -1 |
| postgresql-1-1-2-1-1 | postgresql-1-1-2 | postgresql-1-1-2-1 |                1 |        2 |               1 |       1 | 1.00 |               99 |                  99 |        186 |            0.38 |             9612.58 |           1916.13 |          -1 |
| postgresql-1-1-2-1-2 | postgresql-1-1-2 | postgresql-1-1-2-1 |                1 |        2 |               1 |       2 | 1.00 |               99 |                  99 |        180 |            0.39 |             9483.93 |           1980.00 |          -1 |

#### Per Phase

| DBMS             | phase            |   experiment_run |   client |   benchmark_run |   pod_count |   SF |   num_of_queries |   num_of_executions |   time [s] |   Geo Times [s] |   Power@Size [~Q/h] |   Throughput@Size |   tenant_id |
|:-----------------|:-----------------|-----------------:|---------:|----------------:|------------:|-----:|-----------------:|--------------------:|-----------:|----------------:|--------------------:|------------------:|------------:|
| postgresql-1-1-1 | postgresql-1-1-1 |                1 |        1 |               1 |           1 | 1.00 |               99 |                  99 |        173 |            0.36 |            10170.05 |           2060.12 |          -1 |
| postgresql-1-1-2 | postgresql-1-1-2 |                1 |        2 |               1 |           2 | 1.00 |              198 |                 198 |        186 |            0.39 |             9548.04 |           3832.26 |          -1 |

#### Query Completion per Phase

| phase            |   pods | TPC-DS Q1   | TPC-DS Q2   | TPC-DS Q3   | TPC-DS Q4   | TPC-DS Q5   | TPC-DS Q6   | TPC-DS Q7   | TPC-DS Q8   | TPC-DS Q9   | TPC-DS Q10   | TPC-DS Q11   | TPC-DS Q12   | TPC-DS Q13   | TPC-DS Q14a+b   | TPC-DS Q15   | TPC-DS Q16   | TPC-DS Q17   | TPC-DS Q18   | TPC-DS Q19   | TPC-DS Q20   | TPC-DS Q21   | TPC-DS Q22   | TPC-DS Q23a+b   | TPC-DS Q24a+b   | TPC-DS Q25   | TPC-DS Q26   | TPC-DS Q27   | TPC-DS Q28   | TPC-DS Q29   | TPC-DS Q30   | TPC-DS Q31   | TPC-DS Q32   | TPC-DS Q33   | TPC-DS Q34   | TPC-DS Q35   | TPC-DS Q36   | TPC-DS Q37   | TPC-DS Q38   | TPC-DS Q39a+b   | TPC-DS Q40   | TPC-DS Q41   | TPC-DS Q42   | TPC-DS Q43   | TPC-DS Q44   | TPC-DS Q45   | TPC-DS Q46   | TPC-DS Q47   | TPC-DS Q48   | TPC-DS Q49   | TPC-DS Q50   | TPC-DS Q51   | TPC-DS Q52   | TPC-DS Q53   | TPC-DS Q54   | TPC-DS Q55   | TPC-DS Q56   | TPC-DS Q57   | TPC-DS Q58   | TPC-DS Q59   | TPC-DS Q60   | TPC-DS Q61   | TPC-DS Q62   | TPC-DS Q63   | TPC-DS Q64   | TPC-DS Q65   | TPC-DS Q66   | TPC-DS Q67   | TPC-DS Q68   | TPC-DS Q69   | TPC-DS Q70   | TPC-DS Q71   | TPC-DS Q72   | TPC-DS Q73   | TPC-DS Q74   | TPC-DS Q75   | TPC-DS Q76   | TPC-DS Q77   | TPC-DS Q78   | TPC-DS Q79   | TPC-DS Q80   | TPC-DS Q81   | TPC-DS Q82   | TPC-DS Q83   | TPC-DS Q84   | TPC-DS Q85   | TPC-DS Q86   | TPC-DS Q87   | TPC-DS Q88   | TPC-DS Q89   | TPC-DS Q90   | TPC-DS Q91   | TPC-DS Q92   | TPC-DS Q93   | TPC-DS Q94   | TPC-DS Q95   | TPC-DS Q96   | TPC-DS Q97   | TPC-DS Q98   | TPC-DS Q99   | complete   |
|:-----------------|-------:|:------------|:------------|:------------|:------------|:------------|:------------|:------------|:------------|:------------|:-------------|:-------------|:-------------|:-------------|:----------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:----------------|:----------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:----------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-----------|
| postgresql-1-1-1 |      1 | 1/1         | 1/1         | 1/1         | 1/1         | 1/1         | 1/1         | 1/1         | 1/1         | 1/1         | 1/1          | 1/1          | 1/1          | 1/1          | 1/1             | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1             | 1/1             | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1             | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | yes        |
| postgresql-1-1-2 |      2 | 2/2         | 2/2         | 2/2         | 2/2         | 2/2         | 2/2         | 2/2         | 2/2         | 2/2         | 2/2          | 2/2          | 2/2          | 2/2          | 2/2             | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2             | 2/2             | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2             | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | yes        |

Pods that completed each query, out of the pods the phase ran (`completed/pods`). Counted per phase, so a failure in one phase does not change another phase's row. `complete` = every pod completed every active query.

### Latency of Timer Execution [ms]
| Queries       |   postgresql-1-1-1-1-1 |   postgresql-1-1-2-1-1 |   postgresql-1-1-2-1-2 |
|:--------------|-----------------------:|-----------------------:|-----------------------:|
| TPC-DS Q1     |                 131.58 |                 109.88 |                 105.44 |
| TPC-DS Q2     |                 448.14 |                 372.08 |                 370.74 |
| TPC-DS Q3     |                 125.46 |                 110.17 |                 142.97 |
| TPC-DS Q4     |                6243.46 |                6592.04 |                6322.34 |
| TPC-DS Q5     |                 541.37 |                 684.99 |                 527.29 |
| TPC-DS Q6     |               54431.97 |               60643.49 |               57001.60 |
| TPC-DS Q7     |                 369.16 |                 340.28 |                 429.52 |
| TPC-DS Q8     |                  51.79 |                  52.14 |                  64.85 |
| TPC-DS Q9     |                2097.26 |                2086.20 |                2126.95 |
| TPC-DS Q10    |                1176.44 |                 996.69 |                1018.54 |
| TPC-DS Q11    |                3489.55 |                3549.67 |                3514.59 |
| TPC-DS Q12    |                  58.94 |                  60.17 |                  60.04 |
| TPC-DS Q13    |                 554.71 |                 555.26 |                 565.58 |
| TPC-DS Q14a+b |                2427.45 |                3220.99 |                2460.74 |
| TPC-DS Q15    |                 107.05 |                 106.59 |                 111.71 |
| TPC-DS Q16    |                 215.59 |                 204.77 |                 220.26 |
| TPC-DS Q17    |                 284.12 |                 289.39 |                 293.50 |
| TPC-DS Q18    |                 373.88 |                 379.80 |                 378.57 |
| TPC-DS Q19    |                 140.64 |                 138.93 |                 211.37 |
| TPC-DS Q20    |                  88.84 |                 209.91 |                 108.37 |
| TPC-DS Q21    |                 263.00 |                 275.51 |                 272.03 |
| TPC-DS Q22    |                3119.78 |                3046.14 |                3123.97 |
| TPC-DS Q23a+b |                3458.52 |                3809.39 |                3733.69 |
| TPC-DS Q24a+b |                 614.02 |                 582.59 |                 543.80 |
| TPC-DS Q25    |                 277.90 |                 305.50 |                 292.88 |
| TPC-DS Q26    |                 228.30 |                 230.35 |                 221.38 |
| TPC-DS Q27    |                 337.20 |                 374.11 |                 397.23 |
| TPC-DS Q28    |                1714.22 |                1874.37 |                1765.52 |
| TPC-DS Q29    |                 293.64 |                 328.14 |                 332.35 |
| TPC-DS Q30    |                8593.14 |               10031.75 |                9621.74 |
| TPC-DS Q31    |                1506.27 |                1650.16 |                1589.33 |
| TPC-DS Q32    |                 103.75 |                 106.58 |                 111.92 |
| TPC-DS Q33    |                 336.85 |                 379.81 |                 366.15 |
| TPC-DS Q34    |                  21.36 |                  29.85 |                  24.35 |
| TPC-DS Q35    |                1073.42 |                1440.53 |                1196.36 |
| TPC-DS Q36    |                 311.19 |                 333.93 |                 331.41 |
| TPC-DS Q37    |                 375.13 |                 410.65 |                 403.85 |
| TPC-DS Q38    |                 948.58 |                1042.89 |                1004.49 |
| TPC-DS Q39a+b |                2189.82 |                2647.36 |                2527.91 |
| TPC-DS Q40    |                 104.09 |                 117.94 |                 117.55 |
| TPC-DS Q41    |                 812.51 |                 915.99 |                 862.11 |
| TPC-DS Q42    |                 103.03 |                 197.95 |                 104.03 |
| TPC-DS Q43    |                  22.28 |                  24.70 |                  24.25 |
| TPC-DS Q44    |                 380.31 |                 410.01 |                 414.21 |
| TPC-DS Q45    |                  71.95 |                  84.85 |                  83.82 |
| TPC-DS Q46    |                  28.71 |                  30.43 |                  32.19 |
| TPC-DS Q47    |                1795.35 |                1942.60 |                1854.35 |
| TPC-DS Q48    |                 535.66 |                 595.93 |                 585.06 |
| TPC-DS Q49    |                 487.02 |                 712.97 |                 520.77 |
| TPC-DS Q50    |                 348.95 |                 657.41 |                 429.86 |
| TPC-DS Q51    |                 790.47 |                 815.93 |                 843.18 |
| TPC-DS Q52    |                 100.49 |                 102.78 |                 105.45 |
| TPC-DS Q53    |                 131.59 |                 126.62 |                 135.17 |
| TPC-DS Q54    |                 281.13 |                 352.26 |                 306.29 |
| TPC-DS Q55    |                  97.98 |                  99.21 |                 103.19 |
| TPC-DS Q56    |                 352.49 |                 352.91 |                 378.88 |
| TPC-DS Q57    |                 822.00 |                 835.41 |                 944.75 |
| TPC-DS Q58    |                 328.73 |                 376.47 |                 369.99 |
| TPC-DS Q59    |                 476.62 |                 485.70 |                 534.25 |
| TPC-DS Q60    |                 374.27 |                 367.50 |                 420.81 |
| TPC-DS Q61    |                 119.86 |                 125.78 |                 128.25 |
| TPC-DS Q62    |                 101.96 |                 108.77 |                 129.94 |
| TPC-DS Q63    |                 126.44 |                 128.48 |                 209.19 |
| TPC-DS Q64    |                 735.41 |                 771.05 |                 927.70 |
| TPC-DS Q65    |                 579.29 |                 581.10 |                 805.57 |
| TPC-DS Q66    |                 184.41 |                 183.89 |                 189.45 |
| TPC-DS Q67    |                2838.19 |                2811.10 |                2902.49 |
| TPC-DS Q68    |                  33.75 |                  31.55 |                  32.87 |
| TPC-DS Q69    |                 127.08 |                 121.48 |                 125.42 |
| TPC-DS Q70    |                 401.17 |                 396.79 |                 457.22 |
| TPC-DS Q71    |                 288.32 |                 285.97 |                 307.20 |
| TPC-DS Q72    |                 992.86 |                 958.73 |                1497.40 |
| TPC-DS Q73    |                  26.56 |                  23.63 |                  25.00 |
| TPC-DS Q74    |                 936.52 |                 928.92 |                 941.01 |
| TPC-DS Q75    |                 674.39 |                 663.56 |                 677.14 |
| TPC-DS Q76    |                 219.03 |                 211.02 |                 231.95 |
| TPC-DS Q77    |                 319.64 |                 308.90 |                 390.11 |
| TPC-DS Q78    |                1162.68 |                1275.66 |                1151.08 |
| TPC-DS Q79    |                 118.87 |                 112.60 |                 120.56 |
| TPC-DS Q80    |                 679.38 |                 423.18 |                 449.43 |
| TPC-DS Q81    |               37123.96 |               39631.39 |               38661.58 |
| TPC-DS Q82    |                 393.79 |                 414.82 |                 410.52 |
| TPC-DS Q83    |                  77.50 |                  81.44 |                  78.40 |
| TPC-DS Q84    |                  21.55 |                  22.83 |                  21.33 |
| TPC-DS Q85    |                 299.23 |                 326.62 |                 330.88 |
| TPC-DS Q86    |                 194.61 |                 193.47 |                 220.01 |
| TPC-DS Q87    |                 947.40 |                1213.33 |                1039.11 |
| TPC-DS Q88    |                2281.69 |                2556.68 |                2487.70 |
| TPC-DS Q89    |                 146.87 |                 151.92 |                 153.46 |
| TPC-DS Q90    |                 107.85 |                 108.73 |                 110.48 |
| TPC-DS Q91    |                 129.81 |                 141.15 |                 137.34 |
| TPC-DS Q92    |                  49.63 |                  45.91 |                  48.74 |
| TPC-DS Q93    |                 275.29 |                 226.35 |                 244.80 |
| TPC-DS Q94    |                 137.32 |                 141.14 |                 140.71 |
| TPC-DS Q95    |                3072.39 |                2991.94 |                3366.84 |
| TPC-DS Q96    |                 111.15 |                 109.02 |                 111.07 |
| TPC-DS Q97    |                 380.53 |                 385.02 |                 408.69 |
| TPC-DS Q98    |                 149.82 |                 154.51 |                 256.07 |
| TPC-DS Q99    |                 165.03 |                 170.47 |                 176.17 |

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
