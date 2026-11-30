## Show Summary

### Workload
YCSB SF=3
* Type: ycsb
* Duration: 355s 
* Code: 1796000978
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
  * Experiment uses bexhoma version 0.13.1.
  * System metrics are monitored by a cluster-wide installation for the SUT.
  * Application metrics are monitored by sidecar containers.
  * Experiment is limited to DBMS ['Aerospike'].
  * Import is handled by 8 processes (pods).
  * Loading is fixed to cl-worker38.
  * Benchmarking is fixed to cl-worker38.
  * SUT is fixed to cl-worker37.
  * Database uses ephemeral storage of size 50Gi.
  * Loading is tested with [64] threads, split into [8] pods.
  * Benchmarking is tested with [128] threads, split into [1] pods.
  * Benchmarking is run as [1] times the number of benchmarking pods.
  * Experiment is run once.
  * SUT requests 4 CPU and 16Gi RAM. RAM limit is 16Gi.

### Connections
* aerospike-1-1-1-1 uses docker image aerospike/aerospike-server:8.2.0.2
  * RAM:1081853997056
  * CPU:Intel(R) Xeon(R) Gold 6438Y+
  * Cores:128
  * host:6.8.0-137-generic
  * node:cl-worker37
  * disk:583797
  * datadisk:3397
  * cpu_list:0-127
  * args:['--storage-engine=memory', '--filesize=', '--replication-factor=', '--service-threads=']
  * requests_cpu:4
  * requests_memory:16Gi
  * limits_memory:16Gi
  * resources_total: 4.0 CPU, 16.0 GiB RAM requested in 1 pods
    * sut: 1 x, 4.0 CPU, 16.0 GiB RAM
  * load_durability: relaxed
  * eval_parameters
    * code:1796000978

### Ingestion
* Aerospike-1: 8 of 8 units ok

### SUT Container Restarts
* bexhoma-sut-aerospike-1-1796000978-595cf5dd8-8dbt8: 0

### Workflow

#### Actual

* DBMS Aerospike-1 - Experiment 1 Client 1: ycsb (1 pods)

#### Planned

* DBMS Aerospike-1 - Experiment 1 Client 1: ycsb (1 pods)

### Loading

#### Per Connection

| connection          |   experiment_run |   threads |   target |   pod_count |   errors |   [OVERALL].Throughput(ops/sec) |   [OVERALL].RunTime(ms) |   [INSERT].Return=OK |   [INSERT].99thPercentileLatency(us) |   SF |   Throughput [SF/h] |
|:--------------------|-----------------:|----------:|---------:|------------:|---------:|--------------------------------:|------------------------:|---------------------:|-------------------------------------:|-----:|--------------------:|
| aerospike-1-1-0-1-1 |             1.00 |      8.00 | 24576.00 |        8.00 |     0.00 |                        24243.60 |                15468.00 |            375000.00 |                               263.00 | 3.00 |              698.22 |
| aerospike-1-1-0-1-2 |             1.00 |      8.00 | 24576.00 |        8.00 |     0.00 |                        24263.99 |                15455.00 |            375000.00 |                               223.00 | 3.00 |              698.80 |
| aerospike-1-1-0-1-3 |             1.00 |      8.00 | 24576.00 |        8.00 |     0.00 |                        24281.27 |                15444.00 |            375000.00 |                               243.00 | 3.00 |              699.30 |
| aerospike-1-1-0-1-4 |             1.00 |      8.00 | 24576.00 |        8.00 |     0.00 |                        24257.71 |                15459.00 |            375000.00 |                               266.00 | 3.00 |              698.62 |
| aerospike-1-1-0-1-5 |             1.00 |      8.00 | 24576.00 |        8.00 |     0.00 |                        24265.56 |                15454.00 |            375000.00 |                               260.00 | 3.00 |              698.85 |
| aerospike-1-1-0-1-6 |             1.00 |      8.00 | 24576.00 |        8.00 |     0.00 |                        24240.47 |                15470.00 |            375000.00 |                               225.00 | 3.00 |              698.13 |
| aerospike-1-1-0-1-7 |             1.00 |      8.00 | 24576.00 |        8.00 |     0.00 |                        24254.58 |                15461.00 |            375000.00 |                               261.00 | 3.00 |              698.53 |
| aerospike-1-1-0-1-8 |             1.00 |      8.00 | 24576.00 |        8.00 |     0.00 |                        24259.28 |                15458.00 |            375000.00 |                               270.00 | 3.00 |              698.67 |

#### Per Run

| DBMS          |   experiment_run |   threads |    target |   pod_count |   errors |   SF |   Throughput [SF/h] |   [OVERALL].Throughput(ops/sec) |   [OVERALL].RunTime(ms) |   [INSERT].Return=OK |   [INSERT].99thPercentileLatency(us) |
|:--------------|-----------------:|----------:|----------:|------------:|---------:|-----:|--------------------:|--------------------------------:|------------------------:|---------------------:|-------------------------------------:|
| Aerospike-1-1 |             1.00 |     64.00 | 196608.00 |        8.00 |     0.00 | 3.00 |              698.13 |                       194066.47 |                15470.00 |           3000000.00 |                               251.38 |

### Benchmarking

#### Per Connection

| connection          | phase           | job               |   experiment_run |   client |   benchmark_run |   child |   threads |   target |   errors |   [OVERALL].Throughput(ops/sec) |   [OVERALL].RunTime(ms) |   [READ].Return=OK |   [READ].99thPercentileLatency(us) |   [UPDATE].Return=OK |   [UPDATE].99thPercentileLatency(us) |
|:--------------------|:----------------|:------------------|-----------------:|---------:|----------------:|--------:|----------:|---------:|---------:|--------------------------------:|------------------------:|-------------------:|-----------------------------------:|---------------------:|-------------------------------------:|
| aerospike-1-1-1-1-1 | aerospike-1-1-1 | aerospike-1-1-1-1 |                1 |        1 |               1 |       1 |       128 |    65536 |        0 |                        65295.89 |               153149.00 |            5002077 |                             221.00 |              4997923 |                               222.00 |

#### Per Phase

| DBMS            | phase           |   experiment_run |   client |   benchmark_run |   pod_count |   threads |   target |   errors |   [OVERALL].Throughput(ops/sec) |   [OVERALL].RunTime(ms) |   [READ].Return=OK |   [READ].99thPercentileLatency(us) |   [UPDATE].Return=OK |   [UPDATE].99thPercentileLatency(us) |
|:----------------|:----------------|-----------------:|---------:|----------------:|------------:|----------:|---------:|---------:|--------------------------------:|------------------------:|-------------------:|-----------------------------------:|---------------------:|-------------------------------------:|
| aerospike-1-1-1 | aerospike-1-1-1 |                1 |        1 |               1 |           1 |       128 |    65536 |        0 |                        65295.89 |               153149.00 |            5002077 |                             221.00 |              4997923 |                               222.00 |

#### Reset

| phase           | job               |   experiment_run |   client |   benchmark_run |   time_reset | reset_failed   |
|:----------------|:------------------|-----------------:|---------:|----------------:|-------------:|:---------------|
| aerospike-1-1-1 | aerospike-1-1-1-1 |                1 |        1 |               1 |         3.00 |                |

### Monitoring

### Loading phase: SUT deployment

| DBMS              |   CPU [CPUs] |   Max CPU |   Max RAM [Gb] |   Max RAM Cached [Gb] |
|:------------------|-------------:|----------:|---------------:|----------------------:|
| aerospike-1-1-1-1 |       108.01 |      2.19 |           3.81 |                  7.13 |

### Benchmarking phase: SUT deployment

| DBMS              |   CPU [CPUs] |   Max CPU |   Max RAM [Gb] |   Max RAM Cached [Gb] |
|:------------------|-------------:|----------:|---------------:|----------------------:|
| aerospike-1-1-1-1 |       214.54 |      1.47 |           6.31 |                 12.05 |

### Missing Monitoring Metrics
* CPU Throttling Rate [s/s] for connection aerospike-1-1-1-1 (bexhoma-metrics-aerospike-1-1-1-1-benchmarking.log, expected: series exists only while non-zero)
* CPU Throttled Time [s] for connection aerospike-1-1-1-1 (bexhoma-metrics-aerospike-1-1-1-1-benchmarking.log, expected: series exists only while non-zero)
* CPU Throttling Rate [s/s] for connection aerospike-1-1-1-1 (bexhoma-metrics-aerospike-1-1-1-1-loading.log, expected: series exists only while non-zero)
* CPU Throttled Time [s] for connection aerospike-1-1-1-1 (bexhoma-metrics-aerospike-1-1-1-1-loading.log, expected: series exists only while non-zero)

### Application Metrics

#### Loading phase: SUT deployment

| DBMS              |   Read Requests [ops/s] |   Write Requests [ops/s] |   Read and Write Errors [count] |   Read and Write Timeouts [count] |   Records without Replicas [count] |
|:------------------|------------------------:|-------------------------:|--------------------------------:|----------------------------------:|-----------------------------------:|
| aerospike-1-1-1-1 |                    0.00 |                 50349.73 |                            0.00 |                              0.00 |                         3000000.00 |

#### Benchmarking phase: SUT deployment

| DBMS              |   Read Requests [ops/s] |   Write Requests [ops/s] |   Read and Write Errors [count] |   Read and Write Timeouts [count] |   Records without Replicas [count] |
|:------------------|------------------------:|-------------------------:|--------------------------------:|----------------------------------:|-----------------------------------:|
| aerospike-1-1-1-1 |                32791.53 |                 32797.80 |                            0.00 |                              0.00 |                         3000000.00 |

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
