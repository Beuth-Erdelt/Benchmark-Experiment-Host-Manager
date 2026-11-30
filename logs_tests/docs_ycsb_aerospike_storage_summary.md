## Show Summary

### Workload
YCSB SF=1
* Type: ycsb
* Duration: 468s 
* Code: 1796001355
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
  * SUT is fixed to cl-worker37.
  * Database is persisted to disk of type nvme and size 50Gi. Persistent storage is removed at experiment start.
  * Loading is tested with [64] threads, split into [8] pods.
  * Benchmarking is tested with [128] threads, split into [1] pods.
  * Benchmarking is run as [1] times the number of benchmarking pods.
  * Experiment is run 2 times.
  * Deployment parameter overrides: [({'kind': 'deployment', 'workload': 'bexhoma-deployment-aerospike', 'config': '', 'container': 'dbms', 'param': 'storage_engine', 'target': 'container'}, 'device')].
  * SUT requests 4 CPU and 16Gi RAM. RAM limit is 16Gi.

### Connections
* aerospike-1-1-1-1 uses docker image aerospike/aerospike-server:8.2.0.2
  * RAM:1081853997056
  * CPU:Intel(R) Xeon(R) Gold 6438Y+
  * Cores:128
  * host:6.8.0-137-generic
  * node:cl-worker37
  * disk:579928
  * datadisk:1139
  * volume_size:49G
  * volume_used:1.2G
  * cpu_list:0-127
  * args:['--storage-engine=device', '--filesize=', '--replication-factor=', '--service-threads=']
  * requests_cpu:4
  * requests_memory:16Gi
  * limits_memory:16Gi
  * resources_total: 4.0 CPU, 16.0 GiB RAM requested in 1 pods
    * sut: 1 x, 4.0 CPU, 16.0 GiB RAM
  * load_durability: relaxed
  * eval_parameters
    * code:1796001355
* aerospike-1-2-1-1 uses docker image aerospike/aerospike-server:8.2.0.2
  * RAM:1081853997056
  * CPU:Intel(R) Xeon(R) Gold 6438Y+
  * Cores:128
  * host:6.8.0-137-generic
  * node:cl-worker37
  * disk:580568
  * datadisk:1945
  * volume_size:49G
  * volume_used:1.9G
  * cpu_list:0-127
  * args:['--storage-engine=device', '--filesize=', '--replication-factor=', '--service-threads=']
  * requests_cpu:4
  * requests_memory:16Gi
  * limits_memory:16Gi
  * resources_total: 4.0 CPU, 16.0 GiB RAM requested in 1 pods
    * sut: 1 x, 4.0 CPU, 16.0 GiB RAM
  * load_durability: relaxed
  * eval_parameters
    * code:1796001355

### Inherited Loading
* loading skipped, loading times copied from an earlier repetition: Aerospike-1-2

### Data Parameters of Reused Volumes
* Aerospike-1: loading values of the volume: script=Schema, indexing=Checks, insert_order=hashed

### Ingestion
* Aerospike-1: 8 of 8 units ok

### SUT Container Restarts
* bexhoma-sut-aerospike-1-1796001355-59d5794c95-9fkqg: 0
* bexhoma-sut-aerospike-1-1796001355-54db4456c7-wdkhp: 0

### Workflow

#### Actual

* DBMS Aerospike-1 - Experiment 1 Client 1: ycsb (1 pods)
* DBMS Aerospike-1 - Experiment 2 Client 1: ycsb (1 pods)

#### Planned

* DBMS Aerospike-1 - Experiment 1 Client 1: ycsb (1 pods)
* DBMS Aerospike-1 - Experiment 2 Client 1: ycsb (1 pods)

### Loading

#### Per Connection

| connection          |   experiment_run |   threads |   target |   pod_count |   errors |   [OVERALL].Throughput(ops/sec) |   [OVERALL].RunTime(ms) |   [INSERT].Return=OK |   [INSERT].99thPercentileLatency(us) |   SF |   Throughput [SF/h] |
|:--------------------|-----------------:|----------:|---------:|------------:|---------:|--------------------------------:|------------------------:|---------------------:|-------------------------------------:|-----:|--------------------:|
| aerospike-1-1-0-1-1 |             1.00 |      8.00 | 24576.00 |        8.00 |     0.00 |                        23607.18 |                 5295.00 |            125000.00 |                               384.00 | 1.00 |              679.89 |
| aerospike-1-1-0-1-2 |             1.00 |      8.00 | 24576.00 |        8.00 |     0.00 |                        23714.67 |                 5271.00 |            125000.00 |                               333.00 | 1.00 |              682.98 |
| aerospike-1-1-0-1-3 |             1.00 |      8.00 | 24576.00 |        8.00 |     0.00 |                        23669.76 |                 5281.00 |            125000.00 |                               323.00 | 1.00 |              681.69 |
| aerospike-1-1-0-1-4 |             1.00 |      8.00 | 24576.00 |        8.00 |     0.00 |                        23678.73 |                 5279.00 |            125000.00 |                               365.00 | 1.00 |              681.95 |
| aerospike-1-1-0-1-5 |             1.00 |      8.00 | 24576.00 |        8.00 |     0.00 |                        23656.32 |                 5284.00 |            125000.00 |                               284.00 | 1.00 |              681.30 |
| aerospike-1-1-0-1-6 |             1.00 |      8.00 | 24576.00 |        8.00 |     0.00 |                        23696.68 |                 5275.00 |            125000.00 |                               315.00 | 1.00 |              682.46 |
| aerospike-1-1-0-1-7 |             1.00 |      8.00 | 24576.00 |        8.00 |     0.00 |                        23687.70 |                 5277.00 |            125000.00 |                               342.00 | 1.00 |              682.21 |
| aerospike-1-1-0-1-8 |             1.00 |      8.00 | 24576.00 |        8.00 |     0.00 |                        23696.68 |                 5275.00 |            125000.00 |                               357.00 | 1.00 |              682.46 |

#### Per Run

| DBMS          |   experiment_run |   threads |    target |   pod_count |   errors |   SF |   Throughput [SF/h] |   [OVERALL].Throughput(ops/sec) |   [OVERALL].RunTime(ms) |   [INSERT].Return=OK |   [INSERT].99thPercentileLatency(us) |
|:--------------|-----------------:|----------:|----------:|------------:|---------:|-----:|--------------------:|--------------------------------:|------------------------:|---------------------:|-------------------------------------:|
| Aerospike-1-1 |             1.00 |     64.00 | 196608.00 |        8.00 |     0.00 | 1.00 |              679.89 |                       189407.72 |                 5295.00 |           1000000.00 |                               337.88 |

### Benchmarking

#### Per Connection

| connection          | phase           | job               |   experiment_run |   client |   benchmark_run |   child |   threads |   target |   errors |   [OVERALL].Throughput(ops/sec) |   [OVERALL].RunTime(ms) |   [READ].Return=OK |   [READ].99thPercentileLatency(us) |   [UPDATE].Return=OK |   [UPDATE].99thPercentileLatency(us) |
|:--------------------|:----------------|:------------------|-----------------:|---------:|----------------:|--------:|----------:|---------:|---------:|--------------------------------:|------------------------:|-------------------:|-----------------------------------:|---------------------:|-------------------------------------:|
| aerospike-1-1-1-1-1 | aerospike-1-1-1 | aerospike-1-1-1-1 |                1 |        1 |               1 |       1 |       128 |    65536 |        0 |                        65011.90 |                76909.00 |            2499827 |                             334.00 |              2500173 |                               332.00 |
| aerospike-1-2-1-1-1 | aerospike-1-2-1 | aerospike-1-2-1-1 |                2 |        1 |               1 |       1 |       128 |    65536 |        0 |                        64995.84 |                76928.00 |            2500996 |                             230.00 |              2499004 |                               224.00 |

#### Per Phase

| DBMS            | phase           |   experiment_run |   client |   benchmark_run |   pod_count |   threads |   target |   errors |   [OVERALL].Throughput(ops/sec) |   [OVERALL].RunTime(ms) |   [READ].Return=OK |   [READ].99thPercentileLatency(us) |   [UPDATE].Return=OK |   [UPDATE].99thPercentileLatency(us) |
|:----------------|:----------------|-----------------:|---------:|----------------:|------------:|----------:|---------:|---------:|--------------------------------:|------------------------:|-------------------:|-----------------------------------:|---------------------:|-------------------------------------:|
| aerospike-1-1-1 | aerospike-1-1-1 |                1 |        1 |               1 |           1 |       128 |    65536 |        0 |                        65011.90 |                76909.00 |            2499827 |                             334.00 |              2500173 |                               332.00 |
| aerospike-1-2-1 | aerospike-1-2-1 |                2 |        1 |               1 |           1 |       128 |    65536 |        0 |                        64995.84 |                76928.00 |            2500996 |                             230.00 |              2499004 |                               224.00 |

#### Reset

| phase           | job               |   experiment_run |   client |   benchmark_run |   time_reset | reset_failed   |
|:----------------|:------------------|-----------------:|---------:|----------------:|-------------:|:---------------|
| aerospike-1-1-1 | aerospike-1-1-1-1 |                1 |        1 |               1 |         3.00 |                |
| aerospike-1-2-1 | aerospike-1-2-1-1 |                2 |        1 |               1 |         3.00 |                |

### Monitoring

### Loading phase: SUT deployment

| DBMS              |   CPU [CPUs] |   Max CPU |   Max RAM [Gb] |   Max RAM Cached [Gb] |
|:------------------|-------------:|----------:|---------------:|----------------------:|
| aerospike-1-1-1-1 |        49.88 |      1.78 |           0.56 |                  1.68 |

### Benchmarking phase: SUT deployment

| DBMS              |   CPU [CPUs] |   Max CPU |   Max RAM [Gb] |   Max RAM Cached [Gb] |
|:------------------|-------------:|----------:|---------------:|----------------------:|
| aerospike-1-1-1-1 |       123.30 |      1.55 |           0.63 |                  2.53 |
| aerospike-1-2-1-1 |       146.31 |      3.31 |           0.65 |                  2.64 |

### Missing Monitoring Metrics
* CPU Throttling Rate [s/s] for connection aerospike-1-1-1-1 (bexhoma-metrics-aerospike-1-1-1-1-benchmarking.log, expected: series exists only while non-zero)
* CPU Throttled Time [s] for connection aerospike-1-1-1-1 (bexhoma-metrics-aerospike-1-1-1-1-benchmarking.log, expected: series exists only while non-zero)
* CPU Throttling Rate [s/s] for connection aerospike-1-1-1-1 (bexhoma-metrics-aerospike-1-1-1-1-loading.log, expected: series exists only while non-zero)
* CPU Throttled Time [s] for connection aerospike-1-1-1-1 (bexhoma-metrics-aerospike-1-1-1-1-loading.log, expected: series exists only while non-zero)
* CPU Throttling Rate [s/s] for connection aerospike-1-2-1-1 (bexhoma-metrics-aerospike-1-2-1-1-benchmarking.log, expected: series exists only while non-zero)
* CPU Throttled Time [s] for connection aerospike-1-2-1-1 (bexhoma-metrics-aerospike-1-2-1-1-benchmarking.log, expected: series exists only while non-zero)

### Application Metrics

#### Loading phase: SUT deployment

| DBMS              |   Read Requests [ops/s] |   Write Requests [ops/s] |   Read and Write Errors [count] |   Read and Write Timeouts [count] |   Records without Replicas [count] |
|:------------------|------------------------:|-------------------------:|--------------------------------:|----------------------------------:|-----------------------------------:|
| aerospike-1-1-1-1 |                    0.00 |                 33333.33 |                            0.00 |                              0.00 |                         1000000.00 |

#### Benchmarking phase: SUT deployment

| DBMS              |   Read Requests [ops/s] |   Write Requests [ops/s] |   Read and Write Errors [count] |   Read and Write Timeouts [count] |   Records without Replicas [count] |
|:------------------|------------------------:|-------------------------:|--------------------------------:|----------------------------------:|-----------------------------------:|
| aerospike-1-1-1-1 |                32763.20 |                 32772.17 |                            0.00 |                              0.00 |                         1000000.00 |
| aerospike-1-2-1-1 |                32774.60 |                 32760.47 |                            0.00 |                              0.00 |                         1000000.00 |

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
* TEST passed: All expected metrics present (111 metric files)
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
