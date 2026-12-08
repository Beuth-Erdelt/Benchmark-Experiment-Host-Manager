## Show Summary

### Workload
TPC-DS Queries SF=3
* Type: tpcds
* Duration: 737s 
* Code: 1796520923
* This includes the reading queries of TPC-DS.
* This experiment compares run time and resource consumption of TPC-DS queries in different DBMS.
  * TPC-DS (SF=3) data is loaded and benchmark is executed.
  * Query ordering is Q1 - Q99.
  * All instances use the same query parameters.
  * Timeout per query is 1800.
  * Import sets indexes and constraints after loading and recomputes statistics.
  * Load durability is relaxed (-xld; restored after the load).
  * Experiment uses bexhoma version 0.13.5.
  * Experiment is limited to DBMS ['MonetDB'].
  * Import is handled by 8 processes (pods).
  * Loading is fixed to cl-worker38.
  * Benchmarking is fixed to cl-worker38.
  * SUT is fixed to cl-worker36.
  * Database uses ephemeral storage of size 50Gi.
  * Loading is tested with [1] threads, split into [8] pods.
  * Benchmarking is tested with [1] threads, split into [1] pods.
  * Benchmarking is run as [1] times the number of benchmarking pods.
  * Experiment is run once.
  * Maximum DBMS across the whole cluster is 10.
  * Loading is not checked for idleness: that needs monitoring (-m or -mc).
  * SUT requests 4 CPU and 128Gi RAM. RAM limit is 128Gi.

### Connections
* monetdb-1-1-1-1-1 uses docker image monetdb/monetdb:Dec2025-SP3
  * RAM:2164173156352
  * CPU:INTEL(R) XEON(R) PLATINUM 8570
  * Cores:224
  * host:6.8.0-147-generic
  * node:cl-worker36
  * disk:975506
  * datadisk:12124
  * cpu_list:0-223
  * requests_cpu:4
  * requests_memory:128Gi
  * limits_memory:128Gi
  * resources_total: 4.0 CPU, 128.0 GiB RAM requested in 1 pods
    * sut: 1 x, 4.0 CPU, 128.0 GiB RAM
  * load_durability: relaxed
  * eval_parameters
    * code:1796520923

### Ingestion
* MonetDB-1: 39 of 39 units ok

### SUT Container Restarts
* bexhoma-sut-monetdb-1-1796520923-5f96487544-lrh6k: 0

### Workflow

#### Actual

* DBMS MonetDB-1 - Experiment 1 Client 1: tpcds (1 pods)

#### Planned

* DBMS MonetDB-1 - Experiment 1 Client 1: tpcds (1 pods)

### Loading

#### Per Run

| DBMS        |   experiment_run |   SF |   time_load |   time_preload |   time_generate |   time_ingest |   time_postload |   loading_pods |   threads | tenant_id   | type_tenants   |   num_tenants | vol_tenants   |   Throughput [SF/h] | loading_inherited   |
|:------------|-----------------:|-----:|------------:|---------------:|----------------:|--------------:|----------------:|---------------:|----------:|:------------|:---------------|--------------:|:--------------|--------------------:|:--------------------|
| MonetDB-1-1 |                1 |    3 |      400.00 |           4.00 |            1.00 |        316.00 |           67.00 |              8 |         0 |             | None           |             0 | False         |               27.00 | False               |

### Benchmarking

#### Per Connection

| connection        | phase         | job             |   experiment_run |   client |   benchmark_run |   child |   SF |   num_of_queries |   num_of_executions |   time [s] |   Geo Times [s] |   Power@Size [~Q/h] |   Throughput@Size |   tenant_id |
|:------------------|:--------------|:----------------|-----------------:|---------:|----------------:|--------:|-----:|-----------------:|--------------------:|-----------:|----------------:|--------------------:|------------------:|------------:|
| monetdb-1-1-1-1-1 | monetdb-1-1-1 | monetdb-1-1-1-1 |                1 |        1 |               1 |       1 | 3.00 |               99 |                  99 |         40 |            0.09 |           120810.02 |          26730.00 |          -1 |

#### Per Phase

| DBMS          | phase         |   experiment_run |   client |   benchmark_run |   pod_count |   SF |   num_of_queries |   num_of_executions |   time [s] |   Geo Times [s] |   Power@Size [~Q/h] |   Throughput@Size |   tenant_id |
|:--------------|:--------------|-----------------:|---------:|----------------:|------------:|-----:|-----------------:|--------------------:|-----------:|----------------:|--------------------:|------------------:|------------:|
| monetdb-1-1-1 | monetdb-1-1-1 |                1 |        1 |               1 |           1 | 3.00 |               99 |                  99 |         40 |            0.09 |           120810.02 |          26730.00 |          -1 |

#### Query Completion per Phase

| phase         |   pods | TPC-DS Q1   | TPC-DS Q2   | TPC-DS Q3   | TPC-DS Q4   | TPC-DS Q5   | TPC-DS Q6   | TPC-DS Q7   | TPC-DS Q8   | TPC-DS Q9   | TPC-DS Q10   | TPC-DS Q11   | TPC-DS Q12   | TPC-DS Q13   | TPC-DS Q14a+b   | TPC-DS Q15   | TPC-DS Q16   | TPC-DS Q17   | TPC-DS Q18   | TPC-DS Q19   | TPC-DS Q20   | TPC-DS Q21   | TPC-DS Q22   | TPC-DS Q23a+b   | TPC-DS Q24a+b   | TPC-DS Q25   | TPC-DS Q26   | TPC-DS Q27   | TPC-DS Q28   | TPC-DS Q29   | TPC-DS Q30   | TPC-DS Q31   | TPC-DS Q32   | TPC-DS Q33   | TPC-DS Q34   | TPC-DS Q35   | TPC-DS Q36   | TPC-DS Q37   | TPC-DS Q38   | TPC-DS Q39a+b   | TPC-DS Q40   | TPC-DS Q41   | TPC-DS Q42   | TPC-DS Q43   | TPC-DS Q44   | TPC-DS Q45   | TPC-DS Q46   | TPC-DS Q47   | TPC-DS Q48   | TPC-DS Q49   | TPC-DS Q50   | TPC-DS Q51   | TPC-DS Q52   | TPC-DS Q53   | TPC-DS Q54   | TPC-DS Q55   | TPC-DS Q56   | TPC-DS Q57   | TPC-DS Q58   | TPC-DS Q59   | TPC-DS Q60   | TPC-DS Q61   | TPC-DS Q62   | TPC-DS Q63   | TPC-DS Q64   | TPC-DS Q65   | TPC-DS Q66   | TPC-DS Q67   | TPC-DS Q68   | TPC-DS Q69   | TPC-DS Q70   | TPC-DS Q71   | TPC-DS Q72   | TPC-DS Q73   | TPC-DS Q74   | TPC-DS Q75   | TPC-DS Q76   | TPC-DS Q77   | TPC-DS Q78   | TPC-DS Q79   | TPC-DS Q80   | TPC-DS Q81   | TPC-DS Q82   | TPC-DS Q83   | TPC-DS Q84   | TPC-DS Q85   | TPC-DS Q86   | TPC-DS Q87   | TPC-DS Q88   | TPC-DS Q89   | TPC-DS Q90   | TPC-DS Q91   | TPC-DS Q92   | TPC-DS Q93   | TPC-DS Q94   | TPC-DS Q95   | TPC-DS Q96   | TPC-DS Q97   | TPC-DS Q98   | TPC-DS Q99   | complete   |
|:--------------|-------:|:------------|:------------|:------------|:------------|:------------|:------------|:------------|:------------|:------------|:-------------|:-------------|:-------------|:-------------|:----------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:----------------|:----------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:----------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-----------|
| monetdb-1-1-1 |      1 | 1/1         | 1/1         | 1/1         | 1/1         | 1/1         | 1/1         | 1/1         | 1/1         | 1/1         | 1/1          | 1/1          | 1/1          | 1/1          | 1/1             | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1             | 1/1             | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1             | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | yes        |

Pods that completed each query, out of the pods the phase ran (`completed/pods`). Counted per phase, so a failure in one phase does not change another phase's row. `complete` = every pod completed every active query.

### Latency of Timer Execution [ms]
| Queries       |   monetdb-1-1-1-1-1 |
|:--------------|--------------------:|
| TPC-DS Q1     |               49.83 |
| TPC-DS Q2     |              141.88 |
| TPC-DS Q3     |               35.11 |
| TPC-DS Q4     |             1135.93 |
| TPC-DS Q5     |              142.63 |
| TPC-DS Q6     |               63.78 |
| TPC-DS Q7     |               54.41 |
| TPC-DS Q8     |               37.18 |
| TPC-DS Q9     |              117.69 |
| TPC-DS Q10    |               32.47 |
| TPC-DS Q11    |              552.70 |
| TPC-DS Q12    |               27.12 |
| TPC-DS Q13    |               74.64 |
| TPC-DS Q14a+b |             2880.54 |
| TPC-DS Q15    |               21.54 |
| TPC-DS Q16    |              132.40 |
| TPC-DS Q17    |              200.86 |
| TPC-DS Q18    |              110.76 |
| TPC-DS Q19    |               65.17 |
| TPC-DS Q20    |               27.07 |
| TPC-DS Q21    |              119.22 |
| TPC-DS Q22    |             1678.51 |
| TPC-DS Q23a+b |             2659.93 |
| TPC-DS Q24a+b |              708.65 |
| TPC-DS Q25    |              385.75 |
| TPC-DS Q26    |               36.70 |
| TPC-DS Q27    |              155.54 |
| TPC-DS Q28    |               90.93 |
| TPC-DS Q29    |              183.66 |
| TPC-DS Q30    |               15.49 |
| TPC-DS Q31    |              160.29 |
| TPC-DS Q32    |               27.93 |
| TPC-DS Q33    |               43.07 |
| TPC-DS Q34    |               38.75 |
| TPC-DS Q35    |              109.87 |
| TPC-DS Q36    |              156.55 |
| TPC-DS Q37    |               86.92 |
| TPC-DS Q38    |              227.89 |
| TPC-DS Q39a+b |             1238.29 |
| TPC-DS Q40    |              139.29 |
| TPC-DS Q41    |                6.63 |
| TPC-DS Q42    |               48.55 |
| TPC-DS Q43    |               71.88 |
| TPC-DS Q44    |               73.09 |
| TPC-DS Q45    |               17.30 |
| TPC-DS Q46    |               64.60 |
| TPC-DS Q47    |              194.05 |
| TPC-DS Q48    |               50.87 |
| TPC-DS Q49    |              128.64 |
| TPC-DS Q50    |              151.38 |
| TPC-DS Q51    |              459.62 |
| TPC-DS Q52    |               33.29 |
| TPC-DS Q53    |               34.93 |
| TPC-DS Q54    |               29.81 |
| TPC-DS Q55    |               29.76 |
| TPC-DS Q56    |               27.88 |
| TPC-DS Q57    |               71.84 |
| TPC-DS Q58    |               68.63 |
| TPC-DS Q59    |              119.29 |
| TPC-DS Q60    |               31.42 |
| TPC-DS Q61    |               47.47 |
| TPC-DS Q62    |               29.83 |
| TPC-DS Q63    |               30.59 |
| TPC-DS Q64    |              421.07 |
| TPC-DS Q65    |              129.37 |
| TPC-DS Q66    |               42.27 |
| TPC-DS Q67    |             1006.69 |
| TPC-DS Q68    |               68.43 |
| TPC-DS Q69    |               31.79 |
| TPC-DS Q70    |               85.46 |
| TPC-DS Q71    |               46.59 |
| TPC-DS Q72    |              216.00 |
| TPC-DS Q73    |               35.37 |
| TPC-DS Q74    |              602.76 |
| TPC-DS Q75    |              503.52 |
| TPC-DS Q76    |               58.99 |
| TPC-DS Q77    |              147.26 |
| TPC-DS Q78    |             1317.11 |
| TPC-DS Q79    |               73.49 |
| TPC-DS Q80    |              569.19 |
| TPC-DS Q81    |               23.34 |
| TPC-DS Q82    |              183.38 |
| TPC-DS Q83    |               32.93 |
| TPC-DS Q84    |               12.19 |
| TPC-DS Q85    |               42.74 |
| TPC-DS Q86    |               49.57 |
| TPC-DS Q87    |              369.54 |
| TPC-DS Q88    |              145.63 |
| TPC-DS Q89    |               47.90 |
| TPC-DS Q90    |               10.30 |
| TPC-DS Q91    |               14.34 |
| TPC-DS Q92    |               12.04 |
| TPC-DS Q93    |              133.20 |
| TPC-DS Q94    |               30.19 |
| TPC-DS Q95    |              526.81 |
| TPC-DS Q96    |               16.01 |
| TPC-DS Q97    |              250.59 |
| TPC-DS Q98    |               49.00 |
| TPC-DS Q99    |               37.81 |

### Errors (failed queries)

No errors

### Warnings (result mismatch)

No warnings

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
