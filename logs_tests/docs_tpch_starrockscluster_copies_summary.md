## Show Summary

### Workload
TPC-H Queries SF=10
* Type: tpch
* Duration: 696s 
* Code: 1795974918
* This includes the reading queries of TPC-H.
* This experiment compares run time and resource consumption of TPC-H queries in different DBMS.
  * TPC-H (SF=10) data is loaded and benchmark is executed.
  * Query ordering is Q1 - Q22.
  * All instances use the same query parameters.
  * Timeout per query is 1800.
  * Data transfer volume per query is also measured.
  * DDL parameters: replication_num=1,3.
  * Load durability is relaxed (-xld; restored after the load).
  * Experiment uses bexhoma version 0.13.1.
  * Experiment is limited to DBMS ['StarRocksCluster'].
  * Import is handled by 8 processes (pods).
  * Loading is fixed to cl-worker38.
  * Benchmarking is fixed to cl-worker38.
  * SUT is fixed to cl-worker36.
  * Workers are fixed to cl-worker36, cl-worker37, cl-worker29.
  * Loading is tested with [1] threads, split into [8] pods.
  * Benchmarking is tested with [1] threads, split into [1] pods.
  * Benchmarking is run as [1] times the number of benchmarking pods.
  * Experiment is run once.
  * Maximum DBMS across the whole cluster is 10.
  * Distributed DBMS uses 3 worker nodes, 0 replicas and 0 shards per node.
  * SUT requests 16 CPU and 64Gi RAM. CPU limit is 16. RAM limit is 64Gi.

### Connections
* starrockscluster-1-1-1-1-1 uses docker image starrocks/fe-ubuntu:4.1.8
  * RAM:2164173156352
  * CPU:INTEL(R) XEON(R) PLATINUM 8570
  * Cores:224
  * host:6.8.0-147-generic
  * node:cl-worker36
  * disk:925045
  * cpu_list:0-223
  * requests_cpu:16
  * requests_memory:64Gi
  * limits_cpu:16
  * limits_memory:64Gi
  * fe 0
    * RAM:1081742733312
    * CPU:AMD EPYC 7502 32-Core Processor
    * Cores:128
    * host:6.8.0-146-generic
    * node:cl-worker29
    * disk:788552
    * datadisk:1
    * cpu_list:0-127
  * worker 0
    * RAM:1081853997056
    * CPU:Intel(R) Xeon(R) Gold 6438Y+
    * Cores:128
    * host:6.8.0-137-generic
    * node:cl-worker37
    * disk:701717
    * datadisk:3104
    * cpu_list:0-127
  * worker 1
    * RAM:2164173156352
    * CPU:INTEL(R) XEON(R) PLATINUM 8570
    * Cores:224
    * host:6.8.0-147-generic
    * node:cl-worker36
    * disk:925045
    * datadisk:3258
    * cpu_list:0-223
  * worker 2
    * RAM:1081742733312
    * CPU:AMD EPYC 7502 32-Core Processor
    * Cores:128
    * host:6.8.0-146-generic
    * node:cl-worker29
    * disk:788552
    * datadisk:3067
    * cpu_list:0-127
  * resources_total: 49.25 CPU, 196.5 GiB RAM requested in 5 pods
    * fe: 1 x, 1.0 CPU, 4.0 GiB RAM
    * worker: 3 x, 48.0 CPU, 192.0 GiB RAM
    * sut: 1 x, 0.25 CPU, 0.5 GiB RAM
  * load_durability: relaxed
  * eval_parameters
    * code:1795974918
    * BEXHOMA_WORKERS:3
    * ddl_replication_num:1
* starrockscluster-2-1-1-1-1 uses docker image starrocks/fe-ubuntu:4.1.8
  * RAM:2164173156352
  * CPU:INTEL(R) XEON(R) PLATINUM 8570
  * Cores:224
  * host:6.8.0-147-generic
  * node:cl-worker36
  * disk:925045
  * cpu_list:0-223
  * requests_cpu:16
  * requests_memory:64Gi
  * limits_cpu:16
  * limits_memory:64Gi
  * fe 0
    * RAM:1081853997056
    * CPU:Intel(R) Xeon(R) Gold 6438Y+
    * Cores:128
    * host:6.8.0-137-generic
    * node:cl-worker37
    * disk:701717
    * datadisk:1
    * cpu_list:0-127
  * worker 0
    * RAM:2164173156352
    * CPU:INTEL(R) XEON(R) PLATINUM 8570
    * Cores:224
    * host:6.8.0-147-generic
    * node:cl-worker36
    * disk:925045
    * datadisk:7128
    * cpu_list:0-223
  * worker 1
    * RAM:1081742733312
    * CPU:AMD EPYC 7502 32-Core Processor
    * Cores:128
    * host:6.8.0-146-generic
    * node:cl-worker29
    * disk:788552
    * datadisk:7173
    * cpu_list:0-127
  * worker 2
    * RAM:1081853997056
    * CPU:Intel(R) Xeon(R) Gold 6438Y+
    * Cores:128
    * host:6.8.0-137-generic
    * node:cl-worker37
    * disk:701717
    * datadisk:7186
    * cpu_list:0-127
  * resources_total: 49.25 CPU, 196.5 GiB RAM requested in 5 pods
    * fe: 1 x, 1.0 CPU, 4.0 GiB RAM
    * worker: 3 x, 48.0 CPU, 192.0 GiB RAM
    * sut: 1 x, 0.25 CPU, 0.5 GiB RAM
  * load_durability: relaxed
  * eval_parameters
    * code:1795974918
    * BEXHOMA_WORKERS:3
    * ddl_replication_num:3

### Ingestion
* StarRocksCluster-1: 50 of 50 units ok
* StarRocksCluster-2: 50 of 50 units ok

### SUT Container Restarts
* bexhoma-sut-starrockscluster-1-1795974918-64f6c4ff45-tpn9f: 0
* bx-fe-src-1-1795974918-0: 0
* bx-w-src-1-1795974918-0: 0
* bx-w-src-1-1795974918-1: 0
* bx-w-src-1-1795974918-2: 0
* bexhoma-sut-starrockscluster-2-1795974918-595ff949b-5vwqg: 0
* bx-fe-src-2-1795974918-0: 0
* bx-w-src-2-1795974918-0: 0
* bx-w-src-2-1795974918-1: 0
* bx-w-src-2-1795974918-2: 0

### Workflow

#### Actual

* DBMS StarRocksCluster-1 - Experiment 1 Client 1: tpch (1 pods)
* DBMS StarRocksCluster-2 - Experiment 1 Client 1: tpch (1 pods)

#### Planned

* DBMS StarRocksCluster-1 - Experiment 1 Client 1: tpch (1 pods)
* DBMS StarRocksCluster-2 - Experiment 1 Client 1: tpch (1 pods)

### Loading

#### Per Run

| DBMS                 |   experiment_run |   SF |   time_load |   time_preload |   time_generate |   time_ingest |   time_postload |   loading_pods |   threads | tenant_id   | type_tenants   |   num_tenants | vol_tenants   |   Throughput [SF/h] | loading_inherited   |
|:---------------------|-----------------:|-----:|------------:|---------------:|----------------:|--------------:|----------------:|---------------:|----------:|:------------|:---------------|--------------:|:--------------|--------------------:|:--------------------|
| StarRocksCluster-1-1 |                1 |   10 |       86.00 |           6.00 |           21.00 |         41.00 |            8.00 |              8 |         0 |             | None           |             0 | False         |              418.60 | False               |
| StarRocksCluster-2-1 |                1 |   10 |       91.00 |           5.00 |           28.00 |         33.00 |           17.00 |              8 |         0 |             | None           |             0 | False         |              395.60 | False               |

### Benchmarking

#### Per Connection

| connection                 | phase                  | job                      |   experiment_run |   client |   benchmark_run |   child |    SF |   num_of_queries |   num_of_executions |   time [s] |   Geo Times [s] |   Power@Size [~Q/h] |   Throughput@Size |   tenant_id |
|:---------------------------|:-----------------------|:-------------------------|-----------------:|---------:|----------------:|--------:|------:|-----------------:|--------------------:|-----------:|----------------:|--------------------:|------------------:|------------:|
| starrockscluster-1-1-1-1-1 | starrockscluster-1-1-1 | starrockscluster-1-1-1-1 |                1 |        1 |               1 |       1 | 10.00 |               22 |                  22 |         14 |            0.30 |           130493.51 |          56571.43 |          -1 |
| starrockscluster-2-1-1-1-1 | starrockscluster-2-1-1 | starrockscluster-2-1-1-1 |                1 |        1 |               1 |       1 | 10.00 |               22 |                  22 |         15 |            0.36 |           108778.65 |          52800.00 |          -1 |

#### Per Phase

| DBMS                   | phase                  |   experiment_run |   client |   benchmark_run |   pod_count |    SF |   num_of_queries |   num_of_executions |   time [s] |   Geo Times [s] |   Power@Size [~Q/h] |   Throughput@Size |   tenant_id |
|:-----------------------|:-----------------------|-----------------:|---------:|----------------:|------------:|------:|-----------------:|--------------------:|-----------:|----------------:|--------------------:|------------------:|------------:|
| starrockscluster-1-1-1 | starrockscluster-1-1-1 |                1 |        1 |               1 |           1 | 10.00 |               22 |                  22 |         14 |            0.30 |           130493.51 |          56571.43 |          -1 |
| starrockscluster-2-1-1 | starrockscluster-2-1-1 |                1 |        1 |               1 |           1 | 10.00 |               22 |                  22 |         15 |            0.36 |           108778.65 |          52800.00 |          -1 |

#### Query Completion per Phase

| phase                  |   pods | Pricing Summary Report (TPC-H Q1)   | Minimum Cost Supplier Query (TPC-H Q2)   | Shipping Priority (TPC-H Q3)   | Order Priority Checking Query (TPC-H Q4)   | Local Supplier Volume (TPC-H Q5)   | Forecasting Revenue Change (TPC-H Q6)   | Volume Shipping Query (TPC-H Q7)   | National Market Share (TPC-H Q8)   | Product Type Profit Measure (TPC-H Q9)   | Returned Item Reporting Query (TPC-H Q10)   | Important Stock Identification (TPC-H Q11)   | Shipping Modes and Order Priority (TPC-H Q12)   | Customer Distribution (TPC-H Q13)   | Promotion Effect Query (TPC-H Q14)   | Top Supplier Query (TPC-H Q15)   | Parts/Supplier Relationship (TPC-H Q16)   | Small-Quantity-Order Revenue (TPC-H Q17)   | Large Volume Customer (TPC-H Q18)   | Discounted Revenue (TPC-H Q19)   | Potential Part Promotion (TPC-H Q20)   | Suppliers Who Kept Orders Waiting Query (TPC-H Q21)   | Global Sales Opportunity Query (TPC-H Q22)   | complete   |
|:-----------------------|-------:|:------------------------------------|:-----------------------------------------|:-------------------------------|:-------------------------------------------|:-----------------------------------|:----------------------------------------|:-----------------------------------|:-----------------------------------|:-----------------------------------------|:--------------------------------------------|:---------------------------------------------|:------------------------------------------------|:------------------------------------|:-------------------------------------|:---------------------------------|:------------------------------------------|:-------------------------------------------|:------------------------------------|:---------------------------------|:---------------------------------------|:------------------------------------------------------|:---------------------------------------------|:-----------|
| starrockscluster-1-1-1 |      1 | 1/1                                 | 1/1                                      | 1/1                            | 1/1                                        | 1/1                                | 1/1                                     | 1/1                                | 1/1                                | 1/1                                      | 1/1                                         | 1/1                                          | 1/1                                             | 1/1                                 | 1/1                                  | 1/1                              | 1/1                                       | 1/1                                        | 1/1                                 | 1/1                              | 1/1                                    | 1/1                                                   | 1/1                                          | yes        |
| starrockscluster-2-1-1 |      1 | 1/1                                 | 1/1                                      | 1/1                            | 1/1                                        | 1/1                                | 1/1                                     | 1/1                                | 1/1                                | 1/1                                      | 1/1                                         | 1/1                                          | 1/1                                             | 1/1                                 | 1/1                                  | 1/1                              | 1/1                                       | 1/1                                        | 1/1                                 | 1/1                              | 1/1                                    | 1/1                                                   | 1/1                                          | yes        |

Pods that completed each query, out of the pods the phase ran (`completed/pods`). Counted per phase, so a failure in one phase does not change another phase's row. `complete` = every pod completed every active query.

### Latency of Timer Execution [ms]
| Queries                                             |   starrockscluster-1-1-1-1-1 |   starrockscluster-2-1-1-1-1 |
|:----------------------------------------------------|-----------------------------:|-----------------------------:|
| Pricing Summary Report (TPC-H Q1)                   |                       612.06 |                       614.43 |
| Minimum Cost Supplier Query (TPC-H Q2)              |                       331.42 |                       327.53 |
| Shipping Priority (TPC-H Q3)                        |                       427.06 |                       581.42 |
| Order Priority Checking Query (TPC-H Q4)            |                       203.74 |                       279.93 |
| Local Supplier Volume (TPC-H Q5)                    |                       259.23 |                       502.31 |
| Forecasting Revenue Change (TPC-H Q6)               |                       100.86 |                       166.84 |
| Volume Shipping Query (TPC-H Q7)                    |                       251.73 |                       326.66 |
| National Market Share (TPC-H Q8)                    |                       317.38 |                       562.50 |
| Product Type Profit Measure (TPC-H Q9)              |                       423.30 |                       707.29 |
| Returned Item Reporting Query (TPC-H Q10)           |                       441.96 |                       512.97 |
| Important Stock Identification (TPC-H Q11)          |                       320.39 |                       296.26 |
| Shipping Modes and Order Priority (TPC-H Q12)       |                       175.96 |                       229.48 |
| Customer Distribution (TPC-H Q13)                   |                       420.98 |                       398.75 |
| Promotion Effect Query (TPC-H Q14)                  |                       145.83 |                       158.19 |
| Top Supplier Query (TPC-H Q15)                      |                       175.40 |                       200.82 |
| Parts/Supplier Relationship (TPC-H Q16)             |                       489.91 |                       333.80 |
| Small-Quantity-Order Revenue (TPC-H Q17)            |                       191.53 |                       186.94 |
| Large Volume Customer (TPC-H Q18)                   |                       375.37 |                       418.09 |
| Discounted Revenue (TPC-H Q19)                      |                       162.85 |                       208.63 |
| Potential Part Promotion (TPC-H Q20)                |                       187.08 |                       228.41 |
| Suppliers Who Kept Orders Waiting Query (TPC-H Q21) |                       664.27 |                       749.13 |
| Global Sales Opportunity Query (TPC-H Q22)          |                       166.27 |                       185.36 |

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
