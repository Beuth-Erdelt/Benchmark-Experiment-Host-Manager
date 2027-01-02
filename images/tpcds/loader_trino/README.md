# Loader for TPC-DS data into Trino

Fills the TPC-DS tables of a Trino catalog from Trino's built-in generator, the catalog `tpcds`: one `INSERT INTO <table> SELECT ... FROM <generator>.sf<SF>.<table>` per table.
The workers of Trino generate the rows and write the files. The loader pod only sends the statements, there is no data generator and no raw data.
So the loading time of Trino includes the generation of the data and cannot be compared with that of a DBMS that receives files from loader pods.

The image is based on `alpine` with `bash`, `curl`, `jq` and `redis`. Statements go over Trino's REST protocol (`/v1/statement`).
`loader.sh` is the same as in `images/tpch/loader_trino/`; the two images only differ in their default values.

## Execution flow (`loader.sh`)

1. If `BEXHOMA_SYNCH_LOAD=1`: sync on the job counter and the round counter in Redis, as the other loaders do.
2. Stop if there is more than one loader pod: each would insert all rows.
3. List the tables of the schema `BEXHOMA_DATABASE` (created by `initschema-tpcds.sql`).
4. For each table (or only `TRINO_TABLE`):
   * Read its columns and those of the generator. They are matched by name and cast to the types of the table; `CHAR` of the generator is padded with blanks, which are removed. A column the generator lacks is an error.
   * `INSERT INTO ... SELECT`, a single commit.
   * `BEXHOMA_INGEST:<table>::<written>:ok` if the `INSERT` ends without an error and reports more than 0 written rows, otherwise `failed`. The table is not read to check it (no `COUNT(*)`), and the expected number stays empty, because the generator does not tell it.
5. Emit `BEXHOMA_DURATION`, `BEXHOMA_START`, `BEXHOMA_END`. Exit with code 1 if a table failed. A failed table is not retried, as its `INSERT` may have been committed.

## Environment variables

| Variable | Default | Description |
|---|---|---|
| `SF` | `1` | Scale factor |
| `TRINO_SOURCE_CATALOG` | `tpcds` | Catalog of the generator |
| `TRINO_TARGET_CATALOG` | `iceberg` | Catalog of the tables |
| `TRINO_TABLE` | empty | Load only this table |
| `BEXHOMA_HOST`, `BEXHOMA_PORT` | `www.example.com`, `9091` | HTTP address of the coordinator (the SUT service) |
| `BEXHOMA_USER` | `trino` | User name; Trino has no authentication |
| `BEXHOMA_DATABASE` | `tpcds` | Schema |
| `BEXHOMA_NUM_PODS` | `1` | Number of loader pods, must be 1 |
| `BEXHOMA_SYNCH_LOAD` | `0` | `1` = wait on the Redis counters before starting |
| `BEXHOMA_CONNECTION` | `trino` | Connection name (Redis counter key) |
| `BEXHOMA_EXPERIMENT` | `12345` | Experiment identifier |
| `BEXHOMA_EXPERIMENT_RUN` | `1` | Run number within experiment |
| `BEXHOMA_CONFIGURATION` | empty | Configuration label |
| `BEXHOMA_CLIENT` | `1` | Client index |
