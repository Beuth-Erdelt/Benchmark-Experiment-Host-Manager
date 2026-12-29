# Example: Benchmark Trino

This example shows how to benchmark Trino with TPC-H and TPC-DS on a single node and on a cluster managed by bexhoma.

<img src="https://raw.githubusercontent.com/Beuth-Erdelt/Benchmark-Experiment-Host-Manager/master/docs/workflow-sketch-simple.png"/>

[Trino](https://trino.io/) is a distributed SQL query engine for analytical workloads.
It has no storage of its own: bexhoma keeps the tables as [Iceberg](https://iceberg.apache.org/) tables in object storage (S3), so Trino always needs a store, see [Object Storage](#object-storage).
Trino runs as a single node, or as a cluster of one coordinator and `-nw` workers (see [Cluster](#cluster)).
Queries run over JDBC, and Trino generates the data itself (see [Loading](#loading)).

Bexhoma uses version 484 of the image `trinodb/trino`.
Trino is under the Apache License 2.0, which allows publishing benchmark results.

**The results are not official benchmark results.
Exact performance depends on a number of parameters.
You may get different results.
These examples are solely to illustrate how to use bexhoma and show the result evaluation.**

References:
1. [Trino documentation](https://trino.io/docs/current/)
1. [Trino in Docker](https://hub.docker.com/r/trinodb/trino)
1. [Iceberg connector](https://trino.io/docs/current/connector/iceberg.html)
1. [TPC-H connector](https://trino.io/docs/current/connector/tpch.html), [TPC-DS connector](https://trino.io/docs/current/connector/tpcds.html)
1. [File system cache](https://trino.io/docs/current/object-storage/file-system-cache.html)
1. [TPC-H](https://www.tpc.org/tpch/)
1. [TPC-DS](https://www.tpc.org/tpcds/)
1. [Orchestrating DBMS Benchmarking in the Cloud with Kubernetes](https://doi.org/10.1007/978-3-030-94437-7_6)
1. [A Cloud-Native Adoption of Classical DBMS Performance Benchmarks and Tools](https://doi.org/10.1007/978-3-031-68031-1_9)
1. Test script of this page: [test-docs-trino.sh](https://github.com/Beuth-Erdelt/Benchmark-Experiment-Host-Manager/blob/master/scripts/test-docs-trino.sh), [test-docs-trino.ps1](https://github.com/Beuth-Erdelt/Benchmark-Experiment-Host-Manager/blob/master/scripts/test-docs-trino.ps1)


## Perform TPC-H Benchmark

Declare a store in `object_stores` of the cluster context first, see [Object Stores](Config.md#object-stores).
Without S3 in the cluster, a store with the source `garage` is enough to try it out.

You will have to change the node selectors there (to names of nodes, that exist in your cluster - or to leave out the corresponding parameters):
```bash
BEXHOMA_NODE_SUT="cl-worker36"
BEXHOMA_NODE_LOAD="cl-worker38"
BEXHOMA_NODE_BENCHMARK="cl-worker38"
BEXHOMA_NODES_WORKER="cl-worker36+cl-worker37+cl-worker29"
LOG_DIR="./logs_tests"
BEXHOMA_MS=10
BEXHOMA_STORAGE_CLASS="nvme"

mkdir -p $LOG_DIR
```

The experiment is run with the [tpch file](https://github.com/Beuth-Erdelt/Benchmark-Experiment-Host-Manager/blob/master/tpch.py).

Example:
```bash
bexhoma tpch \
  -dbms Trino \
  -sf 1 \
  -nc 1 \
  -ne 1 \
  -nlp 1 \
  -xdt \
  -ms $BEXHOMA_MS \
  -lc 16 \
  -lr 64Gi \
  -rc 16 \
  -rr 64Gi \
  -rnn $BEXHOMA_NODE_SUT -rnl $BEXHOMA_NODE_LOAD -rnb $BEXHOMA_NODE_BENCHMARK \
  -ks no \
  run &>$LOG_DIR/docs_tpch_trino.log
```

This
* creates a bucket and starts a single Trino node with 16 CPUs and 64 GiB RAM (`-rc`, `-lc`, `-rr`, `-lr`)
* creates the TPC-H schema in the bucket and lets Trino fill it at SF 1 (`-sf`)
* runs the 22 TPC-H queries and measures the size of the results (`-xdt`)
* removes the SUT and the bucket (`-ks no`)

### Evaluate Results

The results can be inspected as for every experiment, see [Example: TPC-H](Example-TPC-H.md).


## Monitoring

```bash
bexhoma tpch \
  -dbms Trino \
  -sf 10 \
  -xqr 10 \
  -nc 1 \
  -ne 1 \
  -nlp 1 \
  -xdt \
  -m \
  -ma \
  -ms $BEXHOMA_MS \
  -lc 16 \
  -lr 64Gi \
  -rc 16 \
  -rr 64Gi \
  -rnn $BEXHOMA_NODE_SUT -rnl $BEXHOMA_NODE_LOAD -rnb $BEXHOMA_NODE_BENCHMARK \
  -ks no \
  run &>$LOG_DIR/docs_tpch_trino_monitoring.log
```

### Application Metrics

Trino has its own OpenMetrics endpoint, no exporter is needed: `/metrics` on the HTTP port.
It asks for a user name, without a password.
Bexhoma scrapes the coordinator and all workers and sums over them; only the coordinator counts queries.

| Metric | Query | Title |
|---|---|---|
| `trino_query_rate` | `sum(rate(trino_execution_name_QueryManager_CompletedQueries[5m]))` | Queries [queries/s] |
| `trino_running_queries` | `sum(trino_execution_name_QueryManager_RunningQueries)` | Running Queries [count] |
| `trino_queued_queries` | `sum(trino_execution_name_QueryManager_QueuedQueries)` | Queued Queries [count] |
| `trino_failed_queries` | `sum(trino_execution_name_QueryManager_FailedQueries)` | Failed Queries [count] |
| `trino_queries_killed_oom` | `sum(trino_memory_name_ClusterMemoryManager_QueriesKilledDueToOutOfMemory)` | Queries Killed for Memory [count] |
| `trino_input_rows_rate` | `sum(rate(trino_execution_name_SqlTaskManager_InputPositions[5m]))` | Rows Processed by Tasks [rows/s] |
| `trino_input_bytes_rate` | `sum(rate(trino_execution_name_SqlTaskManager_InputDataSize[5m]))/1024/1024` | Data Processed by Tasks [MiB/s] |
| `trino_memory_reserved` | `sum(trino_memory_type_MemoryPool_name_general_ReservedBytes)/1024/1024` | Memory Reserved by Queries [MiB] |
| `trino_running_splits` | `sum(trino_execution_executor_dedicated_name_ThreadPerDriverTaskExecutor_TotalRunningSplits)` | Running Splits [count] |

Trino has no counters for its requests to the object store there.
Use the network traffic (`-m`) for the volume, see [Object Storage Metrics](Monitoring.md#object-storage-metrics).


## Persistent Storage

```bash
bexhoma tpch \
  -dbms Trino \
  -sf 10 \
  -nc 2 \
  -ne 1 \
  -nlp 1 \
  -xdt \
  -m \
  -ma \
  -ms $BEXHOMA_MS \
  -lc 16 \
  -lr 64Gi \
  -rc 16 \
  -rr 64Gi \
  -rsr \
  -rst $BEXHOMA_STORAGE_CLASS \
  -rnn $BEXHOMA_NODE_SUT -rnl $BEXHOMA_NODE_LOAD -rnb $BEXHOMA_NODE_BENCHMARK \
  -ks no \
  run &>$LOG_DIR/docs_tpch_trino_storage.log
```

The volume holds the catalog, the bucket holds the tables.
Neither is of use without the other, so bexhoma keeps, reuses and removes them as a pair (`-rsr`), see [Lifetime of the Data](Object-Storage.md#lifetime-of-the-data).
The catalog is small: the volume has 1Gi, and `-rst` chooses its storage class, not that of the tables.


## Cache

By default, Trino reads the tables from the bucket for every query.
Only metadata files are cached, in the memory of the coordinator.
`BEXHOMA_S3_CACHE_SIZE` turns on Trino's cache of the tables on the disk of the node, with the given size:

```bash
bexhoma tpch \
  -dbms Trino \
  -sf 10 \
  -xqr 2 \
  -nc 2 \
  -ne 1 \
  -nlp 1 \
  --set 'deployment[bexhoma-deployment-trino].container[dbms].env.BEXHOMA_S3_CACHE_SIZE=20Gi' \
  -xdt \
  -m \
  -ma \
  -ms $BEXHOMA_MS \
  -lc 16 \
  -lr 64Gi \
  -rc 16 \
  -rr 64Gi \
  -rsr \
  -rst $BEXHOMA_STORAGE_CLASS \
  -rnn $BEXHOMA_NODE_SUT -rnl $BEXHOMA_NODE_LOAD -rnb $BEXHOMA_NODE_BENCHMARK \
  -ks no \
  run &>$LOG_DIR/docs_tpch_trino_cache.log
```

* The cache is empty at every start of a pod, and loading does not fill it. So every repetition (`-nc`) starts cold, and a query is hot when it is repeated (`-xqr 2`).
* The cache is on the disk of the node, not on a volume. The node must have the space.
* On a cluster, every worker has a cache of its own. Set the size for the workers, too: `statefulset[bexhoma-worker].container[dbms].env.BEXHOMA_S3_CACHE_SIZE=20Gi`.


## Partitions

```bash
bexhoma tpch \
  -dbms Trino \
  -sf 10 \
  -xddl partition_orders=none,year \
  -xddl partition_lineitem=none,year \
  -nc 1 \
  -ne 1 \
  -nlp 1 \
  -ms $BEXHOMA_MS \
  -lc 16 \
  -lr 64Gi \
  -rc 16 \
  -rr 64Gi \
  -rnn $BEXHOMA_NODE_SUT -rnl $BEXHOMA_NODE_LOAD -rnb $BEXHOMA_NODE_BENCHMARK \
  -ks no \
  run &>$LOG_DIR/docs_tpch_trino_ddl.log
```

The sweep runs every combination, here 4. See [Schema and Scripts](#schema-and-scripts) for all parameters.


## Refresh Stream

```bash
bexhoma tpch \
  -dbms Trino \
  -sf 1 \
  -ne 3 \
  -xrs 3 \
  -nlp 1 \
  -ms $BEXHOMA_MS \
  -lc 16 \
  -lr 64Gi \
  -rc 16 \
  -rr 64Gi \
  -rnn $BEXHOMA_NODE_SUT -rnl $BEXHOMA_NODE_LOAD -rnb $BEXHOMA_NODE_BENCHMARK \
  -ks no \
  run &>$LOG_DIR/docs_tpch_trino_refresh.log
```

The refresh stream inserts and deletes rows with SQL, one statement and one commit per table and batch.
Iceberg writes new files for each and keeps the old ones, as they belong to earlier snapshots: the bucket grows, and later queries read more files.


## TPC-DS

```bash
bexhoma tpcds \
  -dbms Trino \
  -sf 3 \
  -nc 1 \
  -ne 1 \
  -nlp 1 \
  -xdt \
  -m \
  -ma \
  -ms $BEXHOMA_MS \
  -lc 16 \
  -lr 64Gi \
  -rc 16 \
  -rr 64Gi \
  -rsr \
  -rst $BEXHOMA_STORAGE_CLASS \
  -rnn $BEXHOMA_NODE_SUT -rnl $BEXHOMA_NODE_LOAD -rnb $BEXHOMA_NODE_BENCHMARK \
  -ks no \
  run &>$LOG_DIR/docs_tpcds_trino.log
```

The data differs from that of the other DBMS in one respect, see [Loading](#loading).


## Cluster

With `-nw`, Trino runs one coordinator (the SUT pod) and as many workers.
The coordinator then only plans the queries, the workers execute them.
A query waits until all workers have registered, so no query runs on fewer workers.

```bash
bexhoma tpch \
  -dbms Trino \
  -sf 10 \
  -nc 2 \
  -ne 1 \
  -nlp 1 \
  -nw 3 \
  -xdt \
  -m \
  -ma \
  -ms $BEXHOMA_MS \
  -lc 16 \
  -lr 64Gi \
  -rc 16 \
  -rr 64Gi \
  -rsr \
  -rst $BEXHOMA_STORAGE_CLASS \
  -rnn $BEXHOMA_NODE_SUT -rnl $BEXHOMA_NODE_LOAD -rnb $BEXHOMA_NODE_BENCHMARK \
  -rnw $BEXHOMA_NODES_WORKER \
  -ks no \
  run &>$LOG_DIR/docs_tpch_trino_cluster.log
```

This
* starts a coordinator and 3 workers (`-nw`), each worker on a node of its own as far as the nodes allow (`-rnw`), all with 16 CPUs and 64 GiB RAM (`-rc`, `-lc`, `-rr`, `-lr`)
* lets the workers generate and load the TPC-H data
* runs the 22 TPC-H queries, then starts new pods on the same catalog and bucket and runs them again (`-nc 2`)

The workers have no volumes: all data is in the bucket.

### Cluster TPC-DS

```bash
bexhoma tpcds \
  -dbms Trino \
  -sf 10 \
  -nc 1 \
  -ne 1 \
  -nlp 1 \
  -nw 3 \
  -xdt \
  -m \
  -ma \
  -ms $BEXHOMA_MS \
  -lc 16 \
  -lr 64Gi \
  -rc 16 \
  -rr 64Gi \
  -rsr \
  -rst $BEXHOMA_STORAGE_CLASS \
  -rnn $BEXHOMA_NODE_SUT -rnl $BEXHOMA_NODE_LOAD -rnb $BEXHOMA_NODE_BENCHMARK \
  -rnw $BEXHOMA_NODES_WORKER \
  -ks no \
  run &>$LOG_DIR/docs_tpcds_trino_cluster.log
```


## Technical Details

### Configuration of Bexhoma

In `cluster.config` there is a section:

```python
'Trino': {
    'object_storage': {'volume': 'labels'},
    'loadData': "trino --server http://localhost:8080 --execute 'CREATE SCHEMA IF NOT EXISTS iceberg.{database}' && trino --server http://localhost:8080 --catalog iceberg --schema {database} --file {scriptname}",
    'template': {
        'version': '484',
        'alias': 'Query-Engine-A',
        'docker_alias': 'QE-A',
        'dialect': 'PostgreSQL',
        'JDBC': {
            'auth': ['trino', ''],
            'driver': 'io.trino.jdbc.TrinoDriver',
            'jar': 'trino-jdbc-484.jar',
            'url': 'jdbc:trino://{serverip}:9091/iceberg/{dbname}',
            'explain': ['EXPLAIN {query}'],
        },
    },
    'logfile': '',
    'datadir': '/data/trino/',
    'priceperhourdollar': 0.0,
    'monitor': {...},
},
```

* The schema is the name of the volume (`tpch`, `tpcds`); `loadData` creates it and runs each script in it.
* `dialect` is `PostgreSQL`: Trino runs the standard SQL of the PostgreSQL variants. The variants with the key `Trino` are picked on top, because the connection names start with `trino`.
* The versions of the image and of the JDBC driver belong together.

### Deployment

[deploymenttemplate-Trino.yml](https://github.com/Beuth-Erdelt/Benchmark-Experiment-Host-Manager/blob/master/k8s/deploymenttemplate-Trino.yml) has:

* The coordinator, container `dbms`. A script writes the configuration files at every start. Without workers, the coordinator also executes the queries.
* The catalog, container `catalog` in the same pod: a PostgreSQL for Trino's Iceberg JDBC catalog. It is reachable inside the pod only. It says which files in the bucket are a table, and holds no data of the benchmark.
* The workers, a StatefulSet without volumes. Without `-nw` it is left out.

The Java heap is 80% of the memory limit (`-lr`), as set in the image.

### Object Storage

* Bucket, endpoint and keys come from bexhoma, see [Object storage of a DBMS](DBMS.md#object-storage-of-a-dbms). The tables are below `<prefix>/trino`.
* Trino reads the keys from its environment. They are in no configuration file and not in the catalog. Do not set `s3.aws-access-key` as an option: Trino prints it to its log.
* A certificate of `ca_secret` is added to the trust store of Java. A store with `'tls_verify': False` is refused, since Trino cannot skip the check of the certificate.

### Server Options

Trino reads its settings from property files.
At start, the template writes every environment variable `TRINO_CONFIG_<key>` to `config.properties`, and every `TRINO_ICEBERG_<key>` to the properties of the Iceberg catalog.
A given option replaces the one that is there, so `--set` reaches all of them:

```bash
bexhoma tpch -dbms Trino -sf 1 \
  --set deployment[bexhoma-deployment-trino].container[dbms].env.TRINO_CONFIG_query.max-memory=100GB \
  run
```

On a cluster, the workers have an environment of their own: `statefulset[bexhoma-worker].container[dbms].env.<name>`.
Trino refuses to start with an option it does not know.

Two limits of Trino are worth knowing for large scaling factors.
A query that exceeds one of them fails:

| Option | Default | Limits |
|---|---|---|
| `query.max-memory` | 20GB | memory of a query on all nodes together |
| `query.max-memory-per-node` | 30% of the Java heap | memory of a query on one node |

### Loading

Trino has generators for TPC-H and TPC-DS built in (catalogs `tpch` and `tpcds`).
The loader ([loader_trino](https://github.com/Beuth-Erdelt/Benchmark-Experiment-Host-Manager/tree/master/images/trino/loader)) sends one `INSERT INTO ... SELECT` per table, and Trino generates the rows and writes the files.
There are no files of the benchmark and no data generator pods.

* **Loading times are not comparable with those of other DBMS**, which load generated files: here they include the generation of the data, and exclude the way from the loader to the DBMS.
* There is always one loader pod (`-nlp 1`). A second one would insert everything again.
* The loader compares the number of rows Trino reports as written with the number of rows in the table. A failed table is not retried, and the loader pod fails.

The generated data was compared with that of `dbgen` and `dsdgen` at SF 1, column by column:

| Benchmark | Result |
|---|---|
| TPC-H | all 8 tables are the same |
| TPC-DS | the same, except for the return reasons: Trino follows version 4.0.0 of TPC-DS, with 75 reasons at every scaling factor, and `dsdgen` 3.2.0 has 35 at SF 1. This concerns the table `reason`, the reason of each return, and the results of Q85 and Q93. The table `dbgen_version` describes the generator and differs, too |

### Schema and Scripts

* [TPC-H Trino](https://github.com/Beuth-Erdelt/Benchmark-Experiment-Host-Manager/tree/master/experiments/tpch/Trino)
* [TPC-DS Trino](https://github.com/Beuth-Erdelt/Benchmark-Experiment-Host-Manager/tree/master/experiments/tpcds/Trino)

* The tables are Iceberg tables of format version 2.
* CHAR is VARCHAR without trailing blanks, since Iceberg has no CHAR. TPC-DS `TIME` is VARCHAR.
* `-xii` and `-xic` run placeholder scripts that only print a note: Trino has no indexes and no keys.
* `-xis` runs `ANALYZE` per table. Trino also collects statistics while it writes a table.
* The check script reports row counts, number and size of the files per table, and the nodes.

DDL parameters (`-xddl`, see [DDL parameters](DBMS.md#ddl-parameters--xddl)):

| Key | Benchmarks | Values | Default | Effect |
|---|---|---|---|---|
| `format` | TPC-H, TPC-DS | `parquet`, `orc` | `parquet` | file format of all tables (Trino default Parquet) |
| `partition_orders` | TPC-H | `none`, `year`, `month` | `none` | partitions of orders by order date: queries with a date range skip whole files; more partitions mean more and smaller files, and more memory while loading |
| `partition_lineitem` | TPC-H | `none`, `year`, `month` | `none` | partitions of lineitem by ship date: queries with a ship date range (Q1, Q6, Q14, Q15, Q20) skip whole files; more partitions mean more and smaller files, and more memory while loading (month with sort_lineitem=date: over 3 GB at SF 1) |
| `sort_orders` | TPC-H | `none`, `date` | `none` | order of the rows in each file of orders: by order date, so date ranges skip row groups; costs load time |
| `sort_lineitem` | TPC-H | `none`, `date` | `none` | order of the rows in each file of lineitem: by ship date, so date ranges skip row groups; costs load time |

### Query Variants

The variants with the key `Trino` come on top of those for PostgreSQL:

| Benchmark | Queries | Reason | Rewrite |
|---|---|---|---|
| TPC-DS | Q3 | `GROUP BY` takes no alias of a column | the columns |
| TPC-DS | Q16, Q32, Q58, Q83, Q92, Q94, Q95 | a string is not converted to a date | `cast('...' as date)` |
| TPC-DS | Q36, Q70, Q86 | `grouping()` is not allowed in `ORDER BY` | the sort keys are columns of a derived table |
| TPC-DS | Q44 | the average of a `DECIMAL` has only the decimals of its column, which is too coarse to rank by | the average as `double` |

The results were compared with PostgreSQL 18 at SF 1, value by value.
For TPC-DS, both had the same return reasons, see [Loading](#loading).

* TPC-H: 22 of 22 agree. TPC-DS: 99 of 99 agree, 4 of them (Q1, Q34, Q54, Q73) with an empty result in both.
* Averages of a `DECIMAL` column are rounded to the decimals of the column. This shows in TPC-H Q1 and in TPC-DS Q7, Q9, Q18, Q26, Q27 and Q28.
* Where a query leaves the order of equal rows open, or sorts NULL or strings, rows may come in another order.

### Load Durability

`-xld` has no effect on Trino: there are no durability scripts for it.

### Reset Scripts

With `-ar`, the reset runs before each benchmarking round:

1. Statistics: n/a (collected while a table is written, again with `-xis`)
2. Persist: n/a (a commit ends after the files are in the object store)
3. Counters: n/a (the metrics of Trino cannot be reset)

See [Reset scripts](DBMS.md#reset-scripts--ar) for the reset contract.
