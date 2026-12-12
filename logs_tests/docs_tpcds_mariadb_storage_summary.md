## Show Summary

### Workload
TPC-DS Queries SF=1
* Type: tpcds
* Duration: 2306s 
* Code: 1796927427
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
  * disk:1236810
  * datadisk:4474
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
    * code:1796927427
* mariadb-1-1-2-1-1 uses docker image mariadb:12.3.3
  * RAM:2164173156352
  * CPU:INTEL(R) XEON(R) PLATINUM 8570
  * Cores:224
  * host:6.8.0-147-generic
  * node:cl-worker36
  * disk:1112371
  * datadisk:4474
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
    * code:1796927427
* mariadb-1-1-2-1-2 uses docker image mariadb:12.3.3
  * RAM:2164173156352
  * CPU:INTEL(R) XEON(R) PLATINUM 8570
  * Cores:224
  * host:6.8.0-147-generic
  * node:cl-worker36
  * disk:1112371
  * datadisk:4474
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
    * code:1796927427
* mariadb-1-2-1-1-1 uses docker image mariadb:12.3.3
  * RAM:2164173156352
  * CPU:INTEL(R) XEON(R) PLATINUM 8570
  * Cores:224
  * host:6.8.0-147-generic
  * node:cl-worker36
  * disk:1209979
  * datadisk:4475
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
    * code:1796927427
* mariadb-1-2-2-1-1 uses docker image mariadb:12.3.3
  * RAM:2164173156352
  * CPU:INTEL(R) XEON(R) PLATINUM 8570
  * Cores:224
  * host:6.8.0-147-generic
  * node:cl-worker36
  * disk:1235945
  * datadisk:4475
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
    * code:1796927427
* mariadb-1-2-2-1-2 uses docker image mariadb:12.3.3
  * RAM:2164173156352
  * CPU:INTEL(R) XEON(R) PLATINUM 8570
  * Cores:224
  * host:6.8.0-147-generic
  * node:cl-worker36
  * disk:1235945
  * datadisk:4475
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
    * code:1796927427

### Inherited Loading
* loading skipped, loading times copied from an earlier repetition: MariaDB-1-2

### Data Parameters of Reused Volumes
* MariaDB-1: DDL values of the volume: histograms=off, row_format=default
* MariaDB-1: loading values of the volume: script=Schema, indexing=Index_and_Constraints_and_Statistics

### Ingestion
* MariaDB-1: 39 of 39 units ok

### SUT Container Restarts
* bexhoma-sut-mariadb-1-1796927427-84767c894b-mwhqz: 0
* bexhoma-sut-mariadb-1-1796927427-59b6759fc9-tx8k7: 0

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
| MariaDB-1-1 |                1 |    1 |      186.00 |           2.00 |            0.00 |         78.00 |           98.00 |              8 |         0 |             | None           |             0 | False         |               19.35 | False               |
| MariaDB-1-2 |                2 |    1 |      186.00 |           2.00 |            0.00 |         78.00 |           98.00 |              8 |         0 |             | None           |             0 | False         |               19.35 | True                |

### Benchmarking

#### Per Connection

| connection        | phase         | job             |   experiment_run |   client |   benchmark_run |   child |   SF |   num_of_queries |   num_of_executions |   time [s] |   Geo Times [s] |   Power@Size [~Q/h] |   Throughput@Size |   tenant_id |
|:------------------|:--------------|:----------------|-----------------:|---------:|----------------:|--------:|-----:|-----------------:|--------------------:|-----------:|----------------:|--------------------:|------------------:|------------:|
| mariadb-1-1-1-1-1 | mariadb-1-1-1 | mariadb-1-1-1-1 |                1 |        1 |               1 |       1 | 1.00 |               99 |                  99 |        307 |            0.68 |             5417.47 |           1160.91 |          -1 |
| mariadb-1-1-2-1-1 | mariadb-1-1-2 | mariadb-1-1-2-1 |                1 |        2 |               1 |       1 | 1.00 |               99 |                  99 |        364 |            0.73 |             5044.07 |            979.12 |          -1 |
| mariadb-1-1-2-1-2 | mariadb-1-1-2 | mariadb-1-1-2-1 |                1 |        2 |               1 |       2 | 1.00 |               99 |                  99 |        363 |            0.73 |             4995.87 |            981.82 |          -1 |
| mariadb-1-2-1-1-1 | mariadb-1-2-1 | mariadb-1-2-1-1 |                2 |        1 |               1 |       1 | 1.00 |               99 |                  99 |        323 |            0.74 |             4946.61 |           1103.41 |          -1 |
| mariadb-1-2-2-1-1 | mariadb-1-2-2 | mariadb-1-2-2-1 |                2 |        2 |               1 |       1 | 1.00 |               99 |                  99 |        365 |            0.75 |             4874.68 |            976.44 |          -1 |
| mariadb-1-2-2-1-2 | mariadb-1-2-2 | mariadb-1-2-2-1 |                2 |        2 |               1 |       2 | 1.00 |               99 |                  99 |        364 |            0.74 |             4957.59 |            979.12 |          -1 |

#### Per Phase

| DBMS          | phase         |   experiment_run |   client |   benchmark_run |   pod_count |   SF |   num_of_queries |   num_of_executions |   time [s] |   Geo Times [s] |   Power@Size [~Q/h] |   Throughput@Size |   tenant_id |
|:--------------|:--------------|-----------------:|---------:|----------------:|------------:|-----:|-----------------:|--------------------:|-----------:|----------------:|--------------------:|------------------:|------------:|
| mariadb-1-1-1 | mariadb-1-1-1 |                1 |        1 |               1 |           1 | 1.00 |               99 |                  99 |        307 |            0.68 |             5417.47 |           1160.91 |          -1 |
| mariadb-1-1-2 | mariadb-1-1-2 |                1 |        2 |               1 |           2 | 1.00 |              198 |                 198 |        364 |            0.73 |             5019.91 |           1958.24 |          -1 |
| mariadb-1-2-1 | mariadb-1-2-1 |                2 |        1 |               1 |           1 | 1.00 |               99 |                  99 |        323 |            0.74 |             4946.61 |           1103.41 |          -1 |
| mariadb-1-2-2 | mariadb-1-2-2 |                2 |        2 |               1 |           2 | 1.00 |              198 |                 198 |        365 |            0.74 |             4915.96 |           1952.88 |          -1 |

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
| TPC-DS Q1     |               15.45 |               19.62 |               21.82 |               40.64 |               20.90 |               21.84 |
| TPC-DS Q2     |             3902.80 |             3693.26 |             3514.18 |             9338.29 |             3556.75 |             3581.74 |
| TPC-DS Q3     |               11.42 |               11.44 |               10.82 |              153.57 |               11.88 |               10.93 |
| TPC-DS Q4     |             9132.18 |             9505.48 |             9379.50 |             9876.07 |             9357.83 |             9250.76 |
| TPC-DS Q5     |             7375.46 |             8776.14 |             8814.34 |             6988.78 |             7726.71 |             7832.61 |
| TPC-DS Q6     |              791.74 |              914.97 |              940.66 |              714.58 |              812.57 |              848.85 |
| TPC-DS Q7     |             2803.68 |             3981.97 |             3976.69 |             2617.75 |             3567.96 |             3465.45 |
| TPC-DS Q8     |              288.13 |              305.98 |              306.68 |              257.17 |              271.81 |              262.29 |
| TPC-DS Q9     |             3500.92 |             3300.14 |             3490.03 |             3265.80 |             3315.28 |             3312.66 |
| TPC-DS Q10    |               93.41 |               69.04 |               66.73 |             1022.77 |               57.99 |               47.44 |
| TPC-DS Q11    |             6345.52 |             6612.65 |             6420.25 |             6269.62 |             6853.05 |             6671.12 |
| TPC-DS Q12    |              188.63 |              250.82 |              259.18 |              185.34 |              182.76 |              183.12 |
| TPC-DS Q13    |              794.84 |             1073.65 |             1073.53 |              824.23 |              783.14 |              763.64 |
| TPC-DS Q14a+b |            41401.63 |            52241.13 |            52163.21 |            41136.13 |            48868.87 |            48798.41 |
| TPC-DS Q15    |              124.44 |              113.37 |              132.09 |              122.51 |              114.40 |              119.51 |
| TPC-DS Q16    |             7312.97 |             9031.79 |             9049.67 |             7986.20 |             9611.89 |             9596.57 |
| TPC-DS Q17    |              540.58 |              691.41 |              694.49 |              537.55 |              539.26 |              537.59 |
| TPC-DS Q18    |             1476.17 |             1966.48 |             1966.18 |             1473.27 |             1875.76 |             1862.48 |
| TPC-DS Q19    |              220.78 |              203.35 |              187.96 |              188.41 |              190.80 |              185.12 |
| TPC-DS Q20    |              351.01 |              495.27 |              494.25 |              339.40 |              361.10 |              372.97 |
| TPC-DS Q21    |              957.25 |             1299.17 |             1299.36 |             1827.83 |              969.30 |              864.68 |
| TPC-DS Q22    |            13199.94 |            16902.37 |            16882.41 |            18705.93 |            17559.80 |            17418.76 |
| TPC-DS Q23a+b |            48279.33 |            58498.03 |            58359.63 |            50700.40 |            60243.91 |            60263.62 |
| TPC-DS Q24a+b |               16.10 |               13.25 |               16.49 |               16.54 |               16.74 |               13.02 |
| TPC-DS Q25    |              113.33 |               67.58 |               92.02 |               91.99 |              117.22 |              117.32 |
| TPC-DS Q26    |              624.09 |              629.41 |              698.50 |              639.56 |              848.82 |              846.98 |
| TPC-DS Q27    |             2492.88 |             3273.82 |             3266.39 |             2497.29 |             3622.06 |             3756.19 |
| TPC-DS Q28    |             2549.56 |             2558.74 |             2561.05 |             2658.24 |             2553.75 |             2549.75 |
| TPC-DS Q29    |               37.14 |               38.66 |               40.89 |               43.43 |               38.76 |               32.80 |
| TPC-DS Q30    |               75.61 |               74.62 |               74.96 |               76.21 |               88.55 |               88.45 |
| TPC-DS Q31    |              978.36 |             1000.83 |             1009.72 |             1039.12 |             1194.62 |             1224.28 |
| TPC-DS Q32    |                4.18 |                4.12 |                4.35 |                4.26 |                4.04 |                4.14 |
| TPC-DS Q33    |               99.16 |               98.77 |              108.69 |              106.91 |              143.87 |              143.45 |
| TPC-DS Q34    |             2349.39 |             3118.30 |             3083.73 |             2410.56 |             3031.81 |             3023.77 |
| TPC-DS Q35    |              883.74 |              848.34 |              947.40 |              924.01 |             1130.15 |             1135.98 |
| TPC-DS Q36    |             2233.13 |             2923.59 |             2900.59 |             2301.86 |             3230.62 |             3395.42 |
| TPC-DS Q37    |             2937.06 |             3142.84 |             3212.89 |             3033.31 |             3422.22 |             3301.69 |
| TPC-DS Q38    |             5489.79 |             6650.31 |             6602.72 |             5495.25 |             6592.28 |             6550.98 |
| TPC-DS Q39a+b |              969.79 |             1048.75 |             1047.05 |              994.85 |             1136.47 |             1138.28 |
| TPC-DS Q40    |              131.34 |              127.94 |              129.86 |              136.71 |              202.17 |              213.38 |
| TPC-DS Q41    |              396.65 |              397.05 |              396.75 |              404.50 |              396.36 |              404.07 |
| TPC-DS Q42    |              162.21 |              157.54 |              152.89 |              164.75 |              321.86 |              232.67 |
| TPC-DS Q43    |             1194.61 |             1234.94 |             1255.59 |             1270.49 |             1457.93 |             1445.85 |
| TPC-DS Q44    |             1057.36 |             1189.46 |             1055.04 |             1091.63 |             1057.40 |             1063.10 |
| TPC-DS Q45    |              100.72 |               95.66 |               95.93 |               98.56 |              115.03 |              112.23 |
| TPC-DS Q46    |             2415.23 |             3234.82 |             3110.88 |             2551.64 |             3158.86 |             3169.29 |
| TPC-DS Q47    |            11527.68 |            13821.00 |            13639.95 |            11644.67 |            13482.28 |            13540.60 |
| TPC-DS Q48    |              866.44 |              816.62 |              821.96 |             1124.11 |              909.73 |              853.52 |
| TPC-DS Q49    |               98.80 |               79.49 |               83.40 |               85.47 |               95.46 |               95.18 |
| TPC-DS Q50    |               20.62 |               19.59 |               20.10 |               21.12 |               19.13 |               19.15 |
| TPC-DS Q51    |             6237.04 |             7095.23 |             6924.94 |             6357.64 |             7158.21 |             7182.81 |
| TPC-DS Q52    |              181.39 |              173.22 |              175.27 |              182.50 |              186.44 |              167.75 |
| TPC-DS Q53    |               97.98 |               98.44 |               97.78 |               97.63 |              315.06 |              315.64 |
| TPC-DS Q54    |              986.08 |              851.00 |              949.85 |              860.13 |              921.45 |              925.39 |
| TPC-DS Q55    |              163.53 |              166.22 |              151.23 |              159.76 |              211.20 |              211.02 |
| TPC-DS Q56    |              254.09 |              243.25 |              242.37 |              245.29 |              270.65 |              270.90 |
| TPC-DS Q57    |             4834.58 |             4993.73 |             4955.27 |             4976.99 |             5181.05 |             5153.92 |
| TPC-DS Q58    |             4267.18 |             5770.09 |             5379.49 |             4270.67 |             5781.05 |             6249.12 |
| TPC-DS Q59    |             6882.45 |             8255.98 |             8470.60 |             6740.42 |             8406.12 |             8289.40 |
| TPC-DS Q60    |              366.63 |              296.07 |              295.62 |              321.31 |              311.10 |              308.23 |
| TPC-DS Q61    |              288.28 |              270.94 |              267.65 |              277.02 |              296.70 |              280.22 |
| TPC-DS Q62    |             1313.39 |             1374.09 |             1351.84 |             1323.62 |             1471.16 |             1494.07 |
| TPC-DS Q63    |              109.97 |              149.02 |              129.21 |              106.49 |              126.28 |              107.17 |
| TPC-DS Q64    |              558.43 |              513.94 |              511.04 |              665.78 |              535.99 |              513.72 |
| TPC-DS Q65    |             4351.29 |             5904.38 |             5827.05 |             4557.87 |             5755.61 |             5949.34 |
| TPC-DS Q66    |              900.95 |              888.07 |              905.57 |             1357.99 |             1016.58 |              952.08 |
| TPC-DS Q67    |             5293.07 |             5751.92 |             6012.03 |             5404.55 |             5805.73 |             5817.13 |
| TPC-DS Q68    |             2391.92 |             3169.73 |             2823.27 |             2387.16 |             3005.06 |             3037.10 |
| TPC-DS Q69    |                1.32 |                1.85 |                1.92 |                2.14 |                1.63 |                1.83 |
| TPC-DS Q70    |             5986.91 |             7678.56 |             7933.88 |             6281.97 |             7791.46 |             7684.91 |
| TPC-DS Q71    |              319.83 |              316.39 |              347.58 |              335.32 |              358.19 |              323.61 |
| TPC-DS Q72    |              621.76 |              646.99 |              602.84 |              591.63 |              653.11 |              623.04 |
| TPC-DS Q73    |             2184.54 |             2564.09 |             2635.65 |             2092.57 |             2695.18 |             2686.93 |
| TPC-DS Q74    |             4677.79 |             5619.96 |             5580.74 |             4595.07 |             5083.64 |             5046.06 |
| TPC-DS Q75    |             4083.85 |             4366.98 |             4306.01 |             4019.47 |             4700.80 |             4567.76 |
| TPC-DS Q76    |              339.45 |              367.39 |              464.24 |              343.15 |              345.21 |              352.68 |
| TPC-DS Q77    |             4676.88 |             6007.46 |             6210.74 |             4664.16 |             5827.74 |             5761.11 |
| TPC-DS Q78    |             4240.31 |             4314.91 |             4283.47 |             4798.02 |             4939.14 |             4999.76 |
| TPC-DS Q79    |             2439.25 |             2951.73 |             2846.93 |             2516.52 |             2830.64 |             2884.11 |
| TPC-DS Q80    |              418.77 |              395.66 |              491.88 |              404.11 |              459.27 |              428.40 |
| TPC-DS Q81    |               76.25 |               70.36 |               70.47 |               72.68 |               73.94 |               66.93 |
| TPC-DS Q82    |             2934.09 |             3162.24 |             3239.43 |             2993.54 |             3399.14 |             3293.64 |
| TPC-DS Q83    |              696.31 |              863.68 |              687.58 |              827.78 |              727.88 |              722.96 |
| TPC-DS Q84    |               40.93 |               39.79 |               39.89 |               40.51 |               39.17 |               36.52 |
| TPC-DS Q85    |              126.79 |               96.41 |               97.01 |               97.03 |              100.10 |               97.31 |
| TPC-DS Q86    |              631.95 |              834.94 |              789.25 |              939.41 |              744.56 |              762.05 |
| TPC-DS Q87    |             5390.10 |             6422.16 |             6581.51 |             5279.65 |             6409.59 |             6379.19 |
| TPC-DS Q88    |            17394.55 |            25220.15 |            25042.73 |            17238.46 |            24040.81 |            24070.54 |
| TPC-DS Q89    |             1081.55 |             1113.42 |             1095.44 |             1088.72 |             1254.27 |             1343.71 |
| TPC-DS Q90    |              108.96 |              104.24 |              102.80 |              109.17 |               85.04 |               82.26 |
| TPC-DS Q91    |               20.96 |               13.37 |               13.42 |               22.30 |               12.91 |               12.25 |
| TPC-DS Q92    |                4.21 |                4.52 |                4.17 |                3.92 |                4.04 |                4.23 |
| TPC-DS Q93    |               34.75 |               27.37 |               27.28 |               28.64 |               26.12 |               27.04 |
| TPC-DS Q94    |              371.49 |              367.78 |              363.08 |              367.31 |              357.36 |              345.67 |
| TPC-DS Q95    |              590.97 |              599.99 |              598.59 |              581.01 |              576.63 |              582.08 |
| TPC-DS Q96    |             2031.60 |             2281.46 |             2287.44 |             1917.59 |             2516.35 |             2496.89 |
| TPC-DS Q97    |             4088.94 |             5148.65 |             4807.75 |             4221.29 |             4688.79 |             4701.95 |
| TPC-DS Q98    |              663.08 |              829.00 |              916.24 |              668.11 |              680.01 |              678.93 |
| TPC-DS Q99    |             2521.48 |             2660.47 |             2797.72 |             2518.82 |             2957.85 |             2961.89 |

### Errors (failed queries)

No errors

### Warnings (result mismatch)

No warnings

### Monitoring

### Loading phase: SUT deployment

| DBMS            |   CPU [CPUs] |   Max CPU |   Max RAM [Gb] |   Max RAM Cached [Gb] |
|:----------------|-------------:|----------:|---------------:|----------------------:|
| mariadb-1-1-1-1 |       232.66 |      4.08 |           3.70 |                  3.74 |
| mariadb-1-1-2-1 |       232.66 |      4.08 |           3.70 |                  3.74 |

### Benchmarking phase: SUT deployment

| DBMS            |   CPU [CPUs] |   Max CPU |   Max RAM [Gb] |   Max RAM Cached [Gb] |
|:----------------|-------------:|----------:|---------------:|----------------------:|
| mariadb-1-1-1-1 |       283.46 |      1.00 |           4.46 |                  4.48 |
| mariadb-1-1-2-1 |       685.60 |      2.00 |           4.52 |                  4.54 |
| mariadb-1-2-1-1 |       264.40 |      1.00 |           2.68 |                  2.68 |
| mariadb-1-2-2-1 |       676.14 |      2.00 |           2.95 |                  2.95 |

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
