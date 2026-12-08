# ClickBench images

Images for ClickBench (<https://github.com/ClickHouse/ClickBench>). ClickBench data is
downloaded, not generated: the "generator" (initContainer) provides the file, then the loader of
the same pod sends it to the target DBMS.

## Directory layout

```
images/clickbench/
├── generator/            — downloads hits.tsv.gz once, checks its SHA-256, unpacks it
├── loader-common.sh      — shared part of the loaders (source file, part per pod, batches with timestamped progress in the pod log, barriers, timing)
├── loader_postgresql/    — psql \copy FROM STDIN (PostgreSQL, PgDuckDB, CedarDB)
├── loader_clickhouse/    — clickhouse-client INSERT INTO hits FORMAT TSV
├── loader_monetdb/       — mclient COPY <n> RECORDS INTO hits FROM STDIN USING DELIMITERS '\t'
├── loader_mariadb/       — LOAD DATA LOCAL INFILE '/dev/stdin' (MariaDB ColumnStore)
├── loader_starrocks/     — Stream Load (curl, HTTP PUT from stdin) per batch (StarRocks, StarRocksCluster)
└── README.md             — this file
```

The loaders share `loader-common.sh`, so their build context is this folder:
`docker build -f loader_postgresql/Dockerfile -t bexhoma/loader_clickbench_postgresql:<tag> .`
(see `scripts/build.sh`).

## Data layout

| Path | Content |
|---|---|
| `/bexhoma-data/clickbench/tsv/hits.tsv.gz` | the download (pinned URL, `CLICKBENCH_URL`) |
| `/bexhoma-data/clickbench/tsv/hits.tsv.gz.sha256` | its SHA-256, `sha256sum` format |
| `/bexhoma-data/clickbench/tsv/hits.tsv.gz.url` | the URL it came from |
| `/bexhoma-data/clickbench/tsv/hits.tsv.gz.verified` | last full check: SHA-256, size, mtime, time of the check |
| `/bexhoma-data/clickbench/tsv/.complete` | marker: download complete |
| `/bexhoma-data/clickbench/tsv/all/hits.tsv` | unpacked, all rows (`.complete`, `hits.tsv.rows` next to it) |
| `/bexhoma-data/clickbench/tsv/rows-<N>/hits.tsv` | the first N rows (`-xrows N`) |

## Rules

| Rule | How |
|---|---|
| Download once | Pod 1 of a loading job downloads; the other pods of the job wait for the unpacked folder. Configurations that load at the same time use a Redis lock per folder (`SET NX EX`, kept alive while working, so a killed pod frees it within 2 minutes); the others wait for the marker. |
| No half files | Download and unpacking write to a `.staging-<pod>` folder next to the destination and move the files in (atomic rename); the marker is written last. |
| Checksum | The SHA-256 of a new download is stored next to it. A reused download is checked against it, and against the URL it came from, before it is unpacked; a mismatch fails the pod. `CLICKBENCH_SHA256` pins the expected checksum (empty: not pinned). Hashing the 16 GB file takes about 1.5 minutes, so a full check is recorded in `hits.tsv.gz.verified`; while checksum, size and mtime are unchanged, a reuse skips hashing. A changed size or mtime (truncated or replaced file) hashes again; `CLICKBENCH_VERIFY=full` always hashes. |
| Row count | The unpacked file must have `CLICKBENCH_EXPECTED_ROWS` rows (99,997,497), or exactly `-xrows`. |
| Provenance | The generator log (stored with the results) has `CLICKBENCH_SOURCE_URL`, `CLICKBENCH_SOURCE_SHA256`, `CLICKBENCH_FILE` and `CLICKBENCH_FILE_ROWS`. |
| Parts | With several loading pods (`-nlp`), pod k of N loads `split -n l/k/N hits.tsv` (whole lines). |
| Ingestion check (#848) | Each loader reports `BEXHOMA_INGEST:<part>:<rows>:<loaded>:ok/failed`; ClickHouse's client prints no count, there the exit code decides. StarRocks: each Stream Load must answer `Success` (or `Publish Timeout`) with `NumberLoadedRows` equal to the rows of its batch; the loaded rows are the sum over the batches. |
| Recreate | `-xrd` downloads and unpacks again; the move replaces the files atomically. |

## Licences

The scripts are AGPL-3.0-or-later. The data set `hits` is published by ClickHouse for ClickBench;
its terms are separate from the licences of the DBMS and of this repository. The images contain
no data; it is downloaded at run time.
