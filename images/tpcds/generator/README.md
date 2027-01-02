# Generator for TPC-DS data

Based on https://www.tpc.org/tpcds/ — generates flat `.dat` files (pipe-delimited) using the `dsdgen` binary. Expects the pre-compiled `dsdgen` binary and `tpcds.idx` in the build context. In multi-pod mode each pod generates one partition of the data set. Unlike TPC-H, `customer.dat` is encoded in ISO-8859-1 and must be converted to UTF-8 (handled by `TRANSFORM_RAW_DATA`).

See [images/tpcds/README.md](https://github.com/Beuth-Erdelt/Benchmark-Experiment-Host-Manager/blob/master/images/tpcds/README.md) for the shared TPC-DS pipeline design and differences from TPC-H.

## Execution flow (`generator.sh`)

1. Pop child index from Redis queue
   `bexhoma-loading-<CONNECTION>-<EXPERIMENT>-<EXPERIMENT_RUN>-<DATA_JOB>` (scoped by
   `EXPERIMENT_RUN` because loading is redone from scratch for every experiment_run — see
   [bexhoma/README.md](https://github.com/Beuth-Erdelt/Benchmark-Experiment-Host-Manager/blob/master/bexhoma/README.md)'s "Chunk-assignment queue" section). Exits with `exit 1` if the queue is
   empty rather than defaulting to a fixed child index, since another pod may already own it.
2. Write child index to `/tmp/tpcds/BEXHOMA_CHILD` (loaders read this file).
3. If `BEXHOMA_SYNCH_GENERATE=1`: sync on `bexhoma-generator-podcount-job-<CONNECTION>-<EXPERIMENT>-<DATA_JOB>`. This comes before the check for existing data, so a pod that finds its data complete still checks in; otherwise the pods of the job that do generate wait for it forever.
4. Determine destination: `/bexhoma-data/tpcds/SF<SF>[/<N>/<child>]` or `/tmp/tpcds/SF<SF>/<N>/<child>`. Exit early if the folder has the completion marker `.bexhoma_generated` and `STORE_RAW_DATA_RECREATE=0`. With `STORE_RAW_DATA_RECREATE=1` the data is generated again and nothing is deleted first: the move in step 7 replaces the files atomically, so a loader of another configuration that reads them meanwhile keeps reading complete files. `.dat` files without the marker are left over from a generator that failed or was killed (or from an image before the marker): they are not reused and are replaced in step 7.
5. Run `dsdgen -dir <staging> -scale <SF>` (single pod) or `dsdgen -dir <staging> -scale <SF> -parallel <N> -child <i>` (multi-pod) in the staging folder `<destination>/.staging-<pod name>`.
6. If `TRANSFORM_RAW_DATA=1`: convert `customer.dat` from ISO-8859-1 to UTF-8 via `iconv`, then strip trailing `|` from all `.dat` files via `sed 's/.$//' -i`.
7. Move the `.dat` files into the destination with `mv` (atomic rename on the same file system), then write `.bexhoma_generated`. If another pod wrote the marker meanwhile, discard this copy. The staging folder is removed on every exit, also when a step fails or the pod is stopped.
8. Emit `BEXHOMA_DURATION`, `BEXHOMA_START`, `BEXHOMA_END`.

The loading jobs of all DBMS configurations of an experiment run at the same time and share `/bexhoma-data`, so several pods may generate the same folder. The staging folder keeps them apart: a loader never sees a half-written file, and no pod deletes files of another pod. `dsdgen` is deterministic, so all copies are equal. Loaders read `<destination>/*.dat`, which does not match the hidden staging folder.

No multi-tenant logic in the TPC-DS generator (unlike the TPC-H generator).

## Environment variables

### Scaling and parallelism

* `SF`: Scale factor — total data size in GB (1 ≈ 1 GB). Each pod generates its share using `dsdgen -scale <SF> -parallel <NUM_PODS> -child <CHILD>`. Default: `1`.
* `BEXHOMA_NUM_PODS`: Total number of generator pods. Default: `4`.
* `BEXHOMA_CHILD`: Index of this pod (1-based). Overwritten at runtime by the value popped from the Redis queue. Default: `1`.
* `RNGSEED`: Random-number seed passed to `dsdgen -RNGSEED`. Not set in the image; the loading job templates set `19620718`, the default of `dsdgen`, which the answer sets of the TPC-DS kit need (`123` up to v0.15.0). The same seed, `SF`, `BEXHOMA_NUM_PODS` and `BEXHOMA_CHILD` give identical files. The seed is not part of the folder name, so all configurations that share `/bexhoma-data` must use the same seed. After a change of the seed, delete `/bexhoma-data/tpcds` or generate again with `-xrd`; otherwise the old files are used.
* `BEXHOMA_RNGSEED`: Random-number seed of the common Bexhoma environment — not used by this script. Default: `123`.

### Data storage

* `STORE_RAW_DATA`: `1` = store generated files persistently under `/bexhoma-data/tpcds/SF<SF>/<NUM_PODS>/<CHILD>/`; `0` = store locally under `/tmp/tpcds/SF<SF>/<NUM_PODS>/<CHILD>/`. Default: `0`.
* `STORE_RAW_DATA_RECREATE`: `1` = regenerate data even if the destination folder already exists, replacing the files atomically; `0` = skip generation and exit early if the folder exists. Default: `0`.
* `TRANSFORM_RAW_DATA`: `1` = converts `customer.dat` from ISO-8859-1 to UTF-8 using `iconv`, then strips the trailing `|` delimiter from every `.dat` line via `sed 's/.$//' -i`. Default: `1`.

### Redis message queue

* `BEXHOMA_CONNECTION`: Logical connection name — used to address the Redis queue `bexhoma-loading-<CONNECTION>-<EXPERIMENT>-<EXPERIMENT_RUN>-<DATA_JOB>`.
* `BEXHOMA_EXPERIMENT`: Experiment ID — used together with `BEXHOMA_CONNECTION`, `BEXHOMA_EXPERIMENT_RUN` and `BEXHOMA_DATA_JOB` to address the Redis queue.

### Bexhoma experiment identity

* `BEXHOMA_EXPERIMENT_RUN`: Run counter within the experiment. Default: `1`.
* `BEXHOMA_CONFIGURATION`: Configuration label echoed in log output.
* `BEXHOMA_CLIENT`: Client index echoed in log output. Default: `1`.

### Pod synchronisation

* `BEXHOMA_SYNCH_GENERATE`: `1` = wait on Redis counter `bexhoma-generator-podcount-<CONNECTION>-<EXPERIMENT>` until all generator pods have checked in before starting generation. Default: `0`.

### Unused / compatibility

* `BEXHOMA_URL`: JDBC URL — declared for compatibility with other Bexhoma images; not used by this script.
* `BEXHOMA_JAR`: JDBC driver JAR — not used by this script.
* `BEXHOMA_DRIVER`: JDBC driver class — not used by this script.
* `BEXHOMA_HOST`: DBMS hostname — not used by this script.
* `BEXHOMA_PORT`: DBMS port — not used by this script.
* `BEXHOMA_USER`: DBMS username — not used by this script.
* `BEXHOMA_PASSWORD`: DBMS password — not used by this script.
* `BEXHOMA_DATABASE`: DBMS database name — not used by this script.
