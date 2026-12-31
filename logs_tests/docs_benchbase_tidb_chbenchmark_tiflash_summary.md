## Show Summary

### Workload
Benchbase Workload chbenchmark SF=2
* Type: benchbase
* Duration: 1463s 
* Code: 1798723322
* Benchbase runs the CH-Benchmark benchmark.
* This experiment compares run time and resource consumption of Benchbase queries in different DBMS.
  * Benchbase data is generated and loaded using several threads. Loading uses a batch size of 128 rows per INSERT.
  * Benchmark is 'chbenchmark'. Scaling factor is 2. Target is based on multiples of '1024'. Factors for benchmarking are [4]. Benchmarking runs for 5 minutes. A reset script (e.g. CHECKPOINT/VACUUM) runs before each benchmarking round.
  * TiDB uses 1 SUT replica(s) and 1 PD node(s).
  * TiDB uses 1 TiFlash node(s).
  * Load durability is relaxed (-xld; restored after the load).
  * Experiment uses bexhoma version 0.15.0.
  * System metrics are monitored by a cluster-wide installation for the SUT.
  * Application metrics are monitored by sidecar containers.
  * Experiment is limited to DBMS ['TiDB'].
  * Import is handled by 1 processes (pods).
  * Loading is fixed to cl-worker23.
  * Benchmarking is fixed to cl-worker23.
  * SUT is fixed to cl-worker28.
  * Workers are fixed to cl-worker27, cl-worker28.
  * Database is persisted to disk of type nvme and size 20Gi. Persistent storage is removed at experiment start.
  * Loading is tested with [0] threads, split into [1] pods.
  * Benchmarking is tested with [8] threads, split into [1] pods.
  * Benchmarking is run as [1] times the number of benchmarking pods.
  * Experiment is run 2 times.
  * Maximum DBMS across the whole cluster is 10.
  * Experiment is stopped and removed from the cluster at the first failed test (-ff).
  * Loading of a configuration is aborted when its SUT and loading pods stay idle (below 0.05 CPUs) for 15 minutes.
  * Distributed DBMS uses 3 worker nodes, 3 replicas and 0 shards per node.
  * SUT requests 16 CPU and 64Gi RAM. CPU limit is 16. RAM limit is 64Gi.

### Connections
* tidb-1-1-1-1 uses docker image pingcap/tidb:v8.5.8
  * RAM:1077382627328
  * CPU:AMD EPYC 7742 64-Core Processor
  * Cores:256
  * host:6.8.0-1060-nvidia
  * node:cl-worker28
  * disk:239944
  * cpu_list:0-255
  * requests_cpu:16
  * requests_memory:64Gi
  * limits_cpu:16
  * limits_memory:64Gi
  * pd 0
    * RAM:1077381263360
    * CPU:AMD EPYC 7742 64-Core Processor
    * Cores:256
    * host:6.8.0-137-generic
    * node:cl-worker27
    * disk:563039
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
    * disk:563039
    * datadisk:2463
    * volume_size:20G
    * volume_used:2.5G
    * cpu_list:0-255
  * tikv 1
    * RAM:1077382627328
    * CPU:AMD EPYC 7742 64-Core Processor
    * Cores:256
    * host:6.8.0-1060-nvidia
    * node:cl-worker28
    * disk:239944
    * datadisk:2486
    * volume_size:20G
    * volume_used:2.5G
    * cpu_list:0-255
  * tikv 2
    * RAM:1077381263360
    * CPU:AMD EPYC 7742 64-Core Processor
    * Cores:256
    * host:6.8.0-137-generic
    * node:cl-worker27
    * disk:563039
    * datadisk:2458
    * volume_size:20G
    * volume_used:2.4G
    * cpu_list:0-255
  * tiflash 0
    * RAM:1077381263360
    * CPU:AMD EPYC 7742 64-Core Processor
    * Cores:256
    * host:6.8.0-137-generic
    * node:cl-worker27
    * disk:563039
    * datadisk:578
    * volume_size:20G
    * volume_used:578M
    * cpu_list:0-255
  * resources_total: 80.25 CPU, 320.5 GiB RAM requested in 6 pods
    * pd: 1 x, 0.25 CPU, 0.5 GiB RAM
    * tikv: 3 x, 48.0 CPU, 192.0 GiB RAM
    * tiflash: 1 x, 16.0 CPU, 64.0 GiB RAM
    * sut: 1 x, 16.0 CPU, 64.0 GiB RAM
  * load_durability: relaxed
  * eval_parameters
    * code:1798723322
    * BEXHOMA_REPLICAS:3
    * BEXHOMA_WORKERS:3
    * BEXHOMA_TIFLASH_NODES:1
* tidb-1-2-1-1 uses docker image pingcap/tidb:v8.5.8
  * RAM:1077382627328
  * CPU:AMD EPYC 7742 64-Core Processor
  * Cores:256
  * host:6.8.0-1060-nvidia
  * node:cl-worker28
  * disk:239954
  * cpu_list:0-255
  * requests_cpu:16
  * requests_memory:64Gi
  * limits_cpu:16
  * limits_memory:64Gi
  * pd 0
    * RAM:1077381263360
    * CPU:AMD EPYC 7742 64-Core Processor
    * Cores:256
    * host:6.8.0-137-generic
    * node:cl-worker27
    * disk:563048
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
    * disk:563048
    * datadisk:2111
    * volume_size:20G
    * volume_used:2.1G
    * cpu_list:0-255
  * tikv 1
    * RAM:1077381263360
    * CPU:AMD EPYC 7742 64-Core Processor
    * Cores:256
    * host:6.8.0-137-generic
    * node:cl-worker27
    * disk:563048
    * datadisk:2114
    * volume_size:20G
    * volume_used:2.1G
    * cpu_list:0-255
  * tikv 2
    * RAM:1077382627328
    * CPU:AMD EPYC 7742 64-Core Processor
    * Cores:256
    * host:6.8.0-1060-nvidia
    * node:cl-worker28
    * disk:239954
    * datadisk:2115
    * volume_size:20G
    * volume_used:2.1G
    * cpu_list:0-255
  * tiflash 0
    * RAM:1077381263360
    * CPU:AMD EPYC 7742 64-Core Processor
    * Cores:256
    * host:6.8.0-137-generic
    * node:cl-worker27
    * disk:563048
    * datadisk:908
    * volume_size:20G
    * volume_used:908M
    * cpu_list:0-255
  * resources_total: 80.25 CPU, 320.5 GiB RAM requested in 6 pods
    * pd: 1 x, 0.25 CPU, 0.5 GiB RAM
    * tikv: 3 x, 48.0 CPU, 192.0 GiB RAM
    * tiflash: 1 x, 16.0 CPU, 64.0 GiB RAM
    * sut: 1 x, 16.0 CPU, 64.0 GiB RAM
  * load_durability: relaxed
  * eval_parameters
    * code:1798723322
    * BEXHOMA_REPLICAS:3
    * BEXHOMA_WORKERS:3
    * BEXHOMA_TIFLASH_NODES:1
    * ddl_num_worker_replicas:3

### Inherited Loading
* loading skipped, loading times copied from an earlier repetition: TiDB-1-2

### Data Parameters of Reused Volumes
* TiDB-1: DDL values of the volume: num_worker_replicas=3, tiflash_replica=1
* TiDB-1: loading values of the volume: script=Schema, indexing=Checks

### Ingestion
* TiDB-1: 1 of 1 units ok

### SUT Container Restarts
* bexhoma-sut-tidb-1-1798723322-855c5db5d6-h2448: 0
* bx-pd-ti-nvme-benchbase-chbenchmark-2-0: 0
* bx-tikv-ti-nvme-benchbase-chbenchmark-2-0: 0
* bx-tikv-ti-nvme-benchbase-chbenchmark-2-1: 0
* bx-tikv-ti-nvme-benchbase-chbenchmark-2-2: 0
* bx-tiflash-ti-nvme-benchbase-chbenchmark-2-0: 0
* bexhoma-sut-tidb-1-1798723322-6f746b9657-d55hw: 0

### Workflow

#### Actual

* DBMS TiDB-1 - Experiment 1 Client 1: benchbase (1 pods)
* DBMS TiDB-1 - Experiment 2 Client 1: benchbase (1 pods)

#### Planned

* DBMS TiDB-1 - Experiment 1 Client 1: benchbase (1 pods)
* DBMS TiDB-1 - Experiment 2 Client 1: benchbase (1 pods)

### Loading

#### Per Run

| DBMS     |   experiment_run |   SF |   time_load |   time_preload |   time_generate |   time_ingest |   time_postload |   loading_pods |   threads | tenant_id   | type_tenants   |   num_tenants | vol_tenants   |   Throughput [SF/h] | loading_inherited   |
|:---------|-----------------:|-----:|------------:|---------------:|----------------:|--------------:|----------------:|---------------:|----------:|:------------|:---------------|--------------:|:--------------|--------------------:|:--------------------|
| TiDB-1-1 |                1 |    2 |      116.00 |           7.00 |            0.00 |         85.00 |           24.00 |              1 |         0 |             | None           |             0 | False         |               62.07 | False               |
| TiDB-1-2 |                2 |    2 |      116.00 |           7.00 |            0.00 |         85.00 |           24.00 |              1 |         0 |             | None           |             0 | False         |               62.07 | True                |

### Benchmarking

#### Phase Factors

| phase      | configuration   |   experiment_run |   ddl_num_worker_replicas |
|:-----------|:----------------|-----------------:|--------------------------:|
| tidb-1-1-1 | TiDB-1          |                1 |                       nan |
| tidb-1-2-1 | TiDB-1          |                2 |                         3 |

One row per phase, with only the setup that differs between phases; everything else is the same for all phases. Columns are named as in the connection parameters: `pods` is the number of benchmarker pods of the phase, `host_requests_*`/`host_limits_*` are the SUT's resources, `arg_*` its DBMS arguments, `ddl_*` its DDL parameters (`-xddl`), `data_source` where its queries read their data from.

#### Per Connection

| connection     | phase      | job          |   experiment_run |   client |   benchmark_run |   child |   threads |   target |   tenant_id |   time |   errors |   Throughput (requests/second) |   Goodput (requests/second) |   efficiency |   Latency Distribution.95th Percentile Latency (microseconds) |   Latency Distribution.Average Latency (microseconds) |
|:---------------|:-----------|:-------------|-----------------:|---------:|----------------:|--------:|----------:|---------:|------------:|-------:|---------:|-------------------------------:|----------------------------:|-------------:|--------------------------------------------------------------:|------------------------------------------------------:|
| tidb-1-1-1-1-1 | tidb-1-1-1 | tidb-1-1-1-1 |                1 |        1 |               1 |       1 |         8 |     4096 |          -1 | 300.00 |      248 |                         228.28 |                      224.81 |         0.00 |                                                     247286.00 |                                              70018.00 |
| tidb-1-2-1-1-1 | tidb-1-2-1 | tidb-1-2-1-1 |                2 |        1 |               1 |       1 |         8 |     4096 |          -1 | 300.00 |      169 |                         214.36 |                      211.18 |         0.00 |                                                     300484.00 |                                              74572.00 |

#### Per Phase

| DBMS       | phase      |   experiment_run |   client |   benchmark_run |   pod_count |   threads |   target |   tenant_id |   time |   errors |   Throughput (requests/second) |   Goodput (requests/second) |   efficiency |   Latency Distribution.95th Percentile Latency (microseconds) |   Latency Distribution.pooled 95th Percentile Latency (microseconds) |   Latency Distribution.Average Latency (microseconds) |
|:-----------|:-----------|-----------------:|---------:|----------------:|------------:|----------:|---------:|------------:|-------:|---------:|-------------------------------:|----------------------------:|-------------:|--------------------------------------------------------------:|---------------------------------------------------------------------:|------------------------------------------------------:|
| tidb-1-1-1 | tidb-1-1-1 |                1 |        1 |               1 |           1 |         8 |     4096 |          -1 | 300.00 |      248 |                         228.28 |                      224.81 |         0.00 |                                                     247286.00 |                                                            247295.00 |                                              70018.00 |
| tidb-1-2-1 | tidb-1-2-1 |                2 |        1 |               1 |           1 |         8 |     4096 |          -1 | 300.00 |      169 |                         214.36 |                      211.18 |         0.00 |                                                     300484.00 |                                                            300543.00 |                                              74572.00 |

#### Reset

| phase      | job          |   experiment_run |   client |   benchmark_run |   time_reset | reset_failed   |
|:-----------|:-------------|-----------------:|---------:|----------------:|-------------:|:---------------|
| tidb-1-1-1 | tidb-1-1-1-1 |                1 |        1 |               1 |        11.00 |                |
| tidb-1-2-1 | tidb-1-2-1-1 |                2 |        1 |               1 |        12.00 |                |

### Transactions and Analytical Queries

| phase      | class        |   requests |   requests/second |   p50 [ms] |   p95 [ms] |   p99 [ms] |
|:-----------|:-------------|-----------:|------------------:|-----------:|-----------:|-----------:|
| tidb-1-1-1 | transactions |      62331 |            207.77 |      33.47 |      71.30 |     170.75 |
| tidb-1-1-1 | queries      |       6152 |             20.51 |     246.78 |    1123.33 |    1678.34 |
| tidb-1-2-1 | transactions |      59112 |            197.04 |      33.25 |      81.34 |     233.22 |
| tidb-1-2-1 | queries      |       5196 |             17.32 |     326.14 |    1263.62 |    1843.20 |

The two workloads of CH-benCHmark apart; the tables above are over both. Latencies are pooled over the pods of a phase.

### Median Latency of Analytical Queries [ms]

| Queries   |   tidb-1-1-1 |   tidb-1-2-1 |
|:----------|-------------:|-------------:|
| Q1        |       149.63 |       210.82 |
| Q2        |       174.72 |       228.35 |
| Q3        |       181.89 |       257.66 |
| Q4        |       189.57 |       267.52 |
| Q5        |       259.84 |       378.88 |
| Q6        |        75.33 |       124.16 |
| Q7        |       676.35 |       382.72 |
| Q8        |       214.40 |       351.74 |
| Q9        |      1083.39 |      1302.53 |
| Q10       |       365.57 |       440.58 |
| Q11       |       206.34 |       295.17 |
| Q12       |        79.17 |       105.09 |
| Q13       |        75.58 |       107.78 |
| Q14       |        71.61 |       116.48 |
| Q15       |       696.32 |       964.61 |
| Q16       |       279.55 |       305.66 |
| Q17       |       223.36 |       316.93 |
| Q18       |       314.88 |       424.45 |
| Q19       |       129.47 |       188.67 |
| Q20       |       222.59 |       330.75 |
| Q21       |       560.64 |       549.89 |
| Q22       |       187.14 |       154.11 |

### Monitoring

### Loading phase: SUT deployment

| DBMS         |   CPU [CPUs] |   Max CPU |   Max RAM [Gb] |   Max RAM Cached [Gb] |
|:-------------|-------------:|----------:|---------------:|----------------------:|
| tidb-1-1-1-1 |        83.04 |      0.89 |           0.39 |                  0.52 |

### Loading phase: component pd

| DBMS         |   CPU [CPUs] |   Max CPU |   Max RAM [Gb] |   Max RAM Cached [Gb] |
|:-------------|-------------:|----------:|---------------:|----------------------:|
| tidb-1-1-1-1 |        16.78 |      0.13 |           0.08 |                  0.08 |

### Loading phase: component tikv

| DBMS         |   CPU [CPUs] |   Max CPU |   Max RAM [Gb] |   Max RAM Cached [Gb] |
|:-------------|-------------:|----------:|---------------:|----------------------:|
| tidb-1-1-1-1 |       256.50 |      3.55 |           5.16 |                  7.92 |

### Loading phase: component tiflash

| DBMS         |   CPU [CPUs] |   Max CPU |   Max RAM [Gb] |   Max RAM Cached [Gb] |
|:-------------|-------------:|----------:|---------------:|----------------------:|
| tidb-1-1-1-1 |        15.90 |      0.11 |           1.77 |                  1.77 |

### Benchmarking phase: SUT deployment

| DBMS         |   CPU [CPUs] |   Max CPU |   Max RAM [Gb] |   Max RAM Cached [Gb] |
|:-------------|-------------:|----------:|---------------:|----------------------:|
| tidb-1-1-1-1 |      1335.98 |      5.36 |           7.41 |                  7.57 |
| tidb-1-2-1-1 |      1374.12 |      4.94 |           4.99 |                  5.16 |

### Benchmarking phase: component pd

| DBMS         |   CPU [CPUs] |   Max CPU |   Max RAM [Gb] |   Max RAM Cached [Gb] |
|:-------------|-------------:|----------:|---------------:|----------------------:|
| tidb-1-1-1-1 |       156.56 |      0.59 |           0.08 |                  0.08 |
| tidb-1-2-1-1 |       157.49 |      0.57 |           0.10 |                  0.10 |

### Benchmarking phase: component tikv

| DBMS         |   CPU [CPUs] |   Max CPU |   Max RAM [Gb] |   Max RAM Cached [Gb] |
|:-------------|-------------:|----------:|---------------:|----------------------:|
| tidb-1-1-1-1 |      1979.03 |      9.06 |           5.80 |                 10.74 |
| tidb-1-2-1-1 |      1830.85 |      7.13 |           5.57 |                  8.97 |

### Benchmarking phase: component tiflash

| DBMS         |   CPU [CPUs] |   Max CPU |   Max RAM [Gb] |   Max RAM Cached [Gb] |
|:-------------|-------------:|----------:|---------------:|----------------------:|
| tidb-1-1-1-1 |      4058.74 |     14.65 |           3.83 |                  5.47 |
| tidb-1-2-1-1 |      4049.92 |     14.90 |           3.94 |                  6.11 |

### Missing Monitoring Metrics
* PD Leader Balance Actions [count] for connection tidb-1-1-1-1 (bexhoma-metrics-tidb-1-1-1-1-pdbenchmarking.log, expected: series exists only while non-zero)
* PD Leader Balance Actions [count] for connection tidb-1-1-1-1 (bexhoma-metrics-tidb-1-1-1-1-pdloading.log, expected: series exists only while non-zero)
* PD Leader Balance Actions [count] for connection tidb-1-2-1-1 (bexhoma-metrics-tidb-1-2-1-1-pdbenchmarking.log, expected: series exists only while non-zero)

### Application Metrics

#### Loading phase: SUT deployment

| DBMS         |   TiDB SQL Statement Throughput [ops/s] |   TiDB Avg Query Duration since Start [ms] |
|:-------------|----------------------------------------:|-------------------------------------------:|
| tidb-1-1-1-1 |                                   64.78 |                                       7.92 |

#### Loading phase: component pd

| DBMS         |   PD Cluster Leader Count |   PD Leader Balance Actions [count] |
|:-------------|--------------------------:|------------------------------------:|
| tidb-1-1-1-1 |                     39.00 |                                0.00 |

#### Loading phase: component tikv

| DBMS         |   TiKV Store Size Used [GiB] |   TiKV Store Used [%] |   TiKV Compaction Time Median, Max over Instances [s] |   TiKV Compaction Flow [GiB] |   TiKV Compaction Pending [GiB] |
|:-------------|-----------------------------:|----------------------:|------------------------------------------------------:|-----------------------------:|--------------------------------:|
| tidb-1-1-1-1 |                         5.35 |                  9.14 |                                                  0.02 |                         0.24 |                            0.00 |

#### Loading phase: component tiflash

| DBMS         |   TiFlash Store Size Used [GiB] |   TiFlash Coprocessor and MPP Requests [count] |   TiFlash Table Scans [count] |   TiFlash Memory Tracked [GiB] |   TiFlash Wait for Raft Index [s] |
|:-------------|--------------------------------:|-----------------------------------------------:|------------------------------:|-------------------------------:|----------------------------------:|
| tidb-1-1-1-1 |                            0.00 |                                           3.00 |                          3.00 |                           0.01 |                              0.00 |

#### Benchmarking phase: SUT deployment

| DBMS         |   TiDB SQL Statement Throughput [ops/s] |   TiDB Avg Query Duration since Start [ms] |
|:-------------|----------------------------------------:|-------------------------------------------:|
| tidb-1-1-1-1 |                                 4963.67 |                                       8.24 |
| tidb-1-2-1-1 |                                 4679.84 |                                      21.47 |

#### Benchmarking phase: component pd

| DBMS         |   PD Cluster Leader Count |   PD Leader Balance Actions [count] |
|:-------------|--------------------------:|------------------------------------:|
| tidb-1-1-1-1 |                    104.00 |                                0.00 |
| tidb-1-2-1-1 |                    147.00 |                                0.00 |

#### Benchmarking phase: component tikv

| DBMS         |   TiKV Store Size Used [GiB] |   TiKV Store Used [%] |   TiKV Compaction Time Median, Max over Instances [s] |   TiKV Compaction Flow [GiB] |   TiKV Compaction Pending [GiB] |
|:-------------|-----------------------------:|----------------------:|------------------------------------------------------:|-----------------------------:|--------------------------------:|
| tidb-1-1-1-1 |                         6.55 |                 11.19 |                                                  2.20 |                         1.24 |                            0.45 |
| tidb-1-2-1-1 |                         8.18 |                 13.98 |                                                  0.02 |                         0.76 |                            0.00 |

#### Benchmarking phase: component tiflash

| DBMS         |   TiFlash Store Size Used [GiB] |   TiFlash Coprocessor and MPP Requests [count] |   TiFlash Table Scans [count] |   TiFlash Memory Tracked [GiB] |   TiFlash Wait for Raft Index [s] |
|:-------------|--------------------------------:|-----------------------------------------------:|------------------------------:|-------------------------------:|----------------------------------:|
| tidb-1-1-1-1 |                            0.34 |                                       28191.00 |                      23476.00 |                           0.79 |                              1.99 |
| tidb-1-2-1-1 |                            0.45 |                                       26295.00 |                      21597.00 |                           0.76 |                              2.86 |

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
* TEST passed: Benchmarking phase: SUT deployment contains no 0 or NaN in CPU [CPUs]
* TEST passed: Benchmarking phase: component pd contains no 0 or NaN in CPU [CPUs]
* TEST passed: Benchmarking phase: component tikv contains no 0 or NaN in CPU [CPUs]
* TEST passed: Benchmarking phase: component tiflash contains no 0 or NaN in CPU [CPUs]
* TEST passed: Monitoring returned data
* TEST passed: All expected metrics present (390 metric files)
* TEST skipped: Monitoring metrics missing (series exists only while non-zero)
* TEST passed: Throughput (requests/second) contains no 0 or NaN
* TEST skipped: efficiency (not computed: needs key-and-think time (-xkey) and the tpcc benchmark)
* TEST passed: Workflow as planned
* TEST passed: Every pod ran for the configured time
* TEST passed: Results of all benchmarker pods
* TEST passed: Benchmarker pods without errors
* TEST passed: Reset scripts ran without errors

Test successful!
