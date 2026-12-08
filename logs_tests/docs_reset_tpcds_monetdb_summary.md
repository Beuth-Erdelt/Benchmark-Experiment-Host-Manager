## Show Summary

### Workload
TPC-DS Queries SF=1
* Type: tpcds
* Duration: 579s 
* Code: 1796556545
* This includes the reading queries of TPC-DS.
* This experiment compares run time and resource consumption of TPC-DS queries in different DBMS.
  * TPC-DS (SF=1) data is loaded and benchmark is executed.
  * Query ordering is Q1 - Q99.
  * All instances use the same query parameters.
  * Timeout per query is 1200. A reset script (e.g. CHECKPOINT/VACUUM) runs before each benchmarking round.
  * Import sets indexes and constraints after loading and recomputes statistics.
  * Load durability is relaxed (-xld; restored after the load).
  * Experiment uses bexhoma version 0.13.5.
  * Experiment is limited to DBMS ['MonetDB'].
  * Import is handled by 8 processes (pods).
  * Loading is fixed to cl-worker38.
  * Benchmarking is fixed to cl-worker38.
  * SUT is fixed to cl-worker36.
  * Loading is tested with [8] threads, split into [8] pods.
  * Benchmarking is tested with [1] threads, split into [1] pods.
  * Benchmarking is run as [1, 2] times the number of benchmarking pods.
  * Experiment is run once.
  * Maximum DBMS across the whole cluster is 10.
  * Loading is not checked for idleness: that needs monitoring (-m or -mc).
  * SUT requests 4 CPU and 16Gi RAM.

### Connections
* monetdb-1-1-1-1-1 uses docker image monetdb/monetdb:Dec2025-SP3
  * RAM:2164173156352
  * CPU:INTEL(R) XEON(R) PLATINUM 8570
  * Cores:224
  * host:6.8.0-147-generic
  * node:cl-worker36
  * disk:932784
  * datadisk:5475
  * cpu_list:0-223
  * requests_cpu:4
  * requests_memory:16Gi
  * resources_total: 4.0 CPU, 16.0 GiB RAM requested in 1 pods
    * sut: 1 x, 4.0 CPU, 16.0 GiB RAM
  * load_durability: relaxed
  * eval_parameters
    * code:1796556545
* monetdb-1-1-2-1-1 uses docker image monetdb/monetdb:Dec2025-SP3
  * RAM:2164173156352
  * CPU:INTEL(R) XEON(R) PLATINUM 8570
  * Cores:224
  * host:6.8.0-147-generic
  * node:cl-worker36
  * disk:932908
  * datadisk:5560
  * cpu_list:0-223
  * requests_cpu:4
  * requests_memory:16Gi
  * resources_total: 4.0 CPU, 16.0 GiB RAM requested in 1 pods
    * sut: 1 x, 4.0 CPU, 16.0 GiB RAM
  * load_durability: relaxed
  * eval_parameters
    * code:1796556545
* monetdb-1-1-2-1-2 uses docker image monetdb/monetdb:Dec2025-SP3
  * RAM:2164173156352
  * CPU:INTEL(R) XEON(R) PLATINUM 8570
  * Cores:224
  * host:6.8.0-147-generic
  * node:cl-worker36
  * disk:932908
  * datadisk:5560
  * cpu_list:0-223
  * requests_cpu:4
  * requests_memory:16Gi
  * resources_total: 4.0 CPU, 16.0 GiB RAM requested in 1 pods
    * sut: 1 x, 4.0 CPU, 16.0 GiB RAM
  * load_durability: relaxed
  * eval_parameters
    * code:1796556545

### Ingestion
* MonetDB-1: 39 of 39 units ok

### SUT Container Restarts
* bexhoma-sut-monetdb-1-1796556545-b9c7d96b7-t77n9: 0

### Workflow

#### Actual

* DBMS MonetDB-1 - Experiment 1 Client 1: tpcds (1 pods)
* DBMS MonetDB-1 - Experiment 1 Client 2: tpcds (2 pods)

#### Planned

* DBMS MonetDB-1 - Experiment 1 Client 1: tpcds (1 pods)
* DBMS MonetDB-1 - Experiment 1 Client 2: tpcds (2 pods)

### Loading

#### Per Run

| DBMS        |   experiment_run |   SF |   time_load |   time_preload |   time_generate |   time_ingest |   time_postload |   loading_pods |   threads | tenant_id   | type_tenants   |   num_tenants | vol_tenants   |   Throughput [SF/h] | loading_inherited   |
|:------------|-----------------:|-----:|------------:|---------------:|----------------:|--------------:|----------------:|---------------:|----------:|:------------|:---------------|--------------:|:--------------|--------------------:|:--------------------|
| MonetDB-1-1 |                1 |    1 |      177.00 |           4.00 |            1.00 |        138.00 |           26.00 |              8 |         0 |             | None           |             0 | False         |               20.34 | False               |

### Benchmarking

#### Per Connection

| connection        | phase         | job             |   experiment_run |   client |   benchmark_run |   child |   SF |   num_of_queries |   num_of_executions |   time [s] |   Geo Times [s] |   Power@Size [~Q/h] |   Throughput@Size |   tenant_id |
|:------------------|:--------------|:----------------|-----------------:|---------:|----------------:|--------:|-----:|-----------------:|--------------------:|-----------:|----------------:|--------------------:|------------------:|------------:|
| monetdb-1-1-1-1-1 | monetdb-1-1-1 | monetdb-1-1-1-1 |                1 |        1 |               1 |       1 | 1.00 |               99 |                  99 |         11 |            0.04 |           101282.64 |          32400.00 |          -1 |
| monetdb-1-1-2-1-1 | monetdb-1-1-2 | monetdb-1-1-2-1 |                1 |        2 |               1 |       1 | 1.00 |               99 |                  99 |         24 |            0.03 |           107887.60 |          14850.00 |          -1 |
| monetdb-1-1-2-1-2 | monetdb-1-1-2 | monetdb-1-1-2-1 |                1 |        2 |               1 |       2 | 1.00 |               99 |                  99 |         19 |            0.03 |           106459.86 |          18757.89 |          -1 |

#### Per Phase

| DBMS          | phase         |   experiment_run |   client |   benchmark_run |   pod_count |   SF |   num_of_queries |   num_of_executions |   time [s] |   Geo Times [s] |   Power@Size [~Q/h] |   Throughput@Size |   tenant_id |
|:--------------|:--------------|-----------------:|---------:|----------------:|------------:|-----:|-----------------:|--------------------:|-----------:|----------------:|--------------------:|------------------:|------------:|
| monetdb-1-1-1 | monetdb-1-1-1 |                1 |        1 |               1 |           1 | 1.00 |               99 |                  99 |         11 |            0.04 |           101282.64 |          32400.00 |          -1 |
| monetdb-1-1-2 | monetdb-1-1-2 |                1 |        2 |               1 |           2 | 1.00 |              198 |                 198 |         24 |            0.03 |           107171.35 |          29700.00 |          -1 |

#### Query Completion per Phase

| phase         |   pods | TPC-DS Q1   | TPC-DS Q2   | TPC-DS Q3   | TPC-DS Q4   | TPC-DS Q5   | TPC-DS Q6   | TPC-DS Q7   | TPC-DS Q8   | TPC-DS Q9   | TPC-DS Q10   | TPC-DS Q11   | TPC-DS Q12   | TPC-DS Q13   | TPC-DS Q14a+b   | TPC-DS Q15   | TPC-DS Q16   | TPC-DS Q17   | TPC-DS Q18   | TPC-DS Q19   | TPC-DS Q20   | TPC-DS Q21   | TPC-DS Q22   | TPC-DS Q23a+b   | TPC-DS Q24a+b   | TPC-DS Q25   | TPC-DS Q26   | TPC-DS Q27   | TPC-DS Q28   | TPC-DS Q29   | TPC-DS Q30   | TPC-DS Q31   | TPC-DS Q32   | TPC-DS Q33   | TPC-DS Q34   | TPC-DS Q35   | TPC-DS Q36   | TPC-DS Q37   | TPC-DS Q38   | TPC-DS Q39a+b   | TPC-DS Q40   | TPC-DS Q41   | TPC-DS Q42   | TPC-DS Q43   | TPC-DS Q44   | TPC-DS Q45   | TPC-DS Q46   | TPC-DS Q47   | TPC-DS Q48   | TPC-DS Q49   | TPC-DS Q50   | TPC-DS Q51   | TPC-DS Q52   | TPC-DS Q53   | TPC-DS Q54   | TPC-DS Q55   | TPC-DS Q56   | TPC-DS Q57   | TPC-DS Q58   | TPC-DS Q59   | TPC-DS Q60   | TPC-DS Q61   | TPC-DS Q62   | TPC-DS Q63   | TPC-DS Q64   | TPC-DS Q65   | TPC-DS Q66   | TPC-DS Q67   | TPC-DS Q68   | TPC-DS Q69   | TPC-DS Q70   | TPC-DS Q71   | TPC-DS Q72   | TPC-DS Q73   | TPC-DS Q74   | TPC-DS Q75   | TPC-DS Q76   | TPC-DS Q77   | TPC-DS Q78   | TPC-DS Q79   | TPC-DS Q80   | TPC-DS Q81   | TPC-DS Q82   | TPC-DS Q83   | TPC-DS Q84   | TPC-DS Q85   | TPC-DS Q86   | TPC-DS Q87   | TPC-DS Q88   | TPC-DS Q89   | TPC-DS Q90   | TPC-DS Q91   | TPC-DS Q92   | TPC-DS Q93   | TPC-DS Q94   | TPC-DS Q95   | TPC-DS Q96   | TPC-DS Q97   | TPC-DS Q98   | TPC-DS Q99   | complete   |
|:--------------|-------:|:------------|:------------|:------------|:------------|:------------|:------------|:------------|:------------|:------------|:-------------|:-------------|:-------------|:-------------|:----------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:----------------|:----------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:----------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-------------|:-----------|
| monetdb-1-1-1 |      1 | 1/1         | 1/1         | 1/1         | 1/1         | 1/1         | 1/1         | 1/1         | 1/1         | 1/1         | 1/1          | 1/1          | 1/1          | 1/1          | 1/1             | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1             | 1/1             | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1             | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | 1/1          | yes        |
| monetdb-1-1-2 |      2 | 2/2         | 2/2         | 2/2         | 2/2         | 2/2         | 2/2         | 2/2         | 2/2         | 2/2         | 2/2          | 2/2          | 2/2          | 2/2          | 2/2             | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2             | 2/2             | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2             | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | 2/2          | yes        |

Pods that completed each query, out of the pods the phase ran (`completed/pods`). Counted per phase, so a failure in one phase does not change another phase's row. `complete` = every pod completed every active query.

#### Reset

| phase         | job             |   experiment_run |   client |   benchmark_run |   time_reset | reset_failed   |
|:--------------|:----------------|-----------------:|---------:|----------------:|-------------:|:---------------|
| monetdb-1-1-1 | monetdb-1-1-1-1 |                1 |        1 |               1 |         2.00 |                |
| monetdb-1-1-2 | monetdb-1-1-2-1 |                1 |        2 |               1 |         2.00 |                |

### Latency of Timer Execution [ms]
| Queries       |   monetdb-1-1-1-1-1 |   monetdb-1-1-2-1-1 |   monetdb-1-1-2-1-2 |
|:--------------|--------------------:|--------------------:|--------------------:|
| TPC-DS Q1     |               34.17 |               35.83 |               33.31 |
| TPC-DS Q2     |               53.50 |               58.60 |               57.92 |
| TPC-DS Q3     |               14.05 |               14.97 |               14.81 |
| TPC-DS Q4     |              345.76 |              304.33 |              383.20 |
| TPC-DS Q5     |               42.38 |               43.28 |               38.64 |
| TPC-DS Q6     |               34.09 |               22.83 |               22.77 |
| TPC-DS Q7     |               37.91 |               27.58 |               27.97 |
| TPC-DS Q8     |               15.19 |               14.03 |               13.76 |
| TPC-DS Q9     |               42.67 |               39.99 |               33.08 |
| TPC-DS Q10    |               22.42 |               15.37 |               17.63 |
| TPC-DS Q11    |              165.42 |              147.88 |              144.78 |
| TPC-DS Q12    |               12.62 |               13.21 |               14.27 |
| TPC-DS Q13    |               34.56 |               32.58 |               27.45 |
| TPC-DS Q14a+b |              778.35 |              745.37 |              747.91 |
| TPC-DS Q15    |               10.52 |               15.35 |               12.25 |
| TPC-DS Q16    |               24.46 |               22.69 |               29.82 |
| TPC-DS Q17    |               52.15 |               49.94 |               69.47 |
| TPC-DS Q18    |               52.54 |               29.23 |               30.23 |
| TPC-DS Q19    |               23.24 |               28.73 |               27.62 |
| TPC-DS Q20    |               18.07 |               17.61 |               18.13 |
| TPC-DS Q21    |               78.79 |               53.77 |               54.09 |
| TPC-DS Q22    |              333.68 |              351.05 |              330.35 |
| TPC-DS Q23a+b |              746.21 |              712.70 |              801.46 |
| TPC-DS Q24a+b |               89.09 |               86.01 |               91.42 |
| TPC-DS Q25    |               57.02 |               58.91 |               49.12 |
| TPC-DS Q26    |               12.90 |               12.03 |               13.06 |
| TPC-DS Q27    |               44.64 |               55.02 |               64.80 |
| TPC-DS Q28    |               30.81 |               28.81 |               31.63 |
| TPC-DS Q29    |               59.62 |               57.56 |               52.85 |
| TPC-DS Q30    |               14.01 |                8.98 |               12.32 |
| TPC-DS Q31    |               56.36 |               50.92 |               48.51 |
| TPC-DS Q32    |               15.81 |               11.94 |               16.82 |
| TPC-DS Q33    |               19.27 |               13.64 |               22.64 |
| TPC-DS Q34    |               21.19 |               23.54 |               20.24 |
| TPC-DS Q35    |               40.93 |               54.67 |               33.57 |
| TPC-DS Q36    |               55.96 |               57.46 |               49.52 |
| TPC-DS Q37    |               53.72 |               47.07 |               48.69 |
| TPC-DS Q38    |               77.69 |               60.71 |               60.15 |
| TPC-DS Q39a+b |              454.30 |              424.26 |              426.57 |
| TPC-DS Q40    |               38.60 |               31.67 |               35.78 |
| TPC-DS Q41    |                5.09 |                7.77 |                3.49 |
| TPC-DS Q42    |               22.96 |               11.57 |               15.87 |
| TPC-DS Q43    |               26.58 |               30.30 |               27.26 |
| TPC-DS Q44    |               33.55 |               35.79 |               33.57 |
| TPC-DS Q45    |                8.06 |                9.00 |                7.39 |
| TPC-DS Q46    |               23.41 |               25.61 |               20.07 |
| TPC-DS Q47    |               83.28 |               82.39 |               83.89 |
| TPC-DS Q48    |               26.00 |               19.70 |               20.09 |
| TPC-DS Q49    |               48.97 |               41.76 |               74.70 |
| TPC-DS Q50    |               57.90 |               52.69 |               65.10 |
| TPC-DS Q51    |              170.24 |              143.52 |              148.72 |
| TPC-DS Q52    |               16.40 |               19.81 |               16.12 |
| TPC-DS Q53    |               17.49 |               17.27 |               14.55 |
| TPC-DS Q54    |               13.07 |               15.68 |               18.85 |
| TPC-DS Q55    |               11.92 |               16.09 |               12.01 |
| TPC-DS Q56    |               12.63 |               13.79 |               18.44 |
| TPC-DS Q57    |               41.94 |               40.24 |               40.43 |
| TPC-DS Q58    |               16.81 |               17.76 |               21.40 |
| TPC-DS Q59    |               59.89 |               50.19 |               43.89 |
| TPC-DS Q60    |               13.03 |               12.16 |               11.35 |
| TPC-DS Q61    |               21.58 |               16.84 |               16.51 |
| TPC-DS Q62    |               15.38 |               15.07 |               15.52 |
| TPC-DS Q63    |               19.26 |               13.59 |               15.54 |
| TPC-DS Q64    |              189.33 |               80.82 |              106.51 |
| TPC-DS Q65    |               35.26 |               30.39 |               39.80 |
| TPC-DS Q66    |               22.83 |               22.69 |               22.73 |
| TPC-DS Q67    |              134.91 |              115.63 |              129.84 |
| TPC-DS Q68    |               28.07 |               40.54 |               27.89 |
| TPC-DS Q69    |               14.48 |               14.35 |               12.98 |
| TPC-DS Q70    |               28.61 |               29.94 |               40.00 |
| TPC-DS Q71    |               15.35 |               16.48 |               18.78 |
| TPC-DS Q72    |              106.09 |               85.88 |              102.02 |
| TPC-DS Q73    |               16.80 |               20.34 |               15.78 |
| TPC-DS Q74    |               51.92 |               66.03 |               59.59 |
| TPC-DS Q75    |              168.43 |              168.67 |              145.82 |
| TPC-DS Q76    |               23.12 |               22.48 |               27.36 |
| TPC-DS Q77    |               26.07 |               28.63 |               29.47 |
| TPC-DS Q78    |              230.38 |              225.95 |              224.66 |
| TPC-DS Q79    |               30.23 |               30.46 |               37.04 |
| TPC-DS Q80    |              177.11 |              163.63 |              160.15 |
| TPC-DS Q81    |               17.85 |               20.83 |               20.77 |
| TPC-DS Q82    |               72.72 |               47.06 |               48.07 |
| TPC-DS Q83    |                8.03 |               11.46 |                9.31 |
| TPC-DS Q84    |               21.52 |                8.15 |                8.05 |
| TPC-DS Q85    |               44.96 |               44.07 |               39.42 |
| TPC-DS Q86    |               13.45 |               11.62 |               10.68 |
| TPC-DS Q87    |               72.59 |               66.78 |               70.76 |
| TPC-DS Q88    |               28.49 |               29.48 |               29.93 |
| TPC-DS Q89    |               24.84 |               22.43 |               20.30 |
| TPC-DS Q90    |                9.35 |                6.43 |                6.47 |
| TPC-DS Q91    |               14.10 |               14.28 |               13.97 |
| TPC-DS Q92    |                6.26 |                8.39 |                7.83 |
| TPC-DS Q93    |               52.36 |               45.30 |               40.52 |
| TPC-DS Q94    |               11.48 |               10.42 |               11.17 |
| TPC-DS Q95    |              103.34 |               75.53 |               91.29 |
| TPC-DS Q96    |                8.67 |                7.96 |               15.21 |
| TPC-DS Q97    |               83.83 |               79.44 |               80.88 |
| TPC-DS Q98    |               29.57 |               27.58 |               23.57 |
| TPC-DS Q99    |               23.83 |               27.83 |               24.41 |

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
* TEST passed: Reset scripts ran without errors

Test successful!
