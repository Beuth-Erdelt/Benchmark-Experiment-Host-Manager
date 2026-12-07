## Show Summary

### Workload
YCSB SF=1
* Type: ycsb
* Duration: 618s 
* Code: 1796661483
* YCSB driver runs the experiment.
* This experiment compares run time and resource consumption of YCSB queries.
  * Workload is 'A'.
  * Number of rows to insert is 1000000.
  * Ordering of inserts is hashed.
  * Number of operations is 5000000.
  * Batch size is ''.
  * Target is based on multiples of '16384'.
  * Factors for loading are [12].
  * Factors for benchmarking are [4]. A reset script (e.g. CHECKPOINT/VACUUM) runs before each benchmarking round.
  * Status is logged every 10s.
  * Load durability is relaxed (-xld; restored after the load).
  * Experiment uses bexhoma version 0.13.5.
  * System metrics are monitored by a cluster-wide installation for the SUT.
  * Application metrics are monitored by sidecar containers.
  * Experiment is limited to DBMS ['ScyllaDB'].
  * Import is handled by 8 processes (pods).
  * Loading is fixed to cl-worker38.
  * Benchmarking is fixed to cl-worker38.
  * SUT is fixed to cl-worker36.
  * Database is persisted to disk of type nvme and size 50Gi. Persistent storage is removed at experiment start.
  * Loading is tested with [64] threads, split into [8] pods.
  * Benchmarking is tested with [128] threads, split into [1] pods.
  * Benchmarking is run as [1] times the number of benchmarking pods.
  * Experiment is run 2 times.
  * Loading of a configuration is aborted when its SUT and loading pods stay idle (below 0.05 CPUs) for 15 minutes.
  * SUT requests 4 CPU and 16Gi RAM. CPU limit is 8. RAM limit is 16Gi.

### Connections
* scylladb-1-1-1-1 uses docker image scylladb/scylla:2026.4.0
  * RAM:2164173156352
  * CPU:INTEL(R) XEON(R) PLATINUM 8570
  * Cores:224
  * host:6.8.0-147-generic
  * node:cl-worker36
  * disk:1010262
  * datadisk:3414
  * volume_size:49G
  * volume_used:3.4G
  * cpu_list:0-223
  * requests_cpu:4
  * requests_memory:16Gi
  * limits_cpu:8
  * limits_memory:16Gi
  * resources_total: 4.0 CPU, 16.0 GiB RAM requested in 1 pods
    * sut: 1 x, 4.0 CPU, 16.0 GiB RAM
  * load_durability: relaxed
  * eval_parameters
    * code:1796661483
* scylladb-1-2-1-1 uses docker image scylladb/scylla:2026.4.0
  * RAM:2164173156352
  * CPU:INTEL(R) XEON(R) PLATINUM 8570
  * Cores:224
  * host:6.8.0-147-generic
  * node:cl-worker36
  * disk:1010265
  * datadisk:1990
  * volume_size:49G
  * volume_used:2.0G
  * cpu_list:0-223
  * requests_cpu:4
  * requests_memory:16Gi
  * limits_cpu:8
  * limits_memory:16Gi
  * resources_total: 4.0 CPU, 16.0 GiB RAM requested in 1 pods
    * sut: 1 x, 4.0 CPU, 16.0 GiB RAM
  * load_durability: relaxed
  * eval_parameters
    * code:1796661483

### Inherited Loading
* loading skipped, loading times copied from an earlier repetition: ScyllaDB-1-2

### Data Parameters of Reused Volumes
* ScyllaDB-1: DDL values of the volume: num_worker_replicas=1, tablets=true
* ScyllaDB-1: loading values of the volume: script=Schema, indexing=Checks, insert_order=hashed

### Ingestion
* ScyllaDB-1: 8 of 8 units ok

### SUT Container Restarts
* bexhoma-sut-scylladb-1-1796661483-647df7bd66-8d5ng: 0
* bexhoma-sut-scylladb-1-1796661483-5c97556ff7-xp65w: 0

### Workflow

#### Actual

* DBMS ScyllaDB-1 - Experiment 1 Client 1: ycsb (1 pods)
* DBMS ScyllaDB-1 - Experiment 2 Client 1: ycsb (1 pods)

#### Planned

* DBMS ScyllaDB-1 - Experiment 1 Client 1: ycsb (1 pods)
* DBMS ScyllaDB-1 - Experiment 2 Client 1: ycsb (1 pods)

### Loading

#### Per Connection

| connection         |   experiment_run |   threads |   target |   pod_count |   errors |   [OVERALL].Throughput(ops/sec) |   [OVERALL].RunTime(ms) |   [INSERT].Return=OK |   [INSERT].99thPercentileLatency(us) |   SF |   Throughput [SF/h] |
|:-------------------|-----------------:|----------:|---------:|------------:|---------:|--------------------------------:|------------------------:|---------------------:|-------------------------------------:|-----:|--------------------:|
| scylladb-1-1-0-1-1 |             1.00 |      8.00 | 24576.00 |        8.00 |     0.00 |                         9748.87 |                12822.00 |            125000.00 |                              4667.00 | 1.00 |              280.77 |
| scylladb-1-1-0-1-2 |             1.00 |      8.00 | 24576.00 |        8.00 |     0.00 |                         8503.98 |                14699.00 |            125000.00 |                              5215.00 | 1.00 |              244.91 |
| scylladb-1-1-0-1-3 |             1.00 |      8.00 | 24576.00 |        8.00 |     0.00 |                         8325.56 |                15014.00 |            125000.00 |                              5087.00 | 1.00 |              239.78 |
| scylladb-1-1-0-1-4 |             1.00 |      8.00 | 24576.00 |        8.00 |     0.00 |                         8643.34 |                14462.00 |            125000.00 |                              5115.00 | 1.00 |              248.93 |
| scylladb-1-1-0-1-5 |             1.00 |      8.00 | 24576.00 |        8.00 |     0.00 |                         9770.97 |                12793.00 |            125000.00 |                              4699.00 | 1.00 |              281.40 |
| scylladb-1-1-0-1-6 |             1.00 |      8.00 | 24576.00 |        8.00 |     0.00 |                         9759.53 |                12808.00 |            125000.00 |                              4651.00 | 1.00 |              281.07 |
| scylladb-1-1-0-1-7 |             1.00 |      8.00 | 24576.00 |        8.00 |     0.00 |                         9386.50 |                13317.00 |            125000.00 |                              4639.00 | 1.00 |              270.33 |
| scylladb-1-1-0-1-8 |             1.00 |      8.00 | 24576.00 |        8.00 |     0.00 |                         9138.09 |                13679.00 |            125000.00 |                              4907.00 | 1.00 |              263.18 |

#### Per Run

| DBMS         |   experiment_run |   threads |    target |   pod_count |   errors |   SF |   Throughput [SF/h] |   [OVERALL].Throughput(ops/sec) |   [OVERALL].RunTime(ms) |   [INSERT].Return=OK |   [INSERT].99thPercentileLatency(us) |
|:-------------|-----------------:|----------:|----------:|------------:|---------:|-----:|--------------------:|--------------------------------:|------------------------:|---------------------:|-------------------------------------:|
| ScyllaDB-1-1 |             1.00 |     64.00 | 196608.00 |        8.00 |     0.00 | 1.00 |              239.78 |                        73276.84 |                15014.00 |           1000000.00 |                              4872.50 |

### Benchmarking

#### Per Connection

| connection         | phase          | job              |   experiment_run |   client |   benchmark_run |   child |   threads |   target |   errors |   [OVERALL].Throughput(ops/sec) |   [OVERALL].RunTime(ms) |   [READ].Return=OK |   [READ].99thPercentileLatency(us) |   [UPDATE].Return=OK |   [UPDATE].99thPercentileLatency(us) |
|:-------------------|:---------------|:-----------------|-----------------:|---------:|----------------:|--------:|----------:|---------:|---------:|--------------------------------:|------------------------:|-------------------:|-----------------------------------:|---------------------:|-------------------------------------:|
| scylladb-1-1-1-1-1 | scylladb-1-1-1 | scylladb-1-1-1-1 |                1 |        1 |               1 |       1 |       128 |    65536 |        0 |                        56677.13 |                88219.00 |            2499190 |                            4747.00 |              2500810 |                              5243.00 |
| scylladb-1-2-1-1-1 | scylladb-1-2-1 | scylladb-1-2-1-1 |                2 |        1 |               1 |       1 |       128 |    65536 |        0 |                        50408.82 |                99189.00 |            2501412 |                            6591.00 |              2498588 |                              6055.00 |

#### Per Phase

| DBMS           | phase          |   experiment_run |   client |   benchmark_run |   pod_count |   threads |   target |   errors |   [OVERALL].Throughput(ops/sec) |   [OVERALL].RunTime(ms) |   [READ].Return=OK |   [READ].99thPercentileLatency(us) |   [UPDATE].Return=OK |   [UPDATE].99thPercentileLatency(us) |
|:---------------|:---------------|-----------------:|---------:|----------------:|------------:|----------:|---------:|---------:|--------------------------------:|------------------------:|-------------------:|-----------------------------------:|---------------------:|-------------------------------------:|
| scylladb-1-1-1 | scylladb-1-1-1 |                1 |        1 |               1 |           1 |       128 |    65536 |        0 |                        56677.13 |                88219.00 |            2499190 |                            4747.00 |              2500810 |                              5243.00 |
| scylladb-1-2-1 | scylladb-1-2-1 |                2 |        1 |               1 |           1 |       128 |    65536 |        0 |                        50408.82 |                99189.00 |            2501412 |                            6591.00 |              2498588 |                              6055.00 |

#### Reset

| phase          | job              |   experiment_run |   client |   benchmark_run |   time_reset | reset_failed   |
|:---------------|:-----------------|-----------------:|---------:|----------------:|-------------:|:---------------|
| scylladb-1-1-1 | scylladb-1-1-1-1 |                1 |        1 |               1 |         1.00 |                |
| scylladb-1-2-1 | scylladb-1-2-1-1 |                2 |        1 |               1 |         2.00 |                |

### Monitoring

### Loading phase: SUT deployment

| DBMS             |   CPU [CPUs] |   Max CPU |   Max RAM [Gb] |   Max RAM Cached [Gb] |
|:-----------------|-------------:|----------:|---------------:|----------------------:|
| scylladb-1-1-1-1 |        49.29 |      1.13 |           5.29 |                  5.30 |

### Benchmarking phase: SUT deployment

| DBMS             |   CPU [CPUs] |   Max CPU |   Max RAM [Gb] |   Max RAM Cached [Gb] |
|:-----------------|-------------:|----------:|---------------:|----------------------:|
| scylladb-1-1-1-1 |       119.20 |      1.45 |           8.21 |                  8.23 |
| scylladb-1-2-1-1 |       148.54 |      3.71 |           3.62 |                  3.62 |

### Application Metrics

#### Loading phase: SUT deployment

| DBMS             |   Read Requests [ops/s] |   Write Requests [ops/s] |   Read Latency p99, Slowest Shard [ms] |   Write Latency p99, Slowest Shard [ms] |   Read and Write Timeouts [count] |
|:-----------------|------------------------:|-------------------------:|---------------------------------------:|----------------------------------------:|----------------------------------:|
| scylladb-1-1-1-1 |                   17.70 |                     0.20 |                                   0.64 |                                    3.07 |                              0.00 |

#### Benchmarking phase: SUT deployment

| DBMS             |   Read Requests [ops/s] |   Write Requests [ops/s] |   Read Latency p99, Slowest Shard [ms] |   Write Latency p99, Slowest Shard [ms] |   Read and Write Timeouts [count] |
|:-----------------|------------------------:|-------------------------:|---------------------------------------:|----------------------------------------:|----------------------------------:|
| scylladb-1-1-1-1 |                31367.33 |                 31442.63 |                                   1.28 |                                   20.48 |                              0.00 |
| scylladb-1-2-1-1 |                26822.67 |                 26809.33 |                                  10.24 |                                    6.14 |                              0.00 |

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
* TEST passed: Benchmarking phase: SUT deployment contains no 0 or NaN in CPU [CPUs]
* TEST passed: Monitoring returned data
* TEST passed: All expected metrics present (123 metric files)
* TEST passed: No monitoring metrics missing
* TEST passed: Loading Phase: [OVERALL].Throughput(ops/sec) contains no 0 or NaN
* TEST passed: Loading Phase: all rows inserted
* TEST passed: Execution Phase: [OVERALL].Throughput(ops/sec) contains no 0 or NaN
* TEST passed: Workflow as planned
* TEST passed: Execution Phase: contains no FAILED column
* TEST passed: Execution Phase: every pod ran its configured operations
* TEST passed: Results of all benchmarker pods
* TEST passed: Benchmarker pods without errors
* TEST passed: Reset scripts ran without errors

Test successful!
