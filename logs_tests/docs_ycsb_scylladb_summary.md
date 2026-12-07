## Show Summary

### Workload
YCSB SF=1
* Type: ycsb
* Duration: 226s 
* Code: 1796655913
* YCSB driver runs the experiment.
* This experiment compares run time and resource consumption of YCSB queries.
  * Workload is 'A'.
  * Number of rows to insert is 1000000.
  * Ordering of inserts is hashed.
  * Number of operations is 1000000.
  * Batch size is ''.
  * Target is based on multiples of '16384'.
  * Factors for loading are [12].
  * Factors for benchmarking are [4]. A reset script (e.g. CHECKPOINT/VACUUM) runs before each benchmarking round.
  * Status is logged every 10s.
  * Load durability is relaxed (-xld; restored after the load).
  * Experiment uses bexhoma version 0.13.5.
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
  * Loading is not checked for idleness: that needs monitoring (-m or -mc).
  * SUT requests 4 CPU and 16Gi RAM. CPU limit is 8. RAM limit is 16Gi.

### Connections
* scylladb-1-1-1-1 uses docker image scylladb/scylla:2026.4.0
  * RAM:2164173156352
  * CPU:INTEL(R) XEON(R) PLATINUM 8570
  * Cores:224
  * host:6.8.0-147-generic
  * node:cl-worker36
  * disk:1012773
  * datadisk:3382
  * volume_size:1.8T
  * volume_used:990G
  * cpu_list:0-223
  * requests_cpu:4
  * requests_memory:16Gi
  * limits_cpu:8
  * limits_memory:16Gi
  * resources_total: 4.0 CPU, 16.0 GiB RAM requested in 1 pods
    * sut: 1 x, 4.0 CPU, 16.0 GiB RAM
  * load_durability: relaxed
  * eval_parameters
    * code:1796655913

### Ingestion
* ScyllaDB-1: 8 of 8 units ok

### SUT Container Restarts
* bexhoma-sut-scylladb-1-1796655913-788574b95c-sbb9k: 0

### Workflow

#### Actual

* DBMS ScyllaDB-1 - Experiment 1 Client 1: ycsb (1 pods)

#### Planned

* DBMS ScyllaDB-1 - Experiment 1 Client 1: ycsb (1 pods)

### Loading

#### Per Connection

| connection         |   experiment_run |   threads |   target |   pod_count |   errors |   [OVERALL].Throughput(ops/sec) |   [OVERALL].RunTime(ms) |   [INSERT].Return=OK |   [INSERT].99thPercentileLatency(us) |   SF |   Throughput [SF/h] |
|:-------------------|-----------------:|----------:|---------:|------------:|---------:|--------------------------------:|------------------------:|---------------------:|-------------------------------------:|-----:|--------------------:|
| scylladb-1-1-0-1-1 |             1.00 |      8.00 | 24576.00 |        8.00 |     0.00 |                         9026.57 |                13848.00 |            125000.00 |                              3593.00 | 1.00 |              259.97 |
| scylladb-1-1-0-1-2 |             1.00 |      8.00 | 24576.00 |        8.00 |     0.00 |                        10323.75 |                12108.00 |            125000.00 |                              3453.00 | 1.00 |              297.32 |
| scylladb-1-1-0-1-3 |             1.00 |      8.00 | 24576.00 |        8.00 |     0.00 |                        10454.13 |                11957.00 |            125000.00 |                              3671.00 | 1.00 |              301.08 |
| scylladb-1-1-0-1-4 |             1.00 |      8.00 | 24576.00 |        8.00 |     0.00 |                         9687.67 |                12903.00 |            125000.00 |                              3485.00 | 1.00 |              279.00 |
| scylladb-1-1-0-1-5 |             1.00 |      8.00 | 24576.00 |        8.00 |     0.00 |                        10262.73 |                12180.00 |            125000.00 |                              2937.00 | 1.00 |              295.57 |
| scylladb-1-1-0-1-6 |             1.00 |      8.00 | 24576.00 |        8.00 |     0.00 |                         9473.29 |                13195.00 |            125000.00 |                              3403.00 | 1.00 |              272.83 |
| scylladb-1-1-0-1-7 |             1.00 |      8.00 | 24576.00 |        8.00 |     0.00 |                        10202.42 |                12252.00 |            125000.00 |                              3115.00 | 1.00 |              293.83 |
| scylladb-1-1-0-1-8 |             1.00 |      8.00 | 24576.00 |        8.00 |     0.00 |                         9267.50 |                13488.00 |            125000.00 |                              3867.00 | 1.00 |              266.90 |

#### Per Run

| DBMS         |   experiment_run |   threads |    target |   pod_count |   errors |   SF |   Throughput [SF/h] |   [OVERALL].Throughput(ops/sec) |   [OVERALL].RunTime(ms) |   [INSERT].Return=OK |   [INSERT].99thPercentileLatency(us) |
|:-------------|-----------------:|----------:|----------:|------------:|---------:|-----:|--------------------:|--------------------------------:|------------------------:|---------------------:|-------------------------------------:|
| ScyllaDB-1-1 |             1.00 |     64.00 | 196608.00 |        8.00 |     0.00 | 1.00 |              259.97 |                        78698.05 |                13848.00 |           1000000.00 |                              3440.50 |

### Benchmarking

#### Per Connection

| connection         | phase          | job              |   experiment_run |   client |   benchmark_run |   child |   threads |   target |   errors |   [OVERALL].Throughput(ops/sec) |   [OVERALL].RunTime(ms) |   [READ].Return=OK |   [READ].99thPercentileLatency(us) |   [UPDATE].Return=OK |   [UPDATE].99thPercentileLatency(us) |
|:-------------------|:---------------|:-----------------|-----------------:|---------:|----------------:|--------:|----------:|---------:|---------:|--------------------------------:|------------------------:|-------------------:|-----------------------------------:|---------------------:|-------------------------------------:|
| scylladb-1-1-1-1-1 | scylladb-1-1-1 | scylladb-1-1-1-1 |                1 |        1 |               1 |       1 |       128 |    65536 |        0 |                        43303.17 |                23093.00 |             499845 |                            5639.00 |               500155 |                              6267.00 |

#### Per Phase

| DBMS           | phase          |   experiment_run |   client |   benchmark_run |   pod_count |   threads |   target |   errors |   [OVERALL].Throughput(ops/sec) |   [OVERALL].RunTime(ms) |   [READ].Return=OK |   [READ].99thPercentileLatency(us) |   [UPDATE].Return=OK |   [UPDATE].99thPercentileLatency(us) |
|:---------------|:---------------|-----------------:|---------:|----------------:|------------:|----------:|---------:|---------:|--------------------------------:|------------------------:|-------------------:|-----------------------------------:|---------------------:|-------------------------------------:|
| scylladb-1-1-1 | scylladb-1-1-1 |                1 |        1 |               1 |           1 |       128 |    65536 |        0 |                        43303.17 |                23093.00 |             499845 |                            5639.00 |               500155 |                              6267.00 |

#### Reset

| phase          | job              |   experiment_run |   client |   benchmark_run |   time_reset | reset_failed   |
|:---------------|:-----------------|-----------------:|---------:|----------------:|-------------:|:---------------|
| scylladb-1-1-1 | scylladb-1-1-1-1 |                1 |        1 |               1 |         1.00 |                |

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
