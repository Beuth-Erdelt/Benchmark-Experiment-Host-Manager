## Show Summary

### Workload
YCSB SF=1
* Type: ycsb
* Duration: 484s 
* Code: 1796537686
* YCSB driver runs the experiment.
* This experiment compares run time and resource consumption of YCSB queries.
  * Workload is 'A'.
  * Number of rows to insert is 1000000.
  * Ordering of inserts is hashed.
  * Number of operations is 1000000.
  * Batch size is ''.
  * Target is based on multiples of '16384'.
  * Factors for loading are [4].
  * Factors for benchmarking are [1]. A reset script (e.g. CHECKPOINT/VACUUM) runs before each benchmarking round.
  * Status is logged every 10s.
  * Load durability is relaxed (-xld; restored after the load).
  * Experiment uses bexhoma version 0.13.5.
  * Experiment is limited to DBMS ['Dragonfly'].
  * Import is handled by 8 processes (pods).
  * Loading is fixed to cl-worker38.
  * Benchmarking is fixed to cl-worker38.
  * SUT is fixed to cl-worker36.
  * Loading is tested with [64] threads, split into [8] pods.
  * Benchmarking is tested with [128] threads, split into [1] pods.
  * Benchmarking is run as [1, 2] times the number of benchmarking pods.
  * Experiment is run once.
  * Maximum DBMS across the whole cluster is 10.
  * Loading is not checked for idleness: that needs monitoring (-m or -mc).
  * Distributed DBMS uses 3 worker nodes, 1 replicas and 0 shards per node.
  * SUT requests 4 CPU and 16Gi RAM.

### Connections
* dragonflycluster-1-1-1-1 uses docker image docker.dragonflydb.io/dragonflydb/dragonfly:v2.0.2
  * RAM:2164173156352
  * CPU:INTEL(R) XEON(R) PLATINUM 8570
  * Cores:224
  * host:6.8.0-147-generic
  * node:cl-worker36
  * disk:930919
  * datadisk:1
  * volume_size:1.8T
  * volume_used:910G
  * cpu_list:0-223
  * requests_cpu:4
  * requests_memory:16Gi
  * worker 0
    * RAM:1077381263360
    * CPU:AMD EPYC 7742 64-Core Processor
    * Cores:256
    * host:6.8.0-137-generic
    * node:cl-worker27
    * disk:525442
    * datadisk:1086
    * volume_size:1.8T
    * volume_used:514G
    * cpu_list:0-255
  * worker 1
    * RAM:540590792704
    * CPU:AMD EPYC 7352 24-Core Processor
    * Cores:96
    * host:6.8.0-146-generic
    * node:cl-worker25
    * disk:143973
    * datadisk:1086
    * volume_size:219G
    * volume_used:141G
    * cpu_list:0-95
  * worker 2
    * RAM:540597825536
    * CPU:Intel(R) Xeon(R) 6767P
    * Cores:256
    * host:6.8.0-137-generic
    * node:cl-worker39
    * disk:146227
    * datadisk:1086
    * volume_size:439G
    * volume_used:143G
    * cpu_list:0-255
  * resources_total: 13.0 CPU, 49.0 GiB RAM requested in 4 pods
    * sut: 1 x, 1.0 CPU, 1.0 GiB RAM
    * worker: 3 x, 12.0 CPU, 48.0 GiB RAM
  * load_durability: relaxed
  * eval_parameters
    * code:1796537686
    * BEXHOMA_REPLICAS:1
    * BEXHOMA_WORKERS:3
* dragonflycluster-1-1-2-1 uses docker image docker.dragonflydb.io/dragonflydb/dragonfly:v2.0.2
  * RAM:2164173156352
  * CPU:INTEL(R) XEON(R) PLATINUM 8570
  * Cores:224
  * host:6.8.0-147-generic
  * node:cl-worker36
  * disk:931139
  * datadisk:1
  * volume_size:1.8T
  * volume_used:910G
  * cpu_list:0-223
  * requests_cpu:4
  * requests_memory:16Gi
  * worker 0
    * RAM:1077381263360
    * CPU:AMD EPYC 7742 64-Core Processor
    * Cores:256
    * host:6.8.0-137-generic
    * node:cl-worker27
    * disk:523570
    * datadisk:1086
    * volume_size:1.8T
    * volume_used:512G
    * cpu_list:0-255
  * worker 1
    * RAM:540590792704
    * CPU:AMD EPYC 7352 24-Core Processor
    * Cores:96
    * host:6.8.0-146-generic
    * node:cl-worker25
    * disk:143974
    * datadisk:1086
    * volume_size:219G
    * volume_used:141G
    * cpu_list:0-95
  * worker 2
    * RAM:540597825536
    * CPU:Intel(R) Xeon(R) 6767P
    * Cores:256
    * host:6.8.0-137-generic
    * node:cl-worker39
    * disk:146228
    * datadisk:1086
    * volume_size:439G
    * volume_used:143G
    * cpu_list:0-255
  * resources_total: 13.0 CPU, 49.0 GiB RAM requested in 4 pods
    * sut: 1 x, 1.0 CPU, 1.0 GiB RAM
    * worker: 3 x, 12.0 CPU, 48.0 GiB RAM
  * load_durability: relaxed
  * eval_parameters
    * code:1796537686
    * BEXHOMA_REPLICAS:1
    * BEXHOMA_WORKERS:3

### Ingestion
* DragonflyCluster-1: 8 of 8 units ok

### SUT Container Restarts
* bexhoma-sut-dragonflycluster-1-1796537686-dd8785b69-hm6fr: 0
* bx-w-dragonflycluster-1-1796537686-0: 0
* bx-w-dragonflycluster-1-1796537686-1: 0
* bx-w-dragonflycluster-1-1796537686-2: 0

### Workflow

#### Actual

* DBMS DragonflyCluster-1 - Experiment 1 Client 1: ycsb (1 pods)
* DBMS DragonflyCluster-1 - Experiment 1 Client 2: ycsb (2 pods)

#### Planned

* DBMS DragonflyCluster-1 - Experiment 1 Client 1: ycsb (1 pods)
* DBMS DragonflyCluster-1 - Experiment 1 Client 2: ycsb (2 pods)

### Loading

#### Per Connection

| connection                 |   experiment_run |   threads |   target |   pod_count |   errors |   [OVERALL].Throughput(ops/sec) |   [OVERALL].RunTime(ms) |   [INSERT].Return=OK |   [INSERT].99thPercentileLatency(us) |   SF |   Throughput [SF/h] |
|:---------------------------|-----------------:|----------:|---------:|------------:|---------:|--------------------------------:|------------------------:|---------------------:|-------------------------------------:|-----:|--------------------:|
| dragonflycluster-1-1-0-1-1 |             1.00 |      8.00 |  8192.00 |        8.00 |     0.00 |                         8159.27 |                15320.00 |            125000.00 |                               638.00 | 1.00 |              234.99 |
| dragonflycluster-1-1-0-1-2 |             1.00 |      8.00 |  8192.00 |        8.00 |     0.00 |                         8159.80 |                15319.00 |            125000.00 |                               640.00 | 1.00 |              235.00 |
| dragonflycluster-1-1-0-1-3 |             1.00 |      8.00 |  8192.00 |        8.00 |     0.00 |                         8163.53 |                15312.00 |            125000.00 |                               649.00 | 1.00 |              235.11 |
| dragonflycluster-1-1-0-1-4 |             1.00 |      8.00 |  8192.00 |        8.00 |     0.00 |                         8162.47 |                15314.00 |            125000.00 |                               778.00 | 1.00 |              235.08 |
| dragonflycluster-1-1-0-1-5 |             1.00 |      8.00 |  8192.00 |        8.00 |     0.00 |                         8157.67 |                15323.00 |            125000.00 |                               637.00 | 1.00 |              234.94 |
| dragonflycluster-1-1-0-1-6 |             1.00 |      8.00 |  8192.00 |        8.00 |     0.00 |                         8160.87 |                15317.00 |            125000.00 |                               746.00 | 1.00 |              235.03 |
| dragonflycluster-1-1-0-1-7 |             1.00 |      8.00 |  8192.00 |        8.00 |     0.00 |                         8158.74 |                15321.00 |            125000.00 |                               631.00 | 1.00 |              234.97 |
| dragonflycluster-1-1-0-1-8 |             1.00 |      8.00 |  8192.00 |        8.00 |     0.00 |                         8157.67 |                15323.00 |            125000.00 |                               754.00 | 1.00 |              234.94 |

#### Per Run

| DBMS                 |   experiment_run |   threads |   target |   pod_count |   errors |   SF |   Throughput [SF/h] |   [OVERALL].Throughput(ops/sec) |   [OVERALL].RunTime(ms) |   [INSERT].Return=OK |   [INSERT].99thPercentileLatency(us) |
|:---------------------|-----------------:|----------:|---------:|------------:|---------:|-----:|--------------------:|--------------------------------:|------------------------:|---------------------:|-------------------------------------:|
| DragonflyCluster-1-1 |             1.00 |     64.00 | 65536.00 |        8.00 |     0.00 | 1.00 |              234.94 |                        65280.01 |                15323.00 |           1000000.00 |                               684.12 |

### Benchmarking

#### Per Connection

| connection                 | phase                  | job                      |   experiment_run |   client |   benchmark_run |   child |   threads |   target |   errors |   [OVERALL].Throughput(ops/sec) |   [OVERALL].RunTime(ms) |   [READ].Return=OK |   [READ].99thPercentileLatency(us) |   [UPDATE].Return=OK |   [UPDATE].99thPercentileLatency(us) |
|:---------------------------|:-----------------------|:-------------------------|-----------------:|---------:|----------------:|--------:|----------:|---------:|---------:|--------------------------------:|------------------------:|-------------------:|-----------------------------------:|---------------------:|-------------------------------------:|
| dragonflycluster-1-1-1-1-1 | dragonflycluster-1-1-1 | dragonflycluster-1-1-1-1 |                1 |        1 |               1 |       1 |       128 |    16384 |        0 |                        16343.07 |                61188.00 |             499682 |                             385.00 |               500318 |                               372.00 |
| dragonflycluster-1-1-2-1-1 | dragonflycluster-1-1-2 | dragonflycluster-1-1-2-1 |                1 |        2 |               1 |       1 |       128 |    16384 |        0 |                        16235.87 |                30796.00 |             249728 |                            1205.00 |               250272 |                              1201.00 |
| dragonflycluster-1-1-2-1-2 | dragonflycluster-1-1-2 | dragonflycluster-1-1-2-1 |                1 |        2 |               1 |       2 |       128 |    16384 |        0 |                        16239.57 |                30789.00 |             249765 |                            1164.00 |               250235 |                              1183.00 |

#### Per Phase

| DBMS                   | phase                  |   experiment_run |   client |   benchmark_run |   pod_count |   threads |   target |   errors |   [OVERALL].Throughput(ops/sec) |   [OVERALL].RunTime(ms) |   [READ].Return=OK |   [READ].99thPercentileLatency(us) |   [UPDATE].Return=OK |   [UPDATE].99thPercentileLatency(us) |
|:-----------------------|:-----------------------|-----------------:|---------:|----------------:|------------:|----------:|---------:|---------:|--------------------------------:|------------------------:|-------------------:|-----------------------------------:|---------------------:|-------------------------------------:|
| dragonflycluster-1-1-1 | dragonflycluster-1-1-1 |                1 |        1 |               1 |           1 |       128 |    16384 |        0 |                        16343.07 |                61188.00 |             499682 |                             385.00 |               500318 |                               372.00 |
| dragonflycluster-1-1-2 | dragonflycluster-1-1-2 |                1 |        2 |               1 |           2 |       256 |    32768 |        0 |                        32475.44 |                30796.00 |             499493 |                            1205.00 |               500507 |                              1201.00 |

#### Reset

| phase                  | job                      |   experiment_run |   client |   benchmark_run |   time_reset | reset_failed   |
|:-----------------------|:-------------------------|-----------------:|---------:|----------------:|-------------:|:---------------|
| dragonflycluster-1-1-1 | dragonflycluster-1-1-1-1 |                1 |        1 |               1 |        26.00 |                |
| dragonflycluster-1-1-2 | dragonflycluster-1-1-2-1 |                1 |        2 |               1 |        26.00 |                |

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
