## Show Summary

### Workload
TPC-H Queries SF=10
* Type: tpch
* Duration: 894s 
* Code: 1795973896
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
  * Experiment is limited to DBMS ['StarRocksCluster'].
  * Import is handled by 8 processes (pods).
  * Loading is fixed to cl-worker38.
  * Benchmarking is fixed to cl-worker38.
  * SUT is fixed to cl-worker36.
  * Workers are fixed to cl-worker36, cl-worker37, cl-worker29.
  * Database is persisted to disk of type nvme and size 50Gi. Persistent storage is removed at experiment start.
  * Loading is tested with [1] threads, split into [8] pods.
  * Benchmarking is tested with [1] threads, split into [1] pods.
  * Benchmarking is run as [1] times the number of benchmarking pods.
  * Experiment is run 2 times.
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
  * disk:738117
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
    * disk:687771
    * datadisk:1
    * volume_size:9.8G
    * volume_used:660K
    * cpu_list:0-127
  * worker 0
    * RAM:1081853997056
    * CPU:Intel(R) Xeon(R) Gold 6438Y+
    * Cores:128
    * host:6.8.0-137-generic
    * node:cl-worker37
    * disk:687771
    * datadisk:7059
    * volume_size:49G
    * volume_used:7.0G
    * cpu_list:0-127
  * worker 1
    * RAM:1081742733312
    * CPU:AMD EPYC 7502 32-Core Processor
    * Cores:128
    * host:6.8.0-146-generic
    * node:cl-worker29
    * disk:774425
    * datadisk:7188
    * volume_size:49G
    * volume_used:7.1G
    * cpu_list:0-127
  * worker 2
    * RAM:2164173156352
    * CPU:INTEL(R) XEON(R) PLATINUM 8570
    * Cores:224
    * host:6.8.0-147-generic
    * node:cl-worker36
    * disk:738117
    * datadisk:7113
    * volume_size:49G
    * volume_used:7.0G
    * cpu_list:0-223
  * resources_total: 49.25 CPU, 196.5 GiB RAM requested in 5 pods
    * fe: 1 x, 1.0 CPU, 4.0 GiB RAM
    * worker: 3 x, 48.0 CPU, 192.0 GiB RAM
    * sut: 1 x, 0.25 CPU, 0.5 GiB RAM
  * load_durability: relaxed
  * eval_parameters
    * code:1795973896
    * BEXHOMA_WORKERS:3
* starrockscluster-1-2-1-1-1 uses docker image starrocks/fe-ubuntu:4.1.8
  * RAM:2164173156352
  * CPU:INTEL(R) XEON(R) PLATINUM 8570
  * Cores:224
  * host:6.8.0-147-generic
  * node:cl-worker36
  * disk:717412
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
    * disk:688447
    * datadisk:2
    * volume_size:9.8G
    * volume_used:1.4M
    * cpu_list:0-127
  * worker 0
    * RAM:2164173156352
    * CPU:INTEL(R) XEON(R) PLATINUM 8570
    * Cores:224
    * host:6.8.0-147-generic
    * node:cl-worker36
    * disk:730565
    * datadisk:7175
    * volume_size:49G
    * volume_used:7.1G
    * cpu_list:0-223
  * worker 1
    * RAM:1081742733312
    * CPU:AMD EPYC 7502 32-Core Processor
    * Cores:128
    * host:6.8.0-146-generic
    * node:cl-worker29
    * disk:774425
    * datadisk:7190
    * volume_size:49G
    * volume_used:7.1G
    * cpu_list:0-127
  * worker 2
    * RAM:1081853997056
    * CPU:Intel(R) Xeon(R) Gold 6438Y+
    * Cores:128
    * host:6.8.0-137-generic
    * node:cl-worker37
    * disk:688451
    * datadisk:7115
    * volume_size:49G
    * volume_used:7.0G
    * cpu_list:0-127
  * resources_total: 49.25 CPU, 196.5 GiB RAM requested in 5 pods
    * fe: 1 x, 1.0 CPU, 4.0 GiB RAM
    * worker: 3 x, 48.0 CPU, 192.0 GiB RAM
    * sut: 1 x, 0.25 CPU, 0.5 GiB RAM
  * load_durability: relaxed
  * eval_parameters
    * code:1795973896
    * BEXHOMA_WORKERS:3

### Inherited Loading
* loading skipped, loading times copied from an earlier repetition: StarRocksCluster-1-2

### Data Parameters of Reused Volumes
* StarRocksCluster-1: DDL values of the volume: table_type=duplicate, sort_orders=key, sort_lineitem=key, partition_orders=none, partition_lineitem=none, buckets=auto, compression=lz4, replication_num=default
* StarRocksCluster-1: loading values of the volume: script=Schema, indexing=Checks

### Ingestion
* StarRocksCluster-1: 50 of 50 units ok

### SUT Container Restarts
* bexhoma-sut-starrockscluster-1-1795973896-785645d7fb-wl8zn: 0
* bx-fe-src-nvme-tpch-10-0: 0
* bx-w-src-nvme-tpch-10-0: 0
* bx-w-src-nvme-tpch-10-1: 0
* bx-w-src-nvme-tpch-10-2: 0
* bexhoma-sut-starrockscluster-1-1795973896-58fdd98f8f-b5bvw: 0

### Workflow

#### Actual

* DBMS StarRocksCluster-1 - Experiment 1 Client 1: tpch (1 pods)
* DBMS StarRocksCluster-1 - Experiment 2 Client 1: tpch (1 pods)

#### Planned

* DBMS StarRocksCluster-1 - Experiment 1 Client 1: tpch (1 pods)
* DBMS StarRocksCluster-1 - Experiment 2 Client 1: tpch (1 pods)

### Loading

#### Per Run

| DBMS                 |   experiment_run |   SF |   time_load |   time_preload |   time_generate |   time_ingest |   time_postload |   loading_pods |   threads | tenant_id   | type_tenants   |   num_tenants | vol_tenants   |   Throughput [SF/h] | loading_inherited   |
|:---------------------|-----------------:|-----:|------------:|---------------:|----------------:|--------------:|----------------:|---------------:|----------:|:------------|:---------------|--------------:|:--------------|--------------------:|:--------------------|
| StarRocksCluster-1-1 |                1 |   10 |       91.00 |           6.00 |           20.00 |         42.00 |           13.00 |              8 |         0 |             | None           |             0 | False         |              395.60 | False               |
| StarRocksCluster-1-2 |                2 |   10 |       91.00 |           6.00 |           20.00 |         42.00 |           13.00 |              8 |         0 |             | None           |             0 | False         |              395.60 | True                |

### Benchmarking

#### Per Connection

| connection                 | phase                  | job                      |   experiment_run |   client |   benchmark_run |   child |    SF |   num_of_queries |   num_of_executions |   time [s] |   Geo Times [s] |   Power@Size [~Q/h] |   Throughput@Size |   tenant_id |
|:---------------------------|:-----------------------|:-------------------------|-----------------:|---------:|----------------:|--------:|------:|-----------------:|--------------------:|-----------:|----------------:|--------------------:|------------------:|------------:|
| starrockscluster-1-1-1-1-1 | starrockscluster-1-1-1 | starrockscluster-1-1-1-1 |                1 |        1 |               1 |       1 | 10.00 |               22 |                  22 |         17 |            0.38 |           101815.91 |          46588.24 |          -1 |
| starrockscluster-1-2-1-1-1 | starrockscluster-1-2-1 | starrockscluster-1-2-1-1 |                2 |        1 |               1 |       1 | 10.00 |               22 |                  22 |         16 |            0.37 |           105370.34 |          49500.00 |          -1 |

#### Per Phase

| DBMS                   | phase                  |   experiment_run |   client |   benchmark_run |   pod_count |    SF |   num_of_queries |   num_of_executions |   time [s] |   Geo Times [s] |   Power@Size [~Q/h] |   Throughput@Size |   tenant_id |
|:-----------------------|:-----------------------|-----------------:|---------:|----------------:|------------:|------:|-----------------:|--------------------:|-----------:|----------------:|--------------------:|------------------:|------------:|
| starrockscluster-1-1-1 | starrockscluster-1-1-1 |                1 |        1 |               1 |           1 | 10.00 |               22 |                  22 |         17 |            0.38 |           101815.91 |          46588.24 |          -1 |
| starrockscluster-1-2-1 | starrockscluster-1-2-1 |                2 |        1 |               1 |           1 | 10.00 |               22 |                  22 |         16 |            0.37 |           105370.34 |          49500.00 |          -1 |

#### Query Completion per Phase

| phase                  |   pods | Pricing Summary Report (TPC-H Q1)   | Minimum Cost Supplier Query (TPC-H Q2)   | Shipping Priority (TPC-H Q3)   | Order Priority Checking Query (TPC-H Q4)   | Local Supplier Volume (TPC-H Q5)   | Forecasting Revenue Change (TPC-H Q6)   | Volume Shipping Query (TPC-H Q7)   | National Market Share (TPC-H Q8)   | Product Type Profit Measure (TPC-H Q9)   | Returned Item Reporting Query (TPC-H Q10)   | Important Stock Identification (TPC-H Q11)   | Shipping Modes and Order Priority (TPC-H Q12)   | Customer Distribution (TPC-H Q13)   | Promotion Effect Query (TPC-H Q14)   | Top Supplier Query (TPC-H Q15)   | Parts/Supplier Relationship (TPC-H Q16)   | Small-Quantity-Order Revenue (TPC-H Q17)   | Large Volume Customer (TPC-H Q18)   | Discounted Revenue (TPC-H Q19)   | Potential Part Promotion (TPC-H Q20)   | Suppliers Who Kept Orders Waiting Query (TPC-H Q21)   | Global Sales Opportunity Query (TPC-H Q22)   | complete   |
|:-----------------------|-------:|:------------------------------------|:-----------------------------------------|:-------------------------------|:-------------------------------------------|:-----------------------------------|:----------------------------------------|:-----------------------------------|:-----------------------------------|:-----------------------------------------|:--------------------------------------------|:---------------------------------------------|:------------------------------------------------|:------------------------------------|:-------------------------------------|:---------------------------------|:------------------------------------------|:-------------------------------------------|:------------------------------------|:---------------------------------|:---------------------------------------|:------------------------------------------------------|:---------------------------------------------|:-----------|
| starrockscluster-1-1-1 |      1 | 1/1                                 | 1/1                                      | 1/1                            | 1/1                                        | 1/1                                | 1/1                                     | 1/1                                | 1/1                                | 1/1                                      | 1/1                                         | 1/1                                          | 1/1                                             | 1/1                                 | 1/1                                  | 1/1                              | 1/1                                       | 1/1                                        | 1/1                                 | 1/1                              | 1/1                                    | 1/1                                                   | 1/1                                          | yes        |
| starrockscluster-1-2-1 |      1 | 1/1                                 | 1/1                                      | 1/1                            | 1/1                                        | 1/1                                | 1/1                                     | 1/1                                | 1/1                                | 1/1                                      | 1/1                                         | 1/1                                          | 1/1                                             | 1/1                                 | 1/1                                  | 1/1                              | 1/1                                       | 1/1                                        | 1/1                                 | 1/1                              | 1/1                                    | 1/1                                                   | 1/1                                          | yes        |

Pods that completed each query, out of the pods the phase ran (`completed/pods`). Counted per phase, so a failure in one phase does not change another phase's row. `complete` = every pod completed every active query.

### Latency of Timer Execution [ms]
| Queries                                             |   starrockscluster-1-1-1-1-1 |   starrockscluster-1-2-1-1-1 |
|:----------------------------------------------------|-----------------------------:|-----------------------------:|
| Pricing Summary Report (TPC-H Q1)                   |                       555.49 |                       640.83 |
| Minimum Cost Supplier Query (TPC-H Q2)              |                       340.22 |                       328.96 |
| Shipping Priority (TPC-H Q3)                        |                       561.09 |                       626.74 |
| Order Priority Checking Query (TPC-H Q4)            |                       345.77 |                       333.88 |
| Local Supplier Volume (TPC-H Q5)                    |                       508.21 |                       451.12 |
| Forecasting Revenue Change (TPC-H Q6)               |                       206.62 |                       222.12 |
| Volume Shipping Query (TPC-H Q7)                    |                       406.22 |                       337.42 |
| National Market Share (TPC-H Q8)                    |                       411.67 |                       712.92 |
| Product Type Profit Measure (TPC-H Q9)              |                       736.41 |                       714.21 |
| Returned Item Reporting Query (TPC-H Q10)           |                       585.64 |                       653.55 |
| Important Stock Identification (TPC-H Q11)          |                       357.08 |                       208.34 |
| Shipping Modes and Order Priority (TPC-H Q12)       |                       211.06 |                       276.61 |
| Customer Distribution (TPC-H Q13)                   |                       428.21 |                       534.92 |
| Promotion Effect Query (TPC-H Q14)                  |                       163.20 |                       183.62 |
| Top Supplier Query (TPC-H Q15)                      |                       281.88 |                       168.00 |
| Parts/Supplier Relationship (TPC-H Q16)             |                       519.44 |                       326.11 |
| Small-Quantity-Order Revenue (TPC-H Q17)            |                       219.68 |                       213.60 |
| Large Volume Customer (TPC-H Q18)                   |                       403.01 |                       404.63 |
| Discounted Revenue (TPC-H Q19)                      |                       264.44 |                       209.93 |
| Potential Part Promotion (TPC-H Q20)                |                       197.59 |                       229.76 |
| Suppliers Who Kept Orders Waiting Query (TPC-H Q21) |                       681.36 |                       574.80 |
| Global Sales Opportunity Query (TPC-H Q22)          |                       172.77 |                       148.61 |

### Errors (failed queries)

No errors

### Warnings (result mismatch)

No warnings

### Monitoring

### Loading phase: component fe

| DBMS                     |   CPU [CPUs] |   Max CPU |   Max RAM [Gb] |   Max RAM Cached [Gb] |
|:-------------------------|-------------:|----------:|---------------:|----------------------:|
| starrockscluster-1-1-1-1 |        10.04 |      0.13 |           0.67 |                  0.68 |

### Loading phase: component worker

| DBMS                     |   CPU [CPUs] |   Max CPU |   Max RAM [Gb] |   Max RAM Cached [Gb] |
|:-------------------------|-------------:|----------:|---------------:|----------------------:|
| starrockscluster-1-1-1-1 |       354.30 |      7.60 |           5.51 |                 16.17 |

### Benchmarking phase: component fe

| DBMS                     | CPU [CPUs]   |   Max CPU |   Max RAM [Gb] |   Max RAM Cached [Gb] |
|:-------------------------|:-------------|----------:|---------------:|----------------------:|
| starrockscluster-1-1-1-1 | n/a          |      0.06 |           0.73 |                  0.73 |
| starrockscluster-1-2-1-1 | n/a          |      0.07 |           0.68 |                  0.68 |

### Benchmarking phase: component worker

| DBMS                     | CPU [CPUs]   |   Max CPU |   Max RAM [Gb] |   Max RAM Cached [Gb] |
|:-------------------------|:-------------|----------:|---------------:|----------------------:|
| starrockscluster-1-1-1-1 | n/a          |      0.95 |           9.47 |                 28.99 |
| starrockscluster-1-2-1-1 | n/a          |      0.13 |           0.97 |                  5.52 |

### Application Metrics

#### Loading phase: component worker

| DBMS                     |   Queries [queries/s] |   Failed Queries [count] |   Query Latency, 99th Percentile [ms] |   Rows Read [rows/s] |   Data Read [MiB/s] |
|:-------------------------|----------------------:|-------------------------:|--------------------------------------:|---------------------:|--------------------:|
| starrockscluster-1-1-1-1 |                  0.06 |                     0.00 |                                212.00 |                 0.00 |                0.00 |

#### Benchmarking phase: component worker

| DBMS                     |   Queries [queries/s] |   Failed Queries [count] |   Query Latency, 99th Percentile [ms] |   Rows Read [rows/s] |   Data Read [MiB/s] |
|:-------------------------|----------------------:|-------------------------:|--------------------------------------:|---------------------:|--------------------:|
| starrockscluster-1-1-1-1 |                  0.04 |                     0.00 |                                557.00 |            241789.96 |                6.14 |
| starrockscluster-1-2-1-1 |                  0.02 |                     0.00 |                                 24.00 |           1259224.96 |               26.96 |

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
* TEST passed: Loading phase: component fe contains no 0 or NaN in CPU [CPUs]
* TEST passed: Loading phase: component worker contains no 0 or NaN in CPU [CPUs]
* TEST skipped: Benchmarking phase: component fe contains 0 or NaN in CPU [CPUs] (phase shorter than monitoring scrape interval)
* TEST skipped: Benchmarking phase: component worker contains 0 or NaN in CPU [CPUs] (phase shorter than monitoring scrape interval)
* TEST passed: Monitoring returned data
* TEST passed: All expected metrics present (198 metric files)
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
