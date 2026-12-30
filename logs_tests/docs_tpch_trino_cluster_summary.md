## Show Summary

### Workload
TPC-H Queries SF=10
* Type: tpch
* Duration: 1082s 
* Code: 1798622782
* This includes the reading queries of TPC-H.
* This experiment compares run time and resource consumption of TPC-H queries in different DBMS.
  * TPC-H (SF=10) data is loaded and benchmark is executed.
  * Query ordering is Q1 - Q22.
  * All instances use the same query parameters.
  * Timeout per query is 1800.
  * Data transfer volume per query is also measured.
  * Load durability is relaxed (-xld; restored after the load).
  * Experiment uses bexhoma version 0.15.0.
  * System metrics are monitored by a cluster-wide installation for the SUT.
  * Application metrics are monitored by sidecar containers.
  * Experiment is limited to DBMS ['Trino'].
  * Import is handled by 1 processes (pods).
  * Loading is fixed to cl-worker38.
  * Benchmarking is fixed to cl-worker38.
  * SUT is fixed to cl-worker36.
  * Workers are fixed to cl-worker36, cl-worker37, cl-worker29.
  * Loading is tested with [1] threads, split into [1] pods.
  * Benchmarking is tested with [1] threads, split into [1] pods.
  * Benchmarking is run as [1] times the number of benchmarking pods.
  * Experiment is run 2 times.
  * Maximum DBMS per experiment is 1.
  * Experiment is stopped and removed from the cluster at the first failed test (-ff).
  * Loading of a configuration is aborted when its SUT and loading pods stay idle (below 0.05 CPUs) for 15 minutes.
  * Distributed DBMS uses 3 worker nodes, 0 replicas and 0 shards per node.
  * SUT requests 16 CPU and 64Gi RAM. CPU limit is 16. RAM limit is 64Gi.
  * Object store is ceph.

### Connections
* trino-1-1-1-1-1 uses docker image trinodb/trino:484
  * RAM:2164173156352
  * CPU:INTEL(R) XEON(R) PLATINUM 8570
  * Cores:224
  * host:6.8.0-147-generic
  * node:cl-worker36
  * disk:751800
  * datadisk:878
  * cpu_list:0-223
  * requests_cpu:16
  * requests_memory:64Gi
  * limits_cpu:16
  * limits_memory:64Gi
  * worker 0
    * RAM:1081853997056
    * CPU:Intel(R) Xeon(R) Gold 6438Y+
    * Cores:128
    * host:6.8.0-137-generic
    * node:cl-worker37
    * disk:472129
    * datadisk:878
    * cpu_list:0-127
  * worker 1
    * RAM:1081742733312
    * CPU:AMD EPYC 7502 32-Core Processor
    * Cores:128
    * host:6.8.0-146-generic
    * node:cl-worker29
    * disk:664351
    * datadisk:878
    * cpu_list:0-127
  * worker 2
    * RAM:2164173156352
    * CPU:INTEL(R) XEON(R) PLATINUM 8570
    * Cores:224
    * host:6.8.0-147-generic
    * node:cl-worker36
    * disk:751800
    * datadisk:878
    * cpu_list:0-223
  * resources_total: 64.0 CPU, 256.0 GiB RAM requested in 4 pods
    * worker: 3 x, 48.0 CPU, 192.0 GiB RAM
    * sut: 1 x, 16.0 CPU, 64.0 GiB RAM
  * load_durability: relaxed
  * eval_parameters
    * code:1798622782
    * BEXHOMA_WORKERS:3
* trino-1-2-1-1-1 uses docker image trinodb/trino:484
  * RAM:2164173156352
  * CPU:INTEL(R) XEON(R) PLATINUM 8570
  * Cores:224
  * host:6.8.0-147-generic
  * node:cl-worker36
  * disk:752313
  * datadisk:878
  * cpu_list:0-223
  * requests_cpu:16
  * requests_memory:64Gi
  * limits_cpu:16
  * limits_memory:64Gi
  * worker 0
    * RAM:1081853997056
    * CPU:Intel(R) Xeon(R) Gold 6438Y+
    * Cores:128
    * host:6.8.0-137-generic
    * node:cl-worker37
    * disk:472129
    * datadisk:878
    * cpu_list:0-127
  * worker 1
    * RAM:2164173156352
    * CPU:INTEL(R) XEON(R) PLATINUM 8570
    * Cores:224
    * host:6.8.0-147-generic
    * node:cl-worker36
    * disk:752314
    * datadisk:878
    * cpu_list:0-223
  * worker 2
    * RAM:1081742733312
    * CPU:AMD EPYC 7502 32-Core Processor
    * Cores:128
    * host:6.8.0-146-generic
    * node:cl-worker29
    * disk:664350
    * datadisk:878
    * cpu_list:0-127
  * resources_total: 64.0 CPU, 256.0 GiB RAM requested in 4 pods
    * worker: 3 x, 48.0 CPU, 192.0 GiB RAM
    * sut: 1 x, 16.0 CPU, 64.0 GiB RAM
  * load_durability: relaxed
  * eval_parameters
    * code:1798622782
    * BEXHOMA_WORKERS:3

### Object Storage
* Trino-1-1
  * store: ceph
  * source: claim
  * endpoint: rook-ceph-rgw-object-store.rook-ceph.svc:80
  * region: us-east-1
  * path_style: True
  * bucket: bexhoma-8b4aecf1-426c-4115-a386-bc6988b80343
  * prefix: data
  * pair: 2c05837fe3764c3f
  * reused: False
  * after loading: 128 objects, 2277456108 bytes
* Trino-1-2
  * store: ceph
  * source: claim
  * endpoint: rook-ceph-rgw-object-store.rook-ceph.svc:80
  * region: us-east-1
  * path_style: True
  * bucket: bexhoma-8b4aecf1-426c-4115-a386-bc6988b80343
  * prefix: data
  * pair: 2c05837fe3764c3f
  * reused: True
  * after loading: 128 objects, 2277456108 bytes

### Inherited Loading
* loading skipped, loading times copied from an earlier repetition: Trino-1-2

### Data Parameters of Reused Volumes
* Trino-1: DDL values of the volume: format=parquet, partition_orders=none, partition_lineitem=none, sort_orders=none, sort_lineitem=none
* Trino-1: loading values of the volume: script=Schema, indexing=Checks

### Ingestion
* Trino-1: 8 of 8 units ok

### SUT Container Restarts
* bexhoma-sut-trino-1-1798622782-7fb577776d-phdzj: 0
* bx-w-tr-nvme-ceph-tpch-10-0: 0
* bx-w-tr-nvme-ceph-tpch-10-1: 0
* bx-w-tr-nvme-ceph-tpch-10-2: 0
* bexhoma-sut-trino-1-1798622782-56cf5c8964-dqpm9: 0

### Workflow

#### Actual

* DBMS Trino-1 - Experiment 1 Client 1: tpch (1 pods)
* DBMS Trino-1 - Experiment 2 Client 1: tpch (1 pods)

#### Planned

* DBMS Trino-1 - Experiment 1 Client 1: tpch (1 pods)
* DBMS Trino-1 - Experiment 2 Client 1: tpch (1 pods)

### Loading

#### Per Run

| DBMS      |   experiment_run |   SF |   time_load |   time_preload |   time_generate |   time_ingest |   time_postload |   loading_pods |   threads | tenant_id   | type_tenants   |   num_tenants | vol_tenants   |   Throughput [SF/h] | loading_inherited   |
|:----------|-----------------:|-----:|------------:|---------------:|----------------:|--------------:|----------------:|---------------:|----------:|:------------|:---------------|--------------:|:--------------|--------------------:|:--------------------|
| Trino-1-1 |                1 |   10 |      123.00 |          17.00 |            0.00 |         78.00 |           28.00 |              1 |         0 |             | None           |             0 | False         |              292.68 | False               |
| Trino-1-2 |                2 |   10 |      123.00 |          17.00 |            0.00 |         78.00 |           28.00 |              1 |         0 |             | None           |             0 | False         |              292.68 | True                |

### Benchmarking

#### Phase Factors

| phase       | configuration   |   experiment_run |
|:------------|:----------------|-----------------:|
| trino-1-1-1 | Trino-1         |                1 |
| trino-1-2-1 | Trino-1         |                2 |

One row per phase, with only the setup that differs between phases; everything else is the same for all phases. Columns are named as in the connection parameters: `pods` is the number of benchmarker pods of the phase, `host_requests_*`/`host_limits_*` are the SUT's resources, `arg_*` its DBMS arguments.

#### Per Connection

| connection      | phase       | job           |   experiment_run |   client |   benchmark_run |   child |    SF |   num_of_queries |   num_of_executions |   time [s] |   Geo Times [s] |   Power@Size [~Q/h] |   Throughput@Size |   tenant_id |
|:----------------|:------------|:--------------|-----------------:|---------:|----------------:|--------:|------:|-----------------:|--------------------:|-----------:|----------------:|--------------------:|------------------:|------------:|
| trino-1-1-1-1-1 | trino-1-1-1 | trino-1-1-1-1 |                1 |        1 |               1 |       1 | 10.00 |               22 |                  22 |         67 |            2.69 |           269848.94 |          11820.90 |          -1 |
| trino-1-2-1-1-1 | trino-1-2-1 | trino-1-2-1-1 |                2 |        1 |               1 |       1 | 10.00 |               22 |                  22 |         73 |            2.84 |           194139.86 |          10849.32 |          -1 |

#### Per Phase

| DBMS        | phase       |   experiment_run |   client |   benchmark_run |   pod_count |    SF |   num_of_queries |   num_of_executions |   time [s] |   Geo Times [s] |   Power@Size [~Q/h] |   Throughput@Size |   tenant_id |
|:------------|:------------|-----------------:|---------:|----------------:|------------:|------:|-----------------:|--------------------:|-----------:|----------------:|--------------------:|------------------:|------------:|
| trino-1-1-1 | trino-1-1-1 |                1 |        1 |               1 |           1 | 10.00 |               22 |                  22 |         67 |            2.69 |           269848.94 |          11820.90 |          -1 |
| trino-1-2-1 | trino-1-2-1 |                2 |        1 |               1 |           1 | 10.00 |               22 |                  22 |         73 |            2.84 |           194139.86 |          10849.32 |          -1 |

#### Query Completion per Phase

| phase       |   pods | Pricing Summary Report (TPC-H Q1)   | Minimum Cost Supplier Query (TPC-H Q2)   | Shipping Priority (TPC-H Q3)   | Order Priority Checking Query (TPC-H Q4)   | Local Supplier Volume (TPC-H Q5)   | Forecasting Revenue Change (TPC-H Q6)   | Volume Shipping Query (TPC-H Q7)   | National Market Share (TPC-H Q8)   | Product Type Profit Measure (TPC-H Q9)   | Returned Item Reporting Query (TPC-H Q10)   | Important Stock Identification (TPC-H Q11)   | Shipping Modes and Order Priority (TPC-H Q12)   | Customer Distribution (TPC-H Q13)   | Promotion Effect Query (TPC-H Q14)   | Top Supplier Query (TPC-H Q15)   | Parts/Supplier Relationship (TPC-H Q16)   | Small-Quantity-Order Revenue (TPC-H Q17)   | Large Volume Customer (TPC-H Q18)   | Discounted Revenue (TPC-H Q19)   | Potential Part Promotion (TPC-H Q20)   | Suppliers Who Kept Orders Waiting Query (TPC-H Q21)   | Global Sales Opportunity Query (TPC-H Q22)   | complete   |
|:------------|-------:|:------------------------------------|:-----------------------------------------|:-------------------------------|:-------------------------------------------|:-----------------------------------|:----------------------------------------|:-----------------------------------|:-----------------------------------|:-----------------------------------------|:--------------------------------------------|:---------------------------------------------|:------------------------------------------------|:------------------------------------|:-------------------------------------|:---------------------------------|:------------------------------------------|:-------------------------------------------|:------------------------------------|:---------------------------------|:---------------------------------------|:------------------------------------------------------|:---------------------------------------------|:-----------|
| trino-1-1-1 |      1 | 1/1                                 | 1/1                                      | 1/1                            | 1/1                                        | 1/1                                | 1/1                                     | 1/1                                | 1/1                                | 1/1                                      | 1/1                                         | 1/1                                          | 1/1                                             | 1/1                                 | 1/1                                  | 1/1                              | 1/1                                       | 1/1                                        | 1/1                                 | 1/1                              | 1/1                                    | 1/1                                                   | 1/1                                          | yes        |
| trino-1-2-1 |      1 | 1/1                                 | 1/1                                      | 1/1                            | 1/1                                        | 1/1                                | 1/1                                     | 1/1                                | 1/1                                | 1/1                                      | 1/1                                         | 1/1                                          | 1/1                                             | 1/1                                 | 1/1                                  | 1/1                              | 1/1                                       | 1/1                                        | 1/1                                 | 1/1                              | 1/1                                    | 1/1                                                   | 1/1                                          | yes        |

Pods that completed each query, out of the pods the phase ran (`completed/pods`). Counted per phase, so a failure in one phase does not change another phase's row. `complete` = every pod completed every active query.

### Latency of Timer Execution [ms]
| Queries                                             |   trino-1-1-1-1-1 |   trino-1-2-1-1-1 |
|:----------------------------------------------------|------------------:|------------------:|
| Pricing Summary Report (TPC-H Q1)                   |            356.34 |           1793.18 |
| Minimum Cost Supplier Query (TPC-H Q2)              |            244.05 |           1719.70 |
| Shipping Priority (TPC-H Q3)                        |            109.18 |            549.88 |
| Order Priority Checking Query (TPC-H Q4)            |             98.33 |            157.74 |
| Local Supplier Volume (TPC-H Q5)                    |            162.53 |            189.39 |
| Forecasting Revenue Change (TPC-H Q6)               |             68.23 |             79.10 |
| Volume Shipping Query (TPC-H Q7)                    |            153.65 |            236.09 |
| National Market Share (TPC-H Q8)                    |            226.40 |            627.26 |
| Product Type Profit Measure (TPC-H Q9)              |            116.43 |            159.65 |
| Returned Item Reporting Query (TPC-H Q10)           |            104.70 |            128.13 |
| Important Stock Identification (TPC-H Q11)          |            147.54 |            163.16 |
| Shipping Modes and Order Priority (TPC-H Q12)       |            105.95 |            159.93 |
| Customer Distribution (TPC-H Q13)                   |             65.37 |             75.50 |
| Promotion Effect Query (TPC-H Q14)                  |             92.54 |            161.87 |
| Top Supplier Query (TPC-H Q15)                      |             94.26 |            101.92 |
| Parts/Supplier Relationship (TPC-H Q16)             |            120.01 |            142.13 |
| Small-Quantity-Order Revenue (TPC-H Q17)            |             86.27 |             86.70 |
| Large Volume Customer (TPC-H Q18)                   |            265.74 |             87.49 |
| Discounted Revenue (TPC-H Q19)                      |             77.93 |             80.24 |
| Potential Part Promotion (TPC-H Q20)                |            247.35 |            149.74 |
| Suppliers Who Kept Orders Waiting Query (TPC-H Q21) |            197.87 |            140.57 |
| Global Sales Opportunity Query (TPC-H Q22)          |            138.22 |            110.62 |

### Errors (failed queries)

No errors

### Warnings (result mismatch)

No warnings

### Monitoring

### Loading phase: SUT deployment

| DBMS          |   CPU [CPUs] |   Max CPU |   Max RAM [Gb] |   Max RAM Cached [Gb] |
|:--------------|-------------:|----------:|---------------:|----------------------:|
| trino-1-1-1-1 |        36.34 |      0.46 |           1.47 |                  1.47 |

### Loading phase: component worker

| DBMS          |   CPU [CPUs] |   Max CPU |   Max RAM [Gb] |   Max RAM Cached [Gb] |
|:--------------|-------------:|----------:|---------------:|----------------------:|
| trino-1-1-1-1 |       889.98 |     16.92 |          43.93 |                 43.95 |

### Benchmarking phase: SUT deployment

| DBMS          |   CPU [CPUs] |   Max CPU |   Max RAM [Gb] |   Max RAM Cached [Gb] |
|:--------------|-------------:|----------:|---------------:|----------------------:|
| trino-1-1-1-1 |        27.20 |      0.48 |           1.83 |                  1.83 |
| trino-1-2-1-1 |        33.70 |      0.70 |           1.54 |                  1.55 |

### Benchmarking phase: component worker

| DBMS          |   CPU [CPUs] |   Max CPU |   Max RAM [Gb] |   Max RAM Cached [Gb] |
|:--------------|-------------:|----------:|---------------:|----------------------:|
| trino-1-1-1-1 |       856.95 |     15.03 |          43.99 |                 44.00 |
| trino-1-2-1-1 |       760.75 |     14.64 |          49.01 |                 49.02 |

### Object Storage I/O: Loading phase: SUT deployment

| DBMS          |   Network Rx [MiB] |   Network Tx [MiB] |   Filesystem Read [MiB] |   Filesystem Write [MiB] |
|:--------------|-------------------:|-------------------:|------------------------:|-------------------------:|
| trino-1-1-1-1 |              16.78 |               3.97 |                    0.00 |                     1.05 |

### Object Storage I/O: Loading phase: component worker

| DBMS          |   Network Rx [MiB] |   Network Tx [MiB] |   Filesystem Read [MiB] |   Filesystem Write [MiB] |
|:--------------|-------------------:|-------------------:|------------------------:|-------------------------:|
| trino-1-1-1-1 |            6960.66 |            9155.65 |                    0.00 |                     5.51 |

### Object Storage I/O: Benchmarking phase: SUT deployment

| DBMS          |   Network Rx [MiB] |   Network Tx [MiB] |   Filesystem Read [MiB] |   Filesystem Write [MiB] |
|:--------------|-------------------:|-------------------:|------------------------:|-------------------------:|
| trino-1-1-1-1 |             106.68 |              34.64 |                    0.00 |                     0.33 |
| trino-1-2-1-1 |             102.24 |              31.34 |                    0.00 |                     0.36 |

### Object Storage I/O: Benchmarking phase: component worker

| DBMS          |   Network Rx [MiB] |   Network Tx [MiB] |   Filesystem Read [MiB] |   Filesystem Write [MiB] |
|:--------------|-------------------:|-------------------:|------------------------:|-------------------------:|
| trino-1-1-1-1 |           10408.11 |            2112.00 |                    0.00 |                     3.71 |
| trino-1-2-1-1 |            8250.79 |            1398.56 |                    0.00 |                     4.16 |

### Application Metrics

#### Loading phase: SUT deployment

| DBMS          |   Queries [queries/s] |   Running Queries [count] |   Queued Queries [count] |   Failed Queries [count] |   Queries Killed for Memory [count] |
|:--------------|----------------------:|--------------------------:|-------------------------:|-------------------------:|------------------------------------:|
| trino-1-1-1-1 |                  0.13 |                      1.00 |                     0.00 |                     0.00 |                                0.00 |

#### Benchmarking phase: SUT deployment

| DBMS          |   Queries [queries/s] |   Running Queries [count] |   Queued Queries [count] |   Failed Queries [count] |   Queries Killed for Memory [count] |
|:--------------|----------------------:|--------------------------:|-------------------------:|-------------------------:|------------------------------------:|
| trino-1-1-1-1 |                  0.17 |                      1.00 |                     0.00 |                     0.00 |                                0.00 |
| trino-1-2-1-1 |                  0.13 |                      1.00 |                     0.00 |                     0.00 |                                0.00 |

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
* TEST passed: All expected metrics present (237 metric files)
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
