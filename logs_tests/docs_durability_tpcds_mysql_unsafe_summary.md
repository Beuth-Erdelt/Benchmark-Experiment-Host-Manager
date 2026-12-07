## Show Summary

### Workload
TPC-DS Queries SF=1
* Type: tpcds
* Duration: 1019s 
* Code: 1796568530
* This includes the reading queries of TPC-DS.
* This experiment compares run time and resource consumption of TPC-DS queries in different DBMS.
  * TPC-DS (SF=1) data is loaded and benchmark is executed.
  * Query ordering is Q1 - Q99.
  * All instances use the same query parameters.
  * Timeout per query is 1200.
  * Import sets indexes and constraints after loading and recomputes statistics.
  * Load durability is unsafe (-xld; restored after the load).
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
  * disk:971798
  * datadisk:37633
  * volume_size:1.8T
  * volume_used:950G
  * cpu_list:0-223
  * args:['--max_connections=1500', '--character-set-server=utf8mb4', '--collation-server=utf8mb4_bin', '--local-infile=1', '--innodb-redo-log-capacity=32GB', '--innodb-io-capacity=400', '--innodb-io-capacity_max=2000', '--innodb-read-io-threads=8', '--innodb-write-io-threads=8', '--innodb-use-native-aio=0', '--innodb-buffer-pool-size=8G', '--innodb-buffer-pool-instances=8', '--innodb-flush-method=O_DIRECT', '--innodb-flush-neighbors=0', '--skip-log-bin', '--innodb-change-buffer-max-size=50', '--tmpdir=/mysqltmp', '--ssl-ca=/etc/mysql/certs/ca.pem', '--ssl-cert=/etc/mysql/certs/server-cert.pem', '--ssl-key=/etc/mysql/certs/server-key.pem']
  * requests_cpu:4
  * requests_memory:16Gi
  * resources_total: 4.0 CPU, 16.0 GiB RAM requested in 1 pods
    * sut: 1 x, 4.0 CPU, 16.0 GiB RAM
  * load_durability: unsafe
  * eval_parameters
    * code:1796568530

### Ingestion
* MySQL-1: 39 of 39 units ok

### SUT Container Restarts
* bexhoma-sut-mysql-1-1796568530-74b4d47448-782vv: 0

### Workflow

#### Actual

* DBMS MySQL-1 - Experiment 1 Client 1: tpcds (1 pods)

#### Planned

* DBMS MySQL-1 - Experiment 1 Client 1: tpcds (1 pods)

### Loading

#### Per Run

| DBMS      |   experiment_run |   SF |   time_load |   time_preload |   time_generate |   time_ingest |   time_postload |   loading_pods |   threads | tenant_id   | type_tenants   |   num_tenants | vol_tenants   |   Throughput [SF/h] | loading_inherited   |
|:----------|-----------------:|-----:|------------:|---------------:|----------------:|--------------:|----------------:|---------------:|----------:|:------------|:---------------|--------------:|:--------------|--------------------:|:--------------------|
| MySQL-1-1 |                1 |    1 |      139.00 |           5.00 |            1.00 |         54.00 |           72.00 |              8 |         0 |             | None           |             0 | False         |               25.90 | False               |

### Benchmarking

#### Per Connection

| connection      | phase       | job           |   experiment_run |   client |   benchmark_run |   child |   SF |   num_of_queries |   num_of_executions |   time [s] |   Geo Times [s] |   Power@Size [~Q/h] |   Throughput@Size |   tenant_id |
|:----------------|:------------|:--------------|-----------------:|---------:|----------------:|--------:|-----:|-----------------:|--------------------:|-----------:|----------------:|--------------------:|------------------:|------------:|
| mysql-1-1-1-1-1 | mysql-1-1-1 | mysql-1-1-1-1 |                1 |        1 |               1 |       1 | 1.00 |               99 |                  99 |        397 |            0.65 |             5575.39 |            897.73 |          -1 |

#### Per Phase

| DBMS        | phase       |   experiment_run |   client |   benchmark_run |   pod_count |   SF |   num_of_queries |   num_of_executions |   time [s] |   Geo Times [s] |   Power@Size [~Q/h] |   Throughput@Size |   tenant_id |
|:------------|:------------|-----------------:|---------:|----------------:|------------:|-----:|-----------------:|--------------------:|-----------:|----------------:|--------------------:|------------------:|------------:|
| mysql-1-1-1 | mysql-1-1-1 |                1 |        1 |               1 |           1 | 1.00 |               99 |                  99 |        397 |            0.65 |             5575.39 |            897.73 |          -1 |

#### Query Completion per Phase

| phase       |   pods | TPC-DS Q1   | TPC-DS Q2   | TPC-DS Q3   | TPC-DS Q4   | TPC-DS Q5   | TPC-DS Q6   | TPC-DS Q7   | TPC-DS Q8   | TPC-DS Q9   | TPC-DS Q10   | TPC-DS Q11   | TPC-DS Q12   | TPC-DS Q13   | TPC-DS Q14a+b   | TPC-DS Q15   | TPC-DS Q16   | TPC-DS Q17   | TPC-DS Q18   | TPC-DS Q19   | TPC-DS Q20   | TPC-DS Q21   | TPC-DS Q22   | TPC-DS Q23a+b   | TPC-DS Q24a+b   | TPC-DS Q25   | TPC-DS Q26   | TPC-DS Q27   | TPC-DS Q28   | TPC-DS Q29   | TPC-DS Q30   | TPC-DS Q31   | TPC-DS Q32   | TPC-DS Q33   | TPC-DS Q34   | TPC-DS Q35   | TPC-DS Q36   | TPC-DS Q37   | TPC-DS Q38   | TPC-DS Q39a+b   | TPC-DS Q40   | TPC-DS Q41   | TPC-DS Q42   | TPC-DS Q43   | TPC-DS Q44   | TPC-DS Q45   | TPC-DS Q46   | TPC-DS Q47   | TPC-DS Q48   | TPC-DS Q49   | TPC-DS Q50   | TPC-DS Q51   | TPC-DS Q52   | TPC-DS Q53   | TPC-DS Q54   | TPC-DS Q55   | TPC-DS Q56   | TPC-DS Q57   | TPC-DS Q58   | TPC-DS Q59   | TPC-DS Q60   | TPC-DS Q61   | TPC-DS Q62   | TPC-DS Q63   | TPC-DS Q64   | TPC-DS Q65   | TPC-DS Q66   | TPC-DS Q67   | TPC-DS Q68   | TPC-DS Q69   | TPC-DS Q70   | TPC-DS Q71   | TPC-DS Q72   | TPC-DS Q73   | TPC-DS Q74   | TPC-DS Q75   | TPC-DS Q76   | TPC-DS Q77   | TPC-DS Q78   | TPC-DS Q79   | TPC-DS Q80   | TPC-DS Q81   | TPC-DS Q82   | TPC-DS Q83   | TPC-DS Q84   | TPC-DS Q85   | TPC-DS Q86   | TPC-DS Q87   | TPC-DS Q88   | TPC-DS Q89   | TPC-DS Q90   | TPC-DS Q91   | TPC-DS Q92   | TPC-DS Q93   | TPC-DS Q94   | TPC-DS Q95   | TPC-DS Q96   | TPC-DS Q97   | TPC-DS Q98   | TPC-DS Q99   | complete   |
|:------------|-------:|:------------|:------------|:------------|:------------|:------------|:------------|:------------|:------------|:------------|:-------------|:-------------|:-------------|:-------------|:----------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:----------------|:----------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:----------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-----------|
| mysql-1-1-1 |      1 | 1/1         | 1/1         | 1/1         | 1/1         | 1/1         | 1/1         | 1/1         | 1/1         | 1/1         | 1/1          | 1/1          | 1/1          | 1/1          | 1/1             | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1             | 1/1             | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1             | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | yes        |

Pods that completed each query, out of the pods the phase ran (`completed/pods`). Counted per phase, so a failure in one phase does not change another phase's row. `complete` = every pod completed every active query.

### Latency of Timer Execution [ms]
| Queries       |   mysql-1-1-1-1-1 |
|:--------------|------------------:|
| TPC-DS Q1     |            107.07 |
| TPC-DS Q2     |           3951.96 |
| TPC-DS Q3     |              9.00 |
| TPC-DS Q4     |          47849.98 |
| TPC-DS Q5     |          17685.08 |
| TPC-DS Q6     |           1000.83 |
| TPC-DS Q7     |            628.29 |
| TPC-DS Q8     |            294.84 |
| TPC-DS Q9     |           4415.84 |
| TPC-DS Q10    |             69.19 |
| TPC-DS Q11    |          27971.32 |
| TPC-DS Q12    |            236.62 |
| TPC-DS Q13    |           1064.70 |
| TPC-DS Q14a+b |          40855.01 |
| TPC-DS Q15    |            169.64 |
| TPC-DS Q16    |             48.11 |
| TPC-DS Q17    |            390.85 |
| TPC-DS Q18    |            714.19 |
| TPC-DS Q19    |            245.64 |
| TPC-DS Q20    |            492.68 |
| TPC-DS Q21    |           1438.11 |
| TPC-DS Q22    |           6777.76 |
| TPC-DS Q23a+b |          40246.24 |
| TPC-DS Q24a+b |           1891.37 |
| TPC-DS Q25    |            147.71 |
| TPC-DS Q26    |            421.75 |
| TPC-DS Q27    |            424.78 |
| TPC-DS Q28    |           3009.23 |
| TPC-DS Q29    |            103.14 |
| TPC-DS Q30    |            396.14 |
| TPC-DS Q31    |           9320.92 |
| TPC-DS Q32    |            119.14 |
| TPC-DS Q33    |            574.60 |
| TPC-DS Q34    |            753.21 |
| TPC-DS Q35    |          11758.50 |
| TPC-DS Q36    |           2513.77 |
| TPC-DS Q37    |              6.89 |
| TPC-DS Q38    |           6310.60 |
| TPC-DS Q39a+b |            964.46 |
| TPC-DS Q40    |            145.99 |
| TPC-DS Q41    |           1144.43 |
| TPC-DS Q42    |             19.87 |
| TPC-DS Q43    |              3.03 |
| TPC-DS Q44    |              2.80 |
| TPC-DS Q45    |            125.23 |
| TPC-DS Q46    |            379.95 |
| TPC-DS Q47    |           7996.65 |
| TPC-DS Q48    |           1187.57 |
| TPC-DS Q49    |            119.04 |
| TPC-DS Q50    |             19.93 |
| TPC-DS Q51    |           7571.36 |
| TPC-DS Q52    |             22.50 |
| TPC-DS Q53    |            187.76 |
| TPC-DS Q54    |           2691.98 |
| TPC-DS Q55    |              9.01 |
| TPC-DS Q56    |            241.42 |
| TPC-DS Q57    |           4232.53 |
| TPC-DS Q58    |           5241.15 |
| TPC-DS Q59    |           4556.62 |
| TPC-DS Q60    |            357.23 |
| TPC-DS Q61    |              2.73 |
| TPC-DS Q62    |           2413.76 |
| TPC-DS Q63    |            207.01 |
| TPC-DS Q64    |            488.83 |
| TPC-DS Q65    |           5982.33 |
| TPC-DS Q66    |           1534.53 |
| TPC-DS Q67    |           8026.70 |
| TPC-DS Q68    |            322.06 |
| TPC-DS Q69    |            478.24 |
| TPC-DS Q70    |          10125.05 |
| TPC-DS Q71    |            479.01 |
| TPC-DS Q72    |           8558.40 |
| TPC-DS Q73    |            836.33 |
| TPC-DS Q74    |           6051.05 |
| TPC-DS Q75    |           1794.14 |
| TPC-DS Q76    |            401.73 |
| TPC-DS Q77    |           7553.13 |
| TPC-DS Q78    |          14616.28 |
| TPC-DS Q79    |           4045.21 |
| TPC-DS Q80    |           7112.49 |
| TPC-DS Q81    |           2111.04 |
| TPC-DS Q82    |             14.38 |
| TPC-DS Q83    |            662.59 |
| TPC-DS Q84    |             47.29 |
| TPC-DS Q85    |             93.84 |
| TPC-DS Q86    |           1106.92 |
| TPC-DS Q87    |           6699.84 |
| TPC-DS Q88    |           1682.16 |
| TPC-DS Q89    |            266.88 |
| TPC-DS Q90    |            306.67 |
| TPC-DS Q91    |             16.80 |
| TPC-DS Q92    |             18.73 |
| TPC-DS Q93    |             41.65 |
| TPC-DS Q94    |            346.75 |
| TPC-DS Q95    |           3262.69 |
| TPC-DS Q96    |            117.31 |
| TPC-DS Q97    |           7198.79 |
| TPC-DS Q98    |            873.58 |
| TPC-DS Q99    |          10111.91 |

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
