## Show Summary

### Workload
TPC-DS Queries SF=3
* Type: tpcds
* Duration: 1082s 
* Code: 1796942890
* This includes the reading queries of TPC-DS.
* This experiment compares run time and resource consumption of TPC-DS queries in different DBMS.
  * TPC-DS (SF=3) data is loaded and benchmark is executed.
  * Query ordering is Q1 - Q99.
  * All instances use the same query parameters.
  * Timeout per query is 1800.
  * Import sets indexes and constraints after loading and recomputes statistics.
  * Load durability is relaxed (-xld; restored after the load).
  * Experiment uses bexhoma version 0.13.6.
  * System metrics are monitored by a cluster-wide installation for the SUT.
  * Experiment is limited to DBMS ['MonetDB'].
  * Import is handled by 8 processes (pods).
  * Loading is fixed to cl-worker38.
  * Benchmarking is fixed to cl-worker38.
  * SUT is fixed to cl-worker36.
  * Database is persisted to disk of type nvme and size 50Gi. Persistent storage is removed at experiment start.
  * Loading is tested with [1] threads, split into [8] pods.
  * Benchmarking is tested with [1] threads, split into [1] pods.
  * Benchmarking is run as [1, 2] times the number of benchmarking pods.
  * Experiment is run 2 times.
  * Maximum DBMS across the whole cluster is 10.
  * Loading of a configuration is aborted when its SUT and loading pods stay idle (below 0.05 CPUs) for 15 minutes.
  * SUT requests 4 CPU and 128Gi RAM. RAM limit is 128Gi.

### Connections
* monetdb-1-1-1-1-1 uses docker image monetdb/monetdb:Dec2025-SP3
  * RAM:2164173156352
  * CPU:INTEL(R) XEON(R) PLATINUM 8570
  * Cores:224
  * host:6.8.0-147-generic
  * node:cl-worker36
  * disk:1136100
  * datadisk:12123
  * volume_size:49G
  * volume_used:12G
  * cpu_list:0-223
  * requests_cpu:4
  * requests_memory:128Gi
  * limits_memory:128Gi
  * resources_total: 4.0 CPU, 128.0 GiB RAM requested in 1 pods
    * sut: 1 x, 4.0 CPU, 128.0 GiB RAM
  * load_durability: relaxed
  * eval_parameters
    * code:1796942890
* monetdb-1-1-2-1-1 uses docker image monetdb/monetdb:Dec2025-SP3
  * RAM:2164173156352
  * CPU:INTEL(R) XEON(R) PLATINUM 8570
  * Cores:224
  * host:6.8.0-147-generic
  * node:cl-worker36
  * disk:1137092
  * datadisk:12339
  * volume_size:49G
  * volume_used:13G
  * cpu_list:0-223
  * requests_cpu:4
  * requests_memory:128Gi
  * limits_memory:128Gi
  * resources_total: 4.0 CPU, 128.0 GiB RAM requested in 1 pods
    * sut: 1 x, 4.0 CPU, 128.0 GiB RAM
  * load_durability: relaxed
  * eval_parameters
    * code:1796942890
* monetdb-1-1-2-1-2 uses docker image monetdb/monetdb:Dec2025-SP3
  * RAM:2164173156352
  * CPU:INTEL(R) XEON(R) PLATINUM 8570
  * Cores:224
  * host:6.8.0-147-generic
  * node:cl-worker36
  * disk:1137092
  * datadisk:12339
  * volume_size:49G
  * volume_used:13G
  * cpu_list:0-223
  * requests_cpu:4
  * requests_memory:128Gi
  * limits_memory:128Gi
  * resources_total: 4.0 CPU, 128.0 GiB RAM requested in 1 pods
    * sut: 1 x, 4.0 CPU, 128.0 GiB RAM
  * load_durability: relaxed
  * eval_parameters
    * code:1796942890
* monetdb-1-2-1-1-1 uses docker image monetdb/monetdb:Dec2025-SP3
  * RAM:2164173156352
  * CPU:INTEL(R) XEON(R) PLATINUM 8570
  * Cores:224
  * host:6.8.0-147-generic
  * node:cl-worker36
  * disk:1112385
  * datadisk:10218
  * volume_size:49G
  * volume_used:10G
  * cpu_list:0-223
  * requests_cpu:4
  * requests_memory:128Gi
  * limits_memory:128Gi
  * resources_total: 4.0 CPU, 128.0 GiB RAM requested in 1 pods
    * sut: 1 x, 4.0 CPU, 128.0 GiB RAM
  * load_durability: relaxed
  * eval_parameters
    * code:1796942890
* monetdb-1-2-2-1-1 uses docker image monetdb/monetdb:Dec2025-SP3
  * RAM:2164173156352
  * CPU:INTEL(R) XEON(R) PLATINUM 8570
  * Cores:224
  * host:6.8.0-147-generic
  * node:cl-worker36
  * disk:1132685
  * datadisk:10393
  * volume_size:49G
  * volume_used:11G
  * cpu_list:0-223
  * requests_cpu:4
  * requests_memory:128Gi
  * limits_memory:128Gi
  * resources_total: 4.0 CPU, 128.0 GiB RAM requested in 1 pods
    * sut: 1 x, 4.0 CPU, 128.0 GiB RAM
  * load_durability: relaxed
  * eval_parameters
    * code:1796942890
* monetdb-1-2-2-1-2 uses docker image monetdb/monetdb:Dec2025-SP3
  * RAM:2164173156352
  * CPU:INTEL(R) XEON(R) PLATINUM 8570
  * Cores:224
  * host:6.8.0-147-generic
  * node:cl-worker36
  * disk:1132685
  * datadisk:10393
  * volume_size:49G
  * volume_used:11G
  * cpu_list:0-223
  * requests_cpu:4
  * requests_memory:128Gi
  * limits_memory:128Gi
  * resources_total: 4.0 CPU, 128.0 GiB RAM requested in 1 pods
    * sut: 1 x, 4.0 CPU, 128.0 GiB RAM
  * load_durability: relaxed
  * eval_parameters
    * code:1796942890

### Inherited Loading
* loading skipped, loading times copied from an earlier repetition: MonetDB-1-2

### Data Parameters of Reused Volumes
* MonetDB-1: loading values of the volume: script=Schema, indexing=Index_and_Constraints_and_Statistics

### Ingestion
* MonetDB-1: 39 of 39 units ok

### SUT Container Restarts
* bexhoma-sut-monetdb-1-1796942890-665dc984c4-tf5s4: 0
* bexhoma-sut-monetdb-1-1796942890-85d5686579-gxvt9: 0

### Workflow

#### Actual

* DBMS MonetDB-1 - Experiment 1 Client 1: tpcds (1 pods)
* DBMS MonetDB-1 - Experiment 1 Client 2: tpcds (2 pods)
* DBMS MonetDB-1 - Experiment 2 Client 1: tpcds (1 pods)
* DBMS MonetDB-1 - Experiment 2 Client 2: tpcds (2 pods)

#### Planned

* DBMS MonetDB-1 - Experiment 1 Client 1: tpcds (1 pods)
* DBMS MonetDB-1 - Experiment 1 Client 2: tpcds (2 pods)
* DBMS MonetDB-1 - Experiment 2 Client 1: tpcds (1 pods)
* DBMS MonetDB-1 - Experiment 2 Client 2: tpcds (2 pods)

### Loading

#### Per Run

| DBMS        |   experiment_run |   SF |   time_load |   time_preload |   time_generate |   time_ingest |   time_postload |   loading_pods |   threads | tenant_id   | type_tenants   |   num_tenants | vol_tenants   |   Throughput [SF/h] | loading_inherited   |
|:------------|-----------------:|-----:|------------:|---------------:|----------------:|--------------:|----------------:|---------------:|----------:|:------------|:---------------|--------------:|:--------------|--------------------:|:--------------------|
| MonetDB-1-1 |                1 |    3 |      381.00 |           2.00 |            1.00 |        307.00 |           64.00 |              8 |         0 |             | None           |             0 | False         |               28.35 | False               |
| MonetDB-1-2 |                2 |    3 |      381.00 |           2.00 |            1.00 |        307.00 |           64.00 |              8 |         0 |             | None           |             0 | False         |               28.35 | True                |

### Benchmarking

#### Per Connection

| connection        | phase         | job             |   experiment_run |   client |   benchmark_run |   child |   SF |   num_of_queries |   num_of_executions |   time [s] |   Geo Times [s] |   Power@Size [~Q/h] |   Throughput@Size |   tenant_id |
|:------------------|:--------------|:----------------|-----------------:|---------:|----------------:|--------:|-----:|-----------------:|--------------------:|-----------:|----------------:|--------------------:|------------------:|------------:|
| monetdb-1-1-1-1-1 | monetdb-1-1-1 | monetdb-1-1-1-1 |                1 |        1 |               1 |       1 | 3.00 |               99 |                  99 |         27 |            0.08 |           127228.81 |          39600.00 |          -1 |
| monetdb-1-1-2-1-1 | monetdb-1-1-2 | monetdb-1-1-2-1 |                1 |        2 |               1 |       1 | 3.00 |               99 |                  99 |         26 |            0.08 |           127584.74 |          41123.08 |          -1 |
| monetdb-1-1-2-1-2 | monetdb-1-1-2 | monetdb-1-1-2-1 |                1 |        2 |               1 |       2 | 3.00 |               99 |                  99 |         28 |            0.08 |           131983.52 |          38185.71 |          -1 |
| monetdb-1-2-1-1-1 | monetdb-1-2-1 | monetdb-1-2-1-1 |                2 |        1 |               1 |       1 | 3.00 |               99 |                  99 |         56 |            0.11 |            96528.12 |          19092.86 |          -1 |
| monetdb-1-2-2-1-1 | monetdb-1-2-2 | monetdb-1-2-2-1 |                2 |        2 |               1 |       1 | 3.00 |               99 |                  99 |         26 |            0.08 |           127920.30 |          41123.08 |          -1 |
| monetdb-1-2-2-1-2 | monetdb-1-2-2 | monetdb-1-2-2-1 |                2 |        2 |               1 |       2 | 3.00 |               99 |                  99 |         25 |            0.08 |           132104.36 |          42768.00 |          -1 |

#### Per Phase

| DBMS          | phase         |   experiment_run |   client |   benchmark_run |   pod_count |   SF |   num_of_queries |   num_of_executions |   time [s] |   Geo Times [s] |   Power@Size [~Q/h] |   Throughput@Size |   tenant_id |
|:--------------|:--------------|-----------------:|---------:|----------------:|------------:|-----:|-----------------:|--------------------:|-----------:|----------------:|--------------------:|------------------:|------------:|
| monetdb-1-1-1 | monetdb-1-1-1 |                1 |        1 |               1 |           1 | 3.00 |               99 |                  99 |         27 |            0.08 |           127228.81 |          39600.00 |          -1 |
| monetdb-1-1-2 | monetdb-1-1-2 |                1 |        2 |               1 |           2 | 3.00 |              198 |                 198 |         28 |            0.08 |           129765.49 |          76371.43 |          -1 |
| monetdb-1-2-1 | monetdb-1-2-1 |                2 |        1 |               1 |           1 | 3.00 |               99 |                  99 |         56 |            0.11 |            96528.12 |          19092.86 |          -1 |
| monetdb-1-2-2 | monetdb-1-2-2 |                2 |        2 |               1 |           2 | 3.00 |              198 |                 198 |         26 |            0.08 |           129995.50 |          82246.15 |          -1 |

#### Query Completion per Phase

| phase         |   pods | TPC-DS Q1   | TPC-DS Q2   | TPC-DS Q3   | TPC-DS Q4   | TPC-DS Q5   | TPC-DS Q6   | TPC-DS Q7   | TPC-DS Q8   | TPC-DS Q9   | TPC-DS Q10   | TPC-DS Q11   | TPC-DS Q12   | TPC-DS Q13   | TPC-DS Q14a+b   | TPC-DS Q15   | TPC-DS Q16   | TPC-DS Q17   | TPC-DS Q18   | TPC-DS Q19   | TPC-DS Q20   | TPC-DS Q21   | TPC-DS Q22   | TPC-DS Q23a+b   | TPC-DS Q24a+b   | TPC-DS Q25   | TPC-DS Q26   | TPC-DS Q27   | TPC-DS Q28   | TPC-DS Q29   | TPC-DS Q30   | TPC-DS Q31   | TPC-DS Q32   | TPC-DS Q33   | TPC-DS Q34   | TPC-DS Q35   | TPC-DS Q36   | TPC-DS Q37   | TPC-DS Q38   | TPC-DS Q39a+b   | TPC-DS Q40   | TPC-DS Q41   | TPC-DS Q42   | TPC-DS Q43   | TPC-DS Q44   | TPC-DS Q45   | TPC-DS Q46   | TPC-DS Q47   | TPC-DS Q48   | TPC-DS Q49   | TPC-DS Q50   | TPC-DS Q51   | TPC-DS Q52   | TPC-DS Q53   | TPC-DS Q54   | TPC-DS Q55   | TPC-DS Q56   | TPC-DS Q57   | TPC-DS Q58   | TPC-DS Q59   | TPC-DS Q60   | TPC-DS Q61   | TPC-DS Q62   | TPC-DS Q63   | TPC-DS Q64   | TPC-DS Q65   | TPC-DS Q66   | TPC-DS Q67   | TPC-DS Q68   | TPC-DS Q69   | TPC-DS Q70   | TPC-DS Q71   | TPC-DS Q72   | TPC-DS Q73   | TPC-DS Q74   | TPC-DS Q75   | TPC-DS Q76   | TPC-DS Q77   | TPC-DS Q78   | TPC-DS Q79   | TPC-DS Q80   | TPC-DS Q81   | TPC-DS Q82   | TPC-DS Q83   | TPC-DS Q84   | TPC-DS Q85   | TPC-DS Q86   | TPC-DS Q87   | TPC-DS Q88   | TPC-DS Q89   | TPC-DS Q90   | TPC-DS Q91   | TPC-DS Q92   | TPC-DS Q93   | TPC-DS Q94   | TPC-DS Q95   | TPC-DS Q96   | TPC-DS Q97   | TPC-DS Q98   | TPC-DS Q99   | complete   |
|:--------------|-------:|:------------|:------------|:------------|:------------|:------------|:------------|:------------|:------------|:------------|:-------------|:-------------|:-------------|:-------------|:----------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:----------------|:----------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:----------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-----------|
| monetdb-1-1-1 |      1 | 1/1         | 1/1         | 1/1         | 1/1         | 1/1         | 1/1         | 1/1         | 1/1         | 1/1         | 1/1          | 1/1          | 1/1          | 1/1          | 1/1             | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1             | 1/1             | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1             | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | yes        |
| monetdb-1-1-2 |      2 | 2/2         | 2/2         | 2/2         | 2/2         | 2/2         | 2/2         | 2/2         | 2/2         | 2/2         | 2/2          | 2/2          | 2/2          | 2/2          | 2/2             | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2             | 2/2             | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2             | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | yes        |
| monetdb-1-2-1 |      1 | 1/1         | 1/1         | 1/1         | 1/1         | 1/1         | 1/1         | 1/1         | 1/1         | 1/1         | 1/1          | 1/1          | 1/1          | 1/1          | 1/1             | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1             | 1/1             | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1             | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | yes        |
| monetdb-1-2-2 |      2 | 2/2         | 2/2         | 2/2         | 2/2         | 2/2         | 2/2         | 2/2         | 2/2         | 2/2         | 2/2          | 2/2          | 2/2          | 2/2          | 2/2             | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2             | 2/2             | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2             | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | yes        |

Pods that completed each query, out of the pods the phase ran (`completed/pods`). Counted per phase, so a failure in one phase does not change another phase's row. `complete` = every pod completed every active query.

### Latency of Timer Execution [ms]
| Queries       |   monetdb-1-1-1-1-1 |   monetdb-1-1-2-1-1 |   monetdb-1-1-2-1-2 |   monetdb-1-2-1-1-1 |   monetdb-1-2-2-1-1 |   monetdb-1-2-2-1-2 |
|:--------------|--------------------:|--------------------:|--------------------:|--------------------:|--------------------:|--------------------:|
| TPC-DS Q1     |               58.74 |               47.27 |               55.56 |              149.28 |               48.03 |               50.98 |
| TPC-DS Q2     |              150.92 |              127.18 |              127.63 |              525.43 |              112.86 |              108.65 |
| TPC-DS Q3     |               36.14 |               37.25 |               22.05 |              806.47 |               36.89 |               36.55 |
| TPC-DS Q4     |             1356.59 |             1360.55 |             1617.85 |             3062.63 |             1161.69 |             1165.78 |
| TPC-DS Q5     |              141.76 |              116.51 |              107.22 |             2627.20 |              115.56 |              108.32 |
| TPC-DS Q6     |               58.93 |               51.11 |               49.75 |               78.47 |               51.95 |               43.83 |
| TPC-DS Q7     |               56.12 |               51.60 |               58.51 |             1231.62 |               49.79 |               49.81 |
| TPC-DS Q8     |               42.70 |               42.06 |               36.16 |               47.43 |               37.15 |               30.95 |
| TPC-DS Q9     |              111.30 |              124.04 |              124.71 |              357.53 |              103.49 |              101.01 |
| TPC-DS Q10    |               27.63 |               37.65 |               25.36 |             5235.01 |               34.38 |               26.65 |
| TPC-DS Q11    |              524.59 |              714.52 |              783.82 |              530.55 |              555.97 |              499.23 |
| TPC-DS Q12    |               25.24 |               46.74 |               16.25 |               41.78 |               22.56 |               25.37 |
| TPC-DS Q13    |               70.90 |               82.32 |               68.30 |               89.96 |               76.31 |               72.86 |
| TPC-DS Q14a+b |             2573.63 |             2965.60 |             2512.45 |             2998.42 |             2408.46 |             2231.27 |
| TPC-DS Q15    |               20.01 |               22.10 |               20.22 |               19.67 |               24.63 |               29.24 |
| TPC-DS Q16    |              141.14 |              111.85 |              123.80 |              309.94 |              138.70 |              129.94 |
| TPC-DS Q17    |              179.16 |              214.84 |              166.52 |              206.02 |              230.45 |              155.05 |
| TPC-DS Q18    |              125.73 |               95.15 |              109.01 |              102.50 |               86.50 |              101.13 |
| TPC-DS Q19    |               64.24 |               54.17 |               60.28 |               65.92 |               58.77 |               50.31 |
| TPC-DS Q20    |               23.13 |               22.39 |               29.77 |               25.52 |               30.56 |               23.78 |
| TPC-DS Q21    |              122.57 |              113.57 |              129.25 |             2018.39 |              104.65 |              108.28 |
| TPC-DS Q22    |             1170.61 |             1061.29 |             1036.27 |             1680.74 |              973.29 |             1027.56 |
| TPC-DS Q23a+b |             3714.26 |             3232.55 |             3756.15 |             2833.13 |             3142.23 |             2853.59 |
| TPC-DS Q24a+b |              287.45 |              281.26 |              329.23 |              282.84 |              307.32 |              330.89 |
| TPC-DS Q25    |              200.00 |              190.73 |              193.07 |              201.92 |              224.28 |              195.84 |
| TPC-DS Q26    |               30.42 |               32.20 |               31.45 |               31.16 |               29.60 |               33.97 |
| TPC-DS Q27    |              188.06 |              199.55 |              134.18 |              144.87 |              150.12 |              180.62 |
| TPC-DS Q28    |              126.97 |              113.97 |              102.43 |               89.06 |              112.12 |              113.54 |
| TPC-DS Q29    |              177.80 |              199.10 |              214.32 |              201.19 |              225.10 |              215.79 |
| TPC-DS Q30    |               14.47 |               21.13 |               23.92 |               24.41 |               17.10 |               18.96 |
| TPC-DS Q31    |              187.56 |              201.94 |              149.90 |              160.68 |              160.97 |              168.09 |
| TPC-DS Q32    |               21.10 |               23.03 |               29.67 |               21.07 |               23.62 |               61.47 |
| TPC-DS Q33    |               27.15 |               29.04 |               31.64 |               33.43 |               31.45 |               23.34 |
| TPC-DS Q34    |               36.16 |               41.46 |               41.96 |               43.54 |               41.52 |               39.85 |
| TPC-DS Q35    |               95.08 |               97.77 |               83.88 |               91.54 |               75.16 |               69.89 |
| TPC-DS Q36    |              144.18 |              145.32 |              133.86 |              152.37 |              146.91 |              152.24 |
| TPC-DS Q37    |              126.75 |               87.28 |               94.39 |              110.23 |              107.94 |              100.76 |
| TPC-DS Q38    |              242.09 |              270.93 |              245.46 |              211.80 |              220.25 |              212.03 |
| TPC-DS Q39a+b |             1064.23 |             1010.08 |             1139.67 |              980.20 |             1049.78 |             1012.16 |
| TPC-DS Q40    |               89.94 |               93.37 |              119.89 |               35.97 |               34.83 |               41.16 |
| TPC-DS Q41    |                5.11 |                5.28 |                5.97 |                4.39 |                4.27 |                5.66 |
| TPC-DS Q42    |               37.80 |               38.23 |               34.30 |               24.71 |               53.73 |               31.40 |
| TPC-DS Q43    |              112.87 |              119.28 |              108.98 |              107.39 |              187.55 |              188.55 |
| TPC-DS Q44    |               51.67 |               50.52 |               70.12 |               51.08 |               59.97 |               56.29 |
| TPC-DS Q45    |               10.97 |               11.76 |               14.22 |               13.19 |               17.54 |               18.60 |
| TPC-DS Q46    |               51.30 |               59.63 |               55.92 |               77.01 |               56.56 |               55.72 |
| TPC-DS Q47    |              220.55 |              185.05 |              178.07 |              181.31 |              183.76 |              187.30 |
| TPC-DS Q48    |               50.12 |               56.01 |               53.75 |               46.61 |               62.39 |               64.82 |
| TPC-DS Q49    |              133.92 |              135.66 |              192.78 |              286.71 |              129.35 |              119.37 |
| TPC-DS Q50    |              143.52 |              128.37 |              152.93 |              140.21 |              196.41 |              236.65 |
| TPC-DS Q51    |              503.55 |              526.12 |              838.00 |              512.33 |              489.02 |              440.35 |
| TPC-DS Q52    |               32.77 |               40.05 |               31.03 |               33.81 |               38.26 |               31.60 |
| TPC-DS Q53    |               36.58 |               25.77 |               37.71 |               39.33 |               28.80 |               27.65 |
| TPC-DS Q54    |               27.57 |               35.43 |               28.99 |               30.59 |               30.32 |               27.48 |
| TPC-DS Q55    |               23.80 |               27.33 |               29.95 |               27.33 |               26.66 |               23.91 |
| TPC-DS Q56    |               37.99 |               24.86 |               26.60 |               34.41 |               25.88 |               26.93 |
| TPC-DS Q57    |               56.89 |               65.86 |               64.39 |               64.35 |               58.47 |               57.02 |
| TPC-DS Q58    |               76.68 |               98.42 |               38.22 |               69.69 |               68.56 |               44.04 |
| TPC-DS Q59    |              124.94 |              139.12 |              125.57 |              120.49 |              176.05 |              204.52 |
| TPC-DS Q60    |               32.58 |               31.58 |               36.02 |               32.18 |               35.96 |               32.69 |
| TPC-DS Q61    |               52.76 |               62.16 |               55.43 |               49.30 |               56.55 |               60.04 |
| TPC-DS Q62    |               25.17 |               32.56 |               28.13 |               38.60 |               48.00 |               47.97 |
| TPC-DS Q63    |               31.36 |               32.51 |               31.49 |               34.11 |               32.01 |               32.76 |
| TPC-DS Q64    |              495.64 |              658.25 |              436.30 |              538.80 |              444.04 |              434.28 |
| TPC-DS Q65    |              153.68 |              189.73 |              169.70 |              143.15 |              171.56 |              176.71 |
| TPC-DS Q66    |               45.05 |               43.35 |               35.05 |               47.32 |               38.87 |               37.02 |
| TPC-DS Q67    |              489.68 |              478.19 |              459.23 |              537.96 |              527.74 |              470.23 |
| TPC-DS Q68    |               62.31 |               64.39 |               67.42 |              120.37 |               65.56 |               66.69 |
| TPC-DS Q69    |               37.50 |               35.97 |               36.31 |               83.40 |               34.54 |               34.76 |
| TPC-DS Q70    |               97.27 |               86.79 |               98.64 |              101.60 |               68.00 |               73.27 |
| TPC-DS Q71    |               39.19 |               37.23 |               43.63 |               43.16 |               42.63 |               45.49 |
| TPC-DS Q72    |              212.24 |              206.14 |              238.45 |              272.52 |              346.31 |              313.79 |
| TPC-DS Q73    |               75.76 |               38.57 |               36.49 |               32.41 |               49.77 |               54.29 |
| TPC-DS Q74    |              601.00 |              649.91 |              689.43 |              611.35 |              616.38 |              614.55 |
| TPC-DS Q75    |              566.96 |              512.22 |              489.91 |              451.66 |              472.99 |              497.41 |
| TPC-DS Q76    |               60.24 |               63.27 |               50.05 |              676.97 |               69.63 |               69.50 |
| TPC-DS Q77    |               81.02 |               82.72 |               90.01 |               85.99 |               95.04 |              104.93 |
| TPC-DS Q78    |              837.18 |              834.55 |              868.56 |              860.45 |              870.76 |             1014.33 |
| TPC-DS Q79    |               58.83 |               85.62 |               70.47 |               61.09 |              109.75 |               60.29 |
| TPC-DS Q80    |              574.92 |              535.72 |              595.07 |              606.39 |              536.05 |              527.33 |
| TPC-DS Q81    |               23.07 |               26.79 |               27.85 |               32.48 |               32.45 |               21.82 |
| TPC-DS Q82    |              181.18 |              101.85 |               72.99 |              196.61 |               85.65 |               99.35 |
| TPC-DS Q83    |               11.94 |               11.92 |               10.17 |               12.39 |                8.24 |                9.34 |
| TPC-DS Q84    |               41.41 |               12.27 |                7.96 |               40.73 |                9.74 |                7.51 |
| TPC-DS Q85    |               28.91 |               26.30 |               27.98 |               31.47 |               25.26 |               23.54 |
| TPC-DS Q86    |               23.38 |               26.92 |               26.24 |               29.25 |               22.16 |               22.65 |
| TPC-DS Q87    |              222.61 |              227.36 |              300.25 |              243.36 |              192.64 |              185.64 |
| TPC-DS Q88    |               93.92 |               90.78 |               84.86 |               87.12 |               82.25 |               87.88 |
| TPC-DS Q89    |               46.83 |               55.87 |               47.82 |               48.38 |               49.66 |               48.32 |
| TPC-DS Q90    |               10.46 |                9.06 |               11.12 |               10.08 |               11.08 |                7.92 |
| TPC-DS Q91    |               14.93 |               15.62 |               11.83 |               15.31 |               12.33 |               12.06 |
| TPC-DS Q92    |               25.45 |               14.08 |               12.07 |               13.49 |               15.13 |               13.94 |
| TPC-DS Q93    |              180.19 |              155.69 |              140.25 |              150.66 |              159.35 |              156.53 |
| TPC-DS Q94    |               30.87 |               34.33 |               26.53 |               29.39 |               38.78 |               35.59 |
| TPC-DS Q95    |              474.47 |              456.58 |              478.42 |              494.66 |              910.42 |              881.48 |
| TPC-DS Q96    |               15.78 |               15.80 |               22.06 |               17.23 |               24.44 |               13.26 |
| TPC-DS Q97    |              237.93 |              261.71 |              246.09 |              266.05 |              419.30 |              405.61 |
| TPC-DS Q98    |               46.49 |               57.13 |               40.40 |               45.73 |               56.01 |               55.14 |
| TPC-DS Q99    |               38.70 |               44.89 |               41.47 |               37.61 |               47.62 |               52.89 |

### Errors (failed queries)

No errors

### Warnings (result mismatch)

No warnings

### Monitoring

### Loading phase: SUT deployment

| DBMS            |   CPU [CPUs] |   Max CPU |   Max RAM [Gb] |   Max RAM Cached [Gb] |
|:----------------|-------------:|----------:|---------------:|----------------------:|
| monetdb-1-1-1-1 |       272.38 |      1.31 |           6.97 |                  7.88 |
| monetdb-1-1-2-1 |       272.38 |      1.31 |           6.97 |                  7.88 |

### Benchmarking phase: SUT deployment

| DBMS            | CPU [CPUs]   |   Max CPU |   Max RAM [Gb] |   Max RAM Cached [Gb] |
|:----------------|:-------------|----------:|---------------:|----------------------:|
| monetdb-1-1-1-1 | n/a          |      0.02 |          10.59 |                 12.47 |
| monetdb-1-1-2-1 | n/a          |      1.52 |          19.60 |                 21.48 |
| monetdb-1-2-1-1 | 37.21        |     10.59 |           6.55 |                  6.56 |
| monetdb-1-2-2-1 | n/a          |      0.01 |          11.66 |                 11.67 |

### Missing Monitoring Metrics
* CPU Throttling Rate [s/s] for connection monetdb-1-1-1-1 (bexhoma-metrics-monetdb-1-1-1-1-benchmarking.log, expected: series exists only while non-zero)
* CPU Throttled Time [s] for connection monetdb-1-1-1-1 (bexhoma-metrics-monetdb-1-1-1-1-benchmarking.log, expected: series exists only while non-zero)
* CPU Throttling Rate [s/s] for connection monetdb-1-1-1-1 (bexhoma-metrics-monetdb-1-1-1-1-loading.log, expected: series exists only while non-zero)
* CPU Throttled Time [s] for connection monetdb-1-1-1-1 (bexhoma-metrics-monetdb-1-1-1-1-loading.log, expected: series exists only while non-zero)
* CPU Throttling Rate [s/s] for connection monetdb-1-1-2-1 (bexhoma-metrics-monetdb-1-1-2-1-benchmarking.log, expected: series exists only while non-zero)
* CPU Throttled Time [s] for connection monetdb-1-1-2-1 (bexhoma-metrics-monetdb-1-1-2-1-benchmarking.log, expected: series exists only while non-zero)
* CPU Throttling Rate [s/s] for connection monetdb-1-2-1-1 (bexhoma-metrics-monetdb-1-2-1-1-benchmarking.log, expected: series exists only while non-zero)
* CPU Throttled Time [s] for connection monetdb-1-2-1-1 (bexhoma-metrics-monetdb-1-2-1-1-benchmarking.log, expected: series exists only while non-zero)
* CPU Throttling Rate [s/s] for connection monetdb-1-2-2-1 (bexhoma-metrics-monetdb-1-2-2-1-benchmarking.log, expected: series exists only while non-zero)
* CPU Throttled Time [s] for connection monetdb-1-2-2-1 (bexhoma-metrics-monetdb-1-2-2-1-benchmarking.log, expected: series exists only while non-zero)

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
