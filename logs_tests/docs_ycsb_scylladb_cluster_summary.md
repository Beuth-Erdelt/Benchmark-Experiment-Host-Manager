## Show Summary

### Workload
YCSB SF=1
* Type: ycsb
* Duration: 345s 
* Code: 1796657230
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
  * Workers are fixed to cl-worker36, cl-worker37, cl-worker29.
  * Database uses ephemeral storage of size 50Gi.
  * Loading is tested with [64] threads, split into [8] pods.
  * Benchmarking is tested with [128] threads, split into [1] pods.
  * Benchmarking is run as [1] times the number of benchmarking pods.
  * Experiment is run once.
  * Loading of a configuration is aborted when its SUT and loading pods stay idle (below 0.05 CPUs) for 15 minutes.
  * Distributed DBMS uses 3 worker nodes, 0 replicas and 0 shards per node.
  * SUT requests 4 CPU and 16Gi RAM. CPU limit is 8. RAM limit is 16Gi.

### Connections
* scylladbcluster-1-1-1-1 uses docker image scylladb/scylla:2026.4.0
  * RAM:1081742733312
  * CPU:AMD EPYC 7502 32-Core Processor
  * Cores:128
  * host:6.8.0-146-generic
  * node:cl-worker29
  * disk:1425226
  * datadisk:11
  * volume_size:1.8T
  * volume_used:1.4T
  * cpu_list:0-127
  * args:['-c', 'while true; do echo hello; sleep 10;done']
  * requests_cpu:4
  * requests_memory:16Gi
  * limits_cpu:8
  * limits_memory:16Gi
  * worker 0
    * RAM:1081742733312
    * CPU:AMD EPYC 7502 32-Core Processor
    * Cores:128
    * host:6.8.0-146-generic
    * node:cl-worker29
    * disk:1425226
    * datadisk:1142
    * volume_size:1.8T
    * volume_used:1.4T
    * cpu_list:0-127
  * worker 1
    * RAM:2164173156352
    * CPU:INTEL(R) XEON(R) PLATINUM 8570
    * Cores:224
    * host:6.8.0-147-generic
    * node:cl-worker36
    * disk:1011566
    * datadisk:2004
    * volume_size:1.8T
    * volume_used:988G
    * cpu_list:0-223
  * worker 2
    * RAM:1081853997056
    * CPU:Intel(R) Xeon(R) Gold 6438Y+
    * Cores:128
    * host:6.8.0-137-generic
    * node:cl-worker37
    * disk:612956
    * datadisk:1103
    * volume_size:879G
    * volume_used:599G
    * cpu_list:0-127
  * resources_total: 12.25 CPU, 48.5 GiB RAM requested in 4 pods
    * sut: 1 x, 0.25 CPU, 0.5 GiB RAM
    * worker: 3 x, 12.0 CPU, 48.0 GiB RAM
  * load_durability: relaxed
  * eval_parameters
    * code:1796657230
    * BEXHOMA_WORKERS:3

### Ingestion
* ScyllaDBCluster-1: 8 of 8 units ok

### SUT Container Restarts
* bexhoma-sut-scylladbcluster-1-1796657230-5464b5c5c5-wrk82: 0
* bx-w-scylladbcluster-1-1796657230-0: 0
* bx-w-scylladbcluster-1-1796657230-1: 0
* bx-w-scylladbcluster-1-1796657230-2: 0

### Workflow

#### Actual

* DBMS ScyllaDBCluster-1 - Experiment 1 Client 1: ycsb (1 pods)

#### Planned

* DBMS ScyllaDBCluster-1 - Experiment 1 Client 1: ycsb (1 pods)

### Loading

#### Per Connection

| connection                |   experiment_run |   threads |   target |   pod_count |   errors |   [OVERALL].Throughput(ops/sec) |   [OVERALL].RunTime(ms) |   [INSERT].Return=OK |   [INSERT].99thPercentileLatency(us) |   SF |   Throughput [SF/h] |
|:--------------------------|-----------------:|----------:|---------:|------------:|---------:|--------------------------------:|------------------------:|---------------------:|-------------------------------------:|-----:|--------------------:|
| scylladbcluster-1-1-0-1-1 |             1.00 |      8.00 | 24576.00 |        8.00 |     0.00 |                         8138.55 |                15359.00 |            125000.00 |                              2559.00 | 1.00 |              234.39 |
| scylladbcluster-1-1-0-1-2 |             1.00 |      8.00 | 24576.00 |        8.00 |     0.00 |                         7611.28 |                16423.00 |            125000.00 |                              2667.00 | 1.00 |              219.20 |
| scylladbcluster-1-1-0-1-3 |             1.00 |      8.00 | 24576.00 |        8.00 |     0.00 |                        10209.92 |                12243.00 |            125000.00 |                              2309.00 | 1.00 |              294.05 |
| scylladbcluster-1-1-0-1-4 |             1.00 |      8.00 | 24576.00 |        8.00 |     0.00 |                        10520.11 |                11882.00 |            125000.00 |                              2163.00 | 1.00 |              302.98 |
| scylladbcluster-1-1-0-1-5 |             1.00 |      8.00 | 24576.00 |        8.00 |     0.00 |                         7696.10 |                16242.00 |            125000.00 |                              2633.00 | 1.00 |              221.65 |
| scylladbcluster-1-1-0-1-6 |             1.00 |      8.00 | 24576.00 |        8.00 |     0.00 |                         9668.94 |                12928.00 |            125000.00 |                              2353.00 | 1.00 |              278.47 |
| scylladbcluster-1-1-0-1-7 |             1.00 |      8.00 | 24576.00 |        8.00 |     0.00 |                        10405.39 |                12013.00 |            125000.00 |                              2317.00 | 1.00 |              299.68 |
| scylladbcluster-1-1-0-1-8 |             1.00 |      8.00 | 24576.00 |        8.00 |     0.00 |                         8884.15 |                14070.00 |            125000.00 |                              2551.00 | 1.00 |              255.86 |

#### Per Run

| DBMS                |   experiment_run |   threads |    target |   pod_count |   errors |   SF |   Throughput [SF/h] |   [OVERALL].Throughput(ops/sec) |   [OVERALL].RunTime(ms) |   [INSERT].Return=OK |   [INSERT].99thPercentileLatency(us) |
|:--------------------|-----------------:|----------:|----------:|------------:|---------:|-----:|--------------------:|--------------------------------:|------------------------:|---------------------:|-------------------------------------:|
| ScyllaDBCluster-1-1 |             1.00 |     64.00 | 196608.00 |        8.00 |     0.00 | 1.00 |              219.20 |                        73134.43 |                16423.00 |           1000000.00 |                              2444.00 |

### Benchmarking

#### Per Connection

| connection                | phase                 | job                     |   experiment_run |   client |   benchmark_run |   child |   threads |   target |   errors |   [OVERALL].Throughput(ops/sec) |   [OVERALL].RunTime(ms) |   [READ].Return=OK |   [READ].99thPercentileLatency(us) |   [UPDATE].Return=OK |   [UPDATE].99thPercentileLatency(us) |
|:--------------------------|:----------------------|:------------------------|-----------------:|---------:|----------------:|--------:|----------:|---------:|---------:|--------------------------------:|------------------------:|-------------------:|-----------------------------------:|---------------------:|-------------------------------------:|
| scylladbcluster-1-1-1-1-1 | scylladbcluster-1-1-1 | scylladbcluster-1-1-1-1 |                1 |        1 |               1 |       1 |       128 |    65536 |        0 |                        62939.79 |                79441.00 |            2499794 |                            5115.00 |              2500206 |                              4995.00 |

#### Per Phase

| DBMS                  | phase                 |   experiment_run |   client |   benchmark_run |   pod_count |   threads |   target |   errors |   [OVERALL].Throughput(ops/sec) |   [OVERALL].RunTime(ms) |   [READ].Return=OK |   [READ].99thPercentileLatency(us) |   [UPDATE].Return=OK |   [UPDATE].99thPercentileLatency(us) |
|:----------------------|:----------------------|-----------------:|---------:|----------------:|------------:|----------:|---------:|---------:|--------------------------------:|------------------------:|-------------------:|-----------------------------------:|---------------------:|-------------------------------------:|
| scylladbcluster-1-1-1 | scylladbcluster-1-1-1 |                1 |        1 |               1 |           1 |       128 |    65536 |        0 |                        62939.79 |                79441.00 |            2499794 |                            5115.00 |              2500206 |                              4995.00 |

#### Reset

| phase                 | job                     |   experiment_run |   client |   benchmark_run |   time_reset | reset_failed   |
|:----------------------|:------------------------|-----------------:|---------:|----------------:|-------------:|:---------------|
| scylladbcluster-1-1-1 | scylladbcluster-1-1-1-1 |                1 |        1 |               1 |         3.00 |                |

### Monitoring

### Loading phase: component worker

| DBMS                    |   CPU [CPUs] |   Max CPU |   Max RAM [Gb] |   Max RAM Cached [Gb] |
|:------------------------|-------------:|----------:|---------------:|----------------------:|
| scylladbcluster-1-1-1-1 |       147.13 |      3.83 |           5.71 |                  5.72 |

### Benchmarking phase: component worker

| DBMS                    |   CPU [CPUs] |   Max CPU |   Max RAM [Gb] |   Max RAM Cached [Gb] |
|:------------------------|-------------:|----------:|---------------:|----------------------:|
| scylladbcluster-1-1-1-1 |       410.39 |      6.28 |           8.88 |                  8.90 |

### Application Metrics

#### Loading phase: component worker

| DBMS                    |   Read Requests [ops/s] |   Write Requests [ops/s] |   Read Latency p99, Slowest Shard [ms] |   Write Latency p99, Slowest Shard [ms] |   Read and Write Timeouts [count] |
|:------------------------|------------------------:|-------------------------:|---------------------------------------:|----------------------------------------:|----------------------------------:|
| scylladbcluster-1-1-1-1 |                  103.10 |                 11425.40 |                                   1.28 |                                    2.05 |                              0.00 |

#### Benchmarking phase: component worker

| DBMS                    |   Read Requests [ops/s] |   Write Requests [ops/s] |   Read Latency p99, Slowest Shard [ms] |   Write Latency p99, Slowest Shard [ms] |   Read and Write Timeouts [count] |
|:------------------------|------------------------:|-------------------------:|---------------------------------------:|----------------------------------------:|----------------------------------:|
| scylladbcluster-1-1-1-1 |                34163.83 |                 34203.07 |                                  14.34 |                                   10.24 |                              0.00 |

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
* TEST passed: Loading phase: component worker contains no 0 or NaN in CPU [CPUs]
* TEST passed: Benchmarking phase: component worker contains no 0 or NaN in CPU [CPUs]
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
