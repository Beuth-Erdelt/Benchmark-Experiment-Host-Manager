## Show Summary

### Workload
TPC-DS Queries SF=3
* Type: tpcds
* Duration: 806s 
* Code: 1798621537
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
  * Experiment is limited to DBMS ['Trino'].
  * Import is handled by 1 processes (pods).
  * Loading is fixed to cl-worker38.
  * Benchmarking is fixed to cl-worker38.
  * SUT is fixed to cl-worker36.
  * Loading is tested with [1] threads, split into [1] pods.
  * Benchmarking is tested with [1] threads, split into [1] pods.
  * Benchmarking is run as [1] times the number of benchmarking pods.
  * Experiment is run once.
  * Maximum DBMS per experiment is 1.
  * Experiment is stopped and removed from the cluster at the first failed test (-ff).
  * Loading of a configuration is aborted when its SUT and loading pods stay idle (below 0.05 CPUs) for 15 minutes.
  * SUT requests 16 CPU and 64Gi RAM. CPU limit is 16. RAM limit is 64Gi.
  * Object store is ceph.

### Connections
* trino-1-1-1-1-1 uses docker image trinodb/trino:484
  * RAM:2164173156352
  * CPU:INTEL(R) XEON(R) PLATINUM 8570
  * Cores:224
  * host:6.8.0-147-generic
  * node:cl-worker36
  * disk:752278
  * datadisk:880
  * cpu_list:0-223
  * requests_cpu:16
  * requests_memory:64Gi
  * limits_cpu:16
  * limits_memory:64Gi
  * resources_total: 16.0 CPU, 64.0 GiB RAM requested in 1 pods
    * sut: 1 x, 16.0 CPU, 64.0 GiB RAM
  * load_durability: relaxed
  * eval_parameters
    * code:1798621537

### Object Storage
* Trino-1-1
  * store: ceph
  * source: claim
  * endpoint: rook-ceph-rgw-object-store.rook-ceph.svc:80
  * region: us-east-1
  * path_style: True
  * bucket: bexhoma-db1bc65c-231b-4e2e-b270-5c47e4ef977f
  * prefix: data
  * pair: b56949659a8d418e
  * reused: False
  * after loading: 179 objects, 802571324 bytes

### Ingestion
* Trino-1: 25 of 25 units ok

### SUT Container Restarts
* bexhoma-sut-trino-1-1798621537-7d484ff97b-c2d4r: 0

### Workflow

#### Actual

* DBMS Trino-1 - Experiment 1 Client 1: tpcds (1 pods)

#### Planned

* DBMS Trino-1 - Experiment 1 Client 1: tpcds (1 pods)

### Loading

#### Per Run

| DBMS      |   experiment_run |   SF |   time_load |   time_preload |   time_generate |   time_ingest |   time_postload |   loading_pods |   threads | tenant_id   | type_tenants   |   num_tenants | vol_tenants   |   Throughput [SF/h] | loading_inherited   |
|:----------|-----------------:|-----:|------------:|---------------:|----------------:|--------------:|----------------:|---------------:|----------:|:------------|:---------------|--------------:|:--------------|--------------------:|:--------------------|
| Trino-1-1 |                1 |    3 |      275.00 |          23.00 |            0.00 |        238.00 |           14.00 |              1 |         0 |             | None           |             0 | False         |               39.27 | False               |

### Benchmarking

#### Phase Factors

| phase       | configuration   |
|:------------|:----------------|
| trino-1-1-1 | Trino-1         |

One row per phase, with only the setup that differs between phases; everything else is the same for all phases. Columns are named as in the connection parameters: `pods` is the number of benchmarker pods of the phase, `host_requests_*`/`host_limits_*` are the SUT's resources, `arg_*` its DBMS arguments.

#### Per Connection

| connection      | phase       | job           |   experiment_run |   client |   benchmark_run |   child |   SF |   num_of_queries |   num_of_executions |   time [s] |   Geo Times [s] |   Power@Size [~Q/h] |   Throughput@Size |   tenant_id |
|:----------------|:------------|:--------------|-----------------:|---------:|----------------:|--------:|-----:|-----------------:|--------------------:|-----------:|----------------:|--------------------:|------------------:|------------:|
| trino-1-1-1-1-1 | trino-1-1-1 | trino-1-1-1-1 |                1 |        1 |               1 |       1 | 3.00 |               99 |                  99 |        127 |            0.91 |            81731.58 |           8418.90 |          -1 |

#### Per Phase

| DBMS        | phase       |   experiment_run |   client |   benchmark_run |   pod_count |   SF |   num_of_queries |   num_of_executions |   time [s] |   Geo Times [s] |   Power@Size [~Q/h] |   Throughput@Size |   tenant_id |
|:------------|:------------|-----------------:|---------:|----------------:|------------:|-----:|-----------------:|--------------------:|-----------:|----------------:|--------------------:|------------------:|------------:|
| trino-1-1-1 | trino-1-1-1 |                1 |        1 |               1 |           1 | 3.00 |               99 |                  99 |        127 |            0.91 |            81731.58 |           8418.90 |          -1 |

#### Query Completion per Phase

| phase       |   pods | TPC-DS Q1   | TPC-DS Q2   | TPC-DS Q3   | TPC-DS Q4   | TPC-DS Q5   | TPC-DS Q6   | TPC-DS Q7   | TPC-DS Q8   | TPC-DS Q9   | TPC-DS Q10   | TPC-DS Q11   | TPC-DS Q12   | TPC-DS Q13   | TPC-DS Q14a+b   | TPC-DS Q15   | TPC-DS Q16   | TPC-DS Q17   | TPC-DS Q18   | TPC-DS Q19   | TPC-DS Q20   | TPC-DS Q21   | TPC-DS Q22   | TPC-DS Q23a+b   | TPC-DS Q24a+b   | TPC-DS Q25   | TPC-DS Q26   | TPC-DS Q27   | TPC-DS Q28   | TPC-DS Q29   | TPC-DS Q30   | TPC-DS Q31   | TPC-DS Q32   | TPC-DS Q33   | TPC-DS Q34   | TPC-DS Q35   | TPC-DS Q36   | TPC-DS Q37   | TPC-DS Q38   | TPC-DS Q39a+b   | TPC-DS Q40   | TPC-DS Q41   | TPC-DS Q42   | TPC-DS Q43   | TPC-DS Q44   | TPC-DS Q45   | TPC-DS Q46   | TPC-DS Q47   | TPC-DS Q48   | TPC-DS Q49   | TPC-DS Q50   | TPC-DS Q51   | TPC-DS Q52   | TPC-DS Q53   | TPC-DS Q54   | TPC-DS Q55   | TPC-DS Q56   | TPC-DS Q57   | TPC-DS Q58   | TPC-DS Q59   | TPC-DS Q60   | TPC-DS Q61   | TPC-DS Q62   | TPC-DS Q63   | TPC-DS Q64   | TPC-DS Q65   | TPC-DS Q66   | TPC-DS Q67   | TPC-DS Q68   | TPC-DS Q69   | TPC-DS Q70   | TPC-DS Q71   | TPC-DS Q72   | TPC-DS Q73   | TPC-DS Q74   | TPC-DS Q75   | TPC-DS Q76   | TPC-DS Q77   | TPC-DS Q78   | TPC-DS Q79   | TPC-DS Q80   | TPC-DS Q81   | TPC-DS Q82   | TPC-DS Q83   | TPC-DS Q84   | TPC-DS Q85   | TPC-DS Q86   | TPC-DS Q87   | TPC-DS Q88   | TPC-DS Q89   | TPC-DS Q90   | TPC-DS Q91   | TPC-DS Q92   | TPC-DS Q93   | TPC-DS Q94   | TPC-DS Q95   | TPC-DS Q96   | TPC-DS Q97   | TPC-DS Q98   | TPC-DS Q99   | complete   |
|:------------|-------:|:------------|:------------|:------------|:------------|:------------|:------------|:------------|:------------|:------------|:-------------|:-------------|:-------------|:-------------|:----------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:----------------|:----------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:----------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-----------|
| trino-1-1-1 |      1 | 1/1         | 1/1         | 1/1         | 1/1         | 1/1         | 1/1         | 1/1         | 1/1         | 1/1         | 1/1          | 1/1          | 1/1          | 1/1          | 1/1             | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1             | 1/1             | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1             | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | yes        |

Pods that completed each query, out of the pods the phase ran (`completed/pods`). Counted per phase, so a failure in one phase does not change another phase's row. `complete` = every pod completed every active query.

### Latency of Timer Execution [ms]
| Queries       |   trino-1-1-1-1-1 |
|:--------------|------------------:|
| TPC-DS Q1     |            605.76 |
| TPC-DS Q2     |            182.57 |
| TPC-DS Q3     |             81.36 |
| TPC-DS Q4     |            482.60 |
| TPC-DS Q5     |            273.79 |
| TPC-DS Q6     |            133.73 |
| TPC-DS Q7     |            103.64 |
| TPC-DS Q8     |            169.91 |
| TPC-DS Q9     |            251.89 |
| TPC-DS Q10    |            182.02 |
| TPC-DS Q11    |            164.54 |
| TPC-DS Q12    |            102.86 |
| TPC-DS Q13    |            115.34 |
| TPC-DS Q14a+b |           1077.42 |
| TPC-DS Q15    |             91.68 |
| TPC-DS Q16    |            168.90 |
| TPC-DS Q17    |            159.99 |
| TPC-DS Q18    |            143.47 |
| TPC-DS Q19    |            259.22 |
| TPC-DS Q20    |             78.63 |
| TPC-DS Q21    |             98.73 |
| TPC-DS Q22    |             78.64 |
| TPC-DS Q23a+b |            601.22 |
| TPC-DS Q24a+b |            483.97 |
| TPC-DS Q25    |            131.54 |
| TPC-DS Q26    |             93.49 |
| TPC-DS Q27    |            100.05 |
| TPC-DS Q28    |            117.48 |
| TPC-DS Q29    |            151.38 |
| TPC-DS Q30    |            103.70 |
| TPC-DS Q31    |            443.78 |
| TPC-DS Q32    |             82.96 |
| TPC-DS Q33    |            140.12 |
| TPC-DS Q34    |             93.12 |
| TPC-DS Q35    |            122.83 |
| TPC-DS Q36    |             82.43 |
| TPC-DS Q37    |             71.38 |
| TPC-DS Q38    |            197.71 |
| TPC-DS Q39a+b |            220.25 |
| TPC-DS Q40    |             80.88 |
| TPC-DS Q41    |            109.99 |
| TPC-DS Q42    |             51.09 |
| TPC-DS Q43    |             63.07 |
| TPC-DS Q44    |             93.42 |
| TPC-DS Q45    |             94.73 |
| TPC-DS Q46    |            108.85 |
| TPC-DS Q47    |            146.47 |
| TPC-DS Q48    |             97.07 |
| TPC-DS Q49    |            197.05 |
| TPC-DS Q50    |             94.65 |
| TPC-DS Q51    |            100.92 |
| TPC-DS Q52    |             63.35 |
| TPC-DS Q53    |             93.00 |
| TPC-DS Q54    |            178.35 |
| TPC-DS Q55    |             65.70 |
| TPC-DS Q56    |            331.54 |
| TPC-DS Q57    |            204.48 |
| TPC-DS Q58    |            211.40 |
| TPC-DS Q59    |            204.70 |
| TPC-DS Q60    |            138.81 |
| TPC-DS Q61    |            124.26 |
| TPC-DS Q62    |             85.32 |
| TPC-DS Q63    |             78.71 |
| TPC-DS Q64    |            570.36 |
| TPC-DS Q65    |             79.19 |
| TPC-DS Q66    |            163.56 |
| TPC-DS Q67    |             74.91 |
| TPC-DS Q68    |             92.03 |
| TPC-DS Q69    |            148.76 |
| TPC-DS Q70    |            111.31 |
| TPC-DS Q71    |             91.92 |
| TPC-DS Q72    |            160.11 |
| TPC-DS Q73    |             87.63 |
| TPC-DS Q74    |            137.97 |
| TPC-DS Q75    |            250.06 |
| TPC-DS Q76    |            182.60 |
| TPC-DS Q77    |            135.59 |
| TPC-DS Q78    |            166.82 |
| TPC-DS Q79    |             94.82 |
| TPC-DS Q80    |            203.23 |
| TPC-DS Q81    |            100.58 |
| TPC-DS Q82    |            116.94 |
| TPC-DS Q83    |            129.28 |
| TPC-DS Q84    |             70.93 |
| TPC-DS Q85    |            120.05 |
| TPC-DS Q86    |             56.18 |
| TPC-DS Q87    |            107.68 |
| TPC-DS Q88    |            241.94 |
| TPC-DS Q89    |             91.53 |
| TPC-DS Q90    |             98.10 |
| TPC-DS Q91    |            185.54 |
| TPC-DS Q92    |             86.14 |
| TPC-DS Q93    |             71.39 |
| TPC-DS Q94    |            122.21 |
| TPC-DS Q95    |            145.89 |
| TPC-DS Q96    |             75.78 |
| TPC-DS Q97    |             68.38 |
| TPC-DS Q98    |             69.75 |
| TPC-DS Q99    |             97.80 |

### Errors (failed queries)

No errors

### Warnings (result mismatch)

No warnings

### Monitoring

### Loading phase: SUT deployment

| DBMS          |   CPU [CPUs] |   Max CPU |   Max RAM [Gb] |   Max RAM Cached [Gb] |
|:--------------|-------------:|----------:|---------------:|----------------------:|
| trino-1-1-1-1 |       406.31 |      2.79 |          18.61 |                 18.61 |

### Benchmarking phase: SUT deployment

| DBMS          |   CPU [CPUs] |   Max CPU |   Max RAM [Gb] |   Max RAM Cached [Gb] |
|:--------------|-------------:|----------:|---------------:|----------------------:|
| trino-1-1-1-1 |       574.44 |      7.34 |          21.57 |                 21.57 |

### Object Storage I/O: Loading phase: SUT deployment

| DBMS          |   Network Rx [MiB] |   Network Tx [MiB] |   Filesystem Read [MiB] |   Filesystem Write [MiB] |
|:--------------|-------------------:|-------------------:|------------------------:|-------------------------:|
| trino-1-1-1-1 |               1.98 |             770.10 |                    0.00 |                     3.23 |

### Object Storage I/O: Benchmarking phase: SUT deployment

| DBMS          |   Network Rx [MiB] |   Network Tx [MiB] |   Filesystem Read [MiB] |   Filesystem Write [MiB] |
|:--------------|-------------------:|-------------------:|------------------------:|-------------------------:|
| trino-1-1-1-1 |            4275.37 |               6.61 |                    0.00 |                     1.95 |

### Application Metrics

#### Loading phase: SUT deployment

| DBMS          |   Queries [queries/s] |   Running Queries [count] |   Queued Queries [count] |   Failed Queries [count] |   Queries Killed for Memory [count] |
|:--------------|----------------------:|--------------------------:|-------------------------:|-------------------------:|------------------------------------:|
| trino-1-1-1-1 |                  0.38 |                      1.00 |                     0.00 |                     0.00 |                                0.00 |

#### Benchmarking phase: SUT deployment

| DBMS          |   Queries [queries/s] |   Running Queries [count] |   Queued Queries [count] |   Failed Queries [count] |   Queries Killed for Memory [count] |
|:--------------|----------------------:|--------------------------:|-------------------------:|-------------------------:|------------------------------------:|
| trino-1-1-1-1 |                  0.70 |                      1.00 |                     0.00 |                     4.00 |                                0.00 |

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
* TEST passed: Benchmarking phase: SUT deployment contains no 0 or NaN in CPU [CPUs]
* TEST passed: Monitoring returned data
* TEST passed: All expected metrics present (88 metric files)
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
