## Show Summary

### Workload
TPC-DS Queries SF=1
* Type: tpcds
* Duration: 1312s 
* Code: 1796559049
* This includes the reading queries of TPC-DS.
* This experiment compares run time and resource consumption of TPC-DS queries in different DBMS.
  * TPC-DS (SF=1) data is loaded and benchmark is executed.
  * Query ordering is Q1 - Q99.
  * All instances use the same query parameters.
  * Timeout per query is 1200. A reset script (e.g. CHECKPOINT/VACUUM) runs before each benchmarking round.
  * Import sets indexes and constraints after loading and recomputes statistics.
  * Load durability is relaxed (-xld; restored after the load).
  * Experiment uses bexhoma version 0.13.5.
  * Experiment is limited to DBMS ['MariaDB'].
  * Import is handled by 8 processes (pods).
  * Loading is fixed to cl-worker38.
  * Benchmarking is fixed to cl-worker38.
  * SUT is fixed to cl-worker36.
  * Loading is tested with [8] threads, split into [8] pods.
  * Benchmarking is tested with [1] threads, split into [1] pods.
  * Benchmarking is run as [1, 2] times the number of benchmarking pods.
  * Experiment is run once.
  * Maximum DBMS across the whole cluster is 10.
  * Loading is not checked for idleness: that needs monitoring (-m or -mc).
  * SUT requests 4 CPU and 16Gi RAM.

### Connections
* mariadb-1-1-1-1-1 uses docker image mariadb:12.3.3
  * RAM:2164173156352
  * CPU:INTEL(R) XEON(R) PLATINUM 8570
  * Cores:224
  * host:6.8.0-147-generic
  * node:cl-worker36
  * disk:931788
  * datadisk:4482
  * volume_size:1.8T
  * volume_used:910G
  * cpu_list:0-223
  * args:['--max_connections=1500', '--character-set-server=utf8mb4', '--collation-server=utf8mb4_bin', '--innodb-read-io-threads=64', '--innodb-write-io-threads=64', '--innodb-use-native-aio=0', '--innodb-buffer-pool-size=8G', '--innodb-io-capacity=200', '--innodb-io-capacity-max=1000', '--innodb-log-buffer-size=1G', '--tmp-table-size=1G', '--max-heap-table-size=1G']
  * requests_cpu:4
  * requests_memory:16Gi
  * resources_total: 4.0 CPU, 16.0 GiB RAM requested in 1 pods
    * sut: 1 x, 4.0 CPU, 16.0 GiB RAM
  * load_durability: relaxed
  * eval_parameters
    * code:1796559049
* mariadb-1-1-2-1-1 uses docker image mariadb:12.3.3
  * RAM:2164173156352
  * CPU:INTEL(R) XEON(R) PLATINUM 8570
  * Cores:224
  * host:6.8.0-147-generic
  * node:cl-worker36
  * disk:931790
  * datadisk:4482
  * volume_size:1.8T
  * volume_used:910G
  * cpu_list:0-223
  * args:['--max_connections=1500', '--character-set-server=utf8mb4', '--collation-server=utf8mb4_bin', '--innodb-read-io-threads=64', '--innodb-write-io-threads=64', '--innodb-use-native-aio=0', '--innodb-buffer-pool-size=8G', '--innodb-io-capacity=200', '--innodb-io-capacity-max=1000', '--innodb-log-buffer-size=1G', '--tmp-table-size=1G', '--max-heap-table-size=1G']
  * requests_cpu:4
  * requests_memory:16Gi
  * resources_total: 4.0 CPU, 16.0 GiB RAM requested in 1 pods
    * sut: 1 x, 4.0 CPU, 16.0 GiB RAM
  * load_durability: relaxed
  * eval_parameters
    * code:1796559049
* mariadb-1-1-2-1-2 uses docker image mariadb:12.3.3
  * RAM:2164173156352
  * CPU:INTEL(R) XEON(R) PLATINUM 8570
  * Cores:224
  * host:6.8.0-147-generic
  * node:cl-worker36
  * disk:931790
  * datadisk:4482
  * volume_size:1.8T
  * volume_used:910G
  * cpu_list:0-223
  * args:['--max_connections=1500', '--character-set-server=utf8mb4', '--collation-server=utf8mb4_bin', '--innodb-read-io-threads=64', '--innodb-write-io-threads=64', '--innodb-use-native-aio=0', '--innodb-buffer-pool-size=8G', '--innodb-io-capacity=200', '--innodb-io-capacity-max=1000', '--innodb-log-buffer-size=1G', '--tmp-table-size=1G', '--max-heap-table-size=1G']
  * requests_cpu:4
  * requests_memory:16Gi
  * resources_total: 4.0 CPU, 16.0 GiB RAM requested in 1 pods
    * sut: 1 x, 4.0 CPU, 16.0 GiB RAM
  * load_durability: relaxed
  * eval_parameters
    * code:1796559049

### Ingestion
* MariaDB-1: 39 of 39 units ok

### SUT Container Restarts
* bexhoma-sut-mariadb-1-1796559049-6b4466f986-zn799: 0

### Workflow

#### Actual

* DBMS MariaDB-1 - Experiment 1 Client 1: tpcds (1 pods)
* DBMS MariaDB-1 - Experiment 1 Client 2: tpcds (2 pods)

#### Planned

* DBMS MariaDB-1 - Experiment 1 Client 1: tpcds (1 pods)
* DBMS MariaDB-1 - Experiment 1 Client 2: tpcds (2 pods)

### Loading

#### Per Run

| DBMS        |   experiment_run |   SF |   time_load |   time_preload |   time_generate |   time_ingest |   time_postload |   loading_pods |   threads | tenant_id   | type_tenants   |   num_tenants | vol_tenants   |   Throughput [SF/h] | loading_inherited   |
|:------------|-----------------:|-----:|------------:|---------------:|----------------:|--------------:|----------------:|---------------:|----------:|:------------|:---------------|--------------:|:--------------|--------------------:|:--------------------|
| MariaDB-1-1 |                1 |    1 |      166.00 |           5.00 |            1.00 |         63.00 |           84.00 |              8 |         0 |             | None           |             0 | False         |               21.69 | False               |

### Benchmarking

#### Per Connection

| connection        | phase         | job             |   experiment_run |   client |   benchmark_run |   child |   SF |   num_of_queries |   num_of_executions |   time [s] |   Geo Times [s] |   Power@Size [~Q/h] |   Throughput@Size |   tenant_id |
|:------------------|:--------------|:----------------|-----------------:|---------:|----------------:|--------:|-----:|-----------------:|--------------------:|-----------:|----------------:|--------------------:|------------------:|------------:|
| mariadb-1-1-1-1-1 | mariadb-1-1-1 | mariadb-1-1-1-1 |                1 |        1 |               1 |       1 | 1.00 |               99 |                  99 |        295 |            0.64 |             5591.83 |           1208.14 |          -1 |
| mariadb-1-1-2-1-1 | mariadb-1-1-2 | mariadb-1-1-2-1 |                1 |        2 |               1 |       1 | 1.00 |               99 |                  99 |        341 |            0.71 |             5058.85 |           1045.16 |          -1 |
| mariadb-1-1-2-1-2 | mariadb-1-1-2 | mariadb-1-1-2-1 |                1 |        2 |               1 |       2 | 1.00 |               99 |                  99 |        342 |            0.71 |             5063.90 |           1042.11 |          -1 |

#### Per Phase

| DBMS          | phase         |   experiment_run |   client |   benchmark_run |   pod_count |   SF |   num_of_queries |   num_of_executions |   time [s] |   Geo Times [s] |   Power@Size [~Q/h] |   Throughput@Size |   tenant_id |
|:--------------|:--------------|-----------------:|---------:|----------------:|------------:|-----:|-----------------:|--------------------:|-----------:|----------------:|--------------------:|------------------:|------------:|
| mariadb-1-1-1 | mariadb-1-1-1 |                1 |        1 |               1 |           1 | 1.00 |               99 |                  99 |        295 |            0.64 |             5591.83 |           1208.14 |          -1 |
| mariadb-1-1-2 | mariadb-1-1-2 |                1 |        2 |               1 |           2 | 1.00 |              198 |                 198 |        342 |            0.71 |             5061.37 |           2084.21 |          -1 |

#### Query Completion per Phase

| phase         |   pods | TPC-DS Q1   | TPC-DS Q2   | TPC-DS Q3   | TPC-DS Q4   | TPC-DS Q5   | TPC-DS Q6   | TPC-DS Q7   | TPC-DS Q8   | TPC-DS Q9   | TPC-DS Q10   | TPC-DS Q11   | TPC-DS Q12   | TPC-DS Q13   | TPC-DS Q14a+b   | TPC-DS Q15   | TPC-DS Q16   | TPC-DS Q17   | TPC-DS Q18   | TPC-DS Q19   | TPC-DS Q20   | TPC-DS Q21   | TPC-DS Q22   | TPC-DS Q23a+b   | TPC-DS Q24a+b   | TPC-DS Q25   | TPC-DS Q26   | TPC-DS Q27   | TPC-DS Q28   | TPC-DS Q29   | TPC-DS Q30   | TPC-DS Q31   | TPC-DS Q32   | TPC-DS Q33   | TPC-DS Q34   | TPC-DS Q35   | TPC-DS Q36   | TPC-DS Q37   | TPC-DS Q38   | TPC-DS Q39a+b   | TPC-DS Q40   | TPC-DS Q41   | TPC-DS Q42   | TPC-DS Q43   | TPC-DS Q44   | TPC-DS Q45   | TPC-DS Q46   | TPC-DS Q47   | TPC-DS Q48   | TPC-DS Q49   | TPC-DS Q50   | TPC-DS Q51   | TPC-DS Q52   | TPC-DS Q53   | TPC-DS Q54   | TPC-DS Q55   | TPC-DS Q56   | TPC-DS Q57   | TPC-DS Q58   | TPC-DS Q59   | TPC-DS Q60   | TPC-DS Q61   | TPC-DS Q62   | TPC-DS Q63   | TPC-DS Q64   | TPC-DS Q65   | TPC-DS Q66   | TPC-DS Q67   | TPC-DS Q68   | TPC-DS Q69   | TPC-DS Q70   | TPC-DS Q71   | TPC-DS Q72   | TPC-DS Q73   | TPC-DS Q74   | TPC-DS Q75   | TPC-DS Q76   | TPC-DS Q77   | TPC-DS Q78   | TPC-DS Q79   | TPC-DS Q80   | TPC-DS Q81   | TPC-DS Q82   | TPC-DS Q83   | TPC-DS Q84   | TPC-DS Q85   | TPC-DS Q86   | TPC-DS Q87   | TPC-DS Q88   | TPC-DS Q89   | TPC-DS Q90   | TPC-DS Q91   | TPC-DS Q92   | TPC-DS Q93   | TPC-DS Q94   | TPC-DS Q95   | TPC-DS Q96   | TPC-DS Q97   | TPC-DS Q98   | TPC-DS Q99   | complete   |
|:--------------|-------:|:------------|:------------|:------------|:------------|:------------|:------------|:------------|:------------|:------------|:-------------|:-------------|:-------------|:-------------|:----------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:----------------|:----------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:----------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-----------|
| mariadb-1-1-1 |      1 | 1/1         | 1/1         | 1/1         | 1/1         | 1/1         | 1/1         | 1/1         | 1/1         | 1/1         | 1/1          | 1/1          | 1/1          | 1/1          | 1/1             | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1             | 1/1             | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1             | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | yes        |
| mariadb-1-1-2 |      2 | 2/2         | 2/2         | 2/2         | 2/2         | 2/2         | 2/2         | 2/2         | 2/2         | 2/2         | 2/2          | 2/2          | 2/2          | 2/2          | 2/2             | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2             | 2/2             | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2             | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | yes        |

Pods that completed each query, out of the pods the phase ran (`completed/pods`). Counted per phase, so a failure in one phase does not change another phase's row. `complete` = every pod completed every active query.

#### Reset

| phase         | job             |   experiment_run |   client |   benchmark_run |   time_reset | reset_failed   |
|:--------------|:----------------|-----------------:|---------:|----------------:|-------------:|:---------------|
| mariadb-1-1-1 | mariadb-1-1-1-1 |                1 |        1 |               1 |         6.00 |                |
| mariadb-1-1-2 | mariadb-1-1-2-1 |                1 |        2 |               1 |         3.00 |                |

### Latency of Timer Execution [ms]
| Queries       |   mariadb-1-1-1-1-1 |   mariadb-1-1-2-1-1 |   mariadb-1-1-2-1-2 |
|:--------------|--------------------:|--------------------:|--------------------:|
| TPC-DS Q1     |               18.60 |               16.99 |               22.71 |
| TPC-DS Q2     |             3770.42 |             4235.92 |             3963.29 |
| TPC-DS Q3     |                9.18 |               10.59 |                7.97 |
| TPC-DS Q4     |             8497.38 |            10726.06 |            10092.87 |
| TPC-DS Q5     |             6900.22 |             9236.16 |             8948.93 |
| TPC-DS Q6     |              749.72 |              719.12 |              840.40 |
| TPC-DS Q7     |             2600.79 |             3917.49 |             3589.60 |
| TPC-DS Q8     |              300.18 |              279.12 |              329.46 |
| TPC-DS Q9     |             3396.19 |             4320.04 |             3526.93 |
| TPC-DS Q10    |               66.41 |               33.25 |               89.35 |
| TPC-DS Q11    |             6179.25 |             7214.47 |             7066.62 |
| TPC-DS Q12    |              210.09 |              288.91 |              240.43 |
| TPC-DS Q13    |              737.94 |              723.17 |              984.11 |
| TPC-DS Q14a+b |            42387.14 |            42860.69 |            43250.74 |
| TPC-DS Q15    |              119.24 |              121.49 |              122.24 |
| TPC-DS Q16    |             7393.06 |             8796.07 |             8879.82 |
| TPC-DS Q17    |              495.42 |              469.46 |              569.67 |
| TPC-DS Q18    |             1429.70 |             1487.04 |             1477.45 |
| TPC-DS Q19    |              179.43 |              229.10 |              178.62 |
| TPC-DS Q20    |              349.93 |              494.45 |              343.01 |
| TPC-DS Q21    |              900.59 |             1040.28 |              960.87 |
| TPC-DS Q22    |            13282.40 |            16358.50 |            17692.52 |
| TPC-DS Q23a+b |            40849.50 |            46714.37 |            46796.78 |
| TPC-DS Q24a+b |               43.63 |               45.39 |               39.20 |
| TPC-DS Q25    |              119.86 |              143.10 |               92.18 |
| TPC-DS Q26    |              628.89 |              694.73 |              591.10 |
| TPC-DS Q27    |             2453.33 |             3583.06 |             3750.27 |
| TPC-DS Q28    |             2607.52 |             2941.20 |             3011.93 |
| TPC-DS Q29    |               47.63 |               70.04 |               33.61 |
| TPC-DS Q30    |               80.73 |              109.41 |               70.74 |
| TPC-DS Q31    |              981.04 |             1056.53 |              968.18 |
| TPC-DS Q32    |                5.50 |                5.84 |                4.97 |
| TPC-DS Q33    |              125.08 |              108.57 |               92.28 |
| TPC-DS Q34    |             2627.52 |             3298.45 |             3137.54 |
| TPC-DS Q35    |              841.34 |             1098.44 |             1265.16 |
| TPC-DS Q36    |             2145.98 |             3142.13 |             3373.36 |
| TPC-DS Q37    |             2963.34 |             4194.64 |             3956.61 |
| TPC-DS Q38    |             5514.43 |             7441.06 |             7529.71 |
| TPC-DS Q39a+b |              970.86 |             1124.67 |             1110.84 |
| TPC-DS Q40    |              130.56 |              167.62 |              180.40 |
| TPC-DS Q41    |              337.13 |              546.32 |              504.93 |
| TPC-DS Q42    |              162.45 |              183.18 |              158.42 |
| TPC-DS Q43    |              783.81 |              914.51 |              882.42 |
| TPC-DS Q44    |                2.28 |                1.86 |                1.82 |
| TPC-DS Q45    |               94.92 |              101.99 |               85.80 |
| TPC-DS Q46    |             2617.09 |             3396.57 |             3470.53 |
| TPC-DS Q47    |            13035.15 |            10006.25 |            10474.13 |
| TPC-DS Q48    |              868.40 |              880.70 |             1006.02 |
| TPC-DS Q49    |              104.01 |               96.48 |              248.59 |
| TPC-DS Q50    |               21.40 |               20.90 |               28.95 |
| TPC-DS Q51    |             6377.80 |             9002.72 |             8736.96 |
| TPC-DS Q52    |              219.07 |              175.56 |              163.50 |
| TPC-DS Q53    |              106.28 |              122.65 |              101.42 |
| TPC-DS Q54    |              944.17 |              936.02 |              987.19 |
| TPC-DS Q55    |              187.67 |              235.68 |              170.50 |
| TPC-DS Q56    |              145.77 |              139.35 |              138.17 |
| TPC-DS Q57    |             5186.59 |             5227.48 |             5567.01 |
| TPC-DS Q58    |             4337.67 |             5804.48 |             6877.92 |
| TPC-DS Q59    |             7131.19 |             9205.93 |             9073.23 |
| TPC-DS Q60    |              494.38 |              526.85 |              525.20 |
| TPC-DS Q61    |              259.81 |              279.17 |              256.32 |
| TPC-DS Q62    |             1328.11 |             1821.44 |             1558.14 |
| TPC-DS Q63    |              119.12 |              126.35 |              157.60 |
| TPC-DS Q64    |              557.75 |              550.46 |              596.26 |
| TPC-DS Q65    |             4610.91 |             6230.64 |             6165.96 |
| TPC-DS Q66    |              864.03 |              890.13 |             1146.24 |
| TPC-DS Q67    |             5267.60 |             6771.58 |             6545.08 |
| TPC-DS Q68    |             2584.89 |             3000.53 |             3536.79 |
| TPC-DS Q69    |                1.89 |                1.61 |                2.15 |
| TPC-DS Q70    |             6534.72 |             8355.55 |             7558.44 |
| TPC-DS Q71    |              357.78 |              477.93 |              348.49 |
| TPC-DS Q72    |              850.00 |              682.73 |              974.57 |
| TPC-DS Q73    |             2140.25 |             2529.29 |             2236.16 |
| TPC-DS Q74    |             4615.28 |             5022.40 |             5025.75 |
| TPC-DS Q75    |             4661.01 |             4677.61 |             4735.06 |
| TPC-DS Q76    |              357.62 |              422.01 |              460.36 |
| TPC-DS Q77    |             4834.03 |             5890.70 |             5957.80 |
| TPC-DS Q78    |             4881.16 |             4849.02 |             4715.27 |
| TPC-DS Q79    |             2887.50 |             3179.79 |             3267.51 |
| TPC-DS Q80    |              394.54 |              544.51 |              397.58 |
| TPC-DS Q81    |              156.38 |              172.48 |              161.73 |
| TPC-DS Q82    |             3989.09 |             3128.34 |             3089.44 |
| TPC-DS Q83    |              754.91 |              705.87 |              853.84 |
| TPC-DS Q84    |               43.04 |               39.01 |               41.15 |
| TPC-DS Q85    |              137.78 |              110.38 |              115.13 |
| TPC-DS Q86    |              860.97 |              656.26 |             1398.52 |
| TPC-DS Q87    |             6889.22 |             8232.37 |             7560.93 |
| TPC-DS Q88    |            10824.86 |            11614.85 |            12146.55 |
| TPC-DS Q89    |             1073.29 |             1135.92 |             1164.60 |
| TPC-DS Q90    |              134.27 |              351.57 |              243.41 |
| TPC-DS Q91    |               21.97 |               20.65 |               15.37 |
| TPC-DS Q92    |                4.37 |                4.77 |                4.75 |
| TPC-DS Q93    |               34.07 |               32.76 |               33.49 |
| TPC-DS Q94    |              390.85 |              376.05 |              360.37 |
| TPC-DS Q95    |             1115.39 |              576.48 |              628.82 |
| TPC-DS Q96    |              519.86 |              504.67 |              609.05 |
| TPC-DS Q97    |             4236.44 |             4551.10 |             4876.30 |
| TPC-DS Q98    |              692.77 |              979.16 |              909.57 |
| TPC-DS Q99    |             2576.31 |             3028.30 |             2709.52 |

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
* TEST passed: Reset scripts ran without errors

Test successful!
