## Show Summary

### Workload
TPC-DS Queries SF=3
* Type: tpcds
* Duration: 453s 
* Code: 1795965903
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
  * Experiment is limited to DBMS ['StarRocks'].
  * Import is handled by 8 processes (pods).
  * Loading is fixed to cl-worker38.
  * Benchmarking is fixed to cl-worker38.
  * SUT is fixed to cl-worker36.
  * Database is persisted to disk of type nvme and size 50Gi. Persistent storage is removed at experiment start.
  * Loading is tested with [1] threads, split into [8] pods.
  * Benchmarking is tested with [1] threads, split into [1] pods.
  * Benchmarking is run as [1] times the number of benchmarking pods.
  * Experiment is run once.
  * Maximum DBMS across the whole cluster is 10.
  * SUT requests 16 CPU and 64Gi RAM. CPU limit is 16. RAM limit is 64Gi.

### Connections
* starrocks-1-1-1-1-1 uses docker image starrocks/allin1-ubuntu:4.1.8
  * RAM:2164173156352
  * CPU:INTEL(R) XEON(R) PLATINUM 8570
  * Cores:224
  * host:6.8.0-147-generic
  * node:cl-worker36
  * disk:843862
  * datadisk:2110
  * volume_size:49G
  * volume_used:2.1G
  * cpu_list:0-223
  * requests_cpu:16
  * requests_memory:64Gi
  * limits_cpu:16
  * limits_memory:64Gi
  * resources_total: 16.0 CPU, 64.0 GiB RAM requested in 1 pods
    * sut: 1 x, 16.0 CPU, 64.0 GiB RAM
  * load_durability: relaxed
  * eval_parameters
    * code:1795965903

### Ingestion
* StarRocks-1: 39 of 39 units ok

### SUT Container Restarts
* bexhoma-sut-starrocks-1-1795965903-95bb8b96f-9zgxl: 0

### Workflow

#### Actual

* DBMS StarRocks-1 - Experiment 1 Client 1: tpcds (1 pods)

#### Planned

* DBMS StarRocks-1 - Experiment 1 Client 1: tpcds (1 pods)

### Loading

#### Per Run

| DBMS          |   experiment_run |   SF |   time_load |   time_preload |   time_generate |   time_ingest |   time_postload |   loading_pods |   threads | tenant_id   | type_tenants   |   num_tenants | vol_tenants   |   Throughput [SF/h] | loading_inherited   |
|:--------------|-----------------:|-----:|------------:|---------------:|----------------:|--------------:|----------------:|---------------:|----------:|:------------|:---------------|--------------:|:--------------|--------------------:|:--------------------|
| StarRocks-1-1 |                1 |    3 |       84.00 |          10.00 |            1.00 |         57.00 |            7.00 |              8 |         0 |             | None           |             0 | False         |              128.57 | False               |

### Benchmarking

#### Per Connection

| connection          | phase           | job               |   experiment_run |   client |   benchmark_run |   child |   SF |   num_of_queries |   num_of_executions |   time [s] |   Geo Times [s] |   Power@Size [~Q/h] |   Throughput@Size |   tenant_id |
|:--------------------|:----------------|:------------------|-----------------:|---------:|----------------:|--------:|-----:|-----------------:|--------------------:|-----------:|----------------:|--------------------:|------------------:|------------:|
| starrocks-1-1-1-1-1 | starrocks-1-1-1 | starrocks-1-1-1-1 |                1 |        1 |               1 |       1 | 3.00 |               99 |                  99 |         33 |            0.09 |           121921.78 |          32400.00 |          -1 |

#### Per Phase

| DBMS            | phase           |   experiment_run |   client |   benchmark_run |   pod_count |   SF |   num_of_queries |   num_of_executions |   time [s] |   Geo Times [s] |   Power@Size [~Q/h] |   Throughput@Size |   tenant_id |
|:----------------|:----------------|-----------------:|---------:|----------------:|------------:|-----:|-----------------:|--------------------:|-----------:|----------------:|--------------------:|------------------:|------------:|
| starrocks-1-1-1 | starrocks-1-1-1 |                1 |        1 |               1 |           1 | 3.00 |               99 |                  99 |         33 |            0.09 |           121921.78 |          32400.00 |          -1 |

#### Query Completion per Phase

| phase           |   pods | TPC-DS Q1   | TPC-DS Q2   | TPC-DS Q3   | TPC-DS Q4   | TPC-DS Q5   | TPC-DS Q6   | TPC-DS Q7   | TPC-DS Q8   | TPC-DS Q9   | TPC-DS Q10   | TPC-DS Q11   | TPC-DS Q12   | TPC-DS Q13   | TPC-DS Q14a+b   | TPC-DS Q15   | TPC-DS Q16   | TPC-DS Q17   | TPC-DS Q18   | TPC-DS Q19   | TPC-DS Q20   | TPC-DS Q21   | TPC-DS Q22   | TPC-DS Q23a+b   | TPC-DS Q24a+b   | TPC-DS Q25   | TPC-DS Q26   | TPC-DS Q27   | TPC-DS Q28   | TPC-DS Q29   | TPC-DS Q30   | TPC-DS Q31   | TPC-DS Q32   | TPC-DS Q33   | TPC-DS Q34   | TPC-DS Q35   | TPC-DS Q36   | TPC-DS Q37   | TPC-DS Q38   | TPC-DS Q39a+b   | TPC-DS Q40   | TPC-DS Q41   | TPC-DS Q42   | TPC-DS Q43   | TPC-DS Q44   | TPC-DS Q45   | TPC-DS Q46   | TPC-DS Q47   | TPC-DS Q48   | TPC-DS Q49   | TPC-DS Q50   | TPC-DS Q51   | TPC-DS Q52   | TPC-DS Q53   | TPC-DS Q54   | TPC-DS Q55   | TPC-DS Q56   | TPC-DS Q57   | TPC-DS Q58   | TPC-DS Q59   | TPC-DS Q60   | TPC-DS Q61   | TPC-DS Q62   | TPC-DS Q63   | TPC-DS Q64   | TPC-DS Q65   | TPC-DS Q66   | TPC-DS Q67   | TPC-DS Q68   | TPC-DS Q69   | TPC-DS Q70   | TPC-DS Q71   | TPC-DS Q72   | TPC-DS Q73   | TPC-DS Q74   | TPC-DS Q75   | TPC-DS Q76   | TPC-DS Q77   | TPC-DS Q78   | TPC-DS Q79   | TPC-DS Q80   | TPC-DS Q81   | TPC-DS Q82   | TPC-DS Q83   | TPC-DS Q84   | TPC-DS Q85   | TPC-DS Q86   | TPC-DS Q87   | TPC-DS Q88   | TPC-DS Q89   | TPC-DS Q90   | TPC-DS Q91   | TPC-DS Q92   | TPC-DS Q93   | TPC-DS Q94   | TPC-DS Q95   | TPC-DS Q96   | TPC-DS Q97   | TPC-DS Q98   | TPC-DS Q99   | complete   |
|:----------------|-------:|:------------|:------------|:------------|:------------|:------------|:------------|:------------|:------------|:------------|:-------------|:-------------|:-------------|:-------------|:----------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:----------------|:----------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:----------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-----------|
| starrocks-1-1-1 |      1 | 1/1         | 1/1         | 1/1         | 1/1         | 1/1         | 1/1         | 1/1         | 1/1         | 1/1         | 1/1          | 1/1          | 1/1          | 1/1          | 1/1             | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1             | 1/1             | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1             | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | yes        |

Pods that completed each query, out of the pods the phase ran (`completed/pods`). Counted per phase, so a failure in one phase does not change another phase's row. `complete` = every pod completed every active query.

### Latency of Timer Execution [ms]
| Queries       |   starrocks-1-1-1-1-1 |
|:--------------|----------------------:|
| TPC-DS Q1     |                171.21 |
| TPC-DS Q2     |                214.77 |
| TPC-DS Q3     |                 61.11 |
| TPC-DS Q4     |                475.90 |
| TPC-DS Q5     |                162.48 |
| TPC-DS Q6     |                 90.68 |
| TPC-DS Q7     |                111.87 |
| TPC-DS Q8     |                 82.48 |
| TPC-DS Q9     |                 99.32 |
| TPC-DS Q10    |                 93.35 |
| TPC-DS Q11    |                210.99 |
| TPC-DS Q12    |                 65.86 |
| TPC-DS Q13    |                 86.17 |
| TPC-DS Q14a+b |               1797.68 |
| TPC-DS Q15    |                 56.55 |
| TPC-DS Q16    |                104.83 |
| TPC-DS Q17    |                 72.75 |
| TPC-DS Q18    |                 77.20 |
| TPC-DS Q19    |                 52.21 |
| TPC-DS Q20    |                 41.71 |
| TPC-DS Q21    |                 52.25 |
| TPC-DS Q22    |                257.89 |
| TPC-DS Q23a+b |                567.78 |
| TPC-DS Q24a+b |                188.93 |
| TPC-DS Q25    |                 62.34 |
| TPC-DS Q26    |                 56.10 |
| TPC-DS Q27    |                 72.59 |
| TPC-DS Q28    |                 92.58 |
| TPC-DS Q29    |                113.13 |
| TPC-DS Q30    |                 71.72 |
| TPC-DS Q31    |                104.02 |
| TPC-DS Q32    |                 41.34 |
| TPC-DS Q33    |                120.67 |
| TPC-DS Q34    |                 62.09 |
| TPC-DS Q35    |                 99.21 |
| TPC-DS Q36    |                 81.29 |
| TPC-DS Q37    |                 75.14 |
| TPC-DS Q38    |                 75.15 |
| TPC-DS Q39a+b |                207.47 |
| TPC-DS Q40    |                 83.73 |
| TPC-DS Q41    |                 84.72 |
| TPC-DS Q42    |                 33.85 |
| TPC-DS Q43    |                 51.81 |
| TPC-DS Q44    |                 68.38 |
| TPC-DS Q45    |                 57.49 |
| TPC-DS Q46    |                 36.94 |
| TPC-DS Q47    |                158.76 |
| TPC-DS Q48    |                 66.98 |
| TPC-DS Q49    |                 83.41 |
| TPC-DS Q50    |                 58.15 |
| TPC-DS Q51    |                143.83 |
| TPC-DS Q52    |                 37.26 |
| TPC-DS Q53    |                 56.66 |
| TPC-DS Q54    |                 52.99 |
| TPC-DS Q55    |                 28.92 |
| TPC-DS Q56    |                105.09 |
| TPC-DS Q57    |                216.44 |
| TPC-DS Q58    |                137.31 |
| TPC-DS Q59    |                268.41 |
| TPC-DS Q60    |                 84.89 |
| TPC-DS Q61    |                 56.17 |
| TPC-DS Q62    |                 54.46 |
| TPC-DS Q63    |                 56.00 |
| TPC-DS Q64    |                161.35 |
| TPC-DS Q65    |                 72.60 |
| TPC-DS Q66    |                 99.51 |
| TPC-DS Q67    |                452.30 |
| TPC-DS Q68    |                 56.44 |
| TPC-DS Q69    |                138.95 |
| TPC-DS Q70    |                 99.12 |
| TPC-DS Q71    |                 54.71 |
| TPC-DS Q72    |                104.77 |
| TPC-DS Q73    |                 39.02 |
| TPC-DS Q74    |                129.22 |
| TPC-DS Q75    |                150.00 |
| TPC-DS Q76    |                 50.85 |
| TPC-DS Q77    |                 91.30 |
| TPC-DS Q78    |                116.10 |
| TPC-DS Q79    |                 58.48 |
| TPC-DS Q80    |                201.98 |
| TPC-DS Q81    |                 88.73 |
| TPC-DS Q82    |                 51.57 |
| TPC-DS Q83    |                 72.41 |
| TPC-DS Q84    |                 50.03 |
| TPC-DS Q85    |                 61.74 |
| TPC-DS Q86    |                 40.33 |
| TPC-DS Q87    |                 84.99 |
| TPC-DS Q88    |                 91.45 |
| TPC-DS Q89    |                 51.51 |
| TPC-DS Q90    |                 48.82 |
| TPC-DS Q91    |                 55.22 |
| TPC-DS Q92    |                 37.77 |
| TPC-DS Q93    |                 47.11 |
| TPC-DS Q94    |                 79.46 |
| TPC-DS Q95    |                326.34 |
| TPC-DS Q96    |                 42.27 |
| TPC-DS Q97    |                 58.20 |
| TPC-DS Q98    |                166.84 |
| TPC-DS Q99    |                 68.76 |

### Errors (failed queries)

No errors

### Warnings (result mismatch)

No warnings

### Monitoring

### Loading phase: SUT deployment

| DBMS              |   CPU [CPUs] |   Max CPU |   Max RAM [Gb] |   Max RAM Cached [Gb] |
|:------------------|-------------:|----------:|---------------:|----------------------:|
| starrocks-1-1-1-1 |        86.25 |      0.81 |           1.63 |                  3.11 |

### Benchmarking phase: SUT deployment

| DBMS              | CPU [CPUs]   |   Max CPU |   Max RAM [Gb] |   Max RAM Cached [Gb] |
|:------------------|:-------------|----------:|---------------:|----------------------:|
| starrocks-1-1-1-1 | n/a          |      1.55 |           3.96 |                  5.90 |

### Application Metrics

#### Loading phase: SUT deployment

| DBMS              |   Queries [queries/s] |   Failed Queries [count] |   Query Latency, 99th Percentile [ms] |   Rows Read [rows/s] |   Data Read [MiB/s] |
|:------------------|----------------------:|-------------------------:|--------------------------------------:|---------------------:|--------------------:|
| starrocks-1-1-1-1 |                  0.01 |                     0.00 |                                140.00 |                 0.00 |                0.00 |

#### Benchmarking phase: SUT deployment

| DBMS              |   Queries [queries/s] |   Failed Queries [count] |   Query Latency, 99th Percentile [ms] |   Rows Read [rows/s] |   Data Read [MiB/s] |
|:------------------|----------------------:|-------------------------:|--------------------------------------:|---------------------:|--------------------:|
| starrocks-1-1-1-1 |                  0.28 |                     0.00 |                               1314.00 |           1766951.51 |               22.66 |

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
* TEST skipped: Benchmarking phase: SUT deployment contains 0 or NaN in CPU [CPUs] (phase shorter than monitoring scrape interval)
* TEST passed: Monitoring returned data
* TEST passed: All expected metrics present (74 metric files)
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
