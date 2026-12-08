# TPC-H Refresh Loader — StarRocks

Applies TPC-H RF1 (INSERT) and RF2 (DELETE) operations to a StarRocks database. Reads pre-generated update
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
| `BEXHOMA_HOST` | `www.example.com` | StarRocks host (the SUT service) |
| `BEXHOMA_PORT` | `9091` | MySQL port of the service (RF2) |
| `STARROCKS_HTTP_PORT` | `8040` | HTTP port of the service that takes Stream Load (RF1) |
| `STARROCKS_LOAD_TIMEOUT` | `86400` | Timeout of one Stream Load in seconds |
| `BEXHOMA_USER`, `BEXHOMA_PASSWORD` | `root`, empty | Login |
| `BEXHOMA_DATABASE` | `tpch` | Database |
| `BEXHOMA_CONNECTION` | `starrocks` | Connection name (Redis counter key) |
| `BEXHOMA_EXPERIMENT` | `12345` | Experiment identifier |
| `BEXHOMA_EXPERIMENT_RUN` | `1` | Run number within experiment |
| `BEXHOMA_CLIENT` | `1` | Client round number |
| `BEXHOMA_BENCHMARK_RUN` | `2` | Parallel benchmark index (2 = refresh stream) |

## Execution flow

1. Compute `FIRST_SET = OFFSET+1`, `LAST_SET = OFFSET+STREAMS`.
2. Sync with the query stream through the job and round counters in Redis, as the other refresh loaders do.
3. For each set K:
   * **RF1**: Stream Load of `orders.tbl.uK` and `lineitem.tbl.uK` (delimiter `|`, `curl --location-trusted`), one
     transaction per file. `lineitem` lists `l_linenumber` second (key columns first), so the loader names the
     columns of the file in file order. The JSON answer must say `Success` (or `Publish Timeout`) with
     `NumberLoadedRows` equal to the lines of the file.
   * **RF2**: the order keys of `delete.K` in chunks of 10000 (StarRocks' `max_allowed_in_element_num_of_delete`):
     `DELETE FROM lineitem WHERE l_orderkey IN (...)`, then the same on `orders`, with the MariaDB client over
     the MySQL protocol. On Duplicate Key tables (DDL parameter `table_type=duplicate`, the default) a DELETE
     writes a delete predicate that later reads evaluate until base compaction; Primary Key tables
     (`table_type=primary`) delete by key.
4. Print `BEXHOMA_DURATION`, `BEXHOMA_START` and `BEXHOMA_END`.

## Failure

Any failing statement is reported and the container exits with 1. The job has `backoffLimit: 0`: a Duplicate Key
table does not refuse a second RF1, so a retry would insert the rows twice.
