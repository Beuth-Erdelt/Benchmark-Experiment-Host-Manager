# Plan: PgDuckDB on Parquet in S3 vs. loaded tables (ClickBench)

Status: **in progress** (2026-12-28); all decisions made. M1 (607128db), M2 (479bec97), M3 (c4d8b05e,
4cb32f65), M4 (7b93fc99) and M5 (01e6148f) are implemented and checked, M3 to M5 with 1,000,000 rows in
the cluster. M6 (6899c518) works in the cluster, too, but with `-ma` a monitoring test fails (#1153, not
decided yet). M7 is done, its cluster runs with 10,000,000 rows passed all tests. Open is M8, after a
separate go-ahead. Issue
#1073, step S.3 of the S3 track (#1066) in
[plan-new-systems-and-workloads](plan-new-systems-and-workloads.md) section 4.7.
Builds on [plan-s3-buckets](plan-s3-buckets.md).

## Goal

Run ClickBench on PgDuckDB with the same data in three places:

| Variant | Data | Read by |
|---|---|---|
| loaded table (exists) | PostgreSQL row-store table `hits` | DuckDB through pg_duckdb's PostgreSQL scan (`duckdb.force_execution=on`) |
| Parquet on the volume | the Parquet file on the SUT's PVC | DuckDB |
| Parquet in S3 | the same file in the experiment's bucket | DuckDB over HTTP |

Not part of this plan:
- DuckDB's own storage format, so the comparison says nothing about it
- fixing `-xdfe` ([plan-pgduckdb-force-execution](plan-pgduckdb-force-execution.md));
  here `--set` is used, as in the existing ClickBench example
- snapshots and datasets in S3 (#1074, #1075)

## Decisions

| # | Question | Decision (2026-12-27) |
|---|---|---|
| D1 | DBMS entries or an option of PgDuckDB? | Option of ClickBench: `-xsrc table,parquet,parquet-s3` |
| D2 | 100 part files or the single file? | The single file `hits.parquet` (13.8 GiB), as in the issue and upstream |
| D3 | Own image with DuckDB's S3 extensions, or download? | Download |
| D4 | How does the file get onto the volume? | The SUT copies it from the shared data volume |
| D5 | What is a "cold" run? | It is called "first run", as today; `duckdb.max_memory` is the cache factor |
| D6 | ClickHouse and StarRocks on external Parquet? | Both are part of this plan |
| D7 | Which `-xrows` with Parquet? | Any number, as for `table`; DuckDB in the generator image cuts the file |

**D1.** With D6, new entries would be four more names for the same servers with other data.
`ClickHouseS3` and `StarRocksS3` stay entries: there the server itself is set up differently
(tables of the DBMS's own format stored in S3).

**D2.** Consequences:
- The file is above the 5 GB limit of a single S3 upload, so the loader needs a client
  with multipart upload. `curl` alone is not enough.
- One loader pod: the variant sets `max_loading_pods` to 1, so `-nlp` above 1 is capped for the
  Parquet sources.
- `-xrows` cannot simply read the first lines, as it does for the TSV (D7).

**D3.** DuckDB downloads `httpfs` (26 MB) and `aws` (75 MB) from its own server, so the SUT
needs internet access. This happens in the schema step, not in the first query, so it is
not measured and a failure stops the run early. The files are stored in `PGDATA` and
reused with `-rst`. The schema script prints the version of the extensions for the log.

**D4.** Only the variant on the volume needs this. The volume is mounted in the SUT's pod only,
which can mount the shared data volume, too. The loading job downloads the file to the
shared volume; then a post-load shell script in the SUT copies it to the SUT's volume and
compares the SHA-256, before `checkschema-clickbench.sql`. This is an exception from the rule
that a loader pod sends the data, and the docs say so. Not chosen: sending pieces through
PostgreSQL large objects (written several times) and SSH into a sidecar.

**D5.** DuckDB caches file contents in memory, per session, up to `duckdb.max_memory`
(4 GB in our template). ClickBench runs all queries in one session. So:
- Runs 2 and 3 of a query are mostly served from memory.
- Run 1 is **not** cold either: columns read by earlier queries can still be cached.
- Parquet on the volume also profits from the operating system's page cache.

Recommended: keep the documented name "first run", and vary `duckdb.max_memory` with
`--set` to change the cache size. It also limits the memory of the queries, so it is not
a pure cache switch. A true cold run needs the cache switched off per session
(`duckdb.raw_query('SET enable_external_file_cache=false')`). There is no server setting
for it, and no hook for SQL per connection was found in DBMSBenchmarker, so that would be
an addition there.

**D6.** Only the bucket variant, as the last milestones. Not tested yet; to be checked first:
- how each system reads the key without storing it in its metadata (for ClickHouse a
  configuration that reads the environment; for StarRocks open)
- the conversions of times, dates and strings, which upstream's PgDuckDB view needs, too
- whether the 43 queries run unchanged on a view

If StarRocks can only work with the key in its metadata, it is not implemented without a
new decision.

**D7.** The source `table` keeps the first N lines of the TSV for every DBMS. A Parquet file is
compressed and stored by column, so a program has to write a new, smaller file. The
generator does it with DuckDB:

```sql
COPY (SELECT * FROM 'hits.parquet' LIMIT 10000000) TO 'hits-10000000.parquet' (FORMAT parquet);
```

- Checked in the cluster (2026-12-27): `hits.parquet` (99,997,497 rows) and the file cut to 10,000,000
  rows hold the same rows as the TSV, in the same order. Compared were a hash over the row number and
  all 105 columns, summed per 1,000,000 rows. The strings of the Parquet file were escaped as in the TSV.
- SHA-256 of `hits.parquet`: `a390f6cb782f6aaef278c72fc1dd86c4f30bc843ebab3c159e9bd4d45ddb079f`.
- Cutting to 10,000,000 rows took 470 s on the shared data volume (once; the file is reused) and gave
  1.40 GB.
- It needs the full download (13.8 GiB) once.
- The small file is written by us. Codec (Snappy) and row groups (500,000 rows; the part file has
  450,560 and 549,440) are set to be close to upstream's file. DuckDB encodes more compactly: the
  same 1,000,000 rows take 98.6 MB instead of 122.4 MB, about 20 % less. So the bytes read per row
  with `-xrows N` are lower than with all rows, which use upstream's own file.
- The DuckDB version is pinned (2.0.1, checksum in the Dockerfile). There is a build for Alpine's C
  library; it needs the package `libstdc++`.
- CI uses upstream's first part file (1,000,000 rows, 120 MB) and does not cut.

## Facts this plan relies on

Tested locally on 2026-12-27 with one part file (1,000,000 rows), PgDuckDB
`18-v1.2.2` (DuckDB 2.0.1) and Garage 2.5.0. No cluster run yet.

**Data**
- Part files: `https://datasets.clickhouse.com/hits_compatible/athena_partitioned/hits_{0..99}.parquet`.
- Part 0 has the same rows as the first 1,000,000 lines of `hits.tsv.gz` (row count, sum
  of `UserID`, XOR of `WatchID`, rows with `CounterID` 62, first and last `EventTime`).
  **Not checked for the single file as a whole.**
- The server refuses Python's `urllib` (403); `wget` and `curl` work. A range request was
  answered with the whole file.

**Queries**
- Upstream's `pg_duckdb-parquet` defines a view `hits` over `read_parquet(...)` with casts
  and uses the same 43 queries. **So the query variant of the issue is not needed, only
  another schema script.**
- All 43 queries ran on the table, on local Parquet and on Parquet in Garage. The view does
  not need `duckdb.force_execution`.
- Results of the table (with `force_execution=on`) and of Parquet differ only in rows
  tied at a `LIMIT`. Q31 also differed between the table read by DuckDB and by
  PostgreSQL; the reason was not examined.
- Without `force_execution`, PostgreSQL itself gives other results for Q26 (collation) and
  Q29 (regular expression). So the loaded table is run with `force_execution=on`.
- `EXPLAIN (VERBOSE, FORMAT JSON)` works on the view and shows `READ_PARQUET`.

**Keys**
- `duckdb.create_simple_secret` stores the key in plain text in the catalog and WAL, that
  is on the volume. **Not usable.**
- Environment variables alone work only with the bucket in the host name; Ceph and Garage
  need path style.
- This works and leaves no key on the volume or in the server log:

```sql
CREATE SERVER bexhoma_s3 TYPE 's3' FOREIGN DATA WRAPPER duckdb OPTIONS (
  PROVIDER 'credential_chain', CHAIN 'env',
  REGION '...', ENDPOINT 'host:port', URL_STYLE 'path', USE_SSL 'false');
```

**Loading**
- `CREATE VIEW` succeeds before the files exist, so it can stay in the schema step.
- `psql` can read the pod's variables with `\getenv` and use them in the script.
- `curl --aws-sigv4` uploads a file, with the key in a config file and not in the command
  line, but only up to 5 GB.
- Large objects: 117 MB in 8 s on the laptop, SHA-256 identical.

**Checked for M3** (2026-12-28, locally, 1,000,000 rows, template and scripts of the repository)
- All 43 queries run on the view in Garage, with and without `duckdb.force_execution`, and after a
  restart on the same volume. Against the table, nine differ, all in rows tied at a `LIMIT` (Q18 has no
  `ORDER BY`).
- Works: with and without prefix, bucket in the path and in the host name.
- The keys are neither on the volume nor in the log of the server. DuckDB shows the access key ID, not
  the secret key, to a user of the database (`duckdb_secrets()`).
- The loader uploads in parts (tested with 200 MB) and fails on wrong keys, a missing bucket and an
  untrusted certificate.
- Cluster run 1798451478 (Ceph, `-xsrc table,parquet-s3 -xrows 1000000 -xqr 3 -nc 2 -rst nvme`): all
  tests passed, 43 queries without errors or result mismatch in both repetitions. The second repetition
  reused volume and bucket. The keys are in none of the result files or logs.
- With 1,000,000 rows, a round on S3 takes 16 to 17 s. This is too short for monitoring: CPU, network and
  filesystem of the benchmarking phase are `n/a`. The runs for M7 need more rows.

**Checked for M4** (2026-12-28, locally, 1,000,000 rows of upstream's first part file)
- All 43 queries run on the view on the volume, with and without `duckdb.force_execution`, and after a
  restart. Against the table, only queries with rows tied at their `LIMIT` differ.
- The copy script fails, and leaves no file, on missing data, a wrong or empty checksum and a full volume.
- Cluster run 1798458002 (as above, `-xsrc table,parquet,parquet-s3`): all tests passed, 43 queries
  without errors or result mismatch for all three sources in both repetitions. The copy took 2 s, its
  checksum matched, and the second repetition reused the volume.

**Checked for M5** (2026-12-28, locally, ClickHouse 26.8.34.13, Garage 2.5.0, the same 1,000,000 rows)
- `hits` is a table with engine `S3` and upstream's columns, so no conversions are needed. Row count and
  a hash over all 105 columns equal the loaded table.
- All 43 queries run unchanged. Only queries with rows tied at their `LIMIT` differ from the table;
  without `LIMIT` their results are equal.
- The keys are only in the environment of the server: not on the volume, in the logs, in the query log or
  in `system.named_collections`. This needs `use_environment_credentials` in the named collection and
  `s3_allow_server_credentials_in_user_queries` in the profile.
- The region is honoured. A CA of one's own and `tls_verify: False` both work.
- With an untrusted certificate, a query had not failed after 4 minutes, probably because ClickHouse
  retries (`s3_retry_attempts`, default 500). The setting is not changed.
- Cluster run 1798462622 (`-dbms ClickHouse -xsrc table,parquet-s3 -xrows 1000000 -xqr 3 -nc 2 -rst nvme`,
  Ceph): all tests passed, 43 queries without errors for both sources in both repetitions, the second
  repetition reused volume and bucket, and the keys are in no result file. The rounds are shorter than
  the monitoring interval, so the runs for M7 need more rows.

**Checked for M6** (2026-12-28, locally, StarRocks 4.1.8, Garage 2.5.0, the same 1,000,000 rows)
- The condition of D6 is met: an external table (engine `FILE`) with `aws.s3.use_aws_sdk_default_behavior`
  takes the keys from the environment of the server. They are not in the definition, on the volume or in
  the logs, also after a restart.
- The address of the bucket has to be in the definition. SQL scripts of StarRocks cannot read the
  environment, so a shell script creates table and view (`initdata-clickbench.sh`, after the load).
- The view converts times and dates; text needs no conversion. Row count and a hash over all 105 columns
  equal the loaded table.
- All 43 queries run unchanged. Only queries with rows tied at their `LIMIT` differ from the table.
- A CA of one's own works. `tls_verify: False` is refused at the start of the server.
- StarRocks caches what it reads on the volume (41 MB after the queries), by default without a fixed size.
  The cache is emptied at every start of the server, as for `StarRocksS3`.
- Cluster run 1798468416 (as for M5, with `-ma`): 43 queries without errors or result mismatch for both
  sources in both repetitions, volume and bucket reused, the keys in no result file. One test failed:
  `Monitoring metrics missing`, because four S3 metrics exist in shared-data mode only (#1153). Until that
  is decided, StarRocks runs without `-ma`.

**Checked for M7** (2026-12-28, Ceph, `-xrows 10000000 -xqr 3 -nc 2 -rst nvme`, 16 CPU, 32 GiB)
- Runs 1798473662 (PgDuckDB, three sources, `force_execution=on`), 1798477489 (ClickHouse) and 1798478889
  (StarRocks, without `-ma`): all tests passed, 43 queries without errors or result mismatch for every
  source in both repetitions, the second repetition reused volume and bucket, the keys in no result file
  or log. `hits.parquet` has 1,397,136,564 bytes.
- Network received by the SUT per repetition (43 queries, three runs each): StarRocks 5.3 GiB in both,
  ClickHouse 5.3 GiB and 1.8 GiB, PgDuckDB `n/a` (its round takes 28 to 30 s, too short for monitoring).
  ClickHouse's second value is probably incomplete, as its rounds take only 36 s.
- Estimate for M8, if the traffic grows with the file (13.8 GiB, about ten times): 50 to 60 GiB per DBMS and
  repetition for StarRocks and ClickHouse. PgDuckDB is not known.
- The logs in `logs_tests/` have the address of the store and the names of the buckets replaced by
  `<redacted>`, as `bexhoma publish` does.
- The CI job `parquet-s3` passed locally for all three DBMS; it has not run on GitHub yet.

**TLS** (PgDuckDB)
- DuckDB checks the certificate of an https endpoint, with the CAs of the image, although its setting
  `enable_server_cert_verification` says `false`.
- A CA of one's own (`ca_secret`) works with `SET ca_cert_file` per session only; `SSL_CERT_FILE` and
  `CURL_CA_BUNDLE` have no effect. No way was found to switch the check off (`tls_verify: False`).
  With either setting, the schema script stops the load with a message.

**Reading**
- Only the needed columns are read: 1.2 of 116.8 MB for a query on `UserID`.
- Three runs in one session read 22.5 MB once; a new session reads them again.

## Design

### Option and entries

`-xsrc` takes a comma-separated list, default `table`. There is one configuration per DBMS and
source. What differs is selected by `variants` of the DBMS's `clickbench` entry in
`k8s-cluster.config`:

```python
'data_sources': ['table', 'parquet', 'parquet-s3'],
'variants': [
    {'when': "data_source == 'parquet'",
     'script_folder': 'PgDuckDB/parquet', 'loading_template': '...'},
    {'when': "data_source == 'parquet-s3'",
     'script_folder': 'PgDuckDB/parquet', 'loading_template': '...',
     'sut_template': '...', 'object_storage': {'jobs': True}},
],
```

- Exists: `variants` with `loading_template` and `sut_template`; one value per
  configuration through `context` of `build_configuration`.
- New entry keys: `script_folder`, `object_storage` (set on the configuration's copy of the
  docker entry, as the Hardware benchmark does for `s3`) and `data_sources`. A DBMS without
  `data_sources` supports `table` only; other combinations are refused before the run starts.
- Each source has its own storage label (as `-xdim distributed`), so volumes and buckets of
  different sources are never mixed up. The label of `table` does not change.
- The configurations are numbered as always (`PgDuckDB-1`, `PgDuckDB-2`, in the order of `-xsrc`). The
  source is an evaluation parameter (`DATA_SOURCE:parquet-s3` in the summary) and part of the workload
  info. The name still starts with the DBMS, because query variants are picked by it.
  Without `-xsrc`, names stay as they are.

| DBMS | Sources |
|---|---|
| `PgDuckDB` | `table`, `parquet`, `parquet-s3` |
| `ClickHouse`, `StarRocks` | `table`, `parquet-s3` |
| all others | `table` |

### SUT template

For `parquet-s3` a copy of `deploymenttemplate-PgDuckDB.yml` with the same deployment name, so
`--set` reaches all sources. It exports `AWS_ACCESS_KEY_ID` and `AWS_SECRET_ACCESS_KEY` from
`BEXHOMA_S3_ACCESS_KEY` and `BEXHOMA_S3_SECRET_KEY` before the server starts. The image is
the same. For `parquet` the existing template is enough: the file goes to a folder on the
volume outside of `PGDATA`. The variant sets `use_distributed_datasource`: otherwise bexhoma removes the
shared data volume from the SUT's pod (found in the first cluster run, 1798456985).

### Scripts (`experiments/clickbench/PgDuckDB/parquet`)

- `initschema-clickbench.sql`: upstream's view. With `BEXHOMA_S3_BUCKET` set it also
  installs the extensions, creates the server object above and reads
  `s3://<bucket>/<prefix>/hits.parquet`, otherwise the file on the volume. The prefix can be
  empty (claims), the scheme of the endpoint decides `USE_SSL`, `BEXHOMA_S3_PATH_STYLE`
  decides `URL_STYLE`.
- `initdata-clickbench.sh`, first in the post-load lists: copy and checksum (D4). It works for `parquet`
  only, which it knows from `CLICKBENCH_ROWS` in the SUT's environment (`sut_parameters` of the variant).
  Without this variable and without a bucket, the schema script stops the load.
- `checkschema-clickbench.sql`: row count and file size. `pg_table_size` says
  nothing about a view.
- `initindexes`, `initstatistics`: placeholders, as a view has neither.
- The view is taken from upstream, so the file is CC BY-NC-SA 4.0 and gets a line in the
  README's licence table.

### Generator

A Parquet mode in `images/clickbench/generator`: downloads `hits.parquet` and, with
`-xrows N`, cuts it (D7). Both files go to `/bexhoma-data/clickbench/parquet/`, with the same
lock, marker and checksum logic as for the TSV. URL and SHA-256 go into the log like today.
The TSV mode does not change.

### Loading jobs

- **`parquet-s3`:** one pod (`images/clickbench/loader_s3`, rclone); multipart upload, then compares the object's size with the source.
  The key is passed through the environment only. One `BEXHOMA_INGEST` line; a failure
  fails the pod.
- **`parquet`:** the job only downloads; its container `sensor` reports the times, so `time_ingest` is 0
  and the copy is part of `time_postload`. A failed copy or checksum in the SUT fails the test
  `Init scripts without errors`.

### What a user has to know (docs)

- Loading time is the time to upload or copy files, not to build a table.
- `-xii`, `-xis`, `-xld` and `-xbatch` have no effect on the Parquet sources.
- PgDuckDB with `parquet-s3` needs internet access at its first start.
- With `-rst`, bucket and volume are a pair and are reused. Without it, every start
  uploads the data again.
- DuckDB offers no S3 counters that we know of. S3 traffic is seen in the network metrics
  of the pod and, where available, in the store's own metrics (#1070).

## Milestones

| | Content | Done when |
|---|---|---|
| M0 | Decisions | written here and in #1073 |
| M1 | `-xsrc`, new entry keys, names and labels | unit tests; runs without `-xsrc` give the same manifests as before |
| M2 | Generator with Parquet mode; compare the full file and a cut file with the TSV | row count and sums equal, for all rows and for 10,000,000 |
| M3 | PgDuckDB `parquet-s3`, S3 loader, scripts | 43 queries at 1,000,000 rows on Garage |
| M4 | PgDuckDB `parquet` and its copy script | the same |
| M5 | ClickHouse `parquet-s3` | the same, results as `table` |
| M6 | StarRocks `parquet-s3` | the same, results as `table` |
| M7 | CI tests, `test-docs-clickbench.sh` and `.ps1`, cluster runs with 10,000,000 rows, docs | section in `docs/Example-ClickBench.md`, plus `docs/DBMS.md` and `docs/Object-Storage.md` |
| M8 | Cluster runs with all rows | after a separate go-ahead, with the S3 traffic of M7 known |

M3 and M4 do not depend on each other.

### Runs of M7 and M8

`-dbms PgDuckDB -xsrc table,parquet,parquet-s3 -xqr 3 -nc 2 -rst nvme -ms 1 -ks no`, with
`force_execution=on`, in M7 with `-xrows 10000000`. In M8 also `parquet-s3` with a smaller and a larger
`duckdb.max_memory`. `-nc 2` shows that volume and bucket are reused.

## Tests

- Unit: the new entry keys are checked by `validate_descriptors`; the S3 templates export the
  keys and contain none; existing manifests do not change; unsupported sources are
  refused, `-nlp` above 1 is capped to 1 for the Parquet sources.
- Schema script against a real server: with and without prefix, `http` and `https`.
- The `parquet-s3` CI job (`tests/test_parquet_s3.py`): the servers of the templates and the scripts of
  PgDuckDB, ClickHouse and StarRocks with one small Parquet file on Garage.
- No key in the log, the result folder, or the volume (`grep` for the test key).

## Risks

- **Small runs say little** about performance (1,000,000 rows are about 120 MB). Results
  worth reading come only from M8.
- **No internet access or a changed extension** on DuckDB's server stops or changes the S3
  runs; the log shows the version.
- **StarRocks and the key**, see D6.
- **TLS:** stores with `ca_secret` or `tls_verify: False` cannot be used, see the facts above.
- **The Ceph store:** space is no problem. The full file is 13.8 GiB per DBMS, about 41 GiB for
  three DBMS kept with `-rst`; about 95 TiB were available on 2026-12-27, without a quota on
  the pool. 10,000,000 rows are about 1.5 GB per DBMS (estimate), like the ClickHouseS3
  runs before. Open is only the load on the store that a full run causes. Ceph reported a
  health warning on that day; look at it before M8.
- **Row order:** if the Parquet file is not in the order of the TSV, the first N rows are
  different data, and only full runs may be compared.
