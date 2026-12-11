## Show Summary

### Workload
TPC-DS Queries SF=30
* Type: tpcds
* Duration: 3470s 
* Code: 1796874895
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
  * disk:1241917
  * datadisk:76868
  * volume_size:2.9T
  * volume_used:76G
  * cpu_list:0-223
  * requests_cpu:4
  * requests_memory:900Gi
  * limits_memory:1024Gi
  * resources_total: 4.0 CPU, 900.0 GiB RAM requested in 1 pods
    * sut: 1 x, 4.0 CPU, 900.0 GiB RAM
  * eval_parameters
    * code:1796874895
* monetdb-1-1-2-1-1 uses docker image monetdb/monetdb:Dec2025-SP3
  * RAM:2164173156352
  * CPU:INTEL(R) XEON(R) PLATINUM 8570
  * Cores:224
  * host:6.8.0-147-generic
  * node:cl-worker36
  * disk:1246613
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
    * code:1796874895
* monetdb-1-2-1-1-1 uses docker image monetdb/monetdb:Dec2025-SP3
  * RAM:2164173156352
  * CPU:INTEL(R) XEON(R) PLATINUM 8570
  * Cores:224
  * host:6.8.0-147-generic
  * node:cl-worker36
  * disk:1212289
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
    * code:1796874895
* monetdb-1-2-2-1-1 uses docker image monetdb/monetdb:Dec2025-SP3
  * RAM:2164173156352
  * CPU:INTEL(R) XEON(R) PLATINUM 8570
  * Cores:224
  * host:6.8.0-147-generic
  * node:cl-worker36
  * disk:1107897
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
    * code:1796874895

### Reused Storage
* loading skipped, loading times inherited from an earlier experiment: MonetDB-1

### Data Parameters of Reused Volumes
* MonetDB-1: loading values of the volume: script=Schema, indexing=Index_and_Constraints_and_Statistics

### SUT Container Restarts
* bexhoma-sut-monetdb-1-1796874895-58775469b4-9qkvj: 0
* bexhoma-sut-monetdb-1-1796874895-84cbc6c477-tpk5l: 0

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
| MonetDB-1-1 |                1 |   30 |      931.00 |           3.00 |            1.00 |        421.00 |          484.00 |              0 |         0 |             | None           |             0 | False         |              116.00 | True                |
| MonetDB-1-2 |                2 |   30 |      931.00 |           3.00 |            1.00 |        421.00 |          484.00 |              0 |         0 |             | None           |             0 | False         |              116.00 | True                |

### Benchmarking

#### Per Connection

| connection        | phase         | job             |   experiment_run |   client |   benchmark_run |   child |    SF |   num_of_queries |   num_of_executions |   time [s] |   Geo Times [s] |   Power@Size [~Q/h] |   Throughput@Size |   tenant_id |
|:------------------|:--------------|:----------------|-----------------:|---------:|----------------:|--------:|------:|-----------------:|--------------------:|-----------:|----------------:|--------------------:|------------------:|------------:|
| monetdb-1-1-1-1-1 | monetdb-1-1-1 | monetdb-1-1-1-1 |                1 |        1 |               1 |       1 | 30.00 |               99 |                  99 |        819 |            0.92 |           121590.07 |          13054.95 |          -1 |
| monetdb-1-1-2-1-1 | monetdb-1-1-2 | monetdb-1-1-2-1 |                1 |        2 |               1 |       1 | 30.00 |               99 |                  99 |        715 |            0.76 |           147650.84 |          14953.85 |          -1 |
| monetdb-1-2-1-1-1 | monetdb-1-2-1 | monetdb-1-2-1-1 |                2 |        1 |               1 |       1 | 30.00 |               99 |                  99 |        770 |            0.91 |           122340.78 |          13885.71 |          -1 |
| monetdb-1-2-2-1-1 | monetdb-1-2-2 | monetdb-1-2-2-1 |                2 |        2 |               1 |       1 | 30.00 |               99 |                  99 |        726 |            0.77 |           145758.36 |          14727.27 |          -1 |

#### Per Phase

| DBMS          | phase         |   experiment_run |   client |   benchmark_run |   pod_count |    SF |   num_of_queries |   num_of_executions |   time [s] |   Geo Times [s] |   Power@Size [~Q/h] |   Throughput@Size |   tenant_id |
|:--------------|:--------------|-----------------:|---------:|----------------:|------------:|------:|-----------------:|--------------------:|-----------:|----------------:|--------------------:|------------------:|------------:|
| monetdb-1-1-1 | monetdb-1-1-1 |                1 |        1 |               1 |           1 | 30.00 |               99 |                  99 |        819 |            0.92 |           121590.07 |          13054.95 |          -1 |
| monetdb-1-1-2 | monetdb-1-1-2 |                1 |        2 |               1 |           1 | 30.00 |               99 |                  99 |        715 |            0.76 |           147650.84 |          14953.85 |          -1 |
| monetdb-1-2-1 | monetdb-1-2-1 |                2 |        1 |               1 |           1 | 30.00 |               99 |                  99 |        770 |            0.91 |           122340.78 |          13885.71 |          -1 |
| monetdb-1-2-2 | monetdb-1-2-2 |                2 |        2 |               1 |           1 | 30.00 |               99 |                  99 |        726 |            0.77 |           145758.36 |          14727.27 |          -1 |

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
| TPC-DS Q1     |             1329.39 |              254.40 |             1205.61 |              248.05 |
| TPC-DS Q2     |             3829.07 |             2190.98 |             3653.78 |             1650.99 |
| TPC-DS Q3     |             2745.30 |              160.47 |             2426.63 |              162.54 |
| TPC-DS Q4     |            26038.25 |            18127.05 |            24345.44 |            16819.20 |
| TPC-DS Q5     |            19152.51 |             2978.77 |            18714.93 |             2213.91 |
| TPC-DS Q6     |              555.52 |              338.59 |              560.98 |              319.00 |
| TPC-DS Q7     |             5494.52 |             1097.56 |             4974.70 |             1174.81 |
| TPC-DS Q8     |             4145.91 |              321.34 |             3444.33 |              323.90 |
| TPC-DS Q9     |             1322.09 |              582.22 |             1232.15 |              575.68 |
| TPC-DS Q10    |            21641.50 |              453.27 |            19346.63 |              517.07 |
| TPC-DS Q11    |             7325.89 |             7477.10 |             7328.98 |             6712.58 |
| TPC-DS Q12    |              230.75 |              143.53 |              208.22 |              156.95 |
| TPC-DS Q13    |              449.18 |              526.03 |              424.00 |              526.50 |
| TPC-DS Q14a+b |            33649.36 |            36097.05 |            32603.68 |            32104.51 |
| TPC-DS Q15    |              157.88 |              113.09 |              161.69 |              117.39 |
| TPC-DS Q16    |            48078.10 |            45377.28 |            51219.34 |            42100.21 |
| TPC-DS Q17    |             4442.72 |             3349.87 |             4280.81 |             4593.19 |
| TPC-DS Q18    |             2101.84 |             2315.49 |             2070.55 |             2091.65 |
| TPC-DS Q19    |              171.95 |              178.65 |              212.95 |              173.33 |
| TPC-DS Q20    |              118.10 |              119.91 |              167.82 |              145.70 |
| TPC-DS Q21    |             2247.00 |              166.85 |             2483.01 |              234.45 |
| TPC-DS Q22    |             1723.62 |             1702.38 |             1763.57 |             1737.07 |
| TPC-DS Q23a+b |            53158.92 |            56433.07 |            48103.88 |            51817.63 |
| TPC-DS Q24a+b |             6893.81 |             7534.69 |             6700.63 |             8147.69 |
| TPC-DS Q25    |             2266.46 |             2411.62 |             2191.94 |             2440.99 |
| TPC-DS Q26    |              174.06 |              153.25 |              528.90 |              179.70 |
| TPC-DS Q27    |             1478.02 |             1332.52 |             1541.98 |             1651.13 |
| TPC-DS Q28    |              618.59 |              677.28 |              585.22 |              656.04 |
| TPC-DS Q29    |             2306.36 |             2121.78 |             2179.93 |             2135.67 |
| TPC-DS Q30    |              109.46 |              108.01 |              115.16 |              118.67 |
| TPC-DS Q31    |             2249.47 |             2228.65 |             2229.87 |             2551.15 |
| TPC-DS Q32    |              149.13 |              140.65 |              172.96 |              130.91 |
| TPC-DS Q33    |              139.05 |              141.18 |              152.95 |              134.64 |
| TPC-DS Q34    |              317.61 |              116.87 |              316.48 |              112.65 |
| TPC-DS Q35    |              946.39 |              800.60 |              816.29 |              864.77 |
| TPC-DS Q36    |             1852.14 |             2034.35 |             1610.36 |             1913.07 |
| TPC-DS Q37    |              468.51 |              391.42 |              419.21 |              581.33 |
| TPC-DS Q38    |             2408.01 |             2413.00 |             2866.92 |             2433.94 |
| TPC-DS Q39a+b |             1655.06 |             1352.95 |             1355.55 |             1370.08 |
| TPC-DS Q40    |              422.73 |              609.38 |              454.48 |              609.53 |
| TPC-DS Q41    |                5.35 |                7.40 |                4.85 |                5.77 |
| TPC-DS Q42    |               99.59 |               82.87 |               73.99 |              108.82 |
| TPC-DS Q43    |              203.26 |              231.52 |              232.38 |              292.45 |
| TPC-DS Q44    |             8421.76 |             7916.96 |             7053.95 |             9106.97 |
| TPC-DS Q45    |              121.21 |              164.09 |              122.48 |              175.99 |
| TPC-DS Q46    |              187.50 |              197.90 |              183.51 |              332.49 |
| TPC-DS Q47    |              946.00 |              953.33 |              870.91 |             1058.70 |
| TPC-DS Q48    |              214.36 |              238.40 |              216.08 |              224.19 |
| TPC-DS Q49    |             4959.90 |             1677.44 |             4925.13 |             1649.42 |
| TPC-DS Q50    |              606.84 |              572.19 |              563.07 |              593.30 |
| TPC-DS Q51    |             2598.64 |             2520.87 |             2322.73 |             2704.66 |
| TPC-DS Q52    |               85.73 |               70.49 |               84.61 |               93.38 |
| TPC-DS Q53    |               85.40 |               90.83 |               85.94 |               85.76 |
| TPC-DS Q54    |               92.46 |               84.90 |               83.80 |               91.63 |
| TPC-DS Q55    |               69.48 |               78.68 |               71.49 |               86.67 |
| TPC-DS Q56    |              167.67 |              155.04 |              167.72 |              173.79 |
| TPC-DS Q57    |              140.32 |              132.74 |              139.95 |              139.75 |
| TPC-DS Q58    |              581.44 |              562.41 |              552.32 |              554.76 |
| TPC-DS Q59    |             1223.13 |             1332.69 |             1231.91 |             1454.28 |
| TPC-DS Q60    |              186.42 |              184.85 |              206.86 |              178.61 |
| TPC-DS Q61    |              252.75 |              336.44 |              261.10 |              313.82 |
| TPC-DS Q62    |              420.48 |              485.30 |              422.45 |              443.84 |
| TPC-DS Q63    |              100.20 |              106.86 |              102.74 |               95.13 |
| TPC-DS Q64    |             5378.45 |             5348.99 |             5525.58 |             5194.04 |
| TPC-DS Q65    |             1473.46 |             1451.43 |             1021.84 |             1052.42 |
| TPC-DS Q66    |             1103.81 |              978.58 |             1098.77 |              853.38 |
| TPC-DS Q67    |             6018.89 |             6255.81 |             5427.14 |             5840.48 |
| TPC-DS Q68    |              208.16 |              269.65 |              227.26 |              200.37 |
| TPC-DS Q69    |              255.48 |              344.03 |              172.07 |              107.70 |
| TPC-DS Q70    |             1775.30 |             1792.60 |             1457.72 |             1869.43 |
| TPC-DS Q71    |              338.75 |              481.63 |              451.82 |              629.21 |
| TPC-DS Q72    |             2365.29 |             2502.21 |             2726.77 |             2660.98 |
| TPC-DS Q73    |               96.38 |               92.58 |              100.61 |              185.93 |
| TPC-DS Q74    |             6913.27 |             7928.28 |             7071.33 |             9015.05 |
| TPC-DS Q75    |             6223.30 |             7631.90 |             6889.37 |             6364.30 |
| TPC-DS Q76    |            10756.26 |             8026.25 |             9910.43 |            12455.57 |
| TPC-DS Q77    |             1260.10 |             1187.35 |             1277.01 |             1268.41 |
| TPC-DS Q78    |            13241.67 |            12895.50 |            12617.94 |            15191.33 |
| TPC-DS Q79    |              162.94 |              168.07 |              173.12 |              171.38 |
| TPC-DS Q80    |             7161.55 |             7169.11 |             7089.78 |             9082.43 |
| TPC-DS Q81    |              139.83 |              149.64 |              144.27 |              168.90 |
| TPC-DS Q82    |              432.63 |              499.81 |              449.31 |              497.60 |
| TPC-DS Q83    |              271.59 |              280.65 |              264.54 |              252.06 |
| TPC-DS Q84    |               45.38 |               85.60 |               45.95 |               46.95 |
| TPC-DS Q85    |              303.28 |              468.04 |              289.96 |              289.98 |
| TPC-DS Q86    |              315.29 |              389.08 |              336.92 |              333.07 |
| TPC-DS Q87    |             3235.71 |             2918.13 |             2917.18 |             3431.90 |
| TPC-DS Q88    |              640.55 |              472.51 |              786.82 |              440.92 |
| TPC-DS Q89    |              143.65 |              143.99 |              134.71 |              150.97 |
| TPC-DS Q90    |               68.02 |              102.04 |               78.36 |              102.46 |
| TPC-DS Q91    |               32.95 |               34.25 |               34.26 |               33.58 |
| TPC-DS Q92    |              146.00 |              153.65 |              135.14 |              116.47 |
| TPC-DS Q93    |             1943.80 |             2056.41 |             2018.72 |             2886.01 |
| TPC-DS Q94    |            39253.93 |            38033.74 |            39478.67 |            42948.51 |
| TPC-DS Q95    |           403209.91 |           360738.84 |           365966.21 |           372870.00 |
| TPC-DS Q96    |              759.87 |              750.66 |              827.08 |              751.54 |
| TPC-DS Q97    |             3950.50 |             4492.84 |             4120.22 |             4057.14 |
| TPC-DS Q98    |              706.55 |              493.41 |              491.63 |              496.78 |
| TPC-DS Q99    |              404.89 |              405.00 |              418.27 |              400.88 |

### Errors (failed queries)

No errors

### Warnings (result mismatch)

No warnings

### Monitoring

### Benchmarking phase: SUT deployment

| DBMS            |   CPU [CPUs] |   Max CPU |   Max RAM [Gb] |   Max RAM Cached [Gb] |
|:----------------|-------------:|----------:|---------------:|----------------------:|
| monetdb-1-1-1-1 |     13317.47 |    188.52 |         999.51 |               1023.92 |
| monetdb-1-1-2-1 |     12071.78 |    164.99 |        1009.94 |               1023.85 |
| monetdb-1-2-1-1 |     10253.80 |    164.57 |         990.29 |               1023.94 |
| monetdb-1-2-2-1 |     13530.31 |    133.15 |        1014.16 |               1023.81 |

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
