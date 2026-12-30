# Example: Benchmark ScyllaDB

This example shows how to benchmark ScyllaDB with YCSB, as a single node and as a cluster managed by bexhoma, and how to compare it with Cassandra.

<img src="https://raw.githubusercontent.com/Beuth-Erdelt/Benchmark-Experiment-Host-Manager/master/docs/workflow-sketch-simple.png"/>

[ScyllaDB](https://www.scylladb.com/) is a wide-column store that speaks the CQL protocol of Cassandra.
It is written in C++ on the Seastar framework: every CPU core runs one shard with its own memory, and there is no JVM.
Bexhoma runs it as a single node (one SUT pod) or as a cluster (`-nw`), where every node is a worker pod of a stateful set.
ScyllaDB has no coordinator node, every node answers clients.
Bexhoma still deploys a main pod as a single point of contact, to run `cqlsh` for the scripts and to annotate the status of experiments.
YCSB runs its `cassandra-cql` binding, not JDBC, as for [Cassandra](Example-Cassandra.md).

**The results are not official benchmark results.
Exact performance depends on a number of parameters.
You may get different results.
These examples are solely to illustrate how to use bexhoma and show the result evaluation.**

ScyllaDB expects some settings of the nodes it runs on, which bexhoma does not change, for example:

* `fs.aio-max-nr` high enough for all shards on the node (Seastar takes 1026 Linux AIO requests per shard for storage and 10000 for networking; often the limit is 65536)
* the data directory on XFS, on a device that `iotune` can measure (not, for example, ext4 on a software RAID)
* `nomerges = 2` for the block devices of the data

So that ScyllaDB starts without them, the templates run it in developer mode, without measured I/O properties, and with fewer AIO requests for networking when the node has fewer (see [Deployment](#deployment)).
The results are then only illustrative, not those of ScyllaDB in production setup.

References:
1. [ScyllaDB](https://www.scylladb.com/)
1. [ScyllaDB Source Available License](https://github.com/scylladb/scylladb/blob/master/LICENSE-ScyllaDB-Source-Available.md)
1. [ScyllaDB in Docker](https://docs.scylladb.com/manual/stable/operating-scylla/procedures/tips/best-practices-scylla-on-docker.html)
1. [YCSB Repository](https://github.com/brianfrankcooper/YCSB/wiki/Running-a-Workload)
1. [Benchmarking cloud serving systems with YCSB](https://dl.acm.org/doi/10.1145/1807128.1807152)
1. [Orchestrating DBMS Benchmarking in the Cloud with Kubernetes](https://doi.org/10.1007/978-3-030-94437-7_6)
1. [A Cloud-Native Adoption of Classical DBMS Performance Benchmarks and Tools](https://doi.org/10.1007/978-3-031-68031-1_9)
1. Test script of this page: [test-docs-scylladb.sh](https://github.com/Beuth-Erdelt/Benchmark-Experiment-Host-Manager/blob/master/scripts/test-docs-scylladb.sh), [test-docs-scylladb.ps1](https://github.com/Beuth-Erdelt/Benchmark-Experiment-Host-Manager/blob/master/scripts/test-docs-scylladb.ps1)


## Licence

Bexhoma uses the image `scylladb/scylla` of the current release (see `template.version` below).
Since 2025.1 it is published under the ScyllaDB Source Available License, not under an open-source licence.
The licence allows benchmarking, with conditions:

* It applies to organisations that are not customers of ScyllaDB.
* All ScyllaDB nodes of the organisation together may use at most 50 vCPUs and 10 TB of storage.
* The nodes send telemetry to ScyllaDB, so their pods have to reach the internet.

Bexhoma keeps a cluster within the vCPUs:
the start script of a node divides 50 by the number of workers (`-nw`) and starts at most that many shards (`--smp`).
With the CPU limit of 16 in the templates, a single node and a cluster of 3 workers use 16 shards per node, 4 workers 12 and 6 workers 8.
The budget is per configuration: several ScyllaDB configurations running at the same time (`-ne`, a sweep, or other experiments) together can exceed it.
Run them one after the other (`-ms 1`), or lower the budget with `--set statefulset[bexhoma-worker].container[dbms].env.SCYLLA_VCPU_BUDGET=25`.

The last open-source release is 6.2.3 (AGPL-3.0).
It is not used here, since it no longer gets updates.

## Perform YCSB Benchmark

You will have to change the node selectors there (to names of nodes, that exist in your cluster - or to leave out the corresponding parameters):
```bash
BEXHOMA_NODE_SUT="cl-worker36"
BEXHOMA_NODE_LOAD="cl-worker38"
BEXHOMA_NODE_BENCHMARK="cl-worker38"
BEXHOMA_NODES_WORKER="cl-worker36+cl-worker37+cl-worker29"
LOG_DIR="./logs_tests"
BEXHOMA_STORAGE_CLASS="nvme"

mkdir -p $LOG_DIR
```

The experiment is run with the [ycsb file](https://github.com/Beuth-Erdelt/Benchmark-Experiment-Host-Manager/blob/master/ycsb.py).

Example:
```bash
bexhoma ycsb \
  -dbms ScyllaDB \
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
  -lc 8 \
  -lr 16Gi \
  -rr 16Gi \
  -rss 50Gi \
  -rnn $BEXHOMA_NODE_SUT -rnl $BEXHOMA_NODE_LOAD -rnb $BEXHOMA_NODE_BENCHMARK \
  run &>$LOG_DIR/docs_ycsb_scylladb.log
```

This
* starts a clean instance of ScyllaDB (`-dbms`)
  * with 8 shards (`-lc`) and 80% of 16 GiB (`-lr`) for them
  * data directory inside a Docker container
* creates the keyspace `ycsb` and the table `usertable`
* starts 8 loader pods (`-nlp`)
  * threads = 64/8 per pod (`-nlt`)
  * target throughput is 12 * 16384 (`-xnlf`, `-xtb`)
  * generates YCSB data = 1.000.000 rows (i.e., SF=1, `-sf`)
  * imports it into the DBMS
* flushes the data and waits for the compactions, after loading and before each benchmarking round (`-ar`)
* runs 1 stream of YCSB queries (`-nbp`)
  * 1.000.000 operations (`-xop`)
  * workload A = 50% read / 50% update (`-xwl`)
  * target throughput is 4 * 16384 (`-xnbf`, `-xtb`)
  * threads = 128 (`-nbt`)
* shows a summary

ScyllaDB needs at least 1 GiB per shard, so the memory limit has to fit the CPU limit; with less, the start script starts fewer shards.

### Status

You can watch the status while benchmark is running via `bexhoma status`.
The experiment code is the unique identifier of the experiment.
You can find the number also in the output of the benchmark script.

### Cleanup

The script is supposed to clean up and remove everything from the cluster that is related to the experiment after finishing.
If something goes wrong, you can also clean up manually with `bexperiment stop` (removes everything) or `bexperiment stop -e <code>` (removes everything that is related to experiment `<code>`).


### Evaluate Results

At the end of a benchmark you will see a summary like

<details>
<summary>Show <a href="https://github.com/Beuth-Erdelt/Benchmark-Experiment-Host-Manager/blob/master/logs_tests/docs_ycsb_scylladb_summary.md" target="_blank" rel="noopener">docs_ycsb_scylladb.log</a></summary>

```markdown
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
```

</details>


## Monitoring

[Monitoring](Monitoring.md) can be activated for DBMS only (`-m`) or for all components (`-mc`).
Metrics are sampled every few seconds, so the benchmarking phase should take at least a minute.
This run uses SF=3 and 10.000.000 operations (`-xop`).

All metrics in monitoring are summed across all matching components.
For a ScyllaDB cluster, this means that used memory, CPU time, etc. are summed across all nodes.

```bash
bexhoma ycsb \
  -dbms ScyllaDB \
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
  -lc 8 \
  -lr 16Gi \
  -rr 16Gi \
  -rss 50Gi \
  -rnn $BEXHOMA_NODE_SUT -rnl $BEXHOMA_NODE_LOAD -rnb $BEXHOMA_NODE_BENCHMARK \
  run &>$LOG_DIR/docs_ycsb_scylladb_monitoring.log
```

### Example Result

<details>
<summary>Show <a href="https://github.com/Beuth-Erdelt/Benchmark-Experiment-Host-Manager/blob/master/logs_tests/docs_ycsb_scylladb_monitoring_summary.md" target="_blank" rel="noopener">docs_ycsb_scylladb_monitoring.log</a></summary>

```markdown
## Show Summary

### Workload
YCSB SF=3
* Type: ycsb
* Duration: 423s 
* Code: 1796661037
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
  * Experiment uses bexhoma version 0.13.5.
  * System metrics are monitored by a cluster-wide installation for the SUT.
  * Application metrics are monitored by sidecar containers.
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
  * Loading of a configuration is aborted when its SUT and loading pods stay idle (below 0.05 CPUs) for 15 minutes.
  * SUT requests 4 CPU and 16Gi RAM. CPU limit is 8. RAM limit is 16Gi.

### Connections
* scylladb-1-1-1-1 uses docker image scylladb/scylla:2026.4.0
  * RAM:2164173156352
  * CPU:INTEL(R) XEON(R) PLATINUM 8570
  * Cores:224
  * host:6.8.0-147-generic
  * node:cl-worker36
  * disk:1016785
  * datadisk:6528
  * volume_size:1.8T
  * volume_used:993G
  * cpu_list:0-223
  * requests_cpu:4
  * requests_memory:16Gi
  * limits_cpu:8
  * limits_memory:16Gi
  * resources_total: 4.0 CPU, 16.0 GiB RAM requested in 1 pods
    * sut: 1 x, 4.0 CPU, 16.0 GiB RAM
  * load_durability: relaxed
  * eval_parameters
    * code:1796661037

### Ingestion
* ScyllaDB-1: 8 of 8 units ok

### SUT Container Restarts
* bexhoma-sut-scylladb-1-1796661037-7dbb6fc66c-xqp68: 0

### Workflow

#### Actual

* DBMS ScyllaDB-1 - Experiment 1 Client 1: ycsb (1 pods)

#### Planned

* DBMS ScyllaDB-1 - Experiment 1 Client 1: ycsb (1 pods)

### Loading

#### Per Connection

| connection         |   experiment_run |   threads |   target |   pod_count |   errors |   [OVERALL].Throughput(ops/sec) |   [OVERALL].RunTime(ms) |   [INSERT].Return=OK |   [INSERT].99thPercentileLatency(us) |   SF |   Throughput [SF/h] |
|:-------------------|-----------------:|----------:|---------:|------------:|---------:|--------------------------------:|------------------------:|---------------------:|-------------------------------------:|-----:|--------------------:|
| scylladb-1-1-0-1-1 |             1.00 |      8.00 | 24576.00 |        8.00 |     0.00 |                         9829.88 |                38149.00 |            375000.00 |                              3771.00 | 3.00 |              283.10 |
| scylladb-1-1-0-1-2 |             1.00 |      8.00 | 24576.00 |        8.00 |     0.00 |                        11565.15 |                32425.00 |            375000.00 |                              3649.00 | 3.00 |              333.08 |
| scylladb-1-1-0-1-3 |             1.00 |      8.00 | 24576.00 |        8.00 |     0.00 |                        11858.08 |                31624.00 |            375000.00 |                              3565.00 | 3.00 |              341.51 |
| scylladb-1-1-0-1-4 |             1.00 |      8.00 | 24576.00 |        8.00 |     0.00 |                        12829.28 |                29230.00 |            375000.00 |                              3321.00 | 3.00 |              369.48 |
| scylladb-1-1-0-1-5 |             1.00 |      8.00 | 24576.00 |        8.00 |     0.00 |                        10187.17 |                36811.00 |            375000.00 |                              3687.00 | 3.00 |              293.39 |
| scylladb-1-1-0-1-6 |             1.00 |      8.00 | 24576.00 |        8.00 |     0.00 |                        10443.65 |                35907.00 |            375000.00 |                              3813.00 | 3.00 |              300.78 |
| scylladb-1-1-0-1-7 |             1.00 |      8.00 | 24576.00 |        8.00 |     0.00 |                        10835.02 |                34610.00 |            375000.00 |                              3513.00 | 3.00 |              312.05 |
| scylladb-1-1-0-1-8 |             1.00 |      8.00 | 24576.00 |        8.00 |     0.00 |                        10394.72 |                36076.00 |            375000.00 |                              3807.00 | 3.00 |              299.37 |

#### Per Run

| DBMS         |   experiment_run |   threads |    target |   pod_count |   errors |   SF |   Throughput [SF/h] |   [OVERALL].Throughput(ops/sec) |   [OVERALL].RunTime(ms) |   [INSERT].Return=OK |   [INSERT].99thPercentileLatency(us) |
|:-------------|-----------------:|----------:|----------:|------------:|---------:|-----:|--------------------:|--------------------------------:|------------------------:|---------------------:|-------------------------------------:|
| ScyllaDB-1-1 |             1.00 |     64.00 | 196608.00 |        8.00 |     0.00 | 3.00 |              283.10 |                        87942.95 |                38149.00 |           3000000.00 |                              3640.75 |

### Benchmarking

#### Per Connection

| connection         | phase          | job              |   experiment_run |   client |   benchmark_run |   child |   threads |   target |   errors |   [OVERALL].Throughput(ops/sec) |   [OVERALL].RunTime(ms) |   [READ].Return=OK |   [READ].99thPercentileLatency(us) |   [UPDATE].Return=OK |   [UPDATE].99thPercentileLatency(us) |
|:-------------------|:---------------|:-----------------|-----------------:|---------:|----------------:|--------:|----------:|---------:|---------:|--------------------------------:|------------------------:|-------------------:|-----------------------------------:|---------------------:|-------------------------------------:|
| scylladb-1-1-1-1-1 | scylladb-1-1-1 | scylladb-1-1-1-1 |                1 |        1 |               1 |       1 |       128 |    65536 |        0 |                        58232.64 |               171725.00 |            4999692 |                            4495.00 |              5000308 |                              4983.00 |

#### Per Phase

| DBMS           | phase          |   experiment_run |   client |   benchmark_run |   pod_count |   threads |   target |   errors |   [OVERALL].Throughput(ops/sec) |   [OVERALL].RunTime(ms) |   [READ].Return=OK |   [READ].99thPercentileLatency(us) |   [UPDATE].Return=OK |   [UPDATE].99thPercentileLatency(us) |
|:---------------|:---------------|-----------------:|---------:|----------------:|------------:|----------:|---------:|---------:|--------------------------------:|------------------------:|-------------------:|-----------------------------------:|---------------------:|-------------------------------------:|
| scylladb-1-1-1 | scylladb-1-1-1 |                1 |        1 |               1 |           1 |       128 |    65536 |        0 |                        58232.64 |               171725.00 |            4999692 |                            4495.00 |              5000308 |                              4983.00 |

#### Reset

| phase          | job              |   experiment_run |   client |   benchmark_run |   time_reset | reset_failed   |
|:---------------|:-----------------|-----------------:|---------:|----------------:|-------------:|:---------------|
| scylladb-1-1-1 | scylladb-1-1-1-1 |                1 |        1 |               1 |         1.00 |                |

### Monitoring

### Loading phase: SUT deployment

| DBMS             |   CPU [CPUs] |   Max CPU |   Max RAM [Gb] |   Max RAM Cached [Gb] |
|:-----------------|-------------:|----------:|---------------:|----------------------:|
| scylladb-1-1-1-1 |       155.76 |      2.50 |          12.08 |                 12.10 |

### Benchmarking phase: SUT deployment

| DBMS             |   CPU [CPUs] |   Max CPU |   Max RAM [Gb] |   Max RAM Cached [Gb] |
|:-----------------|-------------:|----------:|---------------:|----------------------:|
| scylladb-1-1-1-1 |       267.96 |      2.16 |          12.08 |                 12.11 |

### Application Metrics

#### Loading phase: SUT deployment

| DBMS             |   Read Requests [ops/s] |   Write Requests [ops/s] |   Read Latency p99, Slowest Shard [ms] |   Write Latency p99, Slowest Shard [ms] |   Read and Write Timeouts [count] |
|:-----------------|------------------------:|-------------------------:|---------------------------------------:|----------------------------------------:|----------------------------------:|
| scylladb-1-1-1-1 |                   17.73 |                 88861.60 |                                   8.19 |                                    5.12 |                              0.00 |

#### Benchmarking phase: SUT deployment

| DBMS             |   Read Requests [ops/s] |   Write Requests [ops/s] |   Read Latency p99, Slowest Shard [ms] |   Write Latency p99, Slowest Shard [ms] |   Read and Write Timeouts [count] |
|:-----------------|------------------------:|-------------------------:|---------------------------------------:|----------------------------------------:|----------------------------------:|
| scylladb-1-1-1-1 |                32044.33 |                 32083.87 |                                   1.54 |                                    1.28 |                              0.00 |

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
* TEST passed: All expected metrics present (56 metric files)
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
```

</details>

Seastar polls for work, so a shard keeps its core busy even when it has little to do.
The CPU usage of the container is therefore not a measure of load; the metric `scylladb_reactor_utilization` is.

### Application Metrics

ScyllaDB serves its metrics itself on port 9180, so there is no exporter sidecar.
Collecting them is activated by `-m -ma`, for a single node and for a cluster.
The request rates need a phase longer than the scrape interval of 30 s; they show 0 for shorter ones.
The metric set `scylladb` in [cluster.config](https://github.com/Beuth-Erdelt/Benchmark-Experiment-Host-Manager/blob/master/k8s-cluster.config) contains:

| Metric | Title |
|---|---|
| `scylladb_read_rate` | Read Requests [ops/s] |
| `scylladb_write_rate` | Write Requests [ops/s] |
| `scylladb_read_latency_p99` | Read Latency p99, Slowest Shard [ms] |
| `scylladb_write_latency_p99` | Write Latency p99, Slowest Shard [ms] |
| `scylladb_timeouts` | Read and Write Timeouts [count] |
| `scylladb_unavailables` | Read and Write Unavailables [count] |
| `scylladb_compaction_pending` | Pending Compactions [count] |
| `scylladb_reads_queued` | Queued Reads [count] |
| `scylladb_writes_background` | Background Writes [count] |
| `scylladb_cache_hit_rate` | Row Cache Hit Rate [0..1] |
| `scylladb_reactor_utilization` | Reactor Utilization, Average of Shards [%] |
| `scylladb_commitlog_size` | Commit Log Size [GiB] |

The first seven have the titles of their [Cassandra](Example-Cassandra.md#application-metrics) counterparts (the latency per shard instead of per node).
ScyllaDB has no key cache, and per-table metrics such as live SSTables are off by default.

See [Metrics](Example-Metrics.md) for application metrics of all DBMS.


## Persistent Storage

The default behaviour of bexhoma is that the database is stored inside the ephemeral storage of the Docker container.
If your cluster allows dynamic provisioning of volumes, you might request a persistent storage of a certain type (storageClass) and size.
With repetitions (`-nc`), `-rsr` removes an existing volume only before the first repetition and later repetitions reuse it without loading; `-rsrp` removes it before every repetition. See [Concepts](Concepts.md).

`-rst` puts the data on a volume, here for a single node.
`-rsr` removes an existing volume at the start, and `-nc 2` repeats the experiment, so the second repetition runs on the data loaded by the first:

```bash
bexhoma ycsb \
  -dbms ScyllaDB \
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
  -lc 8 \
  -lr 16Gi \
  -rr 16Gi \
  -rsr \
  -rss 50Gi \
  -rst $BEXHOMA_STORAGE_CLASS \
  -rnn $BEXHOMA_NODE_SUT -rnl $BEXHOMA_NODE_LOAD -rnb $BEXHOMA_NODE_BENCHMARK \
  run &>$LOG_DIR/docs_ycsb_scylladb_storage.log
```

### Example Result

<details>
<summary>Show <a href="https://github.com/Beuth-Erdelt/Benchmark-Experiment-Host-Manager/blob/master/logs_tests/docs_ycsb_scylladb_storage_summary.md" target="_blank" rel="noopener">docs_ycsb_scylladb_storage.log</a></summary>

```markdown
## Show Summary

### Workload
YCSB SF=1
* Type: ycsb
* Duration: 618s 
* Code: 1796661483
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
  * Experiment is limited to DBMS ['ScyllaDB'].
  * Import is handled by 8 processes (pods).
  * Loading is fixed to cl-worker38.
  * Benchmarking is fixed to cl-worker38.
  * SUT is fixed to cl-worker36.
  * Database is persisted to disk of type nvme and size 50Gi. Persistent storage is removed at experiment start.
  * Loading is tested with [64] threads, split into [8] pods.
  * Benchmarking is tested with [128] threads, split into [1] pods.
  * Benchmarking is run as [1] times the number of benchmarking pods.
  * Experiment is run 2 times.
  * Loading of a configuration is aborted when its SUT and loading pods stay idle (below 0.05 CPUs) for 15 minutes.
  * SUT requests 4 CPU and 16Gi RAM. CPU limit is 8. RAM limit is 16Gi.

### Connections
* scylladb-1-1-1-1 uses docker image scylladb/scylla:2026.4.0
  * RAM:2164173156352
  * CPU:INTEL(R) XEON(R) PLATINUM 8570
  * Cores:224
  * host:6.8.0-147-generic
  * node:cl-worker36
  * disk:1010262
  * datadisk:3414
  * volume_size:49G
  * volume_used:3.4G
  * cpu_list:0-223
  * requests_cpu:4
  * requests_memory:16Gi
  * limits_cpu:8
  * limits_memory:16Gi
  * resources_total: 4.0 CPU, 16.0 GiB RAM requested in 1 pods
    * sut: 1 x, 4.0 CPU, 16.0 GiB RAM
  * load_durability: relaxed
  * eval_parameters
    * code:1796661483
* scylladb-1-2-1-1 uses docker image scylladb/scylla:2026.4.0
  * RAM:2164173156352
  * CPU:INTEL(R) XEON(R) PLATINUM 8570
  * Cores:224
  * host:6.8.0-147-generic
  * node:cl-worker36
  * disk:1010265
  * datadisk:1990
  * volume_size:49G
  * volume_used:2.0G
  * cpu_list:0-223
  * requests_cpu:4
  * requests_memory:16Gi
  * limits_cpu:8
  * limits_memory:16Gi
  * resources_total: 4.0 CPU, 16.0 GiB RAM requested in 1 pods
    * sut: 1 x, 4.0 CPU, 16.0 GiB RAM
  * load_durability: relaxed
  * eval_parameters
    * code:1796661483

### Inherited Loading
* loading skipped, loading times copied from an earlier repetition: ScyllaDB-1-2

### Data Parameters of Reused Volumes
* ScyllaDB-1: DDL values of the volume: num_worker_replicas=1, tablets=true
* ScyllaDB-1: loading values of the volume: script=Schema, indexing=Checks, insert_order=hashed

### Ingestion
* ScyllaDB-1: 8 of 8 units ok

### SUT Container Restarts
* bexhoma-sut-scylladb-1-1796661483-647df7bd66-8d5ng: 0
* bexhoma-sut-scylladb-1-1796661483-5c97556ff7-xp65w: 0

### Workflow

#### Actual

* DBMS ScyllaDB-1 - Experiment 1 Client 1: ycsb (1 pods)
* DBMS ScyllaDB-1 - Experiment 2 Client 1: ycsb (1 pods)

#### Planned

* DBMS ScyllaDB-1 - Experiment 1 Client 1: ycsb (1 pods)
* DBMS ScyllaDB-1 - Experiment 2 Client 1: ycsb (1 pods)

### Loading

#### Per Connection

| connection         |   experiment_run |   threads |   target |   pod_count |   errors |   [OVERALL].Throughput(ops/sec) |   [OVERALL].RunTime(ms) |   [INSERT].Return=OK |   [INSERT].99thPercentileLatency(us) |   SF |   Throughput [SF/h] |
|:-------------------|-----------------:|----------:|---------:|------------:|---------:|--------------------------------:|------------------------:|---------------------:|-------------------------------------:|-----:|--------------------:|
| scylladb-1-1-0-1-1 |             1.00 |      8.00 | 24576.00 |        8.00 |     0.00 |                         9748.87 |                12822.00 |            125000.00 |                              4667.00 | 1.00 |              280.77 |
| scylladb-1-1-0-1-2 |             1.00 |      8.00 | 24576.00 |        8.00 |     0.00 |                         8503.98 |                14699.00 |            125000.00 |                              5215.00 | 1.00 |              244.91 |
| scylladb-1-1-0-1-3 |             1.00 |      8.00 | 24576.00 |        8.00 |     0.00 |                         8325.56 |                15014.00 |            125000.00 |                              5087.00 | 1.00 |              239.78 |
| scylladb-1-1-0-1-4 |             1.00 |      8.00 | 24576.00 |        8.00 |     0.00 |                         8643.34 |                14462.00 |            125000.00 |                              5115.00 | 1.00 |              248.93 |
| scylladb-1-1-0-1-5 |             1.00 |      8.00 | 24576.00 |        8.00 |     0.00 |                         9770.97 |                12793.00 |            125000.00 |                              4699.00 | 1.00 |              281.40 |
| scylladb-1-1-0-1-6 |             1.00 |      8.00 | 24576.00 |        8.00 |     0.00 |                         9759.53 |                12808.00 |            125000.00 |                              4651.00 | 1.00 |              281.07 |
| scylladb-1-1-0-1-7 |             1.00 |      8.00 | 24576.00 |        8.00 |     0.00 |                         9386.50 |                13317.00 |            125000.00 |                              4639.00 | 1.00 |              270.33 |
| scylladb-1-1-0-1-8 |             1.00 |      8.00 | 24576.00 |        8.00 |     0.00 |                         9138.09 |                13679.00 |            125000.00 |                              4907.00 | 1.00 |              263.18 |

#### Per Run

| DBMS         |   experiment_run |   threads |    target |   pod_count |   errors |   SF |   Throughput [SF/h] |   [OVERALL].Throughput(ops/sec) |   [OVERALL].RunTime(ms) |   [INSERT].Return=OK |   [INSERT].99thPercentileLatency(us) |
|:-------------|-----------------:|----------:|----------:|------------:|---------:|-----:|--------------------:|--------------------------------:|------------------------:|---------------------:|-------------------------------------:|
| ScyllaDB-1-1 |             1.00 |     64.00 | 196608.00 |        8.00 |     0.00 | 1.00 |              239.78 |                        73276.84 |                15014.00 |           1000000.00 |                              4872.50 |

### Benchmarking

#### Per Connection

| connection         | phase          | job              |   experiment_run |   client |   benchmark_run |   child |   threads |   target |   errors |   [OVERALL].Throughput(ops/sec) |   [OVERALL].RunTime(ms) |   [READ].Return=OK |   [READ].99thPercentileLatency(us) |   [UPDATE].Return=OK |   [UPDATE].99thPercentileLatency(us) |
|:-------------------|:---------------|:-----------------|-----------------:|---------:|----------------:|--------:|----------:|---------:|---------:|--------------------------------:|------------------------:|-------------------:|-----------------------------------:|---------------------:|-------------------------------------:|
| scylladb-1-1-1-1-1 | scylladb-1-1-1 | scylladb-1-1-1-1 |                1 |        1 |               1 |       1 |       128 |    65536 |        0 |                        56677.13 |                88219.00 |            2499190 |                            4747.00 |              2500810 |                              5243.00 |
| scylladb-1-2-1-1-1 | scylladb-1-2-1 | scylladb-1-2-1-1 |                2 |        1 |               1 |       1 |       128 |    65536 |        0 |                        50408.82 |                99189.00 |            2501412 |                            6591.00 |              2498588 |                              6055.00 |

#### Per Phase

| DBMS           | phase          |   experiment_run |   client |   benchmark_run |   pod_count |   threads |   target |   errors |   [OVERALL].Throughput(ops/sec) |   [OVERALL].RunTime(ms) |   [READ].Return=OK |   [READ].99thPercentileLatency(us) |   [UPDATE].Return=OK |   [UPDATE].99thPercentileLatency(us) |
|:---------------|:---------------|-----------------:|---------:|----------------:|------------:|----------:|---------:|---------:|--------------------------------:|------------------------:|-------------------:|-----------------------------------:|---------------------:|-------------------------------------:|
| scylladb-1-1-1 | scylladb-1-1-1 |                1 |        1 |               1 |           1 |       128 |    65536 |        0 |                        56677.13 |                88219.00 |            2499190 |                            4747.00 |              2500810 |                              5243.00 |
| scylladb-1-2-1 | scylladb-1-2-1 |                2 |        1 |               1 |           1 |       128 |    65536 |        0 |                        50408.82 |                99189.00 |            2501412 |                            6591.00 |              2498588 |                              6055.00 |

#### Reset

| phase          | job              |   experiment_run |   client |   benchmark_run |   time_reset | reset_failed   |
|:---------------|:-----------------|-----------------:|---------:|----------------:|-------------:|:---------------|
| scylladb-1-1-1 | scylladb-1-1-1-1 |                1 |        1 |               1 |         1.00 |                |
| scylladb-1-2-1 | scylladb-1-2-1-1 |                2 |        1 |               1 |         2.00 |                |

### Monitoring

### Loading phase: SUT deployment

| DBMS             |   CPU [CPUs] |   Max CPU |   Max RAM [Gb] |   Max RAM Cached [Gb] |
|:-----------------|-------------:|----------:|---------------:|----------------------:|
| scylladb-1-1-1-1 |        49.29 |      1.13 |           5.29 |                  5.30 |

### Benchmarking phase: SUT deployment

| DBMS             |   CPU [CPUs] |   Max CPU |   Max RAM [Gb] |   Max RAM Cached [Gb] |
|:-----------------|-------------:|----------:|---------------:|----------------------:|
| scylladb-1-1-1-1 |       119.20 |      1.45 |           8.21 |                  8.23 |
| scylladb-1-2-1-1 |       148.54 |      3.71 |           3.62 |                  3.62 |

### Application Metrics

#### Loading phase: SUT deployment

| DBMS             |   Read Requests [ops/s] |   Write Requests [ops/s] |   Read Latency p99, Slowest Shard [ms] |   Write Latency p99, Slowest Shard [ms] |   Read and Write Timeouts [count] |
|:-----------------|------------------------:|-------------------------:|---------------------------------------:|----------------------------------------:|----------------------------------:|
| scylladb-1-1-1-1 |                   17.70 |                     0.20 |                                   0.64 |                                    3.07 |                              0.00 |

#### Benchmarking phase: SUT deployment

| DBMS             |   Read Requests [ops/s] |   Write Requests [ops/s] |   Read Latency p99, Slowest Shard [ms] |   Write Latency p99, Slowest Shard [ms] |   Read and Write Timeouts [count] |
|:-----------------|------------------------:|-------------------------:|---------------------------------------:|----------------------------------------:|----------------------------------:|
| scylladb-1-1-1-1 |                31367.33 |                 31442.63 |                                   1.28 |                                   20.48 |                              0.00 |
| scylladb-1-2-1-1 |                26822.67 |                 26809.33 |                                  10.24 |                                    6.14 |                              0.00 |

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
* TEST passed: All expected metrics present (123 metric files)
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
```

</details>


## Variants

### Cluster

If you want to deploy ScyllaDB as a cluster, you can set the number of workers `-nw`.
The nodes start one after the other, loading starts when the last one has joined.
`-rnw` schedules the worker pods on the given nodes, one pod per node:

```bash
bexhoma ycsb \
  -dbms ScyllaDB \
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
  -nw 3 \
  -xop 5 \
  -m \
  -ma \
  -ar \
  -lc 8 \
  -lr 16Gi \
  -rr 16Gi \
  -rss 50Gi \
  -rnw $BEXHOMA_NODES_WORKER \
  -rnl $BEXHOMA_NODE_LOAD -rnb $BEXHOMA_NODE_BENCHMARK \
  run &>$LOG_DIR/docs_ycsb_scylladb_cluster.log
```

#### Example Result

<details>
<summary>Show <a href="https://github.com/Beuth-Erdelt/Benchmark-Experiment-Host-Manager/blob/master/logs_tests/docs_ycsb_scylladb_cluster_summary.md" target="_blank" rel="noopener">docs_ycsb_scylladb_cluster.log</a></summary>

```markdown
## Show Summary

### Workload
YCSB SF=1
* Type: ycsb
* Duration: 345s 
* Code: 1796657230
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
  * Distributed DBMS uses 3 worker nodes, 0 replicas and 0 shards per node.
  * SUT requests 4 CPU and 16Gi RAM. CPU limit is 8. RAM limit is 16Gi.

### Connections
* scylladbcluster-1-1-1-1 uses docker image scylladb/scylla:2026.4.0
  * RAM:1081742733312
  * CPU:AMD EPYC 7502 32-Core Processor
  * Cores:128
  * host:6.8.0-146-generic
  * node:cl-worker29
  * disk:1425226
  * datadisk:11
  * volume_size:1.8T
  * volume_used:1.4T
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
    * disk:1425226
    * datadisk:1142
    * volume_size:1.8T
    * volume_used:1.4T
    * cpu_list:0-127
  * worker 1
    * RAM:2164173156352
    * CPU:INTEL(R) XEON(R) PLATINUM 8570
    * Cores:224
    * host:6.8.0-147-generic
    * node:cl-worker36
    * disk:1011566
    * datadisk:2004
    * volume_size:1.8T
    * volume_used:988G
    * cpu_list:0-223
  * worker 2
    * RAM:1081853997056
    * CPU:Intel(R) Xeon(R) Gold 6438Y+
    * Cores:128
    * host:6.8.0-137-generic
    * node:cl-worker37
    * disk:612956
    * datadisk:1103
    * volume_size:879G
    * volume_used:599G
    * cpu_list:0-127
  * resources_total: 12.25 CPU, 48.5 GiB RAM requested in 4 pods
    * sut: 1 x, 0.25 CPU, 0.5 GiB RAM
    * worker: 3 x, 12.0 CPU, 48.0 GiB RAM
  * load_durability: relaxed
  * eval_parameters
    * code:1796657230
    * BEXHOMA_WORKERS:3

### Ingestion
* ScyllaDBCluster-1: 8 of 8 units ok

### SUT Container Restarts
* bexhoma-sut-scylladbcluster-1-1796657230-5464b5c5c5-wrk82: 0
* bx-w-scylladbcluster-1-1796657230-0: 0
* bx-w-scylladbcluster-1-1796657230-1: 0
* bx-w-scylladbcluster-1-1796657230-2: 0

### Workflow

#### Actual

* DBMS ScyllaDBCluster-1 - Experiment 1 Client 1: ycsb (1 pods)

#### Planned

* DBMS ScyllaDBCluster-1 - Experiment 1 Client 1: ycsb (1 pods)

### Loading

#### Per Connection

| connection                |   experiment_run |   threads |   target |   pod_count |   errors |   [OVERALL].Throughput(ops/sec) |   [OVERALL].RunTime(ms) |   [INSERT].Return=OK |   [INSERT].99thPercentileLatency(us) |   SF |   Throughput [SF/h] |
|:--------------------------|-----------------:|----------:|---------:|------------:|---------:|--------------------------------:|------------------------:|---------------------:|-------------------------------------:|-----:|--------------------:|
| scylladbcluster-1-1-0-1-1 |             1.00 |      8.00 | 24576.00 |        8.00 |     0.00 |                         8138.55 |                15359.00 |            125000.00 |                              2559.00 | 1.00 |              234.39 |
| scylladbcluster-1-1-0-1-2 |             1.00 |      8.00 | 24576.00 |        8.00 |     0.00 |                         7611.28 |                16423.00 |            125000.00 |                              2667.00 | 1.00 |              219.20 |
| scylladbcluster-1-1-0-1-3 |             1.00 |      8.00 | 24576.00 |        8.00 |     0.00 |                        10209.92 |                12243.00 |            125000.00 |                              2309.00 | 1.00 |              294.05 |
| scylladbcluster-1-1-0-1-4 |             1.00 |      8.00 | 24576.00 |        8.00 |     0.00 |                        10520.11 |                11882.00 |            125000.00 |                              2163.00 | 1.00 |              302.98 |
| scylladbcluster-1-1-0-1-5 |             1.00 |      8.00 | 24576.00 |        8.00 |     0.00 |                         7696.10 |                16242.00 |            125000.00 |                              2633.00 | 1.00 |              221.65 |
| scylladbcluster-1-1-0-1-6 |             1.00 |      8.00 | 24576.00 |        8.00 |     0.00 |                         9668.94 |                12928.00 |            125000.00 |                              2353.00 | 1.00 |              278.47 |
| scylladbcluster-1-1-0-1-7 |             1.00 |      8.00 | 24576.00 |        8.00 |     0.00 |                        10405.39 |                12013.00 |            125000.00 |                              2317.00 | 1.00 |              299.68 |
| scylladbcluster-1-1-0-1-8 |             1.00 |      8.00 | 24576.00 |        8.00 |     0.00 |                         8884.15 |                14070.00 |            125000.00 |                              2551.00 | 1.00 |              255.86 |

#### Per Run

| DBMS                |   experiment_run |   threads |    target |   pod_count |   errors |   SF |   Throughput [SF/h] |   [OVERALL].Throughput(ops/sec) |   [OVERALL].RunTime(ms) |   [INSERT].Return=OK |   [INSERT].99thPercentileLatency(us) |
|:--------------------|-----------------:|----------:|----------:|------------:|---------:|-----:|--------------------:|--------------------------------:|------------------------:|---------------------:|-------------------------------------:|
| ScyllaDBCluster-1-1 |             1.00 |     64.00 | 196608.00 |        8.00 |     0.00 | 1.00 |              219.20 |                        73134.43 |                16423.00 |           1000000.00 |                              2444.00 |

### Benchmarking

#### Per Connection

| connection                | phase                 | job                     |   experiment_run |   client |   benchmark_run |   child |   threads |   target |   errors |   [OVERALL].Throughput(ops/sec) |   [OVERALL].RunTime(ms) |   [READ].Return=OK |   [READ].99thPercentileLatency(us) |   [UPDATE].Return=OK |   [UPDATE].99thPercentileLatency(us) |
|:--------------------------|:----------------------|:------------------------|-----------------:|---------:|----------------:|--------:|----------:|---------:|---------:|--------------------------------:|------------------------:|-------------------:|-----------------------------------:|---------------------:|-------------------------------------:|
| scylladbcluster-1-1-1-1-1 | scylladbcluster-1-1-1 | scylladbcluster-1-1-1-1 |                1 |        1 |               1 |       1 |       128 |    65536 |        0 |                        62939.79 |                79441.00 |            2499794 |                            5115.00 |              2500206 |                              4995.00 |

#### Per Phase

| DBMS                  | phase                 |   experiment_run |   client |   benchmark_run |   pod_count |   threads |   target |   errors |   [OVERALL].Throughput(ops/sec) |   [OVERALL].RunTime(ms) |   [READ].Return=OK |   [READ].99thPercentileLatency(us) |   [UPDATE].Return=OK |   [UPDATE].99thPercentileLatency(us) |
|:----------------------|:----------------------|-----------------:|---------:|----------------:|------------:|----------:|---------:|---------:|--------------------------------:|------------------------:|-------------------:|-----------------------------------:|---------------------:|-------------------------------------:|
| scylladbcluster-1-1-1 | scylladbcluster-1-1-1 |                1 |        1 |               1 |           1 |       128 |    65536 |        0 |                        62939.79 |                79441.00 |            2499794 |                            5115.00 |              2500206 |                              4995.00 |

#### Reset

| phase                 | job                     |   experiment_run |   client |   benchmark_run |   time_reset | reset_failed   |
|:----------------------|:------------------------|-----------------:|---------:|----------------:|-------------:|:---------------|
| scylladbcluster-1-1-1 | scylladbcluster-1-1-1-1 |                1 |        1 |               1 |         3.00 |                |

### Monitoring

### Loading phase: component worker

| DBMS                    |   CPU [CPUs] |   Max CPU |   Max RAM [Gb] |   Max RAM Cached [Gb] |
|:------------------------|-------------:|----------:|---------------:|----------------------:|
| scylladbcluster-1-1-1-1 |       147.13 |      3.83 |           5.71 |                  5.72 |

### Benchmarking phase: component worker

| DBMS                    |   CPU [CPUs] |   Max CPU |   Max RAM [Gb] |   Max RAM Cached [Gb] |
|:------------------------|-------------:|----------:|---------------:|----------------------:|
| scylladbcluster-1-1-1-1 |       410.39 |      6.28 |           8.88 |                  8.90 |

### Application Metrics

#### Loading phase: component worker

| DBMS                    |   Read Requests [ops/s] |   Write Requests [ops/s] |   Read Latency p99, Slowest Shard [ms] |   Write Latency p99, Slowest Shard [ms] |   Read and Write Timeouts [count] |
|:------------------------|------------------------:|-------------------------:|---------------------------------------:|----------------------------------------:|----------------------------------:|
| scylladbcluster-1-1-1-1 |                  103.10 |                 11425.40 |                                   1.28 |                                    2.05 |                              0.00 |

#### Benchmarking phase: component worker

| DBMS                    |   Read Requests [ops/s] |   Write Requests [ops/s] |   Read Latency p99, Slowest Shard [ms] |   Write Latency p99, Slowest Shard [ms] |   Read and Write Timeouts [count] |
|:------------------------|------------------------:|-------------------------:|---------------------------------------:|----------------------------------------:|----------------------------------:|
| scylladbcluster-1-1-1-1 |                34163.83 |                 34203.07 |                                  14.34 |                                   10.24 |                              0.00 |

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
* TEST passed: All expected metrics present (56 metric files)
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
```

</details>

### Replication

`-nwr` sets the replication factor of the keyspace (default 1):

```bash
bexhoma ycsb \
  -dbms ScyllaDB \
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
  -nw 3 \
  -nwr 3 \
  -xop 5 \
  -m \
  -ma \
  -ar \
  -lc 8 \
  -lr 16Gi \
  -rr 16Gi \
  -rss 50Gi \
  -rnw $BEXHOMA_NODES_WORKER \
  -rnl $BEXHOMA_NODE_LOAD -rnb $BEXHOMA_NODE_BENCHMARK \
  run &>$LOG_DIR/docs_ycsb_scylladb_replica.log
```

#### Example Result

<details>
<summary>Show <a href="https://github.com/Beuth-Erdelt/Benchmark-Experiment-Host-Manager/blob/master/logs_tests/docs_ycsb_scylladb_replica_summary.md" target="_blank" rel="noopener">docs_ycsb_scylladb_replica.log</a></summary>

```markdown
## Show Summary

### Workload
YCSB SF=1
* Type: ycsb
* Duration: 318s 
* Code: 1796657597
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
  * RAM:540590792704
  * CPU:AMD EPYC 7352 24-Core Processor
  * Cores:96
  * host:6.8.0-146-generic
  * node:cl-worker25
  * disk:145422
  * datadisk:11
  * volume_size:219G
  * volume_used:143G
  * cpu_list:0-95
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
    * disk:1288954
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
    * disk:1012960
    * datadisk:3405
    * volume_size:1.8T
    * volume_used:990G
    * cpu_list:0-223
  * worker 2
    * RAM:1081853997056
    * CPU:Intel(R) Xeon(R) Gold 6438Y+
    * Cores:128
    * host:6.8.0-137-generic
    * node:cl-worker37
    * disk:615257
    * datadisk:3404
    * volume_size:879G
    * volume_used:601G
    * cpu_list:0-127
  * resources_total: 12.25 CPU, 48.5 GiB RAM requested in 4 pods
    * sut: 1 x, 0.25 CPU, 0.5 GiB RAM
    * worker: 3 x, 12.0 CPU, 48.0 GiB RAM
  * load_durability: relaxed
  * eval_parameters
    * code:1796657597
    * BEXHOMA_REPLICAS:3
    * BEXHOMA_WORKERS:3

### Ingestion
* ScyllaDBCluster-1: 8 of 8 units ok

### SUT Container Restarts
* bexhoma-sut-scylladbcluster-1-1796657597-79f679566d-ntnhg: 0
* bx-w-scylladbcluster-1-1796657597-0: 0
* bx-w-scylladbcluster-1-1796657597-1: 0
* bx-w-scylladbcluster-1-1796657597-2: 0

### Workflow

#### Actual

* DBMS ScyllaDBCluster-1 - Experiment 1 Client 1: ycsb (1 pods)

#### Planned

* DBMS ScyllaDBCluster-1 - Experiment 1 Client 1: ycsb (1 pods)

### Loading

#### Per Connection

| connection                |   experiment_run |   threads |   target |   pod_count |   errors |   [OVERALL].Throughput(ops/sec) |   [OVERALL].RunTime(ms) |   [INSERT].Return=OK |   [INSERT].99thPercentileLatency(us) |   SF |   Throughput [SF/h] |
|:--------------------------|-----------------:|----------:|---------:|------------:|---------:|--------------------------------:|------------------------:|---------------------:|-------------------------------------:|-----:|--------------------:|
| scylladbcluster-1-1-0-1-1 |             1.00 |      8.00 | 24576.00 |        8.00 |     0.00 |                         8467.69 |                14762.00 |            125000.00 |                              6491.00 | 1.00 |              243.87 |
| scylladbcluster-1-1-0-1-2 |             1.00 |      8.00 | 24576.00 |        8.00 |     0.00 |                         9308.21 |                13429.00 |            125000.00 |                              6907.00 | 1.00 |              268.08 |
| scylladbcluster-1-1-0-1-3 |             1.00 |      8.00 | 24576.00 |        8.00 |     0.00 |                         9143.44 |                13671.00 |            125000.00 |                              6839.00 | 1.00 |              263.33 |
| scylladbcluster-1-1-0-1-4 |             1.00 |      8.00 | 24576.00 |        8.00 |     0.00 |                         8679.95 |                14401.00 |            125000.00 |                              6759.00 | 1.00 |              249.98 |
| scylladbcluster-1-1-0-1-5 |             1.00 |      8.00 | 24576.00 |        8.00 |     0.00 |                         7880.97 |                15861.00 |            125000.00 |                              6935.00 | 1.00 |              226.97 |
| scylladbcluster-1-1-0-1-6 |             1.00 |      8.00 | 24576.00 |        8.00 |     0.00 |                         7790.59 |                16045.00 |            125000.00 |                              6719.00 | 1.00 |              224.37 |
| scylladbcluster-1-1-0-1-7 |             1.00 |      8.00 | 24576.00 |        8.00 |     0.00 |                         9627.23 |                12984.00 |            125000.00 |                              6939.00 | 1.00 |              277.26 |
| scylladbcluster-1-1-0-1-8 |             1.00 |      8.00 | 24576.00 |        8.00 |     0.00 |                         8803.44 |                14199.00 |            125000.00 |                              6403.00 | 1.00 |              253.54 |

#### Per Run

| DBMS                |   experiment_run |   threads |    target |   pod_count |   errors |   SF |   Throughput [SF/h] |   [OVERALL].Throughput(ops/sec) |   [OVERALL].RunTime(ms) |   [INSERT].Return=OK |   [INSERT].99thPercentileLatency(us) |
|:--------------------|-----------------:|----------:|----------:|------------:|---------:|-----:|--------------------:|--------------------------------:|------------------------:|---------------------:|-------------------------------------:|
| ScyllaDBCluster-1-1 |             1.00 |     64.00 | 196608.00 |        8.00 |     0.00 | 1.00 |              224.37 |                        69701.52 |                16045.00 |           1000000.00 |                              6749.00 |

### Benchmarking

#### Per Connection

| connection                | phase                 | job                     |   experiment_run |   client |   benchmark_run |   child |   threads |   target |   errors |   [OVERALL].Throughput(ops/sec) |   [OVERALL].RunTime(ms) |   [READ].Return=OK |   [READ].99thPercentileLatency(us) |   [UPDATE].Return=OK |   [UPDATE].99thPercentileLatency(us) |
|:--------------------------|:----------------------|:------------------------|-----------------:|---------:|----------------:|--------:|----------:|---------:|---------:|--------------------------------:|------------------------:|-------------------:|-----------------------------------:|---------------------:|-------------------------------------:|
| scylladbcluster-1-1-1-1-1 | scylladbcluster-1-1-1 | scylladbcluster-1-1-1-1 |                1 |        1 |               1 |       1 |       128 |    65536 |        0 |                        62941.38 |                79439.00 |            2500578 |                            4339.00 |              2499422 |                              4387.00 |

#### Per Phase

| DBMS                  | phase                 |   experiment_run |   client |   benchmark_run |   pod_count |   threads |   target |   errors |   [OVERALL].Throughput(ops/sec) |   [OVERALL].RunTime(ms) |   [READ].Return=OK |   [READ].99thPercentileLatency(us) |   [UPDATE].Return=OK |   [UPDATE].99thPercentileLatency(us) |
|:----------------------|:----------------------|-----------------:|---------:|----------------:|------------:|----------:|---------:|---------:|--------------------------------:|------------------------:|-------------------:|-----------------------------------:|---------------------:|-------------------------------------:|
| scylladbcluster-1-1-1 | scylladbcluster-1-1-1 |                1 |        1 |               1 |           1 |       128 |    65536 |        0 |                        62941.38 |                79439.00 |            2500578 |                            4339.00 |              2499422 |                              4387.00 |

#### Reset

| phase                 | job                     |   experiment_run |   client |   benchmark_run |   time_reset | reset_failed   |
|:----------------------|:------------------------|-----------------:|---------:|----------------:|-------------:|:---------------|
| scylladbcluster-1-1-1 | scylladbcluster-1-1-1-1 |                1 |        1 |               1 |         3.00 |                |

### Monitoring

### Loading phase: component worker

| DBMS                    |   CPU [CPUs] |   Max CPU |   Max RAM [Gb] |   Max RAM Cached [Gb] |
|:------------------------|-------------:|----------:|---------------:|----------------------:|
| scylladbcluster-1-1-1-1 |       206.58 |      4.68 |          17.20 |                 17.22 |

### Benchmarking phase: component worker

| DBMS                    |   CPU [CPUs] |   Max CPU |   Max RAM [Gb] |   Max RAM Cached [Gb] |
|:------------------------|-------------:|----------:|---------------:|----------------------:|
| scylladbcluster-1-1-1-1 |       487.53 |      7.88 |          23.49 |                 23.51 |

### Application Metrics

#### Loading phase: component worker

| DBMS                    |   Read Requests [ops/s] |   Write Requests [ops/s] |   Read Latency p99, Slowest Shard [ms] |   Write Latency p99, Slowest Shard [ms] |   Read and Write Timeouts [count] |
|:------------------------|------------------------:|-------------------------:|---------------------------------------:|----------------------------------------:|----------------------------------:|
| scylladbcluster-1-1-1-1 |                   52.60 |                  2465.80 |                                   0.64 |                                   10.24 |                              0.00 |

#### Benchmarking phase: component worker

| DBMS                    |   Read Requests [ops/s] |   Write Requests [ops/s] |   Read Latency p99, Slowest Shard [ms] |   Write Latency p99, Slowest Shard [ms] |   Read and Write Timeouts [count] |
|:------------------------|------------------------:|-------------------------:|---------------------------------------:|----------------------------------------:|----------------------------------:|
| scylladbcluster-1-1-1-1 |                33013.30 |                 32966.37 |                                   1.79 |                                    1.02 |                              0.00 |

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
* TEST passed: All expected metrics present (56 metric files)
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
```

</details>

Reads and writes use consistency level `ONE`, the default of the YCSB binding: a request is answered by one replica, the others are written in the background.

### Tablets and Vnodes

ScyllaDB distributes the data of a new keyspace in tablets, which it moves between nodes and shards by load.
Cassandra uses vnodes, a fixed set of token ranges per node.
The DDL parameter `tablets` creates the keyspace with either; a comma list compares both in one experiment:

```bash
bexhoma ycsb \
  -dbms ScyllaDB \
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
  -nw 3 \
  -nwr 3 \
  -xddl tablets=true,false \
  -xop 5 \
  -m \
  -ma \
  -ar \
  -lc 8 \
  -lr 16Gi \
  -rr 16Gi \
  -rss 50Gi \
  -rnw $BEXHOMA_NODES_WORKER \
  -rnl $BEXHOMA_NODE_LOAD -rnb $BEXHOMA_NODE_BENCHMARK \
  run &>$LOG_DIR/docs_ycsb_scylladb_tablets.log
```

#### Example Result

<details>
<summary>Show <a href="https://github.com/Beuth-Erdelt/Benchmark-Experiment-Host-Manager/blob/master/logs_tests/docs_ycsb_scylladb_tablets_summary.md" target="_blank" rel="noopener">docs_ycsb_scylladb_tablets.log</a></summary>

```markdown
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
```

</details>

### Comparison with Cassandra

Both DBMS run the same YCSB binding, keyspace and table, so they can be compared in one experiment.
Give both the same resources: ScyllaDB starts one shard per CPU of the limit, Cassandra sizes its thread pools from the CPUs it sees and its heap from the memory limit.

```bash
bexhoma ycsb \
  -dbms Cassandra ScyllaDB \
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
  -nw 3 \
  -nwr 3 \
  -xop 5 \
  -m \
  -ma \
  -ar \
  -ms $BEXHOMA_MS \
  -mse 1 \
  -lc 8 \
  -lr 16Gi \
  -rc 8 \
  -rr 16Gi \
  -rss 50Gi \
  -rnw $BEXHOMA_NODES_WORKER \
  -rnl $BEXHOMA_NODE_LOAD -rnb $BEXHOMA_NODE_BENCHMARK \
  run &>$LOG_DIR/docs_ycsb_scylladb_cassandra.log
```

#### Example Result

<details>
<summary>Show <a href="https://github.com/Beuth-Erdelt/Benchmark-Experiment-Host-Manager/blob/master/logs_tests/docs_ycsb_scylladb_cassandra_summary.md" target="_blank" rel="noopener">docs_ycsb_scylladb_cassandra.log</a></summary>

```markdown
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
```

</details>

`-mse 1` runs one DBMS after the other on the same worker nodes.
The application metrics have the same titles where both DBMS have the value, see [Application Metrics](#application-metrics).


## Technical Details

### Configuration of Bexhoma

There are two configuration keys, chosen by `-nw` with `-dbms ScyllaDB`:

- `ScyllaDB` (`-nw 0`): a single node in the SUT pod.
- `ScyllaDBCluster` (`-nw` > 0): a stateful set of nodes with a headless service.

In `cluster.config` there is a section:

```python
'ScyllaDB': {
    'abbreviation': 'sc',
    'loadData': 'cqlsh {service_name} 9091 --request-timeout=600 -f {scriptname}',
    'delay_prepare': 10,
    'template': {
        'version': '2026.4.0',
        'alias': 'Wide-Column-2',
        'docker_alias': 'WC2',
        'auth': ["cassandra", ""],
    },
    'logfile': '',
    'datadir': '/var/lib/scylla',
    'priceperhourdollar': 0.0,
    'monitor': { ... },  # Prometheus discovery of the SUT pod on port 9180
},
```

where
* `abbreviation`: short name in the names of volumes and worker pods
* `loadData`: `cqlsh` of the SUT pod; CQL scripts have the suffix `.sql` to run through this command
* `delay_prepare`: the service needs a moment to list a pod that just got ready
* `logfile`: empty, ScyllaDB logs to the output of the container
* `monitor`: Prometheus discovery of the SUT pod (single node) or the worker pods (cluster), scraping ScyllaDB on port 9180

There is no JDBC driver: YCSB runs its `cassandra-cql` binding, selected by `BEXHOMA_DBMS_TYPE = "cassandra"`, as for Cassandra.
DBMSBenchmarker cannot connect, so only YCSB is offered.
The workers get `BEXHOMA_WORKERS`, the number of workers, which the start script needs for the licence.

### Deployment

* Single node: [deploymenttemplate-ScyllaDB.yml](https://github.com/Beuth-Erdelt/Benchmark-Experiment-Host-Manager/blob/master/k8s/deploymenttemplate-ScyllaDB.yml), one SUT pod.
* Cluster (`-nw` > 0): [deploymenttemplate-ScyllaDBCluster.yml](https://github.com/Beuth-Erdelt/Benchmark-Experiment-Host-Manager/blob/master/k8s/deploymenttemplate-ScyllaDBCluster.yml), a stateful set of nodes with a headless service.
  * The first worker is the seed.
  * The nodes start one after the other, and bexhoma starts loading when the last one has joined.
  * The SUT pod is a placeholder that runs `cqlsh` for the scripts.
* The driver connects to every node it discovers on the port of its contact points. So YCSB reaches a cluster through the workers on port 9042 and a single node through the SUT service on port 9091.
* ScyllaDB runs in developer mode (`--developer-mode 1`) and without `iotune` at start (`--io-setup 0`). In production mode, the image measures the disk with `iotune` at every start and does not start when that fails, which it does on software RAID; ScyllaDB itself refuses to start in production mode without the measured disk properties ("Bad I/O Scheduler configuration"). Developer mode turns off these checks of the environment (also the check for XFS); shards, memory and the other options are set explicitly as below. The I/O scheduler runs without measured disk properties.
* Seastar would size itself from the node, not from the container. The start script derives the options from the limits of the container:
  * `--smp`: the CPU limit, at most one shard per 1.1 GiB of memory (1 GiB per shard is the minimum of ScyllaDB), at most the share of the licence. Set it per run with `--set deployment[bexhoma-deployment-scylladb].container[dbms].env.SCYLLA_SMP=4` (for the cluster workers: `statefulset[bexhoma-worker]`).
  * `--memory`: 80% of the memory limit. Seastar keeps a reserve for the process outside of it and refuses to start when `--memory` and the reserve exceed the limit (with 90% of 16 GiB it did).
  * `--max-networking-io-control-blocks`: Linux AIO requests are limited per node (`fs.aio-max-nr`, often 65536), shared by all pods there, and Seastar needs 1026 per shard for storage and reserves 10000 per shard for networking. The start script reserves fewer for networking, so that a ScyllaDB takes at most half of the requests of the node and a second one fits next to it, such as the pod of the previous configuration that is still draining. It reserves fewer still when the node has fewer free, and stops with an error when even 100 per shard do not fit. Bexhoma does not change the settings of nodes.
  * `--overprovisioned` stays on (the default of the image), since the pods share cores with others.
* The image has no `tar`, which `kubectl cp` needs to copy the scripts into the pod and results out of it. An init container `include-client` copies a static `busybox` (musl build) into an `emptyDir` as `tar`, and the `PATH` of the container is the one of the image with that folder appended.
* The image runs as the user `scylla`, and ScyllaDB requires its work directory to belong to that user. The root of a new volume belongs to root, so the work directory is the folder `scylla` in the volume, and the pod gets an `fsGroup` to create it.

### Schema and Scripts

The scripts in [experiments/ycsb/ScyllaDB](https://github.com/Beuth-Erdelt/Benchmark-Experiment-Host-Manager/tree/master/experiments/ycsb/ScyllaDB) are CQL with the suffix `.sql`, because bexhoma runs only that suffix through `loadData`:

* `initschema-ycsb.sql` creates the keyspace `ycsb` and the table `usertable`, the same table as for Cassandra. The keyspace uses `NetworkTopologyStrategy`, since tablets do not support `SimpleStrategy`.
* `checkschema-ycsb.sql` shows keyspace (with tablets or vnodes), table and ring. It counts no rows, since `SELECT count(*)` scans the table and runs into the range timeout of the server.
* `save-snapshot.sh` flushes and waits for the compactions after the load, and logs `nodetool tablestats` with the estimated rows per node.

As for Cassandra, `generator.sh` retries a failed insert up to 10 times, 3 s apart, and the test `Loading Phase: all rows inserted` fails when rows are missing.

`-xsbs` has no effect: the binding writes single statements.

DDL parameters (`-xddl`, see [DDL parameters](DBMS.md#ddl-parameters--xddl)):

| Key | Workload | Values | Default | Meaning |
|---|---|---|---|---|
| `num_worker_replicas` | YCSB | integer | `1` | replication_factor of the keyspace ycsb, also set by `-nwr`; reads and writes use consistency level ONE |
| `tablets` | YCSB | `true`, `false` | `true` | data distribution of the keyspace ycsb: tablets (default of ScyllaDB) or vnodes (as Cassandra) |

### Load Durability

`-xld` has no effect, since a keyspace does not exist yet when the durability scripts run: writes go to the commit log, which is synced every 10 s (`commitlog_sync: periodic`).

### Reset Scripts

With `-ar`, [save-snapshot.sh](https://github.com/Beuth-Erdelt/Benchmark-Experiment-Host-Manager/blob/master/experiments/ycsb/ScyllaDB/save-snapshot.sh) runs after the load and before each benchmarking round, in the SUT pod (single node) or in every worker (cluster):

1. Statistics: n/a (no optimizer statistics)
2. Persist: `nodetool flush`, then waits until no compactions are pending (at most 1800 s)
3. Counters: n/a (the metrics cannot be reset)

All runs on this page use `-ar`, so compactions caused by the load do not run during the benchmark.
See [Reset scripts](DBMS.md#reset-scripts--ar) for the reset contract.
