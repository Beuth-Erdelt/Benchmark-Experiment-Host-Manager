## Show Summary

### Workload
TPC-DS Queries SF=3
* Type: tpcds
* Duration: 4203s 
* Code: 1796935941
* This includes the reading queries of TPC-DS.
* This experiment compares run time and resource consumption of TPC-DS queries in different DBMS.
  * TPC-DS (SF=3) data is loaded and benchmark is executed.
  * Query ordering is Q1 - Q99.
  * All instances use the same query parameters.
  * Timeout per query is 1200.
  * Data transfer volume per query is also measured.
  * Import sets indexes and constraints after loading and recomputes statistics.
  * Load durability is relaxed (-xld; restored after the load).
  * Experiment uses bexhoma version 0.13.6.
  * System metrics are monitored by a cluster-wide installation for the SUT.
  * Experiment is limited to DBMS ['MySQL'].
  * Import is handled by 8 processes (pods).
  * Loading is fixed to cl-worker38.
  * Benchmarking is fixed to cl-worker38.
  * SUT is fixed to cl-worker36.
  * Database is persisted to disk of type nvme and size 150Gi. Persistent storage is removed at experiment start.
  * Loading is tested with [8] threads, split into [8] pods.
  * Benchmarking is tested with [1] threads, split into [1] pods.
  * Benchmarking is run as [1, 2] times the number of benchmarking pods.
  * Experiment is run once.
  * Maximum DBMS across the whole cluster is 10.
  * Loading of a configuration is aborted when its SUT and loading pods stay idle (below 0.05 CPUs) for 15 minutes.
  * Deployment parameter overrides: [({'kind': 'deployment', 'workload': 'bexhoma-deployment-mysql', 'config': '', 'container': 'dbms', 'param': 'innodb_buffer_pool_size', 'target': 'container'}, '32G'), ({'kind': 'deployment', 'workload': 'bexhoma-deployment-mysql', 'config': '', 'volume': 'mysqltmp', 'field': 'sizeLimit', 'target': 'volume'}, '72Gi'), ({'kind': 'deployment', 'workload': 'bexhoma-deployment-mysql', 'config': '', 'container': 'dbms', 'param': 'sort_buffer_size', 'target': 'container'}, '32M'), ({'kind': 'deployment', 'workload': 'bexhoma-deployment-mysql', 'config': '', 'container': 'dbms', 'param': 'join_buffer_size', 'target': 'container'}, '64M'), ({'kind': 'deployment', 'workload': 'bexhoma-deployment-mysql', 'config': '', 'container': 'dbms', 'param': 'tmp_table_size', 'target': 'container'}, '1G'), ({'kind': 'deployment', 'workload': 'bexhoma-deployment-mysql', 'config': '', 'container': 'dbms', 'param': 'max_heap_table_size', 'target': 'container'}, '1G'), ({'kind': 'deployment', 'workload': 'bexhoma-deployment-mysql', 'config': '', 'container': 'dbms', 'param': 'temptable_max_ram', 'target': 'container'}, '4G')].
  * SUT requests 4 CPU and 128Gi RAM. RAM limit is 128Gi.

### Connections
* mysql-1-1-1-1-1 uses docker image mysql:9.7.2
  * RAM:2164173156352
  * CPU:INTEL(R) XEON(R) PLATINUM 8570
  * Cores:224
  * host:6.8.0-147-generic
  * node:cl-worker36
  * disk:1112323
  * datadisk:45119
  * volume_size:147G
  * volume_used:45G
  * cpu_list:0-223
  * args:['--max_connections=1500', '--character-set-server=utf8mb4', '--collation-server=utf8mb4_bin', '--local-infile=1', '--innodb-redo-log-capacity=32GB', '--innodb-io-capacity=400', '--innodb-io-capacity_max=2000', '--innodb-read-io-threads=8', '--innodb-write-io-threads=8', '--innodb-use-native-aio=0', '--innodb-buffer-pool-size=32G', '--innodb-buffer-pool-instances=8', '--innodb-flush-method=O_DIRECT', '--innodb-flush-neighbors=0', '--skip-log-bin', '--innodb-change-buffer-max-size=50', '--tmpdir=/mysqltmp', '--ssl-ca=/etc/mysql/certs/ca.pem', '--ssl-cert=/etc/mysql/certs/server-cert.pem', '--ssl-key=/etc/mysql/certs/server-key.pem', '--sort_buffer_size=32M', '--join_buffer_size=64M', '--tmp_table_size=1G', '--max_heap_table_size=1G', '--temptable_max_ram=4G']
  * requests_cpu:4
  * requests_memory:128Gi
  * limits_memory:128Gi
  * resources_total: 4.0 CPU, 128.0 GiB RAM requested in 1 pods
    * sut: 1 x, 4.0 CPU, 128.0 GiB RAM
  * load_durability: relaxed
  * eval_parameters
    * code:1796935941
* mysql-1-1-2-1-1 uses docker image mysql:9.7.2
  * RAM:2164173156352
  * CPU:INTEL(R) XEON(R) PLATINUM 8570
  * Cores:224
  * host:6.8.0-147-generic
  * node:cl-worker36
  * disk:1125843
  * datadisk:45119
  * volume_size:147G
  * volume_used:45G
  * cpu_list:0-223
  * args:['--max_connections=1500', '--character-set-server=utf8mb4', '--collation-server=utf8mb4_bin', '--local-infile=1', '--innodb-redo-log-capacity=32GB', '--innodb-io-capacity=400', '--innodb-io-capacity_max=2000', '--innodb-read-io-threads=8', '--innodb-write-io-threads=8', '--innodb-use-native-aio=0', '--innodb-buffer-pool-size=32G', '--innodb-buffer-pool-instances=8', '--innodb-flush-method=O_DIRECT', '--innodb-flush-neighbors=0', '--skip-log-bin', '--innodb-change-buffer-max-size=50', '--tmpdir=/mysqltmp', '--ssl-ca=/etc/mysql/certs/ca.pem', '--ssl-cert=/etc/mysql/certs/server-cert.pem', '--ssl-key=/etc/mysql/certs/server-key.pem', '--sort_buffer_size=32M', '--join_buffer_size=64M', '--tmp_table_size=1G', '--max_heap_table_size=1G', '--temptable_max_ram=4G']
  * requests_cpu:4
  * requests_memory:128Gi
  * limits_memory:128Gi
  * resources_total: 4.0 CPU, 128.0 GiB RAM requested in 1 pods
    * sut: 1 x, 4.0 CPU, 128.0 GiB RAM
  * load_durability: relaxed
  * eval_parameters
    * code:1796935941
* mysql-1-1-2-1-2 uses docker image mysql:9.7.2
  * RAM:2164173156352
  * CPU:INTEL(R) XEON(R) PLATINUM 8570
  * Cores:224
  * host:6.8.0-147-generic
  * node:cl-worker36
  * disk:1125843
  * datadisk:45119
  * volume_size:147G
  * volume_used:45G
  * cpu_list:0-223
  * args:['--max_connections=1500', '--character-set-server=utf8mb4', '--collation-server=utf8mb4_bin', '--local-infile=1', '--innodb-redo-log-capacity=32GB', '--innodb-io-capacity=400', '--innodb-io-capacity_max=2000', '--innodb-read-io-threads=8', '--innodb-write-io-threads=8', '--innodb-use-native-aio=0', '--innodb-buffer-pool-size=32G', '--innodb-buffer-pool-instances=8', '--innodb-flush-method=O_DIRECT', '--innodb-flush-neighbors=0', '--skip-log-bin', '--innodb-change-buffer-max-size=50', '--tmpdir=/mysqltmp', '--ssl-ca=/etc/mysql/certs/ca.pem', '--ssl-cert=/etc/mysql/certs/server-cert.pem', '--ssl-key=/etc/mysql/certs/server-key.pem', '--sort_buffer_size=32M', '--join_buffer_size=64M', '--tmp_table_size=1G', '--max_heap_table_size=1G', '--temptable_max_ram=4G']
  * requests_cpu:4
  * requests_memory:128Gi
  * limits_memory:128Gi
  * resources_total: 4.0 CPU, 128.0 GiB RAM requested in 1 pods
    * sut: 1 x, 4.0 CPU, 128.0 GiB RAM
  * load_durability: relaxed
  * eval_parameters
    * code:1796935941

### Ingestion
* MySQL-1: 39 of 39 units ok

### SUT Container Restarts
* bexhoma-sut-mysql-1-1796935941-7999f7c7c6-qmnnm: 0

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
| MySQL-1-1 |                1 |    3 |      918.00 |           3.00 |            0.00 |        184.00 |          722.00 |              8 |         0 |             | None           |             0 | False         |               11.76 | False               |

### Benchmarking

#### Per Connection

| connection      | phase       | job           |   experiment_run |   client |   benchmark_run |   child |   SF |   num_of_queries |   num_of_executions |   time [s] |   Geo Times [s] |   Power@Size [~Q/h] |   Throughput@Size |   tenant_id |
|:----------------|:------------|:--------------|-----------------:|---------:|----------------:|--------:|-----:|-----------------:|--------------------:|-----------:|----------------:|--------------------:|------------------:|------------:|
| mysql-1-1-1-1-1 | mysql-1-1-1 | mysql-1-1-1-1 |                1 |        1 |               1 |       1 | 3.00 |               99 |                  99 |       1354 |            2.62 |             4158.33 |            789.66 |          -1 |
| mysql-1-1-2-1-1 | mysql-1-1-2 | mysql-1-1-2-1 |                1 |        2 |               1 |       1 | 3.00 |               99 |                  99 |       1480 |            2.32 |             4695.41 |            722.43 |          -1 |
| mysql-1-1-2-1-2 | mysql-1-1-2 | mysql-1-1-2-1 |                1 |        2 |               1 |       2 | 3.00 |               99 |                  99 |       1486 |            2.33 |             4667.71 |            719.52 |          -1 |

#### Per Phase

| DBMS        | phase       |   experiment_run |   client |   benchmark_run |   pod_count |   SF |   num_of_queries |   num_of_executions |   time [s] |   Geo Times [s] |   Power@Size [~Q/h] |   Throughput@Size |   tenant_id |
|:------------|:------------|-----------------:|---------:|----------------:|------------:|-----:|-----------------:|--------------------:|-----------:|----------------:|--------------------:|------------------:|------------:|
| mysql-1-1-1 | mysql-1-1-1 |                1 |        1 |               1 |           1 | 3.00 |               99 |                  99 |       1354 |            2.62 |             4158.33 |            789.66 |          -1 |
| mysql-1-1-2 | mysql-1-1-2 |                1 |        2 |               1 |           2 | 3.00 |              198 |                 198 |       1486 |            2.32 |             4681.54 |           1439.03 |          -1 |

#### Query Completion per Phase

| phase       |   pods | TPC-DS Q1   | TPC-DS Q2   | TPC-DS Q3   | TPC-DS Q4   | TPC-DS Q5   | TPC-DS Q6   | TPC-DS Q7   | TPC-DS Q8   | TPC-DS Q9   | TPC-DS Q10   | TPC-DS Q11   | TPC-DS Q12   | TPC-DS Q13   | TPC-DS Q14a+b   | TPC-DS Q15   | TPC-DS Q16   | TPC-DS Q17   | TPC-DS Q18   | TPC-DS Q19   | TPC-DS Q20   | TPC-DS Q21   | TPC-DS Q22   | TPC-DS Q23a+b   | TPC-DS Q24a+b   | TPC-DS Q25   | TPC-DS Q26   | TPC-DS Q27   | TPC-DS Q28   | TPC-DS Q29   | TPC-DS Q30   | TPC-DS Q31   | TPC-DS Q32   | TPC-DS Q33   | TPC-DS Q34   | TPC-DS Q35   | TPC-DS Q36   | TPC-DS Q37   | TPC-DS Q38   | TPC-DS Q39a+b   | TPC-DS Q40   | TPC-DS Q41   | TPC-DS Q42   | TPC-DS Q43   | TPC-DS Q44   | TPC-DS Q45   | TPC-DS Q46   | TPC-DS Q47   | TPC-DS Q48   | TPC-DS Q49   | TPC-DS Q50   | TPC-DS Q51   | TPC-DS Q52   | TPC-DS Q53   | TPC-DS Q54   | TPC-DS Q55   | TPC-DS Q56   | TPC-DS Q57   | TPC-DS Q58   | TPC-DS Q59   | TPC-DS Q60   | TPC-DS Q61   | TPC-DS Q62   | TPC-DS Q63   | TPC-DS Q64   | TPC-DS Q65   | TPC-DS Q66   | TPC-DS Q67   | TPC-DS Q68   | TPC-DS Q69   | TPC-DS Q70   | TPC-DS Q71   | TPC-DS Q72   | TPC-DS Q73   | TPC-DS Q74   | TPC-DS Q75   | TPC-DS Q76   | TPC-DS Q77   | TPC-DS Q78   | TPC-DS Q79   | TPC-DS Q80   | TPC-DS Q81   | TPC-DS Q82   | TPC-DS Q83   | TPC-DS Q84   | TPC-DS Q85   | TPC-DS Q86   | TPC-DS Q87   | TPC-DS Q88   | TPC-DS Q89   | TPC-DS Q90   | TPC-DS Q91   | TPC-DS Q92   | TPC-DS Q93   | TPC-DS Q94   | TPC-DS Q95   | TPC-DS Q96   | TPC-DS Q97   | TPC-DS Q98   | TPC-DS Q99   | complete   |
|:------------|-------:|:------------|:------------|:------------|:------------|:------------|:------------|:------------|:------------|:------------|:-------------|:-------------|:-------------|:-------------|:----------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:----------------|:----------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:----------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-----------|
| mysql-1-1-1 |      1 | 1/1         | 1/1         | 1/1         | 1/1         | 1/1         | 1/1         | 1/1         | 1/1         | 1/1         | 1/1          | 1/1          | 1/1          | 1/1          | 1/1             | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1             | 1/1             | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1             | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | yes        |
| mysql-1-1-2 |      2 | 2/2         | 2/2         | 2/2         | 2/2         | 2/2         | 2/2         | 2/2         | 2/2         | 2/2         | 2/2          | 2/2          | 2/2          | 2/2          | 2/2             | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2             | 2/2             | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2             | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | yes        |

Pods that completed each query, out of the pods the phase ran (`completed/pods`). Counted per phase, so a failure in one phase does not change another phase's row. `complete` = every pod completed every active query.

### Latency of Timer Execution [ms]
| Queries       |   mysql-1-1-1-1-1 |   mysql-1-1-2-1-1 |   mysql-1-1-2-1-2 |
|:--------------|------------------:|------------------:|------------------:|
| TPC-DS Q1     |             90.79 |            124.84 |             94.67 |
| TPC-DS Q2     |           9497.40 |          10820.98 |          11371.30 |
| TPC-DS Q3     |             15.46 |             20.38 |             12.42 |
| TPC-DS Q4     |         110598.74 |         117001.90 |         115413.22 |
| TPC-DS Q5     |          31310.15 |          35960.41 |          36017.34 |
| TPC-DS Q6     |           3108.26 |           3281.82 |           3299.74 |
| TPC-DS Q7     |           6249.74 |            940.56 |           1139.50 |
| TPC-DS Q8     |           1293.91 |           1074.47 |           1061.17 |
| TPC-DS Q9     |          12936.28 |          12310.73 |          12212.10 |
| TPC-DS Q10    |           1553.85 |            114.84 |            139.18 |
| TPC-DS Q11    |          66319.93 |          77929.03 |          78683.64 |
| TPC-DS Q12    |            873.28 |            767.54 |            821.78 |
| TPC-DS Q13    |          13221.38 |           5909.08 |           5630.68 |
| TPC-DS Q14a+b |         152780.66 |         176904.35 |         177739.43 |
| TPC-DS Q15    |            695.33 |            489.24 |            524.29 |
| TPC-DS Q16    |           4070.32 |           1064.64 |            962.76 |
| TPC-DS Q17    |           1676.48 |           1635.00 |           1496.60 |
| TPC-DS Q18    |           5002.45 |           1486.56 |           1414.34 |
| TPC-DS Q19    |           1036.65 |            933.28 |            979.05 |
| TPC-DS Q20    |           1565.68 |           1551.56 |           1513.70 |
| TPC-DS Q21    |          87692.67 |          79042.48 |          78037.48 |
| TPC-DS Q22    |          16168.70 |          14770.17 |          14769.45 |
| TPC-DS Q23a+b |         117675.14 |         127284.23 |         128104.51 |
| TPC-DS Q24a+b |          11778.30 |          15268.71 |          15092.88 |
| TPC-DS Q25    |            319.45 |            273.69 |            241.35 |
| TPC-DS Q26    |            842.77 |            721.21 |            552.96 |
| TPC-DS Q27    |            851.04 |            753.91 |            693.85 |
| TPC-DS Q28    |           8622.93 |           8959.43 |           8969.67 |
| TPC-DS Q29    |            277.13 |            191.32 |            189.34 |
| TPC-DS Q30    |           4556.76 |           4307.08 |           4467.02 |
| TPC-DS Q31    |          32570.93 |          34557.62 |          34601.04 |
| TPC-DS Q32    |            266.18 |            279.06 |            258.83 |
| TPC-DS Q33    |           2008.44 |           1707.84 |           1735.38 |
| TPC-DS Q34    |           4183.41 |           3169.85 |           3163.92 |
| TPC-DS Q35    |          68591.26 |          84748.88 |          88152.13 |
| TPC-DS Q36    |          17345.73 |          20954.11 |          19678.37 |
| TPC-DS Q37    |             28.71 |             13.90 |             13.44 |
| TPC-DS Q38    |          21099.95 |          23108.01 |          22923.40 |
| TPC-DS Q39a+b |           4501.25 |           4305.82 |           4046.87 |
| TPC-DS Q40    |            664.40 |            627.64 |            619.04 |
| TPC-DS Q41    |           5046.74 |           4640.25 |           4670.93 |
| TPC-DS Q42    |            256.05 |             39.49 |             40.45 |
| TPC-DS Q43    |              2.19 |              1.64 |              2.08 |
| TPC-DS Q44    |           2843.04 |           1682.74 |           2088.19 |
| TPC-DS Q45    |            426.83 |            324.41 |            343.57 |
| TPC-DS Q46    |           3450.53 |           3890.88 |           3753.63 |
| TPC-DS Q47    |          18008.81 |          20815.25 |          21171.34 |
| TPC-DS Q48    |           4180.33 |           4071.57 |           3630.30 |
| TPC-DS Q49    |            442.34 |            365.46 |            309.83 |
| TPC-DS Q50    |            123.59 |             97.21 |             86.70 |
| TPC-DS Q51    |          18885.47 |          22144.38 |          21591.77 |
| TPC-DS Q52    |             47.62 |             56.47 |             41.98 |
| TPC-DS Q53    |            604.42 |            591.06 |           1108.68 |
| TPC-DS Q54    |           8355.79 |          13022.92 |          13223.36 |
| TPC-DS Q55    |             38.39 |             44.44 |             41.20 |
| TPC-DS Q56    |            830.37 |            700.72 |            631.23 |
| TPC-DS Q57    |          10044.18 |          13577.82 |          12405.93 |
| TPC-DS Q58    |          17153.47 |          33237.51 |          31861.70 |
| TPC-DS Q59    |          17750.15 |          24042.86 |          22875.02 |
| TPC-DS Q60    |           1333.24 |           1087.32 |           1007.79 |
| TPC-DS Q61    |              2.20 |              2.65 |              2.88 |
| TPC-DS Q62    |          10595.17 |          11716.39 |          11099.13 |
| TPC-DS Q63    |            561.06 |            614.38 |            793.44 |
| TPC-DS Q64    |           1198.46 |           1065.03 |           1100.83 |
| TPC-DS Q65    |          21054.68 |          38249.01 |          39192.99 |
| TPC-DS Q66    |          12286.80 |          14241.67 |          14302.95 |
| TPC-DS Q67    |          22224.44 |          32384.73 |          33579.84 |
| TPC-DS Q68    |           1118.58 |            827.08 |           1070.14 |
| TPC-DS Q69    |           1661.67 |           1587.10 |           1744.72 |
| TPC-DS Q70    |          44684.92 |          51043.67 |          52018.53 |
| TPC-DS Q71    |           1770.13 |           1250.65 |           1232.74 |
| TPC-DS Q72    |          51511.66 |          53292.96 |          53238.64 |
| TPC-DS Q73    |           5414.71 |           3717.76 |           4332.58 |
| TPC-DS Q74    |          21836.48 |          20294.67 |          19879.90 |
| TPC-DS Q75    |           5619.94 |           4848.68 |           5119.46 |
| TPC-DS Q76    |           2385.56 |           1545.11 |           1473.54 |
| TPC-DS Q77    |          32052.18 |          43467.30 |          44493.13 |
| TPC-DS Q78    |          41379.18 |          43082.80 |          40421.96 |
| TPC-DS Q79    |           3322.87 |           3020.71 |           3302.95 |
| TPC-DS Q80    |          22561.42 |          14817.28 |          14639.74 |
| TPC-DS Q81    |          22921.86 |          20362.17 |          21207.30 |
| TPC-DS Q82    |             32.88 |             26.95 |             26.39 |
| TPC-DS Q83    |           2015.06 |           1659.61 |           3490.69 |
| TPC-DS Q84    |            188.69 |             90.93 |            117.57 |
| TPC-DS Q85    |            340.14 |            249.25 |            201.45 |
| TPC-DS Q86    |           3192.09 |           4726.77 |           4335.00 |
| TPC-DS Q87    |          19944.65 |          22972.55 |          25126.62 |
| TPC-DS Q88    |           9887.53 |           7854.64 |           8194.00 |
| TPC-DS Q89    |            533.64 |            449.88 |            481.92 |
| TPC-DS Q90    |           1254.04 |           1004.02 |           1043.74 |
| TPC-DS Q91    |             56.23 |             35.94 |             44.63 |
| TPC-DS Q92    |            288.71 |            301.79 |            313.44 |
| TPC-DS Q93    |            164.37 |            158.54 |            108.50 |
| TPC-DS Q94    |           1394.94 |           1034.05 |           1151.78 |
| TPC-DS Q95    |          10782.12 |          10412.69 |          11182.32 |
| TPC-DS Q96    |            405.87 |            428.37 |            440.08 |
| TPC-DS Q97    |          14522.66 |          16297.64 |          20769.97 |
| TPC-DS Q98    |           2505.06 |           5845.54 |           4307.73 |
| TPC-DS Q99    |          17810.90 |          16877.52 |          14072.77 |

### Errors (failed queries)

No errors

### Warnings (result mismatch)

No warnings

### Monitoring

### Loading phase: SUT deployment

| DBMS          |   CPU [CPUs] |   Max CPU |   Max RAM [Gb] |   Max RAM Cached [Gb] |
|:--------------|-------------:|----------:|---------------:|----------------------:|
| mysql-1-1-1-1 |       839.96 |      5.45 |          10.13 |                 17.14 |
| mysql-1-1-2-1 |       839.96 |      5.45 |          10.13 |                 17.14 |

### Benchmarking phase: SUT deployment

| DBMS          |   CPU [CPUs] |   Max CPU |   Max RAM [Gb] |   Max RAM Cached [Gb] |
|:--------------|-------------:|----------:|---------------:|----------------------:|
| mysql-1-1-1-1 |      1246.58 |      1.01 |          14.05 |                 21.07 |
| mysql-1-1-2-1 |      2944.14 |      2.02 |          18.11 |                 25.13 |

### Missing Monitoring Metrics
* CPU Throttling Rate [s/s] for connection mysql-1-1-1-1 (bexhoma-metrics-mysql-1-1-1-1-benchmarking.log, expected: series exists only while non-zero)
* CPU Throttled Time [s] for connection mysql-1-1-1-1 (bexhoma-metrics-mysql-1-1-1-1-benchmarking.log, expected: series exists only while non-zero)
* CPU Throttling Rate [s/s] for connection mysql-1-1-1-1 (bexhoma-metrics-mysql-1-1-1-1-loading.log, expected: series exists only while non-zero)
* CPU Throttled Time [s] for connection mysql-1-1-1-1 (bexhoma-metrics-mysql-1-1-1-1-loading.log, expected: series exists only while non-zero)
* CPU Throttling Rate [s/s] for connection mysql-1-1-2-1 (bexhoma-metrics-mysql-1-1-2-1-benchmarking.log, expected: series exists only while non-zero)
* CPU Throttled Time [s] for connection mysql-1-1-2-1 (bexhoma-metrics-mysql-1-1-2-1-benchmarking.log, expected: series exists only while non-zero)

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
* TEST passed: All expected metrics present (116 metric files)
* TEST skipped: Monitoring metrics missing (series exists only while non-zero)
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
