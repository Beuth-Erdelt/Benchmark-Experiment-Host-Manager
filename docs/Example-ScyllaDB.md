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
  -ms 1 \
  -lc 8 \
  -lr 16Gi \
  -rc 8 \
  -rr 16Gi \
  -rss 50Gi \
  -rnw $BEXHOMA_NODES_WORKER \
  -rnl $BEXHOMA_NODE_LOAD -rnb $BEXHOMA_NODE_BENCHMARK \
  run &>$LOG_DIR/docs_ycsb_scylladb_cassandra.log
```

`-ms 1` runs one DBMS after the other on the same worker nodes.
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
* The image has no `tar`, which `kubectl cp` needs to copy the scripts into the pod and results out of it. An init container `include-client` copies a static `busybox` (`busybox:1.37-musl`) into an `emptyDir` as `tar`, and the `PATH` of the container is the one of the image with that folder appended.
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
