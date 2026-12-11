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
* Duration: 731s 
* Code: 1796840189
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
  * Experiment uses bexhoma version 0.13.6.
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
  * disk:1172911
  * datadisk:47661
  * volume_size:1.8T
  * volume_used:1.2T
  * cpu_list:0-223
  * requests_cpu:16
  * requests_memory:32Gi
  * limits_cpu:16
  * limits_memory:32Gi
  * resources_total: 16.0 CPU, 32.0 GiB RAM requested in 1 pods
    * sut: 1 x, 16.0 CPU, 32.0 GiB RAM
  * load_durability: relaxed
  * eval_parameters
    * code:1796840189

### Ingestion
* ClickHouse-1: 4 of 4 units ok

### SUT Container Restarts
* bexhoma-sut-clickhouse-1-1796840189-7bb56cdb87-sl22l: 0

### Workflow

#### Actual

* DBMS ClickHouse-1 - Experiment 1 Client 1: clickbench (1 pods)

#### Planned

* DBMS ClickHouse-1 - Experiment 1 Client 1: clickbench (1 pods)

### Loading

#### Per Run

| DBMS           |   experiment_run |   SF |   time_load |   time_preload |   time_generate |   time_ingest |   time_postload |   loading_pods |   threads | tenant_id   | type_tenants   |   num_tenants | vol_tenants   |   Throughput [SF/h] | loading_inherited   |
|:---------------|-----------------:|-----:|------------:|---------------:|----------------:|--------------:|----------------:|---------------:|----------:|:------------|:---------------|--------------:|:--------------|--------------------:|:--------------------|
| ClickHouse-1-1 |                1 |    1 |      456.00 |           1.00 |            4.00 |        228.00 |            2.00 |              4 |         0 |             | None           |             0 | False         |                7.89 | False               |

### Benchmarking

#### Per Connection

| connection           | phase            | job                |   experiment_run |   client |   benchmark_run |   child |   SF |   num_of_queries |   num_of_executions |   time [s] |   Geo Times [s] |   Power@Size [~Q/h] |   Throughput@Size |   tenant_id |
|:---------------------|:-----------------|:-------------------|-----------------:|---------:|----------------:|--------:|-----:|-----------------:|--------------------:|-----------:|----------------:|--------------------:|------------------:|------------:|
| clickhouse-1-1-1-1-1 | clickhouse-1-1-1 | clickhouse-1-1-1-1 |                1 |        1 |               1 |       1 | 1.00 |               43 |                 129 |         28 |            0.08 |            47858.58 |          16585.71 |          -1 |

#### Per Phase

| DBMS             | phase            |   experiment_run |   client |   benchmark_run |   pod_count |   SF |   num_of_queries |   num_of_executions |   time [s] |   Geo Times [s] |   Power@Size [~Q/h] |   Throughput@Size |   tenant_id |
|:-----------------|:-----------------|-----------------:|---------:|----------------:|------------:|-----:|-----------------:|--------------------:|-----------:|----------------:|--------------------:|------------------:|------------:|
| clickhouse-1-1-1 | clickhouse-1-1-1 |                1 |        1 |               1 |           1 | 1.00 |               43 |                 129 |         28 |            0.08 |            47858.58 |          16585.71 |          -1 |

#### Query Completion per Phase

| phase            |   pods | Q1 (ClickBench Q0)   | Q2 (ClickBench Q1)   | Q3 (ClickBench Q2)   | Q4 (ClickBench Q3)   | Q5 (ClickBench Q4)   | Q6 (ClickBench Q5)   | Q7 (ClickBench Q6)   | Q8 (ClickBench Q7)   | Q9 (ClickBench Q8)   | Q10 (ClickBench Q9)   | Q11 (ClickBench Q10)   | Q12 (ClickBench Q11)   | Q13 (ClickBench Q12)   | Q14 (ClickBench Q13)   | Q15 (ClickBench Q14)   | Q16 (ClickBench Q15)   | Q17 (ClickBench Q16)   | Q18 (ClickBench Q17)   | Q19 (ClickBench Q18)   | Q20 (ClickBench Q19)   | Q21 (ClickBench Q20)   | Q22 (ClickBench Q21)   | Q23 (ClickBench Q22)   | Q24 (ClickBench Q23)   | Q25 (ClickBench Q24)   | Q26 (ClickBench Q25)   | Q27 (ClickBench Q26)   | Q28 (ClickBench Q27)   | Q29 (ClickBench Q28)   | Q30 (ClickBench Q29)   | Q31 (ClickBench Q30)   | Q32 (ClickBench Q31)   | Q33 (ClickBench Q32)   | Q34 (ClickBench Q33)   | Q35 (ClickBench Q34)   | Q36 (ClickBench Q35)   | Q37 (ClickBench Q36)   | Q38 (ClickBench Q37)   | Q39 (ClickBench Q38)   | Q40 (ClickBench Q39)   | Q41 (ClickBench Q40)   | Q42 (ClickBench Q41)   | Q43 (ClickBench Q42)   | complete   |
|:-----------------|-------:|:---------------------|:---------------------|:---------------------|:---------------------|:---------------------|:---------------------|:---------------------|:---------------------|:---------------------|:----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------|
| clickhouse-1-1-1 |      1 | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                   | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | yes        |

Pods that completed each query, out of the pods the phase ran (`completed/pods`). Counted per phase, so a failure in one phase does not change another phase's row. `complete` = every pod completed every active query.

### ClickBench Runs [s]

| connection           |   queries run 1 |   run 1 sum [s] |   run 1 geo [s] |   queries hot |   hot sum [s] |   hot geo [s] |
|:---------------------|----------------:|----------------:|----------------:|--------------:|--------------:|--------------:|
| clickhouse-1-1-1-1-1 |              43 |           9.198 |           0.098 |            43 |         7.323 |         0.070 |

Run 1 = first run of each query, hot = smaller of runs 2 and 3 (missing unless both succeeded), as upstream ClickBench. No caches are dropped before run 1. Sum and geometric mean over the queries with a value; `queries` counts them.

### ClickBench Runs per Query [s]

| Queries              |   clickhouse-1-1-1-1-1 run 1 |   clickhouse-1-1-1-1-1 hot |
|:---------------------|-----------------------------:|---------------------------:|
| Q1 (ClickBench Q0)   |                        0.058 |                      0.005 |
| Q2 (ClickBench Q1)   |                        0.006 |                      0.003 |
| Q3 (ClickBench Q2)   |                        0.034 |                      0.020 |
| Q4 (ClickBench Q3)   |                        0.042 |                      0.022 |
| Q5 (ClickBench Q4)   |                        0.214 |                      0.145 |
| Q6 (ClickBench Q5)   |                        0.204 |                      0.152 |
| Q7 (ClickBench Q6)   |                        0.019 |                      0.013 |
| Q8 (ClickBench Q7)   |                        0.016 |                      0.014 |
| Q9 (ClickBench Q8)   |                        0.250 |                      0.227 |
| Q10 (ClickBench Q9)  |                        0.318 |                      0.292 |
| Q11 (ClickBench Q10) |                        0.101 |                      0.086 |
| Q12 (ClickBench Q11) |                        0.192 |                      0.089 |
| Q13 (ClickBench Q12) |                        0.175 |                      0.155 |
| Q14 (ClickBench Q13) |                        0.222 |                      0.214 |
| Q15 (ClickBench Q14) |                        0.187 |                      0.210 |
| Q16 (ClickBench Q15) |                        0.136 |                      0.124 |
| Q17 (ClickBench Q16) |                        0.462 |                      0.419 |
| Q18 (ClickBench Q17) |                        0.165 |                      0.158 |
| Q19 (ClickBench Q18) |                        0.751 |                      0.657 |
| Q20 (ClickBench Q19) |                        0.017 |                      0.005 |
| Q21 (ClickBench Q20) |                        0.293 |                      0.144 |
| Q22 (ClickBench Q21) |                        0.356 |                      0.050 |
| Q23 (ClickBench Q22) |                        0.610 |                      0.223 |
| Q24 (ClickBench Q23) |                        0.110 |                      0.044 |
| Q25 (ClickBench Q24) |                        0.025 |                      0.023 |
| Q26 (ClickBench Q25) |                        0.076 |                      0.077 |
| Q27 (ClickBench Q26) |                        0.025 |                      0.022 |
| Q28 (ClickBench Q27) |                        0.051 |                      0.052 |
| Q29 (ClickBench Q28) |                        0.745 |                      0.716 |
| Q30 (ClickBench Q29) |                        0.034 |                      0.037 |
| Q31 (ClickBench Q30) |                        0.194 |                      0.114 |
| Q32 (ClickBench Q31) |                        0.180 |                      0.145 |
| Q33 (ClickBench Q32) |                        0.644 |                      0.578 |
| Q34 (ClickBench Q33) |                        0.997 |                      0.817 |
| Q35 (ClickBench Q34) |                        0.832 |                      0.845 |
| Q36 (ClickBench Q35) |                        0.286 |                      0.271 |
| Q37 (ClickBench Q36) |                        0.031 |                      0.030 |
| Q38 (ClickBench Q37) |                        0.021 |                      0.018 |
| Q39 (ClickBench Q38) |                        0.021 |                      0.018 |
| Q40 (ClickBench Q39) |                        0.055 |                      0.053 |
| Q41 (ClickBench Q40) |                        0.017 |                      0.014 |
| Q42 (ClickBench Q41) |                        0.014 |                      0.013 |
| Q43 (ClickBench Q42) |                        0.014 |                      0.011 |

### Latency of Timer Execution [ms]
| Queries              |   clickhouse-1-1-1-1-1 |
|:---------------------|-----------------------:|
| Q1 (ClickBench Q0)   |                  22.97 |
| Q2 (ClickBench Q1)   |                   4.49 |
| Q3 (ClickBench Q2)   |                  24.53 |
| Q4 (ClickBench Q3)   |                  29.47 |
| Q5 (ClickBench Q4)   |                 195.95 |
| Q6 (ClickBench Q5)   |                 171.21 |
| Q7 (ClickBench Q6)   |                  15.45 |
| Q8 (ClickBench Q7)   |                  15.41 |
| Q9 (ClickBench Q8)   |                 239.53 |
| Q10 (ClickBench Q9)  |                 305.06 |
| Q11 (ClickBench Q10) |                  91.83 |
| Q12 (ClickBench Q11) |                 127.38 |
| Q13 (ClickBench Q12) |                 161.77 |
| Q14 (ClickBench Q13) |                 220.20 |
| Q15 (ClickBench Q14) |                 208.57 |
| Q16 (ClickBench Q15) |                 130.31 |
| Q17 (ClickBench Q16) |                 444.69 |
| Q18 (ClickBench Q17) |                 162.32 |
| Q19 (ClickBench Q18) |                 703.14 |
| Q20 (ClickBench Q19) |                   9.44 |
| Q21 (ClickBench Q20) |                 194.00 |
| Q22 (ClickBench Q21) |                 152.21 |
| Q23 (ClickBench Q22) |                 352.52 |
| Q24 (ClickBench Q23) |                  66.80 |
| Q25 (ClickBench Q24) |                  24.26 |
| Q26 (ClickBench Q25) |                  76.38 |
| Q27 (ClickBench Q26) |                  24.89 |
| Q28 (ClickBench Q27) |                  51.57 |
| Q29 (ClickBench Q28) |                 725.76 |
| Q30 (ClickBench Q29) |                  37.81 |
| Q31 (ClickBench Q30) |                 168.76 |
| Q32 (ClickBench Q31) |                 158.41 |
| Q33 (ClickBench Q32) |                 622.68 |
| Q34 (ClickBench Q33) |                 923.12 |
| Q35 (ClickBench Q34) |                 892.18 |
| Q36 (ClickBench Q35) |                 278.48 |
| Q37 (ClickBench Q36) |                  30.29 |
| Q38 (ClickBench Q37) |                  18.88 |
| Q39 (ClickBench Q38) |                  19.01 |
| Q40 (ClickBench Q39) |                  55.06 |
| Q41 (ClickBench Q40) |                  15.03 |
| Q42 (ClickBench Q41) |                  13.21 |
| Q43 (ClickBench Q42) |                  12.55 |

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
* Duration: 3321s 
* Code: 1796840966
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
  * Experiment uses bexhoma version 0.13.6.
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
  * disk:1166963
  * datadisk:47261
  * cpu_list:0-223
  * requests_cpu:16
  * requests_memory:128Gi
  * limits_cpu:16
  * limits_memory:128Gi
  * resources_total: 16.0 CPU, 128.0 GiB RAM requested in 1 pods
    * sut: 1 x, 16.0 CPU, 128.0 GiB RAM
  * load_durability: relaxed
  * eval_parameters
    * code:1796840966

### Ingestion
* MonetDB-1: 4 of 4 units ok

### SUT Container Restarts
* bexhoma-sut-monetdb-1-1796840966-5f46bff748-bkbwf: 0

### Workflow

#### Actual

* DBMS MonetDB-1 - Experiment 1 Client 1: clickbench (1 pods)

#### Planned

* DBMS MonetDB-1 - Experiment 1 Client 1: clickbench (1 pods)

### Loading

#### Per Run

| DBMS        |   experiment_run |   SF |   time_load |   time_preload |   time_generate |   time_ingest |   time_postload |   loading_pods |   threads | tenant_id   | type_tenants   |   num_tenants | vol_tenants   |   Throughput [SF/h] | loading_inherited   |
|:------------|-----------------:|-----:|------------:|---------------:|----------------:|--------------:|----------------:|---------------:|----------:|:------------|:---------------|--------------:|:--------------|--------------------:|:--------------------|
| MonetDB-1-1 |                1 |    1 |     2844.00 |           2.00 |            3.00 |       2660.00 |            1.00 |              4 |         0 |             | None           |             0 | False         |                1.27 | False               |

### Benchmarking

#### Per Connection

| connection        | phase         | job             |   experiment_run |   client |   benchmark_run |   child |   SF |   num_of_queries |   num_of_executions |   time [s] |   Geo Times [s] |   Power@Size [~Q/h] |   Throughput@Size |   tenant_id |
|:------------------|:--------------|:----------------|-----------------:|---------:|----------------:|--------:|-----:|-----------------:|--------------------:|-----------:|----------------:|--------------------:|------------------:|------------:|
| monetdb-1-1-1-1-1 | monetdb-1-1-1 | monetdb-1-1-1-1 |                1 |        1 |               1 |       1 | 1.00 |               43 |                  43 |        259 |            1.87 |             1925.16 |            597.68 |          -1 |

#### Per Phase

| DBMS          | phase         |   experiment_run |   client |   benchmark_run |   pod_count |   SF |   num_of_queries |   num_of_executions |   time [s] |   Geo Times [s] |   Power@Size [~Q/h] |   Throughput@Size |   tenant_id |
|:--------------|:--------------|-----------------:|---------:|----------------:|------------:|-----:|-----------------:|--------------------:|-----------:|----------------:|--------------------:|------------------:|------------:|
| monetdb-1-1-1 | monetdb-1-1-1 |                1 |        1 |               1 |           1 | 1.00 |               43 |                  43 |        259 |            1.87 |             1925.16 |            597.68 |          -1 |

#### Query Completion per Phase

| phase         |   pods | Q1 (ClickBench Q0)   | Q2 (ClickBench Q1)   | Q3 (ClickBench Q2)   | Q4 (ClickBench Q3)   | Q5 (ClickBench Q4)   | Q6 (ClickBench Q5)   | Q7 (ClickBench Q6)   | Q8 (ClickBench Q7)   | Q9 (ClickBench Q8)   | Q10 (ClickBench Q9)   | Q11 (ClickBench Q10)   | Q12 (ClickBench Q11)   | Q13 (ClickBench Q12)   | Q14 (ClickBench Q13)   | Q15 (ClickBench Q14)   | Q16 (ClickBench Q15)   | Q17 (ClickBench Q16)   | Q18 (ClickBench Q17)   | Q19 (ClickBench Q18)   | Q20 (ClickBench Q19)   | Q21 (ClickBench Q20)   | Q22 (ClickBench Q21)   | Q23 (ClickBench Q22)   | Q24 (ClickBench Q23)   | Q25 (ClickBench Q24)   | Q26 (ClickBench Q25)   | Q27 (ClickBench Q26)   | Q28 (ClickBench Q27)   | Q29 (ClickBench Q28)   | Q30 (ClickBench Q29)   | Q31 (ClickBench Q30)   | Q32 (ClickBench Q31)   | Q33 (ClickBench Q32)   | Q34 (ClickBench Q33)   | Q35 (ClickBench Q34)   | Q36 (ClickBench Q35)   | Q37 (ClickBench Q36)   | Q38 (ClickBench Q37)   | Q39 (ClickBench Q38)   | Q40 (ClickBench Q39)   | Q41 (ClickBench Q40)   | Q42 (ClickBench Q41)   | Q43 (ClickBench Q42)   | complete   |
|:--------------|-------:|:---------------------|:---------------------|:---------------------|:---------------------|:---------------------|:---------------------|:---------------------|:---------------------|:---------------------|:----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------|
| monetdb-1-1-1 |      1 | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                   | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | yes        |

Pods that completed each query, out of the pods the phase ran (`completed/pods`). Counted per phase, so a failure in one phase does not change another phase's row. `complete` = every pod completed every active query.

### ClickBench Runs [s]

| connection        |   queries run 1 |   run 1 sum [s] |   run 1 geo [s] |
|:------------------|----------------:|----------------:|----------------:|
| monetdb-1-1-1-1-1 |              43 |         255.383 |           1.870 |

Run 1 = first run of each query; the queries ran fewer than three times (-xqr), so there is no hot run. No caches are dropped before run 1. Sum and geometric mean over the queries with a value; `queries` counts them.

### ClickBench Runs per Query [s]

| Queries              |   monetdb-1-1-1-1-1 run 1 |
|:---------------------|--------------------------:|
| Q1 (ClickBench Q0)   |                     0.056 |
| Q2 (ClickBench Q1)   |                     0.150 |
| Q3 (ClickBench Q2)   |                     0.221 |
| Q4 (ClickBench Q3)   |                     0.091 |
| Q5 (ClickBench Q4)   |                     3.609 |
| Q6 (ClickBench Q5)   |                     5.128 |
| Q7 (ClickBench Q6)   |                     0.071 |
| Q8 (ClickBench Q7)   |                     0.477 |
| Q9 (ClickBench Q8)   |                     3.696 |
| Q10 (ClickBench Q9)  |                     6.006 |
| Q11 (ClickBench Q10) |                     0.599 |
| Q12 (ClickBench Q11) |                     0.870 |
| Q13 (ClickBench Q12) |                     2.997 |
| Q14 (ClickBench Q13) |                     6.849 |
| Q15 (ClickBench Q14) |                     3.037 |
| Q16 (ClickBench Q15) |                     2.173 |
| Q17 (ClickBench Q16) |                     7.381 |
| Q18 (ClickBench Q17) |                     6.898 |
| Q19 (ClickBench Q18) |                    13.992 |
| Q20 (ClickBench Q19) |                     0.252 |
| Q21 (ClickBench Q20) |                     1.704 |
| Q22 (ClickBench Q21) |                     0.750 |
| Q23 (ClickBench Q22) |                     0.785 |
| Q24 (ClickBench Q23) |                    43.680 |
| Q25 (ClickBench Q24) |                     0.576 |
| Q26 (ClickBench Q25) |                     0.606 |
| Q27 (ClickBench Q26) |                     0.563 |
| Q28 (ClickBench Q27) |                     4.360 |
| Q29 (ClickBench Q28) |                    25.989 |
| Q30 (ClickBench Q29) |                    18.113 |
| Q31 (ClickBench Q30) |                     2.774 |
| Q32 (ClickBench Q31) |                     2.648 |
| Q33 (ClickBench Q32) |                    19.063 |
| Q34 (ClickBench Q33) |                    25.091 |
| Q35 (ClickBench Q34) |                    28.416 |
| Q36 (ClickBench Q35) |                     8.393 |
| Q37 (ClickBench Q36) |                     0.991 |
| Q38 (ClickBench Q37) |                     0.874 |
| Q39 (ClickBench Q38) |                     0.879 |
| Q40 (ClickBench Q39) |                     1.642 |
| Q41 (ClickBench Q40) |                     0.999 |
| Q42 (ClickBench Q41) |                     1.172 |
| Q43 (ClickBench Q42) |                     0.763 |

### Latency of Timer Execution [ms]
| Queries              |   monetdb-1-1-1-1-1 |
|:---------------------|--------------------:|
| Q1 (ClickBench Q0)   |               55.82 |
| Q2 (ClickBench Q1)   |              150.04 |
| Q3 (ClickBench Q2)   |              220.77 |
| Q4 (ClickBench Q3)   |               91.03 |
| Q5 (ClickBench Q4)   |             3609.26 |
| Q6 (ClickBench Q5)   |             5127.86 |
| Q7 (ClickBench Q6)   |               70.62 |
| Q8 (ClickBench Q7)   |              477.45 |
| Q9 (ClickBench Q8)   |             3695.79 |
| Q10 (ClickBench Q9)  |             6005.88 |
| Q11 (ClickBench Q10) |              599.35 |
| Q12 (ClickBench Q11) |              869.63 |
| Q13 (ClickBench Q12) |             2996.96 |
| Q14 (ClickBench Q13) |             6849.35 |
| Q15 (ClickBench Q14) |             3037.45 |
| Q16 (ClickBench Q15) |             2173.48 |
| Q17 (ClickBench Q16) |             7380.93 |
| Q18 (ClickBench Q17) |             6897.91 |
| Q19 (ClickBench Q18) |            13992.03 |
| Q20 (ClickBench Q19) |              251.67 |
| Q21 (ClickBench Q20) |             1703.57 |
| Q22 (ClickBench Q21) |              750.04 |
| Q23 (ClickBench Q22) |              785.21 |
| Q24 (ClickBench Q23) |            43680.05 |
| Q25 (ClickBench Q24) |              576.30 |
| Q26 (ClickBench Q25) |              605.93 |
| Q27 (ClickBench Q26) |              562.90 |
| Q28 (ClickBench Q27) |             4359.68 |
| Q29 (ClickBench Q28) |            25989.23 |
| Q30 (ClickBench Q29) |            18112.71 |
| Q31 (ClickBench Q30) |             2773.68 |
| Q32 (ClickBench Q31) |             2647.57 |
| Q33 (ClickBench Q32) |            19062.91 |
| Q34 (ClickBench Q33) |            25090.51 |
| Q35 (ClickBench Q34) |            28416.37 |
| Q36 (ClickBench Q35) |             8392.69 |
| Q37 (ClickBench Q36) |              991.48 |
| Q38 (ClickBench Q37) |              874.07 |
| Q39 (ClickBench Q38) |              879.46 |
| Q40 (ClickBench Q39) |             1641.60 |
| Q41 (ClickBench Q40) |              999.30 |
| Q42 (ClickBench Q41) |             1171.89 |
| Q43 (ClickBench Q42) |              762.85 |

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
* Duration: 3238s 
* Code: 1796844321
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
  * Experiment uses bexhoma version 0.13.6.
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
  * disk:1155057
  * datadisk:18036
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
    * code:1796844321

### Ingestion
* MariaDBCS-1: 1 of 1 units ok

### SUT Container Restarts
* bexhoma-sut-mariadbcs-1-1796844321-75f7f6b988-5988m: 0

### Workflow

#### Actual

* DBMS MariaDBCS-1 - Experiment 1 Client 1: clickbench (1 pods)

#### Planned

* DBMS MariaDBCS-1 - Experiment 1 Client 1: clickbench (1 pods)

### Loading

#### Per Run

| DBMS          |   experiment_run |   SF |   time_load |   time_preload |   time_generate |   time_ingest |   time_postload |   loading_pods |   threads | tenant_id   | type_tenants   |   num_tenants | vol_tenants   |   Throughput [SF/h] | loading_inherited   |
|:--------------|-----------------:|-----:|------------:|---------------:|----------------:|--------------:|----------------:|---------------:|----------:|:------------|:---------------|--------------:|:--------------|--------------------:|:--------------------|
| MariaDBCS-1-1 |                1 |    1 |     1838.00 |           2.00 |            1.00 |       1830.00 |            3.00 |              1 |         0 |             | None           |             0 | False         |                1.96 | False               |

### Benchmarking

#### Per Connection

| connection          | phase           | job               |   experiment_run |   client |   benchmark_run |   child |   SF |   num_of_queries |   num_of_executions |   time [s] |   Geo Times [s] |   Power@Size [~Q/h] |   Throughput@Size |   tenant_id |
|:--------------------|:----------------|:------------------|-----------------:|---------:|----------------:|--------:|-----:|-----------------:|--------------------:|-----------:|----------------:|--------------------:|------------------:|------------:|
| mariadbcs-1-1-1-1-1 | mariadbcs-1-1-1 | mariadbcs-1-1-1-1 |                1 |        1 |               1 |       1 | 1.00 |               43 |                  43 |       1171 |            6.61 |              545.78 |            132.19 |          -1 |

#### Per Phase

| DBMS            | phase           |   experiment_run |   client |   benchmark_run |   pod_count |   SF |   num_of_queries |   num_of_executions |   time [s] |   Geo Times [s] |   Power@Size [~Q/h] |   Throughput@Size |   tenant_id |
|:----------------|:----------------|-----------------:|---------:|----------------:|------------:|-----:|-----------------:|--------------------:|-----------:|----------------:|--------------------:|------------------:|------------:|
| mariadbcs-1-1-1 | mariadbcs-1-1-1 |                1 |        1 |               1 |           1 | 1.00 |               43 |                  43 |       1171 |            6.61 |              545.78 |            132.19 |          -1 |

#### Query Completion per Phase

| phase           |   pods | Q1 (ClickBench Q0)   | Q2 (ClickBench Q1)   | Q3 (ClickBench Q2)   | Q4 (ClickBench Q3)   | Q5 (ClickBench Q4)   | Q6 (ClickBench Q5)   | Q7 (ClickBench Q6)   | Q8 (ClickBench Q7)   | Q9 (ClickBench Q8)   | Q10 (ClickBench Q9)   | Q11 (ClickBench Q10)   | Q12 (ClickBench Q11)   | Q13 (ClickBench Q12)   | Q14 (ClickBench Q13)   | Q15 (ClickBench Q14)   | Q16 (ClickBench Q15)   | Q17 (ClickBench Q16)   | Q18 (ClickBench Q17)   | Q19 (ClickBench Q18)   | Q20 (ClickBench Q19)   | Q21 (ClickBench Q20)   | Q22 (ClickBench Q21)   | Q23 (ClickBench Q22)   | Q24 (ClickBench Q23)   | Q25 (ClickBench Q24)   | Q26 (ClickBench Q25)   | Q27 (ClickBench Q26)   | Q28 (ClickBench Q27)   | Q29 (ClickBench Q28)   | Q30 (ClickBench Q29)   | Q31 (ClickBench Q30)   | Q32 (ClickBench Q31)   | Q33 (ClickBench Q32)   | Q34 (ClickBench Q33)   | Q35 (ClickBench Q34)   | Q36 (ClickBench Q35)   | Q37 (ClickBench Q36)   | Q38 (ClickBench Q37)   | Q39 (ClickBench Q38)   | Q40 (ClickBench Q39)   | Q41 (ClickBench Q40)   | Q42 (ClickBench Q41)   | Q43 (ClickBench Q42)   | complete   |
|:----------------|-------:|:---------------------|:---------------------|:---------------------|:---------------------|:---------------------|:---------------------|:---------------------|:---------------------|:---------------------|:----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------|
| mariadbcs-1-1-1 |      1 | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                   | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | yes        |

Pods that completed each query, out of the pods the phase ran (`completed/pods`). Counted per phase, so a failure in one phase does not change another phase's row. `complete` = every pod completed every active query.

### ClickBench Runs [s]

| connection          |   queries run 1 |   run 1 sum [s] |   run 1 geo [s] |
|:--------------------|----------------:|----------------:|----------------:|
| mariadbcs-1-1-1-1-1 |              43 |        1167.964 |           6.596 |

Run 1 = first run of each query; the queries ran fewer than three times (-xqr), so there is no hot run. No caches are dropped before run 1. Sum and geometric mean over the queries with a value; `queries` counts them.

### ClickBench Runs per Query [s]

| Queries              |   mariadbcs-1-1-1-1-1 run 1 |
|:---------------------|----------------------------:|
| Q1 (ClickBench Q0)   |                       0.996 |
| Q2 (ClickBench Q1)   |                       0.437 |
| Q3 (ClickBench Q2)   |                       0.997 |
| Q4 (ClickBench Q3)   |                       0.880 |
| Q5 (ClickBench Q4)   |                       2.728 |
| Q6 (ClickBench Q5)   |                       3.097 |
| Q7 (ClickBench Q6)   |                       0.708 |
| Q8 (ClickBench Q7)   |                       0.326 |
| Q9 (ClickBench Q8)   |                       6.896 |
| Q10 (ClickBench Q9)  |                      13.598 |
| Q11 (ClickBench Q10) |                      11.603 |
| Q12 (ClickBench Q11) |                      10.013 |
| Q13 (ClickBench Q12) |                      73.487 |
| Q14 (ClickBench Q13) |                      65.637 |
| Q15 (ClickBench Q14) |                      59.581 |
| Q16 (ClickBench Q15) |                       3.193 |
| Q17 (ClickBench Q16) |                       8.371 |
| Q18 (ClickBench Q17) |                       4.249 |
| Q19 (ClickBench Q18) |                      20.340 |
| Q20 (ClickBench Q19) |                       0.062 |
| Q21 (ClickBench Q20) |                      17.654 |
| Q22 (ClickBench Q21) |                      56.788 |
| Q23 (ClickBench Q22) |                      46.689 |
| Q24 (ClickBench Q23) |                     146.733 |
| Q25 (ClickBench Q24) |                      65.101 |
| Q26 (ClickBench Q25) |                      64.625 |
| Q27 (ClickBench Q26) |                      60.635 |
| Q28 (ClickBench Q27) |                      22.094 |
| Q29 (ClickBench Q28) |                     148.826 |
| Q30 (ClickBench Q29) |                      58.414 |
| Q31 (ClickBench Q30) |                      64.440 |
| Q32 (ClickBench Q31) |                      65.780 |
| Q33 (ClickBench Q32) |                      26.293 |
| Q34 (ClickBench Q33) |                      13.005 |
| Q35 (ClickBench Q34) |                      12.033 |
| Q36 (ClickBench Q35) |                       4.264 |
| Q37 (ClickBench Q36) |                       0.886 |
| Q38 (ClickBench Q37) |                       4.612 |
| Q39 (ClickBench Q38) |                       0.278 |
| Q40 (ClickBench Q39) |                       0.753 |
| Q41 (ClickBench Q40) |                       0.288 |
| Q42 (ClickBench Q41) |                       0.273 |
| Q43 (ClickBench Q42) |                       0.301 |

### Latency of Timer Execution [ms]
| Queries              |   mariadbcs-1-1-1-1-1 |
|:---------------------|----------------------:|
| Q1 (ClickBench Q0)   |                995.78 |
| Q2 (ClickBench Q1)   |                437.36 |
| Q3 (ClickBench Q2)   |                996.56 |
| Q4 (ClickBench Q3)   |                879.52 |
| Q5 (ClickBench Q4)   |               2728.09 |
| Q6 (ClickBench Q5)   |               3096.95 |
| Q7 (ClickBench Q6)   |                708.00 |
| Q8 (ClickBench Q7)   |                326.26 |
| Q9 (ClickBench Q8)   |               6895.84 |
| Q10 (ClickBench Q9)  |              13598.08 |
| Q11 (ClickBench Q10) |              11602.58 |
| Q12 (ClickBench Q11) |              10012.68 |
| Q13 (ClickBench Q12) |              73487.46 |
| Q14 (ClickBench Q13) |              65637.20 |
| Q15 (ClickBench Q14) |              59581.44 |
| Q16 (ClickBench Q15) |               3192.94 |
| Q17 (ClickBench Q16) |               8371.33 |
| Q18 (ClickBench Q17) |               4249.13 |
| Q19 (ClickBench Q18) |              20339.91 |
| Q20 (ClickBench Q19) |                 62.22 |
| Q21 (ClickBench Q20) |              17654.40 |
| Q22 (ClickBench Q21) |              56787.60 |
| Q23 (ClickBench Q22) |              46688.91 |
| Q24 (ClickBench Q23) |             146733.24 |
| Q25 (ClickBench Q24) |              65101.48 |
| Q26 (ClickBench Q25) |              64625.48 |
| Q27 (ClickBench Q26) |              60634.58 |
| Q28 (ClickBench Q27) |              22094.23 |
| Q29 (ClickBench Q28) |             148825.65 |
| Q30 (ClickBench Q29) |              58413.98 |
| Q31 (ClickBench Q30) |              64439.69 |
| Q32 (ClickBench Q31) |              65779.96 |
| Q33 (ClickBench Q32) |              26293.24 |
| Q34 (ClickBench Q33) |              13004.71 |
| Q35 (ClickBench Q34) |              12033.35 |
| Q36 (ClickBench Q35) |               4264.45 |
| Q37 (ClickBench Q36) |                885.81 |
| Q38 (ClickBench Q37) |               4611.56 |
| Q39 (ClickBench Q38) |                277.90 |
| Q40 (ClickBench Q39) |                752.93 |
| Q41 (ClickBench Q40) |                288.47 |
| Q42 (ClickBench Q41) |                272.66 |
| Q43 (ClickBench Q42) |                300.59 |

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
* Duration: 694s 
* Code: 1796847596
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
  * Experiment uses bexhoma version 0.13.6.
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
  * disk:1214774
  * datadisk:43727
  * cpu_list:0-223
  * requests_cpu:16
  * requests_memory:32Gi
  * limits_cpu:16
  * limits_memory:32Gi
  * resources_total: 16.0 CPU, 32.0 GiB RAM requested in 1 pods
    * sut: 1 x, 16.0 CPU, 32.0 GiB RAM
  * load_durability: relaxed
  * eval_parameters
    * code:1796847596

### Ingestion
* StarRocks-1: 4 of 4 units ok

### SUT Container Restarts
* bexhoma-sut-starrocks-1-1796847596-7865f775c7-7bmlq: 0

### Workflow

#### Actual

* DBMS StarRocks-1 - Experiment 1 Client 1: clickbench (1 pods)

#### Planned

* DBMS StarRocks-1 - Experiment 1 Client 1: clickbench (1 pods)

### Loading

#### Per Run

| DBMS          |   experiment_run |   SF |   time_load |   time_preload |   time_generate |   time_ingest |   time_postload |   loading_pods |   threads | tenant_id   | type_tenants   |   num_tenants | vol_tenants   |   Throughput [SF/h] | loading_inherited   |
|:--------------|-----------------:|-----:|------------:|---------------:|----------------:|--------------:|----------------:|---------------:|----------:|:------------|:---------------|--------------:|:--------------|--------------------:|:--------------------|
| StarRocks-1-1 |                1 |    1 |      416.00 |           2.00 |           12.00 |        227.00 |            1.00 |              4 |         0 |             | None           |             0 | False         |                8.65 | False               |

### Benchmarking

#### Per Connection

| connection          | phase           | job               |   experiment_run |   client |   benchmark_run |   child |   SF |   num_of_queries |   num_of_executions |   time [s] |   Geo Times [s] |   Power@Size [~Q/h] |   Throughput@Size |   tenant_id |
|:--------------------|:----------------|:------------------|-----------------:|---------:|----------------:|--------:|-----:|-----------------:|--------------------:|-----------:|----------------:|--------------------:|------------------:|------------:|
| starrocks-1-1-1-1-1 | starrocks-1-1-1 | starrocks-1-1-1-1 |                1 |        1 |               1 |       1 | 1.00 |               43 |                  43 |         36 |            0.22 |            16517.17 |           4300.00 |          -1 |

#### Per Phase

| DBMS            | phase           |   experiment_run |   client |   benchmark_run |   pod_count |   SF |   num_of_queries |   num_of_executions |   time [s] |   Geo Times [s] |   Power@Size [~Q/h] |   Throughput@Size |   tenant_id |
|:----------------|:----------------|-----------------:|---------:|----------------:|------------:|-----:|-----------------:|--------------------:|-----------:|----------------:|--------------------:|------------------:|------------:|
| starrocks-1-1-1 | starrocks-1-1-1 |                1 |        1 |               1 |           1 | 1.00 |               43 |                  43 |         36 |            0.22 |            16517.17 |           4300.00 |          -1 |

#### Query Completion per Phase

| phase           |   pods | Q1 (ClickBench Q0)   | Q2 (ClickBench Q1)   | Q3 (ClickBench Q2)   | Q4 (ClickBench Q3)   | Q5 (ClickBench Q4)   | Q6 (ClickBench Q5)   | Q7 (ClickBench Q6)   | Q8 (ClickBench Q7)   | Q9 (ClickBench Q8)   | Q10 (ClickBench Q9)   | Q11 (ClickBench Q10)   | Q12 (ClickBench Q11)   | Q13 (ClickBench Q12)   | Q14 (ClickBench Q13)   | Q15 (ClickBench Q14)   | Q16 (ClickBench Q15)   | Q17 (ClickBench Q16)   | Q18 (ClickBench Q17)   | Q19 (ClickBench Q18)   | Q20 (ClickBench Q19)   | Q21 (ClickBench Q20)   | Q22 (ClickBench Q21)   | Q23 (ClickBench Q22)   | Q24 (ClickBench Q23)   | Q25 (ClickBench Q24)   | Q26 (ClickBench Q25)   | Q27 (ClickBench Q26)   | Q28 (ClickBench Q27)   | Q29 (ClickBench Q28)   | Q30 (ClickBench Q29)   | Q31 (ClickBench Q30)   | Q32 (ClickBench Q31)   | Q33 (ClickBench Q32)   | Q34 (ClickBench Q33)   | Q35 (ClickBench Q34)   | Q36 (ClickBench Q35)   | Q37 (ClickBench Q36)   | Q38 (ClickBench Q37)   | Q39 (ClickBench Q38)   | Q40 (ClickBench Q39)   | Q41 (ClickBench Q40)   | Q42 (ClickBench Q41)   | Q43 (ClickBench Q42)   | complete   |
|:----------------|-------:|:---------------------|:---------------------|:---------------------|:---------------------|:---------------------|:---------------------|:---------------------|:---------------------|:---------------------|:----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------|
| starrocks-1-1-1 |      1 | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                   | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | yes        |

Pods that completed each query, out of the pods the phase ran (`completed/pods`). Counted per phase, so a failure in one phase does not change another phase's row. `complete` = every pod completed every active query.

### ClickBench Runs [s]

| connection          |   queries run 1 |   run 1 sum [s] |   run 1 geo [s] |
|:--------------------|----------------:|----------------:|----------------:|
| starrocks-1-1-1-1-1 |              43 |          27.632 |           0.218 |

Run 1 = first run of each query; the queries ran fewer than three times (-xqr), so there is no hot run. No caches are dropped before run 1. Sum and geometric mean over the queries with a value; `queries` counts them.

### ClickBench Runs per Query [s]

| Queries              |   starrocks-1-1-1-1-1 run 1 |
|:---------------------|----------------------------:|
| Q1 (ClickBench Q0)   |                       0.056 |
| Q2 (ClickBench Q1)   |                       0.055 |
| Q3 (ClickBench Q2)   |                       0.066 |
| Q4 (ClickBench Q3)   |                       0.128 |
| Q5 (ClickBench Q4)   |                       0.264 |
| Q6 (ClickBench Q5)   |                       0.598 |
| Q7 (ClickBench Q6)   |                       0.034 |
| Q8 (ClickBench Q7)   |                       0.048 |
| Q9 (ClickBench Q8)   |                       0.270 |
| Q10 (ClickBench Q9)  |                       0.459 |
| Q11 (ClickBench Q10) |                       0.154 |
| Q12 (ClickBench Q11) |                       0.227 |
| Q13 (ClickBench Q12) |                       0.354 |
| Q14 (ClickBench Q13) |                       0.419 |
| Q15 (ClickBench Q14) |                       1.011 |
| Q16 (ClickBench Q15) |                       0.312 |
| Q17 (ClickBench Q16) |                       0.783 |
| Q18 (ClickBench Q17) |                       0.056 |
| Q19 (ClickBench Q18) |                       1.372 |
| Q20 (ClickBench Q19) |                       0.015 |
| Q21 (ClickBench Q20) |                       0.637 |
| Q22 (ClickBench Q21) |                       0.511 |
| Q23 (ClickBench Q22) |                       1.586 |
| Q24 (ClickBench Q23) |                       1.483 |
| Q25 (ClickBench Q24) |                       0.042 |
| Q26 (ClickBench Q25) |                       0.101 |
| Q27 (ClickBench Q26) |                       0.029 |
| Q28 (ClickBench Q27) |                       0.797 |
| Q29 (ClickBench Q28) |                       5.711 |
| Q30 (ClickBench Q29) |                       0.072 |
| Q31 (ClickBench Q30) |                       0.306 |
| Q32 (ClickBench Q31) |                       0.443 |
| Q33 (ClickBench Q32) |                       2.338 |
| Q34 (ClickBench Q33) |                       3.314 |
| Q35 (ClickBench Q34) |                       2.764 |
| Q36 (ClickBench Q35) |                       0.455 |
| Q37 (ClickBench Q36) |                       0.061 |
| Q38 (ClickBench Q37) |                       0.051 |
| Q39 (ClickBench Q38) |                       0.039 |
| Q40 (ClickBench Q39) |                       0.089 |
| Q41 (ClickBench Q40) |                       0.047 |
| Q42 (ClickBench Q41) |                       0.039 |
| Q43 (ClickBench Q42) |                       0.035 |

### Latency of Timer Execution [ms]
| Queries              |   starrocks-1-1-1-1-1 |
|:---------------------|----------------------:|
| Q1 (ClickBench Q0)   |                 56.42 |
| Q2 (ClickBench Q1)   |                 55.29 |
| Q3 (ClickBench Q2)   |                 66.00 |
| Q4 (ClickBench Q3)   |                128.23 |
| Q5 (ClickBench Q4)   |                263.98 |
| Q6 (ClickBench Q5)   |                598.01 |
| Q7 (ClickBench Q6)   |                 33.83 |
| Q8 (ClickBench Q7)   |                 47.99 |
| Q9 (ClickBench Q8)   |                269.95 |
| Q10 (ClickBench Q9)  |                459.13 |
| Q11 (ClickBench Q10) |                154.41 |
| Q12 (ClickBench Q11) |                226.67 |
| Q13 (ClickBench Q12) |                353.80 |
| Q14 (ClickBench Q13) |                418.58 |
| Q15 (ClickBench Q14) |               1011.36 |
| Q16 (ClickBench Q15) |                311.58 |
| Q17 (ClickBench Q16) |                783.39 |
| Q18 (ClickBench Q17) |                 56.35 |
| Q19 (ClickBench Q18) |               1371.95 |
| Q20 (ClickBench Q19) |                 15.30 |
| Q21 (ClickBench Q20) |                636.96 |
| Q22 (ClickBench Q21) |                510.73 |
| Q23 (ClickBench Q22) |               1586.45 |
| Q24 (ClickBench Q23) |               1482.71 |
| Q25 (ClickBench Q24) |                 42.04 |
| Q26 (ClickBench Q25) |                101.17 |
| Q27 (ClickBench Q26) |                 28.82 |
| Q28 (ClickBench Q27) |                797.08 |
| Q29 (ClickBench Q28) |               5711.00 |
| Q30 (ClickBench Q29) |                 71.57 |
| Q31 (ClickBench Q30) |                305.65 |
| Q32 (ClickBench Q31) |                442.86 |
| Q33 (ClickBench Q32) |               2338.11 |
| Q34 (ClickBench Q33) |               3314.29 |
| Q35 (ClickBench Q34) |               2763.96 |
| Q36 (ClickBench Q35) |                455.48 |
| Q37 (ClickBench Q36) |                 60.71 |
| Q38 (ClickBench Q37) |                 50.51 |
| Q39 (ClickBench Q38) |                 39.32 |
| Q40 (ClickBench Q39) |                 89.39 |
| Q41 (ClickBench Q40) |                 46.85 |
| Q42 (ClickBench Q41) |                 39.28 |
| Q43 (ClickBench Q42) |                 34.92 |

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
* Duration: 804s 
* Code: 1796848331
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
  * Experiment uses bexhoma version 0.13.6.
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
  * disk:1197084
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
    * disk:1409745
    * datadisk:1
    * cpu_list:0-127
  * worker 0
    * RAM:1081742733312
    * CPU:AMD EPYC 7502 32-Core Processor
    * Cores:128
    * host:6.8.0-146-generic
    * node:cl-worker29
    * disk:1409833
    * datadisk:25847
    * cpu_list:0-127
  * worker 1
    * RAM:2164173156352
    * CPU:INTEL(R) XEON(R) PLATINUM 8570
    * Cores:224
    * host:6.8.0-147-generic
    * node:cl-worker36
    * disk:1198696
    * datadisk:26730
    * cpu_list:0-223
  * worker 2
    * RAM:1081853997056
    * CPU:Intel(R) Xeon(R) Gold 6438Y+
    * Cores:128
    * host:6.8.0-137-generic
    * node:cl-worker37
    * disk:692896
    * datadisk:25633
    * cpu_list:0-127
  * resources_total: 49.25 CPU, 100.5 GiB RAM requested in 5 pods
    * fe: 1 x, 1.0 CPU, 4.0 GiB RAM
    * worker: 3 x, 48.0 CPU, 96.0 GiB RAM
    * sut: 1 x, 0.25 CPU, 0.5 GiB RAM
  * load_durability: relaxed
  * eval_parameters
    * code:1796848331
    * BEXHOMA_WORKERS:3

### Ingestion
* StarRocksCluster-1: 4 of 4 units ok

### SUT Container Restarts
* bexhoma-sut-starrockscluster-1-1796848331-6d7bb75b6-hqlch: 0
* bx-fe-src-1-1796848331-0: 0
* bx-w-src-1-1796848331-0: 0
* bx-w-src-1-1796848331-1: 0
* bx-w-src-1-1796848331-2: 0

### Workflow

#### Actual

* DBMS StarRocksCluster-1 - Experiment 1 Client 1: clickbench (1 pods)

#### Planned

* DBMS StarRocksCluster-1 - Experiment 1 Client 1: clickbench (1 pods)

### Loading

#### Per Run

| DBMS                 |   experiment_run |   SF |   time_load |   time_preload |   time_generate |   time_ingest |   time_postload |   loading_pods |   threads | tenant_id   | type_tenants   |   num_tenants | vol_tenants   |   Throughput [SF/h] | loading_inherited   |
|:---------------------|-----------------:|-----:|------------:|---------------:|----------------:|--------------:|----------------:|---------------:|----------:|:------------|:---------------|--------------:|:--------------|--------------------:|:--------------------|
| StarRocksCluster-1-1 |                1 |    1 |      491.00 |           2.00 |           11.00 |        304.00 |            1.00 |              4 |         0 |             | None           |             0 | False         |                7.33 | False               |

### Benchmarking

#### Per Connection

| connection                 | phase                  | job                      |   experiment_run |   client |   benchmark_run |   child |   SF |   num_of_queries |   num_of_executions |   time [s] |   Geo Times [s] |   Power@Size [~Q/h] |   Throughput@Size |   tenant_id |
|:---------------------------|:-----------------------|:-------------------------|-----------------:|---------:|----------------:|--------:|-----:|-----------------:|--------------------:|-----------:|----------------:|--------------------:|------------------:|------------:|
| starrockscluster-1-1-1-1-1 | starrockscluster-1-1-1 | starrockscluster-1-1-1-1 |                1 |        1 |               1 |       1 | 1.00 |               43 |                  43 |         27 |            0.26 |            13881.23 |           5733.33 |          -1 |

#### Per Phase

| DBMS                   | phase                  |   experiment_run |   client |   benchmark_run |   pod_count |   SF |   num_of_queries |   num_of_executions |   time [s] |   Geo Times [s] |   Power@Size [~Q/h] |   Throughput@Size |   tenant_id |
|:-----------------------|:-----------------------|-----------------:|---------:|----------------:|------------:|-----:|-----------------:|--------------------:|-----------:|----------------:|--------------------:|------------------:|------------:|
| starrockscluster-1-1-1 | starrockscluster-1-1-1 |                1 |        1 |               1 |           1 | 1.00 |               43 |                  43 |         27 |            0.26 |            13881.23 |           5733.33 |          -1 |

#### Query Completion per Phase

| phase                  |   pods | Q1 (ClickBench Q0)   | Q2 (ClickBench Q1)   | Q3 (ClickBench Q2)   | Q4 (ClickBench Q3)   | Q5 (ClickBench Q4)   | Q6 (ClickBench Q5)   | Q7 (ClickBench Q6)   | Q8 (ClickBench Q7)   | Q9 (ClickBench Q8)   | Q10 (ClickBench Q9)   | Q11 (ClickBench Q10)   | Q12 (ClickBench Q11)   | Q13 (ClickBench Q12)   | Q14 (ClickBench Q13)   | Q15 (ClickBench Q14)   | Q16 (ClickBench Q15)   | Q17 (ClickBench Q16)   | Q18 (ClickBench Q17)   | Q19 (ClickBench Q18)   | Q20 (ClickBench Q19)   | Q21 (ClickBench Q20)   | Q22 (ClickBench Q21)   | Q23 (ClickBench Q22)   | Q24 (ClickBench Q23)   | Q25 (ClickBench Q24)   | Q26 (ClickBench Q25)   | Q27 (ClickBench Q26)   | Q28 (ClickBench Q27)   | Q29 (ClickBench Q28)   | Q30 (ClickBench Q29)   | Q31 (ClickBench Q30)   | Q32 (ClickBench Q31)   | Q33 (ClickBench Q32)   | Q34 (ClickBench Q33)   | Q35 (ClickBench Q34)   | Q36 (ClickBench Q35)   | Q37 (ClickBench Q36)   | Q38 (ClickBench Q37)   | Q39 (ClickBench Q38)   | Q40 (ClickBench Q39)   | Q41 (ClickBench Q40)   | Q42 (ClickBench Q41)   | Q43 (ClickBench Q42)   | complete   |
|:-----------------------|-------:|:---------------------|:---------------------|:---------------------|:---------------------|:---------------------|:---------------------|:---------------------|:---------------------|:---------------------|:----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------|
| starrockscluster-1-1-1 |      1 | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                   | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | yes        |

Pods that completed each query, out of the pods the phase ran (`completed/pods`). Counted per phase, so a failure in one phase does not change another phase's row. `complete` = every pod completed every active query.

### ClickBench Runs [s]

| connection                 |   queries run 1 |   run 1 sum [s] |   run 1 geo [s] |
|:---------------------------|----------------:|----------------:|----------------:|
| starrockscluster-1-1-1-1-1 |              43 |          24.107 |           0.259 |

Run 1 = first run of each query; the queries ran fewer than three times (-xqr), so there is no hot run. No caches are dropped before run 1. Sum and geometric mean over the queries with a value; `queries` counts them.

### ClickBench Runs per Query [s]

| Queries              |   starrockscluster-1-1-1-1-1 run 1 |
|:---------------------|-----------------------------------:|
| Q1 (ClickBench Q0)   |                              0.114 |
| Q2 (ClickBench Q1)   |                              0.095 |
| Q3 (ClickBench Q2)   |                              0.085 |
| Q4 (ClickBench Q3)   |                              0.109 |
| Q5 (ClickBench Q4)   |                              0.199 |
| Q6 (ClickBench Q5)   |                              0.527 |
| Q7 (ClickBench Q6)   |                              0.052 |
| Q8 (ClickBench Q7)   |                              0.083 |
| Q9 (ClickBench Q8)   |                              0.316 |
| Q10 (ClickBench Q9)  |                              0.474 |
| Q11 (ClickBench Q10) |                              0.181 |
| Q12 (ClickBench Q11) |                              0.217 |
| Q13 (ClickBench Q12) |                              0.449 |
| Q14 (ClickBench Q13) |                              0.567 |
| Q15 (ClickBench Q14) |                              0.968 |
| Q16 (ClickBench Q15) |                              0.244 |
| Q17 (ClickBench Q16) |                              0.575 |
| Q18 (ClickBench Q17) |                              0.072 |
| Q19 (ClickBench Q18) |                              0.953 |
| Q20 (ClickBench Q19) |                              0.017 |
| Q21 (ClickBench Q20) |                              0.686 |
| Q22 (ClickBench Q21) |                              0.451 |
| Q23 (ClickBench Q22) |                              0.879 |
| Q24 (ClickBench Q23) |                              1.089 |
| Q25 (ClickBench Q24) |                              0.073 |
| Q26 (ClickBench Q25) |                              0.107 |
| Q27 (ClickBench Q26) |                              0.073 |
| Q28 (ClickBench Q27) |                              0.631 |
| Q29 (ClickBench Q28) |                              3.939 |
| Q30 (ClickBench Q29) |                              0.140 |
| Q31 (ClickBench Q30) |                              0.488 |
| Q32 (ClickBench Q31) |                              0.476 |
| Q33 (ClickBench Q32) |                              2.236 |
| Q34 (ClickBench Q33) |                              2.921 |
| Q35 (ClickBench Q34) |                              2.521 |
| Q36 (ClickBench Q35) |                              0.396 |
| Q37 (ClickBench Q36) |                              0.099 |
| Q38 (ClickBench Q37) |                              0.104 |
| Q39 (ClickBench Q38) |                              0.076 |
| Q40 (ClickBench Q39) |                              0.195 |
| Q41 (ClickBench Q40) |                              0.091 |
| Q42 (ClickBench Q41) |                              0.073 |
| Q43 (ClickBench Q42) |                              0.061 |

### Latency of Timer Execution [ms]
| Queries              |   starrockscluster-1-1-1-1-1 |
|:---------------------|-----------------------------:|
| Q1 (ClickBench Q0)   |                       113.92 |
| Q2 (ClickBench Q1)   |                        95.40 |
| Q3 (ClickBench Q2)   |                        85.48 |
| Q4 (ClickBench Q3)   |                       109.09 |
| Q5 (ClickBench Q4)   |                       198.93 |
| Q6 (ClickBench Q5)   |                       526.89 |
| Q7 (ClickBench Q6)   |                        51.89 |
| Q8 (ClickBench Q7)   |                        82.98 |
| Q9 (ClickBench Q8)   |                       315.99 |
| Q10 (ClickBench Q9)  |                       474.28 |
| Q11 (ClickBench Q10) |                       181.06 |
| Q12 (ClickBench Q11) |                       217.06 |
| Q13 (ClickBench Q12) |                       449.44 |
| Q14 (ClickBench Q13) |                       566.75 |
| Q15 (ClickBench Q14) |                       968.36 |
| Q16 (ClickBench Q15) |                       244.13 |
| Q17 (ClickBench Q16) |                       575.36 |
| Q18 (ClickBench Q17) |                        71.94 |
| Q19 (ClickBench Q18) |                       953.28 |
| Q20 (ClickBench Q19) |                        17.47 |
| Q21 (ClickBench Q20) |                       686.35 |
| Q22 (ClickBench Q21) |                       451.03 |
| Q23 (ClickBench Q22) |                       878.77 |
| Q24 (ClickBench Q23) |                      1089.24 |
| Q25 (ClickBench Q24) |                        73.32 |
| Q26 (ClickBench Q25) |                       107.37 |
| Q27 (ClickBench Q26) |                        73.30 |
| Q28 (ClickBench Q27) |                       631.14 |
| Q29 (ClickBench Q28) |                      3939.07 |
| Q30 (ClickBench Q29) |                       139.66 |
| Q31 (ClickBench Q30) |                       487.99 |
| Q32 (ClickBench Q31) |                       476.15 |
| Q33 (ClickBench Q32) |                      2236.07 |
| Q34 (ClickBench Q33) |                      2921.34 |
| Q35 (ClickBench Q34) |                      2520.56 |
| Q36 (ClickBench Q35) |                       395.91 |
| Q37 (ClickBench Q36) |                        99.29 |
| Q38 (ClickBench Q37) |                       103.85 |
| Q39 (ClickBench Q38) |                        76.13 |
| Q40 (ClickBench Q39) |                       195.49 |
| Q41 (ClickBench Q40) |                        91.11 |
| Q42 (ClickBench Q41) |                        73.20 |
| Q43 (ClickBench Q42) |                        60.82 |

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
* Duration: 3975s 
* Code: 1796849174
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
  * Experiment uses bexhoma version 0.13.6.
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
  * disk:1272416
  * datadisk:99910
  * volume_size:1.8T
  * volume_used:1.3T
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
    * code:1796849174

### Ingestion
* PgDuckDB-1: 4 of 4 units ok

### SUT Container Restarts
* bexhoma-sut-pgduckdb-1-1796849174-5556df8646-72j6x: 0

### Workflow

#### Actual

* DBMS PgDuckDB-1 - Experiment 1 Client 1: clickbench (1 pods)

#### Planned

* DBMS PgDuckDB-1 - Experiment 1 Client 1: clickbench (1 pods)

### Loading

#### Per Run

| DBMS         |   experiment_run |   SF |   time_load |   time_preload |   time_generate |   time_ingest |   time_postload |   loading_pods |   threads | tenant_id   | type_tenants   |   num_tenants | vol_tenants   |   Throughput [SF/h] | loading_inherited   |
|:-------------|-----------------:|-----:|------------:|---------------:|----------------:|--------------:|----------------:|---------------:|----------:|:------------|:---------------|--------------:|:--------------|--------------------:|:--------------------|
| PgDuckDB-1-1 |                1 |    1 |     1086.00 |           3.00 |            4.00 |        483.00 |          363.00 |              4 |         0 |             | None           |             0 | False         |                3.31 | False               |

### Benchmarking

#### Per Connection

| connection         | phase          | job              |   experiment_run |   client |   benchmark_run |   child |   SF |   num_of_queries |   num_of_executions |   time [s] |   Geo Times [s] |   Power@Size [~Q/h] |   Throughput@Size |   tenant_id |
|:-------------------|:---------------|:-----------------|-----------------:|---------:|----------------:|--------:|-----:|-----------------:|--------------------:|-----------:|----------------:|--------------------:|------------------:|------------:|
| pgduckdb-1-1-1-1-1 | pgduckdb-1-1-1 | pgduckdb-1-1-1-1 |                1 |        1 |               1 |       1 | 1.00 |               43 |                  43 |       2610 |           59.44 |               60.57 |             59.31 |          -1 |

#### Per Phase

| DBMS           | phase          |   experiment_run |   client |   benchmark_run |   pod_count |   SF |   num_of_queries |   num_of_executions |   time [s] |   Geo Times [s] |   Power@Size [~Q/h] |   Throughput@Size |   tenant_id |
|:---------------|:---------------|-----------------:|---------:|----------------:|------------:|-----:|-----------------:|--------------------:|-----------:|----------------:|--------------------:|------------------:|------------:|
| pgduckdb-1-1-1 | pgduckdb-1-1-1 |                1 |        1 |               1 |           1 | 1.00 |               43 |                  43 |       2610 |           59.44 |               60.57 |             59.31 |          -1 |

#### Query Completion per Phase

| phase          |   pods | Q1 (ClickBench Q0)   | Q2 (ClickBench Q1)   | Q3 (ClickBench Q2)   | Q4 (ClickBench Q3)   | Q5 (ClickBench Q4)   | Q6 (ClickBench Q5)   | Q7 (ClickBench Q6)   | Q8 (ClickBench Q7)   | Q9 (ClickBench Q8)   | Q10 (ClickBench Q9)   | Q11 (ClickBench Q10)   | Q12 (ClickBench Q11)   | Q13 (ClickBench Q12)   | Q14 (ClickBench Q13)   | Q15 (ClickBench Q14)   | Q16 (ClickBench Q15)   | Q17 (ClickBench Q16)   | Q18 (ClickBench Q17)   | Q19 (ClickBench Q18)   | Q20 (ClickBench Q19)   | Q21 (ClickBench Q20)   | Q22 (ClickBench Q21)   | Q23 (ClickBench Q22)   | Q24 (ClickBench Q23)   | Q25 (ClickBench Q24)   | Q26 (ClickBench Q25)   | Q27 (ClickBench Q26)   | Q28 (ClickBench Q27)   | Q29 (ClickBench Q28)   | Q30 (ClickBench Q29)   | Q31 (ClickBench Q30)   | Q32 (ClickBench Q31)   | Q33 (ClickBench Q32)   | Q34 (ClickBench Q33)   | Q35 (ClickBench Q34)   | Q36 (ClickBench Q35)   | Q37 (ClickBench Q36)   | Q38 (ClickBench Q37)   | Q39 (ClickBench Q38)   | Q40 (ClickBench Q39)   | Q41 (ClickBench Q40)   | Q42 (ClickBench Q41)   | Q43 (ClickBench Q42)   | complete   |
|:---------------|-------:|:---------------------|:---------------------|:---------------------|:---------------------|:---------------------|:---------------------|:---------------------|:---------------------|:---------------------|:----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------|
| pgduckdb-1-1-1 |      1 | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                   | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | yes        |

Pods that completed each query, out of the pods the phase ran (`completed/pods`). Counted per phase, so a failure in one phase does not change another phase's row. `complete` = every pod completed every active query.

### ClickBench Runs [s]

| connection         |   queries run 1 |   run 1 sum [s] |   run 1 geo [s] |
|:-------------------|----------------:|----------------:|----------------:|
| pgduckdb-1-1-1-1-1 |              43 |        2607.858 |          59.438 |

Run 1 = first run of each query; the queries ran fewer than three times (-xqr), so there is no hot run. No caches are dropped before run 1. Sum and geometric mean over the queries with a value; `queries` counts them.

### ClickBench Runs per Query [s]

| Queries              |   pgduckdb-1-1-1-1-1 run 1 |
|:---------------------|---------------------------:|
| Q1 (ClickBench Q0)   |                     62.559 |
| Q2 (ClickBench Q1)   |                     56.157 |
| Q3 (ClickBench Q2)   |                     49.716 |
| Q4 (ClickBench Q3)   |                     56.077 |
| Q5 (ClickBench Q4)   |                     50.588 |
| Q6 (ClickBench Q5)   |                     51.360 |
| Q7 (ClickBench Q6)   |                     37.588 |
| Q8 (ClickBench Q7)   |                     36.823 |
| Q9 (ClickBench Q8)   |                     48.156 |
| Q10 (ClickBench Q9)  |                     43.022 |
| Q11 (ClickBench Q10) |                     57.306 |
| Q12 (ClickBench Q11) |                     56.440 |
| Q13 (ClickBench Q12) |                     55.097 |
| Q14 (ClickBench Q13) |                     62.341 |
| Q15 (ClickBench Q14) |                     58.393 |
| Q16 (ClickBench Q15) |                     54.975 |
| Q17 (ClickBench Q16) |                     71.808 |
| Q18 (ClickBench Q17) |                     55.098 |
| Q19 (ClickBench Q18) |                     53.689 |
| Q20 (ClickBench Q19) |                     74.277 |
| Q21 (ClickBench Q20) |                     80.967 |
| Q22 (ClickBench Q21) |                     77.706 |
| Q23 (ClickBench Q22) |                     87.180 |
| Q24 (ClickBench Q23) |                     84.996 |
| Q25 (ClickBench Q24) |                     61.290 |
| Q26 (ClickBench Q25) |                     57.684 |
| Q27 (ClickBench Q26) |                     57.251 |
| Q28 (ClickBench Q27) |                     59.491 |
| Q29 (ClickBench Q28) |                     71.378 |
| Q30 (ClickBench Q29) |                     58.886 |
| Q31 (ClickBench Q30) |                     51.410 |
| Q32 (ClickBench Q31) |                     54.402 |
| Q33 (ClickBench Q32) |                     56.688 |
| Q34 (ClickBench Q33) |                     55.245 |
| Q35 (ClickBench Q34) |                     53.637 |
| Q36 (ClickBench Q35) |                     54.502 |
| Q37 (ClickBench Q36) |                     63.863 |
| Q38 (ClickBench Q37) |                     57.525 |
| Q39 (ClickBench Q38) |                     79.917 |
| Q40 (ClickBench Q39) |                     58.740 |
| Q41 (ClickBench Q40) |                     87.355 |
| Q42 (ClickBench Q41) |                     87.058 |
| Q43 (ClickBench Q42) |                     59.216 |

### Latency of Timer Execution [ms]
| Queries              |   pgduckdb-1-1-1-1-1 |
|:---------------------|---------------------:|
| Q1 (ClickBench Q0)   |             62559.01 |
| Q2 (ClickBench Q1)   |             56156.87 |
| Q3 (ClickBench Q2)   |             49716.16 |
| Q4 (ClickBench Q3)   |             56077.32 |
| Q5 (ClickBench Q4)   |             50588.03 |
| Q6 (ClickBench Q5)   |             51360.32 |
| Q7 (ClickBench Q6)   |             37588.48 |
| Q8 (ClickBench Q7)   |             36823.18 |
| Q9 (ClickBench Q8)   |             48155.98 |
| Q10 (ClickBench Q9)  |             43022.35 |
| Q11 (ClickBench Q10) |             57306.14 |
| Q12 (ClickBench Q11) |             56439.80 |
| Q13 (ClickBench Q12) |             55096.56 |
| Q14 (ClickBench Q13) |             62340.57 |
| Q15 (ClickBench Q14) |             58393.22 |
| Q16 (ClickBench Q15) |             54974.59 |
| Q17 (ClickBench Q16) |             71807.67 |
| Q18 (ClickBench Q17) |             55098.33 |
| Q19 (ClickBench Q18) |             53688.95 |
| Q20 (ClickBench Q19) |             74276.86 |
| Q21 (ClickBench Q20) |             80967.46 |
| Q22 (ClickBench Q21) |             77706.06 |
| Q23 (ClickBench Q22) |             87180.03 |
| Q24 (ClickBench Q23) |             84996.23 |
| Q25 (ClickBench Q24) |             61289.82 |
| Q26 (ClickBench Q25) |             57683.59 |
| Q27 (ClickBench Q26) |             57251.26 |
| Q28 (ClickBench Q27) |             59491.06 |
| Q29 (ClickBench Q28) |             71378.03 |
| Q30 (ClickBench Q29) |             58886.04 |
| Q31 (ClickBench Q30) |             51410.23 |
| Q32 (ClickBench Q31) |             54402.05 |
| Q33 (ClickBench Q32) |             56687.86 |
| Q34 (ClickBench Q33) |             55244.64 |
| Q35 (ClickBench Q34) |             53636.76 |
| Q36 (ClickBench Q35) |             54502.39 |
| Q37 (ClickBench Q36) |             63863.00 |
| Q38 (ClickBench Q37) |             57525.01 |
| Q39 (ClickBench Q38) |             79917.49 |
| Q40 (ClickBench Q39) |             58739.57 |
| Q41 (ClickBench Q40) |             87354.83 |
| Q42 (ClickBench Q41) |             87058.21 |
| Q43 (ClickBench Q42) |             59216.42 |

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
* Duration: 2587s 
* Code: 1796853192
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
  * Experiment uses bexhoma version 0.13.6.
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
  * disk:1207615
  * datadisk:99900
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
    * code:1796853192

### Ingestion
* PostgreSQL-1: 4 of 4 units ok

### SUT Container Restarts
* bexhoma-sut-postgresql-1-1796853192-67cf54bf66-g4zsp: 0

### Workflow

#### Actual

* DBMS PostgreSQL-1 - Experiment 1 Client 1: clickbench (1 pods)

#### Planned

* DBMS PostgreSQL-1 - Experiment 1 Client 1: clickbench (1 pods)

### Loading

#### Per Run

| DBMS           |   experiment_run |   SF |   time_load |   time_preload |   time_generate |   time_ingest |   time_postload |   loading_pods |   threads | tenant_id   | type_tenants   |   num_tenants | vol_tenants   |   Throughput [SF/h] | loading_inherited   |
|:---------------|-----------------:|-----:|------------:|---------------:|----------------:|--------------:|----------------:|---------------:|----------:|:------------|:---------------|--------------:|:--------------|--------------------:|:--------------------|
| PostgreSQL-1-1 |                1 |    1 |      943.00 |           3.00 |           12.00 |        414.00 |          291.00 |              4 |         0 |             | None           |             0 | False         |                3.82 | False               |

### Benchmarking

#### Per Connection

| connection           | phase            | job                |   experiment_run |   client |   benchmark_run |   child |   SF |   num_of_queries |   num_of_executions |   time [s] |   Geo Times [s] |   Power@Size [~Q/h] |   Throughput@Size |   tenant_id |
|:---------------------|:-----------------|:-------------------|-----------------:|---------:|----------------:|--------:|-----:|-----------------:|--------------------:|-----------:|----------------:|--------------------:|------------------:|------------:|
| postgresql-1-1-1-1-1 | postgresql-1-1-1 | postgresql-1-1-1-1 |                1 |        1 |               1 |       1 | 1.00 |               43 |                  43 |       1393 |           27.25 |              132.11 |            111.13 |          -1 |

#### Per Phase

| DBMS             | phase            |   experiment_run |   client |   benchmark_run |   pod_count |   SF |   num_of_queries |   num_of_executions |   time [s] |   Geo Times [s] |   Power@Size [~Q/h] |   Throughput@Size |   tenant_id |
|:-----------------|:-----------------|-----------------:|---------:|----------------:|------------:|-----:|-----------------:|--------------------:|-----------:|----------------:|--------------------:|------------------:|------------:|
| postgresql-1-1-1 | postgresql-1-1-1 |                1 |        1 |               1 |           1 | 1.00 |               43 |                  43 |       1393 |           27.25 |              132.11 |            111.13 |          -1 |

#### Query Completion per Phase

| phase            |   pods | Q1 (ClickBench Q0)   | Q2 (ClickBench Q1)   | Q3 (ClickBench Q2)   | Q4 (ClickBench Q3)   | Q5 (ClickBench Q4)   | Q6 (ClickBench Q5)   | Q7 (ClickBench Q6)   | Q8 (ClickBench Q7)   | Q9 (ClickBench Q8)   | Q10 (ClickBench Q9)   | Q11 (ClickBench Q10)   | Q12 (ClickBench Q11)   | Q13 (ClickBench Q12)   | Q14 (ClickBench Q13)   | Q15 (ClickBench Q14)   | Q16 (ClickBench Q15)   | Q17 (ClickBench Q16)   | Q18 (ClickBench Q17)   | Q19 (ClickBench Q18)   | Q20 (ClickBench Q19)   | Q21 (ClickBench Q20)   | Q22 (ClickBench Q21)   | Q23 (ClickBench Q22)   | Q24 (ClickBench Q23)   | Q25 (ClickBench Q24)   | Q26 (ClickBench Q25)   | Q27 (ClickBench Q26)   | Q28 (ClickBench Q27)   | Q29 (ClickBench Q28)   | Q30 (ClickBench Q29)   | Q31 (ClickBench Q30)   | Q32 (ClickBench Q31)   | Q33 (ClickBench Q32)   | Q34 (ClickBench Q33)   | Q35 (ClickBench Q34)   | Q36 (ClickBench Q35)   | Q37 (ClickBench Q36)   | Q38 (ClickBench Q37)   | Q39 (ClickBench Q38)   | Q40 (ClickBench Q39)   | Q41 (ClickBench Q40)   | Q42 (ClickBench Q41)   | Q43 (ClickBench Q42)   | complete   |
|:-----------------|-------:|:---------------------|:---------------------|:---------------------|:---------------------|:---------------------|:---------------------|:---------------------|:---------------------|:---------------------|:----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------|
| postgresql-1-1-1 |      1 | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                   | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | yes        |

Pods that completed each query, out of the pods the phase ran (`completed/pods`). Counted per phase, so a failure in one phase does not change another phase's row. `complete` = every pod completed every active query.

### ClickBench Runs [s]

| connection           |   queries run 1 |   run 1 sum [s] |   run 1 geo [s] |
|:---------------------|----------------:|----------------:|----------------:|
| postgresql-1-1-1-1-1 |              43 |        1391.394 |          27.251 |

Run 1 = first run of each query; the queries ran fewer than three times (-xqr), so there is no hot run. No caches are dropped before run 1. Sum and geometric mean over the queries with a value; `queries` counts them.

### ClickBench Runs per Query [s]

| Queries              |   postgresql-1-1-1-1-1 run 1 |
|:---------------------|-----------------------------:|
| Q1 (ClickBench Q0)   |                       20.305 |
| Q2 (ClickBench Q1)   |                       20.743 |
| Q3 (ClickBench Q2)   |                       20.426 |
| Q4 (ClickBench Q3)   |                       20.206 |
| Q5 (ClickBench Q4)   |                       30.355 |
| Q6 (ClickBench Q5)   |                       38.052 |
| Q7 (ClickBench Q6)   |                       21.489 |
| Q8 (ClickBench Q7)   |                       21.382 |
| Q9 (ClickBench Q8)   |                       35.717 |
| Q10 (ClickBench Q9)  |                       37.125 |
| Q11 (ClickBench Q10) |                       22.224 |
| Q12 (ClickBench Q11) |                       23.900 |
| Q13 (ClickBench Q12) |                       24.895 |
| Q14 (ClickBench Q13) |                       26.237 |
| Q15 (ClickBench Q14) |                       25.140 |
| Q16 (ClickBench Q15) |                       27.590 |
| Q17 (ClickBench Q16) |                      137.479 |
| Q18 (ClickBench Q17) |                       23.467 |
| Q19 (ClickBench Q18) |                       46.195 |
| Q20 (ClickBench Q19) |                       20.954 |
| Q21 (ClickBench Q20) |                       20.844 |
| Q22 (ClickBench Q21) |                       20.831 |
| Q23 (ClickBench Q22) |                       21.864 |
| Q24 (ClickBench Q23) |                       21.163 |
| Q25 (ClickBench Q24) |                       20.915 |
| Q26 (ClickBench Q25) |                       20.923 |
| Q27 (ClickBench Q26) |                       21.939 |
| Q28 (ClickBench Q27) |                       22.087 |
| Q29 (ClickBench Q28) |                       42.365 |
| Q30 (ClickBench Q29) |                       22.799 |
| Q31 (ClickBench Q30) |                       25.773 |
| Q32 (ClickBench Q31) |                       27.492 |
| Q33 (ClickBench Q32) |                      180.739 |
| Q34 (ClickBench Q33) |                       50.981 |
| Q35 (ClickBench Q34) |                       58.116 |
| Q36 (ClickBench Q35) |                       28.294 |
| Q37 (ClickBench Q36) |                       21.986 |
| Q38 (ClickBench Q37) |                       19.551 |
| Q39 (ClickBench Q38) |                       19.705 |
| Q40 (ClickBench Q39) |                       20.336 |
| Q41 (ClickBench Q40) |                       19.803 |
| Q42 (ClickBench Q41) |                       20.036 |
| Q43 (ClickBench Q42) |                       18.972 |

### Latency of Timer Execution [ms]
| Queries              |   postgresql-1-1-1-1-1 |
|:---------------------|-----------------------:|
| Q1 (ClickBench Q0)   |               20304.51 |
| Q2 (ClickBench Q1)   |               20743.02 |
| Q3 (ClickBench Q2)   |               20426.09 |
| Q4 (ClickBench Q3)   |               20206.18 |
| Q5 (ClickBench Q4)   |               30354.93 |
| Q6 (ClickBench Q5)   |               38051.77 |
| Q7 (ClickBench Q6)   |               21488.90 |
| Q8 (ClickBench Q7)   |               21382.10 |
| Q9 (ClickBench Q8)   |               35717.15 |
| Q10 (ClickBench Q9)  |               37124.68 |
| Q11 (ClickBench Q10) |               22223.71 |
| Q12 (ClickBench Q11) |               23900.05 |
| Q13 (ClickBench Q12) |               24894.74 |
| Q14 (ClickBench Q13) |               26236.75 |
| Q15 (ClickBench Q14) |               25139.71 |
| Q16 (ClickBench Q15) |               27590.08 |
| Q17 (ClickBench Q16) |              137479.49 |
| Q18 (ClickBench Q17) |               23467.49 |
| Q19 (ClickBench Q18) |               46195.31 |
| Q20 (ClickBench Q19) |               20953.99 |
| Q21 (ClickBench Q20) |               20844.47 |
| Q22 (ClickBench Q21) |               20830.50 |
| Q23 (ClickBench Q22) |               21863.72 |
| Q24 (ClickBench Q23) |               21163.03 |
| Q25 (ClickBench Q24) |               20914.54 |
| Q26 (ClickBench Q25) |               20923.14 |
| Q27 (ClickBench Q26) |               21939.10 |
| Q28 (ClickBench Q27) |               22086.52 |
| Q29 (ClickBench Q28) |               42364.98 |
| Q30 (ClickBench Q29) |               22799.46 |
| Q31 (ClickBench Q30) |               25772.82 |
| Q32 (ClickBench Q31) |               27491.95 |
| Q33 (ClickBench Q32) |              180739.01 |
| Q34 (ClickBench Q33) |               50981.00 |
| Q35 (ClickBench Q34) |               58116.24 |
| Q36 (ClickBench Q35) |               28294.43 |
| Q37 (ClickBench Q36) |               21986.04 |
| Q38 (ClickBench Q37) |               19550.76 |
| Q39 (ClickBench Q38) |               19705.26 |
| Q40 (ClickBench Q39) |               20336.30 |
| Q41 (ClickBench Q40) |               19802.70 |
| Q42 (ClickBench Q41) |               20035.94 |
| Q43 (ClickBench Q42) |               18971.80 |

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
