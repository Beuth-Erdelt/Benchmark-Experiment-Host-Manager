# TPC-H refresh stream images

Two-container pipeline for the TPC-H refresh stream benchmarker: a generator
initContainer creates update files on the PVC, then the loader main container
reads them and applies RF1/RF2 to the target DBMS. This mirrors the
`images/tpch/` structure, but the loader runs as `benchmark_run=2` alongside
the query-stream benchmarker (`benchmark_run=1`) instead of as a standalone
loader pod.

## Directory layout

```
images/tpch_refresh/
├── generator/
│   ├── Dockerfile         — generator image (debian:stable-slim + redis-cli + dbgen)
│   ├── generator.sh       — generates update files via dbgen -U N
│   └── README.md          — environment variable reference + execution flow
├── loader_postgresql/
│   ├── Dockerfile         — PostgreSQL loader image (alpine + psql + redis-cli)
│   ├── loader.sh          — applies RF1 via \COPY, RF2 via temp table + bulk DELETE
│   └── README.md          — environment variable reference + execution flow
├── loader_mysql/
│   ├── Dockerfile         — MySQL loader image (debian:stable-slim + mysql-client + redis-cli)
│   ├── loader.sh          — applies RF1 via LOAD DATA LOCAL INFILE, RF2 via temp table + DELETE
│   └── README.md          — environment variable reference + execution flow
├── loader_mariadb/
│   ├── Dockerfile         — MariaDB loader image (debian:stable-slim + mariadb-client + redis-cli)
│   ├── loader.sh          — applies RF1 via LOAD DATA LOCAL INFILE, RF2 via key table (engine of lineitem) + DELETE
│   └── README.md          — environment variable reference + execution flow
├── loader_monetdb/
│   ├── Dockerfile         — MonetDB loader image (monetdb/monetdb:Dec2025-SP3 + redis)
│   ├── loader.sh          — applies RF1 via mclient COPY FROM STDIN, RF2 via piped session
│   └── README.md          — environment variable reference + execution flow
├── loader_clickhouse/
│   ├── Dockerfile         — ClickHouse loader image (clickhouse-server base, client only, + redis-cli)
│   ├── loader.sh          — applies RF1 via INSERT ... FORMAT CSV, RF2 via lightweight DELETE by order key
│   └── README.md          — environment variable reference + execution flow
├── loader_starrocks/
│   ├── Dockerfile         — StarRocks loader image (alpine + curl, jq, mariadb-client, redis)
│   ├── loader.sh          — applies RF1 via Stream Load, RF2 via DELETE by order key
│   └── README.md          — environment variable reference + execution flow
├── loader_doris/
│   ├── Dockerfile         — Doris loader image (alpine + curl, jq, mariadb-client, redis)
│   ├── loader.sh          — applies RF1 via Stream Load, RF2 via DELETE by order key
│   └── README.md          — environment variable reference + execution flow
├── loader_trino/
│   ├── Dockerfile         — Trino loader image (alpine + curl, jq, redis)
│   ├── loader.sh          — applies RF1 via INSERT ... VALUES, RF2 via DELETE by order key
│   └── README.md          — environment variable reference + execution flow
├── loader_sqlserver/
│   ├── Dockerfile         — SQL Server loader image (ubuntu:22.04 + redis-cli, no Microsoft software)
│   ├── install-tools.sh   — copy of images/tpch/loader_sqlserver/install-tools.sh
│   ├── loader.sh          — applies RF1 via bcp, RF2 via staging table + DELETE
│   └── README.md          — environment variable reference + execution flow
├── loader_oracle/
│   ├── Dockerfile         — Oracle loader image (oraclelinux:9-slim + Instant Client + redis-cli)
│   ├── loader.sh          — applies RF1 via SQL*Loader, RF2 via staging table + DELETE
│   ├── ctl/               — SQL*Loader control files (orders, lineitem, delete keys)
│   └── README.md          — environment variable reference + execution flow
├── loader_db2/
│   ├── Dockerfile         — Db2 loader image (python:3.12-slim + redis-cli, no IBM software)
│   ├── install-driver.sh  — copy of images/tpch/loader_db2/install-driver.sh
│   ├── loader.sh          — applies RF1 via load.py, RF2 via rf2.py
│   ├── load.py            — copy of images/tpch/loader_db2/load.py
│   ├── rf2.py             — both DELETEs in one transaction, delete file as remote external table
│   └── README.md          — environment variable reference + execution flow
└── README.md              — this file
```

Environment variables for each image are documented in that image's own README.
This file covers the shared pipeline design and decisions that apply across all
of them.

---

## Key design decisions

| Decision | Reason |
|---|---|
| Generator runs as initContainer of the benchmarker job | Data generation is coupled to the benchmark run; PVC caching (fast-exit) makes subsequent runs cheap |
| `destination_raw` has no child sub-path | `dbgen -U N` is not parallelisable across pods; one pod generates all N sets |
| Overwrite existing lower sets without guard | `dbgen` is deterministic: same SF + same set number → identical bytes; overwriting is harmless |
| Fast-exit check on `delete.$LAST_SET` | The last file is the most likely to be missing when LAST_SET grows; checking it is sufficient |
| Loader uses benchmarker Redis counters | The loader runs as `benchmark_run=2`, not as a loader pod; it must synchronise with the round counter to start in parallel with the query stream |
| MySQL/MariaDB use `BEXHOMA_VOLUME` as database name | Matches the existing MySQL/MariaDB loader convention in `images/tpch/loader_mysql/` and `images/tpch/loader_mariadb/` |
| MonetDB RF2 uses a single piped mclient session | `mclient` reads the N data records from stdin immediately after `COPY N RECORDS INTO ... FROM STDIN`, then continues reading SQL from the same stdin stream; the temporary table therefore persists across statements |

## Build note

`dbgen` and `dists.dss` must be copied from `images/tpch/generator/` into
`images/tpch_refresh/generator/` before building the generator image.

## Repeated runs / state

After applying sets OFFSET+1..OFFSET+STREAMS, the database has changed.
Running again with the same OFFSET will cause RF1 primary-key violations.
Advance `TPCH_REFRESH_STREAM_OFFSET` by `TPCH_REFRESH_STREAMS` between runs,
or reload the database before repeating.

## Per-DBMS loader differences

| DBMS | Tool | RF1 | RF2 |
|---|---|---|---|
| PostgreSQL | `psql \COPY` | `\COPY orders/lineitem FROM file` | temp table + `DELETE ... IN (SELECT ...)` via heredoc |
| MySQL | `mysql LOAD DATA LOCAL INFILE` | column-mapped LOAD DATA per table | temp table + `DELETE l FROM lineitem l WHERE ...` |
| MariaDB | `mysql LOAD DATA LOCAL INFILE` | column-mapped LOAD DATA per table | regular key table `_tpch_refresh_delete_<K>` in the engine of `lineitem` + `DELETE l FROM lineitem l WHERE ...`, table dropped; MariaDBCS: a temporary table is never ColumnStore, and ColumnStore's cross-engine join needs credentials in `Columnstore.xml` and cannot see session temp tables |
| MonetDB | `mclient COPY N RECORDS INTO ... FROM STDIN` | count lines, pipe file to mclient per table | all statements in one stdin pipeline; temp table persists within the session |
| ClickHouse | `clickhouse-client` (native port) | `INSERT ... FORMAT CSV` (delimiter `|`) | lightweight `DELETE ... WHERE key IN (...)` in chunks of 10000 keys; `ClickHouseCluster`: on `orders_local` / `lineitem_local` of every host listed in `system.clusters` (a Distributed table cannot be deleted from, and `ON CLUSTER` does not reach the shards from the coordinator) |
| StarRocks | `curl` (Stream Load), `mariadb` (MySQL protocol) | Stream Load per file, `columns` header in file order for `lineitem` | `DELETE ... WHERE key IN (...)` in chunks of 10000 keys (`max_allowed_in_element_num_of_delete`); a delete predicate on Duplicate Key tables, a delete by key on Primary Key tables |
| Doris | `curl` (Stream Load), `mariadb` (MySQL protocol) | Stream Load per file, `columns` header in file order for `lineitem` | `DELETE ... WHERE key IN (...)` in chunks of 1024 keys (`max_allowed_in_element_num_of_delete`); a delete predicate on Duplicate Key tables, a delete by key on Unique Key tables |
| Trino | `curl` (REST protocol) | `INSERT ... VALUES` in chunks of 2000 rows, each a commit (Trino takes no files from a client) | `DELETE ... WHERE key IN (...)` in chunks of 10000 keys; Iceberg writes delete files |
| SQL Server | `bcp`, `sqlcmd` (mssql-tools18) | `bcp ... in` per table, one transaction per file | staging table `tpch_refresh_delete_<K>` (bcp), both DELETEs in one transaction, table dropped |
| Oracle | `sqlldr`, `sqlplus` (Instant Client) | `sqlldr` per table, conventional path | staging table `tpch_refresh_delete_<K>` (sqlldr), both DELETEs in one transaction, table dropped |
| Db2 | `load.py`, `rf2.py` (`ibm_db`) | `load.py` per table, remote external table, one transaction per chunk | both DELETEs in one transaction, the delete file read as a remote external table (no staging table) |

CedarDB, Citus and DatabaseService speak the PostgreSQL protocol and use the PostgreSQL loader. The job template of
every DBMS is its `refresh_template` in `cluster.config`; one run needs one job for all its DBMS.
