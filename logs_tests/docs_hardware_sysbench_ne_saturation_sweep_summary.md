## Show Summary

### Workload
Hardware Benchmark (sysbench)
* Type: hardware
* Duration: 586s 
* Code: 1796562558
* fio/sysbench driver runs the experiment.
* This experiment measures raw hardware I/O (fio), CPU/memory (sysbench), single-connection network latency/throughput (sockperf), or many-connection network throughput (netperf) performance.
  * Benchmark tool: sysbench.
  * Duration per round is 60s, capping each of the CPU and memory phases (see images/hardware/benchmarker/run_sysbench.sh).
  * Total sysbench thread count(s) swept: [2], split across pod count(s): [1].
  * CPU phase: sysbench cpu --cpu-max-prime=20000 (fixed).
  * Memory phase: sysbench memory --memory-block-size=1K --memory-total-size=10G (fixed; may finish before the duration cap if this transfers first).
  * Load durability is relaxed (-xld; restored after the load).
  * Experiment uses bexhoma version 0.13.5.
  * System metrics are monitored by a cluster-wide installation for the SUT.
  * Experiment is limited to DBMS ['Hardware'].
  * Benchmarking is fixed to cl-worker38.
  * SUT is fixed to cl-worker36.
  * Benchmarking is tested with [2] threads, split into [1] pods.
  * Benchmarking is run as [1, 2, 4, 8] times the number of benchmarking pods.
  * Experiment is run once.
  * Maximum DBMS across the whole cluster is 10.
  * Loading of a configuration is aborted when its SUT and loading pods stay idle (below 0.05 CPUs) for 15 minutes.
  * SUT requests 2 CPU and 16Gi RAM. CPU limit is 2.

### Connections
* hardware-1-1-1-1 uses docker image bexhoma/sut_hardware:0.13.5
  * RAM:2164173156352
  * CPU:INTEL(R) XEON(R) PLATINUM 8570
  * Cores:224
  * host:6.8.0-147-generic
  * node:cl-worker36
  * disk:927467
  * cpu_list:0-223
  * requests_cpu:2
  * requests_memory:16Gi
  * limits_cpu:2
  * resources_total: 2.0 CPU, 16.0 GiB RAM requested in 1 pods
    * sut: 1 x, 2.0 CPU, 16.0 GiB RAM
  * eval_parameters
    * code:1796562558
* hardware-1-1-2-1 uses docker image bexhoma/sut_hardware:0.13.5
  * RAM:2164173156352
  * CPU:INTEL(R) XEON(R) PLATINUM 8570
  * Cores:224
  * host:6.8.0-147-generic
  * node:cl-worker36
  * disk:932304
  * cpu_list:0-223
  * requests_cpu:2
  * requests_memory:16Gi
  * limits_cpu:2
  * resources_total: 2.0 CPU, 16.0 GiB RAM requested in 1 pods
    * sut: 1 x, 2.0 CPU, 16.0 GiB RAM
  * eval_parameters
    * code:1796562558
* hardware-1-1-3-1 uses docker image bexhoma/sut_hardware:0.13.5
  * RAM:2164173156352
  * CPU:INTEL(R) XEON(R) PLATINUM 8570
  * Cores:224
  * host:6.8.0-147-generic
  * node:cl-worker36
  * disk:927478
  * cpu_list:0-223
  * requests_cpu:2
  * requests_memory:16Gi
  * limits_cpu:2
  * resources_total: 2.0 CPU, 16.0 GiB RAM requested in 1 pods
    * sut: 1 x, 2.0 CPU, 16.0 GiB RAM
  * eval_parameters
    * code:1796562558
* hardware-1-1-4-1 uses docker image bexhoma/sut_hardware:0.13.5
  * RAM:2164173156352
  * CPU:INTEL(R) XEON(R) PLATINUM 8570
  * Cores:224
  * host:6.8.0-147-generic
  * node:cl-worker36
  * disk:927556
  * cpu_list:0-223
  * requests_cpu:2
  * requests_memory:16Gi
  * limits_cpu:2
  * resources_total: 2.0 CPU, 16.0 GiB RAM requested in 1 pods
    * sut: 1 x, 2.0 CPU, 16.0 GiB RAM
  * eval_parameters
    * code:1796562558

### SUT Container Restarts
* bexhoma-sut-hardware-1-1796562558-5f5586c88f-kpdhc: 0

### Workflow

#### Actual

* DBMS Hardware-1 - Experiment 1 Client 1: hardware (1 pods)
* DBMS Hardware-1 - Experiment 1 Client 2: hardware (2 pods)
* DBMS Hardware-1 - Experiment 1 Client 3: hardware (4 pods)
* DBMS Hardware-1 - Experiment 1 Client 4: hardware (8 pods)

#### Planned

* DBMS Hardware-1 - Experiment 1 Client 1: hardware (1 pods)
* DBMS Hardware-1 - Experiment 1 Client 2: hardware (2 pods)
* DBMS Hardware-1 - Experiment 1 Client 3: hardware (4 pods)
* DBMS Hardware-1 - Experiment 1 Client 4: hardware (8 pods)

### Benchmarking

#### Per Connection

| connection         | phase          | job              |   experiment_run |   client |   benchmark_run |   child |   duration |   threads |   hardware_sysbench_cpu_events_per_sec |   hardware_sysbench_cpu_total_time_s |   hardware_sysbench_cpu_lat_p95_ms |   hardware_sysbench_memory_ops_per_sec |   hardware_sysbench_memory_throughput_mibps |   hardware_sysbench_memory_lat_p95_ms |   errors |
|:-------------------|:---------------|:-----------------|-----------------:|---------:|----------------:|--------:|-----------:|----------:|---------------------------------------:|-------------------------------------:|-----------------------------------:|---------------------------------------:|--------------------------------------------:|--------------------------------------:|---------:|
| hardware-1-1-1-1-1 | hardware-1-1-1 | hardware-1-1-1-1 |                1 |        1 |               1 |       1 |         63 |         2 |                                2376.93 |                                60.00 |                               1.01 |                             5547297.82 |                                     5417.28 |                                  0.00 |        0 |
| hardware-1-1-2-1-1 | hardware-1-1-2 | hardware-1-1-2-1 |                1 |        2 |               1 |       1 |         66 |         2 |                                1155.41 |                                60.00 |                               1.14 |                             2404282.27 |                                     2347.93 |                                  0.00 |        0 |
| hardware-1-1-2-1-2 | hardware-1-1-2 | hardware-1-1-2-1 |                1 |        2 |               1 |       2 |         68 |         2 |                                1146.35 |                                60.00 |                               1.12 |                             1869658.67 |                                     1825.84 |                                  0.00 |        0 |
| hardware-1-1-3-1-1 | hardware-1-1-3 | hardware-1-1-3-1 |                1 |        3 |               1 |       1 |         71 |         2 |                                 592.37 |                                60.04 |                              14.73 |                             1637248.68 |                                     1598.88 |                                  0.00 |        0 |
| hardware-1-1-3-1-2 | hardware-1-1-3 | hardware-1-1-3-1 |                1 |        3 |               1 |       2 |         72 |         2 |                                 605.68 |                                60.00 |                              12.75 |                             1373203.41 |                                     1341.02 |                                  0.00 |        0 |
| hardware-1-1-3-1-3 | hardware-1-1-3 | hardware-1-1-3-1 |                1 |        3 |               1 |       3 |         73 |         2 |                                 611.09 |                                60.00 |                              12.52 |                             1021155.67 |                                      997.22 |                                  0.00 |        0 |
| hardware-1-1-3-1-4 | hardware-1-1-3 | hardware-1-1-3-1 |                1 |        3 |               1 |       4 |         68 |         2 |                                 594.07 |                                60.00 |                              14.73 |                             1636415.27 |                                     1598.06 |                                  0.00 |        0 |
| hardware-1-1-4-1-1 | hardware-1-1-4 | hardware-1-1-4-1 |                1 |        4 |               1 |       1 |         80 |         2 |                                 298.33 |                                60.00 |                              84.47 |                              805605.06 |                                      786.72 |                                  0.00 |        0 |
| hardware-1-1-4-1-2 | hardware-1-1-4 | hardware-1-1-4-1 |                1 |        4 |               1 |       2 |         79 |         2 |                                 303.09 |                                60.00 |                              84.47 |                              858700.21 |                                      838.57 |                                  0.00 |        0 |
| hardware-1-1-4-1-3 | hardware-1-1-4 | hardware-1-1-4-1 |                1 |        4 |               1 |       3 |         81 |         2 |                                 294.49 |                                60.00 |                              89.16 |                              768199.75 |                                      750.20 |                                  0.00 |        0 |
| hardware-1-1-4-1-4 | hardware-1-1-4 | hardware-1-1-4-1 |                1 |        4 |               1 |       4 |         77 |         2 |                                 295.34 |                                60.00 |                              89.16 |                              887999.71 |                                      867.19 |                                  0.00 |        0 |
| hardware-1-1-4-1-5 | hardware-1-1-4 | hardware-1-1-4-1 |                1 |        4 |               1 |       5 |         77 |         2 |                                 300.80 |                                60.08 |                              73.13 |                              793442.94 |                                      774.85 |                                  0.00 |        0 |
| hardware-1-1-4-1-6 | hardware-1-1-4 | hardware-1-1-4-1 |                1 |        4 |               1 |       6 |         80 |         2 |                                 302.44 |                                60.00 |                              84.47 |                              695205.36 |                                      678.91 |                                  0.00 |        0 |
| hardware-1-1-4-1-7 | hardware-1-1-4 | hardware-1-1-4-1 |                1 |        4 |               1 |       7 |         76 |         2 |                                 295.81 |                                60.00 |                              82.96 |                              845385.29 |                                      825.57 |                                  0.00 |        0 |
| hardware-1-1-4-1-8 | hardware-1-1-4 | hardware-1-1-4-1 |                1 |        4 |               1 |       8 |         75 |         2 |                                 299.92 |                                60.05 |                              84.47 |                              799844.09 |                                      781.10 |                                  0.00 |        0 |

#### Per Phase

| DBMS           | phase          |   experiment_run |   client |   benchmark_run |   pod_count |   duration |   threads |   hardware_sysbench_cpu_events_per_sec |   hardware_sysbench_cpu_total_time_s |   hardware_sysbench_cpu_lat_p95_ms |   hardware_sysbench_memory_ops_per_sec |   hardware_sysbench_memory_throughput_mibps |   hardware_sysbench_memory_lat_p95_ms |   errors | hardware_type   |
|:---------------|:---------------|-----------------:|---------:|----------------:|------------:|-----------:|----------:|---------------------------------------:|-------------------------------------:|-----------------------------------:|---------------------------------------:|--------------------------------------------:|--------------------------------------:|---------:|:----------------|
| hardware-1-1-1 | hardware-1-1-1 |                1 |        1 |               1 |           1 |         63 |         2 |                                2376.93 |                                60.00 |                               1.01 |                             5547297.82 |                                     5417.28 |                                  0.00 |        0 | sysbench        |
| hardware-1-1-2 | hardware-1-1-2 |                1 |        2 |               1 |           2 |         68 |         4 |                                2301.76 |                                60.00 |                               1.14 |                             4273940.94 |                                     4173.77 |                                  0.00 |        0 | sysbench        |
| hardware-1-1-3 | hardware-1-1-3 |                1 |        3 |               1 |           4 |         73 |         8 |                                2403.21 |                                60.04 |                              14.73 |                             5668023.03 |                                     5535.18 |                                  0.00 |        0 | sysbench        |
| hardware-1-1-4 | hardware-1-1-4 |                1 |        4 |               1 |           8 |         81 |        16 |                                2390.22 |                                60.08 |                              89.16 |                             6454382.41 |                                     6303.11 |                                  0.00 |        0 | sysbench        |

### Monitoring

### Benchmarking phase: SUT deployment

| DBMS             |   CPU [CPUs] |   Max CPU |   Max RAM [Gb] |   Max RAM Cached [Gb] |
|:-----------------|-------------:|----------:|---------------:|----------------------:|
| hardware-1-1-1-1 |        72.87 |      2.00 |           0.21 |                  0.21 |
| hardware-1-1-2-1 |        66.66 |      2.00 |           0.21 |                  0.21 |
| hardware-1-1-3-1 |       136.12 |      2.00 |           0.22 |                  0.22 |
| hardware-1-1-4-1 |       149.11 |      2.00 |           0.23 |                  0.23 |

### Tests
* TEST skipped: Loading measured in this experiment (no loading phase in this experiment)
* TEST passed: Data parameters as requested
* TEST passed: No SUT container restarts
* TEST skipped: SUT data survived container restarts (no restarts)
* TEST passed: SUT pods not replaced
* TEST warning: Host information incomplete (Hardware-1: datadisk (probe failed))
* TEST passed: Benchmarking phase: SUT deployment contains no 0 or NaN in CPU [CPUs]
* TEST passed: Monitoring returned data
* TEST passed: All expected metrics present (64 metric files)
* TEST passed: No monitoring metrics missing
* TEST passed: Workflow as planned
* TEST passed: Execution Phase: every round has non-zero CPU events/sec
* TEST passed: Results of all benchmarker pods
* TEST passed: Benchmarker pods without errors

Test successful!
