# Benchbase Images

The images are based on [benchbase.azurecr.io/benchbase](https://github.com/cmu-db/benchbase).

This folder contains two Dockerfiles for Benchbase experiments within Bexhoma:

* `Dockerfile_benchmarker` — runs the Benchbase execute phase against an already-loaded DBMS.
* `Dockerfile_generator` — runs the Benchbase load phase to populate a DBMS.

Both images bundle the XML config templates from `config/` and substitute environment
variable values into the selected template at container startup via `sed`.
The templates are adapted from the sample configs of [Benchbase](https://github.com/cmu-db/benchbase)
(placeholders for connection and workload parameters) and are under the Apache License 2.0,
see `config/LICENSE.txt` and [THIRD_PARTY.md](https://github.com/Beuth-Erdelt/Benchmark-Experiment-Host-Manager/blob/master/THIRD_PARTY.md).

Supported benchmarks: `tpcc`, `twitter`, `chbenchmark`, `ycsb`, `auctionmark`, `epinions`, `hyadapt`, `noop`, `otmetrics`, `resourcestresser`, `seats`, `sibench`, `smallbank`, `tatp`, `voter`, `wikipedia`.
`tpch` and `tpcds` are not supported (no timed workload, `tpcds` has no config).

Supported profiles (config subdirectory / DBMS): `postgres`, `mysql`, `mariadb`,
`cockroachdb`, `noisepage`, `spanner`, `sqlite`, `sqlserver`, `oracle`, `phoenix`, `db2`. The `oracle` profile has a config for `tpcc` only (service `FREEPDB1` of Oracle Database Free in the URL; the tables are in the schema of `BEXHOMA_USER`).
The `db2` profile (config for `tpcc` only) is added by the Dockerfiles: Benchbase supports Db2 (type `DB2`, `ddl-db2.sql` and `dialect-db2.xml` of `tpcc`), but its image has no profile with the Db2 driver.
It is the `postgres` profile without its driver; the IBM driver `jcc` is not part of the image (its license does not allow bexhoma to ship it) and is downloaded into `profiles/db2/lib` at the start (`BEXHOMA_JAR_URL`, checked against `BEXHOMA_JAR_SHA256` if set).
So that a driver in `lib` is found, the Dockerfiles change `entrypoint.sh` of the image to start every profile with `java -cp "benchbase.jar:lib/*" com.oltpbenchmark.DBWorkload` instead of `java -jar benchbase.jar`; the class path in the manifest of every profile is exactly `lib/*`, so nothing changes for the other profiles.

## Directory layout

```
images/benchbase/
├── Dockerfile_benchmarker   — benchmarker image definition
├── Dockerfile_generator     — generator image definition
├── benchmarker.sh           — entrypoint: runs the Benchbase execute phase
├── generator.sh             — entrypoint: runs the Benchbase load phase
├── config/                  — XML config templates, one subdirectory per profile
│   ├── postgres/
│   ├── mysql/
│   ├── mariadb/
│   ├── cockroachdb/
│   ├── noisepage/
│   ├── spanner/
│   ├── sqlite/
│   ├── sqlserver/
│   ├── oracle/
│   └── phoenix/
└── README.md                — environment variable reference for both images
```

**Important:** unlike `images/hammerdb/` and `images/ycsb/`, the benchbase folder
uses a **flat structure** — both Dockerfiles and both shell scripts live at the
folder root. There are no `benchmarker/` or `generator/` subdirectories. This
README covers both images in a single file with two sections.

---

## Execution flow

### Benchmarker pod (`benchmarker.sh`)

1. Capture script start time.
2. Optionally sleep until `BEXHOMA_TIME_START` (synchronised start across pods).
3. Pop the pod's child index from the Redis queue
   `bexhoma-benchmarker-<CONNECTION>-<EXPERIMENT>`.
4. Multi-tenant handling:
   - `BEXHOMA_TENANT_BY=schema` → set `BEXHOMA_SCHEMA=tenant_<N>`, temporarily
     force `BEXHOMA_NUM_PODS=1` for the per-job sync.
   - `BEXHOMA_TENANT_BY=database` → set `BEXHOMA_DATABASE=tenant_<N>`,
     temporarily force `BEXHOMA_NUM_PODS=1`.
   - Otherwise → no change.
5. Increment and poll the Redis counter
   `bexhoma-benchmarker-podcount-<CONNECTION>-<EXPERIMENT>` until all
   `BEXHOMA_NUM_PODS` pods are ready (synchronisation is **unconditional**).
6. If `BEXHOMA_TENANT_BY=container`: also sync on the experiment-level counter
   `bexhoma-benchmarker-podcount-<EXPERIMENT>` (waits for `BEXHOMA_NUM_PODS_TOTAL`).
7. Select the XML config file:
   `/tmp/config/<BENCHBASE_PROFILE>/sample_<BENCHBASE_BENCH>_config.xml`.
8. If `BEXHOMA_DBMS=PGBouncer`: strip `&amp;currentSchema=BEXHOMA_SCHEMA` from
   the URL in the XML file before substitution.
9. If `BENCHBASE_BENCH=ycsb`: derive `BENCHBASE_YCSB_WEIGHTS` from
   `BENCHBASE_YCSB_WORKLOAD` (standard workload a–f mixes).
10. Substitute all placeholder tokens into the XML config via `sed`.
11. If `BENCHBASE_KEY_AND_THINK=true`: uncomment `<preExecutionWait>` and
    `<postExecutionWait>` blocks in the XML config.
12. Run `./entrypoint.sh run --bench $BENCHBASE_BENCH -c $FILENAME
    --create=false --load=false --execute=true
    [--interval-monitor $BENCHBASE_STATUS_INTERVAL]`.
13. Print `/benchbase/results/*.summary.json` wrapped in `####BEXHOMA####` markers.
14. Emit `BEXHOMA_DURATION`, `BEXHOMA_START`, `BEXHOMA_END` to stdout for the
    evaluator.
15. Count the transactions in `/benchbase/results/*.raw.csv` by latency and print one JSON line per
    transaction type between two `####BEXHOMA-HISTOGRAM####` lines (latency in microseconds: number
    of transactions). The evaluator adds these over the pods to compute percentiles of all
    transactions. The latencies are grouped into buckets at most 0.1 % wide, as YCSB does.

### Generator pod (`generator.sh`)

Same as the benchmarker except:

- Queue key uses `bexhoma-loading-` prefix:
  `bexhoma-loading-<CONNECTION>-<EXPERIMENT>-<EXPERIMENT_RUN>-<DATA_JOB>` (scoped by
  `EXPERIMENT_RUN` because loading is redone from scratch for every experiment_run — see
  [bexhoma/README.md](https://github.com/Beuth-Erdelt/Benchmark-Experiment-Host-Manager/blob/master/bexhoma/README.md)'s "Chunk-assignment queue" section). Exits with `exit 1` if the queue is
  empty rather than defaulting to a fixed child index, since another pod may already own it.
- There is **no unconditional per-job sync barrier** — only the
  `BEXHOMA_TENANT_BY=container` experiment-level barrier applies.
- When `BEXHOMA_SYNCH_LOAD` is set: after the job counter, also syncs on the round counter
  `bexhoma-loader-podcount-round-<CONFIGURATION>-<EXPERIMENT>` (always initialized by Python;
  only meaningful when the configuration has more than one parallel loader entry — see
  [bexhoma/README.md](https://github.com/Beuth-Erdelt/Benchmark-Experiment-Host-Manager/blob/master/bexhoma/README.md)).
- `BENCHBASE_KEY_AND_THINK` logic is absent (no think-time activation).
- Runs with `--create=$BENCHBASE_CREATE_SCHEMA --load=true --execute=false`.
- `chbenchmark` sets the bench string to `tpcc,chbenchmark` for the Benchbase
  invocation (both sub-benchmarks must be named).

---

## Benchmarker (`Dockerfile_benchmarker`)

Runs `./entrypoint.sh run … --create=false --load=false --execute=true`.

### Environment variables

#### Scaling and parallelism

* `SF`: Scale factor — number of TPC-C warehouses or equivalent dataset size unit. For `ycsb`, 1 is 1,000,000 rows, as for the YCSB tool.
* `BEXHOMA_NUM_PODS`: Number of parallel benchmarker pods.
* `BEXHOMA_CHILD`: Index of the current pod (1-based). Overwritten at runtime by the Redis queue entry.
* `BEXHOMA_RNGSEED`: Random seed. Currently ignored.

#### Target DBMS connection

The following variables are substituted into the selected XML config template via `sed`.

* `BEXHOMA_HOST`: Hostname of the target DBMS.
* `BEXHOMA_PORT`: Port of the target DBMS.
* `BEXHOMA_USER`: Database user.
* `BEXHOMA_PASSWORD`: Database password.
* `BEXHOMA_DATABASE`: Database name.
* `BEXHOMA_SCHEMA`: Schema name. Set automatically in multi-tenant (`schema`) mode; otherwise substituted as-is.
* `BEXHOMA_URL`: JDBC connection URL. Not used directly by the entrypoint script.
* `BEXHOMA_JAR`: JDBC driver jar file name. Not used directly by the entrypoint script.
* `BEXHOMA_JAR_URL`, `BEXHOMA_JAR_SHA256`: a JDBC driver that is not part of the image is downloaded into `profiles/$BENCHBASE_PROFILE/lib` at the start, before the pods synchronise (profile `db2`). Default: empty.
* `BEXHOMA_DRIVER`: JDBC driver class name. Not used directly by the entrypoint script.

#### Bexhoma experiment identity

* `BEXHOMA_DBMS`: DBMS label. When set to `PGBouncer`, the schema query parameter is stripped from the XML config URL before substitution.
* `BEXHOMA_CONFIGURATION`: Configuration name. Echoed to the log.
* `BEXHOMA_CONNECTION`: Bexhoma connection name. Used to address the Redis message queue (`bexhoma-benchmarker-<CONNECTION>-<EXPERIMENT>`).
* `BEXHOMA_EXPERIMENT`: Bexhoma experiment identifier. Used to address the Redis message queue.
* `BEXHOMA_EXPERIMENT_RUN`: Number of the current repetition of the complete experiment.
* `BEXHOMA_CLIENT`: Client index. Echoed to the log.

#### Multi-tenancy

* `BEXHOMA_TENANT_BY`: Tenant isolation strategy — `schema` (derives `BEXHOMA_SCHEMA` from `BEXHOMA_CHILD`), `database` (derives `BEXHOMA_DATABASE` from `BEXHOMA_CHILD`), `container` (enables cross-container sync barrier), or empty for no tenancy.
* `BEXHOMA_TENANT_NUM`: Total number of tenants. Echoed to the log.
* `BEXHOMA_NUM_PODS_TOTAL`: Total pods across all containers in a `container` tenancy run. Used for the experiment-level sync barrier on `bexhoma-benchmarker-podcount-<EXPERIMENT>`.

#### Pod synchronisation

Pods always synchronise before starting: each pod increments the Redis counter
`bexhoma-benchmarker-podcount-<CONNECTION>-<EXPERIMENT>` and waits until all
`BEXHOMA_NUM_PODS` pods are ready. An additional experiment-level barrier on
`bexhoma-benchmarker-podcount-<EXPERIMENT>` is used when `BEXHOMA_TENANT_BY=container`.

* `BEXHOMA_TIME_START`: Optional RFC-3339 timestamp. When non-zero, the pod sleeps until this time before starting.
* `BEXHOMA_TIME_NOW`: Informational timestamp of the planned start, echoed to the log.

#### Benchbase workload parameters

* `BENCHBASE_BENCH`: Benchmark name — see "Supported benchmarks" above.
* `BENCHBASE_PROFILE`: DBMS profile name. Selects the XML config subdirectory (e.g. `postgres`, `mysql`).
* `BENCHBASE_TARGET`: Target throughput in requests per second. `0` is replaced by `unlimited`. Substituted into the XML config.
* `BENCHBASE_TIME`: Benchmark duration in seconds. Substituted into the XML config.
* `BENCHBASE_WARMUP`: Warmup in seconds before the measured `BENCHBASE_TIME` (default `0`). Transactions in the warmup are not part of throughput and latency, but Benchbase counts them in its goodput. Substituted into the XML config.
* `BENCHBASE_TERMINALS`: Number of simulated client terminals (threads). Substituted into the XML config.
* `BENCHBASE_LOADER_THREADS`: Ignored by the benchmarker; the element is removed from the XML config when it is `0` (default).
* `BENCHBASE_BATCHSIZE`: Batch size for grouped query submission. Substituted into the XML config.
* `BENCHBASE_ISOLATION`: Transaction isolation level (e.g. `TRANSACTION_SERIALIZABLE`, `TRANSACTION_READ_COMMITTED`). Substituted into the XML config.
* `BENCHBASE_STATUS_INTERVAL`: When set to a positive integer, passes `--interval-monitor <N>` to Benchbase, logging a status line every N milliseconds. Empty disables interval monitoring.
* `BENCHBASE_NEWCONNPERTXN`: When `true`, a new JDBC connection is opened for every transaction. Substituted into the XML config.
* `BENCHBASE_KEY_AND_THINK`: When `true`, uncomments the pre- and post-execution wait blocks in the XML config (TPC-C key-and-think time).
* `BENCHBASE_YCSB_WORKLOAD`: YCSB workload preset — `a`, `b`, `c`, `d`, `e`, or `f`. Automatically sets `BENCHBASE_YCSB_WEIGHTS` to the standard operation mix for that workload.
* `BENCHBASE_YCSB_WEIGHTS`: Comma-separated operation-type weights for YCSB (read, insert, scan, update, delete, readmodifywrite). Overridden by `BENCHBASE_YCSB_WORKLOAD` when set. Substituted into the XML config.

---

## Generator (`Dockerfile_generator`)

Runs `./entrypoint.sh run … --create=<BENCHBASE_CREATE_SCHEMA> --load=true --execute=false`.

### Environment variables

#### Scaling and parallelism

* `SF`: Scale factor — number of TPC-C warehouses or equivalent dataset size unit. For `ycsb`, 1 is 1,000,000 rows, as for the YCSB tool.
* `BEXHOMA_NUM_PODS`: Number of parallel generator pods.
* `BEXHOMA_CHILD`: Index of the current pod (1-based). Overwritten at runtime by the Redis queue entry.
* `BEXHOMA_RNGSEED`: Random seed. Currently ignored.

#### Target DBMS connection

The following variables are substituted into the selected XML config template via `sed`.

* `BEXHOMA_HOST`: Hostname of the target DBMS.
* `BEXHOMA_PORT`: Port of the target DBMS.
* `BEXHOMA_USER`: Database user.
* `BEXHOMA_PASSWORD`: Database password.
* `BEXHOMA_DATABASE`: Database name.
* `BEXHOMA_SCHEMA`: Schema name. Set automatically in multi-tenant (`schema`) mode; otherwise substituted as-is.
* `BEXHOMA_URL`: JDBC connection URL. Not used directly by the entrypoint script.
* `BEXHOMA_JAR`: JDBC driver jar file name. Not used directly by the entrypoint script.
* `BEXHOMA_JAR_URL`, `BEXHOMA_JAR_SHA256`: a JDBC driver that is not part of the image is downloaded into `profiles/$BENCHBASE_PROFILE/lib` at the start, before the pods synchronise (profile `db2`). Default: empty.
* `BEXHOMA_DRIVER`: JDBC driver class name. Not used directly by the entrypoint script.

#### Bexhoma experiment identity

* `BEXHOMA_DBMS`: DBMS label. When set to `PGBouncer`, the schema query parameter is stripped from the XML config URL before substitution.
* `BEXHOMA_CONFIGURATION`: Configuration name. Echoed to the log.
* `BEXHOMA_CONNECTION`: Bexhoma connection name. Used to address the Redis message queue (`bexhoma-loading-<CONNECTION>-<EXPERIMENT>-<EXPERIMENT_RUN>-<DATA_JOB>`).
* `BEXHOMA_EXPERIMENT`: Bexhoma experiment identifier. Used to address the Redis message queue.
* `BEXHOMA_EXPERIMENT_RUN`: Number of the current repetition of the complete experiment. Also used to address the Redis message queue, since loading is redone from scratch every repetition.
* `BEXHOMA_CLIENT`: Client index. Echoed to the log.

#### Multi-tenancy

* `BEXHOMA_TENANT_BY`: Tenant isolation strategy — `schema` (derives `BEXHOMA_SCHEMA` from `BEXHOMA_CHILD`), `database` (derives `BEXHOMA_DATABASE` from `BEXHOMA_CHILD`), `container` (enables cross-container sync barrier), or empty for no tenancy.
* `BEXHOMA_TENANT_NUM`: Total number of tenants. Echoed to the log.
* `BEXHOMA_NUM_PODS_TOTAL`: Total pods across all containers in a `container` tenancy run. Used for the experiment-level sync barrier on `bexhoma-benchmarker-podcount-<EXPERIMENT>`.

#### Pod synchronisation

An experiment-level sync barrier on `bexhoma-benchmarker-podcount-<EXPERIMENT>` is applied when `BEXHOMA_TENANT_BY=container`.

* `BEXHOMA_TIME_START`: Declared for compatibility; not used by the generator entrypoint script.
* `BEXHOMA_TIME_NOW`: Declared for compatibility; not used by the generator entrypoint script.

#### Benchbase workload parameters

* `BENCHBASE_BENCH`: Benchmark name — see "Supported benchmarks" above.
* `BENCHBASE_PROFILE`: DBMS profile name. Selects the XML config subdirectory (e.g. `postgres`, `mysql`).
* `BENCHBASE_TARGET`: Target throughput. `0` is replaced by `unlimited`. Substituted into the XML config (not meaningful for the load phase).
* `BENCHBASE_TIME`: Benchmark duration in seconds. Substituted into the XML config (not meaningful for the load phase).
* `BENCHBASE_WARMUP`: Warmup in seconds. Substituted into the XML config (not meaningful for the load phase).
* `BENCHBASE_TERMINALS`: Number of simulated client terminals. Substituted into the XML config (not meaningful for the load phase).
* `BENCHBASE_LOADER_THREADS`: Number of loader threads (BenchBase `loaderThreads`), set from `-nlt`. `0` (default) removes the element from the XML config, so BenchBase starts one thread per processor it sees. Each thread loads whole units of the benchmark (for TPC-C one warehouse), so more threads than units have no effect.
* `BENCHBASE_BATCHSIZE`: Batch size for grouped query submission. Substituted into the XML config.
* `BENCHBASE_ISOLATION`: Transaction isolation level. Substituted into the XML config.
* `BENCHBASE_STATUS_INTERVAL`: When set to a positive integer, passes `--interval-monitor <N>` to Benchbase. Empty disables interval monitoring.
* `BENCHBASE_NEWCONNPERTXN`: When `true`, a new JDBC connection is opened for every transaction. Substituted into the XML config.
* `BENCHBASE_CREATE_SCHEMA`: When `true`, Benchbase creates the schema (`--create=true`) before loading data. Set to `false` when the schema is created outside these containers.
* `BENCHBASE_YCSB_WORKLOAD`: YCSB workload preset — `a`, `b`, `c`, `d`, `e`, or `f`. Automatically sets `BENCHBASE_YCSB_WEIGHTS` to the standard operation mix for that workload.
* `BENCHBASE_YCSB_WEIGHTS`: Comma-separated operation-type weights for YCSB (read, insert, scan, update, delete, readmodifywrite). Overridden by `BENCHBASE_YCSB_WORKLOAD` when set. Substituted into the XML config.

---

## XML config template placeholders

All XML templates under `config/` use the following uppercase tokens, which are
replaced by `sed` at container startup:

| Placeholder | Replaced with |
|---|---|
| `BEXHOMA_HOST` | Target DBMS hostname |
| `BEXHOMA_PORT` | Target DBMS port |
| `BEXHOMA_USER` | Database user |
| `BEXHOMA_PASSWORD` | Database password |
| `BEXHOMA_DATABASE` | Database name |
| `BEXHOMA_SCHEMA` | Schema name |
| `BEXHOMA_SF` | Scale factor (`SF`; for `ycsb` times 1000, as Benchbase counts its rows in thousands) |
| `BENCHBASE_TIME` | Benchmark duration in seconds |
| `BENCHBASE_WARMUP` | Warmup in seconds (only templates with `BENCHBASE_TIME`) |
| `BENCHBASE_TARGET` | Target throughput (`unlimited` for `0`) |
| `BENCHBASE_TERMINALS` | Number of client terminals |
| `BENCHBASE_LOADER_THREADS` | Number of loader threads; the whole `<loaderThreads>` element is removed for `0` |
| `BENCHBASE_BATCHSIZE` | Batch size |
| `BENCHBASE_ISOLATION` | Transaction isolation level |
| `BENCHBASE_NEWCONNPERTXN` | New connection per transaction flag |
| `BENCHBASE_YCSB_WEIGHTS` | YCSB operation-type weights |

---

## Key design decisions

| Decision | Reason |
|---|---|
| Flat directory structure | The benchbase folder predates the hammerdb/ycsb subdirectory convention; restructuring was not done to avoid breaking build scripts |
| Benchmarker always synchronises | All parallel pods must start at the same time to measure concurrent throughput correctly |
| Generator has no per-job sync | Data loading is typically single-pod; multi-pod loads are coordinated by the caller, not the container |
| `BENCHBASE_KEY_AND_THINK` toggles XML comments | Benchbase uses commented-out XML blocks for think time; `sed` uncomments them rather than injecting new XML |
| `BENCHBASE_CREATE_SCHEMA` only in generator | Schema creation is a one-time setup step done during loading, never during benchmarking |
| `BEXHOMA_URL`, `BEXHOMA_JAR`, `BEXHOMA_DRIVER` declared but unused | Legacy declarations kept for compatibility; the entrypoint scripts use `BEXHOMA_HOST`/`PORT`/`USER`/`PASSWORD` directly via XML substitution |
| Multi-tenancy via `BEXHOMA_TENANT_BY` | Supports three isolation modes: `schema` (one schema per pod), `database` (one database per pod), `container` (one benchmarker job per tenant, global sync required) |

---

## Style conventions

- **Dockerfiles**: `ENV` declarations use `KEY=value` form; grouped by concern
  under section headers. Both Dockerfiles share the same ENV layout; the only
  differences are `BENCHBASE_KEY_AND_THINK` (benchmarker only) vs
  `BENCHBASE_CREATE_SCHEMA` (generator only).
- **Shell scripts**: Section banners use `#### Title ####`. No commented-out
  dead code.
- **This README**: Single file covering both images; split into two `##` sections with
  identical ENV group structure.
