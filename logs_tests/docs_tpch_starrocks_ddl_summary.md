## Show Summary

### Workload
TPC-H Queries SF=1
* Type: tpch
* Duration: 421s 
* Code: 1795949466
* This includes the reading queries of TPC-H.
* This experiment compares run time and resource consumption of TPC-H queries in different DBMS.
  * TPC-H (SF=1) data is loaded and benchmark is executed.
  * Query ordering is Q1 - Q22.
  * All instances use the same query parameters.
  * Timeout per query is 1800.
  * A TPC-H refresh stream (RF1+RF2) runs in parallel, with 3 pair(s) applied per round.
  * DDL parameters: table_type=duplicate,primary.
  * Load durability is relaxed (-xld; restored after the load).
  * Experiment uses bexhoma version 0.13.1.
  * Experiment is limited to DBMS ['StarRocks'].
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
  * SUT requests 16 CPU and 64Gi RAM. CPU limit is 16. RAM limit is 64Gi.

### Connections
* starrocks-1-1-1-1-1 uses docker image starrocks/allin1-ubuntu:4.1.8
  * RAM:2164173156352
  * CPU:INTEL(R) XEON(R) PLATINUM 8570
  * Cores:224
  * host:6.8.0-147-generic
  * node:cl-worker36
  * disk:651278
  * datadisk:1736
  * cpu_list:0-223
  * requests_cpu:16
  * requests_memory:64Gi
  * limits_cpu:16
  * limits_memory:64Gi
  * resources_total: 16.0 CPU, 64.0 GiB RAM requested in 1 pods
    * sut: 1 x, 16.0 CPU, 64.0 GiB RAM
  * load_durability: relaxed
  * eval_parameters
    * code:1795949466
    * ddl_table_type:duplicate
* starrocks-1-1-1-1-2 uses docker image starrocks/allin1-ubuntu:4.1.8
  * RAM:2164173156352
  * CPU:INTEL(R) XEON(R) PLATINUM 8570
  * Cores:224
  * host:6.8.0-147-generic
  * node:cl-worker36
  * disk:651278
  * datadisk:1736
  * cpu_list:0-223
  * requests_cpu:16
  * requests_memory:64Gi
  * limits_cpu:16
  * limits_memory:64Gi
  * resources_total: 16.0 CPU, 64.0 GiB RAM requested in 1 pods
    * sut: 1 x, 16.0 CPU, 64.0 GiB RAM
  * load_durability: relaxed
  * eval_parameters
    * code:1795949466
    * ddl_table_type:duplicate
* starrocks-1-1-1-1-3 uses docker image starrocks/allin1-ubuntu:4.1.8
  * RAM:2164173156352
  * CPU:INTEL(R) XEON(R) PLATINUM 8570
  * Cores:224
  * host:6.8.0-147-generic
  * node:cl-worker36
  * disk:651278
  * datadisk:1736
  * cpu_list:0-223
  * requests_cpu:16
  * requests_memory:64Gi
  * limits_cpu:16
  * limits_memory:64Gi
  * resources_total: 16.0 CPU, 64.0 GiB RAM requested in 1 pods
    * sut: 1 x, 16.0 CPU, 64.0 GiB RAM
  * load_durability: relaxed
  * eval_parameters
    * code:1795949466
    * ddl_table_type:duplicate
* starrocks-2-1-1-1-1 uses docker image starrocks/allin1-ubuntu:4.1.8
  * RAM:2164173156352
  * CPU:INTEL(R) XEON(R) PLATINUM 8570
  * Cores:224
  * host:6.8.0-147-generic
  * node:cl-worker36
  * disk:651514
  * datadisk:1891
  * cpu_list:0-223
  * requests_cpu:16
  * requests_memory:64Gi
  * limits_cpu:16
  * limits_memory:64Gi
  * resources_total: 16.0 CPU, 64.0 GiB RAM requested in 1 pods
    * sut: 1 x, 16.0 CPU, 64.0 GiB RAM
  * load_durability: relaxed
  * eval_parameters
    * code:1795949466
    * ddl_table_type:primary
* starrocks-2-1-1-1-2 uses docker image starrocks/allin1-ubuntu:4.1.8
  * RAM:2164173156352
  * CPU:INTEL(R) XEON(R) PLATINUM 8570
  * Cores:224
  * host:6.8.0-147-generic
  * node:cl-worker36
  * disk:651514
  * datadisk:1891
  * cpu_list:0-223
  * requests_cpu:16
  * requests_memory:64Gi
  * limits_cpu:16
  * limits_memory:64Gi
  * resources_total: 16.0 CPU, 64.0 GiB RAM requested in 1 pods
    * sut: 1 x, 16.0 CPU, 64.0 GiB RAM
  * load_durability: relaxed
  * eval_parameters
    * code:1795949466
    * ddl_table_type:primary
* starrocks-2-1-1-1-3 uses docker image starrocks/allin1-ubuntu:4.1.8
  * RAM:2164173156352
  * CPU:INTEL(R) XEON(R) PLATINUM 8570
  * Cores:224
  * host:6.8.0-147-generic
  * node:cl-worker36
  * disk:651514
  * datadisk:1891
  * cpu_list:0-223
  * requests_cpu:16
  * requests_memory:64Gi
  * limits_cpu:16
  * limits_memory:64Gi
  * resources_total: 16.0 CPU, 64.0 GiB RAM requested in 1 pods
    * sut: 1 x, 16.0 CPU, 64.0 GiB RAM
  * load_durability: relaxed
  * eval_parameters
    * code:1795949466
    * ddl_table_type:primary

### Ingestion
* StarRocks-1: 50 of 50 units ok
* StarRocks-2: 50 of 50 units ok

### SUT Container Restarts
* bexhoma-sut-starrocks-1-1795949466-5d455b75b8-hbsnn: 0
* bexhoma-sut-starrocks-2-1795949466-8484db94cd-x4b4s: 0

### Workflow

#### Actual

* DBMS StarRocks-1 - Experiment 1 Client 1: tpch (3 pods), tpch_refresh (1 pods)
* DBMS StarRocks-2 - Experiment 1 Client 1: tpch (3 pods), tpch_refresh (1 pods)

#### Planned

* DBMS StarRocks-1 - Experiment 1 Client 1: tpch (3 pods), tpch_refresh (1 pods)
* DBMS StarRocks-2 - Experiment 1 Client 1: tpch (3 pods), tpch_refresh (1 pods)

### Loading

#### Per Run

| DBMS          |   experiment_run |   SF |   time_load |   time_preload |   time_generate |   time_ingest |   time_postload |   loading_pods |   threads | tenant_id   | type_tenants   |   num_tenants | vol_tenants   |   Throughput [SF/h] | loading_inherited   |
|:--------------|-----------------:|-----:|------------:|---------------:|----------------:|--------------:|----------------:|---------------:|----------:|:------------|:---------------|--------------:|:--------------|--------------------:|:--------------------|
| StarRocks-1-1 |                1 |    1 |       40.00 |           4.00 |           19.00 |          5.00 |            5.00 |              8 |         0 |             | None           |             0 | False         |               90.00 | False               |
| StarRocks-2-1 |                1 |    1 |       51.00 |           5.00 |           25.00 |          4.00 |            4.00 |              8 |         0 |             | None           |             0 | False         |               70.59 | False               |

### Benchmarking

#### Per Connection

| connection          | phase           | job               |   experiment_run |   client |   benchmark_run |   child |   SF |   num_of_queries |   num_of_executions |   time [s] |   Geo Times [s] |   Power@Size [~Q/h] |   Throughput@Size |   tenant_id |
|:--------------------|:----------------|:------------------|-----------------:|---------:|----------------:|--------:|-----:|-----------------:|--------------------:|-----------:|----------------:|--------------------:|------------------:|------------:|
| starrocks-1-1-1-1-1 | starrocks-1-1-1 | starrocks-1-1-1-1 |                1 |        1 |               1 |       1 | 1.00 |               22 |                  22 |          7 |            0.08 |            46395.15 |          11314.29 |          -1 |
| starrocks-1-1-1-1-2 | starrocks-1-1-1 | starrocks-1-1-1-1 |                1 |        1 |               1 |       2 | 1.00 |               22 |                  22 |          7 |            0.07 |            48392.27 |          11314.29 |          -1 |
| starrocks-1-1-1-1-3 | starrocks-1-1-1 | starrocks-1-1-1-1 |                1 |        1 |               1 |       3 | 1.00 |               22 |                  22 |          7 |            0.06 |            56176.92 |          11314.29 |          -1 |
| starrocks-2-1-1-1-1 | starrocks-2-1-1 | starrocks-2-1-1-1 |                1 |        1 |               1 |       1 | 1.00 |               22 |                  22 |          5 |            0.07 |            50298.83 |          15840.00 |          -1 |
| starrocks-2-1-1-1-2 | starrocks-2-1-1 | starrocks-2-1-1-1 |                1 |        1 |               1 |       2 | 1.00 |               22 |                  22 |          6 |            0.07 |            52550.21 |          13200.00 |          -1 |
| starrocks-2-1-1-1-3 | starrocks-2-1-1 | starrocks-2-1-1-1 |                1 |        1 |               1 |       3 | 1.00 |               22 |                  22 |          6 |            0.08 |            43708.64 |          13200.00 |          -1 |

#### Per Phase

| DBMS            | phase           |   experiment_run |   client |   benchmark_run |   pod_count |   SF |   num_of_queries |   num_of_executions |   time [s] |   Geo Times [s] |   Power@Size [~Q/h] |   Throughput@Size |   tenant_id |
|:----------------|:----------------|-----------------:|---------:|----------------:|------------:|-----:|-----------------:|--------------------:|-----------:|----------------:|--------------------:|------------------:|------------:|
| starrocks-1-1-1 | starrocks-1-1-1 |                1 |        1 |               1 |           3 | 1.00 |               66 |                  66 |          7 |            0.07 |            50149.76 |          33942.86 |          -1 |
| starrocks-2-1-1 | starrocks-2-1-1 |                1 |        1 |               1 |           3 | 1.00 |               66 |                  66 |          6 |            0.07 |            48704.22 |          39600.00 |          -1 |

#### Query Completion per Phase

| phase           |   pods | Pricing Summary Report (TPC-H Q1)   | Minimum Cost Supplier Query (TPC-H Q2)   | Shipping Priority (TPC-H Q3)   | Order Priority Checking Query (TPC-H Q4)   | Local Supplier Volume (TPC-H Q5)   | Forecasting Revenue Change (TPC-H Q6)   | Volume Shipping Query (TPC-H Q7)   | National Market Share (TPC-H Q8)   | Product Type Profit Measure (TPC-H Q9)   | Returned Item Reporting Query (TPC-H Q10)   | Important Stock Identification (TPC-H Q11)   | Shipping Modes and Order Priority (TPC-H Q12)   | Customer Distribution (TPC-H Q13)   | Promotion Effect Query (TPC-H Q14)   | Top Supplier Query (TPC-H Q15)   | Parts/Supplier Relationship (TPC-H Q16)   | Small-Quantity-Order Revenue (TPC-H Q17)   | Large Volume Customer (TPC-H Q18)   | Discounted Revenue (TPC-H Q19)   | Potential Part Promotion (TPC-H Q20)   | Suppliers Who Kept Orders Waiting Query (TPC-H Q21)   | Global Sales Opportunity Query (TPC-H Q22)   | complete   |
|:----------------|-------:|:------------------------------------|:-----------------------------------------|:-------------------------------|:-------------------------------------------|:-----------------------------------|:----------------------------------------|:-----------------------------------|:-----------------------------------|:-----------------------------------------|:--------------------------------------------|:---------------------------------------------|:------------------------------------------------|:------------------------------------|:-------------------------------------|:---------------------------------|:------------------------------------------|:-------------------------------------------|:------------------------------------|:---------------------------------|:---------------------------------------|:------------------------------------------------------|:---------------------------------------------|:-----------|
| starrocks-1-1-1 |      3 | 3/3                                 | 3/3                                      | 3/3                            | 3/3                                        | 3/3                                | 3/3                                     | 3/3                                | 3/3                                | 3/3                                      | 3/3                                         | 3/3                                          | 3/3                                             | 3/3                                 | 3/3                                  | 3/3                              | 3/3                                       | 3/3                                        | 3/3                                 | 3/3                              | 3/3                                    | 3/3                                                   | 3/3                                          | yes        |
| starrocks-2-1-1 |      3 | 3/3                                 | 3/3                                      | 3/3                            | 3/3                                        | 3/3                                | 3/3                                     | 3/3                                | 3/3                                | 3/3                                      | 3/3                                         | 3/3                                          | 3/3                                             | 3/3                                 | 3/3                                  | 3/3                              | 3/3                                       | 3/3                                        | 3/3                                 | 3/3                              | 3/3                                    | 3/3                                                   | 3/3                                          | yes        |

Pods that completed each query, out of the pods the phase ran (`completed/pods`). Counted per phase, so a failure in one phase does not change another phase's row. `complete` = every pod completed every active query.

### tpch_refresh

| connection          | phase           | job               |   experiment_run |   client |   benchmark_run |   pod_count | benchmark_begin     | benchmark_end       |   benchmark_duration |
|:--------------------|:----------------|:------------------|-----------------:|---------:|----------------:|------------:|:--------------------|:--------------------|---------------------:|
| starrocks-1-1-1-2-1 | starrocks-1-1-1 | starrocks-1-1-1-2 |                1 |        1 |               2 |           1 | 2026-11-29 11:56:50 | 2026-11-29 11:56:51 |                    1 |
| starrocks-2-1-1-2-1 | starrocks-2-1-1 | starrocks-2-1-1-2 |                1 |        1 |               2 |           1 | 2026-11-29 11:57:39 | 2026-11-29 11:57:42 |                    3 |

### Latency of Timer Execution [ms]
| Queries                                             |   starrocks-1-1-1-1-1 |   starrocks-1-1-1-1-2 |   starrocks-1-1-1-1-3 |   starrocks-2-1-1-1-1 |   starrocks-2-1-1-1-2 |   starrocks-2-1-1-1-3 |
|:----------------------------------------------------|----------------------:|----------------------:|----------------------:|----------------------:|----------------------:|----------------------:|
| Pricing Summary Report (TPC-H Q1)                   |                245.80 |                223.59 |                121.57 |                110.57 |                130.51 |                145.60 |
| Minimum Cost Supplier Query (TPC-H Q2)              |                168.99 |                168.72 |                 84.14 |                 79.86 |                 78.75 |                138.93 |
| Shipping Priority (TPC-H Q3)                        |                 71.57 |                 72.65 |                 50.10 |                 57.58 |                 53.76 |                 77.66 |
| Order Priority Checking Query (TPC-H Q4)            |                 52.79 |                 50.63 |                 36.35 |                 39.88 |                 48.67 |                 51.57 |
| Local Supplier Volume (TPC-H Q5)                    |                 67.07 |                 71.56 |                 81.82 |                 89.55 |                 83.41 |                 94.40 |
| Forecasting Revenue Change (TPC-H Q6)               |                 38.13 |                 73.62 |                 43.84 |                 30.24 |                 24.60 |                 34.70 |
| Volume Shipping Query (TPC-H Q7)                    |                122.98 |                131.86 |                 87.44 |                 60.25 |                 61.42 |                 84.65 |
| National Market Share (TPC-H Q8)                    |                138.09 |                129.16 |                 93.72 |                 67.75 |                 59.66 |                 84.83 |
| Product Type Profit Measure (TPC-H Q9)              |                 98.73 |                 88.94 |                 82.76 |                 81.31 |                189.43 |                118.74 |
| Returned Item Reporting Query (TPC-H Q10)           |                 92.61 |                 87.39 |                 79.40 |                114.62 |                100.34 |                 78.83 |
| Important Stock Identification (TPC-H Q11)          |                 72.23 |                 83.35 |                 69.17 |                100.53 |                 86.77 |                 67.59 |
| Shipping Modes and Order Priority (TPC-H Q12)       |                 54.22 |                 55.40 |                 54.47 |                 62.30 |                 71.67 |                 52.87 |
| Customer Distribution (TPC-H Q13)                   |                 60.04 |                 42.64 |                 45.15 |                 99.75 |                 70.05 |                127.99 |
| Promotion Effect Query (TPC-H Q14)                  |                 54.24 |                 44.74 |                 54.27 |                 63.66 |                 48.46 |                 75.28 |
| Top Supplier Query (TPC-H Q15)                      |                 72.87 |                 48.51 |                 59.34 |                 60.79 |                 67.03 |                 88.63 |
| Parts/Supplier Relationship (TPC-H Q16)             |                207.59 |                189.61 |                 71.38 |                285.35 |                226.89 |                250.80 |
| Small-Quantity-Order Revenue (TPC-H Q17)            |                 36.38 |                 33.09 |                 40.90 |                 44.21 |                 36.69 |                 53.36 |
| Large Volume Customer (TPC-H Q18)                   |                 64.66 |                 59.70 |                 65.13 |                102.25 |                 69.54 |                127.44 |
| Discounted Revenue (TPC-H Q19)                      |                 42.76 |                 41.97 |                 41.21 |                 42.03 |                 40.88 |                 59.67 |
| Potential Part Promotion (TPC-H Q20)                |                 57.59 |                 54.46 |                 62.37 |                 70.68 |                 55.11 |                 64.07 |
| Suppliers Who Kept Orders Waiting Query (TPC-H Q21) |                101.47 |                 82.02 |                102.48 |                 73.18 |                 72.81 |                 79.44 |
| Global Sales Opportunity Query (TPC-H Q22)          |                 53.33 |                 51.34 |                 56.73 |                 45.00 |                 47.10 |                 49.68 |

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
* TEST passed: All active queries counted in the totals
* TEST skipped: EXPLAIN captured for every active query (-se/--store-explain not used)
* TEST passed: Workflow as planned
* TEST passed: Results of all benchmarker pods
* TEST passed: Benchmarker pods without errors

Test successful!
