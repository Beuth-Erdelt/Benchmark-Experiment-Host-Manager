# Benchmark: ClickBench

ClickBench is an analytical benchmark of ClickHouse: one wide table `hits` (105 columns, 99,997,497 rows
of anonymized web analytics data) and 43 queries on it. Bexhoma runs it with the DBMSBenchmarker, like
TPC-H, TPC-DS and SSB, on ClickHouse, MonetDB, MariaDBCS, PgDuckDB, PostgreSQL, CedarDB, StarRocks,
StarRocksCluster, Doris and DorisCluster.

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
The other DBMS run each query once (`-xqr 1`), so their summaries report run 1 only, no hot run;
the runs in [Data Sources](#data-sources) run it three times.
MariaDBCS and MonetDB get 128 GiB RAM there, since at 32 GiB they are OOMKilled (MariaDBCS at ClickBench Q18, MonetDB at ClickBench Q29).

PostgreSQL and PgDuckDB store `hits` as a PostgreSQL table (row store), which is larger than the 32 GiB RAM.
So nearly every query reads the whole table from disk, and most query times are scan times:
PostgreSQL scans with 8 parallel workers per query, PgDuckDB reads the table through pg_duckdb's PostgreSQL scan.
More accurate testing of these two would need further settings (for example more scan workers,
`max_parallel_workers_per_gather` and `duckdb.max_workers_per_postgres_scan`) or a different file format,
such as a Parquet file read by PgDuckDB, see [Data Sources](#data-sources).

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

Doris, on a single node:

```bash
bexhoma clickbench -dbms Doris -xdt -xqr 1 -xbatch 10000000 -nlp 4 -ms 1 -t 1800 -rc 16 -lc 16 -lr 32Gi -rr 32Gi -rss 100Gi -ks no run
```

<details>
<summary>Show <a href="https://github.com/Beuth-Erdelt/Benchmark-Experiment-Host-Manager/blob/master/logs_tests/docs_clickbench_doris_summary.md" target="_blank" rel="noopener">docs_clickbench_doris.log</a></summary>

```markdown
## Show Summary

### Workload
ClickBench Queries (hits (all rows))
* Type: clickbench
* Duration: 829s 
* Code: 1798650639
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
  * Experiment uses bexhoma version 0.15.0.
  * Experiment is limited to DBMS ['Doris'].
  * Import is handled by 4 processes (pods).
  * Loading is fixed to cl-worker38.
  * Benchmarking is fixed to cl-worker38.
  * SUT is fixed to cl-worker36.
  * Database uses ephemeral storage of size 100Gi.
  * Loading is tested with [1] threads, split into [4] pods.
  * Benchmarking is tested with [1] threads, split into [1] pods.
  * Benchmarking is run as [1] times the number of benchmarking pods.
  * Experiment is run once.
  * Maximum DBMS per experiment is 1.
  * Experiment is stopped and removed from the cluster at the first failed test (-ff).
  * Loading is not checked for idleness: that needs monitoring (-m or -mc).
  * SUT requests 16 CPU and 32Gi RAM. CPU limit is 16. RAM limit is 32Gi.

### Connections
* doris-1-1-1-1-1 uses docker image apache/doris:all-in-one-4.1.5
  * RAM:2164173156352
  * CPU:INTEL(R) XEON(R) PLATINUM 8570
  * Cores:224
  * host:6.8.0-147-generic
  * node:cl-worker36
  * disk:791876
  * datadisk:29998
  * cpu_list:0-223
  * requests_cpu:16
  * requests_memory:32Gi
  * limits_cpu:16
  * limits_memory:32Gi
  * resources_total: 16.0 CPU, 32.0 GiB RAM requested in 1 pods
    * sut: 1 x, 16.0 CPU, 32.0 GiB RAM
  * load_durability: relaxed
  * eval_parameters
    * code:1798650639

### Ingestion
* Doris-1: 4 of 4 units ok

### SUT Container Restarts
* bexhoma-sut-doris-1-1798650639-65d5fdc4b9-bbqpc: 0

### Workflow

#### Actual

* DBMS Doris-1 - Experiment 1 Client 1: clickbench (1 pods)

#### Planned

* DBMS Doris-1 - Experiment 1 Client 1: clickbench (1 pods)

### Loading

#### Per Run

| DBMS      |   experiment_run |   SF |   time_load |   time_preload |   time_generate |   time_ingest |   time_postload |   loading_pods |   threads | tenant_id   | type_tenants   |   num_tenants | vol_tenants   |   Throughput [SF/h] | loading_inherited   |
|:----------|-----------------:|-----:|------------:|---------------:|----------------:|--------------:|----------------:|---------------:|----------:|:------------|:---------------|--------------:|:--------------|--------------------:|:--------------------|
| Doris-1-1 |                1 |    1 |      226.00 |           6.00 |            1.00 |        209.00 |           10.00 |              4 |         0 |             | None           |             0 | False         |               15.93 | False               |

### Benchmarking

#### Phase Factors

| phase       | configuration   |
|:------------|:----------------|
| doris-1-1-1 | Doris-1         |

One row per phase, with only the setup that differs between phases; everything else is the same for all phases. Columns are named as in the connection parameters: `pods` is the number of benchmarker pods of the phase, `host_requests_*`/`host_limits_*` are the SUT's resources, `arg_*` its DBMS arguments.

#### Per Connection

| connection      | phase       | job           |   experiment_run |   client |   benchmark_run |   child |   SF |   num_of_queries |   num_of_executions |   time [s] |   Geo Times [s] |   Power@Size [~Q/h] |   Throughput@Size |   tenant_id |
|:----------------|:------------|:--------------|-----------------:|---------:|----------------:|--------:|-----:|-----------------:|--------------------:|-----------:|----------------:|--------------------:|------------------:|------------:|
| doris-1-1-1-1-1 | doris-1-1-1 | doris-1-1-1-1 |                1 |        1 |               1 |       1 | 1.00 |               43 |                  43 |         69 |            0.37 |            10065.30 |           2243.48 |          -1 |

#### Per Phase

| DBMS        | phase       |   experiment_run |   client |   benchmark_run |   pod_count |   SF |   num_of_queries |   num_of_executions |   time [s] |   Geo Times [s] |   Power@Size [~Q/h] |   Throughput@Size |   tenant_id |
|:------------|:------------|-----------------:|---------:|----------------:|------------:|-----:|-----------------:|--------------------:|-----------:|----------------:|--------------------:|------------------:|------------:|
| doris-1-1-1 | doris-1-1-1 |                1 |        1 |               1 |           1 | 1.00 |               43 |                  43 |         69 |            0.37 |            10065.30 |           2243.48 |          -1 |

#### Query Completion per Phase

| phase       |   pods | Q1 (ClickBench Q0)   | Q2 (ClickBench Q1)   | Q3 (ClickBench Q2)   | Q4 (ClickBench Q3)   | Q5 (ClickBench Q4)   | Q6 (ClickBench Q5)   | Q7 (ClickBench Q6)   | Q8 (ClickBench Q7)   | Q9 (ClickBench Q8)   | Q10 (ClickBench Q9)   | Q11 (ClickBench Q10)   | Q12 (ClickBench Q11)   | Q13 (ClickBench Q12)   | Q14 (ClickBench Q13)   | Q15 (ClickBench Q14)   | Q16 (ClickBench Q15)   | Q17 (ClickBench Q16)   | Q18 (ClickBench Q17)   | Q19 (ClickBench Q18)   | Q20 (ClickBench Q19)   | Q21 (ClickBench Q20)   | Q22 (ClickBench Q21)   | Q23 (ClickBench Q22)   | Q24 (ClickBench Q23)   | Q25 (ClickBench Q24)   | Q26 (ClickBench Q25)   | Q27 (ClickBench Q26)   | Q28 (ClickBench Q27)   | Q29 (ClickBench Q28)   | Q30 (ClickBench Q29)   | Q31 (ClickBench Q30)   | Q32 (ClickBench Q31)   | Q33 (ClickBench Q32)   | Q34 (ClickBench Q33)   | Q35 (ClickBench Q34)   | Q36 (ClickBench Q35)   | Q37 (ClickBench Q36)   | Q38 (ClickBench Q37)   | Q39 (ClickBench Q38)   | Q40 (ClickBench Q39)   | Q41 (ClickBench Q40)   | Q42 (ClickBench Q41)   | Q43 (ClickBench Q42)   | complete   |
|:------------|-------:|:---------------------|:---------------------|:---------------------|:---------------------|:---------------------|:---------------------|:---------------------|:---------------------|:---------------------|:----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------|
| doris-1-1-1 |      1 | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                   | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | yes        |

Pods that completed each query, out of the pods the phase ran (`completed/pods`). Counted per phase, so a failure in one phase does not change another phase's row. `complete` = every pod completed every active query.

### ClickBench Runs [s]

| connection      |   queries run 1 |   run 1 sum [s] |   run 1 geo [s] |
|:----------------|----------------:|----------------:|----------------:|
| doris-1-1-1-1-1 |              43 |          64.447 |           0.358 |

Run 1 = first run of each query; the queries ran fewer than three times (-xqr), so there is no hot run. No caches are dropped before run 1. Sum and geometric mean over the queries with a value; `queries` counts them.

### ClickBench Runs per Query [s]

| Queries              |   doris-1-1-1-1-1 run 1 |
|:---------------------|------------------------:|
| Q1 (ClickBench Q0)   |                   0.050 |
| Q2 (ClickBench Q1)   |                   0.060 |
| Q3 (ClickBench Q2)   |                   0.079 |
| Q4 (ClickBench Q3)   |                   0.240 |
| Q5 (ClickBench Q4)   |                   0.081 |
| Q6 (ClickBench Q5)   |                   0.917 |
| Q7 (ClickBench Q6)   |                   0.005 |
| Q8 (ClickBench Q7)   |                   0.045 |
| Q9 (ClickBench Q8)   |                   0.450 |
| Q10 (ClickBench Q9)  |                   0.757 |
| Q11 (ClickBench Q10) |                   0.168 |
| Q12 (ClickBench Q11) |                   0.117 |
| Q13 (ClickBench Q12) |                   0.443 |
| Q14 (ClickBench Q13) |                   1.036 |
| Q15 (ClickBench Q14) |                   0.551 |
| Q16 (ClickBench Q15) |                   0.249 |
| Q17 (ClickBench Q16) |                   1.311 |
| Q18 (ClickBench Q17) |                   0.150 |
| Q19 (ClickBench Q18) |                   2.461 |
| Q20 (ClickBench Q19) |                   0.026 |
| Q21 (ClickBench Q20) |                   2.788 |
| Q22 (ClickBench Q21) |                   2.470 |
| Q23 (ClickBench Q22) |                   5.390 |
| Q24 (ClickBench Q23) |                   0.912 |
| Q25 (ClickBench Q24) |                   0.191 |
| Q26 (ClickBench Q25) |                   0.179 |
| Q27 (ClickBench Q26) |                   0.286 |
| Q28 (ClickBench Q27) |                   3.180 |
| Q29 (ClickBench Q28) |                  11.122 |
| Q30 (ClickBench Q29) |                   0.080 |
| Q31 (ClickBench Q30) |                   0.929 |
| Q32 (ClickBench Q31) |                   1.046 |
| Q33 (ClickBench Q32) |                   6.570 |
| Q34 (ClickBench Q33) |                   6.330 |
| Q35 (ClickBench Q34) |                  12.300 |
| Q36 (ClickBench Q35) |                   0.669 |
| Q37 (ClickBench Q36) |                   0.239 |
| Q38 (ClickBench Q37) |                   0.062 |
| Q39 (ClickBench Q38) |                   0.054 |
| Q40 (ClickBench Q39) |                   0.284 |
| Q41 (ClickBench Q40) |                   0.065 |
| Q42 (ClickBench Q41) |                   0.054 |
| Q43 (ClickBench Q42) |                   0.050 |

### Latency of Timer Execution [ms]
| Queries              |   doris-1-1-1-1-1 |
|:---------------------|------------------:|
| Q1 (ClickBench Q0)   |             49.76 |
| Q2 (ClickBench Q1)   |             60.17 |
| Q3 (ClickBench Q2)   |             79.37 |
| Q4 (ClickBench Q3)   |            240.33 |
| Q5 (ClickBench Q4)   |             80.67 |
| Q6 (ClickBench Q5)   |            917.05 |
| Q7 (ClickBench Q6)   |              4.98 |
| Q8 (ClickBench Q7)   |             44.68 |
| Q9 (ClickBench Q8)   |            450.45 |
| Q10 (ClickBench Q9)  |            757.02 |
| Q11 (ClickBench Q10) |            168.05 |
| Q12 (ClickBench Q11) |            117.11 |
| Q13 (ClickBench Q12) |            442.59 |
| Q14 (ClickBench Q13) |           1036.18 |
| Q15 (ClickBench Q14) |            550.73 |
| Q16 (ClickBench Q15) |            249.34 |
| Q17 (ClickBench Q16) |           1310.89 |
| Q18 (ClickBench Q17) |            150.48 |
| Q19 (ClickBench Q18) |           2461.09 |
| Q20 (ClickBench Q19) |             26.36 |
| Q21 (ClickBench Q20) |           2788.10 |
| Q22 (ClickBench Q21) |           2469.62 |
| Q23 (ClickBench Q22) |           5389.62 |
| Q24 (ClickBench Q23) |            911.73 |
| Q25 (ClickBench Q24) |            190.93 |
| Q26 (ClickBench Q25) |            179.39 |
| Q27 (ClickBench Q26) |            286.50 |
| Q28 (ClickBench Q27) |           3179.67 |
| Q29 (ClickBench Q28) |          11121.92 |
| Q30 (ClickBench Q29) |             80.20 |
| Q31 (ClickBench Q30) |            929.20 |
| Q32 (ClickBench Q31) |           1046.36 |
| Q33 (ClickBench Q32) |           6570.42 |
| Q34 (ClickBench Q33) |           6329.57 |
| Q35 (ClickBench Q34) |          12299.55 |
| Q36 (ClickBench Q35) |            669.33 |
| Q37 (ClickBench Q36) |            239.03 |
| Q38 (ClickBench Q37) |             61.82 |
| Q39 (ClickBench Q38) |             54.32 |
| Q40 (ClickBench Q39) |            283.61 |
| Q41 (ClickBench Q40) |             64.59 |
| Q42 (ClickBench Q41) |             54.26 |
| Q43 (ClickBench Q42) |             49.57 |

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

DorisCluster, with one frontend and three backends (`-nw 3`), each backend with 16 CPU and 32 GiB RAM, and three
copies of each tablet (default of Doris):

```bash
bexhoma clickbench -dbms DorisCluster -nw 3 -xdt -xqr 1 -xbatch 10000000 -nlp 4 -ms 1 -t 1800 -rc 16 -lc 16 -lr 32Gi -rr 32Gi -rss 100Gi -ks no run
```

<details>
<summary>Show <a href="https://github.com/Beuth-Erdelt/Benchmark-Experiment-Host-Manager/blob/master/logs_tests/docs_clickbench_doriscluster_summary.md" target="_blank" rel="noopener">docs_clickbench_doriscluster.log</a></summary>

```markdown
## Show Summary

### Workload
ClickBench Queries (hits (all rows))
* Type: clickbench
* Duration: 826s 
* Code: 1798651345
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
  * Experiment uses bexhoma version 0.15.0.
  * Experiment is limited to DBMS ['DorisCluster'].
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
  * Maximum DBMS per experiment is 1.
  * Experiment is stopped and removed from the cluster at the first failed test (-ff).
  * Loading is not checked for idleness: that needs monitoring (-m or -mc).
  * Distributed DBMS uses 3 worker nodes, 0 replicas and 0 shards per node.
  * SUT requests 16 CPU and 32Gi RAM. CPU limit is 16. RAM limit is 32Gi.

### Connections
* doriscluster-1-1-1-1-1 uses docker image apache/doris:fe-4.1.5
  * RAM:2164173156352
  * CPU:INTEL(R) XEON(R) PLATINUM 8570
  * Cores:224
  * host:6.8.0-147-generic
  * node:cl-worker36
  * disk:792640
  * cpu_list:0-223
  * requests_cpu:16
  * requests_memory:32Gi
  * limits_cpu:16
  * limits_memory:32Gi
  * fe 0
    * RAM:2164173156352
    * CPU:INTEL(R) XEON(R) PLATINUM 8570
    * Cores:224
    * host:6.8.0-147-generic
    * node:cl-worker36
    * disk:792640
    * datadisk:1
    * cpu_list:0-223
  * worker 0
    * RAM:2164173156352
    * CPU:INTEL(R) XEON(R) PLATINUM 8570
    * Cores:224
    * host:6.8.0-147-generic
    * node:cl-worker36
    * disk:792640
    * datadisk:30627
    * cpu_list:0-223
  * worker 1
    * RAM:1081742733312
    * CPU:AMD EPYC 7502 32-Core Processor
    * Cores:128
    * host:6.8.0-146-generic
    * node:cl-worker29
    * disk:702405
    * datadisk:28832
    * cpu_list:0-127
  * worker 2
    * RAM:1081853997056
    * CPU:Intel(R) Xeon(R) Gold 6438Y+
    * Cores:128
    * host:6.8.0-137-generic
    * node:cl-worker37
    * disk:513789
    * datadisk:29692
    * cpu_list:0-127
  * resources_total: 49.25 CPU, 106.5 GiB RAM requested in 5 pods
    * fe: 1 x, 1.0 CPU, 10.0 GiB RAM
    * worker: 3 x, 48.0 CPU, 96.0 GiB RAM
    * sut: 1 x, 0.25 CPU, 0.5 GiB RAM
  * load_durability: relaxed
  * eval_parameters
    * code:1798651345
    * BEXHOMA_WORKERS:3

### Ingestion
* DorisCluster-1: 4 of 4 units ok

### SUT Container Restarts
* bexhoma-sut-doriscluster-1-1798651345-667c9d458d-27z7l: 0
* bx-fe-doc-1-1798651345-0: 0
* bx-w-doc-1-1798651345-0: 0
* bx-w-doc-1-1798651345-1: 0
* bx-w-doc-1-1798651345-2: 0

### Workflow

#### Actual

* DBMS DorisCluster-1 - Experiment 1 Client 1: clickbench (1 pods)

#### Planned

* DBMS DorisCluster-1 - Experiment 1 Client 1: clickbench (1 pods)

### Loading

#### Per Run

| DBMS             |   experiment_run |   SF |   time_load |   time_preload |   time_generate |   time_ingest |   time_postload |   loading_pods |   threads | tenant_id   | type_tenants   |   num_tenants | vol_tenants   |   Throughput [SF/h] | loading_inherited   |
|:-----------------|-----------------:|-----:|------------:|---------------:|----------------:|--------------:|----------------:|---------------:|----------:|:------------|:---------------|--------------:|:--------------|--------------------:|:--------------------|
| DorisCluster-1-1 |                1 |    1 |      284.00 |           8.00 |            1.00 |        269.00 |            6.00 |              4 |         0 |             | None           |             0 | False         |               12.68 | False               |

### Benchmarking

#### Phase Factors

| phase              | configuration   |
|:-------------------|:----------------|
| doriscluster-1-1-1 | DorisCluster-1  |

One row per phase, with only the setup that differs between phases; everything else is the same for all phases. Columns are named as in the connection parameters: `pods` is the number of benchmarker pods of the phase, `host_requests_*`/`host_limits_*` are the SUT's resources, `arg_*` its DBMS arguments.

#### Per Connection

| connection             | phase              | job                  |   experiment_run |   client |   benchmark_run |   child |   SF |   num_of_queries |   num_of_executions |   time [s] |   Geo Times [s] |   Power@Size [~Q/h] |   Throughput@Size |   tenant_id |
|:-----------------------|:-------------------|:---------------------|-----------------:|---------:|----------------:|--------:|-----:|-----------------:|--------------------:|-----------:|----------------:|--------------------:|------------------:|------------:|
| doriscluster-1-1-1-1-1 | doriscluster-1-1-1 | doriscluster-1-1-1-1 |                1 |        1 |               1 |       1 | 1.00 |               43 |                  43 |         41 |            0.38 |             9458.26 |           3775.61 |          -1 |

#### Per Phase

| DBMS               | phase              |   experiment_run |   client |   benchmark_run |   pod_count |   SF |   num_of_queries |   num_of_executions |   time [s] |   Geo Times [s] |   Power@Size [~Q/h] |   Throughput@Size |   tenant_id |
|:-------------------|:-------------------|-----------------:|---------:|----------------:|------------:|-----:|-----------------:|--------------------:|-----------:|----------------:|--------------------:|------------------:|------------:|
| doriscluster-1-1-1 | doriscluster-1-1-1 |                1 |        1 |               1 |           1 | 1.00 |               43 |                  43 |         41 |            0.38 |             9458.26 |           3775.61 |          -1 |

#### Query Completion per Phase

| phase              |   pods | Q1 (ClickBench Q0)   | Q2 (ClickBench Q1)   | Q3 (ClickBench Q2)   | Q4 (ClickBench Q3)   | Q5 (ClickBench Q4)   | Q6 (ClickBench Q5)   | Q7 (ClickBench Q6)   | Q8 (ClickBench Q7)   | Q9 (ClickBench Q8)   | Q10 (ClickBench Q9)   | Q11 (ClickBench Q10)   | Q12 (ClickBench Q11)   | Q13 (ClickBench Q12)   | Q14 (ClickBench Q13)   | Q15 (ClickBench Q14)   | Q16 (ClickBench Q15)   | Q17 (ClickBench Q16)   | Q18 (ClickBench Q17)   | Q19 (ClickBench Q18)   | Q20 (ClickBench Q19)   | Q21 (ClickBench Q20)   | Q22 (ClickBench Q21)   | Q23 (ClickBench Q22)   | Q24 (ClickBench Q23)   | Q25 (ClickBench Q24)   | Q26 (ClickBench Q25)   | Q27 (ClickBench Q26)   | Q28 (ClickBench Q27)   | Q29 (ClickBench Q28)   | Q30 (ClickBench Q29)   | Q31 (ClickBench Q30)   | Q32 (ClickBench Q31)   | Q33 (ClickBench Q32)   | Q34 (ClickBench Q33)   | Q35 (ClickBench Q34)   | Q36 (ClickBench Q35)   | Q37 (ClickBench Q36)   | Q38 (ClickBench Q37)   | Q39 (ClickBench Q38)   | Q40 (ClickBench Q39)   | Q41 (ClickBench Q40)   | Q42 (ClickBench Q41)   | Q43 (ClickBench Q42)   | complete   |
|:-------------------|-------:|:---------------------|:---------------------|:---------------------|:---------------------|:---------------------|:---------------------|:---------------------|:---------------------|:---------------------|:----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------|
| doriscluster-1-1-1 |      1 | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                   | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | yes        |

Pods that completed each query, out of the pods the phase ran (`completed/pods`). Counted per phase, so a failure in one phase does not change another phase's row. `complete` = every pod completed every active query.

### ClickBench Runs [s]

| connection             |   queries run 1 |   run 1 sum [s] |   run 1 geo [s] |
|:-----------------------|----------------:|----------------:|----------------:|
| doriscluster-1-1-1-1-1 |              43 |          35.300 |           0.381 |

Run 1 = first run of each query; the queries ran fewer than three times (-xqr), so there is no hot run. No caches are dropped before run 1. Sum and geometric mean over the queries with a value; `queries` counts them.

### ClickBench Runs per Query [s]

| Queries              |   doriscluster-1-1-1-1-1 run 1 |
|:---------------------|-------------------------------:|
| Q1 (ClickBench Q0)   |                          0.128 |
| Q2 (ClickBench Q1)   |                          0.070 |
| Q3 (ClickBench Q2)   |                          0.113 |
| Q4 (ClickBench Q3)   |                          0.155 |
| Q5 (ClickBench Q4)   |                          0.241 |
| Q6 (ClickBench Q5)   |                          0.855 |
| Q7 (ClickBench Q6)   |                          0.054 |
| Q8 (ClickBench Q7)   |                          0.126 |
| Q9 (ClickBench Q8)   |                          0.460 |
| Q10 (ClickBench Q9)  |                          0.658 |
| Q11 (ClickBench Q10) |                          0.183 |
| Q12 (ClickBench Q11) |                          0.231 |
| Q13 (ClickBench Q12) |                          0.700 |
| Q14 (ClickBench Q13) |                          0.816 |
| Q15 (ClickBench Q14) |                          0.836 |
| Q16 (ClickBench Q15) |                          0.281 |
| Q17 (ClickBench Q16) |                          0.764 |
| Q18 (ClickBench Q17) |                          0.134 |
| Q19 (ClickBench Q18) |                          1.140 |
| Q20 (ClickBench Q19) |                          0.018 |
| Q21 (ClickBench Q20) |                          0.779 |
| Q22 (ClickBench Q21) |                          0.399 |
| Q23 (ClickBench Q22) |                          1.165 |
| Q24 (ClickBench Q23) |                          0.473 |
| Q25 (ClickBench Q24) |                          0.135 |
| Q26 (ClickBench Q25) |                          0.176 |
| Q27 (ClickBench Q26) |                          0.140 |
| Q28 (ClickBench Q27) |                          1.273 |
| Q29 (ClickBench Q28) |                          4.914 |
| Q30 (ClickBench Q29) |                          0.075 |
| Q31 (ClickBench Q30) |                          0.608 |
| Q32 (ClickBench Q31) |                          0.860 |
| Q33 (ClickBench Q32) |                          5.351 |
| Q34 (ClickBench Q33) |                          4.392 |
| Q35 (ClickBench Q34) |                          3.960 |
| Q36 (ClickBench Q35) |                          0.607 |
| Q37 (ClickBench Q36) |                          0.246 |
| Q38 (ClickBench Q37) |                          0.267 |
| Q39 (ClickBench Q38) |                          0.206 |
| Q40 (ClickBench Q39) |                          0.427 |
| Q41 (ClickBench Q40) |                          0.275 |
| Q42 (ClickBench Q41) |                          0.256 |
| Q43 (ClickBench Q42) |                          0.349 |

### Latency of Timer Execution [ms]
| Queries              |   doriscluster-1-1-1-1-1 |
|:---------------------|-------------------------:|
| Q1 (ClickBench Q0)   |                   128.46 |
| Q2 (ClickBench Q1)   |                    70.03 |
| Q3 (ClickBench Q2)   |                   112.51 |
| Q4 (ClickBench Q3)   |                   155.45 |
| Q5 (ClickBench Q4)   |                   240.66 |
| Q6 (ClickBench Q5)   |                   854.94 |
| Q7 (ClickBench Q6)   |                    54.06 |
| Q8 (ClickBench Q7)   |                   125.66 |
| Q9 (ClickBench Q8)   |                   459.80 |
| Q10 (ClickBench Q9)  |                   657.62 |
| Q11 (ClickBench Q10) |                   183.15 |
| Q12 (ClickBench Q11) |                   231.36 |
| Q13 (ClickBench Q12) |                   700.14 |
| Q14 (ClickBench Q13) |                   815.91 |
| Q15 (ClickBench Q14) |                   836.31 |
| Q16 (ClickBench Q15) |                   281.22 |
| Q17 (ClickBench Q16) |                   764.43 |
| Q18 (ClickBench Q17) |                   134.43 |
| Q19 (ClickBench Q18) |                  1140.29 |
| Q20 (ClickBench Q19) |                    18.36 |
| Q21 (ClickBench Q20) |                   779.44 |
| Q22 (ClickBench Q21) |                   398.55 |
| Q23 (ClickBench Q22) |                  1165.44 |
| Q24 (ClickBench Q23) |                   472.63 |
| Q25 (ClickBench Q24) |                   135.45 |
| Q26 (ClickBench Q25) |                   176.08 |
| Q27 (ClickBench Q26) |                   139.94 |
| Q28 (ClickBench Q27) |                  1273.50 |
| Q29 (ClickBench Q28) |                  4914.40 |
| Q30 (ClickBench Q29) |                    74.80 |
| Q31 (ClickBench Q30) |                   607.57 |
| Q32 (ClickBench Q31) |                   860.33 |
| Q33 (ClickBench Q32) |                  5351.17 |
| Q34 (ClickBench Q33) |                  4391.71 |
| Q35 (ClickBench Q34) |                  3960.36 |
| Q36 (ClickBench Q35) |                   606.98 |
| Q37 (ClickBench Q36) |                   245.82 |
| Q38 (ClickBench Q37) |                   267.18 |
| Q39 (ClickBench Q38) |                   206.08 |
| Q40 (ClickBench Q39) |                   427.30 |
| Q41 (ClickBench Q40) |                   275.23 |
| Q42 (ClickBench Q41) |                   255.74 |
| Q43 (ClickBench Q42) |                   349.37 |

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

## Data Sources

With `-xsrc`, the queries read the data from a loaded table or from one Parquet file (`hits.parquet`), which is on the volume of the SUT or in its S3 bucket.
The runs below use the first 10 million rows (`-xrows`).

* Each source is a configuration of its own; the summary lists it as `DATA_SOURCE` under `### Connections` and as `data_source` in the Phase Factors table.
* `parquet-s3` needs an object store in `cluster.config`, see [Object Storage](Storage.md#object-storage).
* The load of a Parquet source copies or uploads a file, it does not build a table.
* `-nc 2` with `-rst` repeats the run on the same volume and bucket, so the second repetition does not load again.
* `-rsr` removes existing volumes and buckets of these configurations first.
* Phases that are shorter than the monitoring interval show `n/a` in the monitoring tables.
* The address of the object store and the names of the buckets are replaced by `<redacted>`.

See [PgDuckDB](DBMS.md#pgduckdb), [ClickHouse](DBMS.md#clickhouse) and [StarRocks](DBMS.md#starrocks) for how each DBMS reads the file.

PgDuckDB with all three sources, and the server settings of the run above:

```bash
bexhoma clickbench -dbms PgDuckDB -xsrc table,parquet,parquet-s3 -xrows 10000000 -xis -m -ma -xqr 3 -xbatch 10000000 -nlp 4 -nc 2 -ms 1 -t 1800 -rc 16 -lc 16 -lr 32Gi -rr 32Gi -rst nvme -rss 50Gi -rsr -ks no \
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
<summary>Show <a href="https://github.com/Beuth-Erdelt/Benchmark-Experiment-Host-Manager/blob/master/logs_tests/docs_clickbench_pgduckdb_sources_summary.md" target="_blank" rel="noopener">docs_clickbench_pgduckdb_sources.log</a></summary>

```markdown
## Show Summary

### Workload
ClickBench Queries (10,000,000 rows of hits)
* Type: clickbench
* Duration: 3689s 
* Code: 1798473662
* This includes the 43 queries of ClickBench (https://github.com/ClickHouse/ClickBench) on the table hits, with the constants of upstream ClickBench. Each query runs three times: run 1, and the hot run = the smaller of runs 2 and 3.
* This experiment compares run time and resource consumption of the ClickBench queries in different DBMS.
  * Data is the hits table of ClickBench, downloaded by the generator (URL and SHA-256 in its log).
  * Import is limited to the first 10,000,000 rows (-xrows).
  * Queries read their data from: table, parquet, parquet-s3 (-xsrc).
  * Each loading pod sends its rows in load commands of 10,000,000 rows, each committed on its own (-xbatch).
  * ClickBench data is loaded and benchmark is executed.
  * Queries use the constants of upstream ClickBench (-xqv fixed).
  * Each query runs 3 times in one stream (upstream: 3). Run 1 is the first run of a query; the hot run is the smaller of runs 2 and 3. No caches are dropped before run 1.
  * Timeout per query is 1800.
  * Import sets statistics recomputation after loading.
  * Load durability is relaxed (-xld; restored after the load).
  * Experiment uses bexhoma version 0.14.4.
  * System metrics are monitored by a cluster-wide installation for the SUT.
  * Application metrics are monitored by sidecar containers.
  * Experiment is limited to DBMS ['PgDuckDB'].
  * Import is handled by 4 processes (pods).
  * Loading is fixed to cl-worker38.
  * Benchmarking is fixed to cl-worker38.
  * SUT is fixed to cl-worker36.
  * Each query is repeated 3 times.
  * Database is persisted to disk of type nvme and size 50Gi.
  * Loading is tested with [1] threads, split into [4] pods.
  * Benchmarking is tested with [1] threads, split into [1] pods.
  * Benchmarking is run as [1] times the number of benchmarking pods.
  * Experiment is run 2 times.
  * Maximum DBMS across the whole cluster is 1.
  * Experiment is stopped and removed from the cluster at the first failed test (-ff).
  * Loading of a configuration is aborted when its SUT and loading pods stay idle (below 0.05 CPUs) for 15 minutes.
  * Deployment parameter overrides: [({'kind': 'deployment', 'workload': 'bexhoma-deployment-pg-duck', 'config': '', 'container': 'dbms', 'param': 'duckdb.force_execution', 'target': 'container'}, 'on'), ({'kind': 'deployment', 'workload': 'bexhoma-deployment-pg-duck', 'config': '', 'container': 'dbms', 'param': 'duckdb.max_memory', 'target': 'container'}, '8GB'), ({'kind': 'deployment', 'workload': 'bexhoma-deployment-pg-duck', 'config': '', 'container': 'dbms', 'param': 'shared_buffers', 'target': 'container'}, '8GB'), ({'kind': 'deployment', 'workload': 'bexhoma-deployment-pg-duck', 'config': '', 'container': 'dbms', 'param': 'effective_cache_size', 'target': 'container'}, '24GB'), ({'kind': 'deployment', 'workload': 'bexhoma-deployment-pg-duck', 'config': '', 'container': 'dbms', 'param': 'max_worker_processes', 'target': 'container'}, '31'), ({'kind': 'deployment', 'workload': 'bexhoma-deployment-pg-duck', 'config': '', 'container': 'dbms', 'param': 'max_parallel_workers', 'target': 'container'}, '16'), ({'kind': 'deployment', 'workload': 'bexhoma-deployment-pg-duck', 'config': '', 'container': 'dbms', 'param': 'max_parallel_workers_per_gather', 'target': 'container'}, '8'), ({'kind': 'deployment', 'workload': 'bexhoma-deployment-pg-duck', 'config': '', 'container': 'dbms', 'param': 'max_parallel_maintenance_workers', 'target': 'container'}, '8'), ({'kind': 'deployment', 'workload': 'bexhoma-deployment-pg-duck', 'config': '', 'container': 'dbms', 'param': 'work_mem', 'target': 'container'}, '64MB')].
  * SUT requests 16 CPU and 32Gi RAM. CPU limit is 16. RAM limit is 32Gi.
  * Object store is ceph.

### Connections
* pgduckdb-1-1-1-1-1 uses docker image pgduckdb/pgduckdb:18-v1.2.2
  * RAM:2164173156352
  * CPU:INTEL(R) XEON(R) PLATINUM 8570
  * Cores:224
  * host:6.8.0-147-generic
  * node:cl-worker36
  * disk:686114
  * datadisk:13396
  * volume_size:49G
  * volume_used:14G
  * cpu_list:0-223
  * args:['-c', 'shared_preload_libraries=pg_duckdb', '-c', 'duckdb.max_memory=8GB', '-c', 'duckdb.threads=-1', '-c', 'max_connections=640', '-c', 'max_worker_processes=31', '-c', 'max_parallel_workers=16', '-c', 'max_parallel_workers_per_gather=8', '-c', 'max_parallel_maintenance_workers=8', '-c', 'shared_buffers=8GB', '-c', 'effective_cache_size=24GB', '-c', 'work_mem=64MB', '-c', 'maintenance_work_mem=2GB', '-c', 'autovacuum=off', '-c', 'wal_level=minimal', '-c', 'max_wal_senders=0', '-c', 'max_wal_size=32GB', '-c', 'checkpoint_timeout=1h', '-c', 'checkpoint_completion_target=1.0', '-c', 'lock_timeout=30s', '-c', 'idle_in_transaction_session_timeout=30000', '-c', 'duckdb.force_execution=on']
  * requests_cpu:16
  * requests_memory:32Gi
  * limits_cpu:16
  * limits_memory:32Gi
  * resources_total: 16.0 CPU, 32.0 GiB RAM requested in 1 pods
    * sut: 1 x, 16.0 CPU, 32.0 GiB RAM
  * load_durability: relaxed
  * eval_parameters
    * code:1798473662
    * DATA_SOURCE:table
* pgduckdb-1-2-1-1-1 uses docker image pgduckdb/pgduckdb:18-v1.2.2
  * RAM:2164173156352
  * CPU:INTEL(R) XEON(R) PLATINUM 8570
  * Cores:224
  * host:6.8.0-147-generic
  * node:cl-worker36
  * disk:686254
  * datadisk:13396
  * volume_size:49G
  * volume_used:14G
  * cpu_list:0-223
  * args:['-c', 'shared_preload_libraries=pg_duckdb', '-c', 'duckdb.max_memory=8GB', '-c', 'duckdb.threads=-1', '-c', 'max_connections=640', '-c', 'max_worker_processes=31', '-c', 'max_parallel_workers=16', '-c', 'max_parallel_workers_per_gather=8', '-c', 'max_parallel_maintenance_workers=8', '-c', 'shared_buffers=8GB', '-c', 'effective_cache_size=24GB', '-c', 'work_mem=64MB', '-c', 'maintenance_work_mem=2GB', '-c', 'autovacuum=off', '-c', 'wal_level=minimal', '-c', 'max_wal_senders=0', '-c', 'max_wal_size=32GB', '-c', 'checkpoint_timeout=1h', '-c', 'checkpoint_completion_target=1.0', '-c', 'lock_timeout=30s', '-c', 'idle_in_transaction_session_timeout=30000', '-c', 'duckdb.force_execution=on']
  * requests_cpu:16
  * requests_memory:32Gi
  * limits_cpu:16
  * limits_memory:32Gi
  * resources_total: 16.0 CPU, 32.0 GiB RAM requested in 1 pods
    * sut: 1 x, 16.0 CPU, 32.0 GiB RAM
  * load_durability: relaxed
  * eval_parameters
    * code:1798473662
    * DATA_SOURCE:table
* pgduckdb-2-1-1-1-1 uses docker image pgduckdb/pgduckdb:18-v1.2.2
  * RAM:2164173156352
  * CPU:INTEL(R) XEON(R) PLATINUM 8570
  * Cores:224
  * host:6.8.0-147-generic
  * node:cl-worker36
  * disk:686849
  * datadisk:1373
  * volume_size:49G
  * volume_used:1.4G
  * cpu_list:0-223
  * args:['-c', 'shared_preload_libraries=pg_duckdb', '-c', 'duckdb.max_memory=8GB', '-c', 'duckdb.threads=-1', '-c', 'max_connections=640', '-c', 'max_worker_processes=31', '-c', 'max_parallel_workers=16', '-c', 'max_parallel_workers_per_gather=8', '-c', 'max_parallel_maintenance_workers=8', '-c', 'shared_buffers=8GB', '-c', 'effective_cache_size=24GB', '-c', 'work_mem=64MB', '-c', 'maintenance_work_mem=2GB', '-c', 'autovacuum=off', '-c', 'wal_level=minimal', '-c', 'max_wal_senders=0', '-c', 'max_wal_size=32GB', '-c', 'checkpoint_timeout=1h', '-c', 'checkpoint_completion_target=1.0', '-c', 'lock_timeout=30s', '-c', 'idle_in_transaction_session_timeout=30000', '-c', 'duckdb.force_execution=on']
  * requests_cpu:16
  * requests_memory:32Gi
  * limits_cpu:16
  * limits_memory:32Gi
  * resources_total: 16.0 CPU, 32.0 GiB RAM requested in 1 pods
    * sut: 1 x, 16.0 CPU, 32.0 GiB RAM
  * load_durability: relaxed
  * eval_parameters
    * code:1798473662
    * DATA_SOURCE:parquet
* pgduckdb-2-2-1-1-1 uses docker image pgduckdb/pgduckdb:18-v1.2.2
  * RAM:2164173156352
  * CPU:INTEL(R) XEON(R) PLATINUM 8570
  * Cores:224
  * host:6.8.0-147-generic
  * node:cl-worker36
  * disk:686231
  * datadisk:1373
  * volume_size:49G
  * volume_used:1.4G
  * cpu_list:0-223
  * args:['-c', 'shared_preload_libraries=pg_duckdb', '-c', 'duckdb.max_memory=8GB', '-c', 'duckdb.threads=-1', '-c', 'max_connections=640', '-c', 'max_worker_processes=31', '-c', 'max_parallel_workers=16', '-c', 'max_parallel_workers_per_gather=8', '-c', 'max_parallel_maintenance_workers=8', '-c', 'shared_buffers=8GB', '-c', 'effective_cache_size=24GB', '-c', 'work_mem=64MB', '-c', 'maintenance_work_mem=2GB', '-c', 'autovacuum=off', '-c', 'wal_level=minimal', '-c', 'max_wal_senders=0', '-c', 'max_wal_size=32GB', '-c', 'checkpoint_timeout=1h', '-c', 'checkpoint_completion_target=1.0', '-c', 'lock_timeout=30s', '-c', 'idle_in_transaction_session_timeout=30000', '-c', 'duckdb.force_execution=on']
  * requests_cpu:16
  * requests_memory:32Gi
  * limits_cpu:16
  * limits_memory:32Gi
  * resources_total: 16.0 CPU, 32.0 GiB RAM requested in 1 pods
    * sut: 1 x, 16.0 CPU, 32.0 GiB RAM
  * load_durability: relaxed
  * eval_parameters
    * code:1798473662
    * DATA_SOURCE:parquet
* pgduckdb-3-1-1-1-1 uses docker image pgduckdb/pgduckdb:18-v1.2.2
  * RAM:2164173156352
  * CPU:INTEL(R) XEON(R) PLATINUM 8570
  * Cores:224
  * host:6.8.0-147-generic
  * node:cl-worker36
  * disk:686161
  * datadisk:136
  * volume_size:49G
  * volume_used:136M
  * cpu_list:0-223
  * args:['-c', 'shared_preload_libraries=pg_duckdb', '-c', 'duckdb.max_memory=8GB', '-c', 'duckdb.threads=-1', '-c', 'max_connections=640', '-c', 'max_worker_processes=31', '-c', 'max_parallel_workers=16', '-c', 'max_parallel_workers_per_gather=8', '-c', 'max_parallel_maintenance_workers=8', '-c', 'shared_buffers=8GB', '-c', 'effective_cache_size=24GB', '-c', 'work_mem=64MB', '-c', 'maintenance_work_mem=2GB', '-c', 'autovacuum=off', '-c', 'wal_level=minimal', '-c', 'max_wal_senders=0', '-c', 'max_wal_size=32GB', '-c', 'checkpoint_timeout=1h', '-c', 'checkpoint_completion_target=1.0', '-c', 'lock_timeout=30s', '-c', 'idle_in_transaction_session_timeout=30000', '-c', 'duckdb.force_execution=on']
  * requests_cpu:16
  * requests_memory:32Gi
  * limits_cpu:16
  * limits_memory:32Gi
  * resources_total: 16.0 CPU, 32.0 GiB RAM requested in 1 pods
    * sut: 1 x, 16.0 CPU, 32.0 GiB RAM
  * load_durability: relaxed
  * eval_parameters
    * code:1798473662
    * DATA_SOURCE:parquet-s3
* pgduckdb-3-2-1-1-1 uses docker image pgduckdb/pgduckdb:18-v1.2.2
  * RAM:2164173156352
  * CPU:INTEL(R) XEON(R) PLATINUM 8570
  * Cores:224
  * host:6.8.0-147-generic
  * node:cl-worker36
  * disk:686271
  * datadisk:136
  * volume_size:49G
  * volume_used:136M
  * cpu_list:0-223
  * args:['-c', 'shared_preload_libraries=pg_duckdb', '-c', 'duckdb.max_memory=8GB', '-c', 'duckdb.threads=-1', '-c', 'max_connections=640', '-c', 'max_worker_processes=31', '-c', 'max_parallel_workers=16', '-c', 'max_parallel_workers_per_gather=8', '-c', 'max_parallel_maintenance_workers=8', '-c', 'shared_buffers=8GB', '-c', 'effective_cache_size=24GB', '-c', 'work_mem=64MB', '-c', 'maintenance_work_mem=2GB', '-c', 'autovacuum=off', '-c', 'wal_level=minimal', '-c', 'max_wal_senders=0', '-c', 'max_wal_size=32GB', '-c', 'checkpoint_timeout=1h', '-c', 'checkpoint_completion_target=1.0', '-c', 'lock_timeout=30s', '-c', 'idle_in_transaction_session_timeout=30000', '-c', 'duckdb.force_execution=on']
  * requests_cpu:16
  * requests_memory:32Gi
  * limits_cpu:16
  * limits_memory:32Gi
  * resources_total: 16.0 CPU, 32.0 GiB RAM requested in 1 pods
    * sut: 1 x, 16.0 CPU, 32.0 GiB RAM
  * load_durability: relaxed
  * eval_parameters
    * code:1798473662
    * DATA_SOURCE:parquet-s3

### Object Storage
* PgDuckDB-3-1
  * store: ceph
  * source: claim
  * endpoint: <redacted>:80
  * region: us-east-1
  * path_style: True
  * bucket: <redacted>
  * pair: e070276141e647af
  * reused: False
  * after loading: 1 objects, 1397136564 bytes
* PgDuckDB-3-2
  * store: ceph
  * source: claim
  * endpoint: <redacted>:80
  * region: us-east-1
  * path_style: True
  * bucket: <redacted>
  * pair: e070276141e647af
  * reused: True
  * after loading: 1 objects, 1397136564 bytes

### Inherited Loading
* loading skipped, loading times copied from an earlier repetition: PgDuckDB-1-2, PgDuckDB-2-2, PgDuckDB-3-2

### Data Parameters of Reused Volumes
* PgDuckDB-1: loading values of the volume: script=Schema, indexing=Statistics
* PgDuckDB-2: loading values of the volume: script=Schema, indexing=Statistics
* PgDuckDB-3: loading values of the volume: script=Schema, indexing=Statistics

### Ingestion
* PgDuckDB-1: 4 of 4 units ok
* PgDuckDB-3: 1 of 1 units ok

### SUT Container Restarts
* bexhoma-sut-pgduckdb-1-1798473662-859dd94f7f-dxrh2: 0
* bexhoma-sut-pgduckdb-1-1798473662-66449c56c9-2dndx: 0
* bexhoma-sut-pgduckdb-2-1798473662-bd997fb65-lkqhv: 0
* bexhoma-sut-pgduckdb-2-1798473662-7b456596-ll499: 0
* bexhoma-sut-pgduckdb-3-1798473662-75db5b7b9b-ppsrd: 0
* bexhoma-sut-pgduckdb-3-1798473662-5b47d55fcd-kzlwc: 0

### Workflow

#### Actual

* DBMS PgDuckDB-1 - Experiment 1 Client 1: clickbench (1 pods)
* DBMS PgDuckDB-1 - Experiment 2 Client 1: clickbench (1 pods)
* DBMS PgDuckDB-2 - Experiment 1 Client 1: clickbench (1 pods)
* DBMS PgDuckDB-2 - Experiment 2 Client 1: clickbench (1 pods)
* DBMS PgDuckDB-3 - Experiment 1 Client 1: clickbench (1 pods)
* DBMS PgDuckDB-3 - Experiment 2 Client 1: clickbench (1 pods)

#### Planned

* DBMS PgDuckDB-1 - Experiment 1 Client 1: clickbench (1 pods)
* DBMS PgDuckDB-1 - Experiment 2 Client 1: clickbench (1 pods)
* DBMS PgDuckDB-2 - Experiment 1 Client 1: clickbench (1 pods)
* DBMS PgDuckDB-2 - Experiment 2 Client 1: clickbench (1 pods)
* DBMS PgDuckDB-3 - Experiment 1 Client 1: clickbench (1 pods)
* DBMS PgDuckDB-3 - Experiment 2 Client 1: clickbench (1 pods)

### Loading

#### Per Run

| DBMS         |   experiment_run |   SF |   time_load |   time_preload |   time_generate |   time_ingest |   time_postload |   loading_pods |   threads | tenant_id   | type_tenants   |   num_tenants | vol_tenants   |   Throughput [SF/h] | loading_inherited   |
|:-------------|-----------------:|-----:|------------:|---------------:|----------------:|--------------:|----------------:|---------------:|----------:|:------------|:---------------|--------------:|:--------------|--------------------:|:--------------------|
| PgDuckDB-1-1 |                1 |    1 |      134.00 |          10.00 |            3.00 |         47.00 |           39.00 |              4 |         0 |             | None           |             0 | False         |               26.87 | False               |
| PgDuckDB-1-2 |                2 |    1 |      134.00 |          10.00 |            3.00 |         47.00 |           39.00 |              4 |         0 |             | None           |             0 | False         |               26.87 | True                |
| PgDuckDB-2-1 |                1 |    1 |       40.00 |           8.00 |            0.00 |          0.00 |           30.00 |              1 |         0 |             | None           |             0 | False         |               90.00 | False               |
| PgDuckDB-2-2 |                2 |    1 |       40.00 |           8.00 |            0.00 |          0.00 |           30.00 |              1 |         0 |             | None           |             0 | False         |               90.00 | True                |
| PgDuckDB-3-1 |                1 |    1 |       34.00 |           7.00 |            1.00 |          8.00 |           14.00 |              1 |         0 |             | None           |             0 | False         |              105.88 | False               |
| PgDuckDB-3-2 |                2 |    1 |       34.00 |           7.00 |            1.00 |          8.00 |           14.00 |              1 |         0 |             | None           |             0 | False         |              105.88 | True                |

### Benchmarking

#### Phase Factors

| phase          | configuration   |   experiment_run |   loading_pods |   loading_parameters_PODS_TOTAL |   loading_parameters_PODS_PARALLEL | sut_parameters_BEXHOMA_WORKER_NAME                | sut_parameters_BEXHOMA_WORKER_SERVICE             |   sut_parameters_CLICKBENCH_ROWS | sut_parameters_BEXHOMA_S3_ENDPOINT                 | sut_parameters_BEXHOMA_S3_REGION   | sut_parameters_BEXHOMA_S3_PATH_STYLE   | sut_parameters_BEXHOMA_S3_TLS_VERIFY   |
|:---------------|:----------------|-----------------:|---------------:|--------------------------------:|-----------------------------------:|:--------------------------------------------------|:--------------------------------------------------|---------------------------------:|:---------------------------------------------------|:-----------------------------------|:---------------------------------------|:---------------------------------------|
| pgduckdb-1-1-1 | PgDuckDB-1      |                1 |              4 |                               4 |                                  4 | bx-w-pgd-nvme-clickbench-10000000                 | bx-w-pgd-nvme-clickbench-10000000                 |                          nan     | nan                                                | nan                                | nan                                    | nan                                    |
| pgduckdb-1-2-1 | PgDuckDB-1      |                2 |              4 |                               4 |                                  4 | bx-w-pgd-nvme-clickbench-10000000                 | bx-w-pgd-nvme-clickbench-10000000                 |                          nan     | nan                                                | nan                                | nan                                    | nan                                    |
| pgduckdb-2-1-1 | PgDuckDB-2      |                1 |              1 |                               1 |                                  1 | bx-w-pgd-nvme-clickbench-parquet-10000000         | bx-w-pgd-nvme-clickbench-parquet-10000000         |                            1e+07 | nan                                                | nan                                | nan                                    | nan                                    |
| pgduckdb-2-2-1 | PgDuckDB-2      |                2 |              1 |                               1 |                                  1 | bx-w-pgd-nvme-clickbench-parquet-10000000         | bx-w-pgd-nvme-clickbench-parquet-10000000         |                            1e+07 | nan                                                | nan                                | nan                                    | nan                                    |
| pgduckdb-3-1-1 | PgDuckDB-3      |                1 |              1 |                               1 |                                  1 | bx-w-pgd-nvme-ceph-clickbench-parquet-s3-10000000 | bx-w-pgd-nvme-ceph-clickbench-parquet-s3-10000000 |                          nan     | http://<redacted>:80 | us-east-1                          | true                                   | true                                   |
| pgduckdb-3-2-1 | PgDuckDB-3      |                2 |              1 |                               1 |                                  1 | bx-w-pgd-nvme-ceph-clickbench-parquet-s3-10000000 | bx-w-pgd-nvme-ceph-clickbench-parquet-s3-10000000 |                          nan     | http://<redacted>:80 | us-east-1                          | true                                   | true                                   |

One row per phase, with only the setup that differs between phases; everything else is the same for all phases. Columns are named as in the connection parameters: `pods` is the number of benchmarker pods of the phase, `host_requests_*`/`host_limits_*` are the SUT's resources, `arg_*` its DBMS arguments.

#### Per Connection

| connection         | phase          | job              |   experiment_run |   client |   benchmark_run |   child |   SF |   num_of_queries |   num_of_executions |   time [s] |   Geo Times [s] |   Power@Size [~Q/h] |   Throughput@Size |   tenant_id |
|:-------------------|:---------------|:-----------------|-----------------:|---------:|----------------:|--------:|-----:|-----------------:|--------------------:|-----------:|----------------:|--------------------:|------------------:|------------:|
| pgduckdb-1-1-1-1-1 | pgduckdb-1-1-1 | pgduckdb-1-1-1-1 |                1 |        1 |               1 |       1 | 1.00 |               43 |                 129 |        319 |            2.28 |             1578.74 |           1455.80 |          -1 |
| pgduckdb-1-2-1-1-1 | pgduckdb-1-2-1 | pgduckdb-1-2-1-1 |                2 |        1 |               1 |       1 | 1.00 |               43 |                 129 |        344 |            2.31 |             1561.76 |           1350.00 |          -1 |
| pgduckdb-2-1-1-1-1 | pgduckdb-2-1-1 | pgduckdb-2-1-1-1 |                1 |        1 |               1 |       1 | 1.00 |               43 |                 129 |         20 |            0.08 |            45242.77 |          23220.00 |          -1 |
| pgduckdb-2-2-1-1-1 | pgduckdb-2-2-1 | pgduckdb-2-2-1-1 |                2 |        1 |               1 |       1 | 1.00 |               43 |                 129 |         21 |            0.08 |            45493.26 |          22114.29 |          -1 |
| pgduckdb-3-1-1-1-1 | pgduckdb-3-1-1 | pgduckdb-3-1-1-1 |                1 |        1 |               1 |       1 | 1.00 |               43 |                 129 |         30 |            0.09 |            39067.09 |          15480.00 |          -1 |
| pgduckdb-3-2-1-1-1 | pgduckdb-3-2-1 | pgduckdb-3-2-1-1 |                2 |        1 |               1 |       1 | 1.00 |               43 |                 129 |         28 |            0.09 |            39083.95 |          16585.71 |          -1 |

#### Per Phase

| DBMS           | phase          |   experiment_run |   client |   benchmark_run |   pod_count |   SF |   num_of_queries |   num_of_executions |   time [s] |   Geo Times [s] |   Power@Size [~Q/h] |   Throughput@Size |   tenant_id |
|:---------------|:---------------|-----------------:|---------:|----------------:|------------:|-----:|-----------------:|--------------------:|-----------:|----------------:|--------------------:|------------------:|------------:|
| pgduckdb-1-1-1 | pgduckdb-1-1-1 |                1 |        1 |               1 |           1 | 1.00 |               43 |                 129 |        319 |            2.28 |             1578.74 |           1455.80 |          -1 |
| pgduckdb-1-2-1 | pgduckdb-1-2-1 |                2 |        1 |               1 |           1 | 1.00 |               43 |                 129 |        344 |            2.31 |             1561.76 |           1350.00 |          -1 |
| pgduckdb-2-1-1 | pgduckdb-2-1-1 |                1 |        1 |               1 |           1 | 1.00 |               43 |                 129 |         20 |            0.08 |            45242.77 |          23220.00 |          -1 |
| pgduckdb-2-2-1 | pgduckdb-2-2-1 |                2 |        1 |               1 |           1 | 1.00 |               43 |                 129 |         21 |            0.08 |            45493.26 |          22114.29 |          -1 |
| pgduckdb-3-1-1 | pgduckdb-3-1-1 |                1 |        1 |               1 |           1 | 1.00 |               43 |                 129 |         30 |            0.09 |            39067.09 |          15480.00 |          -1 |
| pgduckdb-3-2-1 | pgduckdb-3-2-1 |                2 |        1 |               1 |           1 | 1.00 |               43 |                 129 |         28 |            0.09 |            39083.95 |          16585.71 |          -1 |

#### Query Completion per Phase

| phase          |   pods | Q1 (ClickBench Q0)   | Q2 (ClickBench Q1)   | Q3 (ClickBench Q2)   | Q4 (ClickBench Q3)   | Q5 (ClickBench Q4)   | Q6 (ClickBench Q5)   | Q7 (ClickBench Q6)   | Q8 (ClickBench Q7)   | Q9 (ClickBench Q8)   | Q10 (ClickBench Q9)   | Q11 (ClickBench Q10)   | Q12 (ClickBench Q11)   | Q13 (ClickBench Q12)   | Q14 (ClickBench Q13)   | Q15 (ClickBench Q14)   | Q16 (ClickBench Q15)   | Q17 (ClickBench Q16)   | Q18 (ClickBench Q17)   | Q19 (ClickBench Q18)   | Q20 (ClickBench Q19)   | Q21 (ClickBench Q20)   | Q22 (ClickBench Q21)   | Q23 (ClickBench Q22)   | Q24 (ClickBench Q23)   | Q25 (ClickBench Q24)   | Q26 (ClickBench Q25)   | Q27 (ClickBench Q26)   | Q28 (ClickBench Q27)   | Q29 (ClickBench Q28)   | Q30 (ClickBench Q29)   | Q31 (ClickBench Q30)   | Q32 (ClickBench Q31)   | Q33 (ClickBench Q32)   | Q34 (ClickBench Q33)   | Q35 (ClickBench Q34)   | Q36 (ClickBench Q35)   | Q37 (ClickBench Q36)   | Q38 (ClickBench Q37)   | Q39 (ClickBench Q38)   | Q40 (ClickBench Q39)   | Q41 (ClickBench Q40)   | Q42 (ClickBench Q41)   | Q43 (ClickBench Q42)   | complete   |
|:---------------|-------:|:---------------------|:---------------------|:---------------------|:---------------------|:---------------------|:---------------------|:---------------------|:---------------------|:---------------------|:----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------|
| pgduckdb-1-1-1 |      1 | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                   | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | yes        |
| pgduckdb-1-2-1 |      1 | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                   | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | yes        |
| pgduckdb-2-1-1 |      1 | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                   | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | yes        |
| pgduckdb-2-2-1 |      1 | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                   | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | yes        |
| pgduckdb-3-1-1 |      1 | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                   | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | yes        |
| pgduckdb-3-2-1 |      1 | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                   | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | yes        |

Pods that completed each query, out of the pods the phase ran (`completed/pods`). Counted per phase, so a failure in one phase does not change another phase's row. `complete` = every pod completed every active query.

### ClickBench Runs [s]

| connection         |   queries run 1 |   run 1 sum [s] |   run 1 geo [s] |   queries hot |   hot sum [s] |   hot geo [s] |
|:-------------------|----------------:|----------------:|----------------:|--------------:|--------------:|--------------:|
| pgduckdb-1-1-1-1-1 |              43 |         106.463 |           2.284 |            43 |        96.099 |         2.085 |
| pgduckdb-1-2-1-1-1 |              43 |         124.279 |           2.519 |            43 |       100.187 |         2.144 |
| pgduckdb-2-1-1-1-1 |              43 |           6.088 |           0.089 |            43 |         5.287 |         0.076 |
| pgduckdb-2-2-1-1-1 |              43 |           6.899 |           0.092 |            43 |         5.024 |         0.074 |
| pgduckdb-3-1-1-1-1 |              43 |          12.785 |           0.184 |            43 |         5.517 |         0.084 |
| pgduckdb-3-2-1-1-1 |              43 |          13.083 |           0.187 |            43 |         5.811 |         0.086 |

Run 1 = first run of each query, hot = smaller of runs 2 and 3 (missing unless both succeeded), as upstream ClickBench. No caches are dropped before run 1. Sum and geometric mean over the queries with a value; `queries` counts them.

### ClickBench Runs per Query [s]

| Queries              |   pgduckdb-1-1-1-1-1 run 1 |   pgduckdb-1-1-1-1-1 hot |   pgduckdb-1-2-1-1-1 run 1 |   pgduckdb-1-2-1-1-1 hot |   pgduckdb-2-1-1-1-1 run 1 |   pgduckdb-2-1-1-1-1 hot |   pgduckdb-2-2-1-1-1 run 1 |   pgduckdb-2-2-1-1-1 hot |   pgduckdb-3-1-1-1-1 run 1 |   pgduckdb-3-1-1-1-1 hot |   pgduckdb-3-2-1-1-1 run 1 |   pgduckdb-3-2-1-1-1 hot |
|:---------------------|---------------------------:|-------------------------:|---------------------------:|-------------------------:|---------------------------:|-------------------------:|---------------------------:|-------------------------:|---------------------------:|-------------------------:|---------------------------:|-------------------------:|
| Q1 (ClickBench Q0)   |                      1.060 |                    0.809 |                     15.552 |                    0.631 |                      0.141 |                    0.015 |                      0.158 |                    0.016 |                      0.765 |                    0.021 |                      0.302 |                    0.020 |
| Q2 (ClickBench Q1)   |                      2.201 |                    1.988 |                      1.722 |                    1.800 |                      0.020 |                    0.018 |                      0.024 |                    0.019 |                      0.319 |                    0.028 |                      0.485 |                    0.025 |
| Q3 (ClickBench Q2)   |                      2.279 |                    2.116 |                      1.869 |                    2.193 |                      0.022 |                    0.020 |                      0.027 |                    0.021 |                      0.208 |                    0.027 |                      0.214 |                    0.026 |
| Q4 (ClickBench Q3)   |                      1.558 |                    1.499 |                      1.322 |                    1.588 |                      0.024 |                    0.022 |                      0.032 |                    0.023 |                      0.240 |                    0.031 |                      0.355 |                    0.028 |
| Q5 (ClickBench Q4)   |                      1.181 |                    1.628 |                      1.316 |                    1.449 |                      0.033 |                    0.032 |                      0.032 |                    0.032 |                      0.043 |                    0.037 |                      0.041 |                    0.036 |
| Q6 (ClickBench Q5)   |                      2.644 |                    2.066 |                      2.567 |                    2.347 |                      0.079 |                    0.077 |                      0.103 |                    0.095 |                      0.345 |                    0.083 |                      0.276 |                    0.089 |
| Q7 (ClickBench Q6)   |                      1.537 |                    1.576 |                      2.067 |                    1.269 |                      0.057 |                    0.057 |                      0.116 |                    0.111 |                      0.128 |                    0.062 |                      0.248 |                    0.062 |
| Q8 (ClickBench Q7)   |                      1.501 |                    1.873 |                      1.554 |                    1.673 |                      0.021 |                    0.020 |                      0.059 |                    0.050 |                      0.027 |                    0.025 |                      0.092 |                    0.053 |
| Q9 (ClickBench Q8)   |                      1.235 |                    1.161 |                      1.738 |                    1.325 |                      0.037 |                    0.036 |                      0.098 |                    0.091 |                      0.231 |                    0.045 |                      0.220 |                    0.085 |
| Q10 (ClickBench Q9)  |                      2.639 |                    2.419 |                      2.783 |                    2.222 |                      0.051 |                    0.049 |                      0.086 |                    0.047 |                      0.075 |                    0.067 |                      0.131 |                    0.127 |
| Q11 (ClickBench Q10) |                      2.396 |                    1.578 |                      1.849 |                    2.073 |                      0.025 |                    0.024 |                      0.029 |                    0.026 |                      0.208 |                    0.039 |                      0.239 |                    0.032 |
| Q12 (ClickBench Q11) |                      1.767 |                    1.709 |                      1.892 |                    2.099 |                      0.027 |                    0.026 |                      0.028 |                    0.026 |                      0.310 |                    0.039 |                      0.068 |                    0.034 |
| Q13 (ClickBench Q12) |                      1.924 |                    2.554 |                      2.104 |                    2.106 |                      0.079 |                    0.074 |                      0.081 |                    0.079 |                      0.091 |                    0.086 |                      0.090 |                    0.079 |
| Q14 (ClickBench Q13) |                      2.233 |                    2.018 |                      2.394 |                    1.930 |                      0.099 |                    0.090 |                      0.095 |                    0.088 |                      0.108 |                    0.097 |                      0.096 |                    0.099 |
| Q15 (ClickBench Q14) |                      2.244 |                    1.933 |                      2.416 |                    2.104 |                      0.098 |                    0.077 |                      0.108 |                    0.090 |                      0.202 |                    0.088 |                      0.394 |                    0.087 |
| Q16 (ClickBench Q15) |                      2.360 |                    1.232 |                      1.818 |                    1.413 |                      0.036 |                    0.033 |                      0.035 |                    0.033 |                      0.044 |                    0.041 |                      0.041 |                    0.038 |
| Q17 (ClickBench Q16) |                      2.309 |                    1.863 |                      2.135 |                    1.958 |                      0.101 |                    0.092 |                      0.124 |                    0.096 |                      0.103 |                    0.100 |                      0.099 |                    0.100 |
| Q18 (ClickBench Q17) |                      2.449 |                    2.525 |                      1.956 |                    2.250 |                      0.090 |                    0.085 |                      0.088 |                    0.091 |                      0.103 |                    0.098 |                      0.126 |                    0.101 |
| Q19 (ClickBench Q18) |                      2.910 |                    2.129 |                      1.956 |                    2.057 |                      0.325 |                    0.292 |                      0.152 |                    0.132 |                      0.358 |                    0.282 |                      0.707 |                    0.279 |
| Q20 (ClickBench Q19) |                      1.305 |                    1.291 |                      2.132 |                    1.638 |                      0.094 |                    0.072 |                      0.040 |                    0.030 |                      0.253 |                    0.035 |                      0.196 |                    0.036 |
| Q21 (ClickBench Q20) |                      3.612 |                    2.489 |                      2.725 |                    4.253 |                      0.319 |                    0.209 |                      0.300 |                    0.201 |                      1.137 |                    0.219 |                      1.459 |                    0.199 |
| Q22 (ClickBench Q21) |                      4.626 |                    3.975 |                      4.169 |                    4.107 |                      0.164 |                    0.139 |                      0.132 |                    0.132 |                      0.160 |                    0.132 |                      0.134 |                    0.132 |
| Q23 (ClickBench Q22) |                      1.906 |                    1.855 |                      2.403 |                    2.705 |                      0.432 |                    0.375 |                      0.833 |                    0.365 |                      1.051 |                    0.381 |                      1.206 |                    0.379 |
| Q24 (ClickBench Q23) |                      4.535 |                    3.147 |                      3.898 |                    3.432 |                      0.637 |                    0.614 |                      0.682 |                    0.467 |                      1.471 |                    0.590 |                      1.381 |                    0.663 |
| Q25 (ClickBench Q24) |                      2.524 |                    1.575 |                      2.109 |                    1.912 |                      0.165 |                    0.138 |                      0.067 |                    0.066 |                      0.084 |                    0.072 |                      0.078 |                    0.078 |
| Q26 (ClickBench Q25) |                      2.387 |                    2.186 |                      2.221 |                    2.250 |                      0.145 |                    0.066 |                      0.057 |                    0.056 |                      0.072 |                    0.063 |                      0.066 |                    0.066 |
| Q27 (ClickBench Q26) |                      2.576 |                    1.894 |                      2.678 |                    1.685 |                      0.080 |                    0.077 |                      0.068 |                    0.066 |                      0.087 |                    0.079 |                      0.093 |                    0.075 |
| Q28 (ClickBench Q27) |                      2.571 |                    2.412 |                      2.309 |                    2.083 |                      0.170 |                    0.182 |                      0.145 |                    0.134 |                      0.165 |                    0.142 |                      0.167 |                    0.145 |
| Q29 (ClickBench Q28) |                      6.066 |                    5.390 |                      6.614 |                    5.601 |                      0.932 |                    0.859 |                      1.258 |                    0.936 |                      1.297 |                    0.884 |                      1.097 |                    1.066 |
| Q30 (ClickBench Q29) |                      2.889 |                    1.988 |                      1.893 |                    2.043 |                      0.041 |                    0.032 |                      0.036 |                    0.031 |                      0.045 |                    0.038 |                      0.043 |                    0.037 |
| Q31 (ClickBench Q30) |                      2.277 |                    2.262 |                      1.545 |                    2.287 |                      0.076 |                    0.074 |                      0.082 |                    0.079 |                      0.446 |                    0.082 |                      0.521 |                    0.083 |
| Q32 (ClickBench Q31) |                      1.573 |                    1.885 |                      2.231 |                    1.772 |                      0.088 |                    0.082 |                      0.104 |                    0.079 |                      0.607 |                    0.088 |                      0.393 |                    0.158 |
| Q33 (ClickBench Q32) |                      2.965 |                    1.878 |                      3.459 |                    2.182 |                      0.121 |                    0.116 |                      0.123 |                    0.118 |                      0.130 |                    0.126 |                      0.130 |                    0.125 |
| Q34 (ClickBench Q33) |                      2.052 |                    2.564 |                      2.504 |                    2.249 |                      0.190 |                    0.181 |                      0.195 |                    0.172 |                      0.207 |                    0.201 |                      0.197 |                    0.187 |
| Q35 (ClickBench Q34) |                      2.721 |                    2.699 |                      3.002 |                    2.425 |                      0.206 |                    0.198 |                      0.201 |                    0.176 |                      0.204 |                    0.190 |                      0.203 |                    0.206 |
| Q36 (ClickBench Q35) |                      1.266 |                    1.546 |                      1.774 |                    1.386 |                      0.123 |                    0.085 |                      0.040 |                    0.034 |                      0.092 |                    0.070 |                      0.049 |                    0.039 |
| Q37 (ClickBench Q36) |                      2.096 |                    2.011 |                      2.916 |                    2.267 |                      0.196 |                    0.139 |                      0.144 |                    0.132 |                      0.444 |                    0.265 |                      0.427 |                    0.138 |
| Q38 (ClickBench Q37) |                      1.791 |                    2.518 |                      3.342 |                    2.107 |                      0.059 |                    0.055 |                      0.060 |                    0.058 |                      0.063 |                    0.061 |                      0.067 |                    0.059 |
| Q39 (ClickBench Q38) |                      4.451 |                    4.801 |                      4.642 |                    3.730 |                      0.092 |                    0.094 |                      0.109 |                    0.088 |                      0.145 |                    0.115 |                      0.142 |                    0.107 |
| Q40 (ClickBench Q39) |                      1.510 |                    1.458 |                      2.065 |                    1.542 |                      0.249 |                    0.232 |                      0.608 |                    0.314 |                      0.276 |                    0.233 |                      0.466 |                    0.278 |
| Q41 (ClickBench Q40) |                      4.539 |                    3.910 |                      5.568 |                    5.315 |                      0.042 |                    0.035 |                      0.053 |                    0.039 |                      0.248 |                    0.041 |                      0.173 |                    0.052 |
| Q42 (ClickBench Q41) |                      3.817 |                    3.608 |                      4.206 |                    4.641 |                      0.031 |                    0.030 |                      0.031 |                    0.032 |                      0.130 |                    0.039 |                      0.102 |                    0.038 |
| Q43 (ClickBench Q42) |                      1.981 |                    2.079 |                      2.863 |                    2.087 |                      0.070 |                    0.064 |                      0.058 |                    0.054 |                      0.063 |                    0.075 |                      0.067 |                    0.066 |

### Latency of Timer Execution [ms]
| Queries              |   pgduckdb-1-1-1-1-1 |   pgduckdb-1-2-1-1-1 |   pgduckdb-2-1-1-1-1 |   pgduckdb-2-2-1-1-1 |   pgduckdb-3-1-1-1-1 |   pgduckdb-3-2-1-1-1 |
|:---------------------|---------------------:|---------------------:|---------------------:|---------------------:|---------------------:|---------------------:|
| Q1 (ClickBench Q0)   |              1019.64 |              5606.76 |                57.40 |                63.14 |               269.04 |               114.31 |
| Q2 (ClickBench Q1)   |              2210.57 |              1973.50 |                19.12 |                20.87 |               125.46 |               178.39 |
| Q3 (ClickBench Q2)   |              2448.14 |              2314.89 |                20.73 |                22.86 |                87.44 |                89.26 |
| Q4 (ClickBench Q3)   |              1661.68 |              1814.00 |                22.89 |                26.00 |               118.67 |               137.94 |
| Q5 (ClickBench Q4)   |              1488.88 |              1704.18 |                32.46 |                32.56 |                39.42 |                38.53 |
| Q6 (ClickBench Q5)   |              2276.72 |              2705.45 |                77.67 |                98.13 |               176.04 |               154.42 |
| Q7 (ClickBench Q6)   |              1665.29 |              1544.03 |                56.84 |               112.76 |                85.33 |               124.45 |
| Q8 (ClickBench Q7)   |              1777.12 |              1720.19 |                20.14 |                53.63 |                25.87 |                66.41 |
| Q9 (ClickBench Q8)   |              1217.80 |              1498.36 |                36.94 |                94.75 |               108.08 |               134.58 |
| Q10 (ClickBench Q9)  |              2590.61 |              2715.29 |                50.36 |                61.99 |                71.88 |               130.38 |
| Q11 (ClickBench Q10) |              2158.29 |              2008.96 |                24.77 |                26.85 |                95.47 |               101.12 |
| Q12 (ClickBench Q11) |              2136.43 |              2135.24 |                26.18 |                27.38 |               129.85 |                45.73 |
| Q13 (ClickBench Q12) |              2383.87 |              2164.83 |                78.10 |                80.47 |                90.02 |                86.15 |
| Q14 (ClickBench Q13) |              2399.35 |              2248.90 |                94.37 |                92.50 |               101.41 |                97.77 |
| Q15 (ClickBench Q14) |              2099.36 |              2290.25 |                85.96 |                98.09 |               126.66 |               190.07 |
| Q16 (ClickBench Q15) |              1688.86 |              1567.80 |                34.87 |                34.52 |                42.02 |                39.39 |
| Q17 (ClickBench Q16) |              2145.70 |              2028.92 |                95.22 |               107.36 |               102.51 |               100.48 |
| Q18 (ClickBench Q17) |              2537.69 |              2207.30 |                91.65 |                93.74 |               101.25 |               112.63 |
| Q19 (ClickBench Q18) |              2750.23 |              2112.29 |               309.53 |               138.67 |               308.77 |               426.50 |
| Q20 (ClickBench Q19) |              1640.34 |              1967.34 |                80.05 |                33.86 |               110.20 |                91.36 |
| Q21 (ClickBench Q20) |              3480.69 |              3818.33 |               258.61 |               234.63 |               525.23 |               622.77 |
| Q22 (ClickBench Q21) |              4287.32 |              4169.39 |               149.15 |               134.05 |               141.33 |               132.85 |
| Q23 (ClickBench Q22) |              2151.55 |              2700.98 |               406.08 |               625.19 |               645.33 |               729.65 |
| Q24 (ClickBench Q23) |              3802.35 |              3856.68 |               727.99 |               566.33 |               911.95 |               925.98 |
| Q25 (ClickBench Q24) |              1968.71 |              2131.02 |               147.20 |                66.64 |                79.39 |                78.21 |
| Q26 (ClickBench Q25) |              2295.03 |              2305.96 |               104.10 |                56.38 |                68.06 |                66.43 |
| Q27 (ClickBench Q26) |              2139.38 |              2060.73 |                78.66 |                67.07 |                82.55 |                84.27 |
| Q28 (ClickBench Q27) |              2532.26 |              2396.30 |               179.34 |               139.44 |               150.45 |               152.48 |
| Q29 (ClickBench Q28) |              6025.05 |              6396.82 |               891.38 |              1205.63 |              1367.03 |              1287.40 |
| Q30 (ClickBench Q29) |              2365.61 |              2007.70 |                36.38 |                34.05 |                42.20 |                39.94 |
| Q31 (ClickBench Q30) |              2366.78 |              2302.38 |                77.18 |                81.85 |               206.91 |               232.18 |
| Q32 (ClickBench Q31) |              1788.00 |              1936.39 |                85.38 |                87.08 |               264.74 |               236.64 |
| Q33 (ClickBench Q32) |              2646.73 |              2966.22 |               117.42 |               119.61 |               127.04 |               127.07 |
| Q34 (ClickBench Q33) |              2427.22 |              2591.79 |               184.22 |               187.03 |               225.49 |               210.64 |
| Q35 (ClickBench Q34) |              2842.08 |              2649.82 |               203.65 |               188.36 |               202.52 |               207.52 |
| Q36 (ClickBench Q35) |              1611.70 |              1856.39 |               101.19 |                36.89 |                83.07 |                42.89 |
| Q37 (ClickBench Q36) |              2068.19 |              2579.08 |               161.34 |               138.09 |               336.77 |               237.46 |
| Q38 (ClickBench Q37) |              2495.34 |              2626.79 |                61.66 |                59.16 |                61.89 |                63.54 |
| Q39 (ClickBench Q38) |              4695.13 |              4054.37 |                96.44 |                95.54 |               127.39 |               121.28 |
| Q40 (ClickBench Q39) |              1477.00 |              1734.26 |               238.20 |               467.37 |               252.15 |               411.65 |
| Q41 (ClickBench Q40) |              4285.54 |              5452.17 |                40.08 |                44.94 |               112.00 |                92.86 |
| Q42 (ClickBench Q41) |              3899.41 |              4713.80 |                30.68 |                32.05 |                70.50 |                61.52 |
| Q43 (ClickBench Q42) |              2132.06 |              2595.02 |                71.49 |                55.79 |                71.61 |                70.84 |

### Errors (failed queries)

No errors

### Warnings (result mismatch)

No warnings

### Monitoring

### Loading phase: SUT deployment

| DBMS             |   CPU [CPUs] |   Max CPU |   Max RAM [Gb] |   Max RAM Cached [Gb] |
|:-----------------|-------------:|----------:|---------------:|----------------------:|
| pgduckdb-1-1-1-1 |        89.50 |      1.75 |           0.52 |                  7.16 |
| pgduckdb-2-1-1-1 |         0.59 |      0.01 |           0.23 |                  0.27 |
| pgduckdb-3-1-1-1 |         3.99 |      0.08 |           0.23 |                  0.36 |

### Benchmarking phase: SUT deployment

| DBMS             | CPU [CPUs]   |   Max CPU |   Max RAM [Gb] |   Max RAM Cached [Gb] |
|:-----------------|:-------------|----------:|---------------:|----------------------:|
| pgduckdb-1-1-1-1 | 978.46       |      3.95 |           1.83 |                  8.54 |
| pgduckdb-1-2-1-1 | 999.28       |      4.07 |           1.55 |                  8.21 |
| pgduckdb-2-1-1-1 | n/a          |      1.39 |           3.52 |                  6.16 |
| pgduckdb-2-2-1-1 | n/a          |      3.49 |           3.97 |                  5.05 |
| pgduckdb-3-1-1-1 | n/a          |      0.13 |           0.54 |                  0.67 |
| pgduckdb-3-2-1-1 | n/a          |      0.03 |           0.23 |                  0.32 |

### Object Storage I/O: Loading phase: SUT deployment

| DBMS             |   Network Rx [MiB] |   Network Tx [MiB] |   Filesystem Read [MiB] |   Filesystem Write [MiB] |
|:-----------------|-------------------:|-------------------:|------------------------:|-------------------------:|
| pgduckdb-3-1-1-1 |              31.04 |               0.09 |                    0.00 |                    96.68 |

### Object Storage I/O: Benchmarking phase: SUT deployment

| DBMS             | Network Rx [MiB]   | Network Tx [MiB]   | Filesystem Read [MiB]   | Filesystem Write [MiB]   |
|:-----------------|:-------------------|:-------------------|:------------------------|:-------------------------|
| pgduckdb-3-1-1-1 | n/a                | n/a                | n/a                     | n/a                      |
| pgduckdb-3-2-1-1 | n/a                | n/a                | n/a                     | n/a                      |

### Missing Monitoring Metrics
* Active Backends Waiting on I/O [sessions] for connection pgduckdb-1-1-1-1 (bexhoma-metrics-pgduckdb-1-1-1-1-benchmarking.log, expected: series exists only while non-zero)
* Active Backends Waiting on WAL [sessions] for connection pgduckdb-1-1-1-1 (bexhoma-metrics-pgduckdb-1-1-1-1-benchmarking.log, expected: series exists only while non-zero)
* Active Backends Waiting on Locks [sessions] for connection pgduckdb-1-1-1-1 (bexhoma-metrics-pgduckdb-1-1-1-1-benchmarking.log, expected: series exists only while non-zero)
* Max Transaction Duration (I/O Wait) [s] for connection pgduckdb-1-1-1-1 (bexhoma-metrics-pgduckdb-1-1-1-1-benchmarking.log, expected: series exists only while non-zero)
* Max Transaction Duration (WAL Wait) [s] for connection pgduckdb-1-1-1-1 (bexhoma-metrics-pgduckdb-1-1-1-1-benchmarking.log, expected: series exists only while non-zero)
* Max Transaction Duration (Lock Wait) [s] for connection pgduckdb-1-1-1-1 (bexhoma-metrics-pgduckdb-1-1-1-1-benchmarking.log, expected: series exists only while non-zero)
* Active Backends Waiting on WAL [sessions] for connection pgduckdb-1-1-1-1 (bexhoma-metrics-pgduckdb-1-1-1-1-loading.log, expected: series exists only while non-zero)
* Active Backends Waiting on Locks [sessions] for connection pgduckdb-1-1-1-1 (bexhoma-metrics-pgduckdb-1-1-1-1-loading.log, expected: series exists only while non-zero)
* Max Transaction Duration (WAL Wait) [s] for connection pgduckdb-1-1-1-1 (bexhoma-metrics-pgduckdb-1-1-1-1-loading.log, expected: series exists only while non-zero)
* Max Transaction Duration (Lock Wait) [s] for connection pgduckdb-1-1-1-1 (bexhoma-metrics-pgduckdb-1-1-1-1-loading.log, expected: series exists only while non-zero)
* Active Backends Waiting on I/O [sessions] for connection pgduckdb-1-2-1-1 (bexhoma-metrics-pgduckdb-1-2-1-1-benchmarking.log, expected: series exists only while non-zero)
* Active Backends Waiting on WAL [sessions] for connection pgduckdb-1-2-1-1 (bexhoma-metrics-pgduckdb-1-2-1-1-benchmarking.log, expected: series exists only while non-zero)
* Active Backends Waiting on Locks [sessions] for connection pgduckdb-1-2-1-1 (bexhoma-metrics-pgduckdb-1-2-1-1-benchmarking.log, expected: series exists only while non-zero)
* Max Transaction Duration (WAL Wait) [s] for connection pgduckdb-1-2-1-1 (bexhoma-metrics-pgduckdb-1-2-1-1-benchmarking.log, expected: series exists only while non-zero)
* Max Transaction Duration (I/O Wait) [s] for connection pgduckdb-1-2-1-1 (bexhoma-metrics-pgduckdb-1-2-1-1-benchmarking.log, expected: series exists only while non-zero)
* Max Transaction Duration (Lock Wait) [s] for connection pgduckdb-1-2-1-1 (bexhoma-metrics-pgduckdb-1-2-1-1-benchmarking.log, expected: series exists only while non-zero)
* Active Backends Waiting on I/O [sessions] for connection pgduckdb-2-1-1-1 (bexhoma-metrics-pgduckdb-2-1-1-1-benchmarking.log, expected: series exists only while non-zero)
* Active Backends Waiting on WAL [sessions] for connection pgduckdb-2-1-1-1 (bexhoma-metrics-pgduckdb-2-1-1-1-benchmarking.log, expected: series exists only while non-zero)
* Active Backends Waiting on Locks [sessions] for connection pgduckdb-2-1-1-1 (bexhoma-metrics-pgduckdb-2-1-1-1-benchmarking.log, expected: series exists only while non-zero)
* Max Transaction Duration (I/O Wait) [s] for connection pgduckdb-2-1-1-1 (bexhoma-metrics-pgduckdb-2-1-1-1-benchmarking.log, expected: series exists only while non-zero)
* Max Transaction Duration (WAL Wait) [s] for connection pgduckdb-2-1-1-1 (bexhoma-metrics-pgduckdb-2-1-1-1-benchmarking.log, expected: series exists only while non-zero)
* Max Transaction Duration (Lock Wait) [s] for connection pgduckdb-2-1-1-1 (bexhoma-metrics-pgduckdb-2-1-1-1-benchmarking.log, expected: series exists only while non-zero)
* Number of Active Application Sessions [sessions] for connection pgduckdb-2-1-1-1 (bexhoma-metrics-pgduckdb-2-1-1-1-loading.log, expected: series exists only while non-zero)
* Active Backends Waiting on I/O [sessions] for connection pgduckdb-2-1-1-1 (bexhoma-metrics-pgduckdb-2-1-1-1-loading.log, expected: series exists only while non-zero)
* Active Backends Waiting on Locks [sessions] for connection pgduckdb-2-1-1-1 (bexhoma-metrics-pgduckdb-2-1-1-1-loading.log, expected: series exists only while non-zero)
* Active Backends Waiting on WAL [sessions] for connection pgduckdb-2-1-1-1 (bexhoma-metrics-pgduckdb-2-1-1-1-loading.log, expected: series exists only while non-zero)
* Max Transaction Duration (I/O Wait) [s] for connection pgduckdb-2-1-1-1 (bexhoma-metrics-pgduckdb-2-1-1-1-loading.log, expected: series exists only while non-zero)
* Max Transaction Duration (WAL Wait) [s] for connection pgduckdb-2-1-1-1 (bexhoma-metrics-pgduckdb-2-1-1-1-loading.log, expected: series exists only while non-zero)
* Max Transaction Duration (Lock Wait) [s] for connection pgduckdb-2-1-1-1 (bexhoma-metrics-pgduckdb-2-1-1-1-loading.log, expected: series exists only while non-zero)
* Number of Active Application Sessions [sessions] for connection pgduckdb-2-2-1-1 (bexhoma-metrics-pgduckdb-2-2-1-1-benchmarking.log, expected: series exists only while non-zero)
* Active Backends Waiting on I/O [sessions] for connection pgduckdb-2-2-1-1 (bexhoma-metrics-pgduckdb-2-2-1-1-benchmarking.log, expected: series exists only while non-zero)
* Active Backends Waiting on WAL [sessions] for connection pgduckdb-2-2-1-1 (bexhoma-metrics-pgduckdb-2-2-1-1-benchmarking.log, expected: series exists only while non-zero)
* Active Backends Waiting on Locks [sessions] for connection pgduckdb-2-2-1-1 (bexhoma-metrics-pgduckdb-2-2-1-1-benchmarking.log, expected: series exists only while non-zero)
* Max Transaction Duration (I/O Wait) [s] for connection pgduckdb-2-2-1-1 (bexhoma-metrics-pgduckdb-2-2-1-1-benchmarking.log, expected: series exists only while non-zero)
* Max Transaction Duration (Lock Wait) [s] for connection pgduckdb-2-2-1-1 (bexhoma-metrics-pgduckdb-2-2-1-1-benchmarking.log, expected: series exists only while non-zero)
* Max Transaction Duration (WAL Wait) [s] for connection pgduckdb-2-2-1-1 (bexhoma-metrics-pgduckdb-2-2-1-1-benchmarking.log, expected: series exists only while non-zero)
* Number of Active Application Sessions [sessions] for connection pgduckdb-3-1-1-1 (bexhoma-metrics-pgduckdb-3-1-1-1-benchmarking.log, expected: series exists only while non-zero)
* Active Backends Waiting on I/O [sessions] for connection pgduckdb-3-1-1-1 (bexhoma-metrics-pgduckdb-3-1-1-1-benchmarking.log, expected: series exists only while non-zero)
* Active Backends Waiting on WAL [sessions] for connection pgduckdb-3-1-1-1 (bexhoma-metrics-pgduckdb-3-1-1-1-benchmarking.log, expected: series exists only while non-zero)
* Active Backends Waiting on Locks [sessions] for connection pgduckdb-3-1-1-1 (bexhoma-metrics-pgduckdb-3-1-1-1-benchmarking.log, expected: series exists only while non-zero)
* Max Transaction Duration (I/O Wait) [s] for connection pgduckdb-3-1-1-1 (bexhoma-metrics-pgduckdb-3-1-1-1-benchmarking.log, expected: series exists only while non-zero)
* Max Transaction Duration (WAL Wait) [s] for connection pgduckdb-3-1-1-1 (bexhoma-metrics-pgduckdb-3-1-1-1-benchmarking.log, expected: series exists only while non-zero)
* Max Transaction Duration (Lock Wait) [s] for connection pgduckdb-3-1-1-1 (bexhoma-metrics-pgduckdb-3-1-1-1-benchmarking.log, expected: series exists only while non-zero)
* Number of Active Application Sessions [sessions] for connection pgduckdb-3-1-1-1 (bexhoma-metrics-pgduckdb-3-1-1-1-loading.log, expected: series exists only while non-zero)
* Active Backends Waiting on I/O [sessions] for connection pgduckdb-3-1-1-1 (bexhoma-metrics-pgduckdb-3-1-1-1-loading.log, expected: series exists only while non-zero)
* Active Backends Waiting on Locks [sessions] for connection pgduckdb-3-1-1-1 (bexhoma-metrics-pgduckdb-3-1-1-1-loading.log, expected: series exists only while non-zero)
* Active Backends Waiting on WAL [sessions] for connection pgduckdb-3-1-1-1 (bexhoma-metrics-pgduckdb-3-1-1-1-loading.log, expected: series exists only while non-zero)
* Max Transaction Duration (I/O Wait) [s] for connection pgduckdb-3-1-1-1 (bexhoma-metrics-pgduckdb-3-1-1-1-loading.log, expected: series exists only while non-zero)
* Max Transaction Duration (WAL Wait) [s] for connection pgduckdb-3-1-1-1 (bexhoma-metrics-pgduckdb-3-1-1-1-loading.log, expected: series exists only while non-zero)
* Max Transaction Duration (Lock Wait) [s] for connection pgduckdb-3-1-1-1 (bexhoma-metrics-pgduckdb-3-1-1-1-loading.log, expected: series exists only while non-zero)
* Active Backends Waiting on WAL [sessions] for connection pgduckdb-3-2-1-1 (bexhoma-metrics-pgduckdb-3-2-1-1-benchmarking.log, expected: series exists only while non-zero)
* Active Backends Waiting on I/O [sessions] for connection pgduckdb-3-2-1-1 (bexhoma-metrics-pgduckdb-3-2-1-1-benchmarking.log, expected: series exists only while non-zero)
* Active Backends Waiting on Locks [sessions] for connection pgduckdb-3-2-1-1 (bexhoma-metrics-pgduckdb-3-2-1-1-benchmarking.log, expected: series exists only while non-zero)
* Max Transaction Duration (I/O Wait) [s] for connection pgduckdb-3-2-1-1 (bexhoma-metrics-pgduckdb-3-2-1-1-benchmarking.log, expected: series exists only while non-zero)
* Max Transaction Duration (WAL Wait) [s] for connection pgduckdb-3-2-1-1 (bexhoma-metrics-pgduckdb-3-2-1-1-benchmarking.log, expected: series exists only while non-zero)
* Max Transaction Duration (Lock Wait) [s] for connection pgduckdb-3-2-1-1 (bexhoma-metrics-pgduckdb-3-2-1-1-benchmarking.log, expected: series exists only while non-zero)

### Application Metrics

#### Loading phase: SUT deployment

| DBMS             |   Number of Idle Sessions [sessions] |   Number of Idle-in-transaction Sessions [sessions] |   Number of Idle-in-transaction Aborted Sessions [sessions] |   Number of Active Sessions [sessions] |   Number of Active Application Sessions [sessions] |
|:-----------------|-------------------------------------:|----------------------------------------------------:|------------------------------------------------------------:|---------------------------------------:|---------------------------------------------------:|
| pgduckdb-1-1-1-1 |                                 1.00 |                                                0.00 |                                                        0.00 |                                   5.00 |                                               4.00 |
| pgduckdb-2-1-1-1 |                                 1.00 |                                                0.00 |                                                        0.00 |                                   1.00 |                                               0.00 |
| pgduckdb-3-1-1-1 |                                 0.00 |                                                0.00 |                                                        0.00 |                                   1.00 |                                               0.00 |

#### Benchmarking phase: SUT deployment

| DBMS             |   Number of Idle Sessions [sessions] |   Number of Idle-in-transaction Sessions [sessions] |   Number of Idle-in-transaction Aborted Sessions [sessions] |   Number of Active Sessions [sessions] |   Number of Active Application Sessions [sessions] |
|:-----------------|-------------------------------------:|----------------------------------------------------:|------------------------------------------------------------:|---------------------------------------:|---------------------------------------------------:|
| pgduckdb-1-1-1-1 |                                 1.00 |                                                0.00 |                                                        0.00 |                                   4.00 |                                               3.00 |
| pgduckdb-1-2-1-1 |                                 1.00 |                                                0.00 |                                                        0.00 |                                   4.00 |                                               3.00 |
| pgduckdb-2-1-1-1 |                                 1.00 |                                                0.00 |                                                        0.00 |                                   1.00 |                                               1.00 |
| pgduckdb-2-2-1-1 |                                 0.00 |                                                0.00 |                                                        0.00 |                                   1.00 |                                               0.00 |
| pgduckdb-3-1-1-1 |                                 1.00 |                                                0.00 |                                                        0.00 |                                   1.00 |                                               0.00 |
| pgduckdb-3-2-1-1 |                                 0.00 |                                                0.00 |                                                        0.00 |                                   2.00 |                                               1.00 |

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
* TEST passed: Loading phase: SUT deployment contains no 0 or NaN in CPU [CPUs]
* TEST passed: Benchmarking phase: SUT deployment contains no 0 or NaN in CPU [CPUs]
* TEST passed: Monitoring returned data
* TEST passed: All expected metrics present (675 metric files)
* TEST skipped: Monitoring metrics missing (series exists only while non-zero)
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

ClickHouse, a MergeTree table and the file in S3:

```bash
bexhoma clickbench -dbms ClickHouse -xsrc table,parquet-s3 -xrows 10000000 -m -ma -xqr 3 -xbatch 10000000 -nlp 4 -nc 2 -ms 1 -t 1800 -rc 16 -lc 16 -lr 32Gi -rr 32Gi -rst nvme -rss 50Gi -rsr -ks no run
```

<details>
<summary>Show <a href="https://github.com/Beuth-Erdelt/Benchmark-Experiment-Host-Manager/blob/master/logs_tests/docs_clickbench_clickhouse_sources_summary.md" target="_blank" rel="noopener">docs_clickbench_clickhouse_sources.log</a></summary>

```markdown
## Show Summary

### Workload
ClickBench Queries (10,000,000 rows of hits)
* Type: clickbench
* Duration: 1288s 
* Code: 1798477489
* This includes the 43 queries of ClickBench (https://github.com/ClickHouse/ClickBench) on the table hits, with the constants of upstream ClickBench. Each query runs three times: run 1, and the hot run = the smaller of runs 2 and 3.
* This experiment compares run time and resource consumption of the ClickBench queries in different DBMS.
  * Data is the hits table of ClickBench, downloaded by the generator (URL and SHA-256 in its log).
  * Import is limited to the first 10,000,000 rows (-xrows).
  * Queries read their data from: table, parquet-s3 (-xsrc).
  * Each loading pod sends its rows in load commands of 10,000,000 rows, each committed on its own (-xbatch).
  * ClickBench data is loaded and benchmark is executed.
  * Queries use the constants of upstream ClickBench (-xqv fixed).
  * Each query runs 3 times in one stream (upstream: 3). Run 1 is the first run of a query; the hot run is the smaller of runs 2 and 3. No caches are dropped before run 1.
  * Timeout per query is 1800.
  * Load durability is relaxed (-xld; restored after the load).
  * Experiment uses bexhoma version 0.14.4.
  * System metrics are monitored by a cluster-wide installation for the SUT.
  * Application metrics are monitored by sidecar containers.
  * Experiment is limited to DBMS ['ClickHouse'].
  * Import is handled by 4 processes (pods).
  * Loading is fixed to cl-worker38.
  * Benchmarking is fixed to cl-worker38.
  * SUT is fixed to cl-worker36.
  * Each query is repeated 3 times.
  * Database is persisted to disk of type nvme and size 50Gi.
  * Loading is tested with [1] threads, split into [4] pods.
  * Benchmarking is tested with [1] threads, split into [1] pods.
  * Benchmarking is run as [1] times the number of benchmarking pods.
  * Experiment is run 2 times.
  * Maximum DBMS across the whole cluster is 1.
  * Experiment is stopped and removed from the cluster at the first failed test (-ff).
  * Loading of a configuration is aborted when its SUT and loading pods stay idle (below 0.05 CPUs) for 15 minutes.
  * SUT requests 16 CPU and 32Gi RAM. CPU limit is 16. RAM limit is 32Gi.
  * Object store is ceph.

### Connections
* clickhouse-1-1-1-1-1 uses docker image clickhouse/clickhouse-server:26.8.34.13
  * RAM:2164173156352
  * CPU:INTEL(R) XEON(R) PLATINUM 8570
  * Cores:224
  * host:6.8.0-147-generic
  * node:cl-worker36
  * disk:686328
  * datadisk:2852
  * volume_size:49G
  * volume_used:2.8G
  * cpu_list:0-223
  * requests_cpu:16
  * requests_memory:32Gi
  * limits_cpu:16
  * limits_memory:32Gi
  * resources_total: 16.0 CPU, 32.0 GiB RAM requested in 1 pods
    * sut: 1 x, 16.0 CPU, 32.0 GiB RAM
  * load_durability: relaxed
  * eval_parameters
    * code:1798477489
    * DATA_SOURCE:table
* clickhouse-1-2-1-1-1 uses docker image clickhouse/clickhouse-server:26.8.34.13
  * RAM:2164173156352
  * CPU:INTEL(R) XEON(R) PLATINUM 8570
  * Cores:224
  * host:6.8.0-147-generic
  * node:cl-worker36
  * disk:686330
  * datadisk:1458
  * volume_size:49G
  * volume_used:1.5G
  * cpu_list:0-223
  * requests_cpu:16
  * requests_memory:32Gi
  * limits_cpu:16
  * limits_memory:32Gi
  * resources_total: 16.0 CPU, 32.0 GiB RAM requested in 1 pods
    * sut: 1 x, 16.0 CPU, 32.0 GiB RAM
  * load_durability: relaxed
  * eval_parameters
    * code:1798477489
    * DATA_SOURCE:table
* clickhouse-2-1-1-1-1 uses docker image clickhouse/clickhouse-server:26.8.34.13
  * RAM:2164173156352
  * CPU:INTEL(R) XEON(R) PLATINUM 8570
  * Cores:224
  * host:6.8.0-147-generic
  * node:cl-worker36
  * disk:686329
  * datadisk:42
  * volume_size:49G
  * volume_used:42M
  * cpu_list:0-223
  * requests_cpu:16
  * requests_memory:32Gi
  * limits_cpu:16
  * limits_memory:32Gi
  * resources_total: 16.0 CPU, 32.0 GiB RAM requested in 1 pods
    * sut: 1 x, 16.0 CPU, 32.0 GiB RAM
  * load_durability: relaxed
  * eval_parameters
    * code:1798477489
    * DATA_SOURCE:parquet-s3
* clickhouse-2-2-1-1-1 uses docker image clickhouse/clickhouse-server:26.8.34.13
  * RAM:2164173156352
  * CPU:INTEL(R) XEON(R) PLATINUM 8570
  * Cores:224
  * host:6.8.0-147-generic
  * node:cl-worker36
  * disk:686331
  * datadisk:69
  * volume_size:49G
  * volume_used:69M
  * cpu_list:0-223
  * requests_cpu:16
  * requests_memory:32Gi
  * limits_cpu:16
  * limits_memory:32Gi
  * resources_total: 16.0 CPU, 32.0 GiB RAM requested in 1 pods
    * sut: 1 x, 16.0 CPU, 32.0 GiB RAM
  * load_durability: relaxed
  * eval_parameters
    * code:1798477489
    * DATA_SOURCE:parquet-s3

### Object Storage
* ClickHouse-2-1
  * store: ceph
  * source: claim
  * endpoint: <redacted>:80
  * region: us-east-1
  * path_style: True
  * bucket: <redacted>
  * pair: 2b09e63e9fc9488c
  * reused: False
  * after loading: 1 objects, 1397136564 bytes
* ClickHouse-2-2
  * store: ceph
  * source: claim
  * endpoint: <redacted>:80
  * region: us-east-1
  * path_style: True
  * bucket: <redacted>
  * pair: 2b09e63e9fc9488c
  * reused: True
  * after loading: 1 objects, 1397136564 bytes

### Inherited Loading
* loading skipped, loading times copied from an earlier repetition: ClickHouse-1-2, ClickHouse-2-2

### Data Parameters of Reused Volumes
* ClickHouse-1: loading values of the volume: script=Schema, indexing=Checks
* ClickHouse-2: loading values of the volume: script=Schema, indexing=Checks

### Ingestion
* ClickHouse-1: 4 of 4 units ok
* ClickHouse-2: 1 of 1 units ok

### SUT Container Restarts
* bexhoma-sut-clickhouse-1-1798477489-7698f65d4b-rc7w2: 0
* bexhoma-sut-clickhouse-1-1798477489-ffbbc556f-65t8s: 0
* bexhoma-sut-clickhouse-2-1798477489-69cb5886d7-cdk7p: 0
* bexhoma-sut-clickhouse-2-1798477489-69d5ff78c9-vws6f: 0

### Workflow

#### Actual

* DBMS ClickHouse-1 - Experiment 1 Client 1: clickbench (1 pods)
* DBMS ClickHouse-1 - Experiment 2 Client 1: clickbench (1 pods)
* DBMS ClickHouse-2 - Experiment 1 Client 1: clickbench (1 pods)
* DBMS ClickHouse-2 - Experiment 2 Client 1: clickbench (1 pods)

#### Planned

* DBMS ClickHouse-1 - Experiment 1 Client 1: clickbench (1 pods)
* DBMS ClickHouse-1 - Experiment 2 Client 1: clickbench (1 pods)
* DBMS ClickHouse-2 - Experiment 1 Client 1: clickbench (1 pods)
* DBMS ClickHouse-2 - Experiment 2 Client 1: clickbench (1 pods)

### Loading

#### Per Run

| DBMS           |   experiment_run |   SF |   time_load |   time_preload |   time_generate |   time_ingest |   time_postload |   loading_pods |   threads | tenant_id   | type_tenants   |   num_tenants | vol_tenants   |   Throughput [SF/h] | loading_inherited   |
|:---------------|-----------------:|-----:|------------:|---------------:|----------------:|--------------:|----------------:|---------------:|----------:|:------------|:---------------|--------------:|:--------------|--------------------:|:--------------------|
| ClickHouse-1-1 |                1 |    1 |       61.00 |           8.00 |            3.00 |          7.00 |            7.00 |              4 |         0 |             | None           |             0 | False         |               59.02 | False               |
| ClickHouse-1-2 |                2 |    1 |       61.00 |           8.00 |            3.00 |          7.00 |            7.00 |              4 |         0 |             | None           |             0 | False         |               59.02 | True                |
| ClickHouse-2-1 |                1 |    1 |       22.00 |           7.00 |            0.00 |          9.00 |            5.00 |              1 |         0 |             | None           |             0 | False         |              163.64 | False               |
| ClickHouse-2-2 |                2 |    1 |       22.00 |           7.00 |            0.00 |          9.00 |            5.00 |              1 |         0 |             | None           |             0 | False         |              163.64 | True                |

### Benchmarking

#### Phase Factors

| phase            | configuration   |   experiment_run |   loading_pods |   loading_parameters_PODS_TOTAL |   loading_parameters_PODS_PARALLEL | sut_parameters_BEXHOMA_WORKER_NAME               | sut_parameters_BEXHOMA_WORKER_SERVICE            | sut_parameters_BEXHOMA_S3_ENDPOINT                 | sut_parameters_BEXHOMA_S3_REGION   | sut_parameters_BEXHOMA_S3_PATH_STYLE   | sut_parameters_BEXHOMA_S3_TLS_VERIFY   |
|:-----------------|:----------------|-----------------:|---------------:|--------------------------------:|-----------------------------------:|:-------------------------------------------------|:-------------------------------------------------|:---------------------------------------------------|:-----------------------------------|:---------------------------------------|:---------------------------------------|
| clickhouse-1-1-1 | ClickHouse-1    |                1 |              4 |                               4 |                                  4 | bx-w-ch-nvme-clickbench-10000000                 | bx-w-ch-nvme-clickbench-10000000                 | nan                                                | nan                                | nan                                    | nan                                    |
| clickhouse-1-2-1 | ClickHouse-1    |                2 |              4 |                               4 |                                  4 | bx-w-ch-nvme-clickbench-10000000                 | bx-w-ch-nvme-clickbench-10000000                 | nan                                                | nan                                | nan                                    | nan                                    |
| clickhouse-2-1-1 | ClickHouse-2    |                1 |              1 |                               1 |                                  1 | bx-w-ch-nvme-ceph-clickbench-parquet-s3-10000000 | bx-w-ch-nvme-ceph-clickbench-parquet-s3-10000000 | http://<redacted>:80 | us-east-1                          | true                                   | true                                   |
| clickhouse-2-2-1 | ClickHouse-2    |                2 |              1 |                               1 |                                  1 | bx-w-ch-nvme-ceph-clickbench-parquet-s3-10000000 | bx-w-ch-nvme-ceph-clickbench-parquet-s3-10000000 | http://<redacted>:80 | us-east-1                          | true                                   | true                                   |

One row per phase, with only the setup that differs between phases; everything else is the same for all phases. Columns are named as in the connection parameters: `pods` is the number of benchmarker pods of the phase, `host_requests_*`/`host_limits_*` are the SUT's resources, `arg_*` its DBMS arguments.

#### Per Connection

| connection           | phase            | job                |   experiment_run |   client |   benchmark_run |   child |   SF |   num_of_queries |   num_of_executions |   time [s] |   Geo Times [s] |   Power@Size [~Q/h] |   Throughput@Size |   tenant_id |
|:---------------------|:-----------------|:-------------------|-----------------:|---------:|----------------:|--------:|-----:|-----------------:|--------------------:|-----------:|----------------:|--------------------:|------------------:|------------:|
| clickhouse-1-1-1-1-1 | clickhouse-1-1-1 | clickhouse-1-1-1-1 |                1 |        1 |               1 |       1 | 1.00 |               43 |                 129 |          7 |            0.02 |           170212.93 |          66342.86 |          -1 |
| clickhouse-1-2-1-1-1 | clickhouse-1-2-1 | clickhouse-1-2-1-1 |                2 |        1 |               1 |       1 | 1.00 |               43 |                 129 |         11 |            0.02 |           144354.34 |          42218.18 |          -1 |
| clickhouse-2-1-1-1-1 | clickhouse-2-1-1 | clickhouse-2-1-1-1 |                1 |        1 |               1 |       1 | 1.00 |               43 |                 129 |         37 |            0.16 |            21972.52 |          12551.35 |          -1 |
| clickhouse-2-2-1-1-1 | clickhouse-2-2-1 | clickhouse-2-2-1-1 |                2 |        1 |               1 |       1 | 1.00 |               43 |                 129 |         36 |            0.17 |            21070.35 |          12900.00 |          -1 |

#### Per Phase

| DBMS             | phase            |   experiment_run |   client |   benchmark_run |   pod_count |   SF |   num_of_queries |   num_of_executions |   time [s] |   Geo Times [s] |   Power@Size [~Q/h] |   Throughput@Size |   tenant_id |
|:-----------------|:-----------------|-----------------:|---------:|----------------:|------------:|-----:|-----------------:|--------------------:|-----------:|----------------:|--------------------:|------------------:|------------:|
| clickhouse-1-1-1 | clickhouse-1-1-1 |                1 |        1 |               1 |           1 | 1.00 |               43 |                 129 |          7 |            0.02 |           170212.93 |          66342.86 |          -1 |
| clickhouse-1-2-1 | clickhouse-1-2-1 |                2 |        1 |               1 |           1 | 1.00 |               43 |                 129 |         11 |            0.02 |           144354.34 |          42218.18 |          -1 |
| clickhouse-2-1-1 | clickhouse-2-1-1 |                1 |        1 |               1 |           1 | 1.00 |               43 |                 129 |         37 |            0.16 |            21972.52 |          12551.35 |          -1 |
| clickhouse-2-2-1 | clickhouse-2-2-1 |                2 |        1 |               1 |           1 | 1.00 |               43 |                 129 |         36 |            0.17 |            21070.35 |          12900.00 |          -1 |

#### Query Completion per Phase

| phase            |   pods | Q1 (ClickBench Q0)   | Q2 (ClickBench Q1)   | Q3 (ClickBench Q2)   | Q4 (ClickBench Q3)   | Q5 (ClickBench Q4)   | Q6 (ClickBench Q5)   | Q7 (ClickBench Q6)   | Q8 (ClickBench Q7)   | Q9 (ClickBench Q8)   | Q10 (ClickBench Q9)   | Q11 (ClickBench Q10)   | Q12 (ClickBench Q11)   | Q13 (ClickBench Q12)   | Q14 (ClickBench Q13)   | Q15 (ClickBench Q14)   | Q16 (ClickBench Q15)   | Q17 (ClickBench Q16)   | Q18 (ClickBench Q17)   | Q19 (ClickBench Q18)   | Q20 (ClickBench Q19)   | Q21 (ClickBench Q20)   | Q22 (ClickBench Q21)   | Q23 (ClickBench Q22)   | Q24 (ClickBench Q23)   | Q25 (ClickBench Q24)   | Q26 (ClickBench Q25)   | Q27 (ClickBench Q26)   | Q28 (ClickBench Q27)   | Q29 (ClickBench Q28)   | Q30 (ClickBench Q29)   | Q31 (ClickBench Q30)   | Q32 (ClickBench Q31)   | Q33 (ClickBench Q32)   | Q34 (ClickBench Q33)   | Q35 (ClickBench Q34)   | Q36 (ClickBench Q35)   | Q37 (ClickBench Q36)   | Q38 (ClickBench Q37)   | Q39 (ClickBench Q38)   | Q40 (ClickBench Q39)   | Q41 (ClickBench Q40)   | Q42 (ClickBench Q41)   | Q43 (ClickBench Q42)   | complete   |
|:-----------------|-------:|:---------------------|:---------------------|:---------------------|:---------------------|:---------------------|:---------------------|:---------------------|:---------------------|:---------------------|:----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------|
| clickhouse-1-1-1 |      1 | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                   | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | yes        |
| clickhouse-1-2-1 |      1 | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                   | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | yes        |
| clickhouse-2-1-1 |      1 | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                   | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | yes        |
| clickhouse-2-2-1 |      1 | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                   | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | yes        |

Pods that completed each query, out of the pods the phase ran (`completed/pods`). Counted per phase, so a failure in one phase does not change another phase's row. `complete` = every pod completed every active query.

### ClickBench Runs [s]

| connection           |   queries run 1 |   run 1 sum [s] |   run 1 geo [s] |   queries hot |   hot sum [s] |   hot geo [s] |
|:---------------------|----------------:|----------------:|----------------:|--------------:|--------------:|--------------:|
| clickhouse-1-1-1-1-1 |              43 |           1.515 |           0.025 |            43 |         1.257 |         0.020 |
| clickhouse-1-2-1-1-1 |              43 |           2.530 |           0.038 |            43 |         1.455 |         0.023 |
| clickhouse-2-1-1-1-1 |              43 |          14.521 |           0.241 |            43 |         7.783 |         0.125 |
| clickhouse-2-2-1-1-1 |              43 |          14.392 |           0.241 |            43 |         7.796 |         0.131 |

Run 1 = first run of each query, hot = smaller of runs 2 and 3 (missing unless both succeeded), as upstream ClickBench. No caches are dropped before run 1. Sum and geometric mean over the queries with a value; `queries` counts them.

### ClickBench Runs per Query [s]

| Queries              |   clickhouse-1-1-1-1-1 run 1 |   clickhouse-1-1-1-1-1 hot |   clickhouse-1-2-1-1-1 run 1 |   clickhouse-1-2-1-1-1 hot |   clickhouse-2-1-1-1-1 run 1 |   clickhouse-2-1-1-1-1 hot |   clickhouse-2-2-1-1-1 run 1 |   clickhouse-2-2-1-1-1 hot |
|:---------------------|-----------------------------:|---------------------------:|-----------------------------:|---------------------------:|-----------------------------:|---------------------------:|-----------------------------:|---------------------------:|
| Q1 (ClickBench Q0)   |                        0.041 |                      0.003 |                        0.044 |                      0.003 |                        0.055 |                      0.011 |                        0.111 |                      0.013 |
| Q2 (ClickBench Q1)   |                        0.004 |                      0.003 |                        0.008 |                      0.004 |                        0.357 |                      0.045 |                        0.375 |                      0.129 |
| Q3 (ClickBench Q2)   |                        0.013 |                      0.009 |                        0.029 |                      0.011 |                        0.364 |                      0.062 |                        0.541 |                      0.057 |
| Q4 (ClickBench Q3)   |                        0.010 |                      0.008 |                        0.024 |                      0.010 |                        0.273 |                      0.057 |                        0.235 |                      0.116 |
| Q5 (ClickBench Q4)   |                        0.032 |                      0.027 |                        0.036 |                      0.035 |                        0.098 |                      0.085 |                        0.173 |                      0.078 |
| Q6 (ClickBench Q5)   |                        0.039 |                      0.037 |                        0.061 |                      0.037 |                        0.304 |                      0.063 |                        0.174 |                      0.104 |
| Q7 (ClickBench Q6)   |                        0.011 |                      0.007 |                        0.018 |                      0.008 |                        0.229 |                      0.071 |                        0.164 |                      0.142 |
| Q8 (ClickBench Q7)   |                        0.009 |                      0.009 |                        0.017 |                      0.011 |                        0.142 |                      0.259 |                        0.555 |                      0.227 |
| Q9 (ClickBench Q8)   |                        0.031 |                      0.031 |                        0.041 |                      0.032 |                        0.345 |                      0.062 |                        0.235 |                      0.070 |
| Q10 (ClickBench Q9)  |                        0.054 |                      0.034 |                        0.062 |                      0.037 |                        0.150 |                      0.114 |                        0.157 |                      0.111 |
| Q11 (ClickBench Q10) |                        0.017 |                      0.013 |                        0.026 |                      0.016 |                        0.484 |                      0.062 |                        0.473 |                      0.111 |
| Q12 (ClickBench Q11) |                        0.014 |                      0.015 |                        0.020 |                      0.017 |                        0.157 |                      0.273 |                        0.096 |                      0.058 |
| Q13 (ClickBench Q12) |                        0.030 |                      0.031 |                        0.033 |                      0.032 |                        0.124 |                      0.106 |                        0.079 |                      0.075 |
| Q14 (ClickBench Q13) |                        0.034 |                      0.036 |                        0.044 |                      0.040 |                        0.236 |                      0.294 |                        0.097 |                      0.369 |
| Q15 (ClickBench Q14) |                        0.036 |                      0.034 |                        0.044 |                      0.037 |                        0.219 |                      0.089 |                        0.232 |                      0.309 |
| Q16 (ClickBench Q15) |                        0.019 |                      0.020 |                        0.020 |                      0.022 |                        0.068 |                      0.079 |                        0.058 |                      0.066 |
| Q17 (ClickBench Q16) |                        0.053 |                      0.050 |                        0.130 |                      0.120 |                        0.189 |                      0.357 |                        0.161 |                      0.096 |
| Q18 (ClickBench Q17) |                        0.025 |                      0.025 |                        0.028 |                      0.026 |                        0.243 |                      0.174 |                        0.089 |                      0.111 |
| Q19 (ClickBench Q18) |                        0.076 |                      0.074 |                        0.096 |                      0.073 |                        0.436 |                      0.122 |                        0.669 |                      0.353 |
| Q20 (ClickBench Q19) |                        0.008 |                      0.003 |                        0.014 |                      0.004 |                        0.160 |                      0.122 |                        0.223 |                      0.086 |
| Q21 (ClickBench Q20) |                        0.042 |                      0.022 |                        0.163 |                      0.024 |                        0.710 |                      0.196 |                        0.507 |                      0.180 |
| Q22 (ClickBench Q21) |                        0.053 |                      0.015 |                        0.057 |                      0.016 |                        0.557 |                      0.456 |                        0.191 |                      0.392 |
| Q23 (ClickBench Q22) |                        0.088 |                      0.051 |                        0.174 |                      0.045 |                        1.325 |                      0.567 |                        1.514 |                      0.843 |
| Q24 (ClickBench Q23) |                        0.046 |                      0.036 |                        0.295 |                      0.043 |                        1.502 |                      0.890 |                        1.253 |                      0.843 |
| Q25 (ClickBench Q24) |                        0.012 |                      0.011 |                        0.014 |                      0.012 |                        0.334 |                      0.148 |                        0.289 |                      0.154 |
| Q26 (ClickBench Q25) |                        0.016 |                      0.016 |                        0.018 |                      0.015 |                        0.106 |                      0.058 |                        0.099 |                      0.114 |
| Q27 (ClickBench Q26) |                        0.012 |                      0.011 |                        0.013 |                      0.012 |                        0.086 |                      0.087 |                        0.101 |                      0.098 |
| Q28 (ClickBench Q27) |                        0.013 |                      0.012 |                        0.017 |                      0.014 |                        0.398 |                      0.300 |                        0.257 |                      0.289 |
| Q29 (ClickBench Q28) |                        0.152 |                      0.120 |                        0.282 |                      0.144 |                        0.780 |                      0.279 |                        1.184 |                      0.260 |
| Q30 (ClickBench Q29) |                        0.020 |                      0.019 |                        0.025 |                      0.021 |                        0.233 |                      0.035 |                        0.242 |                      0.034 |
| Q31 (ClickBench Q30) |                        0.025 |                      0.025 |                        0.052 |                      0.044 |                        0.564 |                      0.460 |                        0.390 |                      0.187 |
| Q32 (ClickBench Q31) |                        0.044 |                      0.028 |                        0.130 |                      0.051 |                        0.671 |                      0.396 |                        0.496 |                      0.326 |
| Q33 (ClickBench Q32) |                        0.063 |                      0.058 |                        0.096 |                      0.068 |                        0.363 |                      0.201 |                        0.350 |                      0.188 |
| Q34 (ClickBench Q33) |                        0.110 |                      0.103 |                        0.110 |                      0.110 |                        0.579 |                      0.234 |                        0.600 |                      0.208 |
| Q35 (ClickBench Q34) |                        0.107 |                      0.102 |                        0.106 |                      0.105 |                        0.498 |                      0.272 |                        0.177 |                      0.179 |
| Q36 (ClickBench Q35) |                        0.035 |                      0.035 |                        0.036 |                      0.037 |                        0.091 |                      0.098 |                        0.079 |                      0.046 |
| Q37 (ClickBench Q36) |                        0.024 |                      0.023 |                        0.026 |                      0.023 |                        0.248 |                      0.088 |                        0.122 |                      0.097 |
| Q38 (ClickBench Q37) |                        0.016 |                      0.017 |                        0.016 |                      0.015 |                        0.076 |                      0.048 |                        0.185 |                      0.120 |
| Q39 (ClickBench Q38) |                        0.014 |                      0.015 |                        0.017 |                      0.013 |                        0.192 |                      0.095 |                        0.157 |                      0.076 |
| Q40 (ClickBench Q39) |                        0.036 |                      0.037 |                        0.040 |                      0.037 |                        0.235 |                      0.143 |                        0.407 |                      0.233 |
| Q41 (ClickBench Q40) |                        0.012 |                      0.012 |                        0.021 |                      0.012 |                        0.250 |                      0.109 |                        0.538 |                      0.101 |
| Q42 (ClickBench Q41) |                        0.010 |                      0.011 |                        0.015 |                      0.011 |                        0.057 |                      0.087 |                        0.149 |                      0.088 |
| Q43 (ClickBench Q42) |                        0.009 |                      0.009 |                        0.011 |                      0.010 |                        0.033 |                      0.033 |                        0.204 |                      0.061 |

### Latency of Timer Execution [ms]
| Queries              |   clickhouse-1-1-1-1-1 |   clickhouse-1-2-1-1-1 |   clickhouse-2-1-1-1-1 |   clickhouse-2-2-1-1-1 |
|:---------------------|-----------------------:|-----------------------:|-----------------------:|-----------------------:|
| Q1 (ClickBench Q0)   |                  16.12 |                  16.90 |                  26.30 |                  46.09 |
| Q2 (ClickBench Q1)   |                   3.40 |                   5.59 |                 150.11 |                 224.80 |
| Q3 (ClickBench Q2)   |                  10.13 |                  17.24 |                 194.83 |                 225.78 |
| Q4 (ClickBench Q3)   |                   8.76 |                  14.59 |                 163.94 |                 159.62 |
| Q5 (ClickBench Q4)   |                  30.23 |                  35.17 |                 135.64 |                 123.04 |
| Q6 (ClickBench Q5)   |                  37.93 |                  45.64 |                 145.33 |                 175.46 |
| Q7 (ClickBench Q6)   |                   8.39 |                  12.08 |                 134.22 |                 152.27 |
| Q8 (ClickBench Q7)   |                   9.34 |                  13.57 |                 221.60 |                 342.80 |
| Q9 (ClickBench Q8)   |                  30.87 |                  35.83 |                 162.17 |                 127.31 |
| Q10 (ClickBench Q9)  |                  40.96 |                  45.33 |                 168.20 |                 126.99 |
| Q11 (ClickBench Q10) |                  14.86 |                  19.17 |                 224.70 |                 254.08 |
| Q12 (ClickBench Q11) |                  17.04 |                  18.81 |                 264.91 |                  73.63 |
| Q13 (ClickBench Q12) |                  30.78 |                  32.39 |                 113.58 |                  97.29 |
| Q14 (ClickBench Q13) |                  36.06 |                  41.13 |                 286.08 |                 299.20 |
| Q15 (ClickBench Q14) |                  35.51 |                  39.75 |                 158.90 |                 303.76 |
| Q16 (ClickBench Q15) |                  19.75 |                  24.72 |                  99.18 |                  90.73 |
| Q17 (ClickBench Q16) |                  51.20 |                 123.70 |                 324.16 |                 139.82 |
| Q18 (ClickBench Q17) |                  24.83 |                  27.06 |                 237.03 |                 107.18 |
| Q19 (ClickBench Q18) |                  74.67 |                  83.38 |                 255.34 |                 460.39 |
| Q20 (ClickBench Q19) |                   4.78 |                   8.08 |                 176.15 |                 226.17 |
| Q21 (ClickBench Q20) |                  28.50 |                  71.44 |                 370.32 |                 333.63 |
| Q22 (ClickBench Q21) |                  28.79 |                  29.80 |                 524.46 |                 403.54 |
| Q23 (ClickBench Q22) |                  64.32 |                  89.58 |                 910.16 |                1234.19 |
| Q24 (ClickBench Q23) |                  41.37 |                 127.35 |                1151.36 |                1021.64 |
| Q25 (ClickBench Q24) |                  11.65 |                  12.95 |                 263.49 |                 225.06 |
| Q26 (ClickBench Q25) |                  15.98 |                  16.43 |                  75.63 |                 168.03 |
| Q27 (ClickBench Q26) |                  12.35 |                  14.14 |                 252.52 |                 141.33 |
| Q28 (ClickBench Q27) |                  12.66 |                  14.81 |                 411.62 |                 296.68 |
| Q29 (ClickBench Q28) |                 131.59 |                 196.64 |                 461.29 |                 638.13 |
| Q30 (ClickBench Q29) |                  19.56 |                  22.58 |                 102.15 |                 104.64 |
| Q31 (ClickBench Q30) |                  24.95 |                  47.43 |                 558.56 |                 270.86 |
| Q32 (ClickBench Q31) |                  33.56 |                  79.08 |                 528.02 |                 478.96 |
| Q33 (ClickBench Q32) |                  60.93 |                  85.44 |                 372.47 |                 281.68 |
| Q34 (ClickBench Q33) |                 106.76 |                 111.08 |                 390.60 |                 371.76 |
| Q35 (ClickBench Q34) |                 103.75 |                 105.54 |                 409.18 |                 192.25 |
| Q36 (ClickBench Q35) |                  35.21 |                  36.45 |                 100.52 |                  58.07 |
| Q37 (ClickBench Q36) |                  22.89 |                  25.01 |                 144.56 |                 116.39 |
| Q38 (ClickBench Q37) |                  16.58 |                  16.28 |                  57.67 |                 178.05 |
| Q39 (ClickBench Q38) |                  14.59 |                  15.10 |                 154.74 |                 126.01 |
| Q40 (ClickBench Q39) |                  37.59 |                  38.09 |                 178.31 |                 327.43 |
| Q41 (ClickBench Q40) |                  12.17 |                  15.30 |                 182.94 |                 254.33 |
| Q42 (ClickBench Q41) |                  10.47 |                  12.57 |                  78.83 |                 132.35 |
| Q43 (ClickBench Q42) |                   9.45 |                  10.86 |                  33.25 |                 133.32 |

### Errors (failed queries)

No errors

### Warnings (result mismatch)

No warnings

### Monitoring

### Loading phase: SUT deployment

| DBMS               |   CPU [CPUs] |   Max CPU |   Max RAM [Gb] |   Max RAM Cached [Gb] |
|:-------------------|-------------:|----------:|---------------:|----------------------:|
| clickhouse-1-1-1-1 |        52.45 |      1.54 |           0.56 |                  3.34 |
| clickhouse-2-1-1-1 |         6.47 |      0.10 |           0.33 |                  0.36 |

### Benchmarking phase: SUT deployment

| DBMS               | CPU [CPUs]   |   Max CPU |   Max RAM [Gb] |   Max RAM Cached [Gb] |
|:-------------------|:-------------|----------:|---------------:|----------------------:|
| clickhouse-1-1-1-1 | n/a          |      0.09 |           0.56 |                  3.36 |
| clickhouse-1-2-1-1 | n/a          |      0.10 |           0.31 |                  0.36 |
| clickhouse-2-1-1-1 | 48.64        |      1.57 |           1.76 |                  1.81 |
| clickhouse-2-2-1-1 | 20.26        |      1.02 |           1.45 |                  1.52 |

### Object Storage I/O: Loading phase: SUT deployment

| DBMS               |   Network Rx [MiB] |   Network Tx [MiB] |   Filesystem Read [MiB] |   Filesystem Write [MiB] |   S3 Read [MiB] |   S3 Write [MiB] |   S3 Read Requests [count] |   S3 Write Requests [count] |   Read from the Local Cache of S3 [MiB] |
|:-------------------|-------------------:|-------------------:|------------------------:|-------------------------:|----------------:|-----------------:|---------------------------:|----------------------------:|----------------------------------------:|
| clickhouse-2-1-1-1 |               0.01 |               2.88 |                    0.00 |                    12.90 |            0.00 |             0.00 |                       0.00 |                        0.00 |                                    0.00 |

### Object Storage I/O: Benchmarking phase: SUT deployment

| DBMS               |   Network Rx [MiB] |   Network Tx [MiB] |   Filesystem Read [MiB] |   Filesystem Write [MiB] |   S3 Read [MiB] |   S3 Write [MiB] |   S3 Read Requests [count] |   S3 Write Requests [count] |   Read from the Local Cache of S3 [MiB] |
|:-------------------|-------------------:|-------------------:|------------------------:|-------------------------:|----------------:|-----------------:|---------------------------:|----------------------------:|----------------------------------------:|
| clickhouse-2-1-1-1 |            5447.00 |               9.59 |                    0.00 |                     8.73 |         1975.20 |             0.00 |                    1652.00 |                        0.00 |                                    0.00 |
| clickhouse-2-2-1-1 |            1836.18 |               4.36 |                    0.00 |                    12.46 |          333.83 |             0.00 |                     403.00 |                        0.00 |                                    0.00 |

### Application Metrics

#### Loading phase: SUT deployment

| DBMS               |   Queries [queries/s] |   Running Queries [count] |   Failed Queries [count] |   Rows Read [rows/s] |   Data Read, uncompressed [MiB/s] |
|:-------------------|----------------------:|--------------------------:|-------------------------:|---------------------:|----------------------------------:|
| clickhouse-1-1-1-1 |                  0.02 |                      0.00 |                     0.00 |             40757.00 |                             29.10 |
| clickhouse-2-1-1-1 |                  0.00 |                      0.00 |                     0.00 |              1854.64 |                              0.05 |

#### Benchmarking phase: SUT deployment

| DBMS               |   Queries [queries/s] |   Running Queries [count] |   Failed Queries [count] |   Rows Read [rows/s] |   Data Read, uncompressed [MiB/s] |
|:-------------------|----------------------:|--------------------------:|-------------------------:|---------------------:|----------------------------------:|
| clickhouse-1-1-1-1 |                  0.11 |                      0.00 |                     0.00 |            637971.69 |                             29.09 |
| clickhouse-1-2-1-1 |                  0.28 |                      1.00 |                     0.00 |           2255703.45 |                             40.71 |
| clickhouse-2-1-1-1 |                  0.23 |                      1.00 |                     0.00 |           3509419.05 |                             26.01 |
| clickhouse-2-2-1-1 |                  0.10 |                      1.00 |                     0.00 |           1798759.41 |                              6.06 |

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
* TEST passed: Loading phase: SUT deployment contains no 0 or NaN in CPU [CPUs]
* TEST passed: Benchmarking phase: SUT deployment contains no 0 or NaN in CPU [CPUs]
* TEST passed: Monitoring returned data
* TEST passed: All expected metrics present (261 metric files)
* TEST passed: No monitoring metrics missing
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

StarRocks, a StarRocks table and the file in S3:

```bash
bexhoma clickbench -dbms StarRocks -xsrc table,parquet-s3 -xrows 10000000 -m -ma -xqr 3 -xbatch 10000000 -nlp 4 -nc 2 -ms 1 -t 1800 -rc 16 -lc 16 -lr 32Gi -rr 32Gi -rst nvme -rss 50Gi -rsr -ks no run
```

<details>
<summary>Show <a href="https://github.com/Beuth-Erdelt/Benchmark-Experiment-Host-Manager/blob/master/logs_tests/docs_clickbench_starrocks_sources_summary.md" target="_blank" rel="noopener">docs_clickbench_starrocks_sources.log</a></summary>

```markdown
## Show Summary

### Workload
ClickBench Queries (10,000,000 rows of hits)
* Type: clickbench
* Duration: 1333s 
* Code: 1798478889
* This includes the 43 queries of ClickBench (https://github.com/ClickHouse/ClickBench) on the table hits, with the constants of upstream ClickBench. Each query runs three times: run 1, and the hot run = the smaller of runs 2 and 3.
* This experiment compares run time and resource consumption of the ClickBench queries in different DBMS.
  * Data is the hits table of ClickBench, downloaded by the generator (URL and SHA-256 in its log).
  * Import is limited to the first 10,000,000 rows (-xrows).
  * Queries read their data from: table, parquet-s3 (-xsrc).
  * Each loading pod sends its rows in load commands of 10,000,000 rows, each committed on its own (-xbatch).
  * ClickBench data is loaded and benchmark is executed.
  * Queries use the constants of upstream ClickBench (-xqv fixed).
  * Each query runs 3 times in one stream (upstream: 3). Run 1 is the first run of a query; the hot run is the smaller of runs 2 and 3. No caches are dropped before run 1.
  * Timeout per query is 1800.
  * Load durability is relaxed (-xld; restored after the load).
  * Experiment uses bexhoma version 0.14.4.
  * System metrics are monitored by a cluster-wide installation for the SUT.
  * Experiment is limited to DBMS ['StarRocks'].
  * Import is handled by 4 processes (pods).
  * Loading is fixed to cl-worker38.
  * Benchmarking is fixed to cl-worker38.
  * SUT is fixed to cl-worker36.
  * Each query is repeated 3 times.
  * Database is persisted to disk of type nvme and size 50Gi.
  * Loading is tested with [1] threads, split into [4] pods.
  * Benchmarking is tested with [1] threads, split into [1] pods.
  * Benchmarking is run as [1] times the number of benchmarking pods.
  * Experiment is run 2 times.
  * Maximum DBMS across the whole cluster is 1.
  * Experiment is stopped and removed from the cluster at the first failed test (-ff).
  * Loading of a configuration is aborted when its SUT and loading pods stay idle (below 0.05 CPUs) for 15 minutes.
  * SUT requests 16 CPU and 32Gi RAM. CPU limit is 16. RAM limit is 32Gi.
  * Object store is ceph.

### Connections
* starrocks-1-1-1-1-1 uses docker image starrocks/allin1-ubuntu:4.1.8
  * RAM:2164173156352
  * CPU:INTEL(R) XEON(R) PLATINUM 8570
  * Cores:224
  * host:6.8.0-147-generic
  * node:cl-worker36
  * disk:686846
  * datadisk:3801
  * volume_size:49G
  * volume_used:3.8G
  * cpu_list:0-223
  * requests_cpu:16
  * requests_memory:32Gi
  * limits_cpu:16
  * limits_memory:32Gi
  * resources_total: 16.0 CPU, 32.0 GiB RAM requested in 1 pods
    * sut: 1 x, 16.0 CPU, 32.0 GiB RAM
  * load_durability: relaxed
  * eval_parameters
    * code:1798478889
    * DATA_SOURCE:table
* starrocks-1-2-1-1-1 uses docker image starrocks/allin1-ubuntu:4.1.8
  * RAM:2164173156352
  * CPU:INTEL(R) XEON(R) PLATINUM 8570
  * Cores:224
  * host:6.8.0-147-generic
  * node:cl-worker36
  * disk:686849
  * datadisk:3802
  * volume_size:49G
  * volume_used:3.8G
  * cpu_list:0-223
  * requests_cpu:16
  * requests_memory:32Gi
  * limits_cpu:16
  * limits_memory:32Gi
  * resources_total: 16.0 CPU, 32.0 GiB RAM requested in 1 pods
    * sut: 1 x, 16.0 CPU, 32.0 GiB RAM
  * load_durability: relaxed
  * eval_parameters
    * code:1798478889
    * DATA_SOURCE:table
* starrocks-2-1-1-1-1 uses docker image starrocks/allin1-ubuntu:4.1.8
  * RAM:2164173156352
  * CPU:INTEL(R) XEON(R) PLATINUM 8570
  * Cores:224
  * host:6.8.0-147-generic
  * node:cl-worker36
  * disk:686848
  * datadisk:695
  * volume_size:49G
  * volume_used:695M
  * cpu_list:0-223
  * requests_cpu:16
  * requests_memory:32Gi
  * limits_cpu:16
  * limits_memory:32Gi
  * resources_total: 16.0 CPU, 32.0 GiB RAM requested in 1 pods
    * sut: 1 x, 16.0 CPU, 32.0 GiB RAM
  * load_durability: relaxed
  * eval_parameters
    * code:1798478889
    * DATA_SOURCE:parquet-s3
* starrocks-2-2-1-1-1 uses docker image starrocks/allin1-ubuntu:4.1.8
  * RAM:2164173156352
  * CPU:INTEL(R) XEON(R) PLATINUM 8570
  * Cores:224
  * host:6.8.0-147-generic
  * node:cl-worker36
  * disk:686858
  * datadisk:659
  * volume_size:49G
  * volume_used:660M
  * cpu_list:0-223
  * requests_cpu:16
  * requests_memory:32Gi
  * limits_cpu:16
  * limits_memory:32Gi
  * resources_total: 16.0 CPU, 32.0 GiB RAM requested in 1 pods
    * sut: 1 x, 16.0 CPU, 32.0 GiB RAM
  * load_durability: relaxed
  * eval_parameters
    * code:1798478889
    * DATA_SOURCE:parquet-s3

### Object Storage
* StarRocks-2-1
  * store: ceph
  * source: claim
  * endpoint: <redacted>:80
  * region: us-east-1
  * path_style: True
  * bucket: <redacted>
  * pair: 566f708b0cfb4346
  * reused: False
  * after loading: 1 objects, 1397136564 bytes
* StarRocks-2-2
  * store: ceph
  * source: claim
  * endpoint: <redacted>:80
  * region: us-east-1
  * path_style: True
  * bucket: <redacted>
  * pair: 566f708b0cfb4346
  * reused: True
  * after loading: 1 objects, 1397136564 bytes

### Inherited Loading
* loading skipped, loading times copied from an earlier repetition: StarRocks-1-2, StarRocks-2-2

### Data Parameters of Reused Volumes
* StarRocks-1: DDL values of the volume: replication_num=default
* StarRocks-1: loading values of the volume: script=Schema, indexing=Checks
* StarRocks-2: DDL values of the volume: replication_num=default
* StarRocks-2: loading values of the volume: script=Schema, indexing=Checks

### Ingestion
* StarRocks-1: 4 of 4 units ok
* StarRocks-2: 1 of 1 units ok

### SUT Container Restarts
* bexhoma-sut-starrocks-1-1798478889-76f5dd8f47-bjhlh: 0
* bexhoma-sut-starrocks-1-1798478889-868c4d6946-wc65r: 0
* bexhoma-sut-starrocks-2-1798478889-84695bd97d-jbjrh: 0
* bexhoma-sut-starrocks-2-1798478889-6b49fcc45-mj58t: 0

### Workflow

#### Actual

* DBMS StarRocks-1 - Experiment 1 Client 1: clickbench (1 pods)
* DBMS StarRocks-1 - Experiment 2 Client 1: clickbench (1 pods)
* DBMS StarRocks-2 - Experiment 1 Client 1: clickbench (1 pods)
* DBMS StarRocks-2 - Experiment 2 Client 1: clickbench (1 pods)

#### Planned

* DBMS StarRocks-1 - Experiment 1 Client 1: clickbench (1 pods)
* DBMS StarRocks-1 - Experiment 2 Client 1: clickbench (1 pods)
* DBMS StarRocks-2 - Experiment 1 Client 1: clickbench (1 pods)
* DBMS StarRocks-2 - Experiment 2 Client 1: clickbench (1 pods)

### Loading

#### Per Run

| DBMS          |   experiment_run |   SF |   time_load |   time_preload |   time_generate |   time_ingest |   time_postload |   loading_pods |   threads | tenant_id   | type_tenants   |   num_tenants | vol_tenants   |   Throughput [SF/h] | loading_inherited   |
|:--------------|-----------------:|-----:|------------:|---------------:|----------------:|--------------:|----------------:|---------------:|----------:|:------------|:---------------|--------------:|:--------------|--------------------:|:--------------------|
| StarRocks-1-1 |                1 |    1 |       58.00 |           7.00 |            5.00 |         16.00 |            8.00 |              4 |         0 |             | None           |             0 | False         |               62.07 | False               |
| StarRocks-1-2 |                2 |    1 |       58.00 |           7.00 |            5.00 |         16.00 |            8.00 |              4 |         0 |             | None           |             0 | False         |               62.07 | True                |
| StarRocks-2-1 |                1 |    1 |       28.00 |           7.00 |            0.00 |          9.00 |           11.00 |              1 |         0 |             | None           |             0 | False         |              128.57 | False               |
| StarRocks-2-2 |                2 |    1 |       28.00 |           7.00 |            0.00 |          9.00 |           11.00 |              1 |         0 |             | None           |             0 | False         |              128.57 | True                |

### Benchmarking

#### Phase Factors

| phase           | configuration   |   experiment_run |   loading_pods |   loading_parameters_PODS_TOTAL |   loading_parameters_PODS_PARALLEL | sut_parameters_BEXHOMA_WORKER_NAME               | sut_parameters_BEXHOMA_WORKER_SERVICE            | sut_parameters_BEXHOMA_S3_ENDPOINT                 | sut_parameters_BEXHOMA_S3_REGION   | sut_parameters_BEXHOMA_S3_PATH_STYLE   | sut_parameters_BEXHOMA_S3_TLS_VERIFY   |
|:----------------|:----------------|-----------------:|---------------:|--------------------------------:|-----------------------------------:|:-------------------------------------------------|:-------------------------------------------------|:---------------------------------------------------|:-----------------------------------|:---------------------------------------|:---------------------------------------|
| starrocks-1-1-1 | StarRocks-1     |                1 |              4 |                               4 |                                  4 | bx-w-sr-nvme-clickbench-10000000                 | bx-w-sr-nvme-clickbench-10000000                 | nan                                                | nan                                | nan                                    | nan                                    |
| starrocks-1-2-1 | StarRocks-1     |                2 |              4 |                               4 |                                  4 | bx-w-sr-nvme-clickbench-10000000                 | bx-w-sr-nvme-clickbench-10000000                 | nan                                                | nan                                | nan                                    | nan                                    |
| starrocks-2-1-1 | StarRocks-2     |                1 |              1 |                               1 |                                  1 | bx-w-sr-nvme-ceph-clickbench-parquet-s3-10000000 | bx-w-sr-nvme-ceph-clickbench-parquet-s3-10000000 | http://<redacted>:80 | us-east-1                          | true                                   | true                                   |
| starrocks-2-2-1 | StarRocks-2     |                2 |              1 |                               1 |                                  1 | bx-w-sr-nvme-ceph-clickbench-parquet-s3-10000000 | bx-w-sr-nvme-ceph-clickbench-parquet-s3-10000000 | http://<redacted>:80 | us-east-1                          | true                                   | true                                   |

One row per phase, with only the setup that differs between phases; everything else is the same for all phases. Columns are named as in the connection parameters: `pods` is the number of benchmarker pods of the phase, `host_requests_*`/`host_limits_*` are the SUT's resources, `arg_*` its DBMS arguments.

#### Per Connection

| connection          | phase           | job               |   experiment_run |   client |   benchmark_run |   child |   SF |   num_of_queries |   num_of_executions |   time [s] |   Geo Times [s] |   Power@Size [~Q/h] |   Throughput@Size |   tenant_id |
|:--------------------|:----------------|:------------------|-----------------:|---------:|----------------:|--------:|-----:|-----------------:|--------------------:|-----------:|----------------:|--------------------:|------------------:|------------:|
| starrocks-1-1-1-1-1 | starrocks-1-1-1 | starrocks-1-1-1-1 |                1 |        1 |               1 |       1 | 1.00 |               43 |                 129 |         13 |            0.05 |            71605.42 |          35723.08 |          -1 |
| starrocks-1-2-1-1-1 | starrocks-1-2-1 | starrocks-1-2-1-1 |                2 |        1 |               1 |       1 | 1.00 |               43 |                 129 |         13 |            0.05 |            76984.95 |          35723.08 |          -1 |
| starrocks-2-1-1-1-1 | starrocks-2-1-1 | starrocks-2-1-1-1 |                1 |        1 |               1 |       1 | 1.00 |               43 |                 129 |         98 |            0.44 |             8120.93 |           4738.78 |          -1 |
| starrocks-2-2-1-1-1 | starrocks-2-2-1 | starrocks-2-2-1-1 |                2 |        1 |               1 |       1 | 1.00 |               43 |                 129 |         95 |            0.42 |             8512.79 |           4888.42 |          -1 |

#### Per Phase

| DBMS            | phase           |   experiment_run |   client |   benchmark_run |   pod_count |   SF |   num_of_queries |   num_of_executions |   time [s] |   Geo Times [s] |   Power@Size [~Q/h] |   Throughput@Size |   tenant_id |
|:----------------|:----------------|-----------------:|---------:|----------------:|------------:|-----:|-----------------:|--------------------:|-----------:|----------------:|--------------------:|------------------:|------------:|
| starrocks-1-1-1 | starrocks-1-1-1 |                1 |        1 |               1 |           1 | 1.00 |               43 |                 129 |         13 |            0.05 |            71605.42 |          35723.08 |          -1 |
| starrocks-1-2-1 | starrocks-1-2-1 |                2 |        1 |               1 |           1 | 1.00 |               43 |                 129 |         13 |            0.05 |            76984.95 |          35723.08 |          -1 |
| starrocks-2-1-1 | starrocks-2-1-1 |                1 |        1 |               1 |           1 | 1.00 |               43 |                 129 |         98 |            0.44 |             8120.93 |           4738.78 |          -1 |
| starrocks-2-2-1 | starrocks-2-2-1 |                2 |        1 |               1 |           1 | 1.00 |               43 |                 129 |         95 |            0.42 |             8512.79 |           4888.42 |          -1 |

#### Query Completion per Phase

| phase           |   pods | Q1 (ClickBench Q0)   | Q2 (ClickBench Q1)   | Q3 (ClickBench Q2)   | Q4 (ClickBench Q3)   | Q5 (ClickBench Q4)   | Q6 (ClickBench Q5)   | Q7 (ClickBench Q6)   | Q8 (ClickBench Q7)   | Q9 (ClickBench Q8)   | Q10 (ClickBench Q9)   | Q11 (ClickBench Q10)   | Q12 (ClickBench Q11)   | Q13 (ClickBench Q12)   | Q14 (ClickBench Q13)   | Q15 (ClickBench Q14)   | Q16 (ClickBench Q15)   | Q17 (ClickBench Q16)   | Q18 (ClickBench Q17)   | Q19 (ClickBench Q18)   | Q20 (ClickBench Q19)   | Q21 (ClickBench Q20)   | Q22 (ClickBench Q21)   | Q23 (ClickBench Q22)   | Q24 (ClickBench Q23)   | Q25 (ClickBench Q24)   | Q26 (ClickBench Q25)   | Q27 (ClickBench Q26)   | Q28 (ClickBench Q27)   | Q29 (ClickBench Q28)   | Q30 (ClickBench Q29)   | Q31 (ClickBench Q30)   | Q32 (ClickBench Q31)   | Q33 (ClickBench Q32)   | Q34 (ClickBench Q33)   | Q35 (ClickBench Q34)   | Q36 (ClickBench Q35)   | Q37 (ClickBench Q36)   | Q38 (ClickBench Q37)   | Q39 (ClickBench Q38)   | Q40 (ClickBench Q39)   | Q41 (ClickBench Q40)   | Q42 (ClickBench Q41)   | Q43 (ClickBench Q42)   | complete   |
|:----------------|-------:|:---------------------|:---------------------|:---------------------|:---------------------|:---------------------|:---------------------|:---------------------|:---------------------|:---------------------|:----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------------------|:-----------|
| starrocks-1-1-1 |      1 | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                   | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | yes        |
| starrocks-1-2-1 |      1 | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                   | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | yes        |
| starrocks-2-1-1 |      1 | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                   | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | yes        |
| starrocks-2-2-1 |      1 | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                  | 1/1                   | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | 1/1                    | yes        |

Pods that completed each query, out of the pods the phase ran (`completed/pods`). Counted per phase, so a failure in one phase does not change another phase's row. `complete` = every pod completed every active query.

### ClickBench Runs [s]

| connection          |   queries run 1 |   run 1 sum [s] |   run 1 geo [s] |   queries hot |   hot sum [s] |   hot geo [s] |
|:--------------------|----------------:|----------------:|----------------:|--------------:|--------------:|--------------:|
| starrocks-1-1-1-1-1 |              43 |           3.809 |           0.060 |            43 |         2.925 |         0.045 |
| starrocks-1-2-1-1-1 |              43 |           3.778 |           0.059 |            43 |         2.786 |         0.042 |
| starrocks-2-1-1-1-1 |              43 |          35.729 |           0.511 |            43 |        28.314 |         0.405 |
| starrocks-2-2-1-1-1 |              43 |          32.824 |           0.483 |            43 |        27.899 |         0.402 |

Run 1 = first run of each query, hot = smaller of runs 2 and 3 (missing unless both succeeded), as upstream ClickBench. No caches are dropped before run 1. Sum and geometric mean over the queries with a value; `queries` counts them.

### ClickBench Runs per Query [s]

| Queries              |   starrocks-1-1-1-1-1 run 1 |   starrocks-1-1-1-1-1 hot |   starrocks-1-2-1-1-1 run 1 |   starrocks-1-2-1-1-1 hot |   starrocks-2-1-1-1-1 run 1 |   starrocks-2-1-1-1-1 hot |   starrocks-2-2-1-1-1 run 1 |   starrocks-2-2-1-1-1 hot |
|:---------------------|----------------------------:|--------------------------:|----------------------------:|--------------------------:|----------------------------:|--------------------------:|----------------------------:|--------------------------:|
| Q1 (ClickBench Q0)   |                       0.099 |                     0.026 |                       0.084 |                     0.005 |                       0.295 |                     0.231 |                       1.141 |                     0.295 |
| Q2 (ClickBench Q1)   |                       0.180 |                     0.024 |                       0.033 |                     0.021 |                       0.626 |                     0.224 |                       0.556 |                     0.230 |
| Q3 (ClickBench Q2)   |                       0.026 |                     0.030 |                       0.025 |                     0.025 |                       0.483 |                     0.240 |                       0.477 |                     0.258 |
| Q4 (ClickBench Q3)   |                       0.031 |                     0.031 |                       0.037 |                     0.024 |                       0.607 |                     0.306 |                       0.611 |                     0.249 |
| Q5 (ClickBench Q4)   |                       0.050 |                     0.057 |                       0.044 |                     0.032 |                       0.370 |                     0.364 |                       0.359 |                     0.341 |
| Q6 (ClickBench Q5)   |                       0.127 |                     0.069 |                       0.078 |                     0.056 |                       0.679 |                     0.459 |                       0.810 |                     0.451 |
| Q7 (ClickBench Q6)   |                       0.029 |                     0.006 |                       0.030 |                     0.006 |                       0.415 |                     0.277 |                       0.414 |                     0.252 |
| Q8 (ClickBench Q7)   |                       0.038 |                     0.029 |                       0.040 |                     0.022 |                       0.240 |                     0.262 |                       0.231 |                     0.217 |
| Q9 (ClickBench Q8)   |                       0.081 |                     0.061 |                       0.075 |                     0.058 |                       0.580 |                     0.411 |                       0.429 |                     0.380 |
| Q10 (ClickBench Q9)  |                       0.082 |                     0.068 |                       0.149 |                     0.108 |                       0.520 |                     0.435 |                       0.445 |                     0.829 |
| Q11 (ClickBench Q10) |                       0.051 |                     0.053 |                       0.058 |                     0.042 |                       0.472 |                     0.221 |                       0.469 |                     0.228 |
| Q12 (ClickBench Q11) |                       0.057 |                     0.044 |                       0.049 |                     0.048 |                       0.287 |                     0.227 |                       0.231 |                     0.229 |
| Q13 (ClickBench Q12) |                       0.047 |                     0.044 |                       0.076 |                     0.040 |                       0.435 |                     0.321 |                       0.302 |                     0.300 |
| Q14 (ClickBench Q13) |                       0.086 |                     0.070 |                       0.075 |                     0.077 |                       0.345 |                     0.336 |                       0.351 |                     0.318 |
| Q15 (ClickBench Q14) |                       0.061 |                     0.051 |                       0.057 |                     0.057 |                       0.701 |                     0.326 |                       0.406 |                     0.323 |
| Q16 (ClickBench Q15) |                       0.054 |                     0.053 |                       0.057 |                     0.052 |                       0.443 |                     0.388 |                       0.381 |                     0.381 |
| Q17 (ClickBench Q16) |                       0.085 |                     0.084 |                       0.082 |                     0.085 |                       1.222 |                     0.953 |                       0.891 |                     0.865 |
| Q18 (ClickBench Q17) |                       0.016 |                     0.014 |                       0.018 |                     0.015 |                       0.867 |                     0.911 |                       0.788 |                     0.849 |
| Q19 (ClickBench Q18) |                       0.100 |                     0.097 |                       0.107 |                     0.100 |                       0.729 |                     0.501 |                       0.653 |                     0.497 |
| Q20 (ClickBench Q19) |                       0.010 |                     0.006 |                       0.010 |                     0.008 |                       0.308 |                     0.154 |                       0.278 |                     0.147 |
| Q21 (ClickBench Q20) |                       0.081 |                     0.033 |                       0.083 |                     0.031 |                       0.993 |                     0.668 |                       1.273 |                     0.640 |
| Q22 (ClickBench Q21) |                       0.032 |                     0.029 |                       0.032 |                     0.029 |                       0.712 |                     0.595 |                       0.601 |                     0.559 |
| Q23 (ClickBench Q22) |                       0.203 |                     0.073 |                       0.177 |                     0.075 |                       1.315 |                     0.914 |                       1.208 |                     0.779 |
| Q24 (ClickBench Q23) |                       0.167 |                     0.109 |                       0.199 |                     0.065 |                       5.440 |                     3.592 |                       4.848 |                     2.899 |
| Q25 (ClickBench Q24) |                       0.027 |                     0.025 |                       0.021 |                     0.020 |                       0.399 |                     0.258 |                       0.278 |                     0.247 |
| Q26 (ClickBench Q25) |                       0.029 |                     0.032 |                       0.018 |                     0.017 |                       0.238 |                     0.231 |                       0.221 |                     0.225 |
| Q27 (ClickBench Q26) |                       0.028 |                     0.025 |                       0.018 |                     0.018 |                       0.247 |                     0.248 |                       0.248 |                     0.241 |
| Q28 (ClickBench Q27) |                       0.045 |                     0.038 |                       0.042 |                     0.033 |                       0.510 |                     0.503 |                       0.487 |                     0.541 |
| Q29 (ClickBench Q28) |                       0.612 |                     0.546 |                       0.585 |                     0.525 |                       8.004 |                     7.321 |                       7.025 |                     7.785 |
| Q30 (ClickBench Q29) |                       0.086 |                     0.060 |                       0.103 |                     0.063 |                       0.256 |                     0.230 |                       0.279 |                     0.229 |
| Q31 (ClickBench Q30) |                       0.040 |                     0.035 |                       0.077 |                     0.075 |                       0.615 |                     0.375 |                       0.548 |                     0.526 |
| Q32 (ClickBench Q31) |                       0.058 |                     0.050 |                       0.120 |                     0.102 |                       0.346 |                     0.338 |                       0.342 |                     0.324 |
| Q33 (ClickBench Q32) |                       0.245 |                     0.208 |                       0.399 |                     0.198 |                       0.596 |                     0.613 |                       0.518 |                     0.522 |
| Q34 (ClickBench Q33) |                       0.258 |                     0.211 |                       0.222 |                     0.199 |                       1.571 |                     1.409 |                       1.385 |                     1.389 |
| Q35 (ClickBench Q34) |                       0.242 |                     0.254 |                       0.188 |                     0.180 |                       1.884 |                     1.487 |                       1.422 |                     1.354 |
| Q36 (ClickBench Q35) |                       0.051 |                     0.042 |                       0.046 |                     0.044 |                       0.391 |                     0.331 |                       0.357 |                     0.344 |
| Q37 (ClickBench Q36) |                       0.045 |                     0.042 |                       0.038 |                     0.032 |                       0.356 |                     0.257 |                       0.246 |                     0.212 |
| Q38 (ClickBench Q37) |                       0.042 |                     0.030 |                       0.033 |                     0.027 |                       0.203 |                     0.238 |                       0.231 |                     0.260 |
| Q39 (ClickBench Q38) |                       0.031 |                     0.031 |                       0.031 |                     0.027 |                       0.208 |                     0.236 |                       0.199 |                     0.241 |
| Q40 (ClickBench Q39) |                       0.086 |                     0.064 |                       0.061 |                     0.059 |                       0.214 |                     0.237 |                       0.288 |                     0.235 |
| Q41 (ClickBench Q40) |                       0.040 |                     0.027 |                       0.037 |                     0.029 |                       0.203 |                     0.237 |                       0.203 |                     0.234 |
| Q42 (ClickBench Q41) |                       0.027 |                     0.023 |                       0.031 |                     0.027 |                       0.193 |                     0.240 |                       0.198 |                     0.240 |
| Q43 (ClickBench Q42) |                       0.023 |                     0.021 |                       0.033 |                     0.028 |                       0.211 |                     0.210 |                       0.196 |                     0.234 |

### Latency of Timer Execution [ms]
| Queries              |   starrocks-1-1-1-1-1 |   starrocks-1-2-1-1-1 |   starrocks-2-1-1-1-1 |   starrocks-2-2-1-1-1 |
|:---------------------|----------------------:|----------------------:|----------------------:|----------------------:|
| Q1 (ClickBench Q0)   |                 52.71 |                 32.51 |                283.47 |                584.18 |
| Q2 (ClickBench Q1)   |                 76.33 |                 25.77 |                358.35 |                356.24 |
| Q3 (ClickBench Q2)   |                 28.70 |                 25.55 |                346.14 |                334.51 |
| Q4 (ClickBench Q3)   |                 31.02 |                 29.27 |                418.75 |                378.53 |
| Q5 (ClickBench Q4)   |                 62.61 |                 37.09 |                368.00 |                372.44 |
| Q6 (ClickBench Q5)   |                103.87 |                 64.67 |                542.38 |                583.10 |
| Q7 (ClickBench Q6)   |                 19.87 |                 20.78 |                345.98 |                321.67 |
| Q8 (ClickBench Q7)   |                 34.07 |                 28.69 |                259.06 |                233.82 |
| Q9 (ClickBench Q8)   |                 67.97 |                 68.76 |                471.89 |                401.56 |
| Q10 (ClickBench Q9)  |                 73.60 |                128.08 |                486.78 |                713.51 |
| Q11 (ClickBench Q10) |                 52.61 |                 54.03 |                321.64 |                314.94 |
| Q12 (ClickBench Q11) |                 49.98 |                 48.79 |                249.78 |                229.67 |
| Q13 (ClickBench Q12) |                 45.26 |                 53.34 |                416.89 |                301.90 |
| Q14 (ClickBench Q13) |                 78.46 |                 77.38 |                343.42 |                338.66 |
| Q15 (ClickBench Q14) |                 54.51 |                 58.67 |                457.05 |                350.98 |
| Q16 (ClickBench Q15) |                 53.56 |                 53.39 |                406.73 |                403.56 |
| Q17 (ClickBench Q16) |                 85.02 |                 84.30 |               1094.57 |                875.79 |
| Q18 (ClickBench Q17) |                 14.77 |                 16.44 |                955.19 |               1005.19 |
| Q19 (ClickBench Q18) |                 99.88 |                102.08 |                608.27 |                581.27 |
| Q20 (ClickBench Q19) |                  7.80 |                  8.62 |                205.56 |                203.31 |
| Q21 (ClickBench Q20) |                 49.63 |                 48.72 |                853.47 |                867.78 |
| Q22 (ClickBench Q21) |                 30.81 |                 30.40 |                642.15 |                579.49 |
| Q23 (ClickBench Q22) |                119.65 |                114.23 |               1051.65 |                944.90 |
| Q24 (ClickBench Q23) |                132.16 |                112.77 |               4360.22 |               3747.73 |
| Q25 (ClickBench Q24) |                 28.29 |                 24.87 |                341.51 |                260.23 |
| Q26 (ClickBench Q25) |                 31.36 |                 17.56 |                238.45 |                234.93 |
| Q27 (ClickBench Q26) |                 26.06 |                 19.02 |                248.33 |                244.55 |
| Q28 (ClickBench Q27) |                 41.64 |                 36.66 |                566.38 |                553.28 |
| Q29 (ClickBench Q28) |                609.86 |                578.61 |               7619.33 |               7934.96 |
| Q30 (ClickBench Q29) |                 69.18 |                 79.03 |                246.83 |                251.28 |
| Q31 (ClickBench Q30) |                 37.55 |                 81.85 |                600.59 |                542.55 |
| Q32 (ClickBench Q31) |                 54.58 |                109.31 |                341.13 |                337.93 |
| Q33 (ClickBench Q32) |                234.46 |                277.74 |                618.59 |                527.61 |
| Q34 (ClickBench Q33) |                236.35 |                215.36 |               1478.60 |               1417.96 |
| Q35 (ClickBench Q34) |                326.70 |                185.23 |               1643.90 |               1391.94 |
| Q36 (ClickBench Q35) |                 47.99 |                 45.49 |                355.27 |                349.48 |
| Q37 (ClickBench Q36) |                 43.79 |                 34.99 |                304.10 |                232.11 |
| Q38 (ClickBench Q37) |                 34.35 |                 29.63 |                235.18 |                251.11 |
| Q39 (ClickBench Q38) |                 31.27 |                 30.26 |                227.73 |                238.93 |
| Q40 (ClickBench Q39) |                 75.68 |                 60.34 |                230.13 |                254.29 |
| Q41 (ClickBench Q40) |                 31.93 |                 32.53 |                226.12 |                227.67 |
| Q42 (ClickBench Q41) |                 24.88 |                 29.22 |                231.29 |                226.40 |
| Q43 (ClickBench Q42) |                 23.08 |                 30.81 |                229.87 |                223.87 |

### Errors (failed queries)

No errors

### Warnings (result mismatch)

No warnings

### Monitoring

### Loading phase: SUT deployment

| DBMS              |   CPU [CPUs] |   Max CPU |   Max RAM [Gb] |   Max RAM Cached [Gb] |
|:------------------|-------------:|----------:|---------------:|----------------------:|
| starrocks-1-1-1-1 |       140.08 |      3.81 |           1.89 |                  4.95 |
| starrocks-2-1-1-1 |         8.99 |      0.20 |           1.13 |                  1.63 |

### Benchmarking phase: SUT deployment

| DBMS              | CPU [CPUs]   |   Max CPU |   Max RAM [Gb] |   Max RAM Cached [Gb] |
|:------------------|:-------------|----------:|---------------:|----------------------:|
| starrocks-1-1-1-1 | n/a          |      0.12 |           1.78 |                  5.45 |
| starrocks-1-2-1-1 | n/a          |      0.26 |           2.37 |                  4.48 |
| starrocks-2-1-1-1 | 130.69       |      2.17 |           6.38 |                  9.28 |
| starrocks-2-2-1-1 | 183.30       |      2.67 |           5.24 |                  7.28 |

### Object Storage I/O: Loading phase: SUT deployment

| DBMS              |   Network Rx [MiB] |   Network Tx [MiB] |   Filesystem Read [MiB] |   Filesystem Write [MiB] |
|:------------------|-------------------:|-------------------:|------------------------:|-------------------------:|
| starrocks-2-1-1-1 |               0.00 |               0.00 |                    0.00 |                     0.18 |

### Object Storage I/O: Benchmarking phase: SUT deployment

| DBMS              |   Network Rx [MiB] |   Network Tx [MiB] |   Filesystem Read [MiB] |   Filesystem Write [MiB] |
|:------------------|-------------------:|-------------------:|------------------------:|-------------------------:|
| starrocks-2-1-1-1 |            5329.61 |               6.75 |                    0.00 |                   190.09 |
| starrocks-2-2-1-1 |            5322.23 |               6.45 |                    1.39 |                   273.10 |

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
* TEST passed: Loading phase: SUT deployment contains no 0 or NaN in CPU [CPUs]
* TEST passed: Benchmarking phase: SUT deployment contains no 0 or NaN in CPU [CPUs]
* TEST passed: Monitoring returned data
* TEST passed: All expected metrics present (192 metric files)
* TEST passed: No monitoring metrics missing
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
| `-xmt <s>` | limit for all runs of a query together, per connection (default 0: no limit); `-t` limits a single run |

You maybe want to adjust some of the parameters that are set in the file: `python clickbench.py -h`

```bash
usage: clickbench.py [-h] [-aws] [-db] [-sl] [-ss] [-ks {auto,yes,no}]
                     [-xld {durable,relaxed,unsafe}] [-ar] [-cx CONTEXT]
                     [-e EXPERIMENT] [-m] [-ma] [-mc] [-mm MONITORING_METRICS]
                     [-ms MAX_SUT] [-mse MAX_SUT_EXPERIMENT]
                     [-et EXPERIMENT_TIMEOUT] [-ff] [-nff]
                     [-lt LOADING_TIMEOUT] [-lit LOADING_IDLE_TIMEOUT]
                     [-spt SUT_PENDING_TIMEOUT] [-nc NUM_CONFIG]
                     [-ne NUM_QUERY_EXECUTORS] [-nw NUM_WORKER]
                     [-nwr NUM_WORKER_REPLICAS] [-nws NUM_WORKER_SHARDS]
                     [-xddl DDL_PARAMETERS] [-nlp NUM_LOADING_PODS]
                     [-nlt NUM_LOADING_THREADS] [-t TIMEOUT] [-lr LIMIT_RAM]
                     [-lc LIMIT_CPU] [-rr REQUEST_RAM] [-rc REQUEST_CPU]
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
                     [-dbms [{PostgreSQL,PgDuckDB,CedarDB,MariaDBCS,MonetDB,ClickHouse,ClickHouseS3,StarRocks,StarRocksS3,StarRocksCluster,StarRocksClusterS3,Doris,DorisCluster} ...]]
                     [-xqv {fixed}] [-xrows ROWS] [-xsrc DATA_SOURCES]
                     [-xbatch BATCH] [-xdt] [-xqr NUM_RUN] [-xmt MAX_TIME]
                     [-xii] [-xis] [-xrd] [-xaq ACTIVE_QUERIES] [-xve] [-xse]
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
  -spt SUT_PENDING_TIMEOUT, --sut-pending-timeout SUT_PENDING_TIMEOUT
                        minutes the SUT pod of a configuration may stay
                        pending (not scheduled, image or volume not ready)
                        before the experiment is stopped and all its
                        components are removed; 0 turns the limit off
                        (default: 60)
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
                        timeout per run of a query in seconds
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
                        number of GPUs to request for the SUT pod; needs -rgt
                        (default: 1 with -rgt, else none)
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
  -dbms [{PostgreSQL,PgDuckDB,CedarDB,MariaDBCS,MonetDB,ClickHouse,ClickHouseS3,StarRocks,StarRocksS3,StarRocksCluster,StarRocksClusterS3,Doris,DorisCluster} ...], --dbms [{PostgreSQL,PgDuckDB,CedarDB,MariaDBCS,MonetDB,ClickHouse,ClickHouseS3,StarRocks,StarRocksS3,StarRocksCluster,StarRocksClusterS3,Doris,DorisCluster} ...]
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
  -xmt MAX_TIME, --xmax-time MAX_TIME
                        limit in seconds for all runs of a query together, per
                        connection: the run in progress is stopped and the
                        remaining runs are skipped (-t limits a single run;
                        default 0: no limit)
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
