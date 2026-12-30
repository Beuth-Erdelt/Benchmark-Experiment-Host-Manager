## Show Summary

### Workload
TPC-H Queries SF=10
* Type: tpch
* Duration: 975s 
* Code: 1798660393
* This includes the reading queries of TPC-H.
* This experiment compares run time and resource consumption of TPC-H queries in different DBMS.
  * TPC-H (SF=10) data is loaded and benchmark is executed.
  * Query ordering is Q1 - Q22.
  * All instances use the same query parameters.
  * Timeout per query is 1800.
  * Data transfer volume per query is also measured.
  * DDL parameters: replication_num=1,3.
  * Load durability is relaxed (-xld; restored after the load).
  * Experiment uses bexhoma version 0.15.0.
  * Experiment is limited to DBMS ['DorisCluster'].
  * Import is handled by 8 processes (pods).
  * Loading is fixed to cl-worker38.
  * Benchmarking is fixed to cl-worker38.
  * SUT is fixed to cl-worker36.
  * Workers are fixed to cl-worker36, cl-worker37, cl-worker29.
  * Loading is tested with [1] threads, split into [8] pods.
  * Benchmarking is tested with [1] threads, split into [1] pods.
  * Benchmarking is run as [1] times the number of benchmarking pods.
  * Experiment is run once.
  * Maximum DBMS per experiment is 1.
  * Experiment is stopped and removed from the cluster at the first failed test (-ff).
  * Loading is not checked for idleness: that needs monitoring (-m or -mc).
  * Distributed DBMS uses 3 worker nodes, 0 replicas and 0 shards per node.
  * SUT requests 16 CPU and 64Gi RAM. CPU limit is 16. RAM limit is 64Gi.

### Connections
* doriscluster-1-1-1-1-1 uses docker image apache/doris:fe-4.1.5
  * RAM:2164173156352
  * CPU:INTEL(R) XEON(R) PLATINUM 8570
  * Cores:224
  * host:6.8.0-147-generic
  * node:cl-worker36
  * disk:765956
  * cpu_list:0-223
  * requests_cpu:16
  * requests_memory:64Gi
  * limits_cpu:16
  * limits_memory:64Gi
  * fe 0
    * RAM:2164173156352
    * CPU:INTEL(R) XEON(R) PLATINUM 8570
    * Cores:224
    * host:6.8.0-147-generic
    * node:cl-worker36
    * disk:765957
    * datadisk:1
    * cpu_list:0-223
  * worker 0
    * RAM:2164173156352
    * CPU:INTEL(R) XEON(R) PLATINUM 8570
    * Cores:224
    * host:6.8.0-147-generic
    * node:cl-worker36
    * disk:765957
    * datadisk:2291
    * cpu_list:0-223
  * worker 1
    * RAM:1081853997056
    * CPU:Intel(R) Xeon(R) Gold 6438Y+
    * Cores:128
    * host:6.8.0-137-generic
    * node:cl-worker37
    * disk:486067
    * datadisk:1906
    * cpu_list:0-127
  * worker 2
    * RAM:1081742733312
    * CPU:AMD EPYC 7502 32-Core Processor
    * Cores:128
    * host:6.8.0-146-generic
    * node:cl-worker29
    * disk:675656
    * datadisk:2084
    * cpu_list:0-127
  * resources_total: 49.25 CPU, 202.5 GiB RAM requested in 5 pods
    * fe: 1 x, 1.0 CPU, 10.0 GiB RAM
    * worker: 3 x, 48.0 CPU, 192.0 GiB RAM
    * sut: 1 x, 0.25 CPU, 0.5 GiB RAM
  * load_durability: relaxed
  * eval_parameters
    * code:1798660393
    * BEXHOMA_WORKERS:3
    * ddl_replication_num:1
* doriscluster-2-1-1-1-1 uses docker image apache/doris:fe-4.1.5
  * RAM:2164173156352
  * CPU:INTEL(R) XEON(R) PLATINUM 8570
  * Cores:224
  * host:6.8.0-147-generic
  * node:cl-worker36
  * disk:770368
  * cpu_list:0-223
  * requests_cpu:16
  * requests_memory:64Gi
  * limits_cpu:16
  * limits_memory:64Gi
  * fe 0
    * RAM:2164173156352
    * CPU:INTEL(R) XEON(R) PLATINUM 8570
    * Cores:224
    * host:6.8.0-147-generic
    * node:cl-worker36
    * disk:770368
    * datadisk:1
    * cpu_list:0-223
  * worker 0
    * RAM:2164173156352
    * CPU:INTEL(R) XEON(R) PLATINUM 8570
    * Cores:224
    * host:6.8.0-147-generic
    * node:cl-worker36
    * disk:770368
    * datadisk:6700
    * cpu_list:0-223
  * worker 1
    * RAM:1081853997056
    * CPU:Intel(R) Xeon(R) Gold 6438Y+
    * Cores:128
    * host:6.8.0-137-generic
    * node:cl-worker37
    * disk:491198
    * datadisk:7034
    * cpu_list:0-127
  * worker 2
    * RAM:1081742733312
    * CPU:AMD EPYC 7502 32-Core Processor
    * Cores:128
    * host:6.8.0-146-generic
    * node:cl-worker29
    * disk:680634
    * datadisk:7061
    * cpu_list:0-127
  * resources_total: 49.25 CPU, 202.5 GiB RAM requested in 5 pods
    * fe: 1 x, 1.0 CPU, 10.0 GiB RAM
    * worker: 3 x, 48.0 CPU, 192.0 GiB RAM
    * sut: 1 x, 0.25 CPU, 0.5 GiB RAM
  * load_durability: relaxed
  * eval_parameters
    * code:1798660393
    * BEXHOMA_WORKERS:3
    * ddl_replication_num:3

### Ingestion
* DorisCluster-1: 50 of 50 units ok
* DorisCluster-2: 50 of 50 units ok

### SUT Container Restarts
* bexhoma-sut-doriscluster-1-1798660393-59749c97b8-6j6xv: 0
* bx-fe-doc-1-1798660393-0: 0
* bx-w-doc-1-1798660393-0: 0
* bx-w-doc-1-1798660393-1: 0
* bx-w-doc-1-1798660393-2: 0
* bexhoma-sut-doriscluster-2-1798660393-5b994c9bdf-vh8zs: 0
* bx-fe-doc-2-1798660393-0: 0
* bx-w-doc-2-1798660393-0: 0
* bx-w-doc-2-1798660393-1: 0
* bx-w-doc-2-1798660393-2: 0

### Workflow

#### Actual

* DBMS DorisCluster-1 - Experiment 1 Client 1: tpch (1 pods)
* DBMS DorisCluster-2 - Experiment 1 Client 1: tpch (1 pods)

#### Planned

* DBMS DorisCluster-1 - Experiment 1 Client 1: tpch (1 pods)
* DBMS DorisCluster-2 - Experiment 1 Client 1: tpch (1 pods)

### Loading

#### Per Run

| DBMS             |   experiment_run |   SF |   time_load |   time_preload |   time_generate |   time_ingest |   time_postload |   loading_pods |   threads | tenant_id   | type_tenants   |   num_tenants | vol_tenants   |   Throughput [SF/h] | loading_inherited   |
|:-----------------|-----------------:|-----:|------------:|---------------:|----------------:|--------------:|----------------:|---------------:|----------:|:------------|:---------------|--------------:|:--------------|--------------------:|:--------------------|
| DorisCluster-1-1 |                1 |   10 |       70.00 |           5.00 |           19.00 |         37.00 |            9.00 |              8 |         0 |             | None           |             0 | False         |              514.29 | False               |
| DorisCluster-2-1 |                1 |   10 |       76.00 |           5.00 |           20.00 |         46.00 |            5.00 |              8 |         0 |             | None           |             0 | False         |              473.68 | False               |

### Benchmarking

#### Phase Factors

| phase              | configuration   |
|:-------------------|:----------------|
| doriscluster-1-1-1 | DorisCluster-1  |
| doriscluster-2-1-1 | DorisCluster-2  |

One row per phase, with only the setup that differs between phases; everything else is the same for all phases. Columns are named as in the connection parameters: `pods` is the number of benchmarker pods of the phase, `host_requests_*`/`host_limits_*` are the SUT's resources, `arg_*` its DBMS arguments.

#### Per Connection

| connection             | phase              | job                  |   experiment_run |   client |   benchmark_run |   child |    SF |   num_of_queries |   num_of_executions |   time [s] |   Geo Times [s] |   Power@Size [~Q/h] |   Throughput@Size |   tenant_id |
|:-----------------------|:-------------------|:---------------------|-----------------:|---------:|----------------:|--------:|------:|-----------------:|--------------------:|-----------:|----------------:|--------------------:|------------------:|------------:|
| doriscluster-1-1-1-1-1 | doriscluster-1-1-1 | doriscluster-1-1-1-1 |                1 |        1 |               1 |       1 | 10.00 |               22 |                  22 |         19 |            0.58 |            65903.94 |          41684.21 |          -1 |
| doriscluster-2-1-1-1-1 | doriscluster-2-1-1 | doriscluster-2-1-1-1 |                1 |        1 |               1 |       1 | 10.00 |               22 |                  22 |         20 |            0.64 |            59201.82 |          39600.00 |          -1 |

#### Per Phase

| DBMS               | phase              |   experiment_run |   client |   benchmark_run |   pod_count |    SF |   num_of_queries |   num_of_executions |   time [s] |   Geo Times [s] |   Power@Size [~Q/h] |   Throughput@Size |   tenant_id |
|:-------------------|:-------------------|-----------------:|---------:|----------------:|------------:|------:|-----------------:|--------------------:|-----------:|----------------:|--------------------:|------------------:|------------:|
| doriscluster-1-1-1 | doriscluster-1-1-1 |                1 |        1 |               1 |           1 | 10.00 |               22 |                  22 |         19 |            0.58 |            65903.94 |          41684.21 |          -1 |
| doriscluster-2-1-1 | doriscluster-2-1-1 |                1 |        1 |               1 |           1 | 10.00 |               22 |                  22 |         20 |            0.64 |            59201.82 |          39600.00 |          -1 |

#### Query Completion per Phase

| phase              |   pods | Pricing Summary Report (TPC-H Q1)   | Minimum Cost Supplier Query (TPC-H Q2)   | Shipping Priority (TPC-H Q3)   | Order Priority Checking Query (TPC-H Q4)   | Local Supplier Volume (TPC-H Q5)   | Forecasting Revenue Change (TPC-H Q6)   | Volume Shipping Query (TPC-H Q7)   | National Market Share (TPC-H Q8)   | Product Type Profit Measure (TPC-H Q9)   | Returned Item Reporting Query (TPC-H Q10)   | Important Stock Identification (TPC-H Q11)   | Shipping Modes and Order Priority (TPC-H Q12)   | Customer Distribution (TPC-H Q13)   | Promotion Effect Query (TPC-H Q14)   | Top Supplier Query (TPC-H Q15)   | Parts/Supplier Relationship (TPC-H Q16)   | Small-Quantity-Order Revenue (TPC-H Q17)   | Large Volume Customer (TPC-H Q18)   | Discounted Revenue (TPC-H Q19)   | Potential Part Promotion (TPC-H Q20)   | Suppliers Who Kept Orders Waiting Query (TPC-H Q21)   | Global Sales Opportunity Query (TPC-H Q22)   | complete   |
|:-------------------|-------:|:------------------------------------|:-----------------------------------------|:-------------------------------|:-------------------------------------------|:-----------------------------------|:----------------------------------------|:-----------------------------------|:-----------------------------------|:-----------------------------------------|:--------------------------------------------|:---------------------------------------------|:------------------------------------------------|:------------------------------------|:-------------------------------------|:---------------------------------|:------------------------------------------|:-------------------------------------------|:------------------------------------|:---------------------------------|:---------------------------------------|:------------------------------------------------------|:---------------------------------------------|:-----------|
| doriscluster-1-1-1 |      1 | 1/1                                 | 1/1                                      | 1/1                            | 1/1                                        | 1/1                                | 1/1                                     | 1/1                                | 1/1                                | 1/1                                      | 1/1                                         | 1/1                                          | 1/1                                             | 1/1                                 | 1/1                                  | 1/1                              | 1/1                                       | 1/1                                        | 1/1                                 | 1/1                              | 1/1                                    | 1/1                                                   | 1/1                                          | yes        |
| doriscluster-2-1-1 |      1 | 1/1                                 | 1/1                                      | 1/1                            | 1/1                                        | 1/1                                | 1/1                                     | 1/1                                | 1/1                                | 1/1                                      | 1/1                                         | 1/1                                          | 1/1                                             | 1/1                                 | 1/1                                  | 1/1                              | 1/1                                       | 1/1                                        | 1/1                                 | 1/1                              | 1/1                                    | 1/1                                                   | 1/1                                          | yes        |

Pods that completed each query, out of the pods the phase ran (`completed/pods`). Counted per phase, so a failure in one phase does not change another phase's row. `complete` = every pod completed every active query.

### Latency of Timer Execution [ms]
| Queries                                             |   doriscluster-1-1-1-1-1 |   doriscluster-2-1-1-1-1 |
|:----------------------------------------------------|-------------------------:|-------------------------:|
| Pricing Summary Report (TPC-H Q1)                   |                  1349.75 |                  1421.43 |
| Minimum Cost Supplier Query (TPC-H Q2)              |                   616.17 |                   598.09 |
| Shipping Priority (TPC-H Q3)                        |                   362.39 |                   411.73 |
| Order Priority Checking Query (TPC-H Q4)            |                   587.51 |                   678.60 |
| Local Supplier Volume (TPC-H Q5)                    |                   765.99 |                   817.35 |
| Forecasting Revenue Change (TPC-H Q6)               |                   111.12 |                   205.35 |
| Volume Shipping Query (TPC-H Q7)                    |                   928.15 |                  1028.19 |
| National Market Share (TPC-H Q8)                    |                  1144.89 |                  1347.14 |
| Product Type Profit Measure (TPC-H Q9)              |                   927.27 |                   838.58 |
| Returned Item Reporting Query (TPC-H Q10)           |                   409.79 |                   471.26 |
| Important Stock Identification (TPC-H Q11)          |                   341.75 |                   323.81 |
| Shipping Modes and Order Priority (TPC-H Q12)       |                   528.11 |                   612.98 |
| Customer Distribution (TPC-H Q13)                   |                   889.31 |                   949.82 |
| Promotion Effect Query (TPC-H Q14)                  |                   590.76 |                   579.41 |
| Top Supplier Query (TPC-H Q15)                      |                   498.59 |                   508.57 |
| Parts/Supplier Relationship (TPC-H Q16)             |                   540.26 |                   557.15 |
| Small-Quantity-Order Revenue (TPC-H Q17)            |                   331.31 |                   380.32 |
| Large Volume Customer (TPC-H Q18)                   |                   915.42 |                  1040.07 |
| Discounted Revenue (TPC-H Q19)                      |                   194.99 |                   245.56 |
| Potential Part Promotion (TPC-H Q20)                |                   550.59 |                   664.22 |
| Suppliers Who Kept Orders Waiting Query (TPC-H Q21) |                   994.21 |                   915.64 |
| Global Sales Opportunity Query (TPC-H Q22)          |                   331.80 |                   442.85 |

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
