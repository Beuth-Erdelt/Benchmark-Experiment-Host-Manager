## Show Summary

### Workload
TPC-DS Queries SF=3
* Type: tpcds
* Duration: 783s 
* Code: 1798649690
* This includes the reading queries of TPC-DS.
* This experiment compares run time and resource consumption of TPC-DS queries in different DBMS.
  * TPC-DS (SF=3) data is loaded and benchmark is executed.
  * Query ordering is Q1 - Q99.
  * All instances use the same query parameters.
  * Timeout per query is 1800.
  * Data transfer volume per query is also measured.
  * Load durability is relaxed (-xld; restored after the load).
  * Experiment uses bexhoma version 0.15.0.
  * System metrics are monitored by a cluster-wide installation for the SUT.
  * Application metrics are monitored by sidecar containers.
  * Experiment is limited to DBMS ['DorisCluster'].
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
  * Maximum DBMS per experiment is 1.
  * Experiment is stopped and removed from the cluster at the first failed test (-ff).
  * Loading of a configuration is aborted when its SUT and loading pods stay idle (below 0.05 CPUs) for 15 minutes.
  * Distributed DBMS uses 3 worker nodes, 0 replicas and 0 shards per node.
  * SUT requests 16 CPU and 64Gi RAM. CPU limit is 16. RAM limit is 64Gi.

### Connections
* doriscluster-1-1-1-1-1 uses docker image apache/doris:fe-4.1.5
  * RAM:2164173156352
  * CPU:INTEL(R) XEON(R) PLATINUM 8570
  * Cores:224
  * host:6.8.0-147-generic
  * node:cl-worker36
  * disk:761868
  * cpu_list:0-223
  * requests_cpu:16
  * requests_memory:64Gi
  * limits_cpu:16
  * limits_memory:64Gi
  * fe 0
    * RAM:2164173156352
    * CPU:INTEL(R) XEON(R) PLATINUM 8570
    * Cores:224
    * host:6.8.0-147-generic
    * node:cl-worker36
    * disk:762075
    * datadisk:1
    * volume_size:9.8G
    * volume_used:988K
    * cpu_list:0-223
  * worker 0
    * RAM:2164173156352
    * CPU:INTEL(R) XEON(R) PLATINUM 8570
    * Cores:224
    * host:6.8.0-147-generic
    * node:cl-worker36
    * disk:762066
    * datadisk:1025
    * volume_size:49G
    * volume_used:1.1G
    * cpu_list:0-223
  * worker 1
    * RAM:1081742733312
    * CPU:AMD EPYC 7502 32-Core Processor
    * Cores:128
    * host:6.8.0-146-generic
    * node:cl-worker29
    * disk:673583
    * datadisk:1025
    * volume_size:49G
    * volume_used:1.1G
    * cpu_list:0-127
  * worker 2
    * RAM:1081853997056
    * CPU:Intel(R) Xeon(R) Gold 6438Y+
    * Cores:128
    * host:6.8.0-137-generic
    * node:cl-worker37
    * disk:484086
    * datadisk:1026
    * volume_size:49G
    * volume_used:1.1G
    * cpu_list:0-127
  * resources_total: 49.25 CPU, 202.5 GiB RAM requested in 5 pods
    * fe: 1 x, 1.0 CPU, 10.0 GiB RAM
    * worker: 3 x, 48.0 CPU, 192.0 GiB RAM
    * sut: 1 x, 0.25 CPU, 0.5 GiB RAM
  * load_durability: relaxed
  * eval_parameters
    * code:1798649690
    * BEXHOMA_WORKERS:3

### Ingestion
* DorisCluster-1: 39 of 39 units ok

### SUT Container Restarts
* bexhoma-sut-doriscluster-1-1798649690-7547bbf5bf-4smph: 0
* bx-fe-doc-nvme-tpcds-3-0: 0
* bx-w-doc-nvme-tpcds-3-0: 0
* bx-w-doc-nvme-tpcds-3-1: 0
* bx-w-doc-nvme-tpcds-3-2: 0

### Workflow

#### Actual

* DBMS DorisCluster-1 - Experiment 1 Client 1: tpcds (1 pods)

#### Planned

* DBMS DorisCluster-1 - Experiment 1 Client 1: tpcds (1 pods)

### Loading

#### Per Run

| DBMS             |   experiment_run |   SF |   time_load |   time_preload |   time_generate |   time_ingest |   time_postload |   loading_pods |   threads | tenant_id   | type_tenants   |   num_tenants | vol_tenants   |   Throughput [SF/h] | loading_inherited   |
|:-----------------|-----------------:|-----:|------------:|---------------:|----------------:|--------------:|----------------:|---------------:|----------:|:------------|:---------------|--------------:|:--------------|--------------------:|:--------------------|
| DorisCluster-1-1 |                1 |    3 |      107.00 |          15.00 |            1.00 |         80.00 |           11.00 |              8 |         0 |             | None           |             0 | False         |              100.93 | False               |

### Benchmarking

#### Phase Factors

| phase              | configuration   |
|:-------------------|:----------------|
| doriscluster-1-1-1 | DorisCluster-1  |

One row per phase, with only the setup that differs between phases; everything else is the same for all phases. Columns are named as in the connection parameters: `pods` is the number of benchmarker pods of the phase, `host_requests_*`/`host_limits_*` are the SUT's resources, `arg_*` its DBMS arguments.

#### Per Connection

| connection             | phase              | job                  |   experiment_run |   client |   benchmark_run |   child |   SF |   num_of_queries |   num_of_executions |   time [s] |   Geo Times [s] |   Power@Size [~Q/h] |   Throughput@Size |   tenant_id |
|:-----------------------|:-------------------|:---------------------|-----------------:|---------:|----------------:|--------:|-----:|-----------------:|--------------------:|-----------:|----------------:|--------------------:|------------------:|------------:|
| doriscluster-1-1-1-1-1 | doriscluster-1-1-1 | doriscluster-1-1-1-1 |                1 |        1 |               1 |       1 | 3.00 |               99 |                  99 |         91 |            0.52 |            21223.50 |          11749.45 |          -1 |

#### Per Phase

| DBMS               | phase              |   experiment_run |   client |   benchmark_run |   pod_count |   SF |   num_of_queries |   num_of_executions |   time [s] |   Geo Times [s] |   Power@Size [~Q/h] |   Throughput@Size |   tenant_id |
|:-------------------|:-------------------|-----------------:|---------:|----------------:|------------:|-----:|-----------------:|--------------------:|-----------:|----------------:|--------------------:|------------------:|------------:|
| doriscluster-1-1-1 | doriscluster-1-1-1 |                1 |        1 |               1 |           1 | 3.00 |               99 |                  99 |         91 |            0.52 |            21223.50 |          11749.45 |          -1 |

#### Query Completion per Phase

| phase              |   pods | TPC-DS Q1   | TPC-DS Q2   | TPC-DS Q3   | TPC-DS Q4   | TPC-DS Q5   | TPC-DS Q6   | TPC-DS Q7   | TPC-DS Q8   | TPC-DS Q9   | TPC-DS Q10   | TPC-DS Q11   | TPC-DS Q12   | TPC-DS Q13   | TPC-DS Q14a+b   | TPC-DS Q15   | TPC-DS Q16   | TPC-DS Q17   | TPC-DS Q18   | TPC-DS Q19   | TPC-DS Q20   | TPC-DS Q21   | TPC-DS Q22   | TPC-DS Q23a+b   | TPC-DS Q24a+b   | TPC-DS Q25   | TPC-DS Q26   | TPC-DS Q27   | TPC-DS Q28   | TPC-DS Q29   | TPC-DS Q30   | TPC-DS Q31   | TPC-DS Q32   | TPC-DS Q33   | TPC-DS Q34   | TPC-DS Q35   | TPC-DS Q36   | TPC-DS Q37   | TPC-DS Q38   | TPC-DS Q39a+b   | TPC-DS Q40   | TPC-DS Q41   | TPC-DS Q42   | TPC-DS Q43   | TPC-DS Q44   | TPC-DS Q45   | TPC-DS Q46   | TPC-DS Q47   | TPC-DS Q48   | TPC-DS Q49   | TPC-DS Q50   | TPC-DS Q51   | TPC-DS Q52   | TPC-DS Q53   | TPC-DS Q54   | TPC-DS Q55   | TPC-DS Q56   | TPC-DS Q57   | TPC-DS Q58   | TPC-DS Q59   | TPC-DS Q60   | TPC-DS Q61   | TPC-DS Q62   | TPC-DS Q63   | TPC-DS Q64   | TPC-DS Q65   | TPC-DS Q66   | TPC-DS Q67   | TPC-DS Q68   | TPC-DS Q69   | TPC-DS Q70   | TPC-DS Q71   | TPC-DS Q72   | TPC-DS Q73   | TPC-DS Q74   | TPC-DS Q75   | TPC-DS Q76   | TPC-DS Q77   | TPC-DS Q78   | TPC-DS Q79   | TPC-DS Q80   | TPC-DS Q81   | TPC-DS Q82   | TPC-DS Q83   | TPC-DS Q84   | TPC-DS Q85   | TPC-DS Q86   | TPC-DS Q87   | TPC-DS Q88   | TPC-DS Q89   | TPC-DS Q90   | TPC-DS Q91   | TPC-DS Q92   | TPC-DS Q93   | TPC-DS Q94   | TPC-DS Q95   | TPC-DS Q96   | TPC-DS Q97   | TPC-DS Q98   | TPC-DS Q99   | complete   |
|:-------------------|-------:|:------------|:------------|:------------|:------------|:------------|:------------|:------------|:------------|:------------|:-------------|:-------------|:-------------|:-------------|:----------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:----------------|:----------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:----------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-----------|
| doriscluster-1-1-1 |      1 | 1/1         | 1/1         | 1/1         | 1/1         | 1/1         | 1/1         | 1/1         | 1/1         | 1/1         | 1/1          | 1/1          | 1/1          | 1/1          | 1/1             | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1             | 1/1             | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1             | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | yes        |

Pods that completed each query, out of the pods the phase ran (`completed/pods`). Counted per phase, so a failure in one phase does not change another phase's row. `complete` = every pod completed every active query.

### Latency of Timer Execution [ms]
| Queries       |   doriscluster-1-1-1-1-1 |
|:--------------|-------------------------:|
| TPC-DS Q1     |                   589.51 |
| TPC-DS Q2     |                   461.15 |
| TPC-DS Q3     |                   297.90 |
| TPC-DS Q4     |                  4629.58 |
| TPC-DS Q5     |                  1693.69 |
| TPC-DS Q6     |                   450.66 |
| TPC-DS Q7     |                   381.86 |
| TPC-DS Q8     |                   814.88 |
| TPC-DS Q9     |                   302.22 |
| TPC-DS Q10    |                   607.59 |
| TPC-DS Q11    |                  3254.10 |
| TPC-DS Q12    |                   376.19 |
| TPC-DS Q13    |                   295.24 |
| TPC-DS Q14a+b |                  3828.87 |
| TPC-DS Q15    |                   168.04 |
| TPC-DS Q16    |                   168.74 |
| TPC-DS Q17    |                   532.33 |
| TPC-DS Q18    |                  1182.15 |
| TPC-DS Q19    |                   257.24 |
| TPC-DS Q20    |                   388.56 |
| TPC-DS Q21    |                   206.38 |
| TPC-DS Q22    |                   690.77 |
| TPC-DS Q23a+b |                  2360.70 |
| TPC-DS Q24a+b |                  1933.84 |
| TPC-DS Q25    |                   671.18 |
| TPC-DS Q26    |                   322.65 |
| TPC-DS Q27    |                   383.57 |
| TPC-DS Q28    |                   934.56 |
| TPC-DS Q29    |                   712.54 |
| TPC-DS Q30    |                   733.83 |
| TPC-DS Q31    |                  2087.14 |
| TPC-DS Q32    |                   113.60 |
| TPC-DS Q33    |                   622.68 |
| TPC-DS Q34    |                   122.80 |
| TPC-DS Q35    |                  1199.36 |
| TPC-DS Q36    |                   325.47 |
| TPC-DS Q37    |                   164.01 |
| TPC-DS Q38    |                  2153.59 |
| TPC-DS Q39a+b |                  1034.91 |
| TPC-DS Q40    |                   589.36 |
| TPC-DS Q41    |                   232.21 |
| TPC-DS Q42    |                   189.33 |
| TPC-DS Q43    |                   495.00 |
| TPC-DS Q44    |                   340.05 |
| TPC-DS Q45    |                   799.28 |
| TPC-DS Q46    |                   425.27 |
| TPC-DS Q47    |                  1829.72 |
| TPC-DS Q48    |                   337.47 |
| TPC-DS Q49    |                   181.01 |
| TPC-DS Q50    |                   427.08 |
| TPC-DS Q51    |                   316.18 |
| TPC-DS Q52    |                   184.20 |
| TPC-DS Q53    |                   355.72 |
| TPC-DS Q54    |                   510.88 |
| TPC-DS Q55    |                   178.76 |
| TPC-DS Q56    |                   545.40 |
| TPC-DS Q57    |                  1584.37 |
| TPC-DS Q58    |                   619.39 |
| TPC-DS Q59    |                   580.37 |
| TPC-DS Q60    |                   650.97 |
| TPC-DS Q61    |                   257.10 |
| TPC-DS Q62    |                   255.33 |
| TPC-DS Q63    |                   435.30 |
| TPC-DS Q64    |                  1949.45 |
| TPC-DS Q65    |                   301.01 |
| TPC-DS Q66    |                   901.86 |
| TPC-DS Q67    |                  1584.39 |
| TPC-DS Q68    |                   181.29 |
| TPC-DS Q69    |                   648.00 |
| TPC-DS Q70    |                   605.89 |
| TPC-DS Q71    |                   410.03 |
| TPC-DS Q72    |                  2544.06 |
| TPC-DS Q73    |                   114.07 |
| TPC-DS Q74    |                  3161.50 |
| TPC-DS Q75    |                  1489.21 |
| TPC-DS Q76    |                   357.65 |
| TPC-DS Q77    |                   969.72 |
| TPC-DS Q78    |                   354.94 |
| TPC-DS Q79    |                   426.97 |
| TPC-DS Q80    |                  1415.47 |
| TPC-DS Q81    |                   876.02 |
| TPC-DS Q82    |                   178.12 |
| TPC-DS Q83    |                   607.50 |
| TPC-DS Q84    |                   166.41 |
| TPC-DS Q85    |                   710.95 |
| TPC-DS Q86    |                   332.22 |
| TPC-DS Q87    |                  2337.95 |
| TPC-DS Q88    |                   385.45 |
| TPC-DS Q89    |                   257.60 |
| TPC-DS Q90    |                   166.47 |
| TPC-DS Q91    |                   426.57 |
| TPC-DS Q92    |                   111.33 |
| TPC-DS Q93    |                   393.55 |
| TPC-DS Q94    |                   339.28 |
| TPC-DS Q95    |                   686.50 |
| TPC-DS Q96    |                   155.65 |
| TPC-DS Q97    |                   150.64 |
| TPC-DS Q98    |                   396.82 |
| TPC-DS Q99    |                   290.62 |

### Errors (failed queries)

No errors

### Warnings (result mismatch)

No warnings

### Monitoring

### Loading phase: component fe

| DBMS                 |   CPU [CPUs] |   Max CPU |   Max RAM [Gb] |   Max RAM Cached [Gb] |
|:---------------------|-------------:|----------:|---------------:|----------------------:|
| doriscluster-1-1-1-1 |        94.20 |      1.26 |           3.12 |                  3.12 |

### Loading phase: component worker

| DBMS                 |   CPU [CPUs] |   Max CPU |   Max RAM [Gb] |   Max RAM Cached [Gb] |
|:---------------------|-------------:|----------:|---------------:|----------------------:|
| doriscluster-1-1-1-1 |       675.40 |      5.45 |           8.56 |                 12.06 |

### Benchmarking phase: component fe

| DBMS                 |   CPU [CPUs] |   Max CPU |   Max RAM [Gb] |   Max RAM Cached [Gb] |
|:---------------------|-------------:|----------:|---------------:|----------------------:|
| doriscluster-1-1-1-1 |        29.76 |      0.48 |           3.25 |                  3.26 |

### Benchmarking phase: component worker

| DBMS                 |   CPU [CPUs] |   Max CPU |   Max RAM [Gb] |   Max RAM Cached [Gb] |
|:---------------------|-------------:|----------:|---------------:|----------------------:|
| doriscluster-1-1-1-1 |      2293.75 |     29.86 |          11.85 |                 16.12 |

### Application Metrics

#### Loading phase: component worker

| DBMS                 |   Queries [queries/s] |   Failed Queries [count] |   Query Latency, 99th Percentile [ms] |   Rows Read [rows/s] |   Data Read [MiB/s] |
|:---------------------|----------------------:|-------------------------:|--------------------------------------:|---------------------:|--------------------:|
| doriscluster-1-1-1-1 |                  0.08 |                     0.00 |                                 12.00 |           2918693.31 |               10.62 |

#### Benchmarking phase: component worker

| DBMS                 |   Queries [queries/s] |   Failed Queries [count] |   Query Latency, 99th Percentile [ms] |   Rows Read [rows/s] |   Data Read [MiB/s] |
|:---------------------|----------------------:|-------------------------:|--------------------------------------:|---------------------:|--------------------:|
| doriscluster-1-1-1-1 |                  0.26 |                     0.00 |                               4616.00 |           7429932.27 |               74.54 |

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
* TEST passed: No reconnects of the benchmarker
* TEST passed: All active queries counted in the totals
* TEST skipped: EXPLAIN captured for every active query (-se/--store-explain not used)
* TEST passed: Workflow as planned
* TEST passed: Results of all benchmarker pods
* TEST passed: Benchmarker pods without errors

Test successful!
