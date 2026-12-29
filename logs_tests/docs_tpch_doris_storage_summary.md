## Show Summary

### Workload
TPC-H Queries SF=10
* Type: tpch
* Duration: 717s 
* Code: 1798472558
* This includes the reading queries of TPC-H.
* This experiment compares run time and resource consumption of TPC-H queries in different DBMS.
  * TPC-H (SF=10) data is loaded and benchmark is executed.
  * Query ordering is Q1 - Q22.
  * All instances use the same query parameters.
  * Timeout per query is 1800.
  * Data transfer volume per query is also measured.
  * Load durability is relaxed (-xld; restored after the load).
  * Experiment uses bexhoma version 0.14.4.
  * System metrics are monitored by a cluster-wide installation for the SUT.
  * Application metrics are monitored by sidecar containers.
  * Experiment is limited to DBMS ['Doris'].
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
  * Experiment is stopped and removed from the cluster at the first failed test (-ff).
  * Loading of a configuration is aborted when its SUT and loading pods stay idle (below 0.05 CPUs) for 15 minutes.
  * SUT requests 16 CPU and 64Gi RAM. CPU limit is 16. RAM limit is 64Gi.

### Connections
* doris-1-1-1-1-1 uses docker image apache/doris:all-in-one-4.1.5
  * RAM:2164173156352
  * CPU:INTEL(R) XEON(R) PLATINUM 8570
  * Cores:224
  * host:6.8.0-147-generic
  * node:cl-worker36
  * disk:685962
  * datadisk:5518
  * volume_size:49G
  * volume_used:5.4G
  * cpu_list:0-223
  * requests_cpu:16
  * requests_memory:64Gi
  * limits_cpu:16
  * limits_memory:64Gi
  * resources_total: 16.0 CPU, 64.0 GiB RAM requested in 1 pods
    * sut: 1 x, 16.0 CPU, 64.0 GiB RAM
  * load_durability: relaxed
  * eval_parameters
    * code:1798472558
* doris-1-2-1-1-1 uses docker image apache/doris:all-in-one-4.1.5
  * RAM:2164173156352
  * CPU:INTEL(R) XEON(R) PLATINUM 8570
  * Cores:224
  * host:6.8.0-147-generic
  * node:cl-worker36
  * disk:685965
  * datadisk:5518
  * volume_size:49G
  * volume_used:5.4G
  * cpu_list:0-223
  * requests_cpu:16
  * requests_memory:64Gi
  * limits_cpu:16
  * limits_memory:64Gi
  * resources_total: 16.0 CPU, 64.0 GiB RAM requested in 1 pods
    * sut: 1 x, 16.0 CPU, 64.0 GiB RAM
  * load_durability: relaxed
  * eval_parameters
    * code:1798472558

### Inherited Loading
* loading skipped, loading times copied from an earlier repetition: Doris-1-2

### Data Parameters of Reused Volumes
* Doris-1: DDL values of the volume: table_type=duplicate, partition_orders=none, partition_lineitem=none, buckets=auto, compression=lz4, replication_num=default, colocate_orders=off, colocate_part=off, bloom_lineitem=off, bloom_orders=off, bloom_partsupp=off
* Doris-1: loading values of the volume: script=Schema, indexing=Checks

### Ingestion
* Doris-1: 50 of 50 units ok

### SUT Container Restarts
* bexhoma-sut-doris-1-1798472558-66459485f7-q59xc: 0
* bexhoma-sut-doris-1-1798472558-6965d856f6-255zd: 0

### Workflow

#### Actual

* DBMS Doris-1 - Experiment 1 Client 1: tpch (1 pods)
* DBMS Doris-1 - Experiment 2 Client 1: tpch (1 pods)

#### Planned

* DBMS Doris-1 - Experiment 1 Client 1: tpch (1 pods)
* DBMS Doris-1 - Experiment 2 Client 1: tpch (1 pods)

### Loading

#### Per Run

| DBMS      |   experiment_run |   SF |   time_load |   time_preload |   time_generate |   time_ingest |   time_postload |   loading_pods |   threads | tenant_id   | type_tenants   |   num_tenants | vol_tenants   |   Throughput [SF/h] | loading_inherited   |
|:----------|-----------------:|-----:|------------:|---------------:|----------------:|--------------:|----------------:|---------------:|----------:|:------------|:---------------|--------------:|:--------------|--------------------:|:--------------------|
| Doris-1-1 |                1 |   10 |       91.00 |           8.00 |           18.00 |         45.00 |            8.00 |              8 |         0 |             | None           |             0 | False         |              395.60 | False               |
| Doris-1-2 |                2 |   10 |       91.00 |           8.00 |           18.00 |         45.00 |            8.00 |              8 |         0 |             | None           |             0 | False         |              395.60 | True                |

### Benchmarking

#### Phase Factors

| phase       | configuration   |   experiment_run |
|:------------|:----------------|-----------------:|
| doris-1-1-1 | Doris-1         |                1 |
| doris-1-2-1 | Doris-1         |                2 |

One row per phase, with only the setup that differs between phases; everything else is the same for all phases. Columns are named as in the connection parameters: `pods` is the number of benchmarker pods of the phase, `host_requests_*`/`host_limits_*` are the SUT's resources, `arg_*` its DBMS arguments.

#### Per Connection

| connection      | phase       | job           |   experiment_run |   client |   benchmark_run |   child |    SF |   num_of_queries |   num_of_executions |   time [s] |   Geo Times [s] |   Power@Size [~Q/h] |   Throughput@Size |   tenant_id |
|:----------------|:------------|:--------------|-----------------:|---------:|----------------:|--------:|------:|-----------------:|--------------------:|-----------:|----------------:|--------------------:|------------------:|------------:|
| doris-1-1-1-1-1 | doris-1-1-1 | doris-1-1-1-1 |                1 |        1 |               1 |       1 | 10.00 |               22 |                  22 |         13 |            0.24 |           163294.97 |          60923.08 |          -1 |
| doris-1-2-1-1-1 | doris-1-2-1 | doris-1-2-1-1 |                2 |        1 |               1 |       1 | 10.00 |               22 |                  22 |         14 |            0.28 |           139927.92 |          56571.43 |          -1 |

#### Per Phase

| DBMS        | phase       |   experiment_run |   client |   benchmark_run |   pod_count |    SF |   num_of_queries |   num_of_executions |   time [s] |   Geo Times [s] |   Power@Size [~Q/h] |   Throughput@Size |   tenant_id |
|:------------|:------------|-----------------:|---------:|----------------:|------------:|------:|-----------------:|--------------------:|-----------:|----------------:|--------------------:|------------------:|------------:|
| doris-1-1-1 | doris-1-1-1 |                1 |        1 |               1 |           1 | 10.00 |               22 |                  22 |         13 |            0.24 |           163294.97 |          60923.08 |          -1 |
| doris-1-2-1 | doris-1-2-1 |                2 |        1 |               1 |           1 | 10.00 |               22 |                  22 |         14 |            0.28 |           139927.92 |          56571.43 |          -1 |

#### Query Completion per Phase

| phase       |   pods | Pricing Summary Report (TPC-H Q1)   | Minimum Cost Supplier Query (TPC-H Q2)   | Shipping Priority (TPC-H Q3)   | Order Priority Checking Query (TPC-H Q4)   | Local Supplier Volume (TPC-H Q5)   | Forecasting Revenue Change (TPC-H Q6)   | Volume Shipping Query (TPC-H Q7)   | National Market Share (TPC-H Q8)   | Product Type Profit Measure (TPC-H Q9)   | Returned Item Reporting Query (TPC-H Q10)   | Important Stock Identification (TPC-H Q11)   | Shipping Modes and Order Priority (TPC-H Q12)   | Customer Distribution (TPC-H Q13)   | Promotion Effect Query (TPC-H Q14)   | Top Supplier Query (TPC-H Q15)   | Parts/Supplier Relationship (TPC-H Q16)   | Small-Quantity-Order Revenue (TPC-H Q17)   | Large Volume Customer (TPC-H Q18)   | Discounted Revenue (TPC-H Q19)   | Potential Part Promotion (TPC-H Q20)   | Suppliers Who Kept Orders Waiting Query (TPC-H Q21)   | Global Sales Opportunity Query (TPC-H Q22)   | complete   |
|:------------|-------:|:------------------------------------|:-----------------------------------------|:-------------------------------|:-------------------------------------------|:-----------------------------------|:----------------------------------------|:-----------------------------------|:-----------------------------------|:-----------------------------------------|:--------------------------------------------|:---------------------------------------------|:------------------------------------------------|:------------------------------------|:-------------------------------------|:---------------------------------|:------------------------------------------|:-------------------------------------------|:------------------------------------|:---------------------------------|:---------------------------------------|:------------------------------------------------------|:---------------------------------------------|:-----------|
| doris-1-1-1 |      1 | 1/1                                 | 1/1                                      | 1/1                            | 1/1                                        | 1/1                                | 1/1                                     | 1/1                                | 1/1                                | 1/1                                      | 1/1                                         | 1/1                                          | 1/1                                             | 1/1                                 | 1/1                                  | 1/1                              | 1/1                                       | 1/1                                        | 1/1                                 | 1/1                              | 1/1                                    | 1/1                                                   | 1/1                                          | yes        |
| doris-1-2-1 |      1 | 1/1                                 | 1/1                                      | 1/1                            | 1/1                                        | 1/1                                | 1/1                                     | 1/1                                | 1/1                                | 1/1                                      | 1/1                                         | 1/1                                          | 1/1                                             | 1/1                                 | 1/1                                  | 1/1                              | 1/1                                       | 1/1                                        | 1/1                                 | 1/1                              | 1/1                                    | 1/1                                                   | 1/1                                          | yes        |

Pods that completed each query, out of the pods the phase ran (`completed/pods`). Counted per phase, so a failure in one phase does not change another phase's row. `complete` = every pod completed every active query.

### Latency of Timer Execution [ms]
| Queries                                             |   doris-1-1-1-1-1 |   doris-1-2-1-1-1 |
|:----------------------------------------------------|------------------:|------------------:|
| Pricing Summary Report (TPC-H Q1)                   |           1814.24 |           1732.48 |
| Minimum Cost Supplier Query (TPC-H Q2)              |            311.42 |            768.07 |
| Shipping Priority (TPC-H Q3)                        |            253.83 |            341.20 |
| Order Priority Checking Query (TPC-H Q4)            |            170.05 |            198.55 |
| Local Supplier Volume (TPC-H Q5)                    |            330.94 |            336.09 |
| Forecasting Revenue Change (TPC-H Q6)               |             93.81 |             79.11 |
| Volume Shipping Query (TPC-H Q7)                    |            199.44 |            363.30 |
| National Market Share (TPC-H Q8)                    |            400.72 |            399.41 |
| Product Type Profit Measure (TPC-H Q9)              |            392.64 |            395.89 |
| Returned Item Reporting Query (TPC-H Q10)           |            191.95 |            227.43 |
| Important Stock Identification (TPC-H Q11)          |            161.91 |            193.36 |
| Shipping Modes and Order Priority (TPC-H Q12)       |             97.15 |            147.27 |
| Customer Distribution (TPC-H Q13)                   |            394.49 |            438.69 |
| Promotion Effect Query (TPC-H Q14)                  |            144.97 |            122.08 |
| Top Supplier Query (TPC-H Q15)                      |            131.68 |            165.48 |
| Parts/Supplier Relationship (TPC-H Q16)             |            241.41 |            198.94 |
| Small-Quantity-Order Revenue (TPC-H Q17)            |             98.13 |            131.24 |
| Large Volume Customer (TPC-H Q18)                   |            709.19 |            716.79 |
| Discounted Revenue (TPC-H Q19)                      |             87.42 |            102.23 |
| Potential Part Promotion (TPC-H Q20)                |            154.97 |            171.25 |
| Suppliers Who Kept Orders Waiting Query (TPC-H Q21) |            274.94 |            340.89 |
| Global Sales Opportunity Query (TPC-H Q22)          |            105.74 |            121.06 |

### Errors (failed queries)

No errors

### Warnings (result mismatch)

No warnings

### Monitoring

### Loading phase: SUT deployment

| DBMS          |   CPU [CPUs] |   Max CPU |   Max RAM [Gb] |   Max RAM Cached [Gb] |
|:--------------|-------------:|----------:|---------------:|----------------------:|
| doris-1-1-1-1 |       285.97 |      7.64 |           5.15 |                 10.90 |

### Benchmarking phase: SUT deployment

| DBMS          | CPU [CPUs]   |   Max CPU |   Max RAM [Gb] |   Max RAM Cached [Gb] |
|:--------------|:-------------|----------:|---------------:|----------------------:|
| doris-1-1-1-1 | n/a          |      3.05 |          11.26 |                 18.85 |
| doris-1-2-1-1 | n/a          |      0.88 |           2.61 |                  2.62 |

### Application Metrics

#### Loading phase: SUT deployment

| DBMS          |   Queries [queries/s] |   Failed Queries [count] |   Query Latency, 99th Percentile [ms] |   Rows Read [rows/s] |   Data Read [MiB/s] |
|:--------------|----------------------:|-------------------------:|--------------------------------------:|---------------------:|--------------------:|
| doris-1-1-1-1 |                  0.01 |                     0.00 |                                 16.00 |            323953.53 |                0.00 |

#### Benchmarking phase: SUT deployment

| DBMS          |   Queries [queries/s] |   Failed Queries [count] |   Query Latency, 99th Percentile [ms] |   Rows Read [rows/s] |   Data Read [MiB/s] |
|:--------------|----------------------:|-------------------------:|--------------------------------------:|---------------------:|--------------------:|
| doris-1-1-1-1 |                  0.08 |                     0.00 |                               1752.00 |           1270139.58 |               14.69 |
| doris-1-2-1-1 |                  0.00 |                     0.00 |                                 12.00 |          45271749.23 |             1272.40 |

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
* TEST passed: No reconnects of the benchmarker
* TEST passed: All active queries counted in the totals
* TEST skipped: EXPLAIN captured for every active query (-se/--store-explain not used)
* TEST passed: Workflow as planned
* TEST passed: Results of all benchmarker pods
* TEST passed: Benchmarker pods without errors

Test successful!
