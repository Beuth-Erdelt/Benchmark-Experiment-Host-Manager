## Show Summary

### Workload
TPC-DS Queries SF=1
* Type: tpcds
* Duration: 862s 
* Code: 1796558163
* This includes the reading queries of TPC-DS.
* This experiment compares run time and resource consumption of TPC-DS queries in different DBMS.
  * TPC-DS (SF=1) data is loaded and benchmark is executed.
  * Query ordering is Q1 - Q99.
  * All instances use the same query parameters.
  * Timeout per query is 1200.
  * Data transfer volume per query is also measured.
  * Import sets indexes and constraints after loading and recomputes statistics.
  * Load durability is relaxed (-xld; restored after the load).
  * Experiment uses bexhoma version 0.13.5.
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
  * disk:972238
  * datadisk:5787
  * volume_size:1.8T
  * volume_used:950G
  * cpu_list:0-223
  * args:['-c', 'max_connections=640', '-c', 'max_worker_processes=6', '-c', 'max_parallel_workers=4', '-c', 'max_parallel_workers_per_gather=2', '-c', 'max_parallel_maintenance_workers=4', '-c', 'shared_buffers=20GB', '-c', 'effective_cache_size=48GB', '-c', 'work_mem=1GB', '-c', 'maintenance_work_mem=2GB', '-c', 'autovacuum=off', '-c', 'wal_level=minimal', '-c', 'max_wal_senders=0', '-c', 'max_wal_size=32GB', '-c', 'checkpoint_timeout=1h', '-c', 'checkpoint_completion_target=1.0', '-c', 'lock_timeout=30s', '-c', 'idle_in_transaction_session_timeout=30000', '-c', 'random_page_cost=1.1', '-c', 'effective_io_concurrency=200', '-c', 'io_method=io_uring']
  * requests_cpu:4
  * requests_memory:64Gi
  * limits_memory:64Gi
  * resources_total: 4.0 CPU, 64.0 GiB RAM requested in 1 pods
    * sut: 1 x, 4.0 CPU, 64.0 GiB RAM
  * load_durability: relaxed
  * eval_parameters
    * code:1796558163
* postgresql-1-1-2-1-1 uses docker image postgres:18.6
  * RAM:2164173156352
  * CPU:INTEL(R) XEON(R) PLATINUM 8570
  * Cores:224
  * host:6.8.0-147-generic
  * node:cl-worker36
  * disk:972239
  * datadisk:5787
  * volume_size:1.8T
  * volume_used:950G
  * cpu_list:0-223
  * args:['-c', 'max_connections=640', '-c', 'max_worker_processes=6', '-c', 'max_parallel_workers=4', '-c', 'max_parallel_workers_per_gather=2', '-c', 'max_parallel_maintenance_workers=4', '-c', 'shared_buffers=20GB', '-c', 'effective_cache_size=48GB', '-c', 'work_mem=1GB', '-c', 'maintenance_work_mem=2GB', '-c', 'autovacuum=off', '-c', 'wal_level=minimal', '-c', 'max_wal_senders=0', '-c', 'max_wal_size=32GB', '-c', 'checkpoint_timeout=1h', '-c', 'checkpoint_completion_target=1.0', '-c', 'lock_timeout=30s', '-c', 'idle_in_transaction_session_timeout=30000', '-c', 'random_page_cost=1.1', '-c', 'effective_io_concurrency=200', '-c', 'io_method=io_uring']
  * requests_cpu:4
  * requests_memory:64Gi
  * limits_memory:64Gi
  * resources_total: 4.0 CPU, 64.0 GiB RAM requested in 1 pods
    * sut: 1 x, 4.0 CPU, 64.0 GiB RAM
  * load_durability: relaxed
  * eval_parameters
    * code:1796558163
* postgresql-1-1-2-1-2 uses docker image postgres:18.6
  * RAM:2164173156352
  * CPU:INTEL(R) XEON(R) PLATINUM 8570
  * Cores:224
  * host:6.8.0-147-generic
  * node:cl-worker36
  * disk:972239
  * datadisk:5787
  * volume_size:1.8T
  * volume_used:950G
  * cpu_list:0-223
  * args:['-c', 'max_connections=640', '-c', 'max_worker_processes=6', '-c', 'max_parallel_workers=4', '-c', 'max_parallel_workers_per_gather=2', '-c', 'max_parallel_maintenance_workers=4', '-c', 'shared_buffers=20GB', '-c', 'effective_cache_size=48GB', '-c', 'work_mem=1GB', '-c', 'maintenance_work_mem=2GB', '-c', 'autovacuum=off', '-c', 'wal_level=minimal', '-c', 'max_wal_senders=0', '-c', 'max_wal_size=32GB', '-c', 'checkpoint_timeout=1h', '-c', 'checkpoint_completion_target=1.0', '-c', 'lock_timeout=30s', '-c', 'idle_in_transaction_session_timeout=30000', '-c', 'random_page_cost=1.1', '-c', 'effective_io_concurrency=200', '-c', 'io_method=io_uring']
  * requests_cpu:4
  * requests_memory:64Gi
  * limits_memory:64Gi
  * resources_total: 4.0 CPU, 64.0 GiB RAM requested in 1 pods
    * sut: 1 x, 4.0 CPU, 64.0 GiB RAM
  * load_durability: relaxed
  * eval_parameters
    * code:1796558163

### Ingestion
* PostgreSQL-1: 39 of 39 units ok

### SUT Container Restarts
* bexhoma-sut-postgresql-1-1796558163-6d45dff9d9-qkl9q: 0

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
| PostgreSQL-1-1 |                1 |    1 |      101.00 |           5.00 |            1.00 |         46.00 |           41.00 |              8 |         0 |             | None           |             0 | False         |               35.64 | False               |

### Benchmarking

#### Per Connection

| connection           | phase            | job                |   experiment_run |   client |   benchmark_run |   child |   SF |   num_of_queries |   num_of_executions |   time [s] |   Geo Times [s] |   Power@Size [~Q/h] |   Throughput@Size |   tenant_id |
|:---------------------|:-----------------|:-------------------|-----------------:|---------:|----------------:|--------:|-----:|-----------------:|--------------------:|-----------:|----------------:|--------------------:|------------------:|------------:|
| postgresql-1-1-1-1-1 | postgresql-1-1-1 | postgresql-1-1-1-1 |                1 |        1 |               1 |       1 | 1.00 |               99 |                  99 |        161 |            0.33 |            11274.18 |           2213.66 |          -1 |
| postgresql-1-1-2-1-1 | postgresql-1-1-2 | postgresql-1-1-2-1 |                1 |        2 |               1 |       1 | 1.00 |               99 |                  99 |        168 |            0.33 |            11225.17 |           2121.43 |          -1 |
| postgresql-1-1-2-1-2 | postgresql-1-1-2 | postgresql-1-1-2-1 |                1 |        2 |               1 |       2 | 1.00 |               99 |                  99 |        172 |            0.34 |            10923.23 |           2072.09 |          -1 |

#### Per Phase

| DBMS             | phase            |   experiment_run |   client |   benchmark_run |   pod_count |   SF |   num_of_queries |   num_of_executions |   time [s] |   Geo Times [s] |   Power@Size [~Q/h] |   Throughput@Size |   tenant_id |
|:-----------------|:-----------------|-----------------:|---------:|----------------:|------------:|-----:|-----------------:|--------------------:|-----------:|----------------:|--------------------:|------------------:|------------:|
| postgresql-1-1-1 | postgresql-1-1-1 |                1 |        1 |               1 |           1 | 1.00 |               99 |                  99 |        161 |            0.33 |            11274.18 |           2213.66 |          -1 |
| postgresql-1-1-2 | postgresql-1-1-2 |                1 |        2 |               1 |           2 | 1.00 |              198 |                 198 |        172 |            0.33 |            11073.17 |           4144.19 |          -1 |

#### Query Completion per Phase

| phase            |   pods | TPC-DS Q1   | TPC-DS Q2   | TPC-DS Q3   | TPC-DS Q4   | TPC-DS Q5   | TPC-DS Q6   | TPC-DS Q7   | TPC-DS Q8   | TPC-DS Q9   | TPC-DS Q10   | TPC-DS Q11   | TPC-DS Q12   | TPC-DS Q13   | TPC-DS Q14a+b   | TPC-DS Q15   | TPC-DS Q16   | TPC-DS Q17   | TPC-DS Q18   | TPC-DS Q19   | TPC-DS Q20   | TPC-DS Q21   | TPC-DS Q22   | TPC-DS Q23a+b   | TPC-DS Q24a+b   | TPC-DS Q25   | TPC-DS Q26   | TPC-DS Q27   | TPC-DS Q28   | TPC-DS Q29   | TPC-DS Q30   | TPC-DS Q31   | TPC-DS Q32   | TPC-DS Q33   | TPC-DS Q34   | TPC-DS Q35   | TPC-DS Q36   | TPC-DS Q37   | TPC-DS Q38   | TPC-DS Q39a+b   | TPC-DS Q40   | TPC-DS Q41   | TPC-DS Q42   | TPC-DS Q43   | TPC-DS Q44   | TPC-DS Q45   | TPC-DS Q46   | TPC-DS Q47   | TPC-DS Q48   | TPC-DS Q49   | TPC-DS Q50   | TPC-DS Q51   | TPC-DS Q52   | TPC-DS Q53   | TPC-DS Q54   | TPC-DS Q55   | TPC-DS Q56   | TPC-DS Q57   | TPC-DS Q58   | TPC-DS Q59   | TPC-DS Q60   | TPC-DS Q61   | TPC-DS Q62   | TPC-DS Q63   | TPC-DS Q64   | TPC-DS Q65   | TPC-DS Q66   | TPC-DS Q67   | TPC-DS Q68   | TPC-DS Q69   | TPC-DS Q70   | TPC-DS Q71   | TPC-DS Q72   | TPC-DS Q73   | TPC-DS Q74   | TPC-DS Q75   | TPC-DS Q76   | TPC-DS Q77   | TPC-DS Q78   | TPC-DS Q79   | TPC-DS Q80   | TPC-DS Q81   | TPC-DS Q82   | TPC-DS Q83   | TPC-DS Q84   | TPC-DS Q85   | TPC-DS Q86   | TPC-DS Q87   | TPC-DS Q88   | TPC-DS Q89   | TPC-DS Q90   | TPC-DS Q91   | TPC-DS Q92   | TPC-DS Q93   | TPC-DS Q94   | TPC-DS Q95   | TPC-DS Q96   | TPC-DS Q97   | TPC-DS Q98   | TPC-DS Q99   | complete   |
|:-----------------|-------:|:------------|:------------|:------------|:------------|:------------|:------------|:------------|:------------|:------------|:-------------|:-------------|:-------------|:-------------|:----------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:----------------|:----------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:----------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-----------|
| postgresql-1-1-1 |      1 | 1/1         | 1/1         | 1/1         | 1/1         | 1/1         | 1/1         | 1/1         | 1/1         | 1/1         | 1/1          | 1/1          | 1/1          | 1/1          | 1/1             | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1             | 1/1             | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1             | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | yes        |
| postgresql-1-1-2 |      2 | 2/2         | 2/2         | 2/2         | 2/2         | 2/2         | 2/2         | 2/2         | 2/2         | 2/2         | 2/2          | 2/2          | 2/2          | 2/2          | 2/2             | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2             | 2/2             | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2             | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | yes        |

Pods that completed each query, out of the pods the phase ran (`completed/pods`). Counted per phase, so a failure in one phase does not change another phase's row. `complete` = every pod completed every active query.

### Latency of Timer Execution [ms]
| Queries       |   postgresql-1-1-1-1-1 |   postgresql-1-1-2-1-1 |   postgresql-1-1-2-1-2 |
|:--------------|-----------------------:|-----------------------:|-----------------------:|
| TPC-DS Q1     |                  96.18 |                  99.69 |                  95.13 |
| TPC-DS Q2     |                 340.94 |                 337.83 |                 338.74 |
| TPC-DS Q3     |                 114.25 |                 111.54 |                 109.01 |
| TPC-DS Q4     |                5504.02 |                5715.40 |                5807.28 |
| TPC-DS Q5     |                 464.11 |                 474.14 |                 484.41 |
| TPC-DS Q6     |               50135.38 |               49582.29 |               53095.48 |
| TPC-DS Q7     |                 315.04 |                 610.70 |                 323.70 |
| TPC-DS Q8     |                 122.20 |                 121.95 |                 120.82 |
| TPC-DS Q9     |                1896.75 |                1869.92 |                1844.68 |
| TPC-DS Q10    |                 885.74 |                 874.94 |                 892.13 |
| TPC-DS Q11    |                3120.19 |                3103.90 |                3139.40 |
| TPC-DS Q12    |                  55.12 |                  55.61 |                  58.81 |
| TPC-DS Q13    |                 482.79 |                 477.31 |                 481.68 |
| TPC-DS Q14a+b |                2196.28 |                2209.98 |                3056.18 |
| TPC-DS Q15    |                 101.86 |                  99.91 |                  93.92 |
| TPC-DS Q16    |                 192.48 |                 196.61 |                 197.27 |
| TPC-DS Q17    |                 338.07 |                 265.14 |                 250.50 |
| TPC-DS Q18    |                 350.24 |                 299.67 |                 300.38 |
| TPC-DS Q19    |                 138.29 |                 181.53 |                 140.23 |
| TPC-DS Q20    |                  87.04 |                  85.07 |                  82.72 |
| TPC-DS Q21    |                 243.81 |                 557.38 |                 236.96 |
| TPC-DS Q22    |                2679.55 |                2966.91 |                3203.24 |
| TPC-DS Q23a+b |                4404.79 |                4941.94 |                4425.90 |
| TPC-DS Q24a+b |                  98.51 |                  85.04 |                  87.19 |
| TPC-DS Q25    |                 262.70 |                 248.46 |                 347.39 |
| TPC-DS Q26    |                 204.66 |                 206.44 |                 196.85 |
| TPC-DS Q27    |                 314.29 |                 332.45 |                 568.98 |
| TPC-DS Q28    |                1350.76 |                1380.31 |                1345.03 |
| TPC-DS Q29    |                 283.86 |                 273.88 |                 268.29 |
| TPC-DS Q30    |                7906.11 |                8077.17 |                7623.37 |
| TPC-DS Q31    |                1303.25 |                1383.52 |                1325.36 |
| TPC-DS Q32    |                 100.09 |                  97.81 |                 107.15 |
| TPC-DS Q33    |                 337.44 |                 329.50 |                 369.38 |
| TPC-DS Q34    |                  19.87 |                  18.00 |                  17.16 |
| TPC-DS Q35    |                 997.66 |                 954.60 |                1287.49 |
| TPC-DS Q36    |                 262.44 |                 266.54 |                 288.74 |
| TPC-DS Q37    |                 344.51 |                 337.56 |                 344.41 |
| TPC-DS Q38    |                 825.56 |                 835.21 |                 793.73 |
| TPC-DS Q39a+b |                2351.74 |                2388.71 |                2120.17 |
| TPC-DS Q40    |                 112.90 |                  98.31 |                 100.36 |
| TPC-DS Q41    |                 741.35 |                 748.51 |                 756.65 |
| TPC-DS Q42    |                  92.20 |                  94.72 |                  88.76 |
| TPC-DS Q43    |                  21.15 |                  21.10 |                  18.95 |
| TPC-DS Q44    |                 383.07 |                 395.55 |                 405.37 |
| TPC-DS Q45    |                  78.19 |                  76.39 |                  67.73 |
| TPC-DS Q46    |                  29.89 |                  28.31 |                  31.15 |
| TPC-DS Q47    |                1287.01 |                1289.62 |                1526.32 |
| TPC-DS Q48    |                 477.03 |                 484.53 |                 482.02 |
| TPC-DS Q49    |                 439.75 |                 433.82 |                 509.93 |
| TPC-DS Q50    |                 429.23 |                 313.02 |                 320.92 |
| TPC-DS Q51    |                 713.39 |                 757.85 |                 740.43 |
| TPC-DS Q52    |                  94.44 |                  89.64 |                  85.87 |
| TPC-DS Q53    |                 121.35 |                 123.96 |                 116.10 |
| TPC-DS Q54    |                  68.76 |                  68.17 |                 147.63 |
| TPC-DS Q55    |                  91.42 |                  87.94 |                 153.57 |
| TPC-DS Q56    |                 286.56 |                 296.41 |                 277.95 |
| TPC-DS Q57    |                 744.32 |                 784.15 |                 719.43 |
| TPC-DS Q58    |                 313.53 |                 352.03 |                 313.87 |
| TPC-DS Q59    |                 417.35 |                 581.89 |                 413.53 |
| TPC-DS Q60    |                 332.85 |                 656.12 |                 400.92 |
| TPC-DS Q61    |                 108.80 |                 104.31 |                 103.78 |
| TPC-DS Q62    |                  86.41 |                  82.76 |                  85.68 |
| TPC-DS Q63    |                 123.06 |                 123.03 |                 119.77 |
| TPC-DS Q64    |                 620.77 |                 621.80 |                 649.81 |
| TPC-DS Q65    |                 530.75 |                 512.15 |                 695.77 |
| TPC-DS Q66    |                 166.69 |                 162.50 |                 167.70 |
| TPC-DS Q67    |                2564.73 |                2498.85 |                2470.34 |
| TPC-DS Q68    |                  31.80 |                  30.80 |                  30.96 |
| TPC-DS Q69    |                 311.02 |                 388.67 |                 296.76 |
| TPC-DS Q70    |                 414.04 |                 539.88 |                 410.36 |
| TPC-DS Q71    |                 312.30 |                 271.23 |                 253.09 |
| TPC-DS Q72    |                 801.72 |                 794.13 |                 800.78 |
| TPC-DS Q73    |                  23.15 |                   2.64 |                  20.41 |
| TPC-DS Q74    |                 829.14 |                 832.38 |                 839.77 |
| TPC-DS Q75    |                 596.80 |                 582.91 |                 583.05 |
| TPC-DS Q76    |                 248.73 |                 252.59 |                 418.61 |
| TPC-DS Q77    |                 281.68 |                 280.86 |                 300.28 |
| TPC-DS Q78    |                1035.41 |                1014.04 |                1059.17 |
| TPC-DS Q79    |                 148.26 |                 147.72 |                 148.48 |
| TPC-DS Q80    |                 357.65 |                 382.27 |                 372.28 |
| TPC-DS Q81    |               32614.63 |               33290.54 |               33509.23 |
| TPC-DS Q82    |                 351.29 |                 360.84 |                 348.86 |
| TPC-DS Q83    |                  70.49 |                  68.16 |                  71.43 |
| TPC-DS Q84    |                  20.95 |                  17.52 |                  18.46 |
| TPC-DS Q85    |                 270.26 |                 273.79 |                 414.09 |
| TPC-DS Q86    |                 164.85 |                 177.80 |                 179.86 |
| TPC-DS Q87    |                 863.50 |                 844.44 |                 861.55 |
| TPC-DS Q88    |                1990.65 |                1923.92 |                2228.74 |
| TPC-DS Q89    |                 109.53 |                 112.61 |                 116.54 |
| TPC-DS Q90    |                 104.79 |                  99.31 |                 100.38 |
| TPC-DS Q91    |                  86.77 |                  91.70 |                  90.13 |
| TPC-DS Q92    |                  43.89 |                  50.27 |                  41.93 |
| TPC-DS Q93    |                 267.54 |                 281.99 |                 243.42 |
| TPC-DS Q94    |                 133.51 |                 138.49 |                 144.22 |
| TPC-DS Q95    |                2645.34 |                3011.63 |                2776.53 |
| TPC-DS Q96    |                  98.18 |                  98.61 |                 101.60 |
| TPC-DS Q97    |                 330.06 |                 362.70 |                 350.94 |
| TPC-DS Q98    |                 137.62 |                 137.79 |                 146.79 |
| TPC-DS Q99    |                 165.54 |                 167.12 |                 164.31 |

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
