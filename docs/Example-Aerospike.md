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

The test script runs further examples: application metrics (`-m -ma`), the storage engine `device` on a persistent volume (`-rst`) that the second run reuses, and a cluster of 3 nodes with replication factor 2 (`-nw 3 -nwr 1`).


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

Aerospike queues the transactions on one record up to `transaction-pending-limit` (default kept); a further write fails with error 14 `KEY_BUSY` ("Hot key") and YCSB does not retry it.
Workload A chooses keys zipfian, so a few records get many concurrent updates, the more so in a cluster, where a write waits for its replica.
A few `[UPDATE-FAILED]` operations then fail the test `Execution Phase: contains FAILED column`; the summary counts them.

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
