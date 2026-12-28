## Show Summary

### Workload
TPC-DS Queries SF=3
* Type: tpcds
* Duration: 520s 
* Code: 1798473995
* This includes the reading queries of TPC-DS.
* This experiment compares run time and resource consumption of TPC-DS queries in different DBMS.
  * TPC-DS (SF=3) data is loaded and benchmark is executed.
  * Query ordering is Q1 - Q99.
  * All instances use the same query parameters.
  * Timeout per query is 1800.
  * Data transfer volume per query is also measured.
  * Load durability is relaxed (-xld; restored after the load).
  * Experiment uses bexhoma version 0.14.4.
  * System metrics are monitored by a cluster-wide installation for the SUT.
  * Application metrics are monitored by sidecar containers.
  * Experiment is limited to DBMS ['Doris'].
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
  * Experiment is stopped and removed from the cluster at the first failed test (-ff).
  * Loading of a configuration is aborted when its SUT and loading pods stay idle (below 0.05 CPUs) for 15 minutes.
  * SUT requests 16 CPU and 64Gi RAM. CPU limit is 16. RAM limit is 64Gi.

### Connections
* doris-1-1-1-1-1 uses docker image apache/doris:all-in-one-4.1.5
  * RAM:2164173156352
  * CPU:INTEL(R) XEON(R) PLATINUM 8570
  * Cores:224
  * host:6.8.0-147-generic
  * node:cl-worker36
  * disk:686105
  * datadisk:1025
  * volume_size:49G
  * volume_used:1.1G
  * cpu_list:0-223
  * requests_cpu:16
  * requests_memory:64Gi
  * limits_cpu:16
  * limits_memory:64Gi
  * resources_total: 16.0 CPU, 64.0 GiB RAM requested in 1 pods
    * sut: 1 x, 16.0 CPU, 64.0 GiB RAM
  * load_durability: relaxed
  * eval_parameters
    * code:1798473995

### Ingestion
* Doris-1: 39 of 39 units ok

### SUT Container Restarts
* bexhoma-sut-doris-1-1798473995-5647fc8957-8mhdk: 0

### Workflow

#### Actual

* DBMS Doris-1 - Experiment 1 Client 1: tpcds (1 pods)

#### Planned

* DBMS Doris-1 - Experiment 1 Client 1: tpcds (1 pods)

### Loading

#### Per Run

| DBMS      |   experiment_run |   SF |   time_load |   time_preload |   time_generate |   time_ingest |   time_postload |   loading_pods |   threads | tenant_id   | type_tenants   |   num_tenants | vol_tenants   |   Throughput [SF/h] | loading_inherited   |
|:----------|-----------------:|-----:|------------:|---------------:|----------------:|--------------:|----------------:|---------------:|----------:|:------------|:---------------|--------------:|:--------------|--------------------:|:--------------------|
| Doris-1-1 |                1 |    3 |      109.00 |           8.00 |            1.00 |         76.00 |           14.00 |              8 |         0 |             | None           |             0 | False         |               99.08 | False               |

### Benchmarking

#### Phase Factors

| phase       | configuration   |
|:------------|:----------------|
| doris-1-1-1 | Doris-1         |

One row per phase, with only the setup that differs between phases; everything else is the same for all phases. Columns are named as in the connection parameters: `pods` is the number of benchmarker pods of the phase, `host_requests_*`/`host_limits_*` are the SUT's resources, `arg_*` its DBMS arguments.

#### Per Connection

| connection      | phase       | job           |   experiment_run |   client |   benchmark_run |   child |   SF |   num_of_queries |   num_of_executions |   time [s] |   Geo Times [s] |   Power@Size [~Q/h] |   Throughput@Size |   tenant_id |
|:----------------|:------------|:--------------|-----------------:|---------:|----------------:|--------:|-----:|-----------------:|--------------------:|-----------:|----------------:|--------------------:|------------------:|------------:|
| doris-1-1-1-1-1 | doris-1-1-1 | doris-1-1-1-1 |                1 |        1 |               1 |       1 | 3.00 |               99 |                  99 |         38 |            0.18 |            63790.66 |          28136.84 |          -1 |

#### Per Phase

| DBMS        | phase       |   experiment_run |   client |   benchmark_run |   pod_count |   SF |   num_of_queries |   num_of_executions |   time [s] |   Geo Times [s] |   Power@Size [~Q/h] |   Throughput@Size |   tenant_id |
|:------------|:------------|-----------------:|---------:|----------------:|------------:|-----:|-----------------:|--------------------:|-----------:|----------------:|--------------------:|------------------:|------------:|
| doris-1-1-1 | doris-1-1-1 |                1 |        1 |               1 |           1 | 3.00 |               99 |                  99 |         38 |            0.18 |            63790.66 |          28136.84 |          -1 |

#### Query Completion per Phase

| phase       |   pods | TPC-DS Q1   | TPC-DS Q2   | TPC-DS Q3   | TPC-DS Q4   | TPC-DS Q5   | TPC-DS Q6   | TPC-DS Q7   | TPC-DS Q8   | TPC-DS Q9   | TPC-DS Q10   | TPC-DS Q11   | TPC-DS Q12   | TPC-DS Q13   | TPC-DS Q14a+b   | TPC-DS Q15   | TPC-DS Q16   | TPC-DS Q17   | TPC-DS Q18   | TPC-DS Q19   | TPC-DS Q20   | TPC-DS Q21   | TPC-DS Q22   | TPC-DS Q23a+b   | TPC-DS Q24a+b   | TPC-DS Q25   | TPC-DS Q26   | TPC-DS Q27   | TPC-DS Q28   | TPC-DS Q29   | TPC-DS Q30   | TPC-DS Q31   | TPC-DS Q32   | TPC-DS Q33   | TPC-DS Q34   | TPC-DS Q35   | TPC-DS Q36   | TPC-DS Q37   | TPC-DS Q38   | TPC-DS Q39a+b   | TPC-DS Q40   | TPC-DS Q41   | TPC-DS Q42   | TPC-DS Q43   | TPC-DS Q44   | TPC-DS Q45   | TPC-DS Q46   | TPC-DS Q47   | TPC-DS Q48   | TPC-DS Q49   | TPC-DS Q50   | TPC-DS Q51   | TPC-DS Q52   | TPC-DS Q53   | TPC-DS Q54   | TPC-DS Q55   | TPC-DS Q56   | TPC-DS Q57   | TPC-DS Q58   | TPC-DS Q59   | TPC-DS Q60   | TPC-DS Q61   | TPC-DS Q62   | TPC-DS Q63   | TPC-DS Q64   | TPC-DS Q65   | TPC-DS Q66   | TPC-DS Q67   | TPC-DS Q68   | TPC-DS Q69   | TPC-DS Q70   | TPC-DS Q71   | TPC-DS Q72   | TPC-DS Q73   | TPC-DS Q74   | TPC-DS Q75   | TPC-DS Q76   | TPC-DS Q77   | TPC-DS Q78   | TPC-DS Q79   | TPC-DS Q80   | TPC-DS Q81   | TPC-DS Q82   | TPC-DS Q83   | TPC-DS Q84   | TPC-DS Q85   | TPC-DS Q86   | TPC-DS Q87   | TPC-DS Q88   | TPC-DS Q89   | TPC-DS Q90   | TPC-DS Q91   | TPC-DS Q92   | TPC-DS Q93   | TPC-DS Q94   | TPC-DS Q95   | TPC-DS Q96   | TPC-DS Q97   | TPC-DS Q98   | TPC-DS Q99   | complete   |
|:------------|-------:|:------------|:------------|:------------|:------------|:------------|:------------|:------------|:------------|:------------|:-------------|:-------------|:-------------|:-------------|:----------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:----------------|:----------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:----------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-----------|
| doris-1-1-1 |      1 | 1/1         | 1/1         | 1/1         | 1/1         | 1/1         | 1/1         | 1/1         | 1/1         | 1/1         | 1/1          | 1/1          | 1/1          | 1/1          | 1/1             | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1             | 1/1             | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1             | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | yes        |

Pods that completed each query, out of the pods the phase ran (`completed/pods`). Counted per phase, so a failure in one phase does not change another phase's row. `complete` = every pod completed every active query.

### Latency of Timer Execution [ms]
| Queries       |   doris-1-1-1-1-1 |
|:--------------|------------------:|
| TPC-DS Q1     |            214.24 |
| TPC-DS Q2     |            247.03 |
| TPC-DS Q3     |             84.88 |
| TPC-DS Q4     |           2700.28 |
| TPC-DS Q5     |            356.76 |
| TPC-DS Q6     |            120.43 |
| TPC-DS Q7     |            125.28 |
| TPC-DS Q8     |            158.34 |
| TPC-DS Q9     |            290.09 |
| TPC-DS Q10    |            175.42 |
| TPC-DS Q11    |           1600.53 |
| TPC-DS Q12    |            107.48 |
| TPC-DS Q13    |            177.25 |
| TPC-DS Q14a+b |           1467.07 |
| TPC-DS Q15    |             57.46 |
| TPC-DS Q16    |             74.45 |
| TPC-DS Q17    |            244.07 |
| TPC-DS Q18    |            321.32 |
| TPC-DS Q19    |             99.38 |
| TPC-DS Q20    |             76.34 |
| TPC-DS Q21    |             67.63 |
| TPC-DS Q22    |            289.47 |
| TPC-DS Q23a+b |           1171.83 |
| TPC-DS Q24a+b |            286.58 |
| TPC-DS Q25    |            317.35 |
| TPC-DS Q26    |            105.95 |
| TPC-DS Q27    |            113.33 |
| TPC-DS Q28    |            282.96 |
| TPC-DS Q29    |            282.29 |
| TPC-DS Q30    |            142.35 |
| TPC-DS Q31    |            506.10 |
| TPC-DS Q32    |             77.77 |
| TPC-DS Q33    |            470.34 |
| TPC-DS Q34    |             61.80 |
| TPC-DS Q35    |            293.82 |
| TPC-DS Q36    |            113.12 |
| TPC-DS Q37    |             60.43 |
| TPC-DS Q38    |            423.52 |
| TPC-DS Q39a+b |            319.20 |
| TPC-DS Q40    |            137.19 |
| TPC-DS Q41    |             65.49 |
| TPC-DS Q42    |             50.14 |
| TPC-DS Q43    |             45.34 |
| TPC-DS Q44    |            450.07 |
| TPC-DS Q45    |            181.93 |
| TPC-DS Q46    |            119.39 |
| TPC-DS Q47    |            445.86 |
| TPC-DS Q48    |            127.38 |
| TPC-DS Q49    |            113.41 |
| TPC-DS Q50    |            122.36 |
| TPC-DS Q51    |            157.13 |
| TPC-DS Q52    |             47.41 |
| TPC-DS Q53    |             74.98 |
| TPC-DS Q54    |            174.13 |
| TPC-DS Q55    |             45.26 |
| TPC-DS Q56    |            187.68 |
| TPC-DS Q57    |            378.07 |
| TPC-DS Q58    |            201.46 |
| TPC-DS Q59    |            317.38 |
| TPC-DS Q60    |            194.67 |
| TPC-DS Q61    |            112.35 |
| TPC-DS Q62    |             59.77 |
| TPC-DS Q63    |             67.42 |
| TPC-DS Q64    |            757.83 |
| TPC-DS Q65    |            177.68 |
| TPC-DS Q66    |            427.27 |
| TPC-DS Q67    |            507.61 |
| TPC-DS Q68    |             61.45 |
| TPC-DS Q69    |            153.66 |
| TPC-DS Q70    |            106.89 |
| TPC-DS Q71    |            177.97 |
| TPC-DS Q72    |           1014.16 |
| TPC-DS Q73    |             52.21 |
| TPC-DS Q74    |           1562.89 |
| TPC-DS Q75    |            563.42 |
| TPC-DS Q76    |             95.10 |
| TPC-DS Q77    |            253.65 |
| TPC-DS Q78    |            205.36 |
| TPC-DS Q79    |            113.91 |
| TPC-DS Q80    |            334.56 |
| TPC-DS Q81    |            131.13 |
| TPC-DS Q82    |             50.70 |
| TPC-DS Q83    |            159.29 |
| TPC-DS Q84    |             67.44 |
| TPC-DS Q85    |            455.93 |
| TPC-DS Q86    |             63.26 |
| TPC-DS Q87    |            422.43 |
| TPC-DS Q88    |            300.51 |
| TPC-DS Q89    |             73.61 |
| TPC-DS Q90    |             80.36 |
| TPC-DS Q91    |            114.05 |
| TPC-DS Q92    |             48.45 |
| TPC-DS Q93    |            108.19 |
| TPC-DS Q94    |             92.78 |
| TPC-DS Q95    |            138.90 |
| TPC-DS Q96    |             58.43 |
| TPC-DS Q97    |            108.53 |
| TPC-DS Q98    |            102.94 |
| TPC-DS Q99    |             82.40 |

### Errors (failed queries)

No errors

### Warnings (result mismatch)

No warnings

### Monitoring

### Loading phase: SUT deployment

| DBMS          |   CPU [CPUs] |   Max CPU |   Max RAM [Gb] |   Max RAM Cached [Gb] |
|:--------------|-------------:|----------:|---------------:|----------------------:|
| doris-1-1-1-1 |       287.78 |      2.48 |           7.83 |                  9.30 |

### Benchmarking phase: SUT deployment

| DBMS          |   CPU [CPUs] |   Max CPU |   Max RAM [Gb] |   Max RAM Cached [Gb] |
|:--------------|-------------:|----------:|---------------:|----------------------:|
| doris-1-1-1-1 |       170.11 |      4.94 |          10.37 |                 12.38 |

### Application Metrics

#### Loading phase: SUT deployment

| DBMS          |   Queries [queries/s] |   Failed Queries [count] |   Query Latency, 99th Percentile [ms] |   Rows Read [rows/s] |   Data Read [MiB/s] |
|:--------------|----------------------:|-------------------------:|--------------------------------------:|---------------------:|--------------------:|
| doris-1-1-1-1 |                  0.01 |                     0.00 |                                 26.00 |           5016213.44 |               18.80 |

#### Benchmarking phase: SUT deployment

| DBMS          |   Queries [queries/s] |   Failed Queries [count] |   Query Latency, 99th Percentile [ms] |   Rows Read [rows/s] |   Data Read [MiB/s] |
|:--------------|----------------------:|-------------------------:|--------------------------------------:|---------------------:|--------------------:|
| doris-1-1-1-1 |                  0.30 |                     0.00 |                               2689.00 |          13203899.32 |              105.81 |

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
* TEST passed: All expected metrics present (74 metric files)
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
