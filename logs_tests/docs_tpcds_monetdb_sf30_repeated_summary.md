## Show Summary

### Workload
TPC-DS Queries SF=30
* Type: tpcds
* Duration: 2746s 
* Code: 1797087910
* This includes the reading queries of TPC-DS.
* This experiment compares run time and resource consumption of TPC-DS queries in different DBMS.
  * TPC-DS (SF=30) data is loaded and benchmark is executed.
  * Query ordering is Q1 - Q99.
  * All instances use the same query parameters.
  * Timeout per query is 14400.
  * Data transfer volume per query is also measured.
  * Import sets indexes and constraints after loading and recomputes statistics.
  * Load durability is relaxed (-xld; restored after the load).
  * Experiment uses bexhoma version 0.14.0.
  * System metrics are monitored by a cluster-wide installation for the SUT.
  * Experiment is limited to DBMS ['MonetDB'].
  * Import is handled by 8 processes (pods).
  * Database is persisted to disk of type nvme and size 3000Gi.
  * Loading is tested with [8] threads, split into [8] pods.
  * Benchmarking is tested with [1] threads, split into [1] pods.
  * Benchmarking is run as [1, 1] times the number of benchmarking pods.
  * Experiment is run 2 times.
  * Maximum DBMS across the whole cluster is 10.
  * Loading of a configuration is aborted when its SUT and loading pods stay idle (below 0.05 CPUs) for 15 minutes.
  * SUT requests 4 CPU and 900Gi RAM. RAM limit is 1024Gi.

### Connections
* monetdb-1-1-1-1-1 uses docker image monetdb/monetdb:Dec2025-SP3
  * RAM:2164173156352
  * CPU:INTEL(R) XEON(R) PLATINUM 8570
  * Cores:224
  * host:6.8.0-147-generic
  * node:cl-worker36
  * disk:776543
  * datadisk:76789
  * volume_size:2.9T
  * volume_used:75G
  * cpu_list:0-223
  * requests_cpu:4
  * requests_memory:900Gi
  * limits_memory:1024Gi
  * resources_total: 4.0 CPU, 900.0 GiB RAM requested in 1 pods
    * sut: 1 x, 4.0 CPU, 900.0 GiB RAM
  * eval_parameters
    * code:1797087910
* monetdb-1-1-2-1-1 uses docker image monetdb/monetdb:Dec2025-SP3
  * RAM:2164173156352
  * CPU:INTEL(R) XEON(R) PLATINUM 8570
  * Cores:224
  * host:6.8.0-147-generic
  * node:cl-worker36
  * disk:776745
  * datadisk:75365
  * volume_size:2.9T
  * volume_used:74G
  * cpu_list:0-223
  * requests_cpu:4
  * requests_memory:900Gi
  * limits_memory:1024Gi
  * resources_total: 4.0 CPU, 900.0 GiB RAM requested in 1 pods
    * sut: 1 x, 4.0 CPU, 900.0 GiB RAM
  * eval_parameters
    * code:1797087910
* monetdb-1-2-1-1-1 uses docker image monetdb/monetdb:Dec2025-SP3
  * RAM:2164173156352
  * CPU:INTEL(R) XEON(R) PLATINUM 8570
  * Cores:224
  * host:6.8.0-147-generic
  * node:cl-worker36
  * disk:776543
  * datadisk:75365
  * volume_size:2.9T
  * volume_used:74G
  * cpu_list:0-223
  * requests_cpu:4
  * requests_memory:900Gi
  * limits_memory:1024Gi
  * resources_total: 4.0 CPU, 900.0 GiB RAM requested in 1 pods
    * sut: 1 x, 4.0 CPU, 900.0 GiB RAM
  * eval_parameters
    * code:1797087910
* monetdb-1-2-2-1-1 uses docker image monetdb/monetdb:Dec2025-SP3
  * RAM:2164173156352
  * CPU:INTEL(R) XEON(R) PLATINUM 8570
  * Cores:224
  * host:6.8.0-147-generic
  * node:cl-worker36
  * disk:776547
  * datadisk:75365
  * volume_size:2.9T
  * volume_used:74G
  * cpu_list:0-223
  * requests_cpu:4
  * requests_memory:900Gi
  * limits_memory:1024Gi
  * resources_total: 4.0 CPU, 900.0 GiB RAM requested in 1 pods
    * sut: 1 x, 4.0 CPU, 900.0 GiB RAM
  * eval_parameters
    * code:1797087910

### Reused Storage
* loading skipped, loading times inherited from an earlier experiment: MonetDB-1

### Data Parameters of Reused Volumes
* MonetDB-1: loading values of the volume: script=Schema, indexing=Index_and_Constraints_and_Statistics

### SUT Container Restarts
* bexhoma-sut-monetdb-1-1797087910-6cc4c8b877-4xm66: 0
* bexhoma-sut-monetdb-1-1797087910-7c4d8f7c86-q6r2r: 0

### Workflow

#### Actual

* DBMS MonetDB-1 - Experiment 1 Client 1: tpcds (1 pods)
* DBMS MonetDB-1 - Experiment 1 Client 2: tpcds (1 pods)
* DBMS MonetDB-1 - Experiment 2 Client 1: tpcds (1 pods)
* DBMS MonetDB-1 - Experiment 2 Client 2: tpcds (1 pods)

#### Planned

* DBMS MonetDB-1 - Experiment 1 Client 1: tpcds (1 pods)
* DBMS MonetDB-1 - Experiment 1 Client 2: tpcds (1 pods)
* DBMS MonetDB-1 - Experiment 2 Client 1: tpcds (1 pods)
* DBMS MonetDB-1 - Experiment 2 Client 2: tpcds (1 pods)

### Loading

#### Per Run

| DBMS        |   experiment_run |   SF |   time_load |   time_preload |   time_generate |   time_ingest |   time_postload |   loading_pods |   threads | tenant_id   | type_tenants   |   num_tenants | vol_tenants   |   Throughput [SF/h] | loading_inherited   |
|:------------|-----------------:|-----:|------------:|---------------:|----------------:|--------------:|----------------:|---------------:|----------:|:------------|:---------------|--------------:|:--------------|--------------------:|:--------------------|
| MonetDB-1-1 |                1 |   30 |     1024.00 |           3.00 |            1.00 |        539.00 |          462.00 |              0 |         0 |             | None           |             0 | False         |              105.47 | True                |
| MonetDB-1-2 |                2 |   30 |     1024.00 |           3.00 |            1.00 |        539.00 |          462.00 |              0 |         0 |             | None           |             0 | False         |              105.47 | True                |

### Benchmarking

#### Per Connection

| connection        | phase         | job             |   experiment_run |   client |   benchmark_run |   child |    SF |   num_of_queries |   num_of_executions |   time [s] |   Geo Times [s] |   Power@Size [~Q/h] |   Throughput@Size |   tenant_id |
|:------------------|:--------------|:----------------|-----------------:|---------:|----------------:|--------:|------:|-----------------:|--------------------:|-----------:|----------------:|--------------------:|------------------:|------------:|
| monetdb-1-1-1-1-1 | monetdb-1-1-1 | monetdb-1-1-1-1 |                1 |        1 |               1 |       1 | 30.00 |               99 |                  99 |        608 |            0.83 |           135157.83 |          17585.53 |          -1 |
| monetdb-1-1-2-1-1 | monetdb-1-1-2 | monetdb-1-1-2-1 |                1 |        2 |               1 |       1 | 30.00 |               99 |                  99 |        541 |            0.63 |           176009.78 |          19763.40 |          -1 |
| monetdb-1-2-1-1-1 | monetdb-1-2-1 | monetdb-1-2-1-1 |                2 |        1 |               1 |       1 | 30.00 |               99 |                  99 |        605 |            0.83 |           134945.77 |          17672.73 |          -1 |
| monetdb-1-2-2-1-1 | monetdb-1-2-2 | monetdb-1-2-2-1 |                2 |        2 |               1 |       1 | 30.00 |               99 |                  99 |        528 |            0.62 |           180117.49 |          20250.00 |          -1 |

#### Per Phase

| DBMS          | phase         |   experiment_run |   client |   benchmark_run |   pod_count |    SF |   num_of_queries |   num_of_executions |   time [s] |   Geo Times [s] |   Power@Size [~Q/h] |   Throughput@Size |   tenant_id |
|:--------------|:--------------|-----------------:|---------:|----------------:|------------:|------:|-----------------:|--------------------:|-----------:|----------------:|--------------------:|------------------:|------------:|
| monetdb-1-1-1 | monetdb-1-1-1 |                1 |        1 |               1 |           1 | 30.00 |               99 |                  99 |        608 |            0.83 |           135157.83 |          17585.53 |          -1 |
| monetdb-1-1-2 | monetdb-1-1-2 |                1 |        2 |               1 |           1 | 30.00 |               99 |                  99 |        541 |            0.63 |           176009.78 |          19763.40 |          -1 |
| monetdb-1-2-1 | monetdb-1-2-1 |                2 |        1 |               1 |           1 | 30.00 |               99 |                  99 |        605 |            0.83 |           134945.77 |          17672.73 |          -1 |
| monetdb-1-2-2 | monetdb-1-2-2 |                2 |        2 |               1 |           1 | 30.00 |               99 |                  99 |        528 |            0.62 |           180117.49 |          20250.00 |          -1 |

#### Query Completion per Phase

| phase         |   pods | TPC-DS Q1   | TPC-DS Q2   | TPC-DS Q3   | TPC-DS Q4   | TPC-DS Q5   | TPC-DS Q6   | TPC-DS Q7   | TPC-DS Q8   | TPC-DS Q9   | TPC-DS Q10   | TPC-DS Q11   | TPC-DS Q12   | TPC-DS Q13   | TPC-DS Q14a+b   | TPC-DS Q15   | TPC-DS Q16   | TPC-DS Q17   | TPC-DS Q18   | TPC-DS Q19   | TPC-DS Q20   | TPC-DS Q21   | TPC-DS Q22   | TPC-DS Q23a+b   | TPC-DS Q24a+b   | TPC-DS Q25   | TPC-DS Q26   | TPC-DS Q27   | TPC-DS Q28   | TPC-DS Q29   | TPC-DS Q30   | TPC-DS Q31   | TPC-DS Q32   | TPC-DS Q33   | TPC-DS Q34   | TPC-DS Q35   | TPC-DS Q36   | TPC-DS Q37   | TPC-DS Q38   | TPC-DS Q39a+b   | TPC-DS Q40   | TPC-DS Q41   | TPC-DS Q42   | TPC-DS Q43   | TPC-DS Q44   | TPC-DS Q45   | TPC-DS Q46   | TPC-DS Q47   | TPC-DS Q48   | TPC-DS Q49   | TPC-DS Q50   | TPC-DS Q51   | TPC-DS Q52   | TPC-DS Q53   | TPC-DS Q54   | TPC-DS Q55   | TPC-DS Q56   | TPC-DS Q57   | TPC-DS Q58   | TPC-DS Q59   | TPC-DS Q60   | TPC-DS Q61   | TPC-DS Q62   | TPC-DS Q63   | TPC-DS Q64   | TPC-DS Q65   | TPC-DS Q66   | TPC-DS Q67   | TPC-DS Q68   | TPC-DS Q69   | TPC-DS Q70   | TPC-DS Q71   | TPC-DS Q72   | TPC-DS Q73   | TPC-DS Q74   | TPC-DS Q75   | TPC-DS Q76   | TPC-DS Q77   | TPC-DS Q78   | TPC-DS Q79   | TPC-DS Q80   | TPC-DS Q81   | TPC-DS Q82   | TPC-DS Q83   | TPC-DS Q84   | TPC-DS Q85   | TPC-DS Q86   | TPC-DS Q87   | TPC-DS Q88   | TPC-DS Q89   | TPC-DS Q90   | TPC-DS Q91   | TPC-DS Q92   | TPC-DS Q93   | TPC-DS Q94   | TPC-DS Q95   | TPC-DS Q96   | TPC-DS Q97   | TPC-DS Q98   | TPC-DS Q99   | complete   |
|:--------------|-------:|:------------|:------------|:------------|:------------|:------------|:------------|:------------|:------------|:------------|:-------------|:-------------|:-------------|:-------------|:----------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:----------------|:----------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:----------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-----------|
| monetdb-1-1-1 |      1 | 1/1         | 1/1         | 1/1         | 1/1         | 1/1         | 1/1         | 1/1         | 1/1         | 1/1         | 1/1          | 1/1          | 1/1          | 1/1          | 1/1             | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1             | 1/1             | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1             | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | yes        |
| monetdb-1-1-2 |      1 | 1/1         | 1/1         | 1/1         | 1/1         | 1/1         | 1/1         | 1/1         | 1/1         | 1/1         | 1/1          | 1/1          | 1/1          | 1/1          | 1/1             | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1             | 1/1             | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1             | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | yes        |
| monetdb-1-2-1 |      1 | 1/1         | 1/1         | 1/1         | 1/1         | 1/1         | 1/1         | 1/1         | 1/1         | 1/1         | 1/1          | 1/1          | 1/1          | 1/1          | 1/1             | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1             | 1/1             | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1             | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | yes        |
| monetdb-1-2-2 |      1 | 1/1         | 1/1         | 1/1         | 1/1         | 1/1         | 1/1         | 1/1         | 1/1         | 1/1         | 1/1          | 1/1          | 1/1          | 1/1          | 1/1             | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1             | 1/1             | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1             | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | yes        |

Pods that completed each query, out of the pods the phase ran (`completed/pods`). Counted per phase, so a failure in one phase does not change another phase's row. `complete` = every pod completed every active query.

### Latency of Timer Execution [ms]
| Queries       |   monetdb-1-1-1-1-1 |   monetdb-1-1-2-1-1 |   monetdb-1-2-1-1-1 |   monetdb-1-2-2-1-1 |
|:--------------|--------------------:|--------------------:|--------------------:|--------------------:|
| TPC-DS Q1     |             1164.29 |              206.87 |             1304.04 |              169.86 |
| TPC-DS Q2     |             3375.18 |             1354.85 |             3943.42 |             1331.60 |
| TPC-DS Q3     |             2336.29 |              125.89 |             2807.02 |              111.71 |
| TPC-DS Q4     |            24716.65 |            16707.70 |            25224.37 |            15444.17 |
| TPC-DS Q5     |            16855.02 |             1632.21 |            20128.83 |             1393.89 |
| TPC-DS Q6     |              619.01 |              301.39 |              579.01 |              323.97 |
| TPC-DS Q7     |             4806.32 |              572.07 |             5739.39 |              400.45 |
| TPC-DS Q8     |             3612.55 |              474.21 |             4049.13 |              320.84 |
| TPC-DS Q9     |             1310.02 |              587.41 |             1309.69 |              578.93 |
| TPC-DS Q10    |            18518.41 |              309.83 |            20793.24 |              170.85 |
| TPC-DS Q11    |             7270.51 |             6305.80 |             7050.57 |             6895.35 |
| TPC-DS Q12    |              237.74 |              121.33 |              240.70 |              121.21 |
| TPC-DS Q13    |              455.88 |              473.16 |              474.14 |              386.95 |
| TPC-DS Q14a+b |            31920.49 |            33092.69 |            31718.56 |            36918.54 |
| TPC-DS Q15    |              187.79 |              123.79 |              181.91 |              123.27 |
| TPC-DS Q16    |            46654.40 |            41571.00 |            47989.28 |            40193.38 |
| TPC-DS Q17    |             3443.39 |             1937.95 |             4137.04 |             2254.62 |
| TPC-DS Q18    |             1957.63 |              900.28 |             1906.60 |              932.09 |
| TPC-DS Q19    |              184.86 |              166.46 |              148.26 |              172.91 |
| TPC-DS Q20    |               93.39 |              127.37 |              161.45 |               98.07 |
| TPC-DS Q21    |             2183.64 |              104.93 |             2118.72 |               97.14 |
| TPC-DS Q22    |             1822.66 |             1069.98 |             1822.50 |             1008.26 |
| TPC-DS Q23a+b |            51552.77 |            48921.70 |            49939.52 |            50163.32 |
| TPC-DS Q24a+b |            14968.93 |            15226.00 |            13994.92 |            15748.79 |
| TPC-DS Q25    |             2421.40 |             2458.40 |             2401.83 |             2863.41 |
| TPC-DS Q26    |              185.56 |              171.82 |              187.25 |              189.81 |
| TPC-DS Q27    |             1386.76 |             1305.20 |             1302.88 |             1476.07 |
| TPC-DS Q28    |              625.81 |              653.80 |              607.77 |              559.53 |
| TPC-DS Q29    |             1763.71 |             1468.16 |             1657.15 |             1481.89 |
| TPC-DS Q30    |               74.43 |               71.98 |               70.92 |               72.89 |
| TPC-DS Q31    |             2370.02 |             1541.63 |             2528.60 |             1837.34 |
| TPC-DS Q32    |              159.72 |              147.13 |              178.97 |              188.62 |
| TPC-DS Q33    |              153.81 |              131.27 |              127.02 |              132.31 |
| TPC-DS Q34    |              312.71 |              107.56 |              311.68 |              106.02 |
| TPC-DS Q35    |              707.88 |              681.35 |              701.99 |              686.60 |
| TPC-DS Q36    |             1460.94 |             1540.03 |             1434.53 |             1551.44 |
| TPC-DS Q37    |              480.67 |              522.92 |              444.86 |              433.86 |
| TPC-DS Q38    |             2497.63 |             2417.23 |             2794.75 |             2454.46 |
| TPC-DS Q39a+b |             1505.29 |             1358.23 |             1328.97 |             1173.47 |
| TPC-DS Q40    |              450.15 |              350.94 |              432.86 |              331.66 |
| TPC-DS Q41    |                5.20 |                5.17 |                5.28 |                4.53 |
| TPC-DS Q42    |              134.25 |              101.89 |              102.22 |               70.28 |
| TPC-DS Q43    |              303.96 |              306.13 |              315.38 |              296.62 |
| TPC-DS Q44    |              202.68 |              236.16 |              211.91 |              221.87 |
| TPC-DS Q45    |              101.54 |              132.41 |              131.78 |              126.77 |
| TPC-DS Q46    |              176.51 |              195.50 |              221.32 |              204.40 |
| TPC-DS Q47    |             1143.81 |              927.07 |             1129.31 |              941.92 |
| TPC-DS Q48    |              212.10 |              213.25 |              234.56 |              210.97 |
| TPC-DS Q49    |             3889.69 |             1800.19 |             4030.66 |             1951.56 |
| TPC-DS Q50    |              632.29 |              617.38 |              594.03 |              589.78 |
| TPC-DS Q51    |             2356.49 |             2398.61 |             2428.04 |             2434.83 |
| TPC-DS Q52    |               72.39 |              105.58 |               97.88 |               68.56 |
| TPC-DS Q53    |               89.92 |               97.36 |               98.13 |               88.83 |
| TPC-DS Q54    |               97.24 |               88.16 |               85.29 |               90.46 |
| TPC-DS Q55    |               74.63 |               76.13 |               71.40 |               72.53 |
| TPC-DS Q56    |              251.05 |              151.13 |              140.77 |              190.79 |
| TPC-DS Q57    |              150.99 |              215.63 |              147.39 |              146.97 |
| TPC-DS Q58    |              569.11 |              535.64 |              554.90 |              551.08 |
| TPC-DS Q59    |             1104.23 |             1119.49 |             1062.87 |             1154.71 |
| TPC-DS Q60    |              197.99 |              186.95 |              183.37 |              180.14 |
| TPC-DS Q61    |              159.69 |              156.97 |              171.40 |              164.55 |
| TPC-DS Q62    |              437.24 |              364.37 |              417.88 |              386.58 |
| TPC-DS Q63    |              105.42 |               95.84 |              108.05 |               96.10 |
| TPC-DS Q64    |             5006.45 |             2374.60 |             4861.05 |             2551.21 |
| TPC-DS Q65    |             1161.40 |             1166.48 |             1142.69 |             1158.85 |
| TPC-DS Q66    |             1186.86 |             1198.42 |             1109.42 |             1291.07 |
| TPC-DS Q67    |             5672.34 |             5254.18 |             5261.33 |             5312.21 |
| TPC-DS Q68    |              244.34 |              205.15 |              224.80 |              221.13 |
| TPC-DS Q69    |              300.09 |              392.43 |              306.72 |              318.95 |
| TPC-DS Q70    |             1618.59 |             1522.89 |             1425.56 |             1441.40 |
| TPC-DS Q71    |              350.61 |              584.23 |              345.93 |              490.24 |
| TPC-DS Q72    |             2022.65 |             2618.53 |             2148.85 |             2389.62 |
| TPC-DS Q73    |              123.66 |              102.13 |               89.31 |               95.20 |
| TPC-DS Q74    |             2026.41 |             2021.27 |             2146.28 |             2083.10 |
| TPC-DS Q75    |             6365.99 |             6809.60 |             6351.21 |             6105.13 |
| TPC-DS Q76    |             2377.73 |             3084.24 |             2454.95 |             2741.38 |
| TPC-DS Q77    |             1149.73 |             1019.22 |             1142.68 |              996.18 |
| TPC-DS Q78    |            12265.71 |            12586.87 |            12545.01 |            11847.07 |
| TPC-DS Q79    |              210.58 |              242.71 |              231.80 |              390.51 |
| TPC-DS Q80    |             7545.51 |             7665.65 |             7285.92 |             7610.44 |
| TPC-DS Q81    |              133.32 |              144.05 |              133.18 |              149.05 |
| TPC-DS Q82    |              475.91 |              461.10 |              524.74 |              466.49 |
| TPC-DS Q83    |              222.45 |              257.00 |              244.72 |              258.29 |
| TPC-DS Q84    |               54.48 |               46.34 |               46.20 |               49.93 |
| TPC-DS Q85    |              324.81 |              289.10 |              288.14 |              301.83 |
| TPC-DS Q86    |              368.96 |              327.85 |              330.05 |              320.15 |
| TPC-DS Q87    |             3246.90 |             2931.19 |             2850.06 |             2758.67 |
| TPC-DS Q88    |              639.57 |              444.60 |              641.15 |              418.80 |
| TPC-DS Q89    |              152.12 |              142.87 |              154.67 |              153.22 |
| TPC-DS Q90    |               76.65 |              118.27 |               92.23 |              123.53 |
| TPC-DS Q91    |               30.69 |               39.28 |               29.61 |               40.78 |
| TPC-DS Q92    |              123.19 |              155.86 |              118.51 |              135.83 |
| TPC-DS Q93    |             1926.26 |             1998.10 |             1920.06 |             2024.98 |
| TPC-DS Q94    |            38541.59 |            39793.04 |            39051.19 |            34808.03 |
| TPC-DS Q95    |           224856.20 |           230805.88 |           216583.52 |           219373.22 |
| TPC-DS Q96    |              272.57 |              344.70 |              272.37 |              472.35 |
| TPC-DS Q97    |             3126.12 |             3710.07 |             3006.50 |             4351.40 |
| TPC-DS Q98    |              155.79 |              303.18 |              158.22 |              417.78 |
| TPC-DS Q99    |              395.91 |              272.11 |              394.30 |              288.92 |

### Errors (failed queries)

No errors

### Warnings (result mismatch)

No warnings

### Monitoring

### Benchmarking phase: SUT deployment

| DBMS            |   CPU [CPUs] |   Max CPU |   Max RAM [Gb] |   Max RAM Cached [Gb] |
|:----------------|-------------:|----------:|---------------:|----------------------:|
| monetdb-1-1-1-1 |      9757.58 |    178.71 |         995.17 |                995.19 |
| monetdb-1-1-2-1 |     10198.14 |    177.07 |        1023.56 |               1023.56 |
| monetdb-1-2-1-1 |      9465.21 |    142.11 |         987.04 |                987.05 |
| monetdb-1-2-2-1 |      9931.23 |    114.27 |         988.15 |               1023.98 |

### Missing Monitoring Metrics
* CPU Throttling Rate [s/s] for connection monetdb-1-1-1-1 (bexhoma-metrics-monetdb-1-1-1-1-benchmarking.log, expected: series exists only while non-zero)
* CPU Throttled Time [s] for connection monetdb-1-1-1-1 (bexhoma-metrics-monetdb-1-1-1-1-benchmarking.log, expected: series exists only while non-zero)
* CPU Throttling Rate [s/s] for connection monetdb-1-1-2-1 (bexhoma-metrics-monetdb-1-1-2-1-benchmarking.log, expected: series exists only while non-zero)
* CPU Throttled Time [s] for connection monetdb-1-1-2-1 (bexhoma-metrics-monetdb-1-1-2-1-benchmarking.log, expected: series exists only while non-zero)
* CPU Throttling Rate [s/s] for connection monetdb-1-2-1-1 (bexhoma-metrics-monetdb-1-2-1-1-benchmarking.log, expected: series exists only while non-zero)
* CPU Throttled Time [s] for connection monetdb-1-2-1-1 (bexhoma-metrics-monetdb-1-2-1-1-benchmarking.log, expected: series exists only while non-zero)
* CPU Throttling Rate [s/s] for connection monetdb-1-2-2-1 (bexhoma-metrics-monetdb-1-2-2-1-benchmarking.log, expected: series exists only while non-zero)
* CPU Throttled Time [s] for connection monetdb-1-2-2-1 (bexhoma-metrics-monetdb-1-2-2-1-benchmarking.log, expected: series exists only while non-zero)

### Tests
* TEST skipped: Loading measured in this experiment (storage reused, loading times inherited: MonetDB-1)
* TEST passed: Data parameters as requested
* TEST passed: Init scripts without errors
* TEST passed: Loading completed without failures
* TEST passed: No SUT container restarts
* TEST skipped: SUT data survived container restarts (no restarts)
* TEST passed: SUT pods not replaced
* TEST passed: Host information complete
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
