# Benchmark: ClickBench

ClickBench is an analytical benchmark of ClickHouse: one wide table `hits` (105 columns, 99,997,497 rows
of anonymized web analytics data) and 43 queries on it. Bexhoma runs it with the DBMSBenchmarker, like
TPC-H, TPC-DS and SSB, on ClickHouse, MonetDB, MariaDBCS, PgDuckDB, PostgreSQL, CedarDB, StarRocks and
StarRocksCluster.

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
  -xqr 3 \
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
* runs each query three times (`-xqr 3`), as upstream, so the summary reports run 1 and the hot run
* runs one DBMS at a time (`-ms`), with a timeout of 1800 s per query (`-t`)
* gives the SUT 16 CPU and 32 GiB RAM (`-rc`, `-lc`, `-rr`, `-lr`), the resources of upstream's reference machine (c6a.4xlarge), with a 100 GiB volume (`-rss`)
* removes the SUT at the end (`-ks no`)

The runs on this page illustrate how the DBMS run ClickBench; they are not set up for a comparison.
The other DBMS run each query once (`-xqr 1`), so their summaries report run 1 only, no hot run.
MariaDBCS and MonetDB get 128 GiB RAM there, since at 32 GiB they are OOMKilled (MariaDBCS at ClickBench Q18, MonetDB at ClickBench Q29).

PostgreSQL and PgDuckDB store `hits` as a PostgreSQL table (row store), which is larger than the 32 GiB RAM.
So nearly every query reads the whole table from disk, and most query times are scan times:
PostgreSQL scans with 8 parallel workers per query, PgDuckDB reads the table through pg_duckdb's PostgreSQL scan.
More accurate testing of these two would need further settings (for example more scan workers,
`max_parallel_workers_per_gather` and `duckdb.max_workers_per_postgres_scan`) or a different file format,
such as Parquet files read by PgDuckDB.

## Evaluate Results

At the end of a benchmark you will see a summary like

<details>
<summary>Show <a href="https://github.com/Beuth-Erdelt/Benchmark-Experiment-Host-Manager/blob/master/logs_tests/docs_clickbench_clickhouse_summary.md" target="_blank" rel="noopener">docs_clickbench_clickhouse.log</a></summary>

```markdown
## Show Summary

### Workload
ClickBench Queries (hits (all rows))
* Type: clickbench
* Duration: 736s 
* Code: 1796580012
* This includes the 43 queries of ClickBench (https://github.com/ClickHouse/ClickBench) on the table hits, with the constants of upstream ClickBench. Each query runs three times: run 1, and the hot run = the smaller of runs 2 and 3.
* This experiment compares run time and resource consumption of the ClickBench queries in different DBMS.
  * Data is the hits table of ClickBench, downloaded by the generator (URL and SHA-256 in its log).
  * Each loading pod sends its rows in load commands of 10,000,000 rows, each committed on its own (-xbatch).
  * ClickBench data is loaded and benchmark is executed.
  * Queries use the constants of upstream ClickBench (-xqv fixed).
  * Each query runs 3 times in one stream (upstream: 3). Run 1 is the first run of a query; the hot run is the smaller of runs 2 and 3. No caches are dropped before run 1.
  * Timeout per query is 1800.
  * Data transfer volume per query is also measured.
  * Load durability is relaxed (-xld; restored after the load).
  * Experiment uses bexhoma version 0.13.5.
  * Experiment is limited to DBMS ['ClickHouse'].
  * Import is handled by 4 processes (pods).
  * Loading is fixed to cl-worker38.
  * Benchmarking is fixed to cl-worker38.
  * SUT is fixed to cl-worker36.
  * Each query is repeated 3 times.
  * Database uses ephemeral storage of size 100Gi.
  * Loading is tested with [1] threads, split into [4] pods.
  * Benchmarking is tested with [1] threads, split into [1] pods.
  * Benchmarking is run as [1] times the number of benchmarking pods.
  * Experiment is run once.
  * Maximum DBMS across the whole cluster is 10.
  * Loading is not checked for idleness: that needs monitoring (-m or -mc).
  * SUT requests 16 CPU and 32Gi RAM. CPU limit is 16. RAM limit is 32Gi.

### Connections
* clickhouse-1-1-1-1-1 uses docker image clickhouse/clickhouse-server:26.8.34.13
  * RAM:2164173156352
  * CPU:INTEL(R) XEON(R) PLATINUM 8570
  * Cores:224
  * host:6.8.0-147-generic
  * node:cl-worker36
  * disk:978190
  * datadisk:49284
  * volume_size:1.8T
  * volume_used:956G
  * cpu_list:0-223
  * requests_cpu:16
  * requests_memory:32Gi
  * limits_cpu:16
  * limits_memory:32Gi
  * resources_total: 16.0 CPU, 32.0 GiB RAM requested in 1 pods
    * sut: 1 x, 16.0 CPU, 32.0 GiB RAM
  * load_durability: relaxed
  * eval_parameters
    * code:1796580012

### Ingestion
* ClickHouse-1: 4 of 4 units ok

### SUT Container Restarts
* bexhoma-sut-clickhouse-1-1796580012-77dcb8865f-ls4qj: 0

### Workflow

#### Actual

* DBMS ClickHouse-1 - Experiment 1 Client 1: clickbench (1 pods)

#### Planned

* DBMS ClickHouse-1 - Experiment 1 Client 1: clickbench (1 pods)

### Loading

#### Per Run

| DBMS           |   experiment_run |   SF |   time_load |   time_preload |   time_generate |   time_ingest |   time_postload |   loading_pods |   threads | tenant_id   | type_tenants   |   num_tenants | vol_tenants   |   Throughput [SF/h] | loading_inherited   |
|:---------------|-----------------:|-----:|------------:|---------------:|----------------:|--------------:|----------------:|---------------:|----------:|:------------|:---------------|--------------:|:--------------|--------------------:|:--------------------|
| ClickHouse-1-1 |                1 |    1 |      471.00 |           3.00 |           11.00 |        235.00 |            2.00 |              4 |         0 |             | None           |             0 | False         |                7.64 | False               |

### Benchmarking

#### Per Connection

| connection           | phase            | job                |   experiment_run |   client |   benchmark_run |   child |   SF |   num_of_queries |   num_of_executions |   time [s] |   Geo Times [s] |   Power@Size [~Q/h] |   Throughput@Size |   tenant_id |
|:---------------------|:-----------------|:-------------------|-----------------:|---------:|----------------:|--------:|-----:|-----------------:|--------------------:|-----------:|----------------:|--------------------:|------------------:|------------:|
| clickhouse-1-1-1-1-1 | clickhouse-1-1-1 | clickhouse-1-1-1-1 |                1 |        1 |               1 |       1 | 1.00 |               43 |                 129 |         34 |            0.08 |            49244.87 |          13658.82 |          -1 |

#### Per Phase

| DBMS             | phase            |   experiment_run |   client |   benchmark_run |   pod_count |   SF |   num_of_queries |   num_of_executions |   time [s] |   Geo Times [s] |   Power@Size [~Q/h] |   Throughput@Size |   tenant_id |
|:-----------------|:-----------------|-----------------:|---------:|----------------:|------------:|-----:|-----------------:|--------------------:|-----------:|----------------:|--------------------:|------------------:|------------:|
| clickhouse-1-1-1 | clickhouse-1-1-1 |                1 |        1 |               1 |           1 | 1.00 |               43 |                 129 |         34 |            0.08 |            49244.87 |          13658.82 |          -1 |

#### Query Completion per Phase

| phase            |   pods | Q1 (ClickBench Q0)   | Q2 (ClickBench Q1)   | Q3 (ClickBench Q2)   | Q4 (ClickBench Q3)   | Q5 (ClickBench Q4)   | Q6 (ClickBench Q5)   | Q7 (ClickBench Q6)   | Q8 (ClickBench Q7)   | Q9 (ClickBench Q8)   | Q10 (ClickBench Q9)   | Q11 (ClickBench Q10)   | Q12 (ClickBench Q11)   | Q13 (ClickBench Q12)   | Q14 (ClickBench Q13)   | Q15 (ClickBench Q14)   | Q16 (ClickBench Q15)   | Q17 (ClickBench Q16)   | Q18 (ClickBench Q17)   | Q19 (ClickBench Q18)   | Q20 (ClickBench Q19)   | Q21 (ClickBench Q20)   | Q22 (ClickBench Q21)   | Q23 (ClickBench Q22)   | Q24 (ClickBench Q23)   | Q25 (ClickBench Q24)   | Q26 (ClickBench Q25)   | Q27 (ClickBench Q26)   | Q28 (ClickBench Q27)   | Q29 (ClickBench Q28)   | Q30 (ClickBench Q29)   | Q31 (ClickBench Q30)   | Q32 (ClickBench Q31)   | Q33 (ClickBench Q32)   | Q34 (ClickBench Q33)   | Q35 (ClickBench Q34)   | Q36 (ClickBench Q35)   | Q37 (ClickBench Q36)   | Q38 (ClickBench Q37)   | Q39 (ClickBench Q38)   | Q40 (ClickBench Q39)   | Q41 (ClickBench Q40)   | Q42 (ClickBench Q41)   | Q43 (ClickBench Q42)   | complete   |
|:-----------------|-------:|:---------------------|:---------------------|:---------------------|:---------------------|:---------------------|:---------------------|:---------------------|:---------------------|:---------------------|:----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------|
| clickhouse-1-1-1 |      1 | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                   | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | yes        |

Pods that completed each query, out of the pods the phase ran (`completed/pods`). Counted per phase, so a failure in one phase does not change another phase's row. `complete` = every pod completed every active query.

### ClickBench Runs [s]

| connection           |   queries run 1 |   run 1 sum [s] |   run 1 geo [s] |   queries hot |   hot sum [s] |   hot geo [s] |
|:---------------------|----------------:|----------------:|----------------:|--------------:|--------------:|--------------:|
| clickhouse-1-1-1-1-1 |              43 |           9.487 |           0.101 |            43 |         6.848 |         0.067 |

Run 1 = first run of each query, hot = smaller of runs 2 and 3 (missing unless both succeeded), as upstream ClickBench. No caches are dropped before run 1. Sum and geometric mean over the queries with a value; `queries` counts them.

### ClickBench Runs per Query [s]

| Queries              |   clickhouse-1-1-1-1-1 run 1 |   clickhouse-1-1-1-1-1 hot |
|:---------------------|-----------------------------:|---------------------------:|
| Q1 (ClickBench Q0)   |                        0.049 |                      0.004 |
| Q2 (ClickBench Q1)   |                        0.007 |                      0.004 |
| Q3 (ClickBench Q2)   |                        0.031 |                      0.019 |
| Q4 (ClickBench Q3)   |                        0.042 |                      0.024 |
| Q5 (ClickBench Q4)   |                        0.209 |                      0.135 |
| Q6 (ClickBench Q5)   |                        0.219 |                      0.170 |
| Q7 (ClickBench Q6)   |                        0.024 |                      0.015 |
| Q8 (ClickBench Q7)   |                        0.017 |                      0.016 |
| Q9 (ClickBench Q8)   |                        0.306 |                      0.248 |
| Q10 (ClickBench Q9)  |                        0.292 |                      0.251 |
| Q11 (ClickBench Q10) |                        0.095 |                      0.085 |
| Q12 (ClickBench Q11) |                        0.096 |                      0.085 |
| Q13 (ClickBench Q12) |                        0.204 |                      0.153 |
| Q14 (ClickBench Q13) |                        0.229 |                      0.209 |
| Q15 (ClickBench Q14) |                        0.181 |                      0.175 |
| Q16 (ClickBench Q15) |                        0.109 |                      0.109 |
| Q17 (ClickBench Q16) |                        0.469 |                      0.356 |
| Q18 (ClickBench Q17) |                        0.174 |                      0.147 |
| Q19 (ClickBench Q18) |                        0.753 |                      0.637 |
| Q20 (ClickBench Q19) |                        0.015 |                      0.005 |
| Q21 (ClickBench Q20) |                        0.494 |                      0.128 |
| Q22 (ClickBench Q21) |                        0.345 |                      0.050 |
| Q23 (ClickBench Q22) |                        0.528 |                      0.200 |
| Q24 (ClickBench Q23) |                        0.258 |                      0.043 |
| Q25 (ClickBench Q24) |                        0.025 |                      0.024 |
| Q26 (ClickBench Q25) |                        0.068 |                      0.068 |
| Q27 (ClickBench Q26) |                        0.025 |                      0.023 |
| Q28 (ClickBench Q27) |                        0.050 |                      0.047 |
| Q29 (ClickBench Q28) |                        0.883 |                      0.635 |
| Q30 (ClickBench Q29) |                        0.029 |                      0.027 |
| Q31 (ClickBench Q30) |                        0.122 |                      0.104 |
| Q32 (ClickBench Q31) |                        0.217 |                      0.128 |
| Q33 (ClickBench Q32) |                        0.715 |                      0.622 |
| Q34 (ClickBench Q33) |                        0.889 |                      0.792 |
| Q35 (ClickBench Q34) |                        0.886 |                      0.740 |
| Q36 (ClickBench Q35) |                        0.229 |                      0.221 |
| Q37 (ClickBench Q36) |                        0.039 |                      0.028 |
| Q38 (ClickBench Q37) |                        0.026 |                      0.019 |
| Q39 (ClickBench Q38) |                        0.022 |                      0.017 |
| Q40 (ClickBench Q39) |                        0.063 |                      0.049 |
| Q41 (ClickBench Q40) |                        0.018 |                      0.014 |
| Q42 (ClickBench Q41) |                        0.016 |                      0.013 |
| Q43 (ClickBench Q42) |                        0.018 |                      0.011 |

### Latency of Timer Execution [ms]
| Queries              |   clickhouse-1-1-1-1-1 |
|:---------------------|-----------------------:|
| Q1 (ClickBench Q0)   |                  19.26 |
| Q2 (ClickBench Q1)   |                   5.67 |
| Q3 (ClickBench Q2)   |                  23.17 |
| Q4 (ClickBench Q3)   |                  29.96 |
| Q5 (ClickBench Q4)   |                 167.90 |
| Q6 (ClickBench Q5)   |                 186.48 |
| Q7 (ClickBench Q6)   |                  19.55 |
| Q8 (ClickBench Q7)   |                  16.58 |
| Q9 (ClickBench Q8)   |                 274.89 |
| Q10 (ClickBench Q9)  |                 276.81 |
| Q11 (ClickBench Q10) |                  91.69 |
| Q12 (ClickBench Q11) |                  92.58 |
| Q13 (ClickBench Q12) |                 187.22 |
| Q14 (ClickBench Q13) |                 215.63 |
| Q15 (ClickBench Q14) |                 179.23 |
| Q16 (ClickBench Q15) |                 109.42 |
| Q17 (ClickBench Q16) |                 437.15 |
| Q18 (ClickBench Q17) |                 158.59 |
| Q19 (ClickBench Q18) |                 679.72 |
| Q20 (ClickBench Q19) |                   9.05 |
| Q21 (ClickBench Q20) |                 252.27 |
| Q22 (ClickBench Q21) |                 148.28 |
| Q23 (ClickBench Q22) |                 311.18 |
| Q24 (ClickBench Q23) |                 115.41 |
| Q25 (ClickBench Q24) |                  24.24 |
| Q26 (ClickBench Q25) |                  68.44 |
| Q27 (ClickBench Q26) |                  25.35 |
| Q28 (ClickBench Q27) |                  48.16 |
| Q29 (ClickBench Q28) |                 745.55 |
| Q30 (ClickBench Q29) |                  28.21 |
| Q31 (ClickBench Q30) |                 110.85 |
| Q32 (ClickBench Q31) |                 158.78 |
| Q33 (ClickBench Q32) |                 662.82 |
| Q34 (ClickBench Q33) |                 918.25 |
| Q35 (ClickBench Q34) |                 801.34 |
| Q36 (ClickBench Q35) |                 224.89 |
| Q37 (ClickBench Q36) |                  31.72 |
| Q38 (ClickBench Q37) |                  21.45 |
| Q39 (ClickBench Q38) |                  19.22 |
| Q40 (ClickBench Q39) |                  54.32 |
| Q41 (ClickBench Q40) |                  16.96 |
| Q42 (ClickBench Q41) |                  15.20 |
| Q43 (ClickBench Q42) |                  14.22 |

### Errors (failed queries)

No errors

### Warnings (result mismatch)

No warnings

### Tests
* TEST passed: Loading measured in this experiment
* TEST passed: Data parameters as requested
* TEST passed: Init scripts without errors
* TEST passed: Loader pods without errors
* TEST passed: Loading completed without failures
* TEST passed: No SUT container restarts
* TEST skipped: SUT data survived container restarts (no restarts)
* TEST passed: SUT pods not replaced
* TEST passed: Host information complete
* TEST passed: Geo Times [s] contains no 0 or NaN
* TEST passed: Power@Size [~Q/h] contains no 0 or NaN
* TEST passed: Throughput@Size contains no 0 or NaN
* TEST passed: No SQL errors
* TEST passed: No SQL warnings
* TEST passed: No reconnects of the benchmarker
* TEST passed: All active queries counted in the totals
* TEST skipped: EXPLAIN captured for every active query (-se/--store-explain not used)
* TEST passed: Workflow as planned
* TEST passed: Results of all benchmarker pods
* TEST passed: Benchmarker pods without errors

Test successful!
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

### Workload
ClickBench Queries (hits (all rows))
* Type: clickbench
* Duration: 3607s 
* Code: 1796580788
* This includes the 43 queries of ClickBench (https://github.com/ClickHouse/ClickBench) on the table hits, with the constants of upstream ClickBench. Each query runs three times: run 1, and the hot run = the smaller of runs 2 and 3.
* This experiment compares run time and resource consumption of the ClickBench queries in different DBMS.
  * Data is the hits table of ClickBench, downloaded by the generator (URL and SHA-256 in its log).
  * Each loading pod sends its rows in load commands of 10,000,000 rows, each committed on its own (-xbatch).
  * ClickBench data is loaded and benchmark is executed.
  * Queries use the constants of upstream ClickBench (-xqv fixed).
  * Each query runs 1 time(s) in one stream (upstream: 3), so only run 1 is reported, no hot run. No caches are dropped before run 1.
  * Timeout per query is 1800.
  * Data transfer volume per query is also measured.
  * Load durability is relaxed (-xld; restored after the load).
  * Experiment uses bexhoma version 0.13.5.
  * Experiment is limited to DBMS ['MonetDB'].
  * Import is handled by 4 processes (pods).
  * Loading is fixed to cl-worker38.
  * Benchmarking is fixed to cl-worker38.
  * SUT is fixed to cl-worker36.
  * Database uses ephemeral storage of size 150Gi.
  * Loading is tested with [1] threads, split into [4] pods.
  * Benchmarking is tested with [1] threads, split into [1] pods.
  * Benchmarking is run as [1] times the number of benchmarking pods.
  * Experiment is run once.
  * Maximum DBMS across the whole cluster is 10.
  * Loading is not checked for idleness: that needs monitoring (-m or -mc).
  * SUT requests 16 CPU and 128Gi RAM. CPU limit is 16. RAM limit is 128Gi.

### Connections
* monetdb-1-1-1-1-1 uses docker image monetdb/monetdb:Dec2025-SP3
  * RAM:2164173156352
  * CPU:INTEL(R) XEON(R) PLATINUM 8570
  * Cores:224
  * host:6.8.0-147-generic
  * node:cl-worker36
  * disk:986585
  * datadisk:47452
  * cpu_list:0-223
  * requests_cpu:16
  * requests_memory:128Gi
  * limits_cpu:16
  * limits_memory:128Gi
  * resources_total: 16.0 CPU, 128.0 GiB RAM requested in 1 pods
    * sut: 1 x, 16.0 CPU, 128.0 GiB RAM
  * load_durability: relaxed
  * eval_parameters
    * code:1796580788

### Ingestion
* MonetDB-1: 4 of 4 units ok

### SUT Container Restarts
* bexhoma-sut-monetdb-1-1796580788-5cf597bf9b-ps27k: 0

### Workflow

#### Actual

* DBMS MonetDB-1 - Experiment 1 Client 1: clickbench (1 pods)

#### Planned

* DBMS MonetDB-1 - Experiment 1 Client 1: clickbench (1 pods)

### Loading

#### Per Run

| DBMS        |   experiment_run |   SF |   time_load |   time_preload |   time_generate |   time_ingest |   time_postload |   loading_pods |   threads | tenant_id   | type_tenants   |   num_tenants | vol_tenants   |   Throughput [SF/h] | loading_inherited   |
|:------------|-----------------:|-----:|------------:|---------------:|----------------:|--------------:|----------------:|---------------:|----------:|:------------|:---------------|--------------:|:--------------|--------------------:|:--------------------|
| MonetDB-1-1 |                1 |    1 |     3065.00 |           3.00 |            3.00 |       2890.00 |            3.00 |              4 |         0 |             | None           |             0 | False         |                1.17 | False               |

### Benchmarking

#### Per Connection

| connection        | phase         | job             |   experiment_run |   client |   benchmark_run |   child |   SF |   num_of_queries |   num_of_executions |   time [s] |   Geo Times [s] |   Power@Size [~Q/h] |   Throughput@Size |   tenant_id |
|:------------------|:--------------|:----------------|-----------------:|---------:|----------------:|--------:|-----:|-----------------:|--------------------:|-----------:|----------------:|--------------------:|------------------:|------------:|
| monetdb-1-1-1-1-1 | monetdb-1-1-1 | monetdb-1-1-1-1 |                1 |        1 |               1 |       1 | 1.00 |               43 |                  43 |        334 |            2.23 |             1615.57 |            463.47 |          -1 |

#### Per Phase

| DBMS          | phase         |   experiment_run |   client |   benchmark_run |   pod_count |   SF |   num_of_queries |   num_of_executions |   time [s] |   Geo Times [s] |   Power@Size [~Q/h] |   Throughput@Size |   tenant_id |
|:--------------|:--------------|-----------------:|---------:|----------------:|------------:|-----:|-----------------:|--------------------:|-----------:|----------------:|--------------------:|------------------:|------------:|
| monetdb-1-1-1 | monetdb-1-1-1 |                1 |        1 |               1 |           1 | 1.00 |               43 |                  43 |        334 |            2.23 |             1615.57 |            463.47 |          -1 |

#### Query Completion per Phase

| phase         |   pods | Q1 (ClickBench Q0)   | Q2 (ClickBench Q1)   | Q3 (ClickBench Q2)   | Q4 (ClickBench Q3)   | Q5 (ClickBench Q4)   | Q6 (ClickBench Q5)   | Q7 (ClickBench Q6)   | Q8 (ClickBench Q7)   | Q9 (ClickBench Q8)   | Q10 (ClickBench Q9)   | Q11 (ClickBench Q10)   | Q12 (ClickBench Q11)   | Q13 (ClickBench Q12)   | Q14 (ClickBench Q13)   | Q15 (ClickBench Q14)   | Q16 (ClickBench Q15)   | Q17 (ClickBench Q16)   | Q18 (ClickBench Q17)   | Q19 (ClickBench Q18)   | Q20 (ClickBench Q19)   | Q21 (ClickBench Q20)   | Q22 (ClickBench Q21)   | Q23 (ClickBench Q22)   | Q24 (ClickBench Q23)   | Q25 (ClickBench Q24)   | Q26 (ClickBench Q25)   | Q27 (ClickBench Q26)   | Q28 (ClickBench Q27)   | Q29 (ClickBench Q28)   | Q30 (ClickBench Q29)   | Q31 (ClickBench Q30)   | Q32 (ClickBench Q31)   | Q33 (ClickBench Q32)   | Q34 (ClickBench Q33)   | Q35 (ClickBench Q34)   | Q36 (ClickBench Q35)   | Q37 (ClickBench Q36)   | Q38 (ClickBench Q37)   | Q39 (ClickBench Q38)   | Q40 (ClickBench Q39)   | Q41 (ClickBench Q40)   | Q42 (ClickBench Q41)   | Q43 (ClickBench Q42)   | complete   |
|:--------------|-------:|:---------------------|:---------------------|:---------------------|:---------------------|:---------------------|:---------------------|:---------------------|:---------------------|:---------------------|:----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------|
| monetdb-1-1-1 |      1 | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                   | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | yes        |

Pods that completed each query, out of the pods the phase ran (`completed/pods`). Counted per phase, so a failure in one phase does not change another phase's row. `complete` = every pod completed every active query.

### ClickBench Runs [s]

| connection        |   queries run 1 |   run 1 sum [s] |   run 1 geo [s] |
|:------------------|----------------:|----------------:|----------------:|
| monetdb-1-1-1-1-1 |              43 |         327.378 |           2.228 |

Run 1 = first run of each query; the queries ran fewer than three times (-xqr), so there is no hot run. No caches are dropped before run 1. Sum and geometric mean over the queries with a value; `queries` counts them.

### ClickBench Runs per Query [s]

| Queries              |   monetdb-1-1-1-1-1 run 1 |
|:---------------------|--------------------------:|
| Q1 (ClickBench Q0)   |                     0.084 |
| Q2 (ClickBench Q1)   |                     0.220 |
| Q3 (ClickBench Q2)   |                     0.232 |
| Q4 (ClickBench Q3)   |                     0.088 |
| Q5 (ClickBench Q4)   |                     7.069 |
| Q6 (ClickBench Q5)   |                     7.397 |
| Q7 (ClickBench Q6)   |                     0.113 |
| Q8 (ClickBench Q7)   |                     0.323 |
| Q9 (ClickBench Q8)   |                     6.213 |
| Q10 (ClickBench Q9)  |                     9.896 |
| Q11 (ClickBench Q10) |                     0.544 |
| Q12 (ClickBench Q11) |                     0.897 |
| Q13 (ClickBench Q12) |                     5.667 |
| Q14 (ClickBench Q13) |                    11.352 |
| Q15 (ClickBench Q14) |                     5.402 |
| Q16 (ClickBench Q15) |                     4.821 |
| Q17 (ClickBench Q16) |                     9.403 |
| Q18 (ClickBench Q17) |                     7.400 |
| Q19 (ClickBench Q18) |                    14.224 |
| Q20 (ClickBench Q19) |                     0.101 |
| Q21 (ClickBench Q20) |                     1.415 |
| Q22 (ClickBench Q21) |                     0.736 |
| Q23 (ClickBench Q22) |                     0.773 |
| Q24 (ClickBench Q23) |                    42.826 |
| Q25 (ClickBench Q24) |                     0.650 |
| Q26 (ClickBench Q25) |                     0.401 |
| Q27 (ClickBench Q26) |                     0.486 |
| Q28 (ClickBench Q27) |                     4.808 |
| Q29 (ClickBench Q28) |                    29.772 |
| Q30 (ClickBench Q29) |                    17.961 |
| Q31 (ClickBench Q30) |                     4.001 |
| Q32 (ClickBench Q31) |                     5.688 |
| Q33 (ClickBench Q32) |                    32.275 |
| Q34 (ClickBench Q33) |                    36.385 |
| Q35 (ClickBench Q34) |                    33.405 |
| Q36 (ClickBench Q35) |                    16.409 |
| Q37 (ClickBench Q36) |                     0.928 |
| Q38 (ClickBench Q37) |                     0.809 |
| Q39 (ClickBench Q38) |                     0.975 |
| Q40 (ClickBench Q39) |                     2.117 |
| Q41 (ClickBench Q40) |                     1.305 |
| Q42 (ClickBench Q41) |                     1.137 |
| Q43 (ClickBench Q42) |                     0.669 |

### Latency of Timer Execution [ms]
| Queries              |   monetdb-1-1-1-1-1 |
|:---------------------|--------------------:|
| Q1 (ClickBench Q0)   |               84.23 |
| Q2 (ClickBench Q1)   |              220.30 |
| Q3 (ClickBench Q2)   |              232.48 |
| Q4 (ClickBench Q3)   |               88.23 |
| Q5 (ClickBench Q4)   |             7069.44 |
| Q6 (ClickBench Q5)   |             7397.46 |
| Q7 (ClickBench Q6)   |              112.68 |
| Q8 (ClickBench Q7)   |              322.85 |
| Q9 (ClickBench Q8)   |             6213.05 |
| Q10 (ClickBench Q9)  |             9895.96 |
| Q11 (ClickBench Q10) |              544.25 |
| Q12 (ClickBench Q11) |              896.52 |
| Q13 (ClickBench Q12) |             5667.34 |
| Q14 (ClickBench Q13) |            11351.72 |
| Q15 (ClickBench Q14) |             5401.75 |
| Q16 (ClickBench Q15) |             4821.27 |
| Q17 (ClickBench Q16) |             9402.97 |
| Q18 (ClickBench Q17) |             7400.02 |
| Q19 (ClickBench Q18) |            14223.85 |
| Q20 (ClickBench Q19) |              100.80 |
| Q21 (ClickBench Q20) |             1414.54 |
| Q22 (ClickBench Q21) |              735.69 |
| Q23 (ClickBench Q22) |              773.06 |
| Q24 (ClickBench Q23) |            42825.74 |
| Q25 (ClickBench Q24) |              649.70 |
| Q26 (ClickBench Q25) |              400.93 |
| Q27 (ClickBench Q26) |              486.27 |
| Q28 (ClickBench Q27) |             4807.78 |
| Q29 (ClickBench Q28) |            29771.79 |
| Q30 (ClickBench Q29) |            17961.18 |
| Q31 (ClickBench Q30) |             4000.56 |
| Q32 (ClickBench Q31) |             5687.97 |
| Q33 (ClickBench Q32) |            32274.74 |
| Q34 (ClickBench Q33) |            36384.90 |
| Q35 (ClickBench Q34) |            33405.06 |
| Q36 (ClickBench Q35) |            16409.28 |
| Q37 (ClickBench Q36) |              928.21 |
| Q38 (ClickBench Q37) |              809.29 |
| Q39 (ClickBench Q38) |              975.04 |
| Q40 (ClickBench Q39) |             2117.31 |
| Q41 (ClickBench Q40) |             1305.43 |
| Q42 (ClickBench Q41) |             1137.23 |
| Q43 (ClickBench Q42) |              668.64 |

### Errors (failed queries)

No errors

### Warnings (result mismatch)

No warnings

### Tests
* TEST passed: Loading measured in this experiment
* TEST passed: Data parameters as requested
* TEST passed: Init scripts without errors
* TEST passed: Loader pods without errors
* TEST passed: Loading completed without failures
* TEST passed: No SUT container restarts
* TEST skipped: SUT data survived container restarts (no restarts)
* TEST passed: SUT pods not replaced
* TEST passed: Host information complete
* TEST passed: Geo Times [s] contains no 0 or NaN
* TEST passed: Power@Size [~Q/h] contains no 0 or NaN
* TEST passed: Throughput@Size contains no 0 or NaN
* TEST passed: No SQL errors
* TEST passed: No SQL warnings
* TEST passed: No reconnects of the benchmarker
* TEST passed: All active queries counted in the totals
* TEST skipped: EXPLAIN captured for every active query (-se/--store-explain not used)
* TEST passed: Workflow as planned
* TEST passed: Results of all benchmarker pods
* TEST passed: Benchmarker pods without errors

Test successful!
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

### Workload
ClickBench Queries (hits (all rows))
* Type: clickbench
* Duration: 3478s 
* Code: 1796584436
* This includes the 43 queries of ClickBench (https://github.com/ClickHouse/ClickBench) on the table hits, with the constants of upstream ClickBench. Each query runs three times: run 1, and the hot run = the smaller of runs 2 and 3.
* This experiment compares run time and resource consumption of the ClickBench queries in different DBMS.
  * Data is the hits table of ClickBench, downloaded by the generator (URL and SHA-256 in its log).
  * Each loading pod sends its rows in load commands of 10,000,000 rows, each committed on its own (-xbatch).
  * ClickBench data is loaded and benchmark is executed.
  * Queries use the constants of upstream ClickBench (-xqv fixed).
  * Each query runs 1 time(s) in one stream (upstream: 3), so only run 1 is reported, no hot run. No caches are dropped before run 1.
  * Timeout per query is 1800.
  * Data transfer volume per query is also measured.
  * Load durability is relaxed (-xld; restored after the load).
  * Experiment uses bexhoma version 0.13.5.
  * Experiment is limited to DBMS ['MariaDBCS'].
  * Import is handled by 4 processes (pods).
  * Loading is fixed to cl-worker38.
  * Benchmarking is fixed to cl-worker38.
  * SUT is fixed to cl-worker36.
  * Database uses ephemeral storage of size 100Gi.
  * Loading is tested with [1] threads, split into [4] pods.
  * Benchmarking is tested with [1] threads, split into [1] pods.
  * Benchmarking is run as [1] times the number of benchmarking pods.
  * Experiment is run once.
  * Maximum DBMS across the whole cluster is 10.
  * Loading is not checked for idleness: that needs monitoring (-m or -mc).
  * SUT requests 16 CPU and 128Gi RAM. CPU limit is 16. RAM limit is 128Gi.

### Connections
* mariadbcs-1-1-1-1-1 uses docker image mariadb:12.3.3
  * RAM:2164173156352
  * CPU:INTEL(R) XEON(R) PLATINUM 8570
  * Cores:224
  * host:6.8.0-147-generic
  * node:cl-worker36
  * disk:948361
  * datadisk:18037
  * cpu_list:0-223
  * args:['--max_connections=1500', '--character-set-server=utf8mb4', '--collation-server=utf8mb4_bin']
  * requests_cpu:16
  * requests_memory:128Gi
  * limits_cpu:16
  * limits_memory:128Gi
  * resources_total: 16.0 CPU, 128.0 GiB RAM requested in 1 pods
    * sut: 1 x, 16.0 CPU, 128.0 GiB RAM
  * load_durability: relaxed
  * eval_parameters
    * code:1796584436

### Ingestion
* MariaDBCS-1: 1 of 1 units ok

### SUT Container Restarts
* bexhoma-sut-mariadbcs-1-1796584436-7ff64fdfcb-kc28g: 0

### Workflow

#### Actual

* DBMS MariaDBCS-1 - Experiment 1 Client 1: clickbench (1 pods)

#### Planned

* DBMS MariaDBCS-1 - Experiment 1 Client 1: clickbench (1 pods)

### Loading

#### Per Run

| DBMS          |   experiment_run |   SF |   time_load |   time_preload |   time_generate |   time_ingest |   time_postload |   loading_pods |   threads | tenant_id   | type_tenants   |   num_tenants | vol_tenants   |   Throughput [SF/h] | loading_inherited   |
|:--------------|-----------------:|-----:|------------:|---------------:|----------------:|--------------:|----------------:|---------------:|----------:|:------------|:---------------|--------------:|:--------------|--------------------:|:--------------------|
| MariaDBCS-1-1 |                1 |    1 |     1838.00 |           4.00 |            0.00 |       1825.00 |            5.00 |              1 |         0 |             | None           |             0 | False         |                1.96 | False               |

### Benchmarking

#### Per Connection

| connection          | phase           | job               |   experiment_run |   client |   benchmark_run |   child |   SF |   num_of_queries |   num_of_executions |   time [s] |   Geo Times [s] |   Power@Size [~Q/h] |   Throughput@Size |   tenant_id |
|:--------------------|:----------------|:------------------|-----------------:|---------:|----------------:|--------:|-----:|-----------------:|--------------------:|-----------:|----------------:|--------------------:|------------------:|------------:|
| mariadbcs-1-1-1-1-1 | mariadbcs-1-1-1 | mariadbcs-1-1-1-1 |                1 |        1 |               1 |       1 | 1.00 |               43 |                  43 |       1403 |            7.68 |              469.39 |            110.33 |          -1 |

#### Per Phase

| DBMS            | phase           |   experiment_run |   client |   benchmark_run |   pod_count |   SF |   num_of_queries |   num_of_executions |   time [s] |   Geo Times [s] |   Power@Size [~Q/h] |   Throughput@Size |   tenant_id |
|:----------------|:----------------|-----------------:|---------:|----------------:|------------:|-----:|-----------------:|--------------------:|-----------:|----------------:|--------------------:|------------------:|------------:|
| mariadbcs-1-1-1 | mariadbcs-1-1-1 |                1 |        1 |               1 |           1 | 1.00 |               43 |                  43 |       1403 |            7.68 |              469.39 |            110.33 |          -1 |

#### Query Completion per Phase

| phase           |   pods | Q1 (ClickBench Q0)   | Q2 (ClickBench Q1)   | Q3 (ClickBench Q2)   | Q4 (ClickBench Q3)   | Q5 (ClickBench Q4)   | Q6 (ClickBench Q5)   | Q7 (ClickBench Q6)   | Q8 (ClickBench Q7)   | Q9 (ClickBench Q8)   | Q10 (ClickBench Q9)   | Q11 (ClickBench Q10)   | Q12 (ClickBench Q11)   | Q13 (ClickBench Q12)   | Q14 (ClickBench Q13)   | Q15 (ClickBench Q14)   | Q16 (ClickBench Q15)   | Q17 (ClickBench Q16)   | Q18 (ClickBench Q17)   | Q19 (ClickBench Q18)   | Q20 (ClickBench Q19)   | Q21 (ClickBench Q20)   | Q22 (ClickBench Q21)   | Q23 (ClickBench Q22)   | Q24 (ClickBench Q23)   | Q25 (ClickBench Q24)   | Q26 (ClickBench Q25)   | Q27 (ClickBench Q26)   | Q28 (ClickBench Q27)   | Q29 (ClickBench Q28)   | Q30 (ClickBench Q29)   | Q31 (ClickBench Q30)   | Q32 (ClickBench Q31)   | Q33 (ClickBench Q32)   | Q34 (ClickBench Q33)   | Q35 (ClickBench Q34)   | Q36 (ClickBench Q35)   | Q37 (ClickBench Q36)   | Q38 (ClickBench Q37)   | Q39 (ClickBench Q38)   | Q40 (ClickBench Q39)   | Q41 (ClickBench Q40)   | Q42 (ClickBench Q41)   | Q43 (ClickBench Q42)   | complete   |
|:----------------|-------:|:---------------------|:---------------------|:---------------------|:---------------------|:---------------------|:---------------------|:---------------------|:---------------------|:---------------------|:----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------|
| mariadbcs-1-1-1 |      1 | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                   | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | yes        |

Pods that completed each query, out of the pods the phase ran (`completed/pods`). Counted per phase, so a failure in one phase does not change another phase's row. `complete` = every pod completed every active query.

### ClickBench Runs [s]

| connection          |   queries run 1 |   run 1 sum [s] |   run 1 geo [s] |
|:--------------------|----------------:|----------------:|----------------:|
| mariadbcs-1-1-1-1-1 |              43 |        1396.966 |           7.669 |

Run 1 = first run of each query; the queries ran fewer than three times (-xqr), so there is no hot run. No caches are dropped before run 1. Sum and geometric mean over the queries with a value; `queries` counts them.

### ClickBench Runs per Query [s]

| Queries              |   mariadbcs-1-1-1-1-1 run 1 |
|:---------------------|----------------------------:|
| Q1 (ClickBench Q0)   |                       0.806 |
| Q2 (ClickBench Q1)   |                       0.258 |
| Q3 (ClickBench Q2)   |                       1.098 |
| Q4 (ClickBench Q3)   |                       0.843 |
| Q5 (ClickBench Q4)   |                       1.892 |
| Q6 (ClickBench Q5)   |                       3.026 |
| Q7 (ClickBench Q6)   |                       0.744 |
| Q8 (ClickBench Q7)   |                       0.383 |
| Q9 (ClickBench Q8)   |                       5.243 |
| Q10 (ClickBench Q9)  |                      21.565 |
| Q11 (ClickBench Q10) |                      12.954 |
| Q12 (ClickBench Q11) |                      13.479 |
| Q13 (ClickBench Q12) |                      79.728 |
| Q14 (ClickBench Q13) |                      83.497 |
| Q15 (ClickBench Q14) |                      83.042 |
| Q16 (ClickBench Q15) |                       3.717 |
| Q17 (ClickBench Q16) |                       7.958 |
| Q18 (ClickBench Q17) |                       5.506 |
| Q19 (ClickBench Q18) |                      19.492 |
| Q20 (ClickBench Q19) |                       0.362 |
| Q21 (ClickBench Q20) |                      23.589 |
| Q22 (ClickBench Q21) |                      58.767 |
| Q23 (ClickBench Q22) |                      59.217 |
| Q24 (ClickBench Q23) |                     145.052 |
| Q25 (ClickBench Q24) |                      80.075 |
| Q26 (ClickBench Q25) |                      84.085 |
| Q27 (ClickBench Q26) |                      76.935 |
| Q28 (ClickBench Q27) |                      20.318 |
| Q29 (ClickBench Q28) |                     203.259 |
| Q30 (ClickBench Q29) |                      60.380 |
| Q31 (ClickBench Q30) |                      83.490 |
| Q32 (ClickBench Q31) |                      84.104 |
| Q33 (ClickBench Q32) |                      20.860 |
| Q34 (ClickBench Q33) |                      12.733 |
| Q35 (ClickBench Q34) |                      23.819 |
| Q36 (ClickBench Q35) |                       5.326 |
| Q37 (ClickBench Q36) |                       1.203 |
| Q38 (ClickBench Q37) |                       5.936 |
| Q39 (ClickBench Q38) |                       0.324 |
| Q40 (ClickBench Q39) |                       0.781 |
| Q41 (ClickBench Q40) |                       0.262 |
| Q42 (ClickBench Q41) |                       0.288 |
| Q43 (ClickBench Q42) |                       0.567 |

### Latency of Timer Execution [ms]
| Queries              |   mariadbcs-1-1-1-1-1 |
|:---------------------|----------------------:|
| Q1 (ClickBench Q0)   |                805.70 |
| Q2 (ClickBench Q1)   |                257.76 |
| Q3 (ClickBench Q2)   |               1098.01 |
| Q4 (ClickBench Q3)   |                842.93 |
| Q5 (ClickBench Q4)   |               1891.90 |
| Q6 (ClickBench Q5)   |               3026.36 |
| Q7 (ClickBench Q6)   |                744.18 |
| Q8 (ClickBench Q7)   |                382.65 |
| Q9 (ClickBench Q8)   |               5243.29 |
| Q10 (ClickBench Q9)  |              21564.98 |
| Q11 (ClickBench Q10) |              12953.86 |
| Q12 (ClickBench Q11) |              13478.78 |
| Q13 (ClickBench Q12) |              79728.42 |
| Q14 (ClickBench Q13) |              83497.37 |
| Q15 (ClickBench Q14) |              83041.62 |
| Q16 (ClickBench Q15) |               3717.22 |
| Q17 (ClickBench Q16) |               7957.91 |
| Q18 (ClickBench Q17) |               5506.00 |
| Q19 (ClickBench Q18) |              19492.13 |
| Q20 (ClickBench Q19) |                361.64 |
| Q21 (ClickBench Q20) |              23588.77 |
| Q22 (ClickBench Q21) |              58767.30 |
| Q23 (ClickBench Q22) |              59217.48 |
| Q24 (ClickBench Q23) |             145052.11 |
| Q25 (ClickBench Q24) |              80074.57 |
| Q26 (ClickBench Q25) |              84085.30 |
| Q27 (ClickBench Q26) |              76934.62 |
| Q28 (ClickBench Q27) |              20317.87 |
| Q29 (ClickBench Q28) |             203259.46 |
| Q30 (ClickBench Q29) |              60380.20 |
| Q31 (ClickBench Q30) |              83489.63 |
| Q32 (ClickBench Q31) |              84104.40 |
| Q33 (ClickBench Q32) |              20859.82 |
| Q34 (ClickBench Q33) |              12732.72 |
| Q35 (ClickBench Q34) |              23819.42 |
| Q36 (ClickBench Q35) |               5326.26 |
| Q37 (ClickBench Q36) |               1203.39 |
| Q38 (ClickBench Q37) |               5936.27 |
| Q39 (ClickBench Q38) |                324.40 |
| Q40 (ClickBench Q39) |                781.10 |
| Q41 (ClickBench Q40) |                262.37 |
| Q42 (ClickBench Q41) |                288.03 |
| Q43 (ClickBench Q42) |                567.34 |

### Errors (failed queries)

No errors

### Warnings (result mismatch)

No warnings

### Tests
* TEST passed: Loading measured in this experiment
* TEST passed: Data parameters as requested
* TEST passed: Init scripts without errors
* TEST passed: Loader pods without errors
* TEST passed: Loading completed without failures
* TEST passed: No SUT container restarts
* TEST skipped: SUT data survived container restarts (no restarts)
* TEST passed: SUT pods not replaced
* TEST passed: Host information complete
* TEST passed: Geo Times [s] contains no 0 or NaN
* TEST passed: Power@Size [~Q/h] contains no 0 or NaN
* TEST passed: Throughput@Size contains no 0 or NaN
* TEST passed: No SQL errors
* TEST passed: No SQL warnings
* TEST passed: No reconnects of the benchmarker
* TEST passed: All active queries counted in the totals
* TEST skipped: EXPLAIN captured for every active query (-se/--store-explain not used)
* TEST passed: Workflow as planned
* TEST passed: Results of all benchmarker pods
* TEST passed: Benchmarker pods without errors

Test successful!
```

</details>

StarRocks, with the number of copies of each tablet left to StarRocks (one on a single node); each batch of
rows is one Stream Load:

```bash
bexhoma clickbench -dbms StarRocks -xdt -xqr 1 -xbatch 10000000 -nlp 4 -ms 1 -t 1800 -rc 16 -lc 16 -lr 32Gi -rr 32Gi -rss 100Gi -ks no run
```

<details>
<summary>Show <a href="https://github.com/Beuth-Erdelt/Benchmark-Experiment-Host-Manager/blob/master/logs_tests/docs_clickbench_starrocks_summary.md" target="_blank" rel="noopener">docs_clickbench_starrocks.log</a></summary>

```markdown
## Show Summary

### Workload
ClickBench Queries (hits (all rows))
* Type: clickbench
* Duration: 728s 
* Code: 1796587954
* This includes the 43 queries of ClickBench (https://github.com/ClickHouse/ClickBench) on the table hits, with the constants of upstream ClickBench. Each query runs three times: run 1, and the hot run = the smaller of runs 2 and 3.
* This experiment compares run time and resource consumption of the ClickBench queries in different DBMS.
  * Data is the hits table of ClickBench, downloaded by the generator (URL and SHA-256 in its log).
  * Each loading pod sends its rows in load commands of 10,000,000 rows, each committed on its own (-xbatch).
  * ClickBench data is loaded and benchmark is executed.
  * Queries use the constants of upstream ClickBench (-xqv fixed).
  * Each query runs 1 time(s) in one stream (upstream: 3), so only run 1 is reported, no hot run. No caches are dropped before run 1.
  * Timeout per query is 1800.
  * Data transfer volume per query is also measured.
  * Load durability is relaxed (-xld; restored after the load).
  * Experiment uses bexhoma version 0.13.5.
  * Experiment is limited to DBMS ['StarRocks'].
  * Import is handled by 4 processes (pods).
  * Loading is fixed to cl-worker38.
  * Benchmarking is fixed to cl-worker38.
  * SUT is fixed to cl-worker36.
  * Database uses ephemeral storage of size 100Gi.
  * Loading is tested with [1] threads, split into [4] pods.
  * Benchmarking is tested with [1] threads, split into [1] pods.
  * Benchmarking is run as [1] times the number of benchmarking pods.
  * Experiment is run once.
  * Maximum DBMS across the whole cluster is 10.
  * Loading is not checked for idleness: that needs monitoring (-m or -mc).
  * SUT requests 16 CPU and 32Gi RAM. CPU limit is 16. RAM limit is 32Gi.

### Connections
* starrocks-1-1-1-1-1 uses docker image starrocks/allin1-ubuntu:4.1.8
  * RAM:2164173156352
  * CPU:INTEL(R) XEON(R) PLATINUM 8570
  * Cores:224
  * host:6.8.0-147-generic
  * node:cl-worker36
  * disk:975898
  * datadisk:45168
  * cpu_list:0-223
  * requests_cpu:16
  * requests_memory:32Gi
  * limits_cpu:16
  * limits_memory:32Gi
  * resources_total: 16.0 CPU, 32.0 GiB RAM requested in 1 pods
    * sut: 1 x, 16.0 CPU, 32.0 GiB RAM
  * load_durability: relaxed
  * eval_parameters
    * code:1796587954

### Ingestion
* StarRocks-1: 4 of 4 units ok

### SUT Container Restarts
* bexhoma-sut-starrocks-1-1796587954-677fcf4cdf-4pffh: 0

### Workflow

#### Actual

* DBMS StarRocks-1 - Experiment 1 Client 1: clickbench (1 pods)

#### Planned

* DBMS StarRocks-1 - Experiment 1 Client 1: clickbench (1 pods)

### Loading

#### Per Run

| DBMS          |   experiment_run |   SF |   time_load |   time_preload |   time_generate |   time_ingest |   time_postload |   loading_pods |   threads | tenant_id   | type_tenants   |   num_tenants | vol_tenants   |   Throughput [SF/h] | loading_inherited   |
|:--------------|-----------------:|-----:|------------:|---------------:|----------------:|--------------:|----------------:|---------------:|----------:|:------------|:---------------|--------------:|:--------------|--------------------:|:--------------------|
| StarRocks-1-1 |                1 |    1 |      397.00 |           2.00 |            3.00 |        220.00 |            2.00 |              4 |         0 |             | None           |             0 | False         |                9.07 | False               |

### Benchmarking

#### Per Connection

| connection          | phase           | job               |   experiment_run |   client |   benchmark_run |   child |   SF |   num_of_queries |   num_of_executions |   time [s] |   Geo Times [s] |   Power@Size [~Q/h] |   Throughput@Size |   tenant_id |
|:--------------------|:----------------|:------------------|-----------------:|---------:|----------------:|--------:|-----:|-----------------:|--------------------:|-----------:|----------------:|--------------------:|------------------:|------------:|
| starrocks-1-1-1-1-1 | starrocks-1-1-1 | starrocks-1-1-1-1 |                1 |        1 |               1 |       1 | 1.00 |               43 |                  43 |         33 |            0.21 |            17632.25 |           4690.91 |          -1 |

#### Per Phase

| DBMS            | phase           |   experiment_run |   client |   benchmark_run |   pod_count |   SF |   num_of_queries |   num_of_executions |   time [s] |   Geo Times [s] |   Power@Size [~Q/h] |   Throughput@Size |   tenant_id |
|:----------------|:----------------|-----------------:|---------:|----------------:|------------:|-----:|-----------------:|--------------------:|-----------:|----------------:|--------------------:|------------------:|------------:|
| starrocks-1-1-1 | starrocks-1-1-1 |                1 |        1 |               1 |           1 | 1.00 |               43 |                  43 |         33 |            0.21 |            17632.25 |           4690.91 |          -1 |

#### Query Completion per Phase

| phase           |   pods | Q1 (ClickBench Q0)   | Q2 (ClickBench Q1)   | Q3 (ClickBench Q2)   | Q4 (ClickBench Q3)   | Q5 (ClickBench Q4)   | Q6 (ClickBench Q5)   | Q7 (ClickBench Q6)   | Q8 (ClickBench Q7)   | Q9 (ClickBench Q8)   | Q10 (ClickBench Q9)   | Q11 (ClickBench Q10)   | Q12 (ClickBench Q11)   | Q13 (ClickBench Q12)   | Q14 (ClickBench Q13)   | Q15 (ClickBench Q14)   | Q16 (ClickBench Q15)   | Q17 (ClickBench Q16)   | Q18 (ClickBench Q17)   | Q19 (ClickBench Q18)   | Q20 (ClickBench Q19)   | Q21 (ClickBench Q20)   | Q22 (ClickBench Q21)   | Q23 (ClickBench Q22)   | Q24 (ClickBench Q23)   | Q25 (ClickBench Q24)   | Q26 (ClickBench Q25)   | Q27 (ClickBench Q26)   | Q28 (ClickBench Q27)   | Q29 (ClickBench Q28)   | Q30 (ClickBench Q29)   | Q31 (ClickBench Q30)   | Q32 (ClickBench Q31)   | Q33 (ClickBench Q32)   | Q34 (ClickBench Q33)   | Q35 (ClickBench Q34)   | Q36 (ClickBench Q35)   | Q37 (ClickBench Q36)   | Q38 (ClickBench Q37)   | Q39 (ClickBench Q38)   | Q40 (ClickBench Q39)   | Q41 (ClickBench Q40)   | Q42 (ClickBench Q41)   | Q43 (ClickBench Q42)   | complete   |
|:----------------|-------:|:---------------------|:---------------------|:---------------------|:---------------------|:---------------------|:---------------------|:---------------------|:---------------------|:---------------------|:----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------|
| starrocks-1-1-1 |      1 | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                   | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | yes        |

Pods that completed each query, out of the pods the phase ran (`completed/pods`). Counted per phase, so a failure in one phase does not change another phase's row. `complete` = every pod completed every active query.

### ClickBench Runs [s]

| connection          |   queries run 1 |   run 1 sum [s] |   run 1 geo [s] |
|:--------------------|----------------:|----------------:|----------------:|
| starrocks-1-1-1-1-1 |              43 |          25.412 |           0.204 |

Run 1 = first run of each query; the queries ran fewer than three times (-xqr), so there is no hot run. No caches are dropped before run 1. Sum and geometric mean over the queries with a value; `queries` counts them.

### ClickBench Runs per Query [s]

| Queries              |   starrocks-1-1-1-1-1 run 1 |
|:---------------------|----------------------------:|
| Q1 (ClickBench Q0)   |                       0.059 |
| Q2 (ClickBench Q1)   |                       0.048 |
| Q3 (ClickBench Q2)   |                       0.060 |
| Q4 (ClickBench Q3)   |                       0.149 |
| Q5 (ClickBench Q4)   |                       0.267 |
| Q6 (ClickBench Q5)   |                       0.640 |
| Q7 (ClickBench Q6)   |                       0.029 |
| Q8 (ClickBench Q7)   |                       0.041 |
| Q9 (ClickBench Q8)   |                       0.291 |
| Q10 (ClickBench Q9)  |                       0.517 |
| Q11 (ClickBench Q10) |                       0.185 |
| Q12 (ClickBench Q11) |                       0.147 |
| Q13 (ClickBench Q12) |                       0.449 |
| Q14 (ClickBench Q13) |                       0.473 |
| Q15 (ClickBench Q14) |                       0.500 |
| Q16 (ClickBench Q15) |                       0.277 |
| Q17 (ClickBench Q16) |                       0.920 |
| Q18 (ClickBench Q17) |                       0.049 |
| Q19 (ClickBench Q18) |                       1.556 |
| Q20 (ClickBench Q19) |                       0.011 |
| Q21 (ClickBench Q20) |                       0.654 |
| Q22 (ClickBench Q21) |                       0.581 |
| Q23 (ClickBench Q22) |                       1.475 |
| Q24 (ClickBench Q23) |                       1.114 |
| Q25 (ClickBench Q24) |                       0.038 |
| Q26 (ClickBench Q25) |                       0.099 |
| Q27 (ClickBench Q26) |                       0.028 |
| Q28 (ClickBench Q27) |                       0.695 |
| Q29 (ClickBench Q28) |                       4.714 |
| Q30 (ClickBench Q29) |                       0.073 |
| Q31 (ClickBench Q30) |                       0.246 |
| Q32 (ClickBench Q31) |                       0.373 |
| Q33 (ClickBench Q32) |                       2.299 |
| Q34 (ClickBench Q33) |                       2.965 |
| Q35 (ClickBench Q34) |                       2.668 |
| Q36 (ClickBench Q35) |                       0.387 |
| Q37 (ClickBench Q36) |                       0.049 |
| Q38 (ClickBench Q37) |                       0.041 |
| Q39 (ClickBench Q38) |                       0.035 |
| Q40 (ClickBench Q39) |                       0.074 |
| Q41 (ClickBench Q40) |                       0.066 |
| Q42 (ClickBench Q41) |                       0.039 |
| Q43 (ClickBench Q42) |                       0.032 |

### Latency of Timer Execution [ms]
| Queries              |   starrocks-1-1-1-1-1 |
|:---------------------|----------------------:|
| Q1 (ClickBench Q0)   |                 59.03 |
| Q2 (ClickBench Q1)   |                 48.19 |
| Q3 (ClickBench Q2)   |                 59.74 |
| Q4 (ClickBench Q3)   |                148.71 |
| Q5 (ClickBench Q4)   |                266.77 |
| Q6 (ClickBench Q5)   |                639.63 |
| Q7 (ClickBench Q6)   |                 29.41 |
| Q8 (ClickBench Q7)   |                 41.22 |
| Q9 (ClickBench Q8)   |                291.10 |
| Q10 (ClickBench Q9)  |                516.53 |
| Q11 (ClickBench Q10) |                184.83 |
| Q12 (ClickBench Q11) |                146.55 |
| Q13 (ClickBench Q12) |                448.70 |
| Q14 (ClickBench Q13) |                472.57 |
| Q15 (ClickBench Q14) |                500.22 |
| Q16 (ClickBench Q15) |                277.34 |
| Q17 (ClickBench Q16) |                920.40 |
| Q18 (ClickBench Q17) |                 49.02 |
| Q19 (ClickBench Q18) |               1556.20 |
| Q20 (ClickBench Q19) |                 11.11 |
| Q21 (ClickBench Q20) |                653.68 |
| Q22 (ClickBench Q21) |                580.87 |
| Q23 (ClickBench Q22) |               1474.74 |
| Q24 (ClickBench Q23) |               1114.09 |
| Q25 (ClickBench Q24) |                 37.64 |
| Q26 (ClickBench Q25) |                 98.69 |
| Q27 (ClickBench Q26) |                 28.40 |
| Q28 (ClickBench Q27) |                695.25 |
| Q29 (ClickBench Q28) |               4713.98 |
| Q30 (ClickBench Q29) |                 73.20 |
| Q31 (ClickBench Q30) |                245.88 |
| Q32 (ClickBench Q31) |                373.46 |
| Q33 (ClickBench Q32) |               2298.60 |
| Q34 (ClickBench Q33) |               2965.00 |
| Q35 (ClickBench Q34) |               2668.12 |
| Q36 (ClickBench Q35) |                386.74 |
| Q37 (ClickBench Q36) |                 49.46 |
| Q38 (ClickBench Q37) |                 40.94 |
| Q39 (ClickBench Q38) |                 34.80 |
| Q40 (ClickBench Q39) |                 73.89 |
| Q41 (ClickBench Q40) |                 65.85 |
| Q42 (ClickBench Q41) |                 38.89 |
| Q43 (ClickBench Q42) |                 32.17 |

### Errors (failed queries)

No errors

### Warnings (result mismatch)

No warnings

### Tests
* TEST passed: Loading measured in this experiment
* TEST passed: Data parameters as requested
* TEST passed: Init scripts without errors
* TEST passed: Loader pods without errors
* TEST passed: Loading completed without failures
* TEST passed: No SUT container restarts
* TEST skipped: SUT data survived container restarts (no restarts)
* TEST passed: SUT pods not replaced
* TEST passed: Host information complete
* TEST passed: Geo Times [s] contains no 0 or NaN
* TEST passed: Power@Size [~Q/h] contains no 0 or NaN
* TEST passed: Throughput@Size contains no 0 or NaN
* TEST passed: No SQL errors
* TEST passed: No SQL warnings
* TEST passed: No reconnects of the benchmarker
* TEST passed: All active queries counted in the totals
* TEST skipped: EXPLAIN captured for every active query (-se/--store-explain not used)
* TEST passed: Workflow as planned
* TEST passed: Results of all benchmarker pods
* TEST passed: Benchmarker pods without errors

Test successful!
```

</details>

StarRocksCluster, with one frontend and three backends (`-nw 3`), each with 16 CPU and 32 GiB RAM, and three
copies of each tablet (default of StarRocks):

```bash
bexhoma clickbench -dbms StarRocksCluster -nw 3 -xdt -xqr 1 -xbatch 10000000 -nlp 4 -ms 1 -t 1800 -rc 16 -lc 16 -lr 32Gi -rr 32Gi -rss 100Gi -ks no run
```

<details>
<summary>Show <a href="https://github.com/Beuth-Erdelt/Benchmark-Experiment-Host-Manager/blob/master/logs_tests/docs_clickbench_starrockscluster_summary.md" target="_blank" rel="noopener">docs_clickbench_starrockscluster.log</a></summary>

```markdown
## Show Summary

### Workload
ClickBench Queries (hits (all rows))
* Type: clickbench
* Duration: 801s 
* Code: 1796588720
* This includes the 43 queries of ClickBench (https://github.com/ClickHouse/ClickBench) on the table hits, with the constants of upstream ClickBench. Each query runs three times: run 1, and the hot run = the smaller of runs 2 and 3.
* This experiment compares run time and resource consumption of the ClickBench queries in different DBMS.
  * Data is the hits table of ClickBench, downloaded by the generator (URL and SHA-256 in its log).
  * Each loading pod sends its rows in load commands of 10,000,000 rows, each committed on its own (-xbatch).
  * ClickBench data is loaded and benchmark is executed.
  * Queries use the constants of upstream ClickBench (-xqv fixed).
  * Each query runs 1 time(s) in one stream (upstream: 3), so only run 1 is reported, no hot run. No caches are dropped before run 1.
  * Timeout per query is 1800.
  * Data transfer volume per query is also measured.
  * Load durability is relaxed (-xld; restored after the load).
  * Experiment uses bexhoma version 0.13.5.
  * Experiment is limited to DBMS ['StarRocksCluster'].
  * Import is handled by 4 processes (pods).
  * Loading is fixed to cl-worker38.
  * Benchmarking is fixed to cl-worker38.
  * SUT is fixed to cl-worker36.
  * Workers are fixed to cl-worker36, cl-worker37, cl-worker29.
  * Database uses ephemeral storage of size 100Gi.
  * Loading is tested with [1] threads, split into [4] pods.
  * Benchmarking is tested with [1] threads, split into [1] pods.
  * Benchmarking is run as [1] times the number of benchmarking pods.
  * Experiment is run once.
  * Maximum DBMS across the whole cluster is 10.
  * Loading is not checked for idleness: that needs monitoring (-m or -mc).
  * Distributed DBMS uses 3 worker nodes, 0 replicas and 0 shards per node.
  * SUT requests 16 CPU and 32Gi RAM. CPU limit is 16. RAM limit is 32Gi.

### Connections
* starrockscluster-1-1-1-1-1 uses docker image starrocks/fe-ubuntu:4.1.8
  * RAM:2164173156352
  * CPU:INTEL(R) XEON(R) PLATINUM 8570
  * Cores:224
  * host:6.8.0-147-generic
  * node:cl-worker36
  * disk:959437
  * cpu_list:0-223
  * requests_cpu:16
  * requests_memory:32Gi
  * limits_cpu:16
  * limits_memory:32Gi
  * fe 0
    * RAM:1081742733312
    * CPU:AMD EPYC 7502 32-Core Processor
    * Cores:128
    * host:6.8.0-146-generic
    * node:cl-worker29
    * disk:1376864
    * datadisk:1
    * cpu_list:0-127
  * worker 0
    * RAM:1081742733312
    * CPU:AMD EPYC 7502 32-Core Processor
    * Cores:128
    * host:6.8.0-146-generic
    * node:cl-worker29
    * disk:1376983
    * datadisk:26595
    * cpu_list:0-127
  * worker 1
    * RAM:1081853997056
    * CPU:Intel(R) Xeon(R) Gold 6438Y+
    * Cores:128
    * host:6.8.0-137-generic
    * node:cl-worker37
    * disk:625353
    * datadisk:27468
    * cpu_list:0-127
  * worker 2
    * RAM:2164173156352
    * CPU:INTEL(R) XEON(R) PLATINUM 8570
    * Cores:224
    * host:6.8.0-147-generic
    * node:cl-worker36
    * disk:960049
    * datadisk:28672
    * cpu_list:0-223
  * resources_total: 49.25 CPU, 100.5 GiB RAM requested in 5 pods
    * fe: 1 x, 1.0 CPU, 4.0 GiB RAM
    * worker: 3 x, 48.0 CPU, 96.0 GiB RAM
    * sut: 1 x, 0.25 CPU, 0.5 GiB RAM
  * load_durability: relaxed
  * eval_parameters
    * code:1796588720
    * BEXHOMA_WORKERS:3

### Ingestion
* StarRocksCluster-1: 4 of 4 units ok

### SUT Container Restarts
* bexhoma-sut-starrockscluster-1-1796588720-57c4b85c55-xhlqd: 0
* bx-fe-src-1-1796588720-0: 0
* bx-w-src-1-1796588720-0: 0
* bx-w-src-1-1796588720-1: 0
* bx-w-src-1-1796588720-2: 0

### Workflow

#### Actual

* DBMS StarRocksCluster-1 - Experiment 1 Client 1: clickbench (1 pods)

#### Planned

* DBMS StarRocksCluster-1 - Experiment 1 Client 1: clickbench (1 pods)

### Loading

#### Per Run

| DBMS                 |   experiment_run |   SF |   time_load |   time_preload |   time_generate |   time_ingest |   time_postload |   loading_pods |   threads | tenant_id   | type_tenants   |   num_tenants | vol_tenants   |   Throughput [SF/h] | loading_inherited   |
|:---------------------|-----------------:|-----:|------------:|---------------:|----------------:|--------------:|----------------:|---------------:|----------:|:------------|:---------------|--------------:|:--------------|--------------------:|:--------------------|
| StarRocksCluster-1-1 |                1 |    1 |      484.00 |           3.00 |            7.00 |        285.00 |            2.00 |              4 |         0 |             | None           |             0 | False         |                7.44 | False               |

### Benchmarking

#### Per Connection

| connection                 | phase                  | job                      |   experiment_run |   client |   benchmark_run |   child |   SF |   num_of_queries |   num_of_executions |   time [s] |   Geo Times [s] |   Power@Size [~Q/h] |   Throughput@Size |   tenant_id |
|:---------------------------|:-----------------------|:-------------------------|-----------------:|---------:|----------------:|--------:|-----:|-----------------:|--------------------:|-----------:|----------------:|--------------------:|------------------:|------------:|
| starrockscluster-1-1-1-1-1 | starrockscluster-1-1-1 | starrockscluster-1-1-1-1 |                1 |        1 |               1 |       1 | 1.00 |               43 |                  43 |         41 |            0.24 |            15150.31 |           3775.61 |          -1 |

#### Per Phase

| DBMS                   | phase                  |   experiment_run |   client |   benchmark_run |   pod_count |   SF |   num_of_queries |   num_of_executions |   time [s] |   Geo Times [s] |   Power@Size [~Q/h] |   Throughput@Size |   tenant_id |
|:-----------------------|:-----------------------|-----------------:|---------:|----------------:|------------:|-----:|-----------------:|--------------------:|-----------:|----------------:|--------------------:|------------------:|------------:|
| starrockscluster-1-1-1 | starrockscluster-1-1-1 |                1 |        1 |               1 |           1 | 1.00 |               43 |                  43 |         41 |            0.24 |            15150.31 |           3775.61 |          -1 |

#### Query Completion per Phase

| phase                  |   pods | Q1 (ClickBench Q0)   | Q2 (ClickBench Q1)   | Q3 (ClickBench Q2)   | Q4 (ClickBench Q3)   | Q5 (ClickBench Q4)   | Q6 (ClickBench Q5)   | Q7 (ClickBench Q6)   | Q8 (ClickBench Q7)   | Q9 (ClickBench Q8)   | Q10 (ClickBench Q9)   | Q11 (ClickBench Q10)   | Q12 (ClickBench Q11)   | Q13 (ClickBench Q12)   | Q14 (ClickBench Q13)   | Q15 (ClickBench Q14)   | Q16 (ClickBench Q15)   | Q17 (ClickBench Q16)   | Q18 (ClickBench Q17)   | Q19 (ClickBench Q18)   | Q20 (ClickBench Q19)   | Q21 (ClickBench Q20)   | Q22 (ClickBench Q21)   | Q23 (ClickBench Q22)   | Q24 (ClickBench Q23)   | Q25 (ClickBench Q24)   | Q26 (ClickBench Q25)   | Q27 (ClickBench Q26)   | Q28 (ClickBench Q27)   | Q29 (ClickBench Q28)   | Q30 (ClickBench Q29)   | Q31 (ClickBench Q30)   | Q32 (ClickBench Q31)   | Q33 (ClickBench Q32)   | Q34 (ClickBench Q33)   | Q35 (ClickBench Q34)   | Q36 (ClickBench Q35)   | Q37 (ClickBench Q36)   | Q38 (ClickBench Q37)   | Q39 (ClickBench Q38)   | Q40 (ClickBench Q39)   | Q41 (ClickBench Q40)   | Q42 (ClickBench Q41)   | Q43 (ClickBench Q42)   | complete   |
|:-----------------------|-------:|:---------------------|:---------------------|:---------------------|:---------------------|:---------------------|:---------------------|:---------------------|:---------------------|:---------------------|:----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------|
| starrockscluster-1-1-1 |      1 | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                   | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | yes        |

Pods that completed each query, out of the pods the phase ran (`completed/pods`). Counted per phase, so a failure in one phase does not change another phase's row. `complete` = every pod completed every active query.

### ClickBench Runs [s]

| connection                 |   queries run 1 |   run 1 sum [s] |   run 1 geo [s] |
|:---------------------------|----------------:|----------------:|----------------:|
| starrockscluster-1-1-1-1-1 |              43 |          21.710 |           0.238 |

Run 1 = first run of each query; the queries ran fewer than three times (-xqr), so there is no hot run. No caches are dropped before run 1. Sum and geometric mean over the queries with a value; `queries` counts them.

### ClickBench Runs per Query [s]

| Queries              |   starrockscluster-1-1-1-1-1 run 1 |
|:---------------------|-----------------------------------:|
| Q1 (ClickBench Q0)   |                              0.124 |
| Q2 (ClickBench Q1)   |                              0.090 |
| Q3 (ClickBench Q2)   |                              0.081 |
| Q4 (ClickBench Q3)   |                              0.108 |
| Q5 (ClickBench Q4)   |                              0.216 |
| Q6 (ClickBench Q5)   |                              0.648 |
| Q7 (ClickBench Q6)   |                              0.046 |
| Q8 (ClickBench Q7)   |                              0.086 |
| Q9 (ClickBench Q8)   |                              0.348 |
| Q10 (ClickBench Q9)  |                              0.481 |
| Q11 (ClickBench Q10) |                              0.203 |
| Q12 (ClickBench Q11) |                              0.228 |
| Q13 (ClickBench Q12) |                              0.704 |
| Q14 (ClickBench Q13) |                              0.497 |
| Q15 (ClickBench Q14) |                              0.517 |
| Q16 (ClickBench Q15) |                              0.233 |
| Q17 (ClickBench Q16) |                              0.602 |
| Q18 (ClickBench Q17) |                              0.092 |
| Q19 (ClickBench Q18) |                              0.893 |
| Q20 (ClickBench Q19) |                              0.021 |
| Q21 (ClickBench Q20) |                              0.604 |
| Q22 (ClickBench Q21) |                              0.344 |
| Q23 (ClickBench Q22) |                              0.770 |
| Q24 (ClickBench Q23) |                              1.068 |
| Q25 (ClickBench Q24) |                              0.061 |
| Q26 (ClickBench Q25) |                              0.104 |
| Q27 (ClickBench Q26) |                              0.056 |
| Q28 (ClickBench Q27) |                              0.482 |
| Q29 (ClickBench Q28) |                              3.575 |
| Q30 (ClickBench Q29) |                              0.122 |
| Q31 (ClickBench Q30) |                              0.398 |
| Q32 (ClickBench Q31) |                              0.417 |
| Q33 (ClickBench Q32) |                              1.953 |
| Q34 (ClickBench Q33) |                              2.438 |
| Q35 (ClickBench Q34) |                              2.305 |
| Q36 (ClickBench Q35) |                              0.229 |
| Q37 (ClickBench Q36) |                              0.081 |
| Q38 (ClickBench Q37) |                              0.081 |
| Q39 (ClickBench Q38) |                              0.071 |
| Q40 (ClickBench Q39) |                              0.153 |
| Q41 (ClickBench Q40) |                              0.066 |
| Q42 (ClickBench Q41) |                              0.058 |
| Q43 (ClickBench Q42) |                              0.054 |

### Latency of Timer Execution [ms]
| Queries              |   starrockscluster-1-1-1-1-1 |
|:---------------------|-----------------------------:|
| Q1 (ClickBench Q0)   |                       123.87 |
| Q2 (ClickBench Q1)   |                        89.62 |
| Q3 (ClickBench Q2)   |                        80.96 |
| Q4 (ClickBench Q3)   |                       108.29 |
| Q5 (ClickBench Q4)   |                       216.49 |
| Q6 (ClickBench Q5)   |                       648.13 |
| Q7 (ClickBench Q6)   |                        46.30 |
| Q8 (ClickBench Q7)   |                        85.85 |
| Q9 (ClickBench Q8)   |                       347.94 |
| Q10 (ClickBench Q9)  |                       481.03 |
| Q11 (ClickBench Q10) |                       202.86 |
| Q12 (ClickBench Q11) |                       227.78 |
| Q13 (ClickBench Q12) |                       703.96 |
| Q14 (ClickBench Q13) |                       497.35 |
| Q15 (ClickBench Q14) |                       517.06 |
| Q16 (ClickBench Q15) |                       232.81 |
| Q17 (ClickBench Q16) |                       601.85 |
| Q18 (ClickBench Q17) |                        92.15 |
| Q19 (ClickBench Q18) |                       893.43 |
| Q20 (ClickBench Q19) |                        21.31 |
| Q21 (ClickBench Q20) |                       603.85 |
| Q22 (ClickBench Q21) |                       344.29 |
| Q23 (ClickBench Q22) |                       769.84 |
| Q24 (ClickBench Q23) |                      1067.68 |
| Q25 (ClickBench Q24) |                        60.93 |
| Q26 (ClickBench Q25) |                       103.76 |
| Q27 (ClickBench Q26) |                        56.42 |
| Q28 (ClickBench Q27) |                       482.28 |
| Q29 (ClickBench Q28) |                      3574.52 |
| Q30 (ClickBench Q29) |                       122.36 |
| Q31 (ClickBench Q30) |                       397.93 |
| Q32 (ClickBench Q31) |                       417.40 |
| Q33 (ClickBench Q32) |                      1953.34 |
| Q34 (ClickBench Q33) |                      2438.49 |
| Q35 (ClickBench Q34) |                      2305.41 |
| Q36 (ClickBench Q35) |                       229.16 |
| Q37 (ClickBench Q36) |                        80.85 |
| Q38 (ClickBench Q37) |                        80.58 |
| Q39 (ClickBench Q38) |                        71.43 |
| Q40 (ClickBench Q39) |                       153.46 |
| Q41 (ClickBench Q40) |                        65.57 |
| Q42 (ClickBench Q41) |                        57.82 |
| Q43 (ClickBench Q42) |                        53.53 |

### Errors (failed queries)

No errors

### Warnings (result mismatch)

No warnings

### Tests
* TEST passed: Loading measured in this experiment
* TEST passed: Data parameters as requested
* TEST passed: Init scripts without errors
* TEST passed: Loader pods without errors
* TEST passed: Loading completed without failures
* TEST passed: No SUT container restarts
* TEST skipped: SUT data survived container restarts (no restarts)
* TEST passed: SUT pods not replaced
* TEST passed: Host information complete
* TEST passed: Geo Times [s] contains no 0 or NaN
* TEST passed: Power@Size [~Q/h] contains no 0 or NaN
* TEST passed: Throughput@Size contains no 0 or NaN
* TEST passed: No SQL errors
* TEST passed: No SQL warnings
* TEST passed: No reconnects of the benchmarker
* TEST passed: All active queries counted in the totals
* TEST skipped: EXPLAIN captured for every active query (-se/--store-explain not used)
* TEST passed: Workflow as planned
* TEST passed: Results of all benchmarker pods
* TEST passed: Benchmarker pods without errors

Test successful!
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

### Workload
ClickBench Queries (hits (all rows))
* Type: clickbench
* Duration: 4572s 
* Code: 1796299339
* This includes the 43 queries of ClickBench (https://github.com/ClickHouse/ClickBench) on the table hits, with the constants of upstream ClickBench. Each query runs three times: run 1, and the hot run = the smaller of runs 2 and 3.
* This experiment compares run time and resource consumption of the ClickBench queries in different DBMS.
  * Data is the hits table of ClickBench, downloaded by the generator (URL and SHA-256 in its log).
  * Each loading pod sends its rows in load commands of 10,000,000 rows, each committed on its own (-xbatch).
  * ClickBench data is loaded and benchmark is executed.
  * Queries use the constants of upstream ClickBench (-xqv fixed).
  * Each query runs 1 time(s) in one stream (upstream: 3), so only run 1 is reported, no hot run. No caches are dropped before run 1.
  * Timeout per query is 1800.
  * Data transfer volume per query is also measured.
  * Import sets statistics recomputation after loading.
  * Load durability is relaxed (-xld; restored after the load).
  * Experiment uses bexhoma version 0.13.4.
  * Experiment is limited to DBMS ['PgDuckDB'].
  * Import is handled by 4 processes (pods).
  * Loading is fixed to cl-worker38.
  * Benchmarking is fixed to cl-worker38.
  * SUT is fixed to cl-worker36.
  * Database uses ephemeral storage of size 200Gi.
  * Loading is tested with [1] threads, split into [4] pods.
  * Benchmarking is tested with [1] threads, split into [1] pods.
  * Benchmarking is run as [1] times the number of benchmarking pods.
  * Experiment is run once.
  * Maximum DBMS across the whole cluster is 10.
  * Loading is not checked for idleness: that needs monitoring (-m or -mc).
  * Deployment parameter overrides: [({'kind': 'deployment', 'workload': 'bexhoma-deployment-pg-duck', 'config': '', 'container': 'dbms', 'param': 'duckdb.force_execution', 'target': 'container'}, 'on'), ({'kind': 'deployment', 'workload': 'bexhoma-deployment-pg-duck', 'config': '', 'container': 'dbms', 'param': 'duckdb.max_memory', 'target': 'container'}, '8GB'), ({'kind': 'deployment', 'workload': 'bexhoma-deployment-pg-duck', 'config': '', 'container': 'dbms', 'param': 'shared_buffers', 'target': 'container'}, '8GB'), ({'kind': 'deployment', 'workload': 'bexhoma-deployment-pg-duck', 'config': '', 'container': 'dbms', 'param': 'effective_cache_size', 'target': 'container'}, '24GB'), ({'kind': 'deployment', 'workload': 'bexhoma-deployment-pg-duck', 'config': '', 'container': 'dbms', 'param': 'max_worker_processes', 'target': 'container'}, '31'), ({'kind': 'deployment', 'workload': 'bexhoma-deployment-pg-duck', 'config': '', 'container': 'dbms', 'param': 'max_parallel_workers', 'target': 'container'}, '16'), ({'kind': 'deployment', 'workload': 'bexhoma-deployment-pg-duck', 'config': '', 'container': 'dbms', 'param': 'max_parallel_workers_per_gather', 'target': 'container'}, '8'), ({'kind': 'deployment', 'workload': 'bexhoma-deployment-pg-duck', 'config': '', 'container': 'dbms', 'param': 'max_parallel_maintenance_workers', 'target': 'container'}, '8'), ({'kind': 'deployment', 'workload': 'bexhoma-deployment-pg-duck', 'config': '', 'container': 'dbms', 'param': 'work_mem', 'target': 'container'}, '64MB')].
  * SUT requests 16 CPU and 32Gi RAM. CPU limit is 16. RAM limit is 32Gi.

### Connections
* pgduckdb-1-1-1-1-1 uses docker image pgduckdb/pgduckdb:18-v1.1.1
  * RAM:2164173156352
  * CPU:INTEL(R) XEON(R) PLATINUM 8570
  * Cores:224
  * host:6.8.0-147-generic
  * node:cl-worker36
  * disk:1237812
  * datadisk:99906
  * volume_size:1.8T
  * volume_used:1.2T
  * cpu_list:0-223
  * args:['-c', 'shared_preload_libraries=pg_duckdb', '-c', 'max_connections=640', '-c', 'max_worker_processes=31', '-c', 'max_parallel_workers=16', '-c', 'max_parallel_workers_per_gather=8', '-c', 'max_parallel_maintenance_workers=8', '-c', 'shared_buffers=8GB', '-c', 'effective_cache_size=24GB', '-c', 'work_mem=64MB', '-c', 'maintenance_work_mem=2GB', '-c', 'autovacuum=off', '-c', 'wal_level=minimal', '-c', 'max_wal_senders=0', '-c', 'max_wal_size=32GB', '-c', 'checkpoint_timeout=1h', '-c', 'checkpoint_completion_target=1.0', '-c', 'lock_timeout=30s', '-c', 'idle_in_transaction_session_timeout=30000', '-c', 'duckdb.force_execution=on', '-c', 'duckdb.max_memory=8GB']
  * requests_cpu:16
  * requests_memory:32Gi
  * limits_cpu:16
  * limits_memory:32Gi
  * resources_total: 16.0 CPU, 32.0 GiB RAM requested in 1 pods
    * sut: 1 x, 16.0 CPU, 32.0 GiB RAM
  * load_durability: relaxed
  * eval_parameters
    * code:1796299339

### Ingestion
* PgDuckDB-1: 4 of 4 units ok

### SUT Container Restarts
* bexhoma-sut-pgduckdb-1-1796299339-fcc54bbb6-gxmk4: 0

### Workflow

#### Actual

* DBMS PgDuckDB-1 - Experiment 1 Client 1: clickbench (1 pods)

#### Planned

* DBMS PgDuckDB-1 - Experiment 1 Client 1: clickbench (1 pods)

### Loading

#### Per Run

| DBMS         |   experiment_run |   SF |   time_load |   time_preload |   time_generate |   time_ingest |   time_postload |   loading_pods |   threads | tenant_id   | type_tenants   |   num_tenants | vol_tenants   |   Throughput [SF/h] | loading_inherited   |
|:-------------|-----------------:|-----:|------------:|---------------:|----------------:|--------------:|----------------:|---------------:|----------:|:------------|:---------------|--------------:|:--------------|--------------------:|:--------------------|
| PgDuckDB-1-1 |                1 |    1 |     1343.00 |           3.00 |            7.00 |        512.00 |          587.00 |              4 |         0 |             | None           |             0 | False         |                2.68 | False               |

### Benchmarking

#### Per Connection

| connection         | phase          | job              |   experiment_run |   client |   benchmark_run |   child |   SF |   num_of_queries |   num_of_executions |   time [s] |   Geo Times [s] |   Power@Size [~Q/h] |   Throughput@Size |   tenant_id |
|:-------------------|:---------------|:-----------------|-----------------:|---------:|----------------:|--------:|-----:|-----------------:|--------------------:|-----------:|----------------:|--------------------:|------------------:|------------:|
| pgduckdb-1-1-1-1-1 | pgduckdb-1-1-1 | pgduckdb-1-1-1-1 |                1 |        1 |               1 |       1 | 1.00 |               43 |                  43 |       2974 |           67.89 |               53.03 |             52.05 |          -1 |

#### Per Phase

| DBMS           | phase          |   experiment_run |   client |   benchmark_run |   pod_count |   SF |   num_of_queries |   num_of_executions |   time [s] |   Geo Times [s] |   Power@Size [~Q/h] |   Throughput@Size |   tenant_id |
|:---------------|:---------------|-----------------:|---------:|----------------:|------------:|-----:|-----------------:|--------------------:|-----------:|----------------:|--------------------:|------------------:|------------:|
| pgduckdb-1-1-1 | pgduckdb-1-1-1 |                1 |        1 |               1 |           1 | 1.00 |               43 |                  43 |       2974 |           67.89 |               53.03 |             52.05 |          -1 |

#### Query Completion per Phase

| phase          |   pods | Q1 (ClickBench Q0)   | Q2 (ClickBench Q1)   | Q3 (ClickBench Q2)   | Q4 (ClickBench Q3)   | Q5 (ClickBench Q4)   | Q6 (ClickBench Q5)   | Q7 (ClickBench Q6)   | Q8 (ClickBench Q7)   | Q9 (ClickBench Q8)   | Q10 (ClickBench Q9)   | Q11 (ClickBench Q10)   | Q12 (ClickBench Q11)   | Q13 (ClickBench Q12)   | Q14 (ClickBench Q13)   | Q15 (ClickBench Q14)   | Q16 (ClickBench Q15)   | Q17 (ClickBench Q16)   | Q18 (ClickBench Q17)   | Q19 (ClickBench Q18)   | Q20 (ClickBench Q19)   | Q21 (ClickBench Q20)   | Q22 (ClickBench Q21)   | Q23 (ClickBench Q22)   | Q24 (ClickBench Q23)   | Q25 (ClickBench Q24)   | Q26 (ClickBench Q25)   | Q27 (ClickBench Q26)   | Q28 (ClickBench Q27)   | Q29 (ClickBench Q28)   | Q30 (ClickBench Q29)   | Q31 (ClickBench Q30)   | Q32 (ClickBench Q31)   | Q33 (ClickBench Q32)   | Q34 (ClickBench Q33)   | Q35 (ClickBench Q34)   | Q36 (ClickBench Q35)   | Q37 (ClickBench Q36)   | Q38 (ClickBench Q37)   | Q39 (ClickBench Q38)   | Q40 (ClickBench Q39)   | Q41 (ClickBench Q40)   | Q42 (ClickBench Q41)   | Q43 (ClickBench Q42)   | complete   |
|:---------------|-------:|:---------------------|:---------------------|:---------------------|:---------------------|:---------------------|:---------------------|:---------------------|:---------------------|:---------------------|:----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------|
| pgduckdb-1-1-1 |      1 | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                   | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | yes        |

Pods that completed each query, out of the pods the phase ran (`completed/pods`). Counted per phase, so a failure in one phase does not change another phase's row. `complete` = every pod completed every active query.

### ClickBench Runs [s]

| connection         |   queries run 1 |   run 1 sum [s] |   run 1 geo [s] |
|:-------------------|----------------:|----------------:|----------------:|
| pgduckdb-1-1-1-1-1 |              43 |        2967.761 |          67.885 |

Run 1 = first run of each query; the queries ran fewer than three times (-xqr), so there is no hot run. No caches are dropped before run 1. Sum and geometric mean over the queries with a value; `queries` counts them.

### ClickBench Runs per Query [s]

| Queries              |   pgduckdb-1-1-1-1-1 run 1 |
|:---------------------|---------------------------:|
| Q1 (ClickBench Q0)   |                     79.417 |
| Q2 (ClickBench Q1)   |                     87.508 |
| Q3 (ClickBench Q2)   |                     84.208 |
| Q4 (ClickBench Q3)   |                     77.765 |
| Q5 (ClickBench Q4)   |                     59.108 |
| Q6 (ClickBench Q5)   |                     65.744 |
| Q7 (ClickBench Q6)   |                     66.232 |
| Q8 (ClickBench Q7)   |                     63.605 |
| Q9 (ClickBench Q8)   |                     65.279 |
| Q10 (ClickBench Q9)  |                     65.729 |
| Q11 (ClickBench Q10) |                     72.374 |
| Q12 (ClickBench Q11) |                     70.896 |
| Q13 (ClickBench Q12) |                     70.258 |
| Q14 (ClickBench Q13) |                     70.014 |
| Q15 (ClickBench Q14) |                     65.733 |
| Q16 (ClickBench Q15) |                     62.530 |
| Q17 (ClickBench Q16) |                     64.795 |
| Q18 (ClickBench Q17) |                     67.088 |
| Q19 (ClickBench Q18) |                     64.654 |
| Q20 (ClickBench Q19) |                     99.415 |
| Q21 (ClickBench Q20) |                    104.058 |
| Q22 (ClickBench Q21) |                     99.622 |
| Q23 (ClickBench Q22) |                     76.739 |
| Q24 (ClickBench Q23) |                     94.613 |
| Q25 (ClickBench Q24) |                     62.443 |
| Q26 (ClickBench Q25) |                     58.031 |
| Q27 (ClickBench Q26) |                     57.547 |
| Q28 (ClickBench Q27) |                     58.036 |
| Q29 (ClickBench Q28) |                     64.592 |
| Q30 (ClickBench Q29) |                     57.689 |
| Q31 (ClickBench Q30) |                     56.866 |
| Q32 (ClickBench Q31) |                     56.490 |
| Q33 (ClickBench Q32) |                     57.572 |
| Q34 (ClickBench Q33) |                     56.414 |
| Q35 (ClickBench Q34) |                     56.865 |
| Q36 (ClickBench Q35) |                     55.769 |
| Q37 (ClickBench Q36) |                     55.657 |
| Q38 (ClickBench Q37) |                     56.164 |
| Q39 (ClickBench Q38) |                     81.947 |
| Q40 (ClickBench Q39) |                     57.001 |
| Q41 (ClickBench Q40) |                     82.007 |
| Q42 (ClickBench Q41) |                     82.460 |
| Q43 (ClickBench Q42) |                     56.828 |

### Latency of Timer Execution [ms]
| Queries              |   pgduckdb-1-1-1-1-1 |
|:---------------------|---------------------:|
| Q1 (ClickBench Q0)   |             79416.68 |
| Q2 (ClickBench Q1)   |             87507.99 |
| Q3 (ClickBench Q2)   |             84208.01 |
| Q4 (ClickBench Q3)   |             77765.00 |
| Q5 (ClickBench Q4)   |             59107.87 |
| Q6 (ClickBench Q5)   |             65744.16 |
| Q7 (ClickBench Q6)   |             66231.98 |
| Q8 (ClickBench Q7)   |             63605.16 |
| Q9 (ClickBench Q8)   |             65279.47 |
| Q10 (ClickBench Q9)  |             65728.83 |
| Q11 (ClickBench Q10) |             72373.90 |
| Q12 (ClickBench Q11) |             70895.75 |
| Q13 (ClickBench Q12) |             70257.60 |
| Q14 (ClickBench Q13) |             70013.54 |
| Q15 (ClickBench Q14) |             65733.09 |
| Q16 (ClickBench Q15) |             62529.97 |
| Q17 (ClickBench Q16) |             64795.26 |
| Q18 (ClickBench Q17) |             67088.15 |
| Q19 (ClickBench Q18) |             64653.82 |
| Q20 (ClickBench Q19) |             99414.98 |
| Q21 (ClickBench Q20) |            104057.86 |
| Q22 (ClickBench Q21) |             99622.23 |
| Q23 (ClickBench Q22) |             76739.41 |
| Q24 (ClickBench Q23) |             94613.23 |
| Q25 (ClickBench Q24) |             62442.66 |
| Q26 (ClickBench Q25) |             58031.30 |
| Q27 (ClickBench Q26) |             57547.08 |
| Q28 (ClickBench Q27) |             58036.16 |
| Q29 (ClickBench Q28) |             64592.11 |
| Q30 (ClickBench Q29) |             57688.77 |
| Q31 (ClickBench Q30) |             56865.70 |
| Q32 (ClickBench Q31) |             56489.60 |
| Q33 (ClickBench Q32) |             57572.36 |
| Q34 (ClickBench Q33) |             56413.67 |
| Q35 (ClickBench Q34) |             56864.60 |
| Q36 (ClickBench Q35) |             55768.67 |
| Q37 (ClickBench Q36) |             55657.28 |
| Q38 (ClickBench Q37) |             56164.33 |
| Q39 (ClickBench Q38) |             81946.54 |
| Q40 (ClickBench Q39) |             57001.28 |
| Q41 (ClickBench Q40) |             82006.50 |
| Q42 (ClickBench Q41) |             82460.41 |
| Q43 (ClickBench Q42) |             56828.42 |

### Errors (failed queries)

No errors

### Warnings (result mismatch)

No warnings

### Tests
* TEST passed: Loading measured in this experiment
* TEST passed: Data parameters as requested
* TEST passed: Init scripts without errors
* TEST passed: Loader pods without errors
* TEST passed: Loading completed without failures
* TEST passed: No SUT container restarts
* TEST skipped: SUT data survived container restarts (no restarts)
* TEST passed: SUT pods not replaced
* TEST passed: Host information complete
* TEST passed: Geo Times [s] contains no 0 or NaN
* TEST passed: Power@Size [~Q/h] contains no 0 or NaN
* TEST passed: Throughput@Size contains no 0 or NaN
* TEST passed: No SQL errors
* TEST passed: No SQL warnings
* TEST passed: No reconnects of the benchmarker
* TEST passed: All active queries counted in the totals
* TEST skipped: EXPLAIN captured for every active query (-se/--store-explain not used)
* TEST passed: Workflow as planned
* TEST passed: Results of all benchmarker pods
* TEST passed: Benchmarker pods without errors

Test successful!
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

### Workload
ClickBench Queries (hits (all rows))
* Type: clickbench
* Duration: 2858s 
* Code: 1796299979
* This includes the 43 queries of ClickBench (https://github.com/ClickHouse/ClickBench) on the table hits, with the constants of upstream ClickBench. Each query runs three times: run 1, and the hot run = the smaller of runs 2 and 3.
* This experiment compares run time and resource consumption of the ClickBench queries in different DBMS.
  * Data is the hits table of ClickBench, downloaded by the generator (URL and SHA-256 in its log).
  * Each loading pod sends its rows in load commands of 10,000,000 rows, each committed on its own (-xbatch).
  * ClickBench data is loaded and benchmark is executed.
  * Queries use the constants of upstream ClickBench (-xqv fixed).
  * Each query runs 1 time(s) in one stream (upstream: 3), so only run 1 is reported, no hot run. No caches are dropped before run 1.
  * Timeout per query is 1800.
  * Data transfer volume per query is also measured.
  * Import sets statistics recomputation after loading.
  * Load durability is relaxed (-xld; restored after the load).
  * Experiment uses bexhoma version 0.13.4.
  * Experiment is limited to DBMS ['PostgreSQL'].
  * Import is handled by 4 processes (pods).
  * Loading is fixed to cl-worker38.
  * Benchmarking is fixed to cl-worker38.
  * SUT is fixed to cl-worker36.
  * Database uses ephemeral storage of size 200Gi.
  * Loading is tested with [1] threads, split into [4] pods.
  * Benchmarking is tested with [1] threads, split into [1] pods.
  * Benchmarking is run as [1] times the number of benchmarking pods.
  * Experiment is run once.
  * Maximum DBMS across the whole cluster is 10.
  * Loading is not checked for idleness: that needs monitoring (-m or -mc).
  * Deployment parameter overrides: [({'kind': 'deployment', 'workload': 'bexhoma-deployment-postgres', 'config': '', 'container': 'dbms', 'param': 'shared_buffers', 'target': 'container'}, '8GB'), ({'kind': 'deployment', 'workload': 'bexhoma-deployment-postgres', 'config': '', 'container': 'dbms', 'param': 'effective_cache_size', 'target': 'container'}, '24GB'), ({'kind': 'deployment', 'workload': 'bexhoma-deployment-postgres', 'config': '', 'container': 'dbms', 'param': 'max_worker_processes', 'target': 'container'}, '31'), ({'kind': 'deployment', 'workload': 'bexhoma-deployment-postgres', 'config': '', 'container': 'dbms', 'param': 'max_parallel_workers', 'target': 'container'}, '16'), ({'kind': 'deployment', 'workload': 'bexhoma-deployment-postgres', 'config': '', 'container': 'dbms', 'param': 'max_parallel_workers_per_gather', 'target': 'container'}, '8'), ({'kind': 'deployment', 'workload': 'bexhoma-deployment-postgres', 'config': '', 'container': 'dbms', 'param': 'max_parallel_maintenance_workers', 'target': 'container'}, '8'), ({'kind': 'deployment', 'workload': 'bexhoma-deployment-postgres', 'config': '', 'container': 'dbms', 'param': 'work_mem', 'target': 'container'}, '64MB')].
  * SUT requests 16 CPU and 32Gi RAM. CPU limit is 16. RAM limit is 32Gi.

### Connections
* postgresql-1-1-1-1-1 uses docker image postgres:18.6
  * RAM:2164173156352
  * CPU:INTEL(R) XEON(R) PLATINUM 8570
  * Cores:224
  * host:6.8.0-147-generic
  * node:cl-worker36
  * disk:1243287
  * datadisk:99899
  * volume_size:1.8T
  * volume_used:1.2T
  * cpu_list:0-223
  * args:['-c', 'max_connections=640', '-c', 'max_worker_processes=31', '-c', 'max_parallel_workers=16', '-c', 'max_parallel_workers_per_gather=8', '-c', 'max_parallel_maintenance_workers=8', '-c', 'shared_buffers=8GB', '-c', 'effective_cache_size=24GB', '-c', 'work_mem=64MB', '-c', 'maintenance_work_mem=2GB', '-c', 'autovacuum=off', '-c', 'wal_level=minimal', '-c', 'max_wal_senders=0', '-c', 'max_wal_size=32GB', '-c', 'checkpoint_timeout=1h', '-c', 'checkpoint_completion_target=1.0', '-c', 'lock_timeout=30s', '-c', 'idle_in_transaction_session_timeout=30000']
  * requests_cpu:16
  * requests_memory:32Gi
  * limits_cpu:16
  * limits_memory:32Gi
  * resources_total: 16.0 CPU, 32.0 GiB RAM requested in 1 pods
    * sut: 1 x, 16.0 CPU, 32.0 GiB RAM
  * load_durability: relaxed
  * eval_parameters
    * code:1796299979

### Ingestion
* PostgreSQL-1: 4 of 4 units ok

### SUT Container Restarts
* bexhoma-sut-postgresql-1-1796299979-7f86b7b55f-x4fvc: 0

### Workflow

#### Actual

* DBMS PostgreSQL-1 - Experiment 1 Client 1: clickbench (1 pods)

#### Planned

* DBMS PostgreSQL-1 - Experiment 1 Client 1: clickbench (1 pods)

### Loading

#### Per Run

| DBMS           |   experiment_run |   SF |   time_load |   time_preload |   time_generate |   time_ingest |   time_postload |   loading_pods |   threads | tenant_id   | type_tenants   |   num_tenants | vol_tenants   |   Throughput [SF/h] | loading_inherited   |
|:---------------|-----------------:|-----:|------------:|---------------:|----------------:|--------------:|----------------:|---------------:|----------:|:------------|:---------------|--------------:|:--------------|--------------------:|:--------------------|
| PostgreSQL-1-1 |                1 |    1 |     1060.00 |           3.00 |            9.00 |        581.00 |          340.00 |              4 |         0 |             | None           |             0 | False         |                3.40 | False               |

### Benchmarking

#### Per Connection

| connection           | phase            | job                |   experiment_run |   client |   benchmark_run |   child |   SF |   num_of_queries |   num_of_executions |   time [s] |   Geo Times [s] |   Power@Size [~Q/h] |   Throughput@Size |   tenant_id |
|:---------------------|:-----------------|:-------------------|-----------------:|---------:|----------------:|--------:|-----:|-----------------:|--------------------:|-----------:|----------------:|--------------------:|------------------:|------------:|
| postgresql-1-1-1-1-1 | postgresql-1-1-1 | postgresql-1-1-1-1 |                1 |        1 |               1 |       1 | 1.00 |               43 |                  43 |       1502 |           29.47 |              122.18 |            103.06 |          -1 |

#### Per Phase

| DBMS             | phase            |   experiment_run |   client |   benchmark_run |   pod_count |   SF |   num_of_queries |   num_of_executions |   time [s] |   Geo Times [s] |   Power@Size [~Q/h] |   Throughput@Size |   tenant_id |
|:-----------------|:-----------------|-----------------:|---------:|----------------:|------------:|-----:|-----------------:|--------------------:|-----------:|----------------:|--------------------:|------------------:|------------:|
| postgresql-1-1-1 | postgresql-1-1-1 |                1 |        1 |               1 |           1 | 1.00 |               43 |                  43 |       1502 |           29.47 |              122.18 |            103.06 |          -1 |

#### Query Completion per Phase

| phase            |   pods | Q1 (ClickBench Q0)   | Q2 (ClickBench Q1)   | Q3 (ClickBench Q2)   | Q4 (ClickBench Q3)   | Q5 (ClickBench Q4)   | Q6 (ClickBench Q5)   | Q7 (ClickBench Q6)   | Q8 (ClickBench Q7)   | Q9 (ClickBench Q8)   | Q10 (ClickBench Q9)   | Q11 (ClickBench Q10)   | Q12 (ClickBench Q11)   | Q13 (ClickBench Q12)   | Q14 (ClickBench Q13)   | Q15 (ClickBench Q14)   | Q16 (ClickBench Q15)   | Q17 (ClickBench Q16)   | Q18 (ClickBench Q17)   | Q19 (ClickBench Q18)   | Q20 (ClickBench Q19)   | Q21 (ClickBench Q20)   | Q22 (ClickBench Q21)   | Q23 (ClickBench Q22)   | Q24 (ClickBench Q23)   | Q25 (ClickBench Q24)   | Q26 (ClickBench Q25)   | Q27 (ClickBench Q26)   | Q28 (ClickBench Q27)   | Q29 (ClickBench Q28)   | Q30 (ClickBench Q29)   | Q31 (ClickBench Q30)   | Q32 (ClickBench Q31)   | Q33 (ClickBench Q32)   | Q34 (ClickBench Q33)   | Q35 (ClickBench Q34)   | Q36 (ClickBench Q35)   | Q37 (ClickBench Q36)   | Q38 (ClickBench Q37)   | Q39 (ClickBench Q38)   | Q40 (ClickBench Q39)   | Q41 (ClickBench Q40)   | Q42 (ClickBench Q41)   | Q43 (ClickBench Q42)   | complete   |
|:-----------------|-------:|:---------------------|:---------------------|:---------------------|:---------------------|:---------------------|:---------------------|:---------------------|:---------------------|:---------------------|:----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------|
| postgresql-1-1-1 |      1 | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                   | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | yes        |

Pods that completed each query, out of the pods the phase ran (`completed/pods`). Counted per phase, so a failure in one phase does not change another phase's row. `complete` = every pod completed every active query.

### ClickBench Runs [s]

| connection           |   queries run 1 |   run 1 sum [s] |   run 1 geo [s] |
|:---------------------|----------------:|----------------:|----------------:|
| postgresql-1-1-1-1-1 |              43 |        1497.811 |          29.465 |

Run 1 = first run of each query; the queries ran fewer than three times (-xqr), so there is no hot run. No caches are dropped before run 1. Sum and geometric mean over the queries with a value; `queries` counts them.

### ClickBench Runs per Query [s]

| Queries              |   postgresql-1-1-1-1-1 run 1 |
|:---------------------|-----------------------------:|
| Q1 (ClickBench Q0)   |                       22.003 |
| Q2 (ClickBench Q1)   |                       22.587 |
| Q3 (ClickBench Q2)   |                       22.252 |
| Q4 (ClickBench Q3)   |                       22.956 |
| Q5 (ClickBench Q4)   |                       33.225 |
| Q6 (ClickBench Q5)   |                       38.881 |
| Q7 (ClickBench Q6)   |                       21.667 |
| Q8 (ClickBench Q7)   |                       21.875 |
| Q9 (ClickBench Q8)   |                       37.574 |
| Q10 (ClickBench Q9)  |                       38.113 |
| Q11 (ClickBench Q10) |                       23.633 |
| Q12 (ClickBench Q11) |                       25.194 |
| Q13 (ClickBench Q12) |                       27.353 |
| Q14 (ClickBench Q13) |                       27.735 |
| Q15 (ClickBench Q14) |                       32.299 |
| Q16 (ClickBench Q15) |                       30.506 |
| Q17 (ClickBench Q16) |                      174.879 |
| Q18 (ClickBench Q17) |                       24.478 |
| Q19 (ClickBench Q18) |                       54.406 |
| Q20 (ClickBench Q19) |                       22.013 |
| Q21 (ClickBench Q20) |                       22.155 |
| Q22 (ClickBench Q21) |                       21.950 |
| Q23 (ClickBench Q22) |                       23.019 |
| Q24 (ClickBench Q23) |                       22.977 |
| Q25 (ClickBench Q24) |                       22.895 |
| Q26 (ClickBench Q25) |                       23.098 |
| Q27 (ClickBench Q26) |                       23.670 |
| Q28 (ClickBench Q27) |                       23.812 |
| Q29 (ClickBench Q28) |                       49.930 |
| Q30 (ClickBench Q29) |                       22.664 |
| Q31 (ClickBench Q30) |                       30.514 |
| Q32 (ClickBench Q31) |                       33.873 |
| Q33 (ClickBench Q32) |                      170.763 |
| Q34 (ClickBench Q33) |                       49.684 |
| Q35 (ClickBench Q34) |                       47.569 |
| Q36 (ClickBench Q35) |                       25.439 |
| Q37 (ClickBench Q36) |                       25.151 |
| Q38 (ClickBench Q37) |                       25.289 |
| Q39 (ClickBench Q38) |                       22.312 |
| Q40 (ClickBench Q39) |                       22.100 |
| Q41 (ClickBench Q40) |                       22.023 |
| Q42 (ClickBench Q41) |                       21.611 |
| Q43 (ClickBench Q42) |                       21.683 |

### Latency of Timer Execution [ms]
| Queries              |   postgresql-1-1-1-1-1 |
|:---------------------|-----------------------:|
| Q1 (ClickBench Q0)   |               22003.39 |
| Q2 (ClickBench Q1)   |               22587.22 |
| Q3 (ClickBench Q2)   |               22252.47 |
| Q4 (ClickBench Q3)   |               22956.44 |
| Q5 (ClickBench Q4)   |               33225.15 |
| Q6 (ClickBench Q5)   |               38881.10 |
| Q7 (ClickBench Q6)   |               21667.44 |
| Q8 (ClickBench Q7)   |               21874.77 |
| Q9 (ClickBench Q8)   |               37574.44 |
| Q10 (ClickBench Q9)  |               38113.19 |
| Q11 (ClickBench Q10) |               23632.62 |
| Q12 (ClickBench Q11) |               25193.99 |
| Q13 (ClickBench Q12) |               27352.81 |
| Q14 (ClickBench Q13) |               27735.06 |
| Q15 (ClickBench Q14) |               32298.91 |
| Q16 (ClickBench Q15) |               30506.10 |
| Q17 (ClickBench Q16) |              174878.98 |
| Q18 (ClickBench Q17) |               24477.81 |
| Q19 (ClickBench Q18) |               54405.52 |
| Q20 (ClickBench Q19) |               22013.19 |
| Q21 (ClickBench Q20) |               22155.19 |
| Q22 (ClickBench Q21) |               21949.52 |
| Q23 (ClickBench Q22) |               23019.08 |
| Q24 (ClickBench Q23) |               22977.26 |
| Q25 (ClickBench Q24) |               22894.94 |
| Q26 (ClickBench Q25) |               23097.57 |
| Q27 (ClickBench Q26) |               23670.29 |
| Q28 (ClickBench Q27) |               23812.29 |
| Q29 (ClickBench Q28) |               49930.32 |
| Q30 (ClickBench Q29) |               22663.99 |
| Q31 (ClickBench Q30) |               30514.10 |
| Q32 (ClickBench Q31) |               33872.86 |
| Q33 (ClickBench Q32) |              170762.66 |
| Q34 (ClickBench Q33) |               49683.78 |
| Q35 (ClickBench Q34) |               47569.42 |
| Q36 (ClickBench Q35) |               25438.51 |
| Q37 (ClickBench Q36) |               25150.68 |
| Q38 (ClickBench Q37) |               25289.42 |
| Q39 (ClickBench Q38) |               22312.27 |
| Q40 (ClickBench Q39) |               22099.63 |
| Q41 (ClickBench Q40) |               22022.65 |
| Q42 (ClickBench Q41) |               21611.10 |
| Q43 (ClickBench Q42) |               21682.88 |

### Errors (failed queries)

No errors

### Warnings (result mismatch)

No warnings

### Tests
* TEST passed: Loading measured in this experiment
* TEST passed: Data parameters as requested
* TEST passed: Init scripts without errors
* TEST passed: Loader pods without errors
* TEST passed: Loading completed without failures
* TEST passed: No SUT container restarts
* TEST skipped: SUT data survived container restarts (no restarts)
* TEST passed: SUT pods not replaced
* TEST passed: Host information complete
* TEST passed: Geo Times [s] contains no 0 or NaN
* TEST passed: Power@Size [~Q/h] contains no 0 or NaN
* TEST passed: Throughput@Size contains no 0 or NaN
* TEST passed: No SQL errors
* TEST passed: No SQL warnings
* TEST passed: No reconnects of the benchmarker
* TEST passed: All active queries counted in the totals
* TEST skipped: EXPLAIN captured for every active query (-se/--store-explain not used)
* TEST passed: Workflow as planned
* TEST passed: Results of all benchmarker pods
* TEST passed: Benchmarker pods without errors

Test successful!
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
                     [-dbms [{PostgreSQL,PgDuckDB,CedarDB,MariaDBCS,MonetDB,ClickHouse,StarRocks,StarRocksCluster} ...]]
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
  -dbms [{PostgreSQL,PgDuckDB,CedarDB,MariaDBCS,MonetDB,ClickHouse,StarRocks,StarRocksCluster} ...], --dbms [{PostgreSQL,PgDuckDB,CedarDB,MariaDBCS,MonetDB,ClickHouse,StarRocks,StarRocksCluster} ...]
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
