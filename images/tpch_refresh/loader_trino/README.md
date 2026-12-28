# TPC-H Refresh Loader — Trino

Applies TPC-H RF1 (INSERT) and RF2 (DELETE) operations to Iceberg tables with Trino. Reads pre-generated update
files from `/bexhoma-data/tpch-refresh/SF<SF>/` on the PVC. Runs as the main container (`benchmark_run=2`) of the
refresh benchmarker job, in parallel with the query-stream benchmarker (`benchmark_run=1`).

See [images/tpch_refresh/README.md](https://github.com/Beuth-Erdelt/Benchmark-Experiment-Host-Manager/blob/master/images/tpch_refresh/README.md) for the shared refresh-stream pipeline design.

## Environment variables

| Variable | Default | Description |
|---|---|---|
| `SF` | `1` | TPC-H scaling factor |
| `TPCH_REFRESH_STREAMS` | `1` | Number of RF1+RF2 pairs to apply |
| `TPCH_REFRESH_STREAM_OFFSET` | `0` | Start from set `OFFSET+1` |
| `STORE_RAW_DATA` | `1` | `1` = read from `/bexhoma-data/tpch-refresh/SF<SF>/`; `0` = `/tmp/...` |
| `BEXHOMA_HOST`, `BEXHOMA_PORT` | `www.example.com`, `9091` | HTTP address of the coordinator (the SUT service) |
| `BEXHOMA_USER` | `trino` | User name; Trino has no authentication |
| `BEXHOMA_DATABASE` | `tpch` | Schema |
| `TRINO_TARGET_CATALOG` | `iceberg` | Catalog of the tables |
| `BEXHOMA_CONNECTION` | `trino` | Connection name (Redis counter key) |
| `BEXHOMA_EXPERIMENT` | `12345` | Experiment identifier |
| `BEXHOMA_EXPERIMENT_RUN` | `1` | Run number within experiment |
| `BEXHOMA_CLIENT` | `1` | Client round number |
| `BEXHOMA_BENCHMARK_RUN` | `2` | Parallel benchmark index (2 = refresh stream) |

## Execution flow

1. Compute `FIRST_SET = OFFSET+1`, `LAST_SET = OFFSET+STREAMS`.
2. Sync with the query stream through the job and round counters in Redis, as the other refresh loaders do.
3. For each set K, over Trino's REST protocol:
   * **RF1**: Trino takes no files from a client, so the rows of `orders.tbl.uK` and `lineitem.tbl.uK` are sent as
     `INSERT INTO ... VALUES` in chunks of 2000 rows. Each chunk is a commit, that is, a snapshot of the table and
     at least one new file. The number of inserted rows must equal the lines of the file.
   * **RF2**: the order keys of `delete.K` in chunks of 10000: `DELETE FROM lineitem WHERE l_orderkey IN (...)`,
     then the same on `orders`. Iceberg writes delete files, which every later read of the table applies.
4. Print `BEXHOMA_DURATION`, `BEXHOMA_START` and `BEXHOMA_END`.

## Failure

Any failing statement is reported and the container exits with 1. The job has `backoffLimit: 0`: Iceberg has no
keys to refuse a second RF1, so a retry would insert the rows twice.
