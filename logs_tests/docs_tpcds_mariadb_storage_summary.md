## Show Summary

### Workload
TPC-DS Queries SF=1
* Type: tpcds
* Duration: 2325s 
* Code: 1796852456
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
  * disk:1203381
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
    * code:1796852456
* mariadb-1-1-2-1-1 uses docker image mariadb:12.3.3
  * RAM:2164173156352
  * CPU:INTEL(R) XEON(R) PLATINUM 8570
  * Cores:224
  * host:6.8.0-147-generic
  * node:cl-worker36
  * disk:1107441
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
    * code:1796852456
* mariadb-1-1-2-1-2 uses docker image mariadb:12.3.3
  * RAM:2164173156352
  * CPU:INTEL(R) XEON(R) PLATINUM 8570
  * Cores:224
  * host:6.8.0-147-generic
  * node:cl-worker36
  * disk:1107441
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
    * code:1796852456
* mariadb-1-2-1-1-1 uses docker image mariadb:12.3.3
  * RAM:2164173156352
  * CPU:INTEL(R) XEON(R) PLATINUM 8570
  * Cores:224
  * host:6.8.0-147-generic
  * node:cl-worker36
  * disk:1207498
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
    * code:1796852456
* mariadb-1-2-2-1-1 uses docker image mariadb:12.3.3
  * RAM:2164173156352
  * CPU:INTEL(R) XEON(R) PLATINUM 8570
  * Cores:224
  * host:6.8.0-147-generic
  * node:cl-worker36
  * disk:1207616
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
    * code:1796852456
* mariadb-1-2-2-1-2 uses docker image mariadb:12.3.3
  * RAM:2164173156352
  * CPU:INTEL(R) XEON(R) PLATINUM 8570
  * Cores:224
  * host:6.8.0-147-generic
  * node:cl-worker36
  * disk:1207616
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
    * code:1796852456

### Inherited Loading
* loading skipped, loading times copied from an earlier repetition: MariaDB-1-2

### Data Parameters of Reused Volumes
* MariaDB-1: DDL values of the volume: histograms=off, row_format=default
* MariaDB-1: loading values of the volume: script=Schema, indexing=Index_and_Constraints_and_Statistics

### Ingestion
* MariaDB-1: 39 of 39 units ok

### SUT Container Restarts
* bexhoma-sut-mariadb-1-1796852456-6fd96f9b74-tm24l: 0
* bexhoma-sut-mariadb-1-1796852456-767bd9cf78-nfs8v: 0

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
| MariaDB-1-1 |                1 |    1 |      185.00 |           3.00 |            0.00 |         78.00 |           96.00 |              8 |         0 |             | None           |             0 | False         |               19.46 | False               |
| MariaDB-1-2 |                2 |    1 |      185.00 |           3.00 |            0.00 |         78.00 |           96.00 |              8 |         0 |             | None           |             0 | False         |               19.46 | True                |

### Benchmarking

#### Per Connection

| connection        | phase         | job             |   experiment_run |   client |   benchmark_run |   child |   SF |   num_of_queries |   num_of_executions |   time [s] |   Geo Times [s] |   Power@Size [~Q/h] |   Throughput@Size |   tenant_id |
|:------------------|:--------------|:----------------|-----------------:|---------:|----------------:|--------:|-----:|-----------------:|--------------------:|-----------:|----------------:|--------------------:|------------------:|------------:|
| mariadb-1-1-1-1-1 | mariadb-1-1-1 | mariadb-1-1-1-1 |                1 |        1 |               1 |       1 | 1.00 |               99 |                  99 |        292 |            0.71 |             5145.06 |           1220.55 |          -1 |
| mariadb-1-1-2-1-1 | mariadb-1-1-2 | mariadb-1-1-2-1 |                1 |        2 |               1 |       1 | 1.00 |               99 |                  99 |        350 |            0.83 |             4393.56 |           1018.29 |          -1 |
| mariadb-1-1-2-1-2 | mariadb-1-1-2 | mariadb-1-1-2-1 |                1 |        2 |               1 |       2 | 1.00 |               99 |                  99 |        349 |            0.82 |             4470.42 |           1021.20 |          -1 |
| mariadb-1-2-1-1-1 | mariadb-1-2-1 | mariadb-1-2-1-1 |                2 |        1 |               1 |       1 | 1.00 |               99 |                  99 |        305 |            0.76 |             4815.35 |           1168.52 |          -1 |
| mariadb-1-2-2-1-1 | mariadb-1-2-2 | mariadb-1-2-2-1 |                2 |        2 |               1 |       1 | 1.00 |               99 |                  99 |        363 |            0.82 |             4434.93 |            981.82 |          -1 |
| mariadb-1-2-2-1-2 | mariadb-1-2-2 | mariadb-1-2-2-1 |                2 |        2 |               1 |       2 | 1.00 |               99 |                  99 |        356 |            0.84 |             4322.60 |           1001.12 |          -1 |

#### Per Phase

| DBMS          | phase         |   experiment_run |   client |   benchmark_run |   pod_count |   SF |   num_of_queries |   num_of_executions |   time [s] |   Geo Times [s] |   Power@Size [~Q/h] |   Throughput@Size |   tenant_id |
|:--------------|:--------------|-----------------:|---------:|----------------:|------------:|-----:|-----------------:|--------------------:|-----------:|----------------:|--------------------:|------------------:|------------:|
| mariadb-1-1-1 | mariadb-1-1-1 |                1 |        1 |               1 |           1 | 1.00 |               99 |                  99 |        292 |            0.71 |             5145.06 |           1220.55 |          -1 |
| mariadb-1-1-2 | mariadb-1-1-2 |                1 |        2 |               1 |           2 | 1.00 |              198 |                 198 |        350 |            0.83 |             4431.82 |           2036.57 |          -1 |
| mariadb-1-2-1 | mariadb-1-2-1 |                2 |        1 |               1 |           1 | 1.00 |               99 |                  99 |        305 |            0.76 |             4815.35 |           1168.52 |          -1 |
| mariadb-1-2-2 | mariadb-1-2-2 |                2 |        2 |               1 |           2 | 1.00 |              198 |                 198 |        363 |            0.83 |             4378.40 |           1963.64 |          -1 |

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
| TPC-DS Q1     |               19.80 |               14.22 |               16.56 |               37.23 |               16.68 |               20.00 |
| TPC-DS Q2     |             3841.28 |             3475.86 |             3657.48 |             9041.20 |             3968.26 |             4150.07 |
| TPC-DS Q3     |                8.16 |                7.78 |                7.60 |              140.22 |                9.93 |               24.36 |
| TPC-DS Q4     |             8782.43 |             9203.47 |             8724.44 |             8955.46 |            12245.98 |            11297.93 |
| TPC-DS Q5     |             7081.12 |             8200.01 |             8113.05 |             6879.33 |             9072.65 |             8787.65 |
| TPC-DS Q6     |              748.24 |              901.76 |              745.47 |              712.10 |              910.64 |              928.76 |
| TPC-DS Q7     |             2597.20 |             3678.79 |             3532.18 |             2613.23 |             4803.55 |             4784.81 |
| TPC-DS Q8     |              256.45 |              254.65 |              228.80 |              258.32 |              416.40 |              414.61 |
| TPC-DS Q9     |             3413.25 |             3359.97 |             3334.82 |             3618.57 |             3711.85 |             4038.32 |
| TPC-DS Q10    |               37.57 |               35.73 |               17.83 |               24.50 |               45.72 |               27.30 |
| TPC-DS Q11    |             6113.20 |             6661.21 |             6635.11 |             5966.31 |             7275.81 |             7693.90 |
| TPC-DS Q12    |              193.72 |              262.93 |              265.54 |              189.67 |              196.91 |              317.72 |
| TPC-DS Q13    |              740.21 |              845.16 |              851.87 |              750.46 |             1214.83 |             1038.23 |
| TPC-DS Q14a+b |            36295.58 |            42639.25 |            42721.83 |            35424.42 |            47951.71 |            44485.95 |
| TPC-DS Q15    |              115.96 |              122.12 |              108.92 |              126.24 |              140.75 |              118.96 |
| TPC-DS Q16    |             7840.48 |             8481.35 |             8250.17 |             7869.53 |            10499.12 |             9802.35 |
| TPC-DS Q17    |              518.86 |              658.51 |              640.29 |              588.54 |              698.99 |              521.84 |
| TPC-DS Q18    |             1457.34 |             2084.45 |             2082.45 |             1407.07 |             1548.79 |             1447.28 |
| TPC-DS Q19    |              177.71 |              224.22 |              222.69 |              177.22 |              190.01 |              219.22 |
| TPC-DS Q20    |              352.39 |              469.79 |              470.33 |              338.34 |              341.28 |              340.77 |
| TPC-DS Q21    |             3478.29 |             3973.36 |             3948.05 |             3403.82 |             4165.64 |             3811.82 |
| TPC-DS Q22    |             8615.12 |            12495.78 |            12513.79 |             8435.59 |             9512.07 |             9289.99 |
| TPC-DS Q23a+b |            46834.40 |            53612.97 |            53601.10 |            51156.94 |            62435.70 |            63913.70 |
| TPC-DS Q24a+b |               49.06 |               40.50 |               44.97 |               48.13 |               49.16 |               45.83 |
| TPC-DS Q25    |               89.01 |              106.22 |              103.80 |              111.22 |               87.54 |               94.07 |
| TPC-DS Q26    |              822.31 |              783.23 |              779.10 |              637.98 |              596.32 |              653.19 |
| TPC-DS Q27    |             2470.95 |             3625.24 |             3623.60 |             2544.94 |             3706.07 |             2764.76 |
| TPC-DS Q28    |             3390.11 |             2776.27 |             2859.73 |             2544.75 |             2555.14 |             3070.78 |
| TPC-DS Q29    |               48.17 |               43.50 |               30.71 |               44.90 |               37.94 |               46.34 |
| TPC-DS Q30    |               81.64 |               89.72 |               86.28 |               78.72 |               70.36 |               83.27 |
| TPC-DS Q31    |             1053.65 |             1205.33 |             1203.84 |             1151.12 |             1886.02 |             1136.17 |
| TPC-DS Q32    |                5.97 |                5.47 |                5.30 |                5.94 |                6.59 |                6.35 |
| TPC-DS Q33    |              109.71 |              141.65 |              140.39 |              112.59 |              108.63 |              120.69 |
| TPC-DS Q34    |             2393.98 |             3457.12 |             3468.30 |             2442.57 |             3086.38 |             3035.68 |
| TPC-DS Q35    |              905.73 |             1052.94 |             1047.80 |              907.58 |              820.83 |             1076.78 |
| TPC-DS Q36    |             2176.22 |             3491.58 |             3495.32 |             2175.88 |             2754.57 |             2432.60 |
| TPC-DS Q37    |             2955.81 |             3715.78 |             3643.11 |             2927.24 |             3061.42 |             3811.12 |
| TPC-DS Q38    |             5422.92 |             7137.28 |             7211.84 |             5438.27 |             6933.91 |             6808.45 |
| TPC-DS Q39a+b |              959.13 |             1129.01 |             1127.97 |              973.13 |             1894.02 |             1158.61 |
| TPC-DS Q40    |              130.74 |              204.04 |              200.72 |              142.86 |              138.03 |              154.25 |
| TPC-DS Q41    |              354.48 |              360.34 |              354.36 |              385.90 |              352.60 |              355.08 |
| TPC-DS Q42    |              162.55 |              211.50 |              207.66 |              225.63 |              185.54 |              217.19 |
| TPC-DS Q43    |              784.20 |              999.98 |              999.78 |              909.22 |              893.81 |              899.18 |
| TPC-DS Q44    |             1057.99 |             1094.22 |             1096.50 |             1170.14 |             1080.43 |             2004.48 |
| TPC-DS Q45    |               96.34 |              116.43 |              116.22 |              111.34 |              118.91 |              124.07 |
| TPC-DS Q46    |             2587.53 |             3829.09 |             3792.45 |             2942.40 |             4135.27 |             2623.10 |
| TPC-DS Q47    |            13618.69 |            16036.53 |            15907.10 |            14113.77 |            17759.59 |            16809.74 |
| TPC-DS Q48    |              842.98 |              892.92 |              925.14 |              892.49 |             1036.85 |             1157.98 |
| TPC-DS Q49    |               92.55 |               78.12 |               86.51 |               99.64 |               99.37 |              143.93 |
| TPC-DS Q50    |               63.95 |               19.76 |               21.54 |               22.31 |               23.38 |               57.75 |
| TPC-DS Q51    |             6133.84 |             7549.82 |             7553.82 |             6166.95 |             6704.66 |             6885.64 |
| TPC-DS Q52    |              176.66 |              193.60 |              184.30 |              186.35 |              219.60 |              180.79 |
| TPC-DS Q53    |              112.98 |              156.99 |              157.29 |              114.49 |              117.26 |              145.09 |
| TPC-DS Q54    |              922.29 |              846.52 |              846.25 |              940.19 |             1010.20 |              976.47 |
| TPC-DS Q55    |              172.34 |              222.70 |              223.43 |              176.56 |              205.71 |              168.55 |
| TPC-DS Q56    |              112.67 |              133.96 |              133.22 |              108.89 |              111.23 |              113.57 |
| TPC-DS Q57    |             5212.38 |             5774.66 |             5784.64 |             5206.30 |             5334.44 |             5590.80 |
| TPC-DS Q58    |             4294.60 |             6114.23 |             6133.24 |             4480.38 |             5569.93 |             4363.50 |
| TPC-DS Q59    |             6750.51 |             8837.36 |             8883.18 |             6959.70 |             8407.76 |             8752.75 |
| TPC-DS Q60    |              498.83 |              517.82 |              495.52 |              581.38 |              519.49 |              583.64 |
| TPC-DS Q61    |              254.03 |              290.00 |              280.50 |              272.77 |              275.71 |              270.38 |
| TPC-DS Q62    |             1275.46 |             1573.56 |             1578.75 |             1315.50 |             1851.57 |             1529.39 |
| TPC-DS Q63    |              120.68 |              163.29 |              163.54 |              123.55 |              193.60 |              153.65 |
| TPC-DS Q64    |              431.97 |              584.28 |              583.85 |              466.26 |              517.07 |              495.23 |
| TPC-DS Q65    |             4668.79 |             6969.03 |             6976.46 |             4400.03 |             6261.82 |             6321.36 |
| TPC-DS Q66    |              885.44 |             1053.66 |             1045.84 |             1426.60 |              987.69 |              920.49 |
| TPC-DS Q67    |             5211.40 |             6320.24 |             6313.43 |             5188.92 |             6720.76 |             7067.64 |
| TPC-DS Q68    |             2398.74 |             3755.09 |             3771.74 |             2382.21 |             3053.28 |             3783.32 |
| TPC-DS Q69    |              479.13 |              350.04 |              350.59 |              291.50 |              291.31 |              372.21 |
| TPC-DS Q70    |             6129.52 |             8391.57 |             8383.88 |             6085.28 |             7631.11 |             7131.26 |
| TPC-DS Q71    |              380.34 |              406.92 |              397.48 |              367.23 |              324.69 |              399.06 |
| TPC-DS Q72    |              605.83 |              706.76 |              649.18 |              724.52 |              730.75 |              642.09 |
| TPC-DS Q73    |             2115.46 |             3334.72 |             3255.59 |             2208.33 |             3051.38 |             3183.62 |
| TPC-DS Q74    |             4589.22 |             4707.29 |             4739.92 |             4590.12 |             4776.57 |             5287.07 |
| TPC-DS Q75    |             4044.91 |             4320.77 |             4402.11 |             4003.44 |             5927.82 |             4448.09 |
| TPC-DS Q76    |              337.23 |              437.69 |              434.45 |              336.27 |              388.12 |              348.14 |
| TPC-DS Q77    |             4594.87 |             7141.05 |             7139.61 |             4642.87 |             6478.57 |             5440.78 |
| TPC-DS Q78    |             4370.92 |             4891.95 |             4838.08 |             4208.92 |             4600.74 |             5283.93 |
| TPC-DS Q79    |             2349.23 |             3189.66 |             3241.09 |             2372.90 |             4217.20 |             3013.49 |
| TPC-DS Q80    |              382.42 |              575.38 |              575.23 |              401.19 |              528.63 |              402.65 |
| TPC-DS Q81    |              153.92 |              182.01 |              180.62 |              152.33 |              174.52 |              166.69 |
| TPC-DS Q82    |             2923.08 |             3854.88 |             3854.05 |             2942.87 |             4337.46 |             2950.73 |
| TPC-DS Q83    |              694.53 |              885.43 |              884.51 |              737.96 |              753.83 |             1239.71 |
| TPC-DS Q84    |               40.83 |               46.01 |               46.48 |               53.51 |               46.29 |              121.93 |
| TPC-DS Q85    |               97.34 |              367.82 |              368.84 |              184.05 |              152.79 |              110.52 |
| TPC-DS Q86    |              628.83 |              903.70 |              903.21 |              734.29 |              674.08 |              884.11 |
| TPC-DS Q87    |             5603.47 |             6661.79 |             6725.57 |             5578.72 |             6131.65 |             6300.08 |
| TPC-DS Q88    |             9239.54 |            11653.47 |            11588.97 |            11005.10 |            11098.11 |            11407.45 |
| TPC-DS Q89    |             1070.53 |             1194.51 |             1195.13 |             1130.52 |             1145.04 |             1236.09 |
| TPC-DS Q90    |              277.08 |              303.76 |              320.28 |              280.74 |              286.11 |              300.71 |
| TPC-DS Q91    |               14.53 |               13.79 |                9.89 |               21.06 |               20.55 |               22.26 |
| TPC-DS Q92    |                4.29 |                4.47 |                4.19 |                3.97 |                4.16 |                4.17 |
| TPC-DS Q93    |               31.18 |               27.35 |               29.82 |               32.89 |               33.57 |               33.45 |
| TPC-DS Q94    |              137.75 |              175.56 |              170.50 |              150.05 |              161.72 |              162.32 |
| TPC-DS Q95    |              574.31 |              597.35 |              598.75 |              588.27 |             1028.18 |             1491.35 |
| TPC-DS Q96    |              485.98 |              609.09 |              607.65 |              524.59 |              612.19 |              565.53 |
| TPC-DS Q97    |             4320.67 |             5572.87 |             5647.34 |             4579.31 |             4196.66 |             4127.55 |
| TPC-DS Q98    |              658.33 |              890.32 |              908.87 |              698.49 |              664.15 |              659.92 |
| TPC-DS Q99    |             2501.62 |             2859.81 |             2921.43 |             2583.28 |             2535.84 |             3211.12 |

### Errors (failed queries)

No errors

### Warnings (result mismatch)

No warnings

### Monitoring

### Loading phase: SUT deployment

| DBMS            |   CPU [CPUs] |   Max CPU |   Max RAM [Gb] |   Max RAM Cached [Gb] |
|:----------------|-------------:|----------:|---------------:|----------------------:|
| mariadb-1-1-1-1 |       252.28 |      2.01 |           3.96 |                  4.04 |
| mariadb-1-1-2-1 |       252.28 |      2.01 |           3.96 |                  4.04 |

### Benchmarking phase: SUT deployment

| DBMS            |   CPU [CPUs] |   Max CPU |   Max RAM [Gb] |   Max RAM Cached [Gb] |
|:----------------|-------------:|----------:|---------------:|----------------------:|
| mariadb-1-1-1-1 |       259.46 |      1.00 |           4.92 |                  4.93 |
| mariadb-1-1-2-1 |       643.24 |      2.00 |           5.65 |                  5.66 |
| mariadb-1-2-1-1 |       261.49 |      1.00 |           2.63 |                  2.63 |
| mariadb-1-2-2-1 |       662.55 |      2.00 |           3.09 |                  3.10 |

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
