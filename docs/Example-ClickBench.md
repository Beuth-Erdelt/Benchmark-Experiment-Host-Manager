# Benchmark: ClickBench

ClickBench is an analytical benchmark of ClickHouse: one wide table `hits` (105 columns, 99,997,497 rows
of anonymized web analytics data) and 43 queries on it. Bexhoma runs it with the DBMSBenchmarker, like
TPC-H, TPC-DS and SSB, on ClickHouse, MonetDB, MariaDBCS, PgDuckDB, PostgreSQL and CedarDB.

Each query runs three times in one stream, as upstream. The summary reports run 1 and the hot run
(the smaller of runs 2 and 3). Caches are not dropped before run 1.

Sources:

* Benchmark: ClickBench, <https://github.com/ClickHouse/ClickBench>; the queries and table definitions
  are taken from a fixed commit, see [`experiments/clickbench/README.md`](https://github.com/Beuth-Erdelt/Benchmark-Experiment-Host-Manager/tree/master/experiments/clickbench)
  for the commit and the licences
* Data: <https://datasets.clickhouse.com/hits_compatible/hits.tsv.gz>, downloaded once by the generator
  to the shared data volume (URL and SHA-256 in its log)

**The results are not official benchmark results. The exact performance depends on a collection of parameters.**

## Perform Benchmark

```bash
bexhoma clickbench run -ms 1 -dbms ClickHouse -xrows 1000000
```

Loads the first million rows of `hits` into ClickHouse and runs the 43 queries three times each.

A typical run, as in `scripts/test-docs-clickbench.sh`:

```bash
bexhoma clickbench \
  -dbms ClickHouse \
  -xdt \
  -xqr 1 \
  -xbatch 10000000 \
  -nlp 4 \
  -ms 1 \
  -t 1800 \
  -rc 16 \
  -lc 16 \
  -lr 32Gi \
  -rr 32Gi \
  -rss 100Gi \
  -ks no \
  run
```

This
* loads all rows of `hits` with 4 loading pods in parallel, each its quarter of the rows (`-nlp`), in load commands of at most 10 million rows, each committed on its own (`-xbatch`)
* measures the data transfer volume of each query (`-xdt`)
* runs each query once (`-xqr 1`), so the summary reports run 1 only, no hot run
* runs one DBMS at a time (`-ms`), with a timeout of 1800 s per query (`-t`)
* gives the SUT 16 CPU and 32 GiB RAM (`-rc`, `-lc`, `-rr`, `-lr`), the resources of upstream's reference machine (c6a.4xlarge), with a 100 GiB volume (`-rss`)
* removes the SUT at the end (`-ks no`)

The runs on this page illustrate how the DBMS run ClickBench; they are not set up for a comparison.
MariaDBCS and MonetDB get 128 GiB RAM there, since at 32 GiB they are OOMKilled (MariaDBCS at ClickBench Q18, MonetDB at ClickBench Q29).

## Evaluate Results

At the end of a benchmark you will see a summary like

<details>
<summary>Show <a href="https://github.com/Beuth-Erdelt/Benchmark-Experiment-Host-Manager/blob/master/logs_tests/docs_clickbench_clickhouse_summary.md" target="_blank" rel="noopener">docs_clickbench_clickhouse.log</a></summary>

```markdown
## Show Summary

```

</details>

Besides the sections of the other DBMSBenchmarker workloads (workload, connections, loading, per-query
latencies, errors, warnings and tests), the summary has two sections of ClickBench: `ClickBench Runs [s]`
with the sum and geometric mean of the run times per connection, and `ClickBench Runs per Query [s]`.

## Other DBMS

MonetDB, with 128 GiB RAM:

```bash
bexhoma clickbench -dbms MonetDB -xdt -xqr 1 -xbatch 10000000 -nlp 4 -ms 1 -t 1800 -rc 16 -lc 16 -lr 128Gi -rr 128Gi -rss 150Gi -ks no run
```

<details>
<summary>Show <a href="https://github.com/Beuth-Erdelt/Benchmark-Experiment-Host-Manager/blob/master/logs_tests/docs_clickbench_monetdb_summary.md" target="_blank" rel="noopener">docs_clickbench_monetdb.log</a></summary>

```markdown
## Show Summary

```

</details>

MariaDB ColumnStore, with 128 GiB RAM:

```bash
bexhoma clickbench -dbms MariaDBCS -xdt -xqr 1 -xbatch 10000000 -nlp 4 -ms 1 -t 1800 -rc 16 -lc 16 -lr 128Gi -rr 128Gi -rss 100Gi -ks no run
```

<details>
<summary>Show <a href="https://github.com/Beuth-Erdelt/Benchmark-Experiment-Host-Manager/blob/master/logs_tests/docs_clickbench_mariadbcs_summary.md" target="_blank" rel="noopener">docs_clickbench_mariadbcs.log</a></summary>

```markdown
## Show Summary

```

</details>

PgDuckDB, with statistics after loading (`-xis`) and the server settings upstream derives from 16 vCPU and
32 GiB RAM; `duckdb.force_execution=on` runs the queries in DuckDB's engine:

```bash
bexhoma clickbench -dbms PgDuckDB -xis -xdt -xqr 1 -xbatch 10000000 -nlp 4 -ms 1 -t 1800 -rc 16 -lc 16 -lr 32Gi -rr 32Gi -rss 200Gi -ks no \
  --set deployment[bexhoma-deployment-pg-duck].container[dbms].duckdb.force_execution=on \
  --set deployment[bexhoma-deployment-pg-duck].container[dbms].duckdb.max_memory=8GB \
  --set deployment[bexhoma-deployment-pg-duck].container[dbms].shared_buffers=8GB \
  --set deployment[bexhoma-deployment-pg-duck].container[dbms].effective_cache_size=24GB \
  --set deployment[bexhoma-deployment-pg-duck].container[dbms].max_worker_processes=31 \
  --set deployment[bexhoma-deployment-pg-duck].container[dbms].max_parallel_workers=16 \
  --set deployment[bexhoma-deployment-pg-duck].container[dbms].max_parallel_workers_per_gather=8 \
  --set deployment[bexhoma-deployment-pg-duck].container[dbms].max_parallel_maintenance_workers=8 \
  --set deployment[bexhoma-deployment-pg-duck].container[dbms].work_mem=64MB \
  run
```

<details>
<summary>Show <a href="https://github.com/Beuth-Erdelt/Benchmark-Experiment-Host-Manager/blob/master/logs_tests/docs_clickbench_pgduckdb_summary.md" target="_blank" rel="noopener">docs_clickbench_pgduckdb.log</a></summary>

```markdown
## Show Summary

```

</details>

PostgreSQL as a row-store baseline, with the same server settings:

```bash
bexhoma clickbench -dbms PostgreSQL -xis -xdt -xqr 1 -xbatch 10000000 -nlp 4 -ms 1 -t 1800 -rc 16 -lc 16 -lr 32Gi -rr 32Gi -rss 200Gi -ks no \
  --set deployment[bexhoma-deployment-postgres].container[dbms].shared_buffers=8GB \
  --set deployment[bexhoma-deployment-postgres].container[dbms].effective_cache_size=24GB \
  --set deployment[bexhoma-deployment-postgres].container[dbms].max_worker_processes=31 \
  --set deployment[bexhoma-deployment-postgres].container[dbms].max_parallel_workers=16 \
  --set deployment[bexhoma-deployment-postgres].container[dbms].max_parallel_workers_per_gather=8 \
  --set deployment[bexhoma-deployment-postgres].container[dbms].max_parallel_maintenance_workers=8 \
  --set deployment[bexhoma-deployment-postgres].container[dbms].work_mem=64MB \
  run
```

<details>
<summary>Show <a href="https://github.com/Beuth-Erdelt/Benchmark-Experiment-Host-Manager/blob/master/logs_tests/docs_clickbench_postgresql_summary.md" target="_blank" rel="noopener">docs_clickbench_postgresql.log</a></summary>

```markdown
## Show Summary

```

</details>

## Adjust Parameters

### Command line

| Option | Meaning |
|---|---|
| `-xrows <n>` | load only the first n rows (0: all rows); a subset gets a database volume of its own |
| `-xbatch <n>` | rows per load command of a loading pod, each committed on its own, the same for all DBMS (0: one load command, as upstream) |
| `-xqr <n>` | runs per query (default 3; run 1 and the hot run need 3) |
| `-xaq 1,4,7` | run only these queries (1-based: ClickBench Q0 = 1) |
| `-xii`, `-xis` | indexes and statistics after loading |
| `-xrd` | download the data set again although it exists on the shared data volume |
| `-xdt` | measure the data transfer volume per query |
| `-xve`, `-xse` | print or store EXPLAIN output per query |
| `-xrw <s>` | seconds the benchmarker waits for the DBMS after a broken connection (default 300) |

You maybe want to adjust some of the parameters that are set in the file: `python clickbench.py -h`

```bash
usage: clickbench.py [-h] [-aws] [-db] [-sl] [-ss] [-ks {auto,yes,no}]
                     [-xld {durable,relaxed,unsafe}] [-ar] [-cx CONTEXT]
                     [-e EXPERIMENT] [-m] [-ma] [-mc] [-mm MONITORING_METRICS]
                     [-ms MAX_SUT] [-mse MAX_SUT_EXPERIMENT]
                     [-et EXPERIMENT_TIMEOUT] [-lt LOADING_TIMEOUT]
                     [-lit LOADING_IDLE_TIMEOUT] [-nc NUM_CONFIG]
                     [-ne NUM_QUERY_EXECUTORS] [-nw NUM_WORKER]
                     [-nwr NUM_WORKER_REPLICAS] [-nws NUM_WORKER_SHARDS]
                     [-xddl DDL_PARAMETERS] [-nlp NUM_LOADING_PODS]
                     [-nlt NUM_LOADING_THREADS] [-t TIMEOUT] [-lr LIMIT_RAM]
                     [-lc LIMIT_CPU] [-rr REQUEST_RAM] [-rc REQUEST_CPU]
                     [-rct REQUEST_CPU_TYPE] [-rg REQUEST_GPU]
                     [-rgt REQUEST_GPU_TYPE] [-rst REQUEST_STORAGE_TYPE]
                     [-rss REQUEST_STORAGE_SIZE] [-rsr] [-rsrp]
                     [-rnn [REQUEST_NODE_NAME]] [-rnl [REQUEST_NODE_LOADING]]
                     [-rnb [REQUEST_NODE_BENCHMARKING]]
                     [-rnp [REQUEST_NODE_POOLING]]
                     [-rnw [REQUEST_NODE_WORKER]] [-mtn MULTI_TENANT_NUM]
                     [-mtb MULTI_TENANT_BY] [-mtv] [-rp] [--set SETS]
                     [-dbms [{PostgreSQL,PgDuckDB,CedarDB,MariaDBCS,MonetDB,ClickHouse} ...]]
                     [-xqv {fixed}] [-xrows ROWS] [-xbatch BATCH] [-xdt]
                     [-xqr NUM_RUN] [-xii] [-xis] [-xrd] [-xaq ACTIVE_QUERIES]
                     [-xve] [-xse] [-xrw RECONNECT_WAIT]
                     {run,start,load,empty,summary}

Run the ClickBench queries against a DBMS in Kubernetes. The hits data set is
downloaded once to a shared distributed filesystem and loaded. The 43 queries
run in one stream, each three times (run 1 and the hot run of upstream
ClickBench).

positional arguments:
  {run,start,load,empty,summary}
                        experiment phase: run queries, start SUT only, load
                        data, empty tables, or summarize results

options:
  -h, --help            show this help message and exit
  -aws, --aws           pin components to AWS EKS node groups
  -db, --debug          enable debug logging
  -sl, --skip-loading   skip data loading and start benchmarking immediately
  -ss, --skip-shutdown  keep SUT pods running after the experiment finishes;
                        same as --keep-sut yes
  -ks {auto,yes,no}, --keep-sut {auto,yes,no}
                        keep the SUT of each configuration's last repetition
                        running at the end: auto (default) keeps it in modes
                        load and start and stops it otherwise; yes keeps it,
                        no stops it. A kept SUT that another configuration
                        waits for (-ms/-mse) is stopped
  -xld {durable,relaxed,unsafe}, --load-durability {durable,relaxed,unsafe}
                        durability of the DBMS during the load only
                        (afterwards the configured state of template and --set
                        is restored): durable makes the load crash-safe (e.g.
                        PostgreSQL synchronous_commit/fsync on, MySQL
                        innodb_flush_log_at_trx_commit=1); relaxed (default)
                        commits without flushing and skips checks (e.g.
                        PostgreSQL synchronous_commit=off, MySQL
                        innodb_flush_log_at_trx_commit); unsafe uses the
                        strongest lever of the DBMS (e.g. MySQL redo log off,
                        PostgreSQL fsync=off), a crash during the load can
                        lose data. Runs the scripts durability-<level>.* and
                        restoredurability-<level>.* the DBMS folder has
  -ar, --activate-reset
                        activate configured reset scripts (e.g.
                        CHECKPOINT/VACUUM) when set on a benchmarker entry;
                        off by default
  -cx CONTEXT, --context CONTEXT
                        kubectl context to use (default: current context)
  -e EXPERIMENT, --experiment EXPERIMENT
                        resume an existing experiment by its code
  -m, --monitoring      enable Prometheus monitoring for the SUT
  -ma, --monitoring-app
                        enable application-level metrics collection
  -mc, --monitoring-cluster
                        enable node-level monitoring for the entire cluster
  -mm MONITORING_METRICS, --monitoring-metrics MONITORING_METRICS
                        switch single cluster-wide hardware metrics of
                        cluster.config on or off for this experiment,
                        overriding their 'active' flag, e.g.
                        total_gpu_util=on,total_network_rx=off; needs -m or
                        -mc
  -ms MAX_SUT, --max-sut MAX_SUT
                        maximum number of DBMS configurations to run in
                        parallel cluster-wide (default: no limit)
  -mse MAX_SUT_EXPERIMENT, --max-sut-experiment MAX_SUT_EXPERIMENT
                        maximum number of DBMS configurations in this
                        experiment to run in parallel (default: no limit)
  -et EXPERIMENT_TIMEOUT, --experiment-timeout EXPERIMENT_TIMEOUT
                        maximum wall-clock duration of the experiment in
                        minutes; when exceeded, the experiment is stopped and
                        all its components are removed from the cluster
                        (default: no limit)
  -lt LOADING_TIMEOUT, --loading-timeout LOADING_TIMEOUT
                        maximum loading duration per configuration in minutes;
                        captures diagnostics and removes the experiment when
                        exceeded (default: no limit)
  -lit LOADING_IDLE_TIMEOUT, --loading-idle-timeout LOADING_IDLE_TIMEOUT
                        minutes the SUT and loading pods of a configuration
                        may stay idle (almost no CPU) before its loading is
                        aborted; needs -m or -mc, 0 turns the check off
                        (default: 15)
  -nc NUM_CONFIG, --num-config NUM_CONFIG
                        number of experiment repetitions per configuration
  -ne NUM_QUERY_EXECUTORS, --num-query-executors NUM_QUERY_EXECUTORS
                        comma-separated list of parallel client counts to
                        sweep
  -nw NUM_WORKER, --num-worker NUM_WORKER
                        number of worker nodes for distributed DBMS
  -nwr NUM_WORKER_REPLICAS, --num-worker-replicas NUM_WORKER_REPLICAS
                        number of replicas per worker node
  -nws NUM_WORKER_SHARDS, --num-worker-shards NUM_WORKER_SHARDS
                        number of shards per worker node
  -xddl DDL_PARAMETERS, --ddl-parameter DDL_PARAMETERS
                        DDL parameter KEY=VALUE filled into the schema scripts
                        of every DBMS whose folder declares KEY in ddl-
                        parameters.config (repeatable); a comma list KEY=V1,V2
                        sweeps it, one configuration per value (several swept
                        keys: one per combination)
  -nlp NUM_LOADING_PODS, --num-loading-pods NUM_LOADING_PODS
                        comma-separated list of total loader pod counts
  -nlt NUM_LOADING_THREADS, --num-loading-threads NUM_LOADING_THREADS
                        comma-separated list of total loader threads (split
                        across pods)
  -t TIMEOUT, --timeout TIMEOUT
                        per-query timeout in seconds
  -lr LIMIT_RAM, --limit-ram LIMIT_RAM
                        RAM limit for the SUT and worker pods (e.g. 64Gi; 0 =
                        no limit); comma-separated to sweep several settings
                        (e.g. 32Gi,64Gi), one configuration per entry
  -lc LIMIT_CPU, --limit-cpu LIMIT_CPU
                        CPU limit for the SUT and worker pods (e.g. 4; 0 = no
                        limit); comma-separated to sweep, must then match the
                        length of any other swept resource list
  -rr REQUEST_RAM, --request-ram REQUEST_RAM
                        RAM request for the SUT and worker pods (e.g. 16Gi);
                        comma-separated to sweep several settings (e.g.
                        32Gi,64Gi), one configuration per entry
  -rc REQUEST_CPU, --request-cpu REQUEST_CPU
                        CPU request for the SUT and worker pods (e.g. 4);
                        comma-separated to sweep, must then match the length
                        of any other swept resource list
  -rct REQUEST_CPU_TYPE, --request-cpu-type REQUEST_CPU_TYPE
                        require SUT node to carry label cpu=<value>
  -rg REQUEST_GPU, --request-gpu REQUEST_GPU
                        number of GPUs to request for the SUT pod
  -rgt REQUEST_GPU_TYPE, --request-gpu-type REQUEST_GPU_TYPE
                        require SUT node to carry label gpu=<value>
  -rst REQUEST_STORAGE_TYPE, --request-storage-type REQUEST_STORAGE_TYPE
                        storage class for the SUT persistent volume ('' or
                        unset = ephemeral, 'ramdisk' = in-memory; other values
                        must be declared for the active cluster context, see
                        cluster config 'storage_classes'); comma-separated to
                        sweep the class, one configuration per entry and
                        paired by position with -rc/-lc/-rr/-lr, an empty
                        entry meaning ephemeral
  -rss REQUEST_STORAGE_SIZE, --request-storage-size REQUEST_STORAGE_SIZE
                        size of the SUT persistent volume (e.g. 10Gi)
  -rsr, --request-storage-remove
                        delete any existing PVC for the SUT before starting
  -rsrp, --request-storage-remove-per-repetition
                        delete the PVC of the SUT before every repetition
                        (-nc), so each repetition loads into a fresh volume;
                        implies -rsr
  -rnn [REQUEST_NODE_NAME], --request-node-name [REQUEST_NODE_NAME]
                        pin the SUT pod to this Kubernetes node
  -rnl [REQUEST_NODE_LOADING], --request-node-loading [REQUEST_NODE_LOADING]
                        pin loader pods to this Kubernetes node
  -rnb [REQUEST_NODE_BENCHMARKING], --request-node-benchmarking [REQUEST_NODE_BENCHMARKING]
                        pin benchmarker pods to this Kubernetes node
  -rnp [REQUEST_NODE_POOLING], --request-node-pooling [REQUEST_NODE_POOLING]
                        pin pooling pods to this Kubernetes node
  -rnw [REQUEST_NODE_WORKER], --request-node-worker [REQUEST_NODE_WORKER]
                        pin the worker pods (all StatefulSets of the SUT) to
                        these Kubernetes nodes, joined by '+' and spread
                        evenly (e.g. cl-worker37+cl-worker38+cl-worker39);
                        'sut' stands for the -rnn node; comma-separated to
                        sweep, one configuration per entry and paired by
                        position with -rc/-lc/-rr/-lr/-rst
  -mtn MULTI_TENANT_NUM, --multi-tenant-num MULTI_TENANT_NUM
                        number of tenants for multi-tenant experiments
  -mtb MULTI_TENANT_BY, --multi-tenant-by MULTI_TENANT_BY
                        tenancy granularity: schema, database, or container
  -mtv, --multi-tenant-volume
                        allocate a separate persistent volume per tenant
  -rp, --report         also write a tiered Markdown summary report
                        (report/index.md + detail files) to the result folder
  --set SETS            override a deployment parameter, e.g.
                        deployment[bexhoma-deployment-
                        postgres].container[dbms].max_worker_processes=128;
                        the name in deployment[...] is metadata.name of the
                        Deployment in the DBMS template (PostgreSQL -c
                        key=value, MySQL/MariaDB --key=value, chosen by the
                        template) or an environment variable via
                        ...container[dbms].env.NAME=VALUE; an emptyDir volume
                        of the SUT via
                        deployment[NAME].volume[VOLUME].sizeLimit=64Gi or
                        .medium=Memory (empty: node disk)
  -dbms [{PostgreSQL,PgDuckDB,CedarDB,MariaDBCS,MonetDB,ClickHouse} ...], --dbms [{PostgreSQL,PgDuckDB,CedarDB,MariaDBCS,MonetDB,ClickHouse} ...]
                        one or more DBMS engines to test (default: the DBMS
                        marked default for ClickBench in cluster.config)
  -xqv {fixed}, --xquery-variant {fixed}
                        fixed: the 43 queries with the constants of upstream
                        ClickBench
  -xrows ROWS, --xrows ROWS
                        load only the first N rows of hits, e.g. for tests (0
                        = all 99,997,497 rows); a subset gets a database
                        volume of its own
  -xbatch BATCH, --xbatch BATCH
                        rows per load command of a loading pod, each committed
                        on its own, the same for all DBMS (0 = one load
                        command for all rows, as upstream)
  -xdt, --xdata-transfer
                        also measure data transfer volume per query
  -xqr NUM_RUN, --xnum-query-runs NUM_RUN
                        number of times to run each query (upstream: 3; run 1
                        and the hot run need 3)
  -xii, --xinit-indexes
                        create indexes after loading (DBMS that have an index
                        script)
  -xis, --xinit-statistics
                        collect statistics after loading (e.g. ANALYZE)
  -xrd, --xrecreate-data
                        download the data set again although it exists on the
                        shared data volume; the new files replace the old ones
                        atomically
  -xaq ACTIVE_QUERIES, --xactive-queries ACTIVE_QUERIES
                        comma-separated 1-based query numbers to run, e.g.
                        1,4,7 (all other queries are set inactive; unset = run
                        all 43 queries)
  -xve, --xverbose-explain
                        run and print configured EXPLAIN statements after each
                        benchmark query (requires an 'explain' key in the DBMS
                        connection's JDBC config)
  -xse, --xstore-explain
                        run configured EXPLAIN statements after the first run
                        of each benchmark query and store the result in the
                        protocol (requires an 'explain' key in the DBMS
                        connection's JDBC config)
  -xrw RECONNECT_WAIT, --xreconnect-wait RECONNECT_WAIT
                        seconds the benchmarker waits for the DBMS after a
                        broken connection before it connects again (0: no
                        reconnect)
```

### Files

* Query files and DDL scripts: [`experiments/clickbench/`](https://github.com/Beuth-Erdelt/Benchmark-Experiment-Host-Manager/tree/master/experiments/clickbench)
* Images (generator and loaders): [`images/clickbench/`](https://github.com/Beuth-Erdelt/Benchmark-Experiment-Host-Manager/tree/master/images/clickbench)
* Script lists: `volumes.clickbench` in the cluster config
* Test script with all runs of this page: `scripts/test-docs-clickbench.sh` (`.ps1`)
