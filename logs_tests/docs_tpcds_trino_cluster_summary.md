## Show Summary

### Workload
TPC-DS Queries SF=10
* Type: tpcds
* Duration: 949s 
* Code: 1798621660
* This includes the reading queries of TPC-DS.
* This experiment compares run time and resource consumption of TPC-DS queries in different DBMS.
  * TPC-DS (SF=10) data is loaded and benchmark is executed.
  * Query ordering is Q1 - Q99.
  * All instances use the same query parameters.
  * Timeout per query is 1800.
  * Data transfer volume per query is also measured.
  * Load durability is relaxed (-xld; restored after the load).
  * Experiment uses bexhoma version 0.15.0.
  * System metrics are monitored by a cluster-wide installation for the SUT.
  * Application metrics are monitored by sidecar containers.
  * Experiment is limited to DBMS ['Trino'].
  * Import is handled by 1 processes (pods).
  * Loading is fixed to cl-worker38.
  * Benchmarking is fixed to cl-worker38.
  * SUT is fixed to cl-worker36.
  * Workers are fixed to cl-worker36, cl-worker37, cl-worker29.
  * Loading is tested with [1] threads, split into [1] pods.
  * Benchmarking is tested with [1] threads, split into [1] pods.
  * Benchmarking is run as [1] times the number of benchmarking pods.
  * Experiment is run once.
  * Maximum DBMS per experiment is 1.
  * Experiment is stopped and removed from the cluster at the first failed test (-ff).
  * Loading of a configuration is aborted when its SUT and loading pods stay idle (below 0.05 CPUs) for 15 minutes.
  * Distributed DBMS uses 3 worker nodes, 0 replicas and 0 shards per node.
  * SUT requests 16 CPU and 64Gi RAM. CPU limit is 16. RAM limit is 64Gi.
  * Object store is ceph.

### Connections
* trino-1-1-1-1-1 uses docker image trinodb/trino:484
  * RAM:2164173156352
  * CPU:INTEL(R) XEON(R) PLATINUM 8570
  * Cores:224
  * host:6.8.0-147-generic
  * node:cl-worker36
  * disk:752357
  * datadisk:878
  * cpu_list:0-223
  * requests_cpu:16
  * requests_memory:64Gi
  * limits_cpu:16
  * limits_memory:64Gi
  * worker 0
    * RAM:1081853997056
    * CPU:Intel(R) Xeon(R) Gold 6438Y+
    * Cores:128
    * host:6.8.0-137-generic
    * node:cl-worker37
    * disk:472124
    * datadisk:878
    * cpu_list:0-127
  * worker 1
    * RAM:2164173156352
    * CPU:INTEL(R) XEON(R) PLATINUM 8570
    * Cores:224
    * host:6.8.0-147-generic
    * node:cl-worker36
    * disk:750835
    * datadisk:879
    * cpu_list:0-223
  * worker 2
    * RAM:1081742733312
    * CPU:AMD EPYC 7502 32-Core Processor
    * Cores:128
    * host:6.8.0-146-generic
    * node:cl-worker29
    * disk:664356
    * datadisk:878
    * cpu_list:0-127
  * resources_total: 64.0 CPU, 256.0 GiB RAM requested in 4 pods
    * worker: 3 x, 48.0 CPU, 192.0 GiB RAM
    * sut: 1 x, 16.0 CPU, 64.0 GiB RAM
  * load_durability: relaxed
  * eval_parameters
    * code:1798621660
    * BEXHOMA_WORKERS:3

### Object Storage
* Trino-1-1
  * store: ceph
  * source: claim
  * endpoint: rook-ceph-rgw-object-store.rook-ceph.svc:80
  * region: us-east-1
  * path_style: True
  * bucket: bexhoma-8fd916f5-e48b-47de-9a09-f2a8122c47e1
  * prefix: data
  * pair: 5670319b698f4dca
  * reused: False
  * after loading: 259 objects, 2906550928 bytes

### Ingestion
* Trino-1: 25 of 25 units ok

### SUT Container Restarts
* bexhoma-sut-trino-1-1798621660-b779dd789-t6x79: 0
* bx-w-tr-nvme-ceph-tpcds-10-0: 0
* bx-w-tr-nvme-ceph-tpcds-10-1: 0
* bx-w-tr-nvme-ceph-tpcds-10-2: 0

### Workflow

#### Actual

* DBMS Trino-1 - Experiment 1 Client 1: tpcds (1 pods)

#### Planned

* DBMS Trino-1 - Experiment 1 Client 1: tpcds (1 pods)

### Loading

#### Per Run

| DBMS      |   experiment_run |   SF |   time_load |   time_preload |   time_generate |   time_ingest |   time_postload |   loading_pods |   threads | tenant_id   | type_tenants   |   num_tenants | vol_tenants   |   Throughput [SF/h] | loading_inherited   |
|:----------|-----------------:|-----:|------------:|---------------:|----------------:|--------------:|----------------:|---------------:|----------:|:------------|:---------------|--------------:|:--------------|--------------------:|:--------------------|
| Trino-1-1 |                1 |   10 |      285.00 |          28.00 |            0.00 |        241.00 |           16.00 |              1 |         0 |             | None           |             0 | False         |              126.32 | False               |

### Benchmarking

#### Phase Factors

| phase       | configuration   |
|:------------|:----------------|
| trino-1-1-1 | Trino-1         |

One row per phase, with only the setup that differs between phases; everything else is the same for all phases. Columns are named as in the connection parameters: `pods` is the number of benchmarker pods of the phase, `host_requests_*`/`host_limits_*` are the SUT's resources, `arg_*` its DBMS arguments.

#### Per Connection

| connection      | phase       | job           |   experiment_run |   client |   benchmark_run |   child |    SF |   num_of_queries |   num_of_executions |   time [s] |   Geo Times [s] |   Power@Size [~Q/h] |   Throughput@Size |   tenant_id |
|:----------------|:------------|:--------------|-----------------:|---------:|----------------:|--------:|------:|-----------------:|--------------------:|-----------:|----------------:|--------------------:|------------------:|------------:|
| trino-1-1-1-1-1 | trino-1-1-1 | trino-1-1-1-1 |                1 |        1 |               1 |       1 | 10.00 |               99 |                  99 |        246 |            1.97 |           246941.98 |          14487.80 |          -1 |

#### Per Phase

| DBMS        | phase       |   experiment_run |   client |   benchmark_run |   pod_count |    SF |   num_of_queries |   num_of_executions |   time [s] |   Geo Times [s] |   Power@Size [~Q/h] |   Throughput@Size |   tenant_id |
|:------------|:------------|-----------------:|---------:|----------------:|------------:|------:|-----------------:|--------------------:|-----------:|----------------:|--------------------:|------------------:|------------:|
| trino-1-1-1 | trino-1-1-1 |                1 |        1 |               1 |           1 | 10.00 |               99 |                  99 |        246 |            1.97 |           246941.98 |          14487.80 |          -1 |

#### Query Completion per Phase

| phase       |   pods | TPC-DS Q1   | TPC-DS Q2   | TPC-DS Q3   | TPC-DS Q4   | TPC-DS Q5   | TPC-DS Q6   | TPC-DS Q7   | TPC-DS Q8   | TPC-DS Q9   | TPC-DS Q10   | TPC-DS Q11   | TPC-DS Q12   | TPC-DS Q13   | TPC-DS Q14a+b   | TPC-DS Q15   | TPC-DS Q16   | TPC-DS Q17   | TPC-DS Q18   | TPC-DS Q19   | TPC-DS Q20   | TPC-DS Q21   | TPC-DS Q22   | TPC-DS Q23a+b   | TPC-DS Q24a+b   | TPC-DS Q25   | TPC-DS Q26   | TPC-DS Q27   | TPC-DS Q28   | TPC-DS Q29   | TPC-DS Q30   | TPC-DS Q31   | TPC-DS Q32   | TPC-DS Q33   | TPC-DS Q34   | TPC-DS Q35   | TPC-DS Q36   | TPC-DS Q37   | TPC-DS Q38   | TPC-DS Q39a+b   | TPC-DS Q40   | TPC-DS Q41   | TPC-DS Q42   | TPC-DS Q43   | TPC-DS Q44   | TPC-DS Q45   | TPC-DS Q46   | TPC-DS Q47   | TPC-DS Q48   | TPC-DS Q49   | TPC-DS Q50   | TPC-DS Q51   | TPC-DS Q52   | TPC-DS Q53   | TPC-DS Q54   | TPC-DS Q55   | TPC-DS Q56   | TPC-DS Q57   | TPC-DS Q58   | TPC-DS Q59   | TPC-DS Q60   | TPC-DS Q61   | TPC-DS Q62   | TPC-DS Q63   | TPC-DS Q64   | TPC-DS Q65   | TPC-DS Q66   | TPC-DS Q67   | TPC-DS Q68   | TPC-DS Q69   | TPC-DS Q70   | TPC-DS Q71   | TPC-DS Q72   | TPC-DS Q73   | TPC-DS Q74   | TPC-DS Q75   | TPC-DS Q76   | TPC-DS Q77   | TPC-DS Q78   | TPC-DS Q79   | TPC-DS Q80   | TPC-DS Q81   | TPC-DS Q82   | TPC-DS Q83   | TPC-DS Q84   | TPC-DS Q85   | TPC-DS Q86   | TPC-DS Q87   | TPC-DS Q88   | TPC-DS Q89   | TPC-DS Q90   | TPC-DS Q91   | TPC-DS Q92   | TPC-DS Q93   | TPC-DS Q94   | TPC-DS Q95   | TPC-DS Q96   | TPC-DS Q97   | TPC-DS Q98   | TPC-DS Q99   | complete   |
|:------------|-------:|:------------|:------------|:------------|:------------|:------------|:------------|:------------|:------------|:------------|:-------------|:-------------|:-------------|:-------------|:----------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:----------------|:----------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:----------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-----------|
| trino-1-1-1 |      1 | 1/1         | 1/1         | 1/1         | 1/1         | 1/1         | 1/1         | 1/1         | 1/1         | 1/1         | 1/1          | 1/1          | 1/1          | 1/1          | 1/1             | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1             | 1/1             | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1             | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | yes        |

Pods that completed each query, out of the pods the phase ran (`completed/pods`). Counted per phase, so a failure in one phase does not change another phase's row. `complete` = every pod completed every active query.

### Latency of Timer Execution [ms]
| Queries       |   trino-1-1-1-1-1 |
|:--------------|------------------:|
| TPC-DS Q1     |            516.39 |
| TPC-DS Q2     |            244.56 |
| TPC-DS Q3     |             94.45 |
| TPC-DS Q4     |            397.48 |
| TPC-DS Q5     |            492.68 |
| TPC-DS Q6     |            195.31 |
| TPC-DS Q7     |            123.56 |
| TPC-DS Q8     |            177.72 |
| TPC-DS Q9     |            186.54 |
| TPC-DS Q10    |            185.37 |
| TPC-DS Q11    |            179.64 |
| TPC-DS Q12    |             84.50 |
| TPC-DS Q13    |            137.72 |
| TPC-DS Q14a+b |            910.49 |
| TPC-DS Q15    |            127.59 |
| TPC-DS Q16    |            125.98 |
| TPC-DS Q17    |            134.34 |
| TPC-DS Q18    |            123.99 |
| TPC-DS Q19    |             90.23 |
| TPC-DS Q20    |             71.51 |
| TPC-DS Q21    |            163.25 |
| TPC-DS Q22    |             69.91 |
| TPC-DS Q23a+b |            459.08 |
| TPC-DS Q24a+b |            308.26 |
| TPC-DS Q25    |            174.43 |
| TPC-DS Q26    |            112.52 |
| TPC-DS Q27    |            102.89 |
| TPC-DS Q28    |            123.61 |
| TPC-DS Q29    |            138.15 |
| TPC-DS Q30    |            122.16 |
| TPC-DS Q31    |            195.68 |
| TPC-DS Q32    |             90.90 |
| TPC-DS Q33    |            154.51 |
| TPC-DS Q34    |            217.63 |
| TPC-DS Q35    |            121.18 |
| TPC-DS Q36    |             95.90 |
| TPC-DS Q37    |             85.60 |
| TPC-DS Q38    |             99.06 |
| TPC-DS Q39a+b |            219.99 |
| TPC-DS Q40    |             90.69 |
| TPC-DS Q41    |            158.47 |
| TPC-DS Q42    |             53.44 |
| TPC-DS Q43    |             65.27 |
| TPC-DS Q44    |            107.79 |
| TPC-DS Q45    |            103.08 |
| TPC-DS Q46    |            204.70 |
| TPC-DS Q47    |            199.63 |
| TPC-DS Q48    |             91.58 |
| TPC-DS Q49    |            310.14 |
| TPC-DS Q50    |            101.74 |
| TPC-DS Q51    |            214.74 |
| TPC-DS Q52    |            155.59 |
| TPC-DS Q53    |             97.33 |
| TPC-DS Q54    |            186.45 |
| TPC-DS Q55    |             65.74 |
| TPC-DS Q56    |            250.19 |
| TPC-DS Q57    |            183.58 |
| TPC-DS Q58    |            209.93 |
| TPC-DS Q59    |            137.22 |
| TPC-DS Q60    |            216.50 |
| TPC-DS Q61    |            180.31 |
| TPC-DS Q62    |             91.86 |
| TPC-DS Q63    |            100.92 |
| TPC-DS Q64    |            719.57 |
| TPC-DS Q65    |            139.27 |
| TPC-DS Q66    |            213.32 |
| TPC-DS Q67    |            120.69 |
| TPC-DS Q68    |            115.87 |
| TPC-DS Q69    |            306.31 |
| TPC-DS Q70    |            132.61 |
| TPC-DS Q71    |            113.23 |
| TPC-DS Q72    |            263.92 |
| TPC-DS Q73    |             95.76 |
| TPC-DS Q74    |            174.54 |
| TPC-DS Q75    |            236.17 |
| TPC-DS Q76    |            102.62 |
| TPC-DS Q77    |            292.68 |
| TPC-DS Q78    |            164.15 |
| TPC-DS Q79    |            112.17 |
| TPC-DS Q80    |            262.67 |
| TPC-DS Q81    |            122.88 |
| TPC-DS Q82    |             89.67 |
| TPC-DS Q83    |            195.98 |
| TPC-DS Q84    |             91.77 |
| TPC-DS Q85    |            156.66 |
| TPC-DS Q86    |             84.30 |
| TPC-DS Q87    |            113.00 |
| TPC-DS Q88    |            332.76 |
| TPC-DS Q89    |            130.89 |
| TPC-DS Q90    |             85.17 |
| TPC-DS Q91    |            263.82 |
| TPC-DS Q92    |             75.32 |
| TPC-DS Q93    |             67.27 |
| TPC-DS Q94    |            119.33 |
| TPC-DS Q95    |            137.98 |
| TPC-DS Q96    |             62.44 |
| TPC-DS Q97    |             70.24 |
| TPC-DS Q98    |             67.71 |
| TPC-DS Q99    |             85.61 |

### Errors (failed queries)

No errors

### Warnings (result mismatch)

No warnings

### Monitoring

### Loading phase: SUT deployment

| DBMS          |   CPU [CPUs] |   Max CPU |   Max RAM [Gb] |   Max RAM Cached [Gb] |
|:--------------|-------------:|----------:|---------------:|----------------------:|
| trino-1-1-1-1 |        64.34 |      0.57 |           1.62 |                  1.62 |

### Loading phase: component worker

| DBMS          |   CPU [CPUs] |   Max CPU |   Max RAM [Gb] |   Max RAM Cached [Gb] |
|:--------------|-------------:|----------:|---------------:|----------------------:|
| trino-1-1-1-1 |      1741.15 |     13.39 |          65.52 |                 65.54 |

### Benchmarking phase: SUT deployment

| DBMS          |   CPU [CPUs] |   Max CPU |   Max RAM [Gb] |   Max RAM Cached [Gb] |
|:--------------|-------------:|----------:|---------------:|----------------------:|
| trino-1-1-1-1 |        98.95 |      0.63 |          17.84 |                 17.85 |

### Benchmarking phase: component worker

| DBMS          |   CPU [CPUs] |   Max CPU |   Max RAM [Gb] |   Max RAM Cached [Gb] |
|:--------------|-------------:|----------:|---------------:|----------------------:|
| trino-1-1-1-1 |      3491.73 |     20.73 |          65.77 |                 65.79 |

### Object Storage I/O: Loading phase: SUT deployment

| DBMS          |   Network Rx [MiB] |   Network Tx [MiB] |   Filesystem Read [MiB] |   Filesystem Write [MiB] |
|:--------------|-------------------:|-------------------:|------------------------:|-------------------------:|
| trino-1-1-1-1 |              54.43 |              13.75 |                    0.00 |                     1.06 |

### Object Storage I/O: Loading phase: component worker

| DBMS          |   Network Rx [MiB] |   Network Tx [MiB] |   Filesystem Read [MiB] |   Filesystem Write [MiB] |
|:--------------|-------------------:|-------------------:|------------------------:|-------------------------:|
| trino-1-1-1-1 |            7589.73 |           10414.87 |                    0.00 |                     6.76 |

### Object Storage I/O: Benchmarking phase: SUT deployment

| DBMS          |   Network Rx [MiB] |   Network Tx [MiB] |   Filesystem Read [MiB] |   Filesystem Write [MiB] |
|:--------------|-------------------:|-------------------:|------------------------:|-------------------------:|
| trino-1-1-1-1 |             745.83 |             707.87 |                    0.00 |                     0.48 |

### Object Storage I/O: Benchmarking phase: component worker

| DBMS          |   Network Rx [MiB] |   Network Tx [MiB] |   Filesystem Read [MiB] |   Filesystem Write [MiB] |
|:--------------|-------------------:|-------------------:|------------------------:|-------------------------:|
| trino-1-1-1-1 |           32341.96 |            7391.95 |                    0.00 |                    14.73 |

### Application Metrics

#### Loading phase: SUT deployment

| DBMS          |   Queries [queries/s] |   Running Queries [count] |   Queued Queries [count] |   Failed Queries [count] |   Queries Killed for Memory [count] |
|:--------------|----------------------:|--------------------------:|-------------------------:|-------------------------:|------------------------------------:|
| trino-1-1-1-1 |                  0.36 |                      1.00 |                     0.00 |                     0.00 |                                0.00 |

#### Benchmarking phase: SUT deployment

| DBMS          |   Queries [queries/s] |   Running Queries [count] |   Queued Queries [count] |   Failed Queries [count] |   Queries Killed for Memory [count] |
|:--------------|----------------------:|--------------------------:|-------------------------:|-------------------------:|------------------------------------:|
| trino-1-1-1-1 |                  0.71 |                      1.00 |                     0.00 |                     4.00 |                                0.00 |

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
* TEST passed: All expected metrics present (158 metric files)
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
