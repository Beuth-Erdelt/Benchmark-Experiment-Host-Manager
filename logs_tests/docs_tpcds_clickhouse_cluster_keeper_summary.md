## Show Summary

### Workload
TPC-DS Queries SF=3
* Type: tpcds
* Duration: 562s 
* Code: 1796667576
* This includes the reading queries of TPC-DS.
* This experiment compares run time and resource consumption of TPC-DS queries in different DBMS.
  * TPC-DS (SF=3) data is loaded and benchmark is executed.
  * Query ordering is Q1 - Q99.
  * All instances use the same query parameters.
  * Timeout per query is 1800.
  * Data transfer volume per query is also measured.
  * Load durability is relaxed (-xld; restored after the load).
  * Experiment uses bexhoma version 0.13.5.
  * System metrics are monitored by a cluster-wide installation for the SUT.
  * Application metrics are monitored by sidecar containers.
  * Experiment is limited to DBMS ['ClickHouseKeeper'].
  * Import is handled by 8 processes (pods).
  * Loading is fixed to cl-worker38.
  * Benchmarking is fixed to cl-worker38.
  * SUT is fixed to cl-worker36.
  * Workers are fixed to cl-worker36, cl-worker37, cl-worker29.
  * Database is persisted to disk of type nvme and size 50Gi. Persistent storage is removed at experiment start.
  * Loading is tested with [1] threads, split into [8] pods.
  * Benchmarking is tested with [1] threads, split into [1] pods.
  * Benchmarking is run as [1] times the number of benchmarking pods.
  * Experiment is run once.
  * Maximum DBMS across the whole cluster is 10.
  * Loading of a configuration is aborted when its SUT and loading pods stay idle (below 0.05 CPUs) for 15 minutes.
  * Distributed DBMS uses 3 worker nodes, 0 replicas and 0 shards per node.
  * SUT requests 16 CPU and 64Gi RAM. CPU limit is 16. RAM limit is 64Gi.

### Connections
* clickhousekeeper-1-1-1-1-1 uses docker image clickhouse/clickhouse-server:26.8.34.13
  * RAM:2164173156352
  * CPU:INTEL(R) XEON(R) PLATINUM 8570
  * Cores:224
  * host:6.8.0-147-generic
  * node:cl-worker36
  * disk:1010543
  * datadisk:54
  * volume_size:49G
  * volume_used:54M
  * cpu_list:0-223
  * requests_cpu:16
  * requests_memory:64Gi
  * limits_cpu:16
  * limits_memory:64Gi
  * worker 0
    * RAM:1081742733312
    * CPU:AMD EPYC 7502 32-Core Processor
    * Cores:128
    * host:6.8.0-146-generic
    * node:cl-worker29
    * disk:1321416
    * datadisk:540
    * volume_size:49G
    * volume_used:540M
    * cpu_list:0-127
  * worker 1
    * RAM:1081853997056
    * CPU:Intel(R) Xeon(R) Gold 6438Y+
    * Cores:128
    * host:6.8.0-137-generic
    * node:cl-worker37
    * disk:617297
    * datadisk:929
    * volume_size:49G
    * volume_used:929M
    * cpu_list:0-127
  * worker 2
    * RAM:2164173156352
    * CPU:INTEL(R) XEON(R) PLATINUM 8570
    * Cores:224
    * host:6.8.0-147-generic
    * node:cl-worker36
    * disk:1010543
    * datadisk:733
    * volume_size:49G
    * volume_used:733M
    * cpu_list:0-223
  * resources_total: 64.0 CPU, 256.0 GiB RAM requested in 4 pods
    * sut: 1 x, 16.0 CPU, 64.0 GiB RAM
    * worker: 3 x, 48.0 CPU, 192.0 GiB RAM
  * load_durability: relaxed
  * eval_parameters
    * code:1796667576
    * BEXHOMA_WORKERS:3

### Ingestion
* ClickHouseKeeper-1: 39 of 39 units ok

### SUT Container Restarts
* bexhoma-sut-clickhousekeeper-1-1796667576-7b56bfb455-4vk5b: 0
* bx-w-chk-nvme-tpcds-3-0: 0
* bx-w-chk-nvme-tpcds-3-1: 0
* bx-w-chk-nvme-tpcds-3-2: 0

### Workflow

#### Actual

* DBMS ClickHouseKeeper-1 - Experiment 1 Client 1: tpcds (1 pods)

#### Planned

* DBMS ClickHouseKeeper-1 - Experiment 1 Client 1: tpcds (1 pods)

### Loading

#### Per Run

| DBMS                 |   experiment_run |   SF |   time_load |   time_preload |   time_generate |   time_ingest |   time_postload |   loading_pods |   threads | tenant_id   | type_tenants   |   num_tenants | vol_tenants   |   Throughput [SF/h] | loading_inherited   |
|:---------------------|-----------------:|-----:|------------:|---------------:|----------------:|--------------:|----------------:|---------------:|----------:|:------------|:---------------|--------------:|:--------------|--------------------:|:--------------------|
| ClickHouseKeeper-1-1 |                1 |    3 |       62.00 |           7.00 |            1.00 |         42.00 |            2.00 |              8 |         0 |             | None           |             0 | False         |              174.19 | False               |

### Benchmarking

#### Per Connection

| connection                 | phase                  | job                      |   experiment_run |   client |   benchmark_run |   child |   SF |   num_of_queries |   num_of_executions |   time [s] |   Geo Times [s] |   Power@Size [~Q/h] |   Throughput@Size |   tenant_id |
|:---------------------------|:-----------------------|:-------------------------|-----------------:|---------:|----------------:|--------:|-----:|-----------------:|--------------------:|-----------:|----------------:|--------------------:|------------------:|------------:|
| clickhousekeeper-1-1-1-1-1 | clickhousekeeper-1-1-1 | clickhousekeeper-1-1-1-1 |                1 |        1 |               1 |       1 | 3.00 |               99 |                  99 |        181 |            0.56 |            19938.55 |           5907.18 |          -1 |

#### Per Phase

| DBMS                   | phase                  |   experiment_run |   client |   benchmark_run |   pod_count |   SF |   num_of_queries |   num_of_executions |   time [s] |   Geo Times [s] |   Power@Size [~Q/h] |   Throughput@Size |   tenant_id |
|:-----------------------|:-----------------------|-----------------:|---------:|----------------:|------------:|-----:|-----------------:|--------------------:|-----------:|----------------:|--------------------:|------------------:|------------:|
| clickhousekeeper-1-1-1 | clickhousekeeper-1-1-1 |                1 |        1 |               1 |           1 | 3.00 |               99 |                  99 |        181 |            0.56 |            19938.55 |           5907.18 |          -1 |

#### Query Completion per Phase

| phase                  |   pods | TPC-DS Q1   | TPC-DS Q2   | TPC-DS Q3   | TPC-DS Q4   | TPC-DS Q5   | TPC-DS Q6   | TPC-DS Q7   | TPC-DS Q8   | TPC-DS Q9   | TPC-DS Q10   | TPC-DS Q11   | TPC-DS Q12   | TPC-DS Q13   | TPC-DS Q14a+b   | TPC-DS Q15   | TPC-DS Q16   | TPC-DS Q17   | TPC-DS Q18   | TPC-DS Q19   | TPC-DS Q20   | TPC-DS Q21   | TPC-DS Q22   | TPC-DS Q23a+b   | TPC-DS Q24a+b   | TPC-DS Q25   | TPC-DS Q26   | TPC-DS Q27   | TPC-DS Q28   | TPC-DS Q29   | TPC-DS Q30   | TPC-DS Q31   | TPC-DS Q32   | TPC-DS Q33   | TPC-DS Q34   | TPC-DS Q35   | TPC-DS Q36   | TPC-DS Q37   | TPC-DS Q38   | TPC-DS Q39a+b   | TPC-DS Q40   | TPC-DS Q41   | TPC-DS Q42   | TPC-DS Q43   | TPC-DS Q44   | TPC-DS Q45   | TPC-DS Q46   | TPC-DS Q47   | TPC-DS Q48   | TPC-DS Q49   | TPC-DS Q50   | TPC-DS Q51   | TPC-DS Q52   | TPC-DS Q53   | TPC-DS Q54   | TPC-DS Q55   | TPC-DS Q56   | TPC-DS Q57   | TPC-DS Q58   | TPC-DS Q59   | TPC-DS Q60   | TPC-DS Q61   | TPC-DS Q62   | TPC-DS Q63   | TPC-DS Q64   | TPC-DS Q65   | TPC-DS Q66   | TPC-DS Q67   | TPC-DS Q68   | TPC-DS Q69   | TPC-DS Q70   | TPC-DS Q71   | TPC-DS Q72   | TPC-DS Q73   | TPC-DS Q74   | TPC-DS Q75   | TPC-DS Q76   | TPC-DS Q77   | TPC-DS Q78   | TPC-DS Q79   | TPC-DS Q80   | TPC-DS Q81   | TPC-DS Q82   | TPC-DS Q83   | TPC-DS Q84   | TPC-DS Q85   | TPC-DS Q86   | TPC-DS Q87   | TPC-DS Q88   | TPC-DS Q89   | TPC-DS Q90   | TPC-DS Q91   | TPC-DS Q92   | TPC-DS Q93   | TPC-DS Q94   | TPC-DS Q95   | TPC-DS Q96   | TPC-DS Q97   | TPC-DS Q98   | TPC-DS Q99   | complete   |
|:-----------------------|-------:|:------------|:------------|:------------|:------------|:------------|:------------|:------------|:------------|:------------|:-------------|:-------------|:-------------|:-------------|:----------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:----------------|:----------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:----------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-----------|
| clickhousekeeper-1-1-1 |      1 | 1/1         | 1/1         | 1/1         | 1/1         | 1/1         | 1/1         | 1/1         | 1/1         | 1/1         | 1/1          | 1/1          | 1/1          | 1/1          | 1/1             | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1             | 1/1             | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1             | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | yes        |

Pods that completed each query, out of the pods the phase ran (`completed/pods`). Counted per phase, so a failure in one phase does not change another phase's row. `complete` = every pod completed every active query.

### Latency of Timer Execution [ms]
| Queries       |   clickhousekeeper-1-1-1-1-1 |
|:--------------|-----------------------------:|
| TPC-DS Q1     |                       295.02 |
| TPC-DS Q2     |                       257.19 |
| TPC-DS Q3     |                       738.24 |
| TPC-DS Q4     |                     44727.02 |
| TPC-DS Q5     |                       517.53 |
| TPC-DS Q6     |                      1376.01 |
| TPC-DS Q7     |                       669.27 |
| TPC-DS Q8     |                       212.96 |
| TPC-DS Q9     |                       331.26 |
| TPC-DS Q10    |                      1781.28 |
| TPC-DS Q11    |                     12445.10 |
| TPC-DS Q12    |                       126.42 |
| TPC-DS Q13    |                       668.02 |
| TPC-DS Q14a+b |                      3579.01 |
| TPC-DS Q15    |                       177.81 |
| TPC-DS Q16    |                       273.07 |
| TPC-DS Q17    |                      1932.57 |
| TPC-DS Q18    |                       955.85 |
| TPC-DS Q19    |                      2038.60 |
| TPC-DS Q20    |                       164.94 |
| TPC-DS Q21    |                       147.59 |
| TPC-DS Q22    |                       206.47 |
| TPC-DS Q23a+b |                      5212.27 |
| TPC-DS Q24a+b |                      1897.95 |
| TPC-DS Q25    |                      1767.57 |
| TPC-DS Q26    |                       862.44 |
| TPC-DS Q27    |                       765.14 |
| TPC-DS Q28    |                       264.16 |
| TPC-DS Q29    |                      1633.56 |
| TPC-DS Q30    |                       299.61 |
| TPC-DS Q31    |                      1036.99 |
| TPC-DS Q32    |                       129.36 |
| TPC-DS Q33    |                       198.47 |
| TPC-DS Q34    |                       143.90 |
| TPC-DS Q35    |                      1568.07 |
| TPC-DS Q36    |                       120.78 |
| TPC-DS Q37    |                      1687.10 |
| TPC-DS Q38    |                       623.37 |
| TPC-DS Q39a+b |                      1224.14 |
| TPC-DS Q40    |                       223.65 |
| TPC-DS Q41    |                        55.33 |
| TPC-DS Q42    |                       639.58 |
| TPC-DS Q43    |                       592.52 |
| TPC-DS Q44    |                        67.62 |
| TPC-DS Q45    |                       225.58 |
| TPC-DS Q46    |                       149.70 |
| TPC-DS Q47    |                      7031.84 |
| TPC-DS Q48    |                       556.75 |
| TPC-DS Q49    |                       285.79 |
| TPC-DS Q50    |                       524.80 |
| TPC-DS Q51    |                       342.82 |
| TPC-DS Q52    |                       656.48 |
| TPC-DS Q53    |                      1011.40 |
| TPC-DS Q54    |                       290.81 |
| TPC-DS Q55    |                       766.35 |
| TPC-DS Q56    |                       214.99 |
| TPC-DS Q57    |                      3471.64 |
| TPC-DS Q58    |                       271.53 |
| TPC-DS Q59    |                       338.83 |
| TPC-DS Q60    |                       239.33 |
| TPC-DS Q61    |                       388.68 |
| TPC-DS Q62    |                        99.78 |
| TPC-DS Q63    |                      1029.80 |
| TPC-DS Q64    |                      9648.05 |
| TPC-DS Q65    |                       471.79 |
| TPC-DS Q66    |                       443.75 |
| TPC-DS Q67    |                      2161.42 |
| TPC-DS Q68    |                       183.28 |
| TPC-DS Q69    |                      1361.65 |
| TPC-DS Q70    |                       237.12 |
| TPC-DS Q71    |                       216.50 |
| TPC-DS Q72    |                      9114.34 |
| TPC-DS Q73    |                       115.85 |
| TPC-DS Q74    |                     10480.49 |
| TPC-DS Q75    |                      1410.93 |
| TPC-DS Q76    |                       136.89 |
| TPC-DS Q77    |                       267.84 |
| TPC-DS Q78    |                       949.72 |
| TPC-DS Q79    |                       152.49 |
| TPC-DS Q80    |                       723.82 |
| TPC-DS Q81    |                       234.81 |
| TPC-DS Q82    |                      1663.88 |
| TPC-DS Q83    |                       299.74 |
| TPC-DS Q84    |                       432.96 |
| TPC-DS Q85    |                      1650.61 |
| TPC-DS Q86    |                        88.21 |
| TPC-DS Q87    |                       581.07 |
| TPC-DS Q88    |                       636.20 |
| TPC-DS Q89    |                      1008.15 |
| TPC-DS Q90    |                       136.40 |
| TPC-DS Q91    |                       557.16 |
| TPC-DS Q92    |                       131.29 |
| TPC-DS Q93    |                       375.34 |
| TPC-DS Q94    |                       282.71 |
| TPC-DS Q95    |                      1866.50 |
| TPC-DS Q96    |                       104.42 |
| TPC-DS Q97    |                       420.13 |
| TPC-DS Q98    |                       198.01 |
| TPC-DS Q99    |                       181.68 |

### Errors (failed queries)

No errors

### Warnings (result mismatch)

No warnings

### Monitoring

### Loading phase: SUT deployment

| DBMS                     |   CPU [CPUs] |   Max CPU |   Max RAM [Gb] |   Max RAM Cached [Gb] |
|:-------------------------|-------------:|----------:|---------------:|----------------------:|
| clickhousekeeper-1-1-1-1 |        21.24 |      0.26 |           0.48 |                  0.52 |

### Loading phase: component worker

| DBMS                     |   CPU [CPUs] |   Max CPU |   Max RAM [Gb] |   Max RAM Cached [Gb] |
|:-------------------------|-------------:|----------:|---------------:|----------------------:|
| clickhousekeeper-1-1-1-1 |        86.01 |      0.90 |           1.51 |                  3.31 |

### Benchmarking phase: SUT deployment

| DBMS                     |   CPU [CPUs] |   Max CPU |   Max RAM [Gb] |   Max RAM Cached [Gb] |
|:-------------------------|-------------:|----------:|---------------:|----------------------:|
| clickhousekeeper-1-1-1-1 |       300.38 |      2.69 |           3.40 |                  3.48 |

### Benchmarking phase: component worker

| DBMS                     |   CPU [CPUs] |   Max CPU |   Max RAM [Gb] |   Max RAM Cached [Gb] |
|:-------------------------|-------------:|----------:|---------------:|----------------------:|
| clickhousekeeper-1-1-1-1 |       886.25 |      7.50 |           7.78 |                  9.72 |

### Application Metrics

#### Loading phase: component worker

| DBMS                     |   Queries [queries/s] |   Running Queries [count] |   Failed Queries [count] |   Rows Read [rows/s] |   Data Read, uncompressed [MiB/s] |
|:-------------------------|----------------------:|--------------------------:|-------------------------:|---------------------:|----------------------------------:|
| clickhousekeeper-1-1-1-1 |                  1.61 |                      0.00 |                     0.00 |            519131.73 |                             30.73 |

#### Benchmarking phase: component worker

| DBMS                     |   Queries [queries/s] |   Running Queries [count] |   Failed Queries [count] |   Rows Read [rows/s] |   Data Read, uncompressed [MiB/s] |
|:-------------------------|----------------------:|--------------------------:|-------------------------:|---------------------:|----------------------------------:|
| clickhousekeeper-1-1-1-1 |                 10.99 |                      6.00 |                     0.00 |          60146148.85 |                           1170.18 |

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
* TEST passed: Loading phase: SUT deployment contains no 0 or NaN in CPU [CPUs]
* TEST passed: Loading phase: component worker contains no 0 or NaN in CPU [CPUs]
* TEST passed: Benchmarking phase: SUT deployment contains no 0 or NaN in CPU [CPUs]
* TEST passed: Benchmarking phase: component worker contains no 0 or NaN in CPU [CPUs]
* TEST passed: Monitoring returned data
* TEST passed: All expected metrics present (134 metric files)
* TEST passed: No monitoring metrics missing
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
