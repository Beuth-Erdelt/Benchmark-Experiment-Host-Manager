## Show Summary

### Workload
TPC-DS Queries SF=1
* Type: tpcds
* Duration: 611s 
* Code: 1796566762
* This includes the reading queries of TPC-DS.
* This experiment compares run time and resource consumption of TPC-DS queries in different DBMS.
  * TPC-DS (SF=1) data is loaded and benchmark is executed.
  * Query ordering is Q1 - Q99.
  * All instances use the same query parameters.
  * Timeout per query is 1200.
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
  * Benchmarking is run as [1] times the number of benchmarking pods.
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
  * disk:939285
  * datadisk:5790
  * volume_size:1.8T
  * volume_used:918G
  * cpu_list:0-223
  * args:['-c', 'max_connections=640', '-c', 'max_worker_processes=16', '-c', 'max_parallel_workers=16', '-c', 'max_parallel_workers_per_gather=8', '-c', 'max_parallel_maintenance_workers=4', '-c', 'shared_buffers=16GB', '-c', 'effective_cache_size=40GB', '-c', 'work_mem=512MB', '-c', 'maintenance_work_mem=2GB', '-c', 'autovacuum=off', '-c', 'wal_level=minimal', '-c', 'max_wal_senders=0', '-c', 'max_wal_size=32GB', '-c', 'checkpoint_timeout=1h', '-c', 'checkpoint_completion_target=1.0', '-c', 'lock_timeout=30s', '-c', 'idle_in_transaction_session_timeout=30000']
  * requests_cpu:4
  * requests_memory:16Gi
  * resources_total: 4.0 CPU, 16.0 GiB RAM requested in 1 pods
    * sut: 1 x, 4.0 CPU, 16.0 GiB RAM
  * load_durability: relaxed
  * eval_parameters
    * code:1796566762

### Ingestion
* PostgreSQL-1: 39 of 39 units ok

### SUT Container Restarts
* bexhoma-sut-postgresql-1-1796566762-7f5467c98f-drc5r: 0

### Workflow

#### Actual

* DBMS PostgreSQL-1 - Experiment 1 Client 1: tpcds (1 pods)

#### Planned

* DBMS PostgreSQL-1 - Experiment 1 Client 1: tpcds (1 pods)

### Loading

#### Per Run

| DBMS           |   experiment_run |   SF |   time_load |   time_preload |   time_generate |   time_ingest |   time_postload |   loading_pods |   threads | tenant_id   | type_tenants   |   num_tenants | vol_tenants   |   Throughput [SF/h] | loading_inherited   |
|:---------------|-----------------:|-----:|------------:|---------------:|----------------:|--------------:|----------------:|---------------:|----------:|:------------|:---------------|--------------:|:--------------|--------------------:|:--------------------|
| PostgreSQL-1-1 |                1 |    1 |       99.00 |           5.00 |            1.00 |         47.00 |           38.00 |              8 |         0 |             | None           |             0 | False         |               36.36 | False               |

### Benchmarking

#### Per Connection

| connection           | phase            | job                |   experiment_run |   client |   benchmark_run |   child |   SF |   num_of_queries |   num_of_executions |   time [s] |   Geo Times [s] |   Power@Size [~Q/h] |   Throughput@Size |   tenant_id |
|:---------------------|:-----------------|:-------------------|-----------------:|---------:|----------------:|--------:|-----:|-----------------:|--------------------:|-----------:|----------------:|--------------------:|------------------:|------------:|
| postgresql-1-1-1-1-1 | postgresql-1-1-1 | postgresql-1-1-1-1 |                1 |        1 |               1 |       1 | 1.00 |               99 |                  99 |        174 |            0.29 |            12451.57 |           2048.28 |          -1 |

#### Per Phase

| DBMS             | phase            |   experiment_run |   client |   benchmark_run |   pod_count |   SF |   num_of_queries |   num_of_executions |   time [s] |   Geo Times [s] |   Power@Size [~Q/h] |   Throughput@Size |   tenant_id |
|:-----------------|:-----------------|-----------------:|---------:|----------------:|------------:|-----:|-----------------:|--------------------:|-----------:|----------------:|--------------------:|------------------:|------------:|
| postgresql-1-1-1 | postgresql-1-1-1 |                1 |        1 |               1 |           1 | 1.00 |               99 |                  99 |        174 |            0.29 |            12451.57 |           2048.28 |          -1 |

#### Query Completion per Phase

| phase            |   pods | TPC-DS Q1   | TPC-DS Q2   | TPC-DS Q3   | TPC-DS Q4   | TPC-DS Q5   | TPC-DS Q6   | TPC-DS Q7   | TPC-DS Q8   | TPC-DS Q9   | TPC-DS Q10   | TPC-DS Q11   | TPC-DS Q12   | TPC-DS Q13   | TPC-DS Q14a+b   | TPC-DS Q15   | TPC-DS Q16   | TPC-DS Q17   | TPC-DS Q18   | TPC-DS Q19   | TPC-DS Q20   | TPC-DS Q21   | TPC-DS Q22   | TPC-DS Q23a+b   | TPC-DS Q24a+b   | TPC-DS Q25   | TPC-DS Q26   | TPC-DS Q27   | TPC-DS Q28   | TPC-DS Q29   | TPC-DS Q30   | TPC-DS Q31   | TPC-DS Q32   | TPC-DS Q33   | TPC-DS Q34   | TPC-DS Q35   | TPC-DS Q36   | TPC-DS Q37   | TPC-DS Q38   | TPC-DS Q39a+b   | TPC-DS Q40   | TPC-DS Q41   | TPC-DS Q42   | TPC-DS Q43   | TPC-DS Q44   | TPC-DS Q45   | TPC-DS Q46   | TPC-DS Q47   | TPC-DS Q48   | TPC-DS Q49   | TPC-DS Q50   | TPC-DS Q51   | TPC-DS Q52   | TPC-DS Q53   | TPC-DS Q54   | TPC-DS Q55   | TPC-DS Q56   | TPC-DS Q57   | TPC-DS Q58   | TPC-DS Q59   | TPC-DS Q60   | TPC-DS Q61   | TPC-DS Q62   | TPC-DS Q63   | TPC-DS Q64   | TPC-DS Q65   | TPC-DS Q66   | TPC-DS Q67   | TPC-DS Q68   | TPC-DS Q69   | TPC-DS Q70   | TPC-DS Q71   | TPC-DS Q72   | TPC-DS Q73   | TPC-DS Q74   | TPC-DS Q75   | TPC-DS Q76   | TPC-DS Q77   | TPC-DS Q78   | TPC-DS Q79   | TPC-DS Q80   | TPC-DS Q81   | TPC-DS Q82   | TPC-DS Q83   | TPC-DS Q84   | TPC-DS Q85   | TPC-DS Q86   | TPC-DS Q87   | TPC-DS Q88   | TPC-DS Q89   | TPC-DS Q90   | TPC-DS Q91   | TPC-DS Q92   | TPC-DS Q93   | TPC-DS Q94   | TPC-DS Q95   | TPC-DS Q96   | TPC-DS Q97   | TPC-DS Q98   | TPC-DS Q99   | complete   |
|:-----------------|-------:|:------------|:------------|:------------|:------------|:------------|:------------|:------------|:------------|:------------|:-------------|:-------------|:-------------|:-------------|:----------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:----------------|:----------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:----------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-----------|
| postgresql-1-1-1 |      1 | 1/1         | 1/1         | 1/1         | 1/1         | 1/1         | 1/1         | 1/1         | 1/1         | 1/1         | 1/1          | 1/1          | 1/1          | 1/1          | 1/1             | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1             | 1/1             | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1             | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | yes        |

Pods that completed each query, out of the pods the phase ran (`completed/pods`). Counted per phase, so a failure in one phase does not change another phase's row. `complete` = every pod completed every active query.

### Latency of Timer Execution [ms]
| Queries       |   postgresql-1-1-1-1-1 |
|:--------------|-----------------------:|
| TPC-DS Q1     |                 128.96 |
| TPC-DS Q2     |                 208.02 |
| TPC-DS Q3     |                 157.96 |
| TPC-DS Q4     |                6228.00 |
| TPC-DS Q5     |                 390.73 |
| TPC-DS Q6     |               53144.70 |
| TPC-DS Q7     |                 309.36 |
| TPC-DS Q8     |                 208.65 |
| TPC-DS Q9     |                1865.27 |
| TPC-DS Q10    |                 930.40 |
| TPC-DS Q11    |                3485.30 |
| TPC-DS Q12    |                  60.36 |
| TPC-DS Q13    |                 499.94 |
| TPC-DS Q14a+b |                1817.96 |
| TPC-DS Q15    |                 101.39 |
| TPC-DS Q16    |                 160.00 |
| TPC-DS Q17    |                 261.92 |
| TPC-DS Q18    |                 317.61 |
| TPC-DS Q19    |                 134.15 |
| TPC-DS Q20    |                  88.30 |
| TPC-DS Q21    |                 168.65 |
| TPC-DS Q22    |                2544.59 |
| TPC-DS Q23a+b |                4051.66 |
| TPC-DS Q24a+b |                 523.98 |
| TPC-DS Q25    |                 275.26 |
| TPC-DS Q26    |                 201.46 |
| TPC-DS Q27    |                 293.14 |
| TPC-DS Q28    |                 585.85 |
| TPC-DS Q29    |                 280.32 |
| TPC-DS Q30    |                7740.33 |
| TPC-DS Q31    |                1333.80 |
| TPC-DS Q32    |                 103.11 |
| TPC-DS Q33    |                 316.34 |
| TPC-DS Q34    |                  17.60 |
| TPC-DS Q35    |                 976.62 |
| TPC-DS Q36    |                 296.03 |
| TPC-DS Q37    |                 381.14 |
| TPC-DS Q38    |                 794.00 |
| TPC-DS Q39a+b |                2347.46 |
| TPC-DS Q40    |                 105.87 |
| TPC-DS Q41    |                 732.18 |
| TPC-DS Q42    |                  71.64 |
| TPC-DS Q43    |                  22.86 |
| TPC-DS Q44    |                   3.10 |
| TPC-DS Q45    |                  70.86 |
| TPC-DS Q46    |                  37.27 |
| TPC-DS Q47    |                1570.38 |
| TPC-DS Q48    |                 471.50 |
| TPC-DS Q49    |                 332.08 |
| TPC-DS Q50    |                 335.57 |
| TPC-DS Q51    |                 694.51 |
| TPC-DS Q52    |                  79.54 |
| TPC-DS Q53    |                 101.94 |
| TPC-DS Q54    |                  86.05 |
| TPC-DS Q55    |                  63.91 |
| TPC-DS Q56    |                 317.98 |
| TPC-DS Q57    |                 748.09 |
| TPC-DS Q58    |                 494.66 |
| TPC-DS Q59    |                 339.51 |
| TPC-DS Q60    |                 362.74 |
| TPC-DS Q61    |                  91.87 |
| TPC-DS Q62    |                  77.24 |
| TPC-DS Q63    |                  86.32 |
| TPC-DS Q64    |                 484.00 |
| TPC-DS Q65    |                 411.17 |
| TPC-DS Q66    |                 171.35 |
| TPC-DS Q67    |                2798.33 |
| TPC-DS Q68    |                  32.24 |
| TPC-DS Q69    |                 208.47 |
| TPC-DS Q70    |                 305.03 |
| TPC-DS Q71    |                 302.84 |
| TPC-DS Q72    |                 794.78 |
| TPC-DS Q73    |                  23.67 |
| TPC-DS Q74    |                 973.61 |
| TPC-DS Q75    |                 723.57 |
| TPC-DS Q76    |                 106.87 |
| TPC-DS Q77    |                 271.05 |
| TPC-DS Q78    |                 993.05 |
| TPC-DS Q79    |                 159.56 |
| TPC-DS Q80    |                 374.57 |
| TPC-DS Q81    |               33851.07 |
| TPC-DS Q82    |                 247.81 |
| TPC-DS Q83    |                  64.62 |
| TPC-DS Q84    |                  17.47 |
| TPC-DS Q85    |                 241.89 |
| TPC-DS Q86    |                 168.77 |
| TPC-DS Q87    |                 755.34 |
| TPC-DS Q88    |                2058.81 |
| TPC-DS Q89    |                  84.68 |
| TPC-DS Q90    |                  98.61 |
| TPC-DS Q91    |                  71.17 |
| TPC-DS Q92    |                  42.04 |
| TPC-DS Q93    |                 156.94 |
| TPC-DS Q94    |                 124.16 |
| TPC-DS Q95    |                2818.61 |
| TPC-DS Q96    |                  71.01 |
| TPC-DS Q97    |                 277.88 |
| TPC-DS Q98    |                 143.26 |
| TPC-DS Q99    |                 107.44 |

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
