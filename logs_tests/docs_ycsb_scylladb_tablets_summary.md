## Show Summary

### Workload
YCSB SF=1
* Type: ycsb
* Duration: 2050s 
* Code: 1796657937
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
  * DDL parameters: tablets=true,false.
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
  * Distributed DBMS uses 3 worker nodes, 3 replicas and 0 shards per node.
  * SUT requests 4 CPU and 16Gi RAM. CPU limit is 8. RAM limit is 16Gi.

### Connections
* scylladbcluster-1-1-1-1 uses docker image scylladb/scylla:2026.4.0
  * RAM:1081742733312
  * CPU:AMD EPYC 7502 32-Core Processor
  * Cores:128
  * host:6.8.0-146-generic
  * node:cl-worker29
  * disk:1289343
  * datadisk:11
  * volume_size:1.8T
  * volume_used:1.3T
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
    * disk:1289343
    * datadisk:3340
    * volume_size:1.8T
    * volume_used:1.3T
    * cpu_list:0-127
  * worker 1
    * RAM:2164173156352
    * CPU:INTEL(R) XEON(R) PLATINUM 8570
    * Cores:224
    * host:6.8.0-147-generic
    * node:cl-worker36
    * disk:1012932
    * datadisk:3372
    * volume_size:1.8T
    * volume_used:990G
    * cpu_list:0-223
  * worker 2
    * RAM:1081853997056
    * CPU:Intel(R) Xeon(R) Gold 6438Y+
    * Cores:128
    * host:6.8.0-137-generic
    * node:cl-worker37
    * disk:615290
    * datadisk:3436
    * volume_size:879G
    * volume_used:601G
    * cpu_list:0-127
  * resources_total: 12.25 CPU, 48.5 GiB RAM requested in 4 pods
    * sut: 1 x, 0.25 CPU, 0.5 GiB RAM
    * worker: 3 x, 12.0 CPU, 48.0 GiB RAM
  * load_durability: relaxed
  * eval_parameters
    * code:1796657937
    * BEXHOMA_REPLICAS:3
    * BEXHOMA_WORKERS:3
    * ddl_tablets:true
* scylladbcluster-2-1-1-1 uses docker image scylladb/scylla:2026.4.0
  * RAM:1081742733312
  * CPU:AMD EPYC 7502 32-Core Processor
  * Cores:128
  * host:6.8.0-146-generic
  * node:cl-worker29
  * disk:1298262
  * datadisk:11
  * volume_size:1.8T
  * volume_used:1.3T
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
    * disk:1298269
    * datadisk:2698
    * volume_size:1.8T
    * volume_used:1.3T
    * cpu_list:0-127
  * worker 1
    * RAM:2164173156352
    * CPU:INTEL(R) XEON(R) PLATINUM 8570
    * Cores:224
    * host:6.8.0-147-generic
    * node:cl-worker36
    * disk:1012160
    * datadisk:2634
    * volume_size:1.8T
    * volume_used:989G
    * cpu_list:0-223
  * worker 2
    * RAM:1081853997056
    * CPU:Intel(R) Xeon(R) Gold 6438Y+
    * Cores:128
    * host:6.8.0-137-generic
    * node:cl-worker37
    * disk:614425
    * datadisk:2570
    * volume_size:879G
    * volume_used:601G
    * cpu_list:0-127
  * resources_total: 12.25 CPU, 48.5 GiB RAM requested in 4 pods
    * sut: 1 x, 0.25 CPU, 0.5 GiB RAM
    * worker: 3 x, 12.0 CPU, 48.0 GiB RAM
  * load_durability: relaxed
  * eval_parameters
    * code:1796657937
    * BEXHOMA_REPLICAS:3
    * BEXHOMA_WORKERS:3
    * ddl_tablets:false

### Ingestion
* ScyllaDBCluster-1: 8 of 8 units ok
* ScyllaDBCluster-2: 8 of 8 units ok

### SUT Container Restarts
* bexhoma-sut-scylladbcluster-1-1796657937-7c94c65c94-bjg5b: 0
* bx-w-scylladbcluster-1-1796657937-0: 0
* bx-w-scylladbcluster-1-1796657937-1: 0
* bx-w-scylladbcluster-1-1796657937-2: 0
* bexhoma-sut-scylladbcluster-2-1796657937-777444886f-rd5xv: 0
* bx-w-scylladbcluster-2-1796657937-0: 0
* bx-w-scylladbcluster-2-1796657937-1: 0
* bx-w-scylladbcluster-2-1796657937-2: 0

### Workflow

#### Actual

* DBMS ScyllaDBCluster-1 - Experiment 1 Client 1: ycsb (1 pods)
* DBMS ScyllaDBCluster-2 - Experiment 1 Client 1: ycsb (1 pods)

#### Planned

* DBMS ScyllaDBCluster-1 - Experiment 1 Client 1: ycsb (1 pods)
* DBMS ScyllaDBCluster-2 - Experiment 1 Client 1: ycsb (1 pods)

### Loading

#### Per Connection

| connection                |   experiment_run |   threads |   target |   pod_count |   errors |   [OVERALL].Throughput(ops/sec) |   [OVERALL].RunTime(ms) |   [INSERT].Return=OK |   [INSERT].99thPercentileLatency(us) |   SF |   Throughput [SF/h] |
|:--------------------------|-----------------:|----------:|---------:|------------:|---------:|--------------------------------:|------------------------:|---------------------:|-------------------------------------:|-----:|--------------------:|
| scylladbcluster-1-1-0-1-1 |             1.00 |      8.00 | 24576.00 |        8.00 |     0.00 |                         7019.32 |                17808.00 |            125000.00 |                              5735.00 | 1.00 |              202.16 |
| scylladbcluster-1-1-0-1-2 |             1.00 |      8.00 | 24576.00 |        8.00 |     0.00 |                         6696.67 |                18666.00 |            125000.00 |                              6167.00 | 1.00 |              192.86 |
| scylladbcluster-1-1-0-1-3 |             1.00 |      8.00 | 24576.00 |        8.00 |     0.00 |                         7220.43 |                17312.00 |            125000.00 |                              6387.00 | 1.00 |              207.95 |
| scylladbcluster-1-1-0-1-4 |             1.00 |      8.00 | 24576.00 |        8.00 |     0.00 |                         6968.84 |                17937.00 |            125000.00 |                              6567.00 | 1.00 |              200.70 |
| scylladbcluster-1-1-0-1-5 |             1.00 |      8.00 | 24576.00 |        8.00 |     0.00 |                         8920.92 |                14012.00 |            125000.00 |                              5611.00 | 1.00 |              256.92 |
| scylladbcluster-1-1-0-1-6 |             1.00 |      8.00 | 24576.00 |        8.00 |     0.00 |                         7932.98 |                15757.00 |            125000.00 |                              5655.00 | 1.00 |              228.47 |
| scylladbcluster-1-1-0-1-7 |             1.00 |      8.00 | 24576.00 |        8.00 |     0.00 |                         7123.72 |                17547.00 |            125000.00 |                              6787.00 | 1.00 |              205.16 |
| scylladbcluster-1-1-0-1-8 |             1.00 |      8.00 | 24576.00 |        8.00 |     0.00 |                         8404.49 |                14873.00 |            125000.00 |                              4239.00 | 1.00 |              242.05 |
| scylladbcluster-2-1-0-1-1 |             1.00 |      8.00 | 24576.00 |        8.00 |     0.00 |                         5170.20 |                24177.00 |            125000.00 |                              9255.00 | 1.00 |              148.90 |
| scylladbcluster-2-1-0-1-2 |             1.00 |      8.00 | 24576.00 |        8.00 |     0.00 |                         5503.21 |                22714.00 |            125000.00 |                             10559.00 | 1.00 |              158.49 |
| scylladbcluster-2-1-0-1-3 |             1.00 |      8.00 | 24576.00 |        8.00 |     0.00 |                         6214.89 |                20113.00 |            125000.00 |                              4455.00 | 1.00 |              178.99 |
| scylladbcluster-2-1-0-1-4 |             1.00 |      8.00 | 24576.00 |        8.00 |     0.00 |                         5072.02 |                24645.00 |            125000.00 |                              6211.00 | 1.00 |              146.07 |
| scylladbcluster-2-1-0-1-5 |             1.00 |      8.00 | 24576.00 |        8.00 |     0.00 |                         7269.56 |                17195.00 |            125000.00 |                              7459.00 | 1.00 |              209.36 |
| scylladbcluster-2-1-0-1-6 |             1.00 |      8.00 | 24576.00 |        8.00 |     0.00 |                         5282.29 |                23664.00 |            125000.00 |                             10975.00 | 1.00 |              152.13 |
| scylladbcluster-2-1-0-1-7 |             1.00 |      8.00 | 24576.00 |        8.00 |     0.00 |                         6273.53 |                19925.00 |            125000.00 |                              8447.00 | 1.00 |              180.68 |
| scylladbcluster-2-1-0-1-8 |             1.00 |      8.00 | 24576.00 |        8.00 |     0.00 |                         5498.13 |                22735.00 |            125000.00 |                             10087.00 | 1.00 |              158.35 |

#### Per Run

| DBMS                |   experiment_run |   threads |    target |   pod_count |   errors |   SF |   Throughput [SF/h] |   [OVERALL].Throughput(ops/sec) |   [OVERALL].RunTime(ms) |   [INSERT].Return=OK |   [INSERT].99thPercentileLatency(us) |
|:--------------------|-----------------:|----------:|----------:|------------:|---------:|-----:|--------------------:|--------------------------------:|------------------------:|---------------------:|-------------------------------------:|
| ScyllaDBCluster-1-1 |             1.00 |     64.00 | 196608.00 |        8.00 |     0.00 | 1.00 |              192.86 |                        60287.37 |                18666.00 |           1000000.00 |                              5893.50 |
| ScyllaDBCluster-2-1 |             1.00 |     64.00 | 196608.00 |        8.00 |     0.00 | 1.00 |              146.07 |                        46283.82 |                24645.00 |           1000000.00 |                              8431.00 |

### Benchmarking

#### Per Connection

| connection                | phase                 | job                     |   experiment_run |   client |   benchmark_run |   child |   threads |   target |   errors |   [OVERALL].Throughput(ops/sec) |   [OVERALL].RunTime(ms) |   [READ].Return=OK |   [READ].99thPercentileLatency(us) |   [UPDATE].Return=OK |   [UPDATE].99thPercentileLatency(us) |
|:--------------------------|:----------------------|:------------------------|-----------------:|---------:|----------------:|--------:|----------:|---------:|---------:|--------------------------------:|------------------------:|-------------------:|-----------------------------------:|---------------------:|-------------------------------------:|
| scylladbcluster-1-1-1-1-1 | scylladbcluster-1-1-1 | scylladbcluster-1-1-1-1 |                1 |        1 |               1 |       1 |       128 |    65536 |        0 |                        62934.25 |                79448.00 |            2500263 |                            4175.00 |              2499737 |                              4287.00 |
| scylladbcluster-2-1-1-1-1 | scylladbcluster-2-1-1 | scylladbcluster-2-1-1-1 |                1 |        1 |               1 |       1 |       128 |    65536 |        0 |                        62973.88 |                79398.00 |            2501330 |                            3955.00 |              2498670 |                              4115.00 |

#### Per Phase

| DBMS                  | phase                 |   experiment_run |   client |   benchmark_run |   pod_count |   threads |   target |   errors |   [OVERALL].Throughput(ops/sec) |   [OVERALL].RunTime(ms) |   [READ].Return=OK |   [READ].99thPercentileLatency(us) |   [UPDATE].Return=OK |   [UPDATE].99thPercentileLatency(us) |
|:----------------------|:----------------------|-----------------:|---------:|----------------:|------------:|----------:|---------:|---------:|--------------------------------:|------------------------:|-------------------:|-----------------------------------:|---------------------:|-------------------------------------:|
| scylladbcluster-1-1-1 | scylladbcluster-1-1-1 |                1 |        1 |               1 |           1 |       128 |    65536 |        0 |                        62934.25 |                79448.00 |            2500263 |                            4175.00 |              2499737 |                              4287.00 |
| scylladbcluster-2-1-1 | scylladbcluster-2-1-1 |                1 |        1 |               1 |           1 |       128 |    65536 |        0 |                        62973.88 |                79398.00 |            2501330 |                            3955.00 |              2498670 |                              4115.00 |

#### Reset

| phase                 | job                     |   experiment_run |   client |   benchmark_run |   time_reset | reset_failed   |
|:----------------------|:------------------------|-----------------:|---------:|----------------:|-------------:|:---------------|
| scylladbcluster-1-1-1 | scylladbcluster-1-1-1-1 |                1 |        1 |               1 |         3.00 |                |
| scylladbcluster-2-1-1 | scylladbcluster-2-1-1-1 |                1 |        1 |               1 |         3.00 |                |

### Monitoring

### Loading phase: component worker

| DBMS                    |   CPU [CPUs] |   Max CPU |   Max RAM [Gb] |   Max RAM Cached [Gb] |
|:------------------------|-------------:|----------:|---------------:|----------------------:|
| scylladbcluster-1-1-1-1 |       228.10 |      6.62 |          15.89 |                 15.90 |
| scylladbcluster-2-1-1-1 |       235.01 |      7.11 |          17.69 |                 17.69 |

### Benchmarking phase: component worker

| DBMS                    |   CPU [CPUs] |   Max CPU |   Max RAM [Gb] |   Max RAM Cached [Gb] |
|:------------------------|-------------:|----------:|---------------:|----------------------:|
| scylladbcluster-1-1-1-1 |       406.33 |      8.44 |          22.77 |                 22.80 |
| scylladbcluster-2-1-1-1 |       481.81 |      8.35 |          23.45 |                 23.46 |

### Application Metrics

#### Loading phase: component worker

| DBMS                    |   Read Requests [ops/s] |   Write Requests [ops/s] |   Read Latency p99, Slowest Shard [ms] |   Write Latency p99, Slowest Shard [ms] |   Read and Write Timeouts [count] |
|:------------------------|------------------------:|-------------------------:|---------------------------------------:|----------------------------------------:|----------------------------------:|
| scylladbcluster-1-1-1-1 |                   35.27 |                  1201.07 |                                   0.64 |                                    6.14 |                              0.00 |
| scylladbcluster-2-1-1-1 |                   51.30 |                 19265.90 |                                   0.64 |                                    3.07 |                              0.00 |

#### Benchmarking phase: component worker

| DBMS                    |   Read Requests [ops/s] |   Write Requests [ops/s] |   Read Latency p99, Slowest Shard [ms] |   Write Latency p99, Slowest Shard [ms] |   Read and Write Timeouts [count] |
|:------------------------|------------------------:|-------------------------:|---------------------------------------:|----------------------------------------:|----------------------------------:|
| scylladbcluster-1-1-1-1 |                32799.53 |                 32789.00 |                                   1.54 |                                    1.02 |                              0.00 |
| scylladbcluster-2-1-1-1 |                33085.23 |                 33048.77 |                                   1.54 |                                    1.02 |                              0.00 |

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
* TEST passed: All expected metrics present (112 metric files)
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
