## Show Summary

### Workload
Hardware Benchmark (fio)
* Type: hardware
* Duration: 823s 
* Code: 1798037469
* fio/sysbench driver runs the experiment.
* This experiment measures raw hardware I/O (fio), CPU/memory (sysbench), single-connection network latency/throughput (sockperf), or many-connection network throughput (netperf) performance.
  * Benchmark tool: fio.
  * Test file size is '4G', duration per round is 60s.
  * I/O pattern(s) swept: ['write'].
  * Block size(s) swept: ['1M', '4M', '16M'].
  * Queue depth(s) swept: [4, 16].
  * I/O engine(s) swept: ['libaio'].
  * Fsync interval(s) swept: [0].
  * Fdatasync interval(s) swept: [0].
  * Overwrite (prefilled test file) swept: ['1'].
  * Load durability is relaxed (-xld; restored after the load).
  * Experiment uses bexhoma version 0.14.3.
  * System metrics are monitored by a cluster-wide installation for the SUT.
  * Experiment is limited to DBMS ['Hardware'].
  * Benchmarking is fixed to cl-worker38.
  * SUT is fixed to cl-worker36.
  * Database is persisted to disk of type nvme and size 50Gi. Persistent storage is removed at experiment start.
  * Benchmarking is tested with [1] threads, split into [1] pods.
  * Benchmarking is run as [1] times the number of benchmarking pods.
  * Experiment is run once.
  * Maximum DBMS across the whole cluster is 10.
  * Experiment is stopped and removed from the cluster at the first failed test (-ff).
  * Loading of a configuration is aborted when its SUT and loading pods stay idle (below 0.05 CPUs) for 15 minutes.
  * SUT requests 4 CPU and 16Gi RAM.

### Connections
* hardware-1-1-1-1 uses docker image bexhoma/sut_hardware:0.14.3
  * RAM:2164173156352
  * CPU:INTEL(R) XEON(R) PLATINUM 8570
  * Cores:224
  * host:6.8.0-147-generic
  * node:cl-worker36
  * disk:1411837
  * datadisk:1
  * volume_size:48.9G
  * volume_used:24.0K
  * cpu_list:0-223
  * requests_cpu:4
  * requests_memory:16Gi
  * resources_total: 4.0 CPU, 16.0 GiB RAM requested in 1 pods
    * sut: 1 x, 4.0 CPU, 16.0 GiB RAM
  * eval_parameters
    * code:1798037469
* hardware-1-1-2-1 uses docker image bexhoma/sut_hardware:0.14.3
  * RAM:2164173156352
  * CPU:INTEL(R) XEON(R) PLATINUM 8570
  * Cores:224
  * host:6.8.0-147-generic
  * node:cl-worker36
  * disk:1411838
  * datadisk:1
  * volume_size:48.9G
  * volume_used:32.0K
  * cpu_list:0-223
  * requests_cpu:4
  * requests_memory:16Gi
  * resources_total: 4.0 CPU, 16.0 GiB RAM requested in 1 pods
    * sut: 1 x, 4.0 CPU, 16.0 GiB RAM
  * eval_parameters
    * code:1798037469
* hardware-1-1-3-1 uses docker image bexhoma/sut_hardware:0.14.3
  * RAM:2164173156352
  * CPU:INTEL(R) XEON(R) PLATINUM 8570
  * Cores:224
  * host:6.8.0-147-generic
  * node:cl-worker36
  * disk:1411839
  * datadisk:1
  * volume_size:48.9G
  * volume_used:32.0K
  * cpu_list:0-223
  * requests_cpu:4
  * requests_memory:16Gi
  * resources_total: 4.0 CPU, 16.0 GiB RAM requested in 1 pods
    * sut: 1 x, 4.0 CPU, 16.0 GiB RAM
  * eval_parameters
    * code:1798037469
* hardware-1-1-4-1 uses docker image bexhoma/sut_hardware:0.14.3
  * RAM:2164173156352
  * CPU:INTEL(R) XEON(R) PLATINUM 8570
  * Cores:224
  * host:6.8.0-147-generic
  * node:cl-worker36
  * disk:1412037
  * datadisk:1
  * volume_size:48.9G
  * volume_used:32.0K
  * cpu_list:0-223
  * requests_cpu:4
  * requests_memory:16Gi
  * resources_total: 4.0 CPU, 16.0 GiB RAM requested in 1 pods
    * sut: 1 x, 4.0 CPU, 16.0 GiB RAM
  * eval_parameters
    * code:1798037469
* hardware-1-1-5-1 uses docker image bexhoma/sut_hardware:0.14.3
  * RAM:2164173156352
  * CPU:INTEL(R) XEON(R) PLATINUM 8570
  * Cores:224
  * host:6.8.0-147-generic
  * node:cl-worker36
  * disk:1411841
  * datadisk:1
  * volume_size:48.9G
  * volume_used:32.0K
  * cpu_list:0-223
  * requests_cpu:4
  * requests_memory:16Gi
  * resources_total: 4.0 CPU, 16.0 GiB RAM requested in 1 pods
    * sut: 1 x, 4.0 CPU, 16.0 GiB RAM
  * eval_parameters
    * code:1798037469
* hardware-1-1-6-1 uses docker image bexhoma/sut_hardware:0.14.3
  * RAM:2164173156352
  * CPU:INTEL(R) XEON(R) PLATINUM 8570
  * Cores:224
  * host:6.8.0-147-generic
  * node:cl-worker36
  * disk:1411842
  * datadisk:1
  * volume_size:48.9G
  * volume_used:32.0K
  * cpu_list:0-223
  * requests_cpu:4
  * requests_memory:16Gi
  * resources_total: 4.0 CPU, 16.0 GiB RAM requested in 1 pods
    * sut: 1 x, 4.0 CPU, 16.0 GiB RAM
  * eval_parameters
    * code:1798037469

### SUT Container Restarts
* bexhoma-sut-hardware-1-1798037469-8567494749-2v9hl: 0

### Workflow

#### Actual

* DBMS Hardware-1 - Experiment 1 Client 1: hardware (1 pods)
* DBMS Hardware-1 - Experiment 1 Client 2: hardware (1 pods)
* DBMS Hardware-1 - Experiment 1 Client 3: hardware (1 pods)
* DBMS Hardware-1 - Experiment 1 Client 4: hardware (1 pods)
* DBMS Hardware-1 - Experiment 1 Client 5: hardware (1 pods)
* DBMS Hardware-1 - Experiment 1 Client 6: hardware (1 pods)

#### Planned

* DBMS Hardware-1 - Experiment 1 Client 1: hardware (1 pods)
* DBMS Hardware-1 - Experiment 1 Client 2: hardware (1 pods)
* DBMS Hardware-1 - Experiment 1 Client 3: hardware (1 pods)
* DBMS Hardware-1 - Experiment 1 Client 4: hardware (1 pods)
* DBMS Hardware-1 - Experiment 1 Client 5: hardware (1 pods)
* DBMS Hardware-1 - Experiment 1 Client 6: hardware (1 pods)

### Benchmarking

#### Phase Factors

| phase          | configuration   |   client | benchmarking_parameters_HARDWARE_FIO_BS   |   benchmarking_parameters_HARDWARE_FIO_IODEPTH |
|:---------------|:----------------|---------:|:------------------------------------------|-----------------------------------------------:|
| hardware-1-1-1 | Hardware-1      |        1 | 1M                                        |                                              4 |
| hardware-1-1-2 | Hardware-1      |        2 | 1M                                        |                                             16 |
| hardware-1-1-3 | Hardware-1      |        3 | 4M                                        |                                              4 |
| hardware-1-1-4 | Hardware-1      |        4 | 4M                                        |                                             16 |
| hardware-1-1-5 | Hardware-1      |        5 | 16M                                       |                                              4 |
| hardware-1-1-6 | Hardware-1      |        6 | 16M                                       |                                             16 |

One row per phase, with only the setup that differs between phases; everything else is the same for all phases. Columns are named as in the connection parameters: `pods` is the number of benchmarker pods of the phase, `host_requests_*`/`host_limits_*` are the SUT's resources, `arg_*` its DBMS arguments.

#### Per Connection

| connection         | phase          | job              |   experiment_run |   client |   benchmark_run |   child |   duration | hardware_fio_rw   | hardware_fio_bs   |   hardware_fio_iodepth | hardware_fio_engine   |   hardware_fio_fsync |   hardware_fio_fdatasync |   hardware_fio_overwrite |   hardware_fio_rwmixread |   hardware_fio_numjobs |   hardware_fio_read_iops |   hardware_fio_write_iops |   hardware_fio_read_lat_p95_ms |   hardware_fio_write_lat_p95_ms |   hardware_fio_read_lat_p99_ms |   hardware_fio_write_lat_p99_ms |   threads |   errors |
|:-------------------|:---------------|:-----------------|-----------------:|---------:|----------------:|--------:|-----------:|:------------------|:------------------|-----------------------:|:----------------------|---------------------:|-------------------------:|-------------------------:|-------------------------:|-----------------------:|-------------------------:|--------------------------:|-------------------------------:|--------------------------------:|-------------------------------:|--------------------------------:|----------:|---------:|
| hardware-1-1-1-1-1 | hardware-1-1-1 | hardware-1-1-1-1 |                1 |        1 |               1 |       1 |         67 | write             | 1M                |                      4 | libaio                |                    0 |                        0 |                        1 |                       50 |                      1 |                     0.00 |                   1055.70 |                           0.00 |                            6.06 |                           0.00 |                            8.36 |         1 |        0 |
| hardware-1-1-2-1-1 | hardware-1-1-2 | hardware-1-1-2-1 |                1 |        2 |               1 |       1 |         67 | write             | 1M                |                     16 | libaio                |                    0 |                        0 |                        1 |                       50 |                      1 |                     0.00 |                   2610.69 |                           0.00 |                           11.34 |                           0.00 |                           15.66 |         1 |        0 |
| hardware-1-1-3-1-1 | hardware-1-1-3 | hardware-1-1-3-1 |                1 |        3 |               1 |       1 |         67 | write             | 4M                |                      4 | libaio                |                    0 |                        0 |                        1 |                       50 |                      1 |                     0.00 |                    494.88 |                           0.00 |                           13.30 |                           0.00 |                           17.96 |         1 |        0 |
| hardware-1-1-4-1-1 | hardware-1-1-4 | hardware-1-1-4-1 |                1 |        4 |               1 |       1 |         69 | write             | 4M                |                     16 | libaio                |                    0 |                        0 |                        1 |                       50 |                      1 |                     0.00 |                    676.46 |                           0.00 |                           50.59 |                           0.00 |                           67.63 |         1 |        0 |
| hardware-1-1-5-1-1 | hardware-1-1-5 | hardware-1-1-5-1 |                1 |        5 |               1 |       1 |         68 | write             | 16M               |                      4 | libaio                |                    0 |                        0 |                        1 |                       50 |                      1 |                     0.00 |                    155.82 |                           0.00 |                           39.58 |                           0.00 |                           82.31 |         1 |        0 |
| hardware-1-1-6-1-1 | hardware-1-1-6 | hardware-1-1-6-1 |                1 |        6 |               1 |       1 |         67 | write             | 16M               |                     16 | libaio                |                    0 |                        0 |                        1 |                       50 |                      1 |                     0.00 |                    171.47 |                           0.00 |                          154.14 |                           0.00 |                          181.40 |         1 |        0 |

#### Per Phase

| DBMS           | phase          |   experiment_run |   client |   benchmark_run |   pod_count |   duration | hardware_fio_rw   | hardware_fio_bs   |   hardware_fio_iodepth | hardware_fio_engine   |   hardware_fio_fsync |   hardware_fio_fdatasync |   hardware_fio_overwrite |   hardware_fio_rwmixread |   hardware_fio_read_iops |   hardware_fio_write_iops |   hardware_fio_read_lat_p95_ms |   hardware_fio_write_lat_p95_ms |   hardware_fio_read_lat_p99_ms |   hardware_fio_write_lat_p99_ms |   threads |   errors | hardware_type   |
|:---------------|:---------------|-----------------:|---------:|----------------:|------------:|-----------:|:------------------|:------------------|-----------------------:|:----------------------|---------------------:|-------------------------:|-------------------------:|-------------------------:|-------------------------:|--------------------------:|-------------------------------:|--------------------------------:|-------------------------------:|--------------------------------:|----------:|---------:|:----------------|
| hardware-1-1-1 | hardware-1-1-1 |                1 |        1 |               1 |           1 |         67 | write             | 1M                |                      4 | libaio                |                    0 |                        0 |                        1 |                       50 |                     0.00 |                   1055.70 |                           0.00 |                            6.06 |                           0.00 |                            8.36 |         1 |        0 | fio             |
| hardware-1-1-2 | hardware-1-1-2 |                1 |        2 |               1 |           1 |         67 | write             | 1M                |                     16 | libaio                |                    0 |                        0 |                        1 |                       50 |                     0.00 |                   2610.69 |                           0.00 |                           11.34 |                           0.00 |                           15.66 |         1 |        0 | fio             |
| hardware-1-1-3 | hardware-1-1-3 |                1 |        3 |               1 |           1 |         67 | write             | 4M                |                      4 | libaio                |                    0 |                        0 |                        1 |                       50 |                     0.00 |                    494.88 |                           0.00 |                           13.30 |                           0.00 |                           17.96 |         1 |        0 | fio             |
| hardware-1-1-4 | hardware-1-1-4 |                1 |        4 |               1 |           1 |         69 | write             | 4M                |                     16 | libaio                |                    0 |                        0 |                        1 |                       50 |                     0.00 |                    676.46 |                           0.00 |                           50.59 |                           0.00 |                           67.63 |         1 |        0 | fio             |
| hardware-1-1-5 | hardware-1-1-5 |                1 |        5 |               1 |           1 |         68 | write             | 16M               |                      4 | libaio                |                    0 |                        0 |                        1 |                       50 |                     0.00 |                    155.82 |                           0.00 |                           39.58 |                           0.00 |                           82.31 |         1 |        0 | fio             |
| hardware-1-1-6 | hardware-1-1-6 |                1 |        6 |               1 |           1 |         67 | write             | 16M               |                     16 | libaio                |                    0 |                        0 |                        1 |                       50 |                     0.00 |                    171.47 |                           0.00 |                          154.14 |                           0.00 |                          181.40 |         1 |        0 | fio             |

### Monitoring

### Benchmarking phase: SUT deployment

| DBMS             |   CPU [CPUs] |   Max CPU |   Max RAM [Gb] |   Max RAM Cached [Gb] |
|:-----------------|-------------:|----------:|---------------:|----------------------:|
| hardware-1-1-1-1 |        62.86 |      1.65 |           0.23 |                  0.23 |
| hardware-1-1-2-1 |        69.57 |      1.84 |           0.24 |                  0.24 |
| hardware-1-1-3-1 |        72.79 |      1.79 |           0.24 |                  0.24 |
| hardware-1-1-4-1 |        70.01 |      2.05 |           0.29 |                  0.29 |
| hardware-1-1-5-1 |        67.33 |      3.53 |           0.29 |                  0.29 |
| hardware-1-1-6-1 |        58.80 |      1.81 |           0.48 |                  0.48 |

### Missing Monitoring Metrics
* CPU Throttling Rate [s/s] for connection hardware-1-1-1-1 (bexhoma-metrics-hardware-1-1-1-1-benchmarking.log, expected: series exists only while non-zero)
* CPU Throttled Time [s] for connection hardware-1-1-1-1 (bexhoma-metrics-hardware-1-1-1-1-benchmarking.log, expected: series exists only while non-zero)
* CPU Throttling Rate [s/s] for connection hardware-1-1-2-1 (bexhoma-metrics-hardware-1-1-2-1-benchmarking.log, expected: series exists only while non-zero)
* CPU Throttled Time [s] for connection hardware-1-1-2-1 (bexhoma-metrics-hardware-1-1-2-1-benchmarking.log, expected: series exists only while non-zero)
* CPU Throttling Rate [s/s] for connection hardware-1-1-3-1 (bexhoma-metrics-hardware-1-1-3-1-benchmarking.log, expected: series exists only while non-zero)
* CPU Throttled Time [s] for connection hardware-1-1-3-1 (bexhoma-metrics-hardware-1-1-3-1-benchmarking.log, expected: series exists only while non-zero)
* CPU Throttling Rate [s/s] for connection hardware-1-1-4-1 (bexhoma-metrics-hardware-1-1-4-1-benchmarking.log, expected: series exists only while non-zero)
* CPU Throttled Time [s] for connection hardware-1-1-4-1 (bexhoma-metrics-hardware-1-1-4-1-benchmarking.log, expected: series exists only while non-zero)
* CPU Throttled Time [s] for connection hardware-1-1-5-1 (bexhoma-metrics-hardware-1-1-5-1-benchmarking.log, expected: series exists only while non-zero)
* CPU Throttling Rate [s/s] for connection hardware-1-1-5-1 (bexhoma-metrics-hardware-1-1-5-1-benchmarking.log, expected: series exists only while non-zero)
* CPU Throttling Rate [s/s] for connection hardware-1-1-6-1 (bexhoma-metrics-hardware-1-1-6-1-benchmarking.log, expected: series exists only while non-zero)
* CPU Throttled Time [s] for connection hardware-1-1-6-1 (bexhoma-metrics-hardware-1-1-6-1-benchmarking.log, expected: series exists only while non-zero)

### Tests
* TEST skipped: Loading measured in this experiment (no loading phase in this experiment)
* TEST passed: Data parameters as requested
* TEST passed: No SUT container restarts
* TEST skipped: SUT data survived container restarts (no restarts)
* TEST passed: SUT pods not replaced
* TEST passed: Host information complete
* TEST passed: Benchmarking phase: SUT deployment contains no 0 or NaN in CPU [CPUs]
* TEST passed: Monitoring returned data
* TEST passed: All expected metrics present (174 metric files)
* TEST skipped: Monitoring metrics missing (series exists only while non-zero)
* TEST passed: Workflow as planned
* TEST passed: Execution Phase: every round has non-zero read or write IOPS
* TEST passed: Results of all benchmarker pods
* TEST passed: Benchmarker pods without errors

Test successful!
