## Show Summary

### Workload
TPC-H Queries SF=10
* Type: tpch
* Duration: 1843s 
* Code: 1798886174
* This includes the reading queries of TPC-H.
* This experiment compares run time and resource consumption of TPC-H queries in different DBMS.
  * TPC-H (SF=10) data is loaded and benchmark is executed.
  * Query ordering is Q1 - Q22.
  * All instances use the same query parameters.
  * Timeout per query is 1800.
  * TiDB uses 1 SUT replica(s) and 3 PD node(s).
  * TiDB uses 3 TiFlash node(s).
  * EXPLAIN statements are run and stored in the protocol after the first run of each query.
  * Import sets indexes, constraints, statistics recomputation after loading.
  * Load durability is relaxed (-xld; restored after the load).
  * Experiment uses bexhoma version 0.15.0.
  * System metrics are monitored by a cluster-wide installation for the SUT.
  * Application metrics are monitored by sidecar containers.
  * Experiment is limited to DBMS ['TiDB'].
  * Import is handled by 8 processes (pods).
  * Loading is fixed to cl-worker23.
  * Benchmarking is fixed to cl-worker23.
  * SUT is fixed to cl-worker28.
  * Workers are fixed to cl-worker27, cl-worker28.
  * Database is persisted to disk of type nvme and size 100Gi. Persistent storage is removed at experiment start.
  * Loading is tested with [1] threads, split into [8] pods.
  * Benchmarking is tested with [1] threads, split into [1] pods.
  * Benchmarking is run as [1] times the number of benchmarking pods.
  * Experiment is run 2 times.
  * Maximum DBMS across the whole cluster is 10.
  * Experiment is stopped and removed from the cluster at the first failed test (-ff).
  * Experiment is aborted when a SUT stays pending for 60 minutes.
  * Loading of a configuration is aborted when its SUT and loading pods stay idle (below 0.05 CPUs) for 15 minutes.
  * Distributed DBMS uses 3 worker nodes, 3 replicas and 0 shards per node.
  * SUT requests 16 CPU and 64Gi RAM. CPU limit is 16. RAM limit is 64Gi.

### Connections
* tidb-1-1-1-1-1 uses docker image pingcap/tidb:v8.5.8
  * RAM:1077382627328
  * CPU:AMD EPYC 7742 64-Core Processor
  * Cores:256
  * host:6.8.0-1060-nvidia
  * node:cl-worker28
  * disk:282151
  * cpu_list:0-255
  * requests_cpu:16
  * requests_memory:64Gi
  * limits_cpu:16
  * limits_memory:64Gi
  * pd 0
    * RAM:1077382627328
    * CPU:AMD EPYC 7742 64-Core Processor
    * Cores:256
    * host:6.8.0-1060-nvidia
    * node:cl-worker28
    * disk:282151
    * datadisk:123
    * volume_size:9.8G
    * volume_used:123M
    * cpu_list:0-255
  * pd 1
    * RAM:1077382627328
    * CPU:AMD EPYC 7742 64-Core Processor
    * Cores:256
    * host:6.8.0-1060-nvidia
    * node:cl-worker28
    * disk:282151
    * datadisk:123
    * volume_size:9.8G
    * volume_used:123M
    * cpu_list:0-255
  * pd 2
    * RAM:1077381263360
    * CPU:AMD EPYC 7742 64-Core Processor
    * Cores:256
    * host:6.8.0-137-generic
    * node:cl-worker27
    * disk:563831
    * datadisk:123
    * volume_size:9.8G
    * volume_used:123M
    * cpu_list:0-255
  * tikv 0
    * RAM:1077381263360
    * CPU:AMD EPYC 7742 64-Core Processor
    * Cores:256
    * host:6.8.0-137-generic
    * node:cl-worker27
    * disk:563831
    * datadisk:18288
    * volume_size:98G
    * volume_used:18G
    * cpu_list:0-255
  * tikv 1
    * RAM:1077382627328
    * CPU:AMD EPYC 7742 64-Core Processor
    * Cores:256
    * host:6.8.0-1060-nvidia
    * node:cl-worker28
    * disk:282151
    * datadisk:18245
    * volume_size:98G
    * volume_used:18G
    * cpu_list:0-255
  * tikv 2
    * RAM:1077381263360
    * CPU:AMD EPYC 7742 64-Core Processor
    * Cores:256
    * host:6.8.0-137-generic
    * node:cl-worker27
    * disk:563831
    * datadisk:17976
    * volume_size:98G
    * volume_used:18G
    * cpu_list:0-255
  * tiflash 0
    * RAM:1077382627328
    * CPU:AMD EPYC 7742 64-Core Processor
    * Cores:256
    * host:6.8.0-1060-nvidia
    * node:cl-worker28
    * disk:282151
    * datadisk:7461
    * volume_size:98G
    * volume_used:7.3G
    * cpu_list:0-255
  * tiflash 1
    * RAM:1077382627328
    * CPU:AMD EPYC 7742 64-Core Processor
    * Cores:256
    * host:6.8.0-1060-nvidia
    * node:cl-worker28
    * disk:282151
    * datadisk:8422
    * volume_size:98G
    * volume_used:8.3G
    * cpu_list:0-255
  * tiflash 2
    * RAM:1077381263360
    * CPU:AMD EPYC 7742 64-Core Processor
    * Cores:256
    * host:6.8.0-137-generic
    * node:cl-worker27
    * disk:563831
    * datadisk:7379
    * volume_size:98G
    * volume_used:7.3G
    * cpu_list:0-255
  * resources_total: 112.75 CPU, 449.5 GiB RAM requested in 10 pods
    * pd: 3 x, 0.75 CPU, 1.5 GiB RAM
    * tikv: 3 x, 48.0 CPU, 192.0 GiB RAM
    * tiflash: 3 x, 48.0 CPU, 192.0 GiB RAM
    * sut: 1 x, 16.0 CPU, 64.0 GiB RAM
  * load_durability: relaxed
  * eval_parameters
    * code:1798886174
    * BEXHOMA_REPLICAS:3
    * BEXHOMA_WORKERS:3
    * BEXHOMA_TIFLASH_NODES:3
* tidb-1-2-1-1-1 uses docker image pingcap/tidb:v8.5.8
  * RAM:1077382627328
  * CPU:AMD EPYC 7742 64-Core Processor
  * Cores:256
  * host:6.8.0-1060-nvidia
  * node:cl-worker28
  * disk:282338
  * cpu_list:0-255
  * requests_cpu:16
  * requests_memory:64Gi
  * limits_cpu:16
  * limits_memory:64Gi
  * pd 0
    * RAM:1077382627328
    * CPU:AMD EPYC 7742 64-Core Processor
    * Cores:256
    * host:6.8.0-1060-nvidia
    * node:cl-worker28
    * disk:282338
    * datadisk:123
    * volume_size:9.8G
    * volume_used:123M
    * cpu_list:0-255
  * pd 1
    * RAM:1077381263360
    * CPU:AMD EPYC 7742 64-Core Processor
    * Cores:256
    * host:6.8.0-137-generic
    * node:cl-worker27
    * disk:563806
    * datadisk:123
    * volume_size:9.8G
    * volume_used:123M
    * cpu_list:0-255
  * pd 2
    * RAM:1077382627328
    * CPU:AMD EPYC 7742 64-Core Processor
    * Cores:256
    * host:6.8.0-1060-nvidia
    * node:cl-worker28
    * disk:282338
    * datadisk:123
    * volume_size:9.8G
    * volume_used:123M
    * cpu_list:0-255
  * tikv 0
    * RAM:1077382627328
    * CPU:AMD EPYC 7742 64-Core Processor
    * Cores:256
    * host:6.8.0-1060-nvidia
    * node:cl-worker28
    * disk:282338
    * datadisk:17672
    * volume_size:98G
    * volume_used:18G
    * cpu_list:0-255
  * tikv 1
    * RAM:1077382627328
    * CPU:AMD EPYC 7742 64-Core Processor
    * Cores:256
    * host:6.8.0-1060-nvidia
    * node:cl-worker28
    * disk:282338
    * datadisk:17639
    * volume_size:98G
    * volume_used:18G
    * cpu_list:0-255
  * tikv 2
    * RAM:1077381263360
    * CPU:AMD EPYC 7742 64-Core Processor
    * Cores:256
    * host:6.8.0-137-generic
    * node:cl-worker27
    * disk:563807
    * datadisk:17326
    * volume_size:98G
    * volume_used:17G
    * cpu_list:0-255
  * tiflash 0
    * RAM:1077381263360
    * CPU:AMD EPYC 7742 64-Core Processor
    * Cores:256
    * host:6.8.0-137-generic
    * node:cl-worker27
    * disk:563807
    * datadisk:7587
    * volume_size:98G
    * volume_used:7.5G
    * cpu_list:0-255
  * tiflash 1
    * RAM:1077381263360
    * CPU:AMD EPYC 7742 64-Core Processor
    * Cores:256
    * host:6.8.0-137-generic
    * node:cl-worker27
    * disk:563807
    * datadisk:9181
    * volume_size:98G
    * volume_used:9.0G
    * cpu_list:0-255
  * tiflash 2
    * RAM:1077382627328
    * CPU:AMD EPYC 7742 64-Core Processor
    * Cores:256
    * host:6.8.0-1060-nvidia
    * node:cl-worker28
    * disk:282338
    * datadisk:7741
    * volume_size:98G
    * volume_used:7.6G
    * cpu_list:0-255
  * resources_total: 112.75 CPU, 449.5 GiB RAM requested in 10 pods
    * pd: 3 x, 0.75 CPU, 1.5 GiB RAM
    * tikv: 3 x, 48.0 CPU, 192.0 GiB RAM
    * tiflash: 3 x, 48.0 CPU, 192.0 GiB RAM
    * sut: 1 x, 16.0 CPU, 64.0 GiB RAM
  * load_durability: relaxed
  * eval_parameters
    * code:1798886174
    * BEXHOMA_REPLICAS:3
    * BEXHOMA_WORKERS:3
    * BEXHOMA_TIFLASH_NODES:3
    * ddl_num_worker_replicas:3

### Inherited Loading
* loading skipped, loading times copied from an earlier repetition: TiDB-1-2

### Data Parameters of Reused Volumes
* TiDB-1: DDL values of the volume: num_worker_replicas=3, tiflash_replica=1
* TiDB-1: loading values of the volume: script=Schema, indexing=Index_and_Constraints_and_Statistics

### Ingestion
* TiDB-1: 50 of 50 units ok

### SUT Container Restarts
* bexhoma-sut-tidb-1-1798886174-6777545896-6xh7k: 0
* bx-pd-ti-nvme-tpch-10-0: 0
* bx-pd-ti-nvme-tpch-10-1: 0
* bx-pd-ti-nvme-tpch-10-2: 0
* bx-tikv-ti-nvme-tpch-10-0: 0
* bx-tikv-ti-nvme-tpch-10-1: 0
* bx-tikv-ti-nvme-tpch-10-2: 0
* bx-tiflash-ti-nvme-tpch-10-0: 0
* bx-tiflash-ti-nvme-tpch-10-1: 0
* bx-tiflash-ti-nvme-tpch-10-2: 0
* bexhoma-sut-tidb-1-1798886174-6996447d48-ks8s7: 0

### Workflow

#### Actual

* DBMS TiDB-1 - Experiment 1 Client 1: tpch (1 pods)
* DBMS TiDB-1 - Experiment 2 Client 1: tpch (1 pods)

#### Planned

* DBMS TiDB-1 - Experiment 1 Client 1: tpch (1 pods)
* DBMS TiDB-1 - Experiment 2 Client 1: tpch (1 pods)

### Loading

#### Per Run

| DBMS     |   experiment_run |   SF |   time_load |   time_preload |   time_generate |   time_ingest |   time_postload |   loading_pods |   threads | tenant_id   | type_tenants   |   num_tenants | vol_tenants   |   Throughput [SF/h] | loading_inherited   |
|:---------|-----------------:|-----:|------------:|---------------:|----------------:|--------------:|----------------:|---------------:|----------:|:------------|:---------------|--------------:|:--------------|--------------------:|:--------------------|
| TiDB-1-1 |                1 |   10 |      760.00 |           8.00 |           19.00 |        464.00 |          269.00 |              8 |         0 |             | None           |             0 | False         |               47.37 | False               |
| TiDB-1-2 |                2 |   10 |      760.00 |           8.00 |           19.00 |        464.00 |          269.00 |              8 |         0 |             | None           |             0 | False         |               47.37 | True                |

### Benchmarking

#### Phase Factors

| phase      | configuration   |   experiment_run |   ddl_num_worker_replicas |
|:-----------|:----------------|-----------------:|--------------------------:|
| tidb-1-1-1 | TiDB-1          |                1 |                       nan |
| tidb-1-2-1 | TiDB-1          |                2 |                         3 |

One row per phase, with only the setup that differs between phases; everything else is the same for all phases. Columns are named as in the connection parameters: `pods` is the number of benchmarker pods of the phase, `host_requests_*`/`host_limits_*` are the SUT's resources, `arg_*` its DBMS arguments, `ddl_*` its DDL parameters (`-xddl`), `data_source` where its queries read their data from.

#### Per Connection

| connection     | phase      | job          |   experiment_run |   client |   benchmark_run |   child |    SF |   num_of_queries |   num_of_executions |   time [s] |   Geo Times [s] |   Power@Size [~Q/h] |   Throughput@Size |   tenant_id |
|:---------------|:-----------|:-------------|-----------------:|---------:|----------------:|--------:|------:|-----------------:|--------------------:|-----------:|----------------:|--------------------:|------------------:|------------:|
| tidb-1-1-1-1-1 | tidb-1-1-1 | tidb-1-1-1-1 |                1 |        1 |               1 |       1 | 10.00 |               22 |                  22 |         12 |            0.33 |           109693.94 |          66000.00 |          -1 |
| tidb-1-2-1-1-1 | tidb-1-2-1 | tidb-1-2-1-1 |                2 |        1 |               1 |       1 | 10.00 |               22 |                  22 |         18 |            0.42 |            85078.14 |          44000.00 |          -1 |

#### Per Phase

| DBMS       | phase      |   experiment_run |   client |   benchmark_run |   pod_count |    SF |   num_of_queries |   num_of_executions |   time [s] |   Geo Times [s] |   Power@Size [~Q/h] |   Throughput@Size |   tenant_id |
|:-----------|:-----------|-----------------:|---------:|----------------:|------------:|------:|-----------------:|--------------------:|-----------:|----------------:|--------------------:|------------------:|------------:|
| tidb-1-1-1 | tidb-1-1-1 |                1 |        1 |               1 |           1 | 10.00 |               22 |                  22 |         12 |            0.33 |           109693.94 |          66000.00 |          -1 |
| tidb-1-2-1 | tidb-1-2-1 |                2 |        1 |               1 |           1 | 10.00 |               22 |                  22 |         18 |            0.42 |            85078.14 |          44000.00 |          -1 |

#### Query Completion per Phase

| phase      |   pods | Pricing Summary Report (TPC-H Q1)   | Minimum Cost Supplier Query (TPC-H Q2)   | Shipping Priority (TPC-H Q3)   | Order Priority Checking Query (TPC-H Q4)   | Local Supplier Volume (TPC-H Q5)   | Forecasting Revenue Change (TPC-H Q6)   | Volume Shipping Query (TPC-H Q7)   | National Market Share (TPC-H Q8)   | Product Type Profit Measure (TPC-H Q9)   | Returned Item Reporting Query (TPC-H Q10)   | Important Stock Identification (TPC-H Q11)   | Shipping Modes and Order Priority (TPC-H Q12)   | Customer Distribution (TPC-H Q13)   | Promotion Effect Query (TPC-H Q14)   | Top Supplier Query (TPC-H Q15)   | Parts/Supplier Relationship (TPC-H Q16)   | Small-Quantity-Order Revenue (TPC-H Q17)   | Large Volume Customer (TPC-H Q18)   | Discounted Revenue (TPC-H Q19)   | Potential Part Promotion (TPC-H Q20)   | Suppliers Who Kept Orders Waiting Query (TPC-H Q21)   | Global Sales Opportunity Query (TPC-H Q22)   | complete   |
|:-----------|-------:|:------------------------------------|:-----------------------------------------|:-------------------------------|:-------------------------------------------|:-----------------------------------|:----------------------------------------|:-----------------------------------|:-----------------------------------|:-----------------------------------------|:--------------------------------------------|:---------------------------------------------|:------------------------------------------------|:------------------------------------|:-------------------------------------|:---------------------------------|:------------------------------------------|:-------------------------------------------|:------------------------------------|:---------------------------------|:---------------------------------------|:------------------------------------------------------|:---------------------------------------------|:-----------|
| tidb-1-1-1 |      1 | 1/1                                 | 1/1                                      | 1/1                            | 1/1                                        | 1/1                                | 1/1                                     | 1/1                                | 1/1                                | 1/1                                      | 1/1                                         | 1/1                                          | 1/1                                             | 1/1                                 | 1/1                                  | 1/1                              | 1/1                                       | 1/1                                        | 1/1                                 | 1/1                              | 1/1                                    | 1/1                                                   | 1/1                                          | yes        |
| tidb-1-2-1 |      1 | 1/1                                 | 1/1                                      | 1/1                            | 1/1                                        | 1/1                                | 1/1                                     | 1/1                                | 1/1                                | 1/1                                      | 1/1                                         | 1/1                                          | 1/1                                             | 1/1                                 | 1/1                                  | 1/1                              | 1/1                                       | 1/1                                        | 1/1                                 | 1/1                              | 1/1                                    | 1/1                                                   | 1/1                                          | yes        |

Pods that completed each query, out of the pods the phase ran (`completed/pods`). Counted per phase, so a failure in one phase does not change another phase's row. `complete` = every pod completed every active query.

### Latency of Timer Execution [ms]
| Queries                                             |   tidb-1-1-1-1-1 |   tidb-1-2-1-1-1 |
|:----------------------------------------------------|-----------------:|-----------------:|
| Pricing Summary Report (TPC-H Q1)                   |           702.60 |           614.91 |
| Minimum Cost Supplier Query (TPC-H Q2)              |           145.33 |           191.89 |
| Shipping Priority (TPC-H Q3)                        |           302.29 |           434.70 |
| Order Priority Checking Query (TPC-H Q4)            |          1203.72 |          6196.60 |
| Local Supplier Volume (TPC-H Q5)                    |           450.76 |           550.02 |
| Forecasting Revenue Change (TPC-H Q6)               |            76.95 |            97.98 |
| Volume Shipping Query (TPC-H Q7)                    |           208.37 |           257.49 |
| National Market Share (TPC-H Q8)                    |           351.84 |           407.04 |
| Product Type Profit Measure (TPC-H Q9)              |           777.73 |           792.34 |
| Returned Item Reporting Query (TPC-H Q10)           |           402.50 |           551.46 |
| Important Stock Identification (TPC-H Q11)          |           640.46 |          1386.09 |
| Shipping Modes and Order Priority (TPC-H Q12)       |           189.61 |           215.88 |
| Customer Distribution (TPC-H Q13)                   |           349.97 |           363.20 |
| Promotion Effect Query (TPC-H Q14)                  |           125.16 |           136.36 |
| Top Supplier Query (TPC-H Q15)                      |           128.60 |           140.33 |
| Parts/Supplier Relationship (TPC-H Q16)             |           229.21 |           259.14 |
| Small-Quantity-Order Revenue (TPC-H Q17)            |           407.04 |           688.62 |
| Large Volume Customer (TPC-H Q18)                   |           566.02 |           643.63 |
| Discounted Revenue (TPC-H Q19)                      |           226.59 |           251.00 |
| Potential Part Promotion (TPC-H Q20)                |          1333.18 |          1754.64 |
| Suppliers Who Kept Orders Waiting Query (TPC-H Q21) |           532.22 |           576.85 |
| Global Sales Opportunity Query (TPC-H Q22)          |           131.73 |           127.36 |

### Errors (failed queries)

No errors

### Warnings (result mismatch)

No warnings

### Storage Engines (query plans)

| Queries                                             | tidb-1-1-1-1-1   | tidb-1-2-1-1-1   |
|:----------------------------------------------------|:-----------------|:-----------------|
| Pricing Summary Report (TPC-H Q1)                   | TiFlash          | TiFlash          |
| Minimum Cost Supplier Query (TPC-H Q2)              | TiFlash          | TiFlash          |
| Shipping Priority (TPC-H Q3)                        | TiFlash          | TiFlash          |
| Order Priority Checking Query (TPC-H Q4)            | TiFlash, TiKV    | TiFlash, TiKV    |
| Local Supplier Volume (TPC-H Q5)                    | TiFlash          | TiFlash          |
| Forecasting Revenue Change (TPC-H Q6)               | TiFlash          | TiFlash          |
| Volume Shipping Query (TPC-H Q7)                    | TiFlash          | TiFlash          |
| National Market Share (TPC-H Q8)                    | TiFlash          | TiFlash          |
| Product Type Profit Measure (TPC-H Q9)              | TiFlash          | TiFlash          |
| Returned Item Reporting Query (TPC-H Q10)           | TiFlash          | TiFlash          |
| Important Stock Identification (TPC-H Q11)          | TiFlash          | TiFlash          |
| Shipping Modes and Order Priority (TPC-H Q12)       | TiFlash          | TiFlash          |
| Customer Distribution (TPC-H Q13)                   | TiFlash          | TiFlash          |
| Promotion Effect Query (TPC-H Q14)                  | TiFlash          | TiFlash          |
| Top Supplier Query (TPC-H Q15)                      | TiFlash, TiKV    | TiFlash, TiKV    |
| Parts/Supplier Relationship (TPC-H Q16)             | TiFlash          | TiFlash          |
| Small-Quantity-Order Revenue (TPC-H Q17)            | TiFlash, TiKV    | TiFlash, TiKV    |
| Large Volume Customer (TPC-H Q18)                   | TiFlash          | TiFlash          |
| Discounted Revenue (TPC-H Q19)                      | TiFlash          | TiFlash          |
| Potential Part Promotion (TPC-H Q20)                | TiFlash, TiKV    | TiFlash, TiKV    |
| Suppliers Who Kept Orders Waiting Query (TPC-H Q21) | TiFlash          | TiFlash          |
| Global Sales Opportunity Query (TPC-H Q22)          | TiFlash          | TiFlash          |

The engines a query reads its tables from, by the plan of its first run (`-xse`).

### Monitoring

### Loading phase: SUT deployment

| DBMS         |   CPU [CPUs] |   Max CPU |   Max RAM [Gb] |   Max RAM Cached [Gb] |
|:-------------|-------------:|----------:|---------------:|----------------------:|
| tidb-1-1-1-1 |      2887.80 |      7.24 |          10.72 |                 11.03 |

### Loading phase: component pd

| DBMS         |   CPU [CPUs] |   Max CPU |   Max RAM [Gb] |   Max RAM Cached [Gb] |
|:-------------|-------------:|----------:|---------------:|----------------------:|
| tidb-1-1-1-1 |       132.74 |      0.19 |           0.21 |                  0.21 |

### Loading phase: component tikv

| DBMS         |   CPU [CPUs] |   Max CPU |   Max RAM [Gb] |   Max RAM Cached [Gb] |
|:-------------|-------------:|----------:|---------------:|----------------------:|
| tidb-1-1-1-1 |     10261.09 |     22.71 |          50.55 |                 83.86 |

### Loading phase: component tiflash

| DBMS         |   CPU [CPUs] |   Max CPU |   Max RAM [Gb] |   Max RAM Cached [Gb] |
|:-------------|-------------:|----------:|---------------:|----------------------:|
| tidb-1-1-1-1 |      1958.54 |      4.73 |           6.49 |                 31.84 |

### Benchmarking phase: SUT deployment

| DBMS         | CPU [CPUs]   |   Max CPU |   Max RAM [Gb] |   Max RAM Cached [Gb] |
|:-------------|:-------------|----------:|---------------:|----------------------:|
| tidb-1-1-1-1 | n/a          |      0.08 |           7.39 |                  7.52 |
| tidb-1-2-1-1 | n/a          |      0.20 |           0.67 |                  0.81 |

### Benchmarking phase: component pd

| DBMS         | CPU [CPUs]   |   Max CPU |   Max RAM [Gb] |   Max RAM Cached [Gb] |
|:-------------|:-------------|----------:|---------------:|----------------------:|
| tidb-1-1-1-1 | n/a          |      0.13 |           0.21 |                  0.21 |
| tidb-1-2-1-1 | n/a          |      0.14 |           0.20 |                  0.21 |

### Benchmarking phase: component tikv

| DBMS         | CPU [CPUs]   |   Max CPU |   Max RAM [Gb] |   Max RAM Cached [Gb] |
|:-------------|:-------------|----------:|---------------:|----------------------:|
| tidb-1-1-1-1 | n/a          |      0.14 |          50.42 |                 83.73 |
| tidb-1-2-1-1 | n/a          |      0.94 |           7.14 |                 11.94 |

### Benchmarking phase: component tiflash

| DBMS         | CPU [CPUs]   |   Max CPU |   Max RAM [Gb] |   Max RAM Cached [Gb] |
|:-------------|:-------------|----------:|---------------:|----------------------:|
| tidb-1-1-1-1 | n/a          |      2.63 |           6.09 |                 20.07 |
| tidb-1-2-1-1 | n/a          |      1.45 |           4.87 |                 14.46 |

### Missing Monitoring Metrics
* PD Leader Balance Actions [count] for connection tidb-1-1-1-1 (bexhoma-metrics-tidb-1-1-1-1-pdbenchmarking.log, expected: series exists only while non-zero)
* PD Leader Balance Actions [count] for connection tidb-1-1-1-1 (bexhoma-metrics-tidb-1-1-1-1-pdloading.log, expected: series exists only while non-zero)
* TiDB SQL Statement Throughput [ops/s] for connection tidb-1-2-1-1 (bexhoma-metrics-tidb-1-2-1-1-benchmarking.log, expected: phase shorter than scrape interval)
* PD Leader Balance Actions [count] for connection tidb-1-2-1-1 (bexhoma-metrics-tidb-1-2-1-1-pdbenchmarking.log, expected: series exists only while non-zero)

### Application Metrics

#### Loading phase: SUT deployment

| DBMS         |   TiDB SQL Statement Throughput [ops/s] |   TiDB Avg Query Duration since Start [ms] |
|:-------------|----------------------------------------:|-------------------------------------------:|
| tidb-1-1-1-1 |                                    1.29 |                                    1219.78 |

#### Loading phase: component pd

| DBMS         |   PD Cluster Leader Count |   PD Leader Balance Actions [count] |
|:-------------|--------------------------:|------------------------------------:|
| tidb-1-1-1-1 |                    275.00 |                                0.00 |

#### Loading phase: component tikv

| DBMS         |   TiKV Store Size Used [GiB] |   TiKV Store Used [%] |   TiKV Compaction Time Median, Max over Instances [s] |   TiKV Compaction Flow [GiB] |   TiKV Compaction Pending [GiB] |
|:-------------|-----------------------------:|----------------------:|------------------------------------------------------:|-----------------------------:|--------------------------------:|
| tidb-1-1-1-1 |                        46.88 |                 15.97 |                                                  1.29 |                       737.07 |                            6.94 |

#### Loading phase: component tiflash

| DBMS         |   TiFlash Store Size Used [GiB] |   TiFlash Coprocessor and MPP Requests [count] |   TiFlash Table Scans [count] |   TiFlash Memory Tracked [GiB] |   TiFlash Wait for Raft Index [s] |
|:-------------|--------------------------------:|-----------------------------------------------:|------------------------------:|-------------------------------:|----------------------------------:|
| tidb-1-1-1-1 |                           23.12 |                                           1.00 |                          1.00 |                           1.47 |                              0.00 |

#### Benchmarking phase: SUT deployment

| DBMS         |   TiDB SQL Statement Throughput [ops/s] |   TiDB Avg Query Duration since Start [ms] |
|:-------------|----------------------------------------:|-------------------------------------------:|
| tidb-1-1-1-1 |                                    0.10 |                                     706.90 |
| tidb-1-2-1-1 |                                  nan    |                                      10.94 |

#### Benchmarking phase: component pd

| DBMS         |   PD Cluster Leader Count |   PD Leader Balance Actions [count] |
|:-------------|--------------------------:|------------------------------------:|
| tidb-1-1-1-1 |                    275.00 |                                0.00 |
| tidb-1-2-1-1 |                    188.00 |                                0.00 |

#### Benchmarking phase: component tikv

| DBMS         |   TiKV Store Size Used [GiB] |   TiKV Store Used [%] |   TiKV Compaction Time Median, Max over Instances [s] |   TiKV Compaction Flow [GiB] |   TiKV Compaction Pending [GiB] |
|:-------------|-----------------------------:|----------------------:|------------------------------------------------------:|-----------------------------:|--------------------------------:|
| tidb-1-1-1-1 |                        37.77 |                 12.87 |                                                  0.00 |                         0.00 |                            0.00 |
| tidb-1-2-1-1 |                        29.89 |                 10.18 |                                                  0.00 |                         0.00 |                            0.00 |

#### Benchmarking phase: component tiflash

| DBMS         |   TiFlash Store Size Used [GiB] |   TiFlash Coprocessor and MPP Requests [count] |   TiFlash Table Scans [count] |   TiFlash Memory Tracked [GiB] |   TiFlash Wait for Raft Index [s] |
|:-------------|--------------------------------:|-----------------------------------------------:|------------------------------:|-------------------------------:|----------------------------------:|
| tidb-1-1-1-1 |                            6.51 |                                          53.00 |                         35.00 |                           0.11 |                              0.00 |
| tidb-1-2-1-1 |                            8.01 |                                          91.00 |                         58.00 |                           0.07 |                              0.00 |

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
* TEST passed: Loading phase: component pd contains no 0 or NaN in CPU [CPUs]
* TEST passed: Loading phase: component tikv contains no 0 or NaN in CPU [CPUs]
* TEST passed: Loading phase: component tiflash contains no 0 or NaN in CPU [CPUs]
* TEST skipped: Benchmarking phase: SUT deployment contains 0 or NaN in CPU [CPUs] (phase shorter than monitoring scrape interval)
* TEST skipped: Benchmarking phase: component pd contains 0 or NaN in CPU [CPUs] (phase shorter than monitoring scrape interval)
* TEST skipped: Benchmarking phase: component tikv contains 0 or NaN in CPU [CPUs] (phase shorter than monitoring scrape interval)
* TEST skipped: Benchmarking phase: component tiflash contains 0 or NaN in CPU [CPUs] (phase shorter than monitoring scrape interval)
* TEST passed: Monitoring returned data
* TEST passed: All expected metrics present (390 metric files)
* TEST skipped: Monitoring metrics missing (phase shorter than scrape interval; series exists only while non-zero)
* TEST passed: Geo Times [s] contains no 0 or NaN
* TEST passed: Power@Size [~Q/h] contains no 0 or NaN
* TEST passed: Throughput@Size contains no 0 or NaN
* TEST passed: No SQL errors
* TEST passed: No SQL warnings
* TEST passed: No reconnects of the benchmarker
* TEST passed: All active queries counted in the totals
* TEST passed: EXPLAIN captured for every active query
* TEST passed: Workflow as planned
* TEST passed: Results of all benchmarker pods
* TEST passed: Benchmarker pods without errors

Test successful!
