## Show Summary

### Workload
TPC-DS Queries SF=1
* Type: tpcds
* Duration: 1003s 
* Code: 1796467133
* This includes the reading queries of TPC-DS.
* This experiment compares run time and resource consumption of TPC-DS queries in different DBMS.
  * TPC-DS (SF=1) data is loaded and benchmark is executed.
  * Query ordering is Q1 - Q99.
  * All instances use the same query parameters.
  * Timeout per query is 1200.
  * Data transfer volume per query is also measured.
  * Import sets indexes and constraints after loading and recomputes statistics.
  * Load durability is relaxed (-xld; restored after the load).
  * Experiment uses bexhoma version 0.13.5.
  * Experiment is limited to DBMS ['MariaDB'].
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
* mariadb-1-1-1-1-1 uses docker image mariadb:12.3.3
  * RAM:2164173156352
  * CPU:INTEL(R) XEON(R) PLATINUM 8570
  * Cores:224
  * host:6.8.0-147-generic
  * node:cl-worker36
  * disk:885730
  * datadisk:4470
  * volume_size:1.8T
  * volume_used:865G
  * cpu_list:0-223
  * args:['--max_connections=1500', '--character-set-server=utf8mb4', '--collation-server=utf8mb4_bin', '--innodb-read-io-threads=64', '--innodb-write-io-threads=64', '--innodb-use-native-aio=0', '--innodb-buffer-pool-size=8G', '--innodb-io-capacity=200', '--innodb-io-capacity-max=1000', '--innodb-log-buffer-size=1G', '--tmp-table-size=1G', '--max-heap-table-size=1G']
  * requests_cpu:4
  * requests_memory:128Gi
  * limits_memory:128Gi
  * resources_total: 4.0 CPU, 128.0 GiB RAM requested in 1 pods
    * sut: 1 x, 4.0 CPU, 128.0 GiB RAM
  * load_durability: relaxed
  * eval_parameters
    * code:1796467133

### Ingestion
* MariaDB-1: 39 of 39 units ok

### SUT Container Restarts
* bexhoma-sut-mariadb-1-1796467133-6dc9c4c5ff-vhzcz: 0

### Workflow

#### Actual

* DBMS MariaDB-1 - Experiment 1 Client 1: tpcds (1 pods)

#### Planned

* DBMS MariaDB-1 - Experiment 1 Client 1: tpcds (1 pods)

### Loading

#### Per Run

| DBMS        |   experiment_run |   SF |   time_load |   time_preload |   time_generate |   time_ingest |   time_postload |   loading_pods |   threads | tenant_id   | type_tenants   |   num_tenants | vol_tenants   |   Throughput [SF/h] | loading_inherited   |
|:------------|-----------------:|-----:|------------:|---------------:|----------------:|--------------:|----------------:|---------------:|----------:|:------------|:---------------|--------------:|:--------------|--------------------:|:--------------------|
| MariaDB-1-1 |                1 |    1 |      206.00 |           5.00 |            1.00 |         75.00 |          115.00 |              8 |         0 |             | None           |             0 | False         |               17.48 | False               |

### Benchmarking

#### Per Connection

| connection        | phase         | job             |   experiment_run |   client |   benchmark_run |   child |   SF |   num_of_queries |   num_of_executions |   time [s] |   Geo Times [s] |   Power@Size [~Q/h] |   Throughput@Size |   tenant_id |
|:------------------|:--------------|:----------------|-----------------:|---------:|----------------:|--------:|-----:|-----------------:|--------------------:|-----------:|----------------:|--------------------:|------------------:|------------:|
| mariadb-1-1-1-1-1 | mariadb-1-1-1 | mariadb-1-1-1-1 |                1 |        1 |               1 |       1 | 1.00 |               99 |                  99 |        377 |            0.83 |             4404.33 |            945.36 |          -1 |

#### Per Phase

| DBMS          | phase         |   experiment_run |   client |   benchmark_run |   pod_count |   SF |   num_of_queries |   num_of_executions |   time [s] |   Geo Times [s] |   Power@Size [~Q/h] |   Throughput@Size |   tenant_id |
|:--------------|:--------------|-----------------:|---------:|----------------:|------------:|-----:|-----------------:|--------------------:|-----------:|----------------:|--------------------:|------------------:|------------:|
| mariadb-1-1-1 | mariadb-1-1-1 |                1 |        1 |               1 |           1 | 1.00 |               99 |                  99 |        377 |            0.83 |             4404.33 |            945.36 |          -1 |

#### Query Completion per Phase

| phase         |   pods | TPC-DS Q1   | TPC-DS Q2   | TPC-DS Q3   | TPC-DS Q4   | TPC-DS Q5   | TPC-DS Q6   | TPC-DS Q7   | TPC-DS Q8   | TPC-DS Q9   | TPC-DS Q10   | TPC-DS Q11   | TPC-DS Q12   | TPC-DS Q13   | TPC-DS Q14a+b   | TPC-DS Q15   | TPC-DS Q16   | TPC-DS Q17   | TPC-DS Q18   | TPC-DS Q19   | TPC-DS Q20   | TPC-DS Q21   | TPC-DS Q22   | TPC-DS Q23a+b   | TPC-DS Q24a+b   | TPC-DS Q25   | TPC-DS Q26   | TPC-DS Q27   | TPC-DS Q28   | TPC-DS Q29   | TPC-DS Q30   | TPC-DS Q31   | TPC-DS Q32   | TPC-DS Q33   | TPC-DS Q34   | TPC-DS Q35   | TPC-DS Q36   | TPC-DS Q37   | TPC-DS Q38   | TPC-DS Q39a+b   | TPC-DS Q40   | TPC-DS Q41   | TPC-DS Q42   | TPC-DS Q43   | TPC-DS Q44   | TPC-DS Q45   | TPC-DS Q46   | TPC-DS Q47   | TPC-DS Q48   | TPC-DS Q49   | TPC-DS Q50   | TPC-DS Q51   | TPC-DS Q52   | TPC-DS Q53   | TPC-DS Q54   | TPC-DS Q55   | TPC-DS Q56   | TPC-DS Q57   | TPC-DS Q58   | TPC-DS Q59   | TPC-DS Q60   | TPC-DS Q61   | TPC-DS Q62   | TPC-DS Q63   | TPC-DS Q64   | TPC-DS Q65   | TPC-DS Q66   | TPC-DS Q67   | TPC-DS Q68   | TPC-DS Q69   | TPC-DS Q70   | TPC-DS Q71   | TPC-DS Q72   | TPC-DS Q73   | TPC-DS Q74   | TPC-DS Q75   | TPC-DS Q76   | TPC-DS Q77   | TPC-DS Q78   | TPC-DS Q79   | TPC-DS Q80   | TPC-DS Q81   | TPC-DS Q82   | TPC-DS Q83   | TPC-DS Q84   | TPC-DS Q85   | TPC-DS Q86   | TPC-DS Q87   | TPC-DS Q88   | TPC-DS Q89   | TPC-DS Q90   | TPC-DS Q91   | TPC-DS Q92   | TPC-DS Q93   | TPC-DS Q94   | TPC-DS Q95   | TPC-DS Q96   | TPC-DS Q97   | TPC-DS Q98   | TPC-DS Q99   | complete   |
|:--------------|-------:|:------------|:------------|:------------|:------------|:------------|:------------|:------------|:------------|:------------|:-------------|:-------------|:-------------|:-------------|:----------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:----------------|:----------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:----------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-----------|
| mariadb-1-1-1 |      1 | 1/1         | 1/1         | 1/1         | 1/1         | 1/1         | 1/1         | 1/1         | 1/1         | 1/1         | 1/1          | 1/1          | 1/1          | 1/1          | 1/1             | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1             | 1/1             | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1             | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | yes        |

Pods that completed each query, out of the pods the phase ran (`completed/pods`). Counted per phase, so a failure in one phase does not change another phase's row. `complete` = every pod completed every active query.

### Latency of Timer Execution [ms]
| Queries       |   mariadb-1-1-1-1-1 |
|:--------------|--------------------:|
| TPC-DS Q1     |               16.12 |
| TPC-DS Q2     |             3769.06 |
| TPC-DS Q3     |               12.19 |
| TPC-DS Q4     |             9348.50 |
| TPC-DS Q5     |             6990.74 |
| TPC-DS Q6     |              765.78 |
| TPC-DS Q7     |             2687.84 |
| TPC-DS Q8     |              303.62 |
| TPC-DS Q9     |             3569.52 |
| TPC-DS Q10    |               45.97 |
| TPC-DS Q11    |             6409.20 |
| TPC-DS Q12    |              205.39 |
| TPC-DS Q13    |              798.82 |
| TPC-DS Q14a+b |            37080.38 |
| TPC-DS Q15    |              121.34 |
| TPC-DS Q16    |             7164.97 |
| TPC-DS Q17    |              620.35 |
| TPC-DS Q18    |             1493.41 |
| TPC-DS Q19    |              169.42 |
| TPC-DS Q20    |              360.91 |
| TPC-DS Q21    |              916.35 |
| TPC-DS Q22    |            14839.08 |
| TPC-DS Q23a+b |            70393.89 |
| TPC-DS Q24a+b |               23.86 |
| TPC-DS Q25    |              195.51 |
| TPC-DS Q26    |              987.88 |
| TPC-DS Q27    |             3732.86 |
| TPC-DS Q28    |             3663.50 |
| TPC-DS Q29    |               81.66 |
| TPC-DS Q30    |               48.71 |
| TPC-DS Q31    |             1551.93 |
| TPC-DS Q32    |                8.73 |
| TPC-DS Q33    |              245.33 |
| TPC-DS Q34    |             3459.83 |
| TPC-DS Q35    |             1215.80 |
| TPC-DS Q36    |             3125.13 |
| TPC-DS Q37    |             3966.14 |
| TPC-DS Q38    |             7870.73 |
| TPC-DS Q39a+b |             1537.67 |
| TPC-DS Q40    |              282.78 |
| TPC-DS Q41    |              452.51 |
| TPC-DS Q42    |              291.34 |
| TPC-DS Q43    |             1799.13 |
| TPC-DS Q44    |                1.88 |
| TPC-DS Q45    |              167.27 |
| TPC-DS Q46    |             3579.52 |
| TPC-DS Q47    |            16953.46 |
| TPC-DS Q48    |             1242.40 |
| TPC-DS Q49    |              133.11 |
| TPC-DS Q50    |               33.37 |
| TPC-DS Q51    |             8830.98 |
| TPC-DS Q52    |              296.26 |
| TPC-DS Q53    |              145.58 |
| TPC-DS Q54    |             1330.25 |
| TPC-DS Q55    |              233.75 |
| TPC-DS Q56    |              243.64 |
| TPC-DS Q57    |             7386.01 |
| TPC-DS Q58    |             5997.38 |
| TPC-DS Q59    |             9545.63 |
| TPC-DS Q60    |              344.45 |
| TPC-DS Q61    |              386.18 |
| TPC-DS Q62    |             1883.62 |
| TPC-DS Q63    |              175.71 |
| TPC-DS Q64    |              653.20 |
| TPC-DS Q65    |             6214.50 |
| TPC-DS Q66    |             1310.26 |
| TPC-DS Q67    |             7257.89 |
| TPC-DS Q68    |             3473.04 |
| TPC-DS Q69    |                2.38 |
| TPC-DS Q70    |             8525.43 |
| TPC-DS Q71    |              510.75 |
| TPC-DS Q72    |              934.05 |
| TPC-DS Q73    |             3041.75 |
| TPC-DS Q74    |             6358.11 |
| TPC-DS Q75    |             5882.99 |
| TPC-DS Q76    |              487.59 |
| TPC-DS Q77    |             6747.41 |
| TPC-DS Q78    |             6196.87 |
| TPC-DS Q79    |             3840.29 |
| TPC-DS Q80    |              572.79 |
| TPC-DS Q81    |              228.40 |
| TPC-DS Q82    |             4155.74 |
| TPC-DS Q83    |             1036.95 |
| TPC-DS Q84    |               55.07 |
| TPC-DS Q85    |              173.35 |
| TPC-DS Q86    |              921.98 |
| TPC-DS Q87    |             7948.10 |
| TPC-DS Q88    |             9586.52 |
| TPC-DS Q89    |             1651.43 |
| TPC-DS Q90    |              422.07 |
| TPC-DS Q91    |               21.74 |
| TPC-DS Q92    |                6.36 |
| TPC-DS Q93    |               42.37 |
| TPC-DS Q94    |              543.68 |
| TPC-DS Q95    |              827.09 |
| TPC-DS Q96    |              679.80 |
| TPC-DS Q97    |             5583.85 |
| TPC-DS Q98    |             1087.26 |
| TPC-DS Q99    |             3546.88 |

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
