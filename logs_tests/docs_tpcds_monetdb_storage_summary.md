## Show Summary

### Workload
TPC-DS Queries SF=3
* Type: tpcds
* Duration: 1130s 
* Code: 1796870149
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
  * disk:1108649
  * datadisk:12129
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
    * code:1796870149
* monetdb-1-1-2-1-1 uses docker image monetdb/monetdb:Dec2025-SP3
  * RAM:2164173156352
  * CPU:INTEL(R) XEON(R) PLATINUM 8570
  * Cores:224
  * host:6.8.0-147-generic
  * node:cl-worker36
  * disk:1108649
  * datadisk:12347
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
    * code:1796870149
* monetdb-1-1-2-1-2 uses docker image monetdb/monetdb:Dec2025-SP3
  * RAM:2164173156352
  * CPU:INTEL(R) XEON(R) PLATINUM 8570
  * Cores:224
  * host:6.8.0-147-generic
  * node:cl-worker36
  * disk:1108649
  * datadisk:12347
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
    * code:1796870149
* monetdb-1-2-1-1-1 uses docker image monetdb/monetdb:Dec2025-SP3
  * RAM:2164173156352
  * CPU:INTEL(R) XEON(R) PLATINUM 8570
  * Cores:224
  * host:6.8.0-147-generic
  * node:cl-worker36
  * disk:1108650
  * datadisk:10227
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
    * code:1796870149
* monetdb-1-2-2-1-1 uses docker image monetdb/monetdb:Dec2025-SP3
  * RAM:2164173156352
  * CPU:INTEL(R) XEON(R) PLATINUM 8570
  * Cores:224
  * host:6.8.0-147-generic
  * node:cl-worker36
  * disk:1108651
  * datadisk:10402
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
    * code:1796870149
* monetdb-1-2-2-1-2 uses docker image monetdb/monetdb:Dec2025-SP3
  * RAM:2164173156352
  * CPU:INTEL(R) XEON(R) PLATINUM 8570
  * Cores:224
  * host:6.8.0-147-generic
  * node:cl-worker36
  * disk:1108651
  * datadisk:10402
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
    * code:1796870149

### Inherited Loading
* loading skipped, loading times copied from an earlier repetition: MonetDB-1-2

### Data Parameters of Reused Volumes
* MonetDB-1: loading values of the volume: script=Schema, indexing=Index_and_Constraints_and_Statistics

### Ingestion
* MonetDB-1: 39 of 39 units ok

### SUT Container Restarts
* bexhoma-sut-monetdb-1-1796870149-586c7b648b-frkk9: 0
* bexhoma-sut-monetdb-1-1796870149-7cb88568b7-f77tn: 0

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
| MonetDB-1-1 |                1 |    3 |      444.00 |           3.00 |            1.00 |        375.00 |           56.00 |              8 |         0 |             | None           |             0 | False         |               24.32 | False               |
| MonetDB-1-2 |                2 |    3 |      444.00 |           3.00 |            1.00 |        375.00 |           56.00 |              8 |         0 |             | None           |             0 | False         |               24.32 | True                |

### Benchmarking

#### Per Connection

| connection        | phase         | job             |   experiment_run |   client |   benchmark_run |   child |   SF |   num_of_queries |   num_of_executions |   time [s] |   Geo Times [s] |   Power@Size [~Q/h] |   Throughput@Size |   tenant_id |
|:------------------|:--------------|:----------------|-----------------:|---------:|----------------:|--------:|-----:|-----------------:|--------------------:|-----------:|----------------:|--------------------:|------------------:|------------:|
| monetdb-1-1-1-1-1 | monetdb-1-1-1 | monetdb-1-1-1-1 |                1 |        1 |               1 |       1 | 3.00 |               99 |                  99 |         23 |            0.08 |           135016.01 |          46486.96 |          -1 |
| monetdb-1-1-2-1-1 | monetdb-1-1-2 | monetdb-1-1-2-1 |                1 |        2 |               1 |       1 | 3.00 |               99 |                  99 |         27 |            0.08 |           137434.22 |          39600.00 |          -1 |
| monetdb-1-1-2-1-2 | monetdb-1-1-2 | monetdb-1-1-2-1 |                1 |        2 |               1 |       2 | 3.00 |               99 |                  99 |         25 |            0.08 |           133909.37 |          42768.00 |          -1 |
| monetdb-1-2-1-1-1 | monetdb-1-2-1 | monetdb-1-2-1-1 |                2 |        1 |               1 |       1 | 3.00 |               99 |                  99 |         52 |            0.11 |            98764.04 |          20561.54 |          -1 |
| monetdb-1-2-2-1-1 | monetdb-1-2-2 | monetdb-1-2-2-1 |                2 |        2 |               1 |       1 | 3.00 |               99 |                  99 |         27 |            0.08 |           143048.24 |          39600.00 |          -1 |
| monetdb-1-2-2-1-2 | monetdb-1-2-2 | monetdb-1-2-2-1 |                2 |        2 |               1 |       2 | 3.00 |               99 |                  99 |         28 |            0.08 |           143468.30 |          38185.71 |          -1 |

#### Per Phase

| DBMS          | phase         |   experiment_run |   client |   benchmark_run |   pod_count |   SF |   num_of_queries |   num_of_executions |   time [s] |   Geo Times [s] |   Power@Size [~Q/h] |   Throughput@Size |   tenant_id |
|:--------------|:--------------|-----------------:|---------:|----------------:|------------:|-----:|-----------------:|--------------------:|-----------:|----------------:|--------------------:|------------------:|------------:|
| monetdb-1-1-1 | monetdb-1-1-1 |                1 |        1 |               1 |           1 | 3.00 |               99 |                  99 |         23 |            0.08 |           135016.01 |          46486.96 |          -1 |
| monetdb-1-1-2 | monetdb-1-1-2 |                1 |        2 |               1 |           2 | 3.00 |              198 |                 198 |         27 |            0.08 |           135660.35 |          79200.00 |          -1 |
| monetdb-1-2-1 | monetdb-1-2-1 |                2 |        1 |               1 |           1 | 3.00 |               99 |                  99 |         52 |            0.11 |            98764.04 |          20561.54 |          -1 |
| monetdb-1-2-2 | monetdb-1-2-2 |                2 |        2 |               1 |           2 | 3.00 |              198 |                 198 |         28 |            0.08 |           143258.12 |          76371.43 |          -1 |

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
| TPC-DS Q1     |               73.71 |               58.94 |               57.51 |              193.52 |               59.26 |               58.81 |
| TPC-DS Q2     |              131.95 |              114.77 |              136.96 |              546.80 |              104.68 |              118.62 |
| TPC-DS Q3     |               32.88 |               31.75 |               31.54 |              805.91 |               38.46 |               25.51 |
| TPC-DS Q4     |             1147.78 |             1297.75 |             1226.73 |             3081.51 |             1152.18 |             1134.24 |
| TPC-DS Q5     |              125.60 |              110.43 |              118.53 |             2559.65 |              107.08 |              103.88 |
| TPC-DS Q6     |               54.55 |               57.29 |               42.38 |               65.26 |               48.31 |               43.46 |
| TPC-DS Q7     |               52.21 |               58.80 |               50.81 |             1589.50 |               52.22 |               47.67 |
| TPC-DS Q8     |               34.07 |               40.91 |               30.39 |               47.80 |               34.43 |               34.71 |
| TPC-DS Q9     |               99.54 |              103.56 |              111.29 |              611.07 |              107.79 |              123.37 |
| TPC-DS Q10    |               31.86 |               27.72 |               36.29 |             4836.08 |               32.36 |               28.30 |
| TPC-DS Q11    |              509.46 |              588.34 |              594.33 |              540.48 |              563.28 |              532.61 |
| TPC-DS Q12    |               27.40 |               18.16 |               18.62 |               42.07 |               21.31 |               19.66 |
| TPC-DS Q13    |               69.05 |               72.51 |               75.80 |               87.04 |               75.73 |               72.46 |
| TPC-DS Q14a+b |             2561.36 |             2708.36 |             2511.24 |             2623.47 |             2477.65 |             2346.14 |
| TPC-DS Q15    |               19.19 |               22.14 |               21.55 |               17.30 |               18.89 |               24.68 |
| TPC-DS Q16    |              117.81 |              120.16 |              128.68 |              298.91 |              116.92 |              120.26 |
| TPC-DS Q17    |              161.57 |              176.91 |              201.63 |              238.60 |              189.14 |              158.13 |
| TPC-DS Q18    |              113.64 |              246.96 |              108.95 |              121.11 |               87.56 |               73.64 |
| TPC-DS Q19    |               51.68 |               63.06 |               69.57 |               59.28 |               64.74 |               51.57 |
| TPC-DS Q20    |               24.60 |               29.31 |               31.09 |               26.05 |               32.10 |               21.53 |
| TPC-DS Q21    |              108.78 |              114.76 |              156.28 |             1975.51 |               96.61 |              101.33 |
| TPC-DS Q22    |             1013.24 |             1048.41 |             1022.26 |             1573.81 |             1035.08 |              988.99 |
| TPC-DS Q23a+b |             2275.95 |             2166.66 |             2071.66 |             1975.33 |             2106.64 |             1953.04 |
| TPC-DS Q24a+b |              270.49 |              326.44 |              265.58 |              281.14 |              254.47 |              285.89 |
| TPC-DS Q25    |              199.72 |              183.02 |              217.70 |              189.01 |              211.00 |              182.40 |
| TPC-DS Q26    |               30.41 |               32.67 |               52.09 |               30.74 |               29.07 |               28.16 |
| TPC-DS Q27    |              197.38 |              188.26 |              222.50 |              162.44 |              156.61 |              151.99 |
| TPC-DS Q28    |               90.77 |               89.00 |               93.25 |               88.00 |               91.83 |              116.89 |
| TPC-DS Q29    |              179.43 |              178.09 |              177.52 |              187.90 |              331.64 |              339.41 |
| TPC-DS Q30    |               12.52 |               21.66 |               13.88 |               24.39 |               13.68 |               13.99 |
| TPC-DS Q31    |              150.99 |              143.97 |              158.30 |              157.32 |              255.30 |              135.24 |
| TPC-DS Q32    |               27.22 |               23.25 |               23.63 |               22.62 |               24.87 |               29.57 |
| TPC-DS Q33    |               29.77 |               28.69 |               38.75 |               34.77 |               26.86 |               29.53 |
| TPC-DS Q34    |               36.00 |               38.32 |               35.07 |               38.99 |               39.74 |               41.77 |
| TPC-DS Q35    |               78.06 |               71.15 |               75.04 |               83.95 |               77.91 |               71.84 |
| TPC-DS Q36    |              151.53 |              141.42 |              153.65 |              153.15 |              148.14 |              156.10 |
| TPC-DS Q37    |              110.84 |               64.15 |               72.03 |              118.91 |               85.50 |               60.74 |
| TPC-DS Q38    |              235.41 |              230.66 |              208.09 |              223.42 |              212.90 |              176.04 |
| TPC-DS Q39a+b |             1276.78 |             1230.69 |             1276.10 |             1495.18 |             1263.83 |             1187.76 |
| TPC-DS Q40    |               85.48 |               82.85 |              102.27 |               38.22 |               33.55 |               34.93 |
| TPC-DS Q41    |                5.22 |                6.25 |                5.87 |                9.21 |                4.93 |                5.31 |
| TPC-DS Q42    |               26.59 |               26.93 |               32.82 |               31.20 |               27.91 |               24.64 |
| TPC-DS Q43    |               71.64 |               83.34 |               68.87 |               67.80 |               68.68 |               72.25 |
| TPC-DS Q44    |               81.77 |               82.31 |               78.41 |               74.20 |               77.03 |               77.44 |
| TPC-DS Q45    |               13.90 |               13.72 |               13.03 |               16.20 |               12.53 |               16.16 |
| TPC-DS Q46    |               57.73 |               66.64 |               57.04 |               63.23 |               59.53 |               54.37 |
| TPC-DS Q47    |              218.21 |              228.92 |              219.18 |              212.07 |              194.01 |              225.90 |
| TPC-DS Q48    |               50.88 |               67.74 |               64.55 |               47.94 |               48.89 |               57.00 |
| TPC-DS Q49    |              116.77 |              114.00 |              123.00 |              320.41 |              121.85 |              122.61 |
| TPC-DS Q50    |              146.28 |              161.20 |              162.92 |              140.07 |              151.29 |              144.20 |
| TPC-DS Q51    |              459.54 |              482.57 |              488.85 |              444.23 |              447.93 |              445.69 |
| TPC-DS Q52    |               29.96 |               23.79 |               33.40 |               29.26 |               24.91 |               80.32 |
| TPC-DS Q53    |               32.79 |               27.90 |               25.95 |               34.97 |               26.92 |               31.93 |
| TPC-DS Q54    |               29.85 |               35.64 |               29.73 |               25.81 |               31.10 |               30.15 |
| TPC-DS Q55    |               22.67 |               21.13 |               24.39 |               22.79 |               30.16 |               24.42 |
| TPC-DS Q56    |               51.50 |               23.50 |               30.51 |               36.63 |               31.88 |               26.71 |
| TPC-DS Q57    |               68.78 |               74.55 |               67.24 |               72.26 |               67.80 |               67.92 |
| TPC-DS Q58    |               63.11 |               65.88 |               52.78 |               68.86 |               70.40 |               37.11 |
| TPC-DS Q59    |              122.42 |              121.60 |              124.32 |              130.07 |              121.04 |              124.31 |
| TPC-DS Q60    |               31.52 |               31.61 |               29.58 |               44.75 |               31.85 |               29.92 |
| TPC-DS Q61    |               52.49 |               50.25 |               52.84 |               50.57 |               50.39 |               51.48 |
| TPC-DS Q62    |               27.13 |               31.96 |               28.84 |               30.56 |               25.96 |               28.11 |
| TPC-DS Q63    |               32.67 |               25.98 |               26.60 |               30.61 |               28.28 |               27.25 |
| TPC-DS Q64    |              405.22 |              335.64 |              341.82 |              422.44 |              350.26 |              299.95 |
| TPC-DS Q65    |              128.22 |              124.18 |              136.54 |              122.51 |              102.79 |              132.29 |
| TPC-DS Q66    |               45.39 |               37.00 |               39.34 |               55.06 |               40.38 |               42.13 |
| TPC-DS Q67    |              457.36 |              562.56 |              446.28 |              437.02 |              432.46 |              484.95 |
| TPC-DS Q68    |               56.01 |               76.18 |               67.77 |               61.26 |               67.66 |               67.33 |
| TPC-DS Q69    |               31.02 |               28.99 |               35.30 |               39.60 |               30.86 |               27.70 |
| TPC-DS Q70    |               84.52 |               94.15 |               78.89 |               82.24 |               90.15 |               76.76 |
| TPC-DS Q71    |               33.51 |               42.04 |               47.72 |               42.08 |               38.90 |               44.61 |
| TPC-DS Q72    |              202.34 |              188.90 |              199.30 |              253.89 |              179.76 |              227.16 |
| TPC-DS Q73    |               32.42 |               35.63 |               40.30 |               32.65 |               32.88 |               36.20 |
| TPC-DS Q74    |              182.76 |              192.40 |              344.92 |              174.30 |              172.05 |              198.28 |
| TPC-DS Q75    |              597.13 |              501.37 |              492.40 |              494.61 |              442.60 |              461.58 |
| TPC-DS Q76    |               75.81 |               53.31 |               66.76 |              576.65 |               67.63 |               59.75 |
| TPC-DS Q77    |               88.34 |               88.12 |               93.05 |               92.16 |               80.64 |               82.62 |
| TPC-DS Q78    |              884.78 |              870.71 |              839.99 |              908.98 |              783.76 |              806.90 |
| TPC-DS Q79    |               50.05 |               51.97 |               56.78 |               57.26 |               64.66 |               59.37 |
| TPC-DS Q80    |              619.62 |              563.02 |              600.14 |              537.48 |              541.74 |              582.72 |
| TPC-DS Q81    |               25.83 |               25.45 |               31.26 |               31.75 |               23.34 |               24.12 |
| TPC-DS Q82    |              167.31 |               80.81 |              111.51 |              190.82 |               64.99 |               77.33 |
| TPC-DS Q83    |               12.59 |               10.15 |                9.91 |               11.77 |               12.02 |               12.11 |
| TPC-DS Q84    |               60.36 |               10.67 |                7.90 |               54.41 |                8.81 |                8.38 |
| TPC-DS Q85    |               26.53 |               27.88 |               28.57 |               28.10 |               26.19 |               27.27 |
| TPC-DS Q86    |               28.07 |               26.11 |               21.47 |               23.68 |               25.41 |               23.13 |
| TPC-DS Q87    |              227.95 |              206.62 |              216.83 |              248.83 |              200.83 |              365.73 |
| TPC-DS Q88    |               99.04 |              112.14 |              106.16 |               88.27 |               89.31 |              100.88 |
| TPC-DS Q89    |               46.63 |               54.24 |               44.89 |               44.46 |               46.11 |               48.42 |
| TPC-DS Q90    |                8.94 |                8.78 |                9.54 |               13.01 |                8.16 |                9.64 |
| TPC-DS Q91    |               14.03 |               15.59 |               18.60 |               17.41 |               15.86 |               15.19 |
| TPC-DS Q92    |               13.40 |               12.73 |               12.76 |               11.95 |               20.90 |               14.27 |
| TPC-DS Q93    |              129.83 |              172.89 |              132.71 |              129.67 |              120.84 |              111.76 |
| TPC-DS Q94    |               29.07 |               32.43 |               33.03 |               30.67 |               30.13 |               29.71 |
| TPC-DS Q95    |              472.48 |              418.94 |              460.80 |              453.00 |              419.10 |              419.72 |
| TPC-DS Q96    |               13.71 |               15.38 |               36.07 |               18.18 |               11.84 |               18.44 |
| TPC-DS Q97    |              231.84 |              229.71 |              293.09 |              227.22 |              235.86 |              234.37 |
| TPC-DS Q98    |               50.79 |               50.86 |               50.42 |               48.67 |               55.47 |               45.09 |
| TPC-DS Q99    |               41.91 |               36.29 |               44.72 |               38.37 |               41.06 |               36.45 |

### Errors (failed queries)

No errors

### Warnings (result mismatch)

No warnings

### Monitoring

### Loading phase: SUT deployment

| DBMS            |   CPU [CPUs] |   Max CPU |   Max RAM [Gb] |   Max RAM Cached [Gb] |
|:----------------|-------------:|----------:|---------------:|----------------------:|
| monetdb-1-1-1-1 |       294.81 |      1.05 |           8.48 |                 10.20 |
| monetdb-1-1-2-1 |       294.81 |      1.05 |           8.48 |                 10.20 |

### Benchmarking phase: SUT deployment

| DBMS            | CPU [CPUs]   |   Max CPU |   Max RAM [Gb] |   Max RAM Cached [Gb] |
|:----------------|:-------------|----------:|---------------:|----------------------:|
| monetdb-1-1-1-1 | n/a          |      3.59 |          14.20 |                 16.08 |
| monetdb-1-1-2-1 | n/a          |      6.89 |          19.94 |                 21.82 |
| monetdb-1-2-1-1 | 104.68       |      6.40 |           8.93 |                  8.94 |
| monetdb-1-2-2-1 | n/a          |      2.82 |          13.89 |                 13.90 |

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
