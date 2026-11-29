## Show Summary

### Workload
TPC-DS Queries SF=3
* Type: tpcds
* Duration: 466s 
* Code: 1795975709
* This includes the reading queries of TPC-DS.
* This experiment compares run time and resource consumption of TPC-DS queries in different DBMS.
  * TPC-DS (SF=3) data is loaded and benchmark is executed.
  * Query ordering is Q1 - Q99.
  * All instances use the same query parameters.
  * Timeout per query is 1800.
  * Data transfer volume per query is also measured.
  * Load durability is relaxed (-xld; restored after the load).
  * Experiment uses bexhoma version 0.13.1.
  * System metrics are monitored by a cluster-wide installation for the SUT.
  * Application metrics are monitored by sidecar containers.
  * Experiment is limited to DBMS ['StarRocksCluster'].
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
  * Distributed DBMS uses 3 worker nodes, 0 replicas and 0 shards per node.
  * SUT requests 16 CPU and 64Gi RAM. CPU limit is 16. RAM limit is 64Gi.

### Connections
* starrockscluster-1-1-1-1-1 uses docker image starrocks/fe-ubuntu:4.1.8
  * RAM:2164173156352
  * CPU:INTEL(R) XEON(R) PLATINUM 8570
  * Cores:224
  * host:6.8.0-147-generic
  * node:cl-worker36
  * disk:914120
  * cpu_list:0-223
  * requests_cpu:16
  * requests_memory:64Gi
  * limits_cpu:16
  * limits_memory:64Gi
  * fe 0
    * RAM:1081853997056
    * CPU:Intel(R) Xeon(R) Gold 6438Y+
    * Cores:128
    * host:6.8.0-137-generic
    * node:cl-worker37
    * disk:690932
    * datadisk:2
    * volume_size:9.8G
    * volume_used:1.1M
    * cpu_list:0-127
  * worker 0
    * RAM:1081853997056
    * CPU:Intel(R) Xeon(R) Gold 6438Y+
    * Cores:128
    * host:6.8.0-137-generic
    * node:cl-worker37
    * disk:690932
    * datadisk:2112
    * volume_size:49G
    * volume_used:2.1G
    * cpu_list:0-127
  * worker 1
    * RAM:2164173156352
    * CPU:INTEL(R) XEON(R) PLATINUM 8570
    * Cores:224
    * host:6.8.0-147-generic
    * node:cl-worker36
    * disk:914147
    * datadisk:2112
    * volume_size:49G
    * volume_used:2.1G
    * cpu_list:0-223
  * worker 2
    * RAM:1081742733312
    * CPU:AMD EPYC 7502 32-Core Processor
    * Cores:128
    * host:6.8.0-146-generic
    * node:cl-worker29
    * disk:777798
    * datadisk:2112
    * volume_size:49G
    * volume_used:2.1G
    * cpu_list:0-127
  * resources_total: 49.25 CPU, 196.5 GiB RAM requested in 5 pods
    * fe: 1 x, 1.0 CPU, 4.0 GiB RAM
    * worker: 3 x, 48.0 CPU, 192.0 GiB RAM
    * sut: 1 x, 0.25 CPU, 0.5 GiB RAM
  * load_durability: relaxed
  * eval_parameters
    * code:1795975709
    * BEXHOMA_WORKERS:3

### Ingestion
* StarRocksCluster-1: 39 of 39 units ok

### SUT Container Restarts
* bexhoma-sut-starrockscluster-1-1795975709-688fc4b4d-gbfx6: 0
* bx-fe-src-nvme-tpcds-3-0: 0
* bx-w-src-nvme-tpcds-3-0: 0
* bx-w-src-nvme-tpcds-3-1: 0
* bx-w-src-nvme-tpcds-3-2: 0

### Workflow

#### Actual

* DBMS StarRocksCluster-1 - Experiment 1 Client 1: tpcds (1 pods)

#### Planned

* DBMS StarRocksCluster-1 - Experiment 1 Client 1: tpcds (1 pods)

### Loading

#### Per Run

| DBMS                 |   experiment_run |   SF |   time_load |   time_preload |   time_generate |   time_ingest |   time_postload |   loading_pods |   threads | tenant_id   | type_tenants   |   num_tenants | vol_tenants   |   Throughput [SF/h] | loading_inherited   |
|:---------------------|-----------------:|-----:|------------:|---------------:|----------------:|--------------:|----------------:|---------------:|----------:|:------------|:---------------|--------------:|:--------------|--------------------:|:--------------------|
| StarRocksCluster-1-1 |                1 |    3 |       95.00 |           9.00 |            1.00 |         69.00 |            6.00 |              8 |         0 |             | None           |             0 | False         |              113.68 | False               |

### Benchmarking

#### Per Connection

| connection                 | phase                  | job                      |   experiment_run |   client |   benchmark_run |   child |   SF |   num_of_queries |   num_of_executions |   time [s] |   Geo Times [s] |   Power@Size [~Q/h] |   Throughput@Size |   tenant_id |
|:---------------------------|:-----------------------|:-------------------------|-----------------:|---------:|----------------:|--------:|-----:|-----------------:|--------------------:|-----------:|----------------:|--------------------:|------------------:|------------:|
| starrockscluster-1-1-1-1-1 | starrockscluster-1-1-1 | starrockscluster-1-1-1-1 |                1 |        1 |               1 |       1 | 3.00 |               99 |                  99 |         36 |            0.20 |            58139.20 |          29700.00 |          -1 |

#### Per Phase

| DBMS                   | phase                  |   experiment_run |   client |   benchmark_run |   pod_count |   SF |   num_of_queries |   num_of_executions |   time [s] |   Geo Times [s] |   Power@Size [~Q/h] |   Throughput@Size |   tenant_id |
|:-----------------------|:-----------------------|-----------------:|---------:|----------------:|------------:|-----:|-----------------:|--------------------:|-----------:|----------------:|--------------------:|------------------:|------------:|
| starrockscluster-1-1-1 | starrockscluster-1-1-1 |                1 |        1 |               1 |           1 | 3.00 |               99 |                  99 |         36 |            0.20 |            58139.20 |          29700.00 |          -1 |

#### Query Completion per Phase

| phase                  |   pods | TPC-DS Q1   | TPC-DS Q2   | TPC-DS Q3   | TPC-DS Q4   | TPC-DS Q5   | TPC-DS Q6   | TPC-DS Q7   | TPC-DS Q8   | TPC-DS Q9   | TPC-DS Q10   | TPC-DS Q11   | TPC-DS Q12   | TPC-DS Q13   | TPC-DS Q14a+b   | TPC-DS Q15   | TPC-DS Q16   | TPC-DS Q17   | TPC-DS Q18   | TPC-DS Q19   | TPC-DS Q20   | TPC-DS Q21   | TPC-DS Q22   | TPC-DS Q23a+b   | TPC-DS Q24a+b   | TPC-DS Q25   | TPC-DS Q26   | TPC-DS Q27   | TPC-DS Q28   | TPC-DS Q29   | TPC-DS Q30   | TPC-DS Q31   | TPC-DS Q32   | TPC-DS Q33   | TPC-DS Q34   | TPC-DS Q35   | TPC-DS Q36   | TPC-DS Q37   | TPC-DS Q38   | TPC-DS Q39a+b   | TPC-DS Q40   | TPC-DS Q41   | TPC-DS Q42   | TPC-DS Q43   | TPC-DS Q44   | TPC-DS Q45   | TPC-DS Q46   | TPC-DS Q47   | TPC-DS Q48   | TPC-DS Q49   | TPC-DS Q50   | TPC-DS Q51   | TPC-DS Q52   | TPC-DS Q53   | TPC-DS Q54   | TPC-DS Q55   | TPC-DS Q56   | TPC-DS Q57   | TPC-DS Q58   | TPC-DS Q59   | TPC-DS Q60   | TPC-DS Q61   | TPC-DS Q62   | TPC-DS Q63   | TPC-DS Q64   | TPC-DS Q65   | TPC-DS Q66   | TPC-DS Q67   | TPC-DS Q68   | TPC-DS Q69   | TPC-DS Q70   | TPC-DS Q71   | TPC-DS Q72   | TPC-DS Q73   | TPC-DS Q74   | TPC-DS Q75   | TPC-DS Q76   | TPC-DS Q77   | TPC-DS Q78   | TPC-DS Q79   | TPC-DS Q80   | TPC-DS Q81   | TPC-DS Q82   | TPC-DS Q83   | TPC-DS Q84   | TPC-DS Q85   | TPC-DS Q86   | TPC-DS Q87   | TPC-DS Q88   | TPC-DS Q89   | TPC-DS Q90   | TPC-DS Q91   | TPC-DS Q92   | TPC-DS Q93   | TPC-DS Q94   | TPC-DS Q95   | TPC-DS Q96   | TPC-DS Q97   | TPC-DS Q98   | TPC-DS Q99   | complete   |
|:-----------------------|-------:|:------------|:------------|:------------|:------------|:------------|:------------|:------------|:------------|:------------|:-------------|:-------------|:-------------|:-------------|:----------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:----------------|:----------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:----------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-----------|
| starrockscluster-1-1-1 |      1 | 1/1         | 1/1         | 1/1         | 1/1         | 1/1         | 1/1         | 1/1         | 1/1         | 1/1         | 1/1          | 1/1          | 1/1          | 1/1          | 1/1             | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1             | 1/1             | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1             | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | yes        |

Pods that completed each query, out of the pods the phase ran (`completed/pods`). Counted per phase, so a failure in one phase does not change another phase's row. `complete` = every pod completed every active query.

### Latency of Timer Execution [ms]
| Queries       |   starrockscluster-1-1-1-1-1 |
|:--------------|-----------------------------:|
| TPC-DS Q1     |                       548.97 |
| TPC-DS Q2     |                       407.84 |
| TPC-DS Q3     |                       144.77 |
| TPC-DS Q4     |                       773.05 |
| TPC-DS Q5     |                       382.17 |
| TPC-DS Q6     |                       206.81 |
| TPC-DS Q7     |                       265.28 |
| TPC-DS Q8     |                       190.98 |
| TPC-DS Q9     |                       252.56 |
| TPC-DS Q10    |                       237.57 |
| TPC-DS Q11    |                       506.65 |
| TPC-DS Q12    |                       165.64 |
| TPC-DS Q13    |                       262.53 |
| TPC-DS Q14a+b |                      2024.78 |
| TPC-DS Q15    |                       153.70 |
| TPC-DS Q16    |                       182.97 |
| TPC-DS Q17    |                       194.82 |
| TPC-DS Q18    |                       188.29 |
| TPC-DS Q19    |                       130.27 |
| TPC-DS Q20    |                       113.40 |
| TPC-DS Q21    |                       140.01 |
| TPC-DS Q22    |                       396.60 |
| TPC-DS Q23a+b |                       950.70 |
| TPC-DS Q24a+b |                       338.89 |
| TPC-DS Q25    |                       190.35 |
| TPC-DS Q26    |                       164.26 |
| TPC-DS Q27    |                       176.57 |
| TPC-DS Q28    |                       193.47 |
| TPC-DS Q29    |                       234.31 |
| TPC-DS Q30    |                       141.46 |
| TPC-DS Q31    |                       254.65 |
| TPC-DS Q32    |                       107.00 |
| TPC-DS Q33    |                       208.57 |
| TPC-DS Q34    |                       125.10 |
| TPC-DS Q35    |                       178.91 |
| TPC-DS Q36    |                       195.22 |
| TPC-DS Q37    |                       146.22 |
| TPC-DS Q38    |                       210.47 |
| TPC-DS Q39a+b |                       383.51 |
| TPC-DS Q40    |                       192.65 |
| TPC-DS Q41    |                       119.89 |
| TPC-DS Q42    |                        89.36 |
| TPC-DS Q43    |                        67.48 |
| TPC-DS Q44    |                       121.99 |
| TPC-DS Q45    |                       153.12 |
| TPC-DS Q46    |                       106.64 |
| TPC-DS Q47    |                       357.17 |
| TPC-DS Q48    |                       198.29 |
| TPC-DS Q49    |                       199.49 |
| TPC-DS Q50    |                       159.51 |
| TPC-DS Q51    |                       245.67 |
| TPC-DS Q52    |                        78.29 |
| TPC-DS Q53    |                       137.38 |
| TPC-DS Q54    |                       169.07 |
| TPC-DS Q55    |                        73.75 |
| TPC-DS Q56    |                       223.04 |
| TPC-DS Q57    |                       259.44 |
| TPC-DS Q58    |                       225.24 |
| TPC-DS Q59    |                       241.23 |
| TPC-DS Q60    |                       187.91 |
| TPC-DS Q61    |                       111.20 |
| TPC-DS Q62    |                       127.68 |
| TPC-DS Q63    |                       103.95 |
| TPC-DS Q64    |                       310.90 |
| TPC-DS Q65    |                       176.30 |
| TPC-DS Q66    |                       259.50 |
| TPC-DS Q67    |                       472.05 |
| TPC-DS Q68    |                        80.02 |
| TPC-DS Q69    |                       132.15 |
| TPC-DS Q70    |                       214.62 |
| TPC-DS Q71    |                       123.31 |
| TPC-DS Q72    |                       194.88 |
| TPC-DS Q73    |                        63.30 |
| TPC-DS Q74    |                       306.21 |
| TPC-DS Q75    |                       324.17 |
| TPC-DS Q76    |                       131.38 |
| TPC-DS Q77    |                       160.05 |
| TPC-DS Q78    |                       197.24 |
| TPC-DS Q79    |                       154.27 |
| TPC-DS Q80    |                       371.83 |
| TPC-DS Q81    |                       168.33 |
| TPC-DS Q82    |                       137.04 |
| TPC-DS Q83    |                       157.18 |
| TPC-DS Q84    |                       101.40 |
| TPC-DS Q85    |                       136.12 |
| TPC-DS Q86    |                        96.78 |
| TPC-DS Q87    |                       219.94 |
| TPC-DS Q88    |                       211.17 |
| TPC-DS Q89    |                       118.80 |
| TPC-DS Q90    |                        95.54 |
| TPC-DS Q91    |                       100.83 |
| TPC-DS Q92    |                        71.09 |
| TPC-DS Q93    |                       106.39 |
| TPC-DS Q94    |                       172.74 |
| TPC-DS Q95    |                       459.55 |
| TPC-DS Q96    |                       182.86 |
| TPC-DS Q97    |                       115.61 |
| TPC-DS Q98    |                       134.33 |
| TPC-DS Q99    |                       129.05 |

### Errors (failed queries)

No errors

### Warnings (result mismatch)

No warnings

### Monitoring

### Loading phase: component fe

| DBMS                     |   CPU [CPUs] |   Max CPU |   Max RAM [Gb] |   Max RAM Cached [Gb] |
|:-------------------------|-------------:|----------:|---------------:|----------------------:|
| starrockscluster-1-1-1-1 |        12.04 |      0.13 |           0.65 |                  0.65 |

### Loading phase: component worker

| DBMS                     |   CPU [CPUs] |   Max CPU |   Max RAM [Gb] |   Max RAM Cached [Gb] |
|:-------------------------|-------------:|----------:|---------------:|----------------------:|
| starrockscluster-1-1-1-1 |       112.95 |      2.06 |           2.59 |                  6.66 |

### Benchmarking phase: component fe

| DBMS                     |   CPU [CPUs] |   Max CPU |   Max RAM [Gb] |   Max RAM Cached [Gb] |
|:-------------------------|-------------:|----------:|---------------:|----------------------:|
| starrockscluster-1-1-1-1 |        19.01 |      0.43 |           0.74 |                  0.75 |

### Benchmarking phase: component worker

| DBMS                     |   CPU [CPUs] |   Max CPU |   Max RAM [Gb] |   Max RAM Cached [Gb] |
|:-------------------------|-------------:|----------:|---------------:|----------------------:|
| starrockscluster-1-1-1-1 |       150.49 |      4.80 |           6.95 |                 12.24 |

### Application Metrics

#### Loading phase: component worker

| DBMS                     |   Queries [queries/s] |   Failed Queries [count] |   Query Latency, 99th Percentile [ms] |   Rows Read [rows/s] |   Data Read [MiB/s] |
|:-------------------------|----------------------:|-------------------------:|--------------------------------------:|---------------------:|--------------------:|
| starrockscluster-1-1-1-1 |                  0.06 |                     0.00 |                                217.00 |                 0.00 |                0.00 |

#### Benchmarking phase: component worker

| DBMS                     |   Queries [queries/s] |   Failed Queries [count] |   Query Latency, 99th Percentile [ms] |   Rows Read [rows/s] |   Data Read [MiB/s] |
|:-------------------------|----------------------:|-------------------------:|--------------------------------------:|---------------------:|--------------------:|
| starrockscluster-1-1-1-1 |                  0.08 |                     0.00 |                               1579.00 |           3165553.85 |               45.18 |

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
* TEST passed: Loading phase: component fe contains no 0 or NaN in CPU [CPUs]
* TEST passed: Loading phase: component worker contains no 0 or NaN in CPU [CPUs]
* TEST passed: Benchmarking phase: component fe contains no 0 or NaN in CPU [CPUs]
* TEST passed: Benchmarking phase: component worker contains no 0 or NaN in CPU [CPUs]
* TEST passed: Monitoring returned data
* TEST passed: All expected metrics present (132 metric files)
* TEST passed: No monitoring metrics missing
* TEST passed: Geo Times [s] contains no 0 or NaN
* TEST passed: Power@Size [~Q/h] contains no 0 or NaN
* TEST passed: Throughput@Size contains no 0 or NaN
* TEST passed: No SQL errors
* TEST passed: No SQL warnings
* TEST passed: All active queries counted in the totals
* TEST skipped: EXPLAIN captured for every active query (-se/--store-explain not used)
* TEST passed: Workflow as planned
* TEST passed: Results of all benchmarker pods
* TEST passed: Benchmarker pods without errors

Test successful!
