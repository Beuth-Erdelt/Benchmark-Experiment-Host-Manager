# Loader for TPC-H data into StarRocks

Loads pre-generated TPC-H `.tbl` files into StarRocks with Stream Load: one HTTP `PUT` per file (`curl`), each a single transaction (all rows or none). The loader sends to the backend's HTTP port (`STARROCKS_HTTP_PORT`, 8040 for `StarRocks`); a frontend would answer with a redirect to a backend, which `curl --location-trusted` follows with the credentials.

The image is based on `alpine` with `bash`, `curl`, `jq` and `redis`.

See [images/tpch/README.md](https://github.com/Beuth-Erdelt/Benchmark-Experiment-Host-Manager/blob/master/images/tpch/README.md) for the shared TPC-H pipeline design.

## Execution flow (`loader.sh`)

1. Read `BEXHOMA_CHILD` from `/tmp/tpch/BEXHOMA_CHILD`.
2. Determine `destination_raw` path (same logic as the generator).
3. No multi-tenant handling — this loader does not support it.
4. If `BEXHOMA_SYNCH_LOAD=1`: sync on the job counter `bexhoma-loader-podcount-job-<CONNECTION>-<EXPERIMENT>`,
   then the round counter `bexhoma-loader-podcount-round-<CONFIGURATION>-<EXPERIMENT>`.
5. Loop over `.tbl` files; skip `nation` and `region` for pods > 1.
6. If `TPCH_TABLE` is set: only load that table.
7. `curl --location-trusted -XPUT -H "column_separator:|" -H "timeout:$STARROCKS_LOAD_TIMEOUT" -T <file> http://$BEXHOMA_HOST:$STARROCKS_HTTP_PORT/api/$BEXHOMA_DATABASE/<table>/_stream_load` per file. The generator removes the trailing `|` (`TRANSFORM_RAW_DATA=1`). `lineitem` lists `l_linenumber` second (key columns come first in StarRocks), so the loader names the columns of `lineitem.tbl` in file order (`columns` header). `max_filter_ratio` stays 0: one bad row fails the file.
8. The JSON answer gives `Status` and `NumberLoadedRows`: `Success` (or `Publish Timeout`, committed and visible a moment later) is `BEXHOMA_INGEST:<file>:<lines>:<loaded>:ok`, anything else `failed`. A failed file is not retried; the loader exits with code 1 and lists the failed tables.
9. Emit `BEXHOMA_DURATION`, `BEXHOMA_START`, `BEXHOMA_END`.

## Environment variables

### Scaling and parallelism

* `SF`: Scale factor — used to locate the correct data subdirectory. Default: `1`.
* `BEXHOMA_NUM_PODS`: Total number of loader pods. Default: `4`.
* `BEXHOMA_CHILD`: Pod index (1-based). Overwritten at runtime from `/tmp/tpch/BEXHOMA_CHILD`. Default: `1`.
* `BEXHOMA_RNGSEED`: Not used by this loader. Default: `123`.

### Target DBMS connection

* `BEXHOMA_HOST`: StarRocks hostname (the SUT service). Default: `www.example.com`.
* `STARROCKS_HTTP_PORT`: HTTP port of the SUT service that takes Stream Load (backend 8040, or a frontend 8030). Default: `8040`.
* `STARROCKS_LOAD_TIMEOUT`: Timeout of one Stream Load in seconds (StarRocks default 600). Default: `86400`.
* `BEXHOMA_USER`, `BEXHOMA_PASSWORD`: Login. Default: `root` without password.
* `BEXHOMA_DATABASE`: Target database name. Default: `tpch`.
* `BEXHOMA_PORT`, `BEXHOMA_URL`, `BEXHOMA_JAR`, `BEXHOMA_DRIVER`: Not used by this loader (`BEXHOMA_PORT` is the MySQL port for JDBC) — declared for compatibility.

### Bexhoma experiment identity

* `BEXHOMA_CONNECTION`: Logical connection name — used to address the Redis synchronisation counter. Default: `starrocks`.
* `BEXHOMA_EXPERIMENT`: Experiment ID. Default: `12345`.
* `BEXHOMA_EXPERIMENT_RUN`: Run counter within the experiment. Default: `1`.
* `BEXHOMA_CONFIGURATION`: Configuration label echoed in log output.
* `BEXHOMA_CLIENT`: Client index echoed in log output. Default: `1`.

### Data storage and loading control

* `STORE_RAW_DATA`: `0` = read data from `/tmp/tpch/`; `1` = read from `/bexhoma-data/tpch/`. Default: `0`.
* `BEXHOMA_SYNCH_LOAD`: `1` = wait on the Redis counters until all loader pods have checked in before starting. Default: `0`.
* `TPCH_TABLE`: When set to a table name only that table is loaded; all others are skipped. Default: `""`.
