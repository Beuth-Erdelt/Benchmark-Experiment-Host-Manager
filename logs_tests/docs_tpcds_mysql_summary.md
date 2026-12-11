## Show Summary

### Workload
TPC-DS Queries SF=1
* Type: tpcds
* Duration: 1033s 
* Code: 1796857011
* This includes the reading queries of TPC-DS.
* This experiment compares run time and resource consumption of TPC-DS queries in different DBMS.
  * TPC-DS (SF=1) data is loaded and benchmark is executed.
  * Query ordering is Q1 - Q99.
  * All instances use the same query parameters.
  * Timeout per query is 1200.
  * Data transfer volume per query is also measured.
  * Import sets indexes and constraints after loading and recomputes statistics.
  * Load durability is relaxed (-xld; restored after the load).
  * Experiment uses bexhoma version 0.13.6.
  * Experiment is limited to DBMS ['MySQL'].
  * Import is handled by 8 processes (pods).
  * Loading is fixed to cl-worker38.
  * Benchmarking is fixed to cl-worker38.
  * SUT is fixed to cl-worker36.
  * Database uses ephemeral storage of size 50Gi.
  * Loading is tested with [8] threads, split into [8] pods.
  * Benchmarking is tested with [1] threads, split into [1] pods.
  * Benchmarking is run as [1] times the number of benchmarking pods.
  * Experiment is run once.
  * Maximum DBMS across the whole cluster is 10.
  * Loading is not checked for idleness: that needs monitoring (-m or -mc).
  * SUT requests 4 CPU and 128Gi RAM. RAM limit is 128Gi.

### Connections
* mysql-1-1-1-1-1 uses docker image mysql:9.7.2
  * RAM:2164173156352
  * CPU:INTEL(R) XEON(R) PLATINUM 8570
  * Cores:224
  * host:6.8.0-147-generic
  * node:cl-worker36
  * disk:1145987
  * datadisk:37616
  * volume_size:1.8T
  * volume_used:1.1T
  * cpu_list:0-223
  * args:['--max_connections=1500', '--character-set-server=utf8mb4', '--collation-server=utf8mb4_bin', '--local-infile=1', '--innodb-redo-log-capacity=32GB', '--innodb-io-capacity=400', '--innodb-io-capacity_max=2000', '--innodb-read-io-threads=8', '--innodb-write-io-threads=8', '--innodb-use-native-aio=0', '--innodb-buffer-pool-size=8G', '--innodb-buffer-pool-instances=8', '--innodb-flush-method=O_DIRECT', '--innodb-flush-neighbors=0', '--skip-log-bin', '--innodb-change-buffer-max-size=50', '--tmpdir=/mysqltmp', '--ssl-ca=/etc/mysql/certs/ca.pem', '--ssl-cert=/etc/mysql/certs/server-cert.pem', '--ssl-key=/etc/mysql/certs/server-key.pem']
  * requests_cpu:4
  * requests_memory:128Gi
  * limits_memory:128Gi
  * resources_total: 4.0 CPU, 128.0 GiB RAM requested in 1 pods
    * sut: 1 x, 4.0 CPU, 128.0 GiB RAM
  * load_durability: relaxed
  * eval_parameters
    * code:1796857011

### Ingestion
* MySQL-1: 39 of 39 units ok

### SUT Container Restarts
* bexhoma-sut-mysql-1-1796857011-7df4fc5774-wtxlp: 0

### Workflow

#### Actual

* DBMS MySQL-1 - Experiment 1 Client 1: tpcds (1 pods)

#### Planned

* DBMS MySQL-1 - Experiment 1 Client 1: tpcds (1 pods)

### Loading

#### Per Run

| DBMS      |   experiment_run |   SF |   time_load |   time_preload |   time_generate |   time_ingest |   time_postload |   loading_pods |   threads | tenant_id   | type_tenants   |   num_tenants | vol_tenants   |   Throughput [SF/h] | loading_inherited   |
|:----------|-----------------:|-----:|------------:|---------------:|----------------:|--------------:|----------------:|---------------:|----------:|:------------|:---------------|--------------:|:--------------|--------------------:|:--------------------|
| MySQL-1-1 |                1 |    1 |      185.00 |           2.00 |            1.00 |         55.00 |          117.00 |              8 |         0 |             | None           |             0 | False         |               19.46 | False               |

### Benchmarking

#### Per Connection

| connection      | phase       | job           |   experiment_run |   client |   benchmark_run |   child |   SF |   num_of_queries |   num_of_executions |   time [s] |   Geo Times [s] |   Power@Size [~Q/h] |   Throughput@Size |   tenant_id |
|:----------------|:------------|:--------------|-----------------:|---------:|----------------:|--------:|-----:|-----------------:|--------------------:|-----------:|----------------:|--------------------:|------------------:|------------:|
| mysql-1-1-1-1-1 | mysql-1-1-1 | mysql-1-1-1-1 |                1 |        1 |               1 |       1 | 1.00 |               99 |                  99 |        482 |            0.77 |             4763.21 |            739.42 |          -1 |

#### Per Phase

| DBMS        | phase       |   experiment_run |   client |   benchmark_run |   pod_count |   SF |   num_of_queries |   num_of_executions |   time [s] |   Geo Times [s] |   Power@Size [~Q/h] |   Throughput@Size |   tenant_id |
|:------------|:------------|-----------------:|---------:|----------------:|------------:|-----:|-----------------:|--------------------:|-----------:|----------------:|--------------------:|------------------:|------------:|
| mysql-1-1-1 | mysql-1-1-1 |                1 |        1 |               1 |           1 | 1.00 |               99 |                  99 |        482 |            0.77 |             4763.21 |            739.42 |          -1 |

#### Query Completion per Phase

| phase       |   pods | TPC-DS Q1   | TPC-DS Q2   | TPC-DS Q3   | TPC-DS Q4   | TPC-DS Q5   | TPC-DS Q6   | TPC-DS Q7   | TPC-DS Q8   | TPC-DS Q9   | TPC-DS Q10   | TPC-DS Q11   | TPC-DS Q12   | TPC-DS Q13   | TPC-DS Q14a+b   | TPC-DS Q15   | TPC-DS Q16   | TPC-DS Q17   | TPC-DS Q18   | TPC-DS Q19   | TPC-DS Q20   | TPC-DS Q21   | TPC-DS Q22   | TPC-DS Q23a+b   | TPC-DS Q24a+b   | TPC-DS Q25   | TPC-DS Q26   | TPC-DS Q27   | TPC-DS Q28   | TPC-DS Q29   | TPC-DS Q30   | TPC-DS Q31   | TPC-DS Q32   | TPC-DS Q33   | TPC-DS Q34   | TPC-DS Q35   | TPC-DS Q36   | TPC-DS Q37   | TPC-DS Q38   | TPC-DS Q39a+b   | TPC-DS Q40   | TPC-DS Q41   | TPC-DS Q42   | TPC-DS Q43   | TPC-DS Q44   | TPC-DS Q45   | TPC-DS Q46   | TPC-DS Q47   | TPC-DS Q48   | TPC-DS Q49   | TPC-DS Q50   | TPC-DS Q51   | TPC-DS Q52   | TPC-DS Q53   | TPC-DS Q54   | TPC-DS Q55   | TPC-DS Q56   | TPC-DS Q57   | TPC-DS Q58   | TPC-DS Q59   | TPC-DS Q60   | TPC-DS Q61   | TPC-DS Q62   | TPC-DS Q63   | TPC-DS Q64   | TPC-DS Q65   | TPC-DS Q66   | TPC-DS Q67   | TPC-DS Q68   | TPC-DS Q69   | TPC-DS Q70   | TPC-DS Q71   | TPC-DS Q72   | TPC-DS Q73   | TPC-DS Q74   | TPC-DS Q75   | TPC-DS Q76   | TPC-DS Q77   | TPC-DS Q78   | TPC-DS Q79   | TPC-DS Q80   | TPC-DS Q81   | TPC-DS Q82   | TPC-DS Q83   | TPC-DS Q84   | TPC-DS Q85   | TPC-DS Q86   | TPC-DS Q87   | TPC-DS Q88   | TPC-DS Q89   | TPC-DS Q90   | TPC-DS Q91   | TPC-DS Q92   | TPC-DS Q93   | TPC-DS Q94   | TPC-DS Q95   | TPC-DS Q96   | TPC-DS Q97   | TPC-DS Q98   | TPC-DS Q99   | complete   |
|:------------|-------:|:------------|:------------|:------------|:------------|:------------|:------------|:------------|:------------|:------------|:-------------|:-------------|:-------------|:-------------|:----------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:----------------|:----------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:----------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-----------|
| mysql-1-1-1 |      1 | 1/1         | 1/1         | 1/1         | 1/1         | 1/1         | 1/1         | 1/1         | 1/1         | 1/1         | 1/1          | 1/1          | 1/1          | 1/1          | 1/1             | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1             | 1/1             | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1             | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | yes        |

Pods that completed each query, out of the pods the phase ran (`completed/pods`). Counted per phase, so a failure in one phase does not change another phase's row. `complete` = every pod completed every active query.

### Latency of Timer Execution [ms]
| Queries       |   mysql-1-1-1-1-1 |
|:--------------|------------------:|
| TPC-DS Q1     |             79.22 |
| TPC-DS Q2     |           5260.22 |
| TPC-DS Q3     |             11.03 |
| TPC-DS Q4     |          60130.45 |
| TPC-DS Q5     |          14494.98 |
| TPC-DS Q6     |            858.13 |
| TPC-DS Q7     |           1470.12 |
| TPC-DS Q8     |            296.30 |
| TPC-DS Q9     |           3522.28 |
| TPC-DS Q10    |            253.04 |
| TPC-DS Q11    |          35610.39 |
| TPC-DS Q12    |            338.26 |
| TPC-DS Q13    |           2737.49 |
| TPC-DS Q14a+b |          54942.78 |
| TPC-DS Q15    |            229.92 |
| TPC-DS Q16    |            285.83 |
| TPC-DS Q17    |           1001.15 |
| TPC-DS Q18    |           1425.76 |
| TPC-DS Q19    |            370.40 |
| TPC-DS Q20    |            593.52 |
| TPC-DS Q21    |           1741.00 |
| TPC-DS Q22    |           8200.55 |
| TPC-DS Q23a+b |          43839.53 |
| TPC-DS Q24a+b |           1423.54 |
| TPC-DS Q25    |            181.89 |
| TPC-DS Q26    |            420.62 |
| TPC-DS Q27    |            410.35 |
| TPC-DS Q28    |           2726.87 |
| TPC-DS Q29    |            105.39 |
| TPC-DS Q30    |             58.02 |
| TPC-DS Q31    |           8988.15 |
| TPC-DS Q32    |             43.22 |
| TPC-DS Q33    |            597.10 |
| TPC-DS Q34    |            948.03 |
| TPC-DS Q35    |          15398.63 |
| TPC-DS Q36    |           3383.80 |
| TPC-DS Q37    |             11.91 |
| TPC-DS Q38    |           8091.80 |
| TPC-DS Q39a+b |           1471.59 |
| TPC-DS Q40    |            184.96 |
| TPC-DS Q41    |           1777.84 |
| TPC-DS Q42    |             26.42 |
| TPC-DS Q43    |              2.47 |
| TPC-DS Q44    |              5.32 |
| TPC-DS Q45    |            139.99 |
| TPC-DS Q46    |           1263.18 |
| TPC-DS Q47    |          12511.12 |
| TPC-DS Q48    |            995.84 |
| TPC-DS Q49    |            153.24 |
| TPC-DS Q50    |             30.50 |
| TPC-DS Q51    |           9384.55 |
| TPC-DS Q52    |             27.67 |
| TPC-DS Q53    |            247.58 |
| TPC-DS Q54    |           3327.07 |
| TPC-DS Q55    |             22.34 |
| TPC-DS Q56    |            215.86 |
| TPC-DS Q57    |           4513.41 |
| TPC-DS Q58    |           6589.87 |
| TPC-DS Q59    |           6188.24 |
| TPC-DS Q60    |            483.62 |
| TPC-DS Q61    |              2.54 |
| TPC-DS Q62    |           3187.59 |
| TPC-DS Q63    |            254.55 |
| TPC-DS Q64    |            463.44 |
| TPC-DS Q65    |           7465.33 |
| TPC-DS Q66    |           2509.08 |
| TPC-DS Q67    |          10115.20 |
| TPC-DS Q68    |            333.38 |
| TPC-DS Q69    |              3.35 |
| TPC-DS Q70    |          13750.53 |
| TPC-DS Q71    |            475.51 |
| TPC-DS Q72    |           9420.17 |
| TPC-DS Q73    |            915.81 |
| TPC-DS Q74    |           5292.95 |
| TPC-DS Q75    |           1785.84 |
| TPC-DS Q76    |            452.93 |
| TPC-DS Q77    |           7275.76 |
| TPC-DS Q78    |          17143.49 |
| TPC-DS Q79    |           4854.34 |
| TPC-DS Q80    |          11268.16 |
| TPC-DS Q81    |           2716.77 |
| TPC-DS Q82    |              9.94 |
| TPC-DS Q83    |            878.62 |
| TPC-DS Q84    |             73.90 |
| TPC-DS Q85    |            132.18 |
| TPC-DS Q86    |           1282.47 |
| TPC-DS Q87    |           8549.10 |
| TPC-DS Q88    |           2314.56 |
| TPC-DS Q89    |             45.75 |
| TPC-DS Q90    |            415.28 |
| TPC-DS Q91    |             23.56 |
| TPC-DS Q92    |             91.12 |
| TPC-DS Q93    |             45.50 |
| TPC-DS Q94    |            518.30 |
| TPC-DS Q95    |           4152.29 |
| TPC-DS Q96    |            197.04 |
| TPC-DS Q97    |           9838.48 |
| TPC-DS Q98    |           1074.67 |
| TPC-DS Q99    |          13828.65 |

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
