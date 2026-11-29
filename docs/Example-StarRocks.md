# Example: Benchmark StarRocks

This example shows how to benchmark StarRocks with TPC-H, TPC-DS and SSB on a single node managed by bexhoma.

<img src="https://raw.githubusercontent.com/Beuth-Erdelt/Benchmark-Experiment-Host-Manager/master/docs/workflow-sketch-simple.png"/>

[StarRocks](https://docs.starrocks.io/) is a vectorized MPP column store for analytical workloads, a Linux Foundation project under the Apache License 2.0, which allows publishing benchmark results.
Bexhoma runs it shared-nothing as a single node: the all-in-one image `starrocks/allin1-ubuntu` (4.1.8) runs one frontend (FE: SQL, catalog, planning) and one backend (BE: storage, execution).
Queries run over JDBC (MySQL protocol of the frontend), loaders send Stream Load (HTTP) per file.

**The results are not official benchmark results.
Exact performance depends on a number of parameters.
You may get different results.
These examples are solely to illustrate how to use bexhoma and show the result evaluation.**

References:
1. [StarRocks](https://docs.starrocks.io/)
1. [StarRocks in Docker](https://hub.docker.com/r/starrocks/allin1-ubuntu)
1. [Stream Load](https://docs.starrocks.io/docs/loading/StreamLoad/)
1. [Table design: key models, sort keys, partitions, buckets](https://docs.starrocks.io/docs/table_design/table_types/)
1. [TPC-H](https://www.tpc.org/tpch/)
1. [TPC-DS](https://www.tpc.org/tpcds/)
1. [Star Schema Benchmark](https://www.cs.umb.edu/~poneil/StarSchemaB.PDF)
1. [Orchestrating DBMS Benchmarking in the Cloud with Kubernetes](https://doi.org/10.1007/978-3-030-94437-7_6)
1. [A Cloud-Native Adoption of Classical DBMS Performance Benchmarks and Tools](https://doi.org/10.1007/978-3-031-68031-1_9)
1. Test script of this page: [test-docs-starrocks.sh](https://github.com/Beuth-Erdelt/Benchmark-Experiment-Host-Manager/blob/master/scripts/test-docs-starrocks.sh), [test-docs-starrocks.ps1](https://github.com/Beuth-Erdelt/Benchmark-Experiment-Host-Manager/blob/master/scripts/test-docs-starrocks.ps1)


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
  -dbms StarRocks \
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
  run &>$LOG_DIR/docs_tpch_starrocks.log
```

This
* starts a clean instance of StarRocks (`-dbms`)
  * with 16 CPUs and 64 GiB RAM (`-rc`, `-lc`, `-rr`, `-lr`)
  * data directory inside the container
* creates the TPC-H schema (Duplicate Key tables, sorted and hashed by their primary key)
* starts 8 loader pods (`-nlp`)
  * with a data generator (init container) each, which generates a share of TPC-H data of SF=1 (`-sf`)
  * and a loading container each, which sends the flat files with Stream Load
* runs the check script (row counts, sizes, tablets)
* runs 1 stream of the 22 TPC-H queries (`-ne`) and measures the data transfer volume per query (`-xdt`)
* removes the SUT at the end (`-ks no`)
* shows a summary

### Status

You can watch the status while benchmark is running via `bexhoma status`.

### Cleanup

The script is supposed to clean up and remove everything from the cluster that is related to the experiment after finishing.
If something goes wrong, you can also clean up manually with `bexperiment stop` (removes everything) or `bexperiment stop -e <code>` (removes everything that is related to the experiment `<code>`).

### Evaluate Results

At the end of a benchmark you will see a summary; `bexhoma summary -e <code>` shows it again.


## Monitoring

```bash
bexhoma tpch \
  -dbms StarRocks \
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
  run &>$LOG_DIR/docs_tpch_starrocks_monitoring.log
```

This runs each query 10 times (`-xqr`), so the benchmarking phase lasts long enough for the scrape interval, and collects hardware metrics (`-m`) and application metrics (`-ma`).

### Application Metrics

StarRocks has its own Prometheus endpoints, no exporter is needed: `/metrics` of the frontend (HTTP port 8030) and of the backend (HTTP port 8040).
Bexhoma scrapes both ports of the SUT pod (two scrape jobs, `discovery_config` in `cluster.config`) and sums over the scraped pods:

| Metric | Query | Title |
|---|---|---|
| `starrocks_query_rate` | `sum(rate(starrocks_fe_query_total[5m]))` | Queries [queries/s] |
| `starrocks_failed_queries` | `sum(starrocks_fe_query_err)` | Failed Queries [count] |
| `starrocks_query_latency_p99` | `max(starrocks_fe_query_latency_ms{quantile="0.99"})` | Query Latency, 99th Percentile [ms] |
| `starrocks_scan_rows_rate` | `sum(rate(starrocks_be_query_scan_rows[5m]))` | Rows Read [rows/s] |
| `starrocks_scan_bytes_rate` | `sum(rate(starrocks_be_query_scan_bytes[5m]))/1024/1024` | Data Read [MiB/s] |
| `starrocks_load_rows_rate` | `sum(rate(starrocks_be_load_rows[5m]))` | Rows Loaded [rows/s] |
| `starrocks_be_memory` | `sum(starrocks_be_process_mem_bytes)/1024/1024` | Memory of the Backends [MiB] |
| `starrocks_compaction_score` | `max(starrocks_fe_max_tablet_compaction_score)` | Highest Compaction Score of a Tablet |


## Persistent Storage

```bash
bexhoma tpch \
  -dbms StarRocks \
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
  run &>$LOG_DIR/docs_tpch_starrocks_storage.log
```

The volume holds the tablets of the backend (`be/storage`) and the catalog of the frontend (`fe/meta`), which must survive together.
The second repetition (`-nc 2`) starts a new SUT pod on the loaded volume.
The all-in-one image registers its frontend and backend as `127.0.0.1`, so the catalog does not depend on the name of the pod.


## Variants

### Key Model

```bash
bexhoma tpch \
  -dbms StarRocks \
  -sf 1 \
  -xddl table_type=duplicate,primary \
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
  run &>$LOG_DIR/docs_tpch_starrocks_ddl.log
```

This compares Duplicate Key tables with Primary Key tables (`-xddl table_type=duplicate,primary`, two configurations), each with 3 query streams and a refresh stream (`-xrs 3`).
On a Duplicate Key table a `DELETE` of RF2 writes a delete predicate, which every later read evaluates until base compaction (by default up to 24 h later); a Primary Key table deletes by key.


## Technical Details

### Configuration of Bexhoma

In `cluster.config` there is a section:

```python
'StarRocks': {
    'loadData': "mysql -h127.0.0.1 -P9030 -uroot -e 'CREATE DATABASE IF NOT EXISTS {database}' && mysql -h127.0.0.1 -P9030 -uroot {database} < {scriptname}",
    'template': {
        'version': '4.1.8',
        'alias': 'Columnwise-D',
        'docker_alias': 'CW-D',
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
    'logfile': '',
    'datadir': '/data/deploy/starrocks/be/storage/',
    'priceperhourdollar': 0.0,
    'monitor': {...},
},
```

* The database is the name of the volume (`tpch`, `tpcds`, `ssb`); `loadData` creates it and runs each script in it.
* `dialect` is `PostgreSQL`: StarRocks runs the standard SQL of the PostgreSQL variants (e.g. `GROUP BY ROLLUP(...)` instead of MySQL's `WITH ROLLUP` in the TPC-DS main texts). The variants with the key `StarRocks` are picked on top, because the connection names start with `starrocks`.
* `init_SQL` runs on every connection: `PIPES_AS_CONCAT` makes `||` concatenate strings, as in the PostgreSQL variants (StarRocks' default is MySQL's logical OR).
* `logfile` is empty: the image is installed in `/data/deploy`, so the SUT has no `bexhoma-data` at `/data` and bexhoma copies no log there ([#1001](https://github.com/Beuth-Erdelt/Benchmark-Experiment-Host-Manager/issues/1001) moves the mount to `/bexhoma-data`). The log of the frontend is `/data/deploy/starrocks/fe/log/fe.log`, that of the backend `/data/deploy/starrocks/be/log/be.INFO`.

### Deployment

* [deploymenttemplate-StarRocks.yml](https://github.com/Beuth-Erdelt/Benchmark-Experiment-Host-Manager/blob/master/k8s/deploymenttemplate-StarRocks.yml), image `starrocks/allin1-ubuntu:4.1.8`, no privileges and no operator.
* The image's entrypoint starts FE and BE under supervisord and registers the backend; the image sets `default_replication_num = 1`, as one backend needs.
* Service ports: `port-dbms` 9091 → 9030 (MySQL protocol, JDBC), `port-sut-be-http` 8040 (Stream Load of the loaders), `port-sut-fe-http` 8030 (schema API of the frontend, used by the TPC-DS loader).
* The loaders send Stream Load straight to the backend: a frontend would answer with a redirect to the backend's registered address, which in this image is `127.0.0.1`.
* Readiness: the image's `health_check.sh` (backend registered, `/api/health` of FE and BE).
* One volume (`-rst`) for both data directories, mounted with `subPath`: `be/storage` (tablets) and `fe/meta` (catalog).
* Node settings: StarRocks has no hard start checks. `start_be.sh` raises the soft `nofile` limit to 65535 if it is below 60000; the template raises it to the hard limit first. The recommended `vm.max_map_count` only matters with `use_mmap_allocate_chunk=true`, which is off by default.

### Server Options

StarRocks reads its settings only from `fe.conf` and `be.conf`, not from command-line flags.
At start, the template appends every environment variable `SR_FE_<key>` to `fe.conf` and every `SR_BE_<key>` to `be.conf` as `<key> = <value>`; a later line wins over the image's one.
So `--set` reaches them through the env of the container, for example:

```bash
bexhoma tpch -dbms StarRocks -sf 1 \
  --set deployment[bexhoma-deployment-starrocks].container[dbms].env.SR_BE_pipeline_exec_thread_pool_thread_num=8 \
  run
```

| Variable | Template | Why |
|---|---|---|
| `SR_BE_mem_limit` | `80%` | memory the backend may use; StarRocks' default (90%) is of the container's memory limit (cgroup v1 and v2), and the frontend (Java heap up to 8 GiB) runs in the same container |

`pipeline_exec_thread_pool_thread_num` (default 0) follows the CPU quota and cpuset of the container, so `-lc` sizes the execution threads; a pod with a CPU request but no CPU limit sees all cores of the node.
Session variables (e.g. `pipeline_dop`, `enable_spill`, `query_mem_limit`) are not server options.

### Loading

The loaders send one Stream Load per file (HTTP `PUT`, `curl --location-trusted`), each a single transaction: all rows of the file or none.
`max_filter_ratio` stays 0, so one bad row fails the file.
The answer gives the status and the loaded rows, which the loader reports per file (`BEXHOMA_INGEST`); a failed file is not retried and the loader pod fails.

* TPC-H ([loader_tpch_starrocks](https://github.com/Beuth-Erdelt/Benchmark-Experiment-Host-Manager/tree/master/images/tpch/loader_starrocks)): `lineitem` lists `l_linenumber` second, because key columns come first in StarRocks; the loader names the columns of `lineitem.tbl` in file order.
* TPC-DS ([loader_tpcds_starrocks](https://github.com/Beuth-Erdelt/Benchmark-Experiment-Host-Manager/tree/master/images/tpcds/loader_starrocks)): an empty field is NULL in TPC-DS. Stream Load makes it NULL for numbers and dates, but `''` for strings, so the loader reads the columns of the table from the frontend's schema API and stores `nullif(<column>, '')` for every string column.
* SSB ([loader_ssb_starrocks](https://github.com/Beuth-Erdelt/Benchmark-Experiment-Host-Manager/tree/master/images/ssb/loader_starrocks)): normal and flat (`-xsv flat`).

### Schema and Scripts

* [TPC-H StarRocks](https://github.com/Beuth-Erdelt/Benchmark-Experiment-Host-Manager/tree/master/experiments/tpch/StarRocks)
* [TPC-DS StarRocks](https://github.com/Beuth-Erdelt/Benchmark-Experiment-Host-Manager/tree/master/experiments/tpcds/StarRocks)
* [SSB StarRocks](https://github.com/Beuth-Erdelt/Benchmark-Experiment-Host-Manager/tree/master/experiments/ssb/StarRocks)

Every table needs a key model, a sort key and a distribution at creation:

* TPC-H: the key columns are the primary key of the benchmark, Duplicate Key (default) or Primary Key (`table_type`); tablets are hashed by the first key column, orders and lineitem by order key, so their join is local.
* TPC-DS: Duplicate Key tables, sorted by the primary key of the benchmark (`ORDER BY`) and hashed by its first column (sales and returns of a channel by item); `dbgen_version` has no key and one bucket.
* SSB: Duplicate Key tables; dimensions sorted and hashed by their key, `lineorder` hashed by order key and sorted by order date (`sort_lineorder`).
* CHAR is VARCHAR (StarRocks keeps no blank padding), TPC-DS `TIME` is `VARCHAR(8)`.
* `-xii` and `-xic` run placeholder scripts that only print a note, so the steps show in the loading logs: the sort key is StarRocks' prefix index, and every column gets zone maps; `unique_constraints` and `foreign_key_constraints` are unchecked hints for table pruning and materialized view rewrites, which the benchmark queries do not use.
* `-xis` runs `ANALYZE FULL TABLE ... WITH SYNC MODE` per table. Without it StarRocks collects statistics automatically in the background after a load (sampled for large tables), so the first queries may run before they are there.
* The check script reports row counts, `SHOW DATA` (size and tablets per table) and `SHOW BACKENDS`.

DDL parameters (`-xddl`, see [DDL parameters](DBMS.md#ddl-parameters--xddl)):

| Key | Benchmarks | Values | Default | Effect |
|---|---|---|---|---|
| `table_type` | TPC-H | `duplicate`, `primary` | `duplicate` | key model of all tables: Duplicate Key (append-only, fastest load; a DELETE of the refresh stream -xrs writes a delete predicate that every later read evaluates until base compaction) or Primary Key (unique keys, deletes and upserts by key) |
| `sort_orders` | TPC-H | `key`, `date` | `key` | sort key of orders: by key, or by date first so date ranges (Q3-Q5, Q7-Q10, Q12) skip data pages |
| `sort_lineitem` | TPC-H | `key`, `date` | `key` | sort key of lineitem: by key, or by ship date first so date ranges (Q1, Q6, Q7, Q14, Q15, Q20) skip data pages |
| `partition_orders` | TPC-H | `none`, `year`, `month` | `none` | partitions of orders by order date (expression partitioning): queries with a date range skip whole partitions; buckets are per partition. A Primary Key table would need the date in its key, so only with `table_type=duplicate` |
| `partition_lineitem` | TPC-H | `none`, `year`, `month` | `none` | partitions of lineitem by ship date (expression partitioning): queries with a ship date range (Q1, Q6, Q14, Q15, Q20) skip whole partitions; buckets are per partition. Only with `table_type=duplicate` |
| `sort_lineorder` | SSB | `date`, `key` | `date` | sort key of the fact table lineorder (lineorder_flat with -xsv flat): by order date first, so the date filters of all flights skip data pages, or by key |
| `buckets` | TPC-H, TPC-DS, SSB | `auto`, `1`, `4`, `8`, `16`, `32`, `64`, `128` | `auto` | buckets (tablets) per table or partition of all tables but the smallest dimensions (1 bucket): auto lets StarRocks choose from the data size and the number of backends; more buckets mean more parallel scans and more tablets to manage |
| `compression` | TPC-H, TPC-DS, SSB | `lz4`, `zstd`, `zlib`, `snappy` | `lz4` | compression of all tables (StarRocks default LZ4): bytes read vs. CPU per scan |
| `replication_num` | TPC-H, TPC-DS, SSB | `default`, `1`, `2`, `3` | `default` | copies of each tablet: default is default_replication_num of the frontend (1 on a single node); must not exceed the number of backends |

### Query Variants

`dialect` is `PostgreSQL`; the variants with the key `StarRocks` come on top, where StarRocks refuses the PostgreSQL variant.
Every variant returns the same result as the original query.

| Benchmark | Queries | Reason | Rewrite |
|---|---|---|---|
| TPC-H | Q8, Q10 | the PostgreSQL variant casts to `DOUBLE PRECISION`, a syntax error in StarRocks | the main text |
| TPC-H | Q22 | no `SUBSTRING(... FROM ... FOR ...)` | `substring(c_phone, 1, 2)` |
| TPC-DS | Q36, Q70, Q86 | `grouping()` is not allowed in `ORDER BY` | the sort keys are columns of a derived table |

The results were compared with PostgreSQL 18 on the same data (SF 1, rounded to 2 decimals): TPC-H 22 of 22, SSB 13 of 13 (normal and flat) and TPC-DS 99 of 99 are identical.
For TPC-DS, two of them need care in the comparison, not in StarRocks: Q14 sorts by columns of `ROLLUP` before `LIMIT 100`, and StarRocks (like MySQL) sorts NULL first in ascending order, PostgreSQL last; Q65 sorts strings before `LIMIT 100`, and PostgreSQL's default collation (`en_US.utf8` in the image) orders them differently from StarRocks' byte order.
The TPC-H results are also identical for the DDL variants `table_type=primary` with `sort_*=date`, and `partition_orders=month`, `partition_lineitem=year` with `compression=zstd`.

### Load Durability

`-xld` has no effect on StarRocks: there are no durability scripts for it.

### Reset Scripts

With `-ar`, the reset runs before each benchmarking round:

1. Statistics: n/a (collected automatically after loads, in full with `-xis`)
2. Persist: `reset-flush.sh`: `sync` (segment files of committed loads may still be dirty in the page cache)
3. Counters: n/a (the Prometheus counters of frontend and backend cannot be reset)

See [Reset scripts](DBMS.md#reset-scripts--ar) for the reset contract.


## TPC-DS

```bash
bexhoma tpcds \
  -dbms StarRocks \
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
  run &>$LOG_DIR/docs_tpcds_starrocks.log
```


## SSB

Star schema:

```bash
bexhoma ssb \
  -dbms StarRocks \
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
  run &>$LOG_DIR/docs_ssb_starrocks.log
```

Flat schema: the same with `-xsv flat` (log `docs_ssb_starrocks_flat.log`).


## Refresh Stream

```bash
bexhoma tpch \
  -dbms StarRocks \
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
  run &>$LOG_DIR/docs_tpch_starrocks_refresh.log
```

The refresh stream ([loader_tpch_refresh_starrocks](https://github.com/Beuth-Erdelt/Benchmark-Experiment-Host-Manager/tree/master/images/tpch_refresh/loader_starrocks)) applies RF1 with Stream Load and RF2 with `DELETE ... WHERE <key> IN (...)` in chunks of 10000 order keys (StarRocks' `max_allowed_in_element_num_of_delete`), over the MySQL protocol.
