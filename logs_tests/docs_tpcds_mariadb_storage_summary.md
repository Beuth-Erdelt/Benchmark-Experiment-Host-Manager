## Show Summary

### Workload
TPC-DS Queries SF=1
* Type: tpcds
* Duration: 2692s 
* Code: 1796469385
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
  * System metrics are monitored by a cluster-wide installation for the SUT.
  * Experiment is limited to DBMS ['MariaDB'].
  * Import is handled by 8 processes (pods).
  * Loading is fixed to cl-worker38.
  * Benchmarking is fixed to cl-worker38.
  * SUT is fixed to cl-worker36.
  * Database is persisted to disk of type nvme and size 50Gi. Persistent storage is removed at experiment start.
  * Loading is tested with [8] threads, split into [8] pods.
  * Benchmarking is tested with [1] threads, split into [1] pods.
  * Benchmarking is run as [1, 2] times the number of benchmarking pods.
  * Experiment is run 2 times.
  * Maximum DBMS across the whole cluster is 10.
  * Loading of a configuration is aborted when its SUT and loading pods stay idle (below 0.05 CPUs) for 15 minutes.
  * SUT requests 4 CPU and 128Gi RAM. RAM limit is 128Gi.

### Connections
* mariadb-1-1-1-1-1 uses docker image mariadb:12.3.3
  * RAM:2164173156352
  * CPU:INTEL(R) XEON(R) PLATINUM 8570
  * Cores:224
  * host:6.8.0-147-generic
  * node:cl-worker36
  * disk:886238
  * datadisk:4470
  * volume_size:49G
  * volume_used:4.4G
  * cpu_list:0-223
  * args:['--max_connections=1500', '--character-set-server=utf8mb4', '--collation-server=utf8mb4_bin', '--innodb-read-io-threads=64', '--innodb-write-io-threads=64', '--innodb-use-native-aio=0', '--innodb-buffer-pool-size=8G', '--innodb-io-capacity=200', '--innodb-io-capacity-max=1000', '--innodb-log-buffer-size=1G', '--tmp-table-size=1G', '--max-heap-table-size=1G']
  * requests_cpu:4
  * requests_memory:128Gi
  * limits_memory:128Gi
  * resources_total: 4.0 CPU, 128.0 GiB RAM requested in 1 pods
    * sut: 1 x, 4.0 CPU, 128.0 GiB RAM
  * load_durability: relaxed
  * eval_parameters
    * code:1796469385
* mariadb-1-1-2-1-1 uses docker image mariadb:12.3.3
  * RAM:2164173156352
  * CPU:INTEL(R) XEON(R) PLATINUM 8570
  * Cores:224
  * host:6.8.0-147-generic
  * node:cl-worker36
  * disk:886240
  * datadisk:4470
  * volume_size:49G
  * volume_used:4.4G
  * cpu_list:0-223
  * args:['--max_connections=1500', '--character-set-server=utf8mb4', '--collation-server=utf8mb4_bin', '--innodb-read-io-threads=64', '--innodb-write-io-threads=64', '--innodb-use-native-aio=0', '--innodb-buffer-pool-size=8G', '--innodb-io-capacity=200', '--innodb-io-capacity-max=1000', '--innodb-log-buffer-size=1G', '--tmp-table-size=1G', '--max-heap-table-size=1G']
  * requests_cpu:4
  * requests_memory:128Gi
  * limits_memory:128Gi
  * resources_total: 4.0 CPU, 128.0 GiB RAM requested in 1 pods
    * sut: 1 x, 4.0 CPU, 128.0 GiB RAM
  * load_durability: relaxed
  * eval_parameters
    * code:1796469385
* mariadb-1-1-2-1-2 uses docker image mariadb:12.3.3
  * RAM:2164173156352
  * CPU:INTEL(R) XEON(R) PLATINUM 8570
  * Cores:224
  * host:6.8.0-147-generic
  * node:cl-worker36
  * disk:886240
  * datadisk:4470
  * volume_size:49G
  * volume_used:4.4G
  * cpu_list:0-223
  * args:['--max_connections=1500', '--character-set-server=utf8mb4', '--collation-server=utf8mb4_bin', '--innodb-read-io-threads=64', '--innodb-write-io-threads=64', '--innodb-use-native-aio=0', '--innodb-buffer-pool-size=8G', '--innodb-io-capacity=200', '--innodb-io-capacity-max=1000', '--innodb-log-buffer-size=1G', '--tmp-table-size=1G', '--max-heap-table-size=1G']
  * requests_cpu:4
  * requests_memory:128Gi
  * limits_memory:128Gi
  * resources_total: 4.0 CPU, 128.0 GiB RAM requested in 1 pods
    * sut: 1 x, 4.0 CPU, 128.0 GiB RAM
  * load_durability: relaxed
  * eval_parameters
    * code:1796469385
* mariadb-1-2-1-1-1 uses docker image mariadb:12.3.3
  * RAM:2164173156352
  * CPU:INTEL(R) XEON(R) PLATINUM 8570
  * Cores:224
  * host:6.8.0-147-generic
  * node:cl-worker36
  * disk:886250
  * datadisk:4471
  * volume_size:49G
  * volume_used:4.4G
  * cpu_list:0-223
  * args:['--max_connections=1500', '--character-set-server=utf8mb4', '--collation-server=utf8mb4_bin', '--innodb-read-io-threads=64', '--innodb-write-io-threads=64', '--innodb-use-native-aio=0', '--innodb-buffer-pool-size=8G', '--innodb-io-capacity=200', '--innodb-io-capacity-max=1000', '--innodb-log-buffer-size=1G', '--tmp-table-size=1G', '--max-heap-table-size=1G']
  * requests_cpu:4
  * requests_memory:128Gi
  * limits_memory:128Gi
  * resources_total: 4.0 CPU, 128.0 GiB RAM requested in 1 pods
    * sut: 1 x, 4.0 CPU, 128.0 GiB RAM
  * load_durability: relaxed
  * eval_parameters
    * code:1796469385
* mariadb-1-2-2-1-1 uses docker image mariadb:12.3.3
  * RAM:2164173156352
  * CPU:INTEL(R) XEON(R) PLATINUM 8570
  * Cores:224
  * host:6.8.0-147-generic
  * node:cl-worker36
  * disk:886253
  * datadisk:4471
  * volume_size:49G
  * volume_used:4.4G
  * cpu_list:0-223
  * args:['--max_connections=1500', '--character-set-server=utf8mb4', '--collation-server=utf8mb4_bin', '--innodb-read-io-threads=64', '--innodb-write-io-threads=64', '--innodb-use-native-aio=0', '--innodb-buffer-pool-size=8G', '--innodb-io-capacity=200', '--innodb-io-capacity-max=1000', '--innodb-log-buffer-size=1G', '--tmp-table-size=1G', '--max-heap-table-size=1G']
  * requests_cpu:4
  * requests_memory:128Gi
  * limits_memory:128Gi
  * resources_total: 4.0 CPU, 128.0 GiB RAM requested in 1 pods
    * sut: 1 x, 4.0 CPU, 128.0 GiB RAM
  * load_durability: relaxed
  * eval_parameters
    * code:1796469385
* mariadb-1-2-2-1-2 uses docker image mariadb:12.3.3
  * RAM:2164173156352
  * CPU:INTEL(R) XEON(R) PLATINUM 8570
  * Cores:224
  * host:6.8.0-147-generic
  * node:cl-worker36
  * disk:886253
  * datadisk:4471
  * volume_size:49G
  * volume_used:4.4G
  * cpu_list:0-223
  * args:['--max_connections=1500', '--character-set-server=utf8mb4', '--collation-server=utf8mb4_bin', '--innodb-read-io-threads=64', '--innodb-write-io-threads=64', '--innodb-use-native-aio=0', '--innodb-buffer-pool-size=8G', '--innodb-io-capacity=200', '--innodb-io-capacity-max=1000', '--innodb-log-buffer-size=1G', '--tmp-table-size=1G', '--max-heap-table-size=1G']
  * requests_cpu:4
  * requests_memory:128Gi
  * limits_memory:128Gi
  * resources_total: 4.0 CPU, 128.0 GiB RAM requested in 1 pods
    * sut: 1 x, 4.0 CPU, 128.0 GiB RAM
  * load_durability: relaxed
  * eval_parameters
    * code:1796469385

### Inherited Loading
* loading skipped, loading times copied from an earlier repetition: MariaDB-1-2

### Data Parameters of Reused Volumes
* MariaDB-1: DDL values of the volume: histograms=off, row_format=default
* MariaDB-1: loading values of the volume: script=Schema, indexing=Index_and_Constraints_and_Statistics

### Ingestion
* MariaDB-1: 39 of 39 units ok

### SUT Container Restarts
* bexhoma-sut-mariadb-1-1796469385-75769dd774-7dgnx: 0
* bexhoma-sut-mariadb-1-1796469385-7f77b57dff-wrwbr: 0

### Workflow

#### Actual

* DBMS MariaDB-1 - Experiment 1 Client 1: tpcds (1 pods)
* DBMS MariaDB-1 - Experiment 1 Client 2: tpcds (2 pods)
* DBMS MariaDB-1 - Experiment 2 Client 1: tpcds (1 pods)
* DBMS MariaDB-1 - Experiment 2 Client 2: tpcds (2 pods)

#### Planned

* DBMS MariaDB-1 - Experiment 1 Client 1: tpcds (1 pods)
* DBMS MariaDB-1 - Experiment 1 Client 2: tpcds (2 pods)
* DBMS MariaDB-1 - Experiment 2 Client 1: tpcds (1 pods)
* DBMS MariaDB-1 - Experiment 2 Client 2: tpcds (2 pods)

### Loading

#### Per Run

| DBMS        |   experiment_run |   SF |   time_load |   time_preload |   time_generate |   time_ingest |   time_postload |   loading_pods |   threads | tenant_id   | type_tenants   |   num_tenants | vol_tenants   |   Throughput [SF/h] | loading_inherited   |
|:------------|-----------------:|-----:|------------:|---------------:|----------------:|--------------:|----------------:|---------------:|----------:|:------------|:---------------|--------------:|:--------------|--------------------:|:--------------------|
| MariaDB-1-1 |                1 |    1 |      195.00 |           7.00 |            1.00 |         75.00 |          104.00 |              8 |         0 |             | None           |             0 | False         |               18.46 | False               |
| MariaDB-1-2 |                2 |    1 |      195.00 |           7.00 |            1.00 |         75.00 |          104.00 |              8 |         0 |             | None           |             0 | False         |               18.46 | True                |

### Benchmarking

#### Per Connection

| connection        | phase         | job             |   experiment_run |   client |   benchmark_run |   child |   SF |   num_of_queries |   num_of_executions |   time [s] |   Geo Times [s] |   Power@Size [~Q/h] |   Throughput@Size |   tenant_id |
|:------------------|:--------------|:----------------|-----------------:|---------:|----------------:|--------:|-----:|-----------------:|--------------------:|-----------:|----------------:|--------------------:|------------------:|------------:|
| mariadb-1-1-1-1-1 | mariadb-1-1-1 | mariadb-1-1-1-1 |                1 |        1 |               1 |       1 | 1.00 |               99 |                  99 |        292 |            0.68 |             5387.86 |           1220.55 |          -1 |
| mariadb-1-1-2-1-1 | mariadb-1-1-2 | mariadb-1-1-2-1 |                1 |        2 |               1 |       1 | 1.00 |               99 |                  99 |        343 |            0.80 |             4552.06 |           1039.07 |          -1 |
| mariadb-1-1-2-1-2 | mariadb-1-1-2 | mariadb-1-1-2-1 |                1 |        2 |               1 |       2 | 1.00 |               99 |                  99 |        344 |            0.80 |             4552.57 |           1036.05 |          -1 |
| mariadb-1-2-1-1-1 | mariadb-1-2-1 | mariadb-1-2-1-1 |                2 |        1 |               1 |       1 | 1.00 |               99 |                  99 |        396 |            1.05 |             3455.09 |            900.00 |          -1 |
| mariadb-1-2-2-1-1 | mariadb-1-2-2 | mariadb-1-2-2-1 |                2 |        2 |               1 |       1 | 1.00 |               99 |                  99 |        471 |            1.09 |             3328.44 |            756.69 |          -1 |
| mariadb-1-2-2-1-2 | mariadb-1-2-2 | mariadb-1-2-2-1 |                2 |        2 |               1 |       2 | 1.00 |               99 |                  99 |        470 |            1.09 |             3340.00 |            758.30 |          -1 |

#### Per Phase

| DBMS          | phase         |   experiment_run |   client |   benchmark_run |   pod_count |   SF |   num_of_queries |   num_of_executions |   time [s] |   Geo Times [s] |   Power@Size [~Q/h] |   Throughput@Size |   tenant_id |
|:--------------|:--------------|-----------------:|---------:|----------------:|------------:|-----:|-----------------:|--------------------:|-----------:|----------------:|--------------------:|------------------:|------------:|
| mariadb-1-1-1 | mariadb-1-1-1 |                1 |        1 |               1 |           1 | 1.00 |               99 |                  99 |        292 |            0.68 |             5387.86 |           1220.55 |          -1 |
| mariadb-1-1-2 | mariadb-1-1-2 |                1 |        2 |               1 |           2 | 1.00 |              198 |                 198 |        344 |            0.80 |             4552.31 |           2072.09 |          -1 |
| mariadb-1-2-1 | mariadb-1-2-1 |                2 |        1 |               1 |           1 | 1.00 |               99 |                  99 |        396 |            1.05 |             3455.09 |            900.00 |          -1 |
| mariadb-1-2-2 | mariadb-1-2-2 |                2 |        2 |               1 |           2 | 1.00 |              198 |                 198 |        471 |            1.09 |             3334.22 |           1513.38 |          -1 |

#### Query Completion per Phase

| phase         |   pods | TPC-DS Q1   | TPC-DS Q2   | TPC-DS Q3   | TPC-DS Q4   | TPC-DS Q5   | TPC-DS Q6   | TPC-DS Q7   | TPC-DS Q8   | TPC-DS Q9   | TPC-DS Q10   | TPC-DS Q11   | TPC-DS Q12   | TPC-DS Q13   | TPC-DS Q14a+b   | TPC-DS Q15   | TPC-DS Q16   | TPC-DS Q17   | TPC-DS Q18   | TPC-DS Q19   | TPC-DS Q20   | TPC-DS Q21   | TPC-DS Q22   | TPC-DS Q23a+b   | TPC-DS Q24a+b   | TPC-DS Q25   | TPC-DS Q26   | TPC-DS Q27   | TPC-DS Q28   | TPC-DS Q29   | TPC-DS Q30   | TPC-DS Q31   | TPC-DS Q32   | TPC-DS Q33   | TPC-DS Q34   | TPC-DS Q35   | TPC-DS Q36   | TPC-DS Q37   | TPC-DS Q38   | TPC-DS Q39a+b   | TPC-DS Q40   | TPC-DS Q41   | TPC-DS Q42   | TPC-DS Q43   | TPC-DS Q44   | TPC-DS Q45   | TPC-DS Q46   | TPC-DS Q47   | TPC-DS Q48   | TPC-DS Q49   | TPC-DS Q50   | TPC-DS Q51   | TPC-DS Q52   | TPC-DS Q53   | TPC-DS Q54   | TPC-DS Q55   | TPC-DS Q56   | TPC-DS Q57   | TPC-DS Q58   | TPC-DS Q59   | TPC-DS Q60   | TPC-DS Q61   | TPC-DS Q62   | TPC-DS Q63   | TPC-DS Q64   | TPC-DS Q65   | TPC-DS Q66   | TPC-DS Q67   | TPC-DS Q68   | TPC-DS Q69   | TPC-DS Q70   | TPC-DS Q71   | TPC-DS Q72   | TPC-DS Q73   | TPC-DS Q74   | TPC-DS Q75   | TPC-DS Q76   | TPC-DS Q77   | TPC-DS Q78   | TPC-DS Q79   | TPC-DS Q80   | TPC-DS Q81   | TPC-DS Q82   | TPC-DS Q83   | TPC-DS Q84   | TPC-DS Q85   | TPC-DS Q86   | TPC-DS Q87   | TPC-DS Q88   | TPC-DS Q89   | TPC-DS Q90   | TPC-DS Q91   | TPC-DS Q92   | TPC-DS Q93   | TPC-DS Q94   | TPC-DS Q95   | TPC-DS Q96   | TPC-DS Q97   | TPC-DS Q98   | TPC-DS Q99   | complete   |
|:--------------|-------:|:------------|:------------|:------------|:------------|:------------|:------------|:------------|:------------|:------------|:-------------|:-------------|:-------------|:-------------|:----------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:----------------|:----------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:----------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-----------|
| mariadb-1-1-1 |      1 | 1/1         | 1/1         | 1/1         | 1/1         | 1/1         | 1/1         | 1/1         | 1/1         | 1/1         | 1/1          | 1/1          | 1/1          | 1/1          | 1/1             | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1             | 1/1             | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1             | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | yes        |
| mariadb-1-1-2 |      2 | 2/2         | 2/2         | 2/2         | 2/2         | 2/2         | 2/2         | 2/2         | 2/2         | 2/2         | 2/2          | 2/2          | 2/2          | 2/2          | 2/2             | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2             | 2/2             | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2             | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | yes        |
| mariadb-1-2-1 |      1 | 1/1         | 1/1         | 1/1         | 1/1         | 1/1         | 1/1         | 1/1         | 1/1         | 1/1         | 1/1          | 1/1          | 1/1          | 1/1          | 1/1             | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1             | 1/1             | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1             | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | yes        |
| mariadb-1-2-2 |      2 | 2/2         | 2/2         | 2/2         | 2/2         | 2/2         | 2/2         | 2/2         | 2/2         | 2/2         | 2/2          | 2/2          | 2/2          | 2/2          | 2/2             | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2             | 2/2             | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2             | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | yes        |

Pods that completed each query, out of the pods the phase ran (`completed/pods`). Counted per phase, so a failure in one phase does not change another phase's row. `complete` = every pod completed every active query.

### Latency of Timer Execution [ms]
| Queries       |   mariadb-1-1-1-1-1 |   mariadb-1-1-2-1-1 |   mariadb-1-1-2-1-2 |   mariadb-1-2-1-1-1 |   mariadb-1-2-2-1-1 |   mariadb-1-2-2-1-2 |
|:--------------|--------------------:|--------------------:|--------------------:|--------------------:|--------------------:|--------------------:|
| TPC-DS Q1     |               15.61 |               15.76 |               14.85 |               41.56 |               18.62 |               17.06 |
| TPC-DS Q2     |             3631.43 |             3632.16 |             3658.89 |             9115.19 |             5445.09 |             5412.43 |
| TPC-DS Q3     |                7.18 |                7.40 |                9.40 |              150.18 |               14.22 |               10.16 |
| TPC-DS Q4     |             8860.97 |             8970.09 |             9101.54 |             9922.81 |            15224.44 |            15020.51 |
| TPC-DS Q5     |             6801.71 |             8659.99 |             8633.85 |             6996.95 |            11346.41 |            11456.95 |
| TPC-DS Q6     |              735.00 |              885.00 |              885.87 |              961.27 |             1219.60 |             1145.80 |
| TPC-DS Q7     |             2462.36 |             3353.82 |             3416.40 |             2897.11 |             5138.85 |             4871.73 |
| TPC-DS Q8     |              276.36 |              280.14 |              261.05 |              288.30 |              436.52 |              387.53 |
| TPC-DS Q9     |             3338.22 |             3428.02 |             3428.79 |             3675.26 |             4616.91 |             4625.71 |
| TPC-DS Q10    |               26.68 |               26.87 |               27.84 |              475.94 |               66.87 |               45.80 |
| TPC-DS Q11    |             6055.89 |             6470.83 |             6472.05 |             6406.84 |             9317.87 |             9316.92 |
| TPC-DS Q12    |              186.68 |              247.86 |              248.13 |              190.79 |              322.81 |              334.94 |
| TPC-DS Q13    |              753.67 |              865.49 |              870.92 |              836.82 |             1319.47 |             1323.65 |
| TPC-DS Q14a+b |            36245.64 |            42594.68 |            42600.67 |            39897.62 |            59445.46 |            59456.31 |
| TPC-DS Q15    |              117.21 |              130.87 |              125.25 |              156.50 |              178.10 |              180.59 |
| TPC-DS Q16    |             7335.59 |             8485.54 |             8491.67 |            10803.82 |            12738.29 |            12739.28 |
| TPC-DS Q17    |              502.23 |              553.89 |              551.67 |              646.78 |              952.08 |             1006.53 |
| TPC-DS Q18    |             1420.07 |             1906.77 |             1852.40 |             1846.36 |             2577.96 |             2575.50 |
| TPC-DS Q19    |              181.95 |              175.61 |              196.46 |              226.09 |              348.29 |              370.17 |
| TPC-DS Q20    |              340.30 |              437.98 |              453.20 |              444.48 |              579.11 |              588.63 |
| TPC-DS Q21    |              892.72 |             1317.73 |             1326.17 |             1754.28 |             1351.63 |             1637.54 |
| TPC-DS Q22    |            13013.65 |            16569.69 |            16740.32 |            21255.63 |            22587.22 |            22591.77 |
| TPC-DS Q23a+b |            41778.21 |            50585.54 |            50519.70 |            62369.98 |            71742.85 |            71753.77 |
| TPC-DS Q24a+b |             1549.66 |             1973.07 |             1971.52 |             2197.67 |             2664.04 |             2736.38 |
| TPC-DS Q25    |               84.90 |              110.85 |              112.09 |              113.28 |              128.61 |               94.88 |
| TPC-DS Q26    |              624.66 |              787.34 |              786.43 |              844.01 |             1026.79 |              923.20 |
| TPC-DS Q27    |             2403.25 |             3413.34 |             3337.10 |             3632.58 |             4769.62 |             4721.19 |
| TPC-DS Q28    |             2602.30 |             2914.88 |             3112.63 |             3515.69 |             3548.32 |             3617.84 |
| TPC-DS Q29    |               65.87 |               80.61 |               82.14 |              106.37 |              109.06 |               84.75 |
| TPC-DS Q30    |               73.47 |               87.11 |               88.67 |              108.47 |              109.58 |              119.10 |
| TPC-DS Q31    |              958.11 |             1130.14 |             1128.30 |             1578.17 |             1574.63 |             1563.59 |
| TPC-DS Q32    |                6.04 |                5.51 |                5.61 |               10.00 |                9.73 |                7.95 |
| TPC-DS Q33    |              113.09 |              148.58 |              148.80 |              177.49 |              202.76 |              210.62 |
| TPC-DS Q34    |             2485.94 |             3722.54 |             3686.59 |             3500.80 |             4144.26 |             4156.43 |
| TPC-DS Q35    |              817.33 |             1098.62 |             1097.71 |             1252.05 |             1682.41 |             1685.08 |
| TPC-DS Q36    |             2156.99 |             3195.13 |             3196.18 |             2966.84 |             4323.12 |             4377.67 |
| TPC-DS Q37    |             2921.82 |             3755.27 |             3754.66 |             4360.67 |             4286.07 |             4369.92 |
| TPC-DS Q38    |             5240.91 |             6710.66 |             6859.17 |             7761.28 |             9337.53 |             9006.69 |
| TPC-DS Q39a+b |              914.48 |             1024.98 |             1015.65 |             1326.90 |             1397.22 |             1521.73 |
| TPC-DS Q40    |              132.42 |              155.65 |              154.69 |              194.60 |              207.08 |              230.22 |
| TPC-DS Q41    |              362.91 |              365.79 |              368.27 |              543.80 |              501.44 |              522.52 |
| TPC-DS Q42    |              160.35 |              185.84 |              177.76 |              307.84 |              258.40 |              261.15 |
| TPC-DS Q43    |             1387.37 |             1359.11 |             1363.58 |             1791.80 |             1894.06 |             1891.32 |
| TPC-DS Q44    |             1030.28 |             1031.25 |             1029.68 |             1445.11 |             1480.01 |             1502.53 |
| TPC-DS Q45    |               98.51 |              116.81 |              116.64 |              291.01 |              142.35 |              150.56 |
| TPC-DS Q46    |             2697.07 |             3688.98 |             3763.33 |             4044.55 |             4817.43 |             4723.25 |
| TPC-DS Q47    |            11672.38 |            13792.56 |            13806.50 |            16856.13 |            18383.51 |            18525.57 |
| TPC-DS Q48    |              825.60 |             1074.58 |             1073.85 |             1326.90 |             1378.68 |             1275.60 |
| TPC-DS Q49    |               85.79 |               91.68 |               90.91 |              130.50 |              141.81 |              146.42 |
| TPC-DS Q50    |               17.15 |               18.03 |               17.37 |               27.73 |               26.17 |               22.23 |
| TPC-DS Q51    |             6402.22 |             7674.72 |             7668.08 |             9278.48 |            10972.63 |            10979.95 |
| TPC-DS Q52    |              164.08 |              219.56 |              220.86 |              298.66 |              303.29 |              303.70 |
| TPC-DS Q53    |              120.38 |              156.70 |              156.65 |              178.67 |              199.23 |              208.94 |
| TPC-DS Q54    |              829.60 |              834.51 |              832.57 |             1344.04 |             1318.11 |             1318.85 |
| TPC-DS Q55    |              151.15 |              217.30 |              217.17 |              212.45 |              274.35 |              274.31 |
| TPC-DS Q56    |              217.01 |              243.73 |              242.14 |              386.99 |              327.75 |              327.82 |
| TPC-DS Q57    |             4563.91 |             4880.88 |             4831.89 |             6660.11 |             6865.08 |             6854.27 |
| TPC-DS Q58    |             4259.52 |             6103.79 |             5928.94 |             6507.79 |             7513.62 |             7356.70 |
| TPC-DS Q59    |             6984.91 |             8617.03 |             8555.54 |            10037.33 |            11079.83 |            11180.79 |
| TPC-DS Q60    |              293.36 |              250.79 |              264.78 |              453.34 |              409.79 |              406.56 |
| TPC-DS Q61    |              295.96 |              250.35 |              273.59 |              404.09 |              470.85 |              476.50 |
| TPC-DS Q62    |             1486.98 |             1531.10 |             1513.34 |             1833.32 |             2012.05 |             2047.74 |
| TPC-DS Q63    |              112.59 |              132.33 |              136.25 |              154.24 |              334.08 |              349.79 |
| TPC-DS Q64    |              457.89 |              472.32 |              547.03 |              622.22 |              678.36 |              664.68 |
| TPC-DS Q65    |             4346.15 |             6298.83 |             6463.25 |             6393.21 |             7813.03 |             7704.00 |
| TPC-DS Q66    |              880.59 |             1027.29 |              983.35 |             1661.39 |             1379.75 |             1389.04 |
| TPC-DS Q67    |             5671.46 |             6105.79 |             6132.22 |             7282.56 |             8002.67 |             7835.54 |
| TPC-DS Q68    |             2517.28 |             3216.06 |             3220.95 |             3718.52 |             4061.95 |             4215.54 |
| TPC-DS Q69    |                1.94 |                1.99 |                1.78 |                2.14 |                1.61 |                2.28 |
| TPC-DS Q70    |             5985.78 |             8077.46 |             8089.89 |             8822.87 |            10069.17 |            10129.51 |
| TPC-DS Q71    |              309.41 |              425.93 |              414.89 |              506.54 |              681.62 |              646.23 |
| TPC-DS Q72    |              754.33 |              754.76 |              756.28 |              870.56 |              994.06 |              989.44 |
| TPC-DS Q73    |             2098.71 |             3244.19 |             3134.11 |             3116.53 |             3697.28 |             3779.85 |
| TPC-DS Q74    |             4262.71 |             4716.09 |             4826.10 |             6426.93 |             6893.23 |             7052.84 |
| TPC-DS Q75    |             3907.75 |             4549.38 |             4561.63 |             5977.35 |             6327.13 |             6160.74 |
| TPC-DS Q76    |              618.74 |              629.97 |              629.07 |              895.35 |              891.44 |              871.08 |
| TPC-DS Q77    |             4871.67 |             6560.87 |             6505.63 |             6760.22 |             8228.22 |             8226.57 |
| TPC-DS Q78    |             4039.45 |             4695.69 |             4776.88 |             6002.62 |             7214.44 |             7197.15 |
| TPC-DS Q79    |             2565.64 |             3600.24 |             3505.78 |             3932.88 |             4346.88 |             4346.56 |
| TPC-DS Q80    |              381.87 |              466.39 |              475.17 |              575.69 |              692.69 |              646.85 |
| TPC-DS Q81    |              148.51 |              183.89 |              183.43 |              212.26 |              217.26 |              236.90 |
| TPC-DS Q82    |             3122.07 |             3475.84 |             3478.52 |             4127.55 |             4587.07 |             4559.75 |
| TPC-DS Q83    |              697.05 |              884.81 |              882.85 |             1011.67 |             1059.99 |             1048.36 |
| TPC-DS Q84    |               38.69 |               49.38 |               43.63 |               55.19 |               52.91 |               63.04 |
| TPC-DS Q85    |               96.47 |              149.53 |              148.11 |              174.78 |              146.00 |              142.66 |
| TPC-DS Q86    |              621.85 |              935.12 |              931.68 |             1105.72 |             1148.39 |              993.26 |
| TPC-DS Q87    |             5215.30 |             6815.09 |             6817.68 |             8113.01 |             8567.69 |             8723.95 |
| TPC-DS Q88    |             7428.56 |             9752.70 |             9752.69 |            11156.96 |            12520.04 |            12786.14 |
| TPC-DS Q89    |              996.79 |             1194.08 |             1193.41 |             1483.53 |             1828.73 |             1789.06 |
| TPC-DS Q90    |              239.15 |              313.75 |              315.80 |              394.55 |              350.19 |              414.97 |
| TPC-DS Q91    |               16.79 |               17.40 |               15.61 |               47.04 |               15.61 |               21.99 |
| TPC-DS Q92    |                4.37 |                4.75 |                4.65 |                7.34 |                6.08 |                6.12 |
| TPC-DS Q93    |               27.37 |               28.92 |               26.08 |               44.92 |               34.07 |               35.82 |
| TPC-DS Q94    |              347.54 |              349.85 |              342.96 |              525.99 |              505.94 |              503.46 |
| TPC-DS Q95    |              567.31 |              568.89 |              573.00 |             1100.99 |              845.37 |              824.42 |
| TPC-DS Q96    |              482.41 |              557.88 |              519.50 |              811.53 |              827.29 |              780.68 |
| TPC-DS Q97    |             3998.67 |             5316.41 |             5297.28 |             6060.23 |             7562.96 |             7758.69 |
| TPC-DS Q98    |              643.17 |              863.64 |              859.97 |              950.64 |             1215.39 |             1212.10 |
| TPC-DS Q99    |             2742.02 |             2931.14 |             3029.14 |             3523.32 |             4037.13 |             4191.12 |

### Errors (failed queries)

No errors

### Warnings (result mismatch)

No warnings

### Monitoring

### Loading phase: SUT deployment

| DBMS            |   CPU [CPUs] |   Max CPU |   Max RAM [Gb] |   Max RAM Cached [Gb] |
|:----------------|-------------:|----------:|---------------:|----------------------:|
| mariadb-1-1-1-1 |       255.30 |      4.28 |           4.13 |                  4.23 |
| mariadb-1-1-2-1 |       255.30 |      4.28 |           4.13 |                  4.23 |

### Benchmarking phase: SUT deployment

| DBMS            |   CPU [CPUs] |   Max CPU |   Max RAM [Gb] |   Max RAM Cached [Gb] |
|:----------------|-------------:|----------:|---------------:|----------------------:|
| mariadb-1-1-1-1 |       250.13 |      0.99 |           4.43 |                  4.44 |
| mariadb-1-1-2-1 |       657.58 |      2.00 |           4.50 |                  4.52 |
| mariadb-1-2-1-1 |       370.99 |      1.00 |           2.80 |                  2.80 |
| mariadb-1-2-2-1 |       876.13 |      2.00 |           2.99 |                  3.00 |

### Missing Monitoring Metrics
* CPU Throttling Rate [s/s] for connection mariadb-1-1-1-1 (bexhoma-metrics-mariadb-1-1-1-1-benchmarking.log, expected: series exists only while non-zero)
* CPU Throttled Time [s] for connection mariadb-1-1-1-1 (bexhoma-metrics-mariadb-1-1-1-1-benchmarking.log, expected: series exists only while non-zero)
* CPU Throttling Rate [s/s] for connection mariadb-1-1-1-1 (bexhoma-metrics-mariadb-1-1-1-1-loading.log, expected: series exists only while non-zero)
* CPU Throttled Time [s] for connection mariadb-1-1-1-1 (bexhoma-metrics-mariadb-1-1-1-1-loading.log, expected: series exists only while non-zero)
* CPU Throttling Rate [s/s] for connection mariadb-1-1-2-1 (bexhoma-metrics-mariadb-1-1-2-1-benchmarking.log, expected: series exists only while non-zero)
* CPU Throttled Time [s] for connection mariadb-1-1-2-1 (bexhoma-metrics-mariadb-1-1-2-1-benchmarking.log, expected: series exists only while non-zero)
* CPU Throttling Rate [s/s] for connection mariadb-1-2-1-1 (bexhoma-metrics-mariadb-1-2-1-1-benchmarking.log, expected: series exists only while non-zero)
* CPU Throttled Time [s] for connection mariadb-1-2-1-1 (bexhoma-metrics-mariadb-1-2-1-1-benchmarking.log, expected: series exists only while non-zero)
* CPU Throttling Rate [s/s] for connection mariadb-1-2-2-1 (bexhoma-metrics-mariadb-1-2-2-1-benchmarking.log, expected: series exists only while non-zero)
* CPU Throttled Time [s] for connection mariadb-1-2-2-1 (bexhoma-metrics-mariadb-1-2-2-1-benchmarking.log, expected: series exists only while non-zero)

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
* TEST passed: All expected metrics present (174 metric files)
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
