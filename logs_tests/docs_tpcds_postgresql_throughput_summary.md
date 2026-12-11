## Show Summary

### Workload
TPC-DS Queries SF=1
* Type: tpcds
* Duration: 853s 
* Code: 1796842039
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
  * disk:1114450
  * datadisk:5792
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
    * code:1796842039
* postgresql-1-1-2-1-1 uses docker image postgres:18.6
  * RAM:2164173156352
  * CPU:INTEL(R) XEON(R) PLATINUM 8570
  * Cores:224
  * host:6.8.0-147-generic
  * node:cl-worker36
  * disk:1125815
  * datadisk:5792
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
    * code:1796842039
* postgresql-1-1-2-1-2 uses docker image postgres:18.6
  * RAM:2164173156352
  * CPU:INTEL(R) XEON(R) PLATINUM 8570
  * Cores:224
  * host:6.8.0-147-generic
  * node:cl-worker36
  * disk:1125815
  * datadisk:5792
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
    * code:1796842039

### Ingestion
* PostgreSQL-1: 39 of 39 units ok

### SUT Container Restarts
* bexhoma-sut-postgresql-1-1796842039-6768bc484f-fnvdb: 0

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
| PostgreSQL-1-1 |                1 |    1 |      100.00 |           3.00 |            1.00 |         45.00 |           41.00 |              8 |         0 |             | None           |             0 | False         |               36.00 | False               |

### Benchmarking

#### Per Connection

| connection           | phase            | job                |   experiment_run |   client |   benchmark_run |   child |   SF |   num_of_queries |   num_of_executions |   time [s] |   Geo Times [s] |   Power@Size [~Q/h] |   Throughput@Size |   tenant_id |
|:---------------------|:-----------------|:-------------------|-----------------:|---------:|----------------:|--------:|-----:|-----------------:|--------------------:|-----------:|----------------:|--------------------:|------------------:|------------:|
| postgresql-1-1-1-1-1 | postgresql-1-1-1 | postgresql-1-1-1-1 |                1 |        1 |               1 |       1 | 1.00 |               99 |                  99 |        180 |            0.39 |             9470.53 |           1980.00 |          -1 |
| postgresql-1-1-2-1-1 | postgresql-1-1-2 | postgresql-1-1-2-1 |                1 |        2 |               1 |       1 | 1.00 |               99 |                  99 |        201 |            0.39 |             9348.09 |           1773.13 |          -1 |
| postgresql-1-1-2-1-2 | postgresql-1-1-2 | postgresql-1-1-2-1 |                1 |        2 |               1 |       2 | 1.00 |               99 |                  99 |        181 |            0.40 |             9229.31 |           1969.06 |          -1 |

#### Per Phase

| DBMS             | phase            |   experiment_run |   client |   benchmark_run |   pod_count |   SF |   num_of_queries |   num_of_executions |   time [s] |   Geo Times [s] |   Power@Size [~Q/h] |   Throughput@Size |   tenant_id |
|:-----------------|:-----------------|-----------------:|---------:|----------------:|------------:|-----:|-----------------:|--------------------:|-----------:|----------------:|--------------------:|------------------:|------------:|
| postgresql-1-1-1 | postgresql-1-1-1 |                1 |        1 |               1 |           1 | 1.00 |               99 |                  99 |        180 |            0.39 |             9470.53 |           1980.00 |          -1 |
| postgresql-1-1-2 | postgresql-1-1-2 |                1 |        2 |               1 |           2 | 1.00 |              198 |                 198 |        201 |            0.40 |             9288.51 |           3546.27 |          -1 |

#### Query Completion per Phase

| phase            |   pods | TPC-DS Q1   | TPC-DS Q2   | TPC-DS Q3   | TPC-DS Q4   | TPC-DS Q5   | TPC-DS Q6   | TPC-DS Q7   | TPC-DS Q8   | TPC-DS Q9   | TPC-DS Q10   | TPC-DS Q11   | TPC-DS Q12   | TPC-DS Q13   | TPC-DS Q14a+b   | TPC-DS Q15   | TPC-DS Q16   | TPC-DS Q17   | TPC-DS Q18   | TPC-DS Q19   | TPC-DS Q20   | TPC-DS Q21   | TPC-DS Q22   | TPC-DS Q23a+b   | TPC-DS Q24a+b   | TPC-DS Q25   | TPC-DS Q26   | TPC-DS Q27   | TPC-DS Q28   | TPC-DS Q29   | TPC-DS Q30   | TPC-DS Q31   | TPC-DS Q32   | TPC-DS Q33   | TPC-DS Q34   | TPC-DS Q35   | TPC-DS Q36   | TPC-DS Q37   | TPC-DS Q38   | TPC-DS Q39a+b   | TPC-DS Q40   | TPC-DS Q41   | TPC-DS Q42   | TPC-DS Q43   | TPC-DS Q44   | TPC-DS Q45   | TPC-DS Q46   | TPC-DS Q47   | TPC-DS Q48   | TPC-DS Q49   | TPC-DS Q50   | TPC-DS Q51   | TPC-DS Q52   | TPC-DS Q53   | TPC-DS Q54   | TPC-DS Q55   | TPC-DS Q56   | TPC-DS Q57   | TPC-DS Q58   | TPC-DS Q59   | TPC-DS Q60   | TPC-DS Q61   | TPC-DS Q62   | TPC-DS Q63   | TPC-DS Q64   | TPC-DS Q65   | TPC-DS Q66   | TPC-DS Q67   | TPC-DS Q68   | TPC-DS Q69   | TPC-DS Q70   | TPC-DS Q71   | TPC-DS Q72   | TPC-DS Q73   | TPC-DS Q74   | TPC-DS Q75   | TPC-DS Q76   | TPC-DS Q77   | TPC-DS Q78   | TPC-DS Q79   | TPC-DS Q80   | TPC-DS Q81   | TPC-DS Q82   | TPC-DS Q83   | TPC-DS Q84   | TPC-DS Q85   | TPC-DS Q86   | TPC-DS Q87   | TPC-DS Q88   | TPC-DS Q89   | TPC-DS Q90   | TPC-DS Q91   | TPC-DS Q92   | TPC-DS Q93   | TPC-DS Q94   | TPC-DS Q95   | TPC-DS Q96   | TPC-DS Q97   | TPC-DS Q98   | TPC-DS Q99   | complete   |
|:-----------------|-------:|:------------|:------------|:------------|:------------|:------------|:------------|:------------|:------------|:------------|:-------------|:-------------|:-------------|:-------------|:----------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:----------------|:----------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:----------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-----------|
| postgresql-1-1-1 |      1 | 1/1         | 1/1         | 1/1         | 1/1         | 1/1         | 1/1         | 1/1         | 1/1         | 1/1         | 1/1          | 1/1          | 1/1          | 1/1          | 1/1             | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1             | 1/1             | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1             | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | yes        |
| postgresql-1-1-2 |      2 | 2/2         | 2/2         | 2/2         | 2/2         | 2/2         | 2/2         | 2/2         | 2/2         | 2/2         | 2/2          | 2/2          | 2/2          | 2/2          | 2/2             | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2             | 2/2             | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2             | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | yes        |

Pods that completed each query, out of the pods the phase ran (`completed/pods`). Counted per phase, so a failure in one phase does not change another phase's row. `complete` = every pod completed every active query.

### Latency of Timer Execution [ms]
| Queries       |   postgresql-1-1-1-1-1 |   postgresql-1-1-2-1-1 |   postgresql-1-1-2-1-2 |
|:--------------|-----------------------:|-----------------------:|-----------------------:|
| TPC-DS Q1     |                 102.01 |                 111.47 |                 108.73 |
| TPC-DS Q2     |                 392.90 |                 405.90 |                 427.12 |
| TPC-DS Q3     |                 114.85 |                 122.52 |                 120.86 |
| TPC-DS Q4     |                6531.09 |                6596.67 |                6439.73 |
| TPC-DS Q5     |                 539.05 |                 551.57 |                 810.36 |
| TPC-DS Q6     |               56163.45 |               56679.63 |               56028.21 |
| TPC-DS Q7     |                 373.83 |                 384.09 |                 350.47 |
| TPC-DS Q8     |                  61.44 |                  61.14 |                  60.23 |
| TPC-DS Q9     |                2161.48 |                2159.32 |                2161.52 |
| TPC-DS Q10    |                1156.88 |                1067.09 |                1085.89 |
| TPC-DS Q11    |                3668.61 |                3945.57 |                3752.17 |
| TPC-DS Q12    |                  61.35 |                  63.56 |                  60.37 |
| TPC-DS Q13    |                 546.01 |                 569.18 |                 569.80 |
| TPC-DS Q14a+b |                2501.00 |                3449.63 |                2928.52 |
| TPC-DS Q15    |                 114.61 |                 108.91 |                 114.75 |
| TPC-DS Q16    |                 223.75 |                 219.14 |                 216.87 |
| TPC-DS Q17    |                 291.32 |                 292.51 |                 289.42 |
| TPC-DS Q18    |                 417.97 |                 378.56 |                 389.94 |
| TPC-DS Q19    |                 143.17 |                 142.55 |                 143.04 |
| TPC-DS Q20    |                  92.02 |                  90.78 |                  93.25 |
| TPC-DS Q21    |                 269.66 |                 264.24 |                 269.35 |
| TPC-DS Q22    |                3143.82 |                3177.12 |                3142.81 |
| TPC-DS Q23a+b |                3905.11 |                4392.99 |                3705.29 |
| TPC-DS Q24a+b |                 581.29 |                 819.25 |                 526.72 |
| TPC-DS Q25    |                 288.03 |                 306.83 |                 290.72 |
| TPC-DS Q26    |                 250.30 |                 229.44 |                 246.53 |
| TPC-DS Q27    |                 353.38 |                 356.80 |                 377.71 |
| TPC-DS Q28    |                1575.41 |                1701.55 |                1766.78 |
| TPC-DS Q29    |                 314.89 |                 353.68 |                 326.52 |
| TPC-DS Q30    |                8779.31 |               10091.26 |                8935.13 |
| TPC-DS Q31    |                1513.30 |                1704.99 |                1585.73 |
| TPC-DS Q32    |                 147.68 |                 153.61 |                 152.09 |
| TPC-DS Q33    |                 346.97 |                 443.94 |                 357.01 |
| TPC-DS Q34    |                  25.03 |                  28.22 |                  24.02 |
| TPC-DS Q35    |                1430.20 |                1282.32 |                1236.82 |
| TPC-DS Q36    |                 305.98 |                 352.13 |                 337.43 |
| TPC-DS Q37    |                 380.47 |                 409.24 |                 399.22 |
| TPC-DS Q38    |                 978.74 |                1044.65 |                1234.31 |
| TPC-DS Q39a+b |                2417.16 |                2781.58 |                2518.93 |
| TPC-DS Q40    |                 116.67 |                 114.53 |                 117.70 |
| TPC-DS Q41    |                 838.94 |                 908.65 |                 853.00 |
| TPC-DS Q42    |                 105.85 |                 110.68 |                 108.24 |
| TPC-DS Q43    |                  25.58 |                  21.34 |                  22.54 |
| TPC-DS Q44    |                 466.84 |                 495.07 |                 464.21 |
| TPC-DS Q45    |                  76.78 |                  82.33 |                  82.79 |
| TPC-DS Q46    |                  31.50 |                  31.20 |                  29.42 |
| TPC-DS Q47    |                1550.36 |                1747.54 |                1616.19 |
| TPC-DS Q48    |                 589.66 |                 611.18 |                 587.72 |
| TPC-DS Q49    |                 534.09 |                 584.44 |                 799.78 |
| TPC-DS Q50    |                 436.02 |                 388.24 |                 392.23 |
| TPC-DS Q51    |                 808.51 |                 965.26 |                1055.20 |
| TPC-DS Q52    |                 108.66 |                 105.80 |                 123.86 |
| TPC-DS Q53    |                 146.46 |                 142.32 |                 146.64 |
| TPC-DS Q54    |                  78.09 |                  77.99 |                  63.71 |
| TPC-DS Q55    |                 103.78 |                 102.24 |                 101.15 |
| TPC-DS Q56    |                 363.31 |                 488.52 |                 386.42 |
| TPC-DS Q57    |                 907.41 |                 885.79 |                 943.22 |
| TPC-DS Q58    |                 355.85 |                 423.62 |                 376.31 |
| TPC-DS Q59    |                 500.94 |                 542.48 |                 725.25 |
| TPC-DS Q60    |                 328.00 |                 343.75 |                 346.74 |
| TPC-DS Q61    |                 122.14 |                 135.53 |                 131.47 |
| TPC-DS Q62    |                  95.84 |                  97.75 |                  95.99 |
| TPC-DS Q63    |                 137.91 |                 141.87 |                 187.86 |
| TPC-DS Q64    |                 892.86 |                 777.70 |                 763.23 |
| TPC-DS Q65    |                 631.97 |                 659.88 |                 709.42 |
| TPC-DS Q66    |                 184.98 |                 182.36 |                 197.14 |
| TPC-DS Q67    |                3008.39 |                3362.93 |                3334.00 |
| TPC-DS Q68    |                  35.17 |                  32.39 |                  43.99 |
| TPC-DS Q69    |                 344.66 |                 389.09 |                 461.66 |
| TPC-DS Q70    |                 410.40 |                 470.17 |                 695.47 |
| TPC-DS Q71    |                 324.98 |                 282.12 |                 324.90 |
| TPC-DS Q72    |                 876.03 |                 876.63 |                1016.51 |
| TPC-DS Q73    |                  26.48 |                  19.76 |                  24.47 |
| TPC-DS Q74    |                1042.27 |                1057.04 |                1127.20 |
| TPC-DS Q75    |                 684.08 |                 825.10 |                 743.57 |
| TPC-DS Q76    |                 237.41 |                 224.02 |                 232.40 |
| TPC-DS Q77    |                 312.67 |                 316.58 |                 336.72 |
| TPC-DS Q78    |                1207.23 |                1124.55 |                1229.87 |
| TPC-DS Q79    |                 155.35 |                 152.88 |                 152.27 |
| TPC-DS Q80    |                 411.76 |                 412.33 |                 412.17 |
| TPC-DS Q81    |               39556.15 |               55494.83 |               38678.69 |
| TPC-DS Q82    |                 400.26 |                 418.83 |                 422.82 |
| TPC-DS Q83    |                  96.66 |                  86.83 |                  81.75 |
| TPC-DS Q84    |                  78.41 |                  76.55 |                  77.53 |
| TPC-DS Q85    |                 315.34 |                 328.99 |                 336.38 |
| TPC-DS Q86    |                 204.45 |                 210.82 |                 241.21 |
| TPC-DS Q87    |                 902.99 |                 890.76 |                 951.29 |
| TPC-DS Q88    |                2448.51 |                2370.98 |                2645.40 |
| TPC-DS Q89    |                 146.95 |                 155.80 |                 165.99 |
| TPC-DS Q90    |                 111.18 |                 107.27 |                 118.33 |
| TPC-DS Q91    |                 134.65 |                 132.65 |                 140.69 |
| TPC-DS Q92    |                  54.67 |                  52.06 |                  53.95 |
| TPC-DS Q93    |                 282.56 |                 264.38 |                 275.05 |
| TPC-DS Q94    |                 857.14 |                 150.95 |                 151.80 |
| TPC-DS Q95    |                3315.11 |                3104.05 |                3257.47 |
| TPC-DS Q96    |                 109.85 |                 110.62 |                 114.23 |
| TPC-DS Q97    |                 392.03 |                 407.21 |                 413.70 |
| TPC-DS Q98    |                 162.26 |                 154.26 |                 164.32 |
| TPC-DS Q99    |                 208.83 |                 218.82 |                 205.01 |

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
