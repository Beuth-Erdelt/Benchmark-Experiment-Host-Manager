## Show Summary

### Workload
TPC-DS Queries SF=3
* Type: tpcds
* Duration: 688s 
* Code: 1796941404
* This includes the reading queries of TPC-DS.
* This experiment compares run time and resource consumption of TPC-DS queries in different DBMS.
  * TPC-DS (SF=3) data is loaded and benchmark is executed.
  * Query ordering is Q1 - Q99.
  * All instances use the same query parameters.
  * Timeout per query is 1800.
  * Import sets indexes and constraints after loading and recomputes statistics.
  * Load durability is relaxed (-xld; restored after the load).
  * Experiment uses bexhoma version 0.13.6.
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
  * disk:1140928
  * datadisk:12126
  * cpu_list:0-223
  * requests_cpu:4
  * requests_memory:128Gi
  * limits_memory:128Gi
  * resources_total: 4.0 CPU, 128.0 GiB RAM requested in 1 pods
    * sut: 1 x, 4.0 CPU, 128.0 GiB RAM
  * load_durability: relaxed
  * eval_parameters
    * code:1796941404

### Ingestion
* MonetDB-1: 39 of 39 units ok

### SUT Container Restarts
* bexhoma-sut-monetdb-1-1796941404-679647c8f4-mk66w: 0

### Workflow

#### Actual

* DBMS MonetDB-1 - Experiment 1 Client 1: tpcds (1 pods)

#### Planned

* DBMS MonetDB-1 - Experiment 1 Client 1: tpcds (1 pods)

### Loading

#### Per Run

| DBMS        |   experiment_run |   SF |   time_load |   time_preload |   time_generate |   time_ingest |   time_postload |   loading_pods |   threads | tenant_id   | type_tenants   |   num_tenants | vol_tenants   |   Throughput [SF/h] | loading_inherited   |
|:------------|-----------------:|-----:|------------:|---------------:|----------------:|--------------:|----------------:|---------------:|----------:|:------------|:---------------|--------------:|:--------------|--------------------:|:--------------------|
| MonetDB-1-1 |                1 |    3 |      416.00 |           1.00 |            1.00 |        347.00 |           56.00 |              8 |         0 |             | None           |             0 | False         |               25.96 | False               |

### Benchmarking

#### Per Connection

| connection        | phase         | job             |   experiment_run |   client |   benchmark_run |   child |   SF |   num_of_queries |   num_of_executions |   time [s] |   Geo Times [s] |   Power@Size [~Q/h] |   Throughput@Size |   tenant_id |
|:------------------|:--------------|:----------------|-----------------:|---------:|----------------:|--------:|-----:|-----------------:|--------------------:|-----------:|----------------:|--------------------:|------------------:|------------:|
| monetdb-1-1-1-1-1 | monetdb-1-1-1 | monetdb-1-1-1-1 |                1 |        1 |               1 |       1 | 3.00 |               99 |                  99 |         31 |            0.08 |           137658.21 |          34490.32 |          -1 |

#### Per Phase

| DBMS          | phase         |   experiment_run |   client |   benchmark_run |   pod_count |   SF |   num_of_queries |   num_of_executions |   time [s] |   Geo Times [s] |   Power@Size [~Q/h] |   Throughput@Size |   tenant_id |
|:--------------|:--------------|-----------------:|---------:|----------------:|------------:|-----:|-----------------:|--------------------:|-----------:|----------------:|--------------------:|------------------:|------------:|
| monetdb-1-1-1 | monetdb-1-1-1 |                1 |        1 |               1 |           1 | 3.00 |               99 |                  99 |         31 |            0.08 |           137658.21 |          34490.32 |          -1 |

#### Query Completion per Phase

| phase         |   pods | TPC-DS Q1   | TPC-DS Q2   | TPC-DS Q3   | TPC-DS Q4   | TPC-DS Q5   | TPC-DS Q6   | TPC-DS Q7   | TPC-DS Q8   | TPC-DS Q9   | TPC-DS Q10   | TPC-DS Q11   | TPC-DS Q12   | TPC-DS Q13   | TPC-DS Q14a+b   | TPC-DS Q15   | TPC-DS Q16   | TPC-DS Q17   | TPC-DS Q18   | TPC-DS Q19   | TPC-DS Q20   | TPC-DS Q21   | TPC-DS Q22   | TPC-DS Q23a+b   | TPC-DS Q24a+b   | TPC-DS Q25   | TPC-DS Q26   | TPC-DS Q27   | TPC-DS Q28   | TPC-DS Q29   | TPC-DS Q30   | TPC-DS Q31   | TPC-DS Q32   | TPC-DS Q33   | TPC-DS Q34   | TPC-DS Q35   | TPC-DS Q36   | TPC-DS Q37   | TPC-DS Q38   | TPC-DS Q39a+b   | TPC-DS Q40   | TPC-DS Q41   | TPC-DS Q42   | TPC-DS Q43   | TPC-DS Q44   | TPC-DS Q45   | TPC-DS Q46   | TPC-DS Q47   | TPC-DS Q48   | TPC-DS Q49   | TPC-DS Q50   | TPC-DS Q51   | TPC-DS Q52   | TPC-DS Q53   | TPC-DS Q54   | TPC-DS Q55   | TPC-DS Q56   | TPC-DS Q57   | TPC-DS Q58   | TPC-DS Q59   | TPC-DS Q60   | TPC-DS Q61   | TPC-DS Q62   | TPC-DS Q63   | TPC-DS Q64   | TPC-DS Q65   | TPC-DS Q66   | TPC-DS Q67   | TPC-DS Q68   | TPC-DS Q69   | TPC-DS Q70   | TPC-DS Q71   | TPC-DS Q72   | TPC-DS Q73   | TPC-DS Q74   | TPC-DS Q75   | TPC-DS Q76   | TPC-DS Q77   | TPC-DS Q78   | TPC-DS Q79   | TPC-DS Q80   | TPC-DS Q81   | TPC-DS Q82   | TPC-DS Q83   | TPC-DS Q84   | TPC-DS Q85   | TPC-DS Q86   | TPC-DS Q87   | TPC-DS Q88   | TPC-DS Q89   | TPC-DS Q90   | TPC-DS Q91   | TPC-DS Q92   | TPC-DS Q93   | TPC-DS Q94   | TPC-DS Q95   | TPC-DS Q96   | TPC-DS Q97   | TPC-DS Q98   | TPC-DS Q99   | complete   |
|:--------------|-------:|:------------|:------------|:------------|:------------|:------------|:------------|:------------|:------------|:------------|:-------------|:-------------|:-------------|:-------------|:----------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:----------------|:----------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:----------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-----------|
| monetdb-1-1-1 |      1 | 1/1         | 1/1         | 1/1         | 1/1         | 1/1         | 1/1         | 1/1         | 1/1         | 1/1         | 1/1          | 1/1          | 1/1          | 1/1          | 1/1             | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1             | 1/1             | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1             | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | yes        |

Pods that completed each query, out of the pods the phase ran (`completed/pods`). Counted per phase, so a failure in one phase does not change another phase's row. `complete` = every pod completed every active query.

### Latency of Timer Execution [ms]
| Queries       |   monetdb-1-1-1-1-1 |
|:--------------|--------------------:|
| TPC-DS Q1     |               55.05 |
| TPC-DS Q2     |              137.08 |
| TPC-DS Q3     |               33.70 |
| TPC-DS Q4     |             1205.30 |
| TPC-DS Q5     |              127.35 |
| TPC-DS Q6     |               56.91 |
| TPC-DS Q7     |               52.68 |
| TPC-DS Q8     |               43.05 |
| TPC-DS Q9     |              101.99 |
| TPC-DS Q10    |               26.36 |
| TPC-DS Q11    |              519.31 |
| TPC-DS Q12    |               21.79 |
| TPC-DS Q13    |               68.64 |
| TPC-DS Q14a+b |             2232.43 |
| TPC-DS Q15    |               23.95 |
| TPC-DS Q16    |              108.78 |
| TPC-DS Q17    |              157.53 |
| TPC-DS Q18    |               96.03 |
| TPC-DS Q19    |               54.36 |
| TPC-DS Q20    |               24.34 |
| TPC-DS Q21    |              100.30 |
| TPC-DS Q22    |             1288.80 |
| TPC-DS Q23a+b |             2374.58 |
| TPC-DS Q24a+b |              259.31 |
| TPC-DS Q25    |              184.91 |
| TPC-DS Q26    |               31.64 |
| TPC-DS Q27    |              167.14 |
| TPC-DS Q28    |               86.96 |
| TPC-DS Q29    |              183.79 |
| TPC-DS Q30    |               15.92 |
| TPC-DS Q31    |              156.77 |
| TPC-DS Q32    |               28.13 |
| TPC-DS Q33    |               32.09 |
| TPC-DS Q34    |               37.18 |
| TPC-DS Q35    |               81.67 |
| TPC-DS Q36    |              144.22 |
| TPC-DS Q37    |              135.19 |
| TPC-DS Q38    |              213.11 |
| TPC-DS Q39a+b |             1180.97 |
| TPC-DS Q40    |               81.31 |
| TPC-DS Q41    |                5.14 |
| TPC-DS Q42    |               26.40 |
| TPC-DS Q43    |               68.04 |
| TPC-DS Q44    |               46.99 |
| TPC-DS Q45    |               15.85 |
| TPC-DS Q46    |               61.85 |
| TPC-DS Q47    |              205.76 |
| TPC-DS Q48    |               48.55 |
| TPC-DS Q49    |              164.80 |
| TPC-DS Q50    |              171.99 |
| TPC-DS Q51    |              452.75 |
| TPC-DS Q52    |               28.80 |
| TPC-DS Q53    |               37.80 |
| TPC-DS Q54    |               31.17 |
| TPC-DS Q55    |               34.71 |
| TPC-DS Q56    |               29.99 |
| TPC-DS Q57    |               65.35 |
| TPC-DS Q58    |               63.30 |
| TPC-DS Q59    |              123.00 |
| TPC-DS Q60    |               26.86 |
| TPC-DS Q61    |               50.76 |
| TPC-DS Q62    |               28.87 |
| TPC-DS Q63    |               33.22 |
| TPC-DS Q64    |              398.50 |
| TPC-DS Q65    |              117.18 |
| TPC-DS Q66    |               49.86 |
| TPC-DS Q67    |              559.55 |
| TPC-DS Q68    |               72.18 |
| TPC-DS Q69    |               18.64 |
| TPC-DS Q70    |               83.84 |
| TPC-DS Q71    |               43.82 |
| TPC-DS Q72    |              208.61 |
| TPC-DS Q73    |               34.69 |
| TPC-DS Q74    |              169.15 |
| TPC-DS Q75    |              491.30 |
| TPC-DS Q76    |               59.01 |
| TPC-DS Q77    |               84.33 |
| TPC-DS Q78    |              813.10 |
| TPC-DS Q79    |               53.29 |
| TPC-DS Q80    |              592.45 |
| TPC-DS Q81    |               17.34 |
| TPC-DS Q82    |              158.03 |
| TPC-DS Q83    |               11.12 |
| TPC-DS Q84    |               42.33 |
| TPC-DS Q85    |               26.42 |
| TPC-DS Q86    |               25.49 |
| TPC-DS Q87    |              199.12 |
| TPC-DS Q88    |               83.92 |
| TPC-DS Q89    |               41.93 |
| TPC-DS Q90    |                8.30 |
| TPC-DS Q91    |               14.20 |
| TPC-DS Q92    |               16.14 |
| TPC-DS Q93    |              119.67 |
| TPC-DS Q94    |               30.93 |
| TPC-DS Q95    |              450.70 |
| TPC-DS Q96    |               13.43 |
| TPC-DS Q97    |              227.56 |
| TPC-DS Q98    |               47.97 |
| TPC-DS Q99    |               49.47 |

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
