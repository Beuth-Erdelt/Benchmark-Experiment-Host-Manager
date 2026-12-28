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
* Duration: 765s 
* Code: 1796914953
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
  * disk:1200969
  * datadisk:49336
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
    * code:1796914953

### Ingestion
* ClickHouse-1: 4 of 4 units ok

### SUT Container Restarts
* bexhoma-sut-clickhouse-1-1796914953-79d445c457-xl4s6: 0

### Workflow

#### Actual

* DBMS ClickHouse-1 - Experiment 1 Client 1: clickbench (1 pods)

#### Planned

* DBMS ClickHouse-1 - Experiment 1 Client 1: clickbench (1 pods)

### Loading

#### Per Run

| DBMS           |   experiment_run |   SF |   time_load |   time_preload |   time_generate |   time_ingest |   time_postload |   loading_pods |   threads | tenant_id   | type_tenants   |   num_tenants | vol_tenants   |   Throughput [SF/h] | loading_inherited   |
|:---------------|-----------------:|-----:|------------:|---------------:|----------------:|--------------:|----------------:|---------------:|----------:|:------------|:---------------|--------------:|:--------------|--------------------:|:--------------------|
| ClickHouse-1-1 |                1 |    1 |      490.00 |           1.00 |            9.00 |        234.00 |            1.00 |              4 |         0 |             | None           |             0 | False         |                7.35 | False               |

### Benchmarking

#### Per Connection

| connection           | phase            | job                |   experiment_run |   client |   benchmark_run |   child |   SF |   num_of_queries |   num_of_executions |   time [s] |   Geo Times [s] |   Power@Size [~Q/h] |   Throughput@Size |   tenant_id |
|:---------------------|:-----------------|:-------------------|-----------------:|---------:|----------------:|--------:|-----:|-----------------:|--------------------:|-----------:|----------------:|--------------------:|------------------:|------------:|
| clickhouse-1-1-1-1-1 | clickhouse-1-1-1 | clickhouse-1-1-1-1 |                1 |        1 |               1 |       1 | 1.00 |               43 |                 129 |         28 |            0.08 |            46762.47 |          16585.71 |          -1 |

#### Per Phase

| DBMS             | phase            |   experiment_run |   client |   benchmark_run |   pod_count |   SF |   num_of_queries |   num_of_executions |   time [s] |   Geo Times [s] |   Power@Size [~Q/h] |   Throughput@Size |   tenant_id |
|:-----------------|:-----------------|-----------------:|---------:|----------------:|------------:|-----:|-----------------:|--------------------:|-----------:|----------------:|--------------------:|------------------:|------------:|
| clickhouse-1-1-1 | clickhouse-1-1-1 |                1 |        1 |               1 |           1 | 1.00 |               43 |                 129 |         28 |            0.08 |            46762.47 |          16585.71 |          -1 |

#### Query Completion per Phase

| phase            |   pods | Q1 (ClickBench Q0)   | Q2 (ClickBench Q1)   | Q3 (ClickBench Q2)   | Q4 (ClickBench Q3)   | Q5 (ClickBench Q4)   | Q6 (ClickBench Q5)   | Q7 (ClickBench Q6)   | Q8 (ClickBench Q7)   | Q9 (ClickBench Q8)   | Q10 (ClickBench Q9)   | Q11 (ClickBench Q10)   | Q12 (ClickBench Q11)   | Q13 (ClickBench Q12)   | Q14 (ClickBench Q13)   | Q15 (ClickBench Q14)   | Q16 (ClickBench Q15)   | Q17 (ClickBench Q16)   | Q18 (ClickBench Q17)   | Q19 (ClickBench Q18)   | Q20 (ClickBench Q19)   | Q21 (ClickBench Q20)   | Q22 (ClickBench Q21)   | Q23 (ClickBench Q22)   | Q24 (ClickBench Q23)   | Q25 (ClickBench Q24)   | Q26 (ClickBench Q25)   | Q27 (ClickBench Q26)   | Q28 (ClickBench Q27)   | Q29 (ClickBench Q28)   | Q30 (ClickBench Q29)   | Q31 (ClickBench Q30)   | Q32 (ClickBench Q31)   | Q33 (ClickBench Q32)   | Q34 (ClickBench Q33)   | Q35 (ClickBench Q34)   | Q36 (ClickBench Q35)   | Q37 (ClickBench Q36)   | Q38 (ClickBench Q37)   | Q39 (ClickBench Q38)   | Q40 (ClickBench Q39)   | Q41 (ClickBench Q40)   | Q42 (ClickBench Q41)   | Q43 (ClickBench Q42)   | complete   |
|:-----------------|-------:|:---------------------|:---------------------|:---------------------|:---------------------|:---------------------|:---------------------|:---------------------|:---------------------|:---------------------|:----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------|
| clickhouse-1-1-1 |      1 | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                   | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | yes        |

Pods that completed each query, out of the pods the phase ran (`completed/pods`). Counted per phase, so a failure in one phase does not change another phase's row. `complete` = every pod completed every active query.

### ClickBench Runs [s]

| connection           |   queries run 1 |   run 1 sum [s] |   run 1 geo [s] |   queries hot |   hot sum [s] |   hot geo [s] |
|:---------------------|----------------:|----------------:|----------------:|--------------:|--------------:|--------------:|
| clickhouse-1-1-1-1-1 |              43 |           9.809 |           0.104 |            43 |         7.372 |         0.072 |

Run 1 = first run of each query, hot = smaller of runs 2 and 3 (missing unless both succeeded), as upstream ClickBench. No caches are dropped before run 1. Sum and geometric mean over the queries with a value; `queries` counts them.

### ClickBench Runs per Query [s]

| Queries              |   clickhouse-1-1-1-1-1 run 1 |   clickhouse-1-1-1-1-1 hot |
|:---------------------|-----------------------------:|---------------------------:|
| Q1 (ClickBench Q0)   |                        0.057 |                      0.004 |
| Q2 (ClickBench Q1)   |                        0.008 |                      0.004 |
| Q3 (ClickBench Q2)   |                        0.038 |                      0.030 |
| Q4 (ClickBench Q3)   |                        0.041 |                      0.026 |
| Q5 (ClickBench Q4)   |                        0.256 |                      0.152 |
| Q6 (ClickBench Q5)   |                        0.219 |                      0.196 |
| Q7 (ClickBench Q6)   |                        0.021 |                      0.012 |
| Q8 (ClickBench Q7)   |                        0.014 |                      0.013 |
| Q9 (ClickBench Q8)   |                        0.255 |                      0.226 |
| Q10 (ClickBench Q9)  |                        0.283 |                      0.253 |
| Q11 (ClickBench Q10) |                        0.091 |                      0.099 |
| Q12 (ClickBench Q11) |                        0.139 |                      0.096 |
| Q13 (ClickBench Q12) |                        0.155 |                      0.165 |
| Q14 (ClickBench Q13) |                        0.266 |                      0.240 |
| Q15 (ClickBench Q14) |                        0.220 |                      0.209 |
| Q16 (ClickBench Q15) |                        0.129 |                      0.126 |
| Q17 (ClickBench Q16) |                        0.451 |                      0.439 |
| Q18 (ClickBench Q17) |                        0.176 |                      0.178 |
| Q19 (ClickBench Q18) |                        0.855 |                      0.706 |
| Q20 (ClickBench Q19) |                        0.020 |                      0.005 |
| Q21 (ClickBench Q20) |                        0.575 |                      0.157 |
| Q22 (ClickBench Q21) |                        0.414 |                      0.058 |
| Q23 (ClickBench Q22) |                        0.589 |                      0.250 |
| Q24 (ClickBench Q23) |                        0.140 |                      0.043 |
| Q25 (ClickBench Q24) |                        0.028 |                      0.026 |
| Q26 (ClickBench Q25) |                        0.084 |                      0.079 |
| Q27 (ClickBench Q26) |                        0.027 |                      0.025 |
| Q28 (ClickBench Q27) |                        0.057 |                      0.054 |
| Q29 (ClickBench Q28) |                        0.963 |                      0.769 |
| Q30 (ClickBench Q29) |                        0.031 |                      0.030 |
| Q31 (ClickBench Q30) |                        0.133 |                      0.113 |
| Q32 (ClickBench Q31) |                        0.228 |                      0.129 |
| Q33 (ClickBench Q32) |                        0.752 |                      0.630 |
| Q34 (ClickBench Q33) |                        0.862 |                      0.723 |
| Q35 (ClickBench Q34) |                        0.791 |                      0.710 |
| Q36 (ClickBench Q35) |                        0.245 |                      0.229 |
| Q37 (ClickBench Q36) |                        0.030 |                      0.024 |
| Q38 (ClickBench Q37) |                        0.019 |                      0.018 |
| Q39 (ClickBench Q38) |                        0.017 |                      0.016 |
| Q40 (ClickBench Q39) |                        0.084 |                      0.068 |
| Q41 (ClickBench Q40) |                        0.018 |                      0.020 |
| Q42 (ClickBench Q41) |                        0.013 |                      0.012 |
| Q43 (ClickBench Q42) |                        0.018 |                      0.010 |

### Latency of Timer Execution [ms]
| Queries              |   clickhouse-1-1-1-1-1 |
|:---------------------|-----------------------:|
| Q1 (ClickBench Q0)   |                  21.87 |
| Q2 (ClickBench Q1)   |                   5.47 |
| Q3 (ClickBench Q2)   |                  32.73 |
| Q4 (ClickBench Q3)   |                  32.88 |
| Q5 (ClickBench Q4)   |                 197.00 |
| Q6 (ClickBench Q5)   |                 204.39 |
| Q7 (ClickBench Q6)   |                  15.60 |
| Q8 (ClickBench Q7)   |                  13.58 |
| Q9 (ClickBench Q8)   |                 251.92 |
| Q10 (ClickBench Q9)  |                 275.77 |
| Q11 (ClickBench Q10) |                  99.40 |
| Q12 (ClickBench Q11) |                 113.12 |
| Q13 (ClickBench Q12) |                 174.98 |
| Q14 (ClickBench Q13) |                 252.65 |
| Q15 (ClickBench Q14) |                 214.97 |
| Q16 (ClickBench Q15) |                 127.33 |
| Q17 (ClickBench Q16) |                 443.15 |
| Q18 (ClickBench Q17) |                 177.79 |
| Q19 (ClickBench Q18) |                 782.93 |
| Q20 (ClickBench Q19) |                  10.76 |
| Q21 (ClickBench Q20) |                 301.10 |
| Q22 (ClickBench Q21) |                 176.86 |
| Q23 (ClickBench Q22) |                 364.82 |
| Q24 (ClickBench Q23) |                  78.00 |
| Q25 (ClickBench Q24) |                  26.58 |
| Q26 (ClickBench Q25) |                  80.86 |
| Q27 (ClickBench Q26) |                  27.58 |
| Q28 (ClickBench Q27) |                  55.50 |
| Q29 (ClickBench Q28) |                 839.16 |
| Q30 (ClickBench Q29) |                  30.24 |
| Q31 (ClickBench Q30) |                 122.86 |
| Q32 (ClickBench Q31) |                 166.23 |
| Q33 (ClickBench Q32) |                 679.66 |
| Q34 (ClickBench Q33) |                 843.70 |
| Q35 (ClickBench Q34) |                 762.31 |
| Q36 (ClickBench Q35) |                 234.92 |
| Q37 (ClickBench Q36) |                  26.34 |
| Q38 (ClickBench Q37) |                  18.17 |
| Q39 (ClickBench Q38) |                  16.85 |
| Q40 (ClickBench Q39) |                  75.51 |
| Q41 (ClickBench Q40) |                  20.56 |
| Q42 (ClickBench Q41) |                  12.35 |
| Q43 (ClickBench Q42) |                  13.28 |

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
* Duration: 3514s 
* Code: 1796915748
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
  * disk:1191023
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
    * code:1796915748

### Ingestion
* MonetDB-1: 4 of 4 units ok

### SUT Container Restarts
* bexhoma-sut-monetdb-1-1796915748-7578bfcc6-hf7pq: 0

### Workflow

#### Actual

* DBMS MonetDB-1 - Experiment 1 Client 1: clickbench (1 pods)

#### Planned

* DBMS MonetDB-1 - Experiment 1 Client 1: clickbench (1 pods)

### Loading

#### Per Run

| DBMS        |   experiment_run |   SF |   time_load |   time_preload |   time_generate |   time_ingest |   time_postload |   loading_pods |   threads | tenant_id   | type_tenants   |   num_tenants | vol_tenants   |   Throughput [SF/h] | loading_inherited   |
|:------------|-----------------:|-----:|------------:|---------------:|----------------:|--------------:|----------------:|---------------:|----------:|:------------|:---------------|--------------:|:--------------|--------------------:|:--------------------|
| MonetDB-1-1 |                1 |    1 |     3048.00 |           2.00 |            8.00 |       2850.00 |            1.00 |              4 |         0 |             | None           |             0 | False         |                1.18 | False               |

### Benchmarking

#### Per Connection

| connection        | phase         | job             |   experiment_run |   client |   benchmark_run |   child |   SF |   num_of_queries |   num_of_executions |   time [s] |   Geo Times [s] |   Power@Size [~Q/h] |   Throughput@Size |   tenant_id |
|:------------------|:--------------|:----------------|-----------------:|---------:|----------------:|--------:|-----:|-----------------:|--------------------:|-----------:|----------------:|--------------------:|------------------:|------------:|
| monetdb-1-1-1-1-1 | monetdb-1-1-1 | monetdb-1-1-1-1 |                1 |        1 |               1 |       1 | 1.00 |               43 |                  43 |        260 |            1.80 |             2003.49 |            595.38 |          -1 |

#### Per Phase

| DBMS          | phase         |   experiment_run |   client |   benchmark_run |   pod_count |   SF |   num_of_queries |   num_of_executions |   time [s] |   Geo Times [s] |   Power@Size [~Q/h] |   Throughput@Size |   tenant_id |
|:--------------|:--------------|-----------------:|---------:|----------------:|------------:|-----:|-----------------:|--------------------:|-----------:|----------------:|--------------------:|------------------:|------------:|
| monetdb-1-1-1 | monetdb-1-1-1 |                1 |        1 |               1 |           1 | 1.00 |               43 |                  43 |        260 |            1.80 |             2003.49 |            595.38 |          -1 |

#### Query Completion per Phase

| phase         |   pods | Q1 (ClickBench Q0)   | Q2 (ClickBench Q1)   | Q3 (ClickBench Q2)   | Q4 (ClickBench Q3)   | Q5 (ClickBench Q4)   | Q6 (ClickBench Q5)   | Q7 (ClickBench Q6)   | Q8 (ClickBench Q7)   | Q9 (ClickBench Q8)   | Q10 (ClickBench Q9)   | Q11 (ClickBench Q10)   | Q12 (ClickBench Q11)   | Q13 (ClickBench Q12)   | Q14 (ClickBench Q13)   | Q15 (ClickBench Q14)   | Q16 (ClickBench Q15)   | Q17 (ClickBench Q16)   | Q18 (ClickBench Q17)   | Q19 (ClickBench Q18)   | Q20 (ClickBench Q19)   | Q21 (ClickBench Q20)   | Q22 (ClickBench Q21)   | Q23 (ClickBench Q22)   | Q24 (ClickBench Q23)   | Q25 (ClickBench Q24)   | Q26 (ClickBench Q25)   | Q27 (ClickBench Q26)   | Q28 (ClickBench Q27)   | Q29 (ClickBench Q28)   | Q30 (ClickBench Q29)   | Q31 (ClickBench Q30)   | Q32 (ClickBench Q31)   | Q33 (ClickBench Q32)   | Q34 (ClickBench Q33)   | Q35 (ClickBench Q34)   | Q36 (ClickBench Q35)   | Q37 (ClickBench Q36)   | Q38 (ClickBench Q37)   | Q39 (ClickBench Q38)   | Q40 (ClickBench Q39)   | Q41 (ClickBench Q40)   | Q42 (ClickBench Q41)   | Q43 (ClickBench Q42)   | complete   |
|:--------------|-------:|:---------------------|:---------------------|:---------------------|:---------------------|:---------------------|:---------------------|:---------------------|:---------------------|:---------------------|:----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------|
| monetdb-1-1-1 |      1 | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                   | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | yes        |

Pods that completed each query, out of the pods the phase ran (`completed/pods`). Counted per phase, so a failure in one phase does not change another phase's row. `complete` = every pod completed every active query.

### ClickBench Runs [s]

| connection        |   queries run 1 |   run 1 sum [s] |   run 1 geo [s] |
|:------------------|----------------:|----------------:|----------------:|
| monetdb-1-1-1-1-1 |              43 |         254.624 |           1.797 |

Run 1 = first run of each query; the queries ran fewer than three times (-xqr), so there is no hot run. No caches are dropped before run 1. Sum and geometric mean over the queries with a value; `queries` counts them.

### ClickBench Runs per Query [s]

| Queries              |   monetdb-1-1-1-1-1 run 1 |
|:---------------------|--------------------------:|
| Q1 (ClickBench Q0)   |                     0.075 |
| Q2 (ClickBench Q1)   |                     0.203 |
| Q3 (ClickBench Q2)   |                     0.270 |
| Q4 (ClickBench Q3)   |                     0.088 |
| Q5 (ClickBench Q4)   |                     4.031 |
| Q6 (ClickBench Q5)   |                     4.583 |
| Q7 (ClickBench Q6)   |                     0.075 |
| Q8 (ClickBench Q7)   |                     0.338 |
| Q9 (ClickBench Q8)   |                     3.710 |
| Q10 (ClickBench Q9)  |                     6.049 |
| Q11 (ClickBench Q10) |                     0.522 |
| Q12 (ClickBench Q11) |                     0.691 |
| Q13 (ClickBench Q12) |                     2.844 |
| Q14 (ClickBench Q13) |                     6.409 |
| Q15 (ClickBench Q14) |                     2.932 |
| Q16 (ClickBench Q15) |                     2.159 |
| Q17 (ClickBench Q16) |                     7.451 |
| Q18 (ClickBench Q17) |                     7.268 |
| Q19 (ClickBench Q18) |                    14.441 |
| Q20 (ClickBench Q19) |                     0.174 |
| Q21 (ClickBench Q20) |                     1.616 |
| Q22 (ClickBench Q21) |                     0.662 |
| Q23 (ClickBench Q22) |                     0.739 |
| Q24 (ClickBench Q23) |                    45.413 |
| Q25 (ClickBench Q24) |                     0.499 |
| Q26 (ClickBench Q25) |                     0.412 |
| Q27 (ClickBench Q26) |                     0.405 |
| Q28 (ClickBench Q27) |                     4.326 |
| Q29 (ClickBench Q28) |                    27.070 |
| Q30 (ClickBench Q29) |                    19.187 |
| Q31 (ClickBench Q30) |                     2.300 |
| Q32 (ClickBench Q31) |                     2.490 |
| Q33 (ClickBench Q32) |                    16.995 |
| Q34 (ClickBench Q33) |                    27.121 |
| Q35 (ClickBench Q34) |                    25.531 |
| Q36 (ClickBench Q35) |                     7.976 |
| Q37 (ClickBench Q36) |                     0.913 |
| Q38 (ClickBench Q37) |                     0.875 |
| Q39 (ClickBench Q38) |                     0.858 |
| Q40 (ClickBench Q39) |                     2.070 |
| Q41 (ClickBench Q40) |                     0.994 |
| Q42 (ClickBench Q41) |                     1.174 |
| Q43 (ClickBench Q42) |                     0.683 |

### Latency of Timer Execution [ms]
| Queries              |   monetdb-1-1-1-1-1 |
|:---------------------|--------------------:|
| Q1 (ClickBench Q0)   |               74.53 |
| Q2 (ClickBench Q1)   |              203.06 |
| Q3 (ClickBench Q2)   |              269.71 |
| Q4 (ClickBench Q3)   |               88.20 |
| Q5 (ClickBench Q4)   |             4031.39 |
| Q6 (ClickBench Q5)   |             4582.93 |
| Q7 (ClickBench Q6)   |               75.19 |
| Q8 (ClickBench Q7)   |              337.52 |
| Q9 (ClickBench Q8)   |             3710.21 |
| Q10 (ClickBench Q9)  |             6049.38 |
| Q11 (ClickBench Q10) |              521.75 |
| Q12 (ClickBench Q11) |              691.33 |
| Q13 (ClickBench Q12) |             2843.76 |
| Q14 (ClickBench Q13) |             6409.21 |
| Q15 (ClickBench Q14) |             2932.01 |
| Q16 (ClickBench Q15) |             2158.64 |
| Q17 (ClickBench Q16) |             7450.89 |
| Q18 (ClickBench Q17) |             7267.98 |
| Q19 (ClickBench Q18) |            14440.90 |
| Q20 (ClickBench Q19) |              174.27 |
| Q21 (ClickBench Q20) |             1616.24 |
| Q22 (ClickBench Q21) |              661.90 |
| Q23 (ClickBench Q22) |              739.40 |
| Q24 (ClickBench Q23) |            45413.08 |
| Q25 (ClickBench Q24) |              498.52 |
| Q26 (ClickBench Q25) |              411.90 |
| Q27 (ClickBench Q26) |              405.48 |
| Q28 (ClickBench Q27) |             4326.06 |
| Q29 (ClickBench Q28) |            27069.63 |
| Q30 (ClickBench Q29) |            19186.72 |
| Q31 (ClickBench Q30) |             2299.92 |
| Q32 (ClickBench Q31) |             2490.41 |
| Q33 (ClickBench Q32) |            16995.25 |
| Q34 (ClickBench Q33) |            27120.95 |
| Q35 (ClickBench Q34) |            25531.14 |
| Q36 (ClickBench Q35) |             7975.58 |
| Q37 (ClickBench Q36) |              913.47 |
| Q38 (ClickBench Q37) |              875.07 |
| Q39 (ClickBench Q38) |              858.12 |
| Q40 (ClickBench Q39) |             2069.83 |
| Q41 (ClickBench Q40) |              994.44 |
| Q42 (ClickBench Q41) |             1174.31 |
| Q43 (ClickBench Q42) |              683.34 |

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
* Duration: 3246s 
* Code: 1796919298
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
  * disk:1201274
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
    * code:1796919298

### Ingestion
* MariaDBCS-1: 1 of 1 units ok

### SUT Container Restarts
* bexhoma-sut-mariadbcs-1-1796919298-795ff67dcb-tgvb7: 0

### Workflow

#### Actual

* DBMS MariaDBCS-1 - Experiment 1 Client 1: clickbench (1 pods)

#### Planned

* DBMS MariaDBCS-1 - Experiment 1 Client 1: clickbench (1 pods)

### Loading

#### Per Run

| DBMS          |   experiment_run |   SF |   time_load |   time_preload |   time_generate |   time_ingest |   time_postload |   loading_pods |   threads | tenant_id   | type_tenants   |   num_tenants | vol_tenants   |   Throughput [SF/h] | loading_inherited   |
|:--------------|-----------------:|-----:|------------:|---------------:|----------------:|--------------:|----------------:|---------------:|----------:|:------------|:---------------|--------------:|:--------------|--------------------:|:--------------------|
| MariaDBCS-1-1 |                1 |    1 |     1783.00 |           2.00 |            0.00 |       1775.00 |            3.00 |              1 |         0 |             | None           |             0 | False         |                2.02 | False               |

### Benchmarking

#### Per Connection

| connection          | phase           | job               |   experiment_run |   client |   benchmark_run |   child |   SF |   num_of_queries |   num_of_executions |   time [s] |   Geo Times [s] |   Power@Size [~Q/h] |   Throughput@Size |   tenant_id |
|:--------------------|:----------------|:------------------|-----------------:|---------:|----------------:|--------:|-----:|-----------------:|--------------------:|-----------:|----------------:|--------------------:|------------------:|------------:|
| mariadbcs-1-1-1-1-1 | mariadbcs-1-1-1 | mariadbcs-1-1-1-1 |                1 |        1 |               1 |       1 | 1.00 |               43 |                  43 |       1265 |            7.16 |              503.86 |            122.37 |          -1 |

#### Per Phase

| DBMS            | phase           |   experiment_run |   client |   benchmark_run |   pod_count |   SF |   num_of_queries |   num_of_executions |   time [s] |   Geo Times [s] |   Power@Size [~Q/h] |   Throughput@Size |   tenant_id |
|:----------------|:----------------|-----------------:|---------:|----------------:|------------:|-----:|-----------------:|--------------------:|-----------:|----------------:|--------------------:|------------------:|------------:|
| mariadbcs-1-1-1 | mariadbcs-1-1-1 |                1 |        1 |               1 |           1 | 1.00 |               43 |                  43 |       1265 |            7.16 |              503.86 |            122.37 |          -1 |

#### Query Completion per Phase

| phase           |   pods | Q1 (ClickBench Q0)   | Q2 (ClickBench Q1)   | Q3 (ClickBench Q2)   | Q4 (ClickBench Q3)   | Q5 (ClickBench Q4)   | Q6 (ClickBench Q5)   | Q7 (ClickBench Q6)   | Q8 (ClickBench Q7)   | Q9 (ClickBench Q8)   | Q10 (ClickBench Q9)   | Q11 (ClickBench Q10)   | Q12 (ClickBench Q11)   | Q13 (ClickBench Q12)   | Q14 (ClickBench Q13)   | Q15 (ClickBench Q14)   | Q16 (ClickBench Q15)   | Q17 (ClickBench Q16)   | Q18 (ClickBench Q17)   | Q19 (ClickBench Q18)   | Q20 (ClickBench Q19)   | Q21 (ClickBench Q20)   | Q22 (ClickBench Q21)   | Q23 (ClickBench Q22)   | Q24 (ClickBench Q23)   | Q25 (ClickBench Q24)   | Q26 (ClickBench Q25)   | Q27 (ClickBench Q26)   | Q28 (ClickBench Q27)   | Q29 (ClickBench Q28)   | Q30 (ClickBench Q29)   | Q31 (ClickBench Q30)   | Q32 (ClickBench Q31)   | Q33 (ClickBench Q32)   | Q34 (ClickBench Q33)   | Q35 (ClickBench Q34)   | Q36 (ClickBench Q35)   | Q37 (ClickBench Q36)   | Q38 (ClickBench Q37)   | Q39 (ClickBench Q38)   | Q40 (ClickBench Q39)   | Q41 (ClickBench Q40)   | Q42 (ClickBench Q41)   | Q43 (ClickBench Q42)   | complete   |
|:----------------|-------:|:---------------------|:---------------------|:---------------------|:---------------------|:---------------------|:---------------------|:---------------------|:---------------------|:---------------------|:----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------|
| mariadbcs-1-1-1 |      1 | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                   | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | yes        |

Pods that completed each query, out of the pods the phase ran (`completed/pods`). Counted per phase, so a failure in one phase does not change another phase's row. `complete` = every pod completed every active query.

### ClickBench Runs [s]

| connection          |   queries run 1 |   run 1 sum [s] |   run 1 geo [s] |
|:--------------------|----------------:|----------------:|----------------:|
| mariadbcs-1-1-1-1-1 |              43 |        1262.487 |           7.145 |

Run 1 = first run of each query; the queries ran fewer than three times (-xqr), so there is no hot run. No caches are dropped before run 1. Sum and geometric mean over the queries with a value; `queries` counts them.

### ClickBench Runs per Query [s]

| Queries              |   mariadbcs-1-1-1-1-1 run 1 |
|:---------------------|----------------------------:|
| Q1 (ClickBench Q0)   |                       0.744 |
| Q2 (ClickBench Q1)   |                       0.257 |
| Q3 (ClickBench Q2)   |                       0.999 |
| Q4 (ClickBench Q3)   |                       0.807 |
| Q5 (ClickBench Q4)   |                       1.842 |
| Q6 (ClickBench Q5)   |                       3.665 |
| Q7 (ClickBench Q6)   |                       0.720 |
| Q8 (ClickBench Q7)   |                       0.382 |
| Q9 (ClickBench Q8)   |                       5.974 |
| Q10 (ClickBench Q9)  |                      18.990 |
| Q11 (ClickBench Q10) |                       7.314 |
| Q12 (ClickBench Q11) |                      10.494 |
| Q13 (ClickBench Q12) |                      62.306 |
| Q14 (ClickBench Q13) |                      75.704 |
| Q15 (ClickBench Q14) |                      78.792 |
| Q16 (ClickBench Q15) |                       3.681 |
| Q17 (ClickBench Q16) |                       7.811 |
| Q18 (ClickBench Q17) |                       5.068 |
| Q19 (ClickBench Q18) |                      19.456 |
| Q20 (ClickBench Q19) |                       0.292 |
| Q21 (ClickBench Q20) |                      23.418 |
| Q22 (ClickBench Q21) |                      41.763 |
| Q23 (ClickBench Q22) |                      52.646 |
| Q24 (ClickBench Q23) |                     160.845 |
| Q25 (ClickBench Q24) |                      67.078 |
| Q26 (ClickBench Q25) |                      74.109 |
| Q27 (ClickBench Q26) |                      70.391 |
| Q28 (ClickBench Q27) |                      23.935 |
| Q29 (ClickBench Q28) |                     157.899 |
| Q30 (ClickBench Q29) |                      59.205 |
| Q31 (ClickBench Q30) |                      75.635 |
| Q32 (ClickBench Q31) |                      81.190 |
| Q33 (ClickBench Q32) |                      30.136 |
| Q34 (ClickBench Q33) |                      12.595 |
| Q35 (ClickBench Q34) |                      11.940 |
| Q36 (ClickBench Q35) |                       4.447 |
| Q37 (ClickBench Q36) |                       1.513 |
| Q38 (ClickBench Q37) |                       6.263 |
| Q39 (ClickBench Q38) |                       0.285 |
| Q40 (ClickBench Q39) |                       0.901 |
| Q41 (ClickBench Q40) |                       0.293 |
| Q42 (ClickBench Q41) |                       0.293 |
| Q43 (ClickBench Q42) |                       0.410 |

### Latency of Timer Execution [ms]
| Queries              |   mariadbcs-1-1-1-1-1 |
|:---------------------|----------------------:|
| Q1 (ClickBench Q0)   |                743.88 |
| Q2 (ClickBench Q1)   |                256.61 |
| Q3 (ClickBench Q2)   |                999.36 |
| Q4 (ClickBench Q3)   |                806.91 |
| Q5 (ClickBench Q4)   |               1841.87 |
| Q6 (ClickBench Q5)   |               3664.84 |
| Q7 (ClickBench Q6)   |                719.79 |
| Q8 (ClickBench Q7)   |                382.39 |
| Q9 (ClickBench Q8)   |               5973.78 |
| Q10 (ClickBench Q9)  |              18989.86 |
| Q11 (ClickBench Q10) |               7314.16 |
| Q12 (ClickBench Q11) |              10493.70 |
| Q13 (ClickBench Q12) |              62305.66 |
| Q14 (ClickBench Q13) |              75703.79 |
| Q15 (ClickBench Q14) |              78791.91 |
| Q16 (ClickBench Q15) |               3681.26 |
| Q17 (ClickBench Q16) |               7811.19 |
| Q18 (ClickBench Q17) |               5068.08 |
| Q19 (ClickBench Q18) |              19456.40 |
| Q20 (ClickBench Q19) |                292.50 |
| Q21 (ClickBench Q20) |              23418.01 |
| Q22 (ClickBench Q21) |              41762.80 |
| Q23 (ClickBench Q22) |              52646.06 |
| Q24 (ClickBench Q23) |             160844.61 |
| Q25 (ClickBench Q24) |              67077.68 |
| Q26 (ClickBench Q25) |              74109.21 |
| Q27 (ClickBench Q26) |              70391.48 |
| Q28 (ClickBench Q27) |              23935.23 |
| Q29 (ClickBench Q28) |             157898.69 |
| Q30 (ClickBench Q29) |              59205.14 |
| Q31 (ClickBench Q30) |              75634.92 |
| Q32 (ClickBench Q31) |              81189.83 |
| Q33 (ClickBench Q32) |              30135.53 |
| Q34 (ClickBench Q33) |              12594.89 |
| Q35 (ClickBench Q34) |              11940.29 |
| Q36 (ClickBench Q35) |               4447.20 |
| Q37 (ClickBench Q36) |               1512.95 |
| Q38 (ClickBench Q37) |               6262.58 |
| Q39 (ClickBench Q38) |                284.60 |
| Q40 (ClickBench Q39) |                901.18 |
| Q41 (ClickBench Q40) |                293.10 |
| Q42 (ClickBench Q41) |                292.74 |
| Q43 (ClickBench Q42) |                410.28 |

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
* Duration: 698s 
* Code: 1796922579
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
  * disk:1228855
  * datadisk:41902
  * cpu_list:0-223
  * requests_cpu:16
  * requests_memory:32Gi
  * limits_cpu:16
  * limits_memory:32Gi
  * resources_total: 16.0 CPU, 32.0 GiB RAM requested in 1 pods
    * sut: 1 x, 16.0 CPU, 32.0 GiB RAM
  * load_durability: relaxed
  * eval_parameters
    * code:1796922579

### Ingestion
* StarRocks-1: 4 of 4 units ok

### SUT Container Restarts
* bexhoma-sut-starrocks-1-1796922579-7f765b465c-gfzgw: 0

### Workflow

#### Actual

* DBMS StarRocks-1 - Experiment 1 Client 1: clickbench (1 pods)

#### Planned

* DBMS StarRocks-1 - Experiment 1 Client 1: clickbench (1 pods)

### Loading

#### Per Run

| DBMS          |   experiment_run |   SF |   time_load |   time_preload |   time_generate |   time_ingest |   time_postload |   loading_pods |   threads | tenant_id   | type_tenants   |   num_tenants | vol_tenants   |   Throughput [SF/h] | loading_inherited   |
|:--------------|-----------------:|-----:|------------:|---------------:|----------------:|--------------:|----------------:|---------------:|----------:|:------------|:---------------|--------------:|:--------------|--------------------:|:--------------------|
| StarRocks-1-1 |                1 |    1 |      404.00 |           1.00 |            6.00 |        224.00 |            1.00 |              4 |         0 |             | None           |             0 | False         |                8.91 | False               |

### Benchmarking

#### Per Connection

| connection          | phase           | job               |   experiment_run |   client |   benchmark_run |   child |   SF |   num_of_queries |   num_of_executions |   time [s] |   Geo Times [s] |   Power@Size [~Q/h] |   Throughput@Size |   tenant_id |
|:--------------------|:----------------|:------------------|-----------------:|---------:|----------------:|--------:|-----:|-----------------:|--------------------:|-----------:|----------------:|--------------------:|------------------:|------------:|
| starrocks-1-1-1-1-1 | starrocks-1-1-1 | starrocks-1-1-1-1 |                1 |        1 |               1 |       1 | 1.00 |               43 |                  43 |         31 |            0.21 |            17212.05 |           4993.55 |          -1 |

#### Per Phase

| DBMS            | phase           |   experiment_run |   client |   benchmark_run |   pod_count |   SF |   num_of_queries |   num_of_executions |   time [s] |   Geo Times [s] |   Power@Size [~Q/h] |   Throughput@Size |   tenant_id |
|:----------------|:----------------|-----------------:|---------:|----------------:|------------:|-----:|-----------------:|--------------------:|-----------:|----------------:|--------------------:|------------------:|------------:|
| starrocks-1-1-1 | starrocks-1-1-1 |                1 |        1 |               1 |           1 | 1.00 |               43 |                  43 |         31 |            0.21 |            17212.05 |           4993.55 |          -1 |

#### Query Completion per Phase

| phase           |   pods | Q1 (ClickBench Q0)   | Q2 (ClickBench Q1)   | Q3 (ClickBench Q2)   | Q4 (ClickBench Q3)   | Q5 (ClickBench Q4)   | Q6 (ClickBench Q5)   | Q7 (ClickBench Q6)   | Q8 (ClickBench Q7)   | Q9 (ClickBench Q8)   | Q10 (ClickBench Q9)   | Q11 (ClickBench Q10)   | Q12 (ClickBench Q11)   | Q13 (ClickBench Q12)   | Q14 (ClickBench Q13)   | Q15 (ClickBench Q14)   | Q16 (ClickBench Q15)   | Q17 (ClickBench Q16)   | Q18 (ClickBench Q17)   | Q19 (ClickBench Q18)   | Q20 (ClickBench Q19)   | Q21 (ClickBench Q20)   | Q22 (ClickBench Q21)   | Q23 (ClickBench Q22)   | Q24 (ClickBench Q23)   | Q25 (ClickBench Q24)   | Q26 (ClickBench Q25)   | Q27 (ClickBench Q26)   | Q28 (ClickBench Q27)   | Q29 (ClickBench Q28)   | Q30 (ClickBench Q29)   | Q31 (ClickBench Q30)   | Q32 (ClickBench Q31)   | Q33 (ClickBench Q32)   | Q34 (ClickBench Q33)   | Q35 (ClickBench Q34)   | Q36 (ClickBench Q35)   | Q37 (ClickBench Q36)   | Q38 (ClickBench Q37)   | Q39 (ClickBench Q38)   | Q40 (ClickBench Q39)   | Q41 (ClickBench Q40)   | Q42 (ClickBench Q41)   | Q43 (ClickBench Q42)   | complete   |
|:----------------|-------:|:---------------------|:---------------------|:---------------------|:---------------------|:---------------------|:---------------------|:---------------------|:---------------------|:---------------------|:----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------|
| starrocks-1-1-1 |      1 | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                   | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | yes        |

Pods that completed each query, out of the pods the phase ran (`completed/pods`). Counted per phase, so a failure in one phase does not change another phase's row. `complete` = every pod completed every active query.

### ClickBench Runs [s]

| connection          |   queries run 1 |   run 1 sum [s] |   run 1 geo [s] |
|:--------------------|----------------:|----------------:|----------------:|
| starrocks-1-1-1-1-1 |              43 |          26.252 |           0.209 |

Run 1 = first run of each query; the queries ran fewer than three times (-xqr), so there is no hot run. No caches are dropped before run 1. Sum and geometric mean over the queries with a value; `queries` counts them.

### ClickBench Runs per Query [s]

| Queries              |   starrocks-1-1-1-1-1 run 1 |
|:---------------------|----------------------------:|
| Q1 (ClickBench Q0)   |                       0.083 |
| Q2 (ClickBench Q1)   |                       0.072 |
| Q3 (ClickBench Q2)   |                       0.063 |
| Q4 (ClickBench Q3)   |                       0.150 |
| Q5 (ClickBench Q4)   |                       0.260 |
| Q6 (ClickBench Q5)   |                       0.605 |
| Q7 (ClickBench Q6)   |                       0.036 |
| Q8 (ClickBench Q7)   |                       0.047 |
| Q9 (ClickBench Q8)   |                       0.285 |
| Q10 (ClickBench Q9)  |                       0.435 |
| Q11 (ClickBench Q10) |                       0.164 |
| Q12 (ClickBench Q11) |                       0.138 |
| Q13 (ClickBench Q12) |                       0.402 |
| Q14 (ClickBench Q13) |                       0.482 |
| Q15 (ClickBench Q14) |                       0.522 |
| Q16 (ClickBench Q15) |                       0.257 |
| Q17 (ClickBench Q16) |                       0.780 |
| Q18 (ClickBench Q17) |                       0.067 |
| Q19 (ClickBench Q18) |                       1.506 |
| Q20 (ClickBench Q19) |                       0.015 |
| Q21 (ClickBench Q20) |                       0.586 |
| Q22 (ClickBench Q21) |                       0.533 |
| Q23 (ClickBench Q22) |                       1.331 |
| Q24 (ClickBench Q23) |                       0.981 |
| Q25 (ClickBench Q24) |                       0.038 |
| Q26 (ClickBench Q25) |                       0.095 |
| Q27 (ClickBench Q26) |                       0.030 |
| Q28 (ClickBench Q27) |                       0.610 |
| Q29 (ClickBench Q28) |                       5.135 |
| Q30 (ClickBench Q29) |                       0.079 |
| Q31 (ClickBench Q30) |                       0.242 |
| Q32 (ClickBench Q31) |                       0.409 |
| Q33 (ClickBench Q32) |                       2.656 |
| Q34 (ClickBench Q33) |                       3.404 |
| Q35 (ClickBench Q34) |                       2.969 |
| Q36 (ClickBench Q35) |                       0.452 |
| Q37 (ClickBench Q36) |                       0.053 |
| Q38 (ClickBench Q37) |                       0.047 |
| Q39 (ClickBench Q38) |                       0.035 |
| Q40 (ClickBench Q39) |                       0.088 |
| Q41 (ClickBench Q40) |                       0.043 |
| Q42 (ClickBench Q41) |                       0.036 |
| Q43 (ClickBench Q42) |                       0.030 |

### Latency of Timer Execution [ms]
| Queries              |   starrocks-1-1-1-1-1 |
|:---------------------|----------------------:|
| Q1 (ClickBench Q0)   |                 83.32 |
| Q2 (ClickBench Q1)   |                 71.67 |
| Q3 (ClickBench Q2)   |                 63.42 |
| Q4 (ClickBench Q3)   |                150.41 |
| Q5 (ClickBench Q4)   |                259.94 |
| Q6 (ClickBench Q5)   |                605.08 |
| Q7 (ClickBench Q6)   |                 36.45 |
| Q8 (ClickBench Q7)   |                 46.76 |
| Q9 (ClickBench Q8)   |                285.08 |
| Q10 (ClickBench Q9)  |                435.42 |
| Q11 (ClickBench Q10) |                164.09 |
| Q12 (ClickBench Q11) |                138.00 |
| Q13 (ClickBench Q12) |                401.59 |
| Q14 (ClickBench Q13) |                481.54 |
| Q15 (ClickBench Q14) |                521.89 |
| Q16 (ClickBench Q15) |                256.84 |
| Q17 (ClickBench Q16) |                780.34 |
| Q18 (ClickBench Q17) |                 66.71 |
| Q19 (ClickBench Q18) |               1506.37 |
| Q20 (ClickBench Q19) |                 14.80 |
| Q21 (ClickBench Q20) |                585.68 |
| Q22 (ClickBench Q21) |                533.37 |
| Q23 (ClickBench Q22) |               1330.58 |
| Q24 (ClickBench Q23) |                980.92 |
| Q25 (ClickBench Q24) |                 37.53 |
| Q26 (ClickBench Q25) |                 95.16 |
| Q27 (ClickBench Q26) |                 30.00 |
| Q28 (ClickBench Q27) |                610.45 |
| Q29 (ClickBench Q28) |               5134.90 |
| Q30 (ClickBench Q29) |                 79.38 |
| Q31 (ClickBench Q30) |                242.34 |
| Q32 (ClickBench Q31) |                408.62 |
| Q33 (ClickBench Q32) |               2655.68 |
| Q34 (ClickBench Q33) |               3404.05 |
| Q35 (ClickBench Q34) |               2969.35 |
| Q36 (ClickBench Q35) |                452.36 |
| Q37 (ClickBench Q36) |                 52.58 |
| Q38 (ClickBench Q37) |                 46.51 |
| Q39 (ClickBench Q38) |                 35.16 |
| Q40 (ClickBench Q39) |                 87.83 |
| Q41 (ClickBench Q40) |                 43.37 |
| Q42 (ClickBench Q41) |                 36.05 |
| Q43 (ClickBench Q42) |                 30.23 |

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
* Code: 1796923322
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
  * disk:1215842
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
    * disk:277680
    * datadisk:1
    * cpu_list:0-127
  * worker 0
    * RAM:1081742733312
    * CPU:AMD EPYC 7502 32-Core Processor
    * Cores:128
    * host:6.8.0-146-generic
    * node:cl-worker29
    * disk:277761
    * datadisk:26064
    * cpu_list:0-127
  * worker 1
    * RAM:1081853997056
    * CPU:Intel(R) Xeon(R) Gold 6438Y+
    * Cores:128
    * host:6.8.0-137-generic
    * node:cl-worker37
    * disk:655035
    * datadisk:25426
    * cpu_list:0-127
  * worker 2
    * RAM:2164173156352
    * CPU:INTEL(R) XEON(R) PLATINUM 8570
    * Cores:224
    * host:6.8.0-147-generic
    * node:cl-worker36
    * disk:1216523
    * datadisk:27740
    * cpu_list:0-223
  * resources_total: 49.25 CPU, 100.5 GiB RAM requested in 5 pods
    * fe: 1 x, 1.0 CPU, 4.0 GiB RAM
    * worker: 3 x, 48.0 CPU, 96.0 GiB RAM
    * sut: 1 x, 0.25 CPU, 0.5 GiB RAM
  * load_durability: relaxed
  * eval_parameters
    * code:1796923322
    * BEXHOMA_WORKERS:3

### Ingestion
* StarRocksCluster-1: 4 of 4 units ok

### SUT Container Restarts
* bexhoma-sut-starrockscluster-1-1796923322-5c79dcd8bb-5cplr: 0
* bx-fe-src-1-1796923322-0: 0
* bx-w-src-1-1796923322-0: 0
* bx-w-src-1-1796923322-1: 0
* bx-w-src-1-1796923322-2: 0

### Workflow

#### Actual

* DBMS StarRocksCluster-1 - Experiment 1 Client 1: clickbench (1 pods)

#### Planned

* DBMS StarRocksCluster-1 - Experiment 1 Client 1: clickbench (1 pods)

### Loading

#### Per Run

| DBMS                 |   experiment_run |   SF |   time_load |   time_preload |   time_generate |   time_ingest |   time_postload |   loading_pods |   threads | tenant_id   | type_tenants   |   num_tenants | vol_tenants   |   Throughput [SF/h] | loading_inherited   |
|:---------------------|-----------------:|-----:|------------:|---------------:|----------------:|--------------:|----------------:|---------------:|----------:|:------------|:---------------|--------------:|:--------------|--------------------:|:--------------------|
| StarRocksCluster-1-1 |                1 |    1 |      473.00 |           2.00 |            3.00 |        293.00 |            3.00 |              4 |         0 |             | None           |             0 | False         |                7.61 | False               |

### Benchmarking

#### Per Connection

| connection                 | phase                  | job                      |   experiment_run |   client |   benchmark_run |   child |   SF |   num_of_queries |   num_of_executions |   time [s] |   Geo Times [s] |   Power@Size [~Q/h] |   Throughput@Size |   tenant_id |
|:---------------------------|:-----------------------|:-------------------------|-----------------:|---------:|----------------:|--------:|-----:|-----------------:|--------------------:|-----------:|----------------:|--------------------:|------------------:|------------:|
| starrockscluster-1-1-1-1-1 | starrockscluster-1-1-1 | starrockscluster-1-1-1-1 |                1 |        1 |               1 |       1 | 1.00 |               43 |                  43 |         25 |            0.24 |            14993.99 |           6192.00 |          -1 |

#### Per Phase

| DBMS                   | phase                  |   experiment_run |   client |   benchmark_run |   pod_count |   SF |   num_of_queries |   num_of_executions |   time [s] |   Geo Times [s] |   Power@Size [~Q/h] |   Throughput@Size |   tenant_id |
|:-----------------------|:-----------------------|-----------------:|---------:|----------------:|------------:|-----:|-----------------:|--------------------:|-----------:|----------------:|--------------------:|------------------:|------------:|
| starrockscluster-1-1-1 | starrockscluster-1-1-1 |                1 |        1 |               1 |           1 | 1.00 |               43 |                  43 |         25 |            0.24 |            14993.99 |           6192.00 |          -1 |

#### Query Completion per Phase

| phase                  |   pods | Q1 (ClickBench Q0)   | Q2 (ClickBench Q1)   | Q3 (ClickBench Q2)   | Q4 (ClickBench Q3)   | Q5 (ClickBench Q4)   | Q6 (ClickBench Q5)   | Q7 (ClickBench Q6)   | Q8 (ClickBench Q7)   | Q9 (ClickBench Q8)   | Q10 (ClickBench Q9)   | Q11 (ClickBench Q10)   | Q12 (ClickBench Q11)   | Q13 (ClickBench Q12)   | Q14 (ClickBench Q13)   | Q15 (ClickBench Q14)   | Q16 (ClickBench Q15)   | Q17 (ClickBench Q16)   | Q18 (ClickBench Q17)   | Q19 (ClickBench Q18)   | Q20 (ClickBench Q19)   | Q21 (ClickBench Q20)   | Q22 (ClickBench Q21)   | Q23 (ClickBench Q22)   | Q24 (ClickBench Q23)   | Q25 (ClickBench Q24)   | Q26 (ClickBench Q25)   | Q27 (ClickBench Q26)   | Q28 (ClickBench Q27)   | Q29 (ClickBench Q28)   | Q30 (ClickBench Q29)   | Q31 (ClickBench Q30)   | Q32 (ClickBench Q31)   | Q33 (ClickBench Q32)   | Q34 (ClickBench Q33)   | Q35 (ClickBench Q34)   | Q36 (ClickBench Q35)   | Q37 (ClickBench Q36)   | Q38 (ClickBench Q37)   | Q39 (ClickBench Q38)   | Q40 (ClickBench Q39)   | Q41 (ClickBench Q40)   | Q42 (ClickBench Q41)   | Q43 (ClickBench Q42)   | complete   |
|:-----------------------|-------:|:---------------------|:---------------------|:---------------------|:---------------------|:---------------------|:---------------------|:---------------------|:---------------------|:---------------------|:----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------|
| starrockscluster-1-1-1 |      1 | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                   | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | yes        |

Pods that completed each query, out of the pods the phase ran (`completed/pods`). Counted per phase, so a failure in one phase does not change another phase's row. `complete` = every pod completed every active query.

### ClickBench Runs [s]

| connection                 |   queries run 1 |   run 1 sum [s] |   run 1 geo [s] |
|:---------------------------|----------------:|----------------:|----------------:|
| starrockscluster-1-1-1-1-1 |              43 |          21.496 |           0.240 |

Run 1 = first run of each query; the queries ran fewer than three times (-xqr), so there is no hot run. No caches are dropped before run 1. Sum and geometric mean over the queries with a value; `queries` counts them.

### ClickBench Runs per Query [s]

| Queries              |   starrockscluster-1-1-1-1-1 run 1 |
|:---------------------|-----------------------------------:|
| Q1 (ClickBench Q0)   |                              0.080 |
| Q2 (ClickBench Q1)   |                              0.091 |
| Q3 (ClickBench Q2)   |                              0.081 |
| Q4 (ClickBench Q3)   |                              0.113 |
| Q5 (ClickBench Q4)   |                              0.211 |
| Q6 (ClickBench Q5)   |                              0.527 |
| Q7 (ClickBench Q6)   |                              0.051 |
| Q8 (ClickBench Q7)   |                              0.091 |
| Q9 (ClickBench Q8)   |                              0.307 |
| Q10 (ClickBench Q9)  |                              0.451 |
| Q11 (ClickBench Q10) |                              0.191 |
| Q12 (ClickBench Q11) |                              0.240 |
| Q13 (ClickBench Q12) |                              0.400 |
| Q14 (ClickBench Q13) |                              0.521 |
| Q15 (ClickBench Q14) |                              0.913 |
| Q16 (ClickBench Q15) |                              0.249 |
| Q17 (ClickBench Q16) |                              0.568 |
| Q18 (ClickBench Q17) |                              0.079 |
| Q19 (ClickBench Q18) |                              0.868 |
| Q20 (ClickBench Q19) |                              0.020 |
| Q21 (ClickBench Q20) |                              0.625 |
| Q22 (ClickBench Q21) |                              0.338 |
| Q23 (ClickBench Q22) |                              0.669 |
| Q24 (ClickBench Q23) |                              1.210 |
| Q25 (ClickBench Q24) |                              0.063 |
| Q26 (ClickBench Q25) |                              0.100 |
| Q27 (ClickBench Q26) |                              0.062 |
| Q28 (ClickBench Q27) |                              0.453 |
| Q29 (ClickBench Q28) |                              3.507 |
| Q30 (ClickBench Q29) |                              0.129 |
| Q31 (ClickBench Q30) |                              0.366 |
| Q32 (ClickBench Q31) |                              0.423 |
| Q33 (ClickBench Q32) |                              1.923 |
| Q34 (ClickBench Q33) |                              2.333 |
| Q35 (ClickBench Q34) |                              2.146 |
| Q36 (ClickBench Q35) |                              0.456 |
| Q37 (ClickBench Q36) |                              0.088 |
| Q38 (ClickBench Q37) |                              0.094 |
| Q39 (ClickBench Q38) |                              0.071 |
| Q40 (ClickBench Q39) |                              0.188 |
| Q41 (ClickBench Q40) |                              0.082 |
| Q42 (ClickBench Q41) |                              0.062 |
| Q43 (ClickBench Q42) |                              0.054 |

### Latency of Timer Execution [ms]
| Queries              |   starrockscluster-1-1-1-1-1 |
|:---------------------|-----------------------------:|
| Q1 (ClickBench Q0)   |                        79.81 |
| Q2 (ClickBench Q1)   |                        91.34 |
| Q3 (ClickBench Q2)   |                        80.80 |
| Q4 (ClickBench Q3)   |                       112.56 |
| Q5 (ClickBench Q4)   |                       210.81 |
| Q6 (ClickBench Q5)   |                       527.31 |
| Q7 (ClickBench Q6)   |                        50.56 |
| Q8 (ClickBench Q7)   |                        90.62 |
| Q9 (ClickBench Q8)   |                       307.31 |
| Q10 (ClickBench Q9)  |                       451.39 |
| Q11 (ClickBench Q10) |                       190.58 |
| Q12 (ClickBench Q11) |                       240.39 |
| Q13 (ClickBench Q12) |                       399.62 |
| Q14 (ClickBench Q13) |                       521.40 |
| Q15 (ClickBench Q14) |                       913.05 |
| Q16 (ClickBench Q15) |                       248.90 |
| Q17 (ClickBench Q16) |                       567.77 |
| Q18 (ClickBench Q17) |                        79.21 |
| Q19 (ClickBench Q18) |                       868.20 |
| Q20 (ClickBench Q19) |                        19.92 |
| Q21 (ClickBench Q20) |                       625.04 |
| Q22 (ClickBench Q21) |                       338.07 |
| Q23 (ClickBench Q22) |                       668.62 |
| Q24 (ClickBench Q23) |                      1210.01 |
| Q25 (ClickBench Q24) |                        63.19 |
| Q26 (ClickBench Q25) |                       100.01 |
| Q27 (ClickBench Q26) |                        62.46 |
| Q28 (ClickBench Q27) |                       453.03 |
| Q29 (ClickBench Q28) |                      3506.83 |
| Q30 (ClickBench Q29) |                       129.05 |
| Q31 (ClickBench Q30) |                       366.49 |
| Q32 (ClickBench Q31) |                       423.01 |
| Q33 (ClickBench Q32) |                      1923.49 |
| Q34 (ClickBench Q33) |                      2332.92 |
| Q35 (ClickBench Q34) |                      2146.18 |
| Q36 (ClickBench Q35) |                       455.96 |
| Q37 (ClickBench Q36) |                        88.42 |
| Q38 (ClickBench Q37) |                        94.25 |
| Q39 (ClickBench Q38) |                        70.56 |
| Q40 (ClickBench Q39) |                       188.30 |
| Q41 (ClickBench Q40) |                        82.38 |
| Q42 (ClickBench Q41) |                        61.80 |
| Q43 (ClickBench Q42) |                        54.18 |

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
* Duration: 3909s 
* Code: 1796924159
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
  * disk:1291717
  * datadisk:99901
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
    * code:1796924159

### Ingestion
* PgDuckDB-1: 4 of 4 units ok

### SUT Container Restarts
* bexhoma-sut-pgduckdb-1-1796924159-8dff4897-llf9r: 0

### Workflow

#### Actual

* DBMS PgDuckDB-1 - Experiment 1 Client 1: clickbench (1 pods)

#### Planned

* DBMS PgDuckDB-1 - Experiment 1 Client 1: clickbench (1 pods)

### Loading

#### Per Run

| DBMS         |   experiment_run |   SF |   time_load |   time_preload |   time_generate |   time_ingest |   time_postload |   loading_pods |   threads | tenant_id   | type_tenants   |   num_tenants | vol_tenants   |   Throughput [SF/h] | loading_inherited   |
|:-------------|-----------------:|-----:|------------:|---------------:|----------------:|--------------:|----------------:|---------------:|----------:|:------------|:---------------|--------------:|:--------------|--------------------:|:--------------------|
| PgDuckDB-1-1 |                1 |    1 |     1100.00 |           3.00 |           11.00 |        465.00 |          389.00 |              4 |         0 |             | None           |             0 | False         |                3.27 | False               |

### Benchmarking

#### Per Connection

| connection         | phase          | job              |   experiment_run |   client |   benchmark_run |   child |   SF |   num_of_queries |   num_of_executions |   time [s] |   Geo Times [s] |   Power@Size [~Q/h] |   Throughput@Size |   tenant_id |
|:-------------------|:---------------|:-----------------|-----------------:|---------:|----------------:|--------:|-----:|-----------------:|--------------------:|-----------:|----------------:|--------------------:|------------------:|------------:|
| pgduckdb-1-1-1-1-1 | pgduckdb-1-1-1 | pgduckdb-1-1-1-1 |                1 |        1 |               1 |       1 | 1.00 |               43 |                  43 |       2564 |           58.62 |               61.42 |             60.37 |          -1 |

#### Per Phase

| DBMS           | phase          |   experiment_run |   client |   benchmark_run |   pod_count |   SF |   num_of_queries |   num_of_executions |   time [s] |   Geo Times [s] |   Power@Size [~Q/h] |   Throughput@Size |   tenant_id |
|:---------------|:---------------|-----------------:|---------:|----------------:|------------:|-----:|-----------------:|--------------------:|-----------:|----------------:|--------------------:|------------------:|------------:|
| pgduckdb-1-1-1 | pgduckdb-1-1-1 |                1 |        1 |               1 |           1 | 1.00 |               43 |                  43 |       2564 |           58.62 |               61.42 |             60.37 |          -1 |

#### Query Completion per Phase

| phase          |   pods | Q1 (ClickBench Q0)   | Q2 (ClickBench Q1)   | Q3 (ClickBench Q2)   | Q4 (ClickBench Q3)   | Q5 (ClickBench Q4)   | Q6 (ClickBench Q5)   | Q7 (ClickBench Q6)   | Q8 (ClickBench Q7)   | Q9 (ClickBench Q8)   | Q10 (ClickBench Q9)   | Q11 (ClickBench Q10)   | Q12 (ClickBench Q11)   | Q13 (ClickBench Q12)   | Q14 (ClickBench Q13)   | Q15 (ClickBench Q14)   | Q16 (ClickBench Q15)   | Q17 (ClickBench Q16)   | Q18 (ClickBench Q17)   | Q19 (ClickBench Q18)   | Q20 (ClickBench Q19)   | Q21 (ClickBench Q20)   | Q22 (ClickBench Q21)   | Q23 (ClickBench Q22)   | Q24 (ClickBench Q23)   | Q25 (ClickBench Q24)   | Q26 (ClickBench Q25)   | Q27 (ClickBench Q26)   | Q28 (ClickBench Q27)   | Q29 (ClickBench Q28)   | Q30 (ClickBench Q29)   | Q31 (ClickBench Q30)   | Q32 (ClickBench Q31)   | Q33 (ClickBench Q32)   | Q34 (ClickBench Q33)   | Q35 (ClickBench Q34)   | Q36 (ClickBench Q35)   | Q37 (ClickBench Q36)   | Q38 (ClickBench Q37)   | Q39 (ClickBench Q38)   | Q40 (ClickBench Q39)   | Q41 (ClickBench Q40)   | Q42 (ClickBench Q41)   | Q43 (ClickBench Q42)   | complete   |
|:---------------|-------:|:---------------------|:---------------------|:---------------------|:---------------------|:---------------------|:---------------------|:---------------------|:---------------------|:---------------------|:----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------|
| pgduckdb-1-1-1 |      1 | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                   | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | yes        |

Pods that completed each query, out of the pods the phase ran (`completed/pods`). Counted per phase, so a failure in one phase does not change another phase's row. `complete` = every pod completed every active query.

### ClickBench Runs [s]

| connection         |   queries run 1 |   run 1 sum [s] |   run 1 geo [s] |
|:-------------------|----------------:|----------------:|----------------:|
| pgduckdb-1-1-1-1-1 |              43 |        2561.935 |          58.614 |

Run 1 = first run of each query; the queries ran fewer than three times (-xqr), so there is no hot run. No caches are dropped before run 1. Sum and geometric mean over the queries with a value; `queries` counts them.

### ClickBench Runs per Query [s]

| Queries              |   pgduckdb-1-1-1-1-1 run 1 |
|:---------------------|---------------------------:|
| Q1 (ClickBench Q0)   |                     56.409 |
| Q2 (ClickBench Q1)   |                     50.554 |
| Q3 (ClickBench Q2)   |                     50.588 |
| Q4 (ClickBench Q3)   |                     61.584 |
| Q5 (ClickBench Q4)   |                     64.938 |
| Q6 (ClickBench Q5)   |                     56.966 |
| Q7 (ClickBench Q6)   |                     59.938 |
| Q8 (ClickBench Q7)   |                     54.123 |
| Q9 (ClickBench Q8)   |                     57.125 |
| Q10 (ClickBench Q9)  |                     57.620 |
| Q11 (ClickBench Q10) |                     71.384 |
| Q12 (ClickBench Q11) |                     53.772 |
| Q13 (ClickBench Q12) |                     53.646 |
| Q14 (ClickBench Q13) |                     52.190 |
| Q15 (ClickBench Q14) |                     51.739 |
| Q16 (ClickBench Q15) |                     52.266 |
| Q17 (ClickBench Q16) |                     56.416 |
| Q18 (ClickBench Q17) |                     62.766 |
| Q19 (ClickBench Q18) |                     56.914 |
| Q20 (ClickBench Q19) |                     67.656 |
| Q21 (ClickBench Q20) |                     70.624 |
| Q22 (ClickBench Q21) |                     77.066 |
| Q23 (ClickBench Q22) |                     87.017 |
| Q24 (ClickBench Q23) |                     92.002 |
| Q25 (ClickBench Q24) |                     54.518 |
| Q26 (ClickBench Q25) |                     43.821 |
| Q27 (ClickBench Q26) |                     41.387 |
| Q28 (ClickBench Q27) |                     40.233 |
| Q29 (ClickBench Q28) |                     56.658 |
| Q30 (ClickBench Q29) |                     46.843 |
| Q31 (ClickBench Q30) |                     46.677 |
| Q32 (ClickBench Q31) |                     54.117 |
| Q33 (ClickBench Q32) |                     59.211 |
| Q34 (ClickBench Q33) |                     54.750 |
| Q35 (ClickBench Q34) |                     57.085 |
| Q36 (ClickBench Q35) |                     63.712 |
| Q37 (ClickBench Q36) |                     72.152 |
| Q38 (ClickBench Q37) |                     66.477 |
| Q39 (ClickBench Q38) |                     79.759 |
| Q40 (ClickBench Q39) |                     55.539 |
| Q41 (ClickBench Q40) |                     77.800 |
| Q42 (ClickBench Q41) |                     56.690 |
| Q43 (ClickBench Q42) |                     59.202 |

### Latency of Timer Execution [ms]
| Queries              |   pgduckdb-1-1-1-1-1 |
|:---------------------|---------------------:|
| Q1 (ClickBench Q0)   |             56408.88 |
| Q2 (ClickBench Q1)   |             50554.06 |
| Q3 (ClickBench Q2)   |             50587.66 |
| Q4 (ClickBench Q3)   |             61584.11 |
| Q5 (ClickBench Q4)   |             64937.88 |
| Q6 (ClickBench Q5)   |             56965.54 |
| Q7 (ClickBench Q6)   |             59938.31 |
| Q8 (ClickBench Q7)   |             54123.37 |
| Q9 (ClickBench Q8)   |             57124.51 |
| Q10 (ClickBench Q9)  |             57620.25 |
| Q11 (ClickBench Q10) |             71383.59 |
| Q12 (ClickBench Q11) |             53771.94 |
| Q13 (ClickBench Q12) |             53646.44 |
| Q14 (ClickBench Q13) |             52189.97 |
| Q15 (ClickBench Q14) |             51738.98 |
| Q16 (ClickBench Q15) |             52265.64 |
| Q17 (ClickBench Q16) |             56415.61 |
| Q18 (ClickBench Q17) |             62765.74 |
| Q19 (ClickBench Q18) |             56914.27 |
| Q20 (ClickBench Q19) |             67655.75 |
| Q21 (ClickBench Q20) |             70624.05 |
| Q22 (ClickBench Q21) |             77065.56 |
| Q23 (ClickBench Q22) |             87017.48 |
| Q24 (ClickBench Q23) |             92002.49 |
| Q25 (ClickBench Q24) |             54518.37 |
| Q26 (ClickBench Q25) |             43820.99 |
| Q27 (ClickBench Q26) |             41387.37 |
| Q28 (ClickBench Q27) |             40232.88 |
| Q29 (ClickBench Q28) |             56657.83 |
| Q30 (ClickBench Q29) |             46843.41 |
| Q31 (ClickBench Q30) |             46677.20 |
| Q32 (ClickBench Q31) |             54117.42 |
| Q33 (ClickBench Q32) |             59211.40 |
| Q34 (ClickBench Q33) |             54749.90 |
| Q35 (ClickBench Q34) |             57084.78 |
| Q36 (ClickBench Q35) |             63711.51 |
| Q37 (ClickBench Q36) |             72152.34 |
| Q38 (ClickBench Q37) |             66477.13 |
| Q39 (ClickBench Q38) |             79759.32 |
| Q40 (ClickBench Q39) |             55539.18 |
| Q41 (ClickBench Q40) |             77799.96 |
| Q42 (ClickBench Q41) |             56689.93 |
| Q43 (ClickBench Q42) |             59201.97 |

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
* Duration: 2783s 
* Code: 1796928104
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
  * disk:1241896
  * datadisk:99894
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
    * code:1796928104

### Ingestion
* PostgreSQL-1: 4 of 4 units ok

### SUT Container Restarts
* bexhoma-sut-postgresql-1-1796928104-6bc48f7dcd-txv6k: 0

### Workflow

#### Actual

* DBMS PostgreSQL-1 - Experiment 1 Client 1: clickbench (1 pods)

#### Planned

* DBMS PostgreSQL-1 - Experiment 1 Client 1: clickbench (1 pods)

### Loading

#### Per Run

| DBMS           |   experiment_run |   SF |   time_load |   time_preload |   time_generate |   time_ingest |   time_postload |   loading_pods |   threads | tenant_id   | type_tenants   |   num_tenants | vol_tenants   |   Throughput [SF/h] | loading_inherited   |
|:---------------|-----------------:|-----:|------------:|---------------:|----------------:|--------------:|----------------:|---------------:|----------:|:------------|:---------------|--------------:|:--------------|--------------------:|:--------------------|
| PostgreSQL-1-1 |                1 |    1 |     1090.00 |           3.00 |            8.00 |        463.00 |          376.00 |              4 |         0 |             | None           |             0 | False         |                3.30 | False               |

### Benchmarking

#### Per Connection

| connection           | phase            | job                |   experiment_run |   client |   benchmark_run |   child |   SF |   num_of_queries |   num_of_executions |   time [s] |   Geo Times [s] |   Power@Size [~Q/h] |   Throughput@Size |   tenant_id |
|:---------------------|:-----------------|:-------------------|-----------------:|---------:|----------------:|--------:|-----:|-----------------:|--------------------:|-----------:|----------------:|--------------------:|------------------:|------------:|
| postgresql-1-1-1-1-1 | postgresql-1-1-1 | postgresql-1-1-1-1 |                1 |        1 |               1 |       1 | 1.00 |               43 |                  43 |       1448 |           28.36 |              126.94 |            106.91 |          -1 |

#### Per Phase

| DBMS             | phase            |   experiment_run |   client |   benchmark_run |   pod_count |   SF |   num_of_queries |   num_of_executions |   time [s] |   Geo Times [s] |   Power@Size [~Q/h] |   Throughput@Size |   tenant_id |
|:-----------------|:-----------------|-----------------:|---------:|----------------:|------------:|-----:|-----------------:|--------------------:|-----------:|----------------:|--------------------:|------------------:|------------:|
| postgresql-1-1-1 | postgresql-1-1-1 |                1 |        1 |               1 |           1 | 1.00 |               43 |                  43 |       1448 |           28.36 |              126.94 |            106.91 |          -1 |

#### Query Completion per Phase

| phase            |   pods | Q1 (ClickBench Q0)   | Q2 (ClickBench Q1)   | Q3 (ClickBench Q2)   | Q4 (ClickBench Q3)   | Q5 (ClickBench Q4)   | Q6 (ClickBench Q5)   | Q7 (ClickBench Q6)   | Q8 (ClickBench Q7)   | Q9 (ClickBench Q8)   | Q10 (ClickBench Q9)   | Q11 (ClickBench Q10)   | Q12 (ClickBench Q11)   | Q13 (ClickBench Q12)   | Q14 (ClickBench Q13)   | Q15 (ClickBench Q14)   | Q16 (ClickBench Q15)   | Q17 (ClickBench Q16)   | Q18 (ClickBench Q17)   | Q19 (ClickBench Q18)   | Q20 (ClickBench Q19)   | Q21 (ClickBench Q20)   | Q22 (ClickBench Q21)   | Q23 (ClickBench Q22)   | Q24 (ClickBench Q23)   | Q25 (ClickBench Q24)   | Q26 (ClickBench Q25)   | Q27 (ClickBench Q26)   | Q28 (ClickBench Q27)   | Q29 (ClickBench Q28)   | Q30 (ClickBench Q29)   | Q31 (ClickBench Q30)   | Q32 (ClickBench Q31)   | Q33 (ClickBench Q32)   | Q34 (ClickBench Q33)   | Q35 (ClickBench Q34)   | Q36 (ClickBench Q35)   | Q37 (ClickBench Q36)   | Q38 (ClickBench Q37)   | Q39 (ClickBench Q38)   | Q40 (ClickBench Q39)   | Q41 (ClickBench Q40)   | Q42 (ClickBench Q41)   | Q43 (ClickBench Q42)   | complete   |
|:-----------------|-------:|:---------------------|:---------------------|:---------------------|:---------------------|:---------------------|:---------------------|:---------------------|:---------------------|:---------------------|:----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------|
| postgresql-1-1-1 |      1 | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                   | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | yes        |

Pods that completed each query, out of the pods the phase ran (`completed/pods`). Counted per phase, so a failure in one phase does not change another phase's row. `complete` = every pod completed every active query.

### ClickBench Runs [s]

| connection           |   queries run 1 |   run 1 sum [s] |   run 1 geo [s] |
|:---------------------|----------------:|----------------:|----------------:|
| postgresql-1-1-1-1-1 |              43 |        1446.456 |          28.360 |

Run 1 = first run of each query; the queries ran fewer than three times (-xqr), so there is no hot run. No caches are dropped before run 1. Sum and geometric mean over the queries with a value; `queries` counts them.

### ClickBench Runs per Query [s]

| Queries              |   postgresql-1-1-1-1-1 run 1 |
|:---------------------|-----------------------------:|
| Q1 (ClickBench Q0)   |                       21.239 |
| Q2 (ClickBench Q1)   |                       21.011 |
| Q3 (ClickBench Q2)   |                       21.275 |
| Q4 (ClickBench Q3)   |                       20.973 |
| Q5 (ClickBench Q4)   |                       36.679 |
| Q6 (ClickBench Q5)   |                       37.268 |
| Q7 (ClickBench Q6)   |                       21.360 |
| Q8 (ClickBench Q7)   |                       22.743 |
| Q9 (ClickBench Q8)   |                       40.728 |
| Q10 (ClickBench Q9)  |                       34.868 |
| Q11 (ClickBench Q10) |                       32.615 |
| Q12 (ClickBench Q11) |                       21.338 |
| Q13 (ClickBench Q12) |                       23.412 |
| Q14 (ClickBench Q13) |                       24.110 |
| Q15 (ClickBench Q14) |                       24.576 |
| Q16 (ClickBench Q15) |                       25.313 |
| Q17 (ClickBench Q16) |                      136.419 |
| Q18 (ClickBench Q17) |                       31.740 |
| Q19 (ClickBench Q18) |                       51.098 |
| Q20 (ClickBench Q19) |                       24.973 |
| Q21 (ClickBench Q20) |                       20.745 |
| Q22 (ClickBench Q21) |                       20.622 |
| Q23 (ClickBench Q22) |                       19.502 |
| Q24 (ClickBench Q23) |                       22.593 |
| Q25 (ClickBench Q24) |                       20.703 |
| Q26 (ClickBench Q25) |                       20.163 |
| Q27 (ClickBench Q26) |                       19.627 |
| Q28 (ClickBench Q27) |                       17.028 |
| Q29 (ClickBench Q28) |                       53.945 |
| Q30 (ClickBench Q29) |                       25.846 |
| Q31 (ClickBench Q30) |                       31.527 |
| Q32 (ClickBench Q31) |                       34.065 |
| Q33 (ClickBench Q32) |                      189.275 |
| Q34 (ClickBench Q33) |                       46.531 |
| Q35 (ClickBench Q34) |                       48.200 |
| Q36 (ClickBench Q35) |                       24.328 |
| Q37 (ClickBench Q36) |                       23.830 |
| Q38 (ClickBench Q37) |                       24.643 |
| Q39 (ClickBench Q38) |                       23.595 |
| Q40 (ClickBench Q39) |                       24.971 |
| Q41 (ClickBench Q40) |                       17.792 |
| Q42 (ClickBench Q41) |                       19.360 |
| Q43 (ClickBench Q42) |                       23.827 |

### Latency of Timer Execution [ms]
| Queries              |   postgresql-1-1-1-1-1 |
|:---------------------|-----------------------:|
| Q1 (ClickBench Q0)   |               21238.72 |
| Q2 (ClickBench Q1)   |               21010.67 |
| Q3 (ClickBench Q2)   |               21274.90 |
| Q4 (ClickBench Q3)   |               20973.16 |
| Q5 (ClickBench Q4)   |               36679.08 |
| Q6 (ClickBench Q5)   |               37268.08 |
| Q7 (ClickBench Q6)   |               21360.45 |
| Q8 (ClickBench Q7)   |               22742.54 |
| Q9 (ClickBench Q8)   |               40728.10 |
| Q10 (ClickBench Q9)  |               34867.94 |
| Q11 (ClickBench Q10) |               32615.17 |
| Q12 (ClickBench Q11) |               21338.16 |
| Q13 (ClickBench Q12) |               23411.99 |
| Q14 (ClickBench Q13) |               24109.87 |
| Q15 (ClickBench Q14) |               24575.66 |
| Q16 (ClickBench Q15) |               25312.86 |
| Q17 (ClickBench Q16) |              136418.59 |
| Q18 (ClickBench Q17) |               31740.21 |
| Q19 (ClickBench Q18) |               51097.98 |
| Q20 (ClickBench Q19) |               24972.74 |
| Q21 (ClickBench Q20) |               20744.62 |
| Q22 (ClickBench Q21) |               20622.40 |
| Q23 (ClickBench Q22) |               19501.85 |
| Q24 (ClickBench Q23) |               22593.32 |
| Q25 (ClickBench Q24) |               20702.68 |
| Q26 (ClickBench Q25) |               20162.65 |
| Q27 (ClickBench Q26) |               19627.08 |
| Q28 (ClickBench Q27) |               17027.79 |
| Q29 (ClickBench Q28) |               53945.30 |
| Q30 (ClickBench Q29) |               25846.47 |
| Q31 (ClickBench Q30) |               31527.28 |
| Q32 (ClickBench Q31) |               34064.53 |
| Q33 (ClickBench Q32) |              189274.63 |
| Q34 (ClickBench Q33) |               46531.00 |
| Q35 (ClickBench Q34) |               48200.39 |
| Q36 (ClickBench Q35) |               24328.41 |
| Q37 (ClickBench Q36) |               23830.00 |
| Q38 (ClickBench Q37) |               24643.30 |
| Q39 (ClickBench Q38) |               23595.17 |
| Q40 (ClickBench Q39) |               24971.04 |
| Q41 (ClickBench Q40) |               17791.61 |
| Q42 (ClickBench Q41) |               19360.34 |
| Q43 (ClickBench Q42) |               23827.18 |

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
| `-xsrc table` | where the queries read their data from, a comma-separated list; one configuration per DBMS and source. `table` (default) is a table the data is loaded into. `parquet` (file on the volume of the SUT) and `parquet-s3` (file in its bucket) need a DBMS that declares them in `cluster.config`; `PgDuckDB` can read both ([PgDuckDB](DBMS.md#pgduckdb)), `ClickHouse` and `StarRocks` can read `parquet-s3` ([ClickHouse](DBMS.md#clickhouse), [StarRocks](DBMS.md#starrocks)). The summary lists the source of each configuration as `DATA_SOURCE` |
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
                     [-et EXPERIMENT_TIMEOUT] [-ff] [-nff]
                     [-lt LOADING_TIMEOUT] [-lit LOADING_IDLE_TIMEOUT]
                     [-nc NUM_CONFIG] [-ne NUM_QUERY_EXECUTORS]
                     [-nw NUM_WORKER] [-nwr NUM_WORKER_REPLICAS]
                     [-nws NUM_WORKER_SHARDS] [-xddl DDL_PARAMETERS]
                     [-nlp NUM_LOADING_PODS] [-nlt NUM_LOADING_THREADS]
                     [-t TIMEOUT] [-lr LIMIT_RAM] [-lc LIMIT_CPU]
                     [-rr REQUEST_RAM] [-rc REQUEST_CPU]
                     [-rct REQUEST_CPU_TYPE] [-rg REQUEST_GPU]
                     [-rgt REQUEST_GPU_TYPE] [-rst REQUEST_STORAGE_TYPE]
                     [-rss REQUEST_STORAGE_SIZE] [-rsr] [-rsrp]
                     [-ros REQUEST_OBJECT_STORE] [-rnn [REQUEST_NODE_NAME]]
                     [-rnl [REQUEST_NODE_LOADING]]
                     [-rnb [REQUEST_NODE_BENCHMARKING]]
                     [-rnp [REQUEST_NODE_POOLING]]
                     [-rnw [REQUEST_NODE_WORKER]] [-mtn MULTI_TENANT_NUM]
                     [-mtb MULTI_TENANT_BY] [-mtv] [-rp] [-ex EXPORT]
                     [--set SETS]
                     [-dbms [{PostgreSQL,PgDuckDB,CedarDB,MariaDBCS,MonetDB,ClickHouse,ClickHouseS3,StarRocks,StarRocksS3,StarRocksCluster} ...]]
                     [-xqv {fixed}] [-xrows ROWS] [-xsrc DATA_SOURCES]
                     [-xbatch BATCH] [-xdt] [-xqr NUM_RUN] [-xii] [-xis]
                     [-xrd] [-xaq ACTIVE_QUERIES] [-xve] [-xse]
                     [-xrw RECONNECT_WAIT]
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
  -ff, --fail-fast      stop the experiment and remove all its components at
                        the first failed test: after loading, after each
                        benchmark round and at the end of each repetition
                        (default: on)
  -nff, --no-fail-fast  run the whole plan despite failed tests and judge it
                        at the end (turns -ff off)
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
                        delete any existing PVC for the SUT (and its bucket)
                        before starting
  -rsrp, --request-storage-remove-per-repetition
                        delete the PVC of the SUT (and its bucket) before
                        every repetition (-nc), so each repetition loads into
                        a fresh volume; implies -rsr
  -ros REQUEST_OBJECT_STORE, --request-object-store REQUEST_OBJECT_STORE
                        object store (S3) for a DBMS that keeps data in one;
                        must be declared for the active cluster context, see
                        cluster config 'object_stores'; default: the only one
                        declared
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
                        (report/index.md + detail files) to the result folder;
                        short form of -ex report
  -ex EXPORT, --export EXPORT
                        also write the summary in these formats, comma-
                        separated (report: Markdown report for agents,
                        rocrate: RO-Crate metadata of the folder); they
                        describe the result folder after its per-connection
                        files are cleaned up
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
  -dbms [{PostgreSQL,PgDuckDB,CedarDB,MariaDBCS,MonetDB,ClickHouse,ClickHouseS3,StarRocks,StarRocksS3,StarRocksCluster} ...], --dbms [{PostgreSQL,PgDuckDB,CedarDB,MariaDBCS,MonetDB,ClickHouse,ClickHouseS3,StarRocks,StarRocksS3,StarRocksCluster} ...]
                        one or more DBMS engines to test (default: the DBMS
                        marked default for ClickBench in cluster.config)
  -xqv {fixed}, --xquery-variant {fixed}
                        fixed: the 43 queries with the constants of upstream
                        ClickBench
  -xrows ROWS, --xrows ROWS
                        load only the first N rows of hits, e.g. for tests (0
                        = all 99,997,497 rows); a subset gets a database
                        volume of its own
  -xsrc DATA_SOURCES, --xdata-source DATA_SOURCES
                        comma-separated list of where the queries read their
                        data from (table, parquet, parquet-s3): a table the
                        data is loaded into, a Parquet file on the volume of
                        the SUT, or a Parquet file in its S3 bucket; one
                        configuration per DBMS and source, each with a volume
                        of its own; only for DBMS that declare the source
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
