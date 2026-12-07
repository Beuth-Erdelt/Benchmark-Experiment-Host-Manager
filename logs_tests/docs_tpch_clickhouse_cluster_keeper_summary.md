## Show Summary

### Workload
TPC-H Queries SF=10
* Type: tpch
* Duration: 381s 
* Code: 1796667141
* This includes the reading queries of TPC-H.
* This experiment compares run time and resource consumption of TPC-H queries in different DBMS.
  * Dimensions of ClickHouseKeeper are a full copy on every node (-xdim replicated).
  * TPC-H (SF=10) data is loaded and benchmark is executed.
  * Query ordering is Q1 - Q22.
  * All instances use the same query parameters.
  * Timeout per query is 1800.
  * Data transfer volume per query is also measured.
  * Load durability is relaxed (-xld; restored after the load).
  * Experiment uses bexhoma version 0.13.5.
  * System metrics are monitored by a cluster-wide installation for the SUT.
  * Application metrics are monitored by sidecar containers.
  * Experiment is limited to DBMS ['ClickHouseKeeper'].
  * Import is handled by 8 processes (pods).
  * Loading is fixed to cl-worker38.
  * Benchmarking is fixed to cl-worker38.
  * SUT is fixed to cl-worker36.
  * Workers are fixed to cl-worker36, cl-worker37, cl-worker29.
  * Database is persisted to disk of type nvme and size 50Gi. Persistent storage is removed at experiment start.
  * Loading is tested with [1] threads, split into [8] pods.
  * Benchmarking is tested with [1] threads, split into [1] pods.
  * Benchmarking is run as [1] times the number of benchmarking pods.
  * Experiment is run once.
  * Maximum DBMS across the whole cluster is 10.
  * Loading of a configuration is aborted when its SUT and loading pods stay idle (below 0.05 CPUs) for 15 minutes.
  * Distributed DBMS uses 3 worker nodes, 0 replicas and 0 shards per node.
  * SUT requests 16 CPU and 64Gi RAM. CPU limit is 16. RAM limit is 64Gi.

### Connections
* clickhousekeeper-1-1-1-1-1 uses docker image clickhouse/clickhouse-server:26.8.34.13
  * RAM:2164173156352
  * CPU:INTEL(R) XEON(R) PLATINUM 8570
  * Cores:224
  * host:6.8.0-147-generic
  * node:cl-worker36
  * disk:1010539
  * datadisk:1287
  * volume_size:49G
  * volume_used:1.3G
  * cpu_list:0-223
  * requests_cpu:16
  * requests_memory:64Gi
  * limits_cpu:16
  * limits_memory:64Gi
  * worker 0
    * RAM:2164173156352
    * CPU:INTEL(R) XEON(R) PLATINUM 8570
    * Cores:224
    * host:6.8.0-147-generic
    * node:cl-worker36
    * disk:1010539
    * datadisk:3700
    * volume_size:49G
    * volume_used:3.7G
    * cpu_list:0-223
  * worker 1
    * RAM:1081742733312
    * CPU:AMD EPYC 7502 32-Core Processor
    * Cores:128
    * host:6.8.0-146-generic
    * node:cl-worker29
    * disk:1321422
    * datadisk:3698
    * volume_size:49G
    * volume_used:3.7G
    * cpu_list:0-127
  * worker 2
    * RAM:1081853997056
    * CPU:Intel(R) Xeon(R) Gold 6438Y+
    * Cores:128
    * host:6.8.0-137-generic
    * node:cl-worker37
    * disk:617152
    * datadisk:3701
    * volume_size:49G
    * volume_used:3.7G
    * cpu_list:0-127
  * resources_total: 64.0 CPU, 256.0 GiB RAM requested in 4 pods
    * sut: 1 x, 16.0 CPU, 64.0 GiB RAM
    * worker: 3 x, 48.0 CPU, 192.0 GiB RAM
  * load_durability: relaxed
  * eval_parameters
    * code:1796667141
    * BEXHOMA_WORKERS:3

### Ingestion
* ClickHouseKeeper-1: 50 of 50 units ok

### SUT Container Restarts
* bexhoma-sut-clickhousekeeper-1-1796667141-678b577bc5-hldt6: 0
* bx-w-chk-nvme-tpch-10-0: 0
* bx-w-chk-nvme-tpch-10-1: 0
* bx-w-chk-nvme-tpch-10-2: 0

### Workflow

#### Actual

* DBMS ClickHouseKeeper-1 - Experiment 1 Client 1: tpch (1 pods)

#### Planned

* DBMS ClickHouseKeeper-1 - Experiment 1 Client 1: tpch (1 pods)

### Loading

#### Per Run

| DBMS                 |   experiment_run |   SF |   time_load |   time_preload |   time_generate |   time_ingest |   time_postload |   loading_pods |   threads | tenant_id   | type_tenants   |   num_tenants | vol_tenants   |   Throughput [SF/h] | loading_inherited   |
|:---------------------|-----------------:|-----:|------------:|---------------:|----------------:|--------------:|----------------:|---------------:|----------:|:------------|:---------------|--------------:|:--------------|--------------------:|:--------------------|
| ClickHouseKeeper-1-1 |                1 |   10 |       61.00 |           4.00 |           19.00 |         25.00 |            2.00 |              8 |         0 |             | None           |             0 | False         |              590.16 | False               |

### Benchmarking

#### Per Connection

| connection                 | phase                  | job                      |   experiment_run |   client |   benchmark_run |   child |    SF |   num_of_queries |   num_of_executions |   time [s] |   Geo Times [s] |   Power@Size [~Q/h] |   Throughput@Size |   tenant_id |
|:---------------------------|:-----------------------|:-------------------------|-----------------:|---------:|----------------:|--------:|------:|-----------------:|--------------------:|-----------:|----------------:|--------------------:|------------------:|------------:|
| clickhousekeeper-1-1-1-1-1 | clickhousekeeper-1-1-1 | clickhousekeeper-1-1-1-1 |                1 |        1 |               1 |       1 | 10.00 |               22 |                  22 |         39 |            0.62 |            68529.01 |          20307.69 |          -1 |

#### Per Phase

| DBMS                   | phase                  |   experiment_run |   client |   benchmark_run |   pod_count |    SF |   num_of_queries |   num_of_executions |   time [s] |   Geo Times [s] |   Power@Size [~Q/h] |   Throughput@Size |   tenant_id |
|:-----------------------|:-----------------------|-----------------:|---------:|----------------:|------------:|------:|-----------------:|--------------------:|-----------:|----------------:|--------------------:|------------------:|------------:|
| clickhousekeeper-1-1-1 | clickhousekeeper-1-1-1 |                1 |        1 |               1 |           1 | 10.00 |               22 |                  22 |         39 |            0.62 |            68529.01 |          20307.69 |          -1 |

#### Query Completion per Phase

| phase                  |   pods | Pricing Summary Report (TPC-H Q1)   | Minimum Cost Supplier Query (TPC-H Q2)   | Shipping Priority (TPC-H Q3)   | Order Priority Checking Query (TPC-H Q4)   | Local Supplier Volume (TPC-H Q5)   | Forecasting Revenue Change (TPC-H Q6)   | Volume Shipping Query (TPC-H Q7)   | National Market Share (TPC-H Q8)   | Product Type Profit Measure (TPC-H Q9)   | Returned Item Reporting Query (TPC-H Q10)   | Important Stock Identification (TPC-H Q11)   | Shipping Modes and Order Priority (TPC-H Q12)   | Customer Distribution (TPC-H Q13)   | Promotion Effect Query (TPC-H Q14)   | Top Supplier Query (TPC-H Q15)   | Parts/Supplier Relationship (TPC-H Q16)   | Small-Quantity-Order Revenue (TPC-H Q17)   | Large Volume Customer (TPC-H Q18)   | Discounted Revenue (TPC-H Q19)   | Potential Part Promotion (TPC-H Q20)   | Suppliers Who Kept Orders Waiting Query (TPC-H Q21)   | Global Sales Opportunity Query (TPC-H Q22)   | complete   |
|:-----------------------|-------:|:------------------------------------|:-----------------------------------------|:-------------------------------|:-------------------------------------------|:-----------------------------------|:----------------------------------------|:-----------------------------------|:-----------------------------------|:-----------------------------------------|:--------------------------------------------|:---------------------------------------------|:------------------------------------------------|:------------------------------------|:-------------------------------------|:---------------------------------|:------------------------------------------|:-------------------------------------------|:------------------------------------|:---------------------------------|:---------------------------------------|:------------------------------------------------------|:---------------------------------------------|:-----------|
| clickhousekeeper-1-1-1 |      1 | 1/1                                 | 1/1                                      | 1/1                            | 1/1                                        | 1/1                                | 1/1                                     | 1/1                                | 1/1                                | 1/1                                      | 1/1                                         | 1/1                                          | 1/1                                             | 1/1                                 | 1/1                                  | 1/1                              | 1/1                                       | 1/1                                        | 1/1                                 | 1/1                              | 1/1                                    | 1/1                                                   | 1/1                                          | yes        |

Pods that completed each query, out of the pods the phase ran (`completed/pods`). Counted per phase, so a failure in one phase does not change another phase's row. `complete` = every pod completed every active query.

### Latency of Timer Execution [ms]
| Queries                                             |   clickhousekeeper-1-1-1-1-1 |
|:----------------------------------------------------|-----------------------------:|
| Pricing Summary Report (TPC-H Q1)                   |                       279.60 |
| Minimum Cost Supplier Query (TPC-H Q2)              |                       142.11 |
| Shipping Priority (TPC-H Q3)                        |                       613.00 |
| Order Priority Checking Query (TPC-H Q4)            |                      3560.59 |
| Local Supplier Volume (TPC-H Q5)                    |                       951.05 |
| Forecasting Revenue Change (TPC-H Q6)               |                        90.53 |
| Volume Shipping Query (TPC-H Q7)                    |                       755.51 |
| National Market Share (TPC-H Q8)                    |                      1020.37 |
| Product Type Profit Measure (TPC-H Q9)              |                      1492.26 |
| Returned Item Reporting Query (TPC-H Q10)           |                       441.92 |
| Important Stock Identification (TPC-H Q11)          |                        90.02 |
| Shipping Modes and Order Priority (TPC-H Q12)       |                      4387.97 |
| Customer Distribution (TPC-H Q13)                   |                       789.12 |
| Promotion Effect Query (TPC-H Q14)                  |                       113.97 |
| Top Supplier Query (TPC-H Q15)                      |                       191.33 |
| Parts/Supplier Relationship (TPC-H Q16)             |                        71.12 |
| Small-Quantity-Order Revenue (TPC-H Q17)            |                       548.92 |
| Large Volume Customer (TPC-H Q18)                   |                      2253.77 |
| Discounted Revenue (TPC-H Q19)                      |                       230.37 |
| Potential Part Promotion (TPC-H Q20)                |                       187.46 |
| Suppliers Who Kept Orders Waiting Query (TPC-H Q21) |                     15022.45 |
| Global Sales Opportunity Query (TPC-H Q22)          |                       480.07 |

### Errors (failed queries)

No errors

### Warnings (result mismatch)

No warnings

### Monitoring

### Loading phase: SUT deployment

| DBMS                     |   CPU [CPUs] |   Max CPU |   Max RAM [Gb] |   Max RAM Cached [Gb] |
|:-------------------------|-------------:|----------:|---------------:|----------------------:|
| clickhousekeeper-1-1-1-1 |        57.21 |      1.06 |           1.11 |                  2.35 |

### Loading phase: component worker

| DBMS                     |   CPU [CPUs] |   Max CPU |   Max RAM [Gb] |   Max RAM Cached [Gb] |
|:-------------------------|-------------:|----------:|---------------:|----------------------:|
| clickhousekeeper-1-1-1-1 |       148.47 |      3.19 |           2.87 |                 12.09 |

### Benchmarking phase: SUT deployment

| DBMS                     |   CPU [CPUs] |   Max CPU |   Max RAM [Gb] |   Max RAM Cached [Gb] |
|:-------------------------|-------------:|----------:|---------------:|----------------------:|
| clickhousekeeper-1-1-1-1 |        66.19 |      1.81 |           1.70 |                  2.98 |

### Benchmarking phase: component worker

| DBMS                     |   CPU [CPUs] |   Max CPU |   Max RAM [Gb] |   Max RAM Cached [Gb] |
|:-------------------------|-------------:|----------:|---------------:|----------------------:|
| clickhousekeeper-1-1-1-1 |       183.17 |      5.86 |           5.87 |                 16.47 |

### Application Metrics

#### Loading phase: component worker

| DBMS                     |   Queries [queries/s] |   Running Queries [count] |   Failed Queries [count] |   Rows Read [rows/s] |   Data Read, uncompressed [MiB/s] |
|:-------------------------|----------------------:|--------------------------:|-------------------------:|---------------------:|----------------------------------:|
| clickhousekeeper-1-1-1-1 |                  0.76 |                      4.00 |                     0.00 |            875539.20 |                            116.91 |

#### Benchmarking phase: component worker

| DBMS                     |   Queries [queries/s] |   Running Queries [count] |   Failed Queries [count] |   Rows Read [rows/s] |   Data Read, uncompressed [MiB/s] |
|:-------------------------|----------------------:|--------------------------:|-------------------------:|---------------------:|----------------------------------:|
| clickhousekeeper-1-1-1-1 |                  1.32 |                      5.00 |                     0.00 |           9791010.87 |                            292.71 |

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
* TEST passed: Loading phase: component worker contains no 0 or NaN in CPU [CPUs]
* TEST passed: Benchmarking phase: SUT deployment contains no 0 or NaN in CPU [CPUs]
* TEST passed: Benchmarking phase: component worker contains no 0 or NaN in CPU [CPUs]
* TEST passed: Monitoring returned data
* TEST passed: All expected metrics present (134 metric files)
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
