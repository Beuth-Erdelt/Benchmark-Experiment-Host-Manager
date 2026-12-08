## Show Summary

### Workload
TPC-H Queries SF=10
* Type: tpch
* Duration: 745s 
* Code: 1795965050
* This includes the reading queries of TPC-H.
* This experiment compares run time and resource consumption of TPC-H queries in different DBMS.
  * TPC-H (SF=10) data is loaded and benchmark is executed.
  * Query ordering is Q1 - Q22.
  * All instances use the same query parameters.
  * Timeout per query is 1800.
  * Data transfer volume per query is also measured.
  * Load durability is relaxed (-xld; restored after the load).
  * Experiment uses bexhoma version 0.13.1.
  * System metrics are monitored by a cluster-wide installation for the SUT.
  * Application metrics are monitored by sidecar containers.
  * Experiment is limited to DBMS ['StarRocks'].
  * Import is handled by 8 processes (pods).
  * Loading is fixed to cl-worker38.
  * Benchmarking is fixed to cl-worker38.
  * SUT is fixed to cl-worker36.
  * Database is persisted to disk of type nvme and size 50Gi. Persistent storage is removed at experiment start.
  * Loading is tested with [1] threads, split into [8] pods.
  * Benchmarking is tested with [1] threads, split into [1] pods.
  * Benchmarking is run as [1] times the number of benchmarking pods.
  * Experiment is run 2 times.
  * Maximum DBMS across the whole cluster is 10.
  * SUT requests 16 CPU and 64Gi RAM. CPU limit is 16. RAM limit is 64Gi.

### Connections
* starrocks-1-1-1-1-1 uses docker image starrocks/allin1-ubuntu:4.1.8
  * RAM:2164173156352
  * CPU:INTEL(R) XEON(R) PLATINUM 8570
  * Cores:224
  * host:6.8.0-147-generic
  * node:cl-worker36
  * disk:901473
  * datadisk:6604
  * volume_size:49G
  * volume_used:6.5G
  * cpu_list:0-223
  * requests_cpu:16
  * requests_memory:64Gi
  * limits_cpu:16
  * limits_memory:64Gi
  * resources_total: 16.0 CPU, 64.0 GiB RAM requested in 1 pods
    * sut: 1 x, 16.0 CPU, 64.0 GiB RAM
  * load_durability: relaxed
  * eval_parameters
    * code:1795965050
* starrocks-1-2-1-1-1 uses docker image starrocks/allin1-ubuntu:4.1.8
  * RAM:2164173156352
  * CPU:INTEL(R) XEON(R) PLATINUM 8570
  * Cores:224
  * host:6.8.0-147-generic
  * node:cl-worker36
  * disk:901251
  * datadisk:6605
  * volume_size:49G
  * volume_used:6.5G
  * cpu_list:0-223
  * requests_cpu:16
  * requests_memory:64Gi
  * limits_cpu:16
  * limits_memory:64Gi
  * resources_total: 16.0 CPU, 64.0 GiB RAM requested in 1 pods
    * sut: 1 x, 16.0 CPU, 64.0 GiB RAM
  * load_durability: relaxed
  * eval_parameters
    * code:1795965050

### Inherited Loading
* loading skipped, loading times copied from an earlier repetition: StarRocks-1-2

### Data Parameters of Reused Volumes
* StarRocks-1: DDL values of the volume: table_type=duplicate, sort_orders=key, sort_lineitem=key, partition_orders=none, partition_lineitem=none, buckets=auto, compression=lz4, replication_num=default
* StarRocks-1: loading values of the volume: script=Schema, indexing=Checks

### Ingestion
* StarRocks-1: 50 of 50 units ok

### SUT Container Restarts
* bexhoma-sut-starrocks-1-1795965050-6fd75bb645-4lfrg: 0
* bexhoma-sut-starrocks-1-1795965050-7d697b7bb7-bmwlp: 0

### Workflow

#### Actual

* DBMS StarRocks-1 - Experiment 1 Client 1: tpch (1 pods)
* DBMS StarRocks-1 - Experiment 2 Client 1: tpch (1 pods)

#### Planned

* DBMS StarRocks-1 - Experiment 1 Client 1: tpch (1 pods)
* DBMS StarRocks-1 - Experiment 2 Client 1: tpch (1 pods)

### Loading

#### Per Run

| DBMS          |   experiment_run |   SF |   time_load |   time_preload |   time_generate |   time_ingest |   time_postload |   loading_pods |   threads | tenant_id   | type_tenants   |   num_tenants | vol_tenants   |   Throughput [SF/h] | loading_inherited   |
|:--------------|-----------------:|-----:|------------:|---------------:|----------------:|--------------:|----------------:|---------------:|----------:|:------------|:---------------|--------------:|:--------------|--------------------:|:--------------------|
| StarRocks-1-1 |                1 |   10 |       99.00 |           8.00 |           19.00 |         52.00 |           12.00 |              8 |         0 |             | None           |             0 | False         |              363.64 | False               |
| StarRocks-1-2 |                2 |   10 |       99.00 |           8.00 |           19.00 |         52.00 |           12.00 |              8 |         0 |             | None           |             0 | False         |              363.64 | True                |

### Benchmarking

#### Per Connection

| connection          | phase           | job               |   experiment_run |   client |   benchmark_run |   child |    SF |   num_of_queries |   num_of_executions |   time [s] |   Geo Times [s] |   Power@Size [~Q/h] |   Throughput@Size |   tenant_id |
|:--------------------|:----------------|:------------------|-----------------:|---------:|----------------:|--------:|------:|-----------------:|--------------------:|-----------:|----------------:|--------------------:|------------------:|------------:|
| starrocks-1-1-1-1-1 | starrocks-1-1-1 | starrocks-1-1-1-1 |                1 |        1 |               1 |       1 | 10.00 |               22 |                  22 |         16 |            0.34 |           116435.47 |          49500.00 |          -1 |
| starrocks-1-2-1-1-1 | starrocks-1-2-1 | starrocks-1-2-1-1 |                2 |        1 |               1 |       1 | 10.00 |               22 |                  22 |         12 |            0.19 |           221943.05 |          66000.00 |          -1 |

#### Per Phase

| DBMS            | phase           |   experiment_run |   client |   benchmark_run |   pod_count |    SF |   num_of_queries |   num_of_executions |   time [s] |   Geo Times [s] |   Power@Size [~Q/h] |   Throughput@Size |   tenant_id |
|:----------------|:----------------|-----------------:|---------:|----------------:|------------:|------:|-----------------:|--------------------:|-----------:|----------------:|--------------------:|------------------:|------------:|
| starrocks-1-1-1 | starrocks-1-1-1 |                1 |        1 |               1 |           1 | 10.00 |               22 |                  22 |         16 |            0.34 |           116435.47 |          49500.00 |          -1 |
| starrocks-1-2-1 | starrocks-1-2-1 |                2 |        1 |               1 |           1 | 10.00 |               22 |                  22 |         12 |            0.19 |           221943.05 |          66000.00 |          -1 |

#### Query Completion per Phase

| phase           |   pods | Pricing Summary Report (TPC-H Q1)   | Minimum Cost Supplier Query (TPC-H Q2)   | Shipping Priority (TPC-H Q3)   | Order Priority Checking Query (TPC-H Q4)   | Local Supplier Volume (TPC-H Q5)   | Forecasting Revenue Change (TPC-H Q6)   | Volume Shipping Query (TPC-H Q7)   | National Market Share (TPC-H Q8)   | Product Type Profit Measure (TPC-H Q9)   | Returned Item Reporting Query (TPC-H Q10)   | Important Stock Identification (TPC-H Q11)   | Shipping Modes and Order Priority (TPC-H Q12)   | Customer Distribution (TPC-H Q13)   | Promotion Effect Query (TPC-H Q14)   | Top Supplier Query (TPC-H Q15)   | Parts/Supplier Relationship (TPC-H Q16)   | Small-Quantity-Order Revenue (TPC-H Q17)   | Large Volume Customer (TPC-H Q18)   | Discounted Revenue (TPC-H Q19)   | Potential Part Promotion (TPC-H Q20)   | Suppliers Who Kept Orders Waiting Query (TPC-H Q21)   | Global Sales Opportunity Query (TPC-H Q22)   | complete   |
|:----------------|-------:|:------------------------------------|:-----------------------------------------|:-------------------------------|:-------------------------------------------|:-----------------------------------|:----------------------------------------|:-----------------------------------|:-----------------------------------|:-----------------------------------------|:--------------------------------------------|:---------------------------------------------|:------------------------------------------------|:------------------------------------|:-------------------------------------|:---------------------------------|:------------------------------------------|:-------------------------------------------|:------------------------------------|:---------------------------------|:---------------------------------------|:------------------------------------------------------|:---------------------------------------------|:-----------|
| starrocks-1-1-1 |      1 | 1/1                                 | 1/1                                      | 1/1                            | 1/1                                        | 1/1                                | 1/1                                     | 1/1                                | 1/1                                | 1/1                                      | 1/1                                         | 1/1                                          | 1/1                                             | 1/1                                 | 1/1                                  | 1/1                              | 1/1                                       | 1/1                                        | 1/1                                 | 1/1                              | 1/1                                    | 1/1                                                   | 1/1                                          | yes        |
| starrocks-1-2-1 |      1 | 1/1                                 | 1/1                                      | 1/1                            | 1/1                                        | 1/1                                | 1/1                                     | 1/1                                | 1/1                                | 1/1                                      | 1/1                                         | 1/1                                          | 1/1                                             | 1/1                                 | 1/1                                  | 1/1                              | 1/1                                       | 1/1                                        | 1/1                                 | 1/1                              | 1/1                                    | 1/1                                                   | 1/1                                          | yes        |

Pods that completed each query, out of the pods the phase ran (`completed/pods`). Counted per phase, so a failure in one phase does not change another phase's row. `complete` = every pod completed every active query.

### Latency of Timer Execution [ms]
| Queries                                             |   starrocks-1-1-1-1-1 |   starrocks-1-2-1-1-1 |
|:----------------------------------------------------|----------------------:|----------------------:|
| Pricing Summary Report (TPC-H Q1)                   |               1232.39 |                572.28 |
| Minimum Cost Supplier Query (TPC-H Q2)              |                397.63 |                267.36 |
| Shipping Priority (TPC-H Q3)                        |                430.85 |                334.95 |
| Order Priority Checking Query (TPC-H Q4)            |                229.66 |                219.03 |
| Local Supplier Volume (TPC-H Q5)                    |                335.41 |                330.92 |
| Forecasting Revenue Change (TPC-H Q6)               |                113.86 |                 62.74 |
| Volume Shipping Query (TPC-H Q7)                    |                268.28 |                190.78 |
| National Market Share (TPC-H Q8)                    |                350.68 |                195.37 |
| Product Type Profit Measure (TPC-H Q9)              |                432.12 |                309.97 |
| Returned Item Reporting Query (TPC-H Q10)           |                458.26 |                158.01 |
| Important Stock Identification (TPC-H Q11)          |                134.88 |                 84.73 |
| Shipping Modes and Order Priority (TPC-H Q12)       |                224.21 |                101.55 |
| Customer Distribution (TPC-H Q13)                   |                530.39 |                183.40 |
| Promotion Effect Query (TPC-H Q14)                  |                331.12 |                 67.51 |
| Top Supplier Query (TPC-H Q15)                      |                183.82 |                 85.86 |
| Parts/Supplier Relationship (TPC-H Q16)             |                329.09 |                379.10 |
| Small-Quantity-Order Revenue (TPC-H Q17)            |                212.98 |                 72.11 |
| Large Volume Customer (TPC-H Q18)                   |                577.30 |                287.64 |
| Discounted Revenue (TPC-H Q19)                      |                208.92 |                102.62 |
| Potential Part Promotion (TPC-H Q20)                |                198.37 |                 95.25 |
| Suppliers Who Kept Orders Waiting Query (TPC-H Q21) |               1129.06 |                211.88 |
| Global Sales Opportunity Query (TPC-H Q22)          |                 95.53 |                 65.98 |

### Errors (failed queries)

No errors

### Warnings (result mismatch)

No warnings

### Monitoring

### Loading phase: SUT deployment

| DBMS              |   CPU [CPUs] |   Max CPU |   Max RAM [Gb] |   Max RAM Cached [Gb] |
|:------------------|-------------:|----------:|---------------:|----------------------:|
| starrocks-1-1-1-1 |       391.14 |      6.31 |           6.97 |                 11.31 |

### Benchmarking phase: SUT deployment

| DBMS              | CPU [CPUs]   |   Max CPU |   Max RAM [Gb] |   Max RAM Cached [Gb] |
|:------------------|:-------------|----------:|---------------:|----------------------:|
| starrocks-1-1-1-1 | n/a          |      0.36 |           1.72 |                  7.66 |
| starrocks-1-2-1-1 | n/a          |      3.48 |           1.38 |                  4.85 |

### Application Metrics

#### Loading phase: SUT deployment

| DBMS              |   Queries [queries/s] |   Failed Queries [count] |   Query Latency, 99th Percentile [ms] |   Rows Read [rows/s] |   Data Read [MiB/s] |
|:------------------|----------------------:|-------------------------:|--------------------------------------:|---------------------:|--------------------:|
| starrocks-1-1-1-1 |                  0.01 |                     0.00 |                                497.00 |                 0.00 |                0.00 |

#### Benchmarking phase: SUT deployment

| DBMS              |   Queries [queries/s] |   Failed Queries [count] |   Query Latency, 99th Percentile [ms] |   Rows Read [rows/s] |   Data Read [MiB/s] |
|:------------------|----------------------:|-------------------------:|--------------------------------------:|---------------------:|--------------------:|
| starrocks-1-1-1-1 |                  0.02 |                     0.00 |                                182.00 |                 0.00 |                0.00 |
| starrocks-1-2-1-1 |                  0.00 |                     0.00 |                                 19.00 |                 0.73 |                0.00 |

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
* TEST passed: Loading phase: SUT deployment contains no 0 or NaN in CPU [CPUs]
* TEST skipped: Benchmarking phase: SUT deployment contains 0 or NaN in CPU [CPUs] (phase shorter than monitoring scrape interval)
* TEST passed: Monitoring returned data
* TEST passed: All expected metrics present (111 metric files)
* TEST passed: No monitoring metrics missing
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
