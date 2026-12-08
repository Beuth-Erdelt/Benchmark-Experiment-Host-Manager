## Show Summary

### Workload
TPC-DS Queries SF=1
* Type: tpcds
* Duration: 894s 
* Code: 1796555580
* This includes the reading queries of TPC-DS.
* This experiment compares run time and resource consumption of TPC-DS queries in different DBMS.
  * TPC-DS (SF=1) data is loaded and benchmark is executed.
  * Query ordering is Q1 - Q99.
  * All instances use the same query parameters.
  * Timeout per query is 1200. A reset script (e.g. CHECKPOINT/VACUUM) runs before each benchmarking round.
  * Import sets indexes and constraints after loading and recomputes statistics.
  * Load durability is relaxed (-xld; restored after the load).
  * Experiment uses bexhoma version 0.13.5.
  * Experiment is limited to DBMS ['PostgreSQL'].
  * Import is handled by 8 processes (pods).
  * Loading is fixed to cl-worker38.
  * Benchmarking is fixed to cl-worker38.
  * SUT is fixed to cl-worker36.
  * Loading is tested with [8] threads, split into [8] pods.
  * Benchmarking is tested with [1] threads, split into [1] pods.
  * Benchmarking is run as [1, 2] times the number of benchmarking pods.
  * Experiment is run once.
  * Maximum DBMS across the whole cluster is 10.
  * Loading is not checked for idleness: that needs monitoring (-m or -mc).
  * SUT requests 4 CPU and 16Gi RAM.

### Connections
* postgresql-1-1-1-1-1 uses docker image postgres:18.6
  * RAM:2164173156352
  * CPU:INTEL(R) XEON(R) PLATINUM 8570
  * Cores:224
  * host:6.8.0-147-generic
  * node:cl-worker36
  * disk:933100
  * datadisk:5795
  * volume_size:1.8T
  * volume_used:912G
  * cpu_list:0-223
  * args:['-c', 'max_connections=640', '-c', 'max_worker_processes=16', '-c', 'max_parallel_workers=16', '-c', 'max_parallel_workers_per_gather=8', '-c', 'max_parallel_maintenance_workers=4', '-c', 'shared_buffers=16GB', '-c', 'effective_cache_size=40GB', '-c', 'work_mem=512MB', '-c', 'maintenance_work_mem=2GB', '-c', 'autovacuum=off', '-c', 'wal_level=minimal', '-c', 'max_wal_senders=0', '-c', 'max_wal_size=32GB', '-c', 'checkpoint_timeout=1h', '-c', 'checkpoint_completion_target=1.0', '-c', 'lock_timeout=30s', '-c', 'idle_in_transaction_session_timeout=30000']
  * requests_cpu:4
  * requests_memory:16Gi
  * resources_total: 4.0 CPU, 16.0 GiB RAM requested in 1 pods
    * sut: 1 x, 4.0 CPU, 16.0 GiB RAM
  * load_durability: relaxed
  * eval_parameters
    * code:1796555580
* postgresql-1-1-2-1-1 uses docker image postgres:18.6
  * RAM:2164173156352
  * CPU:INTEL(R) XEON(R) PLATINUM 8570
  * Cores:224
  * host:6.8.0-147-generic
  * node:cl-worker36
  * disk:933098
  * datadisk:5792
  * volume_size:1.8T
  * volume_used:912G
  * cpu_list:0-223
  * args:['-c', 'max_connections=640', '-c', 'max_worker_processes=16', '-c', 'max_parallel_workers=16', '-c', 'max_parallel_workers_per_gather=8', '-c', 'max_parallel_maintenance_workers=4', '-c', 'shared_buffers=16GB', '-c', 'effective_cache_size=40GB', '-c', 'work_mem=512MB', '-c', 'maintenance_work_mem=2GB', '-c', 'autovacuum=off', '-c', 'wal_level=minimal', '-c', 'max_wal_senders=0', '-c', 'max_wal_size=32GB', '-c', 'checkpoint_timeout=1h', '-c', 'checkpoint_completion_target=1.0', '-c', 'lock_timeout=30s', '-c', 'idle_in_transaction_session_timeout=30000']
  * requests_cpu:4
  * requests_memory:16Gi
  * resources_total: 4.0 CPU, 16.0 GiB RAM requested in 1 pods
    * sut: 1 x, 4.0 CPU, 16.0 GiB RAM
  * load_durability: relaxed
  * eval_parameters
    * code:1796555580
* postgresql-1-1-2-1-2 uses docker image postgres:18.6
  * RAM:2164173156352
  * CPU:INTEL(R) XEON(R) PLATINUM 8570
  * Cores:224
  * host:6.8.0-147-generic
  * node:cl-worker36
  * disk:933098
  * datadisk:5792
  * volume_size:1.8T
  * volume_used:912G
  * cpu_list:0-223
  * args:['-c', 'max_connections=640', '-c', 'max_worker_processes=16', '-c', 'max_parallel_workers=16', '-c', 'max_parallel_workers_per_gather=8', '-c', 'max_parallel_maintenance_workers=4', '-c', 'shared_buffers=16GB', '-c', 'effective_cache_size=40GB', '-c', 'work_mem=512MB', '-c', 'maintenance_work_mem=2GB', '-c', 'autovacuum=off', '-c', 'wal_level=minimal', '-c', 'max_wal_senders=0', '-c', 'max_wal_size=32GB', '-c', 'checkpoint_timeout=1h', '-c', 'checkpoint_completion_target=1.0', '-c', 'lock_timeout=30s', '-c', 'idle_in_transaction_session_timeout=30000']
  * requests_cpu:4
  * requests_memory:16Gi
  * resources_total: 4.0 CPU, 16.0 GiB RAM requested in 1 pods
    * sut: 1 x, 4.0 CPU, 16.0 GiB RAM
  * load_durability: relaxed
  * eval_parameters
    * code:1796555580

### Ingestion
* PostgreSQL-1: 39 of 39 units ok

### SUT Container Restarts
* bexhoma-sut-postgresql-1-1796555580-5c4cbf5cb8-bllpl: 0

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
| PostgreSQL-1-1 |                1 |    1 |      103.00 |           4.00 |            1.00 |         52.00 |           37.00 |              8 |         0 |             | None           |             0 | False         |               34.95 | False               |

### Benchmarking

#### Per Connection

| connection           | phase            | job                |   experiment_run |   client |   benchmark_run |   child |   SF |   num_of_queries |   num_of_executions |   time [s] |   Geo Times [s] |   Power@Size [~Q/h] |   Throughput@Size |   tenant_id |
|:---------------------|:-----------------|:-------------------|-----------------:|---------:|----------------:|--------:|-----:|-----------------:|--------------------:|-----------:|----------------:|--------------------:|------------------:|------------:|
| postgresql-1-1-1-1-1 | postgresql-1-1-1 | postgresql-1-1-1-1 |                1 |        1 |               1 |       1 | 1.00 |               99 |                  99 |        158 |            0.29 |            12288.18 |           2255.70 |          -1 |
| postgresql-1-1-2-1-1 | postgresql-1-1-2 | postgresql-1-1-2-1 |                1 |        2 |               1 |       1 | 1.00 |               99 |                  99 |        159 |            0.28 |            12859.60 |           2241.51 |          -1 |
| postgresql-1-1-2-1-2 | postgresql-1-1-2 | postgresql-1-1-2-1 |                1 |        2 |               1 |       2 | 1.00 |               99 |                  99 |        170 |            0.29 |            12543.46 |           2096.47 |          -1 |

#### Per Phase

| DBMS             | phase            |   experiment_run |   client |   benchmark_run |   pod_count |   SF |   num_of_queries |   num_of_executions |   time [s] |   Geo Times [s] |   Power@Size [~Q/h] |   Throughput@Size |   tenant_id |
|:-----------------|:-----------------|-----------------:|---------:|----------------:|------------:|-----:|-----------------:|--------------------:|-----------:|----------------:|--------------------:|------------------:|------------:|
| postgresql-1-1-1 | postgresql-1-1-1 |                1 |        1 |               1 |           1 | 1.00 |               99 |                  99 |        158 |            0.29 |            12288.18 |           2255.70 |          -1 |
| postgresql-1-1-2 | postgresql-1-1-2 |                1 |        2 |               1 |           2 | 1.00 |              198 |                 198 |        170 |            0.28 |            12700.54 |           4192.94 |          -1 |

#### Query Completion per Phase

| phase            |   pods | TPC-DS Q1   | TPC-DS Q2   | TPC-DS Q3   | TPC-DS Q4   | TPC-DS Q5   | TPC-DS Q6   | TPC-DS Q7   | TPC-DS Q8   | TPC-DS Q9   | TPC-DS Q10   | TPC-DS Q11   | TPC-DS Q12   | TPC-DS Q13   | TPC-DS Q14a+b   | TPC-DS Q15   | TPC-DS Q16   | TPC-DS Q17   | TPC-DS Q18   | TPC-DS Q19   | TPC-DS Q20   | TPC-DS Q21   | TPC-DS Q22   | TPC-DS Q23a+b   | TPC-DS Q24a+b   | TPC-DS Q25   | TPC-DS Q26   | TPC-DS Q27   | TPC-DS Q28   | TPC-DS Q29   | TPC-DS Q30   | TPC-DS Q31   | TPC-DS Q32   | TPC-DS Q33   | TPC-DS Q34   | TPC-DS Q35   | TPC-DS Q36   | TPC-DS Q37   | TPC-DS Q38   | TPC-DS Q39a+b   | TPC-DS Q40   | TPC-DS Q41   | TPC-DS Q42   | TPC-DS Q43   | TPC-DS Q44   | TPC-DS Q45   | TPC-DS Q46   | TPC-DS Q47   | TPC-DS Q48   | TPC-DS Q49   | TPC-DS Q50   | TPC-DS Q51   | TPC-DS Q52   | TPC-DS Q53   | TPC-DS Q54   | TPC-DS Q55   | TPC-DS Q56   | TPC-DS Q57   | TPC-DS Q58   | TPC-DS Q59   | TPC-DS Q60   | TPC-DS Q61   | TPC-DS Q62   | TPC-DS Q63   | TPC-DS Q64   | TPC-DS Q65   | TPC-DS Q66   | TPC-DS Q67   | TPC-DS Q68   | TPC-DS Q69   | TPC-DS Q70   | TPC-DS Q71   | TPC-DS Q72   | TPC-DS Q73   | TPC-DS Q74   | TPC-DS Q75   | TPC-DS Q76   | TPC-DS Q77   | TPC-DS Q78   | TPC-DS Q79   | TPC-DS Q80   | TPC-DS Q81   | TPC-DS Q82   | TPC-DS Q83   | TPC-DS Q84   | TPC-DS Q85   | TPC-DS Q86   | TPC-DS Q87   | TPC-DS Q88   | TPC-DS Q89   | TPC-DS Q90   | TPC-DS Q91   | TPC-DS Q92   | TPC-DS Q93   | TPC-DS Q94   | TPC-DS Q95   | TPC-DS Q96   | TPC-DS Q97   | TPC-DS Q98   | TPC-DS Q99   | complete   |
|:-----------------|-------:|:------------|:------------|:------------|:------------|:------------|:------------|:------------|:------------|:------------|:-------------|:-------------|:-------------|:-------------|:----------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:----------------|:----------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:----------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-----------|
| postgresql-1-1-1 |      1 | 1/1         | 1/1         | 1/1         | 1/1         | 1/1         | 1/1         | 1/1         | 1/1         | 1/1         | 1/1          | 1/1          | 1/1          | 1/1          | 1/1             | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1             | 1/1             | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1             | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | yes        |
| postgresql-1-1-2 |      2 | 2/2         | 2/2         | 2/2         | 2/2         | 2/2         | 2/2         | 2/2         | 2/2         | 2/2         | 2/2          | 2/2          | 2/2          | 2/2          | 2/2             | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2             | 2/2             | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2             | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | yes        |

Pods that completed each query, out of the pods the phase ran (`completed/pods`). Counted per phase, so a failure in one phase does not change another phase's row. `complete` = every pod completed every active query.

#### Reset

| phase            | job                |   experiment_run |   client |   benchmark_run |   time_reset | reset_failed   |
|:-----------------|:-------------------|-----------------:|---------:|----------------:|-------------:|:---------------|
| postgresql-1-1-1 | postgresql-1-1-1-1 |                1 |        1 |               1 |         9.00 |                |
| postgresql-1-1-2 | postgresql-1-1-2-1 |                1 |        2 |               1 |         4.00 |                |

### Latency of Timer Execution [ms]
| Queries       |   postgresql-1-1-1-1-1 |   postgresql-1-1-2-1-1 |   postgresql-1-1-2-1-2 |
|:--------------|-----------------------:|-----------------------:|-----------------------:|
| TPC-DS Q1     |                 101.66 |                 100.36 |                 101.43 |
| TPC-DS Q2     |                 182.64 |                 186.02 |                 191.40 |
| TPC-DS Q3     |                  58.07 |                  60.77 |                  65.40 |
| TPC-DS Q4     |                6173.61 |                6005.22 |                6139.96 |
| TPC-DS Q5     |                 352.56 |                 357.89 |                 334.18 |
| TPC-DS Q6     |               52415.51 |               50709.14 |               51349.17 |
| TPC-DS Q7     |                 307.42 |                 287.23 |                 263.69 |
| TPC-DS Q8     |                  55.62 |                  48.84 |                  48.68 |
| TPC-DS Q9     |                1891.92 |                1845.96 |                1648.49 |
| TPC-DS Q10    |                 750.46 |                 717.50 |                 718.83 |
| TPC-DS Q11    |                3654.06 |                3323.05 |                3340.24 |
| TPC-DS Q12    |                  70.18 |                  56.10 |                  57.48 |
| TPC-DS Q13    |                 460.56 |                 436.16 |                 439.02 |
| TPC-DS Q14a+b |                1521.95 |                1475.54 |                1464.50 |
| TPC-DS Q15    |                 117.39 |                 118.77 |                 109.81 |
| TPC-DS Q16    |                 121.52 |                 119.19 |                 123.09 |
| TPC-DS Q17    |                 269.66 |                 280.09 |                 268.45 |
| TPC-DS Q18    |                 325.07 |                 327.19 |                 307.17 |
| TPC-DS Q19    |                 133.52 |                 120.51 |                 124.16 |
| TPC-DS Q20    |                 108.82 |                  87.14 |                  89.81 |
| TPC-DS Q21    |                 160.47 |                 152.98 |                 155.62 |
| TPC-DS Q22    |                2592.88 |                2623.73 |                2621.90 |
| TPC-DS Q23a+b |                4004.16 |                3982.55 |                4075.32 |
| TPC-DS Q24a+b |                 571.40 |                 606.62 |                 604.96 |
| TPC-DS Q25    |                 261.72 |                 269.44 |                 274.27 |
| TPC-DS Q26    |                 203.15 |                 193.02 |                 200.97 |
| TPC-DS Q27    |                 265.14 |                 285.66 |                 274.38 |
| TPC-DS Q28    |                 662.63 |                 529.35 |                 513.35 |
| TPC-DS Q29    |                 708.79 |                 247.43 |                 271.42 |
| TPC-DS Q30    |                7686.37 |                7331.19 |                7369.66 |
| TPC-DS Q31    |                1293.33 |                1215.94 |                1222.10 |
| TPC-DS Q32    |                  84.56 |                  88.66 |                  91.33 |
| TPC-DS Q33    |                 305.60 |                 265.06 |                 315.15 |
| TPC-DS Q34    |                  22.33 |                  22.75 |                  23.00 |
| TPC-DS Q35    |                 926.44 |                 899.26 |                 902.28 |
| TPC-DS Q36    |                 292.04 |                 284.63 |                 287.56 |
| TPC-DS Q37    |                 226.61 |                 226.20 |                 229.95 |
| TPC-DS Q38    |                 873.01 |                 816.79 |                 802.78 |
| TPC-DS Q39a+b |                2267.34 |                2363.15 |                2263.37 |
| TPC-DS Q40    |                 121.41 |                 109.90 |                 114.73 |
| TPC-DS Q41    |                 716.63 |                 705.29 |                 707.13 |
| TPC-DS Q42    |                  65.48 |                  67.72 |                  62.51 |
| TPC-DS Q43    |                  17.66 |                  21.65 |                  23.70 |
| TPC-DS Q44    |                 369.40 |                 369.61 |                 369.25 |
| TPC-DS Q45    |                  83.95 |                  74.90 |                  70.75 |
| TPC-DS Q46    |                  22.85 |                  25.92 |                  26.46 |
| TPC-DS Q47    |                1572.62 |                1578.36 |                1532.57 |
| TPC-DS Q48    |                 448.34 |                 441.38 |                 428.05 |
| TPC-DS Q49    |                 320.58 |                 295.76 |                 321.96 |
| TPC-DS Q50    |                 194.04 |                 182.62 |                 185.73 |
| TPC-DS Q51    |                 657.37 |                 652.60 |                 672.30 |
| TPC-DS Q52    |                  70.33 |                  65.24 |                  67.72 |
| TPC-DS Q53    |                  82.13 |                  80.88 |                  80.10 |
| TPC-DS Q54    |                  66.54 |                  61.21 |                  71.96 |
| TPC-DS Q55    |                  69.51 |                  59.94 |                  67.22 |
| TPC-DS Q56    |                 289.34 |                 252.33 |                 265.83 |
| TPC-DS Q57    |                 714.10 |                 713.03 |                 689.66 |
| TPC-DS Q58    |                 326.87 |                 315.01 |                 312.82 |
| TPC-DS Q59    |                 288.46 |                 285.63 |                 285.28 |
| TPC-DS Q60    |                 279.02 |                 253.31 |                 353.48 |
| TPC-DS Q61    |                 103.31 |                  94.28 |                 121.43 |
| TPC-DS Q62    |                  76.42 |                  74.28 |                  81.80 |
| TPC-DS Q63    |                  75.14 |                  75.89 |                  77.95 |
| TPC-DS Q64    |                 477.55 |                 469.56 |                 483.06 |
| TPC-DS Q65    |                 416.88 |                 418.14 |                 420.62 |
| TPC-DS Q66    |                 187.96 |                 177.56 |                 183.54 |
| TPC-DS Q67    |                2848.48 |                2793.91 |                2821.89 |
| TPC-DS Q68    |                  29.71 |                  26.09 |                  30.24 |
| TPC-DS Q69    |                 202.61 |                 183.69 |                 185.38 |
| TPC-DS Q70    |                 286.37 |                 332.94 |                 286.20 |
| TPC-DS Q71    |                 277.66 |                 257.60 |                 235.31 |
| TPC-DS Q72    |                 719.06 |                 742.72 |                 750.85 |
| TPC-DS Q73    |                  23.39 |                  22.43 |                  23.60 |
| TPC-DS Q74    |                 742.97 |                 748.28 |                 755.96 |
| TPC-DS Q75    |                 668.13 |                 657.41 |                 673.74 |
| TPC-DS Q76    |                 175.41 |                 185.58 |                 197.52 |
| TPC-DS Q77    |                 224.72 |                 233.07 |                 276.97 |
| TPC-DS Q78    |                1033.62 |                1007.03 |                1102.15 |
| TPC-DS Q79    |                 136.81 |                 138.63 |                 141.94 |
| TPC-DS Q80    |                 439.46 |                 354.41 |                 353.46 |
| TPC-DS Q81    |               32883.65 |               32534.64 |               32571.22 |
| TPC-DS Q82    |                 200.19 |                 209.29 |                 196.55 |
| TPC-DS Q83    |                  73.80 |                  79.06 |                  70.89 |
| TPC-DS Q84    |                  64.62 |                  57.83 |                  58.97 |
| TPC-DS Q85    |                 237.45 |                 228.00 |                 541.19 |
| TPC-DS Q86    |                 182.12 |                 174.05 |                 187.70 |
| TPC-DS Q87    |                 859.08 |                 759.32 |                 810.44 |
| TPC-DS Q88    |                1931.88 |                1964.77 |                2112.71 |
| TPC-DS Q89    |                  92.05 |                  92.65 |                  89.70 |
| TPC-DS Q90    |                  99.34 |                  81.61 |                  83.21 |
| TPC-DS Q91    |                 106.09 |                 104.87 |                 105.28 |
| TPC-DS Q92    |                  45.93 |                  52.26 |                  49.73 |
| TPC-DS Q93    |                 154.98 |                 160.45 |                 158.15 |
| TPC-DS Q94    |                  85.45 |                  85.83 |                  84.06 |
| TPC-DS Q95    |                2610.10 |                2588.48 |                2610.85 |
| TPC-DS Q96    |                  85.85 |                  67.70 |                  68.72 |
| TPC-DS Q97    |                 463.18 |                 285.90 |                 290.62 |
| TPC-DS Q98    |                 136.73 |                 139.91 |                 132.23 |
| TPC-DS Q99    |                 109.83 |                 110.39 |                 107.56 |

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
* TEST passed: Reset scripts ran without errors

Test successful!
