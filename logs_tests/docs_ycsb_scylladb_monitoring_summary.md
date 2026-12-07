## Show Summary

### Workload
YCSB SF=3
* Type: ycsb
* Duration: 423s 
* Code: 1796661037
* YCSB driver runs the experiment.
* This experiment compares run time and resource consumption of YCSB queries.
  * Workload is 'A'.
  * Number of rows to insert is 3000000.
  * Ordering of inserts is hashed.
  * Number of operations is 10000000.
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
  * Database uses ephemeral storage of size 50Gi.
  * Loading is tested with [64] threads, split into [8] pods.
  * Benchmarking is tested with [128] threads, split into [1] pods.
  * Benchmarking is run as [1] times the number of benchmarking pods.
  * Experiment is run once.
  * Loading of a configuration is aborted when its SUT and loading pods stay idle (below 0.05 CPUs) for 15 minutes.
  * SUT requests 4 CPU and 16Gi RAM. CPU limit is 8. RAM limit is 16Gi.

### Connections
* scylladb-1-1-1-1 uses docker image scylladb/scylla:2026.4.0
  * RAM:2164173156352
  * CPU:INTEL(R) XEON(R) PLATINUM 8570
  * Cores:224
  * host:6.8.0-147-generic
  * node:cl-worker36
  * disk:1016785
  * datadisk:6528
  * volume_size:1.8T
  * volume_used:993G
  * cpu_list:0-223
  * requests_cpu:4
  * requests_memory:16Gi
  * limits_cpu:8
  * limits_memory:16Gi
  * resources_total: 4.0 CPU, 16.0 GiB RAM requested in 1 pods
    * sut: 1 x, 4.0 CPU, 16.0 GiB RAM
  * load_durability: relaxed
  * eval_parameters
    * code:1796661037

### Ingestion
* ScyllaDB-1: 8 of 8 units ok

### SUT Container Restarts
* bexhoma-sut-scylladb-1-1796661037-7dbb6fc66c-xqp68: 0

### Workflow

#### Actual

* DBMS ScyllaDB-1 - Experiment 1 Client 1: ycsb (1 pods)

#### Planned

* DBMS ScyllaDB-1 - Experiment 1 Client 1: ycsb (1 pods)

### Loading

#### Per Connection

| connection         |   experiment_run |   threads |   target |   pod_count |   errors |   [OVERALL].Throughput(ops/sec) |   [OVERALL].RunTime(ms) |   [INSERT].Return=OK |   [INSERT].99thPercentileLatency(us) |   SF |   Throughput [SF/h] |
|:-------------------|-----------------:|----------:|---------:|------------:|---------:|--------------------------------:|------------------------:|---------------------:|-------------------------------------:|-----:|--------------------:|
| scylladb-1-1-0-1-1 |             1.00 |      8.00 | 24576.00 |        8.00 |     0.00 |                         9829.88 |                38149.00 |            375000.00 |                              3771.00 | 3.00 |              283.10 |
| scylladb-1-1-0-1-2 |             1.00 |      8.00 | 24576.00 |        8.00 |     0.00 |                        11565.15 |                32425.00 |            375000.00 |                              3649.00 | 3.00 |              333.08 |
| scylladb-1-1-0-1-3 |             1.00 |      8.00 | 24576.00 |        8.00 |     0.00 |                        11858.08 |                31624.00 |            375000.00 |                              3565.00 | 3.00 |              341.51 |
| scylladb-1-1-0-1-4 |             1.00 |      8.00 | 24576.00 |        8.00 |     0.00 |                        12829.28 |                29230.00 |            375000.00 |                              3321.00 | 3.00 |              369.48 |
| scylladb-1-1-0-1-5 |             1.00 |      8.00 | 24576.00 |        8.00 |     0.00 |                        10187.17 |                36811.00 |            375000.00 |                              3687.00 | 3.00 |              293.39 |
| scylladb-1-1-0-1-6 |             1.00 |      8.00 | 24576.00 |        8.00 |     0.00 |                        10443.65 |                35907.00 |            375000.00 |                              3813.00 | 3.00 |              300.78 |
| scylladb-1-1-0-1-7 |             1.00 |      8.00 | 24576.00 |        8.00 |     0.00 |                        10835.02 |                34610.00 |            375000.00 |                              3513.00 | 3.00 |              312.05 |
| scylladb-1-1-0-1-8 |             1.00 |      8.00 | 24576.00 |        8.00 |     0.00 |                        10394.72 |                36076.00 |            375000.00 |                              3807.00 | 3.00 |              299.37 |

#### Per Run

| DBMS         |   experiment_run |   threads |    target |   pod_count |   errors |   SF |   Throughput [SF/h] |   [OVERALL].Throughput(ops/sec) |   [OVERALL].RunTime(ms) |   [INSERT].Return=OK |   [INSERT].99thPercentileLatency(us) |
|:-------------|-----------------:|----------:|----------:|------------:|---------:|-----:|--------------------:|--------------------------------:|------------------------:|---------------------:|-------------------------------------:|
| ScyllaDB-1-1 |             1.00 |     64.00 | 196608.00 |        8.00 |     0.00 | 3.00 |              283.10 |                        87942.95 |                38149.00 |           3000000.00 |                              3640.75 |

### Benchmarking

#### Per Connection

| connection         | phase          | job              |   experiment_run |   client |   benchmark_run |   child |   threads |   target |   errors |   [OVERALL].Throughput(ops/sec) |   [OVERALL].RunTime(ms) |   [READ].Return=OK |   [READ].99thPercentileLatency(us) |   [UPDATE].Return=OK |   [UPDATE].99thPercentileLatency(us) |
|:-------------------|:---------------|:-----------------|-----------------:|---------:|----------------:|--------:|----------:|---------:|---------:|--------------------------------:|------------------------:|-------------------:|-----------------------------------:|---------------------:|-------------------------------------:|
| scylladb-1-1-1-1-1 | scylladb-1-1-1 | scylladb-1-1-1-1 |                1 |        1 |               1 |       1 |       128 |    65536 |        0 |                        58232.64 |               171725.00 |            4999692 |                            4495.00 |              5000308 |                              4983.00 |

#### Per Phase

| DBMS           | phase          |   experiment_run |   client |   benchmark_run |   pod_count |   threads |   target |   errors |   [OVERALL].Throughput(ops/sec) |   [OVERALL].RunTime(ms) |   [READ].Return=OK |   [READ].99thPercentileLatency(us) |   [UPDATE].Return=OK |   [UPDATE].99thPercentileLatency(us) |
|:---------------|:---------------|-----------------:|---------:|----------------:|------------:|----------:|---------:|---------:|--------------------------------:|------------------------:|-------------------:|-----------------------------------:|---------------------:|-------------------------------------:|
| scylladb-1-1-1 | scylladb-1-1-1 |                1 |        1 |               1 |           1 |       128 |    65536 |        0 |                        58232.64 |               171725.00 |            4999692 |                            4495.00 |              5000308 |                              4983.00 |

#### Reset

| phase          | job              |   experiment_run |   client |   benchmark_run |   time_reset | reset_failed   |
|:---------------|:-----------------|-----------------:|---------:|----------------:|-------------:|:---------------|
| scylladb-1-1-1 | scylladb-1-1-1-1 |                1 |        1 |               1 |         1.00 |                |

### Monitoring

### Loading phase: SUT deployment

| DBMS             |   CPU [CPUs] |   Max CPU |   Max RAM [Gb] |   Max RAM Cached [Gb] |
|:-----------------|-------------:|----------:|---------------:|----------------------:|
| scylladb-1-1-1-1 |       155.76 |      2.50 |          12.08 |                 12.10 |

### Benchmarking phase: SUT deployment

| DBMS             |   CPU [CPUs] |   Max CPU |   Max RAM [Gb] |   Max RAM Cached [Gb] |
|:-----------------|-------------:|----------:|---------------:|----------------------:|
| scylladb-1-1-1-1 |       267.96 |      2.16 |          12.08 |                 12.11 |

### Application Metrics

#### Loading phase: SUT deployment

| DBMS             |   Read Requests [ops/s] |   Write Requests [ops/s] |   Read Latency p99, Slowest Shard [ms] |   Write Latency p99, Slowest Shard [ms] |   Read and Write Timeouts [count] |
|:-----------------|------------------------:|-------------------------:|---------------------------------------:|----------------------------------------:|----------------------------------:|
| scylladb-1-1-1-1 |                   17.73 |                 88861.60 |                                   8.19 |                                    5.12 |                              0.00 |

#### Benchmarking phase: SUT deployment

| DBMS             |   Read Requests [ops/s] |   Write Requests [ops/s] |   Read Latency p99, Slowest Shard [ms] |   Write Latency p99, Slowest Shard [ms] |   Read and Write Timeouts [count] |
|:-----------------|------------------------:|-------------------------:|---------------------------------------:|----------------------------------------:|----------------------------------:|
| scylladb-1-1-1-1 |                32044.33 |                 32083.87 |                                   1.54 |                                    1.28 |                              0.00 |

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
* TEST passed: All expected metrics present (56 metric files)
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
