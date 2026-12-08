## Show Summary

### Workload
TPC-DS Queries SF=30
* Type: tpcds
* Duration: 4203s 
* Code: 1796530098
* This includes the reading queries of TPC-DS.
* This experiment compares run time and resource consumption of TPC-DS queries in different DBMS.
  * TPC-DS (SF=30) data is loaded and benchmark is executed.
  * Query ordering is Q1 - Q99.
  * All instances use the same query parameters.
  * Timeout per query is 14400.
  * Data transfer volume per query is also measured.
  * Import sets indexes and constraints after loading and recomputes statistics.
  * Load durability is relaxed (-xld; restored after the load).
  * Experiment uses bexhoma version 0.13.5.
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
  * disk:936012
  * datadisk:75419
  * volume_size:2.9T
  * volume_used:74G
  * cpu_list:0-223
  * requests_cpu:4
  * requests_memory:900Gi
  * limits_memory:1024Gi
  * resources_total: 4.0 CPU, 900.0 GiB RAM requested in 1 pods
    * sut: 1 x, 4.0 CPU, 900.0 GiB RAM
  * eval_parameters
    * code:1796530098
* monetdb-1-1-2-1-1 uses docker image monetdb/monetdb:Dec2025-SP3
  * RAM:2164173156352
  * CPU:INTEL(R) XEON(R) PLATINUM 8570
  * Cores:224
  * host:6.8.0-147-generic
  * node:cl-worker36
  * disk:964566
  * datadisk:75419
  * volume_size:2.9T
  * volume_used:74G
  * cpu_list:0-223
  * requests_cpu:4
  * requests_memory:900Gi
  * limits_memory:1024Gi
  * resources_total: 4.0 CPU, 900.0 GiB RAM requested in 1 pods
    * sut: 1 x, 4.0 CPU, 900.0 GiB RAM
  * eval_parameters
    * code:1796530098
* monetdb-1-1-3-1-1 uses docker image monetdb/monetdb:Dec2025-SP3
  * RAM:2164173156352
  * CPU:INTEL(R) XEON(R) PLATINUM 8570
  * Cores:224
  * host:6.8.0-147-generic
  * node:cl-worker36
  * disk:967671
  * datadisk:75419
  * volume_size:2.9T
  * volume_used:74G
  * cpu_list:0-223
  * requests_cpu:4
  * requests_memory:900Gi
  * limits_memory:1024Gi
  * resources_total: 4.0 CPU, 900.0 GiB RAM requested in 1 pods
    * sut: 1 x, 4.0 CPU, 900.0 GiB RAM
  * eval_parameters
    * code:1796530098
* monetdb-1-1-3-1-2 uses docker image monetdb/monetdb:Dec2025-SP3
  * RAM:2164173156352
  * CPU:INTEL(R) XEON(R) PLATINUM 8570
  * Cores:224
  * host:6.8.0-147-generic
  * node:cl-worker36
  * disk:967671
  * datadisk:75419
  * volume_size:2.9T
  * volume_used:74G
  * cpu_list:0-223
  * requests_cpu:4
  * requests_memory:900Gi
  * limits_memory:1024Gi
  * resources_total: 4.0 CPU, 900.0 GiB RAM requested in 1 pods
    * sut: 1 x, 4.0 CPU, 900.0 GiB RAM
  * eval_parameters
    * code:1796530098
* monetdb-1-1-3-1-3 uses docker image monetdb/monetdb:Dec2025-SP3
  * RAM:2164173156352
  * CPU:INTEL(R) XEON(R) PLATINUM 8570
  * Cores:224
  * host:6.8.0-147-generic
  * node:cl-worker36
  * disk:967671
  * datadisk:75419
  * volume_size:2.9T
  * volume_used:74G
  * cpu_list:0-223
  * requests_cpu:4
  * requests_memory:900Gi
  * limits_memory:1024Gi
  * resources_total: 4.0 CPU, 900.0 GiB RAM requested in 1 pods
    * sut: 1 x, 4.0 CPU, 900.0 GiB RAM
  * eval_parameters
    * code:1796530098

### Reused Storage
* loading skipped, loading times inherited from an earlier experiment: MonetDB-1

### Data Parameters of Reused Volumes
* MonetDB-1: loading values of the volume: script=Schema, indexing=Index_and_Constraints_and_Statistics

### SUT Container Restarts
* bexhoma-sut-monetdb-1-1796530098-6b4f78588b-6j99p: 0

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
| MonetDB-1-1 |                1 |   30 |     1031.00 |           7.00 |            1.00 |        476.00 |          516.00 |              0 |         0 |             | None           |             0 | False         |              104.75 | True                |

### Benchmarking

#### Per Connection

| connection        | phase         | job             |   experiment_run |   client |   benchmark_run |   child |    SF |   num_of_queries |   num_of_executions |   time [s] |   Geo Times [s] |   Power@Size [~Q/h] |   Throughput@Size |   tenant_id |
|:------------------|:--------------|:----------------|-----------------:|---------:|----------------:|--------:|------:|-----------------:|--------------------:|-----------:|----------------:|--------------------:|------------------:|------------:|
| monetdb-1-1-1-1-1 | monetdb-1-1-1 | monetdb-1-1-1-1 |                1 |        1 |               1 |       1 | 30.00 |               99 |                  99 |        841 |            0.97 |           114373.24 |          12713.44 |          -1 |
| monetdb-1-1-2-1-1 | monetdb-1-1-2 | monetdb-1-1-2-1 |                1 |        2 |               1 |       1 | 30.00 |               99 |                  99 |        740 |            0.72 |           154329.36 |          14448.65 |          -1 |
| monetdb-1-1-3-1-1 | monetdb-1-1-3 | monetdb-1-1-3-1 |                1 |        3 |               1 |       1 | 30.00 |               99 |                  99 |       1342 |            1.15 |            95061.63 |           7967.21 |          -1 |
| monetdb-1-1-3-1-2 | monetdb-1-1-3 | monetdb-1-1-3-1 |                1 |        3 |               1 |       2 | 30.00 |               99 |                  99 |       2146 |            0.98 |           115382.20 |           4982.29 |          -1 |
| monetdb-1-1-3-1-3 | monetdb-1-1-3 | monetdb-1-1-3-1 |                1 |        3 |               1 |       3 | 30.00 |               99 |                  99 |       2140 |            0.95 |           118138.40 |           4996.26 |          -1 |

#### Per Phase

| DBMS          | phase         |   experiment_run |   client |   benchmark_run |   pod_count |    SF |   num_of_queries |   num_of_executions |   time [s] |   Geo Times [s] |   Power@Size [~Q/h] |   Throughput@Size |   tenant_id |
|:--------------|:--------------|-----------------:|---------:|----------------:|------------:|------:|-----------------:|--------------------:|-----------:|----------------:|--------------------:|------------------:|------------:|
| monetdb-1-1-1 | monetdb-1-1-1 |                1 |        1 |               1 |           1 | 30.00 |               99 |                  99 |        841 |            0.97 |           114373.24 |          12713.44 |          -1 |
| monetdb-1-1-2 | monetdb-1-1-2 |                1 |        2 |               1 |           1 | 30.00 |               99 |                  99 |        740 |            0.72 |           154329.36 |          14448.65 |          -1 |
| monetdb-1-1-3 | monetdb-1-1-3 |                1 |        3 |               1 |           3 | 30.00 |              297 |                 297 |       2146 |            1.02 |           109021.39 |          14946.88 |          -1 |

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
| TPC-DS Q1     |             1556.38 |              212.46 |              353.42 |              327.64 |              348.39 |
| TPC-DS Q2     |             3666.73 |             1638.29 |             3654.42 |             2774.03 |             2973.51 |
| TPC-DS Q3     |             2908.30 |              189.00 |              173.50 |              637.07 |              380.28 |
| TPC-DS Q4     |            27704.13 |            16555.43 |            19969.90 |            18121.77 |            21690.20 |
| TPC-DS Q5     |            19888.93 |             2296.78 |             2400.70 |             4384.49 |             1608.41 |
| TPC-DS Q6     |              648.23 |              355.65 |             1688.16 |             1672.95 |             2069.77 |
| TPC-DS Q7     |             5435.35 |             1258.17 |             1403.67 |             1429.12 |              618.16 |
| TPC-DS Q8     |             3973.80 |              389.44 |              542.47 |              545.66 |              554.05 |
| TPC-DS Q9     |             1285.91 |              582.92 |             1145.60 |             1422.04 |             1551.13 |
| TPC-DS Q10    |            21354.80 |              479.32 |              702.83 |              698.95 |              493.10 |
| TPC-DS Q11    |             7555.41 |             6542.60 |             8555.31 |             9269.01 |             9482.90 |
| TPC-DS Q12    |              367.84 |              154.67 |              244.41 |              192.46 |              639.36 |
| TPC-DS Q13    |              473.30 |              523.68 |             1535.80 |             1078.94 |              645.27 |
| TPC-DS Q14a+b |            32175.24 |            33705.40 |            36853.87 |            39527.68 |            38356.75 |
| TPC-DS Q15    |              178.76 |              124.91 |              211.32 |              125.66 |              297.85 |
| TPC-DS Q16    |            49357.28 |            40123.36 |            42966.28 |           163324.21 |           137412.33 |
| TPC-DS Q17    |             3764.79 |             3367.30 |             4328.56 |             3083.44 |            10126.43 |
| TPC-DS Q18    |             2252.91 |             2015.15 |             6090.37 |             2575.72 |             7004.05 |
| TPC-DS Q19    |              178.77 |              172.16 |             9703.12 |              907.38 |             8251.61 |
| TPC-DS Q20    |              135.83 |              112.34 |             7184.99 |              281.22 |              737.66 |
| TPC-DS Q21    |             2498.14 |              166.66 |             7002.52 |              164.63 |              189.96 |
| TPC-DS Q22    |             1810.33 |             1681.23 |             5146.15 |             2462.57 |             1732.82 |
| TPC-DS Q23a+b |            52593.33 |            49257.76 |            83881.55 |            63632.26 |            83898.09 |
| TPC-DS Q24a+b |             5806.69 |             5560.40 |             6847.22 |             4742.39 |             6068.62 |
| TPC-DS Q25    |             2324.37 |             2277.19 |             3241.73 |             3424.65 |             3611.71 |
| TPC-DS Q26    |              218.89 |              204.87 |              210.18 |              184.33 |              297.36 |
| TPC-DS Q27    |             1480.42 |             1337.93 |             1593.42 |             1942.27 |             1640.21 |
| TPC-DS Q28    |              703.62 |              593.45 |              769.00 |             1990.59 |              720.67 |
| TPC-DS Q29    |             2834.51 |             2333.09 |             3085.34 |             4894.82 |             2586.36 |
| TPC-DS Q30    |              127.94 |              108.72 |              121.18 |               95.22 |               80.72 |
| TPC-DS Q31    |             2166.75 |             2315.56 |             2728.91 |             2866.33 |             2684.77 |
| TPC-DS Q32    |              172.75 |              179.42 |              112.18 |              163.98 |              124.37 |
| TPC-DS Q33    |              139.42 |              130.87 |              143.20 |              193.71 |              158.64 |
| TPC-DS Q34    |              327.90 |              115.19 |              132.38 |              370.60 |              116.58 |
| TPC-DS Q35    |              742.19 |              804.96 |             1258.98 |             1317.48 |              898.47 |
| TPC-DS Q36    |             1848.81 |             1410.63 |             1433.43 |             1703.47 |             1798.25 |
| TPC-DS Q37    |              421.80 |              435.70 |              703.22 |              902.49 |              535.37 |
| TPC-DS Q38    |             2815.77 |             2692.34 |             3986.47 |             3687.83 |             5415.57 |
| TPC-DS Q39a+b |             1286.36 |             1154.14 |             1404.29 |              959.60 |             1034.52 |
| TPC-DS Q40    |              480.26 |              591.58 |              650.05 |              387.87 |             1064.52 |
| TPC-DS Q41    |                6.97 |                5.82 |                6.28 |                9.83 |                6.64 |
| TPC-DS Q42    |               81.37 |               73.91 |              100.66 |               75.13 |              157.25 |
| TPC-DS Q43    |              439.10 |              290.03 |              368.69 |              434.38 |              443.52 |
| TPC-DS Q44    |            13540.58 |             6091.32 |            10242.58 |              713.86 |              689.87 |
| TPC-DS Q45    |              118.83 |              138.56 |              170.12 |              389.41 |              177.67 |
| TPC-DS Q46    |              215.42 |              270.81 |              242.21 |              218.78 |              374.32 |
| TPC-DS Q47    |              858.45 |              830.30 |             1398.71 |             1766.31 |              899.70 |
| TPC-DS Q48    |              218.56 |              215.90 |              256.27 |             4262.96 |              233.29 |
| TPC-DS Q49    |             4367.29 |             1807.41 |             1387.88 |             2806.11 |             1190.06 |
| TPC-DS Q50    |              599.91 |              620.71 |              639.29 |              956.22 |             1698.41 |
| TPC-DS Q51    |             2630.16 |             2359.31 |             3521.56 |             2906.26 |             2919.39 |
| TPC-DS Q52    |              113.76 |              112.39 |               76.29 |              144.28 |               93.53 |
| TPC-DS Q53    |              168.27 |               94.07 |               93.02 |               94.46 |               92.57 |
| TPC-DS Q54    |              159.96 |               93.47 |               99.01 |              112.03 |              100.64 |
| TPC-DS Q55    |               63.77 |               84.81 |               88.32 |               81.87 |               83.48 |
| TPC-DS Q56    |              211.98 |              153.93 |              143.76 |              175.37 |              105.13 |
| TPC-DS Q57    |              148.52 |              138.67 |              156.00 |              154.65 |              175.92 |
| TPC-DS Q58    |              593.72 |              566.63 |              434.43 |             1420.15 |              740.28 |
| TPC-DS Q59    |             1156.92 |             1389.43 |             1394.50 |              841.72 |             1179.18 |
| TPC-DS Q60    |              170.79 |              155.65 |              171.79 |              138.46 |              158.17 |
| TPC-DS Q61    |              374.99 |              290.96 |              466.02 |              253.76 |              206.56 |
| TPC-DS Q62    |              431.74 |              437.52 |             1330.37 |              290.68 |              281.92 |
| TPC-DS Q63    |              116.64 |               93.26 |               97.65 |              101.77 |              119.41 |
| TPC-DS Q64    |             5512.87 |             5289.44 |             5451.46 |             2454.42 |             2473.21 |
| TPC-DS Q65    |             1131.13 |             1160.22 |             1227.73 |             1268.98 |             1325.79 |
| TPC-DS Q66    |             1377.60 |             1099.57 |             1783.41 |              626.22 |              324.03 |
| TPC-DS Q67    |             6882.37 |             5241.11 |             9632.85 |             6556.54 |             6443.41 |
| TPC-DS Q68    |              173.20 |              222.75 |              249.12 |              224.05 |              225.44 |
| TPC-DS Q69    |              122.60 |               97.09 |              101.38 |              116.72 |              133.60 |
| TPC-DS Q70    |             1766.13 |             1506.56 |             2949.56 |             2533.90 |             1844.66 |
| TPC-DS Q71    |              368.06 |              517.43 |             1438.37 |              210.57 |              264.60 |
| TPC-DS Q72    |             2440.92 |             2374.36 |             3836.22 |             1220.99 |             1569.78 |
| TPC-DS Q73    |               93.40 |               95.48 |              251.57 |              103.97 |              170.55 |
| TPC-DS Q74    |             2630.16 |             2244.42 |             2831.08 |             2279.26 |             2026.76 |
| TPC-DS Q75    |             7585.96 |             7110.78 |             9680.67 |             7138.73 |             8153.49 |
| TPC-DS Q76    |             8776.53 |             9602.62 |            12139.84 |             6681.83 |             1381.97 |
| TPC-DS Q77    |             1275.45 |             1242.25 |             1522.36 |              993.86 |              874.70 |
| TPC-DS Q78    |            13959.19 |            12603.61 |            16025.03 |            24159.20 |            21338.81 |
| TPC-DS Q79    |              214.57 |              222.01 |              233.69 |            11395.04 |             9483.29 |
| TPC-DS Q80    |             8340.75 |             6827.99 |            10100.91 |            36010.49 |            36431.93 |
| TPC-DS Q81    |              155.60 |              195.02 |              166.05 |              311.16 |              231.82 |
| TPC-DS Q82    |              471.30 |              447.16 |              473.04 |              661.62 |              598.52 |
| TPC-DS Q83    |              264.25 |              246.54 |              385.64 |               59.71 |               55.39 |
| TPC-DS Q84    |               62.04 |               67.49 |               61.68 |               71.60 |               37.11 |
| TPC-DS Q85    |              313.61 |              276.81 |              391.58 |              844.27 |             1249.45 |
| TPC-DS Q86    |              654.41 |              320.51 |              290.36 |              378.36 |              511.23 |
| TPC-DS Q87    |             2998.75 |             3020.85 |             3757.12 |             3982.57 |             4477.79 |
| TPC-DS Q88    |              644.96 |              423.33 |              489.26 |             3140.13 |              793.70 |
| TPC-DS Q89    |              274.09 |              158.14 |              181.59 |              459.01 |              192.15 |
| TPC-DS Q90    |               80.66 |              135.97 |              146.29 |               96.00 |              144.79 |
| TPC-DS Q91    |               51.14 |               36.85 |               36.74 |               41.68 |               30.54 |
| TPC-DS Q92    |              154.85 |              155.34 |              158.62 |              173.20 |              200.77 |
| TPC-DS Q93    |             1979.10 |             2030.37 |             2092.74 |             4357.41 |             4168.53 |
| TPC-DS Q94    |            42161.55 |            38563.52 |            45600.25 |            90188.16 |            53548.71 |
| TPC-DS Q95    |           393584.19 |           399588.34 |           807215.16 |          1529894.09 |          1564534.25 |
| TPC-DS Q96    |              756.05 |              787.66 |            22464.16 |               35.16 |              756.43 |
| TPC-DS Q97    |             3952.19 |             4114.20 |            21364.29 |             3803.27 |             4736.55 |
| TPC-DS Q98    |              508.42 |              527.54 |            12307.25 |              214.47 |              582.50 |
| TPC-DS Q99    |              421.37 |              407.49 |            13327.08 |              257.97 |              457.43 |

### Errors (failed queries)

No errors

### Warnings (result mismatch)

No warnings

### Monitoring

### Benchmarking phase: SUT deployment

| DBMS            |   CPU [CPUs] |   Max CPU |   Max RAM [Gb] |   Max RAM Cached [Gb] |
|:----------------|-------------:|----------:|---------------:|----------------------:|
| monetdb-1-1-1-1 |     13844.13 |    176.13 |        1015.99 |               1023.99 |
| monetdb-1-1-2-1 |     11996.72 |    150.23 |         957.97 |               1023.88 |
| monetdb-1-1-3-1 |     39963.18 |    124.37 |        1018.27 |               1024.00 |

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
