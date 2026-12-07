## Show Summary

### Workload
TPC-DS Queries SF=1
* Type: tpcds
* Duration: 1754s 
* Code: 1796557199
* This includes the reading queries of TPC-DS.
* This experiment compares run time and resource consumption of TPC-DS queries in different DBMS.
  * TPC-DS (SF=1) data is loaded and benchmark is executed.
  * Query ordering is Q1 - Q99.
  * All instances use the same query parameters.
  * Timeout per query is 1200. A reset script (e.g. CHECKPOINT/VACUUM) runs before each benchmarking round.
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
  * Benchmarking is run as [1, 2] times the number of benchmarking pods.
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
  * disk:979150
  * datadisk:37612
  * volume_size:1.8T
  * volume_used:957G
  * cpu_list:0-223
  * args:['--max_connections=1500', '--character-set-server=utf8mb4', '--collation-server=utf8mb4_bin', '--local-infile=1', '--innodb-redo-log-capacity=32GB', '--innodb-io-capacity=400', '--innodb-io-capacity_max=2000', '--innodb-read-io-threads=8', '--innodb-write-io-threads=8', '--innodb-use-native-aio=0', '--innodb-buffer-pool-size=8G', '--innodb-buffer-pool-instances=8', '--innodb-flush-method=O_DIRECT', '--innodb-flush-neighbors=0', '--skip-log-bin', '--innodb-change-buffer-max-size=50', '--tmpdir=/mysqltmp', '--ssl-ca=/etc/mysql/certs/ca.pem', '--ssl-cert=/etc/mysql/certs/server-cert.pem', '--ssl-key=/etc/mysql/certs/server-key.pem']
  * requests_cpu:4
  * requests_memory:16Gi
  * resources_total: 4.0 CPU, 16.0 GiB RAM requested in 1 pods
    * sut: 1 x, 4.0 CPU, 16.0 GiB RAM
  * load_durability: relaxed
  * eval_parameters
    * code:1796557199
* mysql-1-1-2-1-1 uses docker image mysql:9.7.2
  * RAM:2164173156352
  * CPU:INTEL(R) XEON(R) PLATINUM 8570
  * Cores:224
  * host:6.8.0-147-generic
  * node:cl-worker36
  * disk:970149
  * datadisk:37612
  * volume_size:1.8T
  * volume_used:948G
  * cpu_list:0-223
  * args:['--max_connections=1500', '--character-set-server=utf8mb4', '--collation-server=utf8mb4_bin', '--local-infile=1', '--innodb-redo-log-capacity=32GB', '--innodb-io-capacity=400', '--innodb-io-capacity_max=2000', '--innodb-read-io-threads=8', '--innodb-write-io-threads=8', '--innodb-use-native-aio=0', '--innodb-buffer-pool-size=8G', '--innodb-buffer-pool-instances=8', '--innodb-flush-method=O_DIRECT', '--innodb-flush-neighbors=0', '--skip-log-bin', '--innodb-change-buffer-max-size=50', '--tmpdir=/mysqltmp', '--ssl-ca=/etc/mysql/certs/ca.pem', '--ssl-cert=/etc/mysql/certs/server-cert.pem', '--ssl-key=/etc/mysql/certs/server-key.pem']
  * requests_cpu:4
  * requests_memory:16Gi
  * resources_total: 4.0 CPU, 16.0 GiB RAM requested in 1 pods
    * sut: 1 x, 4.0 CPU, 16.0 GiB RAM
  * load_durability: relaxed
  * eval_parameters
    * code:1796557199
* mysql-1-1-2-1-2 uses docker image mysql:9.7.2
  * RAM:2164173156352
  * CPU:INTEL(R) XEON(R) PLATINUM 8570
  * Cores:224
  * host:6.8.0-147-generic
  * node:cl-worker36
  * disk:970149
  * datadisk:37612
  * volume_size:1.8T
  * volume_used:948G
  * cpu_list:0-223
  * args:['--max_connections=1500', '--character-set-server=utf8mb4', '--collation-server=utf8mb4_bin', '--local-infile=1', '--innodb-redo-log-capacity=32GB', '--innodb-io-capacity=400', '--innodb-io-capacity_max=2000', '--innodb-read-io-threads=8', '--innodb-write-io-threads=8', '--innodb-use-native-aio=0', '--innodb-buffer-pool-size=8G', '--innodb-buffer-pool-instances=8', '--innodb-flush-method=O_DIRECT', '--innodb-flush-neighbors=0', '--skip-log-bin', '--innodb-change-buffer-max-size=50', '--tmpdir=/mysqltmp', '--ssl-ca=/etc/mysql/certs/ca.pem', '--ssl-cert=/etc/mysql/certs/server-cert.pem', '--ssl-key=/etc/mysql/certs/server-key.pem']
  * requests_cpu:4
  * requests_memory:16Gi
  * resources_total: 4.0 CPU, 16.0 GiB RAM requested in 1 pods
    * sut: 1 x, 4.0 CPU, 16.0 GiB RAM
  * load_durability: relaxed
  * eval_parameters
    * code:1796557199

### Ingestion
* MySQL-1: 39 of 39 units ok

### SUT Container Restarts
* bexhoma-sut-mysql-1-1796557199-b9b595857-frqf4: 0

### Workflow

#### Actual

* DBMS MySQL-1 - Experiment 1 Client 1: tpcds (1 pods)
* DBMS MySQL-1 - Experiment 1 Client 2: tpcds (2 pods)

#### Planned

* DBMS MySQL-1 - Experiment 1 Client 1: tpcds (1 pods)
* DBMS MySQL-1 - Experiment 1 Client 2: tpcds (2 pods)

### Loading

#### Per Run

| DBMS      |   experiment_run |   SF |   time_load |   time_preload |   time_generate |   time_ingest |   time_postload |   loading_pods |   threads | tenant_id   | type_tenants   |   num_tenants | vol_tenants   |   Throughput [SF/h] | loading_inherited   |
|:----------|-----------------:|-----:|------------:|---------------:|----------------:|--------------:|----------------:|---------------:|----------:|:------------|:---------------|--------------:|:--------------|--------------------:|:--------------------|
| MySQL-1-1 |                1 |    1 |      200.00 |           4.00 |            1.00 |         61.00 |          125.00 |              8 |         0 |             | None           |             0 | False         |               18.00 | False               |

### Benchmarking

#### Per Connection

| connection      | phase       | job           |   experiment_run |   client |   benchmark_run |   child |   SF |   num_of_queries |   num_of_executions |   time [s] |   Geo Times [s] |   Power@Size [~Q/h] |   Throughput@Size |   tenant_id |
|:----------------|:------------|:--------------|-----------------:|---------:|----------------:|--------:|-----:|-----------------:|--------------------:|-----------:|----------------:|--------------------:|------------------:|------------:|
| mysql-1-1-1-1-1 | mysql-1-1-1 | mysql-1-1-1-1 |                1 |        1 |               1 |       1 | 1.00 |               99 |                  99 |        406 |            0.68 |             5281.24 |            877.83 |          -1 |
| mysql-1-1-2-1-1 | mysql-1-1-2 | mysql-1-1-2-1 |                1 |        2 |               1 |       1 | 1.00 |               99 |                  99 |        445 |            0.69 |             5214.11 |            800.90 |          -1 |
| mysql-1-1-2-1-2 | mysql-1-1-2 | mysql-1-1-2-1 |                1 |        2 |               1 |       2 | 1.00 |               99 |                  99 |        444 |            0.68 |             5267.19 |            802.70 |          -1 |

#### Per Phase

| DBMS        | phase       |   experiment_run |   client |   benchmark_run |   pod_count |   SF |   num_of_queries |   num_of_executions |   time [s] |   Geo Times [s] |   Power@Size [~Q/h] |   Throughput@Size |   tenant_id |
|:------------|:------------|-----------------:|---------:|----------------:|------------:|-----:|-----------------:|--------------------:|-----------:|----------------:|--------------------:|------------------:|------------:|
| mysql-1-1-1 | mysql-1-1-1 |                1 |        1 |               1 |           1 | 1.00 |               99 |                  99 |        406 |            0.68 |             5281.24 |            877.83 |          -1 |
| mysql-1-1-2 | mysql-1-1-2 |                1 |        2 |               1 |           2 | 1.00 |              198 |                 198 |        445 |            0.69 |             5240.58 |           1601.80 |          -1 |

#### Query Completion per Phase

| phase       |   pods | TPC-DS Q1   | TPC-DS Q2   | TPC-DS Q3   | TPC-DS Q4   | TPC-DS Q5   | TPC-DS Q6   | TPC-DS Q7   | TPC-DS Q8   | TPC-DS Q9   | TPC-DS Q10   | TPC-DS Q11   | TPC-DS Q12   | TPC-DS Q13   | TPC-DS Q14a+b   | TPC-DS Q15   | TPC-DS Q16   | TPC-DS Q17   | TPC-DS Q18   | TPC-DS Q19   | TPC-DS Q20   | TPC-DS Q21   | TPC-DS Q22   | TPC-DS Q23a+b   | TPC-DS Q24a+b   | TPC-DS Q25   | TPC-DS Q26   | TPC-DS Q27   | TPC-DS Q28   | TPC-DS Q29   | TPC-DS Q30   | TPC-DS Q31   | TPC-DS Q32   | TPC-DS Q33   | TPC-DS Q34   | TPC-DS Q35   | TPC-DS Q36   | TPC-DS Q37   | TPC-DS Q38   | TPC-DS Q39a+b   | TPC-DS Q40   | TPC-DS Q41   | TPC-DS Q42   | TPC-DS Q43   | TPC-DS Q44   | TPC-DS Q45   | TPC-DS Q46   | TPC-DS Q47   | TPC-DS Q48   | TPC-DS Q49   | TPC-DS Q50   | TPC-DS Q51   | TPC-DS Q52   | TPC-DS Q53   | TPC-DS Q54   | TPC-DS Q55   | TPC-DS Q56   | TPC-DS Q57   | TPC-DS Q58   | TPC-DS Q59   | TPC-DS Q60   | TPC-DS Q61   | TPC-DS Q62   | TPC-DS Q63   | TPC-DS Q64   | TPC-DS Q65   | TPC-DS Q66   | TPC-DS Q67   | TPC-DS Q68   | TPC-DS Q69   | TPC-DS Q70   | TPC-DS Q71   | TPC-DS Q72   | TPC-DS Q73   | TPC-DS Q74   | TPC-DS Q75   | TPC-DS Q76   | TPC-DS Q77   | TPC-DS Q78   | TPC-DS Q79   | TPC-DS Q80   | TPC-DS Q81   | TPC-DS Q82   | TPC-DS Q83   | TPC-DS Q84   | TPC-DS Q85   | TPC-DS Q86   | TPC-DS Q87   | TPC-DS Q88   | TPC-DS Q89   | TPC-DS Q90   | TPC-DS Q91   | TPC-DS Q92   | TPC-DS Q93   | TPC-DS Q94   | TPC-DS Q95   | TPC-DS Q96   | TPC-DS Q97   | TPC-DS Q98   | TPC-DS Q99   | complete   |
|:------------|-------:|:------------|:------------|:------------|:------------|:------------|:------------|:------------|:------------|:------------|:-------------|:-------------|:-------------|:-------------|:----------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:----------------|:----------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:----------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-----------|
| mysql-1-1-1 |      1 | 1/1         | 1/1         | 1/1         | 1/1         | 1/1         | 1/1         | 1/1         | 1/1         | 1/1         | 1/1          | 1/1          | 1/1          | 1/1          | 1/1             | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1             | 1/1             | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1             | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | yes        |
| mysql-1-1-2 |      2 | 2/2         | 2/2         | 2/2         | 2/2         | 2/2         | 2/2         | 2/2         | 2/2         | 2/2         | 2/2          | 2/2          | 2/2          | 2/2          | 2/2             | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2             | 2/2             | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2             | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | yes        |

Pods that completed each query, out of the pods the phase ran (`completed/pods`). Counted per phase, so a failure in one phase does not change another phase's row. `complete` = every pod completed every active query.

#### Reset

| phase       | job           |   experiment_run |   client |   benchmark_run |   time_reset | reset_failed   |
|:------------|:--------------|-----------------:|---------:|----------------:|-------------:|:---------------|
| mysql-1-1-1 | mysql-1-1-1-1 |                1 |        1 |               1 |       187.00 |                |
| mysql-1-1-2 | mysql-1-1-2-1 |                1 |        2 |               1 |         5.00 |                |

### Latency of Timer Execution [ms]
| Queries       |   mysql-1-1-1-1-1 |   mysql-1-1-2-1-1 |   mysql-1-1-2-1-2 |
|:--------------|------------------:|------------------:|------------------:|
| TPC-DS Q1     |             83.53 |             81.75 |             84.62 |
| TPC-DS Q2     |           3785.23 |           4148.35 |           4242.64 |
| TPC-DS Q3     |             13.58 |             10.92 |              9.34 |
| TPC-DS Q4     |          47124.14 |          45957.49 |          45012.36 |
| TPC-DS Q5     |          15535.35 |          15925.75 |          16221.90 |
| TPC-DS Q6     |            859.66 |            965.45 |            984.84 |
| TPC-DS Q7     |           1759.64 |            422.78 |            529.28 |
| TPC-DS Q8     |            313.47 |            260.44 |            289.11 |
| TPC-DS Q9     |           3856.82 |           3594.12 |           3591.41 |
| TPC-DS Q10    |            428.66 |             54.97 |             58.13 |
| TPC-DS Q11    |          27180.74 |          29222.00 |          29385.82 |
| TPC-DS Q12    |            239.29 |            288.61 |            290.44 |
| TPC-DS Q13    |           1573.84 |            594.56 |            650.98 |
| TPC-DS Q14a+b |          41842.38 |          46703.85 |          46770.52 |
| TPC-DS Q15    |            183.95 |            163.43 |            140.64 |
| TPC-DS Q16    |             68.02 |             18.32 |             18.82 |
| TPC-DS Q17    |            909.07 |            435.47 |            415.96 |
| TPC-DS Q18    |           1279.76 |            715.93 |            666.47 |
| TPC-DS Q19    |            293.10 |            383.93 |            383.96 |
| TPC-DS Q20    |            426.44 |            625.09 |            624.93 |
| TPC-DS Q21    |           1371.04 |           2245.76 |           2245.53 |
| TPC-DS Q22    |           6901.94 |           6724.12 |           6543.83 |
| TPC-DS Q23a+b |          40689.84 |          44835.16 |          44994.29 |
| TPC-DS Q24a+b |              5.45 |              4.58 |              6.18 |
| TPC-DS Q25    |            270.57 |            182.81 |            196.93 |
| TPC-DS Q26    |            426.29 |            487.83 |            488.06 |
| TPC-DS Q27    |            435.76 |            482.01 |            483.09 |
| TPC-DS Q28    |           3076.68 |           2733.08 |           2920.78 |
| TPC-DS Q29    |             74.92 |             57.21 |             50.67 |
| TPC-DS Q30    |             63.69 |             60.92 |             55.07 |
| TPC-DS Q31    |           9558.97 |          11571.76 |          10835.45 |
| TPC-DS Q32    |            141.85 |            113.14 |            114.24 |
| TPC-DS Q33    |            533.07 |            623.66 |            631.34 |
| TPC-DS Q34    |            969.51 |            862.62 |            908.56 |
| TPC-DS Q35    |          12232.99 |          13034.50 |          13206.49 |
| TPC-DS Q36    |           2833.10 |           2963.83 |           2966.18 |
| TPC-DS Q37    |              7.45 |              6.86 |              6.98 |
| TPC-DS Q38    |           7216.14 |           7638.03 |           7629.24 |
| TPC-DS Q39a+b |           1070.46 |           1214.49 |           1222.29 |
| TPC-DS Q40    |            129.23 |            782.08 |            775.79 |
| TPC-DS Q41    |           1052.76 |           1029.93 |           1041.56 |
| TPC-DS Q42    |             17.65 |             19.78 |             18.70 |
| TPC-DS Q43    |           7095.54 |           7684.05 |           7695.93 |
| TPC-DS Q44    |              5.69 |              2.91 |              3.04 |
| TPC-DS Q45    |            132.12 |            110.02 |            101.85 |
| TPC-DS Q46    |           1010.24 |           1104.69 |           1084.55 |
| TPC-DS Q47    |           8274.98 |           8833.30 |           8885.10 |
| TPC-DS Q48    |            822.08 |            981.52 |            954.84 |
| TPC-DS Q49    |            120.05 |            103.28 |             98.19 |
| TPC-DS Q50    |             29.67 |             29.28 |             29.44 |
| TPC-DS Q51    |           7141.06 |           8339.10 |           8378.32 |
| TPC-DS Q52    |             18.64 |             20.16 |             17.78 |
| TPC-DS Q53    |            166.37 |            212.78 |            211.46 |
| TPC-DS Q54    |           2540.50 |           3222.83 |           3338.20 |
| TPC-DS Q55    |              9.25 |             10.21 |              8.09 |
| TPC-DS Q56    |            191.52 |            232.97 |            176.08 |
| TPC-DS Q57    |           4104.98 |           4403.82 |           4334.81 |
| TPC-DS Q58    |           5068.57 |           7764.04 |           7764.25 |
| TPC-DS Q59    |           4622.28 |           5006.53 |           5123.02 |
| TPC-DS Q60    |            359.90 |            329.30 |            307.60 |
| TPC-DS Q61    |              2.68 |              2.02 |              1.86 |
| TPC-DS Q62    |           2555.61 |           2614.64 |           2576.37 |
| TPC-DS Q63    |            195.89 |            222.42 |            223.19 |
| TPC-DS Q64    |            366.32 |            416.39 |            417.22 |
| TPC-DS Q65    |           5486.92 |           7035.00 |           6989.17 |
| TPC-DS Q66    |           2046.59 |           2011.74 |           2056.73 |
| TPC-DS Q67    |           7556.73 |           8257.31 |           8235.32 |
| TPC-DS Q68    |            268.43 |            417.16 |            417.23 |
| TPC-DS Q69    |            387.02 |            522.99 |            522.88 |
| TPC-DS Q70    |           9309.84 |          13062.61 |          13059.67 |
| TPC-DS Q71    |            400.87 |            591.70 |            589.49 |
| TPC-DS Q72    |           9226.43 |          14873.56 |          14874.15 |
| TPC-DS Q73    |           1005.10 |           1281.34 |           1281.33 |
| TPC-DS Q74    |           5692.97 |           7343.57 |           7342.78 |
| TPC-DS Q75    |           1875.55 |           1988.75 |           1985.55 |
| TPC-DS Q76    |            465.79 |            507.63 |            505.02 |
| TPC-DS Q77    |           7475.55 |           9170.86 |           9173.70 |
| TPC-DS Q78    |          14107.44 |          15158.73 |          15171.48 |
| TPC-DS Q79    |           4062.60 |           5350.82 |           5350.88 |
| TPC-DS Q80    |           9260.81 |          10092.17 |          10094.00 |
| TPC-DS Q81    |           1889.29 |           1959.87 |           2131.24 |
| TPC-DS Q82    |             11.62 |             10.89 |             10.82 |
| TPC-DS Q83    |            644.49 |            730.66 |            729.18 |
| TPC-DS Q84    |             55.60 |             51.29 |             42.03 |
| TPC-DS Q85    |             75.63 |             76.43 |             72.84 |
| TPC-DS Q86    |           1015.93 |           1101.11 |           1083.93 |
| TPC-DS Q87    |           6030.95 |           8119.15 |           8049.70 |
| TPC-DS Q88    |           1876.69 |           1970.98 |           1896.79 |
| TPC-DS Q89    |             91.02 |            102.80 |            101.92 |
| TPC-DS Q90    |            293.82 |            442.10 |            441.10 |
| TPC-DS Q91    |             12.29 |             13.82 |             12.44 |
| TPC-DS Q92    |             24.94 |             24.19 |             24.90 |
| TPC-DS Q93    |             36.45 |             34.77 |             33.23 |
| TPC-DS Q94    |            406.46 |            403.96 |            389.99 |
| TPC-DS Q95    |           3453.19 |           3218.75 |           3191.49 |
| TPC-DS Q96    |            133.87 |            135.63 |            124.74 |
| TPC-DS Q97    |           7075.79 |           7780.72 |           7606.65 |
| TPC-DS Q98    |            881.91 |           1059.61 |           1096.43 |
| TPC-DS Q99    |          10447.79 |          12101.32 |          12118.89 |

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
