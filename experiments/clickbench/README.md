# ClickBench Experiments

This folder contains the query files and the DDL scripts of ClickBench for PostgreSQL, MonetDB,
ClickHouse, MariaDB ColumnStore and CedarDB (PgDuckDB uses the PostgreSQL scripts). The entry
script is `clickbench.py` (`bexhoma clickbench run ...`), the images are in `images/clickbench/`.

## Sources

| What | Source |
|---|---|
| Benchmark | ClickBench, <https://github.com/ClickHouse/ClickBench>, commit `44da44eb6d8b19a369ef9cf16ef2c12fadd9ca43` (2026-11-30) |
| Queries | `<system>/queries.sql` of that commit: `postgresql` (also the text of `clickhouse`, `monetdb`, `pg_duckdb`), `mariadb-columnstore` (dialect `MySQL`), `cedardb` (dialect `CedarDB`) |
| Table definitions | `<system>/create.sql` of that commit |
| Data | <https://datasets.clickhouse.com/hits_compatible/hits.tsv.gz>, downloaded by the generator image |

Only the data is taken from the source as a download; the queries run through DBMSBenchmarker.

## Licences

Upstream ClickBench (queries, table definitions) is licensed under the
[Creative Commons Attribution-NonCommercial-ShareAlike 4.0 International](https://creativecommons.org/licenses/by-nc-sa/4.0/)
licence (CC BY-NC-SA 4.0), by the ClickHouse team and the contributors of ClickBench. Unlike the rest
of Bexhoma (AGPL-3.0-or-later), the files of this folder that contain that material are licensed under
CC BY-NC-SA 4.0 as well ([licence text](../../LICENSES/CC-BY-NC-SA-4.0.txt)):

| File | Taken from upstream | Changes |
|---|---|---|
| `queries_upstream.py` | `postgresql/queries.sql`, `mariadb-columnstore/queries.sql`, `cedardb/queries.sql` | Python strings; variants keyed by query number and dialect |
| `queries-clickbench.config` (written by `make_queries.py`) | the same queries | numbered Q1-Q43 (upstream Q0-Q42), no trailing semicolons, dialect variants as DBMS-specific queries |
| `<DBMS>/initschema-clickbench.sql` | `<system>/create.sql` | header comments; MariaDBCS: table name qualified with the database |

Each file names the upstream commit and carries `SPDX-License-Identifier: CC-BY-NC-SA-4.0`. The
NonCommercial term applies to these files only: they may not be used primarily for commercial
advantage, and adapted versions of them stay under CC BY-NC-SA 4.0. All other files of this folder
(the generator `make_queries.py`, the check, index, statistics and reset scripts) and the loader
images are AGPL-3.0-or-later like the rest of Bexhoma; the PyPI package of Bexhoma contains none of
the CC BY-NC-SA files.

The data set `hits` (anonymized web analytics data of Yandex.Metrica) is published by ClickHouse;
upstream states no terms for it. Its terms are separate from the licences of the DBMS and of this
repository.

## Schema and data

| Table | Rows | Note |
|---|---|---|
| `hits` | 99,997,497 | 105 columns; `hits.tsv.gz` is about 14 GB, unpacked about 75 GB |

`-xrows N` loads only the first N rows (for tests); such a subset gets a database volume of its own.

`-xbatch N` makes every loader send its rows in load commands of N rows, each committed on its own
(default 0: one load command per loading pod, as upstream). It is the same for all DBMS; some DBMS
cannot hold one load command of all rows at 32 GiB RAM (CedarDB runs out of work memory).

## Files

| File | Purpose |
|---|---|
| `make_queries.py` | writes the two query files below from the 43 queries and their dialect variants |
| `queries-clickbench.config` | 43 queries, constants of upstream ClickBench, 3 runs each (mode `run`) |
| `queries-clickbench-empty.config` | `select 1` (mode `empty`) |
| `<DBMS>/initschema-clickbench.sql` | table `hits` as upstream |
| `<DBMS>/initindexes-clickbench.sql` | `-xii`; upstream uses no secondary indexes, so these are placeholders |
| `<DBMS>/initstatistics-clickbench.sql` | `-xis`: `ANALYZE` (ClickHouse: `OPTIMIZE TABLE hits FINAL`) |
| `<DBMS>/checkschema-clickbench.sql` | last post-load script: row count and size |
| `<DBMS>/reset-clickbench.sql` | `-ar`: reset before each benchmarking round |
| `PostgreSQL/durability-*.sql`, `restoredurability-*` | `-xld`, as for SSB |

Upstream numbers the queries Q0 to Q42; DBMSBenchmarker numbers them Q1 to Q43. The title of each
query names both, e.g. `Q30 (ClickBench Q29)`.

## Runs

Upstream runs each query three times in one stream. Its metrics are the first run of each query
and the hot run, the smaller of runs 2 and 3 (missing unless both succeeded); the summary of
bexhoma reports both per query and their sum and geometric mean per connection.

Upstream empties the page cache of the operating system (and restarts the DBMS) before the first
run of each query. Bexhoma does not: run 1 follows the load and the runs of the previous queries
directly, so it is a first run, not a cold run in the sense of upstream.

## Result comparison

DBMSBenchmarker compares the result sets of the DBMS, including the column names. The upstream
queries have no aliases for their aggregates, so the column names differ between DBMS (e.g.
`count()`, `COUNT`, `COUNT(*)`), and such a query is reported as a result mismatch although the
rows are equal. Rows can differ, too, without an error of the DBMS:

* `LIMIT` after `ORDER BY` with ties at the limit, and Q18 (`LIMIT` without `ORDER BY`), whose
  results are not compared;
* integer aggregates: ClickHouse sums `Int64` with wrap-around, e.g. Q4 `AVG(UserID)`;
* Q29: the regular expression keeps the backslashes of upstream (`'\1'`); MonetDB reads them as
  escapes in string literals.

## Differences to upstream

| Upstream | Here | Reason |
|---|---|---|
| ClickHouse loads the partitioned Parquet files | all DBMS load `hits.tsv` | one download for all DBMS; ClickHouse writes the TSV itself |
| CedarDB loads `hits.parquet` | `hits.tsv` via `\copy` | as PostgreSQL |
| MariaDB ColumnStore loads with `cpimport` | `LOAD DATA LOCAL INFILE` | the loader runs in its own pod, not in the SUT container |
| PostgreSQL: `TRUNCATE` + `\copy ... FREEZE` in one transaction | the same with one loading pod; plain `\copy` with several pods (`-nlp`); no `FREEZE` with `-xbatch` | |
| PgDuckDB sets `duckdb.force_execution` for the database | off by default; `--set deployment[bexhoma-deployment-pg-duck].container[dbms].duckdb.force_execution=on` sets it for the server | a server setting of the DBMS, not an option of the benchmark |
