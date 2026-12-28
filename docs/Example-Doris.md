# Example: Benchmark Doris

This example shows how to benchmark Apache Doris with TPC-H, TPC-DS and SSB on a single node managed by bexhoma.

<img src="https://raw.githubusercontent.com/Beuth-Erdelt/Benchmark-Experiment-Host-Manager/master/docs/workflow-sketch-simple.png"/>

[Apache Doris](https://doris.apache.org/) is a vectorized MPP column store for analytical workloads, a project of the Apache Software Foundation under the Apache License 2.0, which allows publishing benchmark results.
Bexhoma runs it shared-nothing as a single node: the all-in-one image `apache/doris:all-in-one-4.1.5` runs one frontend (FE: SQL, catalog, planning) and one backend (BE: storage, execution).
Queries run over JDBC (MySQL protocol of the frontend), loaders send Stream Load (HTTP) per file.
[StarRocks](Example-StarRocks.md) started as a fork of Doris, so the two setups are built alike.

**The results are not official benchmark results.
Exact performance depends on a number of parameters.
You may get different results.
These examples are solely to illustrate how to use bexhoma and show the result evaluation.**

References:
1. [Apache Doris](https://doris.apache.org/)
1. [Apache Doris in Docker](https://hub.docker.com/r/apache/doris)
1. [TPC-H](https://www.tpc.org/tpch/)
1. [TPC-DS](https://www.tpc.org/tpcds/)
1. [Star Schema Benchmark](https://www.cs.umb.edu/~poneil/StarSchemaB.PDF)


## Perform TPC-H Benchmark

You will have to change the node selectors there (to names of nodes, that exist in your cluster - or to leave out the corresponding parameters):
```bash
BEXHOMA_NODE_SUT="cl-worker36"
BEXHOMA_NODE_LOAD="cl-worker38"
BEXHOMA_NODE_BENCHMARK="cl-worker38"
LOG_DIR="./logs_tests"
BEXHOMA_MS=10
BEXHOMA_STORAGE_CLASS="nvme"

mkdir -p $LOG_DIR
```

The experiment is run with the [tpch file](https://github.com/Beuth-Erdelt/Benchmark-Experiment-Host-Manager/blob/master/tpch.py).

Example:
```bash
bexhoma tpch \
  -dbms Doris \
  -sf 1 \
  -nc 1 \
  -ne 1 \
  -nlp 8 \
  -xdt \
  -ms $BEXHOMA_MS \
  -lc 16 \
  -lr 64Gi \
  -rc 16 \
  -rr 64Gi \
  -rnn $BEXHOMA_NODE_SUT -rnl $BEXHOMA_NODE_LOAD -rnb $BEXHOMA_NODE_BENCHMARK \
  -ks no \
  run &>$LOG_DIR/docs_tpch_doris.log
```

All examples of this page are in the script [test-docs-doris.sh](https://github.com/Beuth-Erdelt/Benchmark-Experiment-Host-Manager/blob/master/scripts/test-docs-doris.sh).


## Perform TPC-H Benchmark with Monitoring

`-m` collects hardware metrics of the SUT, `-ma` the application metrics of frontend and backend (see [Application Metrics](#application-metrics)).

```bash
bexhoma tpch \
  -dbms Doris \
  -sf 10 \
  -xqr 10 \
  -nc 1 \
  -ne 1 \
  -nlp 8 \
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
  run &>$LOG_DIR/docs_tpch_doris_monitoring.log
```


## Use Persistent Storage

The second repetition (`-nc 2`) finds the data on the volume.

```bash
bexhoma tpch \
  -dbms Doris \
  -sf 10 \
  -nc 2 \
  -ne 1 \
  -nlp 8 \
  -xdt \
  -m \
  -ma \
  -ms $BEXHOMA_MS \
  -lc 16 \
  -lr 64Gi \
  -rc 16 \
  -rr 64Gi \
  -rsr \
  -rss 50Gi \
  -rst $BEXHOMA_STORAGE_CLASS \
  -rnn $BEXHOMA_NODE_SUT -rnl $BEXHOMA_NODE_LOAD -rnb $BEXHOMA_NODE_BENCHMARK \
  -ks no \
  run &>$LOG_DIR/docs_tpch_doris_storage.log
```


## Variants of the Schema

The key model as a factor, with a refresh stream (see [DDL parameters](#schema-and-scripts)):

```bash
bexhoma tpch \
  -dbms Doris \
  -sf 1 \
  -xddl table_type=duplicate,unique \
  -ne 3 \
  -xrs 3 \
  -nlp 8 \
  -ms $BEXHOMA_MS \
  -lc 16 \
  -lr 64Gi \
  -rc 16 \
  -rr 64Gi \
  -rss 50Gi \
  -rnn $BEXHOMA_NODE_SUT -rnl $BEXHOMA_NODE_LOAD -rnb $BEXHOMA_NODE_BENCHMARK \
  -ks no \
  run &>$LOG_DIR/docs_tpch_doris_ddl.log
```


## TPC-DS

```bash
bexhoma tpcds \
  -dbms Doris \
  -sf 3 \
  -nc 1 \
  -ne 1 \
  -nlp 8 \
  -xdt \
  -m \
  -ma \
  -ms $BEXHOMA_MS \
  -lc 16 \
  -lr 64Gi \
  -rc 16 \
  -rr 64Gi \
  -rsr \
  -rss 50Gi \
  -rst $BEXHOMA_STORAGE_CLASS \
  -rnn $BEXHOMA_NODE_SUT -rnl $BEXHOMA_NODE_LOAD -rnb $BEXHOMA_NODE_BENCHMARK \
  -ks no \
  run &>$LOG_DIR/docs_tpcds_doris.log
```


## SSB

Star schema:

```bash
bexhoma ssb \
  -dbms Doris \
  -sf 10 \
  -nc 1 \
  -ne 1 \
  -nlp 8 \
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
  run &>$LOG_DIR/docs_ssb_doris.log
```

One denormalized table (`-xsv flat`):

```bash
bexhoma ssb \
  -dbms Doris \
  -sf 10 \
  -xsv flat \
  -nc 1 \
  -ne 1 \
  -nlp 8 \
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
  run &>$LOG_DIR/docs_ssb_doris_flat.log
```


## Refresh Stream

```bash
bexhoma tpch \
  -dbms Doris \
  -sf 1 \
  -ne 3 \
  -xrs 3 \
  -nlp 8 \
  -ms $BEXHOMA_MS \
  -lc 16 \
  -lr 64Gi \
  -rc 16 \
  -rr 64Gi \
  -rss 50Gi \
  -rnn $BEXHOMA_NODE_SUT -rnl $BEXHOMA_NODE_LOAD -rnb $BEXHOMA_NODE_BENCHMARK \
  -ks no \
  run &>$LOG_DIR/docs_tpch_doris_refresh.log
```


## Technical Details

### Configuration of Bexhoma

In `cluster.config` there is a section:

```python
'Doris': {
    'loadData': "mysql -h127.0.0.1 -P9030 -uroot -e 'CREATE DATABASE IF NOT EXISTS {database}' && mysql -h127.0.0.1 -P9030 -uroot {database} < {scriptname}",
    'template': {
        'version': '4.1.5',
        'alias': 'Columnwise-E',
        'docker_alias': 'CW-E',
        'dialect': 'PostgreSQL',
        'JDBC': {
            'auth': ['root', ''],
            'driver': 'com.mysql.cj.jdbc.Driver',
            'jar': ['mysql-connector-j-8.0.31.jar', 'slf4j-simple-1.7.21.jar'],
            'url': 'jdbc:mysql://{serverip}:9091/{dbname}?useSSL=false&allowPublicKeyRetrieval=true',
            'explain': ['EXPLAIN {query}'],
        },
        'init_SQL': "SET sql_mode = 'ONLY_FULL_GROUP_BY,PIPES_AS_CONCAT'",
    },
    'logfile': ['/opt/apache-doris/fe/log/fe.log', '/opt/apache-doris/be/log/be.INFO'],
    'datadir': '/opt/apache-doris/be/storage/',
    'priceperhourdollar': 0.0,
    'monitor': {...},
},
```

* The database is the name of the volume (`tpch`, `tpcds`, `ssb`); `loadData` creates it and runs each script in it.
* `dialect` is `PostgreSQL`: Doris runs the standard SQL of the PostgreSQL variants (e.g. `GROUP BY ROLLUP(...)` instead of MySQL's `WITH ROLLUP` in the TPC-DS main texts). The variants with the key `Doris` are picked on top, because the connection names start with `doris`.
* `init_SQL` runs on every connection: `PIPES_AS_CONCAT` makes `||` concatenate strings, as in the PostgreSQL variants.
* `logfile` lists the log files of the frontend (`fe.log`) and the backend (`be.INFO`); bexhoma stores both in the result folder.

### Deployment

* [deploymenttemplate-Doris.yml](https://github.com/Beuth-Erdelt/Benchmark-Experiment-Host-Manager/blob/master/k8s/deploymenttemplate-Doris.yml), image `apache/doris:all-in-one-4.1.5`, no privileges and no operator.
* The image's entrypoint starts FE and BE and registers the backend; the image forces one copy per tablet (`force_olap_table_replication_num = 1`), as one backend needs.
* Service ports: `port-dbms` 9091 → 9030 (MySQL protocol, JDBC), `port-sut-be-http` 8040 (Stream Load of the loaders), `port-sut-fe-http` 8030 (schema API of the frontend, used by the TPC-DS loader).
* The loaders send Stream Load straight to the backend: a frontend would answer with a redirect to the backend's registered address, which in this image is `127.0.0.1`.
* Readiness: the image's `health_check.sh` (backend registered, `/api/health` of FE and BE).
* One volume (`-rst`) for both data directories, mounted with `subPath`: `be/storage` (tablets) and `fe/doris-meta` (catalog). The backend is registered as `127.0.0.1`, so the data is found again in a pod with another IP.
* Node settings: Doris wants `vm.max_map_count` of at least 2000000 on the node, which a pod cannot change. The image skips this check (`SKIP_CHECK_ULIMIT`), so the backend also starts with a lower value; set it on the node for large scale factors. The template raises the soft `nofile` limit to the hard limit (Doris wants at least 60000).

### Server Options

Doris reads its settings only from `fe.conf` and `be.conf`, not from command-line flags.
At start, the template appends every environment variable `DORIS_FE_<key>` to `fe.conf` and every `DORIS_BE_<key>` to `be.conf` as `<key> = <value>`; a later line wins over the image's one.
So `--set` reaches them through the env of the container, for example:

```bash
bexhoma tpch -dbms Doris -sf 1 \
  --set deployment[bexhoma-deployment-doris].container[dbms].env.DORIS_BE_mem_limit=70% \
  run
```

| Variable | Template | Why |
|---|---|---|
| `DORIS_BE_mem_limit` | `80%` | memory the backend may use, of the container's memory limit; the frontend runs in the same container |
| `FE_HEAP` | `8192m` | Java heap of the frontend, Doris' own default (the image has 2 GiB) |
| `BE_HEAP` | `2048m` | Java heap of the backend, Doris' own default (the image has 1 GiB) |

The all-in-one image is tuned for small test machines.
The template removes its `mem_limit` (40%) and its limits of the compaction threads (`base_compaction_num_threads_per_disk`, `cumulative_compaction_num_threads_per_disk`) from `be.conf`, so that Doris' own defaults hold.
With small memory limits (`-lr`), lower `FE_HEAP` as well: heaps and `mem_limit` together must fit into the container.

### Loading

The loaders send one Stream Load per file (HTTP `PUT`, `curl --location-trusted`), each a single transaction: all rows of the file or none.
`max_filter_ratio` stays 0, so one bad row fails the file.
A file counts as loaded only with the status `Success` (or `Publish Timeout`, committed but not yet visible) and as many loaded rows as the file has lines. The loader reports each file (`BEXHOMA_INGEST`); a failed file is not retried and the loader pod fails.

* TPC-H ([loader_tpch_doris](https://github.com/Beuth-Erdelt/Benchmark-Experiment-Host-Manager/tree/master/images/tpch/loader_doris)): `lineitem` lists `l_linenumber` second, because key columns come first in Doris; the loader names the columns of `lineitem.tbl` in file order.
* TPC-DS ([loader_tpcds_doris](https://github.com/Beuth-Erdelt/Benchmark-Experiment-Host-Manager/tree/master/images/tpcds/loader_doris)): an empty field is NULL in TPC-DS. Stream Load makes it NULL for numbers and dates, but `''` for strings, so the loader reads the columns of the table from the frontend's schema API and stores `nullif(<column>, '')` for every string column.
* SSB ([loader_ssb_doris](https://github.com/Beuth-Erdelt/Benchmark-Experiment-Host-Manager/tree/master/images/ssb/loader_doris)): normal and flat (`-xsv flat`). The fact tables list `lo_orderdate` first, because it leads the sort key; the loader names the columns in file order.
* TPC-H refresh stream ([loader_tpch_refresh_doris](https://github.com/Beuth-Erdelt/Benchmark-Experiment-Host-Manager/tree/master/images/tpch_refresh/loader_doris), `-xrs`): RF1 is a Stream Load, RF2 deletes by key in lists of 1024 keys, the most Doris takes in one `DELETE`.

### Schema and Scripts

* [TPC-H Doris](https://github.com/Beuth-Erdelt/Benchmark-Experiment-Host-Manager/tree/master/experiments/tpch/Doris)
* [TPC-DS Doris](https://github.com/Beuth-Erdelt/Benchmark-Experiment-Host-Manager/tree/master/experiments/tpcds/Doris)
* [SSB Doris](https://github.com/Beuth-Erdelt/Benchmark-Experiment-Host-Manager/tree/master/experiments/ssb/Doris)

Every table needs a key model and a distribution at creation.
The key columns are the sort key and must be the first columns of the table; Doris has no separate sort key for these tables.

* TPC-H: the key columns are the primary key of the benchmark, Duplicate Key (default) or Unique Key (`table_type`); tablets are hashed by the first key column, orders and lineitem by order key.
* TPC-DS: Duplicate Key tables in the column order of the files, so dimensions are sorted by their key, sales and returns by date; sales and returns of a channel are hashed by item. `dbgen_version` has one bucket.
* SSB: Duplicate Key tables; dimensions sorted and hashed by their key, `lineorder` sorted by order date and hashed by order key.
* CHAR is VARCHAR (Doris keeps no blank padding).
* `-xii` and `-xic` run placeholder scripts that only print a note, so the steps show in the loading logs: the sort key is Doris' prefix index, and every column gets zone maps.
* `-xis` runs `ANALYZE TABLE ... WITH SYNC` per table. Without it Doris collects statistics automatically in the background after a load, so the first queries may run before they are there.
* The check script reports row counts, `SHOW DATA` (size and tablets per table) and `SHOW BACKENDS`. Doris updates the sizes in the background: right after a load they may still be 0.

DDL parameters (`-xddl`, see [DDL parameters](DBMS.md#ddl-parameters--xddl)):

| Key | Benchmarks | Values | Default | Effect |
|---|---|---|---|---|
| `table_type` | TPC-H | `duplicate`, `unique` | `duplicate` | key model of all tables: Duplicate Key (append-only, fastest load; a DELETE of the refresh stream -xrs writes a delete predicate that every later read evaluates until base compaction) or Unique Key (merge-on-write: unique keys, deletes and upserts by key) |
| `partition_orders` | TPC-H | `none`, `year`, `month` | `none` | partitions of orders by order date (auto partitions): queries with a date range skip whole partitions; buckets are per partition. A Unique Key table would need the date in its key, so only with table_type=duplicate |
| `partition_lineitem` | TPC-H | `none`, `year`, `month` | `none` | partitions of lineitem by ship date (auto partitions): queries with a ship date range (Q1, Q6, Q14, Q15, Q20) skip whole partitions; buckets are per partition. Only with table_type=duplicate |
| `buckets` | TPC-H, TPC-DS, SSB | `auto`, `1`, `4`, `8`, `12`, `16`, `32`, `64`, `128` | `auto` | buckets (tablets) per table or partition of all tables but the smallest (1 bucket): auto lets Doris choose from the data size and the number of backends; more buckets mean more parallel scans and more tablets to manage |
| `compression` | TPC-H, TPC-DS, SSB | `lz4`, `zstd`, `zlib`, `snappy` | `lz4` | compression of all tables (Doris default LZ4): bytes read vs. CPU per scan |
| `replication_num` | TPC-H, TPC-DS, SSB | `default`, `1`, `2`, `3` | `default` | copies of each tablet: default is default_replication_num of the frontend (1 on a single node, 3 on a cluster); must not exceed the number of backends |
| `colocate_orders` | TPC-H | `off`, `on` | `off` | orders and lineitem in one colocation group: the same bucket of both tables is on the same backend, so their join on the order key runs without a shuffle (Colocate Join); takes effect on a cluster. All tables of a group need the same number of buckets, so it needs an explicit bucket count (buckets, not auto) |
| `colocate_part` | TPC-H | `off`, `on` | `off` | part and partsupp in one colocation group (a group of its own: the part key is INT, the order key BIGINT): their join on the part key runs without a shuffle; takes effect on a cluster. Needs an explicit bucket count (buckets, not auto) |
| `bloom_lineitem` | TPC-H | `off`, `on` | `off` | bloom filter indexes on the foreign keys of lineitem: data pages without a filtered value (=, IN, also runtime filters of joins) are skipped; costs load time and space |
| `bloom_orders` | TPC-H | `off`, `on` | `off` | bloom filter index on the foreign key of orders (o_custkey) |
| `bloom_partsupp` | TPC-H | `off`, `on` | `off` | bloom filter index on the supplier key of partsupp (the part key is its sort key prefix already) |
| `colocate` | TPC-DS | `off`, `on` | `off` | the sales and returns tables of all three channels in one colocation group (all are hashed by their item key): joins of sales and returns on the item key run without a shuffle (Colocate Join); takes effect on a cluster. All tables of a group need the same number of buckets, so it needs an explicit bucket count (buckets, not auto) |
| `bloom_lineorder` | SSB | `off`, `on` | `off` | bloom filter indexes on the dimension keys of lineorder (star schema only; the flat schema filters on attributes): data pages without a value of a join's runtime filter are skipped; costs load time and space |

### Query Variants

`dialect` is `PostgreSQL`; the variants with the key `Doris` come on top, where Doris refuses the PostgreSQL variant.

| Benchmark | Queries | Reason | Rewrite |
|---|---|---|---|
| TPC-H | Q8, Q10 | the PostgreSQL variant casts to `DOUBLE PRECISION`, a syntax error in Doris | the main text |
| TPC-DS | Q36, Q70, Q86 | `grouping()` is not allowed in `ORDER BY` | the sort keys are columns of a derived table |

The results were compared with PostgreSQL 18 on the same data (SF 1, rounded to 2 decimals): TPC-H 22 of 22, SSB 13 of 13 (normal and flat) and TPC-DS 98 of 99 are identical.

* TPC-DS Q17 differs: `stddev_samp` of a single value is 0 in Doris and NULL in PostgreSQL (and in the SQL standard). The query is not rewritten.
* TPC-DS Q14 and Q72 are identical if PostgreSQL sorts as Doris does (NULL first, strings by bytes), because they sort before `LIMIT 100`.
* 15 of the TPC-DS queries return no rows at SF 1 on both systems.

### Application Metrics

With `-ma`, Prometheus scrapes `/metrics` of the frontend (port 8030: queries, failed queries, latency) and of the backend (port 8040: rows and bytes read, rows loaded, memory).
The frontend exports its query metrics in total and again per user; bexhoma uses the total.

### Load Durability

`-xld` has no effect on Doris: there are no durability scripts for it.

### Reset Scripts

With `-ar`, the reset runs before each benchmarking round:

1. Statistics: n/a (collected automatically after loads, in full with `-xis`)
2. Persist: `reset-flush.sh`: `sync` (segment files of committed loads may still be dirty in the page cache)
3. Counters: n/a (the Prometheus counters of frontend and backend cannot be reset)

See [Reset scripts](DBMS.md#reset-scripts--ar) for the reset contract.
