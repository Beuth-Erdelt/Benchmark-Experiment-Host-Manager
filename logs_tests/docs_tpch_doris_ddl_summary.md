## Show Summary

### Workload
TPC-H Queries SF=1
* Type: tpch
* Duration: 530s 
* Code: 1798473373
* This includes the reading queries of TPC-H.
* This experiment compares run time and resource consumption of TPC-H queries in different DBMS.
  * TPC-H (SF=1) data is loaded and benchmark is executed.
  * Query ordering is Q1 - Q22.
  * All instances use the same query parameters.
  * Timeout per query is 1800.
  * A TPC-H refresh stream (RF1+RF2) runs in parallel, with 3 pair(s) applied per round.
  * DDL parameters: table_type=duplicate,unique.
  * Load durability is relaxed (-xld; restored after the load).
  * Experiment uses bexhoma version 0.14.4.
  * Experiment is limited to DBMS ['Doris'].
  * Import is handled by 8 processes (pods).
  * Loading is fixed to cl-worker38.
  * Benchmarking is fixed to cl-worker38.
  * SUT is fixed to cl-worker36.
  * Database uses ephemeral storage of size 50Gi.
  * Loading is tested with [1] threads, split into [8] pods.
  * Benchmarking is tested with [1] threads, split into [1] pods.
  * Benchmarking is run as [3] times the number of benchmarking pods.
  * Experiment is run once.
  * Maximum DBMS across the whole cluster is 10.
  * Experiment is stopped and removed from the cluster at the first failed test (-ff).
  * Loading is not checked for idleness: that needs monitoring (-m or -mc).
  * SUT requests 16 CPU and 64Gi RAM. CPU limit is 16. RAM limit is 64Gi.

### Connections
* doris-1-1-1-1-1 uses docker image apache/doris:all-in-one-4.1.5
  * RAM:2164173156352
  * CPU:INTEL(R) XEON(R) PLATINUM 8570
  * Cores:224
  * host:6.8.0-147-generic
  * node:cl-worker36
  * disk:687423
  * datadisk:684
  * cpu_list:0-223
  * requests_cpu:16
  * requests_memory:64Gi
  * limits_cpu:16
  * limits_memory:64Gi
  * resources_total: 16.0 CPU, 64.0 GiB RAM requested in 1 pods
    * sut: 1 x, 16.0 CPU, 64.0 GiB RAM
  * load_durability: relaxed
  * eval_parameters
    * code:1798473373
    * ddl_table_type:duplicate
* doris-1-1-1-1-2 uses docker image apache/doris:all-in-one-4.1.5
  * RAM:2164173156352
  * CPU:INTEL(R) XEON(R) PLATINUM 8570
  * Cores:224
  * host:6.8.0-147-generic
  * node:cl-worker36
  * disk:687423
  * datadisk:684
  * cpu_list:0-223
  * requests_cpu:16
  * requests_memory:64Gi
  * limits_cpu:16
  * limits_memory:64Gi
  * resources_total: 16.0 CPU, 64.0 GiB RAM requested in 1 pods
    * sut: 1 x, 16.0 CPU, 64.0 GiB RAM
  * load_durability: relaxed
  * eval_parameters
    * code:1798473373
    * ddl_table_type:duplicate
* doris-1-1-1-1-3 uses docker image apache/doris:all-in-one-4.1.5
  * RAM:2164173156352
  * CPU:INTEL(R) XEON(R) PLATINUM 8570
  * Cores:224
  * host:6.8.0-147-generic
  * node:cl-worker36
  * disk:687423
  * datadisk:684
  * cpu_list:0-223
  * requests_cpu:16
  * requests_memory:64Gi
  * limits_cpu:16
  * limits_memory:64Gi
  * resources_total: 16.0 CPU, 64.0 GiB RAM requested in 1 pods
    * sut: 1 x, 16.0 CPU, 64.0 GiB RAM
  * load_durability: relaxed
  * eval_parameters
    * code:1798473373
    * ddl_table_type:duplicate
* doris-2-1-1-1-1 uses docker image apache/doris:all-in-one-4.1.5
  * RAM:2164173156352
  * CPU:INTEL(R) XEON(R) PLATINUM 8570
  * Cores:224
  * host:6.8.0-147-generic
  * node:cl-worker36
  * disk:687907
  * datadisk:707
  * cpu_list:0-223
  * requests_cpu:16
  * requests_memory:64Gi
  * limits_cpu:16
  * limits_memory:64Gi
  * resources_total: 16.0 CPU, 64.0 GiB RAM requested in 1 pods
    * sut: 1 x, 16.0 CPU, 64.0 GiB RAM
  * load_durability: relaxed
  * eval_parameters
    * code:1798473373
    * ddl_table_type:unique
* doris-2-1-1-1-2 uses docker image apache/doris:all-in-one-4.1.5
  * RAM:2164173156352
  * CPU:INTEL(R) XEON(R) PLATINUM 8570
  * Cores:224
  * host:6.8.0-147-generic
  * node:cl-worker36
  * disk:687907
  * datadisk:707
  * cpu_list:0-223
  * requests_cpu:16
  * requests_memory:64Gi
  * limits_cpu:16
  * limits_memory:64Gi
  * resources_total: 16.0 CPU, 64.0 GiB RAM requested in 1 pods
    * sut: 1 x, 16.0 CPU, 64.0 GiB RAM
  * load_durability: relaxed
  * eval_parameters
    * code:1798473373
    * ddl_table_type:unique
* doris-2-1-1-1-3 uses docker image apache/doris:all-in-one-4.1.5
  * RAM:2164173156352
  * CPU:INTEL(R) XEON(R) PLATINUM 8570
  * Cores:224
  * host:6.8.0-147-generic
  * node:cl-worker36
  * disk:687907
  * datadisk:707
  * cpu_list:0-223
  * requests_cpu:16
  * requests_memory:64Gi
  * limits_cpu:16
  * limits_memory:64Gi
  * resources_total: 16.0 CPU, 64.0 GiB RAM requested in 1 pods
    * sut: 1 x, 16.0 CPU, 64.0 GiB RAM
  * load_durability: relaxed
  * eval_parameters
    * code:1798473373
    * ddl_table_type:unique

### Ingestion
* Doris-1: 50 of 50 units ok
* Doris-2: 50 of 50 units ok

### SUT Container Restarts
* bexhoma-sut-doris-1-1798473373-7f68569b86-sdxfz: 0
* bexhoma-sut-doris-2-1798473373-74c77857b6-st4g6: 0

### Workflow

#### Actual

* DBMS Doris-1 - Experiment 1 Client 1: tpch (3 pods), tpch_refresh (1 pods)
* DBMS Doris-2 - Experiment 1 Client 1: tpch (3 pods), tpch_refresh (1 pods)

#### Planned

* DBMS Doris-1 - Experiment 1 Client 1: tpch (3 pods), tpch_refresh (1 pods)
* DBMS Doris-2 - Experiment 1 Client 1: tpch (3 pods), tpch_refresh (1 pods)

### Loading

#### Per Run

| DBMS      |   experiment_run |   SF |   time_load |   time_preload |   time_generate |   time_ingest |   time_postload |   loading_pods |   threads | tenant_id   | type_tenants   |   num_tenants | vol_tenants   |   Throughput [SF/h] | loading_inherited   |
|:----------|-----------------:|-----:|------------:|---------------:|----------------:|--------------:|----------------:|---------------:|----------:|:------------|:---------------|--------------:|:--------------|--------------------:|:--------------------|
| Doris-1-1 |                1 |    1 |       45.00 |           9.00 |           18.00 |          5.00 |            5.00 |              8 |         0 |             | None           |             0 | False         |               80.00 | False               |
| Doris-2-1 |                1 |    1 |       57.00 |          10.00 |           26.00 |          6.00 |            7.00 |              8 |         0 |             | None           |             0 | False         |               63.16 | False               |

### Benchmarking

#### Phase Factors

| phase       | configuration   |
|:------------|:----------------|
| doris-1-1-1 | Doris-1         |
| doris-2-1-1 | Doris-2         |

One row per phase, with only the setup that differs between phases; everything else is the same for all phases. Columns are named as in the connection parameters: `pods` is the number of benchmarker pods of the phase, `host_requests_*`/`host_limits_*` are the SUT's resources, `arg_*` its DBMS arguments.

#### Per Connection

| connection      | phase       | job           |   experiment_run |   client |   benchmark_run |   child |   SF |   num_of_queries |   num_of_executions |   time [s] |   Geo Times [s] |   Power@Size [~Q/h] |   Throughput@Size |   tenant_id |
|:----------------|:------------|:--------------|-----------------:|---------:|----------------:|--------:|-----:|-----------------:|--------------------:|-----------:|----------------:|--------------------:|------------------:|------------:|
| doris-1-1-1-1-1 | doris-1-1-1 | doris-1-1-1-1 |                1 |        1 |               1 |       1 | 1.00 |               22 |                  22 |          9 |            0.24 |            15062.29 |           8800.00 |          -1 |
| doris-1-1-1-1-2 | doris-1-1-1 | doris-1-1-1-1 |                1 |        1 |               1 |       2 | 1.00 |               22 |                  22 |          9 |            0.20 |            17910.93 |           8800.00 |          -1 |
| doris-1-1-1-1-3 | doris-1-1-1 | doris-1-1-1-1 |                1 |        1 |               1 |       3 | 1.00 |               22 |                  22 |          9 |            0.20 |            18364.87 |           8800.00 |          -1 |
| doris-2-1-1-1-1 | doris-2-1-1 | doris-2-1-1-1 |                1 |        1 |               1 |       1 | 1.00 |               22 |                  22 |          7 |            0.17 |            21517.74 |          11314.29 |          -1 |
| doris-2-1-1-1-2 | doris-2-1-1 | doris-2-1-1-1 |                1 |        1 |               1 |       2 | 1.00 |               22 |                  22 |          8 |            0.24 |            15073.04 |           9900.00 |          -1 |
| doris-2-1-1-1-3 | doris-2-1-1 | doris-2-1-1-1 |                1 |        1 |               1 |       3 | 1.00 |               22 |                  22 |          7 |            0.16 |            21938.76 |          11314.29 |          -1 |

#### Per Phase

| DBMS        | phase       |   experiment_run |   client |   benchmark_run |   pod_count |   SF |   num_of_queries |   num_of_executions |   time [s] |   Geo Times [s] |   Power@Size [~Q/h] |   Throughput@Size |   tenant_id |
|:------------|:------------|-----------------:|---------:|----------------:|------------:|-----:|-----------------:|--------------------:|-----------:|----------------:|--------------------:|------------------:|------------:|
| doris-1-1-1 | doris-1-1-1 |                1 |        1 |               1 |           3 | 1.00 |               66 |                  66 |          9 |            0.21 |            17047.70 |          26400.00 |          -1 |
| doris-2-1-1 | doris-2-1-1 |                1 |        1 |               1 |           3 | 1.00 |               66 |                  66 |          8 |            0.19 |            19234.01 |          29700.00 |          -1 |

#### Query Completion per Phase

| phase       |   pods | Pricing Summary Report (TPC-H Q1)   | Minimum Cost Supplier Query (TPC-H Q2)   | Shipping Priority (TPC-H Q3)   | Order Priority Checking Query (TPC-H Q4)   | Local Supplier Volume (TPC-H Q5)   | Forecasting Revenue Change (TPC-H Q6)   | Volume Shipping Query (TPC-H Q7)   | National Market Share (TPC-H Q8)   | Product Type Profit Measure (TPC-H Q9)   | Returned Item Reporting Query (TPC-H Q10)   | Important Stock Identification (TPC-H Q11)   | Shipping Modes and Order Priority (TPC-H Q12)   | Customer Distribution (TPC-H Q13)   | Promotion Effect Query (TPC-H Q14)   | Top Supplier Query (TPC-H Q15)   | Parts/Supplier Relationship (TPC-H Q16)   | Small-Quantity-Order Revenue (TPC-H Q17)   | Large Volume Customer (TPC-H Q18)   | Discounted Revenue (TPC-H Q19)   | Potential Part Promotion (TPC-H Q20)   | Suppliers Who Kept Orders Waiting Query (TPC-H Q21)   | Global Sales Opportunity Query (TPC-H Q22)   | complete   |
|:------------|-------:|:------------------------------------|:-----------------------------------------|:-------------------------------|:-------------------------------------------|:-----------------------------------|:----------------------------------------|:-----------------------------------|:-----------------------------------|:-----------------------------------------|:--------------------------------------------|:---------------------------------------------|:------------------------------------------------|:------------------------------------|:-------------------------------------|:---------------------------------|:------------------------------------------|:-------------------------------------------|:------------------------------------|:---------------------------------|:---------------------------------------|:------------------------------------------------------|:---------------------------------------------|:-----------|
| doris-1-1-1 |      3 | 3/3                                 | 3/3                                      | 3/3                            | 3/3                                        | 3/3                                | 3/3                                     | 3/3                                | 3/3                                | 3/3                                      | 3/3                                         | 3/3                                          | 3/3                                             | 3/3                                 | 3/3                                  | 3/3                              | 3/3                                       | 3/3                                        | 3/3                                 | 3/3                              | 3/3                                    | 3/3                                                   | 3/3                                          | yes        |
| doris-2-1-1 |      3 | 3/3                                 | 3/3                                      | 3/3                            | 3/3                                        | 3/3                                | 3/3                                     | 3/3                                | 3/3                                | 3/3                                      | 3/3                                         | 3/3                                          | 3/3                                             | 3/3                                 | 3/3                                  | 3/3                              | 3/3                                       | 3/3                                        | 3/3                                 | 3/3                              | 3/3                                    | 3/3                                                   | 3/3                                          | yes        |

Pods that completed each query, out of the pods the phase ran (`completed/pods`). Counted per phase, so a failure in one phase does not change another phase's row. `complete` = every pod completed every active query.

### tpch_refresh

| connection      | phase       | job           |   experiment_run |   client |   benchmark_run |   pod_count | benchmark_begin     | benchmark_end       |   benchmark_duration |
|:----------------|:------------|:--------------|-----------------:|---------:|----------------:|------------:|:--------------------|:--------------------|---------------------:|
| doris-1-1-1-2-1 | doris-1-1-1 | doris-1-1-1-2 |                1 |        1 |               2 |           1 | 2026-12-28 17:02:54 | 2026-12-28 17:02:55 |                    1 |
| doris-2-1-1-2-1 | doris-2-1-1 | doris-2-1-1-2 |                1 |        1 |               2 |           1 | 2026-12-28 17:03:51 | 2026-12-28 17:03:54 |                    3 |

### Latency of Timer Execution [ms]
| Queries                                             |   doris-1-1-1-1-1 |   doris-1-1-1-1-2 |   doris-1-1-1-1-3 |   doris-2-1-1-1-1 |   doris-2-1-1-1-2 |   doris-2-1-1-1-3 |
|:----------------------------------------------------|------------------:|------------------:|------------------:|------------------:|------------------:|------------------:|
| Pricing Summary Report (TPC-H Q1)                   |            450.13 |            448.63 |            324.75 |            294.28 |            261.77 |            483.15 |
| Minimum Cost Supplier Query (TPC-H Q2)              |            304.21 |            300.11 |            222.15 |             19.49 |            181.27 |             10.64 |
| Shipping Priority (TPC-H Q3)                        |            139.67 |            251.99 |            250.22 |            173.83 |            137.89 |            175.00 |
| Order Priority Checking Query (TPC-H Q4)            |            226.49 |            503.22 |            502.78 |            475.46 |            330.60 |            474.00 |
| Local Supplier Volume (TPC-H Q5)                    |            551.31 |            275.52 |            266.48 |            384.93 |            207.49 |            384.27 |
| Forecasting Revenue Change (TPC-H Q6)               |            133.41 |             31.93 |             32.91 |             37.97 |            288.44 |             42.73 |
| Volume Shipping Query (TPC-H Q7)                    |            138.74 |            368.68 |            372.92 |            321.40 |            560.83 |            421.69 |
| National Market Share (TPC-H Q8)                    |            507.19 |            773.85 |            775.07 |            771.63 |            338.04 |            754.52 |
| Product Type Profit Measure (TPC-H Q9)              |            553.39 |            343.36 |            343.35 |            380.05 |            394.64 |            387.08 |
| Returned Item Reporting Query (TPC-H Q10)           |            298.47 |            223.01 |            225.55 |            120.74 |            156.99 |            138.58 |
| Important Stock Identification (TPC-H Q11)          |            231.13 |             18.27 |             20.14 |             13.88 |            614.47 |             12.25 |
| Shipping Modes and Order Priority (TPC-H Q12)       |            306.25 |            551.94 |            507.88 |            446.13 |            383.97 |            459.84 |
| Customer Distribution (TPC-H Q13)                   |            453.98 |            198.15 |            195.42 |            288.85 |             84.55 |            274.71 |
| Promotion Effect Query (TPC-H Q14)                  |            192.60 |            122.15 |            115.36 |            127.74 |            382.24 |            125.70 |
| Top Supplier Query (TPC-H Q15)                      |            121.47 |            100.25 |             97.98 |            144.08 |            134.84 |             91.12 |
| Parts/Supplier Relationship (TPC-H Q16)             |            291.05 |            156.03 |            205.32 |            204.35 |            434.69 |            302.11 |
| Small-Quantity-Order Revenue (TPC-H Q17)            |             66.39 |            229.22 |            228.16 |            125.59 |            148.80 |            130.82 |
| Large Volume Customer (TPC-H Q18)                   |            257.22 |            370.59 |            367.50 |            216.82 |            170.16 |            379.06 |
| Discounted Revenue (TPC-H Q19)                      |            136.83 |             66.12 |             66.82 |            192.91 |             84.88 |             51.79 |
| Potential Part Promotion (TPC-H Q20)                |            215.60 |            183.06 |            177.31 |            131.34 |            334.89 |            163.75 |
| Suppliers Who Kept Orders Waiting Query (TPC-H Q21) |            313.12 |            296.69 |            308.40 |            260.21 |            321.41 |            235.69 |
| Global Sales Opportunity Query (TPC-H Q22)          |            165.36 |            122.41 |            106.54 |             86.76 |            132.36 |             85.03 |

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
* TEST passed: tpch_refresh: Every job has a duration

Test successful!
