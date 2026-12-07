## Show Summary

### Workload
YCSB SF=1
* Type: ycsb
* Duration: 987s 
* Code: 1796660011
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
  * Experiment is limited to DBMS ['Cassandra', 'ScyllaDB'].
  * Import is handled by 8 processes (pods).
  * Loading is fixed to cl-worker38.
  * Benchmarking is fixed to cl-worker38.
  * Workers are fixed to cl-worker36, cl-worker37, cl-worker29.
  * Database uses ephemeral storage of size 50Gi.
  * Loading is tested with [64] threads, split into [8] pods.
  * Benchmarking is tested with [128] threads, split into [1] pods.
  * Benchmarking is run as [1] times the number of benchmarking pods.
  * Experiment is run once.
  * Maximum DBMS across the whole cluster is 1.
  * Loading of a configuration is aborted when its SUT and loading pods stay idle (below 0.05 CPUs) for 15 minutes.
  * Distributed DBMS uses 3 worker nodes, 3 replicas and 0 shards per node.
  * SUT requests 8 CPU and 16Gi RAM. CPU limit is 8. RAM limit is 16Gi.

### Connections
* cassandracluster-1-1-1-1 uses docker image cassandra:5.0.9
  * RAM:1081742733312
  * CPU:AMD EPYC 7502 32-Core Processor
  * Cores:128
  * host:6.8.0-146-generic
  * node:cl-worker29
  * disk:1302785
  * datadisk:1
  * volume_size:1.8T
  * volume_used:1.3T
  * cpu_list:0-127
  * args:['-c', 'while true; do echo hello; sleep 10;done']
  * requests_cpu:8
  * requests_memory:16Gi
  * limits_cpu:8
  * limits_memory:16Gi
  * worker 0
    * RAM:1081742733312
    * CPU:AMD EPYC 7502 32-Core Processor
    * Cores:128
    * host:6.8.0-146-generic
    * node:cl-worker29
    * disk:1302785
    * datadisk:1123
    * volume_size:1.8T
    * volume_used:1.3T
    * cpu_list:0-127
  * worker 1
    * RAM:2164173156352
    * CPU:INTEL(R) XEON(R) PLATINUM 8570
    * Cores:224
    * host:6.8.0-147-generic
    * node:cl-worker36
    * disk:1011584
    * datadisk:1123
    * volume_size:1.8T
    * volume_used:988G
    * cpu_list:0-223
  * worker 2
    * RAM:1081853997056
    * CPU:Intel(R) Xeon(R) Gold 6438Y+
    * Cores:128
    * host:6.8.0-137-generic
    * node:cl-worker37
    * disk:613823
    * datadisk:1123
    * volume_size:879G
    * volume_used:600G
    * cpu_list:0-127
  * resources_total: 24.25 CPU, 48.5 GiB RAM requested in 4 pods
    * sut: 1 x, 0.25 CPU, 0.5 GiB RAM
    * worker: 3 x, 24.0 CPU, 48.0 GiB RAM
  * load_durability: relaxed
  * eval_parameters
    * code:1796660011
    * BEXHOMA_REPLICAS:3
    * BEXHOMA_WORKERS:3
* scylladbcluster-1-1-1-1 uses docker image scylladb/scylla:2026.4.0
  * RAM:1081742733312
  * CPU:AMD EPYC 7502 32-Core Processor
  * Cores:128
  * host:6.8.0-146-generic
  * node:cl-worker29
  * disk:1307126
  * datadisk:11
  * volume_size:1.8T
  * volume_used:1.3T
  * cpu_list:0-127
  * args:['-c', 'while true; do echo hello; sleep 10;done']
  * requests_cpu:8
  * requests_memory:16Gi
  * limits_cpu:8
  * limits_memory:16Gi
  * worker 0
    * RAM:1081742733312
    * CPU:AMD EPYC 7502 32-Core Processor
    * Cores:128
    * host:6.8.0-146-generic
    * node:cl-worker29
    * disk:1307126
    * datadisk:3372
    * volume_size:1.8T
    * volume_used:1.3T
    * cpu_list:0-127
  * worker 1
    * RAM:2164173156352
    * CPU:INTEL(R) XEON(R) PLATINUM 8570
    * Cores:224
    * host:6.8.0-147-generic
    * node:cl-worker36
    * disk:1013594
    * datadisk:3340
    * volume_size:1.8T
    * volume_used:990G
    * cpu_list:0-223
  * worker 2
    * RAM:1081853997056
    * CPU:Intel(R) Xeon(R) Gold 6438Y+
    * Cores:128
    * host:6.8.0-137-generic
    * node:cl-worker37
    * disk:616131
    * datadisk:3436
    * volume_size:879G
    * volume_used:602G
    * cpu_list:0-127
  * resources_total: 24.25 CPU, 48.5 GiB RAM requested in 4 pods
    * sut: 1 x, 0.25 CPU, 0.5 GiB RAM
    * worker: 3 x, 24.0 CPU, 48.0 GiB RAM
  * load_durability: relaxed
  * eval_parameters
    * code:1796660011
    * BEXHOMA_REPLICAS:3
    * BEXHOMA_WORKERS:3

### Ingestion
* CassandraCluster-1: 8 of 8 units ok
* ScyllaDBCluster-1: 8 of 8 units ok

### SUT Container Restarts
* bexhoma-sut-cassandracluster-1-1796660011-76d46bc569-jfk7f: 0
* bx-w-cassandracluster-1-1796660011-0: 0
* bx-w-cassandracluster-1-1796660011-1: 0
* bx-w-cassandracluster-1-1796660011-2: 0
* bexhoma-sut-scylladbcluster-1-1796660011-856bd8ff55-tplsz: 0
* bx-w-scylladbcluster-1-1796660011-0: 0
* bx-w-scylladbcluster-1-1796660011-1: 0
* bx-w-scylladbcluster-1-1796660011-2: 0

### Workflow

#### Actual

* DBMS CassandraCluster-1 - Experiment 1 Client 1: ycsb (1 pods)
* DBMS ScyllaDBCluster-1 - Experiment 1 Client 1: ycsb (1 pods)

#### Planned

* DBMS CassandraCluster-1 - Experiment 1 Client 1: ycsb (1 pods)
* DBMS ScyllaDBCluster-1 - Experiment 1 Client 1: ycsb (1 pods)

### Loading

#### Per Connection

| connection                 |   experiment_run |   threads |   target |   pod_count |   errors |   [OVERALL].Throughput(ops/sec) |   [OVERALL].RunTime(ms) |   [INSERT].Return=OK |   [INSERT].99thPercentileLatency(us) |   SF |   Throughput [SF/h] |
|:---------------------------|-----------------:|----------:|---------:|------------:|---------:|--------------------------------:|------------------------:|---------------------:|-------------------------------------:|-----:|--------------------:|
| cassandracluster-1-1-0-1-1 |             1.00 |      8.00 | 24576.00 |        8.00 |     0.00 |                         2390.19 |                52297.00 |            125000.00 |                             83263.00 | 1.00 |               68.84 |
| cassandracluster-1-1-0-1-2 |             1.00 |      8.00 | 24576.00 |        8.00 |     0.00 |                         2331.52 |                53613.00 |            125000.00 |                             83071.00 | 1.00 |               67.15 |
| cassandracluster-1-1-0-1-3 |             1.00 |      8.00 | 24576.00 |        8.00 |     0.00 |                         2330.26 |                53642.00 |            125000.00 |                             83007.00 | 1.00 |               67.11 |
| cassandracluster-1-1-0-1-4 |             1.00 |      8.00 | 24576.00 |        8.00 |     0.00 |                         2318.25 |                53920.00 |            125000.00 |                             83071.00 | 1.00 |               66.77 |
| cassandracluster-1-1-0-1-5 |             1.00 |      8.00 | 24576.00 |        8.00 |     0.00 |                         2397.12 |                52146.00 |            125000.00 |                             83007.00 | 1.00 |               69.04 |
| cassandracluster-1-1-0-1-6 |             1.00 |      8.00 | 24576.00 |        8.00 |     0.00 |                         2308.40 |                54150.00 |            125000.00 |                             82879.00 | 1.00 |               66.48 |
| cassandracluster-1-1-0-1-7 |             1.00 |      8.00 | 24576.00 |        8.00 |     0.00 |                         2337.10 |                53485.00 |            125000.00 |                             82943.00 | 1.00 |               67.31 |
| cassandracluster-1-1-0-1-8 |             1.00 |      8.00 | 24576.00 |        8.00 |     0.00 |                         2284.61 |                54714.00 |            125000.00 |                             83071.00 | 1.00 |               65.80 |
| scylladbcluster-1-1-0-1-1  |             1.00 |      8.00 | 24576.00 |        8.00 |     0.00 |                         7704.16 |                16225.00 |            125000.00 |                              5711.00 | 1.00 |              221.88 |
| scylladbcluster-1-1-0-1-2  |             1.00 |      8.00 | 24576.00 |        8.00 |     0.00 |                         6573.41 |                19016.00 |            125000.00 |                              6715.00 | 1.00 |              189.31 |
| scylladbcluster-1-1-0-1-3  |             1.00 |      8.00 | 24576.00 |        8.00 |     0.00 |                         7233.80 |                17280.00 |            125000.00 |                              7151.00 | 1.00 |              208.33 |
| scylladbcluster-1-1-0-1-4  |             1.00 |      8.00 | 24576.00 |        8.00 |     0.00 |                         7237.15 |                17272.00 |            125000.00 |                              7187.00 | 1.00 |              208.43 |
| scylladbcluster-1-1-0-1-5  |             1.00 |      8.00 | 24576.00 |        8.00 |     0.00 |                         7148.17 |                17487.00 |            125000.00 |                              6575.00 | 1.00 |              205.87 |
| scylladbcluster-1-1-0-1-6  |             1.00 |      8.00 | 24576.00 |        8.00 |     0.00 |                         9270.93 |                13483.00 |            125000.00 |                              5959.00 | 1.00 |              267.00 |
| scylladbcluster-1-1-0-1-7  |             1.00 |      8.00 | 24576.00 |        8.00 |     0.00 |                         7927.95 |                15767.00 |            125000.00 |                              6971.00 | 1.00 |              228.32 |
| scylladbcluster-1-1-0-1-8  |             1.00 |      8.00 | 24576.00 |        8.00 |     0.00 |                         7381.60 |                16934.00 |            125000.00 |                              6715.00 | 1.00 |              212.59 |

#### Per Run

| DBMS                 |   experiment_run |   threads |    target |   pod_count |   errors |   SF |   Throughput [SF/h] |   [OVERALL].Throughput(ops/sec) |   [OVERALL].RunTime(ms) |   [INSERT].Return=OK |   [INSERT].99thPercentileLatency(us) |
|:---------------------|-----------------:|----------:|----------:|------------:|---------:|-----:|--------------------:|--------------------------------:|------------------------:|---------------------:|-------------------------------------:|
| CassandraCluster-1-1 |             1.00 |     64.00 | 196608.00 |        8.00 |     0.00 | 1.00 |               65.80 |                        18697.46 |                54714.00 |           1000000.00 |                             83039.00 |
| ScyllaDBCluster-1-1  |             1.00 |     64.00 | 196608.00 |        8.00 |     0.00 | 1.00 |              189.31 |                        60477.17 |                19016.00 |           1000000.00 |                              6623.00 |

### Benchmarking

#### Per Connection

| connection                 | phase                  | job                      |   experiment_run |   client |   benchmark_run |   child |   threads |   target |   errors |   [OVERALL].Throughput(ops/sec) |   [OVERALL].RunTime(ms) |   [READ].Return=OK |   [READ].99thPercentileLatency(us) |   [UPDATE].Return=OK |   [UPDATE].99thPercentileLatency(us) |
|:---------------------------|:-----------------------|:-------------------------|-----------------:|---------:|----------------:|--------:|----------:|---------:|---------:|--------------------------------:|------------------------:|-------------------:|-----------------------------------:|---------------------:|-------------------------------------:|
| cassandracluster-1-1-1-1-1 | cassandracluster-1-1-1 | cassandracluster-1-1-1-1 |                1 |        1 |               1 |       1 |       128 |    65536 |        0 |                        62965.16 |                79409.00 |            2498946 |                           29823.00 |              2501054 |                             24735.00 |
| scylladbcluster-1-1-1-1-1  | scylladbcluster-1-1-1  | scylladbcluster-1-1-1-1  |                1 |        1 |               1 |       1 |       128 |    65536 |        0 |                        63032.63 |                79324.00 |            2498786 |                            4119.00 |              2501214 |                              4163.00 |

#### Per Phase

| DBMS                   | phase                  |   experiment_run |   client |   benchmark_run |   pod_count |   threads |   target |   errors |   [OVERALL].Throughput(ops/sec) |   [OVERALL].RunTime(ms) |   [READ].Return=OK |   [READ].99thPercentileLatency(us) |   [UPDATE].Return=OK |   [UPDATE].99thPercentileLatency(us) |
|:-----------------------|:-----------------------|-----------------:|---------:|----------------:|------------:|----------:|---------:|---------:|--------------------------------:|------------------------:|-------------------:|-----------------------------------:|---------------------:|-------------------------------------:|
| cassandracluster-1-1-1 | cassandracluster-1-1-1 |                1 |        1 |               1 |           1 |       128 |    65536 |        0 |                        62965.16 |                79409.00 |            2498946 |                           29823.00 |              2501054 |                             24735.00 |
| scylladbcluster-1-1-1  | scylladbcluster-1-1-1  |                1 |        1 |               1 |           1 |       128 |    65536 |        0 |                        63032.63 |                79324.00 |            2498786 |                            4119.00 |              2501214 |                              4163.00 |

#### Reset

| phase                  | job                      |   experiment_run |   client |   benchmark_run |   time_reset | reset_failed   |
|:-----------------------|:-------------------------|-----------------:|---------:|----------------:|-------------:|:---------------|
| cassandracluster-1-1-1 | cassandracluster-1-1-1-1 |                1 |        1 |               1 |         5.00 |                |
| scylladbcluster-1-1-1  | scylladbcluster-1-1-1-1  |                1 |        1 |               1 |         3.00 |                |

### Monitoring

### Loading phase: component worker

| DBMS                     |   CPU [CPUs] |   Max CPU |   Max RAM [Gb] |   Max RAM Cached [Gb] |
|:-------------------------|-------------:|----------:|---------------:|----------------------:|
| cassandracluster-1-1-1-1 |       688.68 |     12.46 |          14.76 |                 17.47 |
| scylladbcluster-1-1-1-1  |       216.47 |      4.23 |          15.89 |                 15.91 |

### Benchmarking phase: component worker

| DBMS                     |   CPU [CPUs] |   Max CPU |   Max RAM [Gb] |   Max RAM Cached [Gb] |
|:-------------------------|-------------:|----------:|---------------:|----------------------:|
| cassandracluster-1-1-1-1 |       981.00 |     16.70 |          14.89 |                 18.28 |
| scylladbcluster-1-1-1-1  |       573.01 |      7.83 |          24.54 |                 24.57 |

### Application Metrics

#### Loading phase: component worker

| DBMS                     |   Read Requests [ops/s] |   Write Requests [ops/s] |   Read Latency p99, Slowest Node [ms] |   Write Latency p99, Slowest Node [ms] |   Read and Write Timeouts [count] |
|:-------------------------|------------------------:|-------------------------:|--------------------------------------:|---------------------------------------:|----------------------------------:|
| cassandracluster-1-1-1-1 |                    1.17 |                 22867.83 |                                 24.60 |                                  88.15 |                              0.00 |

#### Benchmarking phase: component worker

| DBMS                     |   Read Requests [ops/s] |   Write Requests [ops/s] |   Read Latency p99, Slowest Node [ms] |   Write Latency p99, Slowest Node [ms] |   Read and Write Timeouts [count] |
|:-------------------------|------------------------:|-------------------------:|--------------------------------------:|---------------------------------------:|----------------------------------:|
| cassandracluster-1-1-1-1 |                36087.13 |                 36003.90 |                                 14.24 |                                  88.15 |                              0.00 |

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
* TEST passed: All expected metrics present (114 metric files)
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
