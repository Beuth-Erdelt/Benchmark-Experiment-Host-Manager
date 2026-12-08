## Show Summary

### Workload
TPC-DS Queries SF=30
* Type: tpcds
* Duration: 3925s 
* Code: 1796526009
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
  * disk:928984
  * datadisk:76841
  * volume_size:2.9T
  * volume_used:76G
  * cpu_list:0-223
  * requests_cpu:4
  * requests_memory:900Gi
  * limits_memory:1024Gi
  * resources_total: 4.0 CPU, 900.0 GiB RAM requested in 1 pods
    * sut: 1 x, 4.0 CPU, 900.0 GiB RAM
  * eval_parameters
    * code:1796526009
* monetdb-1-1-2-1-1 uses docker image monetdb/monetdb:Dec2025-SP3
  * RAM:2164173156352
  * CPU:INTEL(R) XEON(R) PLATINUM 8570
  * Cores:224
  * host:6.8.0-147-generic
  * node:cl-worker36
  * disk:947270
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
    * code:1796526009
* monetdb-1-2-1-1-1 uses docker image monetdb/monetdb:Dec2025-SP3
  * RAM:2164173156352
  * CPU:INTEL(R) XEON(R) PLATINUM 8570
  * Cores:224
  * host:6.8.0-147-generic
  * node:cl-worker36
  * disk:953174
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
    * code:1796526009
* monetdb-1-2-2-1-1 uses docker image monetdb/monetdb:Dec2025-SP3
  * RAM:2164173156352
  * CPU:INTEL(R) XEON(R) PLATINUM 8570
  * Cores:224
  * host:6.8.0-147-generic
  * node:cl-worker36
  * disk:1000385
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
    * code:1796526009

### Reused Storage
* loading skipped, loading times inherited from an earlier experiment: MonetDB-1

### Data Parameters of Reused Volumes
* MonetDB-1: loading values of the volume: script=Schema, indexing=Index_and_Constraints_and_Statistics

### SUT Container Restarts
* bexhoma-sut-monetdb-1-1796526009-75dfb5f48d-psx94: 0
* bexhoma-sut-monetdb-1-1796526009-8567c5d687-l7nms: 0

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
| MonetDB-1-1 |                1 |   30 |     1031.00 |           7.00 |            1.00 |        476.00 |          516.00 |              0 |         0 |             | None           |             0 | False         |              104.75 | True                |
| MonetDB-1-2 |                2 |   30 |     1031.00 |           7.00 |            1.00 |        476.00 |          516.00 |              0 |         0 |             | None           |             0 | False         |              104.75 | True                |

### Benchmarking

#### Per Connection

| connection        | phase         | job             |   experiment_run |   client |   benchmark_run |   child |    SF |   num_of_queries |   num_of_executions |   time [s] |   Geo Times [s] |   Power@Size [~Q/h] |   Throughput@Size |   tenant_id |
|:------------------|:--------------|:----------------|-----------------:|---------:|----------------:|--------:|------:|-----------------:|--------------------:|-----------:|----------------:|--------------------:|------------------:|------------:|
| monetdb-1-1-1-1-1 | monetdb-1-1-1 | monetdb-1-1-1-1 |                1 |        1 |               1 |       1 | 30.00 |               99 |                  99 |        849 |            0.93 |           119200.10 |          12593.64 |          -1 |
| monetdb-1-1-2-1-1 | monetdb-1-1-2 | monetdb-1-1-2-1 |                1 |        2 |               1 |       1 | 30.00 |               99 |                  99 |        766 |            0.76 |           146672.24 |          13958.22 |          -1 |
| monetdb-1-2-1-1-1 | monetdb-1-2-1 | monetdb-1-2-1-1 |                2 |        1 |               1 |       1 | 30.00 |               99 |                  99 |        942 |            0.93 |           120244.12 |          11350.32 |          -1 |
| monetdb-1-2-2-1-1 | monetdb-1-2-2 | monetdb-1-2-2-1 |                2 |        2 |               1 |       1 | 30.00 |               99 |                  99 |        752 |            0.77 |           143298.44 |          14218.09 |          -1 |

#### Per Phase

| DBMS          | phase         |   experiment_run |   client |   benchmark_run |   pod_count |    SF |   num_of_queries |   num_of_executions |   time [s] |   Geo Times [s] |   Power@Size [~Q/h] |   Throughput@Size |   tenant_id |
|:--------------|:--------------|-----------------:|---------:|----------------:|------------:|------:|-----------------:|--------------------:|-----------:|----------------:|--------------------:|------------------:|------------:|
| monetdb-1-1-1 | monetdb-1-1-1 |                1 |        1 |               1 |           1 | 30.00 |               99 |                  99 |        849 |            0.93 |           119200.10 |          12593.64 |          -1 |
| monetdb-1-1-2 | monetdb-1-1-2 |                1 |        2 |               1 |           1 | 30.00 |               99 |                  99 |        766 |            0.76 |           146672.24 |          13958.22 |          -1 |
| monetdb-1-2-1 | monetdb-1-2-1 |                2 |        1 |               1 |           1 | 30.00 |               99 |                  99 |        942 |            0.93 |           120244.12 |          11350.32 |          -1 |
| monetdb-1-2-2 | monetdb-1-2-2 |                2 |        2 |               1 |           1 | 30.00 |               99 |                  99 |        752 |            0.77 |           143298.44 |          14218.09 |          -1 |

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
| TPC-DS Q1     |             1260.09 |              300.49 |             1200.91 |              179.77 |
| TPC-DS Q2     |             4398.12 |             2058.16 |             3918.28 |             1661.57 |
| TPC-DS Q3     |             2686.87 |              122.49 |             2539.61 |              119.04 |
| TPC-DS Q4     |            27271.83 |            18166.84 |            25494.40 |            17673.03 |
| TPC-DS Q5     |            18788.54 |             2400.94 |            20481.61 |             2224.14 |
| TPC-DS Q6     |              574.11 |              344.20 |              591.47 |              320.32 |
| TPC-DS Q7     |             4832.67 |             1085.26 |             5308.30 |             1084.46 |
| TPC-DS Q8     |             3560.14 |              367.45 |             3855.75 |              359.33 |
| TPC-DS Q9     |             1967.12 |              710.47 |             2096.78 |              683.55 |
| TPC-DS Q10    |            18518.11 |              480.57 |            20444.02 |              523.78 |
| TPC-DS Q11    |             8055.19 |             7173.53 |             6684.69 |             6533.38 |
| TPC-DS Q12    |              205.27 |              167.12 |              233.43 |              177.51 |
| TPC-DS Q13    |              439.27 |              540.18 |              444.27 |              548.33 |
| TPC-DS Q14a+b |            35509.39 |            32249.89 |            30973.65 |            32691.32 |
| TPC-DS Q15    |              188.25 |              126.28 |              151.91 |              119.80 |
| TPC-DS Q16    |            51367.49 |            44336.06 |            46921.67 |            45228.93 |
| TPC-DS Q17    |             3979.62 |             3161.81 |             3786.55 |             3193.04 |
| TPC-DS Q18    |             1980.22 |             1941.63 |             2122.68 |             1957.27 |
| TPC-DS Q19    |              182.57 |              171.35 |              158.71 |              181.04 |
| TPC-DS Q20    |               98.33 |              113.14 |              131.69 |              143.50 |
| TPC-DS Q21    |             1978.01 |              165.15 |             1958.54 |              170.92 |
| TPC-DS Q22    |             2045.19 |             1672.03 |             1784.38 |             2389.72 |
| TPC-DS Q23a+b |            56683.72 |            52026.74 |            50839.99 |            51220.23 |
| TPC-DS Q24a+b |             5489.93 |             5577.95 |             6075.89 |             6290.72 |
| TPC-DS Q25    |             2435.60 |             2236.82 |             2624.50 |             2679.65 |
| TPC-DS Q26    |              245.54 |              162.75 |              207.42 |              159.28 |
| TPC-DS Q27    |             1485.36 |             1450.14 |             1720.07 |             1347.69 |
| TPC-DS Q28    |              621.39 |              831.57 |              808.97 |              630.59 |
| TPC-DS Q29    |             2219.71 |             2316.45 |             2442.67 |             2988.35 |
| TPC-DS Q30    |               72.20 |               75.07 |               82.57 |               70.41 |
| TPC-DS Q31    |             2813.18 |             2197.26 |             2646.23 |             2298.47 |
| TPC-DS Q32    |              135.31 |              131.66 |              146.28 |              177.03 |
| TPC-DS Q33    |              146.84 |              143.63 |              158.88 |              134.11 |
| TPC-DS Q34    |              328.01 |              123.54 |              344.81 |              114.99 |
| TPC-DS Q35    |              872.56 |              761.46 |              826.52 |             1125.56 |
| TPC-DS Q36    |             1713.69 |             1455.70 |             1526.22 |             1444.15 |
| TPC-DS Q37    |              409.22 |              434.38 |              512.45 |              473.38 |
| TPC-DS Q38    |             2378.03 |             2709.39 |             2905.11 |             2876.13 |
| TPC-DS Q39a+b |             1784.04 |             1327.29 |             1583.38 |             1301.73 |
| TPC-DS Q40    |              504.56 |              601.12 |              429.78 |              610.52 |
| TPC-DS Q41    |                5.26 |                4.75 |                6.23 |                4.55 |
| TPC-DS Q42    |              100.00 |               94.16 |               96.61 |              101.40 |
| TPC-DS Q43    |              310.23 |              290.72 |              349.97 |              309.88 |
| TPC-DS Q44    |              249.65 |              233.86 |              233.43 |              200.11 |
| TPC-DS Q45    |              127.16 |              117.83 |              128.56 |              136.05 |
| TPC-DS Q46    |              188.17 |              228.08 |              194.19 |              242.90 |
| TPC-DS Q47    |              884.94 |              851.18 |             1029.47 |             1474.71 |
| TPC-DS Q48    |              213.19 |              216.98 |              243.30 |              209.77 |
| TPC-DS Q49    |             4128.39 |             1608.36 |             4751.35 |             1582.98 |
| TPC-DS Q50    |              624.35 |              608.84 |              644.22 |              617.29 |
| TPC-DS Q51    |             3229.43 |             3023.28 |             2652.84 |             2295.57 |
| TPC-DS Q52    |              109.48 |               90.26 |               97.44 |              120.89 |
| TPC-DS Q53    |               89.26 |               90.96 |               92.46 |              161.09 |
| TPC-DS Q54    |             1460.66 |             1550.45 |             1266.34 |             1564.37 |
| TPC-DS Q55    |               93.18 |               76.35 |               66.29 |              100.50 |
| TPC-DS Q56    |              154.41 |              169.78 |              190.67 |              202.46 |
| TPC-DS Q57    |              137.37 |              141.36 |              142.78 |              131.02 |
| TPC-DS Q58    |              536.31 |              572.66 |              583.48 |              591.43 |
| TPC-DS Q59    |             1831.83 |             1167.42 |             1252.84 |             1661.79 |
| TPC-DS Q60    |              178.40 |              174.46 |              191.70 |              166.67 |
| TPC-DS Q61    |              266.63 |              424.42 |              324.63 |              312.91 |
| TPC-DS Q62    |              430.18 |              569.75 |              470.12 |              542.96 |
| TPC-DS Q63    |               94.00 |              112.89 |               99.66 |              203.45 |
| TPC-DS Q64    |             5225.84 |             5419.95 |             5532.48 |             5368.70 |
| TPC-DS Q65    |             1160.62 |             1121.63 |             1314.31 |             1208.53 |
| TPC-DS Q66    |             1184.95 |             1399.09 |             1216.77 |             1130.96 |
| TPC-DS Q67    |             6449.38 |             6492.17 |             6686.94 |             7170.95 |
| TPC-DS Q68    |              232.65 |              223.05 |              224.77 |              450.14 |
| TPC-DS Q69    |              537.46 |              410.13 |              374.68 |              370.78 |
| TPC-DS Q70    |             1526.50 |             2499.77 |             1682.09 |             2359.95 |
| TPC-DS Q71    |              397.64 |              517.85 |              316.58 |              524.46 |
| TPC-DS Q72    |             2252.10 |             2304.32 |             2200.47 |             2351.31 |
| TPC-DS Q73    |               94.83 |               97.12 |               92.11 |              139.01 |
| TPC-DS Q74    |             2874.77 |             1982.74 |             2137.28 |             1988.22 |
| TPC-DS Q75    |             7316.86 |             6409.16 |             6809.38 |             7242.92 |
| TPC-DS Q76    |             6463.58 |            12259.16 |            10253.59 |             9411.25 |
| TPC-DS Q77    |             1362.83 |             1323.51 |             1187.14 |             1545.51 |
| TPC-DS Q78    |            14473.51 |            15063.47 |            12973.51 |            13653.09 |
| TPC-DS Q79    |              222.50 |              449.66 |              231.61 |              220.37 |
| TPC-DS Q80    |             7380.29 |             8641.36 |             7189.55 |             7816.04 |
| TPC-DS Q81    |              301.10 |              242.30 |              150.28 |              145.94 |
| TPC-DS Q82    |              467.45 |              559.34 |              460.37 |              773.02 |
| TPC-DS Q83    |              260.36 |              241.60 |              267.01 |              229.58 |
| TPC-DS Q84    |               59.29 |               59.85 |               58.15 |               52.74 |
| TPC-DS Q85    |              301.43 |              395.51 |              308.97 |              304.82 |
| TPC-DS Q86    |              347.49 |              376.41 |              417.00 |              328.48 |
| TPC-DS Q87    |             2872.54 |             3801.77 |             2983.05 |             3105.33 |
| TPC-DS Q88    |              620.22 |              463.65 |              631.78 |              737.47 |
| TPC-DS Q89    |              126.53 |              174.64 |              138.85 |              123.06 |
| TPC-DS Q90    |               80.30 |              138.85 |               77.10 |              129.80 |
| TPC-DS Q91    |               37.20 |               39.61 |               37.31 |               35.48 |
| TPC-DS Q92    |              156.38 |              112.77 |              118.99 |              150.75 |
| TPC-DS Q93    |             1859.67 |             2602.95 |             2013.02 |             2270.58 |
| TPC-DS Q94    |            38929.49 |            44595.37 |            37136.71 |            40713.52 |
| TPC-DS Q95    |           429572.19 |           398210.22 |           400827.48 |           398521.14 |
| TPC-DS Q96    |              769.85 |              763.63 |              890.79 |              765.37 |
| TPC-DS Q97    |             4906.63 |             4008.51 |             3963.57 |             4971.36 |
| TPC-DS Q98    |              525.76 |              513.98 |              523.95 |              518.56 |
| TPC-DS Q99    |              552.81 |              414.11 |              418.84 |              533.16 |

### Errors (failed queries)

No errors

### Warnings (result mismatch)

No warnings

### Monitoring

### Benchmarking phase: SUT deployment

| DBMS            |   CPU [CPUs] |   Max CPU |   Max RAM [Gb] |   Max RAM Cached [Gb] |
|:----------------|-------------:|----------:|---------------:|----------------------:|
| monetdb-1-1-1-1 |     13346.88 |    131.99 |         955.07 |               1023.97 |
| monetdb-1-1-2-1 |     12451.88 |    126.57 |        1014.94 |               1023.99 |
| monetdb-1-2-1-1 |     12707.39 |    171.01 |        1006.92 |               1023.93 |
| monetdb-1-2-2-1 |     12582.98 |    182.05 |        1014.03 |               1023.89 |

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
