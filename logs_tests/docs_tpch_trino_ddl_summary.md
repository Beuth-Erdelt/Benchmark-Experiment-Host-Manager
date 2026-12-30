## Show Summary

### Workload
TPC-H Queries SF=10
* Type: tpch
* Duration: 2055s 
* Code: 1798620585
* This includes the reading queries of TPC-H.
* This experiment compares run time and resource consumption of TPC-H queries in different DBMS.
  * TPC-H (SF=10) data is loaded and benchmark is executed.
  * Query ordering is Q1 - Q22.
  * All instances use the same query parameters.
  * Timeout per query is 1800.
  * DDL parameters: partition_orders=none,year, partition_lineitem=none,year.
  * Load durability is relaxed (-xld; restored after the load).
  * Experiment uses bexhoma version 0.15.0.
  * Experiment is limited to DBMS ['Trino'].
  * Import is handled by 1 processes (pods).
  * Loading is fixed to cl-worker38.
  * Benchmarking is fixed to cl-worker38.
  * SUT is fixed to cl-worker36.
  * Loading is tested with [1] threads, split into [1] pods.
  * Benchmarking is tested with [1] threads, split into [1] pods.
  * Benchmarking is run as [1] times the number of benchmarking pods.
  * Experiment is run once.
  * Maximum DBMS per experiment is 1.
  * Experiment is stopped and removed from the cluster at the first failed test (-ff).
  * Loading is not checked for idleness: that needs monitoring (-m or -mc).
  * SUT requests 16 CPU and 64Gi RAM. CPU limit is 16. RAM limit is 64Gi.
  * Object store is ceph.

### Connections
* trino-1-1-1-1-1 uses docker image trinodb/trino:484
  * RAM:2164173156352
  * CPU:INTEL(R) XEON(R) PLATINUM 8570
  * Cores:224
  * host:6.8.0-147-generic
  * node:cl-worker36
  * disk:750542
  * datadisk:879
  * cpu_list:0-223
  * requests_cpu:16
  * requests_memory:64Gi
  * limits_cpu:16
  * limits_memory:64Gi
  * resources_total: 16.0 CPU, 64.0 GiB RAM requested in 1 pods
    * sut: 1 x, 16.0 CPU, 64.0 GiB RAM
  * load_durability: relaxed
  * eval_parameters
    * code:1798620585
    * ddl_partition_orders:none
    * ddl_partition_lineitem:none
* trino-2-1-1-1-1 uses docker image trinodb/trino:484
  * RAM:2164173156352
  * CPU:INTEL(R) XEON(R) PLATINUM 8570
  * Cores:224
  * host:6.8.0-147-generic
  * node:cl-worker36
  * disk:750538
  * datadisk:879
  * cpu_list:0-223
  * requests_cpu:16
  * requests_memory:64Gi
  * limits_cpu:16
  * limits_memory:64Gi
  * resources_total: 16.0 CPU, 64.0 GiB RAM requested in 1 pods
    * sut: 1 x, 16.0 CPU, 64.0 GiB RAM
  * load_durability: relaxed
  * eval_parameters
    * code:1798620585
    * ddl_partition_orders:none
    * ddl_partition_lineitem:year
* trino-3-1-1-1-1 uses docker image trinodb/trino:484
  * RAM:2164173156352
  * CPU:INTEL(R) XEON(R) PLATINUM 8570
  * Cores:224
  * host:6.8.0-147-generic
  * node:cl-worker36
  * disk:750855
  * datadisk:879
  * cpu_list:0-223
  * requests_cpu:16
  * requests_memory:64Gi
  * limits_cpu:16
  * limits_memory:64Gi
  * resources_total: 16.0 CPU, 64.0 GiB RAM requested in 1 pods
    * sut: 1 x, 16.0 CPU, 64.0 GiB RAM
  * load_durability: relaxed
  * eval_parameters
    * code:1798620585
    * ddl_partition_orders:year
    * ddl_partition_lineitem:none
* trino-4-1-1-1-1 uses docker image trinodb/trino:484
  * RAM:2164173156352
  * CPU:INTEL(R) XEON(R) PLATINUM 8570
  * Cores:224
  * host:6.8.0-147-generic
  * node:cl-worker36
  * disk:751296
  * datadisk:879
  * cpu_list:0-223
  * requests_cpu:16
  * requests_memory:64Gi
  * limits_cpu:16
  * limits_memory:64Gi
  * resources_total: 16.0 CPU, 64.0 GiB RAM requested in 1 pods
    * sut: 1 x, 16.0 CPU, 64.0 GiB RAM
  * load_durability: relaxed
  * eval_parameters
    * code:1798620585
    * ddl_partition_orders:year
    * ddl_partition_lineitem:year

### Object Storage
* Trino-1-1
  * store: ceph
  * source: claim
  * endpoint: rook-ceph-rgw-object-store.rook-ceph.svc:80
  * region: us-east-1
  * path_style: True
  * bucket: bexhoma-91700d71-fe10-4459-a47c-0e30d7809284
  * prefix: data
  * pair: 3e01c4ed9f8245a3
  * reused: False
  * after loading: 99 objects, 2262046209 bytes
* Trino-2-1
  * store: ceph
  * source: claim
  * endpoint: rook-ceph-rgw-object-store.rook-ceph.svc:80
  * region: us-east-1
  * path_style: True
  * bucket: bexhoma-08555393-c60d-4060-a0ae-6565bd91c61f
  * prefix: data
  * pair: c72b397f3268401e
  * reused: False
  * after loading: 95 objects, 2195831470 bytes
* Trino-3-1
  * store: ceph
  * source: claim
  * endpoint: rook-ceph-rgw-object-store.rook-ceph.svc:80
  * region: us-east-1
  * path_style: True
  * bucket: bexhoma-5645bbd9-877a-4c2a-979a-bf750da7ce1c
  * prefix: data
  * pair: b20898411b6c4575
  * reused: False
  * after loading: 100 objects, 2259390612 bytes
* Trino-4-1
  * store: ceph
  * source: claim
  * endpoint: rook-ceph-rgw-object-store.rook-ceph.svc:80
  * region: us-east-1
  * path_style: True
  * bucket: bexhoma-08579085-b6d0-4540-b397-4126d636731c
  * prefix: data
  * pair: 601861df2f7a470a
  * reused: False
  * after loading: 94 objects, 2191545451 bytes

### Ingestion
* Trino-1: 8 of 8 units ok
* Trino-2: 8 of 8 units ok
* Trino-3: 8 of 8 units ok
* Trino-4: 8 of 8 units ok

### SUT Container Restarts
* bexhoma-sut-trino-1-1798620585-76b7fb6cb7-wj4r2: 0
* bexhoma-sut-trino-2-1798620585-569ff5d8c9-sslwt: 0
* bexhoma-sut-trino-3-1798620585-77ccfb4c55-bz95k: 0
* bexhoma-sut-trino-4-1798620585-8d5cc95c7-6htgs: 0

### Workflow

#### Actual

* DBMS Trino-1 - Experiment 1 Client 1: tpch (1 pods)
* DBMS Trino-2 - Experiment 1 Client 1: tpch (1 pods)
* DBMS Trino-3 - Experiment 1 Client 1: tpch (1 pods)
* DBMS Trino-4 - Experiment 1 Client 1: tpch (1 pods)

#### Planned

* DBMS Trino-1 - Experiment 1 Client 1: tpch (1 pods)
* DBMS Trino-2 - Experiment 1 Client 1: tpch (1 pods)
* DBMS Trino-3 - Experiment 1 Client 1: tpch (1 pods)
* DBMS Trino-4 - Experiment 1 Client 1: tpch (1 pods)

### Loading

#### Per Run

| DBMS      |   experiment_run |   SF |   time_load |   time_preload |   time_generate |   time_ingest |   time_postload |   loading_pods |   threads | tenant_id   | type_tenants   |   num_tenants | vol_tenants   |   Throughput [SF/h] | loading_inherited   |
|:----------|-----------------:|-----:|------------:|---------------:|----------------:|--------------:|----------------:|---------------:|----------:|:------------|:---------------|--------------:|:--------------|--------------------:|:--------------------|
| Trino-1-1 |                1 |   10 |       89.00 |          12.00 |            0.00 |         65.00 |           12.00 |              1 |         0 |             | None           |             0 | False         |              404.49 | False               |
| Trino-2-1 |                1 |   10 |       99.00 |          18.00 |            0.00 |         66.00 |           15.00 |              1 |         0 |             | None           |             0 | False         |              363.64 | False               |
| Trino-3-1 |                1 |   10 |       84.00 |          11.00 |            0.00 |         65.00 |            8.00 |              1 |         0 |             | None           |             0 | False         |              428.57 | False               |
| Trino-4-1 |                1 |   10 |       84.00 |          11.00 |            0.00 |         61.00 |           12.00 |              1 |         0 |             | None           |             0 | False         |              428.57 | False               |

### Benchmarking

#### Phase Factors

| phase       | configuration   |
|:------------|:----------------|
| trino-1-1-1 | Trino-1         |
| trino-2-1-1 | Trino-2         |
| trino-3-1-1 | Trino-3         |
| trino-4-1-1 | Trino-4         |

One row per phase, with only the setup that differs between phases; everything else is the same for all phases. Columns are named as in the connection parameters: `pods` is the number of benchmarker pods of the phase, `host_requests_*`/`host_limits_*` are the SUT's resources, `arg_*` its DBMS arguments.

#### Per Connection

| connection      | phase       | job           |   experiment_run |   client |   benchmark_run |   child |    SF |   num_of_queries |   num_of_executions |   time [s] |   Geo Times [s] |   Power@Size [~Q/h] |   Throughput@Size |   tenant_id |
|:----------------|:------------|:--------------|-----------------:|---------:|----------------:|--------:|------:|-----------------:|--------------------:|-----------:|----------------:|--------------------:|------------------:|------------:|
| trino-1-1-1-1-1 | trino-1-1-1 | trino-1-1-1-1 |                1 |        1 |               1 |       1 | 10.00 |               22 |                  22 |          6 |            0.16 |           228637.85 |         132000.00 |          -1 |
| trino-2-1-1-1-1 | trino-2-1-1 | trino-2-1-1-1 |                1 |        1 |               1 |       1 | 10.00 |               22 |                  22 |          7 |            0.13 |           278309.18 |         113142.86 |          -1 |
| trino-3-1-1-1-1 | trino-3-1-1 | trino-3-1-1-1 |                1 |        1 |               1 |       1 | 10.00 |               22 |                  22 |          5 |            0.14 |           262494.83 |         158400.00 |          -1 |
| trino-4-1-1-1-1 | trino-4-1-1 | trino-4-1-1-1 |                1 |        1 |               1 |       1 | 10.00 |               22 |                  22 |          7 |            0.14 |           260433.50 |         113142.86 |          -1 |

#### Per Phase

| DBMS        | phase       |   experiment_run |   client |   benchmark_run |   pod_count |    SF |   num_of_queries |   num_of_executions |   time [s] |   Geo Times [s] |   Power@Size [~Q/h] |   Throughput@Size |   tenant_id |
|:------------|:------------|-----------------:|---------:|----------------:|------------:|------:|-----------------:|--------------------:|-----------:|----------------:|--------------------:|------------------:|------------:|
| trino-1-1-1 | trino-1-1-1 |                1 |        1 |               1 |           1 | 10.00 |               22 |                  22 |          6 |            0.16 |           228637.85 |         132000.00 |          -1 |
| trino-2-1-1 | trino-2-1-1 |                1 |        1 |               1 |           1 | 10.00 |               22 |                  22 |          7 |            0.13 |           278309.18 |         113142.86 |          -1 |
| trino-3-1-1 | trino-3-1-1 |                1 |        1 |               1 |           1 | 10.00 |               22 |                  22 |          5 |            0.14 |           262494.83 |         158400.00 |          -1 |
| trino-4-1-1 | trino-4-1-1 |                1 |        1 |               1 |           1 | 10.00 |               22 |                  22 |          7 |            0.14 |           260433.50 |         113142.86 |          -1 |

#### Query Completion per Phase

| phase       |   pods | Pricing Summary Report (TPC-H Q1)   | Minimum Cost Supplier Query (TPC-H Q2)   | Shipping Priority (TPC-H Q3)   | Order Priority Checking Query (TPC-H Q4)   | Local Supplier Volume (TPC-H Q5)   | Forecasting Revenue Change (TPC-H Q6)   | Volume Shipping Query (TPC-H Q7)   | National Market Share (TPC-H Q8)   | Product Type Profit Measure (TPC-H Q9)   | Returned Item Reporting Query (TPC-H Q10)   | Important Stock Identification (TPC-H Q11)   | Shipping Modes and Order Priority (TPC-H Q12)   | Customer Distribution (TPC-H Q13)   | Promotion Effect Query (TPC-H Q14)   | Top Supplier Query (TPC-H Q15)   | Parts/Supplier Relationship (TPC-H Q16)   | Small-Quantity-Order Revenue (TPC-H Q17)   | Large Volume Customer (TPC-H Q18)   | Discounted Revenue (TPC-H Q19)   | Potential Part Promotion (TPC-H Q20)   | Suppliers Who Kept Orders Waiting Query (TPC-H Q21)   | Global Sales Opportunity Query (TPC-H Q22)   | complete   |
|:------------|-------:|:------------------------------------|:-----------------------------------------|:-------------------------------|:-------------------------------------------|:-----------------------------------|:----------------------------------------|:-----------------------------------|:-----------------------------------|:-----------------------------------------|:--------------------------------------------|:---------------------------------------------|:------------------------------------------------|:------------------------------------|:-------------------------------------|:---------------------------------|:------------------------------------------|:-------------------------------------------|:------------------------------------|:---------------------------------|:---------------------------------------|:------------------------------------------------------|:---------------------------------------------|:-----------|
| trino-1-1-1 |      1 | 1/1                                 | 1/1                                      | 1/1                            | 1/1                                        | 1/1                                | 1/1                                     | 1/1                                | 1/1                                | 1/1                                      | 1/1                                         | 1/1                                          | 1/1                                             | 1/1                                 | 1/1                                  | 1/1                              | 1/1                                       | 1/1                                        | 1/1                                 | 1/1                              | 1/1                                    | 1/1                                                   | 1/1                                          | yes        |
| trino-2-1-1 |      1 | 1/1                                 | 1/1                                      | 1/1                            | 1/1                                        | 1/1                                | 1/1                                     | 1/1                                | 1/1                                | 1/1                                      | 1/1                                         | 1/1                                          | 1/1                                             | 1/1                                 | 1/1                                  | 1/1                              | 1/1                                       | 1/1                                        | 1/1                                 | 1/1                              | 1/1                                    | 1/1                                                   | 1/1                                          | yes        |
| trino-3-1-1 |      1 | 1/1                                 | 1/1                                      | 1/1                            | 1/1                                        | 1/1                                | 1/1                                     | 1/1                                | 1/1                                | 1/1                                      | 1/1                                         | 1/1                                          | 1/1                                             | 1/1                                 | 1/1                                  | 1/1                              | 1/1                                       | 1/1                                        | 1/1                                 | 1/1                              | 1/1                                    | 1/1                                                   | 1/1                                          | yes        |
| trino-4-1-1 |      1 | 1/1                                 | 1/1                                      | 1/1                            | 1/1                                        | 1/1                                | 1/1                                     | 1/1                                | 1/1                                | 1/1                                      | 1/1                                         | 1/1                                          | 1/1                                             | 1/1                                 | 1/1                                  | 1/1                              | 1/1                                       | 1/1                                        | 1/1                                 | 1/1                              | 1/1                                    | 1/1                                                   | 1/1                                          | yes        |

Pods that completed each query, out of the pods the phase ran (`completed/pods`). Counted per phase, so a failure in one phase does not change another phase's row. `complete` = every pod completed every active query.

### Latency of Timer Execution [ms]
| Queries                                             |   trino-1-1-1-1-1 |   trino-2-1-1-1-1 |   trino-3-1-1-1-1 |   trino-4-1-1-1-1 |
|:----------------------------------------------------|------------------:|------------------:|------------------:|------------------:|
| Pricing Summary Report (TPC-H Q1)                   |            386.25 |            410.59 |            681.48 |            433.74 |
| Minimum Cost Supplier Query (TPC-H Q2)              |            331.32 |            246.97 |            352.34 |            272.09 |
| Shipping Priority (TPC-H Q3)                        |            154.74 |            106.79 |            123.73 |            112.81 |
| Order Priority Checking Query (TPC-H Q4)            |            143.35 |            225.04 |            108.23 |            100.39 |
| Local Supplier Volume (TPC-H Q5)                    |            238.85 |            220.39 |            178.49 |            164.57 |
| Forecasting Revenue Change (TPC-H Q6)               |            188.05 |            102.49 |             70.13 |             66.06 |
| Volume Shipping Query (TPC-H Q7)                    |            280.27 |            243.15 |            171.20 |            167.26 |
| National Market Share (TPC-H Q8)                    |            287.28 |            280.01 |            225.30 |            203.33 |
| Product Type Profit Measure (TPC-H Q9)              |            159.92 |            119.92 |            148.09 |            133.00 |
| Returned Item Reporting Query (TPC-H Q10)           |            149.00 |             93.75 |            114.11 |            116.32 |
| Important Stock Identification (TPC-H Q11)          |            147.09 |            118.19 |            118.50 |            131.27 |
| Shipping Modes and Order Priority (TPC-H Q12)       |            106.90 |             95.23 |            101.73 |             98.26 |
| Customer Distribution (TPC-H Q13)                   |             76.55 |             62.99 |             71.26 |             77.86 |
| Promotion Effect Query (TPC-H Q14)                  |             90.78 |             75.96 |             89.79 |             86.91 |
| Top Supplier Query (TPC-H Q15)                      |            131.96 |             82.57 |            103.34 |             93.45 |
| Parts/Supplier Relationship (TPC-H Q16)             |            154.70 |             99.41 |            117.99 |            108.50 |
| Small-Quantity-Order Revenue (TPC-H Q17)            |            107.33 |             76.69 |             92.70 |             92.61 |
| Large Volume Customer (TPC-H Q18)                   |            115.01 |             94.67 |            103.60 |            115.48 |
| Discounted Revenue (TPC-H Q19)                      |             97.84 |             72.43 |             85.68 |            159.01 |
| Potential Part Promotion (TPC-H Q20)                |            208.86 |            175.86 |            187.62 |            386.51 |
| Suppliers Who Kept Orders Waiting Query (TPC-H Q21) |            155.81 |            179.29 |            176.69 |            271.87 |
| Global Sales Opportunity Query (TPC-H Q22)          |            101.40 |             93.17 |            154.87 |            102.55 |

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
