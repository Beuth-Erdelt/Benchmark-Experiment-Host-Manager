## Show Summary

### Workload
TPC-DS Queries SF=3
* Type: tpcds
* Duration: 1363s 
* Code: 1796522602
* This includes the reading queries of TPC-DS.
* This experiment compares run time and resource consumption of TPC-DS queries in different DBMS.
  * TPC-DS (SF=3) data is loaded and benchmark is executed.
  * Query ordering is Q1 - Q99.
  * All instances use the same query parameters.
  * Timeout per query is 1800.
  * Import sets indexes and constraints after loading and recomputes statistics.
  * Load durability is relaxed (-xld; restored after the load).
  * Experiment uses bexhoma version 0.13.5.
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
  * disk:941883
  * datadisk:12125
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
    * code:1796522602
* monetdb-1-1-2-1-1 uses docker image monetdb/monetdb:Dec2025-SP3
  * RAM:2164173156352
  * CPU:INTEL(R) XEON(R) PLATINUM 8570
  * Cores:224
  * host:6.8.0-147-generic
  * node:cl-worker36
  * disk:940640
  * datadisk:12341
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
    * code:1796522602
* monetdb-1-1-2-1-2 uses docker image monetdb/monetdb:Dec2025-SP3
  * RAM:2164173156352
  * CPU:INTEL(R) XEON(R) PLATINUM 8570
  * Cores:224
  * host:6.8.0-147-generic
  * node:cl-worker36
  * disk:940640
  * datadisk:12341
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
    * code:1796522602
* monetdb-1-2-1-1-1 uses docker image monetdb/monetdb:Dec2025-SP3
  * RAM:2164173156352
  * CPU:INTEL(R) XEON(R) PLATINUM 8570
  * Cores:224
  * host:6.8.0-147-generic
  * node:cl-worker36
  * disk:941754
  * datadisk:10220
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
    * code:1796522602
* monetdb-1-2-2-1-1 uses docker image monetdb/monetdb:Dec2025-SP3
  * RAM:2164173156352
  * CPU:INTEL(R) XEON(R) PLATINUM 8570
  * Cores:224
  * host:6.8.0-147-generic
  * node:cl-worker36
  * disk:942671
  * datadisk:10395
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
    * code:1796522602
* monetdb-1-2-2-1-2 uses docker image monetdb/monetdb:Dec2025-SP3
  * RAM:2164173156352
  * CPU:INTEL(R) XEON(R) PLATINUM 8570
  * Cores:224
  * host:6.8.0-147-generic
  * node:cl-worker36
  * disk:942671
  * datadisk:10395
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
    * code:1796522602

### Inherited Loading
* loading skipped, loading times copied from an earlier repetition: MonetDB-1-2

### Data Parameters of Reused Volumes
* MonetDB-1: loading values of the volume: script=Schema, indexing=Index_and_Constraints_and_Statistics

### Ingestion
* MonetDB-1: 39 of 39 units ok

### SUT Container Restarts
* bexhoma-sut-monetdb-1-1796522602-7b545d6b66-lglnv: 0
* bexhoma-sut-monetdb-1-1796522602-8685cb6d6f-djc2t: 0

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
| MonetDB-1-1 |                1 |    3 |      409.00 |           6.00 |            1.00 |        320.00 |           74.00 |              8 |         0 |             | None           |             0 | False         |               26.41 | False               |
| MonetDB-1-2 |                2 |    3 |      409.00 |           6.00 |            1.00 |        320.00 |           74.00 |              8 |         0 |             | None           |             0 | False         |               26.41 | True                |

### Benchmarking

#### Per Connection

| connection        | phase         | job             |   experiment_run |   client |   benchmark_run |   child |   SF |   num_of_queries |   num_of_executions |   time [s] |   Geo Times [s] |   Power@Size [~Q/h] |   Throughput@Size |   tenant_id |
|:------------------|:--------------|:----------------|-----------------:|---------:|----------------:|--------:|-----:|-----------------:|--------------------:|-----------:|----------------:|--------------------:|------------------:|------------:|
| monetdb-1-1-1-1-1 | monetdb-1-1-1 | monetdb-1-1-1-1 |                1 |        1 |               1 |       1 | 3.00 |               99 |                  99 |         33 |            0.09 |           115181.23 |          32400.00 |          -1 |
| monetdb-1-1-2-1-1 | monetdb-1-1-2 | monetdb-1-1-2-1 |                1 |        2 |               1 |       1 | 3.00 |               99 |                  99 |         37 |            0.09 |           122068.56 |          28897.30 |          -1 |
| monetdb-1-1-2-1-2 | monetdb-1-1-2 | monetdb-1-1-2-1 |                1 |        2 |               1 |       2 | 3.00 |               99 |                  99 |         32 |            0.09 |           126290.27 |          33412.50 |          -1 |
| monetdb-1-2-1-1-1 | monetdb-1-2-1 | monetdb-1-2-1-1 |                2 |        1 |               1 |       1 | 3.00 |               99 |                  99 |         69 |            0.12 |            92713.12 |          15495.65 |          -1 |
| monetdb-1-2-2-1-1 | monetdb-1-2-2 | monetdb-1-2-2-1 |                2 |        2 |               1 |       1 | 3.00 |               99 |                  99 |         45 |            0.08 |           131641.03 |          23760.00 |          -1 |
| monetdb-1-2-2-1-2 | monetdb-1-2-2 | monetdb-1-2-2-1 |                2 |        2 |               1 |       2 | 3.00 |               99 |                  99 |         42 |            0.08 |           136133.78 |          25457.14 |          -1 |

#### Per Phase

| DBMS          | phase         |   experiment_run |   client |   benchmark_run |   pod_count |   SF |   num_of_queries |   num_of_executions |   time [s] |   Geo Times [s] |   Power@Size [~Q/h] |   Throughput@Size |   tenant_id |
|:--------------|:--------------|-----------------:|---------:|----------------:|------------:|-----:|-----------------:|--------------------:|-----------:|----------------:|--------------------:|------------------:|------------:|
| monetdb-1-1-1 | monetdb-1-1-1 |                1 |        1 |               1 |           1 | 3.00 |               99 |                  99 |         33 |            0.09 |           115181.23 |          32400.00 |          -1 |
| monetdb-1-1-2 | monetdb-1-1-2 |                1 |        2 |               1 |           2 | 3.00 |              198 |                 198 |         37 |            0.09 |           124161.47 |          57794.59 |          -1 |
| monetdb-1-2-1 | monetdb-1-2-1 |                2 |        1 |               1 |           1 | 3.00 |               99 |                  99 |         69 |            0.12 |            92713.12 |          15495.65 |          -1 |
| monetdb-1-2-2 | monetdb-1-2-2 |                2 |        2 |               1 |           2 | 3.00 |              198 |                 198 |         45 |            0.08 |           133868.56 |          47520.00 |          -1 |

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
| TPC-DS Q1     |               44.47 |               42.59 |               39.94 |              149.63 |               44.58 |               47.40 |
| TPC-DS Q2     |              153.05 |              140.49 |              154.47 |              631.20 |              153.33 |              151.27 |
| TPC-DS Q3     |               32.72 |               41.03 |               40.10 |              788.96 |               52.08 |               45.25 |
| TPC-DS Q4     |             1481.28 |             1769.80 |             1616.25 |             2859.81 |             1246.15 |             1284.05 |
| TPC-DS Q5     |              373.09 |              201.84 |              347.89 |             2696.17 |              142.78 |              119.46 |
| TPC-DS Q6     |               89.42 |               51.22 |               52.03 |               65.55 |               54.09 |               48.16 |
| TPC-DS Q7     |               54.47 |               53.33 |               56.24 |             1666.28 |               48.96 |               56.62 |
| TPC-DS Q8     |               39.30 |               34.19 |               37.03 |               45.53 |               38.33 |               32.47 |
| TPC-DS Q9     |              111.78 |              114.51 |              101.87 |              334.20 |              128.85 |              125.62 |
| TPC-DS Q10    |               32.73 |               41.93 |               25.77 |             5420.78 |               35.65 |               33.32 |
| TPC-DS Q11    |              709.38 |              476.39 |              564.66 |              531.55 |              571.86 |              568.08 |
| TPC-DS Q12    |               31.73 |               28.53 |               23.33 |               42.02 |               16.34 |               18.32 |
| TPC-DS Q13    |               75.02 |              116.60 |               75.48 |              100.20 |               97.35 |               95.84 |
| TPC-DS Q14a+b |             2847.96 |             3013.44 |             3081.81 |             2689.38 |             2401.99 |             2498.94 |
| TPC-DS Q15    |               20.60 |               20.63 |               22.53 |               21.04 |               33.43 |               19.22 |
| TPC-DS Q16    |              120.86 |              158.31 |              136.27 |              289.40 |              162.86 |              142.82 |
| TPC-DS Q17    |              177.13 |              336.88 |              162.65 |              215.27 |              186.07 |              164.91 |
| TPC-DS Q18    |              102.91 |               93.57 |               83.88 |              122.45 |              110.51 |               87.35 |
| TPC-DS Q19    |               82.57 |              159.62 |               56.27 |               69.62 |               59.50 |               59.29 |
| TPC-DS Q20    |               30.02 |               31.87 |               23.49 |               32.32 |               23.82 |               27.96 |
| TPC-DS Q21    |              156.65 |              127.90 |              122.55 |             2195.86 |              114.07 |              110.18 |
| TPC-DS Q22    |             1191.40 |             1111.84 |              986.72 |             1627.54 |             1353.13 |             1155.87 |
| TPC-DS Q23a+b |             2906.96 |             3706.73 |             4206.70 |             3071.63 |             3434.87 |             3193.85 |
| TPC-DS Q24a+b |              444.28 |              270.46 |              490.96 |              306.85 |              300.74 |              278.15 |
| TPC-DS Q25    |              261.53 |              235.28 |              268.63 |              193.01 |              210.42 |              207.14 |
| TPC-DS Q26    |               36.01 |               49.34 |               29.88 |               31.31 |               32.78 |               32.37 |
| TPC-DS Q27    |              218.07 |              369.15 |              195.40 |              191.41 |              148.66 |              164.63 |
| TPC-DS Q28    |               96.72 |              168.19 |               92.99 |               83.02 |               89.69 |              108.93 |
| TPC-DS Q29    |              185.28 |              192.28 |              187.55 |              188.18 |              181.14 |              200.58 |
| TPC-DS Q30    |               13.02 |               13.65 |               11.67 |               24.83 |               10.91 |               14.35 |
| TPC-DS Q31    |              163.14 |              207.72 |              205.32 |              161.79 |              147.20 |              185.35 |
| TPC-DS Q32    |               36.65 |               24.76 |               20.35 |               33.07 |               25.51 |               30.31 |
| TPC-DS Q33    |               35.89 |               28.95 |               27.60 |               34.48 |               38.15 |               31.29 |
| TPC-DS Q34    |               37.38 |               45.54 |               36.87 |               46.55 |               41.25 |               36.80 |
| TPC-DS Q35    |               87.11 |               80.41 |               74.91 |               95.20 |               73.39 |               86.49 |
| TPC-DS Q36    |              162.58 |              162.77 |              158.41 |              162.46 |              140.40 |              159.55 |
| TPC-DS Q37    |              114.56 |               89.41 |               86.69 |              120.53 |              107.92 |               80.07 |
| TPC-DS Q38    |              236.77 |              217.44 |              217.59 |              223.62 |              247.36 |              200.91 |
| TPC-DS Q39a+b |             1018.83 |              925.76 |             1510.11 |              992.98 |              996.77 |             1104.49 |
| TPC-DS Q40    |               84.14 |              118.87 |              110.07 |               39.87 |               34.19 |               38.63 |
| TPC-DS Q41    |                4.61 |                5.91 |                5.58 |                5.22 |                4.70 |                5.36 |
| TPC-DS Q42    |               32.08 |               31.32 |               29.65 |               39.53 |               29.98 |               31.18 |
| TPC-DS Q43    |               72.16 |               80.32 |               62.96 |               69.85 |               62.76 |               76.29 |
| TPC-DS Q44    |              126.12 |              389.28 |               90.08 |              678.50 |               82.19 |               83.61 |
| TPC-DS Q45    |               16.08 |               16.50 |               11.94 |               15.28 |               15.57 |               14.06 |
| TPC-DS Q46    |               85.79 |               85.67 |               72.73 |               61.15 |               51.54 |               56.28 |
| TPC-DS Q47    |              338.16 |              276.69 |              178.18 |              182.41 |              168.17 |              166.38 |
| TPC-DS Q48    |               89.80 |               75.24 |               50.73 |               53.09 |               62.16 |               53.53 |
| TPC-DS Q49    |              124.84 |              257.76 |              130.82 |              305.94 |              126.80 |              123.20 |
| TPC-DS Q50    |              149.15 |              255.54 |              150.58 |              175.42 |              148.36 |              170.68 |
| TPC-DS Q51    |              523.99 |              453.18 |              483.86 |              499.30 |              496.85 |              498.35 |
| TPC-DS Q52    |               28.76 |               27.69 |               26.63 |               39.16 |               34.37 |               43.47 |
| TPC-DS Q53    |               39.27 |               29.17 |               31.82 |               40.60 |               37.56 |               30.76 |
| TPC-DS Q54    |               30.20 |               33.72 |               27.53 |               30.30 |               29.41 |               29.72 |
| TPC-DS Q55    |               20.52 |               29.52 |               20.29 |               33.89 |               27.72 |               26.61 |
| TPC-DS Q56    |               26.87 |               24.72 |               30.17 |               30.20 |               33.12 |               50.36 |
| TPC-DS Q57    |               97.58 |               74.19 |               69.55 |               73.93 |               77.82 |               75.45 |
| TPC-DS Q58    |               73.82 |               41.76 |               40.40 |               72.43 |               74.27 |               42.69 |
| TPC-DS Q59    |              128.73 |              119.90 |              126.29 |              131.69 |              166.32 |              128.98 |
| TPC-DS Q60    |               36.65 |               28.75 |               28.59 |               28.58 |               41.28 |               32.29 |
| TPC-DS Q61    |               53.04 |               50.46 |               52.61 |               54.64 |               50.43 |               54.31 |
| TPC-DS Q62    |               27.11 |               28.88 |               27.97 |               30.18 |               29.57 |               37.82 |
| TPC-DS Q63    |               32.36 |               25.59 |               27.61 |               32.30 |               28.81 |               27.33 |
| TPC-DS Q64    |              441.66 |              314.77 |              323.06 |              807.50 |              307.53 |              389.79 |
| TPC-DS Q65    |              278.19 |              111.91 |              261.48 |              144.85 |              121.25 |              135.00 |
| TPC-DS Q66    |              114.00 |               67.54 |              132.39 |               59.54 |               37.44 |               35.29 |
| TPC-DS Q67    |              643.40 |              548.07 |              759.83 |              489.65 |              453.57 |              431.87 |
| TPC-DS Q68    |               71.52 |               59.64 |               77.63 |               70.49 |               73.52 |               77.87 |
| TPC-DS Q69    |               34.75 |               29.89 |               59.11 |               41.54 |               34.07 |               34.68 |
| TPC-DS Q70    |               78.62 |               79.52 |              184.84 |              107.19 |               72.92 |               79.86 |
| TPC-DS Q71    |               40.76 |               39.92 |               62.03 |               45.44 |               43.62 |               41.83 |
| TPC-DS Q72    |              210.82 |              189.07 |              224.34 |              290.15 |              204.12 |              207.33 |
| TPC-DS Q73    |               32.87 |               38.44 |               35.37 |               36.07 |               43.58 |               28.51 |
| TPC-DS Q74    |              179.53 |              173.17 |              158.95 |              176.00 |              209.08 |              158.12 |
| TPC-DS Q75    |              475.23 |              482.97 |              442.83 |              506.34 |              554.52 |              435.63 |
| TPC-DS Q76    |              301.75 |              306.40 |              292.18 |              355.02 |              300.69 |               64.31 |
| TPC-DS Q77    |               84.22 |              103.09 |               80.38 |              105.06 |              108.07 |              103.32 |
| TPC-DS Q78    |              914.96 |             1522.05 |              792.65 |              870.05 |              798.75 |              879.05 |
| TPC-DS Q79    |               64.54 |               60.73 |               63.58 |               62.68 |               61.72 |               68.95 |
| TPC-DS Q80    |              601.09 |              576.36 |              527.68 |              539.59 |              519.59 |              557.95 |
| TPC-DS Q81    |               43.11 |               27.78 |               26.74 |               39.97 |               24.15 |               27.65 |
| TPC-DS Q82    |              341.27 |               79.80 |               95.85 |              180.28 |               95.16 |               83.77 |
| TPC-DS Q83    |               15.52 |                9.06 |                9.79 |               12.67 |               10.84 |                9.82 |
| TPC-DS Q84    |               49.74 |               12.16 |                7.40 |               45.85 |                8.96 |                8.70 |
| TPC-DS Q85    |               34.93 |               30.28 |               25.80 |               31.62 |               28.33 |               27.43 |
| TPC-DS Q86    |               41.17 |               26.30 |               39.17 |               22.07 |               27.07 |               25.67 |
| TPC-DS Q87    |              492.34 |              197.32 |              243.70 |              213.09 |              220.60 |              261.48 |
| TPC-DS Q88    |              158.12 |               86.19 |               93.81 |               97.28 |               96.92 |              101.59 |
| TPC-DS Q89    |               45.45 |               50.29 |               45.22 |               50.13 |               54.24 |               43.78 |
| TPC-DS Q90    |                9.20 |                9.15 |                9.91 |                9.69 |               11.61 |                8.17 |
| TPC-DS Q91    |               16.67 |               15.23 |               18.75 |               16.03 |               18.76 |               14.75 |
| TPC-DS Q92    |               13.85 |               12.43 |               12.00 |               18.63 |               17.72 |               16.14 |
| TPC-DS Q93    |              136.78 |              131.21 |              126.52 |              147.61 |              133.09 |              125.97 |
| TPC-DS Q94    |               36.66 |               29.82 |               28.23 |               49.48 |               31.97 |               28.30 |
| TPC-DS Q95    |              464.94 |              457.34 |              504.63 |              486.37 |              502.88 |              489.82 |
| TPC-DS Q96    |               13.75 |               16.84 |               14.61 |               14.85 |               15.92 |               19.33 |
| TPC-DS Q97    |              228.28 |              237.77 |              447.60 |              236.14 |              238.45 |              270.66 |
| TPC-DS Q98    |               51.77 |               46.53 |               68.75 |               51.47 |               51.24 |               61.32 |
| TPC-DS Q99    |               41.16 |               37.00 |               98.17 |               43.01 |               40.08 |               41.68 |

### Errors (failed queries)

No errors

### Warnings (result mismatch)

No warnings

### Monitoring

### Loading phase: SUT deployment

| DBMS            |   CPU [CPUs] |   Max CPU |   Max RAM [Gb] |   Max RAM Cached [Gb] |
|:----------------|-------------:|----------:|---------------:|----------------------:|
| monetdb-1-1-1-1 |       283.37 |      1.16 |           6.75 |                  7.53 |
| monetdb-1-1-2-1 |       283.37 |      1.16 |           6.75 |                  7.53 |

### Benchmarking phase: SUT deployment

| DBMS            | CPU [CPUs]   |   Max CPU |   Max RAM [Gb] |   Max RAM Cached [Gb] |
|:----------------|:-------------|----------:|---------------:|----------------------:|
| monetdb-1-1-1-1 | n/a          |      5.34 |          15.83 |                 17.71 |
| monetdb-1-1-2-1 | 155.87       |      3.79 |          19.80 |                 21.68 |
| monetdb-1-2-1-1 | 47.34        |      1.75 |           7.47 |                  7.48 |
| monetdb-1-2-2-1 | 298.78       |      8.15 |          15.01 |                 15.02 |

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
