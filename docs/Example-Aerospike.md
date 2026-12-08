# Example: Benchmark Aerospike

This example shows how to benchmark Aerospike Community Edition with YCSB, as a single node and as a cluster managed by bexhoma.

<img src="https://raw.githubusercontent.com/Beuth-Erdelt/Benchmark-Experiment-Host-Manager/master/docs/workflow-sketch-simple.png"/>

[Aerospike](https://aerospike.com/) is a distributed key-value store.
The Community Edition (image `aerospike/aerospike-server`) is licensed under the AGPL-3.0 (`LICENSE` and `LICENSE-AGPL` in [aerospike/aerospike-server](https://github.com/aerospike/aerospike-server)), its clients under Apache 2.0; neither restricts publishing benchmark results.
Bexhoma runs it as a single node (one SUT pod) or as a cluster (`-nw`), where every node is a worker pod of a stateful set.
YCSB runs its `aerospike` binding, not JDBC.

The Community Edition has at most 8 nodes per cluster, 2 namespaces and about 2.5 TB of unique data.
Strong consistency, transactions, TLS, rack awareness, fast restart and compression are features of the Enterprise Edition: results of the Community Edition always reflect its AP mode (availability over consistency), which matters when comparing them with CockroachDB, YugabyteDB or TiDB.

**The results are not official benchmark results.
Exact performance depends on a number of parameters.
You may get different results.
These examples are solely to illustrate how to use bexhoma and show the result evaluation.**

References:
1. [Aerospike](https://aerospike.com/)
1. [Aerospike Community and Enterprise Edition](https://aerospike.com/products/features-and-editions/)
1. [YCSB Repository](https://github.com/brianfrankcooper/YCSB/wiki/Running-a-Workload)
1. [Benchmarking cloud serving systems with YCSB](https://dl.acm.org/doi/10.1145/1807128.1807152)
1. [Orchestrating DBMS Benchmarking in the Cloud with Kubernetes](https://doi.org/10.1007/978-3-030-94437-7_6)
1. [A Cloud-Native Adoption of Classical DBMS Performance Benchmarks and Tools](https://doi.org/10.1007/978-3-031-68031-1_9)
1. [aerospike-prometheus-exporter](https://github.com/aerospike/aerospike-prometheus-exporter)
1. Test script of this page: [test-docs-aerospike.sh](https://github.com/Beuth-Erdelt/Benchmark-Experiment-Host-Manager/blob/master/scripts/test-docs-aerospike.sh), [test-docs-aerospike.ps1](https://github.com/Beuth-Erdelt/Benchmark-Experiment-Host-Manager/blob/master/scripts/test-docs-aerospike.ps1)


## Perform YCSB Benchmark

You will have to change the node selectors there (to names of nodes, that exist in your cluster - or to leave out the corresponding parameters):
```bash
BEXHOMA_NODE_SUT="cl-worker37"
BEXHOMA_NODE_LOAD="cl-worker38"
BEXHOMA_NODE_BENCHMARK="cl-worker38"
BEXHOMA_NODES_WORKER="cl-worker37+cl-worker29+cl-worker39"
LOG_DIR="./logs_tests"
BEXHOMA_STORAGE_CLASS="nvme"

mkdir -p $LOG_DIR
```

The experiment is run with the [ycsb file](https://github.com/Beuth-Erdelt/Benchmark-Experiment-Host-Manager/blob/master/ycsb.py).

Example:
```bash
bexhoma ycsb \
  -dbms Aerospike \
  -sf 1 \
  -xwl a \
  -xtb 16384 \
  -xnbf 4 \
  -xnlf 12 \
  -nc 1 \
  -ne 1 \
  -nlp 8 \
  -nlt 64 \
  -nbp 1 \
  -nbt 128 \
  -xop 1 \
  -ar \
  -lr 16Gi \
  -rr 16Gi \
  -rss 50Gi \
  -rnn $BEXHOMA_NODE_SUT -rnl $BEXHOMA_NODE_LOAD -rnb $BEXHOMA_NODE_BENCHMARK \
  run &>$LOG_DIR/docs_ycsb_aerospike.log
```

This
* starts a clean instance of Aerospike (`-dbms`)
  * namespace `ycsb`, storage engine `memory`, persisted to a file inside the Docker container
* starts 8 loader pods (`-nlp`)
  * threads = 64/8 per pod (`-nlt`)
  * target throughput is 12 * 16384 (`-xnlf`, `-xtb`)
  * generates YCSB data = 1.000.000 records (i.e., SF=1, `-sf`) in the set `usertable`
  * imports it into the DBMS
* waits until the write queues are empty, after loading and before each benchmarking round (`-ar`)
* runs 1 stream of YCSB queries (`-nbp`)
  * 1.000.000 operations (`-xop`)
  * workload A = 50% read / 50% update (`-xwl`)
  * target throughput is 4 * 16384 (`-xnbf`, `-xtb`)
  * threads = 128 (`-nbt`)
* shows a summary

There is no schema: Aerospike creates the set `usertable` with the first record.
Workload E does not run, since the binding has no scan (Aerospike has no ordered range scan over keys); its scans are reported as errors.

### Status

You can watch the status while the benchmark is running via `bexhoma status`.

The code of the experiment is its unique identifier.
You can find the number also in the output of the benchmark script.

### Cleanup

The script is supposed to clean up and remove everything from the cluster that is related to the experiment after finishing.
If something goes wrong, you can also clean up manually with `bexperiment stop` (removes everything) or `bexperiment stop -e <code>` (removes everything that is related to experiment `<code>`).

### Evaluate Results

At the end of a benchmark you will see a summary like

<details>
<summary>Show <a href="https://github.com/Beuth-Erdelt/Benchmark-Experiment-Host-Manager/blob/master/logs_tests/docs_ycsb_aerospike_summary.md" target="_blank" rel="noopener">docs_ycsb_aerospike.log</a></summary>

```markdown
## Show Summary

### Workload
YCSB SF=1
* Type: ycsb
* Duration: 156s 
* Code: 1796000812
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
  * Experiment uses bexhoma version 0.13.1.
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
  * disk:580710
  * datadisk:1139
  * cpu_list:0-127
  * args:['--storage-engine=memory', '--filesize=', '--replication-factor=', '--service-threads=']
  * requests_cpu:4
  * requests_memory:16Gi
  * limits_memory:16Gi
  * resources_total: 4.0 CPU, 16.0 GiB RAM requested in 1 pods
    * sut: 1 x, 4.0 CPU, 16.0 GiB RAM
  * load_durability: relaxed
  * eval_parameters
    * code:1796000812

### Ingestion
* Aerospike-1: 8 of 8 units ok

### SUT Container Restarts
* bexhoma-sut-aerospike-1-1796000812-568c786895-g9zln: 0

### Workflow

#### Actual

* DBMS Aerospike-1 - Experiment 1 Client 1: ycsb (1 pods)

#### Planned

* DBMS Aerospike-1 - Experiment 1 Client 1: ycsb (1 pods)

### Loading

#### Per Connection

| connection          |   experiment_run |   threads |   target |   pod_count |   errors |   [OVERALL].Throughput(ops/sec) |   [OVERALL].RunTime(ms) |   [INSERT].Return=OK |   [INSERT].99thPercentileLatency(us) |   SF |   Throughput [SF/h] |
|:--------------------|-----------------:|----------:|---------:|------------:|---------:|--------------------------------:|------------------------:|---------------------:|-------------------------------------:|-----:|--------------------:|
| aerospike-1-1-0-1-1 |             1.00 |      8.00 | 24576.00 |        8.00 |     0.00 |                        23629.49 |                 5290.00 |            125000.00 |                               311.00 | 1.00 |              680.53 |
| aerospike-1-1-0-1-2 |             1.00 |      8.00 | 24576.00 |        8.00 |     0.00 |                        23633.96 |                 5289.00 |            125000.00 |                               278.00 | 1.00 |              680.66 |
| aerospike-1-1-0-1-3 |             1.00 |      8.00 | 24576.00 |        8.00 |     0.00 |                        23696.68 |                 5275.00 |            125000.00 |                               282.00 | 1.00 |              682.46 |
| aerospike-1-1-0-1-4 |             1.00 |      8.00 | 24576.00 |        8.00 |     0.00 |                        23665.28 |                 5282.00 |            125000.00 |                               304.00 | 1.00 |              681.56 |
| aerospike-1-1-0-1-5 |             1.00 |      8.00 | 24576.00 |        8.00 |     0.00 |                        23616.10 |                 5293.00 |            125000.00 |                               339.00 | 1.00 |              680.14 |
| aerospike-1-1-0-1-6 |             1.00 |      8.00 | 24576.00 |        8.00 |     0.00 |                        23674.24 |                 5280.00 |            125000.00 |                               281.00 | 1.00 |              681.82 |
| aerospike-1-1-0-1-7 |             1.00 |      8.00 | 24576.00 |        8.00 |     0.00 |                        23764.26 |                 5260.00 |            125000.00 |                               298.00 | 1.00 |              684.41 |
| aerospike-1-1-0-1-8 |             1.00 |      8.00 | 24576.00 |        8.00 |     0.00 |                        23642.90 |                 5287.00 |            125000.00 |                               336.00 | 1.00 |              680.92 |

#### Per Run

| DBMS          |   experiment_run |   threads |    target |   pod_count |   errors |   SF |   Throughput [SF/h] |   [OVERALL].Throughput(ops/sec) |   [OVERALL].RunTime(ms) |   [INSERT].Return=OK |   [INSERT].99thPercentileLatency(us) |
|:--------------|-----------------:|----------:|----------:|------------:|---------:|-----:|--------------------:|--------------------------------:|------------------------:|---------------------:|-------------------------------------:|
| Aerospike-1-1 |             1.00 |     64.00 | 196608.00 |        8.00 |     0.00 | 1.00 |              680.14 |                       189322.90 |                 5293.00 |           1000000.00 |                               303.62 |

### Benchmarking

#### Per Connection

| connection          | phase           | job               |   experiment_run |   client |   benchmark_run |   child |   threads |   target |   errors |   [OVERALL].Throughput(ops/sec) |   [OVERALL].RunTime(ms) |   [READ].Return=OK |   [READ].99thPercentileLatency(us) |   [UPDATE].Return=OK |   [UPDATE].99thPercentileLatency(us) |
|:--------------------|:----------------|:------------------|-----------------:|---------:|----------------:|--------:|----------:|---------:|---------:|--------------------------------:|------------------------:|-------------------:|-----------------------------------:|---------------------:|-------------------------------------:|
| aerospike-1-1-1-1-1 | aerospike-1-1-1 | aerospike-1-1-1-1 |                1 |        1 |               1 |       1 |       128 |    65536 |        0 |                        62818.02 |                15919.00 |             499929 |                            1214.00 |               500071 |                               664.00 |

#### Per Phase

| DBMS            | phase           |   experiment_run |   client |   benchmark_run |   pod_count |   threads |   target |   errors |   [OVERALL].Throughput(ops/sec) |   [OVERALL].RunTime(ms) |   [READ].Return=OK |   [READ].99thPercentileLatency(us) |   [UPDATE].Return=OK |   [UPDATE].99thPercentileLatency(us) |
|:----------------|:----------------|-----------------:|---------:|----------------:|------------:|----------:|---------:|---------:|--------------------------------:|------------------------:|-------------------:|-----------------------------------:|---------------------:|-------------------------------------:|
| aerospike-1-1-1 | aerospike-1-1-1 |                1 |        1 |               1 |           1 |       128 |    65536 |        0 |                        62818.02 |                15919.00 |             499929 |                            1214.00 |               500071 |                               664.00 |

#### Reset

| phase           | job               |   experiment_run |   client |   benchmark_run |   time_reset | reset_failed   |
|:----------------|:------------------|-----------------:|---------:|----------------:|-------------:|:---------------|
| aerospike-1-1-1 | aerospike-1-1-1-1 |                1 |        1 |               1 |         3.00 |                |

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
```

</details>


## Monitoring

[Monitoring](Monitoring.md) can be activated for DBMS only (`-m`) or for all components (`-mc`).
Metrics are sampled every few seconds, so the benchmarking phase should take at least a minute: this run has 3 million records (`-sf 3`) and 10 million operations (`-xop 10`).
`-ma` collects the application metrics of the exporter sidecar (metric set `aerospike`, see [Technical Details](#monitoring-1)).

```bash
bexhoma ycsb \
  -dbms Aerospike \
  -sf 3 \
  -xwl a \
  -xtb 16384 \
  -xnbf 4 \
  -xnlf 12 \
  -nc 1 \
  -ne 1 \
  -nlp 8 \
  -nlt 64 \
  -nbp 1 \
  -nbt 128 \
  -xop 10 \
  -m \
  -ma \
  -ar \
  -lr 16Gi \
  -rr 16Gi \
  -rss 50Gi \
  -rnn $BEXHOMA_NODE_SUT -rnl $BEXHOMA_NODE_LOAD -rnb $BEXHOMA_NODE_BENCHMARK \
  run &>$LOG_DIR/docs_ycsb_aerospike_monitoring.log
```

### Example Result

<details>
<summary>Show <a href="https://github.com/Beuth-Erdelt/Benchmark-Experiment-Host-Manager/blob/master/logs_tests/docs_ycsb_aerospike_monitoring_summary.md" target="_blank" rel="noopener">docs_ycsb_aerospike_monitoring.log</a></summary>

```markdown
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
```

</details>


## Persistent Storage

The storage engine `device` keeps the records in the data file on a persistent volume and only the primary index in memory.
The volume of storage class `-rst` is removed before the experiment (`-rsr`); the first run (`-nc 2`) loads it, the second run reuses it without loading.

```bash
bexhoma ycsb \
  -dbms Aerospike \
  -sf 1 \
  -xwl a \
  -xtb 16384 \
  -xnbf 4 \
  -xnlf 12 \
  -nc 2 \
  -ne 1 \
  -nlp 8 \
  -nlt 64 \
  -nbp 1 \
  -nbt 128 \
  -xop 5 \
  -m \
  -ma \
  -ar \
  -lr 16Gi \
  -rr 16Gi \
  -rsr \
  -rss 50Gi \
  -rst $BEXHOMA_STORAGE_CLASS \
  --set deployment[bexhoma-deployment-aerospike].container[dbms].storage_engine=device \
  -rnn $BEXHOMA_NODE_SUT -rnl $BEXHOMA_NODE_LOAD -rnb $BEXHOMA_NODE_BENCHMARK \
  run &>$LOG_DIR/docs_ycsb_aerospike_storage.log
```

### Example Result

<details>
<summary>Show <a href="https://github.com/Beuth-Erdelt/Benchmark-Experiment-Host-Manager/blob/master/logs_tests/docs_ycsb_aerospike_storage_summary.md" target="_blank" rel="noopener">docs_ycsb_aerospike_storage.log</a></summary>

```markdown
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
```

</details>


## Cluster

A cluster of 3 Aerospike nodes (`-nw 3`) on the nodes of `-rnw`, every record with one replica (`-nwr 1`, replication factor 2).
Loading starts when every node sees the whole cluster.
The benchmark runs with 64 threads (`-nbt 64`), so that fewer requests queue on one record, see [Hot Keys](#hot-keys).

```bash
bexhoma ycsb \
  -dbms Aerospike \
  -sf 1 \
  -xwl a \
  -xtb 16384 \
  -xnbf 4 \
  -xnlf 12 \
  -nc 1 \
  -ne 1 \
  -nlp 8 \
  -nlt 64 \
  -nbp 1 \
  -nbt 64 \
  -nw 3 \
  -nwr 1 \
  -xop 5 \
  -m \
  -ma \
  -ar \
  -lr 16Gi \
  -rr 16Gi \
  -rss 50Gi \
  -rnw $BEXHOMA_NODES_WORKER \
  -rnl $BEXHOMA_NODE_LOAD -rnb $BEXHOMA_NODE_BENCHMARK \
  run &>$LOG_DIR/docs_ycsb_aerospike_cluster.log
```

### Example Result

<details>
<summary>Show <a href="https://github.com/Beuth-Erdelt/Benchmark-Experiment-Host-Manager/blob/master/logs_tests/docs_ycsb_aerospike_cluster_summary.md" target="_blank" rel="noopener">docs_ycsb_aerospike_cluster.log</a></summary>

```markdown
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
```

</details>



## Technical Details

### Configuration of Bexhoma

`Aerospike` (single node) and `AerospikeCluster` (cluster, selected by `-nw`) are two entries of `dockers` in `cluster.config`, since application metrics are fetched per component.
The cluster has a placeholder SUT pod without data; the SUT service points to the workers.

| Command line | Effect |
|---|---|
| `-nw N` | N Aerospike nodes (at most 8 in the Community Edition; with more, every node exits with a message) |
| `-nwr R` | replication factor 1 + R (default 1) |
| `-lr`, `-lc` | memory and CPU limit of every node; they size the data and the service threads, see below |
| `-rss`, `-rst` | size and storage class of the volume of every node |

### Deployment

The templates are [deploymenttemplate-Aerospike.yml](https://github.com/Beuth-Erdelt/Benchmark-Experiment-Host-Manager/blob/master/k8s/deploymenttemplate-Aerospike.yml) and [deploymenttemplate-AerospikeCluster.yml](https://github.com/Beuth-Erdelt/Benchmark-Experiment-Host-Manager/blob/master/k8s/deploymenttemplate-AerospikeCluster.yml).
The start command of the container `dbms` writes `aerospike.conf` and starts `asd` through the entrypoint of the image.
The settings are arguments of that container, so the summary shows them and `--set` changes them:

| Argument | Default | Meaning |
|---|---|---|
| `--storage-engine` | `memory` | `memory`: records in RAM, persisted to a file on the volume; `device`: records in the file, only the primary index in RAM |
| `--filesize` | empty | size of the data file; empty: the size of an existing file (a reused volume), else 90% of the free space of the volume, for `memory` at most half of the memory limit of the container (index, buffers and the process need the rest) |
| `--replication-factor` | empty | empty: 1 + `-nwr` |
| `--service-threads` | empty | empty: the CPU limit of the container; without it, Aerospike starts one thread per core of the node |

For example, the data on the volume instead of in memory:
```bash
--set deployment[bexhoma-deployment-aerospike].container[dbms].storage_engine=device
--set statefulset[bexhoma-worker].container[dbms].storage_engine=device
```

The selector writes `_` for `-` (`storage_engine` replaces `--storage-engine`).

The cluster nodes find each other by a mesh heartbeat: every worker is a seed (`mesh-seed-address-port`, the DNS names of the pods).
All nodes start at once; a seed without a DNS record yet is retried.
A node is ready when it sees all nodes, so that the load starts on the whole cluster.
The client gets the SUT service as its seed and then connects to every node.

The data is in the file `/opt/aerospike/data/ycsb.dat` on the volume (`benchmark-storage-volume`, in a cluster `bxw`), whose size bexhoma reports after loading.

### YCSB Binding

The images build the `aerospike` binding of YCSB 0.17.0 against the Aerospike Java client 10.5.0, see [images/ycsb](https://github.com/Beuth-Erdelt/Benchmark-Experiment-Host-Manager/blob/master/images/ycsb/README.md).
The binding of YCSB 0.17.0 ships the client 3.1.2, older than the oldest client that Aerospike supports for server 8 (6.0.0), and replaces a record by the updated field on update, so records lose their other fields and get smaller during a benchmark.
The copy in the images sets the timeouts (`as.timeout`, default 10000 ms) as total and socket timeout, and updates with `UPDATE_ONLY`.
Inserts use `CREATE_ONLY`: a record that exists already counts as a failed insert.

### Hot Keys

A benchmark with many updates may fail the test `Execution Phase: contains FAILED column`, typically with a few `[UPDATE-FAILED]` operations among millions.

Reason: Aerospike queues the transactions on one record up to the namespace setting `transaction-pending-limit` (default 20, `0` = no limit).
A further request on that record fails at once with error 14 `KEY_BUSY` ("Hot key", counted as `fail_key_busy` in the statistics of the namespace), and the binding does not retry it.
Workload A chooses keys zipfian, so a few records get many concurrent updates.
In a cluster every write also waits for its replica, so requests stay in the queue longer and the limit is reached sooner.
The benchmarker log shows the failed request as `Error while writing key ...: ... Error 14 ... Hot key`.

Options to counter that:

| Option | How | Effect |
|---|---|---|
| fewer threads | `-nbt`, e.g. 64 instead of 128 (the cluster example) | fewer concurrent requests per record; keeps the defaults of Aerospike |
| lower target | `-xnbf` | fewer requests per second, the same per record |
| raise the limit | on every node: `asinfo -v "set-config:context=namespace;id=ycsb;transaction-pending-limit=0"` (applies at once, until the node restarts) | no `KEY_BUSY`, but a setting other than the default of Aerospike, so results are not comparable to runs with the default |

The template keeps `transaction-pending-limit` at the default of Aerospike; it is not an argument of the container `dbms`.

### Reset Scripts

With `-ar`, [save-snapshot.sh](https://github.com/Beuth-Erdelt/Benchmark-Experiment-Host-Manager/blob/master/experiments/ycsb/Aerospike/save-snapshot.sh) runs after the load and before each benchmarking round, in the SUT pod (single node) or in every worker (cluster):

1. Statistics: n/a (no optimizer statistics)
2. Persist: waits until the write and defrag queues of the data file are empty (at most 600 s), then for one `flush-max-ms`, after which the last partial block is written too
3. Counters: n/a (no command resets the statistics)

The reset keeps the data.
See [Reset scripts](DBMS.md#reset-scripts--ar) for the reset contract.

### Load Durability

`-xld` has no effect: there are no durability scripts.
Writes are acknowledged from the write buffer; full blocks are written in the background, the last partial block every `flush-max-ms` (1000 ms).

### Monitoring

The sidecar `monitor-application` runs [aerospike-prometheus-exporter](https://github.com/aerospike/aerospike-prometheus-exporter) on port 9145, in the SUT pod or in every worker.
The metric set `aerospike` in `cluster.config`:

| Metric | Title |
|---|---|
| `aerospike_read_rate` | Read Requests [ops/s] |
| `aerospike_write_rate` | Write Requests [ops/s] |
| `aerospike_errors` | Read and Write Errors [count] |
| `aerospike_timeouts` | Read and Write Timeouts [count] |
| `aerospike_objects` | Records without Replicas [count] |
| `aerospike_data_used` | Data Used incl. Replicas [MiB] |
| `aerospike_client_connections` | Client Connections [count] |
| `aerospike_migrations_remaining` | Partitions to Migrate [count] |

### Nodes with md Arrays

At its first statistics request, the server scans the block devices of the node in `/sys/class/block`, including the members of md arrays, and stops (`CRITICAL (hardware): error while checking path /sys/class/block/md1/slaves/...`) when a member listed there has no sysfs entry.
The SUT and the workers then have to run on other nodes (`-rnn`, `-rnw`).

### Node Settings

The server warns at the start that `min-free-kbytes` and `swappiness` of the node are not set as Aerospike recommends; these are settings of the node, which bexhoma does not change.
