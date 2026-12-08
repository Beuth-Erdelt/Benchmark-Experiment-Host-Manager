## Show Summary

### Workload
YCSB SF=1
* Type: ycsb
* Duration: 271s 
* Code: 1796020009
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
  * Experiment uses bexhoma version 0.13.1.
  * System metrics are monitored by a cluster-wide installation for the SUT.
  * Application metrics are monitored by sidecar containers.
  * Experiment is limited to DBMS ['Aerospike'].
  * Import is handled by 8 processes (pods).
  * Loading is fixed to cl-worker38.
  * Benchmarking is fixed to cl-worker38.
  * Workers are fixed to cl-worker37, cl-worker29, cl-worker39.
  * Database uses ephemeral storage of size 50Gi.
  * Loading is tested with [64] threads, split into [8] pods.
  * Benchmarking is tested with [64] threads, split into [1] pods.
  * Benchmarking is run as [1] times the number of benchmarking pods.
  * Experiment is run once.
  * Distributed DBMS uses 3 worker nodes, 1 replicas and 0 shards per node.
  * SUT requests 4 CPU and 16Gi RAM. RAM limit is 16Gi.

### Connections
* aerospikecluster-1-1-1-1 uses docker image aerospike/aerospike-server:8.2.0.2
  * RAM:1081853997056
  * CPU:Intel(R) Xeon(R) Gold 6438Y+
  * Cores:128
  * host:6.8.0-137-generic
  * node:cl-worker37
  * disk:655883
  * datadisk:1
  * cpu_list:0-127
  * args:['-c', 'while true; do echo hello; sleep 10;done']
  * requests_cpu:4
  * requests_memory:16Gi
  * limits_memory:16Gi
  * worker 0
    * RAM:1081853997056
    * CPU:Intel(R) Xeon(R) Gold 6438Y+
    * Cores:128
    * host:6.8.0-137-generic
    * node:cl-worker37
    * disk:655883
    * datadisk:772
    * cpu_list:0-127
    * args:['--storage-engine=memory', '--filesize=', '--replication-factor=', '--service-threads=']
  * worker 1
    * RAM:540597825536
    * CPU:Intel(R) Xeon(R) 6767P
    * Cores:256
    * host:6.8.0-137-generic
    * node:cl-worker39
    * disk:266153
    * datadisk:758
    * cpu_list:0-255
    * args:['--storage-engine=memory', '--filesize=', '--replication-factor=', '--service-threads=']
  * worker 2
    * RAM:1081742733312
    * CPU:AMD EPYC 7502 32-Core Processor
    * Cores:128
    * host:6.8.0-146-generic
    * node:cl-worker29
    * disk:854062
    * datadisk:757
    * cpu_list:0-127
    * args:['--storage-engine=memory', '--filesize=', '--replication-factor=', '--service-threads=']
  * resources_total: 12.25 CPU, 48.5 GiB RAM requested in 4 pods
    * sut: 1 x, 0.25 CPU, 0.5 GiB RAM
    * worker: 3 x, 12.0 CPU, 48.0 GiB RAM
  * load_durability: relaxed
  * eval_parameters
    * code:1796020009
    * BEXHOMA_REPLICAS:1
    * BEXHOMA_WORKERS:3

### Ingestion
* AerospikeCluster-1: 8 of 8 units ok

### SUT Container Restarts
* bexhoma-sut-aerospikecluster-1-1796020009-6987fb7fbb-8t44t: 0
* bx-w-aerospikecluster-1-1796020009-0: 0
* bx-w-aerospikecluster-1-1796020009-1: 0
* bx-w-aerospikecluster-1-1796020009-2: 0

### Workflow

#### Actual

* DBMS AerospikeCluster-1 - Experiment 1 Client 1: ycsb (1 pods)

#### Planned

* DBMS AerospikeCluster-1 - Experiment 1 Client 1: ycsb (1 pods)

### Loading

#### Per Connection

| connection                 |   experiment_run |   threads |   target |   pod_count |   errors |   [OVERALL].Throughput(ops/sec) |   [OVERALL].RunTime(ms) |   [INSERT].Return=OK |   [INSERT].99thPercentileLatency(us) |   SF |   Throughput [SF/h] |
|:---------------------------|-----------------:|----------:|---------:|------------:|---------:|--------------------------------:|------------------------:|---------------------:|-------------------------------------:|-----:|--------------------:|
| aerospikecluster-1-1-0-1-1 |             1.00 |      8.00 | 24576.00 |        8.00 |     0.00 |                        19373.84 |                 6452.00 |            125000.00 |                               815.00 | 1.00 |              557.97 |
| aerospikecluster-1-1-0-1-2 |             1.00 |      8.00 | 24576.00 |        8.00 |     0.00 |                        16099.95 |                 7764.00 |            125000.00 |                               993.00 | 1.00 |              463.68 |
| aerospikecluster-1-1-0-1-3 |             1.00 |      8.00 | 24576.00 |        8.00 |     0.00 |                        18325.76 |                 6821.00 |            125000.00 |                              1017.00 | 1.00 |              527.78 |
| aerospikecluster-1-1-0-1-4 |             1.00 |      8.00 | 24576.00 |        8.00 |     0.00 |                        17862.25 |                 6998.00 |            125000.00 |                              1006.00 | 1.00 |              514.43 |
| aerospikecluster-1-1-0-1-5 |             1.00 |      8.00 | 24576.00 |        8.00 |     0.00 |                        17269.96 |                 7238.00 |            125000.00 |                               916.00 | 1.00 |              497.37 |
| aerospikecluster-1-1-0-1-6 |             1.00 |      8.00 | 24576.00 |        8.00 |     0.00 |                        17926.29 |                 6973.00 |            125000.00 |                               904.00 | 1.00 |              516.28 |
| aerospikecluster-1-1-0-1-7 |             1.00 |      8.00 | 24576.00 |        8.00 |     0.00 |                        16620.13 |                 7521.00 |            125000.00 |                               972.00 | 1.00 |              478.66 |
| aerospikecluster-1-1-0-1-8 |             1.00 |      8.00 | 24576.00 |        8.00 |     0.00 |                        19251.50 |                 6493.00 |            125000.00 |                               859.00 | 1.00 |              554.44 |

#### Per Run

| DBMS                 |   experiment_run |   threads |    target |   pod_count |   errors |   SF |   Throughput [SF/h] |   [OVERALL].Throughput(ops/sec) |   [OVERALL].RunTime(ms) |   [INSERT].Return=OK |   [INSERT].99thPercentileLatency(us) |
|:---------------------|-----------------:|----------:|----------:|------------:|---------:|-----:|--------------------:|--------------------------------:|------------------------:|---------------------:|-------------------------------------:|
| AerospikeCluster-1-1 |             1.00 |     64.00 | 196608.00 |        8.00 |     0.00 | 1.00 |              463.68 |                       142729.67 |                 7764.00 |           1000000.00 |                               935.25 |

### Benchmarking

#### Per Connection

| connection                 | phase                  | job                      |   experiment_run |   client |   benchmark_run |   child |   threads |   target |   errors |   [OVERALL].Throughput(ops/sec) |   [OVERALL].RunTime(ms) |   [READ].Return=OK |   [READ].99thPercentileLatency(us) |   [UPDATE].Return=OK |   [UPDATE].99thPercentileLatency(us) |
|:---------------------------|:-----------------------|:-------------------------|-----------------:|---------:|----------------:|--------:|----------:|---------:|---------:|--------------------------------:|------------------------:|-------------------:|-----------------------------------:|---------------------:|-------------------------------------:|
| aerospikecluster-1-1-1-1-1 | aerospikecluster-1-1-1 | aerospikecluster-1-1-1-1 |                1 |        1 |               1 |       1 |        64 |    65536 |        0 |                        64932.54 |                77003.00 |            2497765 |                             688.00 |              2502235 |                              1158.00 |

#### Per Phase

| DBMS                   | phase                  |   experiment_run |   client |   benchmark_run |   pod_count |   threads |   target |   errors |   [OVERALL].Throughput(ops/sec) |   [OVERALL].RunTime(ms) |   [READ].Return=OK |   [READ].99thPercentileLatency(us) |   [UPDATE].Return=OK |   [UPDATE].99thPercentileLatency(us) |
|:-----------------------|:-----------------------|-----------------:|---------:|----------------:|------------:|----------:|---------:|---------:|--------------------------------:|------------------------:|-------------------:|-----------------------------------:|---------------------:|-------------------------------------:|
| aerospikecluster-1-1-1 | aerospikecluster-1-1-1 |                1 |        1 |               1 |           1 |        64 |    65536 |        0 |                        64932.54 |                77003.00 |            2497765 |                             688.00 |              2502235 |                              1158.00 |

#### Reset

| phase                  | job                      |   experiment_run |   client |   benchmark_run |   time_reset | reset_failed   |
|:-----------------------|:-------------------------|-----------------:|---------:|----------------:|-------------:|:---------------|
| aerospikecluster-1-1-1 | aerospikecluster-1-1-1-1 |                1 |        1 |               1 |         5.00 |                |

### Monitoring

### Loading phase: component worker

| DBMS                     |   CPU [CPUs] |   Max CPU |   Max RAM [Gb] |   Max RAM Cached [Gb] |
|:-------------------------|-------------:|----------:|---------------:|----------------------:|
| aerospikecluster-1-1-1-1 |       273.80 |      7.95 |           3.16 |                  5.53 |

### Benchmarking phase: component worker

| DBMS                     |   CPU [CPUs] |   Max CPU |   Max RAM [Gb] |   Max RAM Cached [Gb] |
|:-------------------------|-------------:|----------:|---------------:|----------------------:|
| aerospikecluster-1-1-1-1 |       470.22 |      9.33 |           4.96 |                  9.01 |

### Missing Monitoring Metrics
* CPU Throttling Rate [s/s] for connection aerospikecluster-1-1-1-1 (bexhoma-metrics-aerospikecluster-1-1-1-1-workerbenchmarking.log, expected: series exists only while non-zero)
* CPU Throttled Time [s] for connection aerospikecluster-1-1-1-1 (bexhoma-metrics-aerospikecluster-1-1-1-1-workerbenchmarking.log, expected: series exists only while non-zero)
* CPU Throttling Rate [s/s] for connection aerospikecluster-1-1-1-1 (bexhoma-metrics-aerospikecluster-1-1-1-1-workerloading.log, expected: series exists only while non-zero)
* CPU Throttled Time [s] for connection aerospikecluster-1-1-1-1 (bexhoma-metrics-aerospikecluster-1-1-1-1-workerloading.log, expected: series exists only while non-zero)

### Application Metrics

#### Loading phase: component worker

| DBMS                     |   Read Requests [ops/s] |   Write Requests [ops/s] |   Read and Write Errors [count] |   Read and Write Timeouts [count] |   Records without Replicas [count] |
|:-------------------------|------------------------:|-------------------------:|--------------------------------:|----------------------------------:|-----------------------------------:|
| aerospikecluster-1-1-1-1 |                    0.00 |                 33333.33 |                            0.00 |                              0.00 |                         1000000.00 |

#### Benchmarking phase: component worker

| DBMS                     |   Read Requests [ops/s] |   Write Requests [ops/s] |   Read and Write Errors [count] |   Read and Write Timeouts [count] |   Records without Replicas [count] |
|:-------------------------|------------------------:|-------------------------:|--------------------------------:|----------------------------------:|-----------------------------------:|
| aerospikecluster-1-1-1-1 |                32752.87 |                 32797.97 |                            0.00 |                              0.00 |                         1000000.00 |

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
* TEST passed: All expected metrics present (48 metric files)
* TEST skipped: Monitoring metrics missing (series exists only while non-zero)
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
