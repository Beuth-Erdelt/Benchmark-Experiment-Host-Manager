## Show Summary

### Workload
TPC-DS Queries SF=1
* Type: tpcds
* Duration: 1046s 
* Code: 1796567431
* This includes the reading queries of TPC-DS.
* This experiment compares run time and resource consumption of TPC-DS queries in different DBMS.
  * TPC-DS (SF=1) data is loaded and benchmark is executed.
  * Query ordering is Q1 - Q99.
  * All instances use the same query parameters.
  * Timeout per query is 1200.
  * Import sets indexes and constraints after loading and recomputes statistics.
  * Load durability is relaxed (-xld; restored after the load).
  * Experiment uses bexhoma version 0.13.5.
  * Experiment is limited to DBMS ['MySQL'].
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
* mysql-1-1-1-1-1 uses docker image mysql:9.7.2
  * RAM:2164173156352
  * CPU:INTEL(R) XEON(R) PLATINUM 8570
  * Cores:224
  * host:6.8.0-147-generic
  * node:cl-worker36
  * disk:969621
  * datadisk:37612
  * volume_size:1.8T
  * volume_used:947G
  * cpu_list:0-223
  * args:['--max_connections=1500', '--character-set-server=utf8mb4', '--collation-server=utf8mb4_bin', '--local-infile=1', '--innodb-redo-log-capacity=32GB', '--innodb-io-capacity=400', '--innodb-io-capacity_max=2000', '--innodb-read-io-threads=8', '--innodb-write-io-threads=8', '--innodb-use-native-aio=0', '--innodb-buffer-pool-size=8G', '--innodb-buffer-pool-instances=8', '--innodb-flush-method=O_DIRECT', '--innodb-flush-neighbors=0', '--skip-log-bin', '--innodb-change-buffer-max-size=50', '--tmpdir=/mysqltmp', '--ssl-ca=/etc/mysql/certs/ca.pem', '--ssl-cert=/etc/mysql/certs/server-cert.pem', '--ssl-key=/etc/mysql/certs/server-key.pem']
  * requests_cpu:4
  * requests_memory:16Gi
  * resources_total: 4.0 CPU, 16.0 GiB RAM requested in 1 pods
    * sut: 1 x, 4.0 CPU, 16.0 GiB RAM
  * load_durability: relaxed
  * eval_parameters
    * code:1796567431

### Ingestion
* MySQL-1: 39 of 39 units ok

### SUT Container Restarts
* bexhoma-sut-mysql-1-1796567431-f44f5bfb-4kw8r: 0

### Workflow

#### Actual

* DBMS MySQL-1 - Experiment 1 Client 1: tpcds (1 pods)

#### Planned

* DBMS MySQL-1 - Experiment 1 Client 1: tpcds (1 pods)

### Loading

#### Per Run

| DBMS      |   experiment_run |   SF |   time_load |   time_preload |   time_generate |   time_ingest |   time_postload |   loading_pods |   threads | tenant_id   | type_tenants   |   num_tenants | vol_tenants   |   Throughput [SF/h] | loading_inherited   |
|:----------|-----------------:|-----:|------------:|---------------:|----------------:|--------------:|----------------:|---------------:|----------:|:------------|:---------------|--------------:|:--------------|--------------------:|:--------------------|
| MySQL-1-1 |                1 |    1 |      192.00 |           4.00 |            1.00 |         57.00 |          122.00 |              8 |         0 |             | None           |             0 | False         |               18.75 | False               |

### Benchmarking

#### Per Connection

| connection      | phase       | job           |   experiment_run |   client |   benchmark_run |   child |   SF |   num_of_queries |   num_of_executions |   time [s] |   Geo Times [s] |   Power@Size [~Q/h] |   Throughput@Size |   tenant_id |
|:----------------|:------------|:--------------|-----------------:|---------:|----------------:|--------:|-----:|-----------------:|--------------------:|-----------:|----------------:|--------------------:|------------------:|------------:|
| mysql-1-1-1-1-1 | mysql-1-1-1 | mysql-1-1-1-1 |                1 |        1 |               1 |       1 | 1.00 |               99 |                  99 |        397 |            0.75 |             4817.93 |            897.73 |          -1 |

#### Per Phase

| DBMS        | phase       |   experiment_run |   client |   benchmark_run |   pod_count |   SF |   num_of_queries |   num_of_executions |   time [s] |   Geo Times [s] |   Power@Size [~Q/h] |   Throughput@Size |   tenant_id |
|:------------|:------------|-----------------:|---------:|----------------:|------------:|-----:|-----------------:|--------------------:|-----------:|----------------:|--------------------:|------------------:|------------:|
| mysql-1-1-1 | mysql-1-1-1 |                1 |        1 |               1 |           1 | 1.00 |               99 |                  99 |        397 |            0.75 |             4817.93 |            897.73 |          -1 |

#### Query Completion per Phase

| phase       |   pods | TPC-DS Q1   | TPC-DS Q2   | TPC-DS Q3   | TPC-DS Q4   | TPC-DS Q5   | TPC-DS Q6   | TPC-DS Q7   | TPC-DS Q8   | TPC-DS Q9   | TPC-DS Q10   | TPC-DS Q11   | TPC-DS Q12   | TPC-DS Q13   | TPC-DS Q14a+b   | TPC-DS Q15   | TPC-DS Q16   | TPC-DS Q17   | TPC-DS Q18   | TPC-DS Q19   | TPC-DS Q20   | TPC-DS Q21   | TPC-DS Q22   | TPC-DS Q23a+b   | TPC-DS Q24a+b   | TPC-DS Q25   | TPC-DS Q26   | TPC-DS Q27   | TPC-DS Q28   | TPC-DS Q29   | TPC-DS Q30   | TPC-DS Q31   | TPC-DS Q32   | TPC-DS Q33   | TPC-DS Q34   | TPC-DS Q35   | TPC-DS Q36   | TPC-DS Q37   | TPC-DS Q38   | TPC-DS Q39a+b   | TPC-DS Q40   | TPC-DS Q41   | TPC-DS Q42   | TPC-DS Q43   | TPC-DS Q44   | TPC-DS Q45   | TPC-DS Q46   | TPC-DS Q47   | TPC-DS Q48   | TPC-DS Q49   | TPC-DS Q50   | TPC-DS Q51   | TPC-DS Q52   | TPC-DS Q53   | TPC-DS Q54   | TPC-DS Q55   | TPC-DS Q56   | TPC-DS Q57   | TPC-DS Q58   | TPC-DS Q59   | TPC-DS Q60   | TPC-DS Q61   | TPC-DS Q62   | TPC-DS Q63   | TPC-DS Q64   | TPC-DS Q65   | TPC-DS Q66   | TPC-DS Q67   | TPC-DS Q68   | TPC-DS Q69   | TPC-DS Q70   | TPC-DS Q71   | TPC-DS Q72   | TPC-DS Q73   | TPC-DS Q74   | TPC-DS Q75   | TPC-DS Q76   | TPC-DS Q77   | TPC-DS Q78   | TPC-DS Q79   | TPC-DS Q80   | TPC-DS Q81   | TPC-DS Q82   | TPC-DS Q83   | TPC-DS Q84   | TPC-DS Q85   | TPC-DS Q86   | TPC-DS Q87   | TPC-DS Q88   | TPC-DS Q89   | TPC-DS Q90   | TPC-DS Q91   | TPC-DS Q92   | TPC-DS Q93   | TPC-DS Q94   | TPC-DS Q95   | TPC-DS Q96   | TPC-DS Q97   | TPC-DS Q98   | TPC-DS Q99   | complete   |
|:------------|-------:|:------------|:------------|:------------|:------------|:------------|:------------|:------------|:------------|:------------|:-------------|:-------------|:-------------|:-------------|:----------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:----------------|:----------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:----------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-----------|
| mysql-1-1-1 |      1 | 1/1         | 1/1         | 1/1         | 1/1         | 1/1         | 1/1         | 1/1         | 1/1         | 1/1         | 1/1          | 1/1          | 1/1          | 1/1          | 1/1             | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1             | 1/1             | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1             | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | yes        |

Pods that completed each query, out of the pods the phase ran (`completed/pods`). Counted per phase, so a failure in one phase does not change another phase's row. `complete` = every pod completed every active query.

### Latency of Timer Execution [ms]
| Queries       |   mysql-1-1-1-1-1 |
|:--------------|------------------:|
| TPC-DS Q1     |             65.92 |
| TPC-DS Q2     |           3460.42 |
| TPC-DS Q3     |             12.30 |
| TPC-DS Q4     |          42870.12 |
| TPC-DS Q5     |          14545.37 |
| TPC-DS Q6     |            838.80 |
| TPC-DS Q7     |           1509.52 |
| TPC-DS Q8     |            286.89 |
| TPC-DS Q9     |           3548.82 |
| TPC-DS Q10    |            197.02 |
| TPC-DS Q11    |          25981.52 |
| TPC-DS Q12    |            232.76 |
| TPC-DS Q13    |           2018.34 |
| TPC-DS Q14a+b |          32940.11 |
| TPC-DS Q15    |            132.28 |
| TPC-DS Q16    |            357.42 |
| TPC-DS Q17    |            983.73 |
| TPC-DS Q18    |           1208.03 |
| TPC-DS Q19    |            274.22 |
| TPC-DS Q20    |            531.84 |
| TPC-DS Q21    |           1493.57 |
| TPC-DS Q22    |           7049.51 |
| TPC-DS Q23a+b |          34276.91 |
| TPC-DS Q24a+b |           1438.10 |
| TPC-DS Q25    |            190.02 |
| TPC-DS Q26    |            416.70 |
| TPC-DS Q27    |            408.34 |
| TPC-DS Q28    |           2970.31 |
| TPC-DS Q29    |            108.13 |
| TPC-DS Q30    |            408.53 |
| TPC-DS Q31    |           9012.57 |
| TPC-DS Q32    |             34.46 |
| TPC-DS Q33    |            585.36 |
| TPC-DS Q34    |           1038.83 |
| TPC-DS Q35    |          13025.96 |
| TPC-DS Q36    |           2499.18 |
| TPC-DS Q37    |              7.01 |
| TPC-DS Q38    |           7045.21 |
| TPC-DS Q39a+b |           1076.59 |
| TPC-DS Q40    |            143.88 |
| TPC-DS Q41    |           1160.91 |
| TPC-DS Q42    |             20.19 |
| TPC-DS Q43    |              2.74 |
| TPC-DS Q44    |           1434.88 |
| TPC-DS Q45    |            123.83 |
| TPC-DS Q46    |           1097.06 |
| TPC-DS Q47    |           8969.48 |
| TPC-DS Q48    |           1839.60 |
| TPC-DS Q49    |            120.18 |
| TPC-DS Q50    |             21.73 |
| TPC-DS Q51    |           7341.09 |
| TPC-DS Q52    |             18.80 |
| TPC-DS Q53    |            166.30 |
| TPC-DS Q54    |           2546.19 |
| TPC-DS Q55    |             33.09 |
| TPC-DS Q56    |            214.78 |
| TPC-DS Q57    |           3979.73 |
| TPC-DS Q58    |           6018.44 |
| TPC-DS Q59    |           5520.77 |
| TPC-DS Q60    |            379.26 |
| TPC-DS Q61    |              3.12 |
| TPC-DS Q62    |           2830.12 |
| TPC-DS Q63    |            199.17 |
| TPC-DS Q64    |            347.86 |
| TPC-DS Q65    |           5796.04 |
| TPC-DS Q66    |           1559.11 |
| TPC-DS Q67    |           7476.44 |
| TPC-DS Q68    |            311.01 |
| TPC-DS Q69    |            425.12 |
| TPC-DS Q70    |          11041.72 |
| TPC-DS Q71    |            426.16 |
| TPC-DS Q72    |          10719.98 |
| TPC-DS Q73    |            923.15 |
| TPC-DS Q74    |           6379.88 |
| TPC-DS Q75    |           1967.23 |
| TPC-DS Q76    |            496.06 |
| TPC-DS Q77    |           7812.37 |
| TPC-DS Q78    |          14795.88 |
| TPC-DS Q79    |           4511.14 |
| TPC-DS Q80    |           9667.79 |
| TPC-DS Q81    |           1858.96 |
| TPC-DS Q82    |              6.15 |
| TPC-DS Q83    |            624.72 |
| TPC-DS Q84    |             57.73 |
| TPC-DS Q85    |            126.72 |
| TPC-DS Q86    |            997.12 |
| TPC-DS Q87    |           6753.12 |
| TPC-DS Q88    |           1897.19 |
| TPC-DS Q89    |            118.60 |
| TPC-DS Q90    |            315.83 |
| TPC-DS Q91    |             13.50 |
| TPC-DS Q92    |             36.77 |
| TPC-DS Q93    |             49.21 |
| TPC-DS Q94    |            635.10 |
| TPC-DS Q95    |           3359.28 |
| TPC-DS Q96    |            237.88 |
| TPC-DS Q97    |           7299.71 |
| TPC-DS Q98    |            851.62 |
| TPC-DS Q99    |          11247.54 |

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
