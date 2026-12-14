## Show Summary

### Workload
TPC-DS Queries SF=30
* Type: tpcds
* Duration: 3786s 
* Code: 1796878483
* This includes the reading queries of TPC-DS.
* This experiment compares run time and resource consumption of TPC-DS queries in different DBMS.
  * TPC-DS (SF=30) data is loaded and benchmark is executed.
  * Query ordering is Q1 - Q99.
  * All instances use the same query parameters.
  * Timeout per query is 14400.
  * Data transfer volume per query is also measured.
  * Import sets indexes and constraints after loading and recomputes statistics.
  * Load durability is relaxed (-xld; restored after the load).
  * Experiment uses bexhoma version 0.13.6.
  * System metrics are monitored by a cluster-wide installation for the SUT.
  * Experiment is limited to DBMS ['MonetDB'].
  * Import is handled by 8 processes (pods).
  * Database is persisted to disk of type nvme and size 3000Gi.
  * Loading is tested with [8] threads, split into [8] pods.
  * Benchmarking is tested with [1] threads, split into [1] pods.
  * Benchmarking is run as [1, 1, 3] times the number of benchmarking pods.
  * Experiment is run once.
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
  * disk:1107902
  * datadisk:75444
  * volume_size:2.9T
  * volume_used:74G
  * cpu_list:0-223
  * requests_cpu:4
  * requests_memory:900Gi
  * limits_memory:1024Gi
  * resources_total: 4.0 CPU, 900.0 GiB RAM requested in 1 pods
    * sut: 1 x, 4.0 CPU, 900.0 GiB RAM
  * eval_parameters
    * code:1796878483
* monetdb-1-1-2-1-1 uses docker image monetdb/monetdb:Dec2025-SP3
  * RAM:2164173156352
  * CPU:INTEL(R) XEON(R) PLATINUM 8570
  * Cores:224
  * host:6.8.0-147-generic
  * node:cl-worker36
  * disk:1107906
  * datadisk:75445
  * volume_size:2.9T
  * volume_used:74G
  * cpu_list:0-223
  * requests_cpu:4
  * requests_memory:900Gi
  * limits_memory:1024Gi
  * resources_total: 4.0 CPU, 900.0 GiB RAM requested in 1 pods
    * sut: 1 x, 4.0 CPU, 900.0 GiB RAM
  * eval_parameters
    * code:1796878483
* monetdb-1-1-3-1-1 uses docker image monetdb/monetdb:Dec2025-SP3
  * RAM:2164173156352
  * CPU:INTEL(R) XEON(R) PLATINUM 8570
  * Cores:224
  * host:6.8.0-147-generic
  * node:cl-worker36
  * disk:1108071
  * datadisk:75445
  * volume_size:2.9T
  * volume_used:74G
  * cpu_list:0-223
  * requests_cpu:4
  * requests_memory:900Gi
  * limits_memory:1024Gi
  * resources_total: 4.0 CPU, 900.0 GiB RAM requested in 1 pods
    * sut: 1 x, 4.0 CPU, 900.0 GiB RAM
  * eval_parameters
    * code:1796878483
* monetdb-1-1-3-1-2 uses docker image monetdb/monetdb:Dec2025-SP3
  * RAM:2164173156352
  * CPU:INTEL(R) XEON(R) PLATINUM 8570
  * Cores:224
  * host:6.8.0-147-generic
  * node:cl-worker36
  * disk:1108071
  * datadisk:75445
  * volume_size:2.9T
  * volume_used:74G
  * cpu_list:0-223
  * requests_cpu:4
  * requests_memory:900Gi
  * limits_memory:1024Gi
  * resources_total: 4.0 CPU, 900.0 GiB RAM requested in 1 pods
    * sut: 1 x, 4.0 CPU, 900.0 GiB RAM
  * eval_parameters
    * code:1796878483
* monetdb-1-1-3-1-3 uses docker image monetdb/monetdb:Dec2025-SP3
  * RAM:2164173156352
  * CPU:INTEL(R) XEON(R) PLATINUM 8570
  * Cores:224
  * host:6.8.0-147-generic
  * node:cl-worker36
  * disk:1108071
  * datadisk:75445
  * volume_size:2.9T
  * volume_used:74G
  * cpu_list:0-223
  * requests_cpu:4
  * requests_memory:900Gi
  * limits_memory:1024Gi
  * resources_total: 4.0 CPU, 900.0 GiB RAM requested in 1 pods
    * sut: 1 x, 4.0 CPU, 900.0 GiB RAM
  * eval_parameters
    * code:1796878483

### Reused Storage
* loading skipped, loading times inherited from an earlier experiment: MonetDB-1

### Data Parameters of Reused Volumes
* MonetDB-1: loading values of the volume: script=Schema, indexing=Index_and_Constraints_and_Statistics

### SUT Container Restarts
* bexhoma-sut-monetdb-1-1796878483-bc7f446b8-8k5fz: 0

### Workflow

#### Actual

* DBMS MonetDB-1 - Experiment 1 Client 1: tpcds (1 pods)
* DBMS MonetDB-1 - Experiment 1 Client 2: tpcds (1 pods)
* DBMS MonetDB-1 - Experiment 1 Client 3: tpcds (3 pods)

#### Planned

* DBMS MonetDB-1 - Experiment 1 Client 1: tpcds (1 pods)
* DBMS MonetDB-1 - Experiment 1 Client 2: tpcds (1 pods)
* DBMS MonetDB-1 - Experiment 1 Client 3: tpcds (3 pods)

### Loading

#### Per Run

| DBMS        |   experiment_run |   SF |   time_load |   time_preload |   time_generate |   time_ingest |   time_postload |   loading_pods |   threads | tenant_id   | type_tenants   |   num_tenants | vol_tenants   |   Throughput [SF/h] | loading_inherited   |
|:------------|-----------------:|-----:|------------:|---------------:|----------------:|--------------:|----------------:|---------------:|----------:|:------------|:---------------|--------------:|:--------------|--------------------:|:--------------------|
| MonetDB-1-1 |                1 |   30 |      931.00 |           3.00 |            1.00 |        421.00 |          484.00 |              0 |         0 |             | None           |             0 | False         |              116.00 | True                |

### Benchmarking

#### Per Connection

| connection        | phase         | job             |   experiment_run |   client |   benchmark_run |   child |    SF |   num_of_queries |   num_of_executions |   time [s] |   Geo Times [s] |   Power@Size [~Q/h] |   Throughput@Size |   tenant_id |
|:------------------|:--------------|:----------------|-----------------:|---------:|----------------:|--------:|------:|-----------------:|--------------------:|-----------:|----------------:|--------------------:|------------------:|------------:|
| monetdb-1-1-1-1-1 | monetdb-1-1-1 | monetdb-1-1-1-1 |                1 |        1 |               1 |       1 | 30.00 |               99 |                  99 |        759 |            0.87 |           128400.58 |          14086.96 |          -1 |
| monetdb-1-1-2-1-1 | monetdb-1-1-2 | monetdb-1-1-2-1 |                1 |        2 |               1 |       1 | 30.00 |               99 |                  99 |        721 |            0.77 |           144558.23 |          14829.40 |          -1 |
| monetdb-1-1-3-1-1 | monetdb-1-1-3 | monetdb-1-1-3-1 |                1 |        3 |               1 |       1 | 30.00 |               99 |                  99 |       1363 |            1.26 |            87760.51 |           7844.46 |          -1 |
| monetdb-1-1-3-1-2 | monetdb-1-1-3 | monetdb-1-1-3-1 |                1 |        3 |               1 |       2 | 30.00 |               99 |                  99 |       2035 |            0.89 |           127368.40 |           5254.05 |          -1 |
| monetdb-1-1-3-1-3 | monetdb-1-1-3 | monetdb-1-1-3-1 |                1 |        3 |               1 |       3 | 30.00 |               99 |                  99 |       2033 |            0.78 |           144448.78 |           5259.22 |          -1 |

#### Per Phase

| DBMS          | phase         |   experiment_run |   client |   benchmark_run |   pod_count |    SF |   num_of_queries |   num_of_executions |   time [s] |   Geo Times [s] |   Power@Size [~Q/h] |   Throughput@Size |   tenant_id |
|:--------------|:--------------|-----------------:|---------:|----------------:|------------:|------:|-----------------:|--------------------:|-----------:|----------------:|--------------------:|------------------:|------------:|
| monetdb-1-1-1 | monetdb-1-1-1 |                1 |        1 |               1 |           1 | 30.00 |               99 |                  99 |        759 |            0.87 |           128400.58 |          14086.96 |          -1 |
| monetdb-1-1-2 | monetdb-1-1-2 |                1 |        2 |               1 |           1 | 30.00 |               99 |                  99 |        721 |            0.77 |           144558.23 |          14829.40 |          -1 |
| monetdb-1-1-3 | monetdb-1-1-3 |                1 |        3 |               1 |           3 | 30.00 |              297 |                 297 |       2035 |            0.96 |           117316.27 |          15762.16 |          -1 |

#### Query Completion per Phase

| phase         |   pods | TPC-DS Q1   | TPC-DS Q2   | TPC-DS Q3   | TPC-DS Q4   | TPC-DS Q5   | TPC-DS Q6   | TPC-DS Q7   | TPC-DS Q8   | TPC-DS Q9   | TPC-DS Q10   | TPC-DS Q11   | TPC-DS Q12   | TPC-DS Q13   | TPC-DS Q14a+b   | TPC-DS Q15   | TPC-DS Q16   | TPC-DS Q17   | TPC-DS Q18   | TPC-DS Q19   | TPC-DS Q20   | TPC-DS Q21   | TPC-DS Q22   | TPC-DS Q23a+b   | TPC-DS Q24a+b   | TPC-DS Q25   | TPC-DS Q26   | TPC-DS Q27   | TPC-DS Q28   | TPC-DS Q29   | TPC-DS Q30   | TPC-DS Q31   | TPC-DS Q32   | TPC-DS Q33   | TPC-DS Q34   | TPC-DS Q35   | TPC-DS Q36   | TPC-DS Q37   | TPC-DS Q38   | TPC-DS Q39a+b   | TPC-DS Q40   | TPC-DS Q41   | TPC-DS Q42   | TPC-DS Q43   | TPC-DS Q44   | TPC-DS Q45   | TPC-DS Q46   | TPC-DS Q47   | TPC-DS Q48   | TPC-DS Q49   | TPC-DS Q50   | TPC-DS Q51   | TPC-DS Q52   | TPC-DS Q53   | TPC-DS Q54   | TPC-DS Q55   | TPC-DS Q56   | TPC-DS Q57   | TPC-DS Q58   | TPC-DS Q59   | TPC-DS Q60   | TPC-DS Q61   | TPC-DS Q62   | TPC-DS Q63   | TPC-DS Q64   | TPC-DS Q65   | TPC-DS Q66   | TPC-DS Q67   | TPC-DS Q68   | TPC-DS Q69   | TPC-DS Q70   | TPC-DS Q71   | TPC-DS Q72   | TPC-DS Q73   | TPC-DS Q74   | TPC-DS Q75   | TPC-DS Q76   | TPC-DS Q77   | TPC-DS Q78   | TPC-DS Q79   | TPC-DS Q80   | TPC-DS Q81   | TPC-DS Q82   | TPC-DS Q83   | TPC-DS Q84   | TPC-DS Q85   | TPC-DS Q86   | TPC-DS Q87   | TPC-DS Q88   | TPC-DS Q89   | TPC-DS Q90   | TPC-DS Q91   | TPC-DS Q92   | TPC-DS Q93   | TPC-DS Q94   | TPC-DS Q95   | TPC-DS Q96   | TPC-DS Q97   | TPC-DS Q98   | TPC-DS Q99   | complete   |
|:--------------|-------:|:------------|:------------|:------------|:------------|:------------|:------------|:------------|:------------|:------------|:-------------|:-------------|:-------------|:-------------|:----------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:----------------|:----------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:----------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-----------|
| monetdb-1-1-1 |      1 | 1/1         | 1/1         | 1/1         | 1/1         | 1/1         | 1/1         | 1/1         | 1/1         | 1/1         | 1/1          | 1/1          | 1/1          | 1/1          | 1/1             | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1             | 1/1             | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1             | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | yes        |
| monetdb-1-1-2 |      1 | 1/1         | 1/1         | 1/1         | 1/1         | 1/1         | 1/1         | 1/1         | 1/1         | 1/1         | 1/1          | 1/1          | 1/1          | 1/1          | 1/1             | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1             | 1/1             | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1             | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | yes        |
| monetdb-1-1-3 |      3 | 3/3         | 3/3         | 3/3         | 3/3         | 3/3         | 3/3         | 3/3         | 3/3         | 3/3         | 3/3          | 3/3          | 3/3          | 3/3          | 3/3             | 3/3          | 3/3          | 3/3          | 3/3          | 3/3          | 3/3          | 3/3          | 3/3          | 3/3             | 3/3             | 3/3          | 3/3          | 3/3          | 3/3          | 3/3          | 3/3          | 3/3          | 3/3          | 3/3          | 3/3          | 3/3          | 3/3          | 3/3          | 3/3          | 3/3             | 3/3          | 3/3          | 3/3          | 3/3          | 3/3          | 3/3          | 3/3          | 3/3          | 3/3          | 3/3          | 3/3          | 3/3          | 3/3          | 3/3          | 3/3          | 3/3          | 3/3          | 3/3          | 3/3          | 3/3          | 3/3          | 3/3          | 3/3          | 3/3          | 3/3          | 3/3          | 3/3          | 3/3          | 3/3          | 3/3          | 3/3          | 3/3          | 3/3          | 3/3          | 3/3          | 3/3          | 3/3          | 3/3          | 3/3          | 3/3          | 3/3          | 3/3          | 3/3          | 3/3          | 3/3          | 3/3          | 3/3          | 3/3          | 3/3          | 3/3          | 3/3          | 3/3          | 3/3          | 3/3          | 3/3          | 3/3          | 3/3          | 3/3          | 3/3          | 3/3          | yes        |

Pods that completed each query, out of the pods the phase ran (`completed/pods`). Counted per phase, so a failure in one phase does not change another phase's row. `complete` = every pod completed every active query.

### Latency of Timer Execution [ms]
| Queries       |   monetdb-1-1-1-1-1 |   monetdb-1-1-2-1-1 |   monetdb-1-1-3-1-1 |   monetdb-1-1-3-1-2 |   monetdb-1-1-3-1-3 |
|:--------------|--------------------:|--------------------:|--------------------:|--------------------:|--------------------:|
| TPC-DS Q1     |             1302.55 |              477.27 |              268.90 |              234.39 |              179.62 |
| TPC-DS Q2     |             3790.16 |             1607.64 |             3208.50 |             3851.41 |             2837.22 |
| TPC-DS Q3     |             2406.19 |              156.56 |              299.02 |             1241.64 |              263.52 |
| TPC-DS Q4     |            24017.59 |            16624.75 |            23629.70 |            19641.30 |            22367.30 |
| TPC-DS Q5     |            18676.19 |             2316.99 |             1749.08 |             3919.03 |             2989.88 |
| TPC-DS Q6     |              569.47 |              584.78 |             1607.55 |             1059.98 |             1171.56 |
| TPC-DS Q7     |             5019.99 |             1112.68 |             1023.45 |             1469.84 |             1935.54 |
| TPC-DS Q8     |             3708.04 |              325.65 |              664.01 |              698.10 |              428.40 |
| TPC-DS Q9     |             2010.79 |              701.10 |             1610.99 |             1755.60 |             1518.31 |
| TPC-DS Q10    |            19406.01 |              459.85 |              618.87 |              453.56 |              574.69 |
| TPC-DS Q11    |             6457.77 |             7038.05 |             9133.98 |             8115.96 |             8861.49 |
| TPC-DS Q12    |              222.94 |              159.56 |              187.18 |              333.63 |              160.48 |
| TPC-DS Q13    |              448.72 |              542.21 |             1014.49 |             1199.63 |              671.53 |
| TPC-DS Q14a+b |            31740.57 |            34544.15 |            39901.48 |            39089.75 |            38699.46 |
| TPC-DS Q15    |              159.25 |              121.53 |              127.89 |              396.45 |              694.65 |
| TPC-DS Q16    |            48594.54 |            47365.29 |            42045.31 |            70777.40 |           109248.22 |
| TPC-DS Q17    |             3814.40 |             3827.10 |             3818.00 |             4432.29 |             2193.15 |
| TPC-DS Q18    |             1973.56 |             2032.33 |             3626.70 |             3051.01 |             1194.22 |
| TPC-DS Q19    |              168.52 |              144.28 |             4462.50 |             7573.49 |              172.16 |
| TPC-DS Q20    |              109.08 |               95.02 |            15789.55 |             3515.42 |              105.21 |
| TPC-DS Q21    |             2121.09 |              164.82 |             6632.88 |             8048.90 |              111.61 |
| TPC-DS Q22    |             1763.00 |             2042.09 |             6502.80 |             4518.45 |             1160.80 |
| TPC-DS Q23a+b |            38044.81 |            37378.07 |            44211.40 |            49452.07 |            49779.75 |
| TPC-DS Q24a+b |             5388.79 |             5970.64 |             4672.87 |             3667.89 |             5227.90 |
| TPC-DS Q25    |             2398.45 |             2630.67 |             3563.26 |             2324.02 |             3218.59 |
| TPC-DS Q26    |              194.42 |              166.40 |              483.16 |              178.03 |              184.69 |
| TPC-DS Q27    |             1477.87 |             1401.34 |             1458.75 |             2397.93 |             1907.75 |
| TPC-DS Q28    |              633.27 |              780.85 |              718.00 |              623.59 |              603.01 |
| TPC-DS Q29    |             2125.96 |             2586.13 |             3125.49 |             4807.37 |             3456.68 |
| TPC-DS Q30    |              105.24 |              123.59 |              106.30 |              215.40 |               71.97 |
| TPC-DS Q31    |             2354.17 |             2375.25 |             2339.44 |             3097.56 |             1832.78 |
| TPC-DS Q32    |              151.04 |              126.26 |              161.05 |              714.88 |              259.73 |
| TPC-DS Q33    |              158.15 |              252.04 |              147.73 |              281.25 |              140.85 |
| TPC-DS Q34    |              317.73 |              184.18 |              129.53 |             1282.56 |              110.95 |
| TPC-DS Q35    |              761.28 |             1143.04 |              656.04 |              921.47 |              794.55 |
| TPC-DS Q36    |             1402.51 |             1460.37 |             1644.75 |             1499.19 |             1639.53 |
| TPC-DS Q37    |             1957.60 |             2798.55 |             2032.71 |              705.48 |              508.91 |
| TPC-DS Q38    |             2596.02 |             2537.41 |             4309.38 |             4056.61 |             2572.36 |
| TPC-DS Q39a+b |             1408.51 |             1416.21 |             2769.38 |             1321.63 |             1350.94 |
| TPC-DS Q40    |              418.94 |              599.09 |             1396.77 |              375.00 |              374.60 |
| TPC-DS Q41    |                5.56 |                6.48 |                7.00 |                4.98 |                4.58 |
| TPC-DS Q42    |              111.63 |               67.98 |              119.12 |              125.07 |              206.92 |
| TPC-DS Q43    |              302.74 |              295.11 |              698.92 |              411.94 |              818.52 |
| TPC-DS Q44    |              199.11 |              213.90 |              219.06 |              268.86 |              272.34 |
| TPC-DS Q45    |              128.64 |              132.66 |              198.32 |              139.26 |              135.86 |
| TPC-DS Q46    |              190.41 |              178.55 |              211.79 |              209.31 |              251.33 |
| TPC-DS Q47    |              844.46 |             2003.51 |             2269.44 |              817.79 |              760.85 |
| TPC-DS Q48    |              216.31 |              245.07 |             1017.47 |              222.78 |              263.48 |
| TPC-DS Q49    |             4291.80 |             1672.00 |             3939.31 |             1203.01 |             1038.79 |
| TPC-DS Q50    |              554.74 |              981.66 |             1259.62 |              607.88 |              694.66 |
| TPC-DS Q51    |             2637.23 |             2438.86 |             3605.19 |             2432.81 |             2810.68 |
| TPC-DS Q52    |              115.25 |              125.42 |               76.81 |               74.69 |              126.90 |
| TPC-DS Q53    |               96.42 |              176.05 |              181.84 |               99.18 |              149.69 |
| TPC-DS Q54    |               85.62 |               89.69 |              132.15 |               89.43 |               96.38 |
| TPC-DS Q55    |               71.48 |               86.03 |               94.95 |               78.51 |               79.93 |
| TPC-DS Q56    |              141.87 |              148.49 |              130.39 |              109.20 |              128.24 |
| TPC-DS Q57    |              145.69 |              135.93 |              177.86 |              140.92 |              140.96 |
| TPC-DS Q58    |              548.58 |              563.70 |              698.73 |              886.78 |              654.63 |
| TPC-DS Q59    |             1218.79 |             1187.82 |              609.20 |             1018.01 |              646.92 |
| TPC-DS Q60    |              187.40 |              180.65 |              278.26 |              191.16 |              172.54 |
| TPC-DS Q61    |              275.89 |              309.42 |             1451.75 |              217.42 |              207.94 |
| TPC-DS Q62    |              404.97 |              583.58 |              479.75 |              313.09 |              263.53 |
| TPC-DS Q63    |               86.31 |              145.14 |              287.14 |               84.20 |               91.60 |
| TPC-DS Q64    |             5002.73 |             5317.85 |             5179.86 |             2281.40 |             2709.56 |
| TPC-DS Q65    |             1216.74 |             1420.93 |             1040.79 |             1091.34 |             1050.40 |
| TPC-DS Q66    |             1250.12 |             1088.44 |             1264.82 |              318.85 |              392.26 |
| TPC-DS Q67    |             5443.77 |             6529.29 |             6819.23 |             6088.94 |             6543.87 |
| TPC-DS Q68    |              237.58 |              198.16 |              204.74 |              260.70 |             1083.95 |
| TPC-DS Q69    |              416.04 |              460.99 |              500.24 |              410.65 |             1052.95 |
| TPC-DS Q70    |             1899.42 |             1473.08 |             1782.96 |             1666.20 |             5448.67 |
| TPC-DS Q71    |              358.27 |              497.82 |              565.63 |              183.40 |              174.06 |
| TPC-DS Q72    |             2373.82 |             2661.77 |             2948.32 |             1059.13 |             1806.82 |
| TPC-DS Q73    |               94.44 |              153.13 |              111.61 |               95.92 |              625.40 |
| TPC-DS Q74    |             1830.38 |             1849.79 |             2113.29 |             1897.93 |             2627.89 |
| TPC-DS Q75    |             5688.10 |             6319.54 |             6232.16 |             6618.14 |             5462.01 |
| TPC-DS Q76    |             9483.01 |            11681.69 |            10505.10 |             4883.69 |             6927.91 |
| TPC-DS Q77    |             1184.65 |             1266.17 |             1316.25 |             1236.50 |             1314.43 |
| TPC-DS Q78    |            12913.10 |            14440.06 |            20176.81 |            21120.27 |            14015.92 |
| TPC-DS Q79    |              213.95 |              219.98 |              560.21 |              224.10 |              307.50 |
| TPC-DS Q80    |             7036.92 |             7816.05 |             8158.87 |             8488.73 |             9527.96 |
| TPC-DS Q81    |               84.55 |               87.32 |              467.48 |               95.43 |               74.86 |
| TPC-DS Q82    |              635.58 |              464.97 |              500.40 |              596.91 |              445.24 |
| TPC-DS Q83    |              227.29 |              275.31 |              438.91 |               35.87 |               37.79 |
| TPC-DS Q84    |               45.44 |               48.67 |               82.55 |               33.02 |               33.93 |
| TPC-DS Q85    |              296.34 |              469.86 |              916.40 |              738.00 |              313.67 |
| TPC-DS Q86    |              313.58 |              527.98 |              405.55 |              551.97 |              264.10 |
| TPC-DS Q87    |             2981.01 |             2830.06 |             2770.47 |             2931.88 |             2778.95 |
| TPC-DS Q88    |              628.84 |              429.67 |              534.48 |              478.57 |              422.76 |
| TPC-DS Q89    |              123.77 |              128.65 |              140.49 |              139.24 |              119.40 |
| TPC-DS Q90    |               76.52 |              120.99 |              158.91 |               68.38 |               67.96 |
| TPC-DS Q91    |               29.65 |               64.24 |               43.40 |               24.63 |               27.35 |
| TPC-DS Q92    |              134.50 |              129.24 |              157.18 |              156.40 |              148.43 |
| TPC-DS Q93    |             1987.24 |             2378.04 |             3165.14 |             3132.35 |             2047.73 |
| TPC-DS Q94    |            39189.52 |            41411.28 |            99468.25 |           138054.15 |           170304.97 |
| TPC-DS Q95    |           382759.45 |           381340.83 |           749261.28 |          1539634.17 |          1492746.04 |
| TPC-DS Q96    |              749.92 |              754.07 |            77817.40 |               34.08 |              760.80 |
| TPC-DS Q97    |             4179.62 |             4190.14 |            32304.83 |             4238.68 |             5305.22 |
| TPC-DS Q98    |              485.15 |              483.78 |            33893.85 |              156.63 |              510.13 |
| TPC-DS Q99    |              418.49 |              410.50 |            17432.88 |              236.83 |              420.15 |

### Errors (failed queries)

No errors

### Warnings (result mismatch)

No warnings

### Monitoring

### Benchmarking phase: SUT deployment

| DBMS            |   CPU [CPUs] |   Max CPU |   Max RAM [Gb] |   Max RAM Cached [Gb] |
|:----------------|-------------:|----------:|---------------:|----------------------:|
| monetdb-1-1-1-1 |     11482.57 |    113.28 |         990.19 |               1023.97 |
| monetdb-1-1-2-1 |     10890.82 |    140.24 |         974.67 |               1023.69 |
| monetdb-1-1-3-1 |     45290.85 |    170.05 |        1021.01 |               1024.00 |

### Missing Monitoring Metrics
* CPU Throttling Rate [s/s] for connection monetdb-1-1-1-1 (bexhoma-metrics-monetdb-1-1-1-1-benchmarking.log, expected: series exists only while non-zero)
* CPU Throttled Time [s] for connection monetdb-1-1-1-1 (bexhoma-metrics-monetdb-1-1-1-1-benchmarking.log, expected: series exists only while non-zero)
* CPU Throttling Rate [s/s] for connection monetdb-1-1-2-1 (bexhoma-metrics-monetdb-1-1-2-1-benchmarking.log, expected: series exists only while non-zero)
* CPU Throttled Time [s] for connection monetdb-1-1-2-1 (bexhoma-metrics-monetdb-1-1-2-1-benchmarking.log, expected: series exists only while non-zero)
* CPU Throttling Rate [s/s] for connection monetdb-1-1-3-1 (bexhoma-metrics-monetdb-1-1-3-1-benchmarking.log, expected: series exists only while non-zero)
* CPU Throttled Time [s] for connection monetdb-1-1-3-1 (bexhoma-metrics-monetdb-1-1-3-1-benchmarking.log, expected: series exists only while non-zero)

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
* TEST passed: All expected metrics present (87 metric files)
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
